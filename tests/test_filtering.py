"""Offline synthetic host decisions. No model, source acquisition or reference verdicts."""
import json

import pytest

from briefbench import research
from test_quality import invoke
from test_host_reading import original
from test_research import question


def send(invoke, tmp_path, doc, review, *flags, fail=False, card=False):
    path = tmp_path/"host.json"
    path.write_text(json.dumps(review,ensure_ascii=False),encoding="utf-8")
    result = invoke("test --evaluation" if card else "bench article",doc,"--review-file",str(path),*flags,fail=fail)
    if not fail and "--explain" not in flags:
        assert "PRIVATE_" not in json.dumps(result)
        assert result["approved"] is False and result["model_calls"]==0
    return result


def article(invoke):
    pieces = ["PRIVATE_给每位来访者一张表","PRIVATE_把每个日期改成星期几","PRIVATE_再对照闭馆表逐项修订","PRIVATE_交给前台"]
    doc = original("\n\n".join(pieces))
    packet = invoke("test --evaluation",doc)["source_review"]
    assert "filtering" in packet and "PRIVATE_" not in json.dumps(packet)
    note = dict(origin="shown",fixed="PRIVATE_correct schedule",ordinary="PRIVATE_check the dates directly",
                reason="PRIVATE_discretionary calendar cross-check",parts=[pieces[2]],
                check=dict(seek="PRIVATE_find holiday errors",flip="PRIVATE_direct verification catches all"))
    items = [dict(quote=pieces[0],kind="wording",filter=dict(origin="task",reason="PRIVATE_required delivery")),
             dict(quote=pieces[1],kind="workflow",filter=note),
             dict(quote=pieces[3],kind="other",filter=dict(origin="new",reason="PRIVATE_a handoff alone does not imply a second reader"))]
    return doc,dict(packet["review"],intent="PRIVATE_mixed use",candidates=items,shortlist=[2])


def finding():
    return dict(ref="PRIVATE_register",fact="PRIVATE_a changed entry",limit="PRIVATE_single site")


def test_the_same_host_can_identify_investigate_and_stop_without_manufacturing_a_study(invoke,tmp_path):
    doc,review = article(invoke)
    sealed = send(invoke,tmp_path,doc,review,"--seal")
    assert "evidence_leads" not in sealed and "priorities" not in sealed
    assert len(sealed["filtering"]["picks"]["2"]["spans"])==2
    review["initial"] = sealed["sealed"]
    peek = send(invoke,tmp_path,doc,review,"--summary")
    assert set(peek["closed"])=={"task","new"} and list(peek["questions"])==["2"]
    assert peek["priorities"]["first"]==["2"] and peek["agenda"][0]["action"]=="check the proposed evidence"
    assert not peek["cold"]["assignments"] and not peek["preview_picks"] and "2" in peek["evidence_leads"]["picks"]
    method = review["candidates"][1]["filter"]
    method.pop("check")
    method.update(finding=finding(),stop="PRIVATE_ordinary reminders cover the only reported loss")
    last = send(invoke,tmp_path,doc,review,"--save","--summary")
    assert not last["priorities"]["work"] and last["closed"]["stop"]==["2"] and not last["questions"]
    assert last["source_review"]["changes"]["filter_changes"]==[
        dict(before=2,after=2,was="check",now="stop",finding=True)]
    private = send(invoke,tmp_path,doc,review,"--explain",card=True)
    assert "PRIVATE_single site" in str(private) and "PRIVATE_correct schedule" in str(private)
    del method["stop"]
    pending = send(invoke,tmp_path,doc,review,"--summary")
    assert pending["held"]["workflow"]==["2"] and not pending["agenda"]


def test_uncertain_source_can_be_checked_and_revised_without_becoming_evidence(invoke,tmp_path):
    doc,review = article(invoke)
    method = review["candidates"][1]["filter"]
    method["origin"] = "unclear"
    sealed = send(invoke,tmp_path,doc,review,"--seal")
    review["initial"] = sealed["sealed"]
    q = send(invoke,tmp_path,doc,review,"--summary")
    assert q["agenda"][0]["action"]=="inspect source context"
    method["origin"] = "shown"
    method.pop("check")
    q = send(invoke,tmp_path,doc,review,"--summary")
    assert q["agenda"][0]["action"]=="compare ordinary work"
    assert q["source_review"]["changes"]["review_changes"]==[dict(before=2,after=2,fields=["filter contrast"])]
    assert not q["cold"]["assignments"]


@pytest.mark.parametrize("mutation",["extra","overlap","undeclared","mixed","finding","invent","obligation","priority",
                                      "duplicate","empty","study","opposites"])
def test_no_invented_support_or_shortcut_to_execution(invoke,tmp_path,mutation):
    doc,review = article(invoke)
    task,change,new = review["candidates"]
    f = change["filter"]
    match mutation:
        case "extra": f["parts"].append("PRIVATE_an unpublished step")
        case "overlap": f["parts"].append(change["quote"])
        case "undeclared": del review["intent"]
        case "mixed": task.pop("filter")
        case "finding": f["finding"] = finding()
        case "invent": new["evaluation"] = dict(role="effect")
        case "obligation": task["evaluation"] = dict(role="effect")
        case "priority": review["shortlist"] = [1]
        case "duplicate": review["shortlist"] = [2,2]
        case "empty": f["ordinary"] = " "
        case "study": change["panel"] = "calendar"
        case "opposites": f["stop"] = "stop"
    assert send(invoke,tmp_path,doc,review,"--seal",fail=True)


def test_open_method_is_a_bridge_to_the_existing_effect_path_not_a_funded_design(invoke,tmp_path):
    doc,item = question()
    host = invoke("bench article",doc)["source_review"]["review"]
    early = dict(quote=item["quote"],kind=item["kind"],condition=item["condition"],
                 filter=dict(origin="taught",fixed="PRIVATE_one correct answer",ordinary="PRIVATE_same opportunity",
                             reason="PRIVATE_question may resolve a missing rule"))
    review = dict(host,intent="PRIVATE_example",candidates=[early],shortlist=[1],
                  sections=[[1,1,"PRIVATE_effect to evaluate independently"]])
    sealed = send(invoke,tmp_path,doc,review,"--seal")
    review.update(initial=sealed["sealed"])
    early.update(item)
    value = early.pop("value")
    blocked = send(invoke,tmp_path,doc,review,"--summary")
    assert not blocked["cold"]["assignments"] and not blocked["preview_picks"]
    early["value"] = value
    later = send(invoke,tmp_path,doc,review)
    row = later["evaluation"]["claims"]["1"]
    assert row["research"]["value"]=="investigate" and row["cases"]
    assert later["source_review"]["changes"]["displaced"]==[1]
    assert row["admission"]["filter"]["stage"]=="design"
    early["filter"]["origin"] = "task"
    assert send(invoke,tmp_path,doc,review,fail=True)


def test_lookup_is_not_a_new_observation_and_can_discover_a_counterexample_in_another_language():
    ledger = dict(updates=dict(entries={
        "a":dict(stage="control",topic=["Delivery","闭馆"],note=["No gaps"],source="public"),
        "b":dict(stage="comparison",topic=["Other"],note=["Testing"],source="other")}))
    c = dict(instruction="method",evaluation={},filter=dict(origin="shown",fixed="dates",check=dict(seek="闭馆时间")))
    result = research.evidence_leads(ledger,[c])
    assert list(result["picks"]["1"])==["a"] and result["picks"]["1"]["a"]["stage"]=="control"
    assert "observed_frequency" not in result["picks"]["1"]["a"]
