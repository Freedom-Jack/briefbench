"""Counterexamples for the ordinary article route. No live host or reference answers."""
import pytest

from test_filtering import send, finding
from test_host_reading import original
from test_quality import invoke
from test_outcome_panel import design, write
from test_research import review_fixture


def scan(invoke):
    text = ["PRIVATE_only after two failures", "PRIVATE_check the assumption", "PRIVATE_use the log",
            "PRIVATE_offer a new session", "PRIVATE_ask for new logs", "PRIVATE_include a report"]
    doc = original("\n\n".join(text))
    packet = invoke("bench article",doc,"--summary")["source_review"]
    def item(index,category,**fields):
        note = dict(origin="shown",reason="PRIVATE_actor and conditions",category=category,
                    fixed="PRIVATE_diagnose the fault",ordinary="PRIVATE_follow the stack",**fields)
        return dict(quote=text[index],kind="wording",filter=note)
    picks = [item(1,"method",parts=[text[0]],outcome="PRIVATE_fewer repeat faults",harm="PRIVATE_delay"),
             item(2,"available",requires="PRIVATE_read permission",outcome="PRIVATE_better localization",harm="PRIVATE_stale log"),
             item(3,"runtime",requires="PRIVATE_supported with a self-contained brief",outcome="PRIVATE_focus",harm="PRIVATE_lost context"),
             item(4,"workflow"),item(5,"requirement")]
    return doc,dict(packet["review"],scope="scan",intent="PRIVATE_diagnosis under constraints",
        relations=[dict(kind="sequence",picks=[1,2],reason="PRIVATE_try these in order")],candidates=picks)


def test_relationships_and_product_boundary_survive_filtering(invoke,tmp_path):
    doc,review = scan(invoke)
    result = send(invoke,tmp_path,doc,review,"--summary")
    s = result["selection"]
    assert s["core"]==["1","2"] and s["runtime"]==["3"]
    assert result["closed"]["outside"]==["4","5"] and not result["preview_picks"]
    assert not result["cold"]["assignments"]
    assert s["items"]["2"]["category"]=="available"
    assert s["items"]["1"]["related"]==[2] and s["items"]["2"]["related"]==[1]
    private = send(invoke,tmp_path,doc,review,"--explain","--summary")
    assert private["source_intent"]==review["intent"]
    assert private["source_relations"]==review["relations"]
    assert result["lock"]==private["lock"]
    lines = send(invoke,tmp_path,doc,review,card=True)["lines"]
    assert lines[0]==["Core shortlist","1, 2"] and dict(lines)["Other passages · outside"]=="4, 5"
    assert "Candidate 4" not in dict(lines)
    details = send(invoke,tmp_path,doc,review,"--explain",card=True)["lines"]
    assert details[0][0]=="What the source teaches" and dict(details)["Question 4"]==review["candidates"][3]["quote"]
    review["relations"][0]["picks"]=[1,99]
    assert send(invoke,tmp_path,doc,review,fail=True)


def test_empty_scan_and_duplicate_named_slots(invoke,tmp_path):
    doc,review = scan(invoke)
    one = review["candidates"][0]
    one["filter"].pop("outcome")
    review.update(candidates=[],relations=[])
    assert send(invoke,tmp_path,doc,review,"--summary")["selection"]["core"]==[]
    review["scope"]="named"
    assert send(invoke,tmp_path,doc,review,fail=True)
    review.update(requested=["PRIVATE_method","PRIVATE_method"],candidates=[one])
    one["filter"].update(slots=[1],stop="PRIVATE_no incremental value",reopen="PRIVATE_new errors")
    missing = send(invoke,tmp_path,doc,review,"--summary")["selection"]["requested"]
    assert missing["unanswered"]==[1,2]
    one["filter"].update(slots=[1,2],outcome="PRIVATE_wrong fixes")
    done = send(invoke,tmp_path,doc,review,"--summary")["selection"]
    assert done["requested"]["answers"]==[["1"],["1"]] and not done["requested"]["unanswered"]
    assert not done["core"] and done["items"]["1"]["state"]=="stop"


