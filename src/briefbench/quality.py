"""Scope a quality question before looking at work. Nothing in this module runs submitted code."""
import hashlib, html, json, re
from collections import defaultdict
from pathlib import Path

from . import admission, log, panels
from .errors import require
from .paired_session import digest

BOUNDARY = dict(brief_increment="unmeasured", adoption="not adopted", approved=False, model_calls=0)
UNKNOWN = dict(weekly_percent=None, short_window_percent=None, human_minutes=None)

def load(home, prefix, key, fingerprint=digest):
    require(re.fullmatch("[0-9a-f]{64}",key),"Use an exact record ID.")
    path = home/f"{prefix}-{key}.json"
    require(path.is_file() and not log.linked(path),"Missing or linked private record.")
    require(prefix!="source" or path.stat().st_size<=8*1024*1024,"Check the source record size.")
    with log.file_in(path,"rb") as f:
        data = log.json_object(f.read())
    require(fingerprint(data)==key,"Private record hash changed. Preserve the original.")
    return data

def published(spec, updates, ref, goal=None):
    """Quote a dated finding under its own identifier. Never join it on a lexical hint."""
    if not (entry := updates["entries"].get(ref)):
        return {}
    facts = spec["observations"].get(ref,{})
    stage, run = entry["stage"], entry.get("run")
    measures, practice = facts.get("goals",{}), entry.get("practice")
    goals = [goal] if goal else [*measures,*facts.get("unmeasured",[])]
    def reading(name):
        measured = measures.get(name)
        rule = spec["goals"].get(name,{})
        state = ("disputed" if stage=="review" else "reuse" if stage=="comparison" else "control only") if measured else "unmeasured"
        return dict(state=state,observation=measured,next=rule.get("next") if not measured and not current else None)
    current = admission.history(ref,entry)
    return dict(**BOUNDARY,admission=current,record=ref,stage=stage,date=updates["date"],source=entry["source"],usage_group=run,
                historical_usage=updates["panels"].get(run),scope=facts.get("scope",entry["topic"][0]),
                author_claim=facts.get("author_only"),finding=entry["note"][0],practice=None if current else practice,
                advice=practice["text"][0] if not current and practice and (not goal or goal in measures) else None,
                reconciled=updates.get("reconciled"),comparison_lines=entry.get("comparison_lines",[]),
                execution="blocked" if stage=="hold" else "closed", incremental_calls=0,
                next=current["reason"] if current else spec["stages"].get(stage,"Check the original comparison, population and prerequisite."),
                goals={k:reading(k) for k in goals})

def protocol(root, config, family):
    """The wider comparison lock also covers selection and interpretation, even for the same scorer."""
    group = config["families"][family]
    assets = {file:hashlib.sha256((root/file).read_bytes().replace(b"\r\n",b"\n")).hexdigest() if (root/file).is_file() else None for file in group["assets"]}
    return digest([admission.RULES, *(Path(p).read_text(encoding="utf-8") for p in (admission.__file__,Path(__file__).with_name("evaluation.py"))), config["version"],{k:v for k,v in group.items() if k!="validation"},assets,group["validation"].get("examples"),
                   {k:v for k,v in config["goals"].items() if v["family"]==family}])

