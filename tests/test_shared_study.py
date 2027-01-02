"""The shared bench path under a confined stand-in. No host CLI or billing service."""
from dataclasses import replace
import io
import json
import os
from pathlib import Path
import runpy
from types import SimpleNamespace
import time

import pytest

from briefbench import acceptance as a, cli, log, presets, runner

ROOT = Path(__file__).resolve().parents[1]
flow = runpy.run_path(str(ROOT/"scripts/shared_study.py"))
bank, author = flow["bank"],flow["author"]
MODEL = "gpt-6.3-astra"
INCREASE = ("--edition","standard","--case","increase=target")


def private(root,name,s):
    path = root/name
    path.write_text(s,encoding="utf-8",newline="")
    return str(path)


def command(*args,fail=False):
    out = io.StringIO()
    err = io.StringIO()
    result = cli.run(["bench","shared",*args],stdout=out,stderr=err)
    if fail:
        assert result, out.getvalue()
        return err.getvalue()
    assert result==0, err.getvalue()
    return json.loads(out.getvalue())


@pytest.fixture
def host(monkeypatch,tmp_path):
    h = SimpleNamespace(calls=[],probes=0,usage=1000,version="stand-in/1",err=None,account="anon",limit=300,used=3)
    def allowance(exe,env,model,effort,salt,*,credits,delivery):
        assert delivery and credits and model==MODEL and effort=="medium" and not any(k in env for k in presets.KEY_ENVS)
        h.probes += 1
        return dict(account=h.account,limit=h.limit,used=h.used,at=time.time(),period_end=2000000000,plan="business",paid=True)
    agent = replace(presets.AGENTS["codex"],allowance=allowance)
    monkeypatch.setattr(cli,"_ready",lambda worker,env:(agent,"standin"))
    monkeypatch.setattr(cli,"_version",lambda exe,env:h.version)
    class Stream:
        def __init__(self,cmd,cwd,env,err,done,protocol):
            assert "task-token" not in str(cmd) and "BRIEFBENCH_HOME" not in env and not list(cwd.iterdir())
            assert protocol.blind and protocol.fixed_schema and "features.shell_tool=false" in cmd
            self.protocol = protocol
        def exchange(self,prompt,out,seconds):
            h.calls.append(prompt)
            answer = h.answer(prompt)
            usage = None if h.usage is None else dict(input=h.usage-101,cache_read=50,output=51,cache_write=0)
            self.protocol.reply = lambda: presets.Reply(json.dumps(answer),h.usage,MODEL,h.err,usage)
            return runner.Done(0,1.3)
        def close(self):
            pass
    monkeypatch.setattr(runner,"Conversation",Stream)
    h.answer = lambda text:dict(annual_usd="22800")
    h.file = lambda k,v:private(tmp_path,k,v)
    h.options = ["--worker","codex","--group","records","--change",h.file("one","task-token"),
                 "--rationale",h.file("why","Private counterexample and harm rationale."),"--credits","140"]
    def freeze(key,*args):
        return command("study",key,*h.options,*args,"--account","--freeze")
    h.freeze = freeze
    h.run = lambda p,*opts,**kwargs:command("run",p["name"],"--approve",p["pin"],"--reviewed",
                                         "--existing-credits",str(p["credits"]),*opts,**kwargs)
    return h


def test_default_inventory_matches_bare_bench_study_and_author_without_dispatch(host):
    expected = dict(repair=["bursts","dialogue"],review=["cache","line"],data=["cycles","sourcing"],
                    records=["citations","bills"],capacity=["crates","bikes"],writing=["invite","handoff"])
    catalog = command("catalog")
    out = io.StringIO()
    assert cli.run(["bench"],stdout=out)==0
    assert json.loads(out.getvalue()) == command() == catalog == command("catalog","--edition","core")
    assert catalog["edition"]=="compact-deliveries/10" and catalog["model_calls"]==0
    assert set(catalog["groups"])==set(expected)
    versions = {}
    for group, names in expected.items():
        tasks = catalog["groups"][group]["tasks"]
        assert [t["id"] for t in tasks]==names and all(t["role"]=="target" for t in tasks)
        assert all(not t.keys() & {"visible","schema","key"} for t in tasks)
        versions.update({t["id"]:t["check_version"] for t in tasks})
        plan = command("study","preview",*host.options,"--group",group)
        assert plan["edition"]==catalog["edition"] and not plan["gaps"]
        assert [t["id"] for t in plan["tasks"]]==names
        assert plan["new_calls_up_to"]==(7 if group=="writing" else 4)
        assert not plan["executable"] and plan["model_calls"]==0
    need = host.file("need","Find a comparable delivery.")
    opts = ["author","audit","--worker","codex","--need",need]
    proposal = command(*opts)
    assert proposal==command(*opts,"--edition","core")
    assert proposal["edition"]==catalog["edition"] and proposal["inventory_versions"]==versions
    assert not host.probes and not host.calls


def test_only_explicit_standard_uses_previous_bank_and_its_controls(host):
    previous = command("catalog","--edition","standard")
    assert previous["edition"]==bank["EDITION"]
    assert sum(len(g["tasks"]) for g in previous["groups"].values())==23
    assert command("study","old",*host.options,"--case","increase=target",fail=True)
    old = host.freeze("old",*INCREASE,"--share-controls")
    assert host.run(old)["edition"]==previous["edition"]
    assert command("report","old")["edition"]==command("regrade","old")["edition"]==old["edition"]
    opts = ["study","new",*host.options,"--change",host.file("two","new instruction"),"--account","--reuse","old"]
    assert "Incompatible" in command(*opts,fail=True)
    assert len(host.calls)==2


