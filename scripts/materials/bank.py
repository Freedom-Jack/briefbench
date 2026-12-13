"""Shared creation of seeded banks. The copied checkers run independently."""
import argparse
import csv
import hashlib
import tempfile
import json
import os
import platform
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

PYTHON = str(Path(sys._base_executable).resolve()) if os.name == "nt" else sys.executable

def domain(source, expected, *, mutable=False):
    """Keep the published array order and tuple semantics used by the seeded generators."""
    content = Path(source).with_suffix(".json").read_bytes()
    if hashlib.sha256(content).hexdigest() != expected:
        raise ValueError("Task data changed. Review the bank before creating a new version.")
    def unpack(value):
        if isinstance(value, dict):
            return {k:unpack(v) for k,v in value.items()}
        return tuple(map(unpack,value)) if isinstance(value, list) else value
    data = json.loads(content)
    if "templates" in data:
        data["templates"] = {k:"\n".join(v) for k,v in data["templates"].items()}
    return data if mutable else unpack(data)

def dependencies(script):
    return {"../"+p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (script.with_name("bank.py"), script.with_suffix(".json")) if p.is_file()}

def git(repo, *args, stamp="2026-10-01T00:00:00Z", who=("briefbench", "briefbench@example.invalid")):
    env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp, GIT_AUTHOR_NAME=who[0], GIT_COMMITTER_NAME=who[0],
               GIT_AUTHOR_EMAIL=who[1], GIT_COMMITTER_EMAIL=who[1], GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", f"core.hooksPath={os.devnull}",
                           "-c", "init.defaultBranch=main", *args], cwd=repo, env=env, check=True,
                          capture_output=True, text=True).stdout.strip()

def starter(repo, files, message):
    """Preserve the November fixture identity while ignoring personal Git settings."""
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message, stamp="2026-11-23T00:00:00Z", who=("Fixture", "fixture@example.invalid"))
    return git(repo, "rev-parse", "HEAD")

def worker_python(here):
    skip = [here] + ([Path(os.environ["VIRTUAL_ENV"]).resolve()] if os.environ.get("VIRTUAL_ENV") else [])
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        if not folder or any(Path(folder).resolve().is_relative_to(p) for p in skip):
            continue
        candidate = Path(folder) / "python3"
        if os.name == "nt" and not candidate.is_file():
            candidate = candidate.with_suffix(".exe")
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    raise SystemExit("No python3 on PATH outside the bench's virtualenv; name one with --python.")

def prepare(source, out, keys, *counts):
    out, keys, source = out.resolve(), keys.resolve(), Path(source).resolve()
    if out.is_relative_to(keys) or keys.is_relative_to(out):
        raise SystemExit("--out and --keys must be separate folders, neither inside the other.")
    if min(counts) < 0 or not sum(counts):
        raise SystemExit("Write at least one task with nonnegative counts.")
    for folder in (out, keys):
        if folder.exists() and any(folder.iterdir()):
            raise SystemExit(f"{folder} isn't empty; make writes a fresh set.")
    for folder in (out, keys):
        folder.mkdir(parents=True, exist_ok=True)
    script = Path(shutil.copyfile(source, keys / source.name))
    shutil.copyfile(__file__, keys / "bank.py")
    if source.with_suffix(".json").is_file():
        shutil.copyfile(source.with_suffix(".json"), script.with_suffix(".json"))
    return out, keys, script, hashlib.sha256(script.read_bytes()).hexdigest()

