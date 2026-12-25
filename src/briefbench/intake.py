"""Local advice inventory. Proposed scope matches never enable execution."""
import json, re, runpy
from collections import defaultdict

from . import admission, diagnostics, log, quality, research
from .errors import ConfigError, require

NEGATIVE = re.compile(r"(?i)\b(?:never|(?<!to )(?<!can )(?<!helps )avoid|do not|don['’]t|without|must not|should not|no)\s+(?!(?:matter|longer)\b)|不要|不得|别问|禁止|无需")
CONDITION = r"(?:when\b|if\b|unless\b|for\b|before\b|after\b|during\b|where\b|given\b|with\b|当|若|如果|对于|在|面对|遇到|需要|只要|除非|针对|每当|假如|一旦|为|要是|要做|想知道)"
ASK = re.compile(r"(?i)^ask[.!]?$|\b(?:ask (?:me|if|when|whether|about|the (?:user|client)|for (?:clarification|a rule))|interview|clarify|questions?)\b|澄清|追问|询问|先问|访谈|问清")

EXAMPLE = re.compile(r"(?i)^(?:for (?:example|instance)\b|example\b|case study\b|suppose\b|imagine\b|(?:we|i) (?:once|recently|found|saw|worked|ran into|asked)\b|例如|比如|举例|案例|示例|假设|上次|我(?:们)?(?:曾|遇到|发现|上次)|有一次)")
GAP = re.compile(r"(?i)\b(?:ambiguous|unclear|missing|unknown|undefined|incomplete|conflicting|unspecified)\b|不明确|不清|模糊|不确定|缺少|缺失|未定义|不完整|冲突|分散")
SITUATION = re.compile(r"(?i)^(?:the (?:issue|problem|challenge|risk)\b|(?:users?|customers?|teams?) (?:often|sometimes|rarely)\b|(?:context|scenario|background)[:：]|问题是|有时|(?:用户|客户)(?:经常|常常)|(?:背景|场景|问题)[:：])")

DIRECTIVE = r"(?:[^.!?;。？！]{0,90}\b(?:must|ought|should|recommend(?:s|ed)?|suggest(?:s|ed)?|propose[ds]?|advise[ds]?|please|needs? to|has to|have to)\b|[^。？！.!?;]{0,60}(?:请|建议|推荐|不妨|应该|应当|务必|先做|要让|要求|必须|需要|不要|不得|禁止))"
PAST = r"(?:[a-z]{3,}ed|used|set up|found|saw|built|made|spent|ran|did|took|had|got|broke|became|went|won|lost|came|chose|wrote|gave|kept|felt|fell|grew|rose|left|met|paid|led|told|forgot|sent|held)"
OBSERVATION = (r"(?:(?:this article|our results?|the results?|this (?:reduced|increased|improved|saved)|(?:last|this) (?:week|month|year)|yesterday|previously|thanks? for|thank you for)\b|"
               rf"(?!{DIRECTIVE})(?:(?:we|i|they) {PAST}\b|"
               r"(?:(?!(?:my|the|our|a) (?:advice|recommendation|tip|prompt|trick|suggestion)\b)(?:the|a|an|both|each|every|all|these|our|my|this|those|its|their)(?: [\w'-]+){1,6}|[a-z]+(?<!s)s|it|there) "
               rf"(?:{PAST}|was|were|is|are|has|have|can lead|prefers?|cost)\b)|"
               rf"(?!{DIRECTIVE})(?:本文|实验结果|结果显示|作者在|这是|谢谢(?:大家|阅读)|感谢阅读|"
               r"(?:两|三|每|多个|各|这些|那些)(?:个|种|条|组|份|张)?(?:版本|页面|表单|入口|函数|测试|按钮|方案|结果|方法)[^。！？]{0,22}(?:不一致|一致|不一样|一样|相同|不同|相似|相近|差不多|没有差别|都成功|都失败|都通过|都正常)(?:了)?(?=[。！？]|$)|"
               r"(?:之前|此前|当时|最近|去年|昨天|上周|上(?:个)?月|(?:上|本|这|那)一?次|曾经|[新旧老][版的]|原来的|最初|最开始|起初|(?:这|那|本)(?:一|个)?(?:页|屏|段|例|版本|项目|网站|表单)|(?:我|他)们|问题|读者)[^。！？]{0,36}(?:很|是|了|太|曾|有|过|看起来|观察到|实测|发现|反馈)))")
