"""The small diagnostic is a local metadata calculation. These fixtures contain no outputs."""
import hashlib
import itertools
import json
import random

import pytest

from briefbench import panels
from briefbench.errors import UsageError


@pytest.fixture
def profile():
    return dict(version="probe-1", index="synthetic-1", seed="winter", protocol="same files and access",
                comparator="ordinary", stop="No second draw", targets=["empty", "partial"], guards=["unchanged"],
                threshold=2, limits=dict(input=100, cases=4, calls=12, tokens=1200, seconds=120),
                unit=dict(tokens=100, seconds=10))


def add(index, name, role, *checks, **attrs):
    index["tasks"][name] = dict(group=name, role=role, reviewed=True, grader="hidden-v1", input=80) | attrs
    index["checks"][name] = list(checks)


@pytest.fixture
def index():
    rows = dict(tasks={}, checks={}, retired={})
    add(rows, "plain", "ordinary", "correct")
    add(rows, "first", "target", "empty")
    add(rows, "second", "target", "partial")
    add(rows, "negative", "risk", "unchanged")
    return rows


def selected(plan):
    return [r["id"] for r in plan["selected"]]


def test_reproducible_metadata_only_lock(index, profile):
    add(index, "extra", "target", "partial", "empty")
    add(index, "spare", "ordinary", "other")
    add(index, "future", "risk", "unchanged", holdout=True)
    plan = panels.select(index, profile)
    assert [r["role"] for r in plan["selected"]] == ["ordinary", "target", "target", "risk"]
    assert len({r["group"] for r in plan["selected"]}) == 4
    assert plan["eligible"] == ["extra", "first", "negative", "plain", "second", "spare"]
    assert plan["excluded"] == {"future": "reserved"}
    assert plan["holdout"] == ["future"]
    assert plan["decision_ready"] and not plan["gaps"]
    assert json.loads(json.dumps(plan)) == plan
    assert len(plan["lock"]) == len(plan["snapshot"]) == 64
    for k in ("checks", "tasks"):
        index[k] = dict(reversed(index[k].items()))
    index["checks"]["extra"].reverse()
    profile["targets"].reverse()
    # The unused attributes would fail JSON serialization if even the digest read them.
    for row in index["tasks"].values():
        row.update(cache=object(), control_score=object(), wins=object(), output=object())
    profile.update(author=object(), trick=object(), instruction=object(), article=object())
    assert panels.select(index, profile) == plan
    duplicate = panels.select(index, profile | {"trick": "renamed"})
    assert duplicate == plan
    index["tasks"]["first"]["grader"] = "hidden-v2"
    revised = panels.select(index, profile)
    assert revised["snapshot"] != plan["snapshot"] and revised["lock"] != plan["lock"]


def test_alias_does_not_buy_another_lottery_ticket(index, profile):
    add(index, "another", "ordinary", "correct")
    add(index, "third", "target", "empty")
    add(index, "far", "risk", "unchanged")
    original = panels.select(index, profile)
    for n in range(100):
        for name in selected(original):
            row = index["tasks"][name]
            add(index, f"alias-{name}-{n}", row["role"], *index["checks"][name], alias=name, group=row["group"])
    repeated = panels.select(index, profile)
    assert selected(original) == selected(repeated)
    assert original["eligible"] == repeated["eligible"]
    assert set(repeated["excluded"].values()) == {"alias"}


def test_no_greedy_loss_of_the_only_independent_risk_or_combined_coverage(index, profile):
    profile["targets"].append("ordering")
    add(index, "tempting", "target", "empty", "partial", "ordering", group="negative")
    add(index, "combined", "target", "partial", "ordering", group="second")
    for seed in range(40):
        plan = panels.select(index, profile | {"seed": seed})
        assert set(selected(plan)) == {"plain", "first", "combined", "negative"}


