"""Find the cheapest observation that could change practice. Keep conjectures out of the evidence."""
import json
import re
from collections import Counter
from urllib.parse import urlsplit

from . import admission, log, outcome_panel, quality, work_records
from .evaluation import USE_UNITS, magnitude
from .errors import require
from .paired_session import digest

VALUE = {"frequency":("rare","recurring","unknown"), "stakes":("small","material","severe","unknown"),
         "opportunity":("observed","plausible","saturated","unknown")}
RECOMMENDATIONS = {"recommend":"推荐使用", "conditional":"特定情况下使用", "skip":"不推荐"}
BEFORE = ("What decision could this work change? Inspect ordinary behavior in the actual environment. "
          "Consider a credible alternative explanation. Even if both deliveries pass, what observation "
          "would tell them apart? Repair a concrete gap now or narrow the claim. Record your expectation "
          "in the private decision before freezing the comparison.")
GAPS = ("answered","rescore","controls","different outcome","different population","confounded","uncertain")
WHY = {
    "outside":"The proposed change adds an obligation or requires additional work outside a single rewrite.",
    "separate":"Compare the source method with ordinary work on its own merits, including the extra cost. "
               "Keep the added obligation or workflow out of a routine rewrite.",
    "outline":"A comparison has been proposed. Its benefit, cost and suitability for Brief remain untested.",
    "opposed":"The source cautions against this action. Do not present the example as a recommendation.",
    "background":"Context only. No separate model action to investigate.",
    "task":"This describes what the recipient needs. Keep it in ordinary work as well.",
    "new":"The proposed operation came from the reader. Do not attribute it to this source.",
    "unclear":"The source does not yet establish the operation or its scope. Preserve that uncertainty.",
    "verify source":"Check what the author actually does in context before assessing a possible benefit.",
    "verify change":"Check the actual execution change. Separate advice about settings or tools from using them.",
    "weigh":"A source action is identifiable. Find a consequential difference from ordinary work or stop.",
    "draft":"Draft the requested comparison against ordinary work. Name the decision, primary outcome, harm and cost. "
            "Use evaluation.role effect for the design. No ranking or extra search required to propose it.",
    "check":"Inspect the named evidence first. Record what it can rule out before designing a study.",
    "resolve":"Compare the observation to the original reversal condition. Do not repeat this lookup. "
              "Decide now, retain an explicit gap or name a different check that could change the decision.",
    "park":"Keep the unresolved question and its limits. A constraint says nothing about the benefit.",
    "stop":"The host would not spend more on this question. This is a value judgment, not an effectiveness result.",
    "requirement":"Preserve this constraint on both sides. Compliance alone is not a gain.",
    "preference":"Honor this preference. No independent benefit has been established as the question.",
    "delivery":"Count this as additional work. Its presence does not measure its effect.",
    "method":"The method alone gives no independent outcome. Look for a stated problem or benefit.",
    "input":"Keep the same input available to both arms.",
    "personal":"This decision belongs to the person, outside a reusable model comparison.",
    "exclusion":"Keep the stated exclusion.",
    "hold":"Preserve the reason for holding this question. Reopen only if the relevant constraint changes.",
    "hypothesis":"Record the prediction separately. Predeclare it on fresh material before any comparison.",
    "after":"Unexpected outcome. Retain the original endpoint and use fresh independent work for this prediction.",
    "scout":"A separate outcome is identifiable. Establish what decision a result could change.",
    "same choice":"The same action follows either result. There is no decision to fund.",
    "low priority":"Even the favorable stated scenario would not justify the additional work. Revisit the assumptions first.",
    "check signal":"Always applying the advice would lose. Check the trigger on independent work before considering a targeted policy.",
    "reuse":"Reuse the named historical measurement within its original scope. No transfer to a new model, population or adoption.",
    "rescore":"Check retained outputs against the new measure before buying more generations.",
    "ceiling":"Little room on the named outcome in this population. Document a real gap before extending it.",
    "investigate":"Investigate on the linked work only. Applicability, prevalence and improvement remain unverified.",
    "unanchored":"Find a documented task or loss and a reason the intervention could change it. Assumed demand cannot fund work.",
    "check opportunity":"Establish a plausible failure or avoidable burden in the intended population first.",
    "check stakes":"Estimate the affected use or stakes before budgeting.",
}
METHOD = {
    "correctness":"Count correct, in-scope deliveries with independent hidden checks. Count harmless alternatives.",
    "quality":"Keep hard requirements fixed. Compare correct products blindly in swapped order or by a calibrated external measure.",
    "use":"Observe the downstream task through correct acceptance. Include waiting, verification, repairs and failures. Keep simulations separate.",
}
CHANGE = {
    "prompt":"Vary just the isolated wording. Keep tools, information, natural verification and opportunities to ask equal.",
    "setting":"Pin and verify the actual setting in each arm. Compare cost per correct delivery, with spending units kept separate.",
    "command":"Verify actual host activation and compare against the same opportunity without forced activation.",
    "access":"Separate availability from prompting. Compare ordinary access, an equivalent information source and the added tool.",
    "workflow":"Isolate the process change or compare the published workflow as a whole. Hold the task and budget fixed and record failed handoffs.",
    "other":"Specify the physical intervention and the matching control before assigning work.",
}


def value_facts(c):
    data = c.get("value",{})
    require(isinstance(data,dict) and data.keys()<={*VALUE,"if_yes","if_no","reason","history","ground","sensitivity"}
            and all(data.get(k,"unknown") in v for k,v in VALUE.items()), "Check decision value, stakes and headroom.")
    links = data.get("history",{})
    require(isinstance(links,dict) and len(links)<=32, "Review each historical comparison separately.")
    def stated(s):
        return isinstance(s,str) and 0<len(s.strip())<=2048
    require(all(stated(data[k]) for k in ("if_yes","if_no","reason") if k in data)
            and (not data.keys()-{"history"} or "reason" in data), "Explain the value assumptions.")
    if "ground" in data:
        ground = data["ground"]
        require(isinstance(ground,dict) and ground.keys()=={"work","link","against"}
                and (stated(ground["work"]) or isinstance(ground["work"],dict))
                and all(stated(ground[k]) for k in ("link","against")) and ground["link"].strip()!=ground["against"].strip(),
                "Link an existing work example to the outcome and explain the strongest contrary mechanism.")
    for ref,note in links.items():
        require(isinstance(note,dict) and set(note)-{"goal"}=={"fit","gap","reason"}
                and note["fit"] in ("same","component","analogy") and note["gap"] in GAPS and stated(note["reason"])
                and ("goal" not in note or stated(note["goal"]))
                and (note["gap"]!="answered" or note["fit"]=="same"), "Identify the scope and limit of each historical result.")
    return data,links


def source_key(url):
    """Compare public locations only. Keep the original URL for evidence and revision pins."""
    if not isinstance(url, str):
        return None
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme in ("http","https") and parts.hostname and parts.username is None:
        return parts._replace(netloc=parts.netloc.lower(),path=parts.path.rstrip("/"),fragment="").geturl()


def source_entries(ledger, origin):
    return {k:r for k,r in ledger["updates"]["entries"].items() if origin and source_key(r["source"])==origin}


def source_history(ledger, origin):
    """A display index after reading. No additions to measured history or eligible picks."""
    return dict(date=ledger["updates"]["date"],
                entries={k:{f:r[f] for f in ("source","topic","stage")} for k,r in source_entries(ledger,origin).items()},
                scope="Same-source leads only. Use briefbench test --lookup -- ID to check the operation, evidence "
                      "and later local records. A match cannot close a question or authorize a run.")


def bind_work(c, original, load):
    """Locate work independently of a technique, its popularity or the existence of a grader."""
    data,_ = value_facts(c)
    work = data.get("ground",{}).get("work")
    if not isinstance(work,dict):
        return
    require(work.keys()-{"loss"}=={"source","task"} and isinstance(work["source"],str),
            "Reference a concrete task in the original or in a saved independent source.")
    same = work["source"]=="original"
    doc = original if same else load(work["source"])
    require(same or doc.get("review") and source_key(doc["url"])!=source_key(original["url"])
            and doc["text"].strip()!=original["text"].strip(),
            "A copy of the same original does not provide independent work.")
    spans = {}
    for key in ("task","loss"):
        if key not in work:
            continue
        phrase = work[key]
        require(isinstance(phrase,str) and 0<len(phrase.strip())<=2048 and doc["text"].count(phrase)==1,
                "Locate each task or reported loss once in its work source.")
        i = doc["text"].index(phrase)
        spans[key] = [i,i+len(phrase)]
    if same:
        require("loss" not in work and all(spans["task"][1]<=a or b<=spans["task"][0]
                for k,(a,b) in c["host"]["spans"].items() if k in ("quote","outcome") or k.startswith("part")),
                "A promotional claim or action cannot double as a work example. Treat frequency as unknown.")
    elif "loss" in work:
        a,b = sorted(spans.values())
        require(a[1]<=b[0], "Separate the task and reported loss.")
    c["host"]["work_example"] = dict(source=digest([doc["url"],doc["text"]]),spans=spans,
            evidence="Source example only" if same else "Separate report, verify provenance and independence",
            loss_reported="loss" in work,control=None,misses=None,limit="Does not establish demand or incidence.")


def work_examples(ledger):
    """Evidence from work on *other* techniques. No incidence rate or transfer follows."""
    result = {}
    for key,r in ledger["comparisons"].items():
        if not r.get("counts"):
            continue
        sample = r["counts"].get("control_pass")
        result[key] = dict(task=r["task_scope"],metric=r["primary_metric"],date=r.get("run_date"),
                           control=sample,misses=sample[1]-sample[0] if sample else None,
                           limit=r.get("probe_limit"),pool=r.get("control_pool_id"),
                           evidence="Historical sample only",treatment=r.get("treatment_ran"))
    return result


