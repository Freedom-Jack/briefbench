---
id: fresh-code-review
title: Ask a fresh session or another model to review the draft
source: Addy Osmani, My LLM coding workflow going into 2026, 4 Jan 2026
url: https://addyosmani.com/blog/ai-coding-workflow/
retrieved: 2026-11-25
kind: workflow
status: deferred
skill_fit: no
experiments: []
---

## Claim

Osmani sometimes asks a second session or another model to read the code
produced by his main coding agent. A second review can catch a subtle error
that the writer overlooked. The source also calls for manual inspection and
testing when accepting code.

## Outside evidence

**12 December 2026.** The [source](https://addyosmani.com/blog/ai-coding-workflow/)
describes an optional fresh review. Three verified detections and zero false
alarms across six variants show that the planted cases are reviewable.
Incremental benefit requires matched continuing reviewers with the same
drafts, review budget, repair permissions and independently scored final work.

The source describes practice without paired results. The
[native review study](native-review-before-repair.md) started from a seeded
commit and stopped at an unknown usage receipt. It used a different control.
R10 (local only) includes other
forms of independent validation. See the preparation record (local only)
for the installed-host permission rehearsal.

## Fit with the brief skill

Arranging the review and revision is downstream work. The brief preserves
any review requirements the requester supplies.

## Proposed comparison

- **Shared draft.** Implement the request once per pair. Save the exact
  submitted Git tree, its parent and the draft grade. In A, the writer
  switches to read-only and reviews its own draft. In B, a fresh read-only
  session on the same model reviews the same tree, diff and request. Match
  the review time limit, visible checks, allowed paths and finding format.
- **Matched revisions.** Start a fresh, write-capable worker in each arm
  from the saved draft. Supply its arm's findings and the same original
  request. Verify the source tree, session identities and review permissions.
  Grade each revision with the same independent checks for the requested
  feature and preserved behavior, and keep both sets of findings private.
  Use independent labels of the initial draft and findings before judging
  whether one reviewer is more precise.
- **Work and stops.** Use the first accounting and recovery tasks from
  the existing integration bank and the reporting-bank divisor edit as a
  routine contrast. Run two repetitions on each task. Keep all six matched
  self-review and revision results before deciding whether any target has
  room for the fresh reviewer to improve final correctness. Count each
  draft once. Save and stop on an incomplete attempt, unknown usage or the
  six-million-token ceiling between turns.

## Status

The 25 November design was prepared for separate development approval. Six shared drafts with a
continuing review and a revision, and six fresh reviews with revisions,
require up to 30 session turns and about 4.5 million processed tokens before
stops. The first screen keeps model and effort fixed. A different-model
review would need a separate comparison with an explicitly pinned reviewer.
A person would need to label the saved findings before a precision claim or
participate in a comparison of developer review time and understanding.

```sh
uv run briefbench bench --bench bench/bench-3-codex.json run fresh-code-review --plan
```

The installed-host rehearsal used a local scripted responder to complete
10 turns across two saved drafts and paired revisions. Both review modes
read the same supplied diff and were denied a write. The independent grader
recognized the scripted correction and preserved behavior in both pairs.
The rehearsal and offline workflow tests used zero subscription calls.
Integration task board (local only)

**Prospective correction, 26 November.** The original rehearsal used
`integration-state/1`. The hosted comparison now uses the two corrected
`integration-state/2` tasks and the same divisor change as
[F20](stage-test-and-commit.md#status). This change preceded the first
subscription turn. Drafts and revisions receive the same final
public-interface grades as F20. The writer and reviewers receive the
request, allowed paths and visible check. F20's intermediate plan and
helper requirements are absent from the F22 requests.
The revised estimate is still 30 turns and 4.5 million processed tokens.

**26 November development result.** Four integration drafts and two
routine drafts passed both independent grades before review. All six
continuing reviewers returned empty findings lists, and all six fresh
revisers retained the saved draft tree and passed both grades. The
18 control turns used 945,179 processed tokens and 374.5 turn-seconds.
The source's fresh-session and different-model reviewers both lack
measured correctness headroom on these drafts. Neither treatment ran.
Judging missed defects would need independent draft labels.
Outcomes and costs (local only)

briefbench evidence: none yet for either independent reviewer treatment.
