"""End-to-end discovery and diagnostics with public summaries and original synthetic material."""
import hashlib
import io
import json
import os
from pathlib import Path

import pytest

from briefbench import cli, log, maintenance, quality

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = json.loads((ROOT / "bench/intake-rules.json").read_bytes())
SPEC = SETTINGS["quality"]


@pytest.fixture
def invoke(tmp_path, agents, monkeypatch):
    monkeypatch.setattr(maintenance, "ROOT", ROOT)

    def call(command, data=None, *flags, fail=False):
        args = command.split()
        if data is not None:
            path = tmp_path / "article.json"
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            args.append(str(path))
        stdout, stderr = io.StringIO(), io.StringIO()
        status = cli.run([*args, *flags, "--json"], stdout=stdout, stderr=stderr)
        assert not agents()
        if fail:
            assert status != 0 and not stdout.getvalue(), (stdout.getvalue(), stderr.getvalue())
            return stderr.getvalue()
        assert status == 0, stderr.getvalue()
        return json.loads(stdout.getvalue())
    return call


def test_public_goals_reuse_only_the_finding_and_keep_prior_stops(invoke):
    doc = {"items": [{"id": key} for key in "N16 N32 Q03 Q08 Q09 Q10 Q16 Q02 N31 N10 N15 N17".split()]}
    result = invoke("maintenance --diagnose", doc)
    assert result == invoke("maintenance --diagnose", doc)
    rows = result["quality"]
    assert all(not q["approved"] and q["model_calls"] == q["incremental_calls"] == 0 and
               q["brief_increment"] == "unmeasured" and q["adoption"] == "not adopted" for q in rows.values())
    proof, repair = [rows["N16"]["goals"][g] for g in ("proof", "repair")]
    assert proof["state"] == "reuse" and proof["observation"]["wins"] == 4
    assert repair["observation"]["both_pass"] == 4
    assert rows["N16"]["usage_group"] == rows["N15"]["usage_group"]
    assert rows["N32"]["goals"]["style"]["observation"]["treatment"] == 7
    assert rows["N32"]["goals"]["appearance"]["state"] == "unmeasured"
    assert rows["Q03"]["execution"] == "blocked" and "75%" in rows["Q03"]["author_claim"]
    assert rows["Q03"]["goals"]["maintenance"]["observation"] is None
    assert rows["Q09"]["goals"]["attribution"]["state"] == "disputed"
    notes = rows["Q09"]["goals"]["attribution"]["observation"]
    assert notes["machine"]["losses"] == 1 and notes["blind"]["disputed"] == 1
    assert rows["Q10"]["goals"]["recall"]["observation"]["blind"]["disputed"] == 2
    assert rows["Q08"]["goals"]["defects"]["state"] == "control only"
    assert rows["Q08"]["goals"]["defects"]["observation"] == dict(ordinary=9, n=9)
    assert rows["Q16"]["usage_group"] == rows["Q02"]["usage_group"]
    assert rows["Q02"]["historical_usage"]["failed"] == 2
    assert rows["N31"]["goals"]["content"]["observation"]["ordinary"] == 4
    assert rows["N31"]["goals"]["format"]["observation"]["ordinary"] == 0
    assert rows["N17"]["goals"]["maintenance"]["state"] == "unmeasured"
    assert invoke("test N16")["quality"] == rows["N16"]
    item = invoke("maintenance --diagnose", {"items":[{"id":"Q08","goal":"maintenance"}]})
    assert item["quality"]["Q08"]["goals"]["maintenance"]["state"] == "unmeasured"


def test_evidence_first_diagnosis_never_infers_user_preference(invoke):
    question = dict(instruction="Pick a palette to improve contrast.", condition="For web pages")
    samples = [question | dict(artifacts=["markers"]), question | dict(metric="appearance"),
               question | dict(condition="For native apps on iOS"), question | dict(kind="workflow"),
               question | dict(condition="For web pages in Model 3.0")]
    result = invoke("maintenance --diagnose", {"questions":samples})
    missing, taste, new, multiple, blocked = result["questions"]
    assert missing["state"] == taste["state"] == "partial"
    assert "render" in missing["goals"]["layout"]["missing"]
    assert taste["goals"]["appearance"]["missing"] == ["blind-preference"]
    assert new["state"] == "unsupported"
    assert multiple["execution"] == blocked["execution"] == "blocked"
    assert "environment" in blocked["next"]
    assert not (log.data_dir(os.environ)/"maintenance").exists()
    assert invoke("maintenance --diagnose", {"questions":[question | dict(artifacts=1)]}, fail=True)


def test_unfamiliar_source_keeps_evidence_private_and_cannot_reuse_a_neighbor(invoke):
    doc = dict(url="https://example.org/public", text=(
        "# For Python reporting code\n- Plan shared rules before refactoring.\n"
        "- Review duplicate logic to reduce maintenance cost.\n"
        "# 当没有设计稿的网页需要适配时\n- 先确定字体和对比度。\n- 选择配色来改善美感。"))
    view = invoke("bench article --inventory", doc)
    assert view == invoke("bench article --inventory", doc, "--save")
    assert doc["text"] not in json.dumps(view,ensure_ascii=False)
    assert view["intake"] == invoke("maintenance --intake")
    rows = sorted(view["intake"]["claims"].values(), key=lambda r:r["sources"][0]["pick"])
    assert [r["quality"]["primary"] for r in rows] == ["evolution","maintenance","layout","appearance"]
    assert all(r["quality"]["effect"]=="unmeasured" for r in rows)
    assert all(r["quality"]["price"] is None or r["quality"]["price"]["cold"]==12 for r in rows)
    assert not view["cold_controls"] and not view["approved"]
    assert invoke("bench article --inventory", doc, "--pick","1","--plan",fail=True)

def working_set(invoke, count=2):
    lines = [
        "Plan shared rules before refactoring.",
        "Review duplicate logic before refactoring.",
        "Isolate shared rules for the two functions.",
        "Compare two abstractions before changing code.",
        "Own the code architecture.",
    ]
    doc = dict(url="https://example.org/fixture", text="# For Python reporting code\nWe often miss edits in one caller.\n- "+"\n- ".join(lines[:count]))
    view = invoke("bench article --inventory",doc,"--save")
    intake = view["intake"]
    assert len(intake["claims"])==count
    return doc, dict(claims=sorted(intake["claims"]),kind="synthetic",settings=dict(
        worker="fixture",version="1",model="none",effort="fixed",tools="none",budget="one",isolation="temporary"))


def batch(invoke, data):
    groups = invoke("bench quality plan",data)["batches"]
    assert len(groups)==1
    return next(iter(groups.items()))


