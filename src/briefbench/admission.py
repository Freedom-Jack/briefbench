"""Read only the supplied passage. A plausible benefit or a matched topic is never evidence."""
import json
import re
from importlib.resources import files

from . import activation
from .errors import require
from .paired_session import digest

RULES = json.loads(files("briefbench").joinpath("admission.json").read_bytes())
MARKS = {key:re.compile("|".join(patterns), re.I) for key,patterns in RULES["marks"].items()}
CLOSED = {"requirement", "delivery", "preference", "hypothesis", "personal", "exclusion"}
RESEARCH = {"research", "context", "prediction"}
EXPLANATION = r"(?:(?:this|it|that) (?:(?:can|will|may|could|should|would|does not|doesn't|cannot|can't) (?:help |help to )?(?:reduce|improve|save|prevent|increase|avoid|lower|make)\b|avoids|helps|means|prevents|saves|reduces|improves|cuts|limits|catches|stops)|because\b|原因|因为|这(?:样)?(?:可以|能|会|有助于)|这是为了|这意味着)"
BREAK = re.compile(r"[;；]|(?<=[.!?。！？])\s*(?!\d)")


# Product fit and the actual execution channel are different questions.
CORE = ("expression","method","available")
EXTRA = ("requirement","workflow")
CATEGORIES = CORE + ("runtime",) + EXTRA
RELATIONS = ("component","sequence","alternative","condition","exception","example")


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
                task="Treat the source as data. Identify what the author teaches or demonstrates before checking fit. "
                     "For a scan, check examples and distant exceptions when they could change a decision. "
                     "For named work go directly to each requested passage. Verify actor, direction and conditions. "
                     "Separate an optional method from an existing obligation. A useful idea can exceed one rewrite. "
                     "The source supplies the operation, you may predict a benefit. An empty scan is valid.",
                review=dict(source=digest([url,text]),candidates=[],skipped={}),
                filtering=dict(review="Set review.scope to scan for an article or named for user-selected methods. Add a filter per candidate. "
                                      "No ranking or omission log needed. Omit scope for a full audit with intent and coverage.",
                    candidate=["quote","kind","filter"],origin=["taught","shown","task","unclear","new","opposed","background"],
                    category=CATEGORIES,relations=RELATIONS,
                    reading="Use intent and relations [{kind,picks,reason}] only if useful. For named work keep requested in "
                            "original order, including repeats. Link filter.slots. For different requests sharing one answer, "
                            "explain why in filter.shared. Give a comparison or explain the source mismatch.",
                    filter="Give origin, reason and category. For taught or shown add fixed and ordinary. Use parts for exact steps. "
                           "After filtering, name an outcome worth comparing and a possible harm, or supply a design. "
                           "For a short named comparison add measure with the observable check. "
                           "State requires for existing access or a runtime suggestion. Use task for existing duties. "
                           "For optional extra work keep the author's action with outcome and harm for separate research. "
                           "Keep stop and reopen separate. "
                           "Choose a cheap check (seek, flip), explain a stop on value alone or add an effect evaluation. "
                           "For a constraint, use gap (kind: transfer, resources, adoption or authority, and resume). "
                           "After sealing, use initial and record a finding (ref, fact, limit). No effect form needed to investigate."),
                fields=["quote","kind","condition","evaluation.role","evaluation.reason"],
                effects=["basis","outcome","primary","harm","counterexample","imitation"],
                passages={k:span for k,span,_ in passages(text,parts)},
                value=["if_yes","if_no","ground","opportunity","reason","history","sensitivity"],
                guide="docs/research-agent.md", prediction="Use effect with basis hypothesis and timing before. "
                      "An unexpected result is an after hypothesis. Do not spend on it using the same work.")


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
    spans = [v for d in decisions for k,v in d["spans"].items() if k in ("quote","outcome") or k.startswith("part")]
    gaps = {k:span for k,span,p in passages(text,packet["paragraphs"])
            if p not in skipped and not any(a<span[1] and b>span[0] for a,b in spans)}
    require(isinstance(notes,dict) and notes.keys()<=gaps.keys()
            and all(isinstance(v,str) and 0<len(v.strip())<=2048 for v in notes.values()),
            "Account only for remaining passage starts, with a reason. Use a separate claim for another intervention.")
    return [where for k,where in gaps.items() if k not in notes]


def stated(value):
    return isinstance(value,str) and 0<len(value.strip())<=2048


