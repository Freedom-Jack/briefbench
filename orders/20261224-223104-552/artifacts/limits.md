# Limits, counterevidence and reproductions

Order 20261224-223104-552. One reader on Computer B. Candidate 72b3905 (tree 7be5f0e), prior 7cb1b0d (tree 781a93e).

## What this comparison can and cannot show

- **One reader.** Every reading, follow-up reading, bank and private panel was written once, on the candidate pass. The prior then replayed the same files. The version comparison therefore tests software behaviour on identical input, not two independent readings. It cannot show whether either version leads a reader to a different decision.
- **Order and learning effects.** Seal refusals for format fell as the reader went on: three for I1, two for I2, none for I3, one for II1 and none for II2 or II3. That reflects the reader learning the format, not a version difference. The prior replay had nothing to learn.
- **Spillover between batches.** Batch I was read before batch II, and the first readings of all six were sealed together. Shared mechanisms (specificity, document-grounded answering) could have shaped later readings. No article was re-read blind.
- **Possible earlier exposure.** None of the six URLs appear in the project, earlier handoffs or local data. Whether the reader saw these pages in training is unknown.
- **Time.** The minutes are shell wall-clock from first to last command, including the reader's own work between commands. They are not human-equivalent minutes. The prior times are scripted replays and cannot be compared with the candidate's times.

## Counterevidence to the decisions

- **I2 (refactoring).** The closest earlier result measured specification completeness, not refactor correctness. "No clear difference" there does not show that planning fails to help refactors. A behaviour-test comparison could still find a gain.
- **II1 (answer only from the documents).** The hold rests on a fault in the prepared instrument, not on evidence against the advice. Vendor guides commonly recommend letting the model say it does not know. If the instrument were fixed, the advice could show a gain on missing-answer cases. Current models may also already abstain, which would leave no room for a gain. Neither has been observed.
- **II2 and II3.** "Same choice" means the reader judged that the Brief already carries the specificity these templates supply. That is a judgment, not a measurement. A plain-versus-template comparison could disagree.
- **I3.** Classed as personal learning, outside the cheap bench. A task with a graded deliverable could bring one of the tutor prompts back in scope.

## Reference pages

| URL | Use | Status |
|---|---|---|
| https://refactoring.com/ | Definition of refactoring as preserving observable behaviour (I2 requirement) | verified as text on 2026-12-24 |
| https://help.openai.com/en/articles/6654000-best-practices-for-prompt-engineering-with-the-openai-api | Vendor advice related to I1 and II1 | not verifiable as text (script-rendered); not relied on |
| https://platform.openai.com/docs/guides/prompt-engineering | Vendor grounding advice related to II1 | not verifiable as text; not relied on |
| https://web.archive.org/web/20260906063108id_/https://www.adobe.com/learn/acrobat/web/effective-ai-assistant-prompts | II2 edition actually read | fetched; the live page refused the single request (403) |

## Harm and spending risks kept visible

- I1: drafts can invent prices, dates or promises; without a label the automation runs on all mail; customer mail goes to a third-party service.
- I2: the article's own example rewrite can silently change null and letter-case handling.
- II1: fabricated policy answers; over-refusal; a citation link that does not support the answer; internal documents sent to a third party.
- II2: misattributed quotes and misread contract deadlines; the only safeguard shown is the product's citations.
- II3: example prompts that monitor named employees or collect personal data. The monitoring example was held, not closed.
- Spending: if the II1 design were resumed as priced, it could use up to 40 model calls and a 1.8M-token reserve. Nothing was requested or run.

## What was not done

- No model call, live test, subscription experiment, paid service, login, key, quota check or tool activation. Real and stand-in model calls: 0 and 0.
- No second regression run and no targeted rerun of the failing test.
- Public reads only: one request per source page, one archive lookup and one archive copy for II2, and the reference pages above.
- No article text, prompts, answers, private panel content, logs or local paths are in this return. The private panel, readings and packets stay on Computer B.

## Minimal reproductions (sanitized)

1. **Regression C1.** On a clean checkout of 72b3905, run `uv run --locked --python 3.15 python -m pytest -q "tests/test_outcome_panel.py::test_private_results_are_recomputed_and_costed_even_on_unknowns"`. Expected on this machine's full run: `KeyError: 'cases'` at line 193. This targeted command was not run here.
2. **Bank close ignored for a question-only pick (both versions).** Take a sealed review whose only effect candidate lacks the full comparison fields. Save it, then pass a bank whose `decisions` closes that pick. The pick stays on the agenda, because a close needs an investment pin, which exists only for complete designs. Workaround used: a follow-up reading whose value gives the same choice for yes and no, which closes the pick as "same choice".
3. **Save accepts a reading that seal refuses (both versions).** Leave one sentence of a mapped source unassigned. `bench article R --seal --json` refuses ("Unassigned passages (1)"). `bench article R --save --summary --json` accepts it and lists the passage as unassigned.
4. **Prepared packets cannot separate grounding arms (both versions).** Prepare any facts panel whose hard check is a boolean field, with `--pick N --plan --prepare --json`. In both arms the worker README is the fixed line from `outcome_panel.py` (around line 195): use only the task information. The output contract (around line 193) names the required field, which cues the measured behaviour. The advice arm appends the source sentence unrendered. The preparation output raises no warning.
