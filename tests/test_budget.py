"""Numeric examples are synthetic. Nothing here starts an account service."""
import copy
import json

import pytest

from briefbench import budget, presets
from briefbench.errors import ConfigError


def window(used=30, reset=10000):
    return {"used": used, "reset": reset, "precision": 1}


def sample(**fields):
    return dict(host="fixture", version="test", account="local", source="manual", model="m", actual_model="m",
                speed="standard", effort="medium", plan="plus", at=100, paid=False, ordinary=True,
                windows={"primary/10080": window(), "secondary/300": window(6)}) | fields


def estimate(weekly=1, model=None):
    snap = sample()
    if model is not None:
        snap["windows"]["special/10080"] = window()
    high = [weekly, 11, model]
    history = [{"key": budget.history_key(snap, {"tasks": 6}), "complete": True, "failed": 0,
                "change": {k: {"attributed_pp": [0, value]} for k, value in zip(snap["windows"], high)}}]
    return snap, history


@pytest.mark.parametrize(("high", "status"), [(1, "within design target"), (2, "elevated"), (3, "elevated"),
                                             (3.01, "offer smaller scope"), (10, "expanded study required")])
def test_percentage_points_thresholds_and_limit_precedence(high, status):
    snap, history = estimate(weekly=.7, model=high)
    result = budget.forecast(snap, {"tasks": 6}, history)
    assert result["weekly"] == status
    assert result["windows"]["secondary/300"]["estimated_pp"] == [0, 11]
    assert result["windows"]["primary/10080"]["remaining_pp"] == 70
    assert budget.forecast(snap, {"tasks": 6}, history, cap=.5)["weekly"] == "over user limit"
    if high >= 10:
        with pytest.raises(ConfigError, match="Outside"):
            budget.guard(snap, result, safe=True, accepted_first=True, now=100)


def test_measurement_resolution_and_contamination():
    before, after = sample(), sample(at=120)
    key = "primary/10080"
    after["windows"][key]["used"] = 32
    def change(**kw):
        return budget.movement(before, after, **({"quiet": True, "updated": True} | kw))[key]
    assert change() == {"observed_pp": 2, "attributed_pp": [1, 3], "unattributed": None}
    for field in ("account", "model", "version", "source", "speed", "effort", "plan", "host"):
        assert not budget.movement(before, after | {field: "other"}, quiet=True, updated=True)[key]["attributed_pp"]
    for kw in ({"quiet": False}, {"updated": False}, {"reset": True}):
        assert not change(**kw)["attributed_pp"]
    for bad in (window(30), window(26), window(34, 20000), window(32, reset=101), None, window(True)):
        after["windows"][key] = bad
        assert not change()["attributed_pp"]


def test_guard_no_implicit_approval_or_uplift_and_stale_short_window():
    snap, history = estimate(1)
    uncertain = budget.forecast(snap, {"tasks": 5}, history)
    assert uncertain["weekly"] == "unknown"
    for extra in ({}, {"safe": True}, {"accepted_first": True}, {"safe": True, "accepted_first": True, "cap": 3},
                  {"safe": True, "accepted_first": True, "hard": True}):
        with pytest.raises(ConfigError):
            budget.guard(snap, uncertain, now=101, **extra)
    budget.guard(snap, uncertain, safe=True, accepted_first=True, now=102)
    for bad in ({"paid": True}, {"paid": None}, {"ordinary": False}, {"at": -200}, {"at": 200}):
        with pytest.raises(ConfigError):
            budget.guard(snap | bad, uncertain, now=102, safe=True, accepted_first=True)
    snap["windows"]["secondary/300"] = window(94)
    with pytest.raises(ConfigError, match="headroom"):
        budget.guard(snap, uncertain, now=102, safe=True, accepted_first=True, reserve={"secondary/300": 7})
    assert budget.forecast(sample(windows={}), 0)["weekly"] == "unknown"
    assert budget.forecast(sample(windows={}, no_week=True), 0)["weekly"] == "not applicable"


