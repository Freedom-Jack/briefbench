# RESULT — Filtering decision and privacy paths, final targeted check

- **Order:** 20261225-051155-1519, executed by Computer B.
- **Status:** complete.
- **Tested:** commit 6c7fd1bb71474457703bc8a3df820721444c78a1, tree 9ed47ecce1f2f4db90fa494736ff409520919d8e. This was the order helper's prepared snapshot, verified at that commit and tree and clean before the run.

## Run
- **Invocations:** 1. A launch marker outside Git guarded against a second attempt. Nothing was repeated, collected separately or expanded.
- **Tools:** CPython 3.15.3 (cached uv-managed), uv 0.14.0, pytest 9.2.0. Dependencies came offline from the lock: six packages, including a local build of the project.
- **Command** (the fresh temporary folder outside Git and the data home is shown as `<box>`):
  ```sh
  export UV_OFFLINE=1 UV_PYTHON_DOWNLOADS=never
  uv sync --locked --python 3.15 --offline --no-python-downloads
  uv run --locked --python 3.15 python -m pytest -v -rs --tb=short -m "not live" --basetemp "<box>/pytest" tests/test_filtering.py tests/test_filter_review.py tests/test_research_decisions.py::test_one_second_look_keeps_an_unexamined_method_and_bulk_omissions_visible
  ```
- **Duration:** pytest reported 4.31 s. The whole script ran from 2026-12-25T05:19:02Z to 05:19:07Z.
- **Exit:** 0. 25 collected, 25 passed, 0 failed, 0 skipped, 0 errors, 0 deselected.
- **Counts by file:**
  - tests/test_filtering.py: 20 passed. 9 functions; one is parametrized over 12 mutations.
  - tests/test_filter_review.py: 4 passed.
  - tests/test_research_decisions.py: 1 passed (the selected node only).

## The five new test functions (all observed PASSED)
New means absent from the earlier candidate 476fb67, whose test names were recorded during the previous order. No revision comparison was run.
1. `test_filtering.py::test_a_constraint_keeps_the_question_without_forcing_a_finding_or_a_trial`: PASSED
2. `test_filtering.py::test_a_finding_changes_the_next_step_without_answering_the_question`: PASSED
3. `test_filtering.py::test_context_crosses_a_dropped_passage_without_exposing_text_or_manufacturing_a_method`: PASSED
4. `test_filtering.py::test_discarded_leads_are_bounded_separate_and_do_not_imply_transfer`: PASSED
5. `test_filter_review.py::test_blind_return_distinguishes_a_gap_from_a_finding_or_dismissal`: PASSED

The other 20 cases are pre-existing and all passed.

## Assessment by question (engineering only)
Read from the test code and the relevant product code, read-only. These tests use small synthetic documents through the offline CLI, with no model calls.

**1. Unresolved constraint versus low value.**

Exercised:
- A pick can carry a `gap` with one of four kinds (transfer, resources, adoption, authority) and a non-blank resume note instead of a check or stop. Such a pick is **held**, not closed: no question, no cold assignment, and the gap kind kept in the summary.
- Combining a gap with a stop is rejected.
- A missing or empty gap, a blank resume or an unknown kind is rejected.
- A gap together with a check becomes an active first priority. The resume note appears only in the private explanation card.
- A gap plus a finding stays held.
- In the blind return, the gap kind and the held group are recorded without the finding. Reporting a held pick as closed, an unknown gap kind, a stage changed to stop, a task origin, or a removed gap each raise an error.

Untested assumptions:
- whether readers choose gap or stop correctly on real sources;
- whether four kinds are enough;
- how a held gap is later resumed, beyond the explanation card.

**2. Missed context without invented choices.**

Exercised:
- When a skipped passage sits between two task picks, the sealed reading reports the two adjacent pairs as offsets only, and gives no evidence leads at seal.
- The final summary suggests no second look and no leads, closes both picks as task, and creates no work priority.
- The pre-existing second-look test, also run here, shows an unexamined method pick being offered for inspection by span. Four bulk omissions are reported as one group, with spans sampled for three of them.

Untested assumptions:
- behaviour on long real documents;
- whether readers act on adjacency hints;
- whether sampled omission spans are representative.

**3. An unchanged check with a finding returns to a decision.**

Exercised:
- Adding a finding while keeping the sealed check unchanged marks the pick as checked. It sets the next action to "resolve the finding" in both the agenda and the work priority, and tells the host not to repeat the check. The question stays open and is not answered.
- This holds after the candidates are reordered.
- Changing the check's seek text instead reverts the action to "check the proposed evidence", without the checked mark.

Untested assumptions:
- whether a change to the flip text alone counts as a change (the test alters only seek);
- what a valid resolution must contain.

Context: in the previous order (candidate 476fb67, real articles), picks with a finding and an unchanged check stayed at "check the proposed evidence". This repair targets exactly that path. That earlier observation was not re-run here.

**4. Private details kept out of public output.**

Exercised:
- Every non-explanation CLI result in these tests is asserted free of a private sentinel marker, and so are the review packet, the blind-return row and the discarded-leads result.
- Results also report no approval and zero model calls.

Untested assumptions:
- The check is literal and marker-based. It would not catch paraphrased or partial leakage.
- Hashes and spans of short private strings are published by design. Spans are offsets into the source, and hashes of short known strings could be guessed.
- Files written to the data home, and logs, are not inspected.
- The explanation card deliberately contains private text. Its local-only status is assumed, not tested.

## Contrary evidence and limitations
- **Recall of evidence leads.** The discarded-leads function matches by word overlap (words of three or more letters, plus Chinese character pairs, weighted by rarity). The new test checks that leads are bounded at three, distinct, separate from findings and task picks, and free of private text. It does not check recall.
  - In the previous order's real-article readings, the project's lookups missed obviously related records worded differently (role prompting versus an expert-persona record).
  - That is consistent with lexical matching, and these tests cannot detect it.
- **Synthetic tests.** All tests are synthetic and short. They show that the product validates and routes the new fields consistently. They do not show that real readings use the fields well.
- **Gap versus stop.** The distinction depends on the reader's judgment. Nothing here measures it.

## Unexpected use or side effects
- None beyond the authorized invocation.
- As expected for this command, uv created the environment and pytest created its cache inside the prepared snapshot. The user's checkout was not touched.
- No network access except Work Orders transport, no model or agent calls, no product edits.

## Omissions
- No other checks, regressions, articles or revision comparisons were run, as the order required.
