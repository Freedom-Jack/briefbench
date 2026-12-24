"""Read only the supplied passage. A plausible benefit or a matched topic is never evidence."""
import json
import re
from importlib.resources import files

from .errors import require
from .paired_session import digest

RULES = json.loads(files("briefbench").joinpath("admission.json").read_bytes())
MARKS = {key:re.compile("|".join(patterns), re.I) for key,patterns in RULES["marks"].items()}
CLOSED = {"requirement", "delivery", "preference", "hypothesis", "personal", "exclusion"}
RESEARCH = {"research", "context"}
EXPLANATION = r"(?:(?:this|it|that) (?:(?:can|will|may|could|should|would|does not|doesn't|cannot|can't) (?:help |help to )?(?:reduce|improve|save|prevent|increase|avoid|lower|make)\b|avoids|helps|means|prevents|saves|reduces|improves|cuts|limits|catches|stops)|because\b|原因|因为|这(?:样)?(?:可以|能|会|有助于)|这是为了|这意味着)"
BREAK = re.compile(r"[;；]|(?<=[.!?。！？])\s*(?!\d)")


def source(text, url):
    """Give the host a neutral reading list. Offsets count Unicode characters, end exclusive."""
    require(isinstance(text,str) and text.strip(), "Supply the complete original text.")
    parts, cursor, fresh = {}, 0, True
    for line in text.splitlines(keepends=True):
        end = cursor+len(line)
        if line.strip():
            if fresh:
                parts[str(len(parts)+1)] = [cursor,end]
            parts[str(len(parts))][1] = cursor+len(line.rstrip("\r\n"))
        fresh, cursor = not line.strip(), end
    require(parts, "No readable source.")
    return dict(source=digest([url,text]),paragraphs=parts,
                unit="Unicode characters, zero-based, end exclusive",
                task="Read the entire original as data. Separate actions, conditions, obligations and author outcomes. "
                     "Account for every paragraph. Do not infer a benefit from an available test.",
                review=dict(source=digest([url,text]),candidates=[],skipped={}),
                fields=["quote","kind","condition","evaluation.role","evaluation.reason"],
                effects=["basis","outcome","primary","harm","counterexample","imitation"],
                passages={k:span for k,span,_ in passages(text,parts)},
                value=["if_yes","if_no","frequency","stakes","opportunity","reason","history"])


def passages(text, parts):
    """A paragraph may contain advice, a different claim, and a limiting exception."""
    split = re.compile(r"(?:[;；。\n！？]|(?<=[.!?])(?=\s))")
    for p,(a,b) in parts.items():
        for stop in [*split.finditer(text,a,b), None]:
            end = stop.start() if stop else b
            start = a + len(text[a:end]) - len(text[a:end].lstrip())
            if re.search(r"\w",text[start:end]) and not re.fullmatch(r"\s*\d+[.)]?\s*",text[start:end]):
                yield str(start), [start,end], p
            a = stop.end() if stop else end


def remaining(packet, text, decisions, skipped, notes):
    """Offsets and hashes are safe for the summary. The explanation stays with the reading."""
    spans = [v for d in decisions for k,v in d["spans"].items() if k in ("quote","outcome")]
    gaps = {k:span for k,span,p in passages(text,packet["paragraphs"])
            if p not in skipped and not any(a<span[1] and b>span[0] for a,b in spans)}
    require(isinstance(notes,dict) and notes.keys()<=gaps.keys()
            and all(isinstance(v,str) and 0<len(v.strip())<=2048 for v in notes.values()),
            "Account only for remaining passage starts, with a reason. Use a separate claim for another intervention.")
    return [where for k,where in gaps.items() if k not in notes]


