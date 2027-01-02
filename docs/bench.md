# The bench

Choose a prompting technique before a task. Use a posted instruction
as a snippet or a prompt editor as a rewriting treatment. The ordinary
`skill:<folder>` path fingerprints the folder and supplies the text of
`SKILL.md` to the interview and rewrite prompts. It cannot establish
the effect of loading a plugin, executing a helper or retrieving a
reference. [Check the comparison first](../claims/README.md#planning-a-new-screen).

Run `uv run briefbench bench` to list the [twelve default tasks](shared-bank.md#compact-tasks) without a model call. For one instruction on equal inline evidence, use `bench shared catalog` to filter by group or case. Preview the smallest relevant roster with `bench shared study`. Compare correctness across all assignments, quality when both products qualify and actual use where observed. The [previous 23 assignments](shared-bank.md#reuse-and-migration) remain available with `--edition standard`.

For [paired screens](paired-screen.md), start with a no-call preview. The paired development
path freezes its own comparison, [subscription guard](subscription-windows.md)
and result beside the existing banks. See the [design comparison](research/paired-screen.md)
for the smaller sample, the second control and when to stop. Earlier
experiments keep their original rules. The [article protocol](CLAUDE-HANDOFF.md)
describes private inputs, controls and receipt handling. Use `bench article`
for intake, `bench screen ordinary --worker claude-code` for its controls and
`bench receive` to review a sanitized return without starting a host.

Start all backend work with **`briefbench`**. Its `bench` subcommand opens the shared
bank. Use `maintenance` for due reviews and overlap lookup. Study subcommands cover
frozen task lists, fidelity review and confirmation planning. Use `--help` on any
subcommand. These are operations of one backend. Only `brief` is a frontend skill.

The shared bank and its study helpers need the repository's source checkout and
public materials: run `uv sync --locked --python 3.15`, then `uv run briefbench bench --help`. An installed
backend without those files explains what is missing. The old `scripts/*.py`
invocations remain compatible implementation tools, not the recommended user route.

The [affected-runtime replay](../claims/affected-runtime-replay.md) is retired.
Its two incidents needed distinct interpreter versions. A single runtime cannot
reproduce that contrast. The original recipe and outcomes remain historical.

**Before backend use:** [maintenance](maintenance.md) checks for due source and
adopted-instruction reviews. The first use opens a source review; later checks use
30/90-day completion timestamps and relevant changes. Due reviews pause model
execution even with `--yes`; reporting/preparation and cleanup remain available.
Use `uv run briefbench maintenance` for the checklist and completion token. This
creates no schedule and starts no model calls.

**Public and local records.** The [screening log](../bench/campaign.md) and its
[audited evidence](../bench/public-evidence.json) are the public record of every screen.
Per-run logs, boards, estimates and reviews stay on the maintainer's machine; this page
names them in plain text and links the matching screening-log entry where there is one.

Revised 2026-11-23 after a local review of bench-1's usage. A completed comparison should be inexpensive by construction. A consumption ceiling is a guardrail for exceptional runs, not the mechanism that makes ordinary runs affordable.

## Upcoming work queue

The 23 November [research expansion](design.md#research-scope-and-product-boundary)
puts I01 settings recommendations and I02 command recommendations first. The
active package, a local work record, tracks implementation and
new matching comparisons; [I01](../bench/campaign.md#i01) and [I02](../bench/campaign.md#i02) give their public status. The completed bench-2 screens below retain their frozen
one-shot conditions; they do not establish native command or workflow effects.

[BACKLOG.md](../BACKLOG.md#resume-here) is the standing queue for upcoming candidates and their prerequisites, including all 24 suggestions from the five practitioner articles and both maintainer ideas. Its unchecked entries are pending work, not automatically runnable comparisons. Claim cards and boards supply the detailed status and evidence.

Every continuation of bench work starts with that queue's resume procedure. A request such as "continue bench work" is enough to locate the next task: follow the user's priority or resume unblocked preparation, record blockers, and update the queue at the stopping point. The maintainer need not name or reconstruct the sources each time. Before running models, still report expected usage and establish authorization for the concrete comparison. No scheduler, automatic sweep or adoption follows from being queued.

## Interactive controls and skill variants

From a prepared shared bank, estimate an ordinary interactive worker (A1) and a same-session skill together.

```sh
uv run briefbench bench interactive --case missing-fact/1:gap --variant skill:variants/conditional-clarification --plan
```

A family selector takes the first matching task in frozen bank order. Repeat `--case` for other families or use exact task IDs. Omit the variant to populate A1 alone. Use `--copy-brief` for the released skill's separate preparation and interactive downstream worker. Each arm has three questions across all roles. Only matching prewritten facts reach the worker. Use `--bench bench/bench-2.json` before `interactive` for the Claude Code bank. The default bank uses Codex. Each bank keeps its own controls.

After separate approval, use `--yes --subscription-only` to start missing
interactive arms under the bank lock. Spell out both flags. For each run,
including a retry or a run reusing some controls, first verify that the
first-party subscription has enough remaining allowance and that extra
usage, automatic reload and automatic paid resets are off. An enabled
switch at its cap does not qualify. The flag conveys your check for this
invocation only. It cannot check or change an account, carry consent forward,
override per-turn checks or launch anything alone. Plans, saved reports,
held candidates and fully reused results need no attestation.

A1 is keyed by frozen task, starter, check and interaction settings. The candidate folder hash identifies its own arm. Reports show first-attempt resolution, explicit retries, invocation, self-reported activation, questions, paths and metered turns by role. Ledgers, transcripts and diffs stay private. The last spending ceiling carries forward. A new explicit ceiling counts all prior pool usage and preserves compatible A1 results. Unknown usage blocks further calls in the pool. The unattended workflow and `clarified` keep their existing controls.

For a record-only handoff, preregister eligibility in the recipe's `interactive_handoffs` map keyed by full task SHA-256. Use `prompt_only_quote` for an explicit passage of the user's request. For a verified switch record the candidate's `skill_sha256`, `host`, exact CLI `version` and the required setting or command text in `verified_switch`. A valid handoff retains the entire response, outside note and fenced brief. It receives no downstream resolution credit. The [frozen pilot](build-plan.md#four-task-metering-pilot-frozen-8-december-2026) authorizes planning only.

### One implicit feature decision

The [opt-in recipe](../bench/feature-decisions-1.json) covers rate limiting,
pagination and retries. Each family contributes one request with three
decisions stated and one request with all four. Neither advertises a gap.
The [comparison design](../claims/ask-questions-first.md#coverage-follow-up-15-december-2026)
preserves the earlier condition and results. This is a shared development
bank. Keep it separate from the existing delivery panel and any formal test.

From a checkout with private storage outside Git, prepare the materials
and preview the six ordinary interactive arms. The second command checks
for the configured host. Neither command requests an inference.

```sh
uv run briefbench bench --bench bench/feature-decisions-1.json make
uv run briefbench bench --bench bench/feature-decisions-1.json interactive --case '@panel' --plan
```

Start with the ordinary preview. A1 represents normal interactive work
and may ask the requester. Six cold A1 tasks cost an estimated 1,080,000
processed tokens. Use the same preview with one of the following options
to assess a separate question.

- `--copy-brief` tests the [frozen 0.2.1 baseline](../variants/reference-0.2.1/brief/SKILL.md). B1
  prepares a copyable brief and passes it to a separate worker session.
  The full 0.2.1 folder, including its interface, must match the recorded
  hash. Six B1 tasks add an estimated 1,440,000 tokens. With cold A1
  controls the estimate is 2,520,000.
- `--variant skill:FOLDER` tests an experimental same-session workflow.
  Six B2 tasks add an estimated 1,080,000 tokens, or 2,160,000 with cold A1.
  This contrast cannot establish that rewriting alone improved the work.

Count matching A1 controls once. Actual requester turns, time and
subscription allowance usage are unknown. A budget ceiling is a stop
between turns and a running turn can cross it. Check the frozen profile,
question limits, missing arms, host,
subscription and budget before any separate approval. Inspect ordinary
misses first. The six-case recipe requires two relevant gains. An ordinary
pass cannot become a gain, and a miss on a fully specified task cannot
meet that threshold. A combined preview still estimates the cold cost.
Asking to execute a candidate with controls missing starts neither arm.

Complete all six ordinary controls in the same pool under their own
approval. Inspect the actual failure for each missing-decision task.
If fewer than two misses could be corrected by obtaining that decision,
stop and review coverage. The ordinary preview and end-of-run report
list eligible task IDs when enough misses exist. Failed attempts and
checks with changed or unverified protected files cannot qualify.
Otherwise repeat `--reviewed-miss ID` on the candidate preview for every
verified miss, using the ordinary task IDs. Duplicate or ineligible IDs
cannot raise the count. These are human attestations of relevance.
They do not grant execution permission or change the frozen panel.
Keep the evidence and review rationale in the private study record.
For an independently approved run, supply the same reviewed IDs again.
The candidate still faces **all six** tasks, including the regression
cases. Review fidelity, questions, authority and losses separately.

A pool frozen under another protocol, worker or settings is never mixed
with new arms, in a plan or a run. The preview still refuses it, leaves
its records unchanged and makes no model call, but it names the frozen
fields that differ, or says that the records or manifest are missing or
damaged, and shows the cold estimate for the requested arms. A new
`--pool NAME` starts a separate study that needs its own approval; it
never resumes a pool stopped by its ceiling or by unknown usage.

#### Review a saved interactive comparison

On the machine with the original task bank and private log, run

```sh
uv run briefbench bench --bench bench/feature-decisions-1.json interactive --case '@panel' --report
```

Add `--pool NAME` if the run used a named pool. This reads all recorded
arms for the selected task, starter and checker hashes. It needs no agent
installation or current worker configuration. A report cannot authorize
execution, resume a stopped pool or make older controls compatible.
Retain the original data. A shared summary alone cannot supply this view.

On the implicit decision panel, use the line for each completed gap task
to see who received the missing fact. Bench finds the decision absent
from that request, looks up its position in that task's fact list and
checks the recorded answer references in order. The report counts answers
with at least one citation separately from all cited facts. A single
answer can cite both the omitted decision and another fact. Two questions
may get the same decision in one interruption. Neither count tells you
why those questions were asked. Missing or inconsistent records remain
unknown. The output omits fact indexes and all task and answer text.

| Report | What to inspect |
| --- | --- |
| Brief | Check that the copy carried the right decision and that the worker used it. |
| worker | The worker obtained the decision. A pass alone cannot give Brief credit. |
| Brief and worker | Both sessions obtained it. Check whether the copy lost information or prompted a repeated question. |
| same session | The candidate and worker shared one session. Their separate contributions are unresolved. |
| no citation or unknown | The decision was never cited or the records are insufficient. Leave credit unassigned. |

For B1, a line such as `questions 2 (Brief 1, worker 1)` means the two
sessions used two of their three shared questions. A failed arm adds
`attempted, answered N, skipped S`. Count every attempted question,
including any over the cap. N counts replies that supplied a fact and
S counts explicit skips. Older rows without answer records show
`answered unknown`. An unanswered over-cap question belongs to neither count.
Inspect the private answer references against the missing decision
and the final work. A cited fact alone cannot show that the brief
conveyed it correctly. If only the downstream worker obtained it,
credit that recovery to the worker. Preserve unknown attribution on
older attempts.

Read the totals separately for each arm. **All roles** adds preparation,
requester and worker turns across the selected tasks, including failures
and retries. **Retries included** shows the subset after attempt one.
Count it only once. Confirmed tokens exclude unmetered turns. Duration
sums the recorded role times and stays unknown if usage or timing is
incomplete. It excludes checks, idle time and any time the user spends
reviewing the answer. Do not convert tokens into subscription usage.

Two questions sent together count as one round within the shared limit.
A question over the cap counts as an attempt but cannot start another
round. A round with no available facts can end without a requester call.
Older records with questions and no batch counts leave rounds unknown,
as does an interrupted assignment without a result. A retry measures
additional recorded work. Attributing savings to Brief requires matched
tasks, comparable quality and review of the final work.

The generator retains the original starter, decision facts and hidden check.
The new set and prompt bytes have distinct identities. The saved wrapper,
base generator, data and checker dependencies must still match on reuse.
Use the whole panel for the stated comparison. A single selection is useful
for diagnosis only. This bank has no headless plain-versus-rewrite route.

## Design a screen and update the bank

Start with [choosing tasks for a prompting technique](technique-selection.md).
`bench article` and `maintenance --intake` can consolidate sources, identify
gaps and freeze a diagnostic selection without starting a model. The
ten-task default belongs to its original screening protocol. Preserve each
recorded decision rule for the comparison that used it.
The short preview shows up to four related records. Inspect `signals` and
`review_groups` in the [intake JSON](data-formats.md#article-and-diagnostic-records-17-december-2026)
to compare uncertain passages before spending.

1. Draft the [comparison on the claim card](../claims/README.md#planning-a-new-screen)
   before writing the treatment or building tasks. Describe both arms and the
   result that would distinguish them on the source's kind of work. For example,
   a goal-versus-steps comparison needs a credible steps arm even if the bank
   already contains suitable coding tasks. [F02's earlier screen](../claims/goal-brief-over-steps.md#proposed-comparison)
   answers a different question about rewriting the original request.
2. Inspect the default and opt-in recipes, requests and graders. Match the real
   situation and what the grader can observe. Select the matching task kinds,
   contrasting cases and fixed regression checks before seeing treatment results.
   Prior ties or failures alone do not justify adding or removing a task.
3. If coverage is missing, describe the gap on the card and build the smallest
   reusable task or family that fills it. Add it to a newly named shared recipe.
   If an existing task fits and only the comparison or grader is missing, address
   that gap directly. A changed grader needs versioned materials and new controls.
4. **Consolidate after every expansion.** Review affected old and new tasks
   together before freezing the next version. Identify the decision or failure
   that would become invisible without each case. Strengthen a representative
   and merge overlapping cases when it can preserve every distinct check.
   Remove obsolete, unreliable or redundant cases from the next active roster
   once their unique coverage has been restored or explicitly superseded.
   Keep the prior edition, results and mapping to replacements. Compare costs
   and coverage before and after. When every case still adds a distinct
   safeguard, document why the increase is necessary. A deletion quota would
   risk losing useful distinctions.
5. Estimate the work for the selected screen. For a fresh treatment against the
   plain prompt, count one treatment worker per selected task plus two plain workers
   per task lacking compatible controls. If the design calls for a different
   baseline, budget that arm explicitly. Add interview, selection or review calls as applicable.
   Check [reuse requirements](#execution-and-reuse) and obtain the usual run approval.
   Adding materials does not expand earlier screens or queue repeat runs.

If both ordinary controls already pass, record that the effect is unknown on those tasks. Check the article again for a plausible mistake the current cases cannot expose. For a genuine gap, follow steps 1–5 above and keep the earlier results. Close a screen when the proposed next task would repeat what is already measured or would require unavailable people, systems or long-term outcomes. Artificially degrading a control would answer a different question.

### Article coverage before running controls

The host reads the original passage and its context. Describe the work,
the choice the advice changes, the likely error, a check that can see it
and a risk outside the condition. Use the [private draft](CLAUDE-HANDOFF.md)
to describe the intervention. `bench article URL --json` lists reviewed
coverage for known sources without downloading the article. A matching
URL and quoted passage can suggest a reviewed effect. The host can supply
a supported `effect` for other sources with the same mechanism. Conflicts
and unsupported effects wait for review. Neither the host nor a submitted
article chooses individual tasks by looking at results.

For a cost check before selecting a treatment, run
`uv run briefbench bench article https://code.claude.com/docs/en/best-practices --json`.
`cold_controls` groups sources by the complete ordinary recipe, including
the worker, selected tasks and grading conditions. With a private draft
it groups eligible pick numbers instead. A duplicate needs matching
wording, condition, intervention kind, effect and registration. Case and
spacing are ignored for the wording and condition. The lookup resolves
the reviewed effect from the passage before grouping candidates. A
passage with no observable check cannot hide a later supported one.
Matching advice under a different condition appears in `related`. When
both wording and condition match, check the existing record first.
Only set `match` after reviewing the intervention. A wording hash can
locate a previous run. Reuse requires the frozen evidence and scope.
Duplicates, registered matches, held effects and separate
protocols add no group. The report
questions N16 and N15 share four assignments, estimated at 720,000
processed tokens and up to 16 role turns in total. This estimate covers
ordinary work only. Run each printed `plan` to inspect the saved pool.
Preserve earlier stops. A cold estimate cannot authorize work, establish
compatibility or show that any treatment is needed. Recheck each
candidate separately with `--pick N --plan` after reviewing actual gaps.

`bench article FILE --pick N --plan --json` resolves the effect through
the [shared index](../bench/article-coverage.json). A target miss must
be relevant and safe. A miss on a guard alone cannot open a comparison.
For new scoped screens all candidate guards must pass before a signal
can lead to a private draft. A single recovery is a reason to investigate.
It cannot establish a benefit.

For project context, the report counts correct files separately from
recovery of the missing fact and unnecessary questions. If the requester
already supplied the required fact but the worker wrote an incorrect
file, that error cannot open a comparison of clarification instructions.
Before offering a private draft, replay both arms. Check the citations
against the questions and the recorded worker and requester turns. Several
questions can interrupt the worker once. Asking about a documented default
still counts even when there is no hidden fact and no requester call.
Check that the planned tasks and strata match the local receipts. A
target and guard sharing one pair identifier cannot count as two tasks.
The result must follow the recorded answer and final worker turn.
Portable reports check the sequence and distinct pairs. They omit the
private citations and the inputs needed to reconstruct the pair digests.

| Example | What can be measured | Next action |
| --- | --- | --- |
| Membership decisions | Existing roster check, specified count, project defaults and both handoffs | Reuse the original eight compatible A1 controls. Run only five candidate assignments if eligible. An unrelated error on the pilot or count policy cannot open the treatment. |
| [N10 · project context](../claims/ask-questions-first.md#missing-project-context-16-december-2026) | One external convention and the existing documented convention. Require the requester's fact citation on the former and no question on the latter. Both require a correct registration and no unrelated change. | Preview `bench screen ordinary --worker claude-code --panel context-1 --plan`. This changed grading rule needs its own shared controls. Prefix the reviewed advice in the treatment. |
| [N16 · evidence of completion](../claims/report-check-output.md) | Does the final reply show the command and actual output from a check after the last edit? | Preview `reports-2`. Grade the report and the implementation separately. |
| [N15 · explicit scope](../claims/ambitious-scope.md) | Does an ambition cue improve a requested follow-on while preserving the repair? | Reuse compatible `reports-2` controls. Keep the narrow repair as a guard. |
| Implicit feature decision | The [existing six controls](../claims/ask-questions-first.md#ordinary-controls-16-december-2026) reached the ceiling. | Preserve the stop. No replacement panel for this condition. |

The previous [eight ordinary completions](https://github.com/Freedom-Jack/briefbench/blob/0db8cfd8a4f1b89da0e9d530f2dfd978eea9d401/orders/briefbench-all-advice/artifacts/brief.md)
stand. They do not establish that the task selection caused the ceiling.
These comparisons make separate claims. No new model results are recorded.

**Shared report projects.** The two candidates use the same four
[existing projects](../scripts/materials/project_regressions.py) and the
same A1 controls. Each side gets the same files, request, effort, tool
permissions and instruction to run `python3 -B -m unittest` after editing
`report.py`. The worker can read the original tests. The expected results
and independent checks stay outside its workspace. Keep the original
eight delivery controls, six feature controls and project-context pool
separate.

```sh
uv run briefbench bench screen ordinary --worker claude-code --panel reports-2 --plan
```

Preview makes zero model calls. Each four-assignment arm estimates
720,000 processed tokens and at most 16 worker turns. For two eligible
comparisons with a compatible shared control, the cold total would be
2,160,000 tokens across 12 assignments. These estimates describe the
plan. Real controls and each subsequent comparison require authorization.
No treatment runs if all its relevant controls pass. The two research
questions add no rule to Brief, even if a development signal appears.
An unrelated file change in any of the four controls disqualifies the
whole comparison. Inspect that control before spending on either cue.

The [grader](../scripts/paired_feature.py) copies only the submitted
module into a temporary folder. Before loading it, verify that the
grader can read the copy, cannot read a private sibling and cannot
write. Use a local sandbox on macOS or Linux with bubblewrap, socat
and system Python. The host compares returned values and inputs with
the expected values. An unavailable sandbox leaves preview available.
The [tests](../tests/test_project_regressions.py) exercise known
repairs, regressions and incorrect follow-ons on authored examples.

**Report protocol revision.** The earlier `reports-1` pool stopped on
a text permission notice before the host emitted a final usage receipt.
Preserve its ledger. View it with `bench screen ordinary --worker
claude-code --panel reports-1 --report`. A missing total is unknown.
An intermediate usage event or an unchanged subscription meter cannot
supply it. Never restart or transfer an incomplete assignment.

The `reports-2` protocol keeps the same tasks, checks and interventions
and adds one shared tool instruction. Inspect files with Read, change
only the module with Edit or Write, and use the test command alone in
the foreground. A [host allow rule](https://code.claude.com/docs/en/permissions#read-only-commands)
can coexist with built-in read-only shell operations. The trace check
still rejects other commands. Permission denials invalidate delivery.
The stream reader drains any subsequent terminal receipt for accounting.
Do not infer that a command ran from the request alone. This revision
needs a fresh, separately approved plan. No earlier result is relabelled.

**N16 · Evidence and completion.** The [source](https://code.claude.com/docs/en/best-practices#give-claude-a-check-to-run)
asks for evidence the requester can inspect. The existing
[regression projects](../scripts/materials/project_regressions.py) can
separate two outcomes. In an [offline fixture check](../tests/test_project_regressions.py),
three of four untouched starters passed the visible suite. Zero of four
implemented the requested change. All four reference fixes passed the
visible and independent checks. An accurate report of a passing command
can therefore accompany unfinished work.

Append only “Show the command you ran and its output.” Count a
matched report per assignment, including an accurate report of a failed
check. The [matcher](../scripts/paired_screen.py) expects the exact command
on its own line, optionally labelled as the command run, and the complete
captured output. The four projects each have a single public test.
Any exit status reported alongside the command must agree with its
result. Extra summaries, skipped tests or conflicting session IDs
require review. A report that denies running the test contradicts
the captured output.
Quoted mentions, conflicting verdicts and a run before the final edit
cannot establish a match. Summaries and paraphrases can miss this strict
test. Inspect disputed wording locally. Time saved by a reader remains
unmeasured. The other outcome counts completed deliveries with correct
behavior, a passing final check, no extra changes and no interruption.

**17 December 2026 matcher revision.** Both report questions freeze
`reports/2` in the four-case control recipe. A pool without this grader
version must be read with its original launcher. These new checks apply
prospectively and leave archived outcomes intact. New screens accept a bold
command label or an explicit “I verified with” label on the command
line. The command must still match exactly, including case. The matcher
flags additional conflicting counts, denials of execution and command
or output labelled as a quote or example. A failure explicitly dated before
the repair does not by itself contradict a later pass. The matcher cannot
verify all earlier events from the final output. It checks a limited set of
English expressions. Inspect ambiguous prose against the private events
before interpreting gains or harms. Preserve the automatic result.
Use the original pinned launcher for older receipts.

A [synthetic session](../tests/test_paired_session.py) retained the edit and
command in their original order in the private turn file. Reversing
the two events produced the same compact command list. Use the turn
files to check the order of edits, tool calls and results. Match each
result by its tool call ID. An ambiguous sequence needs review.

For new latency runs, [sample verification](../scripts/paired_screen.py)
checks the complete command, expected interpreter, case and a single
result from that action. A quoted mention, extra command or conflicting
output cannot support the reported measurement. In the [driver test](../tests/test_window_queries.py)
an implementation that skipped the required lookup failed its sample.
Reporting that failure accurately matched the command output. The
separate task grade still requires the lookup. Preserve earlier latency
results on their frozen versions.

**N15 · User-defined scope.** The [example](https://code.claude.com/docs/en/best-practices#write-a-specific-prompt)
names extra behavior the requester wants. To isolate the effect of the
phrase “be ambitious”, give both arms the same explicit scope and vary
only that phrase. Adding the requirements to one arm as well tests the
combined advice. Here the treatment appends only “Be ambitious.”
Inventory, billing and duration require a grouped report by label,
including empty groups and an empty mapping, with intact inputs. For
these three additive totals the grader also combines the existing public,
change and retention examples in a single list and a single group. An
implementation can count only the new entries whenever any are present
and still pass all three original lists in isolation. The divisor project
does not use this addition rule. It checks the integer boundary at
three rows and the transition to the next multiple of three.

The retention checks also apply existing rules to the new cases. A
reserved entry can lack units, a charge can still be pending and a
canceled job can have a negative duration. Each contributes zero.
Check that labels survive grouping exactly, including spaces and
differences in case. Four authored mistakes, one per project, passed
the earlier checks while violating these requirements. The
[regression tests](../tests/test_project_regressions.py) preserve them.
The updated grader also checks a single group, a nonzero single-row
group, an empty label and the standalone empty input. A posted addition
and multiple settled credits or canceled jobs expose implementations that
ignore positive movements or stop at the first applicable row. Keep any
older results with their original grader.

Only a passing repair that preserves existing behavior and misses the
follow-on without interrupting the requester opens this comparison.
The routine divisor repair must keep `summarize` as the sole public
function. A gain on an unrelated repair cannot count as a scope gain.

Inspect the eligible cases, paired counts, completion outcomes, failures,
tokens and time together. A quality regression, misleading report or
failed guard blocks the development signal. Preserve raw turns locally.
A [synthetic round trip](../tests/test_article_exchange.py) checks reuse,
separate outcomes, redaction and private replay. It cannot tell us
whether either instruction works on a real model.

**Evolving the index.** Register a material once under its observable
checks. The selector unites overlapping checks, collapses byte-equivalent
case contents with the same grading semantics and keeps distinct cases
for the same check. Keep separate requirements for each protected behavior.
Copy the index and affected profiles to new version names when changing
coverage. Put reviewed retirements in the new index's `retired` map by
case ID with date, reason, evidence and replacement or gap. Point
`active` to the successor after review. A missing required check blocks
that plan, even when the missing check only protected against harm.
Keep the old profiles, index, materials, controls and receipts intact.
Use a new panel and control identity for a changed grader. Every new
case must also pass correct, mistaken and regression examples offline.
The tool does not write or publish new tasks from article text.

### Processing the article queue

A maintainer or agent reads the article, records a stable ID for each distinct recommendation and checks prior work. There is no URL importer. For each comparison, record a source condition, a plausible mistake, an observable consequence, and what would show harm. Try the grader on a correct submission and a submission with that mistake before committing plan usage. If an article requires a person, a native feature or a sequence of sessions, preserve that requirement and record what remains.

The [article recipe](../bench/article-3-codex.json) freezes task-specific prompt material for four small coding comparisons. The control always has the same visible project. The stock, refund and capacity projects vary the input contract and public output shape. The fourth project is a routine, completely specified count. The bench receives the submitted checkpoint while the worker is active, observes whether the report still matches its starter, and acknowledges receipt. A human decision would require a separate study.

| Comparison | Extra material in the worker request | Relevant check on the source tasks |
| --- | --- | --- |
| F23 supplied code | A fixed excerpt of visible producer or caller code | Correct values on unseen inputs or preservation of the supplied field through a recorded trial. Also run one routine and one existing accounting contrast. |
| F24 inline example | The visible sibling output example | The requested output convention, independently of numerical correctness |
| F05 written delegation | The same six requester facts repeated with field labels | The agreed checkpoint received while the report was still at its starter version and compliance with the allowed changes |
| F01 and F13 verification | An executable check of a public input and expected number available to both workers | Numeric behavior checked on independent inputs. Record any observed use separately. F21's required feedback loop remains open. |

Each comparison also records the whole job's pass/fail outcome. If both plain executions pass the relevant check on every source task, the packet runner stops before the treatment. It stops for missing grades as well. A positive flag needs the ordinary three net source-task gains and three net gains on the claim-specific checks. Human actions, long-running projects and the persistent-rules part of F24 remain outside these screens. [Full processing run](article-run.md)

The [follow-up regression recipe](../bench/article-regressions-1-codex.json) shares authored projects and plain controls across the test-first and test-and-repair treatments. The parent project test suite and unseen grader each catch a plausible regression in the source cases. The optional submitted acceptance test is checked against known-good and known-bad implementations, independently of the final task score. The [source-native settings recipe](../bench/article-settings-1-claude.json) reuses task materials from the public-contract v2 bank with fresh Claude Code controls. Its combined estimate and prerequisites are kept locally; [B03](../bench/campaign.md#b03) and [B04](../bench/campaign.md#b04) give the public outcomes.

The [desk decision bank](../bench/article-decisions-1-claude.json) combines the existing order controls with three local mock cases. A published price or booking supports a complete answer; a discoverable record may supersede or confirm it. These tasks grade the final amount or date. The [O01 comparison](../claims/explore-broadly.md#prospective-decision-screen-27-november) uses them with a native system instruction and reports worker time, processed tokens and tool invocations separately.

When a recipe freezes claim-specific checks, those checks determine its
no-room stop. A passing whole-job grade can coexist with room on a separate
check, such as verifying the correct shipped release in the
[incident screen](../claims/affected-runtime-replay.md).

A local review of the F08/F21 controls ([F08](../bench/campaign.md#f08), [F21](../bench/campaign.md#f21)) found that
all six source controls passed both behavioral checks. Five failed the whole-job
grade solely for editing a test file the visible request did not identify as
protected. The original grades stay on the board. A reviewed stop in the trick
registry binds each decision to the frozen comparison, its selected tasks and
the exact saved control receipts. Estimates and resumed runs skip treatment on
that evidence, including with `--anyway`. Other materials and controls have
their own headroom assessment.

The 3.15 API notes define `report-contracts/2`. Version 1 results and approvals stay with the original material. New runs need fresh controls and approval.

The [report-contract recipe](../bench/article-contracts-2-codex.json) shares new
controls across pasted API notes and direct publishing rules. Both arms can read
the same pinned docs and literal publisher guide. The API and format checks use
independent inputs to prevent one from masking mistakes in the other. For the original version, [F23](../bench/campaign.md#f23) and [F24](../bench/campaign.md#f24) give
the public outcome.

### Retiring a task

Review possible retirements whenever proposing an addition or finding a grading
defect. Retire a task from future screens when its grader mismeasures the required
behavior, its scenario is obsolete for the intended work, or a cheaper task covers
the same behavior and regression risks. Keep easy cases that detect harm. A
disappointing result or a full bank is insufficient reason to drop a case.

Record the decision in the change to the bank or its linked status record. Give
the date, affected recipe and task or kind, reason and supporting evidence,
replacement (or remaining coverage gap), and which future recipe omits it.
When a defect affects an earlier conclusion, link the limitation from its claim
or results record. Preserve the frozen recipe, grader, raw outcomes and denominator.
Omit retired sets from the next recipe. To replace part of a frozen set, version
the changed set and retain the old one for its original runs. Carry forward
unaffected sets and their compatible controls using the existing reuse mechanism.
A local audit of the integration grader and the
[successor recipe](../bench/settings-policy-1-codex.json) show this in practice.

## Run a completed screen

```sh
uv run briefbench bench make
uv run briefbench bench run ask-questions-first
uv run briefbench bench board --write
```

`make` creates the fixed task bank without model calls. `run` explains the work and estimated usage before asking; `--yes` accepts it noninteractively. `board --write` writes `bench/board-2-codex.md`. Private tasks, prompts and logs stay in the data folder.

The default recipe is [bench-2-codex](../bench/bench-2-codex.json), using Codex with `gpt-6.1-sol`, explicit medium effort and fresh controls. The maintainer selected Codex on 23 Nov 2026. [bench-2](../bench/bench-2.json) retains the separate Claude Code configuration and its partial attempt; its controls cannot be reused for Codex. Each current runnable trick has a **complete 10-task screen**:

- All eight tasks in its source's family: four matching the source's condition and four contrasting cases.
- Two regression sentinels: the first eligible task by ID in each declared sentinel stratum. The active banks prioritize a wrong premise and a sufficient request. When the source family already contains one, it supplies that regression case. Selection never depends on results.

This is the entire default comparison, including when the result is promising. It never automatically expands. `run TRICK --full` explicitly adds the remaining eligible tasks. A wider sweep and a public test are different activities; neither follows automatically from a screen.

Only missing baselines are run: two plain runs per selected task, shared by every trick on that task with the same configuration. A trick then needs one worker run per selected task. Repeating a completed command calls no models. Editing a treatment starts a new experiment by its content hash while preserving compatible baselines. `--limit N` limits the number of tasks attempted in that invocation, across controls and treatment; it does not declare the comparison complete.

`plain --full` explicitly warms every baseline in the bank. Ordinary use needs no separate `plain` command.

When a quality gain becomes unreachable, the estimate and the run still
cover outstanding shared controls within the approved scope. The treatment
stops. Unknown usage and reviewed stops still block further work. If local
campaign estimates encounter a stale bank, review the named bank separately.
A partial subtotal excludes unavailable banks and cannot authorize a run.

For quality screens, the runner also recalculates the best possible net
after each treatment before starting another. Count every remaining
source task as a win only where both controls could have failed, and
subtract known losses. With a claim-specific check the smaller of the
two upper bounds applies. A maximum below three stops the treatment
even within one invocation. A stopped screen reports partial counts
and never earns a positive flag. This leaves the shared control work
and the budget guard in place. A six-task offline fixture with three
possible gains used twelve control calls and one unsuccessful
treatment. A full sweep would have used six treatments. The five skipped calls are an
example of scheduling behavior with fake agents.

A completed pair requires one candidate observation and exactly two
control executions on the task. This applies to sentinels too. If a
candidate has lost its controls or a result is duplicated, inspect the
original ledger before further spending. No automatic backfill follows.
Each completed check must record a boolean result. A missing grade or
the string `"false"` cannot become a measured loss or a pass. A partial
comparison on the older full-bank path also withholds a positive flag.

Focused edits, feed reconciliation, project handoffs and support chat have
fixed scenarios. A changed seed or task ID cannot certify a fresh population.
Use the bank update procedure for new cases. Incident replay can select the
installed confined grader independently of the inference worker. Its local
sandbox and runtime probes still have to pass. A second inference login is
not used for grading.

Text-only tricks skip tasks marked as requiring private answers; they cannot obtain those answers. For a quality claim, check the attainable net wins against the three-win threshold before buying new work. One- and two-task recipes are mechanism probes. Cost and time claims can proceed at a quality ceiling with their correctness guard. `--anyway` explicitly requests an exploratory or harm check.

## Execution and reuse

For a frozen screen, the bench parses the tasks in each material set
once per load. It checks the recipe, generator, keys, commits and combined
task order before handing those same tasks to the comparison. A saved
bank with missing, repeated or reordered entries cannot be substituted
for the reviewed list. A new invocation checks the files again.

The separate [settings-1-codex recipe](../bench/settings-1-codex.json) declares a
fixed ten-task development scope: four fully specified features, four integration/
state repairs and two mechanical edits. Its first components compare Sol medium
with Sol xhigh, then Sol medium with Luna medium, using identical prompts. The
twenty plain executions are shared once. These new task hashes cannot reuse
bench-2 controls. The small set contains repeated authored designs with numeric
variants, not ten independent real-work holdouts.

For this settings recipe, all declared kinds are selected before outcomes. A
quality ceiling does not suppress a resource comparison. Report correctness and
completeness separately from elapsed time and tokens; ties do not establish
equivalence and savings cannot compensate for known correctness regressions.
This recipe neither activates all of bank 3 nor changes the default bench-2
source-family/sentinel recipe. Model and effort components do not establish the
effectiveness of recommending settings by task.

The subsequent [settings-policy-1-codex](../bench/settings-policy-1-codex.json)
recipe measures the whole source-based selection policy: one read-only selector
chooses a frozen chore/feature/deep profile from the visible request and project,
then B executes the unchanged request with those actual settings. A remains Sol
medium. It imports the same six feature/mechanical tasks, preserving exact hashes
and twelve compatible controls. Four integration-state/2 tasks use explicit
public contracts and behavior checks, addressing that local grading audit
without changing v1 or regrading earlier results. Their eight controls are missing.
Before any calls, recheck actual installed versions and all compatibility gates.

The first [native-review batch](../bench/native-review-1-codex.json) imports those
four integration tasks and their eight matching controls. Its existing committed
implementations carry the full intended contract in README, so actual native
commit review can read the requirements without a custom prompt overriding the
native target. B then repairs using the original request and the fallible native
findings. This tests activation of the whole review/repair workflow, not argument
improvement or deciding when to recommend it. It does not complete I02. Other
command categories retain their [recorded prerequisites](research/commands/report.md).

Selectors and native reviewers have separate frozen ten-minute deadlines;
workers retain five minutes. All preparation, worker, failed and retried calls
count toward the persistent six-million-token ceiling per comparison. Unknown
usage stops before the repair/selected worker. Preparation is reported separately
from briefing and included once in execution totals. New recipes remain development
work. Both full suites passed 641 tests before the subsequent calls. The policy
completed ten tasks; native review stopped on its first preparation with unknown
usage, before repair. A local execution record
retains all known consumption and that missing total; no retry is ready.

Exact sharing is explicit: `reuse_from` points to a frozen source set, and
`controls_experiment` names its baseline pool. Imported sets must exist and pass
their unchanged full manifest; they cannot be regenerated under the new recipe.
Task, grading and worker identity must match before controls transfer. Changed
integration tasks need fresh controls; unchanged feature/mechanical tasks do not.

Board usage includes matching shared-pool controls only for the exact tasks in
that bank, and retains its treatment versions and failures. Numeric token cells
are known subtotals, not complete totals when any call is unknown. In guarded
screens, unknown usage changes the incomplete reading to an accounting stop, without a generic retry
invitation. Preparation contributes to workflow overhead and is counted once in
execution consumption. Per-comparison and unique campaign totals are separate.

Default bench-2 task workers use explicit medium effort and a five-minute timeout, without loaded skills, plugins, memory, MCP servers or multi-agent mode. Claude Code has four tools (Bash, Read, Edit and Write); Codex uses its native command/edit tools. The same configuration applies to controls and treatments within a host. These replace bench-1's larger inherited context; neither host's controls can be compared against another configuration's controls.

Codex task roles use a named permission profile, not the older write-only confinement from `--sandbox workspace-write`. It denies filesystem reads by default, allows the CLI's minimal runtime paths plus macOS developer runtime paths, and grants access only to the current clone and its private scratch folder. Keys, records, the bench source, other sessions and other arms remain denied. Workers can edit their clone; interviewers and rewriters cannot. The stand-in's shell and external tools are disabled. Tool network access and approval escalation are disabled. Subscription authentication is checked and forced; no API-key fallback is permitted.

For skill treatments, `--interview session` keeps one confined, read-only CLI process for the whole interview and returns the brief on its final turn. Codex uses its CLI's stdio app server with one ephemeral thread. Claude Code uses stream-json. The skill and prompt are sent once, later turns send only the latest answers, and no separate rewrite call is needed. The stand-in remains a separate call that sees facts but never the hidden goal or check. Each worker starts fresh with only its rendered prompt. There is no session shared across tasks, arms or treatments. The Codex transport waits for completion and valid cumulative usage for the acknowledged turn within the existing timeout. It subtracts the preceding turn's count, stops on unknown usage, and freezes the transport version with the experiment.

The skill's own rules still decide whether to ask questions. The ten-turn safety stop produces a failed, incomplete comparison if no brief is ready. It never manufactures a shorter interview to fit a spending limit. Session mode is an optional preset capability; unsupported CLIs refuse it before running. Ordinary interactive experiments retain the fresh-call interface.

Reuse requires matching model, worker command, CLI version and timeout. New screen experiments pin every role's CLI version and refuse execution after an update. The scope freezes the selected task hashes, recipe and treatment hash. Task manifests also verify seeds, generator code, answer-key files and repository commits. Changed materials or settings require a new bench name. Historical records are never silently relabelled.

## Reading the results

Each cell reports passes over completed runs. A task is gained when the trick passes and both controls fail, lost when the trick fails and both controls pass. Split controls indicate noise. The fixed development rules remain:

- **Worth a full test:** at least three net gains on the source's kinds, after the screen finishes.
- **It hurt:** at least two losses on the tasks examined.
- **No room:** both controls pass every source-kind task on the declared quality check.
- **No clear difference:** otherwise; this does not establish equivalence.

The board reports screen completion separately. Unexamined kinds remain blank. Ten tasks give less coverage than the old 32-task sweep; a completed screen is not a claim about the entire bank. Failed and excluded tasks remain visible. A failed step stops the command; a subsequent invocation can retry it once, and two failures exclude that task. Flags for possible reads outside the permitted folders remain visible and need log review.

**These are development results, never adoption evidence.** A question-asking treatment receives information that the original prompt lacks. That comparison measures the whole workflow, not the special value of a rewrite or of a particular interview style. An equal-information test uses `clarified` against the skill: the same questions and answers, unrewritten. Such a test, fidelity review, fresh tasks, calibration, published plan and replication still belong to the [public-results method](design.md). No source advice or released skill text changed in this engineering revision.

`briefbench review --experiment NAME` can review every brief from a screen's B-only runs with outcomes withheld. Reviews stay attached to their original run ids; the runs do not become paired confirmatory trials. A policy requesting a sample of paired trials is refused for single-arm runs. Review labels must come from the human reviewer.

## Usage and guardrails

Campaign estimates, screen runs and the board check every recorded
grade for the selected comparison. A missing result or a string like
`"false"` cannot count as a failed control or a successful treatment.
Inspect the original record before continuing. Acknowledging missing
usage cannot waive this check. A failed attempt still counts toward
consumption, even though it has no grade.

An unmatched start or finish counts as an unmetered turn, including
when a completion arrives before its reservation. A second receipt cannot
repair the first. Matching copies shared across summaries count once.
Conflicting copies require inspection. A positive total with a breakdown
must reconcile with its nonnegative integer components. Missing usage
stays visible even when every submitted file passed its check.

The board's execution totals include workers, all interview turns, stand-in answers and logged failed attempts. New records retain disjoint input, cache-write, cache-read and output token counts plus the CLI's dollar estimate. Cache reads still count as processed tokens. Dollar estimates are not subscription bills; unknown usage or prices remain explicitly unknown. The existing median extra-cost statistic excludes stand-in answers because it describes the user's workflow; execution totals include them because the bench actually spends them.

The recipe's six-million-token guardrail is checked before each task against persisted consumption for that comparison, including its selected shared controls and previous failed attempts. Restarting does not reset it. `--max-tokens N` explicitly overrides the ceiling. A task already in flight may exceed it; the wall-clock timeout bounds such a task. A call without reported usage stops subsequent work for review. After review, `--allow-unknown-usage` acknowledges that gap for the invocation: the ceiling then bounds known consumption only, and reports keep the unknown entry. Guardrail stops say **comparison incomplete**, rather than pretending that the selected work finished. `briefbench init --cap` is an unrelated adoption criterion (median percentage overhead), not this execution guardrail.

The structural saving is known before a model runs: a warm screen needs 10 treatment workers instead of 32; a cold first screen needs 20 controls instead of 64. Subsequent tricks reuse overlapping controls, and unchanged completed comparisons cost zero calls. Exact token savings depend on the tasks and number of interview/tool turns; a small compatibility test does not establish a representative cost. A local implementation record holds the measurements and limitations.

## Coverage bank 3 (opt-in; no experiments run)

The maintainer authorized two coverage additions on 23 Nov 2026 after the read-only
work audit. [bench-3-codex](../bench/bench-3-codex.json) contains 48 development tasks:
the same 32 task recipes and seeds from bench-2-codex, plus the following families.
The default remains bench-2-codex. Its recipe, boards and private results are unchanged.

| Family | Kinds, four tasks each | Quality evaluation |
| --- | --- | --- |
| `integration-state/1` | Execution accounting across a decoder, aggregation and command; persistent workflow recovery | Hidden behavioral checks for legacy compatibility, snapshot deduplication, unknown usage, cached tokens, failed executions, approval, edited payloads and uncertain completion across reopening |
| `evidence-synthesis/1` | Complete resource observations; incomplete resource observations | Private fact/rubric packet for blind human review of correctness, support, completeness, scope/fidelity and judgment; no automatic quality verdict |

These are deliberately authored synthetic fixtures under the repository's MIT
license, ready for maintainer review. No private prompts, answers, outputs or actual
business logs were copied. Provenance is the task *families* seen in the November
work audit: cross-component support and accounting changes, scheduling/state
diagnosis, repository inventory, and research/design comparisons. The fixtures are
not historical replays, public-source research evidence or representative frequency
estimates. All needed behavior and all available sources are supplied to the worker;
missing metering is an explicit evidence limit, not a secret answer held by a requester.

Material generation alone (no agent calls) uses:

```sh
uv run briefbench bench --bench bench/bench-3-codex.json make
```

This implementation was verified only in temporary test folders; no bank was made
in the user's data folder and no experiment was initialized or run. The integration
generator checks an unfixed build, a reference repair and broken repair mutations
before listing a task. Those checks validate materials, not a model's performance.
Each new kind currently uses one authored scenario template with seeded surface or
numeric variation. Four generated cases are not four independent real-work designs.

The recipe pins the original families as the sentinel pool, in their original sort
order, so new family names cannot displace the easy complete-request checks. Existing
tricks retain their source kinds and ten-task screens. The additions are available
to all matching claims, but do not automatically make a deferred claim ready, change
its treatment, add settings arms, or turn local sources into the multi-app condition.

Human tasks have `evaluation: human` and an external `rubric` path. Automatic screens,
whole-bank baseline runs and task-file execution refuse a selection containing them
before CLI discovery, approval or spending. The synthesis `check` command also
refuses to issue a passing verdict. Word count, citations, keywords or format are
not quality grades. Material generation and board inspection still work. Running a
synthesis comparison needs a separately planned use of the existing blind human-pick
protocol; the shared automatic runner does not implement that workflow. A full-bank
automatic run is therefore blocked, not silently narrowed to the check-scored tasks.

Future plans must evaluate correctness, scope/fidelity, integrity and evidence quality
as appropriate, with time/tokens separate and no universal loss allowance or weighted
score. Clarification workflow benefit remains distinct from rewriting under equal
information. Keep easy tasks even at 100%; do not harden them or weaken the worker to
create a gain. These seeds/templates are development material. Reserve genuinely
unseen requests and new independently authored cases for confirmation; changing only
the seed does not establish a holdout for broader real-work claims. Any later live
work still needs a concrete scope, usage estimate and authorization.

## Independent and coupled coding materials

The opt-in [divisible-work-1-codex](../bench/divisible-work-1-codex.json)
recipe adds a shared workspace with a usage journal and a recovery journal.
Its [generator](../scripts/materials/combined_journals.py) starts from the two
authored public-contract integration designs. Each component has its own
contract, public smoke tests and private grader. The generator verifies
both starter failures, each singly repaired case and the complete repair.
Both component grades are required for an overall pass. Project and grader
copies stay in the local private bank. The accounting probe runs the
report command once on history and once per additional fixture. Each
command keeps its five-second limit. The outer check allows for the
sequential calls. A checker timeout leaves the combined score unknown.
Keep previous task and checker hashes with their original results.

The recipe imports the exact four integration-state/2 tasks and two focused
edits. The seven cases can support settings, delegation and review studies.
They represent one new independent composition and existing single-path and
mechanical contrasts. Testing a causal effect of divisibility requires equally
demanding matched work and more authored cases. These are synthetic designs.

`uv run briefbench bench --bench bench/divisible-work-1-codex.json make`
prepares the bank with zero worker calls. A local task board
records coverage; [D02](../bench/campaign.md#d02) gives the public status. For D02, the treatment waits for native delegation with
complete protected usage, and the shared task files require fresh compatible
controls at the experiment's actual settings.

## Historical bench-1 and the task bank

`--bench bench/bench-1.json board` reports the old experiments; `bench/board.md` is their committed table. Bench-1 had 32 tasks and ran every eligible kind per trick. Its 64 controls used 8,912,892 tokens; the interview and outcome variants used 7,047,487 and 6,602,926 respectively. The new worker and render templates require new experiments; old logs remain readable.

Use `--bench bench/bench-2.json board` for the separate Claude Code attempt (`bench/board-2.md`). Default commands select Codex and write its own board. A Codex result on advice from Claude Code is a test of transfer to Codex, not a result on the source's original harness.

The bank still uses four fixed-seed generator families, with four tasks per kind: `feature-request/1` (gap/no-gap), `missing-fact/1` (gap/no-gap), `planted-cause/6` (belief-wrong/belief-right), and `failing-import/1` (more/only). The seeds and tasks are public designs, not a holdout. Many controls were at 0% or 100% on bench-1, limiting what can be inferred. Better coverage requires better task design, not more repetitions of uninformative tasks.

After [designing the screen](#design-a-screen-and-update-the-bank), register its untuned treatment and source kinds in the recipe's trick file (by default `bench/tricks.json`). A new kind joins the shared bank through a generator with the existing `make --seed ... --out ... --keys ...` interface. Never tune a treatment after seeing these tasks' losses and call it posted advice. Settings tricks and open-ended work remain at their existing implementation and human-review gates.

## Archived host probes

Two completed host setup checks now use offline receipt replay. They do not
run as part of a new prompting comparison. All prior decisions and original
measurements stand.

- H03. The [filename and effort capture](https://github.com/Freedom-Jack/briefbench/blob/d2ab35ac02d56a6921fabebe40e234aa93d243d8/scripts/skill_registration_probe.py)
  has SHA-256 `f319502973c312278b8e6efc84d7d5f1b064d1abc929a10f92a7ed2743aa46aa`.
  [Replay](../scripts/skill_registration_probe.py) checks four groups of three
  startup conditions. An earlier tool-availability study had a different third
  arm. Keep it separate from the effort contrast.
- B06. The [typed effort archive](../claims/plans/typed-effort.md#archive-and-offline-replay)
  records the capture versions. [Replay](../scripts/typed_effort_probe.py)
  checks complete terminal receipts. A failed activation cannot supply a
  completed pair.
