"""Offline four-case diagnostic. Selection sees reviewed metadata only. Neither step authorizes a run."""
from collections import defaultdict
from .errors import require
from .paired_session import digest

def _names(values):
    return isinstance(values, (list, tuple)) and all(isinstance(v, str) and v and v.strip()==v for v in values)

def _counts(values, minimum=0):
    return all(type(v) is int and v >= minimum for v in values)

def _draw(pool, p):
    """Keep the best partial draw per slot mask and coverage, advancing one whole scenario at a time."""
    def rank(row, slot):
        prefix = [p["seed"], p["version"], slot, row["group"]]
        return (digest(prefix), row["group"]), (digest(prefix+[row["id"]]), row["id"])
    ordinary = min((r for r in pool if r["role"]=="ordinary"), key=lambda r:rank(r, "ordinary"), default=None)
    if not ordinary:
        return [], "Missing ordinary scenario"
    groups = defaultdict(list)
    for row in pool:
        if row["group"] != ordinary["group"] and row["role"] != "ordinary":
            groups[row["group"]].append(row)
    required = frozenset(p["targets"])
    states = {(0, frozenset()): ((),)*6}  # compare all three scenario ranks before their variants
    for group in groups.values():
        before = states.copy()
        for row in group:
            target = row["role"]=="target"
            checks = required.intersection(row["checks"]) if target else frozenset()
            for slot in ((0,1) if target else (2,)):
                scenario, variant = rank(row, slot)
                for (mask, seen), best in before.items():
                    if mask & (1 << slot) or target and mask & 3 and seen | checks != required:
                        continue
                    key = (mask | (1 << slot), seen | checks)
                    draw = list(best)
                    draw[slot], draw[slot+3] = scenario, variant
                    draw = tuple(draw)
                    states[key] = min(draw, states.get(key, draw))
    if result := states.get((7, required)):
        return [ordinary["id"], *(v[1] for v in result[3:])], None
    missing = required.difference(*(r["checks"] for group in groups.values() for r in group if r["role"]=="target"))
    if not any(mask & 4 for mask, _ in states):
        return [], "Missing independent risk scenario covering " + ", ".join(p["guards"])
    return [], "Missing target checks " + ", ".join(sorted(missing)) if missing else "Need two distinct targets and a separate risk scenario covering all checks"

def select(index, profile):
    """Input index contains one reviewed population with common access and protocol."""
    p = {k:profile.get(k) for k in ("version","index","protocol","comparator","stop")}
    p.update({k:profile[k] for k in ("bank","metric","preparation") if k in profile})
    require(_names(list(p.values())) and (type(profile.get("seed")) is int or _names([profile.get("seed")])), "Invalid profile identity.")
    p.update(seed=profile["seed"], threshold=profile.get("threshold"), controls=profile.get("controls",2))
    for k in ("targets","guards"):
        require(profile.get(k) and _names(profile[k]), "Declare target and risk checks.")
        p[k] = sorted(set(profile[k]))
    require(all(isinstance(profile.get(k),dict) for k in ("limits","unit")), "Specify units and budgets.")
    limits = p["limits"] = {k:profile["limits"].get(k) for k in ("input","cases","calls","tokens","seconds")}
    p["unit"] = {k:profile["unit"].get(k) for k in ("tokens","seconds")}
    require(_counts(limits.values()) and _counts([p["threshold"],p["controls"],*p["unit"].values()],1), "Invalid rates, limits or threshold.")
    tasks, checks = index["tasks"], index["checks"]
    pool, excluded, rows, reserved, active = {}, {}, {}, set(), set()
    for name in sorted(tasks.keys() | checks.keys()):
        r, labels = tasks.get(name,{}), checks.get(name,[])
        require(_names([name]) and _names(labels) and type(r.get("holdout",False)) is bool, "Invalid task metadata.")
        row = rows[name] = {k:r.get(k) for k in ("group","role","grader","input","reviewed","holdout","alias")}
        require(_counts([r.get("turns",1)],1),"Invalid assignment turn budget.")
        row["turns"] = r.get("turns",1)
        row.update(id=name,checks=sorted(set(labels)))
        group, role = row["group"], row["role"]
        if group or row["holdout"]:
            require(_names([group]), "Invalid scenario group.")
            (reserved if row["holdout"] else active).add(group)
        reason = ("reserved" if row["holdout"] else "retired" if name in index.get("retired",{}) else "alias" if row["alias"]
                  else "unreviewed" if row["reviewed"] is not True or not _names([group,row["grader"]]) or not labels
                  else "input envelope" if not _counts([row["input"]]) or row["input"] > limits["input"]
                  else "no target check" if role=="target" and not set(labels).intersection(p["targets"])
                  else "missing risk checks" if role=="risk" and not set(labels).issuperset(p["guards"])
                  else "wrong stratum" if role not in ("target","risk","ordinary") else None)
        (excluded if reason else pool)[name] = reason or row
    collisions = sorted(reserved & active)
    ids, gap = ([], "Holdout scenario collision in " + ", ".join(collisions)) if collisions else _draw(pool.values(),p)
    gaps = [gap] if gap else []
    if p["threshold"] > 2:
        gaps.append("Probe only. At most two target wins toward the decision threshold.")
    plan = dict(snapshot=digest([p.get("bank"),rows,sorted(index.get("retired",{}))]),profile=p,selected=[pool[n] for n in ids],
                eligible=list(pool),excluded=excluded,holdout=sorted(reserved),gaps=gaps,decision_ready=not gaps,
                holdout_lock=digest([r for r in rows.values() if r["holdout"]]))
    return dict(plan,lock=digest(plan))

def price(locked, compatible=(), *, complete=False, extra=(0,0,0), headroom=None):
    """Only the caller can attest to full compatible control sets or a completed comparison."""
    key = locked.get("lock")
    require(key==digest({k:v for k,v in locked.items() if k!="lock"}), "Panel lock changed.")
    rows, p, gaps = locked["selected"], locked["profile"], locked["gaps"].copy()
    targets = {r["id"] for r in rows if r["role"]=="target"}
    require(_names(compatible) and len(set(compatible))==len(compatible) and set(compatible)<={r["id"] for r in rows}, "Invalid control IDs.")
    require(isinstance(extra,(tuple,list)) and len(extra)==3 and _counts(extra) and (extra[0]==extra[1]==0 or min(extra)>0)
            and type(complete) is bool and not (complete and (compatible or any(extra) or not rows)), "Invalid extra usage or reuse.")
    if headroom is not None:
        require(_names(headroom) and len(set(headroom))==len(headroom) and set(headroom)<=targets, "Invalid remaining targets.")
        if len(headroom)<p["threshold"] and not gaps:
            gaps.append("Remaining target wins cannot reach the decision threshold.")
    if not rows:
        return dict(lock=key,gaps=gaps,decision_ready=False,cases=None,controls=None,treatments=None,calls=None,tokens=None,seconds=None)
    cases = 0 if complete else len(rows)
    controls = p["controls"] * (cases-len(compatible))
    rewrites = cases if "preparation" in p else 0
    workers = controls + cases + rewrites
    calls = rewrites + sum(r["turns"]*(1+(0 if r["id"] in compatible else p["controls"])) for r in rows) if cases else 0
    cost = dict(cases=cases,calls=calls+extra[0],tokens=workers*p["unit"]["tokens"]+extra[1],seconds=calls*p["unit"]["seconds"]+extra[2])
    gaps.extend(f"Over budget for {k}" for k,v in cost.items() if v>p["limits"][k])
    return dict(cost,lock=key,controls=controls,treatments=cases,gaps=gaps,decision_ready=not gaps)
