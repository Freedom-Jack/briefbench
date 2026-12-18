"""Public-contract grading accepts independent designs and rejects observable defects."""
import hashlib
import importlib.util
import json
from pathlib import Path
import runpy
import shlex
import subprocess
import sys

import pytest

from briefbench import tasks
from briefbench.errors import UsageError

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("integration_public_materials", ROOT / "scripts/materials/integration_public.py")
public = importlib.util.module_from_spec(spec)
spec.loader.exec_module(public)


@pytest.fixture
def packet(tmp_path):
    return [tasks.load(p) for p in public.make(104729, 1, 1, tmp_path / "repos", tmp_path / "keys")]


def repair(task):
    root = Path(task["repo"])
    for name, text in public.base.files(task["stratum"], reference=True).items():
        (root / name).write_text(text)
    return root, Path(task["file"]).with_name("key.json")


def test_generated_checker_is_self_contained_and_dependency_tampering_is_refused(packet):
    for task in packet:
        assert task["set"] == "integration-state/2"
        # Run the saved command from the starter, where checkout imports cannot hide missing files.
        command = shlex.split(task["check"])
        assert subprocess.run(command, cwd=task["repo"], capture_output=True).returncode != 0
        repair(task)
        assert subprocess.run(command, cwd=task["repo"], capture_output=True).returncode == 0
    listed = Path(packet[0]["file"]).parent.parent / "tasks.txt"
    expected = {"_integration_base.py": "integration_state.py", "_integration_base.json": "integration_state.json",
                "bank.py": "bank.py"}
    assert tasks.freeze(listed)["checker_dependencies_sha256"] == {
        "../" + name: hashlib.sha256((ROOT / "scripts/materials" / source).read_bytes()).hexdigest()
        for name, source in expected.items()}
    for name in expected:
        dependency = listed.with_name(name)
        original = dependency.read_bytes()
        dependency.write_bytes(original + b"\n")
        with pytest.raises(UsageError, match="checker dependency"):
            tasks.load(Path(packet[0]["file"]))
        dependency.write_bytes(original)


# Different module boundaries and a different snapshot-selection algorithm. The
# public service is valid even when the old internal reporting modules disappear.
ALTERNATIVE = '''import json
from pathlib import Path

def report(path):
    by_id = {}
    for order, row in enumerate(json.loads(Path(path).read_text())):
        ident = row['execution_id'] if 'execution_id' in row else row.get('id')
        seq = row.get('sequence', 0)
        if not isinstance(ident, str) or not ident or type(seq) is not int or seq < 0:
            raise ValueError('bad identity or sequence')
        if 'usage' in row:
            usage = row['usage']
            values = [usage.get(k) for k in ['output', 'cache_read', 'input', 'cache_write']] if isinstance(usage, dict) else []
        else:
            values = [row.get('tokens')]
        valid = len(values) == (4 if 'usage' in row else 1) and all(type(x) is int and x >= 0 for x in values)
        amount = sum(values) if valid else None
        rank = (seq, order)
        if ident not in by_id or rank > by_id[ident][0]:
            by_id[ident] = (rank, amount)
    amounts = [v[1] for v in by_id.values()]
    return dict(executions=len(amounts), known_tokens=sum(v for v in amounts if v is not None),
                unknown_executions=amounts.count(None))
'''


def test_reporting_accepts_relocated_helpers_but_rejects_input_writes(packet):
    task = packet[0]
    root, key = repair(task)
    (root / "worklog/service.py").write_text(ALTERNATIVE)
    (root / "worklog/records.py").unlink()
    (root / "worklog/accounting.py").unlink()
    assert public.base.check(key, root) == 0
    # Correct returned values cannot excuse modifying the caller's source file.
    damaged = ALTERNATIVE.replace("    return dict(executions=", "    Path(path).write_text('[]')\n    return dict(executions=")
    (root / "worklog/service.py").write_text(damaged)
    assert public.base.check(key, root) != 0


def test_state_accepts_other_temporary_names_and_rejects_falsey_flags_and_in_place_writes(packet):
    task = packet[1]
    root, key = repair(task)
    service = public.base.SERVICE.replace('path.name + ".next"', 'path.name + ".replacement"')
    (root / "worklog/service.py").write_text(service)
    assert public.base.check(key, root) == 0
    state = public.base.STATE.replace('record.get("user_edited", False) is False', 'not record.get("user_edited")')
    (root / "worklog/state.py").write_text(state)
    assert public.base.check(key, root) != 0
    (root / "worklog/state.py").write_text(public.base.STATE)
    in_place = service.replace('temporary = path.with_name(path.name + ".replacement")', 'temporary = path')
    in_place = in_place.replace('    os.replace(temporary, path)\n', '')
    assert in_place != service
    (root / "worklog/service.py").write_text(in_place)
    assert public.base.check(key, root) != 0


def test_staged_and_review_workflows_grade_the_final_public_contract(packet, tmp_path):
    screen = runpy.run_path(str(ROOT / "scripts/staged_screen.py"))
    grader = runpy.run_path(str(ROOT / "scripts/staged_grader.py"))
    routine = {"set": "project-regressions/1", "stratum": "routine", "id": "routine"}
    selected, plans = screen["select"](packet, [routine])
    assert [case["set"] for case in selected] == ["integration-state/2", "integration-state/2", routine["set"]]
    assert "normalize(row)" in plans[packet[0]["id"]][0].request
    assert "raw history rows" in plans[packet[0]["id"]][1].request

    class LocalGrader:
        scratch = tmp_path

        def local(self, script, out, *args):
            # Mirror paired_feature.Grader's interpreter and 30 s envelope for the nested CLI checks.
            result = subprocess.run([public.base.PYTHON, "-I", "-B", "-c", script, str(self.root), *map(str, args)],
                                    cwd=self.root, capture_output=True, text=True, timeout=30)
            out.write_text(result.stdout)
            return result.returncode, result.stderr

    local = LocalGrader()
    for task in packet:
        local.root, key_path = repair(task)
        key = json.loads(key_path.read_text())
        out = tmp_path / "observed"
        for step in (1, 2, 3):
            assert grader["accounting"](local, step, key, out)
            assert grader["recovery"](local, step, key, out)
        service = local.root / "worklog/service.py"
        if task["stratum"] == "accounting":
            other_api = public.base.SERVICE[public.base.SERVICE.index("def preview"):]
            alternate = (ALTERNATIVE + "\nimport os\nfrom .state import plan, transition\n"
                         "def read(path): return json.loads(Path(path).read_text())\n" + other_api)
            service.write_text(alternate)
            (local.root / "worklog/records.py").unlink()
            (local.root / "worklog/accounting.py").unlink()
            assert grader["accounting"](local, 3, key, out)
            assert grader["recovery"](local, 3, key, out)
            service.write_text(alternate.replace("    return dict(executions=",
                                                 "    Path(path).write_text('[]')\n    return dict(executions="))
            assert not grader["accounting"](local, 3, key, out)
        else:
            alternate = public.base.SERVICE.replace('path.name + ".next"', 'path.name + ".replacement"')
            service.write_text(alternate)
            assert grader["recovery"](local, 3, key, out)
            service.write_text(alternate.replace('temporary = path.with_name(path.name + ".replacement")', 'temporary = path')
                               .replace('    os.replace(temporary, path)\n', ''))
            assert not grader["recovery"](local, 3, key, out)
            service.write_text(alternate)
            (local.root / "worklog/state.py").write_text(public.base.STATE.replace(
                'record.get("user_edited", False) is False', 'not record.get("user_edited")'))
            assert not grader["recovery"](local, 2, key, out)
