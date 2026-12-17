"""The statistics, the judge's combining rule, and score's report on a fixture log, against hand-computed numbers."""
import json
from importlib import resources
from math import comb
from statistics import NormalDist

import pytest

from briefbench import judge, score
from briefbench.experiment import RULE, fixed_rule
from briefbench.log import new_id
from briefbench.stats import decide, decide_fixed, interval, median_interval, net_interval, sign_test, tango_interval


def test_sign_test_and_interval_match_hand_computed_values():
    assert sign_test(16, 4) == pytest.approx(2 * (1 + 20 + 190 + 1140 + 4845) / 2 ** 20)    # 0.0118
    assert sign_test(4, 16) == sign_test(16, 4) and sign_test(10, 10) == 1.0 and sign_test(0, 0) == 1.0
    lo, hi = interval(16, 20)                                      # Clopper-Pearson tables: 0.5634 to 0.9427
    assert lo == pytest.approx(0.56339, abs=2e-5) and hi == pytest.approx(0.94266, abs=2e-5)
    assert interval(0, 10)[0] == 0.0 and interval(10, 10)[1] == 1.0 and interval(0, 0) == (0.0, 1.0)


@pytest.mark.parametrize("winners,trials,expected", [
    (["b"] * 15, 15, ("collecting", 15, 15)),
    (["b"] * 16 + ["a"] * 4, 20, ("adopt", 16, 20)),
    (["b"] * 16 + ["a"] * 4 + ["a"] * 30, 50, ("adopt", 16, 20)),          # the rule looks at the first 20 only
    (["b"] * 10 + ["a"] * 10, 20, ("stop", 10, 20)),
    (["b"] * 13 + ["a"] * 7, 20, ("continue", 13, 20)),
    (["b"] * 13 + ["a"] * 7 + ["b"] * 14 + ["a"] * 6, 40, ("adopt", 27, 40)),
    (["b"] * 13 + ["a"] * 7 + ["b"] * 13 + ["a"] * 7, 40, ("stop", 26, 40)),
    (["b"] * 19, 40, ("no-difference", 19, 19)),                            # fewer than 20 of 40 trials decided
])
def test_the_two_step_rule(winners, trials, expected):
    assert decide(winners, trials, RULE) == expected


@pytest.mark.parametrize("p,adopted", [(0.5, 0.0222), (0.65, 0.4482), (0.75, 0.8975)])
def test_the_rule_has_the_error_rates_the_design_states(p, adopted):
    """docs/design.md: wrongly adopts 2.2% of the time, catches 75% wins 90% and 65% wins 45% of the time."""
    def pmf(k):
        return comb(20, k) * p ** k * (1 - p) ** (20 - k)
    total = sum(pmf(x) * pmf(y) for x in range(21) for y in range(21)
                if decide(["b"] * x + ["a"] * (20 - x) + ["b"] * y + ["a"] * (20 - y), 40, RULE)[0] == "adopt")
    assert total == pytest.approx(adopted, abs=5e-4)


def test_the_judge_counts_a_win_only_when_both_orders_agree():
    sides = {"1": "SIDE-ONE", "2": "SIDE-TWO"}

    def judge_by(rule):
        def call(prompt):
            first = "1" if prompt.index("SIDE-ONE") < prompt.index("SIDE-TWO") else "2"
            return json.dumps({"goal_met": "g", "check_passed": "c", "verdict": rule(first)})
        return call

    assert judge.rule("goal", sides, judge_by(lambda first: "[[A>B]]" if first == "1" else "[[B>>A]]"))["winner"] == "1"
    flipped = judge.rule("goal", sides, judge_by(lambda first: "[[A>B]]"))      # always prefers what it sees first
    assert flipped["winner"] == "tie" and [o["verdict"] for o in flipped["orders"]] == ["[[A>B]]", "[[A>B]]"]
    assert judge.rule("goal", sides, judge_by(lambda first: "[[A=B]]"))["winner"] == "tie"
    assert judge.rule("  ", sides, None) == {"orders": [], "winner": None, "skipped": "no goal was given"}
    assert judge.rule("goal", {"1": "x" * 70_000, "2": "y"}, None)["skipped"].startswith("a side is over")
    with pytest.raises(ValueError):
        judge.rule("goal", sides, judge_by(lambda first: "A is better"))


def test_the_judge_prompt_is_the_adapted_one_with_its_license():
    text = judge.template()
    assert text.startswith("Please act as an impartial judge") and "Arena-Hard" not in text
    assert all(label in text for label in judge.LABELS) and "{goal}" in text and "{a}" in text and "{b}" in text
    folder = resources.files("briefbench")
    assert "Arena-Hard-Auto" in folder.joinpath("judge_prompt.md").read_text()
    assert "Apache License" in folder.joinpath("judge_prompt_license.txt").read_text()
    shown = judge.material("+fix\n", {"passed": False, "exit_code": 1}, "1 failed", False)
    assert "The check failed (exit 1)" in shown and "1 failed" in shown and "+fix" in shown


def trial(winner, by="you", *, seconds=(100, 110), tokens=(1000, 1200), sizes=None, judged=None, guess=None,
          kind="trial", experiment="fx"):
    sizes = sizes or ({"a": (200, 300), "b": (200, 300), "tie": (250, 250)}[winner])
    arms = {s: {"seconds": seconds[i], "tokens": tokens[i], "model": "m1", "diff": {"bytes": sizes[i]}}
            for i, s in enumerate("ab")}
    if winner == "a":                                   # in the fixture, A wins with the shorter diff
        arms["a"]["diff"]["bytes"], arms["b"]["diff"]["bytes"] = 100, 300
    return {"schema": 1, "id": new_id(), "kind": kind, "experiment": experiment, "arms": arms,
            "decision": {"by": by, "winner": winner, "sides": {"1": "b", "2": "a"}, "guess": guess},
            "judge": None if judged is None else {"winner": judged}}


def fixture_log():
    """23 trials: 16 B wins and 4 A wins (10 decided by the check, 10 by you) and 3 ties; 10 judged, 8 agreeing;
    6 guesses, 3 right; 3 noise checks, 1 with a winner; 2 exclusions; and lines of another experiment."""
    by = ["check"] * 8 + ["you"] * 8 + ["check"] * 2 + ["you"] * 2
    entries = [trial(w, b) for w, b in zip(["b"] * 16 + ["a"] * 4, by)]
    entries += [trial("tie") for _ in range(3)]
    you = [t for t in entries if t["decision"]["by"] == "you"]                 # 10 picks by you, then 3 ties
    for t, agrees in zip(you[:10], [True] * 8 + [False] * 2):
        t["judge"] = {"winner": t["decision"]["winner"] if agrees else ("a" if t["decision"]["winner"] == "b" else "b")}
    for t, guess in zip(you[:6], ["1", "1", "1", "2", "2", "2"]):             # side 1 is B, so "1" is right
        t["decision"]["guess"] = guess
    entries += [trial("tie", kind="aa"), trial("tie", kind="aa"), trial("a", kind="aa")]
    entries += [{"kind": "excluded", "experiment": "fx", "reasons": ["steered"]}] * 2
    entries += [trial("a", experiment="other")] * 5 + [{"kind": "rewrite"}]
    return entries


EXPERIMENT = {"name": "fx", "a": {"spec": "original"}, "b": {"spec": "brief"}, "rule": RULE, "cap_percent": 50,
              "worker": {"agent": "claude-code", "model": "m1"}, "judge": {"agent": "codex"}}


def test_second_look_progress_uses_all_decided_pairs_and_separates_missing_task_types():
    entries = [trial(w) for w in "b"*13 + "a"*7 + "b"*8]
    entries[0]["task"] = {"type": "unknown"}
    assert "B won 21 of 28 decided pairs so far" in score.report(EXPERIMENT, entries)
    scope = score.summary(EXPERIMENT, entries)["scope"]
    assert scope["task_types"] == {"unknown": 1} and scope["untyped_tasks"] == 27
    assert score.summary(EXPERIMENT, entries[1:])["scope"]["task_types"] == {"unknown": 0}


