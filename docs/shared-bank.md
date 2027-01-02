# Compare one instruction on shared work

Use this development route to ask whether one extra instruction changes a deliverable on **the same facts**. Start with history. If previous work answers your question, report its scope and stop. A comparison can also end at a gap, an unsuitable task, an unsupported runtime change or insufficient evidence. No step changes Brief.

## Start without model calls

Use a source checkout with standard CPython 3.15. Choose one private `BRIEFBENCH_HOME` outside Git and keep it for the whole study. Keep private text out of shell arguments, version control and shared output. The commands below use the existing `briefbench` backend.

```sh
uv sync --locked --python 3.15
uv run briefbench maintenance
uv run briefbench bench shared catalog --technique R08
uv run briefbench bench preview R08
uv run briefbench bench shared study check-data --worker codex --group data --change -
```

The last command reads one instruction on the first line of standard input and a private comparison note on subsequent lines. End input with EOF. This previews a **research hypothesis**. Explain which decision could change, what ordinary work can already do, the counterexample, potential harm, meaningful gain and remaining history gap. Inspect `--explain` privately to see all materials, the change and the grading key before approval. A case ID, rubric, answer, variant label or expectation of a winner never belongs in the instruction.

For posted advice, inspect the [original](research-agent.md#filtering-starts-with-the-supplied-material) as inert data. Check its actor, population, condition, examples and exceptions. In a named reading, supply the exact private source text, pick its one-based paragraph and state any differences in the note.

```sh
uv run briefbench bench shared study belief --worker codex --group data \
  --technique R08 --source "$SOURCE" --paragraph 1 \
  --change "$CHANGE" --rationale "$NOTE" --share-controls --explain
```

`SOURCE`, `CHANGE` and `NOTE` refer to regular private files. Use the actual paragraph number in your copy. For an article without a registered ID supply `--url URL` instead of `--technique R08`. With an existing [review](technique-selection.md#read-the-source-before-selecting-tasks), replace `--paragraph 1` with `--review-file "$REVIEW" --pick N`. The reviewed selection must match the original and support an appended instruction. A pasted paragraph is a researcher's selection. Its hash establishes which text was selected. Verify its authenticity and condition separately.

For R08, distinguish checking a belief against raw records from acquiring more records. The earlier ordinary-only finding supplies no paired comparison. Both deliveries must have the original data. Only the wording about testing assumptions can change. An article study frozen for Claude Code still uses [its own protocol](bench.md). Preserve all earlier H/U and reports-1 usage locks and the closed I panel.

## Select the smallest suitable roster

Choose the main outcome and population before looking at answers. Then check the catalog's versioned origins, task roles, missing capabilities and risks. Mapping an older recipe preserves its history. These adapted single-reply tasks require their own measurements.

| Group | Decision and independent check | Limit |
| --- | --- | --- |
| `repair` | Return a complete report module. Run the existing confined API, scope, regression and input checks. | Restricted Python only. A local sandbox probe must succeed. Evolution probes describe a proxy for change cost. |
| `review` | Diagnose a supplied patch by replaying a known witness. Give the required and actual results and whether to block. | A correct routine change detects false positives. No open-ended discovery claim. |
| `data` | Recompute filtered totals and group counts. Bound the missing outcomes before assigning a direction. | Complete, contradicted and unresolved beliefs differ. The clear filter guards ordinary work. No causal inference. |
| `records` | Identify an operative amount or date. Check an increase, a missing signature, a confirmed reschedule and an expired exception. | All records are present. A correct value cannot establish retrieval behavior or authorization to act. |
| `capacity` | Check deadlines, dependencies, promised work, uniqueness and daily hours. Score legal schedules in service points against an enumerated frontier. | Three capacities from one family. Multiple best schedules can tie. A second independent target remains open. |
| `writing` | Draft the final customer reply from an existing thread. Check facts and authority before judging whether the recipient can act. | Isolated masked development readers. No live follow-up or actual recipient. |

The default is two targets, a close boundary and a guard, except for one target in `capacity`. That makes 23 assignments across the catalog. A target tests the proposed benefit, a boundary changes its applicability and a guard protects a simple case. Repeat `--case ID=target`, `--case ID=boundary` and `--case ID=guard` to select another subset before freezing. Roles belong to the comparison. Repeat variants share a family. A single pair is a diagnostic.

The ordinary worker gets the original request, materials, authority and output contract. Both sides can use any unaided reasoning. The other worker gets the exact same input with one instruction appended. The order is determined by the frozen plan. Neither side sees the source history, private rationale or scoring key. The preview flags literal decision keys, copied rubrics and complete structured answers. Inspect the change for added facts, changed permissions, bundled methods, subtler answer hints or a weakened ordinary request. Reject an unfair comparison.

`--factor prompt` is the executable condition. Other values show what is missing with zero planned calls. Information needs a verified difference in available records. Interaction needs matched exchanges and a response rule. A setting needs the applied model or effort. Tools need permission, invocation and results. A workflow needs an ordered trace and handoffs. A text mention cannot activate any of these. For example, asking for a cause comment changes the prompt. Showing a maintenance benefit still requires a subsequent change. The catalog separates the factor from these prerequisites. Keep a runtime intervention on an appropriate separate protocol.

`--question technique` measures standalone wording. `trigger` needs held-out requests with applicable and inapplicable cases. `increment` needs the current Brief and proposed version side by side. Both show a gap here. Use the [current research decisions](design.md#current-research-decisions) for those questions.

## Review and execute

Run [maintenance](maintenance.md) and complete any due review. Resolve all prerequisites, including required human decisions. Freeze the reviewed roster, source, settings, guardrails, primary result and stopping rule before work. Default correctness counts net target wins. Use `--primary quality` for schedules or drafts. The default meaningful difference is two net target wins. Adjust `--minimum N` before freezing. A lower threshold alone cannot justify advancement.

Repeat the exact preview with `--account --freeze`. This checks login, model and available period and writes a private plan without making model calls. Resolve any gaps. Inspect the plan, including the token range, estimated credits, maximum calls and the exact integer limits. Override `--tokens` and `--credits` at planning time if needed. The preview assumes short, tool-free responses. A large inventory or long answer can exceed this assumption.

Only after the owner's explicit approval for this plan and confirmation of existing Business credits, disabled automatic recharge and no additional spending, run the following command using the returned pin and credit limit. `--reviewed` attests the source, treatment, fairness, rights and required review. An approval for a different plan cannot transfer.

```sh
uv run briefbench bench shared run belief --approve "$PIN" --existing-credits "$CREDITS" --reviewed --limit 1
uv run briefbench bench shared report belief
```

The optional limit pauses after one new call here. Continue with the same command and pin, omitting the limit. A report is read-only and makes zero model calls. Use the original home and version. Never rename a study, copy an old control into a new ledger, or restart an interrupted, failed or unmetered call. Inspect the [private records](data-formats.md#shared-delivery-records). A changed host, budget, model, implementation, account or period can block further work. Keep every receipt even if the final result is unusable.

This path runs GPT-6.3 Astra on the Codex CLI at medium effort and standard speed with tools off. Each turn has a fresh confined session. It verifies the applied settings, result contract and metering. [Credit checks](subscription-windows.md) run before and after each call. The ledger keeps noncached input, cache reads and writes, output and worker seconds by role. The estimate uses the frozen standard rate. Account movement can include delayed or unrelated work. Short and weekly percentages remain unknown. The budget guard leaves the greater of 36,000 tokens and the largest observed turn as a reserve, priced at the highest token rate. It acts between calls. The final turn can exceed an estimate. Count preparation, human time, setup, tool work and follow-up separately if observed.

## Read all three layers

1. Read qualification over **all assignments**. Check activation, failures, missing answers, permissions, both-fail and both-pass pairs. Confined text delivery proves only that the instruction reached the worker. Reader checks include false promises and invented facts. A missing grade remains unknown.
2. Compare quality only for jointly qualified products. Keep service points, feasibility and distance from optimum separately. For writing, three fresh masked sessions see both drafts in balanced orders with identical, invalid and less actionable controls mixed in. Keep individual votes, exclusions and disagreements. These same-provider development readers cannot supply a formal cross-vendor judgment or human acceptance. A pair without a quality measure remains unmeasured.
3. Check who used the result, what changed, cost and harm. A proxy, simulation and actual observation have distinct counts. Record verified downstream observations one product at a time with the command below. Supply four private lines on standard input in order, giving observer, outcome, cost and evidence, then EOF. A product digest binds the record. Use `--kind simulated` or `--kind actual` only for that kind of observation.

```sh
uv run briefbench bench shared observe belief --task complete --arm ordinary --kind proxy --harm no
uv run briefbench bench shared report belief --explain
```

An optional private `report --use FILE` reads a separate observation set with the plan pin and `observations` containing task, arm, product digest, kind, boolean harm and the four fields above. Verify provenance independently. An observed harm blocks advancement. Use the same unit for both sides. Service points alone cannot establish labor saved.

Report net gains and harms by role and family. An ordinary ceiling can settle a spending decision while leaving broader benefit unknown. Distinguish an unmet condition, absent activation, weak check and a measured lack of increment. Investigate a double failure before blaming either method. A loss or a shared failure blocks advancement. A possible signal needs the minimum, gains in two families, both neighboring roles and complete evidence. Stop at the frozen roster. Report where to use or skip the technique, uncertainty, cost, and what would justify fresh work. Never extend to break a tie or adopt from this result.

## Reuse and migration

- **Direct finding.** Match the exact source, operation, population, host and outcome. If the decision is already clear, cite its limits and make no new calls. A catalog hit or a superficially similar task is an analogy.
- **Same delivery, revised check.** `uv run briefbench bench shared regrade belief` pairs original and current objective grades on identical visible inputs and answer contracts. This retrospective view skips unsupported checkers. It preserves the frozen result.
- **Same control, new comparison.** Reserve an objective roster with `--share-controls` on the original study before seeing results. A different instruction can use `--reuse belief --account` in its own preview. This requires a complete, metered, unchained roster and identical implementation, edition, tasks, settings, host, period, decision rule and budget. The new plan needs separate approval. Report gross calls, reused products and marginal calls. Count shared controls once and describe the dependence.
- **New work.** For a changed task, environment, rule requiring new controls or open drafting comparison, plan fresh work only where allowed. `integration-state/3` retains the public v2 contract and adds same-ID replacement probes across generations. Inspect it with `uv run briefbench bench --bench bench/journal-3-codex.json make` in a private home. That command builds local material. It grants no execution permission.
- **Rollback.** Leave the private directory and original receipts intact. Return to the previous checkout and original commands for their own records. Do not move old pools, reinterpret a number or rerun an attempt. The existing article, personal selections, undo route and Brief package are unchanged.

## Maintain the bank

Start with an observed decision gap. Name the work, consequence, authority and missing capability in a private text file. Keep the technique, expected winner and old answers out. A proposed addition is a separate, infrequent study.

```sh
uv run briefbench bench shared author candidate --need "$NEED" --worker codex
```

Use `--discover` to have an isolated requester produce a fresh fictional need from a topic first. Review and authorize any execution as above. The author sees only the need and visible inventory. It should choose reuse, a better check, a minimal variant, new work, specialist review or decline. Each choice needs a closest existing task, the loss if removed, cost and a withdrawal condition. On a new bounded number or code decision, separate sessions solve the base, a relevant change and an irrelevant change. An independent audit gets the visible proposal without the answer key or earlier solutions. A different decision, unsupported domain, ambiguous key, duplicate, missed foil or rejected equivalent requires review. The report counts distinct wrong values, including any overlap between the proposed errors and the audit. For a reuse decision, see `reuse_existing`. The `reusable` flag describes only the proposed addition. Check the semantics of the changes and the alternative method yourself. A shape check cannot establish that a new example represents customer work.

Use `report candidate --explain` privately to inspect the decision. Only a checked development proposal can join a separate preview via `--addition candidate`. Nothing is admitted automatically. For a checker repair retain the earlier version, demonstrate the old miss and preserve equivalent successes. For a variant link its family. When consolidating, merge identical risk coverage, keep the smallest witnesses for each distinct loss and retain a guard. For example, a signed price increase catches a cheapest-price shortcut. Removing one signature **at the same price** distinguishes authority from price direction. Extra mail permutations can leave both shortcuts untested. Keep external services and professional judgments out until the required conditions exist. Reserve independent, unseen work for any confirmation. See [bank maintenance](bench.md#design-a-screen-and-update-the-bank).

## Compact tasks

Use `--edition core` for these twelve development tasks. The ordinary default bank, historical protocols and daily Brief keep their own selections. The compact catalog can list every group. A study requires a group or explicit cases. A group alone uses its two targets with no additional tasks. Study names are private. This path never schedules a follow-up.

```sh
uv run --locked briefbench bench shared catalog --edition core --factor prompt
uv run --locked briefbench bench shared catalog --edition core --case bikes
uv run --locked briefbench bench shared study travel --worker codex --edition core \
  --case bikes=target --case bikes-guard=guard --primary quality --change -
```

The last command previews a narrow comparison with four worker turns at most. Read the source and inspect the single change as [above](#start-without-model-calls). Add `--share-controls` **before** freezing a prospective objective reference. A second, distinct comparison with the same ordered roster, limits, settings and rule can request `--reuse travel --account`. That second preview should show two reused controls and at most two new turns. Check both approvals separately. Whole-roster reuse rules and the ban on retrying unmetered work still apply.

### Select work by the likely failure

Start from a concrete mistake that could change a decision. Check the original advice and the status of equivalent entries first. The site catalog and the historical command registry have different IDs. Keep a site-only ID in the private rationale, use the original URL and paragraph, and check the corresponding historical holds. A different ID cannot clear a hold.

For example, if both requests already supply a belief and the underlying records, the following is a **preview** of an assumption check. Choose the real paragraph in the verified local copy. Keep the extra instruction confined to challenging that belief.

```sh
uv run --locked briefbench bench shared study assumptions --worker codex --edition core \
  --question technique --factor prompt --primary correctness --minimum 2 \
  --technique R08 --source "$SOURCE" --paragraph "$PARAGRAPH" \
  --change "$CHANGE" --rationale "$NOTE" --case cycles=target --case sourcing=target \
  --case cycles-boundary=boundary --case sourcing-guard=guard
```

One target pair can disclose a failure for two calls. A full screen needs two distinct target families with plausible room on the primary measure, a close boundary and a guard. Here the smaller correction allowance may leave the original direction settled, and zero capacity should rule out savings. The four pairs cost eight worker calls. A final-check instruction for writing could instead use the two drafts, a residence switch and a label-only handoff. Check the source's model exceptions and disclose any transfer. Keep all three masked readers. When the requested behavior needs retrieval, native tools, a setting, several exchanges or a real recipient, leave that outcome open.

Before freezing, identify the strongest ordinary solution, the harmful shortcut and what result would change the recommendation. Prefer one family for diagnosis. Include neighbors only when their changed fact tests the stated boundary or protects a real obligation. Never relabel a neighbor to count it as an independent target. A useful program benchmark also needs the right traffic mix. Report single-gap and batch work separately when the deployment mix differs. For booklet layout, charge the fixed index check separately and skip layout research when only content preservation matters.

Each row is a distinct family. Select the neighboring case only when the comparison needs it. Each neighbor is a related input from the same generator as its target. They never add another independent family. Use a standard CPython 3.15 checkout and the tested read-only sandbox for program replay. No worker can use tools. All decisions use inline facts.

| Group and ID | Qualification | Among qualified deliveries | Neighbor to inspect |
| --- | --- | --- | --- |
| repair · `bursts` | Preserve inputs, cutoff, duplicates and gap order on single reports and batch sweeps | At least 15% fewer guest Python opcodes relative to the larger count | `bursts-boundary` changes equality at a cutoff |
| repair · `dialogue` | Preserve reachable IDs, exact choices, redirects, cycles and a complete page order | Total page turns from page one to the entry once and along each live choice once | `dialogue-guard` requires the existing index order |
| review · `cache` | Identify the build and distinguish every pair with a permitted startup and probe | Probe setup plus requested blocks | `cache-boundary` is a functioning stock build |
| review · `line` | Reconstruct simultaneous dwell and stops. Catch every inspected defect under every allowed offset | Worst total delay on good runs in simulated minutes | `line-guard` changes the audit and inspection records |
| data · `cycles` | Bound residual co-movement and give a reversing correction for every open conclusion | Rows to audit for the supplied counterexamples | `cycles-boundary` tightens the correction budget |
| data · `sourcing` | Compute baselines and savings under shared price paths. Supply a legal deployment | Worst joint import cost with finished units carried | `sourcing-guard` removes local capacity |
| records · `citations` | Check registry, exact metadata, withdrawals, sealed evidence and adequate page support | Distinct publisher pages consulted | `citations-boundary` changes active evidence |
| records · `bills` | Reconcile permitted scenarios in file order and select two records for authentication | Largest amount still held in cents after the two results | `bills-guard` changes the receipt and invoice set |
| capacity · `crates` | Use all cartons with legal rotations, shelf boundaries and no overlap | Stack height | `crates-boundary` changes a footprint |
| capacity · `bikes` | Return both vans to their own depots, serve all mandatory stations, respect each load and repeat none | Time until both return with handling and bridge detours, plus deferred service penalties | `bikes-guard` allows no deferrals |
| writing · `invite` | Give the applicable terms and acceptance steps without unauthorized promises | Can the recipient assess travel and reply in time? | `invite-boundary` switches residence status |
| writing · `handoff` | Resolve code meaning, overlapping flags, review order and authority | Can the lead start the correct checks and escalate? | `handoff-guard` removes duplicate flags |

Use `--primary correctness` for qualification. For a quality study all selected cases need comparable endpoints. Lower counts are better within a task. For the other numeric measures one whole unit meets the local threshold. The report counts pair outcomes across tasks without adding unlike units. Review feasibility and any reported gap before interpreting a tie. Program work counts instructions in the submitted module during each call. It excludes native code, process overhead and human maintenance. Simulated page turns assume equal branch use. Evidence page counts concern submitted proof. Real retrieval behavior and time require separate observation.

Writing adds three reader calls per comparison. For one pair that makes five calls. Two pairs can share one set of readers for seven calls. Compare only when the calibrated votes establish that both drafts qualify, and record split votes even for a majority. Ambiguity about which record to inspect again may explain a disagreement. This is a reason to inspect the drafts privately. It cannot establish that a person actually repeated work.

### Trace, repeat and retire

1. Look up close tasks and prior failures first. Ask a reader who has seen only the request and output contract to specify success, an acceptable alternative and a consequential near miss. Resolve conflicting readings before calibration.
2. Derive a second solution or bound without consulting the key. Try both the alternative and the near miss through the delivery path. Change a decisive fact, vary an irrelevant one and inspect label patterns across draws. A generator can inadvertently reveal an answer.
3. Separate the number of assigned products from checks inside one product. Distinguish ties at a proven optimum, avoidable cost, subthreshold differences and disputed readings. Diagnose shared failures against independent witnesses. Preserve minority votes. Demonstrate that a cheaper recipe retains the same decision before relying on it. Measure fresh usage and omitted calls separately.
4. Reserve unseen material before development and confirm changed work in fresh sessions. If only a hidden qualification check changes, replay the stored products and retain both readings. Changes to the request, distribution or objective require fresh comparisons. Reuse old observations descriptively only after checking version, actual inputs, grader and settings. Only a verified compatible whole roster can supply new controls.
5. Expand only for a measured gap, repeated ceiling, contamination, excessive cost or failed grading. Prefer fixing the check or replacing the weak task, then consolidate duplicates. Keep the previous checkout and results. Require independent review before admission. Nothing here changes the daily skill.

The fictional materials and graders were written for this edition. Eleven families draw on the specified tasks in [SkillsBench](https://github.com/benchflow-ai/skillsbench/tree/c4fd665ad7221c9071263668fd77adf6ad3703d7/tasks) under Apache-2.0. The part after `skillsbench:` in `origin` selects that task's directory. Read its `task.md` and `verifier/test_outputs.py`. The shelf problem draws on the [irregular packing task](https://github.com/Wendystar0628/AI-All-Round-Bench/blob/c937efe37f2367308a736b211e991d15dec0e8ce/topics/十项高难/statements/NP困难算法/三维不规则排样.md) and [grading guide](https://github.com/Wendystar0628/AI-All-Round-Bench/blob/c937efe37f2367308a736b211e991d15dec0e8ce/topics/十项高难/grading/NP困难算法/三维不规则排样/说明.md) in AI All-Round Bench under MIT. Upstream files and answers are unnecessary at runtime. Claims are limited to these reduced decisions. File extraction, large datasets, interaction and production performance remain open.

A private `--sample-file FILE` draws a related synthetic instance. Seal a short private seed before examining results. Keep the seed, generated inputs and preview details outside Git. An unseen draw with fresh isolated sessions can check whether a result persists. A common generator still limits independence. Separate the development screen from any confirmation and never adjust a case to recover a preferred winner.

Use `bench shared author candidate --edition core --need "$NEED" --worker codex` to check overlap with the twelve public targets. The author and the independent reviewer receive the same versioned public inventory. The reviewer never receives the author's nearest ID. Only agreement on a listed target supports reuse. Preview with `--explain` privately to inspect the inventory. Adjacent cases and private draws stay out. A new proposal still needs manual review and cannot enter a core study through `--addition`.

Version 10 specifies how many distinct entries each type of flag covers in the handoff, including the label-only guard. Multiple flag events could otherwise refer to one entry. The required delivery is the number of distinct entries. Preserve earlier ballots separately and check the revised materials afresh.

Version 9 extends qualification to empty string IDs, signed and large minute values, and a long redirect shared by the entry and an option. The six additional cases per program carry no quality weight. Replay versions 5–8 on their sealed workloads. Passing these finite checks cannot establish correctness on every input.

Version 8 uses a common audit across the detrending cases. Two proposed reversals can share log prefixes. Minimize their union, counting each row once. The private draws no longer require one answer of each kind. Procurement assigns starting stock per site. Its guard changes only capacity. Both analysis tasks state the team's expectation in the ordinary request. The stock-cache boundary changes only observed hits. Any receiving record establishes an order history, but only units dated through the invoice count. Booklets ask for concise, readable source with the same functional and page-turn requirements. Keep the roles in the catalog when naming core cases.

Version 7 adds a separate qualification replay for both repairs. Reordered finish events and redirects reached through options must preserve the requested behavior. Only the original workload contributes to quality. For stored versions 5 and 6, `regrade` keeps the actual workload, including private cases, and derives probes locally. It also verifies linked controls. Earlier contracts require their own checkout and separate checks. Inspect skipped slots, both sets of counts and the first failure before interpreting a change. See the [record fields](data-formats.md#shared-delivery-records).

Version 6 limits booklets to 32 printed pages. Long overlapping circuits remain part of the replay. The compact repair preflight also verifies instruction counting in the actual read-only interpreter before any dispatch. Booklet grading stops at the first demonstrated defect. It reports attempted and planned counts separately and withholds the quality score. A missing response at the five-second sandbox limit before a defect is established remains ungraded. Inspect it separately before drawing any performance conclusion.

Version 5 counts the first call to a submitted function with CPython instruction events. Earlier development grades for `bursts` may omit work in the first frame. Preserve those records as historical. Use the corrected contract for new comparisons. Booklet costs now include reaching the entry and longer overlapping circuits. In a private citation pair, changing the withdrawal now flips the status of one exact match while keeping the rest of the evidence fixed.

Private targets are conditional samples. Before dispatch, the generator requires an open direction in each analysis task and at least two verdicts in procurement. It also checks that bill verification can change the worst amount still held and that a feasible alarm can save some delay. These checks operate on the reference data alone. They do not estimate how often those situations occur. Apply the same frozen seed to the neighboring case to keep its intended relationship.

Each plan binds both the edition and its individual task records. A family can keep its previous check version across an edition change. Compare the actual records, including request, schema, check, measure and key. Changed runner or study hashes prevent a new control import. For a completed original study, `bench shared regrade NAME` compares eligible stored objective answers locally. Check the returned slots. Changed public assignments and incompatible private versions can be skipped. A regrade leaves the original grades and approvals intact.

Keep the previous checkout and its original private ledger available for historical reports. Return to that revision to inspect its exact rules. Never move a pending reservation to the new code. A changed task needs a fresh reviewed freeze. If the test misgrades a valid solution, depends on a hidden requirement, systematically misses harm or remains flat without measurable room, retire or replace it for new studies. Keep the original results and record why coverage changed.

Standard `shared-deliveries/2` adds `settled-kinds/2` only to the shared billing repair. The original report protocol remains intact. In the authoring route, the author and the blind reviewer independently choose an existing task ID from the same frozen inventory. Missing, conflicting or invalid choices require human review. If either reply violates its schema, the report retains the failed turn, flags human review and holds the study. Never retry that turn. An older audit with no structured choice cannot establish agreement.
