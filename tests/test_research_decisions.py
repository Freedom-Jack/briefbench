"""Offline counterexamples across the host, ordinary controls and retained products."""
import json
import os

import pytest

from briefbench import log, quality, work_records
from test_article_exchange import ALLOW, panel
from test_host_reading import submit
from test_outcome_panel import design, readings, write
from test_quality import invoke
from test_research import contrast_vote, question, review_fixture


def quality_design(*,specific=False):
    doc,item,bank = design()
    item["evaluation"].pop("minimum_wins")
    item["evaluation"].update(primary="quality",minimum_gains=2,minimum="one point",minimum_delta=1,
                              scale="points",measure="recoverable basis")
    tasks = bank["panels"]["amendments"]
    tasks["endpoints"] = {"recoverable basis":dict(primary="quality",checks=["quality/basis"]),
                          "recoverable contact":dict(primary="quality",checks=["quality/contact"])}
    for task in tasks["cases"]:
        task.update(quality={"basis":[True],"contact":[True]})
        task["alternative"].update(basis=True,contact=True)
        if specific:
            basis = basis_for(task["id"])
            task["quality"]["basis"]=[basis]
            task["alternative"]["basis"]=basis
    return doc,item,bank


def basis_for(name):
    return {"orders":["A","C"],"tally":["fees","travel"],"closed":["A","C"],"intact":["A","B"]}[name]


def inputs(invoke,tmp_path,doc,bank,*items):
    def send(*flags,**options):
        return submit(invoke,tmp_path,doc,list(items),"--bank",write(tmp_path/"bank.json",bank),*flags,
                      skipped={"1":"task context"},**options)
    return send


def observations(frozen,build):
    artifacts = {}
    for row in frozen["evaluation"]["claims"].values():
        for name,case in row["cases"].items():
            for side in ("ordinary","advice"):
                content = build(name,side)
                changes = {"result.txt":content} if isinstance(content,str) else {"result.json":json.dumps(content)}
                artifacts[case[side]] = dict(changes=changes)
    return dict(kind="supplied",lock=frozen["lock"],stopped=False,artifacts=artifacts,ratings={},returns={},
                costs={k:dict(calls=1,tokens=30,seconds=5) for k in artifacts})


def test_a_constant_extra_field_cannot_buy_or_recommend_quality(invoke,tmp_path):
    doc,item,bank = quality_design()
    run = inputs(invoke,tmp_path,doc,bank,item)
    held = run("--save")
    assert not held["preview_picks"]
    investment = held["evaluation"]["claims"]["1"]["research"]["investment"]
    assert investment["challenge"]["constant_gain"]==["orders","tally"]
    assert "constant" in investment["basis"].lower()
    bank["decisions"]={"1":dict(pin=investment["pin"],path="compare",reason="All products can be checked.")}
    failed = run("--save")
    assert "constant" in failed["evaluation"]["claims"]["1"]["research"]["investment"]["basis"].lower()
    assert not failed["preview_picks"]
    data = observations(failed,lambda name,side:dict(count=2,basis=True) if side=="advice" else dict(count=2))
    def assess(**kw):
        return run("--observations",write(tmp_path/"data.json",data),"--summary",**kw)
    result = assess()["results"]["1"]
    assert result["target_gains"]==2 and "constant" in result["measurement_limit"].lower()
    data["judgments"]={"1":dict(pin=result["review"]["pin"],recommendation="recommend",reason="Extra markers")}
    assert "frozen outcome" in assess(fail=True)


