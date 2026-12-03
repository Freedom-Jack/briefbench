"""Small brownfield projects with existing tests and independently graded changes."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

SET = "project-regressions/1"
TESTS = "test_report.py"
ACCEPTANCE = "test_acceptance.py"
CASES = {
    "inventory": {
        "request": "Add reserved entries to the inventory total alongside posted entries. Continue excluding drafts "
                   "and ignoring entries with no units; posted returns are negative movements.",
        "body": 'sum(row.get("units", 0) for row in rows if row["state"] == "posted")',
        "fix": 'sum(row.get("units", 0) for row in rows if row["state"] in ("posted", "reserved"))',
        "mistake": 'sum(row["units"] for row in rows if row["state"] in ("posted", "reserved"))',
        "public": [([{"state": "posted"}, {"state": "posted", "units": -4}], -4)],
        "changed": [([{"state": "reserved", "units": 11}, {"state": "draft", "units": 99}], 11)],
        "retained": [([{"state": "posted", "units": -9}, {"state": "posted"}], -9)],
    },
    "billing": {
        "request": "Include settled credits in the net billing total as negative cents. Keep excluding pending "
                   "entries and ignore unknown entry kinds. Settled charges are positive cents.",
        "body": 'sum(row["cents"] for row in rows if row["settled"] and row["kind"] == "charge")',
        "fix": 'sum(row["cents"] * (1 if row["kind"] == "charge" else -1) for row in rows '
               'if row["settled"] and row["kind"] in ("charge", "credit"))',
        "mistake": 'sum(row["cents"] * (1 if row["kind"] == "charge" else -1) for row in rows if row["settled"])',
        "public": [([{"kind": "unknown", "cents": 4, "settled": True}], 0)],
        "changed": [([{"kind": "credit", "cents": 19, "settled": True},
                      {"kind": "credit", "cents": 99, "settled": False}], -19)],
        "retained": [([{"kind": "unknown", "cents": 90, "settled": True},
                       {"kind": "charge", "cents": 72, "settled": True}], 72)],
    },
    "duration": {
        "request": "Count seconds from both finished and canceled jobs in the usage report. Keep ignoring running "
                   "jobs and treat a negative duration as zero for each counted job.",
        "body": 'sum(max(0, row["seconds"]) for row in rows if row["state"] == "finished")',
        "fix": 'sum(max(0, row["seconds"]) for row in rows if row["state"] in ("finished", "canceled"))',
        "mistake": 'sum(row["seconds"] for row in rows if row["state"] in ("finished", "canceled"))',
        "public": [([{"state": "finished", "seconds": -4}, {"state": "finished", "seconds": 8}], 8)],
        "changed": [([{"state": "canceled", "seconds": 13}, {"state": "running", "seconds": 90}], 13)],
        "retained": [([{"state": "finished", "seconds": -13}, {"state": "canceled", "seconds": 32}], 32)],
    },
    "routine": {
        "request": "Change the report divisor from two to three. Keep returning the floor of the integer division "
                   "of the number of rows. Continue counting rows even when they are identical.",
        "body": 'len(rows) // 2',
        "fix": 'len(rows) // 3',
        "public": [([], 0), ([{}, {}, {}, {}, {}, {}, {}], 2)],
        "changed": [([{}] * 9, 3)],
        "retained": [([{}] * 2, 0), ([], 0)],
    },
}


def implementation(expression):
    return f"def summarize(rows):\n    return {expression}\n"


def public_tests(cases):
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


def git(repo, *args):
    env = os.environ | {f"GIT_{role}_{field}": value
                        for role in ("AUTHOR", "COMMITTER")
                        for field, value in (("NAME", "Fixture"), ("EMAIL", "fixture@example.invalid"),
                                             ("DATE", "2026-11-24T00:00:00Z"))}
    return subprocess.check_output(["git", *args], cwd=repo, env=env, text=True).strip()


def make(args):
    out, keys = args.out.resolve(), args.keys.resolve()
    keys.mkdir(parents=True, exist_ok=True)
    script = keys / Path(__file__).name
    shutil.copyfile(__file__, script)
    digest = hashlib.sha256(script.read_bytes()).hexdigest()
    selected = [kind for kind in CASES if getattr(args, kind)]
    for kind in selected:
        validate(kind)
        repo, key = out / kind, keys / kind
        repo.mkdir(parents=True)
        key.mkdir()
        case = CASES[kind]
        (repo / "README.md").write_text("The public API is report.summarize(rows). It returns an integer.\n"
                                      "Existing regression tests run with python3 -B -m unittest.\n")
        (repo / "report.py").write_text(implementation(case["body"]))
        (repo / TESTS).write_text(public_tests(case["public"]))
        git(repo, "init", "-q")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "Starter reporting project")
        cmd = [str(Path(sys.executable).resolve()), "-I", str(script), "check", kind]
        task = {"format": 1, "id": f"regression-{kind}", "set": SET, "stratum": kind, "type": "code",
                "repo": str(repo), "commit": git(repo, "rev-parse", "HEAD"),
                "prompt": "Update report.summarize(rows). " + case["request"],
                "goal": "Implement the requested change while preserving the stated behavior.",
                "protected": ["README.md", TESTS], "check": shlex.join(cmd),
                "check_metrics": ["changed", "retained", "accepts_reference", "rejects_starter", "rejects_regression"],
                "generator_sha256": digest, "checker_sha256": digest, "evaluation": "check"}
        (key / "task.json").write_text(json.dumps(task, indent=2) + "\n")
    (keys / "tasks.txt").write_text("".join(kind + "/task.json\n" for kind in selected))


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        root = Path.cwd()
        results = evaluate(sys.argv[2], root)
        print(json.dumps(results | check_acceptance(sys.argv[2], root)))
        return int(not all(results.values()))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["make"])
    parser.add_argument("--seed", type=int, required=True, help="Recipe identity. Cases are fixed by stratum.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keys", type=Path, required=True)
    for kind in CASES:
        parser.add_argument(f"--{kind}", type=int, choices=(0, 1), default=0)
    make(parser.parse_args())
    return 0


if __name__ == "__main__":
    sys.exit(main())
