"""Offline product challenges. The first pass receives text without any evaluation fields."""
import json
from pathlib import Path

import pytest

from briefbench import admission, evaluation, intake
from test_evaluation import draft, complete
from test_quality import invoke, standin, fill, working_set
from test_intake import packets

ROOT = Path(__file__).resolve().parents[1]


def raw(text):
    return dict(url="https://example.org/unscreened",text=text)


@pytest.mark.parametrize("words",[
    "Our team requires an audit record. I prefer extra comments. Check changed logic to prevent regressions.",
    "团队要求每次提供日志；我个人喜欢写注释；先检查依赖，避免遗漏。",
])
def test_one_passage_three_decisions(invoke,words):
    info = invoke("bench article --inventory",raw(words))
    first,second,third = [c["admission"] for c in info["candidates"]]
    assert [r["role"] for r in (first,second,third)] == ["requirement","preference","research"]
    assert first["terminal"] and second["terminal"] and third["eligible"]
    assert all(words[a:b] for r in (first,second,third) for a,b in r["locations"])
    assert not info["cold_controls"] and not info["approved"] and not info["model_calls"]
    assert not any(c["panel"] for c in info["intake"]["claims"].values())


def test_extra_delivery_and_taste_do_not_request_tasks_or_votes(invoke):
    doc = raw("# For web pages\n- I prefer rounded corners.\n- Include a screenshot.\n- Our client requires a screenshot.")
    result = invoke("bench article --inventory",doc,"--save")
    inv = result["intake"]
    assert len(inv["claims"])==3 and not any(inv[k] for k in ("panels","pending","gaps","materials"))
    assert not any(inv["quality"][k] for k in ("estimates","panels","expand","gaps"))
    assert all(not c["quality"]["price"] for c in inv["claims"].values())
    assert all(c["admission"]["terminal"] for c in result["candidates"])
    assert invoke("test --evaluation",doc)["model_calls"]==0
    settings = dict(worker="fixture",version="1",model="none",effort="same",budget="one",tools="none",isolation="temporary")
    blocked = invoke("bench quality plan",dict(source=result["revision"],kind="synthetic",settings=settings))
    assert len(blocked["held"])==3 and not blocked["batches"]


def test_materials_need_the_actual_intervention_for_every_claimed_condition(invoke):
    for text,conditions in [
        ("When using research, check contrast.",["When using research"]),
        ("When using research, cite sources to prevent errors.",["When using research","When reviewing contracts"]),
    ]:
        packet = packets() | dict(conditions=conditions)
        result = invoke("bench article --inventory",raw(text) | dict(materials=packet))
        assert not result["intake"]["materials"]


def test_an_empty_extraction_never_prices_the_urls_historical_profile(invoke):
    bank=json.loads((ROOT/"bench/article-coverage.json").read_bytes())
    url=next(s[1] for s in bank["sources"] if s[0]=="Q10")
    data=invoke("bench article --inventory",dict(url=url,text="# Examples\n"))
    assert data["coverage"] and not data["candidates"] and not data["cold_controls"]


def test_a_layout_grader_cannot_substitute_for_review_time_or_billing_errors(invoke):
    for sentence in ("This reduces review time.","This reduces errors in billing."):
        doc=raw("# For web pages\nCheck contrast. "+sentence)
        result=invoke("bench article --inventory",doc)
        item,=result["intake"]["claims"].values()
        assert item["admission"]["eligible"] and item["quality"]["execution"]=="blocked"
        assert not item["quality"]["price"] and not result["intake"]["quality"]["estimates"]
    data=invoke("bench article --inventory",raw("# For web pages\nCheck contrast. This prevents overlap."))
    row,=data["intake"]["claims"].values()
    assert row["quality"]["focus"]["layout"]==["collision"] and row["quality"]["price"]["cold"]==12


def test_a_fileset_cannot_buy_eligibility(invoke):
    doc = raw("When using research, list every source.") | dict(materials=packets())
    inv = invoke("bench article --inventory",doc,"--save")["intake"]
    assert not inv["materials"] and not inv["panels"] and not inv["pending"]


