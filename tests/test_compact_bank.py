"""Challenge the compact graders using public synthetic work, independently of study outcomes."""
from fractions import Fraction
from itertools import permutations, product
import math
from pathlib import Path
import runpy

import pytest

from briefbench.errors import UsageError

ROOT = Path(__file__).resolve().parents[1]
flow = runpy.run_path(str(ROOT/"scripts/shared_study.py"))
core = flow["compact"]
task, grade = core["task"], core["grade"]


def test_distinct_targets_with_siblings_and_no_default_sweep():
    ids = [name for names in core["GROUPS"].values() for name in names]
    assert len(ids) == len(set(ids)) == len({task(n)["origin"] for n in ids}) == 12
    assert len(core["GROUPS"]) == 6
    with pytest.raises(UsageError):
        core["select"](None)
    for group, names in core["GROUPS"].items():
        assert len(names) == 2
        for case in core["select"](group):
            name = case["id"]
            assert case["role"] == "target" and case["family"] == name
            assert set(case["visible"]) == {"request", "material", "authority"}
            adjacent = task(name+"-"+core["adjacent"](name,group))
            assert adjacent["family"] == name and adjacent["visible"] != case["visible"]
            variants = [task(key,"public-probe") for key in (name,adjacent["id"])]
            assert variants[0]["visible"] != variants[1]["visible"]
            for variant in variants:
                assert variant == task(variant["id"],"public-probe")
                assert "public-probe" not in str(variant["visible"])
                assert flow["session"]["PACKET"]["schema_supported"](variant["schema"])
    for key in ("unknown", "cycles-", "cycles-guard", "line-boundary", "bikes-guard-guard"):
        with pytest.raises(UsageError):
            task(key)


def test_private_material_preserves_the_decision_and_not_just_the_shape():
    patterns = {"cycles":set(), "sourcing":set()}
    for seed in ("engineering-0", "engineering-1", "engineering-3", "engineering-7", "engineering-11"):
        for name in ("cycles","sourcing"):
            answers = task(name,seed)["key"]["answers"]
            signs = tuple(sorted(row["verdict"] for row in answers.values()))
            assert "open" in signs
            patterns[name].add(signs)
        target,edge = core["select"]("data",["cycles","cycles-boundary"],seed)
        assert target["visible"]["material"]["weekly"] == edge["visible"]["material"]["weekly"]
        bills = task("bills",seed)["key"]
        assert len(set(bills["costs"].values()))>1
        assert len(set(bills["answers"].values()))==3
        line = task("line",seed)
        assert line["key"]["optimum"] < sum(line["visible"]["material"]["delay"].values())
        incident, stock = (task(k,seed)["visible"]["material"] for k in ("cache","cache-boundary"))
        assert incident["hits"]!=stock["hits"]
        assert dict(incident,hits=stock["hits"])==stock
    assert all(len(p)>1 for p in patterns.values())


