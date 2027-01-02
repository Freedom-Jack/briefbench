"""Adversarial regression cases for complete, explicitly assigned comparisons."""
import json
from pathlib import Path
import runpy

import pytest

from briefbench import acceptance as a
from briefbench.errors import ConfigError

ROOT = Path(__file__).resolve().parents[1]
CLI = runpy.run_path(str(ROOT / "scripts" / "acceptance.py"))
TASKS = CLI["TASKS"]
URL = "https://example.org/note"
NOTE = "Show one worked example before the task."


def study(subject="Example"):
    return dict(
        subject=subject, kind="text", source="note", support=NOTE,
        action="Place a worked example first.", change="wording",
        origin="taught", ordinary="Just the request.", prediction="Fewer corrections.",
        limit="Only test this form.", quality="What has to be changed to send it?",
        harm="Wrong assumptions", evidence="Earlier checks had only a schema.",
        cases=[dict(id=name, role=role, prompt="Make a notice about " + name,
                    correct="Has the right date", quality="Find the deadline on the first read")
               for name,role in zip(("desk","field","phone"),("target","target","guard"))],
        challenge=dict(prompt="Write a notice", correct="Right date", quality="Usable address",
                       good="Friday, hall B", acceptable="Friday", bad="Tuesday"),
    )


def plan():
    return dict(
        format=a.VERSION, purpose="One complete assessment.", agent="local", version="a",
        model="base", judge="reader", effort="medium", tokens=100, weekly_stop=1,
        parallel=2, timeout=40, sources={"note":dict(text=NOTE, url=URL)},
        studies={"A01":study(URL), "T01":study()},
    )


def freeze(p):
    return a.freeze(URL, "1. Example", p, "implementation")


def test_assignment_survives_priority_and_duplicate_claims():
    p = plan()
    assignments = a.roster(URL, "1. Example\n2. Example\n")
    assembled = a.assemble(assignments, p)
    assert list(assembled["studies"]) == ["A01", "T01", "T02"]
    a.validate(assignments, assembled)
    with pytest.raises(ConfigError, match="T02"):
        a.validate(assignments, p)
    with pytest.raises(ConfigError, match="T02"):
        a.assemble(a.roster("", "Example\nUnknown"), p)
    with pytest.raises(ConfigError, match="one reviewed comparison"):
        a.assemble(assignments, assembled)


@pytest.mark.parametrize("field", ["tokens", "weekly_stop", "timeout", "parallel"])
def test_approval_binds_limits(field):
    p = plan()
    before = freeze(p)
    p[field] += 1
    assert freeze(p)["approval"] != before["approval"]
    assert before["model_calls"] == 0 and not before["approved"]
    assert before["maximum_calls"] == 2 + 12 + 6


@pytest.mark.parametrize("issue",["omit","move","history","hidden","same","wrong","no-guard","rename"])
def test_cannot_substitute_or_leak_a_key(issue):
    p = plan()
    s = p["studies"]["T01"]
    c = s["cases"][0]
    match issue:
        case "omit": del p["studies"]["A01"]
        case "move": s["subject"] = "Replacement"
        case "history": s["cases"] = []
        case "hidden": c["prompt"] += c["quality"]
        case "same": c["quality"] = c["correct"]
        case "wrong": s["alternative"] = "other"
        case "no-guard": s["cases"][-1]["role"] = "target"
        case "rename": c["id"] = "same"
    with pytest.raises(ConfigError):
        freeze(p)


def results(s, key="A01"):
    return {(key,c["id"]):{arm:dict(content=arm+" finished",valid=True,wall_seconds=1,
        trace=[],model="SECRET_SETTING",cost=9000) for arm in a.ARMS} for c in s["cases"]}


def ballots(order, prefer="advice"):
    result = {}
    for ticket,(name,sides) in order.items():
        pick = "good" if name in a.CONTROLS else prefer
        result[ticket] = dict(first=sides[0]!="bad",second=sides[1]!="bad",
            better="tie" if sides[0]==sides[1] else "first" if sides[0]==pick else "second",
            evidence="No edit needed to send this.")
    return result


