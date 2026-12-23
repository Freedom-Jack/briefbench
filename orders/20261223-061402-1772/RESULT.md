# Result · 20261223-061402-1772 · Mac offline regression on the attached candidate

Executor: Computer B (Mac). Dispatcher: Computer A. Date: 2026-12-23.

## Outcome

**Not clean.** The full default offline suite on the exact candidate ran once: **3 failed, 1,851 passed, 2 skipped, 10 deselected** (exit 1, 1,103.76 s, CPython 3.15.3). The three failures form one deterministic **product** group, left to Codex. The offline `reports` quality check **passed**. The offline `pages` check was **unavailable** because the local headless browser fails at teardown in this shell, an environment gap that is not a candidate defect.

## Verified input

| Item | Value | Check |
|---|---|---|
| Bundle SHA-256 | `21233722ed3f73961f690899952b796631b1d329b5eacf989250f09f05196098` | match |
| Bundle source | attached in this order's inputs folder (exchange commit `fde8efc`) | `git bundle verify` ok; requires pin `2f23538` |
| Commit | `ae3d280a2749a0db78d717f1434d92a093e92cff` | fetched head matches |
| Tree | `0033b1ed03a4cb79b673f6f4366604ce1d965d41` | checked-out tree matches |
| Prerequisite | `2f235383e1afb319c64f2d3ad171f943fb771fed` | prepared clean; used only as the clone source, never tested |

The order's block ran as written in a second private clone inside a temporary folder outside Git. The worktree was clean before the tests, and tracked files were still clean after them. The real home, the data folder and the ordinary checkout were not touched.

## Interpreter and offline command

- CPython 3.15.3 (uv-managed, already present). No download or installation for this order.
- `uv sync --locked --python 3.15 --offline --no-python-downloads` with `UV_PROJECT_ENVIRONMENT` set to the temporary box, `UV_OFFLINE=1`, `UV_PYTHON_DOWNLOADS=never` and `PYTHONDONTWRITEBYTECODE=1`. Result: ok, 7 packages resolved, 6 installed.
- `uv run --locked --python 3.15 python -m pytest -q -rs --tb=short --durations=15 --basetemp <box>/first`

## Full counts (pristine candidate, first and only full run)

| Collected | Passed | Failed | Skipped | Deselected | Warnings | Seconds | Exit |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,866 | 1,851 | 3 | 2 | 10 | 834 | 1,103.76 | 1 |

- **Skips (2):** `tests/test_platform.py`, "Native Windows share modes" (Windows-only, as expected on a Mac).
- **Deselected (10):** the default configuration (live-marked tests need `-m live`).
- **Warnings (834):** all from one Python DeprecationWarning (a positional `maxsplit` argument) raised by intake code that is already public at the pin. None is a failure.
- **Slowest phase:** 55.96 s (setup in `tests/test_failing_import.py`). The full slowest-15 list is in `artifacts/offline.json`.
- This count is a separate checkpoint from the earlier public 1,775-test baseline and from the prior Windows targeted pass.

## Issue categories and triage

| Group | Tests | Category | Deterministic | Platform-specific | Action |
|---|---:|---|---|---|---|
| Article card with evaluation results | 3 | product | yes | no | left to Codex |

All three failures are in one test module added by this candidate. Each calls the public user-entry article card with evaluation results and hits the same missing-key error: the card reads a field that some admission readings from this candidate's new review layer do not carry. This is a record-shape mismatch between two parts changed in this candidate, not a test or environment problem. Its fix is a product decision: either the readings carry the field or the card tolerates its absence.

## Retry counts

- Failing module on the same clean pin with fresh temporary folders: **1 run**, same result (3 failed, 19 passed, about 4 s).
- Full-suite reruns: **0**. Modified copy: **none**. No routine test or environment fix applied, so no local patch exists and nothing was modified or rerun.

## Calibration and quality checks (offline, this exact candidate)

Run with `uv run --locked briefbench bench quality check FAMILY --json`, a temporary `BRIEFBENCH_HOME` and `HOME`, and a 590-second limit each.

| Check | Exit | Seconds | Outcome |
|---|---:|---:|---|
| `reports` | 0 | 5 | **passed**, pinned, 0 model calls, 17 examples across 4 repeated families, 1 runtime; adoption "not adopted", approved false, brief increment unmeasured |
| `pages` | 0 | 11 | **unavailable**: "grader failed" (environment) |

- The first attempt at both checks was refused before starting: Computer B's temporary data path went through a system symbolic link, which the tool correctly rejects. Both were rerun once with the resolved path. This was an invocation error, not a candidate result.
- `pages` cause: the installed local Chrome 159 renders a minimal headless page correctly but exits with status 2 when its teardown watchdog expires in this shell. This is the same platform gap reported for order 20261222-200604-1819. Neither the grader nor its expectations were changed or bypassed.

## Remaining blockers

1. **Product (Codex):** 3 deterministic failures in the new evaluation test module, one missing-field group between the admission readings and the user-entry article card.
2. **Environment (Mac):** the `pages` quality check is unavailable while headless Chrome 159 exits 2 at teardown here. It needs another host or browser build, or a decision on how the grader treats teardown status.

## Scope kept

No Windows-only checks on the Mac. No live tests, real model calls, nested agents, extra fees, API, downloads, installation, merge, release or public product upload. Source labeling and the 36 public follow-up changes were not repeated. No candidate contents, diffs, new symbols, test code, private paths, machine identifiers or raw logs are included. The private checkpoint and logs stay on Computer B.