EXPLANATION = admission.EXPLANATION
EXCLUSION = r"(?:not (?:for|when)|except (?:when|for)|does not apply|(?:do not|don't) use (?:it|this) (?:for|when)|不适用|不建议用于|例外)"
def _passages(text, registered):
    """Keep line numbers in the original, including front matter. Fenced prompts are inert excerpts."""
    skip = header[0].count("\n")+1 if (header:=re.match(r"(?ms)\A---\r?\n.*?^---[ \t]*\r?$",text)) else 0
    fence,lines = None,text.splitlines()
    for n,line in enumerate(map(str.strip,lines),1):
        if not line or n<=skip:
            continue
        if marker := re.match(r"(```+|~~~+)",line):
            if not fence or line.startswith(fence):
                fence = None if fence else marker[0]
            continue
        if line.startswith(("§","---","===")) or re.match(r"^(?:name|description|metadata|version|license|disable-model-invocation):",line):
            continue
        if title := re.fullmatch(r"(#{1,6})\s+(.+?)(?:\s+#+)?",line):
            if not fence:
                yield n,len(title[1]),title[2],False
            continue
        if not fence and n<len(lines) and re.fullmatch(r"(?:===+|---+)\s*",lines[n]):
            yield n,1 if lines[n].startswith("=") else 2,line,False
            continue
        content = re.sub(r"^(?:>\s*)*(?:(?:[-*+•]|\d+[.)])\s+|\d+、\s*)?","",line)
        if content in registered:
            yield n,0,content,True
            continue
        # Split independent clauses with their own subjects. Do not split a method from its purpose.
        for part in re.split(rf"(?i)[;；]\s*(?=(?:but |and |however, )?(?:i |we |our |my |the team |for |when |please |to (?:avoid|reduce|prevent)|ask |use |check |add |verify |test |inspect |review |attach |list |i prefer |先|我|团队|请|但|为(?:了|避免|减少)|建议|当|如果))|(?<=[.!?。！？])\s*(?={CONDITION}|{DIRECTIVE}|{OBSERVATION}|{EXPLANATION}|{EXCLUSION}|(?:i (?:prefer|like|love|hate)|(?:our |the )?(?:team|client|project) (?:requires|mandates)|then (?:verify|check|ask|test|inspect|review)|ask|plan|tell|review|avoid|use|check|compare|assess|address|discuss|inspect|audit|trace|validate|measure|record|prefer|keep|test|specify|choose|name|list|write|verify|set|improve|try|design|isolate|separate|never|do not|don['’]t|request|define|consider|remove|identify|ensure|show|provide|give|examine|state|explain|include|let|start|add)\b|我(?:偏好|喜欢|个人|更喜欢)|团队(?:要求|规定)|请|先|再让|要求|建议|优先|避免|审查|检查|让模型|列出|不要|注意|选择|排除|明确)",content):
            if part.strip():
                yield n,0,part.strip(),bool(fence or line!=content and not line.endswith((":", "：")))

