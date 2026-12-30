"""Counterexamples to a value recommendation and a simulated native article, end to end."""
import json
import os

import pytest
from briefbench import log,quality

from test_quality import invoke
from test_host_reading import complete, effect, original, submit
from test_article_exchange import panel, BASE, ALLOW, SOURCES, SIDE


def worth(**changes):
    return dict(ground=dict(work="owner-feedback",link="Unresolved decisions can change the result.",
                            against="The missing facts may already be available."),opportunity="plausible",if_yes="apply to missing rules",
                if_no="keep ordinary wording",reason="PRIVATE_A recurring decision has failed") | changes


def question(**changes):
    doc = original("For ambiguous requests, ask about eligibility. This prevents missing decisions.")
    item = complete(effect("ask about eligibility","prevents missing decisions",kind="clarification",
                    condition="For ambiguous requests",effect="missing-decisions",value=worth(**changes)))
    return doc,item


@pytest.mark.parametrize("change,decision", [
    ({},"investigate"), (dict(stakes="small"),"investigate"), (dict(frequency="rare"),"investigate"),
    (dict(opportunity="saturated"),"review"), (dict(if_yes="keep ordinary wording"),"leave out"),
    (dict(frequency="rare",stakes="severe"),"investigate"),(dict(opportunity="unknown"),"review")])
def test_value_changes_without_changing_the_panel(invoke,tmp_path,change,decision):
    doc,item = question(**change)
    plan = submit(invoke,tmp_path,doc,[item])["evaluation"]
    row = plan["claims"]["1"]
    assert row["research"]["value"]==decision
    if decision not in ("investigate","review"):
        assert not plan["cold"]["assignments"]
    item.pop("effect")
    other = submit(invoke,tmp_path,doc,[item])["evaluation"]["claims"]["1"]
    assert other["research"]["value"]==decision and other["research"]["blockers"] and "cases" not in other


def test_host_gaps_proxy_and_impossible_success_floor_do_not_start_work(invoke,tmp_path):
    doc,item = question()
    def check():
        plan = submit(invoke,tmp_path,doc,[item])["evaluation"]
        assert plan["cold"]["assignments"]==0
        return plan["claims"]["1"]["research"]["blockers"]
    doc["text"] += " Also compare several alternatives."
    assert "unassigned passage" in check()
    doc["text"] = doc["text"].split(" Also")[0]
    item["evaluation"]["ordinary"] = "The control must not ask questions"
    assert "weakened ordinary arm" in check()
    item["evaluation"].update(ordinary="same request",measure="number of comments")
    assert "action or format used as outcome" in check()
    item["evaluation"].update(measure="successful outcomes",minimum="twenty additional resolutions")
    assert "20 required" in str(check())
    item["evaluation"]["minimum_wins"]=1
    assert "disagree" in submit(invoke,tmp_path,doc,[item],fail=True)
    del item["evaluation"]["minimum_wins"]
    doc["text"] = doc["text"].replace("This prevents","This never prevents")
    assert "check negated consequence" in check()


