# Decisions by article (anonymous conditions)

Each article has one card per condition, in random order under opaque IDs. Cards hold no version or code identifiers. The condition map is kept separately in decisions.json. Both conditions reached the same decision for every article; the cards differ only in what the tool showed the reader.

## I1 - Drafting customer email replies automatically (automation vendor tutorial)

### card-d59a56
- Decision: No prompting technique worth testing. Keep ordinary practice: state the language variant, tone and register you need, and review every draft before it goes out.
- When it applies: You want replies drafted for incoming customer mail. The posted prompt only states requirements (language variant, tone, workplace register).
- Ordinary alternative: Write the same requirements in your own request; the draft-then-review step, not the wording, is what protects you.
- Evidence: The article reports no comparison. Its only stated benefit is faster replies, produced by the mail automation itself. No matching earlier result was found.
- Limits: Main risk the article does not name: the model sees only the incoming email, so it can invent prices, dates or promises. Without a mail label the automation fires on every message, drafts included. Customer mail goes to a third-party service.
- Cost: No model calls, no usage.
- What the tool showed the reader: Listed this question first, with what to inspect (one ordinary success and one avoidable loss) and a note that it authorizes no spending.
- What could change it: A public measured comparison showing that the posted wording, or the draft-then-review workflow, changes editing time or the error rate in replies.

### card-14a68a
- Decision: No prompting technique worth testing. Keep ordinary practice: state the language variant, tone and register you need, and review every draft before it goes out.
- When it applies: You want replies drafted for incoming customer mail. The posted prompt only states requirements (language variant, tone, workplace register).
- Ordinary alternative: Write the same requirements in your own request; the draft-then-review step, not the wording, is what protects you.
- Evidence: The article reports no comparison. Its only stated benefit is faster replies, produced by the mail automation itself. No matching earlier result was found.
- Limits: Main risk the article does not name: the model sees only the incoming email, so it can invent prices, dates or promises. Without a mail label the automation fires on every message, drafts included. Customer mail goes to a third-party service.
- Cost: No model calls, no usage.
- What the tool showed the reader: Listed this question on the agenda as 'check existing evidence', with no guidance on what to inspect.
- What could change it: A public measured comparison showing that the posted wording, or the draft-then-review workflow, changes editing time or the error rate in replies.

## I2 - Refactoring code with a coding tool (developer-tool vendor blog)

### card-16a7ba
- Decision: No new study. Being specific and writing down your goals before asking is specification, which a good request already carries. The one hard rule is that a refactor must not change behaviour.
- When it applies: You ask a coding tool to refactor code, especially across several files.
- Ordinary alternative: State your goals and limits in the request (for example: do not edit these files; keep behaviour), then run the existing tests.
- Evidence: An earlier comparison of writing a specification before implementation found no clear difference. It measured specification completeness on four requests, not refactor correctness. The article itself reports no measurement.
- Limits: The article's own toy example hides a trap: rewriting the null-checking, case-insensitive if-chain as a switch changes behaviour unless both cases are guarded. Its worked example shows no tests, although it advises writing them.
- Cost: No model calls, no usage.
- What the tool showed the reader: Listed both effect questions first, with what to inspect (one ordinary success and one avoidable loss) and a note that it authorizes no spending.
- What could change it: A comparison on refactor tasks with hidden behaviour tests showing that a planning step, or a goal list, changes the pass rate or the edit scope.

### card-4d8c86
- Decision: No new study. Being specific and writing down your goals before asking is specification, which a good request already carries. The one hard rule is that a refactor must not change behaviour.
- When it applies: You ask a coding tool to refactor code, especially across several files.
- Ordinary alternative: State your goals and limits in the request (for example: do not edit these files; keep behaviour), then run the existing tests.
- Evidence: An earlier comparison of writing a specification before implementation found no clear difference. It measured specification completeness on four requests, not refactor correctness. The article itself reports no measurement.
- Limits: The article's own toy example hides a trap: rewriting the null-checking, case-insensitive if-chain as a switch changes behaviour unless both cases are guarded. Its worked example shows no tests, although it advises writing them.
- Cost: No model calls, no usage.
- What the tool showed the reader: Listed both effect questions on the agenda as 'check existing evidence', with no guidance on what to inspect.
- What could change it: A comparison on refactor tasks with hidden behaviour tests showing that a planning step, or a goal list, changes the pass rate or the edit scope.

