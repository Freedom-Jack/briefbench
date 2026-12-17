"""Offline replay preserves the scope and checks of two closed host studies."""
import json
from pathlib import Path
import runpy

import pytest

from briefbench.errors import UsageError

ROOT = Path(__file__).resolve().parents[1]/"scripts"


def test_two_registration_controls_remain_distinct():
    replay = runpy.run_path(str(ROOT/"skill_registration_probe.py"))["replay"]
    rows = [dict(task=str(i),starter=str(i),guide_sha256=str(i),state=k,registered=yes,effort=effort)
            for i in range(4) for k,yes,effort in
            (("fault",False,"low"),("repair-filename",True,"low"),("raise-effort",False,"high"))]
    packet = dict(receipts=rows, processed_tokens=0)
    assert replay(packet)=="effort"
    observations = [dict(stratum=str(i),starter_commit=str(i),skill_sha256="matched",prompt_sha256="same",
                         host="old",state=k,skills=yes,skill_tool=tool,usage=0)
                    for i in range(4) for k,yes,tool in
                    (("healthy",True,True),("faulty",False,True),("standard",False,False))]
    assert replay(observations)=="tool availability"
    rows[2]["registered"]=True
    with pytest.raises(UsageError):
        replay(packet)
    observations[1]["usage"]=1
    with pytest.raises(UsageError):
        replay(observations)


def test_terminal_receipts_check_activation_and_reset(tmp_path):
    replay = runpy.run_path(str(ROOT/"typed_effort_probe.py"))["replay"]
    manifest = {"model":"claude-opus-5-5","version":"2.1.334 (Claude Code)"}
    (tmp_path/"manifest.json").write_text(json.dumps(manifest))
    folder = tmp_path/"signed-keyword"
    folder.mkdir()
    for i,effort in enumerate(("medium","xhigh","medium"),1):
        row = dict(phase=i,usage=dict(output_tokens=1),requests=[dict(model=manifest["model"],effort=effort)],reply="wrong")
        (folder/f"turn-{i}.json").write_text(json.dumps(row))
    assert replay(folder)==dict(correct=False,efforts=["medium","xhigh","medium"])
    row["requests"][0]["effort"]="xhigh"
    (folder/"turn-3.json").write_text(json.dumps(row))
    with pytest.raises(UsageError):
        replay(folder)
