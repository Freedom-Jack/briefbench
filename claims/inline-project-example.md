---
id: inline-project-example
title: Supply an inline example of the requested project convention
source: Addy Osmani, My LLM coding workflow going into 2026, 4 Jan 2026
url: https://addyosmani.com/blog/ai-coding-workflow/
retrieved: 2026-11-24
kind: specification
status: tested
skill_fit: conditional
experiments: [article-3-codex.inline-project-example-97bb5e9e]
---

## Claim

When the team wants a particular output format or approach, Osmani recommends
including an example of the desired pattern in the request.

## Outside evidence

The author's [rules and examples section](https://addyosmani.com/blog/ai-coding-workflow/)
describes inline examples as well as persistent files. The maintained
[core workflow guide](https://cc.bruniaux.com/guide/ultimate-guide/02-core-workflow/)
also describes examples for calibrating structured output format and style. The
comparison here concerns an inline output example. Google also gives a concrete JSON-format example in its [few-shot guidance, updated 20 November 2026](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/prompts/few-shot-examples). This checks recent repetition of the format advice.

## Fit with the brief skill

Preserve an example the requester supplied and its intended scope. A skill-form
test must give both rewriters that same example and verify requirements fidelity.

## Proposed comparison

Give both workers the same request, project and access to existing conventions.
Add one requester-supplied example from the visible project to B. Score the
requested external format separately from whether the values are correct, on
fresh inputs outside the example. Include a fully specified simple case where
the example repeats information. Scope the result to inline examples. Loading
a persistent rules file is a separate intervention.

## Status

**24 November result.** Medium-effort Codex ran once on each of the stock,
refunds, capacity and routine cases. The full check passed 2/4 versus 5/8 across
the two controls per case. Zero gains, zero losses, two both-pass ties, one
both-fail tie and one split. The source's convention check passed 1/3 versus
3/6. The full-check difference was −12.5 points, driven by the split control.
The four authored cases give no population interval. The treatment used 265,197
processed tokens, with median −4.8% tokens and +9.8% worker time. Zero failed
executions or exclusions. The grader assumed exact labels the prose and example
did not explicitly require. The refund treatment also omitted a required field.
The screen met neither development threshold for advancement.

[Scoped outcome, costs and grading audit](../docs/status/2026-11-24-article-results.md).

The [native and inline rule previews](../docs/status/2026-11-24-article-next.md#f24-report-rule-previews)
checked a separate F24 comparison without worker runs.
The [Claude Code rehearsal](../docs/status/2026-11-24-article-next.md#f24-claude-code-project-rule-rehearsal)
verified the same rule bytes at native startup and in the inline request.
All rehearsed requests stopped before inference.

**26 November related screens.** Both the direct rule on Codex and the native guide on Claude Code stopped after 6/6 relevant controls passed the publishing contract. [Results and separate control costs](../docs/status/2026-11-26-report-contracts.md)

## Decision

Defer. Preserve requester-supplied examples. This screen did not establish a benefit from adding one to a daily brief. Direct rules, native loading, and equal-information skill fidelity remain separate comparisons.