def evidence_leads(ledger, candidates, *, scoped=False):
    """Surface actual public findings, including contrary and control-only results, after sealing.

    Search the work and the suspected failure separately. A match cannot change a decision,
    the plan lock, the observed loss count or the authority to run.
    """
    def terms(text):
        return set(re.findall(r"[^\W_]{3,}",re.sub(r"[\u3400-\u9fff]"," ",text.casefold()))) | set(
            re.findall(r"(?=([\u3400-\u9fff]{2}))",text))
    updates = ledger["updates"]["entries"]
    index = {k:terms(" ".join(row["topic"]+row["note"])) for k,row in updates.items()}
    common = {w:sum(w in words for words in index.values()) for w in set().union(*index.values())}
    result, alternatives = {}, []
    for i,c in enumerate(candidates,1):
        f = c["filter"]
        if f["origin"] not in ("taught","shown") or (f.get("category") in admission.EXTRA
                and c.get("host",{}).get("filter",{}).get("stage")!="separate"):
            continue
        deferred = "stop" in f or "gap" in f and "check" not in f
        if deferred and (scoped or "finding" in f):
            continue
        queries = [terms(" ".join([c["instruction"],*f.get("parts",[])])),
                   terms(" ".join([f["fixed"],f.get("check",{}).get("seek",""),
                                   f.get("gap",{}).get("resume",""),c["evaluation"].get("outcome",f.get("outcome",""))]))]
        ranked = []
        for k,words in index.items():
            scores = [sum(1/common[w] for w in sorted(q & words) if common[w]*2<=len(index)) for q in queries]
            if any(scores):
                ranked.append((-max(scores),-sum(scores),k))
        if deferred:
            if ranked:
                alternatives.append((*min(ranked),str(i)))
            continue
        result[str(i)] = {k:{field:updates[k][field] for field in ("stage","topic","note","source")}
                          for _,_,k in sorted(ranked)[:3]}
    # A bounded countercheck of discarded methods, separate from the host's active priorities.
    # A record gets one slot even if many passages mention the same topic.
    reconsider,seen = {},set()
    for _,_,k,pick in sorted(alternatives):
        if k not in seen:
            reconsider[pick] = {k:{field:updates[k][field] for field in ("stage","topic","note","source")}}
            seen.add(k)
            if len(seen)==3:
                break
    return dict(picks=result,reconsider=reconsider,
                basis="Only leads. Check the work, action, ordinary alternative, outcome and whether a comparison ran. "
                      "A related record may suggest a cheaper check. It cannot settle a different question. "
                      + ("" if scoped else "Compare the strongest overlooked loss with the shortlist once, even with no hits."))


def sensitivity(spec, scenario):
    """Hypothetical adoption economics only. Never turn task counts into user frequencies."""
    if scenario is None:
        return None
    require(isinstance(scenario,dict) and scenario.keys()-{"screen"}=={"unit","benefit","penalty","overhead","low","high"}
            and scenario["unit"] in USE_UNITS and spec.get("primary")=="use" and spec.get("direction")=="less"
            and spec.get("scale")==scenario["unit"]
            and all(magnitude(x) and x<=10**12 for k,x in scenario.items() if k not in ("unit","screen"))
            and scenario["low"]<=scenario["high"]<=1 and scenario["benefit"]>0,
            "Use one cost unit and a hypothetical applicability interval from zero to one.")
    b,p,c = (scenario[k] for k in ("benefit","penalty","overhead"))
    lo,hi = (scenario[k]*(b+p)-p-c for k in ("low","high"))
    result = dict(unit=scenario["unit"],net=[lo,hi],break_even=(p+c)/(b+p),
                choice="no gain" if hi<=0 else "conditional" if lo<=0 else "positive throughout",
                basis="Assumptions at equal quality. Actual share and savings unknown.")
    if "screen" in scenario:
        screen = scenario["screen"]
        require(isinstance(screen,dict) and screen.keys()=={"hit","false_alarm","inspection"}
                and all(magnitude(x) and x<=10**12 for x in screen.values())
                and max(screen["hit"],screen["false_alarm"])<=1 and outcome_panel.text(spec.get("signal")),
                "For a hypothetical pre-task signal give hit and false alarm rates and inspection cost per incoming task.")
        hit,false,inspection = (screen[k] for k in ("hit","false_alarm","inspection"))
        # All three policies are compared to doing nothing extra, on every incoming
        # task. Missed opportunities and false triggers stay in the denominator.
        cases = []
        for share,always in zip((scenario["low"],scenario["high"]),(lo,hi)):
            used = share*hit+(1-share)*false
            net = share*hit*b-(1-share)*false*p-used*c-inspection
            choices = {"ordinary":0,"always":always,"targeted":net}
            cases.append(dict(share=share,missed=share*(1-hit),misfire=(1-share)*false,
                              net=choices,best=[k for k,v in choices.items() if v==max(choices.values())]))
        result["screen"] = dict(bounds=cases,signal=digest(spec["signal"]),
            basis="Hypothetical only. Check the signal before observing the answer, including misses, false alarms and inspection time.")
    return result


def records(ledger, bank, url, c, links, catalog, leads=()):
    """Keep old and later stages side by side. Shared comparisons are not independent replications."""
    original = {e["id"]:e for a in ledger["articles"] for e in a["entries"]}
    updates = ledger["updates"]["entries"]
    quoted = " ".join(c["quote"].casefold().split())
    origin = source_key(url)
    anchors = {k:effect for k,u,q,effect in bank["sources"] if origin and source_key(u)==origin and q in quoted}
    found = set(anchors)
    if c.get("match"):
        found.add(c["match"])
    out = {}
    for ref in sorted(found|links.keys()):
        update, prior = updates.get(ref), original.get(ref)
        link = links.get(ref,{})
        if not (update or prior):
            require(ref in leads and ref not in found and "goal" not in link and link.get("fit")!="same" and
                    link.get("gap") in ("different outcome","different population","confounded","uncertain"),
                    "Use a registered evidence ID. A returned card can explain a mismatch but cannot establish a result.")
            out[ref] = dict(fit=link["fit"],gap=link["gap"],anchor=False,stage="search lead only",
                            finding="No measurement credited for this lead.")
            continue
        r = out[ref] = dict(fit=link.get("fit","unreviewed"),gap=link.get("gap","unchecked"),anchor=ref in found)
        if update:
            r.update(stage=update["stage"],latest=update["note"],topic=update["topic"],source=update["source"],
                     date=ledger["updates"]["date"],group=update.get("run"))
            scope = quality.published(catalog,ledger["updates"],ref)
            r.update(observations=scope["goals"],usage=scope["historical_usage"],coverage=scope["scope"],
                     comparison_lines=scope["comparison_lines"])
        if prior:
            comparison = ledger["comparisons"][prior["comparison_id"]]
            r.update(comparison=prior["comparison_id"],scope=prior["condition"],finding=prior["finding"],
                     **{k:comparison.get(k) for k in ("treatment_ran","task_scope","counts","grader","primary_metric",
                                                       "activation_verified","usage_id","run_date")})
        goal = link.get("goal")
        if goal:
            require(goal in r.get("observations",{}),"Use a named historical endpoint or describe the mismatch.")
            r["goal"] = goal
        if r["gap"]=="answered":
            # Two distinct interventions often share one article and even the same outcome.
            # Only a registered action and its original measured population can close the question.
            effect = anchors.get(ref)
            profile = bank["profiles"].get(bank["active"].get(effect),{})
            require(r.get("stage")=="comparison" and r["observations"].get(goal,{}).get("state")=="reuse"
                    and source_key(update["source"])==origin
                    and goal in ("repair","task-pass","file-check","content") and c["evaluation"].get("primary")=="correctness"
                    and c["host"]["eligible"] and not c["host"].get("issues") and not c["host"]["activation_required"]
                    and c.get("condition_origin")=="Explicit" and effect and c.get("effect",effect)==effect
                    and c["kind"]==profile.get("kind") and c["instruction"].strip()==profile.get("instruction")
                    and r["coverage"] and c["evaluation"].get("population")==r["coverage"],
                    "This source, action, population or endpoint cannot settle the effect. "
                    "Check the published scope and original instruction or retain the history as partial evidence.")
    return out


def decide(c, evidence, data, scenario):
    role = c["host"]["role"]
    if choice:=c["host"].get("filter"):
        stage = choice["stage"]
        if stage=="check" and c["host"].get("check_reported"):
            return "review","resolve"
        if stage=="check" and choice["origin"]=="unclear":
            return "review","verify source"
        if stage in ("weigh","draft") and choice.get("category") and not admission.rewrite_only(c):
            return "review","verify change"
        if stage in ("check","weigh","draft"):
            return "review",stage
        if stage=="stop":
            return "deprioritize",stage
        if stage in ("park","separate","outline"):
            return "hold",stage
        if stage!="design":
            return ("hold" if stage=="unclear" else "leave out"),stage
    if c["evaluation"].get("timing")=="after":
        return "hold","after"
    followup = role=="hypothesis" and any(v.get("treatment_ran") and v["fit"] in ("same","component")
                                          for v in evidence.values())
    if not c["host"]["eligible"] and not followup:
        return "leave out" if role!="hold" else "hold", role
    here = [v["gap"] for v in evidence.values() if v["fit"]=="same"]
    if "answered" in here:
        return ("review","check opportunity") if len(set(here))>1 else ("reuse","reuse")
    yes,no = (re.sub(r"[\W_]+","",data.get(k,"").casefold()) for k in ("if_yes","if_no"))
    if yes and yes==no:
        return "leave out","same choice"
    if not (yes and no):
        return "review","scout"
    if "rescore" in here:
        return "reuse first","rescore"
    if scenario and scenario["choice"]=="no gain":
        if any(bound["net"]["targeted"]>0 for bound in scenario.get("screen",{}).get("bounds",[])):
            if c["evaluation"].get("scope") not in ("recommendation","brief"):
                return "review","check signal"
        else:
            return "deprioritize","low priority"
    if not data.get("ground"):
        return "review","unanchored"
    if data.get("opportunity") not in ("plausible","observed"):
        return "review","check opportunity"
    return "investigate","investigate"


def assess(ledger, bank, url, c, catalog, leads=()):
    data,links = value_facts(c)
    evidence = records(ledger,bank,url,c,links,catalog,leads)
    spec,reading = c["evaluation"],c["host"]
    ground = data.get("ground",{})
    ref = ground.get("work")
    if isinstance(ref,dict):
        witness = reading.get("work_example")
        ref = "original example" if ref["source"]=="original" else "other source"
    else:
        witness = work_examples(ledger).get(ref)
    require(not ref or witness, "Use a recorded work ID. A new population is a hypothesis, not a demand observation.")
    scenario = sensitivity(spec,data.get("sensitivity"))
    verdict,reason = decide(c,evidence,data,scenario)
    loss = bool(witness and (witness.get("loss_reported") or witness.get("misses")))
    basis = ("historical misses, verify comparability" if loss and witness.get("control") else
             "separately reported loss" if loss else "work example, no demonstrated headroom" if witness else "no linked work")
    if verdict=="investigate" and data.get("opportunity")=="observed" and not loss:
        verdict,reason = "review","check opportunity"
    review = [k for k,r in evidence.items() if r["gap"]=="unchecked"]
    followup = reading["role"]=="hypothesis" and reason not in ("hypothesis","after")
    if followup:
        require(spec.get("primary") in METHOD and all(spec.get(k) for k in ("outcome","imitation","counterexample","harm")),
                "Separate a historical follow-up from the posted action and specify what would refute it.")
    same_source = sorted(source_entries(ledger,source_key(url)).keys()-evidence.keys())
    return dict(value=verdict,why=WHY[reason],rule=reason,source=reading["role"],change=reading["change"],
                same_source_leads=same_source,followup=followup,observed_frequency=None,
                opportunity_basis=basis,loss_lead=loss,
                ground=dict(work=ref,**witness) if witness else None,sensitivity=scenario,
                attribution=spec.get("basis"),condition_origin=c.get("condition_origin"),
                new_population=c.get("condition_origin")!="Explicit",
                objective=digest([spec["primary"],spec["measure"]]) if spec.get("primary") and spec.get("measure") else None,
                question=question_id(c,c["quote"]),
                assumptions={k:data.get(k,"unknown") for k in VALUE},history=evidence,review_history=review,
                comparisons=sorted({v["comparison"] for v in evidence.values() if v.get("comparison")}),
                usage_groups=sorted({v[k] for v in evidence.values() for k in ("group","usage_id") if v.get(k)}),
                control_reuse="Check the original task, worker, settings, check and ledger before crediting any controls.",
                proposal=([CHANGE[reading["change"]],METHOD[spec["primary"]]] if reading["eligible"] or followup else []),
                basis=digest(data),status="no new experiment",effect="unmeasured",approved=False)


