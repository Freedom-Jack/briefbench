"""Vendor-specific settings: the only module that names vendors, their agent CLIs, the folders those CLIs use or
their key variables. The rest of briefbench runs an agent CLI through an `Agent`, without knowing which one.

Flags were checked on 2026-11-03 against Claude Code 2.1.309 and Codex 0.166 (docs/design.md, "Sources"). The
asker role, added on 2026-11-05, reuses the rewriter's read-only tools and the judge's schema flags. On 2026-11-06 a task-worker
role was added, checked against Claude Code 2.1.317: the worker of experiments scored by the check alone, confined so
it can't read the answer key, the records or the other arm. Its stream-json output ends with the same result object
that json prints, so one parser reads both. On 2026-11-09 each arm got its own temporary folder, checked live against
2.1.317: before, both arms' sandboxes used the one temporary folder that every Claude Code session on the machine
shares, and in one pilot trial an arm ran a script the other had just written there. On 2026-11-10 came the stand-in
requester (answerer), which answers a skill's questions from a task file's facts, and confined forms of the skill's
two headless calls for task files (task-asker, task-rewriter).
"""
from __future__ import annotations

import glob
import json
import os
import re
import shlex
import shutil
import tomllib
from dataclasses import dataclass, replace
from math import isfinite
from pathlib import Path
from time import monotonic
from typing import Callable, Mapping
from uuid import UUID

from .redact import MIN_SECRET

# briefbench never uses these. It removes them from every agent CLI's environment, so the CLI runs on your
# subscription login instead of billing an API account, and it scrubs their values from what it prints and logs.
KEY_ENVS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CODEX_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY",
            "OPENAI_API_KEY")
# Also removed: what would send a CLI to another endpoint or billing account, and the marks of a Claude Code
# session that briefbench may itself be running in. A token from `claude setup-token` is a plan login, so it stays.
_ROUTING = ("ANTHROPIC_BASE_URL", "OPENAI_BASE_URL", "CLAUDECODE")
_KEEP = ("CLAUDE_CODE_OAUTH_TOKEN",)
SKILL_DIRS = ("~/.claude/skills/brief", "~/.agents/skills/brief")    # where `brief` looks, in order
# Where agent CLIs keep other sessions' transcripts and scratch files on this machine, which can hold a study's seed or
# answers: an arm of a task-file trial may not read them. {uid} is your user id. /tmp/claude-{uid} is the temporary
# folder that Claude Code sessions share; a task worker gets a folder of its own instead (Agent.temp_env).
PRIVATE_PLACES = ("~/.claude/projects", "~/.codex/sessions", "/tmp/claude-{uid}", "/private/tmp/claude-{uid}")
# Claude Code's sandbox for the task-worker, checked against 2.1.317 on 2026-11-06: every shell command is allowed and
# runs inside an OS sandbox that confines writes to the working folder and the arm's own temporary folder, and blocks
# reads of the {deny} folders (the data folder, the keys, the other arm's folders, the bench's own source and
# PRIVATE_PLACES), for the Read tool as well. It fails closed if the sandbox can't start.
# Allowing Bash outright matters: without it, commands Claude Code can't analyse, such as `cat > $TMPDIR/x <<EOF`, still
# asked for approval, which nobody can give in a headless run, and were denied.
_SANDBOX = ('{"sandbox": {"enabled": true, "autoAllowBashIfSandboxed": true, "failIfUnavailable": true, '
            '"allowUnsandboxedCommands": false, "filesystem": {"denyRead": {deny}}}, '
            '"permissions": {"allow": ["Bash"], "deny": {deny_rules}}}')
# The skill's two headless calls in a task-file trial, added 2026-11-10: their replies, the questions and the brief,
# reach an arm, so they are kept from reading the same {deny_rules} places as the worker. They have only the file tools,
# whose reads Claude Code checks against Read rules (for Grep and Glob, as its docs say, as best it can), and their
# steps come back as stream-json, which the bench scans like the worker's.
_READ_DENY = '{"permissions": {"deny": {deny_rules}}}'
_SLOT = re.compile(r"\{(\w+)\}")


def read_deny_rules(paths):
    return json.dumps([f"Read(/{p}/**)" for p in paths])


def secret_values(environ: Mapping[str, str]) -> list[str]:
    """The values of the key variables that are set. Shorter ones, such as placeholders, are ignored."""
    values = ((environ.get(name) or "").strip() for name in KEY_ENVS)
    return [v for v in values if len(v) >= MIN_SECRET]


def agent_env(environ: Mapping[str, str]) -> dict[str, str]:
    """The environment an agent CLI runs in: yours, minus API keys and anything that reroutes its billing."""
    return {k: v for k, v in environ.items() if k not in KEY_ENVS and k not in _ROUTING
            and (not k.startswith("CLAUDE_CODE_") or k in _KEEP)}


@dataclass(frozen=True)
class Reply:
    text: str               # the agent's final message
    tokens: int | None      # input and output tokens, cached ones included, when the CLI reports them
    model: str | None       # the model that answered, when the CLI reports it
    error: str | None       # what went wrong, when the CLI says the run failed
    usage: dict | None = None  # disjoint token counts; unknown stays null
    cost_usd: float | None = None  # CLI estimate, not a subscription bill
    tool_activity: bool = False  # native events or counters, for roles that forbid tool use


@dataclass(frozen=True)
class ChatTurn:
    reply: Reply
    first_text_seconds: float | None
    auxiliary_tokens: int | None = None


@dataclass(frozen=True)
class RetryReceipt:
    reply: Reply
    session_id: str | None
    test_run: str


