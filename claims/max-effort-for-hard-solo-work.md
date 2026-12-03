---
id: max-effort-for-hard-solo-work
title: Save max effort for hard problems Claude works on alone
source: Anthropic, Claude Code docs, "Best practices", section "Change the model and effort" (no date shown; names Opus 5.5 and Fable 5.2)
url: https://code.claude.com/docs/en/best-practices
retrieved: 2026-11-23
kind: settings
status: tested
skill_fit: conditional
experiments: [article-feed-effort-1-claude.max-effort-fo-2ea0cfff6de8-08b3961d]
---

## Claim

Claude Code's best practices advise keeping the top effort level, max, for a hard problem you want Claude to work through without you, such as hunting for a security hole. On ordinary tasks, they say, max tends to overthink: it costs more for an answer that may be no better than high would give. The page names Opus 5.5 and Fable 5.2, which start at medium in Claude Code.

## Outside evidence

- Vendor, Anthropic: the effort page says that for Fable 5.2 most of the gain is already there at high and that max often adds little over xhigh, and it tells readers to measure effort levels on their own tasks ([effort](https://platform.claude.com/docs/en/build-with-claude/effort)). An older section of the same page, about Opus 4.7, says max can overthink on some structured-output tasks.
- Vendor, OpenAI: Codex's docs say most tasks need neither Max nor Ultra ([models](https://learn.chatgpt.com/docs/models)), and OpenAI's GPT-5.5 guide says higher effort isn't automatically better and can cause overthinking, extra searching or worse output ([guide](https://developers.openai.com/api/docs/guides/latest-model/gpt-5.5)).
- Independent: higher reasoning effort lowered accuracy in most of 21,730 agent runs on 9 models of 2025 ([HAL](https://arxiv.org/abs/2510.11977), October 2025). On GPT-5.6, Claude Sonnet 5 and three open models, higher effort often failed tasks that a lower effort solved, and cost up to 42 times as much on easy tasks ([effort economics](https://arxiv.org/abs/2610.34491), October 2026). No study tested max against high on Opus 5.5.
- On the other side: on one app built 90 times, going from high to xhigh raised first-try perfect runs from 28% to 89% ([observational study](https://arxiv.org/abs/2607.02436), July 2026). More effort can matter a lot on some work, which the advice's condition allows for.
- Details in the [settings advice report](../docs/research/settings-advice/report.md).

## Fit with the brief skill

Conditional. Its skill form would be a note after the brief, used only when a request meets the condition: for ordinary work with a clear scope, don't suggest the host's top effort level; for a hard problem the agent will work on alone, the top level may be worth it. The note names levels relative to the host, never a model or a command ([design](../docs/design.md), "How settings advice reaches the skill"). The skill suggests no settings today.

## Proposed comparison

Materials are coding tasks with hidden tests. Freeze two kinds in advance. Use the fully specified feature and mechanical-edit cases for ordinary work. For hard unattended work, use a realistic failure that requires tracing multiple interacting pieces of a project with the relevant contracts and evidence available. A plausible wrong implementation must fail the hidden check for a behavior stated in the contract. The same material should be reusable for other settings claims. [Coverage and candidate materials](../docs/status/2026-11-24-article-next.md#b02-max-effort-preflight-and-coverage).

Run the same original request in both arms with Opus 5.5 on Claude Code, A at `max` and B at `high`. Use identical task access, permissions, timeout and unattended workflow. On hard work, measure which setting restores the hidden behavior and preserves the unaffected cases. On ordinary work, measure regressions, worker time and processed tokens separately. A development tie supplies a scoped outcome and cost difference. A later equivalence claim needs a predeclared quality-loss margin and cost criterion. [Settings protocol](../docs/experiment-protocol.md#11-candidate-development-holdouts-and-multiplicity).

## Status

26 November 2026. Inconclusive development screen. Five real Claude Code
2.1.330 workers used the same two fixed, unattended tasks with
Opus 5.5. The shared reference was high effort, and maximum effort was the
comparison arm. All four high workers delivered correct implementations
and useful tests for the documented inputs. The complete frozen grader
failed their extra test cases for unspecified behavior. The one maximum
worker reached the five-minute limit on the feed task with no patch and
no final token receipt. The standing usage rule stopped the ordinary
maximum run. See the report for the protected-file checks and the test
suite audit. [Comparison, costs and decision](../docs/status/2026-11-26-technical-closeout.md#b02-high-and-maximum-effort) ·
[Generated board](../bench/board-article-feed-effort-1-claude.md).

The one comparable task was a both-fail tie on the complete frozen grade.
There were no frozen wins or losses. The routine comparison is missing.
The full planned quality or cost difference cannot be estimated. Known
usage was 238,579 tokens plus the interrupted worker's unknown usage.
A larger long-running hard-project population is outside this cheap screen.
No calibration or public test is warranted, and the daily skill gains
no settings recommendation.

The [earlier queue review](../docs/status/2026-11-23-cheap-comparisons.md#article-queue-and-next-claim-2026-11-23)
retains the original deferral. The related Codex claim is
[default-effort-first](default-effort-first.md).
