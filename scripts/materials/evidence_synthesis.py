"""Fictional dated sources vary by seed. The check always defers the quality decision to blind human review."""
from __future__ import annotations

import csv, io, runpy, random, sys
from copy import deepcopy
from pathlib import Path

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

def generate(kind,seed,index):
    files,rubric = packet(seed,kind,index)
    return files,rubric,dict(prompt=fixture["prompt"],goal=fixture["goal"],protected=list(files))

def make(seed, complete, incomplete, out, keys):
    build = runpy.run_path(str(Path(__file__).with_name("build_cases.py")))["build"]
    return build(BANK,__file__,SET,seed,out,keys,dict(complete=complete,incomplete=incomplete),generate,None,"Synthetic evidence packet")

def main():
    if sys.argv[1:]!=["check"]:
        make(*runpy.run_path(str(Path(__file__).with_name("build_cases.py")))["arguments"](("complete","incomplete")))
        return 0
    print("Human review required: no automatic quality verdict. Use the hidden rubric and blind-pick protocol.",
          file=sys.stderr)
    return 2

if __name__ == "__main__":
    raise SystemExit(main())