@dataclass(frozen=True)
class Agent:
    """One agent CLI. Role templates are arguments after the executable, with {prompt}, {model}, {check},
    {schema} (a JSON Schema file), {schema_json} (its text), {deny} (a JSON list of folders the worker may not read)
    and {deny_rules} (the same as permission rules) slots. An argument that starts with "?" is left out unless every
    slot in it has a value. There is no shell, so nothing needs quoting. confines_reads says whether its task-worker
    can be kept from reading the {deny} folders; one that can't doesn't run experiments scored by the check alone."""

    name: str
    vendor: str
    commands: tuple[str, ...]                 # executable names, looked up on PATH
    bundled: tuple[str, ...]                  # copies that come with a desktop app, as globs; the newest wins
    login: tuple[str, ...]                    # arguments that report the login
    on_plan: Callable[[str], bool]            # that report -> logged in with a subscription
    login_fix: str
    # worker, rewriter, asker (the skill's questions) and judge; for task files task-worker, task-asker and
    # task-rewriter, kept out of the {deny} places, and answerer, the stand-in requester, with no tools
    roles: Mapping[str, tuple[str, ...]]
    parse: Callable[[str], Reply]             # stdout -> Reply
    default_model: str = ""                   # "" leaves the model to the CLI
    confines_reads: bool = False              # its task-worker can be kept out of the {deny} folders
    # The variable that moves the CLI's own temporary folder, set to a folder of each arm's own. It needs a short path:
    # given a long one, Claude Code 2.1.317 falls back to the shared /tmp/claude-{uid} (checked on 2026-11-09).
    temp_env: str = ""
    # stdout -> what the agent did and said, for the scan for forbidden folders: what the CLI says of itself goes, such
    # as its start-up report, which names the arm's own memory folder under ~/.claude/projects.
    actions: Callable[[str], str] = lambda stdout: stdout
    message: Callable[[str], str] | None = None  # prompt -> one input line for a conversation
    turn_done: Callable[[str], bool] | None = None
    session: Callable | None = None            # optional stateful wire protocol, owned by the preset
    slots: Callable | None = None              # derived, host-specific command slots
    session_version: str = ""                 # frozen with experiments that use a stateful protocol
    configure_effort: Callable | None = None  # explicit settings only; existing commands stay byte-for-byte stable
    readonly_worker_inputs: bool = False
    chat_stream: Callable | None = None      # independent observer for a tool-free system-prompt chat
    chat_version: str = ""
    retry_receipt: Callable[[str], RetryReceipt] | None = None
    native_guide: tuple[tuple[str, str], Callable] | None = None
    system_append_flag: str = ""             # add an instruction while retaining the host's ordinary system prompt
    tool_count: Callable[[str], int | None] | None = None
    interactive_session: Callable | None = None  # fixed tool set and schema at process startup
    metered_parse: Callable | None = None        # strict single-call requester accounting

    def find(self) -> str | None:
        for name in self.commands:
            if found := shutil.which(name):
                return found
        copies = [p for pattern in self.bundled for p in glob.glob(os.path.expanduser(pattern))]
        return max(copies, key=_natural) if copies else None

    def argv(self, executable: str, role: str, **slots: str) -> list[str]:
        if self.slots:
            slots |= self.slots(role, slots)
        out = [executable]
        for arg in self.roles[role]:
            optional, arg = arg.startswith("?"), arg.removeprefix("?")
            names = _SLOT.findall(arg)
            if optional and not all(slots.get(n) for n in names):
                continue
            out.append(_SLOT.sub(lambda m: slots.get(m.group(1), ""), arg) if names else arg)
        if effort := slots.get("effort"):
            if not self.configure_effort:
                raise ValueError("this agent preset has no explicit reasoning-effort support")
            out = self.configure_effort(out, effort)
        return out


def _natural(path: str) -> list:
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", path)]


def _claude_tool_count(stdout: str) -> int | None:
    """Count distinct tool invocations from completed assistant messages in a worker stream."""
    calls = set()
    completed = False
    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except ValueError:
            return None
        if not isinstance(event, dict):
            return None
        completed |= event.get("type") == "result"
        if event.get("type") == "assistant":
            message = event.get("message")
            if not isinstance(message, dict) or not isinstance(message.get("content"), list):
                return None
            for block in message["content"]:
                if not isinstance(block, dict):
                    return None
                if block.get("type") == "tool_use":
                    if not isinstance(block.get("id"), str) or not block["id"]:
                        return None
                    calls.add(block["id"])
    return len(calls) if completed else None


def _effort_value(value):
    if value not in ("low", "medium", "high", "xhigh", "max"):
        raise ValueError("use an explicitly supported single-agent effort; multi-agent usage needs separate support")
    return value


def _claude_effort(argv, value):
    value = _effort_value(value)
    argv = list(argv)
    boundary = argv.index("--") if "--" in argv else len(argv)
    if "--effort" in argv[:boundary]:
        argv[argv[:boundary].index("--effort") + 1] = value
    else:
        argv[1:1] = ["--effort", value]
    return argv


def _codex_effort(argv, value):
    config = 'model_reasoning_effort=' + json.dumps(_effort_value(value))
    argv = list(argv)
    boundary = argv.index("--") if "--" in argv else len(argv)
    found = [i for i, arg in enumerate(argv[:boundary])
             if i and argv[i - 1] in ("-c", "--config") and arg.startswith("model_reasoning_effort=")]
    if found:
        for i in found:
            argv[i] = config
    else:
        argv[1:1] = ["-c", config]
    return argv


def _int(value) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


# Claude Code's notice, as a tool's whole result, that the output was too large, so it saved it in the session's own
# folder: "<persisted-output>\nOutput too large (47.3KB). Full output saved to: ~/.claude/projects/<folder>/<session>/
# tool-results/<tool call>.txt\n\nPreview (first 2KB): ...", as 2.1.321 printed it in round 1 (2026-11-11).
_SAVED = re.compile(r"^(.*saved to: )(/.+)$", re.M)


def _claude_actions(stdout: str) -> str:
    """stream-json without what the CLI says of itself. Its start-up report goes (type system, subtype init): it lists
    the session's own folders, among them its memory folder under ~/.claude/projects, before the agent has done
    anything. So does the path in its notice that it saved a tool's large output in the session's own folder there:
    in round 1 that notice flagged six trials, though no call opened the file (fixed 2026-11-14). The rest of the
    notice stays, and the path still counts wherever else it appears, as when the agent reads the file."""
    kept = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            event = None
        if not isinstance(event, dict):
            kept.append(line)
        elif not (event.get("type") == "system" and event.get("subtype") == "init"):
            kept.append(json.dumps(event, ensure_ascii=False) if _unsaved(event) else line)
    return "\n".join(kept)


