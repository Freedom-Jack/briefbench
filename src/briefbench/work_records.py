"""Private product reuse. Equality of delivered inputs is separate from equality of grading rules."""
from collections import Counter, defaultdict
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
                yield case[side],dict(input=physical,case=name,side=side,pick=pick,panel=case["panel"],
                    delivery=case.get("delivery",{}).get(side),edition=plan["panels"][case["panel"]]["pin"])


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
                                                    "burden","tradeoff","cautions","missing_jobs","unrelated_wins","other_facts_lost")}
                           for k,r in report["claims"].items()})
    if receipts:
        record["receipts"] = receipts
    # Never retain a private explanation in a summary. Preserve the observed denominator
    # and the distinction between a missing treatment and an actual paired result.
    record["coverage"] = {k:coverage(r) for k,r in report["claims"].items()}
    safe(record)
    pin = digest(record)
    require(log.keep(home/f"work-evidence-{pin}.json",json.dumps(record,sort_keys=True).encode(),True),
            "Could not preserve the private evidence.")
    return pin


def match(current, products):
    """Only a unique one-to-one match. An older record without a delivery pin needs an exact protocol."""
    indexes = {}
    for field in ("input","delivery"):
        old,new = defaultdict(list),Counter()
        for job,entry in products.items():
            if entry.get(field):
                old[entry[field]].append(job)
        for entry in current.values():
            if entry.get(field):
                new[entry[field]] += 1
        indexes[field] = old,new
    for job,entry in current.items():
        for field,(old,new) in indexes.items():
            pin = entry.get(field)
            if pin and (hits:=old.get(pin)):
                unique = len(hits)==new[pin]==1
                if field=="input" and entry.get("delivery"):
                    # The full plan and worker path pin different dependencies.
                    # A changed worker cannot be rescued by an equal plan hash.
                    delivery = entry["delivery"]
                    old_delivery,new_delivery = indexes["delivery"]
                    saved = products[hits[0]].get("delivery")
                    unique &= (new_delivery[delivery]==1 and (not saved or saved==delivery)
                               and not set(old_delivery.get(delivery,()))-set(hits))
                yield job,hits[0] if unique else None,field
                break


def reuse(home,key,plan,readings=None):
    prior = quality.load(home,"work-evidence",key)
    artifacts,returns,costs,mapping,uncertain = {},{},{},{},[]
    current = dict(jobs(plan))
    previous,transfers = {},[]
    for k,old,field in match(current,prior["products"]):
        if old is None:
            uncertain.append(k)
            continue
        entry = prior["products"][old]
        if field=="delivery":
            transfers.append(k)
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
                delivery_only=sorted(transfers),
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


def coverage(result):
    from .evaluation import RATINGS
    rows = result["cases"].values()
    quality = result["layers_by_role"]["target"]["quality"]
    return dict(paired=sum(r["correctness"]!="unknown" for r in rows),
                complete=result["complete"],target_quality_observed=any(quality.get(k) for k in RATINGS),
                target_observations=result["target_observations"],target_planned=result["target_planned"],
                recommendation=result.get("conclusion",{}).get("review",{}).get("recommendation"))


def retained_record(record,plan):
    """Whitelisted metadata only. Neither a previous result nor a retained receipt clears a gate."""
    require(record["origin"] in ("private ledger","private controls","supplied work") and
            record["kind"] in ("synthetic","supplied") and type(record["stopped"]) is bool,
            "Check the provenance of the retained work.")
    claims = {}
    for pick,r in record["results"].items():
        cases = plan["claims"][pick]["cases"]
        measured = record.get("coverage",{}).get(pick,{})
        fields = ("paired","target_observations","target_planned")
        require(all(measured.get(k) is None or type(measured[k]) is int and 0<=measured[k]<=len(cases) for k in fields)
                and all(measured.get(k) is None or type(measured[k]) is bool for k in ("complete","target_quality_observed"))
                and measured.get("recommendation") in (None,"skip","conditional","recommend")
                and (r["threshold_met"] is None or type(r["threshold_met"]) is bool),
                "Check the scope of the retained results.")
        summary = {k:measured.get(k) for k in (*fields,"complete","target_quality_observed","recommendation")}
        claims[pick] = dict(summary,threshold_met=r["threshold_met"],harms=len(r["harm"]),limitations=len(r["cautions"]),
                            jobs={side:sum(c[side] in record["products"] for c in cases.values())
                                  for side in ("ordinary","advice")})
    return dict(origin=record["origin"],kind=record["kind"],stopped=record["stopped"],claims=claims)


