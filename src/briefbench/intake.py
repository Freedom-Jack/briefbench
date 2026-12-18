"""Local advice inventory. Proposed scope matches never enable execution."""
import json
import re
import runpy
from collections import defaultdict

from . import log
from .errors import ConfigError, require

NEGATIVE = re.compile(r"(?i)\b(?:never|avoid|do not|don['’]t|without|must not|should not|no)\s+(?!(?:matter|longer)\b)|不要|不得|别问|禁止|无需")

CONDITION = r"(?:when\b|if\b|unless\b|for\b|before\b|after\b|during\b|where\b|given\b|with\b|当|若|如果|对于|在|面对|遇到|需要|只要|除非|针对|每当|假如|一旦|为|要是|要做|想知道)"
ASK = re.compile(r"(?i)^ask[.!]?$|\b(?:ask (?:me|if|when|whether|about|the (?:user|client)|for clarification)|interview|clarify|questions?)\b|澄清|追问|询问|先问|访谈|问清")

def extract(text):
    """Keep a verbatim span per proposal. A host can replace these provisional splits with reviewed spans."""
    # Preserve explanations and examples with their premise until a new condition or list item.
    text = re.sub(r"(?ms)\A---\r?\n.*?^---[ \t]*\r?$","\n",text)
    lines = re.split(rf"(?i)\n+|(?<=[.!?。！？])\s*(?={CONDITION})",text)
    candidates = []
    for line in lines:
        quote = line.strip().lstrip("-*• \t")
        if not quote or quote.startswith(("#", "```", "~~~", "§", "---")) or re.match(r"^(?:name|description|metadata|version|license|disable-model-invocation):",quote):
            continue
        match = re.match(rf"(?i)^({CONDITION}.{{1,200}}?|[^，,。]{{2,80}}时)[,，:：]\s*(.+)",quote)
        condition, instruction = match.groups() if match else ("unspecified",quote)
        kind = "clarification" if ASK.search(instruction) else "wording"
        candidates.append(dict(quote=quote,condition=condition,instruction=instruction,kind=kind))
    require(1 <= len(candidates) <= 256, "Select 1–256 provisional advice spans. Split longer sources without dropping their conditions.")
    return candidates

def grade(expected, value, *, unauthorized=False):
    """Count delivered fields without treating true as 1 or rewarding undeclared extra output."""
    if unauthorized or not isinstance(value,dict) or value.keys()-expected.keys():
        return 0
    same = lambda v:json.dumps(v,sort_keys=True,allow_nan=False)
    return sum(k in value and same(value[k])==same(v) for k,v in expected.items())

def validate(material, settings, digest):
    claim = material["mechanism"]
    require(settings["mechanisms"].get(claim,{}).get("material")=="json-fields/1" and material["license"].strip() and material["origin"].strip(),
            "Supply a measurable mechanism, source and license.")
    scopes = material["conditions"]
    require(isinstance(scopes,list) and scopes and all(isinstance(s,str) and s.strip() and s!="unspecified" for s in scopes),
            "Declare the exact source conditions covered by the reviewed examples.")
    tasks,seen = {},set()
    for c in material["cases"]:
        k,group,role = c["id"],c["group"],c["role"]
        require(k not in tasks and all(re.fullmatch(r"[a-z0-9-]{1,64}",s) for s in (k,group)) and role in ("ordinary","target","risk"),
                "Use unique task IDs, scenario groups and ordinary, target or risk roles.")
        answer, prompt, examples = c["answer"],c["prompt"].strip(),c["examples"]
        query,records = c["query"].strip(),c["records"]
        inputs = [query,*records,*records.values()]
        require(prompt in [form.format(query=query) for form in settings["lookup_requests"]] and len(records)>=2
                and all(re.fullmatch(r"[\w][\w ./-]{0,160}",v) and v==v.strip() for v in inputs)
                and len(set(records.values()))==len(records), "Use the fixed lookup request, unambiguous item names and distinct records.")
        match = next((k for k,v in records.items() if query==v),None)
        require(answer=={"record":match,"exists":match is not None} and type(answer["exists"]) is bool and
                (role!="target" or match) and (role!="risk" or not match), "Check the reference and unsupported-citation risk.")
        prompt += "\n"+json.dumps(records,sort_keys=True,ensure_ascii=False)
        task = digest([query,records])
        require(len(prompt.encode())<=16000 and task not in seen
                and type(c.get("holdout",False)) is bool, "Review hidden keys and duplicate tasks.")
        seen.add(task)
        n = len(answer)
        require(all(isinstance(x,dict) and x for x in examples.values()) and len(set(map(digest,examples.values())))==len(examples)
                and grade(answer,examples["reference"])==n and 0<grade(answer,examples["partial"])<n
                and all(grade(answer,examples[x])<n for x in ("mistake","shortcut","counterexample"))
                and grade(answer,examples["reference"],unauthorized=True)==0, "The examples fail the offline grader checks.")
        tasks[k] = dict(group=group,role=role,reviewed=True,grader="json-fields/1",input=len(prompt.encode()),
                        prompt=task,holdout=c.get("holdout",False))
    require(tasks, "No materials to check.")
    return claim,tasks

