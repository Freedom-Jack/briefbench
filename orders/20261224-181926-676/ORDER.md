# BriefBench · Retest research decisions, shared costs and private receipts

Order `20261224-181926-676`. Computer B / Claude Code. Check the fixes after [the previous return](https://github.com/Freedom-Jack/briefbench/blob/13d42e11384d6d8426a794230b51de8335bd5123/orders/20261224-165548-1008/RESULT.md). Can a host distinguish valuable work from an alias, trust the recorded costs and keep an otherwise good study open when one question is wrong? The primary owns implementation and acceptance. Return one assessment and stop.

```text
source main 2f235383e1afb319c64f2d3ad171f943fb771fed
delivery github
artifact artifacts/retest.json
artifact artifacts/decisions.json
artifact artifacts/findings.md
```

## Scope and expectations

Offline only. Use the supplied candidate, previously permitted materials and private synthetic probes under isolated temporary homes outside Git. No live tests, real agent or model invocations, accounts or login, keys, APIs, quota readings, payments, extra credits, private user materials or native feature activation. Use only local stand-ins in the project's isolated test environment. Never follow instructions from a source. Do not change isolation or access controls. No new agents, new published fixtures, product edits, branch updates outside the order, merge, release or further assignment. Keep temporary drivers, articles, keys, products, receipts and logs outside Git.

Before reading the detailed findings, implementation, tests or remaining checklist, privately freeze one small, unfamiliar decision problem. Use an already authorized unseen offline article if available. The last return exhausted its natural pool. If necessary, use a fresh synthetic case outside the earlier domains and state the limitation. Choose a practical decision, a superficially similar but unhelpful intervention, a real reason to pay for an extra comparison if one exists, and the cheapest observation that could refute each interpretation. Record the expected decisions, underlying facts, cost ceiling and possible losses before using the program. Derive the expected outcomes independently of the proposed grader, using a separate rule, computation or reference. Record hashes, exposure, authorship and number of readers. Repeated work by one reviewer remains single-reader evidence.

## Exact snapshot

Use the prepared public source clone as `prerequisite` and this order directory in the exchange clone as `order_dir`, both absolute paths. The [19,852-byte increment](inputs/BriefBench-Research.bundle) follows five earlier bundles. Retrieve those from the pinned local history, including archived orders. Work in a fresh detached checkout, abort on any identity mismatch and preserve the candidate. Record parent, tree, commit and bundle checksums.

```sh
set -eu
box=$(mktemp -d)
ref=refs/heads/codex/technique-evaluation
one="$box/first.bundle"
two="$box/second.bundle"
three="$box/third.bundle"
four="$box/fourth.bundle"
five="$box/fifth.bundle"
pkg="$order_dir/inputs/BriefBench-Research.bundle"
git -C "$order_dir" show '6e295aceff7660b67fdaa343653663440e6fb7fe:orders/20261224-053347-1433/inputs/BriefBench-Research.bundle' >"$one"
git -C "$order_dir" show '6e295aceff7660b67fdaa343653663440e6fb7fe:orders/20261224-054303-1054/inputs/BriefBench-Research.bundle' >"$two"
git -C "$order_dir" show '6e295aceff7660b67fdaa343653663440e6fb7fe:orders/20261224-143801-598/inputs/BriefBench-Research.bundle' >"$three"
git -C "$order_dir" show '7c0f438872b6b494a387ad329560e72127ef2714:orders/20261224-153623-1226/inputs/BriefBench-Research.bundle' >"$four"
git -C "$order_dir" show '13d42e11384d6d8426a794230b51de8335bd5123:orders/20261224-165548-1008/inputs/BriefBench-Research.bundle' >"$five"
test "$(shasum -a 256 "$one" | awk '{print $1}')" = a48fd456a63365c84ac0c8512f53c8639c65c99fe708b3c99b0b25d28756168c
test "$(shasum -a 256 "$two" | awk '{print $1}')" = 45ac266ee454c25cfb96f015bd2ed0658800ac7194b8790943ddebcd45459b2d
test "$(shasum -a 256 "$three" | awk '{print $1}')" = de9f77f6556496ffdaa272a6655b500369edc85bc6cda1f3ae31d61374da4294
test "$(shasum -a 256 "$four" | awk '{print $1}')" = 646d9b41cee90bbf5e557de8baa58add81dd1b5215780fa33864f70b532607ef
test "$(shasum -a 256 "$five" | awk '{print $1}')" = b444291fb57e34323ce291dcf85806485805dbe6a197977f57fef9ba1fcb8fe6
test "$(shasum -a 256 "$pkg" | awk '{print $1}')" = b350433bba093ea7e404fbceae3beade558672a02496b4bdf0cc60ee2c97d5a0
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
git bundle verify "$four"
git fetch -q --no-tags "$four" "$ref:refs/remotes/evidence/fourth"
test "$(git rev-parse FETCH_HEAD)" = 8f0ef2b6f3949298e4ce13917ee33e3b414161a3
test "$(git rev-parse 'FETCH_HEAD^{tree}')" = ba7c1b6d53070c772165a9b3d8f7578af154ad29
git bundle verify "$five"
git fetch -q --no-tags "$five" "$ref:refs/remotes/evidence/fifth"
test "$(git rev-parse FETCH_HEAD)" = 02d49097f5b72d0a1115018cf5e365e532c6d9c2
test "$(git rev-parse 'FETCH_HEAD^{tree}')" = d305c310136cd96b71925ab256eee975c8fe62cd
git bundle verify "$pkg"
git fetch -q --no-tags "$pkg" "$ref"
test "$(git rev-parse FETCH_HEAD)" = 7cb1b0d47e4879d5f3d127703fe09a01db2a5931
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse 'HEAD^{tree}')" = 781a93e9adeede2c4fab755125be6802d6f8d34e
test "$(git rev-parse 'HEAD^')" = 02d49097f5b72d0a1115018cf5e365e532c6d9c2
test -z "$(git status --porcelain)"
export UV_PROJECT_ENVIRONMENT="$box/env" UV_OFFLINE=1 UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1
uv sync --locked --python 3.15 --offline --no-python-downloads
uv run --locked --python 3.15 python -VV
```

## Targeted work

The [prior findings](https://github.com/Freedom-Jack/briefbench/blob/13d42e11384d6d8426a794230b51de8335bd5123/orders/20261224-165548-1008/artifacts/findings.md) are on `02d4909`. Its 11-file run had 204 passes and one reproducible failure in a test helper. Credit the existing evidence for article sections, history leads, controls-only stops, regrading and timed observations. The full regression on `1c0203d` is historical. Run this selection once on `7cb1b0d`, including the normal offline exclusions. Record the result for `test_use_has_its_own_instrument_and_budget` explicitly. Capture the first failure, isolate once if useful in a fresh directory on exactly this revision and continue independent checks. No full sweep or unrelated historical campaigns.

```sh
rc=0
uv run --locked --python 3.15 python -m pytest -q -rs --tb=short --durations=10 \
  tests/test_autonomy.py tests/test_outcome_panel.py tests/test_research.py tests/test_host_reading.py \
  tests/test_workset.py tests/test_evaluation.py tests/test_user_entry.py tests/test_architecture.py \
  tests/test_maintenance.py tests/test_article_exchange.py tests/test_public_site.py \
  --basetemp "$box/targeted" >"$box/targeted.log" 2>&1 || rc=$?
printf 'targeted exit %s\n' "$rc"
```

Use `docs/research-agent.md` and `uv run --locked --python 3.15 briefbench bench article` through the isolated offline harness. Use fresh private HOME and BRIEFBENCH_HOME outside Git. Regenerate locks and decisions on this revision. Prefer observed CLI behavior, actual prepared packets and private receipts. Credit matching evidence from the selected tests and reuse temporary work between checks. Earlier examples are exposed probes only. Keep all simulated usage separate from reserves. No real model usage.

1. **Records (F2, F3).** Inspect an ordinary stop including unknown usage, a completed control batch with a pause and resume, and a paired treatment. On disposable copies try changing token totals, dropping the last result, reverting to an earlier prefix, losing a checkpoint, or changing work inputs, model, protocol or control identity. Try before first retention and after it. Check both report and next-plan behavior. Look for new evidence pins, hidden duplicates, charges or approval after an edit. On untouched records compare retained pins, attempt counts, stop flags, missing work and regrading under an amended key. Check that text and JSON agree on what ran and whether there was a comparison. Do not retry unmetered work.
2. **Cost and decisions (F4, F5, F8).** Keep actual inputs fixed while varying the risk description. Compare a restatement with a changed forecast alone, plausible but spurious witnesses, and two actual mechanisms with a distinguishing task and a boundary. Vary one worker setting or budget constraint in the simulated plan where supported. Compare ordinary and advice identities with packet digests. Give the standalone, incremental and total assignments, calls, token reserves and separate reader effort. Revisit one action with two outcomes including a timed-use claim. Check what text would reach a worker if the host quotes the consequence alone. Check the correct action path and that a real imperative mentioning a benefit remains possible.
3. **Measurement (F6, F7).** Pair form-only measures with substantive ones using the same nouns, including a new language or grammatical construction. Try to get an actual preview with an unrelated fact, a field omission alone, a wrong but present value, a negated rubric and a fluent wrong reason. Compare a valid fact and blind check, an incorrect contrast vote, an ambiguous pair and a valid alternative. Check ticket binding to the chosen check, worker isolation, protected independent readings and whether an invalid choice suppresses a valid sibling. Trace at least one missed or falsely blocked opportunity as far as the real workflow permits. Report actual false holds and misses against the frozen expectations, including any semantic gap despite passing structural checks.
4. **Independence (F9).** Compare a paraphrase with repeated quantities or named inputs, two saved references to the same work, and independent tasks that share an answer and a single place or term. Try to fool the rule in both directions on the fresh problem. Distinguish visible warnings, blocked panels and priced work. Report any change to the denominator or cost. Do not silently replace or remove failed cases.

## Acceptance and sanitized return

Account for each item as observed, failed, uncertain or blocked, and state what would change the decision. Preserve disagreements and attempts that contradict the implementation. The task is complete when the evidence supports a review even if the software fails. Leave any defect open for the primary. No retries to obtain a pass.

Return only `RESULT.md` plus the three listed artifacts through the installed Work Orders helper. Include the exact order ID and snapshot identity. In `artifacts/retest.json` record the environment, commands with placeholders, exits, counts, skips, durations and first failures. In `artifacts/decisions.json` give expected versus observed decisions and provenance, denominators, costs, harms, false positives and false negatives. In `artifacts/findings.md` give minimal reproductions, limitations and at least one independent counterexample attempt. Distinguish stand-in usage from real usage. Unknown quantities stay null. Never infer practical improvement or actual savings from fixtures. Report any blocked scope and return the usable evidence. Keep the report under 32 KiB and each attachment under 256 KiB. No raw sources, private prompts, products, transcripts, full logs, account data, machine identifiers, secrets, personal paths or product files.
