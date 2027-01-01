"""Local references to historical assignments. Never import grades or worker output."""
from argparse import Namespace
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import runpy

from briefbench import acceptance as a, log, quality, research, work_records
from briefbench.errors import BriefbenchError, require
from briefbench.paired_session import digest

ROOT = Path(__file__).resolve().parents[1]
INVALID = (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, IndexError)
STALE = "History unavailable or changed. Check the original lists, receipt and private links before reuse."


def private(path):
    path = Path(path).absolute()
    require(not any(log.linked(p) for p in (path,*path.parents)), "Keep history outside links.")
    return a.private(path)


def reopen(record):
    """Rebuild on demand, even when a private index appears intact."""
    reader = runpy.run_path(str(ROOT/"scripts/acceptance.py"))
    folder = private(record["ledger"])
    require(folder.name==record["receipt"] and folder.is_dir(), STALE)
    for base,dirs,files in folder.walk(on_error=raise_error):
        require(not any(log.linked(base/name) for name in dirs+files), STALE)
    frozen = reader["read"](folder/"frozen.json")
    assignment = private(record["assignment"])
    for name in ("articles.txt","techniques.txt"):
        private(assignment/name)
    bank = private(record["bank"]) if record["bank"] else None
    if not bank:
        private(assignment/"plan.json")
    plan,info = reader["materials"](ROOT,Namespace(assignment=assignment,bank=bank),frozen["preview"])
    require(info["approval"]==folder.name and info==frozen["preview"] and plan==frozen["plan"], STALE)
    report = reader["read_report"](folder,info,plan,verify_turns=True)
    end = report["receipt"]
    costs = [v for row in report["studies"].values() for v in row.get("cost",{}).values()]
    require(report["complete"] and end and end["started"]==end["finished"]==info["maximum_calls"]
            and sum(v["attempts"] for v in costs)==info["maximum_calls"]
            and sum(v["tokens"] for v in costs)==end["tokens"], "Only complete assignments with reconciled usage can be linked.")
    for key,s in plan["studies"].items():
        doc = plan["sources"][s["source"]]
        link = reader["read"](folder/key/"link.json")
        require(link["source"]==digest([doc["url"],doc["text"]]), "Source binding changed.")
    return plan,info,report


def raise_error(error):
    raise error


def index(record, plan, report):
    slots = {}
    for key,s in plan["studies"].items():
        doc = plan["sources"][s["source"]]
        slots[key] = dict(subject=s["subject"],url=doc["url"],requested=doc.get("requested_url"),
                          support=digest(s["support"]),source=digest([doc["url"],doc["text"]]))
    return dict(**record,slots=slots,result=digest({k:v for k,v in report.items() if k!="comparison"}))


def remember(root,args):
    try:
        home = private(log.data_dir(os.environ))
        record = dict(ledger=str(private(args.remember)),assignment=str(private(args.assignment)),
                      bank=str(private(args.bank)) if args.bank else None,receipt=args.receipt,links={})
        require(not home.is_relative_to(record["ledger"]), "Store private references outside the frozen ledger.")
        plan,_,report = reopen(record)
        if args.links:
            links = log.json_object(private(args.links).read_bytes())
            public = log.json_object((root/"bench/public-evidence.json").read_bytes())
            ids = set(public["updates"]["entries"]) | {e["id"] for a in public["articles"] for e in a["entries"]}
            require(links.keys()=={"receipt","evidence","links"} and links["receipt"]==args.receipt
                    and links["evidence"]==report["receipt"]["evidence"] and isinstance(links["links"],dict)
                    and links["links"].keys()<=plan["studies"].keys()
                    and all(isinstance(v,list) and v and set(v)<=ids and len(set(v))==len(v)
                            for v in links["links"].values()), "Bind registered IDs to the original receipt, evidence and slots.")
            record["links"] = links["links"]
        item = index(record,plan,report)
        work_records.safe(item)
        key = digest(item)
        log.prepare(os.environ)
        path = home/f"assignment-{key}.json"
        require(log.keep(path,json.dumps(item,sort_keys=True).encode(),True), STALE)
        return dict(**quality.BOUNDARY,reference=key,receipt=args.receipt,slots=list(item["slots"]),
                    links=item["links"],review_required=report["review_required"],
                    next="Use test --lookup -- @T01 or a linked ID. Historical development evidence only.")
    except INVALID:
        raise BriefbenchError(STALE) from None


