"""Native dispatch, metering and repair handoff are different from spelling a slash command."""
import io
import json
import os
from pathlib import Path

import pytest

from briefbench import cli, score
from briefbench.log import read_entries


def command(args, repo):
    out, err = io.StringIO(), io.StringIO()
    code = cli.run(args, cwd=repo, stdin=io.StringIO(""), stdout=out, stderr=err)
    return code, out.getvalue(), err.getvalue()


def setup(repo, tmp_path):
    code, _, err = command(["init", "review", "--a", "original", "--b", "original", "--worker", "codex",
        "--worker-model", "explicit", "--worker-effort", "medium", "--b-worker-review", "--judge", "none",
        "--scoring", "check", "--rule", "fixed:10", "--net-min", "0", "--cap", "100", "-y"], repo)
    assert code == 0, err
    path = tmp_path / "task.json"
    path.write_text(json.dumps({"format": 1, "id": "hidden-id", "repo": str(repo), "type": "code",
                               "prompt": "Write result.txt", "goal": "HIDDEN-GOAL", "check": "test -f result.txt"}))
    return path


def records():
    return read_entries(Path(os.environ["BRIEFBENCH_HOME"]) / "log.jsonl")


def test_native_review_uses_real_subcommand_then_passes_findings_and_counts_both_calls(agents, repo, tmp_path):
    task = setup(repo, tmp_path)
    code, _, err = command(["ab", "--experiment", "review", "--task", str(task)], repo)
    assert code == 0, err
    calls, row = agents(), records()[-1]
    review = next(c for c in calls if c["role"] == "reviewer")
    argv = review["argv"]
    assert argv[0] == "exec" and "review" in argv and "--commit" in argv
    assert argv[argv.index("--commit") + 1] == row["repo"]["commit"]
    assert 'review_model="explicit"' in argv
    assert 'model_reasoning_effort="medium"' in argv
    assert "HIDDEN-GOAL" not in str(argv)
    assert len(calls) == 3 and all(not c["keys"] for c in calls)
    assert row["task"]["native_review"]["completed"] is True
    assert row["prompts"]["a"] == "Write result.txt"
    assert row["prompts"]["b"].startswith("Write result.txt\n")
    assert "diagnostic_review" in row["prompts"]["b"]
    assert row["arms"]["b"]["preparation"]["tokens"] == 80
    assert score._cost(row["arms"]["b"], "tokens") == row["arms"]["b"]["tokens"] + 80


def test_unmetered_review_stops_before_repair_and_noise_controls_skip_review(agents, repo, tmp_path, monkeypatch):
    task = setup(repo, tmp_path)
    assert command(["ab", "--experiment", "review", "--task", str(task), "--aa"], repo)[0] == 0
    assert len(agents()) == 2 and all(c["role"] == "worker" for c in agents())
    monkeypatch.setenv("FAKE_REVIEW_UNKNOWN", "1")
    code, _, _ = command(["ab", "--experiment", "review", "--task", str(task)], repo)
    assert code != 0 and len(agents()) == 3
    row = records()[-1]
    assert row["kind"] == "failed" and row["stage"] == "native-review" and row["arms"] == {}
    assert row["task"]["headless"][0]["tokens"] is None
