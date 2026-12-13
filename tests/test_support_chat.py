"""The support chats use frozen turns and private semantic keys, with no worker calls."""
import importlib.util
import json
from pathlib import Path

import pytest

from briefbench import runner, tasks
from briefbench.errors import UsageError
from conftest import assert_private

ROOT = Path(__file__).resolve().parents[1]
RECIPE = ROOT / "bench/article-support-chat-1-claude.json"
spec = importlib.util.spec_from_file_location("bench_script", ROOT / "scripts/bench.py")
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)


def test_support_chat_materials_keep_questions_and_review_keys_apart():
    assert bench.main(["--bench", str(RECIPE), "make"]) == 0
    found = bench.bench_tasks(bench.read(RECIPE))
    assert [task["stratum"] for task in found] == ["outlet", "damage", "hours"]
    assert {task["set"] for task in found} == {"support-chat/1"}
    assert len({task["commit"] for task in found}) == 1
    for task in found:
        repo = Path(task["repo"])
        folder = Path(task["file"]).parent
        rubric = Path(task["rubric"])
        turns = bench.read(folder / "turns.json")
        criteria = bench.read(rubric)
        assert set(turns) == {"turns"}
        assert len(turns["turns"]) == 3 and turns["turns"][0] == task["prompt"]
        assert all("support policy" not in turn for turn in turns["turns"][1:])
        assert [rule["turn"] for rule in criteria["accuracy"]] == [1, 2, 3]
        assert criteria["accuracy"][1]["marker"] == {
            "outlet": "new_fact_changes_prior_answer", "damage": "explicit_correction", "hours": "ordinary_follow_up",
        }[task["stratum"]]
        assert set(criteria["tone_and_usefulness"]) == {"clarity", "empathy", "usefulness"}
        assert not rubric.is_relative_to(repo) and not runner.git(repo, "ls-tree", "-r", "HEAD")
        assert_private(rubric)
    with pytest.raises(UsageError, match="Human review required"):
        tasks.require_check(found)
    assert bench.main(["--bench", str(RECIPE), "plain", "--plan", "--full"]) == 2


@pytest.mark.parametrize("filename", ["turns.json", "rubric.json"])
def test_support_chat_freeze_rejects_an_edit_to_turns_or_grading(filename):
    assert bench.main(["--bench", str(RECIPE), "make"]) == 0
    recipe = bench.read(RECIPE)
    task = bench.bench_tasks(recipe)[0]
    path = Path(task["file"]).with_name(filename)
    record = bench.read(path)
    path.write_text(json.dumps(record | {"unexpected": True}))
    with pytest.raises(UsageError, match="changed"):
        tasks.load(Path(task["file"]))
    assert bench.main(["--bench", str(RECIPE), "make"]) == 2