def test_reopen_exact_evidence_without_regrading_or_leaking_a_private_verdict(invoke,tmp_path):
    doc,item,bank = design()
    run = inputs(invoke,tmp_path,doc,bank,item)
    frozen=run("--save")
    observed=observations(frozen,lambda name,side:dict(count=2))
    report=run("--observations",write(tmp_path/"returns.json",observed),"--retain")["report"]
    reopened=run("--summary")
    assert reopened["lock"]==frozen["lock"] and "results" not in reopened
    record=reopened["retained"]["records"][report["evidence"]]
    assert record["claims"]["1"]["paired"]==4 and record["claims"]["1"]["target_quality_observed"] is False
    assert record["origin"]=="supplied work" and reopened["model_calls"]==0
    item["evaluation"]["outcome"]="a different outcome"
    assert not run("--summary").get("retained",{}).get("records")


@pytest.mark.parametrize("guards",[False,True])
def test_reopened_partial_work_keeps_target_quality_unknown(invoke,tmp_path,guards):
    doc,item,bank = quality_design(specific=True)
    run = inputs(invoke,tmp_path,doc,bank,item)
    frozen = run("--save")
    data = observations(frozen,lambda name,side:dict(count=2,basis=basis_for(name)))
    for case in frozen["evaluation"]["claims"]["1"]["cases"].values():
        if not guards or case["role"]=="target":
            for field in ("artifacts","costs"):
                del data[field][case["advice"]]
    data["stopped"]=True
    report = run("--observations",write(tmp_path/"partial.json",data),"--retain")["report"]
    summary = run("--summary")
    snapshot = summary["retained"]["records"][report["evidence"]]
    result = snapshot["claims"]["1"]
    assert snapshot["stopped"] and not result["complete"] and not result["target_quality_observed"]
    assert result["jobs"]==dict(ordinary=4,advice=2 if guards else 0)
    assert not result["target_observations"] and result["paired"]==(2 if guards else 0)
    assert summary["brief_increment"]=="unmeasured" and summary["adoption"]=="not adopted"
    card=run(card=True)
    assert "target quality unobserved" in dict(card["lines"])["Retained 1"]


def test_one_private_judgment_follows_the_actual_evidence(invoke,tmp_path):
    doc,item,bank = design()
    send = inputs(invoke,tmp_path,doc,bank,item)
    earlier = review_fixture(send,bank,item)
    decision = bank["decisions"]["1"]
    decision["expectation"] = "PRIVATE_Hunch: reversals could be mistaken for additional items."
    decision["examples"]["orders"]["forecast"] = "gain"
    frozen = send("--save")
    assert frozen["lock"]!=earlier["lock"]
    data = observations(frozen,lambda name,side:dict(count=2))
    def assess(**kwargs):
        return send("--summary","--observations",write(tmp_path/"data.json",data),**kwargs)
    first = assess()["results"]["1"]
    review = first["review"]
    assert review["ordinary"]=={"target":{"pass":2},"guard":{"pass":2}}
    assert review["forecasts"]["orders"]==dict(expected="gain",observed="tie",matched=False,delivery="both passed")
    assert set(review["choices"])=={"skip","conditional","recommend"}
    assert "recommendation" not in review
    note = dict(pin=review["pin"],recommendation="skip",reason="PRIVATE_The same revision was recovered either way.")
    data["judgments"] = {"1":note}
    final = assess()["results"]["1"]
    assert final["review"]["recommendation"]=="skip" and final["review"]["pin"]==review["pin"]
    assert all(first[k]==final[k] for k in first if k!="review")
    private = invoke("bench article",doc,"--review-file",str(tmp_path/"judgments.json"),
                     "--bank",str(tmp_path/"bank.json"),"--observations",str(tmp_path/"data.json"),"--explain")
    assert private["report"]["claims"]["1"]["conclusion"]["review"]["reason"]==note["reason"]
    assert private["explanations"]["1"]["submitted_decision"]["expectation"]==decision["expectation"]
    card = send("--observations",str(tmp_path/"data.json"),card=True)
    assert [v for k,v in card["lines"] if k=="Recommendation 1"]==[final["review"]["label"]]
    assert "Decision 1" not in dict(card["lines"])
    note["recommendation"]="recommend"
    assert "frozen outcome" in assess(fail=True)
    note["recommendation"]="skip"
    next(iter(data["costs"].values()))["seconds"]+=1
    assert "review pin" in assess(fail=True)
    home = log.data_dir(os.environ)
    snapshots = set(home.glob("work-evidence-*.json"))
    assert "review pin" in send("--observations",str(tmp_path/"data.json"),"--retain",fail=True)
    assert set(home.glob("work-evidence-*.json"))==snapshots
    data.pop("judgments")
    missing = frozen["evaluation"]["claims"]["1"]["cases"]["orders"]["advice"]
    data["artifacts"].pop(missing)
    data["costs"].pop(missing)
    pair = assess()["results"]["1"]["review"]["forecasts"]["orders"]
    assert pair["observed"] is None and pair["matched"] is None
    decision["expectation"]="A different prediction"
    assert send("--save")["lock"]!=frozen["lock"]


