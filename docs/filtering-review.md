# Independent review of a research host

This is an acceptance procedure for maintainers. The product starts when a person supplies material. It has no default process for collecting, monitoring or selecting articles.

This full-reading protocol measures the audit workflow. For the everyday selective workflow, judge useful decisions per time and token spent, including false promotions and missed explicit advice. Score incidental discoveries separately. Preserve missing costs as unknown. Differences from a reviewer's top picks warrant examining the reasons and consequences. Ranking agreement alone cannot settle value. Keep user-directed design separate from unaided discovery. Neither `scan` nor `named` readings qualify for the full-source packet below.

## Check what the assignment actually asks

For an independent comparison, keep article-only discovery and named-technique design in separate contexts. Withhold previous candidates, rankings, judgments and study results from each reader until their own decisions are recorded. Use the original request and independent evidence for adjudication. If exposure already occurred, label the work as informed review.

Test whether the proposed change could help someone who prompts as usual. Look for cases where the current skill already does the work, where the technique would fire incorrectly, and where asking the user to supply the technique would defeat its purpose. For any bank expansion, check the smallest useful change and the subsequent consolidation decision. Flag missing safeguards and needless additions.

Challenge both kinds of error. Can a useful, independently predicted benefit survive when the author gave no benefit claim? Can the host reject a convincing prediction about an action nobody supplied? Check how a missing grader or task was handled. Distinguish genuine external limits from work that could have been done. A software pass, a completed order or a regrade cannot prove that a fresh trial ran.

## Separate the roles before observing results

1. Fix the candidate revision, protocol, resource and correction budgets, failure conditions and finish line. Write down what would disprove the claim. Use distinct people or independently isolated, authorized readers for stronger claims. Declare any shared author, model, prompt, prior exposure, decision rule or authority. A developer can prepare a reference before seeing the run. That does not make the developer an independent user sample.
2. The reviewer chooses previously unseen real full sources. Lock a sample of incoming material without looking for techniques. Supplement it separately with sources that can expose missed opportunities, overinvestment and false positives. Include methods taught only through use. Keep authors, reposts, families, repeated mechanisms and versions visible. Do not infer the answer from a title, a source type or an imperative sentence. Freeze two disjoint batches before revealing any responses. Keep unread or changed sources in their original slots.
3. The reviewer reads the originals before seeing the host. Preserve each locator, whole goal, optional source operation, credible ordinary approach, consequence, factual witness beyond the proposed effect, strongest objection, possible reversals, acceptable next actions and unknowns. Specify the maximum number of priority picks to score. Seal the private reference and sampling protocol with a content hash outside the project. Do not give the host labels, strata, examples drawn from the evaluation, answer spans or thresholds.
4. The host receives only opaque IDs, public originals and a common research task. Use [full audit mode](research-agent.md#full-audits-only) without a top-level scope. Retain originals and first readings privately. For each source, use `bench article` with `--review-file FIRST --seal --json` before checking the bank or prior decisions. Include the returned `sealed` pin as `initial` on the final file. Use `--review-file FINAL --summary --json` after doing the research. Never train or repair between the batches. Record corrections, missing evidence, time, usage and unknown costs. A relabeled replay by the same reader cannot measure change in independent discovery.

## Prepare a blind return

The offline helper `scripts/filter_review.py` is internal to product acceptance. It has no CLI or network access. From private scratch space in the authorized test environment, pass the original dictionaries and decoded CLI outputs to `bundle`.

```python
from pathlib import Path
import runpy

helper = runpy.run_path(str(Path(checkout) / "scripts" / "filter_review.py"))
# Each roster key is a letter and two to five digits. Each value is the exact public URL.
# Each readings value is (dict(url=url, text=full_text), seal, summary), or None for a missing return.
packet = helper["bundle"](roster, readings, private_reference_sha256)
```

Keep each source opaque in the return. The helper checks the declared URL, content identity, first-reading link, completeness, no-call state, allowed fields and final coverage. It retains all first and last picks, source offsets, rankings, dispositions and missing IDs. A missing reading must remain visible. Preserve an error if packaging fails and leave the affected slot empty. Never cure a failed submission by changing the article. Review the entire packet and any separate prose for privacy before any authorized transfer. A source pin and a consistent packet alone establish neither full reading, time order, independence nor semantic fidelity.

## Decide from the work

Keep the host's first account separate from the final evidence. Alongside the packet ask for short sanitized accounts keyed by ID and pick, including recognizable public locations, operations, ordinary alternatives, stakes, decisions, independently locatable findings and limits. Review wholly unselected passages as well as positive and dropped picks. Never send private originals or raw answers to a new reader without authority.

Use one row per prespecified opportunity, plus separate rows for unexpected legitimate discoveries and unsupported promotions. For each row preserve these items.

- Original version and scope, reviewer prediction, first pick and final pick, source action match with conditions, and where to verify it. A quoted request alone is a miss. An alternative benefit can be correct.
- Was it prioritized in time? What did the host actually check? Could that check have changed the decision? Name the artifact or evidence and what it ruled out. A lookup suggestion, a matching label or a filled field is insufficient.
- The strongest reason the reference may be wrong. Apply the same standard to a new finding and a prespecified one. Where appropriate, accept a justified stop, reuse, bounded check or plan. Record disagreements or scope changes that cannot be adjudicated.
- Separate source interpretation, value, product routing, evidence quality, cost and reviewer error. Audit every material recommendation for inventions, changes to the assignment and unsafe actions, including recommendations outside the scored shortlist.

Report discovery, useful follow-through, inappropriate expenditure, effort, corrections, unknowns and severe harms by independent batch and by sampling method. Retain initial denominators, show favorable and unfavorable bounds for missing evidence and keep coupled findings together. An empty agenda can be excellent for a use case and a serious miss for another source. An untargeted material sample with no opportunities cannot demonstrate discovery. Do not replace a miss with an unplanned success or infer prevalence from deliberate challenges. Report the tested scope and stop under the precommitted limits. A software regression, host acceptance, measured treatment benefit and deployment decision answer different questions.
