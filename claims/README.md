# Claim cards

A claim card records one prompting claim: a single recommendation that can be traced to its source and tested. It is not a summary of an article. An essay with ten pieces of advice can give ten cards.

The [central backlog](../BACKLOG.md) is the broader intake, including maintainer ideas, command/workflow proposals, untriaged article themes and retired cards. The cards cover a subset of that intake. Scope rules below still determine what may become a claim card or enter the skill.

**Only advice that people have posted gets a card.** The [current research policy](../docs/design.md#research-scope-and-product-boundary) covers publicly documented prompt content, model settings, command recommendations and workflows initiated through prompts. This supersedes the old blanket setup/workflow exclusion; historical decisions retain their dates and links to [current reassessment](../docs/status/2026-11-23-scope-reassessment.md). Research eligibility, implemented support, evaluation readiness and suitability for `brief` are separate. Project inventions, including 0.2.0's own instructions, are not posted tricks. A command/workflow must retain its actual source condition and mechanism; a missing runner or human review is a prerequisite, not a scope exclusion.

Each card says who made the claim, what outside evidence exists, whether the claim could ever belong in the `brief` skill, and how briefbench could test it, on the kind of work its source is about.

**A card is not an endorsement.** It does not mean the claim is true, that briefbench recommends it, or that the skill will adopt it. **No posted trick has been adopted.** Completed development executions are recorded separately from public confirmatory evidence and unresolved validity/fidelity reviews. The one public test scored so far tested the skill's own question section, not posted advice ("Tests of the skill's own instructions", below). The outside evidence on each card comes from the project's research reports.

## Where cards live

Cards live in this folder, one file per claim, named `<id>.md`. They are public. A card paraphrases its source and links to it. It never copies an outside source's text: quote at most a few words, and only when a paraphrase would lose the meaning. The project's own research reports, in [docs/research/](../docs/research/README.md), are part of this repository and may be quoted. Never put private prompts, answers, outputs or keys in a card.

## The cards

The first cards come from the project's research, read on 4 Nov 2026: the [value of prompting report](../docs/research/value-of-prompting/report.md), with its case study of Felix Rieseberg's essay, its five practitioner cases and the common advice it recorded, and the [prompting technique benchmarks report](../docs/research/prompting-technique-benchmarks/report.md). A card's numbers are the report's; check the report before reusing one. Where a card gives no model era for a study, the report gives none. Cards added on 6 Nov 2026 come from recent posts and guides, read that day. On 18 Nov 2026 seven cards were removed: two for advice about the agent's setup (verify with something other than the model, and the Karpathy-inspired CLAUDE.md) and five for the value report's own suggestions. They are in git at commit c893ab2. On 20 Nov 2026 seven settings cards were added, from Anthropic's and OpenAI's current guides and one practitioner post, read that day ([settings advice report](../docs/research/settings-advice/report.md)). They initially waited for settings arms; the [24 Nov components and grading audit](../docs/status/2026-11-24-settings-components.md) record the first implementation and executions.

The current article queue retains the date and conditions of each source. A present-day recommendation needs current support for the model, host and task in question. Each development result names the version and scope it actually tested. [Source reassessment](../docs/status/2026-11-23-scope-reassessment.md)

| Card | From | Kind | Skill fit | Status | Stage | Plan | N | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [Ask for the outcome, not the task](outcome-over-task.md) | Rieseberg's essay | specification | conditional | candidate | — | — | — | — |
| [Set unreasonable goals and insist they can be met](unreasonable-goals.md) | Rieseberg's essay | wording | no | deferred | — | — | — | — |
| [Have the model write a deeper version of the prompt](depth-rewrite.md) | Rieseberg's essay | domain-method | no | candidate | — | — | — | — |
| [Bring in other fields](range-other-fields.md) | Rieseberg's essay | domain-method | no | deferred | — | — | — | — |
| [A goal, scope and done brief instead of steps](goal-brief-over-steps.md) | Cherny's talk | specification | conditional | tested | — | — | — | — |
| [Specify the delegation contract in the prompt](delegation-brief.md) | Mollick and Ethen Team | specification | conditional | tested | — | — | — | — |
| [Supply relevant code and documentation in the prompt](supply-relevant-context.md) | Osmani's workflow | specification | conditional | deferred | — | — | — | — |
| [Give the coding agent a runnable check of its work](worker-verification.md) | Cherny and Hashimoto | workflow | no | deferred | — | — | — | — |
| [Supply an inline example of the requested project convention](inline-project-example.md) | Osmani, 4 Jan 2026 | specification | conditional | tested | — | — | — | — |
| [Repeat explicit project conventions in the coding request](direct-project-rule.md) | Osmani, 4 Jan 2026 | specification | conditional | deferred | — | — | — | — |
| [Load project rules from the native instructions file](native-project-rule.md) | Osmani, 4 Jan 2026 | workflow | no | deferred | — | — | — | — |
| [Build an objective check before implementing the change](write-check-first.md) | Karpathy’s Sequoia talk | workflow | no | deferred | — | — | — | — |
| [Plan and execute vague coding work in separate sessions](separate-planning-session.md) | Hashimoto, 5 Feb 2026 | workflow | no | deferred | — | — | — | — |
| [Deliver plan steps one at a time, testing and committing each](stage-test-and-commit.md) | Osmani’s workflow | workflow | no | deferred | — | — | — | — |
| [Run project tests during implementation and repair failures](test-feedback-loop.md) | Osmani’s workflow | workflow | no | deferred | — | — | — | — |
| [Ask a fresh session or another model to review the draft](fresh-code-review.md) | Osmani’s workflow | workflow | no | deferred | — | — | — | — |
| [Get independent feedback on the draft before finalizing](independent-draft-feedback.md) | Rieseberg’s workflow | workflow | no | deferred | — | — | — | — |
| [Give the coding agent access to the affected runtime](affected-runtime-replay.md) | Rieseberg’s workflow | workflow | no | tested | — | — | — | — |
| [Provide the underlying data for a quarterly review](supply-relevant-data.md) | Rieseberg’s workflow | workflow | no | candidate | — | — | — | — |
| [Prioritize urgent decisions and examine alternative directions](prioritize-retail-decisions.md) | Rieseberg’s workflow | workflow | no | tested | — | — | — | — |
| [Use professional analytical instruments in a retail review](use-professional-analytic-methods.md) | Rieseberg’s workflow | workflow | no | tested | — | — | — | — |
| [Simulate historical behavior and test an early non-return signal](retail-early-signal.md) | Rieseberg’s workflow | workflow | no | candidate | — | — | — | — |
| [Isolate concurrent coding agents in worktrees and review their diffs](managed-worktrees.md) | Karpathy’s talk | workflow | no | candidate | — | — | — | — |
| [Open with an expert persona](expert-persona.md) | Common advice | wording | no | tested | — | — | — | — |
| [Emphasize rules with capitals and CRITICAL](caps-emphasis.md) | Common advice | wording | no | not-testable | — | — | — | — |
| [Test your belief against the raw data](test-your-belief.md) | Rieseberg's essay | specification | conditional | deferred | — | — | — | — |
| [Let Claude interview you until it could write the spec](ask-questions-first.md) | Claude Code's docs | specification | yes | deferred | — | — | — | — |
| [Tell Claude to explore broadly before settling](explore-broadly.md) | Anthropic's Opus 5.5 guide | wording | no | deferred | — | — | — | — |
| [Make the model write in controlled language](controlled-language.md) | LinkedIn post | wording | conditional | tested | — | — | — | — |
| [Save max effort for hard problems Claude works on alone](max-effort-for-hard-solo-work.md) | Claude Code's docs | settings | conditional | tested | — | — | — | — |
| [Raise effort when the work turns on easily missed cases](raise-effort-for-easy-to-miss-cases.md) | Claude Code's docs | settings | conditional | tested | — | — | — | — |
| [Use a smaller model for routine coding work](smaller-model-for-routine-work.md) | Claude Code's docs | settings | conditional | tested | — | — | — | — |
| [Raise effort before switching to a bigger model](effort-before-model.md) | Anthropic's model guide | settings | conditional | deferred | — | — | — | — |
| [Use native code review before repairing a change](native-review-before-repair.md) | OpenAI code review guide | command | conditional | deferred | — | — | — | — |
| [Start with the default effort](default-effort-first.md) | OpenAI's Codex docs | settings | conditional | tested | — | — | — | — |
| [Use multi-agent mode only when the work divides into parts](multi-agent-for-divisible-work.md) | OpenAI's Codex docs | settings | conditional | deferred | — | — | — | — |
| [Pick model and effort by the kind of task](presets-by-task-kind.md) | Anhaia's post | settings | conditional | tested | — | — | — | — |

**The board.** Since 9 Nov 2026 this table is also the board of public results ([design](../docs/design.md), "A method for public results"). Its last four columns record each claim's tests:
- *Stage*: `first test`, `replicated` (a second test agreed), `not replicated` (a second test didn't agree), or `—` before any test. Development runs, such as pilots and calibrations, never appear here.
- *Plan*: a link to the commit of each test's published plan.
- *N*: the trials of each kind of task, such as `130 + 100`.
- *Result*: the decision label ([protocol](../docs/experiment-protocol.md), section 10), with each arm's pass rate and the difference with its 95% interval, for each kind of task.

### By article

**26 November 2026.** Among the five practitioner articles, F02, F05 and the inline-example form of F24 completed paired comparisons. Several other treatments stopped when ordinary workers already passed the relevant checks. An independent agent reviewer accepted the two F12 shared-checkout diffs. F13 shares F01’s result. Each entry’s current disposition, scope and measured cost are in the [59-entry leaderboard](../bench/campaign.md).

| Practitioner article | Recommendations | What the bench found | In brief |
| --- | --- | --- | --- |
| Boris Cherny, *Building Claude Code* | [F01–F04](../BACKLOG.md#boris-cherny--building-claude-code) | F02 goal/guardrails versus steps gave five all-pass ties. The runnable verification screen stopped at 6/6 passing source controls. All six issued their own sample comparison. F03 has distinct builder and project forms. F03/F04 need repeated observations. [Verification](worker-verification.md) · [F02](goal-brief-over-steps.md#direct-comparison-results) · [F03](../docs/status/2026-11-26-instruction-maintenance.md#f03-removing-and-restoring-instructions) | No |
| Ethan Mollick, *The twilight of the chatbots* and its companion essay | [F05–F07](../BACKLOG.md#ethan-mollick--the-twilight-of-the-chatbots) | Written delegation passed 2/4 versus 5/8 controls, with no gains or losses. All relevant executions delivered a timely checkpoint and respected authority. The grade also depended on a label the task left implicit. F06/F07 need participant work. [Written component](delegation-brief.md) | No |
| Andrej Karpathy, Sequoia Ascent talk | [F08–F12](../BACKLOG.md#andrej-karpathy--sequoia-ascent-talk) | All six source controls passed the behavior checks without a test-first instruction. F08 stopped before treatment. Both F12 shared checkouts passed 6/6 raw checks. The independent blind reviewer accepted both diffs, so the separate-worktree treatment stopped. The other recommendations concern real human decisions or later learning and fall outside the bench. [F08 controls and grading](../docs/status/2026-11-26-regression-results.md) · [F12 controls](../docs/status/2026-11-26-worktree-controls.md) | No |
| Mitchell Hashimoto, *My AI Adoption Journey* | [F13–F18](../BACKLOG.md#mitchell-hashimoto--my-ai-adoption-journey) | F13 shares the runnable-verification ceiling and runs with F01. F14's archive review isolated a Git environment fault. A [follow-up audit](../docs/status/2026-11-26-technical-closeout.md#f14-recurring-project-mistakes) found no repeated qualifying worker mistake. Prevention across a real project is outside scope. In F16, all six source controls passed both feature and retention checks in the original planning session. The fresh-session arm stopped there. [Verification](worker-verification.md) · [F14](../docs/status/2026-11-26-instruction-maintenance.md#f14-recurring-mistakes) · [F16](separate-planning-session.md#status) | No |
| Addy Osmani, *My LLM coding workflow going into 2026* | [F19–F24](../BACKLOG.md#addy-osmani--my-llm-coding-workflow-going-into-2026) | The inline example passed 2/4 versus 5/8 controls with no gains or losses. The code-context controls passed 8/8 relevant checks, stopping treatment. All eight F21 controls spontaneously ran the suite and passed on their first try. Treatment stopped. All six full-plan controls passed both F20 grades. In F22, all six drafts and revisions passed and the continuing reviewers reported zero findings. On the report projects, F23’s API notes and both F24 rule-placement comparisons stopped at their respective control ceilings. [Example](inline-project-example.md) · [Context](supply-relevant-context.md) · [F20](stage-test-and-commit.md#prepared-development-screen) · [F21](test-feedback-loop.md) · [F22](fresh-code-review.md) · [Direct rules](direct-project-rule.md) · [Hosted report controls](../docs/status/2026-11-26-report-contracts.md) | No |

The [campaign table](../bench/campaign.md) explains each public decision. The local planning command also retains estimates for reproducing the original human-reviewed protocols. The [24 November record](../docs/status/2026-11-24-article-next.md#workflows-and-evidence-still-needed) preserves the original designs.

| Other source or study | What the bench found | In brief |
| --- | --- | --- |
| Felix Rieseberg, *How to be more ambitious* (R01–R13) | The outcome rewrite improved some task scores but could change the requested deliverable. Runtime verification improved with no correctness gain. Asking for urgent decisions and tradeoffs helped the quarterly memo and hurt the routine check. Requiring analytical methods tied on both assignments. A new forecasting signal supplied one day of warning against a seven-day requirement. The two mock decision studies stopped when plain memos already gave grounded advice. [Runtime and targets](../docs/status/2026-11-26-rieseberg-results.md) · [Reviewed memos and forecast](../docs/status/2026-11-26-agent-reviewed-comparisons.md#r02) · [Cohort reports](../docs/status/2026-11-26-coverage-followup.md#cohort-results) · [Reader activities and cross-field methods](range-other-fields.md#mock-decision-results) | No |
| Anthropic, Claude Code best practices (B01–B06) | The [interview](ask-questions-first.md) gained 2, lost 0 and tied on 8 in the Codex screen, below the threshold of 3 net gains. Ten briefs await fidelity review. The [smaller-model comparison](smaller-model-for-routine-work.md) recorded three raw regressions on Codex with a grading limitation. [On Claude Code](../docs/status/2026-11-26-settings-results.md), high-effort Opus tied on all six tasks and used 21.6% more tokens at the median. Medium-effort Sonnet tied on all eight and used 10.6% fewer tokens at the median on the six routine tasks. [B02](max-effort-for-hard-solo-work.md) timed out on the incremental feed at maximum effort. Usage was missing, so the routine maximum-effort run was skipped. B05 needs real human steering. B06 needs a host with [typed effort override enabled](../docs/status/2026-11-24-article-next.md#archived-startup-receipts). | No |
| Anthropic, *Choosing a model* (M01) and July model/effort guidance (H01–H03) | The [retry audit](../docs/status/2026-11-24-article-next.md#failure-triggered-retries) found zero reusable first-attempt failures. Reusing B03’s tasks, [H01’s effort component](../docs/status/2026-11-26-settings-results.md#h01-standing-effort-preference) preserved observed passes with more tokens and time when four repairs used high effort. Human effort choices remain unmeasured. All four H02 workers ran the tests and passed. None qualified for a higher-effort retry. [M01](effort-before-model.md) needs long-horizon failures and included Fable access. [H03](../docs/status/2026-11-24-article-next.md#h03-offline-skill-registration-check) measured a setup fault on four mock projects. Fixing the filename restored discovery on all four. Raising effort alone restored none. | No |
| OpenAI, *Codex Models* (D01–D02) | Medium versus extra-high effort on ten tasks gave ten both-pass ties on the frozen checks. Extra-high took a median 88% more time and 33% more tokens. The earlier grader has [known limitations](../docs/status/2026-11-24-grading-audit.md). [D02](multi-agent-for-divisible-work.md#status) has frozen shared cases, startup pins and a candidate child-usage receipt path. The full native delegation and child-usage study is outside this inexpensive bench. [Component results](../bench/board-settings-1-codex.md) | No |
| Gabriel Anhaia, *One Command per Kind of Task* (P01, related to I01) | The settings-selection policy passed 10/10 against 20/20 control runs. Including selection, the median task took 31.2% longer and used 47.0% more tokens. [Policy results](../docs/status/2026-11-24-policy-native-batches.md#settings-policy-result-complete) | No |
| OpenAI, native code review (part of the I02 command study) | The first review returned findings with unknown usage. The run stopped before repair, with 0/4 downstream comparisons completed. An offline native invocation recovered fixture usage from its persistent child. The earlier ephemeral receipt remains unavailable. [Execution record](native-review-before-repair.md) | No |
| Anthropic, *Prompting Claude Opus 5.5* (O01–O04) | All ten ordinary workers made the correct decisions across five mock desk cases, stopping O01 before treatment. The chat instruction about settled answers had one gain and one loss. Removing “think carefully” shortened the first reply by a median 0.817 seconds and lost correctness on two of six conversations. [Decision results](explore-broadly.md#five-case-decision-results-27-november) · [Progress updates](../docs/status/2026-11-26-technical-closeout.md#o02-visible-updates-during-tool-work) · [Support replies](../docs/status/2026-11-26-agent-reviewed-comparisons.md#o03) | No |
| Charlie Hills, controlled-language post (L01) | The writing rules shortened sentences. The joint reader score improved once and worsened once in six paired conversations. [Results and costs](../docs/status/2026-11-26-agent-reviewed-comparisons.md#l01) | No |
| Common wording advice (X01–X02) | A native customer-support role improved the combined rating on three of six conversations, covering two distinct scenarios. Capitalization guidance applied to an older worker and was retired for the current models. [Support role](../docs/status/2026-11-26-agent-reviewed-comparisons.md#x01) · [Capitalization sources](caps-emphasis.md) | No |

The [Codex task-level board](../bench/board-2-codex.md) and [earlier board](../bench/board.md) retain the individual controls and outcomes. Formal public tests appear in the Stage, Plan, N and Result columns above. A development finding can be useful to a reader while its proposed instruction remains outside the distributed skill.

### Tests of the skill's own instructions

These public tests tried instructions the project wrote itself, not posted advice. They are recorded apart from the cards, under their own name, and count in K below.

| Test | What was tested | Stage | Plan | N | Result |
| --- | --- | --- | --- | --- | --- |
| [Round 1 of the skill's growth](results/questions-first.md) | Version 0.2.0's question section, with the skill's basic rules (`variants/questions-first`) | first test | [fb23bc3](https://github.com/Freedom-Jack/briefbench/blob/fb23bc35940e3474fdf72bef17f1eb6d8e323983/claims/plans/questions-first-1.md) | 52 + 69 | Worse. `gap`: plain prompt 0% (0 of 52), variant 77% (40 of 52), +77 points (95% CI +64 to +86). `no-gap`: plain prompt 100% (69 of 69), variant 84% (58 of 69), −16 points (95% CI −26 to −9) |
| [Round 2 of the skill's growth](results/questions-first.md) | Round 1's variant with its rule for a skipped question changed (`variants/questions-first-2`) | first test | [fa073d5](https://github.com/Freedom-Jack/briefbench/blob/fa073d57a9ab2ee67df5b1fe95c77b4c5b9841b0/claims/plans/questions-first-2.md) | 52 + 69 | Ran on 14 and 15 Nov 2026; not recorded yet |

Rounds 1 and 2 were first filed under Claude Code's advice to let Claude interview you. They don't test that advice: it is for when you don't yet know exactly what you want, with a coding feature as its example, and sets no limit on questions, and these rounds used short data requests and at most three questions ([record](results/questions-first.md)).

**Public tests so far: K = 1** scored, round 1. A trick is marked better only after a second test, on new tasks, agrees with the first ([protocol](../docs/experiment-protocol.md), section 11). If none of the tested instructions did anything, the expected number marked better by chance is at most K / 1,600, which is 1/1,600 ≈ 0.0006 now. Every test counts in K, null and harmful results included, and so do the tests of the skill's own instructions.

`tests/test_claims.py` checks that the first five columns of the cards' table match each card's front matter, and that every row has the board's columns.

## Front matter

A card starts with `key: value` lines between two `---` lines: one key per line, no nesting, and lists written as `[a, b]`.

| Key | Value |
| --- | --- |
| `id` | The file name without `.md`: lower-case letters, digits and hyphens |
| `title` | The claim in a few words |
| `source` | Author, title and date, as the research gives them. For common advice with no single author, say so and name where the research recorded it |
| `url` | The source's own link, starting with `https://`. For a claim the project's research made, or common advice it recorded, the GitHub link to the report's snapshot in `docs/research/`, with the section named in `source` |
| `retrieved` | The date the source was read, as `YYYY-MM-DD` |
| `kind` | `specification`, `wording`, `domain-method`, `settings`, `command` or `workflow` |
| `status` | `unreviewed`, `needs-source`, `candidate`, `deferred`, `not-testable` or `tested` |
| `skill_fit` | `yes`, `no` or `conditional` |
| `experiments` | The briefbench experiments on this claim, by name; `[]` until one runs |

### Kind

- `specification`: what the user wants: the goal and its reason, the scope, constraints, what done looks like, context.
- `wording`: how a prompt phrases a request, without adding facts: personas, emphasis, pressure, tone.
- `domain-method`: a prompt line that tells the agent how to solve the task: which methods, tools, sources or fields to use.
- `settings`: which model, effort level or multi-agent mode to run a task with: the settings a user picks in the host before sending a prompt, such as Claude Code's `/model`, `/effort` and Ultracode, or Codex's model and reasoning control and its Ultra level. Not the agent's tools, project files, checks outside the model, or how several agents are arranged.

- `command`: public advice about when or how to use a native host command. Name the
  host/version, availability and whether the comparison improves arguments,
  selects a command or measures actual activation. A command string is not proof
  of activation. Commands exposing settings reuse compatible settings evidence.
- `workflow`: a publicly documented workflow initiated through prompts, such as
  planning then execution, independent review or a sequence with checkpoints.
  Keep its source-defined mechanism and real human decisions where required.

The 23 November [scope expansion](../docs/design.md#research-scope-and-product-boundary)
supersedes the blanket setup/workflow exclusion. Research eligibility, implemented
support, evaluation readiness and skill fit are separate. Historical `harness` and
`practice` records remain dated history; reassess their actual posted forms rather
than restoring them automatically. Pure observations, project inventions and
unspecified human practices are not automatically testable prompt interventions.

## What can enter the skill

The `brief` skill clarifies intent, preserves requirements and returns one usable
brief. It cannot impose domain methods, expand the goal or invent authority.
Specification and wording may change the brief; separately validated applicable
model, effort or command recommendations may appear in a short optional note
outside it. It never changes settings, activates commands, executes tasks,
orchestrates agents or manages experiments. Adoption still requires the protocol's
route (section 11), a minimal skill-form variant, fresh-task evidence and a reviewed
decision. A successful research comparison does not establish skill fit.

`domain-method` claims may be tested as separately named worker treatments, such as a `snippet:` added to the prompt, or as test-only rewriter variants kept outside `skills/`, never released and never named `brief`. They are never added to the skill, whatever the result. Their cards always have `skill_fit: no`.

`workflow` execution instructions likewise have `skill_fit: no`. A source's
separable specification or command-recommendation component can have its own card
and scoped evidence; a bundle's result cannot establish that component's effect.
`command` recommendations can have conditional fit only when the actual host,
availability and task condition are known and the optional note preserves the
user's authority. Syntax validation and mechanism support are not adoption evidence.

`settings` claims are tested as settings arms: the same prompt in both arms, run with the setting the advice recommends in one and the other setting in the other. A `settings` claim enters the skill only as a note after the brief, outside its copyable block, so the brief itself doesn't change. The note names settings in terms that work in any host (the host's default effort, one level up, its top level, a smaller or larger model, multi-agent mode on or off), never a model or one host's commands, and it carries the source's condition. Neither Claude Code nor Codex lets a skill change the settings of the task that follows it, so the note is a suggestion ([design](../docs/design.md), "How settings advice reaches the skill"). Explicit model/effort arms are implemented in the [current package](../docs/status/2026-11-23-settings-commands.md); native multi-agent, selection-policy and command support retain their separate readiness gates. Their results are still the benchmark's output: they go on the card and in the table of results. A card with `skill_fit: conditional` names both forms: the add-on as tested, and the narrower instruction the skill could carry, which needs its own round.

`skill_fit` says whether a claim could belong in the skill under that boundary:

- `yes`: it fits as stated.
- `conditional`: it fits only in a narrower form, or only when something is known before the run, such as a fact the user stated. The card says which.
- `no`: it cannot enter the skill.

Whatever its `skill_fit`, a trick that enters the skill keeps the condition its source gives, and the skill applies it only when a request meets that condition ([design](../docs/design.md), "The skill grows from empty"). The card names that condition.

`yes` is not a plan to adopt the claim. Accepting a claim, recommending it and putting it in the skill are separate decisions ([docs/community.md](../docs/community.md), "What a public claim means").

## Status

A new card is `unreviewed`. Review moves it to one of these:

- `needs-source`: the source is missing or unavailable, or does not say what the card claims.
- `not-testable`: in scope, but no fair paired comparison can be built for it.
- `candidate`: ready for a comparison. The source is verified, and the smallest treatment, an outcome that could show the claim wrong, and its risks are written down. Only separately suitable specification/wording instructions or conditional settings/command recommendations can lead to a change in `brief`; execution remains downstream.
- `deferred`: testable, but waiting for something the card names, such as an earlier experiment, a safeguard or a budget.

Advice outside the current public-advice research boundary gets no card. Missing implementation, evaluation or skill fit is recorded separately; prompt-driven tool/workflow advice is not removed merely for changing execution. Old setup exclusions are historical and linked to reassessments. Until 18 Nov 2026 excluded cards were kept with the status `out-of-scope`.

A card becomes `tested` when a briefbench experiment on it is complete. `tested` says nothing about the result. A claim can be tested again on another model, host or task population; earlier results stay on the card, including negative and inconclusive ones.

These states are the record model's claim triage ([docs/evidence-records.md](../docs/evidence-records.md) points here for them), plus `tested`.

## Linking experiments

A card names its experiments by the name given to `briefbench init`: 1 to 64 lower-case letters, digits, dots, dashes or underscores, starting with a letter or digit. When an experiment on the claim is complete:

1. Add its name to `experiments`, for example `experiments: [essay-outcome]`.
2. In the card's Status section, give the result: what was compared, the worker and host, the number of tasks of each kind, the wins, losses and ties, each arm's pass rate and the difference with its interval, and the decision label. Link the report and its plan if they are public, and say so if they are private. For a public test, fill in the card's row on the board and add the test to K.
3. Set `status: tested`.
4. When the result leads to a decision about the skill, add a `## Decision` section after Status: accept, reject, defer or revert, with the reasons, the conflicting evidence, and for an accepted change the new skill version and its rollback target. A significant result is not a decision by itself, and keeping the skill unchanged is a normal outcome.

Never present one pair or one run as an improvement. Private runs stay on the machine that ran them, under `~/.briefbench/`; copy no prompts, answers or outputs into a card.

## Body

Five sections, in this order:

1. `## Claim`: the claim in one or two sentences of paraphrase, attributed to its source.
2. `## Outside evidence`: what the research found, with each study's link and model era as the report gives them. Say when the evidence comes only from vendors or practitioners, or only from older models.
3. `## Fit with the brief skill`: whether the claim could belong in the skill, and what the skill does today.
4. `## Proposed comparison`: use the three prompts below when planning a new screen.
5. `## Status`: why the card has its status, then `briefbench evidence: none yet` until an experiment is linked.

Once a result leads to a decision about the skill, a sixth section follows: `## Decision` (see "Linking experiments").

### Planning a new screen

Copy these prompts into **Proposed comparison** on the claim card. Answer the first
two before looking for tasks. For an existing card, add a dated proposal when a
new comparison is planned. Keep the original proposal and results identifiable.

- **Work and comparison.** What real task and condition does the source describe?
  What does the source compare the advice with, or what would the user ordinarily
  do (A)? What changes with the advice (B)? State what both sides receive.
- **Benefit and harm.** Which observable result would count as better or worse?
  Name a case where the advice could help and a contrasting case where it could
  hurt or add needless work. Give the check or blind judging criterion. Record
  quality separately from time, tokens and any extra interactions.
- **Shared-bank coverage.** Which bank, task kinds and regression checks cover
  those cases? Name what can be reused, any specific gap and the smallest addition
  that fills it. For an addition, identify what it supersedes, if anything.

If either arm, a relevant case or its evaluator is missing, record the blocker in
**Status**. A narrower comparison can answer a separately named question. Freeze
the selected cases and scoring before running. See the [F02 worked example](goal-brief-over-steps.md#proposed-comparison)
and [how to update the bank](../docs/bench.md#design-a-screen-and-update-the-bank).

### Treatments

`briefbench init` names one treatment for each of its two arms ([docs/design.md](../docs/design.md)):

- `original`: your prompt as written.
- `clarified`: your prompt plus the skill's questions and your answers, word for word, not rewritten; a skipped question is marked as not answered. The other arm must be a skill treatment.
- `brief`: the brief your installed `brief` skill writes headless.
- `skill:<folder>`: the same, written by the skill in that folder, such as a variant.
- `snippet:<file>`: your prompt with a fixed text added after it.

For a fixed model or effort comparison, use the same prompt and freeze each arm's actual worker settings at `init`. A claim with three arms needs two experiments. Cards name variant folders such as `skill:variants/essay-outcome`. The folders in `variants/` are the treatments of rounds 1 and 2 (`questions-first`, `questions-first-2`), of round 3 (`interview`) and of the pilot of "ask for the outcome" (`essay-outcome`).

### Sample sizes

With an exact two-sided sign test at the 5% level and 80% power, true win rates of 75%, 65% and 60% need at least 30, 90 and 199 decided pairs, not counting ties ([benchmarks report](../docs/research/prompting-technique-benchmarks/report.md); [protocol](../docs/experiment-protocol.md), section 8). At personal scale, most single techniques won't show. A check-scored test plans its trials from a calibration of the plain prompt ([protocol](../docs/experiment-protocol.md), section 8): a 15-point gain in pass rate needs 72 to 183 trials where the trick should help, as the share of decided trials goes from 20% to 50%.

## Adding a card

First follow [deduplication and maintenance](../docs/maintenance.md). Search existing
current and historical advice with `uv run briefbench maintenance --search "advice"`.
Compare behavior, condition, environment and treatment form before creating a card;
keep a repeated source on the canonical card and record typed links in
[lifecycle.json](lifecycle.json). Similar wording alone does not transfer evidence.
Adoption adds a scoped instruction record there; retirement preserves the card and
its dated Decision, evidence and rollback target. No instruction is currently adopted.

1. Copy a card and rename it to the new `id`.
2. Write one claim, paraphrased, with a link to where it was posted. It must be public advice about prompt content, settings, command recommendations or workflows initiated through prompts. Do not exclude a source-defined prompt-driven form merely because it changes execution; project inventions still get no card. A claim you can't trace to a source is `needs-source`.
3. Add only outside evidence you have read, with its link.
4. Add a row to the table above.
5. Run `uv run pytest tests/test_claims.py tests/test_maintenance.py -q`. It checks the format and the boundary rule, not whether the claim is true. A passing check is not evidence for the claim.
