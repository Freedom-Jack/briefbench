# Stopping a test early: the CELEUS paper and the bench

Date: 2026-12-11. Research and analysis; written in this repository. Corrected on 2026-12-12, when
[calculations.py](calculations.py) was added: two ranges in section 4 and two figures in sections 6.1 and 7 now
match its output.

> **Status.** This is a recommendation, not a decision. Nothing in [design.md](../../design.md),
> [experiment-protocol.md](../../experiment-protocol.md) or any frozen experiment changes until the maintainer
> chooses. No bench run and no agent CLI was used. The bench data read were the published counts and, for Round 1,
> the order of its 121 trial results (only the label win, loss or tie of each trial) from the private trial log.
> Round 2's results were not read: its plan has the maintainer read them first.

The question: the paper *CELEUS: Certifiable and Efficient LLM Evaluation via E-Processes* reports evaluating a model
with about 5% of a test set. Can its method cut the number of runs the bench needs, and what would it change in the
bench's rules for when a test stops?

Terms used below. A **trial** runs one task once with the plain prompt (A) and once with the advice under test (B).
B **wins** a trial when its run passes the check and A's fails; B **loses** it in the reverse case; otherwise the
trial is a **tie** (both passed or both failed). **Disagreement**, written d, is the share of tasks on which two runs
of the plain prompt disagree; the bench measures it before a public test. The **planned gain** is the smallest gain in
pass rate a public test is sized to find: 15 points by default. The **error allowance** is the 5% chance, fixed in
advance, that a test reports a difference when there is none.

## Short answer

- **The paper.** Its correct title is *CELEUS: Certifiable and Efficient LLM Evaluation via E-Processes*, by Zhijian
  Zhou, Zesheng Ye, Zhaorun Chen, Bo Li and Feng Liu (NeurIPS 2026; arXiv 2606.20820, version 3 of 7 Nov 2026). It
  measures one model's score on a large test set. It grades the model's answers one at a time and stops once the
  score's 95% interval is 5 points wide. The interval stays correct even though the moment of stopping depends on
  what was seen. In a synthetic check, an earlier method of this kind (Cer-Eval) missed its promised 95% coverage:
  16.1% of its intervals missed the true score instead of at most 5%.
- **Where the 5% comes from.** On three classification and multiple-choice sets of 68,221 to 127,600 items, CELEUS
  graded 2.8% to 4.6% of the items: 3,156 to 5,840 graded answers. That is 54% to 62% fewer than a plain
  stop-at-any-time method needed. It is not compared with a test of a planned size. And the model under test had
  already answered every item: only the grading was rationed.
- **The 5% does not carry over to the bench.** On the bench, producing an answer is the costly step and grading is
  nearly free. Round 1's 242 worker runs used 29.7 million tokens, while its check is a script that calls no model.
  The bench's task banks hold 10 to 48 tasks, a public test uses a fresh task for every trial, and a second run of
  the same task can give a different result. The number of trials a test needs follows from the size of the gain and
  the disagreement: 52 to 183 trials for a 15-point gain. The size of a task pool does not set it.
- **The statistics behind the paper do apply, at a cost.** I calculated exactly what its kind of test would do with
  the bench's own planning model. At the bench's planned sizes, a test that may stop after any trial finds a real
  15-point gain 53% to 59% of the time; the current fixed-size test finds it 80% of the time. To get back to 80%,
  the most trials it may use must grow 1.3 to 1.7 times. It saves many trials only when the gain is about twice the
  planned one (46 trials instead of 130 when d is 20%). When the advice does nothing, the most common outcome on the
  bench, it runs longer. The default two-step rule also does better than a stop-at-any-time version of it. An
  independent 2026 study of paired LLM comparisons found the same cost: about twice the items (Kotawala).
- **Round 1, replayed.** In the order its 121 trials ran, a stop-at-any-time test would have stopped the
  missing-fact tasks after 10 of 52 trials, and shown the harm on complete prompts after 45 of 69 trials. That is 55
  trials and about 16 million tokens instead of 121 trials and 35 million. Round 1's gain was 77 points against a
  planned 15, which is the case in which stopping early saves the most.
