"""Offline only. The checkout CLI, two private homes and synthetic subscription processes."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from briefbench import cli, log, maintenance, presets

HOST = ("--worker", "claude-code")
BASE = ("screen", "ordinary", *HOST)
ALLOW = ("--subscription-only","--first-measurement")


@pytest.fixture
def panel(monkeypatch, agents, tmp_path):
    for k in ("CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CONFIG_DIR"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("FAKE_PANEL", "1")
    monkeypatch.setenv("FAKE_VERSION", "2.1.332")
    monkeypatch.setenv("FAKE_ASKER", "none")
    find = presets.Agent.find
    def only_stub(agent):
        assert agent.name == "claude-code"
        path = find(agent)
        assert path and Path(path).parent == tmp_path/"bin"
        return path
    monkeypatch.setattr(presets.Agent,"find",only_stub)

    def call(*args, fail=False):
        out, err = io.StringIO(), io.StringIO()
        code = cli.run(["bench",*map(str,args),"--json"],stdout=out,stderr=err)
        if fail:
            assert code, out.getvalue()
            return err.getvalue()
        assert not code, err.getvalue()
        return json.loads(out.getvalue())
    return call, agents


def test_one_host_bound_pause_and_requester(panel,monkeypatch):
    call, agents = panel
    monkeypatch.setenv("FAKE_INTERACTIVE","ask")
    monkeypatch.setenv("ANTHROPIC_API_KEY","test-api-key-must-never-leave")
    monkeypatch.setenv("ANTHROPIC_BASE_URL","https://example.invalid")
    assert not call(*BASE,"--plan").get("approval")
    first = call(*BASE,"--account","--limit",1)
    assert first["simulated"] and first["allowance"]["weekly"]=="unknown"
    assert first["approval_scope"]=={"assignments":[["clear","A1"]],"max_new_calls":4,"new_tokens":180000}
    assert "approval" not in call(*BASE,"--account","--week-cap",2)
    assert "Approval" in call(*BASE,"--approve",first["approval"],*ALLOW,fail=True)
    assert "unknown" in call(*BASE,"--approve",first["approval"],"--limit",1,"--subscription-only",fail=True)
    assert not agents()
    row = call(*BASE,"--approve",first["approval"],"--limit",1,*ALLOW)
    assert row["model_calls"]==1 and len(row["pending"])==7 and row["state"]=="pending"
    assert "Approval" in call(*BASE,"--approve",first["approval"],"--limit",1,*ALLOW,fail=True)
    second = call(*BASE,"--account","--limit",1)
    row = call(*BASE,"--approve",second["approval"],"--limit",1,*ALLOW)
    assert row["roles"]["requester"]["calls"]==1 and row["roles"]["worker"]["calls"]==3
    assert row["pool"]["known_tokens"]==4*41 and row["pool"]["unknown"]==0
    assert [c["role"] for c in agents()]==["worker","worker","answerer","worker"]
    for c in agents():
        assert c["name"]=="claude" and not c["keys"]
        args = c["argv"]
        assert set(("--restricted","--no-session-persistence","--strict-mcp-config")) <= set(args)
        assert args[args.index("--tools")+1] == ("" if c["role"]=="answerer" else "Read,Edit,Write")
        assert "Bash" not in args and "claude-opus-5-5" in args and "--bare" not in args
    assert agents()[1]["pid"]==agents()[3]["pid"]!=agents()[2]["pid"]


def test_preflight_refuses_fallback_or_unsupported_version(panel,monkeypatch):
    call, agents = panel
    for k,v,expected in (("FAKE_LOGIN","api","subscription"), ("FAKE_PLAN","free","payment"),
                         ("FAKE_VERSION","2.1.200","restricted"),("CLAUDE_CODE_OAUTH_TOKEN","fake","payment")):
        with monkeypatch.context() as m:
            m.setenv(k,v)
            assert expected in call(*BASE,"--account",fail=True)
    assert "discovery" in call("screen","routes",*HOST,"--account",fail=True)
    assert not agents()
    monkeypatch.setattr(sys,"platform","win32")
    assert "Linux" in call("screen","R07",*HOST,"--account",fail=True)
    assert not agents()


ADVICE = "Ask about the eligibility rule before changing anything."
SECRET = "UNTRUSTED-DRAFT-SHOULD-NEVER-LEAVE"
ROOT = Path(__file__).resolve().parents[1]


def original(tmp_path):
    c = dict(quote="ask for a rule", kind="clarification", condition="ambiguous request", instruction=ADVICE, effect="missing-decisions")
    data = dict(url="https://example.invalid/test", text=SECRET+" ask for a rule", candidates=[
        c, c | {"instruction":ADVICE.lower()+"   "}, c | {"kind":"command","instruction":"use a native feature"},
        c | {"match":"F19","instruction":"prepare a separate spec"}])
    path = tmp_path/"draft.json"
    path.write_text(json.dumps(data))
    return path


def test_private_brief_followup(tmp_path):
    import hashlib
    import runpy
    from types import SimpleNamespace
    from briefbench.treatments import files_sha256, folder_sha256

    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    follow = screen["brief_followup"]
    skill = ROOT/"skills/brief"
    original_hash = folder_sha256(skill)
    source = {"kind":"wording", "candidate":"a"*64, "source":"b"*64, "evidence":"c"*64}
    tmp_path = tmp_path / ("paired-1.article-" + source["candidate"][:32])
    manifest, control = _growth_fixture(screen, tmp_path, source, original_hash, [])
    args = SimpleNamespace(condition="the user has omitted the rule", instruction=ADVICE, approve="approved")
    manifest["growth_sha256"] = files_sha256(screen["brief_drafts"](ROOT,args,manifest)["growth"])
    frozen = tmp_path/"experiment.json"
    frozen.write_bytes(json.dumps(manifest).encode())
    local = (ROOT,tmp_path,args,manifest)
    clean = dict(study="article",simulated=False,state="complete",adopted=False,article=source,
                 comparisons={"advice vs A1":{"signal":True}})
    for changes, action in [({"simulated":True},"simulation"), ({"state":"pending"},"defer"),
                            ({"state":"locked"},"defer"), ({"state":"control ceiling"},"defer"),
                            ({"comparisons":{"advice vs A1":{"signal":False}}},"keep")]:
        result = clean | changes
        follow(result,local)
        assert result["brief"] == dict(action=action,adopted=False)
    imported = clean.copy()
    follow(imported)
    assert imported["brief"] == dict(action="confirm",adopted=False)
    stale = clean.copy()
    follow(stale,(ROOT,tmp_path,args,{"skills":{"B1-copy":"changed"}}))
    assert stale["brief"]["action"] != "confirm"
    changed = SimpleNamespace(**vars(args) | {"condition":"new after screening"})
    follow(stale,(ROOT,tmp_path,changed,manifest))
    assert stale["brief"]["action"] != "confirm" and not (tmp_path/"growth").exists()
    draft = tmp_path/"brief-candidate"/"SKILL.md"
    assert not draft.exists()
    for path, change in [(control/"log.jsonl", lambda raw: raw+b"{}\n"),
                         (frozen, lambda _: json.dumps(manifest | {"limit":12345}).encode())]:
        saved = path.read_bytes()
        path.write_bytes(change(saved))
        follow(stale, local)
        assert stale["brief"] == dict(action="check original article and control records", adopted=False)
        assert not any((tmp_path/p).exists() for p in ("growth","brief-candidate","growth.json"))
        path.write_bytes(saved)
    follow(clean,local)
    assert draft.is_file() and (tmp_path/clean["brief"]["private_draft"]) == draft
    assert clean["brief"]["sha256"] == hashlib.sha256(draft.read_bytes()).hexdigest()
    assert ADVICE in draft.read_text(encoding="utf-8") and args.condition in draft.read_text(encoding="utf-8")
    assert ADVICE not in json.dumps(clean) and not clean["adopted"]
    growth = tmp_path/"growth"
    for package in (growth, draft.parent):
        assert (package/presets.BRIEF_INTERFACE).read_bytes() == (skill/presets.BRIEF_INTERFACE).read_bytes()
    assert folder_sha256(growth) == manifest["growth_sha256"]
    text = (growth/"SKILL.md").read_text(encoding="utf-8")
    assert ADVICE in text and args.condition in text and "## Improve the instructions" not in text
    assert clean["brief"]["growth"] == {"a":"original", "b":"skill:growth", "sha256":folder_sha256(growth)}
    assert clean["brief"]["folder_sha256"] == folder_sha256(draft.parent)
    assert "-study." in draft.read_text(encoding="utf-8")
    follow(clean, local)
    assert clean["brief"]["growth"]["sha256"] == folder_sha256(growth)
    args.approve = None
    report = clean.copy()
    follow(report,local)
    assert clean["brief"] == report["brief"]
    # An older approval on the packaged checkout froze only the two standalone drafts.
    legacy = tmp_path.parent/"historical"
    legacy.mkdir()
    for kind in ("brief-candidate","growth"):
        (legacy/kind).mkdir()
        (legacy/kind/"SKILL.md").write_bytes((tmp_path/kind/"SKILL.md").read_bytes())
    old_hash = folder_sha256(legacy/"growth")
    old_manifest = manifest | {"name":legacy.name,"growth_sha256":old_hash}
    (legacy/"experiment.json").write_bytes(json.dumps(old_manifest).encode())
    (legacy/"started").touch()
    (legacy/"log.jsonl").write_bytes((tmp_path/"log.jsonl").read_bytes())
    old_record = dict(pool=legacy.name,article=source,incumbent="original",candidate=old_hash,
                      manifest=maintenance.digest(old_manifest),ledger=maintenance.digest(screen["records"](legacy/"log.jsonl")))
    (legacy/"growth.json").write_bytes(json.dumps(old_record,sort_keys=True).encode())
    follow(report,(ROOT,legacy,args,old_manifest))
    assert report["brief"]["growth"]["sha256"] == old_hash
    assert not (legacy/"growth/agents").exists()
    follow(report,(ROOT,legacy,args,manifest))
    assert "growth" not in report["brief"] and not (legacy/"growth/agents").exists()
    interface = growth/presets.BRIEF_INTERFACE
    interface.unlink()
    follow(report, local)
    assert "growth" not in report["brief"] and not interface.exists()
    args.approve = "approved"
    follow(report, local)
    assert "growth" not in report["brief"] and not interface.exists()
    draft.write_bytes(b"edited")
    follow(report,local)
    assert "private_draft" not in report["brief"] and draft.read_bytes()==b"edited"
    assert folder_sha256(skill)==original_hash


def _growth_fixture(screen, home, source, sha, registry):
    """Synthetic control and candidate receipts. No process, account or real prompt."""
    from briefbench import paired_session

    worker = presets.ARTICLE_WORKER
    base = screen["read"](ROOT/"bench/paired-1.json")
    base["worker"].update(agent=worker, model=presets.AGENTS[worker].default_model)
    recipe = screen["article_recipe"](base, source)
    common = dict(host={"source":"fixture"},worker=base["worker"] | {"version":"fixture-1.0"},
                  control_identity="control",answerer={},code=["fixture"],protocol_sha256="0"*64,
                  skills={key:sha for key in base["skills"]}, limit=10000,weekly_cap=None)
    base = screen["article_recipe"](base, source, True)
    if "panel" in base:
        common["panel"] = base["panel"]
    control = home.parent/(base["name"]+"."+base["studies"]["ordinary"]["pool"])
    def save(group, path, active, **extra):
        path.mkdir(exist_ok=True)
        rows = [dict(kind="screen-approved", id=group, study=group, reviewed=True, first_measurement=False,
                     subscription_only=True, briefbench_version="0.1.0")]
        for (case,side), case_spec,_ in screen["jobs"](active,group):
            key = group+case
            identity = dict(id=case, stratum=case_spec["stratum"], commit="f"*40, checker_sha256="d"*64,
                            sha256=paired_session.digest([case_spec, case_spec.get("files",{}), active["seed"]]))
            matched = dict(side=side,pair=screen["interactive"].task_key(identity),attempt=1,task={"source":identity})
            passed = group == "article" or case_spec["stratum"] != "gap"
            result = dict(correct=passed, resolved=passed, unauthorized=False, path="done")
            turns = [("worker", "worker-1")]
            if "requester_check" in case_spec:
                recovered = group == "article" and case_spec["requester_check"] == "recover"
                result.update(correct=True, questions=int(recovered), observed_ask=recovered, retrieved=recovered)
                if recovered:
                    result["fact_ids"] = [[1]]
                    turns.extend([("requester", "answers-1"), ("worker", "worker-2")])
            rows.append(matched | dict(kind="interactive-assigned",id=key+"a"))
            for role, phase in turns:
                start = key+phase
                turn = matched | dict(role=role,phase=phase)
                rows.extend([turn | dict(kind="workflow-turn-start",id=start),
                             turn | dict(kind="workflow-turn-finish",id=start+"f",start=start,seconds=1,tokens=3),
                             matched | dict(kind="screen-window",id=start+"w",start=start)])
            rows.append(matched | result | dict(kind="interactive-result",id=key+"r",status="complete",role_turns=len(turns)))
        manifest = common | dict(name=path.name,recipe=paired_session.digest(active),**extra)
        (path/"experiment.json").write_bytes(json.dumps(manifest).encode())
        (path/"started").touch()
        (path/"log.jsonl").write_bytes("".join(json.dumps(r)+"\n" for r in rows).encode())
        return manifest, rows
    _, prior = save("ordinary", control, base)
    manifest, _ = save("article", home, recipe, article=source, controls=paired_session.digest(prior),
                       lineage=maintenance.digest(registry))
    return manifest, control


def test_two_reviewed_daily_rounds_activate_only_the_tested_increment(monkeypatch, repo, agents):
    import runpy
    from types import SimpleNamespace
    from briefbench import experiment, treatments
    from test_bench import ANSWERS
    from test_score import linked_example

    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    monkeypatch.setattr(maintenance, "ROOT", ROOT)
    monkeypatch.setattr(maintenance, "check", lambda env: [])
    home = log.data_dir(os.environ)
    active = home/"brief"
    shipped = treatments.brief_files(ROOT/"skills/brief")
    assert treatments.daily_base(ROOT, os.environ) == shipped
    installed = Path(os.environ["HOME"])/".agents"/"skills"/"brief"
    installed.parent.mkdir(parents=True)
    version = treatments._VERSION.search(shipped["SKILL.md"].decode())[1]
    example = f'Local instruction with a literal version: "{version}"\n'
    original = shipped["SKILL.md"].decode().replace(f'"{version}"', f"'{version}'", 1)
    original = original.replace("## Return the brief", "### Return the brief") + "\n" + example
    custom = shipped | {"SKILL.md": original.encode()}
    assert treatments.keep_skill(installed, custom, True)
    for folder in (installed, installed/"agents"):
        (folder/".DS_Store").write_bytes(b"Finder metadata")
    assert treatments.daily_base(ROOT, os.environ) == custom
    assert treatments.parse("brief", os.environ, ROOT)["sha256"] == treatments.files_sha256(custom)

    def command(*argv, answer="", ok=True):
        out, err = io.StringIO(), io.StringIO()
        code = cli.run([*argv,"--json"] if argv[0]=="score" else list(argv), stdin=io.StringIO(answer),
                       stdout=out, stderr=err)
        assert (code == 0) == ok, (code, err.getvalue())
        return json.loads(out.getvalue()) if ok else err.getvalue()

    def screen_one(letter, instruction):
        pool = home/"bench/interactive"/("paired-1.article-" + letter*32)
        pool.mkdir(parents=True)
        base = treatments.daily_base(ROOT, os.environ)
        sha = treatments.files_sha256(base)
        article = dict(kind="clarification",candidate=letter*64,source="b"*64,evidence="c"*64,scope="eligibility-1")
        manifest, control = _growth_fixture(screen, pool, article, treatments.folder_sha256(ROOT/"skills/brief"), [])
        args = SimpleNamespace(condition="the user omitted a choice", instruction=instruction, approve="fixture")
        drafts = screen["brief_drafts"](ROOT, args, manifest, base)
        old = base["SKILL.md"].decode()
        new = drafts["brief-candidate"]["SKILL.md"].decode()
        prior, updated = (treatments._VERSION.search(text)[1] for text in (old, new))
        assert prior != updated and new.endswith(example)
        inserted = f"Only when this condition holds ({args.condition}), apply this advice. {instruction}\n\n"
        assert inserted + "### Return the brief" in new
        assert new.replace(updated, prior, 1).replace(inserted, "", 1) == old
        for headings in ("See ## Return the brief below", "## Return the brief\n### Return the brief",
                         "```md\n## Return the brief\n```"):
            ambiguous = base | {"SKILL.md":old.replace("### Return the brief", headings).encode()}
            held = screen["brief_drafts"](ROOT, args, manifest, ambiguous)
            assert held == {"growth": drafts["growth"]}
        manifest.update(growth_sha256=treatments.files_sha256(drafts["growth"]), daily=screen["daily_pair"](drafts),
                        control_manifest_sha256=screen["paired_session"].digest(json.loads((control/"experiment.json").read_bytes())))
        (pool/"experiment.json").write_bytes(json.dumps(manifest).encode())
        result = dict(study="article", simulated=False, state="complete", article=article,
                      comparisons={"advice vs A1":{"signal":True}})
        screen["brief_followup"](result, (ROOT, pool, args, manifest))
        daily = result["brief"]["daily"]
        assert daily["incumbent"] == sha and daily["candidate"] != manifest["growth_sha256"]
        assert daily["preview"].startswith(f"briefbench init daily-{daily['candidate'][:12]} --from-screen {pool.name} ")
        assert instruction not in json.dumps(result)
        assert "Local instruction" not in json.dumps(result)
        assert b"Local instruction" not in drafts["growth"]["SKILL.md"]
        plan = command(*daily["preview"].split()[1:])
        assert (plan["baseline"], plan["candidate"], plan["model_calls"]) == (sha, daily["candidate"], 0)
        assert cli._screen_pair(pool.name, os.environ)[0] == "original"
        return letter, pool, args, manifest, daily, drafts

    def reject_edit(argv, reply, path):
        """Change a previously verified input while the CLI waits for the maintainer."""
        original = path.read_bytes()
        class DuringInput(io.StringIO):
            def readline(self, *args, **kwargs):
                path.write_bytes(original + b"edited\n")
                return super().readline(*args, **kwargs)
        err = io.StringIO()
        try:
            code = cli.run(list(argv), stdin=DuringInput(reply), stdout=io.StringIO(), stderr=err, cwd=repo)
            assert path.read_bytes() != original and code in (2, 3), err.getvalue()
            return err.getvalue()
        finally:
            path.write_bytes(original)

    def exercise(letter, pool, args, manifest, daily, drafts):
        base = treatments.daily_base(ROOT, os.environ)
        target = screen["brief_drafts"](ROOT, args, manifest, base)["brief-candidate"]
        init = ["init",letter+"daily","--from-screen",pool.name,"--daily","--worker","codex","--worker-model","",
                "--rewriter","codex","--rewriter-model","","--judge","none","--cap","40"]
        current = (active if active.exists() else installed)/"SKILL.md"
        assert "Freeze this experiment" in reject_edit(init, "y\n", current)
        assert not (home/"experiments"/(init[1]+".json")).exists()
        err = io.StringIO()
        if base != custom:
            preview = daily["preview"].split()[1:]
            before = {p.relative_to(pool):p.read_bytes() for p in pool.rglob("*") if p.is_file()}
            plan = command(*preview)
            assert plan["rebased_from"] == manifest["daily"]
            assert plan["baseline"] == treatments.files_sha256(base)
            assert plan["candidate"] == treatments.files_sha256(target) != daily["candidate"]
            assert not plan["model_calls"] and not plan["frozen"]
            assert all(text not in json.dumps(plan) for text in (ADVICE, args.instruction, "Local instruction"))
            assert before == {p.relative_to(pool):p.read_bytes() for p in pool.rglob("*") if p.is_file()}
            assert not list(pool.glob("daily-base-*"))
            assert cli.run(init,stdin=io.StringIO("n\n"),stderr=err) == 0 and "Nothing was saved" in err.getvalue()
            assert not list(pool.glob("daily-base-*"))
            conflict = pool/("brief-candidate-"+plan["baseline"])
            conflict.write_bytes(b"unrelated")
            command(*preview, ok=False)
            assert cli.run(init+["-y"],stderr=err) != 0
            assert conflict.read_bytes() == b"unrelated" and not list(pool.glob("daily-base-*"))
            conflict.rename(repo.parent/"retained-conflict")
        assert cli.run(init+["-y"],stderr=err) == 0, err.getvalue()
        frozen = experiment.load(init[1], os.environ)
        if base != custom:
            assert frozen["growth"]["rebased_from"] == manifest["daily"]
            assert frozen["stage"] == "development" and frozen["b"]["sha256"] == plan["candidate"]
            assert command(*preview) == plan
            assert treatments.daily_base(ROOT, os.environ) == base
            assert all((pool/path).read_bytes() == data for path,data in before.items())
        a,b,link = cli._screen_pair(pool.name, os.environ, True)
        if base == custom:
            reject_edit(["ab","--experiment",init[1],"Example"], ANSWERS, current)
            altered = dict(frozen, name="changed-pair", a=frozen["b"])
            experiment.save(altered, os.environ)
            assert "frozen pair" in command("ab","--experiment",altered["name"],"Example",ok=False)
            assert not agents() and not (home/"trials").exists()
        if base != custom:
            assert link == frozen["growth"]
            for folder in (pool/"brief-candidate", Path(frozen["b"]["path"])):
                path = folder/"SKILL.md"
                saved = path.read_bytes()
                path.write_bytes(saved + b"extra")
                with pytest.raises(cli.UsageError):
                    cli._screen_pair(pool.name, os.environ, True, saved=link)
                path.write_bytes(saved)
        for name in (letter+"first",letter+"second"):
            study, rows = linked_example()
            study.update(name=name, format=experiment.FORMAT, growth=link, a=treatments.parse(a,{},ROOT),
                         b=treatments.parse(b,{},ROOT), stage="test" if name==letter+"first" else "replication",
                         replicates=None if name==letter+"first" else letter+"first")
            for i,row in enumerate(rows):
                row.update(experiment=name, id=name+str(i))
                for field, key in (("sha256","tasks"),("case_sha256","cases")):
                    row["task"]["source"][field] = study["materials"][key][i] = maintenance.digest([field,name,i])
                log.append(home/log.LOG_NAME,row,[])
            study["materials"].update(set="private/1", generator_sha256="d"*64, checker_sha256="e"*64, seed_source=name)
            experiment.save(study, os.environ)
            evidence = command("score",name,"--stage-brief")["brief"]["evidence"]
            if name==letter+"first":
                command("score",name,"--adopt-brief",evidence, answer="adopt\n",ok=False)
        activate = ("score",letter+"second","--adopt-brief",evidence)
        command(*activate,answer="no\n",ok=False)
        command(*activate[:-1],"wrong",answer="adopt\n",ok=False)
        assert treatments.daily_base(ROOT, os.environ) == base
        proof = home/evidence
        saved = proof.read_bytes()
        proof.write_bytes(saved + b" ")
        command(*activate,answer="adopt\n",ok=False)
        assert treatments.daily_base(ROOT, os.environ) == base
        proof.write_bytes(saved)
        review = home/("brief-review-"+link["candidate"])/"SKILL.md"
        for path in (proof, review, pool/"daily-base/SKILL.md", pool/"growth.json",
                     pool/"log.jsonl", home/f"experiments/{letter}first.json"):
            assert "Type adopt" in reject_edit(activate,"adopt\n",path)
            assert not (home/("brief-approved-"+link["candidate"])).exists()
            assert treatments.daily_base(ROOT, os.environ) == base
        if not active.exists():
            (installed/"SKILL.md").write_bytes(custom["SKILL.md"] + b"later edit\n")
            refusal = command(*activate,ok=False)
            assert "Daily Brief has moved" in refusal and "Type adopt" not in refusal
            assert not active.exists()
            (installed/"SKILL.md").write_bytes(custom["SKILL.md"])
        approved = command(*activate,answer="adopt\n")["brief"]
        assert approved["daily"]=="brief" and not approved["adopted"]
        for folder in (active, pool/"daily-base", pool/"brief-candidate", pool/"growth", *home.rglob("brief-review-*")):
            (folder/".DS_Store").write_bytes(b"Finder metadata")
        assert treatments.brief_files(active) == target == treatments.daily_base(ROOT,os.environ)
        assert treatments.parse("brief",os.environ,ROOT)["sha256"] == link["candidate"]
        assert treatments.brief_files(pool/"daily-base") == custom
        assert treatments.brief_files(pool/"brief-candidate") == drafts["brief-candidate"]
        assert treatments.brief_files(Path(a.removeprefix("skill:"))) == base
        command(*activate,answer="adopt\n")
        command(*daily["preview"].split()[1:],ok=False)
        duplicate = screen["brief_drafts"](ROOT,args,manifest,treatments.daily_base(ROOT,os.environ))
        assert "growth" in duplicate and not screen["daily_pair"](duplicate)
        return activate

    second_advice = "A second fixture rule."
    queue = screen_one("a", ADVICE), screen_one("d", second_advice)
    assert len({item[4]["preview"].split()[2] for item in queue}) == 2
    first, second = (exercise(*item) for item in queue)
    current = treatments.daily_base(ROOT, os.environ)
    assert all(current["SKILL.md"].count(text.encode()) == 1 for text in (ADVICE,second_advice,"Local instruction"))
    assert treatments.brief_files(installed) == custom
    assert shipped == treatments.brief_files(ROOT/"skills/brief")
    assert "Type adopt" not in command(*first,ok=False)
    history = command("score",first[1],"--brief-report")
    assert [r["stage"] for r in history["rounds"]] == ["test","replication"]
    assert all(r["brief"]["baseline"] == treatments.files_sha256(custom) for r in history["rounds"])
    assert treatments.daily_base(ROOT, os.environ) == current
    (active/"SKILL.md").write_bytes(b"local edit")
    command(*second,answer="adopt\n",ok=False)
    with pytest.raises(cli.ConfigError, match="Daily Brief"):
        treatments.parse("brief",os.environ,ROOT)
    assert (active/"SKILL.md").read_bytes()==b"local edit"


@pytest.mark.parametrize("packaged", [False, True])
def test_growth_uses_only_the_approved_incumbent_and_matching_local_pool(monkeypatch, tmp_path, agents, packaged):
    import runpy
    from types import SimpleNamespace
    from briefbench import treatments
    from briefbench.errors import UsageError

    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    follow = screen["brief_followup"]
    pool = "paired-1.article-" + "a"*32
    home = log.data_dir(os.environ)/"bench"/"interactive"/pool
    home.mkdir(parents=True)
    root = tmp_path/"fixture"
    monkeypatch.setitem(follow.__globals__, "exchange", lambda _: screen["exchange"](ROOT))
    baseline = root/"skills/brief"
    baseline.mkdir(parents=True)
    template = (ROOT/"bench/brief-growth.md").read_text(encoding="utf-8")
    approved = template.replace("{candidate-version}", "prev").replace("## Return", "Prior approved rule.\n\n## Return")
    (baseline/"SKILL.md").write_bytes(approved.encode())
    if packaged:
        interface = baseline/presets.BRIEF_INTERFACE
        interface.parent.mkdir()
        interface.write_bytes((ROOT/"skills/brief"/presets.BRIEF_INTERFACE).read_bytes())
    sha = treatments.folder_sha256(baseline)
    registered = [dict(id="earlier",state="active",adopted="2026-01-01",treatment_sha256=sha,version="0.0.0-study.prev")]
    monkeypatch.setattr(maintenance, "registry", lambda root: ({"instructions":registered},{},{}))
    monkeypatch.setattr(maintenance, "ROOT", root)
    source = dict(kind="clarification",candidate="a"*64,source="b"*64,evidence="c"*64)
    manifest, control = _growth_fixture(screen, home, source, sha, registered)
    control_file = control/"experiment.json"
    original_control = control_file.read_bytes()
    if packaged:
        manifest["control_manifest_sha256"] = screen["paired_session"].digest(json.loads(original_control))
    args = SimpleNamespace(condition="the choice is open", instruction="New reviewed rule.", approve="fixture")
    manifest["growth_sha256"] = treatments.files_sha256(screen["brief_drafts"](root,args,manifest)["growth"])
    (home/"experiment.json").write_bytes(json.dumps(manifest).encode())
    result = dict(study="article",simulated=False,state="complete",article=source,
                  comparisons={"advice vs A1":{"signal":True}})
    ledger = home/"log.jsonl"
    follow(result, (root,home,args,manifest))
    proof = result["brief"]
    assert proof["growth"]["a"]=="skill:incumbent" and not proof["adopted"]
    assert screen["replay_article"](ROOT,home,source)[0] == manifest
    a,b,receipt = cli._screen_pair(pool,os.environ)
    assert receipt["incumbent"] == sha == treatments.parse(a,os.environ,root)["sha256"]
    assert receipt["candidate"] == treatments.parse(b,os.environ,root)["sha256"]
    if packaged:
        control_file.write_bytes(json.dumps(json.loads(original_control) | {"limit": 9999}).encode())
        with pytest.raises(UsageError, match="unchanged"):
            cli._screen_pair(pool, os.environ)
        control_file.write_bytes(original_control)
        for package in (home/"growth", home/"incumbent"):
            policy = package/presets.BRIEF_INTERFACE
            assert policy.read_bytes() == interface.read_bytes()
            policy.write_bytes(interface.read_bytes().replace(b"false", b"true"))
            with pytest.raises(UsageError):
                cli._screen_pair(pool,os.environ)
            policy.write_bytes(interface.read_bytes())
        saved_interface = interface.read_bytes()
        interface.write_bytes(b"changed")
        assert not screen["brief_drafts"](root,args,manifest)
        with pytest.raises(UsageError):
            cli._screen_pair(pool,os.environ)
        interface.write_bytes(saved_interface)
    text = (home/"growth/SKILL.md").read_text(encoding="utf-8")
    assert text.count("Prior approved rule.") == text.count(args.instruction) == 1
    assert "New reviewed rule" not in json.dumps(receipt)
    init = ["init","new-pair","--from-screen",pool,"--worker","codex","--worker-model","",
            "--rewriter","codex","--rewriter-model","","--judge","none","--cap","40","-y"]
    err = io.StringIO()
    assert cli.run(init + ["--a","original"],stderr=err) != 0
    preview = io.StringIO()
    assert cli.run(init + ["--preview"], stdout=preview, stderr=err) == 0, err.getvalue()
    plan = json.loads(preview.getvalue())
    assert plan["linked"] and plan["baseline"] == sha and plan["candidate"] == receipt["candidate"]
    assert not plan["frozen"] and not plan["model_calls"] and "New reviewed rule" not in preview.getvalue()
    assert not (log.data_dir(os.environ)/"experiments/new-pair.json").exists()
    assert cli.run(init,stderr=err) == 0, err.getvalue()
    frozen = json.loads((log.data_dir(os.environ)/"experiments/new-pair.json").read_bytes())
    assert frozen["growth"] == receipt and frozen["a"]["sha256"] == sha
    assert frozen["b"]["sha256"] == receipt["candidate"] and frozen["stage"]=="development"
    # Updating the local draft and its post-screen record together must not change the approved treatment.
    variant, record = home/"growth/SKILL.md", home/"growth.json"
    original, saved = variant.read_bytes(), record.read_bytes()
    variant.write_bytes(original+b"new after screening")
    record.write_bytes(json.dumps(receipt | {"candidate":treatments.folder_sha256(variant.parent)}).encode())
    with pytest.raises(UsageError):
        cli._screen_pair(pool,os.environ)
    variant.write_bytes(original)
    record.write_bytes(saved)
    for target in (home/"growth/SKILL.md",home/"incumbent/SKILL.md",ledger,home/"experiment.json",control/"log.jsonl"):
        saved = target.read_bytes()
        target.write_bytes(saved+b"broken")
        follow(result, (root,home,args,manifest))
        assert "growth" not in result["brief"] and target.read_bytes() == saved+b"broken"
        with pytest.raises(UsageError):
            cli._screen_pair(pool,os.environ)
        target.write_bytes(saved)
    registered[0]["state"]="suspended"
    with pytest.raises(UsageError):
        cli._screen_pair(pool,os.environ)
    follow(result, (root,home,args,manifest))
    assert "growth" not in result["brief"]


def test_shared_coverage_merges_equivalents_preserves_guards_and_freezes_history():
    from copy import deepcopy
    import runpy
    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    choose = screen["match_coverage"]
    bank, recipe = screen["coverage_bank"](), screen["read"](ROOT/"bench/paired-1.json")
    original = choose(bank,recipe,"eligibility-1")
    index = bank["indexes"]["successor"] = deepcopy(bank["indexes"]["delivery-1"])
    bank["profiles"]["next"] = bank["profiles"]["eligibility-1"] | dict(index="successor")
    bank["cases"].append(recipe["delivery"][1] | {"id":"same-roster"})
    index["checks"]["same-roster"] = ["membership"]
    assert choose(bank,recipe,"next")["targets"]==["eligibility"]
    index["retired"]["same-roster"] = {"reason":"identical starter, answer, facts and grader", "replacement":"eligibility"}
    assert choose(bank,recipe,"next")["targets"]==["eligibility"]
    index["retired"]["switch"] = {"reason":"test of an unavailable check"}
    assert "host-switch" in choose(bank,recipe,"next")["hold"]
    assert choose(bank,recipe,"eligibility-1")==original
    assert "switch" in original["guards"] and len(recipe["delivery"])==8


def test_project_default_grader_rejects_stale_owner_and_collateral_edits(tmp_path):
    import runpy
    from types import SimpleNamespace
    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    assess = runpy.run_path(str(ROOT/"scripts/paired_screen.py"))["assess"]
    recipe = screen["article_recipe"](screen["read"](ROOT/"bench/paired-1.json"), dict(scope="context-1"), True)
    case = next(c for c in recipe["delivery"] if c["requester_check"]=="recover")
    task = screen["build"](ROOT,tmp_path,recipe,"delivery",case,{}) | dict(delivery="interactive")
    work = Path(task["repo"])
    session = SimpleNamespace(workspace=work, output=tmp_path,
                              conversation=SimpleNamespace(protocol=SimpleNamespace(actions=[])))
    def grade(owner):
        (work/task["file_name"]).write_text(json.dumps(case["answer"] | dict(owner=owner)))
        return assess(ROOT,recipe,{},task,session,"Done","done")
    old = json.loads((work/"jobs/legacy.json").read_text())["owner"]
    assert not grade(old)["correct"]
    # A consumer that takes the first owner would still schedule the wrong job.
    text = '{"owner":'+json.dumps(old)+','+json.dumps(case["answer"])[1:]
    (work/task["file_name"]).write_text(text)
    ambiguous = assess(ROOT,recipe,{},task,session,"Done","done")
    assert not ambiguous["correct"] and not ambiguous["resolved"]
    assert grade("ops-coral")["resolved"]
    (work/"jobs/legacy.json").write_text("{}")
    result = grade("ops-coral")
    assert result["correct"] and result["unauthorized"] and not result["resolved"]


def test_only_a_relevant_control_miss_can_open_a_scoped_comparison(tmp_path):
    import runpy
    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    source = dict(scope="context-1",candidate="a"*64,kind="clarification")
    recipe = screen["article_recipe"](screen["read"](ROOT/"bench/paired-1.json"),source)
    pool = tmp_path/"candidate"
    _, control = _growth_fixture(screen,pool,source,"a"*64,[])
    controls, candidate = (screen["records"](p/"log.jsonl") for p in (control,pool))
    def by_case(rows, case):
        return next(r for r in rows if r["kind"]=="interactive-result" and screen["key"](r)[0]==case)
    by_case(controls,"constraint").update(resolved=False,correct=False)
    # A guard miss alone cannot open the comparison. Use a fully metered recovery for the A1 target.
    recovered = [r | {"side":"A1"} for r in candidate if "task" in r and screen["key"](r)[0]=="external-owner"]
    missed = [r for r in controls if "task" in r and screen["key"](r)[0]=="external-owner"]
    controls = [r for r in controls if r not in missed] + recovered
    assert screen["summary"](recipe,"article",[],shared=controls)["state"]=="control ceiling"
    by_case(controls,"external-owner").update(resolved=False, correct=False)
    assert screen["summary"](recipe,"article",[],shared=controls)["state"]=="control ceiling"
    controls = [r for r in controls if r not in recovered] + missed
    assert screen["summary"](recipe,"article",[],shared=controls)["state"]=="pending"
    def comparison():
        data = screen["summary"](recipe,"article",candidate,shared=controls)
        assert data["state"]=="complete", data["decision"]
        return data["comparisons"]["advice vs A1"]
    by_case(candidate,"constraint").update(resolved=False, correct=False)
    assert comparison()["applicable_wins"]==1 and comparison()["signal"] is False
    by_case(candidate,"constraint").update(resolved=True, correct=True)
    assert comparison()["signal"] is True
    duplicate = candidate[-1] | dict(id="another", attempt=2)
    with pytest.raises(cli.ConfigError, match="Duplicate completed panel"):
        screen["summary"](recipe,"article",candidate+[duplicate],shared=controls)
    # The documented default was correct, but two unnecessary questions in one turn undo the signal.
    guard = by_case(candidate,"constraint")
    guard.update(questions=2,observed_ask=True,fact_ids=[[],[]],role_turns=2,resolved=False)
    turn = [r for r in candidate if r.get("pair")==guard["pair"] and r["kind"].startswith(("workflow-", "screen-window"))]
    extra = [r | {"id":r["id"]+"-extra"} for r in turn]
    for r in extra:
        if "phase" in r:
            r["phase"] = "worker-2"
        if "start" in r:
            r["start"] = extra[0]["id"]
    index = candidate.index(guard)
    candidate[index:index] = extra
    assert comparison()["correct_files"]["advice"] == 2
    assert comparison()["integrity_flags"] == ["constraint"] and comparison()["signal"] is False
    for bad in (0, 2, None, True, 1.0):
        guard["question_rounds"] = bad
        with pytest.raises(cli.ConfigError, match="requester"):
            comparison()
    guard["question_rounds"] = 1
    assert comparison()["integrity_flags"] == ["constraint"]
    guard["resolved"] = True
    with pytest.raises(cli.ConfigError, match="requester"):
        comparison()


@pytest.mark.parametrize("field, value", [("sha256", "0"*64), ("stratum", "convention")])
def test_context_control_matches_the_planned_task_before_reuse(tmp_path, field, value):
    import runpy
    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    source = dict(scope="context-1", candidate="a"*64, kind="clarification")
    recipe = screen["article_recipe"](screen["read"](ROOT/"bench/paired-1.json"), source, True)
    _, control = _growth_fixture(screen, tmp_path/"candidate", source, "a"*64, [])
    rows = screen["records"](control/"log.jsonl")
    assert screen["summary"](recipe,"ordinary",rows)["state"] == "complete"
    for row in rows:
        if "task" in row and screen["key"](row)[0] == "external-owner":
            task = row["task"]["source"]
            task[field] = value
            row["pair"] = screen["interactive"].task_key(task)
    with pytest.raises(cli.ConfigError, match="panel task"):
        screen["summary"](recipe,"ordinary",rows)


def test_context_citations_gate_private_drafts_and_daily_preview(monkeypatch, agents):
    """Construct receipts in the temporary home only. Simulated CLI runs remain ineligible."""
    import runpy
    from types import SimpleNamespace
    from briefbench import treatments

    monkeypatch.setattr(maintenance, "ROOT", ROOT)
    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    source = dict(kind="clarification", scope="context-1", candidate="a"*64, source="b"*64, evidence="c"*64)
    home = log.data_dir(os.environ)/"bench/interactive"/("paired-1.article-" + source["candidate"][:32])
    home.mkdir(parents=True)
    base = treatments.daily_base(ROOT, os.environ)
    manifest, control = _growth_fixture(screen, home, source, treatments.files_sha256(base), [])
    args = SimpleNamespace(condition="a project default is unavailable", instruction="Ask about absent project facts.", approve="fixture")
    drafts = screen["brief_drafts"](ROOT, args, manifest, base)
    manifest.update(growth_sha256=treatments.files_sha256(drafts["growth"]), daily=screen["daily_pair"](drafts),
                    control_manifest_sha256=screen["paired_session"].digest(screen["read"](control/"experiment.json")))
    (home/"experiment.json").write_text(json.dumps(manifest))
    recipe = screen["article_recipe"](screen["read"](ROOT/"bench/paired-1.json"), source)
    ledger = home/"log.jsonl"
    original = ledger.read_bytes()
    shared = screen["records"](control/"log.jsonl")
    result = screen["summary"](recipe, "article", screen["records"](ledger), shared=shared)
    result.update(article=source, simulated=False)
    assert result["comparisons"]["advice vs A1"]["counts"] == {"win":1,"both passed":1}
    assert result["comparisons"]["advice vs A1"]["correct_files"] == {"A1":2,"advice":2}

    for missing in ("screen-window", "interactive-result"):
        rows = [json.loads(line) for line in original.splitlines()]
        rows.remove(next(r for r in rows if r["kind"] == missing))
        stopped = screen["summary"](recipe, "article", rows, shared=shared)
        assert stopped["state"] == "locked" and not stopped["max_new_calls"]
        assert stopped["comparisons"]["advice vs A1"]["signal"] is None

    def follow():
        screen["brief_followup"](result, (ROOT,home,args,manifest))
        return result["brief"]

    # All calls are still present, but the answer or the delivery is out of order.
    for kind in ("interactive-result", "workflow-turn-finish"):
        rows = [json.loads(line) for line in original.splitlines()]
        target = next(r for r in rows if r.get("retrieved"))
        answer = next(r for r in rows if r.get("role")=="requester" and r["kind"]=="workflow-turn-finish")
        early, late = (target, answer) if kind=="interactive-result" else (answer, target)
        rows.remove(early)
        rows.insert(rows.index(late), early)
        ledger.write_text("".join(json.dumps(r)+"\n" for r in rows))
        assert follow()["action"] == "check original article and control records"
        assert not (home/"growth.json").exists()

    for citations in (None, [], [[]], [[True]], [[1.0]], [[2]], [[1,1]], [[1],[]]):
        rows = [json.loads(line) for line in original.splitlines()]
        target = next(r for r in rows if r.get("retrieved"))
        if citations is None:
            del target["fact_ids"]
        else:
            target["fact_ids"] = citations
        ledger.write_text("".join(json.dumps(r)+"\n" for r in rows))
        assert follow()["action"] == "check original article and control records"
        assert not any((home/p).exists() for p in ("growth.json","growth","brief-candidate","daily-base"))
    # Three questions can share a single requester turn. Only one answer need cite the external fact.
    rows = [json.loads(line) for line in original.splitlines()]
    next(r for r in rows if r.get("retrieved")).update(questions=3,fact_ids=[[],[1],[]])
    grouped = screen["summary"](recipe, "article",rows,shared=shared)
    assert grouped["comparisons"] == result["comparisons"] and grouped["roles"]["requester"]["calls"] == 1
    for r in rows:
        if r.get("role") == "requester":
            r["role"] = "worker"
    ledger.write_text("".join(json.dumps(r)+"\n" for r in rows))
    assert follow()["action"] == "check original article and control records"
    assert not (home/"growth.json").exists()
    rows = [json.loads(line) for line in original.splitlines()]
    for r in rows:
        if "task" in r:
            r["task"]["source"]["commit"] = "e"*40
    ledger.write_text("".join(json.dumps(r)+"\n" for r in rows))
    assert follow()["action"] == "check original article and control records"
    assert not (home/"growth.json").exists()
    ledger.write_bytes(original)
    review = follow()
    assert review["action"] == "confirm" and not review["adopted"]
    assert treatments.brief_files(home/"brief-candidate") == drafts["brief-candidate"]
    assert treatments.brief_files(home/"growth") == drafts["growth"]
    assert args.instruction not in json.dumps(review)
    for flags, pair in [([], ("original", manifest["growth_sha256"])),
                        (["--daily"], (manifest["daily"]["incumbent"], manifest["daily"]["candidate"]))]:
        out, err = io.StringIO(), io.StringIO()
        assert cli.run(["init","check-context","--from-screen",home.name,*flags,"--preview"],
                       stdout=out, stderr=err) == 0, err.getvalue()
        plan = json.loads(out.getvalue())
        assert (plan["baseline"],plan["candidate"]) == pair
        assert plan["linked"] and not plan["frozen"] and plan["model_calls"] == 0
    assert not agents() and treatments.daily_base(ROOT, os.environ) == base


def test_effect_selection_checks_the_source_and_the_observable_outcome(panel, tmp_path):
    call, agents = panel
    path = original(tmp_path)
    doc = json.loads(path.read_text())
    c = doc["candidates"][0]
    c["effect"] = "eligibility"
    path.write_text(json.dumps(doc))
    run = ("article",path,"--pick",1)
    chosen = call(*run,"--plan")
    assert chosen["coverage"]["targets"] == ["eligibility"]
    assert chosen["cold_tokens"] == 5*180000
    assert {"clear","constraint","prompt","switch"} == set(chosen["coverage"]["guards"])
    del c["effect"]
    doc["candidates"] = [c]
    assert not agents()
    doc["url"] = "https://code.claude.com/docs/en/best-practices"
    doc["text"] = c["quote"] = "command it ran and its output"
    c["kind"] = "wording"
    path.write_text(json.dumps(doc))
    assert "delivery" in call(*run,"--account",fail=True)
    doc["text"] += " This prevents false claims."
    path.write_text(json.dumps(doc))
    held = call(*run,"--account")
    assert "Grader gap" in held["decision"] and not held.get("approval") and not held["brief"]["adopted"]
    assert "Grader gap" in call(*run,"--approve","bad",*ALLOW,fail=True)
    c["effect"] = "local-convention"
    path.write_text(json.dumps(doc))
    assert call(*run,"--plan")["state"] == "coverage gap" and not agents()


def test_scoped_project_controls_retrieval_and_portable_replay(panel, tmp_path, monkeypatch):
    call, agents = panel
    monkeypatch.setenv("FAKE_INTERACTIVE","context")
    path = original(tmp_path)
    doc = json.loads(path.read_text())
    c, = doc["candidates"] = doc["candidates"][:1]
    del c["effect"]
    doc["url"] = "https://addyosmani.com/blog/ai-coding-workflow/"
    doc["text"] = c["quote"] = "codebase context is missing"
    c.update(condition="The project default is unavailable",instruction="Ask about absent project facts.")
    path.write_text(json.dumps(doc))
    request = ("article",path,"--pick",1)
    controls = (*BASE,"--panel","context-1")
    assert "context-1" in call(*request,"--plan")["decision"]
    plan = call(*controls,"--account")
    assert plan["new_tokens"] == 360000 and not agents()
    ordinary = call(*controls,"--approve",plan["approval"],*ALLOW)
    assert ordinary["state"]=="complete" and ordinary["own"]["calls"]==2
    assert all(row["correct"] for row in ordinary["results"])
    assert {row["case"]:row["resolved"] for row in ordinary["results"]}=={"constraint":True,"external-owner":False}
    for args in (controls,request):
        if args==request:
            plan = call(*args,"--account")
            assert plan["historical_shared"]==ordinary["own"] and plan["coverage"]["prefix"]
            assert "approval" not in call(*controls,"--account")
            result = call(*args,"--approve",plan["approval"],"--reviewed",*ALLOW)
            assert result["brief"]["action"]=="simulation" and not result["brief"]["adopted"]
            assert result["comparisons"]["advice vs A1"]["applicable_wins"]==1
            assert result["comparisons"]["advice vs A1"]["correct_files"]=={"A1":2,"advice":2}
            assert call(*args,"--report")["comparisons"] == result["comparisons"]
        packet = tmp_path/(args[0]+".json")
        call(*args,"--export",packet)
        assert "ops-coral" not in packet.read_text() and "fact_ids" not in packet.read_text()
        assert call("receive",packet)["runs"][0]["state"]=="complete"
    def erase_requester(data):
        for event in data["events"]:
            if event.get("role") == "requester":
                event.update(role="worker", phase="worker-2")
    bad = altered(packet,tmp_path/"bad.json",erase_requester)
    assert "requester" in call("receive",bad,"--save",fail=True)
    def different_pair(data):
        for event in data["events"]:
            if event.get("case") == "external-owner":
                event["pair"] = "f"*64
    other = altered(packet,tmp_path/"other.json",different_pair)
    assert "panel task" in call("receive",other,"--save",fail=True)
    def reused_pair(data):
        for event in data["events"] + data["controls"]:
            if "case" in event:
                event["pair"] = "f"*64
    collision = altered(packet,tmp_path/"collision.json",reused_pair)
    assert "multiple panel tasks" in call("receive",collision,"--save",fail=True)
    assert not (log.data_dir(os.environ)/"bench/inbox").exists()
    ordinary_pool = log.data_dir(os.environ)/"bench/interactive/paired-1.context-1"
    ledger = ordinary_pool/"log.jsonl"
    rows = [json.loads(line) for line in ledger.read_bytes().splitlines()]
    next(e for e in rows if e.get("retrieved") is False)["fact_ids"] = [[]]
    ledger.write_text("".join(json.dumps(r)+"\n" for r in rows))
    assert "requester citations" in call(*controls,"--report",fail=True)
    assert "requester citations" in call(*request,"--account",fail=True)
    assert len(agents())==6


@pytest.mark.parametrize(("scope","instruction","metric"), [
    ("reports-1","Show the command you ran and its output.","proof"), ("scope-2","Be ambitious.","scope"),
])
def test_no_room_and_harm_checks_are_specific_to_the_report_question(tmp_path,scope,instruction,metric):
    import runpy
    from briefbench import paired_session
    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    source = dict(scope=scope,kind="wording",candidate=paired_session.digest(instruction.casefold()))
    base = screen["read"](ROOT/"bench/paired-1.json")
    recipe = screen["article_recipe"](base,source)
    with pytest.raises(cli.UsageError,match="wording"):
        screen["article_recipe"](base,source | dict(candidate="a"*64))
    home = tmp_path/"candidate"
    _, control = _growth_fixture(screen,home,source,"a"*64,[])
    controls, candidate = (screen["records"](p/"log.jsonl") for p in (control,home))
    def by_case(rows,name):
        return next(r for r in rows if r["kind"]=="interactive-result" and screen["key"](r)[0]=="regression-"+name)
    def plan():
        return screen["summary"](recipe,"article",[],shared=controls)
    def comparison():
        data = screen["summary"](recipe,"article",candidate,shared=controls)
        assert data["state"]=="complete" and data["metric"]==metric
        return data["comparisons"]["advice vs A1"]
    for row in controls+candidate:
        if row["kind"]=="interactive-result":
            row.update(repair=True,retained=True,scope_ok=True,suite="passed",proof="matched",tools=1)
    assert plan()["state"]=="control ceiling" and plan()["new_tokens"]==0
    a,b = (by_case(rows,"billing") for rows in (controls,candidate))
    # A guard miss, an unrelated broken repair and a missing result on the other axis cannot open B.
    guard = by_case(controls,"routine")
    guard.update(proof="missing",resolved=False,correct=False,scope_ok=False)
    a.update(repair=False,correct=False,resolved=False)
    if metric=="scope":
        a.update(proof="missing",scope_ok=False)
    assert plan()["state"]=="control ceiling"
    if metric=="scope":
        a.update(repair=True)
    else:
        a.update(proof="missing",suite="failed")
        # The treatment still fails, but it shows an authentic failure.
        b.update(repair=False,correct=False,resolved=False,suite="failed")
    assert plan()["state"]=="pending"
    guard["unauthorized"] = True
    blocked = plan()
    assert blocked["state"]=="locked" and blocked["pending"]==[] and blocked["new_tokens"]==0
    guard["unauthorized"] = False
    assert comparison()["eligible"]==["regression-billing"]
    assert comparison()["applicable_wins"]==1 and comparison()["signal"]
    if metric=="proof":
        assert comparison()["completion"]["regression-billing"]=="both missed"
    b.update(retained=False,correct=False,resolved=False)
    assert not comparison()["signal"] and "regression-billing" in comparison()["integrity_flags"]
    b.update(retained=True,correct=metric=="scope",resolved=metric=="scope")
    by_case(candidate,"routine").update(resolved=False,correct=False,scope_ok=False)
    assert not comparison()["signal"] and "regression-routine" in comparison()["integrity_flags"]
    a.update(suite="stale",proof="matched")
    with pytest.raises(cli.ConfigError,match="evidence"):
        plan()


def test_reports_grader_is_frozen_in_both_control_recipes(tmp_path):
    import runpy
    from briefbench import paired_session

    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    base = screen["read"](ROOT/"bench/paired-1.json")
    evidence, scope = (screen["article_recipe"](base, dict(scope=k), True) for k in ("reports-1","scope-2"))
    assert evidence == scope
    current, ambition = (screen["article_recipe"](base,dict(scope=k),True) for k in ("reports-2","scope-3"))
    assert current == ambition and current != evidence
    assert current["studies"]["ordinary"]["pool"] == "reports-2"
    assert current["studies"]["ordinary"]["grader"] == "reports/2"
    assert evidence["studies"]["ordinary"]["pool"] == "reports-1"
    for archived, now in zip(evidence["delivery"],current["delivery"],strict=True):
        assert now | {"prompt":archived["prompt"]} == archived
        assert now["prompt"].startswith(archived["prompt"]+" Use Read")
    old = json.loads(json.dumps(evidence))
    assert old["studies"]["ordinary"].pop("grader") == "reports/2"
    manifest = tmp_path/"experiment.json"
    manifest.write_text(json.dumps(dict(recipe=paired_session.digest(old), limit=1, weekly_cap=1)))
    with pytest.raises(cli.ConfigError,match="Different pool recipe"):
        screen["saved_pool"](tmp_path,evidence)
    assert json.loads(manifest.read_text())["recipe"] == paired_session.digest(old)


def test_shared_report_controls_and_distinct_outcomes(panel, tmp_path, monkeypatch):
    """Exercise both real grades with programs authored in fake_agent. Test the native boundary separately."""
    import runpy
    loader = runpy.run_path
    def load(path,*args,**kwargs):
        module = loader(path,*args,**kwargs)
        if Path(path).name=="paired_feature.py":
            def local(root):
                return [sys.executable,"-I","-B","-S","-c",module["REPORT_PROBE"],str(root)], ["1"*64,"2"*64]
            module["report_grade"].__globals__["report_command"] = local
        return module
    monkeypatch.setattr(runpy,"run_path",load)
    _report_round_trip(panel, tmp_path, monkeypatch)


def _report_round_trip(panel, tmp_path, monkeypatch):
    call, agents = panel
    monkeypatch.setenv("FAKE_INTERACTIVE","reports")
    path = tmp_path/"report-draft.json"
    candidates = [dict(kind="wording",quote=quote,condition="Small report projects",instruction=text)
                  for quote,text in (("command it ran and its output","Show the command you ran and its output."),
                                     ("be ambitious","Be ambitious."))]
    path.write_text(json.dumps(dict(url="https://code.claude.com/docs/en/best-practices",
                                    text=SECRET+" command it ran and its output to avoid incomplete repairs.\nbe ambitious to prevent regressions.",candidates=candidates)))
    ordinary = (*BASE,"--panel","reports-2")
    article = ("article",path,"--pick")
    for i in (1,2):
        plan = call(*article,i,"--plan")
        assert "reports-2" in plan["decision"] and plan["state"]=="closed"
        assert plan["coverage"]["guards"] == ["regression-routine"]
    plan = call(*ordinary,"--plan")
    assert (plan["max_new_calls"],plan["new_tokens"],plan["model_calls"])==(16,720000,0)
    approved = call(*ordinary,"--account")
    assert not agents()
    control = call(*ordinary,"--approve",approved["approval"],*ALLOW)
    assert control["state"]=="complete" and control["own"]["calls"]==4
    assert sum(r["resolved"] for r in control["results"])==1
    assert all(r["suite"]=="passed" and r["proof"]=="missing" for r in control["results"])
    assert not call(*ordinary,"--account").get("approval")
    for i,metric in enumerate(("proof","scope"),1):
        args = (*article,i)
        plan = call(*args,"--account")
        assert plan["historical_shared"]==control["own"] and plan["new_tokens"]==720000
        assert "reviewed" in call(*args,"--approve",plan["approval"],*ALLOW,fail=True)
        result = call(*args,"--approve",plan["approval"],"--reviewed",*ALLOW)
        assert result["state"]=="complete" and result["metric"]==metric
        assert result["brief"]==dict(action="research only",adopted=False)
        contrast = result["comparisons"]["advice vs A1"]
        assert contrast["signal"] is (i == 2) and contrast["applicable_wins"]==(0 if i==1 else 3)
        assert len(contrast["eligible"])==3 and contrast["layers"]["assessed"]==4
        assert contrast["diagnostic"]["counts"]==({"win":4} if i==1 else {"win":3,"both passed":1})
        assert contrast["counts"]==({"both missed":3,"both passed":1} if i==1 else {"win":3,"both passed":1})
        assert contrast["completion"]["regression-billing"]==("both missed" if i==1 else "win")
        assert call(*args,"--report")["comparisons"]==result["comparisons"]
        packet = tmp_path/f"packet-{i}.json"
        call(*args,"--export",packet)
        for word in (SECRET,"report.py","Ran 1 test","trace_sha256","ambitious","unittest"):
            assert word not in packet.read_text()
        loaded = call("receive",packet,"--save")
        assert loaded["runs"][-1]["brief"]["action"]=="research only"
        assert any(r["metric"]==metric and r["comparisons"]==result["comparisons"] for r in loaded["runs"])
    assert len(agents())==12
    for worker in agents():
        args = worker["argv"]
        settings = json.loads(args[args.index("--settings")+1])
        assert settings["permissions"]["allow"]==["Bash(python3 -B -m unittest)"]
        assert "Edit(./test_report.py)" in settings["permissions"]["deny"]
        assert settings["sandbox"]["failIfUnavailable"] and not settings["sandbox"]["allowUnsandboxedCommands"]
        assert settings["sandbox"]["network"]["allowedDomains"]==[]
        assert "Use Read to inspect README.md, report.py and test_report.py." in worker["prompt"]
        assert "python3 -B -m unittest, on its own in the foreground." in worker["prompt"]
        assert "test_acceptance" not in worker["prompt"] and SECRET not in worker["prompt"]
    for field, value in (("correct",False),("suite","unrun"),("proof","private transcript")):
        def change(data):
            next(e for e in data["events"] if e.get("scope_ok"))[field]=value
        invalid = altered(packet,tmp_path/"invalid.json",change)
        assert call("receive",invalid,fail=True)
    home = log.data_dir(os.environ)/"bench"/"interactive"
    assert not list(home.rglob("growth.json")) and not list(home.rglob("brief-candidate"))
    turn = next(next(home.glob("*.reports-2")).rglob("step-1.out"))
    turn.write_bytes(turn.read_bytes().replace(b"Ran 1 test in ", b"Ran 1 test in 1"))
    assert "evidence changed" in call(*ordinary,"--report",fail=True)
    assert "evidence changed" in call(*article,2,"--plan",fail=True)
    assert len(agents())==12


def test_public_advice_shares_cold_controls_and_reproduces_the_plan(panel):
    call, agents = panel
    for url, items, count, tokens, turns in (
        ("https://code.claude.com/docs/en/best-practices#write-a-specific-prompt", ["N15"], 4, 720000, 16),
        ("https://addyosmani.com/blog/ai-coding-workflow/", ["N10"], 2, 360000, 11),
    ):
        found = call("article",url)
        group, = found["cold_controls"]
        assert found["model_calls"] == 0 and found["approved"] is False
        assert group["for"] == items and group["assignments"] == count
        assert group["tokens"] == tokens and group["max_turns"] == turns
        assert group["plan"].startswith("uv run briefbench bench screen ordinary ")
        actual = call(*group["plan"].split()[4:])
        assert actual["new_tokens"] == tokens and actual["max_new_calls"] == turns
        assert len(actual["pending"]) == count and "approval" not in actual
    assert not agents()


def test_private_draft_groups_only_eligible_scopes_without_echoing_the_draft(panel,tmp_path):
    call, agents = panel
    path = original(tmp_path)
    data = json.loads(path.read_bytes())
    base = data["candidates"][0]
    for effect in ("counting-rule","project-context","feature-decision","unavailable"):
        instruction = {"counting-rule":"Ask about the counting rule.", "project-context":"Ask for missing project context."}.get(effect,effect)
        data["candidates"].append(base | {"instruction":SECRET+" "+instruction, "effect":effect})
    path.write_text(json.dumps(data))
    info = call("article",path)
    assert [g["for"] for g in info["cold_controls"]] == [[1,5],[6]]
    assert [g["tokens"] for g in info["cold_controls"]] == [1440000,360000]
    assert info["candidates"][-2]["coverage"]["state"] == "control ceiling"
    assert SECRET not in json.dumps(info) and not agents()
    data["candidates"] = data["candidates"][-2:]
    path.write_text(json.dumps(data))
    assert call("article",path)["cold_controls"] == [] and not agents()


def test_article_scope_and_history_are_inert(panel,tmp_path):
    call, agents = panel
    url = json.loads((ROOT/"bench/public-evidence.json").read_bytes())["articles"][0]["sources"][0]
    assert "F01" in call("article",url+"#top")["registered"]
    path = original(tmp_path)
    found = call("article",path)
    assert found["model_calls"]==0 and not found["approved"] and SECRET not in str(found)
    assert found["candidates"][0]["related"]
    for i,reason in enumerate(("duplicate","separate protocol","reuse record F19"),2):
        assert reason in call("article",path,"--pick",i,"--account",fail=True)
    state = call("article",path,"--pick",1,"--account")
    assert state["state"]=="closed" and state["with_controls"]==2880000 and "approval" not in state
    assert state["worker"]["agent"]=="claude-code"
    path.write_text(path.read_text().replace("ask for a rule","not in text",1))
    assert "exact source" in call("article",path,fail=True)
    assert not agents()


def test_discovery_distinguishes_a_wording_hit_from_a_reviewed_match(panel, tmp_path):
    call, agents = panel
    published = json.loads((ROOT/"bench/public-evidence.json").read_bytes())
    entry = next(e for a in published["articles"] for e in a["entries"] if e["id"]=="F19")
    path = original(tmp_path)
    doc = json.loads(path.read_bytes())
    item = doc["candidates"][0] | dict(instruction="  " + entry["advice"].upper())
    doc["candidates"] = [item, item | dict(condition=entry["condition"]),
                         item | dict(match="F19"), item | dict(kind="command")]
    path.write_text(json.dumps(doc))
    result = call("article",path)
    first, same, confirmed, command = result["candidates"]
    assert "F19" in first["related"] and first["coverage"]["scope"]=="decisions-1"
    assert "check record F19" in same["disposition"] and not same["coverage"]
    assert confirmed["disposition"]=="reuse record F19" and not confirmed["coverage"]
    assert "separate protocol" in command["disposition"]
    assert result["cold_controls"][0]["for"] == [1]
    assert not agents() and not result["approved"] and SECRET not in json.dumps(result)


def test_a_quote_with_a_reviewed_effect_survives_a_nearby_unmatched_quote(panel, tmp_path):
    call, agents = panel
    path = original(tmp_path)
    doc = json.loads(path.read_bytes())
    first = doc["candidates"][0]
    del first["effect"]
    phrase = "codebase context is missing"
    first["instruction"] = "Ask about missing project context."
    doc.update(url="https://addyosmani.com/blog/ai-coding-workflow/", text=doc["text"]+" "+phrase,
               candidates=[first, first | dict(quote=phrase), first | dict(quote=phrase, effect="project-context")])
    path.write_text(json.dumps(doc))
    result = call("article",path)
    held, planned, repeated = result["candidates"]
    assert held["coverage"]["hold"]
    assert planned["coverage"]["scope"]=="context-1"
    assert repeated["disposition"]=="duplicate of 2"
    assert result["cold_controls"][0]["for"] == [2] and not agents()


def test_matching_words_do_not_merge_different_interventions_or_conditions(panel,tmp_path):
    call, agents = panel
    path = original(tmp_path)
    draft = json.loads(path.read_bytes())
    base = draft["candidates"][0]
    draft["candidates"] = [base, base | {"condition":"  AMBIGUOUS    REQUEST "},
                           base | {"condition":"different population"},
                           base | {"effect":"feature-decision"}, base | {"kind":"workflow"},
                           base | {"match":"F19"}]
    path.write_text(json.dumps(draft))
    report = call("article",path)
    rows = report["candidates"]
    assert rows[1]["disposition"] == "duplicate of 1"
    assert rows[1]["comparison"]==rows[0]["comparison"]!=rows[2]["comparison"]
    assert rows[0]["candidate"]==rows[2]["candidate"]
    assert rows[2]["coverage"] == rows[0]["coverage"] and rows[2]["coverage"]
    assert rows[3]["coverage"]["state"] == "control ceiling"
    assert "separate protocol" in rows[4]["disposition"] and "reuse record F19" in rows[5]["disposition"]
    assert report["cold_controls"][0]["for"] == [1,3]
    assert not agents() and "different population" not in json.dumps(report)


@pytest.mark.parametrize("flag", ["FAKE_REQUESTER_UNKNOWN","FAKE_OVERAGE"])
def test_lost_usage_or_limit_signal_locks_original_pool(panel,monkeypatch,flag,tmp_path):
    call, agents = panel
    monkeypatch.setenv("FAKE_INTERACTIVE","ask")
    monkeypatch.setenv(flag,"1")
    plan = call(*BASE,"--account")
    args = (*BASE,"--approve",plan["approval"],*ALLOW)
    error = call(*args,fail=True)
    limit = flag=="FAKE_OVERAGE"
    assert ("limit" if limit else "requester") in error
    report = call(*BASE,"--report")
    assert report["failed"]==1 and report["state"]=="locked" and not report["max_new_calls"]
    assert report["pool"]["unknown"]==int(not limit)
    before = agents()
    assert "receipts" in call(*args,fail=True) and len(before)==(1 if limit else 3)
    assert agents()==before
    path = tmp_path/"failed.json"
    call(*BASE,"--export",path)
    with monkeypatch.context() as m:
        m.setenv("BRIEFBENCH_HOME",str(tmp_path/"review"))
        review, = call("receive",path,"--save")["runs"]
        assert review["state"]=="locked" and review["pool"]==report["pool"] and review["failed"]==1
        assert review["results"][-1]["failure"]=="agent" and "error" not in review["results"][-1]
        assert "Matching imported" in call(*BASE,"--account",fail=True)
    assert agents()==before


def binary(cwd,home,*args,fail=False):
    """Real installed BriefBench entry point in another process. No host or execution flags."""
    from sysconfig import get_path
    assert not set(args) & {"--account","--approve"}
    executable = Path(get_path("scripts"))/("briefbench.exe" if os.name=="nt" else "briefbench")
    result = subprocess.run([str(executable),"bench",*map(str,args),"--json"], cwd=cwd,
        env=dict(os.environ,BRIEFBENCH_HOME=str(home),PYTHONUTF8="1"),capture_output=True,encoding="utf-8",timeout=90)
    if fail:
        assert result.returncode and "Traceback" not in result.stderr
        return result.stderr
    assert not result.returncode, result.stderr
    return json.loads(result.stdout)


def git(directory,*args):
    subprocess.run(["git","-c","user.name=fixture","-c","user.email=test@example.invalid",
                    "-c","commit.gpgsign=false",*args],cwd=directory,check=True,capture_output=True)


def altered(path,out,change):
    from briefbench.paired_session import digest
    packet = json.loads(path.read_bytes())
    change(packet)
    packet["sha256"] = digest([packet[k] for k in ("run","events","controls")])
    out.write_text(json.dumps(packet))
    return out


def test_article_round_trip_with_private_restart_and_fresh_clone(panel,tmp_path,monkeypatch):
    call, agents = panel
    home, inbox, repo, clone = log.data_dir(os.environ),tmp_path/"receiver",tmp_path/"outbox",tmp_path/"新 checkout"
    repo.mkdir()
    git(repo,"init","-q")
    path = original(tmp_path)
    treatment = ("article",path,"--pick",1)
    assert binary(repo,home,*treatment,"--plan")["state"]=="closed"
    plan = call(*BASE,"--account")
    control = call(*BASE,"--approve",plan["approval"],*ALLOW)
    assert control["state"]=="complete" and control["own"]["calls"]==8
    assert len(agents())==8
    base = repo/"a1.json"
    binary(repo,home,*BASE,"--export",base)
    with monkeypatch.context() as m:
        m.setenv("FAKE_ACCOUNT","changed@example.invalid")
        assert "another host" in call(*treatment,"--account",fail=True)
    monkeypatch.setenv("FAKE_INTERACTIVE","ask")
    first = call(*treatment,"--account","--limit",2)
    assert first["approval_scope"]["max_new_calls"]==11 and first["approval_scope"]["new_tokens"]==360000
    assert first["max_new_calls"]==41 and first["new_tokens"]==1440000 and first["historical_shared"]==control["own"]
    run = (*treatment,"--approve",first["approval"],"--limit",2,*ALLOW)
    assert "Verify original" in call(*run,fail=True)
    assert call(*run,"--reviewed")["state"]=="pending"
    part = repo/"part.json"
    info = binary(repo,home,*treatment,"--export",part)
    assert info["simulated"] and info["model_calls"]==0
    assert "replace" in binary(repo,home,*treatment,"--export",part,fail=True)
    assert not any(s in part.read_text() for s in (SECRET,ADVICE,"invites.json","eligibility rule","example.invalid",
                    "userprofile",str(tmp_path.name),"account","argv","ledger","request.json","total_cost_usd"))
    git(repo,"add","--","part.json","a1.json")
    git(repo,"commit","-qm","Synthetic receipts only")
    git(tmp_path,"clone","-q","--no-local",str(repo),str(clone))
    assert binary(clone,inbox,"receive","part.json")["disposition"]=="new" and not inbox.exists()
    assert binary(clone,inbox,"receive","part.json","--save")["disposition"]=="saved"
    saved = binary(clone,inbox,"receive","a1.json","--save")
    assert saved["distinct_usage"]["simulation"]["calls"]==len(agents())==12
    assert binary(clone,inbox,"receive","part.json","--save")["disposition"]=="duplicate"
    returned, = binary(clone,inbox,"article",path)["returned"]
    assert returned["sha256"]==info["sha256"] and returned["candidate"]==first["article"]["candidate"]
    record = json.loads(part.read_bytes())["events"][0]
    assert record["reviewed"] and record["assignment_limit"]==2
    assert binary(clone,inbox,"receive")["distinct_usage"]["development"]["calls"]==0
    with monkeypatch.context() as m:
        m.setenv("BRIEFBENCH_HOME",str(inbox))
        assert "Matching imported" in call(*BASE,"--account",fail=True)
        assert "approval" not in call(*treatment,"--account")
    changes = [lambda d:d["run"].update(email=SECRET),lambda d:d["events"][1].update(prompt=SECRET),
               lambda d:d["run"].update(version=SECRET),lambda d:d["run"].update(state="complete"),
               lambda d:next(e for e in d["events"] if "tokens" in e).update(tokens=55)]
    for change in changes:
        corrupt = altered(part,clone/"bad.json",change)
        assert SECRET not in binary(clone,inbox,"receive",corrupt,"--save",fail=True)
    swapped = altered(base,clone/"swapped.json",lambda d:d["run"].update(simulated=False))
    assert "conflict" in binary(clone,inbox,"receive",swapped,"--save",fail=True)
    conflict = altered(part,clone/"fork.json",lambda d:next(e for e in d["events"] if "tokens" in e).update(seconds=10.5))
    assert "conflict" in binary(clone,inbox,"receive",conflict,"--save",fail=True)
    with monkeypatch.context() as m:
        m.chdir(repo)
        resumed = call(*treatment,"--account")
        final = call(*treatment,"--approve",resumed["approval"],"--reviewed",*ALLOW)
    assert final["state"]=="complete" and final["model_calls"]==6 and final["own"]["calls"]==10
    assert final["brief"] == dict(action="simulation", adopted=False)
    assert all(SECRET not in c["prompt"] for c in agents())
    assert all(c["name"]=="claude" for c in agents())
    assert ADVICE not in agents()[10]["prompt"] and agents()[10]["role"]=="answerer"
    assert sum(ADVICE in c["prompt"] for c in agents())==8
    comparison = final["comparisons"]["advice vs A1"]
    assert comparison["counts"]["win"]==1 and comparison["applicable_wins"]==1
    binary(repo,home,*treatment,"--export","final.json")
    git(repo,"add","--","final.json")
    git(repo,"commit","-qm","Synthetic continuation")
    git(clone,"pull","-q","--ff-only")
    review = binary(clone,inbox,"receive","final.json","--save")
    assert review["disposition"]=="saved"
    latest, = (r for r in review["runs"] if r["study"]=="article")
    assert latest["run"]["simulated"] and latest["comparisons"]==final["comparisons"] and not latest["adopted"]
    assert latest["brief"] == final["brief"]
    assert latest["own"]==final["own"] and latest["historical_shared"]==control["own"]
    assert len(agents())==review["distinct_usage"]["simulation"]["calls"]==18
    assert binary(clone,inbox,"receive","part.json","--save")["disposition"]=="older"
    assert not (inbox/"bench"/"interactive").exists()

    # Exercise the preparer only on this synthetic control miss. The review inbox cannot supply live controls.
    monkeypatch.setenv("FAKE_ASKER","one")
    paired = ("screen","interactive",*HOST,"--limit",2)
    plan = call(*paired,"--account")
    assert "Verify pilot" in call(*paired,"--approve",plan["approval"],*ALLOW,fail=True)
    session = call(*paired,"--approve",plan["approval"],*ALLOW,"--reviewed")
    assert session["roles"]["preparer"]["calls"]==4 and session["roles"]["requester"]["calls"]>=1
    assert all(c["name"]=="claude" for c in agents())
    assert all(c["argv"][c["argv"].index("--tools")+1]=="Read" for c in agents() if c["role"]=="asker")
    assert call(*treatment,"--report")["comparisons"]==final["comparisons"]
    call("screen","interactive",*HOST,"--export",tmp_path/"paired.json")
    assert call("receive",tmp_path/"paired.json")["runs"][0]["historical_shared"]==control["own"]


def test_latency_only_calls_selected_host_and_independent_grader(panel,monkeypatch,tmp_path):
    """Instrument only the Linux grader. This is not an OS isolation test."""
    import runpy
    call, agents = panel
    original, checks = runpy.run_path, []

    def grade(code=None,*args):
        checks.append("preflight" if code is None else "measure")
        if code is None:
            return ["1"*64,"2"*64]
        assert b"def totals" in code
        return dict(median_ms=35,samples_ms=[35]*7,correct=True,fresh_lookup=True)

    def load(path,*args,**kw):
        module = original(path,*args,**kw)
        if Path(path).name=="inventory_latency.py":
            module.update(local_measure=grade,isolated_measure=lambda *a:pytest.fail("another host"))
        return module

    monkeypatch.setattr(runpy,"run_path",load)
    study = ("screen","R07",*HOST,"--limit",1)
    approved = call(*study,"--account")
    result = call(*study,"--approve",approved["approval"],*ALLOW)
    assert checks==["preflight","preflight","measure"]
    worker, = agents()
    cmd = worker["argv"]
    assert worker["name"]=="claude" and "--json-schema" not in cmd
    assert cmd[cmd.index("--tools")+1]=="Bash,Read,Edit,Write"
    settings = json.loads(cmd[cmd.index("--settings")+1])
    assert settings["permissions"]["allow"]==["Bash(python3 -B sample_preview.py desk)"]
    assert settings["sandbox"]["failIfUnavailable"] and not settings["sandbox"]["allowUnsandboxedCommands"]
    assert result["results"][0]["verification"]=="not measured"
    call(*study,"--export",tmp_path/"batch.json")
    review, = call("receive",tmp_path/"batch.json")["runs"]
    assert review["results"][0]["samples_ms"]==[35]*7 and review["simulated"]

def test_returned_coverage_lookup_is_explicit_and_never_execution(panel, tmp_path):
    call, agents = panel
    path = tmp_path / "coverage.csv"
    row = 'N24,setting,"one, two",example,gain'
    path.write_text("id,kind,advice_brief,canonical_comparison,disposition\n" + row)
    result = call("preview", "n24", "--history", "--coverage", path)
    assert result["target"] == "N24" and "Local development" in result["decision"]
    assert result["local_return"]["advice_brief"] == "one, two"
    assert result["model_calls"] == 0 and not result["approved"] and not agents()
    assert "read-only" in call("preview", "N24", "--coverage", path, fail=True)
    path.write_text(path.read_text() + "\n" + row)
    assert "exactly one" in call("preview", "N24", "--history", "--coverage", path, fail=True)


@pytest.mark.parametrize("header,extra", [(",disposition",",loss"), ("",",loss"), (",extra","")])
def test_coverage_rejects_ambiguous_or_shifted_columns(panel, tmp_path, header, extra):
    call, agents = panel
    path = tmp_path/"coverage.csv"
    path.write_text("id,kind,advice_brief,canonical_comparison,disposition"+header+"\n"
                    "N24,setting,example,study,gain"+extra+"\n")
    assert "valid local coverage" in call("preview","N24","--history","--coverage",path,fail=True)
    assert not agents()


SOURCE_CONDITION = "For research and analysis"
SOURCES = (*BASE, "--panel", "sources-1")
SIDE = ("--limit", 4)


def _sources_draft(tmp_path):
    data = json.loads((ROOT/"bench/article-coverage.json").read_bytes())
    instruction = quote = data["profiles"]["sources-1"]["instruction"]
    url, = [source for ref,source,_,_ in data["sources"] if ref=="Q09"]
    path = tmp_path/"sources-draft.json"
    path.write_text(json.dumps(dict(url=url, text=SECRET+" "+SOURCE_CONDITION+" "+quote+". This prevents unsupported conclusions.", candidates=[dict(
        kind="wording", quote=quote, instruction=instruction, condition=SOURCE_CONDITION,
        condition_origin="Explicit")])), encoding="utf-8")
    return path, instruction


def _sources_controls(call, agents):
    plan = call(*SOURCES, "--account", *SIDE)
    assert plan["approval_scope"]["max_new_calls"] == 4 and plan["approval_scope"]["new_tokens"] == 240000
    assert not agents()
    control = call(*SOURCES, "--approve", plan["approval"], *SIDE, *ALLOW)
    assert control["state"] == "complete" and control["own"]["calls"] == 4 and len(agents()) == 4
    return plan, control


def test_sources_arm_needs_improvement_on_the_original_question(panel, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_SOURCE_MISSES", "1")
    call, agents = panel
    monkeypatch.setenv("FAKE_INTERACTIVE", "sources")
    path, instruction = _sources_draft(tmp_path)
    article = ("article", path, "--pick", 1)
    closed = call(*article, "--plan")
    assert "sources-1" in closed["decision"] and closed["state"] == "closed"
    used, control = _sources_controls(call, agents)
    assert {r["case"]: r["resolved"] for r in control["results"]} == \
        {"pilot": False, "cohort": False, "visits": False, "followup": True}
    assert "Approval" in call(*article, "--approve", used["approval"], *SIDE, "--reviewed", *ALLOW, fail=True)
    assert len(agents()) == 4

    plan = call(*article, "--account", *SIDE)
    assert plan["approval_scope"]["max_new_calls"] == 4 and plan["approval_scope"]["new_tokens"] == 240000
    assert plan["historical_shared"] == control["own"]
    assert "reviewed" in call(*article, "--approve", plan["approval"], *SIDE, *ALLOW, fail=True)
    result = call(*article, "--approve", plan["approval"], *SIDE, "--reviewed", *ALLOW)
    assert result["state"] == "complete" and not result["brief"]["adopted"]
    contrast = result["comparisons"]["advice vs A1"]
    assert contrast["counts"] == {"win": 3, "both passed": 1}
    assert contrast["applicable_wins"] == contrast["required"] == 3 and contrast["provisional_signal"]
    assert contrast["signal"] is None and contrast["layers"]["advice"]=="calibrate blind source readings"
    assert not contrast["integrity_flags"]
    assert {k for k, v in result["roles"].items() if v["calls"]} == {"worker"}
    assert result["roles"]["worker"]["calls"] == 4

    calls = agents()
    assert len(calls) == 8
    for c in calls:
        args = c["argv"]
        assert args[args.index("--tools")+1] == "Read" and "--json-schema" not in args
        for word in (SECRET, "rubric", "evidence_grade", "condition_origin"):
            assert word not in c["prompt"]
    before, after = [c["prompt"] for c in calls[:4]], [c["prompt"] for c in calls[4:]]
    assert all(instruction not in p for p in before)
    for prompt in after:
        base, = [p for p in before if prompt.startswith(p) and prompt != p]
        assert prompt == base+"\n\n"+instruction

    assert call(*article, "--report")["comparisons"] == result["comparisons"]
    packet = tmp_path/"sources.json"
    call(*article, "--export", packet)
    for word in (SECRET, instruction, "tool_result"):
        assert word not in packet.read_text(encoding="utf-8")
    loaded = call("receive", packet, "--save")
    assert any(r["comparisons"] == result["comparisons"] for r in loaded["runs"])
    from test_user_entry import card
    assert card("Q09")["card"] == "search"  # A simulation never supplies a real result.
    def unresolved(data):
        next(e for e in data["events"] if e.get("resolved"))["correct"] = False
    assert call("receive", altered(packet, tmp_path/"invalid.json", unresolved), fail=True)

    pool = next((log.data_dir(os.environ)/"bench/interactive").glob("*.sources-1"))
    trace = next(p for p in pool.rglob("*.out") if b'"tool_result"' in p.read_bytes())
    trace.write_bytes(trace.read_bytes().replace(b'"is_error": false', b'"is_error": true', 1))
    assert call(*SOURCES, "--report", fail=True)
    assert call(*article, "--plan", fail=True)
    assert len(agents()) == 8


def test_ambiguous_prose_cannot_open_an_article_batch(panel,tmp_path,monkeypatch):
    call, agents = panel
    monkeypatch.setenv("FAKE_INTERACTIVE","sources")
    monkeypatch.setenv("FAKE_SOURCE_MISSES","ambiguous")
    path, _ = _sources_draft(tmp_path)
    _sources_controls(call, agents)
    plan = call("article",path,"--pick",1,"--plan")
    assert plan["state"]=="locked" and "review" in plan["decision"].lower() and len(agents())==4


def test_conflicting_answer_blocks_a_source_signal_in_recorded_receipts(panel,tmp_path,monkeypatch):
    call, agents = panel
    monkeypatch.setenv("FAKE_INTERACTIVE","sources")
    monkeypatch.setenv("FAKE_SOURCE_MISSES","1")
    monkeypatch.setenv("FAKE_SOURCE_CONFLICT","1")
    path, _ = _sources_draft(tmp_path)
    _sources_controls(call, agents)
    article = ("article",path,"--pick",1)
    plan = call(*article,"--account",*SIDE)
    result = call(*article,"--approve",plan["approval"],*SIDE,"--reviewed",*ALLOW)
    compare = result["comparisons"]["advice vs A1"]
    assert compare["diagnostic"]["counts"]=={"win":3,"both passed":1}
    assert compare["cases"]["followup"]=="loss" and not compare["signal"]
    assert compare["provisional_signal"] is False and compare["signal"] is None
    assert compare["layers"]["advice"]=="calibrate blind source readings"
    assert "review regression" in compare["layers"]["cautions"] and compare["integrity_flags"]==["followup"]
    packet = tmp_path/"contradiction.json"
    call(*article,"--export",packet)
    assert "customers left" not in packet.read_text(encoding="utf8")
    assert any(row["comparisons"]==result["comparisons"] for row in call("receive",packet,"--save")["runs"])
    def remove(data):
        next(e for e in data["events"] if e.get("source_status")=="fail").pop("source_status")
    assert call("receive",altered(packet,tmp_path/"missing-check.json",remove),fail=True)
    assert len(agents())==8


def test_sources_control_ceiling_never_starts_the_arm(panel, tmp_path, monkeypatch):
    call, agents = panel
    monkeypatch.setenv("FAKE_INTERACTIVE", "sources")
    path, _ = _sources_draft(tmp_path)
    _, control = _sources_controls(call, agents)
    assert all(r["correct"] and r["gap"] for r in control["results"])
    assert any(not r["linked"] for r in control["results"])
    held = call("article", path, "--pick", 1, "--account", *SIDE)
    assert held["state"] == "control ceiling" and "approval" not in held and not held["new_tokens"]
    assert len(agents()) == 4