def study(record,plan,info,report,key,details):
    s = plan["studies"][key]
    row = report["studies"][key]
    cases = {}
    for case in s["cases"]:
        v = row["cases"][case["id"]]
        c = cases[case["id"]] = {k:v[k] for k in ("role","state","quality","measurement_flags","handoffs")}
        c.update(report["comparison"][key][case["id"]])
        if details:
            c.update({k:case[k] for k in ("base","instruction","present_first","parts","reply","correct") if k in case})
            c["criterion"] = case["quality"]
            c["task"] = case["prompt"][:180]
    pin = info["approval"]
    item = dict(ref=pin+"/"+key,receipt=pin,evidence=report["receipt"]["evidence"],implementation=info["implementation"],
                closed=report["receipt"]["closed"],links=record["links"].get(key,[]),
                source=record["slots"][key]["source"],passage=record["slots"][key]["support"],kind=s["kind"],change=s["change"],
                host={k:plan[k] for k in ("agent","version","model","judge","effort")},
                alternative=s.get("alternative"),cases=cases,cost=row["cost"],subscription_change=None,
                target_quality_observed=row["target_quality_observed"],
                **{k:row[k] for k in ("measurement_flags","review_required","correctness","quality","target_gains","losses","decision")})
    if details:
        item.update({k:s[k] for k in ("subject","support","origin","action","ordinary","prediction","limit","harm")},
                    url=record["slots"][key]["url"],measure=s["quality"])
        work_records.safe(item)
    return item


def history(match,details=False):
    """Index hits are leads. Only return observations reconstructed from the original ledger."""
    home = log.data_dir(os.environ)
    found, warnings = {}, []
    for path in sorted(home.glob("assignment-*.json")):
        try:
            private(path)
            item = quality.load(home,"assignment",path.stem.removeprefix("assignment-"))
            record = {k:item[k] for k in ("ledger","assignment","bank","receipt","links")}
            hits = [k for k,slot in item["slots"].items() if match(k,slot,item["links"].get(k,[]))]
            if not hits:
                continue
            plan,info,report = reopen(record)
            require(index(record,plan,report)==item, STALE)
            rows = [study(item,plan,info,report,k,details) for k in hits]
            for row in rows:
                previous = found.setdefault(row["ref"],row)
                previous["links"] = sorted(set(previous["links"]+row["links"]))
        except (BriefbenchError,*INVALID):
            warnings.append(dict(reference=path.stem,message=STALE))
    return dict(records=found,warnings=warnings,**quality.BOUNDARY,
                scope="Private historical development results. Links indicate topics only. No replication, activation or control credit.")


def same_source(slot,origin):
    return origin is not None and any(research.source_key(slot[k])==origin for k in ("url","requested"))


def lookup(subject,details):
    terms = subject.casefold().replace(","," ").split()
    origin = research.source_key(subject)
    def match(key,slot,links):
        if subject.startswith("@"):
            return subject.upper() in ("@","@"+key)
        if origin:
            return same_source(slot,origin)
        return key.lower() in terms or any(k.lower() in terms for k in links) or (
            terms and all(t in slot["subject"].casefold() for t in terms))
    return history(match,details)


