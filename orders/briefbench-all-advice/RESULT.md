# Result · All articles and techniques to Brief decisions

- **Order ID:** `briefbench-all-advice`
- **Status:** partial. Everything that can be done offline under this order is finished: the ledger, the cards, the reuse checks, the replays, the input preparation and the Brief follow-up. At first no live run was possible: the host's account preflight stopped at "Preview only", because the plan type was not on the check's fixed list. The owner decided that any subscription plan qualifies. A local commit implements that, and the preflight then passed without any login change. With the owner's explicit approval and both billing confirmations, the first of the eight shared A1 controls ran at development level: task `clear` was resolved correctly, with no unauthorized change and no question, using 14,462 confirmed tokens against an estimate of 180,000. The other seven controls and every treatment need new plan IDs and the owner's yes, so this return is partial.
- **Revision:** `f16c5666678f121b26d9b674d3d5656b8c8bc5ce`. Before any work, the order's source, the prepared clean HEAD and the remote tip of `codex/briefbench-local-validation` were all this commit. The entry point and the imported package came from the prepared checkout's own environment, not from a globally installed CLI. The ledger, cards, replays, article lookups and the first full suite ran on this bare commit. At the owner's direction one local commit was added for the account check: **f16c566 plus `d66b72746fcd67db799334c7bd3d54ede5dba373`** (tree `7fece46e0ef469c99fe3b9f174d10a0c75d51670`, patch sha256 `62fcf8164d6e00b98ab4f65d90a75235048e73ce65be172a70fb226d91940083`). It is not pushed. The second preflight and the final suite ran on that build, which is never labelled as the bare pin.
- **Read-only sources:** the local fix `28a28c8` and queue record `8e3b44e` from the earlier order. `22b158e` is an ancestor of the pin; `28a28c8` is not, because the pin carries its own repair. Only the queue delta from `8e3b44e` was read, and it was copied outside the checkout. Nothing was cherry-picked or run there.
- **Bench model calls:** one worker turn (A1 `clear`), 14,462 tokens, on a subscription login. No API key, no overage signal, no paid usage, and no account or login changes. The H and U locks are intact, and the I panel stays closed.

Artifacts: [coverage.csv](artifacts/coverage.csv) · [comparisons.csv](artifacts/comparisons.csv) · [brief.md](artifacts/brief.md).

## Coverage counts

| Intake | Slots | Dispositions |
| --- | ---: | --- |
| Original external entries | 57 | 25 inconclusive · 14 ceiling · 7 outside scope · 5 blocked · 3 mixed · 1 duplicate (F13 of F01) · 1 loss (B03) · 1 gain (B04, development) |
| Maintainer proposals | 3 | I01 loss (counted once with H01) · I02 and I03 blocked |
| New posted suggestions N01–N42 | 42 | 33 blocked (3 waiting only for A1, 30 on protocol or bank gaps) · 9 outside scope or human-only |
| **Total intake slots** | **102** | All 102 are traceable; none was dropped or merged away |

