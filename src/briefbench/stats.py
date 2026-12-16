"""Exact paired comparisons and intervals under the frozen rules in experiment-protocol.md."""
from math import comb, copysign, inf, sqrt
from statistics import NormalDist

def _boundary(inside, outside, keep):
    """Bisect from the accepted end towards the rejected end, in either direction."""
    for _ in range(60):
        mid = (inside + outside) / 2
        inside, outside = (mid, outside) if keep(mid) else (inside, mid)
    return (inside + outside) / 2

def sign_test(wins: int, losses: int) -> float:
    """Exact two-sided p-value of wins against losses, ties left out."""
    n = wins + losses
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(wins, losses) + 1)) / 2 ** n)

def interval(wins: int, n: int, level: float = 0.95) -> tuple[float, float]:
    """Clopper-Pearson interval for the win rate, by bisection on the binomial."""
    if n == 0:
        return 0.0, 1.0
    tail = (1 - level) / 2
    def cdf(k, p):
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
    lower = 0.0 if wins == 0 else _boundary(0.0, 1.0, lambda p: 1 - cdf(wins-1, p) < tail)
    upper = 1.0 if wins == n else _boundary(0.0, 1.0, lambda p: cdf(wins, p) > tail)
    return lower, upper

def net_interval(wins: int, losses: int, trials: int, level: float = 0.95) -> tuple[float, float]:
    """Union bound on decided share and win rate. Take extrema of share × (2 × rate − 1) over their four corners."""
    if trials == 0:
        return -1.0, 1.0
    each = 1 - (1 - level) / 2
    shares, rates = interval(wins + losses, trials, each), interval(wins, wins + losses, each)
    corners = [q * (2 * p - 1) for q in shares for p in rates]
    return min(corners), max(corners)

def tango_interval(wins: int, losses: int, trials: int, level: float = 0.95) -> tuple[float, float]:
    """Invert Tango's 1998 paired score test, |T(d)| ≤ z. See experiment-protocol.md §8."""
    if trials == 0:
        return -1.0, 1.0
    z, n = NormalDist().inv_cdf(1 - (1 - level) / 2), trials

    def t_stat(d: float) -> float:
        b, c = (2 * n - wins + losses) * d - wins - losses, -losses * d * (1 - d)
        a_wins = (-b + sqrt(max(b * b - 8 * n * c, 0.0))) / (4 * n)    # A's chance to win a trial, were the difference d
        top, spread = wins - losses - n * d, n * (2 * a_wins + d * (1 - d))
        return 0.0 if top == 0 else top / sqrt(spread) if spread > 0 else copysign(inf, top)

    estimate = (wins - losses) / n
    lower = -1.0 if t_stat(-1.0) <= z else _boundary(estimate, -1.0, lambda d: t_stat(d) <= z)
    upper = 1.0 if t_stat(1.0) >= -z else _boundary(estimate, 1.0, lambda d: t_stat(d) >= -z)
    return lower, upper

def median_interval(values: list[float], level: float = 0.95) -> tuple[float, float] | None:
    """Exact median interval from symmetric order statistics. None if no rank fits the binomial tail."""
    values, n = sorted(values), len(values)
    k, below = 0, 0                                  # below: the sum of C(n, i) for i < k
    while k < n and (below + comb(n, k)) / 2 ** n <= (1 - level) / 2:
        below, k = below + comb(n, k), k + 1
    return (values[k - 1], values[n - k]) if k else None


def decide(winners: list[str], trials: int, rule: dict) -> tuple[str, int, int]:
    """Return state, wins and decided pairs at the two-step look. Trials include ties, winners exclude them."""
    first, second = winners[:rule["first"]], winners[:rule["second"]]
    if len(first) < rule["first"]:
        state = "no-difference" if trials >= rule["max_trials"] else "collecting"
        return state, winners.count("b"), len(winners)
    wins = first.count("b")
    if wins >= rule["adopt_first"] or wins <= rule["stop_first"]:
        return ("adopt" if wins >= rule["adopt_first"] else "stop"), wins, len(first)
    if len(second) < rule["second"]:
        return "continue", winners.count("b"), len(winners)
    wins = second.count("b")
    return ("adopt" if wins >= rule["adopt_second"] else "stop"), wins, len(second)


def decide_fixed(wins: int, losses: int, trials: int, rule: dict) -> str:
    """One two-sided sign test on the first fixed N trials. The caller excludes any later pairs."""
    if trials < rule["trials"]:
        return "collecting"
    if sign_test(wins, losses) > rule["alpha"]:
        return "no-difference"
    if losses > wins:
        return "harm"
    return "benefit" if (wins - losses) / trials >= rule["net_min"] else "below-threshold"
