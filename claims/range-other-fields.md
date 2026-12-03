---
id: range-other-fields
title: Bring in other fields
source: Felix Rieseberg, "How to be more ambitious: A tutorial for humans with models", 13 Oct 2026
url: https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/
retrieved: 2026-11-04
kind: domain-method
status: deferred
skill_fit: no
experiments: [article-reader-methods-1]
---

## Claim

Rieseberg's essay asks for range: borrow from other fields. It suggests turning the task's nouns into verbs to find related fields, and assembling a cross-field crew with specialist and red-team views, asking each role for its actions rather than its voice.

## Outside evidence

The value report splits this into two claims, and rates both partly supported.

- Nouns into verbs, which the report files as specification: the reframe adds the audience, the decision and the time budget. Cross-domain prompting gave no average originality gain across seven models ([Liu et al.](https://arxiv.org/abs/2603.19087), arXiv Mar 2026). On one creative task across 12 current models, cross-domain cues did help originality; with one task, that is only suggestive ([Haase et al., 2026](https://arxiv.org/abs/2601.21339)).
- The earlier report classified a cross-field crew as harness advice. Under the [current research scope](../docs/design.md#research-scope-and-product-boundary), a sourced native workflow is eligible when real activation, equal access and usage across the participating agents can be verified. The single-worker prompt form has its own outcome and cost.

## Fit with the brief skill

No. Choosing which fields, methods or reviewers to bring in is a choice about how to solve the task, which the skill leaves to the downstream AI. The useful part of the reframe, the audience, the decision and the time budget, is specification, and the skill already covers part of it: it asks about the purpose or decision a result supports, or a consequential constraint, when the answer would change the brief (SKILL.md). It does not name the audience or the time budget.

## Proposed comparison

Use the detail-enabled quarterly memo and its routine contrast. Freeze the same audience, decision, inputs, limits and deliverable for each arm. R12 adds an instruction to express the work as what its readers need to do and identify candidate fields from those activities. R13 adds an instruction to apply concrete analytical, editorial and adversarial methods from relevant fields. The latter needs evidence of the actual checks performed. Keep their prompt additions and grades separate, with compatible controls shared.

The blind reviewer checks whether the reframe clarifies the decision (R12) and whether the applied techniques improve support or surface a genuine alternative explanation (R13). The routine contrast tracks irrelevant reframing, excess analysis and invented risks. Preserve the shared accuracy and fidelity checks and meter all executions. Native multi-agent orchestration would require separately verified worker isolation, handoffs and parent and child receipts.

## Status

The original human-reviewed design called for the retail owner to supply the audience, decision, deadline and scope. The shared retail bank supplied the underlying data and memo format. Controls collected before those facts and the additional grades were frozen could not be reused for this question.

The [mock decision results](#mock-decision-results) supersede the earlier preparation requirement for the bounded single-worker comparison. The original owner-reviewed protocol remains available separately.

## Development screen on a mock retail decision

The maintainer authorized mock decision owners and independent agent review on 26 November. The [frozen conditions, additions and rubric](../bench/retail-reader-methods.json) specify an operations lead with one half-day follow-up, a ten-minute meeting and a 400-word limit. Use the existing licensed retail data and two existing requests with those same conditions in all arms. The earlier reports did not receive those decision constraints, so rerun their controls. Use the existing isolated worker, aggregate-report confidentiality check and separate blinded reviewer. Grade factual integrity, the usability of the decision (R12), and whether a concrete check materially supports a conclusion (R13). The routine totals memo checks proportionality. Keep transaction details private.

Freeze four controls, two repeats per request. For each article separately, stop if both quarterly controls pass its particular criterion and factual integrity. Otherwise run one treatment on each request, paired with its first control; the second control measures baseline consistency. Blind the reviewer to arms and assign fresh anonymous labels. Limit this development screen to eight workers and four reviewer calls. It measures the content of a memo. Actual business value and coordinating a team of specialists are outside its scope.

### Mock decision results

The blind reviewer passed both quarterly memos and both routine memos on all three frozen checks. All four were within the 400-word limit and preserved the protected inputs. Each gave the operations lead a supported choice within the half-day allowance. The quarterly memos demonstrated an evidence check that qualified a conclusion. Neither instruction qualified for a treatment run. There are zero paired wins, losses or ties and no worker failures or exclusions.

| Work shared by R12 and R13 | Calls | Processed tokens | Summed seconds |
| --- | ---: | ---: | ---: |
| Quarterly control memos | 2 | 240,099 | 164.0 |
| Routine control memos | 2 | 196,384 | 110.2 |
| Independent blind reviews | 2 | 31,500 | 116.2 |
| Total | 6 | 467,983 | 390.4 |

The workers used Codex with GPT-6.1 Sol at medium effort. The reviewer used Claude Code with Opus 5.5 and received the aggregate references, decision constraints and randomly labeled memos. It had no access to the arms, added instructions or worker summaries. Each study stopped at its own source criteria. The worker CLI did not report dollar equivalents. The review CLI reported $0.4210 across its two calls. The private study is `article-reader-methods-1`. No calibration, public effectiveness or skill adoption follows from these mock decisions.
