"""Resume ordered trials or noise checks. Retry failed tasks at most once (experiment protocol §7)."""
from __future__ import annotations

import argparse
import io
import os
import sys
from pathlib import Path

from briefbench import cli, experiment, maintenance, score
from briefbench.errors import ConfigError
from briefbench.log import data_dir, read_entries
from briefbench.tasks import read_list

def lines(exp):
    path = data_dir(os.environ) / "log.jsonl"
    return score._lines(exp, read_entries(path) if path.exists() else [])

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
        print(str(e), file=sys.stderr)
        return e.exit_code
    exp = experiment.load(args.experiment, os.environ)
    if exp.get("scoring", "pick") != "check":
        print("Task files need an experiment with --scoring check.", file=sys.stderr)
        return 2
    tasks = read_list(args.tasks)
    if (frozen := exp.get("materials")) and [t["sha256"] for t in tasks] != frozen["tasks"]:
        print(f"{args.tasks} doesn't list the task files frozen with experiment {exp['name']}, in their order.",
              file=sys.stderr)
        return 2
    ran, planned = 0, None if args.aa else exp["rule"].get("trials")
    for task in tasks:
        records = lines(exp)
        if planned:
            trials, _, stopped = score._used(exp, records)
            if stopped or len(trials) >= planned:
                print("The halfway look stopped the test." if stopped else f"All {planned} trials the rule tests are in.")
                break
        if finished(records, task["sha256"], args.aa):
            continue
        print(f"Task {task['id']} ({ran + 1}{f' of {args.limit}' if args.limit else ''})...", flush=True)
        argv = ["ab", "--task", task["file"], "--experiment", exp["name"]] + (["--aa"] if args.aa else [])
        code = cli.run(argv, stdin=io.StringIO(""))
        cli.run(["clean"], stdin=io.StringIO(""), stderr=io.StringIO())
        if code == 4:
            print(f"Task {task['id']} failed. Check its log before resuming. One retry allowed.", file=sys.stderr)
            return 4
        if code != 0:
            print(f"Stopped at task {task['id']}: briefbench exited with {code}.", file=sys.stderr)
            return code
        ran += 1
        newest = lines(exp)[-1]
        if any(newest["arms"][side].get("looked_outside") for side in "ab"):
            print(f"Stopped: an arm's output in task {task['id']}'s trial names a folder it must not read. Read its "
                  f"log in {newest['output']} before going on.", file=sys.stderr)
            return 1
        if args.limit and ran >= args.limit:
            break
    follow = f"review --experiment {exp['name']}" if score._policy(exp) and not args.aa else f"score {exp['name']}"
    print(f"Ran {ran} trial{'s' if ran != 1 else ''}. Next, use briefbench {follow}.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
