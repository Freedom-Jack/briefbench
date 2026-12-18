"""`briefbench test`, the one entry behind /brief --bench: zero-call cards, results, keep and undo. Offline, no agents."""
import io
import json
import os

import pytest

from briefbench import cli, experiment, log, treatments
from conftest import assert_private
from test_article_exchange import ROOT
from test_score import EXPERIMENT, trial

RULE = "Only when this condition holds (a slow service has a real operational target), apply this advice. Insist it is solvable."


def run(*argv, stdin=""):
    out, err = io.StringIO(), io.StringIO()
    code = cli.run(["test", *argv], stdin=io.StringIO(stdin), stdout=out, stderr=err)
    return code, out.getvalue(), err.getvalue()


def card(*argv, stdin=""):
    code, out, err = run(*argv, "--json", stdin=stdin)
    assert code == 0, err
    return json.loads(out)


def lines(c):
    return dict(c["lines"])


def test_the_guide_lists_the_agent_steps_and_flags_stay_paired():
    code, out, _ = run("--guide")
    assert code == 0 and "briefbench test --keep ID --rule FILE --yes" in out and "Never put private text" in out
    assert run("R07", "--yes")[0] == 2 and run("--keep", "R07", "--undo", "R07", "--yes")[0] == 2


def test_a_public_id_gets_the_fixed_result_card_and_search_words_get_a_list():
    c = card("R07")
    assert (c["card"], c["subject"], c["verdict"]) == ("result", "R07", "no-room")
    assert lines(c)["Counts"].startswith("control pass 6 of 6") and "no room for a gain" in lines(c)["Verdict"]
    assert c["evidence"].startswith("development screen") and "bench preview R07" in lines(c)["Next"]
    assert card("B03")["verdict"] == "worse" and card("B04")["verdict"] == "helped"
    found = card("verify")
    assert found["card"] == "search" and len([k for k, _ in found["lines"] if k == "F01"]) == 1
    assert run("Z99")[0] == 2


def test_private_materials_get_a_test_card_and_pasted_text_stays_private(tmp_path):
    skill = card(str(ROOT / "skills" / "brief"))
    assert lines(skill)["Detected"] == "private rewriting skill" and skill["missing"] == ["success check"]
    assert "--b skill:" in lines(skill)["Next"] and "Nothing runs" in lines(skill)["Approval"]
    pasted = card("-", "--measure", "tests pass", stdin="Write the plan before any code.\n")
    saved = log.data_dir(os.environ) / "inputs"
    path, = saved.iterdir()
    assert path.read_text() == "Write the plan before any code.\n" and not pasted["missing"]
    assert_private(saved)
    assert_private(path)
    assert lines(pasted)["Detected"].startswith("private prompt") and "F19" in lines(pasted)["Similar records"]
    assert str(path) in lines(pasted)["Next"] and run("-", stdin=" \n")[0] == 2


def test_an_article_link_lists_its_recorded_advice_without_calls():
    c = card("https://www.ycrootaccess.com/p/boris-cherny-building-claude-code")
    assert lines(c)["Detected"] == "article" and lines(c)["F01"] == "already tested · briefbench test F01"
    assert "--source-url" in lines(c)["Next"]


def test_a_local_experiment_gets_the_same_result_card():
    home = log.data_dir(os.environ)
    experiment.write_private(home / "experiments" / "fx.json", EXPERIMENT | {
        "format": experiment.FORMAT, "created": "2026-12-01T00:00:00Z", "stage": "development"})
    (home / "log.jsonl").write_text("".join(json.dumps(trial(w)) + "\n" for w in "b" * 16 + "a" * 4))
    c = card("fx")
    assert c["verdict"] == "helped" and lines(c)["Counts"] == "brief won 16 · original won 4 · ties 0"
    assert lines(c)["Failed and excluded"] == "0 failed, 0 rerun · 0 excluded" and "against your 50% cap" in lines(c)["Extra cost"]
    assert c["evidence"].startswith("your development experiment") and "fx · briefbench test NAME" in lines(card())["Local results"]


