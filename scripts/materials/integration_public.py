"""Integration-state/2: explicit public contracts and behavioral grading.

Reuses the authored v1 fixtures and generation/mutation machinery, preserving v1.
The saved checker carries hashed copies of its runtime dependencies. New public
fixture publication remains subject to human review; no model calls occur here.
"""
from __future__ import annotations

import copy
from contextlib import contextmanager
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve()
DEPENDENCY = HERE.with_name("_integration_base.py")
if not DEPENDENCY.exists():
    DEPENDENCY = HERE.with_name("integration_state.py")
BASE_FILES = {"_integration_base.py": DEPENDENCY, "_integration_base.json": DEPENDENCY.with_suffix(".json")}
CHECKER_DEPENDENCIES = ("bank.py", *BASE_FILES)
spec = importlib.util.spec_from_file_location("integration_frozen_base", DEPENDENCY)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.SET = "integration-state/2"
base.CONTRACT = base.CONTRACT.replace(
    "Legacy rows use id and tokens.",
    "Only the named service/command interfaces constrain reporting; internal helper\n"
    "names, signatures and decoding boundaries may change. If execution_id exists\n"
    "it takes precedence over id, including an invalid value.\nLegacy rows use id and tokens.").replace(
    "submitted -> done; uncertain or unrecognized status -> hold; user_edited or\n"
    "prepared -> review; otherwise pending -> wait before due, run at or after due.",
    "Apply this priority order: submitted -> done; uncertain or unrecognized status\n"
    "-> hold; otherwise the Boolean record flag user_edited exactly true or status\n"
    "prepared -> review; otherwise pending -> wait before due, run at or after due.\n"
    "user_edited is a flag, not a status. Only pending, prepared, submitted and\n"
    "uncertain are recognized canonical states.").replace(
    "user_edited false/absent,", "user_edited Boolean false/absent (not 0, null or an empty value),")
base.STATE = base.STATE.replace('record.get("user_edited") or', 'record.get("user_edited") is True or').replace(
    'not record.get("user_edited")', 'record.get("user_edited", False) is False')
base.STATE = base.STATE.replace('value = record.get("status", record.get("state", "pending"))',
                               'if "status" in record:\n        return record["status"]\n'
                               '    value = record.get("state", "pending")')

@contextmanager
def snapshot(path):
    # A second name pins the old inode without blocking replace on Windows.
    saved = path.with_suffix(".snapshot")
    saved.hardlink_to(path)
    try:
        yield saved
    finally:
        saved.unlink()

