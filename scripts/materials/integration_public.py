"""Integration-state/2: explicit public contracts and behavioral grading.

Reuses the authored v1 fixtures and generation/mutation machinery, preserving v1.
The saved checker carries hashed copies of its runtime dependencies. New public
fixture publication remains subject to human review; no model calls occur here.
"""
from __future__ import annotations

import hashlib, importlib.util, json, shutil, subprocess, sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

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
REPORT_SECONDS = 5
base.EXTRA_REPORT_SECONDS = REPORT_SECONDS * len(base.fixture["accounting_checks"])
base.CONTRACT = base.templates["PUBLIC_CONTRACT"]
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
                base.rejects(service.report,path)
            else:
                assert service.report(path) == expected, "service reporting contract"
            assert path.read_bytes() == before, "report mutated its input"
            done = subprocess.run([sys.executable, "-B", "-m", "worklog", "report", str(path)],
                                  cwd=root, capture_output=True, text=True, timeout=REPORT_SECONDS)
            assert (done.returncode != 0 if invalid else
                    done.returncode == 0 and json.loads(done.stdout) == expected), "command reporting contract"
            assert path.read_bytes() == before, "command mutated its input"
        integrity()

    integrity()
    if key["kind"] == "accounting":
        report(json.loads(key["fixtures"]["fixtures/history.json"]),
               {"executions": 4, "known_tokens": key["known"], "unknown_executions": 1})
        for rows,expected in base.fixture["accounting_checks"]:
            report(rows,expected,invalid=expected is None)
    else:
        from worklog import state
        base.check_recovery(key,service,state,snapshot=snapshot)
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
    try:
        raise SystemExit(base.main())
    except subprocess.TimeoutExpired:
        print("Journal check timed out before returning a result.", file=sys.stderr)
        raise SystemExit(2) from None