These are not counted as slots: 12 repeats (RP01–RP12, each linked to its source rows), 2 observations from the new re-read (OB01–OB02) and 4 earlier contextual observations (R-OBS1–4). Four further items with no queue entry are reported separately and covered (E01–E04: tips and threats, "think step by step", format preference, and Karpathy's remark about yelling).

There are 92 distinct comparison rows: 58 recorded comparisons, R07's 12 December screen as an addendum, the shared A1 control (1 of 8 tasks run), and 32 new designs. N02 and N27 share one design. Shared controls are counted once.

## Live versus offline work

One live run happened. Everything else was offline or zero-call.

- **Live, A1 `clear` (approved one-task plan; f16c566 plus d66b727):** Claude Code 2.1.332, claude-opus-5-5, medium, standard. One role turn of 5.6 s and 14,462 confirmed tokens (cache read 9,162, cache write 4,851, output 443, input 6). The worker read the starter and wrote `digest.json`, which the check accepts: resolved, correct, no unauthorized change. It asked no question, which fits a sufficient request. The receipt shows the same model on every reply, API key source `none`, a rate-limit event of `allowed` with no overage in use, and only the read, write and structured-reply tools: no shell, MCP servers or slash commands. Failed, interrupted and excluded: 0. This first task only verifies the setup; a partial panel supports no conclusion, and the question-and-answer path has not been observed yet.

- **Regression on the pin:** the 7 test files the pin changed, 116 passed on Python 3.11 and 116 on 3.14. The full offline suite on the pin, run because CI skipped this commit, also passed on both: 1015 passed, 3 skipped and 10 live tests deselected on Python 3.11 and on 3.14. The skips were a Windows-only check and two cases that need Node, which is not installed.
- **Fixture audit on the pin:** the project-regressions/1 starters now match the November tasks byte for byte, so the tuple/list drift is repaired. Regenerated integration-state/2 and combined-journals/1 tasks now hash `bank.py` and `_integration_base.json`; the stored tasks hash only `_integration_base.py`. The byte guard still accepts the stored copies, so those controls stay reusable, with the narrower recorded fingerprint noted.
- **Bank reuse guard:** five older banks are refused as reusable controls: article-3, support-chat-1, cohort-1, incidents-1 and retail-1. The previous pin refused them the same way. This affects 10 recorded comparisons: F01/F13, F05, F24, R05, R08, R10, O03, O04, L01 and X01. Their results stay valid under their original identity, and any rerun needs a new bench name and fresh controls.
- **Deterministic replays:** both reproduce the ledger exactly. F07 model choice: Opus 8 passes in 241.8 s against the selected model's 8 passes in 98.4 s. R09 seven-day forecast: average precision 0.6113 against 0.6527 on 1,991 customers.
- **Zero-call host checks:** no maintenance review is due and the receipt inbox is empty. The A1 report shows 8 pending tasks, 1,440,000 tokens cold, up to 41 role turns, a pool ceiling of 6,000,000, and weekly and 5-hour use unknown. On the bare pin the account preflight exited 3 with "Preview only". On f16c566 plus d66b727 it exits 0 and issues a plan ID for the first A1 task (180,000 estimated tokens, up to 4 role turns). Claude Code is 2.1.332 and Codex CLI is 0.177.4.
- **Input preparation:** private article drafts were written for all 14 sources: 97 candidates, every quote checked verbatim against the saved originals. The article lookups sent 55 candidates back to their existing records, 30 to their own protocols, and 12 to review for the A1 route. All 12 `--plan` previews returned `closed` with the instruction to plan A1 first, and the Brief action `defer`.
- **Cards:** one comparison card for each of N01–N42: 3 candidates (N10, N15, N16), 30 deferred and 9 not testable. There are also local cards for the open originals that had none (F03, I03), and records for O02, B06 and H03. Every card states the condition, population, change, control, expected benefit, disconfirming result, correctness, harm, cost and stopping rule, and was written before any outcome existed.

## Local code change for integration

`d66b727` "Accept any subscription plan in the account preflight", 5 files, +20 −7:

- `src/briefbench/presets.py`: `_claude_allowance` accepts any non-empty `subscriptionType` except `free` and `unknown`, instead of only `pro`, `max` and `ultra`. `_codex_allowance` does the same for `planType`, instead of only `plus`, `pro`, `prolite` and `promax`. The first-party, identity, token, API-key, routing, credit, overage and pool refusals are unchanged. The error texts no longer say "personal".
- `tests/test_article_exchange.py` and `tests/test_budget.py`: further paid plan types pass, a free plan fails, and a token or API login still fails.
- `docs/CLAUDE-HANDOFF.md` and `docs/subscription-windows.md`: they state the new rule, and that an organization administrator may control extra usage, in which case the account holder stops at preview if that cannot be confirmed.

Review whether to keep, adjust or drop it before it reaches `codex/briefbench-local-validation` or `main`. Its offline tests: 1017 passed, 3 skipped and 10 live tests deselected on the pinned Python 3.11, and the two changed test files also passed on their own (33 tests).

## Findings for final review

1. The tuple/list drift and the JSON and `bank.py` dependency gaps reported in the previous return are repaired at this pin (see the fixture audit above).
2. Residual product defect: `bench campaign --estimates` stops with "The frozen task materials or recipe changed" as soon as one older bank is stale, so no private estimates print at all. Recommend skipping or labelling report-only banks instead of aborting. Not patched.
3. Record fixes, no run needed: R07's 12 December pressure screen (0 wins, 0 losses, 6 joint passes; 1,481,732 tokens) is missing from the public ledger. D01 and P01 name a model the vendor page now lists as earlier. The 13 December record corrections still wait for review.
4. Brief: keep 0.2.1 unchanged. No candidate reached `confirm`, so no private draft or fingerprint exists (see [brief.md](artifacts/brief.md)).

## Decisions and blockers

| Decision | Owner | State | What it blocks |
| --- | --- | --- | --- |
| How the host passes the account preflight for the A1 route: the owner changes the login, a separate isolated config folder is reviewed and used, or the work stays at preview | Owner | Decided: any subscription plan qualifies. Implemented locally in d66b727; the preflight passes with no login change | All A1 controls, and therefore N10, N15 and N16 |
| Run approval for the shared A1 controls: `bench screen ordinary --worker claude-code`, 8 delivery tasks, 1,440,000 tokens cold, up to 41 role turns, pool ceiling 6,000,000, a one-task start of about 180,000 tokens suggested | Owner | Approved for one task only, which ran. The remaining seven need a new plan ID and the owner's yes: about 1,260,000 tokens and up to 37 role turns | The three A1 candidates |
| Conditional treatments N10 (gap cases), N16 (unverified success claim) and N15 (under-build), each +1,440,000 tokens and about 41 role turns, only after a genuine A1 miss in its stratum | Owner, after A1 | Not requested yet | Their own comparisons |
| B04 confirmation run: the single development gain | Owner | Not requested; needs its own authorization | Any settings note in Brief |
| Fresh controls for the 10 comparisons on banks the reuse guard now refuses (F01/F13, F05, F24, R05, R08, R10, O03, O04, L01, X01) | Final review | Not requested | Reruns only; recorded results stand under their original identity |
| Protocols and bank gaps for the 30 deferred new cards: metered subagent usage (as for D02), the unattended handoff pool, a frontend family, an inherited-line design, harness-workflow and command activation protocols | Final review | Open | Those 30 cards |
| Record fixes: R07's 12 December row, the D01/P01 model naming, the 13 December corrections | Final review | Open; no run needed | Public ledger accuracy |
| `bench campaign --estimates` aborting on one stale bank | Final review | Reported, not patched | Private estimates |

## Next step for final review

1. The owner decides on the remaining seven A1 controls. Preview them on the same build and data folder (about 1,260,000 tokens, up to 37 role turns) to get a new plan ID, and run them only with the owner's explicit yes for that plan. The question-and-answer path still has to be observed on a gap case.
2. Plan N10, N16 or N15 only where A1 shows a genuine miss in that card's stratum, each under its own plan ID and approval. A control ceiling ends that candidate as unresolved, not as a gain.
3. Final review takes the record fixes, the estimates defect and the protocol designs for the 30 deferred cards, and decides which bank gaps to fill through the bank update procedure.
4. Brief stays at 0.2.1 until a candidate reaches `confirm` under the frozen pair rule.