def _unsaved(event: dict) -> bool:
    """Takes the path out of the CLI's saved-output notices in this event's tool results, in place, and says whether
    it found one. A notice is a tool result that starts with <persisted-output>, and only its own file's path goes: in
    the session's tool-results folder, named after the tool call whose result the notice is."""
    message, session, found = event.get("message"), event.get("session_id"), False
    content = message.get("content") if isinstance(message, dict) else None
    if event.get("type") != "user" or not isinstance(content, list) or not session or not isinstance(session, str):
        return False
    for block in content:
        call = block.get("tool_use_id") if isinstance(block, dict) and block.get("type") == "tool_result" else None
        if not call or not isinstance(call, str):
            continue
        # The CLI can save under its parent session's UUID. The tool call id still identifies this result.
        own = re.compile(rf"/\.claude/projects/[^/]+/[^/]+/tool-results/{re.escape(call)}(\.\w+)?$")
        inner = block.get("content")             # the result's text, or a list of parts
        texts = ([(block, "content")] if isinstance(inner, str)
                 else [(p, "text") for p in (inner if isinstance(inner, list) else []) if isinstance(p, dict)])
        for holder, key in texts:
            text = holder.get(key)
            if isinstance(text, str) and text.startswith("<persisted-output>"):
                holder[key] = _SAVED.sub(lambda m: m.group(1) + "[the CLI's own file]" if own.search(m.group(2))
                                         else m.group(0), text)
                found = found or holder[key] != text
    return found


def _active_counts(value):
    if isinstance(value, dict):
        return any(_active_counts(count) for count in value.values())
    return bool(value)


def _claude_reply(stdout: str, *, strict=False) -> Reply:
    """json prints one result object; stream-json prints events and then the same result object. A run cut off before
    its result, at the timeout or by a crash, has no result: that is an error, whatever came before it."""
    data = None
    for line in reversed(stdout.strip().splitlines()):
        try:
            found = json.loads(line)
        except ValueError:
            continue
        if isinstance(found, dict) and found.get("type", "result") == "result":     # every stream event has a type
            data = found
            break
    if not isinstance(data, dict):
        return Reply("", None, None, "no JSON result on stdout")
    usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
    matching_models = []
    # Recent clients report all model calls since the prior result separately from the main loop.
    if strict or "model_usage_since_last_result" in data:
        main = _reported_counts(usage, _CLAUDE_TURN_COUNTS)
        cumulative = _claude_counts_by_model(data.get("modelUsage"))
        by_model = _claude_counts_by_model(data.get("model_usage_since_last_result", data.get("modelUsage")))
        if strict and by_model != cumulative:  # this requester process served exactly one turn
            by_model = None
        detail = _claude_accounted_usage(main, by_model)
        matching_models = [name for name, counts in (by_model or {}).items() if counts == main]
    else:
        detail = {component: _int(usage.get(field)) for component, field in _CLAUDE_TURN_COUNTS.items()} if usage else None
    models = data.get("modelUsage")
    if len(matching_models) == 1:
        model = matching_models[0]
    else:
        models = {name: counts for name, counts in models.items() if isinstance(counts, dict)} if isinstance(models, dict) else {}
        model = max(models, key=lambda name: _int(models[name].get("outputTokens"))) if models else None
    found = data.get("structured_output")
    text = json.dumps(found) if found is not None else str(data.get("result") or "")
    tokens = sum(detail.values()) if detail else None
    cost = data.get("total_cost_usd")
    tools = bool(data.get("permission_denials")) or _active_counts(data.get("subagent_stats")) or _active_counts(
        usage.get("server_tool_use"))
    return Reply(text, tokens or None, model, _claude_error(data) if data.get("is_error") else None,
                 detail, cost if type(cost) in (float, int) else None, tool_activity=tools)


def _claude_error(data: dict) -> str:
    """A failed run's own message: its result text, or an error subtype's errors, after the HTTP status of an API
    error, such as "HTTP 429: You've hit your usage limit ...". The subtype alone says little: in round 1 a usage
    limit ended with subtype success (2.1.321, 2026-11-11), so before 2026-11-14 the bench reported "(success)"."""
    errors = data.get("errors") if isinstance(data.get("errors"), list) else []
    said = (str(s).strip() for s in [data.get("result") or "", *errors])
    message = "; ".join(dict.fromkeys(s for s in said if s))
    status, subtype = data.get("api_error_status"), str(data.get("subtype") or "")
    label = f"HTTP {status}" if _int(status) else "" if subtype == "success" else subtype
    return f"{label}: {message}" if label and message else message or label or "error"


def _codex_reply(stdout: str) -> Reply:
    text, tokens, error = "", 0, None
    detail = None
    complete, session_usage = False, None
    tool_activity = False
    for line in stdout.splitlines():                          # --json or the session's JSON-RPC notifications
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind, item = event.get("type"), event.get("item") or {}
        if kind in ("item.started", "item.updated", "item.completed") and item.get("type") not in {
                "agent_message", "reasoning", "error", "context_compaction"}:
            tool_activity = True
        method, params = event.get("method"), event.get("params") or {}
        if method == "item/completed" and params.get("item", {}).get("type") == "agentMessage":
            text = params["item"].get("text", "")
        elif method == "thread/tokenUsage/updated":
            session_usage = (params.get("tokenUsage") or {}).get("total")
        elif method == "turn/completed":
            turn = params.get("turn") or {}
            complete = turn.get("status") == "completed"
            if not complete:
                error = (turn.get("error") or {}).get("message") or "interview turn did not complete"
        elif event.get("error") and "id" in event:
            error = str(event["error"].get("message") or "session request failed")
        if kind == "item.completed" and item.get("type") == "agent_message":
            text = str(item.get("text") or "")
        elif kind == "turn.completed":
            complete = True
            usage = event.get("usage") or {}
            tokens += _int(usage.get("input_tokens")) + _int(usage.get("output_tokens"))   # cached are inside input
            detail = detail or dict.fromkeys(("input", "cache_write", "cache_read", "output"), 0)
            cached = _int(usage.get("cached_input_tokens"))
            detail["input"] += _int(usage.get("input_tokens")) - cached
            detail["cache_read"] += cached
            detail["output"] += _int(usage.get("output_tokens"))
        elif kind in ("turn.failed", "error"):
            error = str((event.get("error") or {}).get("message") or event.get("message") or kind)
    if session_usage:
        cached, written = _int(session_usage.get("cachedInputTokens")), _int(session_usage.get("cacheWriteInputTokens"))
        detail = {"input": _int(session_usage.get("inputTokens")) - cached - written,
                  "cache_write": written, "cache_read": cached, "output": _int(session_usage.get("outputTokens"))}
        tokens = sum(detail.values())
    if not complete and not error:
        error = "no completed turn on stdout"
    return Reply(text, tokens or None, None, error, detail, tool_activity=tool_activity)