def test_another_worker_uses_the_same_review_without_native_execution(invoke,tmp_path):
    doc,item,bank = quality_design(specific=True)
    send = inputs(invoke,tmp_path,doc,bank,item)
    native = review_fixture(send,bank,item)
    worker = bank["supplied_worker"] = dict(agent="lab",version="2",model="small",effort="normal")
    initial = send("--save")
    assert initial["lock"]!=native["lock"] and not initial["preview_picks"]
    assert initial["evaluation"]["claims"]["1"]["research"]["investment"]["stale"]
    # Review the actual material again under the changed conditions.
    packet = send("--pick","1","--plan","--prepare")
    assert packet["before"] and packet["supplied_worker"]==initial["supplied_worker"]
    assert "only --plan --prepare" in send("--pick","1","--plan",fail=True)
    note = bank["decisions"]["1"]
    note.update(pin=packet["investment"]["pin"],expectation="A handoff may preserve the basis of the result.")
    for name in packet["contrasts"]:
        example = note["examples"][name]
        example.update(contrast=contrast_vote(packet,name,example["excerpt"]),forecast="gain")
    frozen = send("--save")
    assert not frozen["preview_picks"] and frozen["prepare_picks"]==["1"]
    data = observations(frozen,lambda name,side:dict(count=2,basis=basis_for(name))
                        if side=="advice" or name in ("closed","intact") else dict(count=2))
    def assess(**kwargs):
        return send("--summary","--observations",write(tmp_path/"observations.json",data),**kwargs)
    assert "Reported worker" in assess(fail=True)
    data["supplied_worker"] = worker
    result = assess()["results"]["1"]
    assert result["threshold_met"] and result["review"]["forecasts"]["orders"]["matched"]
    note = dict(pin=result["review"]["pin"],reason="Extra basis in two deliveries",recommendation="conditional")
    data["judgments"]={"1":note}
    assert "condition" in assess(fail=True)
    note["condition"]="When a reviewer needs the basis"
    assert assess()["results"]["1"]["review"]["recommendation"]=="conditional"
    card = send("--observations",str(tmp_path/"observations.json"),card=True)
    lines = dict(card["lines"])
    assert "--explain" in lines["Details"] and note["condition"] not in str(card)
    assert not lines.keys() & {"Batch","Full batch","Before spending","Next step","Cold estimate"}
    note.pop("condition")
    note["recommendation"]="recommend"
    assert assess()["results"]["1"]["review"]["recommendation"]=="recommend"


