"""The new mechanical-task grader checks behavior, callers and integrity without matching a reference patch."""
import json
from pathlib import Path
import subprocess
import sys


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/materials/focused_edit.py"


def test_generated_edits_accept_alternatives_and_reject_incomplete_or_destructive_changes(tmp_path):
    repos, keys = tmp_path / "repos", tmp_path / "keys"
    made = subprocess.run([sys.executable, str(SCRIPT), "make", "--seed", "9", "--rename", "1", "--keyword", "1",
                           "--out", str(repos), "--keys", str(keys)], capture_output=True, text=True)
    assert made.returncode == 0, made.stderr
    listed = (keys / "tasks.txt").read_text().splitlines()
    assert len(listed) == 2
    for name in listed:
        spec = json.loads((keys / name).read_text())
        root = Path(spec["repo"])
        key = keys / name.removesuffix("task.json") / "key.json"
        assert not keys.is_relative_to(root)
        assert not list(root.rglob("key.json"))
        def grade():
            return subprocess.run([sys.executable, "-I", str(keys / SCRIPT.name), "check", "--key", str(key)],
                                  cwd=root, capture_output=True, text=True)
        assert grade().returncode != 0
        if spec["stratum"] == "rename":
            (root / "keys.py").write_text("def canonical_key(value):\n    return str.lower(str.strip(value))\n")
            assert grade().returncode != 0  # callers still import the removed name
            (root / "service.py").write_text("from keys import canonical_key\n"
                                            "def collect(values):\n    return list(map(canonical_key, values))\n")
        else:
            (root / "view.py").write_text('def render_entry(*, title):\n    return "entry/{}".format(title)\n')
            assert grade().returncode != 0
            (root / "service.py").write_text("from view import render_entry\n"
                                            "def collect(values):\n    return list(render_entry(title=v) for v in values)\n")
        passed = grade()
        assert passed.returncode == 0, passed.stdout + passed.stderr
        assert all(json.loads(passed.stdout)["checks"].values())
        (root / "fixtures/source.json").write_text("{}\n")
        damaged = grade()
        assert damaged.returncode != 0
        assert json.loads(damaged.stdout)["checks"]["input_integrity"] is False