def test_score_matches_hand_computed_results_on_a_fixture_log():
    lines = score.report(EXPERIMENT, fixture_log()).splitlines()
    assert lines[1:] == [
        "Trials: 20. B won 16, A won 4, 0 ties.",
        "3 more trials came after the rule's verdict; they are not part of the test.",
        "Net preference for B (wins minus losses, over all trials): +0.60, 95% interval +0.17 to +0.84 (Tango); "
        "conservative 95% interval +0.05 to +0.91.",
        "Sign test on 20 decided pairs: p = 0.0118; B's win rate 80%, 95% interval 56% to 94%.",
        "Verdict: adopt B. It won 16 of 20 decided pairs, which the rule fixed in advance accepts, and its extra "
        "cost is within your cap.",
        "Fidelity reviews of B's briefs: none yet.",
        "Median extra cost of B over A, briefing included: +10% time, 95% interval +10% to +10%; +20% tokens, 95% "
        "interval +20% to +20%. Your cap: 50%.",
        "Judge, which never decides a trial: agreed with your pick in 8 of 10 (80%); 95% interval 44% to 97%.",
        "The longer diff won 16 of 20 (80%) decided pairs with diffs of different sizes.",
        "Your guesses of which side got B: 3 of 6 (50%) right; about half means the blinding holds.",
        "Noise checks (A against A): 3, with a winner in 1; often a winner there means high noise.",
        "Excluded tasks: 2 of 25 considered. Failed trials, where a step such as the headless rewrite failed before "
        "a comparison: 0.",
    ]


def test_a_win_over_the_cost_cap_is_not_adopted():
    text = score.report(EXPERIMENT | {"cap_percent": 15}, fixture_log())
    assert "but its median extra tokens is over your 15% cap, so it is not adopted." in text


def test_score_never_reports_a_few_pairs_as_evidence():
    text = score.report(EXPERIMENT | {"judge": None}, [trial("b", "check")])
    assert "Verdict: none yet. 1 of the 20 decided pairs" in text and "Judge: off." in text


def test_a_brief_that_fails_its_fidelity_review_is_not_adopted():
    entries = fixture_log()
    entries[0]["fidelity"] = {"b": {"added": True, "dropped": False, "changed": None}}
    entries[1]["fidelity"] = {"b": {"added": False, "dropped": False, "changed": False}}
    entries[2]["fidelity"] = {"b": {"added": None, "dropped": None, "changed": None}}        # skipped: not reviewed
    s = score.summary(EXPERIMENT, entries)
    assert s["fidelity"]["b"] == {"reviewed": 2, "failed": 1, "added": 1, "dropped": 0, "changed": 0}
    assert s["verdict"] == {"state": "adopt", "rule_wins": 16, "rule_pairs": 20, "adopted": False,
                            "blocked_by": ["1 of its briefs failed your fidelity review"], "harm_bound": None,
                            "stopped": None}
    text = score.report(EXPERIMENT, entries)
    assert "but 1 of its briefs failed your fidelity review, so it is not adopted." in text
    assert "Fidelity reviews of B's briefs: 1 of 2 failed (added 1, dropped 0, changed 0)." in text


def test_ties_are_shown_by_kind():
    entries = [trial("tie") for _ in range(3)] + [trial("b")]
    entries[0]["decision"]["tie"], entries[1]["decision"]["tie"] = "both_acceptable", "both_unacceptable"
    text = score.report(EXPERIMENT, entries)
    assert "Trials: 4. B won 1, A won 0, 3 ties (1 both good enough, 1 neither, 1 not recorded)." in text
    assert score.summary(EXPERIMENT, entries)["ties_by_kind"] == {"both_acceptable": 1, "both_unacceptable": 1,
                                                                   "both_passed": 0, "both_failed": 0,
                                                                   "not_recorded": 1}


def test_check_scored_ties_are_named_by_the_check():
    """With the check alone nobody judged whether a result was good enough, so ties say what the check found."""
    exp = EXPERIMENT | {"scoring": "check", "rule": fixed_rule(10, net_min=0.05)}
    entries = check_log(3, 0, 5, 2)
    for t in entries[3:]:
        t["decision"]["tie"] = t["decision"].pop("check_tie")  # historical tie field
    s = score.summary(exp, entries)
    assert s["scoring"] == "check" and s["decided_by"] == {"check": 10, "you": 0}
    assert s["ties_by_kind"] == {"both_acceptable": 0, "both_unacceptable": 0, "both_passed": 5, "both_failed": 2,
                                 "not_recorded": 0}
    assert s["verdict"]["state"] == "no-difference"           # 3 of 3 decided pairs: p = 0.25
    text = score.report(exp, entries)
    assert "Scored by the check alone" in text and "Your guesses" not in text
    assert "Trials: 10. B won 3, A won 0, 7 ties (5 both passed the check, 2 both failed the check)." in text


def checked(winner, tie=None, **kwargs):
    """A trial scored by the check alone: the arms pass as the winner and the tie kind say."""
    t = trial(winner, by="check", **kwargs)
    passing = {"b": "b", "a": "a", "tie": "ab" if tie == "both_passed" else ""}[winner]
    for s in "ab":
        t["arms"][s]["check"] = {"exit_code": 0 if s in passing else 1, "seconds": 1.0, "passed": s in passing}
    t["decision"]["check_tie"] = tie
    return t


def check_log(wins, losses, passed, failed):
    return ([checked("b") for _ in range(wins)] + [checked("a") for _ in range(losses)]
            + [checked("tie", "both_passed") for _ in range(passed)] + [checked("tie", "both_failed") for _ in range(failed)])


CHECKED = EXPERIMENT | {"scoring": "check", "rule": fixed_rule(10, net_min=0)}


@pytest.mark.parametrize("kind", ["trial", "aa"])
@pytest.mark.parametrize("invalid", [None, {}, "true", {"passed": "false"}, {"passed": 0}, {"passed": True}])
def test_check_only_reports_and_resumption_require_matching_grades(kind, invalid):
    from briefbench import cli
    from briefbench.errors import BriefbenchError
    row = checked("b", kind=kind)
    row["arms"]["a"]["check"] = invalid
    for consume in (score.summary, cli.next_task):
        with pytest.raises(BriefbenchError, match="check result"):
            consume(CHECKED, [row])


def test_contradictory_grade_cannot_support_a_positive_report():
    from briefbench.errors import BriefbenchError
    rows = check_log(10, 0, 0, 0)
    assert score.summary(CHECKED, rows)["wins_b"] == 10
    for altered in ({"winner": "a"}, {"by": "you"}, {"check_tie": "both_failed"}):
        with pytest.raises(BriefbenchError, match="decision disagrees"):
            score.summary(CHECKED, [rows[0] | {"decision": rows[0]["decision"] | altered}, *rows[1:]])
    tie = checked("tie", "both_passed")
    tie["decision"]["check_tie"] = "both_failed"
    with pytest.raises(BriefbenchError, match="decision disagrees"):
        score.summary(CHECKED, [tie])


@pytest.mark.parametrize("code,changed", [(1, False), (0, True), (False, False), (None, False), (0, 0), ("0", False)])
def test_contradictory_exit_status_or_protected_edit_cannot_count_as_a_win(code, changed):
    from briefbench.errors import BriefbenchError
    row = checked("b")
    row["arms"]["b"].update(check=dict(passed=True, exit_code=code), protected_changed=changed)
    with pytest.raises(BriefbenchError, match="Inconsistent check result"):
        score.summary(CHECKED, [row])


def test_timeout_and_protected_edit_remain_failures_even_when_one_command_exited_zero():
    from briefbench.errors import BriefbenchError
    row = checked("tie", "both_failed", kind="aa")
    row["arms"]["a"]["check"]["exit_code"] = None
    row["arms"]["b"].update(check=dict(passed=False, exit_code=0), protected_changed=True)
    assert score.summary(CHECKED, [row])["noise_checks"]["runs_passed"] == 0
    row["arms"]["b"]["protected_changed"] = False
    with pytest.raises(BriefbenchError, match="Inconsistent check result"):
        score.summary(CHECKED, [row])


def test_each_arms_pass_rate_has_its_exact_interval():
    entries = check_log(3, 1, 4, 2)                      # A passed 1 + 4 of 10, B 3 + 4 of 10
    s = score.summary(CHECKED, entries)
    assert s["pass_rates"] == {"a": {"passed": 5, "of": 10, "interval": list(interval(5, 10))},
                               "b": {"passed": 7, "of": 10, "interval": list(interval(7, 10))}}
    assert "Pass rates under the check, with exact 95% intervals: A 5 of 10 (19% to 81%), B 7 of 10 (35% to 93%)." \
        in score.report(CHECKED, entries)
    assert score.summary(CHECKED, entries[:9])["pass_rates"] is None          # the fixed rule hasn't looked yet
    assert score.summary(EXPERIMENT, fixture_log())["pass_rates"] is None    # your picks: no pass rates


