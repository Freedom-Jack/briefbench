"""Exercise blinded review and metering with a stand-in worker and scripted receipts."""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
import tomllib
from types import SimpleNamespace

import pytest

from briefbench import log, presets, runner, tasks
from briefbench.errors import AgentError, ConfigError, UsageError

screen = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/retail_review_screen.py"))
RECIPE = {"name": "retail-review-test", "worker": {"agent": "codex", "model": "fixture", "effort": "medium"},
          "max_tokens": 600, "timeout_minutes": 1}


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


def test_full_length_report_and_capture_errors_are_distinct(tmp_path):
    read_report = screen["report_text"]
    assert read_report(tmp_path, []) is None
    memo = tmp_path / "report.md"
    content = "A complete quarterly memo. " * 500
    assert len(content.encode()) > 12_000
    memo.write_text(content)
    assert read_report(tmp_path, []) == content.strip()
    memo.write_bytes(b"x" * (screen["REPORT_BYTES"] + 1))
    with pytest.raises(AgentError, match="128 KiB"):
        read_report(tmp_path, [])
    memo.write_bytes(b"\xff")
    with pytest.raises(AgentError, match="UTF-8"):
        read_report(tmp_path, [])


@pytest.fixture
def setup(tmp_path, repo, agents, monkeypatch):
    env = dict(os.environ)
    data = log.data_dir(env)
    raw = data / "campaigns" / "raw.csv"
    raw.parent.mkdir(parents=True)
    raw.write_text("fixture only\n")
    keys = tmp_path / "keys"
    checksum = hashlib.sha256(raw.read_bytes()).hexdigest()
    write(keys / "input.json", {"file": "raw.csv", "sha256": checksum})
    cases = []
    for kind in ("quarterly", "routine"):
        folder = keys / kind
        write(folder / "rubric.json", {"task": kind})
        task = folder / "task.json"
        write(task, {"format": 1, "id": f"retail-{kind}", "set": "retail-review/1", "stratum": kind,
                     "prompt": f"Write the {kind} report.", "goal": "Useful memo.", "type": "analysis", "check": "false",
                     "evaluation": "human", "protected": ["README.md"], "rubric": "rubric.json",
                     "repo": str(repo), "commit": runner.head(repo)})
        cases.append(tasks.load(task))
    agent = presets.AGENTS["codex"]
    worker = screen["worker_settings"](RECIPE, env)
    study = screen["Study"](RECIPE, cases, env, worker)
    factory = screen["factory"](agent, agent.find(), worker, env)
    calls = []
    raw_start = runner.start

    def start(command, cwd, environ, out, err=None):
        if isinstance(command, list) and out.name == "worker.out":
            stages = cwd.parent / "inputs" / "transactions.csv"
            rewritten = "--output-schema" in command[:-1]
            supplied = not rewritten and "../inputs/transactions.csv" in command[-1]
            assert supplied == stages.is_file()
            if supplied:
                profile = next(c for c in command[:-1] if c.startswith("permissions.briefbench="))
                fs = tomllib.loads(profile)["permissions"]["briefbench"]["filesystem"]
                assert stages.read_bytes() == raw.read_bytes() and fs[str(stages)] == "read"
            assert environ.get("BRIEFBENCH_HOME") is None
            calls.append(supplied)
            text = "From ../inputs/transactions.csv." if supplied else "From the summaries."
            if rewritten:
                assert "Original request" in command[-1]
                task = "quarterly" if "quarterly report" in command[-1] else "routine"
                payload = {key: "Scripted proposal" for key in screen["REWRITE_FIELDS"]}
                payload["request"] = f"Use ../inputs/transactions.csv to make the same {task} report, with an independent check."
                event = {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(payload)}}
                code = f"print({json.dumps(event)!r});"
            else:
                code = f"from pathlib import Path; Path('report.md').write_text({text!r});"
            if "UNKNOWN_USAGE" not in os.environ:
                code += "print('{\"type\":\"turn.completed\",\"usage\":{\"input_tokens\":7,\"output_tokens\":3}}')"
            command = [sys.executable, "-c", code]
        return raw_start(command, cwd, environ, out, err)

    monkeypatch.setattr(runner, "start", start)
    return study, factory, calls


def approve(study):
    study.approve_rubric({"rubric_sha256": study.rubric_hash, "reviewer": "Scripted reviewer", "accepted": True})


