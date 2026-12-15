# Result: 20261215-161118-1473

**Status: complete.** All seven checkpoints ran, offline. There were zero inference calls, no agent CLI or account checks, no live tests, no subordinate agents and no product changes. Both pinned checkouts are clean, including ignored files.

## Builds

| Role | Commit | Use |
| --- | --- | --- |
| Pin | 9b9bfd9 | All checks |
| Baseline | f16c566 | Identity and diff checks only |
| Local account-check commit | d66b727 | Identified and diffed, review only, not applied |

- **Host:** macOS 26.7.3 arm64.
- **Pythons:** 3.11.17 and 3.14.8, run in an empty environment through offline uv 0.13.15 from cached dependencies.
- **Node:** v24.22.0, for parity tests only.
- **Browser check:** the desktop browser pane, on loopback.

## Coverage

Per-check outcomes are in `artifacts/verification.csv`.

1. **Regression.** Each Python: 1023 passed, 4 skipped, 10 live tests deselected.
   - Node parity: 14/14. Packaging is reproducible, and the bench hash matches 0.2.1.
   - No fix was needed. No modified build was labelled as the pin.
2. **Entry points with fakes.** Identity unchanged: templates, judge, request strings, schemas and RENDER. The line count is 20,624 against a budget of 20,625.
   - Futility keeps the approved shared controls. After a usage-limit stop they resume only with `--allow-unknown-usage`.
   - Codex allowance and credit refusals behave as specified.
   - A missing confined grader refuses before any worker call.
   - The stale bank, read in place: the pin shows independent estimates and marks 13 article banks as cannot-verify. The baseline aborts.
3. **Brief continuity (mock workflow checks, not independent acceptance).** Nothing is issued on simulated, imported, incomplete or ceiling results.
   - Every hold or refusal case behaved as specified.
   - Restaging keeps the fingerprint and rollback identity.
   - There is no superseding candidate, adoption or installation; 0.2.1 is installed on both hosts.
4. **Leaderboard and CLI.**
   - Local view: 102 unique slots and 22 non-slot rows. Public view: 60 entries and no new IDs.
   - Broken inputs are refused, and quoted fields survive.
   - In the browser: search, the selection cap, shared and unshared notes, snapshot separation, a 375 px width, and a reload that returns to public only.
   - No local data is fetched remotely or copied into the public site.
   - CLI `--history --coverage` works for an original ID (F03) and a new one (N24).
5. **d66b727.** Sole parent f16c566. It is not in the pin.
   - Returned as `artifacts/account-check.diff`, review only: the account adapter plus its two test files, relative paths only.
   - The plan checks accept any named subscription plan except free and unknown.
   - On a private copy of the pin it applies with a one-line offset. The affected tests go from 33 passed to 35 passed.
   - The untracked differences that limit reproducibility of the prior round are listed below.
6. **Reconciliation.** See `artifacts/reconciliation.md`.
7. **Design note.** See `artifacts/plans.md`.

## Discrepancies with the prior return (e6827b3)

These are corrections only. The prior files are unchanged.

- **The 44,460,056-token total holds** as a disjoint total.
  - The 64 rows of that order sum to 47,751,473.
  - Shared arms and pools counted in several rows add 4,667,461. This covers G1 in every F03, N17 and N34 row, the first workflow control in three rows, and N12 inside N14.
  - Metered work in no row subtracts 1,376,044: probes, N05's six faulted rev-1 runs and N23's failed first batch.
  - The prior RESULT named only the two estimated attempts.
- **R08 and R10.**
  - The recorded result is one control pool of 244,022 tokens, listed on two rows without a counted-once note.
  - The fresh controls are two separate pools of 552,274 tokens in all. Each is the same two cohort cases in a new order, because that generator's seed changes only row order.
- **The `tasks` field** is the length of a list or description, not a task count. Real denominators are given for F03, N11, N21, N33 and N34. N21's confirmation counts cover only the deciding stratum. N33's W/L/T is on latency, while its ties are on quality.
- **Restored truncated counts** for F08, F10 and H01/I01 come from the public record. The record hashes match the row fingerprints at both commits.
- **Twelve signals and ten repeats.**
  - All are re-derived from saved receipts or summaries, except B04's 26 November screen, which comes from the record.
  - N24 holds on list-price cost only: tokens rose 12.6% and 15.8%.
  - N32's screen gain depends on a grader fixed after the screen. Its confirmation does not.
- **Unsupported claims.**
  - "Every card written before its outcome" fails for amendment A1 (frozen after task 1's outcomes; governs F03, N17 and N34) and for the N26 and N32 grader fixes.
  - The "fresh seed" and "fresh controls" wording overstates freshness for B04 (2 of 8 tasks), N24 (1 of 4), the pool-P screens, N09, N19, R08 and R10.
  - No conclusion changes sign.

## Defects and limits found

1. **Leaderboard, new in the pin.** The text "false" appears under the statistics in every view without invalid counts. A conditional child reaches the native `replaceChildren`, which renders `false` as text. A one-line filter fixes it.
2. **Seed warnings.** Five generators ignore the seed with no warning: desk-decisions, order-exports, project-regressions, report-contracts and task-record. Support-chat is not reproducible at a fixed seed.
3. **Location sensitivity (test environment).** With pytest's temporary folder inside an agent CLI's private scratch folder, 5 paired-screen tests and 2 futility scenarios fail. Elsewhere they pass.
   - In the traced case the stand-in worker started without its call-log variable and crashed.
   - The bench then reported "the session named a private location", which hides the real error.
4. **Usage-limit resumption.** After a usage-limit stop, the shared controls resume only with `--allow-unknown-usage`. This is consistent with limit-stopped calls carrying no usage, but it is a manual step that operators should know about.
5. **CLI wording.** A local-only record's header says "public advice".
6. **Reproducibility of the prior round.** It used unpushed d66b727 as HEAD, an in-checkout virtual environment, a PATH with Node and the CLIs, and an isolated 3.14 run. It also depended on untracked inputs (article drafts, the local records file), absolute task paths in the data folder, and private merge and disposition tools.

## Next action

Codex decides the outstanding items in `artifacts/plans.md`:
- whether to fund any of the B04, N24 or N27 plans;
- the usage metric for settings advice;
- bank updates, including a cue-free coding gap kind;
- independent review of authored task sets;
- the preregistration status of F03, N17, N34 and N32;
- publishing these corrections;
- the account-check change;
- the Leaderboard fix.

No gate is accepted here.