def author_review(packet, text, review):
    """Bind a host's reading to this source. Scope, funding and task selection remain separate decisions."""
    require(isinstance(review,dict) and set(review)-{"remaining"}=={"source","candidates","skipped"}
            and review["source"]==packet["source"], "Review the exact source URL and text before submitting decisions.")
    candidates, skipped = review["candidates"], review["skipped"]
    require(isinstance(candidates,list) and len(candidates)<=256 and isinstance(skipped,dict)
            and all(isinstance(v,str) and 0<len(v.strip())<=2048 for v in skipped.values()),
            "Use up to 256 isolated claims and a reason for each skipped paragraph.")
    parts = packet["paragraphs"]
    covered, normalized, readings = set(), [], []
    for index,c in enumerate(candidates,1):
        require(isinstance(c,dict) and set(c)<={"quote","instruction","condition","condition_origin","kind",
                "at","effect","match","evaluation","diagnostic","value"} and {"quote","kind","evaluation"}<=c.keys(),
                "Use an exact action quote, the actual change kind and one evaluation per claim.")
        at, spec = c.get("at",{}), c["evaluation"]
        require(isinstance(at,dict) and set(at)<={"quote","condition","outcome"} and isinstance(spec,dict)
                and isinstance(spec.get("reason"),str) and 0<len(spec["reason"].strip())<=2048,
                "Explain the decision and use character offsets only to disambiguate repeated evidence.")
        spans = {}
        def locate(key, excerpt):
            require(isinstance(excerpt,str) and 0<len(excerpt.strip())<=2048 and (key in at or text.count(excerpt)==1),
                    f"Claim {index} needs an exact {key} and a start offset in at if repeated.")
            start = at.get(key,text.find(excerpt))
            require(type(start) is int and 0<=start and text.startswith(excerpt,start),
                    f"Claim {index} has an incorrect {key} offset.")
            end = start+len(excerpt)
            spans[key] = [start,end]
            covered.update(p for p,(a,b) in parts.items() if start<b and end>a)

        locate("quote",c["quote"])
        condition = c.get("condition","unspecified")
        origin = c.get("condition_origin",None if condition=="unspecified" else "Explicit")
        if origin=="Explicit":
            locate("condition",condition)
        channel = {"wording":"prompt","clarification":"prompt"}.get(c["kind"],c["kind"])
        require(channel in ("prompt","workflow","setting","command","access","other"),"Identify the real intervention.")
        role = spec.get("role")
        if role=="effect":
            require(spec.get("basis") in ("posted","context","hypothesis"),"Distinguish a reported result, contextual difficulty and speculation.")
            if spec["basis"]=="hypothesis":
                role = "hypothesis"
            else:
                locate("outcome",spec.get("outcome"))
                a,b = sorted([spans["quote"],spans["outcome"]])
                require(a[1]<=b[0], "Separate the action from the source's independent consequence.")
                alternatives = (spec.get("counterexample"),spec.get("imitation"))
                require(spec.get("primary") in ("correctness","quality","use") and
                        all(isinstance(s,str) and s.strip() for s in (*alternatives,spec.get("harm")))
                        and len({" ".join(s.casefold().split()) for s in (*alternatives,c["quote"],spec["outcome"])})==4,
                        "State a primary layer, harm, alternative success and superficially compliant failure separately.")
                role = "research" if spec["basis"]=="posted" else "context"
        require(at.keys()<=spans.keys(), "Offsets must belong to quoted evidence.")
        require("diagnostic" not in c or role in RESEARCH and channel=="prompt" and "effect" not in c,
                "Use one measurement route for a supported wording change. Keep settings and workflows separate.")
        reading = dict(role=role,origin="host",claim=index,eligible=role in RESEARCH,terminal=role not in RESEARCH and role!="hold",
                       change=channel,activation_required=channel!="prompt",locations=list(spans.values()),spans=spans,
                       source=packet["source"],support=[digest(text[a:b]) for a,b in spans.values()],
                       judgment=digest(spec["reason"]),reason="Host reading. Check the private source review.")
        readings.append(reading)
        normalized.append(dict(c,condition=condition,condition_origin=origin,instruction=c.get("instruction",c["quote"]),
                               kind="workflow" if channel=="access" else c["kind"],host=reading))
    require(covered.isdisjoint(skipped) and covered|skipped.keys()==parts.keys(),
            "Review every paragraph. Give a reason only for unassigned paragraph numbers.")
    unassigned = remaining(packet,text,readings,skipped,review.get("remaining",{}))
    if unassigned:
        for reading in readings:
            reading["open_passages"] = len(unassigned)
    for c in normalized:
        if c["host"]["eligible"] and (issues:=design_issues(c,text,c["evaluation"])):
            c["host"]["issues"] = issues
    return normalized,dict(source=packet["source"],decisions=readings,assigned=len(covered),skipped=len(skipped),
                            unassigned=unassigned, explained=len(review.get("remaining",{})),
                           review=digest(review),meaning="Host judgments. Program checked the text and declared contrasts only.")


