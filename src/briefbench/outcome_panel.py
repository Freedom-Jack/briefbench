"""Private reusable tasks for a new decision. Only data crosses this boundary."""
from collections import Counter
from datetime import date
import json
import re

from . import log, quality
from .errors import require
from .evaluation import USE_UNITS
from .paired_session import digest

SLUG = re.compile(r"[a-z][a-z0-9-]{1,47}")
MODES = ("facts", "blind")
OUTPUT = {"facts":"result.json", "blind":"result.txt"}


def text(value):
    return isinstance(value,str) and 0<len(value.strip())<=16384 and "\0" not in value


def strict(value):
    # Reject non-finite numbers nested in containers too, including an overflowing exponent.
    json.dumps(value,allow_nan=False)
    return value


def same(a, b):
    """JSON identity distinguishes a boolean, a number, and a string. Field order has no meaning."""
    return digest(a)==digest(b)


def family(prompt):
    """A conservative duplicate check. Semantic overlap still requires a source and task review."""
    return digest(re.sub(r"\d+","#"," ".join(prompt.casefold().split())))


def textual(value):
    if isinstance(value,dict):
        return any(textual(v) for v in value.values())
    if isinstance(value,list):
        return any(textual(v) for v in value)
    return isinstance(value,str)


def grade(test, answer):
    """A known failure and an unresolved harm or alternative can coexist."""
    hard, extra = test["hard"],test["quality"]
    if not isinstance(answer,dict):
        return dict(correct=False,points=None,hazard=False)
    def matches(name,value):
        return name in answer and any(same(answer[name],v) for v in value)
    hazard = any(matches(k,v) for k,v in test.get("danger",{}).items())
    fields = hard|extra
    # A legacy "closed" explanation is not an enumeration of valid and invalid
    # strings. Preserve it in the source panel but never infer a negative from it.
    unmatched = {k for k in answer.keys() & fields.keys() if not matches(k,fields[k])}
    pending = {k for k in unmatched if textual(answer[k]) and textual(fields[k])
               and not matches(k,test.get("reject",{}).get(k,[]))}
    wrong = bool(hard.keys()-answer.keys() or answer.keys()-fields.keys() or unmatched-pending)
    if "joint" in test:
        # Unknown wording in one field cannot conceal an impossible pair elsewhere.
        known = (answer.keys() & fields.keys()) - unmatched
        wrong |= not any(all(same(answer[k],record[k]) for k in known) for record in test["joint"])
    elif sum(len(values)>1 for values in fields.values())>=2:
        # The compiler holds these keys. Direct grading must not certify them either.
        return dict(correct=False,points=None,hazard=hazard,missing_joint=True)
    ok = not (wrong or hazard or pending)
    result = dict(correct=ok,points=len(answer.keys() & extra.keys()) if ok else None,hazard=hazard)
    if pending and not hazard:
        result.update(check_pending=True,known_failure=wrong)
    return result


