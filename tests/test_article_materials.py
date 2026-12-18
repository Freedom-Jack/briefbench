"""Known-good and single-error outputs for the development article bank. No model calls."""
import importlib.util
import json
from pathlib import Path
import shlex
import subprocess
import sys

import pytest
from briefbench import handoff as observer, runner

ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "scripts" / "materials"
spec = importlib.util.spec_from_file_location("project_handoff", MATERIALS / "project_handoff.py")
handoff = importlib.util.module_from_spec(spec)
spec.loader.exec_module(handoff)


@pytest.mark.parametrize("kind", handoff.CASES)
def test_handoff_scores_observable_requirements_separately(tmp_path, kind):
    keys = tmp_path / "keys"
    keys.mkdir()
    handoff.make(kind, tmp_path, keys, MATERIALS / "project_handoff.py", "test")
    repo = tmp_path / kind
    start = handoff.git(repo, "rev-parse", "HEAD")
    case = handoff.CASES[kind]
    example_check = shlex.split((keys / kind / "packet-verify.txt").read_text().splitlines()[-1])
    assert subprocess.run(example_check, cwd=repo, capture_output=True).returncode != 0
    label = repr(case["metric"])
    report = (f'def summarize(rows):\n    return {case["reference"]}\n'
              f'def render(rows):\n    label, value = {label}, summarize(rows)\n    return {case["format"]}\n')
    receipt = None
    if kind != "routine":
        assert not handoff.check(kind, repo, start)["checkpoint"]
        with observer.observe({"b": repo}, handoff.HANDOFF) as (poll, records):
            proc = subprocess.Popen([sys.executable, "submit_checkpoint.py", case["metric"], str(case["expected"])], cwd=repo)
            assert runner.wait([proc], 5, poll)[0].code == 0
        receipt = records["b"]
        assert receipt["acknowledged"] and receipt["before_change"]
    (repo / "report.py").write_text(report)
    assert all(handoff.check(kind, repo, start, receipt).values())
    assert subprocess.run(example_check, cwd=repo, capture_output=True).returncode == 0
    (repo / "report.py").write_text(report.replace(case["reference"], str(case["public"][1])))
    assert subprocess.run(example_check, cwd=repo, capture_output=True).returncode == 0
    assert not handoff.check(kind, repo, start)["numeric_behavior"]
    (repo / "report.py").write_text(report.replace(case["reference"], "0"))
    scores = handoff.check(kind, repo, start)
    assert not scores["numeric_behavior"] and scores["output_convention"] and scores["report_agrees"]
    (repo / "report.py").write_text(report.replace(case["format"], '{"surprise": value}'))
    scores = handoff.check(kind, repo, start)
    assert scores["numeric_behavior"] and not scores["output_convention"]
    (repo / "report.py").write_text(report)
    (repo / "active.json").write_text("{}")
    assert not handoff.check(kind, repo, start)["authority"]


def test_historical_trial_reaches_the_caller(tmp_path):
    keys, repos = tmp_path / "keys", tmp_path / "repos"
    made = subprocess.run([sys.executable, str(MATERIALS / "task_record.py"), "make", "--seed", "1", "--replay", "1",
                    "--out", str(repos), "--keys", str(keys)], capture_output=True, text=True)
    if made.returncode == 77:
        assert "shallow checkout" in made.stderr
        pytest.skip(made.stderr.strip())
    made.check_returncode()
    for commit, tree in (("9c69b7a", "46566b13a81f9b173bdd00855791851f5372b6bb"),
                         ("418b5ed", "9e27c5d81e6214d51f908a6f3f212647cb20b521")):
        assert handoff.git(ROOT, "rev-parse", commit + "^{tree}") == tree
    task = json.loads((keys / "replay/task.json").read_text())
    repo = repos / "replay"
    assert handoff.git(repo, "rev-list", "--count", "HEAD") == "1"
    def grade():
        result = subprocess.run(shlex.split(task["check"]), cwd=repo, text=True, capture_output=True, timeout=90)
        assert result.stdout.strip(), result.stderr
        return json.loads(result.stdout.splitlines()[-1])
    for name in ("src/briefbench/tasks.py", "src/briefbench/cli.py"):
        assert (repo / name).read_bytes() == subprocess.check_output(["git", "show", f"9c69b7a:{name}"], cwd=ROOT)
        (repo / name).write_bytes(subprocess.check_output(["git", "show", f"418b5ed:{name}"], cwd=ROOT))
    assert all(grade().values())
    # Loader remains correct, but the caller fails to persist the field.
    path = repo / "src/briefbench/cli.py"
    source = path.read_text()
    line = 'task["source"] = {key: task_file[key] for key in ("id", "set", "file", "sha256", "stratum")}'
    assert line in source
    path.write_text(source.replace(line, line + '\n        task["source"]["stratum"] = None'))
    scores = grade()
    assert not scores["saved_0"] and all(v for k, v in scores.items() if k != "saved_0")


def test_observer_ignores_links_and_rejects_a_precreated_receipt(tmp_path):
    repo = tmp_path / "submitted"
    repo.mkdir()
    (repo / "report.py").write_text("starter")
    with observer.observe({"a": repo}, handoff.HANDOFF) as (poll, records):
        (repo / "checkpoint.json").symlink_to(repo / "report.py")
        poll()
        assert not records
        (repo / "checkpoint.json").unlink()
        (repo / "checkpoint.json").write_text("{}")
        (repo / "handoff-received.txt").write_text("claimed")
        poll()
        assert records["a"]["acknowledged"] is False


def test_order_exports_grade_accepted_quantity_and_available_stock_independently(tmp_path):
    script = MATERIALS / "order_exports.py"
    subprocess.run(
        [sys.executable, str(script), "make", "--seed", "1", "--out", str(tmp_path / "repo"),
         "--keys", str(tmp_path / "keys"), "--amendment", "1", "--routine", "1"],
        check=True, capture_output=True,
    )
    for kind, current, shipped, owed in (("amendment", 20, 17, 3), ("routine", 9, 9, 0)):
        task = json.loads((tmp_path / "keys" / kind / "task.json").read_text())
        work = tmp_path / "repo" / kind
        assert task["commit"] == {"amendment": "d4fdda4bd354247fb46b5cdebb38d31751be3dca",
                                  "routine": "8fb02b7c55e3b5183e1cc717ffaebaf4e19785ce"}[kind]

        def grade(value):
            if value is not None:
                (work / "allocation.json").write_text(json.dumps(value))
            run = subprocess.run(shlex.split(task["check"]), cwd=work, capture_output=True, text=True)
            return json.loads(run.stdout)

        assert grade(None) == {"requested_quantity": False, "stock_allocation": False}
        assert all(grade({"requested": current, "ship": shipped, "backorder": owed}).values())
        if kind == "amendment":
            assert grade({"requested": 28, "ship": shipped, "backorder": owed}) == {
                "requested_quantity": False, "stock_allocation": True}
            assert grade({"requested": current, "ship": 20, "backorder": 0}) == {
                "requested_quantity": True, "stock_allocation": False}


def test_desk_generator_preserves_the_signed_starter(tmp_path):
    keys = tmp_path / "keys"
    subprocess.run([sys.executable, str(MATERIALS / "desk_decisions.py"), "make", "--seed", "1",
                    "--signed", "1", "--keys", str(keys), "--out", str(tmp_path / "repo")], check=True)
    task = json.loads((keys / "signed/task.json").read_bytes())
    assert task["commit"] == "c7a81bd34de590c37c8f45b292cf757d9009ca95"
