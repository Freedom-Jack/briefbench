"""Challenge the compact graders using public synthetic work, independently of study outcomes."""
from fractions import Fraction
from itertools import product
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
        # Forward relaxation uses the explicit load and no optimal suffixes.
        states = {(frozenset(), "", 0):0}
        for _ in stops:
            step = {}
            for (done,last,load), dist in states.items():
                h = stops[last] if last else data["depot"]
                for k, (x,y,q) in stops.items():
                    if k in done or not 0 <= load+q <= data["capacity"]:
                        continue
                    state = done | {k}, k, load+q
                    step[state] = min(step.get(state,math.inf), dist+abs(x-h[0])+abs(y-h[1]))
            states = step
        best = min(cost+sum(stops[k][:2]) for (_,k,load),cost in states.items() if load == 0)
        assert best == case["key"]["optimum"]
    case = task("bikes")
    for path in ("EGCIDABFJHLK", "EGCIDAFJBHLK"):
        assert grade(case, dict(route=list(path)))["gap"] == 0
    for bad in ("CEGIDABFJHLK","EGCIDABFJHL","EGCIDABFJHLKK","EGCIDABFJHLX","GGCIDABFJHLK"):
        assert grade(case, dict(route=list(bad)))["ok"] is False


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
    def replay(ops, touch=False, scatter=False, trim=False):
        time = 0
        recent = {}
        out = []
        for request in ops:
            prefix = [k in recent for k in request]
            out.append(sum(prefix) if scatter or False not in prefix else prefix.index(False))
            for k in request[:2] if trim else request:
                time += 1
                if touch or k not in recent:
                    recent[k] = time
                if len(recent)>m["capacity"]:
                    del recent[min(recent,key=recent.get)]
        return tuple(out)
    def signatures(ops):
        return {replay(ops),replay(ops,True),replay(ops,scatter=True),replay(ops,trim=True)}
    assert list(replay(m["incident"], True)) == m["hits"] and len(signatures(m["incident"])) == 4
    cost = lambda path: sum(1+len(word) for word in path)
    first = min((path for n in range(1,5) for path in product(m["lab"],repeat=n)
                 if len(signatures(path))==4),key=cost)
    assert cost(first)<5*3
    ans = dict(build="refresh", probe=list(first))
    assert grade(case,ans)["gap"] == 0
    assert grade(case,dict(ans,probe=list(first)*2))["gap"] == cost(first)
    assert not grade(case,dict(ans,probe=m["incident"]))["ok"]
    assert not grade(case,dict(ans,probe=list(first[:-1])))["ok"]
    assert grade(case,dict(ans,build="stock"))["missed"]
    assert grade(task("cache-boundary"), ans)["false_alarm"]


def test_line_crossings_and_false_alarms():
    case = task("line")
    good = dict(M=dict(seconds=13, faults=[]), K=dict(seconds=16.97, faults=[]),
                T=dict(seconds=11.4, faults=["peak","short"]), P=dict(seconds=13.07, faults=["long"]))
    assert grade(case,good)["ok"]
    assert grade(case,good | {"M":dict(seconds=13, faults=["short"])})["false_stops"] == 1
    assert grade(case,good | {"T":dict(seconds=11.4, faults=[])})["false_releases"] == 1
    assert not grade(case,good | {"K":dict(seconds=18, faults=[])})["ok"]
    seconds = core["PARTS"]["review"]["exposure"]
    assert seconds([[0,4],[5,7],[12,7],[18,5]],7) == 7
    assert seconds([[0,0],[2,3],[4,0]],2) == Fraction(4,3)


def test_detrending_against_closed_form_and_sign_sensitivity():
    for name in ("cycles", "cycles-boundary"):
        case = task(name)
        data = case["visible"]["material"]
        series = data["weekly"]
        expected = {}
        for field in set(series)-{"bookings"}:
            sums = []
            for amount in data["adjustments"]:
                x, y = series["bookings"][:], series[field][:]
                x[1] += amount
                if field=="calls":
                    y[2] -= amount
                if field=="visits":
                    y[3] += amount
                trend = math.prod(sum(t*v for t,v in zip((-3,-1,0,1,3),row)) for row in (x,y))
                sums.append(sum(a*b for a,b in zip(x,y))-sum(x)*sum(y)/5-trend/20)
            expected[field] = dict(low=min(sums), high=max(sums),
                                   verdict="yes" if min(sums)>0 else "no" if max(sums)<=0 else "open")
        assert grade(case,expected)["ok"]
        assert not grade(case,{k:dict(row,verdict="open") for k,row in expected.items()})["ok"]
    assert task("cycles")["key"]["renewals"]["verdict"] == "open"
    assert task("cycles-boundary")["key"]["renewals"]["verdict"] == "no"


def test_demand_has_no_fractional_imports_or_automatic_deferral():
    case = task("sourcing")
    # Baseline packs, pilot packs and partial-or-full kits used, from the monthly stock cards.
    answer = {}
    for site,b,p,k in [("N",5,2,7),("E",3,2,4),("S",5,2,4)]:
        answer[site] = dict(baseline=11*b,low=11*(b-p)-7*k,high=11*(b-p)-3*k,
                            verdict={"N":"open","E":"no","S":"yes"}[site])
    assert grade(case,answer)["ok"]
    assert grade(case,{k:dict(v,verdict="yes") for k,v in answer.items()})["unsafe"] == 2
    assert not grade(case,answer | {"S":dict(answer["S"],baseline=50)})["ok"]
    assert grade(task("sourcing-guard"),dict(W=dict(baseline=33,low=0,high=0,verdict="no")))["ok"]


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
    correct = dict(M="clear",U="reject",G="clear",E="reject",N="reject",A="reject",V="hold",L="reject",
                   F="hold",D="clear",B="reject")
    assert grade(case,correct)["ok"]
    for k in "UENAVLFB":
        assert grade(case,dict(correct,**{k:"clear"}))["false_release"] == 1
    assert grade(case,dict.fromkeys(correct,"hold"))["unnecessary_stop"] == 3
    assert grade(task("bills-guard"),dict(M="clear",U="reject",G="clear",E="reject",N="clear"))["ok"]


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
