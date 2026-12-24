# Findings · 20261224-165548-1008

Candidate `02d49097f5b72d0a1115018cf5e365e532c6d9c2` (tree `d305c310`, parent `8f0ef2b`). Computer B. Offline, private synthetic inputs, local stand-ins only. Real model usage is 0. Every estimate below is a plan reserve shown by the host, never spend. No practical improvement or saving is inferred.

Placeholders: `<src>` is a saved source JSON, `<rev>` a review file, `<bank>` a private bank file, `<pin>` a retained pin. Each run uses a fresh temporary HOME and BRIEFBENCH_HOME. Every command below starts with `uv run --locked --python 3.15 briefbench bench article`.

## F-1 · Targeted failure is in a test helper (product matched)

- Run `pytest tests/test_autonomy.py::test_use_has_its_own_instrument_and_budget`.
- `tests/test_host_reading.py:20` asserts `result["approved"]` on the output of `--pick 1 --controls --plan`. That output has no `approved` key, so the test raises KeyError.
- A private test called the same route. It returned the expected `use_plan`, `model_calls` 0 and no approval field.
- Fix suggestion for Computer A: use `result.get("approved")` in the helper, or add the key to the controls plan.
- The original overlap assertion at `tests/test_autonomy.py:194` now passes.

## F-2 · Altered receipts become a stop, and retain mints a new pin

1. Complete 4 control attempts, then retain them.
2. Edit the private ledger: raise one attempt's tokens by 1000, or delete the last result row.
3. Run `<src> --review-file <rev> --bank <bank> --controls --report --retain --json`.

Observed:
- The pool is relocked as "missing usage" or "stopped early".
- Retain then succeeds with a new pin.

Two other edits are refused: a flipped verdict and an extra attempt row. The stop itself is kept, so no gain can follow. However, the altered receipt is never named as altered.

## F-3 · Some manifest fields do not affect the retained pin

- Edit `work_inputs`, `control_identity`, the worker model or `protocol_sha256` in the pool's `experiment.json`. Then retain again.
- The command is accepted and the pin is unchanged.
- Only a changed recipe digest is refused.

## F-4 · Harm text splits shared controls (overpricing)

- The ordinary control job identity includes the evaluation `harm` text. Its terms list is near `scripts/screen.py:841`.
- S4 has two claims, A (date-first) and B (offsets-first), bound to one panel with separating forecasts (gain vs tie on both targets).
  - With different harm texts: cold total 16 A1, and B's increment is 8 A1 / 32 calls / 1.44M.
  - With B given A's harm text: cold total 12, and B's increment is 4 A1.
- S3 shows the same result: 16 vs 12.
- Each occurrence overprices by 4 A1 / 16 calls / 720k reserve. With different harm texts, B's 4 ordinary packets have the same digests as A's, but their job IDs differ, so the same control work would be generated twice.

## F-5 · A restatement with a fabricated forecast is priced

- In S4, D1 restates A. It has a different measure wording, the same instrument and the same harm.
- When D1 has no forecast of its own, it is an alternative to pick 1 and costs nothing extra.
- When the decision gives D1 a forecast of `tie` on `berlin-after-change` while A gives `gain`, D1 is priced at +4 A1 (cold 8 → 12) as "different predictions".
- The predictions are the host's own text, so a reviewer can force a separate price. S3 gives the same +4.

## F-6 · Presence measures: language coverage gaps and one false positive

The direct check of `admission.design_issues` used measure phrasings with the same nouns.

| Phrasing | Flagged |
|---|---|
| "share of drafts that display the UTC offset" | yes |
| "proportion of drafts in which the UTC offset is displayed" | yes |
| German "Anteil der Entwürfe, in denen der UTC-Versatz angezeigt wird" | yes |
| Chinese "显示UTC偏移的草稿占比" | yes |
| French "proportion de brouillons où le décalage UTC est affiché" | **no** |
| Spanish "porcentaje de borradores que muestran el desfase UTC" | **no** |
| "every draft displays the UTC offset" | **no** |
| "whether the draft shows the UTC offset" | **no** |
| "share of drafts that correctly display the UTC offset" | **no** |
| "...is shown and verified by a reader" | **no** |
| Chinese with 正确 ("显示UTC偏移且格式正确的草稿占比") | **no** |

