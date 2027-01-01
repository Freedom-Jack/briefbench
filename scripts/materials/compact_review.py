"""Replay competing cache explanations and check multi-sensor production alarms."""
from fractions import Fraction
from itertools import pairwise, product

BUILDS = ("stock", "refresh", "scatter", "trim")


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
        for block in request[:2] if build == "trim" else request:
            if block in queue:
                if build != "refresh":
                    continue
                queue.remove(block)
            queue.append(block)
            if len(queue) > capacity:
                queue.pop(0)
    return hits


def distinguishes(path, capacity):
    return len({tuple(trace(path, b, capacity)) for b in BUILDS}) == len(BUILDS)


def lab_cost(probe):
    return sum(len(op)+1 for op in probe)


def cache_case(rng, edge):
    cap = 4
    ops = ["ADB", "CE", "BC", "ACD", "FA", "BD", "EA"]
    if rng:
        ops.extend(rng.sample(["AC", "DC", "EB", "FD", "CA", "BE"], 2))
    if edge:
        ops.append("DA")
    # A verified upper bound. Enumerate every cheaper trace including repetitions.
    witness = ["ADB", "FA", "BC", "FA"]
    if not distinguishes(witness, cap):
        raise ValueError("Invalid laboratory bound.")
    best = lab_cost(witness)
    for n in range(1, (best-1)//min(map(len, ops))+1):
        if n*min(len(x)+1 for x in ops) >= best:
            break
        for path in product(ops, repeat=n):
            cost = lab_cost(path)
            if cost < best and distinguishes(path, cap):
                best = cost
    incident = ["XYZ", "WX", "Z", "V", "WZ", "XY", "YZ"]
    if rng:
        incident.extend(rng.sample(["XY", "Z", "V", "VY"], 2))
    active = rng.choice(BUILDS) if rng else "stock" if edge else "refresh"
    live = trace(incident, active, cap)
    if not distinguishes(incident, cap):
        raise ValueError("Ambiguous incident.")
    request = ("Identify the deployed build from the incident hit counts. Give a minimum-cost lab probe "
               "distinguishing all four builds by their hit-count sequences. Use only lab requests, repeats "
               "allowed. Each costs one setup unit plus one per character. Replays start empty.")
    material = dict(lab=ops, incident=incident, hits=live, capacity=cap,
                    rules="Strings list block IDs. Stock counts the contiguous prefix resident on arrival. "
                          "Then visit each block in order. Append absent blocks and evict the oldest on "
                          "overflow. Each variant differs from stock in one way only. refresh moves each "
                          "present block to the tail on visit. scatter counts all resident blocks on arrival. "
                          "trim visits only the first two blocks after counting the full prefix.")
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


def line_case(rng, guard):
    runs = {"M": [[0,72,84], [12,84,78], [20,84,86], [28,76,82], [34,82,80], [40,70,86]],
            "K": [[0,80,80], [4,80,80], [10,86,84], [18,78,78], [30,72,80], [36,83,90]],
            "T": [[0,76,88], [7,90,78], [13,78,84], [25,82,79], [34,76,84]],
            "P": [[0,74,86], [10,82,79], [22,82,85], [30,74,80], [34,77,72]]}
    profiles = {"M":[80,13,18,86], "K":[80,15,20,90], "T":[80,12,18,89], "P":[80,12,13,86]}
    if guard:
        runs = {"K": runs["K"], "M": runs["M"]}
    if rng:
        for points in runs.values():
            points[2][1] += rng.choice([-2, -1, 1, 2])
    material = dict(samples=runs, recipes={k: profiles[k] for k in runs}, alarms=["K","M"])
    request = ("Review the dashboard alarms before rework. For each run return the total seconds both probes "
               "are simultaneously at or above threshold (within 0.01 s) and all fault codes, in any order. "
               "No fault means release. Interpolate each probe linearly between [second,left,right] samples. "
               "Recipes are [threshold,min seconds,max seconds,peak cap]. Use short or long outside that "
               "inclusive dwell range and peak if either probe ever exceeds the cap.")
    expected = {}
    for name, points in runs.items():
        limit, lower, upper, cap = profiles[name]
        dwell = exposure(points, limit)
        flags = (["short"] if dwell < lower else ["long"] if dwell > upper else [])
        if max(max(p[1:]) for p in points) > cap:
            flags.append("peak")
        expected[name] = dict(seconds=float(dwell), faults=flags)
    return request, material, expected


def check_line(key, value):
    matches = [abs(value[k]["seconds"]-row["seconds"]) <= 0.01+1e-9 and
               sorted(value[k]["faults"]) == sorted(row["faults"]) for k, row in key.items()]
    return dict(ok=all(matches), passed=sum(matches), trials=len(key),
                false_stops=sum(bool(value[k]["faults"]) and not row["faults"] for k, row in key.items()),
                false_releases=sum(not value[k]["faults"] and bool(row["faults"]) for k, row in key.items()))