def test_control_perfect_but_quality_still_differs_and_order_is_masked():
    s = study(URL)
    both = results(s)
    votes = {}
    for reader in a.READERS:
        prompt, _, mapping = TASKS["build_review"]("pin","A01",s,both,reader)
        assert all(k not in prompt for k in ("SECRET_SETTING", s["action"], s["evidence"], URL))
        votes["A01",reader] = TASKS["review_return"](ballots(mapping),mapping)
    assert a.order("pin","A01","desk","forward") != a.order("pin","A01","desk","reverse")
    def report():
        return a.summarize(freeze(plan())["required"][:1],{"A01":s},{"A01":{"verified":True}},both,votes)
    row = report()["studies"]["A01"]
    assert row["correctness"]=={"both pass":3} and row["quality"]=={"advice":3}
    assert report()["complete"] and not report()["adoption"]
    del both["A01","desk"]["advice"]
    assert not report()["complete"]
    assert report()["studies"]["A01"]["unresolved"] == ["desk"]


@pytest.mark.parametrize("calibration",a.CONTROLS)
def test_readers_must_detect_quality_among_qualified_deliveries(calibration):
    s = study()
    _,_,order = TASKS["build_review"]("pin","A01",s,results(s),"forward")
    answers = ballots(order)
    ticket = next(k for k,v in order.items() if v[0]==calibration)
    answers[ticket]["better"] = "first" if calibration=="same" else "tie"
    rows = TASKS["review_return"](answers,order)
    assert all(not r["calibrated"] for r in rows.values())
    pair = {"valid":True}
    assert not a.quality_result(pair,pair,{r:rows["desk"] for r in a.READERS})["complete"]


def test_qualification_and_failure_are_separate_from_quality():
    product = {"valid":True}
    rows = {r:dict(calibrated=True,ordinary=True,advice=True,better=k)
            for r,k in zip(a.READERS,("ordinary","advice","tie"))}
    assert a.quality_result(product,product,rows)["quality"]=="disputed"
    out = a.quality_result({"valid":False},product,rows)
    assert out["quality"]=="ineligible" and out["state"]=="advice only"
    del rows["reverse"]
    assert not a.quality_result(product,product,rows)["complete"]


@pytest.mark.parametrize("votes,expected,state",[
    ("11 11 00",(True,True),"both pass"),
    ("11 10 01",(True,True),"insufficient qualified comparisons"),
    ("01 00 --",(False,None),"qualification disputed"),
    ("10 00 --",(None,False),"qualification disputed"),
    ("11 10 --",(True,None),"qualification disputed"),
    ("11 01 --",(None,True),"qualification disputed"),
    ("10 01 --",(None,None),"qualification disputed"),
])
def test_each_qualification_survives_an_incomplete_pair(votes,expected,state):
    rows = {r:dict(calibrated=v!="--",ordinary=v[0]=="1",advice=v[1]=="1",
                   better={"10":"ordinary","01":"advice"}.get(v,"tie"))
            for r,v in zip(a.READERS,votes.split(),strict=True)}
    product = {"valid":True}
    result = a.quality_result(product,product,rows)
    assert (result["ordinary"],result["advice"])==expected and result["state"]==state
    assert result["complete"]==(state=="both pass")
    assert result.get("quality")==("tie" if result["complete"] else None)


def test_missing_preference_keeps_both_qualifications_without_a_quality_result():
    rows = {r:dict(calibrated=True,ordinary=True,advice=True,better=None) for r in a.READERS}
    result = a.quality_result({"valid":True},{"valid":True},rows)
    assert result["ordinary"] and result["advice"] and result["state"]=="quality missing"
    assert not result["complete"] and "quality" not in result


