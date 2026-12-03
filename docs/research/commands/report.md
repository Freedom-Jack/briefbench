# Command recommendation inventory

Initial inventory: 23 November; expanded 24 November 2026. Status: active research and implementation;
the first native attempt stopped at unknown usage before downstream repair, so
no command effectiveness outcome is available. The maintainer's
premise is that people may not know what commands their host offers, or when and
how to use them. Knowing a command and benefiting from it are different outcomes.

The [machine-readable inventory](../../../bench/commands.json) records **279
documented forms across surfaces**, plus **21 recorded third-party extensions**:

- 64 Codex and 123 Claude Code CLI slash names/aliases. These include bundled
  skills/workflows and one removed name; dispatch type is explicit.
- 28 desktop app slash commands, 21 IDE slash commands and six editor commands.
- 29 Codex shell subcommands, six relevant Claude launch modes and two recognized
  modifier/workflow-setting forms.

Aliases and surfaces are inventory entries, not independent treatments. Counts
describe retrieved references, not verified availability in every account/build.
Installed versions are Codex `0.171.0-alpha.13`, Claude Code `2.1.330`, and desktop
`26.1117.41037` (build `29803`). The IDE installation/version is unverified.
Existing task presets disable command/skill discovery and cannot establish native
activation. A separately configured native review was actually invoked on 24 Nov;
its zero-only usage envelope stopped the comparison before repair.

## Fields and evidence

Each record combines its row with the shared host/version/source, category and
default fields in the JSON. This keeps the file small while retaining the host,
surface, version, availability, public advice, applicable work, expected benefit
and evaluation method for every entry. Unverified availability and unrun studies
remain explicit. The source hashes identify the retrieved snapshots.

The current public sources are the [Codex CLI reference](https://learn.chatgpt.com/docs/developer-commands?surface=cli),
[Claude Code reference](https://code.claude.com/docs/en/commands),
[desktop reference](https://learn.chatgpt.com/docs/reference/slash-commands) and
[IDE reference](https://learn.chatgpt.com/docs/developer-commands?surface=ide).
These establish supported usage and vendor advice; they do not show a benefit on
the user's tasks. Local CLI help establishes the installed clients, and generated
app-server schemas establish that certain control methods exist. Neither proves
that a model feature was activated or improved work.

| Category | Names/aliases | Effectiveness evaluation |
| --- | ---: | --- |
| Planning | 8 | Specification/plan fidelity and downstream quality; real human decisions where required |
| Review | 12 | Downstream behavioral correctness and regressions; independent human assessment of semantic finding precision |
| Context | 28 | Retained required information and downstream results; distinguish supplied facts from repackaging |
| Sessions | 63 | Correct continuation, requirements preservation, isolation and actual human time where applicable |
| Continued execution | 17 | Completion, early stopping, excess work, truthful status and full worker/evaluator usage |
| Settings | 16 | Reuse matching I01 comparisons; verify native state and recommendation selection separately |
| Tools and configuration | 36 | Native activation plus task outcomes, with independent outer containment |
| Monitoring | 24 | Displayed state against independent records; actual usefulness needs its own evaluation |
| Artifacts | 12 | Appropriate behavioral or blind human quality assessment for the requested output |
| Account and delivery | 25 | Actual availability/state and task outcomes; external writes require their own authority |
| Interface and support | 38 | Human usability or diagnostic correctness, not a syntax-based quality grade |

## Three different studies

1. **Arguments/objectives:** improve supplied arguments while preserving intent;
   both arms activate the same verified native feature. Grade downstream work.
2. **Recommendation:** choose whether and which command to use under its actual
   conditions. Execute the selected workflow and compare its downstream outcome
   and total resource use against a fair ordinary-agent control. Correct-looking
   command text is not an effectiveness result.
3. **Activation:** hold the task and information fixed, activate the real feature
   in one arm and the declared comparator in the other, and record native receipts
   and all usage. A command string in an ordinary prompt is insufficient.

Commands exposing a previously studied setting share its evidence when the full
identity is compatible. A menu change does not become a second independent model
or effort experiment. Same-named commands in different hosts remain distinct.

## Verified distinctions and remaining coverage

The installed Codex schema exposes native plan-mode, review, goal, compaction,
resume and fork controls. Metadata-only probes returned Plan and Default modes;
they started **no model turn**. Current model metadata lists `gpt-6.1-sol` at
medium by default, contrary to the earlier proposal's dated low-default note.
New comparisons must resolve and freeze actual available settings.

The installed `exec review` help supports structured JSON output. A review study
must supply an actual Git review target and freeze the separate `review_model`
override as well as worker settings. The [current review guide](https://learn.chatgpt.com/docs/code-review)
describes read-only prioritized findings; applying repairs is a subsequent stage,
not evidence that the review itself edited code. Target preparation, complete
usage and independent downstream evaluation were prerequisites. The native
runner, frozen handoff and public-contract grader were implemented and both full
suites passed 641 tests. Actual native review inspected the first selected commit
and produced findings, but only zero-valued usage. Its unknown record is preserved,
no repair or retry ran, and the batch remains incomplete. See the
[metering audit](../../status/2026-11-24-policy-native-batches.md) and
[follow-up packets](../../status/2026-11-24-command-batches.md). Protocol metadata
suggests a possible investigation path, not proof of complete native usage.

Claude's [goal guide](https://code.claude.com/docs/en/goal) describes a separate
completion evaluator with additional token spend. Its
[loop guide](https://code.claude.com/docs/en/scheduled-tasks) describes interval
scheduling. A goal-versus-loop equivalence is therefore unsupported. Goal studies
need evaluator accounting; loop studies need actual timed events and cleanup,
not repeated command strings. No schedule has been created.

The [extension audit](extensions.md) reconciles all 21 recorded agent tools and
the other optimizer catalogue leads. Source revisions are frozen as provenance;
installation and execution are separate prerequisites. Public P01's exact forms
are Codex `chore`/`deep` profile files with the ordinary settings in the base
configuration, and Claude `cc-chore`, `cc-feature`, `cc-deep` shell functions.
They expose task-based settings rather than independent command efficacy. The
article itself warns that project configuration and environment precedence can
override presets; the bench applies explicit native settings in clean workers.

Current Claude guides distinguish `ultrathink`'s inserted instruction from the
surface/version conditions that also raise effort. Ultracode is a workflow
setting, and its CLI flag differs from its current session toggle. `/advisor`
consults another model, while `/simplify` runs cleanup reviewers rather than a
correctness-bug review. None is a pure spelling alias for I01.

The desktop [command menu/shortcuts](https://learn.chatgpt.com/docs/reference/commands)
are also inventoried as a platform-dependent family. The current
[web guide](https://learn.chatgpt.com/docs/web) describes composer settings and
Chat/Work, without a stable exhaustive slash catalogue. Dynamic installed skills,
custom prompts, account menus and cloud/remote gates require inspection on the
actual target surface. This boundary is explicit rather than claiming every CLI
name works everywhere.

The inventory now covers all requested categories and recorded extension leads;
I02 remains unfinished: activation, argument and recommendation-effectiveness
batches still need their native runners and evaluation prerequisites. The full
source-entry reassessment is tracked in
[the active package](../../status/2026-11-23-settings-commands.md). `/goal` and
`/loop` alone cannot complete it. Syntax, metadata and offline wiring checks are
mechanism evidence only; development benefit and suitability for `brief` require
their own evidence and adoption gates.
