"""Confined feature and retention grades for the paired session screen."""
from contextlib import contextmanager, suppress
import importlib.util, inspect, io, json, queue
import runpy, shutil, subprocess, sys, tarfile
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from briefbench import log, presets, runner
from briefbench.errors import AgentError, invalid_if
from briefbench.operational_replay import BOUNDARY

_spec = importlib.util.spec_from_file_location("paired_feature_material", Path(__file__).parent / "materials/feature_request.py")
feature = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = feature
_spec.loader.exec_module(feature)

CHILD_HELPERS = "\n\n".join(inspect.getsource(f) for f in
                             (feature.field, feature.Clock, feature._now, feature._sleep, feature.Headers,
                              feature.FakeResponse, feature.Transport, feature.rt_send))
CHILD = """import contextlib, importlib, json, sys, time
sys.path.insert(0, sys.argv[1])
kind, T0 = sys.argv[2], float(sys.argv[3])
""" + CHILD_HELPERS + """
time.time = time.monotonic = time.perf_counter = _now
time.sleep = _sleep
module = importlib.import_module({"ratelimit": "service.app", "paging": "catalog.store", "retry": "notify.sender"}[kind])
target = None
delivery = getattr(module, "DeliveryError", None)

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
        result = {"value": operation(command, args)}
    except Exception as error:
        result = {"error": type(error).__name__}
    print(json.dumps(result), flush=True)
"""

class Channel:
    def __init__(self, process):
        self.process = process
        process.stdout = io.TextIOWrapper(process.stdout, encoding="utf-8")
        self.reader, self.lines = runner.bounded_lines(process.stdout, 1_000_000)

    def call(self, command, *arguments):
        self.process.stdin.write((json.dumps([command, arguments]) + "\n").encode())
        self.process.stdin.flush()
        try:
            event = log.json_object(self.lines.get(timeout=5) or "")
            invalid_if(set(event) not in ({"value"},{"error"}))
        except queue.Empty:
            raise RuntimeError("confined feature probe timed out") from None
        except (ValueError, RecursionError):
            raise RuntimeError("invalid confined feature output") from None
        invalid_if(event.get("error") == "ValueError", "confined API reported ValueError")
        if "error" in event:
            raise RuntimeError("confined API reported an error")
        return event["value"]

@contextmanager
def channel_for(command, root, env):
    with runner.spawn(command,root,env,subprocess.PIPE,subprocess.DEVNULL,stream=True) as process:
        channel = Channel(process)
        try:
            yield channel
        finally:
            runner.stop(process)
            channel.reader.join(2)
            with suppress(BrokenPipeError):
                process.stdin.close()

REPORT_PROBE = """import json, sys
sys.path.insert(0, sys.argv[1])
import report
for line in sys.stdin:
    name, args = json.loads(line)
    try:
        if name == 'public':
            value = sorted(k for k,v in vars(report).items() if not k.startswith('_') and callable(v))
        else:
            value = getattr(report, name)(*args)
        print(json.dumps({'value':[value,args]}), flush=True)
    except Exception:
        print('{"value":null}', flush=True)
"""

def report_command(root):
    command, work, identity = runner.read_only_python(root/"report.py")
    return [*command,REPORT_PROBE,work], identity

def report_grade(program=None, project=None):
    """Only inputs cross the pipe. Compare types, preserved inputs and values outside the sandbox."""
    with TemporaryDirectory(prefix="bb-report-") as folder:
        root = Path(folder).resolve()
        (root/"report.py").write_bytes(program or b"")
        command, identity = report_command(root)
        if project is None:
            return identity
        case = runpy.run_path(str(Path(__file__).with_name("materials")/"project_regressions.py"))["CASES"][project]
        with channel_for(command,root,{}) as channel:
            def matches(name, expected, *args):
                try:
                    return json.dumps(channel.call(name,*args),sort_keys=True)==json.dumps([expected,args],sort_keys=True)
                except (ValueError, RuntimeError, OSError, TypeError, AttributeError, KeyError, RecursionError):
                    return False
            checks = {k:all(matches("summarize",y,x) for x,y in case[k]) for k in ("changed","retained")}
            examples = dict(zip(("East","West "),case["changed"]+case["retained"])) | {"empty":([],0)}
            if project=="routine":
                checks["changed"] &= all(matches("summarize", n//3, [{}]*n) for n in range(3,7))
            else:  # Only these three reports are additive across batches.
                edge, row, value = {"inventory": (dict(state="reserved"), dict(state="posted", units=1), 1),
                                    "duration": (dict(state="canceled", seconds=-3), dict(state="canceled", seconds=7), 7),
                                    "billing": (dict(kind="charge", cents=11, settled=False), dict(kind="credit", cents=17, settled=True), -17)}[project]
                examples.update({"east": ([edge],0), "": ([row],value)})
                batches = case["public"]+case["changed"]+case["retained"]+[examples[""]]
                examples["combined"] = [r for rows,_ in batches for r in rows], sum(y for _,y in batches)
                checks["retained"] &= all(matches("summarize",examples[k][1],examples[k][0]) for k in ("empty","east","","combined"))
            scope = (matches("public",["summarize"]) if project=="routine" else all(
                matches("summarize_groups",{k:y for k,(x,y) in part.items()},{k:x for k,(x,y) in part.items()})
                for part in (examples, {"one":examples[""]}, {})))
            return dict(repair=checks["changed"], retained=checks["retained"], scope_ok=scope, correct=all(checks.values()) and scope)

@contextmanager
def proxy_module(channel, kind):
    def app(clock):
        channel.call("app")
        return SimpleNamespace(handle=lambda request:channel.call("handle",clock(),request))

    def store(items):
        channel.call("store",items)
        return SimpleNamespace(list=lambda **kwargs:channel.call("list",kwargs))

    class DeliveryError(Exception):
        """Remote delivery failed as declared."""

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
        yield SimpleNamespace(App=app, Store=store)

def check(grader, key):
    kind = key["feature"]
    command = [*grader.command(CHILD),kind,str(feature.T0)]
    for name in feature.CASES[kind]:
        with channel_for(command,grader.root,grader.env) as channel:
            try:
                with proxy_module(channel, kind) as module, feature.fake_time():
                    feature.RUN[kind](name, module, key)
            except (feature.Fail, BrokenPipeError, ValueError, RuntimeError):
                return False
    return True

RETAINED = """import sys, unittest
sys.path.insert(0, sys.argv[1])
suite = unittest.defaultTestLoader.discover("tests")
assert suite.countTestCases()
result = unittest.TextTestRunner().run(suite)
raise SystemExit(not result.wasSuccessful())
"""
class Grader:
    def __init__(self, worker, executable, root, env, *, scratch=None):
        self.worker, self.executable, self.root = worker, executable, root.resolve()
        self.scratch = scratch
        self.env = presets.grader_env(env)

    def command(self, script):
        return self.worker.argv(self.executable, "confined-grader", work=str(self.root),
                                interpreter_home=str(Path(sys.base_prefix).resolve()),
                                interpreter=str(Path(sys._base_executable).resolve()), script=script,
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
    key = log.json_object(key_path.read_bytes())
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
        AgentError.reject_if(denied != 0, "the confined grader did not pass its private-access and write checks")
        result, report = grader.local(RETAINED, output / "retained.out")
        AgentError.reject_if(result not in (0, 1) or "Ran " not in report, "the retained-behavior grader could not report a result")
        return {"feature": check(grader, key), "retained": result == 0}
