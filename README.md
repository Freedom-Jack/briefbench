# briefbench

[Design](docs/design.md) · [Current scope](BACKLOG.md#resume-here) · [Development instructions](AGENTS.md)

**Use Brief when you want it.** Invoke the skill and write your request as usual. The 0.2.1 reference returns a prompt. The [candidate design](docs/design.md) lets the host continue in the same conversation after rewriting, with a copyable prompt when a switch is needed or you ask for one. Neither path installs an automatic hook.

Bench measures which techniques help. The [results view](docs/paired-screen.md#browse-the-public-evidence) shows when they worked, what they cost and where evidence is missing. Promising findings can become candidate rules for Brief. Each change must earn adoption on top of the current skill.

**briefbench** compares prompting advice on matched tasks using your existing Claude Code or Codex subscription. The bench removes API key variables from the agent environment. Before a run, verify that paid overflow, automatic purchases and extra resets are off. [Preview the cost and evidence](docs/paired-screen.md) without a model call. Each arm starts from the same commit in its own workspace. The grading goal and check stay out of both prompts.

**What gets tested?** A prompting technique, such as asking for missing
context or stating how to check success. A skill qualifies when it
rewrites a prompt or supplies a specific instruction we can compare.
**`brief`** is the reference prompt editor. Tool performance and general
skill rankings are outside the [scope](docs/design.md#research-scope-and-product-boundary).

> **18 Dec 2026 · [Browse 122 findings](https://freedom-jack.github.io/briefbench/) · [Chinese edition](https://freedom-jack.github.io/briefbench/?lang=zh)**
>
> `brief` 0.2.1 is the hand-written **experimental reference skill under test**. It passed the missing-input check in both hosts. Four real requests await their requester's judgment. The growth track has adopted zero posted tricks through Tier 2. [Latest screens and limits](bench/2026-12-18-findings.md) · [Skill checks](docs/skill-acceptance.md#required-input-29-november) · [Adoption bar](docs/design.md#the-skill-grows-from-empty)

**Keep 0.2.1 for daily use.** [Brief 0.2.2](variants/faithful-daily/brief/SKILL.md)
separates a cost preference from a ban on checks and an engineering
suggestion from a new reporting obligation. It failed the single-host screen on a missing-input case. [Build the exact package and
check its status](docs/skill-acceptance.md#daily-candidate-022-17-december-2026).
The [four-case result](docs/skill-acceptance.md#faithful-editing-17-december-2026)
applies to the earlier [0.2.2-rc.1](variants/faithful-edit/brief/SKILL.md)
only. One recovery was clear. Another depended on whether the response
added an obligation to report. [What a comparison means for Brief](docs/METHODOLOGY.md#what-a-finding-means-for-brief).

**Start here.** To rewrite a prompt, [install the skill](#install). To check a claim
first, [read the screening log](bench/campaign.md) or try these commands from
a clone with Python 3.15 and [uv](https://docs.astral.sh/uv/). After setup,
all four lookups work without an agent login or a model call.

```sh
uv sync --locked
uv run briefbench bench preview --daily
uv run briefbench bench preview --history "F01 F13"
uv run briefbench bench preview F19 --history
uv run briefbench bench article https://code.claude.com/docs/en/best-practices
```

The first lookup identifies the Brief the bench would use and flags
differences between installed copies even at the same version. F01 and F13
share six controls and one usage group. F19 shows why a tie on written
specifications leaves implementation quality open. The article lookup
groups two research questions under one four-task control estimate.
Use the printed plan to check local progress before budgeting any work.
For a mix of published records and planned studies, try
`uv run briefbench bench preview --history "F19 N10 N15 N16"`.
The three later IDs point to two sources. Their dated findings are separate
from the old plans. To see the N16 result, its shared cost and the limit
on what it means, run `uv run briefbench test N16`.
[Link an earlier private assignment](docs/acceptance.md#reuse-a-completed-assignment)
to inspect related studies on the same card. After an independent reading,
use [scoped advice](docs/research-agent.md#decide-what-to-reuse) to settle
the request or isolate the remaining question without starting a run.

[Browse all results offline](#how-the-two-parts-fit) · [Read a comparison](docs/paired-screen.md#try-it-without-a-model) · [Review two saved answers](docs/paired-screen.md#review-existing-answers)

**What the bench has found so far**

The [current index](bench/2026-12-18-findings.md#reconciliation-on-20-december)
covers 122 identifiers. The archived advice in **All findings** lists
21 cases to consider, six reasons to skip extra work and 13 cases where
ordinary requests already met the observed requirement. Some IDs share a
comparison. No entry establishes an improvement over daily Brief 0.2.1.

For an unfamiliar article, start with the [source reading](docs/technique-selection.md#read-the-source-before-selecting-tasks).
Use `uv run briefbench test FILE --source-url URL --json` with the full
text outside Git. The current host reads the original. Repeat with
`--review-file REVIEW` to check evidence, obligations, omissions and
possible comparisons. Preserve worthwhile claims with a missing check.

For a reviewed claim, [freeze its scope](docs/technique-selection.md#reviewed-evaluations)
with `uv run briefbench bench article FILE --source-url URL --review-file REVIEW --save --json`.
This saves the original privately. The [runnable example](docs/technique-selection.md#a-runnable-rehearsal)
checks one CSS technique on four forms and sets aside a preference
without model calls. Reports distinguish correctness, quality, use,
coverage and adoption.

- **A pre-registered test caught a regression.** Round 1 compared the skill's own question section (0.2.0) with the plain prompt on 121 paired generated tasks, with Claude Code and `claude-opus-5-5`. Where the request left out a fact, it gained 77 points (0 of 52 passed, then 40 of 52). Where the request was complete, it lost 16 points (69 of 69, then 58 of 69; 95% CI −26 to −9; p = 0.0010). The verdict was *worse*, and the section was not adopted. Round 2, a one-sentence change written after reading round 1's losses, ran all 121 planned trials on 14 and 15 Nov 2026 and is not scored yet: its [plan](claims/plans/questions-first-2.md) has the maintainer read both runs' final answers in every decided pair before the verdict, and that reading is still to do. [Round 1 report](claims/results/questions-first.md#round-1-worse)
- **The small development screens are triage, not proof.** The 57 source entries and 3 maintainer proposals map to 58 comparison records. In 14, ordinary work passed all the checks selected for that claim. The advice's effect on those tasks remains unknown. The 32 that ran a treatment, probe or replay used small samples, typically 2 to 10 tasks, and their readings are development observations, not significance tests. Another 11 have no scored comparison, and 1 is incomplete. On 8 Dec 2026 the ordinary Opus 5.5 control also resolved all four tasks of the interactive pilot. [Methodology](docs/METHODOLOGY.md) · [Screening log](bench/campaign.md)

The **[9 December screening log](bench/campaign.md)** groups 60 historical entries by source. Each row shows what happened when the advice was tried, when the ordinary setup already handled the task, or what evidence is still missing. It also shows whether the behavior is in `brief` 0.2.1. Run `uv run briefbench bench campaign --view comparisons` for the deduplicated view. Both views use the [audited public evidence](bench/public-evidence.json). The [December follow-up](bench/2026-12-02-follow-up.md) shows what scripted users, blind reviewers and automatic checks measured, with two comparisons you can replay locally.

**[Browse the local page](docs/paired-screen.md#browse-the-public-evidence)** or [search the public findings](https://freedom-jack.github.io/briefbench/). Use `uv run briefbench test Q08` to look up a later observation by ID. The [9 December log](bench/campaign.md) remains a dated snapshot. The [Methodology](docs/METHODOLOGY.md) explains the two tiers and why an open adoption decision leaves the author's broader claim open.

You can use the skill on its own or adapt a personal copy with advice you choose. Running this bench is optional. The published tables explain how the maintainer evaluates additions to the distributed version. Each finding applies to the named tasks, models and comparison. The [build plan](docs/build-plan.md) sets the release gates.

**What you can inspect, and what stays local.** The screening log is rebuilt from [bench/public-evidence.json](bench/public-evidence.json), which holds every count it shows. The task generators, the plans and the replay commands are in this repository, and [three bench tasks can be audited](examples/bench-audit.md) with zero model calls. Per-run logs, task-level tables and dated working notes stay on the maintainer's machine by design ([AGENTS.md](AGENTS.md), "Keep user data local"). Working documents such as the backlog name such a record in plain text, marked "(local only)".

The [standing candidate queue](BACKLOG.md#resume-here) lists captured articles, maintainer proposals, command and workflow suggestions such as `/goal` and `/loop`, retired proposals and evaluation prerequisites. Claim cards cover a subset. A model run still needs a concrete scope, its expected usage stated first and the maintainer's yes.

## Why

People post prompting tricks all the time, and little of the advice is tested. Independent tests, mostly on 2025 models, found that several popular tricks, such as expert personas or "think step by step" on reasoning models, gave no reliable gain, and small 2026 tests point the same way. Stating what you want, why, and what done looks like helped in the studies that tested it, including on 2026 models ([research](docs/research/README.md)).

briefbench started with one question about Felix Rieseberg's essay ["How to be more ambitious: A tutorial for humans with models"](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/): is its advice really useful? It treats every prompting tip as a hypothesis: write the claim down, test it on tasks where it can show an effect, and put into the skill only what helps and fits its job.

The bench focuses on posted prompting techniques. For advice that also changes a setting, native command or workflow, report exactly which intervention ran. Each comparison preserves the source’s condition and uses tasks where the proposed difference can be measured. For example, a project-rule study checks the host actually loaded the rule, and a reviewer study records the review and the resulting revision. [Research scope](docs/design.md#research-scope-and-product-boundary)

## How the two parts fit

Start with `brief` for a usable prompt. To investigate an idea, preview the
comparison in Bench. Open the [Leaderboard](docs/paired-screen.md#browse-the-public-evidence)
to compare up to three entries by task, metric, cost and limitations.
**By article** opens on **All techniques**. Each technique has a
recommendation for a particular situation. Open the row to check the
experiment, its cost and what remains unknown. A practical recommendation
can have insufficient experimental evidence. Filter advice and evidence
independently. **Full archive** includes settings and tools. Public counts follow
your filters and count each comparison once. The
public log and a locally selected development return stay separate. Open
the two CSVs with an optional [local review](docs/paired-screen.md#local-review-file)
to see shared runs, the measured and estimated costs, and comparisons
grouped by the question they answer. Nothing is uploaded.

To use all three views without a server, run this once from a checkout.
Choose a new filename each time.

```sh
uv run briefbench bench campaign --offline ../BriefBench.html
```

Open the file in a browser. Choose **Brief** to prepare a draft, copy it
with the invocation for your host, then check and edit the returned prompt.
Keep answers in the separate comparison field. Mark phrases to preserve.
Step through changes in context, restore a passage or undo the last
restoration. Check which requirement each number belongs to, even when
all the same numbers are present. The page makes no model calls.
Try the sample calculator before planning a study.

The Chinese interface opens in a new tab. Drafts and imported files stay in the original tab. Compare with the original, restore individual passages or undo the last restoration. Local reviews separate screening from follow-up. Published records remain in English.

Choose **Prompt design** for changes to the request or clarification. **Mixed interventions** need separate checks for wording and execution. The details distinguish added value over daily Brief, formal adoption and existing overlap. To investigate a new technique, use the [offline article and coverage check](docs/technique-selection.md#diagnose-an-import).
The **public screening log** preserves the source history. The file includes
no private experiments. [How to read a plan or report](docs/paired-screen.md#use-brief-and-check-a-rewrite)

After a qualifying article screen, Bench prepares a private candidate.
On the source machine, `init NAME --from-screen POOL` rechecks both ledgers
and freezes the matching baseline and candidate, including the shipped
manual-invocation settings. A replication is scored separately from its
named first test. On the offline page, open a staged candidate's original
`brief-evidence-*.json` and select the matching folders to inspect the exact
changes. [Reviewing a candidate](docs/paired-screen.md#review-a-brief-candidate)
explains the remaining checks before any change to the installed skill.

The bench compares the advice with ordinary practice and records the outcome, including a tie or a stop when every relevant control already passes. A change to the daily skill must also preserve the requester’s intent, pass the published evidence and fidelity checks, and fit the skill’s job. A qualifying setting or command recommendation can appear as an optional note after the brief. The downstream agent chooses methods and executes the task. [Methodology](docs/METHODOLOGY.md) · [Adoption method](docs/design.md#a-method-for-public-results)

## Two ways in

There are exactly two public entry points: **`brief`**, the frontend skill, and
**`briefbench`**, the backend command. The backend owns the shared bench, records,
review, maintenance and study tools as subcommands. Plugin manifests install the
same skill in different hosts; `variants/` contains test inputs. Neither adds a
product or a separate user workflow.

1. **Use the skill.** It makes your request clearer before an agent works on it. No setup beyond installing it as a plugin, or linking a folder.
2. **Check the evidence.** Read the [claim cards](claims/README.md): each prompting claim, its outside evidence, and why the skill does or doesn't carry it. [Audit three of the bench's tasks](examples/bench-audit.md) without a model call, run the bench on your own tasks, or [contribute](CONTRIBUTING.md) a claim, a counterexample or a replication.

## The skill

Write your prompt, then call the skill: `/brief` in Claude Code (`/brief:brief` when installed as a plugin), or type `$` and pick brief in Codex. It reads what the prompt points to, asks up to three questions only where the answer would change the brief, and returns one brief: clearer, with your details kept word for word and the method left to the agent. Its instructions call for returning an adequate prompt unchanged. It uses your host's own model and context, and saves nothing. It runs only when you call it: `disable-model-invocation` in `SKILL.md` tells Claude Code, and `agents/openai.yaml` tells Codex. [Examples](examples/README.md) are three labelled demonstrations, run headless through the bench on prompts written for the purpose.

### Install

The 0.2.1 plugin has two maintained install targets, Claude Code and Codex (including the ChatGPT desktop app). This repository is the install source. Its root is a plugin in the open [Agent Plugins](https://agent-plugins.org) format, and its one skill is `skills/brief/`. Install it one way per host: a plugin and a linked folder together give you two copies.

| Host | Install | How updates reach you | Checked |
|---|---|---|---|
| Claude Code | `/plugin marketplace add Freedom-Jack/briefbench`, then `/plugin install brief@briefbench`. Call it with `/brief:brief`, since Claude Code has a `/brief` command of its own | Only after you turn on auto-update for `briefbench` (`/plugin` → Marketplaces), or when you run `claude plugin update brief@briefbench`. Then run `/reload-plugins` | GitHub installation and enabled 0.2.0 verified with CLI 2.1.330. Interactive invocation of that install remains open. |
| Codex, and the ChatGPT desktop app | `codex plugin marketplace add Freedom-Jack/briefbench`, then `codex plugin add brief@briefbench` | On their own in the Codex CLI, which checks at each start and installs what is on `main`. Not documented for the desktop app | GitHub installation and enabled 0.2.0 verified with CLI 0.171.0-alpha.13.2. Interactive invocation of that install remains open. |

### Try the portable candidate in a separate profile

The [0.3.0-rc.2 candidate](variants/portable/brief/SKILL.md) has one set of instructions for any host that can explicitly invoke a skill. Select Brief in the host's picker or deliberately request it by name. Ask for a prompt to get a copyable draft. An authorized task can continue here. Only a first standalone `--bench` argument enters Bench. Without the backend the skill prepares a preview handoff.

```bash
uv run python scripts/package_skill.py --skill variants/portable/brief
uv run python scripts/package_skill.py --skill variants/portable/brief --standard
```

Install one extracted `brief/` folder using the host's skill installer. Use the second archive for clients requiring standard fields only. It omits the native activation controls. Use it only with explicit invocation, or paste the instructions manually if automatic loading cannot be ruled out. No project instructions are needed. See [workspace setup](docs/paired-screen.md#connect-a-workspace) for previews and [acceptance](docs/skill-acceptance.md#portable-candidate) for the pending host checks. The released plugin is unchanged.

**Try a personal preference.** With the candidate and a trusted backend, invoke Brief with `--bench Keep a preference for short headings in team summaries. Leave quotations alone.` Review when it applies, when it stays silent and the exact wording before agreeing. For a first save, choose the candidate folder to keep its in-session behavior. Then invoke Brief normally and explicitly ask “Load my saved private Brief for this request and draft a team summary of these notes.” Use `--bench` alone for status or `--bench Undo my heading preference` to review removal. Saving does not switch a host. See [private use and rollback](docs/paired-screen.md#private-history).

### From a clone, always current

```bash
git clone https://github.com/Freedom-Jack/briefbench && cd briefbench
mkdir -p ~/.claude/skills ~/.agents/skills
ln -sfn "$PWD/skills/brief" ~/.claude/skills/brief    # Claude Code
ln -sfn "$PWD/skills/brief" ~/.agents/skills/brief    # Codex and the ChatGPT desktop app
```

Remove an older copied folder first, or `ln` puts the link inside it. A link follows the clone: after `git pull`, both hosts read the new version without a reinstall. Linked into Claude Code, it answers to `/brief`; in Codex, `$brief` runs it and it doesn't start on its own (checked 2026-11-04). Check `briefbench bench preview --daily` for the comparison package. A verified private copy takes precedence. Otherwise personal copies must agree, and a machine with none falls back to the checkout. For a plugin or another folder use `--brief-dir FOLDER` with that preview and `skill:FOLDER` in your comparison.

### Versions

The skill's version is `metadata.version` in `SKILL.md`, now 0.2.1 in this checkout, separate from the bench's. `plugin.json` repeats it, because Claude Code compares it to offer an update. Each change to the skill gets a new version and an entry in the [changelog](CHANGELOG.md). A release is the tag `brief--v<version>` and a GitHub release that carries the reproducible ZIP, its sha256 and the hash the bench records for the folder. None has been published yet. Once one is, you can pin it: use the published tag after `#` in Claude Code or as the value of `--ref` in Codex.

## The bench

To assess an article, supply the source and ask the host to review it. Follow the [research guide](docs/research-agent.md) for current article work. The daily skill works independently. The goal is to let users prompt as usual while Brief applies techniques that add value on matching requests.

**Start with a preview.** From the checkout, run `uv sync --locked --python 3.15` and
`uv run briefbench bench preview R07`. To search earlier work, use
`uv run briefbench bench preview --history "planning"`. Neither command
calls a model. In a connected project, tell the host “Bench this prompt”
and point to the draft. The host should ask once for any missing comparison and check.
The skill alone does not install the backend. See
[workspace setup and the full path](docs/paired-screen.md).

**One entry for users.** `uv run briefbench test R07` shows a result as one
fixed card with a plain verdict, and `uv run briefbench test` alone shows
your Brief, kept rules and local results. It also takes search words, a link,
a skill folder, a file or pasted text (`-`) and says what it detected, with
no model calls. Cards leave Brief unchanged. Only when you choose a
[personal rule](docs/paired-screen.md#private-history), preview it with
`--keep ID --kind KIND --rule FILE --preview`. After agreement replace
`--preview` with `--yes --expect HASH`. Preview removal with `--undo ID --preview`.
The source result and your untested choice appear separately.
The portable candidate and the earlier [routing candidate](variants/bench-entry/brief/SKILL.md)
recognize an explicit `--bench` request. Version 0.2.1 returns a prompt.

Look up a registered source with `uv run briefbench test Q09`. A plan
alone has no measured effect. Save a reviewed private receipt locally
with `uv run briefbench bench receive FILE --save`. The same ID can now
show a control or a paired result. Link [private notes and cached blind reviews](docs/paired-screen.md#private-history) to the same ID. Export a searchable, private history
with `uv run briefbench test --page FILE.html` to a new file outside Git.
These commands make no model calls and give no permission for a new run.
[Review source attribution](docs/paired-screen.md#review-source-attribution)

By default it compares your prompt with the brief; the same trial can instead test a trick (`snippet:`) or a candidate version of the skill (`skill:`). Give it a task's prompt, in the repo where you work. It asks how the result will be judged (a goal and a check command, which neither agent's prompt contains), then the questions the skill itself would ask. It writes the brief headless, runs the task twice from the same commit, each arm in its own git worktree, once with your original prompt and once with the brief, and runs your check. The check decides when exactly one arm passes; otherwise you pick the better result blind. Then you check the brief against what you asked. After enough trials, a test with its rule fixed in advance says whether the brief helps. You keep the better result either way.

To see [how Bench chooses tasks](docs/bench.md#article-coverage-before-running-controls),
try `uv run briefbench bench article https://addyosmani.com/blog/ai-coding-workflow/`.
This local lookup shows the checks for missing and available project context.
It makes no model calls. The host verifies the original passage before
planning a treatment. When the effect cannot be measured, the plan explains
the gap before any experiment.

For a new article, prompt or prompt-related skill, [import a local copy](docs/technique-selection.md#use-it-without-an-agent-login).
Review earlier evidence, identify missing checks and see a diagnostic
task selection and cost estimate. Repeated imports preserve attribution
and spend no model tokens. The standard screen retains its ten tasks.

**When both answers pass**, the [offline quality workflow](docs/technique-selection.md#quality-workflow)
compares how two Python callers handle a later rule change, or how a
sign-up form renders and recovers from an invalid entry. Import a local
article, then use `bench quality plan` to group its eligible suggestions
and price the missing work. Supply artifacts to `grade` and use `report`
for the original readings, differences, harms and costs. The diagnostic
never starts a model. Its examples test the instruments. Real maintenance
cost and effort through a usable delivery need independent observations.

The new `bench screen` path checks the signed-in subscription and visible
[allowance windows](docs/subscription-windows.md) before each role turn.
The default paired recipe uses Codex. For Claude Code use
`bench screen ordinary --worker claude-code`. The `bench article` path
pins Claude Code for all roles. Its preflight checks the login. The owner
must verify the billing switches and applicable limits. Its percentage
estimate can remain unknown. The new adapter has offline validation only.
Historical recipes and personal `init` / `ab` experiments retain their own
limits. They do not provide this percentage guard. Keep all work at preview
if you cannot verify subscription-only billing, or need a hard in-call limit.

For this checkout use CPython 3.15, [uv](https://docs.astral.sh/uv/), git, and Claude Code or Codex logged in with your plan. briefbench finds each CLI on your PATH, or else the copy inside the Claude or ChatGPT desktop app. From a clone, `uv tool install --python 3.15 --editable .` puts `briefbench` on your PATH.

| Command | What it does |
|---|---|
| `briefbench bench preview` | Use `--daily` for the selected package, `--history` for public evidence, or inspect a private rewriting skill or draft |
| `briefbench bench article URL` | Find known comparisons. Use a [private candidate draft](docs/CLAUDE-HANDOFF.md) and `--pick N --plan` for a new prompt treatment |
| `briefbench bench receive FILE` | Check a redacted export, recompute comparisons and inspect costs offline. Add `--save` for private review |
| `briefbench bench screen R07 --plan` | Estimate a paired screen. Add `--account` for read-only checks. Use `--report` for saved progress and cost |
| `briefbench bench make / run / board` | Prepare the shared bank, run an authorized trick comparison, or read its results; start with `briefbench bench --help` |
| `briefbench maintenance` | Checks use-triggered reviews in a source checkout; `--search` finds overlapping current/historical advice. See [the procedure](docs/maintenance.md) |
| `briefbench init <name>` | Freezes an experiment: two treatments (default: your original prompt against the brief), the agent CLIs that do the work, write the brief and judge, your cost cap, and the decision rule |
| `briefbench ab "<prompt>"` | Runs one trial and prints the command that applies the winner's diff |
| `briefbench score [--json]` | Wins, losses and ties, the net preference, the test's verdict, fidelity failures and the extra time and tokens |
| `briefbench clean` | Removes finished trial worktrees |

**How a tested change reaches your daily Brief.** For an eligible local article,
use the preview printed by the article report. Its command,
`briefbench init daily-CANDIDATE --from-screen POOL --daily --preview`,
names the study after the first 12 hex digits of the frozen candidate
and shows the change without calling a model. Bench builds the next
conditional rule on the version selected by `brief`, including compatible
local edits. Without a local copy it starts from the shipped Brief.
If two rules were screened together, preview the second pool again after
approving the first. Bench rebuilds just the second rule on the new base.
The combination needs its own test and replication. The original screen
and its controls stay available without rerunning them.
After a formal test, independent replication and your review, one
[explicit approval](docs/paired-screen.md#activate-a-reviewed-daily-brief)
selects the exact tested folder for `briefbench`. You can link your host
to that folder once. Existing host installations remain untouched.

**Using the original shared bank?** From the clone, run `uv run briefbench bench make` and then
`uv run briefbench bench board` to prepare and preview the shared tasks. Both commands use zero model calls.
For a listed trick, the recipe selects the task count. For example, the default question-asking screen
selects ten tasks from a bank of 32. A fresh checkout flags the first source review. After that review,
the run shows its planned usage and asks whether to proceed.

**Testing your own prompt-rewriting skill?** Use `uv run briefbench init my-skill --b skill:./path/to/skill`
from the clone, replacing the path with the skill folder. The baseline is the original request. This path supplies the text of `SKILL.md` to the prompt editor. Confirm that the claim does not depend on running an external helper or loading extra files.
Each `briefbench ab` trial compares one task. The default stopping rule is already set.
A fixed-size study, including one scored by automated checks alone, needs a count selected in advance.

The standard shared-bank workflow is documented in [the bench guide](docs/bench.md).
Use `uv run briefbench bench ...` from this source checkout; `uv run` launches the
same backend command. Advanced study operations (`init`, `ab`, `tasks`, `score`,
`review`, `plan`, `audit`, `check-briefs`) remain under `briefbench` because controlled
comparisons still need them. Scripts are implementation/developer tools and retain
compatibility with old commands; they are not additional public entry points.

For a separate experiment on your own task, with Codex doing the work and writing the brief:

```bash
briefbench init first --worker codex --rewriter codex
briefbench ab "mean() in stats.py crashes on an empty list. Make it return 0.0 instead."
```

In a source checkout, the first run opens a source-maintenance review. Later source
and adopted-instruction reviews become due after 30/90 days or relevant changes,
checked only when the backend is used. A due review pauses model work until its
completion is recorded; it creates no schedule or automatic experiment. Follow
[the maintenance procedure](docs/maintenance.md).

`init` asks for anything you leave out and shows the exact commands before freezing them. Treatments: `original`, `brief` (the selection shown by `bench preview --daily`), `skill:<folder>` (another version), `snippet:<file>` (your prompt plus a claimed tip), and `clarified` (your prompt plus the skill's questions and your answers, unrewritten, which separates the information from the rewriting). The default two-step rule can stop early. For a fixed-size study, `--rule fixed:50` sets one analysis after 50 trials. Each `ab` invocation still runs one trial. A published result also follows the method in [docs/design.md](docs/design.md), "A method for public results". An optional judge from a third vendor (`--judge claude-code` when Codex does the work) rules after your pick, only in repos where you allow it, and never decides. Run `briefbench ab --aa` on a few tasks first: the same treatment in both arms shows how noisy your setup is.

On a tiny task, a Codex arm used about 80,000 to 100,000 tokens of plan usage, each headless call to the rewriter about 20,000 to 40,000, and each judge call about 20,000.

### Your data

Local records stay under `~/.briefbench/`, a private folder. Set `BRIEFBENCH_HOME` to move it. Each agent CLI uses your subscription login. briefbench removes API key variables from its environment. Verify the active subscription and turn off paid overflow, automatic purchases and extra resets before approving a run. If unsure, use the zero-call preview. The worker and rewriter CLIs send your prompt, your answers and the repo content they read to their own vendors, as in normal use. The judge sends diffs and check output to its vendor, so it is off unless you allow it for a repo. briefbench itself uploads and publishes nothing.

## Develop

Repository structure separates the skill, the core CLI, and optional study tooling:

- `skills/brief/`: the standalone `brief` prompt skill (`SKILL.md`, ≤150 lines; 57 in 0.2.1).
- `src/briefbench/` contains the standard-library CLI, frozen experiments, paired runner, OS confinement, exact statistics, scoring and maintenance.
- `scripts/` (including `scripts/materials/`) contains the optional shared-bench workflows, audit helpers and synthetic task and grader generators. New comparisons reuse these workflows.

```bash
uv sync --locked --python 3.15
uv run --locked pytest         # offline tests, on the checkout's pinned Python (3.15)
uv run pytest -m live -v -rA   # real agent CLI calls on your plans; skips a CLI that isn't logged in
```

One local run is enough. [CI](.github/workflows/tests.yml) runs the same offline tests on Python 3.15 for every pull request and every push to `main`.

Read [AGENTS.md](AGENTS.md), [docs/METHODOLOGY.md](docs/METHODOLOGY.md) and [docs/design.md](docs/design.md) before changing code. [CONTRIBUTING.md](CONTRIBUTING.md) explains the contribution routes; [SECURITY.md](SECURITY.md) how to report a vulnerability.

## Roadmap

| Phase | What you get | Status |
|---|---|---|
| Built | `/brief`; `init`, `ab`, `score`, `clean`; the judge; the skill's own questions, `clarified`, fidelity reviews, two decision rules | Done; live tests of the judge and headless calls pass through Claude Code and Codex |
| P0 Readiness | The skill accepted on real prompts in two hosts; a real trial on each plan, Claude Code and Codex as the worker; public release basics. No release yet | Partly done. Five real requests ran in both hosts. One was judged: 0.2.0 missed a required input, and 0.2.1 fixes it and passed its retest. The other four wait for the judgment of the person who wrote them. Their text stays private, and the [acceptance record](docs/skill-acceptance.md) carries the aggregate. The real-task and release gates remain open. |
| P1 Unattended trials | Task files, check-only scoring, generated tasks with a planted answer, and a pilot of the first trick | In progress |
| P2 Posts under test | Each trick first gets a completed source-family screen with fixed regression checks and shared controls ([docs/bench.md](docs/bench.md)); larger tests are explicit | The current article queue has 60 tracked entries (59 with recorded dispositions and 1 queued maintainer proposal), with development outcomes and actual usage. The ten-task Codex interview gained two tasks and lost zero, below its frozen flag. [Full screening log](bench/campaign.md) |
| P3 The skill grows from empty | Growth rounds, one piece of posted advice at a time, starting with Claude Code's advice to let Claude interview you | Started: rounds 1 and 2 tested the skill's own question section instead; round 1's was worse and was not added; round 2 ran in full and stays unscored until the maintainer's reading of its final answers, which its plan requires before the verdict. Round 3, on Claude Code's interview advice, had its pilot on 20 Nov (development, not evidence): with the interview, 5 of 5 incomplete requests passed against 0 of 5, and 5 of 5 complete ones either way |
| P4 First public release | The grown skill, with every result published | Not started |
| P5 Replication | An outside reproduction, and rerunning tasks after a model change | Not started |

## License

MIT, for the code, the skill and the docs. The judge prompt is adapted from Arena-Hard-Auto, under the Apache License 2.0, which ships beside it.
