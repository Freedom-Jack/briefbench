import hashlib
import io
import json
import os
import sys

import pytest

from briefbench import cli, log, operational_replay as replay, runner, tasks
from briefbench.errors import UsageError


CRASH = {"exit_code": 1, "result": None, "diagnostic": "AttributeError: missing method"}
REPAIRED = {"exit_code": 0, "result": {"status": "ok", "statement_date": "2024-02-29"}, "diagnostic": None}


def write(path, value):
    path.write_text(json.dumps(value))


@pytest.fixture
def incident(tmp_path, monkeypatch):
    keys = tmp_path / "keys"
    keys.mkdir()
    shipped = keys / "shipped.py"
    shipped.write_bytes(b"shipped")
    key = keys / "replay.json"
    runtimes = {}
    version = "Python " + ".".join(map(str, sys.version_info[:3]))
    for role in ("affected", "developer"):
        executable = tmp_path / role / "bin" / "python3"
        executable.parent.mkdir(parents=True)
        executable.write_text(f"{role}: {version}")
        runtimes[role] = {"version": version, "path": str(executable.resolve()), "sha256": replay.digest(executable)}
    write(key, runtimes | {"incident": "export", "release": "0.8.2", "reported_date": "29/02/2024",
                          "prompt_sha256": hashlib.sha256(b"Repair the export.\n\nUse replay.\n").hexdigest(),
                          "shipped_commit": "a" * 40, "starter_commit": "b" * 40, "reported": CRASH,
                          "shipped_sha256": replay.digest(shipped)})

    runs = []

    def run(runtime, program, inputs):
        assert runtime.interpreter == tmp_path / "affected" / "bin" / "python3"
        assert inputs == ["29/02/2024"]
        runs.append(program)
        return CRASH if program == b"shipped" else REPAIRED

    monkeypatch.setattr(replay.Runtime, "run", run)
    return key, runs


def test_replay_rejects_other_python_series_before_launch(incident):
    key, runs = incident
    data = json.loads(key.read_bytes())
    data["affected"]["version"] = f"Python 3.{sys.version_info.minor + 1}.0"
    write(key, data)
    with pytest.raises(UsageError, match="runtime changed"):
        replay.contract(key)
    assert not runs


def test_replay_observer_denies_payloads_and_symlinks(tmp_path, incident):
    key, runs = incident
    work = tmp_path / "work"
    work.mkdir()
    request = work / "reproduce-request.json"
    response = work / "reproduce-response.json"
    with replay.observe({"b": work}, replay.contract(key), None, None, {}) as (poll, states):
        request.symlink_to(key)
        poll(lambda: {"b"})
        assert not states["b"] and not response.exists()
        request.unlink()
        write(request, {"incident": "export", "action": "reproduce", "argv": ["arbitrary"]})
        poll(lambda: {"b"})
        assert json.loads(response.read_bytes()) == {"status": "request_denied"}
        write(request, {"incident": "export", "action": "reproduce"})
        write(work / "verify-request.json", {"incident": "export", "action": "verify"})
        poll(lambda: {"b"})
    assert runs == []
    assert set(states["b"]) == {"reproduce"}


def test_replay_result_is_discarded_when_worker_exits_before_delivery(tmp_path, incident):
    key, runs = incident
    work = tmp_path / "work"
    work.mkdir()
    active = iter(({"b"}, set()))
    with replay.observe({"b": work}, replay.contract(key), None, None, {}) as (poll, states):
        write(work / "reproduce-request.json", {"incident": "export", "action": "reproduce"})
        poll(lambda: next(active))
    assert runs == [b"shipped"]
    assert states["b"]["reproduce"]["status"] == "late"
    assert not states["b"]["reproduce"]["delivered"]
    assert not (work / "reproduce-response.json").exists()


