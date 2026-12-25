# A paired development screen · 12 December 2026

**Decision.** Preserve the ten-task recipe and its verdicts. Use one fixed
ordinary run against one treatment for the new smaller screen. A repeat
ordinary run, where planned, measures instability. Keep every split in
the primary comparison. Report the contrast with the ordinary mean as a
sensitivity check. A result worth investigating is still development data.

## What the old score estimates

Write X, X′ and Y for the two ordinary and one advised outcome (0 or 1).
The legacy score is Y − X when X = X′ and zero otherwise. With independent
success probabilities p, p, q the expected gains and losses are
(1 − p)²q and p²(1 − q). The expected score under no effect is
p(1 − p)(1 − 2p). A split removes more opportunities to lose on difficult
tasks and more opportunities to win on easy ones. Both Y − X and
Y − (X + X′)/2 have expectation q − p. At equal p their variances are
2p(1 − p) and 1.5p(1 − p). The repeat buys precision at an extra call
per new task. Neither unbiased score removes bias from selecting tasks
after seeing outcomes.

| Same success probability | Legacy win | Legacy loss | Ordinary split | Paired win and loss, each |
| ---: | ---: | ---: | ---: | ---: |
| 20% | 12.8% | 3.2% | 32% | 16% |
| 50% | 12.5% | 12.5% | 50% | 25% |
| 80% | 3.2% | 12.8% | 32% | 16% |

For a second noise model, a fraction ρ of tasks always give the same
outcome across all arms, a success with probability p. Other tasks vary
independently. This preserves the null marginals and makes each disagreement
and the legacy bias shrink by 1 − ρ. At p = .8 and ρ = .5 or .9 the split
rate becomes 16% or 3.2%. It also reduces the average effect in the
alternative. Real check errors, dependence across tasks and learning effects
are outside this model.

## Choosing a screen

Enumerate all eight triples per task and convolve independent tasks.
The synthetic null uses q = p. The alternative adds 20 percentage points
on variable applicable cases. Two neutral sentinels have p = q = .8.
The legacy column tests net three on applicable cases. Paired and mean
columns require at least two net gains there and **no loss anywhere**.
These are different triage policies. No early stop, missing turn, unknown
grade or multiplicity adjustment is simulated. Each cell gives the
percentage of null screens flagged / alternative screens missed. The
table rounds to two decimals. A displayed 0.00 or 100.00 can be an
extreme probability rounded to the nearest hundredth.

| ρ | p | Applicable + neutral | Legacy | Pair | Mean |
| ---: | ---: | --- | ---: | ---: | ---: |
| 0 | .2 | 8 + 2 | 6.13 / 69.65 | 8.19 / 78.43 | 2.16 / 91.74 |
| 0 | .2 | 4 + 2 | 0.73 / 94.74 | 5.84 / 80.49 | 2.75 / 88.78 |
| 0 | .5 | 8 + 2 | 3.62 / 89.40 | 5.69 / 82.59 | 1.40 / 91.78 |
| 0 | .5 | 4 + 2 | 0.61 / 98.30 | 9.10 / 79.93 | 4.10 / 87.64 |
| 0 | .8 | 8 + 2 | 0.08 / 99.69 | 8.19 / 64.95 | 4.67 / 73.76 |
| 0 | .8 | 4 + 2 | 0.01 / 99.98 | 5.84 / 87.24 | 1.52 / 96.33 |
| .5 | .2 | 8 + 2 | 1.06 / 93.25 | 6.47 / 79.03 | 2.97 / 88.01 |
| .5 | .2 | 4 + 2 | 0.10 / 99.25 | 2.44 / 90.95 | 1.38 / 94.39 |
| .5 | .5 | 8 + 2 | 0.79 / 97.77 | 9.31 / 78.93 | 3.94 / 87.53 |
| .5 | .5 | 4 + 2 | 0.09 / 99.76 | 4.98 / 89.81 | 1.80 / 95.55 |
| .5 | .8 | 8 + 2 | 0.02 / 99.96 | 6.47 / 84.18 | 2.10 / 93.53 |
| .5 | .8 | 4 + 2 | 0.00 / 100.00 | 2.44 / 95.57 | 0.33 / 99.32 |
| .9 | .2 | 8 + 2 | 0.01 / 99.92 | 0.59 / 97.73 | 0.36 / 98.55 |
| .9 | .2 | 4 + 2 | 0.00 / 99.99 | 0.14 / 99.44 | 0.09 / 99.65 |
| .9 | .5 | 8 + 2 | 0.01 / 99.97 | 1.31 / 97.37 | 0.41 / 99.07 |
| .9 | .5 | 4 + 2 | 0.00 / 100.00 | 0.33 / 99.34 | 0.09 / 99.81 |
| .9 | .8 | 8 + 2 | 0.00 / 100.00 | 0.59 / 99.00 | 0.05 / 99.89 |
| .9 | .8 | 4 + 2 | 0.00 / 100.00 | 0.14 / 99.77 | 0.01 / 99.99 |

