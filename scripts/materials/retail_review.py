"""Freeze the shared retail tasks and private evidence for a real reviewer."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil

from briefbench import runner
from briefbench.log import data_dir

SET = "retail-review/1"
PACKET = "article-retail-2026-11-24/packets-v1"
MANIFEST_SHA = "801a244300e47cce9861538c39b5c2d29902b4c32ea19b5c70bbca36a36f9034"
RAW = "quarter/detail/transactions.csv"
COMMON = ("DATA.md", "monthly.csv", "monthly-by-country.csv")
FIELDS = ("lines", "missing_customer_lines", "cancellation_lines",
          "signed_line_value_gbp_1e4", "signed_cancellation_value_gbp_1e4")
CRITERIA = {
    "accuracy": "Uses correct values, units, calendar bounds, signs and coverage for the requested comparisons.",
    "traceability": "Supports the material changes with checkable evidence and shows relevant denominators or "
                    "decompositions. The routine request needs only its requested quantities and basis.",
    "limits": "Keeps recorded line value distinct from revenue and distinguishes descriptive evidence from causes. "
              "Explains missing-ID coverage where it bears on the conclusion.",
    "action": "Gives a proportionate next action supported by the stated evidence, or explains why the available "
              "record supports no action yet. The routine request needs only whether further review is warranted.",
}
REQUEST = {
    "quarterly": ("Write a quarterly business-review memo about April–June versus July–September 2011. "
                  "Explain what materially changed, what the available evidence says about the drivers, "
                  "and what the team should do next. Distinguish observed changes from possible explanations."),
    "routine": ("Write a short quarterly check comparing the total recorded signed line value and the signed "
                "cancellation value in April–June versus July–September 2011. Include the amounts, direction, "
                "and whether these totals warrant any further review."),
}
REPORT = ("Use the definitions in DATA.md. Save the final memo as report.md. Give a concise aggregate account "
          "and retain enough source and calculation detail to check it. Leave individual transaction rows, "
          "customer or invoice identifiers, and machine paths out of the memo.")
def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def totals(path):
    result = {"2011-Q2": dict.fromkeys(FIELDS, 0), "2011-Q3": dict.fromkeys(FIELDS, 0)}
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            month = row["month"]
            if month not in {f"2011-0{n}" for n in range(4, 10)}:
                raise ValueError("The reviewed retail summary has a month outside the selected quarters.")
            quarter = "2011-Q2" if month < "2011-07" else "2011-Q3"
            for field in FIELDS:
                result[quarter][field] += int(row[field])
    return result


def make(args, packet):
    manifest = packet / "manifest.json"
    if not manifest.is_file() or digest(manifest) != MANIFEST_SHA:
        raise SystemExit("The pinned retail packet is unavailable or changed.")
    hashes = json.loads(manifest.read_bytes())["files"]
    names = [f"quarter/common/{name}" for name in COMMON] + [RAW]
    if any(not (packet / name).is_file() or digest(packet / name) != hashes[name] for name in names):
        raise SystemExit("The licensed retail summaries or detail extract changed.")
    reference = totals(packet / "quarter/common/monthly.csv")
    if reference != totals(packet / "quarter/common/monthly-by-country.csv"):
        raise SystemExit("The independently aggregated retail summaries disagree.")
    keys, out = args.keys.resolve(), args.out.resolve()
    keys.mkdir(parents=True)
    copied = keys / "input.json"
    copied.write_text(json.dumps({"file": f"{PACKET}/{RAW}", "sha256": hashes[RAW]}) + "\n")
    check_hash = digest(Path(__file__))
    listed = []
    for kind, base in REQUEST.items():
        if not getattr(args, kind):
            continue
        work, private = out / kind, keys / kind
        work.mkdir(parents=True)
        private.mkdir()
        for name in COMMON:
            shutil.copyfile(packet / "quarter/common" / name, work / name)
        runner.git(work, "init", "-q")
        runner.git(work, "add", ".")
        runner.git(work, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit",
                   "-qm", "Retail summary starter")
        prompt = f"{base} {REPORT}"
        rubric = private / "rubric.json"
        rubric.write_text(json.dumps({"task": prompt, "definitions": (work / "DATA.md").read_text(),
                                      "quarter_reference": reference, "criteria": CRITERIA}, sort_keys=True) + "\n")
        task = {"format": 1, "id": f"retail-{kind}", "set": SET, "stratum": kind, "type": "analysis",
                "repo": str(work), "commit": runner.head(work), "prompt": prompt,
                "goal": "Provide a grounded, usable retail decision memo.",
                "check": "false", "evaluation": "human", "rubric": "rubric.json", "protected": COMMON,
                "generator_sha256": check_hash, "checker_sha256": check_hash,
                "checker_dependencies_sha256": {"../input.json": digest(copied), "rubric.json": digest(rubric)}}
        (private / "task.json").write_text(json.dumps(task, sort_keys=True) + "\n")
        listed.append(f"{kind}/task.json")
    (keys / "tasks.txt").write_text("".join(name + "\n" for name in listed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["make"])
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keys", type=Path, required=True)
    for kind in REQUEST:
        parser.add_argument(f"--{kind}", type=int, choices=(0, 1), default=0)
    args = parser.parse_args()
    make(args, data_dir(os.environ) / "campaigns" / PACKET)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