def extract(text, entries=()):
    """Keep advice distinct from supporting spans. Never invent an author condition."""
    candidates, sections, previous = [], {0:{}}, None
    entries = tuple(entries)
    registered = {r["condition"].casefold() for r in entries}
    passages = list(_passages(text,{r["advice"] for r in entries if "advice" in r}))
    for i,(n,level,quote,isolated) in enumerate(passages):
        def span(kind,body=quote):
            return dict(line=n,kind=kind,text=body)
        body = quote.strip("*_ ").rstrip(",:，：.。").strip()
        example = EXAMPLE.match(body)
        exclusion = re.match(EXCLUSION,body,re.I)
        explicit = re.match(rf"(?i)^(?:{CONDITION}.+|.{{1,200}}时$|.{{0,12}}适用(?:于|场景|条件).+|.{{0,36}}(?:applies to|applies when|useful when|works best when)\b|use this (?:if|when|for)\b)",body)
        label = re.fullmatch(r"(?i)(?:examples?|case stud(?:y|ies)|(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten) (?:tips|rules|patterns|lessons|things|tricks|prompts|examples)\b[^:：.!?]*|here is the prompt|prompt|示例提示词|提示词如下|案例|示例|场景|适用场景|适用条件)\s*\d*",body)
        if level:
            previous = None
            sections = {k:v for k,v in sections.items() if k<level}
            topic = re.search(r"(?i)\b(?:reports?|audits?|code reviews?|memos?|documents?|models?|criteria|specifications?|python|web|css|interfaces?|pages?)\b|报告|报表|核对|决策|审计|资料|模型|验收|代码审查|网页|前端|架构",body)
            origin = None if exclusion or label else "Inferred" if example else "Explicit" if explicit or GAP.search(body) else "Inferred" if topic or SITUATION.match(body) or body.casefold() in registered else None
            sections[level] = {"heading":(span("exclusion" if exclusion else "heading",body),origin)}
            continue
        match = None if example or exclusion else re.match(rf"(?i)^({CONDITION}.{{1,200}}?|[^，,。]{{2,80}}时)[,，:：]\s*(.+)",quote)
        frame = sections[max(sections)]
        if match and re.fullmatch(r"(?i)(?:try this|do the following|follow these steps|建议如下|可以这样做|请按以下步骤)[:：]?",match[2]):
            body,match = match[1],None
        if match and not isolated and re.match(r"(?i)(?:(?:we|i|users?|teams?|they|the model) (?:often|sometimes|usually)\b|(?:我们|我|用户|模型|团队)?(?:经常|常常|往往|容易|可能会))", match[2]):
            frame["paragraph"] = span("paragraph",match[1]),"Explicit"
            frame["explanation"] = span("explanation",match[2]),None
            previous = None
            continue
        role = "exclusion" if exclusion else "explanation" if re.match(EXPLANATION,body,re.I) else "observation" if re.match(OBSERVATION,match[2] if match else body,re.I) else None
        if not isolated and i+1<len(passages) and not previous and not re.search(DIRECTIVE,body,re.I):
            if not match and admission.marked("obstacle",body):
                frame["paragraph"] = span("paragraph",body),"Inferred"
                continue
            if match and re.match(r"(?i)(?:[\w-]+ ){1,5}(?:is|are) (?:included|provided|inserted|applied|available|called)\b", match[2]):
                frame["background"] = span("background"),None
                continue
        if role=="observation" and (isolated or re.match(r"(?i)^(?:i |we |我)",body)) and admission.marked("preference",body):
            role = None
        situation = SITUATION.match(body) or GAP.search(body) and re.search(r"(?i)\b(?:is|are|was|were)\b|(?:不明确|不清楚?|模糊|不完整|未定义)$",body)
        if role and (match or not (role=="observation" and not isolated and i+1<len(passages) and (example or situation))):
            if previous:
                previous.append(span(role))
            else:
                label = "background" if role=="observation" else role
                frame[label] = span(label),"Inferred" if role=="explanation" and GAP.search(body) else None
            continue
        if not isolated and not match:
            if admission.marked("problem",body) and i+1<len(passages) and not re.search(DIRECTIVE,body,re.I) and not explicit:
                frame["paragraph"] = span("paragraph",body),"Inferred"
                previous = None
                continue
            if label:
                continue
            if example:
                frame["example"] = span("example"),"Inferred"
                previous = None
                continue
            if i+1<len(passages) and (explicit or situation):
                frame.pop("example",None)
                frame.pop("explanation",None)
                frame["paragraph"] = span("paragraph",body),"Explicit" if explicit else "Inferred"
                previous = None
                continue
        support = [pair for section in sections.values() for pair in section.values()]
        instruction = quote
        if match:
            instruction = match[2]
            support.append((span("inline",match[1]),"Explicit"))
        elif previous:
            support.extend((p,"Explicit") for p in previous if p["kind"]=="inline" and p["line"]==n)
        known = [(part["text"],origin) for part,origin in support if origin and 0<len(part["text"])<=2048]
        condition,origin = max(reversed(known),key=lambda p:p[1]=="Explicit",default=("unspecified",None))
        previous = [dict(part,condition_origin=source) for part,source in support]+[span("advice")]
        channel = admission.change(instruction)
        kind = ("workflow" if channel=="access" else channel) if channel!="prompt" else "clarification" if ASK.search(instruction) else "wording"
        candidates.append(dict(quote=quote,condition=condition,instruction=instruction,kind=kind,condition_origin=origin,context=previous))
    require(text.strip() and len(candidates)<=256, "Supply a nonempty source with at most 256 advice spans. Preserve their conditions.")
    return candidates