- **What could help the bench.**
  1. *An optional early stop for clear results, added to the current fixed-size test.* Spend 0.5% of the 5% error
     allowance on a running evidence score checked after every trial, keep the final exact test with the other
     4.5%, keep the halfway look, and plan about 3% more trials. When d is 20%, this keeps the 80% chance of finding
     a 15-point gain. It uses 119 trials instead of 129 at the planned gain, 70 instead of 130 when the gain is twice
     that, and 97 instead of 94 when the advice does nothing. On Round 1 it would have used 83 trials instead of
     121. It also leaves a valid, stricter result when a usage limit stops a test before its planned end.
  2. *Fewer readings by people.* Where people grade (blind picks, brief reviews, reading final answers), the paper's
     setting fits best: an automatic grader scores every item and a person reads a sample. At the bench's sizes, tens
     of items to about 120, the saving is modest.
- **Nothing changes now.** No rule, skill text or frozen experiment changed, and no model ran. Whether to build
  item 1 for the next public test is the maintainer's decision.

## 1. The paper

### The problem it addresses

To estimate a model's score on a large test set without grading every answer, one can grade a sample and report an
interval around the estimate. A common shortcut keeps grading until the interval is narrow enough. Ordinary 95%
intervals are not valid under that shortcut: when the decision to stop depends on the interval itself, the interval
misses the true score more than 5% of the time. The paper calls this a gap between theory and practice. Its own
check of Cer-Eval (Wang, Chen, Li and Xu, 2025), the method it improves on, found 16.1% misses in a synthetic
setting with a promised 5% (its Table 1). Cer-Eval's proof covered a fixed split of the items, while its algorithm
learned the split from the graded answers.

### How it works

CELEUS combines three parts.

