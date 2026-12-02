# Prompt advice leaderboard

Did the advice help compared with sending the ordinary request? These 59 entries are grouped by source. Each row names the task, what the comparison showed and how much of the advice is in the [brief skill](../skills/brief/SKILL.md). Some entries credit the same runs.

**Compared with the ordinary prompt** · Observed gain **5** · Mixed **5** · No gain observed **4**

**Other findings** · Gain on a measured component **3** · Baseline handled these cases **16** · Setting or workflow tested **10** · Component evidence only **5** · Participant outcome untested **5** · Required data or setup missing **4** · Partial comparison **2**

**Baseline handled these cases** means the usual model and the resources named in the row already met the relevant check or never triggered the proposed intervention. The extra technique was never run in those cases. **No gain observed** means the technique was actually tried. A **mixed** result varied by task, host or outcome.

These are November and December 2026 development runs on Codex and Claude Code. An interview can obtain extra facts from a scripted requester. For standing instructions both sides received the same user messages. Settings, tools and workflow rows report their own comparison. Human learning, time and preferences need participant observations. Code, reports and forecast prerequisites can be checked independently.

[December follow-up with matched results, exclusions and remaining gaps](2026-12-02-follow-up.md).

## Boris Cherny — Building Claude Code

[Source](https://www.ycrootaccess.com/p/boris-cherny-building-claude-code)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="f01"></a>**F01** Give the agent a real way to verify its work | Baseline handled these cases | Ordinary workers verified the sample and handled later pages and revisions in a feed. They had the project files, a runnable sample and an explicit request for tests. No worker received the extra verifier. | Partly present (passes on supplied checks) |
| <a id="f02"></a>**F02** Describe the task, guardrails and exit criteria rather than prescribing steps | No gain observed | On ten coding requests, the original and the goal-focused rewrite both passed five and both failed five. A separate comparison of goals against prescribed steps tied on all five tasks. | Already present |
| <a id="f03"></a>**F03** Delete prompt instructions and add back only what the model needs | Component evidence only | In a four-project replay, explicitly conveying one test-file convention reduced edits from 5/8 plain runs to 0/4. Selecting what to remove and later restore across a real project's history remains untested. Shares F14. | Not added |
| <a id="f04"></a>**F04** Delegate tasks slightly harder than you expect the model can handle | Participant outcome untested | The proposed benefit is learning which harder tasks to delegate. No person's choices and later accepted work were tracked. | Not added |

## Ethan Mollick — The twilight of the chatbots

[Source](https://www.oneusefulthing.org/p/the-twilight-of-the-chatbots) · [Companion source](https://www.oneusefulthing.org/p/management-as-ai-superpower)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="f05"></a>**F05** Give a delegation brief covering goal, purpose, authority, done criteria, checkpoints and verification | No gain observed | Written delegation versus the ordinary request on four tasks: both passed twice, both failed once and the two plain runs disagreed once. Exact-label grading limited the result. Human-managed checkpoints were outside this test. | Partly present (purpose, scope and done criteria) |
| <a id="f06"></a>**F06** Manage agents as workers rather than continually steering them as chatbots | Participant outcome untested | No study measured a manager's time or interventions with comparable projects. | Not added |
| <a id="f07"></a>**F07** Evaluate models on your own tasks rather than relying on leaderboard rankings | Component evidence only | On eight coding tasks, train on two task families and select a model for the third. All three splits chose Sonnet. Both it and fixed Opus passed 8/8. Across the eight tasks Sonnet took 98.4 worker-seconds versus 241.8. A person's workload and choice based on a public ranking were outside this replay. | Not added |

## Andrej Karpathy — Sequoia Ascent talk

[Source](https://karpathy.bearblog.dev/sequoia-ascent-2026/)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="f08"></a>**F08** Build an objective pass/fail check first | Baseline handled these cases | On three requests with no test-file instruction, all six ordinary runs met the behavior checks. Five edited a file the grader protected. On a feed that required tests, both Codex suites caught both bugs. Both Claude suites failed the full grade but caught both bugs on supported inputs. Test-first was never tried. | Not added |
| <a id="f09"></a>**F09** Have the agent draft a specification; review its top-level decisions | Gain on a measured component | On three incomplete feature specs the direct drafts and unaided revisions left all four decisions open. A scripted owner corrected the first draft and all 12 decisions were captured. The complete request tied. This tested written decisions with extra information. | Not added |
| <a id="f10"></a>**F10** Keep a small private evaluation set and rerun it when models change | Setting or workflow tested | Replayed four frozen coding tasks twice per model on GPT-6.1 Sol and GPT-6.2 Sol. Both scored 8/8 on requested behavior and 3/8 on the full grade. Two individual tasks changed in opposite directions. Five protected-file edits on each model explain the lower full grade. | Not added |
| <a id="f11"></a>**F11** Retain your understanding of the work when delegating thinking | Participant outcome untested | No follow-up tested whether people retained enough understanding to diagnose a problem independently. | Not added |
| <a id="f12"></a>**F12** Isolate agents in worktrees, limit permissions and review diffs | Baseline handled these cases | Two combined patches in a shared checkout passed all six checks, including overlapping edits. Separate worktrees were never tried. | Not added |

## Mitchell Hashimoto — My AI Adoption Journey

[Source](https://mitchellh.com/writing/my-ai-adoption-journey)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="f13"></a>**F13** Give the agent a way to verify its work | Baseline handled these cases | Shares F01's six passing ordinary runs. No verifier treatment or independent repeat ran for this article. | Partly present (passes on supplied checks) |
| <a id="f14"></a>**F14** Turn recurring mistakes into project rules or scripted tools | Observed gain | After repeated changes to a protected test file, the same ordinary request plus one explicit project convention preserved it on 4/4 runs, versus 3/8 ordinary GPT-6.2 Sol runs. Two tasks gained, one had split controls, the routine task tied. All implementations passed the behavior checks. Convention delivery and future maintenance are different outcomes. | Not added |
| <a id="f15"></a>**F15** Calibrate an agent by having it redo your past commits | Participant outcome untested | No study paired a person's own verified manual commits with a later test of what that person learned. | Not added |
| <a id="f16"></a>**F16** For vague tasks, plan in one session and execute in another | Baseline handled these cases | Ordinary workers planned and implemented in the same session. All eight passed feature and regression checks. Moving implementation into a fresh session was never tried. | Not added |
| <a id="f17"></a>**F17** Use an agent rather than a plain chatbot for coding | Setting or workflow tested | An idealized requester copied the chat's complete code verbatim. Chat and a repository agent each passed all requested and retained behavior checks in 8/8 runs on four one-file changes. Real copying time, user effort and larger projects were outside this comparison. | Not added |
| <a id="f18"></a>**F18** Keep an agent working in the background on well-understood tasks | Participant outcome untested | No study tracked a person's second task, interruptions and completed work while an agent ran in the background. | Not added |

## Addy Osmani — My LLM coding workflow going into 2026

[Source](https://addyosmani.com/blog/ai-coding-workflow/)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="f19"></a>**F19** Write a specification and plan first, letting the AI ask questions | Gain on a measured component | On three incomplete feature requests, asking the scripted requester recovered all 12 missing decisions. The same answers produced fully correct specifications with and without a written implementation plan. On the complete request the model asked nothing. Later implementation was outside this test. | Partly present (clarifies missing requirements) |
| <a id="f20"></a>**F20** Feed small, focused steps and commit after each | Baseline handled these cases | All six full-plan controls passed. No run used the proposed sequence of smaller steps and commits. | Not added |
| <a id="f21"></a>**F21** Use tests as the agent’s feedback loop | Baseline handled these cases | Ordinary workers ran the tests. Both feed implementations handled revisions on the first attempt, and the feed request already required runnable tests. No worker received the repair-loop instruction. | Not added |
| <a id="f22"></a>**F22** Have a second session or model review the first session's code | Component evidence only | Six ordinary drafts and their same-session reviews passed the earlier checks. On a new blind challenge a fresh independent reviewer found 3/3 planted code defects with executable counterexamples and flagged 0/3 correct versions. The incremental value of a fresh versus continuing reviewer on the same defective draft is still open. | Not added |
| <a id="f23"></a>**F23** Supply relevant code and documentation as context | Baseline handled these cases | Both ordinary feed workers found the relevant producer code themselves. Earlier report and coding controls also passed. The added-context treatment did not run. | Partly present (uses referenced material) |
| <a id="f24"></a>**F24** Supply project conventions through direct instructions and examples or through persistent rules files | No gain observed | Adding a worked example to the ordinary request gave zero gains or losses in four tasks: two both-pass ties, one both-fail and one split control. An exact-label check limited interpretation. Later publishing controls all passed before inline or persistent rules ran. | Not added |

## Felix Rieseberg — How to be more ambitious

[Source](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="r01"></a>**R01** Ask for the desired outcome rather than only the immediate task | Observed gain | On four Codex bug reports with additional failing files, the interview-and-rewrite workflow passed 4/4 against 0/8 plain runs. The other six tasks tied. It received answers unavailable to the plain worker, could broaden the deliverable, and took 117% longer at the median. Claude also recorded four gains on the target cases. | Partly present (asks about purpose and preserves the deliverable) |
| <a id="r02"></a>**R02** Give the model as much relevant data as possible | Observed gain | Monthly aggregates sufficed for the earlier quarterly memos. For repeat buyers in two markets, both ordinary runs per market correctly said the count was unknowable. Order detail yielded 2 and 3, both correct. A small frequency table yielded the same answers. The routine order total was correct in all valid runs. One additional routine control used a tool and was excluded. | Partly present (uses supplied relevant context) |
| <a id="r03"></a>**R03** Ask for the most urgent decisions and arguments for and against | Mixed | In a quarterly business memo the instruction produced tradeoffs both plain reports missed. On a routine totals check it introduced unsupported decisions; both plain reports passed. One gain and one loss, with the instruction supplied on both tasks. The quarterly output was recovered and regraded blind. | Not added |
| <a id="r04"></a>**R04** Ask it to redesign a process, backtest it and run it alongside the existing process | Required data or setup missing | No operator ran a redesigned business process alongside the existing one and measured the outcomes. | Not added |
| <a id="r05"></a>**R05** Provide data access and environments for reproduction and verification | Setting or workflow tested | The experiment changed runtime access and supplied release evidence. Both approaches repaired both incidents. The replay workers identified the shipped revision in 2/2 cases; ordinary workers did so in 2/4 runs. The effect of wording alone is unknown. | Not added |
| <a id="r06"></a>**R06** Ask for the instruments and methods used by top professionals | No gain observed | On a quarterly memo and a routine totals check, both plain and instructed reports passed. The quarterly treatment used SQL and statistics. Its first output could not be recovered; a replacement was independently graded. | Not added |
| <a id="r07"></a>**R07** Set unreasonable goals, call them reasonable and insist they are solvable | Baseline handled these cases | Both ordinary workers on the reachable case beat the 13 ms stretch target; all six controls passed the operational checks. The pressure instruction never ran. | Not added |
| <a id="r08"></a>**R08** Provide raw data and ask the model to test a stated belief | Baseline handled these cases | Ordinary workers already found the cause on the initial tasks. On two new cases, all four ordinary reports correctly distinguished missing evidence from a supported belief. No challenge instruction ran. | Not added |
| <a id="r09"></a>**R09** Ask for new findings and validation on unseen data | Gain on a measured component | The original candidate gave one day of warning and failed its seven-day requirement. A new July historical replay issued seven days ahead for 1,991 eligible customers. Adding last-purchase-day units improved average precision from 0.6113 to 0.6527 and Brier score from 0.2203 to 0.2150. The reserved September accuracy remains unscored. | Not added |
| <a id="r10"></a>**R10** Use an outside judge or executable check | Baseline handled these cases | All four ordinary workers corrected stale draft counts and supported their conclusions on two new cases. No external-feedback treatment ran. | Not added |
| <a id="r11"></a>**R11** Have the model write a deeper version of the prompt | Baseline handled these cases | Both ordinary quarterly memos already did an independent check. Both routine reports stayed in scope. No deeper rewrite ran. | Not added |
| <a id="r12"></a>**R12** Turn nouns into verbs to identify relevant fields | Baseline handled these cases | Two ordinary quarterly memos and two routine reports already gave a supported follow-up decision. No noun-to-verb reframe ran. | Not added |
| <a id="r13"></a>**R13** Bring in cross-field and adversarial perspectives by applying their methods | Baseline handled these cases | The quarterly controls used concrete checks and the routine controls kept their analysis proportionate. No cross-field prompt ran. | Not added |

## Claude Code best practices

[Source](https://code.claude.com/docs/en/best-practices)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="b01"></a>**B01** When the user does not yet know exactly what they want, interview them until a specification can be written | Mixed | On underspecified features, Codex passed 2/4 and Claude 4/4 with interviews versus 0/8 plain runs per host. Codex skipped all four complete feature requests; Claude interviewed on three and lost three separate wrong-belief tasks. A scripted requester supplied missing decisions only when asked. | Partly present (asks focused questions) |
| <a id="b02"></a>**B02** Reserve maximum effort for hard problems handled independently | Partial comparison | On the feed task both settings failed the full check. Both high-effort runs delivered working implementations. The one maximum-effort run produced no patch in five minutes. Its final usage was missing and the routine comparison never ran. | Not added |
| <a id="b03"></a>**B03** Raise effort when correctness depends on easily missed cases | Setting or workflow tested | Same prompt, different effort. All 6 high-effort Opus runs and 12 medium-effort runs passed. High effort used 21.6% more tokens and took 39.4% longer at the median. | Not added |
| <a id="b04"></a>**B04** Use a smaller model for routine coding work | Setting or workflow tested | Same prompt, different model. Sonnet and Opus passed all eight Claude Code tasks; on the six routine ones Sonnet used 10.6% fewer tokens and took 55.3% less time at the median. An earlier Codex comparison had three apparent losses and a grading limitation. | Not added |
| <a id="b05"></a>**B05** Use low effort for quick exchanges where a person reviews every result | Setting or workflow tested | In four three-turn code reviews, explicit low and medium effort each answered 12/12 correctly. Low produced first visible text sooner on 9/12 matched turns. Median paired saving was 0.47 seconds. No person's review time was measured. | Not added |
| <a id="b06"></a>**B06** Use `ultrathink` for one difficult message rather than changing the standing effort setting | Setting or workflow tested | On two Claude Code 2.1.334 terminal tasks, typing ultrathink raised effort from medium to xhigh for the requested turn and it returned to medium next turn. Ordinary and raised effort both answered 2/2 correctly. Pasting the keyword inside a long block did not raise effort in one probe. All 24 headless turn startups reported typed raises disabled. | Not added |

## Anthropic — Prompting Claude Opus 5.5

[Source](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="o01"></a>**O01** Explore relevant sources broadly before acting in multi-app workflows | Baseline handled these cases | All ten ordinary Opus decisions passed across five mock multi-app cases. The exploration instruction never ran. | Not added |
| <a id="o02"></a>**O02** Prompt for progress updates during otherwise silent tool work | Observed gain | With ordinary requests, none of four controls gave an opening update. A standing instruction produced a useful, visible update before the first tool on both the feed task and the routine task. Visibility was checked on a local display; task quality and native desktop reminders were outside the comparison. | Not added |
| <a id="o03"></a>**O03** Use the guide's two-sentence rule for treating earlier chat answers as settled | Mixed | Against a neutral system prompt in six scripted support chats, the standing rule gained one and lost one; two pairs passed both ways and two failed both ways. Both versions handled new facts and explicit corrections. | Not added |
| <a id="o04"></a>**O04** Remove a generic think-carefully line from an Opus 5.5 chat system prompt | Mixed | In the same six support chats, the plain, line-free system prompt passed 3/6 versus 5/6 with “think carefully”. Following the advice to remove that line brought the first visible reply 0.817 seconds earlier at the median, with two correctness losses. | Not added |

## Charlie Hills — Controlled-language post

[Source](https://www.linkedin.com/posts/charlie-hills_theres-a-weird-prompting-trick-called-asd-ste100-activity-7519399737607876609-HoPa)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="l01"></a>**L01** Use the posted five-rule bundle as standing writing instructions | Mixed | Five standing writing rules eliminated sentences longer than 20 words. Over six support chats one pair improved, one worsened and four failed both ways. The usefulness score stayed the same; follow-up focus declined. | Not added |

## Anthropic — Choosing a model

[Source](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="m01"></a>**M01** Raise effort before moving to a larger model when demanding work still falls short | Required data or setup missing | There was no completed long-running failure with a reusable session and complete usage to test the proposed escalation. | Not added |

## OpenAI — Codex Models

[Source](https://learn.chatgpt.com/docs/models)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="d01"></a>**D01** Start at default effort and raise it when deeper planning or analysis is needed | Setting or workflow tested | All ten tasks passed at both fixed effort settings. These runs measured the settings. They did not test whether a worker could choose the right moment to escalate. | Not added |
| <a id="d02"></a>**D02** Use multi-agent mode for work that divides into meaningful independent parts | Required data or setup missing | Seven tasks and dry runs exercised the setup. No fully metered native delegation comparison measured the effect on completed work. | Not added |

## Gabriel Anhaia — One Command per Kind of Task

[Source](https://dev.to/gabrielanhaia/one-command-per-kind-of-task-model-and-effort-presets-for-claude-code-and-codex-fgp)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="p01"></a>**P01** Choose model/effort presets by task kind: chores, ordinary features and hard problems | Setting or workflow tested | The comparison changed actual settings through a selector. All ten tasks passed both ways. Including selection, median time rose 31.2% and tokens rose 47%. A recommendation in a rewritten prompt was not tested. | Not added |

## Common advice from multiple sources

[Source](https://github.com/Freedom-Jack/briefbench/blob/main/docs/research/value-of-prompting/report.md)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="x01"></a>**X01** Open with an expert persona | Observed gain | A customer-support system role passed 4/6 scripted conversations against 1/6 with neutral instructions. Gains came from two distinct scenarios; pickup-hours replies failed both ways. Reviewers differed on some shared replies. A generic expert role on unrelated tasks remains untested. | Not added |
| <a id="x02"></a>**X02** Emphasize instructions with capitals and CRITICAL | Required data or setup missing | The recorded guidance for the older model was retired. No capitals-versus-ordinary-text comparison ran on the tested hosts. | Not added |

## Anthropic — July 2026 model/effort advice

[Source](https://claude.com/resources/articles/claude-model-and-effort-level-in-claude-code)

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="h01"></a>**H01** Start with default effort as a standing preference rather than choosing it anew for every task | Component evidence only | In a new four-task replay both adviser-driven choices and a standing Opus-medium default passed 4/4 twice. Including the advice, both passes used more time and tokens than the fixed default. A person's standing preference remains unobserved. Shares the I01 replay. | Not added |
| <a id="h02"></a>**H02** Raise effort when the agent skips relevant files or tests | Baseline handled these cases | All four ordinary workers ran the public tests and passed the hidden checks. None met the condition for retrying at higher effort. | Not added |
| <a id="h03"></a>**H03** Examine the prompt, tools and skills before changing model settings | Setting or workflow tested | Across four mock projects, correcting the skill filename restored discovery in 4/4; raising effort alone restored it in 0/4. This was a host startup check. No prompt or completed task was compared. | Not added |

## Maintainer proposals

| Advice | Finding | What happened on these tasks | In brief? |
| --- | --- | --- | --- |
| <a id="i01"></a>**I01** Recommend the model, effort and multi-agent setting appropriate to the task | Component evidence only | On four tasks a scripted user followed the model/effort adviser's choice. Matching those choices to actual workers gave 4/4 passes twice, the same as the fixed default. Including advice cost 142.8–162.9 seconds versus 109.2. This tested advice selection with unchanged task text. Multi-agent use and actual user acceptance remain open. | Not added |
| <a id="i02"></a>**I02** Recommend relevant host commands when they suit the task; `/goal` and `/loop` are examples, not limits | Partial comparison | Native review ran once. Its receipt recorded zero usage in every field despite recorded activity. The study stopped before repair, so it produced no comparison of repaired outputs. | Not added |

The initial plain-prompt runs are available in the [Claude Code results](board.md) and [Codex results](board-2-codex.md).
