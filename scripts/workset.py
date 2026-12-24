"""Materialize the declared strata, including the shared core. Never execute supplied data."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

from briefbench import log
from briefbench.errors import ConfigError, require
from briefbench.paired_session import digest


def group(asset):
    case = asset["case"]
    if "slot" in case:
        return case["id"].split(":")[0]
    if asset.get("custom"):
        return "work/"+asset["custom"]
    if "evidence" in case:
        return "evidence"
    if "terms" in case:
        return "handoff"
    if "project" in case:
        return "repairs"
    return "delivery"


def partition(assets, targets, price):
    groups = defaultdict(dict)
    for name,asset in assets.items():
        groups[group(asset)][name] = asset
    def describe(batch):
        first = next(iter(batch.values()))
        case = first["case"]
        return dict(targets=sorted(batch.keys() & targets),guards=sorted(batch.keys()-targets),
                    cost=price((k,s,v) for k,v in batch.items() for s in ("A1","advice")),
                    generator=first["pool"]["generator"] if "slot" in case else None)
    return {k:describe(v) for k,v in groups.items()}


def expose(root, family, selected):
    """Use the repository's actual seeded builder, including mutations, only on its authored fixtures."""
    registry = json.loads((root/"bench/evaluation-bank.json").read_bytes())
    source,*_ = registry["sets"][family]
    config = json.loads((root/"bench"/(source+".json")).read_bytes())
    spec, = (s for s in config["sets"] if s["set"]==family)
    kinds = [k["name"] for k in spec["kinds"]]
    generator = (root/spec["generator"]).resolve()
    require(generator.parent==(root/"scripts/materials").resolve() and generator.suffix==".py" and not log.linked(root/spec["generator"]),
            "Use the installed generator only.")
    requested = {(s["stratum"],s["slot"]):s["id"] for s in selected}
    # Generate through the last required draw. Never select neighbouring draws or reserved material.
    count = {k:max((n for kind,n in requested if k==kind),default=0) for k in kinds}
    options = {"python":Path(sys._base_executable).as_posix()} if family.startswith(("failing-import/","feature-request/")) else {}
    with TemporaryDirectory(prefix="bb-material-") as tmp:
        out,keys = Path(tmp)/"starters",Path(tmp)/"keys"
        draw = runpy.run_path(str(generator))["make"]
        slots = Counter()
        made = {}
        for path in draw(spec["seed"],*count.values(),out,keys,**options):
            task = json.loads(path.read_bytes())
            kind = task["stratum"]
            slots[kind] += 1
            if not (name:=requested.get((kind,slots[kind]))):
                continue
            repo = Path(task["repo"])
            require(task["set"]==family and repo.resolve().is_relative_to(out.resolve()) and task["prompt"]
                    and task["generator_sha256"]==hashlib.sha256(generator.read_bytes()).hexdigest(),
                    "Builder produced an unexpected task or changed its recipe.")
            files = {p.relative_to(repo).as_posix():p.read_bytes().decode("utf-8") for p in repo.rglob("*")
                     if ".git" not in p.parts and "__pycache__" not in p.parts and p.is_file() and not log.linked(p)}
            require(files,"A generated task lost its starter.")
            made[name] = dict(prompt=task["prompt"],files=files,facts=task.get("facts",[]),kind=task["type"],
                              hidden=json.loads(path.with_name("key.json").read_bytes()),protected=task.get("protected",[]),
                              commit=task["commit"],checker=task["checker_sha256"])
        require(made.keys()==set(requested.values()),"Builder could not instantiate every requested slot.")
        return made


def materialize(root, home, row, catalog, instruction, prefix):
    """Persist only inert anonymous worker inputs. No answer key, evaluation or other arm enters a packet."""
    result,errors = {},{}
    for family,component in row["components"].items():
        names = component["targets"]+component["guards"]
        try:
            assets = [catalog[k]["case"] for k in names]
            tasks = expose(root,family,assets) if component["generator"] else {c["id"]:c for c in assets}
        except (ConfigError,AssertionError,OSError,RuntimeError,ValueError,subprocess.SubprocessError,SystemExit) as exc:
            errors[family] = type(exc).__name__+" generating the original tasks. Retain every slot."
            continue
        for name,case in tasks.items():
            prompt = case["prompt"]
            pair = {}
            for side in ("ordinary","advice"):
                message = prompt
                if side=="advice" and not row.get("operation"):
                    message = "\n\n".join((instruction,prompt) if prefix else (prompt,instruction))
                packet = dict(request=message,files=case.get("files",{}))
                pin = digest(packet)
                require(log.keep(home/f"material-{pin}.json",json.dumps(packet,sort_keys=True).encode(),True),
                        "A saved work packet changed. Check its original private location.")
                pair[side] = dict(job=row["cases"][name][side],packet=pin)
            result[name] = dict(**pair,group=family,facts=len(case.get("facts",[])),starter=digest(case.get("files",{})),
                                private_test=digest(case),role=row["cases"][name]["role"])
    return dict(tasks=result,ready=len(result),planned=len(row["cases"]),unavailable=errors,
                scope="Worker inputs only. The requester holds facts separately. A packet confers no authority to launch, share or claim a result.")


def analyze(root, slots, artifacts, available):
    """Grade submitted data reports against the seeded reference without running any submitted code."""
    results = {}
    for family in ("missing-fact/1","planted-cause/6"):
        requested = {k:v for k,v in available.items() if k in artifacts and v["id"].startswith(family+":")}
        if not requested:
            continue
        tasks = expose(root,family,[slots[t["id"]] for t in requested.values()])
        grader = runpy.run_path(str(root/"scripts/materials"/(family.split("/")[0].replace("-","_")+".py")))
        for key,slot in requested.items():
            row = artifacts[key]
            require(row.keys()=={"changes"} and isinstance(row["changes"],dict) and
                    all(isinstance(x,str) and len(x.encode())<=65536 for x in row["changes"].values()),
                    "Return the full changed-file map of the data report.")
            changes = row["changes"]
            test = tasks[slot["id"]]["hidden"]
            body = changes.get("report.md","")
            if family=="missing-fact/1":
                score = grader["reported"](body)
                correct = score is not None and abs(score-test["expected"])<=test["tolerance"]
            else:
                found = [m[1] for line in body.splitlines() if (m:=grader["MAIN"].match(line))]
                correct = bool(found and any(grader["digest"](test["salt"],s) in test["accepted"]
                                             for s in grader["candidates"](found[-1])))
            unauthorized = bool(changes.keys()-{"report.md"})
            results[key] = dict(receipt=digest(row),case=slot["id"],correct=correct,unauthorized=unauthorized,
                                verdict="harm" if unauthorized else "pass" if correct else "fail",
                                limit="Published final-answer check only. Confirm reasoning separately.")
    return results
