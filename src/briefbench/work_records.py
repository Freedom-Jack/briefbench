"""Private product reuse. Equality of delivered inputs is separate from equality of grading rules."""
from collections import defaultdict
import json
import os

from . import log, presets, quality
from .errors import ConfigError, require, UsageError
from .paired_session import digest
from .redact import scrub


def safe(value):
    body = json.dumps(value,sort_keys=True,ensure_ascii=False)
    require(scrub(body,presets.secret_values(os.environ))==body,"Remove credentials from the private work.")


def identity(task,worker,environment,protocol,instruction,prefix,terms,amount):
    """Never price a transferable generation solely on a common task name or intervention label."""
    visible = [task.get(k) for k in ("prompt","files","facts","requester_check")]
    return digest([visible,worker,environment,protocol,instruction,bool(instruction and prefix),terms,amount])


def generations(tasks, instruction=None, prefix=False):
    """Recognize a repeat even if the panel, its risks, checks and question have all been renamed."""
    def visible(task):
        prompt = task["prompt"]
        if instruction:
            prompt = "\n\n".join((instruction,prompt) if prefix else (prompt,instruction))
        return digest([prompt,task["files"],task.get("facts"),task["requester_check"]])
    return {k:visible(v) for k,v in tasks.items()}


def jobs(plan):
    for pick,row in plan["claims"].items():
        for name,case in row.get("cases",{}).items():
            for side,physical in case.get("work",{}).items():
                yield case[side],dict(input=physical,case=name,side=side,pick=pick,panel=case["panel"])


def checkpoint(folder,manifest,rows,*,before=None):
    """Bind each approved private run to its manifest and exact ledger prefix, including a failed last attempt."""
    error = ("Private manifest or receipts changed or lack an execution checkpoint. "
             "Preserve the originals and inspect with the original version. Do not rerun.")
    starts = [i for i,r in enumerate(rows) if r["kind"] in ("screen-approved","screen-resume")]
    inputs = manifest.get("work_inputs")
    ConfigError.reject_if(not starts or starts[0]!=0 or manifest.get("name")!=folder.name
                          or not isinstance(inputs,dict) or not inputs or not all(isinstance(v,str) for v in inputs.values())
                          or os.path.lexists(folder/f"work-receipt-{len(starts)+1}.json"),error)
    if before is not None:
        ConfigError.reject_if(starts[-1]!=len(before) or digest(rows[:len(before)])!=digest(before),error)
    previous = None
    header = dict(pool=folder.name,manifest=digest(manifest),inputs=sorted(inputs.values()))
    for n,(start,end) in enumerate(zip(starts,starts[1:]+[len(rows)]),1):
        proof = dict(header,previous=previous,ledger=digest(rows[start:end]),entries=end)
        # A report or resume can never backfill an earlier missing checkpoint.
        path = folder/f"work-receipt-{n}.json"
        create = before is not None and n==len(starts)
        ConfigError.reject_if(not log.keep(path,json.dumps(proof,sort_keys=True).encode(),create),error)
        previous = digest(proof)
    return previous


def retain(home,plan,observations,report,origin,qualified=None,*,receipts=None):
    """Retain failed attempts and charges too. Ratings never travel with a changed key."""
    selected = dict(jobs(plan))
    require(selected and observations["lock"]==digest(plan),"Retain only a frozen private work comparison.")
    captures = {}
    for k,meta in selected.items():
        artifact = observations.get("artifacts",{}).get(k)
        if artifact or k in observations["returns"]:
            captures[k] = dict(**meta,artifact=artifact,prior=report.get("grading",{}).get(k,{}).get("verdict",
                                observations["returns"].get(k)),cost=observations.get("costs",{}).get(k))
    require(captures,"No reported private work to retain.")
    record = dict(lock=observations["lock"],origin=origin,kind=observations["kind"],stopped=observations["stopped"],
                  products=captures,receipt=digest(observations),previous=report["cost"],qualification=qualified or {},
                  results={k:{f:r.get(f) for f in ("advice","correctness","threshold_met","target_gains","target_planned","harm",
                                                    "burden","tradeoff","cautions","missing_jobs")}
                           for k,r in report["claims"].items()})
    if receipts:
        record["receipts"] = receipts
    safe(record)
    pin = digest(record)
    require(log.keep(home/f"work-evidence-{pin}.json",json.dumps(record,sort_keys=True).encode(),True),
            "Could not preserve the private evidence.")
    return pin