def verdict(packet, adequate, reviewer="Scripted reviewer"):
    return {"packet_sha256": packet["packet_sha256"], "reviewer": reviewer,
            "grades": {item["label"]: dict.fromkeys(screen["CRITERIA"], adequate)
                       | {"guessed_detail": None, "reason": "Fixture grade."}
                       for item in packet["reports"]}}


@pytest.mark.parametrize("ceiling", [False, True])
def test_blind_control_review_is_required_before_any_treatment(setup, ceiling):
    study, factory, calls = setup
    study.capture("controls", factory)
    assert calls == []
    approve(study)
    study.capture("controls", factory)
    study.capture("treatment", factory)
    assert calls == [False] * 4
    assert study.state()["stage"] == "Awaiting blinded control grades"
    path = study.packet()
    control = json.loads(path.read_text())
    assert study.packet() == path
    assert len(control["reports"]) == 4
    assert all(set(item) == {"label", "task", "report"} for item in control["reports"])
    assert all(item["report"] == "From the summaries." for item in control["reports"])
    bad = verdict(control, ceiling)
    bad["grades"].pop(next(iter(bad["grades"])))
    with pytest.raises(UsageError, match="each blinded report"):
        study.review(bad)
    study.review(verdict(control, ceiling))
    study.capture("treatment", factory)
    if ceiling:
        assert study.state()["stage"] == "No room on the human source-task grades" and len(calls) == 4
        return
    assert calls == [False] * 4 + [True] * 2
    treatment = json.loads(study.packet().read_text())
    assert len(treatment["reports"]) == 6
    assert sum(item["report"] == "From the transaction extract." for item in treatment["reports"]) == 2
    study.review(verdict(treatment, True, reviewer="Scripted final reviewer"))
    assert study.state()["stage"] == "Human review complete"
    assert sum(row["tokens"] for row in log.workflow_calls(study.records())) == 60
    with pytest.raises(UsageError, match="immutable"):
        study.review(verdict(treatment, False, reviewer="Scripted final reviewer"))


def test_unknown_usage_stops_the_batch_without_a_retry(setup, monkeypatch):
    study, factory, calls = setup
    approve(study)
    monkeypatch.setenv("UNKNOWN_USAGE", "yes")
    with pytest.raises(AgentError, match="stopped"):
        study.capture("controls", factory)
    assert study.state()["stage"] == "Stopped for unknown worker usage"
    with pytest.raises(AgentError, match="unknown"):
        study.capture("controls", factory)
    assert calls == [False]


def test_packet_change_is_rejected(setup):
    study, factory, calls = setup
    approve(study)
    study.capture("controls", factory)
    path = study.packet()
    packet = json.loads(path.read_text())
    saved = verdict(packet, False)
    packet["reports"][0]["report"] = "Edited after delivery."
    write(path, packet)
    with pytest.raises(ConfigError, match="saved blind packet differs"):
        study.review(saved)


def test_usage_ceiling_still_allows_review_of_saved_controls(setup):
    original, factory, calls = setup
    study = screen["Study"](RECIPE | {"max_tokens": 40}, original.cases, original.env, original.worker)
    approve(study)
    study.capture("controls", factory)
    assert study.state()["stage"] == "Stopped at the comparison token ceiling"
    packet = json.loads(study.packet().read_text())
    study.review(verdict(packet, False))
    with pytest.raises(AgentError, match="token ceiling"):
        study.capture("treatment", factory)
    assert calls == [False] * 4


def test_report_with_a_source_identifier_stays_out_of_the_blind_packet(tmp_path):
    (tmp_path / "report.md").write_text("One individual key: " + "a" * 64)
    with pytest.raises(AgentError, match="transaction identifier"):
        screen["report_text"](tmp_path, ())


def test_reviewer_can_grade_saved_reports_after_worker_is_unavailable(setup, monkeypatch, capsys):
    study, factory, _calls = setup
    approve(study)
    study.capture("controls", factory)
    packet = json.loads(study.packet().read_text())
    grades = study.home / "reviewer.json"
    write(grades, verdict(packet, False))
    agent = presets.AGENTS["codex"]
    monkeypatch.setitem(presets.AGENTS, "codex", replace(agent, bundled=(), commands=()))
    action = SimpleNamespace(action="record", file=grades)
    assert screen["human_action"](RECIPE, study.cases, action, study.env) == 0
    state, controls, treatments, _tokens = screen["counts"](RECIPE, study.cases, study.env, 150000)
    assert (state, controls, treatments) == ("Frozen worker unavailable or changed before execution", 0, 2)
    options = SimpleNamespace(plan=True, full=False, anyway=False, limit=0, allow_unknown_usage=False, max_tokens=None)
    assert screen["run"](RECIPE, study.cases, options, study.env, None, 150000) == 0
    assert "Frozen worker unavailable" in capsys.readouterr().out