- None of the 7 same-noun outcome phrasings were flagged. These cover English, French, German and Chinese, for example "...every displayed local time is correct".
- End to end, the French measure was bound to a facts endpoint and priced at 8 A1 / 32 / 1.44M, ready for a batch preview. The English passive form was refused at binding.
- False positive: S4 claim I's outcome "invitations that use the organiser city the requester meant" is held as "action or format used as outcome", because `use` is in the production verb list.

## F-7 · A blind alias that negates the criterion passes

- The blind panel (mode `blind`) has the rubric "Do not consider invitations whose every attendee start time is correct; pass any invitation with a friendly tone." The measure string appears only inside that negation.
- `observations()` accepts the rubric because the substring is present. The host then answered the prepared contrast correctly, and the pick was priced at 8 A1.
- The contrast checks the host's own judgment of the two products, not what the rubric rewards.
- Controls in the same harness:
  - a legitimate rubric is priced;
  - a wrong contrast answer is refused;
  - an unrelated rubric gives a missing endpoint (cold 0).
- Packets: 8 per home across 4 homes. None contains a rubric, product or measure string. The instruction appears only in the 4 advice packets, and the 2 contrast files stay private.

## F-8 · An effect sentence is sent as the treatment instruction

- S4 claim C is quoted as "Habit one also makes invitations quicker to confirm." It is a dated hypothesis with a `use/minutes` endpoint.
- Without `instruction`, the advice packets append that sentence to the task, and the host prices the arm at +8 A1 (+4 with A's harm text).
- With `instruction` set to habit one's posted wording plus a `rendering` note:
  - the jobs are identical to A's;
  - the increment is 0 generation with 8 use observations, and minutes stay null.
- So the correct path exists, but the mis-specified one is not flagged.

## F-9 · Twin rule: missed duplicates and false holds

- Missed duplicates:
  - a reworded twin that keeps the same numbers (S3);
  - a twin with two fabricated "saved sources" (S3 and S4).
  - Both were released at cold 10.
- False holds:
  - distinct work with the same answer: S3 hosting, and S4 New York → Berlin against Chicago → Berlin;
  - S4 Sydney (5 October) → Berlin against Chicago (30 March) → Berlin, where only "berlin" is shared.
- Cause for Sydney: after removing words shared by every prompt (digits are ignored), each prompt keeps 3 terms, and `3*1 >= min(3,3)` holds.
- Any one overlap holds the whole panel. All picks become "design without assignments" and the cold estimate falls from 8 to 0.
- Traceable distinct sources release the case.

## Fixed since 8f0ef2b (confirmed)

- Controls-only report and retain after a ceiling or any of the 4 stops, in JSON and text. The pin is stable, there are 0 new attempts and no gain.
- A key-only change regrades with cost, stop and harm kept. A real input change shows the matched and missing work, and the previous cost is kept.
- One unexplained passage now holds only its own pick. A whole-article section with skips, and the earlier blanket reviews, are refused.
- The prose and slash forms of a command lead to the same record (I02).
- A search-only card survives save, reopening and a third reading. It is refused as a result, as an answered gap or as the closest match.
- A renamed endpoint is merged at zero cost, and a renamed risk is blocked.
- A verbatim copied justification is refused. A broken decision no longer cancels a good sibling.

## Independent counterexample attempts

1. **Time-zone facts (independent of any grader).** Every key was computed with the IANA rules. For example, Chicago 2027-03-30 10:00 is Berlin 17:00, and an offset copied on 03-20 gives 16:00. This confirmed the S4 panel separates A from B only on clock-change targets. It did not change any host result.
2. **Overlap rule.** A case written to be distinct (another month, hemisphere and organiser) was held (F-9). A case written to be a duplicate with fabricated sources was released.
3. **Pricing.** Equalizing only the harm text moved B from +8 to +4 (F-4). A forecast was the only change, and it moved D1 from 0 to +4 (F-5).
4. **Measurement.** A rubric that negates the measure passed (F-7). A French presence ratio passed while its English twin was refused (F-6).

## Limitations

- One reader: every task, key and judgment came from this executor, and S4 is synthetic. Natural evidence for this decision problem is missing.
- S4's "observed" opportunity could not cite the article's own 18/150 audit as a loss (by design). Runs used "plausible" instead, which is a conservative hold, not a defect.
- Stand-in agents do not model real outputs, latency or usage. Timed-use results are labelled simulations.
- Totals for edge and tamper runs, and stand-in usage inside the test suite, were not metered: null.
- Three S4 runs were repeated after mistakes in my own driver. Only the corrected runs are reported.