def constraints(row, fit):
    """A useful question can still lack an experiment. All blockers remain visible together."""
    reading,decision = row["admission"],row["research"]
    if decision["value"] in ("leave out","deprioritize"):
        return [decision["why"]]
    if decision["followup"]:
        decision["status"] = "separate historical follow-up"
        return ["historical lead only, predeclare a fresh prediction before selecting work"]
    if reading.get("filter",{}).get("stage") in ("check","weigh","draft","unclear","park","outline","separate"):
        return [decision["why"]]
    if not reading["eligible"]:
        return ["no supported effect"]
    gaps = list(reading.get("issues",()))
    if decision["value"]!="investigate":
        gaps.append("review value" if decision["value"]=="review" else decision["value"])
    if decision["review_history"]:
        gaps.append("compare historical scope")
    if row.get("missing"):
        gaps.append("finish comparison")
    if reading.get("activation_required") and not row.get("operation"):
        gaps.append("verify activation separately")
    if row.get("decision","").startswith("duplicate"):
        gaps.append(row["decision"])
    if not row.get("diagnostic"):
        if fit.get("hold"):
            gaps.append(fit["hold"])
        elif not fit.get("scope"):
            gaps.append("no matched panel")
        if row["primary"]=="correctness" and not row.get("minimum_wins"):
            gaps.append("declare minimum additional successes")
        if row["primary"]=="use" and (not row.get("minimum_delta") or row.get("scale") not in USE_UNITS):
            gaps.append("declare minimum use difference")
        if row["primary"]!="correctness" and not row.get("minimum_gains"):
            gaps.append("declare minimum number of improved targets")
    if row.get("gap"):
        gaps.append(row["gap"])
    return list(dict.fromkeys(gaps))


def explain(c, row, text=""):
    """Only an explicit private request may include plaintext excerpts and host reasoning."""
    spec = c["evaluation"]
    # Show surrounding text before interpreting a match, including the lead-in to a list.
    windows = []
    for key,(start,end) in c["host"]["spans"].items():
        if key in ("quote","condition","source_condition") or key.startswith("part"):
            left,right = max(start-320,0),min(end+320,len(text))
            windows.append((left,right))
    merged = []
    for left,right in sorted(windows):
        if merged and left<=merged[-1][1]:
            merged[-1] = (merged[-1][0],max(right,merged[-1][1]))
        else:
            merged.append((left,right))
    return dict(quote=c["quote"],source_context=[text[a:b] for a,b in merged],
                condition=c["condition"],source_condition=c.get("source_condition"),
                placement=c.get("placement"),rendering=c.get("rendering"),operation=c.get("operation"),
                instruction=c["instruction"],**({"filter":c["filter"]} if "filter" in c else {}),
                host_reason=spec["reason"],design={k:v for k,v in spec.items() if k not in ("role","reason")},
                value_basis=c.get("value",{}),assessment=row["research"])


def seal(home,doc,review):
    """Keep the raw decisions and omissions out of the searchable history and the worker packets."""
    gaps = doc["review"]["unassigned"]
    require(not gaps, f"Unassigned passages ({len(gaps)}). Add claims or reasons in remaining at starts "
            +", ".join(str(a) for a,_ in gaps[:16])+".")
    require(not review.keys() & {"initial","independent"}
            and all(not c.keys() & {"effect","match","core","panel","diagnostic","borrow","exposed"}
                    and not c.get("value",{}).get("history") for c in doc["candidates"]),
            "Seal one complete independent reading before adding history, task routes or earlier findings.")
    seen = {}
    for n,c in enumerate(doc["candidates"],1):
        key = digest([c["host"]["spans"],c["kind"],c["instruction"],c["condition"],c.get("placement"),
                      {k:v for k,v in c["evaluation"].items() if k!="reason"},choice_basis(c)])
        first = seen.setdefault(key,n)
        require(first==n,f"Duplicate reading of claims {first} and {n}. Keep distinct outcomes separate.")
    record = dict(document=doc,submitted=review)
    work_records.safe(record)
    pin = digest(record)
    require(log.keep(home/f"reading-{pin}.json",json.dumps(record,sort_keys=True).encode(),True),
            "Keep the initial reading in a private location outside Git.")
    return dict(sealed=pin,source=doc["review"]["source"],decisions=len(doc["candidates"]),
                skipped=doc["review"]["skipped"],approved=False,model_calls=0,
                next="Preserve this reading. Use the pin as initial for follow-up or independent for a separate reviewer. "
                     "No prior decisions returned. A content fingerprint alone establishes neither timing nor independence.")


def omissions(prior,doc):
    """Compare effective explanations by source location without exposing either reader's notes."""
    if "omissions" not in prior["review"]:
        return dict(omissions_unavailable=True)
    old,new = (d["review"]["omissions"] for d in (prior,doc))
    changed = {k:sorted(int(i) for i in ids) for k,ids in (
        ("earlier_only",old.keys()-new.keys()),("current_only",new.keys()-old.keys()),
        ("reason_changed",{i for i in old.keys() & new.keys() if old[i]!=new[i]})) if ids}
    return dict(omissions=changed) if changed else {}


def compare_readings(prior,doc):
    """A location is an opportunity for review, not a vote or a matching label."""
    require(prior["review"]["source"]==doc["review"]["source"] and (prior["text"],prior["url"])==(doc["text"],doc["url"]),
            "Compare independent readings of the same complete original.")
    def topics(c):
        return (c["host"]["role"],c["host"]["change"],c["condition"],c["instruction"],
                c["evaluation"].get("primary"),c["evaluation"].get("outcome"),choice_basis(c))
    current = list(enumerate(doc["candidates"],1))
    earlier = list(enumerate(prior["candidates"],1))
    other_only, diverged, shared = [],[],set()
    for index,a in earlier:
        start,end = a["host"]["spans"]["quote"]
        related = {j:b for j,b in current if b["host"]["spans"]["quote"][0]<end
                   and start<b["host"]["spans"]["quote"][1]}
        shared.update(related)
        if not related:
            other_only.append(dict(other=index,span=[start,end],proposed=a["host"]["eligible"]))
        elif not any(topics(a)==topics(b) for b in related.values()):
            diverged.append(dict(other=index,current=sorted(related),span=[start,end]))
    return dict(other_only=other_only,current_only=[j for j,_ in current if j not in shared],diverged=diverged,
                **omissions(prior,doc),
                basis="Inspect each difference on the original and the work. Overlap, wording and agreement cannot establish truth.")


INTERVENTION = ("kind","condition","source_condition","instruction","placement","operation")
QUESTION = ("population","signal","ordinary","scope","affected","primary","outcome","measure","unit","until","direction",
            "scale","minimum","minimum_delta","minimum_wins","minimum_gains","harm","stop","use_guard","resources",
            "observer","readers_per_answer","direct_use","caps","timing","basis")


def choice_basis(c):
    """A change in the published steps or the comparison matters even at the same anchor."""
    if "filter" in c:
        steps = {k:v for k,v in c["host"]["spans"].items() if k.startswith("part")}
        fields = {k:c["filter"].get(k) for k in ("origin","parts","fixed","ordinary")}
        fields.update({k:c["filter"][k] for k in ("category","requires","outcome","harm","measure","slots") if k in c["filter"]})
        return dict(fields,steps=steps)


def question_id(c,anchor):
    basis = [anchor,{k:c.get(k) for k in INTERVENTION},{k:c["evaluation"].get(k) for k in QUESTION}]
    if "filter" in c:
        basis.append(choice_basis(c))
    return digest(basis)


def revisit(first, current):
    """Match actions by exact source location, never by the sentence explaining a benefit."""
    require(first.get("review") and first["review"]["source"]==current["review"]["source"]
            and (first["url"],first["text"])==(current["url"],current["text"]),
            "Reconcile against an earlier saved reading of the same complete original.")
    def readings(doc):
        counts,result = {},{}
        for n,c in enumerate(doc["candidates"],1):
            key = question_id(c,c["host"]["spans"]["quote"])
            counts[key] = counts.get(key,0)+1
            result[key,counts[key]] = n
        return result
    old,new = readings(first),readings(current)
    # A new task, population or success rule may be sensible, but it cannot
    # silently discharge the question that prompted the repair.
    changed = []
    missing = sorted(old[k] for k in old.keys()-new.keys())
    additions = sorted(new[k] for k in new.keys()-old.keys())
    links = []
    for n,candidate in enumerate(current["candidates"],1):
        note = candidate.get("filter",{})
        for previous in note.get("follows",[]):
            require(previous<=len(first["candidates"]) and n in additions,
                    "Use follows only for a distinct question linked to a real initial pick.")
            links.append(dict(before=previous,after=n))
        if n in additions:
            require(not (note.get("category") and note.get("stop") and note.get("finding")),
                    "A changed question cannot close the initial check with its finding. Review the changed contrast separately.")
    for before in missing:
        a = first["candidates"][before-1]
        span = a["host"]["spans"]["quote"]
        matches = [n for n in additions if current["candidates"][n-1]["host"]["spans"]["quote"]==span]
        if len(matches)!=1 or sum(first["candidates"][n-1]["host"]["spans"]["quote"]==span for n in missing)!=1:
            continue
        after = matches[0]
        b = current["candidates"][after-1]
        fields = [k for k in QUESTION if a["evaluation"].get(k)!=b["evaluation"].get(k)]
        fields.extend(k for k in INTERVENTION if a.get(k)!=b.get(k))
        if choice_basis(a)!=choice_basis(b):
            fields.append("filter contrast")
        changed.append(dict(before=before,after=after,fields=fields))
    movement,checked = [],[]
    for key in sorted(new.keys() & old.keys(),key=new.get):
        a,b = (doc["candidates"][table[key]-1]["host"].get("filter") for doc,table in ((first,old),(current,new)))
        if a and b and a["stage"]=="check" and b["stage"]=="stop" and (a.get("category") or b.get("category")):
            probe = first["candidates"][old[key]-1]["filter"]["check"]
            final = current["candidates"][new[key]-1]["filter"]
            opposite = "stop" if probe.get("direction")=="continue" else "reopen"
            require(b["finding"] and probe["flip"].strip() not in final.get(opposite,""),
                    "Resolve the original check with a finding. Keep stopping evidence separate from reasons to reopen.")
        if a and b and a!=b:
            movement.append(dict(before=old[key],after=new[key],was=a["stage"],now=b["stage"],finding=b["finding"]))
        if a and b and b["stage"]=="check" and b["finding"]:
            old_check,now = (doc["candidates"][table[key]-1]["filter"].get("check") for doc,table in ((first,old),(current,new)))
            if old_check==now:
                checked.append(str(new[key]))
    later = {c["quote"] for c in first["candidates"] if c["evaluation"].get("timing")=="after"}
    return dict(retained=sorted(new[k] for k in new.keys() & old.keys()),
                **({"linked_questions":links} if links else {}),
                added=additions,displaced=missing,**({"review_changes":changed} if changed else {}),
                **({"filter_changes":movement} if movement else {}),**({"checked":checked} if checked else {}),**omissions(first,current),
                **({"followups":[i for i,c in enumerate(current["candidates"],1)
                                 if c["quote"] in later and c["evaluation"].get("timing")=="before"]} if later else {}))


