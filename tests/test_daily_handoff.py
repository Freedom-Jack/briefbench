"""Focused daily-handoff regressions: Finder metadata, unfrozen daily pairs and legacy reports. Offline, no agents."""
import hashlib
import io
import json
import os
import runpy
from pathlib import Path
from types import SimpleNamespace

import pytest

from briefbench import cli, log, maintenance, treatments
from test_article_exchange import ADVICE, ROOT, _growth_fixture

META = b"\0\0\0\1Bud1"
CONDITION = "the user omitted a choice"


def _put(path, kind):
    if kind == "dir":
        path.mkdir()
    elif kind == "link":
        try:
            path.symlink_to(path.parent/"SKILL.md" if (path.parent/"SKILL.md").exists() else path.parent/"openai.yaml")
        except OSError:
            pytest.skip("links unavailable")
    else:
        path.write_bytes(META)


def _drop(path):
    path.rmdir() if path.is_dir() and not path.is_symlink() else path.unlink()


@pytest.mark.parametrize("variant", ["faithful-edit", "faithful-daily"])
def test_daily_rules_rebase_on_the_review_candidate_without_inheriting_prior_evidence(agents, variant):
    screen = runpy.run_path(str(ROOT / "scripts" / "screen.py"))
    original = treatments.manual_files(ROOT / "skills" / "brief")
    rc = treatments.manual_files(ROOT / "variants" / variant / "brief")
    rule = f"Only when this condition holds ({CONDITION}), apply this advice. {ADVICE}"
    source = {"condition":CONDITION}
    old = screen["increment"](original, rule, source)
    new = screen["reapply"](original, old, rc, source)
    assert new == screen["increment"](rc, rule, source)
    assert new["SKILL.md"].count(rule.encode()) == 1
    assert rule.encode() + b"\n\n## Deliver and stop" in new["SKILL.md"]
    assert new[treatments.BRIEF_INTERFACE] == rc[treatments.BRIEF_INTERFACE]
    assert len({treatments.files_sha256(files) for files in (original, old, rc, new)}) == 4
    assert not screen["increment"](new, rule, source)
    assert not screen["increment"](rc, rule + " ## Deliver and stop", source)
    for suffix in (b"\n## Return the brief", b"\n## Deliver and stop"):
        assert not screen["increment"](rc | {"SKILL.md":rc["SKILL.md"] + suffix}, rule, source)
    assert not agents()


def test_linked_metadata_cannot_hide_a_second_package_entry(tmp_path):
    package = tmp_path/"standalone"
    assert treatments.keep_skill(package, {"SKILL.md": b"skill"}, True)
    try:
        (package/".DS_Store").hardlink_to(package/"SKILL.md")
    except OSError:
        pytest.skip("hard links unavailable")
    assert treatments.brief_files(package) == {}


def test_only_an_ordinary_metadata_file_is_ignored_and_never_copied(tmp_path):
    shipped = treatments.brief_files(ROOT/"skills/brief")
    standalone = {"SKILL.md": shipped["SKILL.md"]}
    assert treatments.BRIEF_INTERFACE in shipped
    package, single = tmp_path/"package", tmp_path/"single"
    assert treatments.keep_skill(package, shipped, True) and treatments.keep_skill(single, standalone, True)
    digest = treatments.folder_sha256(package)
    for folder in (package, package/"agents", single):
        _put(folder/".DS_Store", "file")
    assert treatments.brief_files(package) == shipped and treatments.brief_files(single) == standalone
    assert treatments.folder_sha256(package) == digest
    copy = tmp_path/"copy"
    assert treatments.keep_skill(copy, treatments.brief_files(package), True) and not list(copy.rglob(".DS_Store"))
    assert treatments.keep_skill(package, shipped, False) and (package/".DS_Store").read_bytes() == META
    for folder in (package, package/"agents", single):
        _drop(folder/".DS_Store")
        for name, kind in [(".DS_Store", "dir"), (".DS_Store", "link"), (".ds_store", "file"), ("._SKILL.md", "file"),
                           (".DS_Store.bak", "file")]:
            _put(folder/name, kind)
            assert treatments.brief_files(package if folder != single else single) == {}, (folder.name, name, kind)
            _drop(folder/name)
        _put(folder/".DS_Store", "file")
    assert treatments.brief_files(package) == shipped and treatments.brief_files(single) == standalone


