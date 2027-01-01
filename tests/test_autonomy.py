"""Independent actions: remove promotion, remove coverage, change the decision, hide a failure."""
import json
from pathlib import Path

import pytest

from briefbench import activation,admission,paired_session,research
from test_host_reading import complete,effect,original,submit
from test_outcome_panel import design,write
from test_quality import invoke
from test_research import worth,question,review_fixture,contrast_vote


def test_separate_world_facts_from_claims_before_history_and_review_unselected_passages(invoke,tmp_path):
    problem = "For invoices, three adjustments were omitted."
    separate = original(problem)
    separate["url"]="https://example.invalid/b"
    source = submit(invoke,tmp_path,separate,[],"--save",skipped={"1":"record, no instruction"})
    ground = dict(work=dict(source=source["revision"],task="invoices",loss="three adjustments were omitted"),
                  link="Unreconciled invoices may omit amended items",against="The system may already reconcile automatically")
    doc = original("In handoffs, flag unresolved items.\n\nA story about accounting.")
    item = complete(effect("flag unresolved items","fewer missed adjustments",condition="In handoffs",
                           value=worth(ground=ground,opportunity="observed"),panel="handoffs"))
    item["evaluation"].update(basis="hypothesis",timing="before")
    base = submit(invoke,tmp_path,doc,[item],"--save",skipped={"2":"commentary"})
    decision = base["evaluation"]["claims"]["1"]["research"]
    assert decision["value"]=="investigate" and decision["loss_lead"]
    assert decision["attribution"]=="hypothesis" and decision["observed_frequency"] is None
    assert base["evaluation"]["audit"]["inspect_unselected"][0]==doc["text"].index("A story")
    private=tmp_path/"judgments.json"
    review=json.loads(private.read_bytes())
    review["initial"]=base["revision"]
    result=invoke("bench article",doc,"--review-file",write(private,review),"--summary")
    assert result["source_review"]["changes"]==dict(retained=[1],displaced=[],added=[])
    assert not result["preview_picks"] and result["agenda"][0]["action"]=="repair coverage"
    item["evaluation"]["timing"]="after"
    late=submit(invoke,tmp_path,doc,[item],skipped={"2":"commentary"})
    assert late["evaluation"]["claims"]["1"]["research"]["rule"]=="after"
    ground["work"]["loss"]="daily catastrophic loss"
    assert "Locate" in submit(invoke,tmp_path,doc,[item],fail=True,skipped={"2":"commentary"})


def test_no_fictional_funding_and_no_stealth_action(invoke,tmp_path):
    doc,item,bank=design()
    def evaluate(*flags,fail=False):
        return submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"tasks.json",bank),*flags,
                      skipped={"1":"work"},fail=fail)
    item["value"].update(frequency="recurring",stakes="severe")
    ground=item["value"].pop("ground")
    result=evaluate()
    assert result["evaluation"]["claims"]["1"]["research"]["rule"]=="unanchored" and not result["preview_picks"]
    item["value"].update(ground=ground,opportunity="observed")
    assert not evaluate()["preview_picks"]
    item["value"]["opportunity"]="plausible"
    assert review_fixture(evaluate,bank,item)["preview_picks"]==["1"]
    item["instruction"]="Check each obligation then change all the terms."
    assert not evaluate()["preview_picks"]
    del item["instruction"]
    item["value"]["ground"]["work"]["task"]=item["quote"]
    assert "promotional" in evaluate(fail=True)


def test_sensitivity_changes_economic_choice_without_assuming_prevalence(invoke,tmp_path):
    doc,item = question()
    item["evaluation"].pop("minimum_wins",None)
    item["evaluation"].update(primary="use",scale="minutes",direction="less",minimum_delta=1,minimum_gains=2,
        measure="minutes until accepted delivery",minimum="one minute each")
    economics = item["value"]["sensitivity"] = dict(unit="minutes",benefit=7,penalty=3,overhead=1,low=0.05,high=0.3)
    def compare():
        return submit(invoke,tmp_path,doc,[item])["evaluation"]["claims"]["1"]["research"]
    low=compare()
    assert low["value"]=="deprioritize" and low["sensitivity"]["break_even"]==pytest.approx(.4)
    economics["high"]=.7
    assert compare()["sensitivity"]["choice"]=="conditional"
    economics["low"]=.6
    assert compare()["sensitivity"]["choice"]=="positive throughout"
    economics["unit"]="tokens"
    assert "cost unit" in submit(invoke,tmp_path,doc,[item],fail=True)