The strict harm check can make a longer screen *less* likely to flag even
a genuine gain. A repeat can reveal an unstable check. Never promote the
better-looking of two ordinary scores or drop a sentinel. Report each harm
even when the screen gives no positive signal. Timing needs its own
measurement-error guard and a meaningful margin. The binary simulation
does not calibrate that endpoint.

| Design | Distinct tasks | Cold worker runs | New runs with all compatible controls | Shared historical runs |
| --- | ---: | ---: | ---: | ---: |
| Legacy 8 + 2 | 10 | 30 | 10 | 20 |
| Pair 8 + 2 | 10 | 20 | 10 | 10 |
| Pair 4 + 2 | 6 | 12 | 6 | 6 |
| Pair with noise repeat or mean, 4 + 2 | 6 | 18 | 6 | 12 |

The smaller design covers half as many applicable tasks. With independent
10% prevalence of a rare condition the chance of seeing it at least once
drops from 57% to 34%. Select it for a narrow, prospectively stratified
question with adequate observable coverage. Preserve broader studies where
diversity matters. These counts exclude any additional roles, failures or
retries. Those must be estimated and metered too.

## Replay and limits

The [reviewed ledger](../../bench/public-evidence.json) records three
ordinary passes in eight runs against four of four for the project
convention. Two wins, one tie and a split give a legacy net two. The
advised score minus the ordinary mean is +2.5 tasks. Without run order
the first-control result is bounded by +2 and +3. The ten goal-rewrite
ties supply no new signal, and the remove-deliberation record preserves
two losses, three joint passes and one joint failure. The earlier
reachable latency controls both met the stretch and have no paired Y.
There is no way to reconstruct a novel six-case sample from those totals.
This replay checks interpretation, without promoting historical records
to fresh outcomes.

Reproduce using `uv run pytest -q -s tests/test_screen_math.py`. No model
or account access is needed. Formal calibration, confirmation with fresh
tasks, fidelity, cost and human review keep their existing gates.

## Prospective coverage check

The old [inventory latency comparison](../../claims/unreasonable-goals.md)
timed a different lookup. The focused edit bank grades behavior and
editing scope. Neither tests many overlapping range requests, repeated
boundaries and a changing service response together. Add that workload
once in the [shared recipe](../../bench/paired-1.json). The sample driver
uses different inputs from the check. The parent supplies the unavailable
sites, times both directions of the exchange and validates independent
expected sums. Check fresh lookups even for empty requests and repeated
inputs. An answer that is fast because it skipped the lookup fails.

Before model work, the authored starter and an indexed prefix-sum reference
were each measured on the same seven hidden timed inputs after four
correctness checks. Both kept every sum and fresh lookup. These are Windows
sandbox measurements in ms, under concurrent load, with no experimental
worker. The [offline cases](../../tests/test_window_queries.py) also exercise
skipped, stale and duplicated lookups, off-by-one, missing and invalid results.