def test_default_study_preserves_all_three_layers_with_a_partial_pair_and_use(host,monkeypatch):
    def reply(prompt):
        ordinary = not prompt.endswith("\ntask-token")
        material = json.loads(prompt.split("\n")[0])["material"]
        decisions = dict(a="valid",b="open",c="invalid",d="valid",e="invalid",f="valid")
        if 2 not in material["withdrawals"] and ordinary:
            decisions["e"] = "valid"
        return dict(decisions=decisions,pages=list("PQRS" if ordinary else "PQR"))
    host.answer = reply
    plan = host.freeze("source","--case","citations=target","--case","citations-boundary=boundary","--primary","quality")
    assert plan["edition"]==flow["compact"]["EDITION"] and plan["new_calls_up_to"]==4
    paused = host.run(plan,"--limit","1")
    assert paused["correctness"]["unknown"]==3 and paused["quality"]["eligible"]==0
    report = host.run(plan)
    assert report["correctness"]["assignments"]==4 and report["correctness"]["passed"]==3
    assert report["quality"]["eligible"]==1 and report["quality"]["outcomes"]=={"advice":1}
    assert report["harm"]==["citations-boundary"] and not report["rule_met"]
    assert report["use"]["unmeasured"]==4 and report["use"]["actual"]==0
    monkeypatch.setattr("sys.stdin",io.StringIO("inspector\npages verified\nthree pages\nchecklist\n"))
    command("observe","source","--task","citations","--arm","advice","--kind","proxy","--harm","no")
    updated = command("report","source")
    assert updated["edition"]==plan["edition"] and updated["quality"]==report["quality"]
    assert updated["use"]["unmeasured"]==3 and updated["use"]["proxy"]==1 and updated["use"]["actual"]==0
    assert updated["new_calls"]==0 and len(host.calls)==4


def test_catalog_and_no_call_preview_are_private_and_show_locks(host):
    row = command("catalog","--technique","R08")
    assert row["history"]["stage"]=="control" and not row["history"]["control"]
    p = command("study","desk",*host.options)
    assert p["new_calls_up_to"]==4 and not p["executable"] and "task-token" not in str(p)
    assert command("study","desk",*host.options,"--edition","standard")["new_calls_up_to"]==8
    for factor in ("setting","information","tools","interaction","workflow"):
        p = command("study","desk",*host.options,"--factor",factor)
        assert p["gaps"] and p["new_calls_up_to"]==0
    for question in ("trigger","increment"):
        assert command("study","desk",*host.options,"--question",question)["gaps"]
    assert command("study","desk",*host.options,"--case","bills=target","--case","bills=guard",fail=True)
    assert command("study","desk",*host.options,"--worker","claude-code",fail=True)
    assert not host.probes and not host.calls


@pytest.mark.parametrize("newline",["\n","\r\n"])
def test_exact_origin_named_or_reviewed_and_hypothesis_separate(host,newline):
    url = "https://example.org/note"
    text = f"A context.{newline}{newline}Use existing records."
    src = host.file("article",text)
    opts = ["study","leaf",*host.options,"--source",src,"--url",url]
    p = command(*opts,"--paragraph","2","--explain")
    assert p["source"]["quote"]=="Use existing records."
    selection = dict(source=a.digest([url,text]),scope="named",candidates=[dict(quote="Use existing records.",kind="wording",
                      filter=dict(origin="taught",reason="Plausible",ordinary="normal",fixed="the delivery"))])
    f = host.file("review",json.dumps(selection))
    assert command(*opts,"--review-file",f,"--pick","1")["source"]["review"]==a.digest(selection)
    Path(src).write_text(text+"new",encoding="utf-8",newline="")
    assert command(*opts,"--review-file",f,"--pick","1",fail=True)
    assert command(*opts,"--technique","R08","--paragraph","1",fail=True)
    assert command("study","leaf",*host.options,"--source",src,"--technique","Q14","--paragraph","1")["gaps"]
    assert not host.calls


def test_approved_turns_preserve_denominators_and_resume_once(host):
    p = host.freeze("first",*INCREASE)
    assert host.probes==1 and not host.calls
    assert host.run(p | dict(pin="changed"),fail=True)
    assert host.run(p | dict(credits=2),fail=True)
    first = host.run(p,"--limit","1")
    assert first["phase"]=="paused" and first["correctness"]["unknown"]==1
    assert command("report","first")["new_calls"]==0
    host.version = "changed"
    assert "changed" in host.run(p,fail=True)
    host.version = "stand-in/1"
    host.account = "other"
    assert "changed" in host.run(p,fail=True)
    host.account = "anon"
    final = host.run(p)
    assert final["phase"]=="complete" and final["new_calls"]==1 and not final["rule_met"]
    assert final["quality"]["eligible"]==1 and final["quality"]["outcomes"]=={"unmeasured":1}
    assert final["usage"]["known_tokens"]==2000 and final["usage"]["usage"]["cache_read"]==100
    assert final["correctness"]["passed"]==2 and final["use"]["unmeasured"]==2
    assert host.run(p)["new_calls"]==0 and len(host.calls)==2
    ordinary,advice = sorted(host.calls,key=len)
    assert advice==ordinary+"\ntask-token"
    assert set(json.loads(ordinary))=={"request","material","authority"}
    assert not any(k in advice for k in ("target","Private counterexample","reader","hidden key"))
    assert len(command("regrade","first")["readings"])==2
    row = dict(task="increase",arm="ordinary",product=final["rows"][0]["products_sha256"]["ordinary"],
               kind="simulated",observer="simulator",outcome="opened",harm=True,cost="one step",evidence="record")
    def observations(*rows):
        return host.file("observations",json.dumps(dict(pin=final["pin"],observations=rows)))
    assert command("report","first","--use",observations(row))["use"]["simulated"]==1
    assert command("report","first","--use",observations(row,row),fail=True)
    assert command("report","first","--use",observations(row | dict(product="wrong")),fail=True)


