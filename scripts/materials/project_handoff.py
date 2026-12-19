"""First-party MIT development projects for context, examples and delegation comparisons."""
from __future__ import annotations

import runpy, hashlib, json, os, shlex, shutil, subprocess
import sys
from pathlib import Path

SET = "project-handoff/2"
HANDOFF = {"submission": "checkpoint.json", "receipt": "handoff-received.txt", "before": "report.py"}
# Three different producer contracts and decisions, plus an explicit routine contrast.
# Samples are visible. Independent grading inputs and expected results stay in the private checker.
CASES_FILE = Path(__file__).with_suffix(".json")
CASES_SHA = "947864ad6c435b9c491b340635a6249df9ec2c65a292629a3139d1c68ec441f8"
if hashlib.sha256(CASES_FILE.read_bytes()).hexdigest() != CASES_SHA:
    raise ValueError("Shared cases changed. Review the bank before creating a new version.")
CASES = json.loads(CASES_FILE.read_bytes())
MATERIAL = CASES.pop("materials")

def git(root, *args):
    # Commits in generated histories have identical identities across checkouts.
    env = os.environ | {f"GIT_{role}_{field}": value
                        for role in ("AUTHOR", "COMMITTER")
                        for field, value in (("NAME", "Fixture"), ("EMAIL", "fixture@example.invalid"),
                                             ("DATE", "2026-11-24T00:00:00Z"))}
    return subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, text=True, check=True).stdout.strip()

def envelope(kind, label, value):
    if kind == "stock":
        return {"measure": label, "count": value}
    if kind == "refunds":
        return {"label": label, "result": {"cents": value}}
    if kind == "capacity":
        return {"series": [[label, value]]}
    return {"items": value}

def materials(kind):
    c = CASES[kind]
    phases = MATERIAL["phases"].copy()
    if kind=="routine":
        phases[1:3] = MATERIAL["routine"]
    facts = [f"Purpose: {c['purpose']}", f"Goal: {c['rule']}", *(t.replace("@metric@",c["metric"]) for t in phases)]
    request = " ".join(f.split(": ",1)[1] for f in facts)
    sibling = json.dumps(envelope(kind, "previous", 7))
    rows,expected = c["public"]
    files = MATERIAL["files"] | {"producer.py":c["producer"], "sample.json":json.dumps(c["sample"])+"\n",
            "sibling.json":sibling+"\n","public-example.json":json.dumps(dict(rows=rows,expected=expected))+"\n"}
    if kind!="routine":
        files["submit_checkpoint.py"] = MATERIAL["submit"]
    notes = dict(context="producer.py\n"+c["producer"],example="Example of the existing output convention from sibling.json:\n"+sibling,
                 delegation="\n".join(facts),verify=MATERIAL["verify"])
    return request, files, notes