def test_invalid_work_is_still_a_failure_without_a_pair_or_enough_readers():
    bad, good = {"valid":False}, {"valid":True}
    votes = {r:dict(calibrated=False,ordinary=True,advice=True,better="tie") for r in a.READERS}
    for left, right, reviews in ((bad,None,{}),(bad,good,{}),(bad,good,votes)):
        result = a.quality_result(left,right,reviews)
        assert result["ordinary"] is False and result["advice"] is None
        assert not result["complete"] and "quality" not in result


def test_assignment_distinguishes_qualified_drafts_from_comparable_pairs():
    p = plan()
    s = p["studies"]["A01"]
    votes = {}
    together = dict(calibrated=True,ordinary=True,advice=True,better="tie",evidence="fixture")
    for reader, split in zip(a.READERS, (together,dict(together,advice=False,better="ordinary"),
                                         dict(together,ordinary=False,better="advice")), strict=True):
        votes["A01",reader] = dict(desk=split,field=together,phone=split)
    report = a.summarize(freeze(p)["required"][:1],p["studies"],
                         {"A01":{"verified":True}},results(s),votes)
    row = report["studies"]["A01"]
    assert row["correctness"]=={"both pass":3} and row["quality"]=={"tie":1}
    assert row["unresolved"]==["desk","phone"] and not report["complete"]
    assert row["decision"]=="repair measurement" and not row["target_gains"]
    row.update(subject=s["subject"],action=s["action"],limit=s["limit"],quality_question=s["quality"])
    text = runpy.run_path(str(ROOT/"scripts"/"acceptance_report.py"))["render"](report)
    assert "双方均合格 2 对" in text and "两份均合格并比较质量 1 对" in text
    assert "| A01 | 未完成 | 3/3 | 3 | 1 |" in text and "双合格比较不足" in text
    assert "合格 6 份，失败 0 份，未知 0 份" in text


def test_zero_eligible_pairs_does_not_close_a_quality_request():
    votes = {("A01",r):{c["id"]:dict(calibrated=True,ordinary=True,advice=False,better="ordinary")
        for c in study()["cases"]} for r in a.READERS}
    p = plan()
    summary = a.summarize(freeze(p)["required"][:1],p["studies"],
                          {"A01":{"verified":True}},results(study()),votes)
    assert summary["finished"]==0 and not summary["complete"]
    assert not summary["studies"]["A01"]["quality_observed"]


def test_a_guard_tie_cannot_supply_missing_target_quality():
    p = plan()
    votes = {("A01",r):{c["id"]:dict(calibrated=True,ordinary=c["role"]=="guard",advice=True,
                                    better="tie",evidence="Read the brief")
                        for c in study()["cases"]} for r in a.READERS}
    summary = a.summarize(freeze(p)["required"][:1],p["studies"],
                          {"A01":{"verified":True}},results(study()),votes)
    row = summary["studies"]["A01"]
    assert summary["complete"] and row["target_gains"]==2 and row["decision"]=="uncertain"
    row.update(subject="Example",action="Try it.",limit="Here only.",quality_question="Clear?")
    render = runpy.run_path(str(ROOT / "scripts" / "acceptance_report.py"))["render"]
    start = render(summary).split("| 项目")[0]
    assert "主要场景质量无法比较" in start and "A01" in start
    assert "仅技巧组合格 2" in start and "仅普通组合格 0" in start
    assert "结论不确定" in start


def test_any_nonempty_question_receives_the_same_fixed_reply(tmp_path):
    s = dict(study(),kind="dialogue")
    case = dict(s["cases"][0],reply="Friday at 8")
    def simulate(question):
        def call(role,prompt,schema,images,arm):
            if role=="choice":
                assert "可以给委托人留一个问题" in prompt
                return {"question":question}
            return {"content":"Done"}
        return TASKS["delivery"](tmp_path,s,case,"ordinary",call)["trace"][0]["reply"]
    assert simulate("When?")==simulate("Unrelated?")==case["reply"]
    assert simulate("  ")!=case["reply"]
    assert "fixed reply" in a.comparison_scope(s,case)


