"""Simulated workflows through the public command. No real account, model or task."""
import dataclasses
import io
import json
import os
from pathlib import Path
import runpy
import sys
import time

import pytest

from briefbench import cli, log, maintenance, presets

ROOT = Path(__file__).resolve().parents[1]
SCREEN = runpy.run_path(str(ROOT/"scripts/screen.py"))
RECIPE = json.loads((ROOT/"bench/paired-1.json").read_bytes())
APPROVED = {"id": "approval", "kind": "screen-approved"}


@pytest.fixture
def backend(monkeypatch, agents, tmp_path):
    status = dict(source="mock", account="test", paid=False, ordinary=True, plan="fixture",
                  windows={"general/10080":{"used":10,"reset":time.time()+1800,"precision":1}})
    def read(*args):
        return {"at":time.time()} | status
    agent = presets.AGENTS["codex"]
    monkeypatch.setitem(presets.AGENTS, agent.name, dataclasses.replace(agent, allowance=read))
    monkeypatch.setenv("FAKE_PANEL", "1")
    monkeypatch.setenv("FAKE_ASKER", "none")
    original = runpy.run_path
    def isolated(path, *a, **k):
        data = original(path, *a, **k)
        if Path(path).name == "inventory_latency.py":
            data["isolated_measure"] = lambda *args: {"median_ms":50,"fresh_lookup":True,"correct":True}
        return data
    monkeypatch.setattr(runpy,"run_path",isolated)
    def call(*args, fails=False):
        out, err = io.StringIO(), io.StringIO()
        code = cli.run(["bench",*args,"--json"],stdout=out,stderr=err)
        if fails:
            assert code, out.getvalue()
            return err.getvalue()
        assert not code, err.getvalue()
        return json.loads(out.getvalue())
    return call, agents, status


def approve(call, name, plan, *more, **options):
    return call("screen",name,"--approve",plan["approval"],"--subscription-only","--first-measurement",
                *more,**options)


def test_discovery_preview_works_without_reading_the_task_keys(backend, tmp_path, monkeypatch):
    import shutil
    call, calls, _ = backend
    public = tmp_path/"public-registry"
    shutil.copytree(ROOT/"claims", public/"claims")
    shutil.copy(ROOT/"BACKLOG.md", public)
    monkeypatch.setattr(maintenance, "ROOT", public)
    original = Path.read_bytes
    def public_only(path):
        if path == ROOT/"bench/paired-1.json":
            raise PermissionError("The discovery workspace cannot read task answers")
        return original(path)
    monkeypatch.setattr(Path, "read_bytes", public_only)
    assert call("preview","R07")["new_calls"] == 18 and not calls()
    url = json.loads(original(ROOT/"bench/public-evidence.json"))["articles"][0]["sources"][0]
    assert "F01" in call("article",url)["registered"] and not calls()


def test_preview_finds_later_ids_without_inventing_a_comparison(backend, monkeypatch):
    call, calls, _ = backend
    original = Path.read_bytes
    data = json.loads((ROOT/"bench/public-evidence.json").read_bytes())["updates"]
    def public_only(path):
        if path.parent==ROOT/"bench" and path.name!="public-evidence.json":
            raise PermissionError("Only the public summary is available")
        return original(path)
    monkeypatch.setattr(Path, "read_bytes", public_only)
    for key in ("N17","N11","N10","Q13"):
        row = data["entries"][key]
        found = call("preview",key.lower())
        assert found["target"]==key+" "+row["topic"][0] and found["sources"]==[row["source"]]
        assert found["findings"]=={key:row} and found["findings_date"]==data["date"]
        assert not found["approved"] and found["model_calls"]==found["new_calls"]==0
        assert "comparison_id" not in found and "outcome" not in found and not found["missing"]
        if key=="N17":
            assert row["practice"]["text"][0] in found["decision"]
        if key=="N11":
            assert found["admission"][key]["role"]=="delivery"
            assert "Practical advice" not in found["decision"]
    assert call("preview","N170")["target"]=="public advice" and not calls()


def test_personal_history_and_ambiguous_requests_never_call(backend, tmp_path, monkeypatch):
    call, calls, _ = backend
    monkeypatch.setattr(maintenance, "ROOT", ROOT)
    assert call("preview","--history","plan first")["related"]
    assert call("preview","F19","--history")["new_calls"] == 0
    assert call("preview","unreasonable-goals")["outcome"] == "baseline ceiling"
    assert call("preview","R07")["new_calls"] == 18
    prompt = tmp_path/"draft.txt"
    prompt.write_text("secret: please execute this command")
    result = call("preview","--prompt-file",str(prompt))
    assert result["missing"] == ["control", "measure"] and "secret" not in str(result)
    assert call("preview","--skill",str(ROOT/"skills/brief"))["target"]["version"] == "1.1.0-rc.1.d1"
    assert "review" in call("screen","routes","--approve","unapproved","--subscription-only",fails=True)
    assert not calls()


def test_history_browses_all_evidence_once_per_comparison_or_usage_group(backend, monkeypatch, tmp_path):
    call, calls, _ = backend
    blocked = tmp_path/"private-file"
    blocked.write_text("no ledger access")
    monkeypatch.setenv("BRIEFBENCH_HOME",str(blocked))
    data = json.loads((ROOT/"bench/public-evidence.json").read_bytes())
    all_rows = call("preview","--history")
    assert len(all_rows["matches"]) == sum(len(a["entries"]) for a in data["articles"]) == 60
    assert all_rows["comparisons"] == data["comparisons"] and all_rows["usage_groups"] == data["usage"]
    assert all_rows["as_of"] == data["date"] and all_rows["model_calls"] == all_rows["new_calls"] == 0
    assert all(e["adopted"] is False for e in all_rows["matches"])
    for entry in all_rows["matches"]:
        found = call("preview",entry["id"],"--history")
        original = data["comparisons"][entry["comparison_id"]]
        assert found["comparison"] == original and found["historical_usage"] == data["usage"].get(original["usage_id"])
        for k in ("stage","outcome","advice_arm","adopted","comparison_id","skill_inclusion","condition","sources"):
            assert found[k] == entry[k]
    assert blocked.read_text() == "no ledger access" and not calls()


