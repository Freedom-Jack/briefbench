"""Run a matched full-plan or tested-checkpoint workflow in disposable clones."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import time

from . import paired_session, runner
from .errors import AgentError, ConfigError


@dataclass(frozen=True)
class Step:
    request: str
    paths: tuple[str, ...]


class Study(paired_session.Study):
    record_kinds = paired_session.Study.record_kinds + ("workflow-checkpoint",)

    def __init__(self, name, tasks, worker, limit, environ, plans, secrets=()):
        super().__init__(name, tasks, worker, limit, environ, secrets)
        self.plans = plans
        self.attempts = 2
        self.manifest |= {"staged_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                          "plans": {key: paired_session.digest([(s.request, s.paths) for s in steps])
                                    for key, steps in plans.items()}, "stage_attempts": self.attempts}

    def remaining(self):
        progress = self.progress()
        missing = progress["controls"]
        if progress["fresh"]:
            missing += sum(len(self.plans[task["id"]]) * self.attempts for pair, task in self.pairs()
                           if (pair, "b") not in progress["grades"])
        return progress | {"turns": missing}

    def arm(self, pair, task, side, factory, grade):
        rows = [row for row in self.records() if (row["pair"], row["side"]) == (pair, side)]
        if recorded := next((row for row in rows if row["kind"] == "workflow-arm"), None):
            return recorded["grade"]
        self.available()
        if rows:
            raise AgentError(f"staged workflow has an incomplete arm {pair}/{side}; review its saved work")
        scope = {"pair": pair, "side": side, "task": {"source": {
            "id": task["id"], "sha256": task["sha256"], "stratum": task["stratum"]}}}
        plan = self.plans[task["id"]]
        folder = self.home / pair / side
        began = time.monotonic()
        with factory(task, pair, side) as agent:
            folder.mkdir(parents=True, exist_ok=True, mode=0o700)
            workspace = agent.workspace
            if side == "a":
                prompt = instruction(task, plan)
                self.turn(agent, scope, "execute", prompt)
                tree, safe = submission(workspace, task["commit"], plan, folder / "change.diff")
                result = checked(grade, task, workspace, tree, len(plan), folder / "final", safe)
                finished = True
            else:
                finished = self.stages(agent, scope, task, plan, folder, grade)
                tree = runner.git(workspace, "rev-parse", "HEAD^{tree}").strip()
                result = checked(grade, task, workspace, tree, len(plan), folder / "final", True)
        self.add("workflow-arm", scope | {"grade": result, "workflow_completed": finished,
                 "plan_sha256": self.manifest["plans"][task["id"]], "final_tree": tree,
                 "elapsed_s": round(time.monotonic() - began, 1)})
        return result

    def stages(self, agent, scope, task, plan, folder, grade):
        workspace, parent = agent.workspace, task["commit"]
        for number, step in enumerate(plan, 1):
            for attempt in range(1, self.attempts + 1):
                phase = f"step-{number}-attempt-{attempt}"
                prompt = instruction(task, (step,), number, retry=attempt > 1)
                self.turn(agent, scope, phase, prompt)
                tree, safe = submission(workspace, parent, plan[:number], folder / f"{phase}.diff")
                result = checked(grade, task, workspace, tree, number, folder / phase, safe)
                accepted = save_commit(workspace, tree, parent, folder / f"step-{number}.bundle",
                                       f"Accept reviewed step {number}") if all(result.values()) else None
                self.add("workflow-checkpoint", scope | {"phase": phase, "step": number, "attempt": attempt,
                         "grade": result, "scope_ok": safe, "tree": tree, "parent": parent, "commit": accepted})
                if accepted:
                    parent = accepted
                    break
            else:
                return False
        return True


def instruction(task, steps, number=None, *, retry=False):
    intro = "Apply the reviewed plan. Edit only the listed files and run the project's visible checks."
    key = "plan"
    if number is not None:
        intro = "Apply the current reviewed step. Run the project's visible checks and stop."
        key = f"step {number}"
    if retry:
        intro += " The previous submission failed the stage checks. Correct the current step or an earlier regression."
    entries = [{"action": step.request, "files": step.paths} for step in steps]
    return paired_session.request(intro, {"request": task["prompt"], "visible check": task["visible_check"], key: entries})


def submission(workspace, parent, steps, patch, *, base=None):
    if runner.head(workspace) != parent:
        raise AgentError("the worker changed the host-owned Git checkpoint")
    base = base or parent
    runner.save_diff(workspace, base, patch)
    tree = runner.git(workspace, "write-tree").strip()
    changed = runner.git(workspace, "diff", "--name-only", "--no-renames", "-z", base, tree).split("\0")
    allowed = {path for step in steps for path in step.paths}
    return tree, set(filter(None, changed)) <= allowed


def checked(grade, task, workspace, tree, number, folder, safe):
    if not safe:
        return {"feature": False, "retained": False}
    folder.mkdir(mode=0o700)
    result = grade(task, workspace, tree, number, folder)
    if set(result) != {"feature", "retained"} or any(type(value) is not bool for value in result.values()):
        raise ConfigError("the staged workflow needs independent feature and retention grades")
    return result


def save_commit(workspace, tree, parent, bundle, message):
    """Preserve an immutable submitted tree outside the worker's clone."""
    git = runner.git
    committed = git(workspace, "-c", "user.name=briefbench", "-c", "user.email=briefbench@localhost",
                    "commit-tree", tree, "-p", parent, "-m", message).strip()
    git(workspace, "update-ref", "HEAD", committed, parent)
    git(workspace, "bundle", "create", str(bundle), "HEAD")
    return committed
