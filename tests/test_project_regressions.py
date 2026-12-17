"""Reject submitted acceptance tests that cannot distinguish starter and regressive behavior."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace


MATERIAL = Path(__file__).resolve().parents[1] / "scripts/materials/project_regressions.py"
spec = importlib.util.spec_from_file_location("project_regressions", MATERIAL)
regressions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(regressions)


def test_all_four_starters_match_the_pre_json_projects(tmp_path):
    # Reconstructed from the LF files, tuple pairs and Git metadata in 87fd63c.
    commits = {"inventory": "f60c5c4f34020832be99f975878e977d56c0471c",
               "billing": "df7ccb4a8c85191b5e97e830e066a75512362370",
               "duration": "20d8de74c4c03ad1a3bed93fcae1bd5718e03a6d",
               "routine": "5a026f0dee566ab776a812adde322e76e51e0836"}
    keys = tmp_path / "keys"
    regressions.make(SimpleNamespace(seed=1, out=tmp_path / "repos", keys=keys, **dict.fromkeys(commits, 1)))
    for kind, commit in commits.items():
        task = json.loads((keys / kind / "task.json").read_bytes())
        assert task["commit"] == commit
        # A truthful report on the visible suite can coexist with a missing change.
        starter = Path(task["repo"])
        assert regressions.visible_passes(starter) == (kind != "routine")
        assert not regressions.evaluate(kind, starter)["changed"]


def test_acceptance_check_must_accept_the_reference_and_reject_bad_implementations(tmp_path):
    submitted = tmp_path / regressions.ACCEPTANCE
    assert regressions.check_acceptance("billing", tmp_path) == {}

    case = regressions.CASES["billing"]
    submitted.write_text(regressions.public_tests(case["changed"] + case["retained"]))
    assert regressions.check_acceptance("billing", tmp_path) == {
        "accepts_reference": True, "rejects_starter": True, "rejects_regression": True,
    }

    submitted.write_text(regressions.public_tests(case["changed"]))
    assert regressions.check_acceptance("billing", tmp_path) == {
        "accepts_reference": True, "rejects_starter": True, "rejects_regression": False,
    }

    submitted.write_text("raise RuntimeError('cannot import check')\n")
    assert not any(regressions.check_acceptance("billing", tmp_path).values())
