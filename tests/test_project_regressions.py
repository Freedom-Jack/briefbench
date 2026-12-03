"""Reject submitted acceptance tests that cannot distinguish starter and regressive behavior."""
import importlib.util
from pathlib import Path


MATERIAL = Path(__file__).resolve().parents[1] / "scripts/materials/project_regressions.py"
spec = importlib.util.spec_from_file_location("project_regressions", MATERIAL)
regressions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(regressions)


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
