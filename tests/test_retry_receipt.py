"""The Claude Code retry receipt: turn-local usage and conservative evidence that the worker ran the tests."""
import json
from uuid import uuid4

import pytest

from briefbench import presets

AGENT = "claude-code"


def observed(agent, tools, *, costs=True, complete=True):
    result = {"type": "result", "session_id": str(uuid4()), "result": "The fixture draft is saved.",
              "total_cost_usd": 8.0, "usage": {"input_tokens": 10, "output_tokens": 4,
                                               "cache_creation_input_tokens": 1, "cache_read_input_tokens": 5}}
    model = {"inputTokens": 10, "outputTokens": 4, "cacheCreationInputTokens": 1, "cacheReadInputTokens": 5}
    aux = {"inputTokens": 2, "outputTokens": 1, "cacheCreationInputTokens": 0, "cacheReadInputTokens": 0}
    if costs:
        model["costUSD"], aux["costUSD"] = 0.02, 0.01
    if complete:
        result["model_usage_since_last_result"] = {agent.default_model: model, "background": aux}
    event = {"type": "assistant", "message": {"model": agent.default_model, "content": [
        {"type": "tool_use", "name": tool, "input": inputs} for tool, inputs in tools]}}
    return agent.retry_receipt(json.dumps(event) + "\n" + json.dumps(result))


@pytest.mark.parametrize("actions, expected", [([], "skipped"),
    ([("Read", {"file_path": "test_report.py"}), ("Glob", {}), ("Bash", {"command": "git status --short"})], "skipped"),
    ([("Bash", {"command": "python3 -B -m unittest"})], "observed"),
    ([("Bash", {"command": "./check.sh"})], "unverified"),
    ([("Bash", {"command": "cat report.py && run_tests"})], "unverified"),
    ([("Bash", {"command": "rg --pre=./check.sh price ."})], "unverified"),
    ([("Agent", {})], "unverified")])
def test_worker_receipt_meters_new_calls_and_classifies_the_test_evidence(actions, expected):
    reply = observed(presets.AGENTS[AGENT], actions)
    assert reply.test_run == expected and reply.session_id
    assert reply.reply.tokens == 23
    assert reply.reply.cost_usd == pytest.approx(.03)
    assert reply.reply.usage == {"input": 12, "cache_write": 1, "cache_read": 5, "output": 5}
