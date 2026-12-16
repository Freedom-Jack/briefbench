# Observations: 20261216-033635-1911

Pin `14e791146f17776060a847caf4580b19ba39e128`. Baseline `9eabea16faeb7a41eec9a183d8c916a099576a58`, used only for differences.

Every check ran offline. Inputs were synthetic pools, synthetic ledgers, repository fixtures and stand-in agent CLIs. HOME and BRIEFBENCH_HOME were temporary folders outside both repositories. No check here measures efficacy or stands in for human acceptance.

**Status words used below:**
- **passed:** the check ran and behaved as expected.
- **failed:** the check ran and did not.
- **simulated:** the check exercised a fixture or stand-in instead of the real component.
- **unavailable:** the check could not run on this host.

No check failed.

## Earlier findings rechecked

### D2: the "95%" label on check-scored round cards (fixed)

- **Expected:** pass-rate changes and their interval bounds are in percentage points. The "95%" interval label stays as it is.
- **Actual (passed):** in English, a check-scored stratum line reads `+100 pp · 95% CI … pp … … pp · p = 0.0313`. In Chinese it reads `+100 个百分点 · 95% 置信区间 … 个百分点 … … 个百分点`.
  - Neither language shows "95 pp" or "95 个百分点" anywhere.
  - The harm line reads `95% lower bound -9.89 pp · cleared`.
  - Time and token changes stay in percent, for example `+10% median · 95% CI …% … …%`.
  - A pick-scored net preference stays in percent, with no "pp".
  - The footer says that the subscription share is unknown.
  - An early-stop card shows "Futility stop. Intervals are descriptive only.", has no p-value, and marks the harm bound "descriptive only".
  - An interim card shows no effect or test.
- **Reproduce:**
  1. Generate the page with `briefbench bench campaign --offline NEW.html`.
  2. Open the Brief tab and load a synthetic first-test plus replication `--brief-report` file under "My Brief comparison". Do this once in English and once with `?lang=zh`.

### O5: the reason given when a report is refused (fixed)

- **Expected:** `score --brief-report` and `score --stage-brief` give the same reason as `review`.
- **Actual (passed):**
  - With a review queue, both say `Complete briefbench review --experiment …`.
  - With a pending sample, both say `… (2 so far) …`.
  - With a single-arm run under a sampling policy, both say `… paired-trial sampling policy …`.
  - In every case the exit code is 2 and stdout is empty.
  - stderr contains no outcome words, task text, facts or data-folder path.
  - No `brief-review-*` or `brief-evidence-*` file is created. The data folder listing is unchanged.
- **Reproduce:** use stand-in experiments with 3 trials, with `--review-sample 3` and 2 trials, and with `--review-sample 3` and one `--only b` run. Then call both flags.

### O6: incremental adoption with the shipped two-file layout (fixed)

- **Expected:** a registered incumbent that has the shipped layout (`SKILL.md` plus `agents/openai.yaml`) can be carried through these steps under one full-folder hash:
  - rendering before approval
  - saving after a qualifying signal
  - replay
  - `init --from-screen --preview`
  - staging
- **Actual (passed):**
  - The copy of the shipped folder hashes to `b2771211…`. The single-file hash of the same `SKILL.md` is different.
  - Rendering twice before approval gives identical drafts. The incumbent package is unchanged, and the growth package keeps the exact interface bytes.
  - The frozen `growth_sha256` covers both files.
  - After the signal, the incumbent and growth folders hold exactly those two files, each with its expected hash.
  - Report-only follow-up, replay, the pair check and the preview change no byte. The preview makes 0 calls, freezes nothing and does not contain the rule text.
  - Staging copies both files. The index names the incumbent hash as the rollback.
- **Reproduce:** copy the checked-in skill folder into a fixture root. Register it as the active incumbent. Build the article pool with the suite's `_growth_fixture`. Then run the screen follow-up, `cli._screen_pair` and `init NAME --from-screen POOL --preview`.

## New observations

### O10: the follow-up trusts the manifest and result it is given (informational)

- **Expected:** a changed shared control ledger, or changed content in the pool manifest, blocks the pair.
- **Actual (passed, with a nuance):**
  - Called directly with the session's in-memory manifest and a qualifying result, `brief_followup` still reports the private growth pointer. It changes no file. It does not reread the shared control ledger or the manifest file.
  - Each of these rereads both and refuses:
    - the pair check
    - `init --from-screen` and its preview
    - `score --brief-report` and `score --stage-brief`
  - A changed article ledger is caught by the follow-up itself, either as an error or as "check private study record".
- **Untested link:** in a real screen session, the session's own control-receipt check runs before the follow-up. That session was not exercised end to end here.
- **Reproduce:** after a successful follow-up, do either of these, then call `brief_followup` again with the original in-memory manifest, and then `_screen_pair`:
  - append `{}` to the control pool's `log.jsonl`
  - change `limit` in the pool's `experiment.json`

### O7: whitespace in the frozen manifest (informational, seen again)

- **Expected:** whitespace in the frozen manifest is tolerated, and content changes are refused.
- **Actual (passed):** appending a space and a newline to `experiment.json` leaves the pair accepted with the same receipt. A content change is refused.

### O12: scoring accepts a reserve in place of a scheduled case (informational, design question)

- **Expected:** not specified. The docs say only that the first N cases are scheduled and the rest are reserves.
- **Actual:**
  - In a linked first test, one scheduled case was left unrun and a frozen reserve from the same group was run instead. The scorer accepted this with no blocker.
  - The same swap with a reserve from the other group is refused ("missing, repeated or unplanned task content").
  - Nothing requires that the scheduled case failed or was excluded before a reserve is used.
- **Reproduce:** in a linked first test with 41 scheduled cases, give the 41st trial the task and case hashes of the second reserve, which is in the same group.

### O11: uv warning on the 3.14 environment (environment)

- **Expected:** the 3.14 run uses Python 3.14.
- **Actual (passed):** the repository's `.python-version` names 3.11, so `uv run --no-sync` prints "Using incompatible environment". The interpreter and import check still report 3.14.8, with the package imported from the pinned `src/`.

### O8: bytecode written into the checkouts (environment, deviation)

- **What happened:** the suite's subprocesses wrote ignored bytecode into the pinned checkout. So did one isolated-mode (`-I`) hash command against both checkouts. `-I` ignores `PYTHONDONTWRITEBYTECODE`.
- **Cleanup:** the files were removed after a dry run. Only ignored `__pycache__` files were involved.

## Gaps and limits

These links were covered by fixtures only:
- **Real screen session and host:** the article pool came from the suite's synthetic receipts. A real host and agent never ran.
- **Real folder picker:** Chrome received directories through its automation interface, not through a person using the system dialog.
- **Clipboard:** it was replaced by an in-page stand-in, so the system clipboard was never touched.
- **Native Windows:** the two share-mode tests were unavailable on this macOS host.

Not attested here: efficacy, subscription percentages, human fidelity judgments, and adoption or release. H/U stay locked and I stays closed.
