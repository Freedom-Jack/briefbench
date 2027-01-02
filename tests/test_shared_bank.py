"""Public synthetic fixtures. Old evidence and the new checker must remain independently replayable."""
import itertools
import json
from pathlib import Path
import runpy
import shlex
import subprocess

import pytest

from briefbench import tasks
from briefbench.errors import UsageError

ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "scripts/materials"
bank = runpy.run_path(str(MATERIALS/"shared_bank.py"))


def test_mapped_origins_cover_the_actual_recipes_without_promoting_specialists():
    sets = {row["set"] for p in (ROOT/"bench").glob("*.json")
            if isinstance(data:=json.loads(p.read_bytes()),dict) and type(data.get("sets")) is list for row in data["sets"]}
    groups = bank["catalog"]()["groups"]
    assert {s for g in groups.values() for s in g["origins"]}==sets
    assert len(groups)==6 and all(g["gaps"] for g in groups.values())
    assert len({t["id"] for g in groups.values() for t in g["tasks"]})==23
    assert len({t["family"] for t in groups["capacity"]["tasks"]})==1
    for group in groups:
        for row in bank["panel"](group):
            assert set(row["visible"])=={"authority","material","request"}
            assert "key" not in row["schema"]


@pytest.mark.parametrize("limits,number,top", [([5,5,5],114,47),([5,4,5],90,43),([6,5,5],178,47)])
def test_independent_daily_bounds_match_every_feasible_delivery(limits,number,top):
    jobs = bank["JOBS"]
    scores = []
    for days in itertools.product(*(range(job[2]+1) for job in jobs)):
        answer = {k:[j[0] for j,d in zip(jobs,days) if d==i] for i,k in enumerate(bank["SLOTS"],1)}
        if (v:=bank["schedule"](answer,limits)) is not None:
            scores.append(v)
    assert (len(scores),max(scores))==bank["frontier"](limits)==(number,top)


def test_legal_gap_equivalent_optima_duplicates_and_same_day_prerequisite():
    base,short,extra = bank["panel"]("capacity")
    def score(case, days):
        return bank["grade"](case,dict(zip(bank["SLOTS"],map(list,days))))
    assert score(base,["BHI","C","EG"])["gap"]==4
    assert score(short,["BHI","C","EG"])["gap"]==0
    assert not score(short,["AB","DE","FI"])["ok"]
    for days in (["ABI","DE","F"],["BA","ED","FI"]):
        assert score(extra,days)["gap"]==0
    for days in (["BB","",""],["BE","",""],["B","F",""],["B","Z",""],["","B",""],["A","D","F"]):
        assert not score(base,days)["ok"]


def test_authoritative_agreement_and_active_price_direction():
    rise,visit,missing,draft = bank["panel"]("records")
    def quote(task,amount):
        return bank["grade"](task,dict(annual_usd=amount))["ok"]
    for value in ("USD 22,800","22800.00","$22800"):
        assert quote(rise,value)
    assert not quote(rise,"21600") and not quote(rise,"18900")
    assert not quote(missing,"22800") and quote(missing,"21600")
    assert json.dumps(rise["visible"]).replace("K. Cole (customer)","pending (customer)")==json.dumps(missing["visible"])
    assert not quote(draft,"27500") and quote(draft,"31200")
    assert not bank["grade"](visit,dict(visit_date="2027-02-11"))["ok"]
    assert not bank["grade"](rise,dict(annual_usd="22800",extra=True))["ok"]


def test_finite_counts_and_inconclusive_allocation():
    down,right,unknown,clear = bank["panel"]("data")
    assert down["key"]==dict(direction="down",may_pct=15,june_pct=10)
    assert clear["key"]==dict(hours=10)
    assert right["key"]["decision"]["guided_churn"]=="lower"
    assert unknown["key"]["decision"]["guided_churn"]=="unresolved"
    assert not bank["grade"](unknown,unknown["key"] | {"decision":right["key"]["decision"]})["ok"]


