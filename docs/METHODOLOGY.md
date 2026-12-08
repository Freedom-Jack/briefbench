# BriefBench Methodology

BriefBench is a lightweight, subscription-only, single-maintainer prompt skill (`brief`) and benchmark (`briefbench`). It is **not** a large-scale academic leaderboard. Running hundreds of model calls per prompting tip is unaffordable on consumer Claude and ChatGPT plans, yet informal anecdotes cannot justify shipping changes to a daily-use skill.

To stay cheap without lowering its bar for public claims, BriefBench separates fast triage from formal confirmation through a **Two-Tier Funnel**. *(A third, private route—`briefbench init` / `ab` with the default `two-step` rule—serves personal adoption decisions on your own repository tasks and is never used for public claims.)*

---

## 1. The Two-Tier Funnel

| Dimension | Tier 1 — Lightweight Development Screen | Tier 2 — Pre-registered Confirmation |
| --- | --- | --- |
| **Purpose** | Cheap triage: expose 100% control ceilings, obvious regressions/overhead, mechanism activation, and large directional signals | Formal public efficacy/harm evidence and skill-adoption gating |
| **When it runs** | First step for posted advice (`briefbench bench`), using shared plain-prompt controls | Optional; only when Tier 1 flags a large signal or before a public adoption claim (with explicit approval and token estimate) |
| **Typical size** | Small fixed screens (**N = 2–10 tasks**), activation/component probes, or offline replays | Fixed **N** planned from calibration noise & target gain (typically **50–200+ tasks per stratum**) |
| **Controls & design** | Two plain-prompt baseline runs per task cached and reused across comparisons; treatment runs once per task; default 10-task screen flags *Worth a full test* at ≥3 net source-kind gains and *It hurt* at ≥2 losses | Separate plain-prompt calibration (`--aa`) → `plan_trials.py` → dated plan + `drand` beacon seed → paired trials (1 run/arm, hidden check, OS confinement, no peeking) |
| **Inference & evidence stage** | `development_observation` (or `source_claim` if unrun). **Development data, never adoption evidence.** Cannot establish statistical significance or equivalence | Exact two-sided McNemar + Tango 95% CI per stratum, Berger IUT harm bound, exact order-statistic cost CIs, and **Held (2023) Two-Trials replication** (`≤ K / 1,600` expected false wins) |

**What actually ran publicly:** Across the **60 tracked entries from 15 source groups (14 external + maintainer proposals), covering 57 deduplicated comparisons** in [bench/public-evidence.json](../bench/public-evidence.json) and the [screening log](../bench/campaign.md):
- **31 comparisons** ran a treatment, probe, or replay (23 paired/settings/interview/information-supply/component screens, 2 activation probes, 1 single-arm defect probe, 2 offline/archived replays, 1 adviser replay, and 2 incomplete runs).
- **16 comparisons** stopped at controls-only or fixed-settings baselines (`baseline ceiling`)—avoiding wasted treatment tokens once the plain setup already passed.
- **10 comparisons** have no scored outcome for the advice (`source_claim × effect unknown`): human/long-horizon practices outside this bench, missing prerequisites, retired advice, or queued items.

**Tier 1 statistical caveat:** At N = 2–10, power for moderate effects is near zero. Even a clean sweep (such as 4/4 vs. 0/4) is a triage signal, not proof—especially when generated cases share one authored template with numeric variation or when an interview treatment receives requester facts unavailable to a one-shot plain prompt (which requires a `clarified` equal-information control to isolate rewriting).

---

## 2. Claim Boundaries & the `brief` Adoption Bar

Read each Tier 1 entry against its named tasks, host, model, settings and metric. The web page and the [screening log](../bench/campaign.md) use the same labels. Directions follow the arm the source advises, including when two sources recommend opposite sides of one comparison.