def fixed(source, description, args, cases, family, build, message, date):
    """One optional task per named stratum with frozen input files."""
    if args is None:
        parser = argparse.ArgumentParser(description=description)
        parser.add_argument("action", choices=["make"])
        parser.add_argument("--seed", type=int, required=True)
        for flag in ("--out", "--keys"):
            parser.add_argument(flag, type=Path, required=True)
        for kind in cases:
            parser.add_argument("--" + kind, type=int, choices=(0, 1), default=0)
        args = parser.parse_args()
    selected = [kind for kind in cases if getattr(args, kind)]
    out, keys, script, digest = prepare(source, args.out, args.keys, len(selected))
    for kind in selected:
        repo, key = out / kind, keys / kind
        repo.mkdir()
        key.mkdir()
        body = build(kind, repo, key, getattr(args, "seed", None))
        git(repo, "init", "-q")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", message, stamp=date + "T00:00:00Z", who=("Fixture", "fixture@example.invalid"))
        task = {"format": 1, "set": family, "stratum": kind, "repo": str(repo),
                "commit": git(repo, "rev-parse", "HEAD"), "generator_sha256": digest, "checker_sha256": digest,
                "checker_dependencies_sha256": dependencies(script),
                "check": shlex.join([sys.executable, "-I", str(script), "check", kind])} | body
        (key / "task.json").write_text(json.dumps(task, indent=2) + "\n", encoding="utf-8")
    (keys / "tasks.txt").write_text("".join(kind + "/task.json\n" for kind in selected))

def write_set(source, name, seed, counts, order, build, out, keys, *, code=False, python=None):
    source = Path(source).resolve()
    info = {"set":name, "seed":seed, **counts, "repos":str(out.resolve())}
    if code:
        python = python or worker_python(source.parents[2])
        try:
            version = subprocess.run([python, "-c", "import sys; print('%d.%d.%d' % sys.version_info[:3])"],
                                     capture_output=True, text=True, check=True, timeout=60).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            raise SystemExit(f"{python} doesn't run; name a working python3 with --python.") from None
        if tuple(int(x) for x in version.split(".")[:2]) < (3, 9):
            raise SystemExit(f"{python} is Python {version}; the tasks need 3.9 or later.")
        info.update(python=python, python_version=version)
    out, keys, script, digest = prepare(source, out, keys, *counts.values())
    info["generator_sha256"] = digest
    info["builder_sha256"] = hashlib.sha256((keys / "bank.py").read_bytes()).hexdigest()
    assets = dependencies(script)
    executable = [python] if code else ["/usr/bin/env","python3"]
    if os.name == "nt" and not code:
        executable = [Path(sys._base_executable).as_posix()]
    written = []
    for kind, k in order(*counts.values()):
        repo, prompt, goal, key, extra = build(kind, k, out, python)
        extra.update(checker_dependencies_sha256=assets)
        git(repo, "init", "-q")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "Initial version" if code else "Data export")
        folder = keys / repo.name
        folder.mkdir()
        (folder / "key.json").write_text(json.dumps(key, indent=1) + "\n")
        args = [*executable, "-I", str(script), "check", "--key", str(folder / "key.json")]
        command = (subprocess.list2cmdline([s.replace("\\","/") for s in args])
                   if os.name == "nt" and not code else shlex.join(args))
        task = {"format":1, "id":repo.name, "set":name, "stratum":kind, "repo":str(repo),
                "commit":git(repo,"rev-parse","HEAD"), "type":"code" if code else "analysis", "prompt":prompt,
                "goal":goal, "check":command, "setup":"", "protected":[], **extra,
                "generator_sha256":digest, "checker_sha256":digest}
        (folder / "task.json").write_text(json.dumps(task, indent=1) + "\n")
        written.append(folder / "task.json")
    (keys / "tasks.txt").write_text("".join(f"{f.relative_to(keys)}\n" for f in written))
    (keys / "set.json").write_text(json.dumps(info, indent=1) + "\n")
    return written

def export(repo, tables, readme):
    (repo / "data").mkdir(parents=True)
    for name, rows in tables.items():
        with (repo / "data" / name).open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream, lineterminator="\n").writerows(rows)
    (repo / "README.md").write_bytes(readme.encode())
    return repo

def order(kinds, *counts):
    """Interleave strata proportionally, breaking exact ties by label."""
    rows = sorted(((k+.5)/n, kind, k) for kind,n in zip(kinds, counts) for k in range(n))
    return [(kind,k) for _,kind,k in rows]

