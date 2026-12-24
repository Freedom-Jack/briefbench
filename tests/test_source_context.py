"""Local parser and source attribution checks using invented passages only."""
import io
import json
import os
from pathlib import Path

import pytest

from briefbench import cli, intake, log, maintenance


def test_section_inheritance_overrides_and_sibling_boundaries():
    text = """---
name: demo
---
# When acceptance criteria are unclear
## Planning
1. Ask the user for clarification.
2. List acceptance criteria.
### Examples
- For repairs, show the command output.
## Review
* Check business rules.
# Other tips
* Cite original sources."""
    ask, define, override, review, other = intake.extract(text)
    for row in ask, define, review:
        assert row["condition"] == "When acceptance criteria are unclear"
        assert row["condition_origin"] == "Explicit"
        assert row["context"][0]["line"] == 4
    assert ask["kind"] == "clarification"
    assert override["condition"] == "For repairs"
    assert override["instruction"] == "show the command output."
    assert [p["kind"] for p in override["context"]] == ["heading"] * 3 + ["inline", "advice"]
    assert [p["line"] for p in review["context"]] == [4, 10, 11]
    assert other["condition"] == "unspecified" and other["condition_origin"] is None
    for row in ask, define, override, review, other:
        assert all(p["text"] in text.splitlines()[p["line"] - 1] for p in row["context"])


def test_cross_paragraph_explanation_and_exclusion_are_separate_from_the_action():
    text = """# 验收
当需求不明确时：

不适用于已写明验收规则的常规任务。

例如上次上线时没有定义哪些订单需要计入。
因为客户说的订单数量可能不含退货。

- 先问用户。
- 列出业务规则。
这样可以减少误解。
"""
    a, b = intake.extract(text)
    for row in a, b:
        assert row["condition"] == "当需求不明确时"
        assert row["condition_origin"] == "Explicit"
        assert [p["kind"] for p in row["context"][:5]] == [
            "heading", "paragraph", "exclusion", "example", "explanation"]
    assert b["instruction"] == "列出业务规则。"
    assert b["context"][-1]["text"] == "这样可以减少误解。"


@pytest.mark.parametrize("story,advice", [
    ("For example, I once missed the refund policy.", "Ask for clarification."),
    ("我曾遇到一份没有写明交付期限的需求。", "先问用户。"),
    ("The acceptance criteria are ambiguous.", "List acceptance criteria."),
    ("验收标准不明确。", "列出验收标准。"),
])
def test_a_case_is_a_clue_and_never_an_explicit_author_condition(story, advice):
    row, = intake.extract(f"{story}\n\n- {advice}")
    assert row["condition_origin"] == "Inferred" and row["condition"] in story
    assert row["instruction"] == row["quote"] == advice


def test_setext_titles_and_fenced_prompts_do_not_leak_scope():
    text = """For decision reports
===
~~~text
# For routine work
If unsure, ask me.
~~~
- Present the pros and cons.
Miscellaneous
===
- Give examples."""
    prompt, report, other = intake.extract(text)
    assert prompt["condition"] == "If unsure"
    assert report["condition"] == "For decision reports"
    assert other["condition"] == "unspecified"


@pytest.fixture
def offline(tmp_path, agents, monkeypatch):
    monkeypatch.setattr(maintenance, "ROOT", Path(__file__).resolve().parents[1])
    path = tmp_path / "review.json"

    def preview(doc, *extra, error=False):
        path.write_text(json.dumps(dict(url="https://example.org/acceptance", **doc)), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        mode = [] if "--pick" in extra else ["--inventory"]
        code = cli.run(["bench", "article", str(path), *extra, *mode, "--json"], stdout=out, stderr=err)
        assert not agents()
        if error:
            assert code and not out.getvalue()
            return err.getvalue()
        assert not code, err.getvalue()
        return json.loads(out.getvalue())
    return preview


def test_source_context_round_trip_is_private_and_idempotent(offline):
    doc = dict(text="For example, I once missed the private price list.\n\n- Cite original sources.")
    first = offline(doc, "--save")
    assert first == offline(doc, "--save")
    assert first["intake"] == maintenance.catalog(os.environ)
    row, = first["intake"]["claims"].values()
    source, = row["sources"]
    assert row["condition_origin"] == source["condition_origin"] == "Inferred"
    assert row["route"] == "review condition" and not first["cold_controls"]
    assert [(p["line"], p["kind"]) for p in source["context"]] == [(1, "example"), (3, "advice")]
    assert "private price list" not in json.dumps(first)
    stored, = (log.data_dir(os.environ) / "maintenance").glob("source-*.json")
    assert json.loads(stored.read_bytes())["candidates"] == intake.extract(doc["text"])


def test_a_local_condition_does_not_merge_distinct_parent_scopes(offline):
    text = "\n".join(f"## For {topic} reports\n- When in doubt, cite the source."
                     for topic in ("routine", "decision"))
    report = offline(dict(text=text))
    assert len({r["comparison"] for r in report["candidates"]}) == 2
    assert len(report["intake"]["claims"]) == 2
    assert {r["route"] for r in report["intake"]["claims"].values()} == {"review condition"}
    assert not report["cold_controls"]


def test_hypotheses_stay_separate_and_cannot_open_a_control_plan(offline):
    words = "Ask the user for missing project context."
    condition = "When the project default is missing"
    candidate = dict(quote=words, instruction=words, condition=condition, kind="clarification", effect="project-context")
    draft = dict(text=condition+"\n"+words, candidates=[candidate | dict(condition_origin=k)
                 for k in ("Exploratory", "Inferred", "Explicit")])
    report = offline(draft)
    assert {c["condition_origin"] for c in report["intake"]["claims"].values()} == {"Exploratory", "Inferred", "Explicit"}
    assert all(not c["coverage"] for c in report["candidates"][:2])
    assert all(set(g["for"]) <= {3} for g in report["cold_controls"])
    for i in (1, 2):
        assert "condition needs review" in offline(draft, "--pick", str(i), "--plan", error=True)
    draft["text"] = words
    assert "verbatim" in offline(draft, "--save", error=True)
    assert not list(log.data_dir(os.environ).rglob("source-*.json"))
