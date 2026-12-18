"""Confined Codex task roles and the ephemeral interview wire protocol, without live CLIs."""
import json
import os
import tomllib
from pathlib import Path

import pytest

from briefbench import cli, presets
from briefbench.log import read_entries

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(os.name == "nt", reason="POSIX executable links")
@pytest.mark.parametrize("target", ["codex", "launcher"])
def test_confined_session_resolves_a_native_link_but_preserves_named_wrappers(tmp_path, monkeypatch, target):
    host = presets.AGENTS["codex"]
    bindir = tmp_path / "bin"
    bindir.mkdir()
    binary = tmp_path / "installed" / target
    binary.parent.mkdir()
    binary.write_text("#!/bin/sh\nexit 1\n")
    binary.chmod(0o700)
    link = bindir / "codex"
    link.symlink_to(Path("..") / "installed" / target)
    monkeypatch.setenv("PATH", str(bindir))
    executable = host.find()
    assert executable == str(binary.resolve() if target == "codex" else link)
    args = host.argv(executable, "task-interviewer", model="test-model", deny="[]")
    assert args[:2] == [executable, "app-server"]
    profile = tomllib.loads(next(s for s in args if s.startswith("permissions.briefbench=")))
    assert profile["permissions"]["briefbench"]["filesystem"][":root"] == "deny"
    assert str(binary.parent) not in profile["permissions"]["briefbench"]["filesystem"]


@pytest.mark.parametrize("agent,init", [
    ("codex", {"id":2,"result":{"private":"startup"}}),
    ("claude-code", {"type":"system","subtype":"init","private":"startup"}),
])
def test_action_scan_keeps_non_events_and_malformed_records(agent,init):
    lines = ['"private"', 'bad output', 'null', '1', '["path"]',
             '{"unknown":"path"}', '{"id":4,"error":"path"}', '{"method":"action"}']
    stream = "\n".join([json.dumps(init),*lines])
    assert presets.AGENTS[agent].actions(stream).splitlines()==lines


def policy(role, **slots):
    args = presets.AGENTS['codex'].argv('codex', role, prompt='task', model='test-model',
                                      deny=json.dumps(['/private/keys']), temp='/private/scratch', **slots)
    config = '\n'.join(args[i + 1] for i, x in enumerate(args[:-1]) if x == '-c')
    return args, tomllib.loads(config)


def test_task_roles_fail_closed_and_do_not_inherit_tools_or_effort():
    for role, mode in [('task-worker', 'write'), ('task-asker', 'read'), ('task-rewriter', 'read'),
                       ('task-interviewer', 'read'), ('answerer', 'read')]:
        args, config = policy(role, schema='/tmp/schema', schema_json='{}')
        fs = config['permissions']['briefbench']['filesystem']
        assert fs[':root'] == fs['/private/keys'] == 'deny'
        assert fs[':minimal'] == 'read' and fs[':workspace_roots']['.'] == mode
        assert fs['/private/scratch'] == 'write' and fs[':workspace_roots']['.git'] == 'read'
        assert config['default_permissions'] == 'briefbench' and '-s' not in args
        assert config['approval_policy'] == 'never' and config['forced_login_method'] == 'chatgpt'
        assert config['model_reasoning_effort'] == 'medium'
        assert not config['permissions']['briefbench']['network']['enabled']
        assert not config['features']['plugins'] and not config['features']['memories']
        assert not config['features']['multi_agent'] and not config['features']['multi_agent_v2']
        if role == 'task-interviewer':
            assert config['features']['code_mode_host']
        if role != 'task-interviewer': assert '--ignore-user-config' in args
        if role == 'answerer': assert not config['features']['shell_tool'] and not config['features']['unified_exec']


def test_session_refuses_unapplied_permissions_and_never_grants_requests(tmp_path):
    wire = presets._CodexSession(tmp_path, {'schema_json': '{}'})
    assert json.loads(wire.message('first')[0])['method'] == 'initialize'
    wire.receive('{"id":1,"result":{}}')
    with pytest.raises(ValueError, match='permission profile'):
        wire.receive('{"id":2,"result":{"thread":{"id":"x"},"approvalPolicy":"never"}}')
    answer = json.loads(wire.receive('{"id":19,"method":"item/commandExecution/requestApproval"}')[0])
    assert 'error' in answer and 'result' not in answer