def retained(home,plan,lock,library=None):
    """Read back exact-plan snapshots only. Keep all versions without summing shared attempts."""
    records = {}
    if not (home/f"evaluation-{lock}.json").is_file():
        return None
    try:
        quality.load(home,"evaluation",lock)
    except (UsageError,ValueError,OSError,RecursionError):
        return dict(records={},unreadable=1,scope="Saved plan could not be verified. No result inferred.")
    errors = 0
    keys = (k for k,v in library.items() if v["same_plan"]) if library is not None else (
        path.stem.removeprefix("work-evidence-") for path in sorted(home.glob("work-evidence-*.json")))
    for key in keys:
        try:
            entry = quality.load(home,"work-evidence",key)
            if entry["lock"]==lock:
                records[key] = retained_record(entry,plan)
        except (UsageError,ValueError,OSError,KeyError,TypeError,AttributeError,RecursionError):
            errors += 1
    if records or errors:
        return dict(records=records,unreadable=errors,
                    scope="Exact-plan snapshots only. Missing evidence is unknown. Records may overlap. No regrading or adoption.")


def leads(home,plan):
    """A search result may save inspection time. Never silently select the newest edition or apply its conclusions."""
    current = dict(jobs(plan))
    panels,evidence,library = {},{},{}
    lock = digest(plan)
    # Include questions with no jobs. An existing task family can repair a gap
    # before any model output is available or any experiment is proposed.
    questions = {k:r for k,r in plan["claims"].items() if r.get("research",{}).get("objective")}
    hints = {k:dict(methods=[],products={}) for k in questions}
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
                    measures = {digest([v["primary"],label]) for label,v in p.get("endpoints",{}).items()}
                    for pick,row in questions.items():
                        if row["research"]["objective"] in measures or record["name"]==row.get("panel"):
                            hints[pick]["methods"].append(key)
                else:
                    products = record["products"]
                    library[key] = dict(kind=record["kind"],origin=record["origin"],stopped=record["stopped"],
                        same_plan=record.get("lock")==lock,
                        panels=sorted({p["panel"] for p in products.values()}),
                        editions=sorted({p["edition"] for p in products.values() if p.get("edition")}),
                        missing_delivery_pins=sum(not p.get("delivery") for p in products.values()),
                        ordinary=Counter(p["prior"] for p in products.values() if p["side"]=="ordinary" and p.get("prior")),
                        backed=sum(bool(p.get("artifact")) for p in products.values()))
                    matches = {job:field for job,old,field in match(current,products) if old is not None}
                    if matches:
                        evidence[key] = dict(kind=record["kind"],matching_inputs=len(matches),origin=record["origin"],
                                             stopped=record["stopped"],delivery_only=sum(f=="delivery" for f in matches.values()))
                        for pick,row in questions.items():
                            ids = {c[s] for c in row.get("cases",{}).values() for s in ("ordinary","advice")}
                            if shared:=ids & matches.keys():
                                hints[pick]["products"][key] = len(shared)
            except (UsageError,ValueError,OSError,KeyError,TypeError,RecursionError):
                bad += 1
    for h in hints.values():
        h["methods"].sort()
        h["related"] = sorted(k for k,item in library.items() if set(item["editions"]).intersection(h["methods"]))
        names = {panels[k]["name"] for k in h["methods"]}
        h["name_only"] = sorted(k for k,item in library.items() if item["missing_delivery_pins"]
                                and names.intersection(item["panels"]) and k not in h["related"])
    return dict(editions=panels,products=evidence,library=library,questions=hints,unreadable=bad,
                next="Inspect losses and successful ordinary work. Reuse methods via --bank. Only matched products permit "
                     "--regrade. These leads give no control credit, effect, permission or measured savings.")
