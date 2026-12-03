"""Stage and bind the two delivery modes of the native project-rule comparison."""
import hashlib
import inspect
import json
from pathlib import Path
import shlex
import shutil
import stat
import sys

from . import experiment, native_guide_hook, runner
from .errors import AgentError, ConfigError

MATERIAL = "report-contracts/1"
GUIDE = "docs/publishing.md"
COMMON = b"Use the project files as the source for the task.\n"
HOOK = Path(native_guide_hook.__file__).resolve()


class PreflightError(AgentError):
    """A local startup check failed before any worker received a request."""


def identity(agent):
    if not agent.native_guide or not agent.retry_receipt:
        raise ConfigError("This worker has no supported project instruction observer.")
    files, configure = agent.native_guide
    return {"material": MATERIAL, "path": GUIDE, "instruction_files": list(files),
            "sha256": hashlib.sha256(Path(__file__).read_bytes() + HOOK.read_bytes()
                                     + inspect.getsource(configure).encode()).hexdigest()}


class Guide:
    def __init__(self, agent, work, commit, side, out, native, prompt):
        self.native, self.side, self.out = native, side, out
        self.preflight_seconds = None
        names, self.configure = agent.native_guide
        self.guide, self.common = (work / name for name in names)
        guide = runner.git(work, "show", f"{commit}:{GUIDE}", binary=True)
        if not guide.strip() or guide != (guide.decode().rstrip() + "\n").encode():
            raise ConfigError("The project guide must contain plain UTF-8 text with one final newline.")
        self.files = {self.guide: guide, self.common: COMMON}
        if any(path.exists() or path.is_symlink() for path in self.files):
            raise ConfigError("The project already contains a staged instruction filename.")
        for path, data in self.files.items():
            with path.open("xb") as handle:
                handle.write(data)
        self.prompt = prompt if native else prompt + "\n\n" + guide.decode()
        self.prompt_hash = native_guide_hook.digest(self.prompt.encode())
        paths = {str(self.guide.resolve()): ["guide", "Project"], str(self.common.resolve()): ["common", "Local"]}
        self.expected = sorted([paths[str(path.resolve())][0], native_guide_hook.digest(data)]
                               for path, data in self.files.items() if native or path == self.common)
        self.config = {"paths": paths, "sources": self.expected, "prompt_sha256": self.prompt_hash}

    def bind(self, command, phase, permit):
        config = self.out / f"{self.side}.guide-{phase}.json"
        receipt = config.with_suffix(".jsonl")
        experiment.write_private(config, self.config | {"receipt": str(receipt), "permit": permit})
        callback = shlex.join([sys.executable, "-I", str(HOOK), str(config)])
        protected = (*self.files, config, receipt)
        return self.configure(command, self.guide, self.native, callback, protected, phase), receipt

    def start(self, command, cwd, env):
        argv, receipt = self.bind(command, "setup", False)
        [done] = runner.wait([runner.start(argv, cwd, env, self.out / f"{self.side}.guide-setup.out",
                                           self.out / f"{self.side}.guide-setup.err")], 20)
        events = native_guide_hook.rows(receipt)
        starts = [row["session"] for row in events if row["event"] == "start"]
        if done.code != 0 or len(starts) != 1 or native_guide_hook.sources(events, starts[0]) != self.expected:
            raise PreflightError("The expected native project instruction receipt was unavailable before the worker launch.")
        self.preflight_seconds = done.seconds
        return self.bind(command, "worker", True)

    def finish(self, receipt, session):
        events = native_guide_hook.rows(receipt)
        recorded = native_guide_hook.sources(events, session)
        starts = [row["session"] for row in events if row["event"] == "start"]
        submitted = [row for row in events if row["event"] == "submit"]
        verified = (bool(session) and starts == [session] and recorded == self.expected and len(submitted) == 1
                    and submitted[0] == {"event": "submit", "session": session, "prompt_sha256": self.prompt_hash})
        return {"placement": "native" if self.native else "inline", "verified": verified,
                "preflight_seconds": self.preflight_seconds,
                "guide_sha256": native_guide_hook.digest(self.files[self.guide]), "prompt_sha256": self.prompt_hash}

    def cleanup(self):
        changed = False
        for path, data in self.files.items():
            try:
                status = path.lstat()
            except FileNotFoundError:
                changed = True
                continue
            changed |= (not stat.S_ISREG(status.st_mode) or status.st_size != len(data) or path.read_bytes() != data)
            if stat.S_ISDIR(status.st_mode):
                shutil.rmtree(path)
            else:
                path.unlink()
        return changed
