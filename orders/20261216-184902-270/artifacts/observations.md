# Observations · order 20261216-184902-270

**Outcome: blocked before the first turn.** No model was called and no turn was started. All 16 planned rows are held. Nothing was measured, so this file contains no comparison results.

## Stop reason

The app's read-only usage reader reported **usage credits (extra usage) enabled, at 100% of their monthly cap**. This order says to stop on any uncertainty about billing or usage, and allows no extra usage or paid fallback. Order 20261216-222614-1897 also states that enabled extra usage, even at its cap, means stop and report the blocker under this order. Settings were not changed and no workaround was attempted.

Allowance evidence at the stop, from the same read-only reader:

| Item | Reading |
|---|---|
| Subscription type | First-party subscription (no API key; `ANTHROPIC_API_KEY` unset) |
| 5-hour window | 28% used |
| Weekly, all models | 0% used; a new weekly window had just started |
| Usage credits | Enabled, at their monthly cap |

None of this is attributable to this order, because no turn ran.

## Sequence check

- Order 20261216-170418-30 (the six ordinary A1 controls) is complete. It was returned at exchange commit 0db8cfd8a4f1b89da0e9d530f2dfd978eea9d401 under its own pin and receipts, and nothing from it was reused here.
- Order 20261216-183747-1566 (the offline repair package) was returned separately. No patch or ledger from it was mixed into this order.

## Zero-call readiness checks

| Check | Result |
|---|---|
| Source pin | 15b045e87795eeb9749871d063e12abeb3429764, clean disposable checkout, 0 status entries including ignored files |
| Ancestry | 3e79e87 is an ancestor of the pin. `skills/brief` is unchanged since 3e79e87. |
| Import origin | The clean checkout's own `src` (Python 3.11.17, offline locked environment kept outside the checkout) |
| Zero-call preview | Exit 0, `model_calls: 0`, not frozen, no blockers or warnings. It ran with a temporary data folder and wrote no files there. |
| Baseline hash | b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8, matching the plan (0.2.1) |
| Candidate hash | 3968262bc9fff940880f17ea870faadbfbd8c38a745f903ff46d9a8a51464f3d, matching the plan (0.2.2-acceptance.1) |
| Candidate package | Exactly two files, `SKILL.md` (63 lines) and `agents/openai.yaml`. The interface file is byte-identical to the released one. |
| Released package | Two files, `SKILL.md` (57 lines, version 0.2.1) and the same interface file, unchanged |
| Skill text difference | 10 lines added and 4 removed in `SKILL.md` only |
| Agent CLI version | Claude Code 2.1.345, read with `--version` (no inference) |
| Earlier attempts | None. No record in the private data folder mentions this comparison, the candidate hash or this order, and no private record exists for it yet. |
| Preparer route, static reading | `session_factory` selects the `task-interviewer` role when the schema is given without worker instructions. That role's template uses read-only tools, the fixed interview JSON schema, medium effort, read-deny settings, no slash commands and no session persistence. `treatments.interview` accepts an empty history and exactly one ask callback. |

## Deferred to a live run

These need the private driver or would write to the real data folder, so they were not done:

- Building the delivery starters with `scripts/screen.py build`.
- Checking routing and schema offline with a stand-in agent through the disposable driver.
- Reading maintenance status in the real data folder. The status command opens review tickets, which is a write, so it was read only in the temporary folder.
- Reading the subscription and limits immediately before each turn.

## Totals

| Arm | Completed | Held | Failed | Excluded |
|---|---|---|---|---|
| Control (0.2.1) | 0 | 8 | 0 | 0 |
| Candidate (0.2.2-acceptance.1) | 0 | 8 | 0 | 0 |

- **Projected:** about 480,000 processed tokens for the eight controls, or about 960,000 with the candidate. The stop line is 1,100,000.
- **Observed:** 0 processed tokens, 0 turns, 0 seconds of model time.

## What would unblock it

The account owner would need to turn off usage credits, so that no paid fallback is possible. A live run would then also need a fresh read of the subscription, the remaining limits and the maintenance status before the first turn. This return does not authorize any run.