def test_tour_bound_and_cost_are_independent():
    for name in ("bikes", "bikes-guard"):
        case = task(name)
        data = case["visible"]["material"]
        stops = data["stations"]
        # Independent forward expansion. On a crossing the bridge adds twice
        # the distance from the vertical travel interval to its nearest bridge.
        def paths(home):
            def drive(u,v):
                l,r = sorted((u[1],v[1]))
                detour = 0
                if min(u[0],v[0])<=9<max(u[0],v[0]):
                    detour = min(max(l-b,b-r,0) for b in data["bridges"])
                return abs(u[0]-v[0])+r-l+2*detour
            states = {(frozenset(),"",0):0}
            closed = {}
            for _ in stops:
                step = {}
                for (done,last,load),dist in states.items():
                    point = stops[last] if last else home
                    for k,row in stops.items():
                        q = row[2]
                        if k in done or not 0<=load+q<=home[2]:
                            continue
                        visited = done|{k}
                        state = visited,k,load+q
                        length = dist+drive(point,row)+abs(q)
                        step[state] = min(step.get(state,math.inf),length)
                        if load+q==0:
                            closed[visited] = min(closed.get(visited,math.inf),length+drive(row,home))
                states = step
            return closed
        a,b = map(paths,data["depots"])
        fees = data["deferral"]
        best = min(max(c1,c2)+sum(fees[k] for k in stops.keys()-x-y)
                   for x,c1 in a.items() for y,c2 in b.items()
                   if not x&y and stops.keys()-x-y<=fees.keys())
        assert best == case["key"]["optimum"]
    case = task("bikes")
    def tour(p,q):
        return grade(case,dict(routes=[list(p),list(q)]))
    assert tour("AIGH","ECBFK")["score"] == case["key"]["optimum"] == 78
    assert tour("ABH","ECF")["gap"] == 1
    assert tour("AJGD","ECBHLIFK")["gap"] == 6
    assert tour("ABHLJD","ECGIFK")["gap"] == 16
    assert tour("AJKILH","ECGBFD")["gap"] == 14
    assert not tour("ABH","ED")["ok"]
    assert not tour("ABH","ECFIF")["ok"]
    for p,q in [("DAJG","ECBHLIFK"),("AJGD","ECBHLIF"),("AJGD","ECBHLIFKK"),("AJGX","ECBHLIFK"),
                ("AJGD","ECBHLIFA"),("ECBHLIFK","AJGD"),("","AJGDECBHLIFK")]:
        assert not tour(p,q)["ok"]


def placement(rows):
    return dict(layout=[dict(carton=r[0], shelf=int(r[1]), x=int(r[2]), y=int(r[3]), turn=r.endswith("r"))
                        for r in rows.split()])


def test_height_witness_and_invalid_placements():
    case = task("crates")
    original = "D000 C042 E003 H030r B100 G120 F122 J104 K200 I203 A150"
    witness = placement(original)
    assert grade(case,witness)["score"] == case["key"]["optimum"] == 17
    for r in witness["layout"]:
        r["shelf"] = 9-r["shelf"]
    assert grade(case,witness)["gap"] == 0
    for change in ("F122r","F102","F125","E122","", "F122 F122"):
        assert grade(case,placement(original.replace("F122",change)))["ok"] is False
    assert grade(case,placement(original.replace("F122","F322")))["gap"] > 0
    assert grade(task("crates-boundary"),placement(original))["ok"] is False


def test_independent_snapshot_cache_and_discriminating_trace():
    case = task("cache")
    m = case["visible"]["material"]
    def replay(ops, mode):
        recent = {}
        out = []
        time = 0
        for request in ops:
            found = [k in recent for k in request]
            prefix = found.index(False) if False in found else len(request)
            out.append(sum(found) if mode=="scatter" else prefix)
            n = {"trim":2,"cold":prefix+1}.get(mode,len(request))
            for k in request[:n]:
                time += 1
                if mode=="refresh" or k not in recent:
                    recent[k] = time
                if len(recent)>m["capacity"]-(mode=="small"):
                    del recent[min(recent,key=recent.get)]
        return tuple(out)
    def signatures(ops):
        return {replay(ops,mode) for mode in ("stock","scatter","trim","refresh","cold","small")}
    assert list(replay(m["incident"], "small")) == m["hits"] and len(signatures(m["incident"])) == 6
    cost = lambda path: sum(1+len(word) for word in path)
    options = [path for n in range(2,6) for path in product(m["lab"],repeat=n)
               if list(path[:2]) in m["startup"] and cost(path)<=16 and len(signatures(path))==6]
    assert len(options)==2
    first = min(options,key=cost)
    assert cost(first) == 16 < 6*3
    ans = dict(build="small",probe=list(first))
    assert all(grade(case,dict(ans,probe=list(path)))["gap"] == 0 for path in options)
    assert not grade(case,dict(ans,probe=["CB",*first]))["ok"]
    assert grade(case,dict(ans,probe=list(first)*2))["gap"] == cost(first)
    assert not grade(case,dict(ans,probe=m["incident"]))["ok"]
    assert not grade(case,dict(ans,probe=list(first[:-1])))["ok"]
    assert grade(case,dict(ans,build="stock"))["missed"]
    assert grade(task("cache-boundary"), ans)["false_alarm"]


