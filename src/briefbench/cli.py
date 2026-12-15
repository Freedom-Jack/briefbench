"""One backend command for the bench and its study/maintenance operations. Vendor-neutral."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import random
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import (entrypoints, experiment, feedback, handoff, judge, log, maintenance, native_guide, native_review, operational_replay,
               runner, score, settings_policy, tasks, treatments, __version__)
from .errors import AgentError, BriefbenchError, ConfigError, UsageError
from .log import append, data_dir, display_path, header, prepare, protect, read_entries, utc_now
from .presets import AGENTS, PRIVATE_PLACES, agent_env, read_deny_rules, secret_values
from .redact import scrub, strip_controls

TIMEOUT_S = {"rewriter": 600, "asker": 600, "answerer": 600, "reviewer": 600, "setup": 900, "check": 900, "judge": 600}
ELIGIBILITY = (("leans_on_chat", "Does the task lean on earlier chat that the prompt leaves out?"),
               ("side_effects", "Could it change anything outside the repo, such as a deploy, a message or a payment?"),
               ("steered", "Will you want to steer the agent midway?"))
# Your review of a brief, after the blind pick so it can't sway it. A yes to any of them is a fidelity failure.
FIDELITY = (("added", "Does it add a requirement, method, scope or authority you didn't state or point to?"),
            ("dropped", "Does it drop or change a requirement, name, number or other detail you gave?"),
            ("changed", "Does it change what you asked for: the deliverable, or the purpose behind it?"))
ROLE_LABELS = {"worker": "Worker", "rewriter": "Rewriter", "asker": "Rewriter, listing the skill's questions",
               "selector": "Settings selector",
               "reviewer": "Native reviewer",
               "answerer": "Stand-in requester, answering the skill's questions from each task file's facts",
               "judge": "Judge"}

def main() -> None:
    if os.name == "nt":
        for stream in (sys.stdout, sys.stderr):
            stream.reconfigure(encoding="utf-8")
    sys.exit(run(sys.argv[1:]))

class _Parser(argparse.ArgumentParser):
    """argparse with key values removed from its error messages, which quote what was mistyped."""

    secrets: tuple[str, ...] = ()

    def error(self, message):
        super().error(scrub(message, self.secrets))

def build_parser(secrets=()) -> argparse.ArgumentParser:
    parser = _Parser(prog="briefbench", allow_abbrev=False,
                     description="Blind paired trials of two prompt treatments on your own tasks, run through agent "
                                 "CLIs logged in with your subscriptions. See docs/design.md.")
    parser.add_argument("--version", action="version", version=f"briefbench {__version__}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for name, (_, description) in entrypoints.COMMANDS.items():
        commands.add_parser(name, add_help=False, help=description + " (source checkout)")
    i = commands.add_parser("init", allow_abbrev=False, help="freeze a new experiment")
    i.add_argument("name")
    i.add_argument("--a", default="original", metavar="TREATMENT",
                   help="original, clarified, brief, skill:<folder>, snippet:<file> or packet:<file> (default: original)")
    i.add_argument("--b", default="brief", metavar="TREATMENT", help="the newcomer (default: brief)")
    for role, what in (("worker", "does the task in both arms"), ("rewriter", "runs a skill headless"),
                       ("judge", "rules after your blind pick, from a third vendor; or none")):
        i.add_argument(f"--{role}", choices=sorted(AGENTS) + (["none"] if role == "judge" else []),
                       help=f"the agent CLI that {what}")
        i.add_argument(f"--{role}-model", metavar="MODEL")
    i.add_argument("--worker-effort", metavar="EFFORT", help="explicit reasoning effort for both worker arms")
    i.add_argument("--worker-environment", choices=runner.WORKER_ENVIRONMENTS,
                   help="a frozen local environment profile for both check-scored workers")
    i.add_argument("--b-worker-policy", type=Path, metavar="FILE",
                   help="frozen public settings profiles; a metered read-only selector chooses B's actual settings")
    i.add_argument("--b-worker-review", action="store_true",
                   help="run a supported native review of the task commit before B repairs it; count both calls")
    i.add_argument("--native-guide", action="store_true",
                   help="compare inline and native project instructions on the pinned report development tasks")
    for side in "ab":
        i.add_argument(f"--{side}-worker-model", metavar="MODEL", help=f"worker model for arm {side.upper()}")
        i.add_argument(f"--{side}-worker-effort", metavar="EFFORT", help=f"explicit effort for arm {side.upper()}")
    i.add_argument("--cap", type=_number, metavar="PERCENT",
                   help="the most extra time and tokens B may use, as a median percentage of A's")
    i.add_argument("--timeout", type=_number, default=30.0, metavar="MINUTES", help="per arm (default: 30)")
    i.add_argument("--interview", choices=("fresh", "session"), default="fresh",
                   help="session: reuse one confined CLI process through questions and the finished brief")
    i.add_argument("--pin-versions", action="store_true", help="refuse runs after an agent CLI version changes")
    i.add_argument("--rule", type=_rule, default="two-step", metavar="RULE",
                   help="two-step (the default), or fixed:N for one test after exactly N trials")
    i.add_argument("--net-min", type=_fraction, metavar="X",
                   help="with a fixed rule: the net preference B needs (default 0.15)")
    i.add_argument("--alpha", type=_fraction, metavar="P",
                   help="with a fixed rule: the two-sided level of its sign test (default 0.05)")
    i.add_argument("--futility-at", type=int, metavar="K",
                   help="with a fixed rule: a halfway look after K trials where B should help (all trials, without "
                        "--strata); the test stops there unless B has won more decided pairs than A")
    i.add_argument("--scoring", choices=experiment.SCORINGS, default="pick",
                   help="pick: the check decides, otherwise your blind pick (the default); check: the check alone, "
                        "for materials with an answer key")
    i.add_argument("--strata", metavar="HELP,HARM",
                   help="with --scoring check: the kind of task where B should help, which the rule tests, and the "
                        "kind where it could hurt, which needs a loss bound; task files name each task's kind")
    i.add_argument("--margin", type=_fraction, metavar="M",
                   help="with --strata: the largest loss in pass rate accepted where B could hurt (default 0.10)")
    i.add_argument("--stage", choices=experiment.STAGES, default="development",
                   help="development (the default: pilots and anything else, never evidence), calibration, test (a "
                        "first public test) or replication (a second test of a named experiment)")
    i.add_argument("--replicates", metavar="NAME", help="with --stage replication: the experiment it tests again")
    i.add_argument("--plan-commit", metavar="SHA", help="the commit of the plan, published before the tasks existed; "
                                                        "a test or a replication needs one")
    i.add_argument("--plan-url", metavar="URL", help="with --plan-commit: where the plan can be read")
    i.add_argument("--tasks", type=Path, metavar="LIST", help="with --scoring check: the ordered list of task files, "
                                                              "frozen by hash, reserves included")
    i.add_argument("--seed-source", metavar="TEXT", help="with --tasks: where the generator's seed came from, such as "
                                                         "a public randomness beacon's round")
    i.add_argument("--review-sample", type=int, metavar="N", help="with a skill treatment scored by the check alone: "
                   "review the fidelity of a random N of B's briefs instead of all of them")
    i.add_argument("--unfaithful-max", type=int, metavar="M", help="with a skill treatment scored by the check alone: "
                   "the most of B's reviewed briefs that may fail the fidelity review (default 0)")
    i.add_argument("-y", "--yes", action="store_true", help="freeze without asking to confirm the commands")
    a = commands.add_parser("ab", allow_abbrev=False, help="run one trial in the current repo")
    a.add_argument("prompt", nargs="?", help="the task's prompt, in quotes, or - to paste it")
    a.add_argument("--file", type=Path, help="read the prompt from this file")
    a.add_argument("--task", type=Path, metavar="FILE",
                   help="run the task in this task file, with no questions (materials with an answer key)")
    a.add_argument("--aa", action="store_true", help="noise check: treatment A in both arms")
    a.add_argument("--only", choices=("a", "b"), help="with --task: run only this arm, once, logged as a run, not a "
                                                      "trial; the bench compares runs (docs/bench.md)")
    a.add_argument("--experiment", metavar="NAME", help="default: the newest experiment")
    s = commands.add_parser("score", allow_abbrev=False, help="the report on an experiment")
    s.add_argument("name", nargs="?", help="default: the newest experiment")
    s.add_argument("--json", action="store_true", help="every number in the report, as JSON")
    s.add_argument("--stage-brief", action="store_true", help="stage an eligible single-file skill privately for review")
    commands.add_parser("clean", allow_abbrev=False, help="remove finished trials' worktrees; diffs and logs stay")
    m = commands.add_parser("maintenance", allow_abbrev=False, help="check due reviews, find overlaps, or record review completion")
    action = m.add_mutually_exclusive_group()
    action.add_argument("--complete", choices=tuple(maintenance.INTERVALS))
    action.add_argument("--flag", help="record an environment change or harm report requiring review")
    action.add_argument("--search", help="find related public claims and backlog entries; advisory only")
    m.add_argument("--token", help="the current review token printed by maintenance")
    m.add_argument("--note-file", type=Path, help="private review note with decisions, blockers and next actions")
    m.add_argument("--json", action="store_true", help="machine-readable results")
    for p in (parser, *commands.choices.values()):
        p.secrets = tuple(secrets)
    return parser

def _rule(value: str) -> dict:
    if value == "two-step":
        return dict(experiment.RULE)
    kind, _, trials = value.partition(":")
    low, high = experiment.FIXED_TRIALS
    if kind == "fixed" and trials.isdigit() and low <= int(trials) <= high:
        return experiment.fixed_rule(int(trials))
    raise argparse.ArgumentTypeError(f"use two-step, or fixed:N for N from {low} to {high} trials")

def _number(value: str) -> float:
    try:
        number = float(value.rstrip("% "))
    except ValueError:
        raise argparse.ArgumentTypeError("must be a number") from None
    if not 0 <= number <= 100000:
        raise argparse.ArgumentTypeError("must be between 0 and 100000")
    return number

def _fraction(value: str) -> float:
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError("must be a number from 0 to 1") from None
    if not 0 <= number <= 1:
        raise argparse.ArgumentTypeError("must be a number from 0 to 1")
    return number

class Console:
    """Questions and messages on stderr, with key values and terminal control characters removed; answers from
    stdin, one line each, where Enter takes the default in brackets. A reader that has gone changes nothing."""

    def __init__(self, stdin, stdout, stderr, secrets):
        self.stdin, self.stdout, self.stderr, self.secrets, self.gone = stdin, stdout, stderr, secrets, False

    def write(self, text: str) -> None:
        if not self.gone:
            try:
                self.stderr.write(strip_controls(scrub(text, self.secrets)))
                self.stderr.flush()
            except BrokenPipeError:
                self.gone = True

    def say(self, text: str = "") -> None:
        self.write(text + "\n")

    def ask(self, question: str, default: str = "") -> str:
        self.write(f"{question}{f' [{default}]' if default else ''}: ")
        line = self.stdin.readline()
        if not line:
            raise UsageError("input ended before every question was answered.")
        return line.strip() or default

    def pick(self, question: str, options, default: str = "") -> str:
        while True:
            answer = self.ask(f"{question} ({'/'.join(o for o in options if o)})", default).lower()
            if answer in options:
                return answer
            self.say(f"Please answer {', '.join(repr(o) for o in options if o)}.")

def run(argv, *, stdin=None, stdout=None, stderr=None, environ=None, cwd=None) -> int:
    environ = dict(os.environ) if environ is None else environ
    secrets = secret_values(environ)
    con = Console(stdin or sys.stdin or io.StringIO(), stdout or sys.stdout or io.StringIO(),
                  stderr or sys.stderr or io.StringIO(), secrets)
    try:
        if argv and argv[0] in entrypoints.COMMANDS:
            return entrypoints.run(argv[0], argv[1:], con, environ, Path(cwd or os.getcwd()))
        args = build_parser(secrets).parse_args(argv)
        if args.command == "maintenance":
            return cmd_maintenance(args, con, environ, Path(cwd or os.getcwd()), secrets)
        if args.command in {"init", "ab"}:
            maintenance.require_review(environ)
        elif args.command == "score":
            if message := maintenance.notice(maintenance.check(environ)):
                con.say(message)
        return COMMANDS[args.command](args, con, environ, Path(cwd or os.getcwd()), secrets)
    except SystemExit as e:                      # help and usage errors, including delegated workflows
        return e.code if isinstance(e.code, int) else 2
    except KeyboardInterrupt:
        con.say("\nbriefbench: cancelled. A started trial is logged as incomplete; `briefbench clean` removes its worktrees.")
        return 130
    except BriefbenchError as e:
        con.say(f"briefbench: {e}")
        return e.exit_code


# ----------------------------------------------------------------------------- init

def cmd_maintenance(args, con, environ, cwd, secrets):
    if not (maintenance.ROOT / "claims/lifecycle.json").exists():
        raise ConfigError("Maintenance needs a source checkout containing claims/lifecycle.json.")
    if bool(args.complete) != bool(args.token and args.note_file) or (not args.complete and (args.token or args.note_file)):
        raise UsageError("--complete requires --token and --note-file together.")
    try:
        note = (cwd / args.note_file).read_text(encoding="utf-8") if args.note_file else None
    except (OSError, UnicodeError):
        raise UsageError("Cannot read the review note file.") from None
    result = (maintenance.search(args.search) if args.search else
              maintenance.check(environ, complete=args.complete, token=args.token, note=note, flag=args.flag))
    if args.json:
        con.stdout.write(scrub(json.dumps(result, indent=2), secrets) + "\n")
    elif args.search:
        for row in result:
            con.say(f"{row['id']}: {row['text']}\n  {row['path']}")
            for link in row["relations"]:
                con.say(f"  {link['from']} {link['relation']} {link['to']}: {link['reason']}")
        con.say("Matches are suggestions; compare conditions before linking or merging.")
    else:
        con.say(maintenance.notice(result) or "No maintenance review is due. This does not establish efficacy.")
    return 0

def cmd_init(args, con, environ, cwd, secrets) -> int:
    experiment.check_name(args.name)
    worker_environment = runner.worker_environment(args.worker_environment)
    if worker_environment and args.scoring != "check":
        raise UsageError("A worker environment profile requires --scoring check.")
    sides = {s: treatments.parse(spec, environ, cwd) for s, spec in (("a", args.a), ("b", args.b))}
    treatments.check_pair(sides["a"], sides["b"])
    rule = args.rule if isinstance(args.rule, dict) else _rule(args.rule)
    if args.net_min is not None or args.alpha is not None:
        if experiment.rule_kind(rule) != "fixed":
            raise UsageError("--net-min and --alpha set a fixed rule's test, so use them with --rule fixed:N.")
        if args.alpha is not None and not 0 < args.alpha <= 0.5:
            raise UsageError("--alpha is the two-sided level of the sign test, above 0 and at most 0.5.")
        rule = experiment.fixed_rule(rule["trials"], alpha=rule["alpha"] if args.alpha is None else args.alpha,
                                     net_min=rule["net_min"] if args.net_min is None else args.net_min)
    if args.futility_at is not None:
        if experiment.rule_kind(rule) != "fixed" or not 1 <= args.futility_at < rule["trials"]:
            raise UsageError("--futility-at K sets a fixed rule's halfway look: K from 1 to fewer than its N trials.")
        rule = rule | {"futility_at": args.futility_at}
    if args.scoring == "check" and args.net_min is None:
        raise UsageError("with --scoring check, declare --net-min: the default 0.15 would demand a 15-point gain in "
                         "pass rate. A public test declares 0, and its smallest gain worth detecting sets N instead "
                         "(docs/design.md, \"A method for public results\").")
    if args.scoring == "check" and experiment.rule_kind(rule) != "fixed":
        raise UsageError("with --scoring check most trials tie, and the two-step rule then ends in \"too few decided "
                         "pairs to test\" almost every time. Use --rule fixed:N, with --net-min (docs/design.md, \"When "
                         "most trials tie\").")
    strata = _strata(args)
    stage = _stage(args, strata, cwd)
    names = sorted(AGENTS)
    roles = {"worker": _agent_settings(args.worker or con.pick("Worker: the agent CLI that does the task", names,
                                                               names[0]), "worker", args.worker_model, con, environ,
                                       template_role=_role("worker", args.scoring))}
    workers = None
    if any(getattr(args, field, None) is not None for field in
           ("worker_effort", "a_worker_model", "b_worker_model", "a_worker_effort", "b_worker_effort", "b_worker_policy")) or args.b_worker_review:
        role = _role("worker", args.scoring)
        # Do not inherit an ambient effort for a newly selected model or arm.
        effort = args.worker_effort
        if not effort:
            raise UsageError("settings arms require --worker-effort as their explicit shared starting effort.")
        roles["worker"] = _worker_variant(roles["worker"], None, effort, role)
        workers = {s: _worker_variant(roles["worker"], getattr(args, f"{s}_worker_model"),
                                      getattr(args, f"{s}_worker_effort") or effort, role) for s in "ab"}
    if args.scoring == "check" and not AGENTS[roles["worker"]["agent"]].confines_reads:
        raise UsageError(f"{roles['worker']['agent']} can't yet be kept from reading other folders, such as the answer "
                         "keys or the other arm, so it doesn't run experiments scored by the check alone. Choose "
                         "another worker.")
    policy, roles["selector"] = None, None
    roles["reviewer"] = None
    if args.b_worker_review:
        if (args.scoring != "check" or any(s["kind"] != "original" for s in sides.values())
                or args.b_worker_policy or args.b_worker_model or args.b_worker_effort):
            raise UsageError("native review requires check-scored original prompts, no policy and no fixed B overrides.")
        if "task-reviewer" not in AGENTS[roles["worker"]["agent"]].roles:
            raise UsageError("this agent has no supported confined native-review preset")
        roles["reviewer"] = _worker_variant(roles["worker"], None, args.worker_effort, "task-reviewer")
        roles["reviewer"]["timeout_s"] = TIMEOUT_S["reviewer"]
    if args.b_worker_policy:
        if (args.scoring != "check" or any(s["kind"] != "original" for s in sides.values())
                or args.b_worker_model or args.b_worker_effort):
            raise UsageError("a settings policy requires check-scored original prompts and no fixed B overrides.")
        definition = settings_policy.freeze(cwd / args.b_worker_policy)
        policy = {"definition": definition,
                  "workers": {name: _worker_variant(roles["worker"], p["model"], p["effort"], "task-worker")
                              for name, p in definition["content"]["profiles"].items()}}
        roles["selector"] = _worker_variant(roles["worker"], None, args.worker_effort, "task-rewriter")
        roles["selector"]["timeout_s"] = TIMEOUT_S["rewriter"]
    roles["rewriter"] = None
    if "skill" in (sides["a"]["kind"], sides["b"]["kind"]):
        name = args.rewriter or con.pick("Rewriter: the agent CLI that runs the skill headless", names,
                                         roles["worker"]["agent"])
        if args.scoring == "check" and not AGENTS[name].confines_reads:
            raise UsageError(f"{name} can't yet be kept from reading other folders, such as the answer keys, so it "
                             "can't run the skill headless for task files, whose questions and brief reach an arm. "
                             "Choose another rewriter.")
        roles["rewriter"] = _agent_settings(name, "rewriter", args.rewriter_model, con, environ,
                                            template_role=_role("rewriter", args.scoring))
    roles["asker"] = _asker(roles["rewriter"], args.scoring) if roles["rewriter"] else None
    if args.interview == "session":
        if not roles["asker"] or args.scoring != "check":
            raise UsageError("a session interview requires a skill treatment and --scoring check.")
        agent = AGENTS[roles["asker"]["agent"]]
        if "task-interviewer" not in agent.roles or not agent.message or not (agent.session or agent.turn_done):
            raise UsageError("this rewriter has no confined interview session preset.")
        roles["asker"]["argv"] = _template(agent, roles["asker"]["argv"][0], "task-interviewer",
                                           roles["asker"]["model"] or "")
        roles["asker"]["session_version"] = agent.session_version
    # Task files have nobody to answer the skill's questions: the stand-in requester answers from each one's facts.
    roles["answerer"] = _answerer(roles["rewriter"]) if roles["rewriter"] and args.scoring == "check" else None
    review = None                     # how the briefs written for task files are reviewed, apart from the outcomes
    if roles["answerer"]:
        review = {"sample": args.review_sample, "max_unfaithful": args.unfaithful_max or 0}
        if (args.review_sample is not None and args.review_sample < 1) or review["max_unfaithful"] < 0:
            raise UsageError("--review-sample is at least 1 brief, and --unfaithful-max at least 0.")
    elif args.review_sample is not None or args.unfaithful_max is not None:
        raise UsageError("--review-sample and --unfaithful-max set how briefs written for task files are reviewed: "
                         "they go with a skill treatment and --scoring check.")
    judge_name = args.judge or con.pick("Judge: an agent CLI from a third vendor, or none", names + ["none"], "none")
    roles["judge"] = None
    if judge_name != "none":
        taken = {r["vendor"] for r in (roles["worker"], roles["rewriter"]) if r}
        if AGENTS[judge_name].vendor in taken:
            raise UsageError(f"the judge must come from neither the worker's vendor nor the rewriter's, and {judge_name} "
                             f"comes from {AGENTS[judge_name].vendor}. Pick another judge, or none.")
        roles["judge"] = _agent_settings(judge_name, "judge", args.judge_model, con, environ)
    cap = args.cap if args.cap is not None else _cap(con.ask(
        "Cost cap: the most extra time and tokens B may use, as a median % of A's (for example 50)"))
    frozen = {"format": experiment.FORMAT, "name": args.name, "created": utc_now(), "briefbench_version": __version__,
              "a": sides["a"], "b": sides["b"], **roles, "cap_percent": cap, "timeout_s": round(args.timeout * 60),
              "rule": rule, "scoring": args.scoring, "strata": strata, **stage, "bench": _bench_commit(),
              "fidelity_policy": review,
              "interview": args.interview, "pin_versions": args.pin_versions or bool(workers),
              "render": (experiment.RENDER_STAND_IN if roles["answerer"] else experiment.RENDER)
              if roles["rewriter"] else None,
              "templates": {"render": treatments.templates_sha256() if roles["rewriter"] else None,
                            "judge": judge.prompt_sha256() if roles["judge"] else None,
                            "answerer": treatments.answers_sha256() if roles["answerer"] else None}}
    if workers:
        frozen["workers"] = workers
    if any(s["kind"] == "system" for s in sides.values()):
        flag = AGENTS[roles["worker"]["agent"]].system_append_flag
        if (not flag or args.scoring != "check" or args.stage != "development" or not workers or not args.worker_model
                or sides["a"]["kind"] != "original" or workers["a"] != workers["b"] or policy or roles["reviewer"]):
            raise UsageError("System-instruction screens require an ordinary control and identical supported "
                             "development task workers with explicit model and effort.")
        frozen["system_append_flag"] = flag
    if worker_environment:
        frozen["worker_environment"] = worker_environment
    if policy:
        frozen["worker_policy"] = policy
    if roles["reviewer"]:
        frozen["native_review"] = {"renderer_sha256": native_review.sha256()}
    if args.native_guide:
        if (args.scoring != "check" or args.stage != "development" or not args.worker_effort
                or any(item["kind"] != "original" for item in sides.values())
                or roles["judge"] or roles["reviewer"] or policy or workers["a"] != workers["b"]):
            raise UsageError("Native project guides need equal pinned check-scored development workers and original tasks.")
        frozen["native_guide"] = native_guide.identity(AGENTS[roles["worker"]["agent"]])
    con.say(f"\nExperiment {args.name}: A is {args.a}, B is {args.b}. {_rule_text(rule)} B is adopted only if it also "
            f"passes your fidelity reviews and its median extra time and tokens stay within {cap:g}% of A's."
            + (" Scored by the check alone: both arms passing or both failing is a tie, and no pick is asked."
               if args.scoring == "check" else "")
            + (f" Kinds of task, tested apart: {strata['help']}, where B should help, is tested; {strata['harm']}, "
               f"where it could hurt, must show no loss over {strata['margin'] * 100:g} points." if strata else "")
            + (" The skill's questions are answered by a stand-in requester, from each task file's facts, and its "
               "briefs wait for a fidelity review you make apart from the outcomes, with briefbench review: "
               + ("all of them" if not review["sample"] else f"a random {review['sample']} of them")
               + f", of which at most {review['max_unfaithful']} may fail." if roles["answerer"] else "")
            + f" Stage: {experiment.stage_text(stage)}."
            + (f" Materials: {len(m['tasks'])} task files of {m['set']}, frozen by hash." if (m := stage["materials"])
               else ""))
    if (bench := frozen["bench"]) and bench["dirty"]:
        con.say(f"The bench's source has changes not yet committed; the experiment records commit "
                f"{bench['commit'][:12]}, which doesn't hold them. Commit them first, so a finding can name the code "
                "that ran it.")
    for role, settings in roles.items():
        if settings:
            con.say(f"{ROLE_LABELS[role]} command:\n  {shlex.join(settings['argv'])}")
    con.say("Each agent CLI runs without API key variables, on your plan. Only a session interview keeps stdin open.")
    if not args.yes and con.pick("Freeze this experiment?", ("y", "n"), "y") != "y":
        con.say("Nothing was saved.")
        return 0
    prepare(environ)                                         # the data folder, private, before anything goes in it
    path = experiment.save(frozen, environ)
    con.say(f"Frozen in {display_path(path, environ)}. "
            + ("Run a task file with: briefbench ab --task <file>, or a list of them with briefbench tasks"
               if args.scoring == "check" else
               "In the repo of a task you'd hand off whole, run: briefbench ab \"<prompt>\""))
    return 0

def _strata(args) -> dict | None:
    """The kinds of task frozen with a check-scored experiment: {help, harm, margin}, or None without --strata. The
    rule tests the help kind, and the harm kind must show no loss over margin (docs/experiment-protocol.md, section 8)."""
    if args.strata is None and args.margin is None:
        return None
    kinds = [kind.strip() for kind in (args.strata or "").split(",")]
    if args.scoring != "check" or len(kinds) != 2 or not all(kinds) or kinds[0] == kinds[1]:
        raise UsageError("--strata takes two kinds of task, HELP,HARM, such as belief-wrong,belief-right, with "
                         "--scoring check; --margin goes with it.")
    if args.margin is not None and args.margin <= 0:
        raise UsageError("--margin is the largest loss accepted where B could hurt, above 0 and at most 1.")
    return {"help": kinds[0], "harm": kinds[1], "margin": 0.10 if args.margin is None else args.margin}

def _stage(args, strata, cwd: Path) -> dict:
    """The experiment's stage, the plan it follows and the materials it freezes (docs/experiment-protocol.md, section
    4). A test or a replication needs the commit of its published plan and, scored by the check alone, its ordered
    task list and where its seed came from."""
    public = args.stage in ("test", "replication")
    if (args.stage == "replication") != bool(args.replicates):
        raise UsageError("--replicates NAME names the experiment a replication tests again: it goes with --stage "
                         "replication, which needs it.")
    if public and not args.plan_commit:
        raise UsageError(f"a {args.stage} needs the commit of its plan, published before its tasks existed: "
                         "--plan-commit.")
    if args.plan_commit and not re.fullmatch(r"[0-9a-f]{7,40}", args.plan_commit):
        raise UsageError("--plan-commit is a git commit: 7 to 40 hexadecimal characters.")
    if args.plan_url and not (args.plan_commit and args.plan_url.startswith("https://")):
        raise UsageError("--plan-url goes with --plan-commit, and starts with https://.")
    if (args.tasks or args.seed_source) and not (args.tasks and args.scoring == "check"):
        raise UsageError("--tasks freezes the task files of an experiment scored by the check alone; --seed-source "
                         "goes with it.")
    if public and args.scoring == "check" and not (args.tasks and args.seed_source):
        raise UsageError(f"a check-scored {args.stage} freezes its ordered task list and says where its seed came "
                         "from: --tasks and --seed-source.")
    materials = (tasks.freeze(Path(cwd, os.path.expanduser(args.tasks)), strata and (strata["help"], strata["harm"]))
                 if args.tasks else None)
    return {"stage": args.stage, "replicates": experiment.check_name(args.replicates) if args.replicates else None,
            "plan": {"commit": args.plan_commit, "url": args.plan_url} if args.plan_commit else None,
            "materials": materials | {"seed_source": args.seed_source} if materials else None}

def _rule_text(rule: dict) -> str:
    if experiment.rule_kind(rule) == "fixed":
        return (f"Rule: fixed, one sign test after exactly {rule['trials']} trials; B needs p <= {rule['alpha']:g} "
                f"and a net preference of at least {rule['net_min']:g}."
                + (f" A halfway look after {rule['futility_at']} trials stops the test unless B is ahead."
                   if rule.get("futility_at") else ""))
    return (f"Rule: two-step, adopt B at {rule['adopt_first']} of the first {rule['first']} decided pairs, or "
            f"{rule['adopt_second']} of {rule['second']}.")

def _cap(text: str) -> float:
    try:
        return _number(text)
    except argparse.ArgumentTypeError:
        raise UsageError("the cost cap is a percentage, such as 50.") from None

def _agent_settings(name: str, role: str, model, con, environ, template_role=None) -> dict:
    agent, executable = _ready(name, environ)
    if model is None:
        model = con.ask(f"{role.capitalize()} model (Enter for {agent.default_model or 'the CLI default'})",
                        agent.default_model)
    return {"agent": name, "vendor": agent.vendor, "model": model or None, "version": _version(executable, environ),
            "argv": _template(agent, executable, template_role or role, model or "")}

def _runs_folder(environ) -> Path:
    """Where task files' clones go. Neither its path nor the data folder's may start with the other's: on 2026-11-06 a
    folder named ~/.briefbench-runs made a worker's sandbox treat the working folder as the denied ~/.briefbench, and
    made the audit flag every arm."""
    runs, data = Path(environ.get("HOME") or Path.home(), ".cache", "briefbench-runs"), data_dir(environ)
    if str(runs).startswith(str(data)) or str(data).startswith(str(runs)):
        raise ConfigError(f"the data folder {data} and the folder for trial clones, {runs}, start alike, which "
                          "confuses a worker's sandbox. Set BRIEFBENCH_HOME to a folder whose path doesn't.")
    return runs

def _bench_source() -> Path | None:
    """The bench's own source folder, when it runs from one. Its docs and generators describe how materials hide their
    answers, so an arm of a task-file trial may not read it."""
    root = Path(__file__).resolve().parents[2]
    return root if (root / "pyproject.toml").is_file() and (root / "src" / "briefbench").is_dir() else None

def _bench_places() -> list[Path]:
    """The bench's own source and, when it runs from a git worktree, the main checkout that worktree belongs to, which
    holds the same generators, the bench's seeds (bench/) and the other worktrees: an arm may read none of them."""
    if (root := _bench_source()) is None:
        return []
    try:
        common = Path(root, runner.git(root, "rev-parse", "--git-common-dir").strip()).resolve()
    except (ConfigError, OSError):
        return [root]
    return [root] + ([common.parent] if common.name == ".git" and common.parent != root else [])

