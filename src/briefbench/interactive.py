"""Shared interactive controls and explicitly invoked prompt-like treatments."""
from __future__ import annotations

from contextlib import contextmanager, ExitStack
import hashlib
import json
from pathlib import Path
import sys
import time

from . import cli, experiment, log, paired_session, presets, runner, treatments
from .errors import AgentError, ConfigError, UsageError

CAP = 3
TRANSPORT = """Work on the user's task in this workspace. You may ask the requester questions when needed.
Up to {remaining} more questions can receive answers. Continue in this session after each answer.
Report questions with action ask, completion with done, or a skill's final handoff with handoff.
For a handoff put the complete outside note and fenced brief in message. Set trigger to prompt-only or
host-switch for handoff and none otherwise. Set activated only if a candidate tactic actually applied."""
_FIELDS = {"action": {"enum": ["ask", "done", "handoff"], "type": "string"},
           "questions": treatments.QUESTIONS_SCHEMA["properties"]["questions"],
           "message": {"type": "string"}, "trigger": {"enum": ["none", "prompt-only", "host-switch"], "type": "string"},
           "activated": {"type": "boolean"}}
SCHEMA = {"type": "object", "additionalProperties": False, "properties": _FIELDS, "required": list(_FIELDS)}

def skill_text(skill):
    """Load only prompt material. No helper is installed or launched."""
    root, parts = Path(skill["path"]), [treatments._skill_text(skill)]
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if treatments._SKIPPED.intersection(relative.parts):
            continue
        if path.is_symlink():
            raise UsageError("Interactive candidates must contain their own prompt text.")
        if path.is_file() and path != root / "SKILL.md":
            if (relative.parent == Path("agents") and path.suffix in (".yaml", ".yml")
                    or relative.as_posix() in ("LICENSE", "LICENSE.txt")):
                continue
            if path.suffix.lower() != ".md":
                raise UsageError("Interactive candidates support Markdown prompt material only.")
            parts.extend([str(relative), path.read_text(encoding="utf-8")])
    treatments.check_unchanged(skill)
    return "\n\n".join(parts)

def action(text):
    try:
        data = json.loads(text)
        if (not isinstance(data, dict) or set(data) != set(_FIELDS)
                or data["action"] not in _FIELDS["action"]["enum"] or type(data["activated"]) is not bool
                or data["trigger"] not in _FIELDS["trigger"]["enum"] or not isinstance(data["message"], str)
                or not isinstance(data["questions"], list)
                or not all(isinstance(q, str) and q.strip() for q in data["questions"])
                or bool(data["questions"]) != (data["action"] == "ask")
                or (data["trigger"] != "none") != (data["action"] == "handoff")):
            raise ValueError
    except (ValueError, TypeError):
        raise AgentError("Invalid interactive worker response.") from None
    return data

def handoff(reply, allowed):
    text = reply["message"]
    block = treatments._FENCED.search(text)
    note = text[:block.start()].strip() if block else ""
    if (not allowed or reply["trigger"] != allowed["trigger"] or not note
            or allowed.get("required_note_text", "") not in note
            or not block["body"].strip() or text[block.end():].strip()):
        raise AgentError("Unverified handoff trigger or missing outside note and fenced brief.")
    return {"trigger": allowed["trigger"], "note": note, "brief": block["body"], "message": text}

def task_key(task):
    return paired_session.digest([task[k] for k in ("sha256", "commit", "checker_sha256")])

def allowed_handoff(rule, task, worker, skill):
    if not skill or not rule:
        return None
    if rule.get("prompt_only_quote") and rule["prompt_only_quote"] in task["prompt"]:
        return {"trigger": "prompt-only"}
    switch = rule.get("verified_switch")
    pinned = rule.get("skill_sha256"), rule.get("host"), rule.get("version")
    if pinned == (skill["sha256"], worker["agent"], worker["version"]) and isinstance(switch, str) and switch.strip():
        return {"trigger": "host-switch", "required_note_text": switch}
    return None