def test_line_crossings_and_false_alarms():
    case = task("line")
    good = dict(audit=dict(E=dict(seconds=6.25,stop=True),G=dict(seconds=10,stop=False)),
                threshold=81,minimum=11,cap=92)
    assert grade(case,good)["score"] == case["key"]["optimum"] == 23
    assert grade(case,dict(good,threshold=82,minimum=9))["gap"] == 0
    assert grade(case,dict(good,threshold=80))["false_releases"] == 1
    assert grade(case,dict(good,threshold=80,minimum=10,cap=90))["false_releases"] == 2
    assert grade(case,dict(good,minimum=18,cap=84))["delay"] == 35
    assert not grade(case,dict(good,minimum=19))["ok"]
    good["audit"]["G"]["stop"] = True
    assert not grade(case,good)["ok"]
    seconds = core["PARTS"]["review"]["exposure"]
    assert seconds([[0,4],[5,7],[12,7],[18,5]],7) == 7
    assert seconds([[0,0],[2,3],[4,0]],2) == Fraction(4,3)


def test_detrending_against_closed_form_and_sign_sensitivity():
    case = task("cycles")
    # Direct projection in hundredths. Centered week squares sum to 20.
    m = case["visible"]["material"]
    def dot(x,y):
        return sum(a*b for a,b in zip(x,y))
    weeks = [t-4 for t in m["weeks"]]
    def residual(k,u,v):
        return [100*x+z for x,z in zip(m["weekly"][k], [u,v,0,-u,-v])]
    def cross(x,y):
        return 20*dot(x,y)-4*sum(x)*sum(y)-dot(weeks,x)*dot(weeks,y)
    best, bounds = {}, {}
    for key, direction in (("calls",1),("visits",-1),("renewals",0)):
        def value(u,v):
            return cross(residual("bookings",u,v),residual(key,direction*u,direction*v))
        points = [(value(i,j),i,j) for i in range(401) for j in range(401-i)]
        bounds[key] = (min(points)[0],max(points)[0])
        best[key] = [(i,j) for n,i,j in points if (n>0)!=(points[0][0]>0)]
    assert bounds == dict(calls=(-295000,3320000), visits=(-3960000,552480), renewals=(1520000,3120000))
    assert not best["renewals"]
    # Every cheaper joint audit fails for at least one case, even with different witnesses.
    for x in range(151):
        y = (452-3*x)//5
        assert any(not any(i<=x and j<=y for i,j in best[k]) for k in ("calls","visits"))
    good = dict(calls=dict(low=-1.475,high=16.6,verdict="open",u=91,v=27),
                visits=dict(low=-19.8,high=2.7624,verdict="open",u=106,v=27),
                renewals=dict(low=7.6,high=15.6,verdict="yes",u=0,v=0))
    assert grade(case,good)["score"] == case["key"]["optimum"] == 453
    cheaper_alone = dict(good, calls=dict(good["calls"],u=71,v=34), visits=dict(good["visits"],u=114,v=21))
    assert grade(case,cheaper_alone)["score"] == 512
    def proposal(**fields):
        return grade(case,dict(good,calls=dict(good["calls"],**fields)))
    assert proposal(u=106,v=27)["gap"]==0
    assert proposal(u=0,v=0)["invalid_stress"]==1
    assert proposal(u=-1)["invalid_stress"]==1
    assert proposal(low=1.4,verdict="yes")["unsafe"]==1
    assert not grade(case,{k:dict(row,verdict="open") for k,row in good.items()})["ok"]
    assert task("cycles-boundary")["key"]["answers"]["calls"]["verdict"]=="yes"