# Check-scored roles use an explicit allowlist of readable runtime paths and their own workspace/temp.
# No user configuration, skills, plugins, memories, MCP tools or proactive delegation enter a task.
_CODEX_CONFIG = ('model_reasoning_effort="medium"', 'forced_login_method="chatgpt"', 'approval_policy="never"',
                 'model_provider="openai"', 'web_search="disabled"', 'project_doc_max_bytes=0', 'notify=[]',
                 'skills.bundled.enabled=false', 'skills.include_instructions=false', 'tools.update_plan.enabled=false',
                 'features.skip_host_skill_discovery=true', 'features.skill_search=false', 'features.plugins=false',
                 'features.apps=false', 'features.memories=false', 'features.hooks=false',
                 'features.multi_agent=false', 'features.multi_agent_v2=false', 'features.shell_snapshot=false',
                 'features.view_image=false', 'features.image_generation=false', 'features.workspace_dependencies=false',
                 'features.sleep_tool=false')
_CODEX_FLAGS = tuple(arg for value in _CODEX_CONFIG for arg in ("-c", value))
_CODEX_CONFINED = (*_CODEX_FLAGS, "-c", 'default_permissions="briefbench"', "-c",
                   "permissions.briefbench={permission_profile}", "-c", "mcp_servers={disabled_servers}")
_CODEX_EXEC = ("exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--strict-config")


def _toml(value):
    return ("{" + ",".join(json.dumps(k) + "=" + _toml(v) for k, v in value.items()) + "}"
            if isinstance(value, dict) else json.dumps(value))


def _codex_slots(role, slots):
    if role == "confined-grader":
        fs = {":root": "deny", ":minimal": "read", slots["work"]: "read", slots["interpreter_home"]: "read"}
        if scratch := slots.get("scratch"):
            fs[str(scratch)] = "write"
        for path in json.loads(slots.get("deny") or "[]"):
            fs[path] = "deny"
        return {"grader_profile": _toml({"filesystem": fs, "network": {"enabled": False}})}
    if not (role.startswith("task-") or role == "answerer"):
        return {}
    mode = "write" if role == "task-worker" else "read"
    fs = {":root": "deny", ":minimal": "read", "/Library": "read", "/private/var/db": "read",
          ":workspace_roots": {".": mode, **{p: "read" for p in (".git", ".agents", ".codex", ".aws")}}}
    if temp := slots.get("temp"):
        fs[temp] = "write"
    if role == "task-worker" and (runtime := slots.get("runtime")):
        fs[runtime] = "read"
    if role == "task-worker":
        for path in json.loads(slots.get("readonly_inputs") or "[]"):
            fs[path] = "read"
    denied = slots.get("deny") or "[]"
    for path in ["{deny}"] if denied == "{deny}" else json.loads(denied):
        fs[path] = "deny"

    # The app server has no --ignore-user-config flag. Disable every configured MCP server explicitly there too.
    path = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
    config = tomllib.loads(path.read_text()) if role in ("task-interviewer", "task-session-worker") and path.is_file() else {}
    servers = {name: {"enabled": False} for name in config.get("mcp_servers", {})}
    permissions = {"filesystem": fs, "network": {"enabled": False}}
    found = {"permission_profile": _toml(permissions), "disabled_servers": _toml(servers),
             "review_model": json.dumps(slots.get("model") or "")}
    if role == "task-session-worker":
        fs[":workspace_roots"]["."] = "write"
        found["execution_profile"] = _toml(permissions)
    return found


@dataclass
class _CodexTurn:
    text: str = ""
    failure: str | None = None
    status: str | None = None
    usage: dict | None = None
    error: str | None = None


def _codex_session_usage(total):
    if not isinstance(total, dict):
        return None
    inputs, output = total.get("inputTokens"), total.get("outputTokens")
    cached, written = total.get("cachedInputTokens"), total.get("cacheWriteInputTokens", 0)
    reported = total.get("totalTokens")
    if any(type(value) is not int or value < 0 for value in (inputs, output, cached, written, reported)):
        return None
    if cached + written > inputs or reported != inputs + output:
        return None
    return {"input": inputs - cached - written, "cache_write": written, "cache_read": cached, "output": output}


