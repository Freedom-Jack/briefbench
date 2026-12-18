"""The data dir and the append-only JSONL log. Vendor-neutral."""
from __future__ import annotations

import json
import os
import stat
import time
import uuid
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

from . import __version__
from .errors import ConfigError, invalid_if
from .redact import scrub

SCHEMA = 1
LOG_NAME = "log.jsonl"

def linked(path):
    """Also reject junctions on Windows, including Python before Path.is_junction."""
    try:
        info = path.lstat()
        return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except FileNotFoundError:
        return False

def _win_handle(path, access, creation, stack=None):
    import ctypes as c
    # Open the reparse point itself. Omit FILE_SHARE_DELETE to pin the name.
    kernel = c.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.restype = c.c_void_p
    flags = 0x00200000 | (0x02000000 if stack is not None else 0)
    handle = c.c_void_p(kernel.CreateFileW(str(path), access, 3, None, creation, flags, None))
    if handle.value == c.c_void_p(-1).value:
        raise c.WinError(c.get_last_error())
    try:
        attributes = (c.c_uint32 * 2)()
        if not kernel.GetFileInformationByHandleEx(handle, 9, attributes, c.sizeof(attributes)):
            raise c.WinError(c.get_last_error())
        if attributes[0] & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError("Refusing a symbolic link or reparse point")
        if stack is not None:
            if not attributes[0] & stat.FILE_ATTRIBUTE_DIRECTORY:
                raise NotADirectoryError(path)
            stack.callback(kernel.CloseHandle, handle)
            return path
        import msvcrt
        return msvcrt.open_osfhandle(handle.value, os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(handle)
        raise

def private_fd(path, flags):
    if os.name != "nt":
        return os.open(path, flags | os.O_NOFOLLOW, 0o600)
    # FILE_APPEND_DATA (without FILE_WRITE_DATA) makes concurrent writes append atomically.
    return _win_handle(path, 0x80000004 if flags & os.O_APPEND else 0xc0000000, 4)

def pin(stack, path):
    if os.name == "nt":
        return _win_handle(path, 0x81, 3, stack)  # FILE_LIST_DIRECTORY makes the no-delete share effective.
    directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    stack.callback(os.close, directory)
    return directory

def open_at(directory, name, *, create=False):
    if Path(name).name != name or name in (".", "..") or ":" in name:
        raise OSError("Expected a single file name")
    if os.name == "nt":
        return _win_handle(directory / name, 0x40000000 if create else 0x80000000, 1 if create else 3)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL if create else os.O_RDONLY | os.O_NONBLOCK
    return os.open(name, flags | os.O_NOFOLLOW, 0o600, dir_fd=directory)

def file_in(path, mode):
    """Pin the parent during open. Writes create one new file and never replace an existing one."""
    with ExitStack() as stack:
        directory = pin(stack, path.parent)
        return os.fdopen(open_at(directory, path.name, create=mode.startswith("w")), mode)

def keep(path, content, create):
    """Preserve immutable private study files. A report only verifies existing bytes."""
    if linked(path.parent) or linked(path) or any(os.path.lexists(p/".git") for p in path.resolve().parents):
        return False
    if create and not path.exists():
        with file_in(path, "wb") as stream:
            stream.write(content)
    return path.is_file() and path.read_bytes() == content

@contextmanager
def exclusive(path, *, wait=True):
    """A process-owned lock. Close releases it even on failure or abrupt exit."""
    fd = private_fd(path, os.O_CREAT | os.O_RDWR)
    try:
        if os.name == "nt":
            import msvcrt
            while True:
                try:
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    break
                except PermissionError as exc:
                    if not wait:
                        raise BlockingIOError("Lock held") from exc
                    time.sleep(0.025)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        try:
            yield
        finally:
            if os.name == "nt":
                os.lseek(fd, 0, 0)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    finally:
        os.close(fd)

def data_dir(environ: Mapping[str, str]) -> Path:
    home = (environ.get("BRIEFBENCH_HOME") or "").strip()
    if home:
        return Path(os.path.abspath(os.path.expanduser(home)))
    return Path(environ.get("HOME") or Path.home()) / ".briefbench"

def protect(path):
    """On Windows, restrict a new private root before writing any files.
    Children inherit access for the owner, system and administrators."""
    if os.name == "nt":
        import ctypes as c
        adv = c.WinDLL("advapi32", use_last_error=True)
        descriptor = c.c_void_p()
        if not adv.ConvertStringSecurityDescriptorToSecurityDescriptorW(
                "D:P(A;OICI;FA;;;OW)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)", 1, c.byref(descriptor), None):
            raise c.WinError(c.get_last_error())
        try:
            if not adv.SetFileSecurityW(str(path), 0x80000004, descriptor):
                raise c.WinError(c.get_last_error())
        finally:
            c.windll.kernel32.LocalFree(descriptor)
    return path

def prepare(environ: Mapping[str, str]) -> Path:
    """Create the data dir (mode 0700) and check the log is writable, before any question or call. A log
    that others can read, such as one restored with cp, is made private; an existing folder keeps its mode."""
    directory = data_dir(environ)
    try:
        if not directory.exists():
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            if not linked(directory):
                protect(directory)
    except OSError as e:
        raise ConfigError(f"can't create the data folder {directory} ({e.strerror or e}). Set BRIEFBENCH_HOME "
                          "to a writable folder.") from None
    path = directory / LOG_NAME
    if linked(path) or linked(directory):
        raise ConfigError(f"{path} is a symbolic link, which briefbench does not follow. Replace it with the "
                          "file itself, or set BRIEFBENCH_HOME to the folder that holds the file.")
    if not os.access(directory, os.W_OK | os.X_OK) or (path.exists() and not os.access(path, os.R_OK | os.W_OK)):
        raise ConfigError(f"can't write to {path}. Set BRIEFBENCH_HOME to a writable folder.")
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0
    if os.name == "nt" and path.exists():
        try:
            with file_in(path, "rb"):
                protect(path)
        except OSError as error:
            raise ConfigError("Cannot protect the existing local log.") from error
    if os.name != "nt" and mode & 0o077:
        try:
            path.chmod(mode & 0o700)
        except OSError as e:
            raise ConfigError(f"other users can read {path}, and its mode can't be changed ({e.strerror or e}). "
                              "Run chmod 600 on it, or set BRIEFBENCH_HOME to a folder of your own.") from None
    return path

def display_path(path: Path, environ: Mapping[str, str]) -> str:
    home = environ.get("HOME")
    if home and str(path).startswith(home.rstrip("/") + "/"):
        return "~" + str(path)[len(home.rstrip("/")):]
    return str(path)

def new_id() -> str:
    return str(uuid.uuid4())

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

def header(kind: str) -> dict:
    """The fields every log line starts with (docs/data-formats.md)."""
    return {"schema": SCHEMA, "kind": kind, "id": new_id(), "ts": utc_now(), "briefbench_version": __version__}

def append(path: Path, entry: dict, secrets) -> None:
    """Append once without following links. Start a new line after an interrupted write."""
    line = scrub(json.dumps(entry, ensure_ascii=True, separators=(",", ":")), secrets) + "\n"
    data = line.encode("ascii")
    fd = private_fd(path, os.O_RDWR | os.O_CREAT | os.O_APPEND)
    try:
        end = os.lseek(fd, 0, os.SEEK_END)
        if os.name == "nt" and not end:
            protect(path)
        if end:
            os.lseek(fd, end - 1, os.SEEK_SET)                  # O_APPEND still writes at the end
            if os.read(fd, 1) != b"\n":
                data = b"\n" + data
        while data:
            data = data[os.write(fd, data):]
        if entry.get("kind", "").startswith(("workflow-turn", "interactive-", "screen-")):
            os.fsync(fd)
    finally:
        os.close(fd)

def unique_fields(pairs):
    invalid_if(len(value := dict(pairs)) != len(pairs), "Repeated field")
    return value

def json_object(raw):
    value = json.loads(raw, object_pairs_hook=unique_fields)
    invalid_if(not isinstance(value,dict), "Expected a JSON object")
    return value

def read_entries(path: Path, *, strict=False) -> list[dict]:
    """Skip crash fragments for inspection. Require intact lines for a resumable pool."""
    entries = []
    chunks = Path(path).read_bytes().split(b"\n")
    for raw in chunks:
        if raw.strip():
            try:
                entries.append(json_object(raw))
            except (UnicodeError, json.JSONDecodeError):
                continue
            except (ValueError, RecursionError):
                raise ConfigError("Ambiguous ledger entry. Inspect the original records before continuing.") from None
    ConfigError.reject_if(strict and len(entries) != len(chunks) - (chunks[-1] == b""), "Incomplete pool record. Preserve the ledger for review.")
    return entries

TOKEN_FIELDS = ("input", "cache_write", "cache_read", "output")

def metered(call):
    tokens, usage = call.get("tokens"), call.get("usage")
    return type(tokens) is int and tokens > 0 and (usage is None or isinstance(usage,dict)
            and usage.keys() <= set(TOKEN_FIELDS) and all(type(v) is int and v>=0 for v in usage.values())
            and sum(usage.values()) == tokens)

def workflow_calls(entries: list[dict]) -> list[dict]:
    """A workflow start reserves one call. Only its unique completion may supply usage."""
    starts, receipts, seen = {}, {}, set()
    for record in entries:
        kind = record.get("kind")
        if kind not in ("workflow-turn-start","workflow-turn-finish"):
            continue
        key = record.get("id")
        ConfigError.reject_if(not isinstance(key,str) or not key or key in seen, "Missing or duplicate turn record ID.")
        seen.add(key)
        if kind == "workflow-turn-start":
            starts[key] = record
            continue
        ref = record.get("start")
        ConfigError.reject_if(not isinstance(ref,str) or not ref, "Missing turn reference.")
        start = starts.setdefault(ref, None)  # A lost or late reservation leaves one unmetered turn.
        valid = start and ref not in receipts and metered(record) and all(
            record.get(k) == start.get(k) for k in ("experiment", "pair", "side", "phase", "task", "role", "attempt"))
        receipts[ref] = record if valid else {}
    return [receipts.get(identifier, {}) for identifier in starts]
