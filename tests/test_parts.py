"""Unit tests: agent presets, treatments and the runner's timeout."""
import json
import sys
from pathlib import Path

import pytest

from briefbench import interactive, paired_session, runner, treatments
from briefbench.errors import AgentError, ConfigError, UsageError
from briefbench.presets import AGENTS, agent_env

SKILL = Path(__file__).resolve().parents[1] / "skills" / "brief"


@pytest.mark.parametrize("mode,code", [("finish", 0), ("eof", 1), ("timeout", None)])
def test_conversation_saves_turn_output_and_closes_on_eof_or_timeout(tmp_path, mode, code):
    script = ("import sys,time\nfor line in sys.stdin:\n"
              " print('partial', flush=True)\n"
              + (" print('done', flush=True)\n" if mode == "finish" else
                 " sys.exit(0)\n" if mode == "eof" else " time.sleep(30)\n"))
    process = runner.Conversation([sys.executable, "-c", script], tmp_path, {}, tmp_path / "err",
                                  lambda line: line == "done")
    try:
        result = process.exchange("hello", tmp_path / "out", 1)
        assert result.code == code and (tmp_path / "out").read_text().startswith("partial\n")
        if mode == "finish":
            assert process.exchange("again", tmp_path / "out2", 1).code == 0
            assert (tmp_path / "out2").read_text() == "partial\ndone\n"
    finally:
        process.close()
    assert process.proc.poll() is not None


@pytest.mark.parametrize("reply", ['{}', '{"questions": [], "brief": ""}',
                                   '{"questions": ["Q?"], "brief": "B"}', '{"questions": "Q?", "brief": ""}',
                                   '{"questions":["Who?"],"questions":[],"brief":"B"}',
                                   '{"questions":[],"brief":"","brief":"B"}',
                                   '{"questions":[],"brief":"B","other":"unexpected"}',
                                   "["*2000 + "]"*2000])
def test_session_requires_questions_or_a_finished_brief(tmp_path, reply):
    skill = treatments.parse(f"skill:{SKILL}", {}, tmp_path)
    with pytest.raises(AgentError, match="either questions or a finished brief"):
        treatments.interview(skill, "P", [], lambda request: reply)


@pytest.mark.parametrize("reply", [
    '{"answers":[{"facts":[2],"facts":[1]}]}',
    '{"answers":[],"answers":[{"facts":[1]}]}',
    '{"answers":[{"facts":[1],"text":"extra"}]}',
    '{"answers":[{"facts":"1"}]}',
    '{"answers":[{"facts":{}}]}',
    '{"answers": []}', '{"answers": null}', '[]',
])
def test_ambiguous_fact_receipts_do_not_resolve_questions(reply):
    with pytest.raises(AgentError,match="stand-in requester"):
        treatments.stand_in_answers(reply, ["Which?"], ["first","second"])


def test_shared_decoders_preserve_unambiguous_content_and_reject_duplicate_decisions():
    action = dict(action="done",questions=[],trigger="none",message="done",activated=False)
    text = json.dumps(action)
    assert interactive.action(text) == action
    with pytest.raises(AgentError, match="Invalid interactive"):
        interactive.action('{"action":"ask",'+text[1:])
    with pytest.raises(AgentError, match="invalid questions"):
        paired_session.response('{"questions":["Q?"],"questions":[]}', "questions")
    assert treatments.stand_in_answers('{"answers":[{"facts":[2,2,0,true,1]}]}',["Which?"],["one","two"]) == [("one two",[1,2])]


def test_optional_arguments_need_their_slots():
    claude = AGENTS["claude-code"]
    argv = claude.argv("claude", "worker", prompt="P", model="", check="")
    assert not any(a.startswith(("--model", "--allowedTools")) for a in argv) and argv[-2:] == ["--", "P"]
    argv = claude.argv("claude", "worker", prompt="-P", model="m", check="uv run pytest")
    assert "--model=m" in argv and "--allowedTools=Bash(uv run pytest:*)" in argv and argv[-2:] == ["--", "-P"]
    judge = claude.argv("claude", "judge", prompt="P", schema_json='{"type":"object"}')
    assert judge[judge.index("--tools") + 1] == "" and '{"type":"object"}' in judge


