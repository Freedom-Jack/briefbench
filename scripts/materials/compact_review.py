"""Local replay of competing explanations and independent production alarm checks."""
from fractions import Fraction
from itertools import product


def trace(requests, build, capacity):
    """Each block ID identifies a cache object. Test against the arrival snapshot."""
    queue, hits = [], []
    for request in requests:
        count = 0
        for block in request:
            if block in queue:
                count += 1
            elif build != "scatter":
                break
        hits.append(count)
        for block in request:
            if block in queue:
                if build != "refresh":
                    continue
                queue.remove(block)
            queue.append(block)
            if len(queue) > capacity:
                queue.pop(0)
    return hits


def cache_case(rng, edge):
    cap = 3
    ops = ["AB", "A", "CD", "B", "EA", "AE", "C", "DE"]
    if rng:
        ops.extend(rng.sample(["AC", "D", "EB", "BD", "CA", "BE"], 3))
    if edge:
        ops = ["AB", "A", "CD", "EA", "B", "DE"]
    builds = ("stock", "refresh", "scatter")
    # Enumerate complete laboratory traces in increasing request count.
    for n in range(1, 7):
        if any(len({tuple(trace(p, b, cap)) for b in builds}) == len(builds)
               for p in product(ops, repeat=n)):
            break
    else:
        raise ValueError("No distinguishing probe")
    incident = ["XY","ZX","W","X","VZ","Y"] if not edge else ["XY","XY","Z","WY","XZ","Y"]
    if rng:
        incident.extend(rng.sample(["XY", "Z", "V", "VY"], 2))
    active = rng.choice(builds) if rng else "stock" if edge else "refresh"
    live = trace(incident, active, cap)
    if sum(trace(incident, b, cap)==live for b in builds) != 1:
        raise ValueError("Ambiguous incident")
    request = ("Our cache graphs moved after a rollout. Identify the only build consistent with the measured "
               "hit counts. Supply a shortest separate test sequence of available requests that would tell all "
               "three builds apart by the vector of hits. Only entries in requests are available for this "
               "lab test. Repetition allowed. Each replay starts empty.")
    material = dict(requests=ops, incident=incident, hits=live, capacity=cap,
                    guide="A request string lists block IDs in order. Stock counts only the contiguous prefix "
                          "resident on arrival. Then visit each block left to right, inserting absent blocks at "
                          "the tail and evicting the oldest on overflow. Present blocks keep their place. "
                          "refresh differs only by moving a present block to the tail at each visit. "
                          "scatter differs from stock only by counting all resident blocks on arrival.")
    return request, material, dict(build=active, optimum=n)


def check_cache(m, key, value):
    path = value["probe"]
    valid = set(path) <= set(m["requests"]) and len({
        tuple(trace(path, b, m["capacity"])) for b in ("stock", "refresh", "scatter")}) == 3
    cause = value["build"].casefold().strip()
    ok = cause == key["build"] and valid
    return dict(ok=ok, correct_build=cause==key["build"], false_alarm=cause!="stock" and key["build"]=="stock",
                missed=cause=="stock" and key["build"]!="stock", discriminating=valid,
                score=len(path) if ok else None, optimum=key["optimum"], gap=len(path)-key["optimum"] if ok else None)


def exposure(points, limit):
    seconds = Fraction()
    for (x, p), (y, q) in zip(points, points[1:]):
        if min(p, q) >= limit:
            seconds += y-x
        elif max(p, q) > limit:
            seconds += Fraction((y-x)*(max(p, q)-limit), abs(p-q))
    return seconds


def line_case(rng, guard):
    runs = {"M": [[0, 72], [12, 84], [20, 84], [28, 76], [34, 82], [40, 70]],
            "K": [[0, 80], [4, 80], [10, 86], [18, 78], [30, 72], [36, 83]],
            "T": [[0, 76], [7, 90], [13, 78], [25, 82], [34, 76]],
            "P": [[0, 74], [10, 82], [22, 82], [30, 74], [34, 77]]}
    profiles = {"M": [80, 19, 24, 86], "K": [80, 15, 20, 86],
                "T": [80, 16, 25, 89], "P": [80, 16, 18, 85]}
    if guard:
        runs = {"K": runs["K"], "P": runs["P"]}
    if rng:
        for name, points in runs.items():
            points[2][1] += rng.choice([-2, -1, 1, 2])
    material = dict(samples=runs, recipes={k: profiles[k] for k in runs}, alarms=["K", "P"] if guard else ["K", "M"])
    request = ("Review the line alarms before rework. For each run give the total seconds at or above the "
               "threshold (within 0.01 s) and every applicable fault code, in any order. No fault means release. "
               "Samples are [seconds,reading] with straight lines between adjacent points. Use the entire trace, "
               "including separate excursions. Recipes give [threshold, minimum seconds, maximum seconds, peak cap]. "
               "Use short or long for dwell outside the inclusive range and peak only above the cap. "
               "Alarms are unverified flags from the old dashboard.")
    expected = {}
    for name, points in runs.items():
        limit, lower, upper, cap = profiles[name]
        dwell = exposure(points, limit)
        flags = (["short"] if dwell < lower else ["long"] if dwell > upper else [])
        if max(v for _, v in points) > cap:
            flags.append("peak")
        expected[name] = dict(seconds=float(dwell), faults=flags)
    return request, material, expected


def check_line(key, value):
    matches = [abs(value[k]["seconds"]-row["seconds"]) <= 0.01+1e-9 and
               sorted(value[k]["faults"]) == sorted(row["faults"]) for k, row in key.items()]
    return dict(ok=all(matches), passed=sum(matches), trials=len(key),
                false_stops=sum(bool(value[k]["faults"]) and not row["faults"] for k, row in key.items()),
                false_releases=sum(not value[k]["faults"] and bool(row["faults"]) for k, row in key.items()))
