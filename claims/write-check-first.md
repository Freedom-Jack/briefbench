---
id: write-check-first
title: Build an objective check before implementing the change
source: Andrej Karpathy, Sequoia Ascent talk, 30 Apr 2026
url: https://karpathy.bearblog.dev/sequoia-ascent-2026/
retrieved: 2026-11-24
kind: workflow
status: deferred
skill_fit: no
experiments: []
---

## Claim

Karpathy describes verifiability and feedback as conditions for effective agentic engineering. This comparison tests the coding component of establishing a runnable success signal before implementing a change.

## Outside evidence

The talk relates tests and observable feedback to agent effectiveness. It does not report a paired effect of writing the check before implementation. The posted transcript is a model-cleaned transcript reviewed by the speaker. The separate F01/F13 comparison offered an existing sample check.

## Fit with the brief skill

Constructing and running checks is a downstream method. The skill preserves verification requirements already set by the requester.

## Proposed comparison

**Source clarification, 12 December 2026.** The [transcript](https://karpathy.bearblog.dev/sequoia-ascent-2026/)
connects capability to verifiable outcomes and feedback. I could not verify
a general instruction to write a regression test before every patch there.
The sequence below is a project hypothesis. A requested regression test is
an engineering requirement. To isolate order, require the same passing test
from both arms and observe one running it before implementation and the other
afterward. Letting A choose when to test measures the added instruction.
Adding a test only to B measures a change in deliverables.

- **Work and comparison.** Both arms receive the same brownfield project and report-change request. A chooses when and how to check. B builds and runs a targeted acceptance check while the starter is intact, implements, and reruns. Both can use the project's existing tests.
- **Benefit and harm.** Independent held-out inputs measure requested behavior and retained behavior. A secondary check exercises the newly submitted test on a correct implementation, the starter and a known regression. Review the action log for evidence it ran before edits and again after. A missed change, an irrelevant or overfitted test, extra work or changed protected tests can count against the intervention.
- **Shared-bank coverage.** Use three authored reporting changes with different retained-behavior edge cases and one routine contrast from `project-regressions/1`. Reuse the same controls as F21. The hidden grader checks output on other data and evaluates submitted checks separately. The routine case lacks an independent known regression implementation beyond the starter.

### Prospective shared feed comparison

Both arms must add a runnable acceptance test in the same named file and preserve the existing tests. Only the treatment specifies that the new test must run before implementation and again afterward. Independently run the submitted tests on a correct implementation and two plausible errors. Record final functional correctness and observed timing separately. A routine report change supplies the contrast. Both cases and the claim-specific stops were selected before running controls. Coverage review and frozen comparisons (local only)

## Status

The new feed made the test-file obligation explicit in both arms. Both Codex source workers supplied tests that accepted the reference and caught both known faults. A second-worker replay found the same supported-input coverage in both Opus source suites despite raw failures from out-of-contract test cases. Both screens stopped before treatment. 26 November coverage follow-up (local only)

**26 November development disposition.** The six plain workers on the three
source projects all passed the independent requested- and retained-behavior
checks. Both routine controls passed as well. Five source workers edited
the protected existing test file, giving 1/6 source passes on the frozen
whole-task grade. The ordinary request gave no instruction about that file.
Review stopped F08 before treatment at the behavioral ceiling.

No control ran a test before editing the implementation or submitted the
separately named acceptance test for independent grading. F08's instruction
also directs the worker to a separate file, which could affect the frozen
grade independently of when the worker tested. The test-first mechanism
and the quality of the tests it would produce remain unmeasured. F08
shares eight controls, 370,219 processed tokens and 143.6 worker-seconds
with F21. A future comparison needs independent new-work justification,
room on behavior and equal file-edit rules in both arms. No adoption.
Outcomes, action audit and costs (local only)

Development record [F08](../bench/2026-12-18-findings.md#reconciliation-on-20-december).
A later six-pair test-first comparison produced 1/6 passes in each arm,
one win, one loss and four joint failures. Existing tests were edited and
some new checks rejected the correct reference. These data do not isolate
test order. The November control stop above applies to the earlier panel.
