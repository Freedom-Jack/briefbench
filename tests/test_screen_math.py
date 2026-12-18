"""Exact finite synthetic enumeration and replay of reviewed aggregates. No sampling or CLI calls."""
from collections import defaultdict
from itertools import product
import json
from math import prod
from pathlib import Path

import pytest


def outcomes(p, q, correlation=0):
    # A fraction of tasks are deterministic for all three arms. On the rest they vary independently.
    for a, repeat, b in product((0, 1), repeat=3):
        probability = (1 - correlation) * prod(x if ok else 1 - x for ok, x in zip((a, repeat, b), (p, p, q)))
        probability += correlation * (p if a else 1-p) * (a == b == repeat)
        yield probability, (b-a if a == repeat else 0, b-a, b-(a+repeat)/2), a != repeat


@pytest.mark.parametrize("p,w,l", [(.2, .128, .032), (.5, .125, .125), (.8, .032, .128)])
@pytest.mark.parametrize("rho", [0, .5, .9])
def test_repeat_filter_bias_and_symmetric_alternatives(p, w, l, rho):
    rows = list(outcomes(p, p, rho))
    assert sum(prob for prob, _, _ in rows) == pytest.approx(1)
    assert sum(prob for prob, _, split in rows if split) == pytest.approx(2*p*(1-p)*(1-rho))
    assert sum(prob for prob, score, _ in rows if score[0] > 0) == pytest.approx(w*(1-rho))
    assert sum(prob for prob, score, _ in rows if score[0] < 0) == pytest.approx(l*(1-rho))
    for index in (1, 2):
        for q in [p, min(1, p+.2)]:
            expected = sum(prob * scores[index] for prob, scores, _ in outcomes(p, q, rho))
            assert expected == pytest.approx((q-p)*(1-rho))


def flag(n, p, q, rho, method):
    # Joint probability of a net score and any harm. Two neutral sentinels always use p=q=.8.
    mass = {(0, False): 1}
    for i in range(n+2):
        step = defaultdict(float)
        for prob, scores, _ in outcomes(*( (p, q) if i < n else (.8, .8) ), rho):
            for (score, harm), prior in mass.items():
                step[score + (scores[method] if i < n else 0), harm or scores[method] < 0] += prior * prob
        mass = step
    assert sum(mass.values()) == pytest.approx(1)
    # Compare a net-three practice without early exits to a conservative follow-up trigger.
    return sum(v for (s,h), v in mass.items() if (s >= 3 if method == 0 else s >= 2 and not h))


def test_flag_miss_and_false_flags():
    document = (Path(__file__).parents[1]/"docs/research/paired-screen.md").read_text(encoding="utf-8")
    for rho in (0, .5, .9):
        for p in (.2, .5, .8):
            for n in (8, 4):
                cells = [str(rho).lstrip("0") or "0", str(p).lstrip("0"), f"{n} + 2"]
                for k in range(3):
                    false = flag(n, p, p, rho, k)
                    miss = 1 - flag(n, p, p+.2, rho, k)
                    print(rho, p, n, ("legacy","pair","mean")[k], round(false*100, 3), round(miss*100, 3))
                    assert 0 <= false < 1 - miss <= 1
                    cells.append(f"{false*100:.2f} / {miss*100:.2f}")
                assert "| " + " | ".join(cells) + " |" in document


def test_replay_only_identifiable_historical_contrasts():
    data = json.loads((Path(__file__).parents[1]/"bench/public-evidence.json").read_bytes())["comparisons"]
    counts = {key: value["counts"] for key, value in data.items() if "counts" in value}
    # All four B passed. The split A could be (0,1) or (1,0). Neither order can be imputed.
    seen = counts["project-convention"]
    assert seen["control_pass"] == [3,8] and seen["treatment_pass"] == [4,4]
    first_net = {4 - (1 + first) for first in (0,1)}
    assert first_net == {2, 3} and 4 - seen["control_pass"][0]/2 == 2.5
    assert seen["wins"] == 2 and seen["split"] == 1
    assert counts["goal-rewrite"]["ties"] == 10
    assert counts["stretch-target"]["stretch_pass"] == [2,2]
    assert not data["stretch-target"]["treatment_ran"]
    assert counts["remove-deliberation"]["both_pass"] == 3 and counts["remove-deliberation"]["both_fail"] == 1
