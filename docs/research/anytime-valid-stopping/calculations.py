"""Recompute the figures in report.md, "Stopping a test early: the CELEUS paper and the bench".

Standard library only. Every chance is exact: a dynamic program follows the probability of each count of wins
and losses after every trial and applies the test's stopping rule. Nothing is simulated.

Run from the repository root:

    python3 docs/research/anytime-valid-stopping/calculations.py

The Round 1 replay (report section 5) reads the private trial log in $BRIEFBENCH_HOME, or in ~/.briefbench when
that is unset. It prints only counts of wins, losses and ties and where each test would stop, and it is skipped
when the log is not there. Everything else needs no data. A full run takes under a minute.
"""
from __future__ import annotations

import json
import os
from collections import defaultdict
from functools import lru_cache
from math import comb, exp, lgamma, log, sqrt
from pathlib import Path

# Trials the bench plans for a 15-point gain, by disagreement d (experiment-protocol.md, section 8: q = d + 0.15).
PLANNED = {0.00: 52, 0.05: 72, 0.15: 112, 0.20: 130, 0.25: 147, 0.35: 183}
GAIN = 0.15
# Round 1's cost, from its report: 242 worker runs used 29.7 million tokens, 360 short calls 5.2 million.
ROUND1_TOKENS_M = 29.7 + 5.2
ROUND1_TRIALS = 121


# ---------- the tests ----------

def sign_p(w: int, l: int) -> float:
    """Two-sided exact sign test of wins against losses, ties left out: the bench's test."""
    n = w + l
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n)


@lru_cache(maxsize=None)
def evidence(w: int, l: int) -> float:
    """Evidence that B wins more than half of the trials that are not ties (report, section 4):
    E(W, L) = 2^(D+1) W! L! / (D+1)! P(Binomial(D+1, 1/2) <= W). The evidence that B is worse is evidence(l, w).
    When B makes no difference, the chance that it ever reaches 1/a is at most a (Ville's inequality)."""
    d = w + l
    tail = sum(comb(d + 1, j) for j in range(w + 1)) / 2 ** (d + 1)
    return exp((d + 1) * log(2) + lgamma(w + 1) + lgamma(l + 1) - lgamma(d + 2)) * tail


def stop_at(threshold: float):
    """Stop after any trial once either evidence score reaches the threshold: 40 is 2.5% for each direction,
    400 is 0.25% (the early stop of section 6.1)."""
    def stop(w, l):
        if evidence(w, l) >= threshold:
            return "better"
        if evidence(l, w) >= threshold:
            return "worse"
        return None
    return stop


def exact_test_at(alpha: float):
    """The final exact two-sided test at level alpha, after the last planned trial."""
    def final(w, l):
        if sign_p(w, l) <= alpha:
            return "better" if w > l else "worse"
        return "none"
    return final


def no_final(w, l):
    return "none"


def chances(d: float, gain: float) -> tuple[float, float]:
    """B's chances to win and to lose one trial (experiment-protocol.md, section 8): with disagreement d and a
    true gain, B wins with chance d/2 + gain and loses with chance d/2; a loss of the same size swaps them."""
    return d / 2 + max(gain, 0.0), d / 2 + max(-gain, 0.0)


# ---------- exact operating characteristics ----------

def public_test(n_max, win, loss, stop=None, final=no_final, halfway=None):
    """A check-scored test of at most n_max trials. stop(W, L) is checked after every trial, final(W, L) after the
    last one. halfway: after that many trials the test stops without a result unless B is ahead.
    Returns the chances of 'better', of 'worse' and of stopping at the halfway look, and the average trials."""
    tie = 1 - win - loss
    mass = {(0, 0): 1.0}
    better = worse = at_look = trials = 0.0
    for n in range(1, n_max + 1):
        step = defaultdict(float)
        for (w, l), m in mass.items():
            step[(w + 1, l)] += m * win
            step[(w, l + 1)] += m * loss
            step[(w, l)] += m * tie
        mass = {}
        for (w, l), m in step.items():
            result = stop(w, l) if stop else None
            if result is None and n == halfway and not w > l:
                result = "look"
            if result is None and n == n_max:
                result = final(w, l)
            if result is None:
                mass[(w, l)] = m
                continue
            trials += m * n
            better += m * (result == "better")
            worse += m * (result == "worse")
            at_look += m * (result == "look")
    return {"better": better, "worse": worse, "look": at_look, "trials": trials}


