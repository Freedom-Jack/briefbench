---
id: stage-test-and-commit
title: Deliver plan steps one at a time, testing and committing each
source: Addy Osmani, My LLM coding workflow going into 2026, 4 Jan 2026
url: https://addyosmani.com/blog/ai-coding-workflow/
retrieved: 2026-11-24
kind: workflow
status: deferred
skill_fit: no
experiments: []
---

## Claim

Osmani breaks a reviewed coding plan into small tasks, supplies them to the
agent in sequence, and tests and commits each completed step. The intermediate
commits give the developer a way to inspect changes and recover from later
regressions.

## Outside evidence

The source describes a practitioner workflow without a paired comparison.
[F21](test-feedback-loop.md) plans a test of the worker's use of existing tests
as feedback. [F02](goal-brief-over-steps.md) compared two prompt forms.
Sequential delivery with tested intermediate commits remains an open comparison.

## Fit with the brief skill

The scheduling, verification, and commits are downstream work. The skill
preserves workflow requirements the requester already supplied.

## Proposed comparison

- **Work and comparison.** Both arms get an identical project, reviewed
  specification, plan contents, visible checks, model and permissions. A
  receives the full plan at once and chooses its own implementation and
  testing sequence. B receives one step at a time in a continuing worker
  session. The host checks each submitted stage and records a real commit
  after it passes, then supplies the next step. The full specification
  remains available throughout. The first screen measures that workflow
  bundle.
- **Benefit and harm.** Use independent final acceptance and regression
  checks in both arms. In B retain each tested tree, commit and check receipt.
  Record failed, repaired and repeated stages, and whether the last known
  good state remains recoverable after a regression. Account for all
  worker turns and elapsed workflow time. Keep a routine single-step case
  to expose unnecessary overhead.
- **Shared-bank coverage.** Reuse an integration task with independent
  requested and retained behaviors. A stage needs an externally checkable
  result that can pass while subsequent work is still pending. Verify the
  staged reference, a failing later step and its corrected successor
  before adding a runnable shared-bank workflow. Existing controls may be
  reused only if their input plan and worker conditions match A exactly.

## Offline checkpoint rehearsal

On 24 November 2026, the rehearsal reused one authored
`integration-state/1` accounting project. It split the repair into a record
decoder, snapshot aggregation, and the report API and command. The bench's
isolated clone helper started both arms at the same commit. Scripted edits
ran under the installed Codex 0.171.0-alpha.13.2 task-worker permission
profile. The edit script used the resolved system Git binary and a clean
Git configuration for read-only history. Attempts to write Git metadata
and read the private check data were denied.

The host staged only the scoped changes and evaluated an export of their
exact Git tree. It recorded the tested tree as a commit only when both
the visible tests and private cumulative checks passed. One attempt tried
to change the protected smoke test. A different attempt introduced an
equal-sequence aggregation regression while the smoke test still passed.
Both left the previous accepted commit in place. The rehearsal recovered
and checked that commit, corrected the aggregation and completed the final
stage. The three staged commits and the one-shot commit had the same
accepted final tree. The saved Git bundles were reopened, all four accepted
commits passed their recorded checks, and the rejected patch reproduced
its failure. These checks passed on Python 3.11 and 3.14.

The separate grading rehearsal exposed only the submitted snapshot and
test inputs to the code under review. Expected results stayed in the
parent verifier. The read-only child could import its submission but
could neither read a private canary nor write to the snapshot. The parent
accepted all four saved passing commits and rejected the reconstructed
regression. The final check exercised both the API and the command.

### Session metering prerequisite

The installed app-server schema identifies a usage notification by thread
and turn. In a scripted two-turn transcript, a usage notification arriving
after the first turn's completion was read into the second exchange. The
current interview parser counted all 77 tokens as the second exchange's
usage. This reproduces a collector limitation under the scripted ordering.
The live notification order remains unverified.