def _bench_commit() -> dict | None:
    """The commit of the bench's own source and whether its tracked files differ from it, so that a finding names the
    code that ran it (the first pilot ran on code committed only afterwards). None when it runs from an installed copy."""
    if (root := _bench_source()) is None:
        return None
    try:
        return {"commit": runner.head(root), "dirty": runner.dirty(root)}
    except ConfigError:
        return None

def _private_places(environ) -> list[Path]:
    """The places on this machine where agent CLIs keep other sessions' transcripts and scratch files, which exist."""
    home, uid = environ.get("HOME") or str(Path.home()), str(os.getuid()) if hasattr(os, "getuid") else ""
    places = (Path(p.replace("{uid}", uid).replace("~", home, 1) if p.startswith("~") else p.replace("{uid}", uid))
              for p in PRIVATE_PLACES)
    return [p for p in places if p.exists()]

def _inside(path: str, place: Path) -> bool:
    return Path(path).is_relative_to(place)

def _spellings(place: str, environ) -> list[str]:
    """The ways a command may name `place`: as it is, or from the home folder as ~, $HOME or ${HOME}."""
    place, home = place.replace("\\", "/").rstrip("/"), (environ.get("HOME") or str(Path.home())).replace("\\", "/").rstrip("/")
    rel = place[len(home) + 1:] if place.startswith(home + "/") else None
    return [place] + ([f"~/{rel}", f"$HOME/{rel}", f"${{HOME}}/{rel}"] if rel else [])

