# BriefBench · Six ordinary interactive controls for missing product decisions

Order ID `20261216-170418-30`. Computer B / Claude Code. Computer A / Codex retains design, failure relevance judgments, evidence review and final acceptance.

```text
source codex/briefbench-local-validation 47b7ca0a682567e52fd48f3752bc4ad032f4ba42
delivery github
artifact artifacts/ordinary.csv
```

## Exact owner authorization and prerequisite

The owner approved this separate bounded A1-only development plan on 16 December. Do not extend or repeat the offline order 20261216-165822-1858. Finish and verify delivery of its independent offline results first. Reuse them. Hold this live step on any unresolved failure, relevant missing check, mismatch or conflict. Do not treat this instruction as acceptance of either assignment. A prior return alone grants no authority.

Use only the pinned source, the existing approved subscription and the original private storage on Computer B. Read AGENTS.md, docs/design.md, the relevant build plan, BACKLOG.md Resume here and docs/bench.md on one implicit feature decision. Verify clean checkout, import origin, frozen assets and current maintenance status. Use the bench's standard defaults except the lower pool ceiling below. This is one shared pool. Check for earlier assignments, reuse exact approved completed work, never make a new pool to bypass a stop. Keep H/U locked and I closed. No private user materials, other experiments, candidate, retry, alternate agents, settings change, setup changes, extra costs or product publication.

## Scope

Only feature-decisions-1 ordinary interactive A1. Three incomplete and three complete synthetic coding requests, on the fixed rate limit, pagination and retry families. No B1 or B2. Claude Code, claude-opus-5-5, medium effort for worker and scripted requester. Five minutes per worker turn. Three questions total per task. Six to 42 role turns for six fresh arms, approximately 1,080,000 processed tokens. The owner accepts that weekly and five-hour percentage changes are unknown. 1,200,000 cumulative processed tokens is a between-turn stop. One running turn can cross it. Check usage before each turn and stop at the line or on unknown consumption or any blocker. No paid API, billing fallback, extra usage or other model.

## Entry point and stop rules

First verify read-only subscription-only authentication, no API-key or billing override, no paid fallback and adequate remaining limits under the project's established preflight. Do not change the account or patch the pinned code. Verify privacy and isolation. If any check fails or cannot be verified, return blocked before inference. Never print or upload authentication details.

Use the existing environment without downloads. Make materials only if absent. Preview first. Require the exact worker, task identities, conditions, usage estimate and ceiling. Pause on disagreement. Only after every preceding condition clears run the final command once.

```sh
uv run --offline --no-sync briefbench bench --bench bench/feature-decisions-1.json make
uv run --offline --no-sync briefbench bench --bench bench/feature-decisions-1.json interactive --case '@panel' --max-tokens 1200000 --plan
uv run --offline --no-sync briefbench bench --bench bench/feature-decisions-1.json interactive --case '@panel' --max-tokens 1200000 --yes
```

Preserve failures, interrupted work and missing usage. Do not use --retry, --variant, --copy-brief or --reviewed-miss. No substitutions or follow-on calls. Record only available trusted allowance differences and whether attributable, otherwise unknown. Separate measured time and tokens from projections. Stop at completion or first genuine block. Continue only offline evidence preparation after a block.

## Return once

Only RESULT.md and artifacts/ordinary.csv. Include pins, prerequisite outcome, checks, scope, version and limits, numbers completed, held, failed, excluded and interrupted, totals and any discrepancy. Give the UTF-8 CSV columns family,stratum,status,resolved,protected_changed,questions,role_turns,seconds,tokens,decision_observed,miss_basis. One row per planned case. Record unavailable data as unknown. Distinguish not asking from an incorrect implementation after obtaining the decision. Report brief sanitized factual observations for Computer A to assess. No automatic relevance decisions or efficacy conclusions. Preserve original receipts and detailed evidence privately. No private paths, task or prompt text, answers, code, raw logs, account details, credentials or identifiers. Check privacy and verify GitHub return through the work-orders helper. No other uploads or communication.
