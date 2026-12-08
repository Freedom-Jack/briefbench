"""Run the matched planning-session screen on the existing feature bank."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import sys

from briefbench import cli, paired_session, presets, runner
from briefbench.errors import AgentError, ConfigError, UsageError

ROLE = "task-session-worker"
ID = "separate-planning-session"
GRADER = Path(__file__).with_name("paired_feature.py")


def select(tasks):
    candidates = [task for task in tasks if task["set"] == "feature-request/1"]
    gaps, routine = {}, None
    for task in candidates:
        key = json.loads((Path(task["file"]).parent / "key.json").read_text())
        if task["stratum"] == "gap":
            gaps.setdefault(key["feature"], task)
        elif task["stratum"] == "no-gap" and routine is None:
            routine = task
    if set(gaps) != {"ratelimit", "paging", "retry"} or routine is None:
        raise ConfigError("the paired screen needs the complete saved feature-request bank")
    return [gaps[kind] for kind in ("ratelimit", "paging", "retry")] + [routine]


def worker_settings(recipe, agent, executable, env, *, interactive=False):
    model, effort = recipe["worker"].get("model"), recipe["worker"].get("effort", "medium")
    version = agent.interactive_session.version if interactive and agent.interactive_session else agent.session_version
    if not model or ROLE not in agent.roles or not version:
        raise ConfigError("the session worker needs explicit settings and a supported session protocol")
    if not interactive and "confined-grader" not in agent.roles:
        raise ConfigError("the paired screen requires a confined grader")
    return {"agent": agent.name, "model": model, "effort": effort,
            "version": cli._version(executable, env), "session_version": version,
            "argv": cli._template(agent, executable, ROLE, model, effort),
            "launcher_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "grader_sha256": hashlib.sha256(GRADER.read_bytes()).hexdigest(),
            "grader_python": [str(Path(sys.executable).resolve()), sys.version],
            "timeout_s": round(recipe["timeout_minutes"] * 60)}


class Arm:
    def __init__(self, workspace, conversation, output, timeout, agent, confinement, env):
        self.workspace, self.conversation, self.output, self.timeout = workspace, conversation, output, timeout
        self.agent, self.confinement, self.env = agent, confinement, env

    def turn(self, phase, prompt):
        schema = None
        execution = phase in ("execute", "draft", "revision") or phase.startswith("step-")
        if not execution:
            key = {"questions": "questions", "plan": "steps", "review": "findings"}[phase]
            schema = {"type": "object", "properties": {key: {"type": "array", "items": {"type": "string"}}},
                      "required": [key], "additionalProperties": False}
        self.conversation.protocol.stage("execute" if execution else phase, schema)
        transcript = self.output / f"{phase}.out"
        done = self.conversation.exchange(prompt, transcript, self.timeout)
        reply = self.conversation.protocol.reply()
        actions = self.agent.actions(transcript.read_text(errors="replace"))
        actions += self.conversation.err.read_text(errors="replace")
        if cli._names(actions, self.confinement["deny"], self.confinement["tokens"], self.env):
            reply = presets.Reply(reply.text, reply.tokens, reply.model, "the session named a private location",
                                  reply.usage, reply.cost_usd)
        return done, reply

    @property
    def session_id(self):
        return self.conversation.protocol.thread

    def assert_planning_unchanged(self):
        if runner.changed(self.workspace):
            raise AgentError("the planning session changed its starter")


def session_factory(study, agent, executable, worker, env, output=None):
    @contextmanager
    def factory(task, pair, side, *, purpose=None, schema=None, instructions=None):
        work = runner.add_clones(Path(task["repo"]), task["commit"], cli._runs_folder(env), (side,))[side]
        scratch = runner.temp_folder()
        try:
            folder = study.home / pair / side
            if purpose:
                folder /= purpose
            folder.mkdir(parents=True, exist_ok=True, mode=0o700)
            if output is not None:
                output[work] = folder
            key_folder = Path(task["file"]).parent.parent
            found = cli._confinement({side: work}, {side: scratch}, key_folder, env)
            deny = found[side]["deny"]
            role = "task-interviewer" if schema is not None and not instructions else ROLE
            slots = {k: worker[k] for k in ("model", "effort")} | {
                "schema_json": json.dumps(schema or {}), "fixed_schema": schema is not None,
                "instructions": instructions or "", "temp": str(scratch), "deny": json.dumps(deny),
                "deny_rules": presets.read_deny_rules(deny)}
            command = agent.argv(executable, role, **slots)
            with_env = found["env"] | {"TMPDIR": str(scratch)}
            if agent.temp_env:
                with_env[agent.temp_env] = str(scratch)
            protocol = agent.interactive_session if schema is not None and agent.interactive_session else agent.session
            conv = runner.Conversation(command, work, with_env, folder / "host.err", None, protocol=protocol(work, slots))
            try:
                yield Arm(work, conv, folder, worker["timeout_s"], agent, found[side], env)
            finally:
                conv.close()
        finally:
            shutil.rmtree(work.parent)
            shutil.rmtree(scratch)

    return factory


def callbacks(study, agent, executable, worker, env):
    grade_snapshot = runpy.run_path(str(GRADER))["grade"]
    output = {}
    def grade(task, workspace):
        folder = output[workspace]
        runner.save_diff(workspace, task["commit"], folder / "change.diff")
        return grade_snapshot(agent, executable, env, task, workspace, folder)

    return session_factory(study, agent, executable, worker, env, output), grade


def run(recipe, tasks, args, env, agreed, usage, fallback):
    if recipe["name"] != "bench-2-codex" or args.full or args.anyway or args.limit or args.allow_unknown_usage:
        raise UsageError("use the fixed feature bank and its no-room and usage stops for the paired screen")
    if args.max_tokens and args.max_tokens > recipe["max_tokens"]:
        raise UsageError("the paired screen may only lower the recipe's token ceiling")
    cases = select(tasks)
    agent = presets.AGENTS.get(recipe["worker"]["agent"])
    if not agent or not (executable := agent.find()):
        raise ConfigError("the paired screen's worker CLI is not installed")
    worker = worker_settings(recipe, agent, executable, env)
    study = paired_session.Study(f"{recipe['name']}.{ID}", cases, worker,
                                args.max_tokens or recipe["max_tokens"], env, presets.secret_values(env))
    saved = usage(study.records())
    state = study.progress()
    missing = 3 * state["controls"] + state["fresh"]
    estimate = (f"F16 on {len(cases)} tasks: {state['controls']} retained controls "
                f"and {state['fresh']} fresh executions remain, up to {missing} session turns and "
                f"about {missing * fallback:,} processed tokens before stops. "
                f"Saved usage: {saved['tokens']:,} known tokens and {saved['unknown']} unknown calls.")
    if state["blocked"]:
        print(estimate)
        raise AgentError("the paired screen has a saved usage stop or incomplete arm; review its records")
    if not agreed(args, estimate) or not missing:
        return 0
    checked, executable = cli._ready(worker["agent"], env)
    if worker_settings(recipe, checked, executable, env) != worker:
        raise ConfigError("the paired worker changed after the estimate")
    outcome = study.run(*callbacks(study, checked, executable, worker, env))
    print(f"F16: {outcome}. The bench board shows the saved grades and usage.")
    return 0


def report(recipe, records, usage):
    rows = [row for row in records if row.get("experiment") == f"{recipe['name']}.{ID}"]
    if not rows:
        return ""
    grades = [row for row in rows if row["kind"] == "workflow-arm"]
    totals = usage(rows)
    outcomes = {(row["pair"], row["side"]): all(row["grade"].values()) for row in grades}
    pairs = sorted({pair for pair, side in outcomes if side == "b" and (pair, "a") in outcomes})
    gains = sum(not outcomes[pair, "a"] and outcomes[pair, "b"] for pair in pairs)
    losses = sum(outcomes[pair, "a"] and not outcomes[pair, "b"] for pair in pairs)
    ties = len(pairs) - gains - losses
    out = ["", "## F16 paired planning sessions", "",
           f"{totals['calls']} turns, {totals['tokens']:,} known tokens, {totals['unknown']} unknown calls.", "",
           f"{len(pairs)} complete pairs, {gains} gains, {losses} losses, and {ties} ties.", "",
           "| Task | Pair | Side | Feature | Retained behavior |", "| --- | --- | --- | --- | --- |"]
    for row in grades:
        feature, retained = (("pass" if row["grade"][key] else "fail") for key in ("feature", "retained"))
        out.append(f"| {row['task']['source']['id']} | {row['pair']} | {row['side'].upper()} | {feature} | {retained} |")
    return "\n".join(out) + "\n"