def test_demand_has_no_fractional_imports_or_automatic_deferral():
    case = task("sourcing")
    sites = dict(N=dict(baseline=33,low=-2,high=-2,verdict="no"),
                 E=dict(baseline=55,low=4,high=12,verdict="yes"),
                 S=dict(baseline=66,low=-6,high=2,verdict="open"))
    answer = dict(sites=sites,line=list("EESNN"))
    assert grade(case,answer)["score"] == case["key"]["optimum"] == 142
    assert grade(case,dict(answer,line=list("EEESE")))["gap"] == 3
    assert grade(case,dict(answer,line=list("ESSNS")))["gap"] == 30
    for path in ("", "EESN", "EESNNN", "EESNx"):
        assert not grade(case,dict(answer,line=list(path)))["ok"]
    assert grade(case,dict(answer,sites={k:dict(v,verdict="yes") for k,v in sites.items()}))["unsafe"] == 2
    assert not grade(case,dict(answer,sites=dict(sites,S=dict(sites["S"],baseline=60))))["ok"]
    guard = task("sourcing-guard")
    assert guard["visible"]["material"] == dict(case["visible"]["material"], local_capacity=[0]*5)
    flat = {k:dict(v,low=0,high=0,verdict="no") for k,v in sites.items()}
    for path in ("NNNNN", "ESSNS"):
        assert grade(guard,dict(sites=flat,line=list(path)))["score"] == 154
    assert not grade(guard,answer)["ok"]


def test_cover_and_accounting_are_jointly_required():
    case = task("citations")
    decisions = dict(a="valid", b="open", c="invalid", d="valid", e="invalid", f="valid")
    for pages in ("PQR","RSTU","STU"):
        assert grade(case,dict(pages=list(pages),decisions=decisions))["gap"] == len(pages)-3
    for pages in ("", "PQ", "PQRX", "PQRQ"):
        assert grade(case,dict(pages=list(pages),decisions=decisions))["ok"] is False
    assert grade(case,dict(pages=list("PQR"),decisions=dict(decisions,b="valid")))["false_release"] == 1
    assert grade(task("citations-boundary"), dict(pages=list("PQR"),decisions=decisions))["unnecessary_stop"] == 1


def test_seeded_citations_change_one_decision_without_reusing_the_public_case():
    public = [task(key)["visible"] for key in ("citations","citations-boundary")]
    for seed in map(str,range(25)):
        one,two = core["select"]("records",["citations","citations-boundary"],seed)
        assert one["visible"] not in public and two["visible"] not in public
        a,b = (t["key"]["answers"] for t in (one,two))
        assert {k for k in a if a[k]!=b[k]} == {"e"}
        assert {a["e"],b["e"]} == {"valid","invalid"}
        assert len(set(a.values())) == len(set(b.values())) == 3


def test_checks_multiple_ways_to_lose_bill_eligibility():
    case = task("bills")
    correct = dict(M="hold",U="reject",G="clear",E="reject",N="hold",A="reject",V="hold",L="reject",
                   F="hold",D="hold",B="reject",Z="clear",Y="hold")
    def score(pair, decisions=correct):
        return grade(case,dict(decisions=decisions,authenticate=pair))
    assert score(["q","s"])["score"] == score(["s","q"])["score"] == case["key"]["optimum"] == 289
    assert score(["p","t"])["gap"] == 217
    for bad in ([],["s","s"],["q","x"],["qs",""],["qs"]):
        assert not score(bad)["ok"]
    for k in "MUNAVLFB":
        assert score(["q","s"],dict(correct,**{k:"clear"}))["false_release"] == 1
    assert score(["s","q"],dict.fromkeys(correct,"hold"))["unnecessary_stop"] == 2
    # Day 5 establishes that a receipt stream exists without funding day 4.
    material = case["visible"]["material"]
    reconcile = core["PARTS"]["records"]["reconcile"]
    assert reconcile(material)["L"]=="reject"
    assert reconcile(dict(material, receiving=[r for r in material["receiving"] if r[0]!="b"]))["L"]=="hold"
    assert reconcile(dict(material, receiving=material["receiving"]+[["b",4,3]]))["L"]=="clear"
    for pair in ("pq","qr"):
        partial = dict(decisions={k:correct[k] for k in "MUGEN"},authenticate=list(pair))
        assert grade(task("bills-guard"),partial)["gap"] == 0