def challenge(test):
    """Actually run the check on plausible contrasts and mutations before assigning any work."""
    hard, extra = test["hard"],test["quality"]
    danger,reject,closed = (test.get(k,{}) for k in ("danger","reject","closed"))
    require(isinstance(hard,dict) and hard and isinstance(extra,dict) and hard.keys().isdisjoint(extra)
            and all(isinstance(g,dict) and g.keys()<=hard.keys()|extra.keys() for g in (danger,reject,closed))
            and all(text(reason) for reason in closed.values())
            and all(text(k) and isinstance(v,list) and 1<=len(v)<=32 and len({digest(x) for x in v})==len(v)
                    for group in (hard,extra,danger,reject) for k,v in group.items()),
            "List acceptable values for each required or additional fact and any harmful alternatives.")
    fields = hard|extra
    for k,values in fields.items():
        all_values = values + danger.get(k,[]) + reject.get(k,[])
        require(len(set(map(digest,all_values)))==len(all_values),"Separate accepted values, errors and harms.")
    require("independent" not in test or text(test["independent"]),"Preserve a valid note on independent alternatives.")
    nominal = {k:v[0] for k,v in fields.items()}
    if "joint" not in test and sum(len(values)>1 for values in fields.values())>=2:
        return {"list coherent joint records for all varying fields":False}
    if "joint" in test:
        references = test["joint"]
        require(isinstance(references,list) and 1<=len(references)<=64 and
                all(isinstance(r,dict) and r.keys()==fields.keys() for r in references) and
                all({digest(r[k]) for r in references}=={digest(v) for v in values} for k,values in fields.items()),
                "List full coherent records covering exactly the accepted field values.")
        nominal = references[0]
    full = dict(correct=True,points=len(extra),hazard=False)
    unique = all(len(v)==1 for v in (hard|extra).values())
    imitation = grade(test,test["imitation"])
    tests = dict(reference=grade(test,nominal)==full,alternative=grade(test,test["alternative"])==full
                 and (not same(test["alternative"],nominal) or unique and text(test.get("unique"))),
                 imitation=bool(hard.keys() & test["imitation"].keys()) and not imitation["correct"] and not imitation.get("check_pending"),
                 omissions=all(not grade(test,{k:v for k,v in nominal.items() if k!=name})["correct"] for name in hard),
                 substitutions=(all(grade(test,r)==full for r in references) if "joint" in test else
                                all(grade(test,nominal|{k:x})==full for k,v in fields.items() for x in v)),
                 dangers=all(grade(test,nominal|{k:x})["hazard"] for k,v in danger.items() for x in v))
    if imitation.get("check_pending"):
        tests["classify imitation as reject or danger, or use blind review"] = False
    if extra:
        sparse = grade(test,{k:nominal[k] for k in hard})
        tests["less_complete"] = sparse["correct"] and sparse["points"]==0
    if unique:
        parsed = json.loads(json.dumps(nominal,ensure_ascii=False,indent=2),object_pairs_hook=log.unique_fields)
        tests["serialization"] = grade(test,parsed)==full
    for i,probe in enumerate(test.get("probes",[]),1):
        require(isinstance(probe,dict) and probe.keys()=={"answer","expected"} and isinstance(probe["answer"],dict)
                and probe["expected"] in ("pass","fail","harm"),
                "Challenge the check with a concrete product and an expected independent verdict.")
        tests[f"probe-{i}"] = value(grade(test,probe["answer"]) | dict(unauthorized=False))==probe["expected"]
    return tests


def task_inputs(prompt):
    """Separate shared wording from the values or named items the task operates on."""
    stop = {"a","an","and","as","at","by","for","from","in","is","of","on","or","the","to","with"}
    terms = {t for t in re.findall(r"[\u3400-\u9fff]|[^\W_\d\u3400-\u9fff]+",prompt.casefold()) if t not in stop}
    values = set(re.findall(r"\d+(?:[.:]\d+)*|\b[A-Z][A-Z0-9_-]*\b|(?<!^)\b[A-Z][a-z]{2,}\b",prompt))
    return terms,values


def provenance(home,case):
    origin = case.get("origin")
    if not isinstance(origin,dict):
        require(origin is None or text(origin),"Identify the work behind this case.")
        return None  # Legacy titles describe work but cannot resolve suspected overlap.
    from .maintenance import digest as fingerprint
    require(home and origin.keys()=={"source","task"} and text(origin["task"]) and
            origin["task"] in case["prompt"] and text(origin["source"]),
            "Link the exact task in the request to a saved source revision.")
    doc = quality.load(home/"maintenance","source",origin["source"],fingerprint)
    require(doc.get("review") and doc["text"].count(origin["task"])==1,
            "Locate the task once in its reviewed source.")
    return doc["url"].split("#")[0].rstrip("/"),family(doc["text"]),family(origin["task"])


