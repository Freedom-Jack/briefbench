"""Withheld contrasts, reversed presentation and independent readings of anonymous deliverables."""
from collections import defaultdict

from .evaluation import magnitude
from .errors import require
from .outcome_panel import criterion, text
from .paired_session import digest


def focus(case):
    endpoint = case.get("endpoint")
    if endpoint and endpoint["kind"]=="blind":
        return endpoint["primary"],endpoint["criterion"]


def review(lock, tasks, pairs, votes=None, *, observed):
    """Return public counts separately from the private packet and the link to each assignment.

    pairs maps a task and its job IDs to actual products. A single product is a control qualification.
    Reader names are consistency checks. They cannot establish independence.
    """
    packet, keys, gold, clips = {},{}, {},{}
    for name,jobs,question in pairs:
        task = tasks[name]
        test = task["outcome_test"]
        rubric = test["rubric"]
        if question:
            primary,key = question
            clause = criterion(rubric,key)
            require(clause,"The frozen criterion is missing from the reader's rubric.")
            rule = ("Use only this criterion for preference between qualified answers." if primary=="quality" else
                    "Use fail when this criterion fails. Use other failure when it passes but another requirement fails.")
            rubric += "\nApply all hard requirements. "+rule+"\nCriterion\n"+clause
        single = len(jobs)==1
        good, bad = test["alternative"],test["imitation"]
        contrast = bool(test.get("lesser")) and not single
        examples = {"hard":(good,bad),"same":(bad,bad) if single else (good,good)}
        expects = dict(hard=("pass","fail","unrated"),same=("fail","fail","unrated") if single else
                       ("pass","pass","tie" if contrast else "unrated"))
        if contrast:
            examples["quality"] = (good,test["lesser"])
            expects["quality"] = ("pass","pass","left")
        answers = tuple(jobs.values())
        # The second entry of an incomplete pair is a withheld anchor. Never infer its missing assignment.
        examples["actual"] = answers + ((good,) if single else ())
        fingerprint = digest([lock,name,list(jobs.items()),question])
        clips[fingerprint] = name,list(jobs),question
        for label,(a,b) in examples.items():
            if label in expects:
                gold[fingerprint,label] = expects[label]
            swap = int(digest([fingerprint,label])[-1],16)%2
            for group in (0,1):
                reverse = bool(swap ^ group)
                ticket = digest([fingerprint,label,group])
                keys[ticket] = fingerprint,label,group,reverse
                packet[ticket] = dict(group=group,request=task["prompt"],rubric=rubric,
                                      compare_quality=contrast,left=b if reverse else a,right=a if reverse else b)
    audit = dict(tickets=len(packet),controls=len(gold)*2,readers=0,missed=None,minutes=None,
                 products=sum(len(jobs) for _,jobs,_ in clips.values()),blocked=[],conflicts=0,
                 unique_products=len({job for _,jobs,_ in clips.values() for job in jobs}),
                 reading_characters=sum(sum(len(p[k]) for k in ("request","rubric","left","right")) for p in packet.values()))
    if votes is None:
        return packet,audit,{},{}
    if isinstance(votes,list):
        require(len(votes)==2 and all(isinstance(v,dict) and v.keys()=={k for k,p in packet.items() if p["group"]==i}
                                    for i,v in enumerate(votes)),
                "Return one complete independent reading per group in packet order.")
        votes = votes[0] | votes[1]
    require(packet and isinstance(votes,dict) and votes.keys()==packet.keys(),"Return every blind ticket, including unknowns.")
    readers, seen, minutes, bad, failures = [set(),set()],defaultdict(list),0,set(),0
    for ticket,opinion in votes.items():
        pair,label,group,reverse = keys[ticket]
        question = clips[pair][2]
        allowed = ("pass","fail","unknown","harm")
        if question and question[0]=="correctness":
            allowed += ("other failure",)
        require(isinstance(opinion,dict) and opinion.keys()=={"reader","left","right","better","minutes","reason"}
                and text(opinion["reader"]) and text(opinion["reason"]) and magnitude(opinion["minutes"])
                and 0<opinion["minutes"]<=10**5
                and all(opinion[k] in allowed for k in ("left","right")),
                "Give a reader code, two decisions, preference, observed reason and review time.")
        readers[group].add(opinion["reader"].strip().casefold())
        a,b,order = (opinion[k] for k in ("left","right","better"))
        require(order in (("left","right","tie","unknown") if packet[ticket]["compare_quality"] and a==b=="pass"
                          else ("unrated",)), "Compare only qualified works on the frozen quality question.")
        if reverse:
            a,b,order = b,a,{"right":"left","left":"right"}.get(order,order)
        minutes += opinion["minutes"]
        if label=="actual":
            seen[pair].append((a,b,order))
            if (len(clips[pair][1])==1 and b!="pass" or
                    packet[ticket]["left"]==packet[ticket]["right"] and (a!=b or order not in ("unrated","tie"))):
                bad.add(pair)
                failures += 1
        elif (a,b,order)!=gold[pair,label]:
            bad.add(pair)
            failures += 1
    require(all(len(group)==1 for group in readers) and readers[0].isdisjoint(readers[1]),
            "Use two distinct readers, one per presentation group, for the full packet.")
    audit.update(missed=failures,minutes=minutes,readers=2,record=digest(votes),blocked=sorted({clips[k][0] for k in bad}))
    verdicts,ratings = defaultdict(set),{}
    for key,(name,jobs,question) in clips.items():
        both = seen[key]
        for i,job in enumerate(jobs):
            labels = {x[i] for x in both}
            if len(labels)>1:
                audit["conflicts"] += 1
            verdict = ("harm" if "harm" in labels else "review" if key in bad or len(labels)!=1 or "unknown" in labels
                       else next(iter(labels)))
            if question and question[0]=="correctness" and verdict not in ("review","harm"):
                passed = verdict!="fail"
                if observed.setdefault((job,question),passed)!=passed:
                    verdict = "review"
                    audit["conflicts"] += 1
            verdicts[job].add("fail" if verdict=="other failure" else verdict)
        if len(jobs)==2 and key not in bad and all(a==b=="pass" and order!="unrated" for a,b,order in both):
            direction = dict(left="slight loss",right="slight gain",tie="tie",unknown="unknown")
            normalized = [direction[order] for _,_,order in both]
            audit["conflicts"] += len(set(normalized))>1
            ratings[tuple(jobs),question] = dict(source="blind",votes=normalized,reason=digest([audit["record"],name,question]))
    result = {k:"harm" if "harm" in v else "review" if len(v)!=1 else next(iter(v)) for k,v in verdicts.items()}
    return packet,audit,result,ratings