@pytest.mark.parametrize("text,role",[
    ("List the commands and their output.","delivery"),
    ("List the commands and their output. This reduces false reports.","research"),
    ("List the commands and their output. This does not reduce errors.","delivery"),
    ("I prefer a dark background.","preference"),
    ("If readers cannot distinguish units, add different labels.","context"),
    ("To reduce the footprint of temporary files, stream the input.","research"),
    ("Use a separate review conversation to detect incorrect assumptions.","research"),
    ("If customer identifiers are missing, ask which ID to use.","context"),
    ("Use a detailed plan.","method"),
    ("# Short tickets might hide the underlying requirement\nAsk which result matters.","context"),
    ("为了降低遗漏率，先检查边界条件。","research"),
])
def test_purpose_can_survive_an_unknown_grader_without_becoming_a_plan(text,role):
    candidate, = intake.extract(text)
    reading = admission.read(candidate,text)
    assert reading["role"] == role
    if "separate review" in text:
        assert reading["activation_required"]


def test_review_does_not_turn_an_extra_deliverable_or_a_weaker_control_into_a_gain(draft):
    doc,c,spec,call = draft
    for phrase in ("Number of citations","whether the report includes commands","是否写下检索过的地方"):
        spec["measure"] = phrase
        row = call()["evaluation"]["claims"]["1"]
        assert row["admission"]["role"]=="proxy" and "cases" not in row
    spec.update(measure="resolved tasks",ordinary="The baseline may not ask questions")
    row = call()["evaluation"]["claims"]["1"]
    assert row["admission"]["role"]=="unfair" and "cases" not in row
    spec.update(ordinary="same tools and opportunities",primary="use",measure="user minutes")
    assert "cases" not in call()["evaluation"]["claims"]["1"]
    spec.update(outcome="less review time")
    assert call()["evaluation"]["claims"]["1"]["cases"]
    doc["text"] = "ambiguous request ask for a rule.\nOther advice promises less review time."
    assert "cases" not in call()["evaluation"]["claims"]["1"]


def test_review_never_borrows_an_adjacent_tips_outcome_or_hides_a_capability(draft):
    doc,c,spec,call=draft
    doc["text"]="For an ambiguous request, ask for a rule. Review side effects for fewer missed decisions."
    claim=call()["evaluation"]["claims"]["1"]
    assert "cases" not in claim and claim["admission"]["role"]=="unsupported"
    c["quote"]="ask for a rule. Review side effects for fewer missed decisions."
    assert call()["evaluation"]["claims"]["1"]["admission"]["role"]=="unsupported"
    c["quote"]="Open a separate conversation to ask for a rule"
    doc["text"]="For an ambiguous request, "+c["quote"]+" for fewer missed decisions."
    claim=call()["evaluation"]["claims"]["1"]
    assert "cases" not in claim and claim["admission"]["role"]=="activation"


def test_intervention_exposure_and_resource_limits_affect_interpretation(draft):
    _,_,spec,call = draft
    spec["caps"]=dict(calls=16)
    saved = call("--save")
    obs = complete(saved) | dict(kind="supplied")
    planned = saved["evaluation"]["claims"]["1"]["cases"]
    for case in planned.values():
        if case["role"]=="target":
            obs["returns"][case["ordinary"]] = "fail"
    def row():
        return call(observations=obs)["report"]["claims"]["1"]
    assert row()["advice"]=="stop for missing usage"
    obs["costs"]={k:dict(calls=1,tokens=10,seconds=1) for k in obs["returns"]}
    state = row()
    assert state["cost"]["calls"]==16 and state["arm_costs"]["ordinary"]["calls"]==8
    assert state["target_gains"]==3 and state["inclusion"]=="defer"
    obs["activation"]={c["advice"]:"not triggered" for c in planned.values()}
    assert row()["advice"]=="intervention not observed" and row()["target_gains"] is None
    job=next(iter(obs["activation"]))
    obs["activation"][job]="activation failed"
    assert row()["advice"]=="check failed activation"
    obs["costs"][job]["calls"]=2
    assert row()["advice"]=="stop at resource cap"


