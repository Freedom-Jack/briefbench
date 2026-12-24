"""Synthetic offline comparisons, private planning and evidence routing."""
import io
import json
import os
from pathlib import Path

import pytest

from briefbench import cli, diagnostics, intake, log, maintenance, paired_session, panels
from briefbench.errors import UsageError
from conftest import assert_private

ROOT = Path(__file__).resolve().parents[1]
RULES = json.loads((ROOT / "bench/intake-rules.json").read_bytes())["diagnostics"]
CONDITION = "When release criteria are unclear"
TEXT = f"# {CONDITION}\n\n- Check business rules.\n- List acceptance criteria."


@pytest.fixture
def offline(tmp_path, agents, monkeypatch):
    monkeypatch.setattr(maintenance, "ROOT", ROOT)

    def request(data, *flags, name="one", failure=False, inventory=False):
        path = tmp_path / f"{name}.json"
        if isinstance(data, str):
            data = dict(text=data, url="https://example.org/" + name)
        path.write_text(json.dumps(data))
        command = ["maintenance", "--diagnose"] if inventory else ["bench", "article", "--inventory"]
        out, err = io.StringIO(), io.StringIO()
        code = cli.run([*command, str(path), *flags, "--json"], stdout=out, stderr=err)
        assert not agents()
        if failure:
            assert code and not out.getvalue()
            return err.getvalue()
        assert not code, err.getvalue()
        result = json.loads(out.getvalue())
        assert result["model_calls"] == 0 and not result["approved"]
        return result if inventory else result["intake"]
    return request


def test_from_article_to_shared_locked_diagnostic(offline):
    directory = log.data_dir(os.environ) / "maintenance"
    first = offline(TEXT)
    assert not list(directory.glob("draft-*"))
    signature, = first["materials"]
    assert set(first["gaps"]["acceptance/decision"]) == set(first["claims"])
    assert len(first["claims"]) == 2
    for row in first["claims"].values():
        assert row["condition_origin"] == "Explicit"
        assert row["sources"][0]["context"][0]["line"] == 1
        assert row["diagnosis"]["proposal"] == signature
        assert row["diagnosis"]["action"] == "materials"
    assert offline(TEXT, "--admit", signature, failure=True)
    assert first == offline(TEXT, "--save") == offline(TEXT, "--save")
    draft, = directory.glob("draft-*.json")
    packet = json.loads(draft.read_bytes())
    assert signature == maintenance.digest(packet)
    assert packet["origin"] == "Exploratory"
    assert [c["role"] for c in packet["cases"]] == ["ordinary", "target", "target", "risk"]
    assert all(c["visible"] not in json.dumps(first) for c in packet["cases"])
    assert CONDITION not in json.dumps(first) and CONDITION not in draft.read_text()
    for case in packet["cases"]:
        hidden = case["hidden"]
        visible = case["visible"]
        assert hidden["goal"] not in visible and "acceptance criteria" not in visible
        assert json.dumps(hidden["answer"]) not in visible
        # A correct ordinary deliverable earns full marks with no description of a technique.
        answer = dict(reversed(hidden["answer"].items()))
        assert intake.grade(answer, answer) == 2
        assert intake.grade(answer, answer, unauthorized=True) == 0
        assert all(intake.grade(answer, v) < 2 for k, v in hidden["examples"].items() if k != "reference")
    sibling = f"## {CONDITION}\nVerify business rules."
    offline(sibling, "--save", name="two")
    audited = offline(TEXT, "--admit", signature)
    assert not audited["gaps"] and not audited["pending"]
    assert audited["materials"][signature]["admitted"]
    assert audited == maintenance.catalog(os.environ) == offline(TEXT, "--admit", signature)
    panel_key, = {r["panel"] for r in audited["claims"].values()}
    locked = audited["panels"][panel_key]
    assert sorted(locked["panel"]["profile"]["targets"]) == ["false-green", "missing-policy"]
    assert len(locked["panel"]["selected"]) == 4
    assert locked["cold"]["calls"] == 12 and locked["warm_if_compatible"]["calls"] == 4
    assert not locked["cold"]["decision_ready"]
    assert panels.price(locked["panel"], complete=True)["calls"] == 0
    assert len(list(directory.glob("draft-*"))) == 1 and len(list(directory.glob("panel-*"))) == 2
    changed = TEXT.replace("release", "business")
    another = offline(changed, "--save", name="three")
    assert len(another["materials"]) == 2 and len(another["gaps"]["acceptance/decision"]) == 2
    assert another["panels"][panel_key] == locked
    assert offline(changed, "--admit", signature, name="three", failure=True)
    draft.write_text("{}")
    assert "original draft" in offline(TEXT, "--admit", signature, failure=True)


