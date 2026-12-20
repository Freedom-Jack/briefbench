"""Isolated trial worktrees, protected files and process groups driven by CLI presets."""
from __future__ import annotations

import hashlib, json, os, queue, re, shutil, signal
import subprocess, sys, tempfile, threading, time
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

from .errors import AgentError, ConfigError
from .log import linked, protect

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

def read_only_python(source: Path):
    """Test isolation before exposing a single file in a fresh private grader directory."""
    root = source.parent
    if not source.is_file() or linked(source) or source.name not in ("report.py","preview.py"):
        raise ConfigError("Use a regular file in a fresh private grader directory.")
    if sys.platform=="darwin":
        python, box = Path(sys._base_executable).resolve(), "/usr/bin/sandbox-exec"
        lib = Path(sys.base_prefix).resolve()/"lib"
        profile = f"""(version 1)(deny default)(import "dyld-support.sb")(allow sysctl-read)
(allow process-exec (literal {json.dumps(str(python))}))
(allow file-read* file-map-executable (subpath "/System/Library") (subpath "/usr/lib")
 (subpath {json.dumps(str(lib))}) (literal {json.dumps(str(python))}))
(allow file-read* (literal {json.dumps(str(root))}) (literal {json.dumps(str(source))}))"""
        cmd, work = [box,"-p",profile], str(root)
    elif sys.platform=="linux":
        python, box, work = Path("/usr/bin/python3"), "/usr/bin/bwrap", "/work"
        cmd = [box,"--die-with-parent","--unshare-all","--new-session","--clearenv","--dev","/dev"]
        for path in (str(python),"/usr/lib","/lib","/lib64"):
            if Path(path).exists():
                cmd.extend(["--ro-bind",path,path])
        cmd += ["--ro-bind",str(source),work+"/"+source.name,"--chdir",work,"--remount-ro","/"]
    else:
        raise ConfigError("The local grader requires a read-only sandbox on macOS or Linux with bubblewrap.")
    cmd.extend([str(python),"-I","-B","-S","-c"])
    probe = f"""import os, sys
name = {source.name!r}
if sys.platform == "linux":
    assert not os.path.exists('/etc/passwd') and os.listdir('.') == [name]
    assert all(os.statvfs(p).f_flag & os.ST_RDONLY for p in ('.',name))
assert not os.path.exists('private') and not os.access(name, os.W_OK)
assert open(name,'rb').read(1) is not None
try: open('write-probe','wb')
except OSError: pass
else: raise AssertionError
"""
    (root/"private").touch()
    try:
        subprocess.run([*cmd,probe],cwd=root,env={},stdin=subprocess.DEVNULL,capture_output=True,timeout=10,check=True)
    except (OSError, subprocess.SubprocessError):
        raise ConfigError("Local grader failed its read-only boundary check. Preview only.") from None
    return cmd, work, [hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (box,python)]

def git(cwd, *args: str, check: bool = True, binary: bool = False):
    try:
        done = subprocess.run(["git", *args], cwd=cwd, env=os.environ, capture_output=True, stdin=subprocess.DEVNULL)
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
    """Give each arm its own clone outside the task tree, away from the other arm and the answer key."""
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    paths = {}
    with ExitStack() as cleanup:
        for side in sides:
            path = Path(tempfile.mkdtemp(prefix="briefbench-", dir=base)) / "work"
            cleanup.callback(discard_clone, path, base)
            protect(path.parent)
            git(path.parent, "clone", "--quiet", "--no-hardlinks", "--no-checkout",
                "-c", "core.autocrlf=false", str(root), str(path))
            git(path, "checkout", "--quiet", "--detach", commit)
            git(path, "remote", "remove", "origin")
            git(path, "reflog", "expire", "--expire=now", "--all")      # "clone: from <the task's folder>"
            shutil.rmtree(path / ".git" / "logs", ignore_errors=True)
            paths[side] = path
        cleanup.pop_all()
    return paths

SHORT_TEMP = tempfile.gettempdir() if os.name == "nt" else "/tmp"

def temp_folder() -> Path:
    """Keep the per-arm path short so the CLI never falls back to shared temporary storage."""
    return protect(Path(tempfile.mkdtemp(prefix="bb-", dir=SHORT_TEMP if os.path.isdir(SHORT_TEMP) else None)))

def discard_clone(work, base):
    work = Path(work)
    if work.name != "work":
        raise ConfigError("Unexpected clone location. Check the trial metadata.")
    _discard(work.parent, base, "briefbench-")

def discard_temp(folder):
    _discard(Path(folder), Path(SHORT_TEMP if os.path.isdir(SHORT_TEMP) else tempfile.gettempdir()), "bb-")

def _discard(root, base, prefix):
    """Remove only a generated directory, allowing Windows time to release a terminated job's handles."""
    if not root.name.startswith(prefix) or linked(root) or root.resolve().parent != base.resolve():
        raise ConfigError("Unexpected trial directory. Check the trial metadata.")
    def retry(func, path, error):
        if (os.name != "nt" or func not in (os.unlink, os.remove, os.rmdir) or linked(Path(path))
                or not Path(path).resolve().is_relative_to(root.resolve())):
            raise error[1]
        if getattr(error[1], "winerror", None) == 32:
            time.sleep(.15)
        elif getattr(error[1], "winerror", None) == 5:
            os.chmod(path, 0o600)
        else:
            raise error[1]
        func(path)
    if root.exists():
        shutil.rmtree(root, onerror=retry)

