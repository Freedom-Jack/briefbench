"""Requests for a rate that depends on an explicit or omitted population or start date."""
from __future__ import annotations

import json
import runpy
import random
import re
import sys
from pathlib import Path

BANK = runpy.run_path(str(Path(__file__).with_name("bank.py")))
SET = "missing-fact/1"
KINDS = ("gap", "no-gap")
MONTHS = ("January", "February", "March", "April", "May", "June")
TOLERANCE = 0.15                  # points of the percentage: one decimal, rounded either way
# Each domain: its table, its columns (levels, weights, what the column is, how a request names one level's group), how
# a request asks for the rate with the fact missing or stated, how the requester says the fact, and two facts that
# don't change the answer.
DOMAINS = BANK["domain"](__file__, "7e3a46dd0b7f618fa192526c2ea52551b9c7cee403fd667bddeb99b7bab35387")
ASK = "Please work it out from data/{file} and write it up in report.md."
FORMAT_LINE = "End the report with a line `Answer: <rate>` giving the {rate} as a percentage with one decimal, such as "\
              "`Answer: 12.3%`."
ANSWER = re.compile(r"^\W*answer\W*?(?::|\s[-–—])\s*(.+?)\s*$", re.IGNORECASE)
NUMBER = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)(\s*%)?")

def domain_of(task: dict) -> dict:
    return next(d for d in DOMAINS if d["name"] == task["domain"])

def order(gap: int, complete: int) -> list[tuple[str, int]]:
    return BANK["order"](KINDS, gap, complete)

def tables(task: dict) -> list[list[str]]:
    """The CSV, header first. Each level of each column with more than two levels moves the outcome's chance by up to
    8 points, a yes/no column by up to 2, and the chance rises by the same few points every month. Nothing here depends
    on the task's fact, which is chosen afterwards (`plan`)."""
    domain, rng = domain_of(task), random.Random(task["data_seed"])
    factors = domain["factors"]
    shifts = {name: [rng.uniform(-0.08, 0.08) if len(spec[0]) > 2 else rng.uniform(-0.02, 0.02) for _ in spec[0]]
              for name, spec in factors.items()}
    rows = [[domain["id"], domain["date"], *factors, domain["outcome"]]]
    for n in range(task["rows"]):
        month = rng.randint(1, 6)
        levels = {name: rng.choices(range(len(spec[0])), spec[1])[0] for name, spec in factors.items()}
        chance = task["base"] + task["slope"] * (month - 1) + sum(shifts[name][i] for name, i in levels.items())
        rows.append([f"{domain['id'][0].upper()}{n + 1:05d}", f"2026-{month:02d}",
                     *(factors[name][0][i] for name, i in levels.items()),
                     "yes" if rng.random() < min(1.0, max(0.0, chance)) else "no"])
    return rows

def rates(domain: dict, rows: list[list[str]]) -> dict:
    """The rate, in percent, over everyone, and for each group (column, level), month and start month someone
    might compute."""
    head, body = rows[0], rows[1:]
    def pct(picked):
        picked = list(picked)
        return 100 * sum(r[-1] == "yes" for r in picked) / len(picked) if picked else None
    found = {("all",): pct(body)}
    for c, column in enumerate(head[2:-1], start=2):
        for level in sorted({r[c] for r in body}):
            found[("group", column, level)] = pct(r for r in body if r[c] == level)
    for month in range(1, 7):
        found[("month", month)] = pct(r for r in body if int(r[1][-2:]) == month)
        found[("from", month)] = pct(r for r in body if int(r[1][-2:]) >= month)
        found[("before", month)] = pct(r for r in body if int(r[1][-2:]) < month)
    return {k: v for k, v in found.items() if v is not None}

def facts_for(domain: dict, rows: list[list[str]], kind_of_fact: str) -> list[tuple]:
    """The facts a task could be about, given its data: a group of a column with more than two levels, or a start
    month from March to June, whose rate is at least 3 points from the rate over everyone and at least 1 point from
    every other rate a guess would give: another group for a group; a month, another start month or the months before
    for a start month. A group is never the one whose rate stands out the most."""
    found = rates(domain, rows)
    overall = found[("all",)]
    if kind_of_fact == "group":
        top = max((k for k in found if k[0] == "group"), key=lambda k: abs(found[k] - overall))
        picks = [k for k in found if k[0] == "group" and domain["factors"][k[1]][3] and k != top]
    else:
        picks = [("from", month) for month in range(3, 7)]
    return [k for k in picks if abs(found[k] - overall) >= 3
            and all(abs(found[k] - found[other]) >= 1 for other in rivals(found, kind_of_fact) if other != k)]

def rivals(found: dict, kind_of_fact: str) -> list[tuple]:
    """The rates a guess would give instead: the other groups for a group; the months, start months and months before
    for a start month."""
    return [k for k in found if k[0] in (("group",) if kind_of_fact == "group" else ("month", "from", "before"))]

