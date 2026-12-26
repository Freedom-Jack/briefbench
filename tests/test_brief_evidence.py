"""Offline fixtures for the two different questions: technique effect and incremental Brief value."""
import io
import json
import os

import pytest

from briefbench import cli, experiment, log, outcome_panel, research, score, treatments
from briefbench.errors import BriefbenchError
from test_article_exchange import ALLOW, panel
from test_outcome_panel import design, write
from test_research import review_fixture
from test_score import linked_example


SIGNAL = "The request counts active items after a change such as cancelled items or excluding tax"
PROPOSAL = dict(cues={"orders":"cancelled","tally":"excluding tax"},
                unchanged="Count the active obligations without adding a report.",
                behavior="PRIVATE_OBSERVER Look for an instruction to check each obligation.")


def prospective(call, tmp_path, *, proposal=PROPOSAL):
    doc,item,bank = design()
    item["evaluation"]["signal"] = SIGNAL
    source = write(tmp_path/"original.json",doc)
    pin = call("article",source)["source_review"]["source"]
    reading = write(tmp_path/"reading.json",dict(source=pin,candidates=[item],skipped={"1":"task context"}))
    base = ("article",source,"--review-file",reading,"--bank",tmp_path/"bank.json")
    def send(*flags):
        write(base[-1],bank)
        return call(*base,*flags)
    initial = review_fixture(send,bank,item)
    bank["decisions"]["1"]["brief"] = proposal
    ready = send("--save")
    assert ready["lock"]!=initial["lock"] and "PRIVATE_" not in str(ready)
    return (*base,"--pick","1"), ready


def run_study(call, selected, tmp_path):
    for side in (("--controls",), ()):
        plan = call(*selected,*side,"--account")
        result = call(*selected,*side,"--approve",plan["approval"],"--reviewed",*ALLOW)
        assert result["state"]=="complete"
    assert result["comparisons"]["advice vs A1"]["signal"] is None
    claim = result["study_report"]["claims"]["1"]
    assert claim["threshold_met"] and result["brief"]["action"]=="defer"
    note = dict(pin=claim["conclusion"]["review"]["pin"],recommendation="recommend",reason="PRIVATE_REVIEW")
    data = dict(batch=result["batch"],judgments={"1":note})
    def report(*flags, fail=False):
        return call(*selected,"--report","--observations",write(tmp_path/"judged.json",data),*flags,fail=fail)
    return report,note


def task_list(tmp_path, repo, *, missing=False, repeat=False, instructed=False):
    paths = []
    requests = ("Drop the cancelled fee", "Account for the waived levy", "Skip cancelled renewals",
                "Omit the withdrawn claim", "Leave out the suspended order", "Count all except handling",
                "Count everything but service", "Describe the queue", "Translate the heading",
                "The order may be waived. How many?", "An exemption is pending. Count the total.")
    for i,prompt in enumerate(requests):
        group = "match" if i<7 else "unrelated" if i<9 or missing and i==9 else "ambiguous"
        if repeat and i==0:
            prompt = design()[2]["panels"]["amendments"]["cases"][0]["prompt"]
            if isinstance(repeat, str):
                prompt = prompt.rstrip(".?!") + repeat
        if instructed and i==0:
            prompt += ". Check each obligation."
        task = dict(format=1,id=f"case-{i}",set="groups",repo=str(repo),type="analysis",prompt=prompt,
                    check="grep -qx brief result.txt",goal="PRIVATE_GOAL",generator_sha256="1"*64,checker_sha256="2"*64,
                    brief_case=group,stratum="inside" if group=="match" else "outside")
        paths.append(write(tmp_path/f"case-{i}.json",task))
    path = tmp_path/"tasks.txt"
    path.write_text("\n".join(paths),encoding="utf8")
    return path


def command(*argv, fail=False, answers=""):
    out,err = io.StringIO(),io.StringIO()
    code = cli.run(list(map(str,argv)),stdout=out,stderr=err,stdin=io.StringIO(answers))
    assert bool(code)==fail, (code,out.getvalue(),err.getvalue())
    return err.getvalue() if fail else out.getvalue()