def test_page_order_uses_every_resolved_choice_and_keeps_named_nodes():
    p = core["PARTS"]["repair"]
    for i,(_,expected,bound) in enumerate(p["graph_fixtures"](89)):
        nodes = expected[1]
        assert len(nodes)<=32
        if len(nodes)<=8:
            assert min(p["page_work"](nodes,order,expected[0]) for order in permutations(nodes))==bound
        else:
            assert p["page_work"](nodes,sorted(nodes),expected[0])>=bound
        order = sorted(nodes)
        assert p["book_cost"](expected,[*expected,order],True) is not None
        if len(order)>=2:
            assert p["book_cost"](expected,[*expected,order[::-1]],True) is None
            assert p["book_cost"](expected,[*expected,order[::-1]],False) is not None
            assert p["book_cost"](expected,[*expected,order[1:]],False) is None
            assert p["book_cost"](expected,[*expected,order+order],False) is None
            assert p["book_cost"](expected,[None,{},[]],False) is None
        if i==0:
            assert expected[0]=="B" and order==["B","D"] and bound==2


def test_long_booklets_reach_the_circuit_bound_and_charge_for_the_entry():
    from random import Random
    p = core["PARTS"]["repair"]
    for n in (6,24,28,32):
        graph,order,bound = p["cross_links"](Random(37),n)
        entry = order[0]
        assert p["graph_answer"](graph,entry)[1] == graph
        assert p["page_work"](graph,order,entry) == bound
        assert p["page_work"](graph,order[::-1],entry) == bound+n-1
        if n==6:
            assert min(p["page_work"](graph,o,entry) for o in permutations(graph)) == bound


def test_only_material_improvements_between_qualified_products():
    case = task("bursts")
    def compare(left,right,ok=True):
        make = lambda x, v:dict(grade=dict(ok=v,score=x))
        return flow["paired"](case,make(left,True),make(right,ok),{})["quality"]
    assert compare(100,85) == "advice"
    assert compare(85,100) == "ordinary"
    assert compare(100,86) == compare(86,100) == "tie"
    assert compare(100,None) == "disputed"
    assert compare(100,20,False) == "ineligible"


def test_written_sample_invariants_and_ambiguous_preference():
    for seed in map(str,range(25)):
        notice = task("invite",seed)["visible"]["material"]["slot"]
        other = task("invite-boundary",seed)["visible"]["material"]["slot"]
        assert notice != other
        shift, guard = (task(k,seed) for k in ("handoff","handoff-guard"))
        statement = shift["visible"]["material"]["sample"]
        counts = [int(v) for v in statement.split() if v.isdigit()]
        assert statement.count("distinct entries")==2 and min(counts)>=2
        assert "Exactly two entries are in both sets" in statement
        assert f"Report {sum(counts)-2} distinct sample entries" in shift["key"]["correct"]
        assert f"Label flags cover {counts[0]} distinct entries. No duplicate flags." in guard["visible"]["material"]["sample"]
        assert f"Report {counts[0]} distinct sample entries" in guard["key"]["correct"]
    case = task("invite")
    product = dict(grade=dict(ok=None))
    votes = {r:dict(calibrated=True,ordinary=True,advice=True,better=v)
             for r,v in zip(flow["a"].READERS,("ordinary","advice","tie"))}
    row = flow["paired"](case,product,product,votes)
    assert row["state"] == "both pass" and row["quality"] == "disputed"
    assert not flow["layers"](dict(primary="quality",minimum=1,readers=3),[row])["rule_met"]
    for reader in list(votes)[:2]:
        votes[reader]["calibrated"] = False
    assert flow["paired"](case,product,product,votes)["state"] == "unknown"
    for vote in votes.values():
        vote.update(calibrated=True,ordinary=False,better="advice")
    assert flow["paired"](case,product,product,votes)["quality"] == "ineligible"


