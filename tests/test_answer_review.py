"""Offline checks for paired answer review: finding(), review_pairs() and the native blind turn."""
import io
import json
import os
import runpy
from pathlib import Path
from types import SimpleNamespace

import pytest

from briefbench import cli, presets, runner
from briefbench.errors import AgentError, ConfigError, UsageError

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = str(ROOT / "scripts/packet_reviewer.py")
RUBRIC = json.loads((ROOT / "src/briefbench/bench_text.json").read_bytes())["answer_review"]
FIND = runpy.run_path(SCRIPT)["finding"]
MODEL = "gpt-6.3-astra"
USAGE = {"input": 100, "output": 20, "cache_read": 20, "cache_write": 0}
ONE, TWO = "Revenue grew 12.0% [r1].", "Revenue grew 12% overall."
PAIR = dict(goal="Report revenue growth.", answers=[ONE, TWO],
            sources={"r1": "Revenue grew 12% in 2025."}, values=["12%"])


def side(**kw):
    return dict(accuracy="met", fulfillment="met", support="met", answer_quote="Revenue grew 12",
                source="r1", source_quote="grew 12%", reason="Matches r1.") | kw


def receipt(verdict, a=None, b=None):
    return {"response": dict(A=side(**a or {}), B=side(**b or {}), verdict=verdict, comparison="Same facts.")}


@pytest.mark.parametrize("first,second,status,flags", [
    ("[[A>B]]", "[[B>>A]]", "1", []),
    ("[[B>A]]", "[[A>B]]", "2", []),
    ("[[A=B]]", "[[A=B]]", "tie", []),
    ("[[A>B]]", "[[A>B]]", "review", ["order disagreement"]),  # position bias, not a tie
])
def test_both_orders_resolve_to_answer_identity(first, second, status, flags):
    out = FIND(PAIR, [receipt(first), receipt(second)])
    assert (out["status"], out["flags"]) == (status, flags)


@pytest.mark.parametrize("bad", [dict(source="r9"), dict(answer_quote="Revenue fell"),
                                 dict(source_quote="grew 12% ..."), dict(reason=" ")])
def test_missing_or_unverified_citation_needs_review(bad):
    out = FIND(PAIR, [receipt("[[A=B]]", a=bad), receipt("[[A=B]]")])
    assert out["status"] == "review" and "unverified evidence" in out["flags"]


def test_unclear_grade_is_uncertain_and_missing_receipt_is_pending():
    out = FIND(PAIR, [receipt("[[A=B]]", b=dict(support="unclear")), receipt("[[A=B]]")])
    assert out["status"] == "review"
    assert {"insufficient evidence", "criteria disagreement"} <= set(out["flags"])
    assert FIND(PAIR, [receipt("[[A=B]]"), None])["status"] == "pending"


@pytest.mark.parametrize("answer,missing", [("Up 12.0%.", []), ("Up 12.00% (-3%).", []),
                                            ("Up 12 percent.", []), ("Up 112%.", ["12%"])])
def test_percentage_values_match_equivalent_numeric_forms(answer, missing):
    assert FIND(PAIR | {"answers": [answer, TWO]}, [None, None])["missing"] == [missing, []]


def test_blind_turn_sends_whole_prompt_natively_without_role_instructions(monkeypatch, tmp_path):
    seen, proto = {}, SimpleNamespace(reply=lambda: "reply")
    agent = SimpleNamespace(session=lambda cwd, slots: seen.update(slots=slots) or proto,
                            argv=lambda exe, role, **kw: seen.update(argv=kw) or ["reviewer"])

    class Conversation:
        def __init__(self, cmd, cwd, env, err, _, protocol):
            assert protocol is proto
        def exchange(self, prompt, out, timeout):
            seen.setdefault("prompts", []).append(prompt)
            return "done"
        def close(self):
            seen["closed"] = True

    monkeypatch.setattr(runner, "Conversation", Conversation)
    monkeypatch.setattr(presets, "grader_env", lambda env: {})
    turn = runpy.run_path(SCRIPT)["blind_turn"]
    assert turn(agent, "exe", {}, tmp_path, tmp_path, dict(model=MODEL, schema={"type": "object"}), "P") == ("done", "reply")
    assert seen["prompts"] == ["P"] and seen["closed"] and seen["slots"]["blind"] and seen["slots"]["fixed_schema"]
    assert "P" not in json.dumps(seen["slots"]) + json.dumps(seen["argv"])