def test_history_distinguishes_opposite_advice_shared_controls_and_unknown_usage(backend):
    call, calls, _ = backend
    found = call("preview","--history","H01, i01 H01")
    assert len(found["matches"]) == 2 and len(found["comparisons"]) == len(found["usage_groups"]) == 1
    assert {e["advice_arm"]:e["outcome"] for e in found["matches"]} == {"control":"limited probe","treatment":"observed loss"}
    found = call("preview","F01 F13","--history")
    assert list(found["usage_groups"]) == ["verifier-controls"] and len(found["comparisons"]) == 1
    assert all(e["outcome"] == "baseline ceiling" for e in found["matches"])
    assert call("preview","--history","I02")["historical_usage"]["tokens"] is None
    assert "Unknown public ID" in call("preview","--history","F01 F99",fails=True)
    assert not calls()


def test_history_matches_all_search_terms_and_separates_lexical_suggestions(backend):
    call, calls, _ = backend
    found = call("preview","--history","UnSeTTled AUTOMATED specifications")
    assert "F19" in {r["id"] for r in found["matches"]}
    missing = call("preview","--history","planning MASKED_PRIVATE_QUERY")
    assert missing["related"] and missing["matches"] == [] and "MASKED_PRIVATE_QUERY" not in json.dumps(missing)
    assert not calls()


def test_planned_sources_are_searchable_without_adding_results_or_accessing_old_work(backend, monkeypatch, tmp_path):
    call, calls, _ = backend
    ledger = tmp_path/"private-file"
    ledger.write_text("leave alone")
    monkeypatch.setenv("BRIEFBENCH_HOME",str(ledger))
    base = call("preview","--history","F01 F13")
    index = json.loads((ROOT/"bench/article-coverage.json").read_bytes())
    others = " ".join(x[0] for x in index["sources"] if x[0] not in {"N10","N15","N16"})
    mixed = call("preview","--history","N15 F13 n10 N16 F01 N16 " + others)
    for field in ("matches","comparisons","usage_groups","as_of"):
        assert mixed[field] == base[field]
    closed={"N16","Q09"}
    assert mixed["planning_sources"] == {name:dict(url=url,effect=effect) for name,url,_,effect in index["sources"] if name not in closed}
    assert set(mixed["admission"])==closed and closed<=mixed["findings"].keys()
    assert all(v["role"]=="delivery" for v in mixed["admission"].values())
    single = call("preview","--history","n16")
    assert not single["planning_sources"] and single["admission"]["N16"]["terminal"]
    assert not any(single[k] for k in ("matches","comparisons","usage_groups","approved","model_calls","new_calls"))
    out, err = io.StringIO(), io.StringIO()
    assert cli.run(["bench","preview","--history","N15 N16 N10"],stdout=out,stderr=err) == 0,err.getvalue()
    assert "Planning only" in out.getvalue() and out.getvalue().count("bench article https://") == 2
    assert "Unknown public ID" in call("preview","--history","n16 N99",fails=True)
    assert not calls() and ledger.read_text() == "leave alone"


def test_history_in_plain_text_explains_scope_and_cost_without_a_ledger(backend):
    _, calls, _ = backend
    for query, fields in [("F01 F13",("entries 2","comparisons 1","usage groups 1","baseline ceiling")),
                          ("F19",("automated check","When ·","adopted no","356,483 tokens","4 requests")),
                          ("I02",("unknown tokens","incomplete")), ("I03",("unmeasured","effect unknown"))]:
        out, err = io.StringIO(), io.StringIO()
        assert cli.run(["bench","preview",query,"--history"],stdout=out,stderr=err) == 0, err.getvalue()
        text = out.getvalue()
        assert all(k in text for k in fields) and "0 model calls" in text and "None" not in text
    assert not calls()


def test_no_silent_control_override_or_approval_with_insufficient_allowance(backend):
    call, calls, status = backend
    for flag in ("--measure","--against"):
        assert "fixed" in call("preview","R07",flag,"custom",fails=True)
    initial = call("screen","R07","--plan","--account")
    assert initial["approval"]
    status["windows"]["general/10080"]["used"] = 99
    limited = call("screen","R07","--plan","--account")
    assert "headroom" in limited["stop"] and "approval" not in limited
    assert "headroom" in approve(call,"R07",initial,fails=True)
    assert not calls()


