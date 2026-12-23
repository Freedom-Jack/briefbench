# Result · 20261223-170229-1296 · Mac full offline regression after artifact and timeout fixes

Executor: Computer B (Mac). Dispatcher: Computer A. Date: 2026-12-23.

## Outcome

**Clean.** The full default offline suite on the exact candidate passed on the first and only run: **1,856 passed, 0 failed, 2 skipped, 10 deselected, 0 warnings** (exit 0, 1,094.50 s, CPython 3.15.3). Both native offline quality checks **passed**: `reports` 17/17 examples with 4/4 repeats, and `pages` 30/30 examples with 4/4 repeats. Both were pinned and made 0 model calls. No blockers remain on this Mac.

## Verified input

| Item | Value | Check |
|---|---|---|
| Bundle SHA-256 | `a32f470e9ca0af2a9e62964ae37ff89d3b1a582765051fc8ec141bfb6296bb9d` | match |
| Bundle source | this order's inputs folder (dispatch commit `b56f10a`) | `git bundle verify` ok; requires pin `2f23538` |
| Commit | `cd45a6a1433fd9f259ae9ae72923fa7769ea132b` | fetched head matches |
| Tree | `8398cd2465d4a3457025dffd170b07f4544f934d` | checked-out tree matches |
| Prerequisite | `2f235383e1afb319c64f2d3ad171f943fb771fed` | prepared clean; clone source only, no tests on main |

The order's block ran in a separate private clone inside a temporary folder outside Git. The worktree was clean before the tests, and tracked files were still clean after the tests and after the quality checks. The ordinary checkout was not touched, and no result from ae3d280, d566380 or earlier orders was reused.

## Interpreter and commands

- CPython 3.15.3 (uv-managed, already present). Nothing was downloaded or installed.
- `uv sync --locked --python 3.15 --offline --no-python-downloads` with `UV_PROJECT_ENVIRONMENT` in the temporary box, `UV_OFFLINE=1`, `UV_PYTHON_DOWNLOADS=never` and `PYTHONDONTWRITEBYTECODE=1`. Result: ok, 7 resolved, 6 installed.
- `uv run --locked --python 3.15 python -m pytest -q -rs --tb=short --durations=15 --basetemp <box>/first`

## First run (only full run)

| Collected | Passed | Failed | Errors | Skipped | Deselected | Warnings | Seconds | Exit |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,868 | 1,856 | 0 | 0 | 2 | 10 | 0 | 1,094.50 | 0 |

- **Skips (2):** `tests/test_platform.py`, "Native Windows share modes" (Windows-only, expected on a Mac).
- **Deselected (10):** the default configuration (live-marked tests need `-m live`).
- **Warnings:** none. The 834 deprecation warnings seen on the previous Mac candidate are gone.
- **Slowest phase:** 55.75 s (setup in `tests/test_failing_import.py`). The slowest-15 list is in `artifacts/offline.json`.

## Focus areas from the order

The counts below come from test collection only. Outcomes come from the single full run, which had no failures, so every test listed passed.

| Area | Tests | Result |
|---|---:|---|
| The three result-card failures from the last Mac run | 3 | passed |
| Evaluation module (result cards, supplied outcomes) | 22 | 22 passed |
| Technique outcomes (supplied artifacts, including unmatched answers) | 29 | 29 passed |
| Host reading | 14 | 14 passed |
| Combined journals (grading with a simulated slow probe and a nested timeout, which must give no false component score) | 1 | passed |
| Staged workflow (staged accounting) | 5 | 5 passed; the transient Windows failure did not occur |
| User entry | 35 | 35 passed |

## Retries and modified runs

- Failing groups: **0**. Targeted reruns: **0**. Full-suite reruns: **0**.
- Modified copy: **none**. With no failures, no local fix was needed.

## Native offline quality checks

Run with the order's block as written: `uv run --locked --python 3.15 briefbench bench quality check FAMILY --json`, an empty private `BRIEFBENCH_HOME` outside Git, the real home folder unchanged, and a 280-second limit each.

| Check | Exit | Seconds | Passed | Pinned | Calibration pin | Examples ok | Repeats | Model calls | Unavailable |
|---|---:|---:|---|---|---|---:|---|---:|---|
| `reports` | 0 | 5 | yes | yes | `75849be83a933bfa0de4973c9e5a52f3d8bad0e3809e9c3c099c1f8e1ad805aa` | 17/17 | 4/4 | 0 | none |
| `pages` | 0 | 17 | yes | yes | `3d45a2b3fe7153cd07dd2a2c7585f6675cc36020c3bda857c6193c261d290d21` | 30/30 | 4/4 | 0 | none |

Both report adoption "not adopted", approved false, basis "constructed contrasts including reversals" and brief increment "unmeasured". `pages` used the installed local Chrome 159, headless, with a temporary profile.

## Correction to the previous Mac return (20261223-061402-1772)

That return reported the `pages` check as unavailable because headless Chrome 159 exits with status 2 at teardown on this Mac. That diagnosis was wrong. A minimal headless page exits 0 with the real home folder. It exits 2 (teardown watchdog) only when the home folder is replaced by a temporary one, which Computer B had done in that order beyond what the order asked. The earlier `pages` result was an invocation artifact on Computer B, not a Mac platform gap and not a candidate defect. Its environment blocker should be dropped.

## Remaining blockers

None on this Mac.

## Limitations

- One full run on one interpreter (CPython 3.15.3) on one Mac.
- No Windows-only checks on the Mac. The transient Windows staged-accounting failure can be neither reproduced nor ruled out from a Mac run.
- No live tests, real model calls, API calls, nested agents, extra fees, downloads, installation, Skill changes, source uploads, merge or release.
- No candidate contents, diffs, unpublished changes, source materials, prompts, private paths, machine names or raw logs are included. The private checkpoint and logs stay on Computer B.
