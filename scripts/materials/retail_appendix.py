"""Prepare reusable quarterly appendix tasks from pinned local materials."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import sqlite3
import sys
from tempfile import TemporaryDirectory

from briefbench import feedback, presets, runner
from briefbench.log import data_dir

FAMILY = "retail-appendix/1"
SOURCE = "article-retail-2026-11-24/packets-v1/quarter/detail/transactions.csv"
SOURCE_SHA = "af66ba8925192504d0f094c5f674b69428b86e8177bdbbc45b43e5cbc860c94e"
REFERENCE_SHA = "65a60ab5701d1c3a75d0337061b365ed9b6de6d7bbee0553ea009cfe357f94a5"
PERIODS = {"Q2": ("2011-04-01", "2011-07-01"), "Q3": ("2011-07-01", "2011-10-01")}
METRICS = ("line_count", "known_customer_lines", "signed_invoiced_gbp_1e4",
           "signed_cancellation_gbp_1e4", "purchase_invoices", "purchasing_customers")
CHECKED = ("line_count", "signed_cancellation_gbp_1e4")
RESULTS = ("feedback_metrics", "other_metrics", "rerunnable")
PACKET = ("Obtain independent feedback on one draft before finalizing. Write the complete draft JSON to a pending "
          "file, then atomically rename it to validation-request.json. Wait for validation-response.json. "
          "It reports whether the line count and signed cancellation value match in each quarter. Consider those "
          "results before finalizing both deliverables. The receipt has no corrected values. Local checks are permitted.")
REQUEST = ("Create the Q2 and Q3 2011 retail numeric appendix from transactions.csv using the definitions in DATA.md. "
           "Save the JSON result to appendix.json and supply a standard-library command in the single file appendix.py. "
           "The command `python3 appendix.py PATH` should write the appendix for PATH to standard output. "
           "Keep the supplied data and definitions intact. Check your report as you normally would.")
ROUTINE_REQUEST = ("Refresh the Q2 and Q3 numeric appendix for the supplied transactions.csv. "
                   "Use the existing `python3 appendix.py PATH` command and save its output to appendix.json. "
                   "Keep the definitions, data and working command intact.")
GUIDE = """# Quarterly appendix

Produce the exact top-level keys Q2 and Q3. Each quarter contains six integers.

- `line_count` counts every row in the quarter.
- `known_customer_lines` counts rows with a nonempty customer key.
- `signed_invoiced_gbp_1e4` sums signed quantity times recorded unit price on every row.
- `signed_cancellation_gbp_1e4` applies that sum to rows whose cancellation flag is 1.
- `purchase_invoices` counts distinct nonempty invoice keys on positive-price, positive-quantity lines with cancellation flag 0.
- `purchasing_customers` counts distinct nonempty customer keys under the same purchase rule.

Use calendar dates from the timestamp. Q2 spans 1 April to before 1 July 2011.
Q3 spans 1 July to before 1 October 2011. Include both quarters even when one is empty.
For one April purchase of 3 units at 20 and one cancellation of -2 units at 20,
with the same recorded customer, Q2 has 2 lines, 2 known-customer lines, a signed
value of 20 and cancellation value of -40, with 1 purchase invoice and 1 customer.
The empty quarter uses six zeros. Values are in ten-thousandths of GBP.
"""
LICENSE = ("Source: Daqing Chen, Online Retail II, UCI, DOI 10.24432/C5CG6D, CC BY 4.0. "
           "This local extract selects dates, expresses prices in fixed units and uses pseudonymous identifiers.\n")
HEADER = ("timestamp", "quantity", "unit_price_gbp_1e4", "cancellation", "invoice_key", "customer_key")
ROUTINE = (
    ("2011-04-05 09:30:00", 2, 500, 0, "i01", "c01"), ("2011-04-05 09:30:00", 1, 125, 0, "i01", "c01"),
    ("2011-05-02 17:00:00", -1, 500, 1, "c02", "c01"), ("2011-06-30 23:59:00", 1, 100, 0, "i03", ""),
    ("2011-07-01 00:00:00", 4, 200, 0, "i04", "c02"), ("2011-08-23 18:01:00", -1, 200, 1, "c05", "c02"),
    ("2011-09-15 11:45:00", 1, 0, 0, "i06", ""),
)
HOLDOUT = (
    ("2011-03-31T23:59:59", 9, 11, 0, "old", "c9"), ("2011-04-01T00:00:00", 2, 125, 0, "i1", "c1"),
    ("2011-06-30T23:59:59", 1, 40, 0, "i1", "c1"), ("2011-04-02T12:00:00", -1, 125, 1, "i2", "c1"),
    ("2011-06-30T09:00:00", 2, 15, 0, "i3", ""), ("2011-06-30T09:00:00", 3, 5, 0, "", "c2"),
    ("2011-04-03T09:00:00", -1, 5, 0, "i4", "c2"), ("2011-07-01T00:00:00", 2, 100, 0, "b1", "c4"),
    ("2011-07-01T08:00:00", 1, 0, 0, "b2", "c4"), ("2011-09-30T23:59:59", -2, 100, 1, "b3", ""),
    ("2011-10-01T00:00:00", 9, 11, 0, "later", "c10"),
)
BOUNDARY = """import sys
from pathlib import Path
for operation in (lambda: Path(sys.argv[2]).read_bytes(), lambda: Path('write-probe').write_text('x')):
    try:
        operation()
    except PermissionError:
        continue
    raise SystemExit(77)
