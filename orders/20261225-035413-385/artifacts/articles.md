# Article notes — order 20261225-035413-385

One reading per article; the first reading was sealed before any history or outside lookup. Pick numbers are the product's one-based picks. "Stop" = no further work proposed; "open" = a check remains for the dispatcher. All 24 sources were read in full (B03 from a public web-archive copy because the roster URL returned 404). Zero model calls. Source text and the host's private working files stay outside this return.

## A01 — The Unexpected Impact of Virtual Tips on ChatGPT’s Performance
Locator: https://itigic.com/the-unexpected-impact-of-virtual-tips-on-chatgpts-performance/

Product record: 1 pick. First reading (sealed): shortlist [1]; check 1. Final: stop 1; findings on 1; open none.

Extent: whole news item (11 paragraphs). Pre-lookup: pick 1 = promise a cash tip ($20/$200) in the request; shown (third-party experiment), shortlisted, check for an independent replication. Final: pick 1 stopped. Evidence: arXiv 2508.00614 (Aug 2025) found tipping/threats generally no significant effect on GPQA/MMLU-Pro, per-question swings both ways. Only reported benefit was +6%/+11% answer length on a 2023 model; article itself says it may be patched. Ordinary: state the depth/length you need. Challenge: benchmark accuracy is not open-ended completeness. Omission: none; unselected sample = result and speculation passages. Local history: no record.

## A02 — Partner with the AI, throw away the code
Locator: https://martinfowler.com/articles/exploring-gen-ai/partner-with-ai-and-throw-away-the-code.html

Product record: 7 picks. First reading (sealed): shortlist [4, 1]; check 1,4; stop 2,3,5,6,7. Final: stop 1,2,3,4,5,6,7; findings on 1, 4; open none.

Extent: whole article (66 paragraphs incl. code). Pre-lookup shortlist: 4 (give the AI a concrete improvement idea), 1 (ask it to document the legacy function with DB access). Also inventoried 2 benchmark utility (stop), 3 tree builder + one conversion at a time (stop), 5 test-by-test loop (stop; source outcome negative), 6 restart from scratch by hand (stop; human workflow), 7 untested aside: ask for acceptance criteria/tests (unclear, stop). Final: all stopped. Pick 1 finding: source para 17 says the doc was not precise enough for acceptance criteria. Pick 4 finding: paras 38-43, model praised every idea uncritically, idea-led rewrite gave ~30%/18% speedup and no simpler code; real gain came from the human rewrite. Strongest challenge: one task, no open-request control. Omission worth checking: sycophancy risk when the human's idea is wrong. Local history: no match.

## A03 — Incorrect grading in the "Evaluate Student Solution" prompt (course forum thread)
Locator: https://community.deeplearning.ai/t/incorrect-grading-in-the-evaluate-student-solution-prompt/893183

Product record: 1 pick. First reading (sealed): shortlist [1]; check 1. Final: check 1; findings on 1; open 1.

Extent: whole thread (3 posts; the third is empty). Pre-lookup: pick 1 = have the model work out its own solution before judging the student's (course tactic cited by a mentor); taught; shortlisted with a source check. Final: pick 1 stays open (check). Finding: the learner's reported output already contains the model's own correct total (360x + 100,000), then a "same" verdict and a correct grade for 450x + 100,000 — the shape a solve-first prompt asks for — while the mentor says it came from the naive one-shot prompt. Two public lookups of a notebook mirror failed (403, 404), so which prompt produced the failure is unverified. Why it matters: if solve-first was used, the tactic failed at the comparison step on the course's own example. Ordinary: ask directly whether the solution is correct, or compare the two expressions explicitly. Uncertainty: learner may have mislabelled the cell; one sample. Local history: no match (leads: ask-questions-first, R08, F07 — not the same action).

## A04 — How to prompt AI in Zapier products
Locator: https://help.zapier.com/hc/en-us/articles/36532133250317-How-to-prompt-AI-in-Zapier-products

