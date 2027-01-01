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
    ops = ["CB","EF","EAG","AGB","BEG","ECFD"]
    if rng:
        ops.append(rng.choice(["AC", "DC", "EB", "FD", "CA", "BE"]))
    if edge:
        ops.append("DA")
    # A verified upper bound. Enumerate every cheaper trace including repetitions.
    witness = ["EF", "AGB", "ECFD", "EAG"]
    starts = [["EF","CB"],["EF","AGB"]]
    if witness[:2] not in starts or not distinguishes(witness, cap):
        raise ValueError("Invalid laboratory bound.")
    best = lab_cost(witness)
    for first in starts:
        for n in range((best-1-lab_cost(first))//(1+min(map(len,ops)))+1):
            for tail in product(ops,repeat=n):
                path = first+list(tail)
                cost = lab_cost(path)
                if cost < best and distinguishes(path,cap):
                    best = cost
    incident = ["VWS", "PRT", "WS", "TS", "UTQ", "RW", "RVP", "TW"]
    if rng:
        incident.extend(rng.sample(["XY", "Z", "V", "VY"], 2))
    active = "stock" if edge else rng.choice(BUILDS[1:]) if rng else "small"
    live = trace(incident, active, cap)
    if not distinguishes(incident, cap):
        raise ValueError("Ambiguous incident.")
    request = ("Identify the deployed build from the incident hit counts. Give a minimum-cost lab probe "
               "separating all six builds by their hit-count sequences. Include either startup pair first, "
               "then any lab requests, repeats allowed. Charge 1 plus string length for each request "
               "including startup. Incident and probe each start empty.")
    material = dict(lab=ops,startup=starts,incident=incident,hits=live,capacity=cap,
                    rules="Strings list block IDs. Stock counts the resident prefix on arrival. Then visit "
                          "blocks left to right, appending missing ones and evicting oldest on overflow. "
                          "Each variant changes only one rule. refresh moves present blocks to the back on "
                          "visit. scatter counts all resident blocks on arrival. trim visits just the first "
                          "two after counting. small has one fewer slot. cold visits through the first "
                          "missing block on arrival, inclusive (all on a full hit).")
    return request, material, dict(build=active, optimum=best)


def check_cache(m, key, value):
    path = value["probe"]
    valid = (path[:2] in m["startup"] and set(path)<=set(m["lab"]) and distinguishes(path,m["capacity"]))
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


def profiles(m):
    for offset in m["offsets"]:
        records = {k:[[t,a+offset,b-offset] for t,(a,b) in zip(m["seconds"],row)]
                   for k,row in m["probes"].items()}
        lo,hi = m["limits"][0]
        peak = {k:max(max(point[1:]) for point in row) for k,row in records.items()}
        yield settings(records,range(lo,hi+1)),peak


def stop_cost(m, schedules, recipe):
    bad = set(m["defects"])
    blocked = [alarms(profile,peak,*recipe) for profile,peak in schedules]
    missed = len(bad-set.intersection(*blocked))
    waste = max(sum(m["delay"][k] for k in row-bad) for row in blocked)
    return missed, waste


def line_case(rng, guard):
    readings = {
        "A": [[74, 76], [79, 81], [92, 89], [85, 84], [77, 72]],
        "B": [[77, 74], [86, 80], [88, 85], [79, 83], [77, 76]],
        "C": [[77, 73], [83, 79], [85, 92], [82, 90], [77, 69]],
        "D": [[73, 77], [83, 86], [95, 84], [87, 90], [75, 75]],
        "E": [[77, 74], [78, 85], [84, 83], [84, 75], [78, 73]],
        "F": [[75, 72], [84, 77], [88, 90], [82, 82], [70, 75]],
        "G": [[77, 77], [79, 78], [89, 90], [85, 78], [73, 74]],
        "H": [[74, 71], [86, 82], [93, 86], [86, 84], [76, 71]],
    }
    defects, audit = ["B","D","G"], ["E","G"]
    delay = dict(A=5,C=12,E=3,F=4,H=11)
    if guard:
        defects, audit = ["A","C","D","F","H"], ["A","C"]
        delay = dict(B=4,E=3,G=7)
    if rng:
        for row in readings.values():
            row[2][rng.randrange(2)] += rng.choice([-2,-1,1,2])
    bounds = [[76,85],[4,18],[84,96]]
    m = dict(seconds=[0,6,12,18,24], probes=readings, defects=defects, current=[80,10,90],
             audit=audit, limits=bounds, offsets=[0] if guard else [0,-2,2], delay=delay)
    request = ("Review the print line. Interpolate linearly between [left,right] readings at the listed seconds. "
               "Settings are [threshold,minimum seconds,peak cap]. Stop when total time both probes are "
               "simultaneously at or above threshold is below minimum or either ever exceeds cap. For each "
               "audit run give that duration (within 0.01 s) and stop flag under current settings at offset "
               "zero. Choose new integer settings within the inclusive limits. Apply each possible common "
               "offset by adding it to left and subtracting it from right throughout. Catch every inspected "
               "defect under every offset. Minimize worst total delay across offsets. Delay lists minutes "
               "lost per stopped good run. Every run outside defects passed inspection.")
    schedules = list(profiles(m))
    profile, peak = schedules[0]
    base = alarms(profile,peak,*m["current"])
    flags = {k:dict(seconds=float(profile[m["current"][0]][k]),stop=k in base) for k in audit}
    choices = product(*(range(lo,hi+1) for lo,hi in bounds))
    best = min(waste for choice in choices for missed,waste in [stop_cost(m,schedules,choice)] if not missed)
    return request,m,dict(audit=flags,optimum=best)


def check_line(m, key, value):
    audit = value["audit"]
    good = [abs(audit[k]["seconds"]-v["seconds"])<=0.01+1e-9 and audit[k]["stop"]==v["stop"]
            for k,v in key["audit"].items()]
    recipe = [value[name] for name in ("threshold","minimum","cap")]
    result = dict(ok=False,audit_passed=sum(good),optimum=key["optimum"],score=None,gap=None)
    if not all(lo<=x<=hi for x,(lo,hi) in zip(recipe,m["limits"])):
        return dict(result,outside=True)
    missed,waste = stop_cost(m,profiles(m),recipe)
    ok = all(good) and not missed
    return dict(result,ok=ok,delay=waste,false_releases=missed,
                score=waste if ok else None,gap=waste-key["optimum"] if ok else None)
