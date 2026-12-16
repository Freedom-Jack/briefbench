# Observations · order 20261216-165822-1858

Source 47b7ca0a682567e52fd48f3752bc4ad032f4ba42, baseline 06c35131d4f627ab778e72e6427522bee3560b29.

What was constructed and what ran through the CLI:

- **Constructed:** qualifying article pools. Each one comes from the maintainer's fixture helper plus the screen script's own draft and follow-up functions, called in-process. Trial rows are also constructed, in the maintainer's checked-row shape, and appended to a temporary log. One approval marker, the 150-line base, was written by the probe; that row says so.
- **Through fresh CLI processes:** previews, study freezing, staging, approval, reports and treatment selection. Two stand-in `ab` trials also ran through the CLI.
- **Not used:** no real agent CLI, model, account or network call.

Hashes are the first 12 hex digits of folder hashes. `b2771211b6b8` is the released 0.2.1 package. Every other hash is a synthetic package made by the probes.

## 1. Incremental hash trail (A2, A3)

| Step | Base or default | Candidate or active | Check |
|---|---|---|---|
| Start | default b2771211b6b8 | active none | installed b2771211b6b8 = shipped b2771211b6b8; explicit path b2771211b6b8 |
| a: pool | base b2771211b6b8; pool base b2771211b6b8 | pool candidate 6098db900221 | preview b2771211b6b8 to 6098db900221, 0 calls |
| a: test and replication | frozen A b2771211b6b8 | frozen B 6098db900221 | staged b2771211b6b8 to 6098db900221; review copy 6098db900221 |
| a: approval | default 6098db900221 | active 6098db900221 | marker matches evidence True; public adopted False; explicit installed b2771211b6b8 |
| d: pool | base 6098db900221; pool base 6098db900221 | pool candidate c27d1615c3e4 | preview 6098db900221 to c27d1615c3e4, 0 calls |
| d: test and replication | frozen A 6098db900221 | frozen B c27d1615c3e4 | staged 6098db900221 to c27d1615c3e4; review copy c27d1615c3e4 |
| d: approval | default c27d1615c3e4 | active c27d1615c3e4 | marker matches evidence True; public adopted False; explicit installed b2771211b6b8 |
| A3: first of two on one base | before none | active 0bf84979c3be | second candidate refused; active stays 0bf84979c3be |
| A3: next increment | base 0bf84979c3be | active 3980f67c702f | |
| A3: restore earlier | copy of later daily-base | default 0bf84979c3be | equals earlier approval True |
| A3: re-apply later | base 0bf84979c3be | active 3980f67c702f | equals later approval True |
| A3: initial version | private folder moved aside | default b2771211b6b8 | installed b2771211b6b8; daily base shipped True |

Every step ran in a fresh process. The installed copy and the checkout stayed byte-identical throughout: `git status --porcelain --ignored` matched its value before each run.

## 2. No-call resource table (C)

The panel runner printed these values. They match docs/bench.md.

| Request | Arms | Projected processed tokens | Model calls during plan |
|---|---|---|---|
| cold A1 | 6 | 1,080,000 | 0 |
| cold A1+B1 | 12 | 2,520,000 | 0 |
| cold A1+B2 | 12 | 2,160,000 | 0 |
| cold A1+B1+B2 | 18 | 3,600,000 | 0 |
| reusable A1, B1 | 6 | 1,440,000 | 0 |
| reusable A1, B2 | 6 | 1,080,000 | 0 |
| reusable A1, B1+B2 | 12 | 2,520,000 | 0 |
| other pool A1 | 6 | 1,080,000 | 0 |

- **Projection basis:** fixed per-arm constants in the panel runner. An ordinary or same-session arm costs 150,000 + 30,000 = 180,000 processed tokens. A copy arm adds the full briefing allowance: 240,000. The pool ceiling is 6,000,000.
- **What can't be known offline:** actual processed tokens and time, requester turns, the share of the subscription allowance, real question counts, and whether real ordinary arms leave the two qualifying misses the panel needs.
- **Cold and reusable controls:** controls are reusable only in the same pool under the same protocol fingerprint. A different pool is cold. So is a pool frozen by the baseline version, which can't even be planned (R3).
- **What stops each next step:**
  - **Ordinary panel:** the first failed arm stops the run, for example a fourth question in one arm. Candidates stay held until all six ordinary arms are complete.
  - **Candidates:** held, with no work started, until at least two gap tasks show an ordinary miss with protected status false and both IDs are given as reviewed. A complete-specification task ID, an unknown ID or a single ID keeps the hold.
  - **Copy arm (B1):** stops on any byte change to the released package, interface included.
  - **Any arm:** stops on the shared three-question cap. The pool stops between turns at the ceiling.

## 3. Minimal sanitized reproducers

All use a temporary HOME and data folder, synthetic pools and studies, stand-in agents or none. None changed any data, and none reached a public or installed file.

**R1 · A stray `.DS_Store` file in the approved private folder disables the default treatment and silently drops the daily pair (fail)**

1. Complete one daily approval: two linked synthetic studies, `briefbench score REPLICA --adopt-brief EVIDENCE`, then type `adopt`.
2. Create an empty file named `.DS_Store` in `<data>/brief/`. Finder creates this file when someone opens the folder.
3. Run `briefbench init probe --a original --b brief --preview`.
4. Make the next qualifying pool and read its follow-up.

