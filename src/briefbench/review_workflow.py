"""Compare continuing and fresh reviews of one saved worker draft."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import time

from . import experiment, paired_session, runner, staged_workflow
from .errors import AgentError, ConfigError
from .redact import scrub

DRAFT = "Implement the original request within the allowed paths. Keep existing behavior and run the visible check."
REVIEW = ("Review the saved diff as code under review and use the original request. Do not edit. "
          "Return findings that identify a concrete defect or regression risk, with its location, "
          "trigger and consequence. Return an empty findings list if you found none.")
REVISE = ("Use the original request and independently verify the review findings. Fix supported issues within "
          "the allowed paths, preserve existing behavior and run the visible check.")


def file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Study(paired_session.Study):
    record_kinds = paired_session.Study.record_kinds + ("workflow-draft",)

    def __init__(self, name, tasks, worker, limit, environ, plans, secrets=()):
        super().__init__(name, tasks, worker, limit, environ, secrets)
        self.plans = plans
        self.manifest |= {"review_sha256": file_digest(Path(__file__)),
                          "snapshot_sha256": file_digest(Path(staged_workflow.__file__)),
                          "case_inputs": {task["id"]: paired_session.digest({
                              "visible_check": task["visible_check"],
                              "allowed": [step.paths for step in plans[task["id"]]],
                          }) for task in tasks}}

    def remaining(self):
        state = self.progress()
        if state["fresh"] and not state["blocked"]:
            for pair, task in self.pairs():
                if (pair, "a") in state["grades"] and (pair, "b") not in state["grades"]:
                    self.load_draft(pair, task)
        return state | {"turns": 3 * state["controls"] + 2 * state["fresh"]}

    def arm(self, pair, task, side, factory, grade):
        rows = [row for row in self.records() if (row["pair"], row["side"]) == (pair, side)]
        if completed := next((row for row in rows if row["kind"] == "workflow-arm"), None):
            return completed["grade"]
        self.available()
        if rows:
            raise AgentError(f"review workflow has an incomplete arm {pair}/{side}; review its saved work")
        scope = {"pair": pair, "side": side, "task": {"source": {
            "id": task["id"], "sha256": task["sha256"], "stratum": task["stratum"]}}}
        folder = self.home / pair / side
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        plan = self.plans[task["id"]]
        base = {"request": task["prompt"], "visible_check": task["visible_check"],
                "allowed_paths": sorted({path for step in plan for path in step.paths})}
        began = time.monotonic()
        if side == "a":
            with factory(task, pair, side, purpose="writer") as writer:
                self.turn(writer, scope, "draft", paired_session.request(DRAFT, base))
                snapshot = self.save_draft(writer, task, scope, grade, folder)
                review_prompt = review_request(base, snapshot)
                findings, reviewer = self.review(writer, scope, snapshot, review_prompt, retained=True)
        else:
            snapshot = self.load_draft(pair, task)
            review_prompt = review_request(base, snapshot)
            if snapshot["review_sha256"] != paired_session.digest(review_prompt):
                raise ConfigError("the fresh reviewer received a different request")
            with factory(self.draft_task(task, snapshot), pair, side, purpose="reviewer") as agent:
                findings, reviewer = self.review(agent, scope, snapshot, review_prompt, retained=False)
        if scrub(json.dumps(findings), self.secrets) != json.dumps(findings):
            raise AgentError("review findings contained a protected value")
        experiment.write_private(folder / "findings.json", findings)
        with factory(self.draft_task(task, snapshot), pair, side, purpose="revision") as reviser:
            verify_tree(reviser.workspace, snapshot)
            self.turn(reviser, scope, "revision", paired_session.request(REVISE, base | {"findings": findings}))
            revision_id = session(reviser)
            prior = {snapshot["writer_session"], reviewer}
            if side == "b":
                control = next(row for row in self.records() if row["pair"] == pair and row["side"] == "a"
                               and row["kind"] == "workflow-arm")
                prior.add(control["revision_session"])
            if revision_id in prior:
                raise AgentError("the revision did not use an independent session")
            tree, safe = staged_workflow.submission(reviser.workspace, snapshot["commit"], plan,
                                                   folder / "final.diff", base=task["commit"])
            (folder / "revision.diff").write_bytes(runner.git(reviser.workspace, "diff", "--binary",
                                                             snapshot["commit"], tree, binary=True))
            result = staged_workflow.checked(grade, task, reviser.workspace, tree, len(plan), folder / "final", safe)
        self.add("workflow-arm", scope | {"grade": result, "draft_grade": snapshot["grade"],
                 "draft_tree": snapshot["tree"], "final_tree": tree, "review_sha256": paired_session.digest(review_prompt),
                 "findings_sha256": paired_session.digest(findings), "finding_count": len(findings),
                 "reviewer_session": reviewer, "revision_session": revision_id,
                 "elapsed_s": round(time.monotonic() - began, 1)})
        return result

    def save_draft(self, writer, task, scope, grade, folder):
        workspace = writer.workspace
        plan = self.plans[task["id"]]
        diff = folder / "draft.diff"
        tree, safe = staged_workflow.submission(workspace, task["commit"], plan, diff)
        result = staged_workflow.checked(grade, task, workspace, tree, len(plan), folder / "initial", safe)
        bundle = folder / "draft.bundle"
        commit = staged_workflow.save_commit(workspace, tree, task["commit"], bundle, "Freeze submitted draft for review")
        snapshot = {"grade": result, "tree": tree, "commit": commit, "base": task["commit"], "diff_sha256": file_digest(diff),
                    "bundle_sha256": file_digest(bundle), "writer_session": session(writer)}
        self.add("workflow-draft", scope | snapshot)
        return snapshot | {"bundle": bundle, "diff": diff}

    def load_draft(self, pair, task):
        rows = [row for row in self.records() if row["pair"] == pair and row["side"] == "a"]
        drafts = [row for row in rows if row["kind"] == "workflow-draft"]
        controls = [row for row in rows if row["kind"] == "workflow-arm"]
        bundle = self.home / pair / "a" / "draft.bundle"
        diff = bundle.with_suffix(".diff")
        if (len(drafts) != 1 or len(controls) != 1 or not bundle.is_file() or not diff.is_file()
                or drafts[0]["task"]["source"]["sha256"] != task["sha256"]
                or drafts[0]["base"] != task["commit"] or drafts[0]["tree"] != controls[0]["draft_tree"]
                or file_digest(bundle) != drafts[0]["bundle_sha256"] or file_digest(diff) != drafts[0]["diff_sha256"]):
            raise ConfigError("the saved draft differs from the completed review control")
        return drafts[0] | {"bundle": bundle, "diff": diff, "review_sha256": controls[0]["review_sha256"]}

    def draft_task(self, task, snapshot):
        if file_digest(snapshot["bundle"]) != snapshot["bundle_sha256"]:
            raise ConfigError("the saved draft bundle changed")
        return task | {"repo": str(snapshot["bundle"]), "commit": snapshot["commit"]}

    def review(self, agent, scope, snapshot, prompt, *, retained):
        verify_tree(agent.workspace, snapshot)
        raw = self.turn(agent, scope, "review", prompt)
        reviewer = session(agent)
        if (reviewer == snapshot["writer_session"]) != retained:
            raise AgentError("the review used the wrong session context")
        verify_tree(agent.workspace, snapshot)
        return paired_session.response(raw, "findings"), reviewer


def session(agent):
    if not agent.session_id:
        raise AgentError("the worker session did not report its identity")
    return paired_session.digest(agent.session_id)


def review_request(base, snapshot):
    diff = snapshot["diff"].read_bytes()
    if hashlib.sha256(diff).hexdigest() != snapshot["diff_sha256"]:
        raise ConfigError("the saved review diff changed")
    return paired_session.request(REVIEW, base | {"diff": diff.decode("utf-8", errors="replace")})


def verify_tree(workspace, snapshot):
    if (runner.head(workspace) != snapshot["commit"] or runner.changed(workspace)
            or runner.git(workspace, "rev-parse", "HEAD^{tree}").strip() != snapshot["tree"]
            or runner.git(workspace, "rev-parse", "HEAD^").strip() != snapshot["base"]):
        raise AgentError("the review or revision did not preserve the saved draft at its required boundary")
