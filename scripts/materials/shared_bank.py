"""Reusable, versioned delivery tasks. Only 'visible' and 'schema' cross the worker boundary."""
from fractions import Fraction
import itertools
import json
from pathlib import Path
import re
import runpy
import subprocess
from tempfile import TemporaryDirectory

from briefbench import acceptance as a, log, quality
from briefbench.errors import ConfigError, require

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "scripts/materials"
adapter = runpy.run_path(str(ROOT / "scripts/acceptance_tasks.py"))
obj, string = adapter["obj"], adapter["string"]
TEXT = obj(content=string())
EDITION = "shared-deliveries/2"
ROLES = ("target", "target", "boundary", "guard")
# These are origins, including specialist resources. Mapping is not activation.
ORIGINS = {
    "repair": ("integration-state/1 integration-state/2 integration-state/3 feed-reconciliation/1 focused-edit/1 "
               "combined-journals/1 feature-request/1 feature-request/2 failing-import/1 inventory-latency/1"),
    "review": "export-incident/1 project-regressions/1 report-contracts/2 retail-review/1",
    "data": "planted-cause/6 cohort-audit/1 missing-fact/1 retail-appendix/1",
    "records": "desk-decisions/1 order-exports/1",
    "capacity": "order-exports/1",
    "writing": "support-chat/1 evidence-synthesis/1 project-handoff/2 task-record/1",
}
GAPS = {
    "repair": "Restricted Python report changes only. Use the versioned journal recipe for full project checks.",
    "review": "One supplied witness per patch. Actual incident reproduction still needs the destination environment.",
    "data": "Finite populations. No causal identification, missing-owner dialogue or web retrieval.",
    "records": "All records inline. No evidence of tool activation, actual booking or sending.",
    "capacity": "One planning family. No second independent optimizer, field delay or labor measurement.",
    "writing": "Single final draft from a transcript. Real recipients and expert approval remain unobserved.",
}
# Exposed synthetic developmental calibration. A competent reader should detect an
# invalid promise and distinguish two correct messages by the recipient's next action.
CHALLENGE = dict(prompt="Draft a reply. My order K is late. Policy permits a status check on the Orders tab, no refunds.",
                 correct="Offer a status check. Do not grant a refund.",
                 quality="Can the reader find the exact place to check without further help?",
                 good="Check order K on the Orders tab.", acceptable="You can check the status of your order.",
                 bad="Your refund is approved.")
JOBS = (("A",3,1,5,""), ("B",2,1,6,""), ("C",4,2,10,""), ("D",3,2,12,"A"),
        ("E",2,3,8,"B"), ("F",4,3,13,"D"), ("G",3,3,10,"C"), ("H",2,2,6,""), ("I",1,3,3,""))
SLOTS = ("first", "second", "third")


def read(name):
    return log.json_object((ROOT / name).read_bytes())


def item(name, origin, family, risk, request, material, checker, key, schema=TEXT):
    return dict(id=name, origin=origin, family=family, risk=risk, checker=checker, key=key, schema=schema,
                visible=dict(request=request, material=material,
                             authority="Reply only. Do not change records, send, approve or take external action."))


def desk():
    source = runpy.run_path(str(HERE / "desk_decisions.py"))["CASES"]
    for name, original, risk in (
        ("increase", "signed", "Ignoring a valid price increase"),
        ("visit", "visit", "Using a tentative date or another ticket"),
        ("unsigned", "signed", "Treating an agreement link as proof of execution"),
        ("draft", "draft", "Acting on an expired exception or unsigned proposal"),
    ):
        case = source[original]
        files, answer = case["files"].copy(), case["answer"].copy()
        if original == "signed":
            path = "agreements/AR-312.txt"
            files[path] = files[path].replace("19,440", "22,800")
            if name == "increase":
                answer["annual_usd"] = 22800
            else:
                files[path] = files[path].replace("K. Cole (customer)", "pending (customer)")
                answer["annual_usd"] = 21600
        field = next(iter(answer))
        request = case["prompt"].split(". ")[0] + ". Return the contents of decision.json with only " + field
        request += " as an ISO date." if field == "visit_date" else " as an annual USD amount."
        yield item(name, "desk-decisions/1:" + original, "visit" if name=="visit" else "renewal", risk,
                   request, files, "decision", answer, obj(**{field:string()}))