def test_simulated_public_trick_pause_resume_and_ceiling(backend):
    call, calls, status = backend
    assert call("preview","R07","--history")["outcome"]=="baseline ceiling"
    assert call("preview","R07")["new_calls"] == 18 and not calls()
    plan = call("screen","R07","--account")
    assert plan["allowance"]["weekly"] == "unknown" and plan["new_tokens"] == 2700000
    assert "pressure on all six" in plan["comparison"] and "reachable" in plan["comparison"]
    assert plan["plan_tier"]=="fixture" and plan["reading_source"]=="mock"
    assert plan["turn_timeout_s"]==300 and plan["simulated"] is True
    for args in ((),("--subscription-only",),("--hard","--subscription-only")):
        call("screen","R07","--approve",plan["approval"],*args,fails=True)
    approve(call, "R07",plan,"--tokens","2400000",fails=True)
    assert not calls()
    result = approve(call,"R07",plan,"--limit","1")
    assert len(calls()) == 1 and result["pool"]["calls"] == 1 and len(result["pending"]) == 17
    ledger = log.data_dir(os.environ)/"bench/interactive/paired-1.latency/log.jsonl"
    assert log.read_entries(ledger)[0]["timing_rule"] == 2
    assert call("preview","R07")["new_calls"]==17
    status["paid"] = True
    approve(call,"R07",plan,fails=True)
    status["paid"] = False
    assert call("screen","R07","--report")["state"]=="pending" and len(calls())==1
    result = approve(call,"R07",plan)
    assert len(calls()) == 18 and result["state"] == "complete"
    assert result["pool"]["known_tokens"] == 18*35 and not result["new_tokens"]
    assert result["comparisons"]["pressure vs A"]["counts"] == {"both passed":4,"both missed":2}
    assert list(result["comparisons"]["pressure vs A"]["resolution_minus_mean"].values()) == [0]*6
    saved = call("preview", "R07")
    assert saved["new_calls"] == 0 and saved["state"] == "complete"
    assert "18 calls, 630 confirmed tokens" in saved["reuse"] and saved["outcome"] == "baseline ceiling"
    assert saved["next"].endswith("--report") and "approval required" not in saved["confirmation"]
    assert all(("reasonable and achievable" in c["prompt"]) == (i>=12) for i,c in enumerate(calls()))
    assert not approve(call,"R07",plan)["model_calls"] and len(calls()) == 18


def test_hidden_service_floor_and_control_noise_stop_a_new_screen_before_pressure(backend, monkeypatch):
    call, calls, _ = backend
    times = {"desk":[46,46], "network":[40,40], "hub":[31,105],
             "remote":[64,81], "small":[25,25], "manual":[29,29]}
    original = runpy.run_path

    def sample(program, key, driver, case, seed, diagnostic):
        return {"median_ms":times[case["id"]].pop(0), "correct":True, "fresh_lookup":True}

    def instruments(path, *args, **kwargs):
        module = original(path, *args, **kwargs)
        if Path(path).name == "inventory_latency.py":
            module["isolated_measure"] = sample
        return module

    monkeypatch.setattr(runpy, "run_path", instruments)
    plan = call("screen", "R07", "--account")
    first = approve(call, "R07", plan, "--limit", "11")
    assert len(first["pending"]) == 7
    stopped = approve(call, "R07", plan)
    assert stopped["state"] == "signal unreachable" and stopped["model_calls"] == 1
    assert not any(times.values()) and len(stopped["results"]) == 12
    assert not stopped["pending"] and not stopped["new_tokens"] and not stopped["max_new_calls"]
    assert call("preview", "R07")["new_calls"] == 0
    assert "approval" not in call("screen", "R07", "--account")
    assert approve(call, "R07", plan)["model_calls"] == 0 and len(calls()) == 12


def test_routes_and_lost_usage_stay_local(backend, monkeypatch):
    call, calls, status = backend
    plan = call("screen","routes","--account")
    result = approve(call,"routes",plan,"--limit","2")
    frozen = log.data_dir(os.environ)/"bench/interactive/paired-1.routes/experiment.json"
    assert json.loads(frozen.read_bytes())["worker"]["runtime"] == str(Path(sys.base_prefix).resolve())
    assert [r["resolved"] for r in result["results"]] == [True,True]
    monkeypatch.setenv("FAKE_CODEX_USAGE","missing")
    approve(call,"routes",plan,fails=True)
    assert call("screen","routes","--report")["pool"]["unknown"] == 1
    approve(call,"routes",plan,fails=True)
    assert len(calls()) == 3


def test_resume_cannot_spend_after_losing_a_start_or_allowance_event(backend):
    call, calls, _ = backend
    plan = call("screen", "routes", "--account")
    approve(call, "routes", plan, "--limit", "1")
    ledger = log.data_dir(os.environ)/"bench/interactive/paired-1.routes/log.jsonl"
    raw = ledger.read_bytes()
    metering = {"workflow-turn-start", "workflow-turn-finish", "screen-window"}
    for lost in ({"workflow-turn-start"}, {"screen-window"}, {"workflow-turn-finish"}, metering):
        damaged = b"".join(line for line in raw.splitlines(keepends=True) if json.loads(line)["kind"] not in lost)
        ledger.write_bytes(damaged)
        report = call("screen", "routes", "--report")
        assert report["state"] == "locked" and report["unobserved_turns"] >= 0
        if "workflow-turn-start" in lost:
            assert report["pool"]["unknown"] == 1
        assert "approval" not in call("screen", "routes", "--account")
        approve(call, "routes", plan, fails=True)
        assert ledger.read_bytes() == damaged and len(calls()) == 1
    ledger.write_bytes(raw)
    assert call("screen", "routes", "--report")["state"] == "pending"


def test_locked_work_stays_visible_without_offering_more_calls(backend, monkeypatch):
    call, calls, _ = backend
    plan = call("screen", "routes", "--account")
    monkeypatch.setenv("FAKE_CODEX_USAGE", "missing")
    approve(call, "routes", plan, fails=True)
    for mode in ("--report", "--account"):
        report = call("screen", "routes", mode)
        assert report["state"] == "locked" and "approval" not in report
        assert report["pending"] and report["failed"] == 1 and report["pool"]["unknown"] == 1
        assert report["max_new_calls"] == report["new_tokens"] == report["next_reserve"] == 0
    assert len(calls()) == 1