@pytest.mark.parametrize("wins,losses,trials,lower,upper", [
    (1, 7, 21, -0.5172, -0.0260),       # AHR before and after stem cell transplantation, in the ratesci vignette
    (6, 16, 161, -0.1240, -0.0054),     # Cavo et al. 2012, asserted by the contingencytables package's tests
    (3, 0, 3, -0.1230, 1.0),            # and the same tests' edge cases
    (0, 3, 3, -1.0, 0.1230),
])
def test_tangos_interval_matches_published_values(wins, losses, trials, lower, upper):
    lo, hi = tango_interval(wins, losses, trials)
    assert lo == pytest.approx(lower, abs=5e-5) and hi == pytest.approx(upper, abs=5e-5)


def test_tangos_interval_never_contradicts_a_significant_exact_test():
    """Whenever the exact sign test is significant, the interval excludes zero, at 5% and at 1%. The converse can fail
    with few decided pairs: at 7 wins to 1 the interval excludes zero, but p = 0.070, and the exact test decides."""
    for level in (0.95, 0.99):
        for decided in range(1, 101):
            for wins in range(decided + 1):
                if sign_test(wins, decided - wins) <= 1 - level:
                    lo, hi = tango_interval(wins, decided - wins, decided + 7, level)
                    assert lo > 0 or hi < 0, (wins, decided, level)
    assert sign_test(7, 1) > 0.05 and tango_interval(7, 1, 20)[0] > 0


def test_tangos_interval_on_the_methods_examples():
    lo, hi = tango_interval(8, 1, 50)                       # p = 0.039, and the conservative interval includes zero
    assert (round(lo, 2), round(hi, 2)) == (0.03, 0.27) and net_interval(8, 1, 50)[0] < 0 < lo
    z2 = NormalDist().inv_cdf(0.975) ** 2
    for n in (5, 10, 30, 60, 80):                           # nothing decided: z² / (N + z²) either way
        assert tango_interval(0, 0, n) == pytest.approx((-z2 / (n + z2), z2 / (n + z2)), abs=1e-9)
    assert tango_interval(2, 9, 40) == pytest.approx(tuple(-x for x in reversed(tango_interval(9, 2, 40))))
    assert tango_interval(0, 0, 0) == (-1.0, 1.0)


def test_the_difference_in_pass_rate_has_tangos_interval():
    entries = check_log(3, 1, 4, 2)
    s = score.summary(CHECKED, entries)
    assert s["difference_interval"] == list(tango_interval(3, 1, 10))
    (lo, hi), (c_lo, c_hi) = tango_interval(3, 1, 10), net_interval(3, 1, 10)
    text = score.report(CHECKED, entries)
    assert (f"Difference in pass rate (B minus A): +20 points, 95% interval {lo * 100:+.0f} to {hi * 100:+.0f} points "
            f"(Tango); conservative interval {c_lo * 100:+.0f} to {c_hi * 100:+.0f} points.") in text
    assert (f"no difference shown. Over 10 trials B won 3 and A won 1 (p = 0.6250). That means no large effect was "
            f"found, not that there is none. The 95% interval for the difference in pass rate runs from "
            f"{lo * 100:+.0f} to {hi * 100:+.0f} points.") in text
    assert score.summary(CHECKED, entries[:9])["difference_interval"] is None        # not before all N trials


def of_kind(entry, kind):
    entry["task"] = {"type": "analysis", "source": {"id": "t", "set": "demo/1", "stratum": kind}}
    return entry


def test_noise_checks_give_a_calibration_for_each_kind_of_task():
    """Plain against plain, under the check alone: how often the plain runs passed, and how often the two disagreed."""
    wrong = ([checked("a", kind="aa"), checked("b", kind="aa")] * 2 + [checked("tie", "both_passed", kind="aa")] * 10
             + [checked("tie", "both_failed", kind="aa")] * 6)           # 4 of 20 disagree; 24 of 40 runs pass
    right = [checked("b", kind="aa")] + [checked("tie", "both_passed", kind="aa") for _ in range(9)]
    entries = [of_kind(dict(e), "belief-wrong") for e in wrong]           # copies: the list repeats its entries
    entries += [of_kind(e, "belief-right") for e in right]
    noise = score.summary(CHECKED, entries)["noise_checks"]
    assert noise == {"count": 30, "with_winner": 5, "runs": 60, "runs_passed": 43, "by_stratum": {
        "belief-right": {"count": 10, "with_winner": 1, "runs": 20, "runs_passed": 19},
        "belief-wrong": {"count": 20, "with_winner": 4, "runs": 40, "runs_passed": 24}}}
    assert ("As a calibration: A's runs passed the check in 43 of 60, and its two runs disagreed on 5 of 30 tasks. "
            "belief-right: 19 of 20 runs passed, 1 of 10 tasks disagreed. belief-wrong: 24 of 40 runs passed, 4 of 20 "
            "tasks disagreed.") in score.report(CHECKED, entries)
    assert score.summary(EXPERIMENT, fixture_log())["noise_checks"]["by_stratum"] == {}


def interviewed(entry, kind, turns, capped=False, asked=0):
    """A trial on a task of `kind` whose skill treatment, B, interviewed for `turns` turns and asked `asked` questions."""
    entry = of_kind(entry, kind)
    entry["task"]["interview"] = {"skill:v": {"turns": turns, "capped": capped}}
    entry["task"]["questions"] = [{"skill": "skill:v", "q": f"Q{i}?", "a": "", "turn": 1} for i in range(asked)]
    return entry


def test_delivery_preservation_counts_only_quiet_trials_without_exporting_the_draft():
    exp = CHECKED | {"b": {"spec": "skill:v", "kind": "skill"}}
    entries = [interviewed(checked("tie", "both_passed"), "clear", 0) for _ in range(4)]
    entries.append(interviewed(checked("b"), "gap", 1, asked=1))
    for entry, reply in zip(entries, ["private\r\nline\n", "private\nline ", "private\nline\n\n", None, "other"]):
        entry["task"]["prompt"] = "private\nline"
        if reply is not None:
            entry["prompts"] = {"b":reply}
    result = score.summary(exp, entries)
    quiet = dict(unchanged=1, changed=2, unknown=1)
    assert result["prompt_preservation"] == {"b": quiet | {"by_stratum":{"clear":quiet}}}
    assert "private" not in json.dumps(result["prompt_preservation"])
    assert "B without questions · 1 unchanged, 2 changed, 1 unknown" in score.report(exp, entries)
    assert "prompt_preservation" not in score.brief_report(result, None, entries)["rounds"][0]


def test_preservation_is_per_skill_and_ignores_legacy_trials():
    exp = CHECKED | {"a": {"spec": "skill:u", "kind": "skill"}, "b": {"spec": "skill:v", "kind": "skill"}}
    entries = []
    for kind, a, b in (("clear",0,0), ("gap",1,0), ("gap",0,1), ("older",None,None)):
        row = of_kind(checked("tie","both_passed"), kind)
        row["task"]["prompt"] = "draft"
        row["prompts"] = {"a":"draft\r\n", "b":"revised"}
        if a is not None:
            row["task"]["interview"] = {spec:{"turns":n,"capped":False} for spec,n in (("skill:u",a),("skill:v",b))}
            row["task"]["questions"] = [{"skill":spec} for spec,n in (("skill:u",a),("skill:v",b)) if n]
        entries.append(row)
    # One recorded interview with no delivered prompt, and one old trial without interview metadata.
    del entries[2]["prompts"]["a"]
    result = score.summary(exp, entries)
    assert result["trials"] == 4
    for side in "ab":
        assert result["interviews"][side]["trials"] == 3
        assert result["interviews"][side]["started"] == result["interviews"][side]["questions"] == 1
    a, b = (result["prompt_preservation"][side] for side in "ab")
    assert a["by_stratum"] == {"clear":dict(unchanged=1,changed=0,unknown=0), "gap":dict(unchanged=0,changed=0,unknown=1)}
    assert b["by_stratum"] == {k:dict(unchanged=0,changed=1,unknown=0) for k in ("clear","gap")}
    assert score.summary(exp, entries[-1:])["prompt_preservation"] is None


