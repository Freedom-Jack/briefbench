# Findings · briefbench-validation

Sanitized findings for work order `briefbench-validation`. Commits: pin `22b158eac879eee382766aa2a7d0930f7ecd967e` (`codex/briefbench-local-validation`), local fix `28a28c8676f11cfa74417f66a52cf19c0908b8c1`, local queue record `8e3b44e4289f175c1fa8c28ca497426bc1f36a74`. The two local commits are not pushed. Raw logs, private drafts and the full source review stay on the worker machine.

## 1. Offline regression

Environment: macOS 26 on Apple silicon, uv 0.13.15, git 2.54.0, uv-managed CPython 3.11.17 and 3.14.8. Clean environment: no inherited pytest options, no agent CLI on `PATH`, temporary home and data folders from `tests/conftest.py`, live tests deselected.

Commands, run separately in this order:

```sh
uv sync --locked --python 3.11 && uv run --locked pytest -m "not live"
uv run --locked --python 3.14 --isolated pytest -m "not live"
```

### First pass on the pin (13 December)

Both versions: exit 1, 1,007 passed, 3 failed, 3 skipped, 10 deselected (913 s and 906 s). The same three tests fail on both versions. The materials refactor in `a9f4116` caused all three:

1. `tests/test_article_materials.py::test_order_exports_grade_accepted_quantity_and_available_stock_independently`. `order_exports.py` and `desk_decisions.py` still import `git` from `report_contracts.py`, but the refactor moved that helper to `bank.py`. The generator exits 1. `desk_decisions.py` has the same import but no test.
2. `tests/test_check_briefs.py::test_the_tables_follow_the_generator`. The test reads `missing_fact.hashlib`, an import the refactor removed. Only the test is affected.
3. `tests/test_combined_journals.py::test_combined_journals_require_both_repairs_and_freeze_their_keys`. The copied checker `_integration_base.py` now loads a sibling JSON file and `bank.py`. `integration_public.validate` copied neither file, and `combined_journals.make` copied neither the JSON nor `bank.py`. Every probe from a key folder crashed, so every grade was False. As a result, newly generated integration-state/2 and combined-journals/1 tasks could not be graded.

### Confirmation in the prepared pinned copy (14 December)

The helper prepared a detached checkout at the pin. It reported no modifications, and the pin is still the branch tip. The three tests above fail there on both versions (3 failed each, about 10 s), with the same errors: the generator exits 1, `AttributeError` on `missing_fact.hashlib`, and "grades do not independently detect each repair". The full suites were not rerun, because the commit is the same one tested on 13 December.

### Routine fix `28a28c8` (separate working copy, not pushed)

- `scripts/materials/report_contracts.py`: restore `git(repo, *args)` as a two-line wrapper over `bank.git` that keeps the November fixture identity (stamp `2026-11-24T00:00:00Z`). The importers are unchanged.
- `scripts/materials/integration_public.py`: `validate` copies `_integration_base.json` together with `_integration_base.py`.
- `scripts/materials/combined_journals.py`: `make` also copies `_integration_base.json` and `bank.py` into the key folder.
- `tests/test_check_briefs.py`: import `hashlib` directly. The assertion is unchanged.

No assertion was weakened, no line cap was raised and `skills/brief/` was not touched. The code budget went from 20,576 to 20,579 lines (budget 20,625). Regenerated order-exports/1 tasks match the stored November tasks in every recorded field. Regenerated desk-decisions/1 tasks match on starter commit and prompt; their checker hashes differ because the refactor rewrote `desk_decisions.py`.

### Retest

The three tests pass on 3.11 (12 s) and 3.14 (5 s). Full suites after the fix: 3.11 exit 0 and 3.14 exit 0, 1,010 passed, 0 failed, 3 skipped, 10 deselected (843 s and 900 s). The skips did not change: two Windows-only share-mode tests and one Node mirror test (Node is not installed).

## 2. Fixture regeneration audit (no model calls)

Every frozen recipe with sets was regenerated into a scratch data folder and compared read-only with the stored tasks, with the fix applied.

- Identical in every field: order-exports/1.
- Hash-only differences (same starter commits, prompts, goals, protected files and metrics), as expected after the refactor: 12 sets (settings-1, settings-policy-1, article-3, cohort, contracts, desk-decisions, feed, bench-1, bench-2, bench-2-codex, bench-3, divisible-work).
- **Starter drift in project-regressions/1 (4 tasks).** Only `test_report.py` differs. Its case table is now written as lists instead of tuples, so `[([...], 0)]` became `[[[...], 0]]`. Cause: `project_regressions.py` loads its data with `bank.domain(..., mutable=True)`, which skips the tuple conversion, and `public_tests()` writes `{cases!r}` into the file. The tests behave the same, but new starters no longer match the November starters byte for byte. The likely fix is one line: render `[tuple(c) for c in cases]`. It was not applied, because it changes experiment identity. Minimal synthetic reproduction:

  ```sh
  python3 -c "import json; c=json.loads('[[[{\"kind\": \"unknown\", \"cents\": 4, \"settled\": true}], 0]]'); print(repr(c)); print(repr([tuple(x) for x in c]))"
  ```

  Expected (November text): `[([{'kind': 'unknown', 'cents': 4, 'settled': True}], 0)]`. Actual (current generator): `[[[{'kind': 'unknown', 'cents': 4, 'settled': True}], 0]]`.
