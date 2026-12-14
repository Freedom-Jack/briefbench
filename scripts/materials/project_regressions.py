"""Small brownfield projects with existing tests and independently graded changes."""
from __future__ import annotations

import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

SET = "project-regressions/1"
TESTS = "test_report.py"
ACCEPTANCE = "test_acceptance.py"
BANK = runpy.run_path(str(Path(__file__).with_name("bank.py")))
fixture = BANK["domain"](__file__, "203b512ece803581cdfbc6f041045e23b3b60a8cddef2d439b7975ff6ac0e0db", mutable=True)
CASES = fixture["CASES"]


def implementation(expression):
    return f"def summarize(rows):\n    return {expression}\n"


def public_tests(cases):
    # JSON stores pairs as arrays. The original starter used tuples around lists of rows.
    cases = [tuple(pair) for pair in cases]
    return ("import unittest\nfrom report import summarize\n\n\nclass ReportTests(unittest.TestCase):\n"
            "    def test_report(self):\n"
            f"        for rows, expected in {cases!r}:\n"
            "            with self.subTest(rows=rows):\n"
            "                self.assertEqual(summarize(rows), expected)\n")


def evaluate(kind, root):
    case = CASES[kind]
    probe = """import json, sys
sys.path.insert(0, sys.argv[1])
from report import summarize
for name, examples in json.load(sys.stdin).items():
    passed = True
    for rows, expected in examples:
        try:
            actual = summarize(rows)
            passed &= type(actual) is int and actual == expected
        except Exception:
            passed = False
    print(f'{name}:{passed}')
"""
    outcomes = {"changed": case["changed"], "retained": case["retained"]}
    cmd = [sys.executable, "-I", "-B", "-c", probe, str(root)]
    result = subprocess.run(cmd, input=json.dumps(outcomes), text=True, capture_output=True, timeout=10)
    return {name: result.returncode == 0 and f"{name}:True" in result.stdout.splitlines() for name in outcomes}


def visible_passes(root):
    return subprocess.run([sys.executable, "-B", "-m", "unittest"], cwd=root, capture_output=True, timeout=10).returncode == 0


def validate(kind):
    case = CASES[kind]
    with tempfile.TemporaryDirectory(prefix="project-regressions-") as tmp:
        root = Path(tmp)
        (root / TESTS).write_text(public_tests(case["public"]))
        report = root / "report.py"
        report.write_text(implementation(case["body"]))
        if evaluate(kind, root)["changed"]:
            raise ValueError(f"Starter already passes the requested change: {kind}")
        report.write_text(implementation(case["fix"]))
        if not visible_passes(root) or not all(evaluate(kind, root).values()):
            raise ValueError(f"Reference fails desired or retained behavior: {kind}")
        if mistake := case.get("mistake"):
            report.write_text(implementation(mistake))
            if visible_passes(root) or evaluate(kind, root) != {"changed": True, "retained": False}:
                raise ValueError(f"The known regression does not exercise both graders: {kind}")


def check_acceptance(kind, root):
    """Run a submitted check against independent implementations of the public API."""
    submitted = root / ACCEPTANCE
    if submitted.is_symlink() or not submitted.is_file() or submitted.stat().st_size > 65536:
        return {}
    case = CASES[kind]
    scores = {}
    for metric, expression in (("accepts_reference", case["fix"]), ("rejects_starter", case["body"]),
                               ("rejects_regression", case.get("mistake"))):
        if expression is None:
            continue
        with tempfile.TemporaryDirectory(prefix="review-generated-test-") as tmp:
            project = Path(tmp)
            shutil.copyfile(submitted, project / ACCEPTANCE)
            (project / "report.py").write_text(implementation(expression))
            try:
                result = subprocess.run([sys.executable, "-B", "-m", "unittest", "test_acceptance"],
                                        cwd=project, capture_output=True, text=True, timeout=4)
            except subprocess.TimeoutExpired:
                scores[metric] = False
                continue
            # An import crash or empty suite is not evidence of a meaningful rejection.
            ran_tests = "\nRan 0 tests" not in result.stderr and "\nRan " in result.stderr
            outcome = result.returncode == 0 if metric == "accepts_reference" else "FAIL: " in result.stderr
            scores[metric] = ran_tests and outcome
    return scores


def build(kind, repo, key, seed):
    validate(kind)
    case = CASES[kind]
    (repo / "README.md").write_bytes(b"The public API is report.summarize(rows). It returns an integer.\n"
                                    b"Existing regression tests run with python3 -B -m unittest.\n")
    (repo / "report.py").write_bytes(implementation(case["body"]).encode())
    (repo / TESTS).write_bytes(public_tests(case["public"]).encode())
    return {"id": "regression-" + kind, "type": "code", "evaluation": "check",
            "prompt": "Update report.summarize(rows). " + case["request"],
            "goal": "Implement the requested change while preserving the stated behavior.",
            "protected": ["README.md", TESTS],
            "check_metrics": ["changed", "retained", "accepts_reference", "rejects_starter", "rejects_regression"]}


def make(args=None):
    BANK["fixed"](__file__, __doc__, args, CASES, SET, build, "Starter reporting project", "2026-11-24")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        root = Path.cwd()
        results = evaluate(sys.argv[2], root)
        print(json.dumps(results | check_acceptance(sys.argv[2], root)))
        return int(not all(results.values()))
    make()
    return 0


if __name__ == "__main__":
    sys.exit(main())