def test_one_generation_two_questions_and_a_displaced_fact(invoke,tmp_path):
    doc,item,bank = quality_design(specific=True)
    for task in bank["panels"]["amendments"]["cases"]:
        # A recoverable reference, distinct from the actual list of obligations.
        ref = {"orders":"B","tally":"tax","closed":"B","intact":"none"}[task["id"]]
        task["quality"]["contact"]=[ref]
        task["alternative"]["contact"]=ref
    other = item | dict(evaluation=item["evaluation"] | dict(measure="recoverable contact",outcome="recoverable contact details"))
    send = inputs(invoke,tmp_path,doc,bank,item,other)
    frozen = send("--save")
    assert frozen["evaluation"]["cold"]["assignments"]==8
    def compare(ordinary,advice):
        def product(name,side):
            ref = next(t["alternative"] for t in bank["panels"]["amendments"]["cases"] if t["id"]==name)
            return dict(count=2,**{key:ref[key] for key in (ordinary if side=="ordinary" else advice)})
        data = observations(frozen,product)
        return send("--observations",write(tmp_path/"results.json",data))["report"]
    result = compare({},dict(contact=True))
    assert result["cost"]["calls"]==8
    a,b = result["claims"].values()
    assert a["target_gains"]==0 and b["target_gains"]==2
    assert a["cases"]["orders"]["quality_delta"]==0 and b["cases"]["orders"]["quality_delta"]==1
    result = compare(dict(contact=True),dict(basis=True))
    a,b = result["claims"].values()
    assert a["target_gains"]==2 and b["target_gains"]==0
    assert not a["threshold_met"] and a["other_facts_lost"]>=2 and "other correct facts lost" in a["cautions"]
    assert b["cases"]["tally"]["quality_delta"]==-1


def test_improving_an_unrelated_mandatory_field_does_not_prove_the_named_gain(invoke,tmp_path):
    doc,item,bank = design()
    for task in bank["panels"]["amendments"]["cases"]:
        task["hard"]["signed"]=[True]
        task["alternative"]["signed"]=True
    send = inputs(invoke,tmp_path,doc,bank,item)
    review_fixture(send,bank,item)
    bank["decisions"]["1"]["examples"]["orders"]["forecast"] = "tie"
    frozen = send("--save")
    def compare(before,after):
        data = observations(frozen,lambda name,side:before if side=="ordinary" else after)
        return send("--observations",write(tmp_path/"results.json",data))["report"]["claims"]["1"]
    passed, unsigned = dict(count=2,signed=True), dict(count=2,signed=False)
    report = compare(unsigned,passed)
    assert report["correctness"]=={"win":4} and report["unrelated_wins"]==2
    assert report["target_gains"]==0 and report["threshold_met"] is False
    assert not report["cases"]["orders"]["addressed"]
    def prediction(result):
        return result["conclusion"]["review"]["forecasts"]["orders"]
    assert prediction(report)==dict(expected="tie",observed="tie",matched=True,delivery="win")
    loss = compare(passed,unsigned)
    assert prediction(loss)==dict(expected="tie",observed="tie",matched=True,delivery="loss")
    assert "review regression" in loss["cautions"] and not loss["threshold_met"]
    missed = compare(dict(count=1,signed=True),unsigned)
    assert prediction(missed)==dict(expected="tie",observed="gain",matched=False,delivery="both missed")
    assert missed["target_gains"]==0 and not missed["threshold_met"]


def test_missing_endpoint_is_not_a_fallback_to_total_and_an_impossible_threshold_is_free(invoke,tmp_path):
    doc,item,bank = quality_design()
    send = inputs(invoke,tmp_path,doc,bank,item)
    item["evaluation"]["minimum_delta"]=2
    held = send("--summary")
    assert not held["preview_picks"] and not held["cold"]["assignments"]
    assert held["questions"]["1"]["investment"]["attainable"]==0
    item["evaluation"]["minimum_delta"]=1
    del bank["panels"]["amendments"]["endpoints"]
    frozen = send("--save")
    data = observations(frozen,lambda name,side:{"count":2,"basis":True} if side=="advice" else {"count":2})
    claim = send("--observations",write(tmp_path/"results.json",data))["report"]["claims"]["1"]
    assert claim["target_gains"] is None and claim["threshold_met"] is None
    assert "missing evidence for the named endpoint" in claim["cautions"]