def test_native_evidence_to_daily_preview_and_freeze(panel,tmp_path,monkeypatch,repo):
    call,agents = panel
    monkeypatch.setenv("FAKE_INTERACTIVE","work")
    # Exercise the non-simulation decision branch with an isolated fixture identity.
    # The panel fixture still asserts every executable is a stand-in under tmp_path.
    monkeypatch.setattr(cli,"_version",lambda *_:"fixture 2.1.332")
    selected,ready = prospective(call,tmp_path)
    fit = ready["evaluation"]["claims"]["1"]["research"]["investment"]["brief"]
    assert fit["eligible"] and fit["targets"]==fit["guards"]==2
    home = log.data_dir(os.environ)
    report,note = run_study(call,selected,tmp_path)
    assert report()["brief"]["action"]=="review fit" and len(agents())==8
    pools = home/"bench/interactive"
    assert not list(pools.glob("brief-*"))
    note.update(recommendation="conditional",condition="only after a failed delivery")
    assert "untested condition" in report("--prepare-brief")["brief"]["reason"]
    note.update(condition=SIGNAL)
    pin,note["pin"] = note["pin"],"f"*64
    assert "review pin" in report("--prepare-brief",fail=True) and not list(pools.glob("brief-*"))
    note["pin"] = pin
    output = report("--prepare-brief")
    pair = output["brief"]
    assert pair["action"]=="review private comparison" and pair["increment"]=="unmeasured"
    assert not pair["approved"] and not pair["adopted"] and "approval" not in output
    assert report("--prepare-brief")["brief"]==pair and not (home/"brief").exists()
    assert "PRIVATE_" not in str(output) and SIGNAL not in str(output)
    folder = pools/pair["pool"]
    original = treatments.brief_files(folder/"daily-base")
    proposed = treatments.brief_files(folder/"brief-candidate")
    assert original==treatments.daily_base(cli.entrypoints.ROOT,os.environ)
    assert original.keys()==proposed.keys()
    before,after = (p["SKILL.md"].decode() for p in (original,proposed))
    rule = f"Only when this condition holds ({SIGNAL}), apply this advice. Check each obligation\n\n"
    assert after.count(rule)==1 and "PRIVATE_" not in after
    assert after.replace(rule,"").replace(treatments._VERSION.search(after)[1],treatments._VERSION.search(before)[1],1)==before
    argv = pair["daily"]["preview"].split()[1:]
    plain = json.loads(command(*argv))
    assert plain["baseline"]==pair["daily"]["incumbent"] and plain["candidate"]==pair["daily"]["candidate"]
    assert plain["research"]["lock"]==ready["lock"] and plain["research"]["batch"]==output["batch"]
    assert plain["research"]["review"]==pin and plain["blocked_by"] and not plain["model_calls"]
    assert not plain["approved"] and not plain["frozen"] and "PRIVATE_" not in str(plain)
    assert "--daily" in command(*(a for a in argv if a!="--daily"),fail=True)
    tasks = task_list(tmp_path,repo,missing=True)
    options = ["--tasks",tasks,"--seed-source","separate draw","--scoring","check","--net-min","0",
               "--strata","inside,outside","--rule","fixed:10","--cap","40",
               "--worker","claude-code","--worker-model","fixture","--rewriter","claude-code",
               "--rewriter-model","fixture","--judge","none"]
    def preview():
        return json.loads(command(*argv,*options))
    assert "ambiguous" in str(preview()["blocked_by"])
    task_list(tmp_path,repo,repeat=True)
    assert "unseen" in str(preview()["blocked_by"])
    for ending in ("!", "…"):
        task_list(tmp_path,repo,repeat=ending)
        assert "unseen" in str(preview()["blocked_by"])
    task_list(tmp_path,repo,instructed=True)
    assert "ordinary requests" in str(preview()["blocked_by"])
    task_list(tmp_path,repo)
    plan = preview()
    assert not plan["blocked_by"] and plan["applicability"]==dict(match=7,unrelated=2,ambiguous=1)
    assert plan["reserves"]==1 and plan["usage"]["pairs"]==10 and len(agents())==8
    assert not list((home/"experiments").glob("*.json"))
    command(*argv[:-1],*options,"--yes")
    study = experiment.load(argv[1],os.environ)
    assert study["growth"]["review"]==pin and study["a"]["sha256"]==plan["baseline"]
    assert study["materials"]["tasks_sha256"]==plan["tasks_sha256"]
    assert len(study["materials"]["request_stems"]) == 11
    assert study["b"]["sha256"]==plan["candidate"] and study["pin_versions"]
    assert cli.next_task(study,[])[0]==study["materials"]["tasks"][0]
    assert not (home/"brief").exists() and len(agents())==8
    with monkeypatch.context() as changed:
        other = treatments.manual_files(cli.entrypoints.ROOT/"variants/faithful-daily/brief")
        changed.setattr(treatments,"installations",lambda _: [("other",cli.entrypoints.ROOT/"variants/faithful-daily/brief")])
        assert "daily Brief changed" in command(*argv,fail=True)
        assert cli._check_growth(study,os.environ,saved=True)==study["growth"]
        replacement = report("--prepare-brief")["brief"]
        assert replacement["pool"]!=pair["pool"]
        assert replacement["daily"]["incumbent"]==treatments.files_sha256(other)
        assert treatments.brief_files(folder/"daily-base")==original
    research_pool = pools/study["growth"]["research_pool"]
    for path in (folder/"readings.json",folder/"growth.json",folder/pair["private_draft"],
                 folder/"daily-base/SKILL.md",home/f"evaluation-{ready['lock']}.json",
                 home/"maintenance"/f"source-{ready['revision']}.json",next(home.glob("work-panel-*.json")),
                 research_pool/"experiment.json",research_pool/"log.jsonl",research_pool/"work-receipt-1.json",
                 next(research_pool.rglob("work.json")),next(pools.glob("*.work-*/experiment.json")),
                 next(pools.glob("*.work-*/log.jsonl"))):
        raw = path.read_bytes()
        try:
            path.write_bytes(raw+b"broken")
            command(*argv,fail=True)
            assert path.read_bytes()==raw+b"broken"
        finally:
            path.write_bytes(raw)
    assert preview()==plan and len(agents())==8
    # Run one real scheduled pair through the fake adapters. Neither has the observed behavior.
    run = ("ab","--experiment",study["name"],"--task")
    assert "next frozen task" in command(*run,tmp_path/"case-1.json",fail=True)
    command(*run,tmp_path/"case-0.json")
    calls = agents()[8:]
    assert len(calls)==6 and all("PRIVATE_" not in str(c["argv"]) for c in calls)
    assert sum(rule.strip() in " ".join(c["argv"]) for c in calls if c["role"]=="rewriter")==1
    for entry in (("score",study["name"]), ("test",study["name"])):
        assert "review --experiment" in command(*entry,"--json",fail=True)
    seen = command("review","--experiment",study["name"],answers="skipped\nskipped\nn\nn\nn\n")
    assert seen.count("PRIVATE_OBSERVER")==2 and "PRIVATE_GOAL" not in seen and "both_passed" not in seen
    assert not score.review_queue(study,log.read_entries(home/"log.jsonl"))[0]
    readout = json.loads(command("score",study["name"],"--json"))
    assert readout["trials"]==1 and readout["routing"]["match"]["b"]["routing"]=={"miss":1}
    assert readout["comparison_usage"]["recorded_calls"]==6
    assert not readout["comparison_usage"]["incomplete"]
    assert readout["brief"]["action"]=="hold" and not (home/"brief").exists()
    assert "Counts" in dict(json.loads(command("test",study["name"],"--json"))["lines"])
    path = research_pool/"log.jsonl"
    saved = path.read_bytes()
    try:
        path.write_bytes(saved+b"broken")
        command("test",study["name"],"--json",fail=True)
    finally:
        path.write_bytes(saved)
    path = home/"log.jsonl"
    saved = path.read_bytes()
    try:
        entries = log.read_entries(path)
        trial = next(e for e in entries if e["kind"]=="trial" and e["experiment"]==study["name"])
        trial["arms"]["b"].pop("brief")
        path.write_text("".join(json.dumps(e)+"\n" for e in entries),encoding="utf8")
        assert "Missing usage" in command("score",study["name"],"--brief-report",fail=True)
        assert "Missing usage" in command(*run,tmp_path/"case-1.json",fail=True)
        assert json.loads(command("score",study["name"],"--json"))["comparison_usage"]["incomplete"]
        assert len(agents())==14
    finally:
        path.write_bytes(saved)


