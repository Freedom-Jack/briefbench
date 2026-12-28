"""Synthetic archives and offline decisions. No host, account, saved product or real assignment."""
import json
import os
from urllib.parse import urlsplit

from briefbench import acceptance as a, log
from test_acceptance import CLI, NOTE, ROOT, TASKS, URL, ballots, freeze, plan, results
from test_outcome_panel import design, write
from test_quality import invoke
from test_research_decisions import inputs


def archive(tmp_path,invoke,*,failed_targets=False):
    p = plan()
    info = freeze(p)
    pin = info["approval"]
    folder = tmp_path/"archive"/pin
    folder.mkdir(parents=True)
    write(folder/"frozen.json",dict(preview=info,plan=p))
    source = tmp_path/"assignment"
    source.mkdir()
    (source/"articles.txt").write_text(URL)
    (source/"techniques.txt").write_text("1. Example")
    write(source/"plan.json",p)
    for k,s in p["studies"].items():
        sub = folder/k
        sub.mkdir()
        write(sub/"reading.json",dict(verified=True))
        write(sub/"link.json",dict(source=a.digest([URL,NOTE]),reading=a.digest(dict(verified=True))))
        pairs = results(s,k)
        if failed_targets:
            for c in s["cases"]:
                if c["role"]=="target":
                    pairs[k,c["id"]]["ordinary"]["valid"] = False
        jobs = ["source-private-reading"]
        for (_,name),products in pairs.items():
            (sub/name).mkdir()
            for arm,product in products.items():
                write(sub/name/(arm+".json"),product)
                jobs.append(name+"-"+arm+"-delivery0")
        for reader in a.READERS:
            base = TASKS["build_review"](pin,k,s,pairs,reader)
            write(sub/(reader+".json"),dict(pin=a.digest(base),answer=ballots(base[-1])))
            jobs.append("review-private-"+reader)
        for job in jobs:
            turn = folder/"turns"/(k+"-"+job)
            turn.mkdir(parents=True)
            start = dict(study=pin,name=turn.name,model="reader" if job.startswith("review") else "base",effort="medium")
            write(turn/"start.json",start)
            write(turn/"finish.json",dict(start=a.digest(start),tokens=1,seconds=1,model=start["model"],code=0))
    total = info["maximum_calls"]
    end = dict(state="finished",started=total,finished=total,tokens=total,closed="fixture",evidence=CLI["evidence_pin"](folder))
    write(folder/"end.json",end)
    links = dict(receipt=pin,evidence=end["evidence"],links={"T01":["R07"]})
    def remember(fail=False):
        return invoke("bench acceptance",None,str(source),"--report","--receipt",pin,"--remember",str(folder),
                      "--links",write(tmp_path/"links.json",links),fail=fail)
    return folder,links,remember


def advice(pin,**values):
    return dict(pin=pin,action="stop",basis="preference",goal="PRIVATE_local handoff",ordinary="one form",
                delta="different layout",harm="more space",unknown="fewer errors",investment="none",
                recommendation="conditional",condition="for the requested print format",reason="honor the format") | values


def test_replay_requires_real_inputs_and_does_not_replace_public_evidence(invoke,tmp_path):
    folder,links,remember = archive(tmp_path,invoke)
    links["links"]["missing"] = ["R07"]
    assert "registered" in remember(fail=True)
    del links["links"]["missing"]
    assert remember()["slots"]==["A01","T01"]
    result = invoke("test --lookup R07")
    assert result["verdict"]=="no-room"
    ref = folder.name+"/T01"
    item, = result["local_history"]["records"].values()
    assert item["ref"]==ref and item["quality"]=={"advice":3} and not result["local_history"]["approved"]
    assert NOTE not in str(result) and "finished" not in str(item)
    assert len(invoke("test --lookup",None,URL)["local_history"]["records"])==2
    assert len(invoke("bench article",None,URL)["local_history"]["records"])==2
    variant = URL.replace("example.org","EXAMPLE.ORG")+"/#other"
    assert len(invoke("test --lookup",None,variant)["local_history"]["records"])==2
    full = invoke("test --lookup --explain @T01")
    assert full["local_history"]["records"][ref]["support"]==NOTE and "SECRET_SETTING" not in str(full)
    note = advice(result["practice_review"]["pin"],action="reuse",basis="history",references={ref:"same scope"})
    def decide(fail=False):
        return invoke("test --lookup R07",None,"--decision",write(tmp_path/"choice.json",{"lookup":note}),fail=fail)
    assert decide()["practice"]["lookup"]["label"]=="特定情况下使用"
    note["references"] = {"T01":"unbound"}
    assert "references" in decide(True)
    note["references"] = {ref:"same scope"}
    write(folder/"T01/desk/advice.json",dict(valid=True,content="substitution",wall_seconds=1))
    lost = invoke("test R07")["local_history"]
    assert lost["warnings"] and not lost["records"]
    assert "Revisit" in decide(True)
    assert "receipt changed" in remember(True)


