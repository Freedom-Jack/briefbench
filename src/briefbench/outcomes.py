"""Compare anonymous observations in natural units. The second control only estimates variation."""
from collections import Counter
from statistics import median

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
    direction = measures[goals[0]]["direction"]
    setbacks = [k for k,v in measures.get("layout",{}).get("parts",{}).items()
                if v["delta"] is not None and -v["delta"]>v["variation"]]
    decision = ("harm" if harm and flags[0] is not None and stop!="mismatched runtime" or check=="loss" else "unknown" if stop else "variable" if flags[0]!=flags[1] else
                "unknown" if config["goals"][goals[0]].get("proxy") else
                "recovered" if check=="win" else direction if check=="both pass" else "unmet")
    daily = {k:b[k]-a[k] if None not in (a.get(k),b.get(k)) else None for k in COST}
    return dict(check=check,requirements=flags,harm=harm,layout_losses=setbacks,dimensions=measures,decision=decision,extra_per_use=daily)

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
        advice = ("stop and review harm" if decisions["harm"] else "incomplete or unstable evidence" if blocked or
                  any(decisions[k] for k in ("conflict","variable","unmet")) or "unknown" in targets else
                  "review losses" if any("loss" in t for t in decisions) or any(p["layout_losses"] for p in pairs.values()) else
                  "candidate for independent confirmation" if all("gain" in t or t=="recovered" for t in targets) else
                  "avoid added cost without a consistent gain" if (extra["tokens"] or 0)>0 else "no consistent demonstrated advantage")
        studies[claim] = dict(**c,pairs=pairs,requirements=Counter(v["check"] for v in pairs.values()),decisions=decisions,
            targets=targets,advice=advice,extra_per_use=extra,median_extra_tokens=extra["tokens"],paired_cost_n=len(deltas["tokens"]))
    stops = [k for k,r in records.items() if stopped(r)]
    return dict(**BOUNDARY,kind=plan["kind"],basis="supplied artifacts, unverified provenance",scope=plan["scope"],
                protocol=plan["protocol"],studies=studies,records=records,stops=list(records) if mixed else stops,
                runtimes=sorted(environments),decision_ready=False,
                reason="Four assignments include only two targets. No population inference or adoption.",
                cost=dict(**(UNKNOWN|costs(records.values())),failed_or_unknown=costs(records[k] for k in stops),
                          missing=len(plan["jobs"])-len(records),construction="separate",independent_review="separate"))