def test_ignored_user_config_does_not_create_disabled_servers_without_transports(tmp_path, monkeypatch):
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setenv('CODEX_HOME', str(tmp_path / '.codex'))
    folder = tmp_path / '.codex'; folder.mkdir()
    (folder / 'config.toml').write_text('[mcp_servers.example]\ncommand="some-server"\n')
    assert policy('answerer')[1]['mcp_servers'] == {}
    assert policy('task-interviewer')[1]['mcp_servers'] == {'example': {'enabled': False}}


def test_session_usage_uses_one_final_cumulative_snapshot_not_notification_sum():
    events = [
        {'method': 'thread/tokenUsage/updated', 'params': {'tokenUsage': {'total': {
            'inputTokens': n, 'cachedInputTokens': n // 2, 'outputTokens': 5}}}} for n in (20, 40)]
    events += [{'method': 'item/completed', 'params': {'item': {'type': 'agentMessage', 'text': 'answer'}}},
               {'method': 'turn/completed', 'params': {'turn': {'status': 'completed'}}}]
    reply = presets.AGENTS['codex'].parse('\n'.join(json.dumps(e) for e in events))
    assert reply.text == 'answer' and reply.tokens == 45
    assert reply.usage == {'input': 20, 'cache_write': 0, 'cache_read': 20, 'output': 5}
    assert presets.AGENTS['codex'].parse('unmetered output').error


def session_wire(tmp_path):
    wire = presets._CodexSession(tmp_path, {'schema_json': '{}'})
    wire.message('first')
    wire.receive('{"id":1,"result":{}}')
    wire.receive('{"id":2,"result":{"thread":{"id":"own"},"approvalPolicy":"never",'
                 '"activePermissionProfile":{"id":"briefbench"}}}')
    return wire


def usage(wire, turn, inputs, thread='own'):
    wire.receive(json.dumps({'method': 'thread/tokenUsage/updated', 'params': {
        'threadId': thread, 'turnId': turn, 'tokenUsage': {'total': {
            'inputTokens': inputs, 'cachedInputTokens': inputs // 2, 'outputTokens': inputs // 10,
            'totalTokens': inputs + inputs // 10,
        }},
    }}))


def complete(wire, turn, thread='own', status='completed'):
    wire.receive(json.dumps({'method': 'turn/completed', 'params': {
        'threadId': thread, 'turn': {'id': turn, 'status': status},
    }}))


@pytest.mark.parametrize("extra", [
    {}, {"tool":"spawnAgent"}, {"receiverThreadIds":["peer"]}, {"agentsStates":{"peer":"idle"}},
    {"prompt":"help"}, {"status":"failed"}, {"type":"mcpToolCall"}, {"type":"webSearch"}])
def test_idle_wait_requires_a_terminal_receipt_and_does_not_authorize_communication(tmp_path, extra):
    wire = session_wire(tmp_path)
    wire.receive('{"id":3,"result":{"turn":{"id":"first"}}}')
    usage(wire, "first", 100)
    item = dict(type="collabAgentToolCall", tool="wait", status="completed", receiverThreadIds=[],
                agentsStates={}, prompt=None) | extra
    wire.receive(json.dumps({"method":"item/completed","params":{"threadId":"own","turnId":"first","item":item}}))
    if extra:
        assert wire.finished and wire.reply().error and wire.reply().tokens is None
        return
    assert not wire.finished and wire.reply().tokens is None
    usage(wire, "first", 240)
    complete(wire,"first")
    assert wire.finished and wire.reply().tokens==264


@pytest.mark.parametrize("extra", [
    {}, {"server":"third-party"}, {"pluginId":"add-on"}, {"arguments":{"server":"other"}},
    {"result":{"content":[{"type":"text","text":'{"resources":[{"uri":"test"}]}'}]}},
    {"error":"denied"}, {"tool":"read_mcp_resource"}, {"status":"failed"}])
def test_only_the_builtin_unscoped_empty_catalogue_can_finish_normally(tmp_path,extra):
    wire = session_wire(tmp_path)
    wire.receive('{"id":3,"result":{"turn":{"id":"first"}}}')
    usage(wire, "first", 50)
    item = dict(type="mcpToolCall", server="codex", tool="list_mcp_resources", status="completed",
                arguments={}, result={"content":[{"type":"text","text":'{"resources":[]}'}],
                                      "structuredContent":None,"_meta":None}) | extra
    wire.receive(json.dumps({"method":"item/completed","params":{"threadId":"own","turnId":"first","item":item}}))
    if extra:
        assert wire.finished and wire.reply().error and wire.reply().tokens is None
        return
    assert not wire.finished and wire.reply().tokens is None
    usage(wire,"first",100)
    complete(wire,"first")
    assert wire.finished and wire.reply().tokens==110


def test_session_waits_for_its_late_usage_and_ignores_other_receipts(tmp_path):
    wire = session_wire(tmp_path)
    complete(wire, 'first')
    usage(wire, 'first', 900, thread='other')
    assert not wire.finished
    wire.receive('{"id":3,"result":{"turn":{"id":"first"}}}')
    assert not wire.finished
    usage(wire, 'first', 70)
    assert wire.finished and wire.reply().tokens == 77

    wire.message('second')
    wire.receive('{"id":4,"result":{"turn":{"id":"second"}}}')
    usage(wire, 'first', 70)
    complete(wire, 'second', thread='other')
    assert not wire.finished
    complete(wire, 'second')
    assert not wire.finished and wire.reply().tokens is None
    usage(wire, 'second', 100)
    assert wire.finished and wire.reply().tokens == 33


@pytest.mark.parametrize('problem', ['decreases', 'late-correction', 'incomplete-receipt', 'interrupt'])
def test_session_does_not_treat_an_ambiguous_total_as_a_known_cost(tmp_path, problem):
    wire = session_wire(tmp_path)
    wire.receive('{"id":3,"result":{"turn":{"id":"first"}}}')
    usage(wire, 'first', 70)
    complete(wire, 'first')
    assert wire.reply().tokens == 77

    wire.message('second')
    wire.receive('{"id":4,"result":{"turn":{"id":"second"}}}')
    if problem == 'decreases':
        usage(wire, 'second', 60)
        complete(wire, 'second')
    elif problem == 'late-correction':
        usage(wire, 'first', 80)
    elif problem == 'incomplete-receipt':
        wire.receive('{"method":"thread/tokenUsage/updated","params":{"threadId":"own","turnId":"second",'
                     '"tokenUsage":{"total":{"inputTokens":90,"outputTokens":9,"totalTokens":99}}}}')
    else:
        usage(wire, 'second', 90)
        complete(wire, 'second', status='interrupted')
    assert wire.finished
    reply = wire.reply()
    assert reply.error and reply.tokens is None and reply.usage is None


@pytest.mark.parametrize('metered', [True, False])
def test_complete_session_through_fake_codex_keeps_context_and_counts_only_deltas(
        agents, repo, tmp_path, monkeypatch, metered):
    import io
    if not metered:
        monkeypatch.setenv('FAKE_CODEX_USAGE', 'missing')

    def run(args, expected=0):
        error = io.StringIO()
        code = cli.run(args, stdin=io.StringIO(), stderr=error, cwd=repo)
        assert code == expected, error.getvalue()
        return error.getvalue()
    run(['init', 'codex-session', '--a', 'original', '--b', f'skill:{ROOT / "variants/interview"}',
         '--worker', 'codex', '--worker-model', 'test-model', '--rewriter', 'codex', '--rewriter-model', 'test-model',
         '--judge', 'none', '--scoring', 'check', '--rule', 'fixed:10', '--net-min', '0', '--cap', '100',
         '--interview', 'session', '--pin-versions', '-y'])
    task = tmp_path / 'keys/task.json'; task.parent.mkdir()
    task.write_text(json.dumps({'format': 1, 'id': 'one', 'set': 'fake/1', 'stratum': 'gap', 'repo': str(repo),
        'prompt': 'Make result.txt.', 'type': 'code', 'goal': 'The result is brief.',
        'facts': ['The result is for a review.'], 'check': 'grep -q brief result.txt'}))
    error = run(['ab', '--experiment', 'codex-session', '--task', str(task), '--only', 'b'],
                expected=0 if metered else 4)
    [row] = read_entries(Path(os.environ['BRIEFBENCH_HOME']) / 'log.jsonl')
    if not metered:
        assert 'completed without confirmed usage' in error
        [call] = row['task']['headless']
        assert call['tokens'] is None and call['usage'] is None
        assert [c['role'] for c in agents()] == ['asker']
        return
    assert row['arms']['b']['check']['passed'] and not row['arms']['b']['looked_outside']
    questions = [c for c in agents() if c['role'] == 'asker']
    assert len(questions) == 2 and len({c['pid'] for c in questions}) == 1
    assert '<skill>' in questions[0]['prompt'] and '<skill>' not in questions[1]['prompt']
    calls = row['task']['headless']
    assert [c['tokens'] for c in calls if c['step'].startswith('questions')] == [35, 35]
    assert not any(c['step'].startswith('rewrite') for c in calls)
    assert row['arms']['b']['brief']['tokens'] == 70
