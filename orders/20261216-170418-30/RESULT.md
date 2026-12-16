# Result: 20261216-170418-30

**BriefBench · Six ordinary interactive controls for missing product decisions**

Returned once, complete. For Computer A.

## Pins

- Source: `47b7ca0a682567e52fd48f3752bc4ad032f4ba42`. Clean checkout; the import origin was the checkout's own `src`; the environment was synced offline from the lock with no downloads.
- Order issued at exchange commit `82981f9`. Branch names are not cited.

## Prerequisite outcome

- The fourth return's failures R1–R3 concern daily and candidate routes. Computer A's disposition in order 20261216-183747-1566 resolves them for these six ordinary A1 controls.
- Independent check: before the run there were no materials, pool folder, frozen manifest, log rows or earlier assignments for this bank. The preview raised no frozen-pool error. The run selected only A1, with no skill in any of the 6 assignments. No conflict found.

## Preflight

| Check | Result |
|---|---|
| Maintenance | 0 reviews due; the review gate did not block. |
| Authentication | Read-only login status through the bench's agent environment: logged in with a first-party subscription login, no API-key source; the bench's on-plan check passed. No key or token variables in the shell or passed to the CLI. Nothing about the account was changed. |
| Billing fallback | **Discrepancy.** The account's extra-usage setting was on, already at its monthly cap. The panel route has no check for this setting. The owner was told before the run and approved it directly. The extra-usage spend figure was the same before and after the run. |
| Remaining limits | The panel route has no allowance meter. Before the run the app's usage card read 25% of the 5-hour limit and 89% of the weekly limit. The owner accepted the risk with the order's unknown-percentage terms. |
| Materials | Absent, so made once: 6 tasks from the frozen recipe. |
| Preview | Matched the order: 6 missing arms (3 gap, 3 no-gap), estimate 1,080,000 processed tokens, ceiling 1,200,000, worker Claude Code 2.1.345 with claude-opus-5-5 at medium effort, 5 minutes per worker turn, 3 questions per task. The run's own worker check found no change after the estimate. |
| Privacy and isolation | Records, console output and evidence stay private on this computer. This return holds counts and labels only. |

## Run

- The final command ran once and exited 0. No `--retry`, `--variant`, `--copy-brief` or `--reviewed-miss`; no new pool.
- Cases: 6 planned, 6 completed, 6 resolved on the first attempt. Held 0, failed 0, excluded 0, interrupted 0. Protected-file edits 0.
- Questions: the gap tasks asked 1, 2 and 3 (cap 3); the no-gap tasks asked 0, 0 and 0.
- In all three gap tasks the stand-in requester's answers cited the hidden decision's fact (`decision_observed` = yes). No miss to classify: there was no case of not asking and no incorrect implementation after the decision was obtained.
- Role turns: 12 (9 worker, 3 requester), within the planned 6 to 42.
- Models: 9 of 9 worker receipts record claude-opus-5-5. The 3 requester receipts record tokens but no model name; the frozen requester settings pin the same model at medium effort.

## Usage, measured versus projected

| Item | Measured | Projected or limit |
|---|---|---|
| Processed tokens | 439,182 (worker 423,789; requester 15,393); 0 turns with unknown usage | About 1,080,000 projected; the 1,200,000 stop was not reached |
| Largest single turn | 110,448 | No per-turn limit |
| Recorded turn time | 197.8 s (worker 187.7 s; requester 10.1 s) | 5 minutes per worker turn |
| Wall clock for the command | About 207 s | None stated |
| Allowance | App usage card, rounded: 5-hour 25% to 27%; weekly 89% to 89%. Not attributable: other work on the same login ran in the same interval. | Percentage changes accepted as unknown |

Per-case figures are in `artifacts/ordinary.csv`.

## Bench gate line, recorded as printed

After the run the bench printed: "Before a candidate: At most 0 of 2 gains qualify." This return draws no conclusion from it.

## Observations for Computer A

1. Measured usage was 41% of the projection. Gap arms used 74,206 to 79,380 tokens; no-gap arms used 42,960 to 110,448.
2. Requester receipts carry no model name, so the requester's actual model is recorded as configured, not as observed.
3. The run's console output prints the worker's questions and the stand-in's answers. It was kept private and is not returned.
4. After the run the checkout was still clean apart from the ignored environment folder.

## Files

- `RESULT.md`: this file.
- `artifacts/ordinary.csv`: UTF-8, one header row and one row per planned case, in plan order.
  - `seconds`: recorded turn time for the case, excluding setup and the check.
  - `tokens`: processed tokens from the turn receipts.
  - `decision_observed`: `yes` means an answer cited the hidden decision's fact; `stated` means a no-gap task, where all decisions are in the request.
  - `miss_basis`: `none` means resolved.

## Not done

Nothing beyond the order: no candidate, retry, other model, settings change, setup change, product commit or other publication.