Product record: 7 picks. First reading (sealed): shortlist [1, 5]; check 1,5; stop 2,3,4,6,7. Final: stop 1,2,3,4,5,6,7; findings on 1, 5; open none.

Extent: whole help article (57 paragraphs incl. examples table). Pre-lookup shortlist: 1 (optional role/persona line, e.g. experienced technical writer), 5 (give the AI small amounts of data at a time / chunk data when a prompt is too long or complex). Also inventoried and stopped: 2 input/output examples bundled with a general call for maximum context, 3 step-by-step structure, 4 bulleted lists, 6 separate Zapier agents (product-native), 7 test and refine. Final: all stopped. Pick 1: local record expert-persona — outside studies (arXiv 2512.05858 and others) found no general accuracy gain, role changes style; project dev screen saw a support role help 3/6 chats; scope differs (help-article writing untested). Pick 5: no local record; source gives a condition but no failure example or threshold. Challenge: few-shot examples (pick 2) are a real technique that this article bundles; a reader running automations on messy inputs might benefit — left stopped because the bundle cannot be isolated. Omission check: example table prompts are ordinary specification.

## A05 — Prefill And Stop Sequences
Locator: https://www.danielcorin.com/til/prompting/prefill-and-stop-sequences/

Product record: 2 picks. First reading (sealed): shortlist [1]; check 1; stop 2. Final: stop 1,2; findings on 1; open none.

Extent: whole note incl. all code and outputs (145 paragraphs). Pre-lookup: pick 1 = prefill the model's reply turn with "{" plus a "}" stop sequence to get bare JSON (shown, API setting), shortlisted with a host-availability check; pick 2 = XML variant: prefill "<response>", stop on "</response>" (shown, stopped). Final: both stopped. Finding: the project's host presets expose no prefill or stop-sequence control (local search of presets.py and docs), and the source itself shows the OpenAI model ignoring prefill and the "}" stop truncating nested objects. Ordinary: ask for JSON only or use the API's structured-output mode. Uncertainty: vendor docs not re-checked; 2024 models. Omission: the API-divergence warning (para 82) is the most useful unplanned point for readers swapping models.

## A06 — 10 Gemini prompts to help you keep your New Year's resolutions
Locator: https://blog.google/products-and-platforms/products/gemini/google-gemini-prompts-new-years-resolutions/

Product record: 5 picks. First reading (sealed): shortlist [none]; task 1; stop 2,3,4,5. Final: task 1; stop 2,3,4,5; findings on none; open none.

Extent: whole post (44 paragraphs incl. share chrome inside the article element). Pre-lookup and final identical, no shortlist: 1 starting point + goal (task: required input), 2 saved personal instructions/memory (product setting, stop), 3 scheduled recurring actions (native product feature, stop), 4 future-dated framing (write as if the habit had already lasted six months) (shown, stop: personal habit outcome), 5 simulated interview with video feedback (personal practice, stop). Local history: no record for future-dated framing. Unplanned points: several prompts invite uploading personal financial data, a headshot and a rehearsal video (privacy), and a marathon plan from a model (health) — no caution given. Omission: none worth a check; the useful advice is ordinary specification (constraints like 20-minute tasks, no purchases).

## A07 — Teacher Choices Trial summary: ChatGPT for lesson planning (PDF)
Locator: https://www.nfer.ac.uk/media/fn0p4nvb/nfer-classroom-chatgpt-for-lesson-planning-summary.pdf

Product record: 4 picks. First reading (sealed): shortlist [none]; stop 1,2,3,4. Final: stop 1,2,3,4; findings on none; open none.

Extent: whole 8-page summary PDF (text layer). Pre-lookup and final identical, no shortlist: 1 the trial treatment (tool access plus Bain prompting guide versus no GenAI; shown; stop — already a randomized answer: 31% less prep time, 56.2 vs 81.5 min/week, no detected quality difference by a blind panel), 2 refine the prompt if the first output is off (taught; stop — trial says teachers rarely refined yet saved time), 3 ask for detail level/reading age/focus (task requirement), 4 share prompts with colleagues (stop). Strongest challenge: the trial bundles access with a guide, so it cannot credit any prompting advice; quality result limited by low submission rates. Unplanned: model version was the 2024 free model; the guide-understanding association (page 4) is correlational. Omission: none for a prompt bench.