def _daily(*extra, fails=False, text=False):
    out, err = io.StringIO(), io.StringIO()
    args = ["bench", "preview", "--daily", *extra]
    rc = cli.run(args if text else args + ["--json"], stdout=out, stderr=err)
    output = out.getvalue() + err.getvalue()
    assert str(Path.home()) not in output and "Local line" not in output
    if fails:
        assert rc and not out.getvalue()
        return err.getvalue()
    assert rc == 0, err.getvalue()
    if text:
        return out.getvalue()
    data = json.loads(out.getvalue())
    assert data["model_calls"] == 0 and not data["approved"]
    assert data["checkout_sha256"] == treatments.folder_sha256(ROOT/"skills/brief")
    return data


def test_daily_preview_never_breaks_a_conflict_by_alias_order(agents):
    home = log.data_dir(os.environ)
    prior = set(home.rglob("*"))
    shipped = treatments.brief_files(ROOT/"skills/brief")
    result = _daily()
    assert result["source"] == "checkout" and not result["installations"] and result["matches_checkout"]
    assert result["installation_sha256"] == {}
    assert result["treatment"] == "brief" and result["version"] == "1.1.0-rc.1.d1"
    assert "Use brief in the bench" in _daily(text=True)
    first, second = [Path(name).expanduser() for name in treatments.SKILL_DIRS]
    for folder, files in [(second, shipped), (first, {"SKILL.md": shipped["SKILL.md"]+b"\nLocal line.\n"})]:
        folder.parent.mkdir(parents=True)
        assert treatments.keep_skill(folder, files, True)
        result = _daily()
        if folder == second:
            assert result["source"] == "~/" + folder.relative_to(Path.home()).as_posix()
            assert result["sha256"] == treatments.parse("brief", os.environ, ROOT)["sha256"]
            assert result["treatment"] == "brief"
    assert result["installations"] == list(treatments.SKILL_DIRS) and result["matches_checkout"] is None
    locations = list(treatments.SKILL_DIRS)
    exact = _daily("--brief-dir", str(first))
    assert result["installation_sha256"] == dict(zip(locations, [exact["sha256"], result["checkout_sha256"]]))
    assert result["source"] == "conflict" and result["sha256"] is result["treatment"] is None
    assert result["next_action"] == "choose_brief" and "No selection" in _daily(text=True)
    assert exact["activation"] == "unknown" and exact["source"] == "specified"
    assert treatments.parse(f"skill:{first}", os.environ, ROOT)["sha256"] == exact["sha256"]
    with pytest.raises(treatments.ConfigError, match="differ"):
        treatments.parse("brief", os.environ, ROOT)
    with pytest.raises(treatments.ConfigError, match="differ"):
        treatments.daily_base(ROOT, os.environ)
    (first/"unexpected").write_text("Local line")
    assert _daily()["installation_sha256"][locations[0]] is None
    assert "supported manual package" in _daily("--brief-dir", str(first), fails=True)
    assert treatments.brief_files(second) == shipped and set(home.rglob("*")) == prior and not agents()


def test_incomplete_installation_does_not_fall_back_to_the_checkout(agents):
    alias = treatments.SKILL_DIRS[0]
    Path(alias).expanduser().mkdir(parents=True)
    result = _daily()
    assert result["source"] == "conflict" and result["installation_sha256"] == {alias: None}
    assert _daily("--brief-dir", str(ROOT/"skills/brief"))["matches_checkout"]
    assert not agents()


