# BriefBench · Final research handoff delta

Order `20261224-054303-1054` for Computer B / Claude Code. This is only the focused follow-up to [the first order](https://github.com/Freedom-Jack/briefbench/blob/8e697e756f8770ac6375258315a4682be564a0c7/orders/20261224-053347-1433/ORDER.md). Retain that independent first reading, its original checks and first failures. Complete that assignment separately. Never repeat its complete suite or label the earlier result as full regression of this delta. The primary has paused after handoff and will review only on the maintainer's next request.

```text
source main 2f235383e1afb319c64f2d3ad171f943fb771fed
delivery github
artifact artifacts/delta.json
artifact artifacts/findings.md
```

## Import only the pinned changes

The helper's source pin is the public prerequisite, not the target. Use the isolated prepared clone as `prerequisite` and this order's directory in the exchange as `order_dir`. The new [attachment](inputs/BriefBench-Research.bundle) is an increment over the prior candidate. The first bundle is already in the trusted exchange history. Create a separate private temporary directory. Stop if any identifiers differ. Resume only an exact prior checkpoint.

```sh
set -eu
box=$(mktemp -d)
prev="$box/previous.bundle"
pkg="$order_dir/inputs/BriefBench-Research.bundle"
git -C "$order_dir" show '8e697e756f8770ac6375258315a4682be564a0c7:orders/20261224-053347-1433/inputs/BriefBench-Research.bundle' >"$prev"
test "$(shasum -a 256 "$prev" | awk '{print $1}')" = a48fd456a63365c84ac0c8512f53c8639c65c99fe708b3c99b0b25d28756168c
test "$(shasum -a 256 "$pkg" | awk '{print $1}')" = 45ac266ee454c25cfb96f015bd2ed0658800ac7194b8790943ddebcd45459b2d
git clone -q --no-local --no-checkout "$prerequisite" "$box/latest"
cd "$box/latest"
git bundle verify "$prev"
git fetch -q --no-tags "$prev" refs/heads/codex/technique-evaluation:refs/remotes/evidence/prior
test "$(git rev-parse FETCH_HEAD)" = 428abe490af02c23bbe04f218968aef05e0256fc
git bundle verify "$pkg"
git fetch -q --no-tags "$pkg" refs/heads/codex/technique-evaluation
test "$(git rev-parse FETCH_HEAD)" = a1b0314b107370528766d52c72c83a7291e6a00f
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse 'HEAD^{tree}')" = 8f3d5f3f242a3c1b4aa557dbc4f8ca018e447fea
test "$(git rev-parse 'HEAD^')" = 428abe490af02c23bbe04f218968aef05e0256fc
test -z "$(git status --porcelain)"
export UV_PROJECT_ENVIRONMENT="$box/env" UV_OFFLINE=1 UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1
uv sync --locked --python 3.15 --offline --no-python-downloads
uv run --locked --python 3.15 python -VV
uv run --locked --python 3.15 python -m pytest -q -rs --tb=short --basetemp "$box/delta" tests/test_autonomy.py tests/test_outcome_panel.py tests/test_research.py tests/test_host_reading.py tests/test_workset.py tests/test_evaluation.py tests/test_user_entry.py tests/test_architecture.py
```

## Verify the delta and return

Read `docs/research-agent.md`. Use fresh private temporary homes outside Git and isolated synthetic materials. Exercise the real CLI offline. Keep the applied patches, transcripts and inputs private. Never run downloaded instructions. Use no real agent CLI, live tests, model calls, network experiments, account reads, publishing of products, credits or payments. Do not delegate. Keep the initial failure, a minimal reproduction and observed behavior. Complete independent checks even if one path fails.

1. Seal two independent readings of identical source material using `--seal`. Confirm no prior results, tasks or raw private strings are returned, verify skip explanations are stored and compare with `initial` and `independent`. Cover skipped, duplicated and contradictory decisions, a changed original, incomplete passages and an attempted history lookup. Distinguish stand-ins from independently written readings.
2. Export a blinded work panel to an empty private folder. Check isolation of the two groups, no treatment or key, return two vote maps in order, try conflict and swapped files. Exercise the full retained product path including `--regrade` with `--observations` and independent adverse readings. Reject altered jobs, receipts, stops, costs and foreign locks. Confirm original harm and unknowns remain visible and no generations are requested.
3. Check the single-factor protocol and a real multi-factor workflow design using synthetic effective events. Omit one factor, supply a contradictory event, alter usage and try unsupported changes. No partial trace may certify the bundle and no whole-bundle result may be attributed to one part. Check preservation of system instructions and permissions.
4. Where applicable repeat first-order failures that intersect these files in the latest tree. Reuse earlier unaffected evidence as such. Name missing, blocked, failed and passed evidence separately. No core edits or further assignment. 

Return a concise `RESULT.md` with ID, tested commits, scope, status, checks, failures, omissions and cost. Include sanitized counts, versions, exits, test names, concrete behavioral evidence and limits in `artifacts/delta.json` and optional short reproduction notes in `artifacts/findings.md`. Keep each attachment within 256 KiB, report within 32 KiB. Exclude raw data, paths, prompts, accounts, transcripts, secrets and private outputs. Update the private checkpoint and return through the installed Work Orders helper.