class _CodexSession:
    """One ephemeral thread over the subscription CLI's stdio app server; no SDK or paid API client."""
    def __init__(self, cwd, slots):
        self.cwd, self.schema = str(cwd), json.loads(slots["schema_json"])
        self.model, self.effort = slots.get("model"), slots.get("effort", "medium")
        self.instructions = slots.get("instructions")
        self.fixed_schema = self.schema if slots.get("fixed_schema") else None
        self.permissions = None
        self.thread, self.serial, self.prompt = None, 0, None
        self.cumulative, self.accounted = {}, {}

    def request(self, method, params):
        self.serial += 1
        return json.dumps({"id": self.serial, "method": method, "params": params})

    def turn(self):
        options = {"threadId": self.thread, "input": [{"type": "text", "text": self.prompt}], "effort": self.effort}
        if self.schema is not None:
            options["outputSchema"] = self.schema
        if self.permissions:
            options["permissions"] = self.permissions
        return self.request("turn/start", options)

    def stage(self, phase, schema):
        self.permissions = "briefbench-execute" if phase == "execute" else "briefbench"
        self.schema = self.fixed_schema or schema

    def message(self, prompt):
        self.prompt = prompt
        self.turn_id, self.error, self.turns = None, None, {}
        return [self.turn() if self.thread else self.request("initialize", {
            "clientInfo": {"name": "briefbench", "version": "1"}, "capabilities": {"experimentalApi": True}})]

    def receive(self, line):
        event = json.loads(line)
        if "method" in event and "id" in event:
            return [json.dumps({"id": event["id"], "error": {"code": -32601, "message": "Unattended requests are refused"}})]
        if event.get("id") == self.serial and "error" in event:
            self.error = (event["error"] or {}).get("message") or "session request failed"
            return []
        if event.get("id") == self.serial == 1 and "result" in event:
            return [json.dumps({"method": "initialized"}), self.request("thread/start", {
                "cwd": self.cwd, "runtimeWorkspaceRoots": [self.cwd], "ephemeral": True,
                "approvalPolicy": "never", "permissions": "briefbench",
                "allowProviderModelFallback": False,
                **({"developerInstructions": self.instructions} if self.instructions else {})})]
        if event.get("id") == self.serial == 2 and "result" in event:
            result = event["result"]
            if result.get("approvalPolicy") != "never" or (result.get("activePermissionProfile") or {}).get("id") != "briefbench":
                raise ValueError("the requested confined permission profile was not applied")
            if self.model and (result.get("model"), result.get("modelProvider"), result.get("reasoningEffort")) != (
                    self.model, "openai", self.effort):
                raise ValueError("the requested session model, provider or effort was not applied")
            self.thread = result["thread"]["id"]
            return [self.turn()]
        if event.get("id") == self.serial and "result" in event:
            self.turn_id = event["result"]["turn"]["id"]
        method, params = event.get("method"), event.get("params") or {}
        if self.thread and params.get("threadId") == self.thread:
            if self.model and method == "model/rerouted":
                self.error = "the session host reported a model reroute"
            self._receive_turn(method, params)
        return []

    def _receive_turn(self, method, params):
        completed, item = params.get("turn") or {}, params.get("item") or {}
        turn_id = completed.get("id") if method == "turn/completed" else params.get("turnId")
        if not turn_id or method not in ("turn/completed", "item/completed", "thread/tokenUsage/updated"):
            return
        if method == "thread/tokenUsage/updated":
            usage = _codex_session_usage((params.get("tokenUsage") or {}).get("total"))
            if turn_id in self.accounted:
                prior = self.accounted[turn_id]
                if usage is None or any(value > prior[key] for key, value in usage.items()):
                    self.error = "a previous turn's usage changed after it was recorded"
                return
            turn = self.turns.setdefault(turn_id, _CodexTurn())
            if usage is None or any(value < (turn.usage or {}).get(key, 0) for key, value in usage.items()):
                turn.error = "the session reported invalid or decreasing cumulative usage"
            else:
                turn.usage = usage
            return
        turn = self.turns.setdefault(turn_id, _CodexTurn())
        if method == "turn/completed":
            turn.status = completed.get("status")
            if turn.status != "completed":
                turn.failure = (completed.get("error") or {}).get("message") or "interview turn did not complete"
        elif item.get("type") == "agentMessage":
            turn.text = item.get("text", "")

    @property
    def finished(self):
        turn = self.turns.get(self.turn_id)
        return self.error is not None or bool(turn and (turn.error or (turn.status and turn.usage)
                                                        or (turn.failure and not self.fixed_schema)))

    def reply(self):
        turn = self.turns.get(self.turn_id, _CodexTurn())
        problem = self.error or turn.error
        if not problem and turn.status != "completed" and not (self.fixed_schema and turn.failure and turn.usage):
            problem = turn.failure or "no completed turn on stdout"
        if not problem and turn.usage is None:
            problem = "the session completed without confirmed usage"
        if problem:
            return Reply(turn.text, None, None, problem)
        usage = {key: value - self.cumulative.get(key, 0) for key, value in turn.usage.items()}
        tokens = sum(usage.values())
        if tokens <= 0 or any(value < 0 for value in usage.values()):
            return Reply(turn.text, None, None, "the session did not report a valid turn usage increase")
        self.cumulative = self.accounted[self.turn_id] = turn.usage
        return Reply(turn.text, tokens, None, turn.failure, usage)


def _codex_actions(stdout):
    # RPC startup replies include internal paths; retain all actual actions, outputs and errors for the scan.
    kept = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            kept.append(line)
            continue
        if "method" in event or "error" in event or "type" in event:
            kept.append(line)
    return "\n".join(kept)


def _claude_turn_done(line: str) -> bool:
    try:
        return json.loads(line).get("type") == "result"
    except (ValueError, AttributeError):
        return False


_CLAUDE_TURN_COUNTS = {"input": "input_tokens", "cache_write": "cache_creation_input_tokens",
                       "cache_read": "cache_read_input_tokens", "output": "output_tokens"}
_CLAUDE_MODEL_COUNTS = {"input": "inputTokens", "cache_write": "cacheCreationInputTokens",
                        "cache_read": "cacheReadInputTokens", "output": "outputTokens"}


def _reported_counts(value, fields):
    if isinstance(value, dict) and all(type(value.get(field)) is int and value[field] >= 0 for field in fields.values()):
        return {component: value[field] for component, field in fields.items()}
    return None


def _claude_counts_by_model(reported):
    if not isinstance(reported, dict):
        return None
    found = {}
    for model, fields in reported.items():
        counts = _reported_counts(fields, _CLAUDE_MODEL_COUNTS)
        if counts is None:
            return None
        found[model] = counts
    return found


def _claude_accounted_usage(main, by_model):
    if not main or not by_model:
        return None
    total = {key: sum(counts[key] for counts in by_model.values()) for key in _CLAUDE_TURN_COUNTS}
    if any(total[key] < value for key, value in main.items()):
        return None
    return total


