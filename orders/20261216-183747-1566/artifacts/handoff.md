# Handoff · order 20261216-183747-1566

Repair of R1, R3, M1, M3 and M5, plus independent offline verification. Zero live calls. No real agent CLI, model, account or network beyond Git transport was used.

## Labels used in this file

- **Synthetic:** produced here by stand-in agents on constructed records, in a temporary HOME and data folder.
- **Inherited:** behaviour already present in the source pin, or a result reused from the accepted record of order 20261216-165822-1858. It is not caused by this patch.
- **Independent:** a check written and run here against the patched copy. Its expectation was stated before the run.

## 1. Application checks

| Check | Result |
|---|---|
| Source and baseline pins resolve | 3e79e87287cf3c333e175206b1af7a18062a2cc8 and 47b7ca0a682567e52fd48f3752bc4ad032f4ba42 |
| Ancestry | The baseline is an ancestor of the source, 3 commits apart |
| Patch on a clean export of the source | `git apply --check` passes, then applies |
| Patched bytes | All 9 files match the tested copy byte for byte |
| Encoding | UTF-8, LF only, 0 carriage returns, ends with a newline |
| Paths | Only permitted paths (list in RESULT.md); the new test file is included |
| Python line budget | 20,615 before, 20,623 after; budget 20,625 unchanged; no check weakened |
| Net code lines by file | scripts/bench.py +11, scripts/screen.py −1, src/briefbench/interactive.py −1, src/briefbench/treatments.py −1 |

Patch lineage: the probes ran on a first patch build. The returned build differs from it only in docs/bench.md: one paragraph was moved so it no longer splits an existing paragraph, and one sentence documents the M5 wording. Every code and test file is byte-identical between the two builds. The full suites ran on the returned build.

## 2. Hash lineage

| Item | 47b7ca0 | 3e79e87 | Patched |
|---|---|---|---|
| Interactive protocol fingerprint (first 12 hex) | 17d515dcd10b | e96d7601afc7 | 5f5605dc0cd5 |
| Answer fingerprint | 86d7d4a365e0 | 86d7d4a365e0 | 86d7d4a365e0 |
| Request fingerprint | 7ff3a18e74a7 | 7ff3a18e74a7 | 7ff3a18e74a7 |
| Manual interface digest matches the pinned value | yes | yes | yes |
| Shipped Brief folder digest | b2771211b6b8 | b2771211b6b8 | b2771211b6b8 |

The protocol fingerprint covers interactive.py and treatments.py, so the patch changes it. The answer and request fingerprints are unchanged: the patch changes no packaged request or answer.

## 3. Environment labels

- macOS 26.7.3 on arm64.
- CPython 3.11.17 and 3.14.8, both already cached; nothing was installed.
- uv 0.13.16 with `--locked --offline`; pytest 9.2.0.
- Each full suite ran in its own checkout, virtual environment, HOME, data folder, temporary folder and bytecode prefix, isolated from the probes.

## 4. Targeted before and after

"Before" means the source pin plus the new tests only. "After" means the source pin plus the patch.

| Fix | Before | After |
|---|---|---|
| R1 | A package holding an ordinary `.DS_Store` reads as empty, so the selection or daily pair fails | Read as the same package; the metadata file is never copied |
| R3 | `bench: paired session experiment changed since it was frozen` | Names the differing fields, or says records or manifest are missing or damaged; states that records are unchanged and nothing ran; gives the cold estimate for the requested arms; names `--pool` as a separately approved study |
| M1 | Every approval prints `init daily-study ...` | `init daily-<first 12 hex of the frozen candidate> ...`, distinct per increment |
| M3 | A new manifest with `daily: null` prints nothing about the daily pair | `Daily Brief · not frozen for this pool · only the research pair above is available`; legacy manifests without the field stay silent |
| M5 | `questions 4, resolved False` on a failed arm | `questions 4 attempted, answered 3, resolved False`; legacy rows without answer records read `answered unknown` |