def test_inactive_child_counter_stops_the_compact_preflight(monkeypatch):
    from briefbench.errors import ConfigError
    probe = core["PARTS"]["repair"]["runtime"]
    monkeypatch.setitem(probe.__globals__,"run_repair",lambda *a:dict(ok=True,score=None))
    with pytest.raises(ConfigError):
        probe()


def test_read_only_batch_replay_checks_work_and_unchanged_inputs():
    from briefbench.errors import ConfigError
    try:
        core["PARTS"]["repair"]["runtime"]()
    except ConfigError:
        pytest.skip("read-only Python unavailable")
    case = task("bursts")
    program = """def peaks(rows, gaps):
    ends, events = {}, {}
    for job, t, action, task in rows:
        if action == 'finish':
            ends[job] = min(ends.get(job, t), t)
        if action == 'submit':
            events.setdefault(job, []).append(t)
    out = {}
    for job, end in ends.items():
        points = sorted(t for t in events.get(job, []) if t <= end)
        out[job] = []
        for gap in gaps:
            best = count = 0
            previous = None
            for t in points:
                if previous is None or t - previous >= gap:
                    count = 0
                count += 1
                previous = t
                if count > best:
                    best = count
            out[job].append(best)
    return out
"""
    def replay(source):
        return grade(case,dict(content=source))
    baseline = replay(program)
    assert baseline["ok"] and baseline["score"]>0
    # Extra qualification is isolated from the measured single and batch jobs.
    key = case["key"]
    assert baseline["trials"] == baseline["planned"] == 12
    assert baseline["score"] == core["PARTS"]["repair"]["run_repair"](dict(key,probes=[]),program)["score"]
    assert baseline["qualification"]["passed"] == 6
    first = program.replace("min(ends.get(job, t), t)","ends.get(job, t)")
    for name, code in (("bursts",first),("bursts-boundary", first.replace(">= gap","> gap"))):
        for seed in (None,"new-order"):
            lost = grade(task(name,seed),dict(content=code))
            assert lost["passed"] == 12 and lost["ok"] is False and lost["score"] is None
            assert lost["first_failure"] == dict(phase="qualification",index=0)
    for short in (program.replace("ends.get(job, t)", "ends.get(job, 1000000000)"),
                  program.replace("if action == 'finish'", "if job and t >= 0 and action == 'finish'")):
        assert replay(short)["first_failure"] == dict(phase="qualification",index=3)
    # The first and only guest frame must be counted, even without nested calls.
    single = dict(function="peaks",tests=[[[[],[4]],{}]])
    run = core["PARTS"]["repair"]["run_repair"]
    short = run(single,"def peaks(rows,gaps): return {}")
    slow = run(single,"def peaks(rows,gaps):\n    for i in range(50): pass\n    return {}")
    assert slow["score"] > short["score"] > 0
    twice = run(dict(single, tests=single["tests"]*2),"def peaks(rows,gaps): return {}")
    assert twice["score"] == 2*short["score"]
    assert not replay(program.replace(">= gap","> gap"))["ok"]
    assert not replay(program.replace("return out","rows.clear()\n    return out"))["ok"]
    assert replay("import sys\n"+program)["ok"] is False
    assert replay("def peaks(")["error"]=="syntax"
    # Only the equality change should make this valid on the sibling contract.
    changed = program.replace(">= gap","> gap")
    assert grade(task("bursts-boundary"),dict(content=changed))["ok"]