def test_complete_execution_calls_both_arms_even_with_every_control_perfect(tmp_path,monkeypatch):
    p = plan()
    info = freeze(p)
    seen = []
    def fake_seal(root,folder,key,study,doc,reading):
        CLI["write"](folder/"link.json",{"reading":a.digest(reading)})
    monkeypatch.setitem(CLI["execute"].__globals__,"seal",fake_seal)

    class Fixture:
        def worker(self,key,task):
            def call(role,prompt,schema,images=(),arm=None):
                seen.append((key,task,arm,role))
                if role=="reading":
                    return dict(items=[dict(paragraph=1,action="one",ordinary="base",
                        prediction="fewer corrections",counterexample="not always")])
                if role in a.READERS:
                    s = p["studies"][key]
                    _,_,order=TASKS["build_review"](info["approval"],key,s,results(s,key),role)
                    return ballots(order)
                return dict(content=arm+" finished")
            return call
    CLI["execute"](ROOT,tmp_path,info,p,Fixture())
    assert len(set(seen))==len(seen)==info["maximum_calls"]
    assert sum(arm=="advice" for _,_,arm,_ in seen)==info["pairs"]
    before = CLI["load_evidence"](tmp_path,info,p,True)
    assert before["complete"] and before["finished"]==2
    assert not CLI["load_evidence"](tmp_path,info,p,False)["complete"]
    render = runpy.run_path(str(ROOT / "scripts" / "acceptance_report.py"))["render"]
    report = render(before)
    assert "双侧交付 6/6" in report and "两份均合格并比较质量 6 对" in report
    assert "未完成" in render(CLI["load_evidence"](tmp_path,info,p,False))
    artifact = tmp_path/"T01"/"desk"/"advice.json"
    artifact.write_text(json.dumps(dict(content="changed",valid=True,wall_seconds=1)))
    with pytest.raises(ConfigError,match="evidence changed"):
        CLI["load_evidence"](tmp_path,info,p,True)


def test_verified_sql_example_does_not_replace_hidden_data():
    case=dict(schema="CREATE TABLE t(a INTEGER);",datasets=[
        dict(rows={"t":[[4]]},expected=[[4]]),dict(rows={"t":[[8]]},expected=[[8]])])
    run = TASKS["run_query"]
    assert run(case,"select 4",True)["valid"]
    assert not run(case,"select 4")["valid"]
    assert run(case,"select a from t")["valid"]


def test_preview_challenges_constant_answers_and_broken_foils(tmp_path,capsys):
    p = plan()
    for key,study in p["studies"].items():
        study["kind"]="check"
        for c in study["cases"]:
            table = key.lower()+c["id"]
            c.update(schema=f"CREATE TABLE {table}(n INTEGER);",reference=f"select n from {table}",
                     imitation="select 0",datasets=[dict(rows={table:[[v]]},expected=[[v]]) for v in (4,8)])
    (tmp_path/"articles.txt").write_text(URL)
    (tmp_path/"techniques.txt").write_text("1. Example")
    def preview():
        (tmp_path/"plan.json").write_text(json.dumps(p))
        CLI["main"]([str(tmp_path),"--plan","--json"],ROOT)
        return json.loads(capsys.readouterr().out)
    target = p["studies"]["A01"]["cases"][0]
    sample,hidden = target["datasets"]
    target["datasets"][1]=sample
    with pytest.raises(ConfigError,match="fixed answer"):
        preview()
    target["datasets"][1]=hidden
    for imitation in ("select 8","not runnable"):
        target["imitation"]=imitation
        with pytest.raises(ConfigError,match="runnable imitation"):
            preview()
    target["imitation"]="select 0"
    info = preview()
    assert "T01/desk" in info["shared_work"]["A01/desk"]["query pattern"]
    assert info["scope"]["A01"]["cases"][0]["quality"]==target["quality"]
    assert info["pairs"]==6 and info["model_calls"]==0 and not info["approved"]


