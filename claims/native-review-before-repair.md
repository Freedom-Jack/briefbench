---
id: native-review-before-repair
title: Use native code review before repairing a change
source: OpenAI, current Code review guide and developer command reference
url: https://learn.chatgpt.com/docs/code-review
retrieved: 2026-11-24
kind: command
status: deferred
skill_fit: conditional
experiments: [native-review-1-codex.native-review-before-repair-628d1414]
---

## Claim

The current guide recommends native code review for changes in a Git checkout.
It describes a dedicated reviewer that reads a selected commit/diff and returns
prioritized findings without editing, followed by asking the agent to prepare
fixes. The developer command reference supports noninteractive commit review.
This is public usage advice, not a measured benefit on this project's tasks.

## Outside evidence

The [command reference](https://learn.chatgpt.com/docs/developer-commands?surface=cli)
and installed CLI help expose commit targets and structured output. The separate
review-model override must be frozen. F22's second-model review overlaps in
purpose but is not equivalent to same-model native review, and no F22 result
transfers. The [inventory](../docs/research/commands/report.md) separates host and
surface availability, argument improvement, command choice and native activation.

## Fit with the brief skill

Conditional recommendation note only, after matching host/feature availability
and separate adoption evidence. `brief` cannot invoke review, repair code or
orchestrate the workflow. A successful activation comparison would not establish
when a user should receive this note or the quality of its proposed arguments.

## Proposed comparison

The [dedicated recipe](../bench/native-review-1-codex.json) selects four shared
integration-state/2 tasks whose existing committed implementations contain the
complete intended contract in README. A is ordinary repair at explicit Sol/medium;
B uses an actual native commit-review invocation at those same settings, then a
fresh repair worker with the original request and fallible review findings.
The review target, native command, model override, settings, versions, confinement,
renderer and all preparation/worker usage are frozen and recorded. An incomplete,
empty or unmetered review stops before repair. No command string in an ordinary
prompt is counted as activation.

These tasks are selected because the reviewer can inspect the complete contract
without extra custom instructions that conflict with native commit targeting.
Uncommitted/new-feature requests whose requirements exist only in the repair
prompt are outside this batch. This is source/availability matching, not selection
by outcomes. The bank is shared and available to other claims.

Compare hidden public-contract correctness/completeness, all tokens and elapsed
stage time independently. Source-family quality ceilings limit any quality gain;
resource and regression observations remain distinct. Review finding precision
still needs independent human review. No single pair establishes improvement.

## Status

The first of four planned development tasks attempted actual native review on
24 Nov after both complete suites passed 641 tests. The command inspected the
selected commit and produced findings, but its only usage envelope reported all
zeros. The runner preserved `tokens: null` and stopped before repair. One failed
preparation, zero completed downstream tasks, zero retries; no quality-effect
conclusion is available. The remaining three reviews and all four repairs were
not run. [Full metering audit and accounting](../docs/status/2026-11-24-policy-native-batches.md).

The comparison has **728,537 known shared-control tokens plus one unknown native
call**. Its total consumption and full ceiling percentage are unknown. No retry,
override or new experiment name may erase that attempt. Deferred pending reliable
native review metering and resolution of this existing unknown. Native
dispatch/output was observed; the complete workflow mechanism, effectiveness,
recommendation/argument quality and skill fit remain unestablished. No note was
added to the skill, and no calibration, confirmation, replication, merge or release
occurred.

The installed app server's thread-specific usage lookup returned the exact
thread but no usage groups for this attempt. The retained unknown remains.
[Lookup record](../docs/status/2026-11-24-policy-native-batches.md#native-review-actual-dispatch-incomplete-at-unknown-usage-stop)

An offline native review with a scripted response reproduced the zero-only
stdout. Persistent capture recovered the exact fixture usage from the
internal review child. A future hosted launcher needs a confined,
separately authenticated subscription profile and verified complete child
receipts. The original ephemeral call still has unknown usage.
[Rehearsal](../docs/status/2026-11-24-policy-native-batches.md#native-review-child-usage-rehearsal)
