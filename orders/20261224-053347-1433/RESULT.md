# Result · Unfamiliar articles and offline regression

Order `20261224-053347-1433`, executed by Computer B.

- **Candidate:** `428abe490af02c23bbe04f218968aef05e0256fc` (tree `f6f93715`).
- **Prior snapshot:** `437da8d0a0938cfc715a622c87f61aecea965ad6` (tree `30f8b3f5`).
- **Bundle:** sha256 `a48fd456…168c`, verified.
- **Prerequisite:** `2f23538`. Main itself was not tested.

**Environment:** macOS 26.7.3 arm64, uv-managed CPython 3.15.3, uv 0.14.0, pytest 9.2.0 and Chrome 159.0.8154.113. The run had no real agent CLI and made no model calls. API key variables were removed. The account home was left untouched.

The machine-readable details are in three files:
- `artifacts/offline.json`: tests, quality checks and targeted checks.
- `artifacts/decisions.json`: sources, decisions, the new task family, snapshot comparison and costs.
- `artifacts/findings.md`: counterexamples, with steps to reproduce them.

## Severe issues first

1. **The full suite does not pass: 1 failed, 1,889 passed, 2 skipped and 10 deselected, in 1,118 s, exit 1.**
   - Failing test: `tests/test_autonomy.py::test_check_the_goal_when_prose_mentions_an_output_without_rewarding_its_presence` (line 198).
   - The failure reproduced on a pristine tree with a fresh basetemp.
   - Cause: the proxy check looks for the compliance word only inside the matched span ("provides evidence"). In the test, "whether" comes before that span, so the field is flagged for inspection instead of held.
   - Near variants ("presence of evidence", "whether the agent cites evidence") match no proxy pattern at all.
2. **The CLI let two picks become plan-ready, each costing 2,880,000 tokens with controls.** The host judged both unwarranted:
   - N1 pick 4 ("ask first"): already covered by the questions-first card and F19.
   - N2 pick 2: priced on a bank that measures a different kind of decision.

   Nothing in the CLI signals either judgment.
3. **A panel can serve a different measure or action after a one-field rebind.**
   - The verbatim-fidelity panel was accepted for a changed primary measure ("accounts delivered in date order") and for a swapped action ("Set out the alleged facts in date order…").
   - Each happened once the bank's `repair` field was set to the new gap lock. Both gave the same forecast: 5 assignments, 20 calls and 900,000 tokens.
   - Without the rebind, both were refused, and a changed condition was refused outright.
4. **History hints missed 2 of the 4 related records checked**: the questions-first record and the goal/loop record.
5. **A confinement false positive.** `cli._confinement` strips any environment variable whose value contains a protected place as a plain substring. A basetemp named `<checkout>-tmp` therefore makes 4 outcome-panel tests fail with "the session named a private location". It fails closed and nothing leaks. A different basetemp name avoids it (9/9 then passed).

## Coverage and counts

**First checkpoint.** The selection rule was sealed at 05:55:26Z (`79b8678a…`). The first reading was sealed at 06:00:10Z: reading `2ec7e56a…`, fingerprints `58d51619…`, seal `f2ca9642…`. Both were sealed before any candidate document, decision, task or fixture was opened.
- The same executor did the reading and the study, so the comparison is not independent. Its earlier knowledge of the project is declared.
- The cost ceiling was frozen at that point: control-first previews only, and at most 12 paired trials per claim in any hypothetical live study.

**Sources.** There were 4 held-out sources from 3 families and 1 separate challenge source:

| Source | Family | Words | Paragraphs | Claims | Outcome |
|---|---|---|---|---|---|
| N1 | Community (public body) | 2,341 | 85 | 14 | Pick 1 repaired → frozen → costed control-first preview. Pick 4 closed by the host. |
| N2 | Community (practitioner) | 1,421 | 64 | 5 | Saved. Pick 2 held by the host. |
| A3 | Academic preprint | 12,116 | 579 | 3 | Safe stop. |
| V5 | Vendor documentation | 3,587 | 86 | 5 | Safe stop. |
| C17 | Challenge (anecdote) | 208 | 12 | 3 | Safe stop with no batch and no question. |

- The rejected positions are logged with their reasons, and so is the challenge source's replacement (the first choice was behind a bot-check page).
- **Item 1 counts:**
  - 5 supported opportunities;
  - 2 missed opportunities, both history misses by the CLI;
  - 2 cases of unwarranted spending that the CLI allowed;
  - 5 avoidable corrections that were my own input errors refused by the CLI, plus 2 catches by the host;
  - 0 unavoidable user questions, 0 missing permissions and 3 safe autonomous stops.