def test_receipts_do_not_establish_final_execution_or_use():
    state = dict(complete=True,state="both pass",quality="disputed",measurement_flags=[])
    event = dict(decision=dict(command="run",query="select 1"),
                 receipt=dict(command="check sample",output=dict(valid=True)))
    pair = dict(advice=dict(content="select 2\n---\nhandoff",trace=[event]))
    assert a.observations("check",{},state,pair)==dict(
        qualification="both pass",advice_sample="passed",advice_query="changed text")
    pair["advice"]["content"]="select 1\n---\nupdated handoff"
    assert a.observations("check",{},state,pair)["advice_query"]=="same text"
    state.update(state="both fail",quality="ineligible")
    event.update(decision=dict(record="notice"),receipt=dict(argument="notice",
                 result=dict(content=[dict(type="text",text="closed")],isError=False)))
    assert a.observations("lookup",dict(library={"notice":"closed"}),state,pair)==dict(
        qualification="both fail",advice_lookup="returned")
    assert "advice_lookup" not in a.observations("lookup",dict(library={"notice":"open"}),state,pair)
    state.update(measurement_flags=["image units"])
    assert not a.observations("image",{},state,pair)


def test_all_or_nothing_prompt_placement_and_independent_split():
    s = study()
    case = dict(prompt="Details\nStop on Friday",present_first="Stop on Friday")
    assert a.prompts(s,case,"advice")==["Stop on Friday\nDetails"]
    s["change"]="split"
    c = dict(prompt="Summary",parts=["East","West"])
    assert a.prompts(s,c,"ordinary")==["Summary\nEast\nWest"]
    assert a.prompts(s,c,"advice")==["Summary\nEast","Summary\nWest"]


def test_budget_hold_before_any_call(tmp_path):
    instance = CLI["Live"].__new__(CLI["Live"])
    import threading
    instance.lock=threading.Lock()
    instance.tokens=instance.started=100
    instance.halted=False
    instance.plan=plan()
    instance.folder=tmp_path
    with pytest.raises(ConfigError,match="Usage hold"):
        instance.turn("job","unused","request",{},[])
    assert not (tmp_path/'turns').exists() and instance.started == 100