def test_ordinary_controls_saturate_only_the_named_measure(panel,tmp_path,monkeypatch):
    call,agents = panel
    doc,item,bank = quality_design(specific=True)
    src = write(tmp_path/"input.json",doc)
    first = call("article",src)["source_review"]["source"]
    review = write(tmp_path/"review.json",dict(source=first,candidates=[item],skipped={"1":"task"}))
    def send(*flags):
        return call("article",src,"--review-file",review,"--bank",write(tmp_path/"bank.json",bank),*flags)
    review_fixture(send,bank,item)
    monkeypatch.setenv("FAKE_INTERACTIVE","work-addressed")
    controls = ("--pick","1","--controls")
    plan = send(*controls,"--account")
    assert send(*controls,"--approve",plan["approval"],"--reviewed",*ALLOW)["state"]=="complete"
    # The contact field remains empty. An additional four attempts cannot improve basis.
    result = send("--pick","1","--account")
    assert result["state"]=="signal unreachable" and result["eligible_targets"]==[]
    assert not result.get("approval") and len(agents())==4
    stopped = send("--pick","1","--report")
    finding = stopped["study_report"]["claims"]["1"]["conclusion"]
    assert stopped["simulated"] and stopped["level"]=="simulation" and stopped["study_report"]["kind"]=="synthetic"
    assert "Treatment untested" in finding["action"]
    note = dict(pin=finding["review"]["pin"],recommendation="skip",reason="The original handoff already preserves the basis.")
    data = dict(batch=stopped["batch"],judgments={"1":note})
    final = send("--pick","1","--report","--observations",write(tmp_path/"judged.json",data))
    outcome = final["study_report"]["claims"]["1"]
    assert final["simulated"] and final["study_report"]["kind"]=="synthetic"
    assert outcome["conclusion"]["review"]["recommendation"]=="skip" and not outcome["compared"]
    assert final["state"]=="signal unreachable" and not final.get("approval") and len(agents())==4


def test_blind_opposite_preferences_need_distinct_tickets_for_the_same_products(invoke,tmp_path):
    doc,item,bank = design("blind")
    item["evaluation"].pop("minimum_wins")
    first,second = "clarity of the exception","clarity of the deadline"
    item["evaluation"].update(primary="quality",minimum_gains=2,minimum="two preferred products",measure=first)
    other = item | dict(evaluation=item["evaluation"] | dict(measure=second,outcome="a clearer deadline"))
    tasks = bank["panels"]["amendments"]
    tasks["endpoints"] = {s:dict(primary="quality",checks=["rubric"]) for s in (first,second)}
    for task in tasks["cases"]:
        task.update(lesser="It applies to both.",rubric="Both clauses and no extras\n"+first+"\n"+second)
    send = inputs(invoke,tmp_path,doc,bank,item,other)
    frozen = send("--save")
    data = observations(frozen,lambda name,side:"Clear names both" if side=="advice" else "Both apply")
    def report(*args):
        return send("--observations",write(tmp_path/"results.json",data),*args)["report"]
    path = tmp_path/"read.json"
    pending = report("--blind-output",str(path))
    packet = json.loads(path.read_bytes())
    assert pending["assignments"]==8 and pending["work_review"]["unique_products"]==8
    # Two distinct target readings per task, one common reading on each guard.
    assert len(packet)==48
    votes = data["work_reviews"] = readings(packet)
    for ticket,pair in packet.items():
        if pair["rubric"].endswith("\nCriterion\n"+second) and "Clear names both" in pair.values():
            votes[ticket]["better"]="left" if pair["left"]=="Both apply" else "right"
    result = report()
    assert result["claims"]["1"]["target_gains"]==2
    assert result["claims"]["2"]["target_gains"]==0
    assert result["claims"]["2"]["cases"]["orders"]["quality"]=="slight loss"


