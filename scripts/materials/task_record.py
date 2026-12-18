"""Replay a narrow part of briefbench's own Nov 9 task-file change, using a history-free starter."""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

BASE = "9c69b7a8d4e525606a8c79fdbfdf3976ba77ed2d"
REFERENCE = "418b5edc926d9a94ad5887e9ae0316f4b9febf89"
SET = "task-record/1"
PROMPT = ("Our report groups completed trials by kind of task. Support an optional text field named stratum "
          "on a format-1 task and save its value in the trial's source metadata. Missing or empty means null. "
          "Reject non-text values before starting a worker, and preserve existing source identifiers and checks.")

def historical(rev, name):
    return subprocess.check_output(["git", "show", f"{rev}:{name}"], cwd=Path(__file__).resolve().parents[2])

def check(root):
    """Exercise the public task-file command with local stand-ins and inspect the saved trial."""
    sys.path.insert(0, str(root / "src"))
    from briefbench import cli, presets, runner
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        host = {k: os.environ[k] for k in ("SystemRoot", "COMSPEC", "TEMP", "TMP") if k in os.environ}
        git = Path(shutil.which("git"))
        os.environ.clear()
        os.environ.update(HOME=str(work), BRIEFBENCH_HOME=str(work / "data"), PATH=str(work) + os.pathsep + os.defpath,
                          FAKE_CALLS=str(work / "calls.jsonl"), GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                          GIT_AUTHOR_EMAIL="fixture@example.invalid", GIT_COMMITTER_EMAIL="fixture@example.invalid")
        if os.name == "nt":
            os.environ.update(host, USERPROFILE=str(work), GIT_CONFIG_NOSYSTEM="1",
                              PATH=os.pathsep.join(map(str, [work, git.parent, git.parents[1] / "usr/bin"])))
            # The historical CLI used executable shell scripts for its local stand-ins.
            presets.Agent.find = lambda self: str(work / self.commands[0])
            launch = subprocess.Popen
            def portable(command, *args, **kwargs):
                if isinstance(command, list) and command[0] in (str(work / "claude"), str(work / "codex")):
                    command = [sys.executable, str(Path(__file__).with_name("fake_agent.py")),
                               Path(command[0]).name, *command[1:]]
                return launch(command, *args, **kwargs)
            subprocess.Popen = portable
        for key, agent in presets.AGENTS.items():
            presets.AGENTS[key] = dataclasses.replace(agent, bundled=())
        for name in ("claude", "codex"):
            path = work / name
            path.write_text("#!/bin/sh\nexec " + shlex.join([sys.executable, str(Path(__file__).with_name("fake_agent.py")), name]) + ' "$@"\n')
            path.chmod(0o700)
        sample = work / "project"
        sample.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=sample, check=True)
        subprocess.run(["git", "commit", "-qm", "Start", "--allow-empty"], cwd=sample, check=True)
        tip = work / "tip.md"
        tip.write_text("BRIEF")
        runner.SHORT_TEMP = str(work)
        def run(args, cwd):
            return cli.run(args, stdin=io.StringIO(""), stderr=io.StringIO(), cwd=cwd)
        if run(["init", "case", "--a", "original", "--b", f"snippet:{tip}", "--worker", "claude-code",
                "--worker-model", "", "--judge", "none", "--cap", "50", "--scoring", "check",
                "--rule", "fixed:10", "--net-min", "0", "-y"], sample):
            raise RuntimeError("Offline trial initialization failed")
        checks = {}
        for index, fields in enumerate(({"stratum": "release-review"}, {}, {"stratum": ""}, {"stratum": 3})):
            task_file = work / "input.json"
            task_file.write_text(json.dumps({"format": 1, "id": f"sample-{index}", "set": "sample/1", "repo": str(sample),
                                             "prompt": "Return a result", "type": "analysis", "goal": "Record the result",
                                             "check": "true", **fields}))
            calls = work / "calls.jsonl"
            count = calls.stat().st_size if calls.exists() else 0
            code = run(["ab", "--task", str(task_file)], work)
            if index == 3:
                checks["invalid_rejected_before_worker"] = code == 2 and calls.stat().st_size == count
                continue
            if code:
                checks[f"trial_{index}"] = False
                continue
            entry = json.loads((work / "data" / "log.jsonl").read_text().splitlines()[-1])
            source = entry["task"]["source"]
            checks[f"saved_{index}"] = ("stratum" in source and source["stratum"] == (fields.get("stratum") or None)
                                        and source["id"] == f"sample-{index}" and source["set"] == "sample/1"
                                        and source["sha256"] == hashlib.sha256(task_file.read_bytes()).hexdigest())
        return checks

