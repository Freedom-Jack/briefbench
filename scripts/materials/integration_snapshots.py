"""Integration-state/3. Retain the public v2 contract and add snapshot collisions."""
import hashlib
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve()
PUBLIC = HERE.with_name("integration_public.py")
v2 = runpy.run_path(str(PUBLIC))
base = v2["base"]

# One interaction and two controls isolate the two faults. Preserve the old
# equal-sequence, zero, validation, CLI, input-integrity and recovery checks.
legacy = {"id": "merged", "tokens": 8}
update = {"execution_id": "merged", "sequence": 1}
unknown = {"executions": 1, "known_tokens": 0, "unknown_executions": 1}
EXTRA = [
    ([legacy, update | {"usage": None}], unknown),
    ([legacy, {"id": "merged", "sequence": 1, "tokens": None}], unknown),
    ([legacy, update | {"usage": dict(input=4, output=1, cache_read=0, cache_write=0)}],
     dict(executions=1, known_tokens=5, unknown_executions=0)),
]


def prepare(*args):
    result = v2["prepare"](*args)
    shutil.copyfile(PUBLIC, result[1] / PUBLIC.name)
    return result


def dependencies(script):
    return v2["dependencies"](script) | {
        "../" + PUBLIC.name: hashlib.sha256(script.with_name(PUBLIC.name).read_bytes()).hexdigest()
    }


base.fixture["accounting_checks"].extend(EXTRA)
base.EXTRA_REPORT_SECONDS += v2["REPORT_SECONDS"] * len(EXTRA)
base.BANK.update(prepare=prepare, dependencies=dependencies)
base.__file__, base.SET = str(HERE), "integration-state/3"
make = base.make

if __name__ == "__main__":
    try:
        raise SystemExit(base.main())
    except subprocess.TimeoutExpired:
        print("Journal check timed out before returning a result.", file=sys.stderr)
        raise SystemExit(2) from None
