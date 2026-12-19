"""Enterprise metering contract. Synthetic seats, fake clocks and synthetic stream events only.

Interruption, restart and lost receipts are covered elsewhere: tests/test_paired_cli.py
(resume after losing a start or allowance event, reserve surviving restart, interrupted receipt) and
tests/test_interactive.py (restarted worker attempt). They are not repeated here.
"""
import json
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from briefbench import budget, presets
from briefbench.errors import ConfigError

NOW = int(datetime(2030, 3, 15, 12, tzinfo=timezone.utc).timestamp())
PRIOR_MONTH = int(datetime(2030, 2, 10, 12, tzinfo=timezone.utc).timestamp())
MODEL = presets.AGENTS[presets.ARTICLE_WORKER].default_model
POOLS = ("general/300", "general/10080")


def iso(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat()


class Seat:
    """One synthetic contracted seat. `clock` is when the independent login and payment check runs."""

    def __init__(self, monkeypatch, home):
        self.home, self.clock, self.code = home, [NOW], 0
        monkeypatch.setattr(presets, "time", lambda: self.clock[0])
        self.status = dict(apiProvider="firstParty", subscriptionType="enterprise", loggedIn=True,
                           authMethod="claude.ai", email="fixture-member", orgId="fixture-org")
        monkeypatch.setattr(presets.subprocess, "run", lambda *a, **kw: SimpleNamespace(
            returncode=self.code, stdout=json.dumps(self.status)))
        self.seat = dict(accountUuid="fixture-account", emailAddress="fixture-member", organizationUuid="fixture-org",
                         seatTier="enterprise_tier_1", userRateLimitTier="default_claude_max_5x",
                         billingType="stripe_subscription_contracted")
        self.short = dict(utilization=10, resets_at=iso(NOW + 3 * 3600))
        self.week = dict(utilization=20, resets_at=iso(NOW + 3 * 86400))
        self.extra = dict(is_enabled=False, utilization=None, monthly_limit=None, used_credits=None)
        self.usage = dict(fetchedAtMs=(NOW - 30) * 1000, accountUuid="fixture-account",
                          utilization=dict(five_hour=self.short, seven_day=self.week, seven_day_opus=None,
                                           extra_usage=self.extra))
        self.data = dict(oauthAccount=self.seat, cachedUsageUtilization=self.usage)

    def capped(self):
        """Extra usage switched on but explicitly blocked at the organization cap."""
        self.extra.update(is_enabled=True, utilization=100, monthly_limit=100, used_credits=100)
        self.data["cachedExtraUsageDisabledReason"] = "org_spend_cap_reached"

    def fetched(self, epoch):
        self.usage["fetchedAtMs"] = epoch * 1000

    def read(self):
        """Mirrors scripts/screen.py snapshot(): the allowance plus fixed worker metadata."""
        (self.home / ".claude.json").write_text(json.dumps(self.data))
        current = presets._claude_allowance("fixture", dict(HOME=str(self.home)), MODEL, "medium", "salt")
        return current | dict(host="fixture", model=MODEL, actual_model=MODEL, version="test", effort="medium",
                              speed="standard")


@pytest.fixture
def seat(monkeypatch, tmp_path):
    return Seat(monkeypatch, tmp_path)


def approve(snap, now, rows=(), **kw):
    """The same sequence as the per-role meter: forecast, headroom, guard."""
    kw = dict(safe=True, accepted_first=True) | kw
    budget.guard(snap, budget.forecast(snap, "first"), now=now, **budget.headroom(list(rows), snap), **kw)


# --- allowance readings ---------------------------------------------------------------------------------------

def test_fresh_reading_keeps_sample_epoch_and_separate_check_time(seat):
    snap = seat.read()
    assert snap["at"] == NOW - 30 and snap["checked_at"] == NOW
    plan = budget.forecast(snap, "first")
    assert plan["five_hour"] == "reported" and plan["windows"]["general/300"]["remaining_pp"] == 90
    approve(snap, NOW)


@pytest.mark.parametrize("capped", [False, True], ids=["extra-disabled", "org-cap"])
@pytest.mark.parametrize("age", [121, 250, 3600])
def test_stale_in_cycle_receipt_is_not_rejected_for_age_alone(seat, age, capped):
    if capped:
        seat.capped()
    seat.fetched(NOW - age)
    snap = seat.read()
    assert snap["at"] == NOW - age and snap["checked_at"] == NOW  # actual epoch, never the check time
    plan = budget.forecast(snap, "first")
    assert plan["weekly"] == "unknown" and plan["five_hour"] == "unknown"
    for row in plan["windows"].values():
        assert row["estimated_pp"] is None and row["remaining_pp"] is None and row["resets_at"] is None
    assert all(w is None or w.get("used") != 0 for w in snap["windows"].values())  # no invented zero
    approve(snap, NOW)
    for kw in (dict(safe=False), dict(accepted_first=False), dict(hard=True), dict(cap=5)):
        with pytest.raises(ConfigError):
            approve(snap, NOW, **kw)
    with pytest.raises(ConfigError):
        approve(snap, NOW + 121)  # the login and payment check itself must still be current


def test_stale_reading_ignores_otherwise_comparable_history(seat):
    fresh = seat.read()
    history = [{"key": budget.history_key(fresh, "first"), "complete": True, "failed": 0,
                "change": {pool: {"attributed_pp": [0, 1]} for pool in POOLS}}]
    assert budget.forecast(fresh, "first", history)["weekly"] == "within design target"
    seat.fetched(NOW - 600)
    plan = budget.forecast(seat.read(), "first", history)
    assert plan["weekly"] == "unknown" and plan["basis"] == "no comparable attributable measurement"


MUTATIONS = {
    "future sample": lambda s: s.fetched(NOW + 1),
    "prior billing month": lambda s: s.fetched(PRIOR_MONTH),
    "auth status failed": lambda s: setattr(s, "code", 1),
    "third-party login": lambda s: s.status.update(apiProvider="thirdParty"),
    "no organization": lambda s: s.status.update(orgId=""),
    "other organization": lambda s: s.seat.update(organizationUuid="other-org"),
    "receipt for another account": lambda s: s.usage.update(accountUuid="other-account"),
    "usage-based billing": lambda s: s.seat.update(billingType="usage_based"),
    "other seat tier": lambda s: s.seat.update(seatTier="unknown"),
    "other rate tier": lambda s: s.seat.update(userRateLimitTier="unknown"),
    "extra usage on": lambda s: s.extra.update(is_enabled=True),
    "extra usage unknown": lambda s: s.extra.update(is_enabled=None),
    "below organization cap": lambda s: (s.capped(), s.extra.update(used_credits=99)),
    "cap without reason": lambda s: (s.capped(), s.data.pop("cachedExtraUsageDisabledReason")),
    "limit reached": lambda s: s.short.update(utilization=100),
    "limit locked": lambda s: s.week.update(locked_reason="synthetic"),
}


@pytest.mark.parametrize("age", [30, 600], ids=["fresh", "stale"])
@pytest.mark.parametrize("name", list(MUTATIONS))
def test_invalid_receipts_fail_whether_fresh_or_stale(seat, name, age):
    seat.fetched(NOW - age)
    MUTATIONS[name](seat)
    with pytest.raises(ValueError):
        seat.read()


def test_other_hosts_still_require_a_reading_within_120_seconds():
    manual = dict(host="fixture", version="test", account="local", source="manual", model="m", actual_model="m",
                  speed="standard", effort="medium", plan="plus", at=NOW - 121, checked_at=NOW, paid=False,
                  ordinary=True, windows={"primary/10080": {"used": 30, "reset": NOW + 9999, "precision": 1}})
    with pytest.raises(ConfigError, match="Stale"):
        budget.guard(manual, budget.forecast(manual, "first"), safe=True, accepted_first=True, now=NOW)
    budget.guard(manual | {"at": NOW - 5}, budget.forecast(manual, "first"), safe=True, accepted_first=True, now=NOW)
    supplied = {k: manual[k] for k in ("account", "host", "plan", "model", "actual_model", "version", "speed",
                                       "effort", "at", "windows", "checked_at")}
    assert "checked_at" not in budget.supplied(supplied, None)  # a supplied check time is never trusted


# --- movement across stale and fresh samples ------------------------------------------------------------------

def test_mixed_stale_and_fresh_samples_are_never_attributed(seat):
    seat.fetched(NOW - 600)
    stale = seat.read()
    seat.clock[0], seat.short["utilization"] = NOW + 60, 12
    seat.fetched(NOW + 50)
    fresh = seat.read()
    for row in budget.movement(stale, fresh).values():
        assert row["observed_pp"] is None and row["attributed_pp"] is None
    rows = [{"kind": "workflow-turn-start", "id": "t1", "side": "a", "allowance_before": stale},
            {"kind": "screen-window", "id": "w1", "start": "t1", "side": "a", "after": fresh}]
    with pytest.raises(ConfigError, match="attributable"):
        budget.interval(rows, {"a"})


def test_fresh_stale_stale_fresh_series_is_not_attributed(seat):
    seat.fetched(NOW - 10)
    samples = [seat.read()]
    for tick in (130, 140):
        seat.clock[0] = NOW + tick
        samples.append(seat.read())
    seat.clock[0], seat.short["utilization"] = NOW + 210, 12
    seat.fetched(NOW + 200)
    samples.append(seat.read())
    rows = []
    for n, (before, after) in enumerate(zip(samples[::2], samples[1::2])):
        rows += [{"kind": "workflow-turn-start", "id": f"t{n}", "side": "a", "allowance_before": before},
                 {"kind": "screen-window", "id": f"w{n}", "start": f"t{n}", "side": "a", "after": after}]
    with pytest.raises(ConfigError, match="attributable"):
        budget.interval(rows, {"a"})


# --- synthetic stream events ----------------------------------------------------------------------------------

INIT = {"type": "system", "subtype": "init", "tools": ["Bash", "Read", "Edit", "Write"], "mcp_servers": [],
        "apiKeySource": "none"}
SAID = {"type": "assistant", "parent_tool_use_id": None,
        "message": {"model": MODEL, "content": [{"type": "text", "text": "Done."}]}}
ALLOWED = {"type": "rate_limit_event", "rate_limit_info": {"status": "allowed", "isUsingOverage": False}}
COUNTS = dict(input_tokens=10, cache_creation_input_tokens=0, cache_read_input_tokens=0, output_tokens=5)


def by_model(output=5, model=MODEL):
    return {model: dict(inputTokens=10, cacheCreationInputTokens=0, cacheReadInputTokens=0, outputTokens=output)}


def receipt(**fields):
    return {"type": "result", "subtype": "success", "is_error": False, "result": "Done.",
            "session_id": "synthetic-session", "usage": dict(COUNTS), "modelUsage": by_model(),
            "permission_denials": []} | fields


def run(*events, clock=None):
    session = presets._ClaudeTaskSession(None, dict(panel="reports", role="task-session-worker",
                                                    fixed_schema=False, model=MODEL, instructions="synthetic"))
    session.clock = clock or (lambda: NOW)
    session.message("synthetic task")
    for event in events:
        session.receive(json.dumps(event))
    return session, session.reply()


def test_clean_turn_with_terminal_receipt():
    _, reply = run(INIT, ALLOWED, SAID, receipt())
    assert reply.error is None and reply.tokens == 15


def test_turn_longer_than_120_seconds_continues_without_attribution(seat):
    seat.fetched(NOW - 5)
    before = seat.read()
    approve(before, NOW)
    ticks = [NOW]
    session, reply = run(INIT, ALLOWED, SAID, clock=lambda: ticks[0])
    ticks[0] = NOW + 130
    session.receive(json.dumps(receipt()))
    reply = session.reply()
    assert reply.error is None and reply.tokens == 15
    seat.clock[0] = NOW + 130  # nobody refreshed the cached reading during the turn
    after = seat.read()
    assert after["at"] == NOW - 5 and after["checked_at"] == NOW + 130
    change = budget.movement(before, after)
    assert all(row["observed_pp"] is None for row in change.values())
    rows = [{"id": "t1", "kind": "workflow-turn-start", "allowance_before": before},
            {"id": "f1", "kind": "workflow-turn-finish", "start": "t1", "tokens": reply.tokens,
             "seconds": ticks[0] - session.sent},
            {"id": "w1", "kind": "screen-window", "start": "t1", "after": after, "change": change}]
    approve(after, NOW + 130, rows)  # the next role may start; the weekly figure stays unknown
    assert budget.tally(rows + rows) == {"calls": 1, "unknown": 0, "known_tokens": 15, "seconds": 130}
    with pytest.raises(ConfigError):
        approve(after, NOW + 130, rows, cap=5)


SIGNALS = {
    "warning": {"type": "rate_limit_event", "rate_limit_info": {"status": "allowed_warning"}},
    "rejected": {"type": "rate_limit_event", "rate_limit_info": {"status": "rejected"}},
    "overage": {"type": "rate_limit_event", "rate_limit_info": {"status": "allowed", "isUsingOverage": True}},
    "overage snake case": {"type": "rate_limit_event",
                           "rate_limit_info": {"status": "allowed", "is_using_overage": True}},
    "no status": {"type": "rate_limit_event", "rate_limit_info": {}},
    "text-only limit notice": {"type": "rate_limit_event", "rate_limit_info": "Approaching usage limit."},
    "api key billing": INIT | {"apiKeySource": "ANTHROPIC_API_KEY"},
}


@pytest.mark.parametrize("name", list(SIGNALS))
def test_limit_or_billing_signal_stops_and_keeps_the_token_receipt(name):
    _, reply = run(INIT, SIGNALS[name], SAID, receipt())
    assert reply.error and "overage signal" in reply.error
    assert reply.tokens == 15  # spend stays on the ledger exactly once


NOTES = [
    {"type": "system", "subtype": "notification", "message": {"content": "Usage refreshed."}},
    {"type": "system", "subtype": "status", "message": "Compacting conversation."},
    {"type": "system", "subtype": "hook_response", "output": "Synthetic hook text."},
    {"type": "user", "message": {"role": "user", "content": "Synthetic host note."}},
    {"type": "user", "message": {"role": "user", "content": ["Synthetic host note."]}},
]


@pytest.mark.parametrize("note", NOTES)
def test_text_only_metadata_is_neither_a_tool_event_nor_a_failure(note):
    _, reply = run(INIT, note, ALLOWED, SAID, receipt())
    assert reply.error is None and reply.tokens == 15


def test_permission_denial_with_terminal_receipt_fails_and_keeps_tokens():
    denied = [{"tool_name": "Bash", "tool_use_id": "u1", "tool_input": {}}]
    for events in ((INIT, SAID, receipt(permission_denials=denied)),
                   (INIT, {"type": "system", "subtype": "permission_denied", "tool_name": "Bash"}, SAID, receipt())):
        _, reply = run(*events)
        assert "forbidden tool" in reply.error and reply.tokens == 15


def test_textual_denial_is_recorded_as_a_failed_command():
    call = {"type": "assistant", "parent_tool_use_id": None, "message": {"model": MODEL, "content": [
        {"type": "tool_use", "id": "u1", "name": "Bash", "input": {"command": "python3 -B -m unittest"}}]}}
    text = "Permission to use Bash has been denied."
    result = {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "u1", "is_error": True, "content": text}]}}
    session, reply = run(INIT, call, result, SAID, receipt())
    assert session.actions == [("python3 -B -m unittest", 1, text)] and reply.tokens == 15


