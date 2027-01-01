"""Small counterfactual panels. Keep the unknown joint input coupled across series."""
from fractions import Fraction


def residuals(values, weeks):
    n = len(values)
    t = [week-Fraction(sum(weeks), n) for week in weeks]
    b = Fraction(sum(x*y for x, y in zip(t, values)), sum(x*x for x in t))
    return [x-Fraction(sum(values), n)-b*i for i, x in zip(t, values)]


def sign(lo, hi):
    return "yes" if lo > 0 else "no" if hi <= 0 else "open"


def cycles(rng, edge):
    series = {
        "bookings": [10, 16, 16, 19, 25],
        "calls": [9, 15, 13, 17, 23],
        "visits": [12, 14, 21, 25, 26],
        "renewals": [7, 9, 12, 13, 19],
    }
    options = [-2, 0, 2] if not edge else [0, 2]
    if rng:
        for name, row in series.items():
            row[rng.randrange(len(row))] += rng.choice([-2, 2])
    weeks = [1, 3, 4, 5, 7]
    request = ("Does each other series move positively with bookings after detrending? For each correction "
               "fit separate least-squares lines with intercept against actual week numbers. For each series "
               "give the range of sums of paired residual products with bookings (within 0.01, no division). "
               "Is that sum strictly positive? Use yes if certain, no if impossible, open otherwise.")
    material = dict(weeks=weeks, weekly=series, adjustments=options,
                    correction="One adjustment for all series. Add it to bookings in week 3 and visits "
                               "in week 5. Subtract it from calls in week 4. All other cells stand.")
    key = {}
    for name in sorted(series.keys()-{"bookings"}):
        totals = []
        for amount in options:
            data = {s: row.copy() for s, row in series.items()}
            data["bookings"][1] += amount
            data["visits"][3] += amount
            data["calls"][2] -= amount
            totals.append(sum(x*y for x,y in zip(residuals(data["bookings"], weeks), residuals(data[name], weeks))))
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
                operations="Use site stock first each month. The pilot then makes as much unmet demand locally "
                           "as capacity allows. Each started lot of three made units uses one kit. Discard unused "
                           "kit capacity. Both plans buy any shortfall in whole packs of five finished units at "
                           "11 points per pack. Excess finished units carry within site. No terminal credit.")
    prompt = ("Will local production reduce total import points at each site? For the listed constant kit costs, "
              "give the baseline without local production, minimum and maximum savings (baseline minus pilot), "
              "and yes if savings must be positive, no if impossible, open otherwise.")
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
