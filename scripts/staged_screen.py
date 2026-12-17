"""F20 on two existing integration cases and the shared routine control."""
import hashlib
from pathlib import Path
import runpy

from briefbench import staged_workflow
from briefbench.errors import ConfigError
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
    return _paired["run_fixed"](recipe, args, env, agreed, usage, fallback, BANK, ID, "F20", worker_settings,
                                lambda: select(tasks,regression_tasks), staged_workflow.Study,
                                ("full-plan controls","staged sessions including retries"), GRADER)

def report(records, usage):
    return _paired["workflow_report"](records, usage, f"{BANK}.{ID}", "F20 staged changes", staged=True)
