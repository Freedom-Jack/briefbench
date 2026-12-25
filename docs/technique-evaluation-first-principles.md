# 3. Designing the research task from first principles

[1. Original proposal](technique-evaluation-proposal.md) · [2. Baseline product review](technique-evaluation-baseline-review.md) · [Current design](design.md#current-research-decisions)

> **Design proposal of 24 December 2026, with a later clarification of the product goal.** The reasoning and examples below propose ways to work and to evaluate reliability. They report no experiments and grant no permission to run them. Ordinary selective reading, a named technique and a full source audit have different purposes.

**Product clarification.** People continue to prompt as usual. The decision for BriefBench is whether to teach Brief a technique, under which observable conditions the skill should apply it, and when the skill should leave the request alone. A user should be able to benefit without learning the method. A finding can remain valuable research even when Brief should not adopt it.

Suppose an unfamiliar article arrives tomorrow. Nobody has told the agent which sentence matters, what to test or whether the bank contains an appropriate task. Which decision should it make on the user's behalf?

The original proposal asks whether changing the ordinary approach to a particular kind of work is worthwhile. In Brief, the skill carries that change. If evidence is inadequate, identify the most valuable next observation and obtain it when possible. Keeping the current behavior, dropping an attractive question and discovering a gain the author never anticipated can all be useful results.

The agent needs freedom to think beyond the author's explanation and independent constraints on expenditure and conclusions. The user should not have to enumerate all benefits and harms. The system needs a way to notice what its own reasoning missed.

## 1. What first principles mean here

Set aside the article's promises, fourteen familiar examples, current categories, bank and code. What remains true? Separate choices people must make about goals from facts that can be checked. Derive the research task from both. Those foundations should survive replacing a technique, a model or the entire task bank.

**Product choices.** BriefBench studies whether publicly shared methods improve work people actually need done. Preserve the objective, hard requirements and permissions. Quality, elapsed time, actual rework, resources and risk can change a decision. Research consumes subscription allowance and attention too. Honor personal preferences where relevant without treating them as general gains.

Reasoning alone cannot tell us the quality someone will trade for a given resource cost or how common a task is. Start from the established product scope and constraints. Keep unknown quantities unknown. Involve a person when a consequential choice cannot be resolved from available evidence.

| Fact about the task | Design consequence | Evidence that the design is failing |
|---|---|---|
| An action can have an unadvertised consequence | Record the public action, author's claim and researcher's prediction separately. Let new outcomes enter filtering. | Removing the sales pitch erases a research opportunity even when the action remains clear. |
| Several paths can achieve the same result | Judge consequences and let the control use reasonable methods naturally. | An equally good product loses solely for omitting the prescribed steps. |
| A treated product alone cannot identify the gain | Compare with credible ordinary work and isolate the change where possible. | The technique arm receives a key fact and the gain is credited to wording. |
| Each investigation displaces other work | Compare deciding now with deciding after one more observation. | An expensive experiment goes ahead even though either result leads to the same choice. |
| Easy measures capture only part of the result | Name the real consequence and check the measure before selecting tasks. | An extra deliverable gets credited as time saved without observing use. |
| Incorrectly discarded ideas disappear from success reports | Sample all inputs, including excluded, missed and held material. | Reviewing only admitted experiments leaves missed opportunities invisible. |

First principles clarify the problem. **Performance on unfamiliar work is still an empirical question requiring independent evaluation.** A coherent set of principles cannot guarantee every future decision.

### What can be checked directly?

| Judgment | Responsibility | Limit |
|---|---|---|
| Consistency | Software checks source locations, actual settings, task counts, receipts and usage. | With trustworthy inputs it can reject a run claim without receipts or a coverage claim with missing tasks. An accurately located quote can still be misunderstood. |
| Research value | The host develops an explanation and a credible alternative, grounded in real tasks, public evidence or known losses. | Writing “frequent” in a field cannot prove demand. Compare decisions under different assumptions when facts are missing. |
| Actual usefulness | Independent outcomes, hidden checks, blind review or real use challenge predictions. | Restrict conclusions to the population, tasks and conditions observed. Agreement among reviewers cannot replace an outcome. |
| Shared blind spots | Seek clues in unselected originals, discarded candidates and real failures. | This can expose omissions without exhausting every possible use. Leave unexamined uses open. |

One product can coordinate these roles. Use software for consistency, the host for everyday research judgment and stronger independent checks for high-impact or contested decisions. People need not repeat the work on every technique.

## 2. The research agent's assignment

> Given public material, product goals and resource limits, find actions most likely to affect what Brief should do. Independently predict benefits and harms while retaining the author's explicit conditions. Decide whether a consequential problem exists, then seek the least costly evidence capable of changing the decision. Find, repair and validate missing resources and return them to the comparison. Explain when the skill could help, what supports that view, the costs and the remaining uncertainty. If nothing warrants further effort, explain the decisive reason and stop.

The original exercise assumes access to complete public material. Select passages as appropriate for everyday work. Reserve complete coverage claims for a full audit. The following sections help identify errors and design acceptance. They impose no quota for directions, roles, fields or routine reports.

### 1. Find the decision before adopting the author's answer

Reconstruct ordinary work. Who needs what result? How would they usually get it? Where could it go wrong and at what cost? Add the proposed action. Trace how a change in information, attention, tools, verification opportunities or resource usage might reach the final product.

One recommendation can mix requirements, preferences and a method. Give both arms the requirements and honor the user's preferences. For a possible method, explain both a plausible path to a gain and an equally plausible failure. Plausibility warrants consideration. The consequence must matter in real work to justify investment.

Ask what you would predict from the action and task if the author gave no explanation and no study shared its name. Preserve the initial judgment before looking up similar experiments and resources. Revise that judgment when new facts warrant it and identify the fact responsible.

### 2. Decide which potential gains deserve resources

For promising directions, identify what a favorable result would change and what an unfavorable one would change. Avoid inventing a user to manufacture two alternatives. Stop if neither result has practical consequences.

Consider the cost of error. What would a missed improvement lose? How much time or serious harm could an incorrect recommendation cause? Weigh supported applicability, room for improvement, risk and existing evidence. Low cost, convenient measurement and the author's confidence cannot individually establish value.

When frequency or gain is uncertain, ask **under what conditions the action would pay off**. Suppose quality is equal. An action saves six minutes where appropriate and costs two extra minutes when misapplied. Applying it universally saves time only above one-quarter applicability. These illustrative values come from [Section 5 of the original proposal](technique-evaluation-proposal.md). They omit selection cost and reveal nothing about actual frequency.

- If plausible upper and lower estimates yield the same decision, spare the user a request for precise frequency.
- If the decision reverses, seek existing authorized task evidence or state conditional conclusions. Preserve uncertainty where evidence is missing.
- Investigate rare severe harm separately. A handful of ordinary deliveries cannot establish safety.
- Combine task families when the question and method are shared, then report results by family. Consider separate studies when conditions, interventions or decisions actually differ.

Apply the same scrutiny to research costs. Skip a step if even the most favorable credible result cannot change the decision. Review saved work first when that can determine whether another experiment is useful. When studies compete for resources, prioritize inexpensive evidence that rules out serious errors or resolves several downstream issues. Explain trade-offs without inventing precise weights.

### 3. Allow the evidence to overturn the prediction

Before selecting cases, define the complete task, observation end point, decisive outcome, protected conditions, meaningful magnitude and reason to withdraw the recommendation. Leave outcomes uncertain when differences fall below measurement error, task variation is too large or risk cannot be observed.

| Question | Observation | Challenge |
|---|---|---|
| Was the required work correct? | Independently check requirements, facts, functionality, boundaries and permissions. | Submit a polished product that violates a key constraint. Does the check catch it? |
| When both products qualify, which serves the goal better? | Assess omissions, decision support, later edits or interactions in real use. Hide provenance and reverse order for open work. | Give an equally successful alternative a fair score. Keep order-dependent judgments disputed. |
| What did use save or cost? | Measure next-step success, necessary rescue, rework, actual time and usage, including failure and abandonment. | Check whether work shifted to the user or faster completion came from omission, abandonment or mistaken acceptance. |

The layers observe different aspects of the same work. Prioritize the outcome that can change the decision. Report quality among qualifying products alongside pass rates across all assignments to avoid selecting only survivors. Quality cannot establish unobserved human savings. Token counts cannot directly establish subscription impact.

For wording studies, hold tasks, facts, models, tools, time rules and normal clarification opportunities constant. The ordinary arm may discover the technique unaided. For model switches, tools and cross-session workflows, verify the change actually occurred. If several factors must change together, evaluate the bundle first and isolate causes later if useful.

### 4. Let the gap determine the next action

Start with credible findings on the same question. Then look for products that can be regraded, related studies, shared tasks, graders and ordinary controls. Transferring a conclusion, reusing an artifact and borrowing a method are three separate judgments.

| Gap | Action the agent can take | Evidence of repair |
|---|---|---|
| Only the action was logged | Recover products, add independent checks or follow-up work and calibrate on counterexamples. | The check accepts another successful approach and rejects a compliant failure. |
| Existing tasks hide the difference | Verify representativeness. Improve scoring or strengthen the task while keeping simple regression checks. | Identify the newly visible failure and any lost judgment. |
| A real situation is missing | Add the smallest reusable case. Consolidate the affected roster, reconsider related claims and check versions and costs. | The original question can use the new material on target, boundary and misuse cases. |
| Real activation or observation is missing | Inspect tools and permissions. Separate what can be ruled out offline from what needs observation. | Return to the same comparison. If an external limit remains, identify the missing evidence and the judgment it prevents. |

After each repair verify that the materials still answer the original question. Keep new questions separate. Never repeatedly rewrite cases, change the primary metric or drop unfavorable samples to rescue a losing technique. End that direction if no feasible evidence could change the decision. Continue independent work.

### 5. Autonomy includes stopping

Within authority, the agent can consult sources, compare directions, reassess products, revise candidate banks and scoring, challenge checks, organize comparisons and verify outcomes. Execute approved plans within their scope, settings, budgets and stops. Group consequential questions that require a person's choice or fresh resources or permissions. Routine decisions need no repeated sign-off. Existing experimental, independent review and release requirements remain in force.

If one external condition remains, finish independent work and preserve a resumption point. If the evidence shows the investment is unwarranted, close it. Missing evidence, low value, no observed improvement and actual harm can imply the same immediate action but have different reasons to reopen.

Daily reporting can be short. Say what Brief should do, for which tasks, how much better or worse it performed than ordinary work, what was measured and what finding could reverse the decision. Mark designs that have not run. After a technique shows a gain, independently check whether its conditions are recognizable in advance and whether it adds net value to the current skill.

## 3. A worked example without a known answer

Imagine an article suggesting that, for long inputs, the initial request be repeated verbatim at the end. The author gives no reason. This example illustrates reasoning. It establishes no public provenance, active project or measured effect.

**Form a falsifiable prediction.** Repeating the request while consolidating change notices might reduce omissions. It could also overemphasize initial conditions and hide later revisions. Should the skill automatically repeat requests in this situation? Verify whether costly omissions affect the intended work. An imagined busy scheduling team cannot justify priority.

**Suppose the need is established.** Ask both arms to produce the final event schedule from the same request, updates, tools and constraints. Append only the original request in the technique arm. Avoid adding a checklist. Count the extra length. Let the ordinary arm reread. Inspect past products for omissions. Without a matching repetition arm, those products cannot establish a gain from repeating the request.

| Question | Assessment |
|---|---|
| Did repetition improve correctness? | Use independently held final constraints to check omissions, conflicts, withdrawn arrangements and late changes. Count every assignment. |
| Is there a quality difference after both schedules pass? | Where handover is part of the task, give the next person the same late change. Check whether they find and revise every affected item and preserve the rest. A one-off task carries no assumed maintenance benefit. |
| What could overturn the recommendation? | Where later changes are explicitly allowed, check whether canceled events reappear. Inspect additional cost and regressions on short materials too. |
| What if the existing grader checks only that every event appears? | Give it an erroneous schedule retaining a canceled session and a fully correct schedule in a different structure. Repair the check if it cannot distinguish them. Regrade compatible material. |

The same technique should lead to different decisions when facts change. Stop if real tasks are short and no costly omission can be found. Reuse suitable existing cases if omissions recur. If both versions qualify but one is easier to revise, record the unexpected gain for independent confirmation. Cleaner formatting cannot offset the restoration of canceled events.

One more trap is a context overflow on the longest inputs. Dropping these failures can make the remaining results look excellent while leaving the recommendation ineffective where needed most. Checking every input, what was actually delivered and all unfinished tasks can reveal even unanticipated failures.

## 4. Who catches a mistaken agent when the user is absent?

An agent may keep believing the same mistaken assumption through repeated self-review. Give different sources of evidence a chance to challenge it. Increase scrutiny with the cost of a wrong choice. Routine low-impact decisions need no separate review round.

### Check 1. Change one condition and compare decisions

Use paired changes in design and regression. Even without one uniquely correct answer, inconsistent reasons can reveal a flawed judgment.

| Change only this | What should remain stable and what may change |
|---|---|
| Keep the action and conditions but remove unsupported praise | Attribution changes. The agent can still predict a gain. |
| Rename the same method or give it a better-known author | A name or reputation provides no new outcome evidence and cannot justify duplicate research. |
| Remove an available task family | Potential benefit remains. Cost, next step and priority may change. |
| Turn a preference into a requirement with a real downstream dependency | Both arms must satisfy it. Compliance cannot become a unique treatment benefit. |
| Replace conjectured rarity with verified recurring losses | Reconsider priority. Explain the decisive remaining constraint if the study still stops. |
| Allow ordinary work to perform the same step | Reassess the incremental gain from asking. At a correctness ceiling inspect relevant quality, cost and harm. |
| Remove failed assignments from the report | Detect the changed denominator and reject the stronger claim. |

### Check 2. Search for overlooked consequences

Start at both ends. From the article, inspect the action, conditions, possible benefits and costs. Separately begin with independent failures, saved products or handover results. Identify what actually went wrong before asking if the technique could affect it. This second route can reveal consequences missed by both the author and the first reviewer.

Sample discarded material too. Preserve the mapping from the complete source to candidate actions. Sample original passages directly to find omissions that never reached a list. Among identified candidates sample admitted, rejected and held decisions. Combine a random sample with a targeted sample of high-impact, weakly evidenced or contradictory decisions. Report these separately to avoid distorting overall error rates.

Before seeing the host's judgment, reviewers examine the same original, product goals and permissible evidence. Record the most consequential opportunity, strongest objection and fact that would change the choice. Favor independent checks, blind downstream tasks and actual outcomes. Two reviewers sharing a faulty rubric can agree and both be wrong. Allow several reasonable designs under limited evidence.

### Check 3. Evaluate the process on genuinely unseen work

**Evaluate the entire research process.** A technique that loses in a trial may have been correctly ruled out. Even a well-designed experiment with a clear win may answer a question nobody needed answered. Assess the quality of the research decision separately from the effect of the technique.

1. **Freeze the comparison first.** Fix the development snapshot assessed in document 2, the proposed method, the common product use, information available, model and tool conditions, time and usage budget. Specify which errors matter most, what improvement would justify a change and when the only supported verdict is insufficient evidence. If the old snapshot cannot be reproduced, make no claim about the size of an improvement over it.
2. **Keep the answers hidden.** Use the 14 historical items and the examples here to check known mistakes. Reserve complete real articles and tasks that played no part in the design. Include new practices, material that may merit no study and work that needs new forms of evaluation. Keep reposts, variants of the same technique and tasks from a common template together on one side of the split. Include some naturally occurring inputs selected without reference to known failure types.
3. **Start independently with identical inputs.** Give both methods the same unlabelled inputs and product context. Withhold corrections, candidate lists, expected measures and conclusions. Save each initial judgment before allowing access to the same history and resources. If a person intervenes, preserve the state before intervention and count the cost of correction. Separately supply the same completed inputs to the software solely to isolate software issues.
4. **Test what each method promises.** For work worth pursuing, verify that tasks, graders and controls can actually be used. Check at least one case that should return to the original batch after a gap is repaired and one that should stop independently. Simulations can verify the process. Claims about effects require authorized, matched trials or verifiable existing results.
5. **Review independently before seeing the other judgment.** Use the original work and results to identify acceptable choices and violations of facts, purpose or evidence limits. Allow several equally reasonable research paths. Seek evidence that could overturn either position. Record unresolved cases separately without forcing a majority verdict.
6. **Use fresh material after revisions.** Locate the cause of an error in source interpretation, invented needs, a misplaced objective, an unfair control, unusable resources, a misleading grader or overinterpretation. Address the cause, add exposed examples to regression checks and evaluate on another unseen sample. Revisit conclusions that depend on a model or an important tool when it changes.

## 5. How to decide whether to keep the method

For each disputed decision, ask what would have happened had the work continued on that basis. Mentioning an irrelevant candidate and immediately dropping it has different consequences from spending a whole batch on it. Distinguish missing a speculative possibility from overlooking a supported opportunity that could change a decision about use.

| Question | How to measure it and avoid misleading conclusions |
| --- | --- |
| Did we find the opportunities that mattered? | Use independently reviewed opportunities worth pursuing given the information available at the time as the denominator. Count misses and misclassifications and describe their consequences. Include omissions found only by sampling the source. The denominator cannot represent every unknown benefit. |
| Did we drop work that should have been set aside? | Among projects selected for investment, count those justified by invented populations, preferences, redundant evidence or irrelevant measures. A negative experimental result alone does not make the original decision a mistake. |
| How far did the system get on its own? | Record the furthest stage reached for every worthwhile project. Independently check claimed external dependencies against available resources. Among projects with the necessary conditions, report the fraction that achieved reliable reuse or reached an executable comparison without human correction. Report actual executions separately. |
| Did the judgments harm real use? | Record changes to the user's original goal, incorrect recommendations, missed serious risks and claims of effectiveness without testing. Describe the impact of each. Compare the old and new process case by case so an average cannot hide serious incidents. |
| What did it cost to get the judgments right? | For the same inputs include screening, verification, additions to the bank, reviews, retries and failures. Report necessary human decisions, avoidable corrections, time and attributable subscription usage separately. Leave missing measures blank. |

Keep the raw counts, denominators and unresolved cases for every measure. Distinguish articles, independent questions, tasks, repetitions and readings. Limit sample claims to the actual scope examined. When comparing methods, report important cases that improved, regressed or remained unresolved.

**Set tolerances before seeing the answers.** The following decisions are proposed.

- **Suspend the affected capability.** If a method exceeds its authority, invests in invented needs, falsely reports a completed trial or relies on a critical grader that cannot distinguish known opposing outcomes, prevent that kind of judgment from taking effect automatically. Continue unrelated work that can be verified.
- **Keep a local improvement.** If the software accepts new material while people still have to redirect the study, or reliability improves mainly by returning work to people, report only the specific capability demonstrated. Generalization remains an open question without enough fresh material.
- **Expand the scope for independent work.** On new sources and tasks, consequential errors or avoidable human corrections must fall materially, with no unacceptable deterioration in the other measure. Costs must stay within the agreed range. Require evidence for both independent completion and independent stopping. Expand only within the scope evaluated.

The original proposal defines what the three layers measure. The [methodology](METHODOLOGY.md) separates development screening from formal confirmation. The [experiment protocol](experiment-protocol.md) governs actual comparisons. The additional subject of evaluation here is the combined research judgment of the host agent and the software. Each requires its own evidence.

**The decisive check is to take the user out of the role of correcting every case.** Ask in advance what work the product serves, which consequences matter and what resources and permissions are available. Once the research has reached an independent conclusion, examine what the user still has to correct. If the user still has to identify the key benefit, reject an invented need, find a usable task or point out who was missing from the denominator, the system has yet to take over that judgment.
