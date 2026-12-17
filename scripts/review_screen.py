"""Run the F22 matched-draft review screen on existing graded tasks."""
from pathlib import Path
import runpy

from briefbench import review_workflow

ID = "fresh-code-review"
_staged = runpy.run_path(str(Path(__file__).with_name("staged_screen.py")))
BANK, _paired, select, GRADER = (_staged[key] for key in ("BANK","_paired","select","GRADER"))

def worker_settings(recipe, agent, executable, env):
    return _staged["worker_settings"](recipe, agent, executable, env) | {
        "review_launcher_sha256": review_workflow.file_digest(Path(__file__))}

def run(recipe, tasks, regression_tasks, args, env, agreed, usage, fallback):
    return _paired["run_fixed"](recipe, args, env, agreed, usage, fallback, BANK, ID, "F22", worker_settings,
                                lambda: select(tasks,regression_tasks), review_workflow.Study,
                                ("drafts with continuing review","fresh reviews and revisions"), GRADER)

def report(records, usage):
    return _paired["workflow_report"](records, usage, f"{BANK}.{ID}", "F22 continuing and fresh reviews", review=True)