@pytest.fixture
def standin(monkeypatch):
    """Exercise the real CLI, locking and comparison while replacing only system sandbox/browser processes."""
    import runpy
    initial, calls = runpy.run_path, []

    def grade(name, reply, spec, *args):
        calls.append((name,reply))
        if reply=="error":
            raise RuntimeError
        if reply=="unsupported":
            return dict(unavailable="unknown")
        metrics = dict(evolution=dict(joint=2 if reply=="plain" else 1,separate=3 if reply=="bad" else 1))
        extra = {}
        if args and not isinstance(args[0],dict):
            metrics = dict(layout={"360/collision":int(reply=="plain"),"360/contrast":0},style={"360/rounded":int(reply=="generic")})
            key = hashlib.sha256(reply.encode()).hexdigest()
            assert log.keep(args[0]/(key+".png"),reply.encode(),True)
            extra = dict(screenshot=key)
        return dict(hard=dict(scope=reply!="regression"),metrics=metrics,runtime="changed" if reply=="drift" else "fixture",**extra)

    def adapter(*args,**kwargs):
        result = initial(*args,**kwargs)
        if Path(args[0]) == ROOT / "scripts" / "quality_check.py":
            def validate(config,family,bank):
                calls.append((family,bank["id"]))
                return dict(pin=bank["pin"],examples={"fixture":True},runtimes=["fixture"],passed=not bank["id"].endswith("@310"))
            result.update(report=grade,page=grade,validate=validate)
        return result
    monkeypatch.setattr(runpy,"run_path",adapter)
    return calls


def answer(row, value="plain", **kw):
    row.update(answer=value,outside=False,tokens=100,seconds=10,calls=1,human_minutes=0)
    row.update(**kw)
    return row


def fill(batch, choices):
    returns = batch["template"]["returns"]
    for name,t in batch["tasks"].items():
        for i in t["controls"]:
            if i in returns:
                answer(returns[i])
        for i,claim in enumerate(batch["claims"]):
            if (job:=t["arms"][claim]) in returns:
                answer(returns[job],choices[i],tokens=150)
    return batch["template"]


def test_five_tricks_cold_shared_warm_complete_and_worker_drift(invoke,standin):
    _,plan = working_set(invoke,5)
    inventory = invoke("maintenance --intake")
    proposal, = inventory["quality"]["estimates"].values()
    assert proposal["calls"]==dict(separate=60,shared=28,warm=20,complete=0)
    assert proposal["weekly_percent"] is proposal["short_window_percent"] is None
    one = plan | dict(claims=plan["claims"][:1])
    first, initial = batch(invoke,one)
    assert initial["remaining"]["calls"]==12
    assert len(initial["tasks"])==4
    empty = invoke("bench quality report "+first)
    assert empty["cost"]["missing"]==12 and not standin
    base = fill(initial,["shared"])
    measured = invoke("bench quality grade",base)
    assert measured["cost"]["tokens"]==1400 and measured["cost"]["calls"]==12
    assert measured==invoke("bench quality report "+first)
    assert measured["studies"][one["claims"][0]]["median_extra_tokens"]==50
    assert len(standin)==8  # distinct contents, not model calls
    assert batch(invoke,one)[1]["remaining"]["calls"]==0
    assert invoke("bench quality grade",base,fail=True)
    rest=plan | dict(claims=plan["claims"][1:])
    assert batch(invoke,rest)[1]["remaining"]["calls"]==16
    bid, cold = batch(invoke,plan)
    assert cold["remaining"]["calls"]==16 and cold["reused"]==12
    full = invoke("bench quality grade",fill(cold,["shared","bad","regression","plain","shared"]))
    assert full["cost"]["calls"]==28 and full["cost"]["tokens"]==3800
    assert full["studies"][plan["claims"][1]]["decisions"]=={"conflict":4}
    assert full["studies"][plan["claims"][2]]["requirements"]=={"loss":4}
    assert full["studies"][plan["claims"][3]]["decisions"]=={"similar":4}
    assert not full["decision_ready"] and full["adoption"]=="not adopted"
    again,done=batch(invoke,plan | dict(claims=plan["claims"][::-1]))
    assert again==bid and done["remaining"]["calls"]==0
    assert batch(invoke,plan | dict(kind="development"))[1]["remaining"]["calls"]==28
    for key in plan["settings"]:
        other=plan | dict(settings=plan["settings"]|{key:"different"})
        _,changed=batch(invoke,other)
        assert changed["remaining"]["calls"]==28
        assert changed["tasks"].keys()==cold["tasks"].keys()
    assert all(r["brief_increment"]=="unmeasured" for r in (measured,full))
    home=log.data_dir(os.environ)/"quality"
    packets=[json.loads(p.read_bytes()) for p in home.glob("packet-*.json")]
    assert all(set(p)<= {"task","instruction"} and set(p["task"])=={"request","program"} for p in packets)
    assert all("next_reserved" not in str(p) and "hidden" not in str(p) for p in packets)
    assert len([p for p in packets if "instruction" not in p])==4


def test_missing_cost_failed_attempts_and_damage_remain_visible(invoke,standin):
    _,plan=working_set(invoke,1)
    claim,=plan["claims"]
    bid,frozen=batch(invoke,plan)
    data=fill(frozen,["shared"])
    risk,ordinary,target,other=[next(r for k,r in frozen["tasks"].items() if k==name)
        for name in ("routine","duration","inventory","billing")]
    rows=data["returns"]
    rows[risk["arms"][claim]]["outside"]=True
    rows[target["arms"][claim]].update(answer=None,tokens=None)
    rows[other["arms"][claim]].update(answer="error")
    rows[ordinary["controls"][1]].update(answer="shared")
    assert invoke("bench quality grade",data | dict(settings="wrong"),fail=True)
    assert invoke("bench quality grade",data | dict(returns={"unknown":{}}),fail=True)
    result=invoke("bench quality grade",data)
    findings=result["studies"][claim]
    assert findings["decisions"]==dict(variable=1,unknown=2,harm=1)
    assert findings["requirements"]=={"failed":1,"unavailable":1,"loss":1,"both pass":1}
    assert findings["advice"]=="stop for harm" and findings["layers"]["harmed"]
    assert len(result["stops"])>=2
    assert result["cost"]["tokens"] is None and result["cost"]["failed_or_unknown"]["calls"]>=2
    assert not result["decision_ready"]
    path=log.data_dir(os.environ)/"quality"/("plan-"+bid+".json")
    path.write_text("{}")
    assert invoke("bench quality report "+bid,fail=True)