def test_compare_against_exhaustive_independent_draw(profile):
    # Check the dynamic program against all feasible assignments in small overlapping banks.
    rng = random.Random(701)
    for seed in range(100):
        rows = dict(tasks={}, checks={})
        for n, role in enumerate(("ordinary", "ordinary", *(["target"]*6), "risk", "risk")):
            labels = rng.choice([["partial"], ["empty"], ["partial", "empty"]]) if role=="target" else ["unchanged"]
            add(rows, str(n), role, *labels, group=str(rng.randrange(6)))
        plan = panels.select(rows, profile | {"seed": seed})
        tasks = rows["tasks"]

        def order(ids, slots):
            groups, variants = [], []
            for name, slot in zip(ids, slots, strict=True):
                group = tasks[name]["group"]
                context = [seed, "probe-1", slot, group]
                groups.append((hashlib.sha256(json.dumps(context).encode()).hexdigest(), group))
                variants.append((hashlib.sha256(json.dumps(context+[name]).encode()).hexdigest(), name))
            return groups, variants

        first = min(("0", "1"), key=lambda name:order([name], ["ordinary"]))
        possible = [(x,y,z) for x,y,z in itertools.product("234567", "234567", "89")
                    if len({tasks[n]["group"] for n in [first,x,y,z]}) == 4
                    and set(rows["checks"][x]+rows["checks"][y]) == set(profile["targets"])]
        if possible:
            assert selected(plan) == [first, *min(possible, key=lambda ids:order(ids, range(3)))]
        else:
            assert not selected(plan) and plan["gaps"]


def test_cannot_redraw_ordinary_case_to_rescue_target(index, profile):
    add(index, "other", "ordinary", "correct")
    first = selected(panels.select(index, profile))[0]
    index["tasks"]["first"]["group"] = first
    assert not panels.select(index, profile)["selected"]


def test_holdout_alias_collision_stops_even_with_spare_cases(index, profile):
    add(index, "spare", "ordinary", "correct")
    add(index, "future", "ordinary", "correct", holdout=True, group="plain")
    plan = panels.select(index, profile)
    assert not plan["selected"] and not plan["decision_ready"]
    assert "Holdout" in plan["gaps"][0]
    assert panels.price(plan)["calls"] is None


def test_gaps_have_no_executable_price(index, profile):
    profile["guards"].append("authority")
    add(index, "unchecked", "risk", "unchanged", "authority", reviewed=False)
    add(index, "missing", "risk", "unchanged", "authority", grader=None)
    add(index, "abandoned", "risk", "unchanged", "authority")
    index["retired"]["abandoned"] = "obsolete"
    add(index, "too-long", "risk", "unchanged", "authority", input=101)
    add(index, "irrelevant", "target", "other")
    index["checks"]["past"] = ["unchanged", "authority"]
    plan = panels.select(index, profile)
    assert "risk" in plan["gaps"][0] and "authority" in plan["gaps"][0]
    assert plan["excluded"] == {"negative":"missing risk checks", "unchecked":"unreviewed", "missing":"unreviewed",
                                "abandoned":"retired", "too-long":"input envelope", "irrelevant":"no target check",
                                "past":"unreviewed"}
    quote = panels.price(plan)
    assert quote["gaps"] == plan["gaps"] and not quote["decision_ready"]
    assert all(quote[k] is None for k in ("controls","treatments","calls","tokens","seconds"))
    with pytest.raises(UsageError):
        panels.price(plan, complete=True)


@pytest.mark.parametrize(("name","reason"), [("plain","ordinary"), ("first","empty"), ("negative","risk")])
def test_required_role_missing(index, profile, name, reason):
    del index["checks"][name]
    plan = panels.select(index, profile)
    assert reason in plan["gaps"][0]
    assert not selected(plan)


@pytest.mark.parametrize("size", [40, 4000])
def test_fixed_bill_on_bank_growth_and_control_reuse(index, profile, size):
    for n in range(size - 4):
        role, check = (("ordinary","correct"), ("target","empty"), ("target","partial"), ("risk","unchanged"))[n%4]
        add(index, f"new-{n}", role, check)
    plan = panels.select(index, profile)
    assert len(plan["eligible"]) == size
    assert len(selected(plan)) == 4
    for available, total in [(0,12), (2,8), (4,4)]:
        quote = panels.price(plan, compatible=selected(plan)[:available])
        assert quote == dict(lock=plan["lock"], cases=4, controls=total-4, treatments=4, calls=total,
                             seconds=10*total, tokens=100*total, decision_ready=True, gaps=[])
    completed = panels.price(plan, complete=True)
    assert all(completed[k] == 0 for k in ("calls","tokens","seconds","treatments","controls"))
    assert plan == panels.select(index,profile)


def test_all_roles_and_limits_count_even_when_control_cache_is_warm(index, profile):
    profile["controls"] = 1
    plan = panels.select(index, profile)
    assert panels.price(plan)["calls"] == 8
    warm = panels.price(plan, compatible=["first","second"], extra=(2,300,30))
    assert warm["tokens"] == 900 and warm["seconds"] == 90 and warm["calls"] == 8
    assert warm["controls"]==2 and warm["decision_ready"]
    profile["limits"].update(cases=3, calls=7, tokens=899, seconds=89)
    revised = panels.select(index, profile)
    assert selected(revised) == selected(plan) and plan["lock"] != revised["lock"]
    blocked = panels.price(revised, compatible=["first","second"], extra=(2,300,30))
    assert not blocked["decision_ready"] and len(blocked["gaps"])==4
    assert not panels.price(plan, extra=(1,401,41))["decision_ready"]


