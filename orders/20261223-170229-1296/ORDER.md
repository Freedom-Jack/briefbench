# BriefBench · Mac full offline regression after artifact and timeout fixes

Order ID `20261223-170229-1296` · Computer B / Claude Code on macOS. Codex owns core implementation, architecture and acceptance. This is the only full regression requested for the updated candidate. The Windows host runs platform-specific and affected groups.

```text
source main 2f235383e1afb319c64f2d3ad171f943fb771fed
delivery github
artifact artifacts/offline.json
```

## Start on the attached commit

The source line gives the helper its public prerequisite only. Run no tests on main. The full candidate is in [this order's Git bundle](inputs/BriefBench-Mac-170229.bundle). Do not reuse results from ae3d280, d566380, the previous Mac regression, source labeling or the 36 edit study. Reuse a checkpoint only for this exact order and candidate.

Use the helper's clean prepared clone as prerequisite and the absolute directory containing this file as order_dir. Import the bundle into a separate temporary clone. Verify each identifier and stop on mismatch. Keep temporary logs and environments outside Git. Do not touch the ordinary checkout.

```sh
set -eu
pkg="$order_dir/inputs/BriefBench-Mac-170229.bundle"
test "$(shasum -a 256 "$pkg" | awk '{print $1}')" = a32f470e9ca0af2a9e62964ae37ff89d3b1a582765051fc8ec141bfb6296bb9d
box=$(mktemp -d)
git clone -q --no-local --no-checkout "$prerequisite" "$box/candidate"
cd "$box/candidate"
git bundle verify "$pkg"
git fetch -q --no-tags "$pkg" refs/heads/codex/technique-evaluation
test "$(git rev-parse FETCH_HEAD)" = cd45a6a1433fd9f259ae9ae72923fa7769ea132b
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse 'HEAD^{tree}')" = 8398cd2465d4a3457025dffd170b07f4544f934d
test -z "$(git status --porcelain)"
export UV_PROJECT_ENVIRONMENT="$box/env" UV_OFFLINE=1 UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1
uv sync --locked --python 3.15 --offline --no-python-downloads
uv run --locked --python 3.15 python -VV
rc=0
uv run --locked --python 3.15 python -m pytest -q -rs --tb=short --durations=15 --basetemp "$box/first" >"$box/first.log" 2>&1 || rc=$?
printf 'first exit %s\n' "$rc"
tail -20 "$box/first.log"
```

## Checks and evidence

Record verified input, actual start and progress in private CHECKPOINT.md. Preserve the first result. Include collection, deselections, skips with reasons, failures, duration and warnings. Reproduce failures on the exact tree with fresh pytest directories. If a routine local fix is needed, keep the diff in a disposable copy and retest affected groups separately. Report modified and original runs separately. Avoid another full run unless needed to test a changed candidate. Escalate core decisions to Codex without changing scoring rules, isolation or pins. Do not rerun completed work from previous orders.

The last Mac run found three result-card failures. Those and the new supplied-artifact and matched-control tests need coverage on this pin. Verify journal grading including timeout handling. Windows saw a transient staged-accounting failure when the host was busy. A fresh targeted rerun passed. Inspect any failure independently.

After the suite use an empty private BRIEFBENCH_HOME outside Git, run the native offline reports check on this new protocol, and try the pages check once if a local browser is already available. Confirm both exit and JSON status, calibration pin, number passed, repeats, and any unavailable reason. A browser problem need not block the reports check. Install nothing new.

```sh
export BRIEFBENCH_HOME="$box/isolated-data"
mkdir -p "$BRIEFBENCH_HOME"
for family in reports pages
do
  rc=0
  uv run --locked --python 3.15 briefbench bench quality check "$family" --json >"$box/$family.json" 2>"$box/$family.err" || rc=$?
  printf '%s exit %s\n' "$family" "$rc"
done
git status --porcelain
```

Return a concise repository-safe RESULT.md and optionally artifacts/offline.json via this order. Include exact bundle SHA, commit, tree, interpreter, clean status, first and retry counts, native check results, remaining blockers and limitations. Exclude personal information, machine names, private paths, unpublished changes, source materials, diffs, prompts, raw logs and credentials. No live tests, real models, API calls, nested agents, additional fees, daily Skill changes, source uploads, merging or release. Stop after returning this order.