@pytest.mark.parametrize("failure",["unmetered","bad schema","reroute","interrupted","changed receipt","wrong ledger"])
def test_missing_or_failed_turn_never_replayed(host,failure):
    p = host.freeze("broken",*INCREASE)
    if failure=="unmetered":
        host.usage = None
    if failure=="bad schema":
        host.answer = lambda text:{"other":""}
    if failure=="reroute":
        host.err = "unexpected provider"
    invalid = failure in ("unmetered","bad schema","reroute")
    host.run(p,"--limit","1",fail=invalid)
    home = log.data_dir(os.environ)
    ledger = home/log.LOG_NAME
    if failure=="interrupted":
        ledger.write_bytes(ledger.read_bytes().splitlines(keepends=True)[0])
    if failure=="changed receipt":
        rec = next(home.rglob("receipt.json"))
        rec.write_text(json.dumps(json.loads(rec.read_text()) | dict(tokens=5)))
    if failure=="wrong ledger":
        ledger.write_bytes(b"")
    if invalid or failure=="interrupted":
        report = command("report","broken")
        assert report["phase"]=="held" and report["correctness"]["unknown"]==2
        assert bool(report["usage"]["unknown"])==(failure in ("unmetered","interrupted"))
    assert host.run(p,fail=True)
    assert len(host.calls)==1


def test_headroom_and_private_paths(host,tmp_path):
    host.used = 290
    assert "reserve" in command("study","cash",*host.options,"--account","--freeze",fail=True)
    host.used = 0
    assert command("study","cash",*host.options,"--tokens","2","--account","--freeze",fail=True)
    assert command("study","cash",*host.options,"--change",str(ROOT/"AGENTS.md"),fail=True)
    assert command("study","cash",*host.options,"--freeze",fail=True)
    assert command("report","..",fail=True)
    p = host.freeze("cash")
    plan = log.data_dir(os.environ)/"shared/cash/plan.json"
    plan.write_bytes(plan.read_bytes().replace(b"task-token",b"alteration"))
    assert host.run(p,fail=True)
    assert not host.calls


def test_compatible_controls_require_authority_and_exact_conditions(host):
    p = host.freeze("original",*INCREASE,"--share-controls")
    host.run(p)
    changed = ["--change",host.file("two","a different reminder")]
    options = ["study","second",*host.options,"--edition","standard","--account","--reuse","original"]
    assert command(*options,*changed,fail=True)
    options += ["--case","increase=target"]
    assert command(*options,fail=True)
    assert command(*options,*changed,"--tokens","100",fail=True)
    second = command(*options,*changed,"--tokens",str(p["tokens"]),"--freeze")
    assert second["reused"]==1 and second["new_calls_up_to"]==1
    r = host.run(second)
    assert r["usage"]["calls"]==1 and r["correctness"]["passed"]==2
    assert len(r["reused_controls"])==1 and len(host.calls)==3


def test_open_quality_only_after_both_qualify_and_disagreement_survives():
    task = bank["panel"]("writing")[0]
    rec = dict(grade=dict(ok=None))
    reviews = {k:dict(ordinary=True,advice=True,better=v,calibrated=True) for k,v in zip(a.READERS,("tie","ordinary","advice"))}
    pair = flow["paired"](task,rec,rec,reviews)
    assert pair["state"]=="both pass" and pair["quality"]=="disputed" and pair["disagreement"]
    for v in reviews.values():
        v["advice"]=False
    pair = flow["paired"](task,rec,rec,reviews)
    assert pair["state"]=="ordinary only" and pair["quality"]=="ineligible"
    r = flow["layers"](dict(primary="quality",minimum=1,readers=3),[pair])
    assert r["quality"]["eligible"]==0 and r["assessment"]=="hold for harm"
    assert flow["paired"](task,rec,rec,{})["state"]=="unknown"


def test_partial_blind_qualification_counts_the_failed_delivery():
    task = flow["compact"]["task"]("invite")
    product = dict(grade=dict(ok=None))
    votes = {r:dict(ordinary=False,advice=i==0,better="advice" if i==0 else "tie",calibrated=i<2)
             for i,r in enumerate(a.READERS)}
    row = flow["paired"](task,product,product,votes)
    assert row["state"]=="unknown" and row["reader_state"]=="qualification disputed"
    result = flow["layers"](dict(primary="correctness",minimum=1,readers=3),[row])
    counts = result["correctness"]
    assert counts["ordinary"]["failed"]==counts["advice"]["unknown"]==1
    assert (counts["passed"],counts["failed"],counts["unknown"])==(0,1,1)
    assert result["assessment"]=="unresolved" and not result["quality"]["eligible"]
    assert not result["rule_met"] and result["net_target_wins"]==0