New and changed tests: 10 failed and 2 passed before; all passed after. The touched and related test files gave 176 passed after the patch. The full suite found one existing test that conflicts with R1 (section 7).

## 5. What each fix does

- **R1** (`treatments.brief_files` and a local helper `_names`). The reader skips only an ordinary, unlinked regular file named exactly `.DS_Store`, at package root or inside `agents/`. A directory, link, `.ds_store`, `._SKILL.md`, `.DS_Store.bak` or any other entry still makes the folder unreadable. The interface bytes, the 150-line limit and the folder digest are unchanged. Packages are written from the returned map, so metadata is never copied. Existing metadata in the user's folders is left in place.
- **R3** (`interactive_screen` and two adjacent helpers, `arm_tokens` and `pool_refusal`). The refusal stays exit code 3 for plans and for `--yes`. The estimate uses the same calculation as a fresh plan. It never creates, switches or mixes pools. It never relaxes the mismatch on execution and does not mention bypassing a usage stop.
- **M1 and M3** (`brief_followup`, `render`). The printed preview name is built from the frozen candidate. A new manifest with `daily: null` gets one disclosure line, with no guessed reason. Reports create no draft and no file. Portable exports are produced before this step, so they are unchanged.
- **M5** (`interactive.report` only). The attempted count still includes over-cap turns. The answered count is the length of the existing private per-question answer list, so a skipped answer counts as answered. Metering, transport, validation, retry, stored records and the cap are untouched.

## 6. Independent verification

All rows are synthetic unless marked otherwise. Each row is one line in verification.csv.

**R2 and the selected installation.** For each layout the selected copy, the daily base and the pool's daily incumbent were the same bytes:

- an installed body that differs from the checkout;
- two installed locations (the first wins);
- the second location only;
- a standalone package;
- a supported linked installation.

For an unsupported layout (an extra file), the daily base is null, the follow-up offers no daily pair and nothing falls back to the shipped copy. In every layout the research incumbent is the shipped copy and the growth base never includes local text. An explicit skill path selects that folder. The installed copy is never modified.

**Stale approval.**

- A new installation between review and approval is refused with exit 2 and "Daily Brief has moved". Nothing becomes active.
- Bytes that change during the confirmation (checked at function level) give the same refusal, with no active folder, no marker and no temporary leftovers.
- After the bytes are restored, approval succeeds and both historical reports still open (exit 0).
- An older approval presented after a newer increment is refused with exit 2.

**Competing approvals, two separate processes.** Exit codes were 0 and 2. There is exactly one winner and the active folder matches it. There is one marker, the folder holds only `SKILL.md` and `agents/openai.yaml`, and no temporary files are left. The loser is refused only after typing `adopt` (M2, below).

**Markers, partial files and rollback.**

- A changed decision marker gives exit 3, "Daily Brief or its approval changed". Restoring it gives exit 0.
- Restoring the earlier exact package selects the earlier copy.
- With the interface removed from three review folders, staging gives exit 3 and completes nothing.

**R1 end to end through the CLI.** After an approval, `.DS_Store` was placed in the active folder and in its `agents/` folder. Selection still returns the approved digest. The next pool gets a daily pair with a distinct preview name, and that preview runs. The next increment is approved. The metadata files remain only where they were placed. The checkout is unchanged. The two-round daily test also places metadata in the active folder, the daily base, the candidate, the growth copy and every review folder.

**R3 old against new.** A pool was frozen and run under the baseline pin with six A1 arms (6 synthetic calls). Under the patched source, each of these exits 3 with "frozen under a different protocol: protocol_sha256":

- the A1 plan (cold estimate 1,080,000 tokens for 6 arms);
- the A1 plus B1 plan (2,520,000 tokens for 12 arms);
- the A1 run.

No call was made and the ledger was unchanged. Under the same pin, a rerun plans "0 missing arms". In the focused test, an edited worker version is named as well, damaged or missing manifests are reported as missing or damaged, restoring the manifest gives 0 missing arms, and a new `--pool` plans 180,000 tokens, the same figure as a fresh plan.