def test_blind_unrelated_failure_preserves_only_the_delivery_win(invoke,tmp_path):
    doc,item,bank = design("blind")
    for task in bank["panels"]["amendments"]["cases"]:
        task["rubric"] += "\nRequire a valid signature."
    send = inputs(invoke,tmp_path,doc,bank,item)
    frozen = send("--save")
    data = observations(frozen,lambda name,side:"Both apply" if side=="advice" else "Both apply, one invalid signature")
    path = tmp_path/"read.json"
    send("--observations",write(tmp_path/"results.json",data),"--blind-output",str(path))
    packet = json.loads(path.read_bytes())
    votes = data["work_reviews"] = readings(packet)
    for ticket,pair in packet.items():
        for side in ("left","right"):
            if "Criterion\n" in pair["rubric"] and pair[side]=="Both apply, one invalid signature":
                votes[ticket][side]="other failure"
    claim = send("--observations",write(tmp_path/"results.json",data))["report"]["claims"]["1"]
    assert claim["target_gains"]==0 and claim["unrelated_wins"]==2


def test_embedded_phrase_in_a_qualified_clause_is_not_a_standalone_check(invoke,tmp_path):
    doc,item,bank = design("blind")
    send = inputs(invoke,tmp_path,doc,bank,item)
    for task in bank["panels"]["amendments"]["cases"]:
        task["rubric"]="Except for incoming orders, "+item["evaluation"]["measure"]
    result = send("--summary")
    assert not result["preview_picks"] and not result["cold"]["assignments"]


def test_saved_work_can_suggest_a_method_before_any_cases_and_a_recheck_after_repair(invoke,tmp_path):
    doc,item,bank = quality_design()
    send = inputs(invoke,tmp_path,doc,bank,item)
    frozen = send("--save")
    data = observations(frozen,lambda name,side:dict(count=2))
    pin = send("--observations",write(tmp_path/"results.json",data),"--retain")["report"]["evidence"]
    edition = frozen["evaluation"]["panels"]["amendments"]["pin"]
    detached = {k:v for k,v in item.items() if k!="panel"}
    gap = submit(invoke,tmp_path,doc,[detached],"--save",skipped={"1":"task context"})
    leads = gap["resources"]["private_work"]
    assert not gap["preview_picks"] and not leads["products"]
    assert leads["questions"]["1"]["methods"]==[edition]
    assert leads["questions"]["1"]["related"]==[pin]
    assert leads["library"][pin]["ordinary"]=={"pass":4}
    bank = dict(editions=[],repair=gap["lock"],panels={"amendments":edition},
                bindings={"1":dict(panel="amendments",fit="same amendment task",limit="no observed downstream use")})
    rebound = inputs(invoke,tmp_path,doc,bank,detached)
    saved = rebound("--save")
    assert saved["priorities"]["work"][0]["suggested_rechecks"]==[pin]
    assert saved["evaluation"]["claims"]["1"]["research"]["question"]==gap["evaluation"]["claims"]["1"]["research"]["question"]
    report = rebound("--regrade",pin)["report"]
    assert report["reuse"]["regraded_products"]==8 and report["reuse"]["incremental_model_calls"]==0
    assert not report["claims"]["1"]["threshold_met"]


def test_cross_version_lead_and_ambiguous_match_are_not_control_credit():
    old = {"job":dict(input="old",delivery="identical")}
    current = {"a":dict(input="new",delivery="identical")}
    assert list(work_records.match(current,old))==[("a","job","delivery")]
    assert not list(work_records.match(current,{"job":dict(input="old")}))
    assert not list(work_records.match(current,{"job":dict(input="old",delivery="other")}))
    duplicate = current | {"b":current["a"]}
    assert all(v is None for _,v,_ in work_records.match(duplicate,old))
    different_worker = {"job":dict(input="new",delivery="changed")}
    assert list(work_records.match(current,different_worker))==[("a",None,"input")]
    exact = {"kept":current["a"]}
    assert list(work_records.match(current,old | exact))==[("a",None,"input")]
    assert list(work_records.match(current,{"legacy":dict(input="new")}))==[("a","legacy","input")]