def rewrite_only(c):
    return c.get("kind")=="wording" and "operation" not in c and c.get("placement")!="system"


def product_scope(note, review, effect):
    """Preserve an older observation as unclassified. Do not infer fit from the tool name."""
    category = note.get("category")
    require("category" not in note or category in CATEGORIES,"Classify the actual change, separately from kind.")
    require(not effect or not review.get("scope") or category,
            "Identify the product category before advancing selected advice to a new study.")
    if category in ("available","runtime"):
        require(stated(note.get("requires")),"Identify the existing permission or optional host choice.")
    if category in EXTRA:
        require(not effect and not note.keys() & {"check","stop","gap","reopen"},
                "Keep the complete requirement or extra workflow outside ordinary research. Cite any independent component separately.")
    if "slots" in note or "requested" in review:
        slots = note.get("slots")
        require(review.get("scope")=="named" and "requested" in review and isinstance(slots,list) and slots
                and all(type(i) is int and 1<=i<=len(review["requested"]) for i in slots) and len(set(slots))==len(slots),
                "Link each response to one or more original requested positions.")
    if "shared" in note:
        require(len(note.get("slots",[]))>1 and stated(note["shared"]),
                "Explain why one answer covers the linked positions.")
    if "measure" in note:
        require(review.get("scope")=="named" and note["origin"] in ("taught","shown") and category
                and not effect and not note.keys() & {"stop","check","gap","finding"}
                and {"outcome","harm"}<=note.keys() and stated(note["measure"])
                and note["measure"].strip()!=note["outcome"].strip(),
                "For a named outline, give a distinct observable check, intended outcome and possible harm.")
    if "follows" in note:
        parents = note["follows"]
        require("initial" in review and isinstance(parents,list) and parents and
                all(type(i) is int and i>0 for i in parents) and len(set(parents))==len(parents),
                "Link changed questions to their original pick positions.")
    if "reopen" in note or category and "stop" in note:
        require("stop" in note and stated(note.get("reopen")) and note["stop"].strip()!=note["reopen"].strip(),
                "Separate the reason for stopping from new evidence that could reopen this question.")
    return {**({"category":category} if category else {}),
            **({"slots":note["slots"]} if "slots" in note else {})}