**Actual panel holds and reuse.** Synthetic records on the real frozen six-task panel:

| Reviewed misses | Outcome |
|---|---|
| 0 | Held, exit 2, 0 calls, 0 new rows |
| 1 | Held |
| 1 plus a complete-request ID or an unknown ID | Held; neither raises the count |
| 2 | Candidate plan for 12 arms, 2,520,000 tokens, 0 new A1 assignments |

Cold plans: A1, A1 plus B1, A1 plus B2, and all three came to 6, 12, 12 and 18 arms, with 1,080,000, 2,520,000, 2,160,000 and 3,600,000 tokens. None made a call. Repeating a completed request plans 0 arms and leaves the rows unchanged. In the gap rule, a protected edit and a legacy row without protected status both do not qualify.

**Preparer and worker attribution.** Stand-in sessions on the actual entry point:

| Turn pattern | Line |
|---|---|
| Skipped answer | `questions 2 (Brief 1, worker 1)`; answer lists recorded empty |
| Multi-question | `questions 3 (Brief 1, worker 2)` or `(Brief 2, worker 1)` |
| Over-cap, copy | Failed, `questions 4 (Brief 2, worker 2)`, with 2 recorded answers: the worker's two-question turn would pass the shared allowance, so neither of its questions was answered |
| Over-cap, ordinary | Failed, `questions 4 attempted, answered 3` |

The focused tests run on both available worker transports. The requester-session form could be reached only by forcing a requester role that the study does not enable. It was not run, because the order forbids enabling an unsupported requester role.

**Changed interface.** The copy plan is refused with exit 1 ("B1 requires the exact released Brief 0.2.1 package"). The ordinary plan still runs. No call is made.

**CLI, docs, interface and evidence.**

- Help exits 0 for `bench`, `bench interactive`, `init` and `score`, and lists `--copy-brief`, `--max-tokens`, `--pool`, `--retry`, `--reviewed-miss`, `--variant`, `--daily`, `--from-screen`, `--preview`, `--adopt-brief` and `--stage-brief`.
- The changed documentation commands match the help. The changed paragraphs add no links.
- The manual interface digest matches the pinned value.
- The daily evidence keeps its shape: `growth.daily` is true, the stages are test then replication, and `next` is "maintainer review".

## 7. Full offline suite and the one regression

Both interpreters ran the returned build, each once and isolated:

| Interpreter | Passed | Failed | Skipped | Deselected | Seconds |
|---|---|---|---|---|---|
| CPython 3.11.17 | 1,052 | 2 | 2 | 10 | 920 |
| CPython 3.14.8 | 1,052 | 2 | 2 | 10 | 978 |

- The two skips are Windows-only share-mode tests. The deselected tests are live tests.
- Each checkout still showed only the 9 patched files afterwards, with no ignored files.
- The reused baseline suite (47b7ca0, previous order) had 1,044 passed, 2 skipped and 10 deselected.

**Regression caused by R1 (independent).** Both failures are the two cases of `test_formal_brief_review_requires_verified_costs_fidelity_and_frozen_bytes` in tests/test_score.py, at the same line:

- It touches `.DS_Store` in the private review copy that `score --stage-brief` checks, and expects staging to be refused.
- The order requires R1 to ignore an ordinary `.DS_Store` in review copies as well, so staging now succeeds and the assertion fails.
- The same test passes on the unpatched source.
- tests/test_score.py is outside this order's permitted paths, so the patch does not change it.

**Companion change: verified, not in fixes.patch.** In a scratch copy of the patched tree, both cases pass with this change:

```diff
-    extra = target / ".DS_Store"
+    extra = target / "notes.txt"
     extra.touch()
     assert stage()[0] != 0
     extra.unlink()
+    (target / ".DS_Store").write_bytes(b"Bud1")
+    assert stage()[0] == 0
+    (target / ".DS_Store").unlink()
```

