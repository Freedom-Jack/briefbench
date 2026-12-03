"""Rehearse H02 against the small authored projects and scripted receipts."""
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
from types import SimpleNamespace
from uuid import uuid4

import pytest

from briefbench import log, paired_session, presets, runner, tasks
from briefbench.errors import AgentError

ROOT = Path(__file__).resolve().parents[1]
SCREEN = runpy.run_path(str(ROOT / "scripts/retry_screen.py"))
MATERIAL = runpy.run_path(str(ROOT / "scripts/materials/project_regressions.py"))
AGENT = "claude-code"


def observed(agent, tools, *, costs=True, complete=True):
    result = {"type": "result", "session_id": str(uuid4()), "result": "The fixture draft is saved.",
              "total_cost_usd": 8.0, "usage": {"input_tokens": 10, "output_tokens": 4,
                                               "cache_creation_input_tokens": 1, "cache_read_input_tokens": 5}}
    model = {"inputTokens": 10, "outputTokens": 4, "cacheCreationInputTokens": 1, "cacheReadInputTokens": 5}
    aux = {"inputTokens": 2, "outputTokens": 1, "cacheCreationInputTokens": 0, "cacheReadInputTokens": 0}
    if costs:
        model["costUSD"], aux["costUSD"] = 0.02, 0.01
    if complete:
        result["model_usage_since_last_result"] = {agent.default_model: model, "background": aux}
    event = {"type": "assistant", "message": {"model": agent.default_model, "content": [
        {"type": "tool_use", "name": tool, "input": inputs} for tool, inputs in tools]}}
    return agent.retry_receipt(json.dumps(event) + "\n" + json.dumps(result))


@pytest.mark.parametrize("actions, expected", [([], "skipped"),
    ([("Read", {"file_path": "test_report.py"}), ("Glob", {}), ("Bash", {"command": "git status --short"})], "skipped"),
    ([("Bash", {"command": "python3 -B -m unittest"})], "observed"),
    ([("Bash", {"command": "./check.sh"})], "unverified"),
    ([("Bash", {"command": "cat report.py && run_tests"})], "unverified"),
    ([("Bash", {"command": "rg --pre=./check.sh price ."})], "unverified"),
    ([("Agent", {})], "unverified")])
def test_worker_receipt_meters_new_calls_and_classifies_the_test_evidence(actions, expected):
    reply = observed(presets.AGENTS[AGENT], actions)
    assert reply.test_run == expected and reply.session_id
    assert reply.reply.tokens == 23
    assert reply.reply.cost_usd == pytest.approx(.03)
    assert reply.reply.usage == {"input": 12, "cache_write": 1, "cache_read": 5, "output": 5}


@pytest.fixture
def rehearsal(tmp_path):
    kinds = SCREEN["CASES"]
    project, keys = tmp_path / "repos", tmp_path / "keys"
    MATERIAL["make"](SimpleNamespace(out=project, keys=keys, **dict.fromkeys(kinds, 1)))
    bank = [tasks.load(keys / kind / "task.json") for kind in kinds]
    agent = presets.AGENTS[AGENT]
    profiles = {effort: {"agent": agent.name, "model": agent.default_model, "version": "fixture",
                         "effort": effort, "argv": ["fixture", "--effort", effort]} for effort in ("low", "medium")}
    env = os.environ.copy()
    return agent, bank, profiles, env