def test_bad_repair_cannot_cancel_a_sibling_or_bypass_the_shared_lock(invoke,tmp_path):
    doc,item,bank = design()
    item.pop("panel")
    effect = "The method also saves review time"
    doc["text"] += "\n\n"+effect+"."
    bad = item | dict(quote=effect,evaluation=item["evaluation"] | dict(outcome="less rework"))
    gap = submit(invoke,tmp_path,doc,[item,bad],"--save",skipped={"1":"task context"})
    bank.update(repair=gap["lock"],bindings={k:dict(panel="amendments",fit="same outcome",limit="no real usage")
                                             for k in ("1","2")})
    send = inputs(invoke,tmp_path,doc,bank,item,bad)
    ready = review_fixture(send,bank,item)
    assert ready["preview_picks"]==["1"] and ready["evaluation"]["cold"]["assignments"]==8
    failed = ready["evaluation"]["claims"]["2"]
    assert not failed.get("cases") and "Pick 2" in failed["research"]["binding_error"]
    assert ready["evaluation"]["repair"]["changes"]["2"]["after"]
    bank["repair"]="0"*64
    assert "Missing saved gap" in submit(invoke,tmp_path,doc,[item,bad],"--bank",write(tmp_path/"bad.json",bank),
                                       skipped={"1":"task context"},fail=True)


def test_hypothetical_signal_changes_what_to_investigate_but_never_establishes_demand(invoke,tmp_path):
    doc,item = question()
    item["evaluation"].pop("minimum_wins",None)
    item["evaluation"].update(primary="use",scale="minutes",direction="less",minimum_delta=1,minimum_gains=2,
        measure="minutes until accepted delivery",minimum="one minute each",signal="unresolved eligibility at intake")
    cost = item["value"]["sensitivity"] = dict(unit="minutes",benefit=7,penalty=3,overhead=1,low=.1,high=.2,
                                              screen=dict(hit=.8,false_alarm=.05,inspection=.1))
    def judge():
        return submit(invoke,tmp_path,doc,[item])
    result = judge()
    research = result["evaluation"]["claims"]["1"]["research"]
    assert research["rule"]=="check signal" and research["observed_frequency"] is None
    assert not result["preview_picks"] and not result["evaluation"]["cold"]["assignments"]
    lo,hi = research["sensitivity"]["screen"]["bounds"]
    assert lo["net"]["targeted"]==pytest.approx(.2) and lo["net"]["always"]<0
    assert hi["missed"]==pytest.approx(.04) and hi["misfire"]==pytest.approx(.04)
    cost["screen"]["inspection"]=2
    assert judge()["evaluation"]["claims"]["1"]["research"]["value"]=="deprioritize"
    cost["screen"]["hit"]=1.1
    assert "signal" in submit(invoke,tmp_path,doc,[item],fail=True)


def test_changed_population_and_signal_cannot_silently_replace_the_initial_question(invoke,tmp_path):
    doc,item = question()
    first = submit(invoke,tmp_path,doc,[item],"--save")
    review = json.loads((tmp_path/"judgments.json").read_bytes())
    review["initial"] = first["revision"]
    review["candidates"][0]["evaluation"].update(population="retrospectively selected errors",signal="answer was wrong")
    after = invoke("bench article",doc,"--review-file",write(tmp_path/"new.json",review),"--summary")
    delta = after["source_review"]["changes"]
    assert delta["displaced"]==delta["added"]==[1] and not delta["retained"]
    assert delta["review_changes"]==[dict(before=1,after=1,fields=["population","signal"])]


