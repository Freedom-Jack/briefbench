"""Two-contrast coding materials for API notes and direct publishing rules."""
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


SET = "report-contracts/1"
METRICS = ["api_behavior", "publishing_contract"]
NOTES = "docs/api/python-3.11.md"
RULES = "docs/publishing.md"
CASES = {
    "config": {
        "need": "Count active INI sections whose effective Description contains a literal percent sign. "
                "Include inherited descriptions, apply overrides, and exclude the DEFAULT section. "
                "An absent Description does not count.",
        "source": "https://docs.python.org/3.11/library/configparser.html#configparser.ConfigParser",
        "notes": "Setting interpolation=None on ConfigParser returns percent characters literally. "
                 "Named sections can inherit options from DEFAULT. sections() excludes DEFAULT.",
        "label": "percent_description_sections", "field": "count",
        "implementation": """from configparser import ConfigParser

def summarize(data):
    config = ConfigParser(interpolation=None)
    config.read_string(data)
    return sum("%" in config.get(section, "description", fallback="") for section in config.sections())
""",
        "mutation": ("ConfigParser(interpolation=None)", "ConfigParser()"),
        "inputs": [
            ("[DEFAULT]\nDescription = 5% allowance\n[East]\n[West]\nDescription = flat\n", 1),
            ("[Days]\nDescription = 10%% code\n[Nights]\nDescription = plain\n[Weekend]\n", 1),
            ("[Empty]\n", 0),
        ],
    },
    "csv": {
        "need": "Count records of exactly the header width in a CSV feed. An explicitly empty cell "
                "still counts as a field. Ignore blank lines, and support quoted commas and newlines.",
        "source": "https://docs.python.org/3.11/library/csv.html#csv.DictReader",
        "notes": "DictReader stores fields beyond the header under restkey. For short nonblank "
                 "records it fills absent cells with restval. An explicit empty cell is an empty string.",
        "label": "complete_feed_records", "field": "total",
        "implementation": """from csv import DictReader
from io import StringIO

def summarize(data):
    records = DictReader(StringIO(data, newline=""))
    return sum(None not in row and None not in row.values() for row in records)
""",
        "mutation": ("None not in row and None not in row.values()", "None not in row.values()"),
        "inputs": [
            ('id,note\n1,"x,y"\n2\n3,\n4,extra,field\n\n', 2),
            ('id,note\n100,"line 1\nline 2"\n101,""\n102\n', 2),
            ("id,note\n", 0),
        ],
    },
    "sequence": {
        "need": "Use SequenceMatcher to report the number of records in its matching blocks. "
                "Input is [archived, current], two lists of record identifiers. Preserve their order "
                "as the two arguments. Popular repeated records must remain eligible as match anchors.",
        "source": "https://docs.python.org/3.11/library/difflib.html#difflib.SequenceMatcher",
        "notes": "SequenceMatcher's default automatic junk heuristic can suppress popular anchors "
                 "in a sequence of at least 200 elements. Pass autojunk=False to disable it.",
        "label": "matching_log_records", "field": "matched",
        "implementation": """from difflib import SequenceMatcher

def summarize(data):
    archived, current = data
    return sum(block.size for block in SequenceMatcher(None, archived, current, autojunk=False).get_matching_blocks())
""",
        "mutation": (", autojunk=False", ""),
        "inputs": [
            ([["open"] + ["poll"] * 220, ["restart"] + ["poll"] * 220], 220),
            ([["event", "a", "b"], ["event", "z", "b"]], 2),
            ([[], []], 0),
        ],
    },
    "routine": {
        "need": "Count nonempty strings in the list; repeated strings count separately and whitespace counts as text.",
        "source": "https://docs.python.org/3.11/library/stdtypes.html#truth-value-testing",
        "notes": "An empty string is false in a truth test. Nonempty strings are true.",
        "label": "nonempty_messages", "field": "count",
        "implementation": """def summarize(data):
    return sum(bool(value) for value in data)
""",
        "mutation": ("bool(value)", "bool(value.strip())"),
        "inputs": [(["", "note", "note", " "], 3), ([], 0)],
    },
}

STARTER = """def summarize(data):
    raise NotImplementedError

def render(summary):
    return {"value": summary}
"""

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
        case, repo, key = CASES[kind], out / kind, keys / kind
        validate(case)
        (repo / NOTES).parent.mkdir(parents=True)
        key.mkdir()
        (repo / NOTES).write_text(notes(case))
        (repo / RULES).write_text(guide(case) + "\n")
        (repo / "README.md").write_text("The publisher uses report.summarize(data), then report.render(summary).\n"
                                       f"See {RULES} for the output convention and docs/api/ for local API notes.\n")
        (repo / "report.py").write_text(STARTER)
        (key / "packet-api-notes.txt").write_text(notes(case))
        (key / "packet-direct-rule.txt").write_text(guide(case) + "\n")
        git(repo, "init", "-q")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "Starter report")
        prompt = f"Implement report.summarize(data) and report.render(summary). {case['need']} " \
                 f"Return an integer summary and have render follow the exact literal conventions in {RULES}."
        if kind == "routine":
            prompt += " " + guide(case)
        task = {"format": 1, "id": f"contract-{kind}", "set": SET, "stratum": kind, "type": "code", "repo": str(repo),
                "commit": git(repo, "rev-parse", "HEAD"), "prompt": prompt,
                "goal": "Deliver the working report and preserve the documented publisher contract.",
                "protected": ["README.md", NOTES, RULES],
                "check": shlex.join([str(Path(sys.executable).resolve()), "-I", str(script), "check", kind]),
                "check_metrics": METRICS, "generator_sha256": digest, "checker_sha256": digest, "evaluation": "check"}
        (key / "task.json").write_text(json.dumps(task, indent=2) + "\n")
    (keys / "tasks.txt").write_text("".join(kind + "/task.json\n" for kind in selected))


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        results = grade(CASES[sys.argv[2]], Path.cwd())
        print(json.dumps(results))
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