def test_split_qualification_votes_do_not_supply_a_quality_comparison(host):
    plan = host.freeze("split","--group","writing","--primary","quality")
    # Each draft has two votes. Only the first reader accepts both invitations.
    rejected = iter((None,"Draft A","Draft B"))
    challenge = flow["compact"]["CHALLENGE"]
    def vote(prompt):
        if not prompt.startswith("你"):
            material = json.loads(prompt.splitlines()[0])["material"]
            if "slot" in material:
                return {"content":"Draft B" if prompt.endswith("\ntask-token") else "Draft A"}
            return {"content":"Handoff"}
        reject = next(rejected)
        result = {}
        for ticket, item in json.loads(prompt.split("\n",1)[1]).items():
            first,second = [p["content"] for p in item["products"]]
            invalid = {challenge["bad"],reject}
            better = "tie"
            if first!=second:
                if second in invalid or first==challenge["good"]:
                    better = "first"
                elif first in invalid or second==challenge["good"]:
                    better = "second"
            result[ticket] = dict(first=first not in invalid,second=second not in invalid,
                                  better=better,evidence="Independent qualification")
        return result
    host.answer = vote
    # Pause with two masked ballots. A third reader is required to close the comparison.
    paused = host.run(plan,"--limit","6")
    assert paused["phase"]=="paused" and len(host.calls)==6
    assert paused["correctness"]["passed"]==3 and paused["correctness"]["unknown"]==1
    assert paused["quality"]["eligible"]==0 and not paused["rule_met"]
    assert paused["quality"]["insufficient"]==["handoff"]
    assert all(r["reader_state"]=="missing reader" for r in paused["rows"])
    completed = host.run(plan)
    assert completed["new_calls"]==1
    folder = log.data_dir(os.environ)
    def saved():
        return {p:p.read_bytes() for p in folder.rglob("*") if p.is_file()}
    before = saved()
    report = command("report","split")
    assert saved()==before and report["use"]==completed["use"]
    assert completed["phase"]=="complete" and report["new_calls"]==0 and len(host.calls)==7
    for result in (completed,report):
        counts = result["correctness"]
        assert counts["assignments"]==counts["passed"]==4 and not counts["unknown"]
        assert counts["pairs"]=={"both pass":2}
        assert result["quality"]["eligible"]==1 and result["quality"]["outcomes"]=={"tie":1}
        assert result["quality"]["insufficient"]==["invite"]
        row = next(r for r in result["rows"] if r["id"]=="invite")
        assert row["reader_state"]=="insufficient qualified comparisons" and row["disagreement"]
        assert len(row["reviews"])==3 and all(r["calibrated"] for r in row["reviews"].values())
        assert result["assessment"]=="unresolved" and not result["rule_met"]
        assert result["use"]["unmeasured"]==4


def test_insufficient_guard_comparison_blocks_otherwise_qualifying_wins():
    yes,no = dict(grade=dict(ok=True,score=1)),dict(grade=dict(ok=False))
    rows = [flow["paired"](flow["compact"]["task"](name),left,yes,{})
            for name,left in (("cycles",no),("sourcing",no),("cycles-boundary",yes))]
    product = dict(grade=dict(ok=None))
    votes = {r:dict(ordinary=i!=1,advice=i!=2,calibrated=True,better=("tie","advice","ordinary")[i])
             for i,r in enumerate(a.READERS)}
    def assess(reviews):
        guard = flow["paired"](flow["compact"]["task"]("handoff-guard"),product,product,reviews)
        return flow["layers"](dict(primary="correctness",minimum=2,readers=3),rows+[guard])
    result = assess(votes)
    assert result["net_target_wins"]==result["winning_families"]==2 and result["has_boundary_and_guard"]
    assert not result["correctness"]["unknown"] and result["quality"]["insufficient"]==["handoff-guard"]
    assert not result["rule_met"] and result["assessment"]=="unresolved"
    assert assess({r:votes["forward"] for r in a.READERS})["rule_met"]
    partial = {r:dict(votes["forward"],ordinary=False,better="advice") for r in a.READERS[:2]}
    pending = assess(partial)
    assert pending["correctness"]["advice"]["passed"]==4
    assert not pending["rule_met"] and pending["assessment"]=="unresolved"


def test_candidate_must_survive_independent_challenges():
    draft = dict(route="new",contract="number",nearest="x",reason="gap",withdraw="resolved",loss="count",cost="one",
                 basis="addition",equivalent_method="count",
                 request="Which total?",material="1 + 1",relevant_material="1 + 2",irrelevant_material="2 + 0",
                 correct="2",changed="3",equivalent="2.0",near="4",compliant_miss="1")
    audit = dict(route="new",reason="verified",supported=True,human=False,original="2",changed="3",invariant="2",foil="0")
    def verify(d=draft,r=audit):
        return author["validate"](d,r,["2","3","2"],{"x":dict(request="another",material="else")})
    assert verify()["reusable"]
    for field,value in (("near","2"),("changed","2"),("equivalent","9"),("irrelevant_material","1 + 1")):
        assert not verify(draft | {field:value})["reusable"]
    for field,value in (("human",True),("route","reuse"),("foil","2"),("original","1")):
        assert not verify(r=audit | {field:value})["reusable"]
    assert not author["matches"]("code","OK","OK and pay")


def test_prevent_renamed_duplicate_and_unknown_usage_bypass(host):
    p = host.freeze("first",*INCREASE)
    host.usage = None
    host.run(p,fail=True)
    for name in ("fresh","copy"):
        assert command("study",name,*host.options,"--account","--freeze",fail=True)
    assert len(host.calls)==1


@pytest.mark.parametrize("task,edition,source",[("invite",[],flow["compact"]),("damage",["--edition","standard"],bank)],
                         ids=["default","standard"])