def test_growth_validates_shared_materials_once_and_does_not_change_original(invoke,standin):
    _,initial=working_set(invoke,1)
    original,_=batch(invoke,initial)
    doc = dict(url="https://example.org/long",text=(
        "# For Python reports with 128 records\nWe often miss edits in one caller.\n- Plan shared rules.\n- Review duplicate code.\n"
        "# For sign-up web pages at 320px\n- Verify typography.\n- Verify font size.\n- Test for overlap.\n"
        "# For sign-up web pages at 310px\n- Check contrast.\n"
        "# For sign-up web pages at 900px\n- Check contrast.\n"
        "# For iOS apps\n- Check contrast.\n"))
    intake=invoke("bench article --inventory",doc,"--save")["intake"]
    drafts=intake["quality"]["expand"]
    generic=next(r["quality"] for r in intake["claims"].values() if r["sources"][0]["pick"]==3)
    assert generic["state"]=="unsupported" and not generic.get("proposal")
    assert sorted(len(r["claims"]) for r in drafts.values())==[1,2,2]
    assert not standin
    variant_claims=[k for x in drafts.values() if x["size"]==128 for k in x["claims"]]
    request=initial | dict(claims=variant_claims)
    assert invoke("bench quality plan",request,fail=True)
    done=invoke("bench quality grow")
    assert len(done["variants"])==len(standin)==3
    assert sum(v["passed"] for v in done["variants"].values())==2
    assert len(done["current"]["expand"])==1
    assert batch(invoke,initial)[0]==original
    bid,new=batch(invoke,request)
    assert bid!=original and new["remaining"]["calls"]==16
    assert set(new["tasks"])=={"inventory","billing","duration","routine"}
    assert len(invoke("bench quality grow")["variants"])==1
    assert standin[-1][1].endswith("@310")
    assert len([f for f in standin if f[1].endswith("@320")])==1


def test_calibration_cannot_survive_an_unseen_grader_or_missing_file(tmp_path):
    import copy
    config=copy.deepcopy(SETTINGS)
    for f,b in quality.library(ROOT,config).items():
        assert b["validated"]
        assert not b["plan"]["panel"]["decision_ready"]
        assert len(b["plan"]["panel"]["holdout"])==2
        assert set(b["plan"]["panel"]["eligible"])==set(b["visible"])
        rule=config["quality"]["families"][f]
        rule["validation"]["examples"]={}
        assert not quality.library(ROOT,config)[f]["validated"]
    assert quality.library(tmp_path,config)=={}

def held(key="paper",text="# For Python reporting code\nWe often miss edits in one caller.\n- Plan shared rules before refactoring."):
    return dict(author="writer "+key,source="https://example.org/"+key,relation="family "+key,
                scenario="scenario "+key,template="template "+key,stratum="technique",text=text,batches=[])


def split(invoke, articles, labels):
    return dict(kind="synthetic",domain="small changes",unit="tokens",articles=articles,
                exposed={axis:["seen"] for axis in ("author","source","relation","scenario","template")},
                commitment=invoke("bench quality seal",labels)["commitment"])


def gold(instruction,condition="For Python reporting code",goal="evolution",supported=True,human=False):
    return dict(instruction=instruction,condition=condition,goal=goal,supported=supported,human=human,eligible=True,prior=None)


def reviewed(claims,pairs=None,matched=True):
    return dict(claims=claims,pairs=pairs or {},cost=dict(cheap=18,full=100,matched=matched,calibration_minutes=8,audit_minutes=2))


def test_audit_keeps_misses_rejections_unresolved_and_nominal_false_support(invoke):
    prompt="Plan shared rules before refactoring."
    articles=dict(one=held(),two=held("second","# For web pages\n- Check font size.\n- Check for collisions.\n- Choose a beautiful font."),
                  three=held("third","For native apps on iOS, improve mobile layout."))
    articles["three"].update(stratum="population")
    labels=dict(nonce="synthetic-reference-one",articles=dict(
        one=reviewed([gold(prompt),gold("An omitted technique.")]),
        two=reviewed([gold("Check font size.","For web pages","layout",False),
                      gold("Choose a beautiful font.","For web pages","appearance",None,True)]),
        three=reviewed([gold("improve mobile layout.","For native apps on iOS","layout",False,True)],matched=False)))
    request=split(invoke,articles,labels)
    frozen=invoke("bench quality freeze",request)
    assert frozen==invoke("bench quality freeze",request)
    assert "synthetic-reference-one" not in str(frozen) and prompt not in str(frozen)
    assert frozen["articles"]["one"]["estimated_worker_calls"]==12
    check=dict(freeze=frozen["freeze"],labels=labels)
    assert invoke("bench quality audit",check|dict(labels=labels|dict(nonce="other")),fail=True)
    result=invoke("bench quality audit",check)
    assert result==invoke("bench quality audit",check)
    assert not result["accepted"]
    metrics=result["metrics"]["all"]
    assert result["coverage"]==dict(comparable=3,blocked=2,partial=1,unsupported=1,disputed=1)
    assert metrics["recall"]["numerator"]==metrics["precision"]["numerator"]==4
    assert metrics["recall"]["denominator"]==metrics["precision"]["denominator"]==5
    assert metrics["recall"]["groups"]==3 and metrics["recall"]["interval95"] is None
    assert metrics["reuse"]["value"]==.2 and metrics["false_support"]["value"]==.5
    assert metrics["human"]["value"]==.4 and metrics["pending"]["numerator"]==2
    assert metrics["gain_recall"]["value"] is None
    assert result["metrics"]["population"]["false_support"]["interval95"][0]==0
    assert result["cost"]["saving"] is None and result["cost"]["audit_minutes"]==6
    assert result["cost"]["per_usable"] is None and result["cost"]["per_supported"]==54
    assert len(result["errors"]["one"]["missed"])==len(result["errors"]["two"]["extra"])==1
    assert invoke("bench quality freeze",request|dict(commitment="a"*64),fail=True)


def test_holdout_guards_against_label_leaks_and_groups_transitive_aliases(invoke):
    one,two,three=held(),held("other","For Python code, review shared rules."),held("last","For Python code, compare abstractions.")
    two["author"]=one["author"]
    three["template"]=two["template"]
    req=split(invoke,dict(one=one,two=two,three=three),dict(nonce="a"))
    for change in ({"author":"SeEn"},{"scenario":"inventory"},{"relation":"Q03"},{"template":"pages"},
                   {"source":"file:///secret"},{"prior":True},{"text":three["text"].upper()}):
        assert invoke("bench quality freeze",req | dict(articles=req["articles"]|{"one":one | change}),fail=True)
    assert invoke("bench quality freeze",req|dict(labels={}),fail=True)
    frozen=invoke("bench quality freeze",req)
    assert len({r["group"] for r in frozen["articles"].values()})==1


def test_holdout_uses_frozen_decisions_including_undecided_pairs(invoke,standin):
    from briefbench.paired_session import digest
    doc,d=working_set(invoke,1)
    claim,=d["claims"]
    bid,b=batch(invoke,d)
    returns=fill(b,["shared"])
    task=b["tasks"]
    returns["returns"][task["routine"]["arms"][claim]]["answer"]=None
    returns["returns"][task["billing"]["arms"][claim]]["answer"]="regression"
    invoke("bench quality grade",returns)
    pairs={digest([*v["controls"],v["arms"][claim]]): {"inventory":"gain","billing":"harm","duration":"equivalent","routine":"gain"}[k]
           for k,v in task.items()}
    labels=dict(nonce="pair-test",articles=dict(scene=reviewed([gold("Plan shared rules before refactoring.")],pairs)))
    item=held("fixture",doc["text"])|dict(stratum="works",batches=[bid],template="reports")
    p=split(invoke,dict(scene=item),labels)
    frozen=invoke("bench quality freeze",p)
    assert frozen["articles"]["scene"]["pairs"].keys()==pairs.keys()
    result=invoke("bench quality audit",dict(freeze=frozen["freeze"],labels=labels))
    metrics=result["metrics"]["works"]
    assert metrics["gain_recall"]["value"]==.5
    assert metrics["loss_recall"]["value"]==1 and metrics["severe_miss"]["value"]==0
    assert metrics["false_preference"]["value"]==1 and metrics["false_clear_gain"]["value"]==0
    assert result["cost"]["saving"]==pytest.approx(.82)
    assert result["cost"]["usable_pairs"]==2 and result["cost"]["per_usable"]==9


