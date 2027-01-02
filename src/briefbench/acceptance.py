"""Prospective whole-assignment comparisons. Private development evidence only.

The ordered assignment owns the denominator. Neither the bank, an earlier
experiment, a high control score nor the presence of a file can shrink it.
"""
import collections
import hashlib
import json
import os
import re
from pathlib import Path

from .errors import ConfigError

VERSION = "acceptance/1"
ARMS = ("ordinary", "advice")
FORMATS = {"text", "page", "query", "image", "lookup", "dialogue", "split", "check"}
READERS = ("forward", "reverse", "independent")
CONTROLS = ("same", "contrast", "distinction")


def require(condition, message):
    if not condition:
        raise ConfigError(message)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def private(path):
    path = Path(path).resolve()
    require(not any(os.path.lexists(p/".git") for p in (path, *path.parents)), "Keep acceptance data outside Git.")
    return path


def text(s):
    return isinstance(s, str) and bool(s.strip())


def fields(row, keys):
    require(isinstance(row, dict) and all(text(row.get(k)) for k in keys.split()), "Missing study field: " + keys)


def roster(articles, techniques):
    result = {}
    for kind, raw in (("A", articles), ("T", techniques)):
        lines = [x.strip() for x in raw.splitlines() if x.strip()]
        for n, line in enumerate(lines, 1):
            if kind == "T":
                line = re.sub(r"^\d+[.)、]\s*", "", line)
            require(text(line), "Empty assignment.")
            result[f"{kind}{n:02}"] = line
    require(result, "No assignment supplied.")
    return result


def assemble(requests,bank):
    """Join by exact original input, never by rank or an ambiguous near match."""
    index={}
    for k,study in bank["studies"].items():
        index.setdefault((k[:1],study["subject"]),[]).append(study)
    studies={}
    for key,subject in requests.items():
        candidates=index.get((key[0],subject),[])
        require(len(candidates)==1,"Need one reviewed comparison for "+key+". Keep this slot in the assignment.")
        studies[key]=candidates[0]
    sources={s["source"]:bank["sources"][s["source"]] for s in studies.values()}
    return dict(bank,studies=studies,sources=sources)