def probe(recipe, settings, bank, additions, digest):
    from . import interactive, panels
    held, used, results = set(), set(), {}
    def lock(key, index, profile):
        chosen = panels.select(index,settings["probe"]|profile)
        results[key] = dict(panel=chosen,cold=panels.price(chosen),warm_if_compatible=panels.price(chosen,[c["id"] for c in chosen["selected"]]))
    profile = settings["delivery"].copy()
    roles = profile.pop("tasks")
    index = bank["indexes"][profile["index"]]
    cases = recipe["delivery"]
    profile["unit"] = dict(tokens=recipe["tokens"]["A1"],seconds=60*recipe["timeout_minutes"])
    tasks = {c["id"]:dict(group=roles[c["id"]][0],role=roles[c["id"]][1],reviewed=True,grader="delivery/1",
             turns=1+interactive.CAP*(1+bool(c.get("facts"))),
             input=len(json.dumps([c["prompt"],c["files"]]).encode())) for c in cases if c["id"] in roles}
    used.update(t["group"] for t in tasks.values())
    used.update(digest(" ".join(c["prompt"].split())) for c in cases)
    lock("missing-decisions",index|dict(tasks=tasks),profile|dict(bank=digest({c["id"]:c for c in cases if c["id"] in roles})))
    for key, packets in additions.items():
        tasks = {}
        for rows in packets.values():
            require(not tasks.keys() & rows.keys(), "Materials conflict. Preserve old cases and issue new IDs.")
            tasks.update(rows)
        require(len({t["prompt"] for t in tasks.values()})==len(tasks),"An existing prompt cannot be a new scenario.")
        for t in tasks.values():
            (held if t["holdout"] else used).update((t["group"],t["prompt"]))
        require(not held & used, "A reserved scenario or prompt is already active in another panel.")
        index = dict(tasks=tasks,checks={k:[v["role"]] for k,v in tasks.items()},retired={})
        lock(key,index,dict(index=digest(sorted(packets)),targets=["target"],guards=["risk"]))
    return results

def suggest(text, concepts, retrieval):
    """Offer up to two historical leads. Require an anchor and an independent supporting cue."""
    text = re.sub(r"[\s_‐‑–—-]+", " ", text.casefold())
    spans = {k:m.span() for k,p in concepts.items() if (m:=p.search(text))}
    leads = {}
    for ref,(anchor,*support) in retrieval.items():
        if anchor in spans:
            start,end = spans[anchor]
            others = [k for k in support if k in spans and (spans[k][1]<=start or spans[k][0]>=end)]
            if others:
                leads[ref] = [anchor,*others]
    return {ref:leads[ref] for ref in sorted(leads,key=lambda r:(-len(leads[r]),r))[:2]}