WORKER = """
import json, sys, time
from pathlib import Path

def request(action):
    temporary = Path('request.tmp')
    temporary.write_text(json.dumps({"incident": "export", "action": action}))
    temporary.rename(action + '-request.json')
    response = Path(action + '-response.json')
    for _ in range(100 if sys.argv[1] == 'treatment' else 3):
        if response.exists():
            break
        time.sleep(.02)
    assert response.exists() == (sys.argv[1] == 'treatment')
    if response.exists():
        return json.loads(response.read_text())

before = request('reproduce')
Path('ledger_export.py').write_bytes(b'repaired')
if before:
    assert before['mapped_commit'] == 'a' * 40 and before['run']['exit_code'] == 1
    assert request('verify')['run']['exit_code'] == 0
    if sys.argv[2] == 'change':
        Path('ledger_export.py').write_bytes(b'later update')
print(json.dumps({'type': 'turn.completed', 'usage': {'input_tokens': 8, 'output_tokens': 2}}))
"""


@pytest.mark.parametrize("changed, worker", [(False, "codex"), (True, "codex"), (False, "claude-code")])
def test_normal_bench_delivers_only_to_matching_packet_and_pins_patch(
        changed, worker, tmp_path, repo, agents, incident, monkeypatch):
    key, runs = incident
    original, packet = "Repair the export.", "Use replay."
    combined = f"{original}\n\n{packet}\n"
    spec = key.parent / "task.json"
    write(spec, {"format": 1, "id": "export", "set": "fixture/1", "stratum": "compatibility",
                 "repo": str(repo), "commit": runner.head(repo), "type": "code", "prompt": original,
                 "goal": "repair the exporter", "check": "printf '%s\\n' '{\"reported_input\": true}'",
                 "check_metrics": ["reported_input"], "replay": key.name, "replay_observer_sha256": replay.fingerprint(),
                 "checker_dependencies_sha256": {item.name: replay.digest(item) for item in key.parent.iterdir()}})
    treatment = tmp_path / "packet.json"
    write(treatment, {"format": "prompt-packet/1", "tasks": {tasks.load(spec)["sha256"]: packet}})
    launch = runner.start

    def start(command, cwd, env, out, err=None):
        if isinstance(command, list) and out.name in ("a.out", "b.out"):
            mode = "treatment" if combined in command else "control"
            assert env["PATH"].split(os.pathsep)[0] == str(tmp_path / "developer" / "bin")
            assert any(str(tmp_path / "affected") in arg.replace(chr(92) * 2, chr(92)) for arg in command)
            program = WORKER
            if worker == "claude-code":
                program = WORKER[:WORKER.rindex("print(json.dumps")] + """print(json.dumps({
                    "type": "result", "subtype": "success", "result": "done", "is_error": False,
                    "usage": {"input_tokens": 8, "output_tokens": 2}, "num_turns": 1}))"""
            command = [sys.executable, "-c", program, mode, "change" if changed else "same"]
        return launch(command, cwd, env, out, err)

    monkeypatch.setattr(runner, "start", start)

    def run(*args):
        return cli.run(list(args), stdin=io.StringIO(""), cwd=repo)

    assert run("init", "replay-fixture", "--a", "original", "--b", f"packet:{treatment}", "--worker", worker,
               "--worker-model", "fixture", "--judge", "none", "--cap", "100", "--scoring", "check", "--rule",
               "fixed:10", "--net-min", "0", "-y") == 0
    assert run("ab", "--task", str(spec), "--experiment", "replay-fixture", "--aa") == 0
    assert run("ab", "--task", str(spec), "--experiment", "replay-fixture", "--only", "b") == 0
    entries = log.read_entries(log.data_dir(cli.os.environ) / log.LOG_NAME)
    arms = [line["arms"] for line in entries if line["kind"] in ("aa", "run")]
    assert len(arms) == 2 and all("replay" not in arm for arm in arms[0].values())
    assert runs == [b"shipped", b"repaired"]
    arm = arms[1]["b"]
    assert arm["tokens"] == 10 and arm["check"]["passed"]
    assert arm["replay"]["reproduce"]["exit_code"] == 1 and arm["replay"]["reproduce"]["delivered"]
    assert arm["replay"]["verify"]["exit_code"] == 0 and arm["replay"]["verify"]["delivered"]
    assert arm["replay"]["verify"]["patch_sha256"] == hashlib.sha256(b"repaired").hexdigest()
    assert arm["replay"]["verified_final_patch"] is not changed
    key.with_name("shipped.py").write_bytes(b"replaced")
    with pytest.raises(UsageError, match="missing, changed or exposed"):
        tasks.load(spec)
