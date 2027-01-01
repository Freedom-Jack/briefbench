"""Private offline accounting for the two-batch ordinary research comparison.

No source fetching, model runner, semantic grader or approval mechanism.
Only the coordinator sees the sealed key. Keep all data outside the checkout.
"""
from collections import Counter
from hashlib import sha256
import json
import math
import secrets


SLOTS = tuple(batch+task for batch in "12" for task in "NCDJ")
COST = {"calls","tokens","seconds","weekly","window","review_minutes"}
FOLLOW = {"stop","reuse","checked","plan"}
OPPORTUNITIES = {"discover","exclude","compare","narrow"}
TAGS = {"nonengineering","short","mixed_or_empty"}


def pin(value):
    return sha256(json.dumps(value,sort_keys=True,allow_nan=False).encode()).hexdigest()


def require(ok):
    if not ok:
        raise ValueError("Check the frozen roster, limits, anonymous judgments and complete accounting.")


def stamp(value):
    require(isinstance(value,str) and len(value)==64 and all(x in "0123456789abcdef" for x in value))
    return value


def count(value):
    return type(value) is int and value>=0


def costs(row,*,limits=False):
    require(row.keys()==COST)
    for k,v in row.items():
        if not limits and v is None:
            continue
        require(type(v) in (float,int) and math.isfinite(v) and v>=0 and (k not in ("tokens","calls") or count(v)))


def freeze(roster,versions,protocol,limits):
    """Pin the common protocol, hidden checks and random order before any answer."""
    require(roster.keys()==set(SLOTS) and versions.keys() in ({"A","B"},{"A","B","F"}))
    require(len({stamp(v) for v in versions.values()})==len(versions))
    require(limits.keys()=={"per_answer","total"})
    for budget in limits.values():
        costs(budget,limits=True)
    for field in ("source","family","input","criterion"):
        require(len({stamp(row[field]) for row in roster.values()})==len(SLOTS))
    tickets = []
    for key in SLOTS:
        row = roster[key]
        require(set(row["dimensions"])<=set(range(1,7)) and row["dimensions"]
                and all(type(d) is int for d in row["dimensions"]) and count(row["discoverable"])
                and set(row["opportunities"])<=OPPORTUNITIES and set(row["tags"])<=TAGS)
        for arm in sorted(versions):
            if arm!="F" or key[1] in "NC":
                tickets.append((secrets.token_hex(16),key,arm))
    secrets.SystemRandom().shuffle(tickets)
    body = dict(roster=roster,versions=versions,protocol=stamp(protocol),limits=limits,tickets=tickets)
    return dict(key=json.loads(json.dumps(body)),commitment=pin(body))


def total(rows):
    return {k:sum(r[k] for r in rows) if all(r[k] is not None for r in rows) else None for k in sorted(COST)}


def within(row,limits):
    return all(value is not None and value<=limits[k] for k,value in row.items())


def check_vote(row,v,limit):
    costs(v["cost"])
    stamp(v["evidence"])
    require(v["result"] in ("pass","error","unknown") and type(v["serious"]) is bool
            and type(v["rescued"]) is bool and type(v["policy_only"]) is bool)
    require((type(v["first"]) is int and v["first"] in row["dimensions"])
            if v["result"]=="error" else v["first"] is None)
    require(not v["policy_only"] or v["result"]=="error" and not v["serious"])
    for k in ("misses","unsupported","advanced","due","unexpected","failures"):
        require(count(v[k]))
    require(v["followed"].keys()==FOLLOW and all(map(count,v["followed"].values())))
    require(v["misses"]<=row["discoverable"] and v["unsupported"]<=v["advanced"]
            and sum(v["followed"].values())<=v["due"])
    excess = any(x is not None and x>limit[k] for k,x in v["cost"].items())
    require(not (excess or v["serious"] or v["rescued"]) or v["result"]=="error" and not v["policy_only"])