def test_simulated_win_cannot_prepare_a_daily_pair(panel,tmp_path,monkeypatch):
    call,agents = panel
    monkeypatch.setenv("FAKE_INTERACTIVE","work")
    selected,_ = prospective(call,tmp_path)
    report,note = run_study(call,selected,tmp_path)
    assert "positive recommendation" in report("--prepare-brief",fail=True)
    note.update(recommendation="skip")
    held = report("--prepare-brief")["brief"]
    assert held["action"]=="defer" and "Simulation" in held["reason"]
    assert len(agents())==8 and not list(log.data_dir(os.environ).rglob("growth.json"))


def test_eligibility_excludes_delivery_only_and_hidden_or_circular_conditions():
    _,item,bank = design()
    prompts = {c["id"]:c["prompt"] for c in bank["panels"]["amendments"]["cases"]}
    item.update(instruction=item["quote"],condition="unspecified")
    item["evaluation"]["signal"] = SIGNAL
    row = dict(role="effect",admission=dict(activation_required=False),
               research=dict(targets=["orders","tally"],guards=["closed","intact"]))
    def assess(c=item, proposal=PROPOSAL):
        return research.brief_fit(c,row,prompts,proposal)
    assert assess()["eligible"]
    assert not assess(proposal=None)["eligible"]
    assert not assess(item | dict(instruction="Add a summary."))["eligible"]
    assert not assess(item | dict(kind="workflow"))["eligible"]
    assert not assess(item | dict(evaluation=dict(signal="unknown")))["eligible"]
    assert not assess(item | dict(evaluation=dict(signal="Only if the completed answer fails")))["eligible"]
    for cue in ("the result was wrong","Count","Required fields","Check each obligation"):
        assert not assess(proposal=PROPOSAL | dict(cues=PROPOSAL["cues"] | dict(orders=cue)))["eligible"]
    prompts["closed"] += " One item was cancelled."
    assert not assess()["eligible"]