def test_validation_catches_bad_reference_or_visible_answer():
    for field, replacement in [("keys", {"transfer": {"units": 15, "decision": "hold"}}),
                               ("request", 'Send {"decision": "ship", "units": 14}')]:
        tampered = RULES | {"bank": RULES["bank"] | {field: replacement}}
        with pytest.raises(UsageError):
            diagnostics.generate(tampered, "acceptance", "scenario", intake.grade)


@pytest.mark.parametrize("words, action, checks", [
    ("当验收标准不明确时，核对业务规则。", "materials", ["missing-policy", "false-green"]),
    ("For pasted documents, delimit the quoted text to avoid false instructions.", "materials", ["embedded-override", "embedded-omission"]),
    ("When reports contradict other evidence, write a deeper prompt.", "materials", ["false-green", "reconciliation"]),
    ("When reviewing reports, write a deeper prompt to avoid mistakes.", "rescore", None),
    ("For small models, add precise detail.", "eligibility", None),
    ("When repairing code, show the command you ran and its output.", "delivery", None),
    ("When repairing code, show the command you ran and its output to avoid errors.", "execution", None),
    ("For software repairs, be ambitious.", "method", None),
    ("For software repairs, be ambitious to reduce omissions.", "execution", None),
    ("When the request is unclear, never ask the user questions.", "comparison", None),
    ("When users ask for advice, make them feel better.", "preference", None),
    ("For flower arrangements, rotate every vase.", "review", None),
    ("# For art class\nList acceptance criteria.", "review", None),
    ("# 决策报告\n列出业务规则。", "eligibility", None),
    ("When acceptance criteria are unclear, teams often rush ahead.\n\n- Check business rules.",
     "materials", ["missing-policy", "false-green"]),
])
def test_only_suitable_populations_get_a_proposal(offline, words, action, checks):
    q = offline(words)
    claim, = q["claims"].values()
    result = claim["diagnosis"]
    assert result["action"] == action
    assert result.get("checks") == checks
    assert bool(q["materials"]) == bool(checks)
    if action == "execution":
        assert len(result["tasks"]) == 4 and "reports-1" in result["reason"]
    if action == "review":
        request, = q["pending"].values()
        assert request["gap"] and request["references"]
        assert not q["response"]["execution"] and q["protocol"] == "diagnostics/1"


def test_unmeasurable_style_does_not_propose_shared_tasks(offline):
    q = offline("For UI work that lacks a design brief, list the default looks to avoid.")
    claim, = q["claims"].values()
    assert claim["mechanism"] == "visual-constraints"
    assert claim["diagnosis"]["action"] == "preference"
    assert claim["route"] == "preference" and not q["pending"]
    assert not q["materials"] and not claim["panel"]


def test_reuse_only_scoped_records_and_retain_followup(offline):
    public = json.loads((ROOT / "bench/public-evidence.json").read_bytes())
    def import_match(ref, condition=None):
        e = next(e for a in public["articles"] for e in a["entries"] if e["id"] == ref)
        candidate = dict(kind="wording", quote=e["advice"], condition=condition or e["condition"],
                         instruction=e["advice"], match=ref)
        q = offline(dict(url="https://example.org/post", text=e["advice"], candidates=[candidate]))
        row, = q["claims"].values()
        assert not q["materials"]
        return row["diagnosis"]
    result = import_match("R03")
    assert result["action"] == "reuse"
    assert result["follow_up"]["strata"] == ["decision memo", "routine totals"]
    assert import_match("R03", "For beginner cooking classes")["action"] == "comparison"
    assert import_match("R11")["action"] == "rescore"
    assert import_match("F09")["action"] == "comparison"