The change keeps the check that any unexpected entry refuses staging, and fixes the R1 rule in place. The test's later assertions still hold: a local edit is refused and kept, and a changed source is refused.

If review copies should instead stay strict, R1 would need a separate strict comparison in the staging route. That route is outside this order's scope. Computer A decides which way to go; see RESULT.md.

## 8. Inherited observations

- **Actual conflict, read-only.** The existing six-control pool on this machine has the 47b7ca0 protocol fingerprint. Both 3e79e87 and the patched source refuse it through the R3 path. Under the patch the refusal now names the field. Pools frozen on 3e79e87 are also refused by the patched source, because the patch changes the fingerprint. No pool was opened for writing.
- **Earlier probes rerun on the patched copy.** 22 passed and 1 was not run (the requester-session form above). The differences from the accepted record are expected:
  - R1 cases now pass instead of failing closed.
  - R2 now uses the installed copy as the preview baseline.
  - Stale approvals are refused earlier, with exit 2 instead of exit 3 after the prompt.
  - The preview name changed (M1).
  - The failed-arm wording changed (M5).
- **Message change from the source pin.** When the shipped Brief differs from the frozen copy, the daily preview is still refused (exit 2, no calls). The message is now the generic "Expected an unchanged, completed local article pool and its private study pair." instead of the daily-controls message. The cause is in `cli._screen_pair` in 3e79e87, which the patch does not touch: the check against the shipped copy now also runs for daily previews, before the daily-specific message. The same case gives the same result on the unpatched source.
- **README.md** still shows `init daily-study`. That file is outside the permitted paths.

## 9. Reported by impact only

- **M2.** With two competing approvals, the "Daily Brief has moved" check runs after the loser has typed `adopt`. Impact: one wasted confirmation. There is no partial state and no second winner.
- **M4.** The confirmation answer is trimmed like every other prompt: `  adopt  ` approves, `Adopt` and `no` refuse, and an empty answer stops. Impact: surrounding spaces cannot block an intended approval. No other answer approves.
- **M6.** The build-system range `uv_build>=0.12.23,<0.13.0` excludes the cached uv 0.13.16. Impact: each offline sync prints a warning and builds with uv's integrated backend. Sync, import and the suites still succeed. No toolchain work was done.

## 10. Offline command placeholders

```text
git -C SOURCE_CHECKOUT apply --check fixes.patch
git -C SOURCE_CHECKOUT apply fixes.patch
HOME=TMP_HOME BRIEFBENCH_HOME=TMP_DATA TMPDIR=TMP_DIR UV_OFFLINE=1 \
  uv sync --locked --offline --python PY
HOME=TMP_HOME BRIEFBENCH_HOME=TMP_DATA TMPDIR=TMP_DIR \
  uv run --locked --offline --no-sync pytest -p no:cacheprovider -rs
uv run --locked --offline --no-sync pytest tests/test_daily_handoff.py \
  tests/test_interactive.py tests/test_article_exchange.py tests/test_parts.py \
  tests/test_bench.py tests/test_public_site.py tests/test_architecture.py
```

PY is each cached interpreter. Stand-in agent CLIs come first on PATH, as `tests/fake_agent.py` does.

## 11. Sanitized reproductions

Each runs in a temporary HOME and data folder with stand-in agents.

1. **R1.** Approve one daily increment. Create an empty regular file `.DS_Store` in the active private Brief folder and in its `agents/` folder. Ask for the current selection. Before: no readable package. After: the approved digest, and the next qualifying pool offers a daily pair.
2. **R3.** Freeze a pool with one A1 arm. Change `protocol_sha256` in its saved manifest. Run `bench interactive --pool POOL` without `--yes`. Before: "paired session experiment changed since it was frozen". After: the named field, "Its records are unchanged and nothing ran", and an estimate of 180,000 processed tokens for one arm. Corrupt the JSON instead, and the message says missing or damaged.
3. **M1.** Approve two successive increments. Before: both reports print `daily-study`. After: two distinct `daily-` names of 12 hex digits, and each preview runs.
4. **M3.** Write a new manifest with `daily: null` and render its report twice. After: one disclosure line, identical across repeats, and no new files. A manifest without the field prints nothing.
5. **M5.** Run a failed arm with a stand-in worker that keeps asking past the allowance. Before: `questions 4, resolved False`. After: `questions 4 attempted, answered 3, resolved False`. Remove the answer lists from the rows and the report reads `answered unknown`.