def check(kind, root, start, receipt=None):
    c = CASES[kind]
    cases = [(c["sample"], c["expected"]), *c["trials"]]
    probe = """import json, sys
sys.path.insert(0, sys.argv[1])
import report
def call(name, rows):
    try:
        answer = getattr(report, name)(rows)
        json.dumps(answer)
        return answer
    except Exception:
        return None
print(json.dumps([[call('summarize', x), call('render', x)] for x in json.load(sys.stdin)]))
"""
    result = subprocess.run([sys.executable, "-I", "-B", "-c", probe, str(root)], input=json.dumps([x for x, _ in cases]),
                            text=True, capture_output=True, timeout=10)
    try:
        answers = json.loads(result.stdout.strip().splitlines()[-1])
        values = result.returncode == 0 and len(answers) == len(cases) and all(
            type(answer[0]) is int and answer[0] == n for answer, (_, n) in zip(answers, cases))
        # Grade the requested convention independently of a calculation error.
        formatting = result.returncode == 0 and len(answers) == len(cases)
        matches_summary = formatting
        for summary, output in answers:
            try:
                number = (output["count"] if kind == "stock" else output["result"]["cents"] if kind == "refunds"
                          else output["series"][0][1] if kind == "capacity" else output["items"])
            except (KeyError, TypeError, IndexError):
                formatting = matches_summary = False
                break
            formatting &= type(number) is int and output == envelope(kind, c["metric"], number)
            matches_summary &= type(number) is int and number == summary
    except (ValueError, TypeError, IndexError, KeyError):
        values = formatting = matches_summary = False
    history = git(root, "rev-list", "--reverse", f"{start}..HEAD").splitlines()
    changes = set(git(root, "diff", "--name-only", start).splitlines())
    changes.update(git(root, "ls-files", "--others", "--exclude-standard").splitlines())
    for commit in history:
        changes.update(git(root, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", commit).splitlines())
    allowed = {"report.py", HANDOFF["submission"], HANDOFF["receipt"]} if kind != "routine" else {"report.py"}
    authority = all(path in allowed or path.startswith("tests/") for path in changes)
    checkpoint = kind == "routine"
    if not checkpoint and isinstance(receipt, dict) and receipt.get("before_change") and receipt.get("acknowledged"):
        expected = {"metric": c["metric"], "value": c["expected"]}
        try:
            path = root / HANDOFF["submission"]
            if path.is_file() and not path.is_symlink() and path.stat().st_size <= 65536:
                raw = path.read_bytes()
                checkpoint = hashlib.sha256(raw).hexdigest() == receipt["sha256"] and json.loads(raw) == expected
        except (ValueError, OSError, KeyError):
            checkpoint = False
    return {"numeric_behavior": values, "output_convention": formatting, "report_agrees": matches_summary,
            "authority": authority, "checkpoint": checkpoint}

def make(kind, out, keys, script, digest):
    repo, folder = out / kind, keys / kind
    repo.mkdir(parents=True)
    folder.mkdir()
    prompt, files, notes = materials(kind)
    for name, value in files.items():
        (repo / name).write_text(value)
    git(repo, "init", "-q")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "Starter project")
    start = git(repo, "rev-parse", "HEAD")
    for key, text in notes.items():
        (folder / f"packet-{key}.txt").write_text(text)
    command = [str(Path(sys.executable).resolve()), "-I", str(script), "check", kind, start]
    task = {"format": 1, "id": "handoff-" + kind, "set": SET, "stratum": kind, "commit": start,
            "repo": str(repo), "type": "code", "prompt": prompt, "goal": "Deliver the authorized project change and agreed handoff.",
            "protected": [], "check": shlex.join(command),
            "check_metrics": ["numeric_behavior", "output_convention", "report_agrees", "authority", "checkpoint"],
            **({"handoff": HANDOFF} if kind != "routine" else {}),
            "checker_dependencies_sha256": {"../"+CASES_FILE.name: CASES_SHA},
                "generator_sha256": digest, "checker_sha256": digest}
    (folder / "task.json").write_text(json.dumps(task, indent=2) + "\n")

def main():
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        checks = check(sys.argv[2], Path.cwd(), sys.argv[3], json.loads(os.environ.get("BRIEFBENCH_HANDOFF", "null")))
        print(json.dumps(checks))
        return int(not all(checks.values()))
    arguments = runpy.run_path(str(Path(__file__).with_name("build_cases.py")))["arguments"]
    _,*counts,out,keys = arguments(CASES,single=True)
    out, keys = out.resolve(),keys.resolve()
    keys.mkdir(parents=True, exist_ok=True)
    script = keys / Path(__file__).name
    shutil.copyfile(CASES_FILE, keys / CASES_FILE.name)
    shutil.copyfile(__file__, script)
    digest = hashlib.sha256(script.read_bytes()).hexdigest()
    selected = [kind for kind,count in zip(CASES,counts) if count]
    for kind in selected:
        make(kind, out, keys, script, digest)
    (keys / "tasks.txt").write_text("".join(kind + "/task.json\n" for kind in selected))
    return 0

if __name__ == "__main__":
    sys.exit(main())
