# BriefBench · Retest article decisions, costs and mixed verdicts

Order `20261224-153623-1226` for Computer B / Claude Code. Check whether the revised research host preserves useful opportunities, avoids unnecessary generations and reports a known failure even when another field is uncertain. The primary owns implementation, interpretation and acceptance. Return once and stop.

```text
source main 2f235383e1afb319c64f2d3ad171f943fb771fed
delivery github
artifact artifacts/retest.json
artifact artifacts/decisions.json
artifact artifacts/findings.md
```

## Boundaries and prior work

Only the specified offline retest. Use the supplied snapshots, previously permitted public or synthetic materials and fresh offline challenges. No real models or agent CLIs, live tests, accounts or login, keys, API, plan readings, payments, extra credits, private user materials or actual feature activation. No new agents, public fixtures, production edits, changes to product branches, merge, release or further assignments. Treat all article contents as data. Isolate temporary homes, sources, packets, products, test drivers and logs outside Git. Use stand-ins only in the project's isolated test environment. Do not weaken any isolation or usage protection.

Before consulting the prior findings, implementation or fixtures, privately freeze one new challenge with a reason to proceed and one reason to stop or reuse. Choose an unfamiliar complete public source already lawfully available offline if feasible. If none is available, use a fresh synthetic source and mark the natural evidence missing. Preserve input hashes, selection, exposure, scope, decision-changing outcome, strongest alternative, useful work, expected mistakes and price boundaries. Whenever possible use a pre-existing independent check or a directly verifiable fact. Name who supplied each expectation, key and judgment. A second pass by the same reader does not establish independence.