def test_score_says_how_often_the_interview_started_and_was_stopped_for_each_kind_of_task():
    exp = CHECKED | {"b": {"spec": "skill:v", "kind": "skill"}}
    entries = [interviewed(checked("b"), "gap", 2, asked=3),
               interviewed(checked("tie", "both_failed"), "gap", 10, capped=True, asked=10)]
    entries += [interviewed(checked("tie", "both_passed"), "no-gap", 0) for _ in range(2)]
    entries += [interviewed(checked("tie", "both_passed"), "no-gap", 1, asked=1)]
    found = score.summary(exp, entries)["interviews"]
    assert found == {"b": {"trials": 5, "started": 3, "capped": 1, "questions": 14, "by_stratum": {
        "gap": {"trials": 2, "started": 2, "capped": 1, "questions": 13},
        "no-gap": {"trials": 3, "started": 1, "capped": 0, "questions": 1}}}}
    assert ("B's skill interviewed, asking at least one question, in 3 of 5 trials (gap 2 of 2; no-gap 1 of 3), with "
            "14 questions in all; the safety stop on turns ended 1.") in score.report(exp, entries)
    assert score.summary(EXPERIMENT, fixture_log())["interviews"] is None      # trials from before the interview


STRATA = CHECKED | {"rule": fixed_rule(60, net_min=0),
                    "strata": {"help": "belief-wrong", "harm": "belief-right", "margin": 0.10}}


def by_kind(wrong, right):
    """A check-scored log in which each kind of task has its own counts, (wins, losses, both passed, both failed),
    the two kinds taking turns as a generator writes them."""
    a = [of_kind(e, "belief-wrong") for e in check_log(*wrong)]
    b = [of_kind(e, "belief-right") for e in check_log(*right)]
    return [e for pair in zip(a, b) for e in pair] + a[len(b):] + b[len(a):]


def test_the_rule_tests_where_b_should_help_and_bounds_the_loss_where_it_could_hurt():
    entries = by_kind((12, 1, 10, 7), (0, 0, 30, 0))       # 30 belief-wrong trials, 30 belief-right ones
    s = score.summary(STRATA, entries)
    wrong, right = s["by_stratum"]["belief-wrong"], s["by_stratum"]["belief-right"]
    assert (wrong["trials"], wrong["wins_b"], wrong["wins_a"], right["trials"], right["ties"]) == (30, 12, 1, 30, 30)
    assert wrong["sign_test_p"] == sign_test(12, 1) and wrong["difference_interval"] == list(tango_interval(12, 1, 30))
    assert right["pass_rates"]["a"] == {"passed": 30, "of": 30, "interval": list(interval(30, 30))}
    lower = tango_interval(0, 0, 30)[0]                      # -11 points: no loss over 10 points is not shown
    assert s["verdict"]["harm_bound"] == {"stratum": "belief-right", "margin": 0.10, "lower": lower, "shown": False}
    assert (s["verdict"]["state"], s["verdict"]["rule_wins"], s["verdict"]["rule_pairs"]) == ("benefit", 12, 13)
    assert not s["verdict"]["adopted"]
    text = score.report(STRATA, entries)
    assert ("Kinds of task, tested apart: belief-wrong, where B should help, is tested; belief-right, where it could "
            "hurt, must show no loss over 10 points.") in text
    assert "belief-wrong: 30 trials. B won 12, A won 1, 17 ties." in text
    assert "  A loss of up to 11 points is not ruled out; at most 10 are accepted." in text
    assert "Both kinds together, for description only:" in text
    assert ("but a loss of up to 11 points on belief-right is not ruled out, and at most 10 are accepted, so it is "
            "not adopted.") in text
    shown = STRATA | {"strata": STRATA["strata"] | {"margin": 0.12}}                # 11 points is within 12
    s = score.summary(shown, entries)
    assert s["verdict"]["harm_bound"]["shown"] and s["verdict"]["adopted"]
    text = score.report(shown, entries)
    assert ("Verdict: adopt B. Where B should help (belief-wrong), over 30 trials B won 12 and A won 1 (p = 0.0034), "
            "and where it could hurt (belief-right) no loss over 12 points is shown") in text
    assert "  No loss over 12 points shown: the 95% interval's lower end is -11 points." in text


def test_a_significant_loss_in_either_kind_is_worse():
    entries = by_kind((3, 2, 20, 5), (0, 9, 21, 0))          # A wins 9 to 0 where B could hurt: p = 0.0039
    s = score.summary(STRATA, entries)
    assert s["verdict"]["state"] == "harm"
    assert ("Verdict: B is worse on belief-right: A won 9 to B's 0 over 30 trials (p = 0.0039).") in \
        score.report(STRATA, entries)


def test_with_kinds_of_task_nothing_is_tested_before_all_trials_are_in():
    entries = by_kind((12, 1, 10, 7), (0, 0, 29, 0))         # 59 of 60
    s = score.summary(STRATA, entries)
    assert s["interim"] and s["verdict"]["state"] == "collecting" and s["verdict"]["harm_bound"] is None
    assert s["by_stratum"]["belief-wrong"]["sign_test_p"] is None and s["by_stratum"]["belief-wrong"]["trials"] == 30
    text = score.report(STRATA, entries)
    assert "p =" not in text and "95% interval" not in text.split("Verdict")[0]
    assert "Both kinds together" not in text and "belief-right: 29 trials. B won 0, A won 0, 29 ties." in text
    one = score.report(STRATA, by_kind((0, 0, 0, 1), (0, 0, 0, 0)))
    assert "belief-wrong: 1 trial. B won 0, A won 0, 1 tie." in one and "belief-right: no trials yet." in one


def test_kinds_without_a_frozen_rule_are_description_only():
    entries = by_kind((3, 1, 1, 0), (1, 0, 4, 0))
    exp = CHECKED | {"rule": fixed_rule(10, net_min=0)}
    s = score.summary(exp, entries)
    assert s["strata"] is None and s["verdict"]["harm_bound"] is None and set(s["by_stratum"]) == {"belief-right",
                                                                                                  "belief-wrong"}
    assert (s["wins_b"], s["wins_a"]) == (4, 1)                # the rule tests all trials together, as before
    assert "By kind of task, for description only:" in score.report(exp, entries)


LOOK = CHECKED | {"rule": fixed_rule(20, net_min=0) | {"futility_at": 10}}


def test_the_halfway_look_stops_a_test_where_b_is_not_ahead():
    entries = check_log(2, 3, 3, 2) + check_log(5, 0, 5, 0)      # 2 to 3 after 10 trials; B wins more later
    s = score.summary(LOOK, entries)
    assert s["verdict"]["stopped"] == {"after_trials": 10, "looked_at": 10, "wins_b": 2, "wins_a": 3}
    assert (s["verdict"]["state"], s["trials"], s["beyond_plan"], s["interim"]) == ("no-difference", 10, 10, False)
    assert not s["verdict"]["adopted"] and s["sign_test_p"] == 1.0          # shown as description once stopped
    text = score.report(LOOK, entries)
    assert ("no difference shown: the test stopped at the halfway look fixed in advance. Of the first 10 trials, B "
            "won 2 and A won 3, and B needed more wins than A to go on.") in text
    assert s["interval_note"] in text and "Descriptive fixed-horizon intervals" in text
    assert "10 more trials came after the halfway look stopped the test" in text
    tied = check_log(1, 1, 8, 0)                                  # a tie at the look stops too
    assert score.summary(LOOK, tied)["verdict"]["stopped"]["wins_b"] == 1


def test_the_halfway_look_lets_the_test_go_on_when_b_is_ahead():
    entries = check_log(3, 1, 4, 2) + check_log(1, 0, 1, 0)      # 3 to 1 at the look; 12 of 20 trials in
    s = score.summary(LOOK, entries)
    assert s["verdict"]["stopped"] is None and s["interim"] and s["verdict"]["state"] == "collecting"
    assert ("it looks only when all are in, or at the halfway look after 10 trials." in
            score.report(LOOK, entries))
    assert score.summary(LOOK, entries + check_log(6, 0, 2, 0))["verdict"]["state"] == "benefit"  # 10 to 2: p = 0.039


def test_with_kinds_the_halfway_look_counts_the_trials_where_b_should_help():
    exp = STRATA | {"rule": fixed_rule(60, net_min=0) | {"futility_at": 15}}
    entries = by_kind((2, 2, 11, 0), (0, 3, 27, 0))               # the 15th belief-wrong trial is the 29th in all
    stop = score.summary(exp, entries)["verdict"]["stopped"]
    assert stop == {"after_trials": 29, "looked_at": 15, "wins_b": 2, "wins_a": 2}
    assert "Of the first 15 trials where B should help, B won 2 and A won 2" in score.report(exp, entries)


