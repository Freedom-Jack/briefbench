"""Private AI assessments have a separate reviewer, immutable receipts and metered stops."""
from dataclasses import replace
import json
import os
from pathlib import Path
import runpy

import pytest

from briefbench import log, presets
from briefbench.errors import AgentError, ConfigError

module = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'scripts/packet_reviewer.py'))
review = module['review_request']


def packet():
    return {'study': 'sample', 'id': 'first', 'workers': ['codex'], 'reviewer': 'claude-code',
            'model': 'fake-model-1', 'budget': 100, 'instructions': 'Grade the anonymous sample.',
            'packet': {'sample': 'Example'}, 'schema': {'type': 'object'}}


def test_reuses_only_the_same_packet_within_budget(agents):
    request = packet()
    assert review(request, os.environ, execute=False) is None
    assert not agents()
    path = review(request, os.environ, execute=True)
    receipt = json.loads(path.read_text())
    assert receipt['tokens'] > 0 and receipt['reviewer'].startswith('ai:claude-code/')
    assert review(request, os.environ, execute=True) == path
    assert len(agents()) == 1
    with pytest.raises(ConfigError, match='different packet'):
        review(request | {'packet': {}}, os.environ, execute=True)
    with pytest.raises(ConfigError, match='independent'):
        review(request | {'workers': ['claude-code']}, os.environ, execute=False)
    assert len(agents()) == 1


def test_unknown_review_usage_stops_later_packets(agents, monkeypatch):
    monkeypatch.setenv('FAKE_JUDGE', 'fail')
    with pytest.raises(AgentError, match='metered'):
        review(packet(), os.environ, execute=True)
    with pytest.raises(AgentError, match='Unknown'):
        review(packet() | {'id': 'second'}, os.environ, execute=True)
    assert log.workflow_calls(log.read_entries(log.data_dir(os.environ) / log.LOG_NAME)) == [{}]
    assert len(agents()) == 1


def test_packet_grade_requires_typed_rubric_result_and_preserves_failed_usage(agents):
    schema = {'type': 'object', 'required': ['grade'], 'additionalProperties': False,
              'properties': {'grade': {'type': 'array', 'items': {'type': ['integer', 'null'],
                                                                'enum': [0, 1, None]}}}}
    request = packet() | {'schema': schema}
    assert module['conforms']({'grade': [0, 1, None]}, schema)
    for wrong in ({'grade': [True]}, {'grade': [2]}, {'grade': 1}, {'grade': [], 'hint': 'pass'}, {}):
        assert not module['conforms'](wrong, schema)
    with pytest.raises(ConfigError, match='Unsupported reviewer schema'):
        review(request | {'schema': schema | {'anyOf': []}}, os.environ, execute=True)
    assert not agents()
    with pytest.raises(AgentError, match='metered structured assessment'):
        review(request, os.environ, execute=True)
    calls = log.workflow_calls(log.read_entries(log.data_dir(os.environ) / log.LOG_NAME))
    assert len(calls) == 1 and calls[0]['tokens'] > 0 and not calls[0]['ok']
    with pytest.raises(AgentError, match='failed'):
        review(request, os.environ, execute=True)
    assert len(agents()) == 1


def test_duplicate_or_lost_review_receipt_cannot_be_reused(agents):
    request = packet()
    path = review(request, os.environ, execute=True)
    payload = path.read_bytes()
    path.unlink()
    with pytest.raises(ConfigError, match='missing'):
        review(request, os.environ, execute=True)
    path.write_bytes(payload)
    ledger = log.data_dir(os.environ) / log.LOG_NAME
    row = log.read_entries(ledger)[-1]
    log.append(ledger, row | log.header('workflow-turn-finish'), [])
    with pytest.raises(AgentError, match='duplicate'):
        review(request, os.environ, execute=True)
    assert len(agents()) == 1


def test_reviewer_spending_ceiling_survives_resume(agents):
    request = packet() | {'budget': 1}
    path = review(request, os.environ, execute=True)
    assert json.loads(path.read_bytes())['tokens'] >= request['budget']
    assert review(request, os.environ, execute=True) == path
    with pytest.raises(AgentError, match='exhausted'):
        review(request | {'id': 'next'}, os.environ, execute=True)
    assert len(agents()) == 1


def test_an_orphan_review_receipt_cannot_open_another_packet(agents):
    request = packet()
    review(request, os.environ, execute=True)
    ledger = log.data_dir(os.environ) / log.LOG_NAME
    finish = log.read_entries(ledger)[-1]
    ledger.write_text(json.dumps(finish)+"\n")
    with pytest.raises(AgentError, match="Unknown reviewer usage"):
        review(request | {"id":"second"}, os.environ, execute=True)
    assert len(agents()) == 1


def test_packet_tool_activity_is_metered_and_rejected(agents, monkeypatch):
    agent = presets.AGENTS['claude-code']
    sample = {'type': 'result', 'usage': {'input_tokens': 30, 'server_tool_use': {'web_fetch_requests': 0}},
              'subagent_stats': {'requested': {'background': 0}}, 'structured_output': {}}
    assert not agent.parse(json.dumps(sample)).tool_activity
    sample['usage']['server_tool_use']['web_fetch_requests'] = 1
    assert agent.parse(json.dumps(sample)).tool_activity
    stream = json.dumps({'type': 'item.completed', 'item': {'type': 'command_execution'}})
    assert presets.AGENTS['codex'].parse(stream).tool_activity
    monkeypatch.setitem(presets.AGENTS, 'claude-code',
                        replace(agent, parse=lambda text: replace(agent.parse(text), tool_activity=True)))
    with pytest.raises(AgentError, match='metered structured assessment'):
        review(packet(), os.environ, execute=True)
    calls = log.workflow_calls(log.read_entries(log.data_dir(os.environ) / log.LOG_NAME))
    assert len(calls) == 1 and calls[0]['tokens'] > 0 and not calls[0]['ok']
    assert len(agents()) == 1
