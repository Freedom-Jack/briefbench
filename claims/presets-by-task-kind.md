---
id: presets-by-task-kind
title: Pick model and effort by the kind of task
source: Gabriel Anhaia, "One Command per Kind of Task: Model and Effort Presets for Claude Code and Codex", DEV Community, 19 Oct 2026
url: https://dev.to/gabrielanhaia/one-command-per-kind-of-task-model-and-effort-presets-for-claude-code-and-codex-fgp
retrieved: 2026-11-20
kind: settings
status: tested
skill_fit: conditional
experiments: [settings-policy-1-codex.presets-by-task-kind-1ece8ebc]
---

## Claim

Gabriel Anhaia's post recommends three presets and picking one for each task by its kind: chores, such as a rename, a typo, a docstring or a version bump, on the smallest model at low effort; normal features on the middle model at medium; and hard problems, such as a flaky test, a race condition or a design question, on the largest model at xhigh. It gives the presets for Claude Code (Haiku, Sonnet and Opus) and for Codex (GPT-6 Luna for chores, GPT-6.1 Sol at medium and at xhigh), set with shell commands or Codex profile files.

## Outside evidence

- The post measures nothing. Its model choices rest on the vendors' descriptions and prices, and its author builds a coding app that the post promotes.
- The general roles overlap vendor advice on [routine models](smaller-model-for-routine-work.md), [default effort](default-effort-first.md) and [easy-to-miss cases](raise-effort-for-easy-to-miss-cases.md), but exact settings differ. The post itself notes that Luna/low for mechanical chores is its choice despite OpenAI's suggestion to start Luna at High. Preserve that source-specific contrast rather than silently replacing the preset.
- About ten Claude Code tools route tasks to settings in a similar way, and none reports a test of task results ([settings advice report](../docs/research/settings-advice/report.md), "Who already does this").

## Fit with the brief skill

Conditional. An optional note after the brief may suggest a validated applicable
preset in host-neutral terms. The default Codex table increases Sol's effort for
deep work; it does not switch from Sol to a larger model. Astra is a separate
optional alternative in the post. A skill-form policy must preserve the source's
actual conditional choices and pass its own round; recognizing a task label or
copying the table is not evidence of downstream benefit.

## Proposed comparison

Materials: a mix of chores, features and hard problems, each with hidden tests, with the kinds fixed in advance. The new ten-task development bank supplies these forms, with limited authored templates rather than a representative real-work sample.

The same prompt in both arms, on Claude Code: A at one setting for every task, Claude Code's default of Opus 5.5 at medium, and B at the post's preset for the task's kind. The claim predicts B as good overall at lower cost, and better on hard problems. Report each arm's pass rate for each kind of task, with its time and tokens. Codex, the post's second host, would be a second test.

## Status

The ten-task Codex **development policy comparison completed** on 24 Nov. Its
selector used visible request/project context, with unchanged worker prompts and
actual frozen source profiles: five feature, three deep and two chore choices.
B passed 10/10 and controls 20/20: zero gains/losses, ten both-pass ties, no split
controls, failures, exclusions, timeouts or audit flags. This is a quality ceiling,
not proof of equivalence. Including selection, median workflow time increased
31.2% and tokens 47.0%; no downstream benefit was observed on this bank.

The [complete record](../docs/status/2026-11-24-policy-native-batches.md) and
[board](../bench/board-settings-policy-1-codex.md) include all consumption:
232,608 selector tokens, 843,136 selected-worker tokens, 1,409,494 control tokens,
**2,485,238 total**, 41.4% of the persistent ceiling, zero unknown. Twelve imported
controls were reused exactly; eight v2 controls were new. Both full suites passed
641 tests before calls. Historical component grades and limitations are unchanged.

This tests a metered automated application of the post's Codex table against
fixed Sol/medium. It does not establish human preset utility, independent task
difficulty labels, the Claude proposal above, public confirmation or skill
adoption. The small authored bank and source conditions remain limiting. No
settings note was added to the released skill.

The selector is a separate call in this measured workflow. `brief` already has a
rewriting turn, so the observed overhead is not an estimate of adding a note
during that turn. An incumbent-brief versus incumbent-plus-note comparison with
fidelity, actual selected settings and incremental consumption remains a separate
adoption prerequisite; no automatic repeat or skill-form result is implied.