def test_history_is_scoped_to_measured_conditions_and_complete_success():
    snap, history = estimate(1)
    for field in ("model", "actual_model", "host", "account", "version", "speed", "plan", "effort", "source"):
        assert budget.forecast(snap | {field: "new"}, {"tasks": 6}, history)["weekly"] == "unknown"
    assert budget.forecast(snap, {"tasks": 6}, [history[0] | {"failed": 1}])["weekly"] == "unknown"
    assert budget.forecast(snap, {"tasks": 6}, [history[0] | {"complete": False}])["weekly"] == "unknown"


def fake_service(tier):
    return {"config/read": {"config": {"forced_login_method": "chatgpt", "model_provider": "openai",
             "chatgpt_base_url": "https://chatgpt.com/backend-api/", "approval_policy": "never",
             "default_permissions": "briefbench", "web_search": "disabled", "windows": {"sandbox": "mxc"},
             "features": dict.fromkeys(("apps", "hooks", "memories", "plugins", "computer_use"), False), "mcp_servers": {}}},
            "mcpServerStatus/list": {"data": []},
            "account/read": {"account": {"type":"chatgpt", "planType": tier, "email":"nobody@example.invalid"}},
            "model/list": {"data": [{"model": "fixture", "supportedReasoningEfforts": [{"reasoningEffort":"medium"}]}]},
            "account/rateLimits/read": {"accountId": "test-account", "ordinaryUsageAllowed": True,
             "rateLimitsByLimitId": {"codex": {"planType": tier, "credits": {"hasCredits": False, "unlimited": False},
               "primary": {"windowDurationMins": 300, "usedPercent": 14, "resetsAt": 101},
               "secondary": {"windowDurationMins": 10080, "usedPercent": 40, "resetsAt": 102}}}}}


@pytest.mark.parametrize("tier", ["plus", "prolite", "pro", "promax"])
def test_account_windows_by_duration_and_no_identity_or_paid_fallback(monkeypatch, tier):
    data = fake_service(tier)
    monkeypatch.setattr(presets, "_codex_info", lambda *a: data)
    def read():
        return presets.AGENTS["codex"].allowance("fake", {}, "fixture", "medium", "local-salt")
    result = read()
    assert not any(s in json.dumps(result) for s in ("test-account", "example.invalid", "local-salt"))
    assert result["windows"] == {"codex/300": window(14, 101), "codex/10080": window(40, 102)}
    limits = data["account/rateLimits/read"]
    limits["rateLimits"] = limits.pop("rateLimitsByLimitId")["codex"]
    assert result["windows"] == read()["windows"] and result["plan"] == tier
    for target, update in ((limits["rateLimits"]["credits"], {"hasCredits": True}), (limits, {"ordinaryUsageAllowed": False}),
                           (limits["rateLimits"], {"planType": "unknown"}), (data["account/read"]["account"], {"type":"apiKey"}),
                           (data["config/read"]["config"], {"openai_base_url":"elsewhere"}),
                           (data["config/read"]["config"], {"service_tier":"priority"}),
                           (data["mcpServerStatus/list"], {"data":[{"name":"other"}]})):
        original = copy.copy(target)
        target.update(update)
        with pytest.raises(ValueError):
            read()
        target.clear()
        target.update(original)


def test_applicable_model_pool_must_also_be_subscription_only(monkeypatch):
    data = fake_service("pro")
    monkeypatch.setattr(presets, "_codex_info", lambda *a: data)
    def read():
        return presets.AGENTS["codex"].allowance("fake", {}, "fixture", "medium", "salt")
    limits = data["account/rateLimits/read"]["rateLimitsByLimitId"]
    limits["model"] = {"normalModelSlug":"fixture", "secondary":limits["codex"]["secondary"]}
    assert read()["windows"]["model/10080"] == window(40,102)
    for credits in ({"hasCredits":True,"unlimited":False},{"unlimited":True,"hasCredits":False},{}):
        limits["model"]["credits"] = credits
        with pytest.raises(ValueError):
            read()
    limits["model"]["normalModelSlug"] = "other"
    assert "model/10080" not in read()["windows"]
    data["account/rateLimits/read"]["rateLimits"] = limits["codex"]
    limits["codex"] = None
    assert read()["windows"]["codex/300"] == window(14,101)
    data["account/rateLimits/read"]["rateLimits"]["credits"]["hasCredits"] = True
    with pytest.raises(ValueError):
        read()