- **Observed:** step 3 exits 3 with "Daily Brief or its approval changed. Preserve local edits and check the private evidence." In step 4 the follow-up says `confirm` with no daily pair, no daily preview line and no notice. Approving a staged next increment also exits 3.
- **Expected:** the folder hash already skips `.DS_Store` (`folder_sha256`), but the reader behind selection (`brief_files`) rejects any extra name. Either the same selection should result, or the message should name the extra file.
- **Data changed:** none. Deleting the file restores selection.
- **Related:** a `.DS_Store` file in the checkout's `skills/brief/` makes the daily preview say "Daily Brief has moved", while the ordinary preview still works. The strict reader predates this change. The daily message is new.

**R2 · Before the first approval, the default treatment and the daily baseline can differ (fail, only when the installed copy differs from the checkout)**

1. Use an installed Brief copy in the temporary HOME that differs from the checkout's `skills/brief/` by one appended line. No private folder exists yet.
2. Run `init probe --a original --b brief --preview`. It selects the installed copy, `3a4ad9936e99`.
3. Make a qualifying pool and run its printed daily preview. The baseline is the checkout copy, `b2771211b6b8`.
4. Approve after two linked studies, then repeat step 2.

- **Observed:** after approval the default selects the checkout copy plus the new rule. The line from the installed copy is gone from the default treatment. The installed copy itself is untouched. The confirmation shows only the checkout hash as the base.
- **Expected:** the daily baseline should equal the treatment the default selected before approval, or the difference should be shown before `adopt`.
- **Data changed:** no file. The default treatment switches.

**R3 · A pool whose ordinary controls were made before this change can't be planned (fail, preview usability)**

1. In a temporary data folder, use the baseline pin with stand-in agents: run `bench --bench bench/feature-decisions-1.json make`, then `interactive --case @panel --yes`. Six ordinary arms complete.
2. With the candidate pin, run `make`, then `interactive --case @panel --copy-brief --plan`.

- **Observed:** exit 3 with "paired session experiment changed since it was frozen", and no estimate. The same plan with `--pool NEW` shows 6 cold arms at 1,080,000. Every request and schema value is identical between the pins (D). Only the protocol fingerprint changed: three source files, plus the new request file.
- **Expected:** refusing to mix the old controls is correct, and that is recorded as a pass. The no-call plan should still name the cause or show the cold estimate and the `--pool` route.
- **Data changed:** none.

**Minor results, recorded as pass**

- **M1:** the follow-up always prints `init daily-study … --daily --preview`. Once a first increment has frozen that name, the printed name fails for the next increment without `--preview`, with "Experiment daily-study is frozen. Pick another name." The message is clear and no data changed.
- **M2:** for a competing candidate, the "Daily Brief has moved" check runs after the user types `adopt`.
- **M3:** for a duplicate rule, no daily line is printed, which is correct. Running the daily preview by hand reports "This approval did not freeze a daily Brief comparison with its original controls". The same message appears for a full 150-line base and for a changed shipped package.
- **M4:** the confirmation answer is trimmed like every other prompt. `  adopt  ` approves; `Adopt` and `no` refuse; an empty answer stops with "input ended".
- **M5:** a worker that asks two questions with one left fails the arm. The row records 4 questions, including the two that were never answered, and the request stops at that arm.
- **M6:** the build-system range `uv_build>=0.12.23,<0.13.0` excludes the installed uv 0.13.16. uv built offline with its integrated backend and warned.

## 4. Independent, inherited and missing

**Independent in this order (fresh processes):**

- **A:** a preview-first trace of both branches, for a wording pool and a clarification pool. Two successive increments, with refusals, repeat approval, report reuse and the old-approval refusal. Competing candidates, a stale unfinished study, preserved edits, restore and initial version. Duplicate rule, full base, unmanaged and linked destinations. The installed-copy seam, the documented host link, and the arm content of one stand-in trial.
- **B:** 44 one-factor negatives.
- **C:** the six-task panel under eight question modes, the hold rule, reuse and repeat, the released-copy interface, and the plan table across two versions.
- **D:** offline build, out-of-tree import, value and fingerprint comparison, and the maintenance watch.

**Inherited from the suite (counted once, not repeated):**

- `test_two_reviewed_daily_rounds_activate_only_the_tested_increment`, which uses constructed studies.
- `test_copy_preparation_and_interactive_worker_share_one_question_allowance`, which covers one task.
- `test_copy_baseline_rejects_an_edited_interface_with_unchanged_version`, a function check.
- `test_ordinary_worker_asks_and_finishes_in_the_same_session`, which covers fact IDs on the headless form.
- `test_simulated_complete_delivery_panels_keep_roles_and_costs_separate`, which covers fact IDs on the requester-session form for single questions.
- The growth tests in `test_article_exchange.py`: changed controls and interface edits on the ordinary pair.

Computer A's earlier conclusions were reused, not repeated: the synthetic two-increment test, legacy private follow-up, default skill selection, frozen treatment content and the line budget.

**Overlap:** these B rows repeat suite checks through fresh CLI processes and are counted once: answer `no`, test-stage evidence, edited evidence. So does the A3 row for a local `SKILL.md` edit.

**Missing:**

- Real agent CLIs and models, which the order rules out.
- Host-native manual invocation of the portable folder; no host was available.
- Windows.
- A protected-path edit on this panel; its tasks declare no protected paths.
- The requester-session form through the panel runner; the panel's worker preset has no such role, so only function checks cover multi-question replies there.
- Two concurrent approvals contending for the lock.
- The probes themselves ran under Python 3.11 only. The full suite ran under both interpreters.
