# Result: 20261216-033635-1911

**Status: complete.** All six checkpoints ran offline in one pass. Nothing is blocked, and no check failed.

- **Fixes verified on this pin:**
  - D2: the "95%" interval label.
  - O5: the reason given when a report is refused.
  - O6: incremental adoption with the shipped two-file Brief layout.
- **Suite:** the full non-live suite passes on both Pythons. The only skips are the two native-Windows share-mode tests.
- **New findings:** three informational observations, O10, O12 and O7 again, plus two environment notes. None is a defect against a documented requirement.

**How it ran.** The run made no model calls and used no real agent CLI. It had no account access, ran no live tests, used no subordinate agents, made no product edits or pushes, and changed no settings or permissions. HOME and BRIEFBENCH_HOME were temporary folders outside both repositories. All inputs were synthetic pools and ledgers, repository fixtures and stand-in agent CLIs. Nothing here is evidence of efficacy or human acceptance.

## Pins

| Role | Commit | Use |
| --- | --- | --- |
| Pin | `14e791146f17776060a847caf4580b19ba39e128` (the order's source branch) | All checks |
| Baseline | `9eabea16faeb7a41eec9a183d8c916a099576a58` | Differences only. Also used to write the older single-file receipts in checkpoint 2. |

- **Checkouts:** the baseline is an ancestor of the pin, which changes 20 files (+860 / −242). Both checkouts were the helper's clean detached copies at the exact commits. In both environments `briefbench` and `briefbench.cli` were imported from the pin's `src/`.
- **Host:** macOS 26.7.3 arm64.
- **Tools:** uv 0.13.15 (offline, locked), with cached CPython 3.11.17 and 3.14.8 in separate environments. Node v24.22.0 was on PATH. No agent CLI was on PATH.
- **Browser:** headless Chrome 159 with a throwaway profile. Outside DNS was mapped to NOTFOUND, every non-loopback request was intercepted, and the clipboard was replaced in the page.

## Coverage

There are 32 groups in [artifacts/verification.csv](artifacts/verification.csv), one row per environment or check group. Expected and actual behavior, reproductions and limits are in [artifacts/observations.md](artifacts/observations.md).

### 1. Offline regression

| Python | Passed | Failed | Skipped | Deselected (live) | Time |
| --- | --- | --- | --- | --- | --- |
| 3.11.17 | 1036 | 0 | 2 | 10 | 837 s |
| 3.14.8 | 1036 | 0 | 2 | 10 | 900 s |

- **Skips:** the two skips are `tests/test_platform.py` native-Windows share modes. They are unavailable here, not passed; Computer A ran them on Windows.
- **Node:** the Node site checks ran inside the suite.
- **Environment note (O11):** the repository's `.python-version` names 3.11, so uv warns when the 3.14 environment runs. The interpreter was still 3.14.8.

### 2. O6 lineage with the shipped layout

All checks below passed on both Pythons: 24 probes on synthetic pools built with the suite's article fixture.

- **Shipped layout as incumbent:** a copy of the checked-in `skills/brief` (`SKILL.md` plus `agents/openai.yaml`, hash `b2771211…`) was registered as the active incumbent.
  - Rendering before approval is deterministic. It keeps the incumbent package unchanged and copies the interface bytes into the growth package.
  - It adds exactly one condition and versions the growth draft as `0.2.1-study.…`.
  - The frozen `growth_sha256` covers both files and differs from the single-file hash.
- **Save on a qualifying local signal:** this writes exactly two files into the incumbent folder and two into the growth folder, with the expected hashes.
- **Read-only steps:** none of these changes any byte in the pool, the control pool or the fixture checkout:
  - re-rendering
  - report-only follow-up
  - replay of both ledgers
  - the pair check
  - `init --from-screen --preview` (linked; baseline `b2771211…`; candidate = growth hash; 0 calls; not frozen; no rule text)
- **Refused without repair, 17 cases:**
  - a stale checkout `SKILL.md`
  - an edited or missing checkout interface, or an extra checkout file
  - an edited or missing growth interface, or a missing incumbent interface
  - extra top-level, nested or `.DS_Store` files
  - a missing growth `SKILL.md`, or a symlinked interface
  - an edited incumbent
  - an appended article ledger or control ledger
  - changed manifest content
  - draft and record edited together

  After each refusal the files were byte-identical to the altered state. Nothing was restored or dropped, and the original pair verified again after the undo. See O10 for how the follow-up behaves on the control-ledger and manifest cases.
- **No fallback to original:** a suspended incumbent, an emptied registry or two adoptions on one date are all refused, and the preview shows no "original" baseline.
- **No promotion:** a simulation, a portable receipt without local records, and a mock-host pool are never promoted to a pair.
- **Next candidate:** on an adopted packaged incumbent it keeps the approved rule exactly once and adds one new condition. Re-adding the approved rule is refused.
- **Older receipts:** single-file receipts written by the baseline code stay verifiable read-only under their original hash, both for an original incumbent on the packaged checkout and for a single-file registered incumbent. No interface file is added. Report-only follow-up reads the old hash.
  - On the packaged checkout, an approving follow-up refuses to rewrite the receipt.
- **Staging:** the packaged candidate was staged at the end of checkpoint 3.
- **Untested link:** a real screen session and host creating the pool (simulated by fixtures).

### 3. Linked cases, replication, O5 and staging

All checks below passed on both Pythons.

- **First-test preview:** a 43-file synthetic list (41 scheduled, 2 reserves) under `fixed:41` gives 6 applicable and 35 outside cases, 2 reserves and at least 6 wins. It has no blockers or warnings, makes 0 calls and writes nothing.
- **Formal freeze:** `tasks`, `cases` and `case_strata` are stored in list order, reserves included (43 each, all unique). The study records the growth receipt, arm A = `b2771211…` and arm B = the growth hash.
- **Scoring:** matching ledgers reach `review` with `adopted` false.
  - Each of these blocks with "missing, repeated or unplanned task content": a changed task, changed case content, a relabeled group, a duplicate case, a missing `case_strata`, a blank seed, or a reserve from the other group.
  - A same-group reserve used in place of an unrun scheduled case is accepted (O12).
- **Execution binding:** `ab` refuses a task file with a relabeled group and a changed starter commit before any agent call.
- **Replication:** with its own seed and cases it reaches `maintainer review`, scored separately. These are blocked: a reused seed (in the preview), a first-round case reused in the replication, and a relabeled group.
- **Staging:**
  - The index filename equals the SHA-256 of its bytes, and the bytes are the compact `sort_keys` serialization.
  - The embedded `report` equals `score --brief-report`, with two rounds of 41 trials each and `subscription_share` null.
  - `rollback` equals the baseline. The plan commits and frozen digests match both studies.
  - `adopted` is false. Neither the rule text nor any task text appears.
  - An identical re-stage leaves the index bytes unchanged.
  - An edited review copy is refused and the edit is preserved.
  - A changed control ledger makes both report export and staging refuse.
- **O5:** see observations.md. Three states, both flags, exit 2, nothing leaked, nothing written.

### 4. Public offline page

- **Generation:** `briefbench bench campaign --offline` produced a self-contained page.
  - The embedded public snapshot equals `bench/public-evidence.json`, and the bundled plan is `b2771211…` 0.2.1 with 0 calls.
  - These are refused and leave the file unchanged: a second run, a `.txt` name, `--estimates` and `--write`.
  - Nothing was written to HOME or the data folder.
- **English and Chinese (26 checks each):**
  - D2 is fixed. Percentage points are used only for pass-rate numbers, the 95% labels are intact, time and token changes are in percent, and the subscription share is shown as unknown.
  - Early-stop, interim, pick-scored, unknown-token and plan files each render distinctly.
- **Private evidence index:** one unmixed index (first test plus replication) is accepted.
  - The candidate folder matches, including the host policy, and so does the baseline folder. The page then shows the `SKILL.md` line changes.
  - The wrong directory, an extra file, a partial copy or an edited interface each show "Cannot verify" and clear the diff. Reselecting the original folder restores it.
  - A trailing space, a renamed file, a changed rollback or mixed rounds are each rejected, and the previous result is kept.
  - Markup inside a candidate stays inert text and no script runs.
  - After the private loads, the public download is still exactly the public evidence. Clear empties the comparison.
- **Hosted and loopback (4 checks):** a non-loopback host name shows only the read-only example, with no draft tools, and refuses the index. `127.0.0.1` keeps the local workspace.
- **Network and errors:** only the file, its blobs and loopback were requested, and no uncaught exception occurred.

### 5. Draft workflow

Wide (1280 px, 17 checks) and narrow (375 px mobile, 18 checks) both passed.

- **Host switch:** switching host keeps the draft and updates the command.
- **Copying:** the draft copy is exactly the command, a space and the draft. Later answers stay out of it. The rewrite copy is only the finished rewrite.
- **Marking:** an empty selection gets guidance, and a marked passage is listed.
- **Changed text:** missing and new literals are flagged. Clicking one selects its first occurrence in the draft, or opens the answers and selects it there.
- **Blocked clipboard:** the text is shown selected instead.
- **Language tab:** it opens in a separate tab with empty fields and only the bundled plan, even after a local report was loaded in the first tab.
- **Clear all text:** it removes the text, marks and fallback, and makes no clipboard write.
- **Narrow screen:** no horizontal overflow at 375 px.
- **Sample planner (9 checks):**
  - Six cases: p 0.25, below the 10-pair minimum.
  - Six wins and 35 ties: p 0.03125, a gain, lower bound −9.89 pp.
  - One changed win: p 0.21875, no gain.
  - Six invalid count sets are refused.
  - The values match `stats.sign_test` and `stats.tango_interval`.
  - Nothing is inferred and nothing is sent over the network.

### 6. Scope and identity

- **Python lines:** 20,617 on the pin and on the baseline, a net change of 0 against the 20,625 ceiling.
- **Identical on both pins:**
  - the request, interview, rewrite, answer and nothing-asked templates and schemas
  - `templates_sha256` `f401a7eb…`, `answers_sha256` `86d7d4a3…`, judge prompt `ae180c90…`
  - `RENDER` (`skill-interview/2`) and the stand-in render
- **Brief 0.2.1:** the folder digest is `b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8`.
- **Package:** the ZIP, built twice per pin into temporary folders, has sha256 `e790bcd06995a4928940084db9e3ed732d7412bbbceeb45ae6a412e666c36d3e`. Its entries are stored and dated 1980-01-01. An independent hash of its contents equals the folder digest.
- **Published evidence:** `bench/public-evidence.json` is identical on both pins. Nothing changed under `bench/`, `claims/`, `examples/`, `skills/`, `snippets/` or `variants/`.
- **Interactive pools:** the protocol hash changes from `a43dc566` to `54703c90` because `cli.py`, `presets.py` and `treatments.py` changed. An older-protocol pool is refused at freeze and left byte-identical, with no retrofit.
- **Clean state:** after the cleanup below, both checkouts have no tracked, untracked or ignored changes, and each is at its exact pinned commit.

## Findings

| ID | Severity | Summary |
| --- | --- | --- |
| D2 | Fixed | The check-scored round cards keep "95% CI" and use pp only for the numbers, in English and Chinese. |
| O5 | Fixed | Report export and staging now give the actual queue, pending-sample or single-arm reason. |
| O6 | Fixed | The shipped two-file layout is carried through rendering, saving, replay, preview and staging under one full-folder hash. Older single-file receipts stay verifiable. |
| O10 | Informational | `brief_followup` uses the in-memory manifest and result it is given. On-disk control-ledger or manifest-content changes still produce its private pointer, but every formal path refuses them. |
| O12 | Informational, design question | Scoring accepts a same-group frozen reserve in place of an unrun scheduled case. |
| O7 | Informational, seen again | Whitespace-only manifest changes are tolerated. Content changes are refused. |
| O11 | Environment | The `.python-version` pin to 3.11 makes uv warn when the 3.14 environment runs. |
| O8 | Environment, deviation | Ignored bytecode was written into the checkouts and then cleaned. |

## Deviations

- **Bytecode cleanup:** suite subprocesses and one isolated-mode hash command wrote ignored `src/briefbench/__pycache__/` folders into the checkouts. A dry run showed that this was the only ignored path, and it was then removed from both checkouts.
- **Probe corrections:** some probe and browser expectations were corrected and rerun before the final pass:
  - the follow-up behavior that became O10
  - the round-card p-value rounding (`0.0313`)
  - reading a closed `<details>` hint
  - the language-tab baseline, which is the bundled plan

  The final counts are reported.
- **Headless Chrome:** it was used with a loopback page server that ran inside the test process. The desktop browser pane was not used.

## Unavailable

- The two native-Windows share-mode tests could not run on macOS. No troubleshooting was attempted.
- These are outside this order: a real host, an account, the subscription share, efficacy and human judgments.

## Decisions for Computer A

- **O12:** should scoring require that a scheduled case failed or was excluded before a reserve may replace it, or is the current "any frozen case once, same group" rule intended? If it is intended, the docs could say so.
- **O10:** is the screen session's own control-receipt check enough, or should `brief_followup` also reread the shared control ledger and the manifest file?

Nothing else is open. No gate is accepted here. H and U stay locked and I stays closed.

## Scope and privacy

- **Returned:** only this file and the two declared artifacts.
- **Kept local:** probe files, logs, synthetic reports and indexes, the generated page and the progress log. They were not returned.
- **Not in these files:**
  - raw prompts or responses
  - candidate text, trial logs, or private study or evidence files
  - account details, personal information or secrets
  - machine paths
  - screenshots, archives or executables
