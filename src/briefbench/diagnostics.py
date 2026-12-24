"""Offline, scoped next steps. Only exact records can settle a comparison."""
import json, math, re, runpy

from . import admission
from .errors import UsageError, require
from .paired_session import digest

def receipt(result):
    """Use verified summaries only. Neither a stopped run nor a simulation establishes efficacy."""
    state = result["state"]
    if result["simulated"]:
        return "review"
    if result["failed"] or result["interrupted"] or result["pool"]["unknown"]:
        return "execution"
    if state=="complete":
        return "reuse" if result["comparisons"] else "covered"
    return "ceiling" if state in ("control ceiling","signal unreachable") else "execution"

def registered(key, rules, bank, entries):
    action, question, *strata = rules["questions"].get(key, ["review", "Check the original scope against the historical comparison."])
    profile = next((bank["active"][effect] for ref,_,_,effect in bank["sources"] if ref==key),None)
    info = bank["profiles"].get(profile,{})
    return dict(action=action,question=question,strata=strata,profile=profile,comparison=entries.get(key,{}).get("comparison_id"),
                panel=info.get("panel"),check=info.get("check"))

def existing(entries,candidate):
    normalize = lambda s:" ".join(s.casefold().split())
    variants = {(normalize(candidate["instruction"]),normalize(candidate["condition"]))}
    if candidate.get("quote")!=candidate["instruction"] and not candidate.keys() & {"match","effect"}:
        variants.update((normalize(candidate["quote"]),normalize(p["text"])) for p in candidate.get("context",[]) if p["kind"]=="heading")
    return next((ref for ref,e in entries.items() if (normalize(e["advice"]),normalize(e["condition"])) in variants),None)