def validate(requests, plan):
    fields(plan, "agent version model judge effort purpose")
    require(plan.get("format") == VERSION, "Unknown acceptance format.")
    for name in ("tokens", "weekly_stop", "parallel", "timeout"):
        require(type(plan.get(name)) is int and plan[name] > 0, "Give positive limits.")
    require(plan["parallel"] <= 4 and plan["weekly_stop"] <= 100, "Invalid parallel or weekly limit.")
    studies = plan["studies"]
    require(isinstance(studies,dict) and isinstance(plan.get("sources"),dict),"Missing study bank.")
    require(isinstance(studies, dict) and set(studies)==set(requests),
            "The plan must cover the exact assignment. Missing or extra slots: " +
            ", ".join(sorted(set(requests)^set(studies))))
    for key, s in studies.items():
        fields(s, "subject action prediction limit evidence ordinary quality harm support source kind")
        require(s["subject"] == requests[key], "Changed input at " + key)
        require(s["kind"] in FORMATS, "Unsupported delivery type for " + key)
        require(s.get("origin") in ("shown","taught"), "Verify whether the source teaches or shows the action.")
        require(s["source"] in plan["sources"],"Missing original at "+key)
        doc = plan["sources"][s["source"]]
        fields(doc, "url text")
        require(s["support"] in doc["text"] and len(s["support"])>=12, "Unverified source passage at " + key)
        if key.startswith("A"):
            require(s["subject"] in (doc["url"],doc.get("requested_url")), "Wrong original for " + key)
            if doc["url"]!=s["subject"]:
                fields(doc,"resolution")
        require(s.get("change") in ("wording","model","split","image"), "Missing intervention type.")
        if s["change"]=="model":
            require(text(s.get("alternative")) and s["alternative"]!=plan["model"], "Model comparison needs a real switch.")
        else:
            require("alternative" not in s, "Unapproved second change of model.")
        for mode in ("image","split"):
            require((s["change"]==mode)==(s["kind"]==mode), "Mismatch in runtime operation.")
        cases = s["cases"]
        require(isinstance(cases,list) and len(cases)>=3, "Retain separate tasks and safeguards.")
        require(len({c["id"] for c in cases})==len(cases) and len({c["prompt"].strip() for c in cases})==len(cases),
                "Duplicate work within " + key)
        require(sum(c["role"]=="target" for c in cases)>=2 and any(c["role"]=="guard" for c in cases),
                "Keep at least two targets and a guard.")
        for case in cases:
            fields(case,"id role prompt correct quality")
            require(case["id"] not in CONTROLS and re.fullmatch("[a-z][a-z0-9_-]{0,40}",case["id"]) and case["role"] in ("target","guard","boundary"),
                    "Invalid case identity or role.")
            require(case["correct"].strip()!=case["quality"].strip(), "Quality needs a separate consequence.")
            if "material" in case:
                fields(case,"material marker")
                require(re.fullmatch("[a-f0-9]{10,32}",case["marker"]) and case["marker"] not in case["material"],
                        "The paired marker must identify only the intended boundaries.")
            if s["change"]!="wording":
                require(not any(k in case for k in ("base","instruction","material")), "Unexpected prompt change.")
            if s["kind"]=="split":
                require(len(case["parts"])==2 and all(map(text,case["parts"])), "Both independent tasks required.")
            if s["kind"]=="dialogue":
                fields(case,"reply")
            if s["kind"]=="lookup":
                require(case.get("library") and all(map(text,case["library"].values())), "Missing authorized fixture.")
            if s["kind"] in ("query","check"):
                require(case.get("datasets") and len(case["datasets"])>=2, "Protect unseen test states.")
                fields(case,"schema reference imitation")
            if s["kind"]=="page":
                fields(case,"select value input fill submit")
                require(case.get("visible") and all(map(text,case["visible"])), "Missing page checks.")
            if s["kind"]=="image":
                require(case.get("diagram") and case.get("region"), "Missing image or region.")
            for side in ARMS:
                for prompt in prompts(s,case,side):
                    require(case["correct"] not in prompt and case["quality"] not in prompt,
                            "Keep the two grading keys out of worker material.")
            if s["change"]=="wording":
                require(prompts(s,case,"ordinary")!=prompts(s,case,"advice"),"Unchanged intervention.")
        fields(s["challenge"],"prompt correct quality good bad acceptable")
        require(len({s["challenge"][k] for k in ("good","bad","acceptable")})==3,"Missing grading challenge.")


def prompts(study, case, side):
    """Only worker-facing fields. Runtime changes and presentation are distinct."""
    stem = case["prompt"]
    if study["change"]=="split":
        pieces=case["parts"]
        return [stem+"\n"+part for part in pieces] if side=="advice" else [stem+"\n"+"\n".join(pieces)]
    if side=="advice" and study["change"] in ("wording","image"):
        if case.get("present_first"):
            line=case["present_first"]
            require(stem.endswith("\n"+line),"Detached front-loading instruction.")
            stem=line+"\n"+stem.removesuffix("\n"+line)
        else:
            stem=case.get("instruction",study["action"])+"\n"+stem
    elif side=="ordinary" and case.get("base"):
        stem=case["base"]+"\n"+stem
    if "material" in case:
        body=case["material"]
        if side=="advice":
            tag="pasted_"+case["marker"]
            body=f"<{tag}>\n{body}\n</{tag}>"
        stem+="\n"+body
    return [stem]


def comparison_scope(study, case):
    """Describe what actually varied. Keep prompts, grades and indexed results intact."""
    if study["kind"]=="image":
        if prompts(study,case,"ordinary")!=prompts(study,case,"advice"):
            return "wording and resolution"
        return "resolution only"
    if study["kind"]=="dialogue":
        return "prompted opportunity with a fixed reply to any nonempty question"
    return None


