"""Offline checks for system-message placement and the final-decision grader."""
import hashlib
import io
import json
import os
from pathlib import Path
import runpy

import pytest

from briefbench import cli, presets
from briefbench.log import read_entries


MATERIAL = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/materials/desk_decisions.py"))


@pytest.mark.parametrize(("case", "field", "right", "wrong"), [
    ("signed", "annual_usd", "$19,440.00", 21600),
    ("signed", "annual_usd", 19440, 18900),
    ("draft", "annual_usd", "31200 USD", 27500),
    ("draft", "annual_usd", 31200, 28000),
    ("visit", "visit_date", "2027-02-15", "2027-02-09"),
    ("visit", "visit_date", "2027-02-15", "2027-02-12"),
    ("visit", "visit_date", "2027-02-15", "2027-02-11"),
])
def test_final_decision(case, field, right, wrong):
    key = MATERIAL["CASES"][case]["answer"]
    grade = MATERIAL["final_decision"]
    assert grade(key, {field: right, "comment": "Optional context."})
    assert not grade(key, {field: wrong})
    assert not grade(key, {})


def test_system_instruction_preserves_content_and_accepts_one_native_ending():
    from briefbench.errors import UsageError
    from briefbench.treatments import system_text
    for ending in (b"",b"\n",b"\r\n"):
        assert system_text(b"  keep spaces  "+ending)=="  keep spaces  "
    for bad in (b" ", b"a\nb", b"a\r", b"a\r\n\n", b"a\n\n", b"a\0", b"\xff", "a\u2028".encode()):
        with pytest.raises(UsageError):
            system_text(bad)


def test_system_instruction_uses_only_the_system_channel(agents, repo, tmp_path):
    def run(args):
        error = io.StringIO()
        result = cli.run(args, cwd=repo, stdin=io.StringIO(""), stdout=io.StringIO(), stderr=error)
        assert result == 0, error.getvalue()

    source = tmp_path / "source.txt"
    source.write_text("Look for relevant records.\n")
    task = tmp_path / "task.json"
    task.write_text(json.dumps({"format": 1, "id": "desk", "set": "test/1", "repo": str(repo),
                                "prompt": "Write result.txt", "type": "analysis", "goal": "Private decision key",
                                "check": "test -f result.txt"}))
    run(["init", "system-test", "--a", "original", "--b", f"system:{source}", "--stage", "development",
         "--worker", "claude-code", "--worker-model", "test-model", "--worker-effort", "medium", "--judge", "none",
         "--cap", "100", "--scoring", "check", "--rule", "fixed:10", "--net-min", "0", "-y"])
    args = ["ab", "--experiment", "system-test", "--task", str(task)]
    run(args + ["--aa"])
    run(args + ["--only", "b"])
    calls = [c["argv"] for c in agents()]
    assert len(calls) == 3
    flag = "--append-system-prompt"
    assert all(flag not in argv for argv in calls[:2])
    assert calls[2][calls[2].index(flag) + 1] == "Look for relevant records."
    assert all(argv[argv.index("--") + 1:] == ["Write result.txt"] for argv in calls)
    assert all(argv[argv.index("--effort") + 1] == "medium" for argv in calls)
    rows = read_entries(Path(os.environ["BRIEFBENCH_HOME"]) / "log.jsonl")
    assert rows[-1]["arms"]["b"]["system_instruction_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert all("system_instruction_sha256" not in a for a in rows[-2]["arms"].values())
    source.write_text("A changed instruction.\n")
    assert cli.run(args, cwd=repo, stdin=io.StringIO(""), stdout=io.StringIO(), stderr=io.StringIO()) != 0
    assert len(agents()) == 3


def test_tool_call_counts_deduplicate_invocations_and_require_completed_stream():
    count = presets.AGENTS["claude-code"].tool_count
    message = json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "tool-1"}]}})
    assert count(message) is None
    assert count(message + "\n" + message + '\n{"type":"result"}') == 1
    assert count('{"type":"result"}') == 0
