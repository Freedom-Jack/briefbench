---
id: default-effort-first
title: Start with the default effort
source: OpenAI, Codex docs, "Models" (no date shown; covers GPT-6.x)
url: https://learn.chatgpt.com/docs/models
retrieved: 2026-11-23
kind: settings
status: tested
skill_fit: conditional
experiments: [settings-1-codex.default-effort-first-e88eb461]
---

## Claim

Codex's Models page advises starting with the default reasoning effort and raising it when a task needs deeper planning or analysis. Higher effort can help complex tasks, it says, but takes longer and uses more tokens. This advice is still in the CLI section when re-read on 23 Nov 2026; the page covers the GPT-6.x models.

## Outside evidence

- Vendor, OpenAI: Codex's model selection page, read through a research helper, says to keep the lightest setting that meets your quality bar and to check again when a new model ships ([model selection](https://learn.chatgpt.com/docs/model-selection)). OpenAI's GPT-5.5 guide says higher effort isn't automatically better ([guide](https://developers.openai.com/api/docs/guides/latest-model/gpt-5.5)).
- Vendor, Anthropic: Claude Code's best practices give similar advice for Claude ([card](max-effort-for-hard-solo-work.md)).
- Independent: in [HAL](https://arxiv.org/abs/2510.11977) (October 2025, models of 2025) higher effort lowered accuracy in most runs, and in a study that included GPT-5.6 ([effort economics](https://arxiv.org/abs/2610.34491), October 2026) higher effort was not reliably better and cost much more on easy tasks. Neither tested GPT-6.x.
- Details in the [settings advice report](../docs/research/settings-advice/report.md).

## Fit with the brief skill

Conditional. The same kind of note as the max effort card: for an ordinary task, suggest the host's default effort rather than its top levels ([design](../docs/design.md), "How settings advice reaches the skill"). The note is the same in Claude Code and Codex, so a win in each host would support the same note.

## Proposed comparison

Materials: coding tasks with hidden tests, of two kinds: ordinary ones, and ones that need deeper planning. Fully specified `feature-request/1:no-gap` tasks supply ordinary work; the new shared development recipe adds fully specified integration/state repairs and mechanical edits. Their generator checks validate those designs, not difficulty for the worker or a benefit from effort. A prompt missing private facts cannot become an effort test just because its worker fails.

The same prompt in both arms, on Codex with a pinned GPT-6.x model: A at Max, B at the default effort. The claim predicts B as good as A on ordinary tasks, at lower cost. Report each arm's pass rate for each kind of task, with its time and tokens. Codex doesn't report which model answered, so the plan pins the model with `-m` and the result names the CLI version.

Define and freeze what “default” means before running. Earlier card/proposal text
said the installed catalog default was low. A fresh installed app-server model
listing in this continuation instead reports **medium** for `gpt-6.1-sol`.
Personal configuration can override a client default, so the research recipe
explicitly selects the clean catalog default rather than inheriting settings.
This corrects the current definition; it does not relabel old records or establish
that the underlying model's weights changed.

The first I01 component comparison uses the same complete prompt on explicit
`gpt-6.1-sol`: **A medium, B xhigh**, with ordinary features, harder integration/
state repairs and mechanical regression cases. This measures that effort effect,
not the original Max-versus-default proposal or the effectiveness of selecting
effort by task. Its [ten-task recipe](../bench/settings-1-codex.json) is fixed
before outcomes. No known correctness loss can be justified by resource savings;
ties do not establish equivalence. Public confirmation still needs its own plan.

## Status

The ten-task medium-versus-xhigh **development component completed** on 24 Nov.
All twenty controls and ten xhigh executions passed: zero gains/losses, ten
both-pass ties, no split controls, failures, exclusions, timeouts, audit flags or
unknown usage. Xhigh used a median **88.1% more worker time and 33.4% more tokens**
relative to each task's mean control. Total including shared controls: **2,464,908
tokens**, 41.1% of the persistent ceiling. Both complete offline suites passed
628 tests before execution. [Full scoped results, accounting and subsequent
grader-validity alert](../docs/status/2026-11-24-settings-components.md). The accounting
probe is stronger than the named public interface; raw passes remain recorded,
and the model component exposed why a failed probe cannot automatically be called
a correctness loss.

This records no quality improvement on a baseline-ceiling bank, not equivalence,
the original Max-versus-default result, a task-selection-policy result or skill
adoption. Those prerequisites remain in the [active package](../docs/status/2026-11-23-settings-commands.md).