def lines(results):
    out = [("History",v["message"]) for v in results["warnings"]]
    for row in results["records"].values():
        pin,key = row["ref"].split("/")
        title = f"Historical · {key} · {pin[:12]}"
        host = row["host"]
        out.append((title,f"{row['kind']} · {host['agent']} {host['version']} · {host['model']} → {row['alternative'] or host['model']} · {host['effort']}"))
        if not row["target_quality_observed"]:
            out.append(("Target quality","No eligible target comparison. Keep qualification results separate."))
        for scope in sorted({c["scope"] for c in row["cases"].values() if c.get("scope")}):
            out.append(("Comparison",scope))
        if "action" in row:
            out += [("Request",row["subject"]),("Source",row["support"]),("Ordinary",row["ordinary"]),("Change",row["action"]),
                    ("Prediction",row["prediction"]),("Measure",row["measure"]),("Limits",row["limit"]),("Risk",row["harm"])]
        for name,c in row["cases"].items():
            arms = c["handoffs"]
            out.append((c["role"]+" · "+name, f"{c['state']} · quality {c['quality']} · receipts ordinary/advice "
                        f"{arms['ordinary']['receipts']}/{arms['advice']['receipts']}"))
            if "task" in c:
                out.extend([("Task",c["task"]),("Qualification",c["correct"]),("Quality criterion",c["criterion"])])
            for basis,matches in c["shared"].items():
                out.append(("Shared "+basis,", ".join(matches)+" · check transfer before counting independent evidence"))
            for k,v in c["observed"].items():
                if k not in ("qualification","quality"):
                    out.append((k,v))
        out.append(("Cost", " · ".join(f"{k} {v['tokens']} tokens / {v['seconds']:.1f}s" for k,v in row["cost"].items())+
                    " · subscription change unknown"))
        if row["measurement_flags"]:
            out.append(("Measurement warning"," · ".join(row["measurement_flags"])))
    if results["records"]:
        out.append(("Scope",results["scope"]))
    return out


def context(identity,public,ids,records):
    snapshot = {ref:[row["evidence"],row["implementation"],row["links"],row["measurement_flags"]]
                for ref,row in records.items()}
    return dict(pin=digest([identity,public,sorted(ids),snapshot]),available=sorted(ids | records.keys()),
                next="Separate source, user goal and observed change. Check ordinary work, harm and cost. "
                     "For flagged reuse cite a target finding (reference, case, layer and observed value from "
                     "cases[case].observed) or inspect the measurement first. Use --decision FILE.")


def decisions(path,contexts,details,read_input,records):
    if not path:
        return {}
    notes = read_input(private(path))
    require(notes and notes.keys()<=contexts.keys(), "Give decisions by current pick or use lookup for a search.")
    return {k:research.practice(v,contexts[k],explain=details,records=records) for k,v in notes.items()}


def advice_lines(notes):
    rows = []
    for pick,n in notes.items():
        if "label" in n:
            rows.append(("使用建议" if pick=="lookup" else "使用建议 · "+pick,n["label"]))
        else:
            rows.append(("Research choice · "+pick,n["action"]))
        if "goal" in n:
            rows.extend((title,n[key]) for key,title in (("goal","适用范围"),("condition","使用条件"),("ordinary","普通做法"),
                ("delta","额外变化"),("harm","副作用"),("unknown","未验证"),("reason","理由"),("investment","后续投入"),
                ("gap","待查问题"),("flip","改变判断的证据"),("citation","外部依据")) if key in n)
        else:
            rows.append(("Details","Use --explain privately for scope, reasons and limits."))
        rows.append(("Basis",n.get("basis",n["action"])+" · "+n["status"]))
        if "finding" in n:
            f = n["finding"]
            rows.append(("Historical observation",f"{f['reference']}/{f['case']} · {f['layer']} · {f['observed']}"))
    return rows


