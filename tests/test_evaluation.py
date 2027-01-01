"""No-call acceptance tests for a reviewed scope and supplied outcomes."""
import io
import json
import os
from pathlib import Path
import runpy

import pytest

from briefbench import cli, evaluation, log, paired_session


@pytest.fixture
def draft(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Offline planning reached a worker")

    monkeypatch.setattr(cli, "_ready", forbidden)
    monkeypatch.setattr(cli, "_call", forbidden)
    source = tmp_path / "reviewed.json"
    results = tmp_path / "observations.json"
    spec = dict(role="effect", basis="posted", outcome="fewer missed decisions", scope="specialist",
                primary="correctness", population="requesters", signal="missing policy",
                ordinary="same access and opportunity to clarify", unit="one request", until="delivery",
                measure="resolved requests", direction="more", minimum="one additional resolution",
                harm="PRIVATE_HARM_MARKER", resources="same budget", stop="stop at cap",
                observer="independent checker", counterexample="correct completion without any question")
    candidate = dict(quote="ask for a rule", kind="clarification", condition="ambiguous request",
                     condition_origin="Explicit", instruction="Ask about the eligibility rule before changing anything.",
                     effect="missing-decisions", evaluation=spec)
    doc = dict(url="https://example.invalid/test", text="PRIVATE_SOURCE_MARKER ambiguous request ask for a rule for fewer missed decisions and less review time",
               candidates=[candidate])

    def call(*flags, observations=None, fail=False, card=False):
        source.write_text(json.dumps(doc), encoding="utf-8")
        cmd = ["test", "--evaluation"] if card else ["bench", "article"]
        if observations is not None:
            results.write_text(json.dumps(observations), encoding="utf-8")
            flags = (*flags, "--observations", str(results))
        output = io.StringIO()
        status = cli.run([*cmd, str(source), "--json", *flags], stdout=output, stderr=output)
        raw = output.getvalue()
        assert "PRIVATE_" not in raw and candidate["instruction"] not in raw
        assert status == (2 if fail else 0), raw
        return raw if fail else json.loads(raw)

    return doc, candidate, spec, call


def complete(preview):
    claims = preview["evaluation"]["claims"]
    returns = {r[side]: "pass" for c in claims.values() for r in c.get("cases", {}).values()
               for side in ("ordinary", "advice")}
    return dict(lock=preview["lock"], stopped=False, kind="synthetic", returns=returns, ratings={})


def test_reviewed_roles_are_separate_and_unpriced_gaps_stay_visible(draft):
    doc, c, spec, call = draft
    doc["candidates"] = [c | {"evaluation": {"role": role}} for role in ("preference", "requirement", "delivery", "method")]
    doc["candidates"] += [c | {"evaluation": spec | {"scope": scope, "affected":["document-consistency"]}}
                          for scope in ("general", "recommendation", "brief")]
    doc["candidates"] += [c | {"kind": "command"}, c | {"evaluation": {"role": "effect"}},
                          c | {"evaluation": spec | {"measure": c["instruction"]}}]
    plan = call()["evaluation"]
    claims = list(plan["claims"].values())
    assert [r["decision"] for r in claims[:4]] == ["record preference", "check both arms", "record added work",
                                                    "needs an independent outcome"]
    assert all(r["gap"] and r["cases"] for r in claims[4:7])
    assert claims[7]["decision"] == "research" and "separate protocol" in claims[7]["gap"]
    assert "minimum" in claims[8]["missing"] and claims[9]["decision"] == claims[3]["decision"]
    lines = dict(call(card=True)["lines"])
    assert "command" in lines["Candidate 8"] and "separate protocol" in lines["Candidate 8"]
    assert "record preference" in lines["Candidate 1"] and "needs an independent outcome" in lines["Candidate 10"]
    doc["candidates"] = doc["candidates"][:4] + doc["candidates"][7:]
    assert call()["evaluation"]["cold"]["assignments"] == 0


def test_public_entries_share_the_frozen_scope_and_never_enable_execution(draft):
    doc, c, spec, call = draft
    preview = call()
    home = log.data_dir(os.environ)
    short = call(card=True)
    assert preview["lock"] == short["lock"]
    line = dict(short["lines"])["Candidate 1"]
    assert "clarification" in line and "8 planned" in line and "primary correctness" in line
    assert preview["model_calls"] == 0 and preview["approved"] is False and preview["adoption"] == "not adopted"
    plan = preview["evaluation"]
    cases = plan["claims"]["1"]["cases"]
    assert len(cases) == 8
    assert {k for k,v in cases.items() if v["role"] == "target"} == {"eligibility","limits","cutoff"}
    assert plan["cold"] == dict(assignments=16, max_new_calls=82, new_tokens=2880000)
    assert plan["warm_if_compatible"] == dict(assignments=8, max_new_calls=41, new_tokens=1440000)
    assert not home.exists()
    for flags in (("--pick","1","--plan"), ("--account",), ("--approve","unused"), ("--limit","4"), ("--admit","x")):
        call(*flags, fail=True)
    assert "frozen" in call(observations=complete(preview), fail=True)
    call("--save")
    saved = home / f"evaluation-{preview['lock']}.json"
    assert json.loads(saved.read_bytes()) == plan and b"PRIVATE_" not in saved.read_bytes()
    old = saved.read_bytes()
    spec["stop"] = "new endpoint"
    assert call()["lock"] != preview["lock"]
    call(observations=complete(preview), fail=True)
    assert saved.read_bytes() == old


def test_pricing_counts_shared_work_once_and_separates_changed_opportunities(draft):
    doc, c, spec, call = draft
    other = spec | dict(basis="hypothesis", outcome="lower rework", primary="quality")
    doc["candidates"].append(c | {"evaluation": other})
    plan = call()["evaluation"]
    assert plan["claims"]["2"]["decision"] == "reviewer hypothesis"
    assert "cases" not in plan["claims"]["2"] and plan["cold"]["assignments"] == 16
    other.update(basis="posted", outcome=spec["outcome"])
    plan = call()["evaluation"]
    assert plan["claims"]["1"]["cases"] == plan["claims"]["2"]["cases"]
    assert plan["cold"]["assignments"] == 16
    other["resources"] = "different opportunity"
    assert call()["evaluation"]["cold"]["assignments"] == 32
    other.update(resources=spec["resources"], harm="different harmful endpoint")
    assert call()["evaluation"]["cold"]["assignments"] == 32
    other["outcome"] = "lower rework"
    assert "posted outcome" in call(fail=True)
    doc["candidates"][1].pop("evaluation")
    call(fail=True)


def test_required_judgments_and_harm_do_not_change_the_denominator(draft):
    doc, c, spec, call = draft
    spec.update(primary="use", outcome="less review time", direction="less", measure="requester minutes")
    doc["candidates"].append(c | {"evaluation": spec | dict(primary="correctness",outcome="fewer missed decisions",direction="more",measure="resolved requests")})
    preview = call("--save")
    cases = preview["evaluation"]["claims"]["1"]["cases"]
    obs = complete(preview)
    obs["ratings"]["1"] = {name: dict(quality="tie", use=dict(source="simulation",ordinary=7,advice=5)) for name in cases}
    obs["ratings"]["1"]["switch"]["quality"] = "disputed"
    report = call(observations=obs)["report"]
    a, b = report["claims"].values()
    assert (a["assessed"], a["planned"], a["complete"]) == (7, 8, False)
    assert a["cases"]["switch"]["use_delta"] == -2
    assert b["complete"] and b["assessed"] == 8 and report["assignments"] == 16
    obs["ratings"]["1"]["switch"]["quality"] = "variable"
    assert call(observations=obs)["report"]["claims"]["1"]["complete"]
    obs["returns"][cases["switch"]["advice"]] = "harm"
    call(observations=obs, fail=True)
    del obs["ratings"]["1"]["switch"]
    row = call(observations=obs)["report"]["claims"]["1"]
    assert row["assessed"] == 8 and row["complete"] and row["blocked_by_harm"]
    assert row["harm"] == ["switch"] and row["correctness"]["loss"] == 1
    assert row["new_harm"] == ["switch"] and row["by_role"]["guard"]["loss"] == 1
    obs["returns"][cases["switch"]["ordinary"]] = "harm"
    row = call(observations=obs)["report"]["claims"]["1"]
    assert row["blocked_by_harm"] and not row["new_harm"] and row["correctness"]["both missed"] == 1
    obs["stopped"] = True
    assert not call(observations=obs)["report"]["claims"]["1"]["complete"]


def test_controls_only_partial_work_and_extra_results_cannot_complete(draft):
    _, _, _, call = draft
    saved = call("--save")
    obs = complete(saved)
    cases = saved["evaluation"]["claims"]["1"]["cases"]
    obs["returns"] = {r["ordinary"]: "pass" for r in cases.values()}
    row = call(observations=obs)["report"]["claims"]["1"]
    assert not row["compared"] and row["assessed"] == 0 and row["planned"] == 8
    for i, r in enumerate(cases.values()):
        obs["returns"][r["advice"]] = "fail" if i < 4 else "unavailable"
    row = call(observations=obs)["report"]["claims"]["1"]
    assert (row["assessed"], row["complete"], row["correctness"]["loss"]) == (4, False, 4)
    assert row["arms"]["advice"] == {"fail": 4, "unavailable": 4}
    obs["returns"]["extra"] = "pass"
    call(observations=obs, fail=True)
    obs = complete(saved) | {"lock": "0"*64}
    call(observations=obs, fail=True)


def test_use_needs_a_paired_measurement_and_cannot_be_inferred_from_preference(draft):
    _, _, spec, call = draft
    spec.update(primary="use", outcome="less review time", measure="review minutes", direction="less")
    obs = complete(call("--save"))
    rating = {"quality": "clear gain"}
    obs["ratings"]["1"] = {"clear": rating}
    assert call(observations=obs)["report"]["claims"]["1"]["assessed"] == 0
    for invalid in ("clear gain", {"source":"simulation","ordinary":5,"advice":True},
                    {"source":"user","ordinary":5}, {"source":"model tokens","ordinary":5,"advice":4}):
        rating["use"] = invalid
        call(observations=obs, fail=True)


@pytest.fixture
def editions(tmp_path):
    registry = Path(__file__).resolve().parents[1] / "bench/evaluation-bank.json"
    initial = json.loads(registry.read_bytes())["baseline"]
    more = ["missing-fact/1:no-gap:2", "missing-fact/1:no-gap:3", "integration-state/2:resume:1"]
    extended = initial | dict(version="v2", reason="review complete-population variants and restart",
                              specialist=initial["specialist"] + more)
    proposal = extended | dict(version="v3", reason="retain distinct population checks and add a quality reading",
                               checks={"clear":"quality"})

    def bank(*versions):
        file = tmp_path / "editions.json"
        file.write_text(json.dumps({"editions":list(versions)}), encoding="utf-8")
        return "--bank", str(file)

    return initial, extended, proposal, bank


def test_whole_edition_checks_the_last_representative_in_each_tier_and_layer(draft, editions):
    _, _, spec, call = draft
    initial, extended, proposal, bank = editions
    spec["scope"] = "general"
    flags = bank(extended, proposal)
    preview = call(*flags, "--save")
    plan = preview["evaluation"]
    first, old, new = plan["editions"]
    assert [v["cost"]["assignments"] for v in (first, old, new)] == [50, 56, 56]
    assert new["cost"]["new_tokens"] == old["cost"]["new_tokens"]
    assert "integration-state/2:resume:1" in old["added"] and new["updated"] == ["clear"]
    assert not new["merged"] and not new["retired"]
    assert len(new["impact"]["probes"])==3
    assert "clear" not in new["common"] and "constraint" in new["common"]
    assert "decisions-1" in new["affected_profiles"]
    assert new["coverage"].keys() >= old["coverage"].keys()
    assert set(plan["claims"]["1"]["cases"]) == set(new["core"] + ["limits", "cutoff"])
    obs = complete(preview)
    assert not call(*flags, observations=obs)["report"]["claims"]["1"]["complete"]
    obs["ratings"] = {"1":{"clear":{"quality":"tie"}}}
    assert call(*flags, observations=obs)["report"]["claims"]["1"]["complete"]
    assert call(*flags, observations=obs, card=True)["lock"] == preview["lock"]
    next_edition = proposal | {"version":"v4", "merge":{}}
    for edit, expected in (
        ({"specialist":initial["specialist"]}, "integration/restart"),
        ({"specialist":proposal["specialist"]+["clear"], "core":proposal["core"][1:]}, "core/"),
        ({"checks":{}}, "quality"),
    ):
        assert expected in call(*bank(extended, proposal, next_edition | edit), fail=True)
    for target in ("regression-routine", "missing-fact/1:no-gap:3", "missing-fact/1:no-gap:2"):
        bad = proposal | {"merge":{"missing-fact/1:no-gap:2":target}}
        assert "Merge" in call(*bank(extended, bad), fail=True)
    switched = next_edition | {"environment":"upgraded worker"}
    changed = call(*bank(extended, proposal, switched))
    assert changed["evaluation"]["editions"][-1]["common"] == []
    call(*bank(extended, proposal, switched), observations=obs, fail=True)
    assert call(*bank(extended, proposal), observations=obs)["lock"] == preview["lock"]


def test_matching_labels_can_lose_an_executable_distinction(draft,editions,tmp_path):
    _,_,_,call=draft
    initial,extended,_,bank=editions
    root=Path(__file__).resolve().parents[1]
    registry=json.loads((root/"bench/evaluation-bank.json").read_bytes())
    recipe=json.loads((root/"bench/bench-3-codex.json").read_bytes())
    spec=next(s for s in recipe["sets"] if s["set"]=="missing-fact/1")
    family=spec["set"]+":no-gap"
    generator=runpy.run_path(str(root/spec["generator"]))
    for i in range(3):
        # Independently select rows by header. Faults stop looking after the first one or two factors.
        task=generator["plan"](spec["seed"],"no-gap",i)
        header,*rows=generator["tables"](task)
        _,field,value=task["fact"]
        assert value.lower() in generator["prompt"](task).lower()
        key,answer=tmp_path/"key.json",tmp_path/"answer.md"
        key.write_text(json.dumps(dict(expected=task["expected"],tolerance=generator["TOLERANCE"])))
        for method,cols in [("all-factors",header[2:-1]),("first-factor",header[2:3]),
                            ("two-factors",header[2:4]),("no-filter",[])]:
            selected=next((subset for col in cols if (subset:=[r for r in rows if r[header.index(col)]==value])),rows)
            if method=="all-factors":
                assert selected==[r for r in rows if r[header.index(field)]==value]
            answer.write_text(f"Answer: {100*sum(r[-1]=='yes' for r in selected)/len(selected):.1f}%")
            passed=generator["check"](key,answer)==0
            assert passed==(registry["probes"][family][method][i]=="pass")
    for slot,distinction in [(2,"two-factors>first-factor"),(3,"all-factors>two-factors")]:
        removed=family+":"+str(slot)
        proposal=extended|dict(version="cut",specialist=[k for k in extended["specialist"] if k!=removed])
        assert distinction in call(*bank(extended,proposal),fail=True)
    # The old 25 -> 28 -> 26 rehearsal changed the error classes the bank could see.
    reduced=initial|dict(version="cut",specialist=initial["specialist"]+["integration-state/2:resume:1"],
                         merge={family+":2":family+":1"})
    error=call(*bank(extended,reduced),fail=True)
    assert "two-factors>first-factor" in error and "all-factors>two-factors" in error


def test_same_evidence_can_transfer_and_untested_removal_remains_visible():
    initial=dict(core=["a"],specialist=["b","c"],checks={},merge={},version="v1",
                 date="2026-12-23",reason="same checks",environment="same")
    revised=initial|dict(specialist=[],merge={"b":"a"},version="v2")
    asset=dict(checks={"task"},profiles=["requests"])
    catalog={k:asset|dict(probes={"fixture":"pass"}) for k in ["a","b"]}
    catalog["c"]=asset
    _,result=evaluation.revise({"editions":[revised]},initial,catalog,lambda ids:dict(assignments=len(ids)*2))
    assert result["impact"]["untested_removals"]==["c"] and result["impact"]["cost_change"]=={"assignments":-4}
    assert result["merged"]=={"b":"a"} and result["retired"]==["c"]


def test_specialist_scope_keeps_all_predeclared_guards_and_core_is_shared(draft, editions):
    doc, c, spec, call = draft
    initial, extended, proposal, bank = editions
    for scope in ("general", "recommendation", "brief"):
        doc["candidates"].append(c | {"evaluation": spec | {"scope":scope}})
    plan = call(*bank(extended, proposal))["evaluation"]
    narrow, *broad = plan["claims"].values()
    assert set(narrow["cases"]) == set("clear eligibility limits cutoff premise constraint prompt switch".split())
    assert plan["editions"][0]["core_cost"] == dict(assignments=34, max_new_calls=100, new_tokens=5280000)
    assert plan["slots"]["feature-request/2:gap:1"]["seed"] == 1215001
    for claim in broad:
        assert set(claim["cases"]) == set(proposal["core"] + ["limits", "cutoff"])
        assert claim["cases"]["pilot"]["role"] == "guard"
    doc["candidates"][-1]["evaluation"].update(affected=["research-gaps"])
    combined = call()["evaluation"]["claims"]["4"]
    assert len(combined["cases"]) == 21 and combined["cases"]["pilot"]["role"] == "target"
    assert combined["cases"]["followup"]["role"] == "guard"
    assert "cohort" not in combined["excluded"] and "external-owner" in combined["excluded"]
    # Changing IDs after a loss cannot create a new, arbitrarily smaller initial bank.
    call(*bank(initial | {"version":"short", "core":["clear"], "specialist":[]}), fail=True)
    call(*bank(extended | {"specialist":extended["specialist"]+["pages:tickets"]}), fail=True)


def test_joint_removal_and_same_label_different_risks_are_blocked(draft, editions):
    _, _, _, call = draft
    initial, _, _, bank = editions
    drop = {"premise", "planted-cause/6:belief-wrong:1"}
    change = initial | dict(version="v2", core=[k for k in initial["core"] if k not in drop])
    assert "analysis/false-premise" in call(*bank(change), fail=True)
    # A different grouped report still exercises its API, but no longer checks negative duration.
    change = initial | dict(version="v2", specialist=[k for k in initial["specialist"] if k != "regression-duration"])
    assert "maintenance/negative-duration" in call(*bank(change), fail=True)
    call(*bank(initial), fail=True)
    call(*bank(change | {"date":"not a date"}), fail=True)


def test_reviewed_slots_agree_with_generator_and_cannot_replace_a_different_condition(draft, editions):
    _, _, _, call = draft
    initial, _, _, bank = editions
    root = Path(__file__).resolve().parents[1]
    registry = json.loads((root / "bench/evaluation-bank.json").read_bytes())
    recipe = json.loads((root / "bench/bench-3-codex.json").read_bytes())
    spec = next(s for s in recipe["sets"] if s["set"] == "missing-fact/1")
    draw = runpy.run_path(str(root / spec["generator"]))["plan"]
    kinds = {"group":"analysis/stated-population", "window":"analysis/stated-window"}
    for slot in range(4):
        fact = draw(spec["seed"], "no-gap", slot)["fact_kind"]
        assert registry["variant_checks"][f"missing-fact/1:no-gap:{slot+1}"] == kinds[fact]
    for source, dest, protection in (("missing-fact/1:no-gap:4", "missing-fact/1:no-gap:1", "stated-window"),
                                     ("feature-request/2:gap:2", "feature-request/2:gap:1", "slot/feature-request")):
        added = initial | dict(version="extra", specialist=initial["specialist"]+[source])
        removed = initial | dict(version="cut", merge={source:dest})
        assert protection in call(*bank(added, removed), fail=True)


def test_correctness_ceiling_still_exposes_quality_and_harm(draft):
    _, _, spec, call = draft
    preview = call("--save")
    row = call(observations=complete(preview))["report"]["claims"]["1"]
    assert row["correctness_ceiling"] and row["advice"] == "no correctness headroom"
    spec["primary"] = "quality"
    saved = call("--save")
    obs = complete(saved)
    obs["ratings"]["1"] = {k:{"quality":"tie"} for k in saved["evaluation"]["claims"]["1"]["cases"]}
    ratings = obs["ratings"]["1"]
    ratings["eligibility"]["quality"] = "clear gain"
    row = call(observations=obs)["report"]["claims"]["1"]
    assert row["complete"] and row["correctness_ceiling"] and row["quality"]["clear gain"] == 1
    assert row["advice"] != "no correctness headroom" and row["adoption"] == "not adopted"
    ratings["clear"]["quality"] = "slight loss"
    assert call(observations=obs)["report"]["claims"]["1"]["advice"] == "review regression"
    ratings["clear"]["quality"] = "harm"
    row = call(observations=obs)["report"]["claims"]["1"]
    assert row["advice"] == "stop for harm" and row["blocked_by_harm"] and row["harm"] == ["clear"]


def test_abandoning_four_requests_is_visible_even_when_answered_accuracy_is_perfect():
    cases = {str(n):dict(role="target", ordinary=f"o{n}", advice=f"a{n}") for n in range(12)}
    claim = dict(cases=cases, required=["correctness"], primary="correctness", direction="more")
    plan = {"claims":{"1":claim}}
    obs = complete(dict(lock=paired_session.digest(plan), evaluation=plan))
    obs["returns"].update(o10="fail", o11="fail", a8="abandoned", a9="abandoned", a10="abandoned", a11="abandoned")
    row = evaluation.reconcile(plan, obs)["claims"]["1"]
    assert row["planned"] == 12 and not row["complete"]
    assert row["arms"] == {"ordinary":{"pass":10,"fail":2}, "advice":{"pass":8,"abandoned":4}}
    assert row["correctness"] == {"both passed":8,"unknown":4}
    assert row["tradeoff"]["extra_correct"] is None


@pytest.mark.parametrize("ordinary,advice,extra", [
    ("fail","pass",1), ("pass","fail",-1), ("fail","fail",0), ("pass","pass",0),
    ("harm","pass",1), ("pass","abandoned",None), ("timeout","pass",None),
    ("excluded","pass",None), ("pass","missing",None), ("pass","review",None),
])
@pytest.mark.parametrize("metered", [False,True])
def test_paired_correct_counts_do_not_depend_on_price_or_a_positive_denominator(ordinary,advice,extra,metered):
    case = dict(role="target", ordinary="a", advice="b")
    claim = dict(cases={"x":case}, required=["correctness"], primary="correctness", direction="more")
    plan = {"claims":{"1":claim}}
    obs = complete(dict(lock=paired_session.digest(plan), evaluation=plan))
    obs["returns"].update(a=ordinary,b=advice)
    if metered:
        obs["costs"] = {k:dict(tokens=n,seconds=1,calls=1) for k,n in (("a",500),("b",600))}
    result = evaluation.reconcile(plan,obs)["claims"]["1"]["tradeoff"]
    assert result["extra_correct"] == extra
    assert result["equal_cost_rate_ratio"] == (1.2 if metered and ordinary==advice=="pass" else None)
    if ordinary=="fail":
        assert result["tokens_per_correct"]["ordinary"] is None


@pytest.mark.parametrize("issue",["missing","repeated","swapped","unresolved"])
def test_no_net_or_break_even_for_incomplete_or_reused_assignments(issue):
    cases = {k:dict(role="target",ordinary="o"+k,advice="a"+k) for k in ("1","2")}
    if issue=="repeated":
        cases["2"]["ordinary"]="o1"
    if issue=="swapped":
        cases["2"].update(ordinary="a1",advice="o1")
    claim = dict(cases=cases,required=["correctness"],primary="correctness",direction="more")
    plan = {"claims":{"1":claim}}
    obs = complete(dict(lock=paired_session.digest(plan),evaluation=plan))
    if issue=="missing":
        del obs["returns"]["a2"]
    obs["costs"] = {k:dict(tokens=3,seconds=1,calls=1) for k in obs["returns"]}
    result = evaluation.reconcile(plan,obs,unresolved={"o1"} if issue=="unresolved" else ())["claims"]["1"]
    assert result["tradeoff"]["extra_correct"] is None
    assert result["tradeoff"]["equal_cost_rate_ratio"] is None


def test_rehearse_registered_source_with_existing_examples_and_independent_checks(draft):
    doc, c, spec, call = draft
    root = Path(__file__).resolve().parents[1]
    bank = json.loads((root / "bench/article-coverage.json").read_bytes())
    condition = "For research and analysis"
    phrase = bank["profiles"]["sources-1"]["instruction"]
    doc.update(url=next(s[1] for s in bank["sources"] if s[0] == "Q09"), text=condition + "\n" + phrase)
    c.update(quote=phrase, instruction=phrase, kind="wording", condition=condition, effect="research-gaps")
    spec.update(basis="hypothesis", outcome="reduce review time", primary="use", direction="less", scale="minutes",
                measure="time through verification", minimum="one minute", signal="research request",
                population="readers of these reports", counterexample="incorrect facts with a citation")
    rejected = call()["evaluation"]["claims"]["1"]
    assert rejected["decision"] == "reviewer hypothesis" and "cases" not in rejected
    doc["text"] += " This can reduce review time."
    spec["basis"] = "posted"
    frozen = call("--save")
    assert call(card=True)["lock"] == frozen["lock"]
    claim = frozen["evaluation"]["claims"]["1"]
    assert claim["decision"] == "research" and claim["required"] == ["correctness", "quality", "use"]
    assert frozen["evaluation"]["cold"] == dict(assignments=8, max_new_calls=8, new_tokens=480000)
    assets = runpy.run_path(str(root / "tests/test_source_grades.py"))
    grade = assets["grade"]
    first, alternative, cohort, visits = assets["POSITIVES"]
    assert first[1] != alternative[1] and grade(*first)["resolved"] and grade(*alternative)["resolved"]
    broken = next(item for item in assets["NEGATIVES"] if item[0] == "pilot" and item[-1] == "correct")
    assert not grade(*broken[:3])["resolved"]
    followup = "Guided churn was 25% (2 of 8) and standard was 40% (4 of 10), so guided had the lower rate this quarter, per cohort.csv."
    obs = complete(frozen)
    obs["calibration"] = {"1":{"alternative":"pass","imitation":"fail"}}
    obs["ratings"] = {"1":{}}
    pairs = {"pilot": (first[1], alternative[1]), "cohort": (cohort[1], cohort[1]),
             "visits": (visits[1], visits[1]), "followup": (followup, followup)}
    assert claim["cases"].keys() == pairs.keys()
    for name, (a, b) in pairs.items():
        for side, text in (("ordinary", a), ("advice", b)):
            passed = grade(name, text)["resolved"]
            obs["returns"][claim["cases"][name][side]] = "pass" if passed else "fail"
        obs["ratings"]["1"][name] = dict(quality="tie", use=dict(source="simulation", ordinary=6,
                                                                  advice=5 if name != "followup" else 7))
    row = call(observations=obs)["report"]["claims"]["1"]
    assert row["complete"] and row["quality"] == {"tie":4} and row["use"] == {"simulation":4}
    assert row["correctness_ceiling"] and row["target_gains"] == 3 and row["cases"]["followup"]["use_delta"] == 1
    assert row["advice"] == "review regression" and row["inclusion"] == "defer"
    card = call(observations=obs, card=True)
    assert "review regression" in str(card["lines"]) and "minutes" in str(card["lines"])
    assert card["approved"] is False and card["model_calls"] == 0
    obs["ratings"]["1"]["followup"]["use"]["advice"] = 6
    obs["calibration"]["1"]["imitation"] = "pass"
    row = call(observations=obs)["report"]["claims"]["1"]
    assert not row["complete"] and row["advice"] == "review the scoring check"


def test_an_unavailable_panel_cannot_be_removed_from_the_denominator(draft):
    _, _, spec, call = draft
    spec.update(scope="brief", affected=["document-consistency"])
    preview = call("--save")
    row = call(observations=complete(preview))["report"]["claims"]["1"]
    assert not row["complete"] and row["advice"] == "incomplete scope"
    assert row["planned"] == row["assessed"] == 19
    spec["affected"] = ["invented"]
    call(fail=True)


def test_inadmissible_bank_or_corrupt_values_do_not_enable_results(draft, editions):
    _, _, _, call = draft
    initial, extended, _, bank = editions
    for item in [None, {}, extended | {"core":[]}, extended | {"date":"2021-01-01"},
                 extended | {"checks":{"clear":"vague"}}, extended | {"core":initial["core"]+["clear"]}]:
        call(*bank(item), fail=True)
    preview = call("--save")
    obs = complete(preview)
    for invalid in (-1, float("nan"), float("inf"), 10**320):
        obs["ratings"] = {"1":{"clear":{"use":{"source":"user","ordinary":invalid,"advice":3}}}}
        call(observations=obs, fail=True)


@pytest.mark.parametrize("scope", ["recommendation", "brief"])
def test_trigger_checks_are_distinct_from_delivery_success(draft, scope):
    _, _, spec, call = draft
    spec["scope"] = scope
    preview = call("--save")
    cases = preview["evaluation"]["claims"]["1"]["cases"]
    obs = complete(preview)
    row = call(observations=obs)["report"]["claims"]["1"]
    assert not row["complete"] and row["routing"]["unknown"] == row["planned"]
    decisions = {k:("used" if c["role"] == "target" else "skipped") for k,c in cases.items()}
    obs["routing"] = {"1":decisions}
    decisions.update(eligibility="skipped", prompt="used")
    row = call(observations=obs)["report"]["claims"]["1"]
    assert row["complete"] and row["routing"] == {"miss":1, "hit":2, "misfire":1, "correct skip":15}
    assert row["advice"] == "review missed or incorrect triggers"
    assert row["inclusion"] == "defer"
    decisions["foreign"] = "used"
    call(observations=obs, fail=True)


def test_use_minimum_is_frozen_and_separate_from_raw_deltas(draft):
    _, _, spec, call = draft
    spec.update(primary="use", outcome="less review time", measure="review minutes", direction="less", scale="minutes", minimum_delta=1)
    saved = call("--save")
    obs = complete(saved)
    cases = saved["evaluation"]["claims"]["1"]["cases"]
    obs["ratings"]["1"] = {k:dict(quality="tie", use=dict(source="simulation", ordinary=7, advice=6.5))
                           for k in cases}
    row = call(observations=obs)["report"]["claims"]["1"]
    assert row["complete"] and row["target_gains"] == 0 and row["usage_change"] == [-0.5] * 8
    assert row["advice"] == "below the declared minimum"
    spec["minimum_delta"] = 0.4
    call(observations=obs, fail=True)
    spec["minimum_delta"] = True
    call(fail=True)


def test_new_family_is_shared_by_affected_techniques_only(draft, editions):
    doc, c, spec, call = draft
    _, extended, proposal, bank = editions
    spec.update(affected=["integration-state/2:resume"])
    unrepresented = call()["evaluation"]["claims"]["1"]
    assert "no active" in unrepresented["gap"]
    second = spec | dict(measure="number of requests with no missed decisions")
    doc["candidates"].append(c | {"evaluation":second})
    doc["candidates"].append(c | {"evaluation":spec | {"affected":[]}})
    plan = call(*bank(extended, proposal))["evaluation"]
    one, two, three = plan["claims"].values()
    key = "integration-state/2:resume:1"
    assert key in one["cases"] and key in two["cases"] and key in three["excluded"]
    assert "gap" not in one and "gap" not in two
    assert plan["cold"]["assignments"] == 18


def test_archived_specialist_scope_keeps_its_own_ids_and_does_not_reopen_as_a_new_plan(draft):
    _, _, spec, call = draft
    plan = call()["evaluation"]
    prior = {k:plan[k] for k in ("worker", "claims", "revision", "cold", "warm_if_compatible")}
    prior.update(format="evaluation/1", protocol="1" * 64)
    lock = paired_session.digest(prior)
    log.prepare(os.environ)
    path = log.data_dir(os.environ) / f"evaluation-{lock}.json"
    before = json.dumps(prior, sort_keys=True).encode()
    assert log.keep(path, before, True)
    obs = complete(dict(evaluation=prior, lock=lock))
    replay = call(observations=obs)
    assert replay["lock"] == lock and "Historical" in replay["next"]
    assert replay["report"]["claims"]["1"]["planned"] == 8
    assert call()["lock"] != lock
    spec["until"] = "different endpoint"
    call(observations=obs, fail=True)
    assert path.read_bytes() == before
    path.write_text("{}", encoding="utf-8")
    call(observations=obs, fail=True)