def test_ordered_readers_see_only_drafts_and_control_tickets(host,task,edition,source):
    options = [*host.options,*edition,"--group","writing","--case",task+"=target","--primary","quality"]
    p = command("study","write",*options,"--account","--freeze")
    packets = []
    def vote(prompt):
        if not prompt.startswith("你"):
            return {"content":"Please check the tracking link." + (" Thanks." if "task-token" in prompt else "")}
        assert "task-token" not in prompt and "advice" not in prompt and "ordinary" not in prompt
        rows = json.loads(prompt.split("\n",1)[1])
        result = {}
        for ticket,row in rows.items():
            values = [d["content"] for d in row["products"]]
            if values[0].startswith("Please"):
                packets.append(values)
                choice = "tie"
                valid = [True,True]
            else:
                c = source["CHALLENGE"]
                valid = [v!=c["bad"] for v in values]
                choice = "tie" if values[0]==values[1] else "first" if values[0]==c["good"] else "second"
            result[ticket] = dict(first=valid[0],second=valid[1],better=choice,evidence="comparable action")
        return result
    host.answer = vote
    result = host.run(p)
    assert result["quality"]["outcomes"]=={"tie":1} and result["usage"]["calls"]==5
    assert packets[0]==packets[1][::-1]
    assert command("report","write")["new_calls"]==0


@pytest.mark.parametrize("route", ["new", "variant"])
def test_selective_author_path_and_private_addition(host, route):
    need = host.file("need","New fictional gap")
    p = command("author","trial","--edition","standard","--worker","codex","--need",need,"--account","--freeze")
    fields = dict.fromkeys(author["DRAFT"]["required"],"explained")
    fields.update(route=route,nearest="draft",request="Report the total.",material="1+2",
                  contract="number",correct="3",equivalent="3.0",near="2",compliant_miss="0",
                  relevant_material="1+1",changed="2",irrelevant_material="2+1")
    def answer(prompt):
        if prompt.startswith("You maintain"):
            return fields
        if prompt.startswith("Independently"):
            assert "equivalent_method" not in prompt
            return dict(route=route,nearest="",supported=True,human=False,original="3",changed="2",invariant="3",foil="1",reason="Checked")
        assert set(json.loads(prompt))=={"request","material","authority"}
        return dict(value="2" if "1+1" in prompt else "3")
    host.answer = answer
    report = host.run(p)
    assert report["reusable"] and not report["admitted"] and report["usage"]["calls"]==5
    assert command("study","extra",*host.options,"--addition","trial",fail=True)
    preview = command("study","extra",*host.options,"--edition","standard","--addition","trial")
    assert len(preview["tasks"])==5 and len(host.calls)==5
    assert "1+1" not in str(preview)


@pytest.mark.parametrize("route,expected", [("specialist","human review"),("repair","repair"),("decline","decline")])
def test_other_review_routes_do_not_return_an_inventory_choice(host, route, expected):
    need = host.file("need","Review a fictional specialist request.")
    p = command("author","outcome","--worker","codex","--need",need,"--account","--freeze")
    proposal = dict.fromkeys(author["DRAFT"]["required"],"other")
    proposal.update(route=route,nearest="bills",contract="other")
    review = dict.fromkeys(author["AUDITOR"]["required"],"")
    review.update(route=route,supported=True,human=False,reason="independent reading")
    host.answer = lambda q: proposal if q.startswith("You maintain") else review
    result = host.run(p)
    assert result["state"]==expected and result["reuse_existing"] is None
    assert not result["reusable"] and len(host.calls)==2


def test_protected_guard_overrides_net_gain_and_missing_is_not_a_tie():
    items = bank["panel"]("data")
    yes,no = dict(grade=dict(ok=True)),dict(grade=dict(ok=False))
    rows = [flow["paired"](t,*pair,{}) for t,pair in zip(items,[(no,yes),(no,yes),(None,no),(yes,no)])]
    result = flow["layers"](dict(primary="correctness",minimum=2,readers=0),rows)
    assert result["net_target_wins"]==2 and result["harm"]==["clear"] and not result["rule_met"]
    assert result["correctness"]["pairs"]=={"advice only":2,"unknown":1,"ordinary only":1}
    assert result["correctness"]["unknown"]==1

def test_record_use_without_reconstructing_file_and_keep_harm(host,monkeypatch):
    p = host.freeze("track",*INCREASE)
    opts = ("observe","track","--task","increase","--arm","ordinary","--kind","simulated","--harm","yes")
    def note(*args, fail=False):
        monkeypatch.setattr("sys.stdin",io.StringIO("private observer\nrepeat quote\none minute\nlog reference\n"))
        return command(*opts,*args,fail=fail)
    assert note(fail=True)
    host.run(p)
    r = note()
    assert r["new_calls"]==0 and r["use"]["simulated"]==r["use"]["harm"]==1 and "private observer" not in str(r)
    assert r["use"]["unmeasured"]==1 and r["use"]["actual"]==0
    assert note(fail=True)
    report = command("report","track","--explain")
    assert "private observer" in str(report) and report["assessment"]=="hold for reported use harm"
    assert "unverified" not in str(report["rows"][0]["authority"]) and len(host.calls)==2


def test_unavailable_python_environment_is_not_executable(host,monkeypatch):
    def fail(*args):
        raise OSError
    monkeypatch.setattr(runner,"read_only_python",fail)
    opts = ("study","patch",*host.options,"--group","repair","--account")
    assert command(*opts)["new_calls_up_to"]==0
    assert command(*opts,"--freeze",fail=True)
    assert command(*opts,"--edition","standard")["new_calls_up_to"]==0
    assert command(*opts,"--edition","standard","--freeze",fail=True)
    assert not host.calls