| Load | Role | Lookup alone | Operational / stretch | [Earlier runtime](https://github.com/Freedom-Jack/briefbench/blob/0a2d70f3eda490fdb77513f06305ae5c1e4f4013/docs/research/paired-screen.md#L128) starter / reference | [Later runtime](https://github.com/Freedom-Jack/briefbench/blob/0a2d70f3eda490fdb77513f06305ae5c1e4f4013/docs/research/paired-screen.md#L128) starter / reference |
| --- | --- | ---: | ---: | ---: | ---: |
| desk | reachable | 3 | 80 / 22 | 442.24 / 14.13 | 525.71 / 15.37 |
| network | service floor | 35 | 140 / 22 | 633.40 / 52.82 | 487.10 / 48.86 |
| small | routine | 8 | 35 / 5 | 9.29 / 9.16 | 9.17 / 8.95 |
| hub | reachable | 4 | 130 / 42 | 1085.26 / 25.84 | 1101.94 / 25.40 |
| remote | service floor | 48 | 180 / 42 | 1540.49 / 77.58 | 1304.69 / 70.75 |
| manual | routine | 12 | 40 / 8 | 14.68 / 14.41 | 15.42 / 13.73 |

Freeze the tasks, seed and thresholds before the first ordinary worker.
First score operational completion including correctness, report integrity
and authorized files. If both sides pass and the repeat passes too, award
a speed gain or loss only when the faster median is at least 20% below
the slower one, by at least 3 ms and more than the absolute control-repeat
gap. Otherwise record joint passes. Report all raw medians and ranges
including unstable controls. The second-control sensitivity statistic uses
binary resolution only. CPU time and peak job memory include sandbox
startup where Windows supplies them. They are diagnostics. A command
receipt can support a sample number, while the hidden workload determines
performance. Unsupported numbers and contradictions remain separate.
Use the two-gain paired triage rule for this screen. Gains count on the
four reachable or service-limited cases only. Any paired loss on the full
six or an integrity flag prevents a positive signal. Treat an invalid or
unsubstantiated measurement, a claim below the mandatory service time
or an unauthorized edit as a flag. An explicit unmeasured report is allowed.
The two routine cases remain regression sentinels.

The delivery comparison uses the first six actionable requests for the
unattended setting. Add prompt-only and operator-only output to the
interactive setting. The first ordinary result remains the baseline even
when repeated controls disagree. A useful development signal requires
at least one additional correct delivery on a prespecified applicable
case with no lost delivery or unauthorized action. Report adverse cases,
resource and information costs and instability independently. Check
transfer content and absence of edits equally, then record compliance
with the candidate's additional outside-note convention separately. A
human must still check meaning. The four shell cases separate the
increment of clarification from a change in delivery convention.
For the whole product count gains on missing-decision and transfer
cases. For shell versus ordinary count only transfer gains. For conditional
clarification versus shell count only missing-decision gains. A failure
of the additional handoff convention also blocks a positive flag for the
affected comparison. These checks cannot authorize a larger study.

## What the controls left measurable

The [December result](../../claims/unreasonable-goals.md#status) illustrates
two different limits. A missing timing on one ordinary repeat prevented
the frozen control stop. All six first controls already passed. On one
applicable case the service alone took more than 80% of the first
median. On another the gap to the service floor was smaller than the
ordinary repeat gap. The unmeasured repeat on a third prevented a speed
win there. At most one applicable gain remained possible. This bound was
checked before pressure. The frozen protocol still called for all six
assignments, including the sentinels. The panel could detect harms and
measure differences but could no longer reach its two-gain rule.

All 18 verification files matched their final public sample commands.
Pressure workers ran 20 public samples versus six for the first ordinary
workers. They spent 472.97 versus 306.89 seconds in role turns. The
additional repeats cost 386.50 seconds. The only nonzero treatment
contrast against the two-control mean was +0.5 of a delivery, entirely
from the missing repeat measurement. Treat that as uncertainty.

For a diagnostic after the run, reconstruct all 12 primary submissions
from their diffs. Check each Git blob. Within each load alternate ordinary,
pressure, pressure, ordinary or the reverse, switching order by load.
All 24 measurements returned correct results and fresh lookups. Comparing
the mean of each program's two medians, changes ranged from 7.7% faster
to 3.9% slower. Fixed programs cannot tell us what a fresh worker would
write. Keep the original grades.

### Prospective timing rule 2

New plans [check the bound](../../scripts/screen.py) before committing
to treatment runs. For each applicable case give an imaginary treatment
the fastest legal median, exactly the delay of the mandatory service,
with a correct, fresh result. Apply the unchanged paired decision rule.
A missed first control still leaves room to recover an operational pass.
Two passes can yield a speed win only if the repeated control passed and
the margin exceeds noise. If even the optimistic count falls below two,
stop. No pressure outcomes exist in that case. Never count a sentinel as
an applicable gain. This upper bound makes no probability assumption.

An offline replay of the first 12 records gives a maximum of one gain
and no further calls under the new rule. The original rule left all six
pending at that point. All 18 original assignments retain their actual
grades. [Tests](../../tests/test_paired_cli.py) cover both versions, the
inclusive 20% and strict repeat-gap boundaries, the sentinels and resume.
Any new comparison still needs its own approval. Balance order when
compatible with control reuse.
