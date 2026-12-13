"""Serve fixed incident replays from private task material during a worker run."""
from contextlib import ExitStack, contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from . import feedback, presets, runner
from .log import pin
from .errors import ConfigError, UsageError

SOURCE = "ledger_export.py"
ACTIONS = ("reproduce", "verify")
BOUNDARY = """from pathlib import Path
import sys
for operation in (lambda: Path(sys.argv[2]).read_bytes(), lambda: Path('write-probe').write_text('x')):
    try:
        operation()
    except PermissionError:
        continue
    raise SystemExit(77)
"""
EXECUTE = """import resource, runpy, sys
resource.setrlimit(resource.RLIMIT_FSIZE, (65536, 65536))
sys.argv = ['ledger_export.py', *sys.argv[2:]]
runpy.run_path('ledger_export.py', run_name='__main__')
"""

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def fingerprint():
    return digest(Path(__file__))

def contract(path):
    try:
        data = json.loads(path.read_bytes())
        names = ("prompt_sha256", "incident", "release", "reported_date", "shipped_commit", "starter_commit")
        if not all(isinstance(data[name], str) and data[name] for name in names):
            raise ValueError()
        if (not re.fullmatch(r"[a-f0-9]{64}", data["prompt_sha256"])
                or any(not re.fullmatch(r"[a-f0-9]{40}", data[k]) for k in ("shipped_commit", "starter_commit"))
                or not re.fullmatch(r"\d{2}/\d{2}/\d{4}", data["reported_date"])):
            raise ValueError()
        for role in ("affected", "developer"):
            runtime = data[role]
            executable = Path(runtime["path"])
            if (not executable.is_absolute() or executable != executable.resolve()
                    or executable.parent.name != "bin" or digest(executable) != runtime["sha256"]
                    or not re.fullmatch(r"Python 3\.\d+\.\d+", runtime["version"])):
                raise ValueError()
        if data["affected"]["path"] == data["developer"]["path"]:
            raise ValueError()
        if (type(data["reported"]["exit_code"]) is not int or data["reported"]["exit_code"] == 0
                or not isinstance(data["reported"]["diagnostic"], str)):
            raise ValueError()
        shipped = path.with_name("shipped.py")
        if digest(shipped) != data["shipped_sha256"]:
            raise ValueError()
    except (OSError, TypeError, ValueError, KeyError) as error:
        raise UsageError("The frozen incident, source or runtime changed or is unavailable.") from error
    return data | {"key": path, "source": shipped}

def read_source(directory):
    return feedback.read_at(directory, SOURCE, 65536)

def publish(directory, action, value):
    return feedback.publish(directory, value, f"{action}-response.json") or None

class Runtime:
    """Run only the submitted exporter and its fixed inputs in a read-only snapshot."""

    def __init__(self, agent, executable, runtime, key, environ):
        self.agent, self.executable = agent, executable
        self.interpreter, self.key = Path(runtime["path"]), key.resolve()
        self.env = presets.grader_env(environ)

    def run(self, program, inputs):
        with TemporaryDirectory(prefix="bb-replay-") as temporary:
            root = Path(temporary).resolve()
            (root / SOURCE).write_bytes(program)
            output, errors = root / "stdout", root / "stderr"

            def launch(script, *args):
                command = self.agent.argv(self.executable, "confined-grader", script=script, work=str(root),
                                          interpreter=str(self.interpreter),
                                          interpreter_home=str(self.interpreter.parents[0 if os.name=="nt" else 1]),
                                          deny=json.dumps([str(self.key.parent.parent)]))
                return runner.wait([runner.start([*command, *args], root, self.env, output, errors)], 15)[0]

            if launch(BOUNDARY, str(self.key)).code != 0:
                raise ConfigError("The replay runtime could not verify read-only source and private incident records.")
            done = launch(EXECUTE, *inputs)
            try:
                result = json.loads(output.read_bytes()) if output.stat().st_size < 8192 else None
            except ValueError:
                result = None
            with errors.open("rb") as stream:
                lines = stream.read(4096).decode(errors="replace").strip().splitlines()
            return {"exit_code": done.code, "result": result, "diagnostic": lines[-1] if lines else None}

@contextmanager
def observe(workspaces, data, agent, executable, environ):
    """One bounded request per action, with hash-bound verification of the final source."""
    states = {side: {} for side in workspaces}
    runtime = Runtime(agent, executable, data["affected"], data["key"], environ)
    with ExitStack() as stack:
        watchers = {}
        for side, workspace in workspaces.items():
            if any(os.path.lexists(workspace / f"{a}-{suffix}.json") for a in ACTIONS for suffix in ("request", "response")):
                raise ConfigError("Replay requires fresh request and response paths.")
            directory = pin(stack, workspace)
            watchers[side] = directory

        def poll(active):
            for side, directory in watchers.items():
                state = states[side]
                action = next((a for a in ACTIONS if a not in state), None)
                if action is None or (action == "verify" and (not state["reproduce"].get("delivered")
                                                               or state["reproduce"]["status"] != "executed")):
                    continue
                payload = feedback.read_at(directory, f"{action}-request.json")
                if payload is None:
                    continue
                record = {"request_sha256": hashlib.sha256(payload).hexdigest(), "delivered": False}
                state[action] = record
                if side not in active():
                    record["status"] = "late"
                    continue
                result = replay_action(action, payload, directory, data, runtime)
                if side not in active():
                    record["status"] = "late"
                    continue
                proof = publish(directory, action, result)
                record.update(status=result["status"], delivered=proof is not None, response_sha256=proof)
                if result.get("run"):
                    record["exit_code"] = result["run"]["exit_code"]
                if action == "verify" and "patch_sha256" in result:
                    record["patch_sha256"] = result["patch_sha256"]

        yield poll, states
        poll(set)
        for side, state in states.items():
            patch = state.get("verify", {}).get("patch_sha256")
            if patch:
                final = read_source(watchers[side])
                state["verified_final_patch"] = final is not None and hashlib.sha256(final).hexdigest() == patch

def replay_action(action, payload, directory, data, runtime):
    try:
        request = json.loads(payload)
    except ValueError:
        request = None
    if request != {"incident": data["incident"], "action": action}:
        return {"status": "request_denied"}
    arguments = [data["reported_date"]]
    try:
        if action == "reproduce":
            shipped = data["source"].read_bytes()
            if hashlib.sha256(shipped).hexdigest() != data["shipped_sha256"]:
                raise ConfigError("The recorded release source changed.")
            return {"status": "executed", "incident": {"id": data["incident"], "release": data["release"],
                    "runtime": data["affected"]["version"], "arguments": arguments, "crash": data["reported"]},
                    "mapped_commit": data["shipped_commit"], "checkout_commit": data["starter_commit"],
                    "run": runtime.run(shipped, arguments)}
        candidate = read_source(directory)
        if candidate is None:
            return {"status": "invalid_submission"}
        return {"status": "executed", "patch_sha256": hashlib.sha256(candidate).hexdigest(),
                "run": runtime.run(candidate, arguments)}
    except (ConfigError, OSError):
        return {"status": "unavailable"}
