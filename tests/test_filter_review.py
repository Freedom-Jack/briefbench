"""Separate acceptance harness. The reader does not have the reference decisions."""
import copy
import json
from pathlib import Path
import runpy

import pytest

from test_filtering import article, send, finding
from test_quality import invoke


audit = runpy.run_path(str(Path(__file__).resolve().parents[1]/"scripts"/"filter_review.py"))
bundle = audit["bundle"]


def test_blind_archive_from_two_real_cli_outputs_keeps_misses_and_dropped_picks(invoke,tmp_path):
    doc,review = article(invoke)
    first = send(invoke,tmp_path,doc,review,"--seal")
    review["initial"] = first["sealed"]
    method = review["candidates"][1]["filter"]
    method.pop("check")
    method.update(stop="PRIVATE_archive already settles this",finding=finding())
    last = send(invoke,tmp_path,doc,review,"--summary")
    roster = {"D01":doc["url"],"D02":"https://example.invalid/b"}
    inputs = dict(D01=(doc,first,last),D02=None)
    report = bundle(roster,inputs,"f"*64)
    assert report["missing"]==["D02"] and "PRIVATE_" not in json.dumps(report)
    row = report["articles"]["D01"]
    assert row["first"]["picks"]["2"]["stage"]=="check" and row["final"]["picks"]["2"]["finding"]
    assert sorted(row["closed"])==["1","2","3"] and not row["open"] and not row["preview_picks"]
    assert set(report["articles"])==set(roster)
    assert not ({"score","correct","passed"} & report.keys())
    for bad in ({"D01":inputs["D01"]},dict(inputs,extra=None)):
        with pytest.raises(ValueError):
            bundle(roster,bad,"f"*64)
    other = dict(doc,url=roster["D02"])
    twin = dict(review,source=invoke("bench article",other)["source_review"]["source"])
    twin.pop("initial")
    method.pop("finding")
    duplicate = send(invoke,tmp_path,other,twin,"--seal")
    twin["initial"] = duplicate["sealed"]
    again = send(invoke,tmp_path,other,twin,"--summary")
    with pytest.raises(ValueError):
        bundle(roster,dict(inputs,D02=(other,duplicate,again)),"f"*64)


def test_a_seal_is_not_a_blank_cheque_for_a_different_source_or_an_injected_string(invoke,tmp_path):
    doc,review = article(invoke)
    first = send(invoke,tmp_path,doc,review,"--seal")
    last = send(invoke,tmp_path,doc,dict(review,initial=first["sealed"]),"--summary")
    roster = {"P17":doc["url"]}
    for issue in ("link","text","first","funded","private","slot","offset","lost","duplicate","unread","cost","promotion"):
        source,before,after = copy.deepcopy((doc,first,last))
        pick = before["filtering"]["picks"]["2"]
        match issue:
            case "link": after["source_review"]["initial"] = "0"*64
            case "text": source["text"] += "!"
            case "first": pick["finding"] = True
            case "funded": after["approved"] = True
            case "private": pick["stage"] = "PRIVATE_context"
            case "slot": before["filtering"]["shortlist"] = ["1"]
            case "offset": pick["spans"] = [[-1,10]]
            case "lost": after["closed"].pop("task")
            case "duplicate": after["closed"]["extra"] = ["2"]
            case "unread": after["source_review"]["unassigned"] = [[2,10]]
            case "cost": before["model_calls"] = 1
            case "promotion": after["preview_picks"] = ["1"]
        with pytest.raises(ValueError):
            bundle(roster,dict(P17=(source,before,after)),"a"*64)


def test_no_candidate_is_a_returned_decision_not_an_absent_article(invoke,tmp_path):
    doc,_ = article(invoke)
    first = invoke("bench article",doc)["source_review"]["review"]
    first.update(intent="PRIVATE_material only",sections=[[1,4,"PRIVATE_one request"]])
    seal = send(invoke,tmp_path,doc,first,"--seal")
    last = send(invoke,tmp_path,doc,dict(first,initial=seal["sealed"]),"--summary")
    row = audit["capture"](doc["url"],doc,seal,last)
    assert row["first"]["picks"]==row["final"]["picks"]=={} and not row["open"]


def test_blind_return_distinguishes_a_gap_from_a_finding_or_dismissal(invoke,tmp_path):
    doc,review = article(invoke)
    method = review["candidates"][1]["filter"]
    method.pop("check")
    method["gap"] = dict(kind="authority",resume="PRIVATE_permission for records")
    first = send(invoke,tmp_path,doc,review,"--seal")
    last = send(invoke,tmp_path,doc,dict(review,initial=first["sealed"]),"--summary")
    row = audit["capture"](doc["url"],doc,first,last)
    pick = row["first"]["picks"]["2"]
    assert row["held"]==["2"] and pick["gap"]=="authority" and not pick["finding"]
    assert "PRIVATE_" not in json.dumps(row)
    misreported = copy.deepcopy(last)
    misreported["closed"]["stop"] = misreported["held"].pop("workflow")
    with pytest.raises(ValueError):
        audit["capture"](doc["url"],doc,first,misreported)
    raw = first["filtering"]["picks"]["2"]
    for bad in [dict(raw,gap="PRIVATE_untrusted"),dict(raw,stage="stop"),dict(raw,origin="task",stage="task"),
                {k:v for k,v in raw.items() if k!="gap"}]:
        first["filtering"]["picks"]["2"] = bad
        with pytest.raises(ValueError):
            audit["capture"](doc["url"],doc,first,last)