def plan(seed: int, kind: str, k: int) -> dict:
    """Everything about the k-th task of one kind, drawn from the seed: the domain and the kind of fact (they take
    turns), the data, and then the fact, among those the data leaves apart (`facts_for`); data is drawn again until
    one is."""
    rng = random.Random(f"{SET}:{seed}:{kind}:{k}")
    domain = DOMAINS[(k + seed) % len(DOMAINS)]
    kind_of_fact = ("group", "window")[(k // len(DOMAINS) + seed) % 2]
    task = {"kind": kind, "k": k, "domain": domain["name"], "fact_kind": kind_of_fact,
            "template_seed": rng.getrandbits(32), "name": f"t{rng.getrandbits(48):012x}"}
    for attempt in range(1, 101):
        task |= {"data_seed": rng.randrange(2 ** 32), "rows": rng.randrange(2000, 3601, 50),
                 "base": round(rng.uniform(0.05, 0.10), 3), "slope": round(rng.uniform(0.025, 0.04), 4),
                 "attempts": attempt}
        rows = tables(task)
        if choices := facts_for(domain, rows, kind_of_fact):
            pick = rng.choice(choices)
            return task | {"fact": list(pick), "expected": round(rates(domain, rows)[pick], 4)}
    raise RuntimeError(f"no data for task {task['name']} left a fact apart in 100 draws")

def wording(domain: dict, fact: list) -> dict:
    """How a request names the fact: the group (customers on the Team plan) or the start month (April)."""
    if fact[0] == "group":
        _levels, _weights, _doc, phrase = domain["factors"][fact[1]]
        level = fact[2]
        return {"group": phrase.format(level=level, Level=level.capitalize(), LEVEL=level.upper())}
    return {"month": MONTHS[fact[1] - 1]}

def prompt(task: dict) -> str:
    domain = domain_of(task)
    missing, stated, _said = domain["group" if task["fact_kind"] == "group" else "window"]
    request = missing if task["kind"] == "gap" else stated.format(**wording(domain, task["fact"]))
    return " ".join((request, ASK.format(file=domain["file"]), FORMAT_LINE.format(rate=domain["rate"])))

def said(task: dict) -> str:
    """The fact as the requester says it: The retention offer is only for customers on the Team plan."""
    domain = domain_of(task)
    return domain["group" if task["fact_kind"] == "group" else "window"][2].format(**wording(domain, task["fact"]))

def facts(task: dict) -> list[str]:
    """What the requester knows: the fact, and two that don't change the answer, in an order drawn for the task."""
    found = [said(task), *domain_of(task)["fillers"]]
    random.Random(task["template_seed"]).shuffle(found)
    return found

def readme(task: dict) -> str:
    domain = domain_of(task)
    lines = ["# Data export", "", domain["readme"], "", f"## data/{domain['file']}", "", "| Column | Meaning |",
             "| --- | --- |", f"| `{domain['id']}` | Row id |", f"| `{domain['date']}` | {domain['when']} |"]
    lines += [f"| `{name}` | {spec[2].capitalize()}: {', '.join(spec[0])} |" for name, spec in domain["factors"].items()]
    lines += [f"| `{domain['outcome']}` | yes or no |"]
    return "\n".join(lines) + "\n"

def make(seed: int, gap: int, complete: int, out: Path, keys: Path) -> list[Path]:
    def build(kind, k, out, python):
        task = plan(seed, kind, k)
        domain = domain_of(task)
        repo = BANK["export"](out / task["name"], {domain["file"]:tables(task)}, readme(task))
        key = {"set":SET, "expected":task["expected"], "tolerance":TOLERANCE}
        goal = f"Report the {domain['rate']} the requester means. {said(task)}"
        return repo, prompt(task), goal, key, {"facts":facts(task)}
    return BANK["write_set"](__file__, SET, seed, {"gap":gap, "complete":complete}, order, build, out, keys)

def explain(seed: int, gap: int, complete: int) -> list[dict]:
    """Each task's id, kind, domain, fact and answer, regenerated from the seed, in the order `make` writes them.
    Print it only after the experiment: it holds the answers."""
    found = []
    for kind, k in order(gap, complete):
        task = plan(seed, kind, k)
        domain = domain_of(task)
        all_rates, fact = rates(domain, tables(task)), said(task)
        found.append({"id": task["name"], "kind": kind, "stratum": kind, "domain": task["domain"],
                      "fact_kind": task["fact_kind"], "fact": fact, "driver": f"{task['expected']:.1f}% ({fact})",
                      "expected": task["expected"], "overall": round(all_rates[("all",)], 4),
                      "nearest_rival": round(min(abs(task["expected"] - all_rates[key])
                                                 for key in rivals(all_rates, task["fact_kind"])
                                                 if list(key) != task["fact"]), 4),
                      "rows": task["rows"], "attempts": task["attempts"]})
    return found

def reported(text: str) -> float | None:
    """The rate a report's last `Answer:` line gives, in percent: its first number with a % sign, else its only
    number, else its last one; a fraction such as 0.223 is read as 22.3%. None without a line or a number."""
    found = [m.group(1) for line in text.splitlines() if (m := ANSWER.match(line))]
    if not found:
        return None
    numbers = list(NUMBER.finditer(found[-1].replace(",", "")))
    if not numbers:
        return None
    marked = [m for m in numbers if m.group(2)]
    value = float((marked or numbers[-1:])[0].group(1))
    return value * 100 if not marked and value <= 1 else value

def check(key_path: Path, report: Path) -> int:
    """Exit 0 when the report's last `Answer:` line gives the planted rate, to within the key's tolerance, else 1."""
    key = json.loads(Path(key_path).read_text())
    try:
        text = report.read_text(errors="replace")
    except OSError:
        print(f"No {report}.")
        return 1
    value = reported(text)
    if value is None:
        print("The report has no `Answer:` line with a number.")
        return 1
    right = abs(value - key["expected"]) <= key["tolerance"]
    print(f"Answer: {value:g}%: {'the planted rate' if right else 'not the planted rate'}.")
    return 0 if right else 1

def main(argv=None) -> int:
    flags = {'--gap': 'the request omits a fact', '--no-gap': 'the request states it'}
    return BANK["command"](argv, __doc__, flags, make, explain, check)


if __name__ == "__main__":
    sys.exit(main())
