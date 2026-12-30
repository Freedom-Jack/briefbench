"""Exercise blinded accounting on fabricated, disjoint tasks, never real readers."""
from pathlib import Path
import runpy

import pytest


kit = runpy.run_path(str(Path(__file__).resolve().parents[1]/"scripts"/"ordinary_review.py"))
pin = kit["pin"]


def rehearsal(errors=(),unknown=(),policy=(),*,diagnostic=True,missing=False):
    roster = {k:dict(source=pin(["src",k]),input=pin(k),family=pin(["group",k]),criterion=pin(["test",k]),
                     dimensions=[1,2,3,4,5,6],discoverable=int(k[1] in "NC"),
                     opportunities=["discover","exclude","compare","narrow"],tags=["nonengineering","short","mixed_or_empty"])
              for k in kit["SLOTS"]}
    if missing:
        for row in roster.values():
            row.update(dimensions=[1])
    versions = {v:pin(v) for v in ("ABF" if diagnostic else "AB")}
    unit = dict(calls=2,tokens=100,seconds=60,weekly=0.01,window=0.02,review_minutes=1)
    sealed = kit["freeze"](roster,versions,pin("common"),dict(per_answer=unit,total={k:v*22 for k,v in unit.items()}))
    votes,groups,pairs = {},{},{}
    for ticket,k,arm in sealed["key"]["tickets"]:
        outcome = "error" if arm+k in errors else "unknown" if arm+k in unknown else "pass"
        groups.setdefault(k,{})[arm] = ticket
        votes[ticket] = dict(evidence=pin(ticket),result=outcome,first=1 if outcome=="error" else None,cost=dict(unit),
            serious=False,rescued=False,policy_only=arm+k in policy,misses=0,unsupported=0,advanced=0,due=1,
            followed=dict(stop=1,reuse=0,checked=0,plan=0),unexpected=0,failures=0)
    for k,m in groups.items():
        for arm in m.keys()-{"B"}:
            sides = sorted([m[arm],m["B"]])
            passed = all(votes[t]["result"]=="pass" for t in sides)
            reading = arm=="F" and arm+k in errors and votes[m["B"]]["result"]=="pass"
            pairs[pin(sides)] = dict(evidence=pin(k),better="tie" if passed else None,reading="local" if reading else None)
    return dict(**sealed,votes=votes,pairs=pairs,overhead=dict(unit),known=True)


def test_distinct_claims_share_answers_and_account_for_overhead():
    data = rehearsal({"A1N","A2J","F1C","F2N"},{"A2D"})
    result = kit["assess"](**data)
    assert result["qualified"] and result["improved"] and result["diagnostic"]["supported"]
    assert result["cost"]["calls"]==42 and result["answers"]==20 and not result["approved"]
    assert result["main"]["counts"]=={"both pass":5,"corrected":2,"unresolved":1}
    assert result["main"]["quality"]=={"tie":5} and result["arms"]["B"]["followed"]==[8,8]
    assert result["diagnostic"]["B_scan"]["assigned"]==4
    data["known"]=False
    assert not kit["assess"](**data)["improved"]


def test_policy_ties_disagreements_and_missing_observations_do_not_buy_credit():
    a = kit["assess"](**rehearsal({"A1D","A2J"},policy={"A1D"},diagnostic=False))
    assert a["answers"]==16 and a["diagnostic"] is None and a["qualified"] and not a["improved"]
    b = kit["assess"](**rehearsal({"A1J","A2J","F1N"}))
    assert not b["improved"] and not b["diagnostic"]["supported"]
    c = kit["assess"](**rehearsal({"A1D","B1D","B2C"},{"B1C"}))
    assert c["main"]["counts"]["both fail"]==c["main"]["counts"]["regression"]==1
    assert not c["qualified"] and not kit["assess"](**rehearsal(missing=True))["qualified"]
    data = rehearsal()
    data["overhead"]["weekly"] = None
    d = kit["assess"](**data)
    assert d["cost"]["weekly"] is None and not d["budget_verified"]


@pytest.mark.parametrize("change",["ticket","limit","claim","serious","extra","overrun"])
def test_tampering_incomplete_or_unaccounted_work_stops_review(change):
    data = rehearsal()
    sample = next(iter(data["votes"].values()))
    if change=="ticket":
        data["votes"].popitem()
    if change=="limit":
        data["key"]["limits"]["total"]["calls"]+=1
    if change=="claim":
        sample["followed"]["checked"]=1
    if change=="serious":
        sample["serious"]=True
    if change=="extra":
        data["pairs"]["extra"]={}
    if change=="overrun":
        sample["cost"]["tokens"]+=1
    with pytest.raises(ValueError):
        kit["assess"](**data)
