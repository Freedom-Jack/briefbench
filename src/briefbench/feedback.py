"""Deliver one independent numeric receipt during a confined worker turn."""
from contextlib import ExitStack, contextmanager, suppress
import hashlib
import json
import os
from pathlib import Path
import re
import stat

from .log import open_at, pin
from .errors import ConfigError, UsageError

SUBMISSION = "validation-request.json"
RECEIPT = "validation-response.json"
FINAL = "appendix.json"
MAX_BYTES = 8192

def fingerprint():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

def report(payload, expected):
    try:
        value = json.loads(payload)
    except (ValueError, TypeError):
        return None
    if not isinstance(value, dict) or value.keys() != expected.keys():
        return None
    for key, fields in value.items():
        if (not isinstance(fields, dict) or fields.keys() != expected[key].keys()
                or any(type(number) is not int for number in fields.values())):
            return None
    return value

def contract(path):
    try:
        data = json.loads(path.read_bytes())
        expected, fields, prompt = data["expected"], data["fields"], data["prompt_sha256"]
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise UsageError("Invalid private feedback contract.") from error
    if (set(data) != {"expected", "fields", "prompt_sha256"} or not isinstance(prompt, str)
            or not re.fullmatch(r"[a-f0-9]{64}", prompt) or not isinstance(fields, list) or not fields
            or any(not isinstance(field, str) for field in fields) or len(set(fields)) != len(fields)
            or not isinstance(expected, dict) or not expected or report(json.dumps(expected), expected) is None
            or any(not set(fields) <= row.keys() for row in expected.values())):
        raise UsageError("Invalid private feedback contract.")
    return data

def read_at(directory, name, limit=MAX_BYTES):
    try:
        fd = open_at(directory, name)
    except OSError:
        return None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            return None
        content = stream.read(limit + 1)
        return content if len(content) <= limit else None

def publish(directory, result, name=RECEIPT):
    """Link a complete receipt without following or replacing a worker-created file."""
    raw = (json.dumps(result, sort_keys=True) + "\n").encode()
    temporary = ".receipt-" + os.urandom(8).hex()
    try:
        fd = open_at(directory, temporary, create=True)
    except OSError:
        return False
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
        if os.name == "nt":
            os.rename(directory / temporary, directory / name)  # no replacement on Windows
        else:
            os.link(temporary, name, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
        return hashlib.sha256(raw).hexdigest()
    except OSError:
        return False
    finally:
        with suppress(OSError):
            if os.name == "nt":
                (directory / temporary).unlink()
            else:
                os.unlink(temporary, dir_fd=directory)

@contextmanager
def observe(workspaces, data):
    """Keep only observed request identities, comparison bits and delivery/revision evidence."""
    states, pending, last = {}, {}, {}
    with ExitStack() as stack:
        watchers = {}
        for side, workspace in workspaces.items():
            if any(os.path.lexists(workspace / name) for name in (SUBMISSION, RECEIPT)):
                raise ConfigError("Feedback requires a fresh request and receipt path.")
            directory = pin(stack, workspace)
            watchers[side] = directory
            states[side] = {"observed_requests": 0, "delivered": False, "revised_report": None}

        def poll(active):
            for side, directory in watchers.items():
                payload = read_at(directory, SUBMISSION)
                if payload is None:
                    continue
                digest = hashlib.sha256(payload).hexdigest()
                if last.get(side) == digest:
                    continue
                last[side] = digest
                state = states[side]
                state["observed_requests"] += 1
                if state["observed_requests"] != 1:
                    continue
                candidate = report(payload, data["expected"])
                result = {"status": "invalid_schema"}
                if candidate is not None:
                    result = {"status": "checked", "matches": {key: {field: row[field] == data["expected"][key][field]
                                for field in data["fields"]} for key, row in candidate.items()}}
                    pending[side] = candidate
                state.update(submission_sha256=digest, response=result)
                state["delivered"] = side in active and bool(publish(directory, result))

        yield poll, states
        poll(set())
        for side, candidate in pending.items():
            final = report(read_at(watchers[side], FINAL), data["expected"])
            if final is not None:
                states[side]["revised_report"] = final != candidate