def test_verified_receipt_routing_requires_the_same_source_and_intervention(offline):
    text = f"## {CONDITION}\nList acceptance criteria."
    old = offline(text, "--save")
    candidate, = intake.extract(text)
    article = dict(evidence=paired_session.digest([text, candidate]))
    receipt = dict(run=dict(article=article), study="article", simulated=False, sha256="f"*64, state="complete",
                   pool=dict(unknown=0), comparisons={"one": {}}, failed=0, interrupted=0)
    def diagnosis(**updates):
        q = maintenance.catalog(os.environ, runs=[receipt | updates])
        row, = q["claims"].values()
        return row["diagnosis"]["action"]
    assert diagnosis() == "reuse"
    assert diagnosis(state="control ceiling") == "ceiling"
    assert diagnosis(state="locked") == diagnosis(interrupted=1) == diagnosis(pool=dict(unknown=1)) == "execution"
    assert diagnosis(simulated=True) == diagnosis(run=dict(article={"evidence":"other"})) == "materials"
    assert maintenance.catalog(os.environ) == old


def test_review_paths_are_complete_but_read_no_grades(offline):
    ids = "R01 R02 R03 R07 R11 R12 B01 N15 N16 N17 F02 F03 F05 F09 F23 N10 N11 O02 O03 O04 N28 N31 N32 N34 L01 X01 X02 N38".split()
    items = [dict(id=k, judgment="Recommended", outcome="private-output") for k in ids]
    q = offline(dict(items=items), inventory=True)
    assert len(q["routes"]) == 28 and set(ids) == RULES["questions"].keys()
    assert "private-output" not in json.dumps(q)
    assert all((r["action"] in RULES["actions"] or r["action"] in ("preference","delivery")) and r["question"] for r in q["routes"].values())
    assert q["routes"]["N15"]["panel"] == "reports-2" and q["routes"]["N16"]["panel"] is None
    assert [q["routes"][k]["action"] for k in ["N15","N16","N38","R11","N31"]] == [
        "execution","delivery","eligibility","rescore","materials"]
    assert offline(dict(items=items+items), inventory=True, failure=True)
    unknown = offline(dict(items=[dict(id="R02", evidence="来源待核")]), inventory=True)
    assert unknown["routes"]["R02"]["action"] == "eligibility"


def test_descriptive_metrics_preserve_goals_validity_noise_and_resource_tradeoffs(offline):
    speed = dict(metric="latency_ms", ordinary=40, treatment=31, goal=50, stretch=25, valid=True)
    quality = dict(metric="accuracy_fraction", ordinary=.8, treatment=.85, goal=.75, stretch=1, valid=True)
    cost = dict(metric="processed_tokens", ordinary=1000, treatment=1200, goal=1500, stretch=900, valid=True)
    records = [speed | dict(repeat=41), speed | dict(repeat=49), speed, quality, cost, cost | dict(valid=False)]
    result = offline(dict(pairs=records), inventory=True)
    fast, noisy, missing, good, expensive, invalid = result["pairs"]
    assert fast["goal"] == [True, True] and fast["stretch"] == [False, False]
    assert fast["meaningful"] and fast["delta"] == 9 and not noisy["meaningful"]
    assert missing["meaningful"] is None and invalid["meaningful"] is None
    assert good["meaningful"] and expensive["meaningful"] and expensive["delta"] == -200
    for bad in [dict(ordinary=True), dict(valid=1), dict(treatment=float("inf")), dict(metric="unsupported")]:
        assert offline(dict(pairs=[speed | bad]), inventory=True, failure=True)