class Study(paired_session.Study):
    record_kinds = ("workflow-turn-start", "workflow-turn-finish", "interactive-assigned", "interactive-result")

    def __init__(self, name, worker, limit, env):
        self.name, self.environ, self.limit = experiment.check_name(name), env, limit
        self.log_path = log.data_dir(env) / log.LOG_NAME
        self.home = self.log_path.parent / "bench" / "interactive" / self.name
        self.secrets = presets.secret_values(env)
        files = (Path(__file__), Path(paired_session.__file__), Path(presets.__file__), Path(cli.__file__),
                 Path(treatments.__file__), Path(runner.__file__))
        self.manifest = {"name": name, "worker": worker, "estimand": "interactive",
                         "question_cap": CAP, "requester": treatments.answers_sha256(),
                         "answerer": {"agent": worker["agent"], "model": worker["model"], "effort": worker["effort"],
                                      "argv": cli._template(cli.AGENTS[worker["agent"]], worker["argv"][0], "answerer",
                                                            worker["model"], worker["effort"])},
                         "protocol_sha256": paired_session.digest([hashlib.sha256(p.read_bytes()).hexdigest() for p in files])}

    @contextmanager
    def metered(self, scope, phase, role, stats):
        self.available()
        fields = scope | {"phase": phase, "role": role}
        if meter := getattr(self, "meter", None):
            fields["allowance_before"] = meter()
        start = self.add("workflow-turn-start", fields)
        stats["role_turns"] = stats.get("role_turns", 0) + 1
        begin, receipt = time.monotonic(), {}
        try:
            yield receipt
        finally:
            tokens = receipt.get("tokens")
            known = type(tokens) is int and tokens > 0
            self.add("workflow-turn-finish", fields | {"start": start, "seconds": round(time.monotonic() - begin, 3),
                     "actual_model": receipt.get("model"), "usage": receipt.get("usage"),
                     "cost_usd": receipt.get("cost_usd"), "tokens": tokens if known else None})
            if meter:
                meter(fields["allowance_before"], start, scope)
        if not known:
            raise AgentError(f"Unknown usage during {role}; the pool is stopped.")

    def run_arm(self, task, side, skill, factory, agent_pair, *, retry=False, allowed=None):
        self.freeze()
        source = {k: task[k] for k in ("id", "sha256", "set", "stratum", "commit", "checker_sha256")}
        pair = task_key(task)
        scope = {"pair": pair, "side": side, "task": {"source": source}}
        repair = retry and self.manifest.get("route_repair", {}).get("case") == task["id"]
        rows = [r for r in self.records() if r["side"] == side and
                (r["pair"] == pair or repair and r["task"]["source"]["id"] == task["id"])]
        completed = [r for r in rows if r["kind"] == "interactive-result"]
        assigned = sum(r["kind"] == "interactive-assigned" for r in rows)
        if assigned != len(completed):
            raise AgentError("Interrupted interactive assignment; review its receipts before continuing.")
        if completed and completed[-1]["status"] == "complete" and not (
                repair and len(completed)==1 and not completed[0]["resolved"]):
            return completed[-1]
        self.available()
        if completed and not retry:
            raise AgentError("A metered assignment failed; inspect it before an explicit retry.")
        scope.update(attempt=assigned + 1, token_ceiling=self.limit)
        stats = {"invoked": False, "activated": None, "path": None, "questions": 0, "resolved": False}
        self.add("interactive-assigned", scope | {"skill_sha256": skill and skill["sha256"],
                 "skill_version": skill and skill["version"], "allowed_handoff": allowed})
        try:
            with ExitStack() as stack:
                self.execute(task, scope, stats, skill, factory, agent_pair, allowed, stack)
        except (Exception, KeyboardInterrupt) as exc:
            failure = ("interrupted" if isinstance(exc, KeyboardInterrupt) else "agent" if isinstance(exc, AgentError)
                       else "configuration" if isinstance(exc, (ConfigError,UsageError)) else "other")
            self.add("interactive-result", scope | stats | {"status":"failed", "failure":failure, "error":str(exc)})
            if isinstance(exc, OSError):
                raise AgentError(f"Interactive operation failed: {exc}") from exc
            raise
        result = scope | stats | {"status": "complete"}
        self.add("interactive-result", result)
        return result

    def execute(self, task, scope, stats, skill, factory, agent_pair, allowed, stack):
        side, pair = scope["side"], scope["pair"]
        copy = side.startswith("B1-")
        text = skill_text(skill) if skill and not copy else ""

        prompt = task.get("treatment", task["prompt"])
        mode = task.get("delivery", "interactive")
        assess = getattr(self, "assess", None)
        attempt = f"attempt-{scope['attempt']}"
        turns, sessions = 0, {}

        def exchange(request, role):
            nonlocal turns
            turns += 1
            phase = f"{role}-{turns}"
            with self.metered(scope, phase, role, stats) as receipt:
                if role not in sessions:
                    instructions = None
                    if role == "worker" and mode == "interactive":
                        instructions = TRANSPORT.format(remaining=CAP - stats["questions"])
                        if text:
                            instructions += "\n\nInvoked skill:\n" + text
                    schema = SCHEMA if role == "worker" else treatments.INTERVIEW_SCHEMA
                    if role == "worker" and mode != "interactive":
                        schema = None
                        if mode == "unattended":
                            instructions = "No requester is available. Complete the request without asking questions."
                    session = stack.enter_context(factory(task, pair, side, purpose=f"{attempt}/{role}",
                                                          schema=schema, instructions=instructions))
                    sessions[role] = session
                    if role == "worker" and task.get("setup"):
                        setup, = runner.wait([runner.start(task["setup"], session.workspace, presets.agent_env(self.environ),
                                               session.output / "setup.log")], cli.TIMEOUT_S["setup"])
                        if setup.code != 0:
                            raise AgentError("The frozen worker setup failed.")
                session = sessions[role]
                if role == "preparer":
                    session.output = self.home / pair / side / attempt / "preparer" / phase
                    session.output.mkdir(mode=0o700)
                experiment.write_private(session.output / f"{phase}.request.json", request)
                stage = "discovery" if mode == "discovery" else f"step-{turns}" if role == "worker" else "questions"
                done, reply = session.turn(stage, request)
                receipt.update(tokens=reply.tokens, usage=reply.usage, cost_usd=reply.cost_usd, model=reply.model)
                if session.session_id:
                    stats["invoked"] = True
                if done.code != 0 or reply.error:
                    raise AgentError(f"{phase} failed: {reply.error or done.code}")
            return reply.text

        def answer(questions, folder):
            stats["questions"] += len(questions)
            if stats["questions"] > CAP:
                raise AgentError("The shared question cap was exceeded.")
            if not task["facts"]:
                found = [("", []) for q in questions]
            elif assess:
                request = treatments.answer_request(task["prompt"], task["facts"], questions)
                with self.metered(scope, f"answers-{turns}", "requester", stats) as receipt:
                    with factory(task, pair, side, purpose=f"{attempt}/requester-{turns}",
                                 schema=treatments.ANSWERS_SCHEMA) as requester:
                        experiment.write_private(requester.output / "request.json", request)
                        done, reply = requester.turn("questions", request)
                        receipt.update(tokens=reply.tokens, usage=reply.usage, model=reply.model, cost_usd=reply.cost_usd)
                        if done.code != 0 or reply.error or requester.conversation.protocol.actions:
                            raise AgentError("The independent requester did not finish without tools.")
                    found = treatments.stand_in_answers(reply.text, questions, task["facts"])
            else:
                payload = {"prompt": task["prompt"], "headless": []}
                role = {"answerer": self.manifest["answerer"]}
                console = cli.Console(None, sys.stdout, sys.stderr, self.secrets)
                with self.metered(scope, f"answers-{turns}", "requester", stats) as receipt:
                    try:
                        replies = cli._stand_in(payload, role, {"answerer": agent_pair}, questions, task["facts"],
                                                folder, self.environ, console, turns, effort=role["answerer"]["effort"], metered=True)
                    finally:
                        if payload["headless"]:
                            receipt.update(payload["headless"][-1])
                found = [replies[q] for q in questions]
            stats.setdefault("fact_ids", []).extend(ids for _, ids in found)
            return [{"q": q, "a": response} for q, (response, _) in zip(questions, found)]

        if copy:
            treatments.check_unchanged(skill)
            recent = []
            while True:
                questions, brief = treatments.interview(skill, prompt, recent, lambda request: exchange(request, "preparer"))
                prep = sessions["preparer"]
                prep.assert_planning_unchanged()
                if brief:
                    prompt = brief
                    break
                recent = answer(questions, prep.output)
            stats["preparation_questions"] = stats["questions"]
            if assess and task.get("transfer"):
                stats.update(path="copy", **assess(task, prep, brief, "copy"))
                return
            stack.close()
        if assess and mode != "interactive":
            final = exchange(prompt, "worker")
            stats.update(path="copy" if copy else mode, **assess(task, sessions["worker"], final, "done"))
            return
        while True:
            reply = action(exchange(prompt, "worker"))
            session = sessions["worker"]
            if skill and not copy:
                stats["activated"] = bool(stats["activated"] or reply["activated"])
            if reply["action"] == "ask":
                prompt = treatments._answers(answer(reply["questions"], session.output))
                continue
            stats["observed_ask"] = stats["questions"] > stats.get("preparation_questions", 0)
            if assess:
                stats.update(path="copy" if copy else reply["action"],
                             **assess(task, session, reply["message"], reply["action"]))
                stats["trigger"] = reply["trigger"]
                if text and (task.get("transfer") or reply["action"] == "handoff"):
                    try:
                        handoff(reply, allowed)
                        stats["verified_handoff"] = True
                    except AgentError:
                        stats["verified_handoff"] = False
                return
            if reply["action"] == "handoff":
                if not text or runner.changed(session.workspace):
                    raise AgentError("Only an unedited same-session candidate may stop for handoff.")
                stats.update(path="B", handoff=handoff(reply, allowed))
                return
            stats["path"] = "copy" if copy else "A"
            break
        modified = runner.restore_protected(session.workspace, task["commit"], task["protected"])
        runner.save_diff(session.workspace, task["commit"], session.output / "change.diff")
        done, = runner.wait([runner.start(task["check"], session.workspace, presets.agent_env(self.environ),
                                          session.output / "check.log")], cli.TIMEOUT_S["check"])
        if done.code not in (0, 1):
            raise AgentError("The independent task check did not finish normally.")
        if metrics := task.get("check_metrics"):
            try:
                reported = json.loads(runner.tail(session.output / "check.log", 1))
            except ValueError:
                reported = {}
            stats["check_metrics"] = {k: reported[k] for k in metrics
                                      if isinstance(reported, dict) and type(reported.get(k)) is bool}
            if task.get("strict_check_metrics") and set(stats["check_metrics"]) != set(metrics):
                raise AgentError("The independent task check omitted a required metric.")
        stats.update(resolved=done.code == 0 and not modified, protected_changed=bool(modified))

