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
    user = send(invoke,tmp_path,doc,review,card=True)
    assert user["choices"]["picks"]==[1,2,3] and not user["choices"]["saved"]
    lines = user["lines"]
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


def test_extract_before_checking_rewrite_fit(invoke,tmp_path):
    parts = ["PRIVATE_保留已要求的核对表","PRIVATE_可另附每项承诺及证据的位置",
             "PRIVATE_起草前逐一核对承诺","PRIVATE_不要只说请再仔细些","PRIVATE_仅供背景"]
    doc = original("\n\n".join(parts))
    def pick(i,origin,category):
        f = dict(origin=origin,category=category,reason="PRIVATE_identify the speaker and direction")
        if origin in ("taught","shown"):
            f.update(fixed="PRIVATE_check the same decisions",ordinary="PRIVATE_read the summary",
                     outcome="PRIVATE_fewer missed commitments",harm="PRIVATE_extra reading time")
        return dict(quote=parts[i],kind="wording",filter=f)
    extra = pick(1,"shown","requirement")
    review = dict(invoke("bench article",doc)["source_review"]["review"],scope="scan",
        candidates=[pick(0,"task","requirement"),extra,pick(2,"taught","method"),
                    pick(3,"opposed","method"),pick(4,"background","workflow")])
    summary = send(invoke,tmp_path,doc,review,"--summary")
    s = summary["selection"]
    assert s["identified"]==["2","3"] and s["core"]==["3"] and s["separate"]==["2"]
    assert s["items"]["2"]["state"]=="separate" and "2" in summary["evidence_leads"]["picks"]
    assert summary["priorities"]["first"]==["3"] and not summary["preview_picks"]
    assert not summary["cold"]["assignments"] and not summary["prepare_picks"]
    assert summary["closed"]=={"task":["1"],"opposed":["4"],"background":["5"]}
    assert "2" in sum(summary["held"].values(),[])
    public = send(invoke,tmp_path,doc,review,card=True)
    assert dict(public["lines"])["Separate research"]=="2"
    private = send(invoke,tmp_path,doc,review,"--explain","--summary")
    assert private["explanations"]["2"]["filter"]["harm"]==extra["filter"]["harm"]
    assert private["lock"]==summary["lock"]
    review["candidates"]=[extra]
    extra["filter"]["category"]="workflow"
    only = send(invoke,tmp_path,doc,review,"--summary")
    assert not only["questions"] and not only["selection"]["core"] and only["selection"]["separate"]==["1"]
    assert "separate" in only["next"].lower() and not only["preview_picks"]
    extra["filter"].pop("harm")
    held = send(invoke,tmp_path,doc,review,"--summary")
    assert held["selection"]["identified"]==["1"] and not held["selection"]["separate"]
    assert held["closed"]=={"outside":["1"]}


def test_named_drafts_shared_designs_and_missing_slots(invoke,tmp_path):
    doc,review = scan(invoke)
    item = review["candidates"][0]
    review.update(scope="named",requested=["PRIVATE_retry","PRIVATE_logging","PRIVATE_retry"],
                  candidates=[item],relations=[])
    f = item["filter"]
    f["slots"]=[1,3]
    def read():
        return send(invoke,tmp_path,doc,review,"--summary")["selection"]
    draft = read()
    assert draft["requested"]["unanswered"]==[1,2,3] and not draft["items"]["1"]["answer"]
    assert draft["requested"]["status"]==["needs comparison","unassigned","needs comparison"]
    f["slots"]=[1,2,3]
    assert read()["requested"]["coverage"]=="incomplete"
    f["measure"]="PRIVATE_count recurring failures on the same service tickets"
    assert read()["requested"]["status"]==["check sharing"]*3
    f["slots"]=[1,3]
    outlined = read()
    assert outlined["requested"]["unanswered"]==[2]
    assert outlined["requested"]["status"]==["outline","unassigned","outline"]
    f["slots"]=[1,2,3]
    review["requested"][1]="PRIVATE_retry after a second failure"
    f["shared"]="PRIVATE_all three positions refer to this same operation and outcome"
    q = send(invoke,tmp_path,doc,review,"--summary")
    assert not q["selection"]["requested"]["unanswered"] and not q["preview_picks"]
    assert not q["prepare_picks"] and not q["cold"]["assignments"]
    assert not q["priorities"]["work"]
    assert f["shared"] in str(send(invoke,tmp_path,doc,review,"--explain",card=True))
    assert f["measure"] in str(send(invoke,tmp_path,doc,review,"--explain",card=True))
    f["measure"]=" "
    assert send(invoke,tmp_path,doc,review,fail=True)


