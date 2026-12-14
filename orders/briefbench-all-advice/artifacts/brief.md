# Brief decisions · briefbench-all-advice

Work order `briefbench-all-advice`. Tested code: `f16c5666678f121b26d9b674d3d5656b8c8bc5ce` for the offline work; f16c566 plus local commit `d66b727` (account check only) for the eight live A1 controls. Skill under review: `brief` 0.2.1 (57 lines, bench hash `b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8`), unchanged.

**Final recommendation for review:** keep `brief` 0.2.1 unchanged. No candidate reached the `confirm` action, so no private draft exists and there is nothing to adopt, combine or release. The shared A1 controls are complete: the ordinary interactive worker resolved all eight tasks at development level, with no unauthorized change, asking factual questions on the three gap cases and handing off with fidelity on the prompt-only and host-switch cases (163,347 tokens). With no genuine miss, N10, N16 and N15 end as control ceilings: no treatment ran and their effect is unresolved, not a gain.

Evidence IDs refer to [coverage.csv](coverage.csv) (intake IDs) and [comparisons.csv](comparisons.csv) (comparison names). "Development" means a small-N screen, not formal evidence.

## How the built-in follow-up was applied

- The article route (`bench article DRAFT --json`, 0 model calls) sorted all 97 drafted candidates. 55 earlier candidates went back to their existing records. 30 new candidates were sent to their own setting, command, workflow or other protocols. 12 new wording or clarification candidates came back as `review source, duplicates, task fit and A1 misses`.
- For each of those 12, `--pick N --plan` returned the state `closed`, with the instruction to plan `bench screen ordinary --worker claude-code` first and to require all eight controls. The Brief action was `defer`. The cold estimate with controls was 2,880,000 tokens: A1 at 1,440,000 plus one treatment at 1,440,000.
- No `confirm` action, private draft or draft fingerprint was produced. None was fabricated, and `SKILL.md` was not edited.
- Settings, native commands and workflows were kept apart from automatic drafting, as the handoff requires.
- After all eight A1 controls ran, the same zero-call `--pick N --plan` for N10, N15 and N16 returned `control ceiling` ("No eligible ordinary miss. Treatment untested."), with the Brief action still `defer`.

## Candidates that could change the brief (wording, clarification, specification)

