"""Replay B06 terminal receipts offline. See claims/plans/typed-effort.md for the archived capture code."""
import json
from pathlib import Path
from briefbench.errors import require

def replay(folder):
    def read(path):
        return json.loads(path.read_bytes())
    case, side = folder.name.split("-")
    manifest = read(folder.parent/"manifest.json")
    require(case in ("signed","visit") and side in ("plain","keyword")
            and manifest["version"]=="2.1.334 (Claude Code)" and manifest["model"]=="claude-opus-5-5", "Wrong session.")
    rows = [read(folder/f"turn-{i}.json") for i in (1,2,3)]
    for i,row in enumerate(rows,1):
        require(row["phase"]==i and row["usage"]["output_tokens"]>0 and len(row["requests"])==1
                and row["requests"][0]["model"]==manifest["model"], "Incomplete terminal receipt.")
    efforts = [r["requests"][0]["effort"] for r in rows]
    require(efforts==["medium","xhigh" if side=="keyword" else "medium","medium"], "Activation or reset failed.")
    decision = read(Path(__file__).parent/"materials/desk_decisions.json")[case]["answer"]
    return dict(correct=str(next(iter(decision.values())))==rows[1]["reply"].strip().strip("`").rstrip("."), efforts=efforts)
