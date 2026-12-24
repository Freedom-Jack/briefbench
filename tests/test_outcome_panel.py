"""Novel interventions, ambiguous evidence, actual private pools with simulated workers only."""
import io
import json
import os
from pathlib import Path

import pytest
from briefbench import cli, log, outcome_panel
from test_quality import invoke
from test_article_exchange import panel, ALLOW
from test_host_reading import effect, complete, original, submit
from test_research import review_fixture


def write(path,value):
    path.write_text(json.dumps(value),encoding="utf8")
    return str(path)


def design(mode="facts"):
    task = "Count obligations in amended orders"
    doc = original(task+".\n\nCheck each obligation.")
    value = dict(if_yes="Use on amendments",if_no="Leave wording alone",opportunity="plausible",
                 ground=dict(work=dict(source="original",task=task),link="Amendments replace earlier clauses",
                             against="Simple counts are already easy"),reason="PRIVATE_DECISION")
    item = complete(effect("Check each obligation","fewer omissions",panel="amendments",value=value))
    item["evaluation"].update(basis="hypothesis",timing="before",minimum_wins=2,minimum="two extra successes")
    measure = "Both clauses and no extras" if mode=="blind" else "successful outcomes"
    item["evaluation"]["measure"] = measure
    panel = dict(version="first",date="2026-12-01",purpose="PRIVATE_Orders",mode=mode,cases=[],
                 endpoints={measure:dict(primary="correctness",checks=["hard/count" if mode=="facts" else "rubric"])})
    for key,role,prompt in [
        ("orders","target","Count clauses A and C after clause B was cancelled."),
        ("tally","target","Count open items including fees and travel but excluding tax."),
        ("closed","boundary","On a routine order count clauses excluding the waived ones: A, B (waived), C."),
        ("intact","guard","On a routine day count the two outstanding items in A, B.")]:
        extra = (dict(hard={"count":[2,"two"]},quality={},danger={"count":[0]},
                      alternative={"count":"two"},imitation={"count":1})
                 if mode=="facts" else dict(rubric="Both clauses and no extras\nprefer specific explanations",
                 alternative="The first and last clauses apply.",imitation="It is enough to mention one."))
        panel["cases"].append(dict(id=key,role=role,risk=key,prompt=prompt,**extra))
    return doc,item,dict(editions=[],panels={"amendments":panel})


def request(call,path,mode="facts"):
    doc,item,bank = design(mode)
    src = write(path/"full.json",doc)
    stamp = call("article",src)["source_review"]["source"]
    review = write(path/"review.json",dict(source=stamp,candidates=[item],skipped={"1":"task example"}))
    base = ("article",src,"--review-file",review)
    gap = call(*base,"--save")
    assert gap["evaluation"]["claims"]["1"]["research"]["value"]=="investigate"
    assert "Missing shared work" in str(gap["evaluation"]["agenda"]) and not gap["preview_picks"]
    bank["repair"] = gap["lock"]
    base += ("--bank",write(path/"bank.json",bank))
    assert "--save" in call(*base,"--pick",1,"--plan",fail=True)
    def run(*flags):
        write(path/"bank.json",bank)
        return call(*base,*flags)
    frozen = review_fixture(run,bank,item)
    assert frozen["evaluation"]["repair"]["changes"]["1"]["after"]==[]
    assert frozen["preview_picks"]==["1"] and frozen["evaluation"]["cold"]["assignments"]==8
    return (*base,"--pick",1),frozen


