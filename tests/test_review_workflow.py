from contextlib import contextmanager
import json
from pathlib import Path
import runpy
from types import SimpleNamespace

import pytest

from briefbench import log, presets, review_workflow, runner
from briefbench.errors import AgentError, ConfigError
from briefbench.staged_workflow import Step


class Worker:
    def __init__(self, repo, side, purpose, calls, *, all_pass, unknown, edit_review):
        self.workspace = repo
        self.session_id = str(repo)
        self.side, self.purpose, self.calls = side, purpose, calls
        self.all_pass, self.unknown, self.edit_review = all_pass, unknown, edit_review

    def turn(self, phase, prompt):
        git = runner.git
        tree = git(self.workspace, "rev-parse", "HEAD^{tree}").strip()
        self.calls.append((self.side, self.purpose, phase, prompt, tree, self.session_id))
        path = self.workspace / "app.py"
        if phase == "draft":
            path.write_bytes(b"draft\n")
        if phase == "revision" and (self.side == "b" or self.all_pass):
            path.write_bytes(b"fixed\n")
        if phase == "review" and self.edit_review:
            path.write_bytes(b"changed in review\n")
        findings = ["app.py returns a draft result"] if self.side == "b" and phase == "review" else []
        tokens = None if (self.side, phase) == self.unknown else 10
        return runner.Done(0, 1), presets.Reply(json.dumps({"findings": findings}), tokens, None, None)


@pytest.fixture
def case(tmp_path, repo):
    start = runner.head(repo)
    task = {"id": "fixture", "stratum": "gap", "sha256": "task-sha", "commit": start, "repo": str(repo),
            "prompt": "Repair the feature.", "visible_check": "python -B -m unittest", "checker_sha256": "key-sha",
            "goal": "hidden grading goal", "check": "hidden check code"}
    plan = {"fixture": (Step("Private selection notes", ("app.py",)),)}
    settings = {"agent": "fixture", "model": "fixture-model", "effort": "medium", "version": "1",
                "argv": ["fixture"], "session_version": "fixture/2"}
    calls = []

    def study(limit=600):
        return review_workflow.Study("review-fixture", [task], settings, limit,
                                     {"BRIEFBENCH_HOME": str(tmp_path / "private")}, plan)

    def factory(*, all_pass=False, unknown=None, edit_review=False):
        @contextmanager
        def open_worker(material, pair, side, *, purpose):
            work = runner.add_clones(Path(material["repo"]), material["commit"], tmp_path / "work", (side,))[side]
            yield Worker(work, side, purpose, calls, all_pass=all_pass, unknown=unknown, edit_review=edit_review)
        return open_worker

    def grade(_, work, tree, steps, output):
        return {"feature": runner.git(work, "show", f"{tree}:app.py") == "fixed\n", "retained": True}

    return SimpleNamespace(study=study, factory=factory, grade=grade, calls=calls)


def test_shared_draft_survives_resumption_and_is_metered_once(case):
    study = case.study()
    assert study.remaining()["turns"] == 10
    assert study.run(case.factory(), case.grade, controls_only=True) == "controls saved"
    assert case.study().remaining()["turns"] == 4
    assert case.study().run(case.factory(), case.grade) == "paired"
    assert case.study().remaining()["turns"] == 0
    assert len(case.calls) == 10
    draft, a_review, a_revision = case.calls[:3]
    b_review, b_revision = case.calls[6:8]
    assert a_review[3] == b_review[3]
    assert "diff --git a/app.py b/app.py" in a_review[3]
    assert len({call[4] for call in (a_review, a_revision, b_review, b_revision)}) == 1
    assert draft[5] == a_review[5] and len({call[5] for call in (a_review, a_revision, b_review, b_revision)}) == 4
    assert "app.py returns a draft result" not in a_revision[3] and "app.py returns a draft result" in b_revision[3]
    assert all("hidden" not in call[3] and "Private selection notes" not in call[3] for call in case.calls)
    rows = study.records()
    assert sum(row["kind"] == "workflow-draft" for row in rows) == 2
    assert sum(call["tokens"] for call in log.workflow_calls(rows)) == 100
    screen = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/review_screen.py"))
    public = [row | {"experiment": f"{screen['BANK']}.{screen['ID']}"} for row in rows]
    report = screen["report"](public, lambda _: {"calls": 10, "tokens": 100, "unknown": 0})
    assert "2 shared drafts, 2 pairs, 2 gains, 0 losses" in report


def test_all_passing_self_reviews_stop_fresh_work(case):
    study = case.study()
    assert study.run(case.factory(all_pass=True), case.grade) == "no room"
    assert study.remaining()["turns"] == 0
    assert len(case.calls) == 6 and all(call[0] == "a" for call in case.calls)


@pytest.mark.parametrize("extension", ["bundle", "diff"])
def test_changed_draft_blocks_any_fresh_reviewer(case, extension):
    study = case.study()
    study.run(case.factory(), case.grade, controls_only=True)
    draft = study.home / "0-0" / "a" / f"draft.{extension}"
    draft.write_bytes(draft.read_bytes() + b"changed")
    with pytest.raises(ConfigError, match="saved draft differs"):
        case.study().remaining()
    with pytest.raises(ConfigError, match="saved draft differs"):
        case.study().run(case.factory(), case.grade)
    assert len(case.calls) == 6


@pytest.mark.parametrize("failure", ["usage", "edit", "ceiling"])
def test_review_stops_before_opening_a_revision(case, failure):
    study = case.study(limit=10 if failure == "ceiling" else 600)
    factory = case.factory(unknown=("a", "review") if failure == "usage" else None, edit_review=failure == "edit")
    match = {"usage": "during review", "edit": "did not preserve the saved draft", "ceiling": "token ceiling"}
    with pytest.raises(AgentError, match=match[failure]):
        study.run(factory, case.grade)
    assert study.remaining()["blocked"]
    assert len(case.calls) == (1 if failure == "ceiling" else 2)
    calls = log.workflow_calls(study.records())
    assert [call.get("tokens") for call in calls] == ({"usage": [10, None], "edit": [10, 10], "ceiling": [10]}[failure])