| Tier 1 reading | Audited outcome | How to use it |
| --- | --- | --- |
| **Signal +** | `observed gain` | The advised arm did better on the named measure. Check whether the same opportunity exists on your tasks. |
| **Signal − / Costly** | `observed loss` | The advised arm regressed on the measured task or added time or tokens at the same observed score. Read the metric to see which. |
| **Mixed** | `mixed observations` | Results moved in both directions across tasks or measures. Check the conditions before applying the advice. |
| **Flat (small-N)** | `measured tie`, `no clear difference` | No clear edge appeared on this metric. A small screen leaves equivalence open. |
| **Unclear (small-N)** | `uncertain direction` | Pass counts moved one way across a few repeated scenarios. Read the counts and look for fresh cases before inferring a direction. |
| **Limited probe** | `limited probe`, `component measured`, `activation verified` | A proxy, grading limitation or mechanism bounds the result. P01 measures automated routing overhead. F05 and F24 depend on an exact-label grader. F17 assumes verbatim copying. |
| **Baseline 100%** | `development_observation × baseline ceiling` | The ordinary or fixed-setting baseline passed the relevant checks. The proposed treatment was skipped and its effect is unknown. A representative failure can reopen the question, as it did for R02 and F22. [Follow-up](../bench/2026-12-02-follow-up.md) |
| **Incomplete** | `incomplete` | Read which outcomes were available when the comparison stopped. A timeout or missing usage receipt can leave the downstream effect open. |
| **Untested / Out of bench** | `source_claim × effect unknown` | No outcome comparison exists. The entry gives the reason, such as a human or long-horizon outcome, missing prerequisite, retired advice or queued proposal (I03). |

**Reading N.** The sample names the unit behind each count. O04 has 3 support scenarios × 2 repeats per arm. Its 3/6 and 5/6 are descriptive pass counts. The shared bank often uses two controls and one treatment per task, and a report can contain several scored decisions. An exact two-sided sign test requires discordant wins and losses from independent tasks with one matched observation per arm. None of the current aggregate screens documents such discordances. The log therefore reports descriptive counts. Each entry names its grader, including any blinded cross-vendor AI review used for development.

**Adoption.** “Not in `brief`” records an engineering decision about shipping the advice. Adoption requires a fit with the skill's job, replicated in-scope benefit within the harm bound, and acceptable fidelity and overhead. Workflow practices can still be valuable in their own setting. [Skill adoption criteria](design.md#the-skill-grows-from-empty)

Tier 2 uses the pre-registered verdicts **Better in one test**, **Better, replicated**, **Worse**, **No difference shown**, and **No room on these materials**. Round 1 tested the skill's own question section on 121 tasks and exposed a regression on complete requests. [Formal verdicts](experiment-protocol.md#10-verdicts-and-release-decisions) · [Round 1 report](https://github.com/Freedom-Jack/briefbench/blob/99b42a055851bf5f601c872e7626b76968b8dc18/claims/results/questions-first.md#round-1-worse)

---

## 3. Foundations & Citations

BriefBench's statistical and eval-engineering design draws on established methods, split cleanly across three layers:

- **Core CLI (`src/briefbench/`, zero runtime dependencies, pure Python stdlib):**
  - *Exact small-sample paired inference* ([stats.py](../src/briefbench/stats.py)): exact two-sided McNemar / sign test (McNemar 1947), exact Clopper–Pearson binomial CIs (1934), conservative union-bound net-preference CI, **Tango score CI** for paired pass-rate differences (Tango 1998; recommended by Fagerland, Lydersen & Laake 2014), and exact order-statistic median cost CIs—following Miller (2024) on paired evals and Bowyer, Aitchison & Ivanova (2025) on avoiding CLT approximations at small N.
  - *Decision & error discipline* ([score.py](../src/briefbench/score.py), [experiment.py](../src/briefbench/experiment.py)): stratified help-vs-harm gating under **Berger's intersection–union principle** (Berger 1982), optional futility-only halfway stopping (zero Type I inflation; post-stop intervals explicitly flagged descriptive), no-peeking enforcement until `N` trials complete, and hash-frozen treatments/templates.
  - *Isolation & hidden evaluation* ([presets.py](../src/briefbench/presets.py), [runner.py](../src/briefbench/runner.py), [judge.py](../src/briefbench/judge.py)): OS-level read confinement (`denyRead` + `failIfUnavailable` for Claude Code; named read-restricting TOML profiles with network disabled for Codex task roles), isolated per-arm clones/temp dirs, hidden goals and checks with protected-path restoration, `looked_outside` log scanning, API-key stripping and redaction, and an optional auxiliary cross-vendor Arena-Hard-Auto / MT-Bench both-orders judge that never decides trials.
- **Study & material scripts (`scripts/` and `scripts/materials/`):**
  - *Exact paired power planning* ([plan_trials.py](../scripts/plan_trials.py)): exact binomial power and Tango non-inferiority harm-bound sizing (matching Connor 1987 / Tango 1998) with an A/B disagreement (`q`) sensitivity table.
  - *Checker & generator validation*: blind human checker auditing ([audit_check.py](../scripts/audit_check.py), informed by SWE-bench Verified 2024 & Agentic Benchmark Checklist 2025) and offline **reference- and mutation-checked** synthetic coding/contract generators in `scripts/materials/` (verifying starter fails, reference passes, and broken mutations fail before tasks enter a bank).
  - *Dev-only packet reviews* ([packet_reviewer.py](../scripts/packet_reviewer.py)): metered, schema-validated, cross-vendor blinded AI assessments restricted strictly to Tier 1 development screens.