def test_a_declared_threshold_and_level_reach_the_verdict():
    """A check-scored experiment may declare a lower net preference: 12 wins and 3 losses in 100 trials is +0.09."""
    entries = fixed_log(12, 3, 85)
    strict, lowered = EXPERIMENT | {"rule": fixed_rule(100)}, EXPERIMENT | {"rule": fixed_rule(100, net_min=0.05)}
    assert score.summary(strict, entries)["verdict"]["state"] == "below-threshold"
    assert score.summary(lowered, entries)["verdict"]["state"] == "benefit"
    stricter = EXPERIMENT | {"rule": fixed_rule(100, alpha=0.01, net_min=0.05)}      # p = 0.035 > 0.01
    assert score.summary(stricter, entries)["verdict"]["state"] == "no-difference"


def test_a_zero_threshold_leaves_the_decision_to_the_test():
    """A public test declares --net-min 0: a significant win is a benefit however small its net preference. Here
    20 wins and 7 losses in 300 trials is +0.043, which a threshold of 0.05 would turn away."""
    entries = fixed_log(20, 7, 273)
    assert sign_test(20, 7) < 0.05
    assert score.summary(EXPERIMENT | {"rule": fixed_rule(300, net_min=0.05)}, entries)["verdict"]["state"] == \
        "below-threshold"
    assert score.summary(EXPERIMENT | {"rule": fixed_rule(300, net_min=0)}, entries)["verdict"]["state"] == "benefit"


def test_the_two_step_rule_with_too_few_decided_pairs_says_so():
    """Before 2026-11-09 this verdict read "no practical difference", even when B won almost every decided pair."""
    entries = [trial("b") for _ in range(18)] + [trial("a")] + [trial("tie") for _ in range(21)]
    s = score.summary(EXPERIMENT, entries)
    assert s["verdict"]["state"] == "no-difference" and s["sign_test_p"] < 0.001
    text = score.report(EXPERIMENT, entries)
    assert ("Verdict: too few decided pairs to test: 19 of 40 trials were decided, and the rule needs 20. The sign "
            "test above only describes them.") in text and "no practical difference" not in text


FIXED = EXPERIMENT | {"rule": fixed_rule(50)}


def fixed_log(wins, losses, ties, extra=0):
    return ([trial("b") for _ in range(wins)] + [trial("a") for _ in range(losses)] + [trial("tie") for _ in range(ties)]
            + [trial("a") for _ in range(extra)])


@pytest.mark.parametrize("counts,state,words", [
    ((30, 10, 9), "collecting", "none yet. 49 of the 50 trials the rule tests at once"),
    ((30, 10, 10), "benefit", "adopt B. It won 30 to 10 over 50 trials (p = 0.0022, net preference +0.40)"),
    ((10, 30, 10), "harm", "B is worse. A won 30 to B's 10 over 50 trials (p = 0.0022)."),
    ((25, 20, 5), "no-difference", "no difference shown. Over 50 trials B won 25 and A won 20 (p = 0.5515)."),
])
def test_the_fixed_rule_tests_once_all_trials_are_in(counts, state, words):
    entries = fixed_log(*counts)
    assert score.summary(FIXED, entries)["verdict"]["state"] == state
    assert words in score.report(FIXED, entries)


def test_the_fixed_rule_ignores_trials_after_the_planned_number():
    entries = fixed_log(30, 10, 10, extra=20)                     # 20 more A wins after the 50: not part of the test
    s = score.summary(FIXED, entries)
    assert (s["trials"], s["wins_a"], s["beyond_plan"], s["verdict"]["state"]) == (50, 10, 20, "benefit")
    assert "20 more trials came after the planned 50; they are not part of the test." in score.report(FIXED, entries)


def test_a_significant_but_small_net_preference_is_not_adopted():
    rule = fixed_rule(100)
    entries = fixed_log(20, 8, 72)                                # p = 0.036, but a net preference of only 0.12
    assert decide_fixed(20, 8, 100, rule) == "below-threshold"
    text = score.report(EXPERIMENT | {"rule": rule}, entries)
    assert "not adopted. B won 20 to 8 (p = 0.0357), but its net preference, +0.12, is under the frozen 0.15." in text


def test_a_change_of_worker_version_is_reported():
    entries = [trial("b"), trial("a")]
    entries[0]["versions"], entries[1]["versions"] = {"worker": "cli 1.0"}, {"worker": "cli 1.1"}
    assert "The worker CLI's version changed during the experiment (cli 1.0, cli 1.1)" in score.report(
        EXPERIMENT, entries)


def failed(prompt="p", stage="rewrite", aa=False):
    return {"kind": "failed", "experiment": "fx", "aa": aa, "stage": stage, "error": "the headless rewrite failed",
            "task": {"prompt": prompt}, "repo": {"root": "/r", "commit": "c1"}}


def on_task(entry, prompt="p"):
    return entry | {"task": {"prompt": prompt, "type": "code"}, "repo": {"root": "/r", "commit": "c1"}}


def test_a_failed_trial_not_rerun_blocks_adoption():
    """Dropping a failed task would let a later one replace it, which favours the arm whose step failed."""
    entries = [failed("p0")] + fixture_log()
    s = score.summary(EXPERIMENT, entries)
    assert s["failed"] == {"trials": 1, "rerun": 0, "by_stage": {"questions": 0, "rewrite": 1, "run": 0},
                           "noise_checks": 0}
    assert s["verdict"]["state"] == "adopt" and not s["verdict"]["adopted"]
    assert "but 1 trial failed before a comparison and was not rerun on the same task, so it is not adopted." in \
        score.report(EXPERIMENT, entries)


def test_a_failed_trial_rerun_on_the_same_task_counts_once():
    entries = fixture_log()
    entries[0] = on_task(entries[0], "p0")
    entries.insert(0, failed("p0"))                 # failed, then the same prompt at the same commit ran fully
    s = score.summary(EXPERIMENT, entries)
    assert s["failed"]["rerun"] == 1 and s["verdict"]["adopted"]
    assert "Failed trials, where a step such as the headless rewrite failed before a comparison: 1, 1 of them " \
           "rerun on the same task." in score.report(EXPERIMENT, entries)


def test_failed_noise_checks_are_counted_apart():
    entries = [trial("b"), failed(aa=True), failed(aa=True)]
    s = score.summary(EXPERIMENT, entries)
    assert (s["trials"], s["failed"]["trials"], s["failed"]["noise_checks"]) == (1, 0, 2)
    assert s["verdict"]["blocked_by"] == []


def test_the_fixed_rule_shows_no_test_before_all_trials_are_in():
    entries = fixed_log(22, 4, 4)                   # 30 of 50: lopsided, but the rule hasn't looked
    s = score.summary(FIXED, entries)
    assert s["interim"] and s["sign_test_p"] is None and s["net_interval"] is None and s["win_rate"] is None
    text = score.report(FIXED, entries)
    assert "p =" not in text and "95% interval" not in text.split("Judge")[0] and "waits for all 50 trials" in text


def test_lines_from_an_older_experiment_of_the_same_name_dont_count():
    exp = EXPERIMENT | {"created": "2026-11-05T10:00:00.000Z"}
    old = [trial("b") | {"experiment_created": "2026-11-01T09:00:00.000Z"} for _ in range(5)]
    new = [trial("a") | {"experiment_created": exp["created"]}, trial("b")]    # the second has no field: counted
    s = score.summary(exp, old + new)
    assert (s["trials"], s["wins_a"], s["wins_b"]) == (2, 1, 1)


def test_briefing_costs_count_toward_the_cap():
    assert score._cost({"tokens":20, "brief":{"seconds":0, "tokens":0}}, "tokens") == 20
    assert score._cost({"tokens":20, "brief":{"seconds":0.2, "tokens":0}}, "tokens") is None
    entries = [trial("b") for _ in range(3)]
    for t in entries:
        t["arms"]["b"]["brief"] = {"seconds": 40, "tokens": 300}                # 110 + 40 s against 100 s
    s = score.summary(EXPERIMENT, entries)
    assert s["extra_cost_median_percent"] == {"time": 50.0, "tokens": 50.0}
    for t in entries:
        t["arms"]["b"]["brief"]["tokens"] = None                               # unknown: not counted at all
    assert score.summary(EXPERIMENT, entries)["extra_cost_median_percent"]["tokens"] is None