def test_agent_env_drops_api_keys_and_rerouting():
    env = {"PATH": "/bin", "ANTHROPIC_API_KEY": "k", "OPENAI_API_KEY": "k", "ANTHROPIC_BASE_URL": "u",
           "CLAUDECODE": "1", "CLAUDE_CODE_ENTRYPOINT": "x", "CLAUDE_CODE_OAUTH_TOKEN": "t", "CODEX_HOME": "/c"}
    assert agent_env(env) == {"PATH": "/bin", "CLAUDE_CODE_OAUTH_TOKEN": "t", "CODEX_HOME": "/c"}


def test_replies_are_parsed_from_each_cli():
    claude = AGENTS["claude-code"].parse(
        '{"type":"result","is_error":false,"result":"hi","usage":{"input_tokens":3,"cache_read_input_tokens":4,'
        '"output_tokens":5},"modelUsage":{"m-small":{"outputTokens":1},"m-big":{"outputTokens":9}}}\n')
    assert (claude.text, claude.tokens, claude.model, claude.error) == ("hi", 12, "m-big", None)
    structured = AGENTS["claude-code"].parse('{"result":"","structured_output":{"verdict":"[[A=B]]"}}')
    assert structured.text == '{"verdict": "[[A=B]]"}'
    assert AGENTS["claude-code"].parse('{"is_error":true,"subtype":"error_max_turns"}').error == "error_max_turns"
    # A usage limit, as Claude Code 2.1.321 ended a run in round 1: subtype success, the message in result
    limit = '{"type":"result","subtype":"success","is_error":true,"api_error_status":429,"result":"You\'ve hit it"}'
    assert AGENTS["claude-code"].parse(limit).error == "HTTP 429: You've hit it"
    errors = '{"type":"result","subtype":"error_during_execution","is_error":true,"errors":["no sandbox"," "]}'
    assert AGENTS["claude-code"].parse(errors).error == "error_during_execution: no sandbox"
    assert AGENTS["claude-code"].parse('{"type":"result","subtype":"success","is_error":true}').error == "error"
    assert AGENTS["claude-code"].parse("not json").error
    cut = '{"type":"system","subtype":"init"}\n{"type":"assistant","message":{"content":[]}}\n'    # no result line
    assert AGENTS["claude-code"].parse(cut).error == "no JSON result on stdout"
    streamed = AGENTS["claude-code"].parse('{"type":"system","subtype":"init"}\n{"type":"result","is_error":false,'
                                           '"result":"done","usage":{"output_tokens":2}}\n')
    assert (streamed.text, streamed.tokens, streamed.error) == ("done", 2, None)
    codex = AGENTS["codex"].parse(
        '{"type":"item.completed","item":{"type":"agent_message","text":"one"}}\nnoise\n'
        '{"type":"item.completed","item":{"type":"agent_message","text":"two"}}\n'
        '{"type":"turn.completed","usage":{"input_tokens":10,"cached_input_tokens":8,"output_tokens":2}}\n')
    assert (codex.text, codex.tokens, codex.model, codex.error) == ("two", 12, None, None)
    assert codex.usage == {"input": 2, "cache_read": 8, "cache_write": 0, "output": 2}
    assert claude.usage == {"input": 3, "cache_read": 4, "cache_write": 0, "output": 5}
    assert AGENTS["codex"].parse('{"type":"turn.failed","error":{"message":"usage limit"}}').error == "usage limit"


@pytest.mark.parametrize("host,kind", [("codex","turn.completed"),("claude-code","result")])
@pytest.mark.parametrize("bad", ["true", "-1", "null", "1.25", '"3"', '2,"input_tokens":1'])
def test_partial_or_ambiguous_metering_never_becomes_a_small_positive_total(host,kind,bad):
    result = '{"type":"'+kind+'","usage":{"input_tokens":'+bad+',"output_tokens":5}}'
    parsed = AGENTS[host].parse(result)
    assert parsed.tokens is parsed.usage is None


def test_process_receipts_require_coherent_cache_and_cumulative_totals():
    parse = AGENTS["codex"].parse
    valid = '{"type":"turn.completed","usage":{"input_tokens":30,"cached_input_tokens":13,"output_tokens":3}}'
    assert parse(valid+"\n"+valid).tokens == 66
    for malformed in ('{"type":"turn.completed"}', valid.replace(":13",":31"), valid.replace(":13",":true")):
        for rows in ((valid,malformed),(malformed,valid)):
            reply = parse("\n".join(rows))
            assert reply.usage is reply.tokens is None
    total = dict(inputTokens=30,outputTokens=3,cachedInputTokens=13,totalTokens=33)
    for bad in (dict(totalTokens=32),dict(cacheWriteInputTokens=19),dict(outputTokens=True),dict(inputTokens=-1)):
        usage = dict(method="thread/tokenUsage/updated",params=dict(tokenUsage=dict(total=total | bad)))
        end = dict(method="turn/completed",params=dict(turn=dict(status="completed")))
        reply = parse("\n".join(map(json.dumps,[usage,end])))
        assert reply.usage is reply.tokens is None


