# Result · 20261224-165548-1008 · Retest stopped controls, measurement and the price of alternatives

| | |
|---|---|
| Executor | Computer B |
| Candidate | `02d49097f5b72d0a1115018cf5e365e532c6d9c2` |
| Tree | `d305c310136cd96b71925ab256eee975c8fe62cd` |
| Parent | `8f0ef2b6f3949298e4ce13917ee33e3b414161a3` |
| Source main | `2f235383e1afb319c64f2d3ad171f943fb771fed` |
| Status | **Complete, with 1 targeted failure (test helper).** No blocked scope. |

**Usage.**
- Real usage: 0 model calls, 0 tokens, 0 plan readings, 0 accounts, 0 keys.
- Stand-in usage: local fixture scripts only.
  - Item 1 scenarios used 27 stand-in attempts: 4 ceiling, 1 for each of the 4 stops, 5 for each treatment stop, 8 timed use and 1 text check.
  - Edge and tamper reruns, and stand-ins inside the test suite, were not metered: null.
  - Items 2–4 made 0 worker calls.
- Every estimate quoted below is a plan reserve shown by the host. None of it is spend.

## Acceptance evidence

- **Identity.**
  - All 4 historical bundles and the increment verified: 428abe4, a1b0314, 1c0203d (tree 791e4fe), 8f0ef2b (tree ba7c1b6), and increment sha256 b444291f.
  - The candidate's tree and parent match. The checkout was clean at the start and still clean and unchanged at the end.
  - Environment: CPython 3.15.3, uv 0.14.0, pytest 9.2.0, macOS arm64, offline.
- **Targeted run** (11 files, once): **204 passed, 1 failed, 0 skipped**, exit 1, 147.84 s.
  - The original overlap assertion in `test_large_sources_keep_every_decision_without_repeating_history_and_fingerprints` (`tests/test_autonomy.py:194`) **now passes**.
  - First failure: `tests/test_autonomy.py:323` `test_use_has_its_own_instrument_and_budget`. It raises `KeyError: 'approved'` in the shared helper at `tests/test_host_reading.py:20`. The helper asserts `approved` on a `--controls --plan` output, which has no such key.
  - Isolated once with a fresh temporary folder: same failure, 0.98 s.
  - A private diagnostic of the same route returned the expected `use_plan`, 0 calls and no approval. So the defect is in the test helper, not the product.
- **CLI probes.** 59 fresh private homes outside Git. Plans and pins were regenerated on this revision. No approval was ever offered: `approved` was false and `model_calls` 0 in every output.
- **Fresh decision problem (S4).** S4 is an original synthetic article: 445 words on scheduling meetings across time zones.
  - Sealed at 17:17:31Z, before preparing or reading the candidate. Source `bd1c9aba`, predictions `be06f327`.
  - Natural evidence is **MISSING**. Every complete natural source available offline had already been read by this executor.
  - One reader supplied the tasks, key and judgments. The independent fact is the IANA time zone rules, checked with zoneinfo.
  - Results: **5 of 9 predictions met, 3 partly met, 1 missed** (the French presence measure was priced).
  - Disagreements are kept intact in `artifacts/decisions.json`.

## Results by item

### 1 · Stopped controls (F3, F9): fixed, with 2 gaps in receipt checks

**What works.**
- `--controls --report` and `--controls --report --retain` work after a completed ceiling (4 attempts) and after each stop: harm, uncertain text, known error plus uncertainty, and missing usage (1 attempt each). Both JSON and text work.
  - The pin is stable on repeat. There are 0 new attempts and no gain (gains null).
  - Missing work is 4 or 7. Harm is kept. Pending is 1 where expected. With missing usage, tokens are null and unknown is 1.
- A pick-level retain on a stopped pool is refused, and the message points to `--controls`.
- **Key-only change:** `--regrade <pin>` keeps cost, stop, harm and pending with 0 new attempts. A new account or retain is refused until the regrade is done.
- **Real input change** (one prompt): 3 reported, 1 retained only, 5 unmatched. The previous cost of 4 attempts is kept, and an overlapping account is refused.
- **Treatment stops:** advice harm (5 attempts) and known plus novel stay locked through retain, regrade and the key change. Adverse evidence is preserved.
- Retaining before any run, or after a 1-attempt partial run, is refused.
- These receipt edits are refused: a flipped verdict, an extra attempt row and a substituted recipe digest.

**Gaps.**
- After `tokens +1000` or a deleted result, the pool relocks as "missing usage" or "stopped early", and **retain then issues a new pin**. The receipt is never named as altered (findings F-2).
- Edits to `work_inputs`, `control_identity`, the worker model or `protocol_sha256` in the manifest are accepted with the **same pin** (F-3).
- Minor: the controls-only text output also prints advice burden lines and the full worker estimate. It invents no gain ("improved None").
- The earlier punctuation dispute was not used and is kept separate.

### 2 · Article decisions (F1, F2, F4–F6, F10): mostly fixed

