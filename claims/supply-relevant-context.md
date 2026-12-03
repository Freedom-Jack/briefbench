---
id: supply-relevant-context
title: Supply relevant code and documentation in the prompt
source: Addy Osmani, "My LLM coding workflow going into 2026", 4 Jan 2026
url: https://addyosmani.com/blog/ai-coding-workflow/
retrieved: 2026-11-23
kind: specification
status: deferred
skill_fit: conditional
experiments: []
---

## Claim

For coding work that needs context the model may lack, Osmani recommends supplying
relevant code, documentation and constraints. F23 covers the prompt's supplied
context. Installing retrieval tools or project rules is separate setup advice.

## Outside evidence

The [value report](../docs/research/value-of-prompting/report.md#addy-osmani-my-llm-coding-workflow-going-into-2026-january-2026)
records contextual evidence, not a test of F23. The
[Sekin Team's 4 October guide](https://sekin.in/how-to-give-an-ai-coding-agent-the-right-amount-of-context/)
repeats supplying facts and constraints plus selective references. It prefers
paths when the agent can inspect files; that narrower advice does not establish
the effect of pasting code and documentation. The date was checked in article
metadata after the web reader failed. A Keep Calculator
[page updated 7 November](https://keepcalculator.com/how-to-give-an-ai-coding-agent-the-right-amount-of-context.php)
was retrieved through system HTTPS after the web reader failed; it repeats pasted
code snippets. That qualifies a narrowly named code-packet form in principle;
documentation-specific scope still needs its own exact recent repetition. Its
separate arbitrary token-limit advice is not imported.

A scoped continuation on 23 November also checked cooleryu's
[10 October context guide](https://cooleryu.github.io/ContextAdapt/guides/choosing-context-length-for-coding-agents/).
It recommends supplying relevant implementation, callers, interfaces and tests,
and adding a specific missing caller or failing test to the same request. This
is a recent primary repetition of focused code context, not an arbitrary document
bundle. Its reported experiment measures retained source evidence, not completed
repairs or this claim's effect. The shared-material and packet-treatment blockers
below remain; no comparison or broader documentation scope is cleared.

Rishab Bhatt’s [26 October OpenAPI guide](https://apiforge.info/guides/api-context-for-ai-coding-assistants)
repeats pasting a trimmed contract into the prompt for one-off coding work. Selvaraaju
Murugesan’s [October update](https://document360.com/blog/ai-coding-agents-documentation-access/)
also recommends direct pasting for small API references and one-off scripts.
The successor applies the placement mechanism to documented local library behavior.
It supplies no evidence about live API integrations or the size of the effect.

## Fit with the brief skill

Conditional: retain the user's supplied context and references. The skill cannot
investigate a coding problem, choose relevant solution material for the user or
silently import missing requirements from the evaluation.

## Proposed comparison

Freeze task-specific context packets selected independently of outcomes, with
provenance, relevance and a source-faithful recent repetition. Original against
the same request plus its packet, with the same accessible repository in both
arms. Name whether this tests pasted context or references; distinguish supplied
facts from redundant copies. Keep hidden goals and checks out of packets.

The article-run bank tests pasted caller code against the identical visible request
and starter repository. Freeze the historical task-record writer plus three
authored changes with cross-module input contracts. Keep the previously selected
accounting case as a sufficient-context contrast. The check must reject a concrete
caller-compatibility mistake for each intended benefit case. These are development
materials. A selector choosing the best excerpt after seeing a failure is outside
the comparison.

### 24 November continuation: pinned API notes

- **Work and comparison.** Implement a report that depends on a lesser-used
  behavior of a pinned Python 3.11 public API. Both arms receive the same request,
  starter and versioned API notes in the project. B also receives the relevant
  note in the prompt, with no code solution or extra requirement. This isolates
  placement when the documentation is already available. Supplying information
  accessible only to B is a distinct comparison.
- **Benefit and harm.** Detect the mistaken default on an unseen input, retain
  ordinary behavior and preserve the publishing contract. Record consumption
  and full-task quality separately and include one explicit routine case where
  repeating the note may add cost. The grader checks observable behavior and
  accepts other correct implementations.
- **Shared-bank coverage.** The earlier caller-code screen and the existing
  integration repairs do not exercise these API details. Reuse one new family
  of report projects for this comparison and the F24 direct-rule comparison.
  Two plain calls per new task can serve both screens.

### Prospective shared feed comparison

The treatment repeats the local producer’s versioned event definition, which is already accessible in both arms. Compare revision and tombstone behavior on new inputs. The worker receives identical requirements and starting code. This is a local code-excerpt comparison. A routine report change supplies the contrast. Both cases and the claim-specific stops were selected before running controls. [Coverage review and frozen comparisons](../docs/status/2026-11-26-coverage-followup.md)

## Status

Two ordinary workers read the checked-in event producer and handled stale updates and deletion correctly. Copying its code into the request had no eligible treatment runs on the new feed. [26 November coverage follow-up](../docs/status/2026-11-26-coverage-followup.md#feed-results-and-second-worker)

**23 November, original disposition.** Bank 2 has no missing/scattered-code context condition (its feature gaps
are private requester decisions), and the code-packet form has no task-specific
packet treatment in the shared runner. Documentation-specific scope has no
verified recent exact source. A fixed snippet cannot carry different code for
each task; asking a rewriter to select the solution context changes the advice.
The existing bank makes its local code accessible in both arms, not an executed
test of adding context. The [campaign packet](../docs/status/2026-11-23-f01-f24.md#blocked-comparisons)
records a concrete prerequisite. No new family, variant or model call is authorized
by this card alone.

**24 November, release preparation.** The [F02 direct comparison](goal-brief-over-steps.md#direct-comparison-results)
demonstrated a way to deliver different frozen snippets for individual tasks
through the existing bench. F23 can use the same mechanism for a supplied
code excerpt. The default shared recipe still takes one snippet per treatment.
The remaining prerequisite for the scoped code comparison is suitable work.
Select a realistic change with a distributed caller or interface contract and a
check that catches the resulting error if that contract is missed. Include a
comparable case where the visible request already supplies enough context.
The existing [integration repairs](../docs/bench.md) put both public contracts
in the starter README, and the goal-only worker already passed both scenarios.
They can check the cost or harm of repeating readily available information.
They cannot by themselves answer whether an excerpt helps uncover an overlooked caller.
Give both workers the same request, repository and access. Freeze the supplied
excerpt from that repository before seeing worker outputs, keeping private
grader material out of the excerpt. Once those cases exist, price the missing
executions. The broader documentation claim remains open.

One development case comes from briefbench's own change to carry task kinds into
saved trial records (starter `84e919b`, completed change `267bf81`). The task
loader and the caller that writes the record live in different modules. The
starter caller in `cmd_ab` copies an explicit list of fields. It is a candidate
excerpt that either worker could find in the starter. In an offline replay the
historical end-to-end check
`test_kinds_of_task_are_frozen_and_each_trial_records_its_kind` passed on the
completed change. Restoring only the caller's original list made the same check
fail because the saved record omitted the kind. This establishes that the check
detects the oversight. How often either worker makes it remains unmeasured.
Before running, freeze a replay of the relevant request, a starter snapshot
without the solution history, the exact excerpt, and a case with sufficient
context in the request. This public project change is development material.

The 24 November readiness check selected the two excerpts below before any F23
worker ran. Hashes cover the indicated starter lines, including the final newline.

| Situation | Starter excerpt | SHA-256 |
| --- | --- | --- |
| The task label must survive both loading and recording. The record writer independently chooses which fields to copy. | `84e919b31b4bb2ac32f718ebffbfaf5d48a8f89b`, `src/briefbench/cli.py` lines 438–440 | `8b09ca1b9f3afce6e24a61d4d70f1c6d93c5c34cf598e743181626a617da2209` |
| The execution-reporting request points directly to the full contract in the README. Both prompts can follow it. | Shared `integration-state/2` accounting case `t0ff0c2596206`, starter `a5a7f8c8d27bc5307979cee1a4c1624ebcca40c6`, `worklog/service.py` lines 8–9 | `4de10a6989471c41b0582ee578ade535b9e0b1ecb25034b0631d5670ab1e434f` |

These selections establish one case for a possible benefit and one for cost or
regression. At that stage the historical request and independent check still needed packaging
against a history-free starter in a shared recipe. This pair of cases alone
cannot reach the default screen's threshold of three net source-kind gains.

For a later skill decision, give both versions the same draft and the same
requester-supplied code. Compare the incumbent with a variant carrying the
source-based instruction, and check that each preserves the requested change.
A gain from handing the worker a maintainer-selected excerpt alone measures
the effect of supplying that excerpt. It would leave the value added by a
rewriter instruction unresolved.

**24 November preparation.** The scoped code comparison is ready in [article bank 3](../bench/article-3-codex.json). Its [task selection and measures](../docs/bench.md#processing-the-article-queue) are fixed before worker execution. The wider source claim remains open.

**24 November result.** All eight relevant medium-effort Codex controls passed the
numeric and saved-record checks. The two accounting sentinel controls also passed
the full task. The runner stopped before the treatment. The total for the twelve
shared plain workers was 1,037,624 processed tokens; F23 added zero treatment runs.
No experiment effect can be estimated from the controls. The API-documentation
form needs an unfamiliar pinned API with consequential selection errors and an
independent integration check.

The [API-notes successor](../docs/status/2026-11-24-article-next.md#prepared-successor-on-report-contracts)
uses authored projects with three documented edge behaviors. The packets copy
the same notes already available to controls. Those projects support a bounded
placement comparison. Familiarity with the APIs is unmeasured, and this bank
does not address unavailable documentation or a newly released dependency.

[Scoped outcome, costs and grading audit](../docs/status/2026-11-24-article-results.md).

**26 November API notes.** Both controls passed the API-behavior check on each of the three source projects. The routine project also passed twice. The runner stopped before the API-note treatment. The four projects cost 387,959 tokens across eight shared workers. [Report-contract results](../docs/status/2026-11-26-report-contracts.md)

briefbench evidence: none yet for the skipped treatment. The control results are reported above.
