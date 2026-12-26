"""Review B against the request and answers without seeing trial outcomes (build plan P3)."""
import os
import random
import sys

from briefbench import cli, experiment, score
from briefbench.cli import Console, FIDELITY, FIDELITY_GUIDE
from briefbench.errors import UsageError
from briefbench.log import append, data_dir, header, read_entries
from briefbench.presets import secret_values

def shown(trial: dict, spec: str, side="b", label="arm B") -> str:
    task = trial["task"]
    asked = [q for q in task.get("questions") or [] if q["skill"] == spec]
    lines = ["What the request said:", "  " + task["prompt"].replace("\n", "\n  "), ""]
    if asked:
        who = "the stand-in requester, from the task's facts" if task.get("answered_by") == "stand-in" else "you"
        lines += [f"The skill's questions, answered by {who}:"]
        lines += [f"  Q: {q['q']}\n  A: {q['a'] or '(not answered)'}" for q in asked] + [""]
    lines += [f"The brief {label} got:", "  " + trial["prompts"][side].rstrip().replace("\n", "\n  "), ""]
    return "\n".join(lines)

def main(argv=None, stdin=None, stdout=None) -> int:
    parser, args = cli.workflow_args("review_briefs", __doc__, argv)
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
    behavior = None
    if score.reviewed_study(exp):
        record = cli._check_growth(exp,os.environ,saved=True)
        folder = data_dir(os.environ)/"bench"/"interactive"/record["pool"]
        behavior = cli._brief_readings(folder,record)["proposal"]["behavior"]
    print(f"{len(queue)} pending. Judge each as the requester would.\n{FIDELITY_GUIDE}", file=stdout)
    for n, trial in enumerate(batch, 1):
        try:
            extra = {}
            if behavior:
                votes = {}
                for label,side in enumerate(random.sample("ab",2),1):
                    con.say(shown(trial,exp[side]["spec"],side,f"reader {label}"))
                    votes[side] = con.pick(f"Observed in the questions or rewrite? {behavior}", ("used","skipped","unknown"))
                extra["routing"] = votes
                extra["review_input"] = score.review_input(exp, trial)
            print(f"\nBrief {n} of {len(batch)}.\n\n{shown(trial, exp['b']['spec'])}", file=stdout)
            prior = score._review(trial, "b", saved) or {}
            review = {key: prior[key] if type(prior.get(key)) is bool else con.pick(question, ("y", "n")) == "y"
                      for key, question in FIDELITY}
        except UsageError:
            print(f"\nInput ended: the {n - 1} reviews before this one are kept.", file=sys.stderr)
            return 130
        append(path, header("fidelity") | {"experiment": exp["name"], "experiment_created": exp.get("created"),
                                           "trial": trial["id"], "side": "b", **review, **extra}, secret_values(os.environ))
    print(f"Saved {len(batch)}. {len(queue)-len(batch)} pending.", file=stdout)
    return 0

if __name__ == "__main__":
    sys.exit(main())
