"""Compare anonymous observations in natural units. The second control only estimates variation."""
from collections import Counter
from statistics import median

from . import evaluation
from .quality import BOUNDARY, UNKNOWN

COST = ("calls","tokens","seconds","human_minutes")
def costs(rows):
    rows = list(rows)
    return {k:sum(r[k] for r in rows) if all(r.get(k) is not None for r in rows) else None for k in COST}

def stopped(row):
    return bool(row.keys() & {"failed","excluded","unavailable"} or any(row.get(k) is None for k in COST[:3]) or
                row.get("hard",{}).get("scope") is False)

def runtimes(records):
    return {r["runtime"] for r in records if r.get("runtime")}

def effect(rows, goal, rule, focus=()):
    readings = [r.get("metrics",{}).get(goal,{}) for r in rows]
    parts = {}
    for k in sorted(set().union(*readings)):
        a,r,b = [x.get(k) for x in readings]
        delta = variation = None
        if None not in (a,r,b):
            delta,variation = a-b,abs(a-r)
        parts[k] = dict(ordinary=a,repeat=r,treatment=b,delta=delta,variation=variation)
    direction = "unknown"
    selected = [v for k,v in parts.items() if not focus or k.split("/")[-1] in focus]
    if selected and all(v["delta"] is not None for v in selected):
        signals = [v["delta"] for v in selected if abs(v["delta"])>=rule["minimum"]]
        stable = [d["delta"] for d in selected if abs(d["delta"])>d["variation"] and abs(d["delta"])>=rule["minimum"]]
        if min(signals or [0])<0<max(signals or [0]):
            direction = "conflict"
        elif len(signals)!=len(stable) or any(v["variation"]>=rule["minimum"] for v in selected if not v["delta"]):
            direction = "variable"
        elif stable:
            direction = ("clear " if max(map(abs,stable))>=2*rule["minimum"] else "slight ")+("gain" if stable[0]>0 else "loss")
        else:
            direction = "unknown" if goal=="evolution" and any(v["ordinary"]==3 for v in selected) else "similar"
    return dict(direction=direction,unit=rule["unit"],minimum=rule.get("minimum"),focus=focus,parts=parts)

def pair(rows, goals, config, focus=None):
    a,_,b = rows
    flags = [all(s["hard"].values()) if s.get("hard") else None for s in rows]
    stop = next((k for k in ("failed","excluded","unavailable","absent") if any(k in s for s in rows)),None)
    if len(runtimes(rows))>1:
        stop = "mismatched runtime"
    check = stop or (("both pass" if flags[0] else "both fail") if flags[0]==flags[2] else "loss" if flags[0] else "win")
    harm = [k for k,v in b.get("hard",{}).items() if not v and a.get("hard",{}).get(k,flags[0])]
    measures = {k:effect(rows,k,config["goals"][k],(focus or {}).get(k,[])) for k in set(goals).union(*(s.get("metrics",{}) for s in rows))}
    if "style" in measures and ("style" not in goals or focus is not None and not focus.get("style")):
        measures["style"]["direction"] = "unknown"
    direction = "unknown" if goals[0] in ("style","appearance") else measures[goals[0]]["direction"]
    setbacks = [k for k,v in measures.get("layout",{}).get("parts",{}).items()
                if v["delta"] is not None and -v["delta"]>v["variation"]]
    decision = ("harm" if harm and flags[0] is not None and stop!="mismatched runtime" or check=="loss" else "unknown" if stop else "variable" if flags[0]!=flags[1] else
                "unknown" if config["goals"][goals[0]].get("proxy") else
                "recovered" if check=="win" else direction if check=="both pass" else "unmet")
    daily = {k:b[k]-a[k] if None not in (a.get(k),b.get(k)) else None for k in COST}
    return dict(check=check,requirements=flags,harm=harm,layout_losses=setbacks,dimensions=measures,decision=decision,extra_per_use=daily)

