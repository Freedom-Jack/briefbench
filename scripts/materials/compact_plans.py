"""Small, finite planning problems. Feasibility and objective value are separate."""
from functools import lru_cache
from itertools import combinations

from briefbench.errors import require


def crates(rng, edge):
    # Each shelf has one flat separator on top. Preserve lateral constraints and
    # height choices while avoiding a geometric kernel or floating point contact.
    sizes = [(1, 4, 2), (2, 4, 5), (2, 3, 9), (3, 3, 9), (4, 2, 8),
             (3, 2, 4), (2, 2, 5), (2, 3, 7), (4, 2, 2), (3, 1, 4), (3, 3, 3)]
    if edge:
        sizes[4] = (5, 2, 8)
    if rng:
        sizes = [(x, y, rng.randrange(2, 8)) for x, y, _ in sizes]
        rng.shuffle(sizes)
    return dict(base=[6, 5], cartons={chr(65+i): [x, y, h, i not in (1, 2, 5, 8, 9)]
                                     for i, (x, y, h) in enumerate(sizes)})


def bikes(rng, guard):
    stops = [(10, 12, 1), (9, 14, 3), (14, 5, -2), (13, 13, -4), (8, 4, 4), (9, 11, -2),
             (13, 1, 1), (2, 13, -4), (14, 9, 2), (8, 7, 2), (3, 4, -3), (2, 3, 2)]
    if guard:
        stops = [(2, 6, 2), (5, 2, -3), (9, 0, 3), (4, 9, -2)]
    if rng:
        points = rng.sample([(x, y) for x in range(1, 16) for y in range(1, 16)], len(stops))
        stops = [(x, y, z) for (x, y), (_, _, z) in zip(points, stops)]
        rng.shuffle(stops)
    return dict(depot=[0, 0], capacity=4 if guard else 5, stations={chr(65+i): list(row) for i, row in enumerate(stops)})


def packing_cost(m, answer):
    """Use direct rectangle intersections, independent of the bound's cell bitmaps."""
    w, d = m["base"]
    sizes = m["cartons"]
    levels, used = {}, set()
    for p in answer["layout"]:
        name, level, x, y = (p[k] for k in ("carton", "shelf", "x", "y"))
        if name in used or name not in sizes or min(level, x, y) < 0:
            return None
        used.add(name)
        a, b, h, rotatable = sizes[name]
        if p["turn"]:
            if not rotatable:
                return None
            a, b = b, a
        if x+a > w or y+b > d:
            return None
        shelf = levels.setdefault(level, [])
        if any(x < r and l < x+a and y < top and bottom < y+b for l, bottom, r, top, _ in shelf):
            return None
        shelf.append((x, y, x+a, y+b, h))
    if used == sizes.keys():
        return sum(max(row[4] for row in shelf) for shelf in levels.values())
    return None


def packing_bound(m):
    """Exhaust all packable subsets, then optimize a partition with no shelf ordering."""
    w, d = m["base"]
    boxes = sorted(m["cartons"].values(), key=lambda v: -v[0]*v[1])
    options = []
    for x, y, _, rotate in boxes:
        options.append([sum(1 << (i+w*j) for j in range(t, t+b) for i in range(s, s+a))
                        for a, b in (sorted({(x, y), (y, x)}) if rotate else [(x, y)])
                        for t in range(d-b+1) for s in range(w-a+1)])

    @lru_cache(None)
    def fits(ids, mask):
        return not ids or any(fits(ids[1:], mask | p) for p in options[ids[0]] if not p & mask)

    @lru_cache(None)
    def pack(ids):
        if not ids:
            return 0
        best = sum(boxes[i][2] for i in ids)
        for n in range(1, len(ids)+1):
            for rest in combinations(ids[1:], n-1):
                shelf = (ids[0], *rest)
                if sum(boxes[i][0]*boxes[i][1] for i in shelf) <= w*d and fits(shelf, 0):
                    best = min(best, max(boxes[i][2] for i in shelf) +
                               pack(tuple(i for i in ids if i not in shelf)))
        return best
    result = pack(tuple(range(len(boxes))))
    fits.cache_clear()
    return result


def distance(p, q):
    return abs(p[0]-q[0]) + abs(p[1]-q[1])


def route_cost(m, answer):
    route, stops = answer["route"], m["stations"]
    if len(route) != len(stops) or set(route) != stops.keys():
        return None
    load = cost = 0
    here = m["depot"]
    for key in route:
        stop = stops[key]
        load += stop[2]
        if not 0 <= load <= m["capacity"]:
            return None
        cost += distance(here, stop)
        here = stop
    return cost + distance(here, m["depot"]) if load == 0 else None


def route_bound(m):
    stops = m["stations"]

    @lru_cache(None)
    def finish(last, remaining):
        here = stops[last] if last else m["depot"]
        load = -sum(stops[k][2] for k in remaining)
        if not remaining:
            return distance(here, m["depot"])
        return min((distance(here, stops[k]) + finish(k, remaining-{k}) for k in remaining
                    if 0 <= load+stops[k][2] <= m["capacity"]), default=float("inf"))
    best = finish("", frozenset(stops))
    require(best < float("inf"), "No feasible redistribution.")
    return best
