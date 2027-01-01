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
    stops = [(7,2,1), (6,15,3), (15,17,-2), (17,6,-4), (16,18,4), (16,10,-2),
             (6,18,1), (3,13,-4), (10,13,2), (9,8,2), (19,13,-3), (5,12,2)]
    if guard:
        stops = [(2,6,2), (17,4,-3), (18,17,3), (5,12,-2)]
    if rng:
        points = rng.sample([(x,y) for x in range(1,20) for y in range(1,20)],len(stops))
        stops = [(x,y,z) for (x,y),(_,_,z) in zip(points,stops)]
        rng.shuffle(stops)
    fees = {} if guard else dict(D=6,E=4,F=5,G=3,H=2,I=6,J=5,K=4,L=3)
    return dict(depots=[[0,0,4],[20,20,6]],bridges=[3,16],deferral=fees,
                stations={chr(65+i):list(row) for i,row in enumerate(stops)})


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


def distance(m,p,q):
    if (p[0]<10)==(q[0]<10):
        return abs(p[0]-q[0])+abs(p[1]-q[1])
    return abs(p[0]-q[0])+min(abs(p[1]-y)+abs(y-q[1]) for y in m["bridges"])


def route_cost(m, answer):
    routes, stops = answer["routes"], m["stations"]
    path = [k for route in routes for k in route]
    fees = m["deferral"]
    skipped = stops.keys()-set(path)
    if (len(routes)!=2 or not all(routes) or len(set(path))!=len(path)
            or not set(path)<=stops.keys() or not skipped<=fees.keys()):
        return None
    costs = []
    for route,depot in zip(routes,m["depots"]):
        load = cost = 0
        here = depot
        for key in route:
            stop = stops[key]
            load += stop[2]
            if not 0 <= load <= depot[2]:
                return None
            cost += distance(m,here,stop)+abs(stop[2])
            here = stop
        if load:
            return None
        costs.append(cost+distance(m,here,depot))
    return max(costs)+sum(fees[k] for k in skipped)


def route_bound(m):
    stops = m["stations"]

    @lru_cache(None)
    def finish(van,last,remaining):
        depot = m["depots"][van]
        here = stops[last] if last else depot
        load = -sum(stops[k][2] for k in remaining)
        if not remaining:
            return distance(m,here,depot)
        return min((distance(m,here,stops[k])+abs(stops[k][2])+finish(van,k,remaining-{k})
                    for k in remaining if 0<=load+stops[k][2]<=depot[2]),default=float("inf"))

    # Only balanced subsets can be deferred or assigned to an empty van.
    def balanced(keys):
        for n in range(len(keys)+1):
            for subset in combinations(keys,n):
                if not sum(stops[k][2] for k in subset):
                    yield frozenset(subset)
    fees = m["deferral"]
    ways = [s for s in balanced(stops) if s]
    best = float("inf")
    for unused in balanced(fees):
        extra = sum(fees[k] for k in unused)
        todo = frozenset(stops)-unused
        for left in ways:
            if left < todo:
                best = min(best,extra+max(finish(0,"",left),finish(1,"",todo-left)))
    require(best<float("inf"),"No feasible redistribution.")
    finish.cache_clear()
    return best
