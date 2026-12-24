from contextlib import contextmanager
import json
from types import SimpleNamespace

import pytest

from briefbench import log, presets, runner, staged_workflow
from briefbench.errors import AgentError, ConfigError
from briefbench.staged_workflow import Step


class ScriptedWorker:
    def __init__(self, workspace, side, calls, no_room, unknown):
        self.workspace, self.side, self.calls = workspace, side, calls
        self.no_room, self.unknown = no_room, unknown

    def turn(self, phase, prompt):
        self.calls.append((self.side, phase, prompt, runner.head(self.workspace)))
        if phase == "execute" and self.no_room or phase == "step-2-attempt-2":
            (self.workspace / "first.py").write_bytes(b"first fixed\n")
            (self.workspace / "second.py").write_bytes(b"second fixed\n")
        elif phase == "step-1-attempt-1":
            (self.workspace / "first.py").write_bytes(b"first fixed\n")
        elif phase == "step-2-attempt-1":
            (self.workspace / "first.py").write_bytes(b"first regressed\n")
            (self.workspace / "second.py").write_bytes(b"second fixed\n")
        tokens = None if phase == self.unknown else 10
        return runner.Done(0, 1), presets.Reply("done", tokens, None, None)


@pytest.fixture
def case(tmp_path):
    repo = tmp_path / "starter"
    repo.mkdir()
    git = runner.git
    git(repo, "init", "-q")
    for name in ("first.py", "second.py", "test_feature.py"):
        (repo / name).write_bytes(b"starter\n")
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=fixture", "-c", "user.email=fixture@example.test", "commit", "-qm", "Starter")
    start = runner.head(repo)
    task = {"id": "fixture", "stratum": "gap", "sha256": "task-sha", "commit": start, "prompt": "Repair both.",
            "checker_sha256": "checker-sha", "check": "hidden checker", "goal": "hidden answer",
            "visible_check": "python -B -m unittest"}
    steps = (Step("Repair the first component.", ("first.py",)), Step("Repair the second component.", ("second.py",)))
    settings = {"agent": "fixture", "model": "fixture-model", "effort": "medium", "version": "1",
                "argv": ["fixture"], "session_version": "fixture/2"}
    calls = []

    def study(*, limit=600, plan=steps):
        return staged_workflow.Study("staged-fixture", [task], settings, limit,
                                     {"BRIEFBENCH_HOME": str(tmp_path / "private")}, {"fixture": plan})

    def factory(*, no_room=False, unknown=None):
        @contextmanager
        def open_worker(_, pair, side):
            work = runner.add_clones(repo, start, tmp_path / "clones", (side,))[side]
            yield ScriptedWorker(work, side, calls, no_room, unknown)
        return open_worker

    def grade(task, work, tree, number, output):
        first = git(work, "show", f"{tree}:first.py")
        second = git(work, "show", f"{tree}:second.py")
        return {"feature": first == "first fixed\n" and (number == 1 or second == "second fixed\n"),
                "retained": git(work, "show", f"{tree}:test_feature.py") == "starter\n"}

    return SimpleNamespace(study=study, factory=factory, grade=grade, calls=calls, start=start, repo=repo, task=task)


def test_stages_grade_cumulative_tree_and_recover_after_rejected_change(case, tmp_path):
    study = case.study()
    assert study.remaining()["turns"] == 10
    assert study.run(case.factory(), case.grade) == "paired"
    attempts = [row for row in study.records() if row["kind"] == "workflow-checkpoint"]
    accepted, rejected, repaired = attempts[:3]
    assert accepted["commit"] and not rejected["commit"] and repaired["commit"]
    assert accepted["commit"] == rejected["parent"] == repaired["parent"] == case.calls[4][3]
    assert study.home.joinpath("0-0", "b", "step-2-attempt-1.diff").read_bytes()
    bundle = study.home / "0-0" / "b" / "step-1.bundle"
    recovered = tmp_path / "recovered"
    runner.git(tmp_path, "clone", str(bundle), str(recovered))
    assert runner.head(recovered) == accepted["commit"]
    assert runner.git(recovered, "rev-parse", "HEAD^{tree}").strip() == accepted["tree"]
    assert (recovered / "first.py").read_text() == "first fixed\n"
    prompts = [json.loads(call[2].split("\n\n", 1)[1]) for call in case.calls]
    assert prompts[0]["plan"] == prompts[2]["step 1"] + prompts[3]["step 2"]
    assert all("hidden" not in call[2] for call in case.calls)
    assert sum(call["tokens"] for call in log.workflow_calls(study.records())) == 80
    assert study.run(case.factory(), case.grade) == "paired" and len(case.calls) == 8


def test_no_room_stops_before_any_staged_turn(case):
    study = case.study()
    assert study.run(case.factory(no_room=True), case.grade) == "no room"
    assert study.remaining()["turns"] == 0
    assert case.study().run(case.factory(), case.grade) == "no room" and len(case.calls) == 2
    with pytest.raises(ConfigError, match="changed since it was frozen"):
        case.study(plan=(Step("Other plan", ("second.py",)),)).remaining()


@pytest.mark.parametrize("stop", ["unknown", "ceiling"])
def test_stop_preserves_metered_checkpoint_and_never_retries_unknown_turn(case, stop):
    study = case.study(limit=30 if stop == "ceiling" else 600)
    factory = case.factory(unknown="step-2-attempt-1" if stop == "unknown" else None)
    with pytest.raises(AgentError, match="token ceiling" if stop == "ceiling" else "during step-2-attempt-1"):
        study.run(factory, case.grade)
    attempts = [row for row in study.records() if row["kind"] == "workflow-checkpoint"]
    assert len(attempts) == 1 and attempts[0]["commit"]
    assert sum(call.get("tokens", 0) for call in log.workflow_calls(study.records())) == 30
    assert study.remaining()["blocked"]
    count = len(case.calls)
    with pytest.raises(AgentError, match="token ceiling|unknown usage"):
        study.run(factory, case.grade)
    assert len(case.calls) == count


def test_tree_rejects_changes_outside_the_current_reviewed_step(case, tmp_path):
    work = runner.add_clones(case.repo, case.start, tmp_path / "clones", ("b",))["b"]
    (work / "test_feature.py").write_text("tampered\n")
    tree, safe = staged_workflow.submission(work, case.start, (Step("First", ("first.py",)),), tmp_path / "edit.diff")
    assert tree and not safe and runner.head(work) == case.start
