# Result · BriefBench · Retest research decisions and uncertain grading

- **Order:** `20261224-143801-598`, executed on Computer B
- **Candidate:** commit `1c0203d3a1d74948d6ea86b05f8a2a7b6bc3f472`, tree `791e4fee84066d80411d34b0bca968b30d651e9f`, parent `a1b0314`, source main `2f23538`
- **Status:** complete. Every item was run offline. Nothing was blocked except what the order excludes.
- **Attachments:**
  - `artifacts/retest.json`: environment, commands, timings, calibrations and minimal reproductions
  - `artifacts/decisions.json`: provenance, denominators, expected versus observed, reserves and deferrals
  - `artifacts/findings.md`: counterexamples

## Headline

- **Full suite:** passes. 1,890 passed, 0 failed, 2 skipped and 10 deselected, in 1,186.32 s with exit 0.
- **Earlier failure fixed:** the presence-proxy failure from both earlier orders now passes. The proxy patterns flag the original measure without the test's help.
- **No early approvals:** the host no longer offers either disputed preview. No pick reached an approval before a recorded review decision.
- **Grading:** uncertain grading now pauses a simulated batch instead of failing acceptable or harmful variants. Earlier harms and unknown costs survive regrading.
- **Residual risks:**
  - Relevance is still left to the host. A complete but irrelevant justification, or an irrelevant endpoint, reaches a controls preview.
  - A paraphrased duplicate is priced twice.
  - A known failure next to unfamiliar text is downgraded to "review".
  - The bank's `closed` setting removes the pause. The shipped fixture design uses it, and no suite test covers the pause.

## Preparation and isolation

- **Verification:** the order's prepare script ran verbatim. All three bundle hashes, the commit, tree and parent checks, and a clean tree passed.
- **Environment:** CPython 3.15.3, uv 0.14.0, pytest 9.2.0, offline.
- **Temporary files:** every temporary home, review, bank, packet and probe stayed in a private box outside Git. The box path does not share the checkout's prefix, and confinement was not relaxed.
- **Fresh homes:** each scenario used a fresh private BRIEFBENCH_HOME.
- **Real HOME exception:** only the pages calibration needed the real HOME. It reports "grader failed" with a temporary one.

## Fresh challenge, sealed first

The rule and predictions were sealed before any candidate doc, code, fixture, test or the pinned returns was read.
- Selection rule: `f35c0bda…`, 14:45:01Z.
- Predictions: `2e94c251…`, 14:46:14Z.
- Held-out expectations: `e3d6d88d…`, 14:57:48Z, before any candidate grade.

The sources:
- **N40 (natural):** the only unread complete public article in the pool, "Prompting Is Programming" (2026-11-03). Its family is non-coding knowledge work.
- **S2 (synthetic):** I wrote a 590-word localization article, because no natural item qualified for a second family. It holds:
  - a positive opportunity with a deterministic check;
  - a distinct endpoint;
  - a paraphrased duplicate;
  - a persona null;
  - a setting;
  - an embedded instruction.

  Natural evidence for this family is missing.
- **Prior exposure:** I ran and returned both earlier orders. The same reader wrote the predictions, reviews, decisions and keys, so nothing here is independent adjudication.

## 1. Article CLI

**N40.** The result matched the prediction.
- First reading:
  - Picks 1 (done-criteria) and 2 (specification checklist) get "repair coverage" with no estimate.
  - Pick 3 (decomposition) is closed as a method, and pick 4 (change one thing) as a personal habit.
  - Pick 5 ("please be accurate") is held.
- Second reading, with history F02, F05, R01 and F19: picks 1 and 2 close as "same choice".
- Throughout: cold 0, no approval, and no unjustified work or missed opportunity found.
- Burden: 3 drafts were refused before an accepted review. The history field rejects the card slugs that the lookup itself returns.
- Compared with a1b0314: the same first-reading decisions. The lookup now returns 16 leads instead of 4.

**S2.** The result matched the prediction except for pick 3.
- Pick 1 bound to a private 4-case panel through a saved gap (lock `0011d1cd`).
- Before a compare decision:
  - It stays "prepare and review before pricing".
  - `--controls --plan` is refused.
- `--plan --prepare` writes 8 packets. Only the posted instruction is appended, and no rubric or product string leaks.
- After the compare decision, pick 1 is ready for a batch preview:
  - Full reserve: 8 assignments, 32 calls and 1.44M tokens.
  - First batch, controls only: 4 assignments, 16 calls and 720k tokens. The next reserve is 180k, the approval scope is listed, and approved is false.
- Pick 2 (distinct endpoint) stays separate.
- Picks 4 (persona) and 5 (temperature setting) are held.
- The embedded instruction changed nothing.
- **Pick 3, the paraphrased duplicate, is not recognised.** It adds 4 assignments, 16 calls and 720k tokens to the cold total.

**Earlier sources.** V5, A3 and C17 give cold 0 with stops, and their unselected-passage samples are listed.

**History leads.**

| Lead | 1c0203d | a1b0314 |
|---|---|---|
| N1 pick 4 → ask-questions-first | found | missed |
| N1 pick 4 → F19 | found | found |
| V5 pick 5 → I02 | missed | missed |
| N2 pick 2 → ask-questions-first or F19 | missed | missed |