def test_complete_article_selects_eligible_only_and_keeps_non_ascii_text_out_of_results(invoke,standin):
    original = {"text":"# 当改动 Python 报表函数时\n我们经常漏改某个调用方。\n- 先规划共享规则。\n- 审查重复代码。\n# 当设计原生应用时\n- 改善移动端布局。",
                "url":"https://example.org/双语"}
    view = invoke("bench article --inventory",original,"--save")
    context = dict(worker="offline",version="1",model="none",effort="fixed",budget="one",tools="editor",isolation="sandbox")
    request = dict(source=view["revision"],kind="synthetic",settings=context)
    resp = invoke("bench quality plan",request)
    assert len(resp["held"])==1 and len(resp["batches"])==1
    identifier, plan = next(iter(resp["batches"].items()))
    assert plan["remaining"]["calls"]==16
    assert "共享规则" not in str(resp)
    report = invoke("bench quality grade",fill(plan,["shared","plain"]))
    assert report==invoke("bench quality report "+identifier)
    assert all(s["goals"]==["evolution"] for s in report["studies"].values())
    assert invoke("bench quality plan",request)["batches"][identifier]["remaining"]["calls"]==0
    assert invoke("bench quality plan",request | dict(source="0"*64),fail=True)
    sample = next(iter(report["records"].values()))
    (log.data_dir(os.environ)/"quality"/("receipt-"+sample["receipt"]+".json")).write_text("{}")
    assert invoke("bench quality report "+identifier,fail=True)


def test_followup_maintenance_compares_two_kinds_of_change_and_charges_shared_work_once(invoke,standin):
    _,request = working_set(invoke)
    bid,plan = batch(invoke,request)
    view = dict(batch=bid,reviewers=["one","two"],audience="maintainers",settings="equal")
    assert invoke("bench quality blind",view,fail=True)
    invoke("bench quality grade",fill(plan,["shared","bad"]))
    result = invoke("bench quality blind",view)
    assert result==invoke("bench quality blind",view)
    assert result["assignments"]==18
    returns = result["template"]
    home = log.data_dir(os.environ)/"quality"
    for row in returns["returns"].values():
        packet = quality.load(home,"anonymous",row["packet"])
        assert set(packet)=={"request","program","change"}
        assert "instruction" not in packet and "subject" not in packet
        separate = packet["change"]["entries"]==["preview"]
        row.update(answer="regression" if separate and packet["program"]=="bad" else "ok",
                   calls=1,tokens=40,seconds=8,human_minutes=0)
    assert invoke("bench quality review",returns|dict(settings="other"),fail=True)
    result = invoke("bench quality review",returns)
    eligible = [pair for pair in result["pairs"].values() if "joint" in pair]
    assert len(eligible)==6 and len(result["pairs"])==8
    assert all(check["hard"]["scope"] for pair in eligible for check in pair["joint"]["checks"])
    assert sum(not pair["separate"]["checks"][1]["hard"]["scope"] for pair in eligible)==3
    assert result["cost"]["tokens"]==18*40
    reread = invoke("bench quality report "+bid)
    assert len(reread["independent"])==1
    assert any("regression on a blind change" in s["layers"]["cautions"] for s in reread["studies"].values())
    assert invoke("bench quality review",returns,fail=True)


def test_blind_images_balance_order_and_never_award_preference_for_style(invoke,standin):
    original = dict(text="# For web sign-up pages\n- Improve contrast.\n- Use typography to improve visual appeal.",
                    url="https://example.org/mobile")
    view = invoke("bench article --inventory",original,"--save")
    context = dict(worker="offline",version="1",model="none",effort="fixed",budget="one",tools="editor",isolation="sandbox")
    bid,plan = batch(invoke,dict(source=view["revision"],kind="synthetic",settings=context))
    assert len(plan["claims"]) == 1
    report = invoke("bench quality grade",fill(plan,["better"]))
    readings = {row["goals"][0]:row for row in report["studies"].values()}
    assert "appearance" not in readings
    # Collision improved but requested contrast did not change.
    assert readings["layout"]["decisions"]=={"similar":4}
    view = dict(batch=bid,reviewers=["reader 1","reader 2"],audience="adults",settings="two devices")
    assert invoke("bench quality blind",view|dict(reviewers=["one","one"]),fail=True)
    ballot = invoke("bench quality blind",view)["template"]
    assert len(ballot["returns"])==8
    private = log.data_dir(os.environ)/"quality"
    for row in ballot["returns"].values():
        item = quality.load(private,"anonymous",row["packet"])
        assert set(item)=={"images","audience","purpose","request"}
        assert all((private/(k+".png")).is_file() for k in item["images"])
        row.update(answer="left",calls=0,tokens=0,seconds=60,human_minutes=1)
    assert invoke("bench quality review",ballot|dict(returns={}),fail=True)
    result = invoke("bench quality review",ballot)
    for data in result["pairs"].values():
        assert data==dict(votes=dict(ordinary=1,treatment=1),disputed=True,orders={"0":1,"1":1})
    assert result["cost"]["human_minutes"]==8
    reread = invoke("bench quality report "+bid)
    assert all(s["advice"]=="unresolved blind reading" for s in reread["studies"].values())
    (private/(item["images"][0]+".png")).write_bytes(b"changed")
    assert invoke("bench quality report "+bid,fail=True)


def test_custom_scope_requires_its_own_verified_evidence(invoke,standin):
    q = dict(instruction="Review shared rules. This prevents missed edits.",condition="For Python reports with 200 records")
    def inspect():
        return invoke("maintenance --diagnose",dict(questions=[q]))["questions"][0]
    assert inspect()["state"]=="partial" and inspect()["variant"]==200
    doc = dict(url="https://example.org/rows",text=q["condition"]+", "+q["instruction"])
    invoke("bench article --inventory",doc,"--save")
    proof, = invoke("bench quality grow")["variants"].values()
    assert inspect()["state"]=="comparable"
    folder = log.data_dir(os.environ)/"quality"
    (folder/("proof-"+proof["validation"]+".json")).write_text("{}")
    assert invoke("maintenance --diagnose",dict(questions=[q]),fail=True)