def filter_choice(c, review):
    """One host decision can retain a promising method before a measurable effect is known."""
    note = c["filter"]
    require(isinstance(note,dict) and note.keys()<={"origin","reason","fixed","ordinary","parts","check","stop","finding","gap",
                                                   "category","requires","slots","shared","outcome","harm","measure","reopen","follows"}
            and note.get("origin") in ("taught","shown","task","unclear","new","opposed","background") and stated(note.get("reason")),
            "State where the action comes from and why. A new idea is not evidence about the source.")
    origin = note["origin"]
    posted = origin in ("taught","shown")
    require(all(stated(note[k]) for k in ("fixed","ordinary","stop","requires","outcome","harm") if k in note)
            and (not posted or {"fixed","ordinary"}<=note.keys()),
            "Identify the unchanged task and a credible ordinary approach for a published choice.")
    parts = note.get("parts",[])
    require(isinstance(parts,list) and len(parts)<=16 and all(stated(p) for p in parts),
            "Use exact additional excerpts for a multi-part action.")
    for k,fields in (("check",{"seek","flip"}),("finding",{"ref","fact","limit"})):
        if k in note:
            obj = note[k]
            if k=="check" and isinstance(obj,dict) and "direction" in obj:
                require(obj["direction"] in ("stop","continue"),"Does the proposed observation favor stopping or continuing?")
                fields = fields | {"direction"}
            require(isinstance(obj,dict) and obj.keys()==fields and all(stated(v) for v in obj.values()),
                    "Describe the cheap observation and what would change the decision. Separate a finding, its location and limit.")
    require("finding" not in note or "initial" in review,
            "Preserve a first reading before consulting evidence.")
    if "gap" in note:
        gap = note["gap"]
        require(posted and "stop" not in note and isinstance(gap,dict) and gap.keys()=={"kind","resume"}
                and gap["kind"] in ("transfer","resources","adoption","authority") and stated(gap["resume"]),
                "Keep an unresolved constraint separate from a decision to stop on value. State what would resolve it.")
    require(not ("stop" in note and "check" in note) and
            (posted or origin=="unclear" or not note.keys() & {"stop","check"}),
            "Use a check or a reason to stop for a possible technique. Keep tasks and inventions out of research.")
    role = {"task":"requirement","unclear":"hold","new":"exclusion","opposed":"exclusion","background":"exclusion"}.get(origin,"method")
    spec = c.get("evaluation",dict(role=role,reason=note["reason"]))
    require(isinstance(spec,dict) and (spec.get("role")==role or
            origin=="task" and spec.get("role") in ("input","preference","personal","delivery","exclusion") or
            posted and spec.get("role")=="effect" and not note.keys() & {"stop","check","gap"}),
            "Only a taught or demonstrated choice can advance to an effect. Keep open checks separate from designs.")
    effect = spec["role"]=="effect"
    fit = product_scope(note,review,effect)
    require(not effect or all(note[k]==spec.get(k) for k in ("outcome","harm") if k in note),
            "Keep the selected outcome and harm consistent with the design.")
    if effect and note.get("category") in CORE:
        require(rewrite_only(c),
                "A core rewrite must keep the host, settings, available inputs and execution mode fixed.")
    if effect and note.get("category")=="runtime":
        require(spec.get("scope")=="recommendation" and rewrite_only(c),
                "Assess only the optional recommendation here. A switch or activation is separate evidence.")
    require(effect or not c.keys() & {"effect","diagnostic","panel","core","borrow","operation","rendering","exposed"},
            "Answer the filtering question before attaching a study.")
    stage = ("design" if effect else "stop" if "stop" in note else "check" if "check" in note else
             "park" if posted and ("finding" in note or "gap" in note) else "weigh" if posted else origin)
    if stage=="weigh" and review.get("scope")=="named":
        stage = "draft"
    if posted and note.get("category") in EXTRA:
        stage = "separate" if review.get("scope") and {"outcome","harm"}<=note.keys() else "outside"
    elif "measure" in note:
        require(rewrite_only(c),
                "Keep the execution mode fixed in a rewrite comparison.")
        stage = "outline"
    detail = dict(origin=origin,stage=stage,pin=digest(note),finding="finding" in note,**fit)
    if "gap" in note:
        detail["gap"] = note["gap"]["kind"]
    return dict(c,evaluation=spec),detail


def structure(review, count):
    """Keep just decision-relevant links, even for a single composite with multiple parts."""
    links = review.get("relations",[])
    require(isinstance(links,list) and len(links)<=256,"Use a short list of relationships.")
    result = []
    for link in links:
        require(isinstance(link,dict) and link.keys()=={"picks","kind","reason"} and link["kind"] in RELATIONS
                and stated(link["reason"]),"Identify a relationship and explain what would change without it.")
        picks = link["picks"]
        require(isinstance(picks,list) and picks and all(type(k) is int and 1<=k<=count for k in picks)
                and len(set(picks))==len(picks),"Use real, distinct pick positions in each relationship.")
        result.append(dict(kind=link["kind"],picks=picks,reason=digest(link["reason"])))
    return result


