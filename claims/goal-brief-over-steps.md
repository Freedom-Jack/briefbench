---
id: goal-brief-over-steps
title: A goal, scope and done brief instead of steps
source: Boris Cherny, "Building Claude Code", July 2026
url: https://www.ycrootaccess.com/p/boris-cherny-building-claude-code
retrieved: 2026-11-23
kind: specification
status: tested
skill_fit: conditional
experiments: [bench-2-codex.goal-brief-over-steps-7d807a8b, f02-direct-1-accounting, f02-direct-1-resume, f02-direct-1-pagination, f02-direct-1-retry, f02-direct-1-rate-limit]
---

## Claim

Boris Cherny's talk says to describe the task, its guardrails and its exit criteria rather than the steps, while Addy Osmani's ["My LLM coding workflow going into 2026"](https://addyosmani.com/blog/ai-coding-workflow/) (January 2026) feeds the agent small, focused steps.

Rechecked 23 Nov: the original is dated 27 July. Honza Šilar's
[10 October 2026 post](https://honzasilar.ai/en/blog/give-ai-a-goal/)
repeats the result/constraints/done framing and leaving the route to the agent for
multi-step delegated work. Its publication date is in the page's article metadata.
This qualifies that prompt advice, without importing the post's command, approval
or final-report advice. This is a practitioner repetition, not outcome evidence.

## Outside evidence

- Both are practitioner accounts. Cherny created and leads Claude Code at Anthropic, and his talk was read from YC's transcript, which the value report calls partly garbled. Osmani's post discloses that he worked on Gemini at the time.
- The value report rates Cherny's claim partly supported and Osmani's untested. It names this comparison, on 2026 coding agents, as the gap all five practitioner posts share; none of the five reports a controlled test of its own advice.
- Planning scaffolds raised a weak open model from 13.6% to 25.2% on SWE-bench Verified, but slightly lowered strong ones while cutting their cost about 30% ([Fan et al.](https://arxiv.org/abs/2609.20804), 2026). No study shows step lists hurt frontier agents.
- A full specification given at once beat the same requirements spread over about 60 progressive requests, on 16 of 20 papers in Claude Code and 14 of 20 in Codex ([SLUMP](https://arxiv.org/abs/2603.17104), 2026). There, step-by-step requests lost fidelity unless a persistent record carried the design; adding one closed 90% of the gap.
- On clear tasks with Opus and Sonnet 4.6, plan modes scored the same 87% at about 2.2x the cost ([Runpod](https://runpod-labs.github.io/planmode-bench); practitioner test).
- Anthropic's [Opus 5 guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5) agrees with Cherny. Vendor advice.

## Fit with the brief skill

Only in part. The skill states the outcome, constraints and completion conditions the user gave, and adds no steps of its own. But it must keep a method the user requires, so it cannot turn the user's own step list into a goal (SKILL.md). A rewriter that writes steps chooses methods, so the steps arm below is a test treatment only.

## Proposed comparison

A variant holding the skill's basic rules plus this advice (the task, its guardrails and its exit criteria, as the user gave them) against `skill:variants/steps`, a rewriter that turns the same prompt and answers into numbered steps. Materials: coding tasks with hidden tests, the kind of work the talk is about. Measure the check's pass rate, the blind pick, tokens and time, and files changed outside scope. The report finds that separate plan steps help weak models and mostly add cost on strong ones, so record the worker model.

The authorized development screen instead uses the ordinary shared-bank control:
`original` against `skill:variants/goal-brief`. It tests the goal-brief preparation
workflow on all eight feature requests (both gap and no-gap are source kinds), plus
the default two sentinels. The coding condition includes both informed and vague
requests; neither is selected using its outcomes. It does not compare against a
deliberately step-prescribing rewriter, establish that steps hurt, or replace the
two-treatment proposal above. Required methods remain literal. No interview rule
is added; any questions are recorded as observed workflow behavior.

**24 November 2026, design for a future direct comparison.**

- **Work and comparison.** Use fully specified, multi-step coding work with more
  than one credible implementation. Give both workers the same goal, requirements,
  repository and completion criteria. A also receives a feasible prescribed plan
  reviewed against those requirements before the run. B chooses its own steps.
- **Benefit and harm.** An open route could help where implementation choices
  matter. A prescribed plan could help where a straightforward sequence reduces
  omissions. Judge the finished behavior and scope using the same checks for both
  arms. Report time and tokens separately. Following the plan earns no quality points.
- **Shared-bank coverage.** The [settings-policy bank](../bench/settings-policy-1-codex.json)
  supplies three candidates. Inspect `integration-state/2:accounting` and
  `integration-state/2:resume` for multi-step work with public requirements, and
  `feature-request/1:no-gap` for a straightforward contrast. Review the plans,
  verify the fit of these cases, and freeze the two prompt forms, selected tasks
  and regression checks. The prescribed-plan arm needs fresh executions. All
  three candidate kinds can be assessed using existing materials.

## Status

tested in development only: the 10 October repetition cleared recency for the
scoped screen. On 23 November, `bench-2-codex.goal-brief-over-steps-7d807a8b`
completed all ten selected tasks using pinned Codex CLI 0.171.0-alpha.13,
requested `gpt-6.1-sol`, medium effort and five-minute workers. The unchanged
treatment hash is `7d807a8bbf4e1943a89599629261a352ddcd3b9e149cfe9641b1afdb3e773701`.
See the [campaign report](../docs/status/2026-11-23-f01-f24.md#completed-f02-screen)
and [scoreboard](../bench/board-2-codex.md).

Treatment passed 5/10: 0/4 gap features, 4/4 complete features, a failed import
sentinel and a passed complete-data sentinel. There were **zero gains, zero
losses, five both-passed ties and five both-failed ties**, with no split controls.
The source kinds passed 4/8 against 8/16 control runs. The frozen screen rule
reads **no clear difference**; zero net gains do not meet its three-gain flag.
All ten briefs await human fidelity review. It asked no questions on any task,
so there were no stand-in calls or added requester facts.

New treatment consumption was **853,620 tokens**: 737,831 workers and 115,789
final-brief turns. All 20 selected controls were reused (1,650,922 historical
tokens); no new control ran. The unique scope used **2,504,542 tokens**, 41.7% of
the unchanged six-million ceiling, finishing naturally in about eight minutes.
No execution failed, timed out, was excluded or flagged for isolation/protected
changes; no usage was unknown. Median workflow overhead was +15% tokens and
−19% time, descriptive development measurements only. No price was reported.

**Direct comparison prepared, 24 November.** Five pairs are frozen in the private
packet `f02-direct-1` (manifest SHA-256
`27681411d6a2d0b7b99c3e5f08947a1013541c8e4954f462143528b679fe771a`).
From the three proposed kinds in the settings-policy bank, take the first task in
bank order for each distinct scenario. This selects two multi-step repairs
(execution accounting and persistent state) and three straightforward feature
cases (pagination, retry and rate limiting). The latter also check whether a plan
helps routine implementation. Remaining variants repeat these scenarios.

For each task, A receives the complete existing request plus one prescribed,
task-specific plan. B receives the identical request and repository with the route
open. The plans were checked against the visible requirements and starter code.
The existing hidden behavioral and protected-file checks grade both arms. Record
goal-only wins, plan wins, both-pass and both-fail ties by task, with failures and
exclusions separate. Compare elapsed worker time and tokens within each pair.
These five pairs describe development outcomes. Earlier open-route runs passed
all five cases, which limits the opportunity to see a plan improve correctness.

The installed Codex CLI is now `0.171.0-alpha.13.2`. Earlier controls used
`0.171.0-alpha.13`, so both arms need fresh workers. Freeze `gpt-6.1-sol`,
medium effort, five minutes per worker, one pair per scenario. The five named
records use the `f02-direct-1-` prefix because each prescribed plan has its own
hash. The frozen singleton task lists bound the work. No formal fixed-sample
verdict is planned. Ten workers are budgeted at about 702,000 tokens, using the
earlier two runs of each selected task as cost proxies. Stop at a failed pair,
an isolation flag, unknown usage or the shared six-million-token guardrail.
The maintainer approved all five pairs at this estimate on 24 November.

### Direct comparison results

All five pairs completed on 24 November 2026. The two multi-step repairs and
three routine features each passed under both prompts. The hidden checks gave
zero wins to either arm, five both-pass ties and zero both-fail ties. No trials
failed execution or were excluded. All ten workers reported usage and finished
within the timeout, with zero protected-file changes or isolation flags. The
saved worker prompts matched the frozen versions on every task.

| Task | Check result | Goal-only tokens | With steps tokens | Goal-only seconds | With steps seconds |
| --- | --- | ---: | ---: | ---: | ---: |
| Execution accounting | Both passed | 97,848 | 82,853 | 58.0 | 53.6 |
| Workflow recovery | Both passed | 80,644 | 79,733 | 55.6 | 42.5 |
| Pagination | Both passed | 48,781 | 61,561 | 26.0 | 24.6 |
| Retries | Both passed | 77,609 | 64,595 | 32.6 | 36.9 |
| Rate limiting | Both passed | 49,835 | 65,904 | 28.3 | 35.3 |
| **Total** | **5 both-pass ties** | **354,717** | **354,646** | **200.5** | **192.9** |

Goal-only used 71 more tokens across the five tasks (+0.02%). Within pairs, the
median difference relative to prescribed steps was +1.1% tokens and +5.7% worker
time. These figures measure execution after the prompts were prepared. The time
and effort to author the five plans were outside the measurement. Seconds in the
table sum individual worker times. Total metered usage was 709,363 tokens,
including 614,016 cache reads, about 1.0% above the 702,117-token estimate.

Both prompts allowed correct work on this bank. For example, in the accounting
repair the two solutions normalized records at different points, and both passed
the same public-behavior checks. In rate limiting, the goal-only worker chose
the same queue-based approach the plan prescribed. These observations help
interpret the ties. Implementation style was outside the scoring rule.

### Task selection review

The selection rule gave five distinct scenarios, and the frozen prompts tested
the intended contrast. The reason for expecting a correctness difference was
weaker. Before the run, **both earlier goal-only executions had passed on each of
these exact five tasks (10/10)**. The CLI update required fresh measurements but
provided no evidence that the worker would now struggle with these tasks.

The proposal suggested that steps might prevent omissions on routine features
and that an open route might help on multi-step repairs. We checked that the plans
were feasible. We did not identify a concrete omission a plan was likely to
prevent, or a choice between credible routes likely to affect a graded outcome.
The five tasks could expose a regression caused by adding steps and measure
worker time and tokens. To use a future screen to judge when either approach
improves correctness, first identify a real task where sequencing or route
choice matters and a check that detects the consequence. That coverage remains open.

## Decision

**24 November, direct comparison.** Defer adoption. The full five-pair
development screen found no correctness advantage for either prompt. All ten
solutions passed, leaving the checks unable to distinguish quality further.
The frozen design called for descriptive outcomes only. These data establish
neither equivalence nor an efficiency advantage and do not justify calibration.

**23 November, original rewrite screen.** Defer adoption. This screen does not flag a full test, establish equivalence or
compare against a step-prescribing arm. It is transfer of Claude-oriented advice
to Codex on small fixed synthetic tasks, not a general result that steps hurt.
Keep the treatment unchanged and retain the ten pending fidelity reviews. Any
later qualifying skill change still needs its own source-faithful scope, fresh
tasks and adoption gates. No calibration, confirmation, replication or released
skill change follows from this screen.