def test_reuse_requires_scope_and_keeps_every_generation_separate(invoke,tmp_path):
    def link(gap):
        return dict(fit="same",gap=gap,reason="PRIVATE_claim review")
    doc,item = question(history={"F01":link("controls"),"F13":link("controls"),"X01":link("confounded"),"F08":link("confounded")})
    data = submit(invoke,tmp_path,doc,[item],"--save")
    r = data["evaluation"]["claims"]["1"]["research"]
    assert r["comparisons"].count("sample-verification")==1
    assert r["history"]["X01"]["counts"]["treatment_pass"]==[4,6]
    assert r["history"]["X01"]["stage"]=="hold" and r["history"]["F08"]["stage"]=="comparison"
    assert r["history"]["F08"]["treatment_ran"] is False
    card = invoke("test X01")
    assert card["saved_questions"][0]["lock"]==data["lock"] and "PRIVATE_" not in json.dumps(card)
    plain = invoke("test --evaluation",doc,"--review-file",str(tmp_path/"judgments.json"),"--explain")
    assert plain["lock"]==data["lock"] and plain["explanations"]["1"]["host_reason"]=="PRIVATE_REASON"
    item["value"]["history"] = {"F01":link("answered")}
    assert "cannot settle" in submit(invoke,tmp_path,doc,[item],fail=True)
    item["value"]["history"] = {"B04":link("answered")}
    assert "cannot settle" in submit(invoke,tmp_path,doc,[item],fail=True)
    doc.update(url="https://code.claude.com/docs/en/best-practices",text="For short repairs, record the command it ran and its output. This prevents incomplete repairs.")
    item = complete(effect("record the command it ran and its output","prevents incomplete repairs",
                    instruction="Show the command you ran and its output.",condition="For short repairs",value=worth()))
    item["evaluation"]["population"]="Four repairs on one short-output template"
    for gap,action in [("rescore","reuse first"),("answered","reuse")]:
        item["value"]["history"] = {"N16":link(gap)|dict(goal="repair")}
        plan = submit(invoke,tmp_path,doc,[item])["evaluation"]
        assert plan["claims"]["1"]["research"]["value"]==action and not plan["cold"]["assignments"]
    # One manual "same" link must not close unrelated questions from the same article.
    for other in (item | dict(instruction="Drop the instructions and stop work."),
                  item | dict(evaluation=item["evaluation"] | dict(population="long multi-project repairs")),
                  item | dict(quote="record",effect="verification-evidence")):
        assert "cannot settle" in submit(invoke,tmp_path,doc,[other],fail=True)
    item["value"]["history"]["N16"]["goal"] = []
    assert "scope" in submit(invoke,tmp_path,doc,[item],fail=True)


def test_card_can_document_a_mismatch_but_never_supply_a_result(invoke,tmp_path):
    doc,item = question()
    key = "ask-questions-first"
    item["quote"] = "ask questions first"
    doc["text"] = doc["text"].replace("ask about eligibility",item["quote"])
    assert key in submit(invoke,tmp_path,doc,[item],"--summary")["questions"]["1"]["look_up"]
    note = dict(fit="component",gap="different outcome",reason="An earlier topic has no matching acceptance test.")
    item["value"]["history"] = {key:note}
    saved = submit(invoke,tmp_path,doc,[item],"--save")
    r = saved["evaluation"]["claims"]["1"]["research"]
    assert r["history"][key]["stage"]=="search lead only" and r["value"]=="investigate"
    assert key in submit(invoke,tmp_path,doc,[item],"--summary")["questions"]["1"]["history"]
    note["fit"]="same"
    assert "registered evidence" in submit(invoke,tmp_path,doc,[item],fail=True)
    note["gap"]="answered"
    assert "registered evidence" in submit(invoke,tmp_path,doc,[item],fail=True)


def test_unverified_outcomes_do_not_earn_gains_and_all_costs_count(invoke,tmp_path):
    doc,item = question()
    data = submit(invoke,tmp_path,doc,[item],"--save")
    row = data["evaluation"]["claims"]["1"]
    jobs = {c[s]:"pass" if s=="advice" else "fail" for c in row["cases"].values() for s in ("ordinary","advice")}
    costs = {k:dict(calls=1,tokens=100,seconds=1) for k in jobs}
    obs = dict(lock=data["lock"],kind="supplied",stopped=False,returns=jobs,ratings={},costs=costs)
    path = tmp_path/"obs.json"
    def check():
        path.write_text(json.dumps(obs),encoding="utf8")
        return submit(invoke,tmp_path,doc,[item],"--observations",str(path))["report"]
    report = check()
    assert report["missing_artifacts"]==jobs and not report["claims"]["1"]["complete"]
    assert report["claims"]["1"]["target_gains"] is None and report["cost"]["tokens"]==1600
    obs["kind"]="synthetic"
    obs["burden"]={k:dict(source="simulation",wait=5,review=2,correction=1,
                          result="accepted" if v=="pass" else "error") for k,v in jobs.items()}
    first = next(iter(row["cases"].values()))["advice"]
    obs["returns"][first]="fail"
    obs["burden"][first]["result"]="unsafe acceptance"
    result = check()["claims"]["1"]
    assert result["blocked_by_harm"] and result["threshold_met"] is False
    assert result["burden"]["advice"]["tokens_per_correct"]==pytest.approx(800/7)
    assert result["burden"]["advice"]["seconds_per_accepted"]==pytest.approx(64/7)