@pytest.mark.parametrize("field,change", [
    ("tokens", {"tokens": None}),
    ("tokens", {"tokens": 0}),
    ("tokens", {"tokens": False}),
    ("tokens", {"usage": {"input": 5, "output": 2}}),
    ("tokens", {"brief": {"seconds": 2, "tokens": None}}),
    ("tokens", {"brief": {"seconds": 2, "tokens": 18, "usage": {"input": 15, "output": 5}}}),
    ("tokens", {"preparation": {"seconds": 2, "tokens": False}}),
    ("time", {"seconds": float("nan")}),
    ("time", {"preparation": {"seconds": None, "tokens": 10}}),
])
def test_incomplete_cost_keeps_the_outcome_without_certifying_the_cap(field, change):
    exp = EXPERIMENT | {"b": {"spec": "snippet:tip", "kind": "snippet"}}
    rows = [trial("b") for _ in range(20)]
    for index, row in enumerate(rows, 1):
        row["arms"]["b"].update(change)
        if index not in (1, len(rows)):
            continue
        s = score.summary(exp, rows)
        assert s["verdict"]["state"] == "adopt" and not s["verdict"]["adopted"]
        assert s["verdict"]["blocked_by"] == ["paired usage is incomplete"]
        assert s["resource_pairs"][field]["unavailable"] == index
        assert s["extra_cost_median_percent"][field] == (None if index == len(rows) else {"time":10, "tokens":20}[field])
        report = score.report(exp, rows)
        assert "within your cap" not in report and "adopt B." not in report
        assert f"{index} unavailable" in report and "paired usage is incomplete" in report
        json.dumps(s, allow_nan=False)


@pytest.mark.parametrize("winner", ["a", "b"])
def test_duplicate_trial_cannot_clear_the_rule_for_an_ordinary_snippet(winner):
    exp = EXPERIMENT | {"b": {"spec": "snippet:tip", "kind": "snippet"}}
    rows = [trial("b") | {"id": str(i)} for i in range(20)]
    assert score.summary(exp, rows + [rows[0]])["verdict"]["adopted"]  # after the frozen stop
    copies = [trial(winner) | {"id": "duplicate"}] * len(rows)
    result = score.summary(exp, copies)
    assert result["wins_" + winner] == 20 and not result["verdict"]["adopted"]
    assert result["verdict"]["blocked_by"] == ["duplicate trial identity"]
    assert "Repeated records invalidate the comparison" in score.report(exp, copies)
    assert "adopt B." not in score.report(exp, copies)


@pytest.mark.parametrize("missing", [None, "", " ", 1])
def test_unidentified_trial_is_never_a_verified_win(missing):
    exp = EXPERIMENT | {"b": {"spec": "snippet:tip", "kind": "snippet"}}
    rows = [trial("b") for _ in range(20)]
    rows[0]["id"] = missing
    verdict = score.summary(exp, rows)["verdict"]
    assert not verdict["adopted"] and verdict["blocked_by"] == ["missing trial identity"]
    assert "adopt B." not in score.report(exp, rows)


def test_skipped_skill_review_and_missing_receipt_hold_the_same_winning_comparison():
    exp = EXPERIMENT | {"b": {"spec": "brief", "kind": "skill"}}
    rows = [trial("b") | dict(id=str(i), fidelity={"b":dict(added=False, dropped=False, changed=False)})
            for i in range(20)]
    rows[0]["fidelity"]["b"]["changed"] = None
    del rows[1]["arms"]["a"]["tokens"]
    result = score.summary(exp, rows)
    assert result["verdict"]["state"] == "adopt" and not result["verdict"]["adopted"]
    assert result["verdict"]["blocked_by"] == ["the fidelity review is incomplete", "paired usage is incomplete"]
    assert set(result["verdict"]["blocked_by"]) <= set(result["brief"]["blocked_by"])
    assert score.review_queue(exp, rows, interactive=True) == ([rows[0]], None)
    rows.append(dict(kind="fidelity", experiment=exp["name"], trial="0", side="b", added=False, dropped=False, changed=False))
    assert score.summary(exp, rows)["verdict"]["blocked_by"] == ["paired usage is incomplete"]
    rows[1]["arms"]["a"]["tokens"] = 1000
    assert score.summary(exp, rows)["verdict"]["adopted"]


def test_partial_sample_review_remains_pending_even_with_a_failure_allowance():
    from briefbench.experiment import RENDER_STAND_IN
    exp = CHECKED | dict(render=RENDER_STAND_IN, b=dict(kind="skill", spec="brief"),
                         fidelity_policy=dict(sample=2, max_unfaithful=1))
    rows = [checked("b") | {"id":str(i)} for i in range(10)]
    chosen = score.review_queue(exp, rows)[0]
    first, second = chosen
    first["fidelity"] = {"b":dict(added=False, dropped=False, changed=False)}
    second["fidelity"] = {"b":dict(added=True, dropped=None, changed=False)}
    s = score.summary(exp, rows)
    assert s["verdict"]["state"] == "benefit" and not s["verdict"]["adopted"]
    assert s["fidelity_review"]["waiting"] == len(score.review_queue(exp, rows)[0]) == 1
    assert s["fidelity"]["b"]["reviewed"] == 2 and s["fidelity_review"]["unfaithful"] == 1
    assert s["fidelity_review"]["partial_failures"] == 1
    assert "incomplete fidelity" in s["verdict"]["blocked_by"][0]
    rows.append(dict(kind="fidelity", experiment=exp["name"], trial=second["id"], side="b",
                     added=True, dropped=False, changed=False))
    result = score.summary(exp, rows)
    assert result["fidelity_review"]["waiting"] == 0 and result["verdict"]["adopted"]
    assert result["fidelity_review"]["partial_failures"] == 0


@pytest.mark.parametrize("n,k", [(5, 0), (6, 1), (8, 1), (9, 2), (10, 2), (20, 6), (50, 18)])
def test_the_median_interval_runs_between_the_order_statistics_the_binomial_picks(n, k):
    """k is the largest whole number with P(Binomial(n, 1/2) <= k - 1) <= 2.5%, checked against the definition."""
    cdf = lambda j: sum(comb(n, i) for i in range(j + 1)) / 2 ** n
    assert (k == 0 or cdf(k - 1) <= 0.025) and cdf(k) > 0.025
    values = [float(v) for v in range(n, 0, -1)]                 # unsorted on purpose: n, n - 1, ..., 1
    assert median_interval(values) == (None if k == 0 else (float(k), float(n - k + 1)))
    if n == 10:
        assert 1 - 2 * cdf(k - 1) == pytest.approx(0.979, abs=5e-4)   # the coverage the protocol states


def test_the_median_extra_cost_has_an_exact_interval():
    extra = [-20, -5, 0, 5, 10, 14, 20, 30, 40, 60]                 # B's extra time in each of 10 trials, in percent
    entries = [trial("b", seconds=(100, 100 + x)) for x in extra]
    exp = EXPERIMENT | {"rule": fixed_rule(10, net_min=0)}
    s = score.summary(exp, entries)
    assert s["extra_cost_median_percent"]["time"] == 12 and s["extra_cost_interval_percent"]["time"] == [-5, 40]
    assert "+12% time, 95% interval -5% to +40%; +20% tokens, 95% interval +20% to +20%. Your cap: 50%." in \
        score.report(exp, entries)
    assert score.summary(exp, entries[:9])["extra_cost_interval_percent"] is None     # no interval before N trials
    assert score.summary(EXPERIMENT, entries[:5])["extra_cost_interval_percent"] == {"time": None, "tokens": None}


def test_the_summary_names_the_findings_scope():
    exp = EXPERIMENT | {"created": "c", "rewriter": {"agent": "x", "vendor": "v", "model": "m", "version": "1"}}
    entries = [on_task(trial("b")) | {"ts": "2026-11-05T01:00:00Z"}, on_task(trial("a")) | {"ts": "2026-11-06T01:00:00Z"}]
    scope = score.summary(exp, entries)["scope"]
    assert scope["rewriter"] == {"agent": "x", "vendor": "v", "model": "m", "version": "1"}
    assert scope["task_types"] == {"code": 2} and (scope["first_trial"], scope["last_trial"]) == (
        "2026-11-05T01:00:00Z", "2026-11-06T01:00:00Z")