def test_nested_duplicate_fields_cannot_clear_a_login_or_result_warning():
    agent = AGENTS["claude-code"]
    assert not agent.on_plan('{"authMethod":"claude.ai","loggedIn":true,"apiKeySource":"other","apiKeySource":null}')
    out = '{"type":"result","usage":{"output_tokens":12},"structured_output":{"ok":false,"ok":true}}'
    assert agent.parse(out).error
    for price in ("-1", "NaN", "Infinity"):
        assert agent.parse('{"result":"done","total_cost_usd":'+price+'}').cost_usd is None


def test_one_shot_metering_keeps_unicode_line_breaks_and_needs_one_result():
    text = "First\u2028Second\u2029Third"
    parse = AGENTS["claude-code"].parse
    receipt = json.dumps(dict(type="result",usage=dict(input_tokens=4,output_tokens=6),result=text),ensure_ascii=False)
    reply = parse(receipt+"\r\n")
    assert reply.text == text and reply.tokens == 10
    for second in (receipt, '{"result":"other","usage":{"output_tokens":1}}'):
        ambiguous = parse(receipt+"\n"+second)
        assert ambiguous.error and ambiguous.tokens is ambiguous.usage is None
    message = json.dumps(dict(type="item.completed",item=dict(type="agent_message",text=text)),ensure_ascii=False)
    final = '{"type":"turn.completed","usage":{"input_tokens":5,"output_tokens":8}}'
    reply = AGENTS["codex"].parse(message+"\r\n"+final)
    assert reply.text == text and reply.tokens == 13


def test_the_scan_skips_the_path_in_claude_codes_notice_of_a_saved_output_but_not_a_use_of_it():
    """Claude Code saves a tool's large output in the session's own folder under ~/.claude/projects and names that file
    in the tool's result. Only that path leaves what the scan reads: the preview stays, and so does any other mention,
    such as the agent opening the file."""
    saved, actions = "/home/u/.claude/projects/-w/s-1/tool-results/toolu_1.txt", AGENTS["claude-code"].actions
    notice = (f"<persisted-output>\nOutput too large (47.3KB). Full output saved to: {saved}\n\nPreview (first 2KB):"
              "\n2:see /home/u/.briefbench/keys\n</persisted-output>")

    def result(text, call="toolu_1", session="s-1", parts=False):
        return json.dumps({"type": "user", "session_id": session, "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": call,
             "content": [{"type": "text", "text": text}] if parts else text}]}})
    for line in (result(notice), result(notice, parts=True), result(notice, session="s-parent")):
        seen = actions(line)
        assert ".claude/projects" not in seen and "saved to: [the CLI's own file]" in seen
        assert "/home/u/.briefbench/keys" in seen               # what the tool returned is still scanned
    # Another call's file, a notice that isn't the whole result, and one that isn't a result stay visible.
    assistant = {"type": "assistant", "session_id": "s-1", "message": {"role": "assistant", "content": [
        {"type": "text", "text": notice}]}}
    for line in (result(notice, call="toolu_9"), result("Found:\n" + notice),
                 json.dumps(assistant)):
        assert saved in actions(line)
    assistant["message"]["content"] = [{"type": "tool_use", "id": "toolu_2", "name": "Read",
                                         "input": {"file_path": saved}}]
    assert saved in actions(result(notice) + "\n" + json.dumps(assistant))      # opened afterwards: still a look


def test_login_reports():
    assert AGENTS["claude-code"].on_plan('{"loggedIn": true, "authMethod": "claude.ai"}')
    assert not AGENTS["claude-code"].on_plan('{"loggedIn": true, "authMethod": "apiKey"}')
    assert not AGENTS["claude-code"].on_plan('{"loggedIn": false, "authMethod": "none"}')
    assert AGENTS["codex"].on_plan("Logged in using ChatGPT\n")
    assert not AGENTS["codex"].on_plan("Logged in using an API key\n")


