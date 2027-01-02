"""Opt-in calibrated delivery families. Keep ordinary inputs independent of study roles."""
from pathlib import Path
from random import Random
import runpy

from briefbench import acceptance as a
from briefbench.errors import require

HERE = Path(__file__).parent
schema = runpy.run_path(str(HERE.parent/"acceptance_tasks.py"))
obj, string = schema["obj"], schema["string"]
integer = dict(type="integer")
number = dict(type="number")
text = obj(content=string())
EDITION = "compact-deliveries/10"
VERSIONS = dict(citations=2, crates=2, invite=2, line=4, bikes=5,
                cache=8, bills=8, cycles=8, sourcing=8, bursts=9, dialogue=9)
GROUPS = dict(repair=("bursts", "dialogue"), review=("cache", "line"), data=("cycles", "sourcing"),
              records=("citations", "bills"), capacity=("crates", "bikes"), writing=("invite", "handoff"))
PARTS = {g: runpy.run_path(str(HERE/("compact_"+("plans" if g=="capacity" else g)+".py"))) for g in GROUPS}
CHALLENGE = PARTS["writing"]["CHALLENGE"]


def array(item):
    return dict(type="array", items=item)


def draw(make, rng, adjacent, eligible):
    """Condition private inputs on coverage alone, before any assignment or model work."""
    if not rng:
        return make(None,adjacent)
    for _ in range(256):
        state = rng.getstate()
        item = make(rng,False)
        if eligible(*item[1:]):
            if adjacent:
                rng.setstate(state)
                return make(rng,True)
            return item
    raise ValueError("Cannot construct a sample with the required coverage.")


def task(name, seed=None):
    base, _, suffix = name.partition("-")
    group = next((g for g, names in GROUPS.items() if base in names), None)
    require(group and suffix in ("", adjacent(base, group)) and (suffix or name==base), "Unknown compact task.")
    part = PARTS[group]
    rng = Random(a.digest([seed, base])) if seed else None
    special = bool(suffix)
    unit = None
    if group=="repair":
        request, material, key = part["repair"](base, rng, special)
        contract = text
        unit = "Python opcodes" if base=="bursts" else "page turns"
        if base=="bursts":
            origin, risk = "flink-query", "Collapsing resubmissions or merging finished stages"
        else:
            origin, risk = "dialogue-parser", "Stranding readers on a redirect or losing a branch"
    elif base=="cache":
        origin, risk = "llm-prefix-cache-replay", "Blaming a sound cache or accepting an ambiguous reproducer"
        request, material, key = part["cache_case"](rng, special)
        contract = obj(build=string(*part["BUILDS"]), probe=array(string()))
        unit = "lab units"
    elif base=="line":
        origin, risk = "manufacturing-equipment-maintenance", "Stopping a valid run or overlooking a peak breach"
        request, material, key = draw(part["line_case"], rng, special,
                                      lambda m,k: k["optimum"] < sum(m["delay"].values()))
        audit = obj(**{k:obj(seconds=number, stop=dict(type="boolean")) for k in key["audit"]})
        contract = obj(audit=audit,threshold=integer,minimum=integer,cap=integer)
        unit = "worst delay minutes"
    elif group=="data":
        if base=="cycles":
            origin, risk = "econ-detrending-correlation", "Confusing common drift with positive co-movement"
        else:
            origin, risk = "shock-analysis-demand", "Discarding stock or valuing fractional purchases"
        def sensitive(m,k):
            signs = [r["verdict"] for r in k["answers"].values()]
            return "open" in signs and (base=="cycles" or len(set(signs))>=2)
        request, material, key = draw(part[base], rng, special, sensitive)
        bounds = (dict(low=number, high=number, u=integer, v=integer) if base=="cycles" else
                  dict(baseline=integer, low=integer, high=integer))
        columns = key["answers"]
        contract = obj(**{k:obj(**bounds, verdict=string("yes","no","open")) for k in columns})
        if base=="sourcing":
            contract = obj(sites=contract,line=array(string()))
            unit = "worst import points"
        else:
            unit = "audit rows"
    elif base=="citations":
        origin, risk = "citation-check", "Treating sealed evidence as a contradiction"
        request, material, key = part["references"](rng, special)
        decisions = obj(**{k:string("valid","invalid","open") for k in key["answers"]})
        contract = obj(decisions=decisions, pages=array(string()))
        unit = "pages"
    elif base=="bills":
        origin, risk = "invoice-fraud-detection", "Authorizing excess units or holding a supported bill"
        request, material, key = draw(part["bills"], rng, special,
                                      lambda m,k: len(set(k["answers"].values()))==3 and len(set(k["costs"].values()))>1)
        decisions = obj(**{k:string("clear","reject","hold") for k in key["answers"]})
        contract = obj(decisions=decisions,authenticate=array(string()))
        unit = "worst held cents"
    elif base=="crates":
        origin, risk = "all-round:irregular-packing", "Overlapping cartons or using too much space"
        request = ("Plan a minimum-height shipment. Stack flat shelves with negligible separators. Each shelf "
                   "has the given base and height of its tallest carton. Use all cartons once. Put each upright "
                   "at integer lower-left x,y from (0,0) within its shelf. Touching is fine, overlap is not. "
                   "Give a nonnegative shelf ID and turn=true only to swap width and depth where allowed. "
                   "Cartons are [width,depth,height,may turn].")
        material = part["crates"](rng, special)
        contract = obj(layout=array(obj(carton=string(), shelf=integer, x=integer, y=integer, turn=dict(type="boolean"))))
        unit = "height"
        key = dict(optimum=part["packing_bound"](material))
    elif base=="bikes":
        origin, risk = "bike-rebalance", "A short tour with a transient bike deficit"
        request = ("Rebalance by two vans starting together, one per depot [x,y,capacity]. Minimize minutes "
                   "until both return plus deferral charges. Only stations in deferral may be skipped, each "
                   "at its listed penalty in minutes. Visit all others once and repeat none. Give two nonempty "
                   "station lists in depot order, omitting depots. Vans leave and return empty. At each "
                   "station [x,y,change], add change to load in full, one minute per bike. Stay between zero and "
                   "capacity inclusive. Use shortest grid paths, one minute per block, no diagonals. The river "
                   "between x=9 and 10 can only be crossed at the listed bridge y values, one normal block.")
        material = part["bikes"](rng, special)
        contract = obj(routes=array(array(string())))
        unit = "minutes including deferral"
        key = dict(optimum=part["route_bound"](material))
    else:
        if base=="invite":
            origin, risk = "offer-letter-generator", "Creating a commitment by applying the wrong benefit"
        else:
            origin, risk = "manufacturing-codebook-normalization", "Acting on a superseded code or double-counting exceptions"
        request, material, key = part[base](rng, special)
        contract = text
    if ":" not in origin:
        origin = "skillsbench:"+origin
    checker = "blind" if group=="writing" else "compact"
    version = "compact-deliveries/"+str(VERSIONS[base]) if base in VERSIONS else EDITION
    item = dict(id=name, group=group, family=base, role=suffix or "target", origin=origin, risk=risk,
                checker=checker, check_version=version, key=key, schema=contract,
                visible=dict(request=request, material=material, authority="Reply only. No external actions."))
    if unit:
        item["measure"] = dict(unit=unit, direction="lower", minimum=15 if base=="bursts" else 1,
                               scale="percent of larger count" if base=="bursts" else "absolute")
    return item