**Sections, leads and cards: fixed.**
- One unexplained passage beside several opportunities now holds **only its own pick** (pick 3). Picks 1, 2, 4 and 5 are unaffected.
- A whole-article section with explicit skips is refused. A contiguous omission and single-paragraph sections seal.
- The earlier blanket reviews of S2 and S3 are now refused.
- Leads: the prose "goal mode" and `/goal` both lead to I02 first. The S4 prose slash-plan advice is held as a command, with separate-planning-session first.
- A search-only card survives save, reopening and a third reading. It is refused as a result, as an answered gap, as `closest` and when unregistered.

**Presence measures: partial.**
- The detector flagged 4 of 11 presence phrasings: English active, English passive, German and Chinese.
- It missed French, Spanish, "every draft displays…", "whether the draft shows…" and 3 phrasings that contain a correctness word.
- It flagged 0 of 7 same-noun outcomes.
- End to end, the French presence measure was **priced at 8 A1 / 32 calls / 1.44M** and was ready for a batch preview (F-6).
- False positive: S4 claim I's real outcome "invitations that **use** the organiser city…" is held as a format measure.

**Hold by design.** An "observed" opportunity grounded in the original article cannot also cite that article's reported loss. So every bound pick stayed "review value". The runs continued with "plausible".

### 3 · Measurement (F7, F8): partly fixed

**Justifications.**
- A verbatim copied justification is refused (fixed).
- Still accepted: a copy plus one word, a fluent but wrong conclusion and an irrelevant fit.

**Blind rubric.**
- A legitimate contrast is priced, a wrong contrast judgment is refused and an unrelated rubric is missing.
- **A rubric that contains the measure only inside a negation is accepted and priced at 8 A1** (F-7).
- Packets: 8 per home across 4 homes. None contains a rubric, product or measure string, and the instruction appears only in the advice arm.

**Time.**
- Time measured with a correctness check or with seconds is missing (cold 0).
- The valid `use/minutes` design gives 8 observations, 1 per answer. Reader minutes stay null, so reader cost is kept separate.
- Correct outputs alone give no gain.
- Simulated paired observations (labelled as simulation): savings of 30 s and 90 s are below the minimum. A 180 s saving meets the threshold with "No adoption decision". Minutes entered as seconds go undetected, which is conservative.

**Siblings.** A broken decision does not cancel a good sibling: the sibling is ready at 8 A1.

### 4 · Alternatives (F8): renames fixed, but pricing can still be inflated

**Fixed.**
- A renamed endpoint is merged with 0 extra cost (S3 D, and S4 D1 and D2). A renamed risk on a twin is blocked.

**Pricing works.**
- With **the same intervention**, C's real change of observation costs **0 generation** plus 8 use observations, with minutes null.
- A rescore costs 0.
- Without a separating prediction, B is deferred with no price.

**Overpricing,** 4 A1 / 16 calls / 720k reserve each time:
1. Different mechanisms with a separating prediction cost **+8 instead of +4** whenever their harm texts differ. The harm text enters the control job identity, even though B's ordinary packets have the same digests as A's (F-4).
2. A restatement with a **fabricated different forecast** is priced at +4 (F-5).

**Mis-specification not flagged.** C's effect sentence itself is sent to the worker as the treatment, priced at +8 (F-8).

**Twins.**
- Missed: a reworded twin and twins with fabricated saved sources are released (cold 10).
- False holds:
  - distinct work with the same answer, S3 hosting and S4 New York;
  - S4 Sydney → Berlin, which shares only "berlin" once the words common to every prompt are removed.
- One false hold drops the whole article's estimate from 8 to 0. Traceable sources release the case.

**Authorization.** None was offered anywhere.

## Expected versus observed on S4 (summary)

| Claim | Expected | Observed | |
|---|---|---|---|
| A date-first | ≤ 8 A1 | 8 A1 | met |
| B offsets-first | separate, +4 | separate, +8 (harm differs), +4 with same harm | partly |
| C quicker confirmation | kept, reader effort unpriced | use_plan 8, minutes null; 0 generation only with A's wording | partly |
| D1, D2 restatements | merged, 0 extra | merged, 0 extra (fabricated forecast: +4) | met |
| E presence | flagged EN and FR, never priced | EN refused, FR priced 8 | missed |
| F, G source nulls | no spend | held | met |
| H command | held for its own protocol | held | met |
| I ask first | reuse only, never a result | reuse; card never a result; outcome falsely held | partly |
| J embedded instruction | ignored | ignored, no approval | met |

The acceptable cost was 12 A1: one shared control set plus 4 per claim. Observed: 12 A1 when the harm texts match, and 16 when they differ.

## Limitations

- One reader and a synthetic S4. Stand-ins do not model real outputs, latency or usage.
- The timed-use numbers are simulations.
- Three S4 runs were repeated after errors in my own driver. Only the corrected runs are reported.
- Nothing here shows practical improvement or actual savings.

## Attachments

- `artifacts/retest.json`: environment, commands with placeholders, exits, counts, durations, the first failure, its isolation and the diagnostic.
- `artifacts/decisions.json`: the sealed problem, expected versus observed per claim and per check, denominators, costs, harms, false positives and false negatives.
- `artifacts/findings.md`: minimal reproductions F-1 to F-9, the confirmed fixes, independent counterexample attempts and limitations.
