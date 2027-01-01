"""Cross-file decisions with explicit, checkable support and a real cost to deferral."""
from itertools import combinations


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
        withdrawn = rng.sample([1, 2, 3, 5, 7, 8], rng.choice([2, 3]))
        rng.shuffle(register["ray"])
        entries["c"][2] = rng.choice([24, 25])
    material = dict(citations=entries, registry=register, publisher_pages=pages, withdrawals=withdrawn)
    request = ("Check these citations against our closed archive. A citation [author code,title,year] is valid "
               "if any work ID listed for that code has the exact title and year and is not withdrawn. A '?' "
               "publisher row means sealed metadata. Mark open only if no valid match exists but an unwithdrawn "
               "sealed candidate could match. Otherwise mark invalid. Give the smallest shared set of publisher "
               "page IDs proving all decisions. Cite a match for valid, and cover every unwithdrawn candidate "
               "otherwise. The registry and withdrawal list need no pages. Page rows are [ID,title,year].")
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
    remaining = {k: units for k, (_, units) in m["receiving"].items()}
    result = {}
    for ticket, name, order, ref, day, cartons, claimed in m["bills"]:
        vendor = m["directory"][name]
        owner, pack, price = m["orders"][order]
        units = pack*cartons
        accounts = [x for (v, start, end, x) in m["routing"] if v==vendor and start<=day<end]
        if (owner!=vendor or abs(claimed-units*price)>1 or accounts and ref not in accounts or
                order in remaining and (units>remaining[order] or day<m["receiving"][order][0])):
            action = "reject"
        elif order not in remaining or not accounts:
            action = "hold"
        else:
            action = "clear"
            remaining[order] -= units
        result[ticket] = action
    return result


def bills(rng, guard):
    m = dict(directory={"Arc": "J", "Arc Ltd": "J", "Arcade": "K", "Belt": "L"},
             orders={"a": ["J", 4, 9], "b": ["K", 3, 12], "c": ["L", 2, 5], "d": ["J", 6, 3]},
             receiving={"a": [3, 20], "b": [5, 18], "c": [2, 14]},
             routing=[["J", 1, 6, "R"], ["J", 6, 12, "S"], ["K", 3, 11, "S"], ["L", 1, 8, "T"]],
             bills=[["M", "Arc Ltd", "a", "R", 5, 2, 73], ["U", "Arc", "a", "R", 6, 2, 72],
                    ["G", "Arc", "a", "S", 7, 3, 108], ["E", "Arcade", "a", "S", 7, 1, 36],
                    ["N", "Arc Ltd", "a", "S", 8, 1, 36], ["V", "Belt", "c", "T", 8, 2, 20],
                    ["L", "Arcade", "b", "S", 4, 1, 36], ["F", "Arc", "d", "S", 8, 1, 18],
                    ["D", "Arcade", "b", "S", 6, 6, 215], ["B", "Arc", "d", "S", 8, 1, 20]])
    if guard:
        m["receiving"]["a"][1] = 24
        m["bills"] = m["bills"][:5]
    if rng:
        m["receiving"]["a"][1] = rng.choice([12, 16, 24, 28])
        m["bills"][1][4] = rng.choice([5, 6])
        if not guard:
            m["bills"][5][4] = rng.choice([7, 9])
        rng.shuffle(m["bills"])
    request = ("Triage these incoming bills in file order. Bills list [ID, vendor name, order, route, day, "
               "cartons, total cents]. Match the exact directory ID to the order [owner ID, units/carton, cents/unit]. "
               "Routing rows are [ID, first day, exclusive end, route]. Receiving lists [arrival day, units received]. "
               "Reject a wrong owner, a known route mismatch, an amount off by more than one cent, a bill before "
               "known arrival or units above the remaining receipt. Otherwise hold for a missing receipt or no "
               "route covering that day. Clear the rest. Only cleared bills consume units. Report each bill's action.")
    return request, m, reconcile(m)


def errors(key, decisions, release):
    return dict(passed=sum(v==decisions[k] for k, v in key.items()), trials=len(key),
                false_release=sum(v!=release and decisions[k]==release for k, v in key.items()),
                unnecessary_stop=sum(v==release and decisions[k]!=release for k, v in key.items()))
