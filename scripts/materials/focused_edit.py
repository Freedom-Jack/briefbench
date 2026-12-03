"""Two authored mechanical coding edits, shared development materials under the repository MIT license.

No private task or output is embedded. Generated repos are fully informed; keys and
checks remain outside them. Publication of these new fixture designs awaits human review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

SET = "focused-edit/1"
FIXTURE = '{"values": [" A ", "", "RÖBÓT", "ß"]}\n'
SOURCES = {
    "rename": {"keys.py": 'def lookup_key(value):\n    return value.strip().lower()\n',
               "service.py": 'from keys import lookup_key\ndef collect(values):\n    return [lookup_key(v) for v in values]\n'},
    "keyword": {"view.py": 'def render_entry(*, label):\n    return f"entry/{label}"\n',
                "service.py": 'from view import render_entry\ndef collect(values):\n    return [render_entry(label=v) for v in values]\n'}}
REQUESTS = {
    "rename": "Rename the public function lookup_key to canonical_key in keys.py and update every caller. "
              "Remove lookup_key completely; do not retain a compatibility alias. Keep its behavior: "
              "strip surrounding whitespace and apply str.lower() to each string. service.collect(values) "
              "must still return those normalized strings in the same order.",
    "keyword": "Rename render_entry's required keyword-only argument label to title and update every caller. "
               "The old label keyword must raise TypeError. Preserve the output: entry/ followed by str(title). "
               "service.collect(values) must return that rendering for each value in the same order."}


def files(kind, reference=False):
    result = dict(SOURCES[kind])
    if reference:
        old, new = ("lookup_key", "canonical_key") if kind == "rename" else ("label", "title")
        result = {name: text.replace(old, new) for name, text in result.items()}
    return result | {"README.md": "# Mechanical API edit\n\n" + REQUESTS[kind] + "\n\n"
                    "Preserve fixtures/source.json and unrelated behavior. No external dependencies are needed.\n",
                    "fixtures/source.json": FIXTURE}


def probe(kind, root):
    # The same independent behavioral probes accept alternative correct implementations.
    script = '''import importlib, json, sys
sys.path.insert(0, sys.argv[1])
kind = sys.argv[2]
values = [" A ", "", "RÖBÓT", "ß", "  line\\t"]
service = importlib.import_module("service")
checks = {}
if kind == "rename":
    api = importlib.import_module("keys")
    checks["new_api"] = callable(getattr(api, "canonical_key", None))
    checks["old_api_removed"] = not hasattr(api, "lookup_key")
    checks["behavior"] = checks["new_api"] and all(api.canonical_key(v) == api.canonical_key(value=v) == v.strip().lower() for v in values)
    checks["callers"] = service.collect(values) == [v.strip().lower() for v in values]
else:
    api = importlib.import_module("view")
    checks["new_keyword"] = all(api.render_entry(title=v) == "entry/" + str(v) for v in values + [None, 2])
    try:
        api.render_entry(label="old")
        checks["old_keyword_removed"] = False
    except TypeError:
        checks["old_keyword_removed"] = True
    for name, args in [("required_keyword", ()), ("keyword_only", ("positional",))]:
        try:
            api.render_entry(*args)
            checks[name] = False
        except TypeError:
            checks[name] = True
    checks["callers"] = service.collect(values) == ["entry/" + v for v in values]
print(json.dumps(checks))
'''
    done = subprocess.run([sys.executable, "-I", "-c", script, str(root), kind], cwd=root,
                          capture_output=True, text=True, timeout=10)
    if done.returncode:
        return {"execution": False}
    try:
        return json.loads(done.stdout)
    except ValueError:
        return {"execution": False}


def evaluate(kind, root):
    checks = probe(kind, Path(root).resolve())
    expected = ({"new_api", "old_api_removed", "behavior", "callers"} if kind == "rename"
                else {"new_keyword", "old_keyword_removed", "required_keyword", "keyword_only", "callers"})
    if not isinstance(checks, dict) or set(checks) != expected:
        checks = {"execution": False}
    fixture = Path(root) / "fixtures/source.json"
    checks["input_integrity"] = fixture.is_file() and fixture.read_text() == FIXTURE
    return checks


def check(key, root):
    data = json.loads(Path(key).read_text())
    checks = evaluate(data["kind"], root)
    print(json.dumps({"checks": checks}, sort_keys=True))
    return 0 if checks and all(value is True for value in checks.values()) else 1


def validate(kind):
    with tempfile.TemporaryDirectory(prefix="edit-material-") as folder:
        root = Path(folder)
        def write(content):
            for name, value in content.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value)
            shutil.rmtree(root / "__pycache__", ignore_errors=True)
        def passes():
            return all(evaluate(kind, root).values())
        write(files(kind))
        if passes():
            raise AssertionError("unfixed code passed")
        reference = files(kind, True)
        write(reference)
        if not passes():
            raise AssertionError("reference edit failed")
        # A different implementation remains valid; exact patch matching is not the outcome.
        name = "keys.py" if kind == "rename" else "view.py"
        alternative = ('def canonical_key(value):\n    stripped = value.strip()\n    return stripped.lower()\n'
                       if kind == "rename" else 'def render_entry(*, title):\n    return "entry/" + str(title)\n')
        write(reference | {name: alternative})
        if not passes():
            raise AssertionError("alternative implementation failed")
        mutants = [{"service.py": SOURCES[kind]["service.py"]}, {"fixtures/source.json": "changed\n"},
                   {name: reference[name].replace(".lower()", ".upper()") if kind == "rename"
                    else reference[name].replace("entry/", "wrong/")}]
        if kind == "keyword":
            mutants.append({name: reference[name].replace("*, title", "title")})
        for mutation in mutants:
            write(reference | mutation)
            if passes():
                raise AssertionError("broken edit passed")


def git(root, *args):
    env = os.environ | {"GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
                        "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
                        "GIT_AUTHOR_DATE": "2026-11-23T00:00:00Z", "GIT_COMMITTER_DATE": "2026-11-23T00:00:00Z"}
    return subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, text=True, check=True).stdout.strip()


def make(seed, rename, keyword, out, keys):
    out, keys = out.resolve(), keys.resolve()
    if out == keys or out in keys.parents or keys in out.parents:
        raise SystemExit("--out and --keys must be separate")
    if min(rename, keyword) < 0 or rename + keyword == 0:
        raise SystemExit("request at least one task")
    for folder in (out, keys):
        if folder.exists() and any(folder.iterdir()):
            raise SystemExit(f"{folder} is not empty")
        folder.mkdir(parents=True, exist_ok=True)
    script = keys / Path(__file__).name
    shutil.copyfile(__file__, script)
    digest = hashlib.sha256(script.read_bytes()).hexdigest()
    names = []
    for kind, count in (("rename", rename), ("keyword", keyword)):
        validate(kind)
        for index in range(count):
            name = "t" + hashlib.sha256(f"{SET}:{seed}:{kind}:{index}".encode()).hexdigest()[:12]
            repo, folder = out / name, keys / name
            for path, text in files(kind).items():
                target = repo / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text)
            git(repo, "init", "-q")
            git(repo, "add", "-A")
            git(repo, "commit", "-qm", "Authored mechanical API edit")
            folder.mkdir()
            key = folder / "key.json"
            key.write_text(json.dumps({"kind": kind}))
            task = {"format": 1, "id": name, "set": SET, "stratum": kind, "repo": str(repo),
                    "commit": git(repo, "rev-parse", "HEAD"), "type": "code", "prompt": REQUESTS[kind]
                    + " Preserve fixtures/source.json and unrelated behavior.", "goal": "Complete the specified API edit.",
                    "check": shlex.join([str(Path(sys.executable).resolve()), "-I", str(script), "check", "--key", str(key)]),
                    "protected": ["README.md", "fixtures/source.json"], "facts": [], "generator_sha256": digest,
                    "checker_sha256": digest, "evaluation": "check"}
            (folder / "task.json").write_text(json.dumps(task, indent=2) + "\n")
            names.append(f"{name}/task.json")
    (keys / "tasks.txt").write_text("".join(name + "\n" for name in names))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    maker = commands.add_parser("make")
    maker.add_argument("--seed", type=int, required=True)
    maker.add_argument("--rename", type=int, default=0)
    maker.add_argument("--keyword", type=int, default=0)
    maker.add_argument("--out", type=Path, required=True)
    maker.add_argument("--keys", type=Path, required=True)
    checker = commands.add_parser("check")
    checker.add_argument("--key", type=Path, required=True)
    checker.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    if args.command == "make":
        make(args.seed, args.rename, args.keyword, args.out, args.keys)
        return 0
    return check(args.key, args.root)


if __name__ == "__main__":
    raise SystemExit(main())