def test_rehashed_archive_cannot_hide_a_mismatched_worker(invoke,tmp_path):
    folder,links,remember = archive(tmp_path,invoke)
    turn = folder/"turns/T01-desk-ordinary-delivery0/finish.json"
    write(turn,log.json_object(turn.read_bytes())|dict(model="other"))
    end = folder/"end.json"
    links["evidence"] = CLI["evidence_pin"](folder)
    write(end,log.json_object(end.read_bytes())|dict(evidence=links["evidence"]))
    assert "turn settings" in remember(True)
    assert not invoke("test --lookup @")["local_history"]["records"]


def test_only_guard_quality_cannot_settle_target_use(invoke,tmp_path):
    folder,_,remember = archive(tmp_path,invoke,failed_targets=True)
    remember()
    result = invoke("test --lookup @T01")
    ref = folder.name+"/T01"
    row = result["local_history"]["records"][ref]
    assert not row["target_quality_observed"] and row["quality"]=={"advice":1}
    note = advice(result["practice_review"]["pin"],action="reuse",basis="history",references={ref:"same form"})
    def decide(fail=False):
        return invoke("test --lookup @T01",None,"--decision",write(tmp_path/"choice.json",{"lookup":note}),fail=fail)
    assert "Flagged history" in decide(True)
    note["finding"] = dict(reference=ref,case="phone",layer="quality",observed="advice")
    assert "guard" in decide(True)
    note["finding"]["case"]="desk"
    assert "No such observation" in decide(True)
    note["finding"].update(layer="qualification",observed="advice only")
    choice = decide()["practice"]["lookup"]
    assert choice["finding"]==note["finding"] and choice["effect"]=="unverified"
    assert choice["pair"]["observed"]=={"qualification":"advice only"}
    assert choice["label"]=="特定情况下使用" and not choice["approved"]
    assert "PRIVATE_" not in str(choice)


def test_source_leads_survive_anchors_but_never_register_or_close_a_pick(invoke,tmp_path):
    entries = json.loads((ROOT/"bench/public-evidence.json").read_bytes())["updates"]["entries"]
    source = next(v["source"] for v in entries.values() if "#" in v["source"])
    ids = {k for k,v in entries.items() if v["source"]==source}
    link = urlsplit(source)
    url = link._replace(netloc=link.netloc.upper(),path=link.path+"/",fragment="another").geturl()
    old = invoke("bench article",None,url)
    assert not old["registered"] and not old["coverage"] and not old["cold_controls"]
    leads = old["source_history"]["entries"]
    assert len(ids)>1 and set(leads)==ids and all(v["source"]==source for v in leads.values())
    assert ids <= dict(invoke("test",None,url)["lines"]).keys()
    assert not invoke("bench article",None,source.split("#")[0]+"?edition=other")["source_history"]["entries"]

    doc = dict(url=url,text=NOTE)
    first = invoke("bench article",doc,"--summary")
    candidate = dict(quote=NOTE,kind="workflow",filter=dict(origin="shown",fixed="notice",ordinary="write directly",
                                                         reason="one change"))
    review = dict(source=first["source_review"]["source"],scope="named",candidates=[candidate])
    flags = ("--review-file",write(tmp_path/"read.json",review))
    for neutral in (first,invoke("test --evaluation",doc),invoke("bench article",doc,*flags,"--seal")):
        assert "source_history" not in neutral and all(k not in str(neutral) for k in ids)
    full = invoke("bench article",doc,*flags)
    summary = invoke("bench article",doc,*flags,"--summary")
    assert summary["source_history"]["entries"]==leads and summary["lock"]==full["lock"]
    question = full["evaluation"]["claims"]["1"]["research"]
    assert set(question["same_source_leads"])==ids and not question["history"]
    assert not summary["closed"] and not summary["local_history"]["questions"]["1"]["available"]
    assert invoke("test --evaluation",doc,*flags,"--explain")["source_history"]["entries"]==leads


