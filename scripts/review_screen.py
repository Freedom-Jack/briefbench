"""Run the F22 matched-draft review screen on existing graded tasks."""
from pathlib import Path
import runpy

from briefbench import cli, presets, review_workflow
from briefbench.errors import AgentError, ConfigError, UsageError

ID = "fresh-code-review"
_staged = runpy.run_path(str(Path(__file__).with_name("staged_screen.py")))
BANK = _staged["BANK"]


def worker_settings(recipe, agent, executable, env):
    return _staged["worker_settings"](recipe, agent, executable, env) | {
        "review_launcher_sha256": review_workflow.file_digest(Path(__file__))}


def run(recipe, tasks, regression_tasks, args, env, agreed, usage, fallback):
    if recipe["name"] != BANK or args.full or args.anyway or args.limit or args.allow_unknown_usage:
        raise UsageError("use the fixed integration bank and its no-room and usage stops for F22")
    if args.max_tokens and args.max_tokens > recipe["max_tokens"]:
        raise UsageError("F22 may only lower the recipe's token ceiling")
    cases, plans = _staged["select"](tasks, regression_tasks)
    agent = presets.AGENTS.get(recipe["worker"]["agent"])
    if not agent or not (executable := agent.find()):
        raise ConfigError("the review screen's worker CLI is not installed")
    worker = worker_settings(recipe, agent, executable, env)
    study = review_workflow.Study(f"{BANK}.{ID}", cases, worker, args.max_tokens or recipe["max_tokens"],
                                  env, plans, presets.secret_values(env))
    state = study.remaining()
    saved = usage(study.records())
    estimate = (f"F22 on {len(cases)} tasks: {state['controls']} drafts with continuing review and revision and "
                f"{state['fresh']} fresh reviews and revisions remain, up to {state['turns']} session turns and about "
                f"{state['turns'] * fallback:,} processed tokens before stops. Saved usage: "
                f"{saved['tokens']:,} known tokens and {saved['unknown']} unknown calls.")
    if state["blocked"]:
        print(estimate)
        raise AgentError("the review screen has a saved usage stop or incomplete arm; review its records")
    if not agreed(args, estimate) or not state["turns"]:
        return 0
    checked, executable = cli._ready(worker["agent"], env)
    if worker_settings(recipe, checked, executable, env) != worker:
        raise ConfigError("the review worker changed after the estimate")
    factory, _ = _staged["_paired"]["callbacks"](study, checked, executable, worker, env)
    grade = runpy.run_path(str(_staged["GRADER"]))["grade"]
    outcome = study.run(factory, lambda *values: grade(checked, executable, env, *values))
    print(f"F22: {outcome}. The integration bench board shows the saved grades and usage.")
    return 0


def report(records, usage):
    rows = [row for row in records if row.get("experiment") == f"{BANK}.{ID}"]
    if not rows:
        return ""
    totals = usage(rows)
    arms = [row for row in rows if row["kind"] == "workflow-arm"]
    outcomes = {(row["pair"], row["side"]): all(row["grade"].values()) for row in arms}
    pairs = [(outcomes[pair, "a"], passed) for (pair, side), passed in outcomes.items()
             if side == "b" and (pair, "a") in outcomes]
    counts = [pairs.count(sides) for sides in ((False, True), (True, False), (True, True), (False, False))]
    incomplete = {(row["pair"], row["side"]) for row in rows} - outcomes.keys()
    drafts = sum(row["kind"] == "workflow-draft" for row in rows)
    out = ["", "## F22 continuing and fresh reviews", "",
           f"{totals['calls']} turns, {totals['tokens']:,} known tokens and {totals['unknown']} unknown calls.",
           f"{drafts} shared drafts, {len(pairs)} pairs, {counts[0]} gains, {counts[1]} losses, "
           f"{counts[2]} both-pass ties, {counts[3]} both-fail ties and {len(incomplete)} incomplete arms.", "",
           "| Task | Pair | Side | Initial feature | Initial retained | Final feature | Final retained | Findings | Wall seconds |",
           "| --- | --- | --- | --- | --- | --- | --- | ---: | ---: |"]
    for row in arms:
        grades = " | ".join("pass" if row[phase][metric] else "fail" for phase in ("draft_grade", "grade")
                            for metric in ("feature", "retained"))
        out.append(f"| {row['task']['source']['id']} | {row['pair']} | {row['side'].upper()} | {grades} | "
                   f"{row['finding_count']} | {row['elapsed_s']} |")
    return "\n".join(out) + "\n"