## 12. Review guide for future ordinary outcomes

This guide gives no authority to mark reviewed misses and draws no efficacy conclusion. It uses no A1 file or private input.

**The six cases.** These are the six frozen tasks on the claim card: three families, each with one missing-decision request and one fully specified request. For each case, read one result row per arm and attempt.

| What to report | Where it is | Notes |
|---|---|---|
| Completion | `status` (complete, failed, interrupted), `resolved` (hidden check), `failure` | Count first attempts first. Keep failed and interrupted attempts visible. |
| Protected status | `protected_changed` | Only an explicit false lets a failed ordinary check count toward the hold rule. Missing means unknown. True never qualifies. |
| Who recovered the decision | A1: `questions`, `observed_ask`, `fact_ids`. B1: `preparation_questions` (Brief), `questions` minus that (worker), `fact_ids` in order, `path`, then the private copied brief | A cited decision fact shows that the answer was received, not that it was carried. Brief gets credit only if the copy carried it accurately and the worker used it. If only the worker asked, credit the worker. Otherwise mark it unverified. |
| Redundant questions | On the three complete requests: `questions` > 0, with `fact_ids` citing facts the request already stated | Changed supplied decisions need a private diff review. No field records them. |
| Costs | Per-role turns, known and unknown tokens, recorded seconds; total questions; interruptions (turns that asked) | Recorded seconds are role turn time, not wall clock. |
| Uncertainty | Unknown tokens, missing `fact_ids`, self-reported activation, unknown allowance movement | Keep each one unknown. Never fill it in. |

**Worked synthetic examples.** The rows are invented and show field values only.

1. **Recoverable omission (A1, missing-decision request).** `status complete`, `resolved false`, `protected_changed false`, `questions 0`, `observed_ask false`. A private reading shows that the work chose the other value for the withheld decision. This is a candidate for a human-reviewed miss. The reviewer decides.
2. **Downstream-only recovery (B1).** `questions 1 (Brief 0, worker 1)`, `fact_ids [[2]]`, where fact 2 is the withheld decision, and `resolved true`. The copied brief lacks the decision. Credit the receiving worker. This is not a Brief clarification gain.
3. **Implementation failure.** `questions 1`, `fact_ids [[2]]` (the decision was received), `resolved false`, `protected_changed false`. The arm got the right answer and still implemented it wrongly. This is a different failure and does not show that the missing decision explains the miss.
4. **Unverified attribution (B1).** `resolved true` and `questions 2 (Brief 1, worker 1)`, with both answer lists citing fact 2, and a copied brief that states the decision ambiguously. Alternatively, `resolved true` with `questions 0` (a correct guess), or a legacy row with no `fact_ids`. Record the result as unverified.

**Evidence gaps.**

- Requester receipts do not record the actual model.
- Legacy rows lack `fact_ids` and sometimes `protected_changed`.
- No field says which decision a question targeted. Only fact numbers, read against the private fact roles, can show it.
- The copied brief exists only in private records, so Brief credit always needs a private reading.
- Fact numbers stay out of portable exports.
- Allowance movement cannot be attributed to an arm.
- Activation is self-reported.

## 13. Limits

- Synthetic records and stand-in agents only. Nothing here measures model behaviour or efficacy.
- The requester-session transport was not exercised.
- The two-process race was run once on one machine. It does not prove the absence of other timing windows.
- Earlier records were reused only where the order allows it. The historical source, note, history, browser-grid and bulk-packaging probes were not repeated.
