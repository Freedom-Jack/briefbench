---
id: expert-persona
title: Open with an expert persona
source: common advice with no single author, as recorded in the briefbench research report "The value of prompting techniques with frontier models", 4 Nov 2026, section "Judging posts like this"
url: https://github.com/Freedom-Jack/briefbench/blob/main/docs/research/value-of-prompting/report.md
retrieved: 2026-11-04
kind: wording
status: tested
skill_fit: no
experiments: [article-support-chat-1-claude.conversations]
---

## Claim

Common advice says to open a prompt by telling the model it is a world-class expert. The value report lists it as common advice and names no single author ([snapshot](../docs/research/value-of-prompting/report.md)).

## Outside evidence

- No accuracy gain on five of six models ([Wharton Report 4](https://arxiv.org/abs/2512.05858) (arXiv Dec 2025); 2025 models).
- Irrelevant persona details cost almost 30 points across 9 models ([Principled Personas](https://arxiv.org/abs/2508.19764), EMNLP 2025).
- 2026 studies find that role prompts change style rather than capability ([Xiao et al.](https://arxiv.org/abs/2605.29420), arXiv May 2026) and can damage accuracy ([PRISM](https://arxiv.org/abs/2603.18507), arXiv Mar 2026).
- One exception: on one creative task across 12 current models, a creative persona helped originality; with one task, that is only suggestive ([Haase et al., 2026](https://arxiv.org/abs/2601.21339)).
- No persona accuracy test on 2026 frontier models exists, so the report's verdict on personas rests on 2025 models.

## Fit with the brief skill

No. A persona adds no facts about what the user wants, and the skill avoids personas by rule (SKILL.md). Rieseberg's essay makes a related warning, that personas change vocabulary, not methods; the report adds that they can also cost accuracy.

## Proposed comparison

`original` against `snippet:persona.md`, or the released skill as `skill:<folder>` against `skill:variants/brief-persona` ([design](../docs/design.md), "Treatments"). A snippet goes after the prompt, so an opening persona needs the variant. Measure the check's pass rate, the blind pick and tokens. Since outside studies found no consistent gain, the test also checks that the bench does not report false wins.

## Status

**26 November development result.** Giving the assistant a customer-support role improved the combined rating on three of six conversations. [Independent review, measured outcomes and cost](../docs/status/2026-11-26-agent-reviewed-comparisons.md#x01)

**Earlier protocol and preparation**

deferred: single techniques usually have smaller effects than a whole brief, and the skill grows from empty one instruction at a time, starting with the candidates expected to matter most (docs/design.md, "The skill grows from empty"). Before testing a particular wording, link one attributable post that recommends it.


**24 November source review.** [Anthropic’s current guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role) recommends a task-relevant system role to focus behavior and tone. The source supplies a narrower comparison. Prepare a fixed system-role sentence versus the same system prompt without it, while holding the user's request and effort fixed. Require a native system-instruction transport, blind tone/usefulness judgments and an independent correctness criterion. The older generic user-prefix accuracy claim still lacks this support.

**25 November protocol.** The [proposed support-chat screen](../docs/status/2026-11-24-article-next.md#claude-chat-system-instructions)
shares neutral Opus 5.5 chats with O04. The installed CLI accepted the
native system-prompt flags in a zero-message rehearsal. Three support chats
and their private policy answer keys are frozen. The [prepared comparison](../docs/status/2026-11-24-article-next.md#running-the-chat-comparisons)
uses metered capture and skips the role at the control ceiling. A support
reviewer approves the tone and usefulness criteria. Blind grades of the neutral controls determine
whether the role arm has room to run. A second reviewer grades mixed
transcripts if it does. The support policy supplies an independent factual
and authority check.