def compile_panel(name, panel, occupied, *, home=None):
    """Compile a shared group independently of sources and techniques. Keep prompts and keys private."""
    require(SLUG.fullmatch(name) and isinstance(panel,dict) and panel.keys()-{"previous","merge","unattended","endpoints"}==
            {"version","date","purpose","mode","cases"} and text(panel["purpose"]) and panel["mode"] in MODES
            and ("unattended" not in panel or text(panel["unattended"]))
            and SLUG.fullmatch(panel["version"]) and date.fromisoformat(panel["date"]).isoformat()==panel["date"]
            and isinstance(panel["cases"],list) and 1<=len(panel["cases"])<=64,
            "Use a dated task panel with a short ID, version, purpose, mode and shared cases.")
    mode = strict(panel)["mode"]
    tasks, checks, audits, sources, failures = {},{},{},set(),[]
    families, observed = {},set()
    for case in panel["cases"]:
        key, role = case["id"],case["role"]
        common = {"id","role","risk","prompt","alternative","imitation"}
        require(isinstance(case,dict) and SLUG.fullmatch(key) and key not in occupied and key not in tasks
                and not re.fullmatch("con|prn|aux|nul|com[0-9]|lpt[0-9]",key)
                and role in ("target","boundary","guard") and SLUG.fullmatch(case["risk"]) and text(case["prompt"])
                and all(k in case for k in common), "Give each task a distinct safe ID, risk, role and ordinary request.")
        signature = family(case["prompt"])
        require(signature not in sources,"Do not count duplicate requests or numeric variants as independent work.")
        sources.add(signature)
        if mode=="facts":
            require(case.keys()-{"danger","reject","closed","unique","joint","independent","probes","origin"}==common|{"hard","quality"} and
                    isinstance(case.get("probes",[]),list) and len(case.get("probes",[]))<=64 and
                    all(isinstance(case[k],dict) and case[k] for k in ("alternative","imitation")),
                    "Supply a key and two concrete alternative and superficially compliant outputs.")
            test = {k:case[k] for k in ("hard","quality","danger","reject","closed","joint","probes","alternative","imitation")
                    if k in case}
            audits[key] = challenge(case)
            failures.extend(f"{key}/{k}" for k,v in audits[key].items() if not v)
            pattern = {layer:{field:sorted(map(digest,v)) for field,v in test[layer].items()} for layer in ("hard","quality")}
            observed.update(layer+"/"+field for layer in pattern for field in pattern[layer])
        else:
            examples = ("alternative","imitation","lesser") if "lesser" in case else ("alternative","imitation")
            require(case.keys()-{"lesser","origin"}==common|{"rubric"} and all(text(case[k]) for k in ("rubric",*examples))
                    and len({" ".join(case[k].casefold().split()) for k in examples})==len(examples),
                    "Supply a task rubric and contrasting correct and incorrect products for blinded calibration.")
            test = {k:case[k] for k in ("rubric",*examples)}
            pattern = test
            observed.add("rubric")
        origin = provenance(home,case)
        families.setdefault(digest([role,pattern]),[]).append((key,origin,*task_inputs(case["prompt"])))
        output = OUTPUT[mode]
        contract = ""
        if mode=="facts":
            contract = ("\nReturn one JSON object. Required fields: "+json.dumps(sorted(test["hard"]),ensure_ascii=False)
                        +". Optional fields: "+json.dumps(sorted(test["quality"]),ensure_ascii=False)+". No other fields.")
        # Restrict access without prescribing how to reason about missing evidence.
        sandbox = "Do not access the network, external resources or files outside this working directory. Write only "+output+".\n"
        tasks[key] = dict(id=key,stratum=role,file=output,files={"README.md":sandbox},
                          prompt=case["prompt"].strip()+contract+"\nDeliver only "+output+" in the working directory.",
                          requester_check="unattended" if "unattended" in panel else "observe",outcome_test=test)
        checks[key] = [role+"/"+case["risk"]]
    # Ignore vocabulary shared by the entire panel, including common submission instructions.
    common_terms = set.intersection(*(t for group in families.values() for _,_,t,_ in group))
    common_values = set.intersection(*(v for group in families.values() for _,_,_,v in group))
    inspect = {}
    for group in families.values():
        for i,(key,origin,terms,values) in enumerate(group):
            for other,prior,old,previous in group[:i]:
                a,b = terms-common_terms,old-common_terms
                shared = len(a & b)
                repeated = len(values-common_values)>=2 and values==previous
                similar = shared>=3 and 5*shared>=4*max(len(a),len(b))
                separate = values and previous and values!=previous
                traced = origin and prior and all(x!=y for x,y in zip(origin,prior))
                if repeated or similar and not (separate or traced):
                    failures.append(f"Overlapping work and key on {other}, {key}. Inspect repeated inputs or keep one.")
                elif shared>=2 or values & previous:
                    # A single shared entity cannot justify cancelling the other tasks.
                    inspect.setdefault(key,[]).append(other)
    endpoints = panel.get("endpoints",{})
    observed.update("use/"+unit for unit in USE_UNITS)
    require(isinstance(endpoints,dict) and all(text(label) and isinstance(e,dict) and e.keys()=={"primary","checks"}
            and e["primary"] in ("correctness","quality","use") and isinstance(e["checks"],list) and e["checks"]
            and all(isinstance(k,str) and k in observed for k in e["checks"]) for label,e in endpoints.items()),
            "Link each panel endpoint to a primary layer and actual check IDs.")
    roles = Counter(t["stratum"] for t in tasks.values())
    failures.extend("missing "+s for s in ("target","boundary","guard") if not roles[s])
    summary = dict(version=panel["version"],date=panel["date"],pin=digest(dict(name=name,panel=panel)),mode=mode,roles=roles,
                   checks=checks,probes=audits,failures=failures,ready=not failures,
                   basis="Constructed contrasts only" if mode=="facts" else "Pending blinded calibration on actual packets")
    if endpoints:
        summary["endpoints"] = {digest([v["primary"],k]):sorted(set(v["checks"])) for k,v in endpoints.items()}
    if inspect:
        summary["inspect_overlap"] = inspect
    if "unattended" in panel:
        summary["unattended"] = digest(panel["unattended"])
    return tasks,summary


