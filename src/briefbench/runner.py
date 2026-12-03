"""Trials on disk: two git worktrees of one commit, commands run in them with a timeout, protected paths and diffs.
Vendor-neutral: agent CLIs arrive as argv lists built from presets."""
from __future__ import annotations

import os
import re
import selectors
import shutil
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from .errors import AgentError, ConfigError


WORKER_ENVIRONMENTS = {"isolated-git/1": {"GIT_CONFIG_GLOBAL": os.devnull}}


def worker_environment(profile):
    if profile is None:
        return None
    if not isinstance(profile, str) or profile not in WORKER_ENVIRONMENTS:
        raise ConfigError("Unknown worker environment profile.")
    return {"profile": profile, "variables": WORKER_ENVIRONMENTS[profile].copy()}


def worker_environment_variables(exp):
    saved = exp.get("worker_environment")
    if saved is None:
        return {}
    if (exp.get("scoring") != "check" or not isinstance(saved, dict)
            or saved != worker_environment(saved.get("profile"))):
        raise ConfigError("The frozen worker environment differs from the supported profile. Start a new experiment.")
    return saved["variables"]


def git(cwd, *args: str, check: bool = True, binary: bool = False):
    try:
        done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        raise ConfigError("git is not installed or not on PATH.") from None
    if check and done.returncode:
        raise ConfigError(f"git {' '.join(args[:2])} failed in {cwd}: "
                          f"{done.stderr.decode('utf-8', 'replace').strip()[:300]}")
    return done.stdout if binary else done.stdout.decode("utf-8", "replace")


def repo_root(cwd: Path) -> Path:
    try:
        return Path(git(cwd, "rev-parse", "--show-toplevel").strip())
    except ConfigError:
        raise ConfigError("run `briefbench ab` inside the git repo of the task, at the commit to start from.") from None


def head(root: Path) -> str:
    try:
        return git(root, "rev-parse", "HEAD").strip()
    except ConfigError:
        raise ConfigError("the repo has no commit yet; trials start from a commit.") from None


def commit(root: Path, rev: str) -> str:
    """The full id of the commit `rev` names, which must exist in the repo."""
    try:
        return git(root, "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}").strip()
    except ConfigError:
        raise ConfigError(f"the repo {root} has no commit {rev}.") from None


def dirty(root: Path) -> bool:
    return bool(git(root, "status", "--porcelain", "--untracked-files=no").strip())


def add_worktrees(root: Path, commit: str, trial_dir: Path) -> dict[str, Path]:
    paths = {side: trial_dir / side for side in ("a", "b")}
    for path in paths.values():
        git(root, "worktree", "add", "--detach", "--quiet", str(path), commit)
    return paths


def add_clones(root: Path, commit: str, base: Path, sides=("a", "b")) -> dict[str, Path]:
    """For materials with an answer key: a clone of the task repo for each arm (both, or one in a run), each in a
    randomly named folder of its own under `base`, which lies outside the data folder and outside the system's
    temporary folders (a sandboxed worker may write to those). Unlike worktrees, a clone holds no link back to the
    task's folder, and the arms share nothing, so neither can find the other or the answer key by looking around."""
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    paths = {}
    for side in sides:
        path = Path(tempfile.mkdtemp(prefix="briefbench-", dir=base)) / "work"
        git(Path(path.parent), "clone", "--quiet", "--no-hardlinks", "--no-checkout", str(root), str(path))
        git(path, "checkout", "--quiet", "--detach", commit)
        git(path, "remote", "remove", "origin")
        git(path, "reflog", "expire", "--expire=now", "--all")      # "clone: from <the task's folder>"
        shutil.rmtree(path / ".git" / "logs", ignore_errors=True)
        paths[side] = path
    return paths


SHORT_TEMP = "/tmp"


def temp_folder() -> Path:
    """A private temporary folder for one arm of a task-file trial, with a short path: an agent CLI given a long one
    may fall back to a temporary folder that every session on the machine shares, where the other arm writes too."""
    return Path(tempfile.mkdtemp(prefix="bb-", dir=SHORT_TEMP if os.path.isdir(SHORT_TEMP) else None))


@dataclass(frozen=True)
class Done:
    code: int | None        # None: stopped at the timeout, or by Ctrl-C
    seconds: float


def start(command, cwd: Path, env, out: Path, err: Path | None = None) -> subprocess.Popen:
    """A list runs without a shell; a string, such as your setup or check command, runs in one. Stdin is closed,
    since some agent CLIs wait for it otherwise. Each process leads its own group, so stopping it stops its children."""
    with open(out, "wb") as stdout, open(err or os.devnull, "wb") as stderr:
        return subprocess.Popen(command, cwd=cwd, env=env, shell=isinstance(command, str), stdin=subprocess.DEVNULL,
                                stdout=stdout, stderr=stderr if err else subprocess.STDOUT, start_new_session=True)


