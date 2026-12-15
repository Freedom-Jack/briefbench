# Design note: B04, N24 and N27 (no calls, nothing approved)

This note is design only. It builds no harness, runs nothing and approves nothing.

Two kinds of item appear below:
- **Feasibility checks** are offline and cost nothing. Any worker may do them.
- **Plans** are proposals. Each needs the owner's yes, its budget stated first and its card frozen before it runs.

Every budget is a forecast from this order's receipts:
- The point estimate is the observed median per run.
- The range runs from the observed minimum to the maximum.
- Add 15% headroom for the cap, so that a cap stop does not turn a pair into an infrastructure fault, as happened in both N24 rounds.

Three distinctions run through all three items:

| Distinction | B04 | N24 | N27 |
| --- | --- | --- | --- |
| Resource benefit vs quality non-inferiority | Fewer tokens and less time shown. Quality shown only as 8/8 ties, with no margin. | Lower list-price cost shown. Quality shown only as no check loss over 4 pairs. | Fewer tokens shown. Quality at ceiling: all iterations passed in both arms. |
| List price vs plan allowance | Tokens and time were measured, not price or allowance. | The effect exists only in list price: cost −36%, tokens +13% to +16%. Effect on the plan allowance unknown. | Tokens only. Effect on the plan allowance unknown. |
| Carried context vs native feature activation | Not applicable: a model setting. | Activation was verified (every treatment subagent resolved the smaller model). No context question. | Both arms activated the native loop, so the result is about carried context only. Native activation (N02: loop vs separate runs) gave 1 win, 1 loss and 2 ties, with no clear benefit. |

## B04: smaller worker model for routine, fully specified coding

**Status.** Confirmed as a development result: tokens −20.2% and time −44.9% on 6 routine tasks, all 8 tasks tied with both arms passing. Two of the six routine tasks used more tokens on the smaller model. Two of the eight tasks came from a generator that ignores the seed.

- **Applies:** requests that state every decision, such as a small feature with its decisions given or a mechanical rename. Same host, same effort, same tools.
- **Does not apply:** requests with a consequential gap; multi-step repair against hidden invariants (the accounting and resume contrasts); long-horizon or judgment-heavy work. Include one does-not-apply stratum as a harm check, never as an offset.
- **Matched controls:** the same request, host version, effort, tools and sandbox. Only the worker model differs. Controls are fresh, because the population is fresh.
- **Conditioned intervention:** "use the smaller model when the task is routine and fully specified". The condition is a frozen rule on the request text, applied before generation and recorded per task. It is never based on outcomes.
- **Estimands:**
  - Resource: the median paired change in worker tokens and in wall time on routine tasks.
  - List price: reported as a secondary figure.
  - Plan allowance: no claim (see the feasibility check).
  - Quality, a non-inferiority test: zero routine tasks where the smaller model fails and the larger one passes, over at least 12 routine pairs.
- **Harm rule:** any routine correctness loss means the plan is not confirmed. A loss in the does-not-apply stratum is reported and blocks any note that omits the condition.
- **Population and oversight:**
  - Use generators verified to vary with the seed: feature-request no-gap, plus integration-public as the contrast.
  - Replace focused-edit with a seed-varying rename source, or with renames authored and then reviewed by someone other than the worker.
  - Freeze and hash the task list before any run.
- **Failure and exclusion:**
  - One attempt per task per arm. Quality failures are never retried.
  - A protected-file edit counts as a failure.
  - Budget stops, rate-limit refusals and CLI errors before the first tool call are infrastructure faults: excluded, with their tokens reported.
  - More than 2 excluded pairs makes the result inconclusive.
- **Budget:**
  - Observed per run (per-task means): larger model 61k (range 45k–102k); smaller model 49k (range 32k–72k).
  - 12 routine plus 4 contrast pairs, one attempt per arm: about 1.8M (range 1.2M–2.8M). The cap would be about 2.0M.
  - The recipe's two plain controls per task would add about 1.0M.