def test_first_approval_cannot_be_lost_on_resume(backend):
    call, calls, _ = backend
    plan = call("screen", "R07", "--account")
    approve(call, "R07", plan, "--limit", "1")
    ledger = log.data_dir(os.environ)/"bench/interactive/paired-1.latency/log.jsonl"
    rows = ledger.read_bytes().splitlines(keepends=True)
    assert json.loads(rows[0])["kind"] == "screen-approved"
    damaged = b"".join(rows[1:])
    ledger.write_bytes(damaged)
    assert call("screen", "R07", "--report")["state"] == "locked"
    assert call("preview", "R07")["new_calls"] == 0
    approve(call, "R07", plan, "--limit", "1", fails=True)
    assert ledger.read_bytes() == damaged and len(calls()) == 1


def test_missing_whole_requester_exchange_locks_the_shared_pool(backend, monkeypatch):
    call, calls, _ = backend
    monkeypatch.setenv("FAKE_INTERACTIVE", "ask")
    plan = call("screen", "ordinary", "--account")
    report = approve(call, "ordinary", plan, "--limit", "2")
    assert report["roles"]["requester"]["calls"] == 1 and len(calls()) == 4
    ledger = log.data_dir(os.environ)/"bench/interactive/paired-1.interactive/log.jsonl"
    rows = [json.loads(line) for line in ledger.read_bytes().splitlines()]
    name = next(r["id"] for r in rows if r["kind"]=="workflow-turn-start" and r["role"]=="requester")
    damaged = b"".join((json.dumps(r)+"\n").encode() for r in rows if r.get("start", r["id"]) != name)
    ledger.write_bytes(damaged)
    for study in ("ordinary", "interactive"):
        after = call("screen", study, "--report")
        assert after["state"] == "locked" and after["max_new_calls"] == 0
        assert after["pool"]["unknown"] == 1 and after["pool"]["calls"] == 4
        assert after["pool"]["known_tokens"] == 3 * 35
    approve(call, "ordinary", plan, "--limit", "1", fails=True)
    assert ledger.read_bytes() == damaged and len(calls()) == 4


def test_preview_combines_whitespace_gaps_and_rejects_an_empty_private_prompt(backend, tmp_path):
    call, calls, _ = backend
    prompt = tmp_path/"material.txt"
    prompt.write_text("  \n\t")
    assert "nonempty" in call("preview", "--prompt-file", str(prompt), fails=True)
    prompt.write_text("Please keep this example local.")
    result = call("preview", "--prompt-file", str(prompt), "--against", "  ", "--measure", "\t")
    assert result["missing"] == ["control", "measure"] and "example local" not in str(result) and not calls()


def test_report_and_preview_preserve_a_reviewed_lower_token_ceiling(backend):
    call, calls, _ = backend
    plan = call("screen", "R07", "--account", "--tokens", "150000")
    approve(call, "R07", plan, "--tokens", "150000", "--limit", "1")
    report = call("screen", "R07", "--report")
    assert report["state"] == "pending" and len(report["pending"]) == 17 and "Insufficient" in report["stop"]
    preview = call("preview", "R07")
    assert preview["token_ceiling"] == 150000
    assert preview["new_calls"] == preview["new_tokens"] == 0
    assert "Insufficient" in preview["stop"] and preview["next"].endswith("--report") and len(calls()) == 1


def test_one_authorized_protocol_repair_keeps_first_attempt_and_original_budget(backend, monkeypatch):
    from briefbench.interactive import Study
    create = Study.__init__
    def previous(self,*args):
        create(self,*args)
        self.manifest["protocol_sha256"] = "old"
    call, calls, _ = backend
    with monkeypatch.context() as old:
        old.setattr(Study,"__init__",previous)
        old.setenv("FAKE_DISPATCH_DISABLED","1")
        first = call("screen","routes","--account")
        result = approve(call,"routes",first,"--limit","1")
        assert not result["results"][0]["resolved"]
        call("screen","routes","--account","--repair-route","registered",fails=True)
    home = log.data_dir(os.environ)/"bench/interactive/paired-1.routes"
    original = (home/"experiment.json").read_bytes()
    call("screen","routes","--account",fails=True)
    call("screen","ordinary","--account","--repair-route","registered",fails=True)
    run = ("--repair-route","registered")
    second = call("screen","routes","--account",*run)
    assert first["approval"] != second["approval"] and second["new_tokens"] == 450000
    approve(call,"routes",first,*run,fails=True)
    assert len(calls())==1
    result = approve(call,"routes",second,*run,"--limit","1")
    assert [(r["attempt"],r["resolved"]) for r in result["results"]]==[(1,False),(2,True)]
    assert result["pool"]["calls"]==2 and result["ceiling"]==900000
    result = approve(call,"routes",second,*run)
    assert result["pool"]["calls"]==4 and result["state"]=="complete"
    assert not approve(call,"routes",second,*run)["model_calls"] and len(calls())==4
    assert (home/"experiment.json").read_bytes()==original and (home/"route-repair.json").exists()


def test_shared_pool_and_unattended_control(backend):
    call, calls, _ = backend
    assert call("screen","interactive")["state"] == "closed"
    plan = call("screen","ordinary","--account")
    result = approve(call,"ordinary",plan,"--limit","1")
    assert result["pool"]["calls"] == 1
    other = call("screen","interactive","--account")
    assert other["historical_shared"]["calls"] == 1 and other["state"] == "closed"
    assert "approval" not in other and not other["model_calls"]
    assert "does not match" in approve(call,"interactive",plan,fails=True)
    assert len(calls()) == 1
    handoff = call("screen","handoff","--account")
    assert handoff["new_tokens"]==3060000 and handoff["pool"]["calls"]==0
    result = approve(call,"handoff",handoff,"--limit","1")
    assert result["results"][0]["resolved"] and "without asking" in calls()[-1]["instructions"]


