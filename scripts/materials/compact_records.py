"""Cross-file decisions with explicit, checkable support and a real cost to deferral."""
from itertools import combinations, product


def references(rng, edge):
    entries = {"a": ["lu", "Tides", 24], "b": ["yu", "Tides", 25],
               "c": ["ray", "Docks", 24], "d": ["kim", "Reed", 23],
               "e": ["lu", "Tides", 25], "f": ["ray", "Basin", 26]}
    register = dict(lu=[1, 2], yu=[3, 4], ray=[5, 6, 7], kim=[8])
    pages = dict(P=[[1, "Tides", 24], [3, "Tides", 24], [5, "Basin", 26]],
                 Q=[[2, "Tides", 25], [5, "Basin", 26], [8, "Reed", 23]],
                 R=[[4, "?", 0], [6, "Docks", 25], [7, "Docks", 24]],
                 S=[[1, "Tides", 24], [4, "?", 0], [8, "Reed", 23]],
                 T=[[2, "Tides", 25], [3, "Tides", 24], [6, "Docks", 25]],
                 U=[[5, "Basin", 26], [7, "Docks", 24], [8, "Reed", 23]])
    withdrawn = [2, 7] if not edge else [7]
    if rng:
        # Keep both draws distinct from the public cases. Only the active
        # status of the exact match for citation e changes across the pair.
        first = rng.choice([1, 5, 8])
        withdrawn = [first,rng.choice([k for k in (1,3,5,7,8) if k!=first])]
        if rng.choice([True,False]) != edge:
            withdrawn.append(2)
        rng.shuffle(register["ray"])
        entries["c"][2] = rng.choice([24, 25])
    material = dict(citations=entries, registry=register, publisher_pages=pages, withdrawals=withdrawn)
    request = ("Verify [author code,title,year]. Valid needs one unwithdrawn registry ID with exact title and "
               "year. Otherwise mark open if an unwithdrawn candidate has sealed metadata (?), invalid if none. "
               "Return a minimum set of publisher pages proving all decisions. Show a match for valid and "
               "cover every unwithdrawn candidate otherwise. Registry and withdrawals are free. Page rows "
               "are [ID,title,year].")
    answers = citation_proof(material, pages)
    for count in range(len(pages)+1):
        if any(citation_proof(material, subset) == answers for subset in combinations(pages, count)):
            break
    return request, material, dict(answers=answers, optimum=count)


def citation_proof(m, chosen):
    docs = {n: [title, year] for p in chosen for n, title, year in m["publisher_pages"][p]}
    verdicts = {}
    for name, (who, title, year) in m["citations"].items():
        candidates = set(m["registry"][who])-set(m["withdrawals"])
        if any(docs.get(i)==[title, year] for i in candidates):
            verdicts[name] = "valid"
        elif candidates <= docs.keys():
            verdicts[name] = "open" if any(docs[i][0]=="?" for i in candidates) else "invalid"
    return verdicts


def check_citations(m, key, value):
    selected, decisions = value["pages"], value["decisions"]
    answers = key["answers"]
    verified = (len(selected)==len(set(selected)) and set(selected)<=m["publisher_pages"].keys()
                and citation_proof(m, selected)==answers)
    ok = decisions==answers and verified
    return dict(ok=ok, backed=verified, score=len(selected) if ok else None, optimum=key["optimum"],
                gap=len(selected)-key["optimum"] if ok else None, **errors(answers, decisions, "valid"))


def reconcile(m):
    spent = dict.fromkeys(m["orders"], 0)
    result = {}
    for ticket, name, order, ref, day, cartons, claimed in m["bills"]:
        vendor = m["directory"][name]
        owner, pack, price = m["orders"][order]
        units = pack*cartons
        accounts = [x for (v, start, end, x) in m["routing"] if v==vendor and start<=day<end]
        receipts = [(d,u) for o,d,u in m["receiving"] if o==order]
        available = sum(u for d,u in receipts if d<=day)
        if (owner!=vendor or abs(claimed-units*price)>1 or accounts and ref not in accounts or
                receipts and units+spent[order]>available):
            action = "reject"
        elif not receipts or not accounts:
            action = "hold"
        else:
            action = "clear"
            spent[order] += units
        result[ticket] = action
    return result


