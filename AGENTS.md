# AGENTS.md

Guidance for AI coding agents working in this repository, such as Claude Code, Codex, Gemini CLI and Cursor.

## Start here

Read [docs/design.md](docs/design.md) before changing anything, then the relevant work package in [docs/build-plan.md](docs/build-plan.md). The project is going public: a portable `brief` skill, and a small bench that tests prompting claims against it on the user's own tasks. [docs/design-review.md](docs/design-review.md) explains why the design is what it is.

Use the [agent walkthrough](docs/design.md#agent-walkthrough) to find behavior, symbols and relevant tests, and the [document authority table](docs/design.md#read-this-design-in-layers) to distinguish requirements from history.

[BACKLOG.md](BACKLOG.md) is the standing pending-work queue for sources, maintainer ideas, command/workflow proposals, current and retired claims, and prerequisites. **Every bench continuation must read its "Resume here" section and follow its standard continuation procedure**, even when the user does not name a candidate. Resume the first unblocked authorized task unless the user gives another priority; update its state, blocker and next action before handing off. Do not require the user to reconstruct the article list. Current claim cards are not the full backlog. Keep ideas such as model/effort recommendations and `/goal`/`/loop` command advice visible with their provenance and scope status; tracking them does not relax the rules below or authorize execution.

For a first-time request such as “bench my skill,” use the [bench quick start](README.md#the-bench).
For a registered trick the shared recipe selects the tasks. For a custom prompt-rewriting skill use
`briefbench init` with its folder and the default stopping rule. If the target is unclear, establish
which skill or trick to test. Discuss a trial count when the chosen study needs a fixed sample size.

For a first-time request such as “bench my skill,” use the [bench quick start](README.md#the-bench).
For a registered trick the shared recipe selects the tasks. For a custom prompt-rewriting skill use
`briefbench init` with its folder and the default stopping rule. If the target is unclear, establish
which skill or trick to test. Discuss a trial count when the chosen study needs a fixed sample size.

## Rules

- **Two public entry points.** `brief` is the only frontend skill; `briefbench` is the only backend executable. Use `uv run briefbench bench ...` for the shared bank and its other subcommands for maintenance/studies. Helper scripts, host manifests and experimental variants are internal support, not separate products. Do not add another public entry point without a demonstrated need and maintainer agreement.

- **Keep the two parts separate.** The `brief` skill clarifies intent, preserves requirements and returns one usable brief. Validated, applicable model, effort or command recommendations may appear in a short optional note outside it. The skill never changes settings, activates commands, executes tasks, orchestrates agents or manages experiments; it never expands the goal, invents authority or imposes domain methods. It works without the bench. The bench owns research, execution, records and evaluation; downstream agents own domain methods and task execution. A successful research comparison does not establish skill fit or pass adoption gates.
- **Only advice people have posted.** Since the 23 Nov scope expansion, bench research includes publicly documented prompt content, model settings, command recommendations and workflows initiated through prompts. Do not reject advice merely because it changes the execution workflow. Preserve the source's condition, task population and actual intervention, including direct instructions/examples in F24; inspect original advice before classifying it as setup. Distinguish research eligibility, implementation support, evaluation prerequisites and suitability for `brief`. The project's own ideas, 0.2.0's instructions and fixes written after reading losses are not posted tricks. Older out-of-scope decisions remain dated evidence, linked to current reassessments rather than rewritten. Follow docs/design.md, "Research scope and product boundary".
- **Publish the scope of the result.** Use the existing bank update procedure for genuine source-related coverage gaps after a control ceiling. Give every queued source a plain-language reason for its public bench status. Personal learning, workplace time and real owner decisions belong outside the cheap reusable bench. Mock fixtures and independent agent reviewers can supply bounded development evidence; identify their role, scope and cost. Preserve formal human acceptance and release gates.

- **Settings and commands require real activation.** Freeze actual per-arm model and effort settings. "Think harder" is prompt wording. For commands, separate improving arguments/objectives, deciding when to recommend, and activating the native feature. Record host, version and availability; the same spelling across hosts does not establish equivalence. A command string in a prompt or a syntax check is not activation/effectiveness evidence. Reuse compatible setting evidence for commands that only expose those settings, counting shared work once.
- **Keep it cheap.** The bench calls models only through agent CLIs logged in with the user's subscriptions (Claude Code, Codex). Never call a paid API or require an API key, and never let a CLI fall back to one: Claude Code bills `ANTHROPIC_API_KEY` whenever it is set. Keep plan usage light as well: each new trick first runs on the bench, one fixed set of tasks that every trick shares, where the plain prompt's runs are made once and a trick pays only for its own (docs/bench.md). Bench runs are labelled development, not evidence, and run only after the user's yes, with their expected usage stated first. A calibration and a public test run only for a trick the bench flags, after the user's yes, each with its expected usage stated first (docs/design.md, "A method for public results"). Don't build tasks for one trick: a new kind of task joins the bench, for every trick.
- **Stay vendor-neutral.** The core must not depend on any one model vendor or agent harness. Vendor-specific runtime details go in `presets.py`, behind one way of running an agent CLI. The skill uses only the standard Agent Skills fields, plus `disable-model-invocation`. Install manifests sit at the repo root, never inside `skills/brief/`. Only Claude Code and Codex are maintained install targets. Settings notes use host-neutral terms; command notes must use verified syntax for the user's actual host and availability conditions. No note applies settings or invokes commands.
- **Build in phases.** Follow the phase order and acceptance checks in docs/build-plan.md. Don't build a later phase's features to work around a blocked gate, and never report a gate as passed without its real evidence.
- **Keep the evaluation hidden and the judge independent.** Neither arm's prompt contains the goal or the check (a Claude Code worker may run exactly the check command, in both arms alike). The judge is always a separate call that can't see which treatment produced which result: it gets the goal, the diffs and the check output, never the prompts, the briefs or the agents' summaries. It comes from neither the worker's vendor nor the rewriter's, and it never decides a trial.
- **Report results honestly.**
  - Show wins, losses and ties, with the tie kinds, and failed and excluded trials.
  - Say whether the results pass the frozen rule's test, and what blocked adoption.
  - Never present a single run or a single pair as an improvement.
- **Keep user data local.** Never write the user's prompts, answers or outputs into the repository. One narrow exception, adopted 2026-11-05: deliberately written public examples and properly licensed public fixtures may be committed after human review, with their provenance and license. The bench handles no API keys: it removes key variables from each agent CLI's environment and scrubs their values from what it prints and logs. The judge sends diffs to its vendor only for repos where the user allowed it.
- **Keep it small.** `SKILL.md` stays at most 150 lines, and the bench near its current 2,900 lines (2,980 on 2026-11-20; docs/design.md, "Decisions at a glance"). Reuse what docs/design.md names before writing new code.
- **Keep dependencies few.** The bench has none at run time. Add one only when it removes real work.

## Current work and evidence

- For a new screen, [design the comparison on its claim card](claims/README.md#planning-a-new-screen) before selecting tasks. Use the [bank update procedure](docs/bench.md#design-a-screen-and-update-the-bank) to fill coverage gaps and retire superseded tasks prospectively.
- Follow [maintenance](docs/maintenance.md) on backend use: inspect due reviews, search current/historical advice before creating cards, and record review completion separately from outcome evaluation. No schedules or automatic experiments.
- Follow the [standing queue](BACKLOG.md#resume-here) for authorized pending work, blockers and next actions.
- Use [the bench workflow](docs/bench.md) for the current default recipe, isolation and control reuse; [coverage bank 3](docs/bench.md#coverage-bank-3-opt-in-no-experiments-run) remains opt-in and does not authorize experiments.
- Read the [article queue record](docs/status/2026-11-23-article-queue.md) and the records it links for dated results. Development screens do not establish adoption; [the build plan](docs/build-plan.md) and [skill acceptance](docs/skill-acceptance.md) retain their gates.
- Earlier results and construction history are preserved in the [23 Nov status snapshot](docs/status/2026-11-23-agent-status.md). Use it as history, not as the next-work queue.

## Working on the code

- When a mapped symbol, behavior or file moves, review the [walkthrough](docs/design.md#agent-walkthrough) in the same change. Keep dated evidence and supersession links; do not add exhaustive symbol lists or import all linked documentation into startup context.
- Run `uv sync`. `uv run pytest` and `uv run --isolated --python 3.14 pytest` must both pass.
- Offline tests use no real agent CLI, no internet and not `~/.briefbench/`. `tests/conftest.py` clears the key variables, points `HOME` and `BRIEFBENCH_HOME` at temporary folders, and fails the run if the real data folder changes. Stand-in agent CLIs are small scripts (`tests/fake_agent.py`). Live tests run real agent CLIs on the user's subscriptions; they are marked `live` and run only with `-m live`. They keep the real `HOME`, where the CLIs keep their logins, and still point `BRIEFBENCH_HOME` at a temporary folder.
- Vendor names, agent CLI names and flags, key variables and default model ids live in `src/briefbench/presets.py`. `tests/test_architecture.py` scans every other `.py` module in `src/briefbench/` for known vendor and model names, comments included, and fails if it finds one.
- The skill's text is what the bench measures: any change to `skills/brief/` starts a new experiment. Bump `metadata.version` with each change, and give `plugin.json` the same version (Claude Code compares it to offer an update; keep it out of the marketplace entry). Add an entry at the top of `CHANGELOG.md` with the folder's bench hash, say so in the commit message, and rebuild the package with `uv run python scripts/package_skill.py`. `tests/test_distribution.py` checks that these agree. Land a skill change on `main` only with its version bump: Codex follows `main` and delivers it as soon as it merges. A release is the tag `brief--v<version>`: pushing it drafts a GitHub release with the ZIP, and the maintainer publishes it.
- The headless request templates in `treatments.py` and the judge prompt are part of the treatments and the evaluation. `init` freezes their hashes (`templates` in the experiment), and `ab` refuses to run an experiment after they change, so a change needs new experiments: say so in the commit message, and bump `experiment.RENDER` when the way a skill becomes a prompt changes.
- The log and experiment formats are a contract with later stages ([docs/data-formats.md](docs/data-formats.md)): add fields, but never rename, remove or reinterpret them.
- Claim cards follow [claims/README.md](claims/README.md). Research cards may describe prompt-driven workflows and command recommendations. Domain-method and workflow execution instructions cannot enter the brief; any optional command recommendation needs separate conditional fit, host availability and adoption evidence. Format tests do not establish research eligibility or efficacy.

## Git attribution

Omit automatic AI co-author trailers, attribution footers, and session links from commit messages and pull request titles or descriptions. Preserve existing authorship and human co-author credits.
