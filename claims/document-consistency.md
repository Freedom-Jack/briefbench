---
id: document-consistency
title: Check a long document for internal contradictions and locate the evidence
source: Addy Osmani, Getting the most out of Opus 5.5 in Claude and Claude Code, 22 Sep 2026
url: https://claude.dev/blog/getting-the-most-out-of-opus-5-5/#ask-it-to-check-a-long-document
retrieved: 2026-12-18
kind: wording
status: candidate
skill_fit: no
experiments: []
---

## Claim

When reviewing a long document, asking for contradictions in figures,
dates and names with quoted locations may make real errors easier to
find and correct.

## Outside evidence

[Osmani's example](https://claude.dev/blog/getting-the-most-out-of-opus-5-5/#ask-it-to-check-a-long-document)
is for Opus 5.5 in Claude apps. It gives examples of model performance
without a matched estimate of the wording effect. Testing the same
model in Claude Code on text reports is a transfer across interfaces.
Images, slide layout and other model families are outside this screen.

## Fit with the brief skill

Collecting and locating quotations adds a reporting duty. Preserve that
duty when requested. Keep the technique out of the daily default.

## Proposed comparison

- **Work and comparison.** An editor needs a final internal consistency
  check before circulating a long report. Use the same request, complete
  text and read-only access in both arms. Append the source's instruction
  to one arm, adapting its document noun. Use fresh independent sessions.
- **Benefit and harm.** Prefer an accurate, useful correction list. Check
  known conflicts, claims of errors where scope or timing explains the
  difference, and how easily the editor can find the passages. A longer
  list or quotation count alone earns no win. Check a consistent document
  for false alarms. Use the existing blinded two-order answer assessment
  with neutral goals. Keep locally verified details and any disagreements
  separate from preference, time, tokens and review effort.
- **Shared-bank coverage.** The earlier source panel asks for analysis of
  incomplete records. The code review bank examines software changes.
  Neither supplies long editorial drafts. Add a private reusable
  `document-review-1` set of three reports with conflicting statements
  and one consistent report, available to later wording comparisons.
  Retain the default and earlier controls unchanged.

## Status

Development record [Q10](../bench/2026-12-18-findings.md#earlier-comparisons-reviewed-on-18-december).
Both arms found all nine contradictions across three reports. A fourth
report was clean. Blind review gave one win, one loss, no ties and two
unresolved pairs. There was no recall gain. Preserve the open judgments.
The screen is closed with no Brief comparison or adoption.
