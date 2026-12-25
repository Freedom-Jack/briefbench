# 2. BriefBench product review of the evaluation baseline

[1. Original proposal](technique-evaluation-proposal.md) · [3. Research from first principles](technique-evaluation-first-principles.md) · [Current design](design.md#current-research-decisions)

> **Scope.** This review describes the local development snapshot of 24 December 2026. Its numbers and implementation gaps belong to that snapshot. Clarifications record product decisions at the time. Recommendations remain open to challenge. Check the actual checkout before describing current behavior.

**When given an unfamiliar article, does the agent still need the user to choose the research direction?** At the time, there was too little evidence to trust it unsupervised. The system could verify source material, consult earlier work, organize some experiments and collect three layers of evidence. It could also block promising unclaimed benefits, accept unsupported assumptions about demand and stall when a new measure was needed.

Keep the controls, scoring, shared bank and usage records. Improve how the research host chooses questions and returns from a repaired resource gap to the original evaluation. Three outcomes matter. Can it drop poor investments, discover worthwhile questions and carry the selected ones far enough to decide?

## 1. Which version this review covers

| Material | Use in this review |
|---|---|
| [Original proposal of 22 December](technique-evaluation-proposal.md) | Establish the goals, reasoning and choices then left open. At the time of review a line-by-line check against the original found only the following day's reading note had been added. |
| Three discussion drafts of 23 December | Trace how the design evolved, especially the restriction on new benefit hypotheses. Those drafts preceded this review and the first-principles proposal. The relevant historical decisions are recorded below. |
| Development tree and local acceptance records of 24 December | Identify what the program allowed, what the host actually did and how far the studies got. The commit alone omitted local changes. |
| Product clarifications | Judge whether the delivered behavior should continue. Keep later choices distinct from what the first draft had settled. |

The baseline includes the host, everyday article entry point, evaluation batches and existing evidence. A function handling prepared inputs establishes only that part. Acceptance of autonomous research has to include the host working from an unfamiliar article.

## 2. Compare the intended and observed workflows

### Original proposal

The following table draws on Sections 1–6. Section 6 evaluates the overall method separately from any technique comparison.

| Step | Decision | Output |
|---|---|---|
| 1. Read and filter | Separate the public action, preferences, shared requirements and extra deliverables. Could the same work improve without a preference about form? | A potential improvement, conditions or reason to stop. Label benefits absent from the source as hypotheses. |
| 2. Design the comparison | Choose the outcome most likely to change the decision. One comparison can inform correctness, quality and actual use. | Ordinary action, isolated change, end point, meaningful gain, risk and cost. |
| 3. Check resources | Inspect history, saved products, shared tasks, graders and controls. Identify the missing element and reuse compatible work. | Fit materials. Repair scoring, strengthen existing tasks or add minimal shared cases where needed. Review the effects of merging and retirement. |
| 4. Freeze scope | For general advice include the full core and relevant specialists. For specialist advice cover all applicable cases, boundaries and situations where it should remain inactive. | Version, comparator, denominator, budget and stopping criteria. Execute within authority. Limit early-stop claims to the observed scope. |
| 5. Evaluate | Keep failures, omissions, disagreements, variation and actual costs visible. Compare quality even after both arms pass. | Where the technique helps or hurts, magnitude, costs and unknowns. Confirm unexpected gains independently. |
| 6. Decide on use and inclusion | Separate efficacy, recommendation conditions and incremental improvement over current Brief. | Applicability, value in use and a separate inclusion decision. |
| Evaluate the method | Find errors with known examples, then compare the old and new methods on real held-out sources and new work. | False admissions, misses, overclaims, corrections and costs. Stop if there is no meaningful improvement. |

The proposal required neither three rounds per technique nor human approval at every step. It left resource trade-offs, intolerable harm and judgments requiring real people for further discussion.

### Reachable workflow on 24 December

| Step | Host and program | Result at the time |
|---|---|---|
| 1. Read the source | The host obtains the original. A URL alone searches local history. Given source text, the program maps locations. The host separates actions, conditions and benefits. | Checks catch invalid quotes and unaccounted passages. Interpretation and missed opportunities still depend on the reader. |
| 2. Attribute the benefit | Explicit effects and identifiable contextual difficulty can proceed. Researcher predictions take another path. | Without a matching prior trial, a new hypothesis exits before the value decision. A historical match can warrant investigation but still cannot open formal assignments on the new hypothesis. |
| 3. Assess value | The host supplies decisions under positive and negative results, frequency, impact, headroom and historical fit. Rules select reuse, regrading, low priority, follow-up or investigation. | Value can be distinguished from executability. The rules have limited ability to establish the truth of frequency and risk inputs. |
| 4. Design and select | The host proposes a control, primary measure, counterexamples and a minimum gain. The program checks profiles, grading, conditions and activation. | Some supported specialist prompts can reach a batch preview. Inferred conditions can block it. Model, command, tool and multi-step changes require actual operation checks. |
| 5. Repair gaps | Offline bank revision, coverage, merge safeguards and costing exist. The host still has to organize the work separately. | On this reviewed entry point, general scope, extra affected panels or guards, and new bank editions can still block a native batch preview. |
| 6. Execute and assess | With authorization and other prerequisites, compatible plans can recover products, attempts and costs alongside independent quality judgments or observations of use. | Code and simulated batches supplied evidence. The fourteen cases yielded no new model experiments, reader-effect observations or adoption decisions. |

## 3. Gaps that affect product value

### 1. Public provenance applies to the technique

Section 2 of the original proposal distinguished unclaimed effects and made room for unexpected gains. The following day's discussion went further. By default such hypotheses would create no experiments, bank additions, priorities or Brief candidates. The development version encoded that restriction in admission and assignment.

**Clarification.** Preserve the public technique and the author's actual claim. A researcher can predict other benefits of the same action and compete for resources on the same value criteria, even without previous trials. A prospective hypothesis can be the primary outcome. A gain discovered after seeing results needs fresh confirmation.

Keep attribution precise. Setting a system role, adding an expert identity to a user request and supplying a professional checklist change different conditions. Mark extrapolation beyond the source. An additional intervention needs its own public basis.

### 2. The host can imagine an audience and use it to justify priority

Of 42 decisions, ten were marked for investigation. Nine used a combination of frequent occurrence and material impact. One used unknown frequency and severe risk. **These are reviewer inputs. They establish neither actual frequency nor that all nine judgments were wrong.**

| Case | Assumption | Review |
|---|---|---|
| X01 expert identity | A team repeatedly handles after-sales support | Support came from an earlier project comparison. The source discussed a system role focusing behavior and tone. Retain the evidence and give additional support research low priority for now. |
| N17 runnable check | The user frequently inspects progress | The source mentioned less supervision. Prioritize correct autonomous delivery, quality, necessary corrections and regressions. Voluntary viewing depends on personal habits. |
| N16 verification evidence | The user often takes over unattended repairs | Command output can be required. Without evidence of verification difficulty, timing readers has low priority. Reconsider when mistaken acceptance or necessary reruns have known costs. |

The proposal and later testing discussion warned against inferring everyday frequency from a bank or an imagined population. The program allowed unknown frequency and rare severe events. The host could still turn a conjectured audience into high priority or deprioritize a useful idea based on an unsupported rarity claim.

**Clarification.** A plausible application supports a hypothesis. Investment requires a link to work the product serves, a decision that could change and a proportionate cost. Keep unsupported frequency unknown and check whether reasonable alternatives change the decision.

### 3. Let the question determine the scope

The prior X01 experiment used three customer-support scenarios twice each. The control passed 1/6 and the role arm 4/6, with disagreement on review. Earlier configuration linked identity wording to dialogue, and the host reused that setting. There was no evidence the new entry point forced the choice. This result cannot answer a frontend question or justify a support rerun by itself.

**Recommendation.** To study whether a task-matched expert role improves the product, verify the action and its placement. Use a common design with separately reported task families such as frontend and backend work. Avoid a separate project per occupation or a pooled win rate across unlike tasks. A frontend-only study supports a frontend-only conclusion. A general claim needs the whole core and relevant specialist coverage.

Existing CSS tasks with fixed page structure can assess obstruction, overflow, readability and some interactions. They can reduce preparation costs while leaving full page implementation and overall visual quality unrepresented. Look separately for same-technique evidence, relevant methods from other studies, and reusable tasks and products. Lack of a previous study under the same name rules out neither of the latter two.

### 4. Three layers can be represented and the wrong one can still be selected

Among the 42 records, 13 entered the explicit or contextual research branch. Six chose correctness, seven chose use and **none chose quality as primary**. A support quality hypothesis took the restricted path. This distribution leaves the program's general ability to assess quality open. The exercise did not show a newly identified quality question reaching a batch.

N17 named both an acceptance command and a stopping condition. Its human-time measure combined voluntary checks, necessary intervention, restarts and corrections. The third N08 subquestion already proposed checking self-correction and regressions on potentially compatible tasks. The earlier N17 comparison only removed exhortations. Both arms passed 8/8 short tasks, leaving the new question unanswered.

**Recommendation.** To isolate the value of identifying a verification method, hold the completion condition fixed. Let ordinary work discover and run the same check. Vary only whether it is pointed out. Look first at hidden defects and regressions, then at open requirements, edge handling and later changes on usable products. Separate discretionary viewing from necessary rescue. With comparable quality, lower rework or subscription use can matter. Build an independent check where possible and label what remains unmeasured.

### 5. Continue research when support is missing

Earlier offline rehearsals could change bank membership, reject mergers that erased unique failures and expose new tasks to old techniques under a chosen edition. The reviewed path also rejected incompatible batches. Preserve these abilities. The missing step was continuity from an identified gap through repair and validation to using the revised material in the same study.

| Missing resource | Work the host should pursue within scope |
|---|---|
| Reusable evidence | Compare related studies, saved products, control conditions and grader versions. Regrade before generating replacements where feasible. |
| Suitable grading | Design an independent outcome check. Challenge it with alternative success and compliant failure. Narrow any claim it cannot distinguish. |
| Task or coverage | Strengthen the original first. Add shared cases for genuinely new situations. Check unique risks, cost and effects on historical conclusions after consolidation. Reconnect the work to the original plan. |
| Activation or observation | Check actual methods, permissions and available observations. Complete independent work. Specify what is unverified when a person, external condition or authorization is missing. |

**Clarification.** The research host should make routine trade-offs independently. Specific plans can be grouped for one decision. Existing authorization need not be requested at every step. Further scheduling within predefined scopes, settings, caps and stops remained open for discussion. This document expands no experimental, access, publication or adoption permissions.

## 4. Where the fourteen questions actually reached

The first replay used 16 old excerpts with earlier reviews. It produced 30 decisions and no assignments. After seeing feedback, the host supplemented originals and designs, producing 18 inputs and 42 records. The reader page selected 14 main questions. **Inputs, judgments and denominators changed. Subtracting these counts cannot measure progress in autonomy.**

| ID | Main question | Stage reached | Distinction to preserve |
|---|---|---|---|
| 1 · N32 | Exclude specific visual styles | Dropped | Preference compliance can be verified. Usability gains require separate evidence. |
| 2 · X01 | Can a support role help customers complete tasks? | Separate historical hypothesis | Separate the public role setting, support outcomes and expert roles in other work. |
| 3 · N17 | Can a named check reduce supervision? | Draft, no tasks | Separate independent delivery from personal progress-viewing habits. |
| 4 · B04 | Does changing the worker model save cost? | Draft, no tasks | Verify the switch, cost per acceptable delivery and concurrent subscription impact separately. |
| 5 · N08 | Benefits of task splitting and session changes | Draft, no tasks | Changing both identifies only the bundle. |
| 6 · N35 | Read dense images | Low priority | Rarity is assumed. Count the extra cost even for a specialist gain. |
| 7 · N11 | Explain the reason after a repair | Regrade saved products first | Existing patches show the repair and comment. Maintenance value needs a subsequent task. |
| 8 · Q07 | Limit review comments | Dropped | Four passing ordinary products cannot establish the rule's effect. |
| 9 · Q09 | Does flagging unknowns help readers verify information? | Batch preview | Earlier automated and blind assessments disagreed. Faster verification remains unmeasured. |
| 10 · R03 | List three decisions after a meeting | Dropped | Avoid inventing choices to meet a count. Specify any independent concern about missed decisions. |
| 11 · N05 | Retrieve information with tools | Draft, no tasks | Access to more facts differs from better use of the same facts. |
| 12 · N16 | Does including verification evidence save acceptance time? | Batch preview | Both older arms repaired 4/4. Evidence rose from 0/4 to 4/4. That establishes a delivery change only. |
| 13 · N31 | Mark the boundaries of external material | Draft, no tasks | Observe parsability and actual permission violations separately. |
| 14 · R01 | Ask about a higher-level objective | Dropped | Separate gaining information from changing the goal. |

Each preview contained three targets and one guard and proposed 16 readings. Generation from scratch was estimated at 480,000 and 1,440,000 tokens respectively, before reader and review costs. Reuse of old products, observers and minimum improvement still needed verification. Neither plan had execution approval. **There were zero new model calls.** This shows planning progress and establishes no technique effect.

### What the evidence supports

Keep the infrastructure. Correct the restrictions on benefit attribution, the basis for value decisions and the process for resource gaps. Autonomy without human correction remains unverified. Next compare both methods on the same unfamiliar originals. Count decisions made well, opportunities missed, resources wasted and human corrections. See the [first-principles proposal](technique-evaluation-first-principles.md).

## 5. How to verify this snapshot

The historical baseline was `cd45a6a1433fd9f259ae9ae72923fa7769ea132b` on `codex/technique-evaluation` plus 16 uncommitted files. Paths below are relative to the local sibling directory `briefbench-technique`. Line references belong to that snapshot. Without the local material, limit any citation to the findings recorded here.

| Fact | Historical location |
|---|---|
| Revision and inputs | `review/product-20261224/manifest.json` at 02:07 UTC on 24 December. At review, 16 working files and 126 manifest files matched their digests. The change was also saved at `evidence/candidate.patch` under the same review folder. |
| Counts | In that folder see `REVIEW.md`, `raw/summary.json`, `reviewed/summary.json` and `reader/context.json`. Use the main question's source and index to locate `reviewed/*-study.json`. The 13 admission records used role `research` or `context`. The ten value decisions used `investigate`. The groups overlap. |
| Benefit and condition restrictions | In `repo/src/briefbench/`, see `admission.py` lines 93–123, `evaluation.py` 69–150 and `research.py` 111–182. Compare `repo/docs/technique-selection.md` lines 134–197. |
| Bank and execution | `repo/scripts/screen.py` lines 243–288, 534–660 and 843–935. See `repo/src/briefbench/evaluation.py` lines 157–216 and 251–597 and `review/round-20261223/ACCEPTANCE.md` lines 71–78. |
| Cases and contrary evidence | Sources and reviews for X01-role, N17, N08, N16 and Q09 in `review/product-20261224/inputs/`. Earlier roles in `repo/bench/public-evidence.json` lines 239 and 303, configuration in `repo/bench/intake-rules.json` lines 315–325 and frontend measurement in `repo/docs/technique-selection.md` lines 1263–1282. |

A matching manifest establishes consistency with the recorded files. Independence, representativeness and effect need separate evidence. This historical review preserves the earlier experimental findings. See the [design](design.md) and [phase plan](build-plan.md) for the corresponding project documents.
