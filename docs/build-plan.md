# briefbench build plan

Start from the current request and the [queue](../BACKLOG.md#resume-here). The [engineering rules](#engineering-rules) apply to changes. Use the phase map to find checks for the specific study, product change or release. Its dates, sequence and estimates describe past plans. They neither schedule new work nor authorize spending.

## 1. Phase map

The following table preserves the plan for the original development cycle. Follow current [engineering requirements](#engineering-rules) when reproducing an older step. Historical runtime versions and estimates apply only to the recorded studies.

| Phase | Work and exit gate | Model-token budget |
| --- | --- | --- |
| 0 · Safe sync and plan | Start the docs branch on rewritten main, preserve local references, and remove the backed-up review uploads in a forward change. Compare both offline suites to baseline and check the diff, links and privacy. Stop for maintainer and control review before commit or publication. | 0 |
| 1 · Public evidence and deterministic repairs | Ship the single audited JSON and static Pages views. Meet all reproducibility, screen, statistics, link and size checks below. | 0 |
| 2 · Fair product harness | Add one reusable interaction mechanism for A1 and B2. Exercise both comparison settings, handoff and metering with fake agents. Freeze the pilot design and estimate before requesting live approval. | 0 |
| 3 · Metered product comparison | Run an approved four-task mini-pilot first. Require fair interaction and complete usage receipts before a separately signed-off eight-task development panel. Report each comparison separately. | Pilot 0.7–1.5M, then panel 1.5–4.5M depending on arms |
| 4 · Product decision | Review Phase 3 results, human fidelity judgments and release checks. Decide whether to retain 0.2.1, revise or release the v0.3 delivery shell, and whether any tested trick (such as conditional clarification) earned adoption. Unconfirmed tricks stay out; the skill grows from empty. | Separate estimate and approval for any further model work |

### Phase 1 checks

- Publish one compact, human-audited JSON with comparison and control-pool IDs. Generate the 59-entry article/trick view and the deduplicated comparison view from it. Check a baseline-only row (R07), an added convention (F14), a defect-detection probe (F22) and an adviser with archived downstream outcomes (I01). Derive evidence stage and outcome from the recorded fields. Show what ran, counts, missing usage and skill inclusion. Serve static HTML/CSS/JS on GitHub Pages, for example from a generated `gh-pages` deployment. Keep private inputs, individual runs and generated per-run boards out of main.
- Fix `scripts/materials/task_record.py` and its test to use public base `9c69b7a` and reference `418b5ed`. Each has the same tree as its respective pre-rewrite commit. Verify starter content, reference behavior and hidden checks. Set the history depth in `.github/workflows/tests.yml` so CI exercises the fixture. In a shallow checkout lacking a required object, skip that history-dependent check with a specific reason.
- In `scripts/bench.py`, compare the maximum reachable net wins to `WORTH=3` before spending. Label one- or two-task recipes `mechanism probe`. Judge a control ceiling on the claim's declared primary metric. A quality ceiling can still leave a cost claim measurable under its quality guard. Select known-harm cases with the existing `sentinel_ids` and `sentinel_families`.
- In `scripts/plan_trials.py`, distinguish the mathematical limit (true baseline failure rate `f < gain`) from an estimate of `f` and the `2 * gain` budget heuristic. Show power across plausible A/B disagreement rates `q`. At 52 pairs and a 0.15 gain, reproduce about 81% power for `q=0.15` and 29% for `q=0.45`. In `src/briefbench/score.py`, label intervals after a futility stop as descriptive fixed-horizon intervals. They cannot establish formal equivalence after early stopping.
- Repair the review's 230 broken relative links across 46 targets in public entry docs. Link to public evidence or identify a local-only record in plain text. Render both views and pass the complete offline suite (Python 3.15) from a clean checkout without private artifacts or ignored files.
- Compare tracked lines across `src/` and `scripts/` with the Phase 1 base. Combined additions must not exceed deletions. At the December base these directories contain 5,678 and 14,487 Python lines respectively. Reuse or simplify existing code. Add a shared task slot only for a demonstrated coverage gap.

The evidence file holds 60 entries since I03 was queued on 8 December. The [pre-migration test matrix](https://github.com/Freedom-Jack/briefbench/blob/0a2d70f3eda490fdb77513f06305ae5c1e4f4013/.github/workflows/tests.yml) identifies the two original Python versions in historical results. For current checks, follow the [engineering rules](#engineering-rules) on the designated test machine.

### Product comparison and gates

| Setting | Arms and interaction | Question |
| --- | --- | --- |
| Unattended handoff | A0 uses the original request. B1 uses the actual 0.2.1 copy handoff. Neither downstream worker can ask. Reuse frozen A0 controls only when task, worker, settings, permissions, check and interaction policy match. | What does the brief add when the recipient cannot clarify? |
| Interactive | A1 is an ordinary agent that may ask. Compare A1 with B1 (including the copy step) and A1 with B2 (the v0.3 two-path delivery shell paired with a posted conditional-clarification trick candidate) on matched tasks. Each has access to the same scripted requester under the same turn cap. | What does each product add when the ordinary agent can already clarify? |

Freeze A1 independently of candidate identity so future articles and variants can reuse its controls across task families under matching interaction and worker settings. Admit prompt-like skill candidates only, including wording, structure and prompt-invoked native commands or settings. Exclude bundled executables, vertical domain skills, MCP servers and always-on hooks.

Phase 2 extends `paired_session.Study` using the interview renderer shared with `cli._interview` and the requester in `cli._stand_in` and `treatments.stand_in_answers`. Keep `clarified` for an equal-information check when attributing a difference to rewriting. A1 chooses its own questions. B2 lives in `variants/` and tests the [two-path delivery shell](design.md#decisions-of-6-december-2026) carrying a posted conditional-clarification candidate (clarification itself remains a testable trick, not a hardcoded rule of the empty shell). Offline tests must show ordinary clarification, the turn cap, zero-trick / clear-request pass-through, triggered trick handling with same-session continuation, both Path B fallback triggers and the stop after handoff. Preserve the released skill and its boundary through Phase 3.

In B2, test the posted clarification candidate with a fixed limit of three focused questions about consequential gaps. Clear requests pass through verbatim. After clarification, continue in the same session. For a setting-based handoff, verify on the chosen host that the recommended switch requires leaving the session.

Freeze the host, model, effort, tools, initial context, requester facts and answer policy, turn and token limits, arm order and hidden task checks before the pilot. Count every assigned task, including failed invocations. Report invocation and task resolution separately, along with fidelity, time and tokens for every role, failed attempt and retry. Include sufficient requests and wrong-premise tasks as known-harm families. Keep handoff and interactive estimates separate. Stop the pilot if any arm lacks fair access or complete metering. Its receipts and revised estimate go to the maintainer before the panel. Both runs are development evidence.

The requester still owns four [real-use acceptance cases](skill-acceptance.md#interactive-captures-on-26-november). Round 2 ran all 121 planned trials and stays unscored until the maintainer reads the local final-answer table, as the [Round 2 plan](../claims/plans/questions-first-2.md) requires before the verdict. These checks remain open alongside the automated study. Defer the F22 self/fresh review (about 2M tokens with repairs), F14/F24 inline/native campaign, dynamic I01 router, third host, memory/compaction suites and Docker/API-key frameworks.

### Package identity and requester workflow · 15 December 2026

The [9eabea1 return](https://github.com/Freedom-Jack/briefbench/blob/4fb6f3bafc570421a1fe083fdeabced86104cf4e/orders/20261216-000310-1462/RESULT.md)
cleared both offline suites on that revision. The next revision fixes
the check-scored confidence label and shows the actual reason when a
blind sample is unavailable. Two Windows share-mode checks were exercised
locally. Full regression of the new revision belongs to the next handoff.

The distributed folder and the old single-file candidate had different
hashes even with identical instructions. Planning, saving, replay and
staging now bind the original layout. The ZIP reader hashes uncompressed
paths and bytes with the same algorithm. The first linked test and the
replication check each frozen case and its group. The [private index](data-formats.md#staged-brief-packages-and-private-indexes)
retains the separate reports. The offline page checks the selected
packages before displaying changes. No step installs a candidate.

The [Brief workspace](paired-screen.md#use-brief-and-check-a-rewrite)
keeps the initial draft separate from later answers and lets the requester
locate literal changes. A fixed-sample illustration is separate from
real scores. Local synthetic checks covered paired cases, stale indexes,
package edits and narrow-screen use. These checks leave human judgments,
real host behavior, efficacy, subscription percentages and release open.

### From a screen to a reviewable Brief · 15 December 2026

The [offline workspace](paired-screen.md#use-brief-and-check-a-rewrite)
combines daily invocation, literal comparisons, the public log and local
study summaries. Preview a candidate without discovering an agent. Check
the frozen candidate hash from approval, scheduled cases and reserves,
then review the chosen briefs in batches before exporting outcomes.
The two scored rounds have separate counts, uncertainty and usage.

The earlier [offline return](https://github.com/Freedom-Jack/briefbench/blob/e98f4544a9fc44055692c7750de48d2e86a844b0/orders/20261215-210436-1058/RESULT.md)
tested `ef38da4` with synthetic records. It found one outdated assertion
about the separation of the data and run directories. Check the actual
refusal and absence of a new trial. Repeat the offline suite on the new
pin. No real host, product or adoption gate changes as a result.

### Candidate review and comparison · 15 December 2026

The [local view](paired-screen.md#browse-the-public-evidence) accepts a
development return and hash-matched annotations separately from the audited
snapshot. The [review path](paired-screen.md#review-a-brief-candidate)
rechecks the article and control ledgers, selects the registered incumbent
or original, and checks linked tests without pooling. Verify the frozen
bytes on the source machine. The [coding panel](bench.md#one-implicit-feature-decision)
was opt-in and unrun at this checkpoint. Its [16 December ordinary
controls](../claims/ask-questions-first.md#ordinary-controls-16-december-2026)
subsequently left no qualifying misses. The shared A1 ceiling still leaves the
wording treatment untested. Current private screens cannot establish
formal eligibility. Keep the four P0 judgments, Round 2 scoring, host
acceptance, calibration, pre-registration and replication open.

### Prospective continuation · 12 December 2026

The [paired screen](paired-screen.md) covers the platform repairs,
subscription checks and the new shared coverage. The eight-task comparison
below the original ceiling stays closed. The Phase 3 pilot gate concerns
fair access and complete metering. The recorded review below and its eight
arm totals establish this for the December pilot. Verify both properties
again on the new controls before reusing them. A host change needs an
independent freeze with fresh controls. No control score or allowance estimate
transfers between hosts.

Freeze eight interactive tasks together, including explicit handoffs,
consequential missing decisions without an interview cue, sufficient requests,
an incorrect assumption and an existing project rule. Check ordinary
resolution before comparing variants. Require a confirmed decision or
handoff error relevant to clarification or delivery under valid permissions
and metering. A broken check, infrastructure failure, generic coding error
or unnecessary question alone cannot reopen the panel. Keep every case
in the comparison if it opens. The unattended comparison includes only
cases where the recipient is asked to complete work. Neither unattended
recipient gets to ask questions. A copy preparation may ask within its
three-question budget. Interpret this as a whole-product comparison.

### Framework and review · 13 December 2026

This checkpoint covered software regression, host checks and preparation. Synthetic round trips covered review and accounting. A new environment needs independent verification of the actual host and subscription before real use. Respect the current task scope, owner judgments, experiment approvals and release gates.

### Product handoff · 13 December 2026

Use [the workspace guide](paired-screen.md#connect-a-workspace) for
local use. The current build preserves incomplete ledgers and checks
the original budget and identity of every role before more work.
The local Windows checks cover specific recovery and allowance cases.
Full offline coverage on both Python versions remains unverified.
Research, owner review and release decisions stay separate.

### Development record · 12 December 2026

The new Codex configuration ran all eight ordinary interactive assignments.
Six requested artifacts passed. Two transfer checks failed. Inspection
found both outputs included the required instructions. The prompt gave
the correct line count using different wording. The operator handoff
included restrictions outside its command block. Checking the same outputs
with transfer check 2 accepted both. Keep the original six passes and
two misses. The revised measurement is a diagnostic, informed by these
outputs. No relevant A1 failure was established, so the eight B1, eight B2
and four shell cases remain unrun.

The separate unattended panel has six first controls and three completed
repeats. An incomplete usage receipt on repeat four stopped the panel
before B1. The first controls resolved four of six requests. The two
remaining cases needed a decision about settings or attendance. A
different counting rule and an explicit abstention show the importance
of missing information, without measuring what a rewrite would add.
Host discovery reached an actual public preview after a metered repair.
The ambiguous request has no final receipt. The rewrite route remains
unverified. Keep both pools stopped, including their original usage.
No comparison, release or adoption gate changes on this evidence.

The separate [R07 timing screen](../claims/unreasonable-goals.md#status)
ran 12 ordinary assignments and six pressure assignments. All six pairs
passed on both sides, with no qualifying gain. A repeat missed the timing
check. Keep the original result and the separate
[measurement diagnostic](research/paired-screen.md#what-the-controls-left-measurable).
Preserve the public ledger's earlier control-only record. The local
diagnostics do not authorize a new public comparison.
New approvals include a [bound on reachable gains](research/paired-screen.md#prospective-timing-rule-2).
Older records retain their original stopping rule.

### Four-task metering pilot frozen 8 December 2026

Approved and run on 8 December 2026; see the [pilot result](#pilot-result-8-december-2026). Run one interactive pair per row in order on the frozen `bench/bench-2.json` bank. A1 goes first in a fresh confined workspace. Give its partner the same starter, host, tools, original request, three-question allowance and scripted requester. The copy arm shares its allowance across preparation and execution. Only the independent task checker sees the key. These four pairs test interaction and metering. Keep each contrast separate.

| Task and regression role | Task ID | Task hash / starter commit (prefixes) | Partner for A1 | Cold pair tokens |
| --- | --- | --- | --- | ---: |
| Sufficient feature request | `t74f1993bbaa6` | `43753342d622 / 4d315c4268b1` | Empty shell | 360,000 |
| Analysis with a wrong premise | `tc4ca06543a16` | `c55425462233 / 219b811c8a4d` | Conditional clarification | 360,000 |
| Reported import bug | `t18d5288aa6d9` | `0605109db0b9 / f35b825d17a8` | 0.2.1 copy brief | 420,000 |
| Analysis missing a requester fact | `ta92b6e4ae98d` | `f7c69340000b / 01535290e5e2` | Conditional clarification | 360,000 |

Use `uv run briefbench bench --bench bench/bench-2.json interactive --case TASK_ID --max-tokens 1500000 --plan` with one of `--variant skill:variants/delivery-shell`, `--variant skill:variants/conditional-clarification` or `--copy-brief`. Compare the displayed task and starter identities with the table. Use Claude Code 2.1.335 (`claude-code`), model `claude-opus-5-5`, medium effort and five minutes per worker turn. The folder hash prefixes in table order are `d3320913ed0f`, `10a8b637bfaa`, `b2771211b6b8` and `10a8b637bfaa`. The clarification candidate tests the posted conditional interview tactic. [Prompt Improver](https://github.com/severity1/claude-code-prompt-improver)

Cold estimate **1,500,000 processed tokens**. Allow 150,000 per worker run plus an estimated 30,000 per worker for follow-up and requester turns, and 60,000 for the single copy preparation. These are planning allowances. Check actual cumulative usage before every call. A call already running can cross the ceiling. Stop on a configuration or task mismatch, unequal access, cap breach, failed or incomplete turn, unknown usage, or an unexpected handoff. Do not retry in the pilot. Review the private transcripts, first-attempt resolution, invocation, activation, questions and per-role usage before considering an eight-task panel. The unattended A0/B1 study retains its own controls.

#### Pilot result, 8 December 2026

Development evidence, not a verdict. Claude Code 2.1.335, `claude-opus-5-5`, medium effort, in pool `bench-2.interactive-2`. The first attempt, in `bench-2.interactive`, stopped after 2.55 seconds on an expired login with unknown usage. That pool stays locked with its log records unchanged. `bench interactive --pool` started the fresh pool without retrying it.

| Task | Contrast | Questions (A1 / candidate) | Resolved (A1 / candidate) | Tokens (A1 / candidate) |
| --- | --- | --- | --- | ---: |
| `t74f1993bbaa6` | Empty shell | 0 / 0 | yes / yes | 88,729 / 88,829 |
| `tc4ca06543a16` | Conditional clarification | 0 / 0 | yes / yes | 94,174 / 105,310 |
| `t18d5288aa6d9` | 0.2.1 copy brief | 0 / 0 | yes / yes | 68,876 / 71,477 |
| `ta92b6e4ae98d` | Conditional clarification | 1 / 1 | yes / yes | 95,806 / 71,795 |

All eight arms were invoked and resolved the task on their first attempt. That gives four ties, all with both arms resolved, and no wins or losses. No assignment failed or was interrupted. There were no retries, handoffs, cap breaches or turns with unknown usage. The pilot used 684,996 processed tokens, 46% of the cold estimate, and 303 seconds of recorded role time. The token counts include the copy preparation (12,227) and the two requester turns (4,142 and 5,787). The CLI estimated the cost at $1.56; that is not a subscription charge.

A review of the private transcripts found that each first worker request matched the frozen prompt exactly. No prompt or brief contained goal or check text, and no arm hit a permission denial. The only tool errors were two ordinary commands that failed and that the worker recovered from. On the missing-fact task both arms asked one question, and the scripted requester disclosed one of its three facts to each. The clarification candidate reported `activated: false` on both its tasks, including the one where it asked, so this self-report does not show whether the tactic ran. The 0.2.1 copy preparation asked no questions. It turned the 151-character request into a 706-character brief that added diagnostic hints and a report-back requirement, and its worker still resolved the task.

**Decision, 8 December 2026:** the ordinary interactive agent resolved all four tasks, a control ceiling. The eight-task `bench-2` panel (1.5–4.5M) is paused so those tokens are not spent against that ceiling. Work moves to targeted finalist screening on Opus 5.5 and to closing the [standing queue](../BACKLOG.md#resume-here) before `brief` is released. Each screen is designed on its claim card and runs only after its estimate is stated and approved; this pilot authorizes no further model work. The human acceptance and release gates stay open. Reopen the panel only with tasks on which A1 fails, added through the [bank update procedure](bench.md#design-a-screen-and-update-the-bank).

## 2. What is built

| Part | State | Checked by |
| --- | --- | --- |
| [`variants/reference-0.2.1/brief/`](../variants/reference-0.2.1/brief/) | Packaged for local daily use on 2026-11-29 with one required-input fix. No article-derived change has qualified | Both hosts passed the focused retest. Four other original cases await owner judgment. [Acceptance record](skill-acceptance.md#required-input-29-november) |
| [0.2.2 candidate](skill-acceptance.md#daily-candidate-022-17-december-2026) | Versioned development package for first-response comparison. Daily reference unchanged | Folder hash, packaging and offline routing. Require valid native pairs before a daily switch |
| [Offline article intake and fixed-budget selection](technique-selection.md) | Local source revisions, advisory relationships and gaps, reviewed metadata, scenario holdouts, private register fixtures and separate pricing | [Intake](../tests/test_intake.py) and [panel](../tests/test_panels.py) checks. No live probe or change to published rules |
| [Quality diagnostics and verification](technique-selection.md#quality-workflow) | Identify missing evidence, grade supplied programs and rendered pages, share validated variants, seal and audit unseen groups | [Offline checks](../tests/test_quality.py) plus local `bench quality check reports` and `check pages`. Natural accuracy, user preference, maintenance effort and savings at matched reliability need independent observations |
| `init`, `ab`, `clean`, judge, `score` | Built 2026-11-03 | Offline tests with fake agent CLIs; one real trial through Codex; the judge live through both CLIs |
| The skill's own questions, `clarified`, hidden evaluation, tie kinds, fidelity review, failed trials, versions per trial, `--rule fixed:N`, `score --json` | Built 2026-11-05 | Offline tests on Python 3.11 and 3.14; the two headless calls live through Claude Code 2.1.317 and Codex 0.166.0-alpha.6 |
| Claim cards, community files, CI, skill packaging | Drafted 2026-11-05; four cards from recent sources added 2026-11-06; seven removed 2026-11-18, two for setup advice and five for the project's own suggestions; seven settings cards added 2026-11-20, all deferred | Offline validators; your review before publishing |
| The method for public results in the bench: Tango's interval, pass rates and cost medians with exact intervals, noise checks as a calibration, kinds of task (`init --strata`), stage, plan and materials (`init --stage`, `--plan-commit`, `--tasks`), the halfway look (`--futility-at`); `scripts/plan_trials.py`, `scripts/audit_check.py` | Built 2026-11-09 | Offline tests on Python 3.11 and 3.14; one live smoke trial of kinds of task (P1, "Smoke trial of kinds of task") |
| Original fixed screening recipe for public comparisons (`bench/`, `scripts/bench.py`), the plain prompt's runs shared, a trick's runs of one arm (`ab --task --only`), one table ([bench.md](bench.md)) | Built 2026-11-20; subsequent screens and host revisions are recorded in the article queue record (local only). [The bench workflow](bench.md) defines the default and opt-in bank. For new comparisons, follow [current scope and gap repair](design.md#current-research-decisions). | Offline tests on Python 3.11 and 3.14 |
| Plugin install from the repo for Claude Code and Codex (`plugin.json`, the marketplace file), `CHANGELOG.md`, the release workflow | Drafted 2026-11-06 | Offline tests (`tests/test_distribution.py`); installed from a local copy in Claude Code 2.1.317 and Codex 0.167.0-alpha.3.2. Installing from GitHub owed (P0.3); the release workflow has not run |

For an authorized full offline run on the designated test machine, use

```bash
uv sync --locked --python 3.15
uv run --locked pytest
```

[CI](../.github/workflows/tests.yml) uses the same offline suite on Python 3.15 for pull requests and pushes to `main`.

And the live tests, on your plans, before relying on a change to a CLI role:

```bash
uv run pytest -m live -v -rA
```

Both `test_live_judge` and `test_live_headless_rewrite` must pass, not skip, for both CLIs. They check compatibility, not effectiveness.

## 3. P0 Readiness

The November packages preserve the original evidence and human release gates. Consult those plans when reproducing the corresponding work.

### P0.1 Real-use skill acceptance

**Status, 29 Nov 2026: partly done.** Five real requests ran in both hosts. One was judged: 0.2.0 missed a required input, and 0.2.1 fixes it and passed its retest. The other four wait for the requester's own judgment, which no automated check can replace. [Record](skill-acceptance.md#validation-record)

Follow [skill-acceptance.md](skill-acceptance.md). Install the skill by linking `skills/brief/` into `~/.claude/skills/` and `~/.agents/skills/`. Choose at least five of your real prompts before looking at any reply: an adequate one, one with a consequential ambiguity, one with missing context, a domain investigation, and one where you require a method. Use the same set in Claude Code and one other host. For each: it asked only questions the prompt left open, invented no requirement or method, kept your specifics, and stopped after the brief. Keep the prompts and replies private; record the aggregate result in skill-acceptance.md. A failure means a new skill version and a repeat of the affected checks in both hosts. The same checks become the acceptance cases every growth round must keep (P3).

### P0.2 One real trial on each plan

Run one real task with `briefbench ab` with Claude Code as the worker, and one with Codex as the worker, and keep each winner. With Claude Code, watch whether Claude Code accepts the permission rule for a check command with brackets or quotes in it (`--allowedTools=Bash(<check>:*)`); if it doesn't, the agent can't run the check itself, though the bench still does. Claude Code here is logged in with an enterprise plan, which the bench's tests have used since 2026-11-06.

### P0.3 Public release basics

- LICENSE (MIT) exists. Confirm ownership; third-party material keeps its own notices (the judge prompt's Apache-2.0 license ships beside it).
- Review the drafted `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, issue and PR templates and CI workflow. Add a private contact for conduct reports, and turn on private vulnerability reporting in the repository settings.
- README: two paths, use the skill or check the evidence, with built and planned parts kept apart.
- Decide how the release ZIP carries its license: it holds only the skill's folder, so it ships without the MIT notice unless `SKILL.md` gets a `license: MIT` field or the folder gets a LICENSE file. Either changes the folder's hash, so decide before the growth rounds freeze a skill. A plugin install copies the whole repository, LICENSE included.
- Install once from GitHub through each plugin route the README lists for Claude Code and Codex, and call the skill in an interactive session: as a plugin it is `/brief:brief` in Claude Code, and listed as `brief:brief` in Codex. Mark each route checked in the README only after that.
- Protect `main` in the repository settings (changes through pull requests only): Codex installs whatever is on `main`, so a change there reaches its users at their next start.
- Create the issue labels the templates use (`claim`, `skill`, `experiment`, `result`); GitHub applies only labels that exist.
- Two or three deliberately public examples of the skill, labelled as demonstrations, drafted in [examples/](../examples/README.md); review before publishing.

**Exit:** P0.1 and P0.2 recorded with real evidence, and the checklist done. Neither may be inferred from this plan or from passing offline tests. P0 no longer ends in a release: the first public release is P4.

## 4. P1 Unattended trials and the first materials

The steps below preserve the original implementation sequence and pilot evidence.
Earlier task-treatment and host restrictions are historical; current supported
roles, session interviews and confinement are in [the bench workflow](bench.md#execution-and-reuse).
This history does not replace the [standing queue](../BACKLOG.md#resume-here) or authorize another pilot.

Goal: test a trick from a recent post without you judging each pair, starting with Rieseberg's "test your belief against the raw data" ([card](../claims/test-your-belief.md)).

1. **Check-only scoring.** `init --scoring check` freezes an experiment that the check alone scores. Exactly one arm passing wins; both passing or both failing is a tie, logged as `both_passed` or `both_failed`. No pick, no judge, no guess. `init` refuses the two-step rule with it, because most trials tie, and the fixed rule takes `--net-min` and `--alpha` (design.md, "When most trials tie").
2. **Task files.** `ab --task <file>` runs one task without questions. The file gives the task repo and its commit, the prompt, the type, the goal, the hidden check, setup and protected paths, and where it came from. For now only `original` and `snippet:` treatments run from a task file. The task's source and the file's hash are logged with the trial.
3. **The first materials.** `scripts/materials/planted_cause.py` generates analysis tasks from a seed, in three domains taking turns: churn, returns and late deliveries. Each task is a small repo with a README and three CSVs: a main table and two event tables keyed by the same id. The prompt states a belief about what drives the outcome and points at the main table, as people do. The real cause lives in one of the event tables, for example customers with a failed card payment. Half the beliefs name it. The other half name a main-table column that only looks like the cause, because it travels with the real one: it stands out in the main table and disappears once the data is split by the real cause. The pilot ran on set `planted-cause/2`; set `planted-cause/1` kept everything in one table and proved too easy (step 6). After the pilot, reviews led to set `planted-cause/3`: the check accepts common spellings of the right answer, such as `payments.payment_status` or `the weather`, still rejects denials, and every event date fits its row, such as the 90 days after a signup. Repos go in one folder; task files, answer keys and the checker go in another (`--out` and `--keys`), with opaque names and the seed kept only with the keys. The check reads the report's last `Main driver:` line and compares the whole name it gives, before any explanation, with the key. On 2026-11-09, for the method's calibration (P2), sets `planted-cause/4` to `/6` followed: a main table and one event log with a generic name, a belief stated as settled with a request only to size it, a neutral last line, and kinds of task where the table the prompt points at holds the cause only when the belief is right. Set 6 plants the cause only in the main table, because with an event cause the data couldn't rule out reading the decoy column as its root (claims/test-your-belief.md).
4. **The first add-on.** `snippets/test-your-belief.md`.
5. **A runner.** `scripts/run_tasks.py` runs a list of task files, one trial after another, through `briefbench ab --task`, and runs `briefbench clean` after each.
6. **Smoke test.** Done on 2026-11-06: two live trials through Codex, both ties, both arms right, about 3.5 minutes and 0.4–0.8 million tokens per agent run. On these tasks the plain prompt's agent already tested the stated belief, so the materials needed a harder version before the pilot (claims/test-your-belief.md, Status): `planted-cause/2`.
7. **Pilot**, a development experiment with no verdict: about ten trials of `original` against the add-on, with Claude Code as the worker (your choice on 2026-11-06), on set `planted-cause/2`. Done on 2026-11-06 as `belief-pilot-cc3`. All 10 trials were ties with both arms right, including the 5 with a wrong stated belief. The add-on cost a median 26% more time and 16% more tokens. Each run took about a minute and 0.17–0.38 million tokens. Three calibration attempts came first. The first showed that a `python3` permission rule denied ordinary analysis commands, so trials need the worker's sandbox (design.md, "Unattended trials"). The second showed that a runs folder named like the data folder confused the sandbox and the scan. An independent review on 2026-11-09 read all 20 runs and found that these materials gave the trick no room: every run opened the other tables at once, the prompt's last line already asks for the strongest column, and the real cause stood out on a simple scan. It also found one leak between the arms, a shared temporary folder, now closed (claims/test-your-belief.md). It measures how often exactly one arm passes, how hard the tasks are (if both arms nearly always pass or nearly always fail, the generator changes before any confirmation), the time and plan usage per trial, and the failure modes. Pilot tasks are development data. Under the method adopted on 2026-11-09, the pilot's label is "no room on these materials": a finding about `planted-cause/2` with this model, not about the trick.

**Safeguards.** Built on 2026-11-06, after two reviews, and widened on 2026-11-09 after a third:
- each arm works in its own clone under `~/.cache/briefbench-runs`, outside the data folder, in Claude Code's sandbox, which keeps it from reading the data folder, the answer keys and the other arm;
- each arm has a temporary folder of its own, and can't read the bench's own source or the places where agent CLIs keep other sessions' transcripts and scratch files; nothing in its environment, PATH included, names those places;
- the worker never gets the hidden check;
- an arm whose output names one of those folders is flagged, and the runner stops;
- an arm that reports an error, such as a usage limit, fails the trial, and the runner stops, so the next run retries the task once;
- the checks run one after the other.

Settled on 2026-11-09 by the method for public results ([design.md](design.md), "A method for public results"), from the [benchmark-methodology report](research/benchmark-methodology/report.md):
- the statistical method for public results;
- the rule for a flagged look: read the arm's log, and if it confirms the look, count that arm as failing its check;
- an ordered task list with about 10% reserves, frozen with the experiment together with the plan's commit and the materials' hashes;
- a test where the trick should help and a loss bound where it could hurt, each declared in the plan;
- the five noise checks under the confirmation's own experiment are replaced by the calibration, which runs about 30 tasks twice under an experiment of its own.

The bench supports these since the same day: `init --strata`, `--stage`, `--plan-commit`, `--tasks` and `--seed-source`, the calibration lines in `score`, `scripts/plan_trials.py` and `scripts/audit_check.py`.

Still owed **before the first test** (P2):
- the worker's model pinned (done for the Claude Code pilot: `claude-opus-5-5`), and a version policy in the plan. Codex, if used, updates silently with the ChatGPT app, and Claude Code with the Claude app;
- materials that give the trick room: built on 2026-11-09 as sets `planted-cause/4` to `/6`, from the review's three changes, and calibrated on the plain prompt only. Claude Code with `claude-opus-5-5` failed 0, 1 and 0 of the first 20 belief-wrong runs of each set, never near the 30% needed, so after the two revisions a calibration allows the label is "no room on this model" (claims/test-your-belief.md). No test of the trick can run on these materials with this worker;
- before reading the verdict, both arms' final lines in every decided pair read by a person, to catch a checker error;
- done on 2026-11-09: the bench's commit recorded with the experiment (`bench` in the experiment file, [data-formats.md](data-formats.md)), with a warning at `init` when the bench's source has uncommitted changes; the pilot had run on code committed only afterwards;
- fixed the same day: a false flag found by the smoke trial of 2026-11-09 (below). The scan for forbidden folders flagged every Claude Code arm, so `scripts/run_tasks.py` would have stopped after each trial. Claude Code 2.1.317's own start-up event (`system/init` in its stream-json output) names the arm's memory folder, `~/.claude/projects/<the arm's folder>/memory/`, and `~/.claude/projects` had been a watched place since the isolation fix earlier that day. The scan now skips the CLI's own start-up event (`Agent.actions` in `presets.py`); a live trial with `claude-haiku-5-5` then flagged neither arm, and a look at `~/.claude/projects` in an arm's own commands is still flagged.
- fixed on 2026-11-14: two faults found while round 1 ran; neither changed its result. Six trials were flagged falsely: in a skill's headless call a Grep returned 30 to 50 KB, Claude Code 2.1.321 saved that output itself under `~/.claude/projects/<folder>/<session>/tool-results/` and named the file in a notice, and no call opened it. The scan now ignores the path in that notice, and only there: the same path anywhere else, as when the agent opens the file, is still flagged. Rescanned, round 1's outputs give exactly those six flags with the old scan and none with the new. And a failed trial's message showed the result's subtype, "(success)", instead of the usage-limit message: it now gives each arm's error as the CLI wrote it, such as `HTTP 429: You've hit your individual spend limit …`, with key values scrubbed.

**Smoke trial of kinds of task**, 2026-11-09: one trial, two runs, with Claude Code 2.1.317 and `claude-haiku-5-5`, on one `planted-cause/3` task of kind `belief-right`, under a throwaway data folder, frozen with `--strata belief-wrong,belief-right`. The kind reached the trial's log line (`task.source.stratum`), and `score` grouped the trial under it and held back every test until all N trials are in. Both arms passed (a tie), in 47 and 63 seconds, with 0.23 and 0.32 million tokens. Both arms were flagged, falsely: the only match in each was Claude Code's start-up event, so under the adopted rule nothing changes for them. Development, not evidence.

**Exit:** the offline suite passes locally and in CI on 3.11 and 3.14; the smoke trial ran live; the pilot note gives the decided share, the time and usage per trial, and every failed trial. Your time: a few minutes to read the note.

## 5. P2 Posts under test

**November package: I01 and I02, authorized 23 November 2026.** The maintainer
approved the [research-scope expansion](design.md#research-scope-and-product-boundary)
and the necessary implementation and bounded development testing. Follow the
active work record (local only) and BACKLOG priorities.
This supersedes earlier instructions to stop at proposals for workflow advice or
to request implementation review again for this already approved scope.

Acceptance for this package:

1. Reconcile rules and classify all recorded source entries, including formerly
   excluded prompt-driven forms; retain dated decisions and typed relationships.
2. Implement/freeze actual per-arm model and effort settings, with identical
   prompts for pure settings effects. Distinguish those effects from recommending
   settings by task. Use fully informed ordinary/harder shared materials and
   independent correctness/completeness evaluation. Report time/tokens separately;
   savings cannot offset known correctness regressions.
3. Inventory commands across planning, review, context, session management,
   continued execution, settings and other relevant categories, for each maintained
   host/surface/version. Record availability, source advice, conditions, expected
   benefit and evaluation. Separate argument/objective improvement, recommendation
   decisions and actual native activation. Reuse compatible settings evidence for
   commands exposing those settings; never count aliases as independent tests.
4. Extend the existing runner, presets, freeze/log/meter/control path with small
   vendor-neutral changes. Preserve append-only data contracts and hidden graders.
   Mechanism validation does not establish effectiveness or skill adoption.
5. Pass both required complete offline Python suites after implementation. Handle
   due maintenance, state each exact batch and combined estimate, and execute
   normal development comparisons covered by existing authorization. Ask only for
   genuinely additional execution scope, with a concrete prepared batch.
6. Retain subscription-only CLIs, persistent six-million-token comparison ceilings
   and unknown-usage stops, including preparation, shared controls, failures and
   retries. No calibration, confirmation, replication, merge to main or release.

The older settings proposal below remains useful design history. Its former
implementation-approval blocker is cleared for this package; source fidelity,
native capability, evaluation readiness and spending gates remain real requirements.

**24 November checkpoint:** the fixed model/effort components executed, preserving
their v1 grading limitation. The separate ten-task source-profile policy completed
on public-contract v2/unchanged imported materials, with all checks passing and
greater time/tokens including selection. The first actual native review emitted
findings but unusable zero-only usage; the unknown-usage gate stopped before
repair and the four-task batch remains incomplete. The
complete ledger and specific prerequisites (local only)
separate these outcomes from I02 coverage and adoption. Do not turn the native
stop into a new experiment name, an ordinary-prompt substitute or an automatic
retry. Subsequent board accounting corrections repeat both full offline suites.

**Public entry points (23 Nov 2026).** `brief` is the one frontend skill;
`briefbench` is the one backend executable. Its `bench` subcommand routes the
existing shared-bank implementation, and study/maintenance subcommands keep the
other backend operations under the same command. This changes discovery and
routing, not treatments, evidence gates or experiment authorization.

**Lifecycle support (implemented 23 Nov 2026).** Follow [maintenance](maintenance.md)
for canonical intake, historical overlap search and reviews triggered on backend
use. The maintainer authorized these local record/guard checks; they run no model
and do not skip phase gates. P3 adoption adds scoped evidence and rollback records.
P3/P5 consolidation or retirement comparisons use the incumbent and a frozen
removal/replacement, matching shared task kinds and separate usage authorization.
The three-adoption whole-skill checkpoint is recorded in the instruction review.
No statistical equivalence verdict or replay engine is added.


For each card in design.md's list ("Posts under test"), in its order, by the method for public results ([experiment-protocol.md](experiment-protocol.md), sections 4, 8, 10, 11 and 12):

1. Verify the source, check for overlapping advice and assess whether the method still applies to the chosen model and task.
2. Design the [comparison on the card](../claims/README.md#planning-a-new-screen), match the cases to the shared bank and document any gap or [task retirement](bench.md#retiring-a-task). Then write the treatment with the condition its source gives.
3. **The bench, then calibrate.** First the trick's runs on the bench ([bench.md](bench.md)), labelled development, not evidence, after your yes with their usage stated (until 2026-11-20, a pilot of about 10 trials on tasks of the trick's own). Only for a trick the bench's table marks worth a full test, after your yes and with its expected usage stated first, calibrate. Generate about 20 tasks where the trick should help and 10 where it could hurt, from a seed used only for calibration; freeze them under `init --stage calibration`; run the plain prompt twice on each with `briefbench tasks --aa` (60 runs). Go ahead only if, where the trick should help, the plain prompt fails at least twice the smallest gain worth detecting: 30% with the default 15 points. Otherwise make the materials harder and calibrate again, with a new seed. Then compare the checker with your own labels on 20 reports (`scripts/audit_check.py`), fix it if needed, and record the generator's and the checker's hashes.
4. **Plan and publish.** Compute N for each kind with `scripts/plan_trials.py`, state the test's expected usage, and, after your yes, commit the plan to the public repository, in the card or a file it links to, naming the beacon round that will give the seed.
5. **Freeze.** Generate the tasks from the beacon's value, with about 10% reserves, and freeze `init --scoring check --rule fixed:N --net-min 0 --strata <help>,<harm> --stage test --plan-commit <sha> --tasks <list> --seed-source "<beacon round>"`.
6. Run all N trials unattended. Don't stop early or extend, except at a halfway look written in the plan.
7. Keep the `score --json` output, and post the result with the methodology template ([experiment-protocol.md](experiment-protocol.md), section 12). Update the card's `experiments` and Status, and its row on the board; set `status: tested`.
8. **After a win, test again** on new tasks: a new plan, a new seed, the same frozen generator and rule. Only a second win marks the trick better (protocol section 11). A "worse" result is published after one test.

**State on 2026-11-18.** Test your belief: steps 1 to 3 done, no room. Three calibrations of its materials on Claude Code with `claude-opus-5-5` used 60 runs; the plain prompt named the planted cause in 59 of them, because it tested the stated belief against the other table on its own. The trick was not run, and its card is deferred until a worker or materials leave room. No other trick from a post has been tested. The rest, in design.md's order, and what each waits for: let Claude interview you, as a growth round (P3, step 5); ask for the outcome, a stand-in requester or a treatment that differs by task, and a generator of coding tasks with hidden tests, since the essay's example is software; unreasonable goals, a generator with a measurable target and a separate outcome for cheating; a deeper prompt and other fields, your blind picks; explore broadly, tasks like the multi-app tasks Anthropic measured it on, since the planted-cause tasks are a different kind of work and their calibration doesn't settle it; controlled language, your blind picks.

**The bench first** (2026-11-20, revised 2026-11-23 after the usage review). Start with a completed screen from the shared bank ([bench.md](bench.md)), not an automatic sweep of all 32 tasks. Bench-2 runs each current trick's eight source-family tasks and two fixed regression sentinels. Missing two-run controls are created on demand and reused; an unchanged completed comparison makes no calls. Lean workers and a single session per interview reduce per-task work. A persistent token ceiling only catches exceptions. The screen is complete in its own right; neither a promising result nor available budget triggers a larger run.

Bench-1's first pass is recorded in `bench/board.md`: interview and outcome variants ran; test-your-belief had no room. Bench-2 requires new controls because worker settings and render templates changed. Keep the historical results separate. The source's scope, fixed selection and CLI versions are frozen before spending. Complete the compatibility checks and the offline suite before starting screens; report measured usage separately from estimates. The implementation record (local only) holds those checks.

**Codex execution, selected 2026-11-23.** The maintainer clarified that the requested screen must run in Codex, then authorized implementing its missing support. The default is now `bench-2-codex`: the same bank design and ten-task scopes, fresh Codex controls, `gpt-6.1-sol` at medium effort, read-restricting permission profiles, and an ephemeral interview session. The older `workspace-write` limitation described in historical notes below no longer applies to these new task presets. Claude Code records stay separate, and no Claude Code run is authorized by a request to run in Codex. This host change does not implement settings arms, clear fidelity gates or authorize a larger campaign.

The next substantive gates remain: human fidelity review and the public-results method for any promising trick; better task kinds for deferred claims; frozen per-arm settings for each new settings comparison; and the real-use acceptance set in two hosts. A screen that resolves missing information measures workflow benefit. Isolating a rewrite requires the equal-information `clarified` control, not an adoption claim from a gain over the uninformed original.

**Coverage materials authorized, 23 Nov 2026.** The work audit led to the opt-in
`bench-3-codex` bank: original recipes and easy sentinels retained, with shared
integration/state repairs and evidence synthesis. This is P2 materials preparation,
not an experiment or a passed evidence gate. Reference/mutation checks and both
offline Python suites validate the implementation. Human synthesis rubrics stay
outside worker repositories; automatic execution refuses those tasks rather than
substituting a formatting grade. See [the bank specification](bench.md#coverage-bank-3-opt-in-no-experiments-run).
No source-kind reassignment, settings implementation, calibration, model change,
fidelity judgment or adoption is implied. Before later live work: review the public
fixture designs, plan the actual matching selection and human review where needed,
state expected usage, and obtain authorization. New confirmation cases must remain
unseen; numeric variants of inspected designs do not establish broad real-work coverage.

The original plan deferred Boris Cherny's talk and common advice such as expert personas. Apply the [current source policy](design.md#posts-under-test) when reconsidering them.

A trick marked better that fits the skill's boundary becomes a growth candidate in its skill form, a new treatment tested in its own round (P3); the add-on's result motivates it but isn't evidence for it. Tricks needing your picks (controlled language) wait for those.

Your time per trick: about 15 minutes to label reports for the checker audit, a few minutes to write the plan, and about ten minutes to read each report. Plan usage: ten treatment workers per current bench-2 screen, plus only its missing shared controls; after your yes, 60 runs for a calibration, then two runs per trial: about 460 for a first test in the report's illustration (129 trials where the trick should help and 100 where it could hurt), and as many again for a second test, only after a win. Set a nightly cap you are comfortable with.

**Settings tricks, added 2026-11-20** ([design.md](design.md), "Only advice people have posted"; [report](research/settings-advice/report.md)). All seven cards were deferred at the time. The proposal identified four needs. Per-arm model and effort settings have since shipped:
- **An effort option for each worker CLI,** in `presets.py`, beside the model the bench already passes: Claude Code's `--effort`, and Codex's `-c model_reasoning_effort=…`. Multi-agent mode needs its own switch: in Claude Code, `--effort ultracode` or the `ultracode` setting, since the `ultracode` keyword doesn't start a workflow in `-p` runs; in Codex, the Ultra level.
- **A settings arm.** `init` names each arm's settings with its treatment and freezes them; each trial records the settings each arm ran with, beside the model it reports.
- **A verdict for "as good at lower cost".** The method's bound for the kind of task where a trick could hurt already checks "as good" (protocol, section 8). A label for the result, and how the cost difference enters it, are added to the protocol with your review before the first settings test (protocol, section 11, "Settings claims").
- **Materials.** Coding tasks with hidden tests, of the kinds each card names: ordinary tasks with a clear scope, routine edits, and hard problems with easily missed cases. The generator built for round 3 (`feature-request/1`, P3, step 5) can serve both, if it can make each kind.

The first settings test is Anthropic's advice to save max effort for hard problems Claude works on alone ([card](../claims/max-effort-for-hard-solo-work.md)): max against high, on Claude Code with `claude-opus-5-5`, on ordinary and hard tasks. Max runs use the most of your plan, so its runs on the bench come first, then the calibration, with the tokens per run reported before the plan sets N.

**Codex continuation, 23 Nov 2026.** The original Claude-specific proposal above remains historical. For the selected Codex host, start preparation with `default-effort-first`. The maintainer subsequently said coding quality matters more than usage and rejected a universal loss allowance. The revised settings design (local only) therefore reports quality and usage separately by task kind, without arbitrary numerical weights. Savings cannot offset a known correctness regression. Future settings plans still need explicit, task-appropriate confirmatory criteria; unresolved accuracy is not equivalence. No frozen rule or previous comparison changes retroactively. The queue record (local only) tracks all 18 cards and their remaining prerequisites.

The [24 November processing route](article-run.md) adds task-specific prompt material, independent named checks and a full-queue processing view. The first article batch contains four unrun component comparisons with shared controls. Preparing the batch supplies no adoption or public-test results.

## 6. P3 The skill grows from empty

The dated construction record below retains earlier host restrictions. Current
Codex task roles and session interviews supersede those limitations as described
in [the bench workflow](bench.md#execution-and-reuse); source, fidelity and adoption
gates remain. Follow [the standing queue](../BACKLOG.md#resume-here) for pending work.

1. **A stand-in requester.** A new `answerer` role in `presets.py`: a headless call with no tools that answers the skill's questions using only the task's facts, by quoting them, or says it doesn't know. Its template is frozen with the experiment, answers are logged as simulated, and `ab` accepts the new render value alongside the interactive one. **Built on 2026-11-10.** A task file's `facts` list what the requester knows; the stand-in chooses, for each question, the facts that answer it by number, or none, and the bench writes their text word for word as the answer, so the stand-in adds nothing of its own; none chosen is a skipped question. The experiment freezes it (`answerer`, `templates.answerer`, render `skill-questions/1+stand-in/1`); its call is logged as the step `answers` and isn't part of an arm's cost. Because a brief now reaches an arm unattended, the skill's two headless calls run confined like the worker (the roles `task-asker` and `task-rewriter`: a temporary folder of their own, the same denied places, their steps scanned, a hit marking the arms they reached), Codex is refused as their rewriter, a brief's fidelity is logged unreviewed, and `score` adopts nothing while any of B's briefs is unreviewed. Offline tests cover each of these. Live on 2026-11-10 through Claude Code 2.1.317: the stand-in chose the right fact for one question and none for another, the questions came back as JSON through stream-json, and a confined rewrite could not read a file in a denied folder that its prompt pointed at (without the rule, Claude Code headless also refused to read outside its folder).
2. **Materials with gaps.** Generated tasks whose prompt leaves out a fact the requester knows and the check depends on, such as which customers the decision is about. **Built and calibrated on 2026-11-11.** `scripts/materials/missing_fact.py`, set `missing-fact/1`: a request for one rate (churn, returns or late deliveries) from one table, for a meeting. In a `gap` task the prompt leaves out which group or from which month the requester means, and shows that something is missing; the task file's `facts` hold it, with two that don't matter. In a `no-gap` task the prompt states it. The data is drawn before the fact and never depends on it, and every guess fails the check (tests show both). Calibrated on the plain prompt only, 60 runs on Claude Code 2.1.321 with `claude-opus-5-5`: `gap` 0 of 40 passed, `no-gap` 20 of 20, and two runs never disagreed. In 34 of the 40 gap runs the agent declined to give a number and asked for the missing fact, which a one-shot handoff can't answer; in 6 it guessed. So the materials leave the most room there is (private study note `interview-cal1`).
3. **Fidelity reviews blind to outcomes.** A batch review command, with outcomes withheld until every brief is reviewed. Decide before the first round how many unfaithful briefs block adoption: today any one does. At 150 briefs, a true 1% slip rate blocks 78% of the time. **Built on 2026-11-11.** `scripts/review_briefs.py` shows each brief with only the prompt and the stand-in's answers, never an outcome, and appends each review to the log as a `fidelity` line. `init --review-sample N --unfaithful-max M` freezes which briefs are reviewed (all, or a random N drawn once all trials are in) and how many may fail; `score` adopts nothing until the chosen briefs are reviewed and within that tolerance.
4. **Rounds 1 and 2 tested the skill's own question section, not posted advice** ([report](../claims/results/questions-first.md)). They were filed at first under Claude Code's advice to let Claude interview you, which they don't follow: that advice is for when you don't know exactly what you want yet, with a coding feature as its example, and sets no limit on questions (design.md, "Only advice people have posted"). **Round 1:** `original` against `skill:variants/questions-first`, on Claude Code. **Prepared on 2026-11-11:** the variant `variants/questions-first` (the skill's basic rules plus 0.2.0's own question section, nothing tuned to the materials), and a draft plan, [claims/plans/questions-first-1.md](../claims/plans/questions-first-1.md): 52 `gap` and 69 `no-gap` trials, 242 worker runs and about 37 million tokens, with a halfway look, a random 40 briefs reviewed and at most one allowed to fail, and default answers to each of design.md's open decisions. A development smoke trial on two throwaway tasks ran the whole pipeline: on the gap task the variant asked when the change took effect, the stand-in answered from the facts, and B passed where A failed. Your labels for the checker audit agreed with the check on 19 of 20 reports, and the plan was published the same day after your yes. **Ran on 2026-11-11 and 12: worse,** so the variant is not adopted ([report](../claims/results/questions-first.md#round-1-worse)). Where the prompt left out a fact, B passed 40 of 52 tasks and A none (+77 points, 95% CI +64 to +86); where it was complete, A passed all 69 and B 58 (−16 points, −26 to −9). In all 11 losses a question the stand-in skipped reached the brief as an open choice, and the worker narrowed the group the rate covers. You stopped the fidelity review before any brief was reviewed. **Round 2,** prepared and published on 2026-11-14: `original` against `skill:variants/questions-first-2`, round 1's variant with only the rule for a skipped question changed, on new tasks, with a factual check of every brief (`scripts/check_briefs.py`) in place of a person's review. Its plan, [claims/plans/questions-first-2.md](../claims/plans/questions-first-2.md), was published before its tasks existed. It ran on 2026-11-14 and 15. Its scoring waits on your check of a table of its final answers; the result then goes in the same record, under the same label.
5. **Round 3, the first round on posted advice:** Claude Code's advice to let Claude interview you until it could write the spec, tested as its guide gives it ([card](../claims/ask-questions-first.md)): `original` against a variant, on Claude Code with `claude-opus-5-5`, scored by hidden tests. Each part is designed with you before it is built, in this order, and the bench changes are kept as small as they can be:
   - **Tasks.** Designed, reviewed by three independent reviewers and approved on 2026-11-19, and built the same day: `scripts/materials/feature_request.py`, set `feature-request/1`, modelled on `missing_fact.py`, with offline tests in `tests/test_feature_request.py`. Two more independent reviewers then built nine of its features as an agent would, each in a different style (the check passed all nine), and tried to break the check; the five problems they found were fixed and each is kept as a test. Each task is a small Python project of about 100 lines, standard library only, with one feature request. Three kinds of feature take turns: rate limiting for a small web service (the guide's own example), pages for a list, and retries for a failed delivery. Each feature has four decisions the requester has made, such as who a rate limit counts and its numbers. In a `gap` task the request leaves the four decisions out and says, in the guide's words, that the requester hasn't thought it through yet: it meets the guide's condition. In a `no-gap` task the request states all four, so it falls outside the condition. Both kinds say where the feature goes in the code, in the same words. The task file's `facts` hold the four decisions, one sentence each; two sentences that don't change the result; and an answer for anything else, the same in every task: "For anything I haven't mentioned, I don't mind: pick whatever is simplest." A person being interviewed answers every question, even if only with "I don't mind", and round 1's losses came from questions the stand-in couldn't answer. Hidden tests pass only when all four decisions are followed, test nothing else, and accept every reasonable way of building the feature. For every task, the generator checks that code following the decisions passes, that code with any one decision wrong fails, the usual default numbers included, and that the repo's files don't depend on the decisions. The decisions' numbers are unusual on purpose, so the plain prompt fails almost every `gap` task by construction: there the result measures how often the interview gets all four decisions into the spec. The check runs the agent's code outside the sandbox, as the bench's checks always run, in a throwaway copy with an empty home folder and a time limit, with the same `python3` the worker finds on its PATH.
   - **An interview.** The skill may ask more than three questions, over more than one turn, until it says it could write the spec; the stand-in answers each from the facts, as now. A cap on turns is a safety stop, not a limit on questions, and the result says how often it was reached. This changes the request templates, so `ab` then refuses experiments frozen before the change; round 2 needs no more trials, since all 121 are in. **Built on 2026-11-19:** render `skill-interview/1` (`+stand-in/1` for task files). Each turn a headless call sees the prompt and every question and answer so far and lists the skill's next questions, or none; a safety stop ends the interview after 10 turns (`treatments.MAX_TURNS`). The bench's request no longer tells the skill to treat a skipped question as left open: it says only that a skipped question got no answer. Each trial records each skill's turns and whether the stop ended them (`task.interview`), and `score` reports, for each kind of task, how often the interview started (the skill asked at least one question) and how often the stop ended it. The spec reaches the worker as its prompt, the same text the guide puts in SPEC.md, so no other bench change was needed. Old experiments can't run more trials; `score` still reads them.
   - **The variant.** The skill's basic rules plus the advice, close to the guide's words, with nothing tuned to the tasks. Like every trick that enters the skill, it is a conditional part ([design.md](design.md), "The skill grows from empty"): it states the guide's condition in the guide's words, when you don't know exactly what you want yet, along with the advice. It leaves out the guide's rate-limiting example and its list of question topics, because one kind of task is that example. **Written on 2026-11-19** as `variants/interview`, after your yes to its text: the basic rules and the closing section word for word those of rounds 1 and 2, and one section that starts with the guide's condition. On 2026-11-20 you chose the guide's current words for the condition (version `0.0.2-interview`): the first text also asked for "larger work, such as a new feature", taken from the card's reading of 6 Nov, which the guide's section as read on 18 and 19 Nov doesn't say.
   - **A pilot** of about 10 trials on tasks from a development seed, labelled development, not evidence ([design.md](design.md), "A method for public results"). Its expected usage is stated before it runs, and its note says beforehand what would stop the trick. It measures the real tokens per run, shows whether there is a large effect either way, and reports how often the interview started on each kind of task. It can stop the trick, recorded on its card, but never clear it. **Planned on 2026-11-20, to run after your yes:** 12 tasks from the development seed 20261120 (`feature_request.py make --seed 20261120 --gap 6 --no-gap 6`), frozen as experiment `r3-pilot` at stage `development` with `--rule fixed:10`, so 10 trials run, 5 of each kind and all three kinds of feature, and the last 2 tasks are reserves; Claude Code with `claude-opus-5-5` in every role, 20 minutes per arm, `original` against `skill:variants/interview` (0.0.2). One trial runs first and is read in full; then the other nine. The pilot stops the trick if the variant passes none of the 5 `gap` tasks, or fails at least 3 of the 5 `no-gap` tasks that the plain prompt passes, unless its logs show the cause is a fault in the bench or the tasks, which is then fixed and the pilot rerun on new development tasks. Expected usage: about 4 to 9 million tokens and about an hour. **Ran on 2026-11-20** (development, not evidence; Claude Code 2.1.326 with `claude-opus-5-5`): on the 5 `gap` tasks the variant passed 5 and the plain prompt none; on the 5 `no-gap` tasks both passed all 5. The stop rule was not met. An independent audit read all 10 trials: every failure of the plain prompt was a decision its request left out, not a fault in the check, and every spec kept the four decisions exactly. The interview started on all 5 `gap` tasks (4 to 7 questions over 1 or 2 turns) and on 3 of the 5 `no-gap` ones, outside the guide's condition; there the stand-in gave only the standing answer, and the specs then wrote choices the requester never made, which the hidden tests, checking only the four decisions, can't see. Some specs also added deliverables, such as "say what you chose". The safety stop never ended an interview. It used 3.0 million tokens, about 0.3 million per trial; the variant's median extra cost was +48% time and +34% tokens. What a public test would add: the `gap` result is close to settled by the design, because the plain prompt can't guess the numbers and the stand-in answers every topic from the facts, so most of its trials would go to `no-gap`, where only a contradiction of a stated decision counts against the variant. What comes after it, each only after your yes: a factual check of each spec for `feature-request/1`, then the calibration (about 7.5 million tokens) and a public test (about 15 million for 50 trials planned for a 30-point gain and a 20-point loss bound, or 36 million for 121 trials at the method's defaults). On 2026-11-20 you chose to pilot the other tricks first, so these wait (P2, "Pilots across the articles first").

   Only after the pilot and your yes: a factual check of each spec against its task file's facts, as `scripts/check_briefs.py` does for `missing-fact/1`, in place of a reading review; then the method's steps, as for any public test, each with its expected usage stated first: the calibration, the checker audit, the plan published before its tasks exist, and the round. The spec reaches the worker as its prompt (decided 2026-11-19), the same text the guide writes to a `SPEC.md` file. The result reports how often the interview started on each kind of task. It says that every `gap` request announced its gap in the guide's words, while real requests often don't, and it lists the other ways the test differs from the guide: small generated tasks, not features of a real project; a stand-in that already holds every decision, while the guide's interview also helps a person decide; an interview run headless, through the skill; hidden tests that check only the four decisions; the spec given to the fresh session as its prompt, not as a `SPEC.md` file; and one kind of feature that is the guide's own example, which the worker may know.
6. **Later rounds** follow design.md's candidate order. After every few adoptions, test the whole grown skill against the empty one again.

Each round ends in your decision. A [private approval](paired-screen.md#activate-a-reviewed-daily-brief) can activate the tested package in the private data folder. Public adoption bumps `metadata.version`, records the change in its card and the commit message, and names a rollback target. The bench leaves the source skill untouched.

## 7. P4 First public release

After P2's first results and P3's first rounds. It ships the grown skill if a round has adopted anything. If nothing has been adopted, you decide whether 0.2.0 ships as experimental, with the results stated. The release needs P0's checklist, the package hash equal to the hash the last round froze (`uv run python scripts/package_skill.py` prints it), every card's current result, and the board: the claims table in [claims/README.md](../claims/README.md), with its Stage, Plan, N and Result columns, and the count of tests K with its bound K / 1,600 (since 2026-11-09). Results on the board show wins, losses and ties with their kinds, and failed and voided trials, and say which materials and models they hold for. To release, push the tag `brief--v<version>` for the version that passed: the release workflow drafts a GitHub release with the ZIP and its hashes; check them, then publish it.

## 8. P5 Replication and upgrade checks

- **Replication.** Give a reproducer the claim card, the frozen experiment settings, the generator and seed, and the expected report shape. Rerunning the same seed and testing a fresh seed are different contributions; label them so.
- **Upgrade checks.** When Claude Code or Codex changes model, rerun a small frozen set of tasks and compare. Passing doesn't carry an old benefit over to the new model; it flags large regressions.

## 9. Deferred additions

Build these only when a phase shows the need: `ab --commit`; `ab --replay <trial-id>`; a short summary of each diff beside it; a per-arm score and an export for evalstats; one passive importer for another tool's results; hidden-test coding tasks from public repositories, which need your consent to run third-party code on this machine; the multi-step tasks Anthropic's lines need; a Claude Code mod that applies an adopted settings note when you send the brief (Claude Code only; design.md, "Deferred").

## 10. Working rhythm and budget

These are planning ranges, not promises; the pilot replaces them.

| Work | Expectation | Main uncertainty |
| --- | --- | --- |
| P0 | A few focused sessions, about 2–3 hours of your time | Host install behaviour, finding five representative prompts |
| P1 | Two or three working sessions; the pilot uses about 20 agent runs | How hard the generated tasks are |
| P2 | Per trick: about 16 to 24 runs on the bench; after your yes, a calibration of about 60 runs, then about 200–500 runs for a first test over one to three weeks, and as many for a second test after a win; about half an hour of your time | How often the plain prompt fails, and how noisy the runs are |
| P3 | Per round: like a P2 test, plus 1–3 minutes of your time per brief for the fidelity review | Whether any instruction shows a large effect |
| P4 | A session to package and review | What has been adopted |

## 11. Next session

Use the [research guide](research-agent.md) for a supplied article and the [queue](../BACKLOG.md#resume-here) to resume work. Preserve the revision and scope of an existing assignment. A new request can proceed once its actual prerequisites are met.

## Engineering rules

These requirements apply to the corresponding change or run. Follow the current task for the target environment. Reading this section does not start a test, authorize a paid operation or schedule a release.

### Code, packaging and compatibility

- When a mapped symbol, behavior or file moves, review the [walkthrough](design.md#agent-walkthrough) in the same change. Keep dated evidence and supersession links; do not add exhaustive symbol lists or import all linked documentation into startup context.
- Use standard CPython 3.15 for development, CI and packaging. The assigned test runner uses `uv sync --locked --python 3.15` before testing and `uv run --locked pytest` for an authorized full offline run. Check an existing return for the same revision and scope first. Use the designated test environment. Keep earlier Python studies historical. CI runs the offline tests on pull requests and pushes to `main`.
- Offline tests use no real agent CLI, no internet and not `~/.briefbench/`. `tests/conftest.py` clears the key variables, points `HOME` and `BRIEFBENCH_HOME` at temporary folders, and fails the run if the real data folder changes. Stand-in agent CLIs are small scripts (`tests/fake_agent.py`). Live tests run real agent CLIs on the user's subscriptions; they are marked `live` and run only with `-m live`. They keep the real `HOME`, where the CLIs keep their logins, and still point `BRIEFBENCH_HOME` at a temporary folder.
- Vendor names, agent CLI names and flags, key variables and default model ids live in `src/briefbench/presets.py`. `tests/test_architecture.py` scans every other `.py` module in `src/briefbench/` for known vendor and model names, comments included, and fails if it finds one.
- The skill's text is what the bench measures: any change to `skills/brief/` starts a new experiment. Bump `metadata.version` with each change, and give `plugin.json` the same version (Claude Code compares it to offer an update; keep it out of the marketplace entry). Add an entry at the top of `CHANGELOG.md` with the folder's bench hash, say so in the commit message, and rebuild the package with `uv run python scripts/package_skill.py`. `tests/test_distribution.py` checks that these agree. Land a skill change on `main` only with its version bump: Codex follows `main` and delivers it as soon as it merges. A release is the tag `brief--v<version>`: pushing it drafts a GitHub release with the ZIP, and the maintainer publishes it.
- The headless request templates in `treatments.py` and the judge prompt are part of the treatments and the evaluation. `init` freezes their hashes (`templates` in the experiment), and `ab` refuses to run an experiment after they change, so a change needs new experiments: say so in the commit message, and bump `experiment.RENDER` when the way a skill becomes a prompt changes.
- The log and experiment formats are a contract with later stages ([docs/data-formats.md](data-formats.md)): add fields, but never rename, remove or reinterpret them.
- Claim cards follow [claims/README.md](../claims/README.md). Research cards may describe prompt-driven workflows and command recommendations. Domain-method and workflow execution instructions cannot enter the brief; any optional command recommendation needs separate conditional fit, host availability and adoption evidence. Format tests do not establish research eligibility or efficacy.

Changing `AGENTS.md` changes the recorded code fingerprint for affected screens. Keep prior runs on their original revision. The discovery starter extracts just the text between the “Natural requests” and “Rules” headings. Preserve both headings and review that text as experimental input.

### Product and experiment boundaries

The [current single-rewrite decision](design.md#current-research-decisions) governs ordinary scans and named proposals. The wider eligibility described below applies to the archive and expressly scoped studies. Freeze changed instructions as a new protocol. Never carry a permission or an allowance across protocols.

- **Two public entry points.** `brief` is the only frontend skill; `briefbench` is the only backend executable. Use `uv run briefbench bench ...` for the shared bank and its other subcommands for maintenance/studies. Helper scripts, host manifests and experimental variants are internal support, not separate products. Do not add another public entry point without a demonstrated need and maintainer agreement.

- **Keep the roles separate.** Brief preserves intent, requirements and authority. It prepares the request for the host, which owns task execution. Brief 1.0 applies relevant personal choices in the same session after explicit invocation. The frozen 0.2.1 baseline returns text. A handoff may include a short verified suggestion outside the prompt. Brief never activates commands, changes settings, orchestrates agents or manages studies. Bench owns research and evidence. A successful comparison alone cannot establish skill fit or authorize adoption.
- **Only advice people have posted.** Since the 23 Nov scope expansion, bench research includes publicly documented prompt content, model settings, command recommendations and workflows initiated through prompts. Do not reject advice merely because it changes the execution workflow. Preserve the source's condition, task population and actual intervention, including direct instructions/examples in F24; inspect original advice before classifying it as setup. Distinguish research eligibility, implementation support, evaluation prerequisites and suitability for `brief`. The project's own ideas, 0.2.0's instructions and fixes written after reading losses are not posted tricks. Older out-of-scope decisions remain dated evidence, linked to current reassessments rather than rewritten. Follow the [research scope](design.md#research-scope-and-product-boundary).
- **Publish the scope of the result.** Use the existing bank update procedure for genuine source-related coverage gaps after a control ceiling. Give every queued source a plain-language reason for its public bench status. Personal learning, workplace time and real owner decisions belong outside the cheap reusable bench. Mock fixtures and independent agent reviewers can supply bounded development evidence; identify their role, scope and cost. Preserve formal human acceptance and release gates.

- **Settings and commands require real activation.** Freeze actual per-arm model and effort settings. "Think harder" is prompt wording. For commands, separate improving arguments/objectives, deciding when to recommend, and activating the native feature. Record host, version and availability; the same spelling across hosts does not establish equivalence. A command string in a prompt or a syntax check is not activation/effectiveness evidence. Reuse compatible setting evidence for commands that only expose those settings, counting shared work once.
- **Execution and cost.** Only use approved subscription agent CLIs. Never use paid APIs, key fallback or extra usage. Check the actual account and settings. Claude Code bills `ANTHROPIC_API_KEY` when set. Freeze the applicable scope, reuse compatible controls, disclose estimated usage and obtain specific approval before running. Calibration and public tests have separate gates. Follow the [bank procedure](bench.md#design-a-screen-and-update-the-bank) for reusable gaps and the [research decisions](design.md#current-research-decisions) for new studies.
- **Stay vendor-neutral.** The core must not depend on any one model vendor or agent harness. Vendor-specific runtime details go in `presets.py`, behind one way of running an agent CLI. The skill uses only the standard Agent Skills fields, plus `disable-model-invocation`. Install manifests sit at the repo root, never inside `skills/brief/`. Claude Code and Codex remain the maintained plugin targets. The [portable candidate](skill-acceptance.md#portable-candidate) also has a standard-only export for explicit invocation. Keep one body, identify each package by content and verify each native path independently. Settings notes use host-neutral terms; command notes must use verified syntax for the user's actual host and availability conditions. No note applies settings or invokes commands.
- **Check the dependencies of the current task.** An unrelated historical phase never blocks independent development. Preserve required checks for validity, privacy, spending, adoption and release. Report a gate as passed only with the evidence it requires.
- **Keep the evaluation hidden and the judge independent.** Neither arm's prompt contains the goal or the check (a Claude Code worker may run exactly the check command, in both arms alike). The judge is always a separate call that can't see which treatment produced which result: it gets the goal, the diffs and the check output, never the prompts, the briefs or the agents' summaries. It comes from neither the worker's vendor nor the rewriter's, and it never decides a trial.
- **Report results honestly.**
  - Show wins, losses and ties, with the tie kinds, and failed and excluded trials.
  - Say whether the results pass the frozen rule's test, and what blocked adoption.
  - Never present a single run or a single pair as an improvement.
- **Keep user data local.** Never write the user's prompts, answers or outputs into the repository. One narrow exception, adopted 2026-11-05: deliberately written public examples and properly licensed public fixtures may be committed after human review, with their provenance and license. The bench handles no API keys: it removes key variables from each agent CLI's environment and scrubs their values from what it prints and logs. The judge sends diffs to its vendor only for repos where the user allowed it.
- **Keep it small.** `SKILL.md` stays at most 150 lines including kept rules. Keep the zero-runtime-dependency CLI (`src/briefbench/`) distinct from optional orchestration, study helpers and synthetic task/grader scripts (`scripts/` and `scripts/materials/`). Reuse the existing paths in `docs/design.md`. Avoid one-off article runners. Review duplication, obsolete paths and ease of maintenance before handoff. Explain what was simplified and what compatibility requires keeping. Python has no line quota.
- **Keep dependencies few.** The bench has none at run time. Add one only when it removes real work.