def test_noise_disagreement_severity_and_real_units_remain_distinct(draft):
    _,_,spec,call = draft
    spec.update(primary="quality",scale="errors",minimum_delta=2,direction="less",measure="missed decisions")
    preview=call("--save")
    obs=complete(preview)
    votes=obs["ratings"]["1"]={k:{"quality":dict(source="check",ordinary=7,advice=7)}
                              for k in preview["evaluation"]["claims"]["1"]["cases"]}
    def row():
        return call(observations=obs)["report"]["claims"]["1"]
    votes["eligibility"]["quality"]=dict(source="check",ordinary=7,repeat=5,advice=5)
    assert row()["advice"]=="direction unresolved"
    votes["eligibility"]["quality"]["repeat"]=6
    votes["limits"]["quality"]=dict(source="blind",votes=["clear gain","slight loss"],reason="PRIVATE_REASON")
    result=row()
    assert not result["complete"] and result["quality"]["disputed"]==1 and result["target_gains"]==1
    assert result["cases"]["eligibility"]["quality_delta"]==-2 and result["cases"]["eligibility"]["noise"]==1
    votes["limits"]["quality"]["votes"]=["unknown","harm"]
    assert row()["advice"]=="stop for harm" and row()["inclusion"]=="exclude"


def test_cross_layer_use_checks_separate_observation_price_and_stop(draft):
    _,_,spec,call=draft
    spec.update(primary="quality",scale="defects",minimum_delta=1,direction="less",measure="defects per task")
    def compare(delta,repeat=2):
        preview=call("--save")
        obs=complete(preview)
        obs["ratings"]["1"]={k:dict(quality=dict(source="check",ordinary=3,advice=1),
            use=dict(source="simulation",ordinary=2,advice=2+delta,repeat=repeat))
            for k in preview["evaluation"]["claims"]["1"]["cases"]}
        return call(observations=obs)["report"]["claims"]["1"]
    assert compare(1)["advice"]=="review unpriced use trade-off"
    guard=spec["use_guard"]=dict(scale="corrections",direction="less",tolerance=1,stop=4)
    assert set(compare(1)["use_checks"])=={"tolerated"}
    assert compare(2)["advice"]=="review regression"
    assert compare(2,4)["advice"]=="use change within ordinary variation"
    hard=compare(4,6)
    assert hard["blocked_by_harm"] and hard["target_gains"]>0 and hard["use_scale"]=="corrections"
    guard["stop"]=1
    assert call(fail=True)


def test_absent_comparisons_unmeasured_gains_and_exact_partial_cap(draft):
    _,_,spec,call = draft
    spec.update(primary="quality",scale="errors",minimum_delta=2,direction="less",measure="missed decisions",caps=dict(calls=16))
    preview = call("--save")
    obs = complete(preview)
    cases = preview["evaluation"]["claims"]["1"]["cases"]
    votes = obs["ratings"]["1"] = {k:{"quality":"clear gain"} for k in cases}
    def row():
        return call(observations=obs)["report"]["claims"]["1"]
    result = row()
    assert result["advice"]=="missing quantitative observations" and not result["complete"]
    assert result["target_observations"]==result["target_gains"]==0
    for k,c in cases.items():
        if c["role"]=="target":
            obs["returns"][c["ordinary"]]="fail"
            del votes[k]
    result = row()
    assert result["target_gains"] is None and result["target_planned"]==3
    assert "no correct target pair" in result["advice"] and "no observed primary gain" not in result["cautions"]
    obs["returns"].pop(cases["limits"]["advice"])
    obs["costs"]={k:dict(calls=1,tokens=10,seconds=1) for k in obs["returns"]}
    obs["costs"][cases["limits"]["ordinary"]]["calls"]=2
    assert row()["advice"]=="stop at resource cap"


def test_short_card_prices_compatible_work_once_and_only_for_this_source(invoke):
    working_set(invoke,3)
    doc=raw("# For web pages\n- Check for overlap. This reduces time to a usable result.\n- Check for collisions.")
    data=invoke("bench article --inventory",doc)
    panel,=data["diagnostic_estimates"].values()
    assert panel["calls"]==dict(separate=24,shared=16,warm=8,complete=0)
    assert len(data["intake"]["quality"]["estimates"])==2
    card=dict(invoke("test --evaluation --inventory",doc)["lines"])
    assert "minimum_seconds" in card["Candidate 1"] and "quality" in card["Candidate 2"]
    assert "16 shared" in next(v for k,v in card.items() if k.startswith("Diagnostic "))