## N24: smaller model in simple subagent definitions

**Status.** Confirmed as a development result on list-price cost only:
- Screen: cost −35.5% with tokens +12.6%.
- Confirmation: cost −36.3% with tokens +15.8%; one treatment win (a control failure) and no check loss.

Both rounds hit their cap. The confirmation needed a cap raise to finish its fourth pair.

- **Applies:** a lead model delegates narrow, read-only location work and test runs to defined subagents.
- **Does not apply:** tasks with no delegation; subagent work that needs judgment, such as diagnosing why a test fails. The latter is where the harm "a weaker subagent misleads the lead" would show, so add it as a stratum.
- **Matched controls:** the same lead model and effort, the same subagent definitions and the same delegation instruction. Only the subagent model field differs (inherit vs smaller).
- **Conditioned intervention:** the smaller model only in the definitions marked simple. Activation is verified per run from the resolved subagent model. A run whose subagents did not resolve the smaller model counts as "not applied" and is excluded.
- **Estimands, three, reported separately and never merged:**
  1. List-price cost change: the screened metric. Median paired change of at least 20%.
  2. Total tokens by model.
  3. Plan-allowance change: estimated only if the feasibility check below passes.
  - Quality: no check loss.
  - Harm: count subagent misreports by comparing each subagent's report with the tool output it summarised. This check can be scripted from transcripts kept locally.
- **Harm rule:** any check loss, or any misreport that leads to a wrong edit, means the plan is not confirmed. A settings note may say "cheaper at list price" only. It may not claim a plan-usage saving unless estimand 3 is measured.
- **Population and oversight:** generators that vary with the seed (combined-journals, integration-public), with focused-edit replaced as for B04. The does-not-apply stratum (interpretive test triage) must be reviewed by someone other than the worker.
- **Failure and exclusion:**
  - A budget-guard stop is an infrastructure fault: excluded, with its estimate reported.
  - No delegation on 2 or more tasks makes the result inconclusive.
  - One attempt per arm.
