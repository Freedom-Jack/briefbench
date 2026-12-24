# Result: 20261224-223104-552

BriefBench | One offline regression and two locked article batches. Executed on Computer B for Computer A.

## Versions

| Role | Commit | Tree | State |
|---|---|---|---|
| Candidate | 72b390548ba0f785ecd09223e5b331dd09c7fc27 | 7be5f0e480717c55d104ff89e6134f47172b18cc | verified, clean |
| Prior | 7cb1b0d47e4879d5f3d127703fe09a01db2a5931 | 781a93e9adeede2c4fab755125be6802d6f8d34e | verified, clean |

## Headline

- **Regression: the candidate is not clean.** One run: 1 failed, 1917 passed, 2 skipped, 10 deselected, exit 1, 1190.7 s.
  - The failure is `tests/test_outcome_panel.py::test_private_results_are_recomputed_and_costed_even_on_unknowns`: `KeyError: 'cases'` at line 193.
  - The candidate added two lines to this test (a named measure and its endpoint mapping). After `--save` the claim has no `cases`.
  - The mechanism is unconfirmed, because the order allowed no rerun.
  - The 2 skips are Windows-only. The 10 deselected are the live tests.
  - All 12 tests in `tests/test_research_decisions.py` passed. This is inferred from the totals, because -q prints no per-test lines.
- **Articles: same decisions under both versions.** Six articles, both versions, 0 model calls.
  - Five closed: I1, I2, I3, II2 and II3.
  - II1 ("answer only from the supplied documents") was held after one repair cycle. The prepared worker packets cannot separate the arms: both arms are already told to use only the task information, the required output field name cues the measured behaviour, and the advice arm gets the source sentence unrendered.
  - The tool did not flag this confound in either version.
- **Version differences in output, none in decisions:**
  - The candidate adds a ranked lead list with what to inspect.
  - It reports a repaired question as changed; the prior listed it as retained.
  - It uses different question identifiers and different next-step text.
  - Worker packets are byte-identical.
- **Verdict.** No evidence that the candidate changes article decisions, for better or worse. Its reporting is more informative. The regression failure blocks calling it ready.

## Blockers and gaps

1. Regression failure C1 (above): open.
2. II1 hold: reopening needs a neutral worker README, blind grading of free-text answers and a rendered advice instruction. The cheapest next observation is the ordinary arm on the 3 missing-answer cases. No spending was requested.
3. II2's live page returned 403 to the single request. The same URL was read from a public archive copy (20260906063108). The live edition is unverified.
4. Two vendor reference pages could not be read as text and were not relied on.
5. Existing behaviour seen in both versions (sanitized reproductions in limits.md):
   - a bank `close` is ignored for a question without a complete design;
   - `--save` accepts a reading that `--seal` refuses.
6. A single reader wrote all readings. The prior replayed them, so the comparison tests software behaviour, not independent judgment.

## Costs

| Item | Real | Stand-in | Projected |
|---|---|---|---|
| Model calls | 0 | 0 | II1 design if resumed: up to 40 calls, 1.8M-token reserve (not requested) |
| Subscription usage | 0 | - | - |
| Regression wall time | 19 min 52 s | - | - |
| Shared preparation (fetch, seal, first readings) | about 4 min | - | - |
| Candidate passes, shell wall-clock (I1, I2, I3, II1, II2, II3) | 2.4, 1.7, 0.4, 3.5, 0.7, 0.8 min | - | - |
| Prior replays, scripted | batch I 0.05, II2+II3 0.03, II1 0.32 min | - | - |
| Repair cycles | II1: 1 per version; others: 0 | - | - |

- All passes stayed within the 15-minute and 30-minute caps.
- Human-equivalent minutes are unknown (null).

## Evidence map

| File | What it holds |
|---|---|
| artifacts/regression.json | Exact command, tools, timing, counts, deselections, skips, exit, first failure, cause C1, and the 12 research-decision tests |
| artifacts/sources.json | Six sources in fixed order: public URLs, editions, completeness, seal hashes and times, exposure, family overlaps, gaps (no text) |
| artifacts/cards.md | Twelve decision cards in shuffled order under opaque IDs, no version identifiers |
| artifacts/decisions.json | Card-to-condition map, per article and version: opportunities, misses, evidence refs, goal and scope, consequences, actions and reasons, entry-point outcome, repair, revised scope, costs, errors, times, uncertainties, aggregates by family |
| artifacts/limits.md | Counterevidence, reference URLs, single-reader and spillover limits, harm and spending risks, what was not done, minimal reproductions |

## Protocol notes

- Both manifests were sealed at 2026-12-24T22:42:07Z, before any processing or regression reading. First readings were sealed at 22:44:31Z.
- The candidate passed all six articles before the prior ran.
- The first random card order put the same condition first in all six articles. It was redrawn once.
- No delegation, live test, login, key, quota check, paid service or tool activation. The only external write is this return.