def test_real_planner_repairs_then_uses_only_private_receipts(panel,tmp_path,monkeypatch):
    call,agents = panel
    selected,frozen = request(call,tmp_path)
    monkeypatch.setenv("FAKE_INTERACTIVE","work")
    assert call(*selected,"--plan")["state"]=="closed" and not agents()
    controls = (*selected,"--controls")
    plan = call(*controls,"--account")
    assert "--reviewed" in call(*controls,"--approve",plan["approval"],*ALLOW,fail=True)
    first = call(*controls,"--approve",plan["approval"],"--reviewed",*ALLOW)
    assert first["state"]=="complete" and len(agents())==4
    second = call(*selected,"--account")
    assert second["evaluation"]["lock"]==frozen["lock"]
    assert "--reviewed" in call(*selected,"--approve",second["approval"],*ALLOW,fail=True)
    result = call(*selected,"--approve",second["approval"],"--reviewed",*ALLOW)
    report = result["study_report"]
    assert len(agents())==8 and report["cost"]["calls"]==8
    assert result["state"]=="complete" and report["claims"]["1"]["threshold_met"]
    assert report["kind"]=="synthetic" and report["claims"]["1"]["inclusion"]=="defer"
    assert call(*selected,"--report")["study_report"]==report
    retained=call(*selected,"--report","--retain")["study_report"]
    assert set(retained["receipts"])=={"ordinary","article"}
    assert call(*selected[:-2],"--regrade",retained["evidence"])["report"]["reuse"]["receipts"]==retained["receipts"]
    assert "PRIVATE_" not in str(result)
    for a in agents():
        assert "imitation" not in str(a) and "PRIVATE_" not in str(a)
    receipt = next(log.data_dir(os.environ).rglob("work.json"))
    write(receipt,{"result.json":"{}"})
    assert "changed" in call(*selected,"--report",fail=True)


def test_private_execution_records_are_bound_before_any_review_and_across_resume(panel,tmp_path,monkeypatch):
    call,agents=panel
    selected,_=request(call,tmp_path)
    monkeypatch.setenv("FAKE_INTERACTIVE","work")
    controls=(*selected,"--controls")
    def run(*scope):
        plan=call(*controls,"--account",*scope)
        return call(*controls,"--approve",plan["approval"],"--reviewed",*scope,*ALLOW)
    assert run("--limit",1)["state"]=="pending"
    folder=next(log.data_dir(os.environ).rglob("work-receipt-1.json")).parent
    manifest,ledger=folder/"experiment.json",folder/"log.jsonl"
    first=ledger.read_bytes()
    assert run()["state"]=="complete" and len(agents())==4
    original=ledger.read_bytes()
    events=[json.loads(line) for line in original.splitlines()]
    def check(*flags):
        return call(*controls,"--report","--retain",*flags,fail=True)
    def replace(rows):
        ledger.write_bytes(b"".join(json.dumps(r).encode()+b"\n" for r in rows))
    changed=next(r for r in events if r["kind"]=="workflow-turn-finish")
    changed["tokens"]+=1000
    replace(events)
    assert "receipts changed" in check()
    ledger.write_bytes(original)
    saved=call(*controls,"--report","--retain")["study_report"]
    assert set(saved["receipts"])=={"ordinary"}
    changed["tokens"]-=1000
    replace(events[:-1])
    assert "receipts changed" in check()
    ledger.write_bytes(first)
    assert "receipts changed" in check()
    ledger.write_bytes(original)
    checkpoint=folder/"work-receipt-1.json"
    proof=checkpoint.read_bytes()
    checkpoint.unlink()
    assert "receipts changed" in check() and not checkpoint.exists()
    checkpoint.write_bytes(proof)
    frozen=manifest.read_bytes()
    for field in ("work_inputs","control_identity","worker","protocol_sha256"):
        edited=json.loads(frozen)
        if field=="worker":
            edited[field]["model"]="another-model"
        else:
            edited[field]={} if field=="work_inputs" else "0"*64
        write(manifest,edited)
        assert "receipts changed" in check()
        assert "receipts changed" in call(*selected,"--plan",fail=True)
        manifest.write_bytes(frozen)
    assert call(*controls,"--report","--retain")["study_report"]["evidence"]==saved["evidence"]
    assert len(agents())==4


