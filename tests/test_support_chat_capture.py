"""Exercise the chat transport and persistent spend stops with a scripted local process."""
import json
import os
from pathlib import Path
import runpy
import shlex
import sys

import pytest

from briefbench import log, presets, tasks
from briefbench.errors import AgentError, ConfigError

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = runpy.run_path(str(ROOT / "scripts/support_chat_capture.py"))
MATERIALS = runpy.run_path(str(ROOT / "scripts/materials/support_chat.py"))
PROMPT = "You are a helpful assistant."

STUB = '''
import json
import os
from pathlib import Path
import sys

if sys.argv[1:] == ["--version"]:
    print("stream fixture 1")
    sys.exit()
if sys.argv[1:] == ["auth", "status"]:
    print(json.dumps({"loggedIn": True, "authMethod": "claude.ai"}))
    sys.exit()

def emit(value):
    print(json.dumps(value), flush=True)

def stream_delta(delta, **source):
    emit({"type": "stream_event", "event": {"type": "content_block_delta", "delta": delta}, **source})

assert not any(key in os.environ for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "BRIEFBENCH_HOME"))
assert not list(Path.cwd().iterdir())
mode = os.environ.get("CHAT_FIXTURE", "success")
model = sys.argv[sys.argv.index("--model") + 1]
emit({"type": "system", "subtype": "init", "tools": [], "mcp_servers": []})
for turn, line in enumerate(sys.stdin, 1):
    message = json.loads(line)["message"]
    assert message["role"] == "user" and message["content"]
    if mode == "wrong-model":
        model = "fixture-fallback"
    emit({"type": "stream_event", "event": {"type": "message_start", "message": {"model": model}}})
    stream_delta({"type": "thinking_delta", "thinking": "fixture thought"})
    stream_delta({"type": "text_delta", "text": "   "})
    stream_delta({"type": "text_delta", "text": "other"}, parent_tool_use_id="fixture-child")
    if mode != "buffered":
        stream_delta({"type": "text_delta", "text": "Visible"})
    if mode == "tool":
        emit({"type": "stream_event", "event": {"type": "content_block_start", "content_block": {"type": "tool_use"}}})
    if mode == "eof":
        sys.exit(1)
    usage = {"input_tokens": 11, "cache_creation_input_tokens": 7, "cache_read_input_tokens": 9, "output_tokens": 5}
    cumulative = {"inputTokens": 11 * turn, "cacheCreationInputTokens": 7 * turn,
                  "cacheReadInputTokens": 9 * turn, "outputTokens": 5 * turn}
    if mode == "mismatch":
        cumulative["outputTokens"] += 3
    by_model = {model: cumulative}
    since_last = {model: {"inputTokens": 11, "cacheCreationInputTokens": 7, "cacheReadInputTokens": 9, "outputTokens": 5}}
    if mode == "auxiliary":
        extra = {"inputTokens": 2, "cacheCreationInputTokens": 0, "cacheReadInputTokens": 1, "outputTokens": 3}
        by_model["fixture-auxiliary"] = {key: value * turn for key, value in extra.items()}
        since_last["fixture-auxiliary"] = extra
    emit({"type": "result", "result": f"Visible reply {turn}", "usage": usage,
          "subagent_stats": {"spawned": int(mode == "delegation"), "requested": {"foreground": 0}, "by_type": {}},
          "total_cost_usd": turn * .01, "modelUsage": by_model,
          "model_usage_since_last_result": since_last})
'''


@pytest.fixture
def prepare(tmp_path):
    stub = tmp_path / "fixture.py"
    stub.write_text(STUB)
    executable = tmp_path / "fixture"
    executable.write_text("#!/bin/sh\nexec " + shlex.join([sys.executable, str(stub)]) + ' "$@"\n')
    executable.chmod(0o700)
    keys = tmp_path / "keys"
    MATERIALS["make"](tmp_path / "repos", keys, ("hours",))
    task = tasks.load(keys / "hours" / "task.json")
    agent = presets.AGENTS["claude-code"]
    env = dict(os.environ, BRIEFBENCH_HOME=str(tmp_path / "receipts"), ANTHROPIC_API_KEY="fixture-secret-value")
    settings = {"model": agent.default_model, "effort": "medium"}
    worker = CAPTURE["worker_settings"](agent, str(executable), settings, 5, env)
    return task, agent, worker, env


def test_captures_a_persistent_chat_with_reconciled_per_turn_usage(prepare):
    task, agent, worker, env = prepare
    argv = worker["argv"]
    assert argv[argv.index("--system-prompt") + 1] == "{system_prompt}"
    assert argv[argv.index("--effort") + 1] == "medium"
    assert "--include-partial-messages" in argv and argv[argv.index("--tools") + 1] == ""
    capture = CAPTURE["Capture"]("fixture-chat", worker, agent, env, 200)
    transcript = capture.session(task, "hours-1", "neutral", PROMPT, comparison="deliberate")
    assert [row["reply"] for row in transcript] == [f"Visible reply {turn}" for turn in (1, 2, 3)]
    calls = log.workflow_calls(capture.records())
    assert [row["tokens"] for row in calls] == [32] * 3
    assert [row["cost_usd"] for row in calls] == pytest.approx([.01] * 3)
    assert [row["usage"]["cache_read"] for row in calls] == [9] * 3
    assert all(row["first_text_seconds"] >= 0 and row["complete"] for row in calls)
    assert capture.records()[-1]["kind"] == "workflow-chat-capture"
    with pytest.raises(ConfigError, match="already has saved work"):
        capture.session(task, "hours-1", "neutral", PROMPT, comparison="role")


