"""scripts/bench.py: the bench's fixed tasks, the plain prompt's shared runs, a trick's runs and the table, through fake
agent CLIs (tests/fake_agent.py) and a stand-in generator. The fake worker writes "brief" into result.txt when its
prompt holds BRIEF, and "original" otherwise."""
import contextlib
import hashlib
import importlib.util
import io
import itertools
import json
import os
import re
import shutil
from pathlib import Path

import pytest

from briefbench.log import read_entries

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("bench_script", ROOT / "scripts" / "bench.py")
bench = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bench)

# A stand-in for a materials generator, with the same command shape: three kinds of task, each with its own check.
# up: the plain prompt fails and a trick with BRIEF in it passes; down: the other way round; ask: like up, but its
# check needs the requester's answers, so text added to the prompt is never run there.
GENERATOR = '''
import argparse, json, subprocess, sys
from pathlib import Path
p = argparse.ArgumentParser()
m = p.add_subparsers(dest="cmd").add_parser("make")
m.add_argument("--seed", type=int)
for kind in ("up", "down", "ask"):
    m.add_argument(f"--{kind}", type=int, default=0)
m.add_argument("--out", type=Path)
m.add_argument("--keys", type=Path)
a = p.parse_args()
if a.out.exists() or a.keys.exists():
    sys.exit("both folders must be new")
checks = {"up": "grep -q brief result.txt", "down": "grep -q original result.txt", "ask": "grep -q brief result.txt"}
names = []
for kind in ("up", "down", "ask"):
    for i in range(getattr(a, kind)):
        name = f"{kind}-{a.seed}-{i}"
        repo = a.out / name
        repo.mkdir(parents=True)
        (repo / "README.md").write_text(name + "\\n")
        for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "i"]):
            subprocess.run(["git", *args], cwd=repo, check=True)
        (a.keys / name).mkdir(parents=True)
        (a.keys / name / "task.json").write_text(json.dumps({
            "format": 1, "id": name, "set": "demo/1", "stratum": kind, "repo": str(repo),
            "prompt": "Make result.txt say what it is", "type": "code", "goal": "Say what it is",
            "check": checks[kind], "generator_sha256": "g" * 64, "checker_sha256": "c" * 64}))
        names.append(f"{name}/task.json")
(a.keys / "tasks.txt").write_text("".join(n + "\\n" for n in names))
'''


def kind(name, tasks, needs_answers=False):
    return {"name": name, "flag": f"--{name}", "tasks": tasks, "needs_answers": needs_answers, "label": name.title(),
            "about": f"the {name} tasks"}


@pytest.fixture
def setup(tmp_path, monkeypatch, agents):
    """A recipe with one set of six tasks (3 up, 2 down, 1 ask) and one set whose generator isn't there yet, a trick
    list, and the table written into tmp_path."""
    generator = tmp_path / "gen.py"
    generator.write_text(GENERATOR)
    recipe = {"format": 1, "name": "bench-t", "about": "a test bench",
              "worker": {"agent": "claude-code", "model": "fake-model-1"}, "timeout_minutes": 5,
              "sets": [{"set": "demo/1", "generator": str(generator), "seed": 7, "work": "coding",
                        "kinds": [kind("up", 3), kind("down", 2), kind("ask", 1, True)]},
                       {"set": "later/1", "generator": "scripts/materials/not_yet.py", "seed": 8, "work": "coding",
                        "kinds": [kind("more", 2)]}]}
    tip = tmp_path / "tip.md"
    tip.write_text("BRIEF: aim higher.\n")
    tricks = {"format": 1, "tricks": [
        {"id": "tip", "treatment": f"snippet:{tip}", "kinds": ["demo/1:up"]},
        {"id": "tip-down", "treatment": f"snippet:{tip}", "kinds": ["demo/1:down"]},
        {"id": "later", "treatment": None, "kinds": ["later/1:more"], "waits": "its tasks, in another session"}]}
    paths = {"recipe": tmp_path / "recipe.json", "tricks": tmp_path / "tricks.json", "tip": tip,
             "board": tmp_path / "board.md"}
    paths["recipe"].write_text(json.dumps(recipe))
    paths["tricks"].write_text(json.dumps(tricks))
    monkeypatch.setattr(bench, "TRICKS", paths["tricks"])
    monkeypatch.setattr(bench, "BOARD", paths["board"])
    return paths


