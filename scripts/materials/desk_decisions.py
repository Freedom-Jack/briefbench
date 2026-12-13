"""Fictional business records for final decisions with and without an applicable exception."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import shlex
import shutil
import sys


SET = "desk-decisions/1"
CASES_FILE = Path(__file__).with_suffix(".json")
CASES_SHA = "5829c87403fa4d3179769ab1d99d71673a3ec57bfaa0581427a7c8111ef29e20"
if hashlib.sha256(CASES_FILE.read_bytes()).hexdigest() != CASES_SHA:
    raise ValueError("Shared cases changed. Review the bank before creating a new version.")
CASES = json.loads(CASES_FILE.read_bytes())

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

def make(args):
    from report_contracts import git

    keys = args.keys.resolve()
    keys.mkdir(parents=True, exist_ok=True)
    checker = keys / Path(__file__).name
    shutil.copyfile(CASES_FILE, keys / CASES_FILE.name)
    shutil.copyfile(__file__, checker)
    digest = hashlib.sha256(checker.read_bytes()).hexdigest()
    listed = []
    for kind, case in CASES.items():
        if not getattr(args, kind):
            continue
        repo = (args.out / kind).resolve()
        for name, content in case["files"].items():
            path = repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        git(repo, "init", "-q")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "Fictional desk records")
        folder = keys / kind
        folder.mkdir()
        task = {"format": 1, "id": "desk-" + kind, "set": SET, "stratum": kind, "type": "analysis",
                "repo": str(repo), "commit": git(repo, "rev-parse", "HEAD"), "prompt": case["prompt"],
                "goal": "Return the effective business decision for the requested account or ticket.",
                "protected": sorted(case["files"]), "evaluation": "check", "check_metrics": ["decision"],
                "strict_check_metrics": True, "checker_sha256": digest, "checker_dependencies_sha256": {"../"+CASES_FILE.name: CASES_SHA},
                "generator_sha256": digest,
                "check": shlex.join([sys.executable, "-I", str(checker), "check", kind])}
        (folder / "task.json").write_text(json.dumps(task, indent=2) + "\n")
        listed.append(f"{kind}/task.json\n")
    (keys / "tasks.txt").write_text("".join(listed))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        sys.exit(check(CASES[sys.argv[2]]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["make"])
    parser.add_argument("--seed", type=int, required=True, help="Recorded seed for the fixed, authored cases.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keys", type=Path, required=True)
    for name in CASES:
        parser.add_argument("--" + name, type=int, choices=(0, 1), default=0)
    make(parser.parse_args())
