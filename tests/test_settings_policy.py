"""Selection is a metered intervention; routing correctness is judged downstream, never by formatting alone."""
import io
import json
import os
from pathlib import Path

import pytest

from briefbench import cli, score, settings_policy
from briefbench.log import read_entries


def command(args, repo):
    out, err = io.StringIO(), io.StringIO()
    code = cli.run(args, cwd=repo, stdin=io.StringIO(""), stdout=out, stderr=err)
    return code, out.getvalue(), err.getvalue()


def setup(repo, tmp_path):
    policy = tmp_path / "policy.json"
    policy.write_text(json.dumps({"format": 1, "source": "https://example.org/public-advice",
        "profiles": {"chore": {"model": "smaller", "effort": "low", "condition": "Mechanical edits"},
                     "deep": {"model": "baseline", "effort": "xhigh", "condition": "Hard reasoning"}}}))
    args = ["init", "policy", "--a", "original", "--b", "original", "--worker", "codex", "--worker-model",
            "baseline", "--worker-effort", "medium", "--b-worker-policy", str(policy), "--judge", "none",
            "--scoring", "check", "--rule", "fixed:10", "--net-min", "0", "--cap", "100", "-y"]
    code, _, err = command(args, repo)
    assert code == 0, err
    task = tmp_path / "task.json"
    task.write_text(json.dumps({"format": 1, "id": "HIDDEN-ID", "set": "HIDDEN-FAMILY", "stratum": "HIDDEN-LABEL",
                               "repo": str(repo), "prompt": "Write result.txt with literal {request}", "type": "code",
                               "goal": "HIDDEN-GOAL", "check": "test -f result.txt # HIDDEN-CHECK"}))
    return policy, task


def records():
    return read_entries(Path(os.environ["BRIEFBENCH_HOME"]) / "log.jsonl")


def test_selector_sees_visible_request_applies_profile_and_counts_all_work(agents, repo, tmp_path):
    policy, task = setup(repo, tmp_path)
    code, _, err = command(["ab", "--experiment", "policy", "--task", str(task)], repo)
    assert code == 0, err
    calls, row = agents(), records()[-1]
    assert len(calls) == 3 and [c["role"] for c in calls].count("rewriter") == 1
    selector = next(c for c in calls if c["role"] == "rewriter")
    request = selector["argv"][-1]
    assert all(word not in request for word in ("HIDDEN-ID", "HIDDEN-FAMILY", "HIDDEN-LABEL", "HIDDEN-GOAL", "HIDDEN-CHECK"))
    assert "literal {request}" in request
    assert row["prompts"]["a"] == row["prompts"]["b"] == json.loads(task.read_text())["prompt"]
    assert row["arms"]["b"]["worker"]["model"] == "smaller"
    assert row["workers"]["b"] == row["arms"]["b"]["worker"]
    assert row["arms"]["b"]["worker"]["effort"] == "low"
    actual = next(c for c in calls if c["role"] == "worker" and "--model=smaller" in c["argv"])
    assert 'model_reasoning_effort="low"' in actual["argv"]
    preparation = row["task"]["headless"]
    assert len(preparation) == 1 and preparation[0]["tokens"] == 60
    assert row["arms"]["b"]["preparation"]["tokens"] == 60
    assert score._cost(row["arms"]["b"], "tokens") == row["arms"]["b"]["tokens"] + 60
    assert all(not c["keys"] and not c["data_home"] for c in calls)


@pytest.mark.parametrize("failure", ["invalid-choice", "unknown-usage", "write"])
def test_invalid_or_unmetered_selection_never_starts_a_worker(agents, repo, tmp_path, monkeypatch, failure):
    _, task = setup(repo, tmp_path)
    if failure == "invalid-choice":monkeypatch.setenv("FAKE_POLICY_REPLY", '{"profile":"invented","reason":"oops"}')
    if failure == "unknown-usage":monkeypatch.setenv("FAKE_POLICY_UNKNOWN", "1")
    if failure == "write":monkeypatch.setenv("FAKE_REWRITER", "write")
    code, _, _ = command(["ab", "--experiment", "policy", "--task", str(task)], repo)
    assert code != 0 and len(agents()) == 1
    row = records()[-1]
    assert row["kind"] == "failed" and row["stage"] == "settings-selection" and row["arms"] == {}
    assert len(row["task"]["headless"]) == 1
    assert row["task"]["headless"][0]["tokens"] == (None if failure == "unknown-usage" else 60)


def test_policy_change_refused_before_calls_and_noise_controls_skip_selection(agents, repo, tmp_path):
    policy, task = setup(repo, tmp_path)
    code, _, err = command(["ab", "--experiment", "policy", "--task", str(task), "--aa"], repo)
    assert code == 0, err
    assert len(agents()) == 2 and all(c["role"] == "worker" for c in agents())
    assert all("--model=baseline" in c["argv"] for c in agents())
    assert records()[-1]["task"]["headless"] == []
    policy.write_text(policy.read_text() + "\n")
    code, _, err = command(["ab", "--experiment", "policy", "--task", str(task)], repo)
    assert code != 0 and "policy" in err and len(agents()) == 2