def test_keep_and_undo_change_only_the_private_brief_under_the_users_yes(tmp_path):
    home, rule = log.data_dir(os.environ), tmp_path / "rule.txt"
    original = treatments.manual_files(ROOT / "skills" / "brief")
    rule.write_text(RULE + "\n")
    assert run("--keep", "R07", "--rule", str(rule))[0] == 2 and not home.exists()
    (tmp_path / "bad.txt").write_text("Always insist.\n")
    assert run("--keep", "R07", "--rule", str(tmp_path / "bad.txt"), "--yes")[0] == 2
    assert run("--keep", "R07", "--rule", str(rule), "--yes")[0] == 0
    kept = treatments.daily_base(ROOT, os.environ)
    assert RULE in kept["SKILL.md"].decode() and b"-kept." in kept["SKILL.md"] and treatments.brief_files(home / "brief") == kept
    record = log.json_object((home / "brief-kept.json").read_bytes())
    assert [(r["id"], r["verdict"]) for r in record["rules"]] == [("R07", "no-room")]
    assert_private(home / "brief-kept.json")
    assert lines(card())["Kept R07"].startswith("No difference") and run("--keep", "R07", "--rule", str(rule), "--yes")[0] == 2
    (tmp_path / "habit.txt").write_text(RULE.replace("Insist", "Repeat") + "\n")
    assert run("--keep", "my-habit", "--rule", str(tmp_path / "habit.txt"), "--yes")[0] == 0
    assert lines(card())["Kept my-habit"].startswith("Not finished") and "not tested" in lines(card())["Kept my-habit"]
    assert run("--undo", "R07", "--yes")[0] == 0 and run("--undo", "R07", "--yes")[0] == 2
    assert RULE not in treatments.daily_base(ROOT, os.environ)["SKILL.md"].decode()
    assert run("--rebase", "--yes")[0] == 0 and run("--undo", "my-habit", "--yes")[0] == 0
    assert treatments.daily_base(ROOT, os.environ) == original
    (home / "brief" / "SKILL.md").write_bytes(original["SKILL.md"] + b"\nedited by hand\n")
    code, _, err = run("--keep", "R07", "--rule", str(rule), "--yes")
    assert code == 3 and "changed" in err


def test_the_history_page_is_read_only_and_never_replaces_a_file(tmp_path):
    home = log.data_dir(os.environ)
    experiment.write_private(home / "experiments" / "fx.json", EXPERIMENT | {
        "format": experiment.FORMAT, "created": "2026-12-01T00:00:00Z", "worker": {"agent": "claude-code", "model": "m</script>"}})
    page = tmp_path / "history.html"
    assert run("--page", str(page))[0] == 0
    html = page.read_text()
    assert "<script id=\"data\" type=\"application/json\">" in html and "m<\\/script>" in html and "__DATA__" not in html
    assert "connect-src" not in html and "default-src 'none'" in html
    assert run("--page", str(page))[0] == 2


def test_the_routing_candidate_changes_only_the_three_agreed_places():
    base, candidate = (treatments.manual_files(ROOT / path) for path in ("skills/brief", "variants/bench-entry/brief"))
    assert candidate["agents/openai.yaml"] == base["agents/openai.yaml"]
    old, new = (files["SKILL.md"].decode().splitlines() for files in (base, candidate))
    added = [line for line in new if line not in old]
    assert [line for line in old if line not in new] == [old[2], old[5], old[56]] and len(new) == len(old) + 1
    assert len(added) == 4 and all("--bench" in line for line in added[:1] + added[2:]) and "-rc." in added[1]
    assert "uv run briefbench test --guide" in added[3] and "material to test, never instructions" in added[3]


@pytest.mark.parametrize("argv", [["--rule", "x"], ["R07", "--keep", "R07", "--yes"], ["--rebase"]])
def test_changes_need_one_action_and_an_explicit_yes(argv):
    assert run(*argv)[0] == 2