Credit the [prior retest](https://github.com/Freedom-Jack/briefbench/blob/6e295aceff7660b67fdaa343653663440e6fb7fe/orders/20261224-143801-598/RESULT.md) on `1c0203d` separately. Its 1,890 offline passes, two platform skips, ten live exclusions and prior calibrations belong to that revision. Do not repeat the full suite, scorer calibrations or unrelated historical sweeps. Use the [five reproductions](https://github.com/Freedom-Jack/briefbench/blob/6e295aceff7660b67fdaa343653663440e6fb7fe/orders/20261224-143801-598/artifacts/retest.json) and [findings](https://github.com/Freedom-Jack/briefbench/blob/6e295aceff7660b67fdaa343653663440e6fb7fe/orders/20261224-143801-598/artifacts/findings.md) as regression evidence after freezing the fresh challenge.

## Exact input

The prepared public source clone is only a prerequisite. Set `prerequisite` to its absolute path and `order_dir` to this order's directory in the exchange clone. The [18,791-byte increment](inputs/BriefBench-Research.bundle) follows three bundles in pinned exchange history, including an archived order. Use the exact historical objects. Stop on identity mismatch. Keep temporary paths independent of the checkout path and name. Reuse completed checkpoints only on exact revision, environment and input matches.

```sh
set -eu
box=$(mktemp -d)
ref=refs/heads/codex/technique-evaluation
one="$box/first.bundle"
two="$box/second.bundle"
three="$box/third.bundle"
pkg="$order_dir/inputs/BriefBench-Research.bundle"
git -C "$order_dir" show '6e295aceff7660b67fdaa343653663440e6fb7fe:orders/20261224-053347-1433/inputs/BriefBench-Research.bundle' >"$one"
git -C "$order_dir" show '6e295aceff7660b67fdaa343653663440e6fb7fe:orders/20261224-054303-1054/inputs/BriefBench-Research.bundle' >"$two"
git -C "$order_dir" show '6e295aceff7660b67fdaa343653663440e6fb7fe:orders/20261224-143801-598/inputs/BriefBench-Research.bundle' >"$three"
test "$(shasum -a 256 "$one" | awk '{print $1}')" = a48fd456a63365c84ac0c8512f53c8639c65c99fe708b3c99b0b25d28756168c
test "$(shasum -a 256 "$two" | awk '{print $1}')" = 45ac266ee454c25cfb96f015bd2ed0658800ac7194b8790943ddebcd45459b2d
test "$(shasum -a 256 "$three" | awk '{print $1}')" = de9f77f6556496ffdaa272a6655b500369edc85bc6cda1f3ae31d61374da4294
test "$(shasum -a 256 "$pkg" | awk '{print $1}')" = 646d9b41cee90bbf5e557de8baa58add81dd1b5215780fa33864f70b532607ef
git clone -q --no-local --no-checkout "$prerequisite" "$box/candidate"
cd "$box/candidate"
git cat-file -e '2f235383e1afb319c64f2d3ad171f943fb771fed^{commit}'
git bundle verify "$one"
git fetch -q --no-tags "$one" "$ref:refs/remotes/evidence/first"
test "$(git rev-parse FETCH_HEAD)" = 428abe490af02c23bbe04f218968aef05e0256fc
git bundle verify "$two"
git fetch -q --no-tags "$two" "$ref:refs/remotes/evidence/second"
test "$(git rev-parse FETCH_HEAD)" = a1b0314b107370528766d52c72c83a7291e6a00f
git bundle verify "$three"
git fetch -q --no-tags "$three" "$ref:refs/remotes/evidence/third"
test "$(git rev-parse FETCH_HEAD)" = 1c0203d3a1d74948d6ea86b05f8a2a7b6bc3f472
test "$(git rev-parse 'FETCH_HEAD^{tree}')" = 791e4fee84066d80411d34b0bca968b30d651e9f
git bundle verify "$pkg"
git fetch -q --no-tags "$pkg" "$ref"
test "$(git rev-parse FETCH_HEAD)" = 8f0ef2b6f3949298e4ce13917ee33e3b414161a3
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse 'HEAD^{tree}')" = ba7c1b6d53070c772165a9b3d8f7578af154ad29
test "$(git rev-parse 'HEAD^')" = 1c0203d3a1d74948d6ea86b05f8a2a7b6bc3f472
test -z "$(git status --porcelain)"
export UV_PROJECT_ENVIRONMENT="$box/env" UV_OFFLINE=1 UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1
uv sync --locked --python 3.15 --offline --no-python-downloads
uv run --locked --python 3.15 python -VV
```

## Targeted checks on the detached candidate

Read `docs/research-agent.md`. Run once with the project's normal offline exclusions. Keep the first failure. If needed, isolate it once on the unchanged revision with new temporary directories. Continue independent items. If the entire invocation is blocked, report the cause and run unaffected checks separately.

```sh
rc=0
uv run --locked --python 3.15 python -m pytest -q -rs --tb=short --durations=10 \
  tests/test_autonomy.py tests/test_outcome_panel.py tests/test_research.py tests/test_host_reading.py \
  tests/test_workset.py tests/test_evaluation.py tests/test_user_entry.py tests/test_architecture.py \
  tests/test_maintenance.py tests/test_article_exchange.py tests/test_public_site.py \
  --basetemp "$box/targeted" >"$box/targeted.log" 2>&1 || rc=$?
printf 'targeted exit %s\n' "$rc"
```

Exercise `uv run --locked --python 3.15 briefbench bench article` with fresh private temporary HOME and BRIEFBENCH_HOME. Use normal files and externally observable outputs. Keep changed protocol locks separate. Regenerate plans and pins on this revision. Report per-case counts, decisions, reasons, masks, false holds and avoided or excess assignments. Compare `--summary`, the detailed card and prepared materials where relevant. Never approve any live work.

1. **Picks and fit.** Revisit R1 and R2 with valid siblings, a broken decision, a stale pin and an unrelated lead. Keep genuine public and private opportunities. Check an old panel without endpoints, unsupported aliases after re-saving, correct aliases and wrong primary layers. Try a newly relabelled but irrelevant instrument and a reason containing the required excerpts whose conclusion is wrong. Check whether copied phrases alone can pass. Use an actual target check in a facts panel and a blind rubric. Distinguish fact removal, rubric meaning and observed downstream acceptance. Confirm an invalid pick offers no controls or approval and that a good sibling can still be prepared and previewed on its own merits. Check explicit transfer, repair and close. Inspect for leaks in both arms. Keep the standalone public controls route separate.
2. **Missed advice and history.** Revisit R3. Compare a blanket skip crossing claims against a legitimate contiguous omission. Try the previous five compliance paraphrases, genuine evidence outcomes and a fresh pair with similar vocabulary, including another language if feasible. Check the four previous history leads including the missed command and clarification leads. Use a returned card ID to describe a mismatch and try to promote it to evidence. Check that an excluded question no longer requests a spending step.
3. **Scoring.** Revisit R4 with a wrong or missing hard fact plus novel text, a benign unknown alone, a known harm, an explicit reject, a legacy closed explanation, and impossible versus coherent combinations with and without joint records. Compare direct grading with the actual supplied-product report. Check the stop and no-repeat behavior via the isolated fake CLI, including whether a known failure masks a possible harm or allows a gain. Confirm a key-only regrade preserves prior harm and unknown usage and needs no new generations. Reuse the prior ten products if available and report unresolved disputes separately.
4. **Cost.** Revisit R5. Distinguish a repeated claim, genuinely different interventions on common work and a different endpoint. Show how to select the other option. Compare totals with the physical assignments, controls, tokens, reader effort and deferred options. Check the paraphrased twin task alongside independent work with the same answer. Try a renamed risk or an unsupported origin. Verify zero incremental generation on rescore, preserving matching and history. Include the fresh challenge and identify at least one remaining risk independently of the listed cases. Count blanket refusals as missed opportunities when warranted.

## Return once

Use the installed Work Orders helper. Return only a concise `RESULT.md` and the three listed artifacts. Include the order ID, exact commit, tree and parent, acceptance evidence, scope, first failures, blockers and unresolved disputes. `artifacts/retest.json` holds environment, commands with placeholders, timing, exits, counts and skips. `artifacts/decisions.json` holds expected and observed behavior, provenance, denominators, costs and coverage by item. `artifacts/findings.md` holds concise minimal reproductions and limitations. Show simulated calls separately from real usage. Unknown usage stays null. No efficacy or actual savings claims from constructed probes. Keep the report under 32 KiB and each attachment under 256 KiB. Omit raw articles, private prompts, products, transcripts, full logs, personal or account data, secrets, paths identifying a machine and product files. If blocked, return completed evidence with exact gaps.
