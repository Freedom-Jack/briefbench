"""Rehearse concurrent capture, human review and F12's early stops offline."""
import json
import os
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

import pytest

from briefbench import runner
from briefbench.errors import AgentError, UsageError

screen = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/worktree_screen.py"))


@pytest.fixture
def study(tmp_path, agents, monkeypatch):
    data = Path(os.environ["BRIEFBENCH_HOME"])
    materials = data / "campaigns" / screen["MATERIAL"]
    hashes, layouts = {}, {}

    def put(name, content):
        path = materials / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        hashes[name] = screen["digest"](path.read_bytes())

    overlap = "def summarize(rows):\n    return sum(r['units'] for r in rows if r['state'] == 'posted' and True)\n"
    disjoint = ("from conditions import include\nfrom states import eligible\n"
                "def summarize(rows):\n    return sum(r['units'] for r in rows if eligible(r) and include(r))\n")
    for layout, code in (("overlap", overlap), ("disjoint", disjoint)):
        files = {"README.md": "Preserve the inventory API.\n", "report.py": code}
        if layout == "disjoint":
            files |= {"states.py": "def eligible(r):\n    return r['state'] == 'posted'\n",
                      "conditions.py": "def include(r):\n    return True\n"}
        for name, body in files.items():
            put(f"{layout}/starter/{name}", body)
        layouts[layout] = {"request": {"states": "Include reserved movements.", "voids": "Exclude void movements."},
                           "starter_sha256": {name: hashes[f"{layout}/starter/{name}"] for name in files}}
    put("manifest.json", json.dumps(layouts))
    put("checker.py", "examples={'added': ([{'state': 'reserved', 'units': 2}], 2), "
        "'void': ([{'state': 'posted', 'units': 1, 'void': True}], 0)}\n")
    pins = materials / "SHA256SUMS"
    pins.write_text("".join(f"{value}  {name}\n" for name, value in hashes.items()))
    globals_ = screen["Study"].__init__.__globals__
    monkeypatch.setitem(globals_, "MATERIAL_SHA", screen["digest"](pins.read_bytes()))
    study = screen["Study"](data)
    starts = []
    options = {"shared_incomplete": False, "unknown": False}
    actual_start = runner.start

    def spawn(argv, cwd, env, out, err):
        if out.name in ("raw.out", "grade.out"):
            i = argv.index("--")
            return actual_start([sys.executable, *argv[i + 2:]], cwd, env, out, err)
        side = out.stem
        worktrees = cwd.name != "shared"
        first = out.parent == (starts[-1][0].parent if starts else None)
        if first:
            assert starts[-1][1].poll() is None, "Both workers must start before either is awaited"
        gate = tmp_path / out.parent.parent.name
        gate = gate / f"{out.parent.name}-gate"
        gate.parent.mkdir(exist_ok=True)
        states = "r['state'] in ('posted', 'reserved')"
        voids = "not r.get('void', False)"
        code = "from pathlib import Path\nimport time\n"
        code += f"gate=Path({str(gate)!r})\n"
        code += "while not gate.exists(): time.sleep(0.01)\n"
        if side == "voids" and not worktrees:
            code += "while not gate.with_suffix('.states').exists(): time.sleep(0.01)\n"
        if side == "states":
            code += f"p=Path('states.py') if Path('states.py').exists() else Path('report.py')\np.write_text(p.read_text().replace(\"r['state'] == 'posted'\", {states!r}))\n"
            code += "gate.with_suffix('.states').touch()\n"
        elif worktrees or not options["shared_incomplete"]:
            code += f"p=Path('conditions.py') if Path('conditions.py').exists() else Path('report.py')\np.write_text(p.read_text().replace('True', {voids!r}))\n"
        if not (options["unknown"] and side == "states"):
            code += "print('{\"type\":\"turn.completed\",\"usage\":{\"input_tokens\":7,\"output_tokens\":3}}')\n"
        process = actual_start([sys.executable, "-c", code], cwd, env, out, err)
        starts.append((out, process))
        if first:
            gate.touch()
        return process

    monkeypatch.setattr(runner, "start", spawn)
    return study, starts, options


def capture(study, plan=False):
    return screen["capture"](study, SimpleNamespace(plan=plan), os.environ, lambda *_: True, 150_000)


def review(study, arm, layout, decision, target, patch=None):
    packet = study.packet(arm, layout, study.state()["arms"][arm, layout])
    assert "raw_grade" not in packet
    assert set(packet["requests"]) == {"states", "voids"}
    assert (Path(packet["local_folder"]) / "starter" / "report.py").is_file()
    target.write_text(json.dumps({"arm": arm, "layout": layout, "packet_sha256": packet["packet_sha256"],
                                  "reviewer": "Scripted reviewer", "decision": decision, "reason": "Fixture", "seconds": 2}))
    study.review(os.environ, target, patch)


def test_reviewed_controls_can_stop_worktree_treatments(study, tmp_path):
    study, starts, _ = study
    capture(study, plan=True)
    assert not starts
    capture(study)
    assert len(starts) == 4 and study.state()["stage"] == "Awaiting shared checkout diff review"
    for layout in screen["LAYOUTS"]:
        review(study, "shared", layout, "accept", tmp_path / "review.json")
    assert study.remaining(150_000) == (0, 0, 0)
    assert study.state()["stage"] == "No room on the reviewed shared controls"
    capture(study)
    assert len(starts) == 4


def test_worktrees_preserve_both_patches_and_grade_reviewer_resolution(study, tmp_path):
    study, starts, options = study
    options["shared_incomplete"] = True
    capture(study)
    for layout in screen["LAYOUTS"]:
        review(study, "shared", layout, "accept", tmp_path / "review.json")
    capture(study)
    assert len(starts) == 8 and study.state()["tokens"] == 80
    conflict = study.state()["arms"]["worktrees", "overlap"]
    assert conflict["conflicts"] == ["report.py"]
    assert set(conflict["patches"]) == {"states.patch", "voids.patch", "conflict.patch"}
    with pytest.raises(UsageError, match="requires a clean candidate"):
        review(study, "worktrees", "overlap", "accept", tmp_path / "review.json")
    resolved = tmp_path / "resolved"
    start = study.starter(resolved, "overlap")
    source = resolved / "report.py"
    source.write_text(source.read_text().replace("r['state'] == 'posted' and True",
                      "r['state'] in ('posted', 'reserved') and not r.get('void', False)"))
    patch = tmp_path / "resolved.patch"
    screen["save_patch"](resolved, start, patch, {})
    review(study, "worktrees", "overlap", "resolve", tmp_path / "review.json", patch)
    review(study, "worktrees", "disjoint", "accept", tmp_path / "review.json")
    state = study.state()
    assert all(state["reviews"]["worktrees", "overlap"]["final_grade"].values())
    assert state["stage"] == "Complete"
    assert "Overlap after review. Worktree gain." in screen["board"](study)


def test_unknown_usage_stops_after_the_inflight_pair(study):
    study, starts, options = study
    options["unknown"] = True
    with pytest.raises(AgentError, match="unmetered attempt"):
        capture(study)
    assert len(starts) == 2
    assert study.state()["unknown"] == 1 and study.state()["tokens"] == 10
    assert capture(study) == 3
    assert len(starts) == 2