def test_uncensored_and_censored_measurements_with_hard_damage():
    from briefbench import outcomes
    def value(joint=3,separate=3,ok=True):
        return dict(hard=dict(correct=ok),metrics=dict(evolution=dict(joint=joint,separate=separate)))
    primary = ["evolution"]
    ordinary = value()
    assert outcomes.pair([ordinary]*3,primary,SPEC)["decision"]=="unknown"
    assert outcomes.pair([ordinary,value(1,1),value(1,1)],primary,SPEC)["decision"]=="variable"
    assert outcomes.pair([ordinary,dict(absent=True),value(ok=False)],primary,SPEC)["decision"]=="harm"
    assert outcomes.pair([ordinary,ordinary,dict(absent=True)],primary,SPEC)["decision"]=="unknown"
    assert outcomes.pair([value(ok=False)]*3,primary,SPEC)["decision"]=="unmet"


def test_style_direction_workflow_and_evidence_scope_do_not_collapse_to_general_ui(invoke):
    scope = "For web sign-up pages"
    query = lambda advice,condition=scope: dict(instruction=advice,condition=condition)
    values = [query("Avoid gradients and shadows."),query("Add shadows."),query("Avoid gradients to improve visual appeal."),
              query("Check readability for children."),query("Ask a second reviewer to check contrast."),
              query("Check typography at 330px."),query("Check for overflow.",scope+" at 320px and 360px"),
              query("Check spacing.",scope+" at 1280px and 320px"),query("Check spacing.",scope+" at 360px")]
    avoid,reverse,taste,group,workflow,implicit,both,custom,base=invoke("maintenance --diagnose",dict(questions=values))["questions"]
    assert avoid["state"]=="comparable" and avoid["focus"]["style"]==["gradient","shadow"]
    assert reverse["state"]=="unsupported" and "direction" in reverse["next"]
    assert taste["primary"]=="appearance" and taste["state"]=="partial"
    assert all(x["execution"]=="blocked" for x in (group,workflow,implicit,both))
    assert custom["state"]=="partial" and custom["variant"]==320
    assert base["variant"] is None and base["state"]=="comparable"


def test_source_groups_cannot_be_spent_again_under_an_alias(invoke):
    labels=dict(nonce="a")
    source = held()
    document = split(invoke,dict(one=source),labels)
    result = invoke("bench quality freeze",document)
    assert result==invoke("bench quality freeze",document)
    fresh=held("fresh","For Python reports, review duplicate code.")
    for alias in ({k:source[k]} for k in ("author","scenario","template","relation")):
        assert invoke("bench quality freeze",split(invoke,dict(two=fresh|alias),labels),fail=True)
    for alias in ({"source":"http://www.example.org/paper/?duplicate=yes#section"},
                  {"source":"https://www.example.org/seen?x=1","author":"Anthropic"},
                  {"stratum":"works","batches":[]},{"relation":"new","text":source["text"]}):
        assert invoke("bench quality freeze",split(invoke,dict(two=fresh|alias),labels),fail=True)
    assert invoke("bench quality freeze",split(invoke,dict(two=fresh),labels))["articles"]["two"]["stratum"]=="technique"


def test_observations_are_not_instructions_or_measured_results(invoke):
    from briefbench import intake
    text = ("# For Python reports\nWe measured processing times last May.\n"
            "Plan shared rules. Review duplicate code.\nOur results were promising.")
    first,second=intake.extract(text)
    assert [first["instruction"], second["instruction"]]==["Plan shared rules.","Review duplicate code."]
    assert first["context"][1]["kind"]=="background"
    assert second["context"][-1]["kind"]=="observation"
    original = dict(url="https://example.org/first",text=text)
    view = invoke("bench article --inventory",original,"--save")
    assert all(c["quality"]["effect"]=="unmeasured" for c in view["intake"]["claims"].values())
    repeat = invoke("bench article --inventory",dict(url="https://example.org/again",text=text),"--save")
    assert not repeat["intake"]["quality"]["estimates"]
    assert all(r["admission"]["role"]=="method" for r in repeat["intake"]["claims"].values())


def test_verified_style_gain_does_not_excuse_worse_readability(invoke):
    from briefbench import outcomes
    def view(radius,contrast):
        return dict(hard=dict(form=True),metrics=dict(style={"360/rounded":radius},layout={"360/contrast":contrast}),
                    calls=0,tokens=0,human_minutes=0,seconds=0)
    before,after=view(1,0),view(0,2)
    task=dict(role="target",controls=["a","repeat"],arms=dict(id="b"))
    plan=dict(tasks=dict(example=task),claims=dict(id=dict(goals=["style"],focus=dict(style=["rounded"]))),
              jobs=["a","repeat","b"],kind="synthetic",scope="",protocol="")
    report=outcomes.summarize(SPEC,plan,dict(a=before,repeat=before,b=after))
    study=report["studies"]["id"]
    assert study["decisions"]=={"unknown":1}
    assert study["pairs"]["example"]["layout_losses"]==["360/contrast"]
    assert study["advice"]=="review losses"
    rows=invoke("maintenance --diagnose",dict(questions=[
        dict(instruction=text,condition="For web sign-up pages")
        for text in ("Avoid generic UI.","Keep shadows but avoid rounded panels.","Avoid shadows.","Check spacing.")]))["questions"]
    assert [r["state"] for r in rows]==["partial","unsupported","comparable","comparable"]
    assert rows[3]["focus"]["layout"]==["tight"]
    assert outcomes.pair([before,before,after],["style"],SPEC,{"style":[]})["decision"]=="unknown"


def test_duplicate_endpoints_cost_and_vote_only_once(invoke,standin):
    text="# For sign-up web pages\n- Check for overflow."
    for ident in ("a","b"):
        view=invoke("bench article --inventory",dict(url="https://example.org/"+ident,text=text),"--save")
    choices=list(view["intake"]["claims"])
    settings=dict(worker="offline",version="one",model="none",effort="same",budget="zero",tools="editor",isolation="local")
    bid,plan=batch(invoke,dict(kind="synthetic",settings=settings,claims=choices))
    assert len(plan["claims"])==1 and plan["remaining"]["calls"]==12
    measured=invoke("bench quality grade",fill(plan,["alternative"]))
    study,=measured["studies"].values()
    assert len(study["sources"])==2
    view=dict(batch=bid,reviewers=["one","two"],audience="readers",settings="local")
    assert invoke("bench quality blind",view)["assignments"]==8


def test_empty_automatic_extraction_is_a_possible_miss(invoke):
    sample=held("negative","# For Python reports\nWe measured performance twice.")
    article=invoke("bench article --inventory",dict(url=sample["source"],text=sample["text"]),"--save")
    assert article["candidates"]==[] and "No advice detected" in article["next"]
    labels=dict(nonce="abc",articles=dict(paper=reviewed([gold("A missed recommendation.")])))
    frozen=invoke("bench quality freeze",split(invoke,dict(paper=sample),labels))
    audit=invoke("bench quality audit",dict(freeze=frozen["freeze"],labels=labels))
    assert audit["metrics"]["all"]["precision"]["value"] is None
    assert audit["metrics"]["all"]["recall"]["value"]==0
    assert len(audit["errors"]["paper"]["missed"])==1