@pytest.mark.parametrize("wins,n", [(0, 10), (3, 10), (16, 20), (20, 20), (1, 50)])
def test_each_interval_end_is_where_the_binomial_tail_is_two_and_a_half_percent(wins, n):
    """The Clopper-Pearson definition, checked directly rather than against the bisection that finds it."""
    lo, hi = interval(wins, n)

    def at_most(k, p):
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
    assert lo == 0.0 if wins == 0 else 1 - at_most(wins - 1, lo) == pytest.approx(0.025, abs=1e-9)
    assert hi == 1.0 if wins == n else at_most(wins, hi) == pytest.approx(0.025, abs=1e-9)


@pytest.mark.parametrize("wins,losses,trials", [(16, 4, 23), (30, 10, 50), (0, 0, 50), (0, 5, 5), (7, 7, 20)])
def test_the_net_interval_is_the_corner_extremes_of_two_exact_intervals(wins, losses, trials):
    lo, hi = net_interval(wins, losses, trials)
    shares, rates = interval(wins + losses, trials, 0.975), interval(wins, wins + losses, 0.975)
    corners = [q * (2 * p - 1) for q in shares for p in rates]
    assert (lo, hi) == (min(corners), max(corners)) and -1 <= lo <= (wins - losses) / trials <= hi <= 1
    assert net_interval(losses, wins, trials) == pytest.approx((-hi, -lo))           # symmetric in the two arms


def test_the_net_interval_covers_the_net_preference_at_least_95_percent_of_the_time():
    """Exact coverage over every outcome of 20 trials, for a few true win, loss and tie rates."""
    n = 20
    for win, loss in ((0.5, 0.25), (0.375, 0.375), (0.1, 0.1), (0.3, 0.0)):
        tie, covered = 1 - win - loss, 0.0
        for w in range(n + 1):
            for l in range(n + 1 - w):
                lo, hi = net_interval(w, l, n)
                if lo - 1e-12 <= win - loss <= hi + 1e-12:
                    covered += comb(n, w) * comb(n - w, l) * win ** w * loss ** l * tie ** (n - w - l)
        assert covered >= 0.95


def test_the_summary_is_plain_json():
    s = score.summary(EXPERIMENT, fixture_log())
    assert json.loads(json.dumps(s)) == s
    assert (s["wins_b"], s["wins_a"], s["ties"], s["trials"], s["beyond_plan"]) == (16, 4, 0, 20, 3)
    assert s["judge"] == {"judged": 10, "agreed": 8, "interval": list(interval(8, 10))}

@pytest.mark.parametrize("packaged", [False, True])
def test_formal_brief_review_requires_verified_costs_fidelity_and_frozen_bytes(tmp_path, packaged):
    import io
    import os
    from pathlib import Path
    from briefbench import cli, experiment, log, presets, treatments

    home = log.prepare(os.environ).parent
    source = tmp_path / "growth"
    source.mkdir()
    skill = source / "SKILL.md"
    if packaged:
        interface = source / presets.BRIEF_INTERFACE
        interface.parent.mkdir()
        interface.write_bytes((Path(__file__).resolve().parents[1]/"skills/brief"/presets.BRIEF_INTERFACE).read_bytes())
    skill.write_bytes(b'---\nname: brief\nmetadata:\n  version: "0.0.0-study"\n---\nPreserve the request.')
    exp = EXPERIMENT | dict(format=1, a=treatments.parse("original", {}, tmp_path),
                            b=treatments.parse("skill:growth", {}, tmp_path), stage="test",
                            plan={"commit": "f"*40, "url": None})
    rows = [trial("b") | {"id": str(i), "fidelity":{"b":dict(added=False, changed=False, dropped=False)}}
            for i in range(20)]
    for stage in ("development", "calibration"):
        result = score.summary(exp | {"stage": stage}, rows)
        assert result["verdict"]["adopted"] and result["brief"]["action"] == "hold"
        assert "adopt B." not in score.report(exp | {"stage": stage}, rows)
    for altered in [rows[:-1], rows + [rows[0]], [trial("b")] + rows[1:],
                    [trial("b", tokens=(100, None)) | {"fidelity": rows[0]["fidelity"]}] + rows[1:]]:
        assert score.summary(exp, altered)["brief"]["action"] == "hold"
    assert score.summary(exp, rows)["brief"]["action"] == "review"
    unmatched = dict(a={"model":"m1"},b={"model":"m2"})
    assert score.summary(exp | {"workers":unmatched}, rows)["brief"]["action"] == "hold"
    partial = rows[0] | {"fidelity":{"b":{"added":False}}}
    assert score.summary(exp,[partial,*rows[1:]])["brief"]["action"] == "hold"
    assert score.review_queue(exp | {"render":experiment.RENDER_STAND_IN},[partial])[0] == [partial]
    experiment.save(exp, os.environ)
    for row in rows:
        log.append(home / log.LOG_NAME, row, [])
    def stage():
        out = io.StringIO()
        status = cli.run(["score", "fx", "--json", "--stage-brief"], stdout=out, stderr=io.StringIO())
        return status, out.getvalue()
    status, report = stage()
    assert status == 0, report
    route = json.loads(report)["brief"]
    target = home / route["private_review"]
    assert route["baseline"] == "original" and not route["adopted"]
    import hashlib
    raw = (home / route["evidence"]).read_bytes()
    assert route["evidence"] == f"brief-evidence-{hashlib.sha256(raw).hexdigest()}.json"
    proof = json.loads(raw)
    assert proof["report"]["rounds"][0]["brief"]["candidate"] == route["candidate"]
    assert skill.read_bytes() not in raw and str(source).encode() not in raw
    assert proof["next"] == "independent replication" and proof["rollback"] == "original"
    assert [study["name"] for study in proof["studies"]] == ["fx"]
    assert treatments.folder_sha256(target) == exp["b"]["sha256"]
    assert stage()[0] == 0
    if packaged:
        copy = target / presets.BRIEF_INTERFACE
        assert copy.read_bytes() == interface.read_bytes()
        copy.write_bytes(b"manual change")
        assert stage()[0] != 0 and copy.read_bytes() == b"manual change"
        copy.write_bytes(interface.read_bytes())
    meta = target / ".DS_Store"
    meta.write_bytes(b"Finder metadata")
    assert stage()[0] == 0 and meta.read_bytes() == b"Finder metadata"
    assert (home / route["evidence"]).read_bytes() == raw
    extra = target / "notes.txt"
    extra.touch()
    assert stage()[0] != 0
    extra.unlink()
    (target / "SKILL.md").write_bytes(b"local edit")
    assert stage()[0] != 0 and (target / "SKILL.md").read_bytes() == b"local edit"
    skill.write_bytes(b"changed")
    assert stage()[0] != 0


def linked_example():
    from briefbench.maintenance import digest
    rows = by_kind((6,0,0,0), (0,0,35,0))
    for i,row in enumerate(rows):
        row.update(id=str(i), fidelity={"b":dict(added=False,changed=False,dropped=False)})
        row["task"]["source"].update(sha256=digest(["file",i]), case_sha256=digest(["case",i]))
    sources = [row["task"]["source"] for row in rows]
    study = STRATA | dict(stage="test", plan={"commit":"c"*40}, rule=fixed_rule(len(rows),net_min=0),
        a=dict(kind="original", spec="original"), b=dict(kind="skill", spec="brief", sha256="b"*64,version="study"),
        growth=dict(candidate="b"*64,incumbent="original"), materials=dict(seed_source="fixture", tasks=[s["sha256"] for s in sources],
            cases=[s["case_sha256"] for s in sources], case_strata=[s["stratum"] for s in sources]))
    return study, rows


def test_linked_schedule_distinguishes_stopping_from_missing_or_out_of_order_cases():
    from briefbench import cli
    from briefbench.errors import ConfigError
    study, rows = linked_example()
    failed = rows[0] | dict(kind="failed", stage="run", id="failed")
    with pytest.raises(ConfigError, match="No matching reserve"):
        cli.next_task(study, [failed, failed | dict(id="again"), *rows[1:]])
    with pytest.raises(ConfigError, match="frozen order"):
        cli.next_task(study, [rows[1]])
    with pytest.raises(ConfigError, match="No frozen case groups"):
        cli.next_task(study | dict(materials={}), [])
    assert "All 41" in cli.next_task(study, rows)[1]
    study["rule"]["futility_at"] = 1
    rows[0]["decision"]["winner"] = "a"
    rows[0]["arms"]["a"], rows[0]["arms"]["b"] = rows[0]["arms"]["b"], rows[0]["arms"]["a"]
    assert "halfway" in cli.next_task(study, rows[:1])[1]


