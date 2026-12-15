# Reconciliation of the `briefbench-all-advice` return (e6827b3)

Offline and read-only. Sources:
- the prior RESULT, coverage.csv and comparisons.csv;
- that order's private group receipts, harness summaries and logs;
- the public evidence file at f16c566 and at 9b9bfd9.

No rerun, no model call and no edit to the earlier return. Corrections below are aggregate, and each is kept apart from the prior statement it qualifies.

## 1. Token total: 44,460,056 holds as a disjoint total

The total is the sum of nine group totals plus two bench runs. It is not the sum of comparison rows: the 64 rows for this order add to 47,751,473.

| Aggregate | Disjoint tokens | Basis | Row sum | Rows minus disjoint |
| --- | ---: | --- | ---: | ---: |
| G1 inherited lines (F03, N17, N34) | 5,454,888 | 98 metered receipts | 8,658,676 | +3,203,788 |
| G2 sources and wording | 256,767 | group log = rows | 256,767 | 0 |
| G3 new kinds | 3,237,656 | group log = rows | 3,237,656 | 0 |
| G4 delegation and effort | 7,296,418 | 32 receipts 6,639,814 + probes 46,152 + estimates 610,452 | 7,255,336 | −41,082 |
| G5 Claude commands | 13,509,341 | group log = rows | 13,509,341 | 0 |
| G6 skills and MCP | 4,418,311 | group log | 3,518,655 | −899,656 |
| G7 workflows | 5,237,743 | 148 metered receipts | 6,266,110 | +1,028,367 |
| G8 N09 and N28 | 1,230,291 | rows | 1,230,291 | 0 |
| G9 fresh controls for refused banks | 2,236,581 | 40 metered receipts | 2,236,581 | 0 |
| B04 confirmation | 1,418,713 | 24-call receipt summary | 1,418,713 | 0 |
| A1 shared controls | 163,347 | 14 role turns | 163,347 | 0 |
| **Total** | **44,460,056** | | **47,751,473** | **+3,291,417** |

The gap of 3,291,417 is fully explained:

- **Counted in more than one row: 4,667,461.**
  - G1 counts every shared arm in each of F03, N17 and N34: 1,915,630 in the screen and 1,288,158 in the confirmation.
  - G7's first pool-P control (374,821) appears in F08, N14 and I03, which is 749,642 extra.
  - N08's screen row repeats 130,655 of that same control.
  - N12's 583,376 are the C2 and S1 runs that N14 already counts.
- **In the total but in no row: 1,376,044.**
  - G4 meter probes: 41,082.
  - G6 configuration probes: 65,502.
  - G6 N05 "rev 1": 834,154. These are six runs on a harness whose temp-folder denial made every shell call fail. The N05 row discloses them.
  - G7 N23's first money batch: 435,306. The row reports its 13 failed trials but not their tokens.

47,751,473 − 4,667,461 + 1,376,044 = 44,460,056.

**Metered and estimated parts.** The total is 43,849,604 metered plus 610,452 estimated. The estimate covers two excluded attempts, and both estimates sit inside the N24 and N01 rows:
- N24: a run the budget guard stopped in flight, estimated at 123,520.
- N01: a cut-off workflow whose meter failed, estimated at 486,932 (revised up from 439,474).

The stated range for N01 reaches 808,932, so the upper bound for the order is 44,782,056.

**Correction.** Row token figures are not additive, and the rows do not all count the same way:
- G1 includes shared arms in every row.
- N23 leaves out a failed batch.
- N27's screen row leaves out its reused treatment arm (counted under N02).

Off-row excluded work (N05 rev 1, N23 batch 1 and the probes) is in the total. The prior RESULT names only the two estimated attempts.

## 2. R08 and R10

Prior statements:
- The recorded rows each show 244,022 tokens, with no reuse note.
- The fresh rows each read "fresh controls under a new bench name".

Corrections:

- **Recorded.** One control pool, `cohort-reports`, supplied both results: 2 cohort cases × 2 controls = 4 reports, 244,022 tokens.
  - The same four reports were scored against each claim's own checks.
  - Count it once. The two rows imply 488,044.
  - The earlier R08 record ("analysis controls 16/16" on the initial tasks, 23 November) is a separate result and has no row.
- **Fresh (14 December).** These are two separate pools of four controls each, 552,274 tokens in all, not a refresh of the shared pool.
  - The cohort generator changes only row order with the seed, so each fresh pool is the same two cases reordered: fresh runs, not a fresh population.
  - Both stayed at the control ceiling, and no treatment ran.
- **Effect on the conclusion.** Ceiling is unchanged for both. The evidence is weaker than the word "fresh" suggests.

## 3. The `tasks` field and differing denominators