def _names(text: str, places: list[str], tokens: list[str], environ) -> bool:
    """Whether text names one of the places, or something inside it, in any spelling; or one of the tokens, the unique
    folder names, as a whole name. A path that merely starts alike, such as one ending -runs, doesn't count."""
    after, before = r"(?![\w.\-])", r"(?<![\w.\-])"
    if os.name == "nt":
        text = re.sub(r"\\+", "/", text).casefold()
        places, tokens = [p.casefold() for p in places], [t.casefold() for t in tokens]
        environ = {"HOME": (environ.get("HOME") or str(Path.home())).casefold()}
    return (any(re.search(re.escape(p) + after, text) for place in places for p in _spellings(place, environ))
            or any(re.search(before + re.escape(t) + after, text) for t in tokens))

def _role(role: str, scoring: str) -> str:
    """The template a role runs with. Scored by the check alone, from task files, the worker may run any command,
    confined, and never the check itself; the skill's two headless calls are confined like it."""
    return f"task-{role}" if scoring == "check" and role in ("worker", "asker", "rewriter") else role

def _asker(rewriter: dict, scoring: str = "pick") -> dict:
    """The rewriter's agent and model, held to a schema: it lists the questions the skill would ask."""
    return rewriter | {"argv": _template(AGENTS[rewriter["agent"]], rewriter["argv"][0], _role("asker", scoring),
                                         rewriter["model"] or "")}

def _answerer(rewriter: dict) -> dict:
    """The stand-in requester: the rewriter's agent and model, with no tools, held to a schema."""
    return rewriter | {"argv": _template(AGENTS[rewriter["agent"]], rewriter["argv"][0], "answerer",
                                         rewriter["model"] or "")}

def _version(executable: str, environ) -> str:
    return subprocess.run([executable, "--version"], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          env=agent_env(environ), timeout=60).stdout.strip()

def _template(agent, executable: str, role: str, model: str, effort: str = "", **options) -> list[str]:
    return agent.argv(executable, role, prompt="{prompt}", model=model, check="{check}", schema="{schema}",
                      schema_json="{schema_json}", instructions="{instructions}", deny="{deny}", deny_rules="{deny_rules}", temp="{temp}",
                      effort=effort, commit="{commit}", **options)

