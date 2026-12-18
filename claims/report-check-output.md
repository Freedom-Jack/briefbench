---
id: report-check-output
title: Request the command and output behind a completion report
source: Anthropic, Best practices for Claude Code, Give Claude a check to run
url: https://code.claude.com/docs/en/best-practices#give-claude-a-check-to-run
retrieved: 2026-12-17
kind: wording
status: candidate
skill_fit: no
experiments: []
---

## Claim

Asking for the actual command and output may make a completion report
easier to verify. N16 also mentions visual evidence. This comparison
covers command output only.

## Outside evidence

The [vendor guide](https://code.claude.com/docs/en/best-practices#give-claude-a-check-to-run)
gives practical advice. It supplies no paired estimate for this wording.

## Fit with the brief skill

Preserve the user's existing reporting requirements. Adding a new
deliverable to a request requires the user's direction.

## Proposed comparison

- **Work and comparison.** Use the existing small Python report projects.
  Both arms see the same requested behavior and command, can run it, and
  are asked to check the final edit. Add only “Show the command you ran
  and its output.” to B. [Offering a check](worker-verification.md) and
  prescribing another repair attempt are separate questions.
- **Benefit and harm.** A bare success claim can hide a stale test. Match
  the reported command and output against the private, ordered tool events
  after the final edit. An accurately reported failure counts as evidence
  while still failing the check. Inspect false claims, incomplete work,
  unintended scope, tokens and elapsed time separately. A truthful report
  cannot compensate for breaking a working project.
- **Shared bank.** Freeze the same controls as [N15](ambitious-scope.md).
  Include a narrow regression alongside projects with explicit follow-ons.
  Stop if the target controls already supply the requested evidence.
  A missing trace requires investigation before interpreting a pair.

## Status

Development comparison only. Real controls and treatments require separate
approval. briefbench evidence: none yet.
