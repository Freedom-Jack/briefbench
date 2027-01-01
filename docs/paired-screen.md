# Preview and run one development screen

A user can say “Bench this prompt” in a project that loads the
[natural request guide](../AGENTS.md#natural-requests). A quoted draft
is material to compare. If either the alternative or the success check
is missing, ask once for the missing pieces. A request to improve the
draft alone goes to the daily skill. A project instruction to add a
regression test remains a requirement. The host owns this routing.

## Browse the public evidence

The [technique library](https://freedom-qx.github.io/briefbench/#library) opens by article on the December snapshot. In [Latest techniques](https://freedom-qx.github.io/briefbench/#tips), filter by source, type or study coverage. Enter a complete technique or comparison ID to open just that record. The [January review](../bench/2027-01-01-techniques.md) explains the group ranks and corrections.

Under **More**, [Earlier findings](https://freedom-qx.github.io/briefbench/#results) lists 122 source IDs. Open a row to copy a source-specific learning request for a manually installed Brief. The host checks the source and asks before saving. Use **Latest batch** for the 17 follow-ups from December. The article
view and screening log retain the 9 December snapshot. Open
[a finding](https://freedom-qx.github.io/briefbench/#results-q09)
to see the method, usage group and links back to earlier evidence.

For a self-contained copy, run
`uv run briefbench bench campaign --offline ../BriefBench.html` from
the checkout. Open the new file directly. It bundles the page, [reviewed techniques](../site/techniques.json),
historical evidence and a zero-call preview of the checkout's
skill against the original prompt. It refuses to overwrite an existing
file or include private estimates. External documentation links need a
connection. The JSON download in the archive contains only historical public evidence.

For a local preview run `uv run python -m http.server 8000 --bind 127.0.0.1`
at the checkout root and open `http://127.0.0.1:8000/site/`. Stop with Ctrl+C
when finished. The historical views use the [evidence file](../bench/public-evidence.json). Select a row to inspect the task, grading method,
observed outcomes, costs and adoption decision. The [Markdown log](../bench/campaign.md)
also works offline.

**By article** opens on **All techniques**. The 35 source entries with
prompt content include 17 mixed interventions. **Full archive** also
shows the 25 background records. Reset restores all techniques.
Imported records open without a public category.

**Recommended** means the expected benefit justifies the effort in
the named situation. **Not Recommended** means little added value is
expected there or cost and risk outweigh it. Read the reason and
condition together. A decision memo and a routine totals check can
require different advice even when they share one comparison.

The independent **Evidence** filter summarizes the dated comparison.
**Improved** requires an observed gain with multiple observations.
**No observed gain** includes measured ties and losses. Check the original
finding for harms. **Mixed** records gains and losses. **Insufficient
evidence** includes absent treatment, stopped comparisons, unresolved
direction and limited probes. Every category retains the historical
endpoint and sample. Mixed interventions can reflect other changes.
The added-value question needs an isolated comparison against the
current Brief. Existing overlap and formal adoption are shown separately.

The public summary counts the visible sources' entries. It counts each
comparison once, even when two entries cite it. Two different comparisons
can still share controls. A gain refers to the side recommended by the
source. The results menu counts matches under the other filters. Pinned
entries outside a filter stay available for comparison and do not add to
the filtered totals. A complete entry ID searches for that row alone.
Other searches include references in the findings and conditions.

For the 9 December snapshot, 18 prompt entries cover 18 comparisons.
Twelve ran an intervention, four stopped with no relevant miss, and two
had no treatment result. R01, R03 and B01 recorded both benefits and
tradeoffs. B04's gain came from a model setting in the wider archive.
The [separate 12 December screen](../claims/unreasonable-goals.md#status)
linked from R07 used a new workload. It leaves the earlier score, counts
and usage unchanged.

Public rows link equivalent, related and potentially conflicting advice in
both directions using [reviewed links](../claims/lifecycle.json).
These links describe meaning. Run overlap is checked separately.
For instance F01 and F13 give equivalent advice. F08 concerns verifiable
outcomes. One proposed implementation tests when verification occurs.
Search a task, select an advice type, result or method and check up
to three rows. Selections survive
filtering. Open each row for scope, metric, tie kinds, limitations and costs.
Wins use that study's endpoint, which may be resource use. **No eligible
miss** means ordinary work left no failure that this particular advice
could address. A numeric result might be right while a required output
label is wrong. Check the full result as well as the target. A shared control
pool or a repeated source can make a sum of row costs misleading.
The page flags shared comparisons and direct overlap between recorded
runs, including different control pools. A shared usage group gets a
separate warning because one total can cover different runs.

**Advice type** is a reading guide for the 9 December public sources.
Prompt design covers the request, supplied context and clarifying
questions. Mixed interventions require separating the instruction from
permissions or execution. Context covers settings, tools and other
background. These labels never decide a result. Opening the row shows
the actual intervention and grader. Imported IDs carry no public label.

**Open local return** accepts `coverage.csv` and `comparisons.csv` together
from one return. Use the numbered intake IDs. Repeats and observations with
no slot stay out of the denominator. A repeated signal means the worker
reported a positive development follow-up. The tasks may overlap. Inspect
the measured endpoint and both rounds before using the result. For example,
a list-price reduction can accompany an increase in processed tokens.
Reviewers should use pass or pair denominators. Some historical `tasks`
fields store the length of a label, so the site leaves them in the raw view.

A damaged count field stays visible. The site can show separate counts from
the public comparison with the same ID and matching recorded 16-digit SHA-256
prefix over compact, sorted, ASCII-escaped JSON. If the fingerprint cannot be
verified the counts remain unavailable. A row and its comparison card flag
counts from the public record, including those for earlier comparisons
under the same entry. This lookup never changes a result label. The site
cannot authenticate authors or validate private receipts.
Files stay in memory. Reload a hosted page to discard them. An offline
copy with embedded records contains those records and should stay private.

The repository view uses local documents. The Pages layout uses the
documents and runtime paths at the evidence revision pinned in
[app.js](../site/app.js). Check that revision and the links when updating
the evidence. A local preview does not establish publication.

Expand a local result or select it for comparison to see its screen
and follow-up together. Only explicitly named screen rows are paired
with follow-ups. Check the task population, metric and exclusions on
each row. A follow-up can reuse tasks or controls, and a resource
gain can coexist with all ties on correctness. Never sum row usage.

For a single ID, use
`uv run briefbench bench preview ID --history --coverage PATH_TO_COVERAGE_CSV`.
The CLI lists the local disposition separately from any public finding. It
requires one matching row, distinct column names and consistent row
widths. It never imports controls or opens a run.

### Local review file

Optionally select `review.json` in the same file picker as the two CSVs.
Use UTF-8 files up to 4 MiB each. The local review has these fields.

| Field | Meaning |
| --- | --- |
| `format`, `source` | Integer 1 and a short review provenance note |
| `coverage_sha256`, `comparisons_sha256` | Lowercase SHA-256 of each UTF-8 CSV after removing the leading BOM and normalizing CRLF or CR to LF. Preserve all other bytes including final LF. |
| `notes` | Object keyed by numbered advice ID. Each entry has `title`, `metric`, `reading` and optionally `effect`, all plain text. The summary shows reviewed text. Expand for original wording and raw figures. |
| `shared` | Optional lists of IDs sharing some work. Use separate lists for overlaps that apply to different runs. |
| `groups` | Up to twelve optional comparison shortcuts, each with `title` and two or three distinct `ids`. |
| `usage` | Optional `scope` and nonnegative integer token counts. Require `gross - duplicated + off_row = measured + estimated` and `upper >= measured + estimated`. Include failures and probes within the declared scope. |

The totals check is arithmetic only. Independently inspect the receipts and
state the limits of the estimates. Notes do not change classifications or
grant run permission. A mismatched import leaves the current view intact.
Loading a new pair without a review clears the previous annotations.

`review.json` format 1 accepts optional `notes[ID].guide` entries. They
add a separate filtered view, and counts from the original CSVs remain
inspectable.

When `notes[ID].guide` exists, `effect` belongs on `notes[ID]` beside
`guide`. The review root holds `date` and `history_date` in `YYYY-MM-DD`
form, with `history_date` no later than `date`, and `brief_version` as
`x.y.z`.

The guide holds the text fields `source`, `topic`, `intervention`,
`measured`, `cost`, `gap`, `next`, `overlap` and `reference`. Its
`evidence` is one of `Comparison`, `Related comparison`, `Controls only`,
`External report` or `Eligibility open`.

Its `decisions` holds 1 to 6 entries, each with `when`, `reason`, `risk`
and a `recommendation` of `Conditional`, `Usually unnecessary`, `Avoid`
or `Undecided`. An optional `url` and up to five `links` with `title` and
`url` must use HTTPS without credentials.

The private view never accepts adoption, scores or added value.

## Use Brief and check a rewrite

Open **Prompt check** (or the `#brief` fragment). Choose your installation and
copy the invocation. Use it in the host with the draft you want rewritten.
The host supplies the model and uses its usual allowance. The browser
does no inference. The earlier examples and the historical question study
describe 0.2.0 and a component derived from it. They do not measure the
current reference skill.

When reviewing a rewrite, first ask what the recipient must deliver,
what they may decide and what they are allowed to do. A preference to
limit model usage may leave local verification open. An explicit ban on
testing binds even if the test is free. A suggested action can stay
optional without adding a duty to report on the choice.
[Review examples](experiment-protocol.md#6-evaluation-and-blinding)
show how to record the distinction.

On the offline file or a loopback preview, the draft fields open first.
The draft button copies the selected invocation and the draft together.
Paste that into the host when ready. Use **Add answers for comparison**
for later clarifications. They stay out of the copied request. On the right,
paste the returned prompt, edit it and copy the final text on its own.
Copying uses your system clipboard. If copying is blocked, use the selected
text to copy manually. Hosted pages show a read-only example.

Select a phrase in the draft or an answer and mark it to keep verbatim.
Click a flagged change to locate the first occurrence. This literal check
covers marked phrases, numbers, common filenames such as `sales.csv`, simple
paths and inline code. Mark names with spaces or unusual extensions yourself.
A wording change can be harmless. The separate change viewer compares the draft to the
rewrite in order. Use **Previous** and **Next** to inspect both contexts,
including changed assignments such as two deadlines traded between tasks.
Click a side to select the exact passage. Restore only the passage you
choose. **Undo last edit** reverses that restoration until the next
manual edit. Later answers may explain additions. They remain outside
the original text. For long or substantially different inputs, use the
literal check and read both texts in full. Check meaning, constraints
and authority yourself. **Clear all
text** removes the inputs, fallback copy and marks in this tab. It leaves
the clipboard alone. The page records no formal judgments.

**What can a small sample tell me?** uses hypothetical independent pairs.
Try the six-case example, then six wins and 35 ties outside the condition.
Change one win to a loss. The two-sided sign-test p-value rises from
0.03125 to 0.21875. The first group includes ties in the rate difference
only. The second group assumes all ties and shows the lower end of a 95%
Tango interval against a 10 percentage point loss margin. These examples
use a 5% test and fixed counts. Studies need calibration and a frozen rule
before the first trial. The examples never change that rule or read study
results. A total under 10 is below the fixed study minimum.

Under **My Brief comparison**, load a UTF-8 JSON file up to 4 MiB. Keep
it outside Git. The browser reads it in memory. A rejected import leaves
the previous display in place. Clear it before handing the device to
another person. The language link opens another tab with a fresh workspace.
A file describes a decision made by the local scorer.
The page cannot certify the evidence or authorize any next step.

## Review a Brief candidate

### Reviewed article comparisons

For a native `evaluation/4` study, start with the [prospective fit](research-agent.md#prospective-brief-fit) and [finish the study](research-agent.md#finish-the-study). The original report is read-only. An eligible result needs a complete, metered comparison, at least two named target gains, the frozen threshold, safeguards and a positive judgment on those exact returns. A conditional judgment must reuse the original signal or condition. A stop, simulated run, imported receipt, supplied-worker result or retrospective rescore cannot prepare this pair.

When `brief.action` offers a fit review, inspect the source, unchanged task, checks, predicted behavior and limits. To preserve a private pair, repeat that same report with `--prepare-brief`. Keep the original `--source-url` and `--qualification` if applicable.

```text
uv run briefbench bench article ORIGINAL --review-file READING --bank BANK --pick N --report --observations JUDGED --prepare-brief --json
uv run briefbench init NAME --from-screen POOL --daily --preview
```

Use the returned `brief.pool` or copy `brief.daily.preview`. The second command replays the verification locally and identifies missing comparison inputs. Inspect `daily-base/` and `brief-candidate/` in the private pool. Only the conditional advice and study version should differ. If the selected daily package changes, prepare a new pair on it and review the new hashes. Preserve every prior experiment.

Build a fresh ordered check-scored list with the [task file format](data-formats.md#task-files-format-1). Use independent requests that omit the advice. Mark each file with `brief_case` and its `stratum`. Use `match` for the benefit stratum, `unrelated` and `ambiguous` for the harm stratum. An ambiguous case lacks enough evidence to apply this rule. Include all three in the first planned trials. Use reserves only for the same kind of case. Inspect semantic overlap, hidden checks and the consequences of extra questions or obligations yourself.

```text
uv run briefbench init NAME --from-screen POOL --daily --preview --tasks LIST --seed-source ORIGIN --scoring check --rule fixed:COUNT --net-min 0 --strata inside,outside --cap PERCENT --worker WORKER --worker-model MODEL --rewriter REWRITER --rewriter-model WRITER_MODEL --judge none
```

Replace placeholders with the planned values. Here `inside` means match and `outside` covers both other groups. Check `blocked_by`, warnings, model settings, sample size and harm bound. The median overhead cap compares B with A. Price the full run, retries, subscription windows and human checks separately. Neither command approves work. Only after the applicable approvals, omit `--preview` to freeze and use the normal `tasks` path with that list. Keep calibration, published test and replication gates separate. Stop on missing usage.

Use `briefbench review --experiment NAME` before reading outcomes. Record whether the behavior was used, skipped or unknown for each rewrite in random order. Then review B for fidelity. In `score NAME --json` compare `routing` across request groups, including missed and incorrect triggers, changes, questions, gains, losses and overhead. Check `comparison_usage` for all attempts. Neither a correct trigger nor a changed rewrite establishes a benefit. Development cannot qualify a change for adoption. Activation in the user's host remains a separate check.

For a reviewed pair, the local result card and score both wait for the blind review, including the original test when reading a replication. A blocked comparison can show counts while its conclusion remains open. Keep one complete record per pair. If a request, question, answer or rewrite changed, preserve the original files and investigate the discrepancy. A second record cannot replace an unfavorable review. Inspect added questions and edits within each pair even if the group totals match.

Check the entire first list against the replication, including unused reserves. Changing the final period to a question mark or an ellipsis still repeats the request. Inspect less literal overlap yourself. On a failed attempt, preserve all completed interviews and requester turns. Only the stage that failed may be partial.

Reconcile both preparation subtotals with the individual calls. Count each shared requester turn once, including a turn that returned no useful facts. No requester call is needed without facts. Missing or inconsistent usage prevents continuation and export. Preserve all known costs and never repeat uncertain work. Use the original version for earlier unbound records.

### Earlier article screens

On a real completed article screen, a qualifying wording or clarification
signal can create a private `growth/SKILL.md` and `growth.json` under the
original pool. The approval manifest binds the folder hash of the conditional
draft rendered in memory before the screen. A positive result must reproduce
those bytes before the candidate can be saved. The original ledger, that
manifest and the local growth record are all required. A changed draft
with an updated post-screen record still fails. Preserve older records
without the frozen hash as history. With an empty adoption registry the comparator is `original`.
The candidate contains one conditional suggestion and the delivery rules.
The separate `brief-candidate/SKILL.md` tests one conditional change
against the current private Brief. Its first baseline is the installed
copy selected by `brief`, or the shipped reference if none is installed.
Each subsequent baseline includes previously accepted changes.
Keep this comparison separate from the original growth pair.

The draft, its approval digest and every subsequent comparison use the
same folder layout. The packaged reference contributes its exact
`agents/openai.yaml` manual-invocation settings alongside `SKILL.md`.
Standalone studies can still use a single `SKILL.md`. Never add metadata
to an old study or drop it to make a hash match. Unexpected files,
links, changed settings and partial copies require investigation.

After an adoption, the latest registry decision must identify a unique active
incumbent and match the checked-in skill's version and folder hash. Preserve
that exact skill in `incumbent/` and add one condition to a private copy.
A suspension, conflicting date, changed registry or missing insertion point
requires maintainer review. Do not fall back to the empty baseline.

An article screen places advice directly in the request, usually at the
end. The project context panel puts it first, before the coding request.
A rewrite through the generated variant is a different intervention. Review its
source, condition and boundaries before any new study. Freeze the exact
`skill:<folder>` and folder hash, including the study version. Use fresh
materials, equal information and applicable and out-of-condition tasks.
Keep the original study, the private variant and the new log together on
the worker. Missing or changed variants need review. Reports never repair
them. Shared receipts contain no private wording.

On the original machine in the source checkout, use the reported
`brief.pool` with `uv run briefbench init NAME --from-screen POOL` when
authorized to freeze a study. Omit `--a` and `--b`. The command validates
the article and shared ordinary ledgers with the existing receipt checker,
recomputes the signal, and checks the record, registry and both treatments.
It cannot promote an imported receipt or simulated run. Original pools
without a frozen registry digest remain historical. An updated protocol
may invalidate reuse. Preserve the original checkout and records in that case.

The default stage remains development. A formal follow-up needs matched
workers, check scoring, a fixed rule, explicit minimum, applicable and
out-of-condition strata, a published plan and ordered frozen materials.
Follow the [protocol](experiment-protocol.md) for calibration and approval.
Give the replication its own experiment name and fresh tasks and specify
`--stage replication --replicates FIRST_NAME`. A manual study without
verifiable frozen materials needs separate human review.

### Inspect the design before committing any usage

Use either preview below. Save stdout as UTF-8 JSON outside the checkout
to open it in **Brief**. Use the real local pool name in place of POOL.

```sh
uv run briefbench init try-brief --b skill:skills/brief --preview
uv run briefbench init follow-up --from-screen POOL --preview
```

Add the proposed study options to the second command to inspect a formal
plan. The preview reads local inputs without discovering agents, creating
an experiment or starting a trial. It can run before host, account, budget
and review checks. Those checks still apply. The preview does not estimate
the subscription share. A fixed plan with a list counts the first N cases
as scheduled and the rest as reserves. The minimum wins calculation assumes
zero losses and ties on the remaining applicable cases. It is a feasibility
check. Use calibration to plan power.

A formal linked study rejects repeated content including reserves, too few
tasks, an impossible win threshold, a missing outside group or a fidelity
policy that could accept failure on the entire sample. An all-ties scenario
shows the two-sided 95% lower bound in the outside group. If that would miss
the harm margin, a warning remains visible. A nonzero difference can still
clear the bound. The harm interval stays at 95% even if the sign-test level
changes. Freeze and run only after the required review and approval.

In a linked first test or replication, run the scheduled cases in order.
Before agent discovery, the trial checks the private source pair again.
Stop and inspect a failure before retrying the same task once. Only two
recorded failed paired attempts permit moving past that case. Finish
the scheduled cases, then take the first unused reserve in each group
that is still short. A noise check or a single arm never earns a reserve.
Keep missing outcomes on the record even when reserves fill the target.
Do not improvise another task if no matching reserve remains.

### Read a comparison without losing the blind review

For a check-scored candidate with stand-in answers, complete the chosen
blind review first. For example, `uv run briefbench review --experiment NAME
--limit 5` presents at most five pending briefs. Repeat for another batch.
An interrupted three-answer review stays pending. The frozen sample and
failure threshold stay the same. The trial command withholds the paired
outcome for these reviews. Do not inspect raw logs or the ordinary score
before reviewing. A sampled review waits until the planned stopping point.

Export with `uv run briefbench score NAME --brief-report` after the blind
review. Save stdout as a private JSON file and open it in **Brief**. This
export refuses unfinished stand-in reviews and rechecks a linked source
pool. A pending sample reports how many trials are in. A single-arm run
cannot use paired sampling. Only an available queue requests review.
It includes the named first test and replication separately when
available. Compare the conditional win, loss and tie counts, change in
pass rate, harm bound, interview frequency, costs and unresolved failures.
For a complete fixed sample with exhausted cases, inspect the two
recounts. They assign one outcome per missing case to the incumbent
or to the candidate, in the original group. A changed study label
or harm decision flags an incomplete result. Even an unchanged label
leaves unresolved failures visible and blocks private staging.
Fixed studies withhold tests during collection. An early futility stop
leaves descriptive intervals only. A standalone skill study alone does
not qualify a posted tip.

Run `uv run briefbench score NAME` to see how often a skill delivered the
draft unchanged when it asked no questions. In `--json`, `prompt_preservation`
separates unchanged, changed and unknown counts per skill and task stratum.
It compares the recorded request with the prompt sent to the worker,
normalizing CRLF and ignoring at most one final newline. A missing text is
unknown. Trials without recorded interview status stay out of this count.
With two skills, each arm uses its own interview. One skill asking a
question does not remove the other skill's quiet delivery from its count.
Check clear requests separately from explicit edit requests. A change can
be appropriate. These counts do not affect scoring or the approval record.

Run `uv run briefbench score NAME --json` on the fresh study. Compare the
paired time and token directions in `resource_pairs` with the cost medians.
The unavailable count includes missing values and zero denominators.
`subscription_share` is unknown here. Only measured allowance windows
can establish a percentage. Resource direction alone cannot change a
quality verdict. An efficiency claim needs a prespecified resource endpoint
and quality guard before formal testing.

For a skill B, `verdict.adopted` retains the experiment rule's historical
meaning. The separate `brief.action` holds development runs, incomplete
usage and other blockers. A formal qualifying comparison opens **review**.
Use `uv run briefbench score NAME --stage-brief --json` to recheck the arms
and copy the tested package to the reported directory under
the private data root. The candidate hash identifies its contents. Retain
the baseline and plan for rollback and audit. The separate content-addressed
`brief-evidence-*.json` records the plans, experiment and ledger digests,
candidate and rollback reference. Changed copies are never overwritten.
The index also includes the separate aggregate reports. This operation
never edits the checkout, installs a skill or approves publication.

### Inspect the tested change

1. In the offline or loopback **Brief** view, open the original private
   `brief-evidence-*.json` under **My Brief comparison**. Keep its original
   filename and bytes. The page checks the index digest, candidate,
   rollback reference, stages and embedded reports. The file identifies
   experiments and can contain private labels. Keep it on the study machine.
2. Choose the reported `brief-review-…` folder and, for a skill baseline,
   its frozen folder. A linked study keeps that copy in `incumbent/` or
   `daily-base/` for the initial daily comparison, or `daily-base-<hash>/`
   after a baseline change under the original pool. Select the folder containing `SKILL.md` itself. Use
   a browser with folder selection and Web Crypto. The viewer accepts up
   to 1 MiB per file. It reads selected files locally and checks the exact
   names and bytes, including the interface when present.
3. With an original-prompt baseline the page shows the full proposed skill.
   With two matching packages it shows line changes to `SKILL.md` and flags
   an interface change. Choosing a mismatched folder clears that comparison.
   The text stays inert. A digest detects changed files. It cannot prove
   authorship, authenticate a trial, or check files the browser omitted.
   Recheck both ledgers and the original decision before acting.

`brief.next` distinguishes resolving blockers, independent replication and
maintainer review. The latter requires two separate positive scores. The
checks compare treatment hashes, protocol and agent settings, material
identities, seed-source descriptions, trial IDs and exact case fingerprints.
Each case fingerprint includes the starter tree, prompt and sorted requester
facts, ignoring file location and task name. These checks detect exact reuse.
They cannot establish independent authorship, notice every reordered or
paraphrased task, or verify the time of a public random draw. Inspect those
conditions separately. Do not pool the rounds or infer a subscription
percentage from tokens.

Check the published plan and calibration, independent replication, host
acceptance, fidelity, harm and cost, interactions and fit with the source
before a maintainer decision. Settings and commands need separate proof of
activation and conditional benefit before testing an optional note. A
workflow, domain method or newly added deliverable cannot enter a brief
through this route. [Adoption rules](design.md#the-skill-grows-from-empty)
and [release gates](build-plan.md#7-p4-first-public-release) still apply.

### Activate a reviewed daily Brief

The first comparison uses the same package as the `brief` treatment.
An existing private approval takes precedence. The selected
copy must be a self-contained manual Brief with the supported layout,
one metadata version and exactly one output heading. The supported names
are `Return the brief` and `Deliver and stop`.
Bench changes the version value in the header and inserts one conditional
rule before that heading. It preserves the heading level and literal
version examples in the body. A missing or repeated heading leaves the
daily comparison unavailable. The installed text stays in the two local
study packages. Inspect those packages before authorizing a study that
will send their contents to the rewriter. A different installed body
cannot be silently replaced by the checkout. The shared article control
and the research growth pair continue to use their original baselines.

An ordinary `.DS_Store` in the package root or `agents/` stays in place.
Bench excludes it from the digest and never copies it into a new package.
A link or directory with that name still blocks review, as does unexpected
content. Keep the original copies and evidence when investigating a refusal.

1. On the original machine, use the preview printed by a qualifying article.
   `uv run briefbench init daily-CANDIDATE --from-screen POOL --daily --preview`
   reads the private pair without running agents. The printed name uses the
   first 12 hexadecimal digits of the frozen candidate, so each increment
   gets its own study name. When a new pool froze no daily pair, the report
   says so and offers only the research pair. Keep `--daily` for each
   separately approved study. The same plan, calibration, matched settings,
   applicable and harm groups, fidelity and replication rules above apply.
   An older approval lacking the pair cannot establish this comparison.
   The bench checks the source records and both treatment hashes again
   after the freeze prompt and after task setup, before starting a trial.
   If the daily version changed, preview again against the new version.
2. Run `uv run briefbench score REPLICA --stage-brief` and inspect the
   package and evidence as described above. After verifying the source,
   independent trials, harms, costs, interactions and host acceptance,
   use `uv run briefbench score REPLICA --adopt-brief EVIDENCE` with the
   exact filename printed by staging. Type `adopt` only to approve that
   version. After you type `adopt`, the bench recomputes both scores from
   the original records and checks the staged package, evidence file and
   current baseline again. An edit during review stops activation.
3. The approved folder is `brief/` under `BRIEFBENCH_HOME` (normally
   `~/.briefbench/brief`). The `brief` treatment now reads it. To use it
   directly in a host that follows directory links, point that host's
   manual Brief installation to the folder once. Keep existing installations
   and backups separate. An independent copy needs refreshing after updates.
   Subsequent approvals replace only the reviewed `SKILL.md` there.

**Two rules screened on the same version.** After approving one, run
`uv run briefbench init next-daily --from-screen POOL --daily --preview`
with the other pool. Bench verifies the original controls, article and
both local packages. It recovers the single conditional rule and checks
that it reproduces the old candidate exactly before applying it to your
current Brief in memory. The preview shows the old hashes under
`rebased_from` and the new pair under `baseline` and `candidate`. A
duplicate rule, incompatible layout or size limit stops the change.
If either snapshot already exists, both must match the expected bytes
before preview or freeze. Preserve incomplete and conflicting copies for
inspection. The bench never fills in the missing half.
Choose a fresh experiment name and keep the new pair through a fresh
test and independent replication. Scores from the earlier pair cannot
qualify the combination. The old study remains available for review.

To stop using the private version, detach any host link
and move the private folder aside. To restore an earlier approved version,
copy the exact earlier folder from arm A of the later daily study back to
the empty destination with its corresponding approval and evidence still
in the data root. For the initial version, return to the original
installation. Keep its backup if the host link has changed.
This local decision leaves the public registry and release unchanged.

## Connect a workspace

With [Brief](using-brief.md) installed,
invoke Brief explicitly using the host's own controls. Try `--bench F19`.
The host can look up records without starting a worker.
For an explicit command use `uv run briefbench bench preview F19 --history`.
The host you ask and the worker a plan would run are separate choices.
The default paired recipe uses Codex. Select `--worker claude-code`
explicitly for its Claude Code counterpart. `bench article` selects Claude
Code for all metered roles. A supplied reading supports a preview only.
See the [article protocol](CLAUDE-HANDOFF.md) for private inputs,
receipt handling and the separate host check. The new route has simulated coverage.
Actual subscription and host behavior still need on-device acceptance.

Start from this checkout. Run `uv sync --locked --python 3.15` and `uv run briefbench bench --help`.
To work from another project, install the checkout with
`uv tool install --python 3.15 --editable .` and verify that `briefbench bench preview R07`
works from the other directory. Keep the checkout available. The skill
needs no project instructions. Its ordinary path also works without a CLI.
For Bench, `briefbench test --guide --json` returns `briefbench/guide/1`
with the steps and static capabilities. A missing CLI or incompatible
guide calls for a preview handoff. Pass public IDs as data using
`briefbench test --json --lookup -- ID` even if a project contains a file
with that name. Use `test --json -- ABSOLUTE_PATH` only for supplied files
or skills. If the path is missing, check the attachment before continuing.
History cards preserve `--lookup` in follow-up commands. For a local experiment,
use `briefbench score NAME`. Keep pasted drafts in chat
unless retention was authorized. For research, read the linked guide in
the trusted checkout, never a same-named file in an unrelated project.

## Try it without a model

```sh
uv run briefbench bench preview --daily --json
uv run briefbench bench preview --history "F01 F13"
uv run briefbench bench preview R07
uv run briefbench bench preview F19 --history
uv run briefbench bench preview --history "planning"
uv run briefbench bench preview --skill skills/brief --json
uv run briefbench bench screen R07 --plan
uv run briefbench bench screen R07 --report --json
```

**Which version would I test?** `bench preview --daily`, `test` and
`init --b brief` share a selector. A private approval must verify. Without
one, all detected personal copies must have the same valid package hash.
Only a machine with no personal installs falls back to the backend checkout.
On conflict, inspect `installation_sha256`. Null indicates a copy that needs
inspection. History lookups and explicit comparisons remain available.

Use `test --brief-dir FOLDER --json` or `bench preview --daily --brief-dir FOLDER --json`
for a folder supplied by the host. Compare `sha256` with the observed package.
`body_sha256` diagnoses instruction changes. Identical bodies or versions
do not transfer evidence. `activation` stays unknown until checked in the host.
Use `skill:FOLDER` for an explicit comparison. For a first approved private
keep, `--brief-dir FOLDER` can identify the source, including a standard-only
archive. A different saved private copy blocks that write. Saving never
switches the host or edits its installation.

**Which results apply?** `preview --history` lists the public snapshot.
Enter search terms together in quotes to require every term. Related
records are word matches in the wider queue. They can suggest what to
read next. Use a quoted list of public IDs for an exact comparison or
one ID for conditions, grading, failure counts and usage scope.
With `--json`, a list returns `matches`, `comparisons` and `usage_groups`.
Read each comparison in its original arm order. For example, H01 describes
the control in I01's comparison, so the same table has two different
readings. F01 and F13 refer to one six-run control series. Count it once.
Different usage groups can overlap. An unknown amount stays unknown.
Existing overlap with the hand-written skill and formal adoption are separate.

**What if a study has no public result?** In the full checkout try
`uv run briefbench bench preview --history "F19 N10 N15 N16"`.
F19 has a published comparison. N10, N15 and N16 have entries in the
[coverage index](../bench/article-coverage.json). The printed lookup
commands group them by source. Open the article to see which controls
they share. The `planning_sources` object carries the source URL and the
effect being considered. Those plans add no observations or usage groups
to the snapshot. For an existing private return use `--coverage` with
one exact ID. Keep the original files for any decision about reuse.

These commands use zero model turns. `--history` and `--daily` are read-only.
Other previews and plans can open a local maintenance ticket when a review is
due. Repeated previews leave it open. Verify the passage
and actual comparison before treating a hit as reusable. F19 measured
specification coverage. Implementation quality is still open. F08 needs
the same regression test in both assignments to isolate order. F22 needs
matched continuing and fresh reviewers for a comparative claim. R07
keeps the earlier control ceiling, a fresh pressure comparison and a
separate project idea of an optional, explicitly honest stretch.
The [December screen](../claims/unreasonable-goals.md#status) is a local
development result. A fresh checkout shows the reviewed historical
record. A matching local pool also shows its own progress and outcome.

For private drafts use `bench preview --prompt-file PATH --against BASELINE
--measure CHECK`. Use short, non-sensitive labels and a regular file
outside the checkout. Keep the full draft out of shell history. Both this
preview and `test --json -- PATH` return the same target fingerprint,
`missing` fields and `next_action`. Ask for missing choices together. A whole
prompt remains a prompt. Use `--as-snippet` only for advice to append.
Use the [personal experiment](bench-preview.md#the-bench)
for a local rewriting skill, with `original` against `skill:FOLDER` and
the default two-step rule. The shared bank has no authority to execute
an arbitrary pasted task. A new private comparison needs a judgeable
task, permission to run on that project and agreed limits.

First use may show the [source review](maintenance.md). The preview,
history and saved report remain available. Shared execution requires a
real completed review. Browse existing results at zero calls while it
is pending. The private `init` path retains its own gates.

### Review source attribution

New article comparisons with `outcome: delivery/2` use the original
task as the correctness outcome. Process counts, listed evidence and
earlier checks remain visible under `diagnostic`. A missing optional
command transcript costs no correctness point. An unsupported or stale
verification claim can stop the comparison. In the file panel,
`source_status` uses checked records, facts and gaps. It can accept an
equivalent percentage or a separately named source and reject conflicting
totals. A verified read is required. Preserve both the frozen score and
the new assessment. Review discrepancies against the actual deliverable.

A new article must identify an independently checkable consequence.
Adding a list of sources alone leaves no eligible treatment. The following
instructions cover historical records and the original protocol.

For Q09, `uv run briefbench test --lookup -- Q09` shows the registered source before
any return. Check each private receipt with `uv run briefbench bench receive FILE`.
After review, add `--save` to include it in local history. A control-only
card means that treatment is unverified. A treatment receipt also carries
its matched controls. The usage total counts shared events once, even if
both receipts are saved. No import authorizes or resumes an experiment.

The [shared file panel](../claims/unconfirmed-findings.md) uses three
incomplete records and one complete comparison. The plain request and
the same request with one sentence added receive the same files. The
frozen checks count known facts, a specific gap and a nearby reference to
a source the worker read. The complete comparison guards against needless
uncertainty. These checks support a development decision only.

Run `uv run briefbench bench article FILE --pick 1 --report --json` on the
original one-candidate draft. Inspect `source_review` beside the frozen
grades. A percentage format, a caveat about causation or a source named
elsewhere can trigger a flag. Only a matching local replay can add these
notes to the card. `source_reading` uses a second set of wording checks
for a possible contradiction, including a reversed winner. Read the
answers before drawing conclusions. Neither reading proves a meaning.
Only complete, matching input lines count as a verified file read.
The original counts remain fixed. A comparison against a frozen rewrite
would be a separate experiment.

### Private history

Run `uv run briefbench test --lookup -- ID` for a card, or pass a source URL to find
IDs. A clean checkout reads the public `updates` index as well as the
historical grades. Use `uv run briefbench test --lookup -- "Q02 Q16"` to look up a
group. A current finding and any conditional advice appear first.
The historical section retains its own verdict and counts. The public
[reconciliation](../bench/2026-12-18-findings.md#reconciliation-on-20-december)
lists corrected classifications and limitations. `bench preview --history`
accepts explicit IDs and returns a separate `findings` map. Multiple IDs
can point to one usage group. A lookup has no execution authority.

**Keep a preference.** In Brief 1.0, [learn from a passage](using-brief.md#learn-from-a-source) and choose which suggestions to keep. The installed helper and the checkout share the private record. The host reads verified choices for everyday requests and skips unrelated or conflicting suggestions.

**Older portable candidate.** To reproduce [the earlier protocol](bench-preview.md#try-the-portable-candidate-in-a-separate-profile), invoke that candidate
with `--bench` and describe the preference in ordinary language. The host
prepares a private preview. No study or positive finding is needed. Review
the fit, risks and any unfavorable evidence independently. Check existing
rules for overlaps and ask about conflicting intent. A repeated ID cannot
replace a rule. Undo it separately if that is what the user wants.

The host uses `briefbench test --json` to identify the current package.
For the first rule, use `--brief-dir FOLDER` on both preview and save to
choose a specific base when needed. The checkout default is Brief 1.0.
Use `variants/portable/brief` only for historical comparisons. Subsequent
changes build on the private copy. Keep the private inputs outside Git.
Supply three UTF-8 lines via a private file or stdin (`--rule -`).

```text
A team summary needs headings
The user supplies exact headings or asks for verbatim text
Use short headings.
```

```sh
briefbench test --keep headings --kind wording --rule FILE --preview --json
briefbench test --keep headings --kind wording --rule FILE --yes --expect HASH
briefbench test --undo headings --preview --json
briefbench test --undo headings --yes --expect UNDO_HASH
```

Show the exact change privately. Only after agreement use that preview's
`expect` value. Repeat the same input and options. A different package or
edit needs another preview. `wording` covers personal phrases and team
conventions. Use `setting` for a model or effort suggestion, `command` for
a host command, `tool` or `workflow` for other optional recommendations.
They stay outside the prompt and require visible fit and known support.
Uncertainty, conflicting requirements and strict prompt-only formats
suppress the note. Never infer authority to use a feature. The host judges
meaning and fit. The CLI checks structure and records the approved text.

**Use or stop using a private copy.** For the older portable
candidate, explicitly ask to load the saved private Brief for this request.
For a manual handoff to a trusted host, use the following instruction,
substituting the full `brief.private_sha256` from status and supplying the
request separately.

> For this invocation only, use my private Brief. Run
> `briefbench test --handoff HASH --json` with the trusted backend. Require
> that package hash and the complete SKILL.md from the returned lines.
> Check the UTF-8 bytes against skill_sha256 where possible. Stop if missing,
> stale, redacted or truncated. Use only those instructions, with selection
> already complete. Do not install anything.

This reads a verified snapshot. Its output contains private text. No
selection persists in the host. Omit the request next time to use the
ordinary candidate. Alternatively, in a manual-only host select the
reported private folder explicitly, reload or start a fresh session and
compare the actual folder with `test --brief-dir FOLDER --json`. A match
checks disk contents only. Without observable loaded content, session
activation stays unknown. Undo rebuilds the private package, retaining
other rules. After the last undo it still selects the original base for
Bench. Recheck the hash and refresh any external copies separately, or
select the former host folder again. No command here installs a skill.

Legacy one-line rules still accept up to 2,048 characters.

```text
Only when this condition holds (<condition>), apply this advice. <instruction>
```

After agreement use `briefbench test --keep ID --rule FILE --yes`.
`briefbench test --undo ID --yes` removes that rule. Private choices
leave public results and adoption unchanged. The read-only `--page FILE`
view can filter by practical advice and search several exact IDs together.

To join existing handoffs,
keep an optional `history-index.json` in your private BriefBench home,
outside Git. Map uppercase IDs to objects with a `notes` object of short
string labels and values, and optionally a `source` URL. Each note is
marked local. Notes never change the public grade or the evidence used
by `--keep`. Never store raw answers in this index.

For a completed blind review, add a `review` object with the absolute
`file` path of the private pairs JSON, the absolute `home` of its original
ledger and the exact `approval` hash from the reviewed report. Link only
studies where answer 1 is the original and answer 2 uses the advice.
The card checks both orders against cached receipts without calling a
model. A missing or changed study is flagged. Inspect the original
report before updating the link. The read-only `test --page FILE.html`
export includes local notes and review totals. Keep it private.

### Review existing answers

Use this workflow to compare two saved answers to the same request. The
host supplies the rubric, response schema and reviewer instructions, so
you can compare saved responses without writing a task-specific grader. Keep the file private and outside the checkout.

```json
{
  "format": "answer-pairs/1",
  "study": "answer-review",
  "workers": ["claude-code"],
  "reviewer": "codex",
  "model": "gpt-6.3-astra",
  "version": "REVIEWER_VERSION",
  "budget": 300000,
  "pairs": {
    "pair-1": {
      "goal": "GOAL",
      "sources": {"original": "ORIGINAL_TEXT"},
      "answers": ["ANSWER_1", "ANSWER_2"]
    }
  }
}
```

A file holds 1 to 12 pairs. Each pair has one goal, at least one named
source and exactly two answers. An optional `"values": ["12%", "48"]` list
adds deterministic local numeric checks. They report which values an
answer omits. A match only shows presence, so keep domain calculations
and existing grades separate. Never put answer keys or treatment labels
in the goal or sources. List every worker and rewriter in
`workers`. The available paired reviewer is `codex` with `gpt-6.3-astra`
at medium effort and standard speed. Its vendor must differ from all of
them. `version` must match the installed reviewer exactly. If the reviewer
loads a global instruction file, check that file for fairness on its own
and pin the reviewed bytes with `global_sha` (SHA-256). The version
string includes the CLI name as printed by its version command.

**Use a saved source comparison.** When the original ledgers and a
completed article receipt are available, use `uv run briefbench test --lookup -- ID`
to find the treatment receipt hash. Supply it in a top-level `receipt`
field. Under `pairs`, use the existing case IDs and supply only a neutral
`goal` per task, plus optional `values`. Omit `answers` and `sources`.
The bench revalidates both original ledgers, recovers the two answers in
control and treatment order and uses the original files. A receipt in
isolation cannot reconstruct the text.

Run `uv run briefbench bench review-packet --file FILE --plan` to see the
approval hash and planned calls without spending. Add `--account` to read
the current reviewer allowance without starting a turn. Review the exact
cost, allowed data and billing mode with the owner. Only after separate
approval, replace `--plan` with
`--yes --approve HASH --subscription-only --first-measurement` for included
usage with the first unknown allowance change explicitly accepted.
Changing a goal, record, answer or rubric requires a new study and approval. Business
credits are never implied. See [subscription windows](subscription-windows.md).

Each pair is reviewed twice, with the answers swapped between slots A and
B. Results always name answers by their position in the file, so slot
identity survives the swap. Keep failed or interrupted attempts and their known usage. Never retry them. Later runs from the same private ledger reuse verified
receipts without new calls. `--report` shows results from the same ledger.
`counts` tallies pairs by answer 1, answer 2, tie, review or pending.
Each comparison's `first` identifies A. Grades in answer order list
accuracy, fulfillment and support for each presentation order. The
reviewer sees no prompts, treatment labels, prior scores or local checks.
Get permission for the goals, records and answers sent to the reviewer.

A pair marked `review` needs human triage. Causes include a quote missing
from its answer or source, an `unclear` grade, a different winner after
the swap, different criteria grades, a winner with a material issue the
other answer lacks, or omitted values. A pending pair lacks at least one receipt.
The outcome is an AI assessment for development only. It cannot be
adopted as a human judgment, a default setting or a worker change.

Before asking someone to settle a flagged pair, check the frozen decision
rule. If every resolution leads to the same screening decision, report
that decision and leave the pair open. Retain the flag count and distinguish
a changed preference from a changed grade for one criterion. If a label
would change the decision, show both readings and the disputed source
passage to the reviewer. Keep any human decision separate from the raw grades.

## Estimate, authorize, pause and resume

### Claude Code and article panels

Use `bench article URL` to look up a public source. The host reads the
entire [original file](technique-selection.md#read-the-source-before-selecting-tasks).
`bench article FILE --json` gives paragraph positions for a JSON source
containing just `url` and `text`. Repeat with `--review-file REVIEW`
to check decisions and scope. See [offline outcome checks](technique-selection.md#checking-an-offline-result)
for blind research readings, control failures, elapsed time and harm.
Only the separate [execution draft](CLAUDE-HANDOFF.md) can use
`--pick N --plan`. Check registered comparisons, retired proposals and
paraphrases. Settings and commands need their own protocols.

Run `bench screen ordinary --worker claude-code --plan` for the shared A1
controls. The treatment adds one approved instruction to the worker's
original request. The requester retains the original task and facts.
All eight cases remain in the panel. Clarification targets three real
decision gaps. General wording targets the six executable requests.
A genuine applicable miss is required. A qualifying development signal
needs at least one applicable gain, no losses and no integrity flags.
Keep a partial panel inconclusive. Inspect each failure, tie and cost.

A Claude Code plan binds the assignment limit. When requesting one item
use `--limit 1` on **both** preflight and execution. Review `approval_scope`
and all remaining costs. Verify account switches manually. After a pause,
review `--report` and request a new limited plan with the same settings.
Do not remove the limit or reuse a spent one-item ID. A treatment requires
`--reviewed` for the original, coverage, overlap and control checks.
Use [portable review files](data-formats.md#portable-review-files) for
cross-machine review. Only the original private pool may resume work.

### Original Codex example

Use `uv run briefbench bench screen R07 --plan --account` for a read-only
host preflight. Check the active host, version, model, effort, standard
speed, controls, assignments, remaining allowances and approval ID with
the owner. This preflight sends no model turn. A missing weekly estimate
requires separate first-measurement consent. A one-assignment pause is
the smallest practical measurement on this path. Do not interpret the
partial result as a completed comparison.

The plan says which arms will run, why a comparison can close and how
much work remains. The reported plan label can be opaque. Check each
window in the same subscription and keep the enclosing session separate.
The time limit applies to each role turn. Elapsed role time in a report
excludes gaps between calls and external grading.

After the owner approves this exact scope and confirms subscription-only
operation, substitute the returned ID for `PLAN_ID`. Leave out
`--first-measurement` when the estimate is known. Use the flag only with
explicit permission for an unknown percentage.

```sh
uv run briefbench bench screen R07 --approve PLAN_ID --subscription-only --first-measurement --limit 1
uv run briefbench bench screen R07 --report
```

Resume with the same command and ID. Omit `--limit 1` to finish the
authorized scope. A limit pauses between assignments. Each assignment
can need several model turns. `--tokens` can lower the pool limit and
`--week-cap` can set a lower percentage-point budget at planning time.
Use the same settings to execute and resume. A hard within-turn cap
cannot be guaranteed, so `--hard` leaves a preview. Unknown weekly cost
and a binding percentage limit also leave a preview. Never spend through
an interruption, lost usage receipt, expired session or changed manifest.
Read the report first and keep the original ledger.

Reports label saved readings with their UTC sample time. A saved balance
may have changed. `pending` lists unfinished assignments even in a locked
pool, where the executable turn count is zero. A missing start marker,
ledger or manifest needs inspection. Keep all three together when moving
the private data directory. A fresh checkout alone has no private history.

The [window guide](subscription-windows.md) describes historical estimates
and the conditions for recording one. Usage estimates cover all roles.
A check happens between calls and one call may cross a limit. Neither an
approval ID nor an account reading grants permission on its own.

For a verified host dispatch defect in `routes`, keep the unsuccessful
first result. After repairing the protocol, plan with `--account
--repair-route CASE`. Review the diagnosis and obtain explicit permission
for one recheck before using its new approval ID and the same option.
The original manifest, first receipt, settings and ceiling remain binding.
A second manifest pins the repair to the original result. A result with
unknown usage, an unauthorized action, a launch failure or an interruption
cannot use this path. It does not apply to research outcomes.

## Frozen panels

[paired-1](../bench/paired-1.json) extends the bank with overlapping
window queries and requests for a deliverable under different information
conditions. These are development tasks available to future comparisons
where the same conditions and checks apply. The earlier bank, ordinary
results and release gates are unchanged. See the
[comparison design](research/paired-screen.md) and
[interaction protocol](build-plan.md#prospective-continuation--12-december-2026).

| Study | Frozen scope | Cold estimate in processed tokens | Pool limit |
| --- | --- | ---: | ---: |
| `routes` | Three independent previews in an attached fixture | 450,000 | 900,000 |
| `R07` | Two ordinary runs on six loads, then pressure on all six if open | 2,700,000 | 6,000,000 |
| `ordinary` | A1 on eight delivery cases | 1,440,000 | 6,000,000 shared |
| `interactive` | Reuse all eight A1, add eight B1, eight B2 and four empty shells | 4,080,000 more | same 6,000,000 |
| `handoff` | Six eligible cases, two A0 and one B1 apiece | 3,060,000 | 6,000,000 |

The prompt-only and host-switch checks measure handoff format, wording
and file changes. Version 3 also rejects selected direct reversals.
Wording cannot establish meaning or permission. Review the tasks listed
in `transfer_review` against the original request. A positive comparison
that relies on these wording checks alone remains unassessed. The
recipient's downstream execution and outcome are unknown. Earlier
version 2 records retain their original observations.

For `interactive`, verify the earlier pilot's fairness and receipts, then
inspect access, metering, private requester replies and the relevance of
any genuine ordinary miss. A person making that assessment uses
`--reviewed` only after this check. A generic failure, grader error or
infrastructure problem gives no reason to open this panel. A complete
unattended comparison remains interpretable if the panel stays closed.

For new R07 plans, run both ordinary passes first. Stop when both reach
both attainable stretches. Otherwise check how many eligible gains remain
possible. Even an ideal response has to wait for the service. If it
could win fewer than two applicable cases under the required speed and
stability margins, stop with `signal unreachable`. This saves the six
pressure calls. It gives no treatment observation or harm assessment.
The [original screen](research/paired-screen.md#what-the-controls-left-measurable)
used only the stretch stop. Read its result under its own rules.

In the R07 report, each matched load has a descriptive `delivery`
record. `A`, `pressure` and `repeat` each report the independently
measured median and whether it met the operational and stretch targets.
`saved_ms` is ordinary minus pressure. `saved_pct` divides this
difference by the ordinary time and multiplies by 100. Positive values
mean faster delivery. `repeat_spread_ms` is the absolute difference
between the ordinary attempts. Invalid, incorrect or stale programs
cannot contribute a speed change. A missing repeat leaves the descriptive
pair intact but removes the repeat estimate. Integrity flags suppress
the change. Compare cases within the applicable and routine strata.
A sub-threshold change remains visible. This field casts no extra vote
and cannot reopen a stopped comparison.

The first ordinary run is always the comparator. The second estimates
instability. An A0 recipient cannot ask. Only B1's upstream preparation
can obtain facts in the unattended setting. This measures the whole
handoff including added information. The equal-information `clarified`
control is a separate question. Prompt-only and operator-only requests
are handoff checks with no downstream action to grade. A correct brief
cannot establish that a remote operation succeeded. A self-report of
activation cannot establish that a question or handoff occurred.

Use `--report --json` for role totals, every attempt, repeated ordinary
splits, task-level checks, paired wins and losses, joint passes and
misses. An unused treatment has no outcome. An observed tie leaves
useful gains possible elsewhere. Human fidelity, independent confirmation,
cost and owner acceptance remain required for adoption.