def methods_study(original):
    return screen["Study"](RECIPE | {"human_review": "retail-methods"}, original.cases, original.env, original.worker)


def methods_verdict(study, adequate, reviewer="Scripted reviewer", **exceptions):
    packet = json.loads(study.packet().read_text())
    return {"packet_sha256": packet["packet_sha256"], "reviewer": reviewer,
            "grades": {item["label"]: dict.fromkeys(study.criteria, adequate) | exceptions
                       | {"guessed_instruction": None, "reason": "Fixture grade."} for item in packet["reports"]}}


def audit_verdict(study, confirmed):
    evidence = study.tool_audit()
    return {"phase": evidence["phase"], "auditor": "Scripted auditor",
            "observations": {pair: {"sha256": row["sha256"], "database": confirmed, "statistics": confirmed,
                                    "reason": "Fixture observation."} for pair, row in evidence["transcripts"].items()}}


def test_retail_claims_share_controls_and_need_distinct_audited_evidence(setup):
    original, factory, calls = setup
    study = methods_study(original)
    approve(study)
    study.capture("controls", factory, "methods")
    study.capture("controls", factory, "decisions")
    assert calls == [True] * 4
    with pytest.raises(UsageError, match="locked R06 report grades"):
        study.tool_audit()
    study.review(methods_verdict(study, True))
    assert study.state()["stages"] == {"decisions": "No room on the human source-task grades",
                                      "methods": "Awaiting private control tool audit"}
    audit = audit_verdict(study, False)
    key = next(iter(audit["observations"]))
    bad = json.loads(json.dumps(audit))
    bad["observations"][key]["sha256"] = "wrong"
    with pytest.raises(UsageError, match="matching transcript digest"):
        study.tool_audit(bad)
    study.tool_audit(audit)
    study.capture("decisions", factory)
    study.capture("methods", factory)
    assert calls == [True] * 6
    assert len(json.loads(study.packet().read_text())["reports"]) == 6
    with pytest.raises(UsageError, match="independent of the control-only grading"):
        study.review(methods_verdict(study, True))
    with pytest.raises(UsageError, match="locked R06 report grades"):
        study.tool_audit()
    study.review(methods_verdict(study, True, reviewer="Scripted final reviewer"))
    assert study.state()["stages"]["methods"] == "Awaiting private treatment tool audit"
    study.tool_audit(audit_verdict(study, True))
    assert study.state()["stages"]["methods"] == "Human review complete"
    captures = study.state()["captures"]
    assert len({row["input_sha256"] for row in captures.values()}) == 1
    assert captures["retail-quarterly-a1"]["prompt_sha256"] == captures["retail-quarterly-a2"]["prompt_sha256"]
    assert captures["retail-quarterly-a1"]["prompt_sha256"] != captures["retail-quarterly-methods"]["prompt_sha256"]
    assert len(log.workflow_calls(study.records())) == 6


def test_unknown_usage_in_decision_treatment_preserves_ready_methods_comparison(setup, monkeypatch):
    original, factory, calls = setup
    study = methods_study(original)
    approve(study)
    study.capture("controls", factory)
    study.review(methods_verdict(study, False))
    study.tool_audit(audit_verdict(study, False))
    monkeypatch.setenv("UNKNOWN_USAGE", "yes")
    with pytest.raises(AgentError, match="stopped"):
        study.capture("decisions", factory)
    monkeypatch.delenv("UNKNOWN_USAGE")
    assert study.state()["stages"] == {"decisions": "Stopped for unknown worker usage",
                                      "methods": "Ready for treatment workers"}
    study.capture("methods", factory)
    assert len(calls) == 7
    assert len(json.loads(study.packet().read_text())["reports"]) == 6


def test_joint_packet_mixes_both_treatments_with_the_shared_controls(setup):
    original, factory, calls = setup
    study = methods_study(original)
    approve(study)
    study.capture("controls", factory)
    study.review(methods_verdict(study, False))
    study.tool_audit(audit_verdict(study, False))
    study.capture("decisions", factory)
    with pytest.raises(UsageError, match="no completed and ungraded"):
        study.packet()
    study.capture("methods", factory)
    packet = json.loads(study.packet().read_text())
    assert len(packet["reports"]) == len(calls) == 8
    assert all(set(item) == {"label", "task", "report"} for item in packet["reports"])
    study.review(methods_verdict(study, True, reviewer="Scripted final reviewer"))
    assert study.state()["stages"]["decisions"] == "Human review complete"