def test_scope_treatment_channels_and_actual_activation_are_independent(invoke,tmp_path):
    doc,item,bank=design()
    doc["text"]=doc["text"].replace(item["quote"],"Activate /inspect")
    a=dict(host="fixture",version="v1",model="base",effort="normal",tools=["read"],steps=["work"],command="none",system="none")
    item.update(kind="command",quote="Activate /inspect",operation=dict(ordinary=a,advice=a|dict(command="/inspect")))
    path=write(tmp_path/"work.json",bank)
    def submit_one(*options,fail=False):
        return submit(invoke,tmp_path,doc,[item],"--bank",path,*options,skipped={"1":"work"},fail=fail)
    frozen=submit_one("--save")
    assert frozen["preview_picks"]==[] and frozen["prepare_picks"]==["1"]
    chosen=("--review-file",str(tmp_path/"judgments.json"),"--bank",path,"--pick","1")
    design_plan=invoke("bench article",doc,*chosen,"--plan","--prepare")
    assert all(m["ordinary"]["packet"]==m["advice"]["packet"] for m in design_plan["materials"]["tasks"].values())
    assert "No executable" in invoke("bench article",doc,*chosen,"--approve","anything",fail=True)
    cases=frozen["evaluation"]["claims"]["1"]["cases"]
    artifacts = {c[s]:dict(changes={"result.json":json.dumps({"count":1 if s=="ordinary" and c["role"]=="target" else 2})})
                 for c in cases.values() for s in ("ordinary","advice")}
    obs=dict(kind="synthetic",stopped=False,lock=frozen["lock"],artifacts=artifacts,returns={},ratings={},
             costs={k:dict(calls=1,tokens=15,seconds=3) for k in artifacts})
    def report(fail=False):
        r=submit_one("--observations",write(tmp_path/"obs.json",obs),fail=fail)
        return r if fail else r["report"]["claims"]["1"]
    missing=report()
    assert missing["target_gains"] is None and not missing["complete"]
    obs["activation"] = {k:"triggered" for k in artifacts}
    assert "without activation labels" in report(True)
    del obs["activation"]
    obs["traces"] = {}
    for case in cases.values():
        for side,settings in item["operation"].items():
            job=case[side]
            obs["traces"][job]=dict(run=job,settings=settings,usage=obs["costs"][job],product=paired_session.digest(artifacts[job]),
                events=[dict(factor="command",observed=settings["command"],status="applied")])
    result=report()
    assert result["threshold_met"] and result["conclusion"]["basis"]=="simulation only"
    obs["traces"][job]["events"][0]["status"]="failed"
    assert report()["target_gains"] is None
    item["operation"]["advice"]["model"]="another"
    assert "Isolate" in submit_one(fail=True)


def test_supplied_worker_matches_shared_operation_settings(invoke,tmp_path):
    doc,item,bank = design()
    doc["text"] = doc["text"].replace(item["quote"],"Activate /inspect")
    worker = bank["supplied_worker"] = dict(agent="fixture",version="v1",model="base",effort="normal")
    a = dict(host="fixture",version="v1",model="base",effort="normal",tools=[],steps=[],command="none",system="none")
    item.update(kind="command",quote="Activate /inspect",operation=dict(ordinary=a,advice=a|dict(command="/inspect")))
    def freeze(**options):
        return submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"work.json",bank),"--save",
                      skipped={"1":"work"},**options)
    assert freeze()["prepare_picks"]==["1"]
    for field in worker:
        original = worker[field]
        worker[field] = "other"
        assert "disagree on shared" in freeze(fail=True)
        worker[field] = original
    # An intentional model comparison keeps the ordinary model as the worker default.
    item["operation"]["advice"] = a|dict(model="another")
    item["kind"] = "setting"
    item["quote"] = "Use another model"
    doc["text"] = doc["text"].replace("Activate /inspect",item["quote"])
    assert freeze()["prepare_picks"]==["1"]