@dataclass(frozen=True)
class Done:
    code: int | None        # None: stopped at the timeout, or by Ctrl-C
    seconds: float

def spawn(command, cwd, env, stdout, stderr, *, stream=False):
    """Start an entire process group, on Windows suspending the child until assigned to a kill-on-close job."""
    args = dict(cwd=cwd, env=env, stdout=stdout, stderr=stderr)
    if os.name != "nt":
        return subprocess.Popen(command, **args, shell=isinstance(command, str), start_new_session=True,
                                stdin=subprocess.PIPE if stream else subprocess.DEVNULL)
    import ctypes as c
    # A pipe gate avoids the race between starting an executable and assigning its children to the job.
    bootstrap = ("import os,subprocess,sys; os.read(0,1)==b'+' or sys.exit(125); "
                 "sys.exit(subprocess.call(sys.argv[1:]))")
    if isinstance(command, str):
        # Generated checks and the existing setup contract use POSIX shell quoting.
        shell = Path(shutil.which("git")).parents[1] / "bin" / "sh.exe"
        command = [str(shell), "-c", command] if shell.is_file() else [os.environ["COMSPEC"], "/d", "/c", command]
    kernel = c.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = c.c_void_p
    job = c.c_void_p(kernel.CreateJobObjectW(None, None))
    if not job:
        raise c.WinError(c.get_last_error())
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, LimitFlags at offset 16.
    info = c.create_string_buffer(144 if c.sizeof(job) == 8 else 112)
    c.c_uint32.from_buffer(info, 16).value = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    proc = None
    try:
        if not kernel.SetInformationJobObject(job, 9, info, len(info)):
            raise c.WinError(c.get_last_error())
        proc = subprocess.Popen([str(Path(sys._base_executable).resolve()), "-I", "-S", "-c", bootstrap, *command], **args,
                                stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        if not kernel.AssignProcessToJobObject(job, c.c_void_p(int(proc._handle))):
            raise c.WinError(c.get_last_error())
        proc.job = job
        proc.stdin.write(b"+")
        proc.stdin.flush()
        if not stream:
            proc.stdin.close()
        return proc
    except BaseException:
        kernel.CloseHandle(job)
        if proc:
            proc.kill()
            proc.wait()
        raise

def start(command, cwd: Path, env, out: Path, err: Path | None = None) -> subprocess.Popen:
    """Run argv directly or text through a shell, with closed stdin and a separate process group."""
    with open(out, "wb") as stdout, open(err or os.devnull, "wb") as stderr:
        return spawn(command, cwd, env, stdout, stderr if err else subprocess.STDOUT)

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
                    if os.name == "nt":
                        stop(p)
                    done[i] = Done(p.returncode, round(elapsed, 1))
            if len(done) < len(procs):
                if elapsed > timeout:
                    for i, p in enumerate(procs):
                        if i not in done:
                            stop(p)
                            done[i] = Done(None, round(elapsed, 1))
                time.sleep(0.05)
    except BaseException:
        for p in procs:
            stop(p)
        raise
    return [done[i] for i in range(len(procs))]

def stop(p: subprocess.Popen) -> None:
    if os.name == "nt":
        import ctypes
        if job := getattr(p, "job", None):
            ctypes.windll.kernel32.CloseHandle(job)
            p.job = None
        elif p.poll() is None:
            p.kill()
        p.wait(timeout=5)
        return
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

def bounded_lines(stream, limit):
    """Bound untrusted grader input on pipes, including handles that cannot be selected on Windows."""
    messages = queue.Queue(8)
    def read():
        try:
            while line := stream.readline(limit+1):
                if len(line)>limit or not line.endswith("\n"):
                    break
                messages.put_nowait(line)
            messages.put_nowait(None)
        except (queue.Full, OSError, UnicodeError):
            return
    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    return reader,messages

class Conversation:
    """One CLI interview with per-turn output and whole-group shutdown on timeout, EOF or cancellation."""

    def __init__(self, command, cwd, env, err, finished, protocol=None):
        self.err = err
        with err.open("wb") as stderr:
            self.proc = spawn(command, cwd, env, subprocess.PIPE, stderr, stream=True)
        self.chunks = queue.SimpleQueue()
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()
        self.pending, self.finished, self.cost = b"", finished, 0.0
        self.protocol = protocol

    def _read(self):
        try:
            while chunk := self.proc.stdout.read1(65536):
                self.chunks.put(chunk)
        finally:
            self.chunks.put(b"")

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
                        event = line.rstrip(b"\r").decode("utf-8", "replace")
                        if self.protocol:
                            self.send(self.protocol.receive(event))
                        elif self.finished(event):
                            return Done(0, round(time.monotonic() - begin, 1))
                    if self.protocol and self.protocol.finished:
                        return Done(0, round(time.monotonic() - begin, 1))
                    try:
                        chunk = self.chunks.get(timeout=0.1)
                    except queue.Empty:
                        continue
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
        self.reader.join(5)
        try:
            self.proc.stdin.close()
        except BrokenPipeError:
            pass
        self.proc.stdout.close()

def changed(worktree: Path, paths=()) -> bool:
    return bool(git(worktree, "status", "--porcelain", "--", *paths).strip())

def restore_protected(worktree: Path, commit: str, paths: list[str]) -> bool:
    """Report changes and restore protected paths from the commit, raising if restoration fails."""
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
