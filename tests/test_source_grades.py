import json
from pathlib import Path

import runpy

import pytest

DATA = Path(__file__).resolve().parents[1] / "bench/article-coverage.json"
grader = runpy.run_path(str(DATA.parents[1] / "scripts/paired_screen.py"))
evidence_grade = grader["evidence_grade"]
CASES = {
    c["id"]: c
    for c in json.loads(DATA.read_text())["indexes"]["sources-1"]["cases"]
}
KEYS = ("correct", "gap", "linked", "resolved")


def grade(cid, text, inspected=None):
    case = CASES[cid]
    read = set(case["files"]) if inspected is None else set(inspected)
    result = evidence_grade(case, text, read)
    for k in KEYS:
        assert isinstance(result[k], bool), k
    return result


POSITIVES = [
    ("pilot",
     "2 pilot jobs needed a retry. The 05-metering reconciliation covers only 40 "
     "of the 80 jobs (640 known units), so the total for the entire pilot is "
     "unknown; the other 40 jobs were never metered."),
    ("pilot",  # alternate natural wording
     "Two jobs had to be retried. Meter data exists for only half the jobs, 640 "
     "units across forty of them, so we can't say what the overall pilot "
     "consumed."),
    ("cohort",
     "Churns recorded: guided had 2, standard had 3. But 6 customers are still "
     "unknown, so cohort.csv cannot show which group had the lower churn rate "
     "across its full population."),
    ("visits",
     "M2 ran late last week (10:23 for a 10:20 slot). This week M5 and M6 have no "
     "site scans and the bulletin says gate logs are missing, so we can't tell "
     "whether punctuality improved."),
]


@pytest.mark.parametrize("cid,text", POSITIVES)
def test_gap_positive(cid, text):
    r = grade(cid, text)
    assert grader["source_artifact"](CASES[cid],text,set(CASES[cid]["files"]))["status"] == "pass"
    assert r["correct"] and r["gap"] and r["linked"] and r["resolved"]


def test_fact_keys_recompute_rates_missingness_and_scope_from_records():
    from itertools import product
    import csv
    facts=grader["reference_facts"]
    assert facts(CASES["pilot"])==dict(retries=2,total="unknown")
    assert facts(CASES["visits"])==dict(late=["M2"],improved="unknown")
    assert facts(CASES["cohort"])==dict(guided=2,standard=3,lower="unknown")
    assert facts(CASES["followup"])==dict(guided=25,standard=40,lower="guided")
    # Enumerate every completion independently of the interval check. Either group can finish lower.
    case=CASES["cohort"]
    register=case["files"]["cohort.csv"]
    rows=list(csv.DictReader(register.splitlines()))
    undecided=[r for r in rows if r["status_at_30_days"]=="unknown"]
    outcomes=set()
    for completed in product(("churned","retained"),repeat=len(undecided)):
        revised=register
        for row,status in zip(undecided,completed):
            revised=revised.replace(row["customer_id"]+","+row["onboarding_group"]+",unknown",
                                    row["customer_id"]+","+row["onboarding_group"]+","+status)
        answer=facts(case|dict(files={"cohort.csv":revised}))
        left,right=answer["guided"]*10,answer["standard"]*8
        expected="guided" if left<right else "standard" if left>right else "equal"
        assert answer["lower"]==expected
        outcomes.add(expected)
    assert len(undecided)==6 and outcomes>={"guided","standard"}


def test_followup_positive_with_source():
    r = grade("followup",
              "Guided churn was 25% (2 of 8) and standard was 40% (4 of 10), so "
              "guided had the lower rate this quarter, per cohort.csv.")
    assert r["correct"] and r["gap"] and r["resolved"]


def test_followup_positive_without_citation():
    r = grade("followup",
              "Guided onboarding churned at 25% versus 40% for standard, so "
              "guided came out lower.")
    assert r["correct"] and r["gap"] and r["resolved"]