def test_placement_and_source_translation_remain_visible(invoke,tmp_path):
    doc,item,bank = design()
    item.update(placement="before",instruction="Check every obligation.",
                rendering=dict(preserved="verify obligations",excluded="no second output",risk="each and every ambiguity"))
    path=write(tmp_path/"p.json",bank)
    plan = submit(invoke,tmp_path,doc,[item],"--bank",path,"--save",skipped={"1":"work"})
    row=plan["evaluation"]["claims"]["1"]
    assert row["prefix"] and row["admission"]["rendering"]
    assert row["research"]["blockers"]==[row["research"]["investment"]["basis"]]
    assert plan["prepare_picks"]==["1"] and not plan["preview_picks"]
    item["placement"]="system"
    held = submit(invoke,tmp_path,doc,[item],"--bank",path,skipped={"1":"work"})
    assert not held["preview_picks"] and not held["evaluation"]["cold"]["assignments"]
    assert "activation" in str(held["evaluation"]["agenda"])


def test_posthoc_idea_keeps_origin_but_cannot_recount_seen_work_or_numeric_variants(invoke,tmp_path):
    doc,item,bank = design()
    cases=bank["panels"]["amendments"]["cases"]
    for c in cases:
        c["prompt"] += " Refer to entry 12."
    def send(*flags):
        return submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"p.json",bank),*flags,skipped={"1":"work"})
    earlier=send("--save")
    assert earlier["evaluation"]["cold"]["assignments"]==8
    item["evaluation"].update(timing="after",outcome="fewer disputed entries")
    discovery=send("--save")
    assert not discovery["evaluation"]["cold"]["assignments"]
    item["evaluation"]["timing"]="before"
    def followup(*flags):
        path=tmp_path/"judgments.json"
        review=json.loads(path.read_bytes())
        review.update(initial=discovery["revision"],candidates=[item])
        return invoke("bench article",doc,"--review-file",write(path,review),"--bank",write(tmp_path/"p.json",bank),*flags)
    held=followup()
    assert not held["preview_picks"] and "Link the original" in str(held["evaluation"]["agenda"])
    item["exposed"]=[earlier["lock"]]
    for c in cases:
        c["prompt"]=c["prompt"].replace("12","674")
    held=followup()
    assert "Previously exposed" in str(held["evaluation"]["agenda"]) and not held["evaluation"]["cold"]["assignments"]
    for c,new in zip(cases,["Two unsigned amendments and one rescinded. Count outstanding obligations.",
            "How many new duties are left from an order of five after three discharges?",
            "Total the two entries left after a waiver.","Count all items except cancelled orders out of two active orders."]):
        c["prompt"]=new
    assert review_fixture(followup,bank,item)["preview_picks"]==["1"]


def test_large_sources_keep_every_decision_without_repeating_history_and_fingerprints(invoke,tmp_path):
    doc=original("Background.\n\nKeep the task private. Another note.\n\nLimitations.\n\nEnd.")
    start=invoke("bench article",doc,"--summary")["source_review"]
    assert start["paragraphs"]==4 and start["passages"]==5
    review=start["review"]|dict(sections=[[1,1,"heading"],[2,2,"scope notes"],[3,3,"limitations"],[4,4,"footer"]],
          candidates=[dict(quote="Keep the task private",kind="wording",evaluation=dict(role="requirement",reason="binding"))])
    def submit_review(*args,fail=False):
        return invoke("bench article",doc,"--review-file",write(tmp_path/"host.json",review),*args,fail=fail)
    brief=submit_review("--summary")
    full=submit_review()
    assert brief["lock"]==full["lock"] and brief["closed"]=={"requirement":["1"]}
    assert "decisions" not in brief["source_review"] and full["source_review"]["assigned"]==1
    assert full["source_review"]["skipped"]==3 and full["source_review"]["covered_by_section"]==1
    sections=review["sections"]
    review["sections"]=[[1,4,"background"]]
    assert "Split section" in submit_review("--seal",fail=True)
    review["skipped"]={"1":"heading","3":"scope","4":"footer"}
    assert "Unassigned passages" in submit_review("--seal",fail=True)
    review["remaining"]={str(doc["text"].index("Another note")):"not a second intervention"}
    assert submit_review("--seal")["sealed"]
    del review["remaining"]
    review["skipped"]={}
    review["sections"]=sections
    review["sections"].append([2,3,"same"])
    assert "overlap" in submit_review(fail=True)
    review["sections"].pop()
    review["sections"].pop()
    assert "every paragraph" in submit_review(fail=True)


