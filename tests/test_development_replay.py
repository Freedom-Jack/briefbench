from datetime import date
import hashlib
import json
import os
from pathlib import Path
import runpy
from types import SimpleNamespace

import pytest

from briefbench import cli, log, runner
from briefbench.errors import AgentError

ROOT = Path(__file__).resolve().parents[1]


def test_public_model_choice_replays_without_a_private_ledger():
    replay = runpy.run_path(str(ROOT / "scripts/model_selection_replay.py"))["replay"]
    families = json.loads((ROOT / "bench/public-evidence.json").read_text())["model_choice_by_family"]
    cells = {(family,): workers for family, workers in families.items()}
    for objective in ("seconds", "tokens"):
        result = replay(cells, objective)
        assert set(result["choices"].values()) == {"Sonnet"}
        assert result["totals"]["selected"] == {"passes": 8, "tokens": 333333, "seconds": pytest.approx(98.4)}
        assert result["totals"]["Opus"]["passes"] == 8


def test_model_choice_matches_arms_before_averaging():
    module = runpy.run_path(str(ROOT / "scripts/model_selection_replay.py"))
    rows, keys = [], set()
    good = {"check":{"passed":True}, "seconds":2, "tokens":30}
    miss = {"check":{"passed":False}, "seconds":8, "tokens":70}
    for i in range(8):
        source = {"id":str(i), "sha256":str(i), "set":"one"}
        keys.add(str(i))
        for group, kind, arms in [("CONTROLS","aa",dict(a=miss,b=good)),("SMALL","run",dict(b=good))]:
            rows.append(json.dumps(dict(experiment=module[group], kind=kind, arms=arms, task=dict(source=source))))
    table = module["task_table"]
    cells = table(rows,keys)
    assert len(cells)==8
    for c in cells.values():
        assert c["Opus"] == {"passes":.5, "seconds":5, "tokens":50}
        assert c["Sonnet"] == {"passes":1, "seconds":2, "tokens":30}
    for broken in (rows[1:], rows + [rows[0]]):
        with pytest.raises(ValueError):
            table(broken,keys)


def test_structured_capture_reuses_exact_metered_answers_and_stops_on_orphan(monkeypatch,tmp_path):
    monkeypatch.syspath_prepend(str(ROOT/"scripts"))
    capture = runpy.run_path(str(ROOT/"scripts/structured_worker.py"))["capture"]
    calls = []
    def fake_call(pair, role, label, model, text, cwd, folder, name, env, **options):
        assert role == "answerer" and json.loads(Path(options["schema"]).read_bytes()) == schema
        assert json.loads(options["schema_json"]) == schema and options["work"] == str(cwd)
        calls.append(text)
        options["spent"].append(dict(tokens=11,seconds=1))
        return SimpleNamespace(text='{"field":"value"}',tool_activity=False,model=model)
    monkeypatch.setattr(cli,"_call",fake_call)
    ledger = log.prepare(os.environ)
    schema = {"type":"object","properties":{"field":{"type":"string"}},"required":["field"]}
    def run(name="first", text="example"):
        return capture(None,None,text,name,tmp_path,ledger,study="study",model="fixed",schema=schema,field="field",limit=30,max_calls=2)
    assert run() == run() == "value" and calls == ["example"]
    with pytest.raises(ValueError,match="mismatch"):
        run(text="changed")
    saved = ledger.read_bytes()
    ledger.unlink()
    with pytest.raises(AgentError, match="incomplete"):
        run("next")
    ledger.write_bytes(saved)
    finish = log.read_entries(ledger)[-1]
    log.append(ledger, finish | log.header("workflow-turn-finish") | {"start":"orphan"}, [])
    with pytest.raises(AgentError, match="incomplete"):
        run("next")
    assert calls == ["example"]


