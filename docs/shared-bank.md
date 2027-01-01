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

This opt-in development edition keeps six pairs of distinct families. Choose a group or individual cases. A preview without either stops. Keep one private home per authorized body of work. Use the approval and pause procedure above.

```sh
uv run briefbench bench shared catalog --edition core --factor prompt
uv run briefbench bench shared catalog --edition core --case bikes
uv run briefbench bench shared study travel --worker codex --edition core --group capacity --primary quality --change -
```

Study case selection uses `--case bikes=target`. The catalog lists one adjacent case per family. Add those explicitly for a relevant boundary or guard. These checks share a family with their parent. A private seed file (`--sample-file FILE`) draws a related synthetic instance. Seal the file before looking at any outcomes. Keep it outside Git. Repeated or related draws cannot establish independent replication.

The cases use original fictional data, code and rubrics. They adapt mechanisms from [SkillsBench](https://github.com/benchflow-ai/skillsbench/tree/c4fd665ad7221c9071263668fd77adf6ad3703d7/tasks) and [AI All-Round Bench](https://github.com/Wendystar0628/AI-All-Round-Bench/tree/c937efe37f2367308a736b211e991d15dec0e8ce/topics/十项高难). The catalog gives the individual origins. All facts are inline. File extraction, service activation and external performance remain open. Keep actual use and daily recommendations separate.

Current standard plans use shared-deliveries/2. Only the shared billing adapter adds settled-kind contrasts. Keep the original reports recipe, frozen observations and previous checkout intact. Reuse requires both blind readers to independently identify the same task in the sealed inventory. Missing or conflicting choices require review.