def running(win, loss, stop, n_max):
    """A stop-at-any-time rule followed for n_max trials: after each trial n, the chances of 'better' and of
    'worse' by then, and of still running. Cutting the rule off after n trials gives at_limit(curve, n)."""
    tie = 1 - win - loss
    mass = {(0, 0): 1.0}
    better, worse, alive = [0.0], [0.0], [1.0]
    b = h = 0.0
    for _ in range(n_max):
        step = defaultdict(float)
        for (w, l), m in mass.items():
            step[(w + 1, l)] += m * win
            step[(w, l + 1)] += m * loss
            step[(w, l)] += m * tie
        mass = {}
        for (w, l), m in step.items():
            result = stop(w, l)
            if result == "better":
                b += m
            elif result == "worse":
                h += m
            else:
                mass[(w, l)] = m
        better.append(b)
        worse.append(h)
        alive.append(sum(mass.values()))
    return better, worse, alive


def at_limit(curve, n):
    """Chances of 'better' and 'worse', and the average trials, when the rule may use at most n trials."""
    better, worse, alive = curve
    return better[n], worse[n], sum(alive[:n])          # average = sum over k < n of P(still running after k)


def decided_trials(rate, max_trials, adopt, give_up=None):
    """The default two-step rule and its variants, counted over trials that are not ties. rate: B's chance to win
    such a trial. adopt(W, L, D) and give_up(W, L, D) are checked after each one.
    Returns the chance of adopting B and the average number of such trials."""
    mass = {(0, 0): 1.0}
    adopted = used = 0.0
    for d in range(1, max_trials + 1):
        step = defaultdict(float)
        for (w, l), m in mass.items():
            step[(w + 1, l)] += m * rate
            step[(w, l + 1)] += m * (1 - rate)
        mass = {}
        for (w, l), m in step.items():
            if adopt(w, l, d):
                adopted += m
                used += m * d
            elif (give_up and give_up(w, l, d)) or d == max_trials:
                used += m * d
            else:
                mass[(w, l)] = m
    return adopted, used


def two_step_adopt(w, l, d):
    return (d == 20 and w >= 16) or (d == 40 and w >= 27)


def two_step_give_up(w, l, d):
    return d == 20 and w <= 10


def evidence_adopt(threshold):
    return lambda w, l, d: evidence(w, l) >= threshold


# ---------- printing ----------

def pct(x: float, places: int = 1) -> str:
    return f"{100 * x:.{places}f}%"


def heading(title: str) -> None:
    print(f"\n## {title}\n")


def first(k_passes) -> int:
    k = 1
    while not k_passes(k):
        k += 1
    return k


def population_correction() -> None:
    heading("Section 3. Population correction, ±sqrt(log(2/0.025) / (2N))")
    for n in (10, 48, 130, 68_221):
        print(f"N = {n:>6,}: ±{sqrt(log(2 / 0.025) / (2 * n)):.3f}")


def wins_in_a_row() -> None:
    heading("Section 4. Wins in a row, with no loss, that each test needs")
    print("Current fixed-size exact test, checked once at the end:", first(lambda k: sign_p(k, 0) <= 0.05))
    print("Stop-at-any-time score, 2.5% for each direction (40):  ", first(lambda k: evidence(k, 0) >= 40))
    print("Early stop of 6.1, 0.25% for each direction (400):     ", first(lambda k: evidence(k, 0) >= 400))


def public_tests_at_d20() -> None:
    d, n = 0.20, PLANNED[0.20]
    heading(f"Section 4. Public tests when d is 20% ({n} trials planned): chance, then average trials")
    rows = [
        ("Fixed size, 130 (current rule)", dict(n_max=130, final=exact_test_at(0.05))),
        ("Fixed size with halfway look, 130", dict(n_max=130, final=exact_test_at(0.05), halfway=65)),
        ("Stop at any time, at most 130", dict(n_max=130, stop=stop_at(40))),
        ("Stop at any time, at most 207", dict(n_max=207, stop=stop_at(40))),
        ("Stop at any time with halfway look, at most 207", dict(n_max=207, stop=stop_at(40), halfway=103)),
        ("Early stop of 6.1 with halfway look, 134",
         dict(n_max=134, stop=stop_at(400), final=exact_test_at(0.045), halfway=67)),
    ]
    print("Test | does nothing (false win) | gain of 15 (found) | gain of 30 (found) | loss of 15 (shown)")
    for name, kw in rows:
        cells = []
        for gain in (0.0, GAIN, 2 * GAIN, -GAIN):
            r = public_test(win=chances(d, gain)[0], loss=chances(d, gain)[1], **kw)
            chance = r["worse"] if gain < 0 else r["better"]
            places = 2 if round(100 * chance, 1) >= 100 else 1     # 99.98%, not 100.0%
            cells.append(f"{pct(chance, places)}, {r['trials']:.0f}")
        print(f"{name} | " + " | ".join(cells))


