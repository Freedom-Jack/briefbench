---
id: smaller-model-for-routine-work
title: Use a smaller model for routine coding work
source: Anthropic, Claude Code docs, "Best practices", section "Change the model and effort" (no date shown; names Opus 5.5 and Fable 5.2)
url: https://code.claude.com/docs/en/best-practices
retrieved: 2026-11-20
kind: settings
status: tested
skill_fit: conditional
experiments: [settings-1-codex.smaller-model-for-routine-work-6ef95f76, article-settings-1-claude.smaller-model-fo-048cac3fda5e-b3019812]
---

## Claim

Claude Code's best practices say that Opus 5.5, the default model, handles most coding well, and that Sonnet costs less on routine work; Haiku suits subagents doing simple jobs. The advice tested here: for routine coding work, the smaller model does the job for less.

## Outside evidence

- Vendor, Anthropic: the model guide puts Sonnet 5.5 at everyday coding and agent work and Opus 5.5 at complex agentic coding ([choosing a model](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model)). Claude Code's costs page says Sonnet handles most coding tasks well and costs less than Opus ([costs](https://code.claude.com/docs/en/costs)). Claude Code's `opusplan` setting runs Sonnet to carry out a plan Opus made ([model configuration](https://code.claude.com/docs/en/model-config)).
- Anthropic's July 2026 post, about the previous models: smaller models for precisely described routine edits, larger ones for subtle bugs, unfamiliar code and architecture ([post](https://www.claude.com/blog/claude-model-and-effort-level-in-claude-code)).
- Independent: handing parts of a task to a small open model halved the cost while beating the larger model alone on five agent benchmarks ([RSI-Router](https://arxiv.org/abs/2609.34712), September 2026, DeepSeek and Qwen models). No study was found that compares Sonnet with Opus on routine coding tasks.
- Details in the [settings advice report](../docs/research/settings-advice/report.md).

## Fit with the brief skill

Conditional. A note after the brief when the request is routine and fully specified: a smaller model than the host's default may do. It names no model ([design](../docs/design.md), "How settings advice reaches the skill"). A clearer brief may itself make a smaller model enough; the test gives both arms the same prompt so that only the model differs.

## Proposed comparison

Materials: routine coding tasks with hidden tests, such as precisely described edits and mechanical changes, beside harder tasks, where the advice does not apply.

The source-native proposal is the same prompt on Claude Code at its default
effort: A on Opus 5.5, B on Sonnet 5.5.

The approved Codex-first package instead prepares a **model component**:
`gpt-6.1-sol` versus `gpt-6-luna`, both at explicit medium effort, with identical
complete prompts. This is transfer and a test of current
[Codex focused-task advice](https://learn.chatgpt.com/docs/models), not a result on
the original Claude pair or P01's joint presets. The fixed shared bank includes
ordinary features and mechanical edits, with harder integration/state work as
contrasting cases. Report correctness/completeness, time and tokens separately by
kind. Same-named effort parameters do not imply equal internal compute. Token
volume does not establish a subscription credit or dollar saving; unreported
prices stay unknown. Known correctness regressions cannot be offset by savings.

## Status

**26 November source-native result.** Sonnet 5.5 passed all six routine
tasks and both harder contrasts at medium effort. The sixteen Opus 5.5
medium-effort controls also passed. The eight matched comparisons produced
eight both-pass ties and zero gains, losses, failed trials or exclusions.
On the six routine tasks, the median Sonnet worker took 55.3% less time,
used 10.6% fewer processed tokens and had a 62.6% lower CLI price estimate,
each relative to the mean of its matched Opus controls. The comparison
used 1,401,633 tokens including 1,068,300 in matching controls. This supports
a resource benefit on these routine tasks. Broader quality equivalence,
subscription savings and the value of a recommendation during briefing remain
unmeasured. No model recommendation entered the daily skill.
[Measured results and receipt audit](../docs/status/2026-11-26-settings-results.md#b04-smaller-model-for-routine-work)

The Codex model component completed ten planned executions on 24 Nov, after both
full suites passed 628 tests and maintenance was completed. Raw checks show 7/10
passes versus 20/20 controls, with seven both-pass ties and three apparent losses.
An audit found that the accounting check overconstrains an internal interface;
its public service/CLI fixture result is correct. Two state-flag failures need a
wording audit. These are raw frozen outcomes, not three established public-contract
regressions. No prompt, frozen material or outcome was changed, and no quality
failure was retried. [Results and validity alert](../docs/status/2026-11-24-settings-components.md).

Luna used 734,113 treatment tokens; the comparison includes 1,436,013 reused
control tokens, for 2,170,126 total (36.2% of its six-million ceiling). No unknown
usage, execution failure, timeout or access-audit flag occurred. Median worker
time was 21.2% lower and tokens 9.0% lower overall; resources vary by kind and
cannot offset correctness loss. Dollar/credit savings are unmeasured.

Deferred for interpretation and recommendation: repair/validate future public-
contract grading, preserve all historical checks/spend, and evaluate actual
task-based selection. The source-native Claude pair was still pending at that
checkpoint. No equivalence, recommendation-policy benefit or skill adoption
was established by the Codex component.

**24 November source-native preparation.** The frozen comparison uses Opus 5.5
and Sonnet 5.5 at explicit medium effort. Six ordinary features and mechanical
edits, plus one task from each public-contract integration kind, are frozen.
Use identical prompts, report correctness and resources by kind, and share
compatible Claude controls with B03. The Codex runs supply separate evidence.
[Prepared recipe and estimate](../docs/status/2026-11-24-article-next.md#prepared-batch-and-combined-estimate).