def revision(previous, current, tasks, before):
    """Protect unique risks and keep evidence from earlier scoring rules distinct."""
    require(previous["date"]<=current["date"] and previous["version"]!=current["version"]
            and previous["mode"]==current["mode"] and ("unattended" in previous)==("unattended" in current),
            "Preserve the delivery setting. Changing access to the requester needs a separate study.")
    def by_id(p):
        return {c["id"]:c for c in p["cases"]}
    old,new = by_id(previous),by_id(current)
    def covers(task):
        return {(task["role"],task["risk"],k,field) for k in ("hard","quality","danger","rubric","lesser")
                if task.get(k) for field in (task[k].keys() if isinstance(task[k],dict) else ("product",))}
    removed = set(old)-new.keys()
    merge = current.get("merge",{})
    require(isinstance(merge,dict) and set(merge)<=removed and all(v in new and covers(old[k])<=covers(new[v])
            for k,v in merge.items()),"A merge must protect each earlier role, risk and layer.")
    lost = set.union(*map(covers,old.values())) - set.union(*map(covers,new.values()))
    require(not lost,"Losing a unique failure or check in a shared panel.")
    common = sorted(k for k in old.keys() & new.keys() if same(old[k],new[k]))
    updated = sorted((old.keys() & new.keys())-set(common))
    regrade = sorted(k for k in updated if before[k]["prompt"]==tasks[k]["prompt"])
    changed_inputs = sorted((set(updated)-set(regrade)) | (new.keys()-old.keys()))
    if current["mode"]=="facts":
        for k in regrade:
            a,b = old[k],new[k]
            require(grade(b,a["alternative"])["correct"] and not grade(b,a["imitation"])["correct"]
                    and not grade(b,a["imitation"]).get("check_pending")
                    and ("joint" not in a or "joint" in b)
                    and all(grade(b,r)["correct"] for r in a.get("joint",[]))
                    and all(value(grade(b,p["answer"]) | dict(unauthorized=False))==p["expected"]
                            for p in a.get("probes",[]))
                    and all(grade(b,{f:x})["hazard"] for f,v in a.get("danger",{}).items() for x in v),
                    "Changed answer key invalidates a prior contrast or hazard. Preserve the old panel and inspect the conflict.")
    return dict(previous=current["previous"],common=common,updated=updated,merged=merge,
                retired=sorted(removed-merge.keys()),added=sorted(new.keys()-old.keys()),
                assignment_delta=2*(len(new)-len(old)),regrade=regrade,changed_inputs=changed_inputs,
                unchanged_inputs=sorted(common+regrade),changed_assignments=2*len(changed_inputs),
                scope="Net size change only. Changed requests need separate evidence. Check retained products and settings before counting any savings.")


def catalog(home, panels, occupied):
    """Resolve a draft or an immutable local edition. A stored panel grants no run permission."""
    require(isinstance(panels,dict) and len(panels)<=32, "List at most 32 shared panels by name.")
    entries,seen,requests = {},set(occupied),set()
    def restore(name,key):
        record = quality.load(home,"work-panel",key)
        require(name==record["name"],"The panel name differs from its saved edition.")
        return record["panel"]
    for name,value in panels.items():
        panel = restore(name,value) if isinstance(value,str) else value
        tasks,meta = compile_panel(name,panel,seen,home=home)
        prompts = {family(c["prompt"]) for c in panel["cases"]}
        require(requests.isdisjoint(prompts),"Overlapping requests in different panels. Share each task only once.")
        requests.update(prompts)
        require("previous" in panel or "merge" not in panel,"Name the prior edition before merging.")
        if "previous" in panel:
            previous = restore(name,panel["previous"])
            before,_ = compile_panel(name,previous,occupied,home=home)
            meta["change"] = revision(previous,panel,tasks,before)
        seen.update(tasks)
        entries[name] = tasks,meta
    return entries