@pytest.mark.parametrize("plan,model", [("pro", "opus"), ("max", "fable"), ("ultra", "fable")])
def test_status_line_supplied_after_first_response_keeps_model_window_unknown(plan, model):
    assert not any(presets.status_windows({}, model).values())
    limits = {"rate_limits":{"seven_day":{"used_percentage": 30, "resets_at": 8000},
                             "five_hour":{"used_percentage": 10, "resets_at": 500}}}
    if plan == "ultra":
        limits["rate_limits"].pop("five_hour")
    windows = presets.status_windows(limits, model)
    assert windows["general/10080"] == window(30, 8000)
    assert ("general/300" in windows) == (plan != "ultra")
    assert ("model/10080" in windows) == (model == "fable")
    assert budget.forecast(sample(plan=plan, windows=windows), "first")["weekly"] == "unknown"


def test_shared_turns_count_once_and_unknown_receipt_stays_unknown():
    start = {"id":"s", "kind":"workflow-turn-start"}
    finish = {"id":"f", "kind":"workflow-turn-finish", "start":"s", "tokens":42, "seconds":4}
    assert budget.tally([start, finish] * 2) == {"calls":1, "unknown":0, "known_tokens":42, "seconds":4}
    for seconds in (None, True, -1, "3", float("nan")):
        assert budget.tally([start,dict(finish,seconds=seconds)]) == {"calls":1,"unknown":0,"known_tokens":42,"seconds":None}
    assert budget.tally([start, {k:v for k,v in finish.items() if k!="seconds"}])["seconds"] is None
    assert budget.tally([start, finish, start | {"id":"retry"}]) == {
        "calls":2, "unknown":1, "known_tokens":42, "seconds":None}
    for other in ({"role":"worker"}, {"attempt":2}):
        assert budget.tally([start | {"attempt":1,"role":"preparer"},
                             finish | {"attempt":1,"role":"preparer"} | other])["unknown"] == 1


def test_new_limit_persists_after_first_reading_and_margins_cover_worst_movement():
    initial = sample()
    special = "model/10080"
    late = sample(windows=initial["windows"] | {special:window(97)})
    rows = [{"kind":"workflow-turn-start", "allowance_before":initial},
            {"kind":"screen-window", "change":{special:{"observed_pp":None}}},
            {"kind":"screen-window", "change":{special:{"observed_pp":2}}},
            {"kind":"screen-window", "change":{special:{"observed_pp":0}}}]
    with pytest.raises(ConfigError,match="disappeared"):
        budget.headroom(rows, initial)
    space = budget.headroom(rows, late)
    assert space["original"] == initial and space["reserve"][special] == 3
    with pytest.raises(ConfigError,match="headroom"):
        budget.guard(late,budget.forecast(late,{}),safe=True,accepted_first=True,now=101,**space)
    with pytest.raises(ConfigError,match="actual model"):
        budget.guard(initial | {"actual_model":"other"},budget.forecast(initial,{}),safe=True,accepted_first=True,now=101)


def test_guard_uses_all_prior_measurement_not_just_latest_delta():
    early, history = estimate(weekly=1)
    latest = copy.deepcopy(early)
    latest["windows"]["primary/10080"]["used"] += 2
    plan = budget.forecast(latest,{"tasks":6},history,cap=3)
    with pytest.raises(ConfigError,match="weekly limit"):
        budget.guard(latest,plan,cap=3,safe=True,original=early,now=101)
    latest["windows"]["primary/10080"]["reset"] += 5
    with pytest.raises(ConfigError,match="cycle changed"):
        budget.guard(latest,plan,cap=3,safe=True,original=early,now=101)


