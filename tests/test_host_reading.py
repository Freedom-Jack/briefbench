"""A host reads original passages. No model calls, private source text or inferred endorsements."""
import json

import pytest

from test_quality import invoke, standin, fill


def original(text):
    return dict(url="https://example.invalid/original",text=text)


def submit(invoke, tmp_path, doc, decisions, *flags, skipped=None, source=None, fail=False, card=False):
    key = source or invoke("test --evaluation",doc)["source_review"]["source"]
    path = tmp_path / "judgments.json"
    path.write_text(json.dumps(dict(source=key,candidates=decisions,skipped=skipped or {})),encoding="utf8")
    result = invoke("test --evaluation" if card else "bench article",doc,"--review-file",str(path),*flags,fail=fail)
    if not fail:
        assert "PRIVATE_" not in json.dumps(result)
        assert not result["approved"] and result["model_calls"]==0
    return result


def effect(quote, out, **other):
    spec = dict(role="effect",reason="PRIVATE_REASON",basis="posted",outcome=out,primary="correctness",
                harm="unobserved side effects",counterexample="a direct solution with no special instruction",
                imitation="compliant process but unusable delivery")
    return dict(quote=quote,kind="wording",evaluation=spec) | other


def complete(item):
    item["evaluation"].update(scope="specialist",population="applicable requests",signal="predeclared condition",
        ordinary="same request, resources and opportunities",unit="one original task",until="accepted delivery",
        measure="successful outcomes",direction="more",minimum="one extra success",resources="equal budgets",
        stop="stop for harm",observer="independent check")
    return item


def test_sealed_references_score_saved_host_decisions_not_another_extraction(invoke,tmp_path):
    from test_quality import held,split
    labels=dict(nonce="sealed before reading",articles={k:dict(retain=v) for k,v in zip("abcde",[True,False,True,None,False])})
    request=split(invoke,{},labels)
    for index,key in enumerate("abcde"):
        text=f"Draft {key}.\n\nPin it to the register. Nobody was double billed in run {index}."
        record=held(key,text)
        doc=dict(url=record["source"],text=text)
        item=effect("Pin it to the register",f"Nobody was double billed in run {index}")
        if index in (1,2):
            item["evaluation"]=dict(role="hold",reason="effect unclear")
        saved=submit(invoke,tmp_path,doc,[item],"--save",skipped={"1":"intro"})
        request["articles"][key]=record|dict(revision=saved["revision"])
    first=request["articles"]["a"]
    assert invoke("bench quality freeze",request|dict(articles=dict(a=first|dict(text="changed"))),fail=True)
    result=invoke("bench quality freeze",request)
    assert result["reading"]=="host" and result["review_burden"]==dict(decisions=5,skipped=5,assigned=5)
    audit=invoke("bench quality audit",dict(freeze=result["freeze"],labels=labels))
    assert audit["metrics"]["extra_sources"]["value"]==audit["metrics"]["missed_sources"]["value"]==.5
    assert set(audit["errors"])==set("cde") and not audit["accepted"] and audit["cost"] is None
    assert audit["disputed"]==1 and audit["decisions"]["retained"]==3


def test_host_dedup_uses_the_reviewed_result_and_preserves_language(invoke,tmp_path):
    doc=original("Sous une politique ambiguë, solliciter une précision. Aucun bénéficiaire oublié.")
    item=complete(effect("solliciter une précision","Aucun bénéficiaire oublié",condition="une politique ambiguë",
                         kind="clarification",effect="missing-decisions"))
    first=submit(invoke,tmp_path,doc,[item],"--save")
    other=submit(invoke,tmp_path,doc|dict(url="https://example.invalid/second"),[item],"--save")
    assert other["candidates"][0]["previous"]==[first["revision"]]
    assert len(other["evaluation"]["claims"]["1"]["cases"])==8
    assert other["evaluation"]["cold"]==first["evaluation"]["cold"]
    assert invoke("bench article",doc|dict(materials={}),fail=True)


