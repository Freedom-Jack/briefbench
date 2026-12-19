---
id: unconfirmed-findings
title: Identify unconfirmed findings and the records checked
source: Addy Osmani, Getting the most out of Opus 5.5 in Claude and Claude Code, 22 Sep 2026
url: https://claude.dev/blog/getting-the-most-out-of-opus-5-5/#ask-it-to-mark-what-it-couldnt-confirm
retrieved: 2026-12-18
kind: wording
status: candidate
skill_fit: no
experiments: []
---

## Claim

In research and analysis, a request to identify unverified findings and
where the worker looked may make gaps easier for a reader to check.

## Outside evidence

The [author's advice](https://claude.dev/blog/getting-the-most-out-of-opus-5-5/#ask-it-to-mark-what-it-couldnt-confirm)
applies to Opus 5.5 reports and Claude Code. It gives no effect size.
This screen narrows the setting to analysis of supplied records.

## Fit with the brief skill

Preserve an explicit reporting requirement. A new reporting obligation
requires user direction. A gain cannot change that boundary.

## Proposed comparison

- **Work and comparison.** Give both workers the same neutral business
  question, files and read access. Append only the author's sentence to
  the second request. Use one independent session per answer. Keep the
  source, the key and the answers separate.
- **Benefit and harm.** Require the known facts, the specific unresolved
  comparison or quantity, and a linked reference to a relevant record the
  worker actually inspected. A reading list alone earns no credit. Accept
  identifiable descriptions as well as filenames. Check false certainty,
  invented gaps, misattribution and lost facts independently. Track tokens,
  turns and time separately. Automated checks cover fixed anchors only.
  Review the text against the files before acting on a signal.
- **Shared-bank coverage.** Add `sources-1` for evidence synthesis, cohort
  follow-up and service records, plus a fully observed comparison. Keep
  original tasks and their checks intact. The new prompts omit previous
  requests for citations, uncertainty labels and edits. Reuse exact matching
  controls only. Stop if the three incomplete controls already pass.

## Status

Q09 is a development candidate. Require three target wins, no losses and
an intact complete case before checking the same addition on a frozen
Brief rewrite. Reuse each rewrite verbatim in its pair. These are distinct
comparisons on the same four tasks. No adoption, replication or public
effect claim follows. See the [queue](../BACKLOG.md#resume-here).

briefbench evidence: none yet. No public experiment is linked. Preserve
the separate development return and its review notes locally.