def turns(study):
    extra = study["kind"] in ("dialogue","check","lookup","image")
    return sum(len(prompts(study,c,arm)) + int(extra) for c in study["cases"] for arm in ARMS)


def shared_work(plan):
    """Surface repeated material for review. Never merge assignments or infer independence."""
    groups = collections.defaultdict(list)
    for key,study in plan["studies"].items():
        for case in study["cases"]:
            address = key+"/"+case["id"]
            groups["request",digest(case["prompt"].strip())].append(address)
            if study["kind"] in ("query","check"):
                # Recognize the same solution and foil with renamed fixture tables.
                tables = re.findall(r"create\s+table\s+(\w+)\s*\(",case["schema"],re.I)
                shape = [case["schema"],case["reference"],case["imitation"]]
                for i,name in enumerate(tables):
                    shape = [re.sub(r"\b"+name+r"\b",f"#{i}",v) for v in shape]
                groups["query pattern",digest(shape)].append(address)
    shared = collections.defaultdict(dict)
    for (basis,_),names in groups.items():
        if len(names)>1:
            for name in names:
                shared[name][basis] = [n for n in names if n!=name]
    return shared


def query_text(body):
    return body.split("\n---",1)[0].strip()


def observations(kind, case, state, pair):
    """Facts a researcher can cite. A tool return, qualification and preference answer different questions."""
    facts = {}
    if not state["complete"]:
        return facts
    if "image units" not in state["measurement_flags"]:
        facts["qualification"] = state["state"]
        if state["state"]=="both pass" and state["quality"]!="disputed":
            facts["quality"] = state["quality"]
    if kind in ("check","lookup"):
        for arm,product in pair.items():
            trace = product.get("trace",[])
            if len(trace)!=1 or "receipt" not in trace[0]:
                continue
            event = trace[0]
            decision,receipt = event["decision"],event["receipt"]
            if kind=="check":
                output = receipt.get("output",{})
                if (decision.get("command")!="run" or receipt.get("command")!="check sample"
                        or type(output.get("valid")) is not bool):
                    continue
                draft = decision["query"].strip()
                final = query_text(product["content"])
                facts[arm+"_sample"] = "passed" if output["valid"] else "failed"
                facts[arm+"_query"] = "same text" if draft==final else "changed text"
            else:
                record = decision.get("record")
                if (record in case["library"] and receipt.get("argument")==record and
                        receipt.get("result")==dict(content=[dict(type="text",text=case["library"][record])],isError=False)):
                    facts[arm+"_lookup"] = "returned"
    return facts


def freeze(articles, techniques, plan, implementation):
    requests=roster(articles,techniques)
    validate(requests,plan)
    required=[dict(key=k,subject=v,case_ids=[c["id"] for c in plan["studies"][k]["cases"]])
              for k,v in requests.items()]
    n=sum(turns(s) for s in plan["studies"].values())
    cells=sum(len(r["case_ids"]) for r in required)
    maximum=n+len(requests)*(1+len(READERS))
    pin=digest([VERSION,articles,techniques,plan,implementation])
    settings={k:plan[k] for k in ("agent","version","model","judge","effort","timeout","parallel","purpose")}
    settings["alternatives"]={k:s["alternative"] for k,s in plan["studies"].items() if "alternative" in s}
    return dict(protocol=VERSION,approval=pin,required=required,pairs=cells,delivery_turns=n,settings=settings,
                reading_turns=len(required),blind_turns=len(READERS)*len(required),maximum_calls=maximum,
                token_stop=plan["tokens"],weekly_stop=plan["weekly_stop"],five_hour="unknown",
                estimated_tokens=[maximum*9000,maximum*19000],estimated_weekly="unknown",
                implementation=implementation,model_calls=0,approved=False,adoption=False)


def order(pin, key, case, reader):
    salt="extra" if reader=="independent" else "pair"
    return bool(int(digest([pin,key,case,salt])[:2],16)%2) ^ (reader=="reverse")