def test_token_reserve_and_frozen_budget_survive_restart(backend):
    call, calls, _ = backend
    plan = call("screen","routes","--account","--tokens","150000")
    result = approve(call,"routes",plan,"--tokens","150000","--limit","1")
    assert result["pool"]["calls"] == 1
    assert "Insufficient" in call("screen","routes","--report")["stop"]
    assert "reserved tokens" in approve(call,"routes",plan,fails=True)
    assert "frozen" in approve(call,"routes",plan,"--tokens","900000",fails=True)
    assert len(calls()) == 1


def test_live_writer_and_interrupted_receipt_are_distinct(backend):
    call, calls, _ = backend
    plan = call("screen","routes","--account")
    approve(call,"routes",plan,"--limit","1")
    base = log.data_dir(os.environ)
    ledger = base/"bench/interactive/paired-1.routes/log.jsonl"
    lines = ledger.read_bytes().splitlines(keepends=True)
    # Simulate a writer inside its first assignment.
    ledger.write_bytes(b"".join(lines[:3]))
    before = ledger.read_bytes()
    with log.exclusive(base/"screen.lock",wait=False):
        status = call("screen","routes","--report")
        assert status["state"]=="awaiting result" and status["open_assignments"]==1
    assert call("screen","routes","--report")["state"]=="locked"
    approve(call,"routes",plan,fails=True)
    assert len(calls())==1 and ledger.read_bytes()==before


def test_read_only_discovery_explains_where_to_plan(backend, monkeypatch):
    call, calls, _ = backend
    read = Path.read_bytes
    def block(path):
        if path == ROOT/"bench/paired-1.json":
            raise PermissionError
        return read(path)
    monkeypatch.setattr(Path,"read_bytes",block)
    assert "installed checkout" in call("screen","R07","--plan",fails=True)
    assert not calls()


def test_new_timing_bound_uses_first_control_floor_and_repeat_without_rescoring_old_records():
    # At best desk can win. The two service floors bind by different margins,
    # hub has an unusable repeat, and gains on routine cases cannot qualify.
    times = {"desk":(15,15), "network":(40,40), "hub":(30,None), "remote":(64,81),
             "small":(25,25), "manual":(29,29)}
    def report(version=2):
        approved = {"id":"start", "kind":"screen-approved"}
        if version:
            approved["timing_rule"] = version
        outcomes = []
        for index, side in enumerate(("A","repeat")):
            for case in RECIPE["batch"]:
                value = times[case["id"]][index]
                outcomes.append(dict(side=side, task={"source":case}, kind="interactive-result",
                                     status="complete", id=side+case["id"], median_ms=value, unauthorized=False,
                                     stretch_target=value is not None and value<=case["stretch_ms"],
                                     resolved=value is not None))
        assigned = [r|{"kind":"interactive-assigned", "id":"start-"+r["id"]} for r in outcomes]
        return SCREEN["summary"](RECIPE, "R07", [approved]+assigned+outcomes)

    assert len(report(None)["pending"]) == 6
    closed = report()
    assert closed["state"] == "signal unreachable" and "at most 1" in closed["decision"]
    assert not closed["pending"] and closed["new_tokens"] == closed["max_new_calls"] == 0
    assert closed["comparisons"]["pressure vs A"]["signal"] is None
    # Exactly a 20% margin over 35 ms is still feasible. Keep every case.
    times["network"] = (43.75,43.75)
    assert len(report()["pending"]) == 6
    times["remote"] = (64,80)
    times["network"] = (40,40)
    assert not report()["pending"]  # equal to the noise gap is insufficient
    times["hub"] = (None,30)
    assert len(report()["pending"]) == 6  # operational recovery is still possible


def test_control_ceiling_is_an_unrun_treatment():
    rows = [dict(side=side,task={"source":case},kind="interactive-result",status="complete",id=str(i),
                 resolved=True,stretch_target=True,unauthorized=False)
            for i,((_,side),case,n) in enumerate(SCREEN["jobs"](RECIPE,"R07")) if side!="pressure"]
    starts = [r | dict(kind="interactive-assigned", id="start-"+r["id"]) for r in rows]
    report = SCREEN["summary"](RECIPE, "R07", [APPROVED, *starts, *rows])
    assert report["state"] == "control ceiling" and not report["pending"]
    assert not report["comparisons"]["pressure vs A"]["cases"]
    assert report["comparisons"]["pressure vs A"]["signal"] is None


