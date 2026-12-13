"""Persistent pairing and accounting for a shared-plan session comparison."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import experiment, log
from .errors import AgentError, ConfigError
from .redact import scrub

QUESTIONS = "Inspect the project without editing. Return your questions about the original request."
PLAN = "Plan the original work without editing. Use the requester clarifications and return actionable steps."
EXECUTE = "Implement the original request using the clarifications and plan. Preserve existing behavior."

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def request(instruction, value):
    return instruction + "\n\n" + json.dumps(value, sort_keys=True, ensure_ascii=False)

def response(text, key, *, required=False):
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if (not isinstance(data, dict) or set(data) != {key} or not isinstance(data[key], list)
            or (required and not data[key]) or any(not isinstance(x, str) or not x.strip() for x in data[key])):
        raise AgentError(f"invalid {key} response from the worker session")
    return data[key]

class Study:
    """Run under the bench's exclusive control-pool lock, using confined worker and grader callbacks."""

    record_kinds = ("workflow-turn-start", "workflow-turn-finish", "workflow-arm")

    def __init__(self, name, tasks, worker, limit, environ, secrets=()):
        if not any(task["stratum"] == "gap" for task in tasks) or limit <= 0:
            raise ConfigError("paired sessions need a target task and a positive token ceiling")
        if (not all(isinstance(worker.get(k), str) and worker[k] for k in
                    ("agent", "model", "effort", "version", "session_version"))
                or not worker.get("argv")):
            raise ConfigError("paired sessions need explicit worker, command and protocol settings")
        self.name, self.tasks, self.limit, self.secrets = experiment.check_name(name), tasks, limit, secrets
        self.environ = environ
        self.log_path = log.data_dir(environ) / log.LOG_NAME
        self.home = self.log_path.parent / "bench" / "paired" / self.name
        self.manifest = {
            "name": name, "worker": worker, "limit": limit, "repeats": 2,
            "renderer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "tasks": [{k: task[k] for k in ("sha256", "commit", "stratum", "checker_sha256")} for task in tasks],
        }

    def freeze(self, *, create=True):
        if create:
            log.prepare(self.environ)
        repair = self.manifest.get("route_repair")
        path = self.home / ("route-repair.json" if repair else "experiment.json")
        if log.linked(path):
            raise ConfigError("Refusing a linked experiment manifest")
        if path.exists():
            if json.loads(path.read_bytes()) != self.manifest:
                raise ConfigError("paired session experiment changed since it was frozen")
        elif self.records() and not repair:
            raise ConfigError("paired session records exist without their frozen experiment")
        elif create:
            experiment.write_private(path, self.manifest)

    def records(self):
        entries = log.read_entries(self.log_path) if self.log_path.exists() else []
        return [row for row in entries if row.get("experiment") == self.name
                and row.get("kind") in self.record_kinds]

    def add(self, kind, fields):
        row = log.header(kind) | {"experiment": self.name} | fields
        log.append(self.log_path, row, self.secrets)
        return row["id"]

    def available(self):
        calls = log.workflow_calls(self.records())
        if any(call.get("tokens") is None for call in calls):
            raise AgentError("paired workflow stopped for unknown usage")
        if sum(call["tokens"] for call in calls) >= self.limit:
            raise AgentError("paired workflow reached its token ceiling")

    def pairs(self):
        return [(f"{index}-{repeat}", task) for index, task in enumerate(self.tasks)
                for repeat in range(self.manifest["repeats"])]

    def progress(self):
        self.freeze(create=False)
        rows = self.records()
        grades = {(row["pair"], row["side"]): row["grade"] for row in rows if row["kind"] == "workflow-arm"}
        pairs = self.pairs()
        controls = [pair for pair, _ in pairs if (pair, "a") not in grades]
        fresh = [pair for pair, _ in pairs if (pair, "b") not in grades]
        if not controls and all(all(grades[pair, "a"].values()) for pair, task in pairs if task["stratum"] == "gap"):
            fresh = []
        blocked = any((row["pair"], row["side"]) not in grades for row in rows)
        if controls or fresh:
            try:
                self.available()
            except AgentError:
                blocked = True
        return {"controls": len(controls), "fresh": len(fresh), "blocked": blocked, "grades": grades}

    def turn(self, agent, scope, phase, prompt):
        self.available()
        fields = scope | {"phase": phase}
        start = self.add("workflow-turn-start", fields)
        done, reply = agent.turn(phase, prompt)
        self.add("workflow-turn-finish", fields | {"start": start, "seconds": done.seconds, "tokens": reply.tokens,
                 "usage": reply.usage, "cost_usd": reply.cost_usd})
        if done.code != 0 or reply.error or type(reply.tokens) is not int or reply.tokens <= 0:
            raise AgentError(f"paired workflow stopped during {phase}; review the saved turn")
        return reply.text

    def run(self, factory, grade, *, controls_only=False):
        self.freeze()
        pairs = self.pairs()
        a = [self.arm(pair, task, "a", factory, grade) for pair, task in pairs]
        if all(row["feature"] and row["retained"] for (pair, task), row in zip(pairs, a) if task["stratum"] == "gap"):
            return "no room"
        if controls_only:
            return "controls saved"
        for pair, task in pairs:
            self.arm(pair, task, "b", factory, grade)
        return "paired"

    def arm(self, pair, task, side, factory, grade):
        records = self.records()
        completed = {(row["pair"], row["side"]): row for row in records if row["kind"] == "workflow-arm"}
        if (pair, side) in completed:
            return completed[pair, side]["grade"]
        self.available()
        if any(row["pair"] == pair and row["side"] == side for row in records):
            raise AgentError(f"paired workflow has an incomplete arm {pair}/{side}; review its saved work")
        scope = {"pair": pair, "side": side, "task": {"source": {
            "id": task["id"], "sha256": task["sha256"], "stratum": task["stratum"]}}}
        handoff_path = self.home / pair / "handoff.json"
        facts = {"request": task["prompt"], "clarifications": task["facts"]}
        if side == "b":
            control = completed[pair, "a"]
            handoff = json.loads(handoff_path.read_text()) if handoff_path.is_file() else None
            if digest(handoff) != control["handoff_sha256"]:
                raise ConfigError("saved planning handoff differs from the completed control")
            prompt = request(EXECUTE, handoff)
            if digest(prompt) != control["execution_sha256"]:
                raise ConfigError("fresh execution differs from the retained execution request")
        with factory(task, pair, side) as agent:
            if side == "a":
                response(self.turn(agent, scope, "questions", request(QUESTIONS, task["prompt"])), "questions")
                steps = response(self.turn(agent, scope, "plan", request(PLAN, facts)), "steps", required=True)
                agent.assert_planning_unchanged()
                handoff = facts | {"steps": steps}
                text = json.dumps(handoff)
                if scrub(text, self.secrets) != text:
                    raise AgentError("planning handoff contained a protected value")
                experiment.write_private(handoff_path, handoff)
                prompt = request(EXECUTE, handoff)
            self.turn(agent, scope, "execute", prompt)
            result = grade(task, agent.workspace)
        if set(result) != {"feature", "retained"} or any(type(value) is not bool for value in result.values()):
            raise ConfigError("paired workflow needs independent feature and retention grades")
        self.add("workflow-arm", scope | {"grade": result, "handoff_sha256": digest(handoff),
                 "execution_sha256": digest(prompt)})
        return result
