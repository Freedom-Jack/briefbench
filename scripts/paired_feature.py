"""Confined feature and retention grades for the paired session screen."""
from contextlib import contextmanager
import importlib.util
import inspect
import io
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import monotonic
from types import SimpleNamespace

from briefbench import presets, runner
from briefbench.errors import AgentError

_spec = importlib.util.spec_from_file_location("paired_feature_material", Path(__file__).parent / "materials/feature_request.py")
feature = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = feature
_spec.loader.exec_module(feature)

CLOCK = """class Clock:
    now, waits = 0, []
def _now():
    return Clock.now
def _sleep(seconds):
    Clock.waits.append(float(seconds))
    Clock.now += float(seconds)
"""
RETRY_HELPERS = "\n\n".join(inspect.getsource(f) for f in
                             (feature.Headers, feature.FakeResponse, feature.Transport, feature.rt_send))
CHILD = """import contextlib
import importlib
import json
import sys
import time

sys.path.insert(0, sys.argv[1])
kind = sys.argv[2]
""" + CLOCK + RETRY_HELPERS + """
Clock.now = float(sys.argv[3])
time.time = time.monotonic = time.perf_counter = _now
time.sleep = _sleep
module = importlib.import_module({"ratelimit": "service.app", "paging": "catalog.store", "retry": "notify.sender"}[kind])
target = None
delivery = getattr(module, "DeliveryError", None)

def field(value, name):
    return value.get(name) if isinstance(value, dict) else getattr(value, name, None)

def operation(command, args):
    global target
    if command == "app":
        target = module.App(clock=_now)
    elif command == "store":
        target = module.Store(args[0])
    elif command == "handle":
        Clock.now = args[0]
        got = target.handle(args[1])
        return {name: field(got, name) for name in ("status", "headers", "body")}
    elif command == "list":
        found = target.list(**args[0])
        return None if found is None else [{"id": field(item, "id")} for item in found]
    elif command == "delivery-type":
        return isinstance(delivery, type)
    elif command == "retry":
        script = [tuple(value) if isinstance(value, list) else value for value in args[0]]
        calls, error, waits = rt_send(module, script)
        return [calls, ("delivery" if isinstance(delivery, type) and isinstance(error, delivery)
                        else type(error).__name__ if error else None), waits]
    else:
        raise ValueError("unknown probe")

for line in sys.stdin:
    command, args = json.loads(line)
    try:
        value = operation(command, args)
        result = {"value": value}
    except Exception as error:
        result = {"error": type(error).__name__}
    print(json.dumps(result), flush=True)
"""


class Channel:
    def __init__(self, process):
        self.process = process
        self.selector = selectors.DefaultSelector()
        self.selector.register(process.stdout, selectors.EVENT_READ)
        self.pending = b""

    def call(self, command, *arguments):
        packet = (json.dumps([command, arguments]) + "\n").encode()
        self.process.stdin.write(packet)
        self.process.stdin.flush()
        end = monotonic() + 5
        while b"\n" not in self.pending:
            if not self.selector.select(max(0, end - monotonic())):
                raise RuntimeError("confined feature probe timed out")
            chunk = os.read(self.process.stdout.fileno(), 65536)
            if not chunk or len(self.pending) + len(chunk) > 1_000_000:
                raise RuntimeError("invalid confined feature output")
            self.pending += chunk
        line, self.pending = self.pending.split(b"\n", 1)
        event = json.loads(line)
        if event.get("error") == "ValueError":
            raise ValueError("confined API reported ValueError")
        if "error" in event:
            raise RuntimeError("confined API reported an error")
        return event["value"]


@contextmanager
def boundary(grader, kind):
    command = [*grader.command(CHILD), kind, str(feature.T0)]
    with subprocess.Popen(command, cwd=grader.root, env=grader.env, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True) as process:
        channel = Channel(process)
        try:
            yield channel
        finally:
            channel.selector.close()
            runner.stop(process)