def assessor(root, config, family):
    """The constructed checks concern the grading code, task products and declared contrasts only.

    A separate runtime proof still has to match the full protocol and the current environment.
    """
    group = config["families"][family]
    assets = {file:hashlib.sha256((root/file).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
              for file in group["assets"] if file!="src/briefbench/quality.py"}
    return digest([assets,config["version"],{k:v for k,v in group.items() if k!="validation"},
                   {k:material(root,family,group,k) for k in group["cases"]},group["validation"].get("examples"),
                   {k:v for k,v in config["goals"].items() if v["family"]==family}])

def plan(settings, group, tasks, version):
    index = dict(checks={k:[k] for k in tasks},tasks=tasks)
    profile = settings["probe"] | dict(version=group["version"], index=version, bank=digest(tasks),
             targets=group["targets"],guards=[group["guard"]],metric=group["check"])
    panel = panels.select(index,profile)
    return dict(panel=panel,cold=panels.price(panel),warm_if_compatible=panels.price(panel,[s["id"] for s in panel["selected"]]))

def material(root, family, spec, name):
    if family=="pages":
        markup = (root/"scripts/quality_page.html").read_text(encoding="utf-8").split("<!-- checks -->")[0]
        for field,value in zip(("category","title","description","action"),spec["cases"][name],strict=True):
            markup = markup.replace("{{"+field+"}}",html.escape(value))
        return dict(request=spec["request"]+(" "+spec["brand"] if name==spec["guard"] else ""),
                    markup=markup)
    record = json.loads((root/"scripts/materials/project_regressions.json").read_bytes())["CASES"][name]
    return dict(request=record["request"]+" "+spec["request" if name!=spec["guard"] else "narrow"],
                program="\n".join(f"def {fn}(rows):\n    return {record['body']}\n" for fn in ("summarize","preview")))

def variant(config, family, condition):
    growth = config["families"][family]["expand"]
    values = set(map(int,re.findall(growth["pattern"],condition,re.I))) - {growth.get("fixed")}
    if values and values!={growth.get("covered")}:
        size = min(values)
        return size if len(values)==1 and growth["min"]<=size<=growth["max"] else -1

def extend(spec, size):
    growth = spec["expand"]
    extra = growth["request"].format(size)
    spec = spec | dict(version=spec["version"]+"@"+str(size),request=spec["request"]+" "+extra,scope=spec["scope"]+". "+extra)
    if "widths" in spec:
        return spec | dict(widths=[spec["widths"][0],size])
    return spec | dict(batch=size,narrow=spec["narrow"]+" "+extra)

def library(root, settings, variants=(), home=None):
    result = {}
    config = settings["quality"]
    for family,size in [*((f,None) for f in config["families"]),*sorted(set(variants))]:
        spec = config["families"][family]
        version = protocol(root,config,family)
        if not all((root/f).is_file() for f in spec["assets"]):
            continue
        base = validated = assessor(root,config,family)==spec["validation"]["pin"]
        if size:
            spec = extend(spec,size)
            version = digest([version,spec["version"],spec])
            marker = home/("verified-"+version) if home else None
            validated = bool(validated and marker and marker.is_file() and not log.linked(marker))
            if validated:
                proof = load(home,"proof",marker.read_text(encoding="ascii"))
                require(proof["pin"]==version and proof["passed"] is True and proof["examples"],"Check the saved variant validation.")
        visible = {k:material(root,family,spec,k) for k in spec["cases"]}
        require(len({digest(v) for v in visible.values()})==len(visible) and not spec["cases"].keys() & set(spec["reserve"]),
                "Check duplicate material or reserved cases.")
        tasks = {k:dict(group=k,role="risk" if k==spec["guard"] else "ordinary" if k==spec["ordinary"] else "target",
                        grader=spec["version"],input=len(json.dumps(v).encode()),reviewed=validated) for k,v in visible.items()}
        tasks.update({k:dict(group=k,holdout=True) for k in spec["reserve"]})
        result[(family,size) if size else family] = dict(id=spec["version"],base=base,validated=validated,pin=version,visible=visible,spec=spec,
                              plan=plan(settings,spec,tasks,digest([version,visible])) if validated else None)
    return result

def describe(config, candidate):
    """Separate the suggested action from the outcome, including an unfamiliar way of achieving it."""
    from .intake import qualifications
    condition, instruction = candidate["condition"],candidate["instruction"]
    context = candidate.get("context",[])
    text = " ".join([condition,instruction,*(p["text"] for p in context if p["kind"] in ("heading","paragraph","explanation"))])
    explanations = [p["text"] for p in context if p["kind"]=="explanation"]
    intent = " ".join([instruction,*explanations])
    matches = lambda p:bool(re.search(p,text,re.I))
    actions = [k for k,v in config["actions"].items() if re.search(v,instruction,re.I)]
    goals = [k for k,v in config["goals"].items() if re.search(v["match"],intent,re.I)]
    families = [k for k,v in config["families"].items() if re.search(v["context"],condition,re.I)]
    scopes = [condition,*re.findall(config["situations"],instruction,re.I)]
    # A required look can constrain delivery. It never wins a quality comparison.
    if admission.marked("benefit",intent):
        goals.sort(key=lambda g:g in ("style","appearance"))
    if "metric" in candidate:
        require(isinstance(candidate["metric"],str),"Use one named goal.")
        goals = [candidate["metric"]] if candidate["metric"] in config["goals"] else []
    groups = {config["goals"][g]["family"] for g in goals}
    if len(groups)!=1:
        return None,actions,goals,"separate objectives" if goals else None,intent
    group = config["families"][family:=groups.pop()]
    purposes = [] if "metric" in candidate else re.findall(config["purpose"],intent,re.I)
    # An assessor for the action may have no way to observe the stated consequence.
    aims = [p for p in explanations if admission.marked("benefit",p) or admission.marked("direction",p)]
    def covers(goal, aim):
        rule = config["goals"][goal]
        return re.search(rule["match"],aim,re.I) or re.search(rule.get("outcome","(?!)"),aim,re.I)
    if aims:
        goals.sort(key=lambda g:not any(covers(g,p) for p in aims))
    timed = admission.marked("burden",intent)
    mismatch = any(not admission.marked("burden",p) and not covers(goals[0],p) for p in aims)
    outside = re.search(config["unobserved"],intent,re.I) or not re.search(config["goals"][goals[0]].get("direct",""),intent,re.I)
    reason = ("verify required environment" if matches(config["model"]) else
              "identify intervention" if re.search(config["narrative"],instruction,re.I) else
              "verify requested outcome or direction" if outside or mismatch or any(
                  not admission.marked("burden",p) and not any(covers(g,p) for g in goals) for p in purposes) else
              "verify style direction" if goals[0]=="style" and (not re.search(config["avoid"],instruction,re.I) or re.search(config["mixed_style"],instruction,re.I)) else
              "unsupported population" if matches(group["unsupported"]) or variant(config,family,condition)==-1 else
              "verify population" if families!=[family] or any(re.sub(group["scope_words"],"",s,flags=re.I).strip() for s in scopes) else
              "verify additional constraint" if re.search(group["expand"]["pattern"],instruction,re.I) or matches(config["quantity"]) else
              "verify context" if candidate.get("condition_origin") in ("Inferred","Exploratory") or qualifications(candidate) else
              "separate workflow" if candidate.get("kind","wording")!="wording" or matches(config["mixed"]) else
              "review contrast" if candidate.keys() & {"ordinary","population","risk","match","effect"} else None)
    return family,actions,goals,reason," ".join(aims) if aims and not timed else intent

def assess(config, candidate, match, bank, diagnosis):
    family, actions, goals, reason, intent = match
    d,calibrated = diagnosis or {},bank.get("validated")
    group = bank.get("spec",config["families"].get(family,{}))
    available = candidate.get("artifacts",group.get("evidence",[]))
    require(isinstance(available,list) and all(isinstance(x,str) for x in available),"Use a list of available artifact types.")
    results,focus = {},{}
    for name in goals:
        rule = config["goals"][name]
        focus[name] = [k for k,p in rule.get("parts",{}).items() if re.search(p,candidate["instruction"] if name=="style" else intent,re.I)]
        if name=="style" and not re.search(config["avoid"],candidate["instruction"],re.I):
            focus[name] = []
        proxy = rule.get("proxy") or name=="style" and not focus[name]
        missing = sorted(set(rule["needs"])-set(available))
        state = ("unsupported" if reason else "partial" if missing or proxy or not calibrated else "comparable")
        gap = reason or ("calibrate outcome" if proxy else "collect evidence" if missing else "validate grader" if not calibrated else None)
        results[name] = dict(state=state, gap=gap, missing=missing, **{k:v for k,v in rule.items() if k not in ("match","parts","direct","outcome")})
    if not results:
        action = d.get("action")
        state = ("reuse" if action=="reuse" else "partial" if action in ("execution","grader","rescore","ceiling","covered") else "unsupported")
        results["original"] = dict(state=state,gap=None if state=="reuse" else action or "identify outcome",
                                  next=d.get("reason","Identify an observable outcome and a suitable reference."))
    primary = next(iter(results))
    outcome = results[primary]
    return dict(**BOUNDARY,actions=actions,focus=focus,primary=primary,goals=results,family=family,scope=group.get("scope"),risk=group.get("risk"),
                validation=group["validation"]|dict(pin=bank["pin"]) if calibrated and not reason else None,condition_origin=candidate.get("condition_origin"),
                intervention="local source" if diagnosis else "provisional",state=outcome["state"],next=reason or outcome["next"],
                execution="blocked" if reason or d.get("action")=="execution" else "preview only",
                effect="see scoped record" if outcome["state"]=="reuse" else "unmeasured", price=None)

def reviewed(root, settings, home, banks, c, reading):
    """Bind an explicitly selected measurement. Never infer task value or the endpoint from words."""
    from .evaluation import FIELDS, use_guard
    config = settings["quality"]
    spec, measurement = c["evaluation"], c.get("diagnostic")
    if measurement is None:
        a = assess(config,c,(None,[],[],"See the host reading and evaluation plan.",""),{},None)
        return a | dict(variant=None,layer=None,admission=reading), {}
    require(isinstance(measurement,dict) and set(measurement)-{"size"}=={"goal","parts"}
            and measurement["goal"] in config["goals"], "Select an existing diagnostic goal and its measured parts.")
    name, parts = measurement["goal"], measurement["parts"]
    rule = config["goals"][name]
    allowed = rule.get("parts",{})
    require(isinstance(parts,list) and all(isinstance(k,str) and k in allowed for k in parts)
            and len(set(parts))==len(parts), "Choose distinct parts of the selected measurement.")
    family = rule["family"]
    size = measurement.get("size")
    if size is not None:
        limits = config["families"][family]["expand"]
        require(type(size) is int and limits["min"]<=size<=limits["max"] and size!=limits.get("covered")
                and str(size) in re.findall(r"\d+",c["condition"]),
                "Use the exact source size within the supported family range.")
        if (family,size) not in banks:
            banks.update(library(root,settings,[(family,size)],home))
    bank = banks[(family,size) if size else family]
    timed = spec["primary"]=="use"
    guard = use_guard(spec)
    require(not guard or guard["scale"]=="seconds" and guard["direction"]=="less",
            "This panel observes only elapsed seconds through usable delivery. Keep other usage outcomes separate.")
    reason = ("Review design: "+", ".join(reading["issues"]) if reading.get("issues") else
              "An explicit applicable condition and complete specialist comparison are required."
                if (c["condition_origin"]!="Explicit" and not reading.get("transfer")) or not set(FIELDS)<=spec.keys() or spec.get("scope")!="specialist" else
              "Select the stated size or review the material gap." if size is None and variant(config,family,c["condition"]) else
              "A maintenance comparison counts successful subsequent changes in both directions."
              if name=="maintenance" and (spec["primary"]!="quality" or spec.get("scale")!="tasks" or spec["direction"]!="more"
                                        or spec.get("minimum_delta")!=1) else
              "Declare literal edits explicitly. To check later changes use maintenance." if name=="evolution" and spec.get("scale")!="edits" else
              "Use an independently calibrated outcome." if name in ("appearance","style") or allowed and not parts else
              "Freeze time through usable delivery in seconds." if timed and
              (spec.get("scale")!="seconds" or not spec.get("minimum_delta") or spec["direction"]!="less") else
              "Match the declared layer, direction and minimum to the existing measurement."
              if not timed and name!="maintenance" and (spec["primary"]!=("correctness" if name=="interaction" else "quality")
                   or spec["direction"]!=("more" if name=="interaction" else "less")
                   or spec.get("minimum_delta",rule["minimum"])!=rule["minimum"]) else None)
    a = assess(config,c,(family,["host"],[name],reason,""),bank,None)
    a["focus"][name] = parts
    return a | dict(variant=size,layer=spec["primary"],admission=reading,frozen_seconds=spec.get("minimum_delta") if timed else None,
                    caps=spec.get("caps",{}),use_guard=guard,criteria=digest(spec)),bank


def resolver(root, settings, home):
    config, banks = settings["quality"], library(root,settings)
    def resolve(c, diagnosis=None, reading=None):
        if "host" in c:
            return reviewed(root,settings,home,banks,c,c["host"])
        match = describe(config,c)
        family = match[0]
        size = variant(config,family,c["condition"]) if family and not match[3] else None
        key = (family,size) if size else family
        if size and key not in banks:
            banks.update(library(root,settings,[key],home))
        b = banks.get(key,{})
        result = assess(config,c,match,b,diagnosis)
        timed = admission.marked("burden",match[-1])
        result["layer"] = "use" if timed else "correctness" if result["primary"]=="interaction" else "quality"
        reading = reading or admission.read(c)
        if not reading["eligible"] or reading.get("mapping") or reading["activation_required"] or result["primary"] in ("style","appearance"):
            reason = reading["reason"] if not reading["eligible"] or reading.get("mapping") else "Appearance is not an independent outcome. Review the stated benefit."
            if reading["activation_required"] and reading["eligible"]:
                reason = admission.RULES["reasons"]["activation"]
            result.update(execution="blocked")
            if diagnosis is not None:
                result.update(next=reason,state="unsupported",validation=None)
            elif result["primary"] in ("style","appearance") and result["state"]!="unsupported":
                result.update(next=reason)
        return result | dict(variant=size,admission=reading),b
    return resolve

def enrich(root, settings, claims, docs, home):
    """Lock one diagnostic per compatible bank. Count controls once and keep unrelated endpoints separate."""
    gaps, used, groups = defaultdict(list),{},defaultdict(list)
    candidates = {k:docs[x["revision"]]["candidates"][x["pick"]-1] for k,r in claims.items() for x in r["sources"][:1]}
    resolve = resolver(root,settings,home)
    expansion = {}
    for key,c in candidates.items():
        row = claims[key]
        if "host" not in c and "context" not in c and len(row["admission"]["support"])>1:
            local = admission.passage(c,docs[row["sources"][0]["revision"]]["text"])
            if local!=c["quote"]:
                c = c | dict(context=[dict(kind="explanation",text=local.replace(c["quote"],"",1))])
        a,bank = resolve(c,row["diagnosis"],row["admission"])
        if (d:=row.get("research")) and ("value" in c or "filter" in c or c["host"]["role"]=="prediction") and (d["value"]!="investigate" or d["review_history"]):
            a.update(execution="blocked",next=d["why"])
        row["quality"] = a
        family,size = a["family"],a["variant"]
        a.update(condition=row["condition"],intervention=row["intervention"],
                 comparator=settings["probe"]["comparator"] if family else row["ordinary"],variant=size)
        if not row["admission"]["eligible"] or row["admission"].get("mapping") or row["admission"]["activation_required"]:
            continue
        if size and bank.get("base") and a["execution"]!="blocked" and not bank.get("validated") and (a["goals"][a["primary"]]["gap"]=="validate grader" or a["primary"]=="maintenance"):
            expansion.setdefault(bank["pin"],dict(family=family,size=size,claims=[],scope=a["scope"]))["claims"].append(key)
            a.update(next="Validate the shared synthetic variant offline",proposal=bank["pin"])
        for goal,out in a["goals"].items():
            if out["gap"] and goal not in ("style","appearance"):
                gaps[(out["gap"],family or row["family"],goal if family else row["mechanism"])].append(key)
        if family and a["execution"]!="blocked" and a["state"] in ("partial","comparable") and bank.get("plan"):
            p = used[bank["id"]] = bank["plan"]
            a.update(lock=p["panel"]["lock"],price={k:p[k]["calls"] for k in ("cold","warm_if_compatible")})
            groups[bank["id"]].append(key)
    work = [dict(action=gap,family=family,goal=goal,claims=sorted(keys)) for (gap,family,goal),keys in sorted(gaps.items())]
    return dict(**BOUNDARY,protocol=settings["quality"]["version"],panels=used,estimates=forecast(claims,used,groups),expand=expansion,
                gaps=sorted(work,key=lambda r:-len(r["claims"])),basis=settings["quality"]["scope"])

def forecast(claims, used, groups):
    """Quote only the requested candidates. Several consequences may reuse the same deliverable."""
    forecasts = {}
    for panel,keys in groups.items():
        p = used[panel]
        cold,warm = p["cold"],p["warm_if_compatible"]
        count = len({(claims[k]["intervention"],claims[k]["condition"]) for k in keys})
        forecasts[panel] = dict(claims=sorted(keys),control_calls=cold["controls"],**UNKNOWN,**{
            k:{"separate":count*cold[k],"shared":cold[k]+(count-1)*warm[k],"warm":count*warm[k],"complete":0}
            for k in ("calls","tokens","seconds")})
    return forecasts

def source_estimates(inventory, revision):
    claims,diagnostic = inventory["claims"],inventory["quality"]
    own = {k for k,row in claims.items() if any(s["revision"]==revision for s in row["sources"])}
    groups = {panel:selected for panel,p in diagnostic["estimates"].items() if (selected:=own.intersection(p["claims"]))}
    return forecast(claims,diagnostic["panels"],groups)

def estimate_note(estimate):
    calls = estimate["calls"]
    return (f"Conditional estimate · {calls['shared']} shared worker calls including {estimate['control_calls']} controls"
            f" · {calls['warm']} with compatible controls · {estimate['tokens']['shared']:,} cold tokens"
            " · allowance impact unknown · approval required")

def summary(a):
    if not a.get("admission",{}).get("eligible",True):
        return a["next"]
    if a["execution"]=="blocked":
        return a["next"]
    need = ("Set minimum_seconds and record wait, review and correction." if a.get("layer")=="use" else a["next"])
    return f"{a.get('layer','quality')} · {a['primary']} · {a['state']} · {need} · {a['effect']} · {a['execution']}"