def test_meters_auxiliary_calls_without_changing_the_visible_model(prepare):
    task, agent, worker, env = prepare
    capture = CAPTURE["Capture"]("fixture-chat", worker, agent, env | {"CHAT_FIXTURE": "auxiliary"}, 200)
    capture.session(task, "hours-1", "neutral", PROMPT, comparison="deliberate")
    for call in log.workflow_calls(capture.records()):
        assert call["tokens"] == 38 and call["auxiliary_tokens"] == 6
        assert call["model"] == agent.default_model and call["complete"]
        assert call["usage"] == {"input": 13, "cache_write": 7, "cache_read": 10, "output": 8}


def test_ordinary_worker_includes_new_per_turn_auxiliary_usage():
    main = {"inputTokens": 11, "cacheCreationInputTokens": 7, "cacheReadInputTokens": 9, "outputTokens": 5}
    extra = {"inputTokens": 2, "cacheCreationInputTokens": 0, "cacheReadInputTokens": 1, "outputTokens": 23}
    by_model = {"fixture-primary": main, "fixture-auxiliary": extra}
    receipt = {"type": "result", "result": "reply", "total_cost_usd": .025,
               "usage": {"input_tokens": 11, "cache_creation_input_tokens": 7, "cache_read_input_tokens": 9,
                         "output_tokens": 5}, "modelUsage": by_model, "model_usage_since_last_result": by_model}
    parse = presets.AGENTS["claude-code"].parse
    reply = parse(json.dumps(receipt))
    assert reply.tokens == 58 and reply.usage == {"input": 13, "cache_write": 7, "cache_read": 10, "output": 28}
    assert reply.model == "fixture-primary" and reply.cost_usd == .025
    invalid = parse(json.dumps(receipt | {"model_usage_since_last_result": {"fixture-primary": {"outputTokens": 5}}}))
    assert invalid.tokens is None and invalid.usage is None


@pytest.mark.parametrize("order", [("neutral", "deliberate"), ("deliberate", "neutral")])
def test_uses_shared_neutral_usage_and_stops_before_the_next_turn(prepare, order):
    task, agent, worker, env = prepare
    capture = CAPTURE["Capture"]("fixture-chat", worker, agent, env, 110)
    prompts = {"neutral": PROMPT, "deliberate": PROMPT + "\nThink carefully before answering."}
    first, second = order
    capture.session(task, "hours-1", first, prompts[first], comparison="deliberate")
    with pytest.raises(AgentError, match="token ceiling"):
        capture.session(task, "hours-1", second, prompts[second], comparison="deliberate")
    assert [row["tokens"] for row in log.workflow_calls(capture.records())] == [32] * 4
    assert [row["side"] for row in capture.records() if row["kind"] == "workflow-chat-capture"] == [first]
    if second == "neutral":
        with pytest.raises(AgentError, match="incomplete session"):
            capture.available("role")
    else:
        capture.available("role")


@pytest.mark.parametrize("mode, unknown", [("eof", True), ("mismatch", True), ("buffered", False),
                                            ("wrong-model", False), ("tool", False), ("delegation", False)])
def test_unusable_turn_stops_the_comparison_and_retains_known_spend(prepare, mode, unknown):
    task, agent, worker, env = prepare
    capture = CAPTURE["Capture"]("fixture-chat", worker, agent, env | {"CHAT_FIXTURE": mode}, 200)
    with pytest.raises(AgentError, match="stopped during a metered turn"):
        capture.session(task, "hours-1", "neutral", PROMPT, comparison="deliberate")
    calls = log.workflow_calls(capture.records())
    assert len(calls) == 1
    if unknown:
        assert calls == [{}]
    else:
        assert calls[0]["tokens"] == 32 and not calls[0]["complete"]
    with pytest.raises(AgentError, match="unknown worker usage" if unknown else "incomplete session"):
        capture.session(task, "hours-2", "neutral", PROMPT, comparison="deliberate")


def test_summary_uses_the_first_main_visible_text_event():
    agent = presets.AGENTS["claude-code"]
    clock = iter((20.0, 20.25, 20.5))
    stream = agent.chat_stream(agent.default_model, lambda: next(clock))
    stream.begin()

    def emit(delta, parent=None):
        return stream(json.dumps({"type": "stream_event", "parent_tool_use_id": parent,
                                  "event": {"type": "content_block_delta", "delta": delta}}))

    assert not emit({"type": "thinking_delta", "thinking": "ignored"})
    assert not emit({"type": "text_delta", "text": " \n"})
    assert not emit({"type": "text_delta", "text": "child"}, parent="other")
    assert not emit({"type": "text_delta", "text": "first"})
    assert not emit({"type": "text_delta", "text": "later"})
    assert stream.finish().first_text_seconds == .25