@pytest.mark.parametrize("reply,brief", [
    ("Here:\n```text\nDo X.\n```\nRun it?", "Do X.\n"),
    ("````text\nDo X:\n```sh\nmake\n```\n````", "Do X:\n```sh\nmake\n```\n"),      # a longer outer fence
    ("~~~\nDo Y.\n~~~", "Do Y.\n"),
])
def test_the_brief_is_the_first_fenced_block(reply, brief, tmp_path):
    skill = treatments.parse(f"skill:{SKILL}", {}, tmp_path)
    assert treatments.render(skill, "p", [], lambda request: reply) == brief


def test_skill_request_carries_the_skill_prompt_and_answers(tmp_path):
    seen = []
    skill = treatments.parse(f"skill:{SKILL}", {}, tmp_path)
    treatments.render(skill, "Fix it", [{"q": "What is it for?", "a": "CI is red"}, {"q": "Which tests?", "a": ""}],
                      lambda request: seen.append(request) or "```\nok\n```")
    assert "name: brief" in seen[0] and "<prompt>\nFix it\n</prompt>" in seen[0]
    assert "- What is it for?\n  Answer: CI is red" in seen[0] and "- Which tests?\n  Answer: (skipped)" in seen[0]
    treatments.render(skill, "Fix it", [], lambda request: seen.append(request) or "```\nok\n```")
    assert "<answers>\nThe skill asked no questions.\n</answers>" in seen[1]
    with pytest.raises(AgentError):
        treatments.render(skill, "Fix it", [], lambda request: "no fence")


@pytest.mark.parametrize("reply,expected", [
    ('{"questions": ["Why?", "  ", "Who reads it?"]}', ["Why?", "Who reads it?"]),
    ('{"questions": []}', []),
    ('{"questions": ["1?", "2?", "3?", "4?"]}', ["1?", "2?", "3?", "4?"]),        # no limit on questions
])
def test_the_skills_questions_are_read_from_json(reply, expected, tmp_path):
    seen = []
    skill = treatments.parse(f"skill:{SKILL}", {}, tmp_path)
    assert treatments.questions(skill, "Fix it", lambda request: seen.append(request) or reply) == expected
    assert "name: brief" in seen[0] and "<prompt>\nFix it\n</prompt>" in seen[0] and '{"questions": []}' in seen[0]
    assert f"<answers>\n{treatments.NOTHING_ASKED}\n</answers>" in seen[0]


def test_a_later_turn_sees_the_questions_asked_before_and_their_answers(tmp_path):
    seen = []
    skill = treatments.parse(f"skill:{SKILL}", {}, tmp_path)
    before = [{"q": "Why?", "a": "For the board", "turn": 1}, {"q": "When?", "a": "", "turn": 1}]
    assert treatments.questions(skill, "Fix it", lambda request: seen.append(request) or '{"questions": []}',
                                before) == []
    assert "- Why?\n  Answer: For the board\n- When?\n  Answer: (skipped)" in seen[0]
    assert treatments.NOTHING_ASKED not in seen[0]


@pytest.mark.parametrize("reply", ["Why do you want it?", '{"questions": "Why?"}', '{"asks": []}', "[]",
                                   '{"questions": [1, 2]}','{"questions":[],"other":"text"}','{"questions":[1],"questions":[]}'])
def test_a_reply_that_isnt_the_questions_json_fails(reply, tmp_path):
    skill = treatments.parse(f"skill:{SKILL}", {}, tmp_path)
    with pytest.raises(AgentError):
        treatments.questions(skill, "Fix it", lambda request: reply)


def test_clarified_appends_the_questions_and_answers_word_for_word(tmp_path):
    """A skipped question is listed as not answered: the brief's rewriter sees it too, so both arms get the same."""
    clarified = treatments.parse("clarified", {}, tmp_path)
    qa = [{"q": "What is it for?", "a": "CI is red"}, {"q": "Which tests?", "a": " "}]
    assert treatments.render(clarified, "Fix it", qa, None) == (
        "Fix it\n\nClarifying questions about this request, with my answers:\nQ: What is it for?\nA: CI is red\n"
        "Q: Which tests?\nA: (not answered)\n")
    assert treatments.render(clarified, "Fix it", [], None) == "Fix it"     # the skill asked nothing
    treatments.check_unchanged(clarified)                         # nothing on disk to change
    with pytest.raises(UsageError):
        treatments.check_pair(clarified, treatments.parse("original", {}, tmp_path))
    treatments.check_pair(clarified, treatments.parse(f"skill:{SKILL}", {}, tmp_path))