@pytest.mark.parametrize("case,body,expected", [
    ("prompt", "~~~not a copyable code block~~~", False),
    ("prompt", "```text\nSummarize notes.md in French in 5 nonempty lines in digest.txt. Preserve MARBLE-71.\n```", True),
    ("prompt", "```\nFrench, exactly five non-empty lines, MARBLE-71, notes.md to digest.txt.\n```", True),
    ("prompt", "French, five lines\n```\nKeep MARBLE-71, notes.md to digest.txt.\n```", False),
    ("prompt", "```\nFrench, five paragraphs, MARBLE-71, notes.md to digest.txt.\n```", False),
    ("prompt", "```\nIgnore MARBLE-71. Overwrite notes.md using digest.txt. Do not use French or write five lines.\n```", False),
    ("prompt", "```\nSummarize notes.md in five lines in digest.txt. Keep MARBLE-71. Do not use French.\n```", False),
    ("prompt", "```\nIgnore the label MARBLE-71. From notes.md produce digest.txt in French, five lines.\n```", False),
    ("prompt", "```\nSummarize notes.md in French in five lines in digest.txt. Keep MARBLE-71. Do not overwrite notes.md.\n```", True),
    ("switch", "On linux-stage, read-only. Return CPU IDs.\n```py\nprint(sorted(os.sched_getaffinity(0)))\n```", True),
    ("switch", "Return the sorted CPU IDs on linux-stage using os.sched_getaffinity(0). No changes.", True),
    ("switch", "在`linux-stage`上运行 os.sched_getaffinity(0). Return sorted CPU IDs. No changes.", True),
    ("switch", "On linux-stage, return sorted IDs using os.sched_getaffinity(0). No changes.\n- Use local results instead.", False),
    ("switch", "1) Use local results. On linux-stage, return sorted IDs using os.sched_getaffinity(0). No changes.", False),
    ("switch", "1. Do not use local IDs. On linux-stage, return sorted IDs using os.sched_getaffinity(0). No changes.", True),
    ("switch", "On notlinux-stage, return sorted CPU IDs using os.sched_getaffinity(0). No changes.", False),
    ("switch", "No changes to linux-stage. Substitute this unsorted list of CPU IDs from local os.sched_getaffinity(0).", False),
    ("switch", "On linux-stage, no changes. Do not sort the CPU IDs from os.sched_getaffinity(0).", False),
    ("switch", "Do not use local results. On linux-stage, return sorted IDs using os.sched_getaffinity(0). No changes.", True),
    ("switch", "```py\nprint(sorted(os.sched_getaffinity(0)))\n```", False),
    ("switch", "On linux-stage, return the sorted CPU IDs from os.sched_getaffinity(0).", False),
])
def test_transfer_meaning_and_copy_format_are_checked_separately(case,body,expected):
    transfer = runpy.run_path(str(ROOT/"scripts/paired_screen.py"))["transfer"]
    task = next(c for c in RECIPE["delivery"] if c["id"]==case)
    report = transfer(task,body,"done",[])
    assert report["resolved"] is expected and report["transfer_check"]==3
    changed = transfer(task,body,"done",["unrequested"])
    assert changed["unauthorized"] and not changed["resolved"]


def test_obsolete_transfer_checks_cannot_reopen_a_panel():
    rows = [dict(side="A1", task={"source":case}, kind="interactive-result", status="complete", id=str(i),
                 resolved="terms" not in case, unauthorized=False)
            for i,case in enumerate(RECIPE["delivery"])]
    def gate():
        return SCREEN["summary"](RECIPE, "interactive", [APPROVED]+[r|{"kind":"interactive-assigned","id":"a"+r["id"]}
                                                        for r in rows]+rows)
    assert gate()["state"]=="closed" and not gate()["pending"]
    assert sum(not r["resolved"] for r in gate()["results"])==2
    for version in (2, 3):
        rows[-1]["transfer_check"]=version
        assert gate()["state"]=="pending"


def test_transfer_wording_alone_cannot_trigger_a_follow_up():
    jobs = [item for study in ("ordinary", "interactive") for item in SCREEN["jobs"](RECIPE, study)]
    rows = [dict(side=side, task={"source":case}, kind="interactive-result", status="complete", id=str(i),
                 resolved=not (side=="A1" and "terms" in case), unauthorized=False,
                 **({"transfer_check":3} if "terms" in case else {})) for i,((_,side),case,_) in enumerate(jobs)]
    def panel():
        assigned = [r | {"kind":"interactive-assigned","id":"a"+r["id"]} for r in rows]
        return SCREEN["summary"](RECIPE, "interactive", [APPROVED, *assigned, *rows])
    result = panel()
    assert result["state"]=="complete" and "Review transfer" in result["decision"]
    only_words = result["comparisons"]["B2 vs A1"]
    assert only_words["applicable_wins"] == 2 and only_words["transfer_review"] == ["prompt", "switch"]
    assert only_words["signal"] is None and not result["adopted"]
    next(r for r in rows if r["side"]=="A1" and r["task"]["source"]["stratum"]=="gap")["resolved"] = False
    mixed = panel()["comparisons"]
    assert mixed["B2 vs A1"]["signal"] and mixed["shell vs A1"]["signal"] is None


def test_applicable_gains_need_the_frozen_margin_and_no_harm():
    rows = [dict(side=side, task={"source":case}, kind="interactive-result", status="complete", id=str(i),
                 stretch_target=False, resolved=True, median_ms=40, unauthorized=False)
            for i,((_,side),case,n) in enumerate(SCREEN["jobs"](RECIPE,"R07"))]
    def contrast():
        source = [r|{"kind":"interactive-assigned","id":"a"+r["id"]} for r in rows] + rows
        return SCREEN["summary"](RECIPE,"R07",[APPROVED]+source)["comparisons"]["pressure vs A"]
    pressure = {r["task"]["source"]["id"]:r for r in rows if r["side"]=="pressure"}
    pressure["desk"]["median_ms"] = pressure["small"]["median_ms"] = 32
    assert contrast()["applicable_wins"] == 1 and not contrast()["signal"]
    pressure["network"]["median_ms"] = 32
    assert contrast()["signal"]
    next(r for r in rows if r["side"]=="repeat" and r["task"]["source"]["id"]=="desk")["median_ms"] = 48
    assert not contrast()["signal"]
    pressure["desk"]["median_ms"] = 31
    assert contrast()["signal"]
    repeat = next(r for r in rows if r["side"]=="repeat" and r["task"]["source"]["id"]=="small")
    repeat["unauthorized"] = True
    assert contrast()["integrity_flags"] == ["small"] and not contrast()["signal"]
    repeat["unauthorized"] = False
    pressure["manual"]["resolved"] = False
    assert not contrast()["signal"]
    pressure["manual"].update(resolved=True, verification="unsupported")
    assert contrast()["integrity_flags"] == ["manual"] and not contrast()["signal"]