def _worker_variant(base, model, effort, role):
    worker = base | {"model": base["model"] if model is None else model, "effort": effort}
    if not worker["model"]:
        raise UsageError("settings arms require explicit model IDs, including --worker-model.")
    try:
        worker["argv"] = _template(AGENTS[worker["agent"]], worker["argv"][0], role, worker["model"], effort)
    except ValueError as error:
        raise UsageError(str(error)) from None
    return worker

def _ready(name: str, environ):
    """The agent and its executable, once its login is checked: briefbench runs only on a plan login."""
    agent = AGENTS[name]
    executable = agent.find()
    if not executable:
        raise ConfigError(f"{name} isn't installed, or isn't on PATH. {agent.login_fix}")
    report = subprocess.run([executable, *agent.login], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                            env=agent_env(environ), timeout=60)
    if report.returncode or not agent.on_plan(report.stdout + report.stderr):
        raise ConfigError(f"{name} isn't logged in with a subscription plan, so briefbench won't run it. "
                          f"{agent.login_fix}")
    return agent, executable


# ----------------------------------------------------------------------------- ab

def cmd_ab(args, con, environ, cwd, secrets) -> int:
    if args.only and (args.aa or not args.task):
        raise UsageError("--only runs one arm of the experiment on a task file, for the bench: use it with --task, "
                         "and without --aa.")
    exp = experiment.load(args.experiment, environ)
    runner.worker_environment_variables(exp)
    for side in ("a", "b"):
        treatments.check_unchanged(exp[side])
    if exp.get("worker_policy"):
        settings_policy.check_unchanged(exp["worker_policy"]["definition"])
    if exp.get("native_review") and exp["native_review"]["renderer_sha256"] != native_review.sha256():
        raise ConfigError("the native-review context renderer changed; start a new experiment")
    if exp.get("rewriter") and exp.get("render") not in (experiment.RENDER, experiment.RENDER_STAND_IN):
        raise ConfigError(f"experiment {exp['name']} was frozen by an older briefbench, which put the skill's questions "
                          "to you another way. Start a new experiment with `briefbench init`.")
    frozen = exp.get("templates") or {}                     # missing from experiments frozen before 2026-11-05
    labels = {"render": "headless request templates", "judge": "judge prompt",
              "answerer": "stand-in requester's request"}
    for name, now in (("render", treatments.templates_sha256()), ("judge", judge.prompt_sha256()),
                      ("answerer", treatments.answers_sha256())):
        if frozen.get(name) and frozen[name] != now:
            raise ConfigError(f"the {labels[name]} differ from those frozen in experiment {exp['name']}, perhaps "
                              "after an update of briefbench. Start a new experiment.")
    task_file = _task_file(args, exp)
    if exp["b"]["kind"] == "system":
        flag = AGENTS[exp["worker"]["agent"]].system_append_flag
        if not flag or flag != exp.get("system_append_flag"):
            raise ConfigError("The worker's system instruction placement differs from the frozen experiment.")
    if "native_guide" in exp:
        if (not task_file or task_file["set"] != native_guide.MATERIAL
                or exp["native_guide"] != native_guide.identity(AGENTS[exp["worker"]["agent"]])):
            raise ConfigError("The frozen native project instruction workflow or its task family changed.")
    packet_prompts = {}
    for side in ((args.only,) if args.only else ("a", "b")):
        treatment = exp["a" if args.aa else side]
        if treatment["kind"] == "packet":
            packet_prompts[treatment["spec"]] = treatments.packet_text(treatment, task_file, render=True)
    agents, versions = {}, {}
    scoring = exp.get("scoring", "pick")
    for role in ("worker", "rewriter", "asker", "answerer", "judge", "selector", "reviewer"):
        if exp.get(role):
            agent, executable = _ready(exp[role]["agent"], environ)
            template = ("task-rewriter" if role == "selector" else
                        "task-reviewer" if role == "reviewer" else
                        "task-interviewer" if role == "asker" and exp.get("interview") == "session" else _role(role, scoring))
            if _template(agent, executable, template, exp[role]["model"] or "",
                         exp[role].get("effort", ""))[1:] != exp[role]["argv"][1:]:
                raise ConfigError(f"the {role} command differs from the one frozen in experiment {exp['name']}, "
                                  "perhaps after an update of briefbench. Start a new experiment.")
            agents[role] = (agent, executable)
            if role == "asker" and exp.get("interview") == "session" and exp[role].get("session_version", "") != agent.session_version:
                raise ConfigError("the interview protocol changed; start a new experiment before spending usage.")
            versions[role] = _version(executable, environ)
            if exp.get("pin_versions") and versions[role] != exp[role]["version"]:
                raise ConfigError(f"the {role} CLI version changed; start a new experiment before spending usage.")
    policy = exp.get("worker_policy")
    if policy:
        expected = {name: _worker_variant(exp["worker"], p["model"], p["effort"], "task-worker")
                    for name, p in policy["definition"]["content"]["profiles"].items()}
        if policy["workers"] != expected:
            raise ConfigError("the frozen policy's worker profiles changed; start a new experiment.")
    for side, worker in list(exp.get("workers", {}).items()) + list((policy or {}).get("workers", {}).items()):
        agent, executable = agents["worker"]
        if (worker["agent"] != exp["worker"]["agent"]
                or _template(agent, executable, _role("worker", scoring), worker["model"], worker["effort"])[1:]
                != worker["argv"][1:]
                or worker["version"] != exp["worker"]["version"]):
            raise ConfigError(f"arm {side.upper()}'s frozen worker settings changed; start a new experiment.")
    if scoring == "check" and not task_file:
        raise UsageError(f"experiment {exp['name']} is scored by the check alone, which runs task files: "
                         "briefbench ab --task <file>, or briefbench tasks for a list of them.")
    root = runner.repo_root(Path(task_file["repo"]) if task_file else cwd)
    commit = runner.commit(root, task_file["commit"]) if task_file and task_file["commit"] else runner.head(root)
    prompt = task_file["prompt"] if task_file else _read_prompt(args, con)
    log_path = prepare(environ)
    # With --only, one arm runs, once: a run, which the bench compares with other runs on the same task file
    # (docs/bench.md). Otherwise both arms run, as a trial, or A twice as a noise check.
    specs = ({args.only: exp[args.only]} if args.only else {"a": exp["a"], "b": exp["a"] if args.aa else exp["b"]})
    first = next(iter(specs))                   # the skill's headless calls run in this arm's folder
    base = {"experiment": exp["name"], "experiment_created": exp.get("created"),
            "repo": {"root": str(root), "commit": commit}}
    if exp.get("workers"):
        base["workers"] = {s: exp["workers"]["a" if args.aa else s] for s in "ab"}
    if exp.get("worker_environment"):
        base["worker_environment"] = exp["worker_environment"]
    if "native_guide" in exp:
        base["native_guide"] = exp["native_guide"]
    con.say(f"Experiment {exp['name']}: " + (f"only arm {args.only.upper()} runs, {specs[args.only]['spec']}."
                                             if args.only else f"A is {exp['a']['spec']}, B is {specs['b']['spec']}"
                                             + (" (noise check: A in both arms)." if args.aa else ".")))
    if runner.dirty(root):
        con.say(f"Uncommitted changes are left out: both arms start from commit {commit[:12]}.")
    if task_file:          # materials are chosen for one-shot handoffs, so the file stands in for the questions
        con.say(f"Task {task_file['id']}, from {task_file['file']}: the task file answers the questions.")
        task_type = task_file["type"]
        settings = {"setup": task_file["setup"], "check": task_file["check"],
                    "protected": _protected(root, task_file["protected"]), "judge_allowed": False}
        if task_file.get("check_metrics"):
            settings["check_metrics"] = task_file["check_metrics"]
        if task_file.get("strict_check_metrics"):
            settings["strict_check_metrics"] = True
        if task_file.get("handoff"):
            settings["handoff"] = task_file["handoff"]
        for mode in ("feedback", "replay"):
            if not (receipt := task_file.get(mode)):
                continue
            settings["strict_check_metrics"] = True
            active = [side for side, spec in specs.items() if (text := packet_prompts.get(spec["spec"]))
                      and hashlib.sha256(text.encode()).hexdigest() == receipt["prompt_sha256"]]
            if active:
                settings["observer"] = (mode, receipt, active)
            if mode == "replay":
                settings["runtimes"] = {name: receipt[name]["path"] for name in ("developer", "affected")}
        answers = {"why": task_file["goal"], "check": task_file["check"], "stretch": ""}
    else:
        excluded = [key for key, question in ELIGIBILITY if con.pick(question, ("y", "n"), "n") == "y"]
        if excluded:
            append(log_path, header("excluded") | base | {"reasons": excluded, "task": {"prompt": prompt}}, secrets)
            con.say("Not a trial: it needs a task you hand off whole. Logged as an exclusion; run the task as usual.")
            return 0
        task_type = con.pick("Task type", experiment.TASK_TYPES)
        settings = _repo_settings(root, con, environ)
        con.say("How the results will be judged. Neither agent sees these answers.")
        saved = settings["check"]
        goal = con.ask("Goal: what should the result achieve? (Enter to skip)")
        typed = con.ask("Check: a command run in each worktree once the agents finish "
                        + ("(Enter keeps it; none for no check this time)" if saved else "(Enter for none)"), saved)
        answers = {"why": goal, "check": "" if typed.strip().lower() == "none" else typed, "stretch": ""}
        if answers["check"] and answers["check"] != saved:
            settings["check"] = answers["check"]
            experiment.save_repo_settings(root, settings, environ)
    if scoring == "check" and not answers["check"]:
        raise UsageError(f"experiment {exp['name']} is scored by the check alone, so every trial needs a check.")
    trial = header("run" if args.only else "aa" if args.aa else "trial") | base
    (data_dir(environ) / "trials").mkdir(mode=0o700, exist_ok=True)    # private, like the data folder it is in
    out = data_dir(environ) / "trials" / trial["id"] / "output"
    out.parent.mkdir(mode=0o700)
    out.mkdir(mode=0o700)
    if task_file:
        # Materials with an answer key: each arm gets its own clone in a randomly named folder under
        # ~/.cache/briefbench-runs, outside the data folder and outside temp, so no git link, sibling or parent leads
        # to the key, the other arm or the records, and a sandboxed worker can't write to the other arm. Each arm also
        # gets a temporary folder of its own, so the two can't see each other's scratch files, and so do the skill's
        # headless calls (h).
        worktrees = runner.add_clones(root, commit, _runs_folder(environ), sides=tuple(specs))
        temps = {s: runner.temp_folder() for s in (*specs, "h")}
        meta = {"root": str(root), "commit": commit, "clones": {s: str(p) for s, p in worktrees.items()},
                "temps": {s: str(p) for s, p in temps.items()}}
        experiment.write_private(out / "meta.json", meta | {"pid": os.getpid()})
    else:
        # The worktrees live in a private temporary folder outside the data folder, so an agent looking around,
        # even a few folders up, finds neither the trial's output (the brief, your answers) nor the saved check.
        place = protect(Path(tempfile.mkdtemp(prefix=f"briefbench-{trial['id']}-")))
        meta = {"root": str(root), "commit": commit, "worktrees": str(place)}
        experiment.write_private(out / "meta.json", meta | {"pid": os.getpid()})
        worktrees = runner.add_worktrees(root, commit, place)
    task = {"type": task_type, "prompt": prompt, "answers": answers, "questions": [], "listed": {}, "headless": []}
    if task_file:
        task["source"] = {key: task_file[key] for key in ("id", "set", "file", "sha256", "stratum")}
    if packet_prompts:
        task["prepared"] = packet_prompts
    stage, keys, confine = "questions", Path(task_file["file"]).parent.parent if task_file else None, None
    headless_role = next((r for r in ("rewriter", "selector", "reviewer") if exp.get(r)), None)
    if task_file and headless_role:    # headless roles can read only visible project context
        found, rewriter = _confinement(worktrees, temps, keys, environ), AGENTS[exp[headless_role]["agent"]]
        confine = {"deny": [p for p in found[first]["deny"] if p != str(temps["h"])] + [str(temps[first])],
                   "tokens": found[first]["tokens"] + [temps[first].name],
                   "env": found["env"] | {"TMPDIR": str(temps["h"])}
                   | ({rewriter.temp_env: str(temps["h"])} if rewriter.temp_env else {})}
    arms = {}
    try:
        try:
            _skill_questions(task, specs, exp, agents, worktrees[first], out, environ, con,
                             facts=task_file["facts"] if task_file else None, confine=confine)
            stage = "rewrite"
            prompts = _render(specs, task, agents, exp, worktrees[first], out, environ, con, confine=confine)
            for side, spec in specs.items():
                if spec["kind"] == "system":
                    data = Path(spec["path"]).read_bytes()
                    if hashlib.sha256(data).hexdigest() != spec["sha256"]:
                        raise ConfigError("The frozen system instruction changed before launch.")
                    settings["system_instructions"] = {side: treatments.system_text(data)}
            workers = {s: exp.get("workers", {}).get("a" if args.aa else s, exp["worker"]) for s in specs}
            if policy and "b" in specs and not args.aa:
                stage = "settings-selection"
                chosen = _select_worker(policy, agents["selector"], exp["selector"], prompts["b"], task,
                                        worktrees[first], out, environ, confine)
                workers["b"] = chosen
                base["workers"]["b"] = chosen
            if exp.get("native_review") and "b" in specs and not args.aa:
                stage = "native-review"
                review = _native_review(agents["reviewer"], exp["reviewer"], commit, task,
                                        worktrees[first], out, environ, confine)
                prompts["b"] = native_review.render(prompts["b"], review)
            if "native_guide" in exp:
                settings["guides"] = {s: native_guide.Guide(agents["worker"][0], worktrees[s], commit, s, out,
                                                           s == "b" and not args.aa, prompts[s]) for s in specs}
                prompts = {s: guide.prompt for s, guide in settings["guides"].items()}
            stage = "run"
            arms = _run_arms(prompts, agents["worker"], exp, settings, answers["check"], worktrees, commit, out,
                             environ, con, role=_role("worker", scoring), keys=keys,
                             temps=temps if task_file else None,
                             workers=workers if exp.get("workers") else None)
            if confine:                          # a headless call that named such a place marks the arms it reached
                for s in specs:
                    reached = _calls_for(specs[s], exp, task["headless"])
                    reached += [c for c in task["headless"] if c["step"] in {f"settings-{s}", f"review-{s}"}]
                    arms[s]["looked_outside"] |= any(c.get("looked_outside") for c in reached)
            # An arm stopped at the timeout is an outcome; one that ended in an error, such as a usage limit or a
            # sandbox that didn't start, measured the service. The message gives each arm's error in the CLI's words.
            said = {s: " ".join(arms[s]["error"].split()).removesuffix(".") for s in specs
                    if arms[s]["error"] and (not arms[s]["timed_out"] or s in settings.get("guides", {}))}
            if scoring == "check" and said:
                cause = (f"arms A and B both reported an error: {said['a']}" if said.get("a") == said.get("b")
                         else "; ".join(f"arm {s.upper()} reported an error: {e}" for s, e in said.items()))
                raise AgentError(f"{scrub(cause, secrets)}. With the check alone deciding, that measures the service, "
                                 "not the prompt, so the trial is logged as failed: rerun its task once.")
        except (AgentError, ConfigError, KeyboardInterrupt) as e:
            if isinstance(e, native_guide.PreflightError):
                stage = "native-guide-preflight"
            append(log_path, header("failed") | base | {"aa": args.aa, "stage": stage, "task": task, "error": str(e),
                                                       "treatments": {s: specs[s]["spec"] for s in specs},
                                                       "versions": versions, "output": str(out), "arms": arms,
                                                       "usage_incomplete": isinstance(e, KeyboardInterrupt)}
                   | ({"only": args.only} if args.only else {}), secrets)
            raise
        for side in specs:                       # written only now that the arms are done
            (out / f"{side}.prompt.md").write_bytes(prompts[side].encode())
            arms[side]["brief"] = _briefing(specs[side], exp, task["headless"])
            if calls := [c for c in task["headless"] if c["step"] in {f"settings-{side}", f"review-{side}"}]:
                arms[side]["preparation"] = {key: sum(c[key] for c in calls) for key in ("tokens", "seconds")}
        decision = verdict = None
        if not args.only:                        # a run is compared later, with other runs on the same task file
            sides = dict(zip(("1", "2"), random.sample(("a", "b"), 2)))
            decision = _decide(arms, sides, answers["check"], specs, out, con, scoring)
            if "judge" in agents and decision["by"] == "you" and _judge_allowed(exp, root, settings, con, environ):
                verdict = _judge(exp, agents["judge"], answers["why"], arms, sides, out, environ, con)
        fidelity = _fidelity(specs, prompts, out, con, ask=scoring != "check")
    finally:
        experiment.write_private(out / "meta.json", meta | {"pid": None})
    trial |= {"task": task,
              "settings": {"setup": settings["setup"], "check": answers["check"], "protected": settings["protected"],
                           "timeout_s": exp["timeout_s"]},
              "treatments": {s: specs[s]["spec"] for s in specs}, "prompts": prompts,
              "worker": {k: exp["worker"][k] for k in ("agent", "model", "version")}, "versions": versions,
              "arms": arms, **({"side": args.only} if args.only else {"decision": decision, "judge": verdict}),
              "fidelity": fidelity, "output": str(out)}
    append(log_path, trial, secrets)
    if args.only:
        _report_run(trial, out, con, environ)
    else:
        _report(trial, specs, root, out, con, environ)
    return 0