def assess(plan, tasks, artifacts, results, data, votes, qualified, measured):
    """Share a reading only for the same products and the same criterion."""
    groups,claims,observed = {},{},{}
    for pick,row in plan["claims"].items():
        for name,c in row.get("cases",{}).items():
            task = tasks.get(name,{})
            if "rubric" not in task.get("outcome_test",{}):
                continue
            require("quality" not in data["ratings"].get(pick,{}).get(name,{}),
                    "Use the actual blind readings for quality, including disagreements.")
            ids = tuple(c[s] for s in ("ordinary","advice"))
            question = focus(c)
            jobs = {k:artifacts[k]["changes"][task["file"]] for k in ids if results.get(k,{}).get("verdict")=="review"}
            if jobs:
                groups[tuple(jobs),question] = (name,jobs,question)
            claims[pick,name] = ids,question
    packet,audit,verdicts,ratings = review(data["lock"],tasks,groups.values(),votes,observed=observed)
    for job,status in verdicts.items():
        if job in qualified and status!=qualified[job] and status!="harm":
            status = "review"
            audit["conflicts"] += 1
        results[job]["verdict"] = status
    for (pick,name),(pair,question) in claims.items():
        if (pair,question) in ratings and all(results[j]["verdict"]=="pass" for j in pair):
            data["ratings"].setdefault(pick,{}).setdefault(name,{})["quality"] = ratings[pair,question]
        if question and question[0]=="correctness" and all((j,question) in observed for j in pair):
            before = observed[pair[0],question]
            if qualified.get("criteria",{}).get(pair[0],before)!=before:
                audit["conflicts"] += 1
                continue
            if all(results[j]["verdict"] in ("pass","fail") for j in pair):
                measured[pick,name] = dict(ordinary=int(before),advice=int(observed[pair[1],question]),total=1)
    for pick in {p for p,_ in claims}:
        require(pick not in data.get("calibration",{}),"The actual blinded contrasts determine calibration.")
        if votes and all((pick,n) in claims for n in plan["claims"][pick]["cases"]):
            state = not any(n in audit["blocked"] for n in plan["claims"][pick]["cases"])
            data.setdefault("calibration",{})[pick] = (dict(alternative="pass",imitation="fail") if state else
                                                        dict(alternative="unknown",imitation="unknown"))
    return packet,audit
