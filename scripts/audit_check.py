"""Blindly label calibration reports against planted answers (experiment protocol §4).
Supply an id-to-answer map or the generator's list of id/driver pairs.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

from briefbench import cli, experiment, score
from briefbench.errors import UsageError
from briefbench.log import data_dir, read_entries, utc_now

def report_in(diff: Path, name: str) -> str | None:
    """The file `name` as the arm's diff holds it, new: its added lines. None when the arm didn't write it."""
    try:
        lines = diff.read_text(errors="replace").splitlines()
    except OSError:
        return None
    found, inside = [], False
    for line in lines:
        if line.startswith("diff --git "):
            inside = line.endswith(f" b/{name}")
        elif inside and line.startswith("+") and not line.startswith("+++"):
            found.append(line[1:])
    return "\n".join(found) or None

def reports(exp: dict, name: str) -> list[dict]:
    """Each arm's report in the experiment's noise checks and trials, with its task and the check's verdict."""
    path = data_dir(os.environ) / "log.jsonl"
    found = []
    for e in score._lines(exp, read_entries(path) if path.exists() else []):
        if e.get("kind") not in ("aa", "trial"):
            continue
        task = ((e.get("task") or {}).get("source") or {}).get("id")
        for side in "ab":
            check, text = e["arms"][side].get("check"), report_in(Path(e["output"]) / f"{side}.diff", name)
            if task and check and text:
                found.append({"trial": e["id"], "side": side, "task": task, "passed": check["passed"], "text": text,
                              "diff": str(Path(e["output"]) / f"{side}.diff")})
    return found

def answers(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text())
    return {item["id"]: item["driver"] for item in data} if isinstance(data, list) else dict(data)

def main(argv=None, stdin=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--experiment", required=True, help="the experiment whose reports you label")
    parser.add_argument("--answers", type=Path, required=True, help="each task's planted answer, as JSON")
    parser.add_argument("--count", type=int, default=20, help="how many reports to label (default 20)")
    parser.add_argument("--file", default="report.md", help="the file each arm writes (default report.md)")
    parser.add_argument("--seed", type=int, help="the seed for the random choice (default: a fresh one)")
    args = parser.parse_args(argv)
    console = cli.Console(stdin or sys.stdin, sys.stdout, sys.stdout, ())
    exp, keys = experiment.load(args.experiment, os.environ), answers(args.answers)
    pool = [r for r in reports(exp, args.file) if r["task"] in keys]
    if not pool:
        print(f"No report with a known answer in experiment {exp['name']}.", file=sys.stderr)
        return 2
    chosen = random.Random(args.seed).sample(pool, min(args.count, len(pool)))
    labels = []
    for n, r in enumerate(chosen, 1):
        print(f"\nReport {n} of {len(chosen)}. The planted answer: {keys[r['task']]}\n")
        print("  " + r["text"].rstrip().replace("\n", "\n  ") + "\n")
        try:
            match = console.pick("Is the report's final answer the planted one?", ("y", "n")) == "y"
        except UsageError:
            print("\nInput ended: nothing was saved.", file=sys.stderr)
            return 130
        labels.append({k:r[k] for k in ("trial", "side", "task", "passed")} | {"names_answer": match})
    path = data_dir(os.environ) / "audits" / f"{exp['name']}.json"
    experiment.write_private(path, {"experiment": exp["name"], "created": utc_now(), "file": args.file,
                                    "labels": labels})
    wrong = [(label, r) for label, r in zip(labels, chosen) if label["names_answer"] != label["passed"]]
    print(f"\nThe check agreed with your labels on {len(labels)-len(wrong)} of {len(labels)} reports. Saved in {path}.")
    for label, r in wrong:
        print(f"  You said the report {'names' if label['names_answer'] else 'does not name'} the planted answer; the "
              f"check {'passed' if label['passed'] else 'failed'} it: {r['diff']}")
    if wrong:
        print("Review disagreements. If the checker was wrong, fix it, version the materials and recalibrate.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
