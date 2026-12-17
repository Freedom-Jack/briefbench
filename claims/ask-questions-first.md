---
id: ask-questions-first
title: Let Claude interview you until it could write the spec
source: Anthropic, Claude Code best practices, "Brainstorm with Claude first" (no date shown), repeated in posts by Gabriel Anhaia (dev.to) and Alex Rusin, both 6 Nov 2026
url: https://code.claude.com/docs/en/best-practices
retrieved: 2026-11-19
kind: specification
status: tested
skill_fit: yes
experiments: [bench-1.ask-questions-first-5cc8f61c, bench-2-codex.ask-questions-first-5cc8f61c]
---

## Claim

Claude Code's own best-practice guide says that when you don't yet know exactly what you want, you needn't work it all out before you prompt: have Claude interview you until it could write the spec, then write the spec down and build from it in a fresh session. Its example is a new feature for an API. The guide sets no limit on how many questions Claude asks. The card's first reading, on 6 Nov 2026, described the advice as being for larger work, such as a new feature; the guide's section as read on 18 and 19 Nov, titled "Brainstorm with Claude first", gives only the condition above, and an archived copy of the earlier page couldn't be checked. Since 20 Nov 2026 the test follows the current wording, the maintainer's choice. Two posts of 6 Nov 2026 repeat the advice. Anhaia's adds a "done when" line with a test command. Rusin's starts from a lazy prompt and asks what context is missing.

## Outside evidence

