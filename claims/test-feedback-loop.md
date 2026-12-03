---
id: test-feedback-loop
title: Run project tests during implementation and repair failures
source: Addy Osmani, My LLM coding workflow going into 2026, 4 Jan 2026
url: https://addyosmani.com/blog/ai-coding-workflow/#keep-a-human-in-the-loop---verify-test-and-review-everything
retrieved: 2026-11-24
kind: workflow
status: deferred
skill_fit: no
experiments: []
---

## Claim

Osmani directs the coding agent to run the available project tests after implementing a task, debug any failures and rerun the tests. This card addresses that worker feedback component of a supervised workflow.

## Outside evidence

The article describes a practitioner workflow. It reports no paired effect of the instruction. [F01/F13](worker-verification.md) gives a worker a check it could otherwise derive. This comparison holds the available commands constant and changes the instruction to use the feedback.

## Fit with the brief skill

Testing and repair are downstream methods. The skill preserves testing requirements the requester already supplied.

## Proposed comparison

- **Work and comparison.** In a brownfield project with a runnable regression suite, implement a narrowly specified change to an existing report. A uses the original request and can choose how to verify. B gets the identical request and project plus an instruction to run the existing project suite after the change, inspect failures, repair and rerun. The tool, inputs and result access are identical.
- **Benefit and harm.** Requested and retained behavior are graded on unseen cases. Report the time and tokens spent and any editing of protected tests. Inspect ordered action logs for an actual post-edit check and any failure, corrective edit and rerun. If a first run passes, report one successful check and no observed repair cycle. Record spontaneous checking in A and keep quality separate from compliance, time and tokens.
- **Shared-bank coverage.** Reuse the four shared `project-regressions/1` tasks and the same plain runs as F08. Three projects have independent retained-behavior traps and working local suites that detect a plausible regression after an otherwise valid change. The fourth is a routine divisor edit. Verify a known-good implementation and a plausible broken one before any calls.

### Prospective shared feed comparison

An incremental feed has a visible regression suite that can actually fail. Both arms must preserve it. Only the treatment prescribes a test, repair and retest cycle. Compare actual behavior on additional inputs and inspect action receipts for a real failure and repair. A routine report change supplies the contrast. Both cases and the claim-specific stops were selected before running controls. [Coverage review and frozen comparisons](../docs/status/2026-11-26-coverage-followup.md)

## Status

The two new source controls ran and passed the public suite on first execution after editing. Both independently graded feed behaviors passed. No naturally failing test or feedback-loop treatment was observed. [26 November coverage follow-up](../docs/status/2026-11-26-coverage-followup.md#feed-results-and-second-worker)

**26 November development disposition.** All six source controls and both
routine controls passed the independent requested- and retained-behavior
checks. All eight ran the project suite after editing and passed on the
first run. Five source workers edited the protected test file, giving
1/6 source passes on the frozen whole-task grade. F21 tells the worker to
preserve that file, a direction absent from the control request.

Review stopped F21 before treatment at the behavioral ceiling. No control
encountered a test failure requiring a repair and retest. A future
comparison needs work with an observable repair opportunity and matching
file-edit rules. The human-review component requires its own participant.
F21 reused the eight F08 controls with zero additional workers. The shared
pool used 370,219 processed tokens and 143.6 worker-seconds. No adoption.
[Outcomes, action audit and costs](../docs/status/2026-11-26-regression-results.md)

briefbench evidence: none yet for the treatment.