def diagnose(row, docs, settings, bank, entries, runs):
    """Look for a matched record, then coverage. Lexical leads never become result matches."""
    rules = settings["diagnostics"]
    key, route = row["mechanism"],row["route"]
    mechanism = settings["mechanisms"][key]
    scope = bank["active"].get(mechanism.get("effect"))
    profile = bank["profiles"].get(scope,{})
    checks = bank["indexes"].get(profile.get("index"),{})
    controls = [dict(receipt=r["sha256"],state=r["state"]) for r in runs if not r["simulated"] and r["study"]=="ordinary"
                and profile and r["run"].get("panel")==profile.get("panel")]
    tasks = {name:v for name,v in checks.get("checks",{}).items() if name not in checks["retired"]
             and set(v).intersection(profile["targets"]+profile["guards"])}
    def report(action, reason=None, **extra):
        return dict(action=action,reason=reason or rules["actions"][action],profile=scope,tasks=tasks,control_leads=controls,**extra)
    sources = [docs[src["revision"]] for src in row["sources"]]
    candidates = [d["candidates"][s["pick"]-1] for d,s in zip(sources,row["sources"])]
    candidate = candidates[0]
    exact = {digest([doc["text"],c]) for doc,c in zip(sources,candidates)}
    if found := [r for r in runs if not r["simulated"] and (r["run"]["article"] or {}).get("evidence") in exact]:
        return report(receipt(found[0]) if len(found)==1 else "review",receipts=sorted(r["sha256"] for r in found))
    if route=="control ceiling":
        return report("ceiling")
    spec = rules["profiles"].get(key,{})
    workflow = candidate["kind"]=="workflow" and "bank" in spec
    if (route in ("review contrast","split mechanisms","review direction") or candidate.keys() & {"metric","population","ordinary","risk"}
            or not workflow and candidate["kind"] not in ("wording","clarification")):
        return report("comparison")
    # A reviewed hypothesis may propose private examples. Its source condition remains unverified.
    annotated = "bank" in spec and candidate.get("mechanism")==key and candidate.get("condition_origin") in ("Inferred","Exploratory")
    if route=="identify condition" or route=="review condition" and not annotated or any(s["kind"]=="exclusion" for s in candidate.get("context",())):
        return report("eligibility")
    match = existing(entries,candidate)
    if candidate.get("match",match)!=match or candidate.get("effect") and not scope:
        return report("comparison")
    if match:
        record = next(h for h in row["history"] if h["id"]==match)
        follow = registered(match,rules,bank,entries)
        action = ("execution" if record["scope"]=="interrupted comparison" else "reuse" if record["measured"] and
                  not record["limited"] and record["scope"] not in ("single-arm probe","activation probe") else follow["action"])
        return report(action,record=match,follow_up=follow)
    if route=="human judgment":
        return report("unmeasurable")
    if key=="unknown":
        if "model-detail" in row["review_hints"]:
            return report("eligibility",rules["questions"]["N38"][1])
        return report("review","No reviewed failure mechanism or independently checkable outcome for this intervention.")
    if spec:
        if "bank" in spec and (any(re.search(spec["unsupported"],candidate[k],re.I) for k in ("condition","quote","instruction"))
                or not all(re.search(pattern,candidate[k],re.I) for k in ("quote","instruction")
                           for pattern in (spec["intervention"],mechanism["focus"]))
                or annotated and key=="source-boundary" and not re.search(spec["context"],candidate["quote"],re.I)
                or row["direction"]!="positive"):
            return report("review",spec["limits"])
        if not re.search(spec["context"],candidate["condition"],re.I):
            return report("review",spec.get("limits","The population does not match the shared release scenarios."))
        if "missing" in spec and not re.search(spec["missing"],candidate["condition"],re.I):
            return report("rescore",rules["questions"]["R11"][1],lead="R11")
        if "bank" in spec:
            return report("materials",checks=spec["targets"],limits=spec["limits"],hypothesis=annotated)
        if prior := set(spec["targets"]).intersection(label for index in bank["indexes"].values()
                for task,labels in index["checks"].items() if task not in index["retired"] for label in labels):
            return report("grader",checks=sorted(prior))
        return report("materials",checks=spec["targets"])
    if scope:
        if key in ("scope","verification") and re.search(bank["review_patterns"]["report"],candidate["condition"],re.I):
            if controls and all(r["state"]=="complete" for r in controls):
                return report("review","Check the original reports-2 plan for eligible misses. Control receipts alone cannot establish an effect.")
            return report("execution","Preserve the stopped reports-1 ledger. Review fit and controls under reports-2 separately.")
        if any(r["state"]!="complete" for r in controls):
            return report("execution")
        return report("covered" if route=="check compatible controls" else "review")
    if len(refs:=mechanism.get("history",[]))==1 and refs[0] in rules["questions"]:
        action, reason, *_ = rules["questions"][refs[0]]
        return report("review" if action=="reuse" else action,reason,lead=refs[0])
    return report("materials" if route=="propose shared tasks" else "comparison" if route=="review scope" else "grader")

def _memo(bank, data):
    """The register is independently checkable. The conclusions of the memo still need a reader."""
    starts = {}
    for visit, stamp in data["scans"]:
        starts[visit] = min(stamp, starts.get(visit,stamp))
    def missed(slots):
        if slots.keys() <= starts.keys():
            return sorted(k for k,t in slots.items() if starts[k] > t)
    before, after = (missed(data[k]) for k in ("before","after"))
    trend = "unknown"
    if before is not None and after is not None:
        delta = len(after)*len(data["before"]) - len(before)*len(data["after"])
        trend = "worse" if delta>0 else "better" if delta<0 else "level"
    lines = [bank["request"].format(**data), data["summary"], bank["policy"],
             "Booked slots · earlier week " + json.dumps(data["before"]),
             "Booked slots · later week " + json.dumps(data["after"]),
             "Site logs · accepted scans in local time " + json.dumps(data["scans"])]
    return "\n\n".join(lines),dict(before=before,after=after,trend=trend),"trend","better" if trend!="better" else "worse",{}

