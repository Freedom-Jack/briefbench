"""Observe a file handoff while the worker is active, independently of its final files."""
from contextlib import ExitStack, contextmanager
import hashlib
import os
from pathlib import Path
from . import feedback

from .log import pin, open_at
from .errors import ConfigError

def fingerprint():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

def digest_at(directory, name):
    content = feedback.read_at(directory, name, 65536)
    return hashlib.sha256(content).hexdigest() if content is not None else None

@contextmanager
def observe(workspaces, contract):
    records = {}
    if not contract:
        yield None, records
        return
    with ExitStack() as stack:
        watchers = {}
        for side, workspace in workspaces.items():
            directory = pin(stack, workspace)
            initial = digest_at(directory, contract["before"])
            if initial is None or any(os.path.lexists(workspace / contract[k]) for k in ("submission", "receipt")):
                raise ConfigError("The starter must have the observed file and a fresh handoff destination.")
            watchers[side] = directory, initial

        def poll():
            for side, (directory, initial) in watchers.items():
                if side in records:
                    continue
                submitted = digest_at(directory, contract["submission"])
                if submitted is None:
                    continue
                record = {"sha256": submitted, "before_change": digest_at(directory, contract["before"]) == initial}
                try:
                    fd = open_at(directory, contract["receipt"], create=True)
                except (FileExistsError, PermissionError):
                    record["acknowledged"] = False
                else:
                    os.close(fd)
                    record["acknowledged"] = True
                records[side] = record
        yield poll, records