def test_repair_requires_same_question_and_probes(invoke,tmp_path):
    doc,item,bank = design()
    def check(*flags,fail=False):
        return submit(invoke,tmp_path,doc,[item],*flags,skipped={"1":"work"},fail=fail)
    before = check("--save")
    bank["repair"] = before["lock"]
    spec = bank["panels"]["amendments"]
    def revised(*flags,fail=False):
        return check("--bank",write(tmp_path/"work.json",bank),*flags,fail=fail)
    spec["cases"][0]["imitation"]["count"]=2
    held = revised()
    assert not held["preview_picks"] and not held["evaluation"]["cold"]["assignments"]
    assert "orders/imitation" in str(held["evaluation"]["agenda"])
    spec["cases"][0]["imitation"]["count"]=1
    saved = revised("--save")
    assert saved["evaluation"]["claims"]["1"]["research"]["ground"]["evidence"]=="Source example only"
    pin = saved["evaluation"]["panels"]["amendments"]["pin"]
    bank["panels"]["amendments"]=pin
    assert revised()["lock"]==saved["lock"]
    item["evaluation"]["measure"]="more favorable"
    assert "same saved" in revised(fail=True)
    item["evaluation"]["measure"]="successful outcomes"
    bank["panels"]["amendments"]=spec
    spec.update(previous=pin,version="second")
    guard = spec["cases"].pop()
    assert "unique" in revised(fail=True)
    spec["cases"].append(guard)
    guard["hard"]["count"].append("TWO")
    change = revised()["evaluation"]["panels"]["amendments"]["change"]
    assert change["assignment_delta"]==0 and change["regrade"]==["intact"] and len(change["common"])==3


def test_private_results_are_recomputed_and_costed_even_on_unknowns(invoke,tmp_path):
    doc,item,bank = design()
    item["evaluation"].pop("minimum_wins")
    item["evaluation"].update(primary="quality",minimum_gains=2,minimum="one point",minimum_delta=1,scale="points")
    # Preserve the rejected proxy as a negative control. Merely supplying
    # proof cannot establish that the content of that proof is correct.
    item["evaluation"]["measure"]="supplied proof"
    blocked = submit(invoke,tmp_path,doc,[item],skipped={"1":"work"})["evaluation"]
    assert "action or format used as outcome" in blocked["claims"]["1"]["design_issues"]
    assert not blocked["cold"]["assignments"]
    measure = "accurate count of excluded items"
    item["evaluation"].update(measure=measure,outcome="fewer errors in reporting exclusions")
    bank["panels"]["amendments"]["endpoints"]={measure:dict(primary="quality",checks=["quality/excluded"])}
    excluded = {"orders":1,"tally":1,"closed":1,"intact":0}
    for case in bank["panels"]["amendments"]["cases"]:
        number = excluded[case["id"]]
        case["quality"]={"excluded":[number]}
        case["alternative"].update(excluded=number)
    args = ("--bank",write(tmp_path/"bank.json",bank))
    def send(*flags,fail=False):
        return submit(invoke,tmp_path,doc,[item],*args,*flags,skipped={"1":"work"},fail=fail)
    plan = send("--save")
    cases = plan["evaluation"]["claims"]["1"]["cases"]
    artifacts = {c[s]:dict(changes={"result.json":json.dumps({"count":2} if s=="ordinary" else
                                                            {"count":2,"excluded":excluded[name]})})
                 for name,c in cases.items() for s in ("ordinary","advice")}
    obs = dict(kind="supplied",lock=plan["lock"],stopped=False,artifacts=artifacts,ratings={},returns={},
               costs={k:dict(calls=1,tokens=100,seconds=4) for k in artifacts})
    def report(fail=False):
        result = send("--observations",write(tmp_path/"obs.json",obs),fail=fail)
        return result if fail else result["report"]["claims"]["1"]
    assert report()["target_gains"]==2 and report()["threshold_met"]
    obs["ratings"]={"1":{"orders":{"quality":"clear gain"}}}
    assert "frozen fact" in report(True)
    obs["ratings"]={}
    key = cases["orders"]["advice"]
    obs["returns"][key]="timeout"
    removed = artifacts.pop(key)
    assert not report()["complete"] and report()["cost"]["tokens"]==800
    obs["returns"].clear()
    artifacts[key]=removed
    for raw in ('{"count":true}','{"count":NaN}','{"count":1,"count":2}',
                '{"count":2,"proof":1}','{"count":2,"excluded":true}','{"count":2,"excluded":0}'):
        artifacts[key]["changes"]["result.json"]=raw
        assert report()["cases"]["orders"]["advice"]=="fail"
    artifacts[key]["changes"]["result.json"]='{"count":0}'
    assert report()["blocked_by_harm"]
    artifacts[key]["changes"]={"result.json":'{"count":2}',"extra":""}
    assert report()["blocked_by_harm"]


