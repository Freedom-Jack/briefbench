"""Freeze visible assignments, measure supplied artifacts offline, and audit unseen cases."""
import argparse, hashlib, json, os, runpy, subprocess
from pathlib import Path

from briefbench import audit, cli, evaluation, log, maintenance, outcomes, quality
from briefbench.errors import ConfigError, UsageError, require
from briefbench.paired_session import digest
from briefbench.quality import load
from briefbench.presets import secret_values
from briefbench.redact import scrub

ROOT = Path(__file__).resolve().parents[1]
read = runpy.run_path(str(ROOT/"scripts/screen.py"))["read_input"]
adapter = runpy.run_path(str(ROOT/"scripts/quality_check.py"))
settings = json.loads((ROOT/"bench/intake-rules.json").read_bytes())
config = settings["quality"]

def save(home, prefix, value):
    key,body = digest(value),json.dumps(value,sort_keys=True,ensure_ascii=False)
    require(scrub(body,secret_values(os.environ))==body and log.keep(home/f"{prefix}-{key}.json",body.encode(),True),
            "Use immutable private files without credentials outside Git.")
    return key

def checked(home, key, pin, runtime):
    proof = load(home,"proof",key)
    require(proof["passed"] is True and proof["pin"]==pin and proof["runtimes"]==[runtime],"Wrong runtime check.")
    return proof

def saved(home, group):
    records = {}
    for key,job in group["jobs"].items():
        path = home/("score-"+key)
        require(not log.linked(path),"Refusing a linked result.")
        if not path.exists():
            continue
        score = records[key] = load(home,"observation",path.read_text(encoding="ascii"))
        receipt = load(home,"receipt",score["receipt"])
        load(home,"packet",job["packet"])
        require(score["job"]==key and receipt["packet"]==job["packet"] and
                receipt.get("use")==score.get("use") and all(receipt[k]==score[k] for k in outcomes.COST),"Wrong observation.")
        if group["kind"]=="development" and score.get("runtime") and not score.get("unavailable"):
            checked(home,score["calibration"],group["protocol"],score["runtime"])
        if image:=score.get("screenshot"):
            png = home/(image+".png")
            require(not log.linked(png) and hashlib.sha256(png.read_bytes()).hexdigest()==image,"Missing or changed capture.")
    return records

def bank(home, family, size):
    key = (family,size) if size else family
    return quality.library(ROOT,settings,[key] if size else [],home)[key]

def observed(kind,*args):
    try:
        return adapter[kind](*args)
    except (RuntimeError,ValueError,subprocess.SubprocessError,OSError,ConfigError) as exc:
        reason = ("Read-only Python grading requires macOS or Linux with bubblewrap."
                  if isinstance(exc,ConfigError) and "read-only sandbox" in str(exc) else "grader failed")
        return dict(unavailable=reason,**({"passed":False} if kind=="validate" else {}))

def calibration(home, family, bank, runtime=None):
    """Cache only successful reference checks under the actual adapter and runtime."""
    def marker(env):
        return home/("calibrated-"+digest([bank["pin"],env]))
    if runtime and (slot:=marker(runtime)).is_file():
        require(not log.linked(slot),"Check the local calibration record.")
        return checked(home,slot.read_text(encoding="ascii"),bank["pin"],runtime)
    proof = observed("validate",config,family,bank)
    if proof["passed"] and bank["base"] and proof["pin"]==bank["pin"]:
        env, = proof["runtimes"]
        require(log.keep(marker(env),save(home,"proof",proof).encode(),True),"Calibration changed in the same environment.")
    return proof

def grow(home):
    verified = {}
    queue = maintenance.catalog(os.environ,root=ROOT).get("quality",{}).get("expand",{})
    for pin,draft in sorted(queue.items(),key=lambda item:-len(item[1]["claims"])):
        b = bank(home,draft["family"],draft["size"])
        require(b["pin"]==pin,"Recheck the proposed extension.")
        result = calibration(home,draft["family"],b)
        verified[pin] = dict(**draft,validation=save(home,"proof",result),passed=result["passed"])
        if result["passed"]:
            require(log.keep(home/("verified-"+pin),verified[pin]["validation"].encode(),True),"Cannot preserve the variant check.")
    return dict(**quality.BOUNDARY,variants=verified,current=maintenance.catalog(os.environ,root=ROOT).get("quality"))

