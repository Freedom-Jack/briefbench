# BriefBench Methodology

BriefBench tests **prompting techniques** on matched tasks using a
subscription. Its prompt editor, `brief`, is one reference. An article
or a prompt-related skill can supply a technique. Each result belongs
to the tested change and its conditions. The bench makes no general
ranking of skills.

To stay cheap without lowering its bar for public claims, BriefBench separates fast triage from formal confirmation through a **Two-Tier Funnel**. *(A third, private route—`briefbench init` / `ab` with the default `two-step` rule—serves personal adoption decisions on your own repository tasks and is never used for public claims.)*

---

## What to conclude from an article

Separate the published action, what was tested and the incremental contribution of Brief. For a single rewrite, preserve the task and available opportunities. Let the ordinary worker choose how to act. For runtime advice distinguish an appropriate suggestion, verified activation and the effect of acting on it. A combined intervention supports a combined conclusion only.

An endpoint must allow a compliant but harmful delivery to lose, a better alternative to win and an equivalent result in another optional format to tie. A required format remains an acceptance condition. Try a constant addition on already qualified work before pricing a private quality panel. A successful shortcut limits interpretation to compliance. An unsuccessful shortcut leaves the independent check open. Report the target denominator separately from guards, omissions, both failures, disagreement and unresolved use. A stored preference still needs evidence of normal invocation, exceptions, undo and reload.

Separate the effect of the published prompt change, its incremental effect
on the current Brief and the adoption decision. A control-only stop leaves
the treatment unmeasured. A measured tie concerns the frozen endpoint.
An intervention can produce a smaller benefit on a continuous scale,
with a cost or a risk elsewhere. Predeclare the primary change and harm
rule. Report exploratory replays with their original task count.

Start with an [independent host reading](research-agent.md).
Keep author evidence separate from reviewer hypotheses. The host
checks intent and consequences. Programmatic checks bind the reading
to the source and keep assignments, observations and costs consistent.
Challenge the proposed measure with an alternative success and a
surface-compliant failure. Separate readers can share blind spots.
Preserve disagreements and test decisions against observable facts,
unseen cases and subsequent tasks.

Test practical value before paying for coverage. Freeze a decision and an
observable consequence that could reverse it. Hold obligations and natural
opportunities to solve the task constant. A host can predeclare a
benefit missing from the original. Ground it in independent work and
look for the same problem from the failure side. Findings inspired by
observations remain exploratory until tested on fresh work. Report
why claims were dropped, retained or blocked separately from how
far the software could take them. A passing scheduler check is evidence
only of the particular path exercised. An unseen article study must
also verify what the host discovered, missed and chose to fund.

The [bounded selection design](technique-selection.md) gives a
low-cost way to check applicability. Review the condition and use
comparable information budgets. Freeze the eligible task metadata,
diagnostic slots, ordinary draw, checks, holdouts and order before
consulting outcomes or cache availability. Price that same draw after
locking it. An eligible task means the check can distinguish the
relevant mistake. A full score on an unrelated check leaves an open
question. Keep the default and historical rules for their own studies.