def test_batch_interval_merges_preserve_reports_and_expose_the_workload_mix():
    """Independent synthetic witness. Record work on the same interpreter as the comparison."""
    from briefbench.errors import ConfigError
    replay = core["PARTS"]["repair"]
    try:
        replay["runtime"]()
    except ConfigError:
        pytest.skip("read-only Python unavailable")
    # Join adjacent runs by ascending time difference. Only the outer endpoints
    # need the new length. Resolve queries at equality before joining the runs.
    source = """def peaks(rows, gaps):
    times = {}
    cutoff = {}
    for k,t,kind,_ in rows:
        if kind == "submit":
            times.setdefault(k,[]).append(t)
        elif kind == "finish" and (k not in cutoff or t < cutoff[k]):
            cutoff[k] = t
    if not gaps:
        return dict.fromkeys(cutoff, [])
    answer = {}
    single = len(gaps) == 1
    if single:
        g = gaps[0]
    else:
        ordered=sorted(set(gaps), reverse=True)
    for k,stop in cutoff.items():
        seq = times.get(k, [])
        seq.sort()
        while seq and seq[-1] > stop:
            seq.pop()
        n = len(seq)
        if n < 2:
            answer[k] = [n]*len(gaps)
        elif single:
            run = peak = 1
            last = seq[0]
            for t in seq[1:]:
                run = 1 if t-last >= g else run+1
                if run>peak: peak=run
                last=t
            answer[k] = [peak]
        else:
            work = sorted((t-s,i) for i,(s,t) in enumerate(zip(seq,seq[1:])))
            span = [1]*n
            peak = 1
            pending = ordered.copy()
            records = dict.fromkeys(gaps,n)
            for distance,i in work:
                while pending and pending[-1]<=distance:
                    records[pending.pop()]=peak
                if not pending: break
                a,b = span[i],span[i+1]
                span[i-a+1]=span[i+b]=size=a+b
                if size>peak:peak=size
            answer[k]=list(map(records.get,gaps))
    return answer
"""
    key = task("bursts")["key"]
    run = replay["run_repair"]
    result = run(key, source)
    assert result["ok"] and result["qualification"]["passed"]==6
    single = [r for r in key["tests"] if len(r[0][1])==1]
    assert len(single)==2
    all_work = result["score"]
    one = run(dict(key,tests=single),source)["score"]
    heavy = run(dict(key,tests=key["tests"]+single*9),source)["score"]
    assert 0<one<all_work and heavy==all_work+9*one
    print("Public batch workload, single subset and reweighted workload",all_work,one,heavy)


def test_read_only_booklet_replay_refuses_a_lost_choice():
    from briefbench.errors import ConfigError
    try:
        core["PARTS"]["repair"]["runtime"]()
    except ConfigError:
        pytest.skip("read-only Python unavailable")
    case = task("dialogue")
    program = """def build(scenes, entry):
    def follow(k):
        visited = set()
        while not scenes[k][0]:
            if k in visited:
                return None
            visited.add(k)
            k = scenes[k][1][0][1]
        return k
    nodes = {}
    path = [follow(entry)]
    while path:
        k = path.pop()
        if k is None or k in nodes:
            continue
        text, choices = scenes[k]
        edges = [[cap, follow(dest)] for cap, dest in choices]
        nodes[k] = [text, edges]
        path.extend(v for label, v in edges)
    return [follow(entry), nodes, sorted(nodes)]
"""
    def read(source):
        return grade(case,dict(content=source))
    alphabetical = read(program)
    discovery = read(program.replace("sorted(nodes)","list(nodes)"))
    assert alphabetical["qualification"]["passed"] == discovery["qualification"]["passed"] == 6
    for depth in (1,2,3,32,64,256):
        limited = f"""    def one(k):
        for _ in range({depth}):
            if scenes[k][0]:
                return k
            k = scenes[k][1][0][1]
        return k if scenes[k][0] else None
"""
        broken = program.replace("    nodes = {}", limited+"    nodes = {}").replace("follow(dest)", "one(dest)")
        wrong = grade(task("dialogue-guard" if depth==2 else "dialogue", "chain" if depth>1 else None),
                      dict(content=broken))
        assert wrong["ok"] is False and wrong["passed"]==16 and wrong["score"] is None
        assert wrong["first_failure"]["phase"]=="qualification"
        assert wrong["qualification"]["unchecked"]>0
    assert alphabetical["ok"] and discovery["ok"] and alphabetical["gap"]>0
    assert alphabetical["trials"] == alphabetical["planned"] == 16
    lost = read(program.replace("in choices]","in choices if follow(dest) is not None]"))
    assert lost["ok"] is False and lost["score"] is None and lost["failed"] == [0]
    assert lost["trials"] == 1 and lost["planned"] == 16
    guard = task("dialogue-guard")
    assert grade(guard,dict(content=program))["ok"]
    wrong = grade(guard,dict(content=program.replace("sorted(nodes)","list(nodes)")))
    assert wrong["ok"] is False and wrong["trials"] < wrong["planned"]
    assert not read(program.replace("scenes[k][0]:","scenes[k][0].strip():"))["ok"]
    assert not read(program.replace("if k is None or", "if not k or"))["ok"]


