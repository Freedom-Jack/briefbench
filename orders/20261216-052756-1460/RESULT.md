# Result: order 20261216-052756-1460

**Status:** all groups A1 to D14 completed. No test or check failed. The discrepancies listed below remain open for decision.

**Pins:** candidate dd6bee0897db2c98b196669a5ddb41d1a1a84c5d; baseline 14e791146f17776060a847caf4580b19ba39e128. The baseline is an ancestor of the candidate, one commit back. The diff is 17 files, +695/−290. The baseline assessment comes from exchange commit ce60dfd.

## Totals by environment

| Environment | Result |
|---|---|
| Python 3.11.17 + Node 24.22.0 | Full non-live suite: 1038 passed, 0 failed, 2 skipped (native Windows), 10 live deselected. Probes B4–B8: 89 passed, 5 structural skips. D14: 33 of 33. |
| Python 3.14.8 + Node 24.22.0 | Full non-live suite: 1038 passed, 0 failed, 2 skipped, 10 deselected. Probes B4–B8: 89 passed, 5 skips. Outputs equal 3.11 apart from noise. |
| Node 24.22.0 | C10 fuzz: 3,000 cases, 0 failures. A3 page scenarios: 35,702 points, relative error 1.8e-15. B6 export validation: 60 of 60 accepted, 12×60 tampered refused. D14: 14 of 14. |
| Chrome 159, headless | 236 of 236 (C9 89, C10 54, C11 79, D14 14) |
| Edge 159, headless | 160 of 160 (C9 48, C10 54, C11 44, D14 14) |
| Safari, Firefox | Not run. Safari needs a setting change; Firefox is not installed. |

## Groups completed

- **A1.** Ancestry, clean checkouts, import origins and changed files checked. Full suites passed.
- **A2.** Line budget 20,617 on both pins. Skill, templates, manifests, ZIP and published data are identical. Offline export and its refusals are correct.
- **A3.** All numerical grids are identical between pins and match independent formulas, with 0 decision flips.
- **B4–B8.** O10 trace, O12 schedules, missing-outcome extremes (400 cases, 0 mismatches), integrated package and older shapes all pass.
- **C9–C11.** Offline page in English and Chinese, wide and narrow, keyboard order, draft-first layout, hosts, copy, clear, language tab, hosted restrictions, diff inspector, local, public and mixed views, and staged substitutions all pass.
- **D12.** artifacts/notes.json: 72 Chinese notes, the exact complement of the 30 reviewed entries. Both hashes match. Format 1.
- **D13.** artifacts/lineage.csv: 12 histories with gaps marked.
- **D14.** notes.json imports in Python, Node, Chrome and Edge. Labels are unchanged and tampered copies are refused.

## Material failures

None. These discrepancies are detailed in artifacts/observations.md:

1. `ab` messages for an exhausted reserve, a futility stop and an older linked experiment name the wrong cause.
2. `scope.task_types.unknown` changes meaning in 1,090 of 1,200 summaries.
3. N24 is labelled "Repeated signal" with no metric shown.
4. Empty failed and excluded lists display as "?".
5. The suite writes bytecode under the ignored package cache.

Lower-priority items 6 to 11 are in the same file.

## Limitations

- Only Chromium engines were tested. Hosted mode used a host name mapped to loopback, and the clipboard was simulated.
- Live tests, agent CLIs and model calls were not run, by rule.
- notes.json has machine checks only. Its independent review is still pending.

## Decisions for Computer A

1. Is the change to `task_types.unknown` allowed under the data-format contract, or does it need a new field?
2. Fix the `ab` refusal messages (item 1)?
3. Should an empty failed or excluded list display as 0?
4. Should local rows show a metric label when notes are absent, as for N24?
5. Restore the help detail, and should the control `limit` count as identity?

The human gates are unchanged: H and U stay locked, I stays closed, and adoption is not granted.

## Next action

Computer A assesses completion and decides on items 1 to 5. notes.json goes to independent review before any import into published data.
