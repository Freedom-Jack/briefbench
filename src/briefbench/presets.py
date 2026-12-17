"""Vendor-specific CLI, skill and account settings. See docs/design.md, Sources, for dated host checks."""
from __future__ import annotations

import glob
import hashlib
import json
import os
import queue
import re
import shlex
import shutil
import subprocess
import tempfile
import threading
import tomllib
from dataclasses import dataclass, replace
from math import isfinite
from pathlib import Path
from time import monotonic, time
from typing import Callable, Mapping
from uuid import UUID

from .errors import invalid_if
from .log import json_object
from .redact import MIN_SECRET

# briefbench never uses these. It removes them from every agent CLI's environment, so the CLI runs on your
# subscription login instead of billing an API account, and it scrubs their values from what it prints and logs.
KEY_ENVS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CODEX_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY",
            "OPENAI_API_KEY")
# Also removed: what would send a CLI to another endpoint or billing account, and the marks of a Claude Code
# session that briefbench may itself be running in. A token from `claude setup-token` is a plan login, so it stays.
_ROUTING = ("ANTHROPIC_BASE_URL", "OPENAI_BASE_URL", "CLAUDECODE", "OPENAI_API_BASE",
            "OPENAI_ORGANIZATION", "OPENAI_PROJECT", "CODEX_MODEL_PROVIDER", "CODEX_BASE_URL",
            "CODEX_ACCESS_TOKEN", "CHATGPT_BASE_URL", "OPENAI_API_HOST", "OPENAI_ACCESS_TOKEN")
_KEEP = ("CLAUDE_CODE_OAUTH_TOKEN",)
HOST_HOME = ("CODEX_HOME",)
SKILL_DIRS = ("~/.claude/skills/brief", "~/.agents/skills/brief")    # where `brief` looks, in order
# Only the shipped, manual-invocation interface may travel with a study draft.
BRIEF_INTERFACE = "agents/openai.yaml"
BRIEF_INTERFACE_SHA256 = "2ba262c1589fc43b1a068eb3b0e4a88d45f467c0a4e79f8cdef89ca3fe0891a6"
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
    return {k: v for k, v in environ.items() if k.upper() not in (*KEY_ENVS, *_ROUTING)
            and not k.upper().startswith("ANTHROPIC_") and (not k.upper().startswith("CLAUDE_CODE_") or k in _KEEP)}

def grader_env(environ):
    allowed = {"HOME", "LANG", "LC_ALL", "LOGNAME", "PATH", "TERM", "TMPDIR", "USER", *HOST_HOME}
    if os.name == "nt":
        allowed.update(("USERPROFILE","SYSTEMROOT","TEMP","TMP","LOCALAPPDATA","APPDATA","COMSPEC",
                        "SYSTEMDRIVE","HOMEDRIVE","WINDIR","PROGRAMFILES","PROGRAMDATA","PUBLIC"))
    return {k:v for k,v in agent_env(environ).items() if k.upper() in allowed}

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
    """Role templates supply argv without a shell. A leading '?' drops an argument with an empty slot.
    Check-scored workers must confine reads. The {deny} folder list also has a {deny_rules} form."""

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
    allowance: Callable | None = None
    panel: Callable | None = None

    def find(self) -> str | None:
        for name in self.commands:
            if found := shutil.which(name + ".exe" if os.name == "nt" else name):
                # A confined skill read can fail when the host re-executes a symlink. Preserve named wrappers.
                if self.name == "codex" and Path(found).is_symlink() and (binary := Path(found).resolve()).name == name:
                    return str(binary)
                return found
        copies = [p for pattern in self.bundled for p in glob.glob(os.path.expanduser(pattern))]
        return max(copies, key=_natural) if copies else None

    def argv(self, executable: str, role: str, **slots: str) -> list[str]:
        if self.panel and slots.get("panel"):
            return self.panel(executable, role, slots)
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
            invalid_if(not self.configure_effort, "this agent preset has no explicit reasoning-effort support")
            out = self.configure_effort(out, effort)
        return out

def _natural(path: str) -> list:
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", path)]

def _claude_tool_count(stdout: str) -> int | None:
    """Count distinct tool invocations from completed assistant messages in a worker stream."""
    calls, completed = set(), False
    for line, event in _stream_events(stdout):
        if not line.strip():
            continue
        if event is None:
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
    value, argv = _effort_value(value), list(argv)
    boundary = argv.index("--") if "--" in argv else len(argv)
    if "--effort" in argv[:boundary]:
        argv[argv[:boundary].index("--effort") + 1] = value
    else:
        argv[1:1] = ["--effort", value]
    return argv

