# Processing the full article queue

The [screening log](../bench/campaign.md) groups recommendations and maintainer proposals by source. It reports the measured result against an ordinary request, other comparisons where relevant, and whether a behavior already exists or was added to the skill. The local campaign report retains the study records and cost accounting.

The 26 November approval for the 59-entry development queue has expired. The dated estimates below describe the original batches. Estimate before spending and retain all control, metering and reviewer checks. Future sources and public-release decisions follow the project’s usual approval rules. [Current outcomes and prerequisites](../bench/campaign.md)

The public table marks control-only runs, missing outcome measurements and different interventions explicitly. After a control ceiling, check the source for an observable failure and compare it with the existing bank. If the bank misses a credible, reusable case, freeze it before running anything. Use independent agent reviewers for bounded artifact judgments, label them, and retain their receipts. A source that measures a person’s learning, project decisions or elapsed workplace time belongs outside this bench. The human protocols below remain available for a separate study. `bench campaign --write` builds the public findings from reviewed records. `bench campaign --estimates` estimates the original studies against the local store.

## Prepare and inspect

Run from the source checkout. All of the following commands use zero subscription workers. On a new installation, prepare the two named prerequisite banks first so the same accounting task can be reused. Already-frozen material is checked in place.

```sh
uv run briefbench maintenance
uv run briefbench bench --bench bench/settings-1-codex.json make
uv run briefbench bench --bench bench/settings-policy-1-codex.json make
uv run briefbench bench --bench bench/article-3-codex.json make
uv run briefbench bench campaign --estimates
uv run briefbench bench --bench bench/article-3-codex.json run supply-relevant-context --plan
```

On 24 November 2026 both full offline test suites passed 656 tests, on Python 3.11 and 3.14. The four estimate-only commands succeeded against the final private bank. The checkpoint helper was exercised without a model using the installed Codex 0.171.0-alpha.13.2 worker permission profile. The worker submitted its file and received acknowledgement with Git metadata read-only. This checks access and ordering only.

A fresh installation can assign a different task-file hash because its private paths differ. The starter commit, content and selected source excerpts still have to match the recipe. A missing historical Git object requires the full repository history. The two local drafts used during preparation have no worker results. The final recipe has its own name after separating the scoring dimensions and replacing a Git commit requirement with an observed file handoff compatible with the worker permissions.

## December development comparisons

The [case results and two offline replay commands](../bench/2026-12-02-follow-up.md) cover simulated requesters, blind code review, model and effort settings, and historical forecasts. `uv run briefbench bench development-study --help` lists five protocols. For example, `uv run briefbench bench development-study feature-spec --plan` prints the estimate and its protocol. The four completed one-off runners for feature specification, interactive effort, retail detail and settings advice remain at `e3cf887` with their original code dependencies. Their plan previews remain here. Only code handoff still has a runner in this checkout. Every new execution needs separate approval.

The public evidence index retains each original source in `runtime_archive`. To inspect one without running it, use `git show e3cf88750328cdbff5776148bc70381c5b0ee0d7:scripts/feature_spec_screen.py` or substitute the path below at the same revision. SHA-256 covers the original Git blob contents.

| Plan | Frozen runtime | Original path | SHA-256 |
| --- | --- | --- | --- |
| settings-advice | Codex CLI gpt-6.1-sol medium with an archived Claude Code lookup | `scripts/advice_followed_replay.py` | `04763b9bf61e135908ab6a2fcf31e4cef02171faea808d424cde0d0932622f00` |
| feature-spec | Codex CLI gpt-6.1-sol medium | `scripts/feature_spec_screen.py` | `dde7bde52899b7aad555ecee46a070af240987c5ddbf1299c34f966e97f8fe64` |
| interactive-effort | Claude Code claude-opus-5-5 medium and low, three turns | `scripts/interactive_effort_screen.py` | `4f8898644b56414fa261f61c0ccfb7d46a3bca013ec85ed3dda06f02868351be` |
| retail-detail | Codex CLI gpt-6.1-sol medium | `scripts/retail_detail_screen.py` | `07042b3b172439406c7a11732b72f8977629fc57282f18e648b40a7ebf33af75` |

## Add, estimate, run, resume and report a comparison