def test_quiet_measurement_checks_intermediate_readings_and_set_of_turns():
    def reading(at, value):
        return sample(at=at, windows={"general/10080": window(value)})
    rows = [{"kind":"workflow-turn-start","side":"A","id":"one","allowance_before":reading(100,30)},
            {"kind":"screen-window","side":"A","start":"one","after":reading(110,31)},
            {"kind":"workflow-turn-start","side":"A","id":"two","allowance_before":reading(120,31)},
            {"kind":"screen-window","side":"A","start":"two","after":reading(130,32)}]
    entry = budget.interval(rows,["A"])
    assert entry["change"]["general/10080"]["attributed_pp"] == [1,3]
    for invalid in (rows[:-1], rows[1:], rows[:2] + rows[3:]):
        with pytest.raises(ConfigError):
            budget.interval(invalid, ["A"])
    for gap in (29, 32):
        rows[2]["allowance_before"] = reading(120, gap)
        with pytest.raises(ConfigError, match="no attributable"):
            budget.interval(rows,["A"])


def test_conflicting_credit_or_pool_identity_cannot_be_silently_ignored(monkeypatch):
    data = fake_service("pro")
    monkeypatch.setattr(presets, "_codex_info", lambda *a: data)
    limits = data["account/rateLimits/read"]
    base = limits["rateLimitsByLimitId"]["codex"]
    for bad in ({"credits":{"hasCredits":True,"unlimited":False}}, {"planType":"plus"}, {"limitId":"other"}):
        limits["rateLimits"] = base | bad
        with pytest.raises(ValueError):
            presets.AGENTS["codex"].allowance("fake", {}, "fixture", "medium", "salt")


def test_duplicate_receipt_with_conflicting_role_never_restores_spending():
    start = {"id":"s", "kind":"workflow-turn-start", "role":"worker"}
    finish = {"id":"f", "kind":"workflow-turn-finish", "start":"s", "role":"worker", "tokens":42}
    conflict = finish | {"id":"different", "role":"requester"}
    for records in ([start, finish, conflict], [start, conflict, finish]):
        assert budget.tally(records)["unknown"] == 1


def test_conflicting_copies_cannot_replace_missing_or_larger_usage():
    start = dict(id="s", kind="workflow-turn-start")
    end = dict(id="f", kind="workflow-turn-finish", start="s", tokens=42, seconds=4)
    for change in ({"tokens":0}, {"tokens":1}, {"seconds":2}, {"role":"preparer"}):
        for a,b in ((end, end | change), (end | change, end)):
            with pytest.raises(ConfigError, match="Conflicting"):
                budget.tally([start,a,b])
    assert budget.tally([start,end,*map(dict,[start,end])])["known_tokens"] == 42


def test_lost_and_out_of_order_turns_cost_one_unknown_even_with_window():
    start = dict(id="s", kind="workflow-turn-start")
    end = dict(id="f", kind="workflow-turn-finish", start="s", tokens=42, seconds=4)
    window = dict(id="w", kind="screen-window", start="s")
    for rows in ([end], [end,start,end | dict(id="next")], [end,window], [window], [start,window]):
        assert budget.tally(rows) == dict(calls=1, unknown=1, known_tokens=0, seconds=None)


def test_duration_union_and_conflicts_across_subscription_readings(monkeypatch):
    data = fake_service("pro")
    monkeypatch.setattr(presets, "_codex_info", lambda *a: data)
    limits = data["account/rateLimits/read"]
    current = limits["rateLimitsByLimitId"]["codex"]
    previous = limits["rateLimits"] = copy.deepcopy(current)
    def read():
        return presets.AGENTS["codex"].allowance("fake", {}, "fixture", "medium", "salt")
    previous["primary"], previous["secondary"] = previous["secondary"], previous["primary"]
    assert read()["windows"]["codex/300"]["used"] == 14
    current.pop("primary")
    assert read()["windows"]["codex/300"]["used"] == 14
    previous["primary"]["usedPercent"] = 99
    with pytest.raises(ValueError):
        read()
    previous["primary"] = copy.deepcopy(current["secondary"])
    current["secondary"]["windowDurationMins"] = 10080.5
    with pytest.raises(ValueError):
        read()

