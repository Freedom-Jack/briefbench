from contextlib import contextmanager
import importlib.util
import json
import os
from pathlib import Path
import runpy
import sys

import pytest

from briefbench import experiment, log, paired_session, presets, runner
from briefbench.errors import AgentError, ConfigError


_spec = importlib.util.spec_from_file_location("bench_script", Path(__file__).resolve().parents[1] / "scripts/bench.py")
bench = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bench)


def task(identifier, stratum):
    return {"id": identifier, "stratum": stratum, "sha256": identifier, "commit": "fixture-starter",
            "checker_sha256": "fixture-checker", "prompt": "Build the feature.",
            "facts": ["Keep the old route."], "check": "private-check", "goal": "private-goal"}


WORKER = {"agent": "fixture", "model": "fixture-model", "effort": "medium", "version": "1",
          "argv": ["fixture", "serve"], "session_version": "fixture/2"}


@pytest.mark.parametrize("tokens,detail", [
    (10, {"input":10,"output":5}), (3, {"input":4,"output":-1}),
    (3, {"input":True,"output":2}), (8, {"other":8}), (True,None), (0,None),
    (12, []), (7, {"input":7,"cache_read":"unknown"}),
])
def test_arm_and_turn_totals_withhold_unreconciled_usage(tokens,detail):
    usage = dict(tokens=tokens,usage=detail)
    arm = dict(kind="trial",arms={"b":usage})
    start = dict(id="s",kind="workflow-turn-start")
    end = usage | dict(id="f", kind="workflow-turn-finish",start="s")
    for events in ([arm],[start,end], [dict(kind="failed",task={"headless":[usage]})]):
        result = bench.usage(events)
        assert result["calls"] == result["unknown"] == 1
        assert not result["tokens"] and not any(result["usage"].values())


class FakeWorkers:
    def __init__(self, rejects_control=True):
        self.calls = []
        self.rejects_control = rejects_control

    @contextmanager
    def factory(self, fixture, pair, side):
        yield FakeWorker(self.calls, pair, side)

    def grade(self, fixture, workspace):
        return {"feature": True, "retained": not (self.rejects_control and workspace == ("0-0", "a"))}


class FakeWorker:
    def __init__(self, calls, pair, side):
        self.calls, self.workspace = calls, (pair, side)

    def turn(self, phase, prompt):
        self.calls.append((*self.workspace, phase, prompt))
        pair, side = self.workspace
        replies = {"questions": {"questions": ["Which route must stay?"]},
                   "plan": {"steps": [f"Implement {pair} and keep the route."]}, "execute": {}}
        return runner.Done(0, 1), presets.Reply(json.dumps(replies[phase]), 12, None, None,
                                                {"input": 10, "output": 2})

    def assert_planning_unchanged(self):
        assert self.workspace[1] == "a"


@pytest.fixture
def freeze(tmp_path):
    def study(worker=WORKER, limit=6_000_000):
        return paired_session.Study("paired-fixture", [task("target", "gap"), task("sentinel", "no-gap")],
                                    worker, limit, {"BRIEFBENCH_HOME": str(tmp_path)})
    return study


def test_resume_uses_each_persisted_control_plan_and_charges_it_once(freeze):
    controls = FakeWorkers()
    first = freeze()
    assert first.run(controls.factory, controls.grade, controls_only=True) == "controls saved"
    assert len(controls.calls) == 12
    fresh = FakeWorkers()
    resumed = freeze()
    assert resumed.run(fresh.factory, fresh.grade) == "paired"
    assert len(fresh.calls) == 4
    expected = {(pair, phase): prompt for pair, _, phase, prompt in controls.calls}
    for pair, side, phase, prompt in fresh.calls:
        assert (side, phase) == ("b", "execute")
        assert prompt == expected[pair, phase]
        assert "private-check" not in prompt and "private-goal" not in prompt
    used = bench.usage(resumed.records())
    assert (used["calls"], used["tokens"], used["unknown"]) == (16, 192, 0)
    assert resumed.run(fresh.factory, fresh.grade) == "paired" and len(fresh.calls) == 4