def test_external_stop_alongside_public_hold_is_a_separate_local_lead(invoke,tmp_path):
    entries = json.loads((ROOT/"bench/public-evidence.json").read_bytes())["updates"]["entries"]
    key,other = next((k,j) for k,r in entries.items() for j,s in entries.items()
                     if k!=j and r["stage"]=="hold" and r["source"]==s["source"])
    source = entries[key]["source"]
    old = invoke("test --lookup",None,key)
    assert "No local index" in dict(old["lines"])["History scope"]
    home = log.data_dir(os.environ)
    home.mkdir(exist_ok=True)
    index = {key:dict(notes=dict(topic="amended notices",tested="ordinary only",unknown="independent review",
                                reopen="new omissions"),source=source+"#test")}
    write(home/"history-index.json",index)
    assert "new omissions" not in str(invoke("test --evaluation",dict(url=source,text=NOTE)))
    assert key in dict(invoke("test --lookup",None,"amended notices")["lines"])
    assert "new omissions" not in str(invoke("test --lookup",None,other))
    note = advice(old["practice_review"]["pin"],basis="external",citation="Local archive, amendments only")
    path = write(tmp_path/"choice.json",dict(lookup=note))
    checked = invoke("test --lookup --explain",None,key,"--decision",path)
    assert checked["quality"]==old["quality"] and checked["practice"]["lookup"]["action"]=="stop"
    assert dict(checked["lines"])["Local · reopen"]=="new omissions"
    assert "Revisit" in invoke("test --lookup",None,other,"--decision",path,fail=True)
    index[key]["source"] = URL
    write(home/"history-index.json",index)
    assert "different" in dict(invoke("test --lookup",None,key)["lines"])["History scope"].lower()
    assert key in dict(invoke("test",None,source)["lines"]) and key in dict(invoke("test",None,URL)["lines"])


def test_no_prior_answers_in_first_read_and_no_silent_change_of_question(invoke,tmp_path):
    folder,_,remember = archive(tmp_path,invoke)
    remember()
    doc = dict(url=URL,text=NOTE)
    initial = invoke("bench article",doc,"--summary")
    assert "local_history" not in initial
    candidate = dict(quote=NOTE,kind="workflow",filter=dict(origin="shown",fixed="notice",ordinary="write directly",
                                                         reason="one change"))
    review = dict(source=initial["source_review"]["source"],scope="named",candidates=[candidate])
    def read(*args,fail=False):
        return invoke("bench article",doc,"--review-file",write(tmp_path/"read.json",review),*args,fail=fail)
    assert "local_history" not in read("--seal")
    first = read("--summary")
    current = first["local_history"]["questions"]["1"]
    assert len(current["same_source_revision"])==2
    note = advice(current["pin"])
    path = write(tmp_path/"choice.json",{"1":note})
    decision = read("--summary","--decision",path)
    assert decision["lock"]==first["lock"] and decision["closed"]["stop"]==["1"] and not decision["agenda"]
    assert "PRIVATE_" not in str(decision) and not decision["priorities"]["work"]
    assert "reviewed preview" in read("--seal","--decision",path,fail=True)
    candidate["filter"]["fixed"] = "new task"
    assert "Revisit" in read("--decision",path,fail=True)
    assert "PRIVATE_" not in str(read("--summary"))
    home = log.data_dir(os.environ)
    pointer, = home.glob("assignment-*.json")
    write(pointer,{"score":"win"})
    assert read("--summary")["local_history"]["warnings"]