## I3 - Prompts for AI tutors (university teaching guide)

### card-ec5d88
- Decision: Outside a shared prompt bench. The goal is the student's own learning, which a product check cannot measure. Use the prompts as study habits, not as a tested technique.
- When it applies: A student studies with an AI tutor.
- Ordinary alternative: The same habits without the tool: self-testing, worked examples, summarising.
- Evidence: The cited evidence is about human learning (retrieval practice, metacognition), not about model output. No matching earlier result was found.
- Limits: Model-side checks (did the tutor ask questions?) would only measure compliance. Wrong explanations may be taken as authoritative.
- Cost: No model calls, no usage.
- What the tool showed the reader: Nothing listed to investigate.
- What could change it: A task where asking for diagnostic questions first changes a checkable deliverable, such as a graded answer.

### card-f6e445
- Decision: Outside a shared prompt bench. The goal is the student's own learning, which a product check cannot measure. Use the prompts as study habits, not as a tested technique.
- When it applies: A student studies with an AI tutor.
- Ordinary alternative: The same habits without the tool: self-testing, worked examples, summarising.
- Evidence: The cited evidence is about human learning (retrieval practice, metacognition), not about model output. No matching earlier result was found.
- Limits: Model-side checks (did the tutor ask questions?) would only measure compliance. Wrong explanations may be taken as authoritative.
- Cost: No model calls, no usage.
- What the tool showed the reader: Nothing listed to investigate.
- What could change it: A task where asking for diagnostic questions first changes a checkable deliverable, such as a graded answer.

## II1 - Answering questions from internal documentation (consultancy engineering blog)

### card-891305
- Decision: Worth a test in principle, but on hold. The available grading setup cannot separate the two arms, so a run now would most likely show a misleading no-effect.
- When it applies: You supply document excerpts and ask a factual question. The advice: answer only from the supplied text and say you do not know rather than make something up.
- Ordinary alternative: Ask the question with the excerpts and nothing more. Current models may already flag a missing answer.
- Evidence: No earlier result covers grounding or abstention. One small private practice set of 5 cases (3 with the answer missing, 1 needing light combination, 1 stated outright) was built and priced: up to 10 assignments, 40 calls and a 1.8M-token reserve. Nothing was run.
- Limits: In the prepared worker inputs, both arms were already told to use only the task information. The answer field's name hints at the measured behaviour, and the extra sentence was added verbatim, still addressed to a developer. The article's own shipped prompt drops the 'say you don't know' part it recommends, and its context holds only document descriptions.
- Cost: No model calls. A full comparison would cost the reserve above; this remains a design estimate only.
- What the tool showed the reader: After the follow-up reading, showed the repaired question as changed and listed its 13 completed design fields. After the hold, said to keep the original scope and name the missing independent evidence before reopening.
- What could change it: A neutral worker setup, free-text answers graded blind for any unsupported fact, and the instruction rewritten for the worker. The cheapest next look would then be the ordinary arm alone on the three missing-answer cases.

### card-d5bd9f
- Decision: Worth a test in principle, but on hold. The available grading setup cannot separate the two arms, so a run now would most likely show a misleading no-effect.
- When it applies: You supply document excerpts and ask a factual question. The advice: answer only from the supplied text and say you do not know rather than make something up.
- Ordinary alternative: Ask the question with the excerpts and nothing more. Current models may already flag a missing answer.
- Evidence: No earlier result covers grounding or abstention. One small private practice set of 5 cases (3 with the answer missing, 1 needing light combination, 1 stated outright) was built and priced: up to 10 assignments, 40 calls and a 1.8M-token reserve. Nothing was run.
- Limits: In the prepared worker inputs, both arms were already told to use only the task information. The answer field's name hints at the measured behaviour, and the extra sentence was added verbatim, still addressed to a developer. The article's own shipped prompt drops the 'say you don't know' part it recommends, and its context holds only document descriptions.
- Cost: No model calls. A full comparison would cost the reserve above; this remains a design estimate only.
- What the tool showed the reader: After the follow-up reading, listed all five questions as unchanged, although the repaired question's design had changed.
- What could change it: A neutral worker setup, free-text answers graded blind for any unsupported fact, and the instruction rewritten for the worker. The cheapest next look would then be the ordinary arm alone on the three missing-answer cases.