def contrast_vote(packet,name,request):
    """Read the synthetic order products without consulting a candidate's answer key."""
    ticket=packet["contrasts"][name]
    contrast=quality.load(log.data_dir(os.environ),"contrast",ticket)
    assert set(contrast)-{"rubric"}=={"request","measure","check","products"}
    assert request.startswith(contrast["request"].splitlines()[0]) and contrast["measure"] not in request
    assert ticket==packet["contrast_checks"][name][contrast["check"]]
    a,b=contrast["products"]
    if "rubric" in contrast:
        assert contrast["rubric"] not in request and a not in request and b not in request
        winner=[a,b].index("The first and last clauses apply.")
    elif contrast["check"]=="quality/basis":
        assert {k:v for k,v in a.items() if k!="basis"}=={k:v for k,v in b.items() if k!="basis"}
        assert ("basis" in a)!=("basis" in b)
        winner=0 if "basis" in a else 1
    else:
        assert a.keys()==b.keys() and a["count"]!=b["count"]
        assert (a["count"] in (2,"two"))!=(b["count"] in (2,"two"))
        winner=0 if a["count"] in (2,"two") else 1
    return dict(ticket=ticket,better=("first","second")[winner])


def review_fixture(run,bank,item,also=()):
    """Synthetic host input for scheduler fixtures. No evidence of real-world suitability."""
    bank.pop("decisions",None)
    held = run("--save")
    assert held["prepare_picks"]==["1",*also] and not held["preview_picks"]
    packet = run("--pick","1","--plan","--prepare")
    assert not packet["materials"]["unavailable"] and "approval" not in packet
    examples = {}
    for name,task in packet["materials"]["tasks"].items():
        original = quality.load(log.data_dir(os.environ),"material",task["ordinary"]["packet"])
        examples[name] = dict(excerpt=original["request"].strip().splitlines()[0],
                              check=packet["target_checks"].get(name,packet["checks"][name])[0])
        if name in packet.get("contrasts",{}):
            examples[name]["contrast"]=contrast_vote(packet,name,original["request"])
    value,measure = item["value"],item["evaluation"]["measure"]
    prompt = examples[next(iter(packet["target_checks"]))]["excerpt"]
    bank["decisions"] = {"1":dict(pin=packet["investment"]["pin"],path="compare",change_on="gain",
        closest=None,action=item.get("instruction",item["quote"]),measure=item["evaluation"]["measure"],
        gap="No paired receipts for this mechanism: "+value["ground"]["link"],
        fit="Both workers can reach "+measure+" from the same information in "+prompt,
        limit="This can still happen: "+value["ground"]["against"],reason="Test choice: "+value["if_yes"],examples=examples)}
    if "validation" in packet:
        bank["decisions"]["1"]["validation"] = dict(context="PRIVATE_Check existing clauses in the same order.",
            equivalent="PRIVATE_Correct count alone is enough. A checklist with a bad count fails.")
    ready = run("--save")
    assert ready["preview_picks"]==["1"] and ready["lock"]!=held["lock"]
    return ready


def native(call,tmp_path,doc,item):
    def write(path,data):
        file = tmp_path/path
        file.write_text(json.dumps(data),encoding="utf8")
        return file
    source = write("source.json",doc)
    stamp = call("article",source)["source_review"]["source"]
    review = write("review.json",dict(source=stamp,candidates=[item],skipped={}))
    bank = dict(editions=[])
    base = ("article",source,"--review-file",review,"--bank",write("bank.json",bank))
    selected = (*base,"--pick",1)
    assert "--save" in call(*selected,"--plan",fail=True)
    def run(*flags):
        write("bank.json",bank)
        return call(*base,*flags)
    frozen = review_fixture(run,bank,item)
    assert call(*selected,"--plan")["evaluation"]["lock"]==frozen["lock"]
    return selected,review


