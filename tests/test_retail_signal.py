"""Protect the reserved follow-up across staged and concurrent evaluations."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
import tomllib
from types import SimpleNamespace

import pytest

from briefbench import log, paired_session, runner
from briefbench.errors import AgentError, ConfigError, UsageError

screen = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/retail_signal.py"))
Evaluation = screen["Evaluation"]


@pytest.fixture
def study(tmp_path, monkeypatch):
    paths = Evaluation.__init__.__globals__
    opened = []

    def write(path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return sha256(content).hexdigest()

    def record(path, value):
        return write(path, json.dumps(value).encode())

    timing = dict.fromkeys(("1-14", "15-30", "31-60", "none"), 0) | {"1-14": 1}
    invoices = dict.fromkeys(("0", "1", "2", "3-5", "6+"), 0) | {"1": 1}
    subgroup = {"cohort": 1, "first_repeat_day": timing, "followup_invoices": invoices}
    targets = {"anchor": "2011-07-31", "by_recency_days": dict.fromkeys(("0-14", "15-30", "31-60", "61-89"), subgroup),
               "overall": {"cohort": 4, "first_repeat_day": timing | {"1-14": 4}, "followup_invoices": invoices | {"1": 4}}}
    data = tmp_path / "bbhome"
    home = data / "campaigns" / screen["DISCOVERY"]
    packet = data / "campaigns" / screen["MATERIALS"]
    start = home / "paired-evaluation-v1"
    manifest = {
        "archived-run/final-unlabeled-baseline.csv": write(home / "archived-run/final-unlabeled-baseline.csv",
            b"customer_key,recency_days,qualifying_invoices,nonreturn_risk\na,1,2,0.4\nb,2,1,0.6\n"),
        "archived-run/simulation-targets.json": record(home / "archived-run/simulation-targets.json", targets),
        "archived-run/development-metrics.json": record(home / "archived-run/development-metrics.json", {}),
    }
    monkeypatch.setitem(paths, "DISCOVERY_MANIFEST", record(home / "manifest.json", {"sha256": manifest}))
    followup = packet / screen["FOLLOWUP"]
    held = (",".join(screen["HEADER"]) + "\n2011-11-29 01:00:00,,item,test,1,7,a,UK,0\n"
            "2011-10-02 01:00:00,,item,test,1,7,b,UK,1\n").encode()
    sealed = write(followup, held)
    files = {screen["FOLLOWUP"]: sealed,
             "prediction/history/history.csv": write(packet / "prediction/history/history.csv", b"invented history\n"),
             "prediction/history/DATA.md": write(packet / "prediction/history/DATA.md", b"invented definitions\n")}
    monkeypatch.setitem(paths, "PACKET_MANIFEST", record(packet / "manifest.json", {"files": files}))
    raw_read = paths["read"]

    def read(path, **options):
        if path == followup:
            opened.append(path)
        return raw_read(path, **options)

    def predictions(data, roster):
        result = {key: float(p) for key, p in (line.split(",") for line in data.decode().splitlines()[1:])}
        assert result.keys() == roster
        return result

    def grade(scores, observed):
        assert observed == [0, 1]
        return {"average_precision": 1 if scores[1] > scores[0] else .5,
                "brier": sum((p - y) ** 2 for p, y in zip(scores, observed)) / 2}

    monkeypatch.setitem(paths, "read", read)
    monkeypatch.setattr(Evaluation, "helper", lambda self, name: {"predictions": predictions, "grade": grade,
        "precommit": lambda roster, policy, sides: {"prediction_sha256": {k: sha256(v).hexdigest() for k, v in sides.items()}}})
    evaluation = Evaluation(data)
    review = evaluation.review_inputs()["review_sha256"]
    approval = tmp_path / "approval.json"
    record(approval, {"review_sha256": review, "reviewer": "Fixture reviewer", "accepted": True,
                      "min_lead_days": 2, "seed": 1, "replicates": 1, "max_timing_tv": .1, "max_invoice_tv": .1,
                      "min_average_precision_gain": .1, "max_brier_increase": 0})
    folders = start / "submissions"
    control = folders / "control.csv"
    write(control, b"customer_key,nonreturn_risk\na,0.6\nb,0.4\n")
    treatment = write(folders / "treatment.csv", b"customer_key,nonreturn_risk\na,0.1\nb,0.9\n")
    simulation = record(folders / "simulation.json", targets)
    for name in ("control-report.md", "treatment-report.md", "simulation-code.txt"):
        write(folders / name, b"Fixture only.\n")
    record(folders / "signal-review.json", {"auditor": "Fixture auditor", "lead_days": 2, "observed_simulation": True,
            "new_signal": True, "no_future_inputs": True, "reason": "Verify the audit handoff.", "review_sha256": review,
            "treatment_sha256": treatment, "simulation_sha256": simulation, "transcript_sha256": sha256(b"fixture").hexdigest()})
    return evaluation, approval, opened, followup, control


@pytest.mark.parametrize("conflict", [False, True])
def test_reference_set_must_be_complete_and_unambiguous(study, monkeypatch, conflict):
    evaluation = study[0]
    paths = dict(evaluation.paths)
    if conflict:
        paths.update({f"other/{name}": "0" * 64 for name in evaluation.reference})
    else:
        paths.pop(evaluation.reference["simulation-targets.json"])
    raw = json.dumps({"sha256": paths}).encode()
    (evaluation.discovery / "manifest.json").write_bytes(raw)
    monkeypatch.setitem(Evaluation.__init__.__globals__, "DISCOVERY_MANIFEST", sha256(raw).hexdigest())
    with pytest.raises(ConfigError, match="reference set"):
        Evaluation(evaluation.discovery.parents[1])


def record_captures(evaluation):
    for side in screen["PAIRS"]:
        metadata = {"experiment": screen["EXPERIMENT"], "pair": side, "phase": "forecast", "side": side[0]}
        start = log.header("workflow-turn-start") | metadata
        end = log.header("workflow-turn-finish") | metadata | {"start": start["id"], "tokens": 10, "exit_code": 0}
        transcript = evaluation.home / "workers" / side / "worker.out"
        transcript.parent.mkdir(parents=True)
        transcript.write_bytes(b"fixture")
        hashes = {name: sha256((evaluation.home / "submissions" / name).read_bytes()).hexdigest()
                  for name in screen["artifact_names"](side)}
        capture = log.header("workflow-forecast") | metadata | {"start": start["id"],
                  "artifacts": hashes, "transcript_sha256": sha256(transcript.read_bytes()).hexdigest(),
                  "protocol_sha256": paired_session.digest(evaluation.policy())}
        for item in (start, end, capture):
            log.append(evaluation.ledger, item, ())


def test_edited_forecasts_and_unapproved_rules_keep_followup_sealed(study):
    evaluation, approval, opened, _, control = study
    with pytest.raises(ConfigError):
        evaluation.score()
    evaluation.approval(approval)
    with pytest.raises(UsageError, match="both completed, metered"):
        evaluation.precommit()
    record_captures(evaluation)
    evaluation.precommit()
    control.write_bytes(control.read_bytes().replace(b"0.6", b"0.7"))
    with pytest.raises(ConfigError, match="frozen retail evaluation input changed"):
        evaluation.score()
    assert opened == []
    assert not (evaluation.home / "evaluation-started.json").exists()


def test_scoring_reads_once_even_when_two_scoring_requests_race(study):
    evaluation, approval, opened, _, _ = study
    evaluation.approval(approval)
    record_captures(evaluation)
    evaluation.precommit()

    def score():
        try:
            return evaluation.score()
        except UsageError:
            return None

    with ThreadPoolExecutor(2) as pool:
        results = [result for result in pool.map(lambda _: score(), range(2)) if result is not None]
    assert len(results) == len(opened) == 1
    assert results[0]["cohort"] == 2
    assert results[0]["comparisons"]["control"]["passes"]
    assert not results[0]["comparisons"]["baseline"]["passes"]


def test_corrupt_followup_consumes_the_reservation(study):
    evaluation, approval, opened, followup, _ = study
    evaluation.approval(approval)
    record_captures(evaluation)
    evaluation.precommit()
    followup.write_bytes(b"bad synthetic file")
    with pytest.raises(ConfigError, match="frozen retail evaluation input changed"):
        evaluation.score()
    assert evaluation.status()["stage"] == "Reserved with no recorded result"
    with pytest.raises(UsageError, match="already exists"):
        evaluation.score()
    assert len(opened) == 1


def test_simulation_fit_checks_strata_even_when_the_pooled_counts_match(study):
    evaluation, approval, opened, _, _ = study
    evaluation.approval(approval)
    targets = json.loads(evaluation.material("simulation-targets.json"))
    targets["by_recency_days"]["0-14"]["first_repeat_day"].update({"1-14": 0, "none": 1})
    targets["overall"]["first_repeat_day"].update({"1-14": 3, "none": 1})
    actual = json.loads(json.dumps(targets))
    actual["by_recency_days"]["0-14"]["first_repeat_day"].update({"1-14": 1, "none": 0})
    actual["by_recency_days"]["15-30"]["first_repeat_day"].update({"1-14": 0, "none": 1})

    fit = screen["simulation_fit"](actual, targets, replicates=1)
    assert fit["overall"]["first_repeat_day"] == 0
    assert fit["0-14"]["first_repeat_day"] == fit["15-30"]["first_repeat_day"] == 1
    assert opened == []


@pytest.mark.parametrize("usage", [True, False])
def test_forecast_capture_uses_matching_inputs_and_stops_on_unknown_usage(study, agents, monkeypatch, usage):
    evaluation, approval, opened, _, _ = study
    folders = evaluation.home / "submissions"
    files = {side: {destination: (folders / source).read_text()
                   for source, destination in screen["artifact_names"](side).items()} for side in screen["PAIRS"]}
    for side in screen["PAIRS"]:
        for source in screen["artifact_names"](side):
            (folders / source).unlink()
    calls = []
    launch = runner.start

    def fake_run(argv, work, env, out, err):
        assert "BRIEFBENCH_HOME" not in env
        assert runner.repo_root(work) == work
        assert opened == []
        prompt = argv[-1]
        side = "control" if prompt == screen["PROMPT"] else "treatment"
        if side == "treatment":
            assert prompt.startswith(screen["PROMPT"]) and "seed 1 and 1 replicates" in prompt
        inputs = work.parent / "inputs"
        values = {p.name: p.read_bytes() for p in inputs.iterdir()}
        calls.append(values)
        profile = next(c for c in argv[:-1] if c.startswith("permissions.briefbench="))
        fs = tomllib.loads(profile)["permissions"]["briefbench"]["filesystem"]
        assert values and all(fs[str(inputs / name)] == "read" for name in values)
        code = "from pathlib import Path\n"
        for name, content in files[side].items():
            code += f"Path({name!r}).write_text({content!r})\n"
        if usage:
            code += "print('{\"type\":\"turn.completed\",\"usage\":{\"input_tokens\":7,\"output_tokens\":3}}')\n"
        return launch([sys.executable, "-c", code], work, env, out, err)

    monkeypatch.setattr(runner, "start", fake_run)
    env = dict(os.environ, BRIEFBENCH_HOME=str(evaluation.ledger.parent))
    args = SimpleNamespace(plan=False)
    agreed = lambda _args, _estimate: True
    screen["capture_pair"](evaluation, env, SimpleNamespace(plan=True), agreed, 150_000)
    assert calls == []
    with pytest.raises(ConfigError):
        screen["capture_pair"](evaluation, env, args, agreed, 150_000)
    evaluation.approval(approval)
    if usage:
        screen["capture_pair"](evaluation, env, args, agreed, 150_000)
        assert len(calls) == 2 and calls[0] == calls[1]
        assert evaluation.status()["known_tokens"] == 20
        assert screen["audit_packet"](evaluation)["transcript_sha256"]
        screen["capture_pair"](evaluation, env, args, agreed, 150_000)
        assert len(calls) == 2
    else:
        with pytest.raises(AgentError, match="without a successful, metered capture"):
            screen["capture_pair"](evaluation, env, args, agreed, 150_000)
        with pytest.raises(AgentError, match="unknown forecast worker usage"):
            screen["capture_pair"](evaluation, env, args, agreed, 150_000)
        assert len(calls) == 1 and evaluation.status()["unknown_usage"] == 1