def test_duplicate_plan_fields_cannot_reopen_the_fresh_arm(freeze):
    first, workers = freeze(), FakeWorkers()
    first.run(workers.factory, workers.grade, controls_only=True)
    path = first.home / "0-0" / "handoff.json"
    text = path.read_text()
    path.write_text('{"steps":["conflicting step"],'+text.lstrip()[1:])
    assert json.loads(path.read_text()) == json.loads(text)
    with pytest.raises(ConfigError, match="invalid"):
        freeze().run(workers.factory, workers.grade)
    assert len(workers.calls)==12 and all(side=="a" for _,side,_,_ in workers.calls)


def test_no_room_uses_both_grades_and_reuses_saved_controls(freeze):
    first, workers = freeze(), FakeWorkers(rejects_control=False)
    assert first.run(workers.factory, workers.grade) == "no room"
    assert freeze().run(workers.factory, workers.grade) == "no room"
    assert len(workers.calls) == 12 and all(call[1] == "a" for call in workers.calls)


def test_workflow_rejects_a_rewritten_plan_or_frozen_worker(freeze):
    first, workers = freeze(), FakeWorkers()
    first.run(workers.factory, workers.grade, controls_only=True)
    experiment.write_private(first.home / "0-0" / "handoff.json", {"steps": ["another plan"]})
    with pytest.raises(ConfigError, match="differs from the completed control"):
        freeze().run(workers.factory, workers.grade)
    with pytest.raises(ConfigError, match="changed since it was frozen"):
        freeze(WORKER | {"version": "2"}).run(workers.factory, workers.grade)
    assert len(workers.calls) == 12


@pytest.mark.parametrize("state", ["ceiling", "interrupted", "duplicate", "lost-start", "out-of-order"])
def test_stops_survive_reopening_and_share_bench_accounting(freeze, state):
    workers, first = FakeWorkers(), freeze(limit=12)
    if state == "ceiling":
        with pytest.raises(AgentError, match="token ceiling"):
            first.run(workers.factory, workers.grade)
        error, known, unknown = "token ceiling", 12, 0
    else:
        first.freeze()
        scope = {"pair": "0-0", "side": "a", "phase": "questions",
                 "task": {"source": {"id": "target", "sha256": "target"}}}
        started = first.add("workflow-turn-start", scope)
        if state == "duplicate":
            receipt = scope | {"start": started, "tokens": 12, "usage": {"input": 10, "output": 2}}
            first.add("workflow-turn-finish", receipt)
            first.add("workflow-turn-finish", receipt)
        if state in ("lost-start", "out-of-order"):
            reserved = first.log_path.read_bytes()
            first.log_path.write_bytes(b"")
            first.add("workflow-turn-finish", scope | {"start":started, "tokens":5})
            if state == "out-of-order":
                first.log_path.write_bytes(first.log_path.read_bytes()+reserved)
                first.add("workflow-turn-finish", scope | {"start":started, "tokens":5})
        error, known, unknown = "unknown usage", 0, 1
    with pytest.raises(AgentError, match=error):
        freeze(limit=12).run(workers.factory, workers.grade)
    used = bench.usage(log.read_entries(first.log_path))
    assert (used["calls"], used["tokens"], used["unknown"]) == (1, known, unknown)
    assert len(workers.calls) == int(state == "ceiling")