@pytest.fixture
def rev(hermetic, monkeypatch):
    g = runpy.run_path(SCRIPT)["review_pairs"].__globals__
    calls = []

    def turn(agent, exe, env, cwd, folder, request, prompt):
        calls.append(prompt)
        packet = json.loads(prompt.rsplit("\n\n", 1)[1])
        text = json.dumps(receipt("[[A>B]]" if packet["A"] == ONE else "[[B>A]]")["response"])
        return runner.Done(0, 1.2), presets.Reply(text=text, tokens=sum(USAGE.values()), model=MODEL,
                                                   error=None, usage=dict(USAGE))

    monkeypatch.setattr(cli, "_ready", lambda name, env: (presets.AGENTS["codex"], "fake"))
    monkeypatch.setattr(cli, "_version", lambda exe, env: "fake-cli")
    monkeypatch.setitem(g, "review_account", lambda *a, **k: dict(
        account="acct", plan="pro", reset="r1", limit=1000, used=0, paid=True))
    monkeypatch.setitem(g, "blind_turn", turn)

    def run(**kw):
        req = dict(format="answer-pairs/1", study="pair-study", workers=["claude-code"], reviewer="codex",
                   model=MODEL, budget=100_000, version="fake-cli", credits=60, pairs={"case-zeta": PAIR}) | kw
        args = SimpleNamespace(plan=None, report=None, yes=False, account=None, approve=None,
                               subscription_only=False, first_measurement=False, existing_credits=None)
        run.request = req
        before = len(calls)
        preview = g["review_pairs"](req, os.environ, args, RUBRIC)
        assert preview["model_calls"] == 0 and len(calls) == before
        vars(args).update(yes=True, approve=preview["approval"], existing_credits=req["credits"])
        return g["review_pairs"](req, os.environ, args, RUBRIC)

    return SimpleNamespace(g=g, calls=calls, run=run)


def test_history_reads_original_ledger_without_revealing_pairs_or_rerunning(rev, tmp_path, monkeypatch):
    result = rev.run()
    path = tmp_path / "pairs.json"
    path.write_text(json.dumps(rev.run.request))
    link = dict(file=str(path), home=os.environ["BRIEFBENCH_HOME"], approval=result["approval"])
    home = tmp_path / "history"
    home.mkdir()
    monkeypatch.setenv("BRIEFBENCH_HOME", str(home))
    (home / "history-index.json").write_text(json.dumps({"Q10": dict(notes={}, review=link)}))

    def lookup():
        out = io.StringIO()
        assert cli.run(["test", "Q10", "--json"], stdout=out) == 0
        assert ONE not in out.getvalue() and str(path) not in out.getvalue()
        return dict(json.loads(out.getvalue())["lines"])

    saved = lookup()
    assert saved["Review fingerprint"] == result["approval"] and "original 1" in saved["Blind review"]
    path.write_text(json.dumps(rev.run.request | {"budget": 99999}))
    changed = lookup()
    assert "changed" in changed["Blind review"] and "Review fingerprint" not in changed
    assert len(rev.calls) == 2


def test_pair_reviewed_both_ways_with_blind_payload(rev):
    out = rev.run()
    assert out["results"]["case-zeta"]["status"] == "1" and out["model_calls"] == out["max_calls"] == 2
    assert out["counts"] == {"1":1, "2":0, "tie":0, "review":0, "pending":0}
    packets = [json.loads(p.rsplit("\n\n", 1)[1]) for p in rev.calls]
    assert {(p["A"], p["B"]) for p in packets} == {(ONE, TWO), (TWO, ONE)}
    for prompt, packet in zip(rev.calls, packets):
        assert prompt.startswith(rev.g["INSTRUCTION"] + RUBRIC["instructions"])
        assert set(packet) == {"goal", "sources", "A", "B"}
        assert not any(s in prompt for s in ("claude-code", "case-zeta", "budget", "workers", "credits"))


