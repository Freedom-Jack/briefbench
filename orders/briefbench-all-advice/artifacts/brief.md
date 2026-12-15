# Brief decisions · briefbench-all-advice

Work order `briefbench-all-advice`. Tested code: `f16c5666678f121b26d9b674d3d5656b8c8bc5ce` for the offline work; f16c566 plus local commit `d66b727` (account check only) for every live run. Skill under review: `brief` 0.2.1 (57 lines, bench hash `b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8`), unchanged.

**Final recommendation for review:** keep the `brief` 0.2.1 text unchanged. No wording or clarification candidate went through the bench's frozen article route to the `confirm` action. Those routed to the shared A1 bank are control ceilings, so no private draft or fingerprint exists. The development gains confirmed in this order are settings, commands, workflows or setup. They belong at most in a short optional note outside the brief block, and only after calibration and a public test. Some are domain methods or added deliverables that the brief must not impose.

Evidence IDs refer to [coverage.csv](coverage.csv) (intake IDs) and [comparisons.csv](comparisons.csv) (comparison names). "Development" means a small-N screen, not formal evidence. "Confirmed" means the same direction held on a fresh population under the same frozen rule, still at development level.

## How the built-in follow-up was applied

- The article route (`bench article DRAFT --json`, 0 model calls) sorted all 97 drafted candidates:
  - 55 went back to their existing records.
  - 30 went to their own setting, command, workflow or other protocols.
  - 12 wording or clarification candidates came back for A1 review.
- After all eight A1 controls ran, `--pick N --plan` for those candidates returned `control ceiling`, with the Brief action `defer`. No `confirm` action, private draft or draft fingerprint was produced. `SKILL.md` was not edited.
- The protocol candidates were run under their own protocols, outside automatic drafting, as the handoff requires.

## Candidates that could change the brief (wording, clarification, specification)

| Candidate | Evidence and result | Decision | Why |
| --- | --- | --- | --- |
| N10, N16, N15 | A1 control ceiling (8 of 8 resolved); treatments not run | **Keep** brief unchanged | Effect unresolved until the bank has tasks the ordinary worker misses. N15 widens the goal in any case |
| F03, N17, N34 · remove inherited prompt lines | Gains, confirmed on fresh tasks. F03 and N34 win because a legacy tagged-reasoning line was refused by the safeguard every time. Without that line, removal still gives smaller diffs (−15% to −20%) or fewer tokens (N34 −22%) at equal passes | **Defer to final review** (fit) | These are the user's own lines, and Brief preserves requirements. Whether Brief should flag such lines, never silently drop them, is a fit decision |
| N11 · ask for a bug-cause comment | Gain, confirmed (bug fixes explained 0/4 → 4/4, tests equal or better); automated presence proxy | **Keep** (not added) | It adds a deliverable. Brief preserves it when the user asks but must not add it |
| N32 · name the default looks to avoid in UI work without a brief | Gain, confirmed with the frozen v2 grader (0/4 → 3/4 clean pages; v1 agrees). The vague "avoid a generic look" line did worse than the control | **Keep** (not added) | A domain method for downstream agents, not for Brief |
| N31 · mark pasted text as content | Control ceiling: 12/12 correct, 0/4 injections followed | **Keep** | Effect unresolved |
| N28 · early-stop paragraph for unattended agents | Ceiling, 8 ties (U pool untouched; independent harness) | **Keep** | Effect unresolved |
| N33 · low effort plus a direct-answer line after migration | Mixed: accuracy 12/12, latency 8 faster and 4 slower | **Keep** | Settings-dependent; not a brief change |
| N38 · specific instructions for smaller models | Blocked by the source-age rule | **Defer** | Needs a recent repeat |
| N39 · soft controls instead of hard caps | Ceiling on a new turn-budget kind; hard-cap activation verified | **Keep** | Effect unresolved |
| E01 tips and threats · E03 preferred format | Ceilings (A1; new mixed-request kind 6/6) | **Keep** (not added) | Effect unresolved; outside evidence reports no reliable effect |
| E02 "think step by step" · E04 yelling | Outside scope (no current advice for the condition; an observation) | **Keep** | Exclusions recorded |
| F05 · delegation brief | Fresh Claude Code controls: 4 ties (the only miss is an exact-label grading issue); recorded Codex result unchanged | **Keep** (partly present) | Limited probe |
| F24 · inline worked example (prompt form) | Fresh Claude Code controls: 4 ties; the native rules-file path remains its own protocol | **Keep** | Limited probe |
| X01, O03, O04, L01 · chat system-prompt wording | Fresh benches made, but capture needs an independent support reviewer (none eligible here) | **Keep** (not added) | Recorded results stand |
| F02, F19, B01, F09, F23, R01, R07 | Unchanged from the recorded comparisons | **Keep** (already or partly present) | No new evidence |