def test_named_gap_keeps_design_work_visible_without_granting_preparation(invoke,tmp_path):
    from test_research import question

    doc,item = question()
    review = invoke("bench article",doc)["source_review"]["review"]
    review.update(scope="named",candidates=[dict(quote=item["quote"],kind=item["kind"],condition=item["condition"],
        filter=dict(origin="taught",fixed="Resolve eligibility",ordinary="Choose whether to ask",
                    reason="A clarification may resolve a missing rule"))])
    flags = ("--review-file",write(tmp_path/"reading.json",review),"--summary")
    draft = invoke("bench article",doc,*flags)
    note = dict(pin=draft["local_history"]["questions"]["1"]["pin"],action="gap",goal="Resolve eligibility",
                gap="Incremental effect of asking",reason="Ordinary work may already ask",flip="No missed decisions")
    result = invoke("bench article",doc,*flags,"--decision",write(tmp_path/"gap.json",{"1":note}))
    assert "evaluation.role" in result["next"] and "borrow" in result["next"]
    assert result["lock"]==draft["lock"] and not result["prepare_picks"] and not result["preview_picks"]
    assert not result["approved"] and not result["model_calls"]


def test_only_an_existing_eligible_gap_can_reach_preparation(invoke,tmp_path):
    doc,item,bank = design()
    run = inputs(invoke,tmp_path,doc,bank,item)
    first = run("--save")
    assert first["prepare_picks"]==["1"]
    pin = first["local_history"]["questions"]["1"]["pin"]
    note = advice(pin)
    def evaluate(*flags,fail=False):
        return run("--decision",write(tmp_path/"choice.json",{"1":note}),*flags,fail=fail)
    assert not evaluate("--summary")["prepare_picks"]
    assert "unresolved" in evaluate("--pick","1","--plan","--prepare",fail=True)
    del note["condition"]
    assert "condition" in evaluate(fail=True)
    note = dict(pin=pin,goal="amended orders",action="check",gap="counting",reason="check prior work",flip="a missed order")
    assert not evaluate("--summary")["prepare_picks"]
    note["action"] = "gap"
    preview = evaluate("--summary")
    assert preview["prepare_picks"]==["1"] and not preview["preview_picks"]
    assert "--pick 1 --plan --prepare" in preview["next"]
    entry = ("test --evaluation",doc,"--review-file",str(tmp_path/"judgments.json"),"--bank",str(tmp_path/"bank.json"))
    plain = dict(invoke(*entry)["lines"])
    assert "briefbench bench article" in plain["Next"] and "--bank BANK" in plain["Next"]
    assert "replace --save with --pick 1 --plan --prepare" in plain["Full batch"]
    card = invoke(*entry,"--decision",str(tmp_path/"choice.json"))
    step = dict(card["lines"])["Next"]
    assert step==preview["next"] and "briefbench bench article FILE --review-file REVIEW" in step
    assert "--bank BANK" in step and "--save without --decision" in step and "--prepare --decision CHOICE" in step
    prepared = evaluate("--pick","1","--plan","--prepare")
    assert prepared["practice"]["action"]=="gap" and not prepared["approved"] and prepared["model_calls"]==0
    assert "reviewed preview" in evaluate("--pick","1","--plan",fail=True)


def held_question(invoke,tmp_path,*,mixed=False):
    doc,item,bank = design()
    worker = dict(agent="fixture",version="v1",model="base",effort="normal")
    op = dict(host="fixture",version="v1",model="base",effort="normal",tools=[],steps=[],command="none",system="none")
    item.update(kind="workflow",operation=dict(ordinary=op,advice=op|dict(steps=["inspect each obligation"])))
    bank["supplied_worker"] = worker
    items = [item]
    if mixed:
        doc["text"] += "\n\nCheck cancellations separately."
        items.append(item|dict(quote="Check cancellations separately",
                    operation=dict(ordinary=op,advice=op|dict(steps=["check cancellation status"]))))
    run = inputs(invoke,tmp_path,doc,bank,*items)
    first = run("--save")
    assert "1" in first["prepare_picks"]
    pin = first["evaluation"]["claims"]["1"]["research"]["investment"]["pin"]
    bank["decisions"] = {"1":dict(pin=pin,path="hold",reason="PRIVATE_low value")}
    final = run("--save")
    assert final["lock"]!=first["lock"] and "cases" not in final["evaluation"]["claims"]["1"]
    assert final["evaluation"]["claims"]["1"]["assemble"]
    return doc,run,first,final