def test_probe_forecast_without_promoting_it_or_redrawing_on_ceiling(index, profile):
    probe = panels.select(index, profile | {"threshold":3})
    price = panels.price(probe)
    assert price["calls"] == 12 and not probe["decision_ready"] and not price["decision_ready"]
    assert "Probe only" in price["gaps"][0]
    plan = panels.select(index, profile)
    blocked = panels.price(plan, headroom=["second"])
    assert not blocked["decision_ready"] and "threshold" in blocked["gaps"][0]
    assert panels.price(plan, headroom=[])["lock"] == blocked["lock"] == plan["lock"]
    assert panels.price(plan, headroom=["first","second"])["decision_ready"]


@pytest.mark.parametrize(("field","value"), [
    ("limits",dict(input=200,calls=10,cases=-1,tokens=200,seconds=40)),
    ("limits",dict(input=200,calls=10,cases=4,tokens=True,seconds=40)),
    ("unit",dict(tokens=10, seconds=0)), ("unit",dict(tokens=-1, seconds=4)),
    ("unit",dict(tokens=10)), ("unit",dict(tokens=float("nan"), seconds=30)),
    ("threshold",True), ("threshold",0), ("controls",0), ("controls",False),
    ("guards",[]), ("targets", "empty"), ("version",""), ("seed",None),
])
def test_invalid_identity_rates_or_limits(index, profile, field, value):
    with pytest.raises(UsageError):
        panels.select(index, profile | {field:value})


@pytest.mark.parametrize("kwargs", [
    dict(compatible=["plain","plain"]), dict(compatible=["unknown"]), dict(compatible="plain"),
    dict(extra=(-1,1,3)), dict(extra=(2,0,30)), dict(extra=(1,35,0)), dict(extra=(0,True,10)),
    dict(extra=(0,0)), dict(complete="yes"), dict(complete=True,compatible=["plain"]),
    dict(complete=True,extra=(1,10,10)), dict(headroom=["first","first"]), dict(headroom=["negative"]),
])
def test_invalid_receipt_or_additional_usage(index, profile, kwargs):
    with pytest.raises(UsageError):
        panels.price(panels.select(index,profile), **kwargs)


def test_lock_mutation_refused(index, profile):
    plan = panels.select(index, profile)
    plan["selected"][0]["id"] = "a-cheaper-task"
    with pytest.raises(UsageError,match="lock changed"):
        panels.price(plan, compatible=["a-cheaper-task"])


def test_separate_material_and_confirmation_locks_do_not_seed_the_draw(index, profile):
    for n in range(20):
        add(index, f"t-{n}", "target", "empty", "partial")
    add(index, "future", "target", "empty", holdout=True)
    first = panels.select(index, profile | {"bank":"reviewed-a"})
    second = panels.select(index, profile | {"bank":"reviewed-b"})
    assert selected(first) == selected(second)
    assert first["snapshot"] != second["snapshot"] and first["lock"] != second["lock"]
    assert first["holdout_lock"] == second["holdout_lock"]
    index["tasks"]["future"]["grader"] = "next"
    changed = panels.select(index, profile | {"bank":"reviewed-b"})
    assert changed["holdout_lock"] != second["holdout_lock"]
    assert selected(changed) == selected(second)
    index["retired"]["future"] = "withdrawn"
    assert panels.select(index, profile | {"bank":"reviewed-b"})["snapshot"] != changed["snapshot"]


@pytest.mark.parametrize("change", [
    {"holdout":1}, {"holdout":"0"}, {"holdout":True,"group":None}, {"group":"plain "},
])
def test_invalid_reservation_marker_or_group(index, profile, change):
    index["tasks"]["plain"].update(change)
    with pytest.raises(UsageError):
        panels.select(index, profile)


def test_zero_budget_and_missing_charge_estimates(index, profile):
    profile["limits"].update(calls=0)
    plan = panels.select(index, profile)
    quote = panels.price(plan, compatible=selected(plan))
    assert quote["calls"] == 4 and not quote["decision_ready"]
    assert panels.price(plan, complete=True)["calls"] == 0
    with pytest.raises(UsageError):
        panels.price(plan, extra=(0,20,5))
    with pytest.raises(UsageError):
        panels.select(index, profile | {"unit":None})