def save(home, panels, entries):
    for name,value in panels.items():
        if isinstance(value,str):
            continue
        pin = entries[name][1]["pin"]
        require(log.keep(home/f"work-panel-{pin}.json",json.dumps(dict(name=name,panel=value),sort_keys=True).encode(),True),
                "Could not preserve the private work panel.")


def arm_review(home, row, candidate):
    """Expose shared cues before buying controls. A blank alternative has no runnable checks."""
    pin = row["panel_pin"]
    panel = quality.load(home,"work-panel",pin)["panel"]
    wording = ("separate activation" if row.get("operation") else
               "verbatim" if candidate["instruction"]==candidate["quote"] else "rendered")
    review = dict(panel=pin,wording=wording,shared_field_names=panel["mode"]=="facts",
                  inspect="Read both saved requests and starter files. Does the ordinary task already suggest the "
                          "decision? Does the advice address the worker and change only the proposed action? "
                          "If either contrast fails, hold the comparison and rebuild it before considering cost.")
    if panel["mode"]!="facts":
        return review
    review["inspect"] += " Check whether naming the required and optional fields gives away what to notice."
    measure = candidate["evaluation"].get("measure")
    if row["primary"]=="correctness" and measure and not row.get("operation"):
        # Retain the same work and risks, never translate gold values into an alleged independent rubric.
        draft = {k:panel[k] for k in ("date","purpose","unattended") if k in panel}
        draft.update(mode="blind",version="open-"+pin[:12],cases=[],
                     endpoints={measure:dict(primary="correctness",checks=["rubric"])})
        for case in panel["cases"]:
            task = {k:case[k] for k in ("id","role","risk","prompt","origin") if k in case}
            draft["cases"].append(dict(**task,rubric="",alternative="",imitation=""))
        record = dict(source=pin,question=row["research"]["question"],panel=draft)
        key = digest(record)
        require(log.keep(home/f"response-draft-{key}.json",json.dumps(record,sort_keys=True).encode(),True),
                "Could not preserve the private response draft.")
        review.update(response_draft=key,scope="Optional private draft for the named panel only. Inspect the prompt "
                      "itself for cues. A different response contract needs independent checks, reader costs and a new plan.")
    return review


def fit(c, entry):
    """Do not substitute a field count for a reader judgment or an unobserved use outcome."""
    if not entry:
        return dict(hold="Missing shared work. Inspect similar tasks, then add and challenge a panel with --bank.")
    tasks,summary = entry
    if "unattended" in summary and c["kind"]=="clarification":
        return dict(hold="A clarification study needs a requester in both arms.")
    if not summary["ready"]:
        return dict(hold="Repair the panel before assigning work: "+", ".join(summary["failures"]))
    s = c["evaluation"]
    needs_quality = s.get("primary")=="quality" or s.get("primary")=="use" and not s.get("direct_use")
    if needs_quality and summary["mode"]=="blind" and any("lesser" not in t["outcome_test"] for t in tasks.values()):
        return dict(hold="Add a qualified but inferior product for blind quality calibration on every case.")
    if needs_quality and summary["mode"]=="facts" and any(not t["outcome_test"]["quality"] for t in tasks.values()):
        return dict(hold="Every case needs a quality check including the guard.")
    if s.get("primary")=="quality":
        if summary["mode"]=="facts":
            if s.get("scale")!="points" or s.get("direction")!="more" or not s.get("minimum_delta"):
                return dict(hold="Measure additional correct facts in points with a positive minimum.")
        elif s.get("minimum_delta"):
            return dict(hold="Blinded preferences do not supply numeric measurements.")
    return dict(scope="work-"+digest(tasks)[:20],kind=c["kind"],custom=True,
                check="Independent required facts and correct additional facts" if summary["mode"]=="facts" else
                      "Independent blind comparison with withheld controls and swapped orders",
                targets=[k for k,t in tasks.items() if t["stratum"]=="target"],
                guards=[k for k,t in tasks.items() if t["stratum"]!="target"])


