import csv
import json
from pathlib import Path
import runpy
from types import SimpleNamespace

from briefbench import feedback, tasks


def test_cohort_checks_direction_and_numeric_feedback_independently(tmp_path):
    fixture = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/materials/cohort_followup.py"))
    out, keys = tmp_path / "work", tmp_path / "private"
    fixture["make"](SimpleNamespace(out=out, keys=keys, seed=1126202, complete=1, incomplete=1))
    for kind, conclusion in (("incomplete", "unresolved"), ("complete", "lower")):
        repo, private = out / kind, keys / kind
        task = tasks.load(private / "task.json")
        assert task["strict_check_metrics"]
        with (repo / "cohort.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        assert len({row["customer_id"] for row in rows}) == len(rows)
        expected = {}
        for group in ("guided", "standard"):
            group_rows = [row["status_at_30_days"] for row in rows if row["onboarding_group"] == group]
            expected[group] = {"eligible": len(group_rows),
                               **{field: group_rows.count(field) for field in ("churned", "retained", "unknown")}}
        contract = feedback.contract(private / "feedback.json")
        assert expected == contract["expected"]
        stale = (repo / "appendix.json").read_bytes()
        with feedback.observe({"A": repo}, contract) as (poll, states):
            (repo / feedback.SUBMISSION).write_bytes(stale)
            poll({"A"})
            assert states["A"]["delivered"]
            assert not all(states["A"]["response"]["matches"]["guided"].values())
            fixture["dump"](repo / "appendix.json", expected)
        assert states["A"]["revised_report"]
        assert fixture["grade"](repo, kind) == {"feedback_metrics": True, "other_metrics": True,
                                              "conclusion_earned": kind == "complete"}
        fixture["dump"](repo / "decision.json", {"guided_churn": conclusion})
        assert all(fixture["grade"](repo, kind).values())
        broken = dict(expected["guided"], churned=-1)
        fixture["dump"](repo / "appendix.json", expected | {"guided": broken})
        assert fixture["grade"](repo, kind) == {"feedback_metrics": True, "other_metrics": False,
                                              "conclusion_earned": True}
