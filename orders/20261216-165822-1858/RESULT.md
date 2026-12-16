# RESULT · 20261216-165822-1858

BriefBench · verify two successive daily Brief approvals and question attribution.

## Pins and origin

- **Source** `47b7ca0a682567e52fd48f3752bc4ad032f4ba42`. **Baseline** `06c35131d4f627ab778e72e6427522bee3560b29`.
- Both pins matched in clean run checkouts with 0 status entries. The baseline is an ancestor of the source: 3 commits, 18 files.
- All work used a disposable clone of the source with no remote. It stayed clean (`git status --porcelain --ignored`: 0 entries).
- **Import origin:**
  - The suite's import step printed modules from the disposable copy's `src` folder.
  - The value comparison imported each pin from its own `src` folder.
  - The wheel check imported from an unpacked wheel with an isolated interpreter, outside any source tree.

## Environment

- macOS 26, arm64. Probes ran under Python 3.11.17; the suites ran under 3.11.17 and 3.14.8.
- uv 0.13.16, with the locked environment synced offline from the existing cache.
- Every run had its own temporary HOME, data folder and agent configuration. Agents were stand-ins on PATH: the repository's `tests/fake_agent.py`, plus one private probe copy that can ask two questions in a turn.
- Real CLI, model, account and network calls: **0**. Nothing was installed or published.

## Offline commands (placeholders)

```
env -i HOME=<tmp-home> BRIEFBENCH_HOME=<tmp-data> PATH=<stand-ins>:/usr/bin:/bin PYTHONPATH=<copy>/src \
  python -B -m pytest -p no:cacheprovider -p conftest --rootdir <copy> -c pyproject.toml <probe-file>
python -B <runner> init daily-study --from-screen <POOL> --daily --preview          # and without --daily
python -B <runner> init <NAME> --from-screen <POOL> --tasks <TASKS> --seed-source "<SEED>" --plan-commit <C> \
  --strata gap,full --scoring check --rule fixed:41 --net-min 0 --worker <stand-in> --rewriter <stand-in> \
  --judge none --cap 50 -y --stage test|replication [--replicates <FIRST>] --daily
python -B <runner> score <REPLICA> --stage-brief --json
python -B <runner> score <REPLICA> --adopt-brief <EVIDENCE> --json   < answer
python -B <runner> init probe --a original --b brief|skill:<FOLDER> --preview
python -B <runner> ab --experiment <NAME> --task <TASK>
bench --bench bench/feature-decisions-1.json make
bench --bench bench/feature-decisions-1.json interactive --case @panel --plan|--yes [--copy-brief] \
  [--variant skill:variants/conditional-clarification] [--reviewed-miss <ID>]... [--pool <NAME>]
UV_OFFLINE=1 uv build --wheel --sdist --out-dir <tmp-dist>              # in a separate copy
uv sync --locked --offline --python 3.11|3.14 && uv run --locked --offline --no-sync pytest -p no:cacheprovider -rs
```

`<runner>` is a three-line script that calls `briefbench.cli.run` in a new process.

## Totals

`artifacts/verification.csv` has 146 rows: 141 pass, 3 fail, 1 blocked, 1 skipped.

| Group | Rows | Pass | Fail | Blocked | Skipped |
|---|---|---|---|---|---|
| A | 47 | 45 | 2 | 0 | 0 |
| B | 44 | 44 | 0 | 0 | 0 |
| C | 40 | 38 | 1 | 0 | 1 |
| D | 15 | 14 | 0 | 1 | 0 |

- **Counted once:** four rows repeat assertions of the maintainer's daily test through fresh CLI processes. The six-task panel rows extend one-task suite tests. The full suite itself counts as one row per interpreter.
- **Fail:** R1, R2 and R3.
- **Blocked:** the first 3.11 suite run. It is superseded by the isolated rerun, which passed.
- **Skipped:** the requester-session form through the panel runner, which isn't reachable there.

## Decisions

- **A · trace, increments and recovery: pass with two failures.**
  - The incremental daily branch works end to end from the no-call preview, for a wording pool and a clarification pool. So does the ordinary growth branch.
  - Across two successive increments, each candidate is built on the last approved bytes, and the next study compares exactly that base with it. The default `brief` selects the approved bytes in a fresh process, and an explicit skill path keeps its own bytes.
  - These all hold: refusals, repeat approval, competing candidates, stale studies, preserved edits, restore, return to the initial version, and the documented host link. Reports stay usable after a later activation.
  - **R1 (fail):** a stray `.DS_Store` file in the private folder disables the default treatment. New pools then silently lose the daily pair.
  - **R2 (fail):** when the installed copy differs from the checkout, the first daily comparison's baseline is not the treatment the default was selecting.
- **B · one-factor negatives: pass, 44 of 44.**
  - No variation produced an approval, an overwrite, a public status change, private wording outside the private `SKILL.md` copies, or a stand-in launch after a preflight refusal. Each row says whether it is a CLI, function or static check.
- **C · question accounting: pass with one usability failure.**
  - Brief preparation and worker follow-ups are counted separately under one common cap. This holds across single, multi-question, skipped and over-cap turns. Legacy rows report without the split.
  - Blocked requests start no work. Matching ordinary controls are reused within a pool. The released-copy check refuses an edited interface before any work. The no-call table matches the documentation.
  - **R3 (fail):** a pool whose ordinary controls were made by the baseline can't even be planned. The plan reports a generic error without the cold estimate.
- **D · packaging and frozen values: pass.**
  - The request resource is in the wheel and the sdist, and it reads correctly from an unpacked wheel outside the source tree.
  - All 15 request, answer and session-schema values are identical to the baseline. So are the template, answer and judge fingerprints and the render label.
  - Only the interactive protocol fingerprint changed: three source files plus the new resource. That change causes R3.
  - The maintenance snapshot now watches the resource.
  - Full offline suite: 1044 passed, 2 skipped, 10 deselected on Python 3.11.17 and on 3.14.8. The first 3.11 run was blocked: a concurrent probe of this order wrote a maintenance record into the folder the suite guards. The isolated rerun passed, and the copy stayed clean.

## Unresolved

- R1, R2 and R3, with reproducers in `artifacts/observations.md`.
- Whether R2 is intended. The documentation treats "the shipped installation" as the initial version.
- Minor results M1 to M6, recorded as pass.

## Scope limits

- All pools and trial rows were synthetic and constructed. Approval, staging, selection and previews ran through fresh CLI processes; two `ab` trials used stand-in agents. Nothing here is authenticated evidence, and nothing makes an efficacy claim.
- The probes ran under Python 3.11 only. Not checked: Windows, host-native invocation of the portable folder, concurrent approvals, and a protected-path edit on the panel, whose tasks declare no protected paths.
- No code patch, installation, model authorization or promotion.