For advice that might enter the prompt rewriter, record the source's condition and what the rewriter could know from the request and its available context before work starts. Mark any inferred condition. Include a close comparison from the same task family where the condition is absent, such as the same feature with its decisions already supplied. Record whether the bench assigned the trick or the rewriter selected it. For an interview, report starts inside and outside the condition, which missing decisions the answers supplied, and whether the brief preserved the requested work. Grade the downstream result separately. An assigned prompt or a control-only stop leaves selection unmeasured. [Worked example](../claims/ask-questions-first.md#when-the-interview-started)

The F08 test-first comparison illustrates the ordinary coding workflow. On the maintainer’s saved controls its run and resume commands now return the reviewed stopping decision (local only). The offline rehearsal at the end of this section exercises a partial run through completion.

1. Find the existing source ID and any equivalent suggestion in the
   [queue](../BACKLOG.md#resume-here). Follow the
   [screen design procedure](bench.md#design-a-screen-and-update-the-bank).
   The [F08 card](../claims/write-check-first.md) specifies the intervention,
   the observable error, the control and the independent check. Register the
   reviewed treatment and task kinds in the recipe's trick list, as in the
   [regression registry](../bench/article-regressions-tricks.json). Its two
   comparisons share one [bank and worker configuration](../bench/article-regressions-1-codex.json).
2. Prepare the materials and preview the comparison. Each batch in
   the campaign configuration (local only) gets one
   estimate that counts its overlapping controls once. Add a new campaign
   recipe to the intended batch before using its combined estimate. For a
   standalone comparison, use its own `run TRICK --plan` estimate.

   ```sh
   uv run briefbench bench --bench bench/article-regressions-1-codex.json make
   uv run briefbench bench --bench bench/article-regressions-1-codex.json run write-check-first --plan
   uv run briefbench bench campaign --estimates
   ```

3. After approval of the displayed scope and estimate, run the named
   comparison. To take a checkpoint after one task, use the command below.
   Two plain workers can run on one task. The plan on the next line reads
   their saved receipts. Repeat the same run without `--limit 1` to do the
   remaining approved work.

   ```sh
   uv run briefbench bench --bench bench/article-regressions-1-codex.json run write-check-first --yes --limit 1
   uv run briefbench bench --bench bench/article-regressions-1-codex.json run write-check-first --plan
   uv run briefbench bench --bench bench/article-regressions-1-codex.json run write-check-first --yes
   ```

   Keep the default no-room, unknown-usage and spending stops. A frozen
   worker or material mismatch requires review before combining results.
   The recipe checks cumulative usage between tasks. An in-flight task can
   exceed the ceiling. An exhausted ceiling or unmetered attempt ends the
   approved work on that comparison. Inspect any failed attempt before a retry.
4. Write the bank board from the saved runs. Review its outcomes, including
   ties, failures and exclusions, and check the prescribed worker actions
   before recording a result. Update the claim card, queue and
   [audited public evidence](../bench/public-evidence.json) with the aggregate
   costs and source attribution, then regenerate the screening log.

   ```sh
   uv run briefbench bench --bench bench/article-regressions-1-codex.json board --write
   uv run briefbench bench campaign --write
   ```

To rehearse the lifecycle from a source checkout, run this test. It adds a
second comparison to a saved pool, resumes a partial run and writes a Markdown
board inside a temporary checkout. Both the workers and the materials are
stand-ins.

```sh
uv run pytest -q tests/test_bench_script.py::test_article_workflow_through_public_cli
```

Run `uv run pytest -q tests/test_bench_script.py` for the additional checks on
exact control compatibility, claim-specific headroom and persistent spending
and unknown-usage stops.

On 26 November, the full offline suite passed **804 tests on Python 3.11 and 804 on Python 3.14**, with the 10 live-only tests deselected in each run. The public-command rehearsal above verified adding another comparison to a saved control pool, estimating missing work, resuming without duplicate calls and reporting both comparisons. The frozen report-contract checks also stopped all three live placements at their separate ceilings. Recorded outcomes and usage (local only)

## First development batch

| Source | Runner ID | Tasks | Maximum new workers when run in this order |
| --- | --- | ---: | ---: |
| F23, supplying relevant code | `supply-relevant-context` | 6 | 12 plain + 6 treatment |
| F24, inline output example | `inline-project-example` | 4 | 4 treatment |
| F05, structuring supplied delegation details | `delegation-brief` | 4 | 4 treatment |
| F01/F13, offering runnable verification | `worker-verification` | 4 | 4 treatment |

A cold batch has 30 worker executions at most before retries. The estimate is 4.5 million processed tokens at 150,000 per execution. The four screens run serially, with Codex gpt-6.1-sol at medium effort, five minutes per worker, and the existing six-million-token ceiling per comparison. Successful shared controls count once across the batch. Early ceilings on the relevant check can cut actual use. Actual execution, including failures, is metered. Refresh the estimate on resumption. Treat an unknown-usage stop as a blocker for affected comparisons, including any that depend on those controls.

Run each named screen with `uv run briefbench bench --bench bench/article-3-codex.json run RUNNER-ID --yes` after authorization. Inspect the development board, private checker components, any flagged worker action and failed or excluded attempts. For the verification study, distinguish the availability of the sample check from a worker actually invoking it. The latter needs the action log. Refresh both tables with the two commands below, then update the claim cards and the by-article summary with the observed scope.

```sh
uv run briefbench bench --bench bench/article-3-codex.json board --write
uv run briefbench bench campaign --write
```

The first batch ran on 24 November. The outcomes and usage ledger (local only) records two completed treatments, two control-ceiling stops and a duplicate. Consult [Resume here](../BACKLOG.md#resume-here) for the current authorization and `uv run briefbench bench campaign --estimates` for local planning estimates. The 24 November preparation record (local only) preserves the prerequisites identified before the later comparisons.

The F08/F21 controls and treatments use the same frozen Git environment (local only).
Keep that profile in the recipe when running or resuming this pool.

For B03, use the Claude Code effort preflight (local only)
to verify `medium` and `high` on the selected subscription profile. Check
for inherited overrides and caps before interpreting worker results.

The later report-contract batch (local only) placed API notes and direct publishing rules on the same four tasks. Both reached their respective control ceilings. Results (local only)

The native Claude Code rehearsal (local only)
verifies guide discovery and equal rule bytes on those tasks before inference.
`uv run briefbench bench --bench bench/article-native-guide-1-claude.json run native-project-rule --plan`
estimates that separate hosted comparison (local only).
It uses fresh inline controls and checks guide placement and submitted text
before model inference. All eight inline controls were verified and the publishing ceiling stopped the native treatment. Hosted receipts (local only)

`uv run briefbench bench run separate-planning-session --plan` shows the
separate [F16 paired screen](../claims/separate-planning-session.md#status).
It uses the matching planning control for each fresh execution and counts
planning once. Its results and recorded usage appear in the default bench board.

`uv run briefbench bench --bench bench/bench-3-codex.json run stage-test-and-commit --plan`
shows the separate [F20 staged screen](../claims/stage-test-and-commit.md#prepared-development-screen).
It reuses the saved `integration-state/2` tasks from
`bench/settings-policy-1-codex.json` and the reporting-bank routine case.
The [prospective grading correction](../claims/stage-test-and-commit.md#status)
records the preflight on public final interfaces. The
estimate counts the full-plan controls and allowed repair turns. F20 uses
the integration task board (local only) for results and usage.

`uv run briefbench bench --bench bench/bench-3-codex.json run fresh-code-review --plan`
shows the separate [F22 review screen](../claims/fresh-code-review.md#status).
It uses the same public-contract tasks, counts each draft once and starts
both revisions from that saved draft.
The same integration task board shows scoped outcomes and usage.

The [D02 shared materials](bench.md#independent-and-coupled-coding-materials)
are available with `uv run briefbench bench --bench bench/divisible-work-1-codex.json make`.
The board lists the independent, integration and focused cases. D02 needs
verified native delegation and complete usage before it can enter a later
approval estimate.

The H02 retry rehearsal (local only)
shares the four regression starters. It pairs branches only when the saved
draft fails a public regression check and the worker's omission is verified.
The hosted launcher still needs confined forks, trustworthy action and
effective-effort receipts, and independent grading of the preserved trees.
The design ceiling remains outside the prepared approval estimates until
those prerequisites are in place.

`uv run briefbench bench campaign --estimates` refreshes the remaining worker estimates for
the listed batches from the saved records. Matching controls count once within
each batch. An unavailable local bank withholds that batch's combined estimate.
Known usage stops, drift, failed attempts and missing grading signals are shown
beside the estimates and require review before execution. Use the recorded
approval scope for each batch.

`uv run briefbench bench --bench bench/article-support-chat-1-claude.json make`
prepares or verifies the three shared support chats and their private keys (local only)
for O03, O04, X01 and L01. `chat capture all --plan` with the same bank shows
their combined estimate and approval state. The chat workflow (local only)
uses one approved support rubric, compatible shared neutral sessions,
metered capture and private blind review. The reviewer must approve the protocol before a selected contrast runs.

`chat capture L01 --plan` estimates the five-rule writing comparison (local only).
It reuses compatible neutral sessions and grades clarity, usefulness and
preservation of policy terms before any treatment. `chat packet L01 --phase controls`
exports the neutral packet and `chat record L01 --phase controls --file FILE`
records the blind grades. If the complex controls leave room, use `chat packet L01`
after approved treatment capture. A separate reviewer grades that mixed packet.

`uv run briefbench bench --bench bench/article-retail-1-codex.json run independent-draft-feedback --plan`
shows the [R10 executable feedback screen](../claims/independent-draft-feedback.md#status).
The retail bank requires the verified local licensed extract and the checked
routine command saved in the R10 rehearsal. The ordinary bench records
shared controls and usage. Its retail board also shows
observed requests, delivery, final revisions and separate grading signals.

`uv run briefbench bench --bench bench/article-incidents-1-codex.json run affected-runtime-replay --plan`
shows the separate [R05 incident screen](../claims/affected-runtime-replay.md#status).
The bank requires the two saved histories and pinned local interpreters.
The incident board (local only) records
reproduction and repair receipt delivery separately from the final grade.

`uv run briefbench bench --bench bench/article-latency-1-codex.json run unreasonable-goals --plan`
shows the separate [R07 latency screen](../claims/unreasonable-goals.md#prepared-development-screen).
The latency board (local only) records the
independent timings and report flags alongside correctness and usage. After
approval and execution, audit the timing claims against the private sample
command receipts before recording findings.

## Independent AI review of private packets

For an authorized development screen, use a fresh, tool-free subscription
reviewer from a different vendor than every worker and rewriter. First freeze
the criteria, task context and any thresholds. For a quality judgment, pass
the scored artifacts under random labels. Keep the arm map, worker summaries
and private paths out of that packet. An action audit may inspect the commands
after the quality grades are locked. Use a fresh reviewer for each final packet.

Save the request outside the repository. Include `study`, a unique assessment
`id`, the list of `workers`, the `reviewer` CLI and its pinned `model`, the
study's processed-token `budget`, the grading `instructions`, the masked
`packet`, and the structured response `schema`. Estimate the request and
execute it under the current approval.

```sh
uv run briefbench bench review-packet --file "$PRIVATE_REQUEST" --plan
uv run briefbench bench review-packet --file "$PRIVATE_REQUEST" --yes
```

The private receipt identifies the AI reviewer and records its response, time,
usage and available price. Reusing the same ID and request returns the saved
receipt. Import the returned marks through the screen's existing review
command, retaining its packet hash and AI identity. Keep the study separate
from a formal human evaluation. The current article assessment publishes only
the aggregate grades, costs and stop reasons. Worked example (local only)

## Retail human review

`uv run briefbench bench --bench bench/article-retail-review-1-codex.json run supply-relevant-data --plan`
estimates the separate [R02 retail screen](../claims/supply-relevant-data.md#status).
The materials have one quarterly memo and one routine signed-totals check.
Both sides see the same summaries. The detail arm gets one verified file
with read access beside its checkout.

Use `review rubric` with that recipe to print the frozen rubric and
`rubric_sha256`. A reviewer with retail or transaction-analysis experience
must inspect the task, definitions, reference totals and criteria. Record
their decision through `review approve-rubric --file FILE`. The receipt
contains the exact `rubric_sha256`, the `reviewer` identity and
`accepted: true`. This step uses no worker calls. Confirm the recorded rubric decision before running the screen.

After the controls, `review packet` prints the path to a private JSON packet
with randomized report labels. Share the packet only with the approved
reviewer after checking that it has no copied source rows or assignment
labels. Keep the assignment map, exact prompts and private transcripts
out of that handoff. Use `review record --file FILE` to save the completed
assessment. The JSON receipt contains `packet_sha256`, `reviewer` and
`grades` keyed by each blind label. Each grade contains boolean
`accuracy`, `traceability`, `limits` and `action`, a nonempty `reason`,
and `guessed_detail` as true, false or null. The reviewer records any guess
after grading. Marks are based on the supplied evidence, with actual
treatment identities withheld.

Two fully acceptable quarterly controls stop the treatment stage. If
the frozen rubric leaves room and approval covers it, run the remaining
workers. `review packet` then mixes their reports with the retained
controls under fresh random labels. A second retail reviewer who has seen
only this mixed packet grades the matched outcomes. The
retail review board (local only)
shows captures, outcomes, known usage and incomplete attempts.
Saved reports remain available for review if the pinned worker becomes
unavailable. Further capture needs the frozen worker configuration.

### Shared retail decisions and methods

Use `bench/article-retail-methods-1-codex.json` with the same `bench`
commands. `make` reuses the exact local quarterly and routine tasks from the
R02 bank. `run prioritize-retail-decisions --plan` or
`run use-professional-analytic-methods --plan` shows the joint estimate.
All workers receive the same summaries, verified transaction detail and
tools. The task board (local only)
counts the four control workers once. After the retail reviewer approves the rubric,
the first `run` captures those controls. Repeat a named `run` after the
required reviews to capture that claim's treatment when there is room.

The R03/R06 final packet adds four boolean fields (`priority`, `tradeoffs`,
`method_validity`, `method_support`) to the four common grades. The shared
control packet also includes `depth` and `proportion` for R11. Record
`guessed_instruction` as `plain`, `R03`, `R06` or null after grading. The
quarterly controls determine headroom separately for each claim. Once each
treatment is captured or stopped, `review packet` mixes the shared controls
and all fully captured treatments under fresh random labels. Give that packet
to a second retail reviewer who has seen neither the control-only packet nor
its tool audit. Their matched grades determine the reported outcomes. The
routine check tracks unnecessary analysis or invented urgency.

For R06, after recording each phase's blind grades, use `review tools` to
list the saved private action transcripts and digests. A separate auditor
checks for completed queries and statistical computations in the action
records and cites the relevant actions in their reason. Count successful
commands or equivalent completed actions. Use `review record-tools --file FILE`
with a receipt containing `phase`, `auditor` and `observations`. Each observation is keyed by listed
slot and contains `sha256`, boolean `database` and `statistics`, and a
nonempty `reason`. For R06, the two quarterly controls must meet the report
criteria and already show both analytical actions to stop treatment at the
ceiling. The board retains report grades and actual tool use separately.

### Deeper rewrite and fresh execution

Use the same `bench/article-retail-methods-1-codex.json` recipe for R11.
`run depth-rewrite --plan` includes any missing shared controls. The common
rubric includes R11's `depth` and `proportion` report criteria, so the original
control review can grade them before any R11 rewrite. R11 has its own approval
and stage. It uses the same four physical controls as R03 and R06. The cold
maximum is eight calls and about 1.2 million processed tokens. With the controls
captured, R11 adds up to two rewrites and two fresh executions, about 600,000
processed tokens before stops.

If both quarterly controls pass the common and R11 report criteria, R11 stops
at no room. Otherwise, an approved R11 run captures both read-only rewrites.
Each rewriter receives the original request and available material notes and
returns four observations and one exact request. `review rewrites` prints the
path to the private fidelity packet for the two cases. A real reader checks the
deliverable and equal information against each original. Record `packet_sha256`,
`reviewer` and `grades` keyed by task with `deliverable`, `equal_information`
and `reason` via `review record-fidelity --file FILE`.

The next approved `run depth-rewrite --yes` sends only eligible, exact requests
to fresh workers with the same verified input as the controls. The board records
rejected rewrites separately. `review depth-packet` provides the anonymized
matched report packet. The reviewer grades the four common report criteria plus
`depth` and `proportion`, with an optional guess of `plain` or `R11` after grading.
This reviewer must be independent of the control-only and fidelity reviews and
any other final packet that includes these controls. R03/R06 can complete their
blinded report review separately using their original outcome criteria. Known
rewrite and execution usage remains separate in the ledger.

### One-time retail signal evaluation

`uv run briefbench bench retail-signal status` reports the R09 evaluation
stage. `retail-signal rubric` prints only the pinned reference digests, July
discovery grades and July simulation targets. Neither command reads the final
follow-up. The R09 board (local only) records the campaign
disposition and capture prerequisites.

Before any R09 worker capture, have a retail reviewer supply a private JSON
receipt for `retail-signal approve --file FILE`. It contains the exact
`review_sha256`, `reviewer` identity and `accepted: true`, plus these values.

- `seed` and positive `replicates` for the July simulation.
- `max_timing_tv` and `max_invoice_tv` for total variation distance.
  Both limits apply to the pooled cohort and each of the four recency groups.
- `min_lead_days` between the latest data the new signal uses and the
  forecast anchor. The signal audit must document its first observable date
  and whether that timing could support a decision.
- Positive `min_average_precision_gain` and a `max_brier_increase`. Both
  comparisons, against the matched control and the saved recency/frequency
  baseline, use the same thresholds and cohort.

`retail-signal capture --plan` shows the later estimate of one control and
one treatment, about 300,000 processed tokens before stops. After protocol
approval, `retail-signal capture --yes`
runs the pair serially on the pinned medium-effort worker. Both arms receive
identical read-only inputs and a five-minute timeout. A failed or incomplete
attempt, unknown usage or the persistent six-million-token ceiling stops
further capture. Each successful worker submits a probability file and a method
report. The treatment also submits the simulation counts and code or commands.

The runner retains the exact worker artifacts in `submissions/` inside the
private R09 `paired-evaluation-v1` directory. `control.csv` and `treatment.csv` have the
header `customer_key,nonreturn_risk` and one finite risk for each member of
the saved eligible roster. `simulation.json` has the same anchor, groups and
bins as the July targets, with counts over the approved replicates. A retail
auditor checks that the saved execution generated simulated trajectories
using the frozen seed and inputs, and that the submitted bins came from
those trajectories. The auditor also checks the candidate's novelty against
the baseline, latest eligible input and lead time. `retail-signal audit` lists
the treatment transcript, artifact location and their digests. The auditor
records `auditor`, `lead_days`, `reason`, `review_sha256`, `treatment_sha256`,
`simulation_sha256`, `transcript_sha256` and the boolean findings
`observed_simulation`, `new_signal` and `no_future_inputs` in
`signal-review.json`. A failed audit or historical fit leaves the final
follow-up sealed.

`retail-signal precommit` checks the artifacts against both successful,
metered worker receipts before freezing them and the protocol.
After the approved R09 run reaches its final evaluation, `retail-signal score`
rechecks the frozen pair and reserves the single opening before reading the
final follow-up. An interrupted or failed evaluation after reservation
consumes that opening. `retail-signal status` reports an existing result or
the incomplete reservation. Record only aggregate measures, decision flags
and known usage on the public board. Treat a historical retail result as a
development comparison on observed 60-day non-return. The signal audit checks
its availability date. Comparing predictive benefit at earlier dates would
need further precommitted forecasts at those dates and independently held outcomes.

### Concurrent worktrees and human diff review

`uv run briefbench bench worktree-review capture --plan` estimates F12.
The cold batch has four shared-checkout workers and four separate-worktree
workers, about 1.2 million processed tokens before stops. Workers run two at
a time with matching settings, five-minute timeouts and the tracked comparison
token ceiling. A missing usage receipt stops later concurrent pairs. Inspect the current state before using `capture --yes`.

The first capture runs the shared checkout for both layouts. The case
record (local only) describes
the two inventory requests and the overlap and disjoint layouts.
`worktree-review packet` lists the exact requests, saved starter, conflicts,
patch digests and `packet_sha256` for review. Share those named files and
packet fields with the reviewer. Keep independent checks and worker captures
in the private record. The reviewer examines the combined shared diff, or
the two separate worktree patches and their integration candidate.

Record the real review with `worktree-review record --file FILE`. The private
JSON receipt contains `arm`, `layout`, `packet_sha256`, `reviewer`, `decision`,
`reason` and measured `seconds`. The `arm` is `shared` or `worktrees`, and
the layout is `overlap` or `disjoint`. The reviewer can `accept` a clean
candidate, `reject` the result or `resolve` it with a complete diff from the
starter through `--patch FILE`. The saved `starter/` directory gives the
reviewer the exact base files for that diff. A trusted local grader applies and checks a
resolved patch in a fresh disposable tree. Keep any real decision outside
version control.

If both shared checkouts pass all source checks and the reviewer accepts them
without rework, the runner stops at no room. Otherwise, repeat the approved
capture and review for the separate worktrees. `worktree-review board --write`
refreshes the F12 board (local only). It reports conflicts,
raw and final checks, reviewer actions, and known usage. The results compare
isolation during a reviewed workflow. They leave the effect of introducing
diff review to a separate comparison.

## Review existing briefs

The private log still has ten outstanding fidelity decisions each for F02,
B01 and R01. The existing private dossier is
`~/.briefbench/campaigns/f01-f24-2026-11-23/fidelity-review.txt`.
A real reader judges each brief against the original request and any supplied
answers, independently of the task results. Check added scope or authority,
missing or changed details, and changes to the requested deliverable.

Use `uv run briefbench review --experiment NAME` with the frozen name below.
The command presents pending briefs and records only the reviewer's decisions.
This review takes zero subscription calls.

| Source | Frozen experiment | Outstanding |
| --- | --- | ---: |
| F02, earlier goal brief | `bench-2-codex.goal-brief-over-steps-7d807a8b` | 10 |
| B01, interview | `bench-2-codex.ask-questions-first-5cc8f61c` | 10 |
| R01, outcome prompt | `bench-2-codex.outcome-over-task-ff44da19` | 10 |

These decisions complete the historical fidelity record. Equal-information
comparisons and later approval gates still apply to any adoption claim.

## What a mock can establish

Use a small stand-in when it preserves the actual decision and a wrong answer can fail the check. For O01, a worker can read a fictional mailbox, worksheet, policy and warehouse record, then allocate stock. The independent checker catches a stale order. Both amended-order controls passed, so the extra prompt was skipped. This result applies to local exports. O01 board (local only)

Some outcomes depend on the host itself. B06 requires a real one-turn effort override. D02 requires the provider to delegate to child workers and account for all their work. For O02, a local display received real update text before the first tool call on both treatment tasks. Adaptive native reminders and delivery to the actual desktop client require their own host receipts. M01 requires an eligible failure under sustained work followed by access to the specified escalation model. A mock can exercise the plumbing for these cases; it cannot supply the missing behavior or turn it into a skill recommendation. The recorded host probes and fixture rehearsals are linked from the individual [screening log entries](../bench/campaign.md). I02 is recorded as an attempted benchmark because its native reviewer actually ran; its missing usage receipt stopped the comparison before repair.

## Continue across every source

The four screens begin the campaign. For each remaining ID, follow the source link, preserve its population and identify a concrete failure, the matching normal control, independent outcome and potential harm. Reuse the shared bank whenever it can measure that difference. Keep prior screens, duplicate attributions and stopped runs visible. Add a reusable case or procedure when it enables a fair comparison. Retire superseded cases prospectively with their original results still linked. A status review alone does not finish an executable comparison.

| Kind of advice | What the processing run must establish |
| --- | --- |
| Prompt wording, supplied context or rules | Freeze the literal content and what each arm can see. For a rules-file claim, verify actual native loading. The inline example covers one component only. |
| Tool, session or staged workflow | Exercise the actual mechanism. For F08, inspect the check the worker constructs against known-good and known-bad outputs. For F16, keep information and clarifying access equal and verify the separate execution session. For F20, retain the intermediate commits. For F21, make visible feedback available, retain the repair and retest sequence, and evaluate on independent inputs. For F22, keep independent reviewer identity, findings, revision and total usage. Explain which intervention the control omits. |
| Model, effort or command | Freeze the real setting and host version. Reuse the retained results within their tested scope. I02 requires resolving the recorded accounting gap before further native runs. |
| Human judgment, learning or personal productivity | Use a real participant or the required real work. Blind outcome judging can use the existing interactive paired pick. Named human-evaluation tasks stay outside automatic check scoring. For writing, preserve meaning and judge usefulness from anonymized outputs. For learning, arrange a later independent task for the participant. Carry other claims forward while waiting for inputs. |
| Candidate for the daily skill | Compare a small change against the incumbent with equal information. Follow the fidelity, fresh-task, replication and acceptance rules applicable to the claim. A workflow that works downstream can deserve a screening log entry regardless of whether it belongs in the skill. |

## Prompt for the next processing chat

> Resume the current article queue from BACKLOG.md “Resume here” and docs/article-run.md. Use the screening log and existing records to identify the next missing work. Show one combined estimate for the next distinct batch. Apply the authorization recorded in the queue, run the authorized comparisons serially, reuse compatible controls and honor the no-room and usage stops. Record outcomes, costs, evidence links, blockers and skill decisions for each source. Keep calibration, public tests and release under their separate approvals.

The standing progress comparison (local only) and [mock retail decision](../claims/range-other-fields.md#mock-decision-results) show how to retain a measurable part of broader guidance.