def qualifications(candidate):
    """An inline condition cannot erase a narrower section or exception."""
    return [p["text"] for p in candidate.get("context",[]) if p["kind"]=="exclusion" or
            p.get("condition_origin")=="Explicit" and p["text"]!=candidate["condition"]]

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
        ids = [c["id"] for c in chosen["selected"]]
        results[key] = dict(panel=chosen,cold=panels.price(chosen),warm_if_compatible=panels.price(chosen,ids))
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
        index = dict(tasks=tasks,checks={k:[v.get("check",v["role"])] for k,v in tasks.items()},retired={})
        spec = settings["diagnostics"]["profiles"].get(key.split("/")[0],{})
        workflow = {k:spec[k] for k in ("preparation",) if k in spec}
        lock(key,index,dict(index=digest(sorted(packets)),targets=spec.get("targets",["target"]),guards=["risk"],**workflow))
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

def collect(root, directory, digest, search, incoming=None, save=False, admit=None, runs=None):
    """Under the maintenance lock, re-evaluate each immutable source revision against current coverage."""
    revisions = (p.stem.removeprefix("source-") for p in directory.glob("source-*.json"))
    docs = {key:quality.load(directory,"source",key,digest) for key in revisions}
    previous = set(docs)
    if incoming:
        require(len(json.dumps(incoming))<=8*1024*1024, "Split the source at section boundaries to keep the private record within 8 MiB.")
        docs[digest(incoming)] = incoming
    if not docs:
        return {}
    def read(file):
        return log.json_object((root/"bench"/file).read_bytes())
    bank, settings, public = map(read,("article-coverage.json","intake-rules.json","public-evidence.json"))
    from .maintenance import search_index
    lookup, rules = search_index(root),settings["mechanisms"]
    screen, recipe = runpy.run_path(str(root/"scripts/screen.py")),read("paired-1.json")
    if runs is None:
        inbox = screen["exchange"](root)
        inbox.home = directory.parent/"bench"/"inbox"
        runs = inbox.receive(None,False)["runs"] if inbox.home.is_dir() else []
    proposals, active, drafts, eligible = {},defaultdict(dict),{},set()
    current = digest(incoming) if incoming else None
    def register(signature, key, tasks, conditions, mine):
        marker = directory/("admitted-"+signature)
        accepted = marker.exists() and log.keep(marker,signature.encode(),False)
        ConfigError.reject_if(log.linked(marker) or marker.exists() and not accepted, "Check the private material approval.")
        if mine and current in previous:
            eligible.add(signature)
        active_now = accepted or admit==signature and signature in eligible
        if active_now:
            for condition in conditions:
                active[key+"/"+condition][signature] = tasks
        proposals[signature] = dict(mechanism=key,cases=sum(not t["holdout"] for t in tasks.values()),admitted=active_now,conditions=conditions)
    patterns = {k:re.compile(v["pattern"], re.I) for k,v in rules.items() if "pattern" in v}
    def mechanisms(c):
        instruction = c["instruction"].strip()
        action = re.split(r"(?i)\s+(?:in order )?to (?:avoid|prevent|reduce|improve|limit|catch|detect|ensure)\b|[，,]\s*(?:以便|从而|避免|防止|减少|提高)",instruction,maxsplit=1)[0]
        return [k for k,p in patterns.items() if p.search(action)]
    for revision, doc in docs.items():
        if "materials" in doc:
            packet = doc["materials"]
            (key,tasks), signature = validate(packet,settings,digest), digest(packet)
            matched = {c["condition"] for c in doc["candidates"] if mechanisms(c)==[key]
                       and c.get("mechanism",key)==key and not qualifications(c)
                       and c.get("condition_origin") not in ("Inferred","Exploratory")
                       and (r:=admission.read(c,doc["text"]))["eligible"]
                       and not r.get("mapping") and not r["activation_required"]}
            supported = set(packet["conditions"]) <= matched
            if supported or (directory/("admitted-"+signature)).exists():
                register(signature,key,tasks,list(map(digest,packet["conditions"])),supported and revision==current)
    entries = {e["id"]:e for a in public["articles"] for e in a["entries"]}
    claims, gaps, seen = {}, defaultdict(set), {}
    cues = {k:re.compile(v["cues"], re.I) for k,v in rules.items() if "cues" in v}
    concepts = {k:re.compile(v) for k,v in settings["concepts"].items()}
    for revision, doc in sorted(docs.items()):
        for number,c in enumerate(doc["candidates"],1):
            instruction, condition = (c[k].strip() for k in ("instruction","condition"))
            hits = mechanisms(c)
            suggestions = [k for k,p in cues.items() if p.search(instruction)] + [k for k,p in patterns.items() if p.search(condition)]
            if "mechanism" in c:
                require(c["mechanism"] in rules and c["mechanism"]!="unknown","Use one supported mechanism from the intake rules.")
                hits, suggestions = [c["mechanism"]], hits+suggestions
            rule = rules[key := hits[0] if len(hits)==1 else "unknown"]
            effect, opposite = c.get("effect") or rule.get("effect"), bool(NEGATIVE.search(instruction))
            unknown = revision if condition=="unspecified" or key=="unknown" and "host" not in c else None
            contrast = {k:c.get(k,rule.get(k)) for k in ("ordinary","metric","risk","population")}
            origin = c.get("condition_origin")
            context = [dict(kind=p["kind"],line=p["line"],hash=digest(p["text"]),condition_origin=p.get("condition_origin")) for p in c.get("context",[])]
            basis = [instruction,condition,c["kind"],effect,c.get("match"),key,unknown,contrast]
            if "host" in c:
                basis.append([c["evaluation"],c.get("diagnostic")])
                if "filter" in c:
                    basis.append(c["host"]["filter"])
                if c.get("panel") or c.get("source_condition"):
                    basis.append([c.get("panel"),c.get("source_condition")])
                if c.get("core") or c.get("borrow"):
                    basis.append([c.get("core"),c.get("borrow")])
                if c.keys() & {"operation","placement","rendering"}:
                    basis.append([c.get(k) for k in ("operation","placement","rendering")])
                if "exposed" in c:
                    basis.append(c["exposed"])
                if "value" in c or c["host"].get("issues"):
                    basis.extend((c.get("value"),c["host"].get("issues")))
            basis.extend(p["hash"] for p in context if p["kind"]=="explanation")
            qualifiers = qualifications(c)
            if qualifiers or origin in ("Inferred","Exploratory"):
                basis.extend((origin,qualifiers))
            reading = admission.read(c,doc["text"])
            identity = digest([basis,reading["role"],reading["support"][1:]])
            src = dict(revision=revision,pick=number,source=digest(doc["url"]),quote=digest(c["quote"]),annotated="mechanism" in c,
                       condition_origin=origin,context=context)
            if identity in claims:
                claims[identity]["sources"].append(src)
                if claims[identity]["condition_origin"]!=origin:
                    claims[identity]["condition_origin"] = None
                continue
            matches = search(c["quote"],4,index=lookup)
            signals = suggest(instruction+" "+condition,concepts,settings["retrieval"])
            leads = (ref for hit in hits+suggestions for ref in rules[hit].get("history",[]))
            related = list(dict.fromkeys([*signals,*leads,*(x["id"] for x in matches)]))
            if "host" in c:
                # Keep saved leads without reranking the entire public index for every older reading.
                related = list(dict.fromkeys([*c.get("value",{}).get("history",{}),*related]))
            history = []
            exact = diagnostics.existing(entries,c)
            for ref in dict.fromkeys([c.get("match"),exact,*related]):
                if entry := entries.get(ref):
                    row = public["comparisons"][name := entry["comparison_id"]]
                    history.append(dict(id=ref,comparison=name,usage=row.get("usage_id"),controls=row.get("control_pool_id"),
                                        condition=entry["condition"],finding=entry["finding"],arm=entry.get("advice_arm","treatment"),
                                        measured=row.get("treatment_ran"),metric=row.get("primary_metric"),grader=row["grader"],tasks=row["task_scope"],
                                        scope=row["research_scope"],limited=bool(row.get("probe_limit")),artifacts=row.get("runtime_sources",[])))
            profile = screen["coverage"](bank, recipe, doc["url"], c)
            scope, family = profile.get("scope"), rule["family"]
            route = ("review scope" if c["kind"] not in ("wording","clarification") or c.get("match")
                     else "human judgment" if family=="owner" else "split mechanisms" if len(hits)>1 and not c.get("effect")
                     else "identify objective" if key=="unknown"
                     else "identify condition" if condition=="unspecified" else "review direction" if opposite else "control ceiling" if profile.get("state")=="control ceiling"
                     else "verify scope" if effect and (not scope or effect!=rule.get("effect") or profile.get("hold"))
                     else "check compatible controls" if scope
                     else "extend grader" if family in ("code","decision","timing") else "propose shared tasks")
            if c.keys() & contrast.keys():
                route = "review contrast"
            if qualifiers or origin in ("Inferred","Exploratory"):
                route = "review condition"
            claims[identity] = dict(sources=[src],admission=reading,mechanism=key,condition=digest(condition),condition_origin=origin,intervention=digest(instruction),
                panel=None,missing_condition=condition=="unspecified",direction="negative" if opposite else "positive",
                route=route,scope=scope if route=="check compatible controls" else None,related=related,history=history,signals=signals,alternatives=hits,
                review_hints=sorted(set(suggestions)-set(hits)),contrast=digest(contrast),predicate=digest(NEGATIVE.sub("",instruction,1).casefold()),
                relations=[r for hit in matches for r in hit["relations"]],**{k:"private override" if k in c else rule[k] for k in ("mistake","ordinary","metric","expected","risk","family")})
    config, pending = settings["diagnostics"], {}
    for identity,row in claims.items():
        key, condition = row["mechanism"],row["condition"]
        panel = key+"/"+condition
        reading = row["admission"]
        condition_review = row["route"]=="review condition"
        if reading.get("origin")=="host":
            # An original can support research long before a comparable panel exists.
            first = row["sources"][0]
            source = docs[first["revision"]]
            # A saved mismatch stays readable when search ranking changes. No
            # catalog entry can turn a search hit into a measured comparison.
            row["research"] = research.assess(public,bank,source["url"],source["candidates"][first["pick"]-1],
                                               settings["quality"],lookup[1])
            route = row["research"]["rule"] if "filter" in reading and not reading["eligible"] else reading["role"]
            row.update(route=route,scope=None,diagnosis=dict(action=route,
                       reason=row["research"]["why"],tasks={},control_leads=[]))
            continue
        if reading.get("mapping"):
            route = row["route"] if condition_review or row["direction"]=="negative" else "review outcome"
            action = "comparison" if row["direction"]=="negative" else "review"
            row.update(route=route,scope=None,diagnosis=dict(action=action,reason=reading["reason"],tasks={},control_leads=[]))
            continue
        if not reading["eligible"]:
            prior = diagnostics.diagnose(row,docs,settings,bank,entries,runs)
            if not reading["terminal"] and (prior.get("record") or prior.get("receipts") or prior["action"] in ("eligibility","comparison","review")):
                row.update(diagnosis=prior,scope=None)
                if row["route"] in ("propose shared tasks","extend grader","check compatible controls"):
                    row["route"] = reading["role"]
                continue
            row.update(route=row["route"] if condition_review else reading["role"],scope=None,
                       diagnosis=dict(action=reading["role"],reason=reading["reason"],tasks={},control_leads=[]))
            continue
        diagnosis = row["diagnosis"] = diagnostics.diagnose(row,docs,settings,bank,entries,runs)
        if diagnosis["action"]=="unmeasurable" and row["route"] in ("extend grader","propose shared tasks"):
            row["route"] = "human judgment"
        if diagnosis["action"]!="materials" or key not in config["profiles"]:
            continue
        row["route"] = "propose shared tasks"
        if panel not in drafts:
            drafts[panel] = diagnostics.generate(config,key,condition,grade)
        packet,tasks = drafts[panel]
        signature = diagnosis["proposal"] = digest(packet)
        mine = any(src["revision"]==current for src in row["sources"])
        path = directory/("draft-"+signature+".json")
        accepted = (directory/("admitted-"+signature)).exists()
        if save and mine or admit==signature or accepted or path.exists() or log.linked(path):
            require(log.keep(path,json.dumps(packet,sort_keys=True).encode(),save and mine and not admit and not accepted),
                    "Save and review this exact diagnostic before admission. Check the original draft.")
        register(signature,key,tasks,[condition],mine)
        proposals[signature].update(grader=packet["grader"],origin=packet["origin"],validated=True)
    require(not admit or admit in eligible, "Save and review this exact material packet before admission.")
    panels = probe(recipe,settings,bank,active,digest) if active or any(r["admission"]["eligible"] and r["admission"].get("origin")!="host" for r in claims.values()) else {}
    for identity,row in claims.items():
        key, diagnosis = row["mechanism"],row["diagnosis"]
        panel = key+"/"+row["condition"]
        if row["admission"]["terminal"]:
            continue
        if not row["admission"]["eligible"] or row["admission"].get("mapping"):
            if not diagnosis.get("record") and not diagnosis.get("receipts"):
                pending[identity] = dict(action=diagnosis["action"],gap=row["admission"]["reason"],references=row["sources"])
            continue
        if row["admission"].get("origin")=="host":
            continue  # Resolve the actual diagnostic before classifying coverage below.
        if row["route"] in ("extend grader","propose shared tasks") and diagnosis["action"] in ("materials","grader"):
            if panel in active:
                row["panel"] = panel
                if panels[panel]["panel"]["selected"]:
                    row["route"] = "private diagnostic only"
                    diagnosis.update(action="covered",reason=config["actions"]["covered"],lock=panels[panel]["panel"]["lock"])
                    continue
                row["route"] = "review panel gaps"
            elif diagnosis["action"]=="materials":
                row["route"] = "propose shared tasks"
            gaps[(rules[key].get("effect") or key)+"/"+row["family"]].add(identity)
        if diagnosis["action"] not in ("reuse","ceiling","covered","execution") and not diagnosis.get("proposal"):
            pending[identity] = dict(action=diagnosis["action"],gap=diagnosis["reason"],references=row["sources"],endpoint=row["metric"],risk=row["risk"])
    links,quoted,review = [],{},defaultdict(list)
    for key,claim in claims.items():
        for clue in (() if claim["admission"]["terminal"] else (claim["intervention"],*claim["signals"])):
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
                          claim["condition"]!=prior["condition"] else "different contrast" if claim["contrast"]!=prior["contrast"]
                          else "different context" if claim["intervention"]==prior["intervention"] else "different intervention")
                links.append([other,key,reason])
    for name in sorted(rules.keys() & seen.keys()):
        links.extend([seen[child],seen[name],"possible component"] for child in rules[name].get("component",[]) if child in seen)
    assessment = quality.enrich(root,settings,claims,docs,directory.parent/"quality")
    for identity,row in claims.items():
        reading = row["admission"]
        if reading.get("origin")!="host" or not reading["eligible"]:
            continue
        first = row["sources"][0]
        c = docs[first["revision"]]["candidates"][first["pick"]-1]
        q = row["quality"]
        if q.get("lock"):
            row["diagnosis"].update(action="covered",lock=q["lock"],reason="Scoped diagnostic only. Outcomes remain open.")
            continue
        action,reason = "review","Retained without a measurement. Identify a suitable independent outcome and population."
        if reading.get("issues"):
            reason = "Review design · "+", ".join(reading["issues"])
        elif c.get("value") and row["research"]["value"]!="investigate":
            action,reason = "value",row["research"]["why"]
        elif reading["activation_required"]:
            action,reason = "execution","Verify the real activation and separate protocol."
        elif c.get("diagnostic"):
            reason = q["next"]
        elif c.get("effect") or c.get("panel"):
            action,reason = "comparison","Inspect the frozen comparison, applicable cases and open checks."
        row["diagnosis"].update(action=action,reason=reason)
        pending[identity] = dict(action=action,gap=reason,references=row["sources"],primary=c["evaluation"]["primary"])
    for locked in (*panels.values(),*assessment["panels"].values()):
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
                pending=pending,protocol=config["format"],response=config["response"],quality=assessment,
                revisions=sorted(docs),bank=digest([bank,settings,public]),model_calls=0,approved=False)
