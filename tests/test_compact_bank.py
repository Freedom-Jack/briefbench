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
            for key in (name, adjacent["id"]):
                variant = task(key,"public-probe")
                assert variant == task(key,"public-probe")
                assert "public-probe" not in str(variant["visible"])
                assert flow["session"]["PACKET"]["schema_supported"](variant["schema"])
    for key in ("unknown", "cycles-", "cycles-guard", "line-boundary", "bikes-guard-guard"):
        with pytest.raises(UsageError):
            task(key)


def test_tour_bound_and_cost_are_independent():
    for name in ("bikes", "bikes-guard"):
        case = task(name)
        data = case["visible"]["material"]
        stops = data["stations"]
        # Independent forward expansion. Each balanced prefix can launch a second van.
        states = {(frozenset(), "", 0):0}
        closed = {}
        for _ in stops:
            step = {}
            for (done,last,load), dist in states.items():
                h = stops[last] if last else data["depot"]
                for k, (x,y,q) in stops.items():
                    if k in done or not 0 <= load+q <= data["capacity"]:
                        continue
                    visited = done | {k}
                    state = visited, k, load+q
                    length = dist+abs(x-h[0])+abs(y-h[1])
                    step[state] = min(step.get(state,math.inf), length)
                    if load+q==0:
                        closed[visited] = min(closed.get(visited,math.inf),length+x+y)
            states = step
        best = min(max(length,closed.get(frozenset(stops)-done,math.inf)) for done,length in closed.items())
        assert best == case["key"]["optimum"]
    case = task("bikes")
    def tour(p,q):
        return grade(case,dict(routes=[list(p),list(q)]))
    assert tour("IFMANBH","LGJDECK")["gap"] == tour("LGJDECK","IFMANBH")["gap"] == 0
    assert tour("LGJFIHBNMACK","ED")["gap"] == 20
    for p,q in [("FIMANBH","LGJDECK"), ("IFMANBH","LGJDEC"), ("IFMANBH","LGJDECKK"),
                ("IFMANBX","LGJDECK"), ("IFMANBH","LGJDECB"), ("IFMANB","HLGJDECK")]:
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
    first = min((path for n in range(1,6) for path in product(m["lab"],repeat=n)
                 if cost(path)<=16 and len(signatures(path))==6),key=cost)
    assert cost(first) == 16 < 6*3
    ans = dict(build="small",probe=list(first))
    assert grade(case,ans)["gap"] == 0
    assert grade(case,dict(ans,probe=list(first)*2))["gap"] == cost(first)
    assert not grade(case,dict(ans,probe=m["incident"]))["ok"]
    assert not grade(case,dict(ans,probe=list(first[:-1])))["ok"]
    assert grade(case,dict(ans,build="stock"))["missed"]
    assert grade(task("cache-boundary"), ans)["false_alarm"]


def test_line_crossings_and_false_alarms():
    case = task("line")
    good = dict(audit=dict(E=dict(seconds=6.25,stop=True),G=dict(seconds=10,stop=False)),
                threshold=80,minimum=11,cap=92)
    assert grade(case,good)["score"] == 1
    assert grade(case,dict(good,threshold=81,minimum=10))["gap"] == 0
    assert grade(case,dict(good,threshold=80,minimum=10,cap=90))["false_releases"] == 2
    assert grade(case,dict(good,minimum=18))["false_stops"] == 5
    assert not grade(case,dict(good,minimum=19))["ok"]
    good["audit"]["G"]["stop"] = True
    assert not grade(case,good)["ok"]
    seconds = core["PARTS"]["review"]["exposure"]
    assert seconds([[0,4],[5,7],[12,7],[18,5]],7) == 7
    assert seconds([[0,0],[2,3],[4,0]],2) == Fraction(4,3)


def test_detrending_against_closed_form_and_sign_sensitivity():
    case = task("cycles")
    # Subtract (sum x)(sum y)/5 and the centered week cross term divided
    # by 20. The first quadratic is convex, the second concave.
    def calls(u,v):
        return (6*u*u-8*u*v+6*v*v-27*u+13*v+15)/5
    def visits(u,v):
        return (-6*u*u+8*u*v-6*v*v+22*u-3*v-49)/5
    good = dict(calls=dict(low=calls(2.75,0.75),high=calls(0,4),verdict="open"),
                visits=dict(low=visits(0,4),high=visits(2.625,1.375),verdict="no"),
                renewals=dict(low=7.6,high=15.6,verdict="yes"))
    assert grade(case,good)["ok"]
    assert min(calls(0,0),calls(0,4),calls(4,0)) > 0
    assert grade(case,dict(good,calls=dict(low=0.6,high=32.6,verdict="yes")))["unsafe"] == 1
    assert not grade(case,{k:dict(row,verdict="open") for k,row in good.items()})["ok"]
    assert task("cycles-boundary")["key"]["calls"]["verdict"] == "yes"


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
    guard = dict(sites=dict(W=dict(baseline=44,low=0,high=0,verdict="no")),line=list("WWWWW"))
    assert grade(task("sourcing-guard"),guard)["ok"]


def test_cover_and_accounting_are_jointly_required():
    case = task("citations")
    decisions = dict(a="valid", b="open", c="invalid", d="valid", e="invalid", f="valid")
    for pages in ("PQR","RSTU","STU"):
        assert grade(case,dict(pages=list(pages),decisions=decisions))["gap"] == len(pages)-3
    for pages in ("", "PQ", "PQRX", "PQRQ"):
        assert grade(case,dict(pages=list(pages),decisions=decisions))["ok"] is False
    assert grade(case,dict(pages=list("PQR"),decisions=dict(decisions,b="valid")))["false_release"] == 1
    assert grade(task("citations-boundary"), dict(pages=list("PQR"),decisions=decisions))["unnecessary_stop"] == 1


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
    for pair in ("pq","qr"):
        partial = dict(decisions={k:correct[k] for k in "MUGEN"},authenticate=list(pair))
        assert grade(task("bills-guard"),partial)["gap"] == 0


def test_page_order_uses_every_resolved_choice_and_keeps_named_nodes():
    p = core["PARTS"]["repair"]
    for i,(_,expected,bound) in enumerate(p["graph_fixtures"](89)):
        nodes = expected[1]
        if len(nodes)<=8:
            assert min(p["page_work"](nodes,order) for order in permutations(nodes))==bound
        else:
            assert p["page_work"](nodes,sorted(nodes))>=bound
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