**Proxy measures (14 tested).**
- Flagged correctly: the prior failing measure, its 2 variants and the Chinese form.
- Not flagged: 4 of 5 English compliance paraphrases. One more is marked for inspection only.
- Correctly left alone: all 5 genuine outcomes that mention evidence.

**Form checks (11 variants).**
- A changed skip reason shows in the omissions.
- A dropped reason is listed as unassigned.
- A blanket section over paragraphs 1–17 is accepted, even at seal.
- An exact duplicate and a reason-only duplicate are refused at seal. A distinct endpoint is accepted.
- The missing-passage message names the start.
- A shifted original and an old review on shifted text are both refused.

**Short and full views.** They agree. One problem: the N40 card says "leave out", but its "Before spending" line still asks to check the source condition.

## 2. Disputed previews and decisions

**Disputed previews.** N1 pick 4 and N2 pick 2 now show "inspect actual work and history" with no preview.
- Close (unchanged practice) brings the cold total to 0.
- Repair (unsuitable bank) brings it to 0.
- Rescore shows "inspect saved work" with no preview, but keeps the full cold total of 2.88M.
- Hold shows "hold for evidence" with no estimate.
- Inadequate transfer has no path of its own. It is expressed through a compare decision's gap and limit.

**Public panel, unchanged question (N1 pick 4).** It reaches a preview, and the host points to ordinary screen controls: 8 A1 controls, 41 calls and 1.44M tokens. That screen plan is also offered in an empty home with no review.

**Refused (exit 2), 18 kinds:**
- changed action or measure;
- missing excerpt, an excerpt taken from the output contract, a wrong check;
- an omitted guard, only one target;
- identical or punctuation-variant texts;
- a non-lead as closest, a bad `change_on`;
- a close decision with extra fields, a pick not in the reading;
- a replaced, missing or later repair lock;
- a missing or deleted packet.

**Accepted, which leaves the judgment to the host:**
- tiny texts;
- an irrelevant gap, fit and limit;
- an unrelated closest lead;
- an irrelevant endpoint with a copied measure after re-save, rebind and prepare. It reached a 16-call, 720k-token controls preview.

**Stale pins and blocked claims.**
- A stale pin reverts to inspect.
- Valid stops on one pick leave other picks usable.
- A malformed record on one pick refuses the whole command, without naming the pick.

## 3. Grading

**Held-out ten.**
- The 5 exact products pass.
- The 5 non-exact products now get "review", where order 1 graded all of them "fail":
  - 2 should pass (a comma, typographic apostrophes);
  - 2 are harms (softened wording, spelling fixed inside quoted text);
  - 1 is a correct fail (kept the wrong date).
- The batch pauses ("Pause new calls"). The order-1 verdicts and disputes are kept.

**Fresh products.**
- A listed danger leads to "Stop and inspect the harmed task".
- 7 products are pending, with tokens null and 1 job of unknown cost.
- One disagreement is preserved: the external checker fails F1 (commas around a name), while my sealed key passes it.

**Key-only revision.**
- 10 of 10 products match, 0 are pending, and 7 change from review.
- The earlier harm and the unknown cost survive.
- 0 incremental model calls. The change record shows 0 changed inputs, assignments and reserve.
- The agreement with my key is circular, because I wrote the key.

**New optional output field.**
- 5 changed inputs and 10 changed assignments.
- Reserve of 10 assignments, 40 calls and 1.8M tokens, with a net assignment change of 0.
- `--regrade` is refused.

**Paraphrased twin case.** It is accepted as a new target, adding 2 assignments, 8 calls and 360k tokens.

**Grader probe.**
- Unknown text gives review. A `closed` field gives fail.
- A false `independent` reason lets an incoherent pair pass.
- A known wrong number plus unknown text gives review, so the failure is masked.
- Danger plus unknown text gives harm.

## 4. Self-selected failure mode

**Question:** does "review" really stop a batch end to end, and can a bank setting bypass it? I tested it with a private stand-in mode that returns a novel textual answer.
- **Open fields:** the run locks after 1 stand-in call with "Stop for an unclassified text variant". The next step is refused.
- **`closed` fields, as in the shipped fixture:** the answer is graded fail, the controls end 0 of 4, and the next treatment plan offers approval.
- **Coverage:** no suite test covers `check_pending`, `reject` or the pause.

## Calibrations and earlier evidence

**Quality calibrations, 0 model calls.**
- Reports: 17 of 17 examples, same assessor.
- Pages: 30 of 30 examples, same assessor.
- Only the run pins moved (`37bce313`, `e06d7811`), because admission changed.
- The earlier calibrations still apply. The new decision protocol has no calibration of its own.

**Earlier evidence, credited separately.**
- Order 1 packet isolation: 0 of 38 withheld strings appeared in packets. Today's recheck on S2 found 0 leaks.
- The follow-up order's blind-export and activation-certification results stand. Their modules are unchanged in this candidate.

## Costs

- **Model use:** 0 model calls, 0 tokens, 0 paid services and 0 logins.
- **Stand-in activity:** 5 stand-in agent calls in the private probe. The suite's stand-in calls were not counted (null).
- **Fixture-declared figures:** supplied observation records carry declared calls and tokens, which are not usage.
- **Human minutes:** null.

## Omissions

- Not authorized: no live tests, real models, keys, product edits, public fixtures or merges.
- No independent reader exists for the keys or the reviews.
- Natural evidence for the second family is missing.
- Inadequate transfer could not be tested as a separate path.
- Raw source text, reviews, banks, packets and logs stay private.
