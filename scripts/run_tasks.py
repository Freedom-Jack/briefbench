"""Resume ordered trials or noise checks. Retry failed tasks at most once (experiment protocol §7)."""
import argparse
import io
import os
import sys
from pathlib import Path

from briefbench import cli, experiment, maintenance, score
from briefbench.errors import ConfigError
from briefbench.tasks import read_list

def lines(exp):
    return score._lines(exp, cli._previous(None, os.environ)[1])

def stop(reason, code=2):
    print(reason, file=sys.stderr)
    return code

def finished(entries, sha, aa):
    same = [r for r in entries if ((r.get("task") or {}).get("source") or {}).get("sha256") == sha]
    return (any(e.get("kind") == ("aa" if aa else "trial") for e in same)
            or sum(e.get("kind") == "failed" and bool(e.get("aa")) == aa and not e.get("only") for e in same) >= 2)

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("tasks", type=Path, help="a file listing task files, one per line")
    parser.add_argument("--experiment", required=True, help="the experiment, frozen with briefbench init")
    parser.add_argument("--limit", type=int, default=0, help="stop after this many trials (default: no limit)")
    parser.add_argument("--aa", action="store_true", help="noise checks: treatment A in both arms")
    args = parser.parse_args(argv)
    try:
        maintenance.require_review(os.environ)
    except ConfigError as e:
        return stop(str(e), e.exit_code)
    exp = experiment.load(args.experiment, os.environ)
    if exp.get("scoring") != "check":
        return stop("Task files need an experiment with --scoring check.")
    tasks = read_list(args.tasks)
    if (frozen := exp.get("materials")) and [t["sha256"] for t in tasks] != frozen["tasks"]:
        return stop(f"{args.tasks} must list the frozen task files for {exp['name']} in order.")
    linked = not args.aa and score.linked_study(exp)
    ran, planned = 0, None if args.aa else exp["rule"].get("trials")
    records = lines(exp)
    for task in tasks:
        if planned:
            trials, _, stopped = score._used(exp, records)
            if stopped or len(trials) >= planned:
                print("The halfway look stopped the test." if stopped else f"All {planned} trials the rule tests are in.")
                break
        if linked:
            if not (assigned := score.assignment(exp, records)) or not assigned[0]:
                return stop("Check frozen order and remaining reserves for each group.")
            if assigned[0] != task["sha256"]:
                continue
        elif finished(records, task["sha256"], args.aa):
            continue
        print(f"Task {task['id']} ({ran + 1}{f' of {args.limit}' if args.limit else ''})...", flush=True)
        argv = ["ab", "--task", task["file"], "--experiment", exp["name"]] + (["--aa"] if args.aa else [])
        code = cli.run(argv, stdin=io.StringIO(""))
        cli.run(["clean"], stdin=io.StringIO(""), stderr=io.StringIO())
        if code:
            return stop(f"Stopped at task {task['id']} (exit {code}). Check its log before resuming. At most one retry.", code)
        ran += 1
        records = lines(exp)
        newest = records[-1]
        if any(newest["arms"][side].get("looked_outside") for side in "ab"):
            return stop(f"Task {task['id']} names a forbidden folder. Review {newest['output']} before continuing.", 1)
        if args.limit and ran >= args.limit:
            break
    else:
        if linked and len(score._used(exp, records)[0]) < planned:
            return stop("No matching reserve remains. Preserve missing outcomes for review.")
    follow = f"review --experiment {exp['name']}" if score._policy(exp) and not args.aa else f"score {exp['name']}"
    print(f"Ran {ran} trial{'s' if ran != 1 else ''}. Next, use briefbench {follow}.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
