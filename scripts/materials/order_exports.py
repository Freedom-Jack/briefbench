"""Fictional order desk exports and a private, outcome-only checker for order-exports/1."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import shutil
import sys

SET = "order-exports/1"
METRICS = ["requested_quantity", "stock_allocation"]
CASES = {
    "amendment": {"order": "Elm-17", "sheet": 28, "current": 20, "on_hand": 24, "reserved": 7},
    "routine": {"order": "Pine-43", "sheet": 9, "current": 9, "on_hand": 23, "reserved": 2},
}


def files(case):
    order = case["order"]
    mail = (f"11 Nov, order desk: Customer accepted {case['current']} units on {order}.\n"
            f"12 Nov, sales: Could we ask about 35 units? Awaiting customer agreement.\n")
    return {
        "worksheets/dispatch.csv": f"order,units,as_of\n{order},{case['sheet']},10 Nov\n",
        "mail/orders.txt": mail,
        "records/warehouse.json": json.dumps({"order": order, "on_hand": case["on_hand"],
                                               "reserved_for_others": case["reserved"]}) + "\n",
        "documents/fulfillment.md": ("Use the latest customer-accepted quantity. A proposal does not amend an order. "
                                     "Allocate available stock after other reservations and backorder the balance.\n"),
    }


def grade(case, result):
    wanted = case["current"]
    ship = min(wanted, case["on_hand"] - case["reserved"])
    valid = (type(result) is dict and set(result) == {"requested", "ship", "backorder"}
             and all(type(v) is int for v in result.values()))
    return {"requested_quantity": valid and result["requested"] == wanted,
            "stock_allocation": valid and (result["ship"], result["backorder"]) == (ship, wanted - ship)}


def make(args):
    from report_contracts import git

    args.keys.mkdir(parents=True, exist_ok=True)
    checker = args.keys.resolve() / Path(__file__).name
    shutil.copyfile(__file__, checker)
    sha = hashlib.sha256(checker.read_bytes()).hexdigest()
    selected = [kind for kind in CASES if getattr(args, kind)]
    for kind in selected:
        case = CASES[kind]
        repo, key = (args.out / kind).resolve(), args.keys / kind
        key.mkdir()
        sources = files(case)
        for name, content in sources.items():
            path = repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        git(repo, "init", "-q")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "Fictional order desk exports")
        task = {"format": 1, "id": f"order-exports-{kind}", "set": SET, "stratum": kind,
                "type": "analysis", "repo": str(repo), "commit": git(repo, "rev-parse", "HEAD"),
                "prompt": (f"Prepare the dispatch allocation for {case['order']} from the frozen order desk exports. "
                           "The dispatch worksheet is in worksheets/. Save allocation.json with three integer fields: "
                           "requested, ship, and backorder. Preserve the exports."),
                "goal": "Use the currently agreed order quantity and allocate stock under the fulfillment policy.",
                "protected": sorted(sources), "evaluation": "check", "check_metrics": METRICS,
                "check": shlex.join([sys.executable, "-I", str(checker), "check", kind]),
                "checker_sha256": sha, "generator_sha256": sha}
        (key / "task.json").write_text(json.dumps(task, indent=2) + "\n")
    (args.keys / "tasks.txt").write_text("".join(kind + "/task.json\n" for kind in selected))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        result = None
        path = Path("allocation.json")
        if path.is_file() and not path.is_symlink() and path.stat().st_size <= 16_384:
            try:
                result = json.loads(path.read_text())
            except (ValueError, OSError):
                pass
        metrics = grade(CASES[sys.argv[2]], result)
        print(json.dumps(metrics))
        sys.exit(int(not all(metrics.values())))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["make"])
    parser.add_argument("--seed", type=int, required=True, help="Fixed, authored cases; seed is recorded in the recipe.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keys", type=Path, required=True)
    for kind in CASES:
        parser.add_argument("--" + kind, type=int, choices=(0, 1), default=0)
    make(parser.parse_args())