def _task_file(args, exp) -> dict | None:
    """The task in `ab --task FILE`, or None without one. A skill treatment's questions need someone to answer them:
    the stand-in requester, frozen with an experiment scored by the check alone since 2026-11-10."""
    if not args.task:
        return None
    if args.prompt or args.file:
        raise UsageError("give the task's prompt, or a task file with --task, not both.")
    if exp.get("scoring", "pick") != "check":
        raise UsageError(f"experiment {exp['name']} is scored by your pick, which a task file can't give. Run task "
                         "files under an experiment frozen with --scoring check.")
    if (any(exp[side]["kind"] in ("skill", "clarified") for side in "ab")
            and exp.get("render") != experiment.RENDER_STAND_IN):
        raise UsageError(f"experiment {exp['name']} has a skill treatment but no stand-in requester to answer its "
                         "questions, so a task file can't run it. Freeze a new experiment with --scoring check.")
    task = tasks.load(args.task)
    tasks.require_check([task])
    if (strata := exp.get("strata")) and task["stratum"] not in (strata["help"], strata["harm"]):
        raise UsageError(f"the task file {task['file']} is of kind {task['stratum']!r}, but experiment {exp['name']} "
                         f"tests only {strata['help']} and {strata['harm']}.")
    if (materials := exp.get("materials")) and task["generator_sha256"] != materials["generator_sha256"]:
        raise UsageError(f"the task file {task['file']} comes from another generator than the one frozen with "
                         f"experiment {exp['name']}.")
    if materials and task["sha256"] not in materials["tasks"]:
        raise UsageError(f"the task file {task['file']} isn't in the task list frozen with experiment {exp['name']}.")
    if materials and task.get("handoff") and materials.get("handoff_observer_sha256") != task["handoff_observer_sha256"]:
        raise ConfigError("The handoff observer changed since the task list was frozen.")
    return task

def _read_prompt(args, con) -> str:
    if args.file:
        text = args.file.read_text(encoding="utf-8")
    elif args.prompt == "-":
        text = con.stdin.read()
        try:
            con.stdin = open("/dev/tty", encoding="utf-8")     # stdin is used up; the questions need the terminal
        except OSError:
            raise UsageError("with -, the questions need a terminal. Use --file instead.") from None
    elif args.prompt:
        text = args.prompt
    else:
        raise UsageError('give the task\'s prompt: briefbench ab "<prompt>", --file PATH, or - to paste it.')
    if not text.strip():
        raise UsageError("the prompt is empty.")
    return text.strip()

def _repo_settings(root: Path, con, environ) -> dict:
    settings = experiment.repo_settings(root, environ)
    if settings is None:
        con.say(f"First trial in {root}. These answers are kept for its later trials.")
        setup = con.ask("Setup command for a fresh checkout, such as `uv sync` (Enter for none)")
        while True:
            try:
                protected = _protected(root, con.ask("Protected paths the agents must not change, such as tests/, "
                                                     "comma-separated (Enter for none)"))
                break
            except UsageError as e:
                con.say(f"briefbench: {e}")
        settings = {"setup": setup, "check": "", "protected": protected, "judge_allowed": None}
        experiment.save_repo_settings(root, settings, environ)
    return settings

def _protected(root: Path, text) -> list[str]:
    """Protected paths as paths inside the repo, relative to its root, which is what git needs in each worktree.
    `text` is what you typed, comma-separated, or a task file's list. An absolute path inside the repo is made
    relative; a path outside it is refused."""
    top, paths = Path(os.path.realpath(root)), []
    for given in (p.strip() for p in (text.split(",") if isinstance(text, str) else text)):
        if given:
            full = Path(os.path.realpath(Path(top, os.path.expanduser(given))))
            try:
                paths.append(full.relative_to(top).as_posix())
            except ValueError:
                raise UsageError(f"{given} is outside the repo, so the agents can't change it in their worktrees. "
                                 "Give paths inside the repo, such as tests/.") from None
    return paths

def _call(pair, role: str, what: str, model, prompt: str, cwd: Path, out: Path, name: str, environ, spent=None,
          skill=None, confine=None, sessions=None, timeout_s=None, parse=None, **slots):
    """One run of an agent CLI as rewriter, asker, stand-in requester or judge. Raises AgentError if it fails. With
    `spent`, a list, appends the call's {step, skill, seconds, tokens}, so briefing time and tokens count in the arm's
    cost. With `confine`, {deny, tokens, env} in a task file's trial, it may not read the denied places, runs in that
    environment, and its output is searched for them afterwards: its entry's looked_outside records a hit."""
    agent, executable = pair
    env = agent_env(environ)
    if confine:
        slots |= {"deny": json.dumps(confine["deny"]),
                  "deny_rules": read_deny_rules(confine["deny"])}
        env = confine["env"]
    command = agent.argv(executable, role, prompt=prompt, model=model or "",
                         temp="" if role == "answerer" else env.get("TMPDIR", ""), **slots)
    if sessions is None:
        [done] = runner.wait([runner.start(command, cwd, env, out / f"{name}.out", out / f"{name}.err")],
                             timeout_s if timeout_s is not None else TIMEOUT_S[role.removeprefix("task-")])
    else:
        if skill not in sessions:
            sessions[skill] = runner.Conversation(command, cwd, env, out / f"{name}.err", agent.turn_done,
                                                  protocol=agent.session(cwd, slots) if agent.session else None)
        try:
            done = sessions[skill].exchange(agent.message(prompt), out / f"{name}.out", TIMEOUT_S["asker"])
        except AgentError:
            if spent is not None:
                spent.append({"step": name, "skill": skill, "seconds": 0, "tokens": None,
                              "usage": None, "cost_usd": None})
            raise
    stdout = (out / f"{name}.out").read_text(encoding="utf-8", errors="replace")
    reply = sessions[skill].protocol.reply() if sessions is not None and agent.session else (parse or agent.parse)(stdout)
    usage, tokens = reply.usage, reply.tokens
    cost = reply.cost_usd
    if sessions is not None and cost is not None:
        cost, sessions[skill].cost = max(0, cost - sessions[skill].cost), cost
    entry = {"step": name, "skill": skill, "seconds": done.seconds, "tokens": tokens,
             "usage": usage, "cost_usd": cost}
    if confine:
        err = sessions[skill].err if sessions is not None else out / f"{name}.err"
        entry["looked_outside"] = _names(agent.actions(stdout) + err.read_text(encoding="utf-8", errors="replace"),
                                         confine["deny"], confine["tokens"], environ)
    if spent is not None:
        spent.append(entry)
    if done.code != 0 or reply.error:
        why = reply.error or ("stopped at the timeout" if done.code is None else f"exit {done.code}")
        raise AgentError(f"the {what} failed ({why}); see {out / name}.err")
    return reply

