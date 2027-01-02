"""Choose from twelve core tasks and compare one instruction on matched work."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys

from briefbench import acceptance as a, admission, log, maintenance, presets, research
from briefbench.errors import ConfigError, require

ROOT = Path(__file__).resolve().parents[1]
bank, session, author, screen = (runpy.run_path(str(ROOT/"scripts"/p)) for p in
                                 ("materials/shared_bank.py","shared_session.py","shared_author.py","screen.py"))
compact = runpy.run_path(str(ROOT/"scripts/materials/compact_bank.py"))
FACTORS = dict(prompt="one additional instruction", information="verified record availability",
               interaction="matched exchanges and a response rule", setting="applied model or effort receipt",
               tools="permission, invocation and result trace", workflow="ordered session and handoff trace")
LINKS = {
    "R08": ("data","prompt","One-shot tests of stated beliefs, no causal claim."),
    "Q07": ("review","prompt","Replay evidence only. This does not test open-ended discovery."),
    "N16": ("repair","prompt","A requested verification record needs command and result traces on both sides."),
    "N11": ("repair","prompt","The comment is a deliverable. A maintenance claim needs a subsequent change."),
    "O01": ("records","prompt","Inline evidence cannot measure cross-application exploration."),
    "N05": ("records","tools","Verify actual service access, result and use."),
    "Q14": ("writing","prompt","Audience-sensitive drafting. Keep the historical allowance hold."),
    "Q12": ("writing","interaction","A final transcript cannot measure mid-course correction."),
    "B04": ("repair","setting","Verify the effective model on each arm."),
    "F22": ("review","workflow","An independent session needs an actual handoff."),
    "N35": (None,"information","Use a calibrated image and the real input resolution."),
    "I02": (None,"workflow","Native command activation is not available here."),
}
PREREQUISITES = {"N11":"subsequent maintenance","N16":"observed verification","O01":"multi-application access"}
BOUNDARY = dict(scope="development", adoption=False, trigger="unmeasured", brief_increment="unmeasured")
HARM = "Any lost qualification, breach or worsening blocks advancement. Inspect every double failure."
STOP = "Stop at the frozen roster, failed session, changed configuration, unknown usage or insufficient reserve."


def private(path):
    require(path and not log.linked(path), "Use a regular private input outside Git.")
    return screen["read_input"](a.private(path),binary=True).decode("utf-8-sig")


def history(key, labels):
    data = bank["read"]("bench/public-evidence.json")
    selected = screen["public_history"](data,key,labels)
    require(key in selected["findings"], "Use a registered public technique ID.")
    entry = selected["findings"][key]
    group, factor, limit = LINKS.get(key,(None,None,"Inspect fit before selection. No automatic assignment."))
    return dict(group=group,factor=factor,limit=limit,id=key,source=entry["source"],topic=entry["topic"][0],stage=entry["stage"],
                requires=PREREQUISITES.get(key),
                finding=entry["note"][0],as_of=selected["findings_date"],admission=selected["admission"].get(key),
                leads=[x["id"] for x in maintenance.search(entry["topic"][0],root=ROOT)],control=False)


def source(args,labels):
    reference = history(args.technique,labels) if args.technique else None
    if str(args.change)=="-":
        change, _, note = sys.stdin.read(65537).strip().partition("\n")
        require(not args.rationale and len(note)<=62000, "Paste the change then its rationale on following lines.")
        change, note = change.strip(), note.strip()
    else:
        note = private(args.rationale).strip() if args.rationale else ""
        change = private(args.change).strip()
    require(0<len(change)<=2048, "Supply one concise change in a private text file.")
    result = dict(basis="research hypothesis",reason=note,change=change,prior=reference,
                  leads=[r["id"] for r in maintenance.search(change,root=ROOT)], attribution="researcher prediction")
    if args.source:
        url = args.url or (reference and reference["source"])
        require(url and screen["source_url"](url) and (not reference or research.source_key(url)==research.source_key(reference["source"])),
                "Match the original public URL to the named technique.")
        raw = private(args.source)
        reading = admission.source(raw,url)
        if args.review_file:
            require(args.pick and args.pick>0 and not args.paragraph, "Select one reviewed passage with --pick.")
            review = log.json_object(private(args.review_file))
            candidates, _ = admission.author_review(reading,raw,review)
            require(args.pick<=len(candidates), "Unknown selection.")
            selected = candidates[args.pick-1]
            require(selected["filter"]["origin"] in ("shown","taught") and selected["kind"] in ("prompt","wording")
                    and selected["filter"].get("category","method") in admission.CORE
                    and not selected["filter"].keys() & {"stop","gap"} and not selected["host"].get("issues")
                    and selected.get("placement","after")=="after" and "operation" not in selected
                    and ("instruction" not in review["candidates"][args.pick-1] or selected["instruction"]==change),
                    "Keep stopped work, runtime proposals and unmatched instructions on their original protocols.")
            passage = selected["quote"]
            result.update(review=a.digest(review),pick=args.pick,condition=selected["condition"])
        else:
            require(not args.pick and str(args.paragraph) in reading["paragraphs"], "Select an exact source paragraph.")
            first,last = reading["paragraphs"][str(args.paragraph)]
            passage = raw[first:last]
            result["paragraph"] = args.paragraph
        result.update(basis="selected passage",source=reading["source"],url=url,quote=passage,
                      related_source_ids=list(research.source_entries(bank["read"]("bench/public-evidence.json"),research.source_key(url))))
    else:
        require(not any((args.paragraph,args.review_file,args.pick,args.url,reference)),
                "Inspect a named technique via catalog first. A comparison needs its source or a separate hypothesis.")
    return result


def prompt(task, change=""):
    body = json.dumps(task["visible"],ensure_ascii=False,sort_keys=True)
    return body+("\n"+change if change else "")


def check(task,value):
    if task["checker"]=="compact":
        return compact["grade"](task,value)
    if task["checker"]=="value":
        return dict(ok=author["matches"](task["key"]["kind"],task["key"]["expected"],value["value"]))
    return bank["grade"](task,value)


def leaks(task, change):
    """Catch literal keys and supplied answers. A researcher must still review semantic hints."""
    protected = [task["risk"]]
    if task["checker"]=="blind":
        protected.extend(task["key"].values())
    if any(len(text)>=12 and text.casefold() in change.casefold() for text in protected):
        return True
    if task["checker"]=="decision":
        value = str(next(iter(task["key"].values())))
        if re.search(r"(?<!\d)"+re.escape(value)+r"(?!\d)",change.replace(",","")):
            return True
    for match in re.finditer(r"\{",change):
        try:
            value,_ = json.JSONDecoder().raw_decode(change,match.start())
        except (ValueError,RecursionError):
            continue
        if session["PACKET"]["conforms"](value,task["schema"]):
            return True
    return False


def roster(args):
    if args.edition=="core":
        require(not args.addition, "Keep private authoring candidates separate from the core edition.")
        seed = private(args.sample_file).strip() if args.sample_file else None
        require(seed is None or 0<len(seed)<=256, "Use one short, private sample seed.")
        tasks = compact["select"](args.group, [s.partition("=")[0] for s in (args.case or [])], seed)
    else:
        require(not args.sample_file, "Private samples apply to the core edition.")
        tasks = bank["panel"](args.group) if args.group else []
    if args.addition:
        original = session["load"](args.addition)
        require(original["mode"]=="author" and original["edition"]==bank["EDITION"]
                and original["implementation"]==session["implementation"](),
                "Use a verified candidate from this edition.")
        verified = session["Session"](original)
        require(not session["usage"](verified.records,original)["over_limit"], "Hold an over-budget candidate.")
        task = author["task"](verified)
        parent = next((x for x in tasks if x["id"]==task["family"]),None)
        if parent:
            task["family"] = parent["family"]
        tasks.append(task)
    if args.case:
        choices = dict(x.partition("=")[::2] for x in args.case)
        require(len(choices)==len(args.case) and choices.keys()<={t["id"] for t in tasks}
                and all(v in bank["ROLES"] for v in choices.values()), "Use distinct --case ID=target, boundary or guard.")
        if args.edition=="core":
            require(all(t["role"]==choices[t["id"]] for t in tasks),
                    "Use the catalog role for each core case. Select a neighboring case for a boundary or guard.")
        tasks = [t | dict(role=choices[t["id"]]) for t in tasks if t["id"] in choices]
    require(tasks and len({a.digest(t["visible"]) for t in tasks})==len(tasks), "Select distinct assignments.")
    return tasks


def reusable(plan):
    """A whole, preselected A roster only. Never select by score or import a foreign control."""
    earlier = session["load"](plan["reuse"])
    require(earlier["mode"]=="study" and not earlier["reuse"] and earlier["share"]
            and all(plan[k]==earlier[k] for k in ("protocol","implementation","host","settings","tasks","edition","tokens","credits",
                                                       "question","factor","primary","minimum","harm","stop"))
            and plan["source"]["change"]!=earlier["source"]["change"], "Incompatible, chained or duplicate comparison.")
    records = session["restore"](earlier)
    require(len(records)==earlier["maximum"] and all(r["ok"] and r["grade"]["ok"] is not None for r in records.values())
            and not session["usage"](records,earlier)["over_limit"],
            "Only a complete metered comparison can supply controls.")
    controls = {}
    for task in plan["tasks"]:
        slot = task["id"]+"-ordinary"
        start = session["read"](session["folder"](earlier["name"])/slot/"start.json")
        require(start["prompt"]==prompt(task) and start["schema"]==task["schema"] and start["role"]=="ordinary",
                "Mismatched ordinary request.")
        controls[slot] = records[slot]
    return controls


def proposal(args, labels):
    session["folder"](args.name)
    agent = presets.AGENTS[args.worker]
    model = next(iter(agent.review_rates))
    edition = compact if args.edition=="core" else bank
    plan = dict(name=args.name,worker=args.worker,model=model,mode=args.action,protocol=session["PROTOCOL"],
                implementation=session["implementation"](),edition=edition["EDITION"],host=None,gaps=[],
                settings=dict(information="identical inline records",interaction="one reply",setting=[model,"medium","standard"],
                              tools=[],workflow="fresh confined session per dispatch",timeout_seconds=300),
                harm=HARM,stop=STOP)
    if args.action=="author":
        need = private(args.need).strip()
        require(need, "Explain the practical decision gap.")
        if args.edition=="core":
            targets = [t for group in compact["GROUPS"] for t in compact["select"](group)]
            plan["inventory_versions"] = {t["id"]:t["check_version"] for t in targets}
        else:
            targets = [t for g in bank["ORIGINS"] for t in bank["panel"](g)]
        plan.update(need=need,discover=args.discover,maximum=5+int(args.discover),
                    inventory={t["id"]:t["visible"] for t in targets},
                    primary="independent solution, sensitivity, invariance and omission checks",minimum="all checks")
    else:
        source_record = source(args,labels)
        tasks = roster(args)
        if args.edition=="core":
            plan["private_sample"] = bool(args.sample_file)
        prior = source_record.get("prior")
        if any(leaks(t,source_record["change"]) for t in tasks):
            plan["gaps"].append("Possible answer or rubric leakage. Review the exact change and remove one-sided facts.")
        if args.factor!="prompt":
            plan["gaps"].append("Requires "+FACTORS[args.factor]+". Text alone cannot activate this condition.")
        elif admission.change(source_record["change"])!="prompt":
            plan["gaps"].append("Verify the activation protocol for this operation.")
        if prior and (prior["admission"] or prior["stage"] in ("hold","scope","review")):
            plan["gaps"].append("Resolve the earlier scope, review or usage hold separately.")
        if prior and (prior["requires"] or prior["factor"] not in (None,args.factor) or admission.change(prior["topic"])!="prompt"):
            plan["gaps"].append(prior["limit"])
        if not source_record["reason"]:
            plan["gaps"].append("Supply --rationale covering fit, counterexample, harm, practical gain and the history gap.")
        if args.question!="technique":
            plan["gaps"].append("Use held-out routing observations or the separate current Brief comparison.")
        if any(t["checker"]=="python" or t["checker"]=="compact" and t["group"]=="repair" for t in tasks):
            if args.account:
                try:
                    grader = compact["PARTS"]["repair"] if args.edition=="core" else bank
                    plan["settings"]["grader"] = grader["runtime"]()
                except (ConfigError, OSError, subprocess.SubprocessError):
                    plan["gaps"].append("Confined Python check unavailable. Keep the repair panel at preview.")
            else:
                plan["settings"]["grader"] = "pending local sandbox check"
        if args.primary=="quality" and any(t["checker"] not in ("blind","schedule") and not t.get("measure") for t in tasks):
            plan["gaps"].append("Missing a comparable quality endpoint.")
        if args.primary=="use":
            plan["gaps"].append("Arrange an independent downstream observer before a use study.")
        require(args.minimum>=1, "Specify the meaningful net number of target wins.")
        readers = len(a.READERS) if any(t["checker"]=="blind" for t in tasks) else 0
        plan.update(source=source_record,tasks=tasks,question=args.question,factor=args.factor,
                    primary=args.primary,minimum=args.minimum,share=args.share_controls,reuse=args.reuse,
                    maximum=(1 if args.reuse else 2)*len(tasks)+readers,readers=readers,
                    challenge=edition["CHALLENGE"] if readers else None)
        require(any(t["role"]=="target" for t in tasks), "Include the intended work population.")
        require(not readers or not args.share_controls, "Open comparisons need fresh pairs.")
        if args.reuse:
            require(args.account and not readers and not args.share_controls,
                    "Only objective studies may import controls. Match the host using --account.")
    calls = plan["maximum"]
    base = session["load"](plan["reuse"]) if plan.get("reuse") else {}
    plan["tokens"] = args.tokens if args.tokens is not None else base.get("tokens",session["RESERVE"]*calls)
    plan["credits"] = args.credits if args.credits is not None else base.get("credits",36+12*calls)
    require(plan["tokens"]>0 and plan["credits"]>0, "Positive token and existing-credit limits required.")
    snap = None
    if args.account:
        plan["host"],snap,_,_ = session["access"](args.worker,model)
    if plan.get("reuse"):
        plan["controls"] = {k:a.digest(v) for k,v in reusable(plan).items()}
    return plan,snap


def preview(plan,snap,detail):
    n = 0 if plan["gaps"] else plan["maximum"]
    public = {k:v for k,v in plan.items() if k not in ("source","host","initial","home","tasks","inventory","challenge","need")}
    public.update(BOUNDARY,model_calls=0,approval_required=True,executable=bool(snap and n),new_calls_up_to=n,
                  estimated_tokens=[n*9000,n*19000],credits_estimate=n*4.6,
                  estimate_basis="Planning range only. 18k uncached input and 1k output per call for the credit estimate.",
                  short=None,weekly=None,billing="existing Business credits only, auto reload off, no key fallback",
                  limits="Between turns only. A final call may exceed the estimate.",
                  preflight="unchecked" if not snap else "verified login, configuration and credit period",
                  version=plan["host"]["version"] if snap else None)
    if "source" in plan:
        public.update(role_calls=dict(ordinary=0 if plan["reuse"] else len(plan["tasks"]),advice=len(plan["tasks"]),
                                      reader=plan["readers"]) if n else {})
        public.update(ordinary="Same delivery with no additional instruction. All methods remain available.",
                      change_sha256=a.digest(plan["source"]["change"]),
                      source=plan["source"] if detail else {k:v for k,v in plan["source"].items() if k not in ("change","quote","reason")},
                      cold_calls=2*len(plan["tasks"])+plan["readers"],reused=len(plan.get("controls",{})),
                      tasks=[{k:v for k,v in t.items() if detail or k not in ("visible","key","schema")} for t in plan["tasks"]])
    else:
        public.update(role_calls=dict(research=int(plan["discover"]),author=1,solver=3,audit=1))
        if "inventory_versions" in plan:
            public["inventory_sha256"] = a.digest(plan["inventory"])
        if detail:
            public["need"] = plan["need"]
            public["inventory"] = plan["inventory"]
    return public


def ballots(run, tasks, deliveries, detail):
    """Batch only the open products. Each reader gets fresh ticket IDs and controls."""
    study = dict(kind="text",challenge=run.plan["challenge"],cases=[
        dict(id=t["id"],prompt=prompt(t),**t["key"]) for t in tasks])
    products = {("draft",t["id"]):{arm:deliveries[t["id"],arm]["response"] for arm in a.ARMS} for t in tasks}
    result = {t["id"]:{} for t in tasks}
    for reader in a.READERS:
        packet,schema,mapping = bank["adapter"]["build_review"](run.pin,"draft",study,products,reader)
        row = run.call("read-"+reader,"reader",packet,schema)
        if row:
            decoded = bank["adapter"]["review_return"](row["response"],mapping)
            for key,record in decoded.items():
                if not detail:
                    record.pop("evidence")
                result[key][reader] = record
    return result


def paired(task, left, right, reviews):
    outcomes = {}
    for side,r in zip(a.ARMS,(left,right)):
        outcomes[side] = r["grade"] if r else dict(ok=None)
    row = dict(id=task["id"],role=task["role"],family=task["family"],checker=task["checker"],
               assigned=2,products=outcomes,quality="ineligible",state="unknown",reviews=reviews)
    if not left or not right:
        return row
    if task["checker"]=="blind":
        result = a.quality_result(*[dict(valid=outcomes[side]["ok"] is not False) for side in a.ARMS],reviews)
        row.update(reader_state=result["state"],disagreement=len({
            (r["ordinary"],r["advice"],r["better"]) for r in reviews.values()})>1)
        for side in a.ARMS:
            if result.get(side) is not None:
                outcomes[side] = dict(ok=result[side])
        if not result["complete"]:
            if all(result.get(side) is True for side in a.ARMS):
                row.update(state="both pass",quality="insufficient")
            return row
    x, y = [outcomes[s]["ok"] for s in a.ARMS]
    if x is None or y is None:
        return row
    row["state"] = {(True,True):"both pass",(False,False):"both fail",
                    (True,False):"ordinary only",(False,True):"advice only"}[x,y]
    if x and y:
        row["quality"] = "unmeasured"
        if measure:=task.get("measure"):
            scores = [outcomes[side].get("score") for side in a.ARMS]
            row["measure"] = measure
            if None in scores:
                row["quality"] = "disputed"
            else:
                delta = scores[0]-scores[1]
                distance = 100*abs(delta)/max(1,*scores) if measure["scale"]!="absolute" else abs(delta)
                row.update(saving=delta, quality="tie" if distance<measure["minimum"] else
                           "advice" if delta>0 else "ordinary")
        elif task["checker"]=="schedule":
            delta = outcomes["advice"]["points"]-outcomes["ordinary"]["points"]
            row.update(point_delta=delta,quality="advice" if delta>0 else "ordinary" if delta<0 else "tie")
        elif task["checker"]=="blind":
            row["quality"] = result["quality"]
    return row


def layers(plan, rows):
    targets = [r for r in rows if r["role"]=="target"]
    eligible = [r for r in rows if r["state"]=="both pass" and r["quality"]!="insufficient"]
    marks = [r["products"][k]["ok"] for r in rows for k in a.ARMS]
    correct = dict(assignments=len(marks),passed=marks.count(True),failed=marks.count(False),unknown=marks.count(None),
                   pairs=dict(Counter(r["state"] for r in rows)),targets=len(targets),
                   excluded=0,authority="Confined reply only. Unauthorized content is a hard failure in the draft rubric.")
    for side in a.ARMS:
        arm = [r["products"][side]["ok"] for r in rows]
        correct[side] = dict(assigned=len(arm),passed=arm.count(True),failed=arm.count(False),unknown=arm.count(None),
                             targets=sum(r["products"][side]["ok"] is True for r in targets))
    quality = dict(eligible=len(eligible),outcomes=dict(Counter(r["quality"] for r in eligible)),
                   insufficient=[r["id"] for r in rows if r["quality"]=="insufficient"],
                   disputes=[r["id"] for r in rows if r.get("disagreement")],
                   assessor="masked development readers, same provider, no independent vendor verdict"
                   if plan["readers"] else "objective where specified")
    def win(r):
        if r["state"]=="advice only":
            return 1
        if r["state"]=="ordinary only":
            return -1
        return 0
    def better(r):
        return {"advice":1,"ordinary":-1}.get(r["quality"],0)
    metric = win if plan["primary"]=="correctness" else better
    harms = [r["id"] for r in rows if win(r)<0 or better(r)<0]
    unknown = correct["unknown"] or any(r["quality"] in ("insufficient","disputed") for r in rows)
    net = sum(map(metric,targets))
    families = {r["family"] for r in targets if metric(r)>0}
    guards = {"boundary","guard"} <= {r["role"] for r in rows}
    shared_failure = bool(correct["pairs"].get("both fail"))
    status = ("hold for harm" if harms else "unresolved" if unknown else
              "inspect shared failure" if shared_failure else
              "seek fresh review" if net>=plan["minimum"] and len(families)>=2 and guards else
              "isolated signal" if net>0 else "no demonstrated increment")
    qualification = dict(Counter(r["state"] for r in targets))
    decision = ("Keep ordinary practice and inspect the losses." if harms else
                "Investigate missing outcomes before deciding." if unknown else
                "Check the delivery contract and both failures before extending this conclusion." if shared_failure else
                "Review fresh work before generalizing." if status=="seek fresh review" else
                "The target signal is too narrow to recommend a change." if net>0 else
                "Ordinary work already passed every target. No additional correctness benefit shown."
                if plan["primary"]=="correctness" and correct["ordinary"]["targets"]==len(targets) else
                "Keep ordinary practice for this comparison.")
    return dict(correctness=correct,quality=quality,harm=harms,primary=plan["primary"],net_target_wins=net,
                decision=decision,
                target_pairs=qualification,winning_families=len(families),has_boundary_and_guard=guards,
                minimum=plan["minimum"],rule_met=status=="seek fresh review",assessment=status,
                limitations="Targets, boundary cases and guards are distinct. No automatic extension or adoption.")


def use_observations(run, deliveries, path, detail, observe):
    """Record a receipt against the delivered product, or inspect a separate private import."""
    summary = dict(assignments=2*len(run.plan["tasks"]),observed=0,actual=0,simulated=0,proxy=0,harm=0)
    home = session["folder"](run.plan["name"])
    rows = []
    if observe:
        key = observe.task,observe.arm
        require(deliveries.get(key), "No verified delivery for this assignment.")
        values = sys.stdin.read(16385)
        fields = values.strip().splitlines()
        require(len(values)<=16384 and len(fields)==4 and all(a.text(x) for x in fields),
                "Supply observer, outcome, cost and evidence as four private input lines.")
        row = dict(task=key[0],arm=key[1],product=a.digest(deliveries[key]["response"]),
                   kind=observe.kind,harm=observe.harm=="yes",**dict(zip(("observer","outcome","cost","evidence"),fields)))
        out = home/(key[0]+"-"+key[1]+".use.json")
        require(not out.exists(), "A use observation is already recorded for this assignment.")
        session["save"](out,dict(pin=run.pin,observations=[row]))
    for data in [session["read"](p) for p in sorted(home.glob("*.use.json"))]+([log.json_object(private(path))] if path else []):
        require(data.keys()=={"pin","observations"} and data["pin"]==run.pin and type(data["observations"]) is list,
                "Bind each observation to this exact comparison.")
        rows.extend(data["observations"])
    seen = set()
    for v in rows:
        key = v["task"],v["arm"]
        require(key not in seen and deliveries.get(key) and v["product"]==a.digest(deliveries[key]["response"])
                and v["kind"] in ("actual","simulated","proxy") and type(v["harm"]) is bool
                and all(a.text(v[k]) for k in ("observer","outcome","cost","evidence")), "Unverified or repeated use record.")
        seen.add(key)
        summary["observed"] += 1
        summary[v["kind"]] += 1
        summary["harm"] += int(v["harm"])
    if rows:
        summary.update(record=a.digest(rows),basis="supplied observations, verify provenance separately",
                       results=[r if detail else {k:r[k] for k in ("task","arm","kind","harm")} for r in rows])
    summary["unmeasured"] = summary["assignments"]-summary["observed"]
    return summary


def study(run, detail=False, observations=None, observe=None):
    plan, deliveries = run.plan, {}
    if run.execute and "grader" in plan["settings"]:
        grader = compact["PARTS"]["repair"] if plan["edition"]==compact["EDITION"] else bank
        require(plan["settings"]["grader"]==grader["runtime"](), "Local grader changed. Preserve the original comparison.")
    controls = reusable(plan) if plan["reuse"] else {}
    require({k:a.digest(v) for k,v in controls.items()}==plan.get("controls",{}), "Control receipts changed.")
    for task in plan["tasks"]:
        name = task["id"]
        arms = a.ARMS[::-1] if a.order(run.pin,"schedule",name,"forward") else a.ARMS
        for side in arms:
            slot = name+"-"+side
            text = prompt(task,plan["source"]["change"] if side=="advice" else "")
            deliveries[name,side] = controls.get(slot) or run.call(slot,side,text,task["schema"],lambda v: check(task,v))
    open_tasks = [t for t in plan["tasks"] if t["checker"]=="blind"]
    reviews = {}
    if open_tasks and all(deliveries[t["id"],side] for t in open_tasks for side in a.ARMS):
        reviews = ballots(run,open_tasks,deliveries,detail)
    rows = []
    for task in plan["tasks"]:
        name = task["id"]
        pair = {side:deliveries[name,side] for side in a.ARMS}
        row = paired(task,*pair.values(),reviews.get(name,{}))
        row.update(activation={k:bool(v) for k,v in pair.items()},
                   authority={k:"reply only" if v else "unverified" for k,v in pair.items()},
                   products_sha256={k:a.digest(v["response"]) for k,v in pair.items() if v})
        if detail:
            row.update(visible=task["visible"],deliveries={k:v["response"] for k,v in pair.items() if v})
        rows.append(row)
    result = layers(plan,rows)
    use = use_observations(run,deliveries,observations,detail,observe)
    if use["harm"]:
        result.update(rule_met=False,assessment="hold for reported use harm",decision="Inspect the reported use harm before proceeding.")
    return dict(**result,rows=rows,use=use,reused_controls=plan.get("controls",{}),
                provenance=preview(plan,None,detail)["source"],question=plan["question"],factor=plan["factor"],
                cases=len(rows),distinct_families=len({r["family"] for r in rows}),
                activation="Verified delivery of wording only. Following it, tools and real use require separate evidence.")


def regrade(name):
    plan = session["load"](name)
    require(plan["mode"]=="study", "Choose a delivery comparison.")
    records = session["restore"](plan)
    if plan["reuse"]:
        controls = reusable(plan)
        require({k:a.digest(v) for k,v in controls.items()}==plan["controls"], "Control receipts changed.")
        records.update(controls)
    results, skipped = {}, {}
    for t in plan["tasks"]:
        if t["checker"] not in ("counts","schedule","decision","replay","compact","python"):
            skipped[t["id"]] = "No objective replay."
            continue
        if t["checker"]=="compact":
            current = compact["replay_case"](t,plan.get("private_sample"))
        else:
            current = next((c for c in bank["panel"](t["group"]) if c["id"]==t["id"]),None)
        if current and all(t[k]==current[k] for k in ("visible","schema","checker")):
            for side in a.ARMS:
                slot = t["id"]+"-"+side
                if (rec:=records.get(slot)) and rec["ok"]:
                    results[slot] = dict(original=rec["grade"],regraded=check(current,rec["response"]))
                else:
                    skipped[slot] = "No usable delivery."
        else:
            skipped[t["id"]] = "Changed contract or unsupported draw."
    return dict(original=a.digest(plan),edition=plan["edition"],current=session["implementation"](),model_calls=0,readings=results,
                skipped=skipped,control_source=plan.get("reuse"),
                basis="retrospective only, unchanged visible work, no control import",**BOUNDARY)


def handle(args, labels):
    if args.action=="catalog":
        if args.edition=="core":
            entries = compact["catalog"](args.group, args.case, args.factor or "prompt")
        else:
            require(not args.case and not args.group and not args.factor, "Use --edition core to filter the catalog.")
            entries = bank["catalog"]()
        result = entries | dict(model_calls=0,conditions=FACTORS,**BOUNDARY)
        if args.technique:
            result.update(history=history(args.technique,labels),reuse="Historical lead. Match claim and conditions first.")
        return result
    if args.action=="regrade":
        return regrade(args.name)
    if args.action in ("study","author"):
        plan,snap = proposal(args,labels)
        result = preview(plan,snap,args.explain)
        pending = maintenance.notice(maintenance.check(os.environ))
        if pending:
            result["maintenance"] = pending
        if args.freeze:
            result["pin"] = session["freeze"](plan,snap)
        return result
    plan = session["load"](args.name)
    execute = args.action=="run"
    if execute:
        require(args.reviewed and args.approve==a.digest(plan) and args.existing_credits==plan["credits"]
                and (args.limit is None or args.limit>0), "Approve the exact reviewed plan and existing credit limit.")
        maintenance.require_review(os.environ)
    run = session["Session"](plan,execute,getattr(args,"limit",None))
    if plan["mode"]=="author":
        require(not getattr(args,"use",None) and args.action!="observe", "Use observations belong to comparison products.")
        result = author["run"](run,args.explain)
        # An invalid choice stops dispatch before the authoring validator runs.
        if any(r.get("reason")=="response outside schema" and r["role"] in ("author","audit")
               for r in run.records.values()):
            result.update(state="human review", reuse_existing=None, reusable=False)
    else:
        result = study(run,args.explain,getattr(args,"use",None),args if args.action=="observe" else None)
    cost = session["usage"](run.records,plan)
    if cost["over_limit"] and "rule_met" in result:
        result.update(rule_met=False,assessment="hold for exceeded budget",decision="Stop and reconcile the exceeded limit.")
    done = result.get("state")!="pending" if plan["mode"]=="author" else len(run.records)==plan["maximum"]
    return dict(**BOUNDARY,**result,pin=run.pin,usage=cost,new_calls=run.started,stop=plan["stop"],
                budget=dict(calls=plan["maximum"],credits=plan["credits"],tokens=plan["tokens"]),
                protocol=plan["protocol"],edition=plan["edition"],implementation=plan["implementation"],
                settings=plan["settings"],version=plan["host"]["version"],
                phase="held" if cost["failures"] or cost["over_limit"] else "complete" if done else "paused")


def edition_option(parser):
    parser.add_argument("--edition", choices=("core","standard"), default="core",
                        help="core (default) has twelve targets in six groups. Use standard for the previous bank.")


def main(argv, labels):
    parser = argparse.ArgumentParser(prog="briefbench bench shared",description=__doc__,allow_abbrev=False)
    actions = parser.add_subparsers(dest="action",required=True)
    catalog = actions.add_parser("catalog",allow_abbrev=False,help="inspect available work and optional source history")
    catalog.add_argument("--technique",type=str.upper)
    edition_option(catalog)
    catalog.add_argument("--group",choices=compact["GROUPS"])
    catalog.add_argument("--case",action="append",default=[])
    catalog.add_argument("--factor",choices=FACTORS)
    descriptions = dict(study="preview or freeze one comparison",author="preview or freeze an independent bank review",
                        run="start or resume one approved plan",report="inspect a study without starting a turn",
                        observe="record product use privately",regrade="recheck stored objective products offline")
    for name, description in descriptions.items():
        p = actions.add_parser(name,allow_abbrev=False,help=description)
        p.add_argument("name")
        p.add_argument("--explain",action="store_true",help="include private material in the output")
        if name in ("study","author"):
            edition_option(p)
            p.add_argument("--worker",choices=[k for k,v in presets.AGENTS.items() if v.review_rates],required=True)
            p.add_argument("--credits",type=int)
            p.add_argument("--tokens",type=int)
            p.add_argument("--account",action="store_true",help="verify the host without starting a turn")
            p.add_argument("--freeze",action="store_true",help="save this exact private plan without running it")
        if name=="study":
            p.add_argument("--sample-file",type=Path,help="draw a new related instance using a private seed file")
            p.add_argument("--group",choices=compact["GROUPS"],help="select two core targets unless --case narrows the roster")
            p.add_argument("--case",action="append",help="choose ID=role, repeat to change the roster")
            p.add_argument("--addition",help="verified private authoring candidate from --edition standard only")
            p.add_argument("--technique",type=str.upper)
            p.add_argument("--source",type=Path)
            p.add_argument("--url")
            p.add_argument("--paragraph",type=int)
            p.add_argument("--review-file",type=Path)
            p.add_argument("--pick",type=int)
            p.add_argument("--change",required=True,type=Path,help="private file, or - for one instruction on line 1 and rationale below")
            p.add_argument("--rationale",type=Path,help="private selection and decision note")
            p.add_argument("--factor",choices=FACTORS,default="prompt")
            p.add_argument("--primary",choices=["correctness","quality","use"],default="correctness")
            p.add_argument("--minimum",type=int,default=2)
            p.add_argument("--question",choices=["technique","trigger","increment"],default="technique")
            p.add_argument("--share-controls",action="store_true")
            p.add_argument("--reuse",help="one complete, compatible study within this home")
        if name=="author":
            p.add_argument("--need",type=Path,required=True)
            p.add_argument("--discover",action="store_true",help="isolate a fresh synthetic request before authoring")
        if name=="run":
            p.add_argument("--approve",required=True)
            p.add_argument("--existing-credits",type=int,required=True,help="attest existing Business credits, auto reload off")
            p.add_argument("--reviewed",action="store_true",required=True,help="confirm source, fairness, rights and required review")
            p.add_argument("--limit",type=int,help="pause after this many new turns")
        if name=="observe":
            p.description = "Read observer, outcome, cost and evidence from four private stdin lines."
            p.add_argument("--task",required=True)
            p.add_argument("--arm",choices=a.ARMS,required=True)
            p.add_argument("--kind",choices=("actual","simulated","proxy"),required=True)
            p.add_argument("--harm",choices=("yes","no"),required=True)
        if name=="report":
            p.add_argument("--use",type=Path,help="private product-bound observations")
    args = parser.parse_args(argv)
    try:
        if args.action in ("run","observe") or getattr(args,"freeze",False):
            session["directory"]().mkdir(mode=0o700,parents=True,exist_ok=True)
            with log.exclusive(session["directory"]()/"pool.lock",wait=False):
                result = handle(args,labels)
        else:
            result = handle(args,labels)
    except (OSError,KeyError,ValueError,TypeError,AttributeError,IndexError,RecursionError):
        raise ConfigError("Check the shared input, private ledger, isolation and concurrent activity. Preserve all receipts.") from None
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    return 0