def other_levels_of_disagreement() -> None:
    heading("Section 4. Stop at any time, by disagreement d")
    print("d | planned | fixed test's chance | stop any time, same limit | limit to match the fixed test"
          " | limit / planned | average trials at that limit: +15 / +30 / does nothing"
          " | fewer than planned: +15 / +30")
    for d, n in PLANNED.items():
        fixed = public_test(n, *chances(d, GAIN), final=exact_test_at(0.05))["better"]
        n_max = 2 * n
        found = running(*chances(d, GAIN), stop_at(40), n_max)
        big = running(*chances(d, 2 * GAIN), stop_at(40), n_max)
        none = running(*chances(d, 0.0), stop_at(40), n_max)
        # The smallest limit at which the stop-at-any-time test finds the gain at least as often as the fixed test
        # does at its planned size, and at least 80% of the time.
        limit = next(k for k in range(n, n_max + 1) if found[0][k] >= max(0.80, fixed - 1e-9))
        t15, t30, t0 = (at_limit(c, limit)[2] for c in (found, big, none))
        print(f"{pct(d, 0)} | {n} | {pct(fixed)} | {pct(at_limit(found, n)[0])} | {limit} | {limit / n:.2f}"
              f" | {t15:.0f} / {t30:.0f} / {t0:.0f} | {pct(1 - t15 / n, 0)} / {pct(1 - t30 / n, 0)}")


def two_step_rule() -> None:
    heading("Section 4. The default two-step rule: chance of adopting B, then average trials that are not ties")
    rows = [
        ("Two-step (current)", two_step_adopt, two_step_give_up, 40),
        ("Stop at any time, at most 40", evidence_adopt(40), None, 40),
        ("Stop at any time, with the two-step stop at 10 or fewer of 20", evidence_adopt(40), two_step_give_up, 40),
        ("Stop at any time, at most 60", evidence_adopt(40), None, 60),
    ]
    print("Rule | 50% (does nothing) | 65% | 75% | 85%")
    for name, adopt, give_up, max_trials in rows:
        cells = [decided_trials(rate, max_trials, adopt, give_up) for rate in (0.50, 0.65, 0.75, 0.85)]
        print(f"{name} | " + " | ".join(f"{pct(a)}, {u:.0f}" for a, u in cells))