| Candidate | Condition | Evidence and result | Decision | Gap |
| --- | --- | --- | --- | --- |
| N10 · ask when unsure or missing codebase context | Coding request with missing information or context | Card written. A1 asked factual questions and resolved all 3 gap cases (control ceiling). Treatment not run. | **Keep** brief unchanged (ceiling; effect unresolved) | Bank tasks where the ordinary worker misses a gap |
| N16 · show evidence instead of a bare success claim | Agent reports success | Card written. A1 delivered correctly on all 6 executable cases (control ceiling). Treatment not run. | **Keep** brief unchanged (ceiling; effect unresolved) | Bank tasks with unverified success claims |
| N15 · "be ambitious" | User wants the fuller version | Card written. No under-build in the A1 panel (control ceiling). Treatment not run. | **Keep** brief unchanged (cannot enter the brief in any case, because it widens the goal) | Bank tasks where the ordinary worker under-builds |
| N11 · explain bug fixes in code comments | Agent fixes a bug | Card written. Paired-1 has no bug-fix case. | **Defer** | An explanation check on a bug-fix family |
| N17 · drop "keep going" / "don't be lazy" lines | Inherited lines on current models | Card written. Needs an inherited-line design. | **Defer** | Inherited-line fixtures (shared with F03 and N34) |
| N28 · early-stop paragraph for unattended agents | Fully unattended; the source excludes cases where someone answers | Card written. | **Defer** | The unattended pool is U-locked |
| N31 · mark pasted text as content | Pasted material may contain instructions | Card written. | **Defer** | Bank has no prompt-injection family |
| N32 · name frontend default styles to avoid | UI work lacking a design brief | Card written. | **Defer** | Bank has no frontend family |
| N33 · low effort plus a no-deliberation line | Migrated integrations from thinking-disabled Opus 5 | Card written. O04 saw faster first replies but two correctness losses. | **Defer** | The bench lacks the migration condition |
| N34 · remove reasoning-in-response instructions | Prompts written for thinking-disabled Opus 5 | Card written. | **Defer** | Inherited-prompt fixtures |
| N38 · specific instructions for smaller models | Smaller model; larger models handle ambiguity | Card written. Needs a two-experiment settings × wording design on B04's tasks. | **Defer** | A current repeat; two experiments |
| N39 · soft controls instead of hard token caps | A length or budget limit is needed | Card written. | **Defer** | A hard-cap setting arm; a current repeat |
| F02 · goal and guardrails rather than steps | Agent can choose within real guardrails | goal-rewrite: 10 ties (5 both pass, 5 both fail). Development. | **Keep** (already present) | None |
| F05 · delegation brief | Delegated work | delegation-brief: 3 ties, 1 split. Limited probe. Controls bank is now report-only. | **Keep** (partly present) | None |
| F19 / B01 / F09 · clarify missing decisions | Incomplete feature requests | F19 tie on the written plan. B01 mixed. F09: 12/12 decisions recovered against 0/12 (information supply). | **Keep** (partly present). The A1 worker already asked on every gap case. | None |
| F23 · supply relevant context | Context the worker cannot find | producer-context: control ceiling (2/2). | **Keep** (partly present) | None |
| F24 · conventions through direct instructions or examples | Project conventions | inline-worked-example: 3 ties, 1 split. Native rule path is open. | **Keep**; the native rule goes to its own protocol | Native-project-rule protocol |
| R01 · ask for the outcome | The user knows the outcome | failing-files: mixed (changed the deliverable). | **Keep** (partly present) | None |
| R07 · unreasonable goals | Stretch targets | 12 Dec pressure screen: 0 wins, 0 losses, 6 joint passes. Development. | **Keep** (not added) | Public ledger row is stale |
| X01 · expert persona | Support chats | support-role: control 1/6, treatment 4/6. Unclear. Bank is now report-only. | **Keep** (not added; outside evidence negative) | None |
| O03, O04, L01 · chat system-prompt wording | Opus 5.5 chats | Unclear direction (O04 had two correctness losses). | **Keep** (not added) | None |
| E01–E04 · tips and threats, "think step by step", format preference, yelling | Common advice | No queue entry yet. Outside evidence reports no reliable effect. | **Defer** | Verify the originals; register them or record an exclusion |

## Settings and command notes (outside the brief block)

| Candidate | Evidence | Decision |
| --- | --- | --- |
| B04 · smaller model for routine coding | smaller-worker: development gain (faster on the tested routine tasks; quality equal at 16/16 and 8/8) | **Defer.** Confirmation and replication need their own authorization. No note is added yet. |
| B03 · raise effort for easily missed cases | high-effort: costlier at equal quality | **Keep** (no note) |
| B05, D01, P01, H01, B06, O02, H03 | Limited probes or verified activation; D01 and P01 need a model-era revisit | **Keep** (no note) |
| B02, D02, I02, M01, N01, N24, N26, N30 | Blocked on unmetered usage or a missing qualified failure | **Defer** |
| N09, N12, N42 (settings); N21, N25, N40 (commands) | Cards written. Settings need frozen arms. Commands need argument, recommendation and activation evidence. | **Defer** |
| N02 / N27 scheduled commands | Days of unattended runs; explicit approval needed | **Defer** |

## Combined comparison

Not run. No candidate qualified for confirmation, so there is nothing to combine.

## What would change this recommendation

1. The shared bank gains tasks, through the bank update procedure, on which the ordinary worker genuinely misses: an unasked gap (N10), an unverified success claim (N16) or an under-build (N15). On the current eight there is no such miss.
2. The matching treatment flags a gain under the frozen pair rule: at least 2 net gains on applicable cases and no loss anywhere.
3. The original run then produces `confirm`, a private draft and its fingerprint, and fresh-task confirmation and review follow under their own authorization.