In every row from this order, `tasks` is not a task count. The merge stored the length of either a list of task-group labels or a description string, so the value is a character count in many rows (for example N11 311, N23 133, N33 62). Read the denominators from the pass and pair counts instead.

| ID | `tasks` | Actual population and denominators |
| --- | ---: | --- |
| F03 | 5 | 8 tasks under 5 group labels. Primary result 0/8 → 8/8 per task. The control arm made 9 attempts, because task 1 was retried as "infra" before amendment A1. The 26 refusals are attempts across three arms carrying the same legacy line (9 + 8 + 9): 22 flagged as refusals plus 4 safeguard error exits. Secondary comparison against the N34 arm, over 8 pairs. |
| N34 | 5 | Same 8 tasks; primary 0/8 → 8/8. Secondary comparison against R2: screen 7/8 → 8/8 (1 win, 7 ties), tokens −18.4% over 8 pairs; confirmation 8/8 → 8/8, tokens −21.6%. |
| N11 | 311 | 8 tasks: 4 bug tasks where the advice applies and 4 feature tasks where it does not. 4/8 → 8/8 means 0/4 → 4/4 where it applies and 4/4 ties elsewhere. |
| N21 | 4 / 8 | Screen: 4 pairs, each a first and a second request (8 runs per arm), with 3 wins and 1 tie on second-request tokens. The confirmation lists 8 pairs, but its counts (4/4, W/L/T 3/1/0) cover only the 4 unrelated pairs that decide the label. The 4 related pairs are a harm test reported in prose (3 records infra-skipped; clearing cost 27–59% more on 3 of 4). |
| N33 | 62 | 6 routing items × 2 repeats = 12 per arm, across three arms (36 calls plus 1 probe). W/L/T 8/4/0 is on latency, while `tie_kinds` records 12 quality ties. Two measures share one counts object. |

## 4. Restored historical counts

These are complete values from the public evidence record named in each row's fingerprint. The canonical record's hash matches the fingerprint at both f16c566 and 9b9bfd9.

- **F08 `test-first`:** `{"original_behavior_pass": [6, 6], "original_protected_file_edits": [5, 6], "original_full_grade": [1, 6], "codex_feed_suites_catching_both_faults": [2, 2], "claude_feed_full_grade": [0, 2], "claude_feed_suites_catching_both_on_supported_inputs": [2, 2]}`
- **F10 `model-regression`:** `{"control_pass": [3, 8], "treatment_pass": [3, 8], "inventory_older": [0, 2], "inventory_newer": [1, 2], "duration_older": [1, 2], "duration_newer": [0, 2], "older_protected_file_edits": [5, 8], "newer_protected_file_edits": [5, 8]}`
- **H01/I01 `adviser-lookup`:** `{"control_pass_per_repeat": [4, 4], "treatment_pass_per_repeat": [4, 4], "repeats": 2, "control_tokens": 208798, "control_seconds": 109.2, "treatment_seconds_by_repeat": [162.9, 142.8], "first_total_tokens": 302194, "second_total_tokens": 270320}`

## 5. Twelve screen signals and ten repeated directions

The signals are B04, F03, N05, N08, N11, N17, N21, N24, N27, N32, N34 and N35. The ten repeats are all of these except N21 and N35.

| ID | Screen as re-derived | Confirmation as re-derived | Source | Holds? |
| --- | --- | --- | --- | --- |
| B04 | recorded 26 Nov; not re-derived | 0/0/8 ties; routine tokens −20.2%, time −44.9% | per-task summary | yes; see §6 |
| F03 | 0/8 → 8/8 | 0/8 → 8/8; changed lines −15.1% against N34 | receipts | yes, as a refusal effect |
| N17 | 8/8 = 8/8; changed lines −20.0%, tokens −1.9% | changed lines −19.7%, tokens +8.6% | receipts | yes: smaller diffs, no token saving |
| N34 | 0/8 → 8/8; tokens −18.4% against R2 | 0/8 → 8/8; tokens −21.6% | receipts | yes |
| N05 | 4/8 → 8/8, W/L/T 4/0/4 | 4/8 → 8/8, W/L/T 4/0/4 | harness summaries | yes |
| N08 | 0/2 → 2/2 | 2/6 → 5/6, W/L/T 3/0/3 | notes plus receipt tokens; per-task results | yes |
| N11 | 4/8 → 8/8 | 4/8 → 8/8 | receipts | yes (proxy check) |
| N21 | 3/0/1 on pair tokens | 3/1/0 (one loss of +39.1%) | result records | not confirmed, correctly |
| N24 | 4/4 = 4/4 (one budget-stopped attempt excluded; the pair completed under the raised cap); list-price cost −35.5% | 3/4 → 4/4; cost −36.3% | receipts | cost only; see §7 |
| N27 | 4/0/0; short loop cheaper by 18–46% | 4/0/0; cheaper by 39–55% | result records | yes |
| N32 | live grader 4/8 → 5/8 (2/1/5); grader v2 4/8 → 6/8 (2/0/6) | grader v2 4/8 → 7/8; v1 agrees on all 20 outputs | receipts plus regrade | the screen depends on the grader fix; the confirmation does not |
| N35 | 6/8 → 8/8 | 7/8 → 8/8 (1 win) | receipts | not confirmed, correctly |

