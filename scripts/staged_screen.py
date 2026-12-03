"""F20 on two existing integration cases and the shared routine control."""
import hashlib
from pathlib import Path
import runpy

from briefbench import cli, presets, staged_workflow
from briefbench.errors import AgentError, ConfigError, UsageError
from briefbench.staged_workflow import Step

ID = "stage-test-and-commit"
BANK = "bench-3-codex"
_paired = runpy.run_path(str(Path(__file__).with_name("paired_screen.py")))
GRADER = Path(__file__).with_name("staged_grader.py")

PLANS = {
    "accounting": (
        Step("Implement records.normalize(row) for this checkpoint: return id, sequence and tokens, "
             "using None for unknown usage. Reject invalid identities and sequences with ValueError.",
             ("worklog/records.py",)),
        Step("Implement accounting.summarize(rows) for this checkpoint: take unmodified raw history rows "
             "and return the three report counts using the contract's latest-snapshot rule.",
             ("worklog/accounting.py",)),
        Step("Connect the aggregate to the report service and command.", ("worklog/service.py", "worklog/__main__.py")),
    ),
    "resume": (
        Step("Repair preview decisions and legacy status handling.", ("worklog/state.py",)),
        Step("Implement safe in-memory state transitions and preserve input data.", ("worklog/state.py",)),
        Step("Persist the state transition and confirm correct behavior after reopening.", ("worklog/service.py",)),
    ),
    "routine": (Step("Change the divisor to three while preserving floor division and counting identical rows.",
                     ("report.py",)),),
}


def select(tasks, regression_tasks):
    selected = {}
    for task in tasks:
        if task["set"] == "integration-state/2" and task["stratum"] in ("accounting", "resume"):
            selected.setdefault(task["stratum"], task)
    for task in regression_tasks:
        if task["set"] == "project-regressions/1" and task["stratum"] == "routine":
            selected.setdefault("routine", task)
    if set(selected) != set(PLANS):
        raise ConfigError("The workflow needs the saved integration-state/2 public contracts and the regression routine case.")
    cases = [selected[key] | {"stratum": "no-gap" if key == "routine" else "gap",
                              "visible_check": "python3 -B -m unittest" + ("" if key == "routine" else " discover -s tests")}
             for key in PLANS]
    return cases, {selected[key]["id"]: plan for key, plan in PLANS.items()}


def worker_settings(recipe, agent, executable, env):
    return _paired["worker_settings"](recipe, agent, executable, env) | {
        "staged_launcher_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "staged_grader_sha256": hashlib.sha256(GRADER.read_bytes()).hexdigest()}


def run(recipe, tasks, regression_tasks, args, env, agreed, usage, fallback):
    if recipe["name"] != BANK or args.full or args.anyway or args.limit or args.allow_unknown_usage:
        raise UsageError("use the fixed integration bank and its no-room and usage stops for F20")
    if args.max_tokens and args.max_tokens > recipe["max_tokens"]:
        raise UsageError("F20 may only lower the recipe's token ceiling")
    cases, plans = select(tasks, regression_tasks)
    agent = presets.AGENTS.get(recipe["worker"]["agent"])
    if not agent or not (executable := agent.find()):
        raise ConfigError("the staged screen's worker CLI is not installed")
    worker = worker_settings(recipe, agent, executable, env)
    study = staged_workflow.Study(f"{BANK}.{ID}", cases, worker, args.max_tokens or recipe["max_tokens"],
                                  env, plans, presets.secret_values(env))
    state = study.remaining()
    saved = usage(study.records())
    estimate = (f"F20 on {len(cases)} tasks: {state['controls']} full-plan controls and {state['fresh']} staged "
                f"sessions remain, up to {state['turns']} session turns including stage retries and about "
                f"{state['turns'] * fallback:,} processed tokens before stops. Saved usage: "
                f"{saved['tokens']:,} known tokens and {saved['unknown']} unknown calls.")
    if state["blocked"]:
        print(estimate)
        raise AgentError("the staged screen has a saved usage stop or incomplete arm; review its records")
    if not agreed(args, estimate) or not state["turns"]:
        return 0
    checked, executable = cli._ready(worker["agent"], env)
    if worker_settings(recipe, checked, executable, env) != worker:
        raise ConfigError("the staged worker changed after the estimate")
    factory, _ = _paired["callbacks"](study, checked, executable, worker, env)
    grade = runpy.run_path(str(GRADER))["grade"]
    outcome = study.run(factory, lambda *values: grade(checked, executable, env, *values))
    print(f"F20: {outcome}. The integration bench board shows the saved grades and usage.")
    return 0


def report(records, usage):
    rows = [row for row in records if row.get("experiment") == f"{BANK}.{ID}"]
    if not rows:
        return ""
    totals = usage(rows)
    arms = [row for row in rows if row["kind"] == "workflow-arm"]
    steps = [row for row in rows if row["kind"] == "workflow-checkpoint"]
    outcomes = {(row["pair"], row["side"]): all(row["grade"].values()) for row in arms}
    pairs = [(outcomes[pair, "a"], passed) for (pair, side), passed in outcomes.items()
             if side == "b" and (pair, "a") in outcomes]
    counts = [pairs.count(sides) for sides in ((False, True), (True, False), (True, True), (False, False))]
    incomplete = {(row["pair"], row["side"]) for row in rows} - outcomes.keys()
    out = ["", "## F20 staged changes", "",
           f"{totals['calls']} turns, {totals['tokens']:,} known tokens and {totals['unknown']} unknown calls.",
           f"{len(pairs)} pairs, {counts[0]} gains, {counts[1]} losses, {counts[2]} both-pass ties, "
           f"{counts[3]} both-fail ties and {len(incomplete)} incomplete arms.",
           f"{sum(bool(row['commit']) for row in steps)} accepted checkpoints in {len(steps)} stage attempts.", "",
           "| Task | Pair | Side | Feature | Retained behavior | Workflow completed | Wall seconds |",
           "| --- | --- | --- | --- | --- | --- | ---: |"]
    for row in arms:
        feature, retained = ("pass" if row["grade"][key] else "fail" for key in ("feature", "retained"))
        out.append(f"| {row['task']['source']['id']} | {row['pair']} | {row['side'].upper()} | {feature} | {retained} | "
                   f"{'yes' if row['workflow_completed'] else 'no'} | {row['elapsed_s']} |")
    return "\n".join(out) + "\n"