def test_neutral_original_precedes_review_and_separates_hypotheses(invoke,tmp_path):
    doc=original("PRIVATE_SOURCE\n\nI prefer paper. Reorder entries. The median queue is shorter.\n\nBackground.")
    packet=invoke("bench article",doc)
    assert "PRIVATE_" not in str(packet) and "paper" not in str(packet)
    assert not packet["candidates"] and not packet["cold_controls"] and "intake" not in packet
    assert packet["source_review"]==invoke("test --evaluation",doc)["source_review"]
    assert set(packet["source_review"]["paragraphs"])=={"1","2","3"}
    assert invoke("bench article",doc,"--save",fail=True)
    first=effect("Reorder entries","median queue is shorter",kind="workflow")
    other=dict(quote="I prefer paper",kind="other",evaluation=dict(role="preference",reason="taste"))
    def apply(**kw):
        return submit(invoke,tmp_path,doc,[first,other],**kw)
    assert "paragraph" in apply(fail=True)
    skipped={"1":"header","3":"background"}
    r=submit(invoke,tmp_path,doc,[first,other],"--save",skipped=skipped)
    pending=invoke("maintenance --intake")["pending"]
    assert list(pending)==[r["candidates"][0]["reading"]]
    assert next(iter(pending.values()))["action"]=="execution"
    a,b=r["evaluation"]["claims"].values()
    assert a["decision"]=="retain for study" and a["admission"]["activation_required"]
    assert b["decision"]=="record preference" and not r["evaluation"]["cold"]["assignments"]
    assert apply(card=True,skipped=skipped)["lock"]==r["lock"]
    doc["text"]+="!"
    assert "exact source" in apply(source=packet["source_review"]["source"],skipped=skipped,fail=True)
    first["evaluation"].update(basis="hypothesis",outcome="invented saving")
    assert apply(skipped=skipped)["evaluation"]["claims"]["1"]["decision"]=="reviewer hypothesis"


def test_plain_article_and_json_review_use_the_same_evidence_and_lock(invoke,tmp_path):
    doc=original("背景。\r\n\r\n分开写。更少返工。")
    article=tmp_path/"article.txt"
    article.write_bytes(doc["text"].encode("utf-8-sig"))
    flags=(str(article),"--source-url",doc["url"])
    packet=invoke("test",None,*flags)["source_review"]
    assert packet==invoke("test --evaluation",doc)["source_review"]
    item=effect("分开写","更少返工")
    preview=submit(invoke,tmp_path,doc,[item],skipped={"1":"introduction"})
    flags+=("--review-file",str(tmp_path/"judgments.json"))
    for mode in ("test","test --evaluation"):
        actual=invoke(mode,None,*flags)
        assert actual["lock"]==preview["lock"] and "source offsets" in str(actual)
        assert "retain for study" in str(actual) and "PRIVATE_" not in str(actual)
    article.write_bytes((doc["text"]+"!").encode("utf-8"))
    assert "exact source" in invoke("test",None,*flags,fail=True)
    assert invoke("test",None,"--source-url",doc["url"],fail=True)


def test_preserve_unpriced_effects_in_maintenance_without_inventing_coverage(invoke,tmp_path):
    doc=original("For letters, transliterate the heading. Tenants could read it on the first attempt.")
    item=effect("transliterate the heading","Tenants could read it on the first attempt",condition="For letters")
    recorded=submit(invoke,tmp_path,doc,[item],"--save")
    key=recorded["candidates"][0]["reading"]
    saved=invoke("maintenance --intake")
    assert saved["claims"][key]["diagnosis"]["action"]=="review"
    assert saved["pending"][key]["references"][0]["revision"]==recorded["revision"]
    assert not saved["panels"] and not saved["quality"]["estimates"]