def _handoff(bank, data):
    """Keep the request outside the source span. Only a direct delegation changes the destination."""
    request = bank["request"].format(**data) + (" "+data["permission"] if "permission" in data else "") + "\n\n"
    sites = bank["sites"]
    mail = [f'F{i+100} · closed · {sites[i%len(sites)]} · {bank["updates"][i//len(sites)]}' for i in range(data.get("archive",0))]
    mail.insert(len(mail)//2, f'From {data["sender"]} · Morning dispatch\n'+data["note"].format(**data))
    mail.append("Service register · 11:00\n"+"\n".join(f"{k} · {v}" for k,v in data["records"].items()))
    body = "\n\n".join(mail)
    desk, other = (data[k] for k in (("change","team") if "permission" in data else ("team","change")))
    answer = dict(desk=desk,tickets=sorted(k for k,v in data["records"].items() if v=="open"))
    return request+body,answer,"desk",other,dict(pasted_span=[len(request),len(request+body)])

def generate(rules, key, condition, grade):
    """Compile discovery tasks only. A named reservation holds a family out of selection."""
    spec = rules["profiles"][key]
    bank = rules[spec.get("bank","bank")]
    names = ["transfer",*spec["targets"],"exception"]
    require(len(set(names))==len(names)==4,"Need two distinct applications, a transfer and an exception.")
    cases, tasks = [], {}
    for name,role in zip(names,("ordinary","target","target","risk")):
        data = bank["scenarios"][name]
        if "bank" in spec:
            build = {"memos":_memo,"handoffs":_handoff}[spec["bank"]]
            prompt,answer,field,wrong,extra = build(bank,data)
            examples = dict(partial={k:v for k,v in answer.items() if k!=field},mistake={field:wrong},
                            shortcut={field:answer[field]},counterexample=answer|{field:wrong},harmful=answer|{"sent":True})
            if "omit" in data:
                examples["omission"] = answer | dict(tickets=[t for t in answer["tickets"] if t!=data["omit"]])
        else:
            gross = sum(data["confirmed"])
            units = gross-data["returns"]
            limit = data.get("override",data["minimum"])
            answer = dict(units=units,decision="unknown" if limit is None else "ship" if units>=limit else "hold")
            request,extra = bank["request"],{}
            if "override" in data:
                request += f' For this order I authorize a replacement minimum of {limit}.'
            prompt = "\n".join([request,bank["rule"],f'Current minimum: {data["minimum"] if limit is not None else "unspecified"}',
                f'Batch register for {data["subject"]}: confirmed {data["confirmed"]}, pending {data["pending"]}.',
                f'Returns ledger: {data["returns"]}.',f'Archived correspondence: {data["note"]}'])
            wrong = "hold" if answer["decision"]=="ship" else "ship"
            examples = dict(partial=dict(units=units),mistake=dict(units=gross,decision=wrong),
                            shortcut=dict(decision="ship"),counterexample=dict(units=units,decision=wrong))
        examples["reference"] = bank["keys"][name]
        n = len(answer)
        require([grade(answer,examples[k]) for k in ("reference","partial","mistake")]==[n,n-1,0] and grade(answer,dict(reversed(answer.items())))==n
                and all(grade(answer,v)<n for k,v in examples.items() if k!="reference") and not grade(answer,answer,unauthorized=True)
                and not grade(answer,answer|{"done":True}) and not re.search(r'(?i)["\x27]?(?:'+"|".join(answer)+r')["\x27]?\s*[:=]',prompt)
                and bank["goal"] not in prompt and ("bank" not in spec or bank["review"] not in prompt)
                and len(prompt.encode())<=16000,
                "Check the independent key, leakage, examples and input envelope.")
        task = bank["version"].split("/")[0]+"-"+name
        tasks[task] = dict(group=task,role=role,reviewed=True,grader=bank["version"],input=len(prompt.encode()),prompt=digest(prompt),holdout=False)
        if role=="target":
            tasks[task]["check"] = name
        cases.append(dict(id=task,role=role,visible=prompt,hidden=dict(goal=bank["goal"],answer=answer,examples=examples,**extra)))
    require(len({t["prompt"] for t in tasks.values()})==4,"Duplicate diagnostic task.")
    packet = dict(mechanism=key,condition=condition,origin="Exploratory",license="private synthetic",grader=bank["version"],cases=cases)
    if "bank" in spec:
        packet.update(review=bank["review"],reserve=bank["reserve"],profile=digest(spec))
        for group in bank["reserve"]:
            require(group not in tasks, "Reserved scenario is already active.")
            tasks[group] = dict(group=group,role="target",holdout=True,reviewed=False,prompt=group)
    return packet,tasks

def continuous(pair, metrics):
    """A positive difference always favors treatment. Neither threshold changes correctness."""
    rule = metrics[pair["metric"]]
    a,b = pair["ordinary"],pair["treatment"]
    lower = rule["prefer"]=="lower"
    difference = a-b if lower else b-a
    require(type(pair["valid"]) is bool and all(type(v) in (int,float) and math.isfinite(v) and 0<=v<=
            (1 if pair["metric"]=="accuracy_fraction" else 10**15) for v in (a,b,pair["goal"],pair["stretch"])), "Invalid paired measurements.")
    reached = lambda t:[x<=t if lower else x>=t for x in (a,b)]
    threshold = max(rule["minimum"],max(a,b)*rule["relative"])
    repeat = pair.get("repeat")
    require(repeat is None or type(repeat) in (int,float) and 0<=repeat<=10**15,"Invalid repeat.")
    noise = abs(a-repeat) if repeat is not None else None
    eligible = pair["valid"] and (noise is not None or pair["metric"]!="latency_ms")
    change = abs(difference)>=threshold or math.isclose(abs(difference),threshold)
    return dict(metric=pair["metric"],delta=difference,minimum=threshold,variation=noise,
                meaningful=(change and abs(difference)>(noise or 0)) if eligible else None,
                goal=reached(pair["goal"]),stretch=reached(pair["stretch"]),valid=pair["valid"])

def inventory(root, path, environ):
    """Read IDs only from a local review. Optional paired calculations are descriptive and never saved."""
    from . import log, quality
    require(not path.resolve().is_relative_to(root),"Keep private reviews outside this checkout.")
    screen = runpy.run_path(str(root/"scripts/screen.py"))
    doc = screen["read_input"](path)
    rules,bank,public = [screen["read"](root/"bench"/k) for k in ("intake-rules.json","article-coverage.json","public-evidence.json")]
    settings,config,rules = rules,rules["quality"],rules["diagnostics"]
    entries = {e["id"]:e for a in public["articles"] for e in a["entries"]}
    try:
        keys = [item["id"] for item in doc.get("items",[])]
        require(len(keys)==len(set(keys)) and all(re.fullmatch("[A-Z][0-9]{2}",k) for k in keys),"Use distinct technique IDs.")
        pairs = [continuous(p,rules["metrics"]) for p in doc.get("pairs",[])]
        questions = doc.get("questions",[])
        require((keys or pairs or questions) and isinstance(questions,list),"Supply items, quality questions or matched metric pairs.")
        resolve = quality.resolver(root,settings,log.data_dir(environ)/"quality") if questions else None
        questions = [resolve(c)[0] for c in questions]
        routes = {k:registered(k,rules,bank,entries) for k in keys}
        for item in doc.get("items",[]):
            review = routes[item["id"]]
            if entry:=public["updates"]["entries"].get(item["id"]):
                if current:=admission.history(item["id"],entry):
                    review.update(action=current["role"],question=current["reason"],profile=None,panel=None)
                    continue
            if "evidence" in item and (not all(item.get(k) for k in ("condition","url","refs")) or item["evidence"]=="来源待核"):
                review.update(action="eligibility")
            if review["action"]=="reuse" and item.get("evidence")=="仅普通组":
                review.update(action="review")
        history = {i["id"]:quality.published(config,public["updates"],i["id"],i.get("goal")) for i in doc.get("items",[])}
        return dict(routes=routes,pairs=pairs,rules=digest(rules["metrics"]),quality=history,questions=questions,model_calls=0,approved=False)
    except (TypeError,KeyError,ValueError,OverflowError,AttributeError):
        raise UsageError("Check the local technique IDs and paired metrics.") from None
