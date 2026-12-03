---
id: separate-planning-session
title: Plan and execute vague coding work in separate sessions
source: Mitchell Hashimoto, My AI Adoption Journey, 5 Feb 2026
url: https://mitchellh.com/writing/my-ai-adoption-journey#step-2-reproduce-your-own-work
retrieved: 2026-11-25
kind: workflow
status: deferred
skill_fit: no
experiments: []
---

## Claim

Hashimoto splits a vague coding request into a planning session and an
execution session. The recommendation came from reproducing his own manual
work with an agent. He describes the benefits of several changes he made
around the same time. This comparison isolates the session boundary.

## Outside evidence

The essay describes one developer's experience. The
[interview development screen](ask-questions-first.md) changes how facts are
obtained and handed off. [F19](../docs/status/2026-11-23-scope-reassessment.md#f19)
also calls for a specification and human plan critique. Each addresses a
different part of the workflow.

## Fit with the brief skill

Managing execution sessions belongs to the downstream workflow. The skill
preserves the user's requested planning and handoff requirements.

## Proposed comparison

- **Work and comparison.** Select shared coding projects whose initial
  requests leave a decision that can lead to materially different
  implementations. Freeze the available answers. Generate a common plan
  in a read-only session and keep its execution copy with the original
  request and all requester answers. A continues in the planning session.
  B starts a fresh session with the same execution copy. Both edit
  identical starters with matching model, permissions, time limit and
  access to further clarification.
- **Benefit and harm.** An early plan can anchor execution on discarded
  alternatives. A fresh session can also lose a useful rationale or repeat
  exploration. Score requested behavior and retained behavior independently.
  Record clarified decisions, repeated investigation, revisions, and total
  time and usage. Count common planning once in the campaign ledger. Include
  its time and usage in each end-to-end workflow estimate.
- **Shared-bank coverage.** Reuse cases with genuine decision ambiguity
  and independent acceptance and regression checks. Include a fully
  specified routine contrast. Freeze cases, clarification and plan
  acceptance criteria before selecting the run batch.

## Offline session rehearsal

On 25 November 2026, Codex CLI 0.171.0-alpha.13.2 used a scripted response
server restricted to a local port. Both arms received the same sample
request, clarification and approved plan at execution. The continued
session's request carried the prior planning exchange and its discarded
alternative. The fresh session's request carried neither. Both planning
threads selected the read-only profile at startup. The fresh execution
thread selected the write profile at startup. The continued thread
accepted the write-profile override for its execution turn.

The host emitted usage notifications with matching thread and turn IDs in
all four turns. The stand-in supplied 204 planning tokens and 258 execution
tokens per arm. The continued session reported 462 cumulative tokens at
execution. The fresh session reported 258. Accounting for the continued
session's earlier total yielded the same 258 execution tokens. The bench's
existing usage parser agreed with the fixture's input, cache and output
counts. The sanitized receipts matched under Python 3.11 and 3.14. All four
responses were scripted. Subscription model runs and tokens were zero.

The bench's updated [session collector](stage-test-and-commit.md#shared-usage-collector)
then reproduced 204 planning tokens and 258 incremental execution tokens
through the production conversation reader on the same installed host.
That check used three scripted responses and the same approved plan in the
continued and fresh execution requests.

The native tool rehearsal attempted the same disposable-file write in both
phases of each arm. The read-only planning turn denied it. The write
profile allowed it in the continued and fresh execution turns. A second
rehearsal reused the bench collector with these profiles and two scripted
responses per turn. It recorded 316 incremental fixture tokens for each
turn, counting both responses once. Receipts matched under Python 3.11
and 3.14.

## Shared development cases

The candidate selection verifies the saved `feature-request/1` material
manifest from `bench-2-codex`. It pins the first ambiguous request for each
of rate limiting, pagination and delivery retries and the first fully
specified request as a routine contrast. Each ambiguous request omits
four decisions with saved requester answers. The selection uses the
original list order and was made without looking at worker outcomes.
These are authored small projects.

The existing hidden feature check and the test suite from the pinned
starter provide separate grades. All four starters passed the retained
behavior tests and failed the feature check. The reference changes passed
both. Mutations to unsupported HTTP method handling, missing-item lookup,
and the delivery success return value passed the feature check and failed
the retained behavior suite. The rehearsal checked the suites against
their committed bytes. Runner integration must apply those frozen tests
to the submitted code independently of any test changes made by a worker.
An accepted common plan may leave little room for a quality gain on these
small projects. Apply the no-room stop to the control results before
starting fresh execution.

## Paired workflow rehearsal

The private rehearsal connected the four pinned cases to the installed
host and the bench conversation reader. For each case the host collected
questions, supplied the same saved requester facts, and accepted a
structured plan with nonempty implementation steps. It saved a handoff
bound to the task and starter commit. The retained session and fresh
session received byte-identical execution requests with the same original
request, facts and plan. Only the retained session carried the planning
exchange. Planning ran read-only, and both execution paths used the
write profile on isolated clones.

The grader copied the submitted code into an independent snapshot and
restored the pinned starter tests there. In one scripted control the
feature passed while the restored regression test detected a changed
HTTP method response. The worker's edited copy of that test had no effect.

| Scripted condition | Host outcome | Turns started |
| --- | --- | ---: |
| All target controls pass both grades | No-room stop before fresh execution | 12 |
| One target control misses a retained behavior | Four matched fresh executions from the saved handoffs | 16 |
| First planning turn reports no usage | Stops before the next planning turn | 1 |
| First planning turn reaches the ceiling | Stops before the next planning turn | 1 |

Reopening the rehearsal ledger preserved an unmatched start and a
reached ceiling. A changed task or clarification invalidated the
handoff. An empty plan failed acceptance. The sanitized receipts matched
on Python 3.11 and 3.14. All outcomes came from scripted replies and
authored code changes. Subscription usage was zero.

## Status

The [paired-study engine](../src/briefbench/paired_session.py) freezes the
case and worker settings and uses two independently planned controls
per case. Each fresh execution matches one completed control. An offline
test reopened the study, verified each saved handoff, and started only
the missing fresh executions with identical requests. Turn starts and
finishes feed ordinary bench usage accounting once each pair is matched.
An interrupted or duplicate receipt blocks more work. An all-pass target
control set suppresses fresh runs.

The installed host also reopened eight completed controls on the four
cases and ran their eight matching fresh sessions with scripted replies.
All 32 workflow turns were accounted for once. Both grades ran on the
submitted snapshots. The pinned retained suite ran read-only and
rejected the two scripted regressions despite the edited test copies.
For the hidden feature grade, the original assertions stayed in the
parent process. The confined subprocess received only API inputs, and
the four reference, starter, and mutation sets produced the expected
grades. Python 3.11 and 3.14 receipts matched.

The development screen is available through
`uv run briefbench bench run separate-planning-session --plan`. Its cold
estimate is eight retained controls and eight matching fresh executions.
Each control has a clarification turn, a plan turn and an execution
turn. That gives at most 32 session turns and about 4.8 million processed
tokens at the bench's fallback rate, before stops. A turn can include
several model requests. The six-million-token ceiling applies to
recorded usage across invocations.

The command freezes the host version, model, effort, command, grader,
and task identities. The installed host confirmed the pinned startup
settings before any turn was sent. Both packaged graders reproduced
the expected reference and mutation outcomes on all four tasks. The
offline command test exercised the estimate, completed pairs, board
report and version refusal. A native Plan-mode comparison has its own
acceptance checks.

**26 November development result.** Both independent grades passed on all
six retained-session executions of the three ambiguous source tasks and
both routine executions. The host recorded the same session across
questions, planning and execution for each control. Each worker received
the execution handoff saved for its pair. The frozen no-room rule stopped
all eight fresh executions. The 24 control turns used 974,849 processed
tokens and 491.3 turn-seconds. This leaves the effect of resetting a
session unmeasured. No instruction was adopted.
[Outcomes and costs](../docs/status/2026-11-26-session-workflows.md#f16-planning-session)

briefbench evidence: none yet for the fresh-session treatment.