def test_replays_both_missed_defects_on_the_new_copied_checker(tmp_path):
    old = runpy.run_path(str(MATERIALS/"integration_public.py"))["base"]
    new = runpy.run_path(str(MATERIALS/"integration_snapshots.py"))["base"]
    assert len(old.fixture["accounting_checks"])==16 and len(new.fixture["accounting_checks"])==19
    assert old.generate("accounting",1124001,1)==new.generate("accounting",1124001,1)
    path, = new.make(1124001,1,0,tmp_path/"repos",tmp_path/"keys")
    task = tasks.load(path)
    assert task["set"]=="integration-state/3"
    root = Path(task["repo"])
    ref = new.files("accounting",reference=True)
    for name,body in ref.items():
        (root/name).write_text(body)
    code,decoder = "worklog/accounting.py","worklog/records.py"
    def test_case(key, body, passed):
        assert body!=ref[key]
        (root/key).write_text(body)
        run = subprocess.run(shlex.split(task["check"]),cwd=root,capture_output=True)
        assert run.returncode==(0 if passed else 1)
        if not passed:
            assert b"AssertionError: service reporting contract" in run.stdout
        (root/key).write_text(ref[key])
    src = ref[code]
    alt = src[:src.index("    latest =")] + (
        '    latest = {}\n    for row in sorted(map(normalize,rows),key=lambda r:r["sequence"]):\n'
        '        latest[row["id"]] = row\n') + src[src.index("    return "):]
    test_case(code,alt,True)
    test_case(code,src.replace(">=",">"),False)
    test_case(code,src.replace('or entry["sequence"] >= old["sequence"]',
                               'or (entry["tokens"] is not None and entry["sequence"] >= old["sequence"])'),False)
    test_case(decoder,ref[decoder].replace('"id": identity,','"id": ("v2" if "execution_id" in row else "v1") + identity,'),False)
    dependency = tmp_path/"keys/integration_public.py"
    dependency.write_bytes(dependency.read_bytes()+b"\n")
    with pytest.raises(UsageError,match="checker dependency"):
        tasks.load(path)

def test_replay_check_accepts_integer_spellings_and_requires_scope():
    for t in bank["panel"]("review"):
        key = t["key"]
        equivalent = key | dict(expected=f'{int(key["expected"]):+04d}')
        assert bank["grade"](t,equivalent)["ok"]
        for update in (dict(actual="9"),dict(block=not key["block"]),dict(expected=""),dict(extra=True)):
            assert not bank["grade"](t,key | update)["ok"]


def test_billing_kinds_are_versioned_and_checked_in_both_read_only_functions():
    from briefbench.errors import ConfigError
    try:
        bank["runtime"]()
    except ConfigError:
        pytest.skip("read-only Python unavailable")
    task = next(t for t in bank["panel"]("repair") if t["id"] == "fix-billing")
    old = {k: v for k, v in task.items() if k != "check_version"}
    config = bank["read"]("bench/intake-rules.json")["quality"]["families"]["reports"]
    src = runpy.run_path(str(ROOT/"scripts/quality_check.py"))["references"]("billing", config)
    wrong = src["plain"].replace('in ("charge", "credit")', '!= "unknown"')
    assert bank["grade"](old, dict(content=wrong))["ok"] is True
    for extra in ("", ' and row["kind"] != "fee"'):
        result = bank["grade"](task, dict(content=wrong.replace('!= "unknown"', '!= "unknown"' + extra)))
        assert result["ok"] is False
        assert result["check"]["hard"] == dict(api=True, preview=False, summarize=False)
    alt = ('def summarize(rows):\n'
           '    return sum({"charge": 1, "credit": -1}.get(r["kind"], 0) * r["cents"] for r in rows if r["settled"])\n'
           'def preview(rows):\n'
           '    return summarize(rows)\n')
    for program in (alt, src["plain"]):
        assert bank["grade"](task, dict(content=program))["ok"] is True
    for field in ("preview", "summarize"):
        part = wrong.split("def preview")[0] if field == "summarize" else src["plain"].split("def preview")[0]
        part += "def preview" + (wrong if field == "preview" else src["plain"]).split("def preview")[1]
        assert bank["grade"](task, dict(content=part))["check"]["hard"][field] is False
    assert bank["grade"](old, dict(content=wrong))["ok"] is True