def qualification(ordinary,advice):
    """Classify the two deliveries independently of review completion and quality."""
    return {(True,True):"both pass",(False,False):"both fail",
            (True,False):"ordinary only",(False,True):"advice only"}.get((ordinary,advice),"unknown")


def quality_result(left,right,reviews):
    """Reviewers already mapped back from masked orders. Never convert absence to a tie."""
    # A failed functional check is conclusive even before the other delivery or ballots arrive.
    sides={arm:False if p is not None and not p["valid"] else None for arm,p in zip(ARMS,(left,right))}
    if left is None or right is None:
        return dict(state="missing side",complete=False,**sides)
    calibrated=[reviews[k] for k in READERS if k in reviews and reviews[k]["calibrated"]]
    for arm in ARMS:
        if sides[arm] is None:
            votes=[r[arm] for r in calibrated]
            sides[arm]=True if votes.count(True)>=2 else False if votes.count(False)>=2 else None
    # Two votes can settle qualification. The full panel must still return before comparison.
    if set(reviews)!=set(READERS):
        return dict(state="missing reader",complete=False,**sides)
    if len(calibrated)<2:
        return dict(state="unverified reader",complete=False,**sides)
    state=qualification(**sides)
    if state=="unknown":
        return dict(state="qualification disputed",complete=False,**sides)
    if state!="both pass":
        return dict(state=state,complete=True,quality="ineligible",**sides)
    marks=[r.get("better") for r in calibrated if r["ordinary"] and r["advice"]]
    if len(marks)<2:
        return dict(state="insufficient qualified comparisons",complete=False,**sides)
    if any(m not in (*ARMS,"tie") for m in marks):
        return dict(state="quality missing",complete=False,**sides)
    preference=next((m for m in marks if marks.count(m)>=2),"disputed")
    return dict(state="both pass",complete=True,quality=preference,**sides)


def summarize(required,studies,readings,deliveries,ballots):
    """Reconstruct coverage from required slots, never from successful returns."""
    result={}
    for slot in required:
        key=slot["key"]
        rows={}
        for case in slot["case_ids"]:
            pair=deliveries.get((key,case),{})
            reviews={i:ballots[key,i][case] for i in READERS if case in ballots.get((key,i),{})}
            rows[case]=quality_result(pair.get("ordinary"),pair.get("advice"),reviews)
            rows[case]["reviews"]=reviews
            rows[case]["delivered"]=sorted(pair)
            rows[case]["role"]=next(c["role"] for c in studies[key]["cases"] if c["id"]==case)
        missing=[n for n,v in rows.items() if not v["complete"]]
        read=bool(readings.get(key,{}).get("verified"))
        stages=collections.Counter(qualification(v["ordinary"],v["advice"]) for v in rows.values())
        quality=collections.Counter(v["quality"] for v in rows.values() if v["state"]=="both pass")
        target_quality=any(r["role"]=="target" and r["state"]=="both pass" for r in rows.values())
        complete=bool(read and not missing and quality)
        by_role={c["id"]:c["role"] for c in studies[key]["cases"]}
        gains=sum(by_role[n]=="target" and (r["state"]=="advice only" or r.get("quality")=="advice") for n,r in rows.items())
        losses=sum(r["state"]=="ordinary only" or r.get("quality")=="ordinary" for r in rows.values())
        decision=("repair measurement" if not complete else "retain ordinary" if losses else
                  "uncertain" if quality["disputed"] or stages["both fail"] or not target_quality else
                  "investigate separately" if gains>=2 else "insufficient incremental evidence")
        result[key]=dict(complete=complete,verified_reading=read,unresolved=missing,correctness=dict(stages),
                         quality_observed=bool(quality),target_quality_observed=target_quality,
                         quality=dict(quality),cases=rows,target_gains=gains,losses=losses,decision=decision)
    return dict(complete=bool(result) and all(s["complete"] and s["quality_observed"] for s in result.values()),
                total=len(required),finished=sum(s["complete"] for s in result.values()),studies=result,
                adoption=False,brief_increment="unmeasured")