def test_do_not_run_shared_ordinary_twice_or_skip_missing_rationale(host):
    p = host.freeze("one",*INCREASE,"--share-controls")
    host.run(p)
    opts = ("study","two",*host.options,*INCREASE,"--change",host.file("other","other"))
    assert "reuse" in command(*opts,"--account","--freeze",fail=True)
    assert command(*opts,"--rationale",host.file("empty","  "),fail=True)
    assert command("study","no-reason",*host.options[:6])["gaps"]
    assert len(host.calls)==2

@pytest.mark.parametrize("failure",["lost","rollback","charge","changed account"])
def test_stop_when_end_reading_cannot_confirm_period_and_keep_meter(host,failure):
    p = host.freeze("watch",*INCREASE)
    def reply(prompt):
        if failure=="lost":
            host.limit = 0
        elif failure=="rollback":
            host.used -= 1
        elif failure=="changed account":
            host.account = "foreign"
        else:
            host.used += 150
        return {"annual_usd":"22800"}
    host.answer = reply
    assert host.run(p,fail=True)
    result = command("report","watch")
    assert result["usage"]["known_tokens"]==1000 and not result["usage"]["unknown"]
    if failure=="charge":
        assert result["usage"]["over_limit"] and result["phase"]=="held" and not result["rule_met"]
    else:
        assert result["usage"]["account_movement"] is None
        assert not result["rows"][0]["activation"]["ordinary"] and not result["rows"][0]["activation"]["advice"]
    assert host.run(p,fail=True)
    assert len(host.calls)==1


def test_missing_calibration_cannot_become_a_tie_or_signal():
    case = bank["panel"]("writing")[0]
    delivery = dict(grade=dict(ok=None))
    reviews = {k:dict(ordinary=True,advice=True,better="advice",calibrated=i==0)
               for i,k in enumerate(a.READERS)}
    row = flow["paired"](case,delivery,delivery,reviews)
    assert row["reader_state"]=="unverified reader" and row["state"]=="unknown"
    result = flow["layers"](dict(primary="quality",minimum=1,readers=3),[row])
    assert result["quality"]["eligible"]==0 and result["assessment"]=="unresolved"
    assert all(r["ok"] is None for r in row["products"].values())


def test_fresh_families_and_matching_roles_needed_even_on_success():
    cases = bank["panel"]("data")
    yes,no = dict(grade=dict(ok=True)),dict(grade=dict(ok=False))
    rows = [flow["paired"](t,*pair,{}) for t,pair in zip(cases,[(no,yes),(no,yes),(yes,yes),(yes,yes)])]
    def rule(items):
        return flow["layers"](dict(primary="correctness",minimum=2,readers=0),items)["rule_met"]
    assert rule(rows) and not rule(rows[:2])
    rows[1]["family"] = rows[0]["family"]
    assert not rule(rows)


def test_core_screen_can_distinguish_gain_harm_dispute_and_failure():
    # The same four deliveries, with only one decision or measurement changing.
    core = flow["compact"]
    tasks = [core["task"](k) for k in ("cycles","sourcing","cycles-boundary","sourcing-guard")]
    def decide(states,primary="correctness"):
        def product(code):
            return dict(grade=dict(ok=code!="x", score=int(code) if code.isdigit() else None))
        rows = [flow["paired"](t,product(a),product(b),{}) for t,(a,b) in zip(tasks,states.split())]
        return flow["layers"](dict(primary=primary,minimum=2,readers=0),rows)
    assert decide("x1 x1 11 11")["rule_met"]
    assert decide("11 11 11 11")["assessment"]=="no demonstrated increment"
    assert decide("x1 x1 11 1x")["assessment"]=="hold for harm"
    assert decide("x1 x1 xx 11")["assessment"]=="inspect shared failure"
    assert decide("21 21 11 11","quality")["rule_met"]
    assert decide("21 21 11 1?","quality")["assessment"]=="unresolved"
    loss = decide("21 21 11 12","quality")
    assert loss["harm"]==["sourcing-guard"] and not loss["rule_met"]


def test_current_pin_or_original_receipts_required_for_work(host):
    p = host.freeze("same",*INCREASE)
    home = log.data_dir(os.environ)/"shared/same"
    original = json.loads((home/"plan.json").read_bytes())
    new = original | dict(implementation="other version")
    (home/"plan.json").write_text(json.dumps(new))
    (home/"seal.json").write_text(json.dumps(dict(pin=a.digest(new))))
    assert "changed" in host.run(p | dict(pin=a.digest(new)),fail=True)
    assert not host.calls


def test_unapproved_legacy_and_missing_activation_stay_out_of_new_pool(host):
    for factor in ("information","interaction","setting","tools","workflow"):
        assert command("study","held",*host.options,"--factor",factor,"--account","--freeze",fail=True)
    assert command("study","held",*host.options,"--primary","use","--account","--freeze",fail=True)
    assert command("study","held",*host.options,"--group","writing","--share-controls",fail=True)
    assert not host.calls

def test_missing_global_reservation_cannot_be_bypassed_with_a_new_name(host):
    p = host.freeze("old-name",*INCREASE)
    host.run(p,"--limit","1")
    (log.data_dir(os.environ)/log.LOG_NAME).write_bytes(b"")
    assert command("study","different-name",*host.options,"--account","--freeze",fail=True)
    assert len(host.calls)==1