def test_replay_uses_immutable_receipts_with_zero_calls(rev):
    rev.run()
    again = rev.run()
    assert (again["model_calls"], again["cached"], len(rev.calls)) == (0, 2, 2)
    assert again["results"]["case-zeta"]["status"] == "1"
    path = next(p for k in ("BRIEFBENCH_HOME", "HOME") for p in Path(os.environ[k]).rglob("receipt.json"))
    data = json.loads(path.read_bytes())
    data["response"]["comparison"] = "edited"
    path.chmod(0o600)
    path.write_text(json.dumps(data))
    with pytest.raises(ConfigError, match="changed"):
        rev.run()
    assert len(rev.calls) == 2


@pytest.mark.parametrize("outcome", ["failed", "unknown"])
def test_failed_or_unknown_attempt_locks_study(rev, monkeypatch, outcome):
    def turn(*a):
        rev.calls.append(a[-1])
        if outcome == "unknown":
            raise RuntimeError("stream lost")
        return runner.Done(1, 1.2), presets.Reply(text="{}", tokens=140, model=MODEL, error="boom", usage=dict(USAGE))

    monkeypatch.setitem(rev.g, "blind_turn", turn)
    with pytest.raises((AgentError, RuntimeError)):
        rev.run()
    with pytest.raises(AgentError):
        rev.run()
    assert len(rev.calls) == 1


def test_budget_cap_stops_before_second_call(rev):
    with pytest.raises(AgentError, match="exhausted"):
        rev.run(budget=100)
    assert len(rev.calls) == 1


def test_same_vendor_reviewer_refused_before_any_call(rev):
    with pytest.raises(ConfigError, match="independent"):
        rev.run(workers=["codex"])
    assert rev.calls == []

def test_one_second_change_in_reported_reset_keeps_the_verified_billing_period(rev, monkeypatch):
    original = rev.g["review_account"]
    offsets = iter([0, 1, 1, 0])
    def read(*args, **kw):
        sample = original(*args, **kw)
        return sample | dict(period_end=86400, reset=86400+next(offsets))
    monkeypatch.setitem(rev.g, "review_account", read)
    assert rev.run()["model_calls"] == 2


@pytest.mark.parametrize("changed", [dict(period_end=172800), dict(account="second"), dict(limit=200)])
def test_changed_credit_period_account_or_limit_keeps_the_existing_stop(rev, monkeypatch, changed):
    original = rev.g["review_account"]
    def read(*args, **kw):
        sample = original(*args, **kw) | dict(period_end=86400)
        return sample | changed if rev.calls else sample
    monkeypatch.setitem(rev.g, "review_account", read)
    with pytest.raises(AgentError):
        rev.run()
    assert len(rev.calls) == 1


def test_credit_cap_prevents_an_additional_call(rev, monkeypatch):
    monkeypatch.setitem(USAGE, "output", 1000)
    with pytest.raises(AgentError, match="credit"):
        rev.run(credits=1)
    assert len(rev.calls)==1


def test_blind_session_blocks_user_instruction_conflicts_and_tools(tmp_path):
    agent = presets.AGENTS["codex"]
    slots = dict(model=MODEL,effort="medium",blind=True,schema_json="{}",fixed_schema=True)
    proto = agent.session(tmp_path,slots)
    proto.message("do not disclose this")
    proto.receive('{"id":1,"result":{}}')
    with pytest.raises(ValueError,match="context"):
        proto.receive(json.dumps({"id":2,"result":dict(model=MODEL,approvalPolicy="never",modelProvider="openai",
            reasoningEffort="medium",activePermissionProfile={"id":"briefbench"},instructionSources=["foreign"])}))
    for action in ["commandExecution","mcpToolCall","collabAgentToolCall","webSearch","unknown"]:
        session = agent.session(tmp_path,slots)
        session.receive(json.dumps({"method":"item/started","params":{"item":{"type":action}}}))
        assert session.error


def test_material_grade_order_conflict_and_semantic_disagreement():
    bad = dict(accuracy="material issue")
    one,two = receipt("[[A>B]]",a=bad),receipt("[[B>A]]",b=bad)
    assert "preference conflicts with criteria" in FIND(PAIR,[one,two])["flags"]
    assert FIND(PAIR,[one,receipt("[[B>A]]")])["status"]=="review"