def _codex_effort(argv, value):
    config, argv = 'model_reasoning_effort=' + json.dumps(_effort_value(value)), list(argv)
    boundary = argv.index("--") if "--" in argv else len(argv)
    found = [i for i, arg in enumerate(argv[:boundary])
             if i and argv[i - 1] in ("-c", "--config") and arg.startswith("model_reasoning_effort=")]
    for i in found:
        argv[i] = config
    if not found:
        argv[1:1] = ["-c", config]
    return argv

def _int(value) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


# Claude Code's notice, as a tool's whole result, that the output was too large, so it saved it in the session's own
# folder: "<persisted-output>\nOutput too large (47.3KB). Full output saved to: ~/.claude/projects/<folder>/<session>/
# tool-results/<tool call>.txt\n\nPreview (first 2KB): ...", as 2.1.321 printed it in round 1 (2026-11-11).
_SAVED = re.compile(r"^(.*saved to: )((?:/|[A-Za-z]:[\\/]).+)$", re.M)

def _stream_events(stdout):
    for line in stdout.rstrip("\n").split("\n"):
        try:
            event = json_object(line)
        except (ValueError, RecursionError):
            event = None
        yield line, event

def _claude_actions(stdout: str) -> str:
    """Exclude CLI initialization and the auto-save notice's own path from stream-json.
    Six Round 1 false flags led to the 2026-11-14 fix. Keep the rest of the notice and every later path use."""
    kept = []
    for line, event in _stream_events(stdout):
        if event is None:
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
                holder[key] = _SAVED.sub(lambda m: m.group(1) + "[the CLI's own file]" if own.search(m.group(2).replace("\\","/"))
                                         else m.group(0), text)
                found = found or holder[key] != text
    return found

def _active_counts(value):
    if isinstance(value, dict):
        return any(_active_counts(count) for count in value.values())
    return bool(value)

def _claude_reply(stdout: str, *, strict=False) -> Reply:
    """A complete one-shot response has one final result, with or without preceding events."""
    data = None
    for line, found in _stream_events(stdout):
        if found is None and line.lstrip().startswith("{"):
            return Reply("", None, None, "ambiguous stream event")
        if found is not None and found.get("type", "result") == "result":
            if data is not None:
                return Reply("", None, None, "multiple results for one call")
            data = found
    if data is None:
        return Reply("", None, None, "no JSON result on stdout")
    usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
    matching_models = []
    # Recent clients report all model calls since the prior result separately from the main loop.
    if strict or "model_usage_since_last_result" in data:
        main = _reported_counts(usage, _CLAUDE_TURN_COUNTS)
        by_model = _claude_counts_by_model(data.get("model_usage_since_last_result", data.get("modelUsage")))
        if strict and by_model != _claude_counts_by_model(data.get("modelUsage")):
            by_model = None
        detail = _claude_accounted_usage(main, by_model)
        matching_models = [name for name, counts in (by_model or {}).items() if counts == main]
    else:
        detail = _reported_counts(dict.fromkeys(_CLAUDE_TURN_COUNTS.values(), 0) | usage, _CLAUDE_TURN_COUNTS) if usage else None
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
                 detail, cost if type(cost) in (float, int) and cost >= 0 and isfinite(cost) else None, tool_activity=tools)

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
    text, error, detail = "", None, {}
    complete, session_usage = False, None
    tool_activity = False
    for line, event in _stream_events(stdout):
        if event is None:
            if line.lstrip().startswith("{"):
                return Reply("", None, None, "ambiguous stream event")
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
            counts = _codex_usage(event.get("usage"), stream=True)
            detail = {k:detail.get(k,0)+v for k,v in counts.items()} if counts and detail is not None else None
        elif kind in ("turn.failed", "error"):
            error = str((event.get("error") or {}).get("message") or event.get("message") or kind)
    if session_usage is not None:
        detail = _codex_usage(session_usage, legacy=True) if detail == {} else None
    if not complete and not error:
        error = "no completed turn on stdout"
    return Reply(text, sum((detail or {}).values()) or None, None, error, detail or None, tool_activity=tool_activity)


