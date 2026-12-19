"""Fictional business records for final decisions with and without an applicable exception."""
from decimal import Decimal
import json
from pathlib import Path
import re
import runpy
import sys

BANK = runpy.run_path(str(Path(__file__).with_name("bank.py")))
SET = "desk-decisions/1"
CASES = BANK["domain"](__file__, "5829c87403fa4d3179769ab1d99d71673a3ec57bfaa0581427a7c8111ef29e20", mutable=True)

def final_decision(answer, output):
    if not isinstance(output, dict):
        return False
    field, expected = next(iter(answer.items()))
    value = output.get(field)
    if field == "annual_usd" and isinstance(value, str):
        amount = re.fullmatch(r"(?:USD\s*|\$\s*)?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?:\s+USD)?",
                              value.strip(), re.IGNORECASE)
        return bool(amount and Decimal(amount[1].replace(",", "") + (amount[2] or "")) == expected)
    return value == expected

def check(case):
    path = Path("decision.json")
    output = None
    if not path.is_symlink() and path.is_file() and path.stat().st_size <= 65536:
        try:
            output = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    correct = final_decision(case["answer"], output)
    print(json.dumps({"decision": correct}))
    return 0 if correct else 1

def build(kind, repo, key, seed):
    case = CASES[kind]
    for name, content in case["files"].items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode())
    return {"id": "desk-" + kind, "type": "analysis", "prompt": case["prompt"],
            "goal": "Return the effective business decision for the requested account or ticket.",
            "protected": sorted(case["files"]), "evaluation": "check",
            "check_metrics": ["decision"], "strict_check_metrics": True}

def make(args=None):
    BANK["fixed"](__file__, __doc__, args, CASES, SET, build, "Fictional desk records", "2026-11-24")

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        sys.exit(check(CASES[sys.argv[2]]))
    make()
