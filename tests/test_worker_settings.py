"""Explicit settings change the worker invocation, never the request or the hidden evaluation."""
import io
import json
import os
from pathlib import Path

import pytest

from briefbench import cli, presets
from briefbench.log import read_entries


def command(args, cwd):
    output, error = io.StringIO(), io.StringIO()
    code = cli.run(args, stdin=io.StringIO(""), stdout=output, stderr=error, cwd=cwd)
    return code, output.getvalue(), error.getvalue()


def initialize(repo, *extra):
    return command(["init", "settings", "--a", "original", "--b", "original", "--worker", "codex",
                    "--worker-model", "baseline", "--worker-effort", "medium", "--judge", "none", "--cap", "50",
                    "--scoring", "check", "--rule", "fixed:10", "--net-min", "0", "--pin-versions", "-y", *extra], repo)


def frozen():
    return json.loads((Path(os.environ["BRIEFBENCH_HOME"]) / "experiments/settings.json").read_text())


def task(tmp_path, repo):
    path = tmp_path / "task.json"
    path.write_text(json.dumps({"format": 1, "id": "settings-1", "set": "demo/1", "repo": str(repo),
                                "prompt": "Write result.txt", "type": "code", "goal": "Produce the file",
                                "check": "test -f result.txt"}))
    return path


def test_settings_are_applied_frozen_and_logged_without_rewriting(agents, repo, tmp_path):
    code, _, error = initialize(repo, "--b-worker-model", "alternative", "--b-worker-effort", "high")
    assert code == 0, error
    exp = frozen()
    assert exp["workers"]["a"]["model"] == "baseline"
    assert exp["workers"]["b"]["model"] == "alternative"
    assert exp["workers"]["b"]["effort"] == "high"
    assert agents() == []
    code, _, error = command(["ab", "--experiment", "settings", "--task", str(task(tmp_path, repo))], repo)
    assert code == 0, error
    calls = agents()
    assert len(calls) == 2 and all(c["role"] == "worker" for c in calls)
    assert {next(a for a in c["argv"] if a.startswith("--model=")) for c in calls} == {
        "--model=baseline", "--model=alternative"}
    assert {next(a for a in c["argv"] if a.startswith("model_reasoning_effort=")) for c in calls} == {
        'model_reasoning_effort="medium"', 'model_reasoning_effort="high"'}
    row = read_entries(Path(os.environ["BRIEFBENCH_HOME"]) / "log.jsonl")[-1]
    assert row["prompts"]["a"] == row["prompts"]["b"] == "Write result.txt"
    assert row["arms"]["a"]["worker"] == exp["workers"]["a"]
    assert row["arms"]["b"]["worker"] == exp["workers"]["b"]
    assert row["workers"] == exp["workers"]
    assert row["task"]["headless"] == []
    assert all(not c["keys"] for c in calls)


def test_noise_controls_use_a_settings_in_both_arms(agents, repo, tmp_path):
    assert initialize(repo, "--b-worker-model", "alternative", "--b-worker-effort", "xhigh")[0] == 0
    code, _, error = command(["ab", "--experiment", "settings", "--aa", "--task", str(task(tmp_path, repo))], repo)
    assert code == 0, error
    for call in agents():
        assert "--model=baseline" in call["argv"]
        assert 'model_reasoning_effort="medium"' in call["argv"]
    row = read_entries(Path(os.environ["BRIEFBENCH_HOME"]) / "log.jsonl")[-1]
    assert row["arms"]["a"]["worker"] == row["arms"]["b"]["worker"]
    assert row["workers"]["a"] == row["workers"]["b"]


def test_isolated_git_profile_is_frozen_applied_to_both_workers_and_logged(agents, repo, tmp_path, monkeypatch):
    original = str(tmp_path / "personal.gitconfig")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", original)
    assert initialize(repo, "--worker-environment", "isolated-git/1")[0] == 0
    profile = {"profile": "isolated-git/1", "variables": {"GIT_CONFIG_GLOBAL": os.devnull}}
    assert frozen()["worker_environment"] == profile
    assert command(["ab", "--experiment", "settings", "--aa", "--task", str(task(tmp_path, repo))], repo)[0] == 0
    assert [call["env"]["GIT_CONFIG_GLOBAL"] for call in agents()] == [os.devnull, os.devnull]
    row = read_entries(Path(os.environ["BRIEFBENCH_HOME"]) / "log.jsonl")[-1]
    assert row["worker_environment"] == profile
    assert os.environ["GIT_CONFIG_GLOBAL"] == original


def test_frozen_worker_environment_drift_stops_before_workers(agents, repo, tmp_path):
    assert initialize(repo, "--worker-environment", "isolated-git/1")[0] == 0
    exp = frozen()
    exp["worker_environment"]["variables"]["GIT_CONFIG_GLOBAL"] = str(tmp_path / "other")
    path = Path(os.environ["BRIEFBENCH_HOME"]) / "experiments/settings.json"
    path.write_text(json.dumps(exp))
    code, _, error = command(["ab", "--experiment", "settings", "--task", str(task(tmp_path, repo))], repo)
    assert code != 0 and "frozen worker environment differs" in error
    assert agents() == []


def test_changed_frozen_arm_settings_are_refused_before_calls(agents, repo, tmp_path):
    assert initialize(repo, "--b-worker-effort", "high")[0] == 0
    exp = frozen()
    exp["workers"]["b"]["effort"] = "low"
    path = Path(os.environ["BRIEFBENCH_HOME"]) / "experiments/settings.json"
    path.write_text(json.dumps(exp))
    code, _, error = command(["ab", "--experiment", "settings", "--task", str(task(tmp_path, repo))], repo)
    assert code != 0 and "settings changed" in error
    assert agents() == []


@pytest.mark.parametrize("value", ["default", "ultra", 'high" -c unsafe=true', "unknown"])
def test_unresolved_or_unmetered_efforts_fail_before_execution(agents, repo, value):
    code, _, error = initialize(repo, "--b-worker-effort", value)
    assert code != 0 and "supported single-agent effort" in error
    assert agents() == []


@pytest.mark.parametrize("name", ["codex", "claude-code"])
@pytest.mark.parametrize("prompt", ["--effort", 'model_reasoning_effort="low"'])
def test_effort_configuration_preserves_literal_prompt_arguments(name, prompt):
    agent = presets.AGENTS[name]
    argv = agent.argv("fake", "task-worker", model="explicit", effort="high", prompt=prompt, deny="[]")
    assert argv[-1] == prompt
    assert argv[argv.index("--") + 1] == prompt
