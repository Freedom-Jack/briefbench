"""Replay a simulated user's model choice on held-out shared-bank task families."""

from collections import defaultdict
import json
from pathlib import Path
from statistics import mean
import sys

CONTROLS = "article-settings-1-claude.plain"
SMALL = "article-settings-1-claude.smaller-model-fo-048cac3fda5e-b3019812"


def task_table(ledger, task_hashes):
    cells = defaultdict(dict)
    for line in ledger:
        row = json.loads(line)
        experiment = row.get("experiment")
        if (experiment, row["kind"]) not in ((CONTROLS, "aa"), (SMALL, "run")):
            continue
        src = row["task"]["source"]
        if src["sha256"] not in task_hashes:
            continue
        key = (src["set"], src["id"], src["sha256"])
        name = "Opus" if experiment == CONTROLS else "Sonnet"
        arms = row["arms"]
        if name in cells[key] or set(arms) != ({"a", "b"} if name == "Opus" else {"b"}):
            raise ValueError("Expected unique matched receipts and the frozen repeats.")
        cells[key][name] = {
            metric: mean(values)
            for metric, values in {
                "passes": [int(a["check"]["passed"]) for a in arms.values()],
                "seconds": [a["seconds"] for a in arms.values()],
                "tokens": [a["tokens"] for a in arms.values()],
            }.items()
        }
    if (
        len(cells) != len(task_hashes)
        or len(task_hashes) != 8
        or any(set(cell) != {"Opus", "Sonnet"} for cell in cells.values())
    ):
        raise ValueError("The matched eight-task ledger is incomplete.")
    return cells


def replay(cells, objective):
    totals = {policy: {"passes": 0.0, "seconds": 0.0, "tokens": 0.0} for policy in ("Opus", "selected")}
    choices = {}
    for family in sorted({k[0] for k in cells}):
        training = [cell for k, cell in cells.items() if k[0] != family]
        selected = min(
            ("Opus", "Sonnet"),
            key=lambda name: (
                -sum(c[name]["passes"] for c in training),
                sum(c[name][objective] for c in training),
                name,
            ),
        )
        choices[family] = selected
        for k, cell in cells.items():
            if k[0] == family:
                for policy, name in (("Opus", "Opus"), ("selected", selected)):
                    for metric in totals[policy]:
                        totals[policy][metric] += cell[name][metric]
    for total in totals.values():
        total["seconds"] = round(total["seconds"], 3)
    return {"choices": choices, "totals": totals}


if __name__ == "__main__":
    data = Path(sys.argv[1])
    manifest = data / "bench/article-settings-1-claude" / (SMALL + ".screen.json")
    hashes = set(json.loads(manifest.read_bytes())["tasks"])
    with (data / "log.jsonl").open() as ledger:
        cells = task_table(ledger, hashes)
    print(json.dumps({obj: replay(cells, obj) for obj in ("seconds", "tokens")}, indent=2))