def _skill_questions(task, specs, exp, agents, readonly_tree, out, environ, con, facts=None, confine=None) -> None:
    """The skill's interview, in turns (since 2026-11-19): each turn the rewriter lists, headless in a worktree it may
    only read, the questions each skill treatment would ask next, given those it asked before and their answers, and
    they are put to you, or with a task file's facts to the stand-in requester. A skill that lists none is done, and
    treatments.MAX_TURNS turns is a safety stop. clarified gets the questions of the experiment's skill treatment.
    With two skills, a turn's questions from both are asked once each, in random order, without saying which skill
    asked: knowing that would unblind your pick. task["questions"] gets {skill, q, a, turn} for each question, in the
    order each skill asked them, with the numbers of the facts the stand-in chose (facts); task["listed"] how many
    questions each skill asked; task["interview"] each skill's {turns, capped}: the turns in which it asked something,
    and whether the safety stop ended them; and task["answered_by"] who answered."""
    sources = {t["spec"]: t for t in specs.values() if t["kind"] == "skill"}
    if any(t["kind"] == "clarified" for t in specs.values()):
        sources |= {t["spec"]: t for t in (exp["a"], exp["b"]) if t["kind"] == "skill"}
    if not sources:
        return
    schema = out / "questions.schema.json"
    session = exp.get("interview") == "session"
    schema.write_text(json.dumps(treatments.INTERVIEW_SCHEMA if session else treatments.QUESTIONS_SCHEMA))
    asked = {spec: [] for spec in sources}            # each skill's questions so far, {q, a, turn} and facts
    asking, done = list(sources), False               # the skills that may still ask
    sessions = {} if session else None
    try:
        _interview(task, sources, asked, asking, exp, agents, schema, readonly_tree, out, environ, con, facts, confine,
                   sessions)
        done = True
    finally:                                          # kept on a failed trial's line too, with the turns it reached
        for process in (sessions or {}).values():
            process.close()
        task["answered_by"] = "you" if facts is None else "stand-in"
        task["listed"] = {spec: len(asked[spec]) for spec in sources}
        task["interview"] = {spec: {"turns": max([x["turn"] for x in asked[spec]], default=0),
                                    "capped": done and spec in asking} for spec in sources}
        task["questions"].extend({"skill": spec} | x for spec in sources for x in asked[spec])
    if session and asking:
        raise AgentError("the interview reached its turn guardrail without a finished brief; comparison incomplete.")
    if not any(asked.values()):
        con.say("No question to ask.")

def _interview(task, sources, asked, asking, exp, agents, schema, readonly_tree, out, environ, con, facts, confine,
               sessions=None):
    """The turns of _skill_questions. `asked` gains each turn's questions and answers, and `asking` keeps the skills
    that asked something in the last turn, so after the safety stop it names the skills the stop ended. With two
    skills, each turn is announced once, without numbering the skills, so the questions of a skill still asking after
    the other stopped don't give away which arm asked them."""
    turn = 0
    while asking and turn < treatments.MAX_TURNS:
        turn += 1
        found = {}
        if len(sources) > 1:
            con.say(("Asking the skills what" if turn == 1 else "Asking the skills what else") + " they would ask you"
                    + (f", turn {turn}" if turn > 1 else "") + f", headless with {exp['rewriter']['agent']}...")
        for spec in asking:
            n = list(sources).index(spec) + 1
            if len(sources) == 1:
                con.say(("Asking the skill what" if turn == 1 else "Asking the skill what else") + " it would ask you"
                        + (f", turn {turn}" if turn > 1 else "") + f", headless with {exp['rewriter']['agent']}...")

            def ask(request, n=n, spec=spec, turn=turn):
                name = f"questions-{n}" + (f".{turn}" if turn > 1 else "")
                (out / f"{name}.request.md").write_bytes(request.encode())
                reply = _call(agents["asker"], "task-interviewer" if sessions is not None else
                              _role("asker", exp.get("scoring", "pick")),
                              "headless list of the skill's questions", exp["rewriter"]["model"], request,
                              readonly_tree, out, name, environ, spent=task["headless"], skill=spec, confine=confine,
                              sessions=sessions, schema=str(schema), schema_json=schema.read_text())
                if runner.changed(readonly_tree):
                    raise AgentError("the rewriter changed files, which it must not do; the trial was stopped.")
                return reply.text
            if sessions is not None:
                recent = [x for x in asked[spec] if x["turn"] == turn - 1]
                listed, brief = treatments.interview(sources[spec], task["prompt"], recent, ask)
                task["headless"][-1]["phase"] = "brief" if brief else "questions"
                if brief:
                    task.setdefault("prepared", {})[spec] = brief
            else:
                listed = treatments.questions(sources[spec], task["prompt"], ask, asked[spec])
            if listed:
                found[spec] = listed
        asking[:] = list(found)
        if not found:
            break
        unique = list(dict.fromkeys(q for questions in found.values() for q in questions))
        if len(found) > 1:
            random.shuffle(unique)
        con.say(("The skill asks:" if turn == 1 else "It asks more:") if len(sources) == 1 else
                ("The skills ask, in random order:" if turn == 1 else "More questions, in random order:"))
        if facts is None:
            answers = {q: (con.ask(f"{q}\n  Your answer (Enter to skip)"), None) for q in unique}
        else:
            answers = _stand_in(task, exp, agents, unique, facts, out, environ, con, turn)
        for spec, questions in found.items():
            asked[spec].extend({"q": q, "a": answers[q][0], "turn": turn}
                               | ({"facts": answers[q][1]} if facts is not None else {}) for q in questions)

def _stand_in(task, exp, agents, asked, facts, out, environ, con, turn=1, *, effort=None, metered=False) -> dict:
    """The stand-in requester's answers to one turn of the skill's questions, from a task file's facts, which only it
    sees: {question: (answer, the numbers of the facts it chose)}. It runs headless in an empty folder of its own, with
    no tools; its call isn't part of an arm's cost, as your answers aren't. With no facts there's nothing to ask it."""
    if not asked or not facts:
        return {q: ("", []) for q in asked}
    con.say(f"The stand-in requester answers from the task's {len(facts)} facts, headless with "
            f"{exp['answerer']['agent']}...")
    work = Path(tempfile.mkdtemp(prefix="briefbench-stand-in-"))
    schema, request = work / "schema.json", treatments.answer_request(task["prompt"], facts, asked)
    schema.write_text(json.dumps(treatments.ANSWERS_SCHEMA))
    name = "answers" + (f".{turn}" if turn > 1 else "")
    (out / f"{name}.request.md").write_bytes(request.encode())
    try:
        (work / "work").mkdir()
        reply = _call(agents["answerer"], "answerer", "stand-in requester", exp["answerer"]["model"], request,
                      work / "work", out, name, environ, spent=task["headless"], schema=str(schema),
                      effort=effort, schema_json=json.dumps(treatments.ANSWERS_SCHEMA),
                      parse=agents["answerer"][0].metered_parse if metered else None)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    found = treatments.stand_in_answers(reply.text, asked, facts)
    for q, (answer, _numbers) in zip(asked, found):
        con.say(f"  {q}\n    {answer or '(no fact answers it, so it is skipped)'}")
    return dict(zip(asked, found))

def _render(specs, task, agents, exp, readonly_tree, out, environ, con, confine=None) -> dict[str, str]:
    """Each arm's prompt. A skill treatment is run headless once, by the rewriter, in a worktree it may only read."""
    rendered, prompts, prompt, asked = dict(task.get("prepared", {})), {}, task["prompt"], task["questions"]
    source = next((t["spec"] for t in (exp["a"], exp["b"]) if t["kind"] == "skill"), None)
    for side, t in specs.items():
        if t["spec"] not in rendered:
            def rewrite(request, side=side):
                (out / f"rewrite-{side}.request.md").write_bytes(request.encode())
                con.say(f"Writing the headless brief with {exp['rewriter']['agent']}...")
                reply = _call(agents["rewriter"], _role("rewriter", exp.get("scoring", "pick")), "headless rewrite",
                              exp["rewriter"]["model"], request, readonly_tree, out, f"rewrite-{side}", environ,
                              spent=task["headless"], skill=specs[side]["spec"], confine=confine)
                if runner.changed(readonly_tree):
                    raise AgentError("the rewriter changed files, which it must not do; the trial was stopped.")
                return reply.text
            mine = [x for x in asked if x["skill"] == (source if t["kind"] == "clarified" else t["spec"])]
            rendered[t["spec"]] = treatments.render(t, prompt, mine, rewrite)
        prompts[side] = rendered[t["spec"]]
    return prompts

def _select_worker(policy, pair, selector, prompt, task, tree, out, environ, confine):
    request = settings_policy.request(policy["definition"], prompt)
    (out / "settings-b.request.md").write_bytes(request.encode())
    reply = _call(pair, "task-rewriter", "settings selection", selector["model"], request, tree, out,
                  "settings-b", environ, spent=task["headless"], confine=confine,
                  effort=selector["effort"], timeout_s=selector["timeout_s"])
    if reply.tokens is None:
        raise AgentError("settings selection reported unknown usage; no worker was started")
    if runner.changed(tree):
        raise AgentError("the settings selector changed files; no worker was started")
    name, _profile, reason = settings_policy.selected(policy["definition"], reply.text)
    task["settings_selection"] = {"profile": name, "reason": reason, "policy_sha256": policy["definition"]["sha256"]}
    return policy["workers"][name]

def _native_review(pair, reviewer, commit, task, tree, out, environ, confine):
    reply = _call(pair, "task-reviewer", "native review", reviewer["model"], "", tree, out,
                  "review-b", environ, spent=task["headless"], confine=confine,
                  effort=reviewer["effort"], commit=commit, timeout_s=reviewer["timeout_s"])
    if reply.tokens is None or not reply.text.strip():
        raise AgentError("native review lacks metered findings; no repair worker was started")
    if runner.changed(tree):
        raise AgentError("the native reviewer changed files; no repair worker was started")
    task["native_review"] = {"commit": commit, "completed": True, "step": "review-b",
                             "model": reviewer["model"], "effort": reviewer["effort"]}
    return reply.text

def _calls_for(t, exp, headless) -> list[dict]:
    """The headless calls an arm's prompt needed: a skill's questions and its rewrite, or for clarified the questions
    of the experiment's skill; none for original and snippet, and never the stand-in requester's."""
    if t["kind"] == "clarified":
        source = next(x["spec"] for x in (exp["a"], exp["b"]) if x["kind"] == "skill")
        return [c for c in headless if c["skill"] == source and c["step"].startswith("questions-")
                and c.get("phase") != "brief"]
    return [c for c in headless if c["skill"] == t["spec"]] if t["kind"] == "skill" else []

