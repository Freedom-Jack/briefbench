---
id: use-professional-analytic-methods
title: Use professional analytical instruments in a retail review
source: Felix Rieseberg, How to be more ambitious, 13 Oct 2026
url: https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/
retrieved: 2026-11-25
kind: workflow
status: tested
skill_fit: no
experiments: [article-retail-methods-1-codex.shared-analysis, retail-report-reader-recovery-v1.shared-analysis]
---

## Claim

Ask the worker to perform analysis with the database and statistical methods
a professional would use. The intended benefit is a more defensible investigation
of observed business changes.

## Outside evidence

The essay illustrates actual method use in a business review and reports no
controlled outcomes. [Local tool rehearsal](../docs/status/2026-11-24-article-next.md#matching-r03-and-r06)
verified database and statistical tool availability and checked signed totals.

## Fit with the brief skill

The brief preserves any analytical methods the user asks for. Choosing and
applying methods for a retail investigation belongs to the downstream worker.

## Proposed comparison

- **Control.** Write the same quarterly memo as [R03](prioritize-retail-decisions.md)
  using the same summaries, read-only detail, tools and worker settings. Keep the
  routine signed-totals case to measure cost and unnecessary analysis.
- **Treatment.** Ask the worker to actually run database queries and use a
  statistical method suited to the question when warranted.
- **Grade.** A real retail reviewer grades randomized reports on common criteria
  plus handling of signed cancellations, missing identifiers, the unit of analysis
  and support for conclusions. After the blind grades lock, a separate private
  audit verifies completed tool actions from the saved transcripts. Adequate
  controls that already use both instruments stop the treatment on the source task.

## Status

**26 November development result.** Both tasks passed with and without the methods prompt. [Independent review, measured outcomes and cost](../docs/status/2026-11-26-agent-reviewed-comparisons.md#r06)

**Earlier protocol and preparation**

Prepared for a separate joint development batch with [R03](prioritize-retail-decisions.md).
It uses up to four shared controls and two treatment workers per claim, eight
workers and about 1.2 million processed tokens in total before stops. A retail
reviewer must approve the rubric and grade the controls, and an auditor must
inspect private actions after grading. If a treatment runs, a second retail
reviewer grades the randomized matched reports. See the
[task board](../bench/board-article-retail-methods-1-codex.md).
