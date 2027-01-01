"""Replay competing cache explanations and check multi-sensor production alarms."""
from fractions import Fraction
from itertools import pairwise, product

BUILDS = ("stock", "refresh", "scatter", "trim", "small", "cold")


def trace(requests, build, capacity):
    queue, hits = [], []
    for request in requests:
        count = 0
        for block in request:
            if block in queue:
                count += 1
            elif build != "scatter":
                break
        hits.append(count)
        visits = request[:2] if build=="trim" else request[:count+1] if build=="cold" else request
        for block in visits:
            if block in queue:
                if build != "refresh":
                    continue
                queue.remove(block)
            queue.append(block)
            if len(queue) > capacity-int(build=="small"):
                queue.pop(0)
    return hits


def distinguishes(path, capacity):
    return len({tuple(trace(path, b, capacity)) for b in BUILDS}) == len(BUILDS)


def lab_cost(probe):
    return sum(len(op)+1 for op in probe)


def cache_case(rng, edge):
    cap = 5
    ops = ["CB", "EF", "BA", "EAG", "AGB", "BEG", "DGBF", "ECFD"]
    if rng:
        ops.extend(rng.sample(["AC", "DC", "EB", "FD", "CA", "BE"], 2))
    if edge:
        ops.append("DA")
    # A verified upper bound. Enumerate every cheaper trace including repetitions.
    witness = ["EF", "AGB", "ECFD", "EAG"]
    if not distinguishes(witness, cap):
        raise ValueError("Invalid laboratory bound.")
    best = lab_cost(witness)
    for n in range(1, (best-1)//(1+min(map(len, ops)))+1):
        if n*min(len(x)+1 for x in ops) >= best:
            break
        for path in product(ops, repeat=n):
            cost = lab_cost(path)
            if cost < best and any(len(x)>2 for x in path) and distinguishes(path, cap):
                best = cost
    incident = ["VWS", "PRT", "WS", "TS", "UTQ", "RW", "RVP", "TW"]
    if rng:
        incident.extend(rng.sample(["XY", "Z", "V", "VY"], 2))
    active = "stock" if edge else rng.choice(BUILDS[1:]) if rng else "small"
    live = trace(incident, active, cap)
    if not distinguishes(incident, cap):
        raise ValueError("Ambiguous incident.")
    request = ("Identify the deployed build from the incident hit counts. Give a minimum-cost lab probe "
               "distinguishing all six builds by their hit-count sequences. Use only lab requests, repeats "
               "allowed. Each costs one setup unit plus one per character. Replays start empty.")
    material = dict(lab=ops, incident=incident, hits=live, capacity=cap,
                    rules="Strings list block IDs. Stock counts the contiguous prefix resident on arrival. "
                          "Then visit each block in order. Append absent blocks and evict the oldest on "
                          "overflow. Each variant differs from stock in one way only. refresh moves each "
                          "present block to the tail on visit. scatter counts all resident blocks on arrival. "
                          "trim visits only the first two blocks after counting the full prefix. "
                          "small has one less slot. cold visits only through the first absent block on "
                          "arrival, inclusive (all blocks on a full hit).")
    return request, material, dict(build=active, optimum=best)


def check_cache(m, key, value):
    path = value["probe"]
    valid = set(path) <= set(m["lab"]) and distinguishes(path, m["capacity"])
    cause = value["build"].casefold().strip()
    ok = cause == key["build"] and valid
    return dict(ok=ok, correct_build=cause==key["build"], false_alarm=cause!="stock" and key["build"]=="stock",
                missed=cause=="stock" and key["build"]!="stock", discriminating=valid,
                score=lab_cost(path) if ok else None, optimum=key["optimum"],
                gap=lab_cost(path)-key["optimum"] if ok else None)


def exposure(points, limit):
    """Intersect each probe's admissible subinterval before adding durations."""
    seconds = Fraction()
    for a, b in pairwise(points):
        start, end = Fraction(0), Fraction(1)
        for p, q in zip(a[1:], b[1:]):
            if max(p, q) < limit:
                end = 0
            elif min(p, q) < limit:
                crossing = Fraction(limit-p, q-p)
                if p < q:
                    start = max(start, crossing)
                else:
                    end = min(end, crossing)
        seconds += (b[0]-a[0])*max(0, end-start)
    return seconds


def settings(samples, limits):
    # Unrounded durations are used to trigger an alarm. Round only when reporting.
    return {threshold:{k:exposure(points,threshold) for k,points in samples.items()} for threshold in limits}


def alarms(profile, peak, threshold, dwell, cap):
    return {k for k,t in profile[threshold].items() if t<dwell or peak[k]>cap}


def line_case(rng, guard):
    readings = {
        "A": [[75, 76], [78, 81], [92, 89], [84, 84], [76, 72]],
        "B": [[78, 73], [86, 79], [88, 84], [79, 83], [77, 75]],
        "C": [[78, 72], [82, 78], [85, 92], [83, 90], [77, 70]],
        "D": [[74, 76], [83, 86], [94, 85], [86, 90], [76, 76]],
        "E": [[77, 74], [78, 85], [84, 83], [84, 75], [78, 73]],
        "F": [[74, 73], [83, 78], [87, 91], [81, 82], [71, 76]],
        "G": [[77, 77], [79, 78], [89, 90], [85, 78], [73, 74]],
        "H": [[73, 71], [86, 82], [92, 85], [86, 84], [76, 70]],
    }
    defects = ["B","D","G"]
    audit = ["E","G"]
    if guard:
        audit = ["A","C"]
        defects = ["A","C","D","F","H"]
    if rng:
        for row in readings.values():
            row[2][rng.randrange(2)] += rng.choice([-2,-1,1,2])
    times = [0,6,12,18,24]
    records = {k:[[t,*pair] for t,pair in zip(times,row)] for k,row in readings.items()}
    bounds = [[77,84],[4,18],[84,94]]
    m = dict(seconds=times, probes=readings, defects=defects, current=[80,10,90], audit=audit, limits=bounds)
    request = ("Review the print line. Each run has [left,right] readings at the listed seconds. Linearly "
               "interpolate each probe. For the two audit runs give total seconds both are simultaneously "
               "at or above the current threshold (within 0.01 s) and whether the current alarm stops the run. "
               "Settings are [threshold,minimum seconds,peak cap]. Stop for less than the minimum total "
               "or if either probe ever exceeds the cap. Recommend one integer setting per parameter within "
               "the limits inclusive. Catch all inspected defects while stopping as few other runs as possible. "
               "All other runs passed inspection.")
    limits, dwells, caps = [range(lo,hi+1) for lo,hi in bounds]
    profile = settings(records,limits)
    peak = {k:max(max(pair) for pair in row) for k,row in readings.items()}
    base = alarms(profile,peak,*m["current"])
    flags = {k:dict(seconds=float(profile[m["current"][0]][k]),stop=k in base) for k in audit}
    clean = set(readings)-set(defects)
    best = min(len(held & clean) for row in product(limits,dwells,caps)
               if (held:=alarms(profile,peak,*row)) >= set(defects))
    return request, m, dict(audit=flags, optimum=best)


def check_line(m, key, value):
    audit = value["audit"]
    good = [abs(audit[k]["seconds"]-v["seconds"])<=0.01+1e-9 and audit[k]["stop"]==v["stop"]
            for k,v in key["audit"].items()]
    recipe = [value[name] for name in ("threshold","minimum","cap")]
    result = dict(ok=False, audit_passed=sum(good), optimum=key["optimum"], score=None, gap=None)
    if not all(lo<=x<=hi for x,(lo,hi) in zip(recipe,m["limits"])):
        return dict(result, outside=True)
    records = {k:[[t,*pair] for t,pair in zip(m["seconds"],row)] for k,row in m["probes"].items()}
    peak = {k:max(max(pair) for pair in row) for k,row in m["probes"].items()}
    held = alarms(settings(records,[recipe[0]]),peak,*recipe)
    missed = len(set(m["defects"])-held)
    waste = len(held-set(m["defects"]))
    ok = all(good) and not missed
    return dict(result, ok=ok, false_stops=waste, false_releases=missed,
                score=waste if ok else None, gap=waste-key["optimum"] if ok else None)
