---
id: supply-relevant-data
title: Provide the underlying data for a quarterly review
source: Felix Rieseberg, How to be more ambitious, 13 Oct 2026
url: https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/
retrieved: 2026-11-24
kind: workflow
status: candidate
skill_fit: no
experiments: [article-retail-review-1-codex.supply-relevant-data]
---

## Claim

Rieseberg gives the agent more of the relevant business data when asking
what changed, why it changed and what to do. The comparison tests access
to transaction detail for a quarterly retail memo.

## Outside evidence

The essay describes an office scenario without reporting controlled
outcomes. The [licensed retail audit](../docs/status/2026-11-24-article-next.md#licensed-retail-materials)
establishes the contents and limits of the local inputs. Coding excerpts
and project documentation serve a related purpose in
[F23](supply-relevant-context.md), with different materials and outcomes.

## Fit with the brief skill

Provisioning a model with transaction detail is a downstream workflow.
The brief preserves the data, access limits and verification requirements
the requester supplies.

## Proposed comparison

- **Work and control.** The same worker, quarterly memo request, summary
  tables and definitions apply in both arms. The routine contrast needs
  two signed amounts already available in the summaries.
- **Treatment.** The request identifies one additional hash-verified
  transaction extract. The confined worker can read it beside its checkout.
  The report may use aggregate evidence from the extract. The archive,
  evaluator material and holdout stay outside both workspaces.
- **Final grade.** A retail or transaction-analysis reviewer checks
  numerical accuracy, traceability, limits and proposed actions on
  randomly labeled reports. The reviewer supplies independent grades
  and rationale and records any inferred assignment after grading.

## Status

**26 November development result.** Both quarterly control memos and both routine controls passed. [Independent review, measured outcomes and cost](../docs/status/2026-11-26-agent-reviewed-comparisons.md#r02)

**Earlier protocol and preparation**

Prepared for a separate development comparison with up to four plain
workers and two treatment workers, about 900,000 processed tokens before
stops. A real reviewer must first approve the frozen rubric. After the
control reports are captured, both quarterly controls meeting every
criterion stop treatment. If treatment runs, a second retail reviewer grades
the matched controls and treatment under fresh random labels. Usage and incomplete
attempts remain in the ledger. The single source task limits the scope of any result.
Scripted local rehearsals on Python 3.11 and 3.14 verified the native file
isolation, usage receipts and blind handoffs. They used zero subscription
workers and supplied no human grades.

The [task board](../bench/board-article-retail-review-1-codex.md) and
[review procedure](../docs/article-run.md#retail-human-review) show the
actual stage. [R03](prioritize-retail-decisions.md) and
[R06](use-professional-analytic-methods.md) share their own detail-enabled
controls on the same retail materials.

### Follow-up on repeat customers, 2 December

The earlier aggregate summaries answered the commissioned business memo. They did not contain customer links across purchases. Use the existing April–June licensed retail extract. For a small desk review use the first two country names alphabetically having 6–20 distinct qualifying identified orders and at least two distinct buyers. Select without looking at model responses or repeat counts. Use the first country's total order count as a routine contrast. A qualifying order has a positive noncancelled line at positive price. Both the roster and deduplicated orders are fixed. The same synthetic desk request asks for a count or an explicit unknown if the provided information is insufficient.

Run two ordinary answers with just total order count and distinct buyer count, one with additional order-level buyer identifiers, and one with a frequency table (number of buyers by order count). All other input and output instructions are identical. Grade numerical correctness separately from warranted abstention. If the totals uniquely determine the repeat count, mark the question answerable even in the ordinary arm. Repeat patterns can be ambiguous when buyer IDs are absent. Score each case separately, with two target cases and a routine control. This is a bounded component of access to relevant data.
