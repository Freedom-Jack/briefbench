# Result: 20261215-210436-1058

**Status: complete.** All six checkpoints ran offline. One defect was found: the suite fails one test on both Pythons, because a test still expects a refusal message the pin reworded. No other probe, browser or identity check failed.

The run made no inference calls, used no real agent CLI and had no account access. It ran no live tests, used no subordinate agents and made no product edits or pushes. HOME and BRIEFBENCH_HOME were temporary folders outside both repositories. Both checkouts are clean afterwards, including ignored files. Removing stray test bytecode from the pin's `src/briefbench/__pycache__/` after a dry run was the only cleanup.

## Pins

| Role | Commit | Use |
| --- | --- | --- |
| Pin | `ef38da4c7b027d1ff87b2bacaab526084b3ee5dc` (the order's source branch) | All checks |
| Baseline | `9b9bfd92cd796f6560f216c45e6a9c67f04af181` | Identity and diff checks only |

The pin is one commit on top of the baseline. Both checkouts were the helper's clean detached copies. Package imports came from the pinned checkout in each environment.

- **Host:** macOS 26.7.3 arm64.
- **Python:** 3.11.17 and 3.14.8 from cached interpreters, through uv 0.13.15 with `--offline --frozen`, each in its own environment.
- **Node:** v24.22.0, on PATH for the suite's parity tests.
- **PATH:** no agent CLI.
- **Browser:** the desktop browser pane, on a loopback copy of the site.

## Coverage

Per-group outcomes are in `artifacts/verification.csv`. Every check the order lists ran. None was unavailable or skipped, apart from the two native-Windows tests the suite skips on macOS. Reproductions and limits are in `artifacts/observations.md`.

1. **Candidate regression.**
   - **Python 3.11.17:** 1028 passed, 1 failed, 2 skipped, 10 deselected (live); 872 s.
   - **Python 3.14.8:** 1028 passed, 1 failed, 2 skipped, 10 deselected (live); 849 s.
   - **Totals:** 1031 tests were collected on each Python, the prior 1027 plus the pin's 4 new tests.
   - **Skips:** two native-Windows share modes. Node was on PATH, so the parity tests ran.
   - **First failure, one cause:** `tests/test_tasks.py::test_a_data_folder_that_clashes_with_the_runs_folder_is_refused`.
   - The pin reworded the refusal in `src/briefbench/cli.py:495` ("…share neither as a prefix."). The test at `tests/test_tasks.py:797` still asserts the old phrase "start alike". The exit code is still 3.
   - The 4 new tests in the pin pass on both Pythons.
2. **From article to study.** 31 synthetic probes passed, alongside the suite's two growth tests.
   - `init --from-screen` replays the article ledger and the shared control ledger.
   - With an empty registry it freezes `original` against the single conditional candidate.
   - A unique matching adopted incumbent is kept as the exact rollback copy.
   - Each of these refuses, writes no experiment and never falls back to `original`:
     - changed approval receipts;
     - an altered or missing ledger, manifest, start marker or study record;
     - a registry changed after the screen, or a conflicting or suspended adoption;
     - an incumbent version mismatch;
     - a missing, extra or changed candidate;
     - an unapproved follow-up;
     - a mock host or fake worker;
     - a missing token count.
   - Reports, replay and `init` leave both pools byte-identical. A pool without the frozen registry digest stays historical. A changed protocol identity is refused.
3. **Two separate scores.** 16 probes passed, alongside the suite's formal-review and replication tests.
   - A positive fixed check-scored test routes to "independent replication". A linked, matching replication routes to "maintainer review".
   - Each of these holds with a named reason:
     - a first round that fails on its own;
     - a reused seed source (also with surrounding whitespace);
     - a reused trial ID, or the exact case under a new name or path;
     - drift in worker, treatment, checker, generator, dependencies, templates or role version;
     - missing fidelity or usage;
     - a trial beyond the plan;
     - a harm-stratum loss.
   - Rounds are never pooled and nothing is adopted. `subscription_share` stays null.
   - Staging is idempotent and refuses changed copies. Candidate, rollback and evidence digests match the frozen studies and their records.
4. **Small coding panel.** 8 probes passed, alongside the suite's panel test.
   - Six requests: rate limit, paging and retry, each with a gap and a no-gap variant.
   - Repeat generation at one seed is identical after path normalization, except for path-bound digests. A changed seed changes every request.
   - In every family the starter fails, the reference passes, and a wrong hidden decision fails.
   - Each gap request omits exactly one decision, with no cue. The full controls are byte-identical to the original set.
   - The preview lists the same six tasks with three questions per arm: 6 arms and 1,080,000 estimated tokens, or 12 arms and 2,160,000 with a variant.
   - Changed materials are refused. No worker ran, and the stand-in recorded zero calls.
5. **Reviewed Leaderboard.**
   - **Real aggregate CSVs** (e6827b3, read-only):
     - local view: 102 entries (60 original, 42 new), 22 non-slot rows, 126 record rows;
     - public view: 60 entries and 58 comparisons, with no new IDs;
     - F08, F10 and H01/I01 recovered by fingerprint, none unreadable.
   - **Simulated review** (synthetic `review.json` over the same CSVs): notes and groups applied, labels unchanged, shared runs detected. Tampered and mismatched inputs were refused.
   - **Browser** (desktop and 375 px): snapshot switching, filters, compare groups, details and the shared-run warning all work.
     - Annotations are cleared by a new pair without a review.
     - After a reload nothing is stored and only the public view remains.
     - Every request was a loopback GET.
   - **CLI:** `bench preview ID --history --coverage FILE` works for F03 and N24, with zero calls and zero files written.
   - The two minor issues from the prior return are fixed.
6. **Boundaries.**
   - Python lines: 20,618 of 20,625.
   - `bench/public-evidence.json` and `bench/campaign.md` are unchanged.
   - The Brief 0.2.1 folder digest is `b2771211…b46b8`.
   - These are identical to the baseline, with LF line endings in both: templates, answers, the judge prompt, render versions, request strings and schemas.
   - The interactive protocol hash changes as intended (`cli.py` and `treatments.py`). Existing experiment and score keys are preserved, and the Brief route adds only `next` and `version`.

## Defect for Computer A

**D1 (medium: CI fails on both Pythons; behavior is correct).**
- Run `uv run pytest tests/test_tasks.py -k clashes_with_the_runs_folder`.
- Expected: exit 3 with "start alike" in stderr. Actual: exit 3 with "Set BRIEFBENCH_HOME so the paths … share neither as a prefix."
- Fix either the message or the assertion.

## Observations

These are informational and need no action:
- The frozen material identity is bound to the data folder's location.
- The row summary does not mark recovered counts as recovered.
- A small out-of-condition stratum cannot clear the 10-point harm bound.

## Decisions for Computer A

- Choose the D1 fix.
- Decide whether recovered counts need a marker on the row.

Nothing else is open. No gate is accepted here. H and U stay locked and I stays closed.
