# Bench 0.1 preview

[Use Brief](using-brief.md) · [Technique library](https://freedom-qx.github.io/briefbench/#library) · [中文技巧库](https://freedom-qx.github.io/briefbench/?lang=zh#library) · [Methods](METHODOLOGY.md)

Attach an article to `$brief --bench` or `/brief --bench`. Brief lists techniques with their source passages, conditions and exceptions. Pick any numbers directly. Evaluation is optional. If you compare other picks first, the report uses the same numbers and asks which ones to add to Brief. [See the full example](using-brief.md#pick-now-or-compare-first)

For a comparison, Bench asks a practical question. Would this technique help on a task like yours, compared with what an assistant already does? Check a useful example and a nearby exception. Keep your own preference whenever you choose. A personal yes never counts as public evidence.

The preview has its own product label. The Python CLI keeps its existing package version in [pyproject.toml](../pyproject.toml). [Brief 1.0](../skills/brief/SKILL.md) is distributed separately.

## Read a result

1. **Source.** Find the specific action in its original context. A researcher’s proposed benefit can be worth checking even when the author never mentioned it.
2. **Comparison.** Look for a matched task, credible ordinary approach and the same facts and permissions. Check whether the extra instruction actually ran. A perfect ordinary score can leave no room to tell.
3. **Trade-off.** Consider correct deliveries, quality among usable answers, cost, harm and the limits of the task. Improved formatting alone cannot establish fewer real mistakes.
4. **Decision.** Try a low-risk move on relevant work, skip it when a boundary is clear, or leave the question open. A claim about the *increment over Brief* needs a separate comparison with the current skill.

The [January source review](../bench/2027-01-01-techniques.md) lists 347 candidates across 60 source groups. Twenty had paired comparisons and two had baseline checks only. The other 325 have no separate test in this round.

The [9 December snapshot](../bench/campaign.md) has 57 source entries and 3 maintainer proposals across 58 comparison records. The [December update](../bench/2026-12-18-findings.md) brings the public index to 122 entries. Sources, comparison records and independent trials are different counts. The library preserves the date and version behind each observation. No entry establishes an improvement for Brief 1.0.

### Examples of the limits

- [Questions first](../claims/results/questions-first.md#round-1-worse) tested a section of Brief 0.2.0 on 121 generated pairs. Passes on incomplete requests rose from 0/52 to 40/52 with access to additional answers. On complete requests they fell from 69/69 to 58/69. Median elapsed time rose 128% and token use rose 56%. The verdict was worse. The [next round](../claims/plans/questions-first-2.md) still needs human review.
- [N16](https://freedom-qx.github.io/briefbench/#results-n16) improved delivery of the command and output on a small coding screen. Both groups repaired all four cases. Time saved reviewing the work remains unknown.
- A comparison that changes both wording and image resolution measures their joint effect. A scripted reply to any nonempty question cannot establish good question selection. A completed collection can still have zero comparable target answers. [Report details](acceptance.md)

## Look up a technique without running models

From a source checkout, use [uv](https://docs.astral.sh/uv/) and standard CPython 3.15.

```sh
uv sync --locked --python 3.15
uv run --locked briefbench test --guide
uv run --locked briefbench test R07
uv run --locked briefbench test Q09
uv run --locked briefbench bench preview --daily --json
```

These commands make no model calls. The backend may record a due [maintenance review](maintenance.md) under `~/.briefbench/maintenance/` or the configured private home. Looking up a technique leaves your personal choices unchanged.

For the [offline page](paired-screen.md#browse-the-public-evidence), choose a new file outside the checkout.

```sh
uv run --locked briefbench bench campaign --offline ../BriefBench.html
```

Open the HTML locally. Its historical evidence is separate from the current checkout’s no-call plan. A private comparison or draft should stay on your machine. A fresh benchmark needs a separate plan, permission and budget.

## The bench

Run `uv run --locked briefbench bench` for the [default bank of twelve tasks](shared-bank.md#compact-tasks). Browsing the six groups makes no model calls. A comparison uses just the selected work. Read [correctness, quality and use](shared-bank.md#read-all-three-layers) separately.

| Goal | Start here |
| --- | --- |
| Look up a public suggestion | [Public evidence](../bench/public-evidence.json) · [Detailed log](../bench/campaign.md) · [Claim cards](../claims/README.md) |
| Consider an article or named technique | [Read the source](research-agent.md) · [Technique selection](technique-selection.md#read-the-source-before-selecting-tasks) |
| Test a personal prompt or candidate | [Personal comparisons](paired-screen.md) · [Experiment protocol](experiment-protocol.md) |
| Compare a single instruction on matched work | [Shared deliveries](shared-bank.md) · `uv run briefbench bench shared catalog --technique R08` |
| Inspect how cases are selected | [Shared bank](bench.md#article-coverage-before-running-controls) · [When both answers pass](technique-selection.md#quality-workflow) |
| Understand what can be concluded | [Methods](METHODOLOGY.md) · [Acceptance](skill-acceptance.md) · [Evidence records](evidence-records.md) |
| Contribute | [Development guide](../CONTRIBUTING.md) · [Design](design.md) · [Queue](../BACKLOG.md#resume-here) |

The only frontend is Brief. The optional `briefbench` command owns experiments and comparisons. To test a private editing skill, preview `uv run --locked briefbench init example --b skill:./path/to/skill --preview`. Inspect the comparator, criterion, settings and limits before considering a run. Keep inputs, outputs and ledgers outside Git. The bench uses subscription-backed agent CLIs only. No paid key or extra-usage fallback.

## Historical packages

[Brief 0.2.1](../variants/reference-0.2.1/brief/SKILL.md) is the fixed prompt-only baseline for the legacy `--copy-brief` experiment. The [0.2.2 candidate](skill-acceptance.md#daily-candidate-022-17-december-2026) failed a necessary-input case. Keep those measurements with their original packages.

### Try the portable candidate in a separate profile

The [portable 0.3.0-rc.2](../variants/portable/brief/SKILL.md) protocol is retained for reproduction. It used explicit private selection. Build that exact candidate separately when reproducing the [portable checks](skill-acceptance.md#portable-candidate).

```sh
uv run --locked python scripts/package_skill.py --skill variants/portable/brief
uv run --locked python scripts/package_skill.py --skill variants/portable/brief --standard
```

For the full earlier setup and research notes see the [prior project guide](https://github.com/Freedom-QX/briefbench/blob/c9cd95714ed3ab6d685a2d2db297afc206156392/README.md). The [current install guide](using-brief.md) covers everyday use.