def test_handoff_probes_match_original_repeats_and_preserve_the_review_packet(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT/"scripts"))
    task = runpy.run_path(str(ROOT/"scripts/code_handoff_review.py"))
    scope = task["run"].__globals__
    env = os.environ
    run_root = log.data_dir(env)
    ledger = log.prepare(env)
    monkeypatch.setattr(cli,"_ready",lambda *a:(object(),"fake"))
    monkeypatch.setattr(cli,"_version",lambda *a:"frozen")
    monkeypatch.setattr(runner,"git",lambda repo,op,*args,**opts:"report.py" if op=="ls-tree" else b"starter")
    for name in task["CASES"]:
        path = run_root/"bench"/task["FIXTURE"]/name/"task.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(dict(repo="example",commit="first",prompt=name)))
        source = {"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
        arm = dict(worker=dict(model=task["MODEL"],effort="medium"),check=dict(metrics=dict(changed=True,retained=True)))
        log.append(ledger, log.header("aa") | dict(experiment="article-regressions-1-codex.plain",
                   versions=dict(worker="frozen"),task=dict(source=source),arms=dict(a=arm,b=arm)),[])
    workers, reviewers = [], []
    def capture(agent,exe,prompt,slot,home,ledger,**options):
        workers.append(slot)
        name = slot.rsplit("-",1)[0]
        assert prompt == name+'\nHere are the current project files. Return the complete report.py I can paste.\n{"report.py": "starter"}'
        assert options == dict(study=task["NAME"],model=task["MODEL"],schema=task["CHAT_SCHEMA"],
                               field="report_py",limit=600000,max_calls=8)
        return "example" if slot.endswith("-1") else {"excluded":"invalid metered response"}
    def review(request,env,*,execute):
        reviewers.append(request["id"])
        assert execute and request["instructions"] == task["REVIEW"] and request["schema"] == task["REVIEW_SCHEMA"]
        assert set(request["packet"]) == {"task","starter","candidate"}
        assert request["packet"]["starter"] == {"report.py":"starter"}
        path = run_root/"result.json"
        path.write_text(json.dumps({"response":{"defect":False}}))
        return path
    def probe(agent,exe,code,inputs,file,out):
        case = task["CASES"][file.parent.name]
        checks = case["changed"] + case["retained"]
        assert inputs == [rows for rows,_ in checks]
        return [v for _,v in checks]
    for key, fn in (("probe",probe),("capture",capture),("review_request",review)):
        monkeypatch.setitem(scope,key,fn)
    task["run"]()
    grades = json.loads((run_root/"campaigns"/task["NAME"]/"grades.json").read_bytes())
    assert len(grades) == 4 and len(set(workers)) == 8 and len(set(reviewers)) == 6
    for row in grades.values():
        assert row["agent"] == [True, True] and row["chat"] == [True, {"excluded":"invalid metered response"}]
    history = log.read_entries(ledger)
    history[0]["arms"].pop("a")
    ledger.write_text("".join(json.dumps(r)+"\n" for r in history))
    with pytest.raises(ValueError,match="does not match"):
        task["run"]()
    assert len(workers) == 8


def test_selection_uses_only_training_families():
    replay = runpy.run_path(str(ROOT / "scripts/model_selection_replay.py"))["replay"]
    fast = {"passes": 1, "seconds": 1, "tokens": 1}
    slow = {"passes": 1, "seconds": 20, "tokens": 20}
    cells = {("one", "a"): {"Opus": fast, "Sonnet": slow}, ("two", "b"): {"Opus": slow, "Sonnet": fast}}
    result = replay(cells, "seconds")
    assert result["choices"] == {"one": "Sonnet", "two": "Opus"}
    assert result["totals"]["selected"]["seconds"] == 40


def test_early_forecast_excludes_issue_gap_purchases_and_keeps_future_labels_separate():
    cohort = runpy.run_path(str(ROOT / "scripts/retail_lead_replay.py"))["cohort"]
    issue, gap, after = date(2011, 7, 25), date(2011, 7, 27), date(2011, 8, 2)
    start = date(2011, 8, 1)
    initial = cohort({"a": [(issue, "p1", 2)]}, start, 7)
    extra = cohort({"a": [(issue, "p1", 2), (gap, "p2", 50)], "b": [(gap, "p3", 7)]}, start, 7)
    observed = cohort({"a": [(issue, "p1", 2), (after, "p4", 3)]}, start, 7)
    assert len(initial) == 1 and initial == extra
    assert initial[0][1] == 1 and observed == [(initial[0][0], 0)]


def test_average_precision_groups_equal_scores():
    metrics = runpy.run_path(str(ROOT / "scripts/retail_lead_replay.py"))["metrics"]
    assert metrics([(0.5, 0), (0.5, 1)]) == metrics([(0.5, 1), (0.5, 0)])
    assert metrics([(0.5, 0), (0.5, 1)])["average_precision"] == 0.5


def test_public_replay_command_works_without_a_local_bench_home(tmp_path, monkeypatch, capsys):
    from briefbench.cli import run

    blocked = tmp_path / "file"
    blocked.write_text("the command cannot create a ledger here")
    monkeypatch.setenv("BRIEFBENCH_HOME", str(blocked))
    assert run(["bench", "replay", "model-choice"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["seconds"]["totals"]["selected"]["passes"] == 8