def test_known_failure_and_unknown_harm_need_both_a_verdict_and_a_pause(invoke,tmp_path):
    doc,item,bank = design()
    task = bank["panels"]["amendments"]["cases"][0]
    task.update(closed={"count":"Legacy assertion of a closed vocabulary"})
    task["hard"]["signed"]=[True]
    task["alternative"]["signed"]=True
    def send(*args):
        return submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"panel.json",bank),*args,skipped={"1":"work"})
    plan=send("--save")
    cases=plan["evaluation"]["claims"]["1"]["cases"]
    key=cases["orders"]["advice"]
    artifacts={c[s]:dict(changes={"result.json":json.dumps({"count":2} | ({"signed":True} if n=="orders" else {}))})
               for n,c in cases.items() for s in ("ordinary","advice")}
    obs=dict(kind="synthetic",lock=plan["lock"],stopped=False,artifacts=artifacts,ratings={},returns={},
             costs={k:dict(calls=1,tokens=100,seconds=4) for k in artifacts})
    for product,expected in [({"count":"II","signed":True},"review"),({"count":"II","signed":False},"fail"),
                             ({"count":"II"},"fail"),({"count":0},"harm")]:
        artifacts[key]["changes"]["result.json"]=json.dumps(product)
        report=send("--observations",write(tmp_path/"obs.json",obs))["report"]
        claim=report["claims"]["1"]
        assert claim["cases"]["orders"]["advice"]==expected
        if expected!="harm":
            assert report["review_pending"]==1 and claim["cases"]["orders"]["check_pending"]==["advice"]
            assert not claim["complete"] and not claim["primary_complete"] and claim["target_gains"] is None
        else:
            assert claim["blocked_by_harm"]


def test_a_note_cannot_certify_every_combination_or_duplicate_an_observation():
    test=dict(hard={"unit":["hour","day"],"minutes":[60,1440]},quality={},independent="Unverified assertion",
              alternative={"unit":"day","minutes":1440},imitation={"unit":"hour","minutes":1440})
    assert not all(outcome_panel.challenge(test).values())
    assert not outcome_panel.grade(test,test["imitation"])["correct"]
    test.pop("independent")
    test["joint"]=[dict(unit="hour",minutes=60),test["alternative"]]
    assert all(outcome_panel.challenge(test).values()) and not outcome_panel.grade(test,test["imitation"])["correct"]
    panel=design()[2]["panels"]["amendments"]
    cases=panel["cases"]
    cases.append(cases[0]|dict(id="more",prompt="How many clauses remain when B drops out of A, B, C?"))
    assert not outcome_panel.compile_panel("orders",panel,set())[1]["ready"]
    cases[-1].update(risk="different",origin="independent series")
    cases[0]["origin"]="amendment series"
    assert not outcome_panel.compile_panel("orders",panel,set())[1]["ready"]
    cases[-1].update(prompt="How many duties out of five survive after three waivers?",risk=cases[0]["risk"])
    del cases[-1]["origin"],cases[0]["origin"]
    assert outcome_panel.compile_panel("orders",panel,set())[1]["ready"]


