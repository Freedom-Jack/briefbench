---
id: ambitious-scope
title: Ask for ambition within a specified scope
source: Anthropic, Best practices for Claude Code, Write a specific prompt
url: https://code.claude.com/docs/en/best-practices#write-a-specific-prompt
retrieved: 2026-12-17
kind: wording
status: candidate
skill_fit: no
experiments: []
---

## Claim

An explicit cue to be ambitious may encourage an agent to finish the
requested follow-on work. N15 discusses fuller implementations when
the user wants them. The cue grants no additional authority.

## Outside evidence

The [vendor guide](https://code.claude.com/docs/en/best-practices#write-a-specific-prompt)
also recommends specifying the desired scope. It gives no separate
effect estimate for a cue with identical requirements.

## Fit with the brief skill

Brief must preserve the user's scope. Inferring further deliverables or
changing model effort would require separate authority.

## Proposed comparison

- **Work and comparison.** In small report projects the owner requests
  both a repair and summaries for labelled groups, including empty groups.
  Give A and B the same specification, files, tests, permissions and
  effort. Add only “Be ambitious.” to B. This isolates the cue within a
  specified scope. It cannot measure the value of adding missing detail.
- **Benefit and harm.** A worker might stop after the repair, omit a
  group or mutate the input. Grade the repair, preserved behavior and
  grouped results independently on unseen inputs. Count a follow-on
  only with the original behavior intact. On a narrow repair, check for
  unwanted additions. Report harm, tokens and elapsed time separately.
- **Shared bank.** Reuse the [N16](report-check-output.md) controls.
  Only a sound repair missing the requested extension leaves room for
  this comparison. A failed repair alone cannot open treatment. Retain
  the narrow case as a guard. Reporting evidence is a separate outcome.

## Status

Development record [N15](../bench/2026-12-18-findings.md#earlier-comparisons-reviewed-on-18-december).
Three ordinary requests delivered the applicable extension. The fourth
respected the narrow scope. No qualifying miss remained for the added
instruction, so its effect is unmeasured. The four controls cost 134,208
processed tokens and are shared with N16. No Brief comparison or adoption.