def test_direct_request_order_and_unsupported_operations(invoke,tmp_path):
    doc,review = scan(invoke)
    first,second,other = review["candidates"][:3]
    review.update(scope="named",requested=["PRIVATE_log","PRIVATE_check","PRIVATE_separate session"],
                  candidates=[first,second,other],relations=[])
    for item,pos in zip(review["candidates"],[2,1,3]):
        item["filter"]["slots"]=[pos]
    other["filter"] = dict(origin="new",reason="PRIVATE_different actor",slots=[3])
    result = send(invoke,tmp_path,doc,review,"--summary")
    assert result["priorities"]["first"]==["2","1"]
    assert result["selection"]["requested"]["status"]==["needs comparison","needs comparison","mismatch"]
    assert result["selection"]["requested"]["unanswered"]==[1,2]
    assert result["selection"]["identified"]==["1","2"]
    other["filter"]["origin"]="unclear"
    current = send(invoke,tmp_path,doc,review,"--summary")["selection"]
    assert "3" in current["pending"] and 3 in current["requested"]["unanswered"]
    other["filter"]["shared"]="PRIVATE_unjustified"
    assert send(invoke,tmp_path,doc,review,fail=True)


def test_incompatible_execution_stays_off_the_rewrite_shortlist(invoke,tmp_path):
    doc,review = scan(invoke)
    review["candidates"][0]["kind"]="workflow"
    review["candidates"][1]["placement"]="system"
    review["candidates"][2]["kind"]="setting"
    info = send(invoke,tmp_path,doc,review,"--summary")
    s = info["selection"]
    assert not s["core"] and not s["runtime"] and s["pending"]==["1","2","3"]
    assert all(s["items"][k]["next"]=="verify execution change" for k in s["pending"])
    assert "execution change" in info["next"]


def test_preserve_distant_conditions_and_separate_a_proposed_population(invoke,tmp_path):
    condition = "PRIVATE_Only for revised commitments"
    proposed = "PRIVATE_every summary"
    extra = "PRIVATE_add a table linking each decision to its record"
    doc = original(condition+"\n\n"+"Context. "*85+"\n\n"+extra)
    note = dict(origin="taught",category="requirement",reason="PRIVATE_discretionary table",
                fixed="PRIVATE_check decisions",ordinary="PRIVATE_read the same records",
                outcome="PRIVATE_find wrong dates",harm="PRIVATE_longer review")
    item = dict(quote=extra,kind="wording",condition=proposed,condition_origin="Exploratory",
                source_condition=condition,filter=note)
    review = dict(invoke("bench article",doc)["source_review"]["review"],scope="scan",candidates=[item])
    summary = send(invoke,tmp_path,doc,review,"--summary")
    assert summary["selection"]["items"]["1"]["condition_origin"]=="Exploratory"
    private = send(invoke,tmp_path,doc,review,"--explain","--summary")["explanations"]["1"]
    assert any(condition in text for text in private["source_context"])
    for flags in ((),("--explain",)):
        lines = dict(send(invoke,tmp_path,doc,review,*flags,card=True)["lines"])
        assert "separately" in lines["Next step"]
        if flags:
            assert lines["Source condition"]==condition and lines["Proposed extrapolation"]==proposed
    item.update(condition=condition,condition_origin="Explicit")
    item.pop("source_condition")
    lines = dict(send(invoke,tmp_path,doc,review,"--explain",card=True)["lines"])
    assert lines["Source condition"]==condition and "Proposed extrapolation" not in lines


def test_named_outline_is_optional_and_cannot_advance_to_execution(invoke,tmp_path):
    doc,review = scan(invoke)
    item = review["candidates"][0]
    review.update(scope="named",requested=["PRIVATE_method"],candidates=[item],relations=[])
    f = item["filter"]
    f.update(slots=[1],measure="PRIVATE_reproduce the next failure on the same setup")
    info = send(invoke,tmp_path,doc,review,"--summary")
    assert "outline" in info["next"].lower() and info["selection"]["items"]["1"]["state"]=="outline"
    assert info["selection"]["core"]==["1"] and info["held"]["outline"]==["1"]
    assert not info["preview_picks"] and not info["prepare_picks"]
    card = dict(send(invoke,tmp_path,doc,review,card=True)["lines"])
    assert card["Core shortlist"]=="1" and "Before spending" not in card
    assert not any(label.startswith("Possible lead ") for label in card)
    assert dict(send(invoke,tmp_path,doc,review,"--explain",card=True)["lines"])["Proposed check"]==f["measure"]
    f.update(category="runtime",requires="PRIVATE_supported host")
    runtime = send(invoke,tmp_path,doc,review,"--summary")
    assert runtime["selection"]["runtime"]==["1"] and not runtime["selection"]["core"] and not runtime["preview_picks"]
    f["measure"]=f["outcome"]
    assert send(invoke,tmp_path,doc,review,fail=True)
    f.update(measure="PRIVATE_inspect",category="workflow")
    separate = send(invoke,tmp_path,doc,review,"--summary")
    assert separate["selection"]["separate"]==["1"] and not separate["selection"]["core"]
    assert separate["selection"]["requested"]["status"]==["outline"]
    assert "outline" in separate["next"] and "No comparison selected" not in separate["next"]
    assert not separate["cold"]["assignments"]
    f.pop("slots")
    review.pop("requested")
    review["scope"]="scan"
    assert send(invoke,tmp_path,doc,review,fail=True)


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