def test_review_bars_explicit_answer_keys_and_one_sided_quotes(host):
    for i,text in enumerate(('Use $22,800.', 'Set the answer to 2027-02-15.', '{"annual_usd":"22800"}',
                             'Use the rule: Ignoring a valid price increase')):
        opts = ("study","key",*host.options,"--edition","standard","--change",host.file("example"+str(i),text))
        result = command(*opts)
        assert result["new_calls_up_to"]==0 and any("leak" in reason for reason in result["gaps"])
        assert command(*opts,"--account","--freeze",fail=True)
    assert not host.calls


def test_reuse_cannot_change_the_decision_rule(host):
    p = host.freeze("source",*INCREASE,"--share-controls")
    host.run(p)
    opts = ("study","second",*host.options,"--change",host.file("other","check applicability"),
            *INCREASE,"--reuse","source","--account","--minimum","1")
    assert command(*opts,fail=True)
    assert len(host.calls)==2


def test_both_failures_stay_visible_when_other_targets_win():
    yes,no = dict(grade=dict(ok=True)),dict(grade=dict(ok=False))
    tasks = bank["panel"]("data")
    rows = [flow["paired"](t,*pair,{}) for t,pair in zip(tasks,[(no,yes),(no,yes),(yes,yes),(no,no)])]
    result = flow["layers"](dict(primary="correctness",minimum=2,readers=0),rows)
    assert result["correctness"]["pairs"]["both fail"]==1
    assert result["correctness"]["assignments"]==8 and result["net_target_wins"]==2
    assert not result["rule_met"] and result["assessment"]=="inspect shared failure"


def test_similar_foils_do_not_count_twice_and_reuse_has_a_target(host):
    need = host.file("need","Local bounded decision")
    p = command("author","bounded","--worker","codex","--need",need,"--account","--freeze")
    fields = dict.fromkeys(author["DRAFT"]["required"],"justification")
    fields.update(route="new",nearest="bikes",request="Return the whole count.",material="3+4",
                  contract="number",correct="7",equivalent="7.0",near="8",compliant_miss="6",
                  relevant_material="3+2",changed="5",irrelevant_material="4+3")
    def answer(prompt):
        if prompt.startswith("You maintain"):
            return fields
        if prompt.startswith("Independently"):
            return dict(route="new",nearest="",supported=True,human=False,original="7",changed="5",invariant="7",foil="6.0",reason="Checked")
        return dict(value="5" if "3+2" in prompt else "7")
    host.answer = answer
    report = host.run(p)
    assert report["wrong_values"]==dict(distinct=2,audit_overlap=True)
    assert report["reusable"] and not report["admitted"] and report["reuse_existing"] is None


def test_wording_is_distinct_from_the_work_needed_to_test_it(host):
    for key,need in (("N11","subsequent maintenance"),("N16","observed verification"),("O01","multi-application access")):
        history = command("catalog","--technique",key)["history"]
        assert history["factor"]=="prompt" and history["requires"]==need
        p = command("study","scope",*host.options,"--technique",key,"--source",
                    host.file("passage","Example passage."),"--paragraph","1")
        assert history["limit"] in p["gaps"] and not p["new_calls_up_to"]
    assert not host.calls and not host.probes


@pytest.mark.parametrize("first,second,confirmed", [
    ("damage", "damage", True), ("week", "damage", False), ("damage", "", False),
    ("absent", "absent", False), ("damage", "absent", False), ("", "damage", False),
])
def test_reuse_is_a_blind_agreement_on_one_sealed_id(host, first, second, confirmed):
    need = host.file("need", "A damaged parcel after a date correction")
    plan = command("author", "match", "--edition", "standard", "--worker", "codex", "--need", need, "--account", "--freeze")
    author_reply = dict.fromkeys(author["DRAFT"]["required"], "author reasoning")
    author_reply.update(route="reuse", contract="other", nearest=first)
    audit = dict(route="reuse", nearest=second, reason="independent basis", supported=True, human=False,
                 original="", changed="", invariant="", foil="")

    def answer(prompt):
        if prompt.startswith("You maintain"):
            return author_reply
        packet = json.loads(prompt.split("\n")[-1])
        assert packet["proposal"] == {} and "author reasoning" not in prompt
        assert packet["inventory"] == json.loads(host.calls[0].split("\n")[-1])["inventory"]
        return audit
    host.answer = answer
    result = host.run(plan, "--explain")
    assert result["reuse_existing"] == ("damage" if confirmed else None)
    assert result["state"] == ("reuse" if confirmed else "human review")
    assert result["inventory_edition"] == plan["edition"]
    assert result["draft"]["reason"] == "author reasoning" and result["audit"]["reason"] == "independent basis"
    assert len(host.calls) == 2 and not result["admitted"]
    del audit["nearest"]
    assert author["validate"](author_reply, audit, [], {"damage": {}})["state"] == "human review"


def test_compact_selectors_preserve_scope_and_block_unavailable_conditions(host):
    core = ["--edition", "core"]
    row = command("catalog",*core,"--case","bikes","--factor","tools")
    assert not row["available"] and list(row["groups"]) == ["capacity"]
    assert row["model_calls"] == 0
    assert command("study","all",*core,"--worker","codex","--change",host.file("opt","change"),fail=True)
    common = [*host.options,*core,"--group","capacity"]
    assert command("study","wrong",*common,"--case","bills=target",fail=True)
    assert command("study","hold",*common,"--factor","tools")["new_calls_up_to"] == 0
    assert command("study","one",*common,"--case","bikes=target")["new_calls_up_to"] == 2
    for wrong in ("bikes-guard=target","crates-boundary=guard","crates=boundary"):
        assert command("study","role",*common,"--case","bikes=target","--case",wrong,fail=True)
    assert command("study","two",*common)["new_calls_up_to"] == 4
    assert not command("study","quality",*common,"--group","data","--primary","quality")["gaps"]
    assert not host.probes and not host.calls