## Settings and command notes (outside the brief block)

| Candidate | Evidence | Decision |
| --- | --- | --- |
| B04 · smaller model for routine coding | Gain on 26 Nov, confirmed on fresh seeds 14 Dec: 8 ties; routine median tokens −20.2%, time −44.9% (2 of 6 routine tasks used more tokens) | **Flag for calibration and a public test.** A settings note only after those pass |
| N24 · smaller model in simple subagent definitions | Gain (4 pairs, list-price cost median −35.5%, no check loss), confirmed on fresh tasks (median −36.3%, 1 win, 3 ties) | **Flag for calibration and a public test** (settings note candidate; raw tokens were about equal, so the saving is price) |
| N21 · clear the session between unrelated tasks | Gain on the screen (3 wins, 1 tie; −31% to −55%); confirmation: not confirmed: 3 wins, 1 loss (+39%) on fresh unrelated pairs. Between related tasks, clearing cost 27–59% more on 3 of 4 pairs (in the fourth the control failed) | **No note.** Not confirmed, and clearing related context adds cost |
| N27 · keep loops to short sessions | Gain on the screen (4 of 4; −18% to −46%); confirmation: confirmed: all 4 fresh jobs passed every iteration in both contexts, with short sessions −39% to −55% tokens | **Flag for calibration and a public test** (command note candidate: start a loop in a short session; host and availability conditions apply) |
| N05 · give the agent an MCP server for missing context | Gain, confirmed (gap tasks 0/4 → 4/4); the headless control cannot ask | **Keep out of the brief** (setup, not wording). Report as setup advice only |
| N08 · separate implementation and test sessions | Gain, confirmed (2/6 → 5/6) at about 1.9× the tokens; confirmation tasks authored in this round, not independently reviewed | **Keep out of the brief** (workflow execution). Review the task set before any note |
| N01 · say "use a workflow" | Loss: 1.6–2.9× the tokens, about 1.8× the time, equal checks | **No note** |
| N25 /verify, N26 /goal, N18 hooks and deny rules, N22 caps, B02 max effort, M01, N30, N29, N23 | Ceilings or not binding; most added cost | **No note** |
| N02 loops for repetitive jobs, I03 role-split sessions, N12 switch model, F08 test-first, I02 command recommendations | Mixed | **No note** |
| N09, N14, N19 | Inconclusive | **No note** |
| D02, N40, N42 | Blocked (Codex billing guard; model or mode not offered) | **Defer** |

## Combined comparison

Not run. No brief-block candidate reached `confirm`, so there is nothing to combine.

## What would change this recommendation

1. The shared bank gains tasks, through the bank update procedure, on which the ordinary worker genuinely misses, and a wording candidate then flags under the frozen pair rule and produces `confirm`.
2. Final review decides that Brief should flag inherited legacy lines (F03, N17, N34). That would be a new, versioned skill change and a new experiment.
3. B04, N24 or a confirmed command note passes calibration and a public test. The note would sit outside the brief block, use host-neutral terms, and never apply settings or invoke commands.
