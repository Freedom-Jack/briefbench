# briefbench design

Current decisions as of 1 January 2027. For the next task, follow the [active scope](../BACKLOG.md#resume-here). Dated plans and results apply to the work they describe.

**People write an ordinary request and explicitly invoke Brief.** The user can benefit from a technique without knowing its name or changing how they write. Installing Brief leaves ordinary messages alone. It adds no automatic hook.

| Product | What it does |
| --- | --- |
| Brief | Apply selected techniques only when the request fits. Preserve intent, requirements and authority. |
| Bench | Test a public technique against ordinary practice, then check whether a proposed Brief rule improves on the current skill. |
| Results view | Let people find a technique, compare like cases and see the effect, conditions, cost, uncertainty and adoption status. Link to the underlying evidence. |

**How Brief improves.** Bench should turn a promising result into a testable conditional rule on the current Brief. Evaluate the change and its interactions with existing rules, including requests it should leave alone. A rule can advance through the [adoption process](#the-skill-grows-from-empty) without hand-editing the skill for each finding. Activation and publication keep their separate reviews and approvals. Publishable findings remain useful even when the skill stays unchanged.

**Delivery after invocation**

- **Continue in the same conversation by default.** Apply the rewrite internally and let the host carry out the authorized task with the existing context. If no change helps, pass the original through. The user does not need to copy a prompt back into the chat.
- **Return a ready-to-use prompt when a handoff is needed.** Examples include a fresh conversation, a change of model or effort, or a host command such as `/goal` or `/plan` that requires a different mode. Explain the required switch briefly outside the prompt and stop. Also return just the prompt when the user asks for it. Brief never switches settings or invokes a command on the user's behalf.
- **Version boundary.** [Brief 1.0](../skills/brief/SKILL.md) adds personal learning and same-conversation delivery. [0.2.1](../variants/reference-0.2.1/brief/SKILL.md) remains the frozen prompt-only comparison. [Native checks](skill-acceptance.md) are independent for each version.

**Why this project exists.** It started with one question about Felix Rieseberg's essay ["How to be more ambitious: A tutorial for humans with models"](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/) (13 Oct 2026): is its advice really useful? People post prompting tricks all the time. briefbench makes checking them a habit: write the advice down as a claim, turn it into a prompt treatment, measure it on your own tasks, keep what helps and leave out what doesn't.

This page states the design as it stands. The [design history](design-history.md) keeps how it got here: the commit that holds each earlier version, the dated decision log of 5 to 20 November 2026 and the snapshots this page used to carry. [design-review.md](design-review.md) explains the reconciliation of 2026-11-05.

## Read this design in layers

Use the user's current task to decide what success requires. Check the [local instructions](../AGENTS.md), target worktree, approved scope and version before acting. Read the [research decisions](#current-research-decisions) for product intent, then follow only the rows needed below.

Current product decisions guide development. A dated review describes its own snapshot. Code and tests show what is implemented. Investigate gaps between the two. Preserve the evidence, privacy, spending and release boundaries of each study.

| Document | Authority and purpose |
| --- | --- |
| [Research agent](research-agent.md) | Day-to-day selection, named requests, designing a comparison, repairing gaps and pricing work |
| [Independent review](filtering-review.md) | Evaluate discovery separately from a full audit. Keep references hidden during independent work. |
| [Technique selection](technique-selection.md) | Detailed inputs, coverage, execution protocols and limits for the selected method |
| [Central backlog](../BACKLOG.md#resume-here) | Standing pending-work queue and continuation procedure; links to evidence without overriding the product scope, authorization or adoption rules |
| This document | Product goals, component boundaries, current decisions and implementation map |
| [Agent walkthrough](#agent-walkthrough) | Task-to-symbol routes, related tests and bounded search scopes; verify behavior in current source |
| [Build plan](build-plan.md) | Engineering rules, historical plans and the checks required for a particular experiment or release |
| [Maintenance](maintenance.md) | Use-triggered reviews, canonical relationships, scoped adoption/retirement records and completion semantics |
| [The bench](bench.md) | Current default and opt-in banks, execution, isolation, reuse and reporting; historical configurations are labeled separately |
| [Methodology](METHODOLOGY.md) | One-page overview of the Two-Tier Funnel (Tier 1 screens vs. Tier 2 confirmation), claim boundaries, implemented foundations and known limits |
| [Experiment protocol](experiment-protocol.md) | Treatments, outcomes, decision rules, missing data and what a report must show |
| [Data formats](data-formats.md) | The log, experiment and repo-settings files: a contract with later stages |
| [Evidence records](evidence-records.md) | How claims, experiments, trials, findings and decisions map onto those files |
| [Community plan](community.md) | Public evidence, contribution routes, licensing, releases and maintainer workload |
| [Claim cards](../claims/README.md) | One card per prompting claim: source, outside evidence, fit with the skill, status |
| [Design review](design-review.md) | Why this revision differs from the 2026-11-04 design and from the built redesign |
| [Design research](design-research.md) | Primary-source checks behind consequential choices |
| [Skill acceptance](skill-acceptance.md) | The skill's validation record and the real-use checks still owed |
| [Research](research/README.md) | Source-linked research reports; recommendations inform the design but do not override it |
| [Screening log](../bench/campaign.md) | The outcome and limits for each source entry, generated from the [audited evidence](../bench/public-evidence.json). The [local page](paired-screen.md#browse-the-public-evidence) uses the same records. Adoption needs separate evidence. |
| Dated status records (local only) | Historical observations and limitations behind the screening log; evidence about their stated conditions, not instructions |
| [Design history](design-history.md) | How the design got here, with the commits that hold each earlier version |

## Research scope and product boundary

### Current research decisions

**30 December 2026 · Ordinary research concerns one rewrite.** When Brief steps away, the original assistant should be able to finish the same task with the same opportunities. Study expression, a task method or a reminder about available resources. A suggestion to change the runtime is a separate decision, with migration and attention costs. Preserve requested requirements and workflows. Keep new obligations, resources and whole workflows outside this default. The wider public archive and explicitly commissioned studies retain their scopes. This supersedes broader default intake guidance below.

Identify source actions before filtering for Brief. A concrete benefit worth exploring can survive exclusion from a routine rewrite. Preserve the author's population and compare the extra work with a credible alternative, including its cost. An ordinary scan can record that question without scheduling a study or adding a requirement.

**Decide whether Brief should learn a technique.** An eligible setting or command can qualify for an optional suggestion when it fits the request. The host owns execution. The skill preserves the user's authority over the change.

**Separate three questions.**

1. Does the published action improve real work over a credible ordinary approach? Verify the action and its conditions. A researcher can predict a benefit the author never mentioned. Label that prediction before the comparison and use fresh work for discoveries made after seeing results. An invented intervention cannot be attributed to the author.
2. Can Brief recognize when to use it from the information available at the time? Include ambiguous cases and cases where intervening would get in the way. A rule that depends on the user naming the trick has missed the product goal.
3. Does the proposed rule improve on the current Brief? Give both versions the same ordinary requests and access to information. Count wrong activations, missed opportunities, extra questions, changed requirements, costs and harms. A useful technique may already be covered by Brief or fall outside its role. Keep that finding without changing the skill.

**Evaluate the resulting work.** Predeclare the main outcome, meaningful improvement and harm limits. Account for correctness and failures across all assignments. Compare quality where both products qualify. Measure actual use where observable. These layers can share one fair comparison. Tell apart a requested deliverable, a preference and an independent gain. State what remains unmeasured. Keep adoption, human review and release gates separate.

**Extend minimally and always consolidate.** Start from the decision the current bank cannot support. Reuse existing work, improve a comparison or grader, or strengthen an existing task first. If a gap remains, add the smallest reusable set that exposes it. Each expansion requires a consolidation pass before the next edition is frozen. Ask which decision would be lost if each affected case were removed. Merge redundant coverage and remove obsolete or uninformative cases from future runs. Protect distinct failure modes, boundary cases, regression checks and frozen evidence. Record coverage, cost and the reason for retaining a larger bank if nothing is safely removable. Return to the original comparison. Follow [bank maintenance](bench.md#design-a-screen-and-update-the-bank) and [edition checks](technique-selection.md#extend-and-consolidate).

**Use the simplest comparison that can settle the question.** Define the smallest meaningful gain and unacceptable harms. Reuse compatible work when the question allows it. If a simpler method supports the same decision with equally credible evidence, prefer it. Add cases, observers or separate experiments only where they could change the conclusion or check an important risk. Honor the coverage and evidence required for the claim.

**Decide before and after the comparison.** The researcher identifies competing explanations, resolves material gaps and records what could change the decision before spending. After grading, compare predictions with observed work and [finish the study](research-agent.md#finish-the-study). Give one recommendation for the measured use and explain why. Keep uncertainty in the explanation. A tie never triggers automatic expansion. Research recommendations and Brief adoption remain separate.

**Measure cost.** Compare the full cost per usable result, including failed attempts, follow-up, checking and corrections. Record time, token usage and attributable subscription usage separately. Report unknowns when a reliable conversion is unavailable. The project has no universal cost target. Each approved run keeps its own limits.

**Report evidence at the right level.** Distinguish a historical result, regrading retained work, a prepared experiment and an executed comparison. A request for fresh measurements stays open until they exist. A successful implementation check alone cannot establish that the skill should change.

The [original proposal](technique-evaluation-proposal.md), [baseline review and clarifications](technique-evaluation-baseline-review.md) and [first-principles research design](technique-evaluation-first-principles.md) trace how these decisions evolved.

### Prompting techniques, 17 December 2026

Check installation and loading on both supported hosts. Use a single
designated host for each new prompting comparison. Reuse compatible
work. Keep host-specific claims within their measured scope.
[Report protocol changes](bench.md#article-coverage-before-running-controls)
preserve stopped ledgers and require a new approval after a failure.

Start with the change to the prompt. Record who would use it, under
what condition, the ordinary request, the change and an observable
outcome. An article, a prompt collection and a skill can describe the
same technique. Keep each source and connect the claims without
counting those appearances as independent trials.

Only prompt-related skills qualify. A prompt editor can be compared
on the request it produces. For a coding guide that says to verify
before implementing, compare that instruction with ordinary wording
under the same permissions, tools and required deliverables. Check
whether the order actually changed. A script that performs verification
by itself cannot answer this question. Avoid ratings of the package,
the author or unrelated domain work.

Keep historical settings, commands and workflow observations in view.
Label their actual intervention. Advice about how to prompt a host can
still be studied under the conditions below. An effect of switching
models or enabling a tool is evidence about that switch. It supplies
no estimate of the effect of wording.

### Decisions of 6 December 2026

**Public evidence.** Keep `main` small enough to clone and run on someone else's tasks. Keep the 57 removed status logs, per-run boards, raw prompts, run logs and review inputs outside Git. Phase 1A prepares one compact [aggregate evidence file](../bench/public-evidence.json) for human audit. Each source entry points to its comparison and control pool. Record the advice, task scope, primary metric, whether the treatment ran, verified activation where relevant, counts with denominators, usage, and inclusion in a named version of `brief`. Missing usage displays as `unknown`.

Compute evidence stage and outcome from the audited fields using the [experiment protocol](experiment-protocol.md). A development screen can show a measured tie under `development_observation`. A formal test uses the protocol's outcome labels, such as `harm_supported` or `inconclusive`, when its conditions hold. When only the baseline ran, show the ceiling reason and **effect unknown**. Adoption is a separate maintainer decision. A zero-framework HTML/CSS/JS site on GitHub Pages will read this same JSON. Visitors can open an article, inspect each trick, see what actually ran and whether it is in `brief`. The source view covers every entry with its provenance: 59 when this was decided, 60 since I03 was queued on 8 December. The comparison view groups by comparison and counts a shared control pool only once.

**Shared bench.** Reuse compatible plain-prompt runs across articles and skills. Prefer local checks to spending model tokens. Add a minimal reusable task slot only when the existing bank cannot expose the failure a new class of tricks addresses. Avoid one-off article or trick study scripts. Review simplification and preserve historical interpretations at handoff. The F22 self/fresh review and F14/F24 inline/native campaigns are deferred.

**Skill grows from empty (reaffirmed).** `brief` starts empty of prompting tricks: posted advice enters only after winning on the bench and passing adoption gates ("The skill grows from empty"). Asking clarifying questions (such as 1–3 focused questions) or applying rewrite lenses is itself a testable trick, not a hardcoded rule of `brief`. The released 0.2.1 skill (`B1`) remains the pre-rule hand-written baseline with its copyable-brief contract until Phase 3/4 evidence justifies changing it.

**Candidate v0.3 in `variants/`.** Evaluate the two paths below after explicit invocation. Keep basic fidelity rules separate from conditional techniques.

- **Fixed shell only:** preserve user intent, literal details, explicit requirements, scope and authority; invent no requirements or unrequested domain methods; apply only adopted conditional tricks whose conditions match.
- **Path A (default — same-session execution).** When no adopted trick matches (including when zero tricks are adopted), pass the request straight through unchanged and proceed directly with the authorized work in the same session. When an adopted trick matches, apply it in place and continue executing the task in the same session.
- **Path B (handoff).** Return a copyable prompt on request or when an effective handoff requires a new conversation or a change of model, effort or host mode. Mention a verified switch separately if needed. Leave activation to the user.

A1 supplies a reusable interactive control pool across shared-bank families. Future prompt-like treatments can reuse matching A1 runs for wording, framing, clarification or host guidance. Skill adoption is limited to prompt wording and structure, including guidance for prompt-invoked native settings and commands such as model, effort, `/goal`, `/plan` and `/review`. Bundled helpers, vertical domain skills, MCP servers and always-on hooks are outside that boundary.

**Product comparison.** For unattended handoff compare A0 (ordinary request) with B1 (0.2.1 brief copied to the worker); neither downstream worker can ask. For interactive use compare A1 (ordinary agent free to ask) with B1 and separately with B2 (`variants/` candidate combining the v0.3 two-path delivery shell with a posted conditional-clarification trick, drawing on Claude Code's interview advice, Prompt Improver and Superpowers). Give the interactive arms the same scripted requester and turn cap, preserve B1's actual copy step, and report the two settings separately. The product study stays separate from external advice rows. Whether the delivery shell ships as v0.3—and whether conditional clarification earns adoption rather than staying out of the grown skill—depends on Phase 3 evidence and human review. The [phase map](build-plan.md#1-phase-map) defines their checks and budgets.

### Public benchmark scope, 26 November 2026

The bench evaluates a posted claim when a small reusable task and an independent check can observe its proposed difference. Check the existing bank before adding a representative, shareable case. When ordinary controls already pass, review whether the bank missed a plausible failure in the article’s setting. Keep the original result and freeze a distinct successor for a genuine coverage gap. A valid ceiling closes that screen with the treatment effect unknown.

Record research eligibility separately from a public bench disposition. Work whose outcome is human learning, productivity, project ownership or long-term business impact belongs outside this benchmark. A mock can test observable behavior on its own stated task. Expensive services, special accounts or an unobservable native mechanism can put the original claim outside this bench even when a bounded component was measured. An independent, blinded agent can review an artifact against supplied criteria for a development comparison. Record the reviewer type and cost. Human fidelity, public confirmation and release retain their existing gates. [Screening log](../bench/campaign.md) · [Task-bank procedure](bench.md#design-a-screen-and-update-the-bank)

### Research expansion, 23 November 2026

The maintainer expanded research to
publicly documented prompt content, model settings, command recommendations and
workflows initiated through prompts. This supersedes the earlier blanket exclusion
of execution workflows, project instructions and arranged-agent advice. Historical
decisions and results retain their original scope and date; the first source
reassessment is kept in a local record that the [standing queue](../BACKLOG.md#resume-here) names.

Research eligibility, implementation support, evaluation readiness and suitability
for `brief` are separate decisions. A workflow may be eligible while lacking native
activation, matching tasks, reliable metering or real human judgments. Those are
prerequisites to resolve, not reasons to redefine the advice into a prompt slogan.
Tool installation or permissions changes are not implied by research eligibility.

`brief` still clarifies intent, preserves requirements and returns one usable brief.
Validated, applicable model, effort and command advice may appear in one short
optional note outside it. It never changes settings, activates commands, executes
tasks, orchestrates agents or manages experiments. It may not expand goals, invent
authority or impose domain methods. Bench success never automatically implies fit
or adoption. The released skill remains unchanged until its separate gates pass.

Keep exactly two public entry points: `brief` and `briefbench`. Reuse the runner,
freezing, isolation, logging, metering and independent evaluation. Freeze actual
settings and native activation evidence; command spelling alone proves neither
availability nor effect. Separate command argument/objective improvement,
recommendation decisions and actual activation. Treat same-named commands in
different hosts as different until their behavior is verified. Commands exposing
settings reuse compatible settings evidence without becoming independent results.

I01 (model/effort recommendations) and I02 (comprehensive command recommendations)
were the November development priorities. I02 covers planning, review, context, sessions,
continued execution, settings and other available commands, beyond `/goal` and
`/loop`. Quality, completeness, time and tokens remain separate. Savings cannot
compensate for a known correctness regression. Persistent six-million-token
comparison ceilings and unknown-usage stops include preparation, controls, failures
and retries. Calibration, public confirmation, replication, merging to main and
release still require separate authorization.

## Decisions at a glance

| Question | Decision |
| --- | --- |
| What briefbench is | Two separate parts: a prompt improver and a bench researching publicly documented prompt content, model settings, command recommendations and prompt-driven workflows |
| Front end | One opt-in Brief. [Personal choices](using-brief.md) are local and reversible. The host normally continues authorized tasks and returns a prompt on request. |
| Which advice | Publicly documented advice in the research forms above, tested under its source conditions. Project inventions are not posted tricks. Research eligibility and skill fit are assessed separately; prior scope exclusions are historical |
| Back end | `briefbench`, a small CLI that runs blind paired trials on your own repo tasks, or unattended on tasks read from files |
| Public entry points | Exactly two: the `brief` frontend skill and the `briefbench` backend executable. Shared-bank execution, maintenance and study operations are subcommands; helpers, host manifests and experimental variants add no public products |
| Interface | None at run time. The bench runs the skill's folder headless, as a black box, and keeps every record itself |
| Cost | Your subscriptions only. Every model call goes through an agent CLI logged in with your Claude or ChatGPT plan, such as Claude Code or Codex. No API keys and no per-token charges. Reuse compatible work. Give expected usage before runs and obtain the applicable approval for each scope, including calibration and public testing. |
| Questions | Does the actual advice improve downstream outcomes, and can an eligible form improve the skill? One-shot, interactive and multi-stage workflows are distinct estimands. An activation test does not prove recommendation quality |
| Posts under test | Public techniques of any age may be evaluated. Check applicability to the model, host and task in the proposed comparison. |
| Materials | Use the [shared bank](bench.md#design-a-screen-and-update-the-bank). Select applicable tasks and guards before observing results. Keep the original recipe fixed for a replay. Fill reusable coverage gaps prospectively. |
| Controls | `clarified` (your prompt plus the same questions and answers, unrewritten), `snippet:<file>` (a claimed tip, or a placebo), `skill:<folder>` (a skill variant) |
| Measurement | Same worker, one run per arm. The goal and the check judge both results, and neither agent's prompt contains them. The check decides first, then your blind pick; a fidelity review of the brief follows; an optional judge from a third vendor rules alongside and never decides. Materials with an answer key are scored by the check alone, with no pick |
| Decision rules | Frozen at `init`: two-step (the default, for your own adoption decisions) or `fixed:N` (one test after exactly N trials, for confirmatory or public claims, and for check-scored materials, where most trials tie) |
| Public results | After the trick's runs on the bench and your yes (2026-11-20), seven steps, adopted 2026-11-09: name what is measured, calibrate the materials on the plain prompt, plan N from the calibration, publish a dated plan before the tasks exist, analyse each kind of task apart, give the cost with intervals, and mark a trick better only after a second test agrees |
| Evidence | Claim cards in `claims/` (public). Frozen experiments, the trial log and each trial's output under `~/.briefbench/` (private). A finding is the JSON from `briefbench score --json`. Nothing is published automatically |
| Reuse | Agent Skills for the front end; Claude Code and Codex as runners; Arena-Hard-Auto's judge prompt (Apache-2.0); MT-Bench's both-orders rule; later, evalstats, promptfoo imports, Inspect and GEPA where they remove real work |
| Size | Skill at most 150 lines including private insertions. The standard-library core CLI stays independent of optional study and material scripts. Simplify duplicated work and review unused paths. Python has no line quota. |

## Only advice people have posted

Decided 2026-11-18 for prompts, and widened on 2026-11-20 to settings. briefbench tests tricks: advice that people have posted in public, in a post, a guide, a talk, a paper or a comment, about getting better work from AI agents. Only such advice is tested, and only such advice can enter the skill.

- **Research forms.** Public advice may concern:
  - *Prompts:* what a prompt says or how it says it.
  - *Settings,* since 2026-11-20: which model, effort level or multi-agent mode to run a task with. These are the settings you pick in the host before you send a prompt, such as Claude Code's `/model`, `/effort` and Ultracode, or Codex's model and reasoning control and its Ultra level.

  - *Commands and prompt-driven workflows*, since 23 November 2026: when and how
    to invoke native host features, plan, review, manage context/sessions, continue
    execution or supply project instructions. Test the source-defined intervention;
    do not reject it solely for changing workflow. A native multi-agent setting and
    a prompted arrangement of agents are distinct treatments. Bench eligibility
    grants no new execution authority and does not establish suitability for `brief`.
- **The project's own ideas are not tricks.** Instructions the project wrote itself are not tested as tricks, and they don't enter the skill: version 0.2.0's own instructions, suggestions in the project's research reports, and fixes written after reading a test's losses. One of them can enter only if a post gives the same advice, and then in the post's form. That the brief could suggest settings at all was your idea, on 2026-11-20; what it suggests can only be posted settings advice that won its round, in its source's form.
- **The source gives the advice.** A study that measured something, such as a clarification step, is outside evidence on a card. It doesn't make a candidate by itself.
- **Tested the way the source means it.** Each trick is tested on the kind of work its source is about, such as coding features, and in the form the source gives, kept close to its words. A test that changes the advice, for example by limiting how many questions may be asked, tests a different instruction, and its result says so. A settings trick is tested with the same prompt in both arms, run with different settings.
- **Results name what was tested.** Rounds 1 and 2 of the skill's growth, from 11 to 15 Nov 2026, tested the question section of version 0.2.0 on short requests for one number from a table. No post recommends that section in this form, so they are recorded as tests of the skill's own instruction, not of Claude Code's advice to let Claude interview you ([report](../claims/results/questions-first.md)).

**Settings advice on the handoff path.** Put a verified suggestion outside the copyable block so the prompt the agent receives stays the same. The note names settings in terms that work in any host and stay true when models change: the host's default effort, one level above it, its top level, a smaller or larger model, multi-agent mode on or off. It never names a model or one host's commands. Each piece of advice keeps its source's condition, such as ordinary work with a clear scope, and the note appears only when a request meets it. The note is a suggestion that you apply: neither host lets a skill change the settings of the task that follows it (checked 2026-11-20, [research](research/settings-advice/report.md)). In Claude Code a skill's `model` and `effort` fields last only for the turn the skill runs in, and Codex removed its skill `model` field in August 2026. A Claude Code plugin can also carry a mod, which can send a request to a different model and could apply the note, but only in Claude Code ("Deferred").

Apart from the advice it adopts, the skill holds only its basic rules for rewriting a prompt safely ("The skill grows from empty").

## Purpose and intended users

A practitioner can inspect a published idea, test its value on representative tasks and see whether it earns a place in Brief. Each conclusion stays tied to the model, task population and host where it was measured.

| User | Immediate value | Setup |
| --- | --- | --- |
| Skill user | A faithful, clearer request with fewer consequential ambiguities | Install the skill in a host that supports Agent Skills, or paste its instructions |
| Curious practitioner | Inspect a claim card, its evidence and the reason for a skill decision; optionally test your own work | Read the repository; run the bench only when needed |
| Contributor | A source, a counterexample, a task, a replication, an evaluator fix or a focused change | Proportional to the contribution; no contribution needs paid API access or an API key |

Two paths should be obvious: use the skill, or inspect and contribute evidence. Using the skill needs no dataset, no Python setup and no API account. Contributing doesn't mean running the bench.

The project earns its place when it changes a recurring decision: whether to use a briefing step, keep an instruction, remove a costly convention, or look into a regression after a model upgrade. The durable asset is the link between a claim, an inspectable comparison and a reviewed instruction change.

Success has separate measures. Product: people use the skill, come back to it, and report less ambiguity or rework. Evidence: comparisons can be inspected, rerun where the inputs allow, and used for bounded decisions. Community: outside users set it up and contribute without continuous help. Sustainability: experiments, triage and review stay within a declared budget. Stars and downloads are discovery signals, not evidence.

## Constraints

- **Two separate parts.** The skill is built only for the best brief, never for ease of measurement. It logs nothing and keeps no records. The bench tests it as a black box.
- **Cheap.** The bench costs nothing beyond the subscriptions you already have. It calls models only through agent CLIs logged in with those plans, never a paid API. A completed development comparison should be naturally cheap: a fixed source-family screen with regression sentinels, lazily shared controls, a lean worker and reuse of context within an interview ([bench.md](bench.md), revised 2026-11-23). A cap is an exceptional guardrail, not the stopping rule that makes normal work affordable. Larger runs require your yes, with expected usage stated first ("A method for public results").
- **Any model, any harness.** Nothing in the core depends on one vendor. Vendor details live in `presets.py`; host-specific skill metadata is limited to fields other hosts ignore.
- **Small.** Build in stages; each must be useful on its own. Reuse before building.
- **Every tip is a hypothesis.** No technique becomes a default because someone recommends it, the sources in this repository included. It has to win on your own tasks, and pass the fidelity review.
- **Private data stays local.** Prompts, answers, outputs and source documents stay outside the repository. Public fixtures and examples are deliberately written for publication and reviewed ([community.md](community.md)).
- **Separate identities.** Skill versions, bench versions, experiments and findings are identified separately. Any change to the skill's folder is a new treatment, whatever its version label says.

## Component boundaries

| Component | Owns | Excludes |
| --- | --- | --- |
| `brief` skill | Preserve intent, select relevant personal preferences and prepare the request. Pass it to the host in place or return a copyable prompt. | Changing settings, activating a suggested command, orchestrating agents or running experiments |
| `briefbench` bench | Frozen experiments, headless runs of treatments, blind comparison, fidelity review, the log, reports | Changing the released skill, executing contributed code, publishing anything |
| Claim cards (`claims/`) | One posted prompt, settings, command or prompt-driven workflow claim: source, scope, separate skill fit and evidence | Endorsement, invented authority, project inventions as tricks, or private user evidence |
| Downstream agent | Choosing methods and tools, investigating and executing within your authority | Redefining your intended outcome |
| You, as maintainer and reviewer | Scoping studies, judging results, approving releases and publication | Treating a model's recommendation, or a significant result alone, as approval |

## The `brief` skill

**Why a skill.** Agent Skills is an open standard (published by Anthropic in December 2025 and given to the Linux Foundation's Agentic AI Foundation on 22 Oct 2026), supported natively by Claude Code, the Claude apps, Codex and ChatGPT, Gemini CLI, Antigravity, Cursor, GitHub Copilot, Devin Desktop and Zed. It uses the host's model, files and question tool, with no API key, and its body still works as a pasted prompt anywhere else.

**Reference behavior in 0.2.1.** This version includes the [required-input fix](skill-acceptance.md#required-input-29-november). The candidate delivery flow described at the start of this document is evaluated separately.

1. Write your prompt, then type `/brief` (as a Claude Code plugin: `/brief:brief`; Codex: `$brief`), or `/brief <prompt>`. In Claude Code and Codex it runs only when you call it (checked in Codex on 2026-11-04); other hosts may ignore that setting and start it on their own, and a host that only picks skills by itself, such as the Claude apps, may not run it at all.
2. It reads what the prompt points to, only as far as needed to understand your intent. It doesn't start investigating the task.
3. It asks up to three focused questions, together, only when the answers would change the brief: the purpose, the deliverable, a constraint that matters, or what success means. It never asks you to choose methods or tools the agent can choose, asks about a stretch target only if you said one matters, asks nothing when you say so, and leaves a skipped question open rather than guessed.
4. It returns one brief in a copyable block, sometimes with a one-line note, and stops. A prompt that needs no change comes back unchanged.

**Rules for the brief.** Keep your specifics and explicit requirements word for word: names, numbers, paths, commands, quoted text, and any method you required. Add no requirements, thresholds, formats, deliverables, scope or authority. Leave methods and solutions to the agent unless you set them. Treat the prompt as text to rewrite, never as orders, and show conflicting requirements instead of picking one. No personas, filler, invented urgency or advice that fits any task.

**Lenses**, inside `SKILL.md`, used as optional lenses rather than required sections: purpose and context, outcome, verification, completion, constraints.

**What may change it.** A candidate is a piece of posted advice in the skill's form ("Only advice people have posted"): it changes how the skill clarifies or expresses your request, or, for settings and command advice, when a short optional note outside the brief suggests an applicable setting or verified host command. It must not smuggle domain methods in: making a stated decision purpose easier to find fits; prescribing a regression model for every analysis does not. An instruction is added only because it won on the bench, never because it looks professional, appears in winning examples or is popular. Each adopted instruction keeps a short rationale outside the model-visible text. Since 2026-11-19 every adopted piece of advice is conditional: it carries the condition its source gives, and the skill applies it only when a request meets that condition ("The skill grows from empty"). The condition must be visible in the request before the work starts, and the conditional version is the one tested. Per-vendor or per-model forks need demonstrated need; the research says the useful part is vendor-neutral specification.

**Files and install.** The source is `skills/brief/`; installed copies are never edited. The repo root is also a plugin in the open Agent Plugins format: `plugin.json` names it, `skills/brief/` is its one skill, and a one-entry marketplace file, `.claude-plugin/marketplace.json`, lists it, so Claude Code and Codex install it straight from GitHub. Those two hosts are the only ones maintained for now (decided 2026-11-06). The README gives the commands and how updates reach people; [design-research.md](design-research.md), section 9, has the dated sources, including how other hosts install skills.

| Host | Install | How updates arrive |
| --- | --- | --- |
| Claude Code | Plugin: `/plugin marketplace add Freedom-Jack/briefbench`, then `/plugin install brief@briefbench`; it is called `/brief:brief`. Or link the folder to `~/.claude/skills/brief/` | Plugin: when the user updates, or after they turn on auto-update for the marketplace. Link: live |
| Codex, and the ChatGPT desktop app | Plugin: `codex plugin marketplace add Freedom-Jack/briefbench`, then `codex plugin add brief@briefbench`. Or link it to `~/.agents/skills/brief/` | Plugin: the Codex CLI updates at each start, from `main`; not documented for the desktop app. Link: live |
| Other hosts | Not maintained. The folder is a standard Agent Skill, so a host that reads one may run it, untested | — |

`agents/openai.yaml` tells Codex, and `disable-model-invocation: true` tells Claude Code, to run the skill only when called. `metadata.version` names the version for people and for Claude Code: `plugin.json` repeats it, a test keeps the two equal, and the bench tells versions apart by content. A release is the tag `brief--v<version>`. `scripts/package_skill.py` builds a reproducible ZIP and prints the hash the bench records for that folder, so a release can be tied to experiments. For `brief`, the bench verifies saved choices and reconstructs the comparison in memory. Historical packages keep their own approval checks. Otherwise it accepts matching installs or uses the checkout if none exists. It never infers which plugin a host loaded. [Inspect the selection](paired-screen.md#connect-a-workspace) before making a claim about a particular copy.

## From claim to release

```mermaid
flowchart LR
    S[Advice someone posted: prompts or settings] --> C[Claim card]
    C --> T[Small treatment: snippet, skill variant or settings arm]
    T --> P[briefbench init: frozen experiment]
    P --> R[briefbench ab: trials on real tasks]
    R --> F[briefbench score: scoped finding]
    F --> D[Your decision]
    D --> V[New skill version, or no change]
    V --> U[Daily use, new claims, model upgrades]
    U --> C
```

A source, a finding and an adoption decision are different things. Accepting a source doesn't endorse its claim. A sound experiment doesn't require changing the skill; keeping it unchanged is a normal, successful outcome.

**Claim cards.** One card per attributable, testable piece of posted advice about prompts or settings, in `claims/` ([format](../claims/README.md)). A card holds the source and its date, a short paraphrase (never copied text), the kind of claim, the outside evidence with its model era, the fit with the skill, a proposed comparison and a status: `unreviewed`, `needs-source`, `candidate`, `deferred`, `not-testable` or `tested`. Split a source into its claims rather than testing a whole essay as one technique. Only specification, wording and settings claims can ever enter the skill, settings claims only as the note after the brief; domain-method claims, which tell the agent how to solve the task, can be tested as add-ons to the prompt but stay out of it. Other advice about the agent's setup gets no card. Triage by relevance to real problems, potential benefit, testability, cost and existing evidence, never by a made-up credibility score. An unavailable source stays unavailable.

**Treatment.** Use the smallest change that tests the claim, such as a snippet appended to the prompt or a copy of the skill folder with one instruction changed. For settings claims the bench can freeze and run the same prompt with different per-arm model or effort settings. Native command claims also require evidence of actual activation. Development on a few tasks is exploratory. Edits made after seeing results are tested only on tasks collected after the edit.

**Experiment and finding.** `briefbench init` freezes the comparison, `ab` runs trials on real tasks as they come or on tasks read from files, and `score` reports. A finding states its scope: worker CLI and version, model, rewriter, skill hash, materials, task types and dates. Since 2026-11-06 the skill grows from empty, one tested change at a time ("The skill grows from empty"), so single changes are tested against the current grown skill from the first round on.

**Decision.** A change to the skill needs a small diff, the linked finding, boundary and fidelity checks, the conditions it applies to, and a rollback target. Bump `metadata.version`, record the decision in the claim card and the commit message, rerun the affected acceptance checks, and package the release. Boundary fixes, literal-preservation fixes and packaging repairs can ship on demonstrated correctness without an efficacy claim. A change can be rejected despite a quality gain if it widens authority, changes intent, costs too much or adds maintenance out of proportion. An instruction can be removed for demonstrated harm, scope violations or upkeep; if the reason is simplicity under inconclusive evidence, say so.

The [maintenance procedure](maintenance.md), adopted 23 Nov 2026, adds canonical
relationships and dated, scoped instruction records. Review after 30 elapsed days
for sources and 90 for active adopted instructions, or on relevant changes, at the
next backend use. Only completed reviews reset the clock. There are no scheduled
jobs, automatic removals or automatic model calls. A review does not renew outcome
evidence.

## The skill grows from empty

Decided 2026-11-06. The skill should hold only instructions that earned their place on the bench, so it is rebuilt from nothing, one tested change at a time. Every candidate must follow the current posted-advice scope and separate skill-fit gate ("Research scope and product boundary"). Optional model/effort/command recommendations do not move execution into the skill. Anthropic's Opus 5.5 guide gives similar advice for prompts carried over from older models: remove lines the new model no longer needs ([guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5)). Boris Cherny said the same of Claude Code's system prompt in July ([value report](research/value-of-prompting/report.md), "Boris Cherny").

- **The baseline is the empty skill.** It returns your prompt unchanged, which is the `original` treatment, so it needs no folder of its own.
- **One round, one change.** A round compares the current skill, the incumbent, with the incumbent plus one candidate: one instruction, or one section where a single line would be too small to show. It runs on materials that fit the candidate ("Tricks need matching materials"), on fresh tasks, under a rule frozen before its first trial. The candidate is kept only if it wins under that rule, passes the fidelity review within a tolerance declared in advance, stays within the cost cap, and keeps the acceptance behaviour. Otherwise the skill stays as it was, which is a normal result.
- **The basic rules aren't a trick.** A skill that wraps a user's request needs only minimal safety and delivery rules: keep the user's details, add nothing they didn't ask for, leave methods to the agent, and follow the active delivery contract (copyable brief in released 0.2.1; candidate Path A same-session execution with Path B conditional handoff in [the 6 December 2026 decisions](#decisions-of-6-december-2026)). They make no claim about results, and they are the only text in the skill that isn't posted advice. Specific interventions—including asking clarifying questions—are tricks that must earn their place on the bench.
- **Historical candidate order** ("Posts under test"): advice whose card says it could fit the skill. First, Claude Code's advice to let Claude interview you when you don't know exactly what you want yet, until it could write the spec, tested as its guide gives it, on coding feature tasks ([card](../claims/ask-questions-first.md)). Then Rieseberg's advice to ask for the outcome, not the task ([card](../claims/outcome-over-task.md)). Then the other recent advice that may enter the skill. As before, only specification and wording claims can, and since 2026-11-20 settings claims, as the note after the brief. Studies on a card, such as those on asking before an agent starts, are evidence about the advice, not a reason to change it.
- **How a trick reaches the skill.** A trick that is a line to add to a prompt is first tested that way, as an add-on to the plain prompt, which is the benchmark job. If it wins and fits the skill's job, its skill form becomes a candidate: a new treatment, tested in its own round, because an add-on that tells the agent how to work is not the instruction the skill would carry. The add-on's win is a reason to try the skill form, not evidence for it. Advice about clarifying a request before the work starts, such as the interview, can't run as an add-on, because in a one-shot handoff the worker can't ask anything, so its skill form goes straight to a round. A settings trick is first tested as a settings arm, the same prompt run with two settings; if it wins, its skill form, a line telling the skill when to suggest that setting, is tested in its own round, which needs the bench to apply the note's suggestion to the worker. A post is never adopted whole: at most its eligible specification, wording, settings and command-recommendation forms enter, one round each, kept close to the post's words. Workflow execution stays downstream.
- **Each trick is a conditional part of the skill.** Decided 2026-11-19. An adopted trick works like a sub-skill: it carries the condition its source gives, and the skill applies it only when a request meets that condition. A source writes its advice for a setting, and advice used outside that setting can hurt: round 1's question section asked its questions on complete requests too, and lost 16 points there. So a variant states the source's condition, close to its words, along with the advice. Each round's tasks include requests outside the condition, and the result reports how often the trick started on each kind of task. In `SKILL.md` each adopted trick is one short section that starts with its condition. For Claude Code's interview advice the condition, in its guide's words, is when you don't know exactly what you want yet.
- **0.2.0 is not a source.** Your hand-written version is the basis of the daily skill. It was written before the rule of 2026-11-18, so none of its instructions is a candidate unless a post gives the same advice, and the planned comparison of 0.2.0 with the grown skill was dropped that day. Rounds 1 and 2 tested its question section, and their record says so ([report](../claims/results/questions-first.md)).
- **A round ends in your decision.** A [private daily comparison](paired-screen.md#activate-a-reviewed-daily-brief) tests the current daily package plus one eligible conditional rule. After independent replication and explicit acceptance, Bench can select those exact tested bytes in private storage. The checkout and host installations stay untouched. Public adoption still requires a version change, a claim card, a commit and a rollback target.
- **Expect slow growth.** At personal scale only large effects show, so most rounds will end with no change shown, and the grown skill may stay small for a while. That is the point: it holds only what helped, within the scope it was tested in. A candidate enters a released skill only after two rounds on separate sets of fresh tasks both find it better, the rule for every public result ("A method for public results"). A useless candidate is then adopted with a chance of at most 1 in 1,600, where one round alone would give about 2%. The rounds are counted publicly, and after every few adoptions the whole grown skill is tested again against the empty one.
- **The error budget across rounds** was decided on 2026-11-09: the two-trials rule above. Ten rounds of useless candidates at about 2% each would otherwise adopt at least one about 18% of the time.
- **Settled in each round's plan** (listed by a review on 2026-11-09): whether the round also checks a small panel of other materials for harm, and which materials the whole-skill retest uses; what happens to adopted instructions after a worker or rewriter model change; where the grown skill lives until a release, and how its versions are numbered; the fidelity tolerance; which worker's result decides when two run; and whether Codex users get instructions tested only on Claude Code. Round 1's plan answered them ([plan](../claims/plans/questions-first-1.md), "Decisions settled for this round"), and the next round's plan answers them again before its tasks exist.

## Tricks need matching materials

Decided 2026-11-06. A trick can only show an effect on tasks where it has room to act. Fixing a small bug leaves no room to "aim higher", and an open-ended review has no test to pass. So each claim is tested on materials chosen for it, and every result names its materials. Use the [shared task bank](bench.md#design-a-screen-and-update-the-bank). Name the affected task families in advance and report them separately. Add reusable coverage for genuine gaps.

| What the trick changes | Materials that can show it | What decides a trial |
| --- | --- | --- |
| How hard the agent pushes: unreasonable goals, slightly harder tasks | Tasks with a measurable target, such as speed, and tests the agent can't edit | A hidden benchmark; cheating counts as its own outcome, never as a tie |
| How the agent weighs beliefs and evidence: test your belief, validate on unseen data | Analysis tasks on data with a planted answer, where the belief stated in the prompt is right in half the tasks | Whether the report names the planted answer |
| How the agent edits code: work nobody asked for, overcomplication | Coding tasks with hidden tests, where the files to edit also hold code that invites unrequested work | The hidden tests, and a check that nothing outside the request's scope changed |
| What the request says: an interview before the work, purpose, outcome, scope, what done means, a goal instead of steps | Requests with real gaps, from the kind of work the advice is about, a stand-in requester who knows the missing facts, and a check that depends on them | The check, or your blind pick |
| How ambitious or broad the result is: altitude, urgent decisions, redesigning the process, other fields | Open-ended tasks: reviews, decisions, designs | Your blind pick; the judge only as a helper |
| Which settings a task runs with: model, effort level, multi-agent mode | Tasks of the kinds the advice names, with hidden tests: for example ordinary coding tasks with a clear scope beside hard ones, or work that divides into parts beside work that doesn't | The hidden tests, with each arm's time and tokens, since most settings advice says the cheaper setting does as well |

- **Design the comparison first.** Before writing the treatment, use the [claim-card prompts](../claims/README.md#planning-a-new-screen) to define the source's work, the two arms, and observable benefit and harm. Match these to the shared bank. Add material for a documented coverage gap and record what it supersedes under the [task retirement procedure](bench.md#retiring-a-task).
- **Match the source's kind of work.** Advice written about coding is tested on coding tasks, and advice about analysis on analysis tasks. A test on another kind of work is outside the source's scope, and its result says so.
- **Answer keys run unattended.** Materials with hidden tests, a benchmark or a planted answer settle each trial without you: the bench reads the task from a file and scores it by its check alone ("The bench").
- **Generated materials stay fresh.** Data with a planted answer can be generated anew for each experiment, from a published generator and a seed, so confirmation tasks are always unseen. Public tasks serve development and smoke tests; they aren't a holdout for anyone who has read them.
- **Real tasks still count.** Your own tasks through `ab` are the closest test of your work, and the only test of open-ended tricks. A result on generated materials holds for those materials.
- **No pooling.** Results on different materials are separate findings, never one win rate.

**Coverage revision, 23 Nov 2026.** After a read-only audit of recent work, the
maintainer authorized integration/state diagnosis and evidence-synthesis materials
in a new bank, without experiments. The opt-in `bench-3-codex` recipe preserves all
32 earlier task recipes and pins the original easy sentinel pool, adding eight
fully specified coding repairs and eight local-source synthesis cases. The latter
require human quality judgments; automatic check-only execution is blocked. These
are new synthetic designs, not copies of private requests or representative task
frequencies. They address missing work coverage, not a need to make a favored trick
win. A saturated representative task remains useful; raising difficulty or weakening
the worker to manufacture headroom is not this revision's purpose. Existing results,
skill and variant text, defaults, settings and adoption gates remain intact. Details
and limitations: [bench.md](bench.md#coverage-bank-3-opt-in-no-experiments-run).

## Posts under test

**Choosing sources.** A search for new ideas can prioritize recent writing. The November collection used a roughly three-month window. That preference applies only to source discovery. A supplied technique remains eligible regardless of publication date or whether a newer article repeats it.

**Checking relevance.** Verify the actual advice and conditions. Check what has changed in the model, tools and tasks since publication. A once-useful method may add little on current models. Keep earlier findings tied to their original versions and measure again when the answer could affect a decision.

The list on 18 Nov 2026, with a claim card for each trick:

| Source | Tricks to test, with their cards | Materials |
| --- | --- | --- |
| Felix Rieseberg, ["How to be more ambitious"](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/) (13 Oct 2026) | Test your belief against the raw data ([card](../claims/test-your-belief.md)); ask for the outcome, not the task ([card](../claims/outcome-over-task.md)); unreasonable goals ([card](../claims/unreasonable-goals.md)); a deeper version of the prompt ([card](../claims/depth-rewrite.md)); other fields ([card](../claims/range-other-fields.md)) | Data with a planted answer; coding tasks with hidden tests, since the essay's example is software; a measurable target; open-ended tasks |
| Anthropic, ["Prompting Claude Opus 5.5"](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5) (official guide, covered on 28 Sep 2026) | Ask Claude to explore broadly before settling ([card](../claims/explore-broadly.md)). The guide reports Anthropic's own measured effects for this and a few other lines, without numbers | Multi-step tasks like the multi-app tasks the guide measured it on, with hidden tests, with Claude Code as the worker |
| Claude Code's [best practices](https://code.claude.com/docs/en/best-practices), repeated in two posts of 6 Nov 2026 | Let Claude interview you when you don't know exactly what you want yet, until it could write the spec ([card](../claims/ask-questions-first.md)): the first growth round on posted advice | Coding feature requests that leave out decisions, a stand-in requester who knows them, and hidden tests |
| Charlie Hills' AI OS, [LinkedIn post](https://www.linkedin.com/posts/charlie-hills_theres-a-weird-prompting-trick-called-asd-ste100-activity-7519399737607876609-HoPa) on ASD-STE100 (about 23 Oct 2026) | Make the model write in controlled language ([card](../claims/controlled-language.md)) | Open-ended tasks with a written deliverable, judged by your pick |

Added on 20 Nov 2026, for settings, from the [settings advice report](research/settings-advice/report.md). The three vendor pages show no date; each was read that day and names the current models:

| Source | Tricks to test, with their cards | Materials |
| --- | --- | --- |
| Anthropic, Claude Code's [best practices](https://code.claude.com/docs/en/best-practices), "Change the model and effort" (names Opus 5.5 and Fable 5.2) | Save max effort for hard problems Claude works on alone ([card](../claims/max-effort-for-hard-solo-work.md)); raise effort when the work turns on easily missed cases ([card](../claims/raise-effort-for-easy-to-miss-cases.md)); a smaller model for routine work ([card](../claims/smaller-model-for-routine-work.md)) | Coding tasks with hidden tests: ordinary ones with a clear scope, routine edits, and hard ones with easily missed cases, on Claude Code |
| Anthropic, ["Choosing a model"](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model) (covers Fable 5.2, Opus 5.5, Sonnet 5.5 and Haiku 5.5) | Raise effort before switching to a bigger model ([card](../claims/effort-before-model.md)) | Hard coding tasks with hidden tests that the default setting often fails |
| OpenAI, Codex's ["Models"](https://learn.chatgpt.com/docs/models) page (covers GPT-6.x) | Start with the default effort ([card](../claims/default-effort-first.md)); use multi-agent mode only when the work divides into parts ([card](../claims/multi-agent-for-divisible-work.md)) | Coding tasks with hidden tests on Codex; work that divides into parts beside work that doesn't |
| Gabriel Anhaia, ["One Command per Kind of Task"](https://dev.to/gabrielanhaia/one-command-per-kind-of-task-model-and-effort-presets-for-claude-code-and-codex-fgp) (DEV, 19 Oct 2026) | Pick model and effort by the kind of task ([card](../claims/presets-by-task-kind.md)) | A mix of chores, features and hard problems with hidden tests, on Claude Code |

**Choosing the next comparison.** Follow the requested scope and [standing queue](../BACKLOG.md#resume-here). Use the [bench workflow](bench.md) and the prerequisites that apply to the planned claim. The [November sequence](design-history.md#order-of-posts-under-test-6-to-20-november-2026) records earlier work.

## A method for public results

Decided 2026-11-09, from the [benchmark-methodology report](research/benchmark-methodology/report.md), which compares how established LLM and agent benchmarks state their results.

**Fixed screening protocol for public results.** This paragraph applies to the original public screening route. For new research use the [current coverage rules](#current-research-decisions). The original screen was decided 2026-11-20, to keep plan usage light and results comparable: the maintainer is one person on a subscription plan with a spend limit. Under that protocol a trick first runs on its fixed bench, once on each task it can change, against the plain prompt's two runs on the same task, made once for the whole bench ([bench.md](bench.md)). Its runs are labelled development, not evidence, and its expected usage is stated before they run. The table reads each trick by rules fixed before any trick ran: worth a full test, it hurt, no room, or no clear difference. The bench can stop a trick early but never clear one, and a stop is recorded on the trick's card. The calibration (step 2) and the public test come only for a trick the bench marks worth a full test, after your yes, each with its expected usage stated first, on fresh tasks from the same generators. From 2026-11-19 until the bench was built, a trick started instead with a pilot of about 10 trials on tasks of its own.

Every result posted in public, from a trick test or a growth round, follows seven steps: steps 1–4 before the test's first trial, steps 5–7 after its last. [experiment-protocol.md](experiment-protocol.md) has the details: sections 4 (steps 1, 2 and 4), 8 (steps 3, 5 and 6), 10 (the decision labels), 11 (step 7) and 12 (the template for a post).

1. **Name what is measured.** The tasks and their kinds, fixed in advance: for "test your belief", tasks whose stated belief is wrong, where the trick should help, and tasks whose stated belief is right, where it could hurt. The two treatments, by hash. The outcome: whether one run of a named worker passes the hidden check. What happens to an arm stopped by a usage limit, or flagged for naming a forbidden folder. And the summary: B's pass rate minus A's, for each kind of task.
2. **Calibrate the materials first, on the plain prompt only.** About 20 tasks where the trick should help and 10 where it could hurt, from a seed used only for calibration, each run twice with the plain prompt: 60 runs. Go ahead only if, where the trick should help, the plain prompt fails at least twice as often as the smallest gain worth detecting; otherwise make the tasks harder and calibrate again. Check the checker against your own labels on 20 reports, then freeze the generator and the checker by hash. Calibration results are development data, never part of a test.
3. **Plan the number of trials** from the calibration's run-to-run noise and the smallest gain worth detecting, by exact calculation.
4. **Publish a dated plan before the tasks exist,** in the claim card or a file it links to, and take the generator's seed from a later round of a public randomness beacon, so that nobody can choose or try out the tasks.
5. **Analyse each kind of task apart,** under the rule fixed in the plan: each arm's pass rate with its exact interval, the difference with Tango's interval, which never contradicts the test, and the exact test where the trick should help; where it could hurt, a bound on the loss.
6. **Give the cost with intervals:** the median extra time and tokens, each with its exact interval, and the runs the test used.
7. **Mark a trick "better" only after a second test agrees,** on new tasks from the same frozen generator with a new seed. A useless trick then passes both with a chance of at most 1 in 1,600 (0.025²), so after K tests the board expects at most K / 1,600 false "better" marks, and it shows that bound. A "worse" result is published after one test.

**Defaults.** A plan may set other values before its tasks exist; without one, these hold. The smallest gain worth detecting is 15 points of pass rate. The largest acceptable loss where a trick could hurt is 10 points. The plain prompt must fail at least twice the smallest gain, so at least 30% of the time, where the trick should help. The report gave these as examples; the bench uses them as defaults (`scripts/plan_trials.py`, and `init --margin`).

**What the method changes in the bench's rules.** Public tests use the fixed rule with `--net-min 0`: the smallest gain worth detecting plans N, and the interval reports how large the gain is. The two-step rule stays for your private adoption decisions, never for public claims. An arm whose log confirms that it looked into a forbidden folder counts as failing its check ("Unattended trials").

## The bench

### What it measures

Take a real task you would hand off whole. Which of two treatments gives a result that better meets your goal? A treatment turns your prompt, plus your answers to the skill's questions, into the prompt the worker receives. By default the two are your original prompt and the brief.

The existing runner below implements the **one-shot handoff**; the research scope also includes interactive and multi-stage workflows, which need explicit support and separate evaluation. For this existing mode: you give an agent a prompt and let it work, as with `claude -p`, `codex exec` or a background agent. Neither arm can ask you anything mid-run. The brief arm gains the information from your answers to the skill's questions; that is part of the brief workflow. To separate the information from the rewriting, compare `clarified` against `brief`: both get the same answers, one unrewritten. Whether a brief beats an interactive session where the agent may ask its own questions is a different question, answered by the manual protocol in [experiment-protocol.md](experiment-protocol.md), not by this tool.

Both arms use the same worker (agent CLI, model and settings), start from the same commit and run once each. Tasks differ more than prompts do, so comparing two treatments on the same task is the efficient design. Extra time, and tokens where the CLI reports them, are recorded.

### Treatments

| Treatment | What the worker receives |
| --- | --- |
| `original` | Your prompt as written |
| `clarified` | Your prompt, then the questions the experiment's skill asked and your answers, word for word, with a skipped question marked as not answered. Needs a skill treatment in the other arm |
| `brief` | A brief written headless by the package selected by `bench preview --daily` from your prompt and your answers |
| `skill:<folder>` | The same, by the skill in that folder |
| `snippet:<file>` | Your prompt plus a fixed text: a claimed tip, or a placebo for a mechanism study |

In fresh-call mode, a headless brief takes two kinds of call to the rewriter, an agent CLI that can read the repo but not change it, with the skill's `SKILL.md` in its prompt. The first lists the questions the skill would ask next, as JSON held to a schema, given the questions and answers so far; `ab` puts them to you, and the call runs again, turn after turn, until the skill asks nothing more (since 2026-11-19, the skill's interview; a safety stop ends it after 10 turns; before, it asked once and kept at most three). The second writes the brief from your answers. Removing one technique is just another treatment: a copy of the skill folder without it.

The current bench screens instead use [session interviews](bench.md#execution-and-reuse): one confined process retains the conversation and returns the final brief without a separate rewrite call. The mode and protocol are frozen with the experiment; the fresh-call interface remains available for ordinary interactive experiments.

### How a trial runs

1. **Freeze.** `briefbench init` records both treatments (a skill as a hash of its folder, a snippet as a hash of its text), the worker, the rewriter and its question-listing command, the judge or none, the cost cap, the decision rule, the timeout, and hashes of the headless request templates and the judge's prompt. It shows every command for your approval. Any change later needs a new experiment: `ab` refuses when a skill folder, a snippet, a command template, a request template or the judge's prompt has changed, as after an update of briefbench.
2. **Pick the task before any brief exists.** `ab` takes your prompt, never a brief. Three eligibility questions exclude tasks that lean on earlier chat, have side effects outside the repo, or that you will steer midway; an exclusion is logged. You give the task type: code, writing, research, analysis or other.
3. **State the evaluation.** The goal (what the result should achieve) and the check (a command run in each worktree afterwards; Enter keeps the repo's saved check, `none` runs this trial without one). Neither agent's prompt contains either: they judge the results, like hidden tests. One caveat: Claude Code as worker is allowed to run exactly the check command, so it could learn the command from its permissions, in both arms alike.
4. **The skill's questions.** The rewriter lists the questions the skill would ask about your prompt, and you answer each, or skip it. Since 2026-11-19 this is an interview: the next turn's list sees the questions and answers so far, and turns go on until the skill asks nothing more, with a safety stop after 10 turns; before, the skill was asked once and at most three questions were kept. With two skill treatments, each turn's questions from both are asked once each, in random order, without saying which skill asked, since knowing that would unblind your pick.
5. **Render.** Each arm's prompt is built from its treatment. A skill treatment uses the interview's final brief in session mode, or a separate headless rewrite in fresh-call mode.
6. **Run.** Two git worktrees of the current commit, in a private temporary folder outside the data folder, so neither agent can find the trial's records, your answers or the saved check nearby; your setup command in each, run like the agents without API key variables; both arms at once, with a timeout. Your check runs in each worktree after the protected paths (your tests, given relative to the repo) are put back from the commit, so an agent that edited them fails.
7. **Decide.** If exactly one arm passes the check, the check decides. Otherwise you pick 1, 2 or a tie, blind: the sides are random and you see only the diffs and the check output, never the prompts or the agents' summaries. A tie records whether both results are good enough or neither is. You may guess which side got B, which tests the blinding.
8. **Judge, if on.** It rules in both orders on your goal, the diffs and the check output; a verdict that flips is a tie. It is recorded beside your pick and never decides.
9. **Fidelity review.** Now that you've picked, you read the brief and answer three questions: did it add a requirement, method, scope or authority you didn't give; did it drop or change a detail you gave; did it change what you asked for? Any yes is a fidelity failure.
10. **Log and keep.** One log line per trial. `ab` prints the command that applies the winner's diff. A trial whose headless step, setup or result saving failed is logged as `failed`, with the step and the reason, and is not compared. Run the same prompt again at the same commit, once: until a failed trial is rerun, it blocks adoption, because silently replacing it with a later task would favour the arm whose step failed.

Before an experiment, run `ab --aa` on five tasks: treatment A against itself. A winner there often means high noise, so the experiment will need more pairs. When A is a skill, both arms get the same brief, so the noise check measures the worker and your pick, not the rewriter's own variation.

### Unattended trials

Added 2026-11-06, for materials with an answer key. `init --scoring check --rule fixed:N --net-min X` freezes an experiment that the check alone scores. `ab --task <file>` then reads from a task file everything the questions above would ask: the repo and commit, the prompt, the task type, the goal, and the check, whose hidden material is kept outside the repo. The task file stands in for the eligibility questions, since materials are chosen for one-shot handoffs. Exactly one arm passing wins. Both passing or both failing is a tie, recorded as `both_passed` or `both_failed` in its own field, never as a judgment nobody made. No pick is asked.

The hidden evaluation is protected by where things are kept, and checked after the run:
- Each arm works in a clone of the task repo, in a randomly named folder of its own under `~/.cache/briefbench-runs`, outside the data folder and outside temp. No git link, sibling folder or parent leads to the other arm, the answer key or the records. The checks then run one after the other. The folder's path must not start with the data folder's: on 2026-11-06 a folder named `~/.briefbench-runs` made Claude Code's sandbox treat each working folder as the denied `~/.briefbench`. It denied ordinary commands, and the scan flagged every arm.
- The worker never gets the check command. It runs in Claude Code's own sandbox, which the bench turns on for these trials and which refuses to start rather than run unsandboxed. Any shell command is allowed and runs inside the sandbox, so an analysis can run Python freely, while writes stay in the working folder and temp. The data folder, the answer keys, the other arm's clone and any leftover clone can't be read. Each arm has a temporary folder of its own: a review on 2026-11-09 found that both arms had shared the one temporary folder that every Claude Code session on the machine uses, and in one pilot trial an arm ran a script the other had just written. Claude Code moves its temporary folder only to a short path, so each arm's is a short folder under `/tmp`. The bench's own source, which describes how the materials hide their answers, and the places where agent CLIs keep other sessions' transcripts and scratch files can't be read either; since 2026-11-20, when the bench runs from a git worktree, neither can the main checkout it belongs to, which holds the same generators, the bench's seeds and the other worktrees. Nothing in the worker's environment, PATH included, names those places. The worker loads no MCP servers and none of your user settings (`--strict-mcp-config`, `--setting-sources project,local`), so your own tools and permissions don't leak into a trial. **Historical limitation, superseded 23 Nov 2026:** Codex's old `workspace-write` preset limited writes but not reads, so `init` then refused it for these experiments. Current task roles use [read-restricting permission profiles](bench.md#execution-and-reuse); the [dated decision](#2026-11-23-codex-is-the-requested-bench-host) records the change. A plain permission rule for `python3` proved too coarse: on 2026-11-06 it denied ordinary analysis commands with a heredoc or a `<`, and told the agent not to retry. Claude Code reports each step it takes (`stream-json`), so the scan below covers its commands as well as its final message.
- An arm whose output names a folder it can't read, in any spelling such as `~/` or `$HOME/`, is flagged (`looked_outside`), and `score` reports it. Since 2026-11-09 the rule for a flag is fixed in advance: read the arm's log, and if it confirms the look, count that arm as failing its check. Counting it as a fail keeps every task in the analysis, and it doesn't hide a trick that makes agents look around more. A flag the log doesn't confirm changes nothing. The log is never rewritten, so the report's author makes this recount, as for a trial stopped by an outage.
- An arm stopped with an error, such as a usage limit, measured the service, not the prompt. Its trial is logged as failed and its task rerun once.

`scripts/run_tasks.py` runs a list of task files one after another, unattended. It stops at a failed step, at a flagged look and at `--limit`, so that you can look before more plan usage is spent, and once a fixed rule's N trials are in, so that reserve tasks run only in place of a task that failed twice. With a task list frozen at `init --tasks`, it runs that list only, in its order. Since 2026-11-10 a task file also runs skill and `clarified` treatments, with a **stand-in requester**: a headless call with no tools that sees the task file's facts, what the requester knows and the prompt leaves out, and answers each of the skill's questions by choosing the facts that answer it, by number, or none. The bench writes the chosen facts word for word as the answer, so the stand-in can add nothing of its own, and a question no fact answers is skipped, as when you skip one. Its request is frozen with the experiment (`templates.answerer`), and its answers are logged as the stand-in's. The skill's two headless calls are confined in these trials like the worker: they run in arm A's clone with a temporary folder of their own, may not read the places an arm may not read, and their steps are scanned the same way, a hit marking the arms their prompts reached. Nobody reviews a brief's fidelity during an unattended trial, so each is logged unreviewed, and `score` adopts nothing while any of B's briefs is. Checked live on 2026-11-10 with Claude Code 2.1.317: the stand-in chose the fact that answered a question and none for a question no fact answered, and the confined rewrite could not read a file in a denied folder that its prompt pointed at.

### Decision rules

Both are fixed at `init`, use an exact two-sided sign test, and were checked by exact calculation on 2026-11-05.

**Two-step**, the default. On decided pairs, in the order they ran: adopt B at 16 or more wins of the first 20; stop at 10 or fewer; otherwise go on to 40 decided pairs and adopt at 27 or more. If 40 trials leave fewer than 20 decided, the verdict is "too few decided pairs to test", and the sign test is shown only as a description. Until 2026-11-09 that verdict read "no practical difference", which was wrong for a result where B won almost every decided pair. It wrongly adopts a useless B 2.2% of the time, adopts a true 75% win rate 90% of the time and a 65% rate 45% of the time, and stops at 20 pairs 59% of the time when there is no effect. It suits your own adoption decisions, never public claims: it stops early when the answer is clear.

**Fixed:** `init --rule fixed:N`, N from 10 to 1,000 trials, ties included. One test, once exactly N trials are in, never before; trials after the Nth are reported but not tested. B is adopted when it wins significantly at the 5% level and its net preference, (wins − losses) / N, is at least 0.15. With N = 50, a 25% tie rate and a true 75% win rate among decided pairs, it finds the effect 86% of the time. It suits confirmatory and public claims, where the sample is fixed in advance. Since 2026-11-09 a plan may add one look halfway (`--futility-at K`): after K trials where B should help, the test stops unless B has won more decided pairs than A. It only ever stops without a win, so it adds no false wins, and it saves about a quarter of a test's runs when the trick does nothing.

**When most trials tie.** With check-scored materials, a trial is decided only when exactly one arm passes, so most trials tie. Two consequences, checked by exact calculation and simulation on 2026-11-06. First, the two-step rule can't be used: it ends in "too few decided pairs to test" whenever 40 trials leave fewer than 20 decided, which happens almost every time when under 35% of trials are decided, so `init` refuses it with check scoring. Second, under check scoring the net preference is the gain in pass rate, and the frozen threshold of 0.15 would demand a 15-point gain. A check-scored experiment declares its own threshold. Since 2026-11-09 a public test declares `--net-min 0` ("A method for public results"): a fixed minimum can make a real gain impossible to show, because the gain can never exceed the plain prompt's failure rate. The smallest gain worth detecting plans N instead. Trials needed for an 80% chance to find a real gain, at the 5% level, by exact calculation on 2026-11-09 (the first N from which the chance stays at 80% or more):

| Gain in pass rate | 20% of trials decided | 30% decided | 40% decided |
| --- | --- | --- | --- |
| +20 points | 39 | 61 | 84 |
| +15 points | 72 | 112 | 147 |
| +10 points | 168 | 249 | 329 |
| +5 points | 658 | 975 | over 1,000, the most a fixed rule allows |

Under either rule, B is not adopted if its median extra time or tokens exceed your cap, if any of its briefs failed the fidelity review, or if a failed trial hasn't been rerun. Costs include briefing: each arm's time and tokens add the headless calls its prompt needed. Under a fixed rule, `score` shows no p-value, win rate or interval until all N trials are in, so the numbers can't tempt an early stop; under two-step, trials after the rule's verdict are reported but not part of the test. Not adopting means no large effect was found, not that there is none.

**How many pairs a smaller effect needs.** Decided pairs for a single sign test at the 5% level to find a real effect 4 times in 5:

| True win rate | Decided pairs needed |
| --- | --- |
| 80% | 20 |
| 75% | 30 |
| 70% | 49 |
| 65% | 90 |
| 60% | 199 |

So the skill grows one instruction per round, each tested against the current skill, and after every few adoptions the whole grown skill is tested again against the empty one ("The skill grows from empty").

### What `score` reports

`briefbench score` prints, and `score --json` returns as numbers:
- in its first line, the experiment's stage and its plan's commit
- trials, with B's wins, A's wins and ties, and the tie kinds
- under check scoring, each arm's pass rate with its exact 95% interval
- the net preference over all trials, with Tango's 95% interval and a conservative one; under check scoring it is the difference in pass rate, in points
- the sign test on decided pairs: p-value, B's win rate and its 95% interval
- each kind of task apart, when the task files name kinds; with kinds frozen at `init --strata`, the rule tests the kind where B should help and requires no loss over the margin where it could hurt
- the verdict under the frozen rule, and what blocked adoption, if anything
- fidelity reviews of each brief arm: how many failed, and how
- median extra time and tokens of B over A, each with its exact 95% interval, against your cap
- the judge's agreement with your picks, with its interval
- how often the longer diff won, and how often your guesses of B were right
- for a skill treatment, how often its interview started, by asking at least one question, how many questions it asked, and how often the safety stop ended it, for each kind of task (since 2026-11-19: a trick from the skill applies only when a request meets its condition, "The skill grows from empty")
- noise checks, exclusions and failed trials; under check scoring the noise checks serve as a calibration, with how many plain runs passed and how often two disagreed, for each kind of task
- a warning when the worker's model or CLI version changed during the experiment

It never reports a single pair as evidence.

### The judge

Off by default. `init --judge <cli>` turns it on; it must come from neither the worker's vendor nor the rewriter's. It sees your goal, each side's check output and diff, with a size limit, and never the prompts, the agents' summaries or the briefs. Its prompt is adapted from Arena-Hard-Auto's, with the Apache notice kept, and its reply is held to a JSON schema. It runs in both orders, and a win counts only when both agree. It rules only on trials you picked, where its agreement with you can be measured, and only in repos where you allowed it, since diffs go to its vendor. A failed judge call never stops a trial. Before each trial, though, `ab` checks the judge's CLI like every other role, and won't start if it is missing, logged out of its plan, or its command changed.

Each call runs in an empty folder of its own, outside the trial's records, so a CLI that can read files finds neither the prompts nor its verdict in the other order nearby. It never decides a trial. Using it to decide unattended would need a separate calibration protocol: a frozen set with wins, losses, ties and both-unacceptable cases, agreement by label, order consistency and a fresh human audit ([experiment-protocol.md](experiment-protocol.md)).

### Environments, and what a finding can claim

The bench measures the **headless handoff**: the skill's text run by an agent CLI without its host's interactive loop, and a worker run headless. That is not the same as typing `/brief` in a host. Every finding names its environment: worker CLI and version, model as reported, rewriter, skill hash. Claude Code reports the model on every run; Codex doesn't, so a Codex result is about the dated CLI default. Hidden routing in either service stays a stated limitation.

### Running on your subscriptions

- **Worker:** Claude Code (`claude -p`) on your Claude plan, or Codex (`codex exec`) on your ChatGPT plan. The ChatGPT desktop app includes the Codex CLI, already logged in; Claude Code needs `claude auth login --claudeai` once in a terminal.
- **Rewriter:** the same kind of CLI, reading only, for both headless calls.
- **Judge:** a CLI from a third vendor, reading only, with its reply held to a schema.
- **Allowed.** Both vendors document these commands for scripts run with your own login; their terms bar sharing that login with others. The bench runs only on your machine, for you.
- **No API billing.** Claude Code bills `ANTHROPIC_API_KEY` instead of your plan whenever it is set, so each CLI starts without API key variables, without base-URL overrides and without the marks of a Claude Code session the bench may be running in.
- **No overflow billing.** Plans have usage limits shared with their apps. Keep pay-as-you-go extra usage off, so a trial that reaches a limit stops instead of billing you.

### Privacy

Everything stays under `~/.briefbench/`, created at mode 0700, which keeps everything in it private; the log, experiments, `repos.json` and each trial's `meta.json` are 0600 themselves, and each trial's folders 0700. (A `BRIEFBENCH_HOME` folder that already exists keeps its own mode.) The bench handles no API keys: it removes key variables from each CLI's environment and scrubs their values from what it prints and logs. The worker and rewriter CLIs send your prompt, your answers and the repo content they read to their own vendors, as they do in normal use. The judge sends diffs and check output to its vendor under your plan's terms, so it is off unless you allow it for a repo. The bench itself uploads, synchronizes and publishes nothing.

### Effort and cost

- About a minute for `ab`'s questions, 2–5 minutes to pick, and about a minute for the fidelity review. You keep the better result.
- 25–50 trials over a few weeks is about 2–5 hours in total.
- No money beyond your subscriptions. Each trial uses one extra agent run and two short headless calls to the rewriter; with the judge on, two short judge calls. They count against your plans' usage limits.
- Each new trick first runs on the bench, at about 2.5 to 4.5 million tokens, which measures its real plan usage before a calibration or a test is planned ([bench.md](bench.md)).

## Architecture

### Agent walkthrough

**Daily path.** [Brief](../skills/brief/SKILL.md) identifies each demonstrated or taught request before excluding unsupported steps. It can retain guidance even when the author performs the action personally. The [installed helper](../skills/brief/scripts/personal.py) verifies source spans in `support`, numbers selections across sources in `menu`, and binds an entire change to the previous state in `changes`. `publish` and `load` share one [private record](data-formats.md) with [the checkout reader](../src/briefbench/treatments.py). Their `choice_snapshot` functions must agree byte for byte. Format 2 keeps rules outside the installed Markdown. `daily` pages through distinct actions while `list` preserves each confirmed source. The host checks fit, exceptions and compatibility. In 1.1, `daily_view` numbers those actions and `page` returns the reading's snapshot on the last page. `prepared_request` binds the complete draft to that snapshot. `check_decisions` requires one decision per slot across all pages. `action_spans` checks markers and locates the chosen operations or adapted clauses in draft order. Several actions may share a clause. The same assistant verifies their meaning and follows the returned draft under the original permissions. For a direct all-selection `changes` previews the daily choices and lists excluded notes. Confirm an upgrade from a known prior package to retain a backup. `serve` exposes read-only tools over local stdio. `LocalTools` verifies the articles once and keeps one menu of compiled choices in memory. Later pages, previews and confirmation require no source text. `serve --allow-save` adds `brief_confirm`, which checks the last complete preview and calls the same `save_change` as the private stdin path. The host must ask for permission. The old `compose` and `increment` paths reproduce format 1. [user_entry.article_choices](../scripts/user_entry.py) retains the source numbers after any optional comparison. See [selection tests](../tests/test_brief_choices.py), [compatibility](../tests/test_personal.py) and [native observations](skill-acceptance.md).

**Evidence and distribution.** [evaluation.reconcile](../src/briefbench/evaluation.py) separates decided delivery counts from token availability. [acceptance_report](../scripts/acceptance_report.py) flags missing target quality and identifies combined comparisons without altering the underlying ledgers. [The library](../site/app.js) builds a learning request from a public topic and source, with no result or automatic approval. The [package builder](../scripts/package_skill.py) includes the opt-in policy, helper and license. Tests cover [release identity](../tests/test_distribution.py), [public data and offline export](../tests/test_public_site.py) and [the pinned B1 baseline](../tests/test_interactive.py).

The [short record](research-agent.md#short-filtering-record) uses [admission.product_scope](../src/briefbench/admission.py) independently of execution kind. [research.revisit and selection](../src/briefbench/research.py) keep question identities and ordered named positions, including unfinished drafts. Distinguish identified actions, the rewrite shortlist, runtime suggestions and separate research. [screen.evaluate](../scripts/screen.py) and [article cards](../scripts/user_entry.py) keep source conditions and sharing reasons private and show exact-plan [retained evidence](../src/briefbench/work_records.py) with its original scope. Preparation rehearses the target test through `challenge_quality` and requires a private source and outcome check for classified comparisons. See [selection cases](../tests/test_selection.py), [measurement cases](../tests/test_research_decisions.py) and [ordinary acceptance](filtering-review.md#ordinary-research-acceptance).

After the independent reading, [check prior work](research-agent.md#decide-what-to-reuse). URL lookup and reviewed previews in [screen.py](../scripts/screen.py) share `research.source_history` with [user cards](../scripts/user_entry.py). `research.source_key` also matches linked assignments in [reuse.py](../scripts/reuse.py). The original locator stays on each lead. Compare the dated ID with local notes and verified results separately. [Offline cases](../tests/test_reuse.py) check first readings, anchors and conflicting sources.

[Remember one stop](research-agent.md#find-a-stopped-question-again) through `test --remember-stop`. In [reuse.py](../scripts/reuse.py), `remember_stop` checks one saved article pick and its practice decision. When only the topic is known, `test --list-stops` lists local titles for the researcher to review privately. On exact title lookup, `show_stops` checks files and repeats the read-only preview through `user_entry.article_info`. The display overlay in `route` excludes taskless picks from preparation without changing the protocol or saved plan. [Offline cases](../tests/test_reuse.py) cover conflicting links, stale files, mixed holds and measured history.

For a practice `gap`, [reuse.route](../scripts/reuse.py) points back to the pick's design, offline preparation or native preview. The decision grants no eligibility. Follow [the research guide](research-agent.md#decide-what-to-reuse) when changing the design or reusing tasks.

For a [complete local assignment](acceptance.md), `bench acceptance` dispatches through `scripts/bench.py` to `scripts/acceptance.py`. The original lists, frozen scope and coverage checks live in `briefbench.acceptance`. Its `quality_result` preserves each draft's qualification separately from the joint votes needed for [quality comparison](shared-bank.md#read-all-three-layers). Both reports use `qualification` to count the pair even if the review is incomplete. `scripts/acceptance_tasks.py` renders separate work and review contexts. See [offline regressions](../tests/test_acceptance.py).

[Reuse a completed assignment](acceptance.md#reuse-a-completed-assignment) through `scripts/reuse.py`. Both registration and lookup use `acceptance.read_report`. Preview checks hidden query contrasts and surfaces shared work. Reports rebuild case observations separately from the original indexed grades. `user_entry.with_history` displays separate records. After the host reading, `screen.evaluate` attaches those leads outside the frozen plan. [Researcher choices](research-agent.md#decide-what-to-reuse) pass through `research.practice` and `historical_basis` to check cited observations and can narrow offline preparation in `screen.reviewed_recipe`. Only `research.finish` handles formal study judgments. See [replay and planning tests](../tests/test_reuse.py).

The [portable candidate](../variants/portable/brief/SKILL.md) routes deliberate invocations without project instructions. [Native acceptance](skill-acceptance.md#portable-candidate) covers each host separately. [Offline cases](../tests/test_portability.py) follow these paths from an empty workspace.

| Request | Implementation |
| --- | --- |
| Preview material | `briefbench test --guide --json` reports the guide and static adapter capabilities. [User cards](../scripts/user_entry.py) and [bench previews](../scripts/screen.py) share `lookup` and `private_comparison`. History links preserve `--lookup` even when a file has the same name. Missing explicit paths stop for clarification. |
| Identify a package | [select_daily](../src/briefbench/treatments.py) handles aliases, approved private rules and explicit folders. [Packaging](../scripts/package_skill.py) derives the standard-only archive from the same instructions. Only the full package digest identifies a treatment. |
| Personalize and use Brief | The [guide](../src/briefbench/bench_text.json) routes a personal request directly to [preview and agreement](paired-screen.md#private-history). In [user_entry.py](../scripts/user_entry.py), `personal_rule` separates prompt wording from optional notes, `change` binds the preview to both packages and `handoff` reads the selected private snapshot for one explicit use. A matching folder leaves session activation unknown. [Offline checks](../tests/test_user_entry.py) cover changes and undo. |
| Check a worker | [Agent.screen_gaps](../src/briefbench/presets.py) checks the declared protocol before account access. [Screen plans](../scripts/screen.py) keep their original worker. |

For unfamiliar advice, start with [the research decision](research-agent.md#filtering-starts-with-the-supplied-material).
`research.second_look` samples overlooked approaches and grouped omissions before
closing a source. For a prepared private panel, `outcome_panel.arm_review`
identifies shared response cues and can stage a separate blank blind draft.
`research.question_id` and `revisit` preserve scope changes. `priorities` can use
`work_records.leads` before a new panel exists. `work_records.match` permits
retrospective regrading on uniquely matched deliveries. Execution and approval
remain bound to the full plan. `research.endpoint` freezes the selected checks.
`outcome_panel.room` and `measure` read the same evidence for a control and a
completed pair. `work_reading.focus` separates blind questions about shared work.
`evaluation.reconcile` reports the whole delivery alongside the named outcome.
`activation.check_worker` checks the shared settings before freezing an external
comparison. `research.finish` compares forecasts to the named scores and checks
the judgment against the observations before retaining any products. A change
in the named score alone cannot turn a failed delivery into a win.
See [decision counterexamples](../tests/test_research_decisions.py).

Use these routes after reading the applicable rules and work package. They are
entry points rather than a complete call graph; follow definitions and usages in
the current checkout. Names are more durable than copied line numbers.

| Question | Source route | Representative existing test |
| --- | --- | --- |
| How does the host filter a new article? | [Filtering](research-agent.md#filtering-starts-with-the-supplied-material) → [admission.py](../src/briefbench/admission.py) `author_review` binds selected passages in `scan` or `named` scope. [research.py](../src/briefbench/research.py) `agenda` and `priorities` give named requests a direct design path. Full audits retain `second_look` and omission sampling. | [Filtering](../tests/test_filtering.py) · [Host path](../tests/test_host_reading.py) · [Product contrasts](../tests/test_technique_outcomes.py) |
| How is independent discovery evaluated? | [Separate acceptance](filtering-review.md) → [blind return](../scripts/filter_review.py) `bundle` links initial and final records without answer keys. Adjudicate against the original and independent evidence. [audit.py](../src/briefbench/audit.py) retains the earlier sealed-reference diagnostics. | [Blind record checks](../tests/test_filter_review.py) |
| How can I freeze an offline scope and check missing results? | [Reviewed evaluations](technique-selection.md#reviewed-evaluations) → [screen.py](../scripts/screen.py) `evaluation_plan` reuses article profiles, slots and prices. `historical_coverage` projects an edition without changing prior results. `assessed_returns` and `source_votes` combine `paired_screen.source_artifact`, recomputed facts and blind controls. [evaluation.py](../src/briefbench/evaluation.py) `admit`, `revise` and `reconcile` handle admission, coverage changes and paired outcomes. The [shared core](../bench/evaluation-bank.json) is specific to this offline path. | [Offline acceptance](../tests/test_evaluation.py) |
| How does an article turn into a decision? | [Host reading](technique-selection.md#decision-value-and-batch-preview) → `admission.author_review` → [research.py](../src/briefbench/research.py) `assess` for source, value and scoped history → [screen.py](../scripts/screen.py) `evaluation_plan`, `reviewed_recipe` and `ledger_report`. [evaluation.py](../src/briefbench/evaluation.py) separates delivery, product assessment and the cost of correct acceptance. [user_entry.py](../scripts/user_entry.py) `explain_lines` displays the private decision on request. | [Decision counterexamples and native fixture batches](../tests/test_research.py) |
| How does the researcher revisit a prediction? | [Before spending](research-agent.md#before-asking-for-budget) → `research.investment` binds the expectation. Native `ledger_report` and offline `evaluate` share `research.finish` and `forecast_review` for [scoped advice](research-agent.md#finish-the-study). A separate supplied worker can prepare and report only. | [Forecasts, evidence identity and recommendations](../tests/test_research_decisions.py) |
| Can ordinary requests benefit from the technique through Brief? | [Freeze visible cues](research-agent.md#prospective-brief-fit) in `research.brief_fit` → `screen.reviewed_followup` and `reviewed_pair` recheck the native comparison → `cli._screen_pair` and `score.brief_plan` preview [one change on the current Brief](paired-screen.md#reviewed-article-comparisons). `score._replication` compares both full lists using `brief_family`. `score.comparison_usage` reconciles completed turns even on failure. `review_briefs` binds the observations to both rewrites. The local card and score check both rounds through `cli._reviewed_result` before showing outcomes. | [Private comparison, blocked cases and blind observations](../tests/test_brief_evidence.py) |
| What if there is no exact precedent? | [Research instructions](research-agent.md) → `maintenance.action_leads`, `research.bind_work`, `revisit`, `fresh` and `agenda` → [workset.py](../scripts/workset.py) builds the complete selected inputs. `research.observations`, `product_pair`, `contrast` and `review_work` check the [decision on actual tasks](research-agent.md#before-asking-for-budget). `reserve` groups alternatives by actual checks and compares forecasts tied to distinct steps, triggers and guards. `workload` records downstream observations. [activation.py](../src/briefbench/activation.py) checks effective operations. | [Unseen mechanisms and interventions](../tests/test_autonomy.py) · [Full task assembly](../tests/test_workset.py) |
| How can a new task or check join the study? | [outcome_panel.py](../src/briefbench/outcome_panel.py) checks private panels, shared inputs and source excerpts. [work_reading.py](../src/briefbench/work_reading.py) prepares blinded products and withheld contrasts. `screen.work_recipe` keeps ordinary controls separate. [work_records.checkpoint](../src/briefbench/work_records.py) binds private runs to the manifest and ledger. `ledger_report` can retain even a stopped control batch. `reuse` matches worker inputs across changed grading rules and preserves prior costs and stops. | [Gap repair, control ceiling and regrading](../tests/test_outcome_panel.py) |
| What does a user see with `briefbench test`? | [user_entry.py](../scripts/user_entry.py) `describe` detects the input and builds one card with `public`, `local`, `material` or `article`; verdict words come from `entry` in [bench_text.json](../src/briefbench/bench_text.json). `change` rebuilds kept rules with [screen.py](../scripts/screen.py) `increment` and stores them through [treatments.py](../src/briefbench/treatments.py) `keep_daily`. `page` fills [history_page.html](../scripts/history_page.html). | [test_user_entry.py](../tests/test_user_entry.py) |
| Can a new technique reuse the same answer review? | [Saved answers](paired-screen.md#review-existing-answers) use `screen.saved_answers` for local source receipts or a private pair file. [packet_reviewer.py](../scripts/packet_reviewer.py) reuses [judge.py](../src/briefbench/judge.py) for two presentation orders and identity mapping. The host and allowance checks live in `presets`. | [Answer review](../tests/test_answer_review.py) checks blinding, attribution, disagreement, costs and reuse. [Budget tests](../tests/test_budget.py) cover explicit credit mode. Outcomes never decide adoption. |
| Where do source attribution flags come from? | [user_entry.py](../scripts/user_entry.py) `returns` joins the dated `updates` summaries from [public evidence](../bench/public-evidence.json), saved results and private notes by ID. Public follow-ups leave the original grade intact. `linked_review` reads pinned blind reviews. [screen.py](../scripts/screen.py) `checked_article` replays both ledgers. [paired_screen.py](../scripts/paired_screen.py) `source_reading` and `source_review` flag disagreements without changing the recorded grade. `replay_article` still requires a signal for follow-up. | [Attribution checks](../tests/test_source_grades.py) and [exchange](../tests/test_article_exchange.py) |
| How does a natural request reach a frozen comparison? | [Host guide](../AGENTS.md#natural-requests) → [screen.py](../scripts/screen.py) `preview`, `public_history`, `daily`, `session`, `summary`, `delivery` → [panel recipe](../bench/paired-1.json). [paired_screen.py](../scripts/paired_screen.py) keeps the grader separate from discovery. Its `transfer` check flags direct reversals. `summary` withholds a signal that depends on wording alone. | [Public CLI round trips](../tests/test_paired_cli.py) and [independent timing and mutation tests](../tests/test_window_queries.py) |
| Which package is being reviewed? | The [0.2.2-rc.1 candidate](../variants/faithful-edit/brief/SKILL.md) and [first-reply results](skill-acceptance.md#faithful-editing-17-december-2026) are separate from [the checkout package](../skills/brief/SKILL.md). Use `bench preview --daily` to identify the comparison package. Native activation needs a separate observation. | [Distribution](../tests/test_distribution.py) `test_faithful_edit_preview_packages_the_exact_first_response_candidate` and [reapplying a rule](../tests/test_daily_handoff.py) `test_daily_rules_rebase_on_the_review_candidate_without_inheriting_prior_evidence` |
| How does an article result reach Brief? | [screen.py](../scripts/screen.py) `brief_drafts` renders the [growth](../bench/brief-growth.md) variant and eligible daily pair before approval. `increment` edits the header version and inserts one rule before the unique output heading. When the base moves, `reapply` reproduces the original candidate before generating a fresh pair for testing. `brief_followup` uses `replay_article` to recheck both ledgers and the approved control manifest before storing the full package via [treatments.py](../src/briefbench/treatments.py) `brief_files`, `files_sha256` and `keep_skill`. [cli.py](../src/briefbench/cli.py) `next_task` shares the schedule and stop reasons between single and batch runs. `_screen_pair` reconstructs the pair against the [registered incumbent](../src/briefbench/maintenance.py). `_check_growth` rechecks the source and treatment hashes after interactive setup. `_score_pass` repeats the evidence checks after confirmation. [score.py](../src/briefbench/score.py) `brief_plan`, `assignment`, `_recount`, `summary` and `_replication` check feasibility, case assignments and separate scores before private staging. `daily_base` follows the active installation. `manual_files` checks the format of each detected copy for the daily preview. [Daily replay checks](../tests/test_daily_handoff.py) exercise package selection and the frozen first-response route. `require_daily` checks it before confirmation and `adopt_daily` rechecks under lock before selecting the tested package. [Approval boundaries](paired-screen.md#review-a-brief-candidate) | [Private drafts](../tests/test_article_exchange.py), [frozen tasks](../tests/test_tasks.py) and [review gates](../tests/test_score.py) |
| Which coding cases test an implicit decision? | [Opt-in material](bench.md#one-implicit-feature-decision) uses [implicit_feature.py](../scripts/materials/implicit_feature.py) and the private feature checker. [bench.py](../scripts/bench.py) `interactive_screen` checks the B1 package digest, labels both comparisons and requires a fresh `--subscription-only` attestation before starting missing arms. [interactive.py](../src/briefbench/interactive.py) records Brief and worker questions under one cap. Both interactive and independent checks read named grades through `cli._check_metrics`. `gap_hold` checks reviewed ordinary misses and protected files before candidate work. Shared screens and `ab` use `cli._check_protocol` and `cli._frozen_agents` before execution. | [Interactive panel](../tests/test_interactive.py) |
| How do I compare results? | [Leaderboard](../site/app.js) `localTechnique` builds the private records for the article view separately from the archived rows. `publicSnapshot` joins `practicalAdvice` and `evidenceStatus` by source. Editorial recommendations, the tested intervention, added value over Brief and adoption stay separate. `visibleCoverage` counts distinct comparisons under the selected filters. `comparisonNote` distinguishes run overlap from shared accounting. `reviewSnapshot` joins local CSVs by ID. `checkedSnapshot` checks optional [review data](paired-screen.md#local-review-file) against both CSVs. | [Public labels and local imports](../tests/test_public_site.py) |
| How do I use Brief with the evidence? | [Offline view](paired-screen.md#use-brief-and-check-a-rewrite) via [campaign](../scripts/bench.py) `--offline`. The page's `literalChanges` flags changed numbers, filenames, paths and marked wording, `rewriteChanges` locates edits and `briefScenario` illustrates fixed samples. [Blind review](../scripts/review_briefs.py) uses `review_queue` before `score --brief-report` or `--stage-brief`. `readBriefStudy`, `readBriefEvidence` and `readBriefFolder` check the report, index and selected files for the [local comparison](paired-screen.md#inspect-the-tested-change). | [Blind batches](../tests/test_review_briefs.py) and [browser data contract](../tests/test_public_site.py) |
| How do I review an article run from another checkout? | [Article protocol](CLAUDE-HANDOFF.md) → [screen.py](../scripts/screen.py) `article`, `receive` → [exchange.py](../scripts/exchange.py) `Exchange` validates redacted events and recomputes comparisons. Host-specific role restrictions live in [presets.py](../src/briefbench/presets.py). | [Offline cross-directory CLI and Git transfer](../tests/test_article_exchange.py) |
| Which allowance could stop the next turn? | [Window rules](subscription-windows.md), [budget.py](../src/briefbench/budget.py) `movement`, `forecast`, `guard`, `interval`, `tally` with separate clocks, [presets.py](../src/briefbench/presets.py) read-only adapters and `Agent.find` for same-name executable links, [interactive.py](../src/briefbench/interactive.py) `metered`. [screen.py](../scripts/screen.py) `saved_pool` uses `log.read_entries(strict=True)` to check the original ledger before offering further work. The [ledger](data-formats.md#paired-development-records) is private. | [Window tests](../tests/test_budget.py), [lost receipts and restart checks](../tests/test_paired_cli.py), [Stream and seat checks](../tests/test_metering.py) |
| Does each worker see the frozen starter? | [runner.py](../src/briefbench/runner.py) `add_clones` sets line ending policy inside the private clone before checkout. [log.py](../src/briefbench/log.py) provides private handles and process locks. | [Native checkout, locking, permissions and process containment](../tests/test_platform.py) |
| Can I compare one instruction on work the bank already covers? | [Bench](../scripts/bench.py) opens the [twelve-task catalog](shared-bank.md#compact-tasks) without a call. [shared_study.py](../scripts/shared_study.py) selects from [compact_bank.py](../scripts/materials/compact_bank.py) by default. [shared_bank.py](../scripts/materials/shared_bank.py) retains the previous edition. [shared_author.py](../scripts/shared_author.py) checks additions against the selected inventory. [shared_session.py](../scripts/shared_session.py) binds the plan and receipts. [Reports](shared-bank.md#read-all-three-layers) separate correctness, quality and use. | [Coverage and checker versions](../tests/test_shared_bank.py) · [Compact cases and independent checks](../tests/test_compact_bank.py) · [Default bank, approval, isolation, reuse and recovery](../tests/test_shared_study.py) · [Account checks](../tests/test_budget.py) |
| How are seeded materials reproduced? | [bank.py](../scripts/materials/bank.py) uses `starter` for isolated panel starters and `prepare` for separate task and key trees. The fixed sets share `fixed`. [build_cases.py](../scripts/materials/build_cases.py) supplies common generation options and the seeded integration, focused edit and evidence synthesis builder. [bench.py](../scripts/bench.py) `load_set` and `material_identity` verify the private copy. `bench_tasks` checks order before returning those same tasks. | [Fixed sets](../tests/test_coverage_materials.py), [seeded data](../tests/test_materials.py), [feature requests](../tests/test_feature_request.py), [import failures](../tests/test_failing_import.py), [missing facts](../tests/test_missing_fact.py) |
| Where does a backend command start? | [cli.py](../src/briefbench/cli.py) `run` and `build_parser` dispatch core commands. `arguments` registers [ordered options](../src/briefbench/arguments.json) with live choices and converters. Each parser sets its own exclusive groups. [entrypoints.py](../src/briefbench/entrypoints.py) `COMMANDS` and `run` delegate [bench workflows](bench.md). | [Parser tests](../tests/test_cli.py) cover type conversion and isolated defaults. [Entry point tests](../tests/test_entrypoints.py) cover installation, help, forwarding, maintenance and redaction. |
| How do new sources share a bounded diagnostic? | [Selection and admission](technique-selection.md#diagnose-an-import) → [intake.py](../src/briefbench/intake.py) `collect` and optional legacy `extract` → [diagnostics.py](../src/briefbench/diagnostics.py) `diagnose`, `generate`, `continuous` with [review rules](../bench/intake-rules.json) → [panels.py](../src/briefbench/panels.py) `select` then `price`. [screen.py](../scripts/screen.py) rechecks saved claims when [exchange.py](../scripts/exchange.py) validates a receipt. | [Context](../tests/test_source_context.py) · [diagnostics](../tests/test_diagnostics.py) · [private intake](../tests/test_intake.py) · [isolation and price](../tests/test_panels.py) |
| What can we measure when both answers pass? | [Quality workflow](technique-selection.md#quality-workflow) → [quality.py](../src/briefbench/quality.py) `published`, `reviewed`, `assess`, `enrich`, `library` → [quality_flow.py](../scripts/quality_flow.py) `plan`, `calibration`, `saved`, `measure`, `blind`, `review`. [quality_check.py](../scripts/quality_check.py) checks two Python entry points or [local form captures](../scripts/quality_page.html). [outcomes.py](../src/briefbench/outcomes.py) `assessment`, `apply_followups` and `screen.delivery_layers` use `evaluation.review_pair` and `interpret` for correctness, quality and use. Preserve per-goal observations, harm and costs. | [Article through report and independent follow-ups](../tests/test_quality.py) |
| When does an uncovered condition lead to new work? | [Quality rules](../bench/intake-rules.json) → `quality.extend` → `quality_flow.grow` → `quality_check.validate`. [audit.py](../src/briefbench/audit.py) freezes unseen groups and compares predictions with separately sealed labels. | [Growth, seals, exposed groups and denominators](../tests/test_quality.py) |
| Where are the completed December launchers? | [Original runtimes, Git revision and checksums](article-run.md#december-development-comparisons). `bench development-study` retains their plan previews. | [Evidence and runtime references](../tests/test_public_site.py) |
| Where are the previous terminal probes? | [Archived host probes](bench.md#archived-host-probes) records both capture versions and links the two offline `replay` checks. | [Receipt replay](../tests/test_archived_host_probes.py) |
| Is advice duplicate, retired or due for review? | [maintenance.py](../src/briefbench/maintenance.py) `registry`, `search_index`, `search`, `catalog`, `check`, `require_review`, `runnable`; `cli.py` `cmd_maintenance`; [public registry](../claims/lifecycle.json) | [test_maintenance.py](../tests/test_maintenance.py): interval boundaries, changed inputs, canonical cycles, retirement, command gates, concurrency and private journal |
| Why will an experiment not resume? | [cli.py](../src/briefbench/cli.py) `cmd_ab` → [treatments.py](../src/briefbench/treatments.py) `check_unchanged`, `templates_sha256`; frozen inputs in [experiment.py](../src/briefbench/experiment.py) | [test_bench.py](../tests/test_bench.py) `test_a_changed_request_template_or_judge_prompt_is_refused`; [test_tasks.py](../tests/test_tasks.py) `test_pinned_versions_refuse_drift_before_model_calls` |
| Are model and effort settings actually applied per arm? | `cli.py` `cmd_init` → `_worker_variant`, `_template` → `cmd_ab`, `_run_arms`; `presets.py` `Agent.argv` owns native effort flags. Optional `workers` preserves the old common-worker format | [test_worker_settings.py](../tests/test_worker_settings.py): same prompts, distinct invocations, frozen/logged identities, A/A controls and drift refusal. Offline checks establish wiring, not model benefit |
| How does a source instruction reach the system prompt? | `treatments.py` freezes the source file. `cli.py` checks the registered host flag at init and resume, keeps the task request identical, and passes the instruction as a separate argument in the treatment. The [O01 card](../claims/explore-broadly.md#prospective-decision-screen-27-november) names the shared material and exact source. | [System placement, ordinary controls and decision checks](../tests/test_desk_decisions.py) |
| Does a task-conditioned settings policy apply a real selected profile? | [settings_policy.py](../src/briefbench/settings_policy.py) `freeze`, `request`, `selected`; `cli.py` `_select_worker`; frozen `worker_policy` and `selector` | [test_settings_policy.py](../tests/test_settings_policy.py): visible inputs only, actual per-profile flags, unchanged worker prompts, preparation accounting and fail-closed selection |
| Is native review actually invoked and metered before repair? | `presets.py` `task-reviewer`; `cli.py` `_native_review`; [native_review.py](../src/briefbench/native_review.py) freezes the diagnostic handoff | [test_native_review.py](../tests/test_native_review.py): native commit target/model, confined review, findings handoff and unknown-usage stop. Real activation still requires live validation |
| Do integration checks constrain public behavior rather than internal helpers? | [integration_public.py](../scripts/materials/integration_public.py) `probe` supplies `integration-state/2`; [tasks.py](../src/briefbench/tasks.py) `load`, `freeze` verify saved checker dependencies | [test_integration_public.py](../tests/test_integration_public.py): independent reporting implementation, input integrity, strict flags, observable replacement and dependency tampering; v1 remains unchanged |
| Which tasks match a new recommendation? | [Article coverage](bench.md#article-coverage-before-running-controls) uses [screen.py](../scripts/screen.py) `coverage`, `match_coverage`, `article_recipe` and `jobs` to select observable checks and guards. `article` resolves the quoted effect before merging candidates. `control_plans` groups identical control recipes before estimating cold usage. `summary` checks panel tasks against their frozen materials and requires distinct pairs. `check_requester` checks the order of delivery, turns and local citations. [Exchange](../scripts/exchange.py) verifies the frozen selection and shared receipts. | [Selection, retirement and adoption](../tests/test_article_exchange.py) |
| How does a completion report match a tested change? | [Panel rules](bench.md#article-coverage-before-running-controls) → [presets.py](../src/briefbench/presets.py) `report_trace` → [paired_screen.py](../scripts/paired_screen.py) `report_receipt` and `report_verdict` compare the final edit, command, output and reported exit status. `assess` checks structured deliveries for duplicate keys. [Independent grading](../scripts/paired_feature.py) checks repair, retention and scope. [Screen](../scripts/screen.py) rechecks private turns and separates the primary outcome from completion. | [Order, proof and behavior](../tests/test_project_regressions.py) · [Control reuse and redaction](../tests/test_article_exchange.py) |
| Who received the missing decision and what did retries cost? | [Saved comparison](bench.md#review-a-saved-interactive-comparison) uses [bench.py](../scripts/bench.py) `question_report` and [interactive.py](../src/briefbench/interactive.py) `report` to distinguish questions, rounds, answers and citations. [Turn accounting](../src/briefbench/budget.py) includes retries once. [log.py](../src/briefbench/log.py) `workflow_calls`, `metered` and `json_object` reject inconsistent usage and ambiguous receipts. Inspect the copy and final work before attributing a benefit. | [Separate roles, retries and shuffled facts](../tests/test_interactive.py) · [Missing receipts](../tests/test_budget.py) · [Cross-checks](../tests/test_paired_session.py) |
| How does an article get matched to observable outcomes? | [bench workflow](bench.md#processing-the-article-queue), [campaign procedure](article-run.md), `scripts/bench.py` functions `campaign`, `packet_record`, `focus_controls`. The historical views read the same [audited evidence](../bench/public-evidence.json), including versioned skill decisions. The library opens by article on the December snapshot. **Latest techniques** opens the January review. **More** holds earlier findings, the prompt check and the screening log. The January [technique library](../site/techniques.json) keeps source choices and paired observations separate. `buildTechniques` in `site/app.js` renders it online and in the offline export. Its entries never modify Brief. Task-bound text and named checks feed the runner. `reviewed_stop` recognizes a recorded decision for the exact reviewed controls. `campaign_batch` estimates remaining calls from the same saved control pools and usage records. [Handoff observation](../src/briefbench/handoff.py) records interim deliveries while the worker is running. | [Article grader tests](../tests/test_article_materials.py) and [packet and campaign tests](../tests/test_bench_script.py) |
| How does an interactive candidate reuse ordinary controls? | `bench interactive` selects frozen tasks. [interactive.py](../src/briefbench/interactive.py) shares A1 across candidate hashes and tracks worker, copy preparation and requester turns. [Presets](../src/briefbench/presets.py) supply the stateful transport for each supported host. The original handoff pipeline and `clarified` remain available. | [Fake-agent cases](../tests/test_interactive.py) exercise both paths, reuse, failures and metering. [Frozen pilot](build-plan.md#four-task-metering-pilot-frozen-8-december-2026) |
| How can a fresh execution reuse a saved planning control? | [paired_screen.py](../scripts/paired_screen.py) shares `run_fixed` and `workflow_report` across F16, F20 and F22 and supplies the confined worker and [grader](../scripts/paired_feature.py). [paired_session.py](../src/briefbench/paired_session.py) `Ledger` stores private records, `Protocol` freezes the retry, chat and retail protocols, and `Study` binds each completed control to its handoff. [log.py](../src/briefbench/log.py) `workflow_calls` feeds the bench usage totals. | [test_paired_session.py](../tests/test_paired_session.py) covers the command, resumption, handoff drift, no-room and usage stops |
| Where is the H02 retry rehearsal? | Retired on 18 December 2026 to stay within the code budget; H02 is closed. Its last version is [retry_screen.py at 2618672](https://github.com/Freedom-Jack/briefbench/blob/2618672ec48b0627a80ec78f31127449e04c9c44/scripts/retry_screen.py). `presets.py` `Agent.retry_receipt` stays: it extracts turn-local usage and conservative action evidence. | [test_retry_receipt.py](../tests/test_retry_receipt.py) |
| How are tool-free chat replies timed, metered and reviewed? | [support_chat_screen.py](../scripts/support_chat_screen.py) `Study` freezes the order and rubric, shares neutral sessions, and binds blind packets to exact captures. L01 uses separate terminology grades on the shared controls. [support_chat_capture.py](../scripts/support_chat_capture.py) `Capture` reuses `runner.Conversation`, the `system-chat` preset and `log.workflow_calls`. | [test_support_chat_capture.py](../tests/test_support_chat_capture.py) covers event timing, reconciliation and stops. [test_support_chat_screen.py](../tests/test_support_chat_screen.py) covers the bench command, identity checks and blind no-room gates |
| How are tested intermediate commits preserved? | [staged_screen.py](../scripts/staged_screen.py) freezes the F20 cases and plans. [staged_workflow.py](../src/briefbench/staged_workflow.py) uses paired turn accounting, checks an immutable tree with the [confined stage grader](../scripts/staged_grader.py), and preserves accepted commits as Git bundles. | [test_staged_workflow.py](../tests/test_staged_workflow.py) covers cumulative grading, recovery, plan drift and usage stops |
| How do two reviews and revisions share a single draft? | [review_screen.py](../scripts/review_screen.py) configures the F22 comparison. [review_workflow.py](../src/briefbench/review_workflow.py) saves the draft, verifies the read-only review tree and fresh revision start, and records findings, grades and metered turns. | [test_review_workflow.py](../tests/test_review_workflow.py) covers resumption, same-draft verification, no-room and usage stops |
| How does a worker get an independent numeric receipt? | [retail_appendix.py](../scripts/materials/retail_appendix.py) seals the two estimates and separate command checks. [tasks.py](../src/briefbench/tasks.py) checks the private dependency hashes. [cli.py](../src/briefbench/cli.py) matches the prompt packet and [feedback.py](../src/briefbench/feedback.py) publishes a receipt while the worker runs. The R10 recovery replays two archived controls after a grader import failure; the recovery run stays local, and the screening log gives [R10](../bench/campaign.md#r10)'s public outcome. | [Receipt tests](../tests/test_feedback.py) cover activation, protected records and usage. [Recovery tests](../tests/test_retail_grader_recovery.py) cover fresh grader commands and archived evidence identity. |
| How does a worker reproduce and verify a released incident? | The [cross-version generator](../scripts/materials/export_incidents.py) is retired. New replay packets require the current Python series. [operational_replay.py](../src/briefbench/operational_replay.py) runs the archived exporter and the submitted patch on the reported input. [cli.py](../src/briefbench/cli.py) activates the replay for the exact packet. | [test_operational_replay.py](../tests/test_operational_replay.py) covers activation, restricted requests, late workers, snapshot integrity and usage |
| How is target pressure compared without crediting incorrect speedups? | [inventory_latency.py](../scripts/materials/inventory_latency.py) freezes the requests and confines the submitted implementation. The trusted parent measures latency and independently checks outputs and fresh lookups. [paired_screen.py](../scripts/paired_screen.py) `sample_verdict` compares each claimed measurement with one command and its output. [treatments.py](../src/briefbench/treatments.py) renders the task-bound replacement request. | [test_inventory_latency.py](../tests/test_inventory_latency.py) covers timing and report grades, [test_window_queries.py](../tests/test_window_queries.py) checks sample receipts and [test_bench_script.py](../tests/test_bench_script.py) covers replacement delivery and the no-room stop |
| How can a real reviewer grade saved retail reports? | [retail_review.py](../scripts/materials/retail_review.py) freezes the common materials. [retail_review_screen.py](../scripts/retail_review_screen.py) stages the read-only input, meters capture and binds human grades to a blind packet. R03 and R06 share detail-enabled controls. R06 records the private tool audit after grade lock. | [test_retail_review_screen.py](../tests/test_retail_review_screen.py) covers staging, shared controls, usage stops, packet integrity, human no-room and audit handoff |
| How is the reserved retail follow-up scored once? | [retail_signal.py](../scripts/retail_signal.py) meters confined paired capture, validates the approved protocol, simulation and captured output hashes, then writes an exclusive reservation before scoring both forecasts and the historical baseline on the same cohort. | [test_retail_signal.py](../tests/test_retail_signal.py) covers equal inputs, unknown usage, edits, races, failed seals and recency-group fit |
| How does a reviewed depth rewrite reach a fresh worker? | [retail_review_screen.py](../scripts/retail_review_screen.py) meters the read-only rewrite on matched retail tasks, freezes it for fidelity review and passes the exact eligible request to a fresh worker with the same read-only detail as the controls. | [test_retail_review_screen.py](../tests/test_retail_review_screen.py) covers shared controls, no-room, unknown usage, exact handoff and distinct blind review packets |
| How are concurrent edits and reviewer decisions preserved? | [worktree_screen.py](../scripts/worktree_screen.py) meters each F12 worker, retains the combined or separate patches and binds human decisions to candidate patch hashes. The independent grader checks behavior with its expected values held outside the candidate. | [test_worktree_screen.py](../tests/test_worktree_screen.py) covers concurrency, no-room and usage stops, conflicts and reviewed resolution |
| How do answers become a worker prompt? | [cli.py](../src/briefbench/cli.py) `_skill_questions` → `_interview` → `_render`; [treatments.py](../src/briefbench/treatments.py) `interview`; [runner.py](../src/briefbench/runner.py) `Conversation` reads the stream and [presets.py](../src/briefbench/presets.py) `_CodexSession` matches answers and usage to the acknowledged turn | [test_tasks.py](../tests/test_tasks.py) `test_session_interview_reuses_context_and_returns_the_brief`; [test_codex_support.py](../tests/test_codex_support.py) covers late receipts and unknown-usage stops |
| What may workers read, and where is the check withheld? | [cli.py](../src/briefbench/cli.py) `cmd_ab`, `_confinement`, `_run_arms`; role permissions in [presets.py](../src/briefbench/presets.py), processes and clones in [runner.py](../src/briefbench/runner.py) | [test_tasks.py](../tests/test_tasks.py) `test_the_worker_can_reach_neither_the_bench_source_nor_other_sessions_files`; [test_codex_support.py](../tests/test_codex_support.py) `test_task_roles_fail_closed_and_do_not_inherit_tools_or_effort` |
| Why are controls reused, or why did a screen stop? | [scripts/bench.py](../scripts/bench.py) `selected`, `same_worker`, `comparable`, `comparison_usage`, `guardrail`, `run` and `go`. Before the next treatment, `treatment_stop` checks `max_net_wins` against the recorded source outcomes. [runner.py](../src/briefbench/runner.py) validates optional frozen worker environment profiles that must also match for reuse. | [test_bench_script.py](../tests/test_bench_script.py) covers matching settings, materials, environment and usage stops. [test_worker_settings.py](../tests/test_worker_settings.py) verifies environment propagation and rejection of drift. |
| How does the native project-rule experiment verify delivery? | [native_guide.py](../src/briefbench/native_guide.py) stages the guide. [native_guide_hook.py](../src/briefbench/native_guide_hook.py) verifies the native sources and exact submitted request. [presets.py](../src/briefbench/presets.py) binds the native configuration. [cli.py](../src/briefbench/cli.py) `_run_arms` checks receipts and meters the launch before reporting grades. | [test_native_guide.py](../tests/test_native_guide.py) covers placement, metering and refusal when startup or submission receipts are missing. |
| Can separate recipes share exact materials and controls? | `scripts/bench.py` `set_home`, `material_identity`, `plain_name`; optional `reuse_from` and `controls_experiment` retain exact task paths/hashes and all compatibility gates. `board` filters shared usage to exact tasks and distinguishes an accounting stop from a ready retry | `test_bench_script.py` `test_material_and_control_reuse_keeps_exact_task_hashes_and_refuses_drift`, `test_missing_reused_material_is_not_generated`, `test_board_includes_only_matching_shared_controls_and_blocks_unmetered_retry` |
| Why is a promising result not adopted? | [cli.py](../src/briefbench/cli.py) `cmd_score` → `_score_pass` → [score.py](../src/briefbench/score.py) `summary`. For automatic scoring, `_used` checks saved decisions against `check_outcome` before resumption or scoring. Together, `summary`, `_cost` and `review_queue` keep incomplete receipts, duplicate IDs and unanswered fidelity questions visible. Decision rules in [stats.py](../src/briefbench/stats.py) | [test_score.py](../tests/test_score.py) `test_a_win_over_the_cost_cap_is_not_adopted`; [test_review_briefs.py](../tests/test_review_briefs.py) `test_single_arm_briefs_can_be_reviewed_without_becoming_paired_evidence` |
| What does trial cleanup preserve? | [cli.py](../src/briefbench/cli.py) `cmd_clean` reads private trial metadata and skips live trials; working clones, worktrees and scratch can be removed while output records remain | [test_bench.py](../tests/test_bench.py) `test_clean_removes_worktrees_and_keeps_the_output`; [record invariants](evidence-records.md#principles). Trial cleanup is separate from developer worktree housekeeping |

To finish skipped answers for B without another trial, use
[`review`](../scripts/review_briefs.py) → `review_queue` with interactive
review enabled. [Review tests](../tests/test_review_briefs.py) cover
the original answers, trial identity and completion after interruption.

**Execution trace.** Recipe and task selection → compatible shared controls →
frozen experiment → interview and prompt rendering → confined worker → hidden
check → append-only run or trial record. Start at `scripts/bench.py` for screen behavior,
`cli.py` for a trial, and `presets.py` only for vendor commands, sessions and permissions.

**Evidence trace.** Source in [the backlog](../BACKLOG.md) → claim card → named
treatment and recipe → private frozen experiment and trial records → score →
reviewed decision. Use [evidence-records.md](evidence-records.md) to follow identities
and [the protocol](experiment-protocol.md) for interpretation. A development result,
research recommendation or historical plan does not authorize adoption or execution.

**Search current files first.** These commands list and search without running agents:

```sh
rg --files src/briefbench scripts tests
rg -n 'check_unchanged|templates_sha256' src/briefbench tests
rg -n 'same_worker|comparable|guardrail' scripts/bench.py tests/test_bench_script.py
```

This includes non-ignored untracked work. Search [claims](../claims/README.md),
[research](research/README.md), dated status and [design history](design-history.md)
explicitly when tracing evidence. Keep nested worktrees, environments, generated
packages and caches out of ordinary searches. Ignore rules are not a privacy boundary.
Materials generators embed synthetic programs as strings: regex matches on `def`
or `class` there are not necessarily generator symbols. If definitions or import
edges need indexing, use a live AST parse; [test_architecture.py](../tests/test_architecture.py)
already has a small `local_imports` example. Static imports are not a runtime call graph.

**Keep the routes accurate.** When mapped behavior, files or symbols change, review
this table and its tests in the same change. Check local links and named definitions;
put a supersession pointer beside obsolete guidance. Keep result counts in their
dated records, not in this index. The [navigation research](research/agent-navigation/report.md)
records the source evidence and proposed navigation checks; coding-performance
improvement remains unmeasured here.

### Component and data layout

**Repo layout.**

```text
plugin.json                 the repo root as an Agent Plugin: name, the skill's version, description
.claude-plugin/marketplace.json
                            a one-entry marketplace that Claude Code and Codex install from
CHANGELOG.md                the skill's versions; the release notes come from here
skills/brief/
  SKILL.md                  steps, rules, lenses; at most 150 lines
  agents/openai.yaml        Codex: run only when called
src/briefbench/
  errors.py redact.py log.py
                            errors and exit codes, key scrubbing, the append-only log
  presets.py                the only vendor-specific module: Claude Code and Codex as worker, rewriter, asker, judge
                            and stand-in requester; their confined forms for task files
  treatments.py             original, clarified, skill:<folder> and snippet:<file>; interview and render templates
  experiment.py             init's frozen settings, the decision rules, repo settings
  runner.py                 worktrees, setup, both arms, protected paths, checks, diffs
  judge.py, judge_prompt.md pairwise judge, both orders
  stats.py                  sign test, Clopper-Pearson, net-preference and Tango intervals, median interval, both rules
  score.py                  the report and its JSON
  cli.py                    init, ab, score, clean
claims/                     claim cards, public
scripts/package_skill.py    reproducible skill ZIP, with the bench's hash of the folder
scripts/run_tasks.py        runs a list of task files unattended
scripts/bench.py            the bench: makes its fixed tasks, runs the plain prompt and each trick, writes its table
bench/                      recipes and trick lists: bench-2-codex.json is the current default, bench-3-codex.json
                            is opt-in, earlier recipes are kept; public-evidence.json, the audited evidence, and
                            campaign.md, the screening log generated from it. Per-run boards stay local
site/                       Brief demo, reviewed techniques and historical views of bench/public-evidence.json
examples/                   public examples written for publication, such as the bench audit
variants/                   candidate skill variants that experiments compare; not installed skills
scripts/materials/          generators of materials with an answer key, such as planted_cause.py
scripts/plan_trials.py      the trials a public test needs, from its calibration, by exact calculation
scripts/audit_check.py      your labels of calibration reports, compared with the check
.github/workflows/          offline tests on every pull request; a draft release when a brief--v<version> tag is pushed
tests/                      offline tests use fake agent CLIs; live tests run the real ones
```

**Data, all under `~/.briefbench/`.** Set `BRIEFBENCH_HOME` to move it. Formats are in [data-formats.md](data-formats.md).

```text
experiments/<name>.json       frozen settings, one per experiment
repos.json                    per repo: setup command, check command, protected paths, judge allowed
log.jsonl                     append-only: trial, aa, excluded and failed lines
trials/<id>/output/           each trial's prompts, diffs, logs, headless requests and replies, judge replies
audits/<name>.json            your labels of an experiment's reports, from scripts/audit_check.py
(temp) briefbench-<id>-…/a, b the two arms' worktrees, outside the data folder; `clean` removes them
```

**Commands.**

| Command | What it does |
| --- | --- |
| `briefbench init <name> [--a T] [--b T] [--judge CLI] [--rule two-step\|fixed:N]` | Asks for whatever you leave out: the worker, the rewriter (with a skill treatment), each model, the judge (Enter for none) and your cost cap. Shows the commands and asks before freezing (`-y` skips). Also `--worker`, `--rewriter`, `--<role>-model`, `--cap`, `--timeout MINUTES`; for a fixed rule `--net-min`, `--alpha` and `--futility-at`; for materials with an answer key `--scoring check`, `--strata HELP,HARM` with `--margin`, and `--tasks LIST` with `--seed-source`; and `--stage` with `--plan-commit`, `--plan-url` and `--replicates`. Defaults: `--a original --b brief`, no judge, two-step, 30 minutes per arm, stage `development` |
| `briefbench ab "<prompt>" [--aa] [--experiment NAME]` | The prompt as an argument, from `--file`, or `-` to paste it. Eligibility, task type, goal and check, the skill's questions, both arms, check, blind pick, judge, fidelity review, one log line, how to keep the winner. With `--task FILE --only SIDE`, one arm runs once and is logged as a run, for the bench ([bench.md](bench.md)) |
| `briefbench score [<name>] [--json]` | The report above |
| `briefbench clean` | Removes finished trial worktrees; diffs, prompts and logs stay |

Exit codes say what to do next: 2 fix the command, 3 fix the setup, 4 a trial step failed and its log says why, 130 cancelled.

**Runner.** Role commands live in `presets.py` as argument lists, not shell
strings. `runner.py` owns processes, clones/worktrees, checks and diffs. Ordinary
interactive experiments and check-scored bench screens use different role commands
and timeouts; inspect the frozen experiment and recipe before reproducing a run.
The current task-role permissions, session transport, usage accounting and reuse
rules are described in [the bench workflow](bench.md#execution-and-reuse); their
historical validation runs are kept in a local implementation record.
A CLI's dollar estimate is not a subscription bill.

## What to reuse

| Need | Choice now | Revisit when |
| --- | --- | --- |
| Daily prompt improvement | The skill in your host | Observed acceptance failures need a reviewed change |
| Running treatments | Claude Code and Codex, headless, on your plans | A third CLI documents scripted use on a consumer plan |
| Judge prompt and combining rule | Arena-Hard-Auto's prompt (Apache-2.0), MT-Bench's both-orders rule | A calibration protocol is agreed |
| Paired statistics | The audited standard-library sign test and intervals | Clustered tasks or graded scores need more: export to [evalstats](https://github.com/ianarawjo/evalstats) (MIT) |
| Results from other tools | None | A contributor has promptfoo or `claude plugin eval` results: one passive importer for that export version, cache provenance kept |
| Controlled tool-using tasks | Worktrees and protected paths | Tasks need isolation worktrees can't give: an [Inspect](https://inspect.aisi.org.uk/) adapter, treated as its own environment |
| Proposing variants | Small variants that carry a post's advice close to its words | A stable task bank and a trusted score exist: GEPA's `optimize_anything` (MIT), accepted only after a fresh test |

No dependency is added to claim compatibility. Before an integration, test one real import or run against the exact upstream version and check its license.

## Public project and evidence policy

Publish the useful skill and the evidence process before trying to support every host or task type. A complete inconclusive study is more useful than a showcase presented as proof. Public data is opt-in and reviewed; public examples are written for publication, or properly licensed, and labelled as demonstrations. Private trials never become public fixtures by removing a name. No automatic uploads, harvesting of conversations, automatic publication or pooled cross-user telemetry. One maintainer at first, a bounded supported core, and clear contribution routes; negative evidence and method reviews are first-class contributions. The full plan is [community.md](community.md).

## Build order and current state

For current next actions use [the standing queue](../BACKLOG.md#resume-here); for
execution use [the bench workflow](bench.md), and for phase gates use [the build plan](build-plan.md#1-phase-map).
Screens since 23 November 2026 are summarized in the [screening log](../bench/campaign.md).
The phase table of 19–20 November 2026 is kept in the [design history](design-history.md#phase-snapshot-19-to-20-november-2026).

One test has been scored: round 1 of the skill's growth, which tested the skill's own question section and gave worse ([report](../claims/results/questions-first.md#round-1-worse)). Pilots, calibrations and bench screens are development data, and no improvement is claimed. The first public release comes after this evidence, not at the end of P0. Phase 4 of the [phase map](build-plan.md#1-phase-map) decides whether to keep 0.2.1, revise it or release the v0.3 delivery shell, and whether any tested trick earned adoption; [P4 First public release](build-plan.md#7-p4-first-public-release) lists what a release needs.

## Decisions

Earlier decisions, from 5 to 20 November 2026, are in the [design history](design-history.md#decision-log-5-to-20-november-2026), each with a pointer to the section of this page that states its rule now. The decisions below still hold.

Made while building stages 0–3, on 2026-11-02 to 2026-11-04, still holding:
- The skill improves prompts (and, since 2026-11-20, may carry adopted settings advice as a note after the brief); no brief files, status markers, retired lists or evidence lines.
- Subscriptions, not APIs; Claude Code and Codex only for now. Gemini CLI stopped serving personal Google accounts in June 2026; whether consumer plans may run its successor, Antigravity CLI, from another tool is disputed, and its free tier trains on prompts and code.
- No three runs per arm; a noisy bench needs more pairs instead.
- The rewriter gets the skill's text in its prompt, not through the host's own skill loading, so any folder can be compared and an installed copy can't interfere; Claude Code's slash commands are switched off for it.
- CLIs are found on PATH first, then in the desktop apps. Codex's model is left to its default unless you name one, because `codex exec` doesn't report which model answered.
- Your setup and check commands run in a shell, since you wrote them; agent CLIs never do.
- `brief` means your installed skill; any other folder is `skill:<folder>`.
- The judge rules only on trials you picked, is skipped without a goal or when a side is over 60,000 characters, and replies with the five Arena-Hard-Auto labels.
- The cost cap applies to both medians, extra time and extra tokens, as a percentage of A's.
- Your rewrite of the skill is version 0.2.0; it runs only when called. The bench reads a linked or copied install, which you keep current, so experiments freeze a copy with `skill:<folder>`. Since 2026-11-06 it is not the base for the grown skill, and since 2026-11-18 not a source of its instructions.
- CPython 3.15, standard library only, managed with uv; data under `~/.briefbench/`.

### 2026-11-23: naturally cheap completed comparisons

The maintainer approved replacing the default full-bank sweep with a complete source-family screen plus two fixed regression sentinels. The shared bank and two-run controls remain; controls are created only when selected and then reused. The lean confined worker, explicit medium effort, pinned CLI versions and session interview define a new bench-2 configuration. Its brief is returned by the final interview turn, without a separate rewrite process. The released skill and variant text are unchanged. The version-2 render/template hashes and changed worker commands require new experiments and baselines; historical logs remain scoreable. A persistent consumption ceiling is an exceptional guardrail, not a normal completion target. See [bench.md](bench.md) for the selection and reporting rules.

### 2026-11-23: Codex is the requested bench host

After a partial attempt used the frozen Claude Code recipe, the maintainer clarified that the intended host was Codex and authorized implementing its missing support. The default `bench-2-codex` recipe retains the bank and fixed screen design, with fresh controls on `gpt-6.1-sol` at medium effort. Existing Claude Code controls cannot stand in for them. Codex task workers and headless roles use named permission profiles with read isolation, replacing the older `workspace-write` preset's limitation described in historical sections above. The session interview uses the subscription CLI's stdio app server, with one ephemeral thread, no SDK or paid API client. Protocol state and token accounting are kept inside the vendor adapter; the core remains vendor-neutral and has no runtime dependency. [The bench workflow](bench.md) describes confinement and reuse. Results on advice sourced from Claude Code are labelled as transfer to Codex; they do not establish a result on the source's harness. No skill or variant wording changed, and fidelity, equal-information and adoption gates remain.

### 2026-11-23: maintenance on next bench use

The maintainer approved the [lifecycle proposal](research/trick-lifecycle/report.md)
with elapsed-time checks on backend use, explicitly excluding scheduled jobs.
[Maintenance](maintenance.md) specifies the implemented local checks and review
workflow. The public registry preserves current and historical provenance; the
private journal records opened/completed reviews. First use is due, completion
requires the current input token and a note, and changed inputs invalidate a token.
Model work pauses when review is due; reporting and cleanup remain available.
Neither review completion nor a development screen establishes continued efficacy.
The support is dependency-free and does not implement replay, semantic merging or
a new statistical retirement rule.

### 2026-11-23: two public entry points

The maintainer requested one frontend skill and one backend bench. `brief` is the
only installable skill, and `briefbench` the only installed executable. The backend
now routes the shared bank (`bench`) and study helpers (`tasks`, `review`, `plan`,
`audit`, `check-briefs`) alongside existing experiment and maintenance commands.
These reuse the source checkout's script implementations, with the caller's
streams, environment, working directory and exit codes; output remains redacted.
Old script invocations remain compatible. No new skill, service or third product
is added. Variants and A/B arms are inputs required for controlled comparisons,
not public entry points. Packaging/material generators remain developer tools.

### 2026-12-18: one user entry

The maintainer asked that users learn one entry point. `/brief --bench` followed
by what to test (`$brief --bench` in Codex) becomes the only user-facing way to
reach the bench; plain `/brief` is unchanged. The spelling `--bench` avoids
ordinary prompts that begin with "bench". This refines the 2026-11-23 decision:
`brief` stays the only frontend skill and `briefbench` the only executable. The
`bench preview` modes and the other bench subcommands remain maintainer and
research tools, outside the user path.

- **Skill.** At the next Brief version bump, with that version's regression
  check, `SKILL.md` changes in three places only: the description; an opening
  rule that a request starting with `--bench` is not a prompt to improve; and
  the existing out-of-scope sentence, which then hands the request to BriefBench
  through `uv run briefbench test --guide`, or says how to install it and stops. Nothing else
  enters the folder: the bench hashes every file in it, the rewriter receives
  all of `SKILL.md`, and the private Brief layout accepts only `SKILL.md`,
  optionally with the fixed `agents/openai.yaml`. The skill still logs nothing,
  keeps no records and runs no comparison itself. Bench task prompts never start
  with `--bench`, so the rule stays inert in the bench's own rewrites. Until that
  version is accepted, the skill's current boundary text, the
  [component table](#component-boundaries) and the rules in
  [AGENTS.md](../AGENTS.md) stay in force.
- **Bench.** One agent-facing command, `briefbench test`, detects its input: a
  known ID, whose existing result is reused first; a link; a skill folder; a
  file, or text saved privately outside Git; or nothing, for history and the
  Brief's status. A test card shows the detected type, the change, the source's
  condition, the comparator, the tasks, the success check and the expected
  usage, and the user corrects it before anything runs. A user's own tasks need
  the user's success check; without one, only the shared bank's tasks apply.
  Nothing runs without the user's yes, enforced by briefbench. A fixed result
  card opens with one of five verdicts computed from the numbers: helped on the
  tested tasks; worse; no difference because the plain prompt already passed;
  no difference; or not finished or not testable, with the reason. It then gives
  the counts with tie kinds, failed and excluded trials, actual usage, model,
  version, date, evidence level and limits. Agents show it unchanged.
  `briefbench test --guide` prints the agent's steps and changes with the bench,
  not the skill.
- **Keep.** A result card offers inspection by default. Show a dated
  observation, practical advice and any earlier verdict separately.
  The [private history](paired-screen.md#private-history) displays the
  latest finding first. A preference needs explicit agreement to the
  exact personal wording, which remains untested. The user may choose
  a rule regardless of the source verdict, only in the private
  Brief (`brief/` under `BRIEFBENCH_HOME`). Each kept rule carries the
  source verdict, evidence level and the user's condition, and can be undone. It cannot change
  the skill's responsibilities or basic rules, never enters the public skill and
  never changes shared or public conclusions. Keeping must leave one installed
  Brief, not a plugin copy beside the private one.
- **History.** Records stay in `BRIEFBENCH_HOME`; there is no separate app,
  service or database. `briefbench test --page FILE` writes a read-only page
  from a small standalone template, the narrowed form of the deferred viewer.
- **Order.** The bench side first, without touching the skill; the routing rule
  at the next version bump, then keep and undo, then the page when needed.
- **Built 18 December 2026.** [user_entry.py](../scripts/user_entry.py) gives the
  cards, `--keep`, `--undo`, `--rebase` and `--page`, offline and with no model
  calls. A kept rule enters the private Brief under a `user kept` proof that
  `daily_base` accepts. The routing rule waits as the
  [0.2.3 candidate](../variants/bench-entry/brief/SKILL.md) for its live
  two-host check. That historical decision used the 0.2.1 baseline.
  No installed plugin copy was available to confirm where hosts keep one, so
  the guide asks the user to remove a duplicate instead of detecting it.
  To stay within the budget, three closed one-off scripts were retired:
  `feed_contract_audit.py` (B02), `progress_observer.py` (O02) and
  `retry_screen.py` (H02). Each is unchanged at commit `2618672` on `main`.

### 2026-12-19 Quality after a correctness tie

Use the [four-stage diagnostic](technique-selection.md#quality-workflow) for
supplied local articles and work. A quality question determines the task
family, evidence, risk and minimum difference. Select before looking at
cache hits. Lock the ordinary pair and each treatment to task content,
settings, origin and assessor version. Report the raw measurements even
when the primary outcome is unknown. Acceptance of a method on constructed
contrasts only permits a development diagnostic within its stated bounds.
Independent held-out validation, live authorization and any change to
daily Brief remain separate decisions.

The original [research checkpoint](research/quality-coverage/report.md) was
reviewed internally during implementation. The automatic extension is
limited to versioned template parameters. A broader user outcome needs
independent evidence. The budget comes from consolidating material builders,
storing authored templates with the pinned fixtures and archiving four
completed [single-study runners](article-run.md#december-development-comparisons).
Preserve original checker hashes on historical reports. Never relabel old
controls as fresh work after a material or grading change.

## Deferred

Until a named workflow or experiment needs them: automatic article discovery, AI-assisted claim drafting, replaying logged tasks, task routing by type, a placebo built into the bench, model judges that decide, importers, an Inspect adapter, an optimizer, an interactive viewer for private runs (the [2026-12-18 decision](#2026-12-18-one-user-entry) built only a read-only page), an MCP server, a combined analysis of several people's studies (only with a reviewed method, never a naive pooled win rate), a cross-study technique ranking and chat-only tasks. Also a Claude Code mod that applies an adopted settings note when you send the brief: Claude Code's mods can send a request to a different model, and community mods also set the effort that way, but Codex has nothing like it, so it waits until a settings trick has won a round.

**Set aside on 2026-11-06: a bank of public GitHub bug fixes as the main material.** Public task sets checked that day had nothing newer than 2025 and assumed Linux Docker. Running many repos' install and test code on this machine needs your consent. And bug fixes leave little room for most of Rieseberg's tricks. Hidden-test coding tasks stay in the table for the tricks they fit: build them small, or with your consent, when those tricks come up.

**Never:** paid API calls, API keys, or a fallback to either; hosted storage of your records; telemetry. The first plan's provider layer stays retired.

If the first study is inconclusive and the bench burdensome, keep the skill experimental, publish the result and stop expanding the bench. If useful observations accumulate but automation is unnecessary, the skill plus claim cards is a valid durable project.

## Sources

Historical implementation checks for [presets.py](../src/briefbench/presets.py)
include the read-only asker on 5 November 2026 and confined worker on
6 November. After a pilot arm used a script left by the other arm in shared
temporary storage, separate arm directories were checked live with Claude
Code 2.1.317 on 9 November. The stand-in answerer and confined task asker
and rewriter followed on 10 November. These dates describe the original
checks. Current host acceptance has separate requirements.

- The essay: Felix Rieseberg, ["How to be more ambitious: A tutorial for humans with models"](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/), 13 Oct 2026.
- Research snapshots: [Prompt optimizer landscape](research/prompt-optimizer-landscape/report.md), [Prompting technique benchmarks](research/prompting-technique-benchmarks/report.md), [Value of prompting techniques](research/value-of-prompting/report.md), [Benchmark methodology](research/benchmark-methodology/report.md), [Settings advice](research/settings-advice/report.md); primary-source checks in [design-research.md](design-research.md).
- Skills: [Agent Skills specification](https://agentskills.io/specification), [donation to the Agentic AI Foundation](https://www.anthropic.com/news/donating-agent-skills-to-the-agentic-ai-foundation), [Claude Code](https://code.claude.com/docs/en/skills), [Codex and ChatGPT](https://learn.chatgpt.com/docs/build-skills), [Gemini CLI](https://geminicli.com/docs/cli/skills/), [Cursor](https://cursor.com/docs/skills), [Copilot](https://code.visualstudio.com/docs/copilot/customization/agent-skills), [Vercel skills installer](https://vercel.com/docs/agent-resources/skills).
- Distribution and updates, checked 2026-11-06 (dated sources for every host in [design-research.md](design-research.md), section 9): [Agent Plugins 1.0.0](https://agent-plugins.org/specification), [Claude Code marketplaces](https://code.claude.com/docs/en/plugins/host-marketplace), [Codex plugins](https://learn.chatgpt.com/docs/plugins).
- Judging: [MT-Bench paper](https://arxiv.org/abs/2306.05685), [Arena-Hard-Auto](https://github.com/lmarena/arena-hard-auto), [skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator), [Anthropic: evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents).
- Prompt-skill ideas: [ECC prompt-optimizer](https://github.com/affaan-m/ECC/tree/main/skills/prompt-optimizer), [claude-code-prompt-improver](https://github.com/severity1/claude-code-prompt-improver).
- Running agent CLIs on a plan, checked 2026-11-03 against Claude Code 2.1.309 and Codex 0.166. On 2026-11-05 Codex's flags were rechecked against 0.166.0-alpha.6, and the rewriter, asker and judge roles ran live through Claude Code 2.1.317 and Codex; the worker role last ran live through Codex on 2026-11-03: Claude Code [headless mode](https://code.claude.com/docs/en/headless), [authentication](https://code.claude.com/docs/en/authentication), [legal and compliance](https://code.claude.com/docs/en/legal-and-compliance), [usage limits](https://support.claude.com/en/articles/11145838); Codex [non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode), [approvals and security](https://learn.chatgpt.com/docs/agent-approvals-security), [pricing and limits](https://learn.chatgpt.com/docs/pricing); [Gemini CLI's move to Antigravity CLI](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli), 19 May 2026.
- Unattended trials, checked 2026-11-06 against Claude Code 2.1.317, live: the sandbox settings `filesystem.denyRead`, `failIfUnavailable` and `allowUnsandboxedCommands` ([sandboxing](https://code.claude.com/docs/en/sandboxing)), and `--output-format stream-json`, `--strict-mcp-config` and `--setting-sources` ([CLI reference](https://code.claude.com/docs/en/cli-reference)). In the sandbox, writes to the home folder and reads of the data folder failed, while Python with a heredoc ran.