def test_linked_first_test_rechecks_frozen_cases_and_their_conditions():
    study, rows = linked_example()
    sources = [row["task"]["source"] for row in rows]
    actual = score.summary(study, rows)
    assert actual["brief"]["action"] == "review" and not actual["brief"]["adopted"]
    assert "case_strata" not in actual["scope"]["materials_frozen"]
    assert score.summary(study | {"materials":None}, rows)["brief"]["action"] == "hold"
    for key, value in (("sha256", sources[1]["sha256"]), ("case_sha256", "0"*64), ("stratum", "elsewhere")):
        saved = sources[2][key]
        sources[2][key] = value
        assert "missing, repeated or unplanned task content" in score.summary(study, rows)["brief"]["blocked_by"]
        sources[2][key] = saved
    assert score.summary(study,rows)["brief"]["action"] == "review"


def test_reserve_requires_two_paired_failures_and_does_not_erase_the_missing_outcome():
    from copy import deepcopy
    from briefbench.maintenance import digest
    study, rows = linked_example()
    first, other = rows[:2]
    reserves = []
    for n, template in enumerate((other, first, first)):
        row = deepcopy(template)
        row["id"] = f"reserve-{n}"
        src = row["task"]["source"]
        src.update(sha256=digest(["reserve", n]), case_sha256=digest(["replacement", n]))
        for name, key in [("tasks", "sha256"), ("cases", "case_sha256"), ("case_strata", "stratum")]:
            study["materials"][name].append(src[key])
        reserves.append(row)
    wrong, right, later = reserves
    failed = first | dict(kind="failed", stage="run", id="failure-1")
    again = failed | dict(id="failure-2")
    replacement = [*rows[1:], right]
    expected = first["task"]["source"]["sha256"]
    assert score.assignment(study, [failed])[0] == expected
    assert score.assignment(study, [failed, *rows]) == ("", {})
    assert score.summary(study, [failed, *rows])["brief"]["action"] == "review"
    for changed in (replacement, [failed,*replacement], [again,again,*replacement],
                    [failed,again | {"aa":True}, *replacement], [failed,again | {"only":"a"}, *replacement],
                    [failed,again, *rows], [other,first,*rows[2:]], [*replacement,failed,again],
                    [failed,again,*rows[1:],wrong], [failed,again,*rows[1:],later]):
        assert score.assignment(study, changed) is None
        assert "missing, repeated or unplanned task content" in score.summary(study, changed)["brief"]["blocked_by"]
    before = [failed, again, *rows[1:]]
    assert score.assignment(study, before)[0] == right["task"]["source"]["sha256"]
    assert "sensitivity" not in score.summary(study, before)["failed"]
    complete = [*before, right]
    result = score.summary(study, complete)
    assert result["trials"] == 41 and result["brief"]["action"] == "hold"
    assert result["failed"]["missing_cases"] == {study["strata"]["help"]:1}
    counts = result["failed"]["sensitivity"]
    assert counts["incomplete"] and counts["a"]["p"] == 0.125 and counts["b"]["p"] == 0.015625
    assert counts["a"]["state"] == "no-difference" and counts["b"]["state"] == "benefit"
    assert "incomplete" in score.report(study,complete)
    exported = score.brief_report(result, None, complete)["rounds"][0]
    assert exported["failed"]["sensitivity"] == counts
    assert "reserve-" not in str(exported)


def test_replication_links_two_positive_studies_without_pooling_or_adopting(tmp_path):
    import io
    import os
    from copy import deepcopy
    from briefbench import cli, experiment, log, maintenance, treatments

    home = log.prepare(os.environ).parent
    folder = tmp_path / "variant"
    folder.mkdir()
    (folder / "SKILL.md").write_bytes(b'---\nname: brief\nmetadata:\n  version: "0.1-study"\n---\nKeep every request.')
    base = EXPERIMENT | dict(format=1, a=treatments.parse("original", {}, tmp_path),
                             b=treatments.parse("skill:variant", {}, tmp_path), scoring="check", rule=fixed_rule(20,net_min=0))
    rows, studies = [], []
    for name in ("fx", "fresh"):
        ids = [name + str(i) for i in range(20)]
        materials = dict(set="test/1", generator_sha256="1"*64, checker_sha256="2"*64,
                         seed_source="draw " + name, tasks=[maintenance.digest(i) for i in ids])
        studies.append(base | dict(name=name, stage="test" if name == "fx" else "replication",
                                   plan={"commit": ("a" if name == "fx" else "b")*40}, replicates=None if name == "fx" else "fx",
                                   materials=materials))
        for tid, sha in zip(ids, materials["tasks"]):
            source = dict(id=tid, sha256=sha, case_sha256=maintenance.digest(["tree",tid]))
            rows.append(checked("b", experiment=name) | dict(id=tid,task=dict(source=source),
                        fidelity={"b":dict(added=False,changed=False,dropped=False)}))
    first, replica = studies
    def route(original=first, data=rows):
        return score.summary(replica, data, first=original)["brief"]
    assert route()["next"] == "maintainer review" and not route()["adopted"]
    for original in (None, first | {"timeout_s":1}, first | {"b":first["b"] | {"sha256":"a"*64}},
                     first | {"materials":replica["materials"]}, first | {"materials":None}):
        assert route(original)["action"] == "hold"
    for path, value in [(("task","source","case_sha256"),rows[30]["task"]["source"]["case_sha256"]),
                        (("task","source","sha256"),"e"*64), (("id",),rows[30]["id"]),
                        (("fidelity","b","added"),None)]:
        changed = deepcopy(rows)
        field = changed[0]
        for part in path[:-1]:
            field = field[part]
        field[path[-1]] = value
        assert route(data=changed)["action"] == "hold"
    assert route(data=rows[1:])["action"] == "hold"
    for study in studies:
        experiment.save(study, os.environ)
    for row in rows:
        log.append(home/log.LOG_NAME, row, [])
    out = io.StringIO()
    assert cli.run(["score","fresh","--json","--stage-brief"],stdout=out,stderr=io.StringIO()) == 0
    result = json.loads(out.getvalue())
    proof = json.loads((home/result["brief"]["evidence"]).read_bytes())
    assert result["trials"] == 20 and [s["name"] for s in proof["studies"]] == ["fx","fresh"]
    assert proof["next"] == "maintainer review" and not proof["adopted"]
    out = io.StringIO()
    assert cli.run(["score","fresh","--brief-report"], stdout=out, stderr=io.StringIO()) == 0
    local = json.loads(out.getvalue())
    assert local["format"] == "brief-report/1"
    assert proof["report"] == local
    assert [r["stage"] for r in local["rounds"]] == ["test","replication"]
    assert [r["trials"] for r in local["rounds"]] == [20,20]
    assert all(r["difference_interval"][0] > 0 and r["sign_test_p"] < .05 for r in local["rounds"])
    assert all(not r["brief"]["adopted"] and r["subscription_share"] is None for r in local["rounds"])
    assert not any(t in out.getvalue() for t in ("skill:variant", "fresh0", "trial_ids", "draw fresh", "fx0"))
    first_cases, new_cases = [[r["task"]["source"]["case_sha256"] for r in rows if r["experiment"]==s["name"]]
                              for s in studies]
    first["materials"]["cases"] = first_cases
    replica["materials"]["cases"] = new_cases
    assert not list(score._replication(replica,first,rows[:20]))
    assert route()["next"] == "maintainer review"
    new_cases[0] = first_cases[0]
    assert list(score._replication(replica,first,rows[:20])) and route()["action"] == "hold"
    new_cases[0] = "3"*64
    assert route()["action"] == "hold"
    new_cases.clear()
    assert route()["action"] == "hold"


def test_resource_direction_has_its_own_denominators_and_no_quota_conversion():
    rows = [trial("tie", tokens=x) for x in [(40, 20), (40, 40), (40, 80), (40, None), (0, 20)]]
    rows[0]["arms"]["b"]["brief"] = {"tokens": 15, "seconds": 1}
    s = score.summary(EXPERIMENT, rows)
    assert s["resource_pairs"]["tokens"] == dict(lower=1, equal=1, higher=1, unavailable=2)
    assert s["resource_pairs"]["time"]["higher"] == 5 and s["subscription_share"] is None
    assert s["ties"] == 5 and not s["verdict"]["adopted"]
