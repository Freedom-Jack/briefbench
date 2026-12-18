"""Real local filesystem and process primitives. No agent or network."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest

from briefbench import cli, log, presets, runner
from briefbench.errors import ConfigError


def test_cross_process_lock_contention_crash_and_exception(tmp_path):
    lock = tmp_path / "pool.lock"
    script = """
from pathlib import Path
from briefbench.log import exclusive
import sys,time
with exclusive(Path(sys.argv[1])):
    print('held', flush=True)
    time.sleep(20)
"""
    with subprocess.Popen([sys.executable, "-c", script, str(lock)], stdout=subprocess.PIPE) as child:
        try:
            assert child.stdout.readline().strip() == b"held"
            assert cli._alive(child.pid)
            with pytest.raises(BlockingIOError), log.exclusive(lock, wait=False):
                pytest.fail("entered twice")
        finally:
            child.kill()
            child.wait(5)
    # Windows may finish releasing a terminated process's byte locks asynchronously.
    deadline = time.monotonic() + 5
    while True:
        try:
            with pytest.raises(RuntimeError), log.exclusive(lock, wait=False):
                raise RuntimeError()
            break
        except BlockingIOError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(.025)
    with log.exclusive(lock, wait=False):
        assert lock.is_file()


def test_timeout_also_stops_descendants(tmp_path):
    sentinel = tmp_path / "late-write"
    script = """import subprocess,sys,time
child=subprocess.Popen([sys.executable,'-c',"from pathlib import Path;import time;time.sleep(1.5);Path('late-write').touch()"])
print(child.pid,flush=True)
time.sleep(20)
"""
    out = tmp_path / "output"
    p = runner.start([sys.executable, "-c", script], tmp_path, os.environ, out)
    begin = time.monotonic()
    while not out.stat().st_size and time.monotonic() - begin < 5:
        time.sleep(.02)
    assert runner.wait([p], .2)[0].code is None
    assert int(out.read_bytes()) > 0
    time.sleep(1.6)
    assert not sentinel.exists()


def test_fake_auth_reports_and_ambiguous_routes_fail_closed():
    check = presets.AGENTS["codex"].on_plan
    assert not any(check(x) for x in ("not using ChatGPT", "ChatGPT and API", "login via ChatGPT"))
    check = presets.AGENTS["claude-code"].on_plan
    assert not check('{"loggedIn":true}')
    assert not check('{"loggedIn":true,"authMethod":"claude.ai","apiKeySource":"project"}')
    assert presets.agent_env({"OpenAI_API_KEY": "fake", "OpenAI_BASE_URL": "fake", "CODEX_ACCESS_TOKEN": "fake"}) == {}


def test_cleanup_never_uses_an_unrelated_clone_parent(tmp_path):
    folder = tmp_path / "briefbench-outside" / "work"
    folder.mkdir(parents=True)
    with pytest.raises(ConfigError):
        runner.discard_clone(folder, tmp_path / "runs")
    assert folder.exists()


def test_clone_matches_frozen_bytes_when_worker_ignores_host_git_defaults(tmp_path, monkeypatch):
    starter = tmp_path / "synthetic"
    starter.mkdir()
    runner.git(starter, "init", "-q")
    original = b"first\nsecond\n"
    (starter / "fixture.py").write_bytes(original)
    runner.git(starter, "-c", "core.autocrlf=false", "add", "fixture.py")
    runner.git(starter, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-qm", "Input")
    profile = tmp_path / "host.cfg"
    profile.write_text("[core]\n    autocrlf = true\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(profile))
    base = tmp_path / "runs"
    work = runner.add_clones(starter, runner.head(starter), base, ("a",))["a"]
    try:
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
        assert (work / "fixture.py").read_bytes() == original
        assert runner.git(work, "diff", "--name-only", "HEAD") == ""
    finally:
        runner.discard_clone(work, base)


def test_partial_clone_failure_releases_both_arms_only(tmp_path, monkeypatch):
    runs = tmp_path / "runs"
    neighbor = runs / "briefbench-neighbor"
    neighbor.mkdir(parents=True)
    created = []
    def fail_second(cwd, command, *args):
        if command == "clone":
            work = Path(args[-1])
            work.mkdir()
            created.append(work)
        if command == "checkout" and len(created)==2:
            raise ConfigError("interrupted checkout")
    monkeypatch.setattr(runner,"git",fail_second)
    with pytest.raises(ConfigError,match="interrupted checkout"):
        runner.add_clones(tmp_path, "fixture", runs)
    assert len(created)==2 and list(runs.iterdir())==[neighbor]


def test_failed_checkout_releases_the_session_scratch(tmp_path, monkeypatch):
    import runpy
    module = runpy.run_path(str(Path(__file__).parents[1] / "scripts/paired_screen.py"))
    temp = runner.temp_folder()
    monkeypatch.setattr(runner, "temp_folder", lambda:temp)
    def fail(*args):
        raise ConfigError("interrupted clone")
    monkeypatch.setattr(runner, "add_clones", fail)
    factory = module["session_factory"](None,None,None,None,os.environ)
    with pytest.raises(ConfigError, match="interrupted clone"), factory({"repo":str(tmp_path),"commit":"x"},"p","a"):
        pytest.fail("worker received a partial clone")
    assert not temp.exists()


def test_temp_cleanup_refuses_a_borrowed_path(tmp_path):
    outside = tmp_path / "bb-other"
    outside.mkdir()
    with pytest.raises(ConfigError):
        runner.discard_temp(outside)
    assert outside.is_dir()
    here = runner.temp_folder()
    (here / "note").touch()
    runner.discard_temp(here)
    runner.discard_temp(here)
    assert not here.exists()


@pytest.mark.skipif(os.name != "nt", reason="Native Windows share modes")
def test_cleanup_waits_for_a_transient_windows_handle(monkeypatch):
    from contextlib import ExitStack

    directory = runner.temp_folder()
    with ExitStack() as stack:
        log.pin(stack, directory)
        # Exercise an actual sharing violation, then release the handle during the retry.
        seen = []
        def release(delay):
            seen.append(delay)
            stack.close()
        monkeypatch.setattr(runner.time, "sleep", release)
        runner.discard_temp(directory)
    assert seen and not directory.exists()


@pytest.mark.skipif(os.name != "nt", reason="Native Windows share modes")
def test_persistent_windows_handle_still_reports_cleanup_failure():
    from contextlib import ExitStack

    directory = runner.temp_folder()
    with ExitStack() as stack:
        log.pin(stack, directory)
        with pytest.raises(PermissionError):
            directory.rename(directory.with_suffix(".renamed"))
        with pytest.raises(PermissionError) as e:
            runner.discard_temp(directory)
        assert e.value.winerror == 32
    assert directory.is_dir()
    runner.discard_temp(directory)
