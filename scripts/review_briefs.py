"""Review B against the request and answers without seeing trial outcomes (build plan P3)."""
import argparse
import os
import sys

from briefbench import experiment, score
from briefbench.cli import Console, FIDELITY, FIDELITY_GUIDE
from briefbench.errors import UsageError
from briefbench.log import append, data_dir, header, read_entries
from briefbench.presets import secret_values

def shown(trial: dict, spec: str) -> str:
    task = trial["task"]
    asked = [q for q in task.get("questions") or [] if q["skill"] == spec]
    lines = ["What the request said:", "  " + task["prompt"].replace("\n", "\n  "), ""]
    if asked:
        who = "the stand-in requester, from the task's facts" if task.get("answered_by") == "stand-in" else "you"
        lines += [f"The skill's questions, answered by {who}:"]
        lines += [f"  Q: {q['q']}\n  A: {q['a'] or '(not answered)'}" for q in asked] + [""]
    lines += ["The brief arm B got:", "  " + trial["prompts"]["b"].rstrip().replace("\n", "\n  "), ""]
    return "\n".join(lines)

def main(argv=None, stdin=None, stdout=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--experiment", required=True, help="the experiment whose briefs you review")
    parser.add_argument("--limit", type=int, help="review at most this many now, preserving the frozen sample")
    args = parser.parse_args(argv)
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    stdout = stdout or sys.stdout
    con = Console(stdin or sys.stdin, stdout, stdout, secret_values(os.environ))
    exp = experiment.load(args.experiment, os.environ)
    path = data_dir(os.environ) / "log.jsonl"
    rows = read_entries(path) if path.exists() else []
    queue, why = score.review_queue(exp, rows, interactive=True)
    if why:
        print(why, file=sys.stderr)
        return 2
    if not queue:
        print("Every brief chosen for review has its review.", file=stdout)
        return 0
    batch, saved = queue[:args.limit], score._reviews(score._lines(exp, rows))
    print(f"{len(queue)} pending. Judge each as the requester would.\n{FIDELITY_GUIDE}", file=stdout)
    for n, trial in enumerate(batch, 1):
        print(f"\nBrief {n} of {len(batch)}.\n\n{shown(trial, exp['b']['spec'])}", file=stdout)
        try:
            prior = score._review(trial, "b", saved) or {}
            review = {key: prior[key] if type(prior.get(key)) is bool else con.pick(question, ("y", "n")) == "y"
                      for key, question in FIDELITY}
        except UsageError:
            print(f"\nInput ended: the {n - 1} reviews before this one are kept.", file=sys.stderr)
            return 130
        append(path, header("fidelity") | {"experiment": exp["name"], "experiment_created": exp.get("created"),
                                           "trial": trial["id"], "side": "b", **review}, secret_values(os.environ))
    print(f"Saved {len(batch)}. {len(queue)-len(batch)} pending.", file=stdout)
    return 0

if __name__ == "__main__":
    sys.exit(main())
