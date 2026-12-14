# Result · BriefBench validation

- **Order ID:** `briefbench-validation`
- **Status:** partial. The offline scope is complete. Live host acceptance is blocked until the owner makes a login decision. Comparison designs for the newly found advice have not been drafted.
- **Pin:** `codex/briefbench-local-validation` at `22b158eac879eee382766aa2a7d0930f7ecd967e`. It is still the remote branch tip, and the helper prepared it on 14 December 2026 with no modifications.
- **Tested commits:**
  - `22b158eac879eee382766aa2a7d0930f7ecd967e`: the pin, with the first-pass full suites and the 14 December confirmation.
  - `28a28c8676f11cfa74417f66a52cf19c0908b8c1`: the routine fix on top of the pin, with retests and the fixture audit.
  - `8e3b44e4289f175c1fa8c28ca497426bc1f36a74`: the queue record on top of the fix, with targeted tests.
  - The two later commits are on a local branch in a separate working copy and are not pushed.
- **Work reused:** a checkpoint from 13 December, made at the same pin under the earlier private-return version of this order. Its evidence transfers by commit identity. On 14 December the three first-pass failures were reproduced in the prepared copy, and the tool versions were rechecked, instead of rerunning the full 15-minute suites.
- **Bench usage:** 0 model calls and no paid usage. Nothing was published apart from this return. The H and U locks are intact, and the I panel stays closed.

Details: [coverage table](artifacts/coverage.csv) · [findings](artifacts/findings.md).

## Outcome by item

| Item | Status | Evidence |
| --- | --- | --- |
| Offline regression, Python 3.11 and 3.14, at the pin | done: failed (first failure preserved) | Both versions: exit 1, 1,007 passed, **3 failed**, 3 skipped, 10 deselected. The same three tests failed on both, all caused by the materials refactor (`a9f4116`). |
| Confirmation in the prepared pinned copy | done | The same 3 tests fail on both versions with the same causes. The copy was left clean. |
| Routine fix and retest | done (local) | `28a28c8`: 4 files, +3 net code lines (20,579 of 20,625). No assertion weakened and `skills/brief/` untouched. Full suites after the fix: both versions exit 0, **1,010 passed, 0 failed**, 3 skipped, 10 deselected. |
| Compatibility | macOS only | macOS 26 on Apple silicon, CPython 3.11.17 and 3.14.8, uv 0.13.15, git 2.54.0. No Linux or Windows run. |
| Fixture regeneration audit | done | 1 identical. 12 differ only in hashes, as expected. **1 starter drift: project-regressions/1.** 1 never reproducible (support-chat/1). 5 need private data. 6 have no comparable sets. |
| Host checks (zero model turns) | done; **A1 blocked** | Claude Code 2.1.332 and Codex CLI 0.177.4. Restricted mode and the adapter flags are present. The A1 preview shows 8 pending items, 1,440,000 tokens cold and up to 41 role turns. The account preflight stops at "Preview only". |
| Source inventory and duplicate checks | done | 14 originals reread. 60 entries and 4 observations reconciled. 10 dedup groups, 11 route corrections. **No rerun is justified now.** 42 new posted advice items were recorded locally. |
| Comparison designs | partial | The A1 control plans A and B are designed. Per-item designs for the 42 new items need protocols that the primary has to decide. |
| Live runs, Q&A chain, billing boundary, R07 Claude path | not run | These are outside the authority of this order, or blocked (see the gaps below). |

## Failures

All on the pin, Python 3.11 and 3.14 alike, and all fixed in `28a28c8`. The [findings](artifacts/findings.md#1-offline-regression) give the causes and the fix.

1. `tests/test_article_materials.py::test_order_exports_grade_accepted_quantity_and_available_stock_independently`: `git` is still imported from `report_contracts.py` after the refactor moved it.
2. `tests/test_check_briefs.py::test_the_tables_follow_the_generator`: the test read an import that the refactor removed. Only the test is affected.
3. `tests/test_combined_journals.py::test_combined_journals_require_both_repairs_and_freeze_their_keys`: the copied checker needs its JSON and `bank.py`, and neither copier copied them. New integration-state/2 and combined-journals/1 tasks could not be graded.

## Decisions needed (one list)

Reply with the numbers you approve. Nothing runs or is pushed without that approval.

1. **Claude Code login for A1 on this host.** Choose one: (a) change the CLI login on this host so the bench's account preflight passes; (b) use a separate config folder, after the isolation question in decision 4; (c) run A1 on another machine; or (d) stay at preview.
2. **A1 control runs**, only after 1(a), 1(b) or 1(c). Plan A covers item 1: at most 180,000 tokens and 4 role turns. Plan B covers items 2–8: at most 1,260,000 tokens and 37 role turns. The weekly and 5-hour share is unknown. Before the runs, the owner confirms in person the billing conditions in `docs/CLAUDE-HANDOFF.md` and reads `/usage` before and after.
3. **Delivering the routine fix.** Either authorize a push of the local branch with `28a28c8` (fix) and `8e3b44e` (queue record) to a named branch, or re-create the fix from the findings. Product pushes are not authorized under this order.
4. **Primary review items** that touch experiment identity or isolation ([findings, section 5](artifacts/findings.md#5-open-for-the-primary-not-fixed)): the project-regressions/1 tuple drift, the checker dependency hashes that omit the JSON and `bank.py`, changed generator hashes and control reuse, a CI timeout of 15 min against a 14–15 min suite, the `uv_build` pin under uv 0.13, and the read-deny scope for a separate config folder.
5. **Later, conditional.** No treatment runs until A1 shows a genuine miss. There is nothing to approve now.

Owner work outside this order, already recorded in `BACKLOG.md`: the four human P0 case reviews and the Round 2 scoring.

## Gaps

- There is no live evidence. Every result is offline or zero-call.
- Not tested: Linux, Windows, the R07 Claude path (it needs Linux or WSL2 with bubblewrap and socat), a real question-and-answer chain, and the account billing boundary.
- The full suites were not rerun on 14 December, because the commit is the same one tested on 13 December.
- The fixes, the queue record, raw logs, private drafts and the full source review stay local. The 42 new advice items are not reproduced here.