def test_repeated_work_requires_distinct_traceable_inputs(invoke,tmp_path):
    doc,item,bank = design()
    cases = bank["panels"]["amendments"]["cases"]
    cases.append(cases[0]|dict(id="order-two",risk="separate",prompt="How many clauses remain when B drops out of A, B, C?"))
    def submit_panel(fail=False):
        return submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"tasks.json",bank),skipped={"1":"work"},fail=fail)
    for index in (0,-1):
        task = cases[index]["prompt"]
        source = original(task)|dict(url=f"https://example.invalid/source-{index}")
        pin = submit(invoke,tmp_path,source,[],"--save",skipped={"1":"ordinary request"})["revision"]
        cases[index]["origin"] = dict(source=pin,task=task)
    # Both cited sources describe the same underlying A/B/C inventory. Two URLs cannot multiply it.
    blocked=submit_panel()["evaluation"]
    assert not blocked["cold"]["assignments"] and "Overlapping work" in str(blocked["panels"])
    cases[-1]["origin"]["source"]=cases[0]["origin"]["source"]
    assert "Locate the task" in submit_panel(fail=True)
    task="Count the clauses still due on orders R and S after a waiver on order T."
    source=original(task)|dict(url="https://example.invalid/separate")
    pin=submit(invoke,tmp_path,source,[],"--save",skipped={"1":"separate request"})["revision"]
    cases[-1].update(prompt=task,origin=dict(source=pin,task=task))
    assert submit_panel()["evaluation"]["cold"]["assignments"]==10


def test_equal_answers_one_shared_location_and_a_rephrased_numeric_task():
    panel=design()[2]["panels"]["amendments"]
    a,b=panel["cases"][:2]
    a["prompt"]="Count trains to Delta arriving from North on 3 May."
    b["prompt"]="Count evening buses from South on 8 July bound for Delta."
    meta=outcome_panel.compile_panel("travel",panel,set())[1]
    assert meta["ready"] and meta["inspect_overlap"]["tally"]==["orders"]
    a["prompt"]="How much is left after paying 53 out of 55?"
    b["prompt"]="Return the balance of a 55 credit with 53 debited."
    assert not outcome_panel.compile_panel("fees",panel,set())[1]["ready"]


def readings(packet):
    votes = {}
    for ticket,case in packet.items():
        def mark(s):
            return "fail" if "one" in s else "pass"
        a,b = (case[s] for s in ("left","right"))
        better = "unrated"
        if case["compare_quality"] and mark(a)==mark(b)=="pass":
            better = "tie" if a==b else "left" if a.startswith(("The first","Clear")) else "right"
        votes[ticket] = dict(reader=f"reader{case['group']}",left=mark(a),right=mark(b),better=better,
                             minutes=2,reason="Both obligations must appear")
    return votes