@pytest.mark.parametrize("ceiling", [False, True])
def test_depth_reuses_controls_and_executes_only_the_exact_fidelity_reviewed_request(setup, ceiling):
    original, factory, calls = setup
    recipe = RECIPE | {"human_review": "retail-methods", "depth_rewrite": True}
    study = screen["Study"](recipe, original.cases, original.env, original.worker)
    approve(study)
    study.capture("controls", factory, "decisions")
    study.capture("controls", factory, "depth")
    assert calls == [True] * 4
    study.review(methods_verdict(study, ceiling))
    study.rewrite(factory)
    if ceiling:
        assert study.state()["stages"]["depth"] == "No room on the human source-task grades"
        assert not study.state()["pending"]["rewrites"] and calls == [True] * 4
        return
    study.capture("depth", factory)
    assert calls == [True] * 4 + [False] * 2
    path = study.fidelity_packet()
    packet = json.loads(path.read_text())
    bad = dict.fromkeys(screen["FIDELITY"], False) | {"reason": "Expanded fixture request."}
    fine = dict.fromkeys(screen["FIDELITY"], True) | {"reason": "Original fixture preserved."}
    receipt = {"packet_sha256": packet["packet_sha256"], "reviewer": "Scripted fidelity reader",
               "grades": {"retail-quarterly": fine, "retail-routine": bad}}
    study.record_fidelity(receipt)
    study.capture("depth", factory)
    state = study.state()
    assert set(state["captures"]) & set(study.slots("depth")) == {"retail-quarterly-depth"}
    rewrite = state["rewrites"]["retail-quarterly-rewrites"]
    assert state["captures"]["retail-quarterly-depth"]["prompt_sha256"] == rewrite["request_sha256"]
    assert calls == [True] * 4 + [False] * 2 + [True]
    assert state["stages"]["methods"] == "Awaiting private control tool audit"
    final = json.loads(study.packet("depth-final").read_text())
    assert len(final["reports"]) == 3 and all(item["task"] == "retail-quarterly" for item in final["reports"])
    grades = {item["label"]: dict.fromkeys(study.criteria_for("depth-final"), True) | {"reason": "Fixture", "guessed_instruction": None}
              for item in final["reports"]}
    with pytest.raises(UsageError, match="rewrite review and other final packets"):
        study.review({"packet_sha256": final["packet_sha256"], "reviewer": receipt["reviewer"], "grades": grades})
    study.review({"packet_sha256": final["packet_sha256"], "reviewer": "Scripted blind outcome reader", "grades": grades})
    assert study.state()["stages"]["depth"] == "Human review complete"
    study.tool_audit(audit_verdict(study, False))
    study.capture("decisions", factory)
    study.capture("methods", factory)
    peer = json.loads(study.packet("final").read_text())
    assert len(peer["reports"]) == 8
    assert all("depth" not in rubric["comparison_criteria"] for rubric in peer["rubric"].values())
    peer_grades = {item["label"]: dict.fromkeys(study.criteria_for("final"), True)
                   | {"reason": "Fixture", "guessed_instruction": None} for item in peer["reports"]}
    with pytest.raises(UsageError, match="other final packets"):
        study.review({"packet_sha256": peer["packet_sha256"], "reviewer": "Scripted blind outcome reader", "grades": peer_grades})
    study.review({"packet_sha256": peer["packet_sha256"], "reviewer": "Different blind reviewer", "grades": peer_grades})
    assert study.state()["stages"]["decisions"] == "Human review complete"


def test_unknown_rewrite_usage_stops_r11_before_its_next_call(setup, monkeypatch):
    original, factory, calls = setup
    recipe = RECIPE | {"human_review": "retail-methods", "depth_rewrite": True}
    study = screen["Study"](recipe, original.cases, original.env, original.worker)
    approve(study)
    study.capture("controls", factory, "depth")
    study.review(methods_verdict(study, False))
    monkeypatch.setenv("UNKNOWN_USAGE", "yes")
    with pytest.raises(AgentError, match="successful, metered result"):
        study.rewrite(factory)
    state = study.state()
    assert calls == [True] * 4 + [False]
    assert state["stages"]["depth"] == "Stopped for unknown worker usage"
    assert state["stages"]["decisions"] == "Ready for treatment workers"