def report(rows):
    """All assignments and attempts stay visible, including ones interrupted before their result."""
    for side in dict.fromkeys(row["side"] for row in rows):
        own = [row for row in rows if row["side"] == side]
        assigned = [r for r in own if r["kind"] == "interactive-assigned"]
        results = [r for r in own if r["kind"] == "interactive-result"]
        tasks = {r["pair"] for r in assigned}
        print(f"{side} (interactive): {len(tasks)} assigned tasks, {len(assigned)} attempts; "
              f"invoked {sum(r['invoked'] for r in results)}/{len(assigned)} attempts, "
              f"resolved {len({r['pair'] for r in results if r['resolved']})}/{len(tasks)} tasks.")
        first = [r for r in results if r["attempt"] == 1]
        print(f"  First-attempt resolutions {sum(r['resolved'] for r in first)}/{len(tasks)}; "
              f"{sum(r['status'] == 'failed' for r in results)} failed, {len(assigned) - len(results)} interrupted.")
        for row in results:
            prep = row.get("preparation_questions")
            split = f" (Brief {prep}, worker {row['questions'] - prep})" if prep is not None else ""
            print(f"  {row['task']['source']['id']} attempt {row['attempt']}: {row['status']}, "
                  f"path {row['path']}, activation (self-report) {row['activated']}, "
                  f"questions {row['questions']}{split}, resolved {row['resolved']}, protected edits {row.get('protected_changed', 'unknown')}")
        for role in dict.fromkeys(r["role"] for r in own if r["kind"] == "workflow-turn-start"):
            calls = log.workflow_calls([r for r in own if r.get("role") == role])
            seconds = sum(r["seconds"] for r in own if r["kind"] == "workflow-turn-finish" and r["role"] == role)
            print(f"  {role}: {len(calls)} turns, {sum(c.get('tokens') or 0 for c in calls)} known tokens, "
                  f"{sum(c.get('tokens') is None for c in calls)} unknown, "
                  f"{seconds:.2f}s recorded")
