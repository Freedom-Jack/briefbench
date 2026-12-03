import hashlib
import io
import json
import sys

import pytest

from briefbench import cli, feedback, log, runner, tasks
from briefbench.errors import UsageError


EXPECTED = {"Q2": {"count": 2, "signed": -10, "customers": 1}}


def write(path, value):
    path.write_text(json.dumps(value))


def test_receipt_is_atomic_numeric_and_one_time(tmp_path):
    request, receipt = (tmp_path / name for name in (feedback.SUBMISSION, feedback.RECEIPT))
    key = tmp_path / "private.json"
    write(key, EXPECTED)
    with feedback.observe({"b": tmp_path}, {"expected": EXPECTED, "fields": ["count", "signed"]}) as (poll, records):
        request.symlink_to(key)
        poll({"b"})
        assert records["b"]["observed_requests"] == 0 and not receipt.exists()
        request.unlink()
        write(request, {"Q2": {"count": 2, "signed": 10, "customers": 7}})
        poll({"b"})
        expected_receipt = {"status": "checked", "matches": {"Q2": {"count": True, "signed": False}}}
        assert json.loads(receipt.read_text()) == expected_receipt
        write(request, EXPECTED)
        poll({"b"})
        assert json.loads(receipt.read_text()) == expected_receipt
        write(tmp_path / feedback.FINAL, EXPECTED)
    assert records["b"]["observed_requests"] == 2
    assert records["b"]["delivered"] and records["b"]["revised_report"]
    assert records["b"]["response"] == expected_receipt


@pytest.mark.parametrize("failure", ["late", "collision", "wrong_shape"])
def test_failed_delivery_preserves_the_reason(tmp_path, failure):
    with feedback.observe({"b": tmp_path}, {"expected": EXPECTED, "fields": ["signed"]}) as (poll, states):
        request = EXPECTED if failure != "wrong_shape" else {"Q2": {"count": True, "signed": -10, "customers": 1}}
        write(tmp_path / feedback.SUBMISSION, request)
        if failure == "collision":
            (tmp_path / feedback.RECEIPT).write_text("pretend")
        poll(set() if failure == "late" else {"b"})
    state = states["b"]
    assert state["observed_requests"] == 1
    assert state["delivered"] == (failure == "wrong_shape")
    assert state["response"]["status"] == ("invalid_schema" if failure == "wrong_shape" else "checked")
    if failure == "collision":
        assert (tmp_path / feedback.RECEIPT).read_text() == "pretend"


WORKER = """
import json, sys, time
from pathlib import Path
Path('validation-request.json').write_text(json.dumps({"Q2": {"count": 2, "signed": 10, "customers": 1}}))
receipt = Path('validation-response.json')
for _ in range(20 if sys.argv[1] == 'treatment' else 3):
    if receipt.exists():
        break
    time.sleep(.05)
assert receipt.exists() == (sys.argv[1] == 'treatment')
if receipt.exists():
    assert json.loads(receipt.read_text())['matches']['Q2']['signed'] is False
Path('appendix.json').write_text(json.dumps({"Q2": {"count": 2, "signed": -10, "customers": 1}}))
print(json.dumps({'type': 'turn.completed', 'usage': {'input_tokens': 8, 'output_tokens': 2}}))
"""


def test_normal_bench_trial_delivers_only_to_matching_packet(tmp_path, repo, agents, monkeypatch):
    data = tmp_path / "keys"
    data.mkdir()
    original, packet = "Prepare the appendix.", "Request independent feedback."
    combined = f"{original}\n\n{packet}\n"
    contract = data / "feedback.json"
    write(contract, {"expected": EXPECTED, "fields": ["signed"],
                     "prompt_sha256": hashlib.sha256(combined.encode()).hexdigest()})
    spec = data / "task.json"
    write(spec, {"format": 1, "id": "feedback-case", "set": "fixture/1", "stratum": "quarterly",
                 "repo": str(repo), "commit": runner.head(repo), "type": "code", "prompt": original,
                 "goal": "correct figures", "check": "printf '%s\\n' '{\"report\": true}'",
                 "check_metrics": ["report"], "feedback": "feedback.json",
                 "checker_dependencies_sha256": {"feedback.json": hashlib.sha256(contract.read_bytes()).hexdigest()},
                 "feedback_observer_sha256": feedback.fingerprint()})
    treatment = data / "packet.json"
    write(treatment, {"format": "prompt-packet/1", "tasks": {tasks.load(spec)["sha256"]: packet}})
    launch = runner.start

    def start(command, cwd, env, out, err=None):
        if isinstance(command, list) and out.name in ("a.out", "b.out"):
            mode = "treatment" if command[-1] == combined else "control"
            command = [sys.executable, "-c", WORKER, mode]
        return launch(command, cwd, env, out, err)

    monkeypatch.setattr(runner, "start", start)

    def run(*args):
        return cli.run(list(args), stdin=io.StringIO(""), cwd=repo)

    assert run("init", "feedback-fixture", "--a", "original", "--b", f"packet:{treatment}", "--worker", "codex",
               "--worker-model", "fixture", "--judge", "none", "--cap", "100", "--scoring", "check", "--rule",
               "fixed:10", "--net-min", "0", "-y") == 0
    assert run("ab", "--task", str(spec), "--experiment", "feedback-fixture", "--aa") == 0
    assert run("ab", "--task", str(spec), "--experiment", "feedback-fixture", "--only", "b") == 0
    observed = log.read_entries(log.data_dir(cli.os.environ) / log.LOG_NAME)
    arms = [line["arms"] for line in observed if line["kind"] in ("aa", "run")]
    assert len(arms) == 2 and all("feedback" not in arm for arm in arms[0].values())
    assert arms[1]["b"]["feedback"]["delivered"] and arms[1]["b"]["feedback"]["revised_report"]
    assert arms[1]["b"]["tokens"] == 10 and arms[1]["b"]["check"]["passed"]
    contract.write_text("{}")
    with pytest.raises(UsageError, match="missing, changed or exposed"):
        tasks.load(spec)