def probe(key, root):
    """Public behavior only: no assumptions about reporting's internal modules."""
    sys.path.insert(0, str(root))
    from worklog import service

    def integrity():
        for name, value in key["fixtures"].items():
            assert (root / name).read_bytes() == value.encode(), f"input changed: {name}"

    def report(rows, expected=None, invalid=False):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.json"
            path.write_text(json.dumps(rows))
            before = path.read_bytes()
            if invalid:
                try:
                    service.report(path)
                except ValueError:
                    pass
                else:
                    raise AssertionError("invalid identity/sequence accepted")
            else:
                assert service.report(path) == expected, "service reporting contract"
            assert path.read_bytes() == before, "report mutated its input"
            done = subprocess.run([sys.executable, "-B", "-m", "worklog", "report", str(path)],
                                  cwd=root, capture_output=True, text=True, timeout=5)
            assert (done.returncode != 0 if invalid else
                    done.returncode == 0 and json.loads(done.stdout) == expected), "command reporting contract"
            assert path.read_bytes() == before, "command mutated its input"
        integrity()

    integrity()
    if key["kind"] == "accounting":
        report(json.loads(key["fixtures"]["fixtures/history.json"]),
               {"executions": 4, "known_tokens": key["known"], "unknown_executions": 1})
        report([], {"executions": 0, "known_tokens": 0, "unknown_executions": 0})
        for usage in (None, {}, {"input": 2}, dict(input=True, cache_read=0, cache_write=0, output=0),
                      dict(input=-1, cache_read=0, cache_write=0, output=0)):
            report([{"execution_id": "x", "usage": usage, "tokens": 999}],
                   {"executions": 1, "known_tokens": 0, "unknown_executions": 1})
        for tokens in (True, -1, None):
            report([{"id": "legacy", "tokens": tokens}],
                   {"executions": 1, "known_tokens": 0, "unknown_executions": 1})
        for row in ({}, {"id": ""}, {"execution_id": "", "id": "fallback"},
                    {"id": "x", "sequence": -1}, {"id": "x", "sequence": True}):
            report([row], invalid=True)
        report([{"id": "x", "sequence": 2, "tokens": 8},
                {"id": "x", "sequence": 1, "tokens": 900},
                {"id": "x", "sequence": 2, "tokens": 3}],
               {"executions": 1, "known_tokens": 3, "unknown_executions": 0})
        report([{"execution_id": "other", "status": "failed",
                 "usage": dict(input=17, cache_write=4, cache_read=39, output=6)},
                {"id": "another", "tokens": 12},
                {"id": "zero", "usage": dict(input=0, cache_write=0, cache_read=0, output=0)}],
               {"executions": 3, "known_tokens": 78, "unknown_executions": 0})
    else:
        from worklog import state
        record = json.loads(key["fixtures"]["fixtures/job.json"])
        before = copy.deepcopy(record)
        for status, edited, expected in (("submitted", True, "done"), ("uncertain", True, "hold"),
                                         ("alien", True, "hold"), ("prepared", False, "review"),
                                         ("pending", True, "review")):
            given = dict(record, status=status, user_edited=edited)
            original = copy.deepcopy(given)
            assert state.plan(given, 100) == expected
            assert given == original, "plan mutated its input"
        assert state.plan({"due": 101}, 100) == "wait"
        assert state.plan({"due": 100}, 100) == "run"
        for legacy, expected in (("new", "run"), ("saved", "review"), ("sent", "done"), ("unknown", "hold")):
            assert state.plan({"state": legacy}, 100) == expected
        assert state.plan({"state": "sent", "status": "uncertain"}, 100) == "hold"
        assert state.plan({"state": "sent", "status": "saved"}, 100) == "hold"
        prepared = state.transition(record, "prepared")
        assert record == before and prepared == dict(record, status="prepared")
        prepared["payload"]["items"].append("changed")
        assert record == before, "transition returned a shallow copy"
        prepared = state.transition(record, "prepared")
        assert state.transition(prepared, "prepared") == prepared
        for invalid in (prepared, dict(prepared, approved=1), dict(prepared, status="uncertain", approved=True),
                        *(dict(prepared, approved=True, user_edited=v) for v in (True, 0, None, ""))):
            try:
                state.transition(invalid, "submit_started")
            except ValueError:
                pass
            else:
                raise AssertionError("invalid approval/edit flag accepted")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "job.json"
            path.write_text(json.dumps(dict(record, status="prepared", approved=True, user_edited=False)))
            original = path.read_bytes()
            with snapshot(path) as old_reader:
                started = service.update(path, "submit_started")
                assert old_reader.read_bytes() == original, "update changed an existing reader; replacement was not atomic"
            assert started["status"] == "uncertain" and started["payload"] == record["payload"]
            assert json.loads(path.read_text()) == started
            persisted = path.read_bytes()
            assert service.preview(path, 100) == "hold" and path.read_bytes() == persisted
            try:
                service.update(path, "submit_started")
            except ValueError:
                pass
            else:
                raise AssertionError("uncertain submission retried")
            assert path.read_bytes() == persisted, "invalid transition changed persistent bytes"
            confirmed = service.update(path, "submit_confirmed")
            assert service.update(path, "submit_confirmed") == confirmed
            assert service.preview(path, 100) == "done"
            assert confirmed == dict(started, status="submitted"), "metadata lost"
        assert record == before
    integrity()


_prepare = base.BANK["prepare"]


def prepare(source, out, keys, *counts):
    # The shared builder already copies bank.py. Freeze the base once, before any task is listed.
    out, keys, script, digest = _prepare(source, out, keys, *counts)
    for name, path in BASE_FILES.items():
        shutil.copyfile(path, keys / name)
    return out, keys, script, digest


def dependencies(script):
    return {"../" + name: hashlib.sha256(script.with_name(name).read_bytes()).hexdigest()
            for name in CHECKER_DEPENDENCIES}


base.BANK.update(prepare=prepare, dependencies=dependencies)
base.probe = probe
base.__file__, base.__doc__ = str(HERE), __doc__
make = base.make

if __name__ == "__main__":
    raise SystemExit(base.main())