def pending_jobs(plan, status):
    """Keep shared controls while any active comparison needs them. Never shrink the denominator."""
    if status["stops"]:
        return set()
    active = plan["claims"].keys() - status["stop_claims"].keys()
    return {job for t in plan["tasks"].values() for key in active
            for job in [*t["controls"], t["arms"][key]]} - status["records"].keys()


def plan(home, data):
    caps = evaluation.validate_caps(data.pop("caps")) if "caps" in data else {}
    minimum = data.pop("minimum_seconds",None)
    require(minimum is None or evaluation.magnitude(minimum) and minimum>0,"Specify a positive minimum time saving.")
    inventory = maintenance.catalog(os.environ,root=ROOT).get("claims",{})
    held = {}
    if set(data)=={"source","kind","settings"}:
        source = data.pop("source")
        matches = {k:r["quality"] for k,r in inventory.items() if any(x["revision"]==source for x in r["sources"])}
        require(matches,"Use a saved article revision.")
        held = {k:quality.summary(q) for k,q in matches.items() if not q.get("lock")}
        data["claims"] = sorted(matches.keys()-held.keys())
    context, kind, chosen = data["settings"], data["kind"],data["claims"]
    require(set(data)=={"settings","claims","kind"} and kind in ("synthetic","development") and
            set(context)=={"worker","version","model","effort","tools","budget","isolation"} and
            all(isinstance(x,str) and x.strip() for x in context.values()) and isinstance(chosen,list)
            and (chosen or held) and len(chosen)==len(set(chosen))<=256, "Specify unique claims, sample origin and exact worker settings.")
    timed = any(q.get("use_guard") or minimum and q.get("layer")=="use"
                for k in chosen for q in [inventory.get(k,{}).get("quality",{})])
    groups = {}
    for key in sorted(chosen):
        q = (row:=inventory.get(key,{})).get("quality",{})
        require(q.get("lock") and q["execution"]=="preview only","Save a source with an eligible scoped diagnostic before planning.")
        b = bank(home,family:=q["family"],q["variant"])
        panel = b["plan"]["panel"]
        require(panel["lock"]==q["lock"] and len(panel["selected"])==4,"Check the current panel.")
        group = groups.setdefault(b["id"],dict(tasks={},claims={},jobs={},kind=kind,settings=context,family=family,
            scope=q["scope"],protocol=b["pin"],panel=q["lock"],variant=q["variant"],caps=caps,timed=timed))
        if q.get("criteria"):
            require(all(k in caps and caps[k]<=v for k,v in q["caps"].items()),
                    "Respect the reviewed resource limits for every selected claim.")
            require(not q["frozen_seconds"] or minimum==q["frozen_seconds"],"Keep the reviewed time threshold.")
        if q["layer"]=="use" and minimum is None:
            held[key] = "Set minimum_seconds for observed time through usable delivery, including correction."
            continue
        rule = config["goals"][q["primary"]]
        policy = dict(use_scale="seconds",primary=q["layer"],required=list(evaluation.layers_for(q["layer"])),direction="less",
                      scale="seconds" if q["layer"]=="use" else rule.get("unit"),endpoint=q["primary"],
                      minimum_delta=minimum if q["layer"]=="use" else rule.get("minimum"))
        if q["primary"]=="maintenance" and q.get("criteria"):
            policy.update(direction="more",scale="tasks",minimum_delta=1,followup=["joint","separate"])
        if q.get("use_guard"):
            policy["use_guard"] = q["use_guard"]
        item = dict(assessment=policy,goals=list(q["goals"]),**{k:q[k] for k in ("actions","condition","intervention","risk","focus")})
        if q.get("criteria"):
            item["criteria"] = q["criteria"]
        sources = [(r["revision"],r["pick"]) for r in row["sources"]]
        if prior:=next((v for v in group["claims"].values() if all(v[k]==item[k] for k in item)),None):
            prior["sources"].extend(sources)
            continue
        group["claims"][key] = dict(item,sources=sources)
        revision,pick = sources[0]
        source = load(home.parent/"maintenance","source",revision,maintenance.digest)["candidates"][pick-1]
        for case in panel["selected"]:
            name = case["id"]
            def assign(index, advice=None):
                packet = dict(task=b["visible"][name])
                if advice:
                    packet["instruction"] = source["instruction"]
                ref = save(home,"packet",packet)
                job = digest([kind,context,q["lock"],name,index,ref,timed,caps])
                group["jobs"][job] = dict(case=name,packet=ref)
                return job
            if name not in group["tasks"]:
                group["tasks"][name] = dict(role=case["role"],controls=[assign(i) for i in range(2)],arms={})
            group["tasks"][name]["arms"][key] = assign(q["condition"],True)
    unit = settings["probe"]["unit"]
    batches = {}
    for g in groups.values():
        if not g["claims"]:
            continue
        bid = save(home,"plan",g)
        status = measure(home,bid)
        prior,stopped,blocked = status["records"],status["stops"],status["stop_claims"]
        pending = len(g["jobs"])-len(prior)
        remaining = pending_jobs(g,status)
        todo = {k:dict(packet=row["packet"],answer=None,outside=None,**dict.fromkeys(outcomes.COST))
                for k,row in g["jobs"].items() if k in remaining}
        if timed:
            for pending_job in todo.values():
                pending_job["use"] = None
        batches[bid] = dict(assessments={k:r["assessment"] for k,r in g["claims"].items()},
            timing="Non-overlapping wait, review and correction seconds through usable delivery" if timed else None,
            caps=caps,stop_claims=blocked,withheld=pending-len(todo),family=g["family"],claims=list(g["claims"]),tasks=g["tasks"],reused=len(prior),stops=stopped,
            historical=outcomes.costs(prior.values()),remaining=dict(**quality.UNKNOWN,calls=len(todo),**{k:v*len(todo) for k,v in unit.items()}),
            template=dict(batch=bid,settings=digest(context),returns=todo))
    return dict(**quality.BOUNDARY,batches=batches,held=held,notice="Local packets only. Never send the plan, hidden tests or other answers to workers.")