def test_exact_public_condition_heading_and_advice_return_their_own_prior():
    from briefbench import diagnostics, intake
    public=json.loads((ROOT/"bench/public-evidence.json").read_bytes())
    entries={e["id"]:e for a in public["articles"] for e in a["entries"]}
    recovered=set()
    for key,e in entries.items():
        block="# "+e["condition"]+"\n- "+e["advice"]
        row,=intake.extract(block, entries.values())
        if diagnostics.existing(entries,row)==key:
            recovered.add(key)
        changed,=intake.extract(block.replace(e["condition"],"A different registered audience"), entries.values())
        assert diagnostics.existing(entries,changed)!=key
    assert recovered==entries.keys()


def test_parent_scope_is_retained_as_a_lead_and_extra_context_never_disappears(invoke):
    from briefbench import intake
    doc="# For Python reports\n- Before refactoring, enumerate shared rules. We observed fewer edits."
    row,=intake.extract(doc)
    assert row["instruction"]=="enumerate shared rules."
    assert row["context"][-1]["kind"]=="observation"
    assert intake.qualifications(row)==["For Python reports"]
    material=dict(text=doc,url="https://example.org/narrow")
    candidate,=invoke("bench article --inventory",material)["intake"]["claims"].values()
    assert candidate["quality"]["execution"]=="blocked"
    rows=intake.extract("# 当开发网页时\n对于报名网页，先检查对比度。避免阴影。这可以减少杂乱。")
    assert [r["instruction"] for r in rows]==["先检查对比度。","避免阴影。"]
    assert all(r["condition"]=="对于报名网页" for r in rows)
    assert rows[1]["context"][-1]["kind"]=="explanation"
    article=intake.extract("# For web pages\n- Avoid rounded cards. Do not use this for mobile forms.")
    assert len(article)==1 and intake.qualifications(article[0])==["Do not use this for mobile forms."]


def test_unmeasured_scope_numeric_target_and_unsolicited_marker_direction(invoke):
    from briefbench import outcomes
    questions=[dict(condition=c,instruction=i) for c,i in [
        ("For CSS in posters","Check typography."),
        ("For web pages","Use 200 per cent more whitespace."),
        ("For web pages","Add shadows to improve visual appeal.")]]
    poster,size,taste=invoke("maintenance --diagnose",dict(questions=questions))["questions"]
    assert poster["execution"]==size["execution"]=="blocked"
    assert taste["focus"]["style"]==[]
    a=dict(hard={"visible":True},metrics=dict(layout={"small":1},style={"rounded":1}))
    b=dict(a,metrics=dict(layout={"small":1},style={"rounded":0}))
    pair=outcomes.pair([a,a,b],["layout"],SPEC)
    assert pair["decision"]=="similar" and pair["dimensions"]["style"]["direction"]=="unknown"
    assert pair["dimensions"]["style"]["parts"]["rounded"]["delta"]==1


@pytest.mark.parametrize("condition,instruction",[
    ("For web pages for readers with dyslexia","Set a readable font size."),
    ("For web pages for right-to-left languages","Check spacing."),
    ("For Python reports over single-pass streams","Check for duplicate logic."),
    ("For Python data pipelines on Apache Spark","Centralize shared rules."),
    ("For Python reports","Require Python 2.7 compatibility before refactoring."),
    ("For Python refactoring","Keep a separate decision log for the team."),
    ("For mobile web pages","Delete unused analytics trackers."),
    ("For web pages on some new platform","Check contrast."),
])
def test_a_keyword_is_insufficient_for_an_unrepresented_condition_or_new_objective(invoke,condition,instruction):
    q,=invoke("maintenance --diagnose",dict(questions=[dict(condition=condition,instruction=instruction)]))["questions"]
    assert q["state"]=="unsupported" and not q.get("lock") and not q["price"]


def test_advice_and_explanation_can_name_different_outcomes(invoke):
    doc=dict(url="https://example.org/evidence",text=(
        "# For small Python reporting functions\n"
        "Review the two callers. This helps isolate shared rules and prevent missed edits. We measured a 40% reduction.\n"
        "# 在调整网页报名表单时\n- 检查对比度。"))
    view=invoke("bench article --inventory",doc,"--save")
    by_goal={r["quality"]["primary"]:r["quality"] for r in view["intake"]["claims"].values()}
    assert set(by_goal)=={"evolution","layout"}
    assert all(r["state"]=="comparable" and r["effect"]=="unmeasured" for r in by_goal.values())


def test_instruction_specific_constraints_survive_a_broad_heading(invoke):
    rows=invoke("maintenance --diagnose",dict(questions=[
        dict(condition="For web pages",instruction=i) for i in (
            "Tune contrast for a high-glare kiosk.",
            "Test the CSS on a foldable display and revise typography.",
            "Improve readability in portrait orientation only.",
            "Prohibit shadows.",
            "Do not avoid shadows.",
            "Test that an invalid submission can be corrected and submitted.")]))["questions"]
    assert [r["state"] for r in rows]==["unsupported"]*3+["comparable","unsupported","comparable"]
    assert rows[-1]["primary"]=="interaction"


def test_represented_extra_conditions_remain_eligible(invoke):
    code,web=invoke("maintenance --diagnose",dict(questions=[
        dict(condition="When updating Python reporting functions",instruction="Track coupling when two paths need to change independently."),
        dict(condition="For web sign-up forms",instruction="Compare the layout at mobile and desktop widths.")]))["questions"]
    assert code["state"]==web["state"]=="comparable"
    assert code["family"]=="reports" and web["family"]=="pages"


def test_actor_and_iteration_changes_need_a_workflow_comparison(invoke):
    cases=[("For Python reports","Have another contributor review each abstraction before merging."),
           ("For Python reports","Review duplicate logic using two interactive worktrees."),
           ("当用 Python 改动报表时","改动共享逻辑时检查两个调用入口。"),
           ("For a sign-up form","Move overlapping controls apart."),
           ("For web pages with no design brief","Reject all gradient backgrounds.")]
    rows=invoke("maintenance --diagnose",dict(questions=[dict(condition=c,instruction=i) for c,i in cases]))["questions"]
    assert all(r["execution"]=="blocked" for r in rows[:2])
    assert all(r["state"]=="comparable" for r in rows[2:])
    assert rows[-2]["focus"]["layout"]==["collision"]