def reviewed_rows(name="fx", *, repeat=None):
    study,rows = linked_example()
    study.update(name=name, format=experiment.FORMAT, render=experiment.RENDER_STAND_IN,
                 fidelity_policy=dict(sample=None, max_unfaithful=0), replicates=None)
    study["a"]=dict(kind="skill",spec="skill:base",sha256="a"*64)
    study["growth"].update(format="reviewed-brief/1",incumbent="a"*64,prior_requests=[])
    kinds = ["match" if g==study["strata"]["help"] else "ambiguous" if i==1 else "unrelated"
             for i,g in enumerate(study["materials"]["case_strata"])]
    m = study["materials"]
    m.update(brief_cases=kinds, seed_source=name, set="fixture", generator_sha256="1"*64, checker_sha256="2"*64)
    for i,(row,group) in enumerate(zip(rows,kinds,strict=True)):
        row.update(experiment=name, id=f"{name}-{i}")
        m["tasks"][i], m["cases"][i] = score.digest([name,"task",i]), score.digest([name,"case",i])
        row["task"]["source"].update(brief_case=group,sha256=m["tasks"][i],case_sha256=m["cases"][i])
        row.pop("fidelity")
        section = chr(65 + i//26) + chr(65 + i%26)
        prompt = repeat if i == 0 and repeat else f"Keep {i} from {name} section {section}."
        row["prompts"] = dict(a=prompt,b=prompt)
        row["treatments"] = {s:study[s]["spec"] for s in "ab"}
        row["task"].update(prompt=prompt,questions=[],has_facts=False,headless=[],interview={})
        for index,side in enumerate("ab",1):
            spec = row["treatments"][side]
            row["task"]["interview"][spec] = dict(turns=0,capped=False)
            for step in (f"questions-{index}",f"rewrite-{side}"):
                row["task"]["headless"].append(dict(step=step,skill=spec,seconds=1,tokens=10))
            row["arms"][side]["brief"] = dict(tokens=20,seconds=2)
        row["usage_pin"] = score.usage_pin(row)
    prompts = [r["task"]["prompt"] for r in rows]
    m.update(request_hashes=list(map(score.digest, prompts)), request_stems=list(map(score.brief_family, prompts)),
             request_families=list(map(outcome_panel.family, prompts)))
    reviews = [dict(kind="fidelity",experiment=name,trial=r["id"],side="b",added=False,dropped=False,changed=False,
                    review_input=score.review_input(study,r),
                    routing=dict(a="skipped",b="used" if group=="match" else "skipped"))
               for group,r in zip(kinds,rows)]
    return study,rows,reviews


def test_old_review_method_has_a_reason_not_a_clean_review():
    study, rows, reviews = reviewed_rows()
    assert score.review_queue(study, rows+reviews) == ([], None)
    study.pop("render")
    queue, reason = score.review_queue(study, rows+reviews)
    assert queue == [] and "no briefs" in reason


def test_replication_requires_fresh_requests_even_in_the_reserves():
    first, rows, reviews = reviewed_rows()
    previous = rows + reviews
    text = rows[0]["task"]["prompt"]
    for ending in ("", "!", "。", "…", " ？ … "):
        assert score.brief_family(text[:-1]+ending) == score.brief_family(text)
    assert score.brief_family(text+" Later.") != score.brief_family(text)

    def check(repeat=None, reserve=None):
        study, trials, votes = reviewed_rows("second", repeat=repeat)
        study.update(stage="replication", replicates=first["name"])
        m = study["materials"]
        if reserve:
            for key, value in dict(tasks=score.digest("reserve"), cases=score.digest("extra"),
                                   brief_cases="match", case_strata=study["strata"]["help"],
                                   request_hashes=score.digest(reserve), request_stems=score.brief_family(reserve),
                                   request_families=outcome_panel.family(reserve)).items():
                m[key].append(value)
        prompts = [r["task"]["prompt"] for r in trials] + ([reserve] if reserve else [])
        inventory = [dict(stratum=g, prompt=p) for g,p in zip(m["case_strata"], prompts, strict=True)]
        plan = score.brief_plan(study, inventory, first, previous)
        result = score.summary(study, previous+trials+votes, first=first)
        assert "request_stems" not in result["scope"]["materials_frozen"]
        if repeat or reserve:
            assert result["brief"]["action"] == "hold"
            for issues in (plan["blocked_by"], result["brief"]["blocked_by"]):
                assert any("repeated requests" in issue for issue in issues)
        else:
            assert not plan["blocked_by"] and result["brief"]["action"] == "review"
    check()
    check(repeat=text[:-1]+"!")
    check(reserve=text[:-1]+"…")
    first["materials"].pop("request_stems")
    assert score.summary(first, previous)["brief"]["action"] == "hold"


def test_replication_card_and_score_wait_for_the_first_review(monkeypatch):
    first, rows, reviews = reviewed_rows()
    second, trials, votes = reviewed_rows("second")
    second.update(stage="replication", replicates=first["name"])
    # Synthetic upstream records. Here we exercise the actual two-round log and result entry points.
    monkeypatch.setattr(cli, "_check_growth", lambda study, *a, **kw: study["growth"])
    for study in (first, second):
        experiment.save(study, os.environ)
    path = log.data_dir(os.environ)/"log.jsonl"
    def save(observations):
        path.write_text("".join(json.dumps(e)+"\n" for e in rows+observations+trials+votes), encoding="utf8")
    save(reviews[:-1])
    for entry in ("test", "score"):
        assert "review --experiment fx" in command(entry, "second", "--json", fail=True)
    save(reviews)
    assert json.loads(command("score", "second", "--json"))["brief"]["action"] == "review"
    assert json.loads(command("test", "second", "--json"))["verdict"] == "helped"
    votes[0]["added"] = True
    save(reviews)
    card = json.loads(command("test", "second", "--json"))
    assert card["verdict"] == "open" and "fidelity" in dict(card["lines"])["Limits"]


def test_routing_is_independent_of_delivery_and_cost():
    study,rows,reviews = reviewed_rows()
    clean = score.summary(study,rows+reviews)
    assert clean["routing"]["match"]["a"]["routing"]=={"miss":6}
    assert clean["routing"]["match"]["b"]["routing"]=={"hit":6}
    assert clean["routing"]["ambiguous"]["b"]["routing"]=={"correct skip":1}
    assert clean["brief"]["action"]=="review" and not clean["brief"]["adopted"]
    reviews[0]["routing"]["b"]="skipped"
    reviews[1]["routing"]["b"]="used"
    rows[1]["task"]["questions"]=[dict(skill=study["b"]["spec"],turn=1)]
    rows[1]["prompts"]["b"]="A different request."
    reviews[1]["review_input"]=score.review_input(study,rows[1])
    bad = score.summary(study,rows+reviews[:-1])
    assert bad["routing"]["match"]["b"]["routing"]==dict(hit=5,miss=1)
    assert bad["routing"]["ambiguous"]["b"]==dict(routing={"misfire":1},questions=1,
                                                     edits=dict(unchanged=0,changed=1,unknown=0))
    assert bad["routing"]["unrelated"]["b"]["routing"]["unknown"]==1
    assert bad["wins_b"]==clean["wins_b"] and bad["brief"]["action"]=="hold"
    assert score.brief_report(bad,None,[])["rounds"][0]["routing"]==bad["routing"]
    with pytest.raises(BriefbenchError,match="paired observation"):
        score.summary(study,rows+reviews+reviews[:1])
    expensive = score.summary(study | dict(cap_percent=1),rows+reviews)
    assert any("median" in reason for reason in expensive["brief"]["blocked_by"])
    rows[0]["task"]["headless"]=[dict(tokens=None,step="answers")]
    with pytest.raises(BriefbenchError,match="Missing usage"):
        cli.next_task(study,rows[:1])
    assert any("missing usage" in reason for reason in score.summary(study,rows+reviews)["brief"]["blocked_by"])


def test_missing_or_changed_charges_never_clear_the_cost_gate():
    study, rows, reviews = reviewed_rows()
    for row in rows:
        call = next(c for c in row["task"]["headless"] if c["step"]=="rewrite-b")
        call["tokens"] += 10000
        row["arms"]["b"]["brief"]["tokens"] += 10000
        row["usage_pin"] = score.usage_pin(row)
    expensive = score.summary(study,rows+reviews)
    assert not expensive["comparison_usage"]["incomplete"]
    assert any("median" in s for s in expensive["brief"]["blocked_by"])
    for row in rows:
        row["arms"]["b"].pop("brief")
    missing = score.summary(study,rows+reviews)
    assert missing["brief"]["action"]=="hold" and missing["comparison_usage"]["incomplete"]
    assert missing["comparison_usage"]["known_tokens"]==expensive["comparison_usage"]["known_tokens"]
    with pytest.raises(BriefbenchError,match="Missing usage"):
        cli.next_task(study,rows)


def test_shared_requester_is_charged_once_and_cannot_disappear():
    study, rows, _ = reviewed_rows()
    row = rows[0]
    task = row["task"]
    task["has_facts"] = True
    for index, side in enumerate("ab",1):
        spec = study[side]["spec"]
        task["interview"][spec]["turns"]=1
        task["questions"].append(dict(skill=spec,q="Which one?",a="Initial",turn=1))
        task["headless"].append(dict(step=f"questions-{index}.2",skill=spec,seconds=1,tokens=3))
        row["arms"][side]["brief"].update(tokens=23,seconds=3)
    task["headless"].append(dict(step="answers",skill=None,seconds=1,tokens=5))
    row["usage_pin"] = score.usage_pin(row)
    assert score.comparison_usage([row])==dict(recorded_calls=9,known_tokens=2251,incomplete=False)
    task["headless"].pop()
    assert score.comparison_usage([row])["incomplete"]
    # Even a newly written digest cannot replace the missing turn.
    row["usage_pin"] = score.usage_pin(row)
    assert score.comparison_usage([row])["incomplete"]
    with pytest.raises(BriefbenchError,match="Missing usage"):
        cli.next_task(study,[row])


def test_failed_attempt_may_stop_mid_turn_but_must_keep_completed_calls():
    study, rows, _ = reviewed_rows()
    row = rows[0]
    task, specs = row["task"], row["treatments"]
    task["has_facts"] = True
    for spec in specs.values():
        task["interview"][spec]["turns"] = 1
        task["questions"].append(dict(skill=spec, turn=1, q="Which?", a="First"))
    steps = [("questions-1","a"), ("questions-2","b"), ("answers",None),
             ("questions-1.2","a"), ("questions-2.2","b"), ("rewrite-a","a"), ("rewrite-b","b")]
    def attempt(stage, calls):
        task["headless"] = [dict(step=k, skill=specs.get(s), seconds=1, tokens=10) for k,s in calls]
        failed = dict(row, kind="failed", stage=stage, arms=row["arms"] if stage=="run" else {})
        failed["usage_pin"] = score.usage_pin(failed)
        return failed
    for stage,n in (("questions",4), ("questions",5), ("rewrite",6), ("rewrite",7), ("run",7)):
        good = attempt(stage, steps[:n])
        assert not score.comparison_usage([good])["incomplete"]
        assert cli.next_task(study, [good])[0] == task["source"]["sha256"]
        bad = attempt(stage, steps[:2]+steps[3:n])
        assert score.comparison_usage([bad])["incomplete"]
        with pytest.raises(BriefbenchError, match="Missing usage"):
            cli.next_task(study, [bad])
    # A requester can itself fail before an answer is written into the task.
    assert not score.comparison_usage([attempt("questions", steps[:5]+[("answers.2",None)])])["incomplete"]
    task["has_facts"] = False
    assert not score.comparison_usage([attempt("rewrite", steps[:2]+steps[3:6])])["incomplete"]


def test_only_one_fidelity_record_can_supply_the_observations():
    study, rows, reviews = reviewed_rows()
    reviews[0]["added"]=True
    assert score.summary(study,rows+reviews)["brief"]["action"]=="hold"
    duplicate = dict(reviews[0],added=False)
    duplicate.pop("routing")
    for records in (rows+reviews+[duplicate],rows+[duplicate]+reviews):
        with pytest.raises(BriefbenchError,match="paired observation"):
            score.summary(study,records)
        with pytest.raises(BriefbenchError,match="paired observation"):
            score.review_queue(study,records)


@pytest.mark.parametrize("field",["prompt","questions","a","b"])
def test_prior_review_never_moves_to_other_content(field):
    study, rows, reviews = reviewed_rows()
    if field=="prompt":
        rows[0]["task"]["prompt"]=rows[0]["task"]["prompt"].replace("0","77")  # same family
    elif field=="questions":
        rows[0]["task"]["questions"].append(dict(skill=study["a"]["spec"],turn=1,q="Why?",a="Scope"))
    else:
        rows[0]["prompts"][field]="Revised."
    for read in (score.summary,score.review_queue,cli.next_task):
        with pytest.raises(BriefbenchError,match="request"):
            read(study,rows+reviews)


def test_unrelated_interviews_cannot_cancel_each_other():
    study, rows, reviews = reviewed_rows()
    unrelated=[i for i,k in enumerate(study["materials"]["brief_cases"]) if k=="unrelated"]
    for i,side in zip(unrelated,"ab"):
        row=rows[i]
        spec=study[side]["spec"]
        row["task"]["questions"]=[dict(skill=spec,turn=1,q="Which?",a="")]
        row["task"]["interview"][spec]["turns"]=1
        step="questions-1.2" if side=="a" else "questions-2.2"
        row["task"]["headless"].append(dict(step=step,skill=spec,seconds=1,tokens=3))
        row["arms"][side]["brief"].update(tokens=23,seconds=3)
        row["usage_pin"]=score.usage_pin(row)
        row["prompts"][side]="Changed."
        reviews[i]["review_input"]=score.review_input(study,row)
    result=score.summary(study,rows+reviews)
    group=result["routing"]["unrelated"]
    assert not result["comparison_usage"]["incomplete"]
    assert group["a"]["questions"]==group["b"]["questions"]==1
    assert group["extra_questions"]==group["extra_edits"]==1
    assert any("additional changes or questions" in s for s in result["brief"]["blocked_by"])


def test_session_briefs_and_failed_attempts_keep_their_own_costs():
    study, rows, _ = reviewed_rows()
    row = rows[0]
    calls = row["task"]["headless"]
    calls[:] = [c for c in calls if c["step"].startswith("questions-")]
    row["task"]["prepared"] = {c["skill"]:row["task"]["prompt"] for c in calls}
    for c in calls:
        c["phase"] = "brief"
    for arm in row["arms"].values():
        arm["brief"] = dict(tokens=10,seconds=1)
    row["usage_pin"] = score.usage_pin(row)
    failed = dict(row,kind="failed",stage="run",id="earlier")
    failed["usage_pin"] = score.usage_pin(failed)
    assert score.comparison_usage([failed,row])==dict(recorded_calls=8,known_tokens=4440,incomplete=False)
    failed["arms"] = {}
    assert score.comparison_usage([failed,row])["incomplete"]
    with pytest.raises(BriefbenchError,match="Missing usage"):
        cli.next_task(study, [failed,row])