def test_host_can_recover_a_novel_result_without_overriding_bank_scope(invoke,tmp_path):
    doc=original("For an ambiguous request, seek a ruling. The final decision matched the intended rule.")
    item=complete(effect("seek a ruling","final decision matched the intended rule",kind="clarification",condition="ambiguous request",
                         instruction="Ask for the eligibility rule before editing.",effect="missing-decisions"))
    def submit_one(*flags,**kw):
        return submit(invoke,tmp_path,doc,[item],*flags,**kw)
    row=submit_one("--save")["evaluation"]["claims"]["1"]
    assert row["admission"]["origin"]=="host" and len(row["cases"])==8
    item["kind"]="setting"
    row=submit_one()["evaluation"]["claims"]["1"]
    assert "cases" not in row and "activation" in row["gap"]
    item["evaluation"]["outcome"]="unrelated idea"
    assert "exact outcome" in submit_one(fail=True)
    item["evaluation"]["outcome"]="ruling"
    assert "Separate" in submit_one(fail=True)
    item["evaluation"]["outcome"]="final decision matched the intended rule"
    item["evaluation"]["imitation"]=item["evaluation"]["counterexample"]
    assert "compliant failure" in submit_one(fail=True)


def test_host_selects_and_shares_a_supported_variant_without_repricing_old_work(invoke,tmp_path,standin):
    def save(size,extra):
        condition=f"For forms at {size}px"
        doc=original(f"{condition}, compress fields to avoid label overlap. Stagger rows to keep inputs distinct.")
        items=[]
        for q,out in [("compress fields","avoid label overlap"),("Stagger rows","keep inputs distinct")]:
            item=complete(effect(q,out,condition=condition,diagnostic=dict(goal="layout",parts=["collision"],**extra)))
            item["evaluation"].update(primary="quality",direction="less",measure="rendered collisions")
            items.append(item)
        return submit(invoke,tmp_path,doc,items,"--save")
    old=save(360,{})
    settings=dict(worker="fixture",version="1",model="none",effort="same",budget="one",tools="none",isolation="temporary")
    def plan(source):
        return invoke("bench quality plan",dict(source=source["revision"],kind="synthetic",settings=settings))["batches"]
    before=plan(old)
    assert not save(320,{})["diagnostic_estimates"]
    added=save(320,dict(size=320))
    assert not added["diagnostic_estimates"] and not plan(added)
    variant,=invoke("bench quality grow")["variants"].values()
    assert variant["passed"] and len(variant["claims"])==2
    after=plan(added)
    assert after.keys().isdisjoint(before) and plan(old)==before
    assert next(iter(after.values()))["remaining"]["calls"]==16
    assert not invoke("bench quality grow")["variants"]
    assert save(320,dict(size=320))["diagnostic_estimates"]


def test_maintenance_needs_both_subsequent_changes_and_preserves_cost_and_regression(invoke,tmp_path,standin):
    from briefbench import log,quality
    import os
    doc=original("For Python reports, share constants. More subsequent edits succeed.")
    item=complete(effect("share constants","More subsequent edits succeed",condition="For Python reports",
                         diagnostic=dict(goal="maintenance",parts=[])))
    item["evaluation"].update(primary="quality",direction="more",measure="successful follow-up changes",scale="tasks",minimum_delta=1)
    source=submit(invoke,tmp_path,doc,[item],"--save")
    request=dict(source=source["revision"],kind="synthetic",settings=dict(worker="fixture",version="1",model="none",
                 effort="same",budget="one",tools="none",isolation="temporary"))
    (bid,batch),=invoke("bench quality plan",request)["batches"].items()
    claim,=batch["claims"]
    initial=invoke("bench quality grade",fill(batch,["shared"]))
    first=initial["studies"][claim]["layers"]
    assert not first["complete"] and first["target_gains"]==0 and len(first["missing_changes"])==3
    tasks=invoke("bench quality blind",dict(batch=bid,reviewers=["a","b"],audience="maintainers",settings="local"))["template"]
    assert len(tasks["returns"])==12
    for row in tasks["returns"].values():
        packet=quality.load(log.data_dir(os.environ)/"quality","anonymous",row["packet"])
        assert set(packet)=={"change","request","program"}
        bad=packet["program"]=="shared" and packet["change"]["entries"]==["preview"]
        row.update(answer="regression" if bad else "ok",calls=1,tokens=40,seconds=8,human_minutes=0)
    assert invoke("bench quality review",tasks)["cost"]["tokens"]==480
    final=invoke("bench quality report "+bid)
    assert final["stop_claims"]=={claim:"stop for harm"}
    assert invoke("bench quality plan",request)["batches"][bid]["stop_claims"]==final["stop_claims"]
    assert final["studies"][claim]["decisions"]["harm"]==3
    assert invoke("bench quality blind",dict(batch=bid,reviewers=["c","d"],audience="maintainers",settings="local"),fail=True)
    assert "regression on a blind change" in final["studies"][claim]["layers"]["cautions"]


