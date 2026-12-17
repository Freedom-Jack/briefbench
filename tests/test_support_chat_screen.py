"""Exercise the chat workflow through the bench and inspect its private review records."""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import runpy
import shlex
import sys

import pytest

from briefbench import cli, presets
from briefbench.errors import ConfigError

ROOT = Path(__file__).resolve().parents[1]
RECIPE = ROOT / "bench/article-support-chat-1-claude.json"
BENCH = runpy.run_path(str(ROOT / "scripts/bench.py"))
SCREEN = runpy.run_path(str(ROOT / "scripts/support_chat_screen.py"))
SCRIPT = runpy.run_path(str(ROOT / "tests/test_support_chat_capture.py"))["STUB"]


@pytest.fixture
def local_chat(tmp_path, monkeypatch):
    fake = tmp_path / "fake.py"
    fake.write_text(SCRIPT)
    executable = tmp_path / "fixture"
    executable.write_text("#!/bin/sh\nexec " + shlex.join([sys.executable, str(fake)]) + ' "$@"\n')
    executable.chmod(0o700)
    agent = presets.AGENTS["claude-code"]
    monkeypatch.setitem(presets.AGENTS, agent.name, replace(agent, commands=(str(executable),)))

    def bench(*args):
        return BENCH["main"](["--bench", str(RECIPE), "chat", *args])

    assert BENCH["main"](["--bench", str(RECIPE), "make"]) == 0
    recipe = BENCH["read"](RECIPE)
    study = SCREEN["Study"](recipe, BENCH["bench_tasks"](recipe), os.environ)
    return bench, study


def test_archived_chat_keeps_only_its_board_and_usage(local_chat, monkeypatch):
    _, study = local_chat
    monkeypatch.setattr(cli, "_ready", lambda *_: pytest.fail("archived study must stay offline"))
    study.freeze(create=True)
    path = study.home / study.filename
    original = study.protocol | {"orchestration_sha256":"4516dbff1203f00e36dd5bab55e8a3bb9e3d1a298cbf5f30bc11138c178e5921"}
    path.write_text(json.dumps(original))
    def board():
        return SCREEN["board"](study.recipe, list(study.pairs.values())[::2], os.environ, BENCH["usage"])
    assert "archived protocol, read only" in board()
    assert study.counts(("O04",),150000)[1:] == (0,0,0)
    with pytest.raises(ConfigError,match="frozen protocol"):
        study.approve(dict(reviewer="Reviewer",accepted=True,protocol_sha256=study.protocol_hash))
    assert not study.records() and json.loads(path.read_bytes())==original
    for changed in (dict(limit=1), dict(orchestration_sha256="0"*64)):
        path.write_text(json.dumps(original | changed))
        with pytest.raises(ConfigError,match="frozen protocol"):
            board()


def receipt(path, reviewer):
    packet = SCREEN["read"](path)
    assert all(set(sample) == {"case", "turns"} for sample in packet["samples"].values())
    assert all(set(turn) == {"turn", "reply"} for sample in packet["samples"].values() for turn in sample["turns"])
    return {"packet_sha256": packet["packet_sha256"], "reviewer": reviewer,
            "grades": {label: {criterion: [True] * 3 for criterion in packet["criteria"]}
                       for label in packet["samples"]}}


def test_plan_deduplicates_controls_and_approval_is_required(local_chat, capsys, monkeypatch):
    bench, study = local_chat

    def no_login(*_):
        pytest.fail("estimate or unsigned protocol reached a worker login")

    monkeypatch.setattr(cli, "_ready", no_login)
    assert bench("capture", "all", "--plan") == 0
    output = capsys.readouterr().out
    assert "18 shared neutral turns and 72 treatment turns" in output and "13,500,000" in output
    assert "verified private source excerpt required" in output
    assert bench("capture", "L01", "--plan") == 0
    assert "18 shared neutral turns and 18 treatment turns" in capsys.readouterr().out
    assert not study.records()
    assert bench("capture", "O04", "--yes") == 2
    assert "protocol approval required" in capsys.readouterr().err


@pytest.mark.parametrize("ceiling", [True, False])
def test_chat_capture_blind_review_and_shared_role_gate(local_chat, tmp_path, ceiling):
    bench, study = local_chat
    file = tmp_path / "receipt.json"
    file.write_text(json.dumps({"protocol_sha256": study.protocol_hash, "reviewer": "Rubric Reviewer", "accepted": True}))
    assert bench("approve", "--file", str(file)) == 0
    assert bench("capture", "O04", "--yes") == 0
    stages, shared, treatment, _ = study.counts(("X01",), 150000)
    assert (shared, treatment) == (0, 18) and stages["X01"] == "blind neutral review required"
    assert bench("capture", "X01", "--yes") == 2
    assert bench("packet", "O04") == 0
    o04, mapped = study.packet("O04")
    assert len(mapped) == 12
    file.write_text(json.dumps(receipt(o04, "Blind Comparison Reviewer")))
    assert bench("record", "O04", "--file", str(file)) == 0
    assert "| O04 | 0 | 0 | 6 | 0 |" in SCREEN["board"](study.recipe, list(study.pairs.values())[::2], os.environ, BENCH["usage"])

    assert bench("packet", "X01", "--phase", "controls") == 0
    controls, mapping = study.packet("controls")
    vote = receipt(controls, "Neutral Reviewer")
    if not ceiling:
        label = next(label for label, slot in mapping.items() if study.pairs[slot[0]]["stratum"] == "outlet")
        vote["grades"][label]["usefulness"][1] = False
    file.write_text(json.dumps(vote))
    assert bench("record", "X01", "--phase", "controls", "--file", str(file)) == 0
    if ceiling:
        stages, shared, treatment, _ = study.counts(("X01",), 150000)
        assert (shared, treatment) == (0, 0) and stages["X01"].startswith("no room")
        assert bench("capture", "X01", "--yes") == 2
        assert BENCH["usage"](study.records())["calls"] == 36
    else:
        assert bench("capture", "X01", "--yes") == 0
        role, _ = study.packet("X01")
        file.write_text(json.dumps(receipt(role, "Neutral Reviewer")))
        assert bench("record", "X01", "--file", str(file)) == 2
        file.write_text(json.dumps(receipt(role, "Second Support Reviewer")))
        assert bench("record", "X01", "--file", str(file)) == 0
        assert BENCH["usage"](study.records())["calls"] == 54

    slot = next(iter(mapped.values()))
    transcript = study.home / "captures" / slot[0] / slot[1] / "transcript.json"
    transcript.write_text("[]")
    with pytest.raises(ConfigError, match="changed after capture"):
        study.packet("O04")


