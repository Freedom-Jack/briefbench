# BriefBench validation

Order ID `briefbench-validation`. Claude Code continues the existing validation and research assignment. Codex owns product decisions and final review. Reuse the latest valid checkpoint, including work started from the earlier transfer packet. Check for an active run before starting another.

## Target and entry

Use [Freedom-Jack/briefbench](https://github.com/Freedom-Jack/briefbench) on `codex/briefbench-local-validation`. The target revision is `22b158eac879eee382766aa2a7d0930f7ecd967e`. Verify the checkout and remote revision. Preserve the user's branch, work in progress and any existing experiment ledger. Use a separate clean copy for the pinned target if necessary.

Read [CLAUDE.md](https://github.com/Freedom-Jack/briefbench/blob/22b158eac879eee382766aa2a7d0930f7ecd967e/CLAUDE.md) and follow the [continuous handoff](https://github.com/Freedom-Jack/briefbench/blob/22b158eac879eee382766aa2a7d0930f7ecd967e/docs/CLAUDE-HANDOFF.md) from the last verified checkpoint. The exchange branch contains instructions only.

## Work and acceptance

- Cover Python 3.11 and 3.14, full offline regression, targeted checks, compatibility, routine fixes and retests. Keep authorized code fixes separate from the exchange.
- Continue the source inventory, duplicate checks and comparison designs. Consolidate plans and outstanding decisions into one approval request. Preserve the H and U usage locks and the closed I panel. This order grants no new model runs, paid usage or publication rights.
- Keep going on independent items. Preserve first failures and actual coverage. Identify missing inputs, human decisions, host checks and usage gaps. Distinguish offline results from live evidence.

## Return

Write `RESULT.md` beside this order with the ID, tested commits, status, findings, evidence for each item, failures and gaps. Put approved tables and exports in `artifacts/` and link them with relative paths. Preserve earlier evidence. Keep raw logs, prompts, accounts and private ledgers outside the return. Leave the order and original plans unchanged. Do not delegate again.

Return the report and approved artifacts privately under `orders/briefbench-validation/`. Only publish reviewed material when the owner separately approves the destination and exact files. The primary can review the return with `$offload review`.