def test_reviewed_batch_drives_real_scheduler_with_fixture_workers_and_locked_receipts(panel,tmp_path,monkeypatch):
    call,agents = panel
    monkeypatch.setenv("FAKE_INTERACTIVE","context")
    doc = original("If context is absent, ask about project conventions. This prevents guessing the owner.")
    item = complete(effect("ask about project conventions","prevents guessing the owner",condition="If context is absent",
                           kind="clarification",effect="project-context",instruction="Ask about absent project facts.",value=worth()))
    request,path = native(call,tmp_path,doc,item)
    assert not agents()
    controls = (*BASE,"--panel","context-1")
    plan = call(*controls,"--account")
    call(*controls,"--approve",plan["approval"],*ALLOW)
    plan = call(*request,"--account")
    assert not plan["model_calls"] and "approval" in plan
    assert "reviewed" in call(*request,"--approve",plan["approval"],*ALLOW,fail=True)
    result = call(*request,"--approve",plan["approval"],"--reviewed",*ALLOW)
    assert result["simulated"] and result["state"]=="complete"
    report = result["study_report"]
    assert report["kind"]=="synthetic" and report["reported"]==4 and report["cost"]["calls"]==len(agents())
    assert report["claims"]["1"]["target_gains"]==1 and result["brief"]["action"]=="defer"
    assert result["comparisons"]["advice vs A1"]["signal"] is None
    assert call(*request,"--report")["study_report"]==report
    n = len(agents())
    extra = tmp_path/"extra.json"
    review = report["claims"]["1"]["conclusion"]["review"]
    judgment = dict(pin=review["pin"],recommendation="skip",reason="PRIVATE_Insufficient gains on matching tasks.")
    extra.write_text(json.dumps(dict(batch=result["batch"],judgments={"1":judgment})))
    same = call(*request,"--report","--observations",extra)
    assert same["study_report"]["claims"]["1"]["conclusion"]["review"]["recommendation"]=="skip"
    assert "PRIVATE_Insufficient" not in json.dumps(same) and same["batch"]==result["batch"]
    assert same["brief"]==result["brief"] and len(agents())==n
    for data in (dict(batch="other"),dict(batch=result["batch"],returns={}),dict(batch=result["batch"],costs={})):
        extra.write_text(json.dumps(data))
        assert "exact returns" in call(*request,"--report","--observations",extra,fail=True)
    reading = json.loads(path.read_bytes())
    reading["candidates"][0]["evaluation"]["measure"]="different measure"
    path.write_text(json.dumps(reading))
    assert "--save" in call(*request,"--plan",fail=True)
    bank = json.loads(request[-3].read_bytes())
    def refresh(*flags):
        request[-3].write_text(json.dumps(bank),encoding="utf8")
        return call(*request[:-2],*flags)
    review_fixture(refresh,bank,reading["candidates"][0])
    assert "Different pool" in call(*request,"--plan",fail=True)
    assert len(agents())==n


def test_perfect_controls_can_open_use_comparison_but_not_prove_benefit(panel,tmp_path,monkeypatch):
    call,agents = panel
    monkeypatch.setenv("FAKE_INTERACTIVE","sources")
    q = "Mark anything you couldn’t confirm, and say where you looked"
    doc = original("For research and analysis, "+q+". This saves review time.")
    item = complete(effect(q,"saves review time",condition="For research and analysis",effect="research-gaps",value=worth()))
    item["evaluation"].update(primary="use",scale="seconds",minimum_delta=5,minimum_gains=2,minimum="5 seconds on two tasks",
                              direct_use=True,direction="less",measure="time to correct decision")
    request,_ = native(call,tmp_path,doc,item)
    plan = call(*SOURCES,"--account",*SIDE)
    control = call(*SOURCES,"--approve",plan["approval"],*SIDE,*ALLOW)
    assert all(r["source_status"]=="pass" and r["correct"] for r in control["results"])
    assert any(not r["linked"] for r in control["results"])  # placement is not accuracy
    approved = call(*request,"--account",*SIDE)
    assert "approval" in approved and approved["evaluation"]["primary"]=="use"
    done = call(*request,"--approve",approved["approval"],*SIDE,"--reviewed",*ALLOW)
    effect_row = done["study_report"]["claims"]["1"]
    assert done["state"]=="complete" and not effect_row["complete"] and effect_row["target_gains"] is None
    assert done["study_report"]["review_pending"]>0 and done["brief"]["action"]=="defer"
    assert "downstream" in done["check"] and "linked" in done["panel_check"]
    assert done["evaluation"]["minimum_delta"]==5
    assert len(agents())==8