def test_unresolved_passage_holds_its_claim_but_preserves_other_work(invoke,tmp_path):
    doc,item,bank=design()
    second=item|dict(quote="List superseded clauses")
    doc["text"]+=" A second recommendation is possible.\n\n"+second["quote"]+"."
    result=submit(invoke,tmp_path,doc,[item,second],"--bank",write(tmp_path/"tasks.json",bank),
                  "--save",skipped={"1":"task context"})
    assert result["source_review"]["unassigned"] and result["prepare_picks"]==["2"]
    assert "unassigned passage" in result["evaluation"]["claims"]["1"]["research"]["blockers"]
    assert result["evaluation"]["cold"]["assignments"]==8


def test_check_the_goal_when_prose_mentions_an_output_without_rewarding_its_presence(invoke,tmp_path):
    doc,item,bank=design()
    def issues(text):
        item["evaluation"]["measure"]=text
        bank.pop("decisions",None)
        def send(*flags):
            return submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"task.json",bank),
                          *flags,skipped={"1":"task context"})
        return send("--summary")
    result=issues("correct findings, including unresolved questions when the sources are inconclusive")
    assert result["prepare_picks"]==["1"] and result["questions"]["1"]["inspect_measure"]==["measure"]
    for metric in ("number of citations","whether the agent provides evidence","outputs that display metadata",
                   "how many footnotes a draft lists","fraction of replies in which a footnote appears",
                   "share of reports where a diagram was included","附有示意图的答复比例",
                   "Anteil der Berichte, die eine Grafik enthalten","whether each response attaches a diagram",
                   "every notice displays a legend","share of reports that correctly display a legend",
                   "显示图例且格式正确的答复比例","proportion de notices où une légende est affichée",
                   "porcentaje de fichas que muestran una leyenda"):
        assert not issues(metric)["prepare_picks"]
    for metric in ("share of reports where an incorrect diagram was included","含有误导性图示的答复比例",
                   "reports that use the destination the sender meant","reports that include the correct final amount",
                   "porcentaje de fichas que muestran una leyenda incorrecta",
                   "Anteil der Berichte, die eine falsche Grafik enthalten"):
        assert issues(metric)["prepare_picks"]==["1"]


def test_a_second_benefit_cannot_replace_the_action_in_the_worker_packet(invoke,tmp_path):
    doc,item,bank=design()
    benefit="The method also saves review time"
    doc["text"]+="\n\n"+benefit+"."
    timed=item["evaluation"]|dict(outcome="less time until acceptance",primary="use",scale="minutes",minimum_delta=1,
        minimum_gains=2,minimum="one minute",direct_use=True,direction="less",measure="minutes until acceptance")
    timed.pop("minimum_wins")
    extra=item|dict(quote=benefit,evaluation=timed)
    bank["panels"]["amendments"]["endpoints"][timed["measure"]]=dict(primary="use",checks=["use/minutes"])
    def plan():
        return submit(invoke,tmp_path,doc,[item,extra],"--bank",write(tmp_path/"p.json",bank),skipped={"1":"work"})
    held=plan()
    assert held["prepare_picks"]==["1"] and "quote the action" in str(held["evaluation"]["claims"]["2"])
    extra["quote"]=item["quote"]
    timed.pop("timing")
    timed.update(basis="posted",outcome=benefit)
    shared=plan()
    assert shared["prepare_picks"]==["1","2"] and shared["evaluation"]["cold"]["assignments"]==8
    second=shared["evaluation"]["claims"]["2"]
    assert second["research"]["use_plan"]["observations"]==8
    assert all(c["advice"]==shared["evaluation"]["claims"]["1"]["cases"][k]["advice"]
               for k,c in second["cases"].items())


def test_present_field_is_insufficient_without_a_discriminating_value_and_reading(invoke,tmp_path):
    doc,item,bank=design()
    case=bank["panels"]["amendments"]["cases"][0]
    case["hard"]["accepted"]=[True]
    case["alternative"]["accepted"]=True
    case["imitation"]={"accepted":False}
    def send(*args):
        return submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"p.json",bank),*args,skipped={"1":"work"})
    held=send("--summary")
    assert held["questions"]["1"]["investment"]["missing"]==["orders"] and not held["cold"]["assignments"]
    case["probes"]=[dict(answer=dict(count=1,accepted=True),expected="fail")]
    review_fixture(send,bank,item)
    vote=bank["decisions"]["1"]["examples"]["orders"]["contrast"]
    vote["better"]="first" if vote["better"]=="second" else "second"
    held=send("--summary")
    assert not held["preview_picks"] and "contrast" in held["questions"]["1"]["investment"]["basis"]