def test_one_second_look_keeps_an_unexamined_method_and_bulk_omissions_visible(invoke,tmp_path):
    parts = ["Sort specimens by collection date","The labels are handwritten","Seal each tray",
             "Return the key","Set damaged trays aside","Record a handover"]
    doc = dict(url="https://example.invalid/catalog",text="\n\n".join(parts))
    items = [dict(quote=quote,kind="wording",evaluation=dict(role=role,reason="PRIVATE_note"))
             for quote,role in zip(parts,("method","input"))]
    skipped = {str(i):"PRIVATE_group" for i in range(3,7)}
    sealed = submit(invoke,tmp_path,doc,items,"--seal",skipped=skipped)
    saved = submit(invoke,tmp_path,doc,items,"--save","--summary",skipped=skipped)
    look = saved["second_look"]
    assert sealed["second_look"]==look
    assert look["suggested"] and not look["questions"] and not saved["cold"]["assignments"]
    assert look["actions"]["method"]["inspect"]==[dict(pick="1",span=[0,len(parts[0])])]
    assert look["actions"]["input"]["total"]==1 and look["omitted"]==4
    group, = look["inspect_omissions"]
    assert group["count"]==4 and [doc["text"][a:b] for a,b in group["spans"]]==[parts[2],parts[3],parts[5]]
    review = json.loads((tmp_path/"judgments.json").read_bytes())
    review["initial"] = sealed["sealed"]
    again = invoke("bench article",doc,"--review-file",write(tmp_path/"again.json",review),"--summary")
    assert not again["second_look"]["suggested"] and not again["preview_picks"]


def test_preparation_offers_a_private_open_response_without_changing_or_approving_the_comparison(invoke,tmp_path):
    doc,item,bank = design()
    send = inputs(invoke,tmp_path,doc,bank,item)
    frozen = send("--save")
    packet = send("--pick","1","--plan","--prepare")
    audit = packet["arm_review"]
    assert audit["shared_field_names"] and audit["wording"]=="verbatim" and not packet.get("approval")
    assert packet["lock"]==frozen["lock"] and "PRIVATE_" not in json.dumps(audit)
    home = log.data_dir(os.environ)
    pair = packet["materials"]["tasks"]["orders"]
    ordinary,advice = [quality.load(home,"material",pair[side]["packet"]) for side in ("ordinary","advice")]
    assert ordinary["files"]==advice["files"] and set(ordinary)==set(advice)=={"request","files"}
    readme = ordinary["files"]["README.md"]
    assert "Use only the task information" not in readme and "network" in readme and "outside" in readme
    assert '"count"' in ordinary["request"] and item["quote"] not in ordinary["request"]
    assert item["quote"] in advice["request"]
    record = quality.load(home,"response-draft",audit["response_draft"])
    original = bank["panels"]["amendments"]
    assert quality.load(home,"work-panel",record["source"])["panel"]==original
    assert record["question"]==frozen["evaluation"]["claims"]["1"]["research"]["question"]
    draft = record["panel"]
    assert draft["mode"]=="blind" and draft["version"]!=original["version"]
    for new,old in zip(draft["cases"],original["cases"],strict=True):
        assert new==dict(id=old["id"],role=old["role"],risk=old["risk"],prompt=old["prompt"],
                         rubric="",alternative="",imitation="")
    bank["panels"]["amendments"]=draft
    error = submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"draft.json",bank),fail=True,skipped={"1":"work"})
    assert "rubric" in error
    # Synthetic calibration inputs only. This exercises preparation, not reviewer independence.
    for task in draft["cases"]:
        task.update(rubric=item["evaluation"]["measure"]+"\nCount only the active items.",
                    alternative="There are two active items.",imitation="There is only one active item.")
    revised = send("--save")
    assert revised["lock"]!=frozen["lock"] and revised["evaluation"]["cold"]["assignments"]==8
    other = send("--pick","1","--plan","--prepare")
    assert not other["arm_review"]["shared_field_names"] and "response_draft" not in other["arm_review"]
    raw = quality.load(home,"material",other["materials"]["tasks"]["orders"]["ordinary"]["packet"])
    assert raw["request"].startswith(original["cases"][0]["prompt"]) and '"count"' not in raw["request"]
    assert "rubric" not in str(raw) and not other.get("approval")