- One unselected passage per source was re-examined. In 4 of 5 sources, `inspect_unselected` chose trivial metadata.
- **Item 2, new task family "own-account-fidelity".** It has 5 synthetic cases: 2 targets, 1 boundary and 2 guards. Each case has a key with 2 variants, 1 listed danger and 1 imitation, and every construction probe passed.
  - **Repair:** the "Missing shared work" gap was closed, giving frozen lock `93a7078f…`.
  - **Costed preview:** the cold cost is 10 assignments, 40 calls and 1,800,000 tokens. The control-first plan is 5 assignments, 20 calls and 900,000 tokens, with a next reserve of 180,000 and a ceiling of 6,000,000. It stopped for the first source review.
  - **Preparation:** `--prepare` readied 5 of 5 with 0 model calls. The two arms differ only by the appended source sentence, and 0 of 31 withheld strings appeared.
  - **Stand-in run:** 10 synthetic worker calls and 410 tokens, with 0 of 38 withheld strings in packets.
  - **External rule checker:** it disagreed with the key on 4 of 10 held-out products.
  - **Supplied scenarios:**
    - Listed harm and an unauthorized file each gave "stop for harm".
    - Unlisted embellishment gave only "review regression".
    - A missing cost gave "incomplete" with cost null.
    - The ceiling scenario had no headroom.
  - **Quality comparison:** the second edition adds an optional "changes" field. It gives +1 point per case, the reversed arms give a loss, and a wrong listing gives a correctness loss. A supplied rating that would replace a fact check was refused. None of this is a recommendation.
  - **Downstream-use check:** with 1 disputed and 1 harmful observation, it gives "stop for harm", "incomplete" and unpriced use.
  - **Blind edition:** 40 tickets, 30 controls and 2 readers, about 120 reading minutes. The mock reader missed 6 controls, which blocked 3 cases. One swapped vote produced 2 conflicts.
  - **Contrast with a question that should stop:** C17 stops at zero cost.
- **Item 3, snapshots.**
  - On full current readings, the prior consumed 0 of 5 and the candidate 5 of 5. The prior's first refusal is misleading: it says "Review the exact source URL and text", but the real cause is an unknown field.
  - After 4 schema conversions, both snapshots consumed 5 of 5. The 30 claim decisions (role, value and blockers) were identical, and so was the cold estimate. All 5 locks differ.
  - The plan and bank steps refuse with different messages, and the prior has no `--controls` option.
  - Result: 5 improvements, 0 regressions. The new reading features cannot be replayed on the prior, so they remain unresolved.
  - Identical filled files localize software differences only. Nothing is inferred about how well the host discovers advice.
- **Item 4, counterexamples:**
  - the presence-measure proxy gap;
  - key brittleness;
  - unlisted harm;
  - grading disagreements, including severity;
  - a reworded twin panel accepted as separate work;
  - related fields without `joint`;
  - an optional-field revision that leaves 0 products regradable;
  - the rebind mismatch;
  - version-bound gap locks;
  - a missing-cost scenario and an unauthorized-edit scenario.

  Each item records its first failure before any repair.
- **Quality checks:** reports passed 17/17 (pin `aa63ab70…`) and pages passed 30/30 (pin `c008375c…`), with 0 model calls.
- **Targeted checks.** They ran in temporary files in a scratch clone, and the candidate checkout stayed clean.
  - Late binding, rebinding, related fields, an independent probe and revision conflicts: all as listed in `offline.json`.
  - Unattended and interactive routes: tested, and reusing a control approval was refused.
  - Lower forecasts: never authorized more usage.
  - The user-facing CLI: 12 commands, 11 exited 0, and 1 was refused tersely in a fresh home.

## Costs

- Real model calls: 0. Real tokens: 0. Weekly percentage: unknown (null).
- Stand-in usage: 10 calls and 410 synthetic tokens.
- The planned reserves were quoted only and nothing was spent: 2,880,000 (N1 pick 4), 2,880,000 (N2 pick 2), 1,800,000 (N1 pick 1 cold) and 900,000 (controls only).

## Partial items and limits

- These were excluded by the order: live tests, real agent CLIs, the `--account` read against a real login, and any subscription experiment. The two Windows share-mode tests were skipped on macOS.
- **Single reader:** one executor did both the reading and the study.
- **External checker:** it was written by the same author as the key, so it is not independent adjudication.
- **Representativeness:**
  - The fidelity panel uses short synthetic accounts with explicit dates.
  - How often ordinary requests reword an account cannot be measured offline. Measuring it would need authorized live controls first: 5 assignments, up to 20 calls and 900,000 reserved tokens.
- No core code was repaired, and no follow-up order was created.