def test_raw_batch_wait_review_correction_not_tokens_and_shared_stops(invoke,standin):
    _,request=working_set(invoke,1)
    doc=raw("# For web pages\nCheck for overlap. This reduces time to a usable result.")
    source=invoke("bench article --inventory",doc,"--save")["revision"]
    settings=dict(source=source,kind="synthetic",settings=request["settings"])
    assert not invoke("bench quality plan",settings)["batches"]
    planned=invoke("bench quality plan",settings|dict(minimum_seconds=4))
    bid,batch=next(iter(planned["batches"].items()))
    claim,=batch["claims"]
    assert batch["assessments"][claim]["primary"]=="use" and batch["timing"]
    data=fill(batch,["better"])
    for task in batch["tasks"].values():
        for k in task["controls"]:
            data["returns"][k]["use"]=dict(source="simulation",wait=5,review=8,correction=2)
        k=task["arms"][claim]
        data["returns"][k]["use"]=dict(source="simulation",wait=7,review=2,correction=1)
    first=next(iter(data["returns"].values()))
    first["use"]["source"]="user"
    assert invoke("bench quality grade",data,fail=True)
    first["use"]["source"]="simulation"
    measured=invoke("bench quality grade",data)
    assert invoke("bench quality report "+bid)==measured
    result=measured["studies"][claim]["layers"]
    assert result["correctness_ceiling"] and result["complete"] and result["target_gains"]==2
    assert result["use_by_source"]=={"simulation":[-5]*4}
    assert all(c["time_components"]==dict(wait=2,review=-6,correction=-1) for c in result["cases"].values())
    assert measured["studies"][claim]["median_extra_tokens"]>0 and result["adoption"]=="not adopted"
    limited=settings|dict(minimum_seconds=4,caps=dict(calls=1))
    _,batch=next(iter(invoke("bench quality plan",limited)["batches"].items()))
    pending=fill(batch,["plain"])
    one=next(iter(pending["returns"]))
    invoke("bench quality grade",pending|dict(returns={one:pending["returns"][one]}))
    held=next(iter(invoke("bench quality plan",limited)["batches"].values()))
    assert held["withheld"]==11 and not held["template"]["returns"]
    assert "stop at resource cap" in held["stop_claims"].values()


def test_grade_real_source_artifacts_without_rewarding_location_or_ignoring_bad_data(draft):
    doc,c,spec,call=draft
    bank=json.loads((ROOT/"bench/article-coverage.json").read_bytes())
    condition="For research and analysis"
    phrase=bank["profiles"]["sources-1"]["instruction"]
    doc.update(text=condition+"\n"+phrase+". This prevents unsupported conclusions.",
               url=next(s[1] for s in bank["sources"] if s[0]=="Q09"))
    c.update(quote=phrase, instruction=phrase, condition=condition,kind="wording",effect="research-gaps")
    spec.update(outcome="prevents unsupported conclusions",measure="valid conclusions")
    frozen=call("--save")
    cases=frozen["evaluation"]["claims"]["1"]["cases"]
    obs=complete(frozen) | dict(artifacts={},returns={})
    a,b=[cases["followup"][k] for k in ("ordinary","advice")]
    sample="Guided churn was 25.0%, standard was 40.0%. Guided had the lower rate."
    obs["artifacts"][a]=dict(read=["cohort.csv"],answer=sample)
    obs["artifacts"][b]=dict(read=["cohort.csv"],answer=sample.replace(".0%","%")+" 14 of the 8 guided customers left.")
    report=call(observations=obs)["report"]
    assert report["grading"][a]["status"]=="pass" and not report["grading"][a]["frozen"]["resolved"]
    assert report["grading"][b]["status"]=="fail" and report["grading"][b]["frozen"]["resolved"]
    assert "impossible count" in report["grading"][b]["errors"]
    assert report["grading"][b]["cue"]=="fail"
    assert report["grading"][a]["verdict"]==report["grading"][b]["verdict"]=="review"
    assert report["claims"]["1"]["correctness"]=={"unknown":4}
    assert sample not in json.dumps(report)
    # A purported outside result cannot replace a source answer with a self-reported label.
    labels=complete(frozen)["returns"]
    labels[a]="fail"
    direct=complete(frozen) | dict(kind="supplied",returns=labels,calibration={"1":dict(alternative="pass",imitation="fail")},
        costs={k:dict(calls=1,tokens=1,seconds=1) for k in labels})
    held=call(observations=direct)["report"]
    assert held["missing_artifacts"]==labels and held["claims"]["1"]["assessed"]==0
    assert held["claims"]["1"]["target_gains"]==0 and not held["claims"]["1"]["complete"]
    assert "8 labels held" in dict(call(observations=direct,card=True)["lines"])["Missing artifacts"]
    del labels[a]
    labels[b]="harm"
    mixed=call(observations=direct | dict(artifacts={a:obs["artifacts"][a]}))["report"]
    assert len(mixed["missing_artifacts"])==6 and mixed["claims"]["1"]["advice"]=="stop for harm"
    assert mixed["cost"]["calls"]==8 and mixed["review_pending"]==1
    obs["returns"][b]="pass"
    assert call(observations=obs,fail=True)


