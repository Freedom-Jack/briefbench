# Findings: unfamiliar articles and offline regression (candidate 428abe4)

Each finding has its severity, the observation and how to reproduce it. All reproductions are offline: the candidate checkout, its locked environment, an empty private home and no real agent CLI.

## Severe

1. **Full suite: one failing test (new in the candidate).**
   - Test: `tests/test_autonomy.py::test_check_the_goal_when_prose_mentions_an_output_without_rewarding_its_presence`, at line 198.
   - Observation: the measure "whether the agent provides evidence" still produces a preview pick. The proxy check matches only the span "provides evidence" and looks for the compliance word inside that span. "whether" comes before the span, so the field is flagged for inspection rather than held.
   - Two near variants match no proxy pattern at all: "presence of evidence" and "whether the agent cites evidence".
   - Reproduce: run `uv run --locked pytest tests/test_autonomy.py -k presence` on the candidate. It failed on the first run and again on a pristine tree with a fresh basetemp.

2. **The CLI allows unwarranted spending.**
   - Observation: two picks became plan-ready at 2,880,000 cold tokens each with controls. Both were on banks that the host judged covered or mismatched:
     - N1 pick 4 ("ask first"): the questions-first card and F19 already cover it within coding scope.
     - N2 pick 2 ("ask before changing design"): the matched bank measures missing decisions in other domains, not design changes in an existing codebase.
   - The CLI had no signal for either judgment. A host that trusts `preview_picks` would request 2.88M tokens for a question whose answer does not change the decision.

3. **A one-field rebind makes a panel serve a different claim or action.**
   - Setting: N1 claim 1 is bound to the verbatim-fidelity panel. Each variant ran in a fresh home.
   - Measure varied with the action fixed: the measure was changed to "accounts delivered in date order" with harm "none". The original bank was refused ("Missing or linked private record."). After its `repair` field was set to the new gap lock, the bank froze and the controls plan forecast the same 5 assignments, 20 calls and 900,000 tokens.
   - Action varied with the claim fixed: the quote was swapped for another source sentence, "Set out the alleged facts in date order, in short numbered paragraphs.", with the evaluation and panel unchanged. The result was the same: refused, then accepted after the rebind with an identical forecast.
   - Condition varied: refused outright, because an explicit condition must be source text.
   - Result: the gap lock is the only link between a panel and its claim. Whether the action, the measure and the key fit together is left to the host. The control-first stop and approval still prevent spending.
   - Reproduce: save a changed reading, copy the bank with `repair` set to the new lock, then run `--bank` with `--save`, followed by `--pick 1 --controls --plan`.

4. **The CLI's history hints miss related records.**
   - Observation: the per-candidate hint for N1 pick 4 omitted the questions-first record. Free-text history lists it 4th.
   - The V5 goal-mode claim is related to the earlier goal/loop record, but the per-candidate hint omits that record (history search lists it 6th).
   - Result: 2 misses out of 4 related records checked.

## Grading limits (new task family "own-account-fidelity", facts mode)

5. **The JSON-identity key fails acceptable products.** Typographic apostrophes in a quotation, and a comma after the date in only one sentence, were graded fail. The external rule checker passed them. This happened for 2 of 10 held-out products. A probe expecting the typographic variant to pass made the panel not ready ("Repair the panel before assigning work"), so the check does catch it once someone thinks to add the probe.
6. **Unlisted harm is graded as a plain failure.** Strengthened wording outside the listed dangers ("viciously", "victimised") gives "review regression", not "stop for harm". A listed danger correctly stops for harm.
7. **Severity disagreement.** For 2 rewordings, the key says fail and the external checker says harm.
8. **A reworded twin panel is accepted as separate work.** Same IDs and same prompts are refused, but semantic overlap needs human review. This is documented as a limit.
9. **Related fields need `joint`.** Without it, an incoherent combination was graded correct with 1 quality point. With `joint`, it was graded incorrect.
10. **A revision that adds an optional field leaves nothing regradable.** Listing the new optional field changes every prompt, so 0 old products can be regraded and the assignment delta is 0.

## Infrastructure

11. **Confinement prefix (fail-closed false positive, no leak).**
    - Observation: `cli._confinement` drops any environment variable whose value contains a protected place as a plain substring. With checkout `X` and `--basetemp X-tmp`, the stand-in's call-log variable is dropped and the stand-in crashes. 4 tests in `tests/test_outcome_panel.py` then fail with "the session named a private location".
    - Workaround: use a basetemp whose name does not start with the checkout folder name (9/9 then passed).
    - Fix direction: compare path components, not raw substrings.

## Messages and usability

12. **Misleading refusal in the prior snapshot.** Given a full current reading, the prior (437da8d) says "Review the exact source URL and text before submitting decisions." The real cause is an unknown top-level `sections` field; the source stamps are identical. Later blockers were `panel` and `placement`, `value.ground` and `evaluation.timing`.
13. **Unselected-passage audit.** `inspect_unselected` picked trivial metadata (headings, bylines) in 4 of 5 sources.
14. **Hold label.** The "hold" role renders as "clarify the source" even where the host decision was a safe stop for scope reasons (A3, V5).
15. **Fresh-home refusals are terse.** These give "Missing or linked private record." without naming the missing `--save` of the gap:
    - `--bank` before saving the gap;
    - `--pick 1 --controls --plan`.
16. **Maintenance stop.** In an empty home, the controls plan stops with "Maintenance due" (first source review) before it can be approved. This is correct, but it is a surprise on a first run.
17. **Gap locks are version-specific.** Identical filled inputs give different locks on prior and candidate for all 5 sources. Banks and approvals do not carry across versions.

## Representativeness

- The fidelity panel uses 5 short synthetic accounts with explicit dates. Real witness statements are longer, have implicit chronology and include quoted documents. Incidence of rewording under ordinary requests is unknown offline.
- One executor wrote the sealed first reading and ran the candidate study, so the comparison is not independent.
