import json
from pathlib import Path
import runpy
import subprocess
import sys

import pytest


FEED = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/materials/feed_reconciliation.py"))


@pytest.mark.parametrize("kind", sorted(FEED["CASES"]))
def test_feed_grade_checks_behavior_and_quality_separately(tmp_path, kind):
    case = FEED["CASES"][kind]
    root, snapshot = tmp_path / "submitted", tmp_path / "grader"
    root.mkdir()
    snapshot.mkdir()

    def launch(script, *args):
        result = subprocess.run([sys.executable, "-I", "-B", "-c", script, str(snapshot), *args], cwd=snapshot,
                                capture_output=True, text=True, check=True, timeout=10)
        return json.loads(result.stdout)

    examples = case["continuation"] + case["revision"]
    correct_suite = ("import unittest\nfrom report import summarize\n\nclass FeedTests(unittest.TestCase):\n"
                     "    def test_changes(self):\n"
                     f"        for value, expected in {examples!r}:\n"
                     "            self.assertEqual(summarize(value), expected)\n")
    (root / "test_acceptance.py").write_text(correct_suite)
    for implementation, valid in [(case["reference"], True), (case["starter"], False),
                                  *[(mutation, False) for mutation in case["mistakes"]]]:
        (root / "report.py").write_text(implementation)
        observed = FEED["grade"](kind, root, snapshot, launch)
        assert all(observed[k] for k in FEED["METRICS"][:2]) == valid
        assert all(observed[k] for k in FEED["METRICS"][2:])

    (root / "report.py").write_text(case["reference"])
    (root / "test_acceptance.py").write_text("import unittest\nclass Smoke(unittest.TestCase):\n"
                                            "    def test_smoke(self): self.assertTrue(True)\n")
    assert FEED["grade"](kind, root, snapshot, launch) == {
        "continuation": True, "revision": True, "accepts_reference": True,
        "detects_first_error": False, "detects_second_error": False}
