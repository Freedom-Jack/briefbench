# Observations: order 20261216-052756-1460

Candidate dd6bee0897db2c98b196669a5ddb41d1a1a84c5d against baseline 14e791146f17776060a847caf4580b19ba39e128. All evidence comes from synthetic studies, stand-in executables, the approved aggregate return files and offline Chromium pages. There were no test failures. The items below are discrepancies, in priority order. The numbers in verification.csv refer to these items.

## 1. `ab` refusal text names the wrong cause (B5, B8)

- **Exhausted reserve.** In a linked fixed:41 study, a group's reserve was used up and the next frozen task was then sent to `ab --task`. `ab` exits 2 with "Use the next frozen task in order. A matching reserve requires two failed attempts." `run_tasks` says "Check frozen order and remaining reserves for each group." Its "No matching reserve remains" branch was not reached in this setup.
- **Futility stop.** After the halfway look stops a study for futility, `ab` exits 2 with the same reserve-order text. `run_tasks` exits 0 and correctly says "The halfway look stopped the test."
- **Older linked experiment.** For a linked experiment frozen before case strata existed, `score` holds with "missing, repeated or unplanned task content". `ab` exits 3 with "Task content differs from the frozen case. Restore its original starter and files." The files are unchanged. Export exits 0.
- **Bound.** Every case is refused, so nothing unsafe happens. Only the message misleads. The behavior is the same on Python 3.11.17 and 3.14.8.

## 2. `summary.scope.task_types.unknown` changes meaning (A3)

- **What changed.** We ran 1,200 seeded studies through `summary` and the report. The only differing summary path is `scope.task_types.unknown`. The baseline reports 0 in every case. The candidate reports a different value in 1,090 cases.
- **What did not change.** Every report number is equal. 909 Verdict lines are worded differently, with the same figures.
- **Why it matters.** docs/data-formats.md allows new fields but forbids reinterpreting existing ones. This is either a fix to a field that was always zero or a reinterpretation. Computer A should decide which.

## 3. N24 shows "Repeated signal" with no measure named (C11)

- **Local view.** N24 has two separate rows. The screen row is 0 wins, 0 losses and 4 ties, with 1 excluded. The follow-up row is 1, 0 and 3. The entry is labelled "Repeated signal". The metric field stays empty unless review notes are loaded.
- **Why it matters.** The lineage records list-price cost as N24's endpoint (lineage.csv). A reader could take the label as a repeated pass-rate signal.

## 4. Empty failed and excluded lists are shown as unknown (C11)

- **Behavior.** The page shows "0 / 0" for recorded zeros and "? / ?" for absent fields. N11, N31, N32 and N35 record empty lists, and these also show "? / ?". This happens because `count()` treats anything that is not a non-negative integer as unknown.
- **Assessment.** This is conservative, not wrong. Computer A should decide whether an empty list means zero.

## 5. The suite writes bytecode into the checkout (A1)

- **Behavior.** Each full suite ran with bytecode writes disabled and a cache prefix outside the checkout. Even so, 14 `.pyc` files appeared in the ignored `src/briefbench/__pycache__`: 7 modules for each Python version. Their timestamps match the two suite runs.
- **Likely cause, not confirmed.** A child process is started with the `grader_env` allowlist, which does not pass those variables on.
- **Impact.** The tracked tree was unchanged. The files were removed after the run.

## 6. Two-step continue wording miscounts (A3; pre-existing)

- With b13 a7 b8, the result is continue, with 21 wins over 28 decided trials. The page words this as "21 of the first 20".
- Both pins behave the same.

## 7. A control manifest `limit` change is tolerated (B4)

- Changing `limit` in a control manifest returns "confirm". Changing an identity key is refused.
- Computer A should confirm that `limit` is meant to be outside the identity.

## 8. Page export validation checks consistency only (B6)

- **Counts.** The page accepted 60 of 60 valid exports. It refused all 60 copies of each of 12 tampering kinds.
- **Gap.** The page does not recompute p or the lower bound from the counts. An edit to p or the lower bound that stays self-consistent is accepted.

## 9. Without Intl.Segmenter the inspector shows a lone modifier (C10)

- **Behavior.** In a skin-tone change, the inspector displays the modifier on its own instead of the whole emoji.
- **Not affected.** Offsets, round trips and copy stay exact: 3,000 seeded Node cases plus 94 page cases per browser.

## 10. Help text lost detail (A2)

- `init --a` no longer names the folder and file arguments.
- `--scoring` no longer says that blind pick breaks check ties, or that check alone needs an answer key.
- `--interview` and `--stage` are shortened.
- Options and defaults are unchanged.

## 11. Python 3.11 and 3.14 outputs differ in noise only (B4 to B8)

- They differ only in run identifiers, temporary paths and final float digits, about 1e-15.
- No action, label or count differs.

## Bounds and gaps

- **Engines.** Only Chromium was tested: Chrome 159 and Edge 159, headless. Safari was blocked, because automation needs a setting change that this order forbids. Firefox is not installed.
- **Not run by rule.** The 10 live tests, real agent CLIs and model calls were not run.
- **Reused, not rerun.** The baseline suites, D2, O5 and O6 come from exchange commit ce60dfd.
- **Simulated hosting and clipboard.** Hosted mode was tested on a test host name mapped to loopback. The clipboard was simulated.
- **Not exercised.** The two-step rule and unlinked studies are not checked by the missing-outcome sensitivity check, by design.
- **notes.json is a draft awaiting independent review.**
  - Machine checks only: complement, hashes, field lengths, safe text and no repeated sentences.
  - Label mix: Ceiling 19, Inconclusive 26, Outside scope 16, Mixed 5, Blocked 4, Loss 1, Duplicate 1.
  - No note infers an effect from a ceiling, diff size, list price, single run or proxy check.
- **lineage.csv columns.**
  - `shared_controls`: control runs reused across stages or with other entries.
  - `predeclared`: rule and endpoint fixed before outcomes, in both stages.
  - `blind_grade`: grader blind to the arm and frozen before outcomes.
- **lineage.csv gaps.**
  - Overlap is unknown for 9 of 12 entries, because zero is not inferred from different IDs.
  - B04 is a historical summary, not task-level evidence.
  - The file gives no admission decision and no combined score.