def test_daily_detects_same_version_with_different_bytes_or_bad_alternate(monkeypatch, agents):
    first, second = [Path(name).expanduser() for name in treatments.SKILL_DIRS]
    for folder in (first, second):
        folder.parent.mkdir(parents=True)
        assert treatments.keep_skill(folder, treatments.brief_files(ROOT/"skills/brief"), True)
    equal = _daily()
    assert set(equal["installation_sha256"].values()) == {equal["sha256"]}
    path = second/"SKILL.md"
    path.write_bytes(path.read_bytes()+b"Local line.\n")
    changed = _daily()
    assert equal["matches_checkout"] and changed["source"] == "conflict" and changed["sha256"] is None
    assert len(set(changed["installation_sha256"].values())) == 2
    assert "No selection" in _daily(text=True)
    path.write_bytes(b"Unsupported")
    assert _daily()["installation_sha256"][treatments.SKILL_DIRS[1]] is None
    assert "inspect package" in _daily(text=True)
    read = treatments.manual_files
    def denied(folder):
        if folder == second.resolve():
            raise PermissionError
        return read(folder)
    monkeypatch.setattr(treatments, "manual_files", denied)
    assert _daily()["installation_sha256"] == dict(zip(treatments.SKILL_DIRS, [equal["sha256"], None]))
    assert path.read_bytes() == b"Unsupported" and not agents()


@pytest.mark.parametrize("extra",[["--history"],["F01"],["--skill","."],["--against","original"],["--measure","score"]])
def test_daily_status_stays_separate_from_planning(extra):
    assert _daily(*extra, fails=True)


def test_metadata_keeps_shipped_installed_and_approved_selection(tmp_path):
    shipped = treatments.brief_files(ROOT/"skills/brief")
    root = tmp_path/"checkout"
    (root/"skills").mkdir(parents=True)
    assert treatments.keep_skill(root/"skills/brief", shipped, True)
    for folder in (root/"skills/brief", root/"skills/brief/agents"):
        _put(folder/".DS_Store", "file")
    assert treatments.daily_base(root, os.environ) == shipped
    installed = Path(os.environ["HOME"])/".agents/skills/brief"
    installed.parent.mkdir(parents=True)
    custom = shipped | {"SKILL.md": shipped["SKILL.md"] + b"\nLocal line.\n"}
    assert treatments.keep_skill(installed, custom, True)
    for folder in (installed, installed/"agents"):
        _put(folder/".DS_Store", "file")
    assert treatments.daily_base(root, os.environ) == custom
    assert treatments.parse("brief", os.environ, root)["sha256"] == treatments.files_sha256(custom)
    candidate = custom | {"SKILL.md": custom["SKILL.md"] + b"Approved line.\n"}
    key = treatments.files_sha256(candidate)
    proof = json.dumps(dict(candidate=key, growth=dict(daily=True), next="maintainer review",
                            studies=[dict(stage="test"), dict(stage="replication")])).encode()   # constructed evidence shape
    evidence = f"brief-evidence-{hashlib.sha256(proof).hexdigest()}.json"
    assert log.keep(log.prepare(os.environ).parent/evidence, proof, True)
    treatments.adopt_daily(root, os.environ, candidate, {"baseline": treatments.files_sha256(custom), "candidate": key}, evidence)
    active = log.data_dir(os.environ)/"brief"
    assert not list(active.rglob(".DS_Store"))
    for folder in (active, active/"agents"):
        _put(folder/".DS_Store", "file")
    assert treatments.daily_base(root, os.environ) == candidate == treatments.brief_files(active)
    assert treatments.parse("brief", os.environ, root)["sha256"] == key
    assert treatments.require_daily(root, os.environ, key) == candidate
    status = _daily()
    assert status["source"] == "private" and status["sha256"] == key and status["treatment"] == "brief"
    assert status["installation_sha256"] == {"~/.agents/skills/brief":treatments.files_sha256(custom)}
    assert "differs from daily" in _daily(text=True)
    assert not status["matches_checkout"]
    _drop(active/".DS_Store")
    _put(active/".DS_Store", "link")
    with pytest.raises(treatments.ConfigError, match="Daily Brief or its approval changed"):
        treatments.parse("brief", os.environ, root)
    assert "Daily Brief or its approval changed" in _daily(fails=True)
    assert (active/".DS_Store").is_symlink() and treatments.brief_files(installed) == custom