def round1_replay() -> None:
    heading("Section 5. Replay of Round 1 in the order its trials ran")
    home = Path(os.environ.get("BRIEFBENCH_HOME") or Path.home() / ".briefbench")
    log_path, experiment = home / "log.jsonl", home / "experiments" / "questions-first-round1.json"
    if not (log_path.exists() and experiment.exists()):
        print("Skipped: Round 1's private trial log is not on this computer.")
        return
    created = json.loads(experiment.read_text(encoding="utf-8")).get("created")
    rows = []
    with log_path.open(encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if entry.get("experiment") != "questions-first-round1" or entry.get("kind") != "trial":
                continue
            if entry.get("experiment_created") not in (None, created):
                continue
            kind = ((entry.get("task") or {}).get("source") or {}).get("stratum")
            rows.append((entry["ts"], kind, (entry.get("decision") or {}).get("winner")))
    rows.sort()
    per_trial = ROUND1_TOKENS_M / ROUND1_TRIALS
    used_anytime = used_early = 0
    for kind in ("gap", "no-gap"):
        results = [winner for _, k, winner in rows if k == kind]
        w, l = results.count("b"), results.count("a")
        print(f"{kind}: {len(results)} trials; B won {w}, lost {l}, {len(results) - w - l} ties;"
              f" exact test at the end p = {sign_p(w, l):.2g}")
        for name, threshold in (("stop at any time (40)", 40), ("early stop of 6.1 (400)", 400)):
            ww = ll = 0
            stopped = None
            for i, winner in enumerate(results, 1):
                ww += winner == "b"
                ll += winner == "a"
                if evidence(ww, ll) >= threshold or evidence(ll, ww) >= threshold:
                    stopped = (i, "B better" if ww > ll else "B worse")
                    break
            if stopped:
                print(f"   {name}: stops after trial {stopped[0]}: {stopped[1]}")
            else:
                print(f"   {name}: runs all {len(results)}; final exact test at 4.5%:"
                      f" {exact_test_at(0.045)(w, l)} (p = {sign_p(w, l):.2g})")
            trials = stopped[0] if stopped else len(results)
            if threshold == 40:
                used_anytime += trials
            else:
                used_early += trials
    print(f"Both kinds: {len(rows)} trials, {ROUND1_TOKENS_M:.1f} million tokens ({per_trial:.2f} million a trial)")
    for name, used in (("stop at any time", used_anytime), ("early stop of 6.1", used_early)):
        print(f"   {name}: {used} trials, about {used * per_trial:.1f} million tokens"
              f" ({pct(1 - used / len(rows), 0)} fewer)")


def early_stop_planning() -> None:
    d = 0.20
    heading("Section 6.1. Early stop with the halfway look, when d is 20%: trials to plan")
    current = public_test(130, *chances(d, GAIN), final=exact_test_at(0.05), halfway=65)
    print(f"Current option, fixed size 130 with halfway look: {pct(current['better'])}, {current['trials']:.0f} trials")
    for n in range(130, 137):
        r = public_test(n, *chances(d, GAIN), stop=stop_at(400), final=exact_test_at(0.045), halfway=n // 2)
        print(f"   early stop (0.5%), {n} planned: {pct(r['better'])}, {r['trials']:.1f} trials")
    r = public_test(130, *chances(d, GAIN), stop=stop_at(200), final=exact_test_at(0.04), halfway=65)
    print(f"   early stop with 1% of the allowance (200; final test at 4%), 130 planned:"
          f" {pct(r['better'])}, {r['trials']:.1f} trials")


def reading_sizes() -> None:
    heading("Section 6.2. Random readings that show 'at most k failures' at 95% when none is found")
    for pool, k in ((40, 1), (121, 1), (121, 6)):
        bad = k + 1                                    # one failure more than allowed
        t = first(lambda t: comb(pool - bad, t) / comb(pool, t) <= 0.05)
        print(f"Pool of {pool}, at most {k}: read {t}")


def screen_evidence() -> None:
    heading("Section 6.3. Evidence a ten-task screen can reach")
    for w in (3, 4, 10):
        print(f"{w} wins, no loss: {evidence(w, 0):.2f}")


def checks_against_published_figures() -> None:
    heading("Section 8. Checks against the bench's published figures")
    pub = {0.50: "2.2%", 0.65: "45%", 0.75: "90%"}
    for rate in (0.50, 0.65, 0.75):
        adopted, _ = decided_trials(rate, 40, two_step_adopt, two_step_give_up)
        print(f"Two-step rule, win rate {pct(rate, 0)}: adopts {pct(adopted)} (published {pub[rate]})")
    stop20 = sum(comb(20, w) for w in range(11)) / 2 ** 20
    print(f"Two-step rule, B makes no difference: stops after 20 at 10 or fewer wins {pct(stop20, 0)} (published 59%)")
    q = 0.35                                           # the published example: 35% of trials are not ties
    win, loss = (q + GAIN) / 2, (q - GAIN) / 2
    fixed = public_test(130, win, loss, final=exact_test_at(0.05))
    look = public_test(130, win, loss, final=exact_test_at(0.05), halfway=65)
    null = public_test(130, q / 2, q / 2, final=exact_test_at(0.05), halfway=65)
    print(f"Fixed size 130, 35% not ties, 15-point gain: {pct(fixed['better'], 2)} (published 80.7%);"
          f" with the halfway look {pct(look['better'], 2)} (80.4%)")
    print(f"Same, B makes no difference: stops at the look {pct(null['look'])} (54%), average"
          f" {null['trials']:.1f} trials (95)")


def main() -> None:
    print("# Figures for report.md: stopping a test early")
    checks_against_published_figures()
    population_correction()
    wins_in_a_row()
    public_tests_at_d20()
    other_levels_of_disagreement()
    two_step_rule()
    round1_replay()
    early_stop_planning()
    reading_sizes()
    screen_evidence()


if __name__ == "__main__":
    main()
