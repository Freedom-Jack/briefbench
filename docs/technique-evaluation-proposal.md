# 1. BriefBench proposal for evaluating unfamiliar prompting techniques

[2. Product review and clarifications](technique-evaluation-baseline-review.md) · [3. Designing research from first principles](technique-evaluation-first-principles.md) · [Current design](design.md#current-research-decisions)

> **Original discussion draft, 22 December 2026.** This English edition preserves the proposal's reasoning, examples and open questions. The proposal itself did not change the rules, bank, earlier conclusions or daily `brief`. It authorized no development, deletions or experiments.

**Find public techniques worth including in everyday Brief.** Explain when they improve results and where they cause harm. Filter out pure preferences, define benefits across three layers, inspect and update the shared bank, then run the full comparison within a predefined scope.

**The bank can shrink.** When adding cases or changing models, review the affected cases. What useful judgment would disappear if a case were removed from the next edition? Retire cases with no independent value to keep full coverage affordable.

## 1. Distinguish personal style, task requirements and improvements

A single recommendation can combine a preference, a procedure and a promise. Separate the claims. **If the user had no preference about the method, could this change still improve the same piece of work?**

| Source statement | Example | Treatment |
|---|---|---|
| Personal preference | A naming style, palette, layout or visible plan throughout | Record the source and reason for exclusion. Pure preferences warrant neither an experiment nor a rule in Brief. |
| Existing requirement | Compatible interface names or an audit trail | Give both arms the requirement. Check it under correctness and preserve it in the brief. |
| Extra work | Another report or the output of every command | Delivering the extra material earns no benefit by itself. Assess a separate claim of fewer missed defects or less rework on its own merits. |
| Method intended to improve results | Planning before implementation, a different review method or choosing a model by task | If an outcome can be assessed independently of following the method, inspect coverage and evidence. Flag a missing assessable goal in the source. |

**A process can be the intervention. Give credit for its consequences.** For a recommendation to plan, implement and verify, let the ordinary arm plan and verify on its own. Give the technique arm the explicit process. Both carry out the same project under the same information, permissions and budget rules. Even when both write plans, compare functionality, omissions, subsequent changes, elapsed time and human corrections.

Similar products with less rework can still produce a benefit in use. Without a discernible improvement in outcomes, risk or cost, there is no basis for adding a default. A small-sample tie describes only that observation.

The [earlier planning experiment](https://github.com/Freedom-Jack/briefbench/blob/2f235383e1afb319c64f2d3ad171f943fb771fed/bench/public-evidence.json#L189) stopped at specification decisions. It cannot establish final project quality. [Rationale comments and page styles](https://github.com/Freedom-Jack/briefbench/blob/2f235383e1afb319c64f2d3ad171f943fb771fed/bench/2026-12-18-findings.md#L129-L132) were assessed by the presence of a comment and the disappearance of specified styles. A quality claim needs evidence such as an independent maintainer making a correct change faster or target users completing an operation more accurately. The reviewer's taste in prose or visuals carries no weight.

## 2. What the three layers measure

**Choose the outcome most likely to change the decision, then specify what must be protected.** One comparison can supply observations for all three layers.

| Layer | Question | Useful evidence |
|---|---|---|
| Correctness | Was the required work done within the constraints? | Verifiable results, explicit requirements and permissions. A justified refusal can qualify. |
| Quality | For the same goal, which product is more useful and by how much? | Count important omissions or use a blind, predefined rubric. The product might be a reply, a portfolio of options or a complete interaction. |
| Use | Who saved time, redid less work, made fewer mistakes or reached a better decision? | Actual time to a usable result, human corrections, follow-up tasks and decisions. Simulation supports conclusions within the simulated setting. |

For a waiting-time claim, use the third layer as primary and check the first two for omissions or degradation. A readability claim may support a quality-only report. Distinguish inapplicable, unmeasured and measured but inconclusive outcomes.

The [existing offline quality workflow](https://github.com/Freedom-Jack/briefbench/blob/2f235383e1afb319c64f2d3ad171f943fb771fed/docs/technique-selection.md#quality-workflow) can compare raw differences, ordinary-arm variability and independent blind reviews after both products qualify. The layers identify what was measured. The [two-tier method](https://github.com/Freedom-Jack/briefbench/blob/2f235383e1afb319c64f2d3ad171f943fb771fed/docs/METHODOLOGY.md) describes evidence strength. Whether the technique belongs in `brief` remains a product decision.

### State what could change the decision before seeing results

Use the existing research card. Verify the original and distinguish the author's stated conditions from inferred ones. Label a benefit that the author did not claim as a hypothesis.

> For [people and task], we can observe [signal] when deciding whether to apply this advice. Ordinarily we would [action]. We change only [intervention].
>
> Include [all relevant tasks, sessions or batches]. Observe through [end point].
>
> If [primary outcome] improves by [meaningful amount] while preserving [hard requirements and cost limits], we would [specific change].
>
> Narrow or withdraw the recommendation if [counterexample]. If only [proxy] is observable, our claim is limited to [scope].

Protect the comparison against three errors.

1. **Changing the goal.** Both arms solve the same problem. For exploration, preserve initial constraints and have the user independently evaluate the eventual direction. Avoid having a model define and grade its own goal.
2. **Weakening the control.** Give both arms the same opportunities to ask, look things up and correct mistakes. Hold everything else constant for wording studies. Verify actual switches of model, native commands and multi-turn operations. Record additional resources. A combined intervention supports a conclusion about the whole bundle.
3. **Losing failures.** Decide in advance whether the unit is a delivery, batch or complete session. Repeated attempts belong to the same case. Keep all assignments and distinguish no activation, failed activation, abandonment, timeouts, missing observations and exclusions.

### Score consequences in a way people can interpret

**Challenge the measure itself.** A different approach that achieves the same result should score similarly. A result that perfectly imitates the steps while introducing a critical error should score worse. A check that cannot pass both challenges can only establish that the action occurred.

These checks draw on [research into gaps between objectives and measurements](https://arxiv.org/abs/1912.05511) and [CheckList behavioral testing](https://aclanthology.org/2020.acl-main.442/).

- **Keep hard limits.** Record specific failures and severity. Wins on easy tasks cannot erase a predefined unacceptable harm. A small sample without a rare accident cannot establish safety.
- **Keep effect sizes.** Report original units and paired differences. For open-ended work, randomize order and hide the prompts and arms. Rate A clearly better, A slightly better, equivalent, B slightly better or B clearly better. Allow insufficient evidence. Explain the consequence for the task. An independent blind model review is advisory.
- **Show trade-offs.** Report quality, waiting, human effort and usage together. Specify the gain worth extra cost and the minimum acceptable quality when saving resources. Failure to detect a difference cannot establish equivalence. Keep unlike trade-offs separate.

For example, two research recommendations may both be factually accurate. If the decision comes first in the rubric, correctly identifying a condition that would overturn it can be a clear advantage. When both support the same decision, easier verification might be a slight advantage. Missing original evidence can make the comparison inconclusive. Time saved during review still needs direct measurement.

Report wins, losses, ties and their magnitude. Separate joint passes, joint failures, disagreements, missing data and exclusions. Mark control-only work as unpaired. If an apparent difference is comparable to ordinary rerun variation, leave the direction open. A single pair is a case observation.

**Keep unexpected findings visible.** A technique might fail to speed delivery yet reveal a wrong direction earlier. Record the observation and counterexamples, then test a separate hypothesis on fresh material. Preserve the original speed conclusion.

## 3. Coverage for a full regression

**Within one edition, general techniques share the full core and specialist techniques use the full applicable batch.** Check the bank for coverage of benefits and harms. Resolve gaps under Section 4 before freezing the version, applicability, case list, measures and stopping rules.

The [existing default screen](https://github.com/Freedom-Jack/briefbench/blob/2f235383e1afb319c64f2d3ad171f943fb771fed/docs/bench.md#L534-L543) usually selects eight tasks from the relevant family and two from others. Equal counts can cover different tasks. The [expanded bank](https://github.com/Freedom-Jack/briefbench/blob/2f235383e1afb319c64f2d3ad171f943fb771fed/docs/bench.md#L727-L740) can leave default selection intact. The following rules were proposed.

| Object of evaluation | Full batch | Error to prevent |
|---|---|---|
| General claim across contexts | Entire shared core and relevant specialist cases | Selecting only hard tasks with room to improve and missing delays, unnecessary edits or questions on easy work |
| Specialist technique with a known trigger | All applicable core and specialist tasks, predefined boundary cases and negative controls | Observing only ideal conditions and missing applicability limits |
| Recommendation rule or candidate Brief version | Entire core and affected specialist batches, including requests where the rule should and should not apply | A standalone benefit concealing wrong activation, dropped requirements or conflicts with existing rules |

Represent common work and important risks in the core. Include easy tasks, present and missing information, and true and false premises. Keep cases requiring particular inputs, tools or environments in specialist batches. Reserve independent material outside repeating regressions.

For example, compare high resolution on dense and ordinary images. A pure text task needs no image, but a Brief that recommends resolution must still handle text normally. A general claim for planning cannot rely on complex coding alone. If only complex tasks benefit, report the full original result and reserve the narrower condition for independent confirmation.

### When is coverage complete?

- Define eligibility and exclusions in advance. Missing reviewers, tools or budget leave work incomplete. They do not change applicability.
- Report planned, completed, failed, missing and excluded cases with reasons. Separate gains on applicable work, changes on ordinary work and losses on risk cases. Every planned case needs an interpretable result for full coverage. Observed failures count as measured.
- A small batch may eliminate a harmful candidate. Report the actual scope of an early stop. Perfect control correctness still leaves quality, cost and regression risk to inspect.
- Keep the core lean. Merge duplicate scenarios and reuse controls when model, task, permissions, interaction and scoring match. Several outcomes on one task still represent one independent scenario. Full coverage alone establishes neither effectiveness nor eligibility for adoption.

## 4. Extend and consolidate the bank

**Check the gap before adding a task.** Look for reusable cases or combinations, then check whether scoring can detect improvement and degradation. If an existing project supports a follow-up edit, add the maintenance task and an independent check. More cases of the same kind cannot supply a missing model activation record or long-term user feedback. Add only the smallest reusable set when the situation itself is absent.

**Consolidation covers five actions.** Review affected cases and techniques whenever proposing new cases, changing models or tools materially, or discovering a scoring defect.

| Action | Decision |
|---|---|
| Deduplicate | Merge variants that change only names, numbers or wording and detect the same mistakes. Retain distinct causes of failure. |
| Strengthen | A single project may support functionality, regression, later maintenance and time checks. Give each judgment its own evidence. Repair weak scoring directly. |
| Share | Place qualifying cases in the next core or specialist edition. Index conditions and risks so every applicable technique can reuse them. |
| Revisit | Inspect coverage of prior claims. Identify findings that still apply, evidence gaps and useful follow-ups. Preserve dates and scope. No automatic reruns. |
| Refresh and retire | Update, replace, move into a specialist batch or remove tasks as models and work change. The next edition can be smaller. |

### Which cases should disappear as models improve?

Repeated perfect controls signal a review. Supplement the [existing retirement rules](https://github.com/Freedom-Jack/briefbench/blob/2f235383e1afb319c64f2d3ad171f943fb771fed/docs/bench.md#L505-L522) with a review after model upgrades. Check sensitivity to quality, time and risk as well as substitutability.

| Finding | Next edition |
|---|---|
| A simple task still catches unnecessary questions, scope expansion or planning overhead | Keep a small representative set. Reliable control success makes regressions easy to spot. |
| The task is realistic but the remaining check is only that it ran | Strengthen the check or add a realistic boundary. Keep the old version for historical interpretation. |
| Only a specific smaller model, tool or interaction exposes the failure | Move it to the relevant specialist batch. |
| The task is obsolete or no longer distinguishes results or protects a unique common situation or risk | Remove it from future runs. Leave the slot empty if coverage is intact. |

Suppose four small repairs from one template pass reliably and one catches the risk of a broad rewrite for a tiny change. Retire three. If another common task already protects that situation and risk, retire all four.

**Compare coverage and cost before and after every change.** Explain which decision warrants each addition. Record the date, model, edition, reason, replacement or remaining gap and affected techniques for each removal. Preserve older tasks, graders, results and denominators. Never remove a case merely because a candidate lost it. Across editions compare only compatible common cases and reassess controls after scoring changes.

## 5. From experimental results to daily Brief

**Distinguish the effect of the original advice, the conditions for recommending it and the incremental gain in Brief.** Compare the advice with ordinary practice. Within the permitted scope, compare never applying, always applying and conditionally applying it. Finally compare current `brief` with a version that adds only this candidate. Account for interactions, ignored recommendations and operational burden.

Suppose quality is equal. The method saves six minutes where applicable and costs two minutes elsewhere. On a balanced test set, always applying it saves two minutes per task. If only one in ten everyday tasks qualifies, always applying it costs an extra 1.2 minutes on average. Savings require applicability above one quarter. **The test set's composition cannot establish real-world frequency.**

**Use only information available at decision time.** The executor can see that a first attempt failed. Brief writing the initial prompt cannot. A workflow that changes method after failure can be evaluated as a whole. Avoid selecting failures afterward and assuming an initial rule would have recognized them. Count correct triggers, false activations and misses. Include the cost of selection. Without a reliable signal, retain a conditional result and defer default use.

Recheck the conditions after a change in model, tool or population. Even a gain in everyday use must pass the existing fit, validation and release process. Preserve the user's goal. Only verified, applicable setting or command recommendations may appear outside the brief. The user controls activation.

For every claim, explain the conditions, comparator, effect size, cost, unknowns and recommended next step. Include the bank version, coverage achieved and separate decision on inclusion.

## 6. Check whether the method works on unfamiliar techniques

These hypothetical situations probe the evaluation method. They create no source entries or bank cases.

| Proposed benefit | Attractive but misleading signal | Observation that could change the decision |
|---|---|---|
| Abstaining under uncertainty reduces misleading answers | More answered questions are correct | Count correct, incorrect, justified abstentions and needless abandonment across all requests. Check eventual resolution. Abstaining on everything also avoids wrong answers. |
| A portfolio of options survives changes | Polished options with different wording | Treat the portfolio as one product. Hold back a plausible change. Check whether a fallback works when the first option fails and record selection effort. |
| Discarding stale project information | A shorter reply and clearer summary | In later sessions check both withdrawal of invalid conditions and preservation of current constraints. First-turn evidence leaves the long-term effect open. |
| Novices can later work independently | More immediate correct answers with help | Give a different task after a delay and observe unaided performance. Without suitable participants report only the immediate result. |
| Less user intervention | Fewer questions and revisions | Verify that the user received a usable result. Distinguish a correct first approach, private user repairs and abandonment. |
| More consistent batches | A higher mean score | Compare worst results, severe failures and variation at equal workload. A single success cannot establish stability. |

**A denominator can reverse the conclusion.** Of 12 answerable questions, ordinary work gets 10 right and two wrong. The technique gets eight right, none wrong and abandons four. Accuracy among answers rises from 83% to 100%, while the number of correctly resolved requests falls by two. The decision depends on the cost of the two errors avoided and who finishes the remaining work.

### Proposed next steps for discussion

Start with an offline comparison using existing cards, bank cases, products and [quality coverage work](https://github.com/Freedom-Jack/briefbench/blob/2f235383e1afb319c64f2d3ad171f943fb771fed/docs/research/quality-coverage/report.md). This requires no fresh model calls and preserves earlier technique verdicts.

1. **Find mistakes on old examples.** Hide results and conclusions. With each method decide whether to study, what to measure and what to cover. Then inspect the evidence for preferences mistaken for gains and valuable gains missed.
2. **Review bank changes.** Compare rosters for common work, major failures and misuse. Explain gaps filled and effects of removals. Estimate full-batch model usage and human time.
3. **Validate on unseen material.** Freeze the method first. Reserve later genuine articles and tasks outside the design set. Keep paraphrases, renamed techniques and template variants on the same side. Sample both retained and rejected ideas. Have independent reviewers inspect originals, tasks and evidence before comparing both methods. Leave insufficient material unverified.
4. **Decide whether to continue.** Compare false admissions, misses, unsupported conclusions and human review time. Report denominators and concrete disagreements. Correctly identifying missing evidence for a novel goal is useful. Stop at the document stage if important errors do not fall or the extra review costs too much.

**Open questions in the original draft.** Which gains warrant a change in everyday use? Which rare harms are unacceptable? Which judgments require actual users? Leave these trade-offs open without a universal case count, repetition count or exchange rate between quality and cost.