def test_first_response_route_uses_only_the_frozen_draft_and_starter(monkeypatch,agents,tmp_path):
    """Exercise both packages with synthetic replies. No rewrite is graded as evidence."""
    from briefbench import interactive, presets, runner
    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    launcher = runpy.run_path(str(ROOT/"scripts/paired_screen.py"))
    recipe = screen["read"](ROOT/"bench/paired-1.json")
    delivery = {c["id"]:c for c in recipe["delivery"]}
    cases = ("clear","constraint","eligibility","limits","cutoff","premise","translate","shorten")
    edits = {"translate":("clear","Translate the draft into Simplified Chinese.\n\n"),
             "shorten":("premise","Shorten the draft without changing its requirements.\n\n")}
    packages = [("variants/reference-0.2.1/brief","b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8"),
                ("variants/minimal-edit/brief","3968262bc9fff940880f17ea870faadbfbd8c38a745f903ff46d9a8a51464f3d")]
    monkeypatch.setenv("FAKE_PANEL","1")
    monkeypatch.setenv("FAKE_VERSION","2.1.332")
    for key in ("CLAUDE_CONFIG_DIR","CLAUDE_CODE_OAUTH_TOKEN"):
        monkeypatch.delenv(key,raising=False)
    agent = presets.AGENTS["claude-code"]
    exe = agent.find()
    assert exe and Path(exe).parent == tmp_path/"bin"
    recipe["worker"].update(agent=agent.name,model=agent.default_model)
    worker = launcher["worker_settings"](recipe,agent,exe,os.environ,interactive=True) | {"panel":"delivery"}
    study = interactive.Study("first-response-test",worker,10000,os.environ)
    study.home.mkdir(parents=True)
    study.freeze()
    factory = launcher["session_factory"](study,agent,exe,worker,os.environ)
    for path,digest in packages:
        skill = treatments.parse("skill:"+path,os.environ,ROOT)
        assert skill["sha256"] == digest == treatments.files_sha256(treatments.brief_files(ROOT/path))
        for slot in cases:
            source,prefix = edits.get(slot,(slot,""))
            case = delivery[source]
            task = screen["build"](ROOT,study.home,recipe,"delivery",case,None)
            scope = dict(pair=slot,side=digest[:8],attempt=1)
            gap = slot in ("eligibility","limits","cutoff")
            monkeypatch.setenv("FAKE_ASKER","one" if gap else "none" if prefix else "echo-draft")
            def capture(request):
                with factory(task,slot,scope["side"],purpose="preparer",schema=treatments.INTERVIEW_SCHEMA) as arm:
                    assert set(runner.git(arm.workspace,"ls-files").splitlines()) == set(case["files"])
                    with study.metered(scope,"preparer-1","preparer",{}) as receipt:
                        done,reply = arm.turn("questions",prefix+request)
                        assert done.code==0 and not reply.error
                        receipt.update(tokens=reply.tokens,usage=reply.usage,cost_usd=reply.cost_usd,model=reply.model)
                    arm.assert_planning_unchanged()
                    raw = treatments.reply_fields(reply.text,"questions","brief")
                    if slot in ("clear","constraint"):
                        assert raw["brief"].replace("\r\n","\n").removesuffix("\n") == case["prompt"].removesuffix("\n")
                return reply.text
            questions,brief = treatments.interview(skill,case["prompt"],[],capture)
            assert bool(questions)==gap and bool(brief)!=gap
            call = agents()[-1]
            assert call["role"] == "asker" and not call["keys"]
            assert call["prompt"] == prefix+treatments.INTERVIEW_REQUEST.format(
                skill=(ROOT/path/"SKILL.md").read_text().strip(),prompt=case["prompt"])
            argv = call["argv"]
            assert "--restricted" in argv and argv[argv.index("--tools")+1] == "Read"
            assert json.loads(argv[argv.index("--json-schema")+1]) == treatments.INTERVIEW_SCHEMA
    calls, turns = agents(), log.workflow_calls(study.records())
    assert len(calls) == len(turns) == 16
    assert len({c["cwd"] for c in calls}) == 16
    assert all(t["tokens"] > 0 and t["role"] == "preparer" for t in turns)
    assert [c["prompt"].rsplit("<prompt>\n",1)[1] for c in calls[:8]] == [
        c["prompt"].rsplit("<prompt>\n",1)[1] for c in calls[8:]]