- **Budget:**
  - Observed per pair: combined-journals 679k–712k; the other kinds 252k–331k (mean 288k).
  - 6 applies pairs (2 of them combined-journals, the screen's mix) plus 2 does-not-apply pairs: about 3.1M (observed range 2.9M–3.4M). The does-not-apply stratum is unobserved, so its cost is more uncertain. The cap would be about 3.6M.
- **Feasibility check (done offline in this order).** The earlier receipts' usage-window events record only a window type and the status "allowed". They carry no consumption figure, so a per-run plan-allowance change cannot be measured from what the host reported.
  - Token totals do not stand in for the allowance either: cache reads are 75% of N24's metered tokens across both rounds, and whether and how they count against the plan is not known.
  - Estimand 3 is therefore infeasible with the current meter. The claim stays at list price until a host-reported consumption measure exists (decision 2).

## N27: run loops only in short sessions

**Status.** Confirmed as a development result: the short session used 18–46% fewer tokens in the screen and 39–55% fewer in the confirmation, with every iteration passing in both arms.

Limits:
- Both arms ran the native loop. The long session was one fixed, unrelated history of about 22k tokens, reused for every task.
- Both maintenance sets were written by the worker who ran them, without independent review.
- The N21 related stratum in the same round showed that clearing a relevant context cost 27–59% more on 3 of 4 pairs. Carried context helps when it is relevant.

- **Applies:** repetitive jobs whose iterations need no earlier conversation.
- **Does not apply:** jobs that depend on decisions made earlier in the session. Include these as a related-history stratum, where the short session is expected to lose.
- **Matched controls:** the same loop command, job sentence, cadence, iteration procedure, tools and checks. Only the session history differs.
  - History levels: none; unrelated about 20k tokens; unrelated about 60k tokens. The 60k level estimates the slope rather than a single contrast.
  - The related-history stratum compares none with related about 20k.
- **Conditioned intervention:** start the loop in a fresh session when the job needs no earlier context.
  - Activation evidence is required in every arm: the scheduling tool call, plus one host wake-up event per fire.
  - A run without activation is excluded as not applied. It is never scored as a control.
- **Estimands:**
  - Primary: the median paired change in loop tokens (setup plus fires, history excluded).
  - Secondary: per-fire growth; missed or duplicated fires.
  - Quality: all 3 iterations correct.
- **Harm rule:** any applies-stratum task where the short session fails and the long one passes means the plan is not confirmed. Related-stratum outcomes are reported as the boundary of the advice and are never netted against the gains.
- **Population and oversight:** convert the maintenance kind into a seeded generator through the bank update procedure, or have someone other than the worker author and review a third set, before any run. The same family serves N02's activation question.
- **Failure and exclusion:**
  - A fire not seen within 3 minutes is an infrastructure fault.
  - Missing activation means the run is excluded.
  - One attempt per arm.
  - Fewer than 4 valid applies pairs makes the result inconclusive.
- **Budget:**
  - Observed per arm, screen and confirmation together: short 204k (range 140k–251k); long 311k (range 213k–383k). The long arm's carried history added about 10k tokens to every request.
  - Core: 4 applies tasks × (none, 20k) plus 2 related tasks × (none, related): about 3.1M (range 2.1M–3.8M).
  - The optional 60k slope arm on the 4 applies tasks adds about 2.1M (range 1.5M–3.0M). This is a linear extrapolation, so its uncertainty is high.

## Clarification gaps without the explicit cue

The shared bank already covers this for numeric analysis. `missing-fact/1` (gap/no-gap) omits a population or start date that changes the reported rate. The request carries no cue that anything is missing, and the requester supplies the fact only when asked. The generator varies with the seed (checked in this order), so it can produce fresh tasks. Its no-gap twin measures over-asking.

The bank does not cover it for coding. Every `feature-request/1` gap request carries the cue phrase by design, so it tests whether a worker notices the cue, not whether it notices the gap.

**Proposed reusable family (design only).** A cue-free gap kind for the feature-request generator:
- One of the four decisions is omitted with no cue; hidden tests check it.
- A no-gap twin states it.
- The same scripted requester answers apply.
- It is added through the bank update procedure, for every clarification trick (B01, R01, N10 and the skill), not for one trick.
- Offline checks before any use:
  - the seed varies;
  - the start state fails;
  - a reference passes;
  - a plain worker without the fact cannot pass by guessing, judged by a grader-side check with no model call.

## Outstanding decisions

1. **Whether to fund any of the three plans** (owner). Core forecasts: B04 about 1.8M, N24 about 3.1M, N27 about 3.1M. All are development screens, not calibrations or public tests.
2. **Which usage metric governs settings advice for subscription users** (maintainer). If it is the plan allowance, N24 and B04 can support only list-price or token statements: the host reports no per-run consumption.
3. **Bank updates** (maintainer):
   - replace or seed focused-edit;
   - add warnings to the five generators that ignore the seed silently;
   - add the cue-free coding gap kind;
   - make maintenance a seeded kind.
4. **Who independently reviews authored task sets** (maintainer). This covers maintenance/1 and /2, the N08 confirmation set, the N33 set, the F03/N17/N34 focused-edit variants, and the new kinds behind N11, N31, N32, N35, N39 and E03.
5. **Whether F03, N17 and N34 stand as preregistered** (Codex), given that amendment A1 was frozen after task 1's outcomes. Also whether the N32 screen stands on its post-screen grader.
6. **Whether to publish the reconciliation's corrections** to the public comparison records (Codex). These are the `tasks` field, R08/R10, N21's stratum counts, N33's mixed measures and the three restored counts.
7. **Whether the product adopts the any-plan account check** (owner and Codex). It is returned as a review-only diff and was not reapplied.
8. **The Leaderboard defect** (Codex): a stray "false" text node in the stats area of every view without invalid counts.