def exposure(task):
    if "slot" in task:
        return digest(task["id"].rsplit(":",1)[0])
    return outcome_panel.family(task.get("prompt",task["id"]))


def fresh(home, c, row, selected, followups):
    """Keep an exploratory observation in its original role even when a later analysis is favorable."""
    if row["admission"]["claim"] in followups and not c.get("exposed"):
        return "Link the original comparison and predeclare fresh material for the later question."
    if c.get("exposed"):
        row["exposed"] = c["exposed"]
        old = set()
        for pin in c["exposed"]:
            stored = quality.load(home,"evaluation",pin)
            keys = [case.get("family") for old_row in stored["claims"].values()
                    for case in old_row.get("cases",{}).values()]
            require(keys and all(keys),"Each exploratory comparison needs an inspectable frozen task family.")
            old.update(keys)
        seen = [k for k,v in selected.items() if exposure(v["case"]) in old]
        if seen:
            return "Previously exposed tasks or variants. Prepare independent work for the new prediction."


def bindings(changes, prior, panels):
    """A first reading cannot be expected to name a task family that has yet to be discovered."""
    choices = changes.get("bindings",{})
    require(isinstance(choices,dict) and (not choices or prior and choices.keys()<=prior["claims"].keys()),
            "Attach new work only to a known question in a saved gap plan.")
    work_records.safe(choices)
    blocked = {}
    for pick,choice in choices.items():
        old = prior["claims"][pick]
        if not (isinstance(choice,dict) and choice.keys()=={"panel","fit","limit"}
                and isinstance(choice["panel"],str) and choice["panel"] in panels
                and all(outcome_panel.text(choice[k]) for k in ("fit","limit")) and choice["fit"]!=choice["limit"]
                and old.get("admission",{}).get("eligible") and old.get("gap") and not old.get("missing")
                and not (old.get("panel") or old.get("cases") or old.get("diagnostic") or old.get("design_issues"))):
            blocked[pick] = (f"Pick {pick}: check the original design and the proposed panel's fit and limits. "
                             "Bind only a complete question without assigned work.")
    return choices,blocked