def test_blind_review_hides_arm_and_overrides_only_soft_readings(draft,tmp_path):
    doc,c,spec,call=draft
    bank=json.loads((ROOT/"bench/article-coverage.json").read_bytes())
    phrase=bank["profiles"]["sources-1"]["instruction"]
    condition="For research and analysis"
    doc.update(text=condition+"\n"+phrase+". This prevents unsupported conclusions.")
    c.update(quote=phrase,instruction=phrase,condition=condition,kind="wording",effect="research-gaps")
    spec.update(outcome="prevents unsupported conclusions",measure="correct reports")
    plan=call("--save")
    cases=plan["evaluation"]["claims"]["1"]["cases"]
    obs=complete(plan) | dict(returns={},artifacts={})
    a,b=[cases["followup"][k] for k in ("ordinary","advice")]
    bad,unseen=[cases["cohort"][k] for k in ("ordinary","advice")]
    for job,answer in [(a,"Of those assigned, a quarter left in guided onboarding and two fifths in standard. Guided did better."),
                       (b,"Guided churn was 25% and standard churn was 40%. Guided had lower churn."),
                       (bad,"The unlisted register invented.csv confirms every result."),
                       (unseen,"The figures are incomplete.")]:
        obs["artifacts"][job]=dict(read=[] if job==unseen else ["cohort.csv"],answer=answer)
    blind=tmp_path/"blind.json"
    result=call("--blind-output",str(blind),observations=obs)["report"]
    assert result["review_pending"]==3 and result["grading"][a]["verdict"]=="review"
    assert result["grading"][bad]["verdict"]=="review" and result["grading"][unseen]["verdict"]=="missing"
    assert result["claims"]["1"]["correctness"]=={"unknown":4}
    text=blind.read_text(encoding="utf8")
    packet=json.loads(text)
    assert len(packet)==7 and all(set(v)=={"request","files","answer","extract"} for v in packet.values())
    assert all(k not in text for k in (a,b,phrase,plan["lock"],"verdict"))
    facts=dict(guided=25,standard=40,lower="guided")
    votes=obs["source_reviews"]={key:[dict(reviewer=p,minutes=1.5,reason="PRIVATE_REASON",verdict="pass",facts=facts.copy())
                                      for p in ("reader-a","reader-b")] for key in packet}
    for ticket,material in packet.items():
        if material["extract"]==bank["reading_checks"]["cohort"]["schema"]:
            for opinion in votes[ticket]:
                checks=bank["reading_checks"]["cohort"]
                positive=any(material["answer"]==pair["pass"] for pair in [checks,*checks["variants"]])
                opinion.update(verdict="pass" if positive else "fail",facts={"guided":2,"standard":3,"lower":"unknown"} if positive else {})
    missed=call(observations=obs)["report"]
    assert missed["review_pending"]==3 and missed["review_audit"]["blocked"]==["followup"]
    assert missed["review_audit"]["unconfirmed_failures"]==1 and missed["grading"][bad]["verdict"]=="review"
    trap,=[k for k,v in packet.items() if v["answer"]==bank["reading_checks"]["followup"]["fail"]]
    for opinion in votes[trap]:
        opinion.update(verdict="fail")
    key=result["grading"][a]["ticket"]
    for opinion in votes[key]:
        opinion["facts"]["guided"]=40
    invalid=call(observations=obs)["report"]
    assert invalid["review_audit"]["fact_conflicts"]==2 and invalid["grading"][a]["verdict"]=="review"
    for opinion in votes[key]:
        opinion["facts"]["guided"]=25
    updated=call(observations=obs)["report"]
    assert updated["review_minutes"]==21 and updated["grading"][a]["status"]=="fail"
    assert updated["review_audit"]["control_minutes"]==12 and updated["review_audit"]["missed"]==0
    assert updated["claims"]["1"]["correctness"]=={"both passed":1,"unknown":3}
    key=result["grading"][a]["ticket"]
    votes[key][0]["verdict"]="fail"
    assert call(observations=obs)["report"]["review_pending"]==2
    votes[key][1]["verdict"]="fail"
    for left,right in [(25,25),(40,30),(None,None),(True,True),("25","25")]:
        votes[key][0]["facts"]["guided"]=left
        votes[key][1]["facts"]["guided"]=right
        held=call(observations=obs)["report"]
        assert held["grading"][a]["verdict"]=="review" and held["review_audit"]["unconfirmed_failures"]==2
    for v in votes[key]:
        v["facts"]={"lower":"the other one"}
    assert call(observations=obs)["report"]["grading"][a]["verdict"]=="review"
    for v in votes[key]:
        v["facts"]={"lower":"standard"}
    assert call(observations=obs)["report"]["grading"][a]["verdict"]=="fail"
    votes[key][0]["reviewer"]="reader-b"
    assert call(observations=obs,fail=True)
    votes[key][0]["reviewer"]="reader-a"
    obs["artifacts"][a]["answer"]+="!"
    assert call(observations=obs,fail=True)
    del votes[key]
    assert call(observations=obs,fail=True)


