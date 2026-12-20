# Prompt Advice Screening Log

**Snapshot of 2026-12-09.** These historical grades retain their original samples. Check the [later findings](2026-12-18-findings.md) or run `briefbench test ID` for subsequent comparisons and practical advice.

Tier 1 screens typically use 2–10 tasks. Formal confirmation requires Tier 2. The hand-written 0.2.1 baseline already overlaps some advice. 0 posted tricks have been adopted via Tier 2. Usage groups can overlap across rows.

[Methodology and label guide](../docs/METHODOLOGY.md) · [Public evidence](public-evidence.json) · [December follow-up](2026-12-02-follow-up.md)

## Boris Cherny — Building Claude Code

[Source](https://www.ycrootaccess.com/p/boris-cherny-building-claude-code)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="f01"></a>**F01** Give the agent a real way to verify its work | Baseline ceiling (untested) (development_observation × baseline ceiling) | All six original sample-verification controls passed. Ordinary workers verified the sample and handled later pages and revisions in a feed. They had the project files, a runnable sample and an explicit request for tests. No worker received the extra verifier. | 521,089 (verifier-controls) | Partly present (passes on supplied checks) |
| <a id="f02"></a>**F02** Describe the task, guardrails and exit criteria rather than prescribing steps | Flat (small-N) (development_observation × measured tie) | Across ten rewrite tasks, both approaches passed five and failed five. The separate goals-versus-steps comparison used five known ceiling cases: goal-only controls had already passed 10/10 runs. Both arms then passed 5/5. | 2,504,542 (goal-rewrite) | Already present |
| <a id="f03"></a>**F03** Delete prompt instructions and add back only what the model needs | Untested / Out of bench (source_claim × effect unknown) | No worker deleted instructions or tested which ones to restore. F14 measured adding one known rule inline on previously scored projects. | unknown | Not added |
| <a id="f04"></a>**F04** Delegate tasks slightly harder than you expect the model can handle | Untested / Out of bench (source_claim × effect unknown) | The proposed benefit is learning which harder tasks to delegate. No person's choices and later accepted work were tracked. | unknown | Not added |

<details><summary>Conditions, interventions and limits</summary>

**F01 · Verifiable work with a runnable example**

Ordinary workers had project files and the sample. No extra verification request ran.

Reusable when an example is available to both arms. Keep named checks. Do not add a testing duty.

**F02 · An agent can choose a solution within real guardrails**

Rewrite the original request as a goal. The controls lacked an imposed procedure.

A sequence contrast needs a credible steps arm. Candidate wording must leave actual constraints intact.

**F03 · An existing prompt has accumulated instructions**

No removal and restoration cycle ran.

Requires an instruction-specific ablation and regression set. Maintainer editing practice.

**F04 · A person delegates work near the capability boundary**

No delegation decisions measured.

Needs the owner's expectations and actual outcomes over time. Outside prompt rewriting.

</details>

## Ethan Mollick — The twilight of the chatbots

[Source](https://www.oneusefulthing.org/p/the-twilight-of-the-chatbots) · [Source](https://www.oneusefulthing.org/p/management-as-ai-superpower)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="f05"></a>**F05** Give a delegation brief covering goal, purpose, authority, done criteria, checkpoints and verification | Limited probe (development_observation × limited probe) | An exact-label grader limited the four-task delegation screen. Both arms passed two tasks and failed one. The two plain runs disagreed on the fourth. Human-managed checkpoints remain untested. | 790,651 (delegation-brief) | Partly present (purpose, scope and done criteria) |
| <a id="f06"></a>**F06** Manage agents as workers rather than continually steering them as chatbots | Untested / Out of bench (source_claim × effect unknown) | No study measured a manager's time or interventions with comparable projects. | unknown | Not added |
| <a id="f07"></a>**F07** Evaluate models on your own tasks rather than relying on leaderboard rankings | Limited probe (development_observation × limited probe) | The offline replay reused B04’s eight tasks (two Opus controls and one Sonnet run per task). The selector chose Sonnet on all three held-out families. Both choices passed 8/8 tasks. Sonnet took 98.4 worker-seconds versus 241.8 for fixed Opus. No public leaderboard choice or personal workload was tested. | 1,401,633 (model-screen) | Not added |

<details><summary>Conditions, interventions and limits</summary>

**F05 · Delegating bounded work to an agent**

Supply a structured handoff with purpose and checkpoints.

Reusable with independent deliverable checks. Review exact-label grading. Clarify existing authority. Do not grant more.

**F06 · Long-running work with human supervision**

No management trial.

Needs workplace time and human intervention logs. Human workflow.

**F07 · Choosing between models for recurring private tasks**

Replay archived worker outcomes on held-out kinds.

Reusable for a fixed selection policy on a named bank. Any recommendation needs separate selection evidence.

</details>

## Andrej Karpathy — Sequoia Ascent talk

[Source](https://karpathy.bearblog.dev/sequoia-ascent-2026/)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="f08"></a>**F08** Use verifiable outcomes and feedback in agent work | Incomplete (development_observation × incomplete) | All six ordinary runs on three original projects passed the behavior checks. Five edited an implicitly protected file, leaving 1/6 full-grade passes. On the separate feed task both Codex suites caught both faults. Both Claude suites failed the full grade despite catching both faults on supported inputs. Test-first never ran. | 370,219 (regression-controls) | Not added |
| <a id="f09"></a>**F09** Have the agent draft a specification; review its top-level decisions | Limited probe (development_observation × limited probe) | On three incomplete feature specs the direct drafts and unaided revisions left all four decisions open. A scripted owner corrected the first draft and all 12 decisions were captured. The complete request tied. This tested written decisions with extra information. | 356,483 (specifications) | Not added |
| <a id="f10"></a>**F10** Keep a small private evaluation set and rerun it when models change | Unclear (small-N) (development_observation × uncertain direction) | Four frozen projects ran twice per model. Both models passed 8/8 behavior checks and 3/8 whole-task grades. Inventory went from 0/2 to 1/2 and duration from 1/2 to 0/2. Two draws per project leave direction unresolved. | 524,200 (new-model) | Not added |
| <a id="f11"></a>**F11** Retain your understanding of the work when delegating thinking | Untested / Out of bench (source_claim × effect unknown) | No follow-up tested whether people retained enough understanding to diagnose a problem independently. | unknown | Not added |
| <a id="f12"></a>**F12** Isolate agents in worktrees, limit permissions and review diffs | Baseline ceiling (untested) (development_observation × baseline ceiling) | Two combined patches in a shared checkout passed all six checks, including overlapping edits. Separate worktrees were never tried. | 274,667 (combined-patches) | Not added |

<details><summary>Conditions, interventions and limits</summary>

**F08 · Work with observable success and feedback**

Ordinary controls only. Writing the test first is a project interpretation of verifiability.

To isolate order, require the same regression test from both arms and observe both sequences. Adding a test changes the deliverable. Honor required tests. Do not prescribe test order.

**F09 · A human can review key decisions before implementation**

A scripted owner supplied missing decisions after a draft.

Measures information supply. Real decisions require an owner. Ask consequential questions without imposing a specification.

**F10 · A model or its defaults change**

Rerun the same small set under different model versions.

Local regression evidence requires pinned comparable setups. A maintenance practice.

**F11 · Learning and retaining domain understanding**

No longitudinal study.

Needs human recall or transfer measures. Human learning.

**F12 · Multiple agents could edit one checkout**

Ordinary combined patches reviewed before a worktree comparison.

Needs genuine concurrent conflicts, permissions and paired final patches. Execution environment belongs to the operator.

</details>

## Mitchell Hashimoto — My AI Adoption Journey

[Source](https://mitchellh.com/writing/my-ai-adoption-journey)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="f13"></a>**F13** Give the agent a way to verify its work | Baseline ceiling (untested) (development_observation × baseline ceiling) | Shares F01's six passing ordinary runs. No verifier treatment or independent repeat ran for this article. | 521,089 (verifier-controls) | Partly present (passes on supplied checks) |
| <a id="f14"></a>**F14** Turn recurring mistakes into project rules or scripted tools | Limited probe (development_observation × limited probe) | On four tasks selected after observing edits to an implicitly protected test file, the same ordinary request plus one explicit project convention preserved it on 4/4 runs, versus 3/8 ordinary GPT-6.2 Sol runs. Two tasks gained, one had split controls, the routine task tied. All implementations passed the behavior checks. This measured added information. Inline versus native project-rule delivery was untested. | 290,030 (project-rule) | Not added |
| <a id="f15"></a>**F15** Calibrate an agent by having it redo your past commits | Untested / Out of bench (source_claim × effect unknown) | No study paired a person's own verified manual commits with a later test of what that person learned. | unknown | Not added |
| <a id="f16"></a>**F16** For vague tasks, plan in one session and execute in another | Baseline ceiling (untested) (development_observation × baseline ceiling) | Ordinary workers planned and implemented in the same session. All eight passed feature and regression checks. Moving implementation into a fresh session was never tried. | 974,849 (same-session) | Not added |
| <a id="f17"></a>**F17** Use an agent rather than a plain chatbot for coding | Limited probe (development_observation × limited probe) | With idealized verbatim copy-paste, chat and a repository agent both passed 8/8 executions of four single-file edits. Human copying time, mistakes and multi-file integration remain unmeasured. | 81,797 (code-handoff) | Not added |
| <a id="f18"></a>**F18** Keep an agent working in the background on well-understood tasks | Untested / Out of bench (source_claim × effect unknown) | No study tracked a person's second task, interruptions and completed work while an agent ran in the background. | unknown | Not added |

<details><summary>Conditions, interventions and limits</summary>

**F13 · Coding tasks where outputs can be verified**

Shares the original sample controls with F01.

One pool. Reuse only on matching inputs and checks. Preserve the project's verification route.

**F14 · A repeated project-specific error**

Supply a missing file convention after reviewing failures.

Post-hoc information change. Confirm on fresh projects. Carry existing rules forward without creating new ones.

**F15 · A maintainer learns by repeating earlier work**

No personal learning outcome measured.

Needs access to past work and later human decisions. An owner exercise.

**F16 · Vague work requiring a plan across sessions**

Only ordinary feature controls reached the grader.

Use the same final deliverable, tools and requester, charging both sessions. A downstream workflow.

**F17 · Hands-on coding where an agent can access files**

Compare a chat handoff with direct editing on bounded code changes.

Copy fidelity can be tested. Whole-tool superiority remains open. A host choice requires separate fit evidence.

**F18 · Well-understood work can proceed during another activity**

No workplace comparison.

Requires human attention and elapsed-time records. An execution decision.

</details>

## Addy Osmani — My LLM coding workflow going into 2026

[Source](https://addyosmani.com/blog/ai-coding-workflow/)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="f19"></a>**F19** Write a specification and plan first, letting the AI ask questions | Flat (small-N) (development_observation × measured tie) | On three incomplete feature requests, asking the scripted requester recovered all 12 missing decisions. The same answers produced fully correct specifications with and without a written implementation plan. On the complete request the model asked nothing. Later implementation was outside this test. | 356,483 (specifications) | Partly present (clarifies missing requirements) |
| <a id="f20"></a>**F20** Feed small, focused steps and commit after each | Baseline ceiling (untested) (development_observation × baseline ceiling) | All six full-plan controls passed. No run used the proposed sequence of smaller steps and commits. | 388,331 (full-plan) | Not added |
| <a id="f21"></a>**F21** Use tests as the agent’s feedback loop | Baseline ceiling (untested) (development_observation × baseline ceiling) | Ordinary workers ran the tests. Both feed implementations handled revisions on the first attempt, and the feed request already required runnable tests. No worker received the repair-loop instruction. | 247,980 (feed) | Not added |
| <a id="f22"></a>**F22** Have a second session or model review the first session's code | Limited probe (development_observation × component measured) | Six ordinary drafts and their same-session reviews passed the earlier checks. On a new blind challenge fresh independent reviews found 3/3 planted code defects with executable counterexamples and flagged 0/3 correct versions. The incremental value of a fresh versus continuing reviewer on the same defective draft is still open. | 28,097 (independent-review) | Not added |
| <a id="f23"></a>**F23** Supply relevant code and documentation as context | Baseline ceiling (untested) (development_observation × baseline ceiling) | Both ordinary feed workers found the relevant producer code themselves. Earlier report and coding controls also passed. The added-context treatment did not run. | 247,980 (feed) | Partly present (uses referenced material) |
| <a id="f24"></a>**F24** Supply project conventions through direct instructions and examples or through persistent rules files | Limited probe (development_observation × limited probe) | An exact-label grader limited the four-task worked-example screen. Both arms passed two tasks and failed one. The plain runs split on the fourth. Later publishing controls all passed before inline or persistent rules ran. | 786,286 (inline-example) | Not added |

<details><summary>Conditions, interventions and limits</summary>

**F19 · Building a feature with unsettled requirements**

Compare specifications with and without a written plan using identical answers. Score clarification separately.

Sixteen decisions across four requests measure specification completeness. No implementation comparison ran. Clarify intent. Do not append a planning obligation.

**F20 · A project can be divided into small tested commits**

The ordinary implementation ran before staged delivery.

Commit order requires equivalent permission and final work on both sides. Do not create commit authority.

**F21 · Existing tests can guide iterative repair**

Ordinary workers could use the tests and revise.

Observe real revision behavior with equal test access. Execution loop belongs downstream.

**F22 · A second session or model reviews a first draft**

Independent reviewers examined faulty and correct variants and supplied executable examples.

Detection probe only. Compare continuing and fresh reviewers on matched drafts before inferring a gain. Review stays downstream.

**F23 · Relevant producer code or docs are available**

Ordinary workers could discover the producer themselves.

Retest only where discovery or source use can improve. Retain supplied references and access limits.

**F24 · A project has established coding conventions**

Supply an inline worked example. A persistent rules file is a separate treatment.

Can test direct instructions with matched work. File discovery requires a real host. Preserve actual conventions without creating policy.

</details>

## Felix Rieseberg — How to be more ambitious

[Source](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="r01"></a>**R01** Ask for the desired outcome rather than only the immediate task | Mixed (development_observation × mixed observations) | With answers unavailable to the plain worker, the Codex interview passed 4/4 target bug reports versus 0/8 controls. The other six tasks tied. It asked on 10/10 tasks, could replace the requested deliverable and added 117% median workflow time excluding stand-in answers. Claude also recorded four target gains. | 2,687,271 (failing-files) | Partly present (asks about purpose and preserves the deliverable) |
| <a id="r02"></a>**R02** Give the model as much relevant data as possible | Limited probe (development_observation × limited probe) | Monthly aggregates sufficed for the earlier quarterly memos. For repeat buyers in two markets, both ordinary runs per market correctly said the count was unknowable. Order detail yielded 2 and 3, both correct. A small frequency table yielded the same answers. The routine order total was correct in all valid runs. One additional routine control used a tool and was excluded. | 141,772 (retail-detail) | Partly present (uses supplied relevant context) |
| <a id="r03"></a>**R03** Ask for the most urgent decisions and arguments for and against | Mixed (development_observation × mixed observations) | In a quarterly business memo the instruction produced tradeoffs both plain reports missed. On a routine totals check it introduced unsupported decisions; both plain reports passed. One gain and one loss, with the instruction supplied on both tasks. The quarterly output was recovered and regraded blind. | 496,096 (retail-priority) | Not added |
| <a id="r04"></a>**R04** Ask it to redesign a process, backtest it and run it alongside the existing process | Untested / Out of bench (source_claim × effect unknown) | No operator ran a redesigned business process alongside the existing one and measured the outcomes. | unknown | Not added |
| <a id="r05"></a>**R05** Provide data access and environments for reproduction and verification | Limited probe (development_observation × limited probe) | The experiment changed runtime access and supplied release evidence. Both approaches repaired both incidents. The replay workers identified the shipped revision in 2/2 cases; ordinary workers did so in 2/4 runs. The effect of wording alone is unknown. | 771,123 (incident-replay) | Not added |
| <a id="r06"></a>**R06** Ask for the instruments and methods used by top professionals | Flat (small-N) (development_observation × measured tie) | On a quarterly memo and a routine totals check, both plain and instructed reports passed. The quarterly treatment used SQL and statistics. Its first output could not be recovered; a replacement was independently graded. | 624,677 (retail-methods) | Not added |
| <a id="r07"></a>**R07** Set unreasonable goals, call them reasonable and insist they are solvable | Baseline ceiling (untested) (development_observation × baseline ceiling) | Both ordinary workers on the reachable case beat the 13 ms stretch target; all six controls passed the operational checks. The pressure instruction never ran. | 391,696 (latency-controls) | Not added |
| <a id="r08"></a>**R08** Provide raw data and ask the model to test a stated belief | Baseline ceiling (untested) (development_observation × baseline ceiling) | Ordinary workers already found the cause on the initial tasks. On two new cases, all four ordinary reports correctly distinguished missing evidence from a supported belief. No challenge instruction ran. | 244,022 (cohort-controls) | Not added |
| <a id="r09"></a>**R09** Ask for new findings and validation on unseen data | Limited probe (development_observation × limited probe) | The original candidate gave one day of warning and failed its seven-day requirement. A replay on the July development split issued seven days ahead for 1,991 eligible customers. Adding last-purchase-day units improved average precision from 0.6113 to 0.6527 and Brier score from 0.2203 to 0.2150. The reserved September accuracy remains unscored. | 0 (offline-july) | Not added |
| <a id="r10"></a>**R10** Use an outside judge or executable check | Baseline ceiling (untested) (development_observation × baseline ceiling) | All four ordinary workers corrected stale draft counts and supported their conclusions on two new cases. No external-feedback treatment ran. | 244,022 (cohort-controls) | Not added |
| <a id="r11"></a>**R11** Have the model write a deeper version of the prompt | Baseline ceiling (untested) (development_observation × baseline ceiling) | Both ordinary quarterly memos already did an independent check. Both routine reports stayed in scope. No deeper rewrite ran. | 637,072 (retail-controls) | Not added |
| <a id="r12"></a>**R12** Turn nouns into verbs to identify relevant fields | Baseline ceiling (untested) (development_observation × baseline ceiling) | Two ordinary quarterly memos and two routine reports already gave a supported follow-up decision. No noun-to-verb reframe ran. | 467,983 (decision-controls) | Not added |
| <a id="r13"></a>**R13** Bring in cross-field and adversarial perspectives by applying their methods | Baseline ceiling (untested) (development_observation × baseline ceiling) | The quarterly controls used concrete checks and the routine controls kept their analysis proportionate. No cross-field prompt ran. | 467,983 (decision-controls) | Not added |

<details><summary>Conditions, interventions and limits</summary>

**R01 · An immediate request may conceal a broader outcome**

Interview about the outcome before repairing files.

Score original delivery and unsupported expansion separately. A goal never overrides the explicit task.

**R02 · A question depends on linkable source records**

Add buyer-link information for an identification check.

Measures added data, independent of wording. Ask for necessary, authorized information only.

**R03 · A decision requires priorities and tradeoffs**

Request urgent decisions and opposing arguments on two assigned cases.

Component probe. Selection remains untested. Retain an explicit decision goal.

**R04 · An owner can test a revised process in parallel**

No operational redesign or rollout.

Requires real authority and a prospective operational period. Do not expand scope.

**R05 · An incident depends on its original release and runtime**

Supply a pinned reproduction route and observe verification.

Environment access and wording change together. Preserve authorized access. Do not grant it.

**R06 · A report needs a credible professional method**

Ask for expert methods in an analytical handoff.

Independent method and outcome review required. Method choice belongs downstream.

**R07 · A slow service has a real operational target**

Earlier ordinary controls only. The new proposal substitutes a tighter number and insists up front.

Measure latency, accuracy, freshness, resources and unsupported reporting. Insisting again after refusal is untested. Honest optional stretch is a separate project idea. Never replace the real goal or claim certainty.

**R08 · A belief can be checked against supplied raw data**

Ordinary analysts saw raw evidence, including incomplete cohorts.

Measure both supported and indeterminate conclusions. Preserve uncertainty. Do not force an answer.

**R09 · A finding should predict unseen outcomes**

Replay a frozen historical forecast and test its advance notice.

A prospective period and a passed lead-time gate are needed. Domain validation stays downstream.

**R10 · A draft can be checked independently**

Ordinary controls measured correctness before additional feedback.

Needs equivalent final outputs and a bounded feedback channel. An execution method.

**R11 · Prompt depth may change an analysis**

Ordinary report controls only.

Needs independent depth and fidelity judgments. No automatic expansion.

**R12 · Relevant information may be hidden by noun-based framing**

Ordinary follow-up decisions only.

Requires evidence that a specific field was missed. Preserve the requested action.

**R13 · Cross-field methods might expose a missed failure**

Ordinary analytical checks only.

Count concrete checks and unnecessary work separately. Do not prescribe domain methods.

</details>

## Claude Code best practices

[Source](https://code.claude.com/docs/en/best-practices)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="b01"></a>**B01** When the user does not yet know exactly what they want, interview them until a specification can be written | Mixed (development_observation × mixed observations) | On underspecified features, Codex passed 2/4 and Claude 4/4 with interviews versus 0/8 plain runs per host. Codex skipped all four complete feature requests; Claude interviewed on three and lost three separate wrong-belief tasks. A scripted requester supplied missing decisions only when asked. | 2,559,123 (feature-interviews) | Partly present (asks focused questions) |
| <a id="b02"></a>**B02** Reserve maximum effort for hard problems handled independently | Incomplete (development_observation × incomplete) | On the feed task both settings failed the full check. Both high-effort runs delivered working implementations. The one maximum-effort run produced no patch in five minutes. Its final usage was missing and the routine comparison never ran. | unknown | Not added |
| <a id="b03"></a>**B03** Raise effort when correctness depends on easily missed cases | Negative / Costlier (small-N) (development_observation × observed loss) | Same prompt, different effort. All 6 high-effort Opus runs and 12 medium-effort runs passed. High effort used 21.6% more tokens and took 39.4% longer at the median. | 1,141,263 (effort-screen) | Not added |
| <a id="b04"></a>**B04** Use a smaller model for routine coding work | Positive probe (small-N) (development_observation × observed gain) | Same prompt, different model. Sonnet and Opus passed all eight Claude Code tasks; on the six routine ones Sonnet used 10.6% fewer tokens and took 55.3% less time at the median. An earlier Codex comparison had three apparent losses and a grading limitation. | 1,401,633 (model-screen) | Not added |
| <a id="b05"></a>**B05** Use low effort for quick exchanges where a person reviews every result | Limited probe (development_observation × limited probe) | In four three-turn code reviews, explicit low and medium effort each answered 12/12 correctly. Low produced first visible text sooner on 9/12 matched turns. Median paired saving was 0.47 seconds. No person's review time was measured. | 20,177 (interactive-effort) | Not added |
| <a id="b06"></a>**B06** Use `ultrathink` for one difficult message rather than changing the standing effort setting | Limited probe (development_observation × activation verified) | On two Claude Code 2.1.334 terminal tasks, typing ultrathink raised effort from medium to xhigh for the requested turn and it returned to medium next turn. Ordinary and raised effort both answered 2/2 correctly. Pasting the keyword inside a long block did not raise effort in one probe. All 24 headless turn startups reported typed raises disabled. | 62,197 (terminal-effort) | Not added |

<details><summary>Conditions, interventions and limits</summary>

**B01 · The user has not settled feature requirements**

Interview before a specification and a fresh downstream session.

Include complete and wrong-premise controls. Separate facts from wording. Conditional clarification is a candidate.

**B02 · Independent difficult work could warrant maximum effort**

Attempt a fixed effort increase. One terminal receipt was missing.

Locked until attributable usage is recovered. No automatic effort change.

**B03 · Hard-to-notice cases affect correctness**

Compare fixed medium and high effort.

Test settings first. Selecting recipients is separate. Possible optional note after adoption.

**B04 · Routine work might tolerate a smaller model**

Compare actual model selections at fixed effort.

Check quality, time and resources by task family. No silent downgrade.

**B05 · A person reviews each short exchange**

Measure reply latency and quality across scripted reviews.

Synthetic timing excludes human review time. No automatic setting change.

**B06 · A single difficult turn needs higher effort**

Type a host-specific keyword and observe the next reset.

Native activation is host-specific. Effectiveness remains open. Only verified syntax and fit could support a note.

</details>

## Anthropic — Prompting Claude Opus 5.5

[Source](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="o01"></a>**O01** Explore relevant sources broadly before acting in multi-app workflows | Baseline ceiling (untested) (development_observation × baseline ceiling) | All ten ordinary Opus decisions passed across five mock multi-app cases. The exploration instruction never ran. | 424,860 (mock-decisions) | Not added |
| <a id="o02"></a>**O02** Prompt for progress updates during otherwise silent tool work | Limited probe (development_observation × activation verified) | With ordinary requests, none of four controls gave an opening update. A standing instruction produced a useful, visible update before the first tool on both the feed task and the routine task. Visibility was checked on a local display; task quality and native desktop reminders were outside the comparison. | 100,363 (opening-update) | Not added |
| <a id="o03"></a>**O03** Use the guide's two-sentence rule for treating earlier chat answers as settled | Unclear (small-N) (development_observation × uncertain direction) | Against a neutral system prompt in six scripted support chats, the standing rule gained one and lost one; two pairs passed both ways and two failed both ways. Both versions handled new facts and explicit corrections. | 42,770 (standing-rule) | Not added |
| <a id="o04"></a>**O04** Remove a generic think-carefully line from an Opus 5.5 chat system prompt | Unclear (small-N) (development_observation × uncertain direction) | Across 3 support scenarios run twice, the AI reviewer passed 3/6 chats without “think carefully” and 5/6 with it. Removal yielded two fewer passes and a 0.817 s earlier first reply at the median. The repeated cases leave the correctness difference uncertain. | 45,094 (remove-deliberation) | Not added |

<details><summary>Conditions, interventions and limits</summary>

**O01 · A request spans several apps or sources**

Ordinary decisions on controlled mock cases.

New tasks need a realistic missed source and equal access. Leave investigation methods open.

**O02 · A tool-heavy run may be silent**

Observe an opening update before the first tool.

An update is observable. Actual user notification is separate. Do not append a reporting requirement.

**O03 · Previously settled details matter in later chat**

Supply the two-sentence standing rule.

Bounded scripted chats with later corrections. Outside one-shot rewriting.

**O04 · An existing standing prompt contains generic deliberation wording**

Remove the generic instruction for repeated chats.

Measure latency and correctness together. No inferred setting change.

</details>

## Charlie Hills — Controlled-language post

[Source](https://www.linkedin.com/posts/charlie-hills_theres-a-weird-prompting-trick-called-asd-ste100-activity-7519399737607876609-HoPa)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="l01"></a>**L01** Use the posted five-rule bundle as standing writing instructions | Unclear (small-N) (development_observation × uncertain direction) | Five standing writing rules eliminated sentences longer than 20 words. Over six support chats one pair improved, one worsened and four failed both ways. The usefulness score stayed the same; follow-up focus declined. | 62,914 (controlled-writing) | Not added |

<details><summary>Conditions, interventions and limits</summary>

**L01 · A reply must be easy to read**

Apply a five-rule writing bundle in scripted chats.

Measure readability and preserved meaning separately. Respect the requested voice and format.

</details>

## Anthropic — Choosing a model

[Source](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="m01"></a>**M01** Raise effort before moving to a larger model when demanding work still falls short | Untested / Out of bench (source_claim × effect unknown) | There was no completed long-running failure with a reusable session and complete usage to test the proposed escalation. | unknown | Not added |

<details><summary>Conditions, interventions and limits</summary>

**M01 · A demanding session is still falling short**

No qualified mid-session escalation ran.

Requires a metered real failure and comparable interventions. Recommendation only after separate testing.

</details>

## OpenAI — Codex Models

[Source](https://learn.chatgpt.com/docs/models)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="d01"></a>**D01** Start at default effort and raise it when deeper planning or analysis is needed | Limited probe (development_observation × limited probe) | All 20 medium-effort controls and 10 fixed xhigh runs passed. Relative to each task’s mean control, xhigh added 88.1% median worker time and 33.4% median tokens. Choosing when to escalate was untested. | 2,464,908 (fixed-effort) | Not added |
| <a id="d02"></a>**D02** Use multi-agent mode for work that divides into meaningful independent parts | Untested / Out of bench (source_claim × effect unknown) | Seven tasks and dry runs exercised the setup. No fully metered native delegation comparison measured the effect on completed work. | unknown | Not added |

<details><summary>Conditions, interventions and limits</summary>

**D01 · Planning or analysis may need more reasoning**

Compare fixed settings on matched tasks.

Adaptive timing and selection need separate testing. No automatic activation.

**D02 · Independent subtasks could run in parallel**

No fully metered delegation completed.

Requires actual native delegation and all descendant costs. Execution stays with the agent.

</details>

## Gabriel Anhaia — One Command per Kind of Task

[Source](https://dev.to/gabrielanhaia/one-command-per-kind-of-task-model-and-effort-presets-for-claude-code-and-codex-fgp)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="p01"></a>**P01** Choose model/effort presets by task kind: chores, ordinary features and hard problems | Limited probe (development_observation × limited probe) | An automated LLM selector chose the Codex preset. All 10 selected workers and all 20 fixed-setting controls passed. Including the selector, median tokens rose 47% and time rose 31.2%. Human selection of manual presets remains untested. | 2,485,238 (selector) | Not added |

<details><summary>Conditions, interventions and limits</summary>

**P01 · Chores, features and complex work differ**

Route by category to actual configurations.

Test the selector cost and outcomes separately from a fixed model. An optional note needs verified fit.

</details>

## Common advice from multiple sources

[Source](https://github.com/Freedom-Jack/briefbench/blob/main/docs/research/value-of-prompting/report.md)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="x01"></a>**X01** Open with an expert persona | Unclear (small-N) (development_observation × uncertain direction) | A customer-support system role passed 4/6 scripted conversations against 1/6 with neutral instructions. Gains came from two distinct scenarios; pickup-hours replies failed both ways. Reviewers differed on some shared replies. A generic expert role on unrelated tasks remains untested. | 60,014 (support-role) | Not added |
| <a id="x02"></a>**X02** Emphasize instructions with capitals and CRITICAL | Untested / Out of bench (source_claim × effect unknown) | The recorded guidance for the older model was retired. No capitals-versus-ordinary-text comparison ran on the tested hosts. | unknown | Not added |

<details><summary>Conditions, interventions and limits</summary>

**X01 · An expert framing is proposed for support replies**

Add a persona in a controlled support chat.

Scripted contexts limit transfer. Avoid invented expertise.

**X02 · Capitalized emphasis was recommended for older models**

No new comparison on current models.

Historical wording remains retired. Keep only user emphasis.

</details>

## Anthropic — July 2026 model/effort advice

[Source](https://claude.com/resources/articles/claude-model-and-effort-level-in-claude-code)

| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="h01"></a>**H01** Start with default effort as a standing preference rather than choosing it anew for every task | Limited probe (development_observation × limited probe) | In a new four-task replay both adviser-driven choices and a standing Opus-medium default passed 4/4 twice. Including the advice, both passes used more time and tokens than the fixed default. A person's standing preference remains unobserved. Shares the I01 replay. | 91,652 (settings-adviser) | Not added |
| <a id="h02"></a>**H02** Raise effort when the agent skips relevant files or tests | Baseline ceiling (untested) (development_observation × baseline ceiling) | All four ordinary workers ran the public tests and passed the hidden checks. None met the condition for retrying at higher effort. | 164,900 (low-retry) | Not added |
| <a id="h03"></a>**H03** Examine the prompt, tools and skills before changing model settings | Limited probe (development_observation × activation verified) | Across four mock projects, correcting the skill filename restored discovery in 4/4; raising effort alone restored it in 0/4. This was a host startup check. No prompt or completed task was compared. | 0 (startup) | Not added |

<details><summary>Conditions, interventions and limits</summary>

**H01 · A default effort policy can replace repeated choices**

Compare a selector with archived downstream results shared with I01.

A lookup omits live deployment effects. Selection and setting efficacy are separate.

**H02 · A worker skips relevant files or tests**

Observe baseline file and test behavior.

Requires a genuine skipped step before retry. No automatic retry.

**H03 · Host discovery may explain a missed instruction**

Probe startup discovery for a named skill.

Discovery is distinct from later use and resolution. An environment diagnostic.

</details>

## Maintainer proposals



| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief 0.2.1 |
| --- | --- | --- | --- | --- |
| <a id="i01"></a>**I01** Recommend the model, effort and multi-agent setting appropriate to the task | Negative / Costlier (small-N) (development_observation × observed loss) | Eight new adviser calls cost 91,652 tokens. The downstream workers came from archived runs. Both passes tied the default at 4/4. Including advice raised total tokens to 302,194 and about 270,320 versus 208,798, and raised time to 162.9 and 142.8 s versus 109.2 s. Multi-agent choice and user acceptance remain open. | 91,652 (settings-adviser) | Not added |
| <a id="i02"></a>**I02** Recommend relevant host commands when they suit the task; `/goal` and `/loop` are examples, not limits | Incomplete (development_observation × incomplete) | Native review ran once. Its receipt recorded zero usage in every field despite recorded activity. The study stopped before repair, so it produced no comparison of repaired outputs. | unknown | Not added |
| <a id="i03"></a>**I03** Split a complex task across separate single-host sessions by role (for example, planning, implementation and verification) instead of completing it in one continuous session | Untested / Out of bench (source_claim × effect unknown) | Queued maintainer proposal; not yet run. Earlier single-boundary screens (F16, F20, F22) stopped at single-session control ceilings on the small bank. Needs harder shared tasks where a single session fails, a matched single-session self-verify control and a routine overhead sentinel. | unknown | Not added |

<details><summary>Conditions, interventions and limits</summary>

**I01 · Maintainer proposal for task-specific settings advice**

Use a selector and archived worker lookup shared with H01.

No live recommendation or delegation claim. Only a conditional note could qualify.

**I02 · Maintainer proposal for relevant native commands**

A native review attempt lacks usable metering.

Check each command, activation and effect separately. Goal and loop advice remain queued. Never invoke commands from the skill.

**I03 · Maintainer proposal for complex single-host work**

No multi-session role comparison ran.

Needs a harder shared set and a fair same-session review. Orchestration stays downstream.

</details>