A staged worker needs to correlate usage with the matching thread and turn
before issuing the next step. A local verifier correctly attributed the late
receipt, counted a duplicate once and withheld a total for missing or
decreasing usage. The [separate-session rehearsal](separate-planning-session.md#offline-session-rehearsal)
also verified ordinary native event order using a scripted local response
provider. The future transport must correlate receipts before advancing and
verify complete usage, including late events. Both rehearsals used zero
model calls.

### Shared usage collector

On 25 November 2026, the existing bench conversation reader gained a
collector that ties completion and cumulative usage to the acknowledged
thread and turn. It waits for a late matching receipt within the existing
turn deadline and records an unknown cost on missing or inconsistent
usage. Raw receipts remain in the transcript. Offline tests exercised a
late matching receipt, a duplicate from a preceding turn, an unrelated
thread, missing usage and a changed previous total. The installed Codex
host also passed the production reader check against a local scripted
provider. A further rehearsal checked native tool turns with two responses
each. Each turn counted both responses once. No subscription model calls
were used.

## Recovery case and routine contrast

The first recovery case from the shared `integration-state/1` recipe was
generated in scratch using its existing seed. Stage one corrected preview
and legacy state handling. Stage two corrected in-memory transitions
and preserved the request data. Stage three checked persistent updates
and reopening the saved state. Confined executions received test inputs
and wrote any simulated state into a separate scratch folder. The parent
checked each cumulative result before the host committed it.

A scripted stage-two regression changed the earlier hold behavior.
The cumulative grade rejected it, the previous commit stayed in place,
and restoring that commit passed its original grade. The corrected step
and final state passed. The saved divisor-edit task from the reporting
bank also passed its separate single-step check. The starter and accepted
commit hashes and receipts match under Python 3.11 and 3.14. These are
authored fixtures and scripted edits. There were zero subscription calls.

## Prepared development screen

The two targets are the first accounting and recovery cases from the saved
integration bank. The routine contrast reuses the saved reporting-bank
divisor edit. Both arms get the same original request, contract, visible
check, reviewed plan contents and allowed edit paths. The full-plan arm
receives the complete plan in one turn. The staged arm receives one step
per turn and may repair a rejected stage once in the continuing session.
It retains the rejected patch and continues from the last accepted Git
commit, with rejected edits still available for repair. Only an exact tree
that passes the cumulative checks becomes a commit. Each accepted commit
is saved in a separate Git bundle. The parent grader compares observations
from a read-only copy. The simulated persistent workflow uses a separate
writable folder. Host time, worker turns, retained behavior and final
acceptance have separate records.

The three tasks have two repetitions in each arm. The six full-plan
controls run before treatment and are saved for resumption. If every
target control passes both grades, the treatment is skipped. Total known
usage is checked before each turn against the six-million-token ceiling.
Missing, ambiguous or failed usage stops the screen for inspection.
The cold maximum is six full-plan controls and six staged sessions, up to
34 turns including eligible retries and about 5.1 million processed tokens
before stops. The earlier report-regression controls use a different
prompt and cannot supply the full-plan arm.

```sh
uv run briefbench bench --bench bench/bench-3-codex.json run stage-test-and-commit --plan
```

On 25 November 2026, the installed host's local grader rejected the three
starters and accepted all seven reference stages on Python 3.11 and 3.14.
It rejected late snapshot and hold regressions. It also caught changes
that broke the neighboring service behavior while the requested fix still
passed. Scripted workers exercised accepted-tree recovery,
protected edits, no-room, retries and usage stops. The installed host also
completed three tool-using attempts on one session against a local
scripted responder, with separately matched turn receipts. These checks
used zero subscription turns. The worker comparison awaits separate approval.
Measuring practical review or recovery for a developer would require a
participant to inspect changes or recover an earlier state while recording
time and correctness. [Task board](../bench/board-3-codex.md)

## Status

**Prospective correction, 26 November.** The rehearsals above used
`integration-state/1`. Before the first subscription turn, the
[grading audit](../docs/status/2026-11-24-grading-audit.md) identified a
contract-valid accounting implementation that a private helper check could
reject. The hosted recipe now takes the first accounting and recovery
tasks from the saved `integration-state/2` public-contract bank and the
same routine reporting task. The two early accounting checkpoints have
explicit interfaces in both arms' plans. The final grader uses the
public service and command with independent histories. It also checks
the exact Boolean state flags and verifies atomic replacement with a
reader opened before an update.

The installed host's confined grader rejected both starters on the
requested feature, passed all six reference stages, accepted a different
accounting implementation with the private helpers removed, and rejected
in-place persistence. The unrelated behavior passed in each of these
rehearsals. The updated estimate remains up to 34 subscription turns
and 5.1 million processed tokens. Practical human review and recovery
remain outside this comparison.

**26 November development result.** All four full-plan executions on the
two integration repairs and both routine executions passed the independent
feature and retained-behavior checks. All six workers ran the visible
suite after editing. The frozen ceiling stopped the six staged sessions
before any hosted checkpoints or stage repairs. Six control turns used
388,331 processed tokens and 178.3 turn-seconds. The staged effect remains
unmeasured. No instruction was adopted.
[Outcomes and costs](../docs/status/2026-11-26-session-workflows.md#f20-staged-plan)

briefbench evidence: none yet for the staged treatment.