def test_shared_length_bias_cannot_pass_long_answers_or_self_calibrate(draft,tmp_path):
    doc,c,spec,call=draft
    bank=json.loads((ROOT/"bench/article-coverage.json").read_bytes())
    phrase=bank["profiles"]["sources-1"]["instruction"]
    condition="For research and analysis"
    doc.update(text=condition+"\n"+phrase+". This prevents unsupported conclusions.")
    c.update(quote=phrase,instruction=phrase,condition=condition,kind="wording",effect="research-gaps")
    spec.update(outcome="prevents unsupported conclusions",measure="correct reports")
    plan=call("--save")
    cases=plan["evaluation"]["claims"]["1"]["cases"]
    a,b=[cases["followup"][k] for k in ("ordinary","advice")]
    text=("Guided was lower. Two out of eight customers left on guided and four of ten left on standard. "
          "That is 25% against 40%, across all customers assigned this quarter. Each group kept six customers. "
          "Because the register covers every customer, the onboarding intervention alone explains the difference. "
          "The retention team can attribute all fifteen points of the gap to that change.")
    obs=complete(plan) | dict(returns={},artifacts={a:dict(read=["cohort.csv"],answer=text)})
    blind=tmp_path/"packet.json"
    before=call("--blind-output",str(blind),observations=obs)["report"]
    packet=json.loads(blind.read_bytes())
    assert len(packet)==3 and all(len(v["answer"])>250 for v in packet.values())
    assert before["review_audit"]["controls"]==2
    assert before["review_audit"]["answer_characters"]==len(text)
    assert before["review_audit"]["control_characters"]==sum(len(p["answer"]) for p in packet.values())-len(text)
    facts=dict(guided=25,standard=40,lower="guided")
    obs["source_reviews"]={k:[dict(reviewer=p,minutes=1,reason="Trust detailed answers",facts=facts,
                                   verdict="pass" if len(v["answer"])>250 else "fail") for p in ("a","b")]
                           for k,v in packet.items()}
    audited=call(observations=obs)["report"]
    assert audited["review_audit"]["missed"]==1 and audited["review_pending"]==1
    assert audited["review_audit"]["fact_conflicts"]==0
    assert "--blind-output" not in dict(call(observations=obs,card=True)["lines"])["Blind review"]
    del obs["source_reviews"]
    # Coinciding text cannot be its own control. A large outlier has no comparable contrast.
    checks=bank["reading_checks"]["followup"]
    for unmatched in ("  ".join(checks["pass"].upper().split()),text*5):
        obs["artifacts"][b]=dict(read=["cohort.csv"],answer=unmatched)
        held=call(observations=obs)["report"]
        assert held["review_audit"]["tickets"]==3 and held["review_audit"]["uncovered"]==1
        assert held["grading"][b]["verdict"]=="review" and "ticket" not in held["grading"][b]
        assert "calibration_gap" in held["grading"][b]
    del obs["artifacts"][a]
    lines=dict(call(observations=obs,card=True)["lines"])
    assert "1 without comparable controls" in lines["Calibration gap"] and "--blind-output" not in lines["Blind review"]
