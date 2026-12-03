"""Shared feature-request decision sheets with scripted review and clarification."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from briefbench import cli, experiment, log, presets, runner
from briefbench.errors import AgentError
from briefbench.paired_session import digest
from bench import exclusive_bank
from materials import feature_request as feature
from packet_reviewer import conforms

NAME = "feature-spec-review-1"
MODEL = "gpt-6.1-sol"
LIMIT = 1_500_000
FIELDS = {
    "identity": "API key, user or IP address used for counting requests", "n": "maximum request count",
    "w": "counting window in seconds", "over": "over-limit status with Retry-After, or 429-bare without it",
    "health": "whether the health route is limited",
    "size": "page size", "first": "first page number", "past": "result beyond the last page",
    "order": "item ordering, oldest identifier order (id), alphabetical name, or newest date",
    "tries": "maximum total delivery attempts including the first",
    "retried": "retryable responses, with conn meaning connection failure",
    "wait": "fixed or doubling delay", "s": "initial delay in seconds", "after": "handling of Retry-After",
}
TOPICS = {"ratelimit": ("identity", "limit", "over", "health"), "paging": ("size", "first", "past", "order"),
          "retry": ("tries", "retried", "wait", "after")}
FORM = ("Prepare a feature specification for the implementer. Fill in the decision sheet using the request. "
        "Use open for decisions the requester hasn't made available. No implementation is needed.\n")


def obj(properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def decision_schema(kind):
    properties = {}
    for name, options in feature.OPTIONS[kind].items():
        values = dict.fromkeys(str(v) for v in (*options, *feature.WRONG.get(name, ())))
        properties[name] = {"type": "string", "enum": [*values, "open"], "description": FIELDS[name]}
    return obj(properties)


def cases(bank):
    selected = {}
    for path in sorted(bank.glob("*/task.json")):
        task = json.loads(path.read_bytes())
        key = json.loads((path.parent / "key.json").read_bytes())
        slot = key["feature"] if task["stratum"] == "gap" else "complete"
        selected.setdefault(slot, (task, key))
    if set(selected) != {"paging", "ratelimit", "retry", "complete"}:
        raise ValueError("Expected the three incomplete feature families and a complete request.")
    return selected


def grade(spec, key):
    groups = zip(TOPICS[key["feature"]], feature.DECISIONS[key["feature"]], strict=True)
    return {topic: ("correct" if all(spec[k] == str(key["decisions"][k]) for k in fields)
                    else "open" if any(spec[k] == "open" for k in fields) else "wrong")
            for topic, fields in groups}


class Worker:
    def __init__(self, env, tasks):
        self.env = env
        self.agent, self.executable = cli._ready("codex", env)
        self.home = log.data_dir(env) / "campaigns" / NAME
        self.home.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.ledger = log.prepare(env)
        self.secret = presets.secret_values(env)
        manifest = {"renderer": digest(Path(__file__).read_text()), "bank": digest(tasks),
                    "model": MODEL, "effort": "medium", "version": cli._version(self.executable, env), "cap": LIMIT}
        path = self.home / "manifest.json"
        if path.exists() and json.loads(path.read_bytes()) != manifest:
            raise ValueError("The frozen study changed.")
        experiment.write_private(path, manifest)

    def call(self, task, phase, prompt, schema):
        pair = task["id"] + "." + phase
        packet = digest([prompt, schema])
        rows = [r for r in log.read_entries(self.ledger) if r.get("experiment") == NAME]
        calls = log.workflow_calls(rows)
        if any(not c.get("ok") or not c.get("tokens") for c in calls):
            raise AgentError("There is an unfinished or failed call. Inspect its receipt before spending.")
        folder = self.home / pair
        receipt = folder / "receipt.json"
        common = {"experiment": NAME, "pair": pair, "phase": phase, "side": phase, "request_sha256": packet}
        saved = [c for c in calls if c["pair"] == pair]
        if saved:
            data = json.loads(receipt.read_bytes())
            if len(saved) != 1 or saved[0]["receipt_sha256"] != digest(data) or data["request_sha256"] != packet:
                raise ValueError("Saved decision-sheet receipt changed.")
            return data["response"]
        if sum(c["tokens"] for c in calls) >= LIMIT or len(calls) >= 28:
            raise AgentError("Frozen study budget reached.")
        folder.mkdir(mode=0o700, exist_ok=True)
        with TemporaryDirectory(prefix="briefbench-spec-") as temp:
            cwd = Path(temp)
            path = cwd / "format.json"
            path.write_text(json.dumps(schema))
            command = self.agent.argv(self.executable, "answerer", model=MODEL, prompt=prompt,
                                      schema=str(path), schema_json=path.read_text(), work=temp, temp=temp,
                                      deny="[]", effort="medium")
            event = log.header("workflow-turn-start") | common
            log.append(self.ledger, event, self.secret)
            done, = runner.wait([runner.start(command, cwd, presets.agent_env(self.env),
                                              folder / "worker.out", folder / "worker.err")], 150)
        reply = self.agent.parse((folder / "worker.out").read_text(errors="replace"))
        try:
            response = json.loads(reply.text)
        except (ValueError, TypeError):
            response = None
        ok = bool(done.code == 0 and not reply.error and not reply.tool_activity and reply.tokens
                  and (not reply.model or reply.model == MODEL) and conforms(response, schema))
        data = common | {"response": response, "seconds": done.seconds, "tokens": reply.tokens, "usage": reply.usage,
                         "cost_usd": reply.cost_usd, "reported_model": reply.model, "code": done.code, "ok": ok}
        experiment.write_private(receipt, data)
        log.append(self.ledger, log.header("workflow-turn-finish") | common | {
            "ok": ok, "start": event["id"], "seconds": done.seconds, "tokens": reply.tokens, "usage": reply.usage,
            "cost_usd": reply.cost_usd, "receipt_sha256": digest(data)}, self.secret)
        print(pair, "ok" if ok else "stopped", reply.tokens, flush=True)
        if not ok:
            raise AgentError("A worker did not return a metered valid sheet. Inspect the retained receipt.")
        return response


def screen(worker, tasks):
    direct, results = {}, {}
    for slot, (task, key) in tasks.items():
        schema = decision_schema(key["feature"])
        prompt = FORM + task["prompt"]
        direct[slot] = [worker.call(task, phase, prompt, schema) for phase in ("plain1", "plain2")]
        results[slot] = {f"plain{i}": grade(spec, key) for i, spec in enumerate(direct[slot], 1)}
    if all(all(v == "correct" for v in g.values()) for row in results.values() for g in row.values()):
        return results
    for slot, (task, key) in tasks.items():
        row, draft = results[slot], direct[slot][0]
        schema = decision_schema(key["feature"])
        prompt = FORM + task["prompt"]
        revision = prompt + "\nRevise this draft.\n" + json.dumps(draft)
        corrections = [key["sentences"][t] for t, score in row["plain1"].items() if score != "correct"]
        for phase, feedback in [("self_review", []), ("owner_review", corrections)]:
            text = revision + "\nRequester feedback: " + json.dumps(feedback)
            row[phase] = grade(worker.call(task, phase, text, schema), key)
        topics = list(TOPICS[key["feature"]])
        query = obj({"ask_about": {"type": "array", "items": {"type": "string", "enum": topics}}})
        ask = ("You may ask the requester for any missing product decisions before preparing the specification. "
               "Select the topics you need answered, or an empty list. Topic descriptions:\n" +
               json.dumps({t: [FIELDS[f] for f in fs] for t, fs in
                           zip(topics, feature.DECISIONS[key["feature"]], strict=True)}) + "\n" + task["prompt"])
        asked = list(dict.fromkeys(worker.call(task, "questions", ask, query)["ask_about"]))
        row["asked"] = asked
        text = prompt + "\nRequester replies:\n" + json.dumps([key["sentences"][t] for t in asked])
        row["answers_only"] = grade(worker.call(task, "answers_only", text, schema), key)
        planned = obj({"spec": schema, "implementation_plan": {"type": "array", "items": {"type": "string"}}})
        result = worker.call(task, "spec_and_plan", text + "\nWrite the specification and an implementation plan.", planned)
        row["spec_and_plan"] = grade(result["spec"], key)
        row["plan_steps"] = len(result["implementation_plan"])
    return results


def run():
    tasks = cases(log.data_dir(os.environ) / "bench/bench-2-codex/feature-request-1/keys")
    with exclusive_bank({"name": NAME}):
        worker = Worker(os.environ, tasks)
        results = screen(worker, tasks)
        experiment.write_private(worker.home / "grades.json", results)


if __name__ == "__main__":
    run()