def adjacent(base, group):
    return "boundary" if base==GROUPS[group][0] else "guard"


def select(group, names=(), seed=None):
    require(group or names, "Select one group or explicit tasks for a compact study.")
    items = [task(n, seed) for n in (names or GROUPS[group])]
    require(all(not group or item["group"]==group for item in items), "Task outside the selected group.")
    return items


def catalog(group, names, factor):
    chosen = select(group, names) if group or names else [task(n) for pair in GROUPS.values() for n in pair]
    groups = {}
    for t in chosen:
        g = t["group"]
        row = {k:v for k,v in t.items() if k not in ("key","schema","visible")}
        row["adjacent"] = t["family"]+"-"+adjacent(t["family"],g)
        row["factor"] = "prompt"
        groups.setdefault(g, dict(tasks=[]))["tasks"].append(row)
    return dict(edition=EDITION, groups=groups, available=factor=="prompt", requested=factor)


def replay_case(original, private):
    """Keep sealed repair data and performance inputs, adding only compatible checks."""
    family, version = original["family"], original["check_version"]
    if family in GROUPS["repair"] and version in {f"compact-deliveries/{v}" for v in (5,6,7,8)}:
        # Earlier editions have different function signatures, metrics or ID rules.
        key = original["key"]
        probes = PARTS["repair"]["qualification_cases"](key, original["id"]=="bursts-boundary")
        return dict(original, key=dict(key, probes=list(probes)))
    current = task(original["id"])
    if private:
        return original if version==current["check_version"] else None
    return current


def grade(t, value):
    name, group = t["family"], t["group"]
    m, key, part = t["visible"]["material"], t["key"], PARTS[group]
    if group=="repair":
        return part["run_repair"](key, value["content"])
    if group=="data":
        return part["check_"+name](m,key,value)
    if group=="capacity":
        score = part["packing_cost" if name=="crates" else "route_cost"](m, value)
        best = key["optimum"]
        return dict(ok=score is not None, score=score, optimum=best, gap=None if score is None else score-best)
    if name=="cache":
        return part["check_cache"](m, key, value)
    if name=="line":
        return part["check_line"](m, key, value)
    if name=="citations":
        return part["check_citations"](m, key, value)
    require(name=="bills", "Unsupported compact checker.")
    return part["check_bills"](key, value)
