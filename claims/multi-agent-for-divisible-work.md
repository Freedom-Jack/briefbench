---
id: multi-agent-for-divisible-work
title: Use multi-agent mode only when the work divides into parts
source: OpenAI, Codex docs, "Models" (no date shown; covers GPT-6.x)
url: https://learn.chatgpt.com/docs/models
retrieved: 2026-11-20
kind: settings
status: deferred
skill_fit: conditional
experiments: []
---

## Claim

Codex's Models page says its Ultra level goes beyond a single agent: it uses subagents to speed up complex tasks. Choose it, the page says, when you can divide the work into meaningful parts; most tasks don't need it.

## Outside evidence

- Vendor, Anthropic: Claude Code's workflows page says that with Ultracode on, every request uses more tokens and takes longer, and describes workflows as being for work with many parts, such as changes across many files or research across many sources ([workflows](https://code.claude.com/docs/en/workflows)). Anthropic's research system (June 2025, Claude 4 models) scored 90.2% better than a single agent on Anthropic's research test, at about 15 times the tokens of a chat, and Anthropic noted that most coding has fewer truly parallel parts ([post](https://www.anthropic.com/engineering/multi-agent-research-system)).
- Independent: across 180 setups, several agents gained about 81% on a task that divides into parts and lost 39–70% on step-by-step planning ([Google Research and MIT](https://arxiv.org/abs/2512.08296), December 2025).
- The [value of prompting report](../docs/research/value-of-prompting/report.md) recorded the advice to use a team of agents as harness advice, with gains on parallel research at many times the cost.
- Details in the [settings advice report](../docs/research/settings-advice/report.md).

## Fit with the brief skill

Conditional. A note after the brief: turn the host's multi-agent mode on only when the request divides into independent parts, such as the same change in many separate files or questions to research across many sources; otherwise leave it off ([design](../docs/design.md), "How settings advice reaches the skill"). How the agents are arranged stays out of scope ([design](../docs/design.md), "Only advice people have posted").

## Proposed comparison

The [shared bank](../bench/divisible-work-1-codex.json) has a combined
work-journal task, four existing integration repairs and two focused edits.
The combined task puts two substantial repairs in separate usage and
recovery packages, with complete public contracts and two independent
grades. Each package can be repaired and evaluated before the other. The
existing accounting and recovery tasks require coordination along one
implementation path. The two mechanical cases supply the ordinary
contrast. The earlier three-module report exercise remains an offline
grader rehearsal.

The bank covers one authored combined design and four instances of two
existing integration designs. Its task types do not establish equally
demanding conditions. A later claim about divisibility itself requires
comparably demanding independent and dependent work.

Use the same prompt and supported model in both arms and compare installed
Max and Ultra presets on both kinds of work. This estimates the effect of
the preset, which can change reasoning behavior and delegation together.
A separate explicit-delegation comparison at fixed effort could estimate
the delegation mechanism. Grade each arm's combined result, track whether
parts actually ran independently and report parent and child usage.
[Model and effort guidance](https://learn.chatgpt.com/docs/models#know-when-to-use-max-or-ultra)
· [Subagent configuration](https://learn.chatgpt.com/docs/agent-configuration/subagents)

### Installed host preflight

On 25 November 2026, Codex CLI 0.171.0-alpha.13.2 reported Max and Ultra
startup effort on the same GPT-6.1 Sol model with network disabled and zero
turns. A `proactive` request in the legacy `multiAgentMode` field still
returned `explicitRequestOnly` at Max. The exported schema marks the field
ignored on requests and fixed in startup responses. Use the actual effort
setting and observe delegated child work. Startup receipts do not verify
child execution or subscription availability.

The schema exposes parent and child thread IDs and per-thread, per-turn
usage events. The installed schema's thread-read response has no turn totals.
A scripted parent/child stream confirmed the bench's existing collector
reported the parent usage and ignored a separately delivered child receipt.
A full comparison needs a metered receipt for every observed child, checks
for child usage already included in the parent total, and a stop before
further work when a receipt is missing. The preflight used no model calls.
The current bench adapter rejects Ultra at launch until this accounting is
supported.

An [offline native-review rehearsal](../docs/status/2026-11-24-policy-native-batches.md#native-review-child-usage-rehearsal)
confirmed a candidate receipt path on this CLI. A persistent, isolated
profile retained the native review child's per-response usage with parent,
root turn and child turn IDs. The parent's output still reported zero.
For D02, verify this path with the team's actual delegated thread tree,
including reused child turns and any late or failed usage, before relying
on it. Match records to the fenced run and reconcile per-response totals
with each emitted thread snapshot. A missing or ambiguous branch leaves
the run unmetered. Keep the profile's records outside the worker's writable
paths and pin the allowed child budget before estimating the comparison.

### Isolated profile preflight

The installed CLI reported an existing ChatGPT sign-in with networking
disabled. An empty profile stayed signed out with each supported persistent
storage mode tested (`file`, `keyring` and `auto`). A one-time ChatGPT sign-in
to the designated benchmark profile is needed on this setup. The probe
copied no credentials and did no inference. The CLI's [credential storage
reference](https://learn.chatgpt.com/docs/auth?surface=cli#credential-storage)
describes the modes.

A separate shell probe used the bench's worker permission profile and a
synthetic usage file in the isolated profile. A worker could write to its
workspace and scratch folder. Reads and writes to the usage file were
blocked and its bytes stayed intact. This verifies the shell boundary for
the test profile. Hosted child-tool confinement and full receipt capture
still require verification. The checksummed probe and reduced results are
in the private ledger under `campaigns/article-codex-native-profile-2026-11-26`.

## Status

The [task board](../bench/board-divisible-work-1-codex.md) records seven
frozen development cases and zero workers. The combined grader accepts
both repairs and reports one passing component when only that repair is
present. The recipe has no runnable D02 treatment. The designated profile
needs its one-time subscription sign-in, a complete workflow meter and
verification of native child execution. Estimate the whole workflow and
obtain separate approval before hosted work. The existing
single-agent controls use different settings and are unavailable for reuse
in this comparison.

briefbench evidence: none yet.
