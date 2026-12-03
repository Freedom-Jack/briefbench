---
id: explore-broadly
title: Tell Claude to explore broadly before settling
source: Anthropic, "Prompting Claude Opus 5.5" (official guide; no date shown; covered by Search Engine Journal on 28 Sep 2026)
url: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5
retrieved: 2026-11-06
kind: wording
status: deferred
skill_fit: no
experiments: []
---

## Claim

Anthropic's prompting guide for Claude Opus 5.5 recommends a system-prompt line asking Claude to explore broadly before settling on an approach. In its own testing, Claude completed noticeably more multi-app tasks correctly with the line. The same guide reports measured effects for other lines: a reminder to give progress updates after silent tool steps, and an instruction to treat an answer as done. It also advises removing "think carefully" lines, since thinking is always on.

## Outside evidence

- Vendor only. Anthropic measured these lines on its own tasks for its own model and published no numbers ([guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5); [Search Engine Journal](https://www.searchenginejournal.com/anthropic-claude-opus-5-5-prompting-guidance/591278/), 28 Sep 2026).
- The value report found model-specific advice tied to model versions: it often flips within one or two releases ([snapshot](../docs/research/value-of-prompting/report.md), "General versus model-specific").

## Fit with the brief skill

No. It is a line that could be appended to any task, which the skill avoids (SKILL.md), and it is specific to one model. A result is advice about what to add to the agent's prompt, not about the brief.

## Proposed comparison

Materials: tasks like the multi-app tasks the guide measured it on, whose right answer needs looking in more than one place, with a hidden check ([design](../docs/design.md), "Tricks need matching materials"). The bench has none yet.

`original` against `snippet:snippets/explore-broadly.md`, which paraphrases the guide’s advice, with Claude Code running Opus 5.5 as the worker. The claim is about Opus 5.5, so a Codex worker would test transfer, not the claim. Record the model as Claude Code reports it. The guide puts the line in the system prompt, and a snippet puts it after the user's prompt; a result must say so.

### Frozen local-export screen, 26 November

The shared evidence-synthesis tasks ask for a qualitative recommendation; planted-cause tasks test a belief against tables. Neither checks whether a worker resolves a superseded order across app records. Add two fictional order-allocation cases under `order-exports/1`. Both arms receive the same mailbox, worksheet, stock records and policy. One request has an accepted amendment and a later unapproved suggestion. The routine case has consistent sources. Before either worker runs, freeze the result keys, check their values on a complete decision, and reject decisions based on the stale sheet or the unapproved message. Use the bank’s two ordinary runs per case. Skip the treatment if both ordinary workers resolve the amendment and allocate stock correctly.

Run the registered paraphrase as an appended user instruction on Opus 5.5 at medium effort. This measures a decision made from local exports. Live connectors and system-message placement are outside this comparison. The cold estimate is four controls and at most two treatments, about 900,000 processed tokens.

## Status

deferred: it needs tasks like the multi-app tasks the guide measured it on, which the bench doesn't have. The planted-cause tasks of "test your belief" are a different kind of work, so their calibration, which found no room for that trick on Opus 5.5, doesn't settle this one. The worker is Claude Code, your choice since 2026-11-06.

The [linked O03 and O04 chat protocols](../docs/status/2026-11-24-article-next.md#claude-chat-system-instructions)
cover the settling and think-carefully lines from the same guide. Their
installed CLI preflight used zero model turns. Three support chats and their
private policy answer keys are frozen. The [chat workflow](../docs/status/2026-11-24-article-next.md#running-the-chat-comparisons)
passed scripted captures and blind-review rehearsal. The chats still need
a support reviewer’s protocol decision and real reply grades.
The original connected-app comparison needs a host with the necessary app access.

briefbench evidence: none yet.


### Local export results

All four ordinary Opus 5.5 workers passed both checks. Both amended-order workers returned the customer-accepted quantity and allocated the available stock correctly despite the stale worksheet and later unapproved suggestion. Both routine workers also passed. Each worker’s action log referenced the four export locations. The checked model ID and all four token components matched the Claude Code 2.1.330 receipts. No worker timed out, changed protected files or triggered an outside-access flag. The four controls used 168,800 tokens and 44.5 summed worker seconds. The treatment stopped at its source control ceiling, with zero paired outcomes. [Task board and costs](../bench/board-article-orders-1-claude.md)

### Prospective decision screen, 27 November

The guide’s [multiapp section](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5#explore-context-in-multiapp-workflows) concerns relevant information outside the sources a request mentions. The old worksheet lacked the stock figures needed to finish at all. Reuse both frozen order cases and their ordinary controls. The shared evidence-synthesis materials require qualitative judgments and the existing feed/report contracts grade software behavior. Add three distinct local mock decisions in which the named record already supports a complete, plausible answer:

- A renewal desk can quote the standard rate; an executed amendment changes the applicable price.
- A different account has a proposed concession; its unsigned draft leaves the published price in force.
- A service desk can accept a scheduled visit; a building closure and a matching calendar exception change the visit date. An unrelated closure provides a scope check.

Freeze the records, task identities and keys before execution. Grade only the business decision requested, with frozen formatting shared by both arms. On the two old tasks retain the original quantity/allocation checks. Both arms receive identical requests, files and tool permissions on the same pinned Opus 5.5 medium worker. Use the ordinary default system prompt in A; append only the guide’s literal exploration sentence to that same system prompt in B. Keep the source text in the private material store with a pinned digest. No rewritten user instruction, live app or model judge.

Run two ordinary workers per missing case first. Stop before all treatments if every relevant decision passes both controls. Otherwise run one treatment per case, including the routine order. Count gains or losses only against two agreeing controls, report split controls separately, and report both-pass and both-fail ties. Keep protected records intact. Apply the bank’s three net source gains for a promising signal and two losses for its harm flag; inspect any routine regression before recommending further work. Record worker seconds, processed tokens and tool invocations separately. A gain on these authored decisions is development evidence limited to the tested mock records.

The [five-case board](../bench/board-article-decisions-1-claude.md) and [recipe](../bench/article-decisions-1-claude.json) reuse all four order controls. The new private key manifest is `83ba66327767cfbfe40ec7ba47adb92cc45382c1e7d39cd3c7776935c716a6ba`. To prepare another checkout, copy the code-block sentence from the guide’s multiapp section followed by one LF into `sources/o01.txt` under this bank’s private directory. The [registered treatment](../bench/article-decisions-tricks.json) checks the SHA-256 before use. Run `uv run briefbench bench --bench bench/article-decisions-1-claude.json make` and use `run explore-broadly --plan` with the same bank. The estimate here is six new controls (900,000 tokens) and up to five treatments (534,400). Including 168,800 already spent on exact controls gives 1,603,200 tokens if completed as estimated. Five-minute workers, the persistent six-million-token comparison guard, and stops for unknown usage, failures or isolation flags apply. This was the estimate before the 27 November run.

Offline preparation checked all three frozen graders against five correct outputs and seven plausible wrong decisions. A stand-in worker verified that ordinary runs kept their normal system prompt and the treatment received the source line only through the system argument. Both Python 3.11 and 3.14 passed all 813 offline tests. The four reused workers took 44.5 summed worker seconds and issued 12 tool calls.

### Five-case decision results, 27 November

All ten ordinary Opus 5.5 runs produced the correct final decision at medium effort. The four source cases passed 8/8 and the routine dispatch sentinel passed 2/2. Both workers on each new case used the executed renewal price, retained the standard price with an unsigned concession, or selected the confirmed make-up date for the correct ticket. In all six new traces the ordinary worker listed files and opened the relevant supporting records before writing the decision. A single shell invocation could read multiple records.

| Workers | Runs | Correct decisions | Summed worker seconds | Processed tokens | Tool calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| New decision controls | 6 | 6 | 69.7 | 256,060 | 18 |
| Reused order controls | 4 | 4 | 44.5 | 168,800 | 12 |
| All ordinary controls | 10 | 10 | 114.2 | 424,860 | 30 |
| System-instruction treatment | 0 | — | 0 | 0 | 0 |

The registered control ceiling stopped the comparison. There are zero treatment pairs, so gains, losses, either tie type and the instruction’s incremental resource use are unmeasured. There were no failed attempts, exclusions, timeouts, missing usage receipts, protected record edits or outside-access flags. These small local exports let a worker list and read the relevant records cheaply. The result gives no basis to expand the campaign or to infer an effect in live connected apps. The runner checkout contained uncommitted changes. The record retains the frozen source, worker settings, task and grader digests. [Per-worker results and usage](../bench/board-article-decisions-1-claude.md#final-decisions-and-resource-use)
