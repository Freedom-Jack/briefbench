"""Small counterfactual panels. Keep the unknown joint input coupled across series."""
from fractions import Fraction


def residuals(values):
    n = len(values)
    t = [2*i-(n-1) for i in range(n)]
    b = Fraction(sum(x*y for x, y in zip(t, values)), sum(x*x for x in t))
    return [x-Fraction(sum(values), n)-b*i for i, x in zip(t, values)]


def sign(lo, hi):
    return "yes" if lo > 0 else "no" if hi <= 0 else "open"


def cycles(rng, edge):
    series = {
        "bookings": [10, 16, 16, 19, 25],
        "calls": [9, 15, 15, 17, 23],
        "visits": [14, 14, 21, 25, 26],
        "renewals": [7, 8, 12, 13, 19],
    }
    options = [-2, 0, 2] if not edge else [-1, 1]
    if rng:
        for name, row in series.items():
            row[rng.randrange(len(row))] += rng.choice([-2, 2])
    request = ("Our desk says each series moves positively with bookings even after removing linear trends. "
               "For each non-bookings series give the smallest and largest possible sum of paired residual "
               "products (within 0.01), and whether this sum is strictly positive (yes if guaranteed, no if "
               "impossible, open otherwise). Use separate least-squares lines with intercept on the five "
               "equally spaced weeks, after corrections. Do not divide the sum by the sample size.")
    material = dict(weekly=series, adjustments=options,
                    correction="Use ONE adjustment for the entire file. Add it to week 2 of bookings "
                               "and week 4 of visits, subtract it from week 3 of calls. Other cells stand.")
    key = {}
    for name in sorted(series.keys()-{"bookings"}):
        totals = []
        for amount in options:
            data = {s: row.copy() for s, row in series.items()}
            data["bookings"][1] += amount
            data["visits"][3] += amount
            data["calls"][2] -= amount
            totals.append(sum(x*y for x,y in zip(residuals(data["bookings"]), residuals(data[name]))))
        key[name] = dict(low=float(min(totals)), high=float(max(totals)), verdict=sign(min(totals), max(totals)))
    return request, material, key


def imports(demand, starting, yields, cap, local):
    # Recurrence on stock. Domestic supply arrives first. A partially used pallet
    # is carried, never charged a second time. The allowance renews each month.
    stock, cost = starting, 0
    for q, allowance in zip(demand, cap):
        need = max(0, q-stock)
        made = min(need, allowance) if local else 0
        stock += made
        cost += ((made+2)//3)*yields if made else 0
        while stock < q:
            stock += 5
            cost += 11
        stock -= q
    return cost


def sourcing(rng, guard):
    volumes = dict(N=[7, 9, 3, 8], E=[8, 4, 3, 2], S=[2, 6, 8, 7])
    caps = [4, 6, 2, 5]
    if guard:
        volumes = {"W": [4, 4, 4, 4]}
        caps = [0, 0, 0, 0]
    if rng:
        for q in volumes.values():
            q[rng.randrange(4)] += rng.choice([1, 2, 3])
    data = dict(monthly_units=volumes, local_capacity=caps, first_stock=2, input_costs=[3, 5, 7],
                operations="Each site starts with first_stock finished units. Use stock first. With the pilot, "
                           "then make as much outstanding demand locally as capacity permits. Each started lot "
                           "of three made units consumes one imported kit at the selected cost, no unused kit "
                           "capacity carries. On either plan buy any remaining shortfall in whole packs of five "
                           "finished units at 11 import points per pack. Excess finished units carry to the next "
                           "month at this site only. No terminal credit.")
    prompt = ("Will the local pilot cut total import points at each site? Compare against no local production. "
              "The kit cost could be any listed value, constant across all months. Return the baseline cost, "
              "the lowest and highest savings (baseline minus pilot), and yes for certain positive savings, "
              "no if impossible or open if it depends.")
    result = {}
    for key, demand in volumes.items():
        base = imports(demand, data["first_stock"], 0, caps, False)
        savings = [base-imports(demand, data["first_stock"], price, caps, True) for price in data["input_costs"]]
        result[key] = dict(baseline=base, low=min(savings), high=max(savings), verdict=sign(min(savings), max(savings)))
    return prompt, data, result


def check(key, value):
    signs = [value[k]["verdict"] == row["verdict"] for k, row in key.items()]
    passed = sum(all(value[k][f] == v if isinstance(v, (int, str)) else abs(value[k][f]-v)<=0.01+1e-9
                     for f, v in row.items()) for k, row in key.items())
    return dict(ok=passed==len(key), passed=passed, trials=len(key), wrong_decisions=signs.count(False),
                unsafe=sum(value[k]["verdict"]=="yes" and row["verdict"]!="yes" for k, row in key.items()))
