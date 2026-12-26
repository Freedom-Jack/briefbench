"""Offline comparison of supplied activation traces, never a command or setting launcher."""
from collections import defaultdict
import re

from .errors import require
from .paired_session import digest

# One change to the actual process. More complex bundles need an explicit workflow comparison.
FACTORS = {"setting":("model","effort"), "command":("command",), "workflow":("steps",),
           "access":("tools",), "prompt":("system",)}
FIELDS = {"host","version","model","effort","tools","steps","command","system"}


def design(candidate,channel):
    """Pin both effective configurations. Do not treat a suggestion to use a feature as activation."""
    proposal = candidate.get("operation")
    if proposal is None:
        return None
    require(channel in FACTORS and isinstance(proposal,dict) and proposal.keys()-{"together"}=={"ordinary","advice"}
            and all(isinstance(p,dict) and p.keys()==FIELDS
                    and all(isinstance(p[k],str) and 0<len(p[k].strip())<=2048 for k in FIELDS-{"tools","steps"})
                    and all(isinstance(p[k],list) and len(p[k])<=32 and
                            all(isinstance(x,str) and 0<len(x.strip())<=256 for x in p[k]) for k in ("tools","steps"))
                    and p["tools"]==sorted(set(p["tools"])) for p in (proposal["ordinary"],proposal["advice"])),
            "Pin both hosts, versions, effective models, effort, sorted tools, ordered steps, system and native command.")
    a,b = proposal["ordinary"],proposal["advice"]
    changes = {k for k in a if a[k]!=b[k]}
    together = proposal.get("together")
    if "together" in proposal:
        require(channel=="workflow" and len(changes)>1 and isinstance(together,dict)
                and together.keys()=={"parts","reason"} and isinstance(together["reason"],str)
                and 0<len(together["reason"].strip())<=2048 and isinstance(together["parts"],dict)
                and together["parts"].keys()==changes and all(isinstance(q,str) and q.strip()
                    and q in candidate["quote"] for q in together["parts"].values()),
                "For a bundled workflow cite the published support for every changed factor and explain why they belong together.")
        field = "bundle"
    else:
        require(len(changes)==1 and changes<=set(FACTORS[channel]),
                "Isolate one actual intervention and keep all other runtime conditions equal.")
        field, = changes
    if "system" in changes:
        addition = together["parts"]["system"] if together else candidate["instruction"]
        require((together or candidate.get("placement")=="system") and
                b["system"]==(addition if a["system"]=="none" else a["system"]+"\n\n"+addition),
                "Add only the posted instruction in the system position. Preserve the shared base.")
    if "command" in changes:
        excerpt = together["parts"]["command"] if together else candidate["quote"]
        require(b["command"]!="none" and re.search(r"(?<![\w/-])"+re.escape(b["command"])+r"(?![\w/-])",excerpt),
                "Use the documented native command.")
    arms = {"ordinary":a,"advice":b}
    return dict(field=field,factors=sorted(changes),settings={k:digest(v) for k,v in arms.items()},
                events={k:{name:digest(v[name]) for name in sorted(changes)} for k,v in arms.items()},
                basis="Supplied records only. Verify origin, authority, availability and activation separately."
                      +(" The result applies only to the whole workflow. No component attribution." if together else ""))


def check_worker(worker, operation, factors):
    """The trace pins each arm. Shared settings must also describe the declared worker."""
    shared = operation["ordinary"]
    for key,value in worker.items():
        field = "host" if key=="agent" else key
        if field in shared and field not in factors:
            require(value==shared[field],
                    f"Supplied worker and operation disagree on shared {field}. Check both arms before freezing.")


def reconcile(plan,data):
    """Typed event records constrain a supplied comparison. They cannot prove who produced a file."""
    expected = defaultdict(dict)
    settings = {}
    for row in plan["claims"].values():
        if op:=row.get("operation"):
            for case in row.get("cases",{}).values():
                for side in ("ordinary","advice"):
                    job = case[side]
                    require(settings.setdefault(job,op["settings"][side])==op["settings"][side],
                            "A shared observation must have identical effective settings.")
                    # Several questions may share the same control. Preserve all of their checks.
                    expected[job].update(op["events"][side])
    if not expected:
        return data
    traces = data.get("traces",{})
    jobs = set(data["returns"]) | set(data.get("artifacts",{}))
    statuses = dict(data.get("activation",{}))
    require(isinstance(traces,dict) and traces.keys()<=expected.keys() & jobs and statuses.keys().isdisjoint(expected),
            "Provide the effective runtime trace for each reported activation job, without activation labels.")
    runs = set()
    for key in expected.keys() & jobs:
        statuses[key] = "unknown"
        if key not in traces:
            continue
        trace = traces[key]
        require(isinstance(trace,dict) and trace.keys()=={"run","settings","events","product","usage"}
                and isinstance(trace["run"],str) and trace["run"].strip() and trace["run"].strip() not in runs
                and isinstance(trace["events"],list) and all(isinstance(v,dict) and
                    v.keys()=={"factor","observed","status"} and v["factor"] in FIELDS
                    and v["status"] in ("applied","failed","unavailable") for v in trace["events"]),
                "Each job needs a distinct run, observed settings, effective events, product digest and metering.")
        runs.add(trace["run"].strip())
        events = {v["factor"]:v for v in trace["events"]}
        require(trace["usage"]==data.get("costs",{}).get(key) and trace["product"]==digest(
                data.get("artifacts",{}).get(key,data["returns"].get(key))), "Trace and returned work or usage disagree.")
        if (digest(trace["settings"])!=settings[key] or len(events)!=len(trace["events"]) or
                any(v["status"]!="applied" or digest(v["observed"])!=digest(trace["settings"][factor])
                    for factor,v in events.items())):
            statuses[key] = "activation failed"
        elif expected[key].keys()<=events.keys() and all(digest(events[f]["observed"])==v for f,v in expected[key].items()):
            statuses[key] = "triggered"
    return {k:v for k,v in data.items() if k!="traces"} | dict(activation=statuses)