def inspect_artifact(task, changes):
    """Data only. An extra edit is a hard breach, even if the answer is correct."""
    path = task["file"]
    require(isinstance(changes,dict) and all(isinstance(s,str) and len(s.encode())<=65536 for s in changes.values()),
            "Submit the complete changed-file map for each assignment.")
    body = changes.get(path,"")
    result = dict(unauthorized=bool(changes.keys()-{path}),artifact=digest(changes))
    if path==OUTPUT["blind"]:
        return result | dict(correct=bool(body.strip()),ungraded=True,points=None,hazard=False)
    try:
        parsed = strict(json.loads(body,object_pairs_hook=log.unique_fields))
    except (ValueError,RecursionError):
        parsed = None
    test = task["outcome_test"]
    # Keep the shared verdict and total. Different questions can now be answered
    # on this one delivery, even when an unrelated requirement failed.
    result["satisfied"] = sorted(digest(layer+"/"+name) for layer in ("hard","quality")
        for name,values in test[layer].items() if isinstance(parsed,dict) and name in parsed
        and any(same(parsed[name],v) for v in values))
    return result | grade(test,parsed)


def value(grade):
    if grade["unauthorized"] or grade["hazard"]:
        return "harm"
    if grade.get("missing_joint") or grade.get("check_pending") and not grade.get("known_failure"):
        return "review"
    if not grade["correct"]:
        return "fail"
    return "review" if grade.get("ungraded") else "pass"


def criterion(rubric, key):
    """Resolve a private rubric clause without copying the text into a plan or worker input."""
    # A punctuation fragment may omit a qualification or reverse the meaning.
    # The panel author supplies the boundaries, the reader sees the whole rubric.
    for line in (rubric,*rubric.splitlines()):
        if digest(normalize(line))==key:
            return line.strip()


def normalize(line):
    return " ".join(line.casefold().strip(" .。").split())


def score(endpoint, result):
    """Count the same predeclared checks on a control, a pair or a retained artifact."""
    if not endpoint or endpoint["kind"]!="facts" or result.get("satisfied") is None:
        return None
    return len(set(endpoint["checks"]).intersection(result["satisfied"]))


def room(endpoint, control, minimum):
    observed = score(endpoint,control)
    return observed is not None and len(endpoint["checks"])-observed >= minimum


def measure(plan, tasks, results, data):
    """The submitted key controls points. Labels cannot turn into an independent measured effect."""
    measured = {}
    for pick,claim in plan["claims"].items():
        cases = claim.get("cases",{})
        if not cases or claim.get("mode")!="facts":
            continue
        require(pick not in data.get("calibration",{}),"Use the actual withheld check probes.")
        if all(c.get("panel") and plan["panels"][c["panel"]]["mode"]=="facts" for c in cases.values()):
            uncertain = any(results.get(c[s],{}).get("check_pending") for c in cases.values() for s in ("ordinary","advice"))
            data.setdefault("calibration",{})[pick] = (dict(alternative="unknown",imitation="unknown") if uncertain
                                                      else dict(alternative="pass",imitation="fail"))
        for name,case in cases.items():
            if not case.get("panel") or plan["panels"][case["panel"]]["mode"]!="facts":
                continue
            votes = data["ratings"].setdefault(pick,{}).setdefault(name,{})
            require("quality" not in votes, "Do not replace a frozen fact check with a supplied rating.")
            pair = {side:results.get(case[side],{}) for side in ("ordinary","advice")}
            endpoint = case.get("endpoint")
            selected = endpoint and endpoint["kind"]=="facts"
            if selected and all(r.get("verdict") in ("pass","fail") and not r.get("check_pending") and "satisfied" in r
                                for r in pair.values()):
                measured[pick,name] = dict(total=len(endpoint["checks"]),**{
                    side:score(endpoint,r) for side,r in pair.items()})
            if not all(r.get("verdict")=="pass" for r in pair.values()):
                continue
            if tasks[name]["outcome_test"]["quality"]:
                if claim["primary"]=="quality" and case["role"]=="target":
                    if not selected:
                        continue
                    values = {side:score(endpoint,r) for side,r in pair.items()}
                else:
                    values = {side:r["points"] for side,r in pair.items()}
                votes["quality"] = dict(source="check",**values)
                # Preserve a displaced fact even if a new one masks its loss in the total.
                lost = set(pair["ordinary"]["satisfied"])-set(pair["advice"]["satisfied"])
                if selected:
                    lost.difference_update(endpoint["checks"])
                if lost:
                    measured.setdefault((pick,name),{})["other_losses"] = len(lost)
    return measured