def article(doc,plan,public,decision,details,read_input):
    """The same passage is a lead even when the requested outcome has changed."""
    origin = research.source_key(doc["url"])
    claims = plan["claims"]
    ids = {k:set(row["research"]["history"]) for k,row in claims.items()}
    quotes = {str(i):digest(c["quote"]) for i,c in enumerate(doc["candidates"],1)}
    def match(key,slot,links):
        return (slot["support"] in quotes.values() or any(set(links)&refs for refs in ids.values())
                or same_source(slot,origin))
    result = history(match,details)
    contexts = result["questions"] = {}
    registered = set(public["updates"]["entries"]) | {e["id"] for a in public["articles"] for e in a["entries"]}
    snapshot, lock = digest(public), digest(plan)
    for k,row in claims.items():
        contexts[k] = context([lock,k,row["research"]["question"]],snapshot,ids[k]&registered,result["records"])
        contexts[k]["same_source_revision"] = [ref for ref,v in result["records"].items()
                                               if v["source"]==doc["review"]["source"]]
        contexts[k]["same_passage"] = [ref for ref,v in result["records"].items() if v["passage"]==quotes[k]]
    return result,decisions(decision,contexts,details,read_input,result["records"])


def fingerprint(path):
    path = private(path)
    require(path.is_file(), "Keep the original private files available.")
    with log.file_in(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stop_preview(inputs, url, preview):
    require(set(inputs) in ({"subject","review_file","decision"},{"subject","review_file","decision","bank"})
            and all(Path(p).is_absolute() for p in inputs.values())
            and (url is None or url.lower().startswith(("https://","http://"))), "Check the linked article inputs.")
    flags = ["--"+key.replace("_","-")+"="+inputs[key] for key in ("review_file","bank","decision") if key in inputs]
    return preview(inputs["subject"], url, *flags)


def remember_stop(args, read_input, preview):
    """Bind an explicit, display-safe title to one saved question and its checked decision."""
    try:
        path = private(args.remember_stop)
        link = read_input(path)
        require(set(link)=={"title","pick","decision","display","materials"} and
                isinstance(link["display"],dict) and set(link["display"])=={"scope","why","reopen"} and
                isinstance(link["materials"],dict), "Provide title, pick, decision, display and materials.")
        title, pick = link["title"], link["pick"]
        require(all(isinstance(s,str) and s.strip()==s and 0<len(s)<=240 and s.isprintable()
                    for s in (title,*link["display"].values())) and not title.lower().startswith(("http:","https:"))
                and isinstance(pick,str), "Use one safe question title and three short display lines.")
        inputs = {k:str(private(p)) for k in ("subject","review_file","decision","bank") if (p:=getattr(args,k))}
        hashes = {k:fingerprint(p) for k,p in inputs.items()}
        card = stop_preview(inputs,args.source_url,preview)
        n = card.get("practice",{}).get(pick,{})
        require(n.get("action")=="stop" and link["decision"]==n["decision"],
                "Use a checked stop and the exact practice decision digest for this pick.")
        home = private(log.data_dir(os.environ))
        lock = card["lock"]
        plan = quality.load(home,"evaluation",lock)
        note = read_input(Path(inputs["decision"]))[pick]
        require(pick in plan["claims"] and digest(note)==n["decision"] and
                all(fingerprint(p)==hashes[k] for k,p in inputs.items()), "The reviewed inputs changed.")
        extras = {}
        for name,expected in link["materials"].items():
            file = private(path.parent/name)
            require(name and fingerprint(file)==expected and str(file) not in extras,
                    "Check the exact material versions and remove duplicate links.")
            extras[str(file)] = expected
        item = dict(title=title,pick=pick,lock=lock,note=note,display=link["display"],url=args.source_url,
                    inputs=inputs,hashes=hashes,materials=extras)
        work_records.safe(item)
        target = home/f"stop-{digest(title)}-{digest(item)}.json"
        require(log.keep(target,json.dumps(item,sort_keys=True).encode(),True),"Cannot retain this stop privately.")
    except INVALID:
        require(False,"Check the private stop link, saved plan and local files.")
    return dict(card="stop",lines=[["Retained","Private researcher advice. Use test --lookup with the exact title."]],
                **quality.BOUNDARY)


def file_state(path,expected):
    try:
        if not private(path).exists():
            return "missing"
        return "matched" if fingerprint(path)==expected else "changed"
    except (BriefbenchError,*INVALID):
        return "unavailable"


def inspect_stop(home,item,preview,details):
    """A historical stop survives a missing file. Never substitute another plan or material."""
    inputs, lock, pick, note = (item[k] for k in ("inputs","lock","pick","note"))
    files = {k:file_state(p,item["hashes"][k]) for k,p in inputs.items()}
    extra = {p:file_state(p,h) for p,h in item["materials"].items()}
    try:
        quality.load(home,"evaluation",lock)
        if set(files.values())=={"matched"}:
            card = stop_preview(inputs,item["url"],preview)
            current = card["practice"][pick]
            state = "verified" if card["lock"]==lock and current["decision"]==digest(note) else "version mismatch"
        else:
            state = "incomplete or changed inputs"
    except (BriefbenchError,*INVALID):
        state = "plan, version or evidence unavailable or changed"
    row = dict(action="stop",basis=note["basis"],recommendation=note["recommendation"],display=item["display"],
               review=state,inputs=files,materials=dict(Counter(extra.values())),**quality.BOUNDARY)
    if details:
        row.update(lock=lock,pick=pick,decision=note,paths=inputs,source_url=item["url"],supporting_files=extra)
    return row


def stop_link(path):
    """Check the retained record itself without opening its referenced files."""
    private(path)
    prefix, key = path.stem.rsplit("-", 1)
    item = quality.load(path.parent, prefix, key)
    title = item["title"]
    require(isinstance(title, str) and title.isprintable() and 0 < len(title) <= 240
            and prefix == "stop-" + digest(title), "Wrong title.")
    work_records.safe(item)
    return item


def list_stops():
    """Give the researcher titles to check. Do not infer a match or display decisions."""
    titles, unavailable = set(), 0
    for path in log.data_dir(os.environ).glob("stop-*-*.json"):
        try:
            titles.add(stop_link(path)["title"])
        except (BriefbenchError, *INVALID):
            unavailable += 1
    titles = sorted(titles)
    lines = [["Saved question", title] for title in titles]
    if unavailable:
        lines.append(["Warning", f"Unreadable stop records: {unavailable}. Check the originals."])
    if titles:
        lines.append(["Next", "Use test --lookup -- TITLE with one exact title. Check scope and conflicts before reuse."])
    elif not unavailable:
        lines.append(["Saved questions", "No retained stop titles here."])
    return dict(card="stop_titles", titles=titles, unavailable=unavailable, lines=lines, **quality.BOUNDARY)


def show_stops(result,title,details,preview):
    """Read only explicitly linked exact titles. One title may name multiple distinct questions."""
    home = log.data_dir(os.environ)
    prefix = "stop-"+digest(title)
    matches = sorted(home.glob(prefix+"-*.json"))
    if not matches:
        return
    def describe(values):
        return ", ".join(f"{key} {value}" for key,value in values.items())
    rows, lines = [], []
    if len(matches)>1:
        lines.append(["Conflict","Multiple private links for this title. No selection. Check each question privately."])
    for path in matches:
        try:
            item = stop_link(path)
            require(item["title"]==title,"Wrong title.")
            row = inspect_stop(home,item,preview,details)
            rows.append(row)
            lines.extend([["Stopped · researcher advice",research.RECOMMENDATIONS[row["recommendation"]]+" · "+row["display"]["scope"]],
                          ["Why stop",row["basis"]+" · "+row["display"]["why"]],["Reopen",row["display"]["reopen"]],
                          ["Review inputs",row["review"]+" · "+describe(row["inputs"])],
                          ["Supporting files",describe(row["materials"]) or "none linked"]])
            if details:
                advice = row["decision"] | dict(status="Retained advice",label=research.RECOMMENDATIONS[row["recommendation"]])
                lines.extend(advice_lines({row["pick"]:advice}))
                lines.append(["Saved plan",row["lock"]])
                lines.extend(row["paths"].items())
                lines.extend(("Supporting file · "+state,name) for name,state in row["supporting_files"].items())
                if row["source_url"]:
                    lines.append(["Source URL",row["source_url"]])
        except (BriefbenchError,*INVALID):
            lines.append(["Warning","A private stop link is unreadable or changed. Check the original."])
    lines.append(["Scope","Historical advice only. Verify task fit independently. No measurement or approval."])
    if not details:
        lines.append(["Details","Use --lookup --explain privately for reasons, versions and file locations."])
    result["retained_stops"] = dict(conflict=len(matches)>1,unavailable=len(matches)-len(rows),records=rows)
    prior = [line for line in result["lines"] if line[1]!="no matching record"]
    if prior:
        lines.append(["Other history","Check each result against its own question."])
    result["lines"] = lines+prior


def route(info,results,notes):
    info["local_history"] = results
    # A hold can remove cases after assembly was proposed. Filter the presentation only.
    candidates = info["prepare_picks"]
    info["prepare_picks"] = [k for k in candidates if info["evaluation"]["claims"][k].get("cases")]
    if candidates!=info["prepare_picks"]:
        other = [k for k in info["prepare_picks"] if k not in info["preview_picks"]]
        start, _, rest = info["next"].partition(" After --save, use --pick N --plan --prepare ")
        suffix = rest.partition("before requesting any budget.")[2]
        if not info["prepare_picks"]:
            start = "No tasks available for preparation. Review holds and evidence before reopening."
        if other:
            start += (" After --save, use --pick N --plan --prepare to inspect every group for "+", ".join(other)
                      +". Review incremental value and task fit in the private bank before requesting any budget.")
        info["next"] = start+suffix
    article = (" Use briefbench bench article FILE --review-file REVIEW --json for preparation and preview. "
               "Keep the same original file, review and any --source-url URL and --bank BANK.")
    if not notes:
        if results["records"] or results["warnings"]:
            info["next"] = "Check local_history before further work. Topic and URL matches alone cannot settle a question. "+info["next"]
        if info.get("prepare_picks"):
            info["next"] += article
        return
    info["practice"] = notes
    # This overlay can only withdraw options. Never edit the shared plan or add a ready pick.
    held = {k for k,n in notes.items() if n["action"]!="gap"}
    for key in ("preview_picks","prepare_picks"):
        info[key] = [k for k in info[key] if k not in held]
    priorities = info["priorities"]
    priorities["work"] = [v for v in priorities["work"] if v["pick"] not in held]
    for key in ("first","evidence_first"):
        if key in priorities:
            priorities[key] = [k for k in priorities[key] if k not in held]
    info["next"] = ("Stop or reuse ends planning. Check existing work without generation for check. " if held else "")
    info["next"] += "Estimates are hypothetical. No execution or adoption."
    if info["prepare_picks"]:
        info["next"] += article
    # A practice gap can precede the design. Only point to work still available for that pick.
    for pick,note in notes.items():
        if note["action"]!="gap":
            continue
        if pick in info["preview_picks"]:
            step = f"Add --save first. Replace it with --pick {pick} --plan. Omit --decision from both. Check controls and costs."
        elif pick in info["prepare_picks"]:
            step = (f"Add --save without --decision. Replace --save with --pick {pick} --plan --prepare --decision CHOICE "
                    "using the same decision file. "
                    "Inspect both arms and their checks before reviewing task fit.")
        else:
            work = next((v for v in priorities["work"] if v["pick"]==pick),{})
            step = work.get("inspect","Review the evidence and remaining blockers.")
            if work.get("action")=="draft requested comparison":
                step += (" Check existing tasks for fit. For a new instruction on compatible work, explain borrow "
                         "alongside effect. Recheck the revised review without --decision and reassess the new pin.")
        info["next"] += f" Pick {pick}. {step}"