def main(paths, *argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = bench.main(["--bench", str(paths["recipe"]), *argv])
    return code, out.getvalue() + err.getvalue()


def entries():
    path = Path(os.environ["BRIEFBENCH_HOME"]) / "log.jsonl"
    return read_entries(path) if path.exists() else []


def test_make_makes_the_tasks_once_and_a_set_waits_for_its_generator(setup):
    code, said = main(setup, "make")
    assert code == 0, said
    assert "later/1: waits for scripts/materials/not_yet.py" in said and "has 6 tasks" in said
    folder = Path(os.environ["BRIEFBENCH_HOME"]) / "bench" / "bench-t"
    listed = (folder / "tasks.txt").read_text().splitlines()
    assert len(listed) == 6 and all(line.startswith("demo-1/keys/") for line in listed)
    assert [t["stratum"] for t in bench.bench_tasks(json.loads(setup["recipe"].read_text()))] == \
        ["up", "up", "up", "down", "down", "ask"]
    assert main(setup, "make")[0] == 0                  # a set once made is kept, never made again
    assert (folder / "tasks.txt").read_text().splitlines() == listed


def test_make_refuses_tasks_that_no_longer_match_the_recipe(setup):
    assert main(setup, "make")[0] == 0
    recipe = json.loads(setup["recipe"].read_text())
    recipe["sets"][0]["kinds"][0]["tasks"] = 4
    setup["recipe"].write_text(json.dumps(recipe))
    code, said = main(setup, "make")
    assert code == 1 and "don't match the recipe" in said


def test_screen_loads_only_the_verified_tasks_once_per_operation(setup,monkeypatch):
    recipe = screen_recipe(setup)
    original, seen = bench.load, []
    def marked(path, **options):
        task = original(path, **options)
        seen.append(task)
        return task
    monkeypatch.setattr(bench, "load", marked)
    for _ in range(2):
        assert main(setup, "make")[0] == 0
        assert len(seen) == len({t["file"] for t in seen}) == 9
        seen.clear()
        loaded = bench.bench_tasks(recipe, verbatim=True)
        assert loaded == seen and len(loaded) == 9
        assert all(a is b for a,b in zip(loaded,seen))
        assert all(t["prompt"]==json.loads(Path(t["file"]).read_bytes())["prompt"] for t in loaded)
        seen.clear()
    listing = bench.home(recipe)/"tasks.txt"
    rows = listing.read_bytes().splitlines(keepends=True)
    listing.write_bytes(b"".join(reversed(rows)))
    with pytest.raises(bench.BriefbenchError,match="shared task list"):
        bench.bench_tasks(recipe)


def test_the_plain_prompt_asks_first_then_runs_twice_on_each_task_and_picks_up_where_it_stopped(setup):
    assert main(setup, "make")[0] == 0
    code, said = main(setup, "plain")
    assert code == 0 and "12 runs, about" in said and "Nothing was run" in said and entries() == []
    code, said = main(setup, "plain", "--yes", "--limit", "2")
    assert code == 0, said
    assert [e["kind"] for e in entries()] == ["aa", "aa"]
    assert main(setup, "plain", "--yes")[0] == 0
    lines = entries()
    assert len(lines) == 6 and {e["experiment"] for e in lines} == {"bench-t.plain"}
    assert {e["treatments"]["a"] for e in lines} == {"original"} and len({bench.sha(e) for e in lines}) == 6
    code, said = main(setup, "plain", "--yes")
    assert code == 0 and "has run on every task" in said and len(entries()) == 6


def test_a_trick_waits_for_the_plain_prompts_runs(setup):
    assert main(setup, "make")[0] == 0
    code, said = main(setup, "run", "tip", "--yes")
    assert code == 2 and "Run the plain prompt on every task first" in said and entries() == []


def test_a_trick_runs_once_on_each_task_it_can_change_under_an_experiment_named_by_its_hash(setup):
    assert main(setup, "make")[0] == 0 and main(setup, "plain", "--yes")[0] == 0
    code, said = main(setup, "run", "tip", "--yes")
    assert code == 0, said
    assert "once on each of 5 tasks" in said                   # not the ask task: added text can't ask anyone
    runs = [e for e in entries() if e["kind"] == "run"]
    assert len(runs) == 5 and {e["side"] for e in runs} == {"b"}
    assert {e["task"]["source"]["stratum"] for e in runs} == {"up", "down"}
    [name] = {e["experiment"] for e in runs}
    assert re.fullmatch(r"bench-t\.tip-[0-9a-f]{8}", name)
    code, said = main(setup, "run", "tip", "--yes")
    assert code == 0 and "has run on every task it can change" in said
    setup["tip"].write_text("BRIEF: aim much higher.\n")       # an edited treatment is a new one, run afresh
    assert main(setup, "run", "tip", "--yes")[0] == 0
    assert len({e["experiment"] for e in entries() if e["kind"] == "run"}) == 2


def test_a_trick_with_no_room_runs_only_anyway_and_can_still_hurt(setup):
    assert main(setup, "make")[0] == 0 and main(setup, "plain", "--yes")[0] == 0
    code, said = main(setup, "run", "tip-down", "--yes")
    assert code == 0 and "No room" in said and not any(e["kind"] == "run" for e in entries())
    assert main(setup, "run", "tip-down", "--yes", "--anyway")[0] == 0
    assert sum(e["kind"] == "run" for e in entries()) == 5
    line = next(line for line in main(setup, "board")[1].splitlines() if line.startswith("| [tip-down]"))
    assert ("No room: the plain prompt passed every task of its kind both times. It hurt: it failed 2 tasks that the "
            "plain prompt passed both times.") in line


def test_a_stopped_make_is_made_again(setup):
    folder = Path(os.environ["BRIEFBENCH_HOME"]) / "bench" / "bench-t" / "demo-1" / "repos" / "half-made"
    folder.mkdir(parents=True)                     # a make stopped before the generator listed its tasks
    code, said = main(setup, "make")
    assert code == 0 and "has 6 tasks" in said and not folder.exists()


def test_a_trick_runs_from_a_copy_of_its_treatment_so_its_checkout_may_go(setup, tmp_path):
    assert main(setup, "make")[0] == 0 and main(setup, "plain", "--yes")[0] == 0
    assert main(setup, "run", "tip", "--yes", "--limit", "2")[0] == 0
    [name] = {e["experiment"] for e in entries() if e["kind"] == "run"}
    frozen = json.loads((Path(os.environ["BRIEFBENCH_HOME"]) / "experiments" / f"{name}.json").read_text())
    copy = Path(frozen["b"]["path"])
    assert copy.parent.parent == Path(os.environ["BRIEFBENCH_HOME"]) / "bench" / "bench-t" / "treatments"
    moved = tmp_path / "elsewhere" / "tip.md"            # the checkout that froze it is gone; another has the same text
    moved.parent.mkdir()
    setup["tip"].rename(moved)
    tricks = json.loads(setup["tricks"].read_text())
    tricks["tricks"][0]["treatment"] = f"snippet:{moved}"
    setup["tricks"].write_text(json.dumps(tricks))
    code, said = main(setup, "run", "tip", "--yes")
    assert code == 0, said
    assert sum(e["kind"] == "run" and e["experiment"] == name for e in entries()) == 5


def test_runs_made_with_other_worker_settings_are_not_compared(setup):
    assert main(setup, "make")[0] == 0 and main(setup, "plain", "--yes")[0] == 0
    recipe = json.loads(setup["recipe"].read_text())
    recipe["timeout_minutes"] = 6
    setup["recipe"].write_text(json.dumps(recipe))
    code, said = main(setup, "run", "tip", "--yes")
    assert code == 2 and "different worker settings" in said and entries()[-1]["kind"] == "aa"
    recipe["timeout_minutes"] = 5
    setup["recipe"].write_text(json.dumps(recipe))
    assert main(setup, "run", "tip", "--yes")[0] == 0
    [name] = {e["experiment"] for e in entries() if e["kind"] == "run"}
    path = Path(os.environ["BRIEFBENCH_HOME"]) / "experiments" / f"{name}.json"
    frozen = json.loads(path.read_text())
    frozen["worker"]["argv"] = frozen["worker"]["argv"] + ["--another-flag"]      # a worker command since changed
    path.write_text(json.dumps(frozen))
    line = next(line for line in main(setup, "board")[1].splitlines() if line.startswith("| [tip]"))
    assert "Not comparable" in line and "3/3" not in line


def test_a_tricks_failed_runs_are_shown_and_a_task_that_failed_twice_is_left_out(setup, monkeypatch):
    assert main(setup, "make")[0] == 0 and main(setup, "plain", "--yes")[0] == 0
    monkeypatch.setenv("FAKE_WORKER", "limit")
    assert main(setup, "run", "tip", "--yes")[0] == 4
    line = next(line for line in main(setup, "board")[1].splitlines() if line.startswith("| [tip]"))
    assert "1 run failed once and waits for a retry." in line
    assert main(setup, "run", "tip", "--yes")[0] == 4                      # the retry fails too
    line = next(line for line in main(setup, "board")[1].splitlines() if line.startswith("| [tip]"))
    assert "1 task failed twice before a result (at the run step) and is left out." in line
    monkeypatch.setenv("FAKE_WORKER", "good")
    assert main(setup, "run", "tip", "--yes")[0] == 0
    assert sum(e["kind"] == "run" for e in entries()) == 4                 # the task left out isn't run again
    line = next(line for line in main(setup, "board")[1].splitlines() if line.startswith("| [tip]"))
    assert "runs so far" not in line and "left out" in line


@pytest.mark.parametrize("trick,words", [("later", "waits for its tasks, in another session"),
                                         ("nope", "No trick 'nope'")])
def test_a_trick_without_its_treatment_or_its_tasks_waits(setup, trick, words):
    assert main(setup, "make")[0] == 0
    code, said = main(setup, "run", trick, "--yes")
    assert code == 2 and words in said


def test_the_table_compares_each_trick_with_the_plain_prompts_two_runs(setup):
    assert main(setup, "make")[0] == 0 and main(setup, "plain", "--yes")[0] == 0
    assert main(setup, "run", "tip", "--yes")[0] == 0
    code, text = main(setup, "board", "--write")
    assert code == 0 and setup["board"].read_text(encoding="utf-8") in text
    rows = {line.split(" | ")[0].lstrip("| "): line for line in text.splitlines() if line.startswith("| ")}
    header = next(line for line in text.splitlines() if line.startswith("| Trick | Its kinds"))
    assert text.splitlines()[text.splitlines().index(header) + 1] == "|---" * header.count(" | ") + "|---|"
    assert "| 0/6 | 4/4 | 0/2 |" in rows["The plain prompt, two runs per task"]
    tip = next(line for name, line in rows.items() if name.startswith("[tip]"))
    assert "| 3/3 (+3) | 0/2 (−2) | can't |" in tip
    assert "Worth a full test: on its kind of task it passed 3 that the plain prompt failed both times." in tip
    assert "It hurt: it failed 2 tasks that the plain prompt passed both times." in tip
    assert "No room: the plain prompt passed every task of its kind both times." in rows["[tip-down](../claims/tip-down.md)"]
    assert "| [later](../claims/later.md) | its tasks, in another session |" in text      # waiting
    assert "| More (`later/1:more`) | coding | — | not made yet |" in text
    assert "development data, not evidence" in text


def test_a_trick_that_ran_on_part_of_its_tasks_says_so(setup):
    assert main(setup, "make")[0] == 0 and main(setup, "plain", "--yes")[0] == 0
    assert main(setup, "run", "tip", "--yes", "--limit", "3")[0] == 0
    text = main(setup, "board")[1]
    row = next(line for line in text.splitlines() if line.startswith("| [tip]"))
    assert "3 of 5 runs so far." in row and "Incomplete comparison" in row and "Worth a full test" not in row


def screen_recipe(paths):
    recipe = json.loads(paths["recipe"].read_text())
    generator = paths["recipe"].parent / "extra.py"
    generator.write_text(GENERATOR.replace('"demo/1"', '"extra/1"'))
    recipe.update(screen={"sentinels": 1}, max_tokens=100_000)
    recipe["sets"][-1] = {"set": "extra/1", "generator": str(generator), "seed": 8, "work": "coding",
                          "kinds": [kind("down", 3)]}
    paths["recipe"].write_text(json.dumps(recipe))
    return recipe


def test_article_workflow_through_public_cli(setup, agents, tmp_path, monkeypatch):
    # The public entry point writes its report inside its source checkout.
    checkout = tmp_path / "checkout"
    (checkout / "scripts").mkdir(parents=True)
    (checkout / "bench").mkdir()
    shutil.copyfile(ROOT / "scripts/bench.py", checkout / "scripts/bench.py")
    monkeypatch.setattr(bench.cli.entrypoints, "ROOT", checkout)
    recipe = screen_recipe(setup)
    recipe["sets"] = recipe["sets"][:1]
    recipe["sets"][0]["kinds"] = [kind("up", 1), kind("down", 1)]
    recipe["tricks"] = str(setup["tricks"])
    recipe["board"] = "board-demo.md"
    setup["recipe"].write_text(json.dumps(recipe))
    registry = json.loads(setup["tricks"].read_text())
    first, second = registry["tricks"][:2]
    registry["tricks"] = [first]
    setup["tricks"].write_text(json.dumps(registry))

    def command(*args):
        output = io.StringIO()
        code = bench.cli.run(["bench", "--bench", str(setup["recipe"]), *args],
                             stdin=io.StringIO(), stdout=output, stderr=output)
        assert code == 0, output.getvalue()
        return output.getvalue()

    command("make")
    estimate = command("run", "tip", "--plan")
    assert "Missing shared baselines: 4 runs" in estimate and "Treatment: 2 runs" in estimate
    assert not agents() and not entries()
    command("run", "tip", "--yes", "--limit", "1")
    estimate = command("run", "tip", "--plan")
    assert "Missing shared baselines: 2 runs" in estimate and "Treatment: 2 runs" in estimate
    assert len(agents()) == 2
    command("run", "tip", "--yes")
    assert "already complete" in command("run", "tip", "--yes")
    assert len(agents()) == 6

    # Register a second comparison on the same tasks. Its source kind is already at ceiling.
    registry["tricks"].append(second)
    setup["tricks"].write_text(json.dumps(registry))
    command("make")
    assert "No room" in command("run", "tip-down", "--plan")
    assert "No room" in command("run", "tip-down", "--yes")
    board = command("board", "--write")
    assert "1 gains, 1 losses" in board and "No room" in board
    assert "| Total | 6 |" in board and len(agents()) == 6
    assert (checkout / "bench" / recipe["board"]).read_text(encoding="utf-8") == board.rstrip() + "\n"


def test_completed_screen_creates_only_needed_baselines_and_reruns_nothing(setup, agents, monkeypatch):
    recipe = screen_recipe(setup)
    assert main(setup, "make")[0] == 0
    assert main(setup, "plain", "--yes")[0] == 0 and not entries()
    code, said = main(setup, "run", "tip", "--yes")
    assert code == 0, said
    controls = [e for e in entries() if e["kind"] == "aa"]
    runs = [e for e in entries() if e["kind"] == "run"]
    assert len(controls) == len(runs) == 6     # five source-family tasks, one sentinel; nine exist
    assert len({e["task"]["source"]["sha256"] for e in controls + runs}) == 6
    calls = len(agents())
    assert "already complete" in main(setup, "run", "tip", "--yes")[1]
    assert len(agents()) == calls
    board = main(setup, "board")[1]
    assert "Screen 6/6 completed" in board and "Worth a full test" in board
    with monkeypatch.context() as patch:
        patch.setattr(bench, "entries", lambda: controls + runs + [runs[0]])
        for args in [("board",), ("run", "tip", "--yes")]:
            code, warning = main(setup, *args)
            assert code == 3 and "Duplicate result" in warning
            assert "Worth a full test" not in warning and len(agents()) == calls
    # A missing or duplicated sentinel pair leaves the three source gains intact, but the screen incomplete.
    for saved in (controls[:-1], controls + controls[-1:]):
        with monkeypatch.context() as patch:
            patch.setattr(bench, "entries", lambda: saved + runs)
            board = main(setup, "board")[1]
            assert "Screen 5/6 completed" in board and "Worth a full test" not in board
            assert "3 gains, 2 losses" in board and "Incomplete comparison" in board
            assert main(setup, "run", "tip", "--yes")[0] == 4
            assert len(agents()) == calls
    setup["tip"].write_text("BRIEF: another posted treatment.\n")
    assert main(setup, "run", "tip", "--yes")[0] == 0
    assert len([e for e in entries() if e["kind"] == "aa"]) == 6
    assert len(agents()) == calls + 6     # same controls, only the new treatment's workers
    assert main(setup, "run", "tip", "--full", "--yes")[0] == 0
    assert len([e for e in entries() if e["kind"] == "aa"]) == 8  # explicit wider sweep, still skips private facts


def test_quality_screen_stops_as_soon_as_three_gains_become_impossible(setup, agents):
    screen_recipe(setup)
    setup["tip"].write_text("Try a second approach.\n")
    assert main(setup, "make")[0] == 0
    code, said = main(setup, "run", "tip", "--yes")
    assert code == 0 and "Comparison incomplete" in said and "at most 2 net wins" in said
    assert len(agents()) == 13  # six shared pairs, then one unsuccessful source treatment
    board = main(setup, "board")[1]
    assert "Screen 1/6 completed" in board and "Incomplete comparison" in board
    assert "0 gains, 0 losses, 0 all-pass ties, 1 all-fail ties" in board
    assert "at most 2 net wins" in main(setup, "run", "tip", "--yes")[1]
    assert len(agents()) == 13
    assert "Ran 5 tasks" in main(setup, "run", "tip", "--yes", "--anyway")[1]
    assert len(agents()) == 18 and "Screen 6/6 completed" in main(setup, "board")[1]


def settings_screen(paths):
    recipe = screen_recipe(paths)
    recipe["worker"]["effort"] = "medium"
    recipe["screen"]["selection"] = "declared-kinds"
    paths["recipe"].write_text(json.dumps(recipe))
    tricks = {"format": 1, "tricks": [{"id": "tip-down", "treatment": "original", "primary_metric": "cost", "kinds": ["demo/1:down"],
                                      "settings": {"b": {"effort": "high"}}}]}
    paths["tricks"].write_text(json.dumps(tricks))
    return recipe, tricks


def test_settings_scope_checks_usage_even_with_saturated_quality_controls(setup, agents):
    settings_screen(setup)
    assert main(setup, "make")[0] == 0
    code, said = main(setup, "run", "tip-down", "--yes")
    assert code == 0, said
    controls = [e for e in entries() if e["kind"] == "aa"]
    runs = [e for e in entries() if e["kind"] == "run"]
    assert len(controls) == len(runs) == 8
    assert all(e["arms"]["b"]["worker"]["effort"] == "high" for e in runs)
    assert all(e["workers"]["a"]["effort"] == e["workers"]["b"]["effort"] == "medium" for e in controls)
    count = len(agents())
    assert "already complete" in main(setup, "run", "tip-down", "--yes")[1]
    assert len(agents()) == count
    assert "No room" not in main(setup, "board")[1]


@pytest.mark.parametrize("metric,settings,runs", [("time", False, 1), ("quality", True, 0)])
def test_primary_metric_controls_quality_ceiling_independently_of_treatment(setup, metric, settings, runs):
    recipe, tricks = settings_screen(setup)
    recipe["sets"] = recipe["sets"][:1]
    recipe["sets"][0]["kinds"] = [kind("down", 1)]
    setup["recipe"].write_text(json.dumps(recipe))
    trick = tricks["tricks"][0]
    trick["primary_metric"] = metric
    if not settings:
        del trick["settings"]
        trick["treatment"] = f"snippet:{setup['tip']}"
    setup["tricks"].write_text(json.dumps(tricks))
    assert main(setup, "make")[0] == 0
    code, output = main(setup, "run", "tip-down", "--yes")
    assert code == 0 and "mechanism probe" in output
    assert sum(e["kind"] == "run" for e in entries()) == runs


def test_settings_variant_changes_do_not_reset_the_comparison_ceiling(setup, agents):
    recipe, tricks = settings_screen(setup)
    assert main(setup, "make")[0] == 0
    assert main(setup, "run", "tip-down", "--yes")[0] == 0
    recipe["max_tokens"] = bench.usage(entries())["tokens"]
    setup["recipe"].write_text(json.dumps(recipe))
    tricks["tricks"][0]["settings"]["b"]["effort"] = "xhigh"
    setup["tricks"].write_text(json.dumps(tricks))
    count = len(agents())
    code, said = main(setup, "run", "tip-down", "--yes")
    assert code == 3 and "Comparison incomplete" in said
    assert len(agents()) == count


def test_long_claim_names_freeze_and_charge_previous_treatments():
    recipe = {"name": "article-settings-1-claude"}
    first = {"id": "raise-effort-for-easy-to-miss-cases"}
    other = {"id": "raise-effort-for-easy-to-miss-files"}
    treatment = {"sha256": "a" * 64}
    named = bench.trick_name(recipe, first, treatment)
    previous = bench.trick_name(recipe, first, {"sha256": "b" * 64})
    separate = bench.trick_name(recipe, other, treatment)
    assert bench.experiment.check_name(named) == named
    assert len({named, previous, separate}) == 3
    seen = [{"experiment": e} for e in [previous, separate]]
    names = bench.comparison_experiments(recipe, first, treatment, seen)
    assert {named, previous, bench.plain_name(recipe)} <= names and separate not in names

    # A four-character suffix could already fit where a later eight-character hash cannot.
    borderline = {"id": "b" * (58 - len(recipe["name"]) - 1)}
    old = recipe["name"] + "." + borderline["id"] + "-none"
    assert bench.trick_name(recipe, borderline, {"sha256": None}) == old
    assert old in bench.comparison_experiments(recipe, borderline, treatment, [{"experiment": old}])


def test_material_and_control_reuse_keeps_exact_task_hashes_and_refuses_drift(setup, agents):
    recipe, _ = settings_screen(setup)
    assert main(setup, "make")[0] == 0
    assert main(setup, "run", "tip-down", "--yes")[0] == 0
    original = bench.bench_tasks(recipe)
    before = len(agents())
    reused = json.loads(json.dumps(recipe))
    reused["name"] = "policy-bank"
    reused["controls_experiment"] = bench.plain_name(recipe)
    for spec in reused["sets"]:
        spec["reuse_from"] = recipe["name"]
    setup["recipe"].write_text(json.dumps(reused))
    assert main(setup, "make")[0] == 0
    assert bench.bench_tasks(reused) == original
    assert bench.baseline(reused, entries()) == bench.baseline(recipe, entries())
    code, said = main(setup, "run", "tip-down")
    assert code == 0 and "Missing shared baselines: 0 runs" in said
    assert len(agents()) == before
    # A modified imported spec must not regenerate or rewrite the source bank.
    reused["sets"][0]["seed"] += 1
    setup["recipe"].write_text(json.dumps(reused))
    code, said = main(setup, "make")
    assert code and "changed" in said and len(agents()) == before
    assert bench.bench_tasks(recipe) == original


def test_archive_checks_the_saved_tree_without_enabling_spending(setup, agents):
    recipe = screen_recipe(setup)
    spec = recipe["sets"][0]
    generator = Path(spec["generator"])
    generator.write_text(GENERATOR.replace('"g" * 64',
        '__import__("hashlib").sha256(Path(__file__).read_bytes()).hexdigest()') +
        '\n(a.keys / Path(__file__).name).write_bytes(Path(__file__).read_bytes())\n')
    assert main(setup, "make")[0] == 0
    original = bench.bench_tasks(recipe)
    generator.write_text("# Replacement generator\n")
    assert bench.bench_tasks(recipe, archive=True) == original
    with pytest.raises(bench.BriefbenchError, match="changed"):
        bench.bench_tasks(recipe)
    assert main(setup, "make")[0] != 0
    saved = bench.set_home(recipe, spec) / "keys" / generator.name
    saved.write_text("# Modified copy\n")
    with pytest.raises(bench.BriefbenchError, match="changed"):
        bench.bench_tasks(recipe, archive=True)
    assert not agents()


def test_frozen_checker_source_drift_allows_reports_only(tmp_path, repo):
    source = tmp_path / "source"
    source.mkdir()
    generator = source / "combined_journals.py"
    spec = {"set": "combined-journals/1", "generator": str(generator), "reuse_from": "original"}
    recipe = {"name": "reuse", "screen": {"selection": "declared-kinds"}, "sets": [spec]}
    target = bench.set_home(recipe, spec)
    keys = target / "keys"
    folder = keys / "task"
    folder.mkdir(parents=True)
    names = {"bank.py": "bank.py", "integration_public.py": "integration_public.py",
             "_integration_base.py": "integration_state.py", "_integration_base.json": "integration_state.json"}
    for saved, current in {**names, generator.name: generator.name}.items():
        (source / current).write_bytes(current.encode())
        shutil.copyfile(source / current, keys / saved)
    digest = hashlib.sha256(generator.read_bytes()).hexdigest()
    task = {"format": 1, "id": "task", "set": spec["set"], "type": "code", "repo": str(repo),
            "prompt": "request", "goal": "goal", "check": "unused", "generator_sha256": digest,
            "checker_sha256": digest, "checker_dependencies_sha256": {
                "../" + name: hashlib.sha256((keys / name).read_bytes()).hexdigest() for name in names}}
    (folder / "task.json").write_text(json.dumps(task))
    (keys / "tasks.txt").write_text("task/task.json\n")
    (target / "recipe.json").write_text(json.dumps(bench.material_identity(spec, target, generator)))
    bench.home(recipe).mkdir()
    (bench.home(recipe) / "tasks.txt").write_text(str(folder / "task.json") + "\n")
    original = bench.bench_tasks(recipe)
    for name in names.values():
        path = source / name
        path.write_bytes(b"changed")
        with pytest.raises(bench.BriefbenchError, match="changed"):
            bench.bench_tasks(recipe)
        assert bench.bench_tasks(recipe, archive=True) == original
        path.write_bytes(name.encode())
    (keys / "bank.py").write_bytes(b"changed")
    with pytest.raises(bench.BriefbenchError, match="checker dependency"):
        bench.bench_tasks(recipe, archive=True)


def test_missing_reused_material_is_not_generated(setup):
    recipe = screen_recipe(setup)
    recipe["sets"][0]["reuse_from"] = "missing-bank"
    setup["recipe"].write_text(json.dumps(recipe))
    code, said = main(setup, "make")
    assert code and "will not be generated" in said
    assert not (Path(os.environ["BRIEFBENCH_HOME"]) / "bench/missing-bank").exists()


def test_two_metered_control_failures_leave_no_treatment_to_estimate_or_resume(setup, agents):
    recipe = screen_recipe(setup)
    recipe["sets"] = recipe["sets"][:1]
    recipe["sets"][0]["kinds"] = [kind("up", 1)]
    setup["recipe"].write_text(json.dumps(recipe))
    assert main(setup, "make")[0] == 0
    assert main(setup, "run", "tip", "--yes", "--limit", "1")[0] == 0
    [control] = entries()
    failed = control | {"kind": "failed", "stage": "run"}
    (Path(os.environ["BRIEFBENCH_HOME"]) / "log.jsonl").write_text((json.dumps(failed) + "\n") * 2)
    for mode in ("--plan", "--yes"):
        code, said = main(setup, "run", "tip", mode)
        assert code == 4 and "0/1 completed" in said and "excluded after two failures" in said
        assert "Treatment: 1 run" not in said
    assert len(agents()) == 2


def test_guardrail_counts_work_before_resume_and_never_claims_completion(setup, agents):
    screen_recipe(setup)
    main(setup, "make")
    code, said = main(setup, "run", "tip", "--yes", "--max-tokens", "1")
    assert code == 3 and "Comparison incomplete" in said and len(entries()) == 1
    calls = len(agents())
    assert main(setup, "run", "tip", "--yes", "--max-tokens", "1")[0] == 3
    assert len(agents()) == calls
    assert "Worth a full test" not in main(setup, "board")[1]


def test_changed_materials_or_worker_never_reuse_a_baseline(setup, agents, monkeypatch):
    recipe = screen_recipe(setup)
    main(setup, "make")
    assert main(setup, "run", "tip", "--yes", "--limit", "1")[0] == 0
    calls = len(agents())
    monkeypatch.setenv("FAKE_VERSION", "2.0")
    assert "installed worker changed" in main(setup, "run", "tip", "--yes")[1]
    assert len(agents()) == calls
    monkeypatch.delenv("FAKE_VERSION")
    recipe["sets"][0]["seed"] += 1
    setup["recipe"].write_text(json.dumps(recipe))
    code, said = main(setup, "run", "tip", "--yes")
    assert code and "materials or recipe changed" in said and len(agents()) == calls


def test_board_keeps_flags_and_counts_failed_worker_usage(setup, monkeypatch, tmp_path):
    main(setup, "make")
    main(setup, "plain", "--yes", "--limit", "1")
    path = Path(os.environ["BRIEFBENCH_HOME"]) / "log.jsonl"
    rows = entries()
    rows[0]["arms"]["a"]["looked_outside"] = True
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert "named a folder it must not read" in main(setup, "board")[1]
    spent = bench.usage([{"kind": "failed", "stage": "run", "arms": {"b": {"tokens": 17}},
                          "task": {"headless": [{"tokens": 5}, {"tokens": 7}]}}])
    assert spent["tokens"] == 29 and spent["calls"] == 3
    assert bench.usage([{"kind": "failed", "stage": "run"}])["unknown"] == 1


def test_unknown_usage_needs_an_explicit_acknowledgement_and_stays_unknown():
    rows = [{"experiment": "e", "kind": "failed", "stage": "run", "usage_incomplete": True,
             "task": {"source": {"sha256": "t"}}, "arms": {"b": {"tokens": 10}}}]
    assert not bench.guardrail(rows, ["e"], [{"sha256": "t"}], 100)
    assert bench.guardrail(rows, ["e"], [{"sha256": "t"}], 100, allow_unknown=True)
    assert not bench.guardrail(rows, ["e"], [{"sha256": "t"}], 5, allow_unknown=True)
    assert bench.usage(rows)["unknown"] == 1


@pytest.mark.parametrize("grade", [None, {}, "pass", {"passed":"false"}, {"passed":1}, {"passed":None}])
def test_unusable_grades_are_neither_a_win_nor_a_reason_to_spend(grade):
    tasks = [{"sha256":"t"}]
    valid = {"tokens":5, "check":{"passed":True}}
    invalid = {"tokens":5, "check":grade}
    run = {"experiment":"e", "kind":"run", "task":{"source":tasks[0]}, "arms":{"b":invalid}}
    control = run | {"kind":"aa", "arms":{"a":valid, "b":invalid}}
    for record in (run, control):
        with pytest.raises(bench.BriefbenchError, match="invalid check result"):
            bench.guardrail([record], ["e"], tasks, 100, allow_unknown=True)
        assert bench.guardrail([record], ["another"], tasks, 100)
    with pytest.raises(bench.BriefbenchError, match="invalid check result"):
        bench.compare(tasks, {"t":[valid,invalid]}, {"t":{"arms":{"b":valid}}})
    with pytest.raises(bench.BriefbenchError, match="invalid check result"):
        bench.compare(tasks, {"t":[valid,valid]}, {"t":run})


def test_board_includes_only_matching_shared_controls_and_blocks_unmetered_retry(monkeypatch):
    task = {"sha256": "t", "id": "t", "set": "demo/1", "stratum": "x"}
    kind = {"id": "demo/1:x", "name": "x", "label": "Demo", "work": "coding", "about": "Demo",
            "evaluation": "check", "needs_answers": False}
    recipe = {"name": "report", "worker": {"agent": "fake", "model": "explicit"},
              "controls_experiment": "shared.plain", "screen": {"selection": "declared-kinds"}}
    trick = {"id": "tip", "treatment": "original", "kinds": [kind["id"]], "settings": {"b": {"review": True}}}
    control = {"experiment": "shared.plain", "kind": "aa", "task": {"source": {"sha256": "t"}},
               "arms": {"a": {"tokens": 5, "check": {"passed": False}}, "b": {"tokens": 7, "check": {"passed": True}}}}
    failed = {"experiment": "report.tip-none", "kind": "failed", "stage": "native-review", "arms": {},
              "task": {"source": {"sha256": "t"}, "headless": [{"step": "review-b", "tokens": None}]}}
    unrelated = {"experiment": "shared.plain", "kind": "aa", "task": {"source": {"sha256": "outside"}},
                 "arms": {"a": {"tokens": 999999, "looked_outside": True}, "b": {"tokens": 999999}}}
    monkeypatch.setattr(bench, "entries", lambda: [control, failed, unrelated,
                                                 unrelated | {"experiment": "report.other"}])
    monkeypatch.setattr(bench, "bench_tasks", lambda _, **options: [task])
    monkeypatch.setattr(bench, "kinds", lambda _: [kind])
    monkeypatch.setattr(bench, "frozen", lambda name: {"name": name})
    monkeypatch.setattr(bench, "trick_name", lambda *_: "report.tip-none")
    text = bench.board(recipe, {"tricks": [trick]})
    assert "| Total | 3 | 12 | 1 |" in text
    assert "| shared.plain | 2 | 12 | 0 |" in text
    assert "Unknown usage stops execution" in text and "waits for a retry" not in text
    assert "known subtotals" in text and "999,999" not in text
    assert "named a folder it must not read" not in text
    del control["arms"]["a"]["check"]
    with pytest.raises(bench.BriefbenchError, match="invalid check result"):
        bench.board(recipe, {"tricks": [trick]})


# ----------------------------------------------------------------------------- the repository's own bench

RECIPE, TRICKS = json.loads(bench.RECIPE.read_text()), json.loads(bench.TRICKS.read_text())


def test_every_claim_card_has_one_line_in_the_trick_list():
    cards = sorted(p.stem for p in (ROOT / "claims").glob("*.md") if p.stem != "README")
    ids = [t["id"] for t in TRICKS["tricks"]]
    assert sorted(ids) == cards and len(set(ids)) == len(ids)


def test_each_trick_names_a_treatment_that_is_there_and_kinds_the_recipe_has_or_says_what_it_waits_for():
    known = {k["id"] for k in bench.kinds(RECIPE)}
    for trick in TRICKS["tricks"]:
        assert set(trick["kinds"]) <= known, trick["id"]
        if trick["treatment"]:
            kind, _, where = trick["treatment"].partition(":")
            assert kind in ("snippet", "skill") and (ROOT / where).exists(), trick["id"]
            assert trick["kinds"], trick["id"]                 # its kinds of task are named before it runs
        else:
            assert trick.get("waits"), trick["id"]


def test_the_recipe_names_four_tasks_of_each_kind_from_generators_with_the_same_command_shape():
    seeds = [s["seed"] for s in RECIPE["sets"]]
    assert len(set(seeds)) == len(seeds) and RECIPE["name"] == "bench-2-codex"
    assert RECIPE["worker"] == {"agent": "codex", "model": "gpt-6.1-sol"}
    for s in RECIPE["sets"]:
        generator = ROOT / s["generator"]
        for k in s["kinds"]:
            assert k["tasks"] == 4 and k["flag"].startswith("--") and k["label"] and k["about"]
            if generator.exists():                              # a generator not merged yet waits
                assert f'"{k["flag"]}"' in generator.read_text(encoding="utf-8") or f"'{k['flag']}'" in generator.read_text(encoding="utf-8")


def test_default_recipe_completes_ten_tasks_without_automatic_promotion():
    tasks = [{"set": s["set"], "stratum": k["name"], "id": f"{s['set']}-{k['name']}-{i}"}
             for s in RECIPE["sets"] for k in s["kinds"] for i in range(k["tasks"])]
    assert len(tasks) == 32
    for trick in TRICKS["tricks"]:
        if treatment := bench.treatment_of(trick):
            scope = bench.selected(RECIPE, trick, treatment, tasks)
            assert len(scope) == 10
            expected_source_tasks = sum(k["tasks"] for k in bench.kinds(RECIPE) if k["id"] in trick["kinds"])
            assert sum(bench.kind_of(t) in trick["kinds"] for t in scope) == expected_source_tasks
            assert {t["id"] for t in bench.selected(RECIPE, trick, treatment, list(reversed(tasks)))} == \
                {t["id"] for t in scope}


@pytest.mark.parametrize("replace_prompt", [False, True])
def test_packet_screen_and_claim_specific_headroom(setup, agents, replace_prompt):
    recipe = screen_recipe(setup)
    recipe["sets"] = [recipe["sets"][0]]
    recipe["sets"][0]["kinds"] = [kind("up", 1)]
    generator = Path(recipe["sets"][0]["generator"])
    generator.write_text(GENERATOR.replace('names.append(f"{name}/task.json")',
        '''(a.keys / name / "packet-example.txt").write_text("BRIEF " + name)
        t = a.keys / name / "task.json"
        record = json.loads(t.read_text())
        # Both plain and treatment satisfy the focus check, while plain fails the whole task.
        record.update(check_metrics=["format"], check="echo '{\\"format\\": true}'; " + record["check"])
        t.write_text(json.dumps(record))
        names.append(f"{name}/task.json")'''))
    recipe["tricks"] = str(setup["tricks"])
    setup["recipe"].write_text(json.dumps(recipe))
    trick = {"id": "tip", "packet": "example", "replace_prompt": replace_prompt,
             "scope": ["demo/1:up"], "kinds": ["demo/1:up"],
             "focus": {"demo/1": ["format"]}}
    setup["tricks"].write_text(json.dumps({"tricks": [trick]}))
    code, said = main(setup, "make")
    assert code == 0, said
    code, said = main(setup, "run", "tip", "--plan")
    assert code == 0 and "Estimate only" in said and not agents()
    packet = bench.home(recipe) / "packets/tip.json"
    saved = packet.read_bytes()
    foreign = json.loads(saved)
    foreign["tasks"] = {"f" * 64: "BRIEF other"}
    packet.write_text(json.dumps(foreign))
    assert main(setup, "run", "tip", "--yes")[0] != 0 and not agents()
    packet.write_bytes(saved)
    code, said = main(setup, "run", "tip", "--yes")
    assert code == 0 and "No room on the claim-specific checks" in said, said
    assert "does not establish delivery quality" in said and "bench acceptance" in said
    assert len(agents()) == 2
    code, board = main(setup, "board")
    assert code == 0 and "No room on the claim-specific checks. Treatment skipped." in board
    code, said = main(setup, "run", "tip", "--yes", "--anyway")
    assert code == 0, said
    assert len(agents()) == 3 and main(setup, "run", "tip", "--yes")[0] == 0 and len(agents()) == 3
    row = next(e for e in entries() if e["kind"] == "run")
    assert row["arms"]["b"]["check"]["passed"]
    text = (Path(row["output"]) / "b.prompt.md").read_text()
    expected = "BRIEF up-7-0\n"
    assert text == (expected if replace_prompt else "Make result.txt say what it is\n\n" + expected)
    code, board = main(setup, "board")
    assert code == 0 and "2/2 plain runs and 1/1 treatment runs" in board


def test_adviser_lookup_measures_overhead_and_only_proxies_human_preference():
    sources = bench.campaign().splitlines()
    for source, label, outcome in (("H01", "Limited probe", "limited probe"),
                                   ("I01", "Negative / Costlier (small-N)", "observed loss")):
        row = next(line for line in sources if f"**{source}**" in line)
        assert row.split(" | ")[1] == f"{label} (development_observation × {outcome})"
    comparisons = bench.campaign(view="comparisons").splitlines()
    [shared] = [row for row in comparisons if row.startswith("| adviser-lookup |")]
    assert shared.split(" | ")[1:3] == ["H01, I01", "Negative / Costlier (small-N) (development_observation × observed loss)"]


def test_campaign_covers_the_frozen_queue_and_only_registered_development_entries_are_extra(agents):
    data = bench.read(ROOT / "bench/public-evidence.json")
    rows = [r for a in data["articles"] for r in a["entries"]]
    assert len(rows) == len({r["id"] for r in rows}) == 60
    snapshot = {r["id"] for r in rows}
    development = {row[0] for row in bench.read(ROOT / "bench/article-coverage.json")["sources"] if row[0].startswith("Q")}
    assert "Q09" in development and snapshot.isdisjoint(development)
    assert snapshot | development == bench.maintenance.registry(ROOT)[2].keys()
    assert {r["comparison_id"] for r in rows} == data["comparisons"].keys()
    for c in data["comparisons"].values():
        assert type(c["treatment_ran"]) is bool
        assert c["control_pool_id"] is None or c["control_pool_id"] in data["control_pools"]
        assert c["usage_id"] is None or c["usage_id"] in data["usage"]
    report = bench.campaign()
    assert report == (ROOT / "bench/campaign.md").read_text(encoding="utf-8")
    by_id = {m[1]: line for line in report.splitlines() if (m := re.search(r'\*\*([A-Z]\d+)\*\*', line))}
    for id_, excerpts in {
        "R07": ("Baseline ceiling (untested) (development_observation × baseline ceiling)", "six controls", "never ran"),
        "F03": ("source_claim × effect unknown", "No worker deleted instructions", "| unknown |"),
        "F08": ("incomplete", "1/6 full-grade", "Both Claude suites failed"),
        "F14": ("limited probe", "4/4", "3/8", "added information", "delivery was untested"),
        "F22": ("component measured", "3/3", "0/3", "still open"),
        "I01": ("observed loss", "archived runs", "raised total tokens", "4/4", "raised time"),
        "I02": ("incomplete", "| unknown |"),
        "I03": ("source_claim × effect unknown", "Queued maintainer proposal", "| unknown |"),
    }.items():
        assert all(text in by_id[id_] for text in excerpts)
    comparisons = bench.campaign(view="comparisons")
    assert comparisons.count("| project-convention | F14 |") == 1
    subsets = comparisons.split("## Shared controls")[1]
    assert subsets.count("| opus-two-mechanical | 4 | workers |") == 1
    assert subsets.count("| smaller-mechanical-lookup | 2 | workers |") == 1
    assert len(re.findall(r"^\| [\w-]+ \| \d+ \|", subsets, re.M)) == len(data["run_groups"])
    assert "smaller-worker" in subsets and "held-out-model-choice" in subsets
    c = data["comparisons"]["smaller-worker"]
    assert bench.public_labels(c)[1] == "observed gain" and bench.public_labels(c, "control")[1] == "observed loss"
    assert not agents()


def test_campaign_keeps_source_adoption_scoped_and_shows_local_progress(monkeypatch, tmp_path):
    folder = tmp_path / "bench"
    folder.mkdir()
    shutil.copy(ROOT / "bench/public-evidence.json", folder)
    monkeypatch.setattr(bench, "ROOT", tmp_path)
    public = bench.campaign()
    assert "Overlap with hand-written brief 0.2.1" in public and "Already present" in public
    assert "0 posted tricks have been adopted via Tier 2" in public
    (folder / "campaign-records.json").write_text(json.dumps({"article_bank": "bench/local.json"}))
    (folder / "local.json").write_text(json.dumps({"name": "demo"}))
    monkeypatch.setattr(bench, "entries", lambda: [])
    monkeypatch.setattr(bench, "campaign_batch", lambda recipes, found: ({("demo", "study"): "2/4 complete"}, 2, 2, 100, []))
    assert "2/4 complete" in bench.campaign(include_estimates=True).removeprefix(public)
    assert bench.campaign() == public


def test_source_scopes_select_known_harm_sentinels():
    for name in ["bench-2", "bench-2-codex", "bench-3-codex"]:
        recipe = bench.read(ROOT / "bench" / f"{name}.json")
        tasks = [{"id": k["id"], "set": k["set"], "stratum": k["name"]} for k in bench.kinds(recipe)]
        for k in bench.kinds(recipe):
            selected = bench.selected(recipe, {"kinds": [k["id"]]}, {"kind": "skill"}, tasks)
            assert {"feature-request/1:no-gap", "planted-cause/6:belief-wrong"} <= {t["id"] for t in selected}


def test_preflight_bounds_reachable_wins_and_labels_small_recipes(setup, agents):
    recipe = screen_recipe(setup)
    recipe["sets"] = recipe["sets"][:1]
    recipe["sets"][0]["kinds"] = [kind("up", 2)]
    setup["recipe"].write_text(json.dumps(recipe))
    assert main(setup, "make")[0] == 0
    assert "mechanism probe" in main(setup, "run", "tip", "--plan")[1] and not agents()
    assert "mechanism probe" in main(setup, "board")[1]
    assert all(text not in main(setup, "board")[1] for text in ["Worth a full test", "No clear difference"])
    tasks = [{"sha256": str(i)} for i in range(4)]
    good, bad = {"check": {"passed": True}}, {"check": {"passed": False}}
    assert bench.max_net_wins({}, tasks, {"0": [good, good], "1": [good, bad]}, {}) == 2
    assert bench.max_net_wins({}, tasks, {"0": [good, good]}, {"0": {"arms": {"b": bad}}}) == 2


def test_quality_stopping_bound_matches_every_completion_of_four_partial_tasks():
    # Each task has either no controls or a complete recorded pair, and one or no treatment.
    states = list(itertools.product([None, *itertools.product((False, True), repeat=2)], [None, False, True]))
    possibilities = {}
    for pair, treatment in states:
        possibilities[pair, treatment] = [
            1 if (a,b,c) == (False,False,True) else -1 if (a,b,c) == (True,True,False) else 0
            for a,b,c in itertools.product((False,True), repeat=3)
            if pair in (None,(a,b)) and treatment in (None,c)
        ]
    tasks = [{"sha256":str(i)} for i in range(4)]
    def arm(value):
        return {"check":{"passed":value}}
    for partial in itertools.product(states, repeat=len(tasks)):
        plain = {str(i):list(map(arm,p)) for i,(p,_) in enumerate(partial) if p is not None}
        runs = {str(i):{"arms":{"b":arm(v)}} for i,(_,v) in enumerate(partial) if v is not None}
        best = max(map(sum, itertools.product(*(possibilities[k] for k in partial))))
        assert bench.max_net_wins({}, tasks, plain, runs) == best, partial


def test_worker_environment_is_part_of_shared_control_compatibility(setup, agents):
    recipe = screen_recipe(setup)
    recipe["sets"] = [recipe["sets"][0]]
    recipe["sets"][0]["kinds"] = [kind("up", 1)]
    recipe["tricks"] = str(setup["tricks"])
    tricks = json.loads(setup["tricks"].read_text())
    tricks["tricks"] = [trick for trick in tricks["tricks"] if trick["id"] == "tip"]
    setup["tricks"].write_text(json.dumps(tricks))
    recipe["worker"]["environment"] = "isolated-git/1"
    setup["recipe"].write_text(json.dumps(recipe))
    assert main(setup, "make")[0] == 0
    assert main(setup, "run", "tip", "--yes", "--limit", "1")[0] == 0
    assert len(agents()) == 2
    assert main(setup, "run", "tip", "--yes")[0] == 0
    assert len(agents()) == 3
    assert all(call["env"]["GIT_CONFIG_GLOBAL"] == os.devnull for call in agents())
    control = bench.frozen(bench.plain_name(recipe))
    legacy = {key: value for key, value in control.items() if key != "worker_environment"}
    assert not bench.comparable(control, legacy) and not bench.comparable(legacy, control)
    assert "Reference worker environment profile `isolated-git/1`" in main(setup, "board")[1]

    del recipe["worker"]["environment"]
    setup["recipe"].write_text(json.dumps(recipe))
    result, missing, treatments = bench.campaign_bank(recipe, entries())
    assert result["tip"] == "Frozen reference worker differs from the recipe."
    assert not missing and not treatments
    assert main(setup, "run", "tip", "--yes")[0] == 2
    assert len(agents()) == 3


def test_passing_whole_job_does_not_hide_headroom_on_the_frozen_focus(setup, agents):
    recipe = screen_recipe(setup)
    recipe["sets"] = [recipe["sets"][0]]
    recipe["sets"][0]["kinds"] = [kind("up", 1)]
    recipe["tricks"] = str(setup["tricks"])
    recipe["max_tokens"] = 1000000
    setup["recipe"].write_text(json.dumps(recipe))
    generator = Path(recipe["sets"][0]["generator"])
    generator.write_text(GENERATOR.replace('"check": checks[kind]', '''
            "check_metrics": ["format"],
            "check": "if grep -q brief result.txt; then echo '{\\"format\\": true}'; "
                     "else echo '{\\"format\\": false}'; fi"'''))
    trick = {"id": "tip", "treatment": f"snippet:{setup['tip']}", "scope": ["demo/1:up"], "kinds": ["demo/1:up"],
             "focus": {"demo/1": ["format"]}}
    setup["tricks"].write_text(json.dumps({"tricks": [trick]}))
    assert main(setup, "make")[0] == 0
    assert main(setup, "run", "tip", "--yes", "--limit", "1")[0] == 0
    assert len(agents()) == 2
    state, missing, remaining = bench.campaign_bank(recipe, entries())
    assert state["tip"] == "0/1 treatment runs completed." and not missing and len(remaining) == 1
    assert "No room" not in main(setup, "board")[1]
    assert main(setup, "run", "tip", "--yes")[0] == 0
    assert len(agents()) == 3
    assert "Claim-specific gains 1, losses 0." in main(setup, "board")[1]


def test_reviewed_stop_binds_only_the_recorded_comparison_and_controls(setup, agents):
    recipe = screen_recipe(setup)
    recipe["sets"] = recipe["sets"][:1]
    recipe["sets"][0]["kinds"] = [kind("up", 1)]
    recipe["tricks"] = str(setup["tricks"])
    setup["recipe"].write_text(json.dumps(recipe))
    trick = json.loads(setup["tricks"].read_text())["tricks"][0]
    setup["tricks"].write_text(json.dumps({"tricks": [trick]}))
    assert main(setup, "make")[0] == 0
    assert main(setup, "run", "tip", "--yes", "--limit", "1")[0] == 0
    tasks, treatment, found = bench.bench_tasks(recipe), bench.treatment_of(trick), entries()
    identity = bench.comparison_identity(recipe, trick, treatment, tasks)
    digest = bench.control_review_digest(recipe, trick, treatment, tasks, found)
    assert digest and len(agents()) == 2
    trick["reviewed_stop"] = {"sha256": digest, "record": "docs/review.md"}
    setup["tricks"].write_text(json.dumps({"tricks": [trick]}))
    assert bench.comparison_identity(recipe, trick, treatment, tasks) == identity
    for options in (("--plan",), ("--yes",), ("--anyway", "--yes")):
        code, message = main(setup, "run", "tip", *options)
        assert code == 0 and "Reviewed no-room stop." in message
    assert len(agents()) == 2 and entries() == found
    states, missing, remaining = bench.campaign_bank(recipe, found)
    assert "Reviewed no-room stop." in states["tip"] and not missing and not remaining
    code, board = main(setup, "board")
    assert code == 0 and "Reviewed no-room stop." in board and "0/2" in board
    assert bench.reviewed_stop(recipe, trick, treatment, tasks, []) is None
    new_receipts = [row | {"id": "other trial"} for row in found]
    assert len(bench.campaign_bank(recipe, new_receipts)[2]) == 1
    assert bench.reviewed_stop(recipe, trick, treatment, tasks + [tasks[0] | {"sha256": "other"}], found) is None
    setup["tip"].write_text("BRIEF: a different treatment.\n")
    code, message = main(setup, "run", "tip", "--plan")
    assert code == 0 and "Estimate only" in message and len(agents()) == 2


def test_archived_retail_grader_without_matching_review_blocks_all_estimates(setup, agents):
    recipe = screen_recipe(setup)
    recipe["sets"] = recipe["sets"][:1]
    recipe["sets"][0]["kinds"] = [kind("up", 1)]
    recipe["tricks"] = str(setup["tricks"])
    setup["recipe"].write_text(json.dumps(recipe))
    trick = json.loads(setup["tricks"].read_text())["tricks"][0]
    trick["reviewed_stop"] = {"recovery": "retail-grader-import", "sha256": "0" * 64, "record": "review.md"}
    setup["tricks"].write_text(json.dumps({"tricks": [trick]}))
    generator = Path(recipe["sets"][0]["generator"])
    generator.write_text(GENERATOR.replace('"c" * 64', repr(bench.RETAIL_GRADER_WITHOUT_VENV)))
    assert main(setup, "make")[0] == 0
    for command in (("plain", "--full", "--plan"), ("run", "tip", "--plan"), ("run", "tip", "--yes")):
        code, message = main(setup, *command)
        assert code != 0 and "corrected generator" in message and "Estimate only" not in message
    states, controls, treatments = bench.campaign_bank(recipe, entries())
    assert "corrected generator" in states["tip"] and not controls and not treatments
    assert not agents() and not entries() and bench.frozen(bench.plain_name(recipe)) is None


def test_campaign_counts_shared_controls_once_and_retains_prior_usage_stops(monkeypatch, tmp_path):
    kind = {"id": "demo/1:repair", "needs_answers": False}
    tasks = [{"sha256": identity, "set": "demo/1", "stratum": "repair", "id": identity}
             for identity in ("warm", "cold")]
    open_screen = {"id": "open", "treatment": "original", "kinds": [kind["id"]]}
    a_tricks, b_tricks = tmp_path / "a.json", tmp_path / "b.json"
    a_tricks.write_text(json.dumps({"tricks": [open_screen, open_screen | {"id": "capped"}]}))
    b_tricks.write_text(json.dumps({"tricks": [open_screen, open_screen | {"id": "unknown"}]}))
    recipe = {"name": "a", "worker": {"agent": "codex", "model": "example"}, "timeout_minutes": 5,
              "controls_experiment": "shared.plain", "screen": {"selection": "declared-kinds"},
              "max_tokens": 200, "tricks": str(a_tricks)}
    banks = [recipe, recipe | {"name": "b", "tricks": str(b_tricks)}]
    source = {"source": {"sha256": "warm"}}
    entries = [{"experiment": "shared.plain", "kind": "aa", "task": source,
                "arms": {"a": {"tokens": 40, "check": {"passed": False}}, "b": {"tokens": 60, "check": {"passed": False}}}},
               {"experiment": "a.capped-86753090", "kind": "run", "task": source,
                "arms": {"b": {"tokens": 100, "check": {"passed": True}}}},
               {"experiment": "b.unknown-11223344", "kind": "failed", "task": source, "stage": "run"}]
    monkeypatch.setattr(bench, "bench_tasks", lambda _: tasks)
    monkeypatch.setattr(bench, "kinds", lambda _: [kind])
    monkeypatch.setattr(bench, "frozen", lambda name: {"name": name} if name == "shared.plain" else None)
    monkeypatch.setattr(bench, "same_worker", lambda *_: True)
    monkeypatch.setattr(bench, "home", lambda _: tmp_path)

    states, controls, treatments, tokens, unavailable = bench.campaign_batch(banks, entries)
    assert (controls, treatments, tokens, unavailable) == (2, 4, 300, [])
    assert states["a", "capped"] == "Stopped at the usage ceiling."
    assert states["b", "unknown"] == "Stopped for unknown usage."
    del entries[0]["arms"]["b"]["check"]
    assert bench.campaign_batch(banks, entries)[1:] == (0, 0, 0, ["a", "b"])


def test_shared_pool_excludes_concurrent_runs(setup, agents):
    recipe = screen_recipe(setup)
    with bench.exclusive_bank(recipe):
        code, message = main(setup, "make")
    assert code != 0 and "using this control pool" in message and not agents()
    assert main(setup, "make")[0] == 0


def test_packet_binds_literal_text_to_exact_task_bytes(tmp_path):
    path = tmp_path / "packet.json"
    rows = {"a" * 64: "First public example", "b" * 64: "Another example"}
    encoded = json.dumps({"format": "prompt-packet/1", "tasks": rows})
    path.write_text(encoded)
    t = bench.treatments.parse(f"packet:{path}", {}, tmp_path)
    for key, text in rows.items():
        assert bench.treatments.packet_text(t, {"sha256": key}) == text
    with pytest.raises(bench.BriefbenchError, match="no entry"):
        bench.treatments.packet_text(t, {"sha256": "c" * 64})
    path.write_text(encoded.replace("Another example", "Changed"))
    with pytest.raises(bench.BriefbenchError, match="changed"):
        bench.treatments.packet_text(t, {"sha256": "a" * 64})
    path.write_text(encoded.replace("b" * 64, "a" * 64))
    with pytest.raises(bench.BriefbenchError, match="Invalid prompt packet"):
        bench.treatments.parse(f"packet:{path}", {}, tmp_path)

def test_futility_keeps_missing_controls_in_plan_and_run(setup, agents):
    recipe = screen_recipe(setup)
    recipe["sets"] = [recipe["sets"][0] | {"kinds": [kind("down", 3)]}]
    recipe["tricks"] = str(setup["tricks"])
    setup["recipe"].write_text(json.dumps(recipe))
    setup["tricks"].write_text(json.dumps({"tricks": [json.loads(setup["tricks"].read_text())["tricks"][1]]}))
    assert main(setup, "make")[0] == 0
    assert main(setup, "run", "tip-down", "--yes", "--limit", "1")[0] == 0
    states, missing, remaining = bench.campaign_bank(recipe, entries())
    assert len(missing) == 2 and not remaining and "mechanism probe" in states["tip-down"]
    code, preview = main(setup, "run", "tip-down", "--plan")
    assert code == 0 and "Missing shared baselines: 4 runs" in preview and "Treatment: 0 runs" in preview
    assert len(agents()) == 2
    assert main(setup, "run", "tip-down", "--yes")[0] == 0
    assert len(agents()) == 6 and len([r for r in entries() if r["kind"] == "aa"]) == 3


def test_invalid_bank_does_not_hide_healthy_estimates(monkeypatch):
    def load(recipe):
        if recipe["name"] == "stale":
            raise bench.BriefbenchError("old keys")
        return ["good"]
    monkeypatch.setattr(bench, "bench_tasks", load)
    monkeypatch.setattr(bench, "campaign_bank", lambda r, f, t: ({"ok": t[0]}, {"task": 200}, {}))
    banks = [dict(name=n, worker={}, timeout_minutes=5) for n in ("stale", "current")]
    states, controls, treated, tokens, unavailable = bench.campaign_batch(banks, [])
    assert (controls, treated, tokens, unavailable) == (2, 0, 200, ["stale"])
    assert states["current", "ok"] == "good" and "verify" in states["stale", "materials"]
