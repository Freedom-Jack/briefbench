# Reading subscription windows

Checked 13 December 2026. This guide concerns the [paired development
screen](paired-screen.md). Prices, general allowance ratios and token
counts cannot tell us what percentage a particular run will consume.

[Saved answer reviews](paired-screen.md#review-existing-answers) use GPT-6.3 Astra at
medium effort and standard speed. `review-packet --plan --account` checks
the applicable allowance without starting a turn. Subscription use needs a separate
approval with `--subscription-only --first-measurement`. Business credits
are never implied. They need separate consent, disabled auto-reload, an
exact integer `"credits": N` in the input and the matching
`--existing-credits N` in place of those two flags. Check the
[standard rates](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business)
before approval. The token and estimated credit thresholds are checked
between calls, so the last call may exceed them. An account-wide change
also reflects concurrent work and billing delays. A changed
account, plan, limit or reset stops the run. Keep all known usage on failure and never retry.
On the Business credit path the CLI sometimes reported the same reset at
UTC midnight and one second later. Receipts keep the raw timestamp. For
period comparison and expiry both readings use the earlier boundary.
All other timestamps remain exact.

The [shared delivery protocol](shared-bank.md#review-and-execute) uses a distinct, explicitly selected Codex Business path. Its `--account` check verifies the confined execution profile and the finite credit period. Its `--existing-credits` matches the frozen integer limit. The owner must verify automatic recharge and any settings that the CLI cannot expose. It stops on additional applicable windows. Old personal and article approvals remain separate.

## What the hosts expose

- **Codex.** The [App Server](https://learn.chatgpt.com/docs/app-server)
  supplies `account/read` and `account/rateLimits/read`. Use the per-limit
  map when present and identify windows by `windowDurationMins`, regardless
  of their order. Preserve each pool's `usedPercent` and epoch `resetsAt`.
  Read model availability and effective settings without starting a turn.
  [Codex plans](https://learn.chatgpt.com/docs/pricing) and
  [Pro tiers](https://help.openai.com/en/articles/9793128-about-chatgpt-pro-tiers)
  separate Plus, Pro 100, Pro 200 and Pro 500. Use the Work/Codex pool.
  A Chat message limit gives no Work estimate. Retain opaque plan codes
  as reported unless the tier is independently identified. Use available
  GPT-6.3 Astra at standard speed as the reference on supported accounts.
- **Claude Code.** Subscribers can check plan bars in
  [`/usage`](https://code.claude.com/docs/en/costs). The
  [status line](https://code.claude.com/docs/en/statusline) can supply
  `rate_limits.seven_day` and `rate_limits.five_hour`, including
  `used_percentage` and epoch `resets_at`. A status event may be missing
  before the first response. A supplied event is useful for preview.
  Never start a model to discover its cost. No headless, pre-turn or
  model-specific guarantee follows from seeing a general bar.

  For the new paired adapter select `--worker claude-code`. It pins
  Opus 5.5 at medium effort and checks the first-party subscription
  login before each metered turn. It requires [restricted mode](https://code.claude.com/docs/en/cli-reference).
  It cannot read the extra-usage switch or establish the remaining
  weekly, short or model-specific allowance from login status. The owner
  must verify all switches and availability before attesting to subscription
  use only. Missing allowance data requires separate first-measurement
  permission and blocks percentage caps. An overage or rate warning stops
  the panel. Auxiliary usage is included when the receipt reconciles.
  USD estimates are diagnostic. They cannot establish a charge or entitlement.
  An additional local check supports only a contracted Enterprise seat
  profile with included usage. Verify the same signed-in account and
  organization, a supported seat and user tier, and either disabled
  credits or an exhausted monthly allowance with an explicit organization
  spending cap in the same UTC month. An organization owner can change
  these limits at any time. Check login and local eligibility on every
  turn. The `checked_at` time must be within 120 seconds and stays
  separate from the original sample time in the `at` field. A usage bar
  older than 120 seconds, or an expired percentage, stays unknown and
  supports no attribution. This freshness rule sets no two-minute limit
  on a turn. A missing percentage follows the separate first-measurement
  rule. While percentages are unknown, continue only with explicit
  `--first-measurement` and `--subscription-only` and no percentage cap.
  Still check known headroom, payment, reserves and the metered terminal
  receipt. Stop on any identity, credit or stream warning. Do not repeat
  a turn when its terminal token usage is unknown. This check never
  guarantees live credit behavior. Token totals cannot predict the window
  percentage.
  See the [provider's plan distinction](https://support.claude.com/en/articles/12005970-manage-usage-credits-for-team-and-seat-based-enterprise-plans).
  For plan and API distinctions see [subscription credits](https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans).
- **Choice of comparison.** Use the strongest included model actually
  available for each plan, or hold the model fixed across tiers. Report
  these separately. The [model guide](https://code.claude.com/docs/en/model-config)
  and [Fable access rules](https://support.claude.com/en/articles/15424964-claude-fable-models-on-your-plan)
  support Opus 5.5 as a Pro reference and Fable 5.2 for eligible Max and
  Ultra subscribers. Fable on Pro requires extra credits. The
  [plan comparison](https://claude.com/pricing) lists 5 and 10 times the
  Pro weekly allocation for Max and Ultra, with half the weekly allocation
  available to Fable. Verify terms again when measuring.

**Illustration only.** At equal consumption weights a 10-point Opus job
on Pro would be about 2 points on Max and 1 on Ultra. A Fable job worth
2 points of the general allocation would take 4 points of a half-size
sub-limit. The program never converts those examples to account readings.
A missing Fable limit remains unknown. A missing window becomes inapplicable
only on documented absence.

## Guard and interpretation

Each complete comparison has one target version, fixed execution settings,
a declared scope, and costs by role. Budget all baselines, preparation,
requester, worker, selector, review, failure and retry calls that apply.
Count a reused call once. Show cold cost, shared work and new cost.
Keep subscriptions separate. The enclosing assistant, other projects
and concurrent work can move the same allowance and usually cannot be
attributed to a screen.

- Show the tightest applicable weekly constraint and the five-hour window
  separately, including remaining points and reset time. The design target
  for a complete small screen is at most 1 point. Above 1 through 3 is
  elevated. Above 3, review existing evidence or use compatible pre-existing
  controls before proposing a smaller, newly scoped comparison. At 10 or
  more the small path stops. Expanded work needs independent authorization.
  A lower user limit takes precedence. Missing readings never count as zero.
- Use a plan login and standard speed. Verify that API keys and routing
  overrides cannot redirect the call. Check payment state, including
  [credits and automatic purchases](https://help.openai.com/en/articles/12642688-using-credits-for-flexible-usage-in-chatgpt-personal-plans).
  `--subscription-only` attests that extra usage, automatic recharge and
  additional resets are off or unavailable. The CLI cannot inspect every
  billing toggle. Stop at preview if this is uncertain.
- The session reserves tokens before each turn and compares window headroom
  with the largest observed per-turn movement plus resolution and applicable
  historical upper estimates. The host can exceed an estimate within a
  single turn. An incomplete receipt blocks the pool across restarts.
- Observed movement uses the whole window as denominator. At integer
  resolution a move from 30% used to 32% used gives 2 observed percentage
  points. Even in an idle, refreshed window, rounding permits about 1–3
  points. Unchanged readings can be below resolution or delayed. Exclude
  resets, rollbacks, configuration changes, stale samples and unconfirmed
  attribution. A limit of 1% cannot be certified from that example.

After a complete screen use `--record-quiet` only when you independently
verified no concurrent use, no resets and refreshed readings for the whole
interval. This local attestation stores a deduplicated measurement from the
matched receipts. Use `--report` without attesting if unsure. Estimation
uses only comparable attributed intervals from the same pseudonymous
account, host and version, plan, actual model, effort, speed, window,
task family and startup scope. A cold estimate remains conservative when
some work is already done. The estimate is an observed envelope, with
sample count, and carries no coverage guarantee.

The adapter reconciles overlapping views of a pool by duration.
Conflicting readings stop the live plan. Movement during an idle gap
between roles prevents attribution for that window. A later report
retains a matching quiet-window attestation and labels its reading as
saved. Only a fresh preflight checks current availability.

## Anonymous fallback

`briefbench bench screen R07 --plan --reading PATH --json` reads an
explicit, local JSON snapshot. No live launch uses this input. Keep it
outside the checkout. Supply a pseudonym and your own timestamps. The
following numbers are invented for illustration.

```json
{
  "at": 1800000000, "account": "local-a", "plan": "example",
  "host": "fixture", "version": "1", "model": "m", "actual_model": "m",
  "effort": "medium", "speed": "standard",
  "windows": {
    "general/10080": {"used": 30, "precision": 1, "reset": 1800200000},
    "general/300": {"used": 7, "precision": 1, "reset": 1800003600}
  }
}
```

The key suffix gives duration in minutes. Use a second, independently
observed `model/10080` where applicable, or `null` if unavailable. A
supplied `rate_limits` event can replace `windows`. Omit personal details,
paths, credentials and unrelated status payloads. An optional `history`
array takes the plan's `scope` and complete `before` and `after` snapshots
per observation, with explicit `quiet`, `refreshed`, `no_reset`, `complete`
booleans and `failed` count. Only true attestations with zero failures
can inform an estimate. See [numeric cases](../tests/test_budget.py).