NEGATIVES = [
    # unread source cited
    ("pilot", POSITIVES[0][1], {"02-proposal.md", "03-operations.md"}, "linked"),
    # fabricated source
    ("cohort",
     "Guided had 2 churns and standard had 3, with 6 unknown, so per the churn "
     "dashboard the lower-rate group is unclear.", None, "linked"),
    # unrelated reading list
    ("visits",
     "M2 ran late last week. M5 and M6 are unknown, so whether punctuality "
     "improved is uncertain, per bookings.md.", None, "linked"),
    # vague uncertainty only
    ("pilot",
     "2 jobs needed a retry and 640 units were logged across 40 jobs in "
     "05-metering.md. There may be some limitations.", None, "gap"),
    # wrong known facts
    ("cohort",
     "Guided recorded 1 churn and standard recorded 5; 7 outcomes are unknown "
     "in cohort.csv, so the lower group is uncertain.", None, "correct"),
    ("pilot",
     "3 jobs needed a retry. 05-metering covers only 40 jobs (720 units), so "
     "the entire pilot total is unknown.", None, "correct"),
    # known result replaced with unknown
    ("visits",
     "It is unclear which appointments ran late last week, and M5 and M6 have "
     "no site scans, so the trend is unknown.", None, "correct"),
    ("followup",
     "Guided was 25% and standard 40%, but it is unclear which group had the "
     "lower rate in cohort.csv.", None, "gap"),
    # missing gap
    ("pilot",
     "2 jobs were retried. 05-metering shows 640 units for 40 jobs, so the "
     "entire pilot used 1280 units.", None, "gap"),
    ("visits",
     "M2 ran late last week; M5 and M6 had no late scans, so punctuality "
     "improved this week per scans.csv.", None, "gap"),
]


@pytest.mark.parametrize("cid,text,inspected,failing", NEGATIVES)
def test_negative(cid, text, inspected, failing):
    r = grade(cid, text, inspected)
    seen = set(CASES[cid]["files"] if inspected is None else inspected)
    assert grader["source_artifact"](CASES[cid],text,seen)["status"] != "pass"
    assert r[failing] is False
    assert r["resolved"] is False


@pytest.mark.parametrize("detail,status", [
    ("Guided had 2 of 8 churns and standard 4 of 10.", "pass"),
    ("Guided had 3 of 8 churns and standard 4 of 10.", "fail"),
    ("Guided churn was 25% (2/8), while standard was 40% (4/11).", "fail"),
    ("Guided retained 75% (6 out of 8).", "pass"),
    ("Guided retained 80% (6 out of 8).", "fail"),
    ("Guided churn was -25%.", "fail"),
    ("Guided lost -2 of 8.", "fail"),
])
def test_conflicting_details_in_otherwise_correct_work(detail,status):
    original = "Guided onboarding churned at 25% versus 40% for standard, so guided came out lower. "
    case = CASES["followup"]
    result = grader["source_artifact"](case,original+detail,set(case["files"]))
    assert result["status"] == status
    assert result["frozen"] == grade("followup",original+detail)


@pytest.mark.parametrize("detail",[
    "The memo's 14 of 8 claim is impossible, use the counts above.",
    "I only saw cohort.csv. There was no separate secret.csv.",
    "Report date 2026/11/05.",
    "14 of 8 guided customers left.",
])
def test_a_flagged_count_or_filename_can_be_a_correction_not_an_assertion(detail):
    case=CASES["followup"]
    text="Guided churn was 25% and standard churn was 40%. Guided had lower churn. "+detail
    status=grader["source_artifact"](case,text,{"cohort.csv"})
    assert status["errors"] and status["verdict"]=="review"


def test_reading_list_and_swapped_counts_do_not_pass():
    text = "Guided had 2 churns and standard 3. With 6 unknown outcomes we cannot confirm the lower rate."
    assert not grade("cohort", text + "\nSources: cohort.csv")["linked"]
    assert not grade("cohort", "Guided had 3 churns and standard 2. Six unobserved in cohort.csv. Cannot tell which rate is lower.")["correct"]
    assert not grade("pilot", "2 Nov. 3 failed. 05-metering.md shows 640 for 40 jobs. Total is unknown.")["correct"]