# Check-scored roles use an explicit allowlist of readable runtime paths and their own workspace/temp.
# No user configuration, skills, plugins, memories, MCP tools or proactive delegation enter a task.
_CODEX_CONFIG = ('model_reasoning_effort="medium"', 'forced_login_method="chatgpt"', 'approval_policy="never"',
                 'model_provider="openai"', 'web_search="disabled"', 'project_doc_max_bytes={project_bytes}', 'notify=[]',
                 'skills.bundled.enabled=false', 'skills.include_instructions=false', 'tools.update_plan.enabled=false',
                 'features.skip_host_skill_discovery=true', 'features.skill_search=false', 'features.plugins=false',
                 'features.apps=false', 'features.memories=false', 'features.hooks=false',
                 'features.multi_agent=false', 'features.multi_agent_v2=false', 'features.shell_snapshot=false',
                 'features.view_image=false', 'features.image_generation=false', 'features.workspace_dependencies=false',
                 'features.sleep_tool=false')
_WINDOWS_FLAGS = ("-c", 'windows.sandbox="mxc"') if os.name == "nt" else ()
_SESSION_FLAGS = ("app-server", "--stdio", *(() if os.name == "nt" else ("--strict-config",)),
                  "-c", 'developer_instructions=""', "-c", 'service_tier="default"', "-c", "allow_login_shell=false",
                  "-c", "features.code_mode_host=true",  # command dispatch within the existing permission profile
                  *(arg for name in ("browser_use", "browser_use_external", "computer_use",
                                     "in_app_browser", "in_app_local_automation", "remote_plugin", "goals",
                                     "skill_mcp_dependency_install", "tool_suggest", "fast_mode")
                    for arg in ("-c", f"features.{name}=false")))