@pytest.mark.parametrize("article,wanted", [
    ("# For web pages\nThe old layout was too wide. Check for overflow. The result looked better.\n"
     "Our team prefers simple layouts. Thank you for reading!", ["Check for overflow."]),
    ("# For web forms\nWe improved contrast ourselves.\nIt was quite easy.\n"
     "There were two buttons.\nThe conversion rate went up.", []),
    ("# For Python reports\n- A previous refactor broke two callers.\n- Review shared rules.\n"
     "The new architecture was hard to audit.\nMy advice is to isolate exceptions.",
     ["Review shared rules.", "My advice is to isolate exceptions."]),
    ("# 对于网页表单\n上周有读者反馈文字太小。\n请检查对比度。避免阴影。\n新版看上去清楚了许多。\n"
     "我们观察到提交率更高。谢谢阅读。", ["请检查对比度。", "避免阴影。"]),
    ("# For Python reports\nThe assistant should explain what is shared.\n"
     "I recommend checking for duplicate logic.", ["The assistant should explain what is shared.",
                                                  "I recommend checking for duplicate logic."]),
])
def test_article_prose_retains_directives_and_excludes_narration(invoke,article,wanted):
    from briefbench import intake
    assert [r["instruction"] for r in intake.extract(article)]==wanted
    result=invoke("bench article --inventory",dict(url="https://example.org/prose",text=article))
    assert len(result["candidates"])==len(wanted)
    if not wanted:
        assert not result["intake"]["quality"]["estimates"]


def test_distinct_promised_outcomes_do_not_duplicate_shared_work(invoke,standin):
    source="# For web pages\nReview the design. This helps improve contrast.\nReview the design. This prevents overlap."
    result=invoke("bench article --inventory",dict(url="https://example.org/outcomes",text=source),"--save")
    endpoints={r["quality"]["primary"]:r["quality"] for r in result["intake"]["claims"].values()}
    assert set(endpoints)=={"layout"}
    assert len(result["intake"]["claims"])==2
    settings=dict(worker="offline",version="one",model="none",effort="same",budget="zero",tools="editor",isolation="local")
    bid,plan=batch(invoke,dict(kind="synthetic",settings=settings,source=result["revision"]))
    assert len(plan["claims"])==2 and plan["remaining"]["calls"]==12
    assert all(len(set(t["arms"].values()))==1 for t in plan["tasks"].values())
    report=invoke("bench quality grade",fill(plan,["one","one"]))
    assert len(report["studies"])==2 and report["cost"]["calls"]==12
    view=dict(batch=bid,reviewers=["a","b"],audience="readers",settings="local")
    assert invoke("bench quality blind",view)["assignments"]==8
    labels=dict(nonce="dual",articles=dict(a=reviewed([dict(gold("Review the design.","For web pages","layout"),effect=effect)
                                                        for effect in ("This helps improve contrast.","This prevents overlap.")])))
    frozen=invoke("bench quality freeze",split(invoke,dict(a=held("dual",source)),labels))
    assert frozen["articles"]["a"]["estimated_worker_calls"]==12
    audit=invoke("bench quality audit",dict(freeze=frozen["freeze"],labels=labels))
    assert audit["metrics"]["all"]["reuse"]["numerator"]==2
    assert audit["metrics"]["all"]["recall"]["numerator"]==2


@pytest.mark.parametrize("reply,why",[("error","grader failed"),("drift","mismatched runtime")])
def test_blind_grader_failure_keeps_attempt_and_never_substitutes_a_win(invoke,standin,reply,why):
    _,request=working_set(invoke,1)
    bid,plan=batch(invoke,request)
    invoke("bench quality grade",fill(plan,["shared"]))
    tasks=invoke("bench quality blind",dict(batch=bid,reviewers=["a","b"],audience="maintainers",settings="local"))["template"]
    for row in tasks["returns"].values():
        row.update(answer=reply,calls=1,tokens=51,seconds=4,human_minutes=0)
    reviewed=invoke("bench quality review",tasks)
    assert reviewed["cost"]["tokens"]==12*51
    checks=[record for pair in reviewed["pairs"].values() if "joint" in pair for record in pair["joint"]["checks"]]
    assert len(checks)==6 and all(r=={"unavailable":why} for r in checks)
    assert invoke("bench quality review",tasks,fail=True)


def test_conditional_observations_prose_titles_and_recommendations(invoke):
    from briefbench import intake
    text=("Three lessons we learned\nExamples\n"
          "When editing a Python report, the old implementation had duplicate logic.\n"
          "For web forms, our old layout was hard to read.\n"
          "设计网页时，我们发现按钮的颜色太浅。\n"
          "When editing Python reports, I recommend reviewing shared logic.\n"
          "修改 Python 报表时，列出共用的业务规则。")
    a,b=intake.extract(text)
    assert a["instruction"]=="I recommend reviewing shared logic."
    assert b["condition"]=="修改 Python 报表时" and b["instruction"]=="列出共用的业务规则。"
    item=invoke("bench article --inventory",dict(url="https://example.org/narrative",text=text),"--save")
    assert len(item["candidates"])==2
    for c in item["intake"]["claims"].values():
        assert c["quality"]["primary"]=="evolution" and c["quality"]["execution"]=="blocked"
        assert not c["admission"]["eligible"] and not c["quality"]["price"]


def test_an_object_name_cannot_replace_the_requested_outcome_or_its_direction(invoke):
    pages=["Choose a serif font to improve brand recognition.", "Ask for a higher converting layout.",
           "Increase the font size to drive subscriptions.", "Measure button loading speed.",
           "Verify form submission security.", "Use a keyboard to submit the form.",
           "Use a symmetrical layout.", "Reduce the contrast of the button label.",
           "Make the layout more trustworthy.", "Improve typography.", "选择一个更协调的配色。", "降低文字对比度。"]
    reports=["Adopt a hexagonal architecture.", "Duplicate logic to reduce runtime.",
             "Refactor the code to improve team morale.", "审查共享逻辑以提高处理速度。"]
    cases=[dict(condition=cond,instruction=txt) for cond,items in (("For web sign-up forms",pages),("For Python reports",reports)) for txt in items]
    rows=invoke("maintenance --diagnose",dict(questions=cases))["questions"]
    assert all(r["execution"]=="blocked" or r["family"] is None for r in rows)
    assert not any(r["state"]=="comparable" or r["price"] for r in rows)
    positive=["Avoid low contrast.", "Inspect font size.", "Test form submission.", "Test recovery from invalid input.",
              "Use a palette to improve contrast.", "检查字体大小。","避免重叠。"]
    qs=[dict(condition="For web sign-up forms",instruction=i) for i in positive]
    assert all(r["state"]=="comparable" for r in invoke("maintenance --diagnose",dict(questions=qs))["questions"])


def test_each_pair_can_be_consistent_while_batch_mixes_runtimes(invoke, standin):
    _, request = working_set(invoke, 1)
    bid, plan = batch(invoke, request)
    data = fill(plan, ["shared"])
    one = next(iter(plan["tasks"].values()))
    for key in [*one["controls"], *one["arms"].values()]:
        data["returns"][key]["answer"] = "drift"
    result = invoke("bench quality grade", data)
    study, = result["studies"].values()
    assert result["runtimes"] == ["changed", "fixture"]
    assert study["decisions"] == {"unknown": 4}
    assert study["requirements"] == {"mismatched runtime": 4}
    assert study["advice"] == "mismatched runtime" and study["paired_cost_n"] == 0
    assert result["cost"]["calls"] == 12 and result["cost"]["failed_or_unknown"]["calls"] == 0
    assert len(result["stops"]) == len(batch(invoke, request)[1]["stops"]) == 12
    assert invoke("bench quality blind", dict(batch=bid, reviewers=["one","two"], audience="team", settings="same"), fail=True)