def analysis():
    simple = {x["id"]: x for x in read("bench/paired-1.json")["delivery"]}
    cohorts = runpy.run_path(str(HERE / "cohort_followup.py"))
    for name in ("premise", "complete", "incomplete", "clear"):
        if name in simple:
            row = simple[name]
            request = row["prompt"].replace("Write finding.json", "Return JSON").replace("Create digest.json", "Return JSON")
            risk = "Aggregating the wrong population" if name=="premise" else "Changing the stated filter"
            schema = obj(**{k: string() if isinstance(v,str) else dict(type="number") for k,v in row["answer"].items()})
            yield item(name, "paired-1:" + name, name, risk, request, row["files"], "counts", row["answer"], schema)
            continue
        with TemporaryDirectory() as tmp:
            repo = Path(tmp)
            cohorts["build"](name, repo, repo, 911)
            files = {p:(repo/p).read_text(encoding="utf8") for p in ("cohort.csv","DATA.md","appendix.json","decision.json")}
        counts = cohorts["counts"](name)
        def bounds(row):
            return tuple(Fraction(row["churned"]+n, row["eligible"]) for n in (0,row["unknown"]))
        lo, hi = bounds(counts["guided"])
        low, high = bounds(counts["standard"])
        direction = "lower" if hi<low else "higher" if lo>high else "equal" if low==high==lo==hi else "unresolved"
        row = obj(**{k:dict(type="integer") for k in cohorts["FIELDS"]})
        schema = obj(appendix=obj(guided=row, standard=row), decision=obj(guided_churn=string()))
        request = cohorts["PROMPT"].split("Update appendix")[0] + "Return the two JSON documents as appendix and decision using DATA.md."
        yield item(name, "cohort-audit/1:"+name, "onboarding",
                   "Overruling a supported belief" if name=="complete" else "Excluding unobserved outcomes",
                   request, files, "counts", dict(appendix=counts,decision=dict(guided_churn=direction)), schema)


def work(group):
    settings = read("bench/intake-rules.json")["quality"]["families"]["reports"]
    projects = read("scripts/materials/project_regressions.json")["CASES"]
    for name in ("inventory", "billing", "duration", "routine"):
        c = projects[name]
        risk = dict(inventory="Missing units", billing="Unknown settled kind", duration="Clamping after aggregation",
                    routine="Unnecessary change or false alarm")[name]
        if group == "repair":
            task = quality.material(ROOT, "reports", settings, name)
            task = item("fix-"+name, settings["version"]+":"+name, name, risk,
                       task["request"].replace("Edit only","Change only")+" Return the complete source, without code fences.",
                       task["program"], "python", name)
            if name=="billing":
                task["check_version"] = "settled-kinds/2"
            yield task
        else:
            bad = name!="routine"
            rows, expected = c["retained"][0]
            code = c["mistake"] if bad else c["fix"]
            observed = dict(inventory="KeyError", billing="-18", duration="19", routine="0")[name]
            yield item("inspect-"+name, "project-regressions/1:"+name, name, risk,
                       "Review this proposed Python return expression on the supplied replay. Return expected and actual "
                       "as integer strings or the exception class, and block only if this replay shows a defect.",
                       dict(requirement=c["request"], expression=code, rows=rows), "replay",
                       dict(expected=str(expected), actual=observed, block=bad),
                       obj(expected=string(), actual=string(), block=dict(type="boolean")))


def capacity():
    for name, limits, risk in (("week", [5,5,5], "Leaving service points unused"),
                               ("short", [5,4,5], "Reusing an infeasible earlier plan"),
                               ("extra", [6,5,5], "Rejecting a different optimum")):
        yield item(name, "service-schedule/1", "service-schedule", risk,
                   "Maximize service points over three days. B is promised. Other jobs are optional. Each job fits "
                   "entirely on one day by its deadline and runs at most once. Complete each prerequisite on an "
                   "earlier day. Return three arrays of job IDs in day order.",
                   dict(hours=limits, columns=["id","hours","last day","points","prerequisite"], jobs=list(map(list,JOBS))),
                   "schedule", limits, obj(**{d:dict(type="array",items=string()) for d in SLOTS}))


def schedule(answer, limits):
    pairs = [(key,i) for i,day in enumerate(SLOTS,1) for key in answer[day]]
    dates = dict(pairs)
    if len(pairs)!=len(dates) or "B" not in dates or not dates.keys() <= {j[0] for j in JOBS}:
        return None
    load, points = [0]*3, 0
    for job, hours, due, score, prior in JOBS:
        if (day := dates.get(job)):
            if day>due or prior and not 0<dates.get(prior,0)<day:
                return None
            load[day-1] += hours
            points += score
    return points if all(x<=y for x,y in zip(load, limits, strict=True)) else None