def test_stop_is_bound_to_the_original_question(invoke,tmp_path):
    doc,review = scan(invoke)
    f = review["candidates"][0]["filter"]
    f["check"] = dict(seek="PRIVATE_check the next repair",flip="PRIVATE_stop on a different failure")
    review["initial"] = send(invoke,tmp_path,doc,review,"--seal")["sealed"]
    probe = f.pop("check")
    f.update(finding=finding(),stop="PRIVATE_already covered",reopen=probe["flip"])
    assert send(invoke,tmp_path,doc,review,fail=True)
    f["reopen"]="PRIVATE_new same-gate failures"
    q = send(invoke,tmp_path,doc,review,"--summary")
    assert q["closed"]["stop"]==["1"] and q["selection"]["core"]==["2"]
    f["ordinary"]="PRIVATE_changed comparison"
    assert send(invoke,tmp_path,doc,review,fail=True)


def test_context_is_private_and_a_counterexample_cannot_be_promoted(invoke,tmp_path):
    doc,review = scan(invoke)
    text="PRIVATE_Do not check this in routine work."
    doc=original(text)
    review=dict(invoke("bench article",doc)["source_review"]["review"],scope="scan",
                candidates=[dict(quote="check this",kind="wording",
                    filter=dict(origin="opposed",reason="PRIVATE_author rejects it"))])
    assert send(invoke,tmp_path,doc,review,"--summary")["closed"]["opposed"]==["1"]
    private = send(invoke,tmp_path,doc,review,"--explain")
    assert text in private["explanations"]["1"]["source_context"]
    review["candidates"][0]["evaluation"]=dict(role="effect",reason="unsupported")
    assert send(invoke,tmp_path,doc,review,fail=True)


def test_a_specific_reason_to_continue_can_be_a_reopening_condition(invoke,tmp_path):
    doc,review = scan(invoke)
    f = review["candidates"][0]["filter"]
    f.update(check=dict(seek="PRIVATE_count missed faults",flip="PRIVATE_verified missed faults",direction="continue"))
    review["initial"]=send(invoke,tmp_path,doc,review,"--seal")["sealed"]
    f.update(finding=finding(),stop="PRIVATE_saturated controls",reopen=f.pop("check")["flip"])
    assert send(invoke,tmp_path,doc,review,"--summary")["closed"]["stop"]==["1"]
    f["reopen"],f["stop"]=f["stop"],f["reopen"]
    assert send(invoke,tmp_path,doc,review,fail=True)


@pytest.mark.parametrize("index,change",[(1,{"requires":""}),(0,{"stop":"value alone"}),(0,{"category":"seven"})])
def test_no_unjustified_routes(invoke,tmp_path,index,change):
    doc,review = scan(invoke)
    review["candidates"][index]["filter"].update(change)
    assert send(invoke,tmp_path,doc,review,fail=True)


def test_changed_question_and_requested_list_have_separate_identities(invoke,tmp_path):
    doc,review = scan(invoke)
    a = review["candidates"][0]
    review.update(scope="named",requested=["PRIVATE_repeat fault"],candidates=[a],relations=[])
    f = a["filter"]
    f.update(slots=[1],check=dict(seek="PRIVATE_first failure",flip="PRIVATE_ordinary works"))
    review["initial"] = send(invoke,tmp_path,doc,review,"--seal")["sealed"]
    f.update(follows=[1],ordinary="PRIVATE_use another diagnostic",finding=finding())
    result = send(invoke,tmp_path,doc,review,"--summary")
    moves = result["source_review"]["changes"]
    assert moves["linked_questions"]==[dict(before=1,after=1)] and moves["displaced"]==[1]
    assert not result["selection"]["core"] and result["selection"]["pending"]==["1"]
    review["requested"][0]="PRIVATE_new goal"
    assert send(invoke,tmp_path,doc,review,fail=True)


def test_real_scoped_entry_requires_a_reviewed_contrast_before_pricing(invoke,tmp_path):
    doc,item,bank = design()
    item["filter"]=dict(origin="taught",reason="PRIVATE_recommended by author",category="method",
                        fixed="PRIVATE_count obligations",ordinary="PRIVATE_read the order")
    review=dict(invoke("bench article",doc)["source_review"]["review"],scope="scan",
                candidates=[item],intent="PRIVATE_check clauses")
    def run(*args,**options):
        return send(invoke,tmp_path,doc,review,"--bank",write(tmp_path/"bank.json",bank),*args,**options)
    ready = review_fixture(run,bank,item)
    assert ready["selection"]["core"]==["1"] and ready["selection"]["items"]["1"]["state"]=="ready for preview"
    bank["decisions"]["1"].pop("validation")
    assert not run("--save")["preview_picks"]
    for category in ("runtime","requirement","workflow"):
        item["filter"].update(category=category,requires="PRIVATE_extra budget")
        assert run("--save",fail=True)