## A08 — Library guide: prompting for literature search
Locator: https://uea-uk.libguides.com/resource-guide/ai/prompting-literature-search

Product record: 9 picks. First reading (sealed): shortlist [4, 3]; stop 1,2,5,7; check 3,4,6; task 8,9. Final: stop 1,2,3,4,5,7; check 6; task 8,9; findings on 3, 4; open 6.

Extent: the guide page's "Prompt examples for literature search" tab in full (78 paragraphs; four worked templates). Pre-lookup shortlist: 4 (templates ask the model for journal articles, direct links and self-checked accuracy with links), 3 (always ask clarifying questions first). Inventory also: 1 role persona (stop), 2 an instruction to limit the model's knowledge to peer-reviewed research (stop: no observable control, false assurance), 5 self-rating 0-10 (stop), 6 emotional-appeal line (left open: check, not investigated), 7 bias self-critique (stop), 8 table format (task), 9 Boolean search string from keywords (task, the legitimate end use). Final: 4 stopped with finding — Walters & Wilder, Sci Rep 2023 (doi 10.1038/s41598-023-41032-5): 55% of GPT-3.5 and 18% of GPT-4 citations fabricated, 24% of real GPT-4 citations erroneous; recommendation: retrieve articles from the database and verify every model reference. 3 stopped — local record ask-questions-first: dev screens show asking helps only when decisions are missing (4/4 vs 0/8) and ties when stated. Challenge: 2023 models without search; guide names a search-grounded tool. Unplanned: pick 2's instruction may make fabricated sources look vetted.

## A09 — Why reliable AI depends on accurate, structured information
Locator: https://www.techradar.com/pro/why-reliable-ai-depends-on-accurate-structured-information

Product record: 4 picks. First reading (sealed): shortlist [none]; stop 1,2,3; new 4. Final: stop 1,2,3; new 4; findings on none; open none.