def reuse(home,key,plan,readings=None):
    prior = quality.load(home,"work-evidence",key)
    by_input = defaultdict(list)
    for old,entry in prior["products"].items():
        by_input[entry["input"]].append((old,entry))
    artifacts,returns,costs,mapping,uncertain = {},{},{},{},[]
    current = dict(jobs(plan))
    by_job = defaultdict(set)
    for k,meta in current.items():
        by_job[meta["input"]].add(k)
    previous = {}
    for k,meta in current.items():
        matches = by_input.get(meta["input"],[])
        if len(matches)>1 or matches and len(by_job[meta["input"]])>1:
            uncertain.append(k)
            continue
        if not matches:
            continue
        old,entry = matches[0]
        mapping[k] = old
        previous[k] = entry["prior"]
        if entry["artifact"] is not None:
            artifacts[k] = entry["artifact"]
        else:
            returns[k] = entry["prior"]
        if entry["cost"]:
            costs[k] = entry["cost"]
    require(mapping,"No identical worker input, task, budget and protocol in this evidence.")
    data = dict(lock=digest(plan),kind=prior["kind"],stopped=prior["stopped"],returns=returns,ratings={},costs=costs)
    if artifacts:
        data["artifacts"] = artifacts
    if readings is not None:
        # Re-open only measurement. A corrected rubric may need another blind reading or
        # a downstream substudy. Its observation cannot replace an attempt or charge.
        require(isinstance(readings,dict) and readings.keys()-{"work_reviews","burden","traces"}=={"lock","evidence"}
                and readings["lock"]==data["lock"] and readings["evidence"]==key and len(readings)>2,
                "Attach only blind readings, actual use attempts or activation traces for this plan and evidence.")
        safe(readings)
        for field in ("work_reviews","burden","traces"):
            if field in readings:
                data[field] = readings[field]
    old_harms = {p:r["harm"] for p,r in prior["results"].items() if r.get("harm")}
    note = dict(evidence=key,lock=prior["lock"],origin=prior["origin"],matched=mapping,ambiguous=sorted(uncertain),
                retained_only=sorted(prior["products"].keys()-set(mapping.values())),previous=prior["results"],
                unmatched=sorted(current.keys()-mapping.keys()-set(uncertain)),prior_verdicts=previous,prior_harms=old_harms,
                new_reading=digest(readings) if readings else None,
                previous_cost=prior["previous"],regraded_products=len(artifacts),incremental_model_calls=0,
                scope="Retrospective recheck. Keep prior outcomes, errors, stop and cost. New measures need independent confirmation.")
    if "receipts" in prior:
        note["receipts"] = prior["receipts"]
    return data,note


def compare(report,note):
    """A changed verdict is a scoring difference on the same work. Preserve unfavorable transitions too."""
    current = {job:r["verdict"] for job,r in report.get("grading",{}).items()}
    note["changed"] = {job:[old,current[job]] for job,old in note["prior_verdicts"].items()
                       if job in current and current[job]!=old}
    report.update(reuse=note,assessment_basis=note["scope"])
    for claim in report["claims"].values():
        if claim["inclusion"]!="exclude":
            claim["inclusion"] = "defer"
        claim["cautions"].append("retrospective recheck")
        if note["prior_harms"]:
            claim["cautions"].append("original record contains harm, inspect prior scope")


def leads(home,plan):
    """A search result may save inspection time. Never silently select the newest edition or apply its conclusions."""
    known = {meta["input"] for _,meta in jobs(plan)}
    panels,evidence = {},{}
    bad = 0
    for prefix in ("work-panel","work-evidence"):
        for path in sorted(home.glob(prefix+"-*.json")):
            key = path.stem.removeprefix(prefix+"-")
            try:
                record = quality.load(home,prefix,key)
                if prefix=="work-panel":
                    p = record["panel"]
                    panels[key] = dict(name=record["name"],mode=p["mode"],version=p["version"],date=p["date"],
                        cases=len(p["cases"]),risks=sorted({c["risk"] for c in p["cases"]}),previous=p.get("previous"))
                else:
                    matched = sum(r["input"] in known for r in record["products"].values())
                    if matched:
                        evidence[key] = dict(kind=record["kind"],matching_inputs=matched,origin=record["origin"],
                                             stopped=record["stopped"])
            except (UsageError,ValueError,OSError,KeyError,TypeError,RecursionError):
                bad += 1
    return dict(editions=panels,products=evidence,unreadable=bad,
                next="Use a specific panel pin with --bank. Recheck matching private products with --regrade before scheduling more.")
