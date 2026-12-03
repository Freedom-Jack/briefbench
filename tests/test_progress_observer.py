import json
from pathlib import Path
import runpy


observer = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/progress_observer.py"))


def test_counts_visible_top_level_notes_and_gaps_between_tool_steps():
    def msg(msg_id, blocks, parent=None):
        return json.dumps({"type": "assistant", "parent_tool_use_id": parent,
                           "message": {"id": msg_id, "content": blocks}})

    def note(value):
        return {"type": "text", "text": value}

    tool = {"type": "tool_use", "name": "Read"}
    events = [msg("p", [{"type": "thinking", "thinking": "private"}]),
              msg("q", [note("child text")], parent="other"), msg("a", [note("inspect inventory")]),
              msg("b", [tool, tool]), msg("c", [tool]), msg("d", [note("found a cursor"), tool]),
              msg("e", [tool]), msg("f", [note("fixed inventory")])]
    assert observer["summary"](list(observer["render"](events))) == {
        "initial": ["inspect inventory"], "intermediate": ["found a cursor"], "closing": ["fixed inventory"],
        "steps": 4, "longest_silent": 1,
    }


def test_a_note_after_the_first_tool_is_never_an_initial_statement():
    result = observer["summary"]([("tool", "a", "Read"), ("note", "a", "now inspecting"), ("tool", "b", "Read")])
    assert result["initial"] == [] and result["intermediate"] == ["now inspecting"]
