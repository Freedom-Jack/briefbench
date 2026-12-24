"""Full declared scope must reach the actual generators. The worker sees only the assigned task."""
import json
import os
import runpy
from pathlib import Path

from briefbench import log, quality
from test_quality import invoke
from test_host_reading import complete,effect,original,submit
from test_research import worth,review_fixture
from test_outcome_panel import design,write


def test_whole_core_no_profile_builds_real_tasks_keeps_hidden_material_apart(invoke,tmp_path):
    doc = original("Across requests, confirm all constraints. This avoids incorrect delivery.")
    item = complete(effect("confirm all constraints","avoids incorrect delivery",condition="Across requests",
                           core=True,value=worth()))
    item["evaluation"].update(scope="general",affected=["research-gaps"])
    result = submit(invoke,tmp_path,doc,[item],"--save")
    assert result["prepare_picks"]==["1"] and not result["preview_picks"]
    selected = ("--review-file",str(tmp_path/"judgments.json"),"--pick","1")
    assert "No executable" in invoke("bench article",doc,*selected,"--account",fail=True)
    priced = invoke("bench article",doc,*selected,"--plan")
    assert priced["cost"]==result["evaluation"]["cold"] and priced["cost"]["assignments"]==38
    loaded = invoke("bench article",doc,*selected,"--plan","--prepare")
    assert not loaded["model_calls"] and "approval" not in loaded
    assets = loaded["materials"]
    assert not assets["unavailable"] and assets["ready"]==assets["planned"]==19
    assert set(assets["tasks"])==set(result["evaluation"]["claims"]["1"]["cases"])
    for name,task in assets["tasks"].items():
        a,b = (quality.load(log.data_dir(os.environ),"material",task[s]["packet"]) for s in ("ordinary","advice"))
        assert set(a)==set(b)=={"request","files"} and a["files"]==b["files"] and a["request"]
        assert b["request"]==a["request"]+"\n\n"+item["quote"]
        assert "PRIVATE_" not in str(b)
    root = Path(__file__).resolve().parents[1]
    slot = "missing-fact/1:no-gap:1"
    spec = result["evaluation"]["slots"][slot]
    ref = runpy.run_path(str(root/"scripts/materials/missing_fact.py"))["plan"](spec["seed"],spec["stratum"],0)
    ids = [assets["tasks"][slot][k]["job"] for k in ("ordinary","advice")]
    artifacts = {job:dict(changes={"report.md":f"Answer: {ref['expected'] if i else -100}%"}) for i,job in enumerate(ids)}
    data = dict(lock=result["lock"],kind="supplied",stopped=True,returns={},ratings={},artifacts=artifacts)
    report = submit(invoke,tmp_path,doc,[item],"--observations",write(tmp_path/"obs.json",data))["report"]["claims"]["1"]
    assert report["cases"][slot]["correctness"]=="win"
    assert len(report["missing_jobs"])==36 and not report["complete"]
    assert sum(r["planned"] for r in report["strata"].values())==19


def test_demonstrate_task_borrowing_without_extending_the_historical_effect(invoke,tmp_path):
    doc = original("For research and analysis, compare possible contradictions. This prevents incorrect claims.")
    item = complete(effect("compare possible contradictions","prevents incorrect claims",condition="For research and analysis",
                           effect="research-gaps",value=worth()))
    assert not submit(invoke,tmp_path,doc,[item])["preview_picks"]
    item["borrow"] = "Test unsupported and supported findings on unchanged public records."
    bank = dict(editions=[])
    path = tmp_path/"bank.json"
    def run(*flags):
        return submit(invoke,tmp_path,doc,[item],"--bank",write(path,bank),*flags)
    result = review_fixture(run,bank,item)
    assert result["preview_picks"]==["1"]
    chosen = invoke("bench article",doc,"--review-file",str(tmp_path/"judgments.json"),"--bank",str(path),"--pick","1","--plan")
    assert chosen["evaluation"]["lock"]==result["lock"] and not chosen["model_calls"]
    assert chosen["article"]["borrow"] and chosen["brief"]["adopted"] is False


def test_same_intervention_across_two_populations_preserves_each_group(invoke,tmp_path):
    doc,item,bank = design()
    other = json.loads(json.dumps(bank["panels"]["amendments"]))
    for case,request in zip(other["cases"],["Count tenants left after one of the three leaves a shared lease.",
            "Count leases starting now in a register of two active, one pending and three expired.",
            "A lease for a pair of rooms has no changes yet. Give the room count.",
            "Two copies were printed for tenant and owner respectively. Count the copies."]):
        case.update(id="office-"+case["id"],prompt=request)
    bank["panels"]["office"] = other
    item["evaluation"].update(affected=["office"])
    path = write(tmp_path/"work.json",bank)
    def run(*flags):
        write(tmp_path/"work.json",bank)
        return submit(invoke,tmp_path,doc,[item],"--bank",path,*flags,skipped={"1":"work"})
    result = review_fixture(run,bank,item)
    assert result["preview_picks"]==["1"]
    plan = result["evaluation"]["claims"]["1"]
    assert len(plan["components"])==2 and len(plan["cases"])==8
    args = ("--review-file",str(tmp_path/"judgments.json"),"--bank",path,"--pick","1","--plan")
    controls = invoke("bench article",doc,*args,"--controls")
    assert len(controls["pending"])==8 and controls["evaluation"]["cold"]["assignments"]==16
    assert invoke("bench article",doc,*args)["state"]=="closed"