def _report(screen, brief, capsys):
    capsys.readouterr()
    usage = dict(calls=0, known_tokens=0, unknown=0, seconds=None)
    result = dict(study="article", level="development", state="complete", decision="fixture", ceiling=1, pool=usage,
                  own=usage, next_reserve=0, brief=brief, comparisons={}, week_cap=None, sampled_at=None,
                  allowance=dict(weekly="unknown", five_hour="unknown", basis="fixture", windows={}), window_change={},
                  comparison="fixture", check="fixture", plan_tier=None, reading_source=None, turn_timeout_s=1,
                  worker=dict(agent="fixture", version=None, model="fixture", effort="medium", speed="standard"),
                  with_controls=0, historical_shared=dict(known_tokens=0), new_tokens=0, max_new_calls=0, pending=[],
                  estimate_basis="fixture", failed=0, interrupted=0, excluded=0)
    assert screen["render"](result, False) == 0
    return capsys.readouterr().out


@pytest.mark.parametrize("case", ["incompatible", "full", "duplicate", "legacy"])
def test_unfrozen_daily_pair_is_disclosed_and_legacy_stays_silent(monkeypatch, capsys, case):
    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    monkeypatch.setattr(maintenance, "ROOT", ROOT)
    monkeypatch.setattr(maintenance, "check", lambda env: [])
    base = treatments.daily_base(ROOT, os.environ)
    text = base["SKILL.md"].decode()
    rule = f"Only when this condition holds ({CONDITION}), apply this advice. {ADVICE}"
    daily = {"incompatible": {}, "legacy": None, "full": base | {"SKILL.md": (text + "\n" * (150 - len(text.splitlines()))).encode()},
             "duplicate": base | {"SKILL.md": text.replace("## Return the brief", rule + "\n\n## Return the brief").encode()}}[case]
    pool = log.data_dir(os.environ)/"bench/interactive"/("paired-1.article-" + "e"*32)
    pool.mkdir(parents=True)
    article = dict(kind="wording", candidate="e"*64, source="b"*64, evidence="c"*64)
    manifest, _ = _growth_fixture(screen, pool, article, treatments.folder_sha256(ROOT/"skills/brief"), [])
    args = SimpleNamespace(condition=CONDITION, instruction=ADVICE, approve="fixture")
    drafts = screen["brief_drafts"](ROOT, args, manifest, daily)
    manifest["growth_sha256"] = treatments.files_sha256(drafts["growth"])
    if case != "legacy":
        manifest["daily"] = screen["daily_pair"](drafts)
        assert manifest["daily"] is None
    (pool/"experiment.json").write_bytes(json.dumps(manifest).encode())
    reports = []
    for approve in ("fixture", None, None):
        result = dict(study="article", simulated=False, state="complete", article=article,
                      comparisons={"advice vs A1": {"signal": True}})
        screen["brief_followup"](result, (ROOT, pool, SimpleNamespace(**vars(args) | {"approve": approve}), manifest))
        reports.append((result["brief"], sorted(p.relative_to(pool) for p in pool.rglob("*"))))
    brief = reports[0][0]
    assert brief["action"] == "confirm" and reports[1] == reports[2] and reports[0][1] == reports[1][1]
    assert ADVICE not in json.dumps(brief)
    output = _report(screen, brief, capsys)
    assert "no-call preview" not in output and "skill:growth" in output
    if case == "legacy":
        assert "daily" not in brief and "Daily Brief" not in output
    else:
        assert brief["daily"] is None
        assert "Daily Brief · not frozen for this pool · only the research pair above is available" in output
