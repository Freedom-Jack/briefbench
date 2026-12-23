# BriefBench · Mac offline regression on the attached candidate

Order ID `20261223-061402-1772` · Computer B / Claude Code · Codex owns architecture and final acceptance.

```text
source main 2f235383e1afb319c64f2d3ad171f943fb771fed
delivery github
artifact artifacts/offline.json
```

## Exact input and isolation

`source` is ONLY the public prerequisite for the exchange helper's `prepare`. Never test it for this order. The owner has supplied the exact candidate as [the attached Git bundle](inputs/BriefBench-Mac-20261223.bundle). Use the file from this order's inputs directory. No manual transfer is needed. Reuse an existing checkpoint or running test on this exact candidate and avoid duplicate runs. The only testable commit is `ae3d280a2749a0db78d717f1434d92a093e92cff` and its Git tree is `0033b1ed03a4cb79b673f6f4366604ce1d965d41`. Bundle SHA-256 `21233722ed3f73961f690899952b796631b1d329b5eacf989250f09f05196098`. Check these independently. If unavailable or mismatched, keep a private checkpoint and tell the owner. Do not finish with an older run. Resume as soon as the file is available.

Use the clean prepared clone as a local prerequisite. From outside it make a SECOND private temporary clone and import the bundle there. With `prerequisite` set to the verified prepared source checkout and `order_dir` set to the absolute directory containing this ORDER.md, run the equivalent of this block and stop on any error.

```sh
set -eu
pkg="$order_dir/inputs/BriefBench-Mac-20261223.bundle"
test "$(shasum -a 256 "$pkg" | awk '{print $1}')" = 21233722ed3f73961f690899952b796631b1d329b5eacf989250f09f05196098
box=$(mktemp -d)
git clone -q --no-local --no-checkout "$prerequisite" "$box/candidate"
cd "$box/candidate"
git bundle verify "$pkg"
git fetch -q --no-tags "$pkg" refs/heads/codex/technique-evaluation
test "$(git rev-parse FETCH_HEAD)" = ae3d280a2749a0db78d717f1434d92a093e92cff
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse 'HEAD^{tree}')" = 0033b1ed03a4cb79b673f6f4366604ce1d965d41
test -z "$(git status --porcelain)"
export UV_PROJECT_ENVIRONMENT="$box/env" UV_OFFLINE=1 UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1
uv sync --locked --python 3.15 --offline --no-python-downloads
uv run --locked --python 3.15 python -VV
rc=0
uv run --locked --python 3.15 python -m pytest -q -rs --tb=short --durations=15 --basetemp "$box/first" >"$box/first.log" 2>&1 || rc=$?
printf 'first exit %s\n' "$rc"
tail -20 "$box/first.log"
```

## Scope and checkpoints

Run the entire default non-live collection once on the pristine candidate, explicit CPython 3.15 only (the Mac used 3.15.3 on the last order). Record exit status even on failure. Preserve test count, skips, deselections, durations and reasons. Capture the first failing outputs privately before triage. A prior Windows targeted pass and the earlier public 1,775-test baseline are distinct checkpoints. Do not duplicate previous orders on source labeling or the 36 public follow-up changes. No Windows-only checks on Mac. Use the existing isolated test fixtures and independent temporary directories outside Git. Keep private data, credentials, real home and the ordinary checkout untouched.

Triage all failures. Reproduce failing groups on the same clean pin with fresh external temporary directories. For routine test/environment issues only, apply a small local fix in a disposable separate copy, retain the private diff, retest affected groups then rerun the full offline suite there if changed. Report the clean and modified outcomes separately. Never weaken an expectation, override an isolation gate, change protocol pins, the daily Skill or core decisions. Leave product issues to Codex. If default tests pass there is no need to rerun that suite. Complete independent checks despite any platform gap. For this exact candidate also try the existing offline `bench quality check reports --json` and `bench quality check pages --json` via uv run --locked briefbench, with temporary BRIEFBENCH_HOME, available safe sandbox and installed local browser only. Apply a bounded timeout and preserve any unsupported or timed-out check. No downloads or installation. No other jobs.

Record verified input IDs, start, progress, first failures and retry results in your private CHECKPOINT.md. Return only repository-safe RESULT.md and optionally artifacts/offline.json through this work order. Include input commit and tree, interpreter, offline command, clean status, full counts, issue categories, retry counts, calibration outcomes and remaining blockers. Do not include candidate contents, diffs, new symbols, test code, user material, private paths, machine identifiers, raw logs or secrets in the return. Keep any patch local for private transfer. No live tests, real model calls, nested agents, extra fees, API, public product uploads, merge or release. Stop after returning this order.
