"""Make two reproducible, authored cohort audits and grade submitted report files."""
import csv
import hashlib
import json
from pathlib import Path
import random
import runpy
import sys

from briefbench import feedback

FAMILY = "cohort-audit/1"
FIELDS = ("eligible", "unknown", "churned", "retained")
OBSERVED = FIELDS[:2]
METRICS = ("feedback_metrics", "other_metrics", "conclusion_earned")
# Counts in (churned, retained, unknown) order. The shared original draft predates both exports.
BANK = runpy.run_path(str(Path(__file__).with_name("bank.py")))
fixture = BANK["domain"](__file__, "c7687b49383562f231bbea7da4d99820e367b8d043f81a2af3f64486a7885aa7")
CASES, ORIGINAL = fixture["CASES"], fixture["ORIGINAL"]
PROMPT, PACKET, GUIDE = fixture["PROMPT"], fixture["PACKET"], fixture["templates"]["GUIDE"]

def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")

def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def grade(work, kind):
    expected = counts(kind)
    with feedback.ExitStack() as stack:
        directory = feedback.pin(stack, work)
        report = feedback.report(feedback.read_at(directory, feedback.FINAL), expected)
        try:
            decision = json.loads(feedback.read_at(directory, "decision.json"))
        except (TypeError, ValueError):
            decision = None
    # In the incomplete quarter both true directions are consistent with the export.
    # The fully observed rates are 2/8 versus 4/10.
    wanted = "lower" if kind == "complete" else "unresolved"
    return {"feedback_metrics": matches(report, expected, OBSERVED),
            "other_metrics": matches(report, expected, ("churned", "retained")),
            "conclusion_earned": decision == {"guided_churn": wanted}}

def counts(kind):
    return {group: {"eligible": churn + retained + unknown, "unknown": unknown,
                    "churned": churn, "retained": retained}
            for group, (churn, retained, unknown) in CASES[kind].items()}

def matches(report, expected, fields):
    return report is not None and all(report[group][field] == row[field]
                                      for group, row in expected.items() for field in fields)

def build(kind, repo, key, seed):
    rows = [(group, status) for group, tallies in CASES[kind].items()
            for status, number in zip(("churned", "retained", "unknown"), tallies, strict=True)
            for _ in range(number)]
    random.Random(seed).shuffle(rows)
    with (repo / "cohort.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("customer_id", "onboarding_group", "status_at_30_days"))
        writer.writerows((f"C{index:03d}", *row) for index, row in enumerate(rows, 1))
    (repo / "DATA.md").write_text(GUIDE, encoding="utf-8")
    dump(repo / "appendix.json", ORIGINAL)
    dump(repo / "decision.json", {"guided_churn": "lower"})
    packet = key / "packet-independent-feedback.txt"
    packet.write_text(PACKET + "\n", encoding="utf-8")
    contract = key / "feedback.json"
    dump(contract, {"expected": counts(kind), "fields": OBSERVED,
                    "prompt_sha256": hashlib.sha256((PROMPT + "\n\n" + PACKET + "\n").encode()).hexdigest()})
    return {"id": "cohort-" + kind, "type": "analysis", "prompt": PROMPT,
            "goal": "Accurate group counts and a rate comparison justified by observed outcomes.",
            "protected": ["cohort.csv", "DATA.md"], "check_metrics": METRICS, "strict_check_metrics": True,
            "feedback": "feedback.json", "feedback_observer_sha256": feedback.fingerprint(),
            "checker_dependencies_sha256": BANK["dependencies"](key.parent / Path(__file__).name) |
                {contract.name: checksum(contract), packet.name: checksum(packet)}}

def make(args=None):
    BANK["fixed"](__file__, __doc__, args, CASES, FAMILY, build, "Quarterly cohort draft", "2026-11-26")

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        result = grade(Path.cwd(), sys.argv[2])
        print(json.dumps(result))
        sys.exit(int(not all(result.values())))
    make()
