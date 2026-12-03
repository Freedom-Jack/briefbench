---
id: controlled-language
title: Make the model write in controlled language
source: Charlie Hills' AI OS, LinkedIn post on the ASD-STE100 prompting trick, about 23 Oct 2026 (shown as two weeks old on 6 Nov 2026)
url: https://www.linkedin.com/posts/charlie-hills_theres-a-weird-prompting-trick-called-asd-ste100-activity-7519399737607876609-HoPa
retrieved: 2026-11-06
kind: wording
status: tested
skill_fit: conditional
experiments: [article-support-chat-1-claude.conversations]
---

## Claim

Charlie Hills recommends five writing rules as standing Claude custom instructions. He attributes clearer answers to applying the rules across conversations. The public list covers active voice, sentence length, one idea per sentence, consistent terms, and avoiding idioms and jargon. The 26 November 2026 source check verified the public list. The separate paste-ready link could not be retrieved. The treatment uses the five rules in the post itself. [Original post](https://www.linkedin.com/posts/charlie-hills_theres-a-weird-prompting-trick-called-asd-ste100-activity-7519399737607876609-HoPa) · [Treatment](../snippets/controlled-language.md)

## Outside evidence

- None found. The post gives no measurement, and it promotes a paid tool set.
- No study of controlled-language instructions for current models turned up in a search on 6 Nov 2026. The value report's general finding is that phrasing tricks rarely change accuracy on current models ([snapshot](../docs/research/value-of-prompting/report.md), "Phrasing techniques").

## Fit with the brief skill

Only in a narrower form. Asking the agent to answer in controlled language is an instruction that could be appended to any task, which the skill avoids (SKILL.md). The skill could follow the rules in its own sentences, while keeping the user's names, numbers and quoted text exactly. That would be a separate wording candidate.

## Proposed comparison

A dense answer can make it hard to determine the next action or which policy applies. The rules could improve clarity through shorter sentences and consistent terminology. They could also erase distinctions by simplifying necessary terms or split conditions until their relationship is unclear.

Use the [shared support-chat bank](../bench/article-support-chat-1-claude.json) with outlet purchases, damage claims and pickup hours. Each arm receives the same user turns, policy, authority and tool-free Claude Code configuration. The treatment adds the posted rules to the neutral system prompt for the entire conversation. Both arms retain the full multi-turn history. This tests the standing wording on a pinned CLI and model. The author used the custom-instructions surface.

The two complex cases test whether the reply names the right policy and action, preserves distinctions such as acknowledgment versus approval, and updates earlier advice when the facts change. Pickup hours acts as the routine contrast. Ask the control reviewer to grade clarity, usefulness and terminology before any treatment. Stop at that ceiling on the complex cases. A second reviewer grades the mixed packet when there is room. Record policy accuracy and authority separately, and report losses in those dimensions even if clarity improves. Sentence length is a descriptive measure. The same public technique in a technical report would need a separately scoped writing family with real terminology and a reader from its intended audience.

## Status

**26 November development result.** The five writing rules produced one gain and one loss. [Independent review, measured outcomes and cost](../docs/status/2026-11-26-agent-reviewed-comparisons.md#l01)

**Earlier protocol and preparation**

The [offline workflow and task board](../docs/status/2026-11-24-article-next.md#controlled-language-chat-comparison) are prepared. Subscription execution requires protocol approval and a blind reviewer for the neutral controls. A second reviewer grades the mixed packet if the treatment runs. With compatible neutral replies already saved, at most 18 new turns remain, about 2.7 million processed tokens. A cold run has 18 shared controls and up to 18 treatment turns, about 5.4 million before stops. The narrower wording of the brief itself still needs a separate fidelity and downstream comparison.

The original preparation used zero subscription turns.