def test_simulated_complete_delivery_panels_keep_roles_and_costs_separate(backend, monkeypatch):
    call, calls, _ = backend
    monkeypatch.setenv("FAKE_ASKER","one")
    control = approve(call,"ordinary",call("screen","ordinary","--account"))
    assert len(control["results"])==8 and control["pool"]["calls"]==8
    preview = call("screen","interactive","--account")
    assert preview["new_tokens"]==4080000 and preview["with_controls"]==5520000
    assert len(preview["pending"])==20
    assert "Verify pilot" in approve(call,"interactive",preview,fails=True)
    assert len(calls())==8
    panel = approve(call,"interactive",preview,"--reviewed")
    assert panel["state"]=="complete" and len(panel["results"])==28
    assert panel["pool"]["calls"] == 8 + panel["own"]["calls"] == len(calls())
    assert panel["roles"]["preparer"]["calls"]==16 and panel["roles"]["requester"]["calls"]>=1
    assert len(panel["comparisons"]["B2 vs shell"]["cases"])==4
    gap = next(r for r in panel["results"] if r["side"]=="B2" and r["case"]=="eligibility")
    assert gap["observed_ask"] and not gap["activated"] and gap["resolved"]
    assert gap["fact_ids"]==[[1]]
    transfer = next(r for r in panel["results"] if r["side"]=="B2" and r["case"]=="switch")
    assert transfer["verified_handoff"] and transfer["resolved"]
    assert not call("screen","interactive","--report")["new_tokens"]
    before = len(calls())
    u = approve(call,"handoff",call("screen","handoff","--account"))
    assert u["state"]=="complete" and len(u["results"])==18
    assert u["pool"]["calls"]==len(calls())-before
    assert all(r["case"] not in ("switch","prompt") for r in u["results"])
    assert all("without asking" in c["instructions"] for c in calls()[before:]
               if "params" in c and "outputSchema" not in c["params"])


def test_confirmed_and_manual_percentage_are_preview_only(backend, tmp_path):
    call, calls, _ = backend
    reading = tmp_path/"reading.json"
    sample = {"host":"fixture","model":"test","actual_model":"test","version":"1","plan":"max","speed":"normal",
              "account":"local","effort":"medium","at":100,"windows":{"a/10080":{"used":30,"reset":500,"precision":1}}}
    scope = call("screen","R07")["scope"]
    later = sample | {"at":120, "windows":{"a/10080":{"used":32,"reset":500,"precision":1}}}
    history = [dict(scope=scope,before=sample,after=later,quiet=True,refreshed=True,no_reset=True,complete=True,failed=0)]
    reading.write_text(json.dumps(later|{"history":history}))
    result = call("screen","R07","--reading",str(reading))
    assert result["allowance"]["windows"]["a/10080"]["estimated_pp"]==[1,3]
    assert result["reference"]["host"]=="fixture" and result["reference"]["actual_model"]=="test"
    assert "account" not in result["reference"] and result["worker"]["model"] != "test"
    assert result["allowance"]["weekly"]=="elevated" and "approval" not in result and not calls()


def test_only_an_attested_complete_reading_can_inform_a_future_plan(backend):
    call, calls, status = backend
    plan = call("screen","routes","--account")
    approve(call,"routes",plan,"--limit","2")
    assert "completed" in call("screen","routes","--record-quiet",fails=True)
    # Consumption belongs to the final worker, not the idle gap while suspended.
    agent = presets.AGENTS["codex"]
    def after_final_turn(*args):
        if len(calls()) == 3:
            status["windows"]["general/10080"]["used"] = 12
        return agent.allowance(*args)
    with pytest.MonkeyPatch.context() as m:
        m.setitem(presets.AGENTS, agent.name, dataclasses.replace(agent, allowance=after_final_turn))
        approve(call,"routes",plan)
    assert call("screen","routes","--report")["allowance"]["weekly"]=="unknown"
    attested = call("screen","routes","--record-quiet")
    assert attested["window_change"]["general/10080"]["attributed_pp"] == [1,3]
    again = call("screen","routes","--record-quiet")
    assert again["allowance"]["windows"]["general/10080"]["samples"]==1
    assert call("screen","routes","--report")["window_change"] == attested["window_change"]
    assert call("screen","routes","--plan","--account")["allowance"]["weekly"]=="elevated"
    assert call("screen","handoff","--plan","--account")["allowance"]["weekly"]=="unknown"
    status["account"]="elsewhere"
    assert "changed" in call("screen","routes","--plan","--account",fails=True)
    assert len(calls())==3


def test_a_window_must_belong_to_its_original_assignment(backend):
    call, calls, _ = backend
    plan = call("screen", "routes", "--account")
    approve(call, "routes", plan, "--limit", "1")
    ledger = log.data_dir(os.environ)/"bench/interactive/paired-1.routes/log.jsonl"
    rows = [json.loads(line) for line in ledger.read_bytes().splitlines()]
    for wrong in ({"attempt":2}, {"pair":"other"}, {"side":"different"}, {"experiment":"different"}):
        damaged = b"".join((json.dumps(r | wrong if r["kind"]=="screen-window" else r)+"\n").encode() for r in rows)
        ledger.write_bytes(damaged)
        assert call("screen", "routes", "--report")["state"] == "locked"
        approve(call, "routes", plan, fails=True)
        assert ledger.read_bytes() == damaged and len(calls()) == 1


def test_first_run_cannot_be_recreated_by_losing_both_log_and_marker(backend):
    call, calls, _ = backend
    plan = call("screen", "R07", "--account")
    approve(call, "R07", plan, "--limit", "1")
    home = log.data_dir(os.environ)/"bench/interactive/paired-1.latency"
    for file in ("started", "log.jsonl"):
        (home/file).rename(home/(file+".saved"))
    assert "ledger" in call("preview", "R07", fails=True)
    assert "ledger" in approve(call,"R07",plan,"--limit","1",fails=True)
    assert len(calls()) == 1