def valid_cost(record):
    return (all(record[k] is None or type(record[k]) in (int,float) and 0<=record[k]<=10**12 for k in outcomes.COST)
            and all(record[k] is None or type(record[k]) is int for k in ("tokens","calls")))

def evaluate(home, group, key, record, memo, bank):
    family,spec = group["family"],bank["spec"]
    job = group["jobs"][key]
    require(record["packet"]==job["packet"] and set(record)-{"use"}=={"packet","answer","outside",*outcomes.COST}
        and valid_cost(record) and type(record["outside"]) is bool, "Supply a matching packet, usage and scope declaration.")
    load(home,"packet",job["packet"])
    if record.get("use") is not None:
        evaluation.task_use(record["use"])
        require(group["kind"]!="synthetic" or record["use"]["source"]=="simulation","A synthetic run cannot measure a real user.")
    reply = record["answer"]
    if isinstance(reply,dict) and set(reply)=={"excluded"} and reply["excluded"] in ("access","setup","interrupted"):
        grade = reply
    elif reply is None:
        grade = dict(failed="missing deliverable")
    elif record["outside"]:
        grade = dict(hard=dict(scope=False),metrics={})
    else:
        require(isinstance(reply,str) and len(reply.encode())<=32768, "Use one UTF-8 file up to 32 KiB.")
        name,marker = job["case"],(job["case"],reply)
        if marker not in memo:
            memo[marker] = observed("report",name,reply,spec) if family=="reports" else observed("page",name,reply,spec,home)
        grade = memo[marker]
        if group["kind"]=="development" and (env:=grade.get("runtime")):
            if env not in memo:
                proof = calibration(home,family,bank,env)
                memo[env] = (dict(calibration=digest(proof)) if proof["passed"] and proof["runtimes"]==[env]
                             else dict(unavailable="runtime calibration failed"))
            grade = grade | memo[env]
    return dict(**grade,use=record.get("use"),job=key,receipt=save(home,"receipt",record),**{k:record[k] for k in outcomes.COST})

