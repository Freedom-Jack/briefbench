# Choosing tasks for a prompting technique as the bank grows

**Offline diagnostics · 18 December 2026.** The [default screen](bench.md#run-a-completed-screen)
keeps ten tasks. Local article intake, provisional matching, diagnostic
selection, receipt lookup and private fixture checks are available offline.
The four-case plan has no execution command. The existing reviewed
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
Raw passages have no candidate-specific control estimate. Even on a known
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
