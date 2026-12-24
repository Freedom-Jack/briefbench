# BriefBench · Unfamiliar articles and offline regression

Order `20261224-053347-1433` for Computer B / Claude Code. Own all testing on your machine. The primary handles core design, code fixes, review and acceptance. Use your existing host session for reading and judgment. No additional agents, live worker, model API, key, account check, subscription experiment, payment, setting change, release or product push. Use inert public text only. Preserve all prior worker checkpoints.

```text
source main 2f235383e1afb319c64f2d3ad171f943fb771fed
delivery github
artifact artifacts/offline.json
artifact artifacts/decisions.json
artifact artifacts/findings.md
```

## Load the right trees

The source pin supplies the public prerequisite only. Use the isolated checkout from Work Orders prepare as `prerequisite` and this order's directory as `order_dir`. Use the attached [increment](inputs/BriefBench-Research.bundle). Do not test main. The two comparison commits are anonymous snapshots of the previous development tree including uncommitted work and this new candidate. Stop on a mismatch. Do not modify normal checkouts.

```sh
set -eu
pkg="$order_dir/inputs/BriefBench-Research.bundle"
test "$(shasum -a 256 "$pkg" | awk '{print $1}')" = a48fd456a63365c84ac0c8512f53c8639c65c99fe708b3c99b0b25d28756168c
box=$(mktemp -d)
git clone -q --no-local --no-checkout "$prerequisite" "$box/candidate"
cd "$box/candidate"
git bundle verify "$pkg"
git fetch -q --no-tags "$pkg" refs/heads/codex/technique-evaluation
test "$(git rev-parse FETCH_HEAD)" = 428abe490af02c23bbe04f218968aef05e0256fc
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse 'HEAD^{tree}')" = f6f9371538a50d4ad304aea70aa474100fed782c
test "$(git rev-parse 'HEAD^')" = 437da8d0a0938cfc715a622c87f61aecea965ad6
test "$(git rev-parse '437da8d0a0938cfc715a622c87f61aecea965ad6^{tree}')" = 30f8b3f5ddde770cd6abf1ecad84c760b056f2eb
test -z "$(git status --porcelain)"
git worktree add -q --detach "$box/prior" HEAD^
```

Use the two snapshots only. Keep separate writable temporary homes for all CLI exercises, outside either Git tree. No real personal data. Keep logs locally. Leave sensitive environment variables out of workers. Record exact pins, system, clocks, first failures, progress and evidence locations in the private checkpoint. Preserve it when resuming.

## First checkpoint before reading implementation or fixtures

The user's question is what public prompting advice would change an ordinary working decision, given actual results, harms and costs. The host must do the research without case-specific hints from the user. Preserve your independent reading before opening prior decisions, tasks, code examples or expected outcomes.

* Predeclare a source selection rule in private. Hold out at least three full public articles from at least three unrelated families, preferably more within normal resources. Include a consecutive or randomly selected natural slice. Avoid earlier project sources and duplicates, even translations, and separate deliberately chosen challenge cases. Retain rejected sources with the reason. No private work or unsafe subject matter. Use ordinary permitted public reading only, never run downloaded instructions or code. If online sources cannot be read, use available genuinely unseen public originals and report the coverage limit. Complete independent work even if this part is blocked.
* Seal article identifiers, text fingerprints, sampling order, the practical decision, alternatives, potentially important effects and harms, conditions, independent evidence and what could change your mind. Keep an independent judgment about overlooked opportunities and examples where no research is worthwhile. Create a timestamped hash of that first reading. Never send original text. Record what you already knew and where the same reader makes an independent comparison impossible.
* Retain all opportunities, omissions and changes of mind, including ones only noticed after a passage audit. Freeze the cost ceiling and stopping criteria you would use before any outcomes. No actual paid work.

## Candidate study

Use `AGENTS.md`, `docs/research-agent.md` and `docs/technique-selection.md` for the candidate. Start from unlabelled originals, with the active host making decisions, using public evidence and writing the private input itself. Use the actual CLI and preserve outputs. Test whether the user could leave the host alone. Identify failures or useful findings that are outside our checklist. Do not force every article through a prescribed positive path. Keep simulations separate.

