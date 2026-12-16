# Result: 20261216-000310-1462

**Status: complete.** All six checkpoints ran offline in one pass, and nothing is blocked.
- The full non-live suite passes on both Pythons: no failures, and the two skips are native-Windows-only.
- D1 and O2 from the previous return are fixed on this pin.
- One new low-severity display defect was found (D2): check-scored round cards show the "95%" interval label as "95 pp".
- One low-severity wording issue was found (O5): the `--brief-report` refusal message.
- No lineage, plan, review, reporting, snapshot or scope check failed.

The run made no inference calls, used no real agent CLI and had no account access. It ran no live tests, used no subordinate agents and made no product edits or pushes. HOME and BRIEFBENCH_HOME were temporary folders outside both repositories. Every result is offline correctness, not efficacy. Step 5 inspected the actual aggregates already returned in exchange commit `e6827b3`, read-only. Every other check used synthetic records, repository fixtures and stand-in agent CLIs.

## Pins

| Role | Commit | Use |
| --- | --- | --- |
| Pin | `9eabea16faeb7a41eec9a183d8c916a099576a58` (the order's source branch) | All checks |
| Baseline | `ef38da4c7b027d1ff87b2bacaab526084b3ee5dc` | Identity and diff checks only |

The baseline is an ancestor of the pin. The pin changes 24 files, with 1235 lines added and 385 removed. Both checkouts were the helper's clean detached copies. In both environments the package (`briefbench` and `briefbench.cli`) was imported from the pinned checkout's `src/`.

- **Host:** macOS 26.7.3 arm64.
- **Python:** 3.11.17 and 3.14.8, from cached interpreters, through uv 0.13.15 with `--offline --frozen`, each in its own environment.
- **Node:** v24.22.0, on PATH for the suite's site checks.
- **PATH:** no agent CLI.
- **Browsers:**
  - The desktop browser pane, on a loopback copy of the generated page.
  - Headless Chrome 159 for direct `file:` opening, with a throwaway profile and outside DNS blocked.

## Coverage

Per-group outcomes are in [artifacts/verification.csv](artifacts/verification.csv): 35 rows, one per environment or check group. Reproductions, limits and deviations are in [artifacts/observations.md](artifacts/observations.md). Every check the order lists ran. Nothing was skipped apart from the two native-Windows tests.

### 1. Offline regression

| Python | Passed | Failed | Skipped | Deselected (live) | Time |
| --- | --- | --- | --- | --- | --- |
| 3.11.17 | 1033 | 0 | 2 | 10 | 838 s |
| 3.14.8 | 1033 | 0 | 2 | 10 | 893 s |

- **Collected:** 1045 tests on each Python.
- **Skips:** the two native-Windows share-mode tests. They are a platform gap and unavailable here; they are not counted as passing.
- **Node:** it was on PATH, so the site checks ran inside the suite.
- **D1:** `test_a_data_folder_that_clashes_with_the_runs_folder_is_refused` passes on both Pythons. The CLI exits 3 before any trial, writes no trial row, and its message names `BRIEFBENCH_HOME` and the runs folder.

### 2. Candidate lineage

9 probe checks pass on each Python, on synthetic pools.
- **Same hash:** rendering before approval and after a synthetic qualifying signal gives the same single-file hash, both for an empty registry and for a prior adopted incumbent. The pair receipt, `init --from-screen --preview` and the growth record agree on it.
- **Refused:** each of these is refused by the pair check and by the preview:
  - a changed condition or instruction
  - draft and growth record changed together
  - a changed ledger, control ledger or manifest field
  - a growth record without the original candidate pin
  - a mock host or a stand-in worker
  - an older control protocol
  - a suspended registry
  - an unapproved follow-up
- **Only the original advances:** only the unchanged original pair advances.
- **No repair:** report-only operations repaired nothing. The pool files were byte-identical after every refusal.
- **Ineligible sources:** imported results with no local data stay ineligible. So do simulated, pending and no-signal results.
- **No candidate text** appears in receipts, the manifest, the growth record or the plan.
- **O6 (pre-existing):** a skill folder with more than `SKILL.md` can never hold an incumbent, on either pin.

### 3. Plan and materials

8 probe checks pass on each Python.
- **Discovery disabled:**
  - The original and linked previews make 0 agent calls and write 0 data files, even with a due maintenance review.
  - Ordinary `init` stays gated.
  - Non-Brief previews are refused.
- **Case split:** 13 case files under a fixed 10-trial rule give 6 applicable cases, 4 outside and 3 reserves.
  - The sign test needs at least 6 wins.
  - The all-ties lower bound is shown as a warning, not a block.
  - The formal linked init blocks when a blocker exists. Otherwise it prints the warning and freezes only unique cases (11 in the probe).
- **Impossible threshold:** 4 applicable cases at alpha 0.05 are blocked. At alpha 0.2 they need 4 wins.
- **Large study:** 100 cases (20 applicable, 80 outside) give no warning.
- **Blocked:**
  - missing outside cases
  - too few files
  - duplicate content after renaming, whether scheduled or reserve
  - mixed or changed checker dependencies
  - a review policy that could accept failure on every sampled brief
- **Frozen starter:** a change to it makes `ab` refuse with exit 3 before any arm runs (0 new calls).
- **Replication:** each of these is blocked in the preview and nothing is frozen:
  - a reused seed
  - a repeated case
  - a changed margin
  - a missing first round
  - duplicated first-round cases
- **Harm sizing:** it stays at a 95% interval. The all-ties lower bound is identical at sign alpha 0.01, 0.05, 0.2 and 0.5.
- **Unlinked studies:** ordinary unlinked studies remain usable (a pick-scored skill, a development stand-in without cases, a snippet). `ab` runs.

### 4. Blind review and reporting

7 probe checks pass on each Python.
- **Outcomes withheld:** stand-in trials withhold the paired outcome in `ab`, in `ab --only b` and in the task runner. Each prints only the review instruction.
- **Review input:** none of these lose or invent judgments. Every trial was reviewed once, with the values as typed.
  - `review --limit`
  - partial input (an interrupt keeps only complete reviews)
  - cancellation
  - re-asking after an invalid answer
  - resumption
- **Sampling:** a sampled review waits until all trials are in and keeps its 3-brief sample across batches. An early stop draws the sample at the stopping point.
- **Single-arm runs:** they are reviewed but never counted as trials.
- **Outstanding reviews:** `--brief-report` refuses them, for the current round and the first round (exit 2, empty output). O5 covers the wording of that refusal.
- **Scorer vs export:** the scorer's `--json` and the exported report match on 27 fields, plus stage, state and harm bound, in each case:
  - positive test
  - matched replication (two rounds of 20, not pooled)
  - interrupted (interim, test withheld)
  - held (failure and exclusion counted, 5 / 3 / 12)
  - early stop (6 used, interval note)
  - stratified (by stratum, harm bound shown, incomplete paired usage noted)
- **Nothing leaks:** no names, trial or task IDs, prompts, briefs, seeds, commits or paths appear in the export. `subscription_share` is `null`. Nothing was staged or installed.

### 5. Real product surface offline

- **Generation:** `uv run --offline --frozen briefbench bench campaign --offline NEW.html` exits 0. The page is self-contained, with inlined CSS and script and no external sources.
- **Refusals:**
  - A second run is refused, and the file is unchanged.
  - `--estimates`, `--write`, `--view comparisons` and a non-`.html` name are refused.
  - No files are written to HOME or the data folder.
- **Snapshot:** the embedded public snapshot equals `bench/public-evidence.json`. The embedded plan equals the CLI preview: candidate `b2771211…`, version 0.2.1, two-step pick, 0 model calls.
- **Desktop, loopback copy (local mode):**
  - Host selection updates the invocation.
  - The example loads.
  - Copy falls back to selecting the text.
  - Literal marking works: missing and new values, removal, limits (240 characters, 20 marks, empty selection), stale marks dropped on edit, Clear, and the page-hide reset.
  - Pasted or loaded markup stayed inert.
  - Brief navigation works.
- **Plans and reports:**
  - The two valid plans and five valid reports render. A plan with markup in its warning shows that markup as inert text.
  - Malformed, mixed, mismatched, oversized and wrong-format files are refused, and the last good file is kept.
  - Clear works and nothing is stored.
  - D2 shows on check-scored round cards.
- **Local return (actual aggregates):** the `e6827b3` CSVs plus a synthetic review give 102 entries, 126 rows and 22 excluded rows.
  - Recovered counts appear for F08, F10 and H01/I01.
  - O2 provenance labels appear on rows and comparison cards, including F08's earlier counts.
  - The evidence download is identical to `bench/public-evidence.json` before and after the local return.
- **Phone, 375 px:** Brief and Compare have no horizontal overflow. A reload empties the text, marks and selection.
- **Hosted mode:** a non-loopback host name and a `data:` page show only the read-only example.
- **Direct `file:` opening:** the page boots in local mode and requests only the file and its own download blob, with no exceptions.

### 6. Scope

- **Python lines:** 20,617 on the pin against the 20,625 ceiling, and 20,618 on the baseline, so a net change of −1.
- **Identical on both pins:**
  - the template hashes (requests and judge)
  - the answers hash
  - the render versions
  - `bench/public-evidence.json`
  - the screening log
  - the Brief folder hash `b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8`, with LF endings and no CRLF in the folder
- **Interactive protocol:** its hash changes from `0778f9e7` to `a43dc566`, because `cli.py` and `treatments.py` changed. An old-protocol pool is refused at freeze and left byte-identical, with no retrofit.
- **Clean state:** both checkouts are clean at their exact commits, including ignored files. See the deviations.

## Findings

| ID | Severity | Summary |
| --- | --- | --- |
| D2 | Low (display) | Check-scored round cards turn "· 95% low … high" into "· 95 pp low … high" (`site/app.js:1280`). The harm-check line on the same card keeps "%". |
| O5 | Low (wording) | `--brief-report` says "Complete briefbench review" while `review` says to wait for the remaining trials, or that sampling cannot select single-arm runs (`cli.py:1429`). The refusal itself is safe. |
| O6 | Informational, pre-existing | A skill folder with more than `SKILL.md` cannot hold an adopted incumbent. |
| O7 | Informational | A trailing newline in the frozen manifest is tolerated; content changes are refused. |
| O8 | Informational, environment | Temporary folders under an agent CLI's private scratch area make the stand-in tests fail, by design. |
| O9 | Informational, tooling | The browser pane opens files as `data:` URLs, which is hosted mode. Direct `file:` was therefore checked in headless Chrome. |

## Deviations

- **Bytecode cleanup.** Bytecode left in `src/briefbench/__pycache__/` was removed after a dry run: 31 files in the pin and 24 in the baseline. It came from suite subprocesses and one isolated-mode hash command.
- **Temporary preview entry.** A loopback preview entry was added to a local launch configuration. The file was restored byte-identical afterwards, and the server was stopped.
- **Headless Chrome.** It was used only for the `file:` check.
- **Probe corrections.** Some probe assertions were corrected and rerun before their final pass. The final counts, on both Pythons, are reported.
- **Order scope.** The pin's own handoff text asks for host checks and source preparation. This order limits the work to offline checks, so none of that was done.

## Unavailable

- The two native-Windows share-mode tests could not run on this macOS host. No troubleshooting was attempted.
- The real host, account, subscription share and efficacy are outside this order.

## Decisions for Computer A

- Whether to fix D2, and how. One option is to apply the "pp" replacement only to the numbers, so the "95%" label stays as it is.
- Whether the O5 message should repeat the reason that `review` gives.

Nothing else is open. No gate is accepted here. H and U stay locked and I stays closed.

## Scope and privacy

- **Returned:** only this file and the two declared artifacts.
- **Kept local:** probe files, logs, synthetic reports, the generated page and the local progress log. They were not returned.
- **Not in these files:**
  - raw prompts, responses or study files
  - private reports or logs
  - account details, personal information or secrets
  - machine paths
  - executable files or archives