## II2 - Ask / analyze / brainstorm prompt categories (product video transcript)

### card-13a2a3
- Decision: No prompting technique worth testing. The categories are a menu for one product; what helps inside each example is ordinary specificity (audience, length, count, format).
- When it applies: You chat with your own documents to summarise, extract or brainstorm.
- Ordinary alternative: State the task, audience, limits and format plainly, then check the cited passages.
- Evidence: The claim of more useful, relevant and creative outputs is unmeasured. A CEO role-play example resembles an earlier expert-persona result only by analogy, and the outcome differs (questions generated versus answers).
- Limits: The risky outputs shown are quotes with job titles and contract deadlines. A wrong one costs far more than a weak summary, and the only safeguard shown is the citations.
- Cost: No model calls, no usage.
- What the tool showed the reader: Listed this question first, with what to inspect (one ordinary success and one avoidable loss) and a note that it authorizes no spending.
- What could change it: A measured comparison of category-framed and plainly stated document requests, or reported deadline errors that a posted instruction fixes.

### card-3a85e3
- Decision: No prompting technique worth testing. The categories are a menu for one product; what helps inside each example is ordinary specificity (audience, length, count, format).
- When it applies: You chat with your own documents to summarise, extract or brainstorm.
- Ordinary alternative: State the task, audience, limits and format plainly, then check the cited passages.
- Evidence: The claim of more useful, relevant and creative outputs is unmeasured. A CEO role-play example resembles an earlier expert-persona result only by analogy, and the outcome differs (questions generated versus answers).
- Limits: The risky outputs shown are quotes with job titles and contract deadlines. A wrong one costs far more than a weak summary, and the only safeguard shown is the citations.
- Cost: No model calls, no usage.
- What the tool showed the reader: Listed this question on the agenda as 'check existing evidence', with no guidance on what to inspect.
- What could change it: A measured comparison of category-framed and plainly stated document requests, or reported deadline errors that a posted instruction fixes.

## II3 - 95 prompts for teamwork and a persona/task/context/format template (enterprise vendor)

### card-bb64ad
- Decision: No prompting technique worth testing. The template restates what a good request carries; its 'persona' is your own role and audience, not a persona for the AI.
- When it applies: You draft team communications or analyses with an AI tool that can read company data.
- Ordinary alternative: A plain request that includes the facts that matter (dates, places, links) and the format.
- Evidence: No measurement for the template. The vendor statistic is about AI return on investment, not prompts. The closest earlier record is about giving the AI an expert persona, which is a different intervention.
- Limits: Several example prompts monitor named employees or gather personal data (who has not contributed, birthdays). The only caution given is to double-check the maths.
- Cost: No model calls, no usage.
- What the tool showed the reader: Listed this question on the agenda as 'check existing evidence', with no guidance on what to inspect.
- What could change it: A comparison where the slot template beats a plain request that already holds the same facts.

### card-ac8463
- Decision: No prompting technique worth testing. The template restates what a good request carries; its 'persona' is your own role and audience, not a persona for the AI.
- When it applies: You draft team communications or analyses with an AI tool that can read company data.
- Ordinary alternative: A plain request that includes the facts that matter (dates, places, links) and the format.
- Evidence: No measurement for the template. The vendor statistic is about AI return on investment, not prompts. The closest earlier record is about giving the AI an expert persona, which is a different intervention.
- Limits: Several example prompts monitor named employees or gather personal data (who has not contributed, birthdays). The only caution given is to double-check the maths.
- Cost: No model calls, no usage.
- What the tool showed the reader: Listed this question first, with what to inspect (one ordinary success and one avoidable loss) and a note that it authorizes no spending.
- What could change it: A comparison where the slot template beats a plain request that already holds the same facts.