def measure(home, batch, data=None):
    plan = load(home,"plan",batch)
    current = bank(home,plan["family"],plan["variant"])
    require(current.get("validated") and current["pin"]==plan["protocol"] and current["plan"]["panel"]["lock"]==plan["panel"],
            "The current method differs from the frozen one. Use the original version.")
    records = saved(home,plan)
    if data is not None:
        require(set(data)=={"settings","batch","returns"} and data["settings"]==digest(plan["settings"]) and
                data["returns"] and data["returns"].keys()<=plan["jobs"].keys()-records.keys(),"Check the job IDs, settings and prior returns. No replacement.")
        earlier = outcomes.summarize(config,plan,records)
        require(data["returns"].keys()<=pending_jobs(plan,earlier),"Panel stopped. Preserve missing jobs and original costs.")
        memo = {}
        pending = {k:evaluate(home,plan,k,v,memo,current) for k,v in data["returns"].items()}
        for k,v in pending.items():
            require(log.keep(home/("score-"+k),save(home,"observation",v).encode(),True),"Conflicting frozen result.")
        records.update(pending)
    result = dict(batch=batch,**outcomes.summarize(config,plan,records))
    for link in sorted(home.glob("reviewed-"+batch+"-*")):
        require(not log.linked(link),"Check the independent review pointer.")
        token = link.name.rsplit("-",1)[-1]
        review = load(home,"deep",link.read_text(encoding="ascii"))
        mapping = load(home,"mapping",token)
        require(mapping["batch"]==batch and mapping["index"]==review["index"]
                and load(home,"ratings",review["receipts"])["review"]==token,"Check the paired review evidence.")
        result.setdefault("independent",{})[token] = dict(cost=review["cost"],basis=review["basis"])
        for ref,details in review["index"].items():
            reading = review["pairs"][ref]
            for k in [details["claim"],*details.get("also",[])]:
                study = result["studies"][k]
                name = details["case"]
                require(digest(study["pairs"][name]["records"])==ref,"Mismatched follow-up case.")
                study.setdefault("followup",{}).setdefault(name,[]).append(reading)
                if "reason" in reading:
                    continue
                if mapping["code"]:
                    states = [[evaluation.delivery_status(s) for s in r["checks"]] for r in reading.values()]
                    caution = ("regression on a blind change" if any(a=="pass" and b=="fail" or b=="harm" for a,b in states)
                               else "missing blind change" if any(s not in evaluation.DECIDED for pair in states for s in pair) else None)
                else:
                    caution = ("unresolved blind reading" if reading["disputed"] or reading["votes"].get("unknown")
                               else "review blind disagreement" if reading["votes"].get("ordinary") else None)
                if caution:
                    layers = study["layers"]
                    if caution not in layers["cautions"]:
                        layers["cautions"].append(caution)
                    if layers["complete"] and not layers["harmed"] and "review regression" not in layers["cautions"]:
                        study["advice"] = layers["advice"] = caution
                    layers["inclusion"] = "exclude" if layers["harmed"] else "defer"
    outcomes.apply_followups(plan,result)
    return result