def _claude_test_run(commands):
    """Only a positive observed run or an unambiguous absence supplies eligibility evidence."""
    uncertain = False
    for command in commands:
        if not isinstance(command, str) or re.search(r"[\n\r`$&|;<>]", command):
            uncertain = True
            continue
        try:
            words = shlex.split(command)
        except ValueError:
            uncertain = True
            continue
        if not words:
            uncertain = True
            continue
        program = Path(words[0]).name
        if program in ("pytest", "py.test") or (re.fullmatch(r"python(?:3(?:\.\d+)?)?", program)
                                                 and "-m" in words and words[words.index("-m") + 1:][:1]
                                                 in (["unittest"], ["pytest"])):
            return "observed"
        if words[0] in ("cat", "ls", "pwd"):
            continue
        if words[0] == "rg" and not any(word.startswith("--pre") for word in words[1:]):
            continue
        if (words[0] == "git" and words[1:2]
                and words[1] in ("status", "diff", "log", "show", "ls-files", "rev-parse")
                and not any(word in ("--ext-diff", "--textconv") for word in words[2:])):
            continue
        uncertain = True
    return "unverified" if uncertain else "skipped"


def _claude_retry_receipt(stdout):
    """Account from this result's model receipts, excluding any restored baseline total."""
    final, models, commands = {}, set(), []
    inspectable = False
    for line in stdout.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        if row.get("type") == "result":
            final = row
        if row.get("type") != "assistant" or row.get("parent_tool_use_id") is not None:
            continue
        message = row.get("message")
        if not isinstance(message, dict) or not isinstance(message.get("content"), list):
            commands.append(None)
            continue
        inspectable = True
        if isinstance(model := message.get("model"), str) and model:
            models.add(model)
        for block in message["content"]:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            tool, inputs = block.get("name"), block.get("input")
            if tool == "Bash":
                commands.append(inputs.get("command") if isinstance(inputs, dict) else None)
            elif tool not in ("Read", "Edit", "Write", "Glob", "Grep"):
                commands.append(None)
    reply = _claude_reply(stdout)
    by_model = final.get("model_usage_since_last_result")
    known = "model_usage_since_last_result" in final and reply.tokens is not None
    costs = [fields.get("costUSD") for fields in by_model.values()] if known else []
    cost = sum(costs) if costs and all(type(value) in (int, float) and isfinite(value) and value >= 0
                                      for value in costs) else None
    session = final.get("session_id")
    try:
        session = str(UUID(session)) if isinstance(session, str) else None
    except ValueError:
        session = None
    reply = replace(reply, model=next(iter(models)) if len(models) == 1 else None,
                    tokens=reply.tokens if known else None, usage=reply.usage if known else None, cost_usd=cost)
    return RetryReceipt(reply, session, _claude_test_run(commands) if inspectable else "unverified")


def _claude_native_guide(command, guide, native, callback, protected, phase):
    command = list(command)
    index = command.index("--settings") + 1
    settings = json.loads(command[index])
    hook = [{"hooks": [{"type": "command", "command": callback, "timeout": 5}]}]
    settings["hooks"] = {event: hook for event in ("SessionStart", "InstructionsLoaded", "UserPromptSubmit")}
    settings["hooks"]["UserPromptSubmit"] = [{"hooks": [hook[0]["hooks"][0] | {"onFailure": "block"}]}]
    settings["claudeMdExcludes"] = [] if native else [str(guide)]
    personal = str(Path.home() / ".claude")
    settings["sandbox"]["filesystem"]["denyRead"].append(personal)
    settings["permissions"]["deny"].append(f"Read(/{personal}/**)")
    settings["sandbox"]["filesystem"]["denyWrite"] = list(map(str, protected))
    settings["permissions"]["deny"] += [f"{tool}(/{path})" for tool in ("Edit", "Write") for path in protected]
    command[index] = json.dumps(settings)
    if phase == "setup":
        command = command[:command.index("--")]
        command.remove("-p")
        command.append("--init-only")
    return command