SHA = "a" * 64
CASE = dict(id="case-zeta", prompt="RAW PROMPT", grading="GRADER EVIDENCE", files={"r1": "Revenue grew 12% in 2025."})
NOISE = dict(id="case-other", files={}, prompt="RAW PROMPT", grading="GRADER EVIDENCE")
GOAL = dict(goal=PAIR["goal"], values=["12%"])


@pytest.fixture
def saved(hermetic, monkeypatch):
    fn = runpy.run_path(str(ROOT / "scripts/screen.py"))["saved_answers"]
    fake = SimpleNamespace(actual=SHA, seen=[], run=dict(
        sha256=SHA, study="article", simulated=False, state="complete",
        run=dict(article=dict(candidate="cand"), worker=dict(agent="claude-code"))),
        rows=[(NOISE, "A1", "noise"), (CASE, "advice", TWO), (CASE, "A1", ONE)])  # reverse slot order
    inbox = SimpleNamespace(base={"name": "study"}, receive=lambda *a: {"runs": [fake.run]})

    def checked(root, home, article, notes):
        for row in fake.rows:
            fake.seen.append(row[0]["id"])
            notes(*row)
        return None, None, fake.actual, None

    monkeypatch.setitem(fn.__globals__, "exchange", lambda root: inbox)
    monkeypatch.setitem(fn.__globals__, "checked_article", checked)
    fake.call = lambda **kw: fn(ROOT, dict(receipt=SHA, workers=["claude-code"], pairs={"case-zeta": GOAL}) | kw)
    return fake


def test_saved_answers_fill_slots_from_matching_receipt(saved):
    out = saved.call()
    assert "receipt" not in out and out["workers"] == ["claude-code"]
    assert out["pairs"] == {"case-zeta": GOAL | dict(sources=CASE["files"], answers=[ONE, TWO])}
    assert (len(out["pairs"]), saved.seen.count("case-zeta"), len(saved.seen)) == (1, 2, 3)
    assert not any(s in json.dumps(out) for s in ("RAW PROMPT", "GRADER EVIDENCE", "noise"))


@pytest.mark.parametrize("change,kw,match", [
    (None, dict(receipt="b" * 64), "completed article"),                          # missing receipt
    (lambda s: setattr(s, "actual", "c" * 64), {}, "do not match"),               # altered receipt
    (None, dict(pairs={"case-zeta": GOAL | dict(answers=[ONE])}), "completed article"),  # extra fields
    (None, dict(workers=["codex"]), "do not match"),                              # wrong worker
    (None, dict(pairs={"case-zeta": GOAL, "case-nope": GOAL}), "do not match"),   # unknown task
    (lambda s: s.run.update(simulated=True), {}, "completed article"),            # simulated run
    (lambda s: s.rows.append((CASE, "A1", ONE)), {}, "Conflicting"),              # duplicate answer
])
def test_saved_answers_refuse_unverified_evidence(saved, change, kw, match):
    if change:
        change(saved)
    with pytest.raises(UsageError, match=match):
        saved.call(**kw)


@pytest.mark.parametrize("value,text,ok", [
    ("12.0%", "12%", True), ("12%", "12.00 percent", True), ("12", "12%", False),
    ("12", "12,000", False), ("12%", "-12%", False), ("12", "112", False),
])
def test_local_numeric_anchor_is_a_whole_number_with_unit(value, text, ok):
    result = FIND(PAIR | dict(values=[value], answers=[text, text]), [None, None])
    assert (result["missing"] == [[], []]) == ok


def test_changed_receipt_usage_in_journal_is_rejected(rev):
    rev.run()
    path = rev.g["log"].data_dir(os.environ) / rev.g["log"].LOG_NAME
    rows = [json.loads(s) for s in path.read_text().splitlines()]
    rows[1]["tokens"] -= 1
    rows[1]["usage"]["input"] -= 1
    path.write_text("".join(json.dumps(r)+"\n" for r in rows))
    with pytest.raises(ConfigError, match="changed"):
        rev.run()
    assert len(rev.calls) == 2