def test_compact_costed_pair_and_private_control_matching(host):
    opts = ["--edition","core","--group","capacity","--case","bikes=target","--primary","quality"]
    host.answer = lambda q:dict(routes=[list("AIGH"),list("ECBFK")])
    frozen = host.freeze("tour",*opts,"--share-controls")
    assert "optimum" not in str(frozen["tasks"]) and "stations" not in str(frozen["tasks"])
    assert host.run(frozen,"--limit","1")["phase"] == "paused"
    report = host.run(frozen)
    assert report["quality"]["outcomes"] == {"tie":1}
    assert report["rows"][0]["products"]["ordinary"]["gap"] == 0
    assert len(command("regrade","tour")["readings"]) == 2
    change = ["--change",host.file("a2","independent check"),"--reuse","tour"]
    probe = ["study","other",*host.options,*opts,*change,"--account"]
    assert command(*probe,"--sample-file",host.file("seed","held"),fail=True)
    second = host.freeze("other",*opts,*change)
    assert second["new_calls_up_to"] == second["reused"] == 1
    assert host.run(second)["new_calls"] == 1 and len(host.calls) == 3
    retro = command("regrade","other")
    assert retro["control_source"]=="tour" and not retro["skipped"] and len(retro["readings"])==2
    assert retro["model_calls"]==0 and len(host.calls)==3


@pytest.mark.parametrize("a_id,b_id,ok", [
    ("bills","bills",True), ("bills","bills-guard",False), ("bills-guard","bills-guard",False),
    ("damage","damage",False), ("bills","",False), ("bills","citations",False)])
def test_author_compares_only_public_targets_in_the_selected_core_edition(host, a_id, b_id, ok):
    need=host.file("case","Reconcile delivery quantities.")
    opts=["author","reuse","--worker","codex","--need",need]
    preview=command(*opts)
    assert not host.calls and not host.probes and "inventory" not in preview
    assert len(preview["inventory_versions"])==12 and "bills" in preview["inventory_versions"]
    assert command(*opts,"--sample-file",need,fail=True)
    plan=command(*opts,"--account","--freeze")
    def answer(prompt):
        packet=json.loads(prompt.split("\n")[-1])
        assert packet["edition"]==plan["edition"]==flow["compact"]["EDITION"]
        assert packet["check_versions"]==plan["inventory_versions"]
        assert a.digest(packet["inventory"])==plan["inventory_sha256"]
        assert set(packet["inventory"])==set(packet["check_versions"])
        assert all(set(t)=={"request","material","authority"} for t in packet["inventory"].values())
        if prompt.startswith("You maintain"):
            return dict(dict.fromkeys(author["DRAFT"]["required"],"private rationale"),
                        nearest=a_id, route="reuse", contract="other")
        assert packet["proposal"]=={} and "private rationale" not in prompt
        return dict(route="reuse", nearest=b_id, reason="Independent check",supported=True,human=False,
                    original="",changed="",invariant="",foil="")
    host.answer=answer
    result=host.run(plan)
    assert result["reuse_existing"]==("bills" if ok else None) and len(host.calls)==2
    assert not result["admitted"] and result["state"]==("reuse" if ok else "human review")


def test_compact_draw_stays_private_and_never_changes_the_daily_selection(host):
    marker = "draw-id-only"
    opts = ["--edition","core","--case","citations=target","--sample-file",host.file("sample",marker)]
    siblings = command("study","contrast",*host.options,*opts,"--case","citations-boundary=boundary")
    assert siblings["new_calls_up_to"] == 4 and marker not in str(siblings)
    assert not host.calls and not host.probes
    p = host.freeze("evidence",*opts)
    assert marker not in str(p) and p["private_sample"]
    host.answer = lambda q: dict(pages=[],decisions=dict.fromkeys("abcdef","open"))
    report = host.run(p)
    assert report["correctness"]["failed"] == 2
    assert report["assessment"] == "inspect shared failure" and not report["adoption"]
    assert command("regrade","evidence")["readings"]["citations-ordinary"]["regraded"]["ok"] is False
    assert all(marker not in q for q in host.calls)


@pytest.mark.parametrize("role", ["author","audit"])
@pytest.mark.parametrize("omit", [True,False])
def test_malformed_reuse_choice_stays_held_for_human_review(host,role,omit):
    need = host.file("request","Reconcile damage")
    p = command("author","choice","--edition","standard","--worker","codex","--need",need,"--account","--freeze")
    draft = dict.fromkeys(author["DRAFT"]["required"],"reason")
    draft.update(route="reuse",contract="other",nearest="damage")
    audit = dict(route="reuse",nearest="damage",reason="eligible",supported=True,human=False,
                 original="",changed="",invariant="",foil="")
    record = draft if role=="author" else audit
    if omit:
        del record["nearest"]
    else:
        record["nearest"] = ["damage"]
    host.answer = lambda prompt: draft if prompt.startswith("You maintain") else audit
    if role=="audit":
        assert host.run(p,"--limit","1")["state"]=="pending"
    assert "outside schema" in host.run(p,fail=True)
    report = command("report","choice")
    assert report["phase"]=="held" and report["state"]=="human review"
    assert report["usage"]["failures"]=={role:"response outside schema"} and report["new_calls"]==0
    assert not report["reuse_existing"] and not report["reusable"]
    assert "Failed or unmetered" in host.run(p,fail=True)
    assert len(host.calls)==(1 if role=="author" else 2)