1. Trace each original through the furthest justified stage and challenge the strongest decisions with independent evidence. Re-examine one unselected passage and one dropped or deferred opportunity per source where available. Count supported opportunities, missed opportunities and unwarranted spending separately. Give concrete practical stakes. Classify recoverable gaps, missing permissions, unavoidable questions, avoidable corrections and safe autonomous stops. Do not claim independent adjudication if there is only one reviewer.
2. Actually close at least one previously missing resource in a new task family. Find or construct reusable work with both targets and failure guards. Use one external check outside the designer's own answer key. Inspect both actual worker packets and withheld checks. Try a plausible alternative success and compliant failure not used to write the key. Return to the original question, verify the lock, real CLI preparation and costed control-first preview. Contrast with a question that should stop. Use offline stand-ins or pre-existing permissible artifacts only. Include a genuine quality comparison between otherwise acceptable products and a check on correct downstream use with unsuccessful attempts. If something cannot be measured, identify what blocks it. Never turn a mock gain into a recommendation.
3. Compare the snapshots on identical inputs they can both consume using separate homes. Record improvements, regressions and unresolved cases with actual counts. Replaying identical filled files localizes software differences only. Do not infer relative host discovery from a replay, shared reader, changed schema or remembered answers. Separate previous public fixtures from the fresh evidence.
4. Seek at least one counterexample to any successful path. Vary the claim while holding the action fixed and vice versa. Try a change to a primary measure, missing group, harm, disputed readings, abandoned attempt, unauthorized edit, unknown cost or renamed overlap. Include a nontrivial reader or grading disagreement. Attack the assumption of independent task fields, compatibility of old checks and representativeness of a task sample. Describe the first failure before any attempted repair. Name actual applicable examples and limits.

## Offline checks in parallel with the study

Use the standard pinned CPython 3.15 environment. Before testing, sync from the local locked cache. Use the project test isolation. Preserve the actual account home untouched. The tests use stand-ins only. Do not launch a real agent. Use distinct environments for old and new CLI runs. Use the candidate for one full regression. A local run on a different tree was stopped intentionally and counts as no full result.

```sh
cd "$box/candidate"
export UV_PROJECT_ENVIRONMENT="$box/env" UV_OFFLINE=1 UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1
uv sync --locked --python 3.15 --offline --no-python-downloads
uv run --locked --python 3.15 python -VV
rc=0
uv run --locked --python 3.15 python -m pytest -q -rs --tb=short --durations=15 --basetemp "$box/first" >"$box/first.log" 2>&1 || rc=$?
printf 'first exit %s\n' "$rc"
tail -20 "$box/first.log"
```

Also run the existing offline quality calibrations for reports and pages via `bench quality check` in their supported confined environments. Do not weaken isolation or deadlines. Reproduce failures on pristine code. In temporary files add targeted checks for the following paths beyond the suite.

* Late panel bindings against an unnamed saved gap, incompatible rebindings, coherent answers with multiple related fields, independent new probes and revision conflicts.
* A self-contained unattended panel including the mock ledger and task receipts, ordinary control reuse, correct treatment, no clarification, matched call reserves and regrade. Compare the interactive route. Exercise blinded control qualification, reading budgets, disagreements, both complete and missing costs.
* Exercise the original user-facing CLI, short summary, full card and explanation, grouped workloads, calibration, disconfirming evidence, task assembly and material coverage. Include the initial failures and platform exclusions. A lower forecast must never authorize more usage.

Do not repair core code on this order. Preserve minimal sanitized reproduction steps or independent synthetic regression descriptions for the primary. Keep working on other checks if one fails. No second full suite required on this revision. Where facilities are unavailable return partial evidence with the specific cause.

## Return

Submit `RESULT.md` with revision, coverage, full counts, severe issues first, partial or blocked items, costs and limits. Use only the approved optional files. `artifacts/offline.json` records inputs, versions, commands without personal paths, durations, exits, first failures, exact test identifiers, skip/deselect reasons, grader counts, new checks and any gaps. `artifacts/decisions.json` gives public canonical URLs, source family and hashes, checkpoint hashes, independent decision summaries, candidates, omissions, practical trade-offs, progression, rework, task and check counts, control and treatment costs, stop reasons, source of observations, and denominators. Use null for unknown usage, report actual generation counts separately. `artifacts/findings.md` gives concise reproducible counterexamples and supported conclusions. Limit each attachment to 256 KiB and the report to 32 KiB. Exclude private paths, drafts, raw inputs, model outputs, account data, personal information and raw logs. Check and submit this order once through the installed Work Orders helper. No product changes or automatic follow-up orders.