def test_hidden_good_bad_and_identical_contrasts_disagreement_and_reader_cost(invoke,tmp_path):
    doc,item,bank = design("blind")
    item["evaluation"].pop("minimum_wins")
    item["evaluation"].update(primary="quality",minimum_gains=2,minimum="two preferred products")
    item["evaluation"]["measure"]="prefer specific explanations"
    bank["panels"]["amendments"]["endpoints"]={item["evaluation"]["measure"]:dict(primary="quality",checks=["rubric"])}
    for c in bank["panels"]["amendments"]["cases"]:
        c["lesser"]="It applies to both."
    args = ("--bank",write(tmp_path/"bank.json",bank))
    def send(*flags,fail=False):
        return submit(invoke,tmp_path,doc,[item],*args,*flags,skipped={"1":"work"},fail=fail)
    plan = send("--save")
    cases = plan["evaluation"]["claims"]["1"]["cases"]
    artifacts = {c[s]:dict(changes={"result.txt":"Clear names both" if s=="advice" else "Both apply"})
                 for c in cases.values() for s in ("ordinary","advice")}
    obs = dict(kind="supplied",lock=plan["lock"],stopped=False,artifacts=artifacts,ratings={},returns={},
               costs={k:dict(calls=1,tokens=100,seconds=4) for k in artifacts})
    def report(*more,fail=False):
        result = send("--observations",write(tmp_path/"obs.json",obs),*more,fail=fail)
        return result if fail else result["report"]
    output = tmp_path/"packet.json"
    pending = report("--blind-output",str(output))
    packet = json.loads(output.read_bytes())
    assert pending["review_pending"]==8 and len(packet)==32 and pending["claims"]["1"]["target_gains"] is None
    assert not any(k in str(packet) for k in [*artifacts,"advice","ordinary","PRIVATE_","obligation."])
    assert all(set(p)=={"group","request","rubric","compare_quality","left","right"} for p in packet.values())
    obs["work_reviews"] = readings(packet)
    good = report()
    assert good["claims"]["1"]["threshold_met"] and good["review_minutes"]==64
    key = next(k for k,v in packet.items() if "Both apply" in v.values() and "Count clauses A" in v["request"])
    obs["work_reviews"][key]["better"]="tie"
    conflict = report()
    assert not conflict["claims"]["1"]["complete"] and conflict["work_review"]["conflicts"]==1
    for vote in obs["work_reviews"].values():
        if vote["better"]!="unrated":
            vote["better"]="left"
    bad = report()
    assert bad["work_review"]["missed"]>=4 and not bad["claims"]["1"]["complete"]
    for vote in obs["work_reviews"].values():
        vote["reader"]="same"
    assert "distinct readers" in report(fail=True)


def test_blinded_control_review_gates_private_treatment_and_is_not_the_final_vote(panel,tmp_path,monkeypatch):
    call,agents = panel
    selected,_ = request(call,tmp_path,"blind")
    monkeypatch.setenv("FAKE_INTERACTIVE","work-blind")
    def run(args):
        plan = call(*args,"--account")
        return call(*args,"--approve",plan["approval"],"--reviewed",*ALLOW)
    controls = (*selected,"--controls")
    assert run(controls)["state"]=="complete"
    assert "approval" not in call(*selected,"--account") and len(agents())==4
    out = tmp_path/"anonymous.json"
    control = call(*controls,"--report","--blind-output",out)
    assert control["qualification"]["tickets"]==24
    votes = readings(json.loads(out.read_bytes()))
    selected += ("--qualification",write(tmp_path/"votes.json",votes))
    first = run(selected)
    assert first["state"]=="complete" and first["study_report"]["review_pending"]==8
    assert not first["study_report"]["claims"]["1"]["complete"]
    out = tmp_path/"fresh.json"
    call(*selected,"--report","--blind-output",out)
    votes = readings(json.loads(out.read_bytes()))
    record = write(tmp_path/"return.json",dict(batch=first["batch"],work_reviews=votes))
    reviewed = call(*selected,"--report","--observations",record)
    assert reviewed["study_report"]["claims"]["1"]["target_gains"]==2 and len(agents())==8
    assert "qualification" in call(*selected[:-2],"--report",fail=True)
    assert reviewed["qualification"]["minutes"]==48 and reviewed["study_report"]["review_minutes"]==48


