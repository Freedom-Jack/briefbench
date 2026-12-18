"""Exercise the public bench dispatcher, the real session transport and hidden check with fake executables."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path

import pytest

from briefbench import interactive, log, runner, treatments

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("interactive_bench", ROOT / "scripts/bench.py")
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)
SHELL = "skill:" + str(ROOT / "variants/delivery-shell")
TRICK = "skill:" + str(ROOT / "variants/conditional-clarification")

def test_gap_panel_requires_distinct_relevant_misses_before_candidate():
    cases = [dict(id=f"t{i}", sha256=str(i), commit="starter", checker_sha256="check",
                  stratum="gap" if i < 3 else "no-gap") for i in range(6)]
    keys = [(interactive.task_key(t), "A1") for t in cases]
    complete = {k: dict(resolved=i != 0 and i < 3, protected_changed=False) for i,k in enumerate(keys)}
    reviewed = {"t0", "t1"}
    assert "At most 0 of 2" in bench.gap_hold(cases, complete | {keys[0]: dict(resolved=True)}, reviewed, 2)
    assert "At most 1 of 2" in bench.gap_hold(cases, complete, reviewed, 2)
    complete[keys[1]] = dict(resolved=False)
    assert "At most 1 of 2" in bench.gap_hold(cases, complete, reviewed, 2)
    complete[keys[1]]["protected_changed"] = False
    note = bench.gap_hold(cases, complete, {"t0"}, 2)
    assert "--reviewed-miss" in note and "t0, t1" in note and "t3" not in note
    modified = {keys[0]: dict(resolved=False, protected_changed=True)}
    assert "At most 1 of 2" in bench.gap_hold(cases, complete | modified, reviewed, 2)
    assert "--reviewed-miss" in bench.gap_hold(cases, complete, {"t0", "t3"}, 2)
    assert "--reviewed-miss" in bench.gap_hold(cases, complete, {"t0", "t2"}, 2)
    assert bench.gap_hold(cases, complete, reviewed, 2) is None
    del complete[keys[5]]
    complete[keys[5][0], "B2"] = dict(resolved=False)
    assert "ordinary panel first" in bench.gap_hold(cases, complete, reviewed, 2)

def test_saved_decision_recipients_are_attached_to_the_exact_arm(monkeypatch, capsys, tmp_path):
    path = ROOT/"bench/feature-decisions-1.json"
    private = "synthetic decision text"
    facts = ["visible", private, "context"]
    task = dict(set="feature-request/2", stratum="gap", prompt="visible", id="gap-task", commit="starter",
                sha256="task", checker_sha256="check", file=str(tmp_path/"task.json"), facts=facts, check="true")
    (tmp_path/"key.json").write_text(json.dumps(dict(sentences={"hidden":private, "stated":facts[0]})))
    monkeypatch.setattr(bench, "bench_tasks", lambda *args,**kw:[task])
    monkeypatch.setattr(bench, "load_script", lambda *_: pytest.fail("Report cannot require a CLI"))
    rows = []
    def observe(side, answers, prep=None, passed=True):
        base = dict(experiment="saved", pair=interactive.task_key(task), attempt=1, task={"source":task},side=side)
        rows.append(base | dict(kind="interactive-assigned"))
        rows.append(base | dict(kind="interactive-result", path="copy", status="complete", questions=len(answers),
                               invoked=True, activated=None, preparation_questions=prep, fact_ids=answers, resolved=passed))
    observe("A1", [[2]], passed=False)
    observe("B1-one", [[2],[3]], 1)
    observe("B1-two", [[1],[2]], 1)
    observe("B1-both", [[2],[2]], 1)
    observe("B1-old", [[2]])
    observe("B1-guess", [], 0)
    del rows[-1]["fact_ids"]  # The runner creates this field only after a question.
    observe("B1-unrecorded", [[2]], 1)
    del rows[-1]["fact_ids"]
    observe("B2-combined", [[2]])
    observe("B2-mixed", [[2,3],[3],[2]])
    observe("B2-partial", [[1,2],[]])
    observe("B2-duplicate", [[2,2]])
    observe("B2-outside", [[4]])
    observe("B1-invalid", [[True]], 1)
    observe("B1-other", [[2]], 1)
    for row in rows[-2:]:
        row.update(pair="other")
    monkeypatch.setattr(bench,"entries",lambda:rows)
    args = ["--bench",str(path),"interactive","--case","@panel","--pool","saved","--report"]
    assert bench.main(args) == 0
    shown = capsys.readouterr().out
    assert private not in shown and "B1-other" not in shown
    def detail(side):
        return next(line for line in shown.splitlines() if f"{side} attempt" in line)
    assert "answers with citations 3/3 · missing decision references 2 of 4" in detail("B2-mixed")
    assert "answers with citations 1/2 · missing decision references 1 of 2" in detail("B2-partial")
    assert "answers with citations 0/0 · missing decision references 0 of 0" in detail("B1-guess")
    assert "answers with citations 2/2 · missing decision references 2 of 2" in detail("B1-both")
    for side in ("B1-old","B1-invalid","B1-unrecorded","B2-duplicate","B2-outside"):
        assert "missing decision · unknown" in detail(side) and "citations unknown" in detail(side)
    for side, role in {"A1":"worker", "B1-one":"Brief", "B1-two":"worker", "B1-both":"Brief and worker",
                       "B1-old":"unknown", "B1-guess":"no citation", "B1-unrecorded":"unknown",
                       "B2-combined":"same session", "B1-invalid":"unknown"}.items():
        assert f"{side} attempt 1 · missing decision · {role} · resolved {side!='A1'}" in shown
    assert bench.main([*args,"--copy-brief"]) != 0
    with pytest.raises(SystemExit):
        bench.main([*args,"--yes"])
    rows[0]["task"] = {"source":task | {"checker_sha256":"unrelated"}}
    assert bench.main(args) != 0
    assert "Saved task identity differs" in capsys.readouterr().err
    rows.clear()
    assert bench.main(args) != 0


def test_frozen_panel_report_uses_each_familys_own_answer_order(agents, monkeypatch, capsys):
    path = ROOT/"bench/feature-decisions-1.json"
    prefix = ["--bench",str(path)]
    assert bench.main([*prefix,"make"]) == 0
    recipe = bench.read(path)
    tasks = bench.bench_tasks(recipe,verbatim=True)
    ledger = log.data_dir(os.environ)/log.LOG_NAME
    for task in tasks:
        key = bench.read(Path(task["file"]).with_name("key.json"))
        hidden = [i for i,entry in enumerate(key["facts"],1) if entry["decision"] in ("limit","size","tries")]
        assert len(hidden) == 1
        standing = next(i for i,fact in enumerate(key["facts"],1) if fact["role"]=="standing")
        replies = [] if task["stratum"]=="no-gap" else [sorted([*hidden,standing]),[standing],hidden]
        for kind in ("interactive-assigned","interactive-result"):
            event = log.header(kind) | dict(experiment="feature-decisions-1.interactive", pair=interactive.task_key(task),
                task={"source":{k:task[k] for k in ("id","sha256","set","stratum","commit","checker_sha256")}},
                attempt=1, side="A1", path="A", status="complete", resolved=True, questions=len(replies), fact_ids=replies,
                invoked=False, activated=None, protected_changed=False)
            log.append(ledger,event,[])
    before = ledger.read_bytes()
    monkeypatch.setattr(bench.maintenance, "check", lambda *_: pytest.fail("A historical report must stay read-only"))
    monkeypatch.setattr(bench, "load_script", lambda *_: pytest.fail("No live worker for a historical report"))
    assert bench.main([*prefix,"interactive","--case","@panel","--report"]) == 0
    output = capsys.readouterr().out
    assert output.count("missing decision · worker · resolved True") == 3
    assert output.count("answers with citations 3/3 · missing decision references 2 of 4") == 3
    assert "6 assigned tasks" in output and all(f not in output for task in tasks for f in task["facts"])
    assert before == ledger.read_bytes() and not agents()


def test_implicit_decision_panel_is_balanced_frozen_and_interactive_only(agents, capsys, tmp_path):
    import runpy
    path = ROOT / "bench/feature-decisions-1.json"
    recipe = bench.read(path)
    prefix = ["--bench", str(path)]
    assert bench.main([*prefix, "make"]) == 0
    tasks = bench.bench_tasks(recipe)
    keys = bench.set_home(recipe,recipe["sets"][0]) / "keys"
    families = set()
    for task in tasks:
        key = bench.read(Path(task["file"]).with_name("key.json"))
        assert task["set"] == "feature-request/2"
        assert task["generator_sha256"] == hashlib.sha256((keys/"implicit_feature.py").read_bytes()).hexdigest()
        assert task["checker_sha256"] == hashlib.sha256((keys/"feature_request.py").read_bytes()).hexdigest()
        assert "thought it through" not in task["prompt"]
        families.add((key["feature"],task["stratum"]))
        for role, sentence in key["sentences"].items():
            assert sentence in task["facts"]
            hidden = role in ("limit","tries","size") and task["stratum"]=="gap"
            assert (sentence in task["prompt"]) != hidden
    assert len(tasks) == len(families) == 6
    example = next(t for t in tasks if t["stratum"] == "gap")
    key = bench.read(Path(example["file"]).with_name("key.json"))
    feature = runpy.run_path(str(keys/"feature_request.py"))
    correct = feature["write"](tmp_path/"reference",feature["files"](key, key["decisions"]))
    for folder, status in [(Path(example["repo"]),1),(correct,0)]:
        result, = runner.wait([runner.start(example["check"], folder, os.environ, tmp_path/f"{status}.txt")],30)
        assert result.code == status, (tmp_path/f"{status}.txt").read_text()
    assert bench.main([*prefix,"make"]) == 0 and bench.bench_tasks(recipe) == tasks
    for variant, missing, tokens in [([],6,1080000), (["--variant", TRICK],12,2160000), (["--copy-brief"],12,2520000)]:
        assert bench.main([*prefix,"interactive","--case","@panel","--plan",*variant]) == 0
        assert f"{missing} missing arms, estimated {tokens:,} processed tokens" in capsys.readouterr().out
    assert bench.main([*prefix,"interactive","--case","@panel","--yes","--variant",TRICK,
                       "--reviewed-miss","t0","--reviewed-miss","t1"]) == 2
    assert "ordinary panel first" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        bench.main([*prefix,"plain","--plan"])
    assert "matched interactive controls" in capsys.readouterr().err
    assert not agents()


@pytest.fixture(params=["bench-2-codex", "bench-2"])
def screen(request, tmp_path, monkeypatch, repo, agents):
    key = tmp_path / "private" / "keys" / "case" / "task.json"
    key.parent.mkdir(parents=True)
    prompt = "Please write result.txt.\nKeep its formatting."
    task = {"id": "case", "prompt": prompt, "facts": ["Only April.", "Undisclosed fact."],
            "goal": "PRIVATE GRADE", "check": "test -s result.txt", "protected": ["tests"],
            "sha256": hashlib.sha256(prompt.encode()).hexdigest(), "set": "sample/1", "stratum": "clear",
            "file": str(key), "commit": runner.head(repo), "checker_sha256": "fixture", "repo": str(repo)}
    recipe = bench.read(ROOT / "bench" / (request.param + ".json")) | {"name": "test-interactive"}
    monkeypatch.setenv("FAKE_METERED_INTERVIEW", "1")
    path = tmp_path / "bank.json"
    monkeypatch.setattr(bench, "bench_tasks", lambda _recipe, **kwargs: [task])
    def run(*args, attest=True):
        path.write_text(json.dumps(recipe))
        flag = ["--subscription-only"] if attest and "--yes" in args else []
        return bench.main(["--bench", str(path), "interactive", "--case", "sample/1:clear", *flag, *args])
    def records():
        return log.read_entries(Path(os.environ["BRIEFBENCH_HOME"]) / log.LOG_NAME)
    return task, recipe, run, records, agents


def results(records):
    return [r for r in records() if r["kind"] == "interactive-result"]


def turn_tokens(screen):
    return (41, 31) if screen[1]["worker"]["agent"] == "claude-code" else (35, 30)


def check_permissions(call, *, readonly=False):
    if call["name"] == "codex":
        assert call["params"]["permissions"] == ("briefbench" if readonly else "briefbench-execute")
        return
    argv = call["argv"]
    assert argv[argv.index("--tools") + 1] == ("Read,Grep,Glob" if readonly else "Bash,Read,Edit,Write")
    assert argv[argv.index("--effort") + 1] == "medium" and "--strict-mcp-config" in argv
    assert ("--model=claude-opus-5-5" in argv or argv[argv.index("--model") + 1] == "claude-opus-5-5")
    settings = json.loads(argv[argv.index("--settings") + 1])
    assert settings["permissions"]["deny"] and call["scratch"] == call["tmp"]
    if not readonly:
        sandbox = settings["sandbox"]
        assert sandbox["enabled"] and sandbox["failIfUnavailable"] and not sandbox["allowUnsandboxedCommands"]
        assert all(f"Read(/{path}/**)" in settings["permissions"]["deny"] for path in sandbox["filesystem"]["denyRead"])


def test_subscription_check_applies_only_to_new_work(screen, monkeypatch, capsys):
    _, _, run, records, calls = screen
    ledger = log.data_dir(os.environ) / log.LOG_NAME
    for flags in ((), ("--variant", SHELL), ("--copy-brief",)):
        assert run("--yes", *flags, attest=False) == 1
        assert "--subscription-only" in capsys.readouterr().err
    with pytest.raises(SystemExit) as invalid:
        run("--yes", "--sub", attest=False)
    assert invalid.value.code == 2
    assert run("--plan", attest=False) == run("--subscription-only") == 0
    assert not calls() and not ledger.exists()
    assert run("--yes") == 0
    before, first = ledger.read_bytes(), calls()
    assert len(first) == 1
    with monkeypatch.context() as protected:
        protected.setattr(bench.cli, "_ready", lambda *_: pytest.fail("No worker readiness check expected"))
        assert run("--yes", attest=False) == 0  # Reuse only.
        assert run("--report", attest=False) == 0
        assert run("--yes", "--variant", SHELL, attest=False) == 1
    assert calls() == first and ledger.read_bytes() == before
    assert run("--yes", "--variant", SHELL) == 0
    control, new = results(records)
    assert control["side"] == "A1" and new["side"].startswith("B2-")
    assert len(calls()) == 2 and ledger.read_bytes().startswith(before)


def test_shell_preserves_request_and_reuses_matching_control(screen, capsys):
    task, _, run, records, calls = screen
    assert run("--variant", SHELL, "--plan") == 0
    assert "360,000" in capsys.readouterr().out and not calls()
    assert run("--variant", SHELL, "--yes") == 0
    first = calls()
    assert [c["prompt"] for c in first] == [task["prompt"]] * 2
    for call in first:
        check_permissions(call)
    assert "Invoked skill:" not in first[0]["instructions"] and "name: delivery-shell" in first[1]["instructions"]
    assert all(r["path"] == "A" and r["resolved"] and r["invoked"] for r in results(records))
    assert results(records)[1]["activated"] is False
    assert run("--variant", SHELL, "--yes") == 0 and calls() == first
    assert run("--variant", TRICK, "--yes") == 0
    added = calls()[len(first):]
    assert [c["role"] for c in added] == ["worker", "answerer", "worker"]
    assert added[0]["pid"] == added[-1]["pid"] and added[0]["cwd"] == added[-1]["cwd"]
    assert "Only April." in added[-1]["prompt"] and "Undisclosed" not in added[-1]["prompt"]
    assert results(records)[-1]["activated"] and results(records)[-1]["resolved"]
    assert all(task["goal"] not in c["prompt"] and task["check"] not in c["prompt"] for c in calls() if "prompt" in c)


def test_conflicting_interactive_metrics_keep_cost_without_a_pass(screen):
    task, _, run, records, calls = screen
    task.update(check="""printf '%s\\n' '{"correct":false,"correct":true}'""",
                check_metrics=["correct"], strict_check_metrics=True)
    assert run("--yes") != 0
    result, = results(records)
    assert result["status"]=="failed" and not result["resolved"] and result["check_metrics"]=={}
    charged, = log.workflow_calls(records())
    assert len(calls())==1 and charged["tokens"]==turn_tokens(screen)[0]


def test_ordinary_worker_asks_and_finishes_in_the_same_session(screen, monkeypatch):
    _, _, run, records, calls = screen
    monkeypatch.setenv("FAKE_INTERACTIVE", "ask")
    assert run("--yes") == 0
    first, requester, last = calls()
    assert first["pid"] == last["pid"] and first["cwd"] != requester["cwd"]
    assert "Only April." in last["prompt"] and "Undisclosed" not in last["prompt"]
    assert results(records)[0]["questions"] == 1
    assert results(records)[0]["protected_changed"] is False
    assert results(records)[0]["observed_ask"] and results(records)[0]["fact_ids"] == [[1]]
    charged = log.workflow_calls(records())
    worker, answerer = turn_tokens(screen)
    assert [(r["role"], r["tokens"]) for r in charged] == [("worker", worker), ("requester", answerer), ("worker", worker)]
    if first["name"] == "claude":
        assert charged[1]["actual_model"] == "claude-opus-5-5"
        assert [r["cost_usd"] for r in charged if r["role"] == "worker"] == pytest.approx([.01, .01])


@pytest.mark.parametrize("trigger", ["prompt-only", "host-switch"])
def test_verified_handoff_stops_before_grading_and_preserves_note(screen, monkeypatch, trigger):
    task, recipe, run, records, calls = screen
    task["prompt"] = "Return a prompt only." if trigger == "prompt-only" else "Do the job."
    # A stand-in candidate carries the setting tactic; the shipped empty candidate carries none.
    skill = Path(task["file"]).parent / "candidate"
    skill.mkdir()
    (skill / "SKILL.md").write_text("When applicable, recommend the verified host switch and hand off.")
    variant = f"skill:{skill}"
    host = recipe["worker"]["agent"]
    version = "fake-claude 1.0" if host == "claude-code" else "fake-codex 1.0"
    rule = ({"prompt_only_quote": "prompt only"} if trigger == "prompt-only" else
            {"host": host, "version": version, "verified_switch": "/goal",
             "skill_sha256": treatments.parse(variant, {}, ROOT)["sha256"]})
    recipe["interactive_handoffs"] = {task["sha256"]: rule}
    monkeypatch.setenv("FAKE_INTERACTIVE", trigger)
    assert run("--variant", variant, "--yes") == 0
    control, candidate = results(records)
    assert control["resolved"] and candidate["path"] == "B" and not candidate["resolved"]
    note = "Start a new session in /goal mode." if trigger == "host-switch" else "Use the brief below."
    assert candidate["handoff"] == {"trigger": trigger, "note": note, "brief": "Do it.\n",
                                    "message": note + "\n\n```text\nDo it.\n```"}
    assert len(calls()) == len(log.workflow_calls(records())) == 2


def test_unverified_switch_is_a_failed_assignment(screen, monkeypatch):
    _, _, run, records, calls = screen
    monkeypatch.setenv("FAKE_INTERACTIVE", "host-switch")
    assert run("--variant", SHELL, "--yes") == 4
    assert results(records)[-1]["status"] == "failed" and len(calls()) == 2


def test_copy_baseline_rejects_an_edited_interface_with_unchanged_version(monkeypatch, tmp_path):
    import shutil
    from types import SimpleNamespace
    from briefbench.errors import BriefbenchError
    folder = shutil.copytree(ROOT/"skills/brief", tmp_path/"skills/brief")
    assert treatments.folder_sha256(folder) == bench.B1_SHA256
    policy = folder/"agents/openai.yaml"
    policy.write_bytes(policy.read_bytes() + b"\n")
    monkeypatch.setattr(bench, "ROOT", tmp_path)
    monkeypatch.setattr(bench, "load_script", lambda _: pytest.fail("cannot reach host discovery"))
    args = SimpleNamespace(case=["@panel"], variant=None, copy_brief=True)
    with pytest.raises(BriefbenchError, match="exact released Brief"):
        bench.interactive_screen({"interactive_only": True, "worker": {}},
                                 [{"commit": "fixed", "check": "true", "id": "one"}], args)


def test_copy_preparation_and_interactive_worker_share_one_question_allowance(screen, monkeypatch, capsys):
    _, _, run, records, calls = screen
    monkeypatch.setenv("FAKE_INTERACTIVE", "ask")
    assert run("--copy-brief", "--yes") == 0
    copy = results(records)[-1]
    assert copy["side"].startswith("B1-") and copy["questions"] == 2 and copy["path"] == "copy"
    assert copy["preparation_questions"] == 1 and copy["observed_ask"]
    assert copy["question_rounds"] == 2
    assert copy["fact_ids"] == [[1], [1]]
    output = capsys.readouterr().out
    assert "questions 2 (Brief 1, worker 1)" in output and "B1 copied Brief 0.2.1" in output
    assert "Question attempts recorded 2 · rounds within limit 2" in output
    assert "All roles · turns 6" in output
    preparation = [c for c in calls() if c["role"] == "asker"]
    worker = [c for c in calls() if c["role"] == "worker"][-2:]
    assert preparation[0]["pid"] == preparation[1]["pid"] != worker[0]["pid"] == worker[1]["pid"]
    for call in preparation:
        check_permissions(call, readonly=True)
    assert worker[0]["prompt"] == "BRIEF: do it.\n"
    assert "Up to 2 more questions" in worker[0]["instructions"]
    assert [r["role"] for r in log.workflow_calls(records())][-6:] == [
        "preparer", "requester", "preparer", "worker", "requester", "worker"]


@pytest.mark.parametrize("has_facts",[False,True])
def test_batched_questions_are_one_round_even_without_a_requester(screen,monkeypatch,capsys,has_facts):
    task, _, run, records, calls = screen
    if not has_facts:
        task["facts"] = []
    monkeypatch.setenv("FAKE_INTERACTIVE","batch-ask")
    assert run("--yes")==0
    result, = results(records)
    assert result["questions"]==2 and result["question_rounds"]==1
    assert len(result["fact_ids"])==2 and any(result["fact_ids"]) is has_facts
    assert sum(c["role"]=="answerer" for c in calls())==int(has_facts)
    saved, total = records(), len(calls())
    capsys.readouterr()
    assert run("--report")==0
    report = capsys.readouterr().out
    assert "Question attempts recorded 2 · rounds within limit 1" in report
    assert f"All roles · turns {2+int(has_facts)}" in report
    assert len(calls())==total and records()==saved


def test_cap_counts_failed_attempts_and_explicit_retry(screen, monkeypatch, capsys):
    _, _, run, records, calls = screen
    monkeypatch.setenv("FAKE_INTERACTIVE", "endless")
    assert run("--yes") == 4
    failed, = results(records)
    assert failed["invoked"] and failed["questions"] == 4 and not failed["resolved"]
    assert failed["question_rounds"] == 3
    assert len(calls()) == len(log.workflow_calls(records())) == 7
    assert run("--yes") == 4 and len(calls()) == 7
    monkeypatch.setenv("FAKE_INTERACTIVE", "done")
    before = records()
    assert run("--yes", "--retry", attest=False) == 1 and len(calls()) == 7
    assert records() == before and "--subscription-only" in capsys.readouterr().err
    assert run("--yes", "--retry") == 0
    assert len(calls()) == len(log.workflow_calls(records())) == 8
    output = capsys.readouterr().out
    assert "1 assigned tasks, 2 attempts; invoked 2/2 attempts, resolved 1/1 tasks" in output
    worker, requester = turn_tokens(screen)
    assert f"All roles · turns 8 · confirmed tokens {5*worker + 3*requester}" in output
    assert f"Retries included · turns 1 · confirmed tokens {worker}" in output
    assert "Question attempts recorded 4 · rounds within limit 3" in output


def test_saved_costs_distinguish_batches_retries_and_missing_receipts(capsys):
    task = dict(task={"source":{"id":"t"}}, pair="p", side="A1", attempt=1, experiment="study")
    rows = [task | dict(kind="interactive-assigned",id="assignment")]
    for idx,role in enumerate(("worker","requester","worker")):
        event = task | dict(role=role,phase=str(idx))
        rows += [event | dict(kind="workflow-turn-start",id=f"s{idx}"),
                 event | dict(kind="workflow-turn-finish",id=f"f{idx}",start=f"s{idx}",tokens=30,seconds=1.25)]
    result = task | dict(kind="interactive-result",id="result",status="complete",role_turns=3,invoked=True,path="A",
                         activated=None,questions=2,question_rounds=1,fact_ids=[[1],[2]],resolved=True)
    def render(events):
        interactive.report(events)
        return capsys.readouterr().out
    text = render([*rows,result])
    assert "All roles · turns 3 · confirmed tokens 90 · unmetered turns 0 · 3.75s" in text
    assert "Question attempts recorded 2 · rounds within limit 1" in text and "Retries included" not in text
    for old in ({k:v for k,v in result.items() if k!="question_rounds"}, result | dict(question_rounds=3)):
        assert "rounds within limit unknown" in render([*rows,old])
    assert "Role totals unknown" in render([*rows,dict(rows[-1], tokens=90000),result])
    assert "rounds within limit 0" in render([*rows[:3],dict(result,questions=0,question_rounds=0,role_turns=1,fact_ids=[])])
    for events in ([*rows[:-1],result], [*rows[:-2],result], [*rows,rows[-1] | dict(id="again"),result]):
        text = render(events)
        assert "All roles · turns 3 · confirmed tokens 60 · unmetered turns 1 · duration unknown" in text
    text = render([*rows,result,task | dict(kind="interactive-assigned",id="retry",attempt=2),
                   task | dict(kind="workflow-turn-start",id="restart",role="worker",phase="worker-1",attempt=2)])
    assert "All roles · turns 4 · confirmed tokens 90 · unmetered turns 1 · duration unknown" in text
    assert "Retries included · turns 1 · confirmed tokens 0 · unmetered turns 1 · duration unknown" in text
    assert "rounds within limit unknown" in text


@pytest.mark.parametrize("failure", ["missing", "bad-answer"])
def test_usage_and_requester_failures_stop_before_another_worker(screen, monkeypatch, failure):
    _, _, run, records, calls = screen
    monkeypatch.setenv("FAKE_INTERACTIVE", "ask")
    if failure == "missing":
        monkeypatch.setenv("FAKE_CODEX_USAGE", "missing")
        monkeypatch.setenv("FAKE_STREAM_USAGE", "missing")
    else:
        monkeypatch.setenv("FAKE_ANSWERER", "bad")
    assert run("--yes", "--variant", SHELL) == 4
    charged = log.workflow_calls(records())
    assert len(results(records)) == 1 and results(records)[0]["status"] == "failed"
    if failure == "missing":
        assert len(charged) == 1 and charged[0].get("tokens") is None
        assert run("--yes", "--retry") == 4 and len(calls()) == 1
    else:
        assert [r["role"] for r in charged] == ["worker", "requester"]
        assert [r["tokens"] for r in charged] == list(turn_tokens(screen))


def test_fresh_pool_starts_cleanly_beside_a_locked_pool(screen, monkeypatch):
    _, _, run, records, calls = screen
    monkeypatch.setenv("FAKE_CODEX_USAGE", "missing")
    monkeypatch.setenv("FAKE_STREAM_USAGE", "missing")
    assert run("--yes") == 4 and run("--yes", "--retry") == 4
    locked = records()
    frozen = Path(os.environ["BRIEFBENCH_HOME"]) / "bench" / "interactive" / "test-interactive.interactive"
    manifest = (frozen / "experiment.json").read_bytes()
    monkeypatch.delenv("FAKE_CODEX_USAGE")
    monkeypatch.delenv("FAKE_STREAM_USAGE")
    assert run("--pool", "Bad Pool", "--yes") == 2 and records() == locked and len(calls()) == 1
    assert run("--pool", "test-interactive.interactive-2", "--yes") == 0
    assert records()[:len(locked)] == locked and (frozen / "experiment.json").read_bytes() == manifest
    assert {r["experiment"] for r in records()[len(locked):]} == {"test-interactive.interactive-2"}
    assert results(records)[-1]["status"] == "complete" and results(records)[-1]["resolved"]


def test_copy_and_worker_cannot_each_spend_the_full_question_cap(screen, monkeypatch, capsys):
    _, _, run, records, calls = screen
    assert run("--yes") == 0
    monkeypatch.setenv("FAKE_ASKER", "two")
    monkeypatch.setenv("FAKE_INTERACTIVE", "endless")
    assert run("--copy-brief", "--yes") == 4
    copy = results(records)[-1]
    assert copy["questions"] == 4 and copy["invoked"] and not copy["resolved"]
    assert f"questions 4 (Brief 2, worker 2) attempted, answered {sum(map(bool,copy['fact_ids']))}," in capsys.readouterr().out
    assert sum(c["role"] == "answerer" for c in calls()) == 3


def test_failed_arm_reports_attempted_and_answered_questions(screen, monkeypatch, capsys):
    _, _, run, records, _ = screen
    monkeypatch.setenv("FAKE_INTERACTIVE", "endless")
    assert run("--yes") == 4
    failed, = results(records)
    assert failed["questions"] == 4 and len(failed["fact_ids"]) == 3
    assert "questions 4 attempted, answered " in capsys.readouterr().out
    interactive.report([r | {"fact_ids":[[1],[],[2]]} if "fact_ids" in r else r for r in records()])
    assert "questions 4 attempted, answered 2, skipped 1," in capsys.readouterr().out
    interactive.report([{k: v for k, v in r.items() if k != "fact_ids"} for r in records()])
    assert "questions 4 attempted, answered unknown," in capsys.readouterr().out
    monkeypatch.setenv("FAKE_INTERACTIVE", "done")
    assert run("--yes", "--retry") == 0
    assert "attempt 2: complete, path A, activation (self-report) None, questions 0, resolved" in capsys.readouterr().out


def test_incompatible_frozen_pool_explains_refusal_without_calls(screen, capsys):
    _, _, run, records, calls = screen
    assert run("--yes") == 0
    path = Path(os.environ["BRIEFBENCH_HOME"]) / "bench" / "interactive" / "test-interactive.interactive" / "experiment.json"
    saved, before, made = path.read_bytes(), records(), len(calls())
    old = json.loads(saved)
    old["protocol_sha256"], old["worker"]["version"] = "0" * 64, "earlier"
    path.write_text(json.dumps(old))
    capsys.readouterr()
    for extra, arms, tokens in [((), 1, "180,000"), (("--copy-brief",), 2, "420,000")]:
        for mode in ("--plan", "--yes"):
            assert run(*extra, mode) == 3
            err = capsys.readouterr().err
            assert "frozen under a different protocol: protocol_sha256, worker.version." in err
            assert f"these {arms} arms is estimated at {tokens} processed tokens" in err and "--pool" in err
    assert records() == before and len(calls()) == made and json.loads(path.read_bytes()) == old
    broken = dict(old, **{"private field for testing": "private value for testing"})
    path.write_text(json.dumps(broken))
    assert run("--plan") == 3
    err = capsys.readouterr().err
    assert "damaged records or manifest" in err and "private field" not in err and "private value" not in err
    for damage, cause in [(b"{", "missing or damaged records or manifest: Expecting"),
                          (None, "missing or damaged records or manifest: paired session records exist without")]:
        path.unlink() if damage is None else path.write_bytes(damage)
        assert run("--plan") == 3 and cause in capsys.readouterr().err
    path.write_bytes(saved)
    assert run("--plan") == 0 and "0 missing arms" in capsys.readouterr().out
    assert run("--pool", "test-interactive.fresh", "--plan") == 0
    assert "1 missing arms, estimated 180,000 processed tokens" in capsys.readouterr().out
    assert records() == before and len(calls()) == made and path.read_bytes() == saved


def test_launch_failure_reserves_unknown_call_and_blocks_retry(screen, monkeypatch, capsys):
    _, _, run, records, calls = screen
    def unavailable(*args, **kwargs):
        raise OSError("session startup failed")
    monkeypatch.setattr(runner, "Conversation", unavailable)
    assert run("--yes") == 4
    assert log.workflow_calls(records()) == [{}] and not calls()
    assert not results(records)[0]["invoked"]
    assert "invoked 0/1 attempts, resolved 0/1 tasks" in capsys.readouterr().out
    assert run("--yes", "--retry") == 4 and len(log.workflow_calls(records())) == 1


def test_budget_checked_between_worker_question_and_requester(screen, monkeypatch):
    _, _, run, records, calls = screen
    monkeypatch.setenv("FAKE_INTERACTIVE", "ask")
    assert run("--max-tokens", "35", "--yes") == 4
    assert len(calls()) == 1 and results(records)[0]["questions"] == 1
    assert log.workflow_calls(records())[0]["tokens"] == turn_tokens(screen)[0]


def test_task_loading_preserves_authored_whitespace_for_the_interactive_worker(screen, repo):
    from briefbench.tasks import load
    task, *_ = screen
    source = Path(task["file"])
    prompt = "  Keep the literal spacing.\n\n"
    source.write_text(json.dumps(task | {"format": 1, "type": "code", "prompt": prompt}))
    assert load(source, verbatim=True)["prompt"] == prompt
    assert load(source)["prompt"] == prompt.strip()


def test_handoff_requires_the_verified_switch_in_the_note():
    reply = {"trigger": "host-switch", "message": "Use /plan.\n\n```text\nTask\n```"}
    with pytest.raises(interactive.AgentError, match="Unverified"):
        interactive.handoff(reply, {"trigger": "host-switch", "required_note_text": "/goal"})

def test_failed_host_turn_with_receipt_keeps_usage(screen, monkeypatch):
    _, _, run, records, calls = screen
    monkeypatch.setenv("FAKE_TURN_FAILED", "1")
    assert run("--yes") == 4
    assert len(calls()) == 1 and log.workflow_calls(records())[0]["tokens"] == turn_tokens(screen)[0]
    assert results(records)[0]["status"] == "failed" and not results(records)[0]["resolved"]


def test_later_budget_and_related_recipe_reuse_successful_control(screen):
    _, recipe, run, records, calls = screen
    assert run("--max-tokens", "35", "--yes") == 0
    assert run("--yes", "--variant", SHELL) == 4 and len(calls()) == 1
    recipe["controls_experiment"] = recipe["name"] + ".plain"
    recipe["name"] = "next-article"
    assert run("--max-tokens", "105", "--yes", "--variant", SHELL) == 0
    assert len(calls()) == 2 and [r["token_ceiling"] for r in results(records)] == [35, 105]


def test_runner_loads_prompt_files_and_ignores_interface_metadata(tmp_path):
    (tmp_path / "SKILL.md").write_text("Use the included reference.")
    (tmp_path / "reference.md").write_text("Keep the original heading.")
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents/openai.yaml").write_text("interface: metadata")
    skill = lambda: treatments.parse(f"skill:{tmp_path}", {}, tmp_path)
    assert "Keep the original heading." in interactive.skill_text(skill())
    assert "interface: metadata" not in interactive.skill_text(skill())
    (tmp_path / "helper.py").write_text("raise AssertionError()")
    with pytest.raises(interactive.UsageError, match="Markdown"):
        interactive.skill_text(skill())

@pytest.mark.parametrize("screen", ["bench-2"], indirect=True)
@pytest.mark.parametrize("fault,expected", [("peek", [41]), ("requester-unknown", [41, None]), ("regressed", [41, 31, None])])
def test_stream_fails_closed_on_forbidden_access_or_incomplete_receipts(screen, monkeypatch, tmp_path, fault, expected):
    task, _, run, records, calls = screen
    monkeypatch.setenv("FAKE_INTERACTIVE", "ask")
    if fault == "peek":
        target = tmp_path / "fixture-target"
        target.write_text(task["file"])
        monkeypatch.setenv("BRIEFBENCH_PEEK_FIXTURE", str(target))
    elif fault == "requester-unknown":
        monkeypatch.setenv("FAKE_REQUESTER_UNKNOWN", "1")
    else:
        monkeypatch.setenv("FAKE_STREAM_USAGE", "regressed")
    assert run("--yes", "--variant", SHELL) == 4
    assert [r.get("tokens") for r in log.workflow_calls(records())] == expected
    if fault == "peek":
        assert "private location" in results(records)[0]["error"]
    else:
        assert run("--yes", "--retry") == 4
    assert len(calls()) == len(expected)