class _ClaudeChatStream:
    """Observe a single active turn. The CLI's turn counts must match cumulative model usage deltas."""

    def __init__(self, model, clock, allowed_tools=()):
        self.model, self.clock, self.allowed_tools = model, clock, frozenset(allowed_tools)
        self.model_counts, self.cost = {}, 0.0

    def begin(self):
        self.sent = self.clock()
        self.first_text = self.result = None
        self.unexpected_tools = False
        self.visible_models = set()

    def __call__(self, line):
        try:
            row = json.loads(line)
        except ValueError:
            return False
        if not isinstance(row, dict):
            return False
        kind = row.get("type")
        if kind == "result":
            self.result = row
            return True
        if kind == "system" and row.get("subtype") == "init":
            tools = row.get("tools") or []
            self.unexpected_tools |= (not isinstance(tools, list) or any(
                not isinstance(tool, str) or tool not in self.allowed_tools for tool in tools) or bool(row.get("mcp_servers")))
        if kind == "assistant" and row.get("parent_tool_use_id") is None and isinstance(message := row.get("message"), dict):
            self._observe_model(message)
            for block in message.get("content", []):
                self.unexpected_tools |= self._forbidden_tool(block)
        if kind == "stream_event" and isinstance(event := row.get("event"), dict):
            if event.get("type") == "message_start" and row.get("parent_tool_use_id") is None:
                self._observe_model(event.get("message"))
            block = event.get("content_block")
            if event.get("type") == "content_block_start" and isinstance(block, dict):
                self.unexpected_tools |= self._forbidden_tool(block)
            delta = event.get("delta")
            if (self.first_text is None and event.get("type") == "content_block_delta"
                    and isinstance(delta, dict) and delta.get("type") == "text_delta"
                    and isinstance(text := delta.get("text"), str) and text.strip()
                    and row.get("parent_tool_use_id") is None):
                self.first_text = self.clock() - self.sent
        return False

    def _forbidden_tool(self, block):
        return isinstance(block, dict) and (block.get("type") == "server_tool_use" or
               (block.get("type") == "tool_use" and block.get("name") not in self.allowed_tools))

    def _observe_model(self, message):
        if isinstance(message, dict) and isinstance(model := message.get("model"), str) and model:
            self.visible_models.add(model)

    def finish(self):
        if self.result is None:
            return ChatTurn(Reply("", None, None, "no final chat receipt"), self.first_text)
        data = self.result
        main_usage = _reported_counts(data.get("usage"), _CLAUDE_TURN_COUNTS)
        count_by_model = self._model_delta(data.get("modelUsage"))
        if "model_usage_since_last_result" in data:
            direct = _claude_counts_by_model(data["model_usage_since_last_result"])
            if direct is not None:
                direct = {model: counts for model, counts in direct.items() if any(counts.values())}
            if direct != count_by_model:
                count_by_model = None
        # The main-loop receipt excludes auxiliary calls. Count them from the model breakdown, even when the
        # turn cannot be compared because it used an unexpected visible reply model or failed to stream.
        usage = _claude_accounted_usage(main_usage, count_by_model)
        tokens = (sum(usage.values()) or None) if usage else None
        auxiliary = tokens - sum(main_usage.values()) if tokens is not None else None
        model = next(iter(self.visible_models)) if len(self.visible_models) == 1 else None
        current = data.get("total_cost_usd")
        known_price = type(current) in (int, float) and isfinite(current) and current >= 0
        cost = current - self.cost if known_price and self.cost is not None and current >= self.cost else None
        self.cost = current if known_price else None
        text = data["result"] if isinstance(data.get("result"), str) else ""
        if self.allowed_tools and data.get("structured_output") is not None:
            text = json.dumps(data["structured_output"])
        tools = (self.unexpected_tools or _active_counts(data.get("subagent_stats")) or data.get("permission_denials")
                 or main_usage and _active_counts(data["usage"].get("server_tool_use")))
        error = ((_claude_error(data) if data.get("is_error") else None)
                 or ("chat usage could not be reconciled" if tokens is None else None)
                 or ("chat used an unexpected model" if model != self.model else None)
                 or ("chat main usage disagrees with the reply model" if count_by_model.get(model) != main_usage else None)
                 or ("chat exposed or invoked a forbidden tool" if tools else None)
                 or ("chat produced no visible reply delta" if self.first_text is None and not self.allowed_tools else None)
                 or ("chat produced no final reply" if not text.strip() else None))
        return ChatTurn(Reply(text, tokens, model, error, usage, cost), self.first_text, auxiliary)

    def _model_delta(self, reported):
        current = _claude_counts_by_model(reported)
        if current is None or not self.model_counts.keys() <= current.keys():
            return None
        changed = {}
        for model, counts in current.items():
            before = self.model_counts.get(model, {})
            delta = {key: value - before.get(key, 0) for key, value in counts.items()}
            if min(delta.values()) < 0:
                return None
            if any(delta.values()):
                changed[model] = delta
        self.model_counts = current
        return changed


_WORK_TOOLS = "Bash,Read,Edit,Write"
_READ_TOOLS = "Read,Grep,Glob"
_STREAM = ("-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose")


def _claude_message(prompt):
    return json.dumps({"type": "user", "message": {"role": "user", "content": prompt}})


class _ClaudeTaskSession(_ClaudeChatStream):
    version = "structured-task-stream/1"

    def __init__(self, cwd, slots):
        self.writable = bool(slots.get("instructions"))
        tools = (_WORK_TOOLS if self.writable else _READ_TOOLS).split(",")
        super().__init__(slots["model"], monotonic, [*tools, "StructuredOutput"])
        self.thread = None

    def stage(self, phase, schema):
        if (phase == "execute") != self.writable:
            raise ValueError("the requested session stage differs from its fixed tool permissions")

    def message(self, prompt):
        self.begin()
        return [_claude_message(prompt)]

    def receive(self, line):
        self(line)
        return []

    @property
    def finished(self):
        return self.result is not None

    def reply(self):
        reply = self.finish().reply
        session = (self.result or {}).get("session_id")
        if not isinstance(session, str) or not session or (self.thread and session != self.thread):
            return replace(reply, error=reply.error or "missing or changed worker session identity")
        self.thread = session
        return reply


def _claude_on_plan(report: str) -> bool:
    try:
        status = json.loads(report)
    except ValueError:
        return False
    method = str(status.get("authMethod") or "").lower()
    return status.get("loggedIn") is True and not any(word in method for word in ("api", "console"))