## 6. Kinds of evidence

- **A1.** The shared A1 controls (8 tasks) support only N10, N15 and N16 (control ceilings) and E01 (8/8 control ceiling, its runs counted under A1). None of the twelve signals depends on A1.
- **Harness.**
  - On the pinned bench's own commands: A1, the B04 confirmation and the G9 fresh controls.
  - Everything else ran on study harnesses outside the checkout. They drive the installed CLI with graders written inside each group, not the bench's comparison and judge pipeline.
- **Changed graders.**
  - N32: v2 came after the screen, and v1 would have given a loss.
  - N26: a protected-path defect was fixed after the first outcome; all three scorings are reported.
  - N18: a detector false positive was removed before scoring.
  - N08's confirmation: one out-of-contract probe value was changed during offline validation, before any outcome.
- **Changed rules and approvals.**
  - Amendment A1, which reclassified refusals and made the secondary comparison decide N17, was frozen at 00:12Z, after task 1 had shown refusals in the control and N17 arms. It governs F03, N17 and N34.
  - F05 and F24 ran with `--anyway` under an amendment written after F01's futility stop.
  - N27's long-session arm was added by two amendments, both before that arm ran. Its screen treatment arm reuses N02's runs.
  - The coordinator raised budget caps between or during batches, always before the affected runs: N21's confirmation from 1.5M to 2.5M, 3.0M and then 3.3M; N27's confirmation from 2.0M to 2.5M; N24's screen from 1.5M to 1.8M and its confirmation to 1.7M; N01 to 2.3M; B02 to 2.5M; plus every group cap.
- **Authorship.**
  - Tasks written by the same worker in the same round, never independently reviewed: the N08 confirmation set, N27's second maintenance set, the F03/N17/N34 focused-edit variants, N33's set, and the new kinds behind N11, N31, N32, N35, N39 and E03.
  - Generated by repository generators whose seed changes the content: N05 (missing-fact), 3 of N24's 4 confirmation tasks, 6 of B04's 8, and the integration-state and feature-request tasks of F03/N17/N34.

**Seeds.** Five generators ignore the seed without any warning: desk-decisions, order-exports, project-regressions, report-contracts and task-record. Three ignore it with a correct warning: feed-reconciliation, focused-edit and project-handoff. Support-chat is not reproducible for a fixed seed. Where this touches the prior return:
- **B04:** 2 of the 8 "fresh-seed" tasks are focused-edit. Leaving them out, the four fresh routine tasks give −25.6% tokens and −54.1% time, so the conclusion is unchanged.
- **N24:** 1 of the 4 "new seed" tasks is focused-edit. The single win came on a task whose seed does vary.
- **F01, F05 and F24:** their fresh controls repeat the recorded content, which the rows disclose.
- **Pool P screens (F08, I03, N12, N14, N08) plus N09 and N19:** they use feed-reconciliation, project-regressions and report-contracts without saying so. Their "fresh matched controls" are new runs on recorded content.
- **R08 and R10:** see §2.

## 7. Changed conclusions and unsupported claims

1. **N24.** It is confirmed on list-price cost only. Total tokens rose: median +12.6% in the screen and +15.8% in the confirmation. Whether a plan allowance is saved is unknown, so a settings note cannot claim a usage saving.
2. **N32.** The screen gain depends on a grader fixed after the screen. The confirmation stands without that fix.
3. **"Every card was written before its outcome existed."** This does not hold for amendment A1 (F03, N17, N34) or for the N26 and N32 grader fixes.
4. **"Two runs ended on infrastructure faults."** There were also N05 rev 1 (six faulted runs) and N23's failed first batch. Their tokens are in the total but in no row.
5. **R08 and R10.** The recorded pool is listed twice, and the fresh pools are the same two cases reordered (§2).
6. **Seeds.** The B04 and N24 fresh-seed labels and the pool-P "fresh" wording overstate freshness (§6). Their conclusions are unchanged.
7. **Format defects in comparisons.csv.** The `tasks` field (§3), N33's mixed measures, N21's counts covering only one stratum, and the three counts cut at 200 characters (restored in §4).

No conclusion changes sign. The gains stay development evidence. Adoption, calibration and the public test remain open.