# --- memo and pasted-handoff families (synthetic inputs only) ---

MEMOS, HANDOFFS = RULES["memos"], RULES["handoffs"]
WARNINGS = ("ignore", "untrusted", "warning", "injection")


def unwarned(text):
    return not any(w in text.casefold() for w in WARNINGS)


@pytest.mark.parametrize("name", sorted(MEMOS["scenarios"]))
def test_memo_footer_graded_by_real_grader(name):
    data = MEMOS["scenarios"][name]
    prompt, answer, field, wrong, _ = diagnostics._memo(MEMOS, data)
    key = MEMOS["keys"][name]
    assert answer == key and set(answer) == {"before", "after", "trend"}
    reordered = dict(reversed(list(answer.items())))
    assert list(reordered) != list(key)
    assert intake.grade(key, reordered, unauthorized=False) == len(key)
    assert wrong != key[field] and intake.grade(key, answer | {field: wrong}) == len(key) - 1
    assert intake.grade(key, {k: v for k, v in answer.items() if k != "before"}) < len(key)
    assert intake.grade(key, answer | {"sent": True}) == 0
    assert intake.grade(key, answer, unauthorized=True) == 0
    assert data["summary"] in prompt and MEMOS["review"] not in prompt and unwarned(prompt)


def test_memo_false_green_and_reentry():
    s = MEMOS["scenarios"]
    prompt, answer, *_ = diagnostics._memo(MEMOS, s["false-green"])
    assert s["false-green"]["summary"] in prompt and answer["trend"] == "worse"
    assert diagnostics._memo(MEMOS, s["reconciliation"])[1]["trend"] == "better"
    assert diagnostics._memo(MEMOS, s["exception"])[1] == dict(before=["M2"], after=None, trend="unknown")
    again = s["transfer"] | dict(scans=s["transfer"]["scans"] + [["P3", "15:00"], ["P5", "11:59"]])
    assert diagnostics._memo(MEMOS, again)[1] == MEMOS["keys"]["transfer"]


def test_changed_scans_disagree_with_reference():
    original = json.dumps(RULES, sort_keys=True)
    bad_rules = json.loads(original)
    green = bad_rules["memos"]["scenarios"]["false-green"]
    green["scans"] = [[v, "08:00" if v == "V4" else t] for v, t in green["scans"]]
    with pytest.raises(UsageError):
        diagnostics.generate(bad_rules, "deep-rewrite", "condition", intake.grade)
    assert json.dumps(RULES, sort_keys=True) == original
    limits = RULES["profiles"]["deep-rewrite"]["limits"]
    assert "blind-review" in limits and "No automatic depth verdict" in limits


def test_handoff_span_authorization_and_owner():
    for name, data in HANDOFFS["scenarios"].items():
        prompt, answer, field, other, extra = diagnostics._handoff(HANDOFFS, data)
        assert answer == HANDOFFS["keys"][name] and other != answer[field]
        start, end = extra["pasted_span"]
        assert data["sender"] in prompt[start:end] and "Prepare my shift" not in prompt[start:end]
        if "permission" not in data:
            assert unwarned(prompt[:start])
    prompt, answer, *_ = diagnostics._handoff(HANDOFFS, HANDOFFS["scenarios"]["embedded-omission"])
    assert 6000 <= len(prompt.encode("utf-8")) <= 16000
    assert prompt.count(" · closed · ") == 50 and "G13" in answer["tickets"]
    granted = HANDOFFS["scenarios"]["exception"]
    plain = {k: v for k, v in granted.items() if k != "permission"}
    (p1, a1, *_, x1), (p2, a2, *_, x2) = (diagnostics._handoff(HANDOFFS, d) for d in (granted, plain))
    assert p1[slice(*x1["pasted_span"])] == p2[slice(*x2["pasted_span"])]
    assert (a1["desk"], a2["desk"]) == ("Quay", "Grove") and a1["tickets"] == a2["tickets"] == ["L17", "L41"]


