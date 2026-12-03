"""Capture one fresh, tool-free chat and reserve and reconcile every turn in the shared ledger."""
from contextlib import suppress
import hashlib
import json
from pathlib import Path
import shutil
import time

from briefbench import cli, experiment, log, paired_session, presets, runner
from briefbench.errors import AgentError, ConfigError
from briefbench.redact import scrub

ROLE = "system-chat"


def worker_settings(agent, executable, settings, timeout, environ):
    model, effort = settings.get("model"), settings.get("effort")
    if not model or not effort or ROLE not in agent.roles or not agent.chat_stream or not agent.chat_version:
        raise ConfigError("chat capture needs a streaming worker with a fixed model and effort")
    version = cli._version(executable, environ)
    if not version:
        raise ConfigError("the streaming worker did not report a version")
    return {"agent": agent.name, "model": model, "effort": effort, "version": version,
            "stream_version": agent.chat_version, "timeout_s": timeout,
            "argv": agent.argv(executable, ROLE, model=model, effort=effort, system_prompt="{system_prompt}"),
            "capture_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


class Capture:
    """Used after subscription login and scope approval, under the bench's exclusive pool lock."""

    def __init__(self, name, worker, agent, environ, limit):
        if worker["agent"] != agent.name or worker["stream_version"] != agent.chat_version or limit <= 0:
            raise ConfigError("chat capture has incompatible worker settings or a nonpositive usage limit")
        self.name, self.worker, self.agent = experiment.check_name(name), worker, agent
        self.environ, self.limit = environ, limit
        self.secrets = presets.secret_values(environ)
        self.ledger = log.data_dir(environ) / log.LOG_NAME
        self.home = self.ledger.parent / "bench" / self.name

    def records(self):
        if not self.ledger.exists():
            return []
        return [row for row in log.read_entries(self.ledger) if row.get("experiment") == self.name]

    def add(self, kind, fields):
        row = log.header(kind) | {"experiment": self.name} | fields
        log.append(self.ledger, row, self.secrets)
        return row["id"]

    def available(self, variant, active=None):
        if reason := usage_stop(self.records(), variant, self.limit, active):
            raise AgentError(reason)

    def session(self, task, pair, variant, system_prompt, *, comparison):
        pair, variant = experiment.check_name(pair), experiment.check_name(variant)
        experiment.check_name(comparison)
        if comparison == "neutral" or variant not in ("neutral", comparison):
            raise ConfigError("chat capture needs a control or treatment in the selected comparison")
        scope = {"pair": pair, "side": variant, "chat_comparison": comparison,
                 "system_sha256": hashlib.sha256(system_prompt.encode()).hexdigest(), "task": {"source": {
            key: task[key] for key in ("id", "set", "sha256", "stratum")}}}
        folder = self.home / "captures" / pair / variant
        if folder.exists() or any((row.get("pair"), row.get("side")) == (pair, variant) for row in self.records()):
            raise ConfigError("this chat session already has saved work")
        self.available(comparison)
        turns = frozen_turns(task)
        argv = self.worker["argv"]
        command = self.agent.argv(argv[0], ROLE, model=self.worker["model"], effort=self.worker["effort"],
                                  system_prompt=system_prompt)
        if command != [system_prompt if item == "{system_prompt}" else item for item in argv]:
            raise ConfigError("the chat worker command changed after planning")
        log.prepare(self.environ)
        folder.mkdir(parents=True, mode=0o700)
        workspace = runner.temp_folder()
        scratch = runner.temp_folder()
        try:
            conf = cli._confinement({"a": workspace / "work"}, {"a": scratch}, Path(task["file"]).parent, self.environ)
            env = conf["env"] | {"TMPDIR": str(scratch)}
            if self.agent.temp_env:
                env[self.agent.temp_env] = str(scratch)
            work = workspace / "work"
            work.mkdir()
            stream = self.agent.chat_stream(self.worker["model"], time.monotonic)
            conversation = runner.Conversation(command, work, env, folder / "host.err", stream)
            try:
                replies = [self.turn(conversation, stream, folder, scope, index, prompt, comparison)
                           for index, prompt in enumerate(turns, 1)]
            finally:
                conversation.close()
                redact_file(folder / "host.err", self.secrets)
        finally:
            shutil.rmtree(workspace)
            shutil.rmtree(scratch)
        transcript = [{"turn": prompt, "reply": reply} for prompt, reply in zip(turns, replies, strict=True)]
        experiment.write_private(folder / "transcript.json", transcript)
        self.add("workflow-chat-capture", scope | {"turns": len(turns),
                 "transcript_sha256": paired_session.digest(transcript)})
        return transcript

    def turn(self, conversation, stream, folder, scope, index, prompt, comparison):
        self.available(comparison, active=(scope["pair"], scope["side"]))
        fields = scope | {"phase": f"reply-{index}"}
        start = self.add("workflow-turn-start", fields)
        out = folder / f"turn-{index}.jsonl"
        stream.begin()
        try:
            done = conversation.exchange(self.agent.message(prompt), out, self.worker["timeout_s"])
            observed = stream.finish()
        finally:
            redact_file(out, self.secrets)
        reply = observed.reply
        self.add("workflow-turn-finish", fields | {
            "start": start, "seconds": done.seconds, "first_text_seconds": observed.first_text_seconds,
            "tokens": reply.tokens, "usage": reply.usage, "cost_usd": reply.cost_usd, "model": reply.model,
            "auxiliary_tokens": observed.auxiliary_tokens, "complete": done.code == 0 and not reply.error,
        })
        if done.code != 0 or reply.error or reply.tokens is None:
            raise AgentError("chat capture stopped during a metered turn; inspect the private receipt")
        if scrub(reply.text, self.secrets) != reply.text:
            raise AgentError("chat capture produced a protected value")
        return reply.text


def frozen_turns(task):
    path = Path(task["file"]).with_name("turns.json")
    expected = task.get("checker_dependencies_sha256", {}).get(path.name)
    try:
        raw = path.read_bytes()
        case = json.loads(raw)
    except (OSError, ValueError) as error:
        raise ConfigError("the frozen chat turns are unavailable or invalid") from error
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ConfigError("the frozen chat turns changed")
    turns = case.get("turns") if isinstance(case, dict) else None
    if (not isinstance(turns, list) or len(turns) != 3 or turns[0] != task["prompt"]
            or not all(isinstance(turn, str) and turn.strip() for turn in turns)):
        raise ConfigError("chat capture needs the three frozen user turns")
    return turns


def usage_stop(records, variant, limit, active=None):
    relevant = [row for row in records if row.get("side") in ("neutral", variant)]
    calls = log.workflow_calls(relevant)
    if any(row.get("tokens") is None for row in calls):
        return "chat comparison stopped for unknown worker usage"
    if sum(row["tokens"] for row in calls) >= limit:
        return "chat comparison reached its token ceiling"
    started = {(row["pair"], row["side"]) for row in relevant if row["kind"] == "workflow-turn-start"}
    completed = {(row["pair"], row["side"]) for row in relevant if row["kind"] == "workflow-chat-capture"}
    if started - completed - {active}:
        return "chat comparison stopped after an incomplete session"
    return None


def redact_file(path, secrets):
    if secrets:
        with suppress(FileNotFoundError):
            text = path.read_text(errors="replace")
            cleaned = scrub(text, secrets)
            if text != cleaned:
                path.write_text(cleaned)