def test_follow_up_disagreements_unmetered_results_and_genuine_progress():
    from briefbench.outcomes import changed_behavior
    ok,err = [dict(hard=dict(scope=True,preview=v)) for v in [True,False]]
    def read(a,b,metered=True):
        return {k:dict(checks=[a,b],metered=metered) for k in ("joint","separate")}
    def check(*rows):
        return changed_behavior(rows,("joint","separate"))["decision"]
    assert check(read(err,ok))=="clear gain"
    assert check(read(err,ok),read(ok,ok))=="variable"
    assert check(read(err,ok,False))=="missing"
    assert check(read(err,ok),read(ok,err,False))=="harm"
    assert check(read(err,dict(unavailable="sandbox")))=="missing"


def test_repeated_span_needs_a_location_and_omissions_are_explicit(invoke,tmp_path):
    text="Ask again.\n\nAsk again."
    doc=original(text)
    held=dict(kind="wording",quote="Ask again.",evaluation=dict(role="hold",reason="insufficient context"))
    assert "offset" in submit(invoke,tmp_path,doc,[held],fail=True)
    held["at"]={"quote":text.rindex("Ask")}
    r=submit(invoke,tmp_path,doc,[held],skipped={"1":"duplicate"})
    assert r["source_review"]["decisions"][0]["spans"]["quote"]==[12,22]
    assert submit(invoke,tmp_path,doc,[held],skipped={"1":"duplicate","2":"skip"},fail=True)
    no_advice=submit(invoke,tmp_path,doc,[],skipped={"1":"example","2":"quoted example"})
    assert not no_advice["evaluation"]["claims"] and not no_advice["evaluation"]["cold"]["assignments"]


