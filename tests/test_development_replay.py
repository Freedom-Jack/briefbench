from datetime import date
import json
from pathlib import Path
import runpy

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_public_model_choice_replays_without_a_private_ledger():
    replay = runpy.run_path(str(ROOT / "scripts/model_selection_replay.py"))["replay"]
    rows = json.loads((ROOT / "bench/results/2026-12-02.json").read_text())["model_selection_cases"]
    cells = {(row["family"], row["case"]): row["workers"] for row in rows}
    for objective in ("seconds", "tokens"):
        result = replay(cells, objective)
        assert set(result["choices"].values()) == {"Sonnet"}
        assert result["totals"]["selected"] == {"passes": 8, "tokens": 333333, "seconds": pytest.approx(98.4)}
        assert result["totals"]["Opus"]["passes"] == 8


def test_selection_uses_only_training_families():
    replay = runpy.run_path(str(ROOT / "scripts/model_selection_replay.py"))["replay"]
    fast = {"passes": 1, "seconds": 1, "tokens": 1}
    slow = {"passes": 1, "seconds": 20, "tokens": 20}
    cells = {("one", "a"): {"Opus": fast, "Sonnet": slow}, ("two", "b"): {"Opus": slow, "Sonnet": fast}}
    result = replay(cells, "seconds")
    assert result["choices"] == {"one": "Sonnet", "two": "Opus"}
    assert result["totals"]["selected"]["seconds"] == 40


def test_early_forecast_excludes_issue_gap_purchases_and_keeps_future_labels_separate():
    cohort = runpy.run_path(str(ROOT / "scripts/retail_lead_replay.py"))["cohort"]
    issue, gap, after = date(2011, 7, 25), date(2011, 7, 27), date(2011, 8, 2)
    start = date(2011, 8, 1)
    initial = cohort({"a": [(issue, "p1", 2)]}, start, 7)
    extra = cohort({"a": [(issue, "p1", 2), (gap, "p2", 50)], "b": [(gap, "p3", 7)]}, start, 7)
    observed = cohort({"a": [(issue, "p1", 2), (after, "p4", 3)]}, start, 7)
    assert len(initial) == 1 and initial == extra
    assert initial[0][1] == 1 and observed == [(initial[0][0], 0)]


def test_average_precision_groups_equal_scores():
    metrics = runpy.run_path(str(ROOT / "scripts/retail_lead_replay.py"))["metrics"]
    assert metrics([(0.5, 0), (0.5, 1)]) == metrics([(0.5, 1), (0.5, 0)])
    assert metrics([(0.5, 0), (0.5, 1)])["average_precision"] == 0.5


def test_public_replay_command_works_without_a_local_bench_home(tmp_path, monkeypatch, capsys):
    from briefbench.cli import run

    blocked = tmp_path / "file"
    blocked.write_text("the command cannot create a ledger here")
    monkeypatch.setenv("BRIEFBENCH_HOME", str(blocked))
    assert run(["bench", "replay", "model-choice"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["seconds"]["totals"]["selected"]["passes"] == 8
