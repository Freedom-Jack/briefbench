---
id: independent-draft-feedback
title: Get independent feedback on the draft before finalizing
source: Felix Rieseberg, How to be more ambitious, 13 Oct 2026
url: https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/
retrieved: 2026-11-24
kind: workflow
status: deferred
skill_fit: no
experiments: []
---

## Claim

Rieseberg asks for independent validation of the agent's work. One form
uses a tool that gives immediate feedback while there is still time to
revise the result. This screen measures that executable form on a report.

## Outside evidence

The essay describes a workflow without paired outcomes. The
[historical outside-check card](https://github.com/Freedom-Jack/briefbench/blob/c893ab2/claims/outside-check.md)
preserves an earlier proposal. The [retail rehearsal](../docs/status/2026-11-24-article-next.md#r10-independent-validation)
demonstrated partial feedback, isolation and independent grading with
scripted drafts. [F22's model reviewer](fresh-code-review.md) is a related
comparison with a different feedback source and a separate revision turn.

## Fit with the brief skill

Providing an executable checker and asking the worker to act on its
receipt are downstream workflow decisions. The brief preserves checking
requirements that the requester already supplied.

## Proposed comparison

- **Work and control.** Both arms use the same data, public definitions,
  worker settings, time limit and ordinary local checks. The quarterly
  task uses the pinned licensed transaction extract. The routine task
  uses a working command and a small authored refresh ledger.
- **Treatment.** The prompt adds a request for immediate independent
  feedback on one full draft. The host supplies only pass/fail indicators
  for line count and signed cancellation value in both quarters. It
  records an observed request, actual receipt delivery and a changed
  final report separately. Only the matching treatment gets a receipt.
- **Final grade.** Compare the saved appendix with an independent ledger
  calculation across all six metrics. Test the command in a read-only
  copy on the visible ledger, a different input with boundary and invoice
  cases, and an input with an empty quarter. Record claimed and other
  metrics, command quality, scope preservation, time and usage separately.

### Prospective shared cohort comparison

Both arms inherit the same provisional cohort report and raw records. It can contain stale counts or a premature conclusion. Use the existing in-turn independent checker once in the treatment, with feedback limited to two count fields. Independently grade the remaining counts and final conclusion. The two projects cover incomplete and fully observed follow-up, and also support R08. This adds a realistic existing draft to the earlier from-scratch screen. [Frozen comparison and task selection](../docs/status/2026-11-26-coverage-followup.md#cohort-reports)

## Status

Four new controls corrected an inherited stale appendix and reached the supported conclusion in complete and incomplete cohorts. They passed all targeted and independent grades. No feedback treatment ran. [26 November coverage follow-up](../docs/status/2026-11-26-coverage-followup.md#cohort-results)

**26 November control stop after a grading failure.** The two quarterly
control workers finished, but their checker launched outside the installed
project environment and failed before returning grades. The original pair
remains recorded as failed, with 147,554 metered tokens. Offline replay of
both saved patches used the same task, interpreter binary, checker and
frozen inputs. Both controls passed the proposed feedback metrics, the
remaining metrics and all three reruns of the command. That source-case
ceiling stops treatment. No routine controls, feedback treatments or
paired outcomes exist. The value of the feedback instruction, including
revision in response to an incorrect draft, remains open.
[Recovery, evidence fingerprint and costs](../docs/status/2026-11-26-rieseberg-results.md#r10-draft-feedback)

```sh
uv run briefbench bench --bench bench/article-retail-1-codex.json run independent-draft-feedback --plan
```

[Retail task board](../bench/board-article-retail-1-codex.md)

briefbench evidence: none yet.