AGENTS: dict[str, Agent] = {a.name: a for a in (
    Agent("claude-code", "anthropic", ("claude",),
          ("~/Library/Application Support/Claude/claude-code/*/*/claude.app/Contents/MacOS/claude",),
          ("auth", "status"), _claude_on_plan,
          "Run `claude auth login --claudeai` in a terminal, to log in with your Claude plan.",
          {"worker": ("-p", "--output-format", "json", "--permission-mode", "acceptEdits", "--permission-prompts",
                      "none", "?--allowedTools=Bash({check}:*)", "--no-session-persistence", "?--model={model}",
                      "--", "{prompt}"),
           # For experiments scored by the check alone: any shell command, inside the sandbox, never the check;
           # each step in the output (stream-json), so the bench can scan it; no MCP servers, which run outside the
           # sandbox; and none of your user-level settings, which could loosen it. Checked live against 2.1.317.
           "task-worker": ("-p", "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits",
                           "--tools", _WORK_TOOLS, "--disable-slash-commands", "--effort", "medium",
                           "--permission-prompts", "none", "--settings", _SANDBOX, "--strict-mcp-config",
                           "--setting-sources", "project,local", "--no-session-persistence", "?--model={model}",
                           "--", "{prompt}"),
           "rewriter": ("-p", "--output-format", "json", "--tools", "Read,Grep,Glob", "--permission-prompts", "none",
                        "--disable-slash-commands", "--no-session-persistence", "?--model={model}", "--", "{prompt}"),
           "asker": ("-p", "--output-format", "json", "--tools", "Read,Grep,Glob", "--json-schema", "{schema_json}",
                     "--permission-prompts", "none", "--disable-slash-commands", "--no-session-persistence",
                     "?--model={model}", "--", "{prompt}"),
           "judge": ("-p", "--output-format", "json", "--tools", "", "--json-schema", "{schema_json}",
                     "--disable-slash-commands", "--no-session-persistence", "?--model={model}", "--", "{prompt}"),
           "task-asker": ("-p", "--output-format", "stream-json", "--verbose", "--tools", "Read,Grep,Glob",
                          "--json-schema", "{schema_json}", "--permission-prompts", "none", "--settings", _READ_DENY,
                          "--strict-mcp-config", "--setting-sources", "project,local", "--disable-slash-commands",
                          "--no-session-persistence", "?--model={model}", "--", "{prompt}"),
           "task-interviewer": (*_STREAM, "--tools", _READ_TOOLS, "--json-schema", "{schema_json}", "--effort", "medium",
                                "--permission-prompts", "none", "--settings", _READ_DENY, "--strict-mcp-config",
                                "--setting-sources", "project,local", "--disable-slash-commands",
                                "--no-session-persistence", "?--model={model}"),
           "task-session-worker": (*_STREAM, "--tools", _WORK_TOOLS, "--permission-mode", "acceptEdits",
                                   "--permission-prompts", "none", "--settings", _SANDBOX, "--strict-mcp-config",
                                   "--setting-sources", "project,local", "--disable-slash-commands", "--no-session-persistence",
                                   "--json-schema", "{schema_json}", "--append-system-prompt", "{instructions}", "--model", "{model}"),
           "system-chat": (*_STREAM,
                           "--include-partial-messages", "--system-prompt", "{system_prompt}", "--system-prompt-snapshot", "on",
                           "--tools", "", "--safe-mode", "--strict-mcp-config", "--setting-sources", "project,local",
                           "--disable-slash-commands", "--no-session-persistence", "--no-chrome",
                           "--permission-prompts", "none", "--model", "{model}"),
           "task-rewriter": ("-p", "--output-format", "stream-json", "--verbose", "--tools", "Read,Grep,Glob",
                             "--permission-prompts", "none", "--settings", _READ_DENY, "--strict-mcp-config",
                             "--setting-sources", "project,local", "--disable-slash-commands",
                             "--no-session-persistence", "?--model={model}", "--", "{prompt}"),
           "answerer": ("-p", "--output-format", "json", "--tools", "", "--json-schema", "{schema_json}",
                        "--strict-mcp-config", "--setting-sources", "project,local", "--disable-slash-commands",
                        "--no-session-persistence", "?--model={model}", "--", "{prompt}")},
          _claude_reply, default_model="claude-opus-5-5", confines_reads=True, temp_env="CLAUDE_CODE_TMPDIR",
          system_append_flag="--append-system-prompt", tool_count=_claude_tool_count,
          actions=_claude_actions, chat_stream=_ClaudeChatStream, chat_version="system-chat/2",
          retry_receipt=_claude_retry_receipt,
          native_guide=(("CLAUDE.md", "CLAUDE.local.md"), _claude_native_guide),
          message=_claude_message, interactive_session=_ClaudeTaskSession,
          metered_parse=lambda stdout: _claude_reply(stdout, strict=True),
          turn_done=_claude_turn_done, configure_effort=_claude_effort),
    Agent("codex", "openai", ("codex",),
          ("/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex",),
          ("login", "status"), lambda report: "chatgpt" in report.lower(),
          "Open the ChatGPT app, or run `codex login`, and sign in with ChatGPT rather than an API key.",
          {"worker": ("exec", "--json", "--ephemeral", "-s", "workspace-write", "?--model={model}", "--", "{prompt}"),
           "task-worker": (*_CODEX_EXEC, *_CODEX_CONFINED, "?--model={model}", "--", "{prompt}"),
           "task-asker": (*_CODEX_EXEC, *_CODEX_CONFINED, "--output-schema", "{schema}", "?--model={model}",
                          "--", "{prompt}"),
           "task-rewriter": (*_CODEX_EXEC, *_CODEX_CONFINED, "?--model={model}", "--", "{prompt}"),
           "task-reviewer": (*_CODEX_EXEC, *_CODEX_CONFINED, "?--model={model}", "-c", "review_model={review_model}",
                             "review", "--commit", "{commit}"),
           "task-interviewer": ("app-server", "--stdio", "--strict-config", *_CODEX_CONFINED,
                                '?--config=model="{model}"'),
           "task-session-worker": ("app-server", "--stdio", "--strict-config", *_CODEX_CONFINED, "-c",
                                   "permissions.briefbench-execute={execution_profile}", '?--config=model="{model}"'),
           "confined-grader": ("-c", 'default_permissions="briefbench-grade"', "-c",
                               "permissions.briefbench-grade={grader_profile}", "sandbox", "-P", "briefbench-grade",
                               "-C", "{work}", "--", "{interpreter}", "-I", "-B", "-c", "{script}", "{work}"),
           "rewriter": ("exec", "--json", "--ephemeral", "-s", "read-only", "?--model={model}", "--", "{prompt}"),
           "asker": ("exec", "--json", "--ephemeral", "-s", "read-only", "--output-schema", "{schema}",
                     "?--model={model}", "--", "{prompt}"),
           "judge": ("exec", "--json", "--ephemeral", "-s", "read-only", "--skip-git-repo-check", "--output-schema",
                     "{schema}", "?--model={model}", "--", "{prompt}"),
           "answerer": (*_CODEX_EXEC, *_CODEX_CONFINED, "-c", "features.shell_tool=false", "-c",
                        "features.unified_exec=false", "--skip-git-repo-check", "--output-schema", "{schema}",
                        "?--model={model}", "--", "{prompt}")},
          _codex_reply, confines_reads=True, actions=_codex_actions, message=lambda prompt: prompt,
          session=_CodexSession, slots=_codex_slots, session_version="json-rpc/2",
          configure_effort=_codex_effort, readonly_worker_inputs=True),
)}