def author_review(packet, text, review):
    """Bind a host's reading to this source. Scope, funding and task selection remain separate decisions."""
    require(isinstance(review,dict) and review.get("source")==packet["source"],
            "Review the exact source URL and text before submitting decisions.")
    scoped = "scope" in review
    if scoped:
        require(review["scope"] in ("scan","named") and "candidates" in review
                and review.keys()<={"source","scope","candidates","initial","skipped","intent","relations","requested"}
                and review.get("skipped",{})=={},
                "Use scope scan or named with the selected candidates only. Leave skipped empty.")
        require(review["scope"]!="named" or review["candidates"],"Answer each named request, even when advising against a test.")
        if "requested" in review:
            names = review["requested"]
            require(review["scope"]=="named" and isinstance(names,list) and names and all(map(stated,names)),
                    "Keep the ordered original requests, including repeated requests, in named mode.")
    else:
        require(set(review)-{"remaining","initial","sections","independent","intent","shortlist"}=={"source","candidates","skipped"},
                "Use source, candidates and skipped. Optional fields include intent, shortlist, remaining, sections, initial and independent.")
    candidates, skipped = review["candidates"], review.get("skipped",{})
    require(isinstance(candidates,list) and len(candidates)<=256 and isinstance(skipped,dict)
            and all(isinstance(v,str) and 0<len(v.strip())<=2048 for v in skipped.values()),
            "Use up to 256 isolated claims and a reason for each skipped paragraph.")
    require("intent" not in review or stated(review["intent"]),"Describe the material you actually read.")
    filtering = scoped or "intent" in review
    shortlist = review.get("shortlist",[])
    require((scoped or (stated(review["intent"]) if filtering else "shortlist" not in review))
            and isinstance(shortlist,list) and all(type(i) is int and 1<=i<=len(candidates) for i in shortlist)
            and len(set(shortlist))==len(shortlist),
            "Summarize the purpose of the source. Use distinct one-based integers for priority picks.")
    parts = packet["paragraphs"]
    sections = review.get("sections",[])
    # Every section consumes at least one distinct paragraph. Report the offending range.
    require(isinstance(sections,list),"Account for one section of related material at a time.")
    context = {}
    for section in sections:
        require(isinstance(section,list) and len(section)==3 and type(section[0])==type(section[1])==int and
                1<=section[0]<=section[1]<=len(parts) and isinstance(section[2],str) and 0<len(section[2].strip())<=2048,
                "Use a first paragraph, last paragraph and shared explanation for each section.")
        first,last,note = section
        for p in range(first,last+1):
            require(str(p) not in context,"Do not overlap sections.")
            context[str(p)] = note
    covered, normalized, readings = set(), [], []
    for index,c in enumerate(candidates,1):
        require(isinstance(c,dict) and ("filter" in c)==filtering,
                "For Filtering give the source intent and one filter for each candidate.")
        if filtering:
            c,summary = filter_choice(c,review)
            require(index not in shortlist or summary["origin"] in ("taught","shown","unclear")
                    and summary["stage"]!="outside","Only an in-scope possibility can be a research priority.")
        require(isinstance(c,dict) and set(c)<={"quote","instruction","condition","condition_origin","kind",
                "at","effect","match","evaluation","diagnostic","value","panel","source_condition","core","borrow","placement","filter",
                "operation","rendering","exposed"} and {"quote","kind","evaluation"}<=c.keys(),
                "Use an exact action quote, the actual change kind and one evaluation per claim.")
        at, spec = c.get("at",{}), c["evaluation"]
        require(isinstance(at,dict) and isinstance(spec,dict)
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
        for j,part in enumerate(c.get("filter",{}).get("parts",[]),1):
            key = f"part{j}"
            locate(key,part)
            a,b = spans[key]
            require(all(b<=x or y<=a for k,(x,y) in spans.items() if k!=key),
                    "Use distinct locations for the steps of one source action.")
        condition = c.get("condition","unspecified")
        origin = c.get("condition_origin",None if condition=="unspecified" else "Explicit")
        if origin=="Explicit":
            locate("condition",condition)
        if "source_condition" in c:
            require(origin in ("Inferred","Exploratory"), "Keep an extrapolation separate from its quoted condition.")
            locate("source_condition",c["source_condition"])
        channel = {"wording":"prompt","clarification":"prompt"}.get(c["kind"],c["kind"])
        require(channel in ("prompt","workflow","setting","command","access","other"),"Identify the real intervention.")
        require("placement" not in c or channel=="prompt" and c["placement"] in ("before","after","system")
                and "diagnostic" not in c,"Choose the actual position of the prompt addition.")
        needs_trace = channel!="prompt" or c.get("placement")=="system"
        require("operation" not in c or needs_trace and not c.keys() & {"diagnostic","effect"},
                "Keep effective runtime changes separate from prompt-only diagnostics or wording profiles.")
        if "rendering" in c:
            note = c["rendering"]
            require(channel=="prompt" and spec.get("role")=="effect" and isinstance(note,dict)
                    and note.keys()=={"preserved","excluded","risk"} and all(isinstance(v,str)
                    and 0<len(v.strip())<=2048 for v in note.values()) and c.get("instruction"),
                    "Explain the preserved public action, excluded extras and strongest risk of a changed meaning.")
        role = spec.get("role")
        timing = spec.get("timing")
        require("timing" not in spec or role=="effect" and spec.get("basis")=="hypothesis"
                and timing in ("before","after"), "Date a prediction before or after seeing results.")
        if role=="effect":
            require(spec.get("basis") in ("posted","context","hypothesis"),"Distinguish a reported result, contextual difficulty and speculation.")
            if spec["basis"]=="hypothesis":
                role = "prediction" if timing=="before" else "hypothesis"
            else:
                locate("outcome",spec.get("outcome"))
                x,y = spans["outcome"]
                require(all(b<=x or y<=a for k,(a,b) in spans.items() if k=="quote" or k.startswith("part")),
                        "Separate the action from the source's independent consequence.")
                role = "research" if spec["basis"]=="posted" else "context"
            if role in RESEARCH:
                alternatives = (spec.get("counterexample"),spec.get("imitation"))
                require(spec.get("primary") in ("correctness","quality","use") and
                        all(isinstance(s,str) and s.strip() for s in (*alternatives,spec.get("harm"),spec.get("outcome")))
                        and len({" ".join(s.casefold().split()) for s in (*alternatives,c["quote"],spec["outcome"])})==4,
                        "State a primary layer, harm, alternative success and superficially compliant failure separately.")
        require(at.keys()<=spans.keys(), "Offsets must belong to quoted evidence.")
        require("diagnostic" not in c or role in RESEARCH and channel=="prompt" and "effect" not in c,
                "Use one measurement route for a supported wording change. Keep settings and workflows separate.")
        named = role in RESEARCH or timing=="after"
        require("exposed" not in c or timing=="before" and isinstance(c["exposed"],list) and 0<len(c["exposed"])<=32
                and len(set(c["exposed"]))==len(c["exposed"]) and all(re.fullmatch("[a-f0-9]{64}",k) for k in c["exposed"]),
                "Link a fresh prospective test to the saved comparisons that suggested the hypothesis.")
        require("panel" not in c or named and not {"effect","diagnostic"} & c.keys()
                and isinstance(c["panel"],str) and re.fullmatch(r"[a-z][a-z0-9-]{1,47}",c["panel"]),
                "Name a shared work panel separately from old effects or diagnostics.")
        require("core" not in c or c["core"] is True and named and
                spec.get("scope")=="general" and not {"panel","effect","diagnostic"} & c.keys(),
                "Use the full core for a general prompt, with affected specialist groups listed separately.")
        require("borrow" not in c or "effect" in c and named and channel=="prompt" and
                isinstance(c["borrow"],str) and 0<len(c["borrow"].strip())<=2048,
                "Explain why the existing tasks can answer a new question separately from the earlier conclusion.")
        reading = dict(role=role,origin="host",claim=index,eligible=role in RESEARCH,terminal=role not in RESEARCH and role!="hold",
                       change=channel,activation_required=needs_trace,locations=list(spans.values()),spans=spans,
                       source=packet["source"],support=[digest(text[a:b]) for a,b in spans.values()],
                       judgment=digest(spec["reason"]),reason="Host reading. Check the private source review.")
        if filtering:
            reading["filter"] = summary
            if summary["stage"]!="design":
                reading["terminal"] = summary["stage"] in ("task","new","stop","opposed","background","outside")
        if origin!="Explicit" and role in RESEARCH and c.get("value",{}).get("ground") and spec.get("population"):
            reading["transfer"] = True
        if "rendering" in c:
            reading.update(rendering=digest(c["rendering"]))
        if op:=activation.design(c | dict(instruction=c.get("instruction",c["quote"])),channel):
            reading["operation"] = op
        readings.append(reading)
        normalized.append(dict(c,condition=condition,condition_origin=origin,instruction=c.get("instruction",c["quote"]),
                               kind="workflow" if channel=="access" else c["kind"],host=reading))
    details = {}
    if filtering:
        selected = dict(shortlist=[str(i) for i in shortlist],
                        picks={str(d["claim"]):dict(d["filter"],spans=[v for k,v in d["spans"].items()
                            if k=="quote" or k.startswith("part")]) for d in readings})
        if scoped:
            selected.update(scope=review["scope"],uncited_paragraphs=len(parts)-len(covered))
            if "requested" in review:
                selected["requested"] = [digest(x) for x in review["requested"]]
            if "relations" in review:
                selected["relations"] = structure(review,len(candidates))
        if "intent" in review:
            selected.update(intent=digest(review["intent"]))
        details["filtering"] = selected
    for first,last,_ in sections:
        # One omission rationale cannot silently cross the boundary of a claim.
        span = {str(p) for p in range(first,last+1)}
        require(not span & covered or not span-covered-skipped.keys(),
                f"Split section {first}–{last} at the reviewed paragraphs or give separate skipped reasons outside them.")
    skipped = {p:note for p,note in context.items() if p not in covered} | skipped
    require(scoped or covered.isdisjoint(skipped) and covered|skipped.keys()==parts.keys(),
            "Review every paragraph. Give a reason only for unassigned paragraph numbers.")
    notes = review.get("remaining",{})
    if context:
        require(isinstance(notes,dict),"Identify the reasons for individual unassigned passages.")
        residues = {str(a) for a,_ in remaining(packet,text,readings,skipped,{})}
        local = {str(a) for a,b,_ in sections if a==b}
        by_section = {start:context[p] for start,_,p in passages(text,parts)
                      if p in local and start in residues and start not in notes}
        notes = by_section | notes
    # Limit coverage accounting only. All selected designs still face the same checks below.
    unassigned = [] if scoped else remaining(packet,text,readings,skipped,notes)
    omissions = {} if scoped else {k:digest(" ".join((skipped[p] if p in skipped else notes[k]).split()))
                 for k,_,p in passages(text,parts) if p in skipped or k in notes}
    if unassigned:
        # A complete seal still needs every omission. During drafting, hold only the
        # claims whose action, condition or asserted consequence shares that paragraph.
        gaps = {a for a,_ in unassigned}
        counts = {}
        for start,_,p in passages(text,parts):
            if int(start) in gaps:
                counts[p] = counts.get(p,0)+1
        for reading in readings:
            n = sum(counts[p] for p in counts if any(a<parts[p][1] and b>parts[p][0] for a,b in reading["spans"].values()))
            if n:
                reading["open_passages"] = n
    for c in normalized:
        if c["host"]["eligible"] and (issues:=design_issues(c,text,c["evaluation"])):
            c["host"]["issues"] = issues
    return normalized,dict(source=packet["source"],decisions=readings,assigned=len(covered),skipped=len(skipped),**details,
                            unassigned=unassigned, explained=len(notes), omissions=omissions,
                            **({"sections":len(sections),"covered_by_section":len(by_section)} if context else {}),
                           review=digest(review),meaning=("Selected passages only. No conclusion about unexamined material."
                               if scoped else "Host judgments. Program checked the text and declared contrasts only."))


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
        # A second consequence can be a new question about an existing action.
        # Do not turn a declarative benefit into an extra worker instruction.
        action = candidate["instruction"].strip()
        claim = re.match(r"(?i)^((?:[\w'-]+\s+){1,8})(?:makes|saves|increases|decreases|reduces|improves|"
                         r"prevents|eliminates|cuts|leads to|results in)\b",action)
        if (re.match(EXPLANATION,action,re.I) and not re.search(r"[,，]",action)
                or claim and not re.search(r"(?i)\b(?:whether|if|that|which|what|where|how|when|why)\b",claim[1])
                or re.match(r"^(?:这样|这(?:一)?做法|此举|该方法)(?:还|往往|通常)?(?:会|可|能|有助于|使|让)",action)):
            issues.append("quote the action as the intervention and keep its consequence in the outcome")
    measure = spec.get("measure")
    if spec["primary"]=="correctness" and spec.get("direction")=="less" and "minimum_wins" in spec:
        issues.append("count additional correct results in the positive direction")
    def proxy(field):
        # A mention inside a consequence cannot tell us whether the grader rewards form.
        # Keep actual counts and direct compliance questions on hold even after a preamble.
        value = spec.get(field,"")
        # Determine what is being counted, independently of the name of the
        # requested artifact. A separate correctness predicate changes the question.
        production = (r"(?:(?:attach(?:es)?|suppl(?:y|ies))|(?:show|mark|display|print|contain|quote|list|provide|"
                      r"include|mention|append|cite|emit|flag|label|name|give|record)s?)\b")
        passive = (r"(?:appears?|(?:is|are|was|were)\s+(?:present|shown|listed|attached|given|supplied|printed|"
                   r"provided|displayed|cited|included|mentioned|recorded|visible))\b")
        # Presence ratios sometimes put the counted noun after the verb or use a relative clause.
        for phrase in re.split(r"[;:.!?；。！？：\n]",value.casefold()):
            if (re.search(r"(?:包含|含有|附有|列出|展示|显示|出现|给出|提供|标注|写有|带有).{1,36}(?:占比|比例|比率|百分比)",phrase)
                    and not re.search(r"正确|准确|有效|错误|误导|一致|相关|可验证|完整|遗漏|缺失",
                                      re.sub(r"(?:格式|样式|排版)(?:是|无误|正确|准确)+","",phrase))):
                return True
            if (re.search(r"\b(?:anteil|anzahl|prozentsatz)\b.{1,90}\b(?:mit|enthalten|enthält|zeigen|"
                          r"aufgeführt|angegeben|angezeigt|genannt|dargestellt|vorhanden)\b",phrase)
                    and not re.search(r"\b(?:korrekt|richtig|falsch|fehler|gültig|genau|vollständig)\w*",phrase)):
                return True
            if (re.search(r"\b(?:propor\w+|pourcentage|porcentaje|fraction|taux|tasa)\s+(?:de|des|d['’]).{1,100}"
                          r"\b(?:affich\w*|montr\w*|muestr\w*|inclu\w*|indiqu\w*|contien\w*|mentionn\w*|aparec\w*)\b",phrase)
                    and not re.search(r"\b(?:correct\w*|exact\w*|err\w*|juste\w*|v[ée]rifi\w*|incorrec\w*|fau\w*)\b",phrase)):
                return True
        for clause in re.split(r"[,;:.!?，；。！？：\n]",value.casefold()):
            counted = (r"(?:\b(?:share|fraction|percentage|proportion|count|number) of\s+|\A\s*)"
                       r"(?:[\w-]+\s+){0,2}[\w-]+s\s+")
            if (re.search(r"\bhow many\b(?:[\s-]+\w+){1,6}\s+"+production,clause)
                    or re.search(r"\b(?:whether|each|every|all)\s+(?:[\w-]+\s+){1,5}"+production,clause)
                    or re.search(counted+r"(?:that|which)\s+(?:(?:also|correctly|accurately)\s+)?"+production,clause)
                    or re.search(counted+r"(?:where|in which)\s+(?:[\w-]+\s+){1,7}"+passive,clause)):
                if not re.search(r"\b(?:correct|accurate|wrong|incorrect(?:ly)?|errors?|valid|verified against|"
                                 r"matches?|misleading|false|sufficient|relevant|supported|unsupported)\b",clause):
                    return True
        for match in MARKS["proxy"].finditer(value):
            # A question may govern a verb outside the matched span. Keep that
            # context local so a different clause about correctness stays distinct.
            lead = re.split(r"[,;:.!?，；。！？：\n]",value[:match.start()])[-1]
            if not norm(value[:match.start()]) or re.search(
                    r"(?i)\b(?:number|count|frequency|length|proportion|percentage|amount|presence|whether|"
                    r"compliance|adherence|how often|fraction)\b|数量|条数|次数|份数|是否|有没有|有无|遵从",match[0]) or re.search(
                    r"(?i)\b(?:whether|if|did|does|do|was|were|are|is|how often)\s+(?:[\w-]+\s+){0,5}$|"
                    r"(?:是否|有没有|有无)[^，；。！？]{0,12}$",lead):
                return True
            flags = candidate["host"].setdefault("inspect_measure",[])
            if field not in flags:
                flags.append(field)
        return False
    if measure and (norm(measure) in {"",norm(candidate["quote"]),norm(candidate["instruction"])}
                    or proxy("measure")):
        issues.append("action or format used as outcome")
    if proxy("outcome") or norm(spec["outcome"]) in {"",norm(candidate["quote"])}:
        issues.append("no distinct outcome")
    # Check the consequence in context. Quoting only 'saves time' inside 'never saves time'
    # must not be enough to justify a comparison. Keep it reviewable, without assigning work.
    if "outcome" in candidate["host"]["spans"]:
        left,right = candidate["host"]["spans"]["outcome"]
        start = max([m.end() for m in BREAK.finditer(text,0,left)] + [0])
        if marked("denial",text[start:right]):
            issues.append("check negated consequence")
    if candidate.get("filter",{}).get("parts") and candidate["host"]["change"]=="prompt" and not candidate.get("rendering"):
        issues.append("explain how the combined prompt preserves each published step")
    if (candidate["host"]["role"]=="prediction" or candidate.keys() & {"panel","core","borrow"}
            or candidate["host"].get("transfer") or "filter" in candidate and candidate["host"]["change"]=="prompt"):
        if candidate["instruction"].strip()!=candidate["quote"].strip() and not candidate.get("rendering"):
            issues.append("isolate the posted action verbatim")
        if candidate.get("condition_origin") in ("Inferred","Exploratory") and not candidate.get("source_condition"):
            issues.append("quote the source condition or leave it unspecified and define the study population")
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