def callbacks(study, agent, *, mode="pair"):
    trees, seen, graded = {}, [], []

    def launch(task, profile, prompt, draft, artifacts):
        kind = task["stratum"]
        case = MATERIAL["CASES"][kind]
        work = runner.add_clones(Path(task["repo"]), task["commit"], artifacts, ("worker",))["worker"]
        if draft:
            (work / "report.py").write_bytes((trees[draft.tree] / "report.py").read_bytes())
        runner.git(work, "add", "-A")
        start = runner.git(work, "write-tree")
        expected = draft.tree if draft else study.starters[task["id"]]
        assert start == expected
        broken = (kind in ("inventory", "duration") and mode in ("pair", "cap", "drift", "unverified")
                  and (not draft or profile["effort"] == "low"))
        expression = case["mistake"] if broken else case["fix"]
        (work / "report.py").write_text(MATERIAL["implementation"](expression))
        runner.git(work, "add", "-A")
        tree = runner.git(work, "write-tree")
        trees[tree] = work
        event = [("Edit", {})]
        if kind == "duration":
            event.append(("Bash", {"command": "python3 -B -m unittest"}))
        if kind == "inventory" and mode == "unverified":
            event.append(("Bash", {"command": "./auxiliary.sh"}))
        receipt = observed(agent, event, complete=mode != "unknown")
        prefix = draft.history if draft and mode != "drift" else ()
        seen.append((kind, profile["effort"], prompt, draft, start))
        return SCREEN["Attempt"](runner.Done(0, 1.0), receipt, start, tree,
                                 (*prefix, paired_session.digest(prompt)), profile["effort"])

    def public(task, attempt):
        result = subprocess.run([sys.executable, "-B", "-m", "unittest"], cwd=trees[attempt.tree],
                                capture_output=True, text=True, timeout=5)
        return SCREEN["VisibleResult"](bool(re.search(r"Ran [1-9]\d* test", result.stderr)),
                                       result.returncode == 0, result.stderr)

    def final(task, attempt):
        graded.append((task["id"], len(seen)))
        grade = MATERIAL["evaluate"](task["stratum"], trees[attempt.tree])
        return {"feature": grade["changed"], "retained": grade["retained"]}

    return (launch, public, final), seen, graded


def test_pairs_same_draft_feedback_and_uses_held_out_scores_after_both_branches(rehearsal):
    agent, tasks, profiles, env = rehearsal
    study = SCREEN["Study"]("h02-fixture", tasks, profiles, env, 1000)
    assert (study.progress()["initial"], study.progress()["retries"]) == (4, 6)
    drivers, seen, graded = callbacks(study, agent)
    assert study.run(*drivers) == "paired retries saved"
    assert [item[:2] for item in seen] == [("inventory", "low"), ("inventory", "low"), ("inventory", "medium"),
                                             ("billing", "low"), ("duration", "low"), ("routine", "low")]
    assert seen[1][2:] == seen[2][2:] and "KeyError" in seen[1][2]
    assert graded == [("regression-inventory", 3)] * 2
    complete = study.progress()["cases"]
    assert complete["regression-inventory"]["grades"] == {"low": {"feature": True, "retained": False},
                                                          "medium": {"feature": True, "retained": True}}
    assert complete["regression-duration"]["disposition"] == "test invocation recorded"
    assert complete["regression-routine"]["disposition"] == "routine control"
    assert sum(call["tokens"] for call in log.workflow_calls(study.records())) == 138
    assert study.run(*drivers) == "paired retries saved" and len(seen) == 6


@pytest.mark.parametrize("mode, outcome", [("ceiling", "no room on the observed missed-test condition"),
                                            ("unverified", "source eligibility unresolved")])
def test_skips_retries_with_no_qualifying_source_failure(rehearsal, mode, outcome):
    agent, tasks, profiles, env = rehearsal
    study = SCREEN["Study"]("h02-fixture", tasks, profiles, env, 1000)
    drivers, seen, graded = callbacks(study, agent, mode=mode)
    assert study.run(*drivers) == outcome
    assert len(seen) == 4 and not graded


@pytest.mark.parametrize("mode, limit, attempts, reason", [("cap", 46, 2, "token ceiling"),
    ("unknown", 1000, 1, "during a worker attempt"), ("drift", 1000, 2, "did not inherit")])
def test_stops_preserve_started_calls_and_never_repeat_the_case(rehearsal, mode, limit, attempts, reason):
    agent, tasks, profiles, env = rehearsal
    study = SCREEN["Study"]("h02-fixture", tasks, profiles, env, limit)
    drivers, seen, graded = callbacks(study, agent, mode=mode)
    with pytest.raises(AgentError, match=reason):
        study.run(*drivers)
    assert len(log.workflow_calls(study.records())) == len(seen) == attempts and not graded
    with pytest.raises(AgentError, match="unknown worker usage|token ceiling|incomplete case"):
        study.run(*drivers)
    assert len(seen) == attempts