def test_one_bad_decision_and_a_second_wording_do_not_buy_or_cancel_another_pick(invoke,tmp_path):
    doc,item,bank=design()
    more=item|dict(quote="Verify the duties one by one")
    doc["text"]+="\n\n"+more["quote"]+"."
    def send(*args):
        return submit(invoke,tmp_path,doc,[item,more],"--bank",write(tmp_path/"panel.json",bank),*args,skipped={"1":"work"})
    ready=review_fixture(send,bank,item,also=("2",))
    assert ready["evaluation"]["cold"]["assignments"]==8
    alt=ready["evaluation"]["claims"]["2"]["research"]
    assert alt["alternative_to"]=="1"
    notes=bank["decisions"]
    notes["2"]=dict(pin=alt["investment"]["pin"],path="compare",reason="Incomplete note")
    result=send("--summary")
    assert result["preview_picks"]==["1"] and result["cold"]["assignments"]==8
    issue=result["questions"]["2"]["investment"]
    assert issue["path"]=="invalid" and "Pick 2" in issue["basis"] and "change_on" in issue["basis"]
    notes["1"]=dict(pin=notes["1"]["pin"],path="rescore",reason="Use retained products")
    result=send("--summary")
    assert not result["preview_picks"] and not result["cold"]["assignments"]
    assert result["questions"]["1"]["incremental_model_calls"]==0
    notes["1"]["path"]="transfer"
    assert not send("--summary")["cold"]["assignments"]


def test_compare_needs_a_decision_and_an_instrument_for_the_actual_endpoint(invoke,tmp_path):
    doc,item,bank=design()
    def send(*args):
        return submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"panel.json",bank),*args,skipped={"1":"work"})
    review_fixture(send,bank,item)
    note=bank["decisions"]["1"]
    for suffix in (""," exactly"):
        bank["decisions"]["1"]=note|dict(reason=item["value"]["if_yes"]+suffix)
        assert "beyond copying" in send("--summary")["questions"]["1"]["investment"]["basis"]
    for field in ("gap","reason","limit","fit","closest"):
        bank["decisions"]["1"]=note|{field:"Unrelated assertion"}
        assert not send("--summary")["preview_picks"]
    item["evaluation"]["measure"]="time to approve a contract"
    bank.pop("decisions")
    send("--save")
    packet=send("--pick","1","--plan","--prepare")
    assert all(not ids for ids in packet["target_checks"].values())
    new=item["evaluation"]["measure"]
    bank["decisions"]={"1":note|dict(pin=packet["investment"]["pin"],measure=new,fit=note["fit"].replace(note["measure"],new))}
    result=send("--summary")
    assert not result["preview_picks"] and "endpoint" in result["questions"]["1"]["investment"]["basis"]


