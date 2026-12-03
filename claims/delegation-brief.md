---
id: delegation-brief
title: Specify the delegation contract in the prompt
source: Ethan Mollick, "Management as AI superpower", 27 Jan 2026; companion to "The twilight of the chatbots", 30 Jun 2026
url: https://www.oneusefulthing.org/p/management-as-ai-superpower
retrieved: 2026-11-23
kind: specification
status: tested
skill_fit: conditional
experiments: [article-3-codex.delegation-brief-80805686]
---

## Claim

For real delegated work with a particular output in mind, Mollick recommends
specifying the goal and purpose, authority, finished output, interim outputs and
checks before completion. F05 retains both essays' attribution; the detailed
recommendation is in January's companion, not newly published in June.

## Outside evidence

The [value report](../docs/research/value-of-prompting/report.md#ethan-mollick-the-twilight-of-the-chatbots-june-2026)
contains earlier contextual evidence, not a controlled test of this bundle.
Ethen Team's [4 October 2026 guide](https://upcube.ai/blog/asking-ai-vs-delegating-work-to-ai)
repeats goal plus purpose, authority limits, done criteria, checkpoints and an
evidenced report for delegated work. Article publication and modification metadata
both say 4 October. Its separate access-control recommendations are excluded.
This vendor's guidance is not outcome evidence.

## Fit with the brief skill

Conditional: preserve and clarify these facts when the requester supplies them.
The skill cannot invent authority, checkpoints or a verification method, enforce
permissions, or perform the delegated task. A generic interview is not this bundle.

## Proposed comparison

Original against a frozen brief carrying those supplied fields on the same task.
Before running, use shared task designs with real decisions about authority,
interim outputs and completion evidence, plus independent evaluation of whether
the result honors them. Keep both arms' information sources declared. Missing
facts must be supplied by a requester packet, never extracted from the hidden key.

For a check-scored first comparison, give both workers the same request, repository
and requester-supplied facts. B also receives those facts restated as the published
delegation contract. On a delegated change with an interim handoff, check the actual
checkpoint received before the implementation change, its contents, the final deliverable and the
scope of authorized changes. Include a routine job with no interim handoff. Report
the cost of the extra prompt text. This measures supplying a structured restatement.
Live human approval and the incremental benefit of changing the current skill
remain separate comparisons.

## Status

Earlier preparation: source eligible, but bank 2's coding checks cannot grade the complete
delegation contract and its requester packets do not supply those decisions.
Bank 3 is not authorized. The [campaign prerequisite packet](../docs/status/2026-11-23-f01-f24.md#blocked-comparisons)
specifies the needed review and materials. The outcome and interview screens are
related context only; neither tests F05. No variant or model comparison was made.

**24 November preparation.** The scoped code comparison is ready in [article bank 3](../bench/article-3-codex.json). Its [task selection and measures](../docs/bench.md#processing-the-article-queue) are fixed before worker execution. The wider source claim remains open.

**24 November result.** Medium-effort Codex ran once on each of the stock,
refunds, capacity and routine cases, receiving the same requester facts with
field labels. The full check passed 2/4 versus 5/8 across two controls per case.
Zero gains, zero losses, two both-pass ties, one both-fail tie and one split.
The full-check difference was −12.5 points, driven by the split control. The
four authored cases give no population interval. The treatment used 269,562
processed tokens, with median +2.9% tokens and +2.1% worker time. Zero failed
executions or exclusions. All source-task executions including controls placed
a receipt-acknowledged checkpoint before editing and respected authority.
The frozen checkpoint/authority metric passed 1/3 versus 3/6 because its
checkpoint score also required the exact metric label. The screen met neither
development threshold for advancement.

[Scoped outcome, costs and grading audit](../docs/status/2026-11-24-article-results.md).

## Decision

Defer. The written treatment added no observed improvement to the agreed handoff timing or authority. A human-managed workflow and a separately tested equal-information skill form remain open.