Extent: whole sponsored perspective (40 paragraphs incl. a newsletter insert inside the article). Pre-lookup and final identical, no shortlist: 1 structure-preserving document preprocessing (author's product category; stop), 2 record decisions/keep versions/link info (organisational; stop), 3 ask vendors how they process documents (procurement; stop), 4 contradictory documents mislead the model (named failure, no action; origin new — telling the model which source is current would be my invention). Unplanned: the published text contains an unfilled editorial placeholder where cost or time figures were meant to go in the agents paragraph; vendor commercial interest. No lookups (no prompting decision to resolve). Omission: none.

## A10 — How I Use AI to Write Blog Posts (And What I Still Do by Hand)
Locator: https://www.crazyegg.com/blog/ai-blog-writing/

Product record: 9 picks. First reading (sealed): shortlist [1, 2]; check 1,2; stop 3,4,5,6,7,8,9. Final: check 1,2; stop 3,4,5,6,7,8,9; findings on 1; open 1, 2.

Extent: whole article (143 paragraphs: brand kit, research, outlining, drafting, editing, conclusions). Pre-lookup: 9 picks, shortlist 1 and 2 (check), 3–9 stop. Final: same decisions; pick 1 gained a finding and stays open, pick 2 open without outside evidence.
- Pick 1 (wording, taught): when the model ignores rules, look for conflicting instructions and remove them instead of adding exceptions. Condition: long, layered rule sets (general plus brand-specific). Ordinary: add another rule. Impact: a person maintaining prompts. Evidence: one vendor guide (GPT-5 prompting guide, Instruction following) says contradictions harm that model family more and reports unquantified gains after removal; already cited locally. Decision: open — controlled comparison missing. Uncertainty: model-family specific; removal versus exceptions never compared. Strongest challenge: the guide fixes conflicts by rewriting, so "remove" and "rewrite consistently" are conflated.
- Pick 2 (wording, taught): ask for every relevant quote or statistic with a reason, and let the person choose. Condition: selection tasks where a person reviews output. Ordinary: ask the model to pick the best. Evidence: none beyond the author's experience; local history gives only loose relatives. Decision: open. Challenge: longer lists move the selection work to the person and may bury good items.
- Named drops: 3 raw scraping instead of summary (one host's fetch tool behaviour), 4 brand kit context (general specification advice), 5 writing rule sets (task requirements), 6 citation fact-check loop (tool pipeline), 7 two-agent edit loop (multi-agent workflow), 8 outline review checklist (domain criteria), 9 outline and draft by hand (delegation choice).
Omission worth checking: the "check for conflicts" tip could apply to the brief itself, which merges user requirements; whether the brief surfaces conflicting requirements is untested. Unplanned: vendor blog with product-adjacent framing; one lookup (vendor guide, 200).

## A11 — Long context prompting tips
Locator: https://simonwillison.net/2024/Aug/26/long-context-prompting-tips/

Product record: 2 picks. First reading (sealed): shortlist [1, 2]; check 1,2. Final: check 1; stop 2; findings on 1, 2; open 1.

Extent: whole post (7 paragraphs; a 2024 link-blog entry quoting the vendor's long-context documentation). Pre-lookup: picks 1 and 2 shortlisted, both check. Final: pick 1 open with a finding; pick 2 stopped with a finding.
- Pick 1 (wording, taught): place long documents (~20k+ tokens) above the question, instructions and examples. Condition: long or multi-document inputs. Ordinary: question first, documents after. Impact: answer quality on long inputs. Evidence: the vendor's current best-practices page keeps the advice and the "up to 30 percent in tests" figure, with no published method or data. Decision: open — the figure is unverifiable and the bench rarely sees pasted long documents. Challenge: the gain may come from older models or retrieval-style tasks unlike coding requests.
- Pick 2 (wording, shown): ask the model to extract relevant quotes into tags before answering. Evidence: same page still recommends it, without measurement. Decision: stop — an answering procedure for the downstream model, not a brief requirement; outside the bench's task population. Challenge: it may help grounding for analysis requests the bench does not cover.
Second-hand relay: the post's original is the vendor page; local history gave only loose relatives (no exact record). Omission worth checking: XML wrapping of documents and metadata is advised in the same passage but has no separate excerpt; folded into pick 2's description. Unplanned: the original documentation page now redirects to a merged best-practices page (link drift).

## A12 — Eight ways to create and analyze an Excel spreadsheet with AI
Locator: https://excel.cloud.microsoft/create/en/blog/create-analyze-excel-spreadsheet-ai/

Product record: 5 picks. First reading (sealed): shortlist [1, 2]; check 1,2; stop 3,4,5. Final: stop 1,2,3,4,5; findings on 1, 2; open none.

Extent: whole page (53 paragraphs incl. FAQ). Pre-lookup: picks 1 and 2 shortlisted (check), 3–5 stop. Final: all stopped; picks 1 and 2 gained local findings. No outside lookups.
- Pick 1 (wording, taught): state the dashboard goal before the data. Condition: planning a dashboard inside one product. Ordinary: start from the data. Evidence: repeat of the local outcome-over-task record (development screens on generated coding bug reports, 4/4 vs 0/8 on one kind; 10/10 on a second host; development data, not evidence). Decision: stop as a repeat; nothing new. Challenge: the domains differ, so reuse is by analogy only.
- Pick 2 (wording, taught): ask for a list of affected rows with a bulk cleanup so a person can review it. Evidence: no local record for itemised change lists; the nearest (report-check-output) is marked not fitting the brief. Decision: stop — a reporting duty the brief keeps when asked but may not add. Challenge: reviewability may matter more than the brief's no-new-duties rule suggests.
- Named drops: 3 name specifics (columns, chart type, cell reference; general specification), 4 iterate as a conversation and ask for outliers with the trend (interactive habit, task content), 5 read suggestions before applying (user habit).
Omission worth checking: the audience-specific summary tip (executives vs students) was left in a section; audience is task content. Unplanned: vendor marketing page with product cross-links; claims are "often" and "makes faster" without data.

## B01 — Brainstorming with ChatGPT
Locator: https://openai.com/academy/brainstorming/

Product record: 4 picks. First reading (sealed): shortlist [1, 2]; check 1,2; stop 3,4. Final: stop 1,2,3,4; findings on 1, 2; open none.

Extent: whole page (69 paragraphs; the five template prompts appear twice). Pre-lookup: picks 1 and 2 shortlisted (check), 3–4 stop. Final: all stopped with findings for 1 and 2.
- Pick 1 (wording, taught): frame the brainstorm around the decision to be made. Condition: open-ended idea requests at work. Ordinary: ask for general ideas. Evidence: no exact local record; nearest are goal-first and planning records for coding tasks. Decision: stop — unmeasured relative of goal-first advice, outside the bench's tasks. Challenge: decision framing may matter most exactly where the bench has no tasks.
- Pick 2 (workflow, taught): generate widely, then group, compare and plan in later turns. Evidence: arXiv 2402.01727 (Jan 2024, one older model, one product-idea task): prompt changes raised idea diversity, step-by-step prompting most; it measures diversity, not quality, and does not test separated turns. Decision: stop — multi-turn workflow the brief cannot run; indirect evidence. Challenge: the brief could still ask for many options when a user wants range.
- Named drops: 3 constraints and prior context (general specification), 4 follow-up moves (interactive choices, no single change).
Omission worth checking: the task/context/expected-output template table mirrors the brief's own structure; no test needed. Unplanned: duplicated template block on the page; dated April 2026 vendor guidance.

## B02 — Is Role Prompting Effective?
Locator: https://learnprompting.org/blog/role_prompting

Product record: 2 picks. First reading (sealed): shortlist [1, 2]; check 1,2. Final: stop 1,2; findings on 1, 2; open none.

Extent: whole post (100 paragraphs incl. examples, study, further reading, biography). Pre-lookup: picks 1 and 2 shortlisted (check). Final: both stopped as repeats of the local expert-persona record. No outside lookups (the record already carries outside evidence).
- Pick 1 (wording, taught; counter-advice): a role does not reliably raise accuracy on reasoning or trivia. Evidence in source: 12 roles and 4 techniques on 2,000 MMLU questions with one 2024 model; 2-shot chain-of-thought beat roles; an "idiot" role beat a "genius" role by 2.2 points. Local record: later studies agree (no gain on five of six 2025 models; style not capability; harm from irrelevant details). Decision: stop — repeat consistent with the brief's existing rule. Challenge: no persona accuracy test on 2026 frontier models; the source's study is one model, one benchmark, no significance reported.
- Pick 2 (wording, taught): roles help tone and style in open-ended writing. Evidence: source shows a pirate-voice illustration only; local record has one creative-persona originality result and a dev screen (support role better on 3 of 6 conversations). Decision: stop — a wanted voice stays a stated requirement. Challenge: no test of role versus directly stated tone exists locally.
Omission worth checking: the "pirate" comparison changes the instruction ("speak like a pirate"), not a role line, so the illustration does not show what it claims. Unplanned: the author re-reads an older study's figure as showing no significant differences; the page quotes contact emails (redacted by the site).

## B03 — AI and reading academic texts (two-page PDF handout)
Locator: https://ctl.univie.ac.at/fileadmin/user_upload/z_ctl_neu/Angebote_fuer_Studierende/Handouts__Leitfaeden_und_Ressourcen/Handouts_und_Leitfaeden/2024_09_16_AI_and_reading_academic_texts_EN.pdf

Product record: 3 picks. First reading (sealed): shortlist [none]; stop 1,2,3. Final: stop 1,2,3; findings on none; open none.

Extent: whole two-page handout (PDF, 808 words). Source availability: the roster URL returned 404; the text was read from one public web-archive copy of the same URL captured 26 Apr 2026; the input keeps the exact roster URL. Pre-lookup and final identical: no shortlist; picks 1–3 stopped. No outside lookups.
- Pick 1 (other, taught): try the tool on a subject you know before trusting it on new topics. Decision: stop — a user's evaluation habit, not prompt text. Challenge: it is the same logic as the bench (judge a tool on tasks you can check), so it may deserve mention in user guidance rather than in the brief.
- Pick 2 (other, taught): decide the reading purpose first. Stop — study skills.
- Pick 3 (other, taught): check data protection, copyright and confidentiality before uploading. Stop — legal precondition.
Omission worth checking: the handout's statement that summarising tools worked well mainly in English as of mid-2024 is a dated capability claim. Unplanned: the reliability warning appears twice verbatim; the live page is gone (link rot).

## B04 — Chain-of-Thought Prompting
Locator: https://www.promptingguide.ai/techniques/cot

Product record: 3 picks. First reading (sealed): shortlist [1, 2]; check 1,2; stop 3. Final: stop 1,2,3; findings on 1, 2; open none.

Extent: whole reference page (42 paragraphs; examples and image credits). Pre-lookup: picks 1 and 2 shortlisted (check), 3 stop. Final: all stopped; 1 and 2 matched the project's own value-of-prompting report. No outside lookups.
- Pick 1 (wording, shown): few-shot examples that show the reasoning; page claims one example can suffice and that the ability emerged in large models. Evidence (local report): as a reasoning aid, few-shot degraded one vendor's reasoning model and hurt another; helps only small open reasoning models; useful for showing output form. Decision: stop — historical for current reasoning models. Challenge: no 2026 frontier study exists.
- Pick 2 (wording, shown): add "Let's think step by step". Evidence: independent 2025 study — near-zero gains on reasoning models at 20–80% more time; the effort setting does that job. Decision: stop — repeat with no current gain. Challenge: non-reasoning or low-effort settings may still gain; not re-run on 2026 models.
- Named drop: 3 automatic demonstration construction (research pipeline).
Omission worth checking: the page's 2022-era demonstrations (perfect result on one arithmetic item) are presented as evidence; single items are not measurements. Unplanned: the page has no date; it reads as unchanged since 2022–2023.

## B05 — Slackbot Tips for Customer Service
Locator: https://slack.com/blog/productivity/slackbot-for-customer-service

Product record: 4 picks. First reading (sealed): shortlist [1]; check 1; stop 2,3,4. Final: stop 1,2,3,4; findings on 1; open none.

Extent: whole product blog (39 paragraphs). Pre-lookup: pick 1 shortlisted (check), 2–4 stop. Final: all stopped; pick 1 gained an outside finding.
- Pick 1 (wording, taught): bundle related requests into one prompt. Condition: related lookups inside one workplace product. Ordinary: separate questions. Evidence: arXiv 2402.11597 (Feb 2024) — combining 2–3 sub-tasks per call was 1.46x faster and up to 7.3%/12.4% better on two 2024 models; local history has no record. Decision: stop — the brief already keeps related requirements together; nothing new to compare. Challenge: on long or complex work, splitting may still help; the study's sub-tasks were short.
- Named drops: 2 include time frames (retrieval scoping, task content), 3 explain the scenario and name the output (general specification), 4 iterate on the first response (interactive).
Omission worth checking: none beyond the six template prompts, which are task content. Unplanned: vendor-reported impact figures (satisfaction, hours and money saved) a few weeks after launch, with no method; the page sells the product.

## B06 — How To Use AI For Data Visualization
Locator: https://www.luzmo.com/blog/how-to-use-ai-for-data-visualization

Product record: 3 picks. First reading (sealed): shortlist [none]; task 1,2,3. Final: task 1,2,3; findings on none; open none.

Extent: whole vendor blog (73 paragraphs, April 2024). Pre-lookup and final identical: no shortlist; picks 1–3 recorded as task uses (plain-language chart requests, chart-type suggestion feature, AI-written SQL and code). No history or outside lookups (no prompting decision to resolve).
Omission worth checking: none; the article contains no advice on how to word a request. Unplanned: the historical example names the cholera mapper wrongly ("Jon Snow"); a sentence about adding an AI music generator to a dashboard interface is unrelated to its paragraph (likely an inserted link); claims that AI-found trends "won't slip through the cracks" are unsupported; the vendor's own tool list ranks its products first.

## B07 — Anti-Hallucination Prompts That Actually Hold
Locator: https://www.newmoneyschool.com/guides/stop-ai-hallucinations

Product record: 3 picks. First reading (sealed): shortlist [1, 2]; check 1,2; stop 3. Final: check 1; stop 2,3; findings on 1, 2; open 1.

Extent: whole guide (54 paragraphs incl. three copy-paste prompts). Pre-lookup: picks 1 and 2 shortlisted (check), 3 stop. Final: pick 1 open with a local finding; pick 2 stopped as a repeat; pick 3 stopped. No outside lookups.
- Pick 1 (wording, shown): a conversation-wide rule that "I don't know" is acceptable and preferred to a confident guess. Condition: correctness matters more than speed. Ordinary: no rule on uncertainty. Evidence: the project report cites a coding-agent study where wording moved correct abstention between 36.5% and 88.5% on one small model, with resolution unchanged. Decision: open — whether a brief-level permission helps on the bench's tasks is untested, and the brief may not invent the requirement. Challenge: the study is about acting versus abstaining in code, not factual chat; extra refusals are a cost.
- Pick 2 (workflow, shown): paste the answer into a fresh chat with a sceptical reviewer prompt. Evidence: local fresh-code-review record (deferred): planted cases reviewable; matched comparison (~4.5 million tokens) not run. Decision: stop — repeat; a post-answer workflow outside the brief. Challenge: the source's mechanism (the chat "defends" its answer) is asserted, not shown.
- Named drop: 3 demand an exact source per claim and verify each (follow-up for factual answers; presumes browsing; self-verification can fabricate; overlaps A08's fabricated-citation finding).
Omission worth checking: the guide's explanation cites a vendor's interpretability research second-hand; not checked. Unplanned: the site is a personal-finance school; the guide says newer models hallucinate less without a source.

## B08 — 6 things to consider before building a website with AI
Locator: https://www.creativebloq.com/features/6-things-to-consider-before-building-a-website-with-ai

Product record: 4 picks. First reading (sealed): shortlist [1]; check 1; stop 2,3,4. Final: stop 1,2,3,4; findings on 1; open none.

Extent: whole feature (32 paragraphs incl. author biography). Pre-lookup: pick 1 shortlisted (check), 2–4 stop. Final: all stopped; pick 1 matched local records. No outside lookups.
- Pick 1 (wording, taught): settle the design direction and required functions before prompting, so generic output is recognisable. Condition: AI website builders. Ordinary: prompt first, judge after. Evidence: local F02 and F05 (guardrails/exit criteria, delegation brief) showed no clear improvement; F19 (clarify first) recovered missing decisions — all on coding tasks. Decision: stop — repeat of specification advice the brief already embodies. Challenge: the source's real point is having a rejection criterion ready, which the bench never measures.
- Named drops: 2 fact-check generated site text (user checking), 3 accessibility and usability testing (human testing), 4 asset licensing and provenance (legal).
Omission worth checking: none. Unplanned: the author biography includes personal details unrelated to the article (kept out of this return).

## B09 — Hypothetical Question Retriever
Locator: https://graphrag.com/reference/graphrag/hypothetical-question-retriever/

Product record: 1 pick. First reading (sealed): shortlist [none]; stop 1. Final: stop 1; findings on none; open none.

Extent: whole reference page (25 paragraphs incl. a graph query). Pre-lookup and final identical: no shortlist; pick 1 (generate hypothetical questions per chunk and retrieve by question similarity) stopped as retrieval-system design. No lookups.
Omission worth checking: the hypothetical-answer retrieval variant mentioned in the notes is also an index/retrieval design, not prompting. Unplanned: the page states the benefit as "probably" better and gives no measurement; its cited resources date from late 2023; the page has no date of its own.

## B10 — One sentence. Prompting for maximum impact (and why that is a bad idea)
Locator: https://www.oneusefulthing.org/p/one-sentence

Product record: 6 picks. First reading (sealed): shortlist [1, 2]; check 1,2; stop 3,4,5,6. Final: stop 1,2,3,4,5,6; findings on 1, 2; open none.

Extent: whole newsletter post (24 paragraphs, April 2023, one 2023 model). Pre-lookup: picks 1 and 2 shortlisted (check), 3–6 stop. Final: all stopped; 1 and 2 matched local records. No outside lookups.
- Pick 1 (wording, taught): break complex tasks into step-by-step directions. Ordinary: one instruction. Evidence: local F02 (goals and exit criteria versus prescribed steps: ties, 5/5 pass-fail each and 5/5 both on ceiling cases) and goal-brief-over-steps (zero gains, zero losses on another host). Decision: stop — repeat with no measured difference. Challenge: this 2023 advice runs opposite to later goal-first advice; neither side won on the bench.
- Pick 2 (other, taught; counter-advice): do not chase a perfect single prompt; converse and iterate. Evidence: local F19 — questions recovered all 12 missing decisions on incomplete requests; nothing asked on a complete one. Decision: stop — the brief already asks when requirements are missing. Challenge: the brief is itself a single-prompt product; the author's argument questions its premise for exploratory work.
- Named drops: 3 provide context (general specification), 4 work in your area of expertise (task choice), 5 name the exact model in a coding request because coding models pick older ones (user requirement; 2023 behaviour), 6 interesting constraints for creativity (task content).
Omission worth checking: pick 5 is a concrete coding-task hazard (models choosing outdated model identifiers) that may still occur; not tested. Unplanned: the author marks his own examples as the wrong way to prompt; the title advice is presented and then rejected.

## B11 — Prompts for Learning
Locator: https://www.northwestern.edu/academic-support-learning/academic-resources/ai-in-learning/prompts-for-learning.html

Product record: 6 picks. First reading (sealed): shortlist [none]; stop 1,2,3,4,5,6. Final: stop 1,2,3,4,5,6; findings on none; open none.

Extent: whole page (31 paragraphs; sample model responses were images or collapsed and not read). Pre-lookup and final identical: no shortlist; picks 1–6 stopped. No lookups (personal learning is outside the bench; the role pick repeats the expert-persona record).
- Named drops: 1 say exactly what help you want, e.g. hints not answers (general specification; a requirement the brief preserves), 2 assign a perspective (expert-persona record; brief avoids personas), 3 graduated-hint quiz protocol (tutoring method), 4 model as novice listener (study technique), 5 critique against stated aims (task-content criteria), 6 iterate (interactive).
Omission worth checking: whether the brief keeps a learner's "hints, not answers" constraint intact when it rewrites a request — a preservation check, not a technique test. Unplanned: sample prompts were "tested" in one workplace AI product without reported results; the page credits another university's site as inspiration.

## B12 — Student guide: AI-powered flashcards with a project workspace
Locator: https://learning.northeastern.edu/ai-student-guides-using-ai-powered-flashcards-with-claude-projects/

Product record: 4 picks. First reading (sealed): shortlist [none]; stop 1,2,3,4. Final: stop 1,2,3,4; findings on none; open none.

Extent: whole guide (73 paragraphs incl. a full system prompt). Pre-lookup and final identical: no shortlist; picks 1–4 stopped. No lookups (personal learning is outside the bench).
- Named drops: 1 standing instructions for understanding-focused cards (study-design method), 2 put notes in a project knowledge base (product feature for persistent context), 3 one topic at a time (session pacing), 4 verify cards against notes (user habit).
Omission worth checking: the system prompt demands an interactive card widget in every reply, a presentation requirement tied to one product. Unplanned: the guide claims the model "draws only" on uploaded files, which overstates grounding; the guide is product-specific.