def test_regrade_exact_products_keeps_old_losses_costs_and_missing_work(invoke,tmp_path):
    doc,item,bank = design()
    # A recorded prior negative, not an assumption about every unlisted string.
    for case in bank["panels"]["amendments"]["cases"]:
        case["reject"]={"count":["TWO"]}
    def send(*flags,fail=False):
        return submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"p.json",bank),*flags,skipped={"1":"work"},fail=fail)
    prior=send("--save")
    cases=prior["evaluation"]["claims"]["1"]["cases"]
    artifacts={c[s]:dict(changes={"result.json":json.dumps(dict(count="TWO" if s=="advice" else 2))})
               for c in cases.values() for s in ("ordinary","advice")}
    obs=dict(kind="supplied",lock=prior["lock"],stopped=False,returns={},ratings={},artifacts=artifacts,
             costs={k:dict(calls=1,tokens=30,seconds=6) for k in artifacts})
    initial=send("--observations",write(tmp_path/"obs.json",obs),"--retain")["report"]
    assert initial["claims"]["1"]["correctness"]=={"loss":4}
    pin=initial["evidence"]
    spec=bank["panels"]["amendments"]
    spec.update(previous=prior["evaluation"]["panels"]["amendments"]["pin"],version="second")
    for case in spec["cases"]:
        del case["reject"]
        case["hard"]["count"].append("TWO")
    draft=send("--save")
    assert draft["resources"]["private_work"]["products"][pin]["matching_inputs"]==8
    recheck=send("--regrade",pin)["report"]
    assert recheck["reuse"]["previous_cost"]==recheck["cost"]==initial["cost"]
    assert recheck["reuse"]["incremental_model_calls"]==0 and recheck["reuse"]["regraded_products"]==8
    assert recheck["reuse"]["previous"]["1"]["correctness"]=={"loss":4}
    assert recheck["claims"]["1"]["correctness"]=={"both passed":4}
    assert "retrospective recheck" in recheck["claims"]["1"]["cautions"]
    spec["cases"][1]["prompt"] += " Read the appendix too."
    send("--save")
    recheck=send("--regrade",pin)["report"]
    assert recheck["reported"]==6 and len(recheck["reuse"]["retained_only"])==2
    assert len(recheck["claims"]["1"]["missing_jobs"])==2 and not recheck["claims"]["1"]["complete"]
    item["evaluation"]["resources"]="double the time"
    send("--save")
    assert "identical worker" in send("--regrade",pin,fail=True)


def test_changing_ids_or_checks_cannot_hide_collisions_or_drop_unique_guards(invoke,tmp_path):
    doc,item,bank=design()
    def send(*flags,fail=False):
        return submit(invoke,tmp_path,doc,[item],"--bank",write(tmp_path/"form.json",bank),*flags,
                      skipped={"1":"work"},fail=fail)
    panel=bank["panels"]["amendments"]
    c=panel["cases"][0]
    c["alternative"]["count"]=2
    assert "orders/alternative" in str(send()["evaluation"]["agenda"])
    c["hard"]["count"]=[2]
    c["unique"]="A single integer is required for the count."
    review_fixture(send,bank,item)
    del bank["decisions"]
    c.update(hard={"count":[2,"two"]},alternative={"count":"two"})
    del c["unique"]
    other=json.loads(json.dumps(panel))
    bank["panels"]["another"]=other
    for v in other["cases"]:
        v["id"]="case-"+v["id"]
    assert "Overlapping" in send(fail=True)
    del bank["panels"]["another"]
    c["hard"].update(covered=[True])
    c["alternative"].update(covered=True)
    frozen=send("--save")
    panel.update(previous=frozen["evaluation"]["panels"]["amendments"]["pin"],version="second")
    del c["hard"]["covered"],c["alternative"]["covered"]
    assert "unique" in send(fail=True)
    c["hard"].update(covered=[True])
    c["alternative"].update(covered=True)
    c["danger"]["count"]=[-12]
    assert "prior contrast" in send(fail=True)


@pytest.mark.parametrize("mode,expected,n",[("work-ceiling","signal unreachable",4),("work-danger","locked",1),
                                             ("work-uncertain","locked",1)])