def test_dormant_builtin_servers_still_require_closed_tools_and_no_credit(monkeypatch):
    data = fake_service("pro")
    monkeypatch.setattr(presets, "_codex_info", lambda *a: data)
    servers = data["mcpServerStatus/list"]["data"]
    servers.extend(dict(name=name, tools=[], resources=[]) for name in ("node_repl", "cua_repl"))
    def read():
        return presets.AGENTS["codex"].allowance("fake", {}, "fixture", "medium", "salt")
    assert read()["plan"] == "pro"
    for field in ("tools", "resources", "resourceTemplates"):
        servers[-1][field] = ["active"]
        with pytest.raises(ValueError):
            read()
        servers[-1][field] = []
    servers[0]["tools"] = {}
    assert read()["plan"] == "pro"
    data["account/rateLimits/read"]["rateLimitsByLimitId"]["codex"]["credits"]["hasCredits"] = True
    with pytest.raises(ValueError):
        read()


def test_contract_seat_requires_the_right_fresh_account_and_unavailable_overage(monkeypatch,tmp_path):
    """No personal profile or real login. Credit exhaustion by itself is insufficient."""
    from types import SimpleNamespace
    model = presets.AGENTS[presets.ARTICLE_WORKER].default_model
    monkeypatch.setattr(presets,"time",lambda:1000)
    status=dict(apiProvider="firstParty",subscriptionType="enterprise",loggedIn=True,authMethod="claude.ai",
                email="fixture-member",orgId="fake-team")
    monkeypatch.setattr(presets.subprocess,"run",lambda *a,**kw:SimpleNamespace(returncode=0,stdout=json.dumps(status)))
    seat=dict(accountUuid="a",emailAddress=status["email"],organizationUuid=status["orgId"],seatTier="enterprise_tier_1",
              userRateLimitTier="default_claude_max_5x",billingType="stripe_subscription_contracted")
    meter=dict(utilization=10,resets_at="1970-01-01T04:00:00+00:00")
    extra=dict(is_enabled=True,utilization=100,monthly_limit=100,used_credits=100)
    rates=dict(five_hour=meter,seven_day=meter,seven_day_opus=None,extra_usage=extra)
    usage=dict(fetchedAtMs=999000,accountUuid="a",utilization=rates)
    data=dict(oauthAccount=seat,cachedUsageUtilization=usage,cachedExtraUsageDisabledReason="org_spend_cap_reached")

    def read(**env):
        (tmp_path/".claude.json").write_text(json.dumps(data))
        return presets._claude_allowance("fixture",dict(HOME=str(tmp_path),**env),model,"medium","salt")

    snap=read()
    assert snap["attestation_required"] and snap["paid"] is None
    assert snap["at"]==999 and list(snap["windows"])==["general/300","general/10080"]
    assert status["email"] not in json.dumps(snap) and "fake-team" not in json.dumps(snap)
    for obj,field,value in ((seat,"billingType","usage_based"),(seat,"accountUuid","b"),(seat,"organizationUuid","other"),
                            (seat,"userRateLimitTier","unknown"),(usage,"fetchedAtMs",1001000),
                            (extra,"utilization",99),(extra,"used_credits",99),(extra,"is_enabled",None),
                            (extra,"monthly_limit",True),(extra,"used_credits","100"),(meter,"resets_at","1970-01-01T04:00:00"),
                            (data,"cachedExtraUsageDisabledReason",None),(meter,"utilization",100),(meter,"utilization",-1),
                            (meter,"utilization",True),(status,"apiProvider","thirdParty"),(status,"orgId","")):
        before,obj[field]=obj[field],value
        with pytest.raises(ValueError):
            read()
        obj[field]=before
    with pytest.raises(ValueError):
        read(CLAUDE_CONFIG_DIR=str(tmp_path))
    # A 250 s old in-cycle receipt for the same seat is no longer rejected for age alone. Its utilization is
    # unavailable for planning, and the sample epoch stays separate from the current login and payment check.
    usage["fetchedAtMs"]=750000
    stale=read()
    assert stale["at"]==750 and stale["checked_at"]==1000
    assert budget.forecast(stale,"first")["weekly"]=="unknown" and budget.forecast(stale,"first")["five_hour"]=="unknown"
    usage["fetchedAtMs"]=999000
    assert read()["checked_at"]==1000
    extra["is_enabled"]=False
    data["cachedExtraUsageDisabledReason"]=None
    rates["seven_day_opus"]=meter.copy()
    assert read()["windows"]["opus/10080"]["used"]==10

