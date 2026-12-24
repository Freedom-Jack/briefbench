"""Offline comparison of supplied activation traces, never a command or setting launcher."""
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
    require(channel in FACTORS and isinstance(proposal,dict) and proposal.keys()=={"ordinary","advice"}
            and all(isinstance(p,dict) and p.keys()==FIELDS
                    and all(isinstance(p[k],str) and 0<len(p[k].strip())<=2048 for k in FIELDS-{"tools","steps"})
                    and all(isinstance(p[k],list) and len(p[k])<=32 and
                            all(isinstance(x,str) and 0<len(x.strip())<=256 for x in p[k]) for k in ("tools","steps"))
                    and p["tools"]==sorted(set(p["tools"])) for p in proposal.values()),
            "Pin both hosts, versions, effective models, effort, sorted tools, ordered steps, system and native command.")
    a,b = proposal["ordinary"],proposal["advice"]
    changes = {k for k in a if a[k]!=b[k]}
    require(len(changes)==1 and changes<=set(FACTORS[channel]),
            "Isolate one actual intervention and keep all other runtime conditions equal.")
    field, = changes
    if field=="system":
        require(b[field]==candidate["instruction"] and candidate.get("placement")=="system",
                "Use the quoted addition in the system position. Preserve the shared base.")
    if field=="command":
        require(b[field]!="none" and b[field] in candidate["quote"],"Use the documented native command.")
    return dict(field=field,settings={k:digest(v) for k,v in proposal.items()},
                events={k:digest(v[field]) for k,v in proposal.items()},
                basis="Supplied records only. Check origin, authority, native availability and actual activation separately.")


def reconcile(plan,data):
    """Typed event records constrain a supplied comparison. They cannot prove who produced a file."""
    expected = {}
    for row in plan["claims"].values():
        if op:=row.get("operation"):
            for case in row.get("cases",{}).values():
                for side in ("ordinary","advice"):
                    expected[case[side]] = (op["field"],op["settings"][side],op["events"][side])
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
                and isinstance(trace["run"],str) and trace["run"].strip() and trace["run"] not in runs
                and isinstance(trace["events"],list) and all(isinstance(v,dict) and
                    v.keys()=={"factor","observed","status"} and v["factor"] in FIELDS
                    and v["status"] in ("applied","failed","unavailable") for v in trace["events"]),
                "Each job needs a distinct run, observed settings, effective events, product digest and metering.")
        runs.add(trace["run"])
        factor,settings,value = expected[key]
        events = [v for v in trace["events"] if v["factor"]==factor]
        require(trace["usage"]==data.get("costs",{}).get(key) and trace["product"]==digest(
                data.get("artifacts",{}).get(key,data["returns"].get(key))), "Trace and returned work or usage disagree.")
        if digest(trace["settings"])!=settings or len(events)>1:
            statuses[key] = "activation failed"
        elif events:
            statuses[key] = "triggered" if events[0]["status"]=="applied" and digest(events[0]["observed"])==value else "activation failed"
    return {k:v for k,v in data.items() if k!="traces"} | dict(activation=statuses)
