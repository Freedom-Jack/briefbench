import json
from pathlib import Path
import runpy
import shlex
import subprocess

import pytest

from briefbench import tasks
from briefbench.errors import UsageError


MATERIALS = Path(__file__).resolve().parents[1] / "scripts/materials"


def test_combined_journals_require_both_repairs_and_freeze_their_keys(tmp_path):
    combined = runpy.run_path(str(MATERIALS / "combined_journals.py"))
    public = runpy.run_path(str(MATERIALS / "integration_public.py"))["base"]
    keys = tmp_path / "keys"
    combined["make"](1126001, tmp_path / "repos", keys)
    file = keys / "combined/task.json"
    task = tasks.load(file)
    work = Path(task["repo"])
    assert set(task["checker_dependencies_sha256"]) == {
        "../integration_public.py", "../_integration_base.py", "../_integration_base.json",
        "../bank.py", "accounting.json", "resume.json"}

    def grade(expected):
        done = subprocess.run(shlex.split(task["check"]), cwd=work, capture_output=True, check=False, text=True)
        assert json.loads(done.stdout) == expected
        assert done.returncode == int(not all(expected.values()))

    assert task["strict_check_metrics"] and task["check_metrics"] == ["accounting", "resume"]
    grade({"accounting": False, "resume": False})
    for kind, part in combined["PARTS"].items():
        for name, text in public.files(kind, reference=True).items():
            (work / part / name).write_text(text)
        grade({"accounting": True, "resume": kind == "resume"})

    (work / "recovery-journal/fixtures/job.json").write_text("{}\n")
    grade({"accounting": True, "resume": False})
    for name in task["checker_dependencies_sha256"]:
        dependency = file.parent / name
        original = dependency.read_bytes()
        dependency.write_bytes(original + b"\n")
        with pytest.raises(UsageError, match="checker dependency"):
            tasks.load(file)
        dependency.write_bytes(original)
