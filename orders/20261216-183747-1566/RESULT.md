# Result · order 20261216-183747-1566

BriefBench · Repair daily selection and preview issues, verify the complete handoff.

**Status: complete, with one conflict that needs a decision before integration.**

- R1, R3, M1, M3 and M5 are fixed in one patch, and section B was verified independently offline. There were zero live calls.
- The full suite shows one existing test that conflicts with R1's ordered scope. It is in tests/test_score.py, outside the permitted paths, so the patch does not change it.
- A small companion change that keeps the check strict was verified in a scratch copy. It is in handoff.md section 7.

## Pins

- Source 3e79e87287cf3c333e175206b1af7a18062a2cc8; baseline 47b7ca0a682567e52fd48f3752bc4ad032f4ba42.
- The baseline is an ancestor of the source, 3 commits apart.
- Both pins were checked out clean in disposable copies.

## Patch

- `artifacts/fixes.patch`, SHA-256 `404f207b4f1d12365b0218333b767190d82f0204fbeb7e0a25f18be57420637e`.
- Unified Git diff against the source pin with full blob indexes. UTF-8, LF only.
- 9 files, 262 insertions, 41 deletions.
- It applies with `git apply --check` on a clean export of the source, and the result is byte-identical to the tested copy.

Exact changed files:

- docs/bench.md
- docs/paired-screen.md
- scripts/bench.py
- scripts/screen.py
- src/briefbench/interactive.py
- src/briefbench/treatments.py
- tests/test_article_exchange.py
- tests/test_daily_handoff.py (new)
- tests/test_interactive.py

Python line budget: 20,615 before, 20,623 after, budget 20,625. The budget and all checks are unchanged. The skill, registry, task data, prompts, rule, enrollment, costs, site, UI, CI and environment are untouched.

## What changed

| Fix | Behaviour now |
|---|---|
| R1 | An ordinary, unlinked `.DS_Store` at package root or in `agents/` is ignored and never copied. Links, directories and every other unexpected entry are still rejected. The digest, interface bytes and line limit are unchanged. |
| R3 | An incompatible frozen pool is still refused (exit 3, no calls, records unchanged). The refusal now names the differing fields, or says the records or manifest are missing or damaged. It gives the cold estimate for the requested arms and names `--pool` as a separately approved study. The same applies on execution. |
| M1 | The preview name is `daily-` plus the first 12 hex digits of the frozen candidate, so it differs for each increment. |
| M3 | A new manifest with `daily: null` gets one line: the daily pair was not frozen, and only the research pair is available. Legacy manifests stay silent. Exports are unchanged. |
| M5 | A failed arm reads `questions N attempted, answered M`, with `answered unknown` on legacy rows. Records, metering and the cap are unchanged. |

## Totals

- **Targeted tests.** The new and changed tests gave 10 failed and 2 passed before the patch, and all passed after it. The touched and related files gave 176 passed.
- **Full offline suite.** Python 3.11.17: 1,052 passed, 2 failed, 2 skipped, 10 deselected (920 s). Python 3.14.8: the same counts (978 s).
  - Both failures are the review-copy conflict below. The skips are Windows-only tests; the deselected tests are live tests.
  - The reused 47b7ca0 baseline suite had 1,044 passed.
- **Probes.** 6 new probe groups passed. Of the earlier 23 probe functions, 22 passed and 1 was not run (see Limits).
- **verification.csv.** 82 rows: 71 pass, 7 observed (inherited or impact-only), 1 not run, 3 fail. The 3 fails are the two suite rows and the conflict row, all the same cause.

## Observed regressions

**From the patch: one existing check conflicts with R1.** The test is `test_formal_brief_review_requires_verified_costs_fidelity_and_frozen_bytes` in tests/test_score.py, and both of its cases fail.

- The test expects a `.DS_Store` in the private review copy checked by `score --stage-brief` to refuse staging.
- The order requires R1 to ignore it in review copies too, so staging now succeeds.
- The test passes on the unpatched source.
- The companion change keeps the test strict: any other unexpected entry still refuses staging, and an ordinary `.DS_Store` is accepted. With it, both cases pass in a scratch copy, and the later assertions still hold (a local edit or a changed source is refused).

No other test failed. Two differences are inherited from the source pin:

- **Generic refusal message.** When the shipped Brief differs from the frozen copy, the daily preview is still refused without calls. Since 3e79e87 the message is the generic pool message instead of the daily-controls message. `cli._screen_pair` now runs the shipped-copy check first. That code is outside the permitted scope and the patch does not touch it.
- **Changed protocol fingerprint.** The fingerprint changes from 17d515dcd10b (47b7ca0) to e96d7601afc7 (3e79e87) to 5f5605dc0cd5 (patched). The existing six-control pool matches 47b7ca0, so 3e79e87 and the patched source both refuse it through the R3 path, which now explains why. The answer and request fingerprints are unchanged.

## Blockers

Nothing blocks this return. Integration needs Computer A's decision on question 1; until then, the patch fails two existing tests.

## Remaining questions for Computer A, by priority

1. Should review copies follow R1 as ordered? If yes, apply the verified companion change to tests/test_score.py (handoff.md section 7). If not, keep the staging route strict with a separate comparison there. Both options touch paths outside this order.
2. Should interactive pools frozen before this patch be refused? A report-only change in `interactive.py` and the reader change in `treatments.py` both alter the protocol fingerprint, so every earlier pool now needs a fresh, separately approved `--pool`.
3. Should the daily-controls message be restored when the shipped Brief differs from the frozen copy? That would be a small change in `cli._screen_pair`, which is outside this order's paths.
4. README.md still shows `init daily-study`. Should it get the same wording as docs/paired-screen.md? It is outside the permitted paths.
5. M2: should the "Daily Brief has moved" check run before the confirmation prompt, so a losing competitor is not asked to type `adopt`?
6. The requester-session form can be exercised only by enabling a requester role that the study does not support. Should a supported route be authorized, or should this stay a known gap?

## Limits

- Synthetic records, stand-in agents and temporary folders only. No efficacy, model-behaviour or usage conclusion follows.
- The requester-session form was not exercised, because the order forbids enabling an unsupported requester role.
- The two-process approval race ran once on one machine.
- The probes ran on a first patch build. The returned build differs only in docs/bench.md (a paragraph moved, one sentence added). The full suites ran on the returned build.
- M2, M4 and M6 are reported by impact only.
- No toolchain work was done.
- The historical source, note, history, browser-grid and bulk-packaging probes were not repeated.

## Artifacts

- `artifacts/fixes.patch`: the patch.
- `artifacts/verification.csv`: one row per distinct check, each labelled synthetic, inherited or independent.
- `artifacts/handoff.md`: application checks, before and after, hash lineage, environment, command placeholders, reproductions and the review guide.