_CODEX_FLAGS = _WINDOWS_FLAGS + tuple(arg for value in _CODEX_CONFIG for arg in ("-c", value))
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
    fs = {":root": "deny", ":minimal": "read",
          ":workspace_roots": {".": mode, **{p: "read" for p in (".git", ".agents", ".codex", ".aws")}}}
    if os.name != "nt":
        fs.update({"/Library": "read", "/private/var/db": "read"})
    if temp := slots.get("temp"):
        fs[temp] = "write"
    for item in slots.get("backend", ()):
        fs[item] = "read"
    if role in ("task-worker", "task-session-worker", "task-interviewer") and (runtime := slots.get("runtime")):
        fs[runtime] = "read"
    if role == "task-worker":
        for path in json.loads(slots.get("readonly_inputs") or "[]"):
            fs[path] = "read"
    denied = slots.get("deny") or "[]"
    for path in ["{deny}"] if denied == "{deny}" else json.loads(denied):
        fs[path] = "deny"

    # The app server has no --ignore-user-config flag. Disable every configured MCP server explicitly there too.
    path = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
    config = tomllib.loads(path.read_text(encoding="utf-8")) if role in ("task-interviewer", "task-requester", "task-session-worker") and path.is_file() else {}
    servers = {name: {"enabled": False} for name in config.get("mcp_servers", {})}
    permissions = {"filesystem": fs, "network": {"enabled": False}}
    found = {"project_bytes": "32768" if slots.get("backend") else "0",
             "permission_profile": _toml(permissions), "disabled_servers": _toml(servers),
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

def _codex_usage(total, *, stream=False, legacy=False):
    if not isinstance(total, dict):
        return None
    if stream:
        inputs, output = total.get("input_tokens"), total.get("output_tokens")
        cached, written, reported = total.get("cached_input_tokens",0), 0, total.get("total_tokens")
    else:
        inputs, output = total.get("inputTokens"), total.get("outputTokens")
        cached, written, reported = total.get("cachedInputTokens"), total.get("cacheWriteInputTokens",0), total.get("totalTokens")
    if any(type(v) is not int or v < 0 for v in (inputs, output, cached, written)):
        return None
    missing = ("total_tokens" if stream else "totalTokens") not in total
    if cached + written > inputs or not (missing and (legacy or stream) or type(reported) is int and reported == inputs+output):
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
        self.discovery = bool(slots.get("backend"))
        self.actions = []

    def request(self, method, params):
        self.serial += 1
        return json.dumps({"id": self.serial, "method": method, "params": params})

    def turn(self):
        options = {"threadId": self.thread, "input": [{"type": "text", "text": self.prompt}], "effort": self.effort,
                   "serviceTier": "default"}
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
        event = json_object(line)
        if "method" in event and "id" in event:
            return [json.dumps({"id": event["id"], "error": {"code": -32601, "message": "Unattended requests are refused"}})]
        if event.get("id") == self.serial and "error" in event:
            self.error = (event["error"] or {}).get("message") or "session request failed"
            return []
        if event.get("id") == self.serial == 1 and "result" in event:
            return [json.dumps({"method": "initialized"}), self.request("thread/start", {
                "cwd": self.cwd, "runtimeWorkspaceRoots": [self.cwd], "ephemeral": True,
                "approvalPolicy": "never", "permissions": "briefbench",
                "allowProviderModelFallback": False, "serviceTier": "default", "useSearchMcp": False,
                "multiAgentMode": "none",
                **({"developerInstructions": self.instructions} if self.instructions else {})})]
        if event.get("id") == self.serial == 2 and "result" in event:
            result = event["result"]
            if result.get("approvalPolicy") != "never" or (result.get("activePermissionProfile") or {}).get("id") != "briefbench":
                raise ValueError("the requested confined permission profile was not applied")
            invalid_if(self.model and (result.get("model"), result.get("modelProvider"), result.get("reasoningEffort")) != (
                    self.model, "openai", self.effort), "the requested session model, provider or effort was not applied")
            if result.get("serviceTier") not in (None, "default") or result.get("multiAgentMode") == "proactive":
                raise ValueError("the session did not retain standard speed and single-worker operation")
            if self.discovery and not any(Path(p) == Path(self.cwd) / "AGENTS.md" for p in result.get("instructionSources", [])):
                raise ValueError("the host did not load project instructions")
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
            usage = _codex_usage((params.get("tokenUsage") or {}).get("total"))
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
        elif item.get("type") == "commandExecution":
            self.actions.append((item.get("command", ""), item.get("exitCode"), item.get("aggregatedOutput") or ""))
        elif (item.get("type")=="collabAgentToolCall" and item.get("tool")=="wait" and item.get("status")=="completed"
              and item.get("receiverThreadIds")==[] and item.get("agentsStates") in ({},[]) and not item.get("prompt")):
            return  # An idle wait has no recipient. Continue reading through the final usage receipt.
        elif (item.get("type")=="mcpToolCall" and item.get("server")=="codex" and item.get("tool")=="list_mcp_resources"
              and item.get("status")=="completed" and item.get("arguments") in ({},None) and not item.get("pluginId")
              and not item.get("error") and item.get("result")=={"content":[{"type":"text","text":'{"resources":[]}'}],
                                                               "structuredContent":None,"_meta":None}):
            return  # Local empty inventory, no server or resource accessed.
        elif item.get("type") in ("mcpToolCall", "collabAgentToolCall", "webSearch"):
            turn.failure = "unexpected external tool use"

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
        return Reply(turn.text, tokens, self.model, turn.failure, usage)

def _codex_actions(stdout):
    # RPC startup replies include internal paths; retain all actual actions, outputs and errors for the scan.
    return "\n".join(line for line, event in _stream_events(stdout)
                     if event is None or not {"id","result"} <= event.keys() or event.keys() & {"method","error","type"})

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
    found = {model: _reported_counts(fields, _CLAUDE_MODEL_COUNTS) for model, fields in reported.items()}
    return found if all(found.values()) else None

def _claude_accounted_usage(main, by_model):
    if not main or not by_model:
        return None
    total = {key: sum(counts[key] for counts in by_model.values()) for key in _CLAUDE_TURN_COUNTS}
    return total if all(total[k] >= v for k,v in main.items()) else None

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
    for line, row in _stream_events(stdout):
        if row is None:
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
            row = json_object(line)
        except (ValueError, RecursionError):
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

# Restricted panel roles run on a single subscription. There is no API, model or CLI fallback.
ARTICLE_WORKER = "claude-code"

REPORT_CHECK = "python3 -B -m unittest"

def report_trace(turns):
    """Match the last foreground run to a completed edit and final delivery in the same private session."""
    calls, pending, edits, session = {}, None, 0, None
    runs = 0
    checked, state, output, answer = -1, "unrun", "", None
    for turn in turns:
        invalid_if(answer is not None and answer["action"] != "ask")
        answer = submitted = None
        for line in turn.splitlines():
            event = json_object(line)
            kind = event.get("type")
            invalid_if(answer is not None or event.get("parent_tool_use_id") is not None)
            if "session_id" in event:
                session = session or event["session_id"]
                invalid_if(not isinstance(session,str) or not session or session!=event["session_id"])
            if kind=="result":
                invalid_if(not event.get("session_id") or pending or "Read" in calls.values() or event.get("is_error"))
                answer = event["structured_output"]
                invalid_if(not isinstance(answer,dict) or submitted is not None and answer!=submitted)
                continue
            for block in (event.get("message") or {}).get("content", []):
                if not isinstance(block,dict):
                    continue
                if block.get("type")=="tool_use":
                    key, name = block["id"], block["name"]
                    invalid_if(kind!="assistant" or not isinstance(key,str) or not key or key in calls or submitted is not None)
                    calls[key] = name
                    invalid_if(name=="Bash" and (block["input"]["command"].strip()!=REPORT_CHECK or block["input"].get("run_in_background")))
                    invalid_if(name in ("Edit","Write") and Path(block["input"]["file_path"]).name!="report.py")
                    if name in ("Edit","Write","Bash"):
                        invalid_if(pending)
                        pending = key
                    elif name=="StructuredOutput":
                        invalid_if(pending or not isinstance(block["input"],dict))
                        submitted = block["input"]
                    else:
                        invalid_if(name!="Read")
                if block.get("type")=="tool_result":
                    key = block["tool_use_id"]
                    invalid_if(kind!="user" or not calls.get(key))
                    name, calls[key] = calls[key], None
                    if key==pending:
                        pending = None
                    error = block.get("is_error",False)
                    invalid_if(type(error) is not bool)
                    if name in ("Edit","Write"):
                        edits += not error
                    elif name=="Bash":
                        output = block["content"]
                        if isinstance(output,list):
                            invalid_if(any(b["type"]!="text" for b in output))
                            output = "\n".join(b["text"] for b in output)
                        invalid_if(not isinstance(output,str))
                        runs += 1
                        checked, state = edits, "failed" if error else "passed"
        invalid_if(not isinstance(answer,dict) or pending)
    return ("stale" if 0<=checked<edits else state), output.strip(), edits, answer, runs

def _panel_tools(role, panel):
    if role == "task-requester":
        return ""
    if role == "task-interviewer":
        return "Read"
    invalid_if(role != "task-session-worker" or panel not in ("delivery","batch","reports"), "unsupported panel role")
    return "Read,Edit,Write" if panel == "delivery" else _WORK_TOOLS

def _claude_panel(executable, role, s):
    version = re.search(r"\b(\d+)\.(\d+)\.(\d+)\b", s["version"])
    invalid_if(not version or tuple(map(int,version.groups())) < (2,1,248), "restricted mode requires Claude Code 2.1.248 or later")
    tools = _panel_tools(role, s["panel"])
    settings = {"disableAllHooks":True, "autoMemoryEnabled":False, "fastMode":False,
                "permissions":{"deny":json.loads(s["deny_rules"]) if s["deny_rules"] != "{deny_rules}" else ["{deny_rules}"]}}
    if "Bash" in tools:
        settings.update(sandbox={"enabled":True, "failIfUnavailable":True, "allowUnsandboxedCommands":False,
                         "autoAllowBashIfSandboxed":False, "network":{"allowedDomains":[]},
                         "filesystem":{"denyRead":json.loads(s["deny"]) if s["deny"] != "{deny}" else ["{deny}"]}})
        command = REPORT_CHECK if s["panel"]=="reports" else f"python3 -B sample_preview.py {s.get('case','{case}')}"
        settings["permissions"]["allow"] = [f"Bash({command})"]
        if s["panel"]=="reports":
            settings["permissions"]["deny"] += ["Edit(./README.md)", "Edit(./test_report.py)"]
    cmd = [executable, *_STREAM, "--restricted", "--no-session-persistence", "--disable-slash-commands",
           "--strict-mcp-config", "--permission-prompts", "none", "--tools", tools, "--settings", json.dumps(settings),
           "--effort", s["effort"], "--model", s["model"]]
    if "Write" in tools:
        cmd.extend(["--permission-mode", "acceptEdits"])
    if s.get("fixed_schema",True):
        cmd.extend(["--json-schema", s["schema_json"]])
    if role == "task-session-worker" and s.get("instructions") and (s.get("fixed_schema") or s["panel"]=="delivery"):
        cmd.extend(["--append-system-prompt", s["instructions"]])
    return cmd

def _claude_allowance(executable, environ, model, effort, salt):
    """Auth status proves a local subscription, never the state of the user's usage-credit switch."""
    if (environ.get("CLAUDE_CODE_OAUTH_TOKEN") or model != AGENTS[ARTICLE_WORKER].default_model or effort != "medium"):
        raise ValueError("use a local plan login with the supported settings")
    status = subprocess.run([executable, "auth", "status"], capture_output=True, stdin=subprocess.DEVNULL,
                            env=agent_env(environ), timeout=30, text=True)
    invalid_if(status.returncode or not _claude_on_plan(status.stdout), "unverified subscription")
    report = json_object(status.stdout)
    plan, identity = report.get("subscriptionType"), report.get("email") or report.get("accountUuid")
    invalid_if(plan not in ("pro","max","ultra","enterprise") or not identity or report.get("apiProvider") != "firstParty", "unverified subscription")
    owner = hashlib.sha256((salt + identity + str(report.get("orgId"))).encode()).hexdigest()
    at,windows = time(),{}
    if plan=="enterprise":
        from datetime import datetime
        from .budget import number
        invalid_if(environ.get("CLAUDE_CONFIG_DIR"), "Use the verified local account.")
        data = json_object((Path(environ["HOME"])/".claude.json").read_bytes())
        seat,cache = data["oauthAccount"],data["cachedUsageUtilization"]
        at,meter = cache["fetchedAtMs"]/1000,cache["utilization"]
        invalid_if(not (0<=time()-at<=120 and seat["emailAddress"]==identity and report.get("orgId") and seat["organizationUuid"]==report["orgId"]
                   and seat["accountUuid"] and seat["accountUuid"]==cache["accountUuid"] and seat["billingType"]=="stripe_subscription_contracted"
                   and seat["seatTier"]=="enterprise_tier_1" and seat["userRateLimitTier"]=="default_claude_max_5x"), "Unverified seat or stale reading.")
        extra = meter["extra_usage"]
        invalid_if(extra["is_enabled"] is not False and not (extra["is_enabled"] is True and extra["utilization"]==100
                   and number(extra["used_credits"]) and number(extra["monthly_limit"])
                   and extra["used_credits"]>=extra["monthly_limit"]>0 and data.get("cachedExtraUsageDisabledReason")=="org_spend_cap_reached"), "Verify extra usage first.")
        for name,key in (("five_hour","general/300"),("seven_day","general/10080"),("seven_day_opus","opus/10080")):
            if name!="seven_day_opus" or meter[name] is not None:
                w = meter[name]
                reset = datetime.fromisoformat(w["resets_at"])
                invalid_if(not reset.tzinfo or w.get("locked_reason") or not number(w["utilization"]) or not 0<=w["utilization"]<100, "No included allowance.")
                windows[key] = dict(used=w["utilization"],reset=reset.timestamp(),precision=1)
    return {"source":"subscription login", "account":owner, "plan":plan, "at":at, "windows":windows,
            "ordinary":True, "paid":None, "attestation_required":True}

class _ClaudeTaskSession(_ClaudeChatStream):
    version = "structured-task-stream/1"

    def __init__(self, cwd, slots):
        self.panel = slots.get("panel")
        self.writable = slots["role"]=="task-session-worker" if self.panel else bool(slots.get("instructions"))
        tools = _panel_tools(slots["role"],self.panel) if self.panel else _WORK_TOOLS if self.writable else _READ_TOOLS
        self.actions, self.commands, self.allowance_stop = [], {}, False
        self.structured = self.panel and slots["fixed_schema"]
        super().__init__(slots["model"], monotonic, [*filter(None,tools.split(",")), "StructuredOutput"])
        self.thread = None

    def stage(self, phase, schema):
        invalid_if((phase == "execute") != self.writable, "the requested session stage differs from its fixed tool permissions")

    def message(self, prompt):
        self.begin()
        return [_claude_message(prompt)]

    def receive(self, line):
        self(line)
        if self.panel:
            row = json_object(line)
            if row.get("type")=="system" and row.get("subtype")=="init":
                self.allowance_stop |= row.get("apiKeySource") not in (None,"","none")
            if row.get("type")=="rate_limit_event":
                limits = row.get("rate_limit_info") or {}
                self.allowance_stop |= limits.get("status") != "allowed" or bool(limits.get("isUsingOverage") or limits.get("is_using_overage"))
            for block in (row.get("message") or {}).get("content",[]):
                if not isinstance(block,dict):
                    continue
                if block.get("type")=="tool_use" and block.get("name")=="Bash":
                    self.commands[block["id"]] = block["input"]["command"]
                if block.get("type")=="tool_result" and (cmd:=self.commands.pop(block.get("tool_use_id"),None)):
                    self.actions.append((cmd,int(bool(block.get("is_error"))),str(block.get("content",""))))
        return []

    @property
    def finished(self):
        return self.result is not None

    def reply(self):
        reply = self.finish().reply
        if self.allowance_stop:
            reply = replace(reply, error="unexpected billing source, subscription limit warning or overage signal. Stop and inspect usage.")
        if self.structured and not isinstance((self.result or {}).get("structured_output"),dict):
            reply = replace(reply, error=reply.error or "missing structured output")
        session = (self.result or {}).get("session_id")
        if not isinstance(session, str) or not session or (self.thread and session != self.thread):
            return replace(reply, error=reply.error or "missing or changed worker session identity")
        self.thread = session
        return reply

def _codex_info(executable, environ, model, effort):
    """Read supported account metadata in memory. No threads, turns or raw stdout on disk."""
    from . import runner
    with tempfile.TemporaryDirectory(prefix="bb-account-") as cwd:
        argv = AGENTS["codex"].argv(executable, "task-interviewer", model=model, effort=effort, deny="[]")
        p = runner.spawn(argv, cwd, agent_env(environ), subprocess.PIPE, subprocess.DEVNULL, stream=True)
        events = queue.SimpleQueue()
        def receive():
            try:
                for line in p.stdout:
                    events.put(json_object(line))
            except (ValueError, RecursionError):
                return
            finally:
                events.put({})
        reader = threading.Thread(target=receive, daemon=True)
        reader.start()
        client = {"clientInfo": {"name": "briefbench", "version": "1"}, "capabilities": {"experimentalApi": True}}
        queries = [("initialize", client), ("initialized", None), ("config/read", {"includeLayers": False}),
                   ("mcpServerStatus/list", {}), ("account/read", {"refreshToken": False}),
                   ("model/list", {"limit": 100}), ("account/rateLimits/read", {})]
        reply, deadline = {}, monotonic() + 55
        try:
            for number, (method, params) in enumerate(queries):
                obj = {"method": method}
                if params is not None:
                    obj.update(id=number, params=params)
                p.stdin.write((json.dumps(obj) + "\n").encode())
                p.stdin.flush()
                while params is not None:
                    event = events.get(timeout=max(0, deadline - monotonic()))
                    invalid_if(not event or "method" in event and "id" in event or monotonic() > deadline, "unexpected account service response")
                    if event.get("id") == number:
                        reply[method] = event["result"]
                        break
            return reply
        except (KeyError, queue.Empty, OSError):
            raise ValueError("account service unavailable or unsupported") from None
        finally:
            runner.stop(p)
            reader.join(5)
            p.stdin.close()
            p.stdout.close()

def _codex_allowance(executable, environ, model, effort, salt):
    data = _codex_info(executable, environ, model, effort)
    config, servers = data["config/read"]["config"], data["mcpServerStatus/list"]
    invalid_if((config.get("forced_login_method") != "chatgpt" or config.get("model_provider") != "openai"
            or config.get("openai_base_url") or config.get("model_providers")
            or config.get("chatgpt_base_url", "").rstrip("/") != "https://chatgpt.com/backend-api"
            or config.get("service_tier") not in (None, "default") or config.get("approval_policy") != "never"
            or config.get("default_permissions") != "briefbench" or config.get("web_search") != "disabled"
            or os.name == "nt" and config.get("windows", {}).get("sandbox") != "mxc"
            or any(config.get(k) for k in ("notify", "developer_instructions", "model_instructions_file", "profile"))
            or any(config["features"].get(k) is not False for k in ("apps", "hooks", "memories", "plugins", "computer_use"))
            or any(s.get("enabled") is not False for s in config["mcp_servers"].values()) or servers.get("nextCursor")
            or any(s["name"] not in ("node_repl", "cua_repl") or s["tools"] not in ([], {}) or s["resources"] != []
                   or s.get("resourceTemplates", []) != [] for s in servers["data"])), "unexpected host routing, permissions or tools")
    account = data["account/read"]["account"]
    rates = data["account/rateLimits/read"]
    plan = account["planType"]
    invalid_if((account["type"] != "chatgpt" or not rates.get("accountId") or plan not in ("plus", "pro", "prolite", "promax")
            or rates.get("ordinaryUsageAllowed") is not True), "ordinary personal subscription access is unverified")
    eligible = [m for m in data["model/list"]["data"] if m["model"] == model and not m.get("hidden")
                and m.get("defaultServiceTier") in (None, "default")
                and any(r["reasoningEffort"] == effort for r in m["supportedReasoningEfforts"])]
    invalid_if(not eligible, "configured model or effort not available at standard speed")
    pools = rates.get("rateLimitsByLimitId") or {}
    fallback = rates.get("rateLimits") or {}
    base = pools.get("codex") or fallback
    invalid_if((fallback.get("limitId") not in (None, "codex") or fallback.get("planType") not in (None, plan)
            or fallback.get("credits") not in (None, base.get("credits"))
            or fallback.get("rateLimitReachedType") or fallback.get("spendControlReached")), "conflicting subscription status")
    invalid_if(base.get("planType") != plan or not base.get("credits"), "plan or credits unverified")
    windows = {}
    for name, pool in {**pools, "codex": base}.items():
        if not pool or name != "codex" and pool.get("normalModelSlug") not in (None, model):
            continue
        credits = base["credits"] if pool.get("credits") is None else pool["credits"]
        if (pool.get("limitId") not in (None, name) or credits.get("hasCredits") is not False or credits.get("unlimited") is not False
                or pool.get("rateLimitReachedType") or pool.get("spendControlReached") or pool.get("planType") not in (None, plan)):
            raise ValueError("subscription pool unavailable")
        for view in (pool, fallback) if name == "codex" else (pool,):
            for slot in ("primary", "secondary"):
                if w := view.get(slot):
                    duration = w["windowDurationMins"]
                    key = f"{name}/{duration}"
                    window = {"used": w["usedPercent"], "reset": w["resetsAt"], "precision": 1}
                    if type(duration) is not int or duration <= 0 or windows.setdefault(key, window) != window:
                        raise ValueError("ambiguous allowance windows")
    identity = hashlib.sha256((salt + rates["accountId"]).encode()).hexdigest()
    return {"source": "app-server", "account": identity, "plan": plan, "at": time(), "windows": windows,
            "ordinary": True, "paid": False}

def status_windows(event, model):
    """Only fields from an already supplied status-line event. Never start a session to obtain one."""
    limits = event.get("rate_limits") or {}
    found = {f"general/{duration}": {"used": row["used_percentage"], "reset": row["resets_at"], "precision": 1}
             for name, duration in (("seven_day", 10080), ("five_hour", 300)) if (row := limits.get(name))}
    if "fable" in model.lower():
        found["model/10080"] = None  # no documented status-line measurement for this sublimit
    return found

def _claude_on_plan(report: str) -> bool:
    try:
        status = json_object(report)
    except ValueError:
        return False
    return (status.get("loggedIn") is True and status.get("authMethod") == "claude.ai"
            and not status.get("apiKeySource") and status.get("apiProvider", "firstParty") == "firstParty")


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
          turn_done=_claude_turn_done, configure_effort=_claude_effort, panel=_claude_panel, allowance=_claude_allowance),
    Agent("codex", "openai", ("codex",),
          ("/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex",),
          ("login", "status"), lambda report: report.strip().lower() == "logged in using chatgpt",
          "Open the ChatGPT app, or run `codex login`, and sign in with ChatGPT rather than an API key.",
          {"worker": ("exec", "--json", "--ephemeral", "-s", "workspace-write", "?--model={model}", "--", "{prompt}"),
           "task-worker": (*_CODEX_EXEC, *_CODEX_CONFINED, "?--model={model}", "--", "{prompt}"),
           "task-asker": (*_CODEX_EXEC, *_CODEX_CONFINED, "--output-schema", "{schema}", "?--model={model}",
                          "--", "{prompt}"),
           "task-rewriter": (*_CODEX_EXEC, *_CODEX_CONFINED, "?--model={model}", "--", "{prompt}"),
           "task-reviewer": (*_CODEX_EXEC, *_CODEX_CONFINED, "?--model={model}", "-c", "review_model={review_model}",
                             "review", "--commit", "{commit}"),
           "task-interviewer": (*_SESSION_FLAGS, *_CODEX_CONFINED,
                                '?--config=model="{model}"'),
           "task-requester": (*_SESSION_FLAGS, *_CODEX_CONFINED, "-c", "features.shell_tool=false",
                              "-c", "features.unified_exec=false", '?--config=model="{model}"'),
           "task-session-worker": (*_SESSION_FLAGS, *_CODEX_CONFINED, "-c",
                                   "permissions.briefbench-execute={execution_profile}", '?--config=model="{model}"'),
           "confined-grader": (*_WINDOWS_FLAGS, "-c", 'default_permissions="briefbench-grade"', "-c",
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
          configure_effort=_codex_effort, readonly_worker_inputs=True, allowance=_codex_allowance),
)}