def bills(rng, guard):
    m = dict(directory={"Arc": "J", "Arc Ltd": "J", "Arcade": "K", "Belt": "L"},
             orders={"a": ["J", 4, 9], "b": ["K", 3, 12], "c": ["L", 2, 5], "d": ["J", 6, 3]},
             receiving=[["a",3,12],["a",7,8],["a",8,-4],["b",5,9],["b",6,9],["c",2,14]],
             routing=[["J", 1, 6, "R"], ["J", 6, 12, "S"], ["K", 3, 11, "S"], ["L", 1, 8, "T"]],
             bills=[["M", "Arc Ltd", "a", "R", 5, 2, 73], ["U", "Arc", "a", "R", 6, 2, 72],
                    ["G", "Arc", "a", "S", 7, 3, 108], ["E", "Arcade", "a", "S", 7, 1, 36],
                    ["N", "Arc Ltd", "a", "S", 8, 1, 36], ["A", "Arc", "a", "S", 6, 1, 36], ["V", "Belt", "c", "T", 8, 2, 20],
                    ["L", "Arcade", "b", "S", 4, 1, 36], ["F", "Arc", "d", "S", 8, 1, 18],
                    ["D", "Arcade", "b", "S", 6, 6, 215], ["B", "Arc", "d", "S", 8, 1, 20]])
    m["pending"] = {"p":["a",8,-4], "q":["a",3,-8], "r":["a",8,12],
                    "s":["b",5,6], "t":["b",5,-9], "u":["b",6,6]}
    m["bills"].insert(8, ["Y","Arcade","b","S",5,4,144])
    m["bills"].insert(10, ["Z","Arcade","b","S",6,2,72])
    if guard:
        m["receiving"][2][2] = 4
        m["bills"] = m["bills"][:5]
        m["pending"] = {k:m["pending"][k] for k in "pqr"}
    if rng:
        m["receiving"][0][2] = rng.choice([8, 12, 16, 20])
        m["bills"][1][4] = rng.choice([5, 6])
        if not guard:
            m["bills"][6][4] = rng.choice([7, 9])
        rng.shuffle(m["bills"])
    request = ("Triage bills [ID,name,order,route,day,cartons,cents] in file order. Orders list [owner ID, "
               "units/carton,cents/unit]. Routing is [ID,start,end exclusive,route]. Receiving lists [order,day,"
               "signed units]. Each pending slip independently adds its signed receipt or is void. In each "
               "scenario reject wrong owner by directory, known route mismatch, totals off by over one cent, "
               "or excess units. Any receipt for the order, even a later one, establishes history. With "
               "history, allowance is signed receipts through bill day less ALL "
               "earlier clearances in file order, even for later dates. Absent history or no route "
               "in force means hold unless rejected. Clear the rest. Only clearances consume units. "
               "Report each bill's unanimous outcome now, hold if it varies. Pick two distinct pending slips "
               "to authenticate together to minimize worst-case total billed cents still held after their "
               "statuses become known. Apply the same unanimity rule over remaining scenarios.")
    outcomes = {}
    for flags in product([False,True],repeat=len(m["pending"])):
        active = [row for flag,row in zip(flags,m["pending"].values()) if flag]
        outcomes[flags] = reconcile(dict(m,receiving=m["receiving"]+active))
    def aggregate(group):
        return {k:next(iter(values)) if len(values:={row[k] for row in group})==1 else "hold"
                for k in next(iter(outcomes.values()))}
    cents = {row[0]:row[-1] for row in m["bills"]}
    costs = {}
    keys = list(m["pending"])
    for i,j in combinations(range(len(keys)),2):
        held = []
        for pair in product([False,True],repeat=2):
            result = aggregate([v for flags,v in outcomes.items() if (flags[i],flags[j])==pair])
            held.append(sum(cents[k] for k,v in result.items() if v=="hold"))
        costs[keys[i]+keys[j]] = max(held)
    return request, m, dict(answers=aggregate(list(outcomes.values())), costs=costs, optimum=min(costs.values()))


def check_bills(key, value):
    decisions = value["decisions"]
    pair = value["authenticate"]
    cost = key["costs"].get("".join(sorted(pair))) if len(pair)==2 and all(len(k)==1 for k in pair) else None
    ok = decisions==key["answers"] and cost is not None
    return dict(ok=ok, score=cost if ok else None, gap=cost-key["optimum"] if ok else None,
                optimum=key["optimum"], **errors(key["answers"],decisions,"clear"))


def errors(key, decisions, release):
    return dict(passed=sum(v==decisions[k] for k, v in key.items()), trials=len(key),
                false_release=sum(v!=release and decisions[k]==release for k, v in key.items()),
                unnecessary_stop=sum(v==release and decisions[k]!=release for k, v in key.items()))
