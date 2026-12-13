import dataclasses
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from briefbench import maintenance, presets, runner
from briefbench.log import data_dir
from briefbench.presets import KEY_ENVS

KEY = "sk-test-CANARY-0123456789abcdef-Q9Z7"          # fake; valid nowhere
# The real data dirs, captured before HOME and BRIEFBENCH_HOME are redirected. No test may touch them.
REAL_DIRS = sorted({Path.home() / ".briefbench", data_dir(os.environ)})
_REAL_STATE = None


def assert_private(path):
    if os.name != "nt":
        assert path.stat().st_mode & 0o777 == (0o700 if path.is_dir() else 0o600), path
        return
    import ctypes as c
    api = c.windll.advapi32
    buf, ptr = c.create_string_buffer(4096), c.c_wchar_p()
    assert api.GetFileSecurityW(str(path), 4, buf, len(buf), c.byref(c.c_ulong()))
    assert api.ConvertSecurityDescriptorToStringSecurityDescriptorW(buf, 1, 4, c.byref(ptr), None)
    try:
        grants = re.findall(r"\(A;[^)]*;;;([^)]*)\)", ptr.value)
        assert set(grants) == {"SY", "BA", "OW"}, (path, grants)
    finally:
        c.windll.kernel32.LocalFree(ptr)


def _real_state():
    """For each real data dir: None if it is missing, else the name, size and mtime of everything in it."""
    state = []
    for d in REAL_DIRS:
        try:
            state.append(sorted((p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in d.iterdir()))
        except OSError:
            state.append(None)
    return state


def pytest_sessionstart(session):
    global _REAL_STATE
    _REAL_STATE = _real_state()


def pytest_sessionfinish(session, exitstatus):
    if _real_state() != _REAL_STATE:
        session.exitstatus = 1
        print(f"\nERROR: the test run changed the real data dir: {', '.join(map(str, REAL_DIRS))}")


@pytest.fixture(scope="session")
def system_alias(tmp_path_factory):
    path = tmp_path_factory.mktemp("interpreter")
    (path / "python3.exe").symlink_to(sys._base_executable)
    return path


@pytest.fixture(autouse=True)
def hermetic(request, monkeypatch, tmp_path):
    monkeypatch.setenv("BRIEFBENCH_HOME", str(tmp_path / "bbhome"))
    (tmp_path / "tmp").mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "tmp"))   # trial worktrees and judge folders go here
    # Runner tests use an installed-runner layout; maintenance tests supply an isolated registry.
    monkeypatch.setattr(maintenance, "ROOT", tmp_path / "public-registry")
    if request.node.get_closest_marker("live") is None:       # live tests keep HOME: the agent CLIs' logins live there
        monkeypatch.setenv("HOME", str(tmp_path / "home"))
        monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
        monkeypatch.setenv("CODEX_HOME", str(tmp_path / "home/.codex"))
        if os.name == "nt":
            monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
            monkeypatch.setenv("PYTHONUTF8", "1")
            system = request.getfixturevalue("system_alias")
            monkeypatch.setenv("PATH", os.pathsep.join([str(system), sys.base_prefix, str(Path(shutil.which("git")).parents[1] / "usr/bin"),
                                                        os.environ["PATH"]]))
            windows_standins(monkeypatch, tmp_path)
        monkeypatch.setattr(runner, "SHORT_TEMP", str(tmp_path / "tmp"))   # each arm's temporary folder, not /tmp
        for name in KEY_ENVS:
            monkeypatch.delenv(name, raising=False)
        for key, agent in presets.AGENTS.items():              # never the real CLIs in the desktop apps
            monkeypatch.setitem(presets.AGENTS, key, dataclasses.replace(agent, bundled=()))


def windows_standins(monkeypatch, root):
    """Windows lacks executable shebangs. Expand only the throwaway Python wrappers,
    before creating a job, with no shell interpolation of the worker prompt."""
    def find(agent):
        for name in agent.commands:
            for folder in os.environ["PATH"].split(os.pathsep):
                path = Path(folder, name)
                if path.is_relative_to(root) and path.is_file():
                    return str(path)
    def expand(args):
        if isinstance(args, (list, tuple)) and args:
            path = Path(args[0])
            if path.is_relative_to(root) and not path.suffix and path.is_file() and not path.is_symlink():
                lines = path.read_text().splitlines()
                if lines and lines[0] == "#!/bin/sh":
                    return [*shlex.split(lines[1])[1:-1], *args[1:]]
        return args
    spawn, run = runner.spawn, subprocess.run
    monkeypatch.setattr(presets.Agent, "find", find)
    monkeypatch.setattr(runner, "spawn", lambda cmd, *a, **kw: spawn(expand(cmd), *a, **kw))
    monkeypatch.setattr(subprocess, "run", lambda args, *a, **kw: run(expand(args), *a, **kw))


@pytest.fixture
def agents(tmp_path, monkeypatch):
    """Fake `claude` and `codex` on PATH. Returns a function that reads the calls they got."""
    folder = tmp_path / "bin"
    folder.mkdir()
    fake = Path(__file__).with_name("fake_agent.py")
    for name in ("claude", "codex"):
        script = folder / name
        script.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{fake}" {name} "$@"\n')
        script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("FAKE_CALLS", str(tmp_path / "calls.jsonl"))
    return lambda: [json.loads(line) for line in (tmp_path / "calls.jsonl").read_text().splitlines()] \
        if (tmp_path / "calls.jsonl").exists() else []


@pytest.fixture
def repo(tmp_path):
    """A git repo with one commit: README.md and tests/test_x.py."""
    root = tmp_path / "repo"
    (root / "tests").mkdir(parents=True)
    (root / "README.md").write_text("demo\n")
    (root / "tests" / "test_x.py").write_text("def test_x():\n    assert True\n")
    for args in (["init", "-q"], ["add", "-A"],
                 ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"]):
        subprocess.run(["git", *args], cwd=root, check=True)
    return root