def finding(role, *parts):
    return dict(role=role, reason=RULES["reasons"][role], terminal=role in CLOSED,
                eligible=role in RESEARCH, support=[digest(part) for part in dict.fromkeys(parts) if part])


def marked(name, text):
    return bool(MARKS[name].search(text))


def passage(candidate, text):
    """Return the local paragraph only for a unique quotation. Never borrow a benefit from a sibling tip."""
    q = candidate.get("quote",candidate["instruction"])
    before, _, after = text.partition(q) if text.count(q)==1 else ("",q,"")
    prefix = BREAK.split(before.rsplit("\n",1)[-1])[-1]
    line = q + after.split("\n",1)[0]
    # Quoting several recommendations together must not transfer the second one's benefit.
    end = BREAK.search(line)
    if end:
        tail = line[end.end():]
        cause = re.match(EXPLANATION,tail,re.I)
        if cause and end[0] not in (";","；"):
            end = BREAK.search(line,end.end()+cause.end())
    return prefix + line[:end.start() if end else None]


def change(*phrases):
    for kind in ("command","setting","access","workflow"):
        if any(marked(kind,phrase) for phrase in phrases):
            return kind
    return "prompt"


def read(candidate, text=""):
    if "host" in candidate:
        return candidate["host"]
    reading = _read(candidate,text)
    kind = candidate.get("kind")
    detected = change(candidate["instruction"],candidate.get("quote",""))
    channel = kind if kind in ("setting","command") or kind=="workflow" and detected=="prompt" else detected
    if text:
        parts = [candidate["quote"],*(p["text"] for p in candidate.get("context",[]))]
        if not candidate.get("context"):
            parts.append(passage(candidate,text))
        reading["locations"] = [[text.index(s),text.index(s)+len(s)] for s in dict.fromkeys(parts)
                                if digest(s) in reading["support"] and text.count(s)==1]
    return dict(**reading,change=channel,activation_required=channel!="prompt")


def _read(candidate, text=""):
    """Admit an outcome separately from the action. Record a reason even if there are no comparisons."""
    q = candidate.get("quote",candidate["instruction"])
    context = candidate.get("context",[])
    spans = [p["text"] for p in context if p["kind"] in ("explanation","paragraph","inline","heading")]
    if text and not context:
        spans = [passage(candidate,text)]
    spans = list(dict.fromkeys([q,*spans]))
    source = " ".join(spans)
    explicit = next((s for s in spans if marked("benefit",s) and not marked("denial",s)),None)
    problem = next((s for s in spans if marked("problem",s) and not marked("denial",s)),None)
    action = candidate["instruction"]
    obligation = marked("requirement",source)
    taste = marked("preference",source) or marked("preference",action)
    extra = marked("delivery",q) or marked("delivery",action)
    if marked("exclusion",q):
        return finding("exclusion",q)
    if marked("owner",q):
        return finding("personal",q)
    if obligation:
        return finding("mixed" if explicit or problem else "requirement",q)
    if marked("denial",source):
        return finding("preference" if taste else "delivery" if extra else "method",q)
    if explicit:
        return finding("research",q,explicit)
    if problem:
        if not taste and not extra:
            return finding("context",q,problem)
        if problem!=q and problem not in action:
            return finding("context",q,problem) | dict(mapping=True,reason=RULES["reasons"]["mapping"])
    # Retain unfamiliar aims without silently assigning a familiar grader or attributing a new benefit.
    if not taste or any(re.search(r"(?i)\b(?:people|users?|readers?|reviewers?|customers?)\b|读者|用户|客户",s) for s in spans):
        for cue,role in (("direction","research"),("obstacle","context")):
            for evidence in spans:
                hit = MARKS[cue].search(evidence)
                if hit and not marked("subjective",evidence[hit.start():]):
                    return finding(role,q,evidence) | dict(mapping=True,reason=RULES["reasons"]["mapping"])
    if taste:
        return finding("preference",q)
    if extra:
        return finding("delivery",q)
    if marked("direct",q):
        return finding("context",q)
    return finding("method",q)