def test_terminal_receipt_is_required_and_must_reconcile():
    _, absent = run(INIT, ALLOWED, SAID)
    assert absent.error == "no final chat receipt" and absent.tokens is None
    for bad in (receipt(modelUsage=None), receipt(modelUsage=by_model(output=4)),
                receipt(usage={k: v for k, v in COUNTS.items() if k != "output_tokens"})):
        _, reply = run(INIT, SAID, bad)
        assert reply.error and reply.tokens is None
    _, other = run(INIT, SAID, receipt(modelUsage=by_model(model="other-model")))
    assert other.error  # tokens may be known, but the receipt does not match the reply model


def _edge_payer(seat):
    seat.capped()
    seat.fetched(NOW - 600)
    seat.status["accountUuid"] = seat.seat["accountUuid"]
    meter = seat.usage["utilization"]
    meter["spend"] = {"enabled": True, "percent": 100}
    return meter


def test_edge_payer_valid(seat):
    _edge_payer(seat)
    approve(seat.read(), NOW)


@pytest.mark.parametrize("case", ["account", "disabled", "percent", "reload", "credits"])
def test_edge_payer_invalid(seat, case):
    meter = _edge_payer(seat)
    if case == "account": seat.status["accountUuid"] = "other-account"
    if case == "disabled": meter["spend"]["enabled"] = False
    if case == "percent": meter["spend"]["percent"] = 80
    if case == "reload": meter["spend"]["auto_reload"] = True
    if case == "credits": seat.extra["credits_can_pay"] = "yes"
    with pytest.raises(ValueError):
        seat.read()


@pytest.mark.parametrize("extra", [{"overage_status": "allowed"}, {"unified_windows": {"seven_day": {"status": "allowed_warning"}}}])
def test_edge_stream_not_paid(extra):
    info = {"status": "allowed"} | extra
    _, reply = run(INIT, {"type": "rate_limit_event", "rate_limit_info": info}, SAID, receipt())
    assert reply.error
    assert reply.tokens == 15