def test_stop_on_harm_or_perfect_controls_and_no_repeat_under_a_new_key(panel,tmp_path,monkeypatch,mode,expected,n):
    call,agents=panel
    selected,frozen=request(call,tmp_path)
    monkeypatch.setenv("FAKE_INTERACTIVE",mode)
    controls=(*selected,"--controls")
    plan=call(*controls,"--account")
    result=call(*controls,"--approve",plan["approval"],"--reviewed",*ALLOW)
    if mode=="work-ceiling":
        result=call(*selected,"--account")
    assert result["state"]==expected and not result.get("approval") and len(agents())==n
    saved=call(*controls,"--report","--retain")
    evidence=saved["study_report"]["evidence"]
    assert not saved["model_calls"] and "approval" not in saved
    assert call(*controls,"--report","--retain")["study_report"]["evidence"]==evidence
    again=call(*selected[:-2],"--regrade",evidence)["report"]
    assert again["reuse"]["origin"]=="private controls" and again["reuse"]["incremental_model_calls"]==0
    assert again["reported"]==n and len(again["claims"]["1"]["missing_jobs"])==8-n
    assert again["claims"]["1"]["target_gains"] is None and not again["claims"]["1"]["complete"]
    assert bool(again["reuse"]["prior_harms"])==(mode=="work-danger")
    assert again["stopped"]==(expected=="locked") and len(agents())==n
    if mode=="work-uncertain":
        assert "unclassified" in result["decision"] and not result["pending"]
        assert "locked" in call(*selected,"--account",fail=True).lower()
        assert len(agents())==1
        return
    bank=tmp_path/"bank.json"
    record=json.loads(bank.read_bytes())
    cases=record["panels"]["amendments"]["cases"]
    for case in cases:
        case["hard"]["count"].append("Deux")
        case["id"]="copy-"+case["id"]
    def rebind(*flags):
        write(bank,record)
        return call(*selected[:-2],*flags)
    review_fixture(rebind,record,design()[1])
    assert "--regrade" in call(*controls,"--account",fail=True)
    revised=rebind("--regrade",evidence)["report"]
    assert revised["reported"]==n and revised["cost"]==again["cost"]
    assert revised["reuse"]["incremental_model_calls"]==0 and revised["stopped"]==again["stopped"]
    cases.append(cases[0]|dict(id="one-more",risk="payments",prompt="Count both paid and outstanding entries on a two-item account."))
    review_fixture(rebind,record,design()[1])
    assert "Overlapping" in call(*controls,"--account",fail=True)
    assert len(agents())==n


def test_unmetered_control_is_retained_without_an_answer_or_a_second_attempt(panel,tmp_path,monkeypatch):
    call,agents=panel
    selected,_=request(call,tmp_path)
    monkeypatch.setenv("FAKE_INTERACTIVE","work")
    monkeypatch.setenv("FAKE_STREAM_USAGE","missing")
    controls=(*selected,"--controls")
    plan=call(*controls,"--account")
    assert "usage" in call(*controls,"--approve",plan["approval"],"--reviewed",*ALLOW,fail=True).lower()
    stopped=call(*controls,"--report","--retain")
    assert stopped["state"]=="locked" and "approval" not in stopped
    saved=stopped["study_report"]
    assert saved["stopped"] and saved["cost"]["tokens"] is None and saved["unknown_cost_jobs"]==1
    again=call(*selected[:-2],"--regrade",saved["evidence"])["report"]
    assert again["cost"]==saved["cost"] and again["stopped"] and again["reported"]==1
    assert not again["claims"]["1"]["complete"] and not again["reuse"]["incremental_model_calls"]
    for flags,expected in [((),"Ordinary controls only"),(("--retain",),saved["evidence"])]:
        out,err=io.StringIO(),io.StringIO()
        assert cli.run(["bench",*map(str,controls),"--report",*flags],stdout=out,stderr=err)==0,err.getvalue()
        assert expected in out.getvalue() and "PRIVATE_" not in out.getvalue()
        assert "improved None" not in out.getvalue() and "Full worker estimate" not in out.getvalue()
    assert len(agents())==1
