"""Exercise native rule delivery and receipts through the ordinary experiment runner."""
from dataclasses import replace
import io
import json
import os
from pathlib import Path
import shlex
import sys

import pytest

from briefbench import cli, presets, runner
from briefbench.log import read_entries


STUB = '''
import json, os, shlex, subprocess, sys
from pathlib import Path
from uuid import uuid4

args = sys.argv[1:]
if args == ["--version"]:
    print("fixture 1.0")
elif args == ["auth", "status"]:
    print('{"loggedIn":true,"authMethod":"claude.ai"}')
else:
    settings = json.loads(args[args.index("--settings") + 1])
    assert settings["hooks"]["UserPromptSubmit"][0]["hooks"][0]["onFailure"] == "block"
    mode = os.environ.get("FIXTURE_GUIDE", "ok")
    session = str(uuid4())
    def hook(event, **fields):
        callback = settings["hooks"][event][0]["hooks"][0]["command"]
        return subprocess.run(shlex.split(callback), text=True, capture_output=True, input=json.dumps(
            {"hook_event_name":event,"session_id":session,**fields})).returncode

    guide = (Path.cwd() / "CLAUDE.md").resolve()
    common = (Path.cwd() / "CLAUDE.local.md").resolve()
    assert guide.is_file() and common.is_file()
    excluded = settings["claudeMdExcludes"]
    assert str(guide) in settings["sandbox"]["filesystem"]["denyWrite"]
    if mode != "preflight" or "--init-only" not in args:
        assert hook("InstructionsLoaded",file_path=str(common),memory_type="Local",load_reason="session_start")==0
    if not excluded:
        assert hook("InstructionsLoaded",file_path=str(guide),memory_type="Project",load_reason="session_start")==0
    started = hook("SessionStart")
    if "--init-only" in args:
        sys.exit(0)
    assert started == 0
    prompt = args[args.index("--") + 1]
    if mode != "unmetered":
        assert hook("UserPromptSubmit",prompt=prompt)==0
    if mode == "unmetered":
        print(json.dumps({"type":"result","session_id":session,"result":"No work completed."}))
        sys.exit(0)
    # Concurrent controls must never append to the same file.
    calls = Path(os.environ["FIXTURE_GUIDE_CALLS"])
    calls.mkdir(exist_ok=True)
    with (calls / (session + ".json")).open("x") as stream:
        json.dump({"prompt":prompt,"native":not excluded,"session":session}, stream)
    Path("result.txt").write_text("native" if not excluded else "inline")
    model = next(a.split("=",1)[1] for a in args if a.startswith("--model="))
    main={"input_tokens":10,"output_tokens":5,"cache_creation_input_tokens":0,"cache_read_input_tokens":0}
    model_counts={"inputTokens":10,"outputTokens":5,"cacheCreationInputTokens":0,"cacheReadInputTokens":0,"costUSD":0.01}
    extra=model_counts | {"inputTokens":1,"outputTokens":1,"costUSD":0.001}
    print(json.dumps({"type":"assistant","message":{"model":model,"content":[]}}))
    print(json.dumps({"type":"result","session_id":session,"result":"Done", "usage":main,
                      "model_usage_since_last_result":{model:model_counts,"helper":extra}}))
'''


def command(repo, *args):
    out, error = io.StringIO(), io.StringIO()
    code = cli.run(list(args), cwd=repo, stdin=io.StringIO(""), stdout=out, stderr=error)
    return code, out.getvalue() + error.getvalue()


@pytest.fixture
def guide_trial(repo, tmp_path, monkeypatch):
    script = tmp_path / "stub.py"
    script.write_text(STUB)
    executable = tmp_path / "worker"
    executable.write_text("#!/bin/sh\nexec " + shlex.join([sys.executable, str(script)]) + ' "$@"\n')
    executable.chmod(0o700)
    agent = presets.AGENTS["claude-code"]
    monkeypatch.setitem(presets.AGENTS, agent.name, replace(agent, commands=(str(executable),)))
    calls = tmp_path / "calls"
    monkeypatch.setenv("FIXTURE_GUIDE_CALLS", str(calls))
    (repo / "docs").mkdir()
    guide = "Use the correct publishing label.\n"
    (repo / "docs/publishing.md").write_bytes(guide.encode())
    runner.git(repo, "add", "docs/publishing.md")
    runner.git(repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "Guide")
    path = tmp_path / "task.json"
    path.write_text(json.dumps({"format": 1, "id": "config", "set": "report-contracts/1", "repo": str(repo),
                                "prompt": "Write result.txt", "type": "code", "goal": "Produce the result",
                                "check": "test ! -e CLAUDE.md && test ! -e CLAUDE.local.md && test -f result.txt "
                                         "&& echo '{\"api_behavior\":true,\"publishing_contract\":true}'",
                                "check_metrics": ["api_behavior", "publishing_contract"]}))
    code, message = command(repo, "init", "native-guide", "--a", "original", "--b", "original",
                            "--worker", agent.name, "--worker-model", "fixture-model", "--worker-effort", "medium",
                            "--judge", "none", "--cap", "100", "--scoring", "check", "--rule", "fixed:10",
                            "--net-min", "0", "--native-guide", "-y")
    assert code == 0, message
    return repo, path, guide, calls


def test_native_launch_and_inline_controls_share_rule_bytes_and_keep_all_usage(guide_trial):
    repo, path, guide, calls = guide_trial
    args = ("ab", "--experiment", "native-guide", "--task", str(path))
    observed = []
    for options, count in ((("--aa",), 2), (("--only", "b"), 1)):
        before = set(calls.glob("*.json"))
        code, message = command(repo, *args, *options)
        assert code == 0, message
        added = set(calls.glob("*.json")) - before
        assert len(added) == count
        observed.extend(json.loads(p.read_bytes()) for p in added)
    assert len({row["session"] for row in observed}) == 3
    assert [row["native"] for row in observed] == [False, False, True]
    assert [row["prompt"] for row in observed] == ["Write result.txt\n\n" + guide] * 2 + ["Write result.txt"]
    lines = read_entries(Path(os.environ["BRIEFBENCH_HOME"]) / "log.jsonl")
    arms = [arm for row in lines for arm in row.get("arms", {}).values()]
    assert [arm["native_guide"]["placement"] for arm in arms] == ["inline", "inline", "native"]
    assert len({arm["native_guide"]["guide_sha256"] for arm in arms}) == 1
    assert all(arm["native_guide"]["verified"] and arm["check"]["passed"] and arm["tokens"] == 17 for arm in arms)
    assert all(arm["cost_usd"] == pytest.approx(.011) for arm in arms)


@pytest.mark.parametrize("mode,stage", [("preflight", "native-guide-preflight"), ("unmetered", "run")])
def test_native_guide_does_not_report_a_result_when_a_receipt_is_missing(guide_trial, monkeypatch, mode, stage):
    repo, path, _, calls = guide_trial
    monkeypatch.setenv("FIXTURE_GUIDE", mode)
    code, message = command(repo, "ab", "--experiment", "native-guide", "--task", str(path), "--only", "b")
    assert code != 0, message
    assert not calls.exists()
    [row] = read_entries(Path(os.environ["BRIEFBENCH_HOME"]) / "log.jsonl")
    assert row["kind"] == "failed" and row["stage"] == stage
    if mode == "unmetered":
        assert not row["arms"]["b"]["native_guide"]["verified"] and row["arms"]["b"]["tokens"] is None
