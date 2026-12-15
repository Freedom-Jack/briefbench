# Observations · 20261215-210436-1058

Pin `ef38da4`. Baseline `9b9bfd9`, used only for identity and diff checks. All checks were offline, with synthetic fixtures, stand-in agent CLIs, and HOME and BRIEFBENCH_HOME in temporary folders outside both repositories. No inference, no real agent CLI and no product edits.

## Defects

**D1 · A test asserts the old refusal message (medium: the offline suite and CI fail on both Pythons; behavior is correct).**

- Reproduce: in the pinned checkout run `uv run --offline --frozen pytest -m "not live" tests/test_tasks.py -k clashes_with_the_runs_folder`.
- Expected by the test (`tests/test_tasks.py:797`): exit 3 with "start alike" in stderr.
- Actual: exit 3 with "Set BRIEFBENCH_HOME so the paths … share neither as a prefix." (`src/briefbench/cli.py:495`, reworded in ef38da4).
- The refusal still happens. Only the wording changed.
- The same single failure occurred on Python 3.11.17 and 3.14.8. It is the first and only failure, with one cause. Every other test passed: 1028 on each Python.
- Fix either the message or the assertion. No fix was applied here.

No defect was found in the probes of steps 2 to 6 or in the browser checks.

## Fixed since the last return (9b9bfd9)

- **Leaderboard stray text.** No text node reads `false`, `undefined`, `null` or `NaN` in the public view. The page's element helper now drops `false` children.
- **CLI wording.** `bench preview N24 --history --coverage FILE` now reads "Local development record only. Verify the original and its limits." The earlier text said "public advice".

## Observations (not defects)

1. **The frozen material identity depends on the data folder's location (informational).**
   - Reproduce: run `bench --bench bench/feature-decisions-1.json make` under two different `BRIEFBENCH_HOME` folders, then compare each `bench/feature-decisions-1/feature-request-2/recipe.json`.
   - Expected under the docs: content is identical. Actual: after the data folder path is normalized, every file is identical (task prompts, facts, keys, repositories and starter commits). The exceptions are `keys_sha256` in `recipe.json` and each task file's `sha256`, which hash bytes that contain absolute paths.
   - This is consistent with the documented "a set is made where it stays". The new `case_sha256` (tree, request and sorted facts) does not depend on location (suite test `test_formal_skill_case_ignores_task_name_and_path`).
   - Limit: the same seed regenerated in another folder gets a new frozen identity, so it can serve neither as an exact rerun nor as a fresh population.
2. **The provenance of recovered counts is not visible on the row (low).**
   - Reproduce: open the local return from e6827b3 (`coverage.csv` and `comparisons.csv`).
   - F08 and F10 then show "Pass · 1/6 → 1/6 · W / L / T · 1 / 1 / 4" and "Pass · 3/8 → 3/8" in the row summary, styled exactly like readable counts.
   - "From matching public record" appears only when the entry's details are expanded. "Truncated counts read from matching public records for F08, F10, H01 I01" sits inside the collapsed "How to compare these results" section.
   - Fingerprint gating works: a changed public record leaves the counts unavailable (suite).
3. **A small out-of-condition stratum cannot clear the harm bound (planning note, by design).**
   - In a synthetic two-stratum study, 12 applicable wins and 8 out-of-condition ties are held with "a loss of up to 32 points on no-gap is not ruled out, and at most 10 are accepted".
   - With 20 applicable wins and 80 out-of-condition ties both rounds clear, and the replication reaches "maintainer review".
   - A formal follow-up therefore needs a large out-of-condition stratum.
4. **`subscription_share` is a constant `null` in every score.** No allowance figure is derived from tokens. The review route contains no percentage.

## Scope notes and deviations

- **Approval changes.** In step 2, "changed approvals" was tested as edits to the `screen-approved` receipts (`reviewed`, `subscription_only`) in the article and control ledgers. No real approval record was used.
- **File loading in the browser.** The browser tool attaches one file at a time. The single-file refusal was tested through the real file input. The two- and three-file selections were given to the page's own change handler through an in-page `DataTransfer`, with the files read from the same loopback server.
- **Temporary preview entry.** The site copy (page files and `public-evidence.json` only, as in `pages.yml`) was served on 127.0.0.1 through a temporary local preview entry. The entry was removed afterwards and the file restored byte-identical.
- **Probe reruns.** The probes ran on Python 3.11 only. Some probe files were corrected and rerun before their final pass (step 2: added control cases; step 3: fixture size and share check; step 4: path-bound digest). The final counts are reported.
- **Suite command.** The suite used `PYTHONDONTWRITEBYTECODE=1` and `-p no:cacheprovider` to keep the pinned checkout clean.
- **Bytecode cleanup.** Some suite subprocesses do not inherit `PYTHONDONTWRITEBYTECODE`. They left 14 bytecode files (7 modules × 2 Pythons) in the pin's `src/briefbench/__pycache__/`. These were removed after a dry run. Both checkouts are clean afterwards, including ignored files.
- **Location sensitivity not retested.** The prior round's location sensitivity (pytest's temporary folder inside an agent CLI's private scratch folder) was not retested. All runs here used a system temporary folder.
- **Order scope over the pin's handoff.** The pin's handoff instructions ask for host checks and source preparation after regression. This order limits the work to offline checks, so none of that was done.