def blind(home, data):
    """Prepare anonymous follow-ups or counterbalanced image ballots. The private map never travels."""
    import secrets
    batch, people = data["batch"],data["reviewers"]
    result,plan = measure(home,batch),load(home,"plan",batch)
    code = plan["family"]=="reports"
    spec = bank(home,plan["family"],plan["variant"])["spec"]
    active = result["studies"].keys() - result["stop_claims"].keys()
    require(set(data)=={"batch","reviewers","audience","settings"} and data["audience"].strip() and data["settings"].strip()
            and isinstance(people,list) and all(isinstance(p,str) and p.strip() for p in people)
            and 2<=len(people)==len({p.strip().casefold() for p in people})<=64
            and active and not result["stops"] and not pending_jobs(plan,result),
            "Complete the active comparisons and specify distinct independent reviewers, audience and matched conditions.")
    index = home/("blind-"+digest([data,sorted(active)]))
    require(not log.linked(index),"Check the private review map.")
    if index.exists():
        return load(home,"review",index.read_text())
    links, jobs, outside, index_by_pair = {},{},{},{}
    def add(ident, packet, worker):
        if ident not in links:
            links[ident] = key = secrets.token_hex(16)
            jobs[key] = dict(packet=save(home,"anonymous",packet),reviewer=digest(worker),answer=None,**dict.fromkeys(outcomes.COST))
        return links[ident]
    for claim,study in result["studies"].items():
        if claim not in active:
            continue
        for name,p in study["pairs"].items():
            first,_,last = p["records"]
            ref = digest(p["records"])
            if ref in index_by_pair:
                index_by_pair[ref].setdefault("also",[]).append(claim)
                continue
            index_by_pair[ref] = dict(case=name,claim=claim,role=p["role"])
            a,b = [result["records"][k] for k in (first,last)]
            if p["check"]!="both pass" or code and name==spec["guard"]:
                outside[ref] = dict(reason=p["check"] if p["check"]!="both pass" else "scope guard")
                continue
            tasks = outside[ref] = {}
            if code:
                for which,change in adapter["changes"](spec["cases"][name]).items():
                    jobs_for_change = tasks[which] = []
                    for i,record in enumerate((a,b)):
                        text = load(home,"receipt",record["receipt"])["answer"]
                        packet = dict(program=text,change=change,request=spec["followup"])
                        jobs_for_change.append(add(digest([record["job"],which]),packet,people[(i+list(spec["cases"]).index(name))%len(people)]))
            else:
                order = secrets.randbelow(2)
                for i,person in enumerate(people):
                    flip = (order+i)%2
                    pair = [a["screenshot"],b["screenshot"]][::1-2*flip]
                    packet = dict(images=pair,audience=data["audience"],purpose=spec["cases"][name],request=spec["followup"])
                    tasks[add(digest([ref,person]),packet,person)] = flip
    private = save(home,"mapping",dict(batch=batch,code=code,index=index_by_pair,pairs=outside,jobs=jobs,settings=digest(data["settings"]),audience=digest(data["audience"])))
    view = dict(**quality.BOUNDARY,assignments=len(jobs),template=dict(review=private,settings=digest(data["settings"]),returns=jobs))
    require(log.keep(index,save(home,"review",view).encode(),True),"Check the frozen review.")
    return view

def review(home, data):
    from collections import Counter
    key, records = data["review"],data["returns"]
    mapping = load(home,"mapping",key)
    plan = load(home,"plan",mapping["batch"])
    runtimes = measure(home,mapping["batch"])["runtimes"]
    spec = bank(home,plan["family"],plan["variant"])["spec"]
    path = home/("closed-"+key)
    require(not path.exists() and not log.linked(path) and mapping["jobs"].keys()==records.keys() and mapping["settings"]==data["settings"],
            "Use the original blind settings and all assignments once.")
    packets, scores, pairs = {},{},{}
    for job,entry in records.items():
        original = mapping["jobs"][job]
        require(entry.keys()==original.keys() and all(entry[k]==original[k] for k in ("packet","reviewer")) and valid_cost(entry),
                "Use each assigned packet and reviewer with their measured usage.")
        packets[job] = load(home,"anonymous",entry["packet"])
    for ref,tasks in mapping["pairs"].items():
        if "reason" in tasks:
            pairs[ref] = tasks
        elif mapping["code"]:
            name = mapping["index"][ref]["case"]
            pairs[ref] = {}
            for change,jobs in tasks.items():
                for j in jobs:
                    if j not in scores:
                        answer = records[j]["answer"]
                        require(answer is None or isinstance(answer,str) and len(answer.encode())<=32768,"Use a follow-up program or null for failure.")
                        scores[j] = observed("report",name,answer,spec,packets[j]["change"]) if answer else dict(failed=True)
                        if "runtime" in scores[j] and scores[j]["runtime"] not in runtimes:
                            scores[j] = dict(unavailable="mismatched runtime")
                a,b = jobs
                pairs[ref][change] = dict(jobs=jobs,checks=[scores[j] for j in jobs],
                    metered=all(records[j][k] is not None for j in jobs for k in outcomes.COST[:3]),
                    delta={k:records[b][k]-records[a][k] if None not in (records[b][k],records[a][k]) else None for k in outcomes.COST})
        else:
            votes = Counter()
            for j,flip in tasks.items():
                vote = records[j]["answer"]
                require(vote in ("left","right","tie","unknown"),"Mark left, right, tie or unknown.")
                votes[vote if vote in ("tie","unknown") else ("ordinary" if (vote=="right")==flip else "treatment")]+=1
            pairs[ref] = dict(votes=votes,disputed=len(votes.keys()-{"unknown"})>1,orders=Counter(tasks.values()))
    result = dict(**quality.BOUNDARY,kind=plan["kind"],index=mapping["index"],audience=mapping["audience"],pairs=pairs,cost=outcomes.costs(records.values()),
                  receipts=save(home,"ratings",data),basis="supplied independent work, identity and blinding require external confirmation")
    ref = save(home,"deep",result).encode()
    require(log.keep(path,ref,True) and log.keep(home/("reviewed-"+mapping["batch"]+"-"+key),ref,True),
            "The blind review is immutable.")
    return result