def test_settling_rule_uses_only_the_pinned_excerpt(local_chat, monkeypatch):
    _, original = local_chat
    module = SCREEN["Study"].__init__.__globals__
    line = "A local source fixture for the settling rule."
    monkeypatch.setitem(module, "O03_SOURCE_SHA256", hashlib.sha256(line.encode()).hexdigest())
    prompt = SCREEN["NEUTRAL"] + "\n\n" + line
    monkeypatch.setitem(module, "O03_SYSTEM_SHA256", hashlib.sha256(prompt.encode()).hexdigest())
    study = SCREEN["Study"](original.recipe, list(original.pairs.values())[::2], os.environ)
    study.source.write_text("modified material")
    assert not study.source_ready()
    study.approve({"protocol_sha256": study.protocol_hash, "reviewer": "Rubric Reviewer", "accepted": True})
    assert study.state()[0]["O03"] == "verified private source excerpt required"
    study.source.write_text(line)
    study.capture("O03")
    captured = [row for row in study.records() if row["kind"] == "workflow-chat-capture"]
    assert len(captured) == 12
    assert all(row["system_sha256"] == study.protocol["system_prompts"][row["side"]] for row in captured)
    path, _ = study.packet("O03")
    study.review("O03", receipt(path, "Blind Support Reviewer"))
    rendered = SCREEN["board"](study.recipe, list(study.pairs.values())[::2], os.environ, BENCH["usage"])
    assert "new fact 2/2 → 2/2, explicit correction 2/2 → 2/2" in rendered


@pytest.mark.parametrize("has_room", [False, True])
def test_controlled_language_reuses_controls_and_reviews_terms_separately(local_chat, tmp_path, has_room):
    bench, study = local_chat
    file = tmp_path / "review.json"
    study.approve({"protocol_sha256": study.protocol_hash, "reviewer": "Protocol reviewer", "accepted": True})
    study.capture("O04")
    o04, _ = study.packet("O04")
    study.review("O04", receipt(o04, "Earlier chat reviewer"))
    assert study.counts(("L01",), 150000)[1:] == (0, 18, 2700000)
    assert bench("capture", "L01", "--yes") == 2
    assert bench("packet", "L01", "--phase", "controls") == 0
    controls, mapping = study.packet("L01-controls")
    assert "acknowledgment" in SCREEN["read"](controls)["term_distinctions"]["support-damage"]
    vote = receipt(controls, "Control reviewer")
    target = next(label for label, (pair, _) in mapping.items() if study.pairs[pair]["stratum"] == "damage")
    vote["grades"][target]["accuracy"][0] = False
    vote["grades"][target]["terminology"][2] = not has_room
    file.write_text(json.dumps(vote))
    assert bench("record", "L01", "--phase", "controls", "--file", str(file)) == 0
    if not has_room:
        assert study.counts(("L01",), 150000)[1:] == (0, 0, 0)
        assert bench("capture", "L01", "--yes") == 2
        assert BENCH["usage"](study.records())["calls"] == 36
        return

    assert bench("capture", "L01", "--yes") == 0
    treatment_prompt = SCREEN["NEUTRAL"] + "\n\n" + (ROOT / "snippets/controlled-language.md").read_text().strip()
    treatment_captures = [row for row in study.records() if row["kind"] == "workflow-chat-capture"
                          and row["side"] == "controlled-language"]
    assert len(treatment_captures) == 6 and all(row["system_sha256"] == hashlib.sha256(treatment_prompt.encode()).hexdigest()
                                               for row in treatment_captures)
    mixed, labels = study.packet("L01")
    for earlier in ("Control reviewer", "Earlier chat reviewer"):
        file.write_text(json.dumps(receipt(mixed, earlier)))
        assert bench("record", "L01", "--file", str(file)) == 2
    grades = receipt(mixed, "Independent reviewer")
    treatment = next(label for label, (_, side) in labels.items() if side == "controlled-language")
    grades["grades"][treatment]["terminology"][1] = False
    file.write_text(json.dumps(grades))
    assert bench("record", "L01", "--file", str(file)) == 0
    assert BENCH["usage"](study.records())["calls"] == 54
    rendered = SCREEN["board"](study.recipe, list(study.pairs.values())[::2], os.environ, BENCH["usage"])
    assert "| L01 | 0 | 1 | 5 | 0 |" in rendered
    assert "| terminology | 18 | 17 |" in rendered
    assert "approximate sentences" in rendered
