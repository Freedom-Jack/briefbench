---
id: worker-verification
title: Give the coding agent a runnable check of its work
source: Boris Cherny, Building Claude Code, July 2026, and Mitchell Hashimoto, My AI Adoption Journey, February 2026
url: https://www.ycrootaccess.com/p/boris-cherny-building-claude-code
retrieved: 2026-11-24
kind: workflow
status: deferred
skill_fit: no
experiments: []
---

## Claim

A coding agent can correct mistakes during implementation when it can run a meaningful external check of the behavior it is building. Cherny describes a running app and a comparison with an existing implementation. Hashimoto independently recommends giving an agent a way to verify its work. [Cherny interview](https://www.ycrootaccess.com/p/boris-cherny-building-claude-code) · [Hashimoto essay](https://mitchellh.com/writing/my-ai-adoption-journey)

## Outside evidence

Osmani repeats this recommendation in October, including executable checks. These sources motivate a development comparison on Codex. [Agentic Verification, 14 October 2026](https://addyo.substack.com/p/agentic-verification)

## Fit with the brief skill

Providing a runnable verifier is downstream execution support. A brief can preserve a check the user already supplied. This study measures the former capability.

## Proposed comparison

Both workers receive the same task folder, sample input, documented expected example, ability to run code, and ability to write their own tests. B also receives a working, copyable command that checks the public API against that example. It can run the command while editing and respond to its output. A worker that chooses its own verification in A is a valid baseline. Inspect action logs before making any claim about actual uptake. Offering a verifier and requiring repeated repair are different interventions.

Use a shared coding family with nontrivial signed, conditional or latest-state calculations. A check against the public sample can expose a wrong sign, accidental double counting, or counting an ineligible record. Grade numeric behavior on new inputs. Include output convention in overall task quality. Include a routine, fully specified case. Freeze those task kinds before the workers run. Report whole-task and claim-specific paired results, elapsed time and tokens. A working sample check proves the mechanism is available. A worker that hardcodes the public answer must still fail the independent evaluation.

### Prospective shared feed comparison

Both arms receive a visible ledger-feed sample and its published expected output. Only the treatment also gets the copyable comparison command. Compare final behavior across empty pages and replayed revisions. Audit actual use of the offered check. A routine report change supplies the contrast. Both cases and the claim-specific stops were selected before running controls. [Coverage review and frozen comparisons](../docs/status/2026-11-26-coverage-followup.md)

## Status

The shared feed successor had two passing source controls. Both independently ran the offered sample and correctly handled reachable pages and revision order. The routine controls passed too. Zero treatments ran. [26 November coverage follow-up](../docs/status/2026-11-26-coverage-followup.md#feed-results-and-second-worker)

Prepared for the small-code component of F01 and F13. The original long-running desktop comparison, UI measurement and a forced run–repair–retest workflow have separate conditions. None were executed in preparing this card.

**24 November result.** The six source controls passed numeric behavior, so the
runner stopped before offering the exact check. All six built and called their
own Python sample comparison in the action log. The full check passed in 5/8
of the controls across four tasks. Those eight runs cost 521,089 shared tokens
and the offered-check treatment added no calls. Cherny and Hashimoto share this
outcome. A visible suite with fixable failures is required to test whether the
feedback cycle itself improves results.

[Scoped outcome, costs and grading audit](../docs/status/2026-11-24-article-results.md).

briefbench evidence: none yet for the treatment.
