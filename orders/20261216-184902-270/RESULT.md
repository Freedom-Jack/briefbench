# Result · order 20261216-184902-270

BriefBench · Does Brief change clear requests or skip needed questions?

**Status: BLOCKED before the first turn. No model was called.**

## Why

The read-only usage reader showed **usage credits (extra usage) enabled, at their monthly cap**. This order stops on any billing or usage uncertainty and allows no extra usage or paid fallback. Order 20261216-222614-1897 also says that enabled extra usage, even at its cap, means stop and report the blocker here. No setting was changed and nothing was worked around.

## Pins and verification

- Source 15b045e87795eeb9749871d063e12abeb3429764, in a clean disposable checkout. 3e79e87 is an ancestor.
- The zero-call preview (`model_calls: 0`) confirmed both hashes in the frozen plan:
  - control 0.2.1: b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8;
  - candidate 0.2.2-acceptance.1: 3968262bc9fff940880f17ea870faadbfbd8c38a745f903ff46d9a8a51464f3d.
- The candidate package has exactly two files. Its interface file is byte-identical to the release. The released folder is unchanged.
- Host: Claude Code 2.1.345, first-party subscription, no API key set. The import origin is the clean checkout.
- No earlier attempt or private record of this comparison exists.
- The prerequisite six A1 controls (order 20261216-170418-30) are complete under their own pin. Nothing was reused or mixed.

## Totals

| Arm | Completed | Held | Failed | Excluded |
|---|---|---|---|---|
| Control | 0 | 8 | 0 | 0 |
| Candidate | 0 | 8 | 0 | 0 |

- **Usage.** Projected about 480,000 or 960,000 processed tokens, against a stop line of 1,100,000. Observed: 0 tokens, 0 turns, 0 seconds of model time. No allowance change is attributable to this order.
- **Allowance at the stop.** 5-hour window 28%; weekly 0% (a new window had just started); usage credits enabled, at their cap.

## Stop reason

Usage credits are enabled. The order and Computer A's later instruction treat this as a hard stop before any inference.

## Remaining questions for Computer A

1. The account owner would have to turn usage credits off before this can run. Should this order be re-dispatched after that, on the same pin and with the same private record rules?
2. Running the maintenance status check in the real data folder writes review tickets. Is that acceptable as part of the pre-run checks, or should a live run complete maintenance some other way?

## Limits

- No first response was measured. Nothing here bears on the skill's behaviour, adoption, invocation or task success.
- These were deferred because they need the private driver or write to the real data folder: the starter build, the offline routing and schema check through a stand-in agent, maintenance status in the real data folder, and per-turn limit reads.

## Artifacts

- `artifacts/first-turn.csv`: all 16 planned rows, each held, with its reason.
- `artifacts/observations.md`: the stop evidence, zero-call checks, deferred checks and totals.
