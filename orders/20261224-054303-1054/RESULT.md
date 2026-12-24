# Result · Final research handoff delta

Order `20261224-054303-1054`, executed by Computer B. This is a focused follow-up to order `20261224-053347-1433`, which is reported separately. Its full suite is neither repeated nor relabelled here.

## Tested commits

- **Latest:** `a1b0314b107370528766d52c72c83a7291e6a00f` (tree `8f3d5f3f…`), whose parent is `428abe490af02c23bbe04f218968aef05e0256fc`. The checkout was clean.
- **Bundles:** both verified. Previous sha256 `a48fd456…168c`; new sha256 `45ac266e…9b2d`.
- **Delta:** 9 files, +202 −50 lines, with no test files changed: `PROJECT_HANDOFF.md`, `docs/research-agent.md`, `scripts/screen.py`, and `activation.py`, `admission.py`, `arguments.json`, `research.py`, `work_reading.py` and `work_records.py` in `src/briefbench`.
- **Environment:** macOS 26.7.3 arm64, uv-managed CPython 3.15.3, uv 0.14.0 and pytest 9.2.0. The run used fresh link-free private homes, with API key variables removed and no real agent CLI.

## Status

The targeted suite is partial: 1 failed and 110 passed, in 61.93 s, exit 1. The behavioural checks are complete, with the failures listed below. Total cost was 0 model calls and 0 tokens, and no generations were requested.

## Checks

**Targeted suite.** The order's 8 test files ran from 06:26:51Z to 06:27:53Z. The one deviation is `--durations=10`, added for timing only.
- The failure is `tests/test_autonomy.py::test_check_the_goal_when_prose_mentions_an_output_without_rewarding_its_presence` (`assert not ['1']`).
- This is the same failure as in the first order. It persists even though `admission.py` changed.

**1. Seal**
- Two readings of one synthetic source were sealed:
  - A has 2 decisions and 4 skipped passages;
  - B has 3 decisions and 3 skipped passages.

  Both readings are stand-ins written by the same executor, not by independent readers.
- **Output:** the keys are approved, decisions, model_calls, next, sealed, skipped (a count) and source. None of the 9 leak probes appeared, and no prior results, tasks or private strings were returned.
- **Stored record:** it keeps every skip reason.
- **Refusals:**
  - an `initial` key or a panel field;
  - a history value ("Review each historical comparison separately.");
  - an incomplete reading;
  - foreign work;
  - `--seal` combined with `--save`, `--pick` or `--bank`;
  - `independent` equal to `initial`;
  - a changed original (reconcile or compare message, using a same-length edit).
- **Follow-up comparison:** retained [1, 2], added [3], displaced none. It found 2 diverged spans, and no claim appeared in only one reading.
- **History lookup:** the sealed reading is not among the matches (0). Resealing gives the same pin.
- **First failure:** both first seal attempts were refused with the message used for history or task routes, "Seal one complete independent reading…". The real cause was one unassigned passage in each reading.
- **A duplicated claim sealed with exit 0.**

**2. Blind work panel**
- **Retention:** `--retain` gives an evidence pin, harm "closed", cost null, an incomplete record and 6 pending.
- **Export to an empty folder:** 2 reader files of 12 tickets each, in disjoint groups. No treatment or key leaked and no model calls were made. Export to a non-empty folder was refused.
- **Accepted:**
  - vote maps in order, and a merged map: each regraded 7 products with 0 incremental calls. Both kept "stop for harm", the unknown cost and "original record contains harm";
  - an adverse reading: 1 missed control, which gave "review the scoring check".
- **Refused:** swapped files, the same reader in both groups, a ticket in the wrong file, a missing ticket, replacement products, costs, a stop flag, labels, a foreign lock, foreign evidence, an altered job ("Use either a source artifact or a verdict per frozen assignment.") and an altered receipt ("Private record hash changed."). Restoring the original receipt was accepted again.

**3. Workflow**
- **A single command:** triggered, with 2 target gains, "simulation only".
- **A full bundle (command, steps and system):** triggered, with the conclusion "The combined workflow only. No attribution to individual parts."
- **Not certified:** an omitted factor (activation unknown) and a contradictory or failed event (activation failed). In both, gains and threshold are null.
- **Refused:**
  - altered usage;
  - a duplicate run;
  - a missing part, a part not in the quote, or an extra change;
  - "together" on the command channel, or with only one change;
  - two changes without "together";
  - widened permissions without a cited part;
  - a replaced or prepended system base ("Preserve the shared base");
  - unsorted tools.

**4. Repeat of the first order's failures**
- The held-out and unlisted-harm scenarios give results identical to the first order: key brittleness, unlisted harm graded as a failure, and a severity disagreement.
- The gap lock for the same reading is `12b471bd…` here and `f2e4aff7…` on 428abe4, so locks are bound to the version. The frozen lock is `9797eeaa…`, with preview picks 1 and 4.
- The autonomy failure persists.
- The confinement-prefix evidence is reused, not rerun, because `cli.py` is unchanged.

## Evidence status

- **Passed:** all the refusals and acceptances listed above for seal, blind and workflow, plus stable resealing, export isolation, and kept harm and unknowns.
- **Failed:**
  - the targeted suite (1 test);
  - a misleading first seal refusal;
  - a duplicated claim sealed without objection.
- **Missing:**
  - skip reasons are not compared between readings;
  - there was no truly independent second reader.
- **Blocked by the order:** live tests, real agent CLIs, model calls and account reads.

## Omissions and limits

- No full regression was run on a1b0314. All readings, products and votes are synthetic, and the mock readers are deterministic.
- No core code was edited and no further assignment was made.
- Details are in `artifacts/delta.json`, and reproduction notes in `artifacts/findings.md`.
