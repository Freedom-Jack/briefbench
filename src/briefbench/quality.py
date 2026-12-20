"""Scope a quality question before looking at work. Nothing in this module runs submitted code."""
import hashlib, html, json, re
from collections import defaultdict

from . import log, panels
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
        return dict(state=state,observation=measured,next=rule.get("next") if not measured else None)
    return dict(**BOUNDARY,record=ref,stage=stage,date=updates["date"],source=entry["source"],usage_group=run,
                historical_usage=updates["panels"].get(run),scope=facts.get("scope",entry["topic"][0]),
                author_claim=facts.get("author_only"),finding=entry["note"][0],practice=practice,
                advice=practice["text"][0] if practice and (not goal or goal in measures) else None,
                reconciled=updates.get("reconciled"),comparison_lines=entry.get("comparison_lines",[]),
                execution="blocked" if stage=="hold" else "closed", incremental_calls=0,
                next=spec["stages"].get(stage,"Check the original comparison, population and prerequisite."),
                goals={k:reading(k) for k in goals})

def protocol(root, config, family):
    """A change of assessor, material or claimed sensitivity invalidates its calibration."""
    group = config["families"][family]
    assets = {file:hashlib.sha256((root/file).read_bytes().replace(b"\r\n",b"\n")).hexdigest() if (root/file).is_file() else None for file in group["assets"]}
    return digest([config["version"],{k:v for k,v in group.items() if k!="validation"},assets,group["validation"].get("examples"),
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
        base = validated = version==spec["validation"]["pin"]
        if not all((root/f).is_file() for f in spec["assets"]):
            continue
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
    intent = " ".join([instruction,*(p["text"] for p in context if p["kind"]=="explanation")])
    matches = lambda p:bool(re.search(p,text,re.I))
    actions = [k for k,v in config["actions"].items() if re.search(v,instruction,re.I)]
    goals = [k for k,v in config["goals"].items() if re.search(v["match"],intent,re.I)]
    families = [k for k,v in config["families"].items() if re.search(v["context"],condition,re.I)]
    scopes = [condition,*re.findall(config["situations"],instruction,re.I)]
    if "style" in goals and matches(config["avoid"]) and "appearance" not in goals:
        goals = ["style",*(g for g in goals if g!="style")]
    if "metric" in candidate:
        require(isinstance(candidate["metric"],str),"Use one named goal.")
        goals = [candidate["metric"]] if candidate["metric"] in config["goals"] else []
    groups = {config["goals"][g]["family"] for g in goals}
    if len(groups)!=1:
        return None,actions,goals,"separate objectives" if goals else None,intent
    group = config["families"][family:=groups.pop()]
    purposes = [] if "metric" in candidate else re.findall(config["purpose"],intent,re.I)
    outside = re.search(config["unobserved"],intent,re.I) or not re.search(config["goals"][goals[0]].get("direct",""),intent,re.I)
    reason = ("verify required environment" if matches(config["model"]) else
              "identify intervention" if re.search(config["narrative"],instruction,re.I) else
              "verify requested outcome or direction" if outside or any(not any(re.search(config["goals"][g]["match"],p,re.I) for g in goals) for p in purposes) else
              "verify style direction" if goals[0]=="style" and (not re.search(config["avoid"],instruction,re.I) or re.search(config["mixed_style"],instruction,re.I)) else
              "unsupported population" if matches(group["unsupported"]) or variant(config,family,condition)==-1 else
              "verify population" if families!=[family] or any(re.sub(group["scope_words"],"",s,flags=re.I).strip() for s in scopes) else
              "verify additional constraint" if re.search(group["expand"]["pattern"],instruction,re.I) or matches(config["quantity"]) else
              "verify context" if candidate.get("condition_origin") in ("Inferred","Exploratory") or qualifications(candidate) else
              "separate workflow" if candidate.get("kind","wording")!="wording" or matches(config["mixed"]) else
              "review contrast" if candidate.keys() & {"ordinary","population","risk","match","effect"} else None)
    return family,actions,goals,reason,intent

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
        results[name] = dict(state=state, gap=gap, missing=missing, **{k:v for k,v in rule.items() if k not in ("match","parts","direct")})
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

def resolver(root, settings, home):
    config, banks = settings["quality"], library(root,settings)
    def resolve(c, diagnosis=None):
        match = describe(config,c)
        family = match[0]
        size = variant(config,family,c["condition"]) if family and not match[3] else None
        key = (family,size) if size else family
        if size and key not in banks:
            banks.update(library(root,settings,[key],home))
        b = banks.get(key,{})
        return assess(config,c,match,b,diagnosis) | dict(variant=size),b
    return resolve

def enrich(root, settings, claims, docs, home):
    """Lock one diagnostic per compatible bank. Count controls once and keep unrelated endpoints separate."""
    gaps, used, groups = defaultdict(list),{},defaultdict(list)
    candidates = {k:docs[x["revision"]]["candidates"][x["pick"]-1] for k,r in claims.items() for x in r["sources"][:1]}
    resolve = resolver(root,settings,home)
    expansion = {}
    for key,c in candidates.items():
        row = claims[key]
        a,bank = resolve(c,row["diagnosis"])
        row["quality"] = a
        family,size = a["family"],a["variant"]
        a.update(condition=row["condition"],intervention=row["intervention"],
                 comparator=settings["probe"]["comparator"] if family else row["ordinary"],variant=size)
        if size and bank.get("base") and a["execution"]!="blocked" and a["goals"][a["primary"]]["gap"]=="validate grader":
            expansion.setdefault(bank["pin"],dict(family=family,size=size,claims=[],scope=a["scope"]))["claims"].append(key)
            a.update(next="Validate the shared synthetic variant offline",proposal=bank["pin"])
        for goal,out in a["goals"].items():
            if out["gap"]:
                gaps[(out["gap"],family or row["family"],goal if family else row["mechanism"])].append(key)
        if family and a["execution"]!="blocked" and a["state"] in ("partial","comparable") and bank.get("plan"):
            p = used[bank["id"]] = bank["plan"]
            a.update(lock=p["panel"]["lock"],price={k:p[k]["calls"] for k in ("cold","warm_if_compatible")})
            groups[bank["id"]].append(key)
    work = [dict(action=gap,family=family,goal=goal,claims=sorted(keys)) for (gap,family,goal),keys in sorted(gaps.items())]
    forecasts = {}
    for panel,keys in groups.items():
        p = used[panel]
        cold,warm = p["cold"],p["warm_if_compatible"]
        count = len({(claims[k]["intervention"],claims[k]["condition"]) for k in keys})
        forecasts[panel] = dict(claims=sorted(keys),control_calls=cold["controls"],**UNKNOWN,**{
            k:{"separate":count*cold[k],"shared":cold[k]+(count-1)*warm[k],"warm":count*warm[k],"complete":0}
            for k in ("calls","tokens","seconds")})
    return dict(**BOUNDARY,protocol=settings["quality"]["version"],panels=used,estimates=forecasts,expand=expansion,
                gaps=sorted(work,key=lambda r:-len(r["claims"])),basis=settings["quality"]["scope"])

def summary(a):
    cost = a.get("price")
    return (f"{', '.join(a['actions']) or 'source wording'} · {a['primary']} · {a['state']} · {a['next']} · {a['effect']} · {a['execution']} · "
            + (f"{cost['cold']} cold / {cost['warm_if_compatible']} warm worker calls" if cost else "new cost unknown" if a["state"]!="reuse" else "0 calls"))