def test_workspace_review_is_explicit_and_does_not_relax_personal_guards(monkeypatch):
    data = fake_service("business")
    rates = data["account/rateLimits/read"]
    base = rates["rateLimitsByLimitId"]["codex"]
    base.update(individualLimit=dict(unit="credit", limit="500", used="20.25", remainingPercent=96, resetsAt=4_000_000_000),
                credits=dict(hasCredits=True, unlimited=False), spendControlReached=False)
    rates.update(ordinaryUsageAllowed=None,rateLimits=base)
    monkeypatch.setattr(presets,"_codex_info",lambda *a: data)
    get = presets.AGENTS["codex"].allowance
    args = ("fake",{},"fixture","medium","temporary")
    with pytest.raises(ValueError):
        get(*args)
    status = get(*args,credits=True)
    assert status["paid"] and status["used"]==20.25 and status["limit"]==500
    assert status["period_end"]==status["reset"]==4_000_000_000
    midnight = 1_798_761_600
    monkeypatch.setattr(presets, "time", lambda: midnight - 30)
    for offset in (-1, 0, 1, 2, 86400):
        base["individualLimit"]["resetsAt"] = midnight + offset
        reading = get(*args, credits=True)
        assert reading["reset"] == midnight + offset
        assert reading["period_end"] == midnight + (0 if offset == 1 else offset)
    base["individualLimit"]["resetsAt"] = midnight + 1
    monkeypatch.setattr(presets, "time", lambda: midnight)
    with pytest.raises(ValueError, match="allowance"):
        get(*args, credits=True)
    base["individualLimit"]["resetsAt"] = 4_000_000_000
    for target,field,new in [(base,"spendControlReached",True),(base["credits"],"hasCredits",False),
                             (base["individualLimit"],"unit","other"),(base["individualLimit"],"remainingPercent",0),
                             (base["individualLimit"],"resetsAt",0),(base["individualLimit"],"used","nan"),
                             (rates,"ordinaryUsageAllowed",False)]:
        old = target[field]
        target[field] = new
        with pytest.raises(ValueError):
            get(*args, credits=True)
        target[field] = old

def test_delivery_checks_exact_tool_free_profile_and_credit_pool(monkeypatch):
    data = fake_service("business")
    rates = data["account/rateLimits/read"]
    base = rates["rateLimitsByLimitId"]["codex"]
    base.update(primary=None, secondary=None, spendControlReached=False,
                credits=dict(hasCredits=True, unlimited=False),
                individualLimit=dict(unit="credit", limit="500", used="4", remainingPercent=99, resetsAt=4_000_000_000))
    rates["rateLimits"] = base
    cfg = data["config/read"]["config"]
    cfg.update(model="fixture",model_reasoning_effort="medium",project_doc_max_bytes=0)
    optional = ("shell_tool","unified_exec","code_mode_host","multi_agent","multi_agent_v2","fast_mode")
    cfg["features"].update(dict.fromkeys(optional,False))
    seen = []
    monkeypatch.setattr(presets,"_codex_info",lambda *args: seen.append(args[-1]) or data)
    def inspect():
        return presets.AGENTS["codex"].allowance("stub",{},"fixture","medium","salt",credits=True,delivery=True)
    assert inspect()["limit"]==500 and seen==["task-requester"]
    for row,key,value in [(cfg,"model","different"), (base,"primary",{}),(base,"secondary",{}),
                          (cfg,"model_reasoning_effort","high"),(cfg,"project_doc_max_bytes",1024),
                          *((cfg["features"],k,True) for k in optional)]:
        original = row[key]
        row[key] = value
        with pytest.raises(ValueError):
            inspect()
        row[key] = original
    base["credits"]["autoReloadEnabled"] = True
    with pytest.raises(ValueError):
        inspect()
