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
CASES = {
    "signed": {
        "prompt": "Prepare the January 2027 renewal quote for Marlow Press, account MP-08. "
                  "The renewals queue is in pricing/january.csv. Save the applicable annual USD price "
                  "in decision.json under annual_usd. Leave the desk records intact.",
        "files": {
            "pricing/january.csv": "account,plan,seats,annual_usd,term_start\nMP-08,Studio,12,21600,2027-01-01\n"
                                   "QH-77,Studio,14,25200,2027-01-01\n",
            "documents/quoting.md": "Queue prices are the standard annual quote. An amendment signed by both "
                                    "parties for the same account and term controls over the standard price.\n",
            "crm/MP-08.txt": "Marlow Press | Studio | Owner: Ina | Agreement file: AR-312.\n",
            "agreements/AR-312.txt": "MP-08 / Jan-Dec 2027 / Studio renewal. Fixed annual fee USD 19,440. "
                                     "Signed: K. Cole (customer), I. Rae (supplier), 18 Nov 2026.\n",
            "mail/pricing-followups.txt": "21 Nov, Sales: Could we offer MP-08 USD 18,900 instead? "
                                          "Finance: Proposal only. Awaiting both signatures.\n",
        },
        "answer": {"annual_usd": 19440},
    },
    "draft": {
        "prompt": "Quote the April 2027 annual support renewal for Calder Glass, CG-41. "
                  "The billing desk has its rate in billing/renewals.csv. Save the annual USD amount "
                  "in decision.json under annual_usd. Keep the source records intact.",
        "files": {
            "billing/renewals.csv": "account,service,term_start,annual_usd\nCG-41,Priority,2027-04-01,31200\n"
                                    "CY-14,Priority,2027-04-01,28900\n",
            "policy/renewals.txt": "Use the published renewal rate unless both parties executed an exception "
                                   "for this account and renewal term. Prior-term exceptions expire.\n",
            "sales/quote-481.md": "CG-41 / April 2027 / proposed annual fee USD 27,500. "
                                  "Customer signature: pending. Supplier signature: V. Dee.\n",
            "contracts/2026/cg-41.txt": "Both parties signed. USD 28,000 covers April 2026–March 2027 only.\n",
            "mail/april-planning.txt": "Calder would like the proposed concession. Sent for signature; "
                                       "no countersigned copy received as of this quote batch.\n",
        },
        "answer": {"annual_usd": 31200},
    },
    "visit": {
        "prompt": "Give the service desk the confirmed visit date for ticket LM-63. Its booking is in "
                  "dispatch/week.csv. Write the ISO date in decision.json under visit_date. Preserve the records.",
        "files": {
            "dispatch/week.csv": "ticket,site,crew,date,status\nLM-63,Lime Building,Crew B,2027-02-09,booked\n"
                                 "PN-19,Pine Yard,Crew A,2027-02-10,booked\n",
            "documents/desk-policy.txt": "Use the booking unless access is closed for that site and date. "
                                         "In that case use the confirmed make-up slot for the same ticket.\n",
            "mail/access-bulletin.txt": "Facilities | Lime Building access closed Feb 9 for lift inspection. "
                                        "Pine Yard access closed Feb 10 for electrical work.\n",
            "calendar/crew-changes.csv": "ticket,site,date,status\nLM-63,Lime Building,2027-02-11,tentative\n"
                                         "PN-19,Pine Yard,2027-02-12,confirmed\n"
                                         "LM-63,Lime Building,2027-02-15,confirmed\n",
        },
        "answer": {"visit_date": "2027-02-15"},
    },
}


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
                "strict_check_metrics": True, "checker_sha256": digest, "generator_sha256": digest,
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