- **Procedural & repository-level controls (no network code in `src/briefbench/`):**
  - *Pre-registration & external randomness*: dated plans committed before tasks exist, seeded from a future **drand quicknet** randomness beacon round (Nosek et al. 2018; `init` freezes plan commit, seed source, and task-list SHA-256).
  - *Clinical-trial reporting hygiene*: **ICH E9(R1)** five-attribute estimands and **CONSORT 2025** trial-flow accounting in plans and result reports.
  - *Board-wide multiplicity*: **Held (2023) Two-Trials Rule** tracked across public tests ([claims/README.md](../claims/README.md)): marking "better" only after two independent pre-registered tests agree at two-sided α = 0.05 bounds expected false "better" marks at `≤ K / 1,600`.

Full derivations and bibliographies live in [docs/research/benchmark-methodology/report.md](research/benchmark-methodology/report.md) and [docs/experiment-protocol.md](experiment-protocol.md).

---

## 4. Known Limitations

- **Small synthetic task ceilings & template reuse:** Modern frontier models frequently ace small synthetic tasks (16 baseline ceilings in the public ledger, plus a 4/4 `A1` interactive ceiling on Opus 5.5 on 8 Dec 2026). Seeded numeric variations of one authored template are development cases, not independent real-world holdouts.
- **Hidden CLI model routing:** Consumer CLIs are black boxes. Claude Code reports a model ID per run while Codex leaves its reported model field null; silent provider routing or CLI prompt updates remain an unobservable limitation.
- **Tier 1 blinded AI packet reviewers:** [scripts/packet_reviewer.py](../scripts/packet_reviewer.py) enables bounded Tier 1 assessment of open-ended artifacts using a vendor independent of every worker and rewriter, but AI reviewers still carry documented position/verbosity/style biases (Zheng et al. 2023). They **never** decide Tier 2 confirmatory verdicts, replace human fidelity reviews, or clear release gates.
- **Human & long-horizon outcomes:** Personal learning, management time, ownership decisions, and multi-week project health cannot be measured by synthetic agent runs and are honestly left outside this bench.

---

## 5. Tier 2 Proof of Rigor: Round 1

[Round 1 (`claims/results/questions-first.md`)](https://github.com/Freedom-Jack/briefbench/blob/99b42a055851bf5f601c872e7626b76968b8dc18/claims/results/questions-first.md#round-1-worse) demonstrates Steps 1–6 of the formal Tier 2 protocol on consumer subscriptions—catching a real off-condition regression:

- **Pre-registered & calibrated:** Plan committed at [`fb23bc3`](https://github.com/Freedom-Jack/briefbench/blob/fb23bc35940e3474fdf72bef17f1eb6d8e323983/claims/plans/questions-first-1.md) (11 Nov 2026) after a 30-task plain-prompt calibration and a 20-report blind human checker audit (`audit_check.py`).
- **Planned & beacon-seeded:** `plan_trials.py` set **N = 121** (52 `gap` + 69 `no-gap` tasks on `missing-fact/1`), seeded one hour later from **drand quicknet round `33874640`**, and run paired on Claude Code 2.1.321 (`claude-opus-5-5`).
- **Stratified result (`Worse` / `harm_supported`):**
  - `gap` (incomplete requests): plain 0/52 (0%) vs. variant 40/52 (77%) — **+77 points** (Tango 95% CI +64 to +86, exact McNemar p < 0.0001).
  - `no-gap` (complete requests): plain 69/69 (100%) vs. variant 58/69 (84%) — **−16 points** (Tango 95% CI −26 to −9, 0 wins / 11 losses, exact McNemar **p = 0.0010**), failing the −10-point non-inferiority harm bound.
  - Median overhead: **+128% time** (95% CI +120% to +141%), **+56% tokens** (95% CI +49% to +64%), 34.9M tokens across 242 worker runs and 360 headless calls (plus one failed trial's rerun).
- **Honest scope caveats:** Round 1 tested `brief` 0.2.0's own question section rather than posted advice; the 40-brief human fidelity review was stopped early because synthetic stand-in answers broke the human requester role; and Step 7 (two-trials replication) remains unexercised because a `Worse` verdict publishes after one test (Round 2 ran on 14–15 Nov and awaits maintainer review of its final-answer table).