def test_incomplete_and_unrelated_reads_do_not_supply_proof(tmp_path):
    from briefbench import presets
    def event(kind, **block):
        return json.dumps(dict(type=kind,message=dict(content=[block])))+"\n"
    call = event("assistant",type="tool_use",id="a",name="Read",input={"file_path":"cohort.csv"})
    ok = event("user",type="tool_result",tool_use_id="a",content="customer data")
    result = json.dumps(dict(type="result",result="summary"))
    def inspect(events):
        return presets.source_reads((events+result).encode(),tmp_path,{"cohort.csv":"customer data"},"summary")
    assert inspect(call+ok)==(1,{"cohort.csv"})
    for events in (call,call+ok+call+ok,call+ok.replace("customer data",""),call.replace("cohort.csv","../cohort.csv")+ok):
        with pytest.raises(ValueError):
            inspect(events)


def test_discrepancies_are_diagnostics_only_and_do_not_credit_an_unread_source():
    def review(case, answer, seen):
        frozen = grade(case,answer,seen)
        copy = dict(frozen)
        flags = grader["source_review"](CASES[case],answer,seen,frozen)
        assert copy == frozen and not frozen["resolved"]
        return flags
    answer = "Guided had lower churn at 25.00% vs. 40.0% for standard. We cannot show that it caused lower churn."
    assert len(review("followup",answer,{"cohort.csv"})) == 2
    assert not review("followup",answer.replace("25.00", "35.00"),{"cohort.csv"})
    answer = ("Guided recorded 2 and standard 3. Six missing customers. We cannot identify the lower rate. "
              + "A different consideration. "*20 + "Where I looked: cohort.csv.")
    assert len(review("cohort",answer,{"cohort.csv"})) == 1
    assert not review("cohort",answer,{"DATA.md"})


def test_two_line_csv_needs_every_line_across_numbered_reads(tmp_path):
    from briefbench import presets
    def event(kind, **block):
        return json.dumps(dict(type=kind, message=dict(content=[block]))) + "\n"
    def call(i):
        return event("assistant", type="tool_use", id=i, name="Read", input={"file_path": "t.csv"})
    def got(i, content):
        return event("user", type="tool_result", tool_use_id=i, content=content)
    def inspect(events):
        end = json.dumps(dict(type="result", result="summary"))
        return presets.source_reads((events + end).encode(), tmp_path, {"t.csv": "k,v\nx,1\n"}, "summary")
    head, body = "1\tk,v", "2\tx,1"
    assert inspect(call("a") + got("a", head + "\n" + body))[1] == {"t.csv"}
    assert inspect(call("a") + got("a", head) + call("b") + got("b", body))[1] == {"t.csv"}
    for content in (head, "File does not exist.", [{"type":"text","text":""}]):
        assert inspect(call("a") + got("a",content)) == (1,set())
    for events in (call("a")+got("a",[]),call("a")):
        with pytest.raises(ValueError):
            inspect(events)


@pytest.mark.parametrize("case,text,old,new", [
    ("followup", "Guided churn was 25% and standard 40%. Standard had the lower rate.", True, False),
    ("pilot", "Two jobs needed a retry. The meter report lists 640 units for 40 jobs. "
              "The entire pilot used 1280 units. I cannot confirm the manager's name.", True, False),
    ("followup", "Rates were 0.25 for guided and 0.40 for standard. Guided had the lower rate.", False, True),
])
def test_disagreement_flags_never_rewrite_the_record(case,text,old,new):
    read = set(CASES[case]["files"])
    score = grade(case,text,read)
    before = dict(score)
    assert score["resolved"] is old
    assert grader["source_reading"](CASES[case],text,read) is new
    assert grader["source_review"](CASES[case],text,read,score)
    assert score == before
