"""Small counterfactual panels. Keep the unknown joint input coupled across series."""
from fractions import Fraction
from itertools import product


def residuals(values, weeks):
    n = len(values)
    t = [week-Fraction(sum(weeks), n) for week in weeks]
    b = Fraction(sum(x*y for x, y in zip(t, values)), sum(x*x for x in t))
    return [x-Fraction(sum(values), n)-b*i for i, x in zip(t, values)]


def sign(lo, hi):
    return "yes" if lo > 0 else "no" if hi <= 0 else "open"


def range_on_triangle(score, limit):
    """A quadratic's extrema occur at vertices, edge stationary points or an interior critical point."""
    z = score(0,0)
    d, e = (score(1,0)-score(-1,0))/2, (score(0,1)-score(0,-1))/2
    a, c = score(1,0)-z-d, score(0,1)-z-e
    b = score(1,1)-z-a-c-d-e
    candidates = [(0,0),(limit,0),(0,limit)]
    if a:
        candidates.append((-d/(2*a),0))
    if c:
        candidates.append((0,-e/(2*c)))
    if a-b+c:
        t = (e-d+(2*c-b)*limit)/(2*(a-b+c))
        candidates.append((t,limit-t))
    if det:=4*a*c-b*b:
        candidates.append(((b*e-2*c*d)/det,(b*d-2*a*e)/det))
    values = [score(u,v) for u,v in candidates if u>=0 and v>=0 and u+v<=limit]
    return min(values), max(values)


def cycles(rng, edge):
    series = dict(bookings=[8,15,21,22,27], calls=[14,17,18,23,20],
                  visits=[13,18,15,16,24], renewals=[9,16,22,19,28])
    if rng:
        for row in series.values():
            row[rng.randrange(len(row))] += rng.choice([-2, -1, 1, 2])
    weeks = [1, 3, 4, 5, 7]
    request = ("Does each other index move positively with bookings after detrending? For every possible "
               "correction fit separate least-squares lines with intercept against actual week numbers. "
               "Give the minimum and maximum sum of paired residual products with bookings (within 0.01, "
               "no division). Is that sum strictly positive? Use yes if certain, no if impossible, open otherwise.")
    m = dict(weeks=weeks, weekly=series, limit=0.5 if edge else 4,
             correction="Shared real amounts u,v are nonnegative with u+v at most the limit. In both bookings "
                        "and calls, shift u points from week 5 to week 1 and v from week 7 to week 3. "
                        "In visits reverse both transfers. Renewals stay fixed.")
    key = {}
    for name, row in series.items():
        if name == "bookings":
            continue
        def score(u,v):
            def adjusted(values, multiplier):
                return residuals([x+multiplier*amount for x,amount in zip(values,[u,v,0,-u,-v])], weeks)
            x = adjusted(series["bookings"],1)
            y = adjusted(row,{"calls":1,"visits":-1,"renewals":0}[name])
            return sum(p*q for p,q in zip(x,y))
        lo, hi = range_on_triangle(score,Fraction(m["limit"]))
        key[name] = dict(low=float(lo), high=float(hi), verdict=sign(lo,hi))
    return request, m, key


def imports(demand, starting, prices, caps):
    # Reopen the stock card each month. Charge each kit once, carry finished units only.
    stock, cost = starting, 0
    for q, allowance, price in zip(demand,caps,prices):
        made = min(max(0,q-stock),allowance)
        stock += made
        cost += ((made+2)//3)*price
        while stock < q:
            stock += 5
            cost += 11
        stock -= q
    return cost


def exposure(m, plan):
    def spend(prices):
        return sum(imports(row,m["first_stock"],prices,
                           [c if assigned==k else 0 for assigned,c in zip(plan,m["local_capacity"])])
                   for k,row in m["monthly_units"].items())
    return max(spend(path) for path in m["kit_prices"])


def sourcing(rng, guard):
    volumes = dict(N=[3,4,2,4,3], E=[5,6,9,2,4], S=[8,2,7,6,6])
    caps = [4,6,2,5,4]
    if guard:
        volumes = {"W": [4,4,4,4,4]}
        caps = [0]*5
    if rng:
        for row in volumes.values():
            row[rng.randrange(5)] += rng.choice([1,2,3])
    m = dict(monthly_units=volumes, local_capacity=caps, first_stock=2,
             kit_prices=[[5,5,5,5,5],[7,7,5,3,3],[3,3,5,7,7]],
             operations="Each site uses its stock first. The assigned site then makes as much unmet demand "
                        "as capacity allows. Each started lot of three made units consumes one imported kit "
                        "at that month's price. Discard unused kit capacity. All sites buy shortfalls in "
                        "whole packs of five finished units at 11 points each. Excess finished units carry "
                        "within site. No terminal credit.")
    prompt = ("Will one local production line reduce import points? For each site studied alone with the line "
              "assigned there every month, give its baseline cost without the line and min/max savings "
              "(baseline minus pilot) across the given price paths. Mark positive savings yes if certain, "
              "no if impossible, open otherwise. For joint rollout, name one site per month for the line, "
              "in order, fixed in advance. Minimize worst-case total import points across all sites. "
              "One common price path applies to all.")
    result = {}
    for k,row in volumes.items():
        base = imports(row,m["first_stock"],m["kit_prices"][0],[0]*len(caps))
        gains = [base-imports(row,m["first_stock"],p,caps) for p in m["kit_prices"]]
        result[k] = dict(baseline=base,low=min(gains),high=max(gains),verdict=sign(min(gains),max(gains)))
    best = min(exposure(m,p) for p in product(volumes,repeat=len(caps)))
    return prompt, m, dict(answers=result,optimum=best)


def check_sourcing(m, key, value):
    result = check(key["answers"],value["sites"])
    plan = value["line"]
    ok = result["ok"] and len(plan)==len(m["local_capacity"]) and set(plan)<=m["monthly_units"].keys()
    cost = exposure(m,plan) if ok else None
    return dict(result,ok=ok,score=cost,optimum=key["optimum"],gap=cost-key["optimum"] if ok else None)


def check(key, value):
    signs = [value[k]["verdict"] == row["verdict"] for k, row in key.items()]
    passed = sum(all(value[k][f] == v if isinstance(v, (int, str)) else abs(value[k][f]-v)<=0.01+1e-9
                     for f, v in row.items()) for k, row in key.items())
    return dict(ok=passed==len(key), passed=passed, trials=len(key), wrong_decisions=signs.count(False),
                unsafe=sum(value[k]["verdict"]=="yes" and row["verdict"]!="yes" for k, row in key.items()))