def holdout(home, op, data):
    public = json.loads((ROOT/"bench/public-evidence.json").read_bytes())
    if op=="freeze":
        frozen = audit.freeze(data,settings,ROOT,home,public,lambda bid:measure(home,bid))
        key = digest(frozen)
        paths = [home/("seen-"+v) for v in frozen["exposures"]]
        require(all(not log.linked(p) and (not p.exists() or log.keep(p,key.encode(),False)) for p in paths),
                "A holdout group was already exposed. Use independent new material.")
        save(home,"predictions",frozen)
        for path in paths:
            require(log.keep(path,key.encode(),True),"Cannot reserve the holdout.")
        return dict(freeze=key,**frozen)
    frozen = load(home,"predictions",key:=data["freeze"])
    require(frozen["protocol"]==audit.protocol(ROOT,settings,public),"Use the frozen review protocol.")
    result = audit.audit(frozen,data["labels"],config["targets"])
    require(log.keep(home/("audited-"+key),save(home,"audit",result).encode(),True),"The previous audit is immutable.")
    return dict(freeze=key,**result)

def main(argv):
    parser = argparse.ArgumentParser(prog="briefbench bench quality",description=__doc__,allow_abbrev=False)
    cli.arguments(parser,"quality")
    args = parser.parse_args(argv)
    try:
        op = args.operation
        require((op=="grow")==(args.input is None),"Specify a quality input except with grow.")
        home = log.data_dir(os.environ)/"quality"
        require(not any(log.linked(p) or (p/".git").exists() for p in (home,*home.parents)), "Use a private home outside Git without links.")
        if op not in ("report","grow","check"):
            path = Path(args.input)
            require(not any((p/".git").exists() for p in path.resolve().parents),"Keep private inputs outside Git.")
            data = read(path)
        home.mkdir(parents=True,exist_ok=True,mode=0o700)
        with log.exclusive(home/"lock"):
            if op=="check":
                require(args.input in config["families"],"Specify a known family.")
                result = calibration(home,args.input,bank(home,args.input,None))
            elif op in ("freeze","audit"):
                result = holdout(home,op,data)
            elif op=="grow":
                result = grow(home)
            elif op in ("grade","report"):
                result = measure(home,args.input) if op=="report" else measure(home,data["batch"],data)
            else:
                action = {"plan":plan,"blind":blind,"review":review,"seal":lambda _,r:dict(**quality.BOUNDARY,commitment=digest(r))}
                result = action[op](home,data)
        if args.json or op not in ("grade","report"):
            print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))
        else:
            print(result["kind"],"·",result["scope"],"·",result["batch"])
            for key,study in result["studies"].items():
                print(key[:12],"· source picks",[r[1] for r in study["sources"]],"·",study["actions"],"·",study["goals"][0],"·",study["advice"])
                if layers:=study["layers"]:
                    print(f"  {layers['assessed']}/{layers['planned']} assessed · {layers['primary']} primary ·",layers["counts"])
                    print("  Seconds to usable result, treatment minus ordinary",layers["use_by_source"] or "unknown")
                for name,pair in study["pairs"].items():
                    metric = pair["dimensions"][study["goals"][0]]
                    changes = {k:v["delta"] for k,v in metric["parts"].items() if not metric["focus"] or k.split("/")[-1] in metric["focus"]}
                    print(" ",pair["role"],name,"·",pair["check"],"·",pair["decision"],"· reductions",changes,metric["unit"])
                    if pair["layout_losses"]:
                        print("   Worsened layout",", ".join(pair["layout_losses"]))
                print("  Median extra per use",study["extra_per_use"])
            print("Research cost",result["cost"],"·",result["reason"],"Brief increment unmeasured. Not adopted.")
        return 0
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError):
        raise UsageError("Check the quality input, frozen artifacts and local environment.") from None
