# BriefBench | Final focused evidence for the single repair

Order `20261224-232811-1041` for Computer B, Mac / Claude Code. Deliver once. This is the last permitted verification in this round.

```text
source codex/technique-evaluation 4a81cedbaf4784b1f34e641c9a399d102e8fb732
delivery github
artifact artifacts/focused.json
```

## Decision and limits

Use the isolated source at tree `1902fdcb1294dd32679e6bc13ead5a32e391c79e`. Preserve the [previous outcome](https://github.com/Freedom-Jack/briefbench/blob/d0241ad6a036606cf9d3c6165ca797cbbd54c35c/orders/20261224-223104-552/RESULT.md) including the failed regression. The one full run and both article batches are exhausted. Only the nine named checks below remain. No full regression, discovery runs, additional probes, manual trials, reading or reprocessing articles, fixes, repeated runs, new studies or additional orders.

We need evidence on the previously failed grading and cost path, distinguishing mere presence from actual correctness, a bounded review of omitted actions, and the control packets, response contract, guards and receipt compatibility affected by the worker setup. The primary reviews product conclusions separately. A passing subset cannot establish better research quality, savings or a clean full suite.

Use this existing session only, an isolated clean checkout and fresh writable temporary area outside Git. Check the pinned revision and tree, standard CPython 3.15 and offline cache. Never touch the real data home or real credentials. No real agent CLI, delegated work, account or quota query, network in tests, new model calls, fees, personal data, changes to code or daily skill, merge, release or other external writes. Only the existing exchange may read source and return the sanitized report. The repository's fake workers inside the named tests are permitted. No alternate test commands.

## One focused invocation on B

```sh
export UV_OFFLINE=1 UV_PYTHON_DOWNLOADS=never
box="$(mktemp -d)" || exit 1
uv sync --locked --python 3.15 --offline --no-python-downloads || exit 1
uv run --locked --python 3.15 python -m pytest -vv -rs --tb=short -m "not live" --basetemp "$box/pytest" \
  tests/test_outcome_panel.py::test_private_results_are_recomputed_and_costed_even_on_unknowns \
  tests/test_research_decisions.py::test_one_second_look_keeps_an_unexamined_method_and_bulk_omissions_visible \
  tests/test_research_decisions.py::test_preparation_offers_a_private_open_response_without_changing_or_approving_the_comparison \
  tests/test_autonomy.py::test_large_sources_keep_every_decision_without_repeating_history_and_fingerprints \
  tests/test_autonomy.py::test_check_the_goal_when_prose_mentions_an_output_without_rewarding_its_presence \
  tests/test_autonomy.py::test_blind_comparison_needs_a_criterion_and_a_working_contrast \
  tests/test_outcome_panel.py::test_real_planner_repairs_then_uses_only_private_receipts \
  tests/test_research_decisions.py::test_ordinary_controls_saturate_only_the_named_measure \
  tests/test_research_decisions.py::test_saved_work_can_suggest_a_method_before_any_cases_and_a_recheck_after_repair
```

Run this sequence at most once. A missing prerequisite, error, partial run, failure or skip is a final result. Preserve it and submit, with no retries. Return a short `RESULT.md` plus `artifacts/focused.json` listing commit, tree, OS family, Python, invocation count, exact node IDs and individual statuses, totals, exit code, elapsed time, any unexecuted checks and why. Keep minimal sanitized failure evidence (repository file, line, assertion or exception class and affected decision). No logs, local paths, environment dumps, secrets, original text, private data, model inputs, answers or executable attachments. Distinguish no real study from host effort. Keep RESULT within 32 KiB and artifact within 256 KiB. Return via Work Orders and stop.