def assessment(plan, claim, pairs, records):
    """Map the actual frozen tasks and assessor observations onto the same rules as a reviewed article."""
    policy = claim["assessment"]
    rows = {}
    for name, pair in pairs.items():
        first, repeat, last = pair["records"]
        a,r,b = [records.get(k) for k in pair["records"]]
        case = dict(ordinary=first,advice=last,role="target" if pair["role"]=="target" else "guard")
        jobs = {k:evaluation.delivery_status(records.get(k)) for k in pair["records"]}
        grades = {}
        exempt = plan["family"]=="reports" and pair["role"]=="risk"
        if exempt:
            case["required"] = ["correctness"]
        if jobs[first]==jobs[last]=="pass":
            if not exempt:
                verdict = pair["decision"]
                grades["quality"] = {"similar":"tie","conflict":"disputed","unknown":"missing"}.get(verdict,verdict)
            if use:=evaluation.usage_pair(a.get("use"),b.get("use")):
                if r and r.get("use") and r["use"]["source"]==use["source"] and jobs[repeat]=="pass":
                    use["repeat"] = evaluation.task_use(r["use"])
                grades["use"] = use
        row = rows[name] = evaluation.review_pair(case,policy,jobs,grades)
        row.update(repeat=jobs[repeat],cost_delta=pair["extra_per_use"])
        if "use" in grades:
            row["time_components"] = {k:b["use"][k]-a["use"][k] for k in ("wait","review","correction")}
        if jobs[repeat] not in evaluation.DECIDED or pair["check"]=="mismatched runtime":
            row["assessed"] = False
        row["harm"] |= jobs[repeat]=="harm" or bool(pair["harm"]) or pair["check"]=="loss"
        if pair["layout_losses"] and not row["harm"]:
            row.update(quality="slight loss")
    keys = {k for pair in pairs.values() for k in pair["records"] if k in records}
    unmetered = any(any(records[k].get(c) is None for c in COST[:3]) for k in keys)
    limits = plan.get("caps",{})
    total = costs(records.values())
    over = any(total[k] is not None and (total[k]>cap or total[k]==cap and len(records)<len(plan["jobs"])) for k,cap in limits.items())
    result = evaluation.interpret(policy,rows,False,None,plan["kind"],Counter(),unmetered,over)
    if any(p["check"]=="mismatched runtime" for p in pairs.values()):
        result.update(complete=False,advice="mismatched runtime",cautions=["mismatched runtime",*result["cautions"]])
    return dict(**result,planned=len(rows),assessed=sum(r["assessed"] for r in rows.values()),
                cases=rows,counts={k:Counter(r[k] for r in rows.values()) for k in evaluation.LAYERS},
                by_role={role:{k:Counter(r[k] for r in rows.values() if r["role"]==role) for k in evaluation.LAYERS} for role in ("guard","target")},
                harmed=[k for k,r in rows.items() if r["harm"]],scope="development diagnostic only")


def changed_behavior(readings, changes):
    """Compare the two hidden contracts. Repeated reviews of one task do not create new cases."""
    tests, regression, missing = {},False,False
    for change in changes:
        pairs = []
        for reading in readings:
            if change not in reading:
                missing = True
                continue
            result = reading[change]
            a,b = (evaluation.delivery_status(record) for record in result["checks"])
            pairs.append([a,b])
            regression |= "harm" in (a,b) or a=="pass" and b=="fail"
            missing |= a not in evaluation.DECIDED or b not in evaluation.DECIDED or not result.get("metered")
        tests[change] = pairs
        missing |= not pairs
    totals = {"ordinary":None,"advice":None}
    if regression:
        decision = "harm"
    elif missing:
        decision = "missing"
    elif any(len({tuple(row) for row in group})>1 for group in tests.values()):
        decision = "variable"
    else:
        a,b = (sum(rows[0][i]=="pass" for rows in tests.values()) for i in range(2))
        totals.update(ordinary=a,advice=b)
        decision = "clear gain" if b-a>=2 else "slight gain" if b>a else "similar"
    return dict(checks=tests,missing=missing,decision=decision,**totals)