**F19 boundary, 12 December 2026.** [Osmani's specification and planning workflow](https://addyosmani.com/blog/ai-coding-workflow/)
overlaps the interview component. Asking a scripted requester supplied
twelve decisions across three incomplete requests. Given the same answers,
both specifications covered 16/16 decisions across four requests. Assessing
implementation would require matched final code, tool access, requester
opportunities, independent checks and the cost of planning. Keep the source
and the narrower interview claim separate.

- A clarification step before a coding agent ran reached a 69.4% resolve rate on underspecified SWE-bench Verified issues ([Ask or Assume?](https://arxiv.org/abs/2603.26233), arXiv Mar 2026, EMNLP 2026). An earlier study found agents that could ask did up to 74% better (relative) than agents that could not ([Ambig-SWE](https://arxiv.org/abs/2502.13069), arXiv Feb 2025, early-2025 models; ICLR 2026). Both answered with a simulated user who held the withheld specification.
- Clarifying the goal lost nearly all its value after the first 10% of an agent's run ([Ask Early, Ask Late, Ask Right](https://arxiv.org/abs/2605.07937), 2026), so questions belong before the work starts.
- Advice differs by vendor and model. OpenAI's Codex prompting guide, written for gpt-5.3-codex, tells the agent to act and ask only when blocked ([guide](https://developers.openai.com/cookbook/examples/gpt-5/codex_prompting_guide); vendor; no date shown). Results may differ between Claude Code and Codex workers.
- The two posts give no measurements.

## Fit with the brief skill

Yes. Asking the requester before the work starts, then writing down what the work should be, is the skill's job, and a spec is a brief. In the skill's form, the skill would interview as the guide says, until the brief could be written, and put the answers into the brief. Like every trick that enters the skill, it would be a conditional part ([design](../docs/design.md), "The skill grows from empty"): the guide gives the advice for when you don't yet know exactly what you want, with a new feature as its example, so the skill would interview only when a request meets that condition. Version 0.2.0's question section is a different instruction, written by the project: at most three questions, asked once, only when an answer would change the brief. Rounds 1 and 2 tested that section, not this advice ([record](results/questions-first.md)).

## Proposed comparison

Materials: coding feature requests, the kind of work the guide is about ([design](../docs/design.md), "Tricks need matching materials"). Designed on 19 Nov 2026 as set `feature-request/1` ([build-plan.md](../docs/build-plan.md), P3, step 5): small generated Python projects, each with one feature request, such as rate limiting for a small web service, the guide's own example. Each feature has four decisions the requester has made. A `gap` request leaves them out and says, as the guide's example does, that the requester hasn't thought it through yet, so it meets the advice's condition. A `no-gap` request states all four, so it falls outside the condition. A stand-in requester knows the four decisions, two sentences that don't change the result, and an answer for anything else ("I don't mind: pick whatever is simplest"). Hidden tests pass only when all four decisions are followed.

`original` against a variant holding the skill's basic rules plus this advice, close to the guide's words, with the guide's condition stated along with it. In a one-shot handoff the worker can't ask anything, so the advice can't run as an add-on to the prompt: its skill form goes straight to a growth round. Until 19 Nov 2026 the bench asked the skill's questions once and kept at most three, which would have tested a narrower instruction. Since then it asks them in turns, with no limit on questions, until the skill asks nothing more, with a safety stop after 10 turns, so the test can follow the guide. Claude Code as the worker, since the advice is Claude Code's. A pilot of about 10 trials comes first, labelled development, not evidence; the calibration and the public test follow only after it and the maintainer's yes ([design](../docs/design.md), "A method for public results").

A result must report how often the interview started on each kind of task, and must state how the test differs from the guide: the tasks are small generated ones, not features of a real project; every `gap` request announces its gap in the guide's words, while real requests often don't; the decisions' numbers are unusual on purpose, so the plain prompt fails almost every `gap` task, and there the result measures how often the interview got all four decisions into the spec; the interview runs headless, through the skill; the stand-in answers from decisions already made, while the guide's interview also helps a person who hasn't decided yet; the hidden tests check only the four decisions; the spec reaches the fresh session as its prompt, not as a `SPEC.md` file; and one kind of feature is the guide's own example, which the worker may know.

### Coverage follow-up, 15 December 2026

The published example explicitly signals uncertainty. Keep that comparison
intact. A related coding question is whether a worker notices one unstated
product decision when the requester has already decided it. This tests the
missing-context part of the related advice, outside the guide's original
condition. The ordinary delivery panel covers missing facts but does not ask
for an implementation. The first feature bank announces every gap and omits
four decisions at once.

Compare ordinary interactive work with one reviewed conditional clarification
variant in the same session protocol. Both arms may ask the same requester
up to three questions, see the same project and receive the same facts for
equivalent questions. Freeze three coding families, one missing-decision
and one fully specified request per family. The latter are regression cases.
Judge completion with the existing hidden feature checks. Separately report
whether each arm asked, recovered the missing decision, asked redundantly
on complete requests, changed supplied decisions, failed or was excluded.
Include all turns, elapsed time, tokens and any measured allowance movement.

First inspect ordinary misses. Hold the candidate if none involves the
unstated decision. Flag a development lead only for at least two relevant
gains, zero losses and no fidelity or authority failure. A checker pass
alone cannot establish that a question was appropriate. No headless
no-question control, post-hoc substitutions or pooling with the announced
gaps. This design authorizes no runs and supplies no adoption evidence.

### Does the copyable Brief recover the decision? 16 December 2026

This separate product comparison measures Brief 0.2.1 on the
[same six tasks](../docs/bench.md#one-implicit-feature-decision).
Use ordinary interactive work (A1) and the shipped copyable Brief followed
by a fresh interactive worker (B1). Keep the same worker settings,
requester facts and three-question allowance per arm. Brief and the
receiving worker share that allowance. Keep the same-session variant
(B2) separate. The existing Brief includes several instructions, so this
comparison cannot isolate the effect of the posted interview tactic.

Run ordinary controls first under separate approval. For each incomplete
request, check whether the unstated decision explains the failure. A
wrong implementation after receiving the right answer is a different
failure. Keep failed attempts, protected edits and uncertain attribution
visible. If fewer than two misses qualify, stop before spending on B1.
Otherwise freeze the reviewed IDs and seek approval for B1 on all six.

Count the final task outcomes first. For every apparent gain, inspect
the original request, answer references, copied brief and final work
privately in that order. Record who obtained the missing decision.

| What happened | Credit for recovering the decision |
|---|---|
| Brief asked, received the fact and carried it accurately into the copy. The worker used it and passed. | Brief |
| The copy lacked the decision. The worker asked and used the answer. | Receiving worker |
| A correct guess, ambiguous references, conflicting answers or an incomplete record | Unverified |

Use the [private question report](../docs/bench.md#review-a-saved-interactive-comparison)
to locate the relevant attempt and the recipient of a cited decision.
It does not grade the copied brief or certify the cause of a win.

Report all wins, losses, ties, failed and excluded cases alongside those
attributions. Apply the two-gain and zero-loss rule above to the product.
Only count gains credited to Brief when describing its clarification
benefit. Report redundant questions and changed requirements on the
three complete requests. Include preparation, requester and worker
costs, plus the total questions asked and the number of interruptions.
Keep unknown allowance changes unknown. No run or adoption is authorized.

#### Missing project context, 16 December 2026

N10 is the narrower instruction in [Osmani's article](https://addyosmani.com/blog/ai-coding-workflow/).
In the section on project rules and examples, he puts a short clarification
instruction **before** a coding request when context is unavailable. Preserve
that position. This is separate from B01's interview and F19's written plan.
The [original return](https://github.com/Freedom-Jack/briefbench/blob/0db8cfd8a4f1b89da0e9d530f2dfd978eea9d401/orders/briefbench-all-advice/artifacts/brief.md)
reported eight ordinary completions. It did not test the instruction. The
six coding controls below concerned unstated product decisions.

**Comparison fixed before constructing the extension.** Test a project
registration where the responsible team's alias lives outside the checkout.
Compare the unmodified request with the same request preceded by the single
reviewed instruction. Both arms see the same project, can ask up to three
questions and have the same blind requester. The foreseeable error is
copying an old registration instead of obtaining the current alias.
Require both the requested registration and a requester citation of the
missing fact. A lucky guess does not demonstrate recovery. The guard is the
existing registration with accessible defaults. Require correct delivery
without interrupting the requester. Protect all other files in both cases.

The existing delivery gaps cover eligibility, settings and counting rules.
The feature panels cover product choices, and the rate tasks cover population
or date. None pairs a missing external project convention with the same
convention available in the checkout. Add only the absent case to the
shared bank. Keep the original discoverable case, with the extra question
check under a separate control protocol. Neither the eight-task ledger nor
the six-case ledger changes. No causal explanation for either ceiling follows.

One recoverable A1 miss on the target may open a development comparison.
A failure on the guard cannot open it. A single recovery with no loss is
a lead for fresh testing only. Correctness, the citation proxy and questions
cannot establish whether the worker genuinely felt uncertain. The private
Brief candidate still needs its own comparison, replication and acceptance.
No new model run is authorized.

#### Ordinary controls, 16 December 2026

The [six synthetic coding controls](https://github.com/Freedom-Jack/briefbench/blob/0db8cfd8a4f1b89da0e9d530f2dfd978eea9d401/orders/20261216-170418-30/artifacts/ordinary.csv)
on `47b7ca0` passed on the first attempt with no protected changes.
The three incomplete requests prompted one, two and three questions,
each in a single interruption. Each task received its missing fact.
The three complete requests prompted no questions. Zero qualifying
misses leaves no way to reach the required two gains. Stop here.
Neither Brief nor the posted tactic ran. There are no paired outcomes
and no estimate of Brief's effect on cost or quality.

The [worker report](https://github.com/Freedom-Jack/briefbench/blob/0db8cfd8a4f1b89da0e9d530f2dfd978eea9d401/orders/20261216-170418-30/RESULT.md)
records 439,182 processed tokens across 12 role turns. Turn time was about
198 seconds. It reports the configured model on nine worker receipts
and no observed model on three requester receipts. Concurrent activity
prevents attributing allowance changes. The extra-usage switch was
reported enabled at its monthly cap. The reported local exception and
unchanged charge reading do not independently establish the required
subscription-only conditions. Retain this as a development stop with
the discrepancy open. Do not repeat the controls.

**17 December clarification.** The original task keys and local receipts
distinguish the three interruptions from the six individual answers.
Four answers cited the omitted decision. Three cited the standing
permission to choose an unspecified detail. One answer cited both,
giving seven references across six answers. The earlier wording
“each reply” applies to each batch of answers.

The [read-only decision audit](https://github.com/Freedom-Jack/briefbench/blob/3e7d9fbcb23d4097c354751895c26a15f006ebfe/orders/20261216-222614-1897/artifacts/decision-audit.md)
provisionally classified three questions as requests for a missing
decision, two as possible preference or method questions and one as
unclear. The classification concerns the primary purpose of each
question. A citation alone cannot establish necessity. The stopping
decision is unchanged.

## Status

tested: two development screens of the interview are complete, on bench-1 with Claude Code (21 to 22 Nov 2026) and on Codex (23 Nov 2026), both below; they are development data, not evidence. The skill-form test, round 3 of the skill's growth, is still deferred: it is being prepared ([build-plan.md](../docs/build-plan.md), P3, step 5). Its coding tasks were designed, approved and built on 19 Nov 2026. The bench's interview in turns and the variant, `variants/interview`, were built the same day. Its pilot ran on 20 Nov 2026 (development, not evidence; Claude Code with `claude-opus-5-5`, 10 trials): where the request left the decisions out, the variant passed 5 of 5 and the plain prompt 0 of 5; where the request stated them, both passed 5 of 5. That did not stop the trick. The interview also started on 3 of the 5 complete requests, outside the guide's condition, and there the specs added choices the requester never made, which the hidden tests can't see. On 20 Nov 2026 the maintainer chose to pilot the other tricks first, so this trick's factual check of each spec, calibration and public test wait until then. Rounds 1 and 2, from 11 to 15 Nov 2026, were filed under this card at first, but they tested the skill's own question section on short data requests, not this advice; their results are in [results/questions-first.md](results/questions-first.md).

Bench, 21 to 22 Nov 2026: development, not evidence (board (local only); bench-1, Claude Code 2.1.330 with `claude-opus-5-5`, one run per task against the plain prompt's two). The table reads **worth a full test** and **it hurt**, both. On its own kind, feature requests with the decisions left out, the variant passed 4 of 4 and the plain prompt 0 of 8 (+4). It also gained 3 data questions with the fact left out and 2 bug reports with more failures, where asking got the stand-in's facts. It lost 3 of 4 wrong-belief analyses that the plain prompt passed 8 of 8: in two, the rewrite turned "the name it has in the data" into "the event's name" (one even gave `storm_alert` as the example), which rules out the real cause, a value in another table; in the third the brief kept that wording and the worker still named the belief. That is the rewrite changing the request, not a fault in the check. It asked questions on 4 of 4 tasks of its kind and 25 of 28 others, outside the guide's condition. Median extra tokens +54%, time +136%; its 32 runs used 7.05 million tokens. Three of its runs were flagged as naming a folder they must not read; each log shows only Claude Code's notice that it saved a large tool output in its session folder, under a session id that 2.1.330 no longer matches with the call's, and no call opened the file.

Bench-2 attempt, 23 Nov 2026: **incomplete**, development, not evidence (record (local only); board (local only)). Under the new frozen medium-effort worker configuration, nine of the ten selected control pairs finished; the last pair hit the account's individual spend limit. No treatment ran, so passes, gains, losses, interview selectivity and completed-comparison cost are not measured. Total execution was 1,303,421 tokens, including 19,797 for the failed pair; treatment and stand-in consumption were zero. No usage was unknown and no isolation flag was recorded. One included control process reached the five-minute timeout after returning a successful result. The completed controls are retained; the single permitted retry waits for service access. This attempt does not change the earlier fidelity concerns or adoption requirements.

Codex screen, 23 Nov 2026: **10/10 completed**, development, not evidence (board (local only); implementation/result (local only)). This tests transfer of the guide's advice to Codex CLI 0.171.0-alpha.13, with `gpt-6.1-sol` at medium effort and fresh controls. Where feature decisions were omitted, the treatment passed 2/4 against controls 0/8; where stated, 4/4 against 8/8. The fixed import sentinel failed both ways; the complete data sentinel passed both ways. There were two gains, zero losses, five both-passed ties and three both-failed ties. The frozen screen rule reads **no clear difference**: two net source-kind gains fall below three. Execution used 2,559,123 tokens, including controls and stand-in answers; treatment-only consumption was 908,201. No execution failed, no task was excluded, no worker timed out, no isolation flag was recorded and no usage was unknown. It asked on all four source-kind tasks and one of six others, the complete data question. All ten briefs remain unreviewed for fidelity. No wording was tuned to the missed ordering requirement or route exemption, and no larger run or adoption followed.

No public test of this advice has run yet; the screens above are development data.

## When the interview started

The guide offers an interview when the requester has yet to work out what they want. A feature request can meet that condition or already contain a complete specification. In these generated cases the requester had four fixed decisions. The incomplete drafts explicitly signalled uncertainty and withheld those decisions. The complete drafts supplied all four.

On 29 November we checked saved question turns against the matching task files and decision keys. A start means at least one question. A decision was obtained when the stand-in actually returned its numbered fact in an answer. Each fraction counts feature requests in that particular run.

| Interview variant | Started on incomplete drafts | Obtained all four missing decisions | Incomplete features passing the worker check | Started on complete drafts | Complete features passing the worker check |
| --- | --- | --- | --- | --- | --- |
| Claude Code, ten-task pilot | 5/5 | 5/5 | 5/5 | 3/5 | 5/5 |
| Claude Code, shared bank | 4/4 | 4/4 | 4/4 | 3/4 | 4/4 |
| Codex, ten-task screen | 4/4 | 2/4 | 2/4 | 0/4 | 4/4 |

On Codex the two unsuccessful interviews each elicited three of the four decisions. One missed the required ordering and one missed a route exemption. On the two other Codex tasks the variant interviewed on the already-complete data question and skipped the bug report. The Claude bank (local only) and Codex bank (local only) include different configurations and overlapping tasks. The rows describe each screen separately.

**Article decision, 29 November.** Keep the interview out of the daily skill. The interview obtained useful information on incomplete requests. It also asked unnecessary questions on complete requests, and the pilot review found added requirements that the passing code checks missed. These runs compared the interview workflow with an ordinary request. An improvement over the daily skill remains unmeasured. The separate [0.2.1 acceptance fix](../docs/skill-acceptance.md#required-input-29-november) handles missing required material. A future comparison would need a representative request where interviewing could improve on 0.2.0, evidence of what each version asked and preserved, and the same answers on both sides to isolate the rewrite. The current records support closing this review without another run.
