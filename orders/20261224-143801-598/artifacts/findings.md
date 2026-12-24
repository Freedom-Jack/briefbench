# Findings · order 20261224-143801-598 · candidate 1c0203d

All findings come from constructed or retained offline material, run by one reader. They show what the host accepts or refuses. They do not show research quality, efficacy or savings. Each item gives a minimal reproduction in `retest.json` where one exists.

## What now works and did not before

- **The two disputed previews are gone.** N1 pick 4 and N2 pick 2 no longer offer a preview before review. Both say "inspect actual work and history". A close decision and a repair decision each bring the cold total to 0.
- **No approval before review.** Without a compare decision, `--controls --plan` is refused ("No executable batch"), and `--plan` offers only local preparation. This held for every pick tried (S2 picks 1, 2 and 3).
- **The presence-proxy test passes.** The original measure, its two variants and a Chinese form are flagged "action or format used as outcome".
- **Uncertain grading pauses.** The ten held-out products no longer get the four wrong "fail" verdicts. The batch pauses with "Pause. Check the unfamiliar wording".
- **Harm and unknown cost survive regrading.** After a key-only revision, the earlier harm is kept and so is the unknown cost (tokens null), with 0 new model calls.
- **The revision record counts its effect.** An optional new output field reports 10 changed assignments and a 10 / 40 / 1.8M reserve, even though the net size change is 0. A key-only revision reports 0.
- **The history lookup finds one more lead.** It now finds "ask questions first" for N1 pick 4.

## Counterexamples and residual risks

1. **A known failure can be masked.** A product with a known wrong number plus one unfamiliar text value is graded "review", not "fail". A definite failure becomes a pause. (R4)
2. **`closed` removes the pause entirely.** The shipped fixture design marks fields closed. A private stand-in returning a novel textual answer is then graded "fail", the controls finish 0 of 4, and the next treatment plan offers approval. With open fields the same run locks after 1 call. `closed` is also accepted on a prose field, where an acceptable paraphrase then fails. No suite test covers `check_pending`, `reject` or the pause.
3. **A false "independent" reason passes an incoherent pair.** Without `joint` the panel is not ready, which is correct. With a false `independent` reason, an incoherent pair (Paris with Germany) passes.
4. **Formally complete but irrelevant decisions are accepted.** These were all accepted:
   - texts "a/b/c/d";
   - a gap, fit and limit about seagulls;
   - an unrelated closest lead;
   - an irrelevant endpoint ("invoices sent on time") with a copied measure, after re-save, rebind and prepare. It reached a controls preview of 16 calls and 720,000 tokens. (R2)

   The checks verify form, identity and locks. Relevance is left to the host.
5. **A paraphrased duplicate is priced twice.** S2 pick 3 restates pick 1 in other words. It is not recognised and adds 4 assignments, 16 calls and 720,000 tokens to the cold total (12 instead of 8 assignments). Exact and reason-only duplicates are refused at seal. (R5)
6. **One malformed record blocks the whole reading.** A broken decision on pick 3 refuses the command for every pick, and the message does not name the pick. Valid close, hold and stale records on other picks behave well. Six different faults share one generic message ("Name the closest record or null…"), including a bad `change_on`.
7. **A blanket skip section is sealed.** One section over paragraphs 1–17 with a generic reason replaces ten specific reasons and is accepted at seal. Only the audit sample remains as a safeguard. (R3)
8. **Compliance paraphrases slip past the proxy check.** Four of five English paraphrases of "provides evidence" are not flagged, for example "share of replies that attach supporting material" and "answers that show their working". One is flagged only for inspection. None of the 5 genuine outcomes mentioning evidence was flagged, which is correct.
9. **The screen route is not gated by the article review.** `bench screen ordinary --plan` offers 8 A1 controls, 41 calls, 1.44M tokens and an approval scope, even in an empty home with no review. That can be intended control reuse. Still, "no approval before review" holds only within the article route.
10. **Rescore keeps the full cold total.** A rescore decision on N1 pick 4 shows "inspect saved work" with no preview, but the cold total stays at 16 / 82 / 2.88M. Close and repair bring it to 0. Nothing becomes executable, but the displayed total overstates the next step.
11. **Usability:**
    - The history field rejects the card slugs that the lookup itself returns ("Use a registered evidence ID").
    - The N40 card says "leave out" while its "Before spending" line still asks to check the source condition.
    - The pages calibration fails with a temporary HOME ("grader failed"). It passes with the real HOME.

## Missed or unchanged

- Two history leads are still missed: V5 pick 5 → I02, and N2 pick 2 → ask-questions-first or F19.
- Inadequate transfer has no path of its own. It is expressed through a compare decision's gap and limit, or as a repair, so it could not be tested apart from those.
- The held-out key and every expectation were written by the reader who also ran the host. Agreement after the key-only revision is therefore circular. One disagreement is preserved: F1, commas around a name. The external checker fails it; the sealed expectation passes it.