def test_bench_paired_command_plans_before_login_and_reports_both_grades(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("BRIEFBENCH_HOME", str(tmp_path / "records"))
    selected = []
    for index, (kind, feature) in enumerate((("gap", "ratelimit"), ("gap", "paging"), ("gap", "retry"),
                                             ("no-gap", "ratelimit"))):
        folder = tmp_path / str(index)
        folder.mkdir()
        (folder / "key.json").write_text(json.dumps({"feature": feature}))
        selected.append(task(str(index), kind) | {"set": "feature-request/1", "file": str(folder / "task.json")})
    reads = []
    def saved_tasks(recipe, *, archive=False):
        reads.append(archive)
        return selected
    monkeypatch.setattr(bench, "bench_tasks", saved_tasks)
    monkeypatch.setattr(bench.maintenance, "require_review", lambda env: None)
    monkeypatch.setattr(presets.Agent, "find", lambda agent: "scripted")
    host_status = {"version": "fixture-1", "checks": []}
    monkeypatch.setattr(bench.cli, "_version", lambda *args: host_status["version"])

    def ready(name, env):
        host_status["checks"].append(name)
        return presets.AGENTS[name], "scripted"

    monkeypatch.setattr(bench.cli, "_ready", ready)
    workers = FakeWorkers()
    screen = runpy.run_path(str(bench.ROOT / "scripts/paired_screen.py"))
    monkeypatch.setitem(screen["run"].__globals__, "callbacks", lambda *args: (workers.factory, workers.grade))
    monkeypatch.setattr(bench.runpy, "run_path", lambda *args, **kwargs: screen)
    command = ["run", "separate-planning-session"]
    assert bench.main([*command, "--plan"]) == 0
    assert "up to 32 session turns" in capsys.readouterr().out
    assert not host_status["checks"] and not workers.calls
    assert bench.main([*command, "--yes"]) == 0
    assert "F16: paired" in capsys.readouterr().out
    assert len(workers.calls) == 32 and len(host_status["checks"]) == 1
    assert bench.main([*command, "--plan"]) == 0
    assert "up to 0 session turns" in capsys.readouterr().out
    assert bench.main(["board"]) == 0
    assert reads[-1] and not any(reads[:-1])
    output = capsys.readouterr().out
    assert "32 turns, 384 known tokens" in output and "| 0 | 0-0 | A | pass | fail |" in output
    host_status["version"] = "fixture-2"
    assert bench.main([*command, "--yes"]) == 3
    assert "changed since it was frozen" in capsys.readouterr().err
    assert len(workers.calls) == 32 and len(host_status["checks"]) == 1


@pytest.mark.parametrize("staged", [False, True])
def test_shared_callbacks_preserve_the_grader_inputs_and_saved_diff(tmp_path, monkeypatch, staged):
    module = runpy.run_path(str(bench.ROOT / "scripts/paired_screen.py"))
    callbacks = module["callbacks"]
    work, out, task = tmp_path/"work", tmp_path/"result", {"commit":"original"}
    expected, saved = {"feature":True, "retained":False}, []
    grader = tmp_path/"staged.py" if staged else None
    details = ("tree",2,out) if staged else ()
    def session(study, agent, executable, worker, env, output):
        if staged:
            assert output is None
        else:
            output[work] = out
        return "factory"
    def load(script):
        assert script == str(grader or module["GRADER"])
        def grade(agent, executable, env, case, workspace, *info):
            assert (agent, executable, env, case, workspace) == ("worker","path",{},task,work)
            assert info == (details if staged else (out,))
            return expected
        return {"grade":grade}
    monkeypatch.setattr(runpy, "run_path", load)
    monkeypatch.setattr(module["runner"], "save_diff", lambda *args:saved.append(args))
    monkeypatch.setitem(callbacks.__globals__, "session_factory", session)
    factory, check = callbacks(None, "worker", "path", {}, {}, grader)
    assert factory == "factory" and check(task, work, *details) == expected
    assert saved == ([] if staged else [(work,"original",out/"change.diff")])


def test_session_worker_checks_startup_and_uses_each_stages_permissions(tmp_path):
    agent = presets.AGENTS["codex"]
    slots = {"schema_json": "{}", "model": "fixture-model", "effort": "medium"}
    wire = agent.session(tmp_path, slots)
    wire.stage("questions", {"type": "object"})
    wire.message("Original request")
    wire.receive('{"id":1,"result":{}}')
    thread = {"thread": {"id": "fixture-thread"}, "approvalPolicy": "never", "model": "fixture-model",
              "modelProvider": "openai", "reasoningEffort": "medium", "activePermissionProfile": {"id": "briefbench"}}
    event = {"id": 2, "result": thread}
    with pytest.raises(ValueError, match="model, provider or effort"):
        wire.receive(json.dumps(event | {"result": thread | {"modelProvider": "different"}}))
    request = json.loads(wire.receive(json.dumps(event))[0])
    assert request["params"]["permissions"] == "briefbench"
    assert request["params"]["outputSchema"] == {"type": "object"}
    wire.stage("execute", None)
    request = json.loads(wire.message("Build the plan")[0])
    assert request["params"]["permissions"] == "briefbench-execute"
    assert "outputSchema" not in request["params"]


@pytest.mark.parametrize("tools", [("Edit", "Bash"), ("Bash", "Edit")])
def test_private_turn_retains_edit_and_check_order(tmp_path, tools):
    """A claim about the final state needs the order of edits as well as command output."""
    agent = presets.AGENTS[presets.ARTICLE_WORKER]
    wire = agent.interactive_session(tmp_path, dict(role="task-session-worker", panel="batch",
                                                   model="fixture", fixed_schema=False))
    command = "python3 -B sample_preview.py small"
    events = []
    for i, tool in enumerate(tools):
        inputs = {"command":command} if tool == "Bash" else {"file_path":"preview.py"}
        call = dict(type="tool_use", name=tool, id=str(i), input=inputs)
        reply = dict(type="tool_result", tool_use_id=str(i), content="checked" if tool == "Bash" else "edited")
        events.extend([dict(type="assistant", message=dict(content=[call])),
                       dict(type="user", message=dict(content=[reply]))])
    events.append(dict(type="result", result="done"))
    # The stand-in process only echoes the synthetic event stream.
    process = [sys.executable, "-B", "-c", "import sys; sys.stdin.readline(); print(sys.argv[1])",
               "\n".join(map(json.dumps, events))]
    saved = tmp_path / "execute.out"
    session = runner.Conversation(process, tmp_path, os.environ, tmp_path / "host.err", None, protocol=wire)
    try:
        assert session.exchange("test", saved, 10).code == 0
    finally:
        session.close()
    assert [json.loads(line) for line in saved.read_bytes().splitlines()] == events
    assert (command, 0, "checked") in wire.actions


def test_paired_grader_distinguishes_invalid_receipts_from_a_real_value_error():
    from io import BytesIO
    from queue import Queue
    from types import SimpleNamespace
    cls = runpy.run_path(str(bench.ROOT/"scripts/paired_feature.py"))["Channel"]
    channel = cls.__new__(cls)
    channel.process, channel.lines = SimpleNamespace(stdin=BytesIO()), Queue()
    for line in ('{"value":0,"value":1}', '{"value":{"owner":"x","owner":"y"}}', '{"value":1,"other":2}',
                 '{"value":1,"error":"ValueError"}', '{"error":"ValueError","error":"ValueError"}', '[]', '', None):
        channel.lines.put(line)
        with pytest.raises(RuntimeError, match="invalid confined feature output"):
            channel.call("sample")
    channel.lines.put('{"error":"ValueError"}')
    with pytest.raises(ValueError, match="reported ValueError"):
        channel.call("sample")
    channel.lines.put('{"value":false}')
    assert channel.call("sample") is False


def test_paired_grader_loads_the_saved_feature_assertions():
    grader = runpy.run_path(str(bench.ROOT / "scripts/paired_feature.py"))
    assert set(grader["feature"].RUN) == {"ratelimit", "paging", "retry"}
    compile(grader["CHILD"], "<confined-feature-probe>", "exec")


@pytest.mark.parametrize("subtype,denied", [("thinking_tokens",False),("permission_denied",True)])
def test_text_notifications_do_not_swallow_terminal_usage(tmp_path,subtype,denied):
    """A host diagnostic is neither a tool result nor a reason to discard metering."""
    wire = presets.AGENTS[presets.ARTICLE_WORKER].interactive_session(
        tmp_path, dict(role="task-session-worker",panel="reports",model="fixture",fixed_schema=True))
    wire.message("task")
    command=presets.REPORT_CHECK
    notice=dict(type="system",subtype=subtype,message="Host notice",tool_use_id="check")
    answer=dict(action="done",message="Finished")
    events=[
        dict(type="assistant",message=dict(model="fixture",content=[
            dict(type="tool_use",name="Bash",id="check",input=dict(command=command))])),
        notice,
        dict(type="user",message=dict(content=[
            dict(type="tool_result",tool_use_id="check",is_error=denied,content="denied" if denied else "ok")])),
        dict(type="result",session_id="private",usage={k:1 for k in presets._CLAUDE_TURN_COUNTS.values()},
             modelUsage={"fixture":{k:1 for k in presets._CLAUDE_MODEL_COUNTS.values()}},structured_output=answer),
    ]
    raw=[json.dumps(event) for event in events]
    for line in raw[:-1]:
        wire.receive(line)
        assert not wire.finished
    assert wire.finish().reply.tokens is None  # A partial stream cannot be costed from intermediate counters.
    wire.receive(raw[-1])
    assert wire.finished
    reply=wire.reply()
    assert reply.tokens==4 and sum(reply.usage.values())==4
    assert len(wire.actions)==1
    if denied:
        assert "forbidden" in reply.error
        with pytest.raises(ValueError):
            presets.report_trace(["\n".join(raw)])
    else:
        assert not reply.error
        assert presets.report_trace(["\n".join(raw)])==("passed","ok",0,answer,1)


@pytest.mark.parametrize("index", range(3))
def test_feature_channel_replays_authorized_synthetic_reference_and_rejects_starter(tmp_path, index):
    """Exercise each proxy on generated code, without any worker or installed agent."""
    from types import SimpleNamespace
    adapter = runpy.run_path(str(bench.ROOT/"scripts/paired_feature.py"))
    feature = adapter["feature"]
    case = feature.plan(420, "gap", index)
    key = feature.key_of(case)
    for build, expected in [(None, False), (case["decisions"], True)]:
        root = feature.write(tmp_path/str(expected), feature.files(case, build))
        local = SimpleNamespace(root=root, env={}, command=lambda code:[sys.executable,"-B","-I","-c",code,str(root)])
        assert adapter["check"](local, key) is expected


@pytest.mark.parametrize("filename", ["report.py", "preview.py"])
def test_linux_read_only_grader_checks_the_exact_file_before_use(tmp_path, monkeypatch, filename):
    import subprocess
    root = tmp_path.resolve()
    source = root/filename
    source.write_text("# synthetic")
    seen = []
    def probe(command, **kwargs):
        seen.append(command)
        assert kwargs["check"] and kwargs["env"] == {} and kwargs["cwd"] == root
        assert kwargs["stdin"] == subprocess.DEVNULL
        assert (root/"private").exists()
        assert command[0] == "/usr/bin/bwrap" and "--unshare-all" in command and "--clearenv" in command
        assert "--bind" not in command and str(root) not in command
        n = command.index(str(source))
        assert command[n-1] == "--ro-bind" and command[n+1] == "/work/"+filename
        assert "ST_RDONLY" in command[-1] and "write-probe" in command[-1]
    read = Path.read_bytes
    monkeypatch.setattr(subprocess,"run",probe)
    monkeypatch.setattr(Path,"read_bytes",lambda path: b"test" if path.name in ("python3","bwrap") else read(path))
    monkeypatch.setattr(sys,"platform","linux")
    command,work,identity = runner.read_only_python(source)
    assert len(seen)==1 and command==seen[0][:-1] and work=="/work" and len(identity)==2