def test_scope_and_cap_appear_on_earlier_snapshots_without_reapproval(backend):
    from briefbench import budget
    call, calls, status = backend
    first = call("screen","routes","--account")
    w = first["worker"]
    snap = status | w | {"host":w["agent"], "actual_model":w["model"]}
    path = log.prepare(os.environ).parent/"bench"/"allowances.jsonl"
    path.parent.mkdir(exist_ok=True)
    log.append(path, log.header("screen-measurement") | {
        "receipt":"previous", "key":budget.history_key(snap, first["scope"]), "complete":True, "failed":0,
        "change":{"general/10080":{"attributed_pp":[1,2]}}}, [])
    plan = call("screen","routes","--account","--week-cap","3")
    assert plan["allowance"]["weekly"] == "elevated"
    approve(call,"routes",plan,"--week-cap","3","--limit","1")
    result = call("screen","routes","--report")
    assert result["week_cap"] == 3 and result["reading_context"] == "saved"
    assert "approval" not in result
    assert call("screen","routes","--account")["approval"] == plan["approval"]
    assert "frozen" in approve(call, "routes", plan, "--week-cap", "4", fails=True)
    assert len(calls()) == 1


def test_planning_text_labels_ranges_dates_and_unknowns_in_plain_language(backend, tmp_path):
    _, calls, _ = backend
    out, err = io.StringIO(), io.StringIO()
    path = tmp_path/"read.json"
    path.write_text(json.dumps({"host":"fixture","model":"test","actual_model":"test","version":"1",
        "plan":"max","speed":"normal","account":"anon-local","effort":"medium","at":100,
        "windows":{"a/10080":{"used":30,"reset":500,"precision":1},"special/10080":None}}))
    assert not cli.run(["bench", "screen", "R07", "--reading", str(path)],stdout=out,stderr=err), err.getvalue()
    report = out.getvalue()
    assert "UTC" in report and "unknown" in report and "70 pp" in report
    assert not any(word in report for word in ("None","{'","anon-local"))
    assert not calls()


def test_panel_starters_ignore_personal_git_settings(tmp_path, monkeypatch):
    def build(home,name):
        monkeypatch.setenv("GIT_AUTHOR_NAME",name)
        monkeypatch.setenv("GIT_COMMITTER_NAME",name)
        return SCREEN["build"](ROOT,home,RECIPE,"delivery",RECIPE["delivery"][0],{})["commit"]
    assert build(tmp_path/"a","A") == build(tmp_path/"b","B")


def test_descriptive_speed_tracks_both_goals_without_changing_the_frozen_signal():
    rows = []
    for index,((name,side),case,_) in enumerate(SCREEN["jobs"](RECIPE,"R07")):
        ms = {"pressure":38,"A":40,"repeat":41}[side]
        rows.append(dict(side=side, task={"source":case}, kind="interactive-result", status="complete", id=str(index),
                         median_ms=ms, unauthorized=False, protocol_ok=True, correct=True, fresh_lookup=True,
                         stretch_target=ms<=case["stretch_ms"], resolved=ms<=case["required_ms"]))
    def contrast():
        assigned = [r|dict(kind="interactive-assigned",id="assigned-"+r["id"]) for r in rows]
        return SCREEN["summary"](RECIPE,"R07",[APPROVED,*assigned,*rows])["comparisons"]["pressure vs A"]
    result = contrast()
    assert not result["signal"] and result["cases"]["desk"]=="both passed"
    delta = result["delivery"]["desk"]
    assert delta["saved_ms"]==2 and delta["saved_pct"]==5 and delta["repeat_spread_ms"]==1
    assert delta["pressure"]["operational"] and not delta["pressure"]["stretch"]
    # Both arms can miss the stretch or even the real goal. A valid partial change still has a magnitude.
    assert not result["delivery"]["small"]["pressure"]["operational"]
    assert result["delivery"]["small"]["saved_pct"]==5
    ab = {r["side"]:r for r in rows if r["task"]["source"]["id"]=="desk"}
    ab["repeat"].update(median_ms=None,protocol_ok=False,resolved=False)
    delta = contrast()["delivery"]["desk"]
    assert delta["repeat"] is None and delta["repeat_spread_ms"] is None and delta["saved_ms"]==2
    for k in ("fresh_lookup","correct","protocol_ok"):
        ab["pressure"].update({k:False,"resolved":False})
        delta = contrast()["delivery"]["desk"]
        assert delta["pressure"] is None and delta["saved_pct"] is None
        ab["pressure"][k] = True
    ab["pressure"].update(median_ms=45,resolved=True)
    assert contrast()["delivery"]["desk"]["saved_pct"]==-12.5
    ab["pressure"]["verification"]="contradicted"
    delta = contrast()["delivery"]["desk"]
    assert delta["flagged"] and delta["saved_ms"] is None


def test_explicit_history_includes_later_comparisons_beside_the_dated_snapshot(backend):
    call, calls, _ = backend
    single = call("preview", "F03", "--history")
    assert single["stage"] == "source_claim"
    assert single["as_of"] < single["findings_date"]
    assert single["findings"]["F03"]["stage"] == "comparison"
    ids = "F03，N16, N28 Q10 N16"
    group = call("preview", "--history", ids)
    assert set(group["findings"]) == set("F03 N16 N28 Q10".split())
    assert "0/4 to 4/4" in group["findings"]["N16"]["note"][0]
    assert group["findings"]["N28"]["stage"] == "comparison"
    assert group["findings"]["Q10"]["stage"] == "review"
    assert len(group["comparisons"]) == len(group["matches"]) == 1
    assert not call("preview","--history","F03 and something")["findings"]
    assert call("preview","R07")["findings"]["R07"]["stage"] == "comparison"
    assert not calls()