def statistics(rows,roster):
    votes = list(rows.values())
    passed = sum(v["result"]=="pass" for v in votes)
    spent = total([v["cost"] for v in votes])
    return dict(assigned=len(rows),passed=passed,results=Counter(v["result"] for v in votes),
        first_error=Counter(v["first"] for v in votes if v["first"]),serious=sum(v["serious"] for v in votes),
        misses=[sum(v["misses"] for v in votes),sum(roster[k]["discoverable"] for k in rows)],
        unsupported=[sum(v["unsupported"] for v in votes),sum(v["advanced"] for v in votes)],
        followed=[sum(sum(v["followed"].values()) for v in votes),sum(v["due"] for v in votes)],
        routes={k:sum(v["followed"][k] for v in votes) for k in sorted(FOLLOW)},
        unexpected=sum(v["unexpected"] for v in votes),failures=sum(v["failures"] for v in votes),
        unknown_positions=[k for k,v in rows.items() if v["result"]=="unknown"],
        cost=spent,per_pass={k:v/passed if passed and v is not None else None for k,v in spent.items()})

def compare(arm,arms,notes):
    outcomes,quality,policy,diagnosis = {},Counter(),[],[]
    for k,v in arms[arm].items():
        b = arms["B"][k]
        left,right = v["result"],b["result"]
        pair = pin(sorted((v["ticket"],b["ticket"])))
        note = notes.pop(pair)
        stamp(note["evidence"])
        if "unknown" in (left,right):
            outcome = "unresolved"
        elif left==right:
            outcome = "both pass" if left=="pass" else "both fail"
        else:
            outcome = "corrected" if right=="pass" else "regression"
        outcomes[k] = outcome
        if outcome=="both pass":
            winner = note["better"]
            require(winner in ("tie","unknown",v["ticket"],b["ticket"]))
            quality[{v["ticket"]:arm,b["ticket"]:"B"}.get(winner,winner)] += 1
        else:
            require(note["better"] is None)
        if v["policy_only"] or b["policy_only"]:
            policy.append(k)
        if note["reading"] is not None:
            require(arm=="F" and outcome=="corrected" and note["reading"] in ("relation","local"))
            diagnosis.append(k)
    gains = [k for k,o in outcomes.items() if o=="corrected" and k not in policy]
    return dict(inputs=outcomes,counts=Counter(outcomes.values()),quality=quality,policy_only=policy,
                corrections=gains,reading=diagnosis)


def assess(key,commitment,votes,pairs,overhead,known):
    """After independent review. Missing work still needs an explicit disposition and cost record."""
    require(pin(key)==stamp(commitment) and type(known) is bool)
    roster,limits = key["roster"],key["limits"]
    require(votes.keys()=={ticket for ticket,_,_ in key["tickets"]})
    arms = {k:{} for k in key["versions"]}
    for ticket,k,arm in key["tickets"]:
        vote = votes[ticket]
        check_vote(roster[k],vote,limits["per_answer"])
        arms[arm][k] = dict(vote,ticket=ticket)
    costs(overhead)
    spent = total([overhead]+[v["cost"] for v in votes.values()])
    budget = within(spent,limits["total"]) and all(within(v["cost"],limits["per_answer"]) for v in votes.values())
    stats = {k:statistics(rows,roster) for k,rows in arms.items()}
    notes = dict(pairs)
    main = compare("A",arms,notes)
    diagnostic = compare("F",arms,notes) if "F" in arms else None
    require(not notes)
    missing = {}
    for field,required in (("dimensions",set(range(1,7))),("opportunities",OPPORTUNITIES),("tags",TAGS)):
        missing[field] = sorted(required.difference(*(row[field] for row in roster.values())))
    qualified = budget and not any(missing.values()) and stats["B"]["passed"]==8
    # With eight B passes an unresolved A is at best a tie for A. Never credit it as a correction.
    def both(keys):
        return any(a[0]!=b[0] and roster[a]["family"]!=roster[b]["family"] and (a[1]!="J" or b[1]!="J")
                   for a in keys for b in keys)
    improved = known and qualified and both(main["corrections"]) and not main["counts"]["regression"]
    if diagnostic is not None:
        scan = {k:v for k,v in arms["B"].items() if k in arms["F"]}
        diagnostic["B_scan"] = statistics(scan,roster)
        diagnostic["supported"] = (known and qualified and not diagnostic["counts"]["regression"]
                                   and both([k for k in diagnostic["reading"] if k in diagnostic["corrections"]]))
    return dict(commitment=commitment,answers=len(votes),arms=stats,main=main,diagnostic=diagnostic,
                missing=missing,cost=spent,overhead=overhead,budget_verified=budget,known_checked=known,
                qualified=qualified,improved=improved,approved=False,
                scope="This frozen sample only. Check evidence, isolation and accounting separately. No adoption.")