def audit_sample(packet, review, claims):
    """Keep an outcome-independent sample separate from targeted review. Include wholly skipped text."""
    starts = packet["passages"]
    neutral = sorted(starts,key=lambda k:digest([packet["source"],k]))[:max(1,len(starts)//10)]
    groups = {}
    for k,row in claims.items():
        d = row["research"]
        group = "proposed" if not d["blockers"] else "dropped" if d["value"] in ("leave out","deprioritize") else "pending"
        groups.setdefault(group,[]).append(k)
    sample = {g:min(ids,key=lambda k:digest([packet["source"],g,k])) for g,ids in groups.items()}
    spans = [v for d in review["decisions"] for k,v in d["spans"].items() if k=="quote" or k.startswith("part")]
    uncovered = [span for span in starts.values() if not any(a<span[1] and b>span[0] for a,b in spans)]
    # Give a longer passage a chance alongside short advice. Do not exclude headings,
    # bylines or terse instructions from the uniform sample on the strength of their length.
    pool = sorted(uncovered,key=lambda s:(s[0]-s[1],s[0]))
    inspect = min(pool[:(len(pool)+2)//3],key=lambda s:digest([packet["source"],s]),default=None)
    return dict(passages=len(starts),uniform=[starts[k] for k in neutral],
                without_action=len(uncovered),inspect_unselected=inspect,
                inspect_short=min((s for s in pool[-((len(pool)+2)//3):] if s!=inspect),
                                  key=lambda s:digest([s,packet["source"]]),default=None),
                decisions=sample,counts={k:len(v) for k,v in groups.items()},
                targeted=[k for k,r in claims.items() if r["research"]["attribution"]=="hypothesis"
                          or r["research"]["new_population"] or r["admission"].get("issues")
                          or r["admission"].get("inspect_measure")],
                status="Sample for independent reading, not a completed review or error rate.")


def workload(row, selected):
    """Account for both stages of a blinded study, including qualification and checking the readers."""
    d = row["research"]
    cold = d.get("startup",d["cold"])
    caps = row.get("caps",{})
    issues = []
    if caps.get("calls",cold["assignments"])<cold["assignments"]:
        issues.append("Even one call per side exceeds the cold call budget. Check compatible controls first.")
    if caps.get("tokens",cold["new_tokens"])<cold["new_tokens"]:
        issues.append("The reserve exceeds the cold token budget. Check actual compatible work before any approval.")
    if row.get("mode")=="blind":
        tasks = [a["case"] for a in selected.values() if a.get("custom") and "rubric" in a["case"]["outcome_test"]]
        # Two orders of each real pair, imitation and identical anchors, plus a qualified
        # contrast when declared. The single-control round has no quality comparison.
        d["review_load"] = dict(qualification=6*len(tasks),
                final=sum(8 if "lesser" in t["outcome_test"] else 6 for t in tasks),
                unit="pair readings including controls if all products arrive",minutes=None)
    if row["primary"]=="use":
        timed = row.get("scale") in ("minutes","seconds")
        n = row.get("readers_per_answer",1)
        d["acceptance_attempts"] = 2*len(selected)*n
        d["use_plan"] = dict(observations=d["acceptance_attempts"],scale=row["scale"],per_answer=n,minutes=None,
                             method="wait, review and correction through acceptance" if timed else "paired downstream observations")
    if issues:
        d["budget_risks"] = issues


def checks(asset):
    """Name actual observations. A risk tag on a new panel is not its grader."""
    key = asset["case"].get("outcome_test")
    if not key:
        return sorted(asset["checks"])
    if "rubric" in key:
        return ["rubric"]
    return [layer+"/"+name for layer in ("hard","quality") for name in sorted(key[layer])]


def product_pair(test,check):
    """Hold the output shape fixed when testing required facts. Omission alone tests presence."""
    layer,field = check.split("/",1)
    good = test["alternative"]
    if layer=="quality":
        return [good,{k:v for k,v in good.items() if k!=field}]
    alternatives = [test["imitation"],*(p["answer"] for p in test.get("probes",[]) if p["expected"]=="fail")]
    wrong = [r[field] for r in alternatives if field in r] + test.get("reject",{}).get(field,[])
    for value in wrong:
        other = good | {field:value}
        result = outcome_panel.grade(test,other)
        if not result["correct"] and not result["hazard"] and not result.get("check_pending"):
            return [good,other]


def observations(asset,spec):
    """An endpoint alias belongs to a shared panel. A decision cannot define its own instrument."""
    ids = checks(asset)
    if not asset.get("custom"):
        return ids
    test = asset["case"]["outcome_test"]
    mapped = asset["endpoints"].get(digest([spec["primary"],spec["measure"]]),[])
    if spec["primary"]=="use":
        # Product correctness is a guard. Only a downstream observation in the frozen unit can answer this question.
        unit = "use/"+spec["scale"]
        return [unit] if mapped==[unit] else []
    if "rubric" in test:
        # Bind to a complete criterion. A substring inside an exception or negation is not a criterion.
        measure = outcome_panel.normalize(spec["measure"])
        return ["rubric"] if mapped==["rubric"] and measure and outcome_panel.criterion(test["rubric"],digest(measure)) else []
    # Hold everything else fixed and remove one fact. A required fact must flip acceptance.
    # An optional quality fact must change points without changing qualification.
    full = test["joint"][0] if "joint" in test else {k:v[0] for k,v in (test["hard"]|test["quality"]).items()}
    base = outcome_panel.grade(test,full)
    supported = []
    prefix = "quality/" if spec["primary"]=="quality" else "hard/"
    for check in mapped:
        if check not in ids or not check.startswith(prefix) or not base["correct"]:
            return []
        _,field = check.split("/",1)
        less = outcome_panel.grade(test,{k:v for k,v in full.items() if k!=field})
        if spec["primary"]=="quality":
            detects = less["correct"] and less["points"]<base["points"]
        else:
            detects = not less["correct"]
        if detects and product_pair(test,check):
            supported.append(check)
    # A named composite must be measurable in full. Never silently drop its hard part.
    return supported if len(supported)==len(mapped) else []


def endpoint(asset,spec):
    """Freeze a question-specific projection, separately from the shared worker job."""
    ids = observations(asset,spec)
    if not ids:
        return None
    kind = "use" if spec["primary"]=="use" else "blind" if ids==["rubric"] else "facts"
    result = dict(kind=kind,primary=spec["primary"],checks=sorted(map(digest,ids)))
    if kind=="blind":
        result["criterion"] = digest(outcome_panel.normalize(spec["measure"]))
    return result


def contrast(home,pin,name,asset,spec,check,*,create):
    """A private measurement rehearsal. Never add reference products or the measure to a worker packet."""
    case = asset["case"]
    key = case["outcome_test"]
    if check=="rubric":
        weaker = "lesser" if spec["primary"]=="quality" else "imitation"
        pair = [key["alternative"],key[weaker]]
    else:
        pair = product_pair(key,check)
    flip = int(digest([pin,name,"contrast"])[0],16)%2
    material = dict(request=case["prompt"],measure=spec["measure"],check=check,products=pair[::-1] if flip else pair)
    if check=="rubric":
        material["rubric"] = key["rubric"]
    ticket = digest(material)
    require(log.keep(home/f"contrast-{ticket}.json",json.dumps(material,sort_keys=True).encode(),create),
            "Prepare the private assessment contrast for this reading first.")
    return ticket,("first","second")[flip]


def review_work(home, row, selected, note, instruction, supported, spec):
    """Ground the host's argument in prepared tasks, including the work on which it could go wrong."""
    cases,examples = row["cases"],note["examples"]
    tasks = {name:a["case"] for name,a in selected.items()}
    # A generator slot describes a draw, not the request the worker actually received.
    if slots:=[name for name,task in tasks.items() if "slot" in task]:
        path = home/("prepared-"+row["research"]["investment"]["pin"]+".json")
        require(path.is_file() and not log.linked(path),"Prepare all generated groups before reviewing the work.")
        with log.file_in(path,"rb") as f:
            packets = log.json_object(f.read())
        row["research"]["investment"]["prepared"] = digest(packets)
        for name in slots:
            require(isinstance(packets.get(name),str),"Missing prepared task. Review the full comparison.")
            original = quality.load(home,"material",packets[name])
            tasks[name] = dict(prompt=original["request"],files=original["files"])
    require(isinstance(examples,dict) and examples.keys()<=cases.keys(),
            "Point to prepared tasks in this comparison.")
    def group(c):
        return c["group"],c.get("stratum",c["role"])
    require({group(cases[k]) for k in examples}=={group(v) for v in cases.values()} and
            sum(cases[k]["role"]=="target" for k in examples)>=(row.get("minimum_wins") or row.get("minimum_gains")),
            "Show enough targets for the proposed gain and cover each group, boundary and guard.")
    grounded,forecast,witnesses = False,{},{}
    for name,asset in selected.items():
        task = tasks[name]
        prompt = task["prompt"]
        advice = prompt if row.get("operation") else "\n\n".join((instruction,prompt) if row["prefix"] else (prompt,instruction))
        for request in (prompt,advice):
            packet = dict(request=request,files=task.get("files",{}))
            require(log.keep(home/f"material-{digest(packet)}.json",json.dumps(packet,sort_keys=True).encode(),False),
                    "Use --plan --prepare on the saved design in this private home. Both arms of every task must be present.")
        if name not in examples:
            continue
        entry = examples[name]
        options = supported.get(name,checks(asset))
        require(isinstance(entry,dict) and entry.keys()-{"forecast","contrast","witness"}=={"excerpt","check"}
                and outcome_panel.text(entry["excerpt"]) and entry["check"] in options,
                "Link a real task excerpt to one of its actual checks.")
        if "forecast" in entry:
            require(name in supported and entry["forecast"] in ("gain","tie","loss"),
                    "Predict gain, tie or loss against ordinary practice on a target.")
            forecast[name] = entry["forecast"]
        if "witness" in entry:
            w = entry["witness"]
            require(name in forecast and isinstance(w,dict) and w.keys()=={"step","trigger","boundary"}
                    and all(outcome_panel.text(x) for x in w.values()) and w["step"] in instruction
                    and w["trigger"] in entry["excerpt"] and w["boundary"] in examples
                    and cases[w["boundary"]]["role"]=="guard",
                    "Link a predicted target to a specific instruction step, task trigger and inspected guard.")
            boundary = tasks[w["boundary"]]
            require(w["trigger"].casefold() not in boundary["prompt"].casefold()
                    and all(t in note["fit"] for t in (w["step"],w["trigger"],w["boundary"]))
                    and all(re.search(r"\w",w[k]) for k in ("step","trigger")),
                    "Explain the step and trigger in fit, and name a guard without that trigger.")
            witnesses[name] = dict(boundary=w["boundary"],basis=digest(w))
        if asset.get("custom") and spec["primary"]!="use" and name in supported:
            ticket,winner = contrast(home,row["research"]["investment"]["pin"],name,asset,spec,entry["check"],create=False)
            require(entry.get("contrast")==dict(ticket=ticket,better=winner),
                    "The endpoint needs a correct judgment on the prepared contrast. Repair ambiguous checks.")
        else:
            require("contrast" not in entry,"Use contrast only for a private product criterion on a target.")
        if name in supported:
            grounded |= entry["excerpt"] in note["fit"] and bool(re.search(r"\w",entry["excerpt"]))
        if asset.get("custom"):
            prompt = ordinary_request(prompt)
        sources = (prompt,) if asset.get("custom") else (prompt,*task.get("files",{}).values())
        require(any(entry["excerpt"] in s for s in sources if isinstance(s,str)),
                "Locate the excerpt in the ordinary task or its files, excluding the generated output contract.")
    require(grounded and note["measure"] in note["fit"],"Explain fit using a target excerpt and the actual measure.")
    return forecast,witnesses


def ordinary_request(prompt):
    return prompt.split("\nReturn one JSON object. Required fields: ")[0].split("\nDeliver only result.")[0]


def brief_fit(c, row, prompts, proposal):
    """Check witnesses in the incoming requests only. No answer, key or post-study label is a cue."""
    action, signal = c["instruction"], c["evaluation"].get("signal","")
    def hold(reason):
        return dict(eligible=False, reason=reason)
    if (row["role"]!="effect" or row["admission"]["activation_required"]
            or c["kind"] not in ("wording","clarification") or row.get("operation")):
        return hold("Keep the original requirement or separate intervention outside Brief.")
    if any(admission.marked(k,action) for k in ("delivery","requirement","preference")):
        return hold("Review the added obligation, deliverable or preference separately. Leave Brief unchanged.")
    if not proposal:
        return hold("No prospective request cues. Keep the technique finding separate.")
    require(isinstance(proposal,dict) and proposal.keys()=={"cues","unchanged","behavior"}
            and all(outcome_panel.text(proposal[k]) for k in ("unchanged","behavior"))
            and isinstance(proposal["cues"],dict) and all(outcome_panel.text(v) for v in proposal["cues"].values()),
            "For Brief, describe the unchanged task, observable behavior and exact request cues.")
    targets = set(row["research"]["targets"])
    guards = set(row["research"]["guards"])
    cues = proposal["cues"]
    if not targets or not guards or cues.keys()!=targets or not (targets|guards)<=prompts.keys():
        return hold("Identify a visible cue for every target and a contrast outside the condition.")
    if any(len(s.splitlines())!=1 or s!=s.strip() or re.search(r"\x60{3}|~{3}",s)
           for s in (signal,action,c["condition"])):
        return hold("A single rule needs an identifiable condition in the request and one isolated action.")
    prompts = {k:ordinary_request(s) for k,s in prompts.items()}
    if any(action.casefold() in prompts[name].casefold() for name in targets|guards):
        return hold("Exclude tasks that already ask for the intervention.")
    for name, cue in cues.items():
        if (not re.search(r"\w",cue) or cue not in prompts[name] or cue.casefold() not in signal.casefold()
                or cue.casefold() in action.casefold() or any(cue.casefold() in prompts[g].casefold() for g in guards)):
            return hold("Use visible cues from the frozen signal and the ordinary requests, absent from guards and advice.")
    return dict(eligible=True, pin=digest(proposal), signal=digest(signal), behavior=digest(proposal["behavior"]),
                targets=len(targets), guards=len(guards))


def challenge_quality(row,selected,supported):
    """Try to win on qualified work by appending the same answer to every target.

    Run the actual grader. A failed attempt to game the scale does not establish external validity.
    """
    tests = {name:selected[name]["case"]["outcome_test"] for name in supported}
    probes = {}
    for name,test in tests.items():
        fields = [k.split("/",1)[1] for k in supported[name]]
        marker = {k:test["alternative"][k] for k in fields}
        probes[digest(marker)] = marker
        if row["minimum_delta"]==1:
            for k,v in marker.items():
                probes[digest({k:v})] = {k:v}
    best = []
    for marker in probes.values():
        gains = []
        for name,test in tests.items():
            fields = {k.split("/",1)[1] for k in supported[name]}
            bare = {k:v for k,v in test["alternative"].items() if k not in fields}
            before = outcome_panel.grade(test,bare)
            after = outcome_panel.grade(test,bare | marker)
            if not (before["correct"] and after["correct"] and marker.keys()<=fields):
                break
            if after["points"]-before["points"]>=row["minimum_delta"]:
                gains.append(name)
        else:
            if len(gains)>len(best):
                best = gains
    return dict(constant_gain=sorted(best),blocked=len(best)>=row["minimum_gains"],
                check="Same optional values on qualified work. Inspect substantive differences separately.")


def investment(home,c,row,item,selected,note):
    """A generated design is cheap to inspect. Buying observations needs a separate, falsifiable decision."""
    d = row["research"]
    leads = list(dict.fromkeys([*d["history"],*d["same_source_leads"],*item["related"]]))
    pin = digest([c,row,leads,item["history_pin"]])
    review = d["investment"] = dict(pin=pin,path="inspect",leads=leads,
            basis="Unreviewed design. No spending proposal. Inspect actual work and prior evidence before deciding.")
    supported = {k:observations(selected[k],c["evaluation"]) for k in d["targets"]}
    review["instrument"] = digest({k:row["cases"][k].get("endpoint",ids) for k,ids in supported.items()})
    missing = [k for k,ids in supported.items() if not ids]
    circular = False
    if row.get("mode")=="facts" and row["primary"]=="quality":
        possible = sum(len(ids)>=row["minimum_delta"] for ids in supported.values())
        if possible<row["minimum_gains"]:
            review["attainable"] = possible
            missing = [k for k,ids in supported.items() if len(ids)<row["minimum_delta"]]
        if not missing:
            review["challenge"] = challenge_quality(row,selected,supported)
            circular = review["challenge"]["blocked"]
    limit = ("A constant addition can meet the quality threshold without solving the task. "
             "Repair the endpoint with task-specific evidence, or report format compliance only.")
    if note is None or isinstance(note,dict) and note.get("pin")!=pin:
        if note is not None:
            review.update(stale=True,prior=digest(note),basis="Changed question, history or work. Reassess the fit and cost on the current design.")
        d["status"] = "prepare and review before pricing"
        if circular:
            review.update(basis=limit)
            d["deferred"] = d["status"] = "repair quality measurement"
        if missing:
            review.update(missing=missing,basis="Inspect target_checks. Check the mapping, a wrong value for the named fact, "
                          "a standalone rubric criterion or the use unit before pricing.")
            d["deferred"] = d["status"] = "at least one target lacks a matching measurement"
            if "attainable" in review:
                review["basis"] = "Too few targets can attain the minimum even from zero on the named checks."
        return
    require(isinstance(note,dict) and note.get("path") in ("compare","close","rescore","repair","hold","transfer")
            and outcome_panel.text(note.get("reason")), "Record the next decision and its practical reason.")
    path = note["path"]
    base = {"pin","path","reason"}
    if path!="compare":
        require(note.keys()==base,"For a stop or cheaper next step give only pin, path and reason.")
        status = {"close":"no incremental decision","rescore":"inspect prior products","transfer":"scope does not transfer",
                  "repair":"mismatched work or check","hold":"insufficient evidence for spending"}[path]
        d.update(status=status,why=status,rule=path,value={"close":"leave out","rescore":"reuse first"}.get(path,"review"))
        review.update(path=path,reason=digest(note),basis=status)
        return
    require(not circular,limit)
    require(not missing,"At least one target lacks a matching endpoint or attainable difference. Inspect target_checks before proposing a comparison.")
    require(note.get("change_on") in ("gain","loss","either"),"Use gain, loss or either for change_on.")
    fields = base|{"closest","gap","change_on","action","measure","fit","limit","examples"}
    if c.get("filter",{}).get("category"):
        fields.add("validation")
        check = note.get("validation")
        require(isinstance(check,dict) and check.keys()=={"context","equivalent"}
                and all(admission.stated(v) for v in check.values()) and check["context"]!=check["equivalent"],
                "Review the source context and an equivalent product without the proposed form before pricing.")
        review["validation"] = digest(check)
    require(fields<=note.keys(),"Supply the missing comparison fields: "+", ".join(sorted(fields-note.keys())))
    require(note.keys()-{"expectation","brief"}==fields,"Remove unsupported comparison fields.")
    if "expectation" in note:
        require(outcome_panel.text(note["expectation"]),"Explain what observation could change your assessment.")
        # Keep the host's words in the private bank, away from workers and graders.
        review["expectation"] = digest(note["expectation"])
    require(note["closest"] is None or isinstance(note["closest"],str) and note["closest"] in leads,
            "Use a reviewed history reference for closest, or null if none fits.")
    reasons = ("reason","gap","fit","limit")
    for k in reasons:
        require(outcome_panel.text(note[k]),f"Explain {k} for this comparison.")
    require(len({re.sub(r"[\W_]+","",note[k].casefold()) for k in reasons})==4,
            "Separate the decision, evidence gap, task fit and limit.")
    require((note["action"],note["measure"])==(c["instruction"],c["evaluation"]["measure"]),
            "Recheck the actual intervention and endpoint. A task bank cannot stand in for the question.")
    value,spec = c["value"],c["evaluation"]
    ground = value["ground"]
    comparable = {k:v for k,v in value.get("history",{}).items() if v["fit"] in ("same","component")
                  and d["history"][k].get("stage")!="search lead only"}
    closest = note["closest"]
    require(closest in comparable if comparable else closest is None,
            "Review closest in value.history as the same or a component. Use null when there is only an analogy.")
    gap = comparable[closest]["reason"] if closest else ground["link"]
    choices = {"gain":["if_yes"],"loss":["if_no"],"either":["if_yes","if_no"]}[note["change_on"]]
    require(all(value[k] in note["reason"] for k in choices),"Tie reason to the original choice for each change_on result.")
    require(gap in note["gap"],"Ground the gap in the closest history reason or, without one, the work link.")
    require(any(x in note["limit"] for x in (ground["against"],spec["counterexample"],spec["harm"])),
            "Explain which original counterexample, contrary mechanism or harm this design can miss.")
    forecast,witnesses = review_work(home,row,selected,note,c["instruction"],supported,spec)
    anchors = [value["if_yes"],value["if_no"],gap,ground["against"],spec["counterexample"],spec["harm"],
               note["measure"],note["action"],*(e["excerpt"] for e in note["examples"].values())]
    for field in reasons:
        argument = note[field].casefold()
        for quote in sorted(anchors,key=len,reverse=True):
            argument = argument.replace(quote.casefold(),"")
        require(len(set(re.findall(r"[\u3400-\u9fff\u3040-\u30ff\uac00-\ud7af]|[^\W_\d\u3400-\u9fff\u3040-\u30ff\uac00-\ud7af]+",argument)))>=2,
                f"Explain {field} beyond copying the cited material.")
    review.update(path=path,reason=digest(note),closest=note["closest"],change_on=note["change_on"],
                  inspected=sorted(note["examples"]),forecast=forecast,witnesses=witnesses,
                  basis="Host assessment on prepared work. Relevance and independence still require scrutiny.")
    if "brief" in note:
        prompts = {k:a["case"].get("prompt","") for k,a in selected.items()}
        review["brief"] = brief_fit(c,row,prompts,note["brief"])
    d["status"] = "ready for batch preview"


def reserve(claims,candidates,decisions):
    """Price the actual instrument. Another arm needs a task on which the predictions diverge."""
    chosen = {}
    def path(k):
        return claims[k]["research"].get("investment",{}).get("path")
    def distinct(k,other,name):
        # Only consider witnesses checked on the current packets. Never publish their private text.
        if name not in claims[k]["research"]["investment"].get("witnesses",{}):
            return False
        step = decisions[k]["examples"][name]["witness"]["step"]
        clean = lambda t:re.sub(r"[\W_]+","",t.casefold())
        return clean(step) not in clean(candidates[int(other)-1]["instruction"])
    for k in sorted(claims,key=lambda key:(path(key)!="compare",int(key))):
        row = claims[k]
        d = row["research"]
        if path(k) in ("close","repair","hold","transfer","rescore","invalid"):
            d["deferred"] = d["status"]
        if "deferred" in d or path(k) not in ("compare","inspect"):
            continue
        review = d["investment"]
        signature = digest([row.get("panel_pin",row["profile"]),sorted((n,a["role"]) for n,a in row["cases"].items()),
                            d["change"],row["primary"],review["instrument"],row.get("scale")])
        peers = chosen.setdefault(signature,[])
        forecast = review.get("forecast",{})
        separations = {}
        for other in peers:
            prior = claims[other]["research"]["investment"].get("forecast",{})
            differences = sorted(n for n in prior.keys() & forecast.keys() if prior[n]!=forecast[n]
                                 and distinct(k,other,n) and distinct(other,k,n))
            if not differences:
                break
            separations[other] = differences
        else:
            peers.append(k)
            if separations:
                d["different_predictions"] = separations
            continue
        d["alternative_to"] = other
        d["deferred"] = d["status"] = (f"Same work and instrument as pick {other}. "
            "Choose one or show a different step, trigger and boundary for each prediction on a shared target.")
        d["blockers"].append(d["status"])
        row["assemble"] = True


def agenda(plan):
    """Record the next possible step per question. Local evidence discovery must not change this lock."""
    queue = []
    for k,row in plan["claims"].items():
        d = row["research"]
        path = d.get("investment",{}).get("path")
        if d.get("investment",{}).get("challenge",{}).get("blocked"):
            step = "repair design"
        elif d.get("investment",{}).get("missing"):
            step = "repair coverage"
        elif d.get("alternative_to"):
            step = "compare alternatives"
        elif path=="invalid":
            step = "correct decision"
        elif path=="transfer":
            step = "check transfer"
        elif path in ("inspect","repair","hold"):
            step = {"inspect":"inspect actual work and history","repair":"repair coverage","hold":"hold for evidence"}[path]
        elif d["rule"]=="check signal":
            step = "verify trigger on unseen work"
        elif d["rule"]=="draft":
            step = "draft requested comparison"
        elif d["rule"]=="separate":
            step = "compare benefit and extra work separately"
        elif d["rule"]=="outline":
            step = "review proposed comparison"
        elif d["rule"] in ("verify source","verify change","check","weigh","resolve"):
            step = {"verify source":"inspect source context","verify change":"verify execution change",
                    "check":"check the proposed evidence","resolve":"resolve the finding",
                    "weigh":"compare ordinary work"}[d["rule"]]
        elif d["value"] in ("leave out","deprioritize","reuse","hold"):
            step = "close" if d["value"]!="reuse" else "use scoped record"
        elif d["value"]=="reuse first":
            step = "inspect saved work"
        elif d["value"]!="investigate" or d["review_history"]:
            step = "check existing evidence"
        elif row["admission"]["activation_required"]:
            step = "check activation"
        elif row.get("diagnostic"):
            step = "check quality diagnostic"
        elif row.get("assemble"):
            step = "prepare all groups"
        elif d["blockers"]:
            step = "repair design" if row.get("missing") or row["admission"].get("issues") else "repair coverage"
        else:
            step = "price matched controls"
        d["next"] = step
        estimate = None if "deferred" in d else d.get("incremental",d.get("startup",d.get("cold")))
        queue.append(dict(pick=k,action=step,question=d["question"],estimated=estimate,
                          opportunity=d["opportunity_basis"],loss_lead=d["loss_lead"],depends=d["blockers"]))
    return queue


def second_look(review, claims, passages):
    """Put discarded approaches and bulk omissions back in view without assigning them an effect."""
    examined = {tuple(d["spans"]["quote"]) for d in review["decisions"] if d["eligible"]}
    alternatives = {}
    same = [k for k,row in claims.items() if row["research"]["rule"]=="same choice"]
    for d in review["decisions"]:
        span = d["spans"]["quote"]
        if not d.get("filter") and d["role"] in ("method","input","delivery") and tuple(span) not in examined:
            alternatives.setdefault(d["role"],[]).append(dict(pick=str(d["claim"]),span=span))
        elif (f:=d.get("filter")) and f["stage"] in ("task","new","unclear","stop","park"):
            alternatives.setdefault(f["stage"],[]).append(dict(pick=str(d["claim"]),span=span))
    # One rationale can hide an entire section. Sample within the largest
    # groups across the source, independently of the existing uniform audit.
    omissions = {}
    for start,reason in review["omissions"].items():
        omissions.setdefault(reason,[]).append(passages[start])
    def spread(items,limit):
        n = min(len(items),limit)
        return [items[i*(len(items)-1)//max(1,n-1)] for i in range(n)]
    groups = sorted(omissions.values(),key=lambda spans:(-len(spans),spans[0]))
    # A method may depend on an adjacent correction or exception filed as background.
    # Sample across that boundary even if its omission group contains just one passage.
    edges = []
    if "filtering" in review:
        keys = list(passages)
        for a,b in zip(keys,keys[1:]):
            if (a in review["omissions"]) != (b in review["omissions"]):
                edges.append([passages[a],passages[b]])
    return dict(
        suggested=not review.get("initial") and bool(alternatives or groups or same),
        actions={role:dict(total=len(items),inspect=spread(items,4)) for role,items in alternatives.items()},
        omitted=sum(map(len,groups)),rationales=len(groups),
        inspect_omissions=[dict(count=len(group),spans=spread(group,3)) for group in groups[:3]],
        **({"adjacent":spread(edges,3)} if edges else {}),
        same_choice=same,questions=sum(d["eligible"] for d in review["decisions"]),
        scope="Decisions apply to individual questions. An empty agenda cannot establish that the article has no value.",
        next="Read across the sampled boundaries once. Trace what changed after a failure and what a later step used. "
             "Subtract your additions and keep the goal, facts and permissions fixed. Compare the strongest passed-over "
             "risk with the shortlist. Which cheap observation would most change the reader's choice, even if the "
             "daily skill cannot implement it? Revise with initial or explain why the choice stands. "
             "These offsets provide no evidence of demand, benefit or permission.")


def priorities(plan, resources, filtering=None):
    """Offer falsifiable next observations, never spend or choose a winner on a host's assumed stakes."""
    private = resources.get("private_work",{})
    work = []
    for step in plan["agenda"]:
        pick = step["pick"]
        row = plan["claims"][pick]
        d = row["research"]
        if step["action"]=="close" or d["value"] in ("hold","clarify"):
            continue
        hints = private.get("questions",{}).get(pick,{})
        products = hints.get("products",{})
        methods = hints.get("methods",[])
        action = step["action"]
        if d["rule"] in ("verify source","verify change","weigh","draft","check","resolve"):
            task = d["why"]
        elif action=="use scoped record":
            task = "Check whether the recorded population, comparison and outcome already settle this decision."
        elif action in ("hold for evidence","check transfer"):
            task = "Preserve the original scope. Identify the missing independent evidence before reopening this decision."
        elif d["rule"]=="check signal":
            task = "Try to identify applicability without the answers. Count false alarms, misses and inspection effort."
        elif d["review_history"] or d["rule"] in ("unanchored","check opportunity","scout"):
            task = "Inspect an actual ordinary success and an avoidable loss. Drop the question if neither outcome changes practice."
        elif products:
            task = "Inspect retained products before new work. Use --regrade on one compatible record and keep failures and missing tasks."
        elif methods and not row.get("cases"):
            task = "Inspect saved panel inputs and limitations. Repair the original gap via --bank only if the scope still matches."
        elif action in ("repair coverage","repair design"):
            task = "Find a separate work example and challenge the check with a different success and a plausible failure."
        elif action=="price matched controls":
            task = "Inspect real controls and reader costs. Stop if the minimum improvement is already unreachable."
        elif action=="compare alternatives":
            task = "Name a result that would change which action to take. Otherwise keep just one comparison."
        else:
            task = d["why"] if d["value"]!="investigate" else "Check the contrary explanation against ordinary work before funding a comparison."
        serious = d["assumptions"]["stakes"]=="severe"
        work.append(dict(pick=pick,action=action,inspect=task,loss_lead=d["loss_lead"],severe_if_true=serious,
                         scope_unverified=d["new_population"],methods=len(methods),records=len(products),
                         suggested_rechecks=sorted(products,key=lambda k:(-products[k],k))[:3]))
    # Do not equate frequency estimates with demand or cheap tasks with high value.
    # Preserve ties so the host can put a rare credible harm ahead of many routine checks.
    def order(item):
        return (not (item["loss_lead"] and item["severe_if_true"]),not item["loss_lead"],
                not (item["records"] or item["action"]=="use scoped record"),not item["severe_if_true"])
    scope = (filtering or {}).get("scope")
    if scope=="named":
        if filtering.get("requested"):
            work.sort(key=lambda x:min(filtering["picks"][x["pick"]]["slots"]))
        return dict(first=[x["pick"] for x in work],work=work,selection="user selection",
                    basis="Only requested methods, in supplied order. No independent discovery or ranking.",
                    authority="No spending or deployment.")
    work.sort(key=order)
    best = order(work[0]) if work else None
    first = [x["pick"] for x in work if order(x)==best]
    nominated = filtering and [k for k in filtering["shortlist"] if any(x["pick"]==k for x in work)]
    return dict(first=nominated[:1] if nominated else first,work=work,
                **({"evidence_first":first,"selection":"host shortlist"} if nominated else {}),
                basis="Investigation leads only. Check relevance, risk and the cheapest way to change a decision. "
                      + ("" if scope else "Use the whole source and unselected passages to challenge the shortlist."),
                authority="No spending or deployment. No assumption about demand or subscription savings.")


def conclusion(row,result,kind,*,recheck=False):
    """Translate an outcome into a bounded next decision. Completion, efficacy and adoption are separate."""
    if result["blocked_by_harm"]:
        action = "Stop and inspect the harmed task before reconsidering the intervention."
    elif "unclassified text, check alternatives and possible harm" in result["cautions"]:
        action = "Pause. Check the unfamiliar wording for an acceptable alternative or harm. Regrade the saved work before more calls."
    elif result["advice"] in ("stop at resource cap","stop for missing usage"):
        action = "No further generation. Check the original usage and stop conditions."
    elif result.get("other_facts_lost"):
        action = "Keep ordinary practice. Inspect the lost facts separately from the primary change."
    elif result.get("unrelated_wins") and result["target_gains"]==0:
        action = "Keep ordinary practice. Delivery improved elsewhere. The named requirement did not account for those wins."
    elif "missing evidence for the named endpoint" in result["cautions"] and result["compared"]:
        action = "Retain the original work. Repair or complete the named measurement before drawing a conclusion."
    elif (review:=row["research"].get("investment")) and review["path"]!="compare" and not recheck:
        action = "Keep ordinary practice. Review the decision, task fit and existing products before interpreting this comparison."
    elif "guard failed" in result["cautions"] or "review regression" in result["cautions"]:
        action = "Keep ordinary practice. Investigate the lost outcome or failed guard before considering gains."
    elif not result["compared"]:
        action = "Keep ordinary practice. No pair was graded. The treatment effect remains unmeasured."
    elif not result["complete"]:
        action = "Keep ordinary practice. Missing observations limit the comparison."
    elif result["correctness_ceiling"] and result["primary"]=="correctness":
        action = "No correctness headroom here. Do not buy another run to answer this same question."
    elif result["threshold_met"] is False:
        action = "Keep ordinary practice. The proposed gain or a guard failed on the measured work."
    elif kind=="synthetic" or recheck or result["cautions"] or not result["threshold_met"]:
        action = "Keep ordinary practice. The comparison is insufficient for a recommendation."
    elif result["inclusion"]!="independent review required":
        action = "Keep ordinary practice. Check actual outcomes and independent grading before interpreting this signal."
    else:
        action = "Check independent replication, applicability and incremental cost before recommending a change."
    basis = ("simulation only" if kind=="synthetic" else "retrospective recheck" if recheck else
             "observed sample, provenance and independence still need review")
    if row.get("operation",{}).get("field")=="bundle":
        basis += ". The combined workflow only. No attribution to individual parts."
    limits = {"facts":"Panel key and constructed contrasts only. Check the accepted values against an independent reference.",
              "blind":"Check independence and the rubric against external work. Agreement alone cannot validate the criterion."}
    if row["research"].get("investment",{}).get("challenge",{}).get("blocked"):
        action += " Repair the quality measure before any recommendation. Preserve the raw score."
        limits["facts"] = "A constant field addition reaches the threshold. Only the recorded format difference is supported."
    return dict(action=action,basis=basis,reason=result["advice"],scope=row["scope"],primary=row["primary"],
                measurement_limit=limits.get(row.get("mode")),
                question=row["research"]["question"],target_gains=result["target_gains"],targets=result["target_planned"],
                objective=row["research"].get("objective"),unrelated_wins=result.get("unrelated_wins",0),
                other_facts_lost=result.get("other_facts_lost",0),routing=result["routing"],
                observations=result["target_observations"],remaining=len(result["missing_jobs"]),
                comparison=result["by_role"],harm=result["harm"],limits=result["cautions"],
                threshold_met=result["threshold_met"],effort=result["burden"],tradeoff=result["tradeoff"],
                use=result["use_evidence"],subscription_change=None,
                implication="No measured improvement to the daily brief. No adoption or deployment.")


def forecast_review(row, result):
    """Compare predictions with the original outcome, without grading the host's explanation."""
    forecasts = row["research"].get("investment",{}).get("forecast",{})
    comparisons = {}
    for name,expected in forecasts.items():
        case = result["cases"][name]
        primary = row["primary"]
        actual = None
        if (case["assessed"] and not case.get("endpoint_missing") and not case["harm"]
                and not case.get("check_pending") and
                (not row.get("operation") or set(case["activation"].values())=={"triggered"})):
            if primary=="correctness":
                score = case.get("endpoint_score",{})
                if "total" in score:
                    delta = score["advice"]-score["ordinary"]
                    actual = "gain" if delta>0 else "loss" if delta<0 else "tie"
                elif "endpoint" not in row["cases"][name]:
                    actual = {"win":"gain","loss":"loss","both passed":"tie","both missed":"tie"}.get(case["correctness"])
            elif primary=="quality":
                if case["quality"] in ("slight gain","clear gain","slight loss","clear loss","tie"):
                    actual = case["quality"].split()[-1]
            elif "use_delta" in case and row.get("minimum_delta"):
                delta = case["use_delta"] * (1 if row["direction"]=="more" else -1)
                if not delta or abs(delta)>case.get("use_noise",0):
                    actual = "tie" if abs(delta)<row["minimum_delta"] else "gain" if delta>0 else "loss"
        comparisons[name] = dict(expected=expected,observed=actual,matched=expected==actual if actual else None,
                                 delivery=case["correctness"])
    return comparisons


def recommendation(note, fields):
    choice = note.get("recommendation")
    fields = fields | {"pin","recommendation","reason"}
    if choice=="conditional":
        fields.add("condition")
    require(isinstance(choice,str) and choice in RECOMMENDATIONS and note.keys()==fields
            and all(outcome_panel.text(note[k]) for k in fields-{"pin","recommendation","references","finding"}),
            "Give one recommendation and a reason. Only conditional use needs a condition.")
    return choice


def historical_basis(note, records, result):
    """Verify a pivotal observation, leaving relevance and practical value to the researcher."""
    cited = {k:records[k] for k in result["cited"] if k in records}
    relies = note["action"]=="reuse" or (note.get("basis")=="history" and note.get("recommendation")!="skip")
    if cited:
        result["historical_limits"] = {k:row["measurement_flags"] for k,row in cited.items()}
        result["effect"] = "unverified"
        result["status"] += " Quality is reviewer preference. Receipts show steps only."
    if "finding" not in note:
        require(not relies or not any(row["review_required"] for row in cited.values()),
                "Flagged history. Cite one verified target finding or check the measurement before reuse.")
        return
    f = note["finding"]
    require(isinstance(f,dict) and f.keys()=={"reference","case","layer","observed"}
            and all(outcome_panel.text(v) for v in f.values()) and f["reference"] in cited,
            "Identify the cited assignment reference, case, layer and observed value.")
    case = cited[f["reference"]]["cases"].get(f["case"])
    require(case and case["observed"].get(f["layer"])==f["observed"],
            "No such observation. Use the case's observed values. Check the work or narrow the question.")
    if relies:
        require(case["role"]=="target","A guard or boundary alone cannot settle target use.")
        require(not case["measurement_flags"] or note.get("recommendation")!="recommend",
                "Resolve the flagged measurement or limit advice to a specific condition.")
    result["finding"] = f
    # Keep the accompanying failure or changed draft visible even in a standalone practice summary.
    result["pair"] = {k:case[k] for k in ("role","observed","measurement_flags","shared")}


def practice(note, context, *, explain, records):
    """A researcher's scoped advice can end planning. It cannot produce a grade or a study judgment."""
    require(isinstance(note,dict) and note.get("pin")==context["pin"],
            "Revisit this question on the current reading and evidence before giving advice.")
    action = note.get("action")
    require(action in ("reuse","stop","check","gap"), "Choose reuse, stop, a cheap check or one study gap.")
    basis = note.get("basis")
    fields = {"goal","action"}
    if action in ("check","gap"):
        fields.update(("gap","flip"))
    if basis=="external":
        fields.add("citation")
    refs = note.get("references",{})
    if action=="reuse" or basis=="history" or "references" in note:
        require(isinstance(refs,dict) and refs and refs.keys()<=set(context["available"])
                and all(outcome_panel.text(reason) for reason in refs.values()),
                "Use available references and explain what transfers or differs for each.")
        fields.add("references")
    result = dict(action=action,pin=context["pin"],decision=digest(note),cited=list(refs),
                  status="Researcher advice only. No new measurement, study verdict, activation or change to Brief.",
                  **quality.BOUNDARY)
    historical_basis(note,records,result)
    if "finding" in note:
        fields.add("finding")
    if action in ("check","gap") and "recommendation" not in note:
        require(note.keys()==fields|{"pin","reason"} and all(outcome_panel.text(v) for k,v in note.items() if k not in ("references","finding")),
                "Name the gap and the observation that would change this decision.")
        result["status"] = "Open question only. No new measurement or approval."
    else:
        require(basis in ("requirement","preference","principle","ordinary","history","external"),
                "Identify the basis for practice separately from the measured effect.")
        choice = recommendation(note,fields|{"ordinary","delta","harm","unknown","basis","investment"})
        result.update(basis=basis,recommendation=choice,label=RECOMMENDATIONS[choice])
    work_records.safe(note)
    if explain:
        result.update(note)
    return result


def finish(plan, report, evidence, judgments, *, explain=False, recheck=False):
    """One reporting path for ledgers and supplied observations. A host decision cannot change a grade."""
    require(isinstance(judgments,dict) and judgments.keys()<=report["claims"].keys(),
            "Attach judgments only to picks in this report.")
    work_records.safe(judgments)
    for pick,result in report["claims"].items():
        row = plan["claims"][pick]
        before = row["research"].get("investment",{})
        # Pin the inputs and per-case readings, not floating-point totals summed in arbitrary job order.
        pin = digest([evidence,pick,result["cases"]])
        summary = result["conclusion"] = conclusion(row,result,report["kind"],recheck=recheck)
        ordinary = {role:Counter(c["ordinary"] for c in result["cases"].values() if c["role"]==role)
                    for role in ("target","guard")}
        review = summary["review"] = dict(pin=pin,expectation=before.get("expectation"),
            forecasts=forecast_review(row,result),ordinary=ordinary,
            quality=result["layers_by_role"]["target"]["quality"],activation=result["activation"])
        if pick not in judgments:
            review["next"] = ("Revisit your expectation against the work and the strongest contrary evidence. "
                "Give one scoped recommendation and explain why. Record it under judgments in the private "
                "observations. End this study without adding trials.")
            review["choices"] = RECOMMENDATIONS
            continue
        note = judgments[pick]
        require(isinstance(note,dict) and note.get("pin")==pin,
                "Use the review pin for this exact comparison and evidence.")
        choice = recommendation(note,set())
        require(choice=="skip" or (report["kind"]=="supplied" and not recheck and result["threshold_met"]
                and not result["cautions"] and before.get("path")=="compare" and "simulation" not in result["use_evidence"]),
                "A positive recommendation needs a reviewed comparison meeting its frozen outcome and safeguards.")
        review.update(recommendation=choice,label=RECOMMENDATIONS[choice],judgment=digest(note))
        if explain:
            review.update({k:note[k] for k in ("reason","condition") if k in note})


def named_response(note,stage,requests):
    """A source link alone cannot answer a request or justify pooling distinct comparisons."""
    if note["origin"] in ("task","new","opposed","background"):
        response = "mismatch"
    elif stage=="design":
        response = "comparison"
    elif "measure" in note:
        response = "outline"
    elif stage=="stop" and {"outcome","harm","reopen"}<=note.keys():
        response = "stop explained"
    else:
        return "needs comparison"
    if len({requests[i-1] for i in note.get("slots",[])})>1 and not note.get("shared"):
        return "check sharing"
    return response


def selection(doc, info):
    """Present filtered choices once. Preserve named positions even if they share one comparison."""
    reading = doc["review"]["filtering"]
    items,core,runtime,pending = {},[],[],[]
    identified,separate = [],[]
    requests = reading.get("requested",[])
    slots = [[] for _ in requests]
    for k,row in info["evaluation"]["claims"].items():
        c = doc["candidates"][int(k)-1]
        note,d = c["filter"],row["research"]
        category = note.get("category","requirement" if note["origin"]=="task" else None)
        stage = c["host"]["filter"]["stage"]
        posted = note["origin"] in ("taught","shown")
        if posted:
            identified.append(k)
        related = sorted({n for link in reading.get("relations",[]) if int(k) in link["picks"]
                          for n in link["picks"] if n!=int(k)})
        state = d["rule"]
        decision = info.get("practice",{}).get(k,{}).get("action")
        path = d.get("investment",{}).get("path")
        if decision and decision!="gap":
            state = decision
        elif k in info.get("report",{}).get("claims",{}):
            state = "reported"
        elif k in info.get("preview_picks",[]):
            state = "ready for preview"
        elif path:
            state = path
        active = ((state=="outline" or d["value"] in ("review","investigate","reuse first")) and
                  state not in ("stop","reuse","hold","transfer","close","reported","verify source")
                  and posted and not d.get("alternative_to"))
        if state=="separate":
            separate.append(k)
        elif note["origin"]=="unclear" and state not in ("stop","reuse"):
            pending.append(k)
        elif active:
            if (not category or state in ("check","resolve","verify change") or
                    c["evaluation"]["role"]!="effect" and not (note.get("outcome") and note.get("harm"))):
                pending.append(k)
            elif category in admission.CORE:
                core.append(k)
            elif category=="runtime":
                runtime.append(k)
        for pos in note.get("slots",[]):
            slots[pos-1].append(k)
        step = {"reported":"review results","ready for preview":"preview","stop":"close","park":"await evidence",
                "outside":"preserve scope","reuse":"reuse","check":"check evidence"}.get(state,d["next"])
        item = items[k] = dict(category=category,origin=note["origin"],condition_origin=c["condition_origin"],
                               related=related,question=d["question"],
                               state=state,next=step,location=c["host"]["spans"]["quote"])
        if reading.get("scope")=="named":
            item["response"] = named_response(note,stage,requests)
            item["answer"] = item["response"] not in ("needs comparison","check sharing")
        else:
            item["answer"] = (note["origin"] in ("task","new","opposed","background") or state=="outside"
                              or bool(note.get("outcome") or c["evaluation"].get("outcome")))
    result = dict(identified=identified,core=core,runtime=runtime,separate=separate,pending=pending,items=items)
    if reading.get("scope")=="named":
        missing = [i for i,keys in enumerate(slots,1) if not keys or not all(items[k]["answer"] for k in keys)]
        status = [", ".join(dict.fromkeys(items[k]["response"] for k in keys)) or "unassigned" for keys in slots]
        result["requested"] = dict(answers=slots,status=status,unanswered=missing,coverage="unverified" if not slots
                else "incomplete" if missing else "all declared positions addressed")
    return result


def digest_view(info):
    """A small host handoff. Do not repeat the entire bank and its historical estimates at each step."""
    keep = ("source_review","approved","model_calls","adoption","brief_increment","next","lock","revision","preview_picks","prepare_picks","priorities","second_look",
            "source_history","evidence_leads","supplied_worker","local_history","practice","selection","retained")
    view = {k:info[k] for k in keep if k in info}
    plan = info["evaluation"]
    view["source_review"] = {k:v for k,v in info["source_review"].items() if k not in ("decisions","omissions")}
    view.update(agenda=[step for step in plan["agenda"] if step["action"]!="close"
                         and plan["claims"][step["pick"]]["research"]["value"]!="clarify"
                         and plan["claims"][step["pick"]]["research"]["rule"] not in ("outline","separate")
                        and info.get("practice",{}).get(step["pick"],{}).get("action","gap")=="gap"],
                audit=plan["audit"],cold=plan["cold"],questions={},closed={},held={})
    if "repair" in plan:
        view["repair"] = plan["repair"]
    if changed:={k:p["change"] for k,p in plan.get("panels",{}).items() if "change" in p}:
        view["panel_changes"] = changed
    if overlap:={k:p["inspect_overlap"] for k,p in plan.get("panels",{}).items() if p.get("inspect_overlap")}:
        view["inspect_overlap"] = overlap
    for pick,row in plan["claims"].items():
        d = row["research"]
        if (note:=info.get("practice",{}).get(pick)) and note["action"]!="gap":
            group = "held" if note["action"]=="check" else "closed"
            view[group].setdefault(note["action"],[]).append(pick)
            continue
        if d["value"] in ("hold","clarify"):
            group = d["rule"] if d["rule"] in ("separate","outline") else d["change"]
            view["held"].setdefault(group,[]).append(pick)
            continue
        if d["next"]=="close":
            view["closed"].setdefault("no incremental decision" if d.get("investment") else d["rule"],[]).append(pick)
            continue
        q = view["questions"][pick] = {k:d[k] for k in ("value","why","source","attribution","status","sensitivity","new_population")}
        q.update(primary=row.get("primary"),needs=row.get("missing",[]),limits=row.get("design_issues",[]),
                 history=sorted(d["history"]),look_up=info["candidates"][int(pick)-1]["related"][:16])
        if row.get("binding"):
            q["bound_panel"] = row["panel"]
        if "investment" in d:
            q["investment"] = d["investment"]
        if "delivery" in d:
            q["delivery"] = d["delivery"]
        if row["admission"].get("inspect_measure"):
            q["inspect_measure"] = row["admission"]["inspect_measure"]
        if row.get("cases"):
            q.update(coverage={k:dict(targets=len(v["targets"]),guard=len(v["guards"])) for k,v in row["components"].items()},
                     check=d["check"],estimate=None if "deferred" in d else d.get("startup",d["cold"]))
            if "deferred" in d:
                q.update(incremental_model_calls=0,alternative_to=d.get("alternative_to"))
            else:
                q.update({k:d[k] for k in ("review_load","acceptance_attempts","use_plan","budget_risks","controls_only",
                                           "incremental","different_predictions") if k in d})
    if "resources" in info:
        data = info["resources"]
        view["resources"] = dict(work=list(data["work"]),profiles=list(data["panels"]),diagnostics=data["diagnostics"],
                                 private_work=data["private_work"],limits=data["limits"])
    if "report" in info:
        report = info["report"]
        view["results"] = {k:v["conclusion"] for k,v in report["claims"].items() if "conclusion" in v}
        view["charges"] = report["cost"]
        view["review_minutes"] = report.get("review_minutes")
        view["evidence"] = report.get("evidence")
        if reuse:=report.get("reuse"):
            view["recheck"] = dict(matched=len(reuse["matched"]),changed=len(reuse["changed"]),
                    retained_only=len(reuse["retained_only"]),unmatched=len(reuse["unmatched"]),
                    ambiguous=len(reuse["ambiguous"]),prior_harms=reuse["prior_harms"],delivery_only=len(reuse["delivery_only"]),
                    incremental_model_calls=reuse["incremental_model_calls"],scope=reuse["scope"])
    for k in ("explanations","diagnostic_estimates","source_intent","source_relations","requested"):
        if k in info:
            view[k] = info[k]
    return view