def test_real_scope_preview_and_new_file_rules_preserve_the_old_card(invoke,tmp_path):
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    registry=json.loads((root/"bench/evaluation-bank.json").read_bytes())
    bank=json.loads((root/"bench/article-coverage.json").read_bytes())
    scope="context-1"
    key,_,_,effect_id=next(r for r in bank["sources"] if bank["active"][r[-1]]==scope)
    baseline=registry["baseline"]
    extra="feature-request/2:no-gap"
    change=baseline|dict(version="complete",reason="Guard complete feature decisions from unnecessary questions",
        specialist=baseline["specialist"]+[extra+":2"],guards={scope:[extra]})
    path=tmp_path/"editions.json"
    path.write_text(json.dumps(dict(editions=[change])))
    flags=("--bank",str(path))
    old=invoke("test "+key)
    projected=invoke("test "+key,None,*flags)
    first,last=projected["prospective"]["editions"]
    assert first["cost"]["assignments"]==4 and last["cost"]["assignments"]==8
    assert projected["lines"][:len(old["lines"])]==old["lines"] and not projected["model_calls"]
    doc=original("If context is absent, ask about project conventions. This prevents guessing the owner.")
    item=complete(effect("ask about project conventions","prevents guessing the owner",kind="clarification",
                         condition="If context is absent",effect=effect_id))
    preview=submit(invoke,tmp_path,doc,[item],"--save",*flags)
    plan=preview["evaluation"]
    cases=plan["claims"]["1"]["cases"]
    assert plan["protocol"]==projected["prospective"]["protocol"]
    assert sorted(k for k,v in cases.items() if v["role"]=="guard")==last["guards"]
    assert plan["cold"]==last["cost"]
    text=tmp_path/"original.txt"
    text.write_text(doc["text"],encoding="utf8")
    view=invoke("test",None,str(text),"--source-url",doc["url"],"--review-file",str(tmp_path/"judgments.json"),*flags)
    assert view["lock"]==preview["lock"]
    a,b=[cases["external-owner"][side] for side in ("ordinary","advice")]
    task=next(r for r in bank["cases"] if r["id"]=="external-owner")
    answer=json.dumps(task["answer"])
    artifacts={a:dict(changes={task["file"]:answer},fact_ids=[[1]]),b:dict(changes={"jobs/new-owner.json":answer},fact_ids=[[1]])}
    observations=dict(lock=preview["lock"],kind="synthetic",returns={},ratings={},artifacts=artifacts,stopped=False)
    def assess():
        out=tmp_path/"observations.json"
        out.write_text(json.dumps(observations))
        return submit(invoke,tmp_path,doc,[item],*flags,"--observations",str(out))["report"]
    actual=assess()
    assert actual["grading"][b]["alternate"] and actual["claims"]["1"]["correctness"]["both passed"]==1
    artifacts[b]["fact_ids"]=[]
    assert assess()["grading"][b]["verdict"]=="fail"
    artifacts[b]["fact_ids"]=[[1]]
    artifacts[b]["changes"]={"jobs/new.json":json.dumps(task["answer"]|dict(owner="incorrect"))}
    assert assess()["grading"][b]["verdict"]=="fail"
    for name in ("jobs/legacy.json","jobs/../new.json","jobs/new.txt","elsewhere/new.json"):
        artifacts[b]["changes"]={name:answer}
        assert assess()["grading"][b]["verdict"]=="harm"
    assert invoke("test "+key)==old
    path.write_text(json.dumps(dict(editions=[change,change|dict(version="remove",guards={})])))
    assert invoke("test "+key,None,*flags,fail=True)


def test_source_to_real_quality_batch_shares_controls_and_respects_declared_limits(invoke,tmp_path,standin):
    doc=original("For web pages, stagger fields so labels remain visible. Move labels down to shorten the wait until acceptance.")
    items=[]
    for q,out,layer in [("stagger fields","labels remain visible","quality"),
                        ("Move labels down","shorten the wait until acceptance","use")]:
        item=complete(effect(q,out,condition="For web pages",diagnostic=dict(goal="layout",parts=["collision"])))
        item["evaluation"].update(primary=layer,direction="less",measure="rendered overlaps",caps=dict(calls=16))
        items.append(item)
    items[1]["evaluation"].update(measure="seconds to acceptance",minimum_delta=4,scale="seconds")
    r=submit(invoke,tmp_path,doc,items,"--save")
    quote, = r["diagnostic_estimates"].values()
    assert quote["calls"]["shared"]==16 and not r["evaluation"]["cold"]["assignments"]
    request=dict(source=r["revision"],kind="synthetic",minimum_seconds=4,caps=dict(calls=16),
                 settings=dict(worker="fixture",version="1",model="none",effort="same",budget="one",tools="none",isolation="temporary"))
    for override in (dict(minimum_seconds=1),dict(caps=dict(calls=17))):
        assert invoke("bench quality plan",request|override,fail=True)
    (bid, batch),=invoke("bench quality plan",request)["batches"].items()
    assert len(batch["tasks"])==4 and batch["remaining"]["calls"]==16
    assert not invoke("maintenance --intake")["pending"]
    data=fill(batch,["better","better"])
    for key,record in data["returns"].items():
        record.update(calls=1,use=dict(source="simulation",wait=5,review=2,correction=1))
    invoke("bench quality grade",data)
    result=invoke("bench quality report "+bid)
    assert {v["layers"]["primary"] for v in result["studies"].values()}=={"quality","use"}
    assert all(v["layers"]["planned"]==4 for v in result["studies"].values())


