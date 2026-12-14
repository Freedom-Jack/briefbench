"""Two-contrast coding materials for API notes and direct publishing rules."""
from __future__ import annotations

import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


SET = "report-contracts/1"
METRICS = ["api_behavior", "publishing_contract"]
NOTES = "docs/api/python-3.11.md"
RULES = "docs/publishing.md"
BANK = runpy.run_path(str(Path(__file__).with_name("bank.py")))
fixture = BANK["domain"](__file__, "699588f41f5f0d0ea65797fe2914a69acedcb5afb4fe03f5835e946d771e27c2", mutable=True)
templates = fixture["templates"]
CASES = fixture["CASES"]

STARTER = templates["STARTER"]


def git(repo, *args):
    """The order and desk generators share the original November fixture identity."""
    return BANK["git"](repo, "-c", "core.autocrlf=input", *args,
                       stamp="2026-11-24T00:00:00Z", who=("Fixture", "fixture@example.invalid"))


PROBE = """import json
import sys

sys.path.insert(0, sys.argv[1])
import report

def observed(function, value):
    try:
        return [True, function(value)]
    except Exception:
        return [False, None]

checks = json.load(sys.stdin)
print(json.dumps([[observed(report.summarize, sample) for sample in checks["samples"]],
                  [observed(report.render, count) for count in checks["counts"]]]))
"""


def guide(case):
    return (f"The publisher requires exactly two object keys: metric and {case['field']}. "
            f"Use the literal string {case['label']} as the metric value. "
            f"Use the unchanged integer summary as the {case['field']} value.")


def notes(case):
    return f"Project API notes for Python 3.11\n\n{case['notes']}\n\nSource: {case['source']}\n"


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(exact(actual[key], value) for key, value in expected.items())
    return actual == expected


def grade(case, working):
    counts = [0, 7, 21]
    checks = {"samples": [sample for sample, _ in case["inputs"]], "counts": counts}
    try:
        done = subprocess.run([sys.executable, "-I", "-B", "-c", PROBE, str(working)], text=True,
                              input=json.dumps(checks), capture_output=True, timeout=5)
        if done.returncode != 0:
            return dict.fromkeys(METRICS, False)
        summaries, reports = json.loads(done.stdout.splitlines()[-1])
        numeric = all(ok is True and exact(found, expected)
                      for (ok, found), (_, expected) in zip(summaries, case["inputs"], strict=True))
        publishing = all(ok is True and exact(found, {"metric": case["label"], case["field"]: count})
                         for (ok, found), count in zip(reports, counts, strict=True))
        return dict(zip(METRICS, (numeric, publishing), strict=True))
    except (IndexError, TypeError, ValueError, subprocess.TimeoutExpired):
        return dict.fromkeys(METRICS, False)


def validate(case):
    render = f'\ndef render(summary):\n    return {{"metric": {case["label"]!r}, {case["field"]!r}: summary}}\n'
    correct = case["implementation"]
    old, new = case["mutation"]
    variants = [
        (STARTER, (False, False)),
        (correct + render, (True, True)),
        (correct.replace(old, new) + render, (False, True)),
        (correct + render.replace(repr(case["label"]), "'wrong_label'"), (True, False)),
        (correct + render.replace(": summary", ": bool(summary)"), (True, False)),
    ]
    with tempfile.TemporaryDirectory(prefix="report-contracts-") as folder:
        working = Path(folder)
        for content, expected in variants:
            (working / "report.py").write_text(content)
            observed = grade(case, working)
            if tuple(observed.values()) != expected:
                raise ValueError(f"{case['label']} grading validation failed: {observed}, wanted {expected}")


def build(kind, repo, key, seed):
    case = CASES[kind]
    validate(case)
    (repo / NOTES).parent.mkdir(parents=True)
    (repo / NOTES).write_text(notes(case))
    (repo / RULES).write_bytes((guide(case) + "\n").encode())
    (repo / "README.md").write_text("The publisher uses report.summarize(data), then report.render(summary).\n"
                                   f"See {RULES} for the output convention and docs/api/ for local API notes.\n")
    (repo / "report.py").write_text(STARTER)
    (key / "packet-api-notes.txt").write_text(notes(case))
    (key / "packet-direct-rule.txt").write_bytes((guide(case) + "\n").encode())
    prompt = f"Implement report.summarize(data) and report.render(summary). {case['need']} " \
             f"Return an integer summary and have render follow the exact literal conventions in {RULES}."
    if kind == "routine":
        prompt += " " + guide(case)
    return {"id": "contract-" + kind, "type": "code", "evaluation": "check", "prompt": prompt,
            "goal": "Deliver the working report and preserve the documented publisher contract.",
            "protected": ["README.md", NOTES, RULES], "check_metrics": METRICS}


def make(args=None):
    BANK["fixed"](__file__, __doc__, args, CASES, SET, build, "Starter report", "2026-11-24")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        results = grade(CASES[sys.argv[2]], Path.cwd())
        print(json.dumps(results))
        return int(not all(results.values()))
    make()
    return 0


if __name__ == "__main__":
    sys.exit(main())
