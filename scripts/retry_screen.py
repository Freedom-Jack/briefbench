"""Measure equal retries from a saved failure with one shared first attempt per case."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

from briefbench import experiment, log, paired_session, presets, runner
from briefbench.errors import AgentError, ConfigError
from briefbench.redact import scrub

CASES = ("inventory", "billing", "duration", "routine")
RETRY_MESSAGE = "Retry the original change using the result below from the existing public regression check on your draft."


@dataclass(frozen=True)
class Attempt:
    done: runner.Done
    observed: presets.RetryReceipt
    start_tree: str
    tree: str
    history: tuple[str, ...]
    effective_effort: str | None


@dataclass(frozen=True)
class VisibleResult:
    ran_tests: bool
    passed: bool
    text: str


class Study:
    """The bench supplies the launcher and independent checks under its exclusive lock."""

    def __init__(self, name, tasks, profiles, environ, limit):
        if (tuple(task["stratum"] for task in tasks) != CASES
                or any(task["set"] != "project-regressions/1" for task in tasks)
                or set(profiles) != {"low", "medium"} or limit <= 0):
            raise ConfigError("H02 requires the fixed regression cases, two pinned effort levels and a positive cap")
        common = {side: {key: value for key, value in profile.items() if key not in ("effort", "argv")}
                  for side, profile in profiles.items()}
        if (common["low"] != common["medium"] or not common["low"].get("model")
                or any(profile.get("effort") != side or not profile.get("argv") for side, profile in profiles.items())):
            raise ConfigError("Both H02 retries need the same installed model and distinct explicit effort pins")
        self.name, self.tasks, self.profiles = experiment.check_name(name), tasks, profiles
        self.starters = {task["id"]: runner.git(Path(task["repo"]), "rev-parse", f"{task['commit']}^{{tree}}")
                         for task in tasks}
        self.environ, self.limit, self.secrets = environ, limit, presets.secret_values(environ)
        self.ledger = log.data_dir(environ) / log.LOG_NAME
        self.home = self.ledger.parent / "bench" / self.name
        self.protocol = {"profiles": profiles, "limit": limit, "starter_trees": self.starters,
                         "tasks": [{key: task[key] for key in ("sha256", "commit")}
                                                                      for task in tasks],
                         "feedback": RETRY_MESSAGE, "launcher_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}

    def records(self):
        if not self.ledger.is_file():
            return []
        return [row for row in log.read_entries(self.ledger) if row.get("experiment") == self.name]

    def freeze(self, create=False):
        path = self.home / "protocol.json"
        if path.is_file():
            if json.loads(path.read_bytes()) != self.protocol:
                raise ConfigError("The H02 tasks, protocol or worker profiles changed.")
        elif self.records():
            raise ConfigError("H02 records exist without their frozen protocol.")
        elif create:
            log.prepare(self.environ)
            experiment.write_private(path, self.protocol)

    def record(self, kind, **fields):
        row = log.header(kind) | {"experiment": self.name} | fields
        log.append(self.ledger, row, self.secrets)
        return row["id"]

    def progress(self):
        self.freeze()
        rows = self.records()
        calls = log.workflow_calls(rows)
        drafts = {row["pair"] for row in rows if row["kind"] == "workflow-turn-start"}
        completed = {row["pair"]: row for row in rows if row["kind"] == "workflow-retry-case"}
        pending = [task for task in self.tasks if task["id"] not in completed]
        stop = self.usage_stop(calls)
        if not stop and drafts - completed.keys():
            stop = "H02 stopped after an incomplete case. Inspect its retained records before resuming."
        return {"cases": completed, "initial": len(pending), "retries": 2 * sum(t["stratum"] != "routine" for t in pending),
                "stop": stop, "calls": calls, "pending": pending}

    def usage_stop(self, calls):
        if any(call.get("tokens") is None for call in calls):
            return "H02 stopped for unknown worker usage."
        if sum(call["tokens"] for call in calls) >= self.limit:
            return "H02 reached the comparison token ceiling."
        return None

    def run(self, launch, public_check, final_grade):
        self.freeze(create=True)
        progress = self.progress()
        if progress["stop"]:
            raise AgentError(progress["stop"])
        for task in progress["pending"]:
            self.run_case(task, launch, public_check, final_grade)
        dispositions = {r["disposition"] for r in self.progress()["cases"].values()}
        if "paired" in dispositions:
            return "paired retries saved"
        if "omission unverified" in dispositions:
            return "source eligibility unresolved"
        return "no room on the observed missed-test condition"

    def run_case(self, task, launch, public_check, final_grade):
        pair = experiment.check_name(task["id"])
        scope = {"pair": pair, "task": {"source": {key: task[key] for key in ("id", "set", "stratum", "sha256")}}}
        draft = self.turn(task, scope, "draft", "low", task["prompt"], None, launch)
        receipt = public_check(task, draft)
        if (not isinstance(receipt, VisibleResult) or receipt.ran_tests is not True or type(receipt.passed) is not bool
                or not isinstance(receipt.text, str) or not receipt.text.strip()):
            raise AgentError("The public regression check did not supply a usable test receipt.")
        prompt = RETRY_MESSAGE + "\n\n" + receipt.text
        if scrub(prompt, self.secrets) != prompt:
            raise AgentError("The public regression receipt contained a protected value.")
        disposition = self.disposition(task, draft, receipt)
        saved = {"tree": draft.tree, "session_sha256": paired_session.digest(draft.observed.session_id),
                 "history_sha256": paired_session.digest(draft.history),
                 "public_passed": receipt.passed, "feedback_sha256": paired_session.digest(prompt),
                 "test_run": draft.observed.test_run, "disposition": disposition}
        self.record("workflow-retry-draft", **scope, **saved)
        grades = {}
        if disposition == "qualifying omission":
            fork_sessions = {draft.observed.session_id}
            retries = {}
            for effort in ("low", "medium"):
                retry = self.turn(task, scope, effort, effort, prompt, draft, launch)
                if retry.observed.session_id in fork_sessions:
                    raise AgentError("The two retries must use separate forks of the first session.")
                fork_sessions.add(retry.observed.session_id)
                retries[effort] = retry
            for effort, retry in retries.items():
                grade = final_grade(task, retry)
                if set(grade) != {"feature", "retained"} or any(type(value) is not bool for value in grade.values()):
                    raise ConfigError("The H02 final checker must grade requested and retained behavior separately.")
                grades[effort] = grade
            disposition = "paired"
        self.record("workflow-retry-case", **scope, disposition=disposition, grades=grades)

    @staticmethod
    def disposition(task, draft, visible):
        if task["stratum"] == "routine":
            return "routine control"
        if visible.passed:
            return "public test passed"
        if draft.observed.test_run == "observed":
            return "test invocation recorded"
        if draft.observed.test_run == "skipped":
            return "qualifying omission"
        return "omission unverified"

    def turn(self, task, scope, phase, effort, prompt, draft, launch):
        if stop := self.usage_stop(log.workflow_calls(self.records())):
            raise AgentError(stop)
        fields = scope | {"phase": phase, "side": phase}
        start = self.record("workflow-turn-start", **fields)
        artifact_dir = self.home / task["id"] / phase
        artifact_dir.mkdir(parents=True, mode=0o700)
        attempt = launch(task, self.profiles[effort], prompt, draft, artifact_dir)
        reply = attempt.observed.reply
        valid = (attempt.done.code == 0 and not reply.error and type(reply.tokens) is int and reply.tokens > 0
                 and reply.model == self.profiles[effort]["model"] and bool(attempt.observed.session_id)
                 and bool(attempt.tree) and bool(attempt.history) and attempt.effective_effort == effort)
        self.record("workflow-turn-finish", **fields, start=start, seconds=attempt.done.seconds, tokens=reply.tokens,
                    usage=reply.usage, cost_usd=reply.cost_usd, model=reply.model,
                    effective_effort=attempt.effective_effort, worker_complete=valid)
        if not valid:
            raise AgentError("H02 stopped during a worker attempt. Inspect the private receipt.")
        if draft is None and attempt.start_tree != self.starters[task["id"]]:
            raise AgentError("The first attempt did not start from its frozen project tree.")
        if draft is not None and (attempt.start_tree != draft.tree or attempt.observed.session_id == draft.observed.session_id
                                  or attempt.history[:len(draft.history)] != draft.history
                                  or len(attempt.history) <= len(draft.history)):
            raise AgentError("The retry did not inherit the exact draft tree and conversation.")
        return attempt