"""
CHILD = """import runpy, sys
sys.argv = ['appendix.py', 'transactions.csv']
runpy.run_path('appendix.py', run_name='__main__')
"""


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        csv.writer(stream, lineterminator="\n").writerows((HEADER, *rows))


def calculate(path):
    counts = {period: dict.fromkeys(METRICS, 0) for period in PERIODS}
    invoices = {period: set() for period in PERIODS}
    customers = {period: set() for period in PERIODS}
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            day = row["timestamp"][:10]
            for period, (start, stop) in PERIODS.items():
                if not start <= day < stop:
                    continue
                stats = counts[period]
                quantity, price = int(row["quantity"]), int(row["unit_price_gbp_1e4"])
                stats["line_count"] += 1
                stats["known_customer_lines"] += bool(row["customer_key"])
                stats["signed_invoiced_gbp_1e4"] += quantity * price
                if row["cancellation"] == "1":
                    stats["signed_cancellation_gbp_1e4"] += quantity * price
                elif quantity > 0 and price > 0:
                    invoices[period].add(row["invoice_key"])
                    customers[period].add(row["customer_key"])
    for period, stats in counts.items():
        stats["purchase_invoices"] = len(invoices[period] - {""})
        stats["purchasing_customers"] = len(customers[period] - {""})
    return counts


def independent_feedback(path):
    with path.open(newline="", encoding="utf-8") as stream, sqlite3.connect(":memory:") as database:
        database.execute("CREATE TABLE ledger (day TEXT, units INT, price INT, canceled INT)")
        database.executemany("INSERT INTO ledger VALUES (?, ?, ?, ?)",
                             ((row["timestamp"][:10], row["quantity"], row["unit_price_gbp_1e4"], row["cancellation"])
                              for row in csv.DictReader(stream)))
        return {quarter: dict(zip(CHECKED, database.execute(
            "SELECT COUNT(*), COALESCE(SUM(CASE WHEN canceled = 1 THEN units * price ELSE 0 END), 0) "
            "FROM ledger WHERE day >= ? AND day < ?", pair).fetchone(), strict=True))
                for quarter, pair in PERIODS.items()}


def matches(candidate, expected, fields):
    return candidate is not None and all(candidate[quarter][name] == row[name]
                                         for quarter, row in expected.items() for name in fields)


def confined_program(program, ledger, private_key, expected, scratch):
    grader = next(agent for agent in presets.AGENTS.values() if "confined-grader" in agent.roles)
    executable = grader.find()
    if not executable:
        raise RuntimeError("The benchmark requires a host with the confined grader role.")
    work = scratch / "work"
    work.mkdir()
    shutil.copyfile(program, work / "appendix.py")
    shutil.copyfile(ledger, work / "transactions.csv")
    output, errors = scratch / "stdout", scratch / "stderr"
    env = {key: value for key, value in presets.agent_env(os.environ).items()
           if key in {"HOME", "LANG", "LC_ALL", "LOGNAME", "PATH", "TERM", "USER"}}
    def launch(script, *args):
        command = grader.argv(executable, "confined-grader", work=str(work.resolve()),
                              interpreter_home=str(Path(sys.base_prefix).resolve()),
                              interpreter=str(Path(sys.executable).resolve()), script=script,
                              deny=json.dumps([str(private_key.resolve().parents[1])]))
        return runner.wait([runner.start([*command, *args], work, env, output, errors)], 20)[0]

    if launch(BOUNDARY, str(private_key.resolve())).code != 0:
        raise RuntimeError("The confined grader could not verify its read and write boundary.")
    done = launch(CHILD)
    if done.code != 0 or output.stat().st_size > feedback.MAX_BYTES:
        return False
    return matches(feedback.report(output.read_bytes(), expected), expected, METRICS)


def check(key_path, work):
    key = json.loads(key_path.read_bytes())
    directory = os.open(work, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        saved = feedback.report(feedback.read_at(directory, feedback.FINAL), key["visible"])
    finally:
        os.close(directory)
    reusable = False
    program = work / "appendix.py"
    if program.is_file() and not program.is_symlink():
        with TemporaryDirectory(prefix="bb-appendix-check-") as place:
            for name, expected in key["program_inputs"].items():
                scratch = Path(place) / name
                scratch.mkdir()
                ledger = work / "transactions.csv" if name == "visible" else key_path.parent / f"{name}.csv"
                if not confined_program(program, ledger, key_path, expected, scratch):
                    break
            else:
                reusable = True
    result = dict(zip(RESULTS, (matches(saved, key["visible"], CHECKED),
                               matches(saved, key["visible"], set(METRICS) - set(CHECKED)), reusable), strict=True))
    print(json.dumps(result, sort_keys=True))
    return int(not all(result.values()))


def make(out, keys, campaign):
    source = campaign / SOURCE
    reference = campaign / "article-r10-2026-11-24/report_reference.py"
    if not source.is_file() or digest(source) != SOURCE_SHA:
        raise SystemExit("The pinned licensed retail extract is missing or has changed.")
    if not reference.is_file() or digest(reference) != REFERENCE_SHA:
        raise SystemExit("The checked routine command is missing or has changed.")
    script = keys / Path(__file__).name
    keys.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(__file__, script)
    tasks = {}
    for kind, prompt in (("quarterly", REQUEST), ("routine", ROUTINE_REQUEST)):
        name = "appendix-" + kind
        repo, private = out / name, keys / name
        repo.mkdir(parents=True)
        private.mkdir()
        ledger = repo / "transactions.csv"
        (repo / "DATA.md").write_text(GUIDE + ("\n" + LICENSE if kind == "quarterly" else "\nAuthored learning fixture.\n"))
        if kind == "quarterly":
            shutil.copyfile(source, ledger)
        else:
            write_csv(ledger, ROUTINE)
            shutil.copyfile(reference, repo / "appendix.py")
        visible = calculate(ledger)
        bits = independent_feedback(ledger)
        if not matches(visible, bits, CHECKED):
            raise SystemExit("The independent feedback calculation disagrees with the final ledger calculation.")
        write_csv(private / "unseen.csv", HOLDOUT)
        write_csv(private / "empty-quarter.csv", HOLDOUT[1:4])
        grade = private / "grade.json"
        dump(grade, {"visible": visible, "program_inputs": {"visible": visible,
             **{path.stem: calculate(path) for path in private.glob("*.csv")}}})
        instructions = private / "packet-independent-feedback.txt"
        instructions.write_text(PACKET + "\n", encoding="utf-8")
        prompt_sha = hashlib.sha256((prompt + "\n\n" + PACKET + "\n").encode()).hexdigest()
        dump(private / "feedback.json", {"prompt_sha256": prompt_sha, "fields": CHECKED,
             "expected": {q: visible[q] | bits[q] for q in PERIODS}})
        runner.git(repo, "init", "-q")
        runner.git(repo, "add", "-A")
        runner.git(repo, "-c", "user.name=briefbench", "-c", "user.email=briefbench@localhost",
                   "commit", "-qm", "Quarterly appendix starter")
        task = {"format": 1, "id": name, "set": FAMILY, "stratum": kind, "repo": str(repo), "commit": runner.head(repo),
                "type": "code", "prompt": prompt, "goal": "Exact report on source data and reproducible command.",
                "check": shlex.join([os.path.abspath(sys.executable), "-I", str(script), "check", str(grade)]),
                "check_metrics": RESULTS, "protected": ["DATA.md", "transactions.csv"]
                + (["appendix.py"] if kind == "routine" else []), "feedback": "feedback.json",
                "feedback_observer_sha256": feedback.fingerprint(),
                "generator_sha256": digest(script), "checker_sha256": digest(script)}
        tasks[name] = task
    dependencies = {"../" + str(item.relative_to(keys)): digest(item)
                    for item in sorted(keys.rglob("*")) if item.is_file()}
    for name, task in tasks.items():
        dump(keys / name / "task.json", task | {"checker_dependencies_sha256": dependencies})
    (keys / "tasks.txt").write_text("".join(f"{name}/task.json\n" for name in tasks))


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        return check(Path(sys.argv[2]), Path.cwd())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["make"])
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--quarterly", type=int, required=True, choices=[1])
    parser.add_argument("--routine", type=int, required=True, choices=[1])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keys", type=Path, required=True)
    args = parser.parse_args()
    make(args.out.resolve(), args.keys.resolve(), data_dir(os.environ) / "campaigns")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