1. **A running evidence score (an e-process).** For every candidate value of the true score, a number starts at 1
   and is updated after each graded answer. If that candidate is the true score, the chance that its number ever
   reaches 1/a is at most a, however often it is checked (Ville's inequality). The interval at any moment is the set
   of candidates whose numbers are still below 1/a. So evaluation may stop as soon as the interval is narrow enough,
   and the 95% promise still holds. The construction follows Waudby-Smith and Ramdas (2024).
2. **A cheap guess for every item.** A small model (7 to 8 billion parameters, not trained for the task) guesses
   whether the large model's answer is wrong. The estimate starts from the guesses and corrects them with the graded
   answers.
3. **Grading where the guess is least reliable.** The next item to grade is drawn at random, with higher chances
   for items where the guess is likely to be off, and a minimum chance for every item. Each graded correction is
   weighted by one over its chance of being drawn, which keeps the estimate unbiased (the Horvitz–Thompson rule).

A claim about the wider population, beyond the items in the pool, adds a correction that depends only on the pool's
size: plus or minus √(log(2/0.025) / (2N)) for N items.

### What it found

Graded answers needed for a 95% interval 5 points wide (median over six pairs of models and 50 runs; the paper's
Table 2):

| Test set (items) | Plain stop-at-any-time method | CELEUS without the cheap guess | CELEUS | Share of the set CELEUS graded |
| --- | --- | --- | --- | --- |
| SST-2 (68,221) | 6,889 | 3,844 | 3,156 | 4.6% |
| MMLU (115,700) | 8,144 | 5,110 | 3,242 | 2.8% |
| AG News (127,600) | 15,336 | 8,298 | 5,840 | 4.6% |

The intervals kept their promise: misses stayed between 2.1% and 3.0%. The cheap guesses added 10% to 23% of the
saving; the rest came from the way the score is built. On free-text generation scored for toxicity, the saving was
29% (529 graded items against 746). The authors' code is public under the MIT license.

### What the paper says about its own limits

- **Only grading is saved.** In the experiments, the model under test had already answered all items; the
  practical rules for choosing items use those answers (its appendix J). The saving pays when grading one item costs
  more than about 1 to 3 milliseconds of computing time.
- **Small pools.** The population correction depends on the number of items in the pool, not on how many were
  graded. For a small pool it can stay a large part of the interval.
- **Fixed results.** Each item is assumed to have one fixed result. A claim about the population needs items drawn
  independently from it.
- **Not tested with people.** Grading by human preference was not tested.
- **Wider intervals.** Being valid at any stopping time makes the intervals wider than those of a method with a
  sample size fixed in advance (its appendix M).

## 2. How the bench decides today

- **Two-step rule**, the default, for the maintainer's own decisions from blind picks: after the first 20 trials
  that are not ties, adopt B at 16 or more wins and stop at 10 or fewer; otherwise go on to 40 and adopt at 27 or
  more. It adopts a useless B 2.2% of the time and finds a 75% win rate 90% of the time
  ([design.md](../../design.md), "Decision rules").
- **Fixed-size rule**, for public tests: the number of trials is planned from a calibration of the plain prompt, and
  one exact test runs after the last trial. `score` shows no result before then, so nobody can stop when the numbers
  look good. An optional halfway look stops the test, without a win, unless B is ahead. A trick is marked better
  only after a second test agrees ([experiment-protocol.md](../../experiment-protocol.md), section 8).
- **Development screens**: ten tasks, each run once with B, read by fixed descriptive rules. They are never
  evidence ([bench.md](../../bench.md), "Reading the results").

So the bench already avoids the problem the paper solves. Its public test is never stopped on what it shows, and its
two-step rule has exact error rates for its two looks. What the bench lacks is a valid way to stop *early*.

## 3. Why the 5% does not carry over

| What the paper assumes | What the bench has |
| --- | --- |
| A pool of 68,221 to 127,600 items | Banks of 10 to 48 tasks for screens. A public test makes one fresh task per trial, so it has no pool of unused tasks to choose from |
| The model under test has answered every item; grading is the costly step | Producing an answer is the costly step: a median of about 0.12 million tokens per worker run. The check is a script that calls no model |
| Each item has one fixed result | A second run of the same task can pass where the first failed |
| The goal is an interval 5 points wide around one model's score | The goal is a decision: is B better than A, worse, or not shown to differ, for each kind of task |
| The population correction is small: ±0.006 at 68,221 items | The same correction is ±0.47 at 10 tasks, ±0.21 at 48 and ±0.13 at 130: larger than the 15-point gain being tested |
| A cheap guess of each answer's correctness exists | Nothing predicts whether a coding agent's run passes a hidden check without running it |

The bench already uses the part of the idea that fits. Its two plain runs per task are made once and shared by every
trick. When both plain runs pass every task of the kinds where the advice applies, the advice has no room to help,
and the bench skips its runs (the "no room" stop). This spends runs only where a difference is possible.

## 4. What a stop-at-any-time test would do to the bench's rules

### The evidence score used here

For the question "does B win more trials than it loses?", ties carry no information. After W wins and L losses
(D = W + L), the evidence that B is better is

E(W, L) = 2^(D+1) · W! · L! / (D+1)! · P(Binomial(D+1, ½) ≤ W).

It averages, over all win rates from 50% to 100% weighted equally, how much better the observed wins and losses fit
that win rate than a coin flip. E(L, W) measures the evidence that B is worse. When B makes no difference, the chance
that either score ever reaches 40 is at most 1 in 40 (2.5%). The two together match the current two-sided 5% test.
The independent study by Kotawala, below, used a score of the same family.

Wins in a row, with no loss, that each test needs:

| Test | Wins in a row |
| --- | --- |
| Current fixed-size exact test, checked once at the end | 6 |
| Stop-at-any-time score, 2.5% for each direction (reaches 40) | 8 |
| Early stop of section 6.1, 0.25% for each direction (reaches 400) | 12 |

### Public tests

Exact results for the kind of task where the advice should help, when d is 20%. The bench then plans 130 trials for
a 15-point gain. Each cell gives the chance of the result in brackets, then the average number of trials used.

| Test | Advice does nothing (false win) | Gain of 15 points (found) | Gain of 30 points (found) | Loss of 15 points (shown) |
| --- | --- | --- | --- | --- |
| Fixed size, 130 (current rule) | 1.5%, 130 | 80.7%, 130 | 99.9%, 130 | 80.7%, 130 |
| Fixed size with halfway look, 130 (current option) | 1.5%, 94 | 80.4%, 129 | 99.9%, 130 | 0.1%, 66 \* |
| Stop at any time, at most 130 | 0.9%, 129 | 56.8%, 97 | 98.8%, 46 | 56.8%, 97 |
| Stop at any time, at most 207 | 1.1%, 204 | 80.9%, 120 | 99.98%, 46 | 80.9%, 120 |
| Stop at any time with halfway look, at most 207 | 1.1%, 149 | 80.9%, 119 | 99.98%, 46 | 44.6%, 84 \* |
| Fixed size with the early stop of 6.1 and halfway look, 134 | 1.5%, 97 | 80.6%, 119 | 99.9%, 70 | 7.6%, 66 \* |

\* The halfway look stops most harmful advice at the look, without a "worse" label. This is how the current option
already works.

The same comparison for other levels of disagreement:

| d | Trials planned now | Stop at any time with the same limit: chance of finding 15 points | Limit needed to match the fixed-size test's chance (80.0% to 81.2%) | Average trials at that limit: gain of 15 / gain of 30 / advice does nothing |
| --- | --- | --- | --- | --- |
| 0% | 52 | 52.8% | 68 | 51 / 27 / 68 |
| 5% | 72 | 58.9% | 103 | 66 / 31 / 103 |
| 15% | 112 | 58.1% | 169 | 101 / 41 / 167 |
| 20% | 130 | 56.8% | 207 | 120 / 46 / 204 |
| 25% | 147 | 55.2% | 239 | 138 / 51 / 235 |
| 35% | 183 | 52.9% | 310 | 178 / 62 / 304 |

Read across, a pure stop-at-any-time test:

- **needs a higher limit** of trials, 1.3 to 1.7 times today's planned number, to keep the 80% chance;
- **saves little at the planned gain**: 2% to 10% fewer trials than today's fixed number;
- **saves a lot only for large gains**: 49% to 66% fewer trials when the gain is twice the planned one;
- **costs more when the advice does nothing**: up to the whole higher limit, unless the halfway look is kept. On the
  [leaderboard](../../../bench/campaign.md), 16 of 59 entries ended because the plain prompt already met the check,
  and of the 14 compared directly with the plain prompt, 5 showed a gain. Advice that does nothing is the common
  case.

### The default two-step rule

Chance of adopting B, then the average number of non-tie trials used, by B's true win rate among them:

| Rule | 50% (advice does nothing) | 65% | 75% | 85% |
| --- | --- | --- | --- | --- |
| Two-step (current) | 2.2%, 28 | 44.8%, 35 | 89.7%, 31 | 99.9%, 23 |
| Stop at any time, at most 40 | 1.1%, 40 | 22.0%, 36 | 69.0%, 28 | 98.2%, 17 |
| Stop at any time, with the two-step stop at 10 or fewer of 20 | 1.1%, 28 | 22.0%, 34 | 68.9%, 27 | 98.2%, 17 |
| Stop at any time, at most 60 | 1.2%, 60 | 35.5%, 51 | 89.1%, 32 | 99.9%, 17 |

The two-step rule is already a well-tuned plan with two looks. Its stop-at-any-time version is faster only when B
wins about 85% of the time.

### Other studies agree

- Kotawala (poster, NeurIPS 2026 workshop "E-Values: From Statistics to ML") replaced the exact McNemar test, the
  bench's test, with a stop-at-any-time score of the same family on 49 real paired comparisons of LLMs. 37
  comparisons were significant with the fixed-size test and 33 with the stop-at-any-time score. Intervals were 1.6
  to 1.9 times wider, and the items needed to settle a difference roughly doubled.
- Sokolova and Sokolov (arXiv 2602.06379, February 2026) compared monitoring rules for two-arm trials with a pass/fail
  outcome. With a planned schedule of looks, a calibrated group-sequential rule had the most power, and the e-value
  rule kept its error promise with moderate power. The gap reversed under checking after every patient. They
  recommend combining e-values with established designs, as section 6.1 does.

## 5. Replay: Round 1

Round 1 compared the plain prompt with the variant `variants/questions-first` on 121 generated tasks
([claims/README.md](../../../claims/README.md), Round 1 row). Its plan fixed 52 trials where the prompt left out a fact
and 69 where it was complete, with a halfway look after 26 trials of the first kind. It used 242 worker runs (29.7
million tokens) and 360 short calls for the skill (5.2 million tokens): about 0.29 million tokens per trial. The
trials of the two kinds ran alternately. The table follows them in the order they ran.

| Kind of task | Planned trials | Result at the end | Stop at any time (2.5% each direction) | Early stop of 6.1 (0.25% each direction), then the final test |
| --- | --- | --- | --- | --- |
| Prompt left out a fact | 52 | B won 40, lost 0, 12 ties | Stops after trial 10: B better | Stops after trial 14: B better |
| Prompt was complete | 69 | B won 0, lost 11, 58 ties | Stops after trial 45: B worse | Runs all 69; the final test shows B worse (p = 0.001) |
| Both | 121 trials, 34.9 million tokens | Label "worse" | 55 trials, about 15.9 million tokens (55% fewer) | 83 trials, about 23.9 million tokens (31% fewer) |

The label would not have changed. The saving is large because Round 1's effects were large: 77 points of gain where
a fact was missing, against a planned 15, and 11 losses without a single win on complete prompts. Advice with a
gain near the planned size would save far less (section 4).

## 6. What could help the bench

### 6.1 An optional early stop for clear results in public tests

A proposal, not adopted:

- **The rule.** `init` freezes an optional share of the error allowance for an early stop, for example 0.5%. After
  every trial the runner computes the two evidence scores of section 4 for each kind of task. If either reaches 400,
  the kind stops: B is better, or B is worse. Otherwise the final exact test runs at the planned end with the
  remaining 4.5%. The halfway look stays as it is. By the union bound, a useless B can still be called better at most
  0.25% + 2.25% = 2.5% of the time, as now.
- **No peeking.** The runner checks the score itself and shows nothing to a person before a stop or the end. The
  rule of [experiment-protocol.md](../../experiment-protocol.md) that `score` shows no result before the end still
  holds.
- **Planning.** `scripts/plan_trials.py` would add about 3% to the planned trials, so that the chance of finding the
  planned gain stays at least that of the current option: 130 becomes 134 when d is 20% (80.6% against 80.4%).
- **Effect, when d is 20%.** At the planned gain, 119 trials instead of 129 (the current option with the halfway
  look). When the gain is twice the planned one, 70 instead of 130. When the advice does nothing, 97 instead of 94.
  Round 1 would have used 83 trials instead of 121.
- **A valid result when a test is cut short.** A usage limit or the token guardrail can stop a test before its
  planned end. Today such a test has no verdict: the comparison stays incomplete. With the early stop, the scores
  up to that point are still a valid test, at the stricter level of 0.25% for each direction.
- **Cost to build.** A rule field in the experiment format (added, never renamed), about 30 to 40 lines in
  `stats.py`, `score` and `scripts/run_tasks.py`, the planning calculation, and offline tests of the exact error
  rates against this report's figures. No new dependency. Frozen experiments keep their rules; only new experiments
  could use it.

### 6.2 Fewer readings by people

The paper's setting matches the places where people grade: the outputs already exist, and reading them is the costly
step. Examples are the blind picks of interactive trials, the fidelity review of B's briefs, and the reading of both
runs' final answers that a plan may require before its verdict. Reading by people has been the slow step so far. Round
1's fidelity review was stopped before any brief was read, and Round 2's verdict still waits on a reading of its
final answers ([build-plan.md](../../build-plan.md)).

A design in the paper's form for a future plan:

1. An automatic grader scores every item. Examples are `scripts/check_briefs.py`, which calls no model, or the
   bench's judge from a third vendor.
2. A person reads items drawn at random, with higher chances for items the grader flags or is unsure about, and a
   minimum chance for every item.
3. A weighted count gives a running interval for the true failure rate in the pool. Reading stops when the interval
   is narrow enough, or as soon as the failures exceed what the plan allows.

At the bench's sizes the saving is modest. To show "at most one failure among 40 items" when none are found, a
person must read 31 items chosen at random. For "at most one among 121 briefs", 94 items; for "at most 6 among 121"
(5%), 42 items. A good grader shortens the reading when failures exist, by sending the person to them first. It
cannot remove the random reading needed to show that there are none. The paper did not test grading by people, and
no published record measures how often the bench's judge agrees with the maintainer: Rounds 1 and 2 ran without a
judge. This is worth building only when a plan needs more than about 100 readings.

### 6.3 What not to take from the paper

- **Replacing the two-step rule** (section 4): it would find real effects less often.
- **Choosing tasks at random from the bank with reweighting, for screens.** With ten tasks no screen can reach any
  claim. Even ten wins in ten tasks give an evidence score of 186; three wins without a loss give 3.75. The bench's
  choice of tasks before seeing results, its regression sentinels and its "no room" stop already put runs where
  they can show something.
- **The population correction** (section 3): at the bench's sizes it is larger than the effects being measured.
- **Adding screen evidence to test evidence.** E-values from separate stages may be multiplied, even when the
  decision to continue depended on the first stage. But the bench keeps development tasks out of evidence on
  purpose, and a public claim needs a second, independent test.
- **A correction for many tests across tricks.** E-values allow corrections that hold when tests share data (the
  e-BH procedure). The board's bound of K / 1,600 false "better" marks after K tests already holds when tests share
  plain runs, because an expected count adds up whatever the dependence.

## 7. What adopting 6.1 would take

1. The maintainer decides whether the next public test should be able to stop early, and with what share of the 5%:
   0.5% is used above; 1% stops sooner, for example 112 instead of 129 trials at the planned gain, but lowers the
   chance of finding it from 80.4% to 77.9% unless more trials are planned.
2. Build it under the build plan's phase order, with offline tests only. It needs no model runs.
3. Use it first in a new experiment. Frozen experiments, Round 2 included, keep their rules.

## 8. How the numbers were calculated

- **The model of a trial** is the one in [experiment-protocol.md](../../experiment-protocol.md), section 8. With
  disagreement d and a true gain Δ, B wins a trial with chance d/2 + Δ, loses with chance d/2, and the rest are ties.
  A loss of Δ swaps the two. The planned numbers of trials are the bench's own: 52, 72, 112, 130, 147 and 183 for d
  of 0%, 5%, 15%, 20%, 25% and 35% (q = d + 0.15 in that section's table).
- **Exact calculation, no simulation.** A dynamic program follows the chance of every count of wins and losses after
  each trial, and applies each test's stopping rule. The early stop of 6.1 combines the score (stop at 400 for each
  direction) with the exact two-sided sign test at 4.5% at the planned end.
- **Checked against the bench's published figures.** The same code reproduces them. Two-step rule: 2.2% false
  adoption, 44.8% at a 65% win rate (published as 45%), 89.7% at 75% (90%), and a stop after 20 non-tie trials 59% of
  the time when B makes no difference. Fixed size, 130 trials with 35% of trials not ties: 80.65% (80.7%); with the
  halfway look 80.37% (80.4%); when B makes no difference it stops at the look 54.2% of the time and uses 94.8 trials
  on average (54% and 95).
- **"Advice does nothing"** uses d as the share of trials that are not ties (20% when d is 20%). The bench's published
  halfway-look example used 35%; both give about 94 to 95 trials.
- **Round 1's order** of 121 compared trials and one failed and rerun trial came from the private trial log
  (`~/.briefbench/log.jsonl`). Only each trial's kind of task and its win, loss or tie label were read. Tokens are the
  report's totals divided evenly over trials.
- **Population correction:** √(log(2/0.025) / (2N)), the paper's correction for scores between 0 and 1.
- **Reading sizes:** the smallest number t of random readings with C(N − K, t) / C(N, t) ≤ 0.05 when K = k + 1 items
  fail. This is the chance of reading no failure among t items when the pool holds one failure more than allowed.
- **[calculations.py](calculations.py)** recomputes every figure in this report with Python's standard library in
  under a minute: run `python3 docs/research/anytime-valid-stopping/calculations.py` from the repository root. Its
  Round 1 replay reads the private trial log and is skipped where that log is absent; it prints only counts and
  stopping points.

## Sources

Read in full or in the parts cited:

- Zhijian Zhou, Zesheng Ye, Zhaorun Chen, Bo Li and Feng Liu, [CELEUS: Certifiable and Efficient LLM Evaluation via
  E-Processes](https://arxiv.org/abs/2606.20820), arXiv 2606.20820, version 3 of 7 Nov 2026, NeurIPS 2026, CC BY 4.0;
  main text and appendices A.1–A.3, J, L.1, L.3 and M. Code: [zyecs/celeus](https://github.com/zyecs/celeus), MIT
  license.
- Anany Kotawala, [Anytime-Valid Pairwise Testing for Incrementally Revealed LLM
  Benchmarks](https://neurips.cc/virtual/2026/172171), poster at the NeurIPS 2026 workshop "E-Values: From
  Statistics to ML" ([OpenReview](https://openreview.net/forum?id=WuqCrlFUiE)); abstract only.
- Alexandra Sokolova and Vadim Sokolov, [E-values for Adaptive Clinical Trials: Anytime-Valid Monitoring in
  Practice](https://arxiv.org/abs/2602.06379), arXiv 2602.06379, February 2026; abstract only.
- The bench's own records: [design.md](../../design.md) ("Decision rules", "A method for public results"),
  [experiment-protocol.md](../../experiment-protocol.md) (section 8), [bench.md](../../bench.md),
  [build-plan.md](../../build-plan.md), [claims/README.md](../../../claims/README.md) and the
  [leaderboard](../../../bench/campaign.md).

Cited by the CELEUS paper and named here for its methods, not read for this report:

- Ganghua Wang, Zhaorun Chen, Bo Li and Haifeng Xu, [Cer-Eval: Certifiable and Cost-Efficient Evaluation Framework
  for LLMs](https://arxiv.org/abs/2505.03814), arXiv 2505.03814, 2025.
- Ian Waudby-Smith and Aaditya Ramdas, "Estimating means of bounded random variables by betting", *Journal of the
  Royal Statistical Society, Series B* 86(1), 2024; and "Confidence sequences for sampling without replacement",
  NeurIPS 2020.
- Aaditya Ramdas and Ruodu Wang, "Hypothesis testing with e-values", *Foundations and Trends in Statistics*, 2025.

Found in the search but not read: E-valuator ([arXiv 2512.03109](https://arxiv.org/abs/2512.03109)); Deadline-Valid
Replay ([ICML 2026](https://icml.cc/virtual/2026/80034)); Anytime-Valid Inference for Online Ranking of Large
Language Models ([ICML 2026](https://icml.cc/virtual/2026/poster/66048)); Anytime-Valid LLM Evaluation with
Cost-Aware Adaptive Generation Depth ([NeurIPS 2026](https://neurips.cc/virtual/2026/172160)); Adaptive auditing of
AI systems with anytime-valid guarantees ([arXiv 2605.07002](https://arxiv.org/abs/2605.07002)); Resolution
Diagnostics for Paired LLM Evaluation ([arXiv 2605.30315](https://arxiv.org/abs/2605.30315)).