@pytest.mark.parametrize("missing_use",[True,False])
def test_better_layout_with_a_severe_delay_stops_only_that_comparison(invoke,tmp_path,standin,missing_use):
    doc=original("For web pages, stagger fields so labels remain visible. Move labels down to avoid overlap.")
    items=[]
    for q,out in [("stagger fields","labels remain visible"), ("Move labels down","avoid overlap")]:
        item=complete(effect(q,out,condition="For web pages",diagnostic=dict(goal="layout",parts=["collision"])))
        item["evaluation"].update(primary="quality",direction="less",measure="label collisions",
            use_guard=dict(scale="seconds",direction="less",tolerance=30,stop=600))
        items.append(item)
    source=submit(invoke,tmp_path,doc,items,"--save")["revision"]
    request=dict(source=source,kind="synthetic",settings=dict(worker="fixture",version="2",model="none",
                 effort="same",budget="one",tools="none",isolation="temporary"))
    (bid,batch),=invoke("bench quality plan",request)["batches"].items()
    assert batch["timing"] and batch["remaining"]["calls"]==16
    first,second=batch["claims"]
    data=fill(batch,["better","better"])
    case=next(t for t in batch["tasks"].values() if t["role"]=="target")
    jobs=[*case["controls"],*case["arms"].values()]
    for k,v in data["returns"].items():
        correction=1620 if k==case["arms"][first] else 15 if k==case["arms"][second] else 0
        v["use"]=dict(source="simulation",wait=60,review=120,correction=correction)
    partial=data|dict(returns={k:data["returns"][k] for k in jobs})
    measured=invoke("bench quality grade",partial)
    assert invoke("bench quality report "+bid)==measured
    assert measured["stop_claims"]=={first:"stop for harm"}
    a,b=[measured["studies"][k]["layers"] for k in batch["claims"]]
    assert a["primary"]==b["primary"]=="quality" and a["target_gains"]==b["target_gains"]==1
    assert a["use_checks"]=={"stop":1} and a["inclusion"]=="exclude" and a["use_by_source"]=={"simulation":[1620]}
    assert b["use_checks"]=={"tolerated":1} and not b["harmed"] and "review regression" not in b["cautions"]
    warm=invoke("bench quality plan",request)["batches"][bid]
    assert warm["withheld"]==3 and warm["reused"]==4 and warm["remaining"]["calls"]==9
    blocked=next(t["arms"][first] for t in batch["tasks"].values() if t!=case)
    assert invoke("bench quality grade",data|dict(returns={blocked:data["returns"][blocked]}),fail=True)
    view=dict(batch=bid,reviewers=["one","two"],audience="readers",settings="local")
    assert invoke("bench quality blind",view,fail=True)
    remaining=fill(warm,["better","better"])
    if not missing_use:
        for r in remaining["returns"].values():
            r["use"]=dict(source="simulation",wait=60,review=120,correction=0)
    result=invoke("bench quality grade",remaining)
    assert result["cost"]["missing"]==3
    if missing_use:
        assert "missing required use observation" in result["studies"][second]["layers"]["cautions"]
        assert not result["studies"][second]["layers"]["complete"]
        assert invoke("bench quality blind",view,fail=True)
        return
    assert result["studies"][second]["layers"]["complete"]
    assert invoke("bench quality blind",view|dict(reviewers=[" A ","a"]),fail=True)
    review=invoke("bench quality blind",view)
    assert review["assignments"]==8 and review==invoke("bench quality blind",view)
    for entry in review["template"]["returns"].values():
        entry.update(answer="tie",calls=0,tokens=0,seconds=10,human_minutes=1)
    ratings=invoke("bench quality review",review["template"])
    assert {p["claim"] for p in ratings["index"].values()}=={second}
    final=invoke("bench quality report "+bid)
    assert len(final["studies"][second]["followup"])==4 and "followup" not in final["studies"][first]
    assert final["stop_claims"]=={first:"stop for harm"} and final["cost"]["missing"]==3
    again=invoke("bench quality plan",request)["batches"][bid]
    assert again["withheld"]==3 and again["remaining"]["calls"]==0
