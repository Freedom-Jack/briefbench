"""Observe a file handoff while the worker is active, independently of its final files."""
from contextlib import ExitStack, contextmanager
import hashlib
import os
from pathlib import Path
import stat

from .errors import ConfigError


def fingerprint():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def digest_at(directory, name):
    """Read a small regular file relative to the pinned workspace directory, without following links."""
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    except OSError:
        return None
    try:
        meta = os.fstat(fd)
        if not stat.S_ISREG(meta.st_mode) or meta.st_size > 65536:
            return None
        content = os.read(fd, 65537)
        return hashlib.sha256(content).hexdigest() if len(content) <= 65536 else None
    finally:
        os.close(fd)


@contextmanager
def observe(workspaces, contract):
    records = {}
    if not contract:
        yield None, records
        return
    with ExitStack() as stack:
        watchers = {}
        for side, workspace in workspaces.items():
            directory = os.open(workspace, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            stack.callback(os.close, directory)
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
                    fd = os.open(contract["receipt"], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                 0o600, dir_fd=directory)
                except FileExistsError:
                    record["acknowledged"] = False
                else:
                    os.close(fd)
                    record["acknowledged"] = True
                records[side] = record
        yield poll, records
