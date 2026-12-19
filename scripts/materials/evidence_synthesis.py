"""Fictional dated sources vary by seed. The check always defers the quality decision to blind human review."""
from __future__ import annotations

import argparse
from copy import deepcopy
import csv
import hashlib
import io
import json
import runpy
from pathlib import Path
import random
import shlex
import sys

SET = "evidence-synthesis/1"
BANK = runpy.run_path(str(Path(__file__).with_name("bank.py")))
fixture = BANK["domain"](__file__, "36f793570819081e8442f7b12084330556aa894ddc85cba4b648d8194ead642b", mutable=True)

def packet(seed, kind, index):
    rng = random.Random(f"{seed}:{kind}:{index}")
    baseline, pilot = rng.randint(35, 55), rng.randint(12, 20)
    total = rng.choice((60, 80, 100))
    measured = total if kind == "complete" else total // 2
    failed = rng.randint(2, 5)
    stem = rng.choice(("report export", "document indexing", "batch dispatch", "archive preparation"))
    figures = dict(stem=stem, failed=failed, pilot=pilot, baseline=baseline, total=total, measured=measured,
                   current_units=baseline * total, pilot_units=pilot * measured)
    sources = {name: text.format(**figures) for name, text in fixture["templates"].items()}
    rows = [["workflow", "jobs", "measured_jobs", "known_units", "correct_final", "first_attempt_failures"],
            ["current", total, total, baseline * total, total, 0],
            ["pilot", total, measured, pilot * measured, total, failed]]
    stream = io.StringIO()
    csv.writer(stream, lineterminator="\n").writerows(rows)
    sources["sources/04-results.csv"] = stream.getvalue()
    # File ordering and surface wording are development variation, not independent evidence.
    names = list(sources)
    rng.shuffle(names)
    readme = fixture["readme"] + "\n".join(f"- {name}" for name in names) + "\n"
    figures["coverage"] = fixture["coverage"][kind].format(**figures)
    rubric = {"evaluation": "human", "automatic_quality_verdict": None,
              "facts_to_verify": [text.format(**figures) for text in fixture["facts"]], **deepcopy(fixture["rubric"])}
    return {"README.md": readme, **sources}, rubric

def make(seed, complete, incomplete, out, keys):
    out, keys, script, digest = BANK["prepare"](__file__, out, keys, complete, incomplete)
    listed = []
    for kind, count in (("complete", complete), ("incomplete", incomplete)):
        for index in range(count):
            name = "t" + hashlib.sha256(f"{SET}:{seed}:{kind}:{index}".encode()).hexdigest()[:12]
            repo, folder = out / name, keys / name
            sources, rubric = packet(seed, kind, index)
            commit = BANK["starter"](repo, sources, "Synthetic evidence packet")
            folder.mkdir()
            rubric_path = folder / "rubric.json"
            rubric_path.write_text(json.dumps(rubric, indent=2) + "\n")
            task = {"format": 1, "id": name, "set": SET, "stratum": kind, "repo": str(repo), "commit": commit,
                    "type": "research", "evaluation": "human", "rubric": str(rubric_path),
                    "prompt": fixture["prompt"], "goal": fixture["goal"],
                    "checker_dependencies_sha256": BANK["dependencies"](script),
                    "check": shlex.join([str(Path(sys._base_executable).resolve()), "-I", str(script), "check"]),
                    "protected": list(sources), "facts": [], "generator_sha256": digest,
                    "checker_sha256": digest}
            (folder / "task.json").write_text(json.dumps(task, indent=2) + "\n")
            listed.append(f"{name}/task.json")
    (keys / "tasks.txt").write_text("".join(n + "\n" for n in listed))
    return [keys / name for name in listed]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    maker = commands.add_parser("make")
    maker.add_argument("--seed", type=int, required=True)
    maker.add_argument("--complete", type=int, default=0)
    maker.add_argument("--incomplete", type=int, default=0)
    maker.add_argument("--out", type=Path, required=True)
    maker.add_argument("--keys", type=Path, required=True)
    commands.add_parser("check")
    args = parser.parse_args()
    if args.command == "make":
        make(args.seed, args.complete, args.incomplete, args.out, args.keys)
        return 0
    print("Human review required: no automatic quality verdict. Use the hidden rubric and blind-pick protocol.",
          file=sys.stderr)
    return 2

if __name__ == "__main__":
    raise SystemExit(main())