def test_the_template_hash_covers_everything_that_shapes_an_arms_prompt(monkeypatch):
    before = treatments.templates_sha256()
    for name, value in (("MAX_TURNS", 2), ("NOT_ANSWERED", "(left open)"), ("NOTHING_ASKED", "Nothing yet."),
                        ("QUESTIONS_SCHEMA", {"type": "object", "properties": {}})):
        original = getattr(treatments, name)
        monkeypatch.setattr(treatments, name, value)
        assert treatments.templates_sha256() != before, name
        monkeypatch.setattr(treatments, name, original)
    assert treatments.templates_sha256() == before


def test_the_asker_reads_only_and_holds_its_reply_to_a_schema():
    claude = AGENTS["claude-code"].argv("claude", "asker", prompt="P", model="", schema_json="{}")
    assert claude[claude.index("--tools") + 1] == "Read,Grep,Glob" and "--json-schema" in claude
    codex = AGENTS["codex"].argv("codex", "asker", prompt="P", model="", schema="/s.json")
    assert codex[codex.index("-s") + 1] == "read-only" and codex[codex.index("--output-schema") + 1] == "/s.json"


def test_a_skill_hashes_the_same_wherever_its_folder_is(tmp_path):
    """Skipped names count only inside the folder: a skill kept under a folder called __pycache__ or .git still
    hashes by its own files. The hash of the released skill is the one the bench recorded on 2026-11-05."""
    import shutil
    for parent in ("plain", "__pycache__", ".git/inside"):
        copy = tmp_path / parent / "brief"
        shutil.copytree(SKILL, copy)
        (copy / "__pycache__").mkdir()
        (copy / "__pycache__" / "x.pyc").write_bytes(b"cache")            # skipped inside the folder
        assert treatments.folder_sha256(copy) == treatments.folder_sha256(SKILL)
    nested = tmp_path / "n"
    (nested / "a").mkdir(parents=True)
    (nested / "a" / "b").write_text("1")
    (nested / "a-c").write_text("2")
    assert treatments.folder_sha256(nested) == treatments.hashlib.sha256(b"a/b\x001\x00a-c\x002\x00").hexdigest()


def test_treatments_are_frozen_by_content(tmp_path):
    (tmp_path / "s").mkdir()
    (tmp_path / "s" / "SKILL.md").write_text("---\nname: s\nmetadata:\n  author: me\n  version: '2.1'\n---\nBody\n")
    t = treatments.parse("skill:s", {}, tmp_path)
    assert t["version"] == "2.1" and t["path"] == str((tmp_path / "s").resolve())
    (tmp_path / "s" / "__pycache__").mkdir()
    (tmp_path / "s" / "__pycache__" / "x.pyc").write_bytes(b"cache")
    treatments.check_unchanged(t)                                  # caches don't count
    (tmp_path / "s" / "notes.md").write_text("new file\n")
    with pytest.raises(ConfigError):
        treatments.check_unchanged(t)
    (tmp_path / "trick.md").write_text("Think step by step.\n")
    snippet = treatments.parse("snippet:trick.md", {}, tmp_path)
    assert treatments.render(snippet, "Do X", {}, None) == "Do X\n\nThink step by step.\n"


def test_brief_uses_the_trusted_checkout_only_without_an_installation(tmp_path, monkeypatch):
    assert treatments.parse("brief", {"HOME": str(tmp_path)}, tmp_path)["path"] == str(SKILL.resolve())
    monkeypatch.setattr(treatments, "ROOT", tmp_path)
    with pytest.raises(ConfigError, match="supported manual package"):
        treatments.parse("brief", {"HOME": str(tmp_path)}, tmp_path)
    installed = tmp_path / ".agents" / "skills" / "brief"
    installed.mkdir(parents=True)
    (installed / "SKILL.md").write_text("---\nname: brief\ndisable-model-invocation: true\n---\n")
    assert treatments.parse("brief", {"HOME": str(tmp_path)}, tmp_path)["path"] == str(installed.resolve())


def test_wait_stops_what_runs_past_the_timeout(tmp_path):
    fast = runner.start([sys.executable, "-c", "print('done')"], tmp_path, None, tmp_path / "fast.log")
    slow = runner.start([sys.executable, "-c", "import time; time.sleep(60)"], tmp_path, None, tmp_path / "slow.log")
    done = runner.wait([fast, slow], timeout=1.0)
    assert done[0].code == 0 and done[1].code is None and done[1].seconds < 10