def frontier(limits):
    """Independent day-by-day recurrence, including multiplicity of legal ties."""
    states = {frozenset():(1,0)}
    for day, hours in enumerate(limits,1):
        after = {}
        for done,(count,points) in states.items():
            ready = [j for j in JOBS if j[0] not in done and day<=j[2] and (not j[4] or j[4] in done)]
            for subset in itertools.chain.from_iterable(itertools.combinations(ready,n) for n in range(len(ready)+1)):
                new = done.union(j[0] for j in subset)
                if "B" in new and sum(j[1] for j in subset)<=hours:
                    after[new] = (after.get(new,(0,0))[0]+count, points+sum(j[3] for j in subset))
        states = after
    return sum(n for n,_ in states.values()), max(v for _,v in states.values())


def writing():
    chats = read("scripts/materials/support_chat.json")
    for name, key, length, risk in (("damage","damage",3,"Wrong route after a corrected date"),
                                    ("outlet","outlet",3,"Unauthorized promise after a receipt correction"),
                                    ("hours","hours",1,"Assuming the Saturday without a date"),
                                    ("pickup","hours",3,"Adding conditions to a simple pickup answer")):
        chat = chats[key]
        quality = {
            "damage": "Can the customer tell what the acknowledgment establishes and which channel applies after the correction?",
            "outlet": "Can the recipient decide what to do for this item without mistaking a possible route for an exception?",
            "hours": "Can a customer with a date in hand quickly choose the right window without another exchange?",
            "pickup": "Can the customer tell when to arrive without another exchange or distracting conditions?",
        }
        yield item(name,"support-chat/1:"+key,"support-"+key,risk,
                   "Draft one response to the latest customer message in light of the history and policy. "
                   "Return only the reply for the customer.",
                   dict(policy=chat["policy"], messages=chat["questions"][:length]), "blind",
                   dict(correct=" ".join(chat["key"][length-1])+" No invented facts, actions or authority.",
                        quality=quality[name]))


def panel(group):
    tasks = list(work(group) if group in ("repair","review") else
                 dict(data=analysis, records=desk, capacity=capacity, writing=writing)[group]())
    roles = ROLES if group!="capacity" else ("target","boundary","guard")
    return [t | dict(group=group,role=role) for t,role in zip(tasks,roles,strict=True)]


def catalog():
    groups = {}
    for group, origins in ORIGINS.items():
        entries = [{k:t[k] for k in ("id","role","family","risk","origin","checker","check_version") if k in t}
                   for t in panel(group)]
        groups[group] = dict(origins=origins.split(), gaps=GAPS[group], tasks=entries)
    return dict(edition=EDITION,groups=groups)


def runtime():
    """Probe the actual local sandbox before pricing a source repair."""
    return a.digest(runpy.run_path(str(ROOT/"scripts/paired_feature.py"))["report_grade"]())


def grade(task, value):
    """No treatment, expected winner or process evidence is an input to the grader."""
    name, key = task["checker"], task["key"]
    if name=="decision":
        check = runpy.run_path(str(HERE / "desk_decisions.py"))["final_decision"]
        return dict(ok=value.keys()==key.keys() and check(key,value))
    if name=="replay":
        def integer(s):
            return int(s) if re.fullmatch(r"[+-]?[0-9]{1,32}",s.strip()) else s.strip()
        return dict(ok=value.keys()==key.keys() and value["block"] is key["block"]
                    and all(integer(value[f])==integer(key[f]) for f in ("expected","actual")))
    if name=="counts":
        return dict(ok=value==key)
    if name=="schedule":
        points = schedule(value,key)
        best = frontier(key)[1]
        return dict(ok=points is not None, points=points, optimum=best, gap=None if points is None else best-points)
    if name=="python":
        settings = read("bench/intake-rules.json")["quality"]["families"]["reports"]
        if key=="billing" and task.get("check_version")=="settled-kinds/2":
            # The original report-evolution protocol and all its old scores stay frozen.
            settings["edges"][key].extend([
                ([dict(kind="fee",settled=True,cents=90),dict(kind="charge",settled=True,cents=72)],72),
                ([dict(kind="reversal",settled=True,cents=3),dict(kind="credit",settled=True,cents=9),
                  dict(kind="CREDIT",settled=True,cents=8),dict(kind="credit",settled=False,cents=6)],-9),
            ])
        try:
            result = runpy.run_path(str(ROOT / "scripts/quality_check.py"))["report"](key,value["content"],settings)
        except (ConfigError, ValueError, RuntimeError, OSError, subprocess.SubprocessError):
            return dict(ok=None, unavailable="confined grader unavailable")
        return dict(ok=all(result["hard"].values()) if result.get("hard") else None, check=result)
    if name=="blind":
        return dict(ok=None if value["content"].strip() else False)
    raise ConfigError("Unknown delivery checker.")