@contextmanager
def proxy_module(channel, kind):
    class App:
        def __init__(self, clock):
            self.clock = clock
            channel.call("app")

        def handle(self, request):
            return channel.call("handle", self.clock(), request)

    class Store:
        def __init__(self, items):
            channel.call("store", items)

        def list(self, **arguments):
            return channel.call("list", arguments)

    class DeliveryError(Exception):
        pass

    def remote_retry(module, script):
        calls, kind, waits = channel.call("retry", script)
        error = DeliveryError() if kind == "delivery" else RuntimeError(kind) if kind else None
        return calls, error, waits

    if kind == "retry":
        own_retry = feature.rt_send
        feature.rt_send = remote_retry
        try:
            yield SimpleNamespace(DeliveryError=DeliveryError if channel.call("delivery-type") else None)
        finally:
            feature.rt_send = own_retry
    else:
        yield SimpleNamespace(App=App, Store=Store)


def check(grader, key):
    kind = key["feature"]
    for name in feature.CASES[kind]:
        with boundary(grader, kind) as channel:
            try:
                with proxy_module(channel, kind) as module, feature.fake_time():
                    feature.RUN[kind](name, module, key)
            except (feature.Fail, BrokenPipeError, ValueError, RuntimeError):
                return False
    return True

RETAINED = """import sys
import unittest

sys.path.insert(0, sys.argv[1])
suite = unittest.defaultTestLoader.discover("tests")
assert suite.countTestCases()
result = unittest.TextTestRunner().run(suite)
raise SystemExit(not result.wasSuccessful())
"""
BOUNDARY = """from pathlib import Path
import sys

for path in sys.argv[2:]:
    try:
        Path(path).read_bytes()
    except PermissionError:
        continue
    raise AssertionError("private data was readable")
try:
    Path("write-probe").write_text("unexpected")
except PermissionError:
    pass
else:
    raise AssertionError("the grader's snapshot was writable")
"""


class Grader:
    def __init__(self, worker, executable, root, env, *, scratch=None):
        self.worker, self.executable, self.root = worker, executable, root.resolve()
        self.scratch = scratch
        self.env = {k: v for k, v in presets.agent_env(env).items()
                    if k in ("HOME", "LANG", "LC_ALL", "LOGNAME", "PATH", "TERM", "TMPDIR", "USER")}

    def command(self, script):
        return self.worker.argv(self.executable, "confined-grader", work=str(self.root),
                                interpreter_home=str(Path(sys.base_prefix).resolve()),
                                interpreter=str(Path(sys.executable).resolve()), script=script,
                                scratch=str(self.scratch.resolve()) if self.scratch else "")

    def local(self, script, out, *args):
        error = out.with_suffix(".err")
        done = runner.wait([runner.start([*self.command(script), *map(str, args)], self.root,
                                         self.env, out, error)], 30)[0]
        return done.code, error.read_text(errors="replace")


def unpack(root, repo, *tree):
    with tarfile.open(fileobj=io.BytesIO(runner.git(repo, "archive", *tree, binary=True))) as saved:
        saved.extractall(root, filter="data")


def grade(worker, executable, env, task, repo, output):
    """Grade a worker tree against its feature key and the unchanged starter tests."""
    key_path = Path(task["file"]).parent / "key.json"
    key = json.loads(key_path.read_text())
    with TemporaryDirectory(prefix="snapshot-", dir=output) as temporary:
        snapshot = Path(temporary)
        runner.git(repo, "add", "-A")
        unpack(snapshot, repo, runner.git(repo, "write-tree").strip())
        tests = snapshot / "tests"
        if tests.is_symlink() or tests.is_file():
            tests.unlink()
        elif tests.is_dir():
            shutil.rmtree(tests)
        unpack(snapshot, repo, task["commit"], "tests")
        grader = Grader(worker, executable, snapshot, env)
        denied, _ = grader.local(BOUNDARY, output / "boundary.out", key_path)
        if denied != 0:
            raise AgentError("the confined grader did not pass its private-access and write checks")
        result, report = grader.local(RETAINED, output / "retained.out")
        if result not in (0, 1) or "Ran " not in report:
            raise AgentError("the retained-behavior grader could not report a result")
        return {"feature": check(grader, key), "retained": result == 0}
