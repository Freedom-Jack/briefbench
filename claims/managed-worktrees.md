---
id: managed-worktrees
title: Isolate concurrent coding agents in worktrees and review their diffs
source: Andrej Karpathy, Sequoia Ascent 2026 summary, 30 Apr 2026
url: https://karpathy.bearblog.dev/sequoia-ascent-2026/
retrieved: 2026-11-25
kind: workflow
status: candidate
skill_fit: no
experiments: [article-f12-codex]
---

## Claim

Manage fallible coding agents with limited permissions, separate worktrees and
deliberate diff review when several edits are in flight.

## Outside evidence

The author lists these practices as part of agentic engineering. Local
rehearsals exposed overwritten work in a shared checkout and a conflict with
both original patches available in separate worktrees. The new matched
layouts also include a clean reference merge. [Worktree rehearsal](../docs/status/2026-11-24-article-next.md#f12-worktree-rehearsal)

## Fit with the brief skill

The brief preserves permission limits and review requirements supplied by the
requester. The downstream workflow manages checkouts, workers and integration.

## Proposed comparison

Send the same two inventory changes to concurrent workers on the same starter
in each layout. Use a shared disposable checkout for the control and one real
worktree per worker for the treatment. Keep the outer permission policy and
worker settings fixed. Retain the shared combined diff, the separate patches
and the integration conflict state. A real reviewer accepts, resolves or
rejects each captured result. Independent checks cover both behaviors, their
interaction and retained behavior, before and after review where applicable.
The screen measures worktree isolation within a reviewed workflow.

## Status

**26 November development result.** Both shared-checkout controls already passed. [Independent review, measured outcomes and cost](../docs/status/2026-11-26-agent-reviewed-comparisons.md#f12)

**Earlier protocol and preparation**

On 26 November 2026 the four concurrent shared-checkout controls used 265,867
processed tokens. Both the overlapping and disjoint layouts passed all six
checks. One combined patch and its starter are ready for review in each
layout. A real repository reviewer must accept, reject or resolve the two
candidates. If both are accepted without rework, the screen stops at the
control ceiling. The separate-worktree arm has zero worker calls. No paired
effect or skill adoption has been established. [Control results and cost](../docs/status/2026-11-26-worktree-controls.md) · [F12 task board](../bench/board-article-f12.md)