def wait(procs: list[subprocess.Popen], timeout: float, observe=None) -> list[Done]:
    """Wait for all of them together; whatever is still running at the timeout is stopped."""
    begin, done = time.monotonic(), {}
    try:
        while len(done) < len(procs):
            elapsed = time.monotonic() - begin
            if observe:
                observe()
            for i, p in enumerate(procs):
                if i not in done and p.poll() is not None:
                    done[i] = Done(p.returncode, round(elapsed, 1))
            if len(done) < len(procs):
                if elapsed > timeout:
                    for i, p in enumerate(procs):
                        if i not in done:
                            stop(p)
                            done[i] = Done(None, round(elapsed, 1))
                time.sleep(0.05)
    except (KeyboardInterrupt, OSError):
        for p in procs:
            stop(p)
        raise
    return [done[i] for i in range(len(procs))]


def stop(p: subprocess.Popen) -> None:
    for sig, grace in ((signal.SIGTERM, 5.0), (signal.SIGKILL, 5.0)):
        try:
            os.killpg(p.pid, sig)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            p.wait(timeout=grace)
            return
        except subprocess.TimeoutExpired:
            continue


class Conversation:
    """One CLI process for one skill's interview. Each exchange saves only that turn's output. No session survives
    the trial; timeout, EOF and cancellation all close the process group. The preset owns the wire format."""

    def __init__(self, command, cwd, env, err, finished, protocol=None):
        self.err = err
        with err.open("wb") as stderr:
            self.proc = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=stderr, start_new_session=True)
        self.selector = selectors.DefaultSelector()
        self.selector.register(self.proc.stdout, selectors.EVENT_READ)
        self.pending, self.finished, self.cost = b"", finished, 0.0
        self.protocol = protocol

    def send(self, messages):
        for message in messages:
            self.proc.stdin.write((message + "\n").encode())
        self.proc.stdin.flush()

    def exchange(self, message: str, out: Path, timeout: float) -> Done:
        begin = time.monotonic()
        try:
            self.send(self.protocol.message(message) if self.protocol else [message])
            with out.open("wb") as target:
                while time.monotonic() - begin < timeout:
                    while b"\n" in self.pending:
                        line, self.pending = self.pending.split(b"\n", 1)
                        target.write(line + b"\n")
                        event = line.decode("utf-8", "replace")
                        if self.protocol:
                            self.send(self.protocol.receive(event))
                        elif self.finished(event):
                            return Done(0, round(time.monotonic() - begin, 1))
                    if self.protocol and self.protocol.finished:
                        return Done(0, round(time.monotonic() - begin, 1))
                    for key, _ in self.selector.select(0.1):
                        chunk = os.read(key.fd, 65536)
                        if not chunk:
                            target.write(self.pending)
                            return Done(1, round(time.monotonic() - begin, 1))
                        self.pending += chunk
            self.close()
            return Done(None, round(time.monotonic() - begin, 1))
        except (BrokenPipeError, OSError, ValueError, KeyError) as e:
            raise AgentError(f"the interview stream failed: {e}") from e

    def close(self):
        stop(self.proc)
        self.selector.close()
        try:
            self.proc.stdin.close()
        except BrokenPipeError:
            pass
        self.proc.stdout.close()


def changed(worktree: Path, paths=()) -> bool:
    return bool(git(worktree, "status", "--porcelain", "--", *paths).strip())


def restore_protected(worktree: Path, commit: str, paths: list[str]) -> bool:
    """Put the protected paths back as they are in the commit. True if the agent had changed them. A path the commit
    lacks is only cleared of new files: one such path must not stop the others from being put back. Raises
    AgentError if a path still differs afterwards, so the trial fails instead of judging edited tests."""
    if not paths or not changed(worktree, paths):
        return False
    if known := [p for p in paths if _exists(worktree, commit, p)]:
        git(worktree, "checkout", commit, "--", *known)
    git(worktree, "clean", "-fdq", "--", *paths)
    if changed(worktree, paths):
        raise AgentError(f"the protected paths could not be put back in {worktree}")
    return True


def _exists(worktree: Path, commit: str, path: str) -> bool:
    done = subprocess.run(["git", "cat-file", "-e", f"{commit}:{'' if path == '.' else path}"], cwd=worktree,
                          capture_output=True, stdin=subprocess.DEVNULL)
    return done.returncode == 0


def save_diff(worktree: Path, commit: str, path: Path) -> dict:
    """Everything the agent changed, new files included, as a patch that `git apply` takes."""
    git(worktree, "add", "-A")
    patch = git(worktree, "diff", "--cached", "--binary", commit, binary=True)
    path.write_bytes(patch)
    numbers = git(worktree, "diff", "--cached", "--shortstat", commit)
    files, plus, minus = (int(m.group(1)) if (m := re.search(rf"(\d+) {word}", numbers)) else 0
                          for word in ("files? changed", "insertion", "deletion"))
    return {"files": files, "insertions": plus, "deletions": minus, "bytes": len(patch)}


def tail(path: Path, lines: int = 20) -> str:
    try:
        text = path.read_bytes().decode("utf-8", "replace")
    except OSError:
        return ""
    return "\n".join(text.rstrip().splitlines()[-lines:])