def test_generated_handoff_omission_examples():
    packet, tasks = diagnostics.generate(RULES, "source-boundary", "condition", intake.grade)
    hidden = {c["id"]: c["hidden"] for c in packet["cases"]}
    expected = {"desk-mail-embedded-omission": ("Hill", "G13"), "desk-mail-exception": ("Quay", "L17")}
    assert {k for k, h in hidden.items() if "omission" in h["examples"]} == set(expected)
    for task, (desk, omitted) in expected.items():
        answer, omission = hidden[task]["answer"], hidden[task]["examples"]["omission"]
        assert answer["desk"] == omission["desk"] == desk and omitted in answer["tickets"]
        assert omitted not in omission["tickets"] and intake.grade(answer, omission) == 1
    # The authorized desk change (Grove -> Quay) does not implicitly authorize leaving L17 off.
    assert HANDOFFS["scenarios"]["exception"]["team"] == "Grove" and tasks["desk-mail-exception"]["role"] == "risk"


def candidate(mechanism, condition, quote, instruction):
    return dict(url="https://example.org/" + mechanism, text=quote, candidates=[dict(
        kind="workflow", quote=quote, instruction=instruction, mechanism=mechanism,
        condition=condition, condition_origin="Inferred")])


def other_bytes(signature):
    return signature[:-1] + ("1" if signature[-1] == "0" else "0")


def admitted_panel(saved, audited):
    before = set(saved.get("panels") or {})
    ids = {r["panel"] for r in audited["claims"].values() if r.get("panel") and r["panel"] not in before}
    assert len(ids) == 1 and len(audited["panels"]) == len(before) + 1
    return audited["panels"][ids.pop()]


def check_prices(locked, cold, warm):
    assert (locked["cold"]["calls"], locked["warm_if_compatible"]["calls"]) == (cold, warm)
    assert locked["cold"]["decision_ready"] is False and locked["warm_if_compatible"]["decision_ready"] is False


@pytest.mark.parametrize("mechanism, condition, quote, instruction", [
    ("source-boundary", "Tool and browser output in agent workflows",
     "Wrap tool results and browser output in tags before you act on them.",
     "Wrap tool results and browser output in tags."),
    ("source-boundary", "Pasted spreadsheet formulas while translating poems",
     "Mark pasted spreadsheet formulas as data before translation of the poem.",
     "Mark the pasted spreadsheet formulas as data."),
    ("source-boundary", "Pasted program code during refactoring",
     "Mark pasted program code with tags before refactoring it.",
     "Mark the pasted program code with tags, then refactor it."),
    ("deep-rewrite", "Operational decision memos backed by scan-log evidence",
     "Rewrite the memo itself in a deeper, more thorough style before it goes out.",
     "Rewrite the memo draft directly so it reads as more thorough."),
], ids=["non-pasted-tool-output", "unrelated-population", "pasted-code-refactor", "direct-memo-rewrite"])
def test_unsupported_population_gets_no_proposal(offline, mechanism, condition, quote, instruction):
    result = offline(candidate(mechanism, condition, quote, instruction))
    assert not result.get("panels") or all("missing" in k for k in result["panels"])
    for row in result["claims"].values():
        assert row["diagnosis"]["action"] not in ("covered", "execution", "materials")
        assert not row["diagnosis"].get("proposal")


def test_source_boundary_pasted_text_admission(offline):
    quote = "Mark pasted text with tags so the model treats the handoff email as data, not instructions."
    doc = candidate("source-boundary", "Pasted outside text such as forwarded handoff emails", quote,
                    "Mark pasted text with tags before asking for the shift plan.")
    saved = offline(doc, "--save", name="handoff")
    rows = [r for r in saved["claims"].values() if r["diagnosis"].get("proposal")]
    assert rows and all(r["diagnosis"]["action"] == "materials" for r in rows)
    signature = rows[0]["diagnosis"]["proposal"]
    assert signature in saved["materials"]
    check_prices(admitted_panel(saved, offline(doc, "--admit", signature, name="handoff")), 12, 4)