def test_cli_assembles_both_lists_and_refuses_incomplete_approval(tmp_path,capsys):
    directory = tmp_path / "private"
    directory.mkdir()
    (directory/"articles.txt").write_text(URL)
    (directory/"techniques.txt").write_text("1. Example")
    bank = tmp_path/"bank.json"
    bank.write_text(json.dumps(plan()))
    bench = runpy.run_path(str(ROOT/"scripts"/"bench.py"))
    args = ["acceptance", str(directory), "--bank", str(bank)]
    assert bench["main"]([*args, "--plan", "--json"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["pairs"] == 6 and not info["model_calls"] and not info["approved"]
    with pytest.raises(ConfigError, match="obtain approval"):
        bench["main"]([*args, "--approve", info["approval"]])
    (directory/"techniques.txt").write_text("1. Example\n2. Surprise")
    with pytest.raises(ConfigError, match="T02"):
        bench["main"]([*args, "--plan"])


def test_private_run_cannot_be_reused_or_become_a_success_by_file_presence(tmp_path,monkeypatch,capsys):
    directory = tmp_path / "private"
    directory.mkdir()
    (directory/"articles.txt").write_text(URL)
    (directory/"techniques.txt").write_text("1. Example")
    (directory/"plan.json").write_text(json.dumps(plan()))
    home = tmp_path/"private-home"
    monkeypatch.setenv("BRIEFBENCH_HOME",str(home))
    assert CLI["main"]([str(directory),"--plan"],ROOT)==0
    pin = json.loads(capsys.readouterr().out)["approval"]
    folder = home/"acceptance"/pin
    folder.mkdir(parents=True)
    args = [str(directory),"--approve",pin,"--subscription-only","--reviewed","--first-measurement"]
    with pytest.raises(ConfigError,match="Already assigned"):
        CLI["main"](args,ROOT)
    assert CLI["main"]([str(directory),"--report","--json"],ROOT)==0
    report = json.loads(capsys.readouterr().out)
    assert not report["complete"] and report["total"]==2 and not report["finished"]
    bench = runpy.run_path(str(ROOT/"scripts"/"bench.py"))
    assert bench["main"](["acceptance",str(directory),"--report"])==0
    assert "双侧交付 0/6" in capsys.readouterr().out


def test_old_receipt_is_bound_to_inputs_and_only_available_to_reports(tmp_path,monkeypatch,capsys):
    home = tmp_path/"private-home"
    monkeypatch.setenv("BRIEFBENCH_HOME",str(home))
    folder = tmp_path/"input"
    folder.mkdir()
    (folder/"articles.txt").write_text(URL)
    (folder/"techniques.txt").write_text("1. Example")
    (folder/"plan.json").write_text(json.dumps(plan()))
    old = freeze(plan())
    pin = old["approval"]
    assert old["implementation"]!=CLI["implementation"](ROOT)
    ledger = home/"acceptance"/pin
    ledger.mkdir(parents=True)
    CLI["write"](ledger/"frozen.json",dict(preview=old,plan=plan()))
    query = [str(folder),"--receipt",pin]
    with pytest.raises(ConfigError,match="read-only"):
        CLI["main"]([*query,"--approve",pin],ROOT)
    assert CLI["main"]([*query,"--report"],ROOT)==0
    assert json.loads(capsys.readouterr().out)["approval"]==pin
    different = plan()
    different["timeout"]+=1
    (folder/"plan.json").write_text(json.dumps(different))
    with pytest.raises(ConfigError,match="scope changed"):
        CLI["main"]([*query,"--report"],ROOT)


def test_report_flags_tool_contradictions_and_missing_scale_without_regrading():
    limit = CLI["measurement_limits"]
    item = dict(content="本次工具不可用",trace=[dict(receipt=dict(name="example"))])
    pair = {"ordinary":item, "advice":dict(content="done",trace=[])}
    assert "check reported use against receipt" in limit("lookup",pair)
    assert "image units" in limit("image",pair)
    for product in pair.values():
        product.update(reference={"width":110,"height":99},content="Read successfully.")
    assert not limit("image",pair)
    assert "receipt" in item["trace"][0]


def test_image_comparison_normalizes_both_visible_prompts_and_the_receipt(tmp_path):
    s = dict(study(),change="image",kind="image",action="Read the diagram carefully.")
    case = dict(s["cases"][0],diagram=dict(width=550,height=275))
    (tmp_path/"result.json").write_text(json.dumps(dict(measurements=[29,31])))
    requests = []
    files = {}
    def call(role,prompt,schema,images,arm):
        requests.append(prompt)
        files.setdefault(arm,(prompt,images[0].name))
        return {"use":True} if role=="choice" else {"content":"Two pixels."}
    pair = {arm:TASKS["delivery"](tmp_path,s,case,arm,call) for arm in a.ARMS}
    assert files["ordinary"][1]=="low.png" and files["advice"][1]=="high.png"
    assert files["ordinary"][0]!=files["advice"][0]
    assert "wording and resolution" in a.comparison_scope(s,case)
    assert a.comparison_scope(s,dict(case,base=s["action"]))=="resolution only"
    assert all("550 × 275" in prompt for prompt in requests)
    assert all("无需再次缩放" in prompt for prompt in requests)
    for side in a.ARMS:
        assert pair[side]["trace"][0]["receipt"]["reference"]==pair[side]["reference"]
        assert pair[side]["trace"][0]["receipt"]["measured_pixels"]==[29,31]
    assert not CLI["measurement_limits"]("image",pair)


def test_no_receipt_is_not_reported_as_execution():
    absent = TASKS["handoff"]({"decision":{"command":"skip"}})
    done = TASKS["handoff"]({"decision":{"command":"run"},"receipt":{"command":"check sample","output":"failed"}})
    assert "未选择执行" in absent and "已经按你的选择执行" not in absent
    assert "已经按你的选择执行" in done and "failed" in done and "初稿" in done