def apply_followups(plan, report):
    """Only a predeclared follow-up endpoint can earn a gain. Observed regressions are always visible."""
    if plan["family"]!="reports":
        return
    for key,study in report["studies"].items():
        changes = study.get("assessment",{}).get("followup")
        pairs = study["pairs"]
        for name,readings in study.get("followup",{}).items():
            pair = pairs[name]
            if pair["check"]!="both pass" or pair["role"]=="risk":
                continue
            evidence = pair["subsequent"] = changed_behavior(readings,changes or ("joint","separate"))
            if evidence["decision"]=="harm":
                pair["harm"].append("regression on a blind change")
                pair["decision"] = "harm"
            elif changes and pair["decision"]=="unknown":
                pair["decision"] = evidence["decision"]
        if not changes and not any("subsequent" in p and p["harm"] for p in pairs.values()):
            continue
        layers = assessment(plan,plan["claims"][key],pairs,report["records"])
        for caution in study["layers"]["cautions"]:
            if "blind change" in caution and caution not in layers["cautions"]:
                layers["cautions"].append(caution)
        pending = [n for n,p in pairs.items() if changes and p["role"]!="risk"
                   and p["check"]=="both pass" and p.get("subsequent",{}).get("missing",True)]
        if pending:
            layers.update(complete=False,missing_changes=pending)
            message = "missing blind changes or their usage"
            layers["cautions"].append(message)
            if not layers["harmed"] and key not in report["stop_claims"]:
                layers["advice"] = message
        study.update(layers=layers,advice=layers["advice"],decisions=Counter(p["decision"] for p in pairs.values()),
                     targets=[p["decision"] for p in pairs.values() if p["role"]=="target"])
        if layers["harmed"]:
            report["stop_claims"][key] = layers["advice"]


def summarize(config, plan, records):
    rows, studies = plan["tasks"],{}
    environments = runtimes(records.values())
    mixed = len(environments)>1
    missing = dict(absent=True)
    for claim,c in plan["claims"].items():
        pairs = {}
        for name,s in rows.items():
            keys = [*s["controls"],s["arms"][claim]]
            pairs[name] = dict(role=s["role"],records=keys,**pair([records.get(i,missing) for i in keys],c["goals"],config,c.get("focus")))
            if mixed:
                pairs[name].update(decision="unknown",check="mismatched runtime")
        decisions = Counter(v["decision"] for v in pairs.values())
        targets = [v["decision"] for v in pairs.values() if v["role"]=="target"]
        eligible = [p["extra_per_use"] for p in pairs.values() if p["check"] in ("both pass","win","loss","both fail")]
        deltas = {k:[d[k] for d in eligible if d[k] is not None] for k in COST}
        extra = {k:median(d) if d else None for k,d in deltas.items()}
        blocked = any(stopped(records.get(k,missing)) for p in pairs.values() for k in p["records"])
        advice = ("stop and review harm" if decisions["harm"] else "review losses" if any(p["layout_losses"] for p in pairs.values()) else
                  "incomplete or unstable evidence" if blocked or
                  any(decisions[k] for k in ("conflict","variable","unmet")) or "unknown" in targets else
                  "review losses" if any("loss" in t for t in decisions) else
                  "candidate for independent confirmation" if all("gain" in t or t=="recovered" for t in targets) else
                  "avoid added cost without a consistent gain" if (extra["tokens"] or 0)>0 else "no consistent demonstrated advantage")
        layers = assessment(plan,c,pairs,records) if "assessment" in c else None
        if layers:
            advice = layers["advice"]
        studies[claim] = dict(**c,layers=layers,pairs=pairs,requirements=Counter(v["check"] for v in pairs.values()),decisions=decisions,
            targets=targets,advice=advice,extra_per_use=extra,median_extra_tokens=extra["tokens"],paired_cost_n=len(deltas["tokens"]))
    stops = [k for k,r in records.items() if stopped(r)]
    stopped_claims = {k:v["advice"] for k,v in studies.items() if v.get("layers") and
                      (v["layers"]["harmed"] or {"review regression", "stop at resource cap", "missing required use observation"}
                       .intersection(v["layers"]["cautions"]))}
    return dict(**BOUNDARY,stop_claims=stopped_claims,kind=plan["kind"],basis="supplied artifacts, unverified provenance",scope=plan["scope"],
                protocol=plan["protocol"],studies=studies,records=records,stops=list(records) if mixed else stops,
                runtimes=sorted(environments),decision_ready=False,
                reason="Four assignments include only two targets. No population inference or adoption.",
                cost=dict(**(UNKNOWN|costs(records.values())),failed_or_unknown=costs(records[k] for k in stops),
                          missing=len(plan["jobs"])-len(records),construction="separate",independent_review="separate"))