def main():
    if sys.argv[1:] == ["check"]:
        result = check(Path.cwd())
        print(json.dumps(result))
        return int(not all(result.values()))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["make"])
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--replay", type=int, choices=[1], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keys", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    for commit in (BASE, REFERENCE):
        if subprocess.run(["git", "cat-file", "-e", commit + "^{commit}"], cwd=root, stderr=subprocess.DEVNULL).returncode:
            shallow = subprocess.check_output(["git", "rev-parse", "--is-shallow-repository"], cwd=root).strip() == b"true"
            print(f"Historical fixture requires {commit}." + (" Skipping in shallow checkout." if shallow else
                  " Fetch the full public history."), file=sys.stderr)
            return 77 if shallow else 1
    repo, keys = args.out.resolve() / "replay", args.keys.resolve()
    repo.mkdir(parents=True)
    folder = keys / "replay"
    folder.mkdir(parents=True)
    sources = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASE, "--", "src", "LICENSE"], cwd=root)
    for name in sources.decode().splitlines():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(historical(BASE, name))
    (repo / "README.md").write_text("First-party MIT historical development task. Code is under src/.\n")
    (repo / ".gitignore").write_text("__pycache__/\n*.pyc\n")
    env = os.environ | {f"GIT_{role}_{field}": value for role in ("AUTHOR", "COMMITTER")
                        for field, value in (("NAME", "Fixture"), ("EMAIL", "fixture@example.invalid"),
                                             ("DATE", "2026-11-24T00:00:00Z"))}
    for argv in (["init", "-q"], ["add", "."], ["commit", "-qm", "First-party task-file starter"]):
        subprocess.run(["git", *argv], cwd=repo, env=env, check=True)
    excerpt = b"".join((repo / "src/briefbench/cli.py").read_bytes().splitlines(keepends=True)[437:440])
    if hashlib.sha256(excerpt).hexdigest() != "8b09ca1b9f3afce6e24a61d4d70f1c6d93c5c34cf598e743181626a617da2209":
        raise ValueError("Historical starter excerpt changed")
    (folder / "packet-context.txt").write_bytes(b"src/briefbench/cli.py\n" + excerpt)
    script, fake = keys / "task_record.py", keys / "fake_agent.py"
    shutil.copyfile(__file__, script)
    fake.write_bytes(historical(BASE, "tests/fake_agent.py"))
    digest = hashlib.sha256(script.read_bytes()).hexdigest()
    task = {"format": 1, "set": SET, "id": "trial-source-kind", "stratum": "replay", "type": "code",
            "repo": str(repo), "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip(),
            "prompt": PROMPT, "goal": "Preserve the optional task kind through a recorded file-based trial.",
            "check": shlex.join([str(Path(sys.executable).resolve()), "-I", "-B", str(script), "check"]),
            "protected": ["LICENSE"], "generator_sha256": digest, "checker_sha256": digest,
            "check_metrics": ["saved_0", "saved_1", "saved_2", "invalid_rejected_before_worker"],
            "checker_dependencies_sha256": {"../fake_agent.py": hashlib.sha256(fake.read_bytes()).hexdigest()}}
    (folder / "task.json").write_text(json.dumps(task, indent=2) + "\n")
    (keys / "tasks.txt").write_text("replay/task.json\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