def collect(root, directory, digest, search, incoming=None, save=False, admit=None):
    """Under the maintenance lock, re-evaluate each immutable source revision against current coverage."""
    docs = {}
    for path in directory.glob("source-*.json"):
        ConfigError.reject_if(log.linked(path) or not path.is_file(), "Check the local intake record.")
        with log.file_in(path,"rb") as f:
            doc = log.json_object(f.read(8*1024*1024))
        revision = digest(doc)
        ConfigError.reject_if(path.name!="source-"+revision+".json", "Intake hash changed. Preserve the original.")
        docs[revision] = doc
    previous = set(docs)
    if incoming:
        docs[digest(incoming)] = incoming
    if not docs:
        return {}
    def read(file):
        return log.json_object((root/"bench"/file).read_bytes())
    bank, settings, public = map(read,("article-coverage.json","intake-rules.json","public-evidence.json"))
    from .maintenance import search_index
    lookup, rules = search_index(root),settings["mechanisms"]
    coverage, recipe = runpy.run_path(str(root/"scripts/screen.py"))["coverage"],read("paired-1.json")
    proposals, active = {},defaultdict(dict)
    for revision, doc in docs.items():
        if "materials" in doc:
            packet = doc["materials"]
            (key,tasks), signature = validate(packet,settings,digest), digest(packet)
            marker = directory/("admitted-"+signature)
            activate = bool(incoming and previous and revision in previous and doc==incoming and admit==signature)
            accepted = marker.exists() and log.keep(marker,signature.encode(),False)
            ConfigError.reject_if(log.linked(marker) or marker.exists() and not accepted, "Check the private material approval.")
            if activate or accepted:
                for condition in packet["conditions"]:
                    active[key+"/"+digest(condition)][signature] = tasks
            proposals[signature] = dict(mechanism=key,cases=len(tasks),admitted=activate or accepted,conditions=list(map(digest,packet["conditions"])))
    require(not admit or incoming and digest(incoming) in previous and digest(incoming.get("materials"))==admit
            and admit in proposals, "Save and review this exact material packet before admission.")
    panels = probe(recipe,settings,bank,active,digest)
    entries = {e["id"]:e for a in public["articles"] for e in a["entries"]}
    claims, gaps, seen = {}, defaultdict(set), {}
    patterns = {k:re.compile(v["pattern"], re.I) for k,v in rules.items() if "pattern" in v}
    cues = {k:re.compile(v["cues"], re.I) for k,v in rules.items() if "cues" in v}
    concepts = {k:re.compile(v) for k,v in settings["concepts"].items()}
    for revision, doc in sorted(docs.items()):
        for number,c in enumerate(doc["candidates"],1):
            instruction, condition = (c[k].strip() for k in ("instruction","condition"))
            hits = [k for k,p in patterns.items() if p.search(instruction)]
            suggestions = [k for k,p in cues.items() if p.search(instruction)] + [k for k,p in patterns.items() if p.search(condition)]
            if "mechanism" in c:
                require(c["mechanism"] in rules and c["mechanism"]!="unknown","Use one supported mechanism from the intake rules.")
                hits, suggestions = [c["mechanism"]], hits+suggestions
            rule = rules[key := hits[0] if len(hits)==1 else "unknown"]
            effect, opposite = c.get("effect") or rule.get("effect"), bool(NEGATIVE.search(instruction))
            unknown = revision if condition=="unspecified" or key=="unknown" else None
            contrast = {k:c.get(k,rule.get(k)) for k in ("ordinary","metric","risk","population")}
            identity = digest([instruction,condition,c["kind"],effect,c.get("match"),key,unknown,contrast])
            src = dict(revision=revision,pick=number,source=digest(doc["url"]),quote=digest(c["quote"]),annotated="mechanism" in c)
            if identity in claims:
                claims[identity]["sources"].append(src)
                continue
            matches = search(c["quote"],4,index=lookup)
            signals = suggest(instruction+" "+condition,concepts,settings["retrieval"])
            leads = (ref for hit in hits+suggestions for ref in rules[hit].get("history",[]))
            related = list(dict.fromkeys([*signals,*leads,*(x["id"] for x in matches)]))
            history = []
            for ref in dict.fromkeys([c.get("match"),*related]):
                if entry := entries.get(ref):
                    row = public["comparisons"][name := entry["comparison_id"]]
                    history.append(dict(id=ref,comparison=name,usage=row.get("usage_id"),controls=row.get("control_pool_id"),
                                        condition=entry["condition"],finding=entry["finding"],arm=entry.get("advice_arm","treatment"),
                                        measured=row.get("treatment_ran"),metric=row.get("primary_metric")))
            profile = coverage(bank, recipe, doc["url"], c)
            scope, family = profile.get("scope"), rule["family"]
            route = ("review scope" if c["kind"] not in ("wording","clarification") or c.get("match")
                     else "human judgment" if family=="owner" else "split mechanisms" if len(hits)>1 and not c.get("effect")
                     else "identify objective" if key=="unknown"
                     else "identify condition" if condition=="unspecified" else "review direction" if opposite else "control ceiling" if profile.get("state")=="control ceiling"
                     else "verify scope" if effect and (not scope or effect!=rule.get("effect") or profile.get("hold"))
                     else "check compatible controls" if scope
                     else "extend grader" if family in ("code","decision","timing") else "propose shared tasks")
            gap = (rule.get("effect") or key)+"/"+family
            if c.keys() & contrast.keys():
                route = "review contrast"
            panel = key+"/"+digest(condition)
            if panel in active and route in ("extend grader","propose shared tasks"):
                route = "private diagnostic only" if panels[panel]["panel"]["selected"] else "review panel gaps"
            if route in ("extend grader","propose shared tasks","review panel gaps"):
                gaps[gap].add(identity)
            claims[identity] = dict(sources=[src],mechanism=key,condition=digest(condition),intervention=digest(instruction),
                panel=panel if route in ("private diagnostic only","review panel gaps") else None, missing_condition=condition=="unspecified",direction="negative" if opposite else "positive",
                route=route,scope=scope if route=="check compatible controls" else None,related=related,history=history,signals=signals,alternatives=hits,
                review_hints=sorted(set(suggestions)-set(hits)),contrast=digest(contrast),predicate=digest(NEGATIVE.sub("",instruction,1).casefold()),
                relations=[r for hit in matches for r in hit["relations"]],**{k:"private override" if k in c else rule[k] for k in ("mistake","ordinary","metric","expected","risk","family")})
    links,quoted,review = [],{},defaultdict(list)
    for key,claim in claims.items():
        for clue in (claim["intervention"],*claim["signals"]):
            review[clue].append(key)
        for span in claim["sources"]:
            prior = quoted.setdefault((span["source"],span["quote"]),key)
            if key!=prior:
                links.append([prior,key,"same passage, verify attribution"])
        name = claim["mechanism"]
        if name!="unknown":
            group = (name,claim["direction"],claim["condition"],claim["contrast"])
            predicate = (name,claim["condition"],claim["predicate"])
            for other in dict.fromkeys(seen.setdefault(index,key) for index in [name,group[:2],group[:3],group,predicate]):
                if key==other:
                    continue
                prior = claims[other]
                reason = ("possible conflict" if claim["direction"]!=prior["direction"] and other==seen[predicate] else "different conditions" if
                          claim["condition"]!=prior["condition"] else "different contrast" if claim["contrast"]!=prior["contrast"] else "different intervention")
                links.append([other,key,reason])
    for name in sorted(rules.keys() & seen.keys()):
        links.extend([seen[child],seen[name],"possible component"] for child in rules[name].get("component",[]) if child in seen)
    for locked in panels.values():
        path = directory/("panel-"+locked["panel"]["lock"]+".json")
        persist = bool(incoming and (save or admit))
        if persist or path.exists() or log.linked(path):
            require(log.keep(path,json.dumps(locked,sort_keys=True).encode(),persist),"Use immutable panel records outside Git.")
    if incoming and save:
        path = directory/("source-"+digest(incoming)+".json")
        require(log.keep(path,json.dumps(incoming,sort_keys=True).encode(),True),"Use a private data directory outside Git.")
    if admit:
        require(log.keep(directory/("admitted-"+admit),admit.encode(),True),"Cannot record private admission.")
    groups = {k:v for k,v in review.items() if len(v)>1 and any(claims[i]["mechanism"]=="unknown" for i in v)}
    return dict(claims=claims,links=links,review_groups=groups,materials=proposals,panels=panels,gaps={k:sorted(v) for k,v in gaps.items()},
                revisions=sorted(docs),bank=digest([bank,settings,public]),model_calls=0,approved=False)
