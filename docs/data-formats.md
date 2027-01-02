# briefbench data formats

The log is a contract with later stages. Read "Compatibility" before changing it. The skill writes no files, so it has no format of its own here.

## Log (schema 1)

The log is `log.jsonl` in `$BRIEFBENCH_HOME`, or in `~/.briefbench/` when that is unset. It holds one JSON object per line, in ASCII only. Lines are only ever appended. The file is created with mode 0600 and the folder with mode 0700. An existing folder keeps its mode. An existing file has any group and other permissions removed, and briefbench refuses it if they can't be, or if it is a symbolic link.

Readers split on `\n` only and skip any line that is not valid JSON, as `read_entries()` in `src/briefbench/log.py` does. A line cut short by a crash or a full disk is such a line, and the next entry starts on a new line after it, so it can sit mid-file. Before a line is written, the exact value of every known key variable is replaced with `[redacted]`.

Every line has these fields:

| Field | Type | Notes |
|---|---|---|
| `schema` | int | 1. Additive changes keep 1. |
| `kind` | str | What the line records. |
| `id`, `ts`, `briefbench_version` | str | `id` is a uuid4. `ts` is a UTC time with milliseconds and a `Z`. |

Kinds:
- `trial`: one paired trial, written by `briefbench ab`.
- `aa`: a noise-check trial, written by `briefbench ab --aa`, with treatment A in both arms. Same fields as `trial`.
- `run`: one arm of an experiment, run once on a task file by `briefbench ab --task FILE --only SIDE`, for the bench ([bench.md](bench.md)). Added 2026-11-20. Same fields as `trial`, except that `arms`, `prompts` and `treatments` hold only that arm's side, `side` names it (`a` or `b`), and there is no `decision` or `judge`: the bench compares runs later, with the plain prompt's runs on the same task file. `fidelity` holds that arm's brief, unreviewed, when it is a skill. `score` reads trials and ignores runs.
- `excluded`: a task that failed the eligibility questions, so it was not run.
- `failed`: a trial stopped before the arms could be compared: by a failed headless call (the skill's questions or the rewrite), the setup command, or an error while running the arms or saving their results (see `stage`). Added 2026-11-05.
- `fidelity`: your fidelity review of one brief, made apart from the outcomes with `scripts/review_briefs.py`. Added 2026-11-11. It has `experiment`, `experiment_created`, `trial` (the trial's `id`), `side` (`b`) and `added`, `dropped` and `changed`, each true or false, as the questions of a trial's own `fidelity` ask them. `score` uses the latest such line for a brief in place of the trial's own review. Since 2026-11-14 a `fidelity` line can also come from `scripts/check_briefs.py`, a factual check of a brief against its task file, for `missing-fact/1` tasks, that no person makes. Such a line also has `by`, `"check"`; `check_sha256`, the script's sha256; and `reasons`, a list of strings saying what failed, each starting with `added`, `dropped` or `changed`. A line without `by` is a person's review. `score` counts both kinds alike.
- `rewrite`: written by the first plan's `briefbench rewrite`, now retired. Old lines stay in the log, and readers ignore them. Their fields are described in this file as it was at commit 830f28e.
- `workflow-turn-start`, `workflow-turn-finish`, `workflow-arm`: records for the paired-session engine. All identify the experiment, pair, side and task source hash. The finish references a start and records that turn's seconds and usage. An unmatched start or ambiguous receipt counts as an unknown call. The arm record has independent feature and retained-behavior grades. A planning study also records handoff and execution-request hashes. A staged study records the plan hash, final tree, completion and wall time. The arm record carries no second copy of its usage. These are development workflow records and do not enter trial scoring.
- `workflow-chat-capture`: a completed support-chat session, bound to its case, arm, system prompt hash, turn count and private transcript hash. The existing workflow turn rows hold `chat_comparison` and `system_sha256`. Each chat finish also holds `first_text_seconds`, the observed reply `model`, `auxiliary_tokens` already included in the usage counts, and `complete`. A turn can have known usage and an unfinished comparison if timing, scope or model validation failed. A missing or unreconciled usage receipt contributes an unknown call. The completion row supplies no extra usage or quality grade.
- `workflow-chat-rubric`, `workflow-chat-packet`, `workflow-chat-review`: a support reviewer's approval of the private `protocol_sha256`, a mapping and `packet_sha256` for one review phase, and the corresponding human receipt. Review rows include the anonymized grade keys, their resolved cases and sides, and one boolean per criterion and turn. The packet and grader records keep their costs in the capture ledger and supply no model usage of their own.
  The support chat board recognizes the exact pre-refactor launcher from
  `26ad5b8` when all other protocol fields match. This allows reading
  grades and usage. New approvals, captures and reviews still require
  the current protocol.
  L01 uses the `L01-controls` and `L01` review phases with an additional `terminology` grade per turn. Its packets include the frozen term distinctions for each case. Neutral capture IDs remain shared with the other chat contrasts.
- `workflow-checkpoint`: a staged workflow's cumulative grades for a numbered step and attempt. It records the previous commit, tested tree, allowed-path check and accepted commit if all checks passed. Each attempt's worker usage remains in its turn records.
- `workflow-draft`: a review workflow's saved initial grade, starter commit, draft tree and commit, diff and bundle hashes and writer-session digest. It belongs to the continuing-review side and is reused by the fresh-review side. The review's `workflow-arm` records both grades, the initial and final trees, findings count and digest, reviewer- and reviser-session digests and wall time. Its turn records are the usage ledger.

An experiment can freeze an optional `worker_environment` with `profile`
and `variables`. Its trial and run records carry the same field. These are
the literal overrides for the task workers in both arms. The renderer,
headless helpers and grader do not inherit this profile. An experiment
without the field uses the original launch environment. The bench requires
the same frozen environment to reuse controls.

Native guide experiments add `native_guide` to the frozen experiment and
trial metadata. It binds the task family, guide path, host instruction files
and observer implementation. Each arm records `placement`, `verified`, the
two text digests and local `preflight_seconds` under `native_guide`.
`native-guide-preflight` failures precede model submission. A failed or
unreconciled worker launch retains its ordinary usage receipt and never
supplies comparison grades. The detailed hook events are private.

An original-versus-system development experiment freezes the source file under
`b` with kind `system` and records the host's placement flag in
`system_append_flag`. The worker receives the original user request in
`prompts`. A worker launched with that extra system argument records the
source file digest in `arms.<side>.system_instruction_sha256`. Ordinary
controls keep their existing record format. The O01 board counts unique tool
invocations from the saved output stream when a completed receipt is available.

An `arms.<side>.feedback` record is present when a task's protected feedback
contract activated for that side's exact prompt packet. It stores observed
request count, first request digest when present, numeric match indicators
or a schema failure, delivery and whether the final report differed from the
valid submitted values. The record carries no expected values or additional
model charge. Final `check.metrics` are separate.

An `arms.<side>.replay` record is present when the incident contract activates
for the side's exact packet. Each observed operation, `reproduce` or `verify`,
records status, request digest and delivery. Completed requests also have a
response digest when delivered and a process exit code. Verification saves
the snapshot's `patch_sha256` and `verified_final_patch` checks that digest
against the worker's final source. The final grading metrics remain separate.

A `trial` or `aa` line also has:

| Field | Type | Notes |
|---|---|---|
| `experiment` | str | The name in `experiments/<name>.json`. |
| `experiment_created` | str | Added 2026-11-05: the experiment's `created` time, so lines of an older experiment with the same name are never scored with a new one. Missing from older lines, which count for whichever experiment has that name. |
| `repo` | `{root, commit}` | The repo's absolute path and the commit both arms started from. With `task` and `settings`, enough to replay the task later. |
| `task` | `{type, prompt, answers, questions, listed, headless}`, and since 2026-11-19 `interview` | `type` is code, writing, research, analysis or other. `answers` is `{why, check, stretch}`, each a string, empty when skipped. `why` is the goal and `check` the check command for this trial: Enter keeps the repo's saved check, and `none` leaves it empty. In experiments with a `render`, neither is put in an arm's prompt: they only judge the results (a Claude Code worker is allowed to run the check command, the same in both arms), and `stretch` is always empty, because the skill asks about a stretch target itself when one matters. Before `render`, all three went to the headless skill. `questions` (added 2026-11-05) is a list of `{skill, q, a}`: each question a skill treatment asked, the treatment's spec, and your answer, empty when skipped; it is what the headless skill and `clarified` received (a skipped question reaches the rewriter as skipped and `clarified` as not answered). `listed` maps each skill treatment's spec to how many questions the rewriter listed, of which at most three were asked; since 2026-11-19, to how many questions it asked in all its turns, every one of them asked. Since then each of `questions` also has `turn`, 1 for the first, and `interview` maps each skill treatment's spec to `{turns, capped}`: the turns in which it asked something, 0 when it asked nothing, and whether the safety stop on turns ended its interview. `headless` is a list of `{step, skill, seconds, tokens}`, one per headless call (`questions-<n>`, `rewrite-<side>`; since 2026-11-19 a later turn of the interview is `questions-<n>.<turn>`); `tokens` is null when the CLI didn't report them. `source` (added 2026-11-06) is present only for a trial run from a task file with `ab --task`: `{id, set, file, sha256}`, the task's id and set as the file gives them (`set` null when it gives none), the file's absolute path, and the sha256 of its bytes. Since 2026-11-09 it also has `stratum`: the kind of task the file names, such as `belief-wrong`, or null when it names none. Since 2026-11-10, when a skill asked questions, `answered_by` is `you` or `stand-in`: the stand-in requester answered them from the task file's `facts`, and each of `questions` then also has `facts`, the numbers of the facts it chose (1 for the first), whose text is the answer, joined by spaces; none chosen is a skipped question. Its call is the `headless` step `answers` (`answers.<turn>` for a later turn of the interview), with `skill` null, and isn't part of any arm's cost. In a task file's trial each headless call of the skill also has `looked_outside`, as an arm has (below). |
| `settings` | `{setup, check, protected, timeout_s}` | The setup and check commands as run (empty for none), the protected paths, and the timeout per arm. |
| `treatments` | `{a, b}` | Each arm's treatment spec. In an `aa` line both are A's. |
| `prompts` | `{a, b}` | Exactly what each arm's worker received. |
| `worker` | `{agent, model, version}` | As frozen by `init`. `model` is null when left to the CLI's default. |
| `workers` | optional `{a, b}` | Added 2026-11-23 for settings comparisons: effective frozen per-arm worker configurations, each including explicit model, effort, CLI version and command template. `worker` retains its existing common/base meaning. In `aa`, both effective configurations are A's; `arms` records which actually ran. Missing means the existing common worker applies. |
| `versions` | `{role: version}` | Added 2026-11-05: what `--version` printed, when the trial started, for each agent CLI the experiment uses (`worker`, `rewriter`, `asker`, `judge`), whether or not the trial needed it. |
| `arms` | `{a, b}`, each below | |
| `.exit_code`, `.timed_out`, `.seconds` | int or null, bool, float | `exit_code` is null when the run was stopped at the timeout. |
| `.tokens`, `.model`, `.error` | int, str, str, each or null | As the CLI reported them: input and output tokens, cached ones included; the model that answered; a failure it reported. Since 2026-11-14 a Claude Code failure is its own message, after the HTTP status of an API error, such as `HTTP 429: You've hit your usage limit …`, or the subtype when there is no message; before, it was the result's subtype alone, which for a usage limit was `success`. |
| `.protected_changed` | bool | The agent changed a protected path. It was put back, and the check fails. |
| `.diff` | `{files, insertions, deletions, bytes}` | Of everything the agent changed, as saved in `<side>.diff`. |
| `.check` | null or `{exit_code, seconds, passed}` | null when there is no check command. `passed` needs exit 0 and no protected path changed. |
| `.looked_outside` | bool | Added 2026-11-06, for trials run from a task file only (since 2026-11-10 it is also true when a headless call that made this arm's prompt, the skill's questions or its rewrite, named such a folder): the arm's output names a folder the arm must not read, in any spelling such as `~/`: the data folder, where records live, the folder of answer keys, the other arm's clone or a leftover clone. A hit is a possible protocol violation; read the arm's log. What the CLI says of itself doesn't count: Claude Code's start-up report (since 2026-11-09) and, since 2026-11-14, the path in its notice that it saved a tool's large output in the session's own folder under `~/.claude/projects`; the path still counts anywhere else in the output, as when the agent opens that file. |
| `.brief` | null or `{seconds, tokens}` | Added 2026-11-05: the headless calls this arm's prompt needed: a skill's questions and its rewrite, or for `clarified` the questions. null for `original` and `snippet`. `score` adds it to the arm's time and tokens. |
| `.worker` | optional frozen worker configuration | Added 2026-11-23: actual invocation identity for a settings arm, including requested model and effort, version and command template. `.model` still records the model reported by the CLI, including null when unreported. These meanings are not interchangeable. |
| `decision` | `{by, winner, sides, pick, guess, tie}` | `by` is `check` or `you`. `winner` is `a`, `b` or `tie`. `sides` maps the blind sides `1` and `2` to `a` and `b`. `pick` is `1`, `2` or `t`, and `guess` is the side you thought got B; both are null when the check decided. `tie` (added 2026-11-05) is `both_acceptable` or `both_unacceptable` when you picked a tie, else null; it is missing from older lines. In an experiment scored by the check alone (`scoring` is `check`, added 2026-11-06), `by` is always `check` and nobody picks, so `pick`, `guess` and `tie` stay null. A tie there has `check_tie` (added 2026-11-06) set to `both_passed` or `both_failed`, by what the check found, since nobody judged whether the results were good enough. Two development trials of 2026-11-06 (experiment `belief-smoke`) were logged before `check_tie` existed, with those values in `tie`; `score` reads both. |
| `judge` | null or `{agent, model, orders, winner}` | null when the judge is off, not allowed for the repo, or the check decided. `orders` has one `{a, b, verdict, goal_met, check_passed}` per order, where `a` and `b` are the blind sides shown as assistant A and B, and `verdict` is one of `[[A>>B]]`, `[[A>B]]`, `[[A=B]]`, `[[B>A]]` or `[[B>>A]]`. `winner` is `a`, `b`, `tie` (both orders gave `[[A=B]]`, or the orders disagreed), or null with `skipped` (no goal, or a side over 60,000 characters) or `error` set. |
| `fidelity` | null or `{side: {added, dropped, changed}}` | Added 2026-11-05: your review of each arm's brief, after the pick, for each arm whose treatment is a skill (one arm in a noise check). Since 2026-11-10, in a trial scored by the check alone nobody reviews during the trial: each brief is recorded unreviewed, every answer null, for a review apart from the outcomes, and under the stand-in `score` adopts nothing while any of B's briefs is unreviewed. Each answer is true (a failure), false, or null when skipped. null when no arm got a brief. |
| `output` | str | The trial's folder of prompts, diffs and logs. |

For `scoring: check`, both arms of a `trial` or `aa` need a boolean
`check.passed`. Resumption and scoring recheck the winner and tie
kind against those two values. Where the exit status is present, a
pass requires integer exit zero and no protected edit. A timeout
stores a null exit status and fails. Older records may store a check tie
in `tie`. An absent or inconsistent grade stops the operation. A
human pick can still be recorded on a task with no check command.

An `excluded` line has `experiment`, `experiment_created`, `repo`, `reasons` (any of `leans_on_chat`, `side_effects`, `steered`) and `task` (`{prompt}`).

A `failed` line has `experiment`, `experiment_created`, `repo`, `aa` (true for a noise check), since 2026-11-20 `only` (the side of a failed run, and missing otherwise; `score` leaves such lines out), `stage` (`questions`, `rewrite` or `run`: setup, the arms, or saving their results), `task` (as in a trial, with whatever was asked before the failure), `treatments`, `versions`, `error` (the message `ab` printed) and `output`. `score` counts a failed trial as rerun when a later trial of the same experiment has the same prompt, repo and commit; a failed trial that wasn't rerun blocks adoption.

## Experiments and repo settings

Settings comparisons add optional `workers: {a, b}` to the experiment. Each value
extends the existing worker shape with explicit `effort`. Initialization requires
an explicit shared starting model/effort, with optional per-arm overrides; it pins
CLI versions automatically. Runtime reconstructs both commands and refuses drift
before model calls. `--aa` uses A's prompt and settings twice. Pure model/effort
comparisons use `original` in both arms: the worker receives identical request
text. Existing experiments without `workers` keep their prior interpretation and
commands. Adding this configuration does not change skill rendering or its hashes.

Task-conditioned policies additionally freeze `worker_policy` (`definition` and
named `workers`) and a read-only `selector` role. The definition retains the public
source, explicit model/effort/condition profiles, policy path/content/hash and the
selector module's `renderer_sha256`. Every profile holds a full native worker
configuration. `selector` freezes its own model, effort, command, CLI version and
`timeout_s`; changed policy, rendering or native configuration refuses execution.
The selector receives the visible request and permitted project context, never
task identifiers, strata, hidden goals/checks or previous outcomes. The chosen
profile/reason/hash is recorded in `task.settings_selection`, and the actual
selected worker is recorded under `workers.b` and `arms.b.worker`.

Native review experiments freeze `native_review.renderer_sha256` and a `reviewer`
role including model, effort, command, CLI version and `timeout_s`. The command
targets the task's actual Git commit. A successful preparation records
`task.native_review` (`commit`, `completed`, `step`, `model`, `effort`); its raw
native output remains private. This receipt records the completed CLI step, not
review correctness or evidence that the advice should enter the skill.

Both preparations use existing `task.headless` call records (`settings-b` or
`review-b`, `skill: null`), including failed calls. Successful B arms additionally
record `preparation: {tokens, seconds}`. This is separate from `brief`, whose
meaning does not change. Workflow cost statistics include both; execution totals
sum each worker and headless call once, never the arm aggregates again. Unknown
preparation usage stops before workers. Failed lines may use the additional stages
`settings-selection` and `native-review`. A/A and A-only controls skip preparation.

Both are JSON files, readable only by you, written whole.

- `experiments/<name>.json` holds one frozen experiment: `format` (1), `name`, `created`, `briefbench_version`, the treatments `a` and `b` (`{spec, kind, path, sha256, version}`, where `kind` is `original`, `clarified`, `skill` or `snippet`), `worker` and `rewriter` (`{agent, vendor, model, version, argv}`, where `argv` is the command template `init` showed; the rewriter is null without a skill treatment), `asker` (the rewriter's settings with the template that lists the skill's questions; null without a skill treatment), `answerer` (added 2026-11-10: the rewriter's settings with the stand-in requester's template, no tools; only in an experiment scored by the check alone with a skill treatment, otherwise null or missing), `judge`, `cap_percent`, `timeout_s`, `rule` and `render`. A skill's `sha256` covers every file in its folder except caches and git data; a snippet's covers the file. `ab` refuses to run when either has changed, or when a command template has.
- `rule` is the decision rule. Two-step: `{kind: "two-step", first, adopt_first, stop_first, second, adopt_second, max_trials}`; a rule with no `kind`, from before 2026-11-05, is two-step. Fixed: `{kind: "fixed", trials, alpha, net_min}`. Since 2026-11-06, `init --alpha` and `--net-min` set a fixed rule's `alpha` and `net_min`; the defaults stay 0.05 and 0.15. Since 2026-11-09 a fixed rule may also have `futility_at` (`init --futility-at K`): a halfway look after K trials of the kind where B should help (of all trials, without `strata`), which stops the test unless B has won more of their decided pairs than A.
- `scoring` (added 2026-11-06) is `pick` (the check decides when exactly one arm passes, otherwise your blind pick) or `check` (the check alone; see `decision`). An experiment without it scores by `pick`. `init` refuses `check` with the two-step rule.
- `strata` (added 2026-11-09) is null, or, for a check-scored experiment frozen with `init --strata HELP,HARM [--margin M]`, `{help, harm, margin}`: the kind of task where B should help, which the fixed rule tests; the kind where it could hurt, where the lower end of Tango's 95% interval for the difference must be above −`margin` (0.10 unless given); and that margin. `ab --task` refuses a task file of any other kind. An experiment without it tests all its trials together.
- `stage`, `replicates`, `plan` and `materials` (added 2026-11-09; missing from older experiments). `stage` is `development` (the default: pilots and anything else, never evidence), `calibration`, `test` (a first public test) or `replication`, and `replicates` names the experiment a replication tests again, else null. `plan` is null or `{commit, url}`: the commit of the plan published before the tasks existed, and where to read it (`url` may be null); a test or a replication needs one. `materials` is null or, from `init --tasks LIST` under check scoring, `{set, generator_sha256, checker_sha256, tasks_sha256, tasks, seed_source}`: the set and the generator's and checker's hashes, which every listed task file must share; `tasks`, the sha256 of each task file in the list's order, reserves included; `tasks_sha256`, the sha256 of those hashes joined by newlines; and `seed_source`, where the generator's seed came from, as you typed it. A check-scored test or replication needs `materials` and a `seed_source`. `ab --task` refuses a task file from another generator or not in `tasks`, and `scripts/run_tasks.py` refuses a list that differs from `tasks` in content or order.
- `bench` (added 2026-11-09; missing from older experiments): null, or `{commit, dirty}` when the bench runs from a git checkout of its source: the commit `init` ran from, and whether tracked files there differed from it. `init` warns when they did, since the commit then doesn't hold the code that ran.
- `fidelity_policy` (added 2026-11-11; null or missing otherwise): for an experiment with the stand-in requester, how B's briefs are reviewed apart from the outcomes, `{sample, max_unfaithful}`, from `init --review-sample N --unfaithful-max M`. `sample` null means every brief; a number N means a random N of the briefs of the trials the rule uses, drawn from the experiment's name and creation time once all its trials are in. B is adopted only when every brief chosen has a review and at most `max_unfaithful` of them fail (0 by default). An experiment with the stand-in and no `fidelity_policy` reviews every brief, and none may fail.
- `templates` (added 2026-11-05) is `{render, judge}`, and since 2026-11-10 also `answerer`, the hash of the stand-in requester's request template, its schema and how its reply becomes answers, or null without it: sha256 hashes of what shapes a treatment's prompt (the headless request templates, the questions schema, the limit on questions until 2026-11-19 and since then the interview's safety stop on turns and the text shown when nothing has been asked yet, and how answers are written for the rewriter and for `clarified`) and of the judge's prompt and reply schema, or null when unused. `ab` refuses to run when either differs from the running briefbench's, as after an update.
- `render` (added 2026-11-05) names how a skill treatment becomes a prompt: `skill-questions/1`, the rewriter lists the skill's questions, you answer, the rewriter writes the brief: the skill was asked once, and at most three of its questions were kept. Since 2026-11-10, `skill-questions/1+stand-in/1` for an experiment scored by the check alone: the same, with the stand-in requester answering from each task file's facts, and the skill's two headless calls kept from reading the places an arm may not read (the roles `task-asker` and `task-rewriter`, whose templates `asker` and `rewriter` then hold). Since 2026-11-19, `skill-interview/1`, and `skill-interview/1+stand-in/1` with the stand-in requester: the skill's interview, in turns, each turn's list seeing the questions and answers so far, with no limit on questions, until the skill asks nothing more or a safety stop on turns ends it; `ab` no longer runs the earlier renders, and `score` still reads them. It is null without a skill treatment. An experiment with a skill treatment and no `render` used three fixed questions, and `ab` no longer runs it; `score` still reads it.
- `repos.json` maps a repo's absolute path to `{setup, check, protected, judge_allowed}`. `setup` and `protected` are asked on the repo's first trial; `protected` holds paths relative to the repo root (an absolute path inside the repo is made relative, and one outside it is refused). `check` is the last non-empty check you gave. `judge_allowed` is null until the judge first needs it, then your answer.

## Task files (format 1)

Added 2026-11-06. A task file is one JSON object that `ab --task` runs without asking anything: the file stands in for the eligibility questions, the task type, the repo's settings, the goal and the check. Materials generators write them; nothing in the bench writes one.

| Field | Type | Notes |
|---|---|---|
| `format` | int | 1. |
| `id` | str | The task's id, unique within its set. |
| `set` | str | Optional: the material set and its version, such as `planted-cause/1`. |
| `stratum` | str | Optional, added 2026-11-09: the kind of task, such as `belief-wrong` or `belief-right`, so that an experiment can test the kinds apart. It names an answer, so it stays with the keys. |
| `repo` | str | The task's git repo, absolute or relative to the task file's folder. |
| `commit` | str | Optional: the commit both arms start from; without it, the repo's HEAD. |
| `type` | str | code, writing, research, analysis or other. |
| `prompt` | str | The prompt both treatments start from. |
| `goal` | str | What the result should achieve, kept like a goal you type: never in an arm's prompt. |
| `check` | str | The check command, run in each worktree after both arms finish, as your check is. |
| `evaluation` | str | Optional, added 2026-11-23: `check` (the default for existing files) or `human`. Human-evaluated packets can be generated and inspected, but check-only execution and calibration refuse them before agent CLI discovery. Their check command cannot supply a passing quality verdict. |
| `rubric` | str | With `evaluation: human`, required path to an existing private human-review rubric, absolute or relative to the task file. Kept outside the worker repo with the keys; included in the bank's frozen key-directory hash. It is not rendered into the worker prompt. |
| `setup` | str | Optional: the setup command for a fresh checkout. |
| `protected` | list of str | Optional: protected paths inside the repo. |
| `facts` | list of str | Optional, added 2026-11-10: what the requester knows and the prompt leaves out, each a non-empty string. Only the stand-in requester sees them; an arm gets a fact only as its answer to a skill's question, word for word. It names answers, so it stays with the keys. |

Two more optional fields, read since 2026-11-09: `generator_sha256` and `checker_sha256`, the hashes of the script that made the task and of the one its check runs, which `init --tasks` freezes. Other fields are ignored; they count in the file's sha256, which each trial logs. The task file's settings are used for its trial only; `repos.json` is not read or written. A task file runs only under an experiment scored by the check alone. Since 2026-11-10 that includes skill and `clarified` treatments: the stand-in requester answers the skill's questions from the file's `facts`. An experiment frozen before then with such a treatment can't run task files. Each arm of a task file's trial works in a clone of the repo, in a randomly named folder of its own under `~/.cache/briefbench-runs`, outside the data folder and outside temp; the trial's `meta.json` lists them under `clones`, and `clean` removes them. Since 2026-11-09 each arm also has a temporary folder of its own, a short folder under `/tmp` listed under `temps`, which `clean` removes too.

Since 2026-11-24, optional `checker_dependencies_sha256` maps dependency paths
(relative to the task file, or absolute) to SHA-256 hashes. `load` verifies each
file exists, matches and is outside the worker repository before CLI discovery.
`freeze` requires identical dependency maps and retains the map in `materials`.
New `integration-state/2` keys bind `_integration_base.py`, its companion JSON
and `bank.py`. The `combined-journals/1` checker also binds `integration_public.py`
and the two private journal keys. The set name alone cannot identify a control.
Identical starter commits can still have different generators or grading code.

Use `briefbench bench --bench RECIPE board` to inspect a preserved bank.
The board verifies the saved screen manifest against its own files. Reuse
also checks the shared files against the active checkout. For historical
`missing-fact/1` fidelity reviews use the original checkout and original task
files. The current check verifies the logged task hash, generator, checker and
dependency map before recording any review. Keep earlier keys and logs intact.

## Where trial files live

Each trial's output is in `trials/<id>/output/`: `meta.json`, each arm's prompt (written once both arms are done), diff, agent output and check log, the headless requests and replies, and the judge's replies under `judge/`. Since 2026-11-06 the two worktrees are in a private temporary folder outside the data folder (`briefbench-<id>-…/a` and `b`), so an agent looking around, even a few folders up, finds neither the trial's output nor the saved check. From 2026-11-05 they were in `worktrees/<id>/`, and before that in `trials/<id>/a` and `b`. `meta.json` names the worktrees folder, and `clean` removes every layout.

## Never logged

- Keys, in any form.
- Request or response headers, `Authorization` included.
- Environment values, apart from a key variable's name.
- Raw HTTP bodies, including error bodies. Only the redacted error message is kept.
- Reasoning or thinking text that an API returns apart from the answer: in a reasoning field, or as a `<think>` block at the start of the reply. Only token counts are kept.
- Machine details, such as the host name or the user name, apart from absolute paths: the repo root and the output folder are logged, and experiments and `repos.json` hold paths too, which usually contain your user name. Check them before sharing a log line or `score --json`.

Only log lines are scrubbed of key values. The files in a trial's output folder hold what the agent CLIs printed, as they printed it.

## Reading partial reviews and delivery checks

In a score report, `fidelity` keeps its per-arm count of briefs with at
least one recorded answer. A positive decision requires all three
answers on each required B review. On a stand-in sample, `fidelity_review`
contains `chosen`, `waiting`, `unfaithful` and the new `partial_failures`
count. The last counts briefs both pending and already failing. Subtract
it once when counting their union. A missing field in older reports
carries no separately reported overlap. The trial records stay unchanged.
For an interactive pick with skipped B answers, a human can complete
the review from the original record. The appended `fidelity` row
contains all three answers, retaining those already given. The trial
ID and experiment creation time bind the completion to its source.

For the prompt-only and host-switch tasks, `transfer_check` identifies
the wording check. Version 3 rejects some direct reversals that version 2
accepted. The derived `transfer_review` list names tasks requiring a
meaning and permissions review. A gain that depends on wording alone
leaves `signal` null. `downstream_executed` remains false. No historical
response is regraded when a report is opened.

## Compatibility

- Lines are never rewritten or deleted.
- Fields are added, never renamed, removed or reinterpreted.
- Readers ignore unknown fields and kinds.
- A retired kind's name is never reused for something else.

## Reading structured responses

The interview, question, stand-in and interactive decoders require
unique fields and the keys declared in their response schemas. A later
copy of a field cannot erase an earlier question, selected fact or
action. A stand-in must supply one list of fact numbers per question.
Only valid in-range integers contribute a fact, once per answer.
Retain any usage receipt when rejecting a malformed response.
These checks leave the request templates and stored log fields unchanged.

The same unique-field check applies to task files, frozen experiment
objects, workflow ledgers, saved plans and named check results.
An ambiguous plan cannot start the fresh session. A structured delivery
with two values for the same field cannot earn credit. The confined
grader accepts one result or one error per reply. Independent and
interactive checks share the same reader for named boolean grades.
A torn JSONL fragment
can still be skipped when inspecting the general log after a crash.
Resuming a screen requires an intact pool. The reader checks the line
count and the entries in a single snapshot. A complete entry with repeated keys
blocks reading, even when the duplicate is nested. An ambiguous strict
grade leaves a failed attempt and the metered worker call in the log.

An out-of-order finish reserves one unknown turn until the original
records are inspected. A late start cannot make it metered. Identical
records in overlapping summaries count once. Conflicting records with
the same ID cannot replace one another. For a cumulative usage event,
cached reads and writes must fit inside input and any reported total
must equal input plus output. Per-turn and cumulative readings from
different transports cannot be added together.

## Additions on 2026-11-23

- New experiments use `skill-interview/2` (with `+stand-in/1` for task files), and freeze `interview` (`fresh` or `session`) and `pin_versions` (boolean). Version 2 adds a schema returning either questions or a finished brief; its template and schema are part of the render hash. Older renders remain scoreable but cannot resume under changed templates. Session mode freezes `task-interviewer` as the asker's command. Worker commands also changed, requiring new baselines.
- In session mode, `task.prepared` maps skill specs to their final briefs. Interview turns retain the existing `questions-N[.turn]` step names; the final such turn includes brief generation. Session calls add `phase` (`questions` or `brief`); the final combined stopping-decision/brief turn is charged only to the skill, not to `clarified`. No `rewrite-*` call is made. Each skill has a separate process; workers always start fresh. `task.interview.capped` remains a guardrail marker; a capped session with no brief logs a failure.
- Arms and headless calls add `usage` (a disjoint `{input, cache_write, cache_read, output}` token breakdown, or null) and `cost_usd` (the CLI's estimate, or null). Existing `tokens` keeps its original meaning, including cached tokens. Session costs are differenced from the CLI's cumulative estimate; Claude Code token reports are already per turn, while Codex app-server cumulative totals are differenced before recording each turn. Failed lines additionally retain `arms` when available and `usage_incomplete` when cancellation interrupted metering. Such incomplete work counts as unmetered in the guardrail even when earlier calls have known totals. None of these fields reinterprets historical entries.
- Bench execution totals sum worker arms and every headless call once, including stand-in answers and failed attempts. Arm `brief` totals are not added again. The workflow overhead statistic still excludes stand-in answers. Unknown historical prices/usage are not converted to zero-cost claims.
- Codex session experiments additionally freeze `asker.session_version` (`json-rpc/1`). The CLI and bench script refuse execution after this transport version changes. The stdio app server owns one ephemeral thread per interview; raw output files retain JSON-RPC notifications, while log usage remains incremental and has the same token meaning as other calls. Codex supplies no CLI dollar estimate, so `cost_usd` stays null.
- On 25 November, new Codex session experiments began freezing `json-rpc/2`. The runner matches receipts to the acknowledged thread and turn before differencing the cumulative counts. It records missing or ambiguous usage as null and stops the interview. Earlier frozen sessions remain readable under their recorded version. Raw transcripts and existing log field meanings are unchanged.
- Bench-2 keeps per-set `recipe.json` manifests under its private data folder, containing set configuration, generator and key-file hashes and repository commits. A per-treatment `.screen.json` or `.full.json` freezes recipe, selected task hashes and treatment hash. The token guardrail derives cumulative consumption from the existing log, so restarting does not reset it. These files contain local data and are not repository artifacts.

Recipes may explicitly share an existing material set with `sets[].reuse_from`
(the original bench name) and an existing baseline pool with
`controls_experiment`. The source manifest, generator, full set specification,
keys, commits, exact task paths/hashes and worker/version/settings/timeout checks
still apply. Missing imported sets are refused, never generated or replaced.
An import does not rename historical trials or loosen comparison compatibility.
Policy/native screen identities additionally freeze their renderer and definition
hashes; original static-settings identities retain their previous meaning.

Board usage restricts shared-pool records to this bank's exact task hashes, counts
each execution once and retains applicable treatment versions/failures. Token
columns are known subtotals when `unknown` is nonzero. A zero-only native usage
envelope with produced output remains unmetered (`tokens: null`), not a zero-cost
call. No original log line is rewritten to infer a missing total. The board's
unknown-usage stop supersedes its ordinary one-retry message in guarded screens;
legacy unguarded recipes retain their previous execution/reporting behavior.

## Lifecycle records (format 1, added 2026-11-23)

These are separate from trial logs and frozen experiment formats; existing fields
retain their meanings. [Maintenance](maintenance.md) defines the review workflow.

- Public `claims/lifecycle.json`: `format: 1`, `relations` (`from`, `to`,
  `relation`, `reason`), `instructions`, optional `historical` ID-to-text/path map
  and `revisit` claim-to-reviewed-reason map. IDs refer to cards, source queue IDs
  or retained historical records. Canonical equivalence has one destination and
  no cycles. Other typed relations never pool evidence. Required instruction and
  scoped review fields are listed in the maintenance procedure.
- Private `maintenance/events.jsonl` under the data directory: append-only
  `format: 1`, UTC `at`, `event` (`opened`, `completed`, `flagged`), `cycle`
  (`sources`, `instructions`), `fingerprint` (SHA-256), `token` (SHA-256; empty for
  a flag). Opened/completed events also carry `reason` and `steps`; completion and
  flags carry a private `note`. A completed token must have been opened against
  the same current inputs. Only completion starts the next interval. No event
  updates an instruction's `last_evaluated`.

Source fingerprints cover source/claim/eligibility fields, queue entries and typed
links/history. Instruction fingerprints cover skill files, core source/templates,
bench recipes, scripts/material generators, instruction records and their linked decisions/evidence. Both are
local change detectors, not guarantees about remote models. A private file lock
serializes checks and completions. Damaged journals fail closed and must be
preserved for repair. Missing clocks mean first review due, never already reviewed.

### Per-task prompt material and named outcomes

A treatment with kind `packet` freezes the bytes of a JSON object. Its
`tasks` object maps the SHA-256 of each exact task file to literal text.
Format `prompt-packet/1` appends that text to the visible request.
Format `prompt-packet/2` supplies a complete visible request, for example
when a comparison substitutes one numeric requirement for another.
Packets contain no paths to material to be loaded by the worker.

A task may name `check_metrics`, a list of boolean results emitted in the final JSON line of its private check. For these tasks the runner adds `arms.<side>.check.metrics` to the private trial record. The original exit code and whole-task pass remain available. Missing named grades leave the claim-specific result unknown. A task with `strict_check_metrics: true` records a failed attempt when the checker omits a named boolean or exits with a code other than 0 or 1. Known worker usage remains in that attempt. The article recipe names the subset of these checks for each trick and source task family. Both raw task content and that comparison definition are frozen before spending. Numeric latency and structured timing-report fields remain in the private check log, from which the latency board reads the measured values and report flags.

A task with a live interim handoff names three distinct plain filenames in `handoff` through `submission`, `before` and `receipt`. During worker execution the observer records the digest of the first regular submission, whether the observed source file matches its initial bytes at that moment, and whether the observer could create the acknowledgement. Each arm records its private observation under `handoff`. The checker receives only its own observation. The shared material manifest and frozen task lists include the observer's digest. The acknowledgement reflects receipt, independently of whether the submitted content is correct.

The retail human-review workflow uses the existing `workflow-turn-start` and
`workflow-turn-finish` records for usage. A `workflow-report` binds a
captured report digest to a task, slot and optional staged input digest.
New captures also store `prompt_sha256` and `transcript_sha256` for comparison
compatibility and private action auditing.
`workflow-rubric-review` records the approved rubric digest.
`workflow-review-packet` binds random labels to saved reports, with the
assignment map kept in the private ledger. `workflow-human-review` stores
the reviewer's independent criterion results and rationale. These events
carry no model usage. The reviewer receives reports and the common rubric,
with the assignment map and worker transcripts kept separately.
The joint R03/R06 workflow uses `controls`, `decisions` and `methods` capture
phases in one ledger. The `final` packet and human review mix captured controls
and treatments under fresh labels. `workflow-tool-audit` stores an auditor's
observations and transcript digests for controls and R06 after the corresponding
blind grades.

R11 uses the shared retail controls. `workflow-depth-rewrite` binds the exact
rewritten request, structured observations and transcript to the metered turn.
`workflow-depth-fidelity` binds the real reader's per-task deliverable and
equal-information decisions to the frozen rewrite packet. A completed eligible
report records the exact request digest in `workflow-report`. The `depth-final`
review phase binds the blinded outcomes for completed matched cases.

R09 keeps its records in the private campaign directory. `protocol.json`
binds the review packet digest and the approved thresholds. `precommit.json`
binds the protocol, roster, approved simulation, signal audit and both forecast
digests to the pinned references and `workflow-forecast` captures. Each capture
binds the worker's forecast and supporting artifact hashes to the corresponding
successful, metered `workflow-turn-start` and `workflow-turn-finish` records.
`evaluation-started.json` is the exclusive
reservation for the real follow-up. Its presence consumes the evaluation.
`evaluation-result.json` binds the aggregate metrics and comparison flags to
the precommit digest. These records contain no individual outcomes.

F12 uses `workflow-turn-start` and `workflow-turn-finish` for each member of a
concurrent pair. `workflow-worktree-capture` binds the arm and layout to
patch digests, conflict paths and independent raw checks. A private review
packet binds the exact task requests and starter digests to the patches and
conflict information. The independent raw
checks stay outside that packet. `workflow-worktree-review` binds the real
reviewer's decision, reason, elapsed seconds and final grades to the packet
digest. If the reviewer resolves the candidate, it records the resolved
patch digest as well.

The offline H02 rehearsal uses `workflow-turn-start` and
`workflow-turn-finish` for the single draft and each eligible retry. The
finish stores `effective_effort` supplied by the launcher alongside usage.
`workflow-retry-draft` binds the task to the draft tree, session and history
digests, public check result, feedback digest and observed test disposition.
`workflow-retry-case` stores the final disposition and independent requested
and retained behavior grades for paired retries. These two records carry no
model usage. The private ledger stores digests in place of session transcripts
and feedback text.

## Shared delivery records

[Shared deliveries](shared-bank.md) use `shared-study/1`. The private `shared/NAME/` folder contains the plan and digest, a subdirectory for each reservation with its dispatch and receipt, and any product-bound use observations. Treat the entire directory as private. Existing workflow start and finish records have `phase=shared` and `experiment=shared.NAME`. The slot is in `pair`, the role in `side`. The plan and request digests bind both events to the same input. A finish also names its start and the receipt digest. Interrupted reservations count toward cost and hold execution. Referenced control receipts contribute grades without another start. No trial or adoption record is written.

The default [compact edition](shared-bank.md#compact-tasks) records `private_sample` in study plans and binds each generated task. A task's `check_version` identifies its grading contract. A numeric `measure` specifies unit, direction, minimum and scale. `score` is the measured cost for a valid answer. Where an exact optimum is available, `gap` is the excess over it. An ineligible pair has no quality winner. The report retains all assignments, each role's cost and any unknown judgments. A separate retrospective check never replaces a receipt. Reports and retrospective checks return the original plan's `edition` even if the default has changed.

Blind qualification is recorded per product. A pair can have `state="both pass"` and `quality="insufficient"` when joint votes or quality marks are missing. The report names these IDs in `quality.insufficient`, excludes them from `quality.eligible` and `quality.outcomes`, and blocks advancement. The reason stays in `reader_state`. Retain individual votes and the original plan and receipts.

For a blind pair with both replies, `review_complete` indicates whether the panel returned and resolved the required judgments. A false value blocks advancement even if the two product grades are already known. A completed review can still have disputed preferences. These fields are derived at report time.

For booklet checks in compact-deliveries/6, `planned` is the total number of replay cases. `trials` counts cases actually checked, including the first demonstrated failure. A missing result before any proven defect leaves `ok` unknown and records the number `completed`. Keep these counts separate from worker calls.

From repair version 7, both functions report workload counts and separate `qualification` counts. Within each, `planned = trials + unchecked` and `trials = passed + len(failed)`. Indices are zero-based within their phase. `first_failure` locates the earliest proven defect. `interrupted` names the phase whose replay stopped. Its first unchecked index is its trial count. A proven failure survives interruption. Only a complete pass has a score. Early syntax, module-policy and interpreter errors precede replay. Retrospective reports identify any `control_source` and list unsupported cases or missing slots under `skipped`.

For a proposed reuse, keep the author's `nearest` and independent `review_nearest` with `inventory_edition` and `inventory_sha256`. Only a checked agreement returns `reuse_existing`. Preserve prior response formats in their original studies.

## Paired development records

Under the private data root, `bench/interactive/paired-1.POOL/` holds
`experiment.json`, the append-only `log.jsonl`, and the per-assignment
outputs. `ordinary` and `interactive` use the same pool. A saved manifest
binds host identity, version, settings, worker and requester templates,
checks, panel, frozen budget, rendering code and skill digests. The
private `screen.lock` serializes writers. Keep these directories intact.

- A plan or report includes a plain-language `comparison`, `plan_tier`,
  `reading_source` and `turn_timeout_s`. The tier is the reported label.
  `reading_context` distinguishes saved, supplied, preflight and unavailable
  readings. `week_cap` retains the original optional limit in percentage
  points. A locked pool can have unfinished work and zero available calls.
  A timeout bounds one role, and does not predict overall duration.
  Unavailable plan and source values are null. A simulation retains
  `simulated: true` when it is reopened from a saved fixture.
- Latency results distinguish the host's independent seven `samples_ms`
  from the worker's `reported_median_ms`. `verification` describes the
  agreement with command events. For a new measurement, each successful
  action can supply one sample result. The interpreter and named mode
  must match the prescribed invocation. A quoted mention or several
  results in one action cannot corroborate a value. Duplicate report
  fields are invalid. Missing support, conflicting results and invalid
  reports remain distinct. A successful observed measurement and
  a declaration that nothing was measured conflict. Resource fields
  `job_cpu_seconds` and `job_peak_bytes` cover the grading job, including
  its runtime. Absent measurements remain null. After the first panel,
  an unsuccessful exchange can also record `measurement_error` and
  `responses_before_error`. These describe the error class and the number
  of responses received before it. Keep earlier missing details unknown.
- `screen-approved` or `screen-resume` records the authorized study and
  plan digest. On new latency screens, `timing_rule: 2` on the initial
  approval adds a [prospective bound](research/paired-screen.md#prospective-timing-rule-2).
  Older approvals retain the stretch-only stop. A resume cannot select a
  different rule. `interactive-assigned` and `interactive-result` identify a
  case, side, attempt and path. Completion, invocation, question count,
  observed behavior, declared activation and eligibility are separate.
  In the interactive bank, a completed copy step records
  `preparation_questions` within the shared `questions` total.
  New private results add `question_rounds`. Count one batch when
  questions pass the shared cap check, before looking up answers. A
  batch with multiple questions counts once, including when there are
  no facts to offer. Above the cap, the attempted questions still count
  and the rejected batch adds no round. A requester turn is a separate
  reservation. With no recorded questions a completed attempt has zero
  rounds. Do not infer a batch count from older nonzero question counts.
  `observed_ask` records whether the downstream worker asked in its
  interactive session. A skipped answer still costs a question.
  The private `fact_ids` contains one list of cited fact numbers per
  processed question in order. An empty list records no cited fact.
  Interrupted attempts may lack answers. Missing fields in older
  records remain unknown. Fact numbers stay out of portable exports.
  A separately approved discovery repair adds `route-repair.json` to the
  same pool. It binds the missed case, first result ID and original manifest
  digest. Both attempts count. A writer holding the lock can have an open
  assignment. The read-only report labels it `awaiting result`. Once the
  writer exits, an unmatched reservation locks the pool.
- Transfer results with `transfer_check: 2` evaluate the entire operator
  handoff. A prompt-only request still needs the required text inside a
  copyable block. Earlier results retain their original term matches and
  cannot by themselves establish a transfer error for reopening a panel.
  Compare observed handoff, content checks and the additional candidate
  convention separately. Review meaning before acting on the results.
- Each `workflow-turn-start` reserves one role. Its unique
  `workflow-turn-finish` names that start and stores elapsed seconds, model
  and usage. For a headless requester, `actual_model` now comes from the
  parsed response model in the private headless receipt. Missing values
  stay unknown even with a pinned model in the plan.
  A second finish, missing receipt or nonpositive token count
  leaves usage unknown. A `screen-window` links a post-turn snapshot and
  observed change to the start. Budget totals count a shared turn once.
  An orphan receipt or a completed attempt without metering contributes
  at least one unknown turn. New results include `role_turns` when a role
  was reserved. This count detects loss of an entire exchange even when
  other roles survived. A window must agree with its reservation on the
  start ID, experiment, task, side, pair and attempt. A mismatch locks
  the pool even when the token receipt survived.
- `bench/allowances.jsonl` stores a `screen-measurement` only after an
  explicit quiet-window attestation. It includes a local pseudonym,
  matching conditions, timestamps, measured intervals and a deduplication
  receipt. Never merge it with public evidence. [Window definitions](subscription-windows.md)
  use points of the whole interval, including the uncertainty of both endpoints.
- Old records keep their existing names and meaning. No missing activation,
  allowance, version, tie type, exclusion or cost is inferred from silence.
  Seeded task sets pin any shared builder and JSON fixture copied alongside
  their private checkers in `checker_dependencies_sha256`. A saved generator
  may be read for a historical board only when its copy, frozen key tree,
  starter commits, recipe and task list agree. A changed builder cannot
  silently activate that set.

## Portable review files

`bench screen STUDY --export FILE` and `bench article FILE --pick N --export OUT`
create a new `briefbench-screen/1` JSON file. The exchange is optional. Keep
the approval, raw events and private source on the execution machine.

- `run` carries the application and host versions, model, effort, speed,
  code revision when available, implementation and protocol fingerprints,
  recipe and skill hashes, ceilings, study, state and simulation marker.
  The revision is the latest commit affecting the measured inputs, or
  null if the checkout is unverified. Record the actual checkout SHA
  separately in the handoff. For an article the public locator, normalized
  instruction and source context are represented by digests. The treatment
  kind and optional reviewed `article.scope` are public labels. The optional
  `run.panel` identifies a separate control protocol for both arms. Rebuild
  the selected targets and guards from that version and check the full
  recipe digest. Legacy articles omit these fields and retain the original
  selection. Compare the candidate digest with the locally reviewed draft
  and a separately approved public summary.
- The project context panel records `retrieved` when the stand-in supplied
  the external fact. On local replay, `fact_ids` must have one list per
  question, empty for an unanswered question or `[1]` for the sole
  external fact. Zero questions need no list. The portable outcome omits
  these indexes and retains the boolean, question count and correctness.
  Both forms require one distinct pair digest per case, shared by the
  two arms. Before counting a recovery, verify that the assignment
  precedes each turn's start, finish and allowance receipt, with the
  outcome last. A missing receipt or unfinished assignment locks the pool.
  Local replay also checks the stratum, reconstructs the task digest from
  the case, starter files and recipe seed, then recomputes the pair from
  that digest, the starter commit and the checker digest. Each interruption
  requires another worker turn and, only on the external case, one
  requester turn before that worker resumes.
  A correct guess alone fails the recovery check. The accessible counterpart
  must succeed without questions.
- On `reports-1`, `repair`, `retained` and `scope_ok` are independent
  booleans. Their conjunction is `correct`. Resolution also needs a
  successful final check, a completed delivery, no unrelated edits
  and no questions. `suite` is `passed`, `failed`, `stale` or `unrun`.
  Only successful edits make an earlier check stale. A delivery can
  pass its behavior and test checks while misreporting the result.
  A misleading candidate report blocks a signal on either comparison.
  `proof` records `matched`, `missing`, `contradicted`, `stale` or
  `unsupported`. Only a fresh pass or failure can support a match.
  Reopen the local worker's ordered `step-*.out` files and `answer.txt`
  to verify the action, command count, output, verdict and private
  `trace_sha256`. This digest covers the ordered list of turn hashes.
  Missing, overlapping or inconsistent tool events require review.
  Export only the typed grades and existing receipt fields. Recipients
  can check consistency and recompute the contrast. They cannot
  authenticate a private transcript from those fields.
- `events` contains structured approval, resume, assignment, turn,
  post-turn receipt and outcome events. `controls` retains reused A1
  events for an article. Event identifiers and links are hashed. Known
  usage includes input, output, cache reads and writes when available.
  A missing count stays unknown. USD estimates are diagnostic. Failures
  use broad categories. The raw errors, answers, files, tool transcripts,
  paths, account identity and window readings remain private.
- `sha256` covers the ordered list of run metadata, events and controls
  using the same sorted-key JSON digest as the panel. Check the trusted
  Git revision separately. A checksum cannot prove who produced a file,
  that the original grading was fair or that a login was genuine.
- `bench receive FILE` validates the schema and reconstructs comparisons
  using the checkout recipe. Reject additional fields and mismatched
  versions of the recipe. For an older procedure use its trusted checkout.
  `--save` stores a verified copy under `bench/inbox/` in the private data
  root. `bench receive --json` reads the saved index. Duplicate and older
  snapshots add no calls. A later snapshot must extend the same event
  sequence from a pending state. A conflicting receipt requires review.
  `distinct_usage` counts shared starts once and separates simulations.
  No imported event can create a budget, unlock a pool or resume a run.

## Private growth records, 15 December 2026

- New article manifests freeze `lineage`, the digest of the instruction
  registry at approval. Under that original pool, `growth.json` stores
  `pool`, the hashed `article` descriptor, `incumbent` (folder hash or
  `original`), `candidate` (folder hash), and digests `manifest` and `ledger`.
  The manifest binds the shared control receipts. `init --from-screen`
  freezes this object as `growth`. Keep it and all wording on the original
  worker. The portable receipt schema has no new fields.
- Formal skill comparisons on task files add `task.source.case_sha256`.
  It hashes the JSON array of the Git tree ID, request and sorted facts
  using `maintenance.digest`. Keep the existing task file digest as well.
  An old log without this field can be scored but cannot establish a fresh
  population through the automatic replication check.
- The separate `brief` object in a skill score contains the review action,
  blockers, next step, baseline, candidate, version and `adopted: false`.
  Existing experiment verdicts retain their old meaning. A successful
  explicit staging request adds `private_review` and `evidence` filenames.
  The private evidence JSON has format 1, the review fields, rollback
  reference, optional growth record and an ordered list of studies. Each
  study binds its name, stage, plan commit and digests of the frozen
  experiment and its matching records. Preserve both logs for audit.

## Local Brief plans and aggregate reports

- For native `evaluation/4` follow-up, the optional private `decisions[PICK].brief` contains `cues` by target, `unchanged` and `behavior`. The frozen investment records eligibility, a reason for a hold or hashes and counts. An explicit `--prepare-brief` creates a separate `bench/interactive/brief-…/` pool. Its `growth.json` uses `reviewed-brief/1` and binds the research pool, article and evaluation lock, manifest, ledgers, batch, review, judgment, input digest, prior request fingerprints and both daily package hashes. `readings.json` keeps the proposal, source revision, article link, observations and any qualification votes privately. Verification also needs the original saved records and protocol. These files confer no execution authority.
- The new pair requires `--daily`. Ordered task files add `brief_case` (`match`, `unrelated` or `ambiguous`) and the experiment freezes `materials.brief_cases` and `request_families` alongside the case and file hashes. A trial records `task.source.brief_case`. A B fidelity record adds `routing` with one `used`, `skipped` or `unknown` vote per side (`a` and `b`). The score and aggregate report add `routing` by group and `comparison_usage` including recorded calls, known tokens and incomplete usage across attempts. Original task, experiment and report versions remain readable.
- New reviewed comparisons also freeze `materials.request_hashes` in task order. An attempt records `task.has_facts` and `usage_pin` for the original interview and charges. A single B fidelity row contains both votes, all fidelity answers and `review_input` for the actual request, questions, answers and rewrites. Per group, `extra_questions` sums positive paired increases and `extra_edits` counts requests changed by B that A preserved. These checks detect discrepancies within the local record. They cannot authenticate the source or recover missing events. Keep earlier unbound studies on their original version.
- `materials.request_stems` adds a parallel list of family hashes after trimming trailing sentence marks, ellipses and whitespace. It covers reserves and stays out of aggregate reports. Exact hashes and the original family list retain their meanings. Keep studies without this extra list on their original version. They cannot establish independence for a new replication.
- An eligible article approval can also bind `daily.incumbent` and
  `daily.candidate` to the folder hashes for `daily-base/` and
  `brief-candidate/`. They cover the exact same interface and differ by
  the conditional rule and study version. The original `growth.json`
  still describes the separate research pair. With `init --daily` the
  experiment's `growth` retains the article, pool, manifest and ledger
  references and records `daily: true` with the two daily hashes.
  New article manifests use `daily: null` when no eligible daily pair
  could be frozen. Preserve an absent field on older records. An inactive
  daily comparison cannot be reconstructed from the shipped reference.
- If the active baseline changed, `growth.rebased_from` keeps the
  original daily pair of hashes. The experiment's incumbent and candidate
  hashes identify the new pair in `daily-base-<incumbent hash>/` and
  `brief-candidate-<incumbent hash>/` under the same pool. Preview only
  renders in memory. Freezing keeps both new folders separate from the
  originals. Reporting checks the recorded baseline even after another
  approval. New trials and adoption also check the active version.
- Private approval creates `brief-approved-<candidate hash>` containing
  the exact staged evidence filename. The filename binds the evidence
  bytes. The active `brief/` folder must match the approved candidate.
  A successful approval reports `brief.daily` as `brief`. The public
  `brief.adopted` flag stays false. The marker is local evidence of a
  decision, with no signature or authority to publish. None of these
  files travel with a portable receipt.
- Personal choices preserve the private approval check. Portable format 2
  keeps `start` (`public` or `blank`) separate from the ordered `rules`.
  The approved identity includes a virtual `brief-choices.json` member when
  any selection or blank start is active. It binds the ordered source IDs,
  kinds, actions and optional labels. No such file is installed or executed.
  A source ID binds the passage fingerprints and rule. Equivalent sources can
  share one daily action without losing their individual removal IDs.
  The approved record stays within 1 MiB. Migration preserves the original
  bytes under a content-addressed backup before replacing the record.
- Legacy format 1 keeps the original private package check with `next` set to
  `user kept` and no studies. The local record is `brief-kept.json`.
  Each rule keeps its rendered text. Optional `kind` distinguishes wording
  (the historical default), setting, command, tool and workflow. Rebuilding
  uses the saved text verbatim. The private `test --handoff` card includes
  the package `sha256` and the raw UTF-8 file digest `skill_sha256`.
  Neither the card nor the local approval certifies host activation.
- Newly approved article comparisons bind `control_manifest_sha256` to
  the canonical JSON digest of the entire original ordinary manifest,
  including its own token and weekly ceilings. The separate `controls`
  digest covers its receipts. The two arms may have different budgets.
  Neither digest is reconstructed for an older approval.
- In `score --json`, `scope.untyped_tasks` counts used trials without a
  task type. `scope.task_types` retains the historical explicit type
  counts. Missing types can create an `unknown` bucket of zero. Only a
  literal type of `unknown` contributes to that bucket.
- Completed interactive checks record `protected_changed` as a boolean.
  The implicit-decision panel counts a failed ordinary check toward the
  opportunity bound only with an explicit false. No local edit paths
  or contents are added to the portable receipt.
- The original article approval manifest can carry `growth_sha256`, the
  folder digest of the exact variant rendered before approval.
  Automatic follow-up requires this digest, the original lineage and both
  ledgers. The portable article receipt stays unchanged. A formal linked
  experiment also freezes `materials.cases`, parallel to `materials.tasks`
  for the whole ordered list including reserves. Each value uses the case
  digest above. Old files keep their original interpretation.
- `init --preview` emits `brief-plan/1`. It identifies baseline, candidate,
  version, linkage, stage, scoring, rule, strata, cost cap and fidelity
  policy. With a task list, it reports applicable and reserve counts, the
  minimum number of wins given zero losses, and any outside group's
  all-ties lower bound. `blocked_by` and `warnings` are separate.
  `model_calls` is 0, `frozen` is false and `subscription_share` is null.
- `score --brief-report` emits `brief-report/1` with one or two `rounds`.
  Each round retains its rule, stage, counts, tie types, failures,
  exclusions, interval and stopping information, strata, harm assessment,
  fidelity, interview and resource summaries, and the skill's `brief`
  decision. The `brief.linked` flag records a link to an original
  article pool. For valid linked schedules, optional `failed.missing_cases`
  counts exhausted tasks by stratum, separately from failed attempts.
  At the fixed horizon `failed.sensitivity` gives `a` and `b` scenarios
  with the stratum decision `state`, target sign-test `p`, outside
  lower bound `lower` and harm guard `shown`. `incomplete` means either
  scenario changed that decision or guard. No interim or early-stop
  sensitivity result is inferred. The report omits raw work, task and experiment IDs,
  paths and prompts. Stratum and version labels can still be private.
  These files are display inputs only. Never import them as signed receipts
  or use them as authority to run, install or publish anything.

## Staged Brief packages and private indexes

- The existing folder hash covers sorted relative path components joined
  with `/`, a zero byte, file bytes, and another zero byte for every file.
  Use SHA-256 on this sequence without normalizing line endings. A private
  study can hold a single `SKILL.md` or the shipped layout with
  `agents/openai.yaml`. Only the exact pinned manual-invocation interface
  travels with a packaged draft. No files are added to prior studies.
- New formal `--from-screen` plans store `materials.case_strata` alongside
  `tasks` and `cases` in the same order, reserves included. The linked first
  test and replication require a seed source, a unique mapping and a match
  between each used task, its case and its frozen group. Earlier scores
  remain readable. A linked study without the mapping needs separate review.
- Format 1 private evidence indexes now add `report` containing the
  `brief-report/1` rounds. Their filenames are
  `brief-evidence-<sha256>.json`. New files store the exact serialization
  used by `maintenance.digest` (`json.dumps(index, sort_keys=True).encode()`).
  A browser can compare the original bytes directly to the filename.
  Original indexes without the report may be indented. Keep them intact.
  They cannot be opened as a new index. Use the separate aggregate report
  for these studies. Preserve the source folder, both ledgers and private
  copies for independent review. No raw brief is embedded in the index.

## Article and diagnostic records, 17 December 2026

For article runs, `article.candidate` retains its historical normalized
wording hash. New descriptors can additionally carry a 64-hex
`article.comparison` hash for the wording, form, condition, effect,
coverage hold, registered match and any explicitly supplied contrast
fields. New pool names take the first 32 hex digits of the comparison
hash. A legacy pool retains the wording-based name. An exact evidence
fingerprint is required to read that original private draft. The source,
evidence, recipe and control checks remain mandatory. Similar inputs
never substitute for verified control receipts.

[Diagnostic imports](technique-selection.md) live under the private
`maintenance` directory. Files named `source-<digest>.json` contain
the local document. An `admitted-<digest>` marker confirms that exact
material packet. A `panel-<lock>.json` record preserves reviewed
metadata, assignments, exclusions, the seed, limits and price scenarios.
These files are separate from the trial ledger. Keep them private.

The computed intake view can include `signals` on a claim, mapping
a historical ID to the matching concept names, and `review_groups` at
the top level. A group maps a historical ID or an intervention digest
to two or more claim IDs, at least one still unclassified. The short
maintenance view gives the count only when groups exist. These derived suggestions may change
as the vocabulary changes. They confer no authority and contribute
nothing to the intervention identity, comparison hash or task draw.

The R07 [descriptive delivery fields](paired-screen.md) are computed
at report time and leave every original receipt and rule unchanged.