The [quality workflow](technique-selection.md#quality-workflow) implements
the [quality and coverage study](research/quality-coverage/report.md) as
an offline diagnostic. It separates the author's aim, a measured change,
practical advice, the increment over daily Brief and adoption. Compare
original units against two ordinary attempts even on a correctness tie.
Keep a broken requirement, a trade-off, a missing measurement and a
measured tie distinct. A cheaper mechanical edit can coexist with worse
independent changes. A page can avoid a named style and still be hard to
read. Blind follow-ups and independent preference ballots test different
questions. Constructed checks establish sensitivity to those examples.
The sealed audit on unseen sources and work measures generalization when
independent references are available. The rules below still apply.

### Reading the current index

The [20 December reconciliation](../bench/2026-12-18-findings.md#reconciliation-on-20-december)
covers 122 source and proposal IDs. These overlap the original 60 entries.
Use `briefbench test ID` for the latest scoped result and any earlier
snapshot. `bench preview --history "F03 N16 Q09"` returns later findings
separately from historical comparisons, usage groups and planning sources.
An earlier statement that a comparison had yet to run is dated. For example,
F03 later had a removal comparison, F08 had six test-first pairs and R07
had six pressure pairs. Keep those populations separate.

The dated practical filters (21 to consider, six to skip, 13 already
covered) count identifiers. Current [source review](technique-selection.md#read-the-source-before-selecting-tasks)
takes precedence when choosing new work. N16 changed evidence delivery
from 0/4 to 4/4 with all repairs passing in both arms. It leaves review
effort unmeasured. Q09's mechanical and blind directions disagree.
Treat the extra reporting as an obligation when requested. None of the 122
has a measured increment against 0.2.1 in this record.

A development signal on an article must have an eligible intervention
and a verified frozen candidate before the incremental comparison can be
planned. Check the primary outcome, losses and independence separately.
A missing candidate, a check with no room left and an effect of zero
answer different questions. A private preference cannot fill an evidence
gap or satisfy any public gate.

## 1. The Two-Tier Funnel

**Read the source and the intervention separately.** For navigation, a
17 December review of the 60 public source entries classified 18 as
prompt design, 17 as mixed and 25 as context. F02 changes the framing
of a task. F08 combines an instruction with verification work that needs
separate observation. B04 changes the model. These are editorial judgments
about the advice. They have no role in scoring or sample selection.
For results, use each record's actual comparison, including any grading
limits or missing treatment. Do not count a model change as a prompt gain.

The [paired-screen analysis](research/paired-screen.md) enumerates the
directional bias of the legacy repeat filter and the sensitivity of a smaller
development comparison. The historical rule below remains attached to its
own recipes. New paired work counts split controls as noise and compares
against the first ordinary execution chosen in advance.

| Dimension | Tier 1 — Lightweight Development Screen | Tier 2 — Pre-registered Confirmation |
| --- | --- | --- |
| **Purpose** | Cheap triage: expose 100% control ceilings, obvious regressions/overhead, mechanism activation, and large directional signals | Formal public efficacy/harm evidence and skill-adoption gating |
| **When it runs** | First step for posted advice (`briefbench bench`), using shared plain-prompt controls | Optional; only when Tier 1 flags a large signal or before a public adoption claim (with explicit approval and token estimate) |
| **Typical size** | Small fixed screens (**N = 2–10 tasks**), activation/component probes, or offline replays | Fixed **N** planned from calibration noise & target gain (typically **50–200+ tasks per stratum**) |
| **Controls & design** | Two plain-prompt baseline runs per task cached and reused across comparisons; treatment runs once per task; default 10-task screen flags *Worth a full test* at ≥3 net source-kind gains and *It hurt* at ≥2 losses | Separate plain-prompt calibration (`--aa`) → `plan_trials.py` → dated plan + `drand` beacon seed → paired trials (1 run/arm, hidden check, OS confinement, no peeking) |
| **Inference & evidence stage** | `development_observation` (or `source_claim` if unrun). **Development data, never adoption evidence.** Cannot establish statistical significance or equivalence | Exact two-sided McNemar + Tango 95% CI per stratum, Berger IUT harm bound, exact order-statistic cost CIs, and **Held (2023) Two-Trials replication** (`≤ K / 1,600` expected false wins) |

The **9 December snapshot** covers **60 entries from 15 source groups** (14 external groups and the maintainer proposals). F01/F13 and H01/I01 each share a record, giving **58 distinct comparison records**. Some records also reuse the same workers. [Public evidence](../bench/public-evidence.json) · [Screening log](../bench/campaign.md)

- **32 records** ran a treatment, probe or replay. These include 23 comparative screens, 3 activation probes, 1 single-arm defect probe, 2 offline replays, 1 adviser study using archived workers and 2 interrupted comparisons. D01 counts among the comparative screens because both fixed settings ran.
- **14 records** stopped at a baseline ceiling. Every named baseline check passed on the relevant cases and the treatment was skipped.
- **1 controls-only record** (F08) is incomplete. Only 1/6 original controls passed the whole-task grade. Both Claude feed suites also failed their full grade.
- **11 source claims** have no scored comparison. They include untested instruction deletion (F03), human or long-horizon outcomes, missing prerequisites, retired advice and queued work.

**Check it yourself, with zero model calls.** [Audit three bench tasks](../examples/bench-audit.md) regenerates a ceiling case, a signal case and two of Round 1's tasks from their seeds, shows what a worker is given and runs the hidden check. `uv run briefbench bench campaign` rebuilds the screening log from the public evidence file, and `uv run briefbench bench replay model-choice` recomputes a published comparison.

With only four independent matched tasks, even four wins in four discordant pairs give a two-sided exact sign-test p-value of 0.125. Many screens reuse templates, repeat a scenario or score several decisions per request. An interview can also gain access to facts withheld from a one-shot worker. Isolating the rewrite requires a `clarified` control with the same answers.

---

## 2. Claim Boundaries & the `brief` Adoption Bar

Read each Tier 1 entry against its named tasks and metric. The detail window gives the host, configured model, effort and run date for the reported observations, with roles distinguished when settings differ. Unrecorded values display as “Unrecorded”. The web page and the [screening log](../bench/campaign.md) use these labels.

| Tier 1 reading | Audited outcome | How to use it |
| --- | --- | --- |
| **Positive probe (small-N)** | `observed gain` | The advised arm did better on the named measure in this screen. B04 used fewer resources at the same observed pass rate. |
| **Negative / Costlier (small-N)** | `observed loss` | The advised arm scored worse or cost more at the same observed pass rate. B03 used more tokens and time at high effort. |
| **Mixed** | `mixed observations` | Results moved in both directions across tasks or measures. Check the conditions before applying the advice. |
| **Flat (small-N)** | `measured tie`, `no clear difference` | No clear edge appeared on this metric. A small screen leaves equivalence open. |
| **Unclear (small-N)** | `uncertain direction` | Pass counts moved on cases with only two draws per arm. Both one-way and opposing movements leave the direction unresolved on F10 and the four support-chat screens. |
| **Limited probe** | `limited probe`, `component measured`, `activation verified` | The study measured a component, activation or proxy, or its design limits attribution. Read the specific limit, such as F14’s selection after observing edits or O02’s opening-update check. |
| **Baseline ceiling (untested)** | `development_observation × baseline ceiling` | The baseline passed every named check on these cases. The treatment was skipped and its effect is unknown. [Follow-up](../bench/2026-12-02-follow-up.md) |
| **Incomplete** | `incomplete` | A partial grade, missing receipt or interrupted comparison leaves the effect open. F08 stopped on behavior checks even though controls failed the frozen whole-task grade. |
| **Untested / Out of bench** | `source_claim × effect unknown` | No outcome comparison exists. The entry gives the reason, such as a human or long-horizon outcome, missing prerequisite, retired advice or queued proposal (I03). |

**Reading N.** The sample names the unit behind each count. O04 has 3 support scenarios × 2 repeats per arm. Its 3/6 and 5/6 are descriptive pass counts. The shared bank often uses two controls and one treatment per task, and a report can contain several scored decisions. An exact two-sided sign test requires discordant wins and losses from independent tasks with one matched observation per arm. None of the current aggregate screens documents such discordances. The log therefore reports descriptive counts. Each entry names its grader, including any blinded cross-vendor AI review used for development.

**Settings and cost.** At equal observed pass rates, recorded time or token differences can give a direction for the setting or workflow actually compared. B03 and B04 tested fixed settings directly. I01 counts the adviser's measured overhead with archived downstream costs. Design limits take precedence for D01 (dynamic escalation untested), F07 (no leaderboard comparator), H01 (the same I01 replay as a proxy for human preference) and B05 (time to first text as a proxy for human review). R01 is mixed across measures. Its unequal-information interview gained target passes and added 117% median workflow time.

**Adoption.** Nine entries overlap the hand-written `brief` 0.2.1 baseline fully or partly. Zero posted tricks have been adopted via Tier 2. Adoption requires a fit with the skill's job, replicated in-scope benefit within the harm bound, and acceptable fidelity and overhead. [Skill adoption criteria](design.md#the-skill-grows-from-empty)

Tier 2 uses the pre-registered verdicts **Better in one test**, **Better, replicated**, **Worse**, **No difference shown**, and **No room on these materials**. Round 1 tested the skill's own question section on 121 tasks and exposed a regression on complete requests. [Formal verdicts](experiment-protocol.md#10-verdicts-and-release-decisions) · [Round 1 report](../claims/results/questions-first.md#round-1-worse)

### What a finding means for Brief

**0.2.1 is a reference, with no claim to be optimal.** The public table
reports what each intervention did on its own tasks. A version number
identifies the text being used. An article can be helpful to a developer
even when the best editing decision is to leave the choice in their hands.

| Practical question | Observation in the 9 December snapshot | Implication for a rewrite |
| --- | --- | --- |
| When should the editor ask? | [B01](../bench/campaign.md#b01) on one host went from 0/8 ordinary passes on four incomplete requests to 4/4 after interviewing. On four wrong-premise tasks it went from 8/8 to 1/4. | Ask for a decision only the requester can make. Keep a disputed premise uncertain so the recipient can check it. |
| Did rewriting supply the information? | [F09](../bench/campaign.md#f09) recovered 12/12 missing decisions across three specifications using scripted owner feedback. [F19](../bench/campaign.md#f19) preserved 16/16 decisions in each arm on four requests with matched facts. | Record what the answers supplied. Compare the rewrite against the same answers in plain form to isolate editing. |
| Should verification come first? | [F08](../claims/write-check-first.md) had 6/6 ordinary behavior passes and 1/6 full passes. A protected-file issue affected the full grade. This snapshot has no treatment result. | Carry through an explicit order. To study order, give both arms the same deliverables and permission, vary the order and observe actual execution. |
| Can a technique save resources? | [B04](../bench/campaign.md#b04) had 16/16 and 8/8 passes on eight tasks. On the six routine tasks, median tokens fell 10.6% and time 55.3% with the smaller model. | This finding concerns model choice. It gives no basis for changing a setting on the user's behalf. |

**A fair comparison starts with the job.** The [Sequoia talk](https://karpathy.bearblog.dev/sequoia-ascent-2026/)
discusses verifiable outcomes. The [community coding guidelines](https://github.com/multica-ai/andrej-karpathy-skills/blob/2c606141936f1eeef17fa3043a72095b4765b9c2/skills/karpathy-guidelines/SKILL.md)
apply several principles while implementing code. The [historical plan](https://github.com/Freedom-Jack/briefbench/blob/2cc154133a87a6e1e83cd9399f3dfd1b9d806877/claims/karpathy-claude-md.md)
proposed comparing a project file with its absence. It lists no experiment.
The file, the invoked skill and the talk are separate interventions.
One eligible question is whether asking for focused edits prevents
unrelated changes. Hold the requested behavior and tools fixed and
check both correctness and scope. The [focused-edit materials](bench.md)
are a starting point for checking coverage. This comparison would tell
us about that instruction alone.

A closer match for a **prompt editor** is [Prompt Engineer](https://github.com/m-fyi/claude-prompt-engineer/blob/b236d03ae0d76f8e17374a403b7c629a8c0ab519/SKILL.md)
with its [structure reference](https://github.com/m-fyi/claude-prompt-engineer/blob/b236d03ae0d76f8e17374a403b7c629a8c0ab519/references/structure.md).
Its reference access and notes matter. The default text-only renderer
cannot reproduce that dependency. A faithful test would give both editors the same
task, context and right to ask. Grade the resulting request first,
then count interruptions, copying burden and resource use separately.
Exact copying is a product regression check for Brief. Requiring it of
a different editor without a user request for verbatim output would
favor Brief by design. A user can prefer a rephrased prompt.
[Prompt Enhancer](https://github.com/xrf-9527/prompt-enhancer/blob/96dd8ed378853d5b66f520248675cab8ad94bbf5/integrations/claude/skills/prompt-enhancer/SKILL.md)
delegates to software. Its helper falls outside a prompt-only comparison.
These are source reviews only. No external package was run.

**Spend in order.** Look up the claim and any comparable controls first.
Check for a plausible error on a real task and a way to detect it without
telling the worker the answer. If the controls already solve it, report
that scope. A new measurement needs a reason to believe the gap matters
in use, an approved estimate and a stopping condition. The
[first-reply review](skill-acceptance.md#faithful-editing-17-december-2026)
shows how to examine an editing defect without running a downstream job.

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

- **Small synthetic task ceilings & template reuse:** The ledger has 14 distinct baseline ceilings. The separate `A1` interactive controls also passed 4/4 on Opus 5.5 on 8 Dec 2026. Seeded variations of one authored template share its assumptions.
- **Hidden CLI model routing:** Consumer CLIs are black boxes. Claude Code reports a model ID per run while Codex leaves its reported model field null; silent provider routing or CLI prompt updates remain an unobservable limitation.
- **Tier 1 blinded AI packet reviewers:** [scripts/packet_reviewer.py](../scripts/packet_reviewer.py) enables bounded Tier 1 assessment of open-ended artifacts using a vendor independent of every worker and rewriter, but AI reviewers still carry documented position/verbosity/style biases (Zheng et al. 2023). They **never** decide Tier 2 confirmatory verdicts, replace human fidelity reviews, or clear release gates.
- **Human & long-horizon outcomes:** Personal learning, management time, ownership decisions, and multi-week project health cannot be measured by synthetic agent runs and are honestly left outside this bench.

---

## 5. Tier 2 Proof of Rigor: Round 1

[Round 1 (`claims/results/questions-first.md`)](../claims/results/questions-first.md#round-1-worse) demonstrates Steps 1–6 of the formal Tier 2 protocol on consumer subscriptions—catching a real off-condition regression:

- **Pre-registered & calibrated:** Plan committed at [`6d379ce`](https://github.com/Freedom-Jack/briefbench/blob/6d379ce0b4c3798c7d2b3d6c034aebfa8820b819/claims/plans/questions-first-1.md) (11 Nov 2026) after a 30-task plain-prompt calibration and a 20-report blind human checker audit (`audit_check.py`).
- **Planned & beacon-seeded:** `plan_trials.py` set **N = 121** (52 `gap` + 69 `no-gap` tasks on `missing-fact/1`), seeded one hour later from **drand quicknet round `33874640`**, and run paired on Claude Code 2.1.321 (`claude-opus-5-5`).
- **Stratified result (`Worse` / `harm_supported`):**
  - `gap` (incomplete requests): plain 0/52 (0%) vs. variant 40/52 (77%) — **+77 points** (Tango 95% CI +64 to +86, exact McNemar p < 0.0001).
  - `no-gap` (complete requests): plain 69/69 (100%) vs. variant 58/69 (84%) — **−16 points** (Tango 95% CI −26 to −9, 0 wins / 11 losses, exact McNemar **p = 0.0010**), failing the −10-point non-inferiority harm bound.
  - Median overhead: **+128% time** (95% CI +120% to +141%), **+56% tokens** (95% CI +49% to +64%), 34.9M tokens across 242 worker runs and 360 headless calls (plus one failed trial's rerun).
- **Honest scope caveats:** Round 1 tested `brief` 0.2.0's own question section rather than posted advice; the 40-brief human fidelity review was stopped early because synthetic stand-in answers broke the human requester role; and Step 7 (two-trials replication) remains unexercised because a `Worse` verdict publishes after one test (Round 2 ran all 121 planned trials on 14–15 Nov and stays unscored until the maintainer's reading of its final answers, which its plan requires before the verdict).