def test_no_preparation_for_taskless_hold_and_keep_real_sibling(invoke,tmp_path):
    doc,run,_,frozen = held_question(invoke,tmp_path,mixed=True)
    summary = run("--summary")
    assert summary["lock"]==frozen["lock"]
    assert summary["prepare_picks"]==frozen["prepare_picks"]==["2"]
    assert "for 2." in summary["next"] and "for 1" not in summary["next"]
    assert "No executable batch" in run("--pick","1","--plan","--prepare",fail=True)
    assert run("--pick","2","--plan","--prepare")["materials"]["tasks"]
    lines = run(card=True)["lines"]
    assert "--pick 2 --plan --prepare" in str(lines) and "--pick 1 --plan" not in str(lines)


def test_private_stop_in_fresh_processes_with_missing_and_conflicting_material(invoke,tmp_path):
    import hashlib, json, subprocess, sys
    from briefbench.paired_session import digest

    _,_,remember = archive(tmp_path,invoke)
    remember()
    measured = invoke("test --lookup R07")
    doc,run,first,final = held_question(invoke,tmp_path)
    assert not final["prepare_picks"] and "--prepare" not in str(run("--summary"))
    assert "--prepare" not in str(run(card=True))
    home = log.data_dir(os.environ)
    plans = {p:p.read_bytes() for p in home.glob("evaluation-*.json")}
    assert len(plans)==2
    note = advice(final["local_history"]["questions"]["1"]["pin"],investment="PRIVATE_threshold")
    extra = tmp_path/"PRIVATE_pair"
    extra.write_bytes(b"PRIVATE_input")
    title = "Which checks help amended orders?"
    link = dict(title=title,pick="1",decision=digest(note),materials={extra.name:hashlib.sha256(extra.read_bytes()).hexdigest()},
                display=dict(scope="Complex orders",why="Simple counts already work",reopen="New costly omissions"))
    opts = ["--evaluation",tmp_path/"article.json","--review-file",tmp_path/"judgments.json","--bank",tmp_path/"bank.json",
            "--decision",write(tmp_path/"note.json",{"1":note}),"--remember-stop",tmp_path/"link.json"]
    def call(*args,fail=False,text=False):
        p = subprocess.run([sys.executable,"-c","from briefbench.cli import main; main()","test",
                            *([] if text else ["--json"]),*args],capture_output=True,encoding="utf8")
        if fail:
            assert p.returncode==2 and not p.stdout and "Traceback" not in p.stderr,p
            return p.stderr
        assert p.returncode==0,p.stderr
        return p.stdout if text else json.loads(p.stdout)
    def retain(**kw):
        write(tmp_path/"link.json",link)
        return call(*opts,**kw)
    def lookup(*flags,**kw):
        return call("--lookup",*flags,"--",title,**kw)
    def record():
        return lookup()["retained_stops"]["records"][0]

    assert "retained_stops" not in lookup()
    link["decision"] = "0"*64
    assert "digest" in retain(fail=True)
    link["decision"] = digest(note)
    assert "reviewed" in call(*opts,"--lookup",fail=True)
    assert "reviewed" in call(*opts,"--keep","mine","--yes",fail=True)
    assert "reviewed preview" in invoke("bench article",doc,"--review-file",str(tmp_path/"judgments.json"),
        "--bank",str(tmp_path/"bank.json"),"--decision",str(tmp_path/"note.json"),"--save",fail=True)
    extra.write_bytes(b"wrong")
    assert "versions" in retain(fail=True)
    extra.write_bytes(b"PRIVATE_input")
    assert not list(home.glob("stop-*"))
    assert call("--list-stops")["titles"] == []
    assert "alone" in call("--list-stops", "--keep", "mine", "--yes", fail=True)
    assert not retain()["approved"] and retain()["model_calls"]==0
    search = call("--lookup", "--", "Double checking a revised order")
    assert "--list-stops" in str(search) and title not in str(search) and "retained_stops" not in search
    choices = call("--list-stops")
    assert choices["titles"] == [title] and not choices["approved"] and choices["model_calls"] == 0
    assert not any(s in str(choices) for s in ("PRIVATE_", str(tmp_path), note["pin"], *link["display"].values()))
    recovered = call("--lookup", "--explain", "--", choices["titles"][0])["retained_stops"]["records"][0]
    assert recovered["decision"] == note and recovered["supporting_files"] == {str(extra): "matched"}
    only, = home.glob("stop-*")
    assert "retained_stops" not in call("--lookup",doc["url"])
    assert "retained_stops" not in call("--lookup","Which checks help other orders?")
    result = record()
    assert result["review"]=="verified" and result["materials"]=={"matched":1}
    assert result["action"]=="stop" and result["recommendation"]=="conditional" and result["display"]==link["display"]
    plain = lookup(text=True)
    assert all(v in plain for v in ("Stopped",*link["display"].values()))
    for output in (plain,str(lookup())):
        assert all(v not in output for v in ("PRIVATE_",str(tmp_path),note["reason"],note["condition"],note["pin"]))
    private = lookup("--explain")["retained_stops"]["records"][0]
    assert private["decision"]==note and private["lock"]==final["lock"]
    assert private["supporting_files"]=={str(extra):"matched"} and str(extra) in lookup("--explain",text=True)
    assert invoke("test --lookup R07")==measured
    assert all(p.read_bytes()==value for p,value in plans.items())
    extra.unlink()
    assert record()["materials"]=={"missing":1}
    extra.write_bytes(b"changed")
    assert record()["materials"]=={"changed":1}
    extra.write_bytes(b"PRIVATE_input")
    original_note = (tmp_path/"note.json").read_bytes()
    (tmp_path/"note.json").unlink()
    assert record()["inputs"]["decision"]=="missing" and record()["review"]!="verified"
    assert lookup("--explain")["retained_stops"]["records"][0]["decision"]==note
    (tmp_path/"note.json").write_bytes(original_note)
    bank = tmp_path/"bank.json"
    original = bank.read_bytes()
    bank.write_bytes(b"{}")
    assert record()["inputs"]["bank"]=="changed" and record()["review"]!="verified"
    bank.write_bytes(original)
    plan = home/("evaluation-"+final["lock"]+".json")
    plan.write_bytes(plans[home/("evaluation-"+first["lock"]+".json")])
    assert record()["review"]!="verified"
    plan.write_bytes(plans[plan])
    note.update(recommendation="skip")
    del note["condition"]
    write(tmp_path/"other.json",{"1":note})
    opts[opts.index("--decision")+1] = tmp_path/"other.json"
    link["decision"] = digest(note)
    retain()
    history = lookup()["retained_stops"]
    assert history["conflict"] and {r["recommendation"] for r in history["records"]}=={"conditional","skip"}
    assert call("--list-stops")["titles"] == [title]
    only.write_bytes(b"{}")
    assert lookup()["retained_stops"]["unavailable"]==1
    assert call("--list-stops")["unavailable"] == 1


