# Result: 20261216-150743-1660

**BriefBench · Verify Brief control gates, disambiguate 12 histories and correct evidence labels**

Returned once, complete except as marked under "Missing items". For Computer A.

## Pins

- Source: `06c35131d4f627ab778e72e6427522bee3560b29`. All new checks ran here.
- Baseline: `dd6bee0897db2c98b196669a5ddb41d1a1a84c5d`. Its checks were reused from exchange commit `1e831fb`, not rerun.
- Order issued at exchange commit `d23ac03`. Branch names are not cited.

## Scope

- Done:
  - Control reuse for 12 histories, from returned records only.
  - The six-case gate, the arm traces, article binding, direct versus batch scheduling, and host checks. All on the source pin, with synthetic records and stand-in CLIs.
  - One page patch (two allowed files) with targeted tests, a Chromium smoke test, and one full offline suite per cached Python.
- Not done, by the order's limits: live tests, agent CLIs, accounts, models, downloads, setup changes, product commits, CI, and publication beyond this return.
- Not repeated: old grids, notes, historical experiments and total audits.

## Dispositions

| Group | Disposition | Summary |
|---|---|---|
| A1–A2 control reuse | Complete | `control-reuse.csv`, 12 rows. Across stages: 12 no. Across entries: 5 yes (B04, F03, N08, N17, N34), 7 no. Shared context: 8 yes, 3 no (N11, N32, N35), 1 unknown (N21, with its missing records named). Checked explicitly: B04 with F07 (literal control reuse), F03/N17/N34 (shared arms within each stage), N24 (one receipts log, disjoint meters), N27 (shared treatment and shared history input, no shared control). The damaged tasks column was not used. |
| B3 six-case gate | Complete, passes | Without complete ordinary controls, a candidate is held with 0 calls and an unchanged log. Partial, interrupted and failed controls hold. Reviewed misses must be 2 distinct eligible gap tasks without protected edits or missing provenance. Ceilings and explicit retry hold. Two wording findings. |
| B4 arm trace | Complete, 1 finding | A1, B1 and B2 traced. B1's executor gets only the brief. No pathway promotes a same-session workflow as a rewrite. B2 records the same path label as A1 (`A`). |
| B5 article binding | Complete, passes | Bound approvals refuse changed control limits, weekly caps, identities and ledgers without writing, and recover after undo. Older approvals still tolerate limit and cap changes, as documented. Older manifest bytes are unchanged. |
| B6 direct versus batch | Complete, passes | On identical records in 12 states, both commands chose the same file, and every refusal came before any login, version or stand-in call. Normal stops exit 2 in direct `ab` and 0 in batch. Type counts, the 21-of-28 wording and interim suppression were checked. |
| B7 host checks | Complete, passes | One login and one version check per distinct host per preflight, with no cache across invocations. Role, version, session and profile drift and subscription refusals all refuse visibly. Scripts load through one loader. From code reading: a bench screen invocation checks each host twice before trials, and the campaign listing runs host checks. |
| C8–C10 page | Complete | Observations 3, 4 and 8 fixed in both languages. Defects reproduced before and verified after with targeted tests and a Chromium smoke test (28 of 28 checks on each page). `ui.patch` applies cleanly to a fresh copy. |
| D11 full suites | Complete, passes | Python 3.11.17: 1042 passed, 2 skipped, 10 deselected (931 s). Python 3.14.8: 1042 passed, 2 skipped, 10 deselected (984 s). Both ran with the patch applied, no bytecode writes and only the two patched files changed. |
| D12 return | Complete | This file and four artifacts. |

## Environment totals

| Environment | Revision | What ran | Result |
|---|---|---|---|
| Python 3.11.17, offline, temporary home and data folder | source + patch | Full offline suite | 1042 passed, 2 skipped, 10 deselected |
| Python 3.14.8, same isolation | source + patch | Full offline suite | 1042 passed, 2 skipped, 10 deselected (984 s) |
| Python 3.11.17, stand-in CLIs | source | Private probes, counted as pytest items: gate 2, arm trace 2 (two question modes), binding 21, earlier schedules with the integrated package 8, direct versus batch 15, host checks 3. The last three files each include one item that writes its record. | All passed; a rerun of the gate, trace and binding probes gave identical records |
| Node 24.22.0 under pytest | source + patch | `tests/test_public_site.py` | 10 of 10; the new assertions fail on the unpatched page |
| Chrome 159 headless, throwaway profile, file and loopback only | unpatched and patched page | Smoke test, English and Chinese, local return with and without notes, plan and reports | 28 of 28 on each page; only file requests; no page exceptions |
| git, disposable clone | source | `git apply --check`, then the same diff | Clean, identical |

`verification.csv` has 97 rows (statuses: pass 71, recorded 17, finding 7, reused 1, reproduced 1).

## Patch

- `ui.patch`, a unified git diff against `06c3513`.
- Files: `site/app.js`, `tests/test_public_site.py`. 68 insertions, 15 deletions.
- SHA-256: `e5bd866834fd8a8cd8d8e06a0e264bb0231c6464f8d8ec18949910d1d02b9a01`.
- What it changes:
  - Repeated directions without a verified measure show a caution.
  - Local notes appear only as a labelled reviewed metric.
  - A fingerprint-matched public record can supply the measure.
  - An explicit empty failure or exclusion list counts as zero; other malformed values stay unknown.
  - Exported reports say that the statistics come from the producer and that the page checks consistency only.
- Not committed or pushed to the product.

## Primary decisions for Computer A

1. Whether to take `ui.patch` into the product through the normal review path.
2. Whether B2 results should get their own path label, so that path-based summaries cannot mix them with the ordinary arm.
3. Whether direct `ab` should keep exit 2 for normal stops (batch exits 0), and whether its wrong-file message should mention reserves only when one applies.
4. Whether older article approvals should keep tolerating control limit and weekly-cap changes, or be retired.
5. Whether the gate's hold message should say which control to complete or retry, and whether an interactive pool's ceiling stop should stop saying "paired workflow".
6. Whether a bench screen invocation should share one host check across its control and treatment preflights, and whether the campaign listing should run host checks at all (its docstring says it does not open experiments).
7. Whether `task_types` should omit `"unknown": 0` when only untyped tasks exist.
8. What to do with older panels whose controls lack protected-edit provenance: they never qualify, and the gate never reruns them.

## Blockers

None blocked the order. Limits:
- No live CLI or account behavior was observed, because the order forbids it.
- Safari and Firefox were not used.
- 2 Windows-only tests skip on this Mac.
- Efficacy was not measured.

## Missing items

None. Every group in the order is answered here.

## Real calls

0 model or agent CLI calls; stand-in scripts only. The only network use was the approved work-orders transport for this return.

## Files

- `RESULT.md`
- `artifacts/control-reuse.csv`
- `artifacts/verification.csv`
- `artifacts/observations.md`
- `artifacts/ui.patch`
