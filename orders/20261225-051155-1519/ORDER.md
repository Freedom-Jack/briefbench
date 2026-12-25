# BriefBench | Filtering decision and privacy paths, final targeted check

Order `20261225-051155-1519` for Claude Code on Mac. The primary owns review and the product verdict. The earlier candidate `476fb6749c6bbd202a41ca6778e3d3d56f1910ac` already received its only full regression and both batches of natural articles. Do not repeat any of that work. This is the single targeted check after the one allowed repair.

```text
source codex/technique-evaluation 6c7fd1bb71474457703bc8a3df820721444c78a1
delivery github
```

Use only the prepared snapshot of this commit, tree `9ed47ecce1f2f4db90fa494736ff409520919d8e`. In the existing host session determine whether the changed Filtering paths distinguish unresolved constraints from low value, expose missed context without inventing choices, return an unchanged check with a finding to a decision, and keep private details out of public output. Assess contrary evidence. Engineering scope only. No behavioral score, new articles or revision comparison.

## One bounded attempt

Use the cached standard CPython 3.15, a fresh private temporary directory outside Git and the data home, and offline dependencies. Keep a launch marker outside Git so an interruption cannot cause a second attempt. The only authorized test invocation is the selection below. Stop at the first attempt even on setup failure, interruption or red tests. Do not repeat, collect separately, expand the selection, run other checks or repair anything. The host may inspect the relevant code read-only to explain a failure or an important limitation.

```sh
export UV_OFFLINE=1 UV_PYTHON_DOWNLOADS=never
box="$(mktemp -d)" || exit 1
uv sync --locked --python 3.15 --offline --no-python-downloads || exit 1
uv run --locked --python 3.15 python -m pytest -v -rs --tb=short -m "not live" --basetemp "$box/pytest" tests/test_filtering.py tests/test_filter_review.py tests/test_research_decisions.py::test_one_second_look_keeps_an_unexamined_method_and_bulk_omissions_visible
```

No live activity, fresh agent or model calls, commands embedded in source material, user data, external sources, account access, real experiments, keys, charges, delegated work, installation changes, product edits, extra orders, merging or release. The normal Work Orders transport is the only authorized outside access. Do not review the original research materials. Stop if the source does not match or isolation is unavailable. Keep all working output private.

## Return

Submit **only** a sanitized `RESULT.md` through Work Orders, including for a blocked attempt. Include commit and tree, tools and versions, actual command with temporary path replaced, invocation count, duration, exit and counts by file. Identify the observed outcomes of the five new test functions by name. Distinguish assertions exercised from untested assumptions. If anything failed, report the minimal location, cause if known and decision impact. State any unexpected use, limitation or contrary evidence. No raw logs, private paths, test inputs, article text, model outputs, prompts, personal data or credentials. No other files. Submit once and stop.