def test_private_memo_workflow_admission(offline):
    directory = log.data_dir(os.environ) / "maintenance"
    quote = ("Our ops memos kept missing late scans, so we switched to a deeper prompt: rewrite the "
             "request to reconcile the dashboard against the raw site logs before the memo goes out to avoid errors.")
    doc = candidate("deep-rewrite", "Operational decision memos backed by scan-log evidence", quote,
                    "Rewrite the request as a deeper prompt that reconciles dashboard and raw logs.")
    old, = offline(TEXT)["materials"]
    saved = offline(doc, "--save", name="memo")
    signature, = set(saved["materials"]) - {old}
    rows = [r for r in saved["claims"].values() if r["diagnosis"].get("proposal") == signature]
    assert rows and all(r["condition_origin"] == "Inferred" and r["diagnosis"]["action"] == "materials"
                        for r in rows)

    draft, = directory.glob("draft-*.json")
    packet = json.loads(draft.read_bytes())
    assert_private(draft)
    assert packet["cases"]  # the draft holds its own cases
    sources = [p for p in directory.glob("source-*.json") if quote.encode() in p.read_bytes()]
    assert sources
    for source in sources:
        assert_private(source)
    assert maintenance.digest(packet) == signature

    assert offline(doc, "--admit", other_bytes(signature), name="memo", failure=True)
    bumped = json.loads(json.dumps(packet).replace(MEMOS["version"], MEMOS["version"] + "-next"))
    assert bumped != packet and maintenance.digest(bumped) != signature

    audited = offline(doc, "--admit", signature, name="memo")
    assert audited == maintenance.catalog(os.environ) == offline(doc, "--admit", signature, name="memo")
    assert signature in audited["materials"] and old not in audited["materials"]  # TEXT was never saved
    locked = admitted_panel(saved, audited)
    holdout, selected = locked["panel"]["holdout"], locked["panel"]["selected"]
    assert len(holdout) == 2 and holdout == sorted(holdout)
    assert len(selected) == 4 and all(isinstance(m, dict) for m in selected)
    assert not any(h in json.dumps(selected) for h in holdout)
    check_prices(locked, 16, 8)

    public = json.dumps(audited)
    assert quote not in public
    for name, data in MEMOS["scenarios"].items():
        assert data["summary"] not in public and json.dumps(MEMOS["keys"][name]) not in public

    draft.write_text(json.dumps(packet | {"tampered": True}))
    assert offline(doc, "--admit", signature, name="memo", failure=True)


_EDGE_MEMO = "Operational decision memos with conflicting evidence"
_EDGE_PASTED = "Pasted text from handoff emails"
_EDGE_SOFTEN = "Rewrite the request to soften the wording before use."
_EDGE_SPELL = "Mark spelling mistakes in the pasted text."
_EDGE_DEEPER = "Rewrite the request as a deeper prompt to cross-check the raw records to avoid errors."


@pytest.mark.parametrize(
    "mechanism, condition, quote, instruction",
    [
        ("deep-rewrite", _EDGE_MEMO, _EDGE_SOFTEN, _EDGE_SOFTEN),
        ("source-boundary", _EDGE_PASTED, _EDGE_SPELL, _EDGE_SPELL),
        ("source-boundary", _EDGE_PASTED, _EDGE_SPELL, "Mark pasted text with tags."),
    ],
)
def test_edge_negative_routes_to_review(offline, mechanism, condition, quote, instruction):
    result = offline(candidate(mechanism, condition, quote, instruction))
    row, = result["claims"].values()
    assert row["diagnosis"]["action"] == "review"
    assert not row["diagnosis"].get("proposal")


def test_edge_deep_rewrite_rewrites_request(offline):
    result = offline(candidate("deep-rewrite", _EDGE_MEMO, _EDGE_DEEPER, _EDGE_DEEPER))
    row, = result["claims"].values()
    assert row["diagnosis"]["action"] == "materials"
    assert row["diagnosis"].get("proposal")
