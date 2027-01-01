"""Resume ordered trials or noise checks. Retry failed tasks at most once (experiment protocol §7)."""
import io, os, sys

from briefbench import cli, experiment, maintenance, score
from briefbench.errors import ConfigError, UsageError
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
    parser, args = cli.workflow_args("run_tasks", __doc__, argv)
    if args.limit < 0:
        parser.error("--limit must be nonnegative")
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
    ran, planned = 0, None if args.aa else exp["rule"].get("trials")
    records, queue = lines(exp), iter(tasks)
    by_hash = {task["sha256"]: task for task in tasks}
    while not args.limit or ran < args.limit:
        try:
            key, reason = cli.next_task(exp, records) if planned else (None, None)
        except (ConfigError, UsageError) as error:
            return stop(str(error), error.exit_code)
        if reason:
            print(reason)
            break
        task = by_hash[key] if key else next((t for t in queue if not finished(records, t["sha256"], args.aa)), None)
        if task is None:
            break
        print(f"Task {task['id']} ({ran + 1}{f' of {args.limit}' if args.limit else ''})...", flush=True)
        argv = ["ab", "--task", task["file"], "--experiment", exp["name"]] + (["--aa"] if args.aa else [])
        code = cli.run(argv, stdin=io.StringIO(""))
        cli.run(["clean"], stdin=io.StringIO(""), stderr=io.StringIO())
        if code:
            follow = ("Never retry missing or inconsistent usage." if score.reviewed_study(exp)
                      else "Check its log before resuming. At most one retry.")
            return stop(f"Stopped at task {task['id']} (exit {code}). {follow}", code)
        ran += 1
        records = lines(exp)
        newest = records[-1]
        if any(newest["arms"][side].get("looked_outside") for side in "ab"):
            return stop(f"Task {task['id']} names a forbidden folder. Review {newest['output']} before continuing.", 1)
    follow = f"review --experiment {exp['name']}" if score._policy(exp) and not args.aa else f"score {exp['name']}"
    print(f"Ran {ran} trial{'s' if ran != 1 else ''}. Next, use briefbench {follow}.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
