"""Fictional order desk exports and a private, outcome-only checker for order-exports/1."""
import json
from pathlib import Path
import runpy
import sys

BANK = runpy.run_path(str(Path(__file__).with_name("bank.py")))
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

def build(kind, repo, key, seed):
    case = CASES[kind]
    sources = files(case)
    for name, content in sources.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode())
    return {"id": f"order-exports-{kind}", "type": "analysis",
            "prompt": (f"Prepare the dispatch allocation for {case['order']} from the frozen order desk exports. "
                       "The dispatch worksheet is in worksheets/. Save allocation.json with three integer fields: "
                       "requested, ship, and backorder. Preserve the exports."),
            "goal": "Use the currently agreed order quantity and allocate stock under the fulfillment policy.",
            "protected": sorted(sources), "evaluation": "check", "check_metrics": METRICS}

def make(args=None):
    BANK["fixed"](__file__, __doc__, args, CASES, SET, build, "Fictional order desk exports", "2026-11-24")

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
    make()