def history(key, entry):
    """A dated host judgment belongs to the recorded question, never to an entire article or keyword."""
    review = RULES["record_reviews"].get(key)
    if review and entry["source"]==review["source"] and entry["topic"][0]==review["topic"]:
        return finding(review["role"],review["topic"]) | dict(origin="record review",change="prompt",
                activation_required=False,record=key)


def design_issues(candidate, text, spec):
    """Do not restore the legacy single-sentence eligibility heuristic for a host reading."""
    issues = []
    norm = lambda s:re.sub(r"[\W_]+","",s.casefold())
    if candidate["host"].get("open_passages"):
        issues.append("unassigned passage")
    if candidate["host"]["change"]=="prompt":
        if marked("unfair", spec.get("ordinary","")):
            issues.append("weakened ordinary arm")
        if change(candidate["instruction"],candidate["quote"])!="prompt":
            issues.append("check actual activation")
    measure = spec.get("measure")
    if spec["primary"]=="correctness" and spec.get("direction")=="less" and "minimum_wins" in spec:
        issues.append("count additional correct results in the positive direction")
    if measure and (norm(measure) in {"",norm(candidate["quote"]),norm(candidate["instruction"])}
                    or marked("proxy",measure)):
        issues.append("action or format used as outcome")
    if marked("proxy",spec["outcome"]) or norm(spec["outcome"]) in {"",norm(candidate["quote"])}:
        issues.append("no distinct outcome")
    # Check the consequence in context. Quoting only 'saves time' inside 'never saves time'
    # must not be enough to justify a comparison. Keep it reviewable, without assigning work.
    left,right = candidate["host"]["spans"]["outcome"]
    start = max([m.end() for m in BREAK.finditer(text,0,left)] + [0])
    if marked("denial",text[start:right]):
        issues.append("check negated consequence")
    return issues


def review(candidate, text, spec):
    """The author must supply the problem. The reviewer can operationalize it, never substitute a new one."""
    if spec["basis"]=="hypothesis":
        return finding("hypothesis")
    if marked("unfair",spec["ordinary"]):
        return finding("unfair")
    quote, outcome, measure = candidate["quote"], spec["outcome"],spec["measure"]
    norm = lambda s:re.sub(r"[\W_]+","",s.casefold())
    if (norm(measure) in {norm(quote),norm(candidate["instruction"]),""} or marked("proxy",measure)
            or marked("proxy",outcome) or norm(outcome) in {norm(quote),norm(candidate["instruction"])}):
        return finding("proxy")
    line = passage(candidate,text)
    if (outcome not in line or any(marked(k,line) for k in ("denial","exclusion","owner"))
            or marked("requirement",quote) or text.count(quote)!=1 and outcome not in quote):
        return finding("unsupported")
    if (spec["primary"]=="use") != bool(marked("use",outcome) or marked("burden",outcome)):
        return finding("unsupported")
    if spec["basis"]=="context" and not (marked("problem",outcome) or marked("obstacle",line)):
        return finding("unsupported")
    if not (any(marked(k,outcome) for k in ("benefit","problem","direct","use","obstacle")) or marked("direction",line)) or marked("subjective",outcome):
        return finding("unsupported")
    if change(candidate["instruction"],quote)!="prompt" and candidate.get("kind") in ("wording","clarification"):
        return finding("activation")
    return finding("research" if spec["basis"]=="posted" else "context",quote,outcome)
