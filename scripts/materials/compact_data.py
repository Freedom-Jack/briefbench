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


def polynomial(weekly, weeks, name):
    # OLS residuals are linear in the data. Compute the response to a unit
    # transfer once, then enumerate the integer grid using exact coefficients.
    x, y = [residuals(weekly[k],weeks) for k in ("bookings",name)]
    a = residuals([1,0,0,-1,0],weeks)
    b = residuals([0,1,0,0,-1],weeks)
    direction = {"calls":1,"visits":-1,"renewals":0}[name]
    def dot(p,q):
        return sum(i*j for i,j in zip(p,q))
    terms = [direction*dot(a,a), 2*direction*dot(a,b), direction*dot(b,b),
             100*(dot(y,a)+direction*dot(x,a)), 100*(dot(y,b)+direction*dot(x,b)), 10000*dot(x,y)]
    # The fixed centered weeks sum to zero and have sum of squares 20.
    return [int(20*t) for t in terms]


def product_sum(terms,u,v):
    a,b,c,d,e,f = terms
    return ((a*u+b*v+d)*u+(c*v+e)*v+f)


def cycles(rng, edge):
    series = dict(bookings=[8,15,21,22,27], calls=[10,14,20,25,30],
                  visits=[11,18,17,16,24], renewals=[9,16,22,19,28])
    if rng:
        for row in series.values():
            row[rng.randrange(len(row))] += rng.choice([-2,-1,1,2])
    weeks = [1,3,4,5,7]
    request = ("The team expects each other index to move positively with bookings after detrending. "
               "Does it? For each correction fit "
               "separate least-squares lines with intercept against actual week numbers. Give the minimum "
               "and maximum sum of paired residual products with bookings (within 0.01, no division). Is it "
               "strictly positive? Mark yes if certain, no if impossible, open otherwise. For each open case "
               "give a correction reversing its uncorrected yes/no answer. Corrections may differ by case. "
               "Each requires the first 3u rows of one log and first 5v of another. Minimize total distinct "
               "rows audited across cases (3 times the largest u plus 5 times the largest v). "
               "Give u=v=0 for settled cases.")
    m = dict(weeks=weeks,weekly=series,limit=50 if edge else 400,
             correction="Shared nonnegative integers u,v sum to at most the limit. In both bookings and calls "
                        "shift u/100 points from week 5 to week 1 and v/100 from week 7 to week 3. In visits "
                        "reverse both transfers. Renewals stay fixed.")
    answers, terms = {}, {}
    needed = [0]*(m["limit"]+1)
    for name in sorted(series.keys()-{"bookings"}):
        eq = terms[name] = polynomial(series,weeks,name)
        original = lo = hi = eq[-1]
        # At each u budget retain the shortest sufficient prefix of the other log.
        least, prefix = m["limit"]+1, []
        for u in range(m["limit"]+1):
            for v in range(m["limit"]+1-u):
                amount = product_sum(eq,u,v)
                lo,hi = min(lo,amount),max(hi,amount)
                if v<least and (amount>0)!=(original>0):
                    least = v
            prefix.append(least)
        answers[name] = dict(low=lo/200000,high=hi/200000,verdict=sign(lo,hi))
        if sign(lo,hi)=="open":
            needed = list(map(max, needed, prefix))
    best = min(3*u+5*v for u,v in enumerate(needed) if v<=m["limit"])
    return request,m,dict(answers=answers,terms=terms,optimum=best)


def check_cycles(m,key,value):
    result = check(key["answers"],value)
    bad = x = y = 0
    for name,row in key["answers"].items():
        u,v = value[name]["u"],value[name]["v"]
        eq = key["terms"][name]
        valid = min(u,v)>=0 and u+v<=m["limit"]
        if row["verdict"]=="open":
            valid = valid and ((product_sum(eq,u,v)>0)!=(eq[-1]>0))
        else:
            valid = u==v==0
        bad += not valid
        x, y = max(x,u), max(y,v)
    work = 3*x+5*y
    ok = result["ok"] and not bad
    return dict(result,ok=ok,invalid_stress=bad,score=work if ok else None,
                optimum=key["optimum"],gap=work-key["optimum"] if ok else None)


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
        caps = [0]*len(caps)
    if rng:
        for row in volumes.values():
            row[rng.randrange(5)] += rng.choice([1,2,3])
    m = dict(monthly_units=volumes, local_capacity=caps, first_stock=2,
             kit_prices=[[5,5,5,5,5],[7,7,5,3,3],[3,3,5,7,7]],
             operations="Each site starts with first_stock units and uses its stock first. "
                        "The assigned site then makes as much unmet demand "
                        "as capacity allows. Each started lot of three made units consumes one imported kit "
                        "at that month's price. Discard unused kit capacity. All sites buy shortfalls in "
                        "whole packs of five finished units at 11 points each. Excess finished units carry "
                        "within site. No terminal credit.")
    prompt = ("The team expects a local production line to reduce import points at every site. Will it? "
              "For each site studied alone with the line "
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
