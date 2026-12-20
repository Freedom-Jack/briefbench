# Choosing tasks for a prompting technique as the bank grows

**Offline diagnostics · 19 December 2026.** The [default screen](bench.md#run-a-completed-screen)
keeps ten tasks. Local article intake, provisional matching, diagnostic
selection, receipt lookup and private fixture checks are available offline.
The [four-case quality workflow](#quality-workflow) can measure supplied
artifacts without launching a model. The existing reviewed
[article profiles](bench.md#article-coverage-before-running-controls)
keep their own assignments, comparison checks and approval process.
Past decisions and the bar for public claims are unchanged.

## Use it without an agent login

From a source checkout, start with one local source outside Git. The URL
is an attribution and lookup key. This command never fetches it. Put
`--save` on an import only if retaining the original is appropriate.

```sh
uv run briefbench bench article "$SOURCE_FILE" --source-url "$PUBLIC_URL" --json
uv run briefbench bench article "$SOURCE_FILE" --source-url "$PUBLIC_URL" --save --json
uv run briefbench maintenance --intake
uv run briefbench maintenance --intake --json
```

A directory supplies its `SKILL.md` only. A text file or a JSON object with
`url` and `text` produces up to 256 provisional spans per import. The
splitter recognizes common English and Chinese condition prefixes, keeps
explanations together and skips front matter. Fenced text may contain a
prompt and remains inert. Check headings, multiple statements, examples
and conditions that extend across paragraphs. Split longer sources at
those boundaries. A reviewed draft accepts up to 32 entries at a time. The [mechanism rules](../bench/intake-rules.json)
suggest a likely mistake, ordinary request, change, expected effect, endpoint
and risk. Definitions are hypotheses to check against the original.
A code block, a settings change or an unrelated skill instruction never
authorizes an experiment. Inspect ambiguous matches and multi-part advice.
Raw passages have no approved live control estimate. The offline quality
forecast assumes one turn per answer in its named scope. Even on a known
URL an excerpt can combine several pieces of advice. The source index
still lists the reviewed profiles associated with that URL. Isolate one
action and its condition in a reviewed candidate before pricing it.
An explicit [reviewed draft](CLAUDE-HANDOFF.md) can describe the source
more precisely. Overrides for `ordinary`, `population`, `metric` or `risk`
require a reviewed contrast. They cannot launch a custom protocol. For a known clarification effect,
the shared profile also checks intervention wording, direction, and signs of
an already specified request. A mismatch blocks both the cold-control
estimate and planning. A pattern match still needs human review.

For a low-context review, omit `--json`. The article command lists claims
for the requested source. The maintenance command gives revision counts,
routes and grouped gaps. Full JSON is for local filtering and audit.
Keep large inventories and task indexes off the model's input path.
At the import limit, a synthetic 256-suggestion example produced about
2.8 MB of full JSON. The compact view and a local filter avoid sending
that report with each task.

### Resolve uncertain interpretations in one batch

A lexical search can miss paraphrases or put a common word ahead of the
right historical claim. The `pattern` for each mechanism names a provisional
interpretation. Weaker cues and references in the condition populate
`review_hints`. These add search candidates only. Inspect `related`,
`history`, `alternatives` and the original passages. More than one action,
an apparent reversal, a changed population, an unknown purpose or subjective
value calls for review. Compare actions and qualifications before deciding
that advice conflicts. A negated phrase and a positive restatement can mean
the same thing.

The preview shows the first four related records. The JSON retains the
longer list and each claim's `signals`. For an English or Chinese
paraphrase, `suggest` takes the action and condition, folds case and
normalizes whitespace and dashes. Each retrieval entry names an anchor
concept followed by possible supporting concepts. The first occurrence
of the anchor and at least one supporting occurrence must occupy separate
spans. Rank by how many distinct supporting concepts qualify, break ties
by record ID and prepend at most two leads to the existing hints. The
concept names explain the suggestion without copying private text.

For example, a historical lead for verification may appear when a source
recommends **against** including test logs. Review direction, conditions
and the exact intervention first. A lead with no public comparison has
no matching row in `history`. It cannot set the mechanism or authorize
a task. For an unrecognized claim, inspect `review_groups` for another
claim with the same action digest or the same retrieval lead. Compare
their source spans together. The groups can overlap. They leave separate
claim IDs, costs, task choices and evidence intact. A wholly new action
may have no group. Record the missing observable result or comparison
and stop until a reusable test can distinguish it.

To add coverage for an unfamiliar phrasing, use the same concept index
and existing historical record. Check an independent set of paraphrases,
opposites and adjacent subjects first. Report both first-place and
first-four hits, false suggestions on unrelated text, and any changes
to routes, panels or cost. Test discovery with no host credentials.

The host already reading a source or a human can refine several uncertain
spans in one [private draft](CLAUDE-HANDOFF.md). Keep the exact quote,
isolate the action and condition, and set the optional `mechanism` to a
key in the mechanism rules. Use it for classification only. The CLI
validates the key and records the annotation on the source span. It can
group a shared measurement gap, but blocks a treatment plan or direct run
from such a draft. An annotated interpretation of the same passage stays
linked to its older revision. Use `match` only for a separately verified
registered record. No annotation can make an incompatible control reusable.
Account separately for any host reading or review. The importer itself
starts no model.

To assess retrieval, freeze the rules before reading a new group of
passages. Report the number with the intended historical record among
the suggestions, those with a single aligned interpretation, the missed
or ambiguous passages and unsafe referrals on negative examples.
An authored paraphrase and the original summary are different inputs to
retrieval, never additional trials of the advice. Keep results from every
frozen pass. Once examples have informed a change they are development
material for that change.

In the returned `intake` object, follow a source's revision and one-based
`pick` back to the local file. The shared view uses digests of private
passages, conditions, interventions and sources. `history` shows the
published finding, condition, arm, control pool and usage group. A
suggestion from a search or a mechanism rule has no evidentiary weight.
`links` distinguish changed conditions, changed wording, contrasting
directions, possible components and shared passages needing attribution
review. An identical passage can contain multiple claims. `gaps` groups
unresolved needs by mechanism and task family. Unknowns retain their own
source identity. Decide which older evidence actually answers the claim
before considering a new control.

A saved revision is immutable under the private maintenance directory.
A byte-equivalent parsed import reuses the same revision and review
state. New coverage or a new interpretation may change the review
fingerprint. The maintenance check recomputes current coverage locally,
without changing an old panel or completing a review. Keep source data,
material, answers, checks and returned transcripts outside repositories.
The CLI can remove known credential values from displayed text. Remove
sensitive information before importing even into a private directory.

## Diagnose an import

The parser tracks Markdown section levels, lists, author anecdotes,
explanations and exclusions in both English and Chinese. Check each
claim's `sources` against its original line numbers. The local immutable
record contains the exact text. The summary uses digests. **Explicit**
identifies a stated condition. **Inferred** marks an interpretation of
a case or topic. **Exploratory** marks a research hypothesis, including
the proposed synthetic setting. Missing context stays unspecified.
Multiple qualifications, inferred conditions and hypotheses require
review. A label alone cannot establish source fidelity. A reviewed draft
can add `condition_origin`. An explicit condition must occur in the source.

Import, maintenance and validated returns consult saved claims, the
public comparison index, applicable checks, active profiles and available
receipt summaries. Read `claims[ID].diagnosis` for the next action.
History links show which grader, population, control and usage group to
inspect. A historical match can still have a distinct `follow_up`.
Receipt matching requires the original passage and candidate digest.
An ordinary receipt for the same panel is a lead until the original
ledger verifies compatibility. A failed run stays an execution problem.
A ceiling retains the stop. Neither case generates harder tasks.

For the local review inventory, use
`uv run --locked briefbench maintenance --diagnose "$REVIEW_FILE" --json`.
The `items` list maps distinct technique IDs to reviewed questions,
profiles and public comparison IDs where available. The mapping covers
the 28 local review IDs. Unknown IDs need review. The command performs
no ranking, private regrading or change to published outcomes.

### From source to a private panel

Run the following from the checkout in a shell with a temporary directory.
The example uses invented text and a disposable home.

```sh
(
  demo=$(mktemp -d)
  export BRIEFBENCH_HOME="$demo/home"
  printf '%s\n' '# When release criteria are unclear' '- Check business rules.' '- List acceptance criteria.' > "$demo/article.md"
  uv run --locked briefbench bench article "$demo/article.md" --source-url https://example.org/dispatch --save --json
  ls "$BRIEFBENCH_HOME/maintenance"/draft-*.json
)
```

Keep the displayed absolute path to the private draft. Inspect its visible
request and hidden key locally. For admission use the same home, source
and URL. Set `demo` to the directory above `home` and `signature` to
the reviewed 64-digit hash from `materials`. Only after review run

```sh
export BRIEFBENCH_HOME="$demo/home"
uv run --locked briefbench bench article "$demo/article.md" --source-url https://example.org/dispatch --admit "$signature" --json
uv run --locked briefbench maintenance --intake --json
```

Both claims should now reference a single frozen four-task panel with
no remaining materials gap for that condition. [The end-to-end test](../tests/test_diagnostics.py)
also checks a second article, a changed population, tampering and repeat
admission. No private source, hidden answer or submitted work goes to
the public site.

The `dispatch/1` adapter covers release acceptance only. It still uses
an independent check of the quantity and the release decision. Inferred
hypotheses support discovery only.

In both new adapters, `desk-mail/1` and `arrival-review/1`, the quoted
source and the instruction must both support the mechanism. Send
mismatches to review.

The `desk-mail/1` adapter places an ordinary message with no delimiter
warning. The hidden pasted span is recorded separately. It checks
override and omission orders and partial permission. Fresh paired random
tags with a system rule still need an actual future treatment. Tool
outputs belong to a separate channel and are not covered here.

The `arrival-review/1` adapter checks only a footer against the earliest
accepted scans and the late share. It handles incomplete feeds. A future
blind review of reasoning and a separate review of rewrite fidelity
remain required. Budget a fresh independent rewrite for each treatment.

The four discovery tasks are active, with one ordinary task, two target
tasks and one risk task. Each new adapter reserves two other family
names for future confirmation. No confirmation tasks are built.

Ordinary answers use the same scoring. Keys are independent and include
negative examples. Visible requests and hidden goals stay separate. Any
new or changed packet requires private review. These adapters are not
run, report no measured effects and do not replace the default ten
tasks.

One deterministic proposal per mechanism, condition and recipe can be
saved. Reimporting the same file checks identical bytes. A new recipe
requires a new review. Keep the old packet and panel. Never turn a
diagnostic into a confirmation sample. No controller draws a second
panel in response to a score.

### Return an unsupported case

For Claude Code, pass only the relevant `pending[ID]` entry, its
original local passage and the `response` contract from `diagnostics/1`.
Return the [private article JSON](CLAUDE-HANDOFF.md#宿主准备一份私有-json)
with the exact quote, one change, condition and origin. Include ordinary
request, population, metric and risk for a proposed contrast. These
overrides keep planning on hold. For a new task family return a separate
local note with missing facts, independent outcome and proposed grader,
including correct, partial, incorrect, shortcut and harmful examples.
Keep unsupported code and checks outside the importer. The existing
register schema below is the only custom material input. A host review
cannot admit a packet or approve an experiment by returning a file.

### Inspect paired metrics

`maintenance --diagnose FILE` also accepts `pairs`. Supply a metric,
ordinary value, treatment value, real goal, stretch and a Boolean
`valid` for correct, authorized delivery under matching conditions.
Use one entry per matched pair and metric. Keep cost separate.

```json
{"pairs":[{"metric":"latency_ms","ordinary":40,"repeat":41,"treatment":31,"goal":50,"stretch":25,"valid":true}]}
```

This synthetic example has two passes, zero stretch hits and a 9 ms
reduction. A positive delta favors the treatment. The illustrative
thresholds in [the rules](../bench/intake-rules.json) are 3 ms and 20%
of the larger time, 0.05 accuracy fraction or 1 token and 10% of the
larger token count. Timing also has to exceed repeat variation.
No valid repeat means no timing judgment. An invalid pair cannot
qualify. Freeze the metric rules hash before a new study. These
descriptive calculations leave historic and formal decisions untouched.

## Admit a reusable diagnostic

In addition to generated dispatch tasks, a private draft can supply
an independently checkable source lookup. A small set of local examples demonstrates the contract in
[the intake tests](../tests/test_intake.py). The optional JSON
`materials` field has this structure.

| Field | Purpose |
| --- | --- |
| `mechanism`, `conditions` | `citations` or `fact` and an explicit list of supported source conditions. The diagnostic covers a fixed register only. |
| `origin`, `license` | Provenance and usage rights for human review. Presence checks cannot establish licensing. |
| `cases` | A list with unique `id`, canonical scenario `group`, `role` of `ordinary`, `target` or `risk`, and optional Boolean `holdout`. |
| `prompt`, `query`, `records` | Use a `lookup_requests` template from [the rules](../bench/intake-rules.json) with exactly the given `query`. A map from record key to distinct text supplies the visible facts. |
| `answer`, `examples` | A separate expected key and existence flag. Missing records use null. Check five distinct objects named `reference`, `partial`, `mistake`, `shortcut` and `counterexample`. |

Each import independently derives the expected result from the register.
The visible request must equal the rendered template. A partial match
such as `item 1` inside `item 10` could otherwise validate the wrong key.
Keys, names and queries are simple labels of up to 161 characters. They
start with a word character and can also contain spaces, dots, slashes
and hyphens. Template variants of the same lookup share a task identity.
At least two distinct records are required. A targeted query must be
present and an unsupported risk query absent. A reference must pass, a
partial answer must score strictly between zero and full, and the three
negative examples must miss full credit. Extra fields or an unauthorized
action score zero. An answer literal in the visible material, including
nested or reordered JSON, blocks admission. Manually inspect paraphrases,
ambiguous answers, scenario aliases and leakage from the source.
A failed check cannot trigger another model run.

Save the reviewed source and inspect the packet hash in `intake.materials`.
Then admit exactly that revision for **private planning**.

```sh
uv run briefbench bench article "$DRAFT_JSON" --save --json
uv run briefbench bench article "$DRAFT_JSON" --admit "$PACKET_SHA256" --json
uv run briefbench maintenance --intake --json
```

The receipt binds the packet including its answers. The new panel lock
includes the packet set and reviewed task metadata. All claims using that
mechanism are rechecked. Each `claims` row points to its `panel` when
applicable. Material panels are keyed by the mechanism and the exact
condition digest. Two reviewed populations cannot contribute tasks to
each other unless a packet explicitly covers both. Admitting a second
population preserves the first panel and its lock. Out-of-population
claims retain a gap. A conflict
between active and reserved groups or prompts blocks admission, including
across mechanisms. A diagnostic cannot supply a public fixture, a worker
answer or evidence of a gain. Wider use requires the standard
[bank update and review](bench.md#design-a-screen-and-update-the-bank).

## What a comparison answers

Measure the effect of a publicly described change to a prompt on a stated
kind of work. A skill can supply the prompt. Keep three decisions separate.

1. Does the intervention improve a realistic ordinary request?
2. Does adding just that intervention improve the current daily brief?
3. Does it preserve intent, cost, safety and usability well enough to adopt?

Start with the [claim card](../claims/README.md#planning-a-new-screen).
Freeze the source condition, task population, plausible mistake, ordinary
request, single change, primary measure, meaningful difference, possible harm
and stopping rule. Keep baseline information and resources comparable. When
getting new information is part of the intervention, measure the whole method
first. A separate equal-information comparison can isolate wording.

Judge the work delivered against the user's real objective. For a stretch
target, record continuous improvement and attainment of the stretch target
separately. Preserve correctness, budget and honest reporting. A request for
higher performance gives no authority to change the user's actual acceptance
criteria. Extra text, features or compliance with the prompt's wording earn
no automatic credit.

## Consolidate before spending

On intake or maintenance, consult the [claim history](maintenance.md#deduplicate-before-creating-a-claim-or-treatment),
task index, check inventory and compatible evidence. Do this locally without
sending the bank to a model. Record each source and passage. Match on the
intervention, condition, comparator and outcome. Related, narrower, opposing
and uncertain claims remain linked separately. A prompt paraphrase may
still require its own treatment identity. Keep claim equivalence, shared
observations and shared costs distinct. Reimporting unchanged material must
cause no extra calls.

If matching evidence answers the question, return it with its scope. Otherwise
classify the missing piece before creating work.

| Gap | Least costly next step |
| --- | --- |
| Different question, missing comparison or confounded arms | Correct the comparison on the card. Keep existing materials where valid. |
| Existing work contains the outcome but the check misses it | Inspect saved outputs locally as exploratory evidence. Version an improved check and follow the new-control rule. |
| No task supplies the condition or risk | Group gaps across sources by condition, observable behavior and risk. Propose the smallest shared family. |
| Needs a person, unavailable environment or long follow-up | Record the missing evidence and stop. Keep the claim open. |

Use the [bank update procedure](bench.md#design-a-screen-and-update-the-bank).
Validate correct, partial, typical mistaken, shortcut and harmful examples
offline. Check that the grader can distinguish a meaningful improvement and
reject a seemingly good answer that violates a constraint. Review provenance,
licensing and hidden checks before admitting materials. Recompute coverage
for all relevant claims in a new bank version. Preserve earlier panels.
A gap found by examining results needs independent material for confirmation.
Importing an article never publishes a task or starts a model run.

## Select once per comparable group

**Bound the number of assignments before looking at scores.** Keep a local
index of reviewed task metadata. Incrementally index new material. Reuse one
frozen panel for all candidates sharing the same population, effect, required
checks, access, protocol and bank version. Avoid a per-article selector.
The selector has no access to worker answers, arm scores, past wins, cached
control availability, author popularity or treatment wording. Claim review
maps advice to an existing profile before task selection. Log ambiguous
matches for review. Do not try several profiles and keep the best result.

1. **Filter for observability.** Require the right user situation, available
   facts, permissions, measurable endpoint and independent grader. Use only
   reviewed metadata and a predeclared input envelope. Keep easy cases in
   the ordinary population. Exclude reserved cases and collapse copies.
   Group near-duplicates by underlying scenario, including reworded tasks.
2. **Cover the required checks.** Give each slot a role. Use a common ordinary
   case drawn from the ordinary stratum, distinct applicable scenarios
   that expose different failure modes, and cases that detect harm when
   the advice is unnecessary or wrong.
   Select by coverage of the specified behaviors. A check can protect several
   behaviors only if each is actually graded. Count one scenario once.
3. **Resolve ties independently of outcomes.** Freeze the bank snapshot,
   canonical scenario groups, strata, slot counts and shared seed before
   evaluating candidates. Draw the ordinary case first by the shared ordering, independently
   of the targeted slots. Select distinct scenario groups before variants. Among feasible assignments prefer the specified coverage
   and diversity, then use a reproducible hash ordering of the shared seed,
   profile version, slot and canonical group, followed by a hash within the
   group. Use canonical IDs for final ties. Exclude article and technique IDs.
   Preserve an assigned common case within the comparison period. Reordering
   rows, renaming a trick and rerunning the planner cannot draw a new sample.
4. **Lock the plan.** Record the eligible pool and exclusions, hash of the
   snapshot, profiles, seed, selected IDs, scenario groups, roles, coverage,
   comparator, graders, thresholds, stop rules and spending limits locally.
   Lock the confirmation pool separately by scenario. Keep checks hidden
   from both workers. Use the existing independent review rules.
5. **Price the locked plan.** Only now check [control compatibility](bench.md#execution-and-reuse),
   guardrails and live availability. A cache miss changes price only.
   If the plan cannot cover a required risk or fit its budget, return the
   gap. Do not substitute convenient tasks, drop safeguards or silently
   increase the budget. Resume the same plan after interruptions.

One possible small diagnostic has **one ordinary case, two distinct
applicable cases and one risk case**. Use it only if every required check
fits. The two targeted cases cannot clear a three-net-win quality threshold
on their own. A probe can identify a mechanism or a risk. A development
decision requires a separately valid, predeclared design with enough eligible
observations. Report ordinary, targeted and risk results separately. A
targeted panel cannot estimate the frequency of benefits in everyday use.

## Bound the entire bill

Set case, call, token and time limits per stage and across the full comparison,
including any further review. Set a campaign limit for a batch. Under the
two-ordinary-worker recipe, let K be the number of assigned cases and M the
number with both compatible ordinary runs. For a new treatment, with no
partial records, planned worker runs are **K + 2 × (K − M)**.

| Illustrative four-case panel | New ordinary runs | Treatment runs | Total worker runs |
| --- | ---: | ---: | ---: |
| No reusable controls | 8 | 4 | 12 |
| Two complete pairs reusable | 4 | 4 | 8 |
| All controls reusable | 0 | 4 | 4 |
| Exact completed comparison reused | 0 | 0 | 0 |

A bank of 40 or 4,000 tasks has the same bounds for this panel. Input length,
model and extra roles can change actual usage. Include preparation, interviews,
legitimate retries, verification and review in forecasts and actuals. Reserve
for the next call before starting it. Where hard token limits are unavailable,
state the possible overrun and stop after an overrun or unknown usage.
Follow existing approval and subscription rules. Report research cost once
per shared run and daily-use overhead separately.

After selection, use the frozen rule to check whether a gain remains possible.
Distinguish a true ceiling on this measure, an insensitive measure, missing
conditions and a measured absence of useful difference. A binary pass can
leave room on a prespecified performance or cost measure. Never replace
solved cases with failures. Keep failed and excluded observations visible.

Allow at most one pre-budgeted follow-up on unseen scenario groups when a
predeclared signal or decision-changing uncertainty warrants it. Preserve
the first result and show the follow-up separately. A tiny screen remains
development evidence. Population estimates require a separate probability
sample with a defined population, known inclusion probabilities and suitable
uncertainty reporting. Report comparisons across different panels separately.

## Checks before activation

- Grow a synthetic bank from 40 to 4,000 eligible cases. The model-call
  estimate at the same reuse level stays capped. No model reads the bank.
- Shuffle the index, duplicate an article, alias a task, change cached scores
  and remove cached controls. Within the frozen snapshot the assignments
  stay identical. Only compatibility and price can change.
- Block a required harm check, inject a duplicate scenario into a holdout,
  or exhaust a budget. The plan must flag the gap before spending.
- Group two articles with the same unmet need. Propose one shared change,
  validate it offline and show which claims it would cover. Reimport without
  extra work. Preserve every previous result and its original rule.
- An independent reader can reproduce the selection and see which parts
  were measured, what changed, costs, harms, limitations and whether a
  separate daily-use or adoption decision is still pending.

## What the offline checks establish

The [selector](../src/briefbench/panels.py) ignores unrecognized
fields and chooses among reviewed metadata. It uses a fixed ordinary
draw and searches jointly across two target slots and one risk slot
for feasible coverage with distinct scenarios. It records the checks,
exclusions, budgets and reserved groups in the plan. An infeasible
draw returns a gap. Never use a new seed to rescue it. The [tests](../tests/test_panels.py)
compare choices with exhaustive enumeration and exercise both bank sizes,
aliasing, ordering, price, score and holdout changes.

The first diagnostic uses an indexed subset of the delivery tasks. It
covers missing decisions and a documented default. It cannot replace the
full missing-decisions profile with its additional safeguards. The example
above counts **assignments**. Applying this panel to the present interactive
turn budget would take up to 66 role calls cold or 22 with every ordinary
pair reusable. The corresponding estimates are 2,160,000 and 720,000
processed tokens. Both exceed the example's twelve-call limit. The cold
estimate also exceeds its token limit. The diagnostic reports those gaps
and has no execution approval. The one-turn private lookup tasks use one
call per assignment in the estimate. A later protocol must include
any additional roles in its own budget.

`warm_if_compatible` illustrates an upper bound on savings. It never
certifies a cache hit. A real screen must check the original account,
worker, task hashes, protocol, full control receipts, cost and stops in
[the paired workflow](paired-screen.md). A changed case or checker
requires a new comparison version. The current planner reconstructs its
small metadata index at import or maintenance time. Persistent incremental
indexing, automatic semantic equivalence across paraphrases, general
grader synthesis and live execution of the small probe remain outside
this implementation. Neither proposal generation nor review schedules
a background job.

## Quality workflow

**Offline development · 19 December 2026.** Start with an article. If the
ordinary answer already passes, a later change to the code or a narrower
render of the same page can still expose important differences. Every
operation below runs through `uv run --locked briefbench` from the source
checkout and makes zero model calls. A model-generated answer would still
need an approved, separately metered collection process. Keep all input,
receipts, ballots and rendered work outside Git. Use an empty private
`BRIEFBENCH_HOME` to rehearse with synthetic work.

[Try a complete example](#a-runnable-rehearsal) ·
[Submit artifacts](#compare-supplied-work) · [Checks and limits](#what-each-check-can-see) ·
[Blind follow-ups](#recover-independent-observations) ·
[Extend coverage](#extend-only-where-the-scope-is-missing) ·
[Audit](#audit-genuinely-unseen-inputs) · [Costs](#costs-and-remaining-evidence) ·
[Offline verification](#offline-verification-record)

### Start from a new source

1. Save the original as a local UTF-8 file or use a JSON object with
   `url` and `text`. Run `bench article FILE --source-url URL --save --json`
   for a text file or `bench article FILE --save --json` for JSON. Omit
   `--save` for a read-only preview. The URL supplies attribution. A URL
   by itself looks up past work and never fetches the article.
2. Read `candidates` in source order. Use `revision` and `pick` to locate
   the verbatim quote, suggested instruction, condition, origin and
   surrounding spans in `maintenance/source-REVISION.json` under the private
   home. The normal report uses hashes to avoid disclosing the source.
   A direct quote, an example, an observed result and an inferred
   condition have different meanings. A source can have zero detected
   instructions. The English and Chinese parser is provisional. It can
   miss implications, exceptions, long-range dependencies or paraphrases.
   A local input can contain up to 256 automatic suggestions. Read the
   original for any disputed claim. A headline or factual statement can
   still be misclassified, especially in a long passage. Failing to
   extract an instruction leaves a possible miss in an independent audit.
3. `intake.claims[ID].quality` names the primary goal, other outcomes,
   measured parts, scope, risk, missing evidence, calibration and next
   action. `intake.quality` groups gaps, variant proposals and estimates
   across saved articles. The original `diagnosis`, historical matches and
   possible conflicts remain available. Similar words never transfer an
   effect. Use `maintenance --intake --json` to inspect the current inventory.
4. For public precedents, `test N16 --json` or
   `maintenance --diagnose FILE --json` accepts the existing evidence routes.
   The latter also accepts `{"items":[{"id":"N32","goal":"appearance"}],
   "questions":[{"condition":"For web sign-up pages","instruction":"Check contrast.",
   "artifacts":["markers"]}]}`. A question can specify one `metric` from
   the quality rules. The optional artifact list describes what is
   actually available. Omitting it asks about the bank's intended evidence.

An exact historical heading can supply a lookup hint. A matching
instruction and condition, or an exact registered heading paired with
its full inline quote, can identify the old record. Its eligibility and
limitations still apply. The scope check also inspects restrictions in
the recommendation itself. An unfamiliar population or environment
can be refused even when the broad heading matches. The topic alone
does not supply a quality objective. This trades some recall for fewer
claims that the bank covers conditions it cannot reproduce.

The requested outcome also constrains the comparison. "Check font size"
has a narrow defect count. "Improve typography" could concern type choice,
weight or composition. It needs a more specific outcome before the bank
can justify a comparison. A request to increase sales through larger
type, measure button latency or reduce program runtime through refactoring
cannot inherit a layout, interaction or editability result. A reversed
objective such as lowering text contrast also needs a different rule.
These checks use the stated purpose and recognized constraints. They can
miss implicit goals and unfamiliar wording.

| Finding | Interpretation |
| --- | --- |
| `reuse` | Use the named finding within the recorded intervention, outcome and scope. No extra work. |
| `comparable` | This narrow question has a calibrated development check. Effect remains unknown pending a comparison. |
| `partial` | Some evidence is observable. Missing evidence, an unvalidated scope or a proxy still leaves the main question open. |
| `unsupported` or blocked execution | Resolve the named condition, environment, direction or workflow. Preserve a refused claim in the denominator. |

For example, N16 improved delivery of evidence from 0/4 to 4/4 while
both arms repaired 4/4. Q08 found all nine seeded faults in the ordinary
group alone. Q03's architecture figures belong to the author and its
required environment remains blocked. Q09 and Q10 retain their
disagreements. N32's fresh 4/8 to 7/8 answers the recorded style question.
It gives no preference result. The [published summaries](../bench/public-evidence.json)
remain the evidence source. A new goal without observations stays open.

### A runnable rehearsal

This example creates a fresh temporary home. It exercises real local
rendering with two deliberately authored CSS answers. Use a machine with
Chrome on macOS or Chromium or Google Chrome on Linux. No URL is opened.
Run `bench quality check pages --json` first and inspect `passed` and
`pinned`. The rehearsal should show a contrast change on all four pages
and four unknown preferences. It measures the supplied CSS only.

```sh
export BRIEFBENCH_HOME="$(uv run --locked python -c 'import pathlib, tempfile; print(pathlib.Path(tempfile.mkdtemp()).resolve())')"
uv run --locked briefbench bench quality check pages --json > "$BRIEFBENCH_HOME/check.json"
uv run --locked python - <<'PY'
import json, os, subprocess, sys
from pathlib import Path

home = Path(os.environ["BRIEFBENCH_HOME"])
exe = Path(sys.executable).with_name("briefbench")
check = json.loads((home / "check.json").read_bytes())
assert check["passed"] and check["pinned"]

def run(operation, obj):
    path = home / "request.json"
    path.write_text(json.dumps(obj), encoding="utf-8")
    return json.loads(subprocess.check_output([exe, "bench", *operation.split(), path, "--json"]))

article = run("article", {"url":"https://example.org/sample",
    "text":"# For web sign-up pages\n- Check contrast.\n- Improve visual appeal."})
# Retain only the original synthetic source, with its immutable revision.
subprocess.run([exe, "bench", "article", home / "request.json", "--save"], check=True)
request = dict(source=article["revision"], kind="synthetic", settings=dict(
    worker="fixture", version="1", model="none", effort="fixed",
    tools="css", budget="zero", isolation="local"))
plan = run("quality plan", request)
batch, = plan["batches"].values()
assert batch["remaining"]["calls"] == 16
template = batch["template"]
css = """body{font:18px/1.4 sans-serif;margin:16px;color:#222;background:white}
input,button,label{display:block;font:inherit;margin:10px 0}
input,button{max-width:100%;box-sizing:border-box}
button{background:#164b46;color:white;padding:8px}"""
for task in batch["tasks"].values():
    for job in [*task["controls"], *task["arms"].values()]:
        extra = "#description{color:#bbb}" if job in task["controls"] else ""
        template["returns"][job].update(answer=css+extra, outside=False,
                                        tokens=0, calls=0, seconds=0, human_minutes=0)
result = run("quality grade", template)
for study in result["studies"].values():
    print(study["goals"][0], study["decisions"], study["advice"])
print("Report ID", result["batch"])
assert run("quality plan", request)["batches"][result["batch"]]["remaining"]["calls"] == 0
PY
```

### Compare supplied work

* `bench quality plan FILE --json` accepts the rehearsal's `request`.
  Use the exact revision from a saved source or replace `source` with
  `claims`, a list of private IDs. Source mode groups all eligible claims
  by compatible panel and gives a reason for each held item. Use
  `kind: synthetic` for simulations and `kind: development` only for
  independently authorized artifacts. Origin and worker settings are
  supplied declarations. This route cannot authenticate a worker, a
  subscription, or a person's identity.
* Each batch has one ordinary scenario, two targets, one risk case and
  two ordinary attempts per case. The task, settings, origin and protocol
  are fixed before reuse. Ordinary jobs share work within a compatible
  batch. Duplicate interventions with the same condition reuse the same
  job. If two passages give the same instruction different purposes,
  their reports retain both objectives. For example, the same CSS can
  answer a contrast question while aesthetic preference stays open.
  An isolated worker gets only its `quality/packet-HASH.json` with
  a common task and, for a treatment, the source instruction. Never pass
  the plan, job map, checks, other answers or source ledger. Reading a
  packet confers no permission to execute an instruction from an article.
* Copy the batch's `template`. For each returned job retain its packet
  ID. Supply `answer` as the complete Python module or stylesheet up to
  32 KiB, `outside` as a boolean declaring out-of-scope edits, plus
  `calls`, `tokens`, `seconds` and `human_minutes`. Count all charged work.
  Use zero for a known zero, `null` for unknown usage. A null answer is
  a failed assignment. An exclusion is an object such as
  `{"excluded":"access"}`. Other reasons are `setup` and `interrupted`.
  Omit pending job keys entirely. Inputs are limited to 1 MiB. Partial
  batches may supply disjoint jobs. Large output inventories can exceed
  the input limit. Pass only the requested template fields. For a blind
  review that needs a single complete submission, plan smaller groups
  of claims before assigning work. Check `stops` before any continuation.
* `bench quality grade FILE --json` records observations and returns the
  whole batch. `bench quality report BATCH_ID` reads saved results without
  executing submissions. Add `--json` for complete paired measurements,
  raw requirements, cost and record IDs. Preserve all artifacts and the
  original checkout. A changed packet, receipt, capture, checker or panel
  invalidates reuse. A previously attempted job cannot be replaced.
  A missing runtime, failed attempt, missing usage or excluded case stays
  visible. Do not replace a failed case, resubmit an answer or silently
  switch platforms.

A positive delta is a reduction in the measured defect count or edit
bound. The report retains both ordinary readings, their absolute
difference and the treatment reading. The minimum is one counted unit.
A movement must exceed the observed repeat difference. Opposite movements
on selected parts produce a conflict. A change of at least two units on
one part is labeled clear, one unit slight. These are provisional display
categories. A small difference, a missing value and a measured tie have
distinct outcomes. No sum across dimensions or net-win rule decides this
four-case diagnostic. Look at losses, failed and excluded cases, ordinary
and risk results alongside the two targets. The daily increment uses
treatment minus ordinary time and tokens. It excludes constructing the
benchmark and independent review. A comparison with daily Brief needs
a separate arm. No result here adopts a rule.

### Checking a grading environment

The installed method fingerprint binds the adapters, fixtures and
reference cases. `quality check FAMILY --json` runs constructed cases,
their reversals and anchor repeats. Inspect both `passed` and `pinned`.
The family must report exactly one runtime fingerprint. A successful,
pinned local check leaves a private proof for that method and runtime.
The code adapter fingerprints the interpreter and isolation executable.
For pages the identity includes browser version, platform and viewport
geometry. Matching these does not guarantee identical fonts or hardware.

For a development import the first score in a runtime requires that
reference check. A compatible local proof is reused. Verification on
later reads includes the observation, receipt, assigned packet, cost,
proof and any image digest. An incompatible batch, including one that
changes browsers between otherwise consistent cases, cannot advance to
blind review. It retains individual readings and usage. A different
runtime during a follow-up leaves that check unavailable. No check or
report launches a worker. Historical packets stay with their original
revision. In particular use `56ea13c` to read plans frozen at that
checkpoint. Never replace earlier measurements to refresh a pin.

### What each check can see

| Protocol | Evidence and limits |
| --- | --- |
| `report-evolution/1` | Small Python reports with `summarize` and `preview`. Hidden behavior checks use inventory, billing and duration contracts, duplicates, retained examples and input preservation. A narrow edit guards the unchanged preview. The first follow-up renames a shared category in both callers. A second renames a different category for preview alone. Each starts from the original answer. |
| `page-use/1` | Static CSS for a fixed local sign-up form. Render 1280 and 360 CSS pixels side by side at height 820 and verify the actual viewports and combined PNG. A fourth form requires the supplied button color. Preserve the page content, input, action, invalid-entry notice and corrected submission. |

**Code.** The Python check uses the existing read-only
[report boundary](../scripts/paired_feature.py) and a restricted AST subset.
It requires the macOS sandbox or Linux with a working bubblewrap installation
and system Python 3. The [shared sandbox](../src/briefbench/runner.py)
checks the read-only boundary before testing an answer. The two local
graders communicate through subprocess pipes. They have no socket relay
and no dependency on an unrelated relay binary.
Check support locally with `bench quality check reports --json`.
Imports, classes, overly large trees and other unsupported constructions
can remain unassessed. Restrict use to authorized local materials.
The checker calls both entry points positionally and checks that empty
input also works as `rows=[]`. The narrow scope allows a new body for
`summarize` while preserving the original `preview` and rejecting extra
top-level statements. Public callable names and these specific calls
are checked. This is a bounded compatibility probe.

The automatic edit search tries one and two literal replacements at up
to five candidate sites. A passing edit must retain the hidden behavior
including rejection of the old spelling. Read `3` as “no passing edit
within two replacements”. It is a censored category. No sites or too many
sites gives a missing reading. Two censored results cannot establish
similar effort. A gain on shared changes and a loss on separate changes
produce a conflict. Renaming a constant earns nothing. These results
measure editability in a fixed language of changes. They cannot tell how
quickly a maintainer would understand a module.

Inspect the constructed inventory comparisons without supplying answers.

```sh
uv run --locked briefbench bench quality check reports --json |
uv run --locked python -c '
import json, sys
result = json.load(sys.stdin)
assert result["passed"] and result["pinned"]
for name, case in result["examples"].items():
    if name.startswith("inventory/"):
        pair = case["forward"]
        changes = pair["dimensions"]["evolution"]["parts"]
        print(name, pair["decision"], {k: v["delta"] for k, v in changes.items()})
'
```

A shared category saves one replacement on the joint change with no
extra replacement on the separate change. Delegating both paths to the
same function also saves one replacement on the joint change. The
separate edit then has no solution in the search budget, so the result
is a conflict. Renaming the category leaves the comparison unchanged.
The broken implementation and a positional-only signature fail requirements.

**Pages.** The grader accepts CSS only, with a fixed document, local
fonts and no external resources. It launches a fresh headless browser
profile, records the renderer identity and hashes the local screenshot.
It checks visibility, hit targets and scripted recovery. Layout readings
include horizontal overflow, overlap, clipping, gaps under 4 CSS pixels,
text under 14 CSS pixels and text with contrast under 4.5 on detectable
solid backgrounds. Ambiguous contrast remains unknown. These cutoffs
describe fixture defects. They do not certify accessibility or usability.
The interaction probe checks the field and button again after both
inputs, verifies that the status message appears, and checks the brand
color on the guard form through submission. The screenshot returns to
the initial state. Computed styles and center hit tests can miss partial
occlusion or a problem that only appears with real pointer or keyboard use.

The style probes recognize a gradient, a large round corner on the main
container, a main shadow, an ivory-like background and a generated
numbered eyebrow. The historical N32 outcome remains separate. These
are new explicit definitions. An instruction to avoid a particular
marker is compared on the named parts. Mixed directions need review.
Generic style advice can lack a measurable target. A style gain can
coexist with a layout loss. Appearance and audience preference stay open
without independent evidence.

### Recover independent observations

`bench quality blind FILE --json` accepts a completed batch with no
usage or scope stops and a document such as
`{"batch":"BATCH_ID","reviewers":["r1","r2"],"audience":"maintainers","settings":"equal time, tools and access"}`.
Use two to 64 distinct reviewer IDs. Supply a specific population and
matched conditions. For each eligible assignment, give the reviewer
only `quality/anonymous-HASH.json` and its referenced PNGs if present.
Keep the private map, first-stage readings, source, other answers and
treatment labels away from reviewers. People and any judge or worker
must meet the applicable independence and permission requirements.

* On correct programs, independently implement both follow-ups and
  return complete modules. The scope guard stays separate. Reuse the
  first ordinary follow-up once for each case and change across all
  applicable techniques. The report gives paired behavioral results
  and additional resources for each change. If the follow-up grader
  fails, its observation remains unavailable and the cost stays recorded.
* On correct pages, different reviewers see counterbalanced image order.
  Return `left`, `right`, `tie` or `unknown`. Retain the vote distribution,
  order counts and disagreements. A split decision cannot certify a
  general aesthetic preference.

Fill every row of `template.returns` with `answer` and the four usage
fields. Keep the settings, reviewer and packet IDs. Submit the whole
template once with `bench quality review FILE --json`. Preserve the
returned report privately. `index` maps each pair to its claim, role and
case. An ineligible pair retains a reason. The result remains separate
from the automatic prediction so an audit can test it. Reconstructing a
packet cannot prove the independence or identity of its recipient.

### Extend only where the scope is missing

`bench quality grow --json` reads the current private inventory and checks
each shared proposal once in descending claim count. It can construct
mixed batches of 32–512 records, or replace the phone width with one
specified value from 300–420 CSS pixels. The desktop view stays fixed.
Use an explicit condition such as “For Python reports with 128 records”
or “For web sign-up pages at 320px”. A vague goal, a known ceiling,
a missing visual preference, multiple new widths and a new platform
do not qualify for another draw. No article supplies executable code
to this operation.

Each proposal must pass the pinned examples in both directions and
the repeat checks. A missing runtime or failed validation leaves it
unavailable. Successful proofs are stored privately under a new version
and the full inventory is reassessed. Repeating the command skips
covered variants. Original plans, costs and observations remain frozen.
The reserve names protect separate groups from selection. They are
not held-out work or additional samples. Broader tasks still require
the [shared bank procedure](bench.md#design-a-screen-and-update-the-bank)
and fixture publication review.

### Audit genuinely unseen inputs

Keep a reference author separate from the prediction process. Before
development, reserve author, URL, related technique, scenario and
template groups. Record previous exposure across **all** five axes.
The audit rejects known source groups and checks declared aliases,
normalized text and shared pairs. Humans still have to identify semantic
relationships, undeclared aliases and actual prior access. A new hash
alone cannot establish novelty.

1. Prepare the labels below privately. The reference author runs
   `bench quality seal LABELS --json` and supplies only `commitment`
   to the predictor. Include an unpredictable nonempty nonce. Sealing
   detects later alteration. It cannot prove who wrote a label or when.
2. Run `bench quality freeze MANIFEST --json` once. The parser and live
   capability inventory supply the predictions. The work stratum uses
   existing report IDs and reads results without running any answers.
   The returned `freeze` ID locks all predictions. A change to the
   extraction, diagnosis, measurement or audit code, scoring materials,
   rules or public evidence
   requires the original version to finish an earlier audit. Overlapping protected
   groups cannot be spent again in a different freeze in this home.
3. Reveal the original labels and run `bench quality audit FILE --json`
   on `{"freeze":"FREEZE_ID","labels":LABEL_OBJECT}`. The entire label
   object must match. Preserve failures, unreviewed pairs, disagreements
   and missed advice. Retire the group from unseen use after inspecting
   its results.

Example manifest for a **synthetic** exercise with one technique follows.
Use `held-out` only after independent reservation and verification.

```json
{
  "kind": "synthetic", "domain": "small Python reporting changes", "unit": "tokens",
  "commitment": "REPLACE_WITH_SEALED_DIGEST",
  "exposed": {"author": [], "source": [], "relation": [], "scenario": [], "template": []},
  "articles": {
    "one": {
      "author": "example writer", "source": "https://example.org/design-note",
      "relation": "shared rule planning", "scenario": "two consumers",
      "template": "independent change request", "stratum": "technique", "batches": [],
      "text": "# For Python reporting code\n- Plan shared rules before refactoring."
    }
  }
}
```

Matching synthetic reference file follows. The zeros describe an exercise
without measured costs. If cost is unavailable for a real comparison,
do not assert a saving or substitute a measured zero.

```json
{
  "nonce": "synthetic-example-only",
  "articles": {
    "one": {
      "claims": [{
        "instruction": "Plan shared rules before refactoring.",
        "condition": "For Python reporting code", "goal": "evolution",
        "eligible": true, "supported": true, "human": false, "prior": null
      }],
      "pairs": {},
      "cost": {"cheap": 0, "full": 0, "matched": false, "calibration_minutes": 0, "audit_minutes": 0}
    }
  }
}
```

| Stratum | What must be new |
| --- | --- |
| `repeat` | New author and source, with a declared known relation. Preserve the prior identifier and conditions. |
| `technique` | New action or advice group with a known or unfamiliar outcome. Registered advice cannot enter this stratum. |
| `population` | A new user context, scenario or requirement. The technique may be familiar. |
| `works` | Independent artifacts for the actions in this source. Require one or more complete or partial batch IDs. Use synthetic reports only for a simulation and development reports only for a held-out audit. |

In the labels, `eligible` fixes the denominator before prediction.
`supported` marks independent confirmation that the **primary**
outcome can be measured, with `false` for inadequate evidence or `null`
for unresolved support. Record the need for routine intervention in
`human`. `prior` is the established claim ID, if any. For `works`, label
each pair by the SHA-256 of UTF-8
`json.dumps([*task["controls"], task["arms"][claim]], sort_keys=True, ensure_ascii=False)`
from the locked plan. Use `gain`, `loss`, `harm`, `equivalent`, `disputed`
or `unaudited`. This allows independent labeling before predictions are
revealed. The assessor receives anonymous work, never the arm map.
When distinct stated goals share the same action and condition, annotate
the different primary goals separately for extraction. Count the shared
assignments once. For an audit of work, preselect one primary judgment
per unique pair. The same job IDs cannot count as new work under a
second claim.

* Precision and recall require the exact action **and** condition after
  case and whitespace normalization. Reuse includes eligible refusals
  and misses. Also inspect false support, validation of claimed support,
  false preferences in either direction, severe misses, routine human
  burden, pending work and the overlap of human and pending work.
* Report per stratum. Inspect the numerator, denominator and independent
  groups. Connected groups remain together. A 95% interval is withheld
  for an empty or correlated denominator. The aggregate describes the
  submitted sample, without weighting for uneven sampling.
* Use one declared unit of `tokens`, `seconds` or `minutes`. Supply
  non-overlapping costs for both policies, including retries. Report
  calibration and audit minutes separately. The cost report gives totals,
  the per-article 95th percentile, averages per article, claim and
  supported claim, and cost per usable pair. The last denominator counts
  predictions verified against a directional, harm or equivalent
  reference. Only a matched scope and reliability requirement with a
  positive full cost can yield a saving.
* The [candidate targets](research/quality-coverage/report.md#候选产品目标)
  remain hypotheses. An audit always returns `accepted: false`.
  Small samples, repeated presentations and simulated votes provide no
  public acceptance, efficacy or release decision.

### Costs and remaining evidence

The one-time work is authoring scenarios and hidden checks, building the
browser and code adapters, testing reference contrasts and maintaining
version pins. Record development time, calibration work, audit time and
any model use separately. This implementation used synthetic materials
and public aggregate results. Engineering time and total local compute
were not metered. The checks consume local CPU time and private storage.

The one-turn estimate in the existing panel profile uses 150,000
processed tokens and 300 seconds per assignment. These are planning
allowances. Summed seconds describe work across assignments, without
predicting wall-clock duration. The local commands never spend these
allowances. Read `remaining` after a plan and `historical` for previously
observed work.

| Same task, settings and protocol | Worker turns | Processed tokens | Cumulative seconds |
| --- | ---: | ---: | ---: |
| One new technique from scratch | 12 | 1,800,000 | 3,600 |
| One new technique with both controls saved | 4 | 600,000 | 1,200 |
| Five isolated comparisons | 60 | 9,000,000 | 18,000 |
| Five with shared fresh controls | 28 | 4,200,000 | 8,400 |
| Five with compatible controls already saved | 20 | 3,000,000 | 6,000 |
| All jobs verified and already recorded | 0 | 0 | 0 |

A 60-to-28 reduction saves 32 planned assignments under these assumptions.
It cannot establish 70% lower costs at matched reliability. Price actual
extraction, retries, missing evidence, extra roles, selective deep review
and items left unresolved. Never derive [subscription use](subscription-windows.md)
from token counts. Record the actual platform, plan, model, time window,
limits, concurrent activity and observed changes. A zero-cost lookup
says nothing about the cost of using an intervention every day.

A [public cost reconciliation](../bench/2026-12-18-findings.md#checking-shared-costs)
shows why joining by ID alone double counts work. It cannot estimate
the saving at equal reliability. The five checks below validate the
bench. They do not test a rewrite of Brief or automatically adopt any
advice. A useful first step is the independent source audit without
generating answers. Use later checks only for the questions it leaves
open.

**Proposed independent verification, all currently unapproved.**

| Question | Small first check | Additional effort if no eligible work exists |
| --- | --- | --- |
| Can the system handle new material? | Reserve independent writers and articles first. Start with four repeats, four unfamiliar techniques and four new populations. Obtain separate labels including unsupported and missed items. | No answer generation for this part. Two ten-minute reads per article would take four hours, excluding adjudication. |
| Do real answers expose the same differences? | On separate works, select two compatible source-faithful interventions per family. Freeze a four-case panel and two controls per family. Inspect baseline, targets and guard even on ties. | Up to 32 one-turn answers cold, 16 with both control sets, zero with complete eligible work. Cold planning allowance 4.8M processed tokens and 9,600 cumulative seconds. |
| Does the code signal predict maintenance? | Retain the first ordinary program and both treatments in three eligible cases. Independently implement the two follow-up changes. Include regressions, failures and time. | At most 18 one-turn follow-ups if all pass. Planning allowance 2.7M processed tokens and 5,400 cumulative seconds if model workers are authorized. Human maintenance time would need separate measurement. |
| Does the audience agree? | Two independent readers per eligible pair across eight form pairs, alternating order. Preserve unknown and disputed votes. | Up to 16 decisions on existing screenshots. Two minutes per decision would take 32 person-minutes. This is a pilot for agreement. |
| Is the cheaper route reliable? | Join the predeclared outcomes to the independent labels above. Compare costs on the same works. Cover ties, unflagged cases, rejections and likely harms. | Reuse those reviews. Further independent samples require their own evidence gap, sizing and budget. |

Together the cold pilot would require up to 50 one-turn assignments
if the maintenance work used model workers. That is 7.5M processed
tokens and 15,000 cumulative seconds under the planning assumptions.
With eligible controls the corresponding maximum is 34 assignments
or 5.1M processed tokens and 10,200 cumulative seconds under the same
assumptions. If all eligible artifacts and independent evidence already
exist, plan zero new assignments and verify provenance first.
The reading and image-rating assumptions add up to 272 person-minutes,
before adjudication, selection and setup. Actual weekly and short-window
usage remain unknown. A stop on the first step can avoid later work.

The pilot is a check for failure modes. For scale, even zero false
support calls in 12 independent **unsupported** examples would give a
two-sided 95% upper endpoint of about 26.5%. Using the existing
[exact interval](../src/briefbench/stats.py), zero errors would take 72
independent unsupported examples to bring that endpoint just below 5%.
A mixed pilot of 12 articles supplies no such guarantee. This calculation
does not request an extra sample.

Before any collection, specify the exact sources, permitted tasks,
comparison, host, model, effort, isolation, reviewer independence, spending
limits and metering in one authorization preview. The existing
[approval and pause rules](paired-screen.md#estimate-authorize-pause-and-resume)
apply. Stop at the approved sample or budget, on missing authority,
unsupported billing, unknown terminal usage, scope or setting drift,
unavailable isolation, invalid evidence or a failed assignment. Preserve
attempts. No automatic retry, replacement draw, paid fallback, private
regrading or expansion of an expired approval. Public claims, a
daily-Brief comparison and adoption have separate requirements.

### Offline verification record

**20 December 2026, follow-up review.** The [evidence reconciliation](../bench/2026-12-18-findings.md#reconciliation-on-20-december)
links 97 identifiers to all 126 historical table rows. The other 25
identifiers have no row in that table. Later findings remain separate.
The 126 rows include plans and source reviews. Their environment
descriptions specify a host version on 55 rows, omit one on 44,
omit the host or model on 26, and describe an offline analysis on one.
A version alone cannot establish control compatibility. Each of the
122 read-only CLI lookups matched its history card. The empty data
directory stayed empty. The public and local pages showed the same
21, 6 and 13 entries in the three guidance categories at 390 and 1,312
pixels. No personal answers were read or graded.

Two additional sets of 24 short synthetic notes had their expected
actions, conditions and outcomes sealed before the first pass on each.
Both sets came from the development process. The second followed fixes
based on the first. All actions and conditions were found in both sets.

| First pass on each set | Directly measurable and correctly routed | Out of scope but called measurable | Needs independent evidence but called measurable |
| --- | ---: | ---: | ---: |
| A | 2/4 | 2/17 | 1/3 |
| B | 3/6 | 0/15 | 0/3 |

Set A exposed interpreter changes, external reviewers and an aesthetic
goal misread as a spacing check. Set B exposed missed descriptions of
shared rules, collisions and recovery from incorrect input. After both
rounds the same examples yielded ten direct checks, six requests for
independent outcomes and 32 out-of-scope decisions. Separately, the
15 retired articles from 19 December first reproduced the three extra
narrative sentences. After improving sentence boundaries and handling
descriptions of past results, the replay recovered 23/23 with no extras.
The original precision remains 23/26. All these examples are now
regression material. Fresh sources and independent labels are still
needed for the proposed reliability targets.

A final mixed set used 14 further short articles, including two with no
advice. Its reference was sealed before prediction. Four verbatim
recommendations in new passages matched their historical records. The
eight in-scope claims yielded six direct checks and two requests for
independent evidence. None of the six out-of-scope claims from four
articles was called measurable. The first pass recovered all 18 actions
and conditions and added three accounts of past events. This gives
18/21 precision and 18/18 recall. Both no-advice articles contributed
a false positive. None of the extras generated a job. The parser now
shares past-tense handling across grammatical subjects, separates
adjacent directives and preserves explanations. Replaying the retired
set returned 18/18 with no extras. The two first-pass precision results
remain below the proposed 95%. The samples come from the same development
process and do not measure accuracy on independent authors.

The intake, maintenance and quality test suites passed 163 checks together.
Both reference suites passed with the revised pins, including the
eight repeated anchors. Audit identity now includes the actual scoring
files and materials. The local execution checks ran on macOS. Linux
command construction and isolation checks were exercised with test
doubles. A real Linux scoring run remains unverified.

During one run alongside other tests, reference checks took 4.56 seconds
for code and 18.05 for pages. Import and planning together took 0.25
seconds. Grading 16 supplied artifacts per family took 1.43 and 5.86
seconds, respectively. Identical artifacts shared a measurement. Both
reports reopened in under 0.1 seconds apiece. These local times exclude
answer generation, engineering work and independent human assessment.

**19 December 2026, local development.** The source checkout used Python
3.11.17. No evaluation model, paid API or private historical answers were
used. All new work below was authored for this exercise. Tests that
substitute an adapter exercise orchestration. Separate CLI checks used
the system read-only boundary and a headless browser.

The final `uv run --locked pytest` run passed 1,752 tests in 989.24
seconds, including 45 quality tests. Two Windows-only share-mode checks
were skipped on macOS. The default selection excluded all ten live
tests. Before and after the run, 254 files covering code, rules, tests,
skill and dependency metadata matched the isolated source copy.

| Check | Observed on the development materials |
| --- | --- |
| Exact source recovery | All 60 public condition-heading and verbatim-advice combinations identified the original entry. Substituting a different heading blocked each match. This checks retrieval of known summaries. |
| Reference contrasts | 17 code and 30 page pairs passed in both directions. Eight repeated anchor evaluations agreed. Reversals and repeats add no independent works. See the versioned expectations in [intake rules](../bench/intake-rules.json). |
| Full workflow | One article produced two code and two page interventions with 16 assignments per family. On three correct reports a shared category reduced the joint edit bound from two to one without worsening separate changes. Coupling both callers reduced that same bound but prevented the separate edit within budget on all three. The scope guard retained its own result. |
| Blind path | 18 simulated maintenance assignments covered both changes, reusing the first ordinary answer. All six treatment programs passed the joint follow-up. Three coupled programs failed the separate follow-up. Sixteen simulated always-left choices split all eight counterbalanced ballots. No real audience preference was measured. |
| Independent test of the interface | A separate executable-level exercise used fresh loop implementations and CSS written from the visible task, without importing scorer references. Of six suggestions, four led to comparisons, including one proxy, and two were held. Of 16 pairs with precommitted synthetic labels, nine gains and two hard regressions were recognized. One equivalent reference and four disputed or unaudited references stayed unknown. One source group and one author cannot validate accuracy. |
| Growth | Four eligible claims shared two proposals, 128 records and 320 CSS pixels. A fifth, broad typography claim stayed out. Both proposals passed their own checks. A second growth request proposed neither again. The endpoints at 32 and 512 records and 300 and 420 pixels also passed. Values just outside the ranges stayed out. |

The first developmental stress sets exposed two issues. Some descriptive
headings vanished during extraction. A broad domain term could also mask
an unsupported population or task objective. The first such panel called
seven of nine unsupported cases measurable. Subsequent checks exposed
restrictions inside the instruction and changes in who does the work.
Those examples became regression material. The current parser preserves
historical heading hints, checks the objective separately, and restricts
a comparison to supported task and condition vocabulary.

An independent pass over the command interface uncovered additional
failures. A scripted click could still activate an unreachable button.
The initial color could conceal a broken brand requirement on valid
input. An invisible response could count as successful recovery. A Python
signature could silently lose the original keyword call, and an unrelated
module edit could evade the scope guard. The reference contrasts now
exercise these cases. Further tests keep a failed blind check in the
cost report. A request for a faster program or increased sales cannot be
answered by edit counts or contrast changes.

One synthetic check used 20 short,
single-suggestion passages with action and condition labels sealed before
prediction. It recovered 20/20 exact spans and 4/4 known relationships.
Of 16 new suggestions, eight had direct checks, two required independent
outcomes and six were outside scope. None of those six was called fully
measurable. Even under independent sampling, 0/6 would allow a two-sided
95% upper bound near 46%. These were constructed examples under the
same development process. They do not establish the proposed product
targets or predict performance on ordinary articles.

**Mixed prose.** The first set of nine short articles returned 35
candidates for 16 labeled suggestions. Only 15 matched both action and
condition. Narrative statements generated spurious plans. Two more
development sets exposed the same problem in titles, conditional
observations and articles with no advice. The parser now checks
the recommendation within a condition, retains contextual evidence and
keeps separate stated goals for the same intervention. The three sets
now recover 16/16, 15/15 and 19/19 suggestions with no extra candidates.
All three sets were used for development.

After locking the implementation, a **separate synthetic set** used
15 short English and Chinese articles, including three without advice.
The reference was sealed before prediction. The parser found all 23
labeled actions with their conditions and returned three extra narrative
sentences. Precision was 23/26 (88.5%) and recall 23/23. All three extras
stayed out of the work queue. Of the 23 suggestions, 13 had direct
checks, two needed independent outcomes and eight fell outside scope.
None of the eight was marked directly measurable. These eight came
from just four article groups. The 13/23 figure uses a deliberately
mixed sample including unsupported populations. Neither it nor the
declared groups estimate real coverage. All texts and labels came from
the same development exercise. The set was retired after inspection.

One timed CLI rehearsal on the isolated source copy during other
offline work took 4.25 seconds for the code check and 16.69 for pages.
Import and planning together took 0.23 seconds. Grading 16 supplied
code records took 1.33 seconds and 16 supplied page records took 5.45.
Identical artifacts within a case
shared measurements. Reading the two saved reports took 0.07 and 0.08
seconds. Replanning left zero missing assignments. These single local
timings exclude generating answers and consented human review. Synthetic
usage fields test accounting only.

The development checkout then read both synthetic exercises produced in a
separate directory with identical code and rules. All four batches
reopened, all 64 assignments were reusable and zero new jobs remained.
The saved evidence files were byte-for-byte unchanged. This checks
reuse across checkout paths on one machine. It says nothing about
different worker settings, operating systems or rendering engines.

Planning 1, 5, 25, 100 and 256 distinct compatible suggestions returned
12, 28, 108, 408 and 1,032 assignments. A second plan matched the first
in every case. The largest example returned about 2.9 MB of article
diagnostics. Use the saved revision to plan and submit only requested
fields. These are local planning checks with no assignments executed.

**Existing bank.** The shared builder was checked against the
`e3cf887` sources on 180 seeds apiece for feature requests and failing
imports. The exercise matched 4,980 feature trees, 7,710 hidden-case
decisions on a subset and 3,600 import trees. The integration examples
for both versions and project handoff packets matched as well. These
counts describe generated files and decisions, with related variations
of the same seeds. They confer no permission to reuse incompatible
old receipts. All 58 public comparisons retained their original results.
Five source references now point to [four archived study runners](article-run.md#december-development-comparisons).
