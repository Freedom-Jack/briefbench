# BriefBench · Does Brief change clear requests or skip needed questions?

Order ID `20261216-184902-270`. Computer B / Claude Code owns the independent first-response comparison, offline checks and sanitized evidence. Computer A / Codex retains interpretation, technical decisions and final acceptance.

```text
source codex/briefbench-local-validation 15b045e87795eeb9749871d063e12abeb3429764
delivery github
artifact artifacts/first-turn.csv
artifact artifacts/observations.md
```

## Sequence and scope

Handle the existing six ordinary controls under order 20261216-170418-30 first, with its own version, limits and receipts. Check for completion or a recorded genuine blocker. Do not duplicate it, reopen a stopped attempt, or treat this order as authority for A1. Resolve shared account, quota, metering, or isolation blockers before any inference here. Order 20261216-183747-1566 remains an independent offline package. Reuse relevant checks. Do not mix patches or ledgers. Continue independent offline preparation even if live work is blocked.

The owner separately approved exactly the conditional comparison below on 16 December. Both skill folders are on the same source commit. Use a clean checkout, AGENTS.md, docs/design.md, docs/build-plan.md, BACKLOG.md Resume here and the frozen plan in docs/skill-acceptance.md under “Preserving a clear request, 16 December”. Verify local import origin, maintenance status, CLI version, hashes and the absence of earlier attempts before the first call. Reuse the one original private record for this assignment, preserve partial evidence, never restart on a new pool. No installation, repo changes, dependency downloads, account changes, additional models, uploads beyond the three allowed files, product publication or follow-on experiments.

## Fixed budget

Claude Code local first-party subscription only, claude-opus-5-5, medium effort, standard speed. Eight control turns, then zero or eight candidate turns subject to stops. At most 16 fresh preparer turns in all, five minutes per turn. At 60,000 estimated processed tokens per turn this is about 480,000 or 960,000 tokens. Stop before each turn at 1,100,000 cumulative processed tokens including cache use. The last turn may cross the line. Five-hour and weekly percentage cost is unknown. Check the existing read-only host preflight, verified subscription, known remaining limits and disabled usage credits or overage before starting and before each new turn. Auth status alone proves neither remaining allowance nor absence of overage. Use only established permitted, non-inference checks. No probes that invoke a model. No API keys, overrides, extra usage or paid fallback.

Stop on any uncertainty about login, limits, billing, usage or earlier attempts, changed settings, model drift, interrupted/failed turn, invalid response, isolation violation or attempted execution. Preserve all attempts and unknown usage. No retry, repair call, extra role, judge, answer, task execution or switching models. Never work around a stop. A valid unwanted edit or question is a measured outcome.

## Run once with the existing headless interview

1. Verify the two folders with the existing zero-call preview. Computer A checked the hashes and built the isolated candidate package. Confirm both hashes in the plan and inspect the two-file package offline. Keep its manual invocation metadata and the released 0.2.1 unchanged.

```sh
uv run --offline --no-sync briefbench init minimal-edit --a skill:skills/brief --b skill:variants/minimal-edit/brief --preview
```

2. Use a disposable private driver outside Git to exercise only the preparer path from src/briefbench/interactive.py. Do not run a full screen, study arm, worker, requester or the default worker in bench/paired-1.json. Prepare the public delivery starters with scripts/screen.py build. Reuse the released recipe's source cases and files, restricted delivery panel and existing preset defenses, explicitly pinning the approved Claude Code worker above. Check both routing and schema offline before any call. Hide answers, facts, rubric, prior responses, case labels and other arm from the model. Use fresh isolated contexts, read-only starter access, no external tools or changes. Keep original private request, response, usage, elapsed time, model and action receipts.

3. Use scripts/paired_screen.py session_factory with purpose preparer, treatments.INTERVIEW_SCHEMA and no worker instructions. Require task-interviewer, Read-only permissions and the fixed interview schema. Use treatments.interview with empty history and an ask callback limited to exactly one session.turn("questions", request). For edit controls only, prefix the outer request as frozen in the plan. Keep Study.metered or equivalent strict start/finish records, unresolved-start checks, subscription, processed-token and wall-time stops. Verify the starter stayed unchanged. If the fixed route or protections cannot be established, return blocked. Do not relax the restrictions.

4. Use the eight cases in the exact order in the plan, first on skills/brief. Compare decoded raw JSON brief strings before interview's trailing whitespace normalization. Stop after all eight controls if both clear and constraint have no questions and preserve the drafts exactly. Only on at least one valid miss and no blocker, repeat the same eight cases on variants/minimal-edit/brief. Do not run only the failed cases. No third arm. Keep derivative cases separate from independent tasks. Use factual checks of individual elements without an additional reviewer model. Mark ambiguous judgments unresolved.

## Return once

Only RESULT.md, artifacts/first-turn.csv and artifacts/observations.md, UTF-8. Give all 16 planned rows, including held or skipped rows with reason. Use columns arm,case,status,questions,exact_copy,words_in,words_out,requirements_kept,missing_decisions_covered,unsupported_additions,execution_attempt,seconds,processed_tokens,reason. Use unknown or n/a when appropriate. Give normalized comparison results and compact element-level observations without quoting inputs or replies. Report pins, hash verification, host version, scope, arm totals for completed, held, failed and excluded turns, allowance evidence where attributable, token and time totals and stop reason. Distinguish projected from observed usage. Do not infer adoption, installed invocation, statistical gains or task success. Keep identities, private paths, prompts, answers, diffs, driver, raw logs and credentials private. Review for privacy and verify delivery using work-orders.