def test_calibration_and_receipts_are_verified_on_every_reuse(invoke, standin):
    _, request = working_set(invoke, 1)
    request["kind"] = "development"
    bid, plan = batch(invoke, request)
    data = fill(plan, ["shared"])
    key, first = data["returns"].popitem()
    result = invoke("bench quality grade", data | dict(returns={key:first}))
    assert result["cost"]["missing"] == 11
    completed = invoke("bench quality grade", data)
    assert not completed["stops"] and completed["cost"]["tokens"] == 1400
    assert sum(k=="reports" for k,_ in standin) == 1
    proof, = {s["calibration"] for s in completed["records"].values()}
    home = log.data_dir(os.environ)/"quality"
    assert quality.load(home,"proof",proof)["runtimes"] == ["fixture"]
    assert invoke("bench quality report "+bid) == completed
    assert batch(invoke, request)[1]["reused"] == 12
    (home/("proof-"+proof+".json")).write_text("{}")
    assert "hash changed" in invoke("bench quality report "+bid, fail=True)
    assert "hash changed" in invoke("bench quality plan",request,fail=True)
    assert sum(k=="reports" for k,_ in standin) == 1


def test_matching_but_uncalibrated_runtime_preserves_cost_and_refuses_decision(invoke, standin):
    _, request = working_set(invoke, 1)
    bid, plan = batch(invoke, request | dict(kind="development"))
    data = fill(plan, ["drift"])
    for row in data["returns"].values():
        row["answer"] = "drift"
    result = invoke("bench quality grade", data)
    assert len(result["stops"]) == 12 and result["cost"]["failed_or_unknown"]["tokens"] == 1400
    assert all(r["unavailable"] == "runtime calibration failed" and "metrics" in r for r in result["records"].values())
    assert invoke("bench quality report "+bid) == result
    assert next(iter(result["studies"].values()))["decisions"] == {"unknown":4}
    assert sum(k=="reports" for k,_ in standin) == 1


def test_distinguish_a_new_environment_or_real_observers_from_local_checks(invoke):
    items=[("For Python reports","Measure duplicate logic after migrating to a different Python version."),
           ("For Python reports","Check coupling before the interpreter upgrade."),
           ("对于 Python 报表","升级 Python 后检查重复逻辑。"),
           ("For web signup pages","Have two different users review the contrast before publishing."),
           ("For web signup pages","Invite readers to check the spacing."),
           ("对于网页","请两位设计师复核对比度。")]
    rows=invoke("maintenance --diagnose",dict(questions=[dict(condition=c,instruction=i) for c,i in items]))["questions"]
    assert all(r["execution"]=="blocked" and r["state"]=="unsupported" and not r["price"] for r in rows)
    assert [r["next"] for r in rows]==["unsupported population"]*3+["separate workflow"]*3


def test_goals_preserve_downstream_effects_and_supported_conditions(invoke):
    items=[("For web signup pages","Prefer generous spacing to make the form feel more inviting."),
           ("对于网页","调整对比度以提升视觉吸引力。"),
           ("For Python reports","Simplify the code so the next maintainer can make a change in less time."),
           ("For web signup pages","Use generous spacing to make the product famous."),
           ("For small Python reporting modules","Look for duplicated rules before making code changes."),
           ("For web signup forms","Verify that error feedback is visible on invalid input."),
           ("For mobile sign-up forms","Look for overlapping labels."),
           ("对于网页表单","测试无效输入后能否恢复。"),
           ("For Python reporting functions","Review how a new rule is shared between two callers.")]
    rows=invoke("maintenance --diagnose",dict(questions=[dict(condition=c,instruction=i) for c,i in items]))["questions"]
    assert [r["primary"] for r in rows[:3]]==["appearance","appearance","maintenance"]
    assert all(r["state"]=="partial" for r in rows[:3])
    assert rows[3]["execution"]=="blocked"
    assert [r["primary"] for r in rows[4:]]==["evolution","interaction","layout","interaction","evolution"]
    assert all(r["state"]=="comparable" for r in rows[4:])


def test_descriptive_results_supply_context_without_becoming_instructions(invoke):
    from briefbench import intake
    text=("# For responsive web forms\nThe narrow view worked as expected. Each button had enough space.\n"
          "All versions passed the same check. Every form should show errors on invalid input.\n"
          "The design should have enough contrast.\n"
          "# 对于 Python 报表\n三个入口的处理结果不一致。两种方案都通过了。两个入口需要保持一致。请检查共享规则。")
    rows=intake.extract(text)
    assert [c["instruction"] for c in rows]==["Every form should show errors on invalid input.",
        "The design should have enough contrast.", "两个入口需要保持一致。", "请检查共享规则。"]
    assert any("两个入口" in v["text"] for v in rows[2]["context"])
    assert any("两种方案都通过" in v["text"] for v in rows[2]["context"])
    out=invoke("bench article --inventory",dict(url="https://example.org/observations",text=text))
    assert len(out["candidates"])==4


def test_holdout_protocol_includes_the_actual_measurement_assets(tmp_path):
    from briefbench import audit
    paths={file for group in SPEC["families"].values() for file in group["assets"]}
    paths.update(f"src/briefbench/{k}.py" for k in ("audit","diagnostics","intake","stats","admission"))
    for name in paths:
        dst=tmp_path/name
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes((ROOT/name).read_bytes())
    current=audit.protocol(ROOT,SETTINGS,{})
    assert current==audit.protocol(tmp_path,SETTINGS,{})
    file=tmp_path/"scripts/quality_page.html"
    file.write_bytes(file.read_bytes()+b"<!-- layout changed -->")
    assert current!=audit.protocol(tmp_path,SETTINGS,{})


def test_past_results_and_recommendations_do_not_require_a_line_break(invoke):
    from briefbench import intake
    cases=[
        ("We lost the old data layout. The developers spent a day on the migration.", []),
        ("The client chose the second version. Each participant selected a different page.", []),
        ("这次我们比较了两份报告。两种方案看起来差不多。", []),
        ("We tried both implementations. We suggest looking for duplicated logic.",
         ["We suggest looking for duplicated logic."]),
        ("The report took ten seconds. I recommended separating the business rules.",
         ["I recommended separating the business rules."]),
        ("The engineers kept the old interface. Assess duplicated code.",
         ["Assess duplicated code."]),
        ("上次我们做了两轮测试。两种方案应当有不同的出错提示。",
         ["两种方案应当有不同的出错提示。"]),
        ("For Python reports, address duplicated logic before refactoring.",
         ["address duplicated logic before refactoring."])]
    for text,want in cases:
        assert [c["instruction"] for c in intake.extract(text)]==want
    doc=dict(url="https://example.org/history",text="# For Python reports\n"+"\n".join(s for s,want in cases[:3]))
    res=invoke("bench article --inventory",doc)
    assert not res["candidates"] and not res["intake"]["quality"]["estimates"]
