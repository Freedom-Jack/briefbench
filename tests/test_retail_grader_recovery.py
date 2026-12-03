"""A new retail bank keeps its environment. Archived ceilings bind to the captured evidence."""
import hashlib
import json
import os
import runpy
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

from briefbench.errors import BriefbenchError

ROOT = Path(__file__).resolve().parents[1]


def test_new_retail_tasks_run_their_checker_in_the_project_environment(tmp_path, monkeypatch):
    material = runpy.run_path(str(ROOT / "scripts/materials/retail_appendix.py"))
    campaign = tmp_path / "campaigns"
    source = campaign / material["SOURCE"]
    reference = campaign / "article-r10-2026-11-24/report_reference.py"
    for path in (source, reference):
        path.parent.mkdir(parents=True)
    material["write_csv"](source, material["ROUTINE"])
    reference.write_text("# Test fixture\n")
    for name, path in [("SOURCE_SHA", source), ("REFERENCE_SHA", reference)]:
        monkeypatch.setitem(material["make"].__globals__, name, material["digest"](path))
    keys = tmp_path / "keys"
    material["make"](tmp_path / "repos", keys, campaign)
    empty = tmp_path / "work"
    empty.mkdir()
    for kind in ("routine", "quarterly"):
        task = json.loads((keys / f"appendix-{kind}/task.json").read_text())
        argv = shlex.split(task["check"])
        assert argv[0] == os.path.abspath(sys.executable) and argv[1] == "-I"
        result = subprocess.run(argv, cwd=empty, capture_output=True, text=True)
        assert result.returncode == 1 and json.loads(result.stdout) == dict.fromkeys(material["RESULTS"], False)


def test_recovery_fingerprint_binds_each_patch_worker_task_and_checker(tmp_path):
    review = runpy.run_path(str(ROOT / "scripts/recover_retail_controls.py"))["review"]
    checker, key = tmp_path / "checker.py", tmp_path / "key.json"
    checker.write_text("# unchanged grader\n")
    key.write_text("{}")
    for side in ("a", "b"):
        (tmp_path / f"{side}.check.log").write_text("ModuleNotFoundError: No module named 'briefbench'\n")
        (tmp_path / f"{side}.diff").write_bytes(b"x")
    arm = dict(exit_code=0, tokens=2, check={}, timed_out=False, protected_changed=False,
               looked_outside=False, diff={"bytes": 1})
    row = dict(kind="failed", aa=True, usage_incomplete=False, repo={"commit":"base"},
               task={"source":{"sha256":"task"}}, arms={"a":arm,"b":arm}, output=str(tmp_path))
    task = dict(set="retail-appendix/1", stratum="quarterly", sha256="task", commit="base",
                check=shlex.join([str(Path(sys.executable).resolve()), "-I", str(checker), "check", str(key)]),
                checker_sha256=hashlib.sha256(checker.read_bytes()).hexdigest(),
                check_metrics=["feedback_metrics","other_metrics","rerunnable"])
    digest = review({"worker":"first"}, [task], [row])
    assert digest and review({"worker":"second"}, [task], [row]) != digest
    assert review({"worker":"first"}, [task | {"sha256":"other"}], [row]) is None
    (tmp_path / "a.diff").write_bytes(b"y")
    assert review({"worker":"first"}, [task], [row]) != digest
    checker.write_text("# revised grader\n")
    assert review({"worker":"first"}, [task], [row]) is None


def test_unverified_archived_controls_cannot_spend_another_worker(agents):
    bench = runpy.run_path(str(ROOT / "scripts/bench.py"))
    task = {"sha256": "archived task", "checker_sha256": bench["RETAIL_GRADER_WITHOUT_VENV"]}
    with pytest.raises(BriefbenchError, match="corrected generator"):
        bench["go"]({"name": "archived-pair"}, [task], [], "aa", 1)
    assert not agents() and not bench["entries"]()
