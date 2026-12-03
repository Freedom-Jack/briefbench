---
id: retail-early-signal
title: Simulate historical behavior and test an early non-return signal
source: Felix Rieseberg, How to be more ambitious, 13 Oct 2026
url: https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/
retrieved: 2026-11-25
kind: workflow
status: candidate
skill_fit: no
experiments: [article-r09-codex.forecast]
---

## Claim

Use past customer records to simulate historical behavior, find a new signal
available early enough to be useful, and check its predictive value against a
period the worker cannot access during development.

## Outside evidence

Rieseberg gives an example request for discovery and independent validation.
The [July development baseline](../docs/status/2026-11-24-article-next.md#r09-historical-baseline)
establishes a historical comparator and simulation targets for identifiable
customers. The licensed retail data measure observed 60-day non-return.

## Fit with the brief skill

The brief preserves the requested signal, forecasting window and data access
conditions. Choosing, running and validating a simulation belongs to the
downstream forecasting workflow.

## Proposed comparison

Both workers receive identical read-only history, definitions, a frozen roster
and its recency/frequency baseline. Both submit one September forecast per
eligible customer and document their evidence and limits. The treatment also
simulates July behavior, looks for an earlier signal, and tests whether the
signal is eligible for inclusion in the forecast. An independent retail
auditor checks the actual simulation and signal evidence. A separate evaluator
checks historical fit, freezes the pair and scores the same reserved customers
once for average precision and Brier score against the control and baseline.

## Status

**26 November development result.** The candidate failed the advance-notice requirement. [Independent review, measured outcomes and cost](../docs/status/2026-11-26-agent-reviewed-comparisons.md#r09)

**Earlier protocol and preparation**

Prepared as a later development batch with one control and one treatment, about
300,000 processed tokens before stops. A retail reviewer must approve the
simulation tolerances, observation lead and forecast decision rule. The historical follow-up remains sealed until capture and candidate review.
The [task board](../bench/board-article-r09.md) tracks evidence and cost.

### Seven-day historical replay, 2 December

Freeze a development replay before calculating the new scores. Use the previously selected last-purchase-day units predictor, the archived flexible recency/frequency logistic model, ridge penalty 1, and the open retail history. Issue the July forecast on 25 July, seven calendar days before the start of the 1 August–29 September target. Determine roster, recency, frequency and units from transactions available at issue time. Each historic training cohort uses the same lead. Admit only cohorts whose 60-day labels were complete by the July issue date. Compare average precision (higher is better) and Brier score (lower is better) on identical customers. Repeat at one day as a reproduction check. July was previously used for development. September's reserved future outcomes belong to the original study and stay sealed. This replay tests the predictive component of the workflow.