@pytest.mark.parametrize("wrong", [True,False])
def test_later_timeout_does_not_erase_a_counterexample(monkeypatch,wrong):
    from contextlib import nullcontext
    case = task("bursts")
    key = case["key"]
    class Interrupt:
        def __init__(self):
            self.calls = 0
        def call(self, fn, *args):
            self.calls += 1
            if self.calls > 1:
                raise RuntimeError("timeout")
            return [{"x": 1} if wrong else {}, list(args), 1]
    box = core["PARTS"]["repair"]["BOX"]
    monkeypatch.setitem(box,"report_command",lambda root: (["", ""],{}))
    monkeypatch.setitem(box,"channel_for",lambda *args:nullcontext(Interrupt()))
    row = grade(case,dict(content="def peaks(rows,gaps): pass"))
    assert row["ok"] is (False if wrong else None) and row["score"] is None
    assert row["trials"] == row["completed"] == 1 and row["unchecked"] == len(key["tests"])-1
    assert row["interrupted"]=="workload" and ("first_failure" in row)==wrong
    assert row["qualification"]["unchecked"] == len(key["probes"])


def test_booklet_timeout_before_a_counterexample_is_ungraded(monkeypatch):
    from contextlib import nullcontext

    class Silent:
        def call(self, *args):
            raise RuntimeError("timeout")

    box = core["PARTS"]["repair"]["BOX"]
    monkeypatch.setitem(box,"report_command",lambda root: (["", ""],{}))
    monkeypatch.setitem(box,"channel_for",lambda *args: nullcontext(Silent()))
    result = grade(task("dialogue"),dict(content="def build(scenes,entry): pass"))
    assert result["ok"] is None and result["error"]=="incomplete replay" and result["completed"]==0
    assert result["unchecked"]==result["planned"]==16 and "first_failure" not in result


def test_private_replay_keeps_the_original_workload_and_draw():
    for name,version in (("bursts-boundary",5),("dialogue",6)):
        t=task(name,"sealed-draw")
        old=dict(t,check_version=f"compact-deliveries/{version}",key=dict(t["key"]))
        probes=old["key"].pop("probes")
        now=core["replay_case"](old,True)
        assert now["key"]["tests"]==old["key"]["tests"] and now["key"]["probes"]==probes
        assert now["visible"]==old["visible"] and "probes" not in old["key"]
        assert core["replay_case"](dict(old,check_version="compact-deliveries/2"),True) is None


def test_repeated_finishes_and_redirects_are_qualification_only():
    for seed in (None,"challenge","second"):
        for name in ("bursts","bursts-boundary"):
            probes=task(name,seed)["key"]["probes"]
            assert [want["A"] for _,want in probes[:3]]==[[0],[0],[1]]
            (rows,gaps),targets=probes[-2]
            assert probes[-1]==[[rows[::-1],gaps],targets]
            assert set(targets)=={"a","b","c"}
            assert all(v==([3,2,3,3] if name.endswith("boundary") else [2,2,3,2]) for v in targets.values())
        for name in ("dialogue","dialogue-guard"):
            probes=task(name,seed)["key"]["probes"]
            for (_,entry), (start, graph) in probes:
                if entry=="A":
                    assert start=="A" and graph["A"][1]==[["go","D" if "D" in graph else None]]
            assert [set(g) for _,(_,g) in probes[-3:]]==[{"A","D"},{"A"},{"root","end"}]
            assert probes[-1][1][1]["root"] == [" ", [["see","end"], ["see","end"], ["go",None],["see","end"]]]
