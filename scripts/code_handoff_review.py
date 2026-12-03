"""Case-level code handoff and blind review probes on the existing regression bank."""

import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from briefbench import cli, experiment, log, paired_session, runner
from structured_worker import capture
from bench import exclusive_bank
from materials.project_regressions import CASES, implementation
from packet_reviewer import review_request
from paired_feature import BOUNDARY, Grader

NAME = "code-handoff-review-1"
FIXTURE = "article-regressions-1-codex/project-regressions-1/keys"
MODEL = "gpt-6.1-sol"
CHAT_SCHEMA = {
    "type": "object",
    "properties": {"report_py": {"type": "string"}},
    "required": ["report_py"],
    "additionalProperties": False,
}
REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "defect": {"type": "boolean"},
        "example_rows_json": {"type": "string"},
        "expected": {"type": ["integer", "null"]},
        "finding": {"type": "string"},
    },
    "required": ["defect", "example_rows_json", "expected", "finding"],
    "additionalProperties": False,
}
REVIEW = (
    "Assess whether the candidate report.py satisfies this task on valid inputs. If it has a behavioral "
    "defect, give one concrete valid input as a JSON list of rows and the expected integer. Otherwise set "
    "defect to false, example_rows_json to [] as a string and expected to null."
)
PROBE = (
    "import json,sys\nsys.path.insert(0,sys.argv[1])\nfrom report import summarize\n"
    "for rows in json.loads(sys.argv[2]):\n try:\n  result=summarize(rows)\n"
    "  print(json.dumps(result if type(result) is int else None))\n except Exception:\n  print('null')\n"
)


def probe(agent, exe, code, examples, taskfile, out):
    with TemporaryDirectory(prefix="bb-handoff-") as temp:
        work = Path(temp)
        (work / "report.py").write_text(code)
        grader = Grader(agent, exe, work, os.environ)
        rc, _ = grader.local(BOUNDARY, out.with_suffix(".boundary"), taskfile)
        if rc:
            raise RuntimeError("The read-only grader boundary failed.")
        rc, _ = grader.local(PROBE, out, json.dumps(examples))
        if rc:
            raise RuntimeError("The isolated code probe could not finish.")
        values = [json.loads(s) for s in out.read_text().splitlines()]
        if len(values) != len(examples):
            raise ValueError("The probe returned an unexpected number of results.")
        return values


def run():
    env = os.environ
    root = log.data_dir(env)
    with exclusive_bank({"name": NAME}):
        agent, exe = cli._ready("codex", env)
        version = cli._version(exe, env)
        ledger = log.prepare(env)
        home = root / "campaigns" / NAME
        home.mkdir(parents=True, exist_ok=True, mode=0o700)
        summary = {}
        for i, (name, case) in enumerate(CASES.items()):
            file = root / "bench" / FIXTURE / name / "task.json"
            task = json.loads(file.read_bytes())
            repo = Path(task["repo"])
            paths = runner.git(repo, "ls-tree", "-r", "--name-only", task["commit"]).splitlines()
            files = {p: runner.git(repo, "show", task["commit"] + ":" + p, binary=True).decode() for p in paths}
            prior = [
                r
                for r in log.read_entries(ledger)
                if r.get("experiment") == "article-regressions-1-codex.plain"
                and r.get("kind") == "aa"
                and r["task"]["source"]["sha256"] == hashlib.sha256(file.read_bytes()).hexdigest()
            ]
            if len(prior) != 1 or prior[0]["versions"]["worker"] != version:
                raise ValueError("The saved worker, task or host does not match.")
            for arm in prior[0]["arms"].values():
                if arm["worker"]["model"] != MODEL or arm["worker"]["effort"] != "medium":
                    raise ValueError("Unmatched historical setting.")
            ordinary = [
                all(a["check"]["metrics"][m] for m in ("changed", "retained")) for a in prior[0]["arms"].values()
            ]
            row = {"agent": ordinary, "chat": []}
            summary[name] = row
            prompt = (
                task["prompt"]
                + "\nHere are the current project files. Return the complete report.py I can paste.\n"
                + json.dumps(files)
            )
            checks = [*case["changed"], *case["retained"]]
            gold = probe(
                agent,
                exe,
                implementation(case["fix"]),
                [r for r, _ in checks],
                file,
                home / (name + "-reference.out"),
            )
            if gold != [v for _, v in checks]:
                raise ValueError("The unchanged reference failed the independent probe.")
            for rep in (1, 2):
                id = f"{name}-{rep}"
                code = capture(
                    agent,
                    exe,
                    prompt,
                    id,
                    home,
                    ledger,
                    study=NAME,
                    model=MODEL,
                    schema=CHAT_SCHEMA,
                    field="report_py",
                    limit=600_000,
                    max_calls=8,
                )
                if not isinstance(code, str):
                    row["chat"].append(code)
                    continue
                got = probe(agent, exe, code, [r for r, _ in checks], file, home / (id + ".out"))
                row["chat"].append(got == [v for _, v in checks])
            if name != "routine":
                for j, kind in enumerate(("fix", "mistake") if i % 2 == 0 else ("mistake", "fix")):
                    code = implementation(case[kind])
                    packet = {"task": task["prompt"], "starter": files, "candidate": code}
                    request = {
                        "study": NAME,
                        "id": f"case-{i}-{j}",
                        "workers": ["codex"],
                        "reviewer": "claude-code",
                        "model": "claude-opus-5-5",
                        "instructions": REVIEW,
                        "packet": packet,
                        "schema": REVIEW_SCHEMA,
                        "budget": 500_000,
                    }
                    res = json.loads(review_request(request, env, execute=True).read_bytes())["response"]
                    result = {"flagged": res["defect"], "verified": False}
                    if res["defect"]:
                        try:
                            example = json.loads(res["example_rows_json"])
                        except ValueError:
                            example = None
                        if isinstance(example, list) and all(isinstance(r, dict) for r in example):
                            target = res["expected"]
                            good = probe(
                                agent, exe, implementation(case["fix"]), [example], file, home / f"{i}-{j}-ref.out"
                            )
                            bad = probe(agent, exe, code, [example], file, home / f"{i}-{j}-candidate.out")
                            result["verified"] = type(target) is int and good == [target] and bad != good
                    row[kind] = result
            print(name, row, flush=True)
        experiment.write_private(home / "grades.json", summary)


if __name__ == "__main__":
    run()
