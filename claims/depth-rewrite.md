---
id: depth-rewrite
title: Have the model write a deeper version of the prompt
source: Felix Rieseberg, "How to be more ambitious: A tutorial for humans with models", 13 Oct 2026
url: https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/
retrieved: 2026-11-04
kind: domain-method
status: candidate
skill_fit: no
experiments: [article-retail-methods-1-codex.shared-analysis]
---

## Claim

Rieseberg's essay asks for depth: work the way a field's best professionals do. Its rewrite technique has the model write a deeper version of the prompt after stating what a top professional would do that wasn't asked, the rawest material, their methods and tools, and what outside check would show the result is right. This list follows the project's earlier design, at commit b5e2867 ([design history](../docs/design-history.md)); the value report names only the last question.

## Outside evidence

- The value report rates it untested: no study.
- Automatic rewrites can drift from intent. On real chat prompts, 26% of rewrites fell short of full preservation ([Sarkar et al.](https://arxiv.org/abs/2503.16789), 2025; older models, with GPT-4o and Llama-3-8B as rewriters). Rieseberg asks to keep the task's size fixed while changing the evidence and method. Deliverable expansion would be a fidelity failure in this comparison.
- The report rates a related claim from the essay, insisting on the instruments top professionals use, partly supported. The problem is real: data-science agents averaged 2.58 methodological failures per pipeline, and hints naming a specific pitfall cut failures toward zero for two of three agents ([Li et al.](https://arxiv.org/abs/2610.14115), arXiv Oct 2026). The generic instruction is untested, and more methods give more chances to fish for a low p-value ([Rewolinski et al.](https://arxiv.org/abs/2604.11003), arXiv Apr 2026).
- The report calls the rewrite's last question, what outside evidence would prove the result, the useful part.

## Fit with the brief skill

Naming the professional's methods, tools and sources chooses how to solve the task. The skill preserves the user's requirements and leaves that choice with the downstream worker unless the user specifies a method.

## Proposed comparison

The retail quarterly memo is the source task, with the routine signed-totals check as a contrast. Give both arms the same summaries, detail, definitions and downstream tools. The control worker receives the original request. A metered rewriter in the treatment identifies professional work the request omits, the closest available source data, suitable methods and an independent check, then saves a revised request for a fresh worker. Keep the same requested deliverable and input permissions. Retain the proposed changes and the exact executed request as separate private records.

Grade the rewritten prompt for fidelity before treating any outcome improvement as a gain. Grade final reports in a blind matched review for accuracy, support, actionable depth and burden. Record both the rewrite and execution costs. A substantive check or analysis plan in the rewrite has value only if the final report carries it out appropriately.

## Status

**26 November development result.** The stronger controls already showed the requested depth. [Independent review, measured outcomes and cost](../docs/status/2026-11-26-agent-reviewed-comparisons.md#r11)

**Earlier protocol and preparation**

The earlier inline add-on remains a historical design. The metered rewrite and
fresh execution are prepared in the R03/R06 bank, with the R11 criteria in its
shared control rubric. The cold estimate is four shared controls, two rewrites
and two possible fresh executions, about 1.2 million processed tokens. Once the
four controls exist, the R11 estimate drops to at most four new calls and about
600,000 processed tokens. The local rehearsal used scripted workers. Subscription capture needs
rubric approval and real fidelity and blinded outcome reviews.
[Task board](../bench/board-article-retail-methods-1-codex.md#r11)
