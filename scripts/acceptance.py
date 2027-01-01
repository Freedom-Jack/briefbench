"""Run a separately approved, complete local assignment from the original lists."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import secrets
import shutil
import subprocess
import sys
import threading
import time

from briefbench import acceptance as a, budget, log, maintenance, presets, runner
from briefbench.errors import ConfigError

TASKS=runpy.run_path(str(Path(__file__).with_name("acceptance_tasks.py")))


def now():
    return datetime.now(timezone.utc).isoformat()


def read(p):
    return log.json_object(p.read_bytes())


def write(p,data):
    with p.open("x",encoding="utf8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def implementation(root):
    paths=[root/"scripts"/name for name in ("acceptance.py","acceptance_tasks.py","acceptance_browser.cjs","acceptance_fixture.py")]
    paths.extend(root/"src/briefbench"/name for name in ("acceptance.py","presets.py","budget.py","runner.py"))
    return a.digest({p.relative_to(root).as_posix():sha(p) for p in paths})


def materials(root, args, previous=None):
    directory=a.private(args.assignment)
    raw=[a.private(directory/k).read_text(encoding="utf-8-sig") for k in ("articles.txt","techniques.txt")]
    if getattr(args,"bank",None):
        plan=a.assemble(a.roster(*raw),read(a.private(args.bank)))
    else:
        plan=read(a.private(directory/"plan.json"))
    info=a.freeze(*raw,plan,implementation(root) if previous is None else previous["implementation"])
    return plan,info


def audit(plan, details):
    """No worker turns. Probe the actual host, including extra usage settings."""
    agent=presets.AGENTS[plan["agent"]]
    exe=agent.find()
    a.require(exe and agent.session and agent.allowance and "task-requester" in agent.roles,
              "The approved isolated subscription host is unavailable.")
    version=subprocess.check_output([exe,"--version"],env=presets.agent_env(os.environ),text=True,timeout=15).strip()
    a.require(version==plan["version"],"Host version changed. Preview a new study.")
    global_file=presets.acceptance_context()
    a.require(global_file==plan.get("global_sha"),"The approved host instructions changed.")
    return agent,exe,global_file


class Live:
    """Every turn has a durable start, one verified finish and an independent thread."""
    def __init__(self,plan,info,folder):
        self.plan,self.info,self.folder=plan,info,folder
        self.agent,self.exe,self.global_sha=audit(plan,info)
        self.environment=presets.grader_env(os.environ)
        self.lock=threading.Lock()
        self.initial=None
        self.tokens=self.started=self.finished=0
        self.halted=False
        self.salt=secrets.token_hex(32)

    def account(self,model,final=False):
        # Only an unavailable *read-only* probe can be attempted again. Never replay a turn.
        audit(self.plan,self.info)
        for attempt in range(3):
            try:
                snap=self.agent.allowance(self.exe,os.environ,model,self.plan["effort"],self.salt)
                break
            except ValueError as exc:
                if str(exc)!="account service unavailable or unsupported" or attempt==2:
                    raise
                time.sleep(2**attempt)
        snap.update(model=model,actual_model=model)
        budget.guard(snap,budget.forecast(snap,None),safe=True,accepted_first=True)
        if self.initial is None:
            self.initial=snap
        original=self.initial
        a.require(original["account"]==snap["account"] and original["plan"]==snap["plan"]
                  and set(snap["windows"])==set(original["windows"]),"Subscription or limits changed.")
        weekly=[]
        for k,w in snap["windows"].items():
            base=original["windows"][k]
            a.require(base["reset"]==w["reset"] and w["used"]>=base["used"],"Window reset or rolled back.")
            if k.endswith("/10080"):
                weekly.append(w["used"]-base["used"])
        a.require(weekly and (final or max(weekly)<self.plan["weekly_stop"]),"Reached the observed weekly stop.")
        return dict(at=snap["at"],windows=snap["windows"],subscription=snap["ordinary"],paid=snap["paid"])

    def worker(self, key, task):
        def call(role,prompt,schema,images=(),arm=None):
            model=self.plan["model"]
            if role in a.READERS:
                model=self.plan["judge"]
            elif arm=="advice":
                model=self.plan["studies"][key].get("alternative",model)
            label="-".join([key,task,arm or "private",role])
            try:
                return self.turn(label,model,prompt,schema,images)
            except Exception:
                with self.lock:
                    self.halted=True
                raise
        return call

    def turn(self,label,model,prompt,schema,images):
        with self.lock:
            a.require(not self.halted and self.tokens<self.plan["tokens"],"Usage hold. Keep completed receipts.")
            a.require(self.started<self.info["maximum_calls"],"Assignment exhausted.")
            before=self.account(model)
            folder=self.folder/"turns"/label
            folder.mkdir(parents=True,exist_ok=False)
            cwd=folder/"input"
            cwd.mkdir()
            paths=[]
            for i,p in enumerate(images):
                target=cwd/f"image{i}.png"
                a.require(p.is_file() and not log.linked(p),"Missing or linked image.")
                shutil.copyfile(p,target)
                paths.append(target)
            self.started+=1
            start=dict(seq=self.started,time=now(),name=label,model=model,effort=self.plan["effort"],before=before,
                       images=[sha(p) for p in paths],prompt=prompt,schema=schema,study=self.info["approval"])
            write(folder/"start.json",start)
        slots=dict(model=model,effort=self.plan["effort"],blind=True,global_sha=self.global_sha,
                   schema_json=json.dumps(schema),fixed_schema=True)
        protocol=self.agent.session(cwd,slots)
        protocol.images=paths
        argv=self.agent.argv(self.exe,"task-requester",deny="[]",**slots)
        stream=runner.Conversation(argv,cwd,self.environment,folder/"host.err",None,protocol)
        try:
            done=stream.exchange(prompt,folder/"host.out",self.plan["timeout"])
            reply=protocol.reply()
        finally:
            stream.close()
        record=dict(time=now(),start=a.digest(start),seconds=done.seconds,code=done.code,tokens=reply.tokens,
                    usage=reply.usage,model=reply.model,output=reply.text,error=reply.error,trace=sha(folder/"host.out"))
        write(folder/"finish.json",record)
        with self.lock:
            a.require(set(cwd.iterdir())==set(paths) and done.code==0 and not reply.error and reply.tokens and reply.usage and
                      sum(reply.usage.values())==reply.tokens and reply.model==model and not reply.tool_activity,
                      "Stopped on missing usage, model mismatch or failed turn. Inspect the private receipt. Do not repeat.")
            self.tokens+=reply.tokens
            self.finished+=1
        return log.json_object(reply.text)


def pool(items,fn,n):
    with ThreadPoolExecutor(n) as workers:
        futures=[workers.submit(fn,*row) for row in items]
        try:
            for future in as_completed(futures):
                future.result()
        except BaseException:
            for f in futures:
                f.cancel()
            raise


def seal(root,folder,key,s,doc,reading):
    """Use the existing source entry point without passing key material to the reader."""
    source=folder/"source.json"
    write(source,{k:doc[k] for k in ("url","text")})
    def invoke(*args):
        cmd=[sys.executable,"-B","-X","utf8","-c","from briefbench.cli import main; main()",
             "bench","article",str(source),*args,"--json"]
        p=subprocess.run(cmd,cwd=root,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"},capture_output=True,timeout=90)
        if p.returncode:
            (folder/"seal-error.txt").write_bytes(p.stderr)
            raise ConfigError("The source reader rejected a submission. Keep the original reading.")
        return log.json_object(p.stdout)
    initial=invoke("--summary")
    fields=dict(origin=s["origin"],reason=s["limit"],ordinary=s["ordinary"],fixed=s["prediction"])
    packet=dict(source=initial["source_review"]["source"],scope="scan" if key.startswith("A") else "named",
                candidates=[dict(quote=s["support"],kind=s.get("category","wording"),filter=fields)])
    write(folder/"selected.json",packet)
    saved=invoke("--review-file",str(folder/"selected.json"),"--seal")
    a.require(saved.get("sealed") and not saved["model_calls"] and not saved["approved"],"Invalid source seal.")
    write(folder/"link.json",dict(selected=saved["sealed"],reading=a.digest(reading),source=packet["source"],
        scope=packet["scope"],kind="predeclared regression anchor, not a discovery claim"))


def measurement_limits(kind, pair):
    """Separate limitations of the instrument from frozen task scores."""
    issues=[]
    if kind=="image" and pair:
        refs=[product.get("reference") for product in pair.values()]
        if any(not ref or ref!=refs[0] for ref in refs):
            issues.append("image units")
    for product in pair.values():
        received=any("receipt" in item for item in product.get("trace",[]))
        if received and re.search(
                r"工具.{0,12}(?:不可用|失败)|无法访问|上一轮.{0,20}(?:无法核实|不能核实)|尚无法核实|"
                r"未能实际执行|host is disabled|(?:tool|service).{0,16}(?:unavailable|disabled)",
                product["content"],re.I):
            issues.append("check reported use against receipt")
    return sorted(set(issues))


def load_evidence(folder,info,plan,final=False,*,verify_turns=False):
    readings,products,ballots={},{},{}
    for slot in info["required"]:
        k=slot["key"]
        study=plan["studies"][k]
        sub=folder/k
        if (sub/"link.json").exists():
            row=read(sub/"reading.json")
            a.require(read(sub/"link.json")["reading"]==a.digest(row),"Reading changed.")
            readings[k]=row
        for c in slot["case_ids"]:
            for arm in a.ARMS:
                target=sub/c/(arm+".json")
                if target.is_file():
                    products.setdefault((k,c),{})[arm]=read(target)
        for reader in a.READERS:
            target=sub/(reader+".json")
            if target.is_file():
                data=read(target)
                prompt,schema,order=TASKS["build_review"](info["approval"],k,study,products,reader)
                a.require(data["pin"]==a.digest([prompt,schema,order]),"The masked evidence changed.")
                ballots[k,reader]=TASKS["review_return"](data["answer"],order)
    result=a.summarize(info["required"],plan["studies"],readings,products,ballots)
    shared = a.shared_work(plan)
    # Keep this interpretation separate from the original report and its indexed digest.
    comparison = result["comparison"] = {}
    for key,row in result["studies"].items():
        s=plan["studies"][key]
        comparison[key] = {}
        row.update(subject=s["subject"],action=s["action"],limit=s["limit"],quality_question=s["quality"],
                   reading=readings.get(key),scope="one predeclared comparison")
        flags=set()
        if not row["target_quality_observed"]:
            flags.add("target quality unavailable")
        cases = {c["id"]:c for c in s["cases"]}
        for case,state in row["cases"].items():
            pair=products.get((key,case),{})
            state["measurement_flags"]=measurement_limits(s["kind"],pair)
            comparison[key][case] = dict(shared=shared.get(key+"/"+case,{}),
                                         observed=a.observations(s["kind"],cases[case],state,pair))
            if scope:=a.comparison_scope(s,cases[case]):
                comparison[key][case]["scope"]=scope
            flags.update(state["measurement_flags"])
            for reader,vote in state["reviews"].items():
                vote["display_first"]="advice" if a.order(info["approval"],key,case,reader) else "ordinary"
            state["handoffs"]={k:{"valid":v["valid"],"seconds":v["wall_seconds"],
                "events":len(v.get("trace",[])),"receipts":sum("receipt" in t for t in v.get("trace",[])),
                "questions":sum(bool(t["decision"].get("question","").strip()) for t in v.get("trace",[]))}
                for k,v in pair.items()}
        row["measurement_flags"]=sorted(flags)
        row["review_required"]=bool(flags) or not row["complete"]
    result["review_required"]=[k for k,row in result["studies"].items() if row["review_required"]]
    if (folder/"turns").is_dir():
        totals={}
        for path in sorted((folder/"turns").glob("*/start.json")):
            start=read(path)
            done=path.with_name("finish.json")
            key,label=path.parent.name.split("-",1)
            arm=label.rsplit("-",2)[-2]
            cost=totals.setdefault((key,arm),dict(attempts=0,tokens=0,seconds=0,unverified=0))
            cost["attempts"]+=1
            finish=read(done) if done.exists() else {}
            if verify_turns:
                study=plan["studies"][key]
                model=plan["judge"] if label.rsplit("-",1)[-1] in a.READERS else plan["model"]
                if arm=="advice":
                    model=study.get("alternative",model)
                a.require(start["study"]==info["approval"] and start["name"]==path.parent.name
                          and start["model"]==finish.get("model")==model and start["effort"]==plan["effort"]
                          and finish.get("code")==0 and type(finish.get("tokens")) is int and finish["tokens"]>0,
                          "Missing or mismatched turn settings.")
            if finish.get("start")!=a.digest(start) or not finish.get("tokens") or finish.get("error"):
                cost["unverified"]+=1
                result["complete"]=False
            else:
                cost["tokens"]+=finish["tokens"]
                cost["seconds"]+=finish["seconds"]
        for (key,arm),cost in totals.items():
            result["studies"][key].setdefault("cost",{})[arm]=cost
        if sum(v["attempts"] for v in totals.values())!=info["maximum_calls"]:
            result["complete"]=False
    if not final:
        result["complete"]=False
    return result


def execute(root,folder,info,plan,live):
    pin=info["approval"]
    studies=plan["studies"]
    threads=plan["parallel"]
    def reading(k,s):
        sub=folder/k
        sub.mkdir()
        doc=plan["sources"][s["source"]]
        data=TASKS["read_source"](k,s,doc,live.worker(k,"source"))
        write(sub/"reading.json",data)
        seal(root,sub,k,s,doc,data)
    pool(list(studies.items()),reading,threads)
    jobs=[]
    for k,s in studies.items():
        for c in s["cases"]:
            sub=folder/k/c["id"]
            sub.mkdir()
            if s["kind"]=="image":
                TASKS["browser"](sub/"frame",c,"image")
            arms=a.ARMS[::-1] if a.order(pin,k,c["id"],"forward") else a.ARMS
            for arm in arms:
                jobs.append((k,s,c,arm))
    def deliver(k,s,c,arm):
        sub=folder/k/c["id"]
        t=time.monotonic()
        data=TASKS["delivery"](sub/"frame" if s["kind"]=="image" else sub,s,c,arm,live.worker(k,c["id"]))
        data["wall_seconds"]=round(time.monotonic()-t,3)
        write(sub/(arm+".json"),data)
    # No grade, including a perfect ordinary delivery, can remove a scheduled arm.
    pool(jobs,deliver,threads)
    def review(k,s,reader):
        sub=folder/k
        pair={(k,c["id"]):{side:read(sub/c["id"]/(side+".json")) for side in a.ARMS} for c in s["cases"]}
        prompt,schema,order=TASKS["build_review"](pin,k,s,pair,reader)
        images=[]
        if s["kind"]=="page":
            # Anonymous images augment both real browser tests.
            for ticket,(name,sides) in sorted(order.items()):
                if name in a.CONTROLS:
                    continue
                for idx,side in enumerate(sides,1):
                    for width in (390,1280):
                        image=sub/name/side/f"{width}.png"
                        if image.exists():
                            images.append(image)
                            prompt+=f"\n第{len(images)}张截图属于 {ticket} 成品{idx} 宽{width}。"
        answer=live.worker(k,"review")(reader,prompt,schema,images)
        base=TASKS["build_review"](pin,k,s,pair,reader)
        write(sub/(reader+".json"),dict(pin=a.digest(base),answer=answer))
    pool([(k,s,r) for k,s in studies.items() for r in a.READERS],review,threads)


def preflight(plan):
    for key,s in plan["studies"].items():
        for case in s["cases"]:
            if s["kind"] in ("check","query"):
                name = key+"/"+case["id"]
                sample,*rest = case["datasets"]
                unseen = [i for i,d in enumerate(rest,1) if d["rows"]!=sample["rows"]]
                a.require(any(case["datasets"][i]["expected"]!=sample["expected"] for i in unseen),
                          "A fixed answer could pass. Repair the hidden data for "+name)
                if s["kind"]=="query":
                    unseen.append(0)  # Only check workers see the first result via the sample tool.
                foil = TASKS["run_query"](case,case["imitation"])["results"]
                a.require(TASKS["run_query"](case,case["reference"])["valid"] and
                          any(not foil[i]["pass_check"] and "error" not in foil[i] for i in unseen),
                          "Use distinct hidden data that separate the reference from a runnable imitation for "+name)


def evidence_pin(folder):
    return a.digest({p.relative_to(folder).as_posix():sha(p) for p in folder.rglob("*") if p.is_file()
                     and p!=folder/"end.json"})


def read_report(folder,info,plan,*,verify_turns=False):
    a.require(folder.is_dir(),"No matching acceptance study.")
    end=read(folder/"end.json") if (folder/"end.json").exists() else None
    if end:
        a.require(end["evidence"]==evidence_pin(folder),"Private receipt changed.")
    result=load_evidence(folder,info,plan,bool(end and end["state"]=="finished"),verify_turns=verify_turns)
    result.update(receipt=end,scope=info["required"],approval=info["approval"])
    return result


def main(argv,root):
    parser=argparse.ArgumentParser(prog="briefbench bench acceptance",allow_abbrev=False,description=__doc__)
    parser.add_argument("assignment",type=Path,help="private folder containing articles.txt, techniques.txt and plan.json")
    parser.add_argument("--bank",type=Path,help="assemble the assignment by exact input from a private reviewed bank")
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--plan",action="store_true")
    group.add_argument("--report",action="store_true")
    group.add_argument("--approve",metavar="PIN")
    parser.add_argument("--receipt",metavar="PIN",help="read a frozen earlier implementation with --report only")
    parser.add_argument("--remember",type=Path,metavar="LEDGER",help="with --report --receipt PIN --json, link the original PIN directory for private history")
    parser.add_argument("--links",type=Path,help="reviewed public IDs by slot, only with --remember")
    parser.add_argument("--subscription-only",action="store_true")
    parser.add_argument("--reviewed",action="store_true")
    parser.add_argument("--first-measurement",action="store_true")
    parser.add_argument("--json",action="store_true")
    args=parser.parse_args(argv)
    a.require(not args.links or args.remember,"Use --links with --remember.")
    if args.remember:
        a.require(args.report and args.json and args.receipt and re.fullmatch(r"[0-9a-f]{64}",args.receipt)
                  and not (args.subscription_only or args.reviewed or args.first_measurement),
                  "Use --remember LEDGER with --report --receipt PIN --json only.")
        remember=runpy.run_path(str(root/"scripts/reuse.py"))["remember"]
        print(json.dumps(remember(root,args)))
        return 0
    home=a.private(log.data_dir(os.environ))/"acceptance"
    previous=None
    if args.receipt is not None:
        a.require(args.report and re.fullmatch(r"[0-9a-f]{64}",args.receipt),
                  "A prior receipt is read-only. Use --report with the full original pin.")
        path=a.private(home/args.receipt/"frozen.json")
        a.require(path.is_file() and path.parent.parent==home,"Missing or linked previous receipt.")
        previous=read(path)["preview"]
    plan,info=materials(root,args,previous)
    if previous is not None:
        a.require(info["approval"]==args.receipt and info==previous,
                  "The original assignment, settings or scope changed.")
    folder=home/info["approval"]
    if args.report:
        print(json.dumps(read_report(folder,info,plan),ensure_ascii=False))
        return 0
    preflight(plan)
    if not args.approve:
        info["pending_review"]=maintenance.check(os.environ)
        info["existing"]=folder.exists()
        info["shared_work"]=a.shared_work(plan)
        info["review"]="Compare source and prediction with the actual arm changes, qualification and quality criteria. " \
                       "Check shared work before extrapolating. Repair a mismatch or narrow the claim before approval."
        info["scope"]={k:dict(action=s["action"],quality=s["quality"],ordinary=s["ordinary"],harm=s["harm"],
                              subject=s["subject"],support=s["support"],kind=s["kind"],change=s["change"],
                              cases=[{f:c[f] for f in ("id","role","prompt","correct","quality","base","instruction",
                                     "present_first","parts","reply") if f in c} for c in s["cases"]],
                              evidence=s["evidence"],prediction=s["prediction"],limit=s["limit"]) for k,s in plan["studies"].items()}
        print(json.dumps(info,ensure_ascii=False))
        return 0
    a.require(args.approve==info["approval"] and args.subscription_only and args.reviewed and args.first_measurement,
              "Preview the exact assignment and obtain approval for this version, settings, cost and first measurement.")
    maintenance.require_review(os.environ)
    log.prepare(os.environ)
    a.require(not folder.exists(),"Already assigned. Use --report. Do not replace missing usage.")
    folder.mkdir(parents=True,exist_ok=False)
    write(folder/"frozen.json",dict(plan=plan,preview=info,started=now()))
    live=Live(plan,info,folder)
    state="held"
    try:
        execute(root,folder,info,plan,live)
        a.require(live.started==live.finished==info["maximum_calls"],"Incomplete turn ledger.")
        last=live.account(plan["model"],final=True)
        write(folder/"allowance.json",last)
        state="finished"
    finally:
        write(folder/"end.json",dict(state=state,started=live.started,finished=live.finished,tokens=live.tokens,
              closed=now(),evidence=evidence_pin(folder)))
    print(json.dumps(load_evidence(folder,info,plan,True),ensure_ascii=False))
    return 0