def test_same_source_two_questions_and_no_inferred_stop(invoke,tmp_path):
    from briefbench.paired_session import digest

    doc,run,_,final = held_question(invoke,tmp_path,mixed=True)
    titles = {"1":"When should we inspect obligations?", "2":"When should we inspect cancellations?"}
    notes = {k:advice(final["local_history"]["questions"][k]["pin"],goal="PRIVATE_"+title) for k,title in titles.items()}
    choice = write(tmp_path/"notes.json",notes)
    options = ("--review-file",str(tmp_path/"judgments.json"),"--bank",str(tmp_path/"bank.json"),"--decision",choice)
    assert invoke("test --evaluation",doc,*options)["practice"]["1"]["action"]=="stop"
    assert "retained_stops" not in invoke("test --lookup",None,titles["1"])
    for k,title in titles.items():
        link = dict(pick=k,title=title,decision=digest(notes[k]),materials={},
                    display=dict(scope="Forms",why="Sufficient coverage",reopen="New items"))
        invoke("test --evaluation",doc,*options,"--remember-stop",write(tmp_path/"link.json",link))
    choices = invoke("test --list-stops")
    assert choices["titles"] == sorted(titles.values()) and "PRIVATE_" not in str(choices)
    for k,title in titles.items():
        listed = invoke("test --lookup",None,title,"--explain")["retained_stops"]
        row, = listed["records"]
        assert not listed["conflict"] and row["pick"]==k and row["decision"]==notes[k]
        assert row["review"]=="verified" and not row["materials"]
    assert "retained_stops" not in invoke("test --lookup",None,doc["url"])