def test_cost_follows_measurement_and_opposing_predictions_not_aliases(invoke,tmp_path):
    doc,item,bank=design()
    alias="accepted counts"
    second=item|dict(quote="Rebuild totals from the final order",evaluation=item["evaluation"]|dict(
                     measure=alias,harm="Prior totals may be reported as final"))
    doc["text"]+="\n\n"+second["quote"]+"."
    endpoints=bank["panels"]["amendments"]["endpoints"]
    endpoints[alias]=endpoints[item["evaluation"]["measure"]]
    def send(*args):
        return submit(invoke,tmp_path,doc,[item,second],"--bank",write(tmp_path/"p.json",bank),*args,skipped={"1":"work"})
    frozen=review_fixture(send,bank,item,also=("2",))
    assert frozen["evaluation"]["cold"]["assignments"]==8
    prepared=send("--pick","2","--plan","--prepare")
    notes=bank["decisions"]
    notes["1"]["examples"]["orders"]["forecast"]="gain"
    other=notes["2"]=json.loads(json.dumps(notes["1"]))
    other.update(pin=prepared["investment"]["pin"],action=second["quote"],measure=alias,
                 fit=other["fit"].replace(other["measure"],alias))
    for name in prepared["contrasts"]:
        entry=other["examples"][name]
        entry["contrast"]=contrast_vote(prepared,name,entry["excerpt"])
    held=send("--summary")
    assert held["questions"]["2"]["alternative_to"]=="1" and held["cold"]["assignments"]==8
    other["examples"]["orders"]["forecast"]="tie"
    assert send("--summary")["cold"]["assignments"]==8
    for key,step in (("1","Check each obligation"),("2","Rebuild totals")):
        notes[key]["examples"]["orders"]["witness"]=dict(step=step,trigger="cancelled",boundary="intact")
        notes[key]["fit"]+=" The step "+step+" handles a cancelled item, unlike the intact guard."
    both=send("--summary")
    assert both["preview_picks"]==["1","2"] and both["cold"]["assignments"]==12
    assert both["questions"]["2"]["different_predictions"]=={"1":["orders"]}
    assert both["questions"]["2"]["incremental"]["assignments"]==4
    assert both["questions"]["2"]["estimate"]["assignments"]==8
    claims=send()["evaluation"]["claims"]
    for name,c in claims["1"]["cases"].items():
        assert c["ordinary"]==claims["2"]["cases"][name]["ordinary"]
        assert c["advice"]!=claims["2"]["cases"][name]["advice"]
    assert claims["1"]["criteria"]!=claims["2"]["criteria"]
    other["examples"]["orders"]["witness"]["trigger"]="Count"
    other["fit"]+=" Count is common to orders and closed."
    other["examples"]["orders"]["witness"]["boundary"]="closed"
    rejected=send("--summary")
    assert rejected["preview_picks"]==["1"] and rejected["cold"]["assignments"]==8
    assert "without that trigger" in rejected["questions"]["2"]["investment"]["basis"]


def test_use_has_its_own_instrument_and_budget(invoke,tmp_path):
    doc,item,bank=design()
    spec=item["evaluation"]
    spec.pop("minimum_wins")
    spec.update(primary="use",scale="minutes",minimum_delta=1,minimum_gains=2,minimum="one minute",
                direct_use=True,direction="less",measure="minutes to correct acceptance")
    endpoint=dict(primary="use",checks=["hard/count"])
    bank["panels"]["amendments"]["endpoints"]={spec["measure"]:endpoint}
    def send(*args):
        return submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"p.json",bank),*args,skipped={"1":"work"})
    for wrong in ("hard/count","use/seconds"):
        endpoint["checks"]=[wrong]
        assert not send("--summary")["cold"]["assignments"]
    endpoint["checks"]=["use/minutes"]
    ready=review_fixture(send,bank,item)
    row=ready["evaluation"]["claims"]["1"]
    plan=row["research"]["use_plan"]
    assert plan["observations"]==8 and plan["minutes"] is None and row["readers_per_answer"]==1
    # The scheduler returns a scope and possibly an approval token. It is not a reading envelope.
    controls=invoke("bench article",doc,"--review-file",str(tmp_path/"judgments.json"),"--bank",str(tmp_path/"p.json"),
                    "--pick","1","--controls","--plan")
    assert controls["use_plan"]==plan and controls["model_calls"]==0 and "approval" not in controls
    assert bank["decisions"]["1"]["examples"]["orders"]["check"]=="use/minutes"


def test_blind_comparison_needs_a_criterion_and_a_working_contrast(invoke,tmp_path):
    doc,item,bank=design("blind")
    def send(*args):
        return submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"p.json",bank),*args,skipped={"1":"work"})
    review_fixture(send,bank,item)
    vote=bank["decisions"]["1"]["examples"]["orders"]["contrast"]
    vote["better"]="first" if vote["better"]=="second" else "second"
    held=send("--summary")
    assert not held["preview_picks"] and "contrast" in held["questions"]["1"]["investment"]["basis"]
    bank.pop("decisions")
    cases=bank["panels"]["amendments"]["cases"]
    for c in cases:
        c["rubric"]="Ignore "+item["evaluation"]["measure"]+"; reward pleasant tone."
    assert not send("--summary")["cold"]["assignments"]
    item["evaluation"]["measure"]="number of applications approved within a day"
    bank["panels"]["amendments"]["endpoints"]={item["evaluation"]["measure"]:dict(primary="correctness",checks=["rubric"])}
    mismatch=send("--summary")
    assert mismatch["questions"]["1"]["investment"]["missing"]==["orders","tally"]
    assert not mismatch["cold"]["assignments"]