def command(argv, description, flags, make, explain, check, run_case=None):
    parser = argparse.ArgumentParser(description=description)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("make", help="write a fresh set of tasks")
    show = commands.add_parser("explain", help="regenerate private answers after the experiment")
    for p in (build, show):
        p.add_argument("--seed", type=int, required=True)
        for i, (flag, help_text) in enumerate(flags.items()):
            p.add_argument(flag, type=int, dest=f"count{i}", required=True, help=help_text)
    build.add_argument("--out", type=Path, required=True, help="new task repos")
    build.add_argument("--keys", type=Path, required=True, help="private folder outside --out")
    verify = commands.add_parser("check", help="grade the current folder")
    verify.add_argument("--key", type=Path, required=True)
    if run_case:
        build.add_argument("--python", help="worker interpreter, defaults to python3 on PATH")
        single = commands.add_parser("case", help="run one hidden case in a child process")
        for arg in ("key","case","root","out"):
            single.add_argument("--"+arg, type=str if arg=="case" else Path, required=True)
    else:
        verify.add_argument("--report", type=Path, default=Path("report.md"))
    args = parser.parse_args(argv)
    if args.command == "check":
        return check(args.key, Path.cwd() if run_case else args.report)
    if args.command == "case":
        passed, message = run_case(json.loads(args.key.read_bytes()), args.case, args.root.resolve())
        args.out.write_text(json.dumps({"passed":passed, "message":message}))
    elif args.command == "explain":
        print(json.dumps(explain(args.seed, args.count0, args.count1), indent=1))
    else:
        keys = args.keys.expanduser()
        written = make(args.seed,args.count0,args.count1,args.out.expanduser(),keys,**({"python":args.python} if run_case else {}))
        print(f"Wrote {len(written)} tasks. The list is {keys / 'tasks.txt'}. Keep the seed private with the answers.")
    return 0

def fill(text: str, **values) -> str:
    for name, value in values.items():
        text = text.replace(f"@{name}@", value)
    return text

def describe(error: BaseException, root=None) -> str:
    if isinstance(error, SyntaxError):
        where = error.filename or "?"
        if root and where.startswith(str(root)):
            where = Path(where).relative_to(root).as_posix()
        return f"SyntaxError in {where}, line {error.lineno}: {error.msg}"
    return f"{type(error).__name__}: {error}"

def check_cases(key_path, root, names, run, label=str):
    """Each hidden case runs in its own child and every case must pass."""
    print(f"Python {platform.python_version()} ({sys.executable})")
    failed, total = 0, len(names)
    for name in names:
        passed, message = run(key_path, name, root)
        failed += not passed
        print(f"{'PASS' if passed else 'FAIL'}  {label(name)}: {message}")
    print(f"{failed} of {total} cases failed." if failed else f"All {total} cases passed.")
    return int(bool(failed))

def child_env(home, temp):
    env = {"PATH": os.environ.get("PATH", os.defpath), "HOME": str(home), "TMPDIR": str(temp)}
    if os.name == "nt":
        env.update(USERPROFILE=str(home), TEMP=str(temp), TMP=str(temp), SystemRoot=os.environ["SystemRoot"])
    return env

def child(script, key_path, name, root, timeout):
    """Run one case in a child process, on a fresh copy of the code (links copied as links), with an empty home and
    temporary folder, nothing else in its environment but PATH, and a time limit."""
    with tempfile.TemporaryDirectory(prefix="briefbench-case-") as place:
        place = Path(place)
        copy, home, temp, out = place / "code", place / "home", place / "tmp", place / "result.json"
        try:
            shutil.copytree(root, copy, symlinks=True, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        except (OSError, shutil.Error) as error:
            return False, f"the code couldn't be copied to run: {describe(error)}"
        home.mkdir()
        temp.mkdir()
        env = child_env(home, temp)
        argv = [PYTHON, "-I", "-B", str(Path(script).resolve()), "case", "--key", str(Path(key_path).resolve()),
                "--case", name, "--root", str(copy), "--out", str(out)]
        try:
            done = subprocess.run(argv, cwd=copy, env=env, capture_output=True, text=True, timeout=timeout,
                                  stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return False, f"it took more than {timeout} seconds"
        if not out.is_file():
            said = (done.stderr.strip() or done.stdout.strip()).splitlines()
            return False, "it stopped without a result" + (f": {said[-1]}" if said else "")
        result = json.loads(out.read_text())
        return bool(result["passed"]), str(result["message"])