- support-chat/1 (3 tasks): empty starter tree. The commit date is the generation time, so the hash was never reproducible. No action needed.
- 5 recipes need private pinned data and cannot be regenerated from a scratch folder, by design. 6 recipes have no comparable sets.

## 3. Host checks (zero model turns)

- Claude Code 2.1.332 and Codex CLI 0.177.4 are on `PATH`. Both versions were rechecked on 14 December and have not changed. The Claude Code `--help` output lists restricted mode and every flag the panel adapter passes, and the version is above the 2.1.248 floor.
- `bench receive`: inbox empty. `maintenance`: the sources review was completed on 13 December, and no review was due afterwards.
- A1 zero-call report: 8 items pending, 1,440,000 tokens cold, up to 41 role turns, pool ceiling 6,000,000, weekly and 5-hour use unknown. The report also says "claude-code version unverified".
- **A1 host acceptance is blocked.** `bench screen ordinary --worker claude-code --plan --account --limit 1` stops at "Preview only" (exit 3), so no plan ID and no pool exist. The owner has to make a login decision. The account details are kept local.
- The R07 Claude path needs Linux or WSL2 with bubblewrap and socat, so it stays preview-only on macOS.

## 4. Sources, duplicates and comparison designs

- All 14 public originals were reread. 60 queue entries plus 4 source observations were reconciled with `BACKLOG.md`, `bench/public-evidence.json`, `bench/campaign.md`, `claims/` and `claims/lifecycle.json` at the pin.
- **No rerun is justified now.** No comparison is open, and no further run is authorized.
- Routes after corrections: 30 need their own protocol, 21 are lookup-only (F24 counts here for its tested prompt forms, but its native project rule needs its own protocol), 8 are out of scope, 3 are blocked (R09, B02, I02) and 2 observations are not candidates.
- Route corrections (11): F21 changed from wording to workflow, and its fit to lookup-only. F23 changed from other to wording, and to lookup-only. F24's inline example and direct rule are wording and lookup-only, while its native project rule needs its own protocol. I02 is blocked, like B02. R01 changed from clarification to wording. F13's provenance changed from repeat to posted original (F01 stays canonical). R-OBS1 and R-OBS3 are contextual observations, not candidates.
- Ten dedup groups. Count the shared work once, and do not carry results between treatments: F01/F13, B01/F19/F09, H01/I01, D01/P01, B04/P01, F03/O04, F14/F21/F24, O04/O03/X01/L01, M01/H02/H03, R12/R13.
- 56 newly found passages: 42 new posted advice, 12 repeats and 2 observations. None can run now. Most need their own setting, command or workflow protocol. They are recorded locally in `8e3b44e` and not reproduced here.
- Record issues: an independent second review pass checked 77 claims. 51 were confirmed, 15 narrowed, 1 refuted (the replay description belongs to F15, not F17) and 10 could not be checked. 15 lifecycle gaps were found, among them stale `blob/c893ab2` links, missing H01/I01, F03/O04 and F21/F14 relations, and an R07 public-evidence row that still says the pressure instruction never ran. These are listed for review and not edited.
- Comparison designs: A1 plans A and B are designed (see the decision list in RESULT.md). Per-item designs for the 42 new items were not drafted. They depend on protocols that the primary has to decide.

## 5. Open for the primary (not fixed)

1. project-regressions/1 list-versus-tuple starter drift (section 2). This is probably a refactor regression: `bank.domain` promises tuple semantics, and only `mutable=True` skips them.
2. The `checker_dependencies_sha256` values for integration-state/2 and combined-journals/1 cover `_integration_base.py` only, not its JSON or `bank.py`. A digest hard-coded inside the checker still protects the JSON, but nothing protects `bank.py`.
3. The refactor changed the hashes of `missing_fact.py` and `desk_decisions.py`. Earlier missing-fact records can only be rechecked from an older checkout, and new tasks cannot reuse November controls by identity.
4. The full suite takes 14–15 min per Python version on this machine, and the CI job timeout is 15 min.
5. The build backend pin `uv_build>=0.12.23,<0.13.0` gives a warning under uv 0.13.x. The build still succeeds.
6. A separate Claude Code config folder for another login would need a broader worker read-deny rule (it covers only the default config folder). This isolation question has to be settled before that route is used.