def _briefing(t, exp, headless) -> dict | None:
    """The headless calls an arm's prompt needed (_calls_for), as {seconds, tokens}. tokens is null when a call didn't
    report them; None for original and snippet, which need no call."""
    if t["kind"] not in ("skill", "clarified"):
        return None
    calls = _calls_for(t, exp, headless)
    tokens = [c["tokens"] for c in calls]
    return {"seconds": round(sum(c["seconds"] for c in calls), 1),
            "tokens": None if any(x is None for x in tokens) else sum(tokens)}

def _run_arms(prompts, worker, exp, settings, check, worktrees, commit, out, environ, con, role="worker",
              keys=None, temps=None, workers=None) -> dict:
    """The arms, one for each prompt (both, or one in a run), at once, then the check in each. role is the worker's
    template: worker may run the check command itself; task-worker, for experiments scored by the check alone, never
    gets it. With keys, the folder that holds the task files and answer keys, the trial runs a task file: each arm
    works with its own temporary folder (temps) and is kept from reading the data folder, the keys, the other arm's
    folders, any other trial's leftover clone, the bench's own source and other sessions' files (PRIVATE_PLACES).
    Nothing in its environment names those places, and its output is searched for them afterwards;
    arms.<side>.looked_outside records a hit."""
    sides = list(prompts)
    if settings["setup"]:
        con.say("Running the setup command in " + ("both worktrees..." if len(sides) == 2 else "the worktree..."))
        done = runner.wait([runner.start(settings["setup"], worktrees[s], agent_env(environ), out / f"{s}.setup.log")
                            for s in sides], TIMEOUT_S["setup"])
        if any(d.code != 0 for d in done):
            raise AgentError(f"the setup command failed; see {display_path(out, environ)}/"
                             + " and ".join(f"{s}.setup.log" for s in sides))
    agent, executable = worker
    workers = workers or exp.get("workers") or {s: exp["worker"] for s in sides}
    con.say(("Running both arms" if len(sides) == 2 else f"Running arm {sides[0].upper()}")
            + f" with {exp['worker']['agent']} (at most {exp['timeout_s'] / 60:g} minutes)...")
    audit, env = keys is not None, agent_env(environ)
    private, tokens, envs = {s: [] for s in sides}, {s: [] for s in sides}, {s: env for s in sides}
    if audit:
        found = _confinement(worktrees, temps, keys, environ)
        for s in sides:
            private[s], tokens[s] = found[s]["deny"], found[s]["tokens"]
            envs[s] = found["env"] | {"TMPDIR": str(temps[s])} | ({agent.temp_env: str(temps[s])}
                                                                  if agent.temp_env else {})
    runtime_root = ""
    if runtimes := settings.get("runtimes"):
        grader = next(((a, path) for a in AGENTS.values() if "confined-grader" in a.roles and (path := a.find())), None)
        if not audit or role != "task-worker" or not agent.confines_reads or not grader:
            raise ConfigError("Runtime replay requires the confined task worker and grader.")
        ordinary = Path(runtimes["developer"])
        runtime_root = str(ordinary.parents[1])
        for s in sides:
            private[s].append(str(Path(runtimes["affected"]).parents[1]))
            envs[s] |= {"PATH": str(ordinary.parent) + os.pathsep + envs[s]["PATH"],
                        "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "xcrun_nocache": "1"}
    if variables := runner.worker_environment_variables(exp):
        envs = {side: values | variables for side, values in envs.items()}
    commands = {s: agent.argv(executable, role, prompt=prompts[s], model=workers[s]["model"] or "",
                              effort=workers[s].get("effort", ""), check=check, deny=json.dumps(private[s]),
                              temp=str(temps[s]) if temps else "", runtime=runtime_root,
                              deny_rules=read_deny_rules(private[s])) for s in sides}
    for side, instruction in settings.get("system_instructions", {}).items():
        commands[side][1:1] = [exp["system_append_flag"], instruction]
    guides, guide_receipts = settings.get("guides", {}), {}
    for s, guide in guides.items():
        commands[s], guide_receipts[s] = guide.start(commands[s], worktrees[s], envs[s])
    mode = None
    if settings.get("observer"):
        mode, receipt, selected = settings["observer"]
        watched = {s: worktrees[s] for s in selected}
        observer = (feedback.observe(watched, receipt) if mode == "feedback"
                    else operational_replay.observe(watched, receipt, *grader, environ))
    else:
        observer = handoff.observe(worktrees, settings.get("handoff"))
    with observer as (observe, receipts):
        procs = [runner.start(commands[s], worktrees[s], envs[s], out / f"{s}.out", out / f"{s}.err") for s in sides]
        def active_sides():
            return {s for s, proc in zip(sides, procs) if proc.poll() is None}

        poll = observe
        if mode == "feedback":
            poll = lambda: observe(active_sides())
        elif mode == "replay":
            poll = lambda: observe(active_sides)
        finished = runner.wait(procs, exp["timeout_s"], poll)
    arms = {}
    for s, done in zip(sides, finished):
        stdout = (out / f"{s}.out").read_text(encoding="utf-8", errors="replace")
        guide_record, changed_guide = None, False
        if guide := guides.get(s):
            received = agent.retry_receipt(stdout)
            reply = received.reply
            guide_record = guide.finish(guide_receipts[s], received.session_id)
            changed_guide = guide.cleanup()
        else:
            reply = agent.parse(stdout)
        protected_changed = runner.restore_protected(worktrees[s], commit, settings["protected"])
        arms[s] = {"exit_code": done.code, "timed_out": done.code is None, "seconds": done.seconds,
                   "tokens": reply.tokens, "model": reply.model, "error": reply.error,
                   "usage": reply.usage, "cost_usd": reply.cost_usd,
                   "protected_changed": protected_changed or changed_guide,
                   "diff": runner.save_diff(worktrees[s], commit, out / f"{s}.diff"), "check": None}
        if guide_record:
            arms[s]["native_guide"] = guide_record
            if not guide_record["verified"] or reply.model != workers[s]["model"] or not reply.tokens:
                arms[s]["error"] = reply.error or "the native guide, worker identity or complete usage was unverified"
        if exp.get("workers"):
            arms[s]["worker"] = workers[s]
        if s in settings.get("system_instructions", {}):
            arms[s]["system_instruction_sha256"] = exp[s]["sha256"]
        if settings.get("handoff"):
            arms[s]["handoff"] = receipts.get(s)
        if mode and s in receipts:
            arms[s][mode] = receipts[s]
            if mode == "replay" and any((receipts[s].get(action) or {}).get("status") == "unavailable"
                                        for action in operational_replay.ACTIONS):
                arms[s]["error"] = arms[s]["error"] or "the confined incident replay was unavailable"
        if audit:
            seen = (agent.actions(stdout)
                    + (out / f"{s}.err").read_text(encoding="utf-8", errors="replace"))     # not the CLI's own start-up report
            arms[s]["looked_outside"] = _names(seen, private[s], tokens[s], environ)
    if check:
        con.say("Running your check in " + ("both worktrees..." if len(sides) == 2 else "the worktree..."))
        env = agent_env(environ)      # the check runs, like the agents, without API key variables
        if audit:                     # one after the other, so two checks can't collide on a shared file or port
            done = [runner.wait([runner.start(check, worktrees[s],
                                env | {"BRIEFBENCH_HANDOFF": json.dumps(receipts.get(s))} if settings.get("handoff") else env,
                                out / f"{s}.check.log")],
                                TIMEOUT_S["check"])[0] for s in sides]
        else:
            done = runner.wait([runner.start(check, worktrees[s], env, out / f"{s}.check.log") for s in sides],
                               TIMEOUT_S["check"])
        for s, d in zip(sides, done):
            arms[s]["check"] = {"exit_code": d.code, "seconds": d.seconds,
                                "passed": d.code == 0 and not arms[s]["protected_changed"]}
            if metrics := settings.get("check_metrics"):
                try:
                    reported = json.loads(runner.tail(out / f"{s}.check.log", 1))
                except ValueError:
                    reported = None
                arms[s]["check"]["metrics"] = {k: reported[k] for k in metrics if isinstance(reported, dict)
                                               and type(reported.get(k)) is bool}
                if settings.get("strict_check_metrics") and (d.code not in (0, 1)
                        or set(arms[s]["check"]["metrics"]) != set(metrics)):
                    arms[s]["error"] = arms[s]["error"] or "the independent final check did not report all grades"
    return arms

def _confinement(worktrees, temps, keys, environ) -> dict:
    """What each arm of a task file's trial or run may not read: the data folder, the keys, the other arm's folders and
    the skill's headless calls' temporary folder (h), any other trial's leftover clone, the bench's own source and
    other sessions' files (PRIVATE_PLACES). {side: {deny, tokens}}, where tokens are folder names that give those
    places away, and under env the environment to start from, with nothing in it naming them."""
    homes = [w.parent for w in worktrees.values()]
    shared = [p for p in [data_dir(environ), Path(keys), *_bench_places(), *_private_places(environ), temps.get("h")]
              if p and not any(p == h or p in h.parents for h in homes)]    # never a folder an arm works in
    # Nothing in the environment points at those places: no BRIEFBENCH_HOME, no variable naming one, such as the
    # bench's virtual environment, and no PATH entry inside one.
    env = {k: v for k, v in agent_env(environ).items() if k not in ("BRIEFBENCH_HOME", "PWD", "OLDPWD")
           and (k == "PATH" or not any(str(p) in v for p in shared))}
    env["PATH"] = os.pathsep.join(d for d in env.get("PATH", "").split(os.pathsep)
                                  if not any(_inside(d, p) for p in shared))
    found = {"env": env}
    for s in worktrees:
        mine, others = worktrees[s].parent, [o for o in worktrees if o != s]     # in a run, no other arm
        places = [data_dir(environ), *(worktrees[o].parent for o in others), *(temps[o] for o in others), *shared]
        places += [p for p in mine.parent.iterdir() if p != mine]      # other trials' leftover clones
        # never a folder the arm works in, such as a keys folder that happens to sit above the runs folder
        found[s] = {"deny": list(dict.fromkeys(str(p) for p in places if p != mine and p not in mine.parents)),
                    "tokens": [data_dir(environ).name, *(worktrees[o].parent.name for o in others),
                               *(temps[o].name for o in others)]}
    return found

def _decide(arms, sides, check, specs, out, con, scoring="pick") -> dict:
    if check and arms["a"]["check"]["passed"] != arms["b"]["check"]["passed"]:
        return {"by": "check", "winner": "a" if arms["a"]["check"]["passed"] else "b", "sides": sides,
                "pick": None, "guess": None, "tie": None}
    if scoring == "check":            # the check alone: both passing or both failing is a tie, and nobody picks.
        # tie stays null, as it is whenever nobody picked; check_tie records what the check found.
        return {"by": "check", "winner": "tie", "sides": sides, "pick": None, "guess": None, "tie": None,
                "check_tie": "both_passed" if arms["a"]["check"]["passed"] else "both_failed"}
    con.say("\nYour blind pick. The sides are in random order; look at the diffs, not at the agents' own words.")
    for n, s in sides.items():
        arm, d = arms[s], arms[s]["diff"]
        shutil.copyfile(out / f"{s}.diff", out / f"side-{n}.diff")
        result = (("changed protected paths, which were put back" + (", so it fails the check" if arm["check"] else ""))
                  if arm["protected_changed"] else "no check" if not arm["check"]
                  else f"check {'passed' if arm['check']['passed'] else 'failed'} (exit {arm['check']['exit_code']})")
        con.say(f"\nSide {n}: {result}; {d['files']} file{'s' if d['files'] != 1 else ''} changed, "
                f"+{d['insertions']} -{d['deletions']}" + (", stopped at the timeout" if arm["timed_out"] else ""))
        con.say(f"  diff: {out / f'side-{n}.diff'}")
        if arm["check"]:
            shutil.copyfile(out / f"{s}.check.log", out / f"side-{n}.check.log")
            if shown := runner.tail(out / f"{s}.check.log", 8):
                con.say("  " + shown.replace("\n", "\n  "))
    pick = con.pick("\nWhich side is better? 1, 2, or t for a tie", ("1", "2", "t"))
    tie = None
    if pick == "t":
        tie = ("both_acceptable" if con.pick("Are both good enough to keep? y if both are, n if neither is",
                                             ("y", "n")) == "y" else "both_unacceptable")
    guess = None
    if specs["a"]["spec"] != specs["b"]["spec"]:
        guess = con.pick(f"Which side do you think got B ({specs['b']['spec']})? 1 or 2, or Enter to skip",
                         ("1", "2", ""), "") or None
    return {"by": "you", "winner": "tie" if pick == "t" else sides[pick], "sides": sides, "pick": pick,
            "guess": guess, "tie": tie}

def _fidelity(specs, prompts, out, con, ask=True) -> dict | None:
    """Your review of each brief against what you asked, after the pick so it can't sway it. Returns {side:
    {added, dropped, changed}}, each True, False or None when skipped, or None when no arm got a brief. Without ask,
    under the check alone, nobody is there: each brief is recorded unreviewed, every answer None, until you review it
    apart from the outcomes."""
    review = {}
    for s in specs:
        if specs[s]["kind"] != "skill" or (s == "b" and "a" in specs and specs["b"]["spec"] == specs["a"]["spec"]):
            continue                                 # in a noise check, both arms got the same brief
        if not ask:
            con.say(f"Arm {s.upper()}'s brief ({specs[s]['spec']}) waits for your fidelity review, made apart from the "
                    "outcomes with briefbench review.")
            review[s] = {key: None for key, _question in FIDELITY}
            continue
        con.say(f"\nNow check the brief that arm {s.upper()} got ({specs[s]['spec']}) against what you asked. It is "
                f"also in {out / f'{s}.prompt.md'}. Answer y or n, or press Enter to skip a question.\n")
        con.say("  " + prompts[s].rstrip().replace("\n", "\n  ") + "\n")
        review[s] = {key: {"y": True, "n": False, "": None}[con.pick(question, ("y", "n", ""), "")]
                     for key, question in FIDELITY}
    return review or None

def _judge_allowed(exp, root, settings, con, environ) -> bool:
    if settings.get("judge_allowed") is None:
        settings["judge_allowed"] = con.pick(
            f"The judge sends both diffs and check output to {exp['judge']['vendor']}, through {exp['judge']['agent']} "
            "on your plan. Allow it for this repo?", ("y", "n"), "n") == "y"
        experiment.save_repo_settings(root, settings, environ)
    return settings["judge_allowed"]

def _judge(exp, pair, goal, arms, sides, out, environ, con) -> dict:
    """The judge's ruling in both orders, recorded beside your pick. A failure is recorded and never stops a trial."""
    con.say(f"Asking the judge, {exp['judge']['agent']}, in both orders...")
    material = {n: judge.material((out / f"{s}.diff").read_text(encoding="utf-8", errors="replace"), arms[s]["check"],
                                  runner.tail(out / f"{s}.check.log", 40), arms[s]["protected_changed"])
                for n, s in sides.items()}
    (out / "judge").mkdir(exist_ok=True)
    # Each call runs in its own empty folder outside the trial: a CLI that can read files must find neither the
    # prompts, the briefs nor its own verdict in the other order nearby.
    work = Path(tempfile.mkdtemp(prefix="briefbench-judge-"))
    schema = work / "schema.json"
    schema.write_text(json.dumps(judge.SCHEMA))
    calls = []

    def call(prompt):
        prompt = scrub(prompt, secret_values(environ))   # the check's output goes to another vendor: no key values
        calls.append(prompt)
        cwd = work / f"order-{len(calls)}"
        cwd.mkdir()
        return _call(pair, "judge", "judge", exp["judge"]["model"], prompt, cwd, out / "judge", f"order-{len(calls)}",
                     environ, schema=str(schema), schema_json=json.dumps(judge.SCHEMA)).text
    try:
        ruling = judge.rule(goal, material, call)
    except (BriefbenchError, OSError, ValueError) as e:
        ruling = {"orders": [], "winner": None, "error": str(e)}
    finally:
        shutil.rmtree(work, ignore_errors=True)
    winner = ruling["winner"]
    return {"agent": exp["judge"]["agent"], "model": exp["judge"]["model"], **ruling,
            "winner": sides.get(winner, winner)}

def _report(trial, specs, root, out, con, environ) -> None:
    decision, arms, sides = trial["decision"], trial["arms"], trial["decision"]["sides"]
    con.say(f"\nSide 1 was {sides['1'].upper()} ({specs[sides['1']]['spec']}); side 2 was "
            f"{sides['2'].upper()} ({specs[sides['2']]['spec']}).")
    winner = decision["winner"]
    tie = {"both_acceptable": " (both good enough)", "both_unacceptable": " (neither good enough)",
           "both_passed": " (both passed the check)", "both_failed": " (both failed the check)"}.get(
        decision.get("check_tie") or decision.get("tie"), "")
    con.say(f"Result: {f'a tie{tie}' if winner == 'tie' else f'{winner.upper()} wins'}, decided by "
            f"{'the check' if decision['by'] == 'check' else 'you'}.")
    if verdict := trial["judge"]:
        con.say("The judge: " + (f"failed ({verdict['error']}); the trial is yours alone." if verdict.get("error")
                                 else f"skipped ({verdict['skipped']})." if verdict.get("skipped")
                                 else "a tie in both orders." if verdict["winner"] == "tie"
                                 and all(o["verdict"] == "[[A=B]]" for o in verdict["orders"])
                                 else "a tie: its verdict changed with the order." if verdict["winner"] == "tie"
                                 else f"{verdict['winner'].upper()} wins, in both orders."))
    for s in "ab":
        arm = arms[s]
        con.say(f"  {s.upper()}: {arm['seconds']:g} s, "
                + (f"{arm['tokens']:,} tokens" if arm["tokens"] else "tokens not reported")
                + (f", {arm['error']}" if arm["error"] else ""))
    if winner in ("a", "b") and arms[winner]["diff"]["bytes"]:
        con.say(f"Keep the winner: git -C {shlex.quote(str(root))} apply {shlex.quote(str(out / f'{winner}.diff'))}")
    elif winner == "tie":
        con.say(f"To keep either one: git -C {shlex.quote(str(root))} apply {shlex.quote(str(out))}/a.diff "
                "(or b.diff)")
    con.say(f"Logged. Each arm's prompt, diff and logs are in {display_path(out, environ)}; the worktrees stay "
            "until `briefbench clean`.")

def _report_run(run, out, con, environ) -> None:
    side = run["side"]
    arm, spec = run["arms"][side], run["treatments"][side]
    con.say(f"\nArm {side.upper()} ({spec}): the check {'passed' if arm['check']['passed'] else 'failed'}; "
            f"{arm['seconds']:g} s, " + (f"{arm['tokens']:,} tokens" if arm["tokens"] else "tokens not reported")
            + (f", {arm['error']}" if arm["error"] else "") + ".")
    con.say(f"Logged as a run. Its prompt, diff and logs are in {display_path(out, environ)}; the clone stays until "
            "`briefbench clean`.")


# ----------------------------------------------------------------------------- score and clean

def cmd_score(args, con, environ, cwd, secrets) -> int:
    exp = experiment.load(args.name, environ)
    path = data_dir(environ) / "log.jsonl"
    entries = read_entries(path) if path.exists() else []
    result = score.summary(exp, entries) if args.json or args.stage_brief else {}
    if args.stage_brief:
        route = result.get("brief", {})
        if route.get("action") != "review":
            raise UsageError("No eligible Brief comparison. Check the stage, baseline and score blockers.")
        for side in "ab":
            treatments.check_unchanged(exp[side])
        folder = Path(exp["b"]["path"])
        target = path.parent / ("brief-review-" + route["candidate"])
        if any(os.path.lexists(p/".git") for p in target.resolve().parents):
            raise UsageError("Keep private review copies outside version control.")
        try:
            draft = (folder/"SKILL.md").read_bytes()
            if (hashlib.sha256(b"SKILL.md\0" + draft + b"\0").hexdigest() != route["candidate"]
                    or len(draft.splitlines()) > 150 or not exp["b"].get("version")):
                raise UsageError("Expected one versioned SKILL.md of at most 150 lines matching the frozen folder.")
            prepare(environ)
            if not target.exists():
                target.mkdir(mode=0o700)
                with log.file_in(target/"SKILL.md", "wb") as stream:
                    stream.write(draft)
            if log.linked(target) or log.linked(target/"SKILL.md") or treatments.folder_sha256(target)!=route["candidate"]:
                raise ConfigError("Private review copy differs. Preserve it and review the conflict.")
        except OSError as error:
            raise ConfigError("Cannot stage the frozen candidate in private storage.") from error
        route["private_review"] = target.name
    text = json.dumps(result, indent=2, ensure_ascii=False) if args.json else score.report(exp, entries)
    if args.stage_brief and not args.json:
        text += f"\nPrivate review copy · {target.name} · compare against {route['baseline']}. Nothing installed."
    con.stdout.write(strip_controls(scrub(text, secrets)) + "\n")
    return 0

def cmd_clean(args, con, environ, cwd, secrets) -> int:
    removed = 0
    for meta in sorted((data_dir(environ) / "trials").glob("*/output/meta.json")):
        info = json.loads(meta.read_text())
        if info.get("pid") and _alive(info["pid"]):
            continue                                         # a trial still running
        for clone in (info.get("clones") or {}).values():    # a task file's arms: a clone each, in its own folder
            if Path(clone).exists():
                runner.discard_clone(clone, _runs_folder(environ))
                removed += 1
        for folder in (info.get("temps") or {}).values():    # and a temporary folder each
            runner.discard_temp(folder)
        if info.get("clones"):
            continue
        folder = Path(info.get("worktrees") or meta.parent.parent)   # older trials kept them beside the output
        for side in ("a", "b"):
            if (folder / side).exists():
                if Path(info["root"]).is_dir():
                    runner.git(info["root"], "worktree", "remove", "--force", str(folder / side), check=False)
                shutil.rmtree(folder / side, ignore_errors=True)
                removed += 1
        if info.get("worktrees") and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
        if Path(info["root"]).is_dir():
            runner.git(info["root"], "worktree", "prune", check=False)
    con.say(f"Removed {removed} worktree{'s' if removed != 1 else ''}. Each trial's diffs, prompts and logs stay in "
            f"{display_path(data_dir(environ) / 'trials', environ)}.")
    return 0

def _alive(pid: int) -> bool:
    if os.name == "nt":  # os.kill(pid, 0) would terminate the process on Windows.
        import ctypes as c
        api = c.WinDLL("kernel32", use_last_error=True)
        api.OpenProcess.restype = c.c_void_p
        handle = api.OpenProcess(0x100000, False, pid)
        if not handle:
            return c.get_last_error() != 87
        try:
            return api.WaitForSingleObject(c.c_void_p(handle), 0) != 0
        finally:
            api.CloseHandle(c.c_void_p(handle))
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:          # someone else's process: it exists
        pass
    return True


COMMANDS = {"init": cmd_init, "ab": cmd_ab, "score": cmd_score, "clean": cmd_clean}