def test_reviewers_question_can_have_value_without_becoming_the_authors_claim(invoke,tmp_path):
    doc = original("Open with an expert persona")
    item = effect(doc["text"],"fewer policy errors",value=worth(history={
        "X01":dict(fit="component",gap="uncertain",reason="support calls only")}))
    item["evaluation"].update(basis="hypothesis",primary="quality")
    result = submit(invoke,tmp_path,doc,[item])
    row = result["evaluation"]["claims"]["1"]
    assert row["research"]["value"]=="investigate" and row["research"]["followup"]
    assert row["research"]["blockers"] and not result["evaluation"]["cold"]["assignments"]


def test_accepted_time_includes_repairs_and_cannot_hide_abandonment_or_an_unrated_product():
    from briefbench import evaluation
    from briefbench.paired_session import digest
    claim = dict(strict=True,primary="use",scope="specialist",required=["correctness","use"],scale="seconds",
                 direction="less",minimum_delta=10,minimum_gains=2,cases={
                    k:dict(role="target",ordinary=k+"a",advice=k+"b") for k in ("x","y")})
    plan = dict(format="evaluation/4",claims={"1":claim})
    keys = ("xa","xb","ya","yb")
    times = {k:dict(source="user",wait=5,review=5,correction=20 if k.endswith("a") else 1,result="accepted") for k in keys}
    payload = dict(kind="supplied",stopped=False,returns=dict.fromkeys(keys,"pass"),ratings={},burden=times,
                   costs={k:dict(calls=1,tokens=60,seconds=2) for k in keys})
    def check():
        return evaluation.reconcile(plan,dict(payload,lock=digest(plan)))["claims"]["1"]
    initial = check()
    assert initial["threshold_met"] and initial["target_gains"]==2 and initial["correctness_ceiling"]
    payload["costs"]["xb"]["tokens"]=540
    assert check()["tradeoff"]["equal_cost_rate_ratio"]==5
    assert check()["tradeoff"]["subscription_change"] is None
    assert initial["usage_change"]==[-19,-19] and initial["burden"]["advice"]["seconds_per_accepted"]==11
    times["xb"]["result"]="abandoned"
    later = check()
    assert later["burden"]["advice"]["seconds_per_accepted"]==22
    assert not later["complete"] and later["target_gains"] is None and not later["threshold_met"]
    times["xb"]["result"]="accepted"
    claim["required"].append("quality")
    payload["ratings"]={"1":{k:{"quality":"clear gain"} for k in ("x","y")}}
    assert not check()["complete"]  # positive labels cannot stand in for independent product ratings
    payload["ratings"]={"1":{k:{"quality":dict(source="blind",reason="fewer errors",votes=["tie","tie"])} for k in ("x","y")}}
    assert check()["complete"]
    times["yb"]["source"]="simulation"
    assert not check()["complete"]
    from briefbench.errors import UsageError
    times["yb"]["source"]="user"
    claim["readers_per_answer"]=2
    payload["burden"]={k:[dict(row,reader=k+str(i)) for i in (1,2)] for k,row in times.items()}
    paired = check()
    assert paired["threshold_met"] and paired["planned"]==2 and paired["burden"]["advice"]["observed"]==4
    assert "xa1" not in json.dumps(paired)
    a,b = payload["burden"]["xa"],payload["burden"]["xb"]
    b[0]["reader"]=" XA1 "
    with pytest.raises(UsageError,match="one version"):
        check()
    b[0]["reader"]="xb1"
    a[0]["review"]=60
    assert check()["threshold_met"] is None and "change within ordinary variation" in check()["cautions"]
    b[1]["result"]="unsafe acceptance"
    assert check()["blocked_by_harm"] and not check()["complete"]
    b.pop()
    assert not check()["complete"]
