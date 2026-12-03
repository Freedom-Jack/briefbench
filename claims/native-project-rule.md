---
id: native-project-rule
title: Load project rules from the native instructions file
source: Addy Osmani, My LLM coding workflow going into 2026, 4 Jan 2026
url: https://addyosmani.com/blog/ai-coding-workflow/#customize-the-ais-behavior-with-rules-and-examples
retrieved: 2026-11-26
kind: workflow
status: deferred
skill_fit: no
experiments: []
---

## Claim

Osmani maintains a project rules file and supplies it to the coding agent
at session start so its changes follow the team's conventions. This screen
compares native loading with supplying the same file text in the request.

## Outside evidence

The source gives a practitioner account. The earlier [inline example result](inline-project-example.md)
tested a different intervention. The [local rehearsal](../docs/status/2026-11-24-article-next.md#f24-claude-code-project-rule-rehearsal)
verified source discovery and the submitted text without model inference.

## Fit with the brief skill

Automatic loading belongs to the worker host. A brief can preserve a project
rule the requester already supplied. Editing or activating a project guide
is outside the brief's role.

## Proposed comparison

On the four shared report-contract tasks, keep the starter, guide bytes,
permissions, model, effort and hidden graders equal. Give the inline controls
the guide with the request and exclude its file from automatic loading.
Load the same guide at startup for the native arm. A local startup check
and a submit hook require the expected guide and request digests. Record
publishing and API behavior separately, with the fourth case serving as a
routine contrast. Stop at the publishing ceiling on the three source cases.

## Status

The [native recipe](../bench/article-native-guide-1-claude.json) reuses the
same task files as the direct-rule comparison. It requires fresh inline
controls because the worker and delivery differ. Eight controls plus up to
four treatments cost about 1.8 million processed tokens before stops.
The control ceiling applies to publishing on the three source projects.

**26 November result.** All eight inline controls returned verified delivery and usage receipts and passed both checks. The publishing grade reached 6/6 on the source projects. The runner skipped the native arm. The controls used 398,225 processed tokens. [Hosted control results and usage](../docs/status/2026-11-26-report-contracts.md#native-project-guide)

briefbench evidence: none yet for the skipped treatment. The control results are reported above.
