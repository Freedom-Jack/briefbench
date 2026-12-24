"""Decision value and historical scope. Host statements are inputs, never empirical results."""
from . import quality
from .evaluation import USE_UNITS
from .errors import require
from .paired_session import digest

VALUE = {"frequency":("rare","recurring","unknown"), "stakes":("small","material","severe","unknown"),
         "opportunity":("observed","plausible","saturated","unknown")}
GAPS = ("answered","rescore","controls","different outcome","different population","confounded","uncertain")
WHY = {
    "requirement":"Preserve this constraint on both sides. Compliance alone is not a gain.",
    "preference":"Honor this preference. No independent benefit has been established as the question.",
    "delivery":"Count this as additional work. Its presence does not measure its effect.",
    "method":"The method alone gives no independent outcome. Look for a stated problem or benefit.",
    "input":"Keep the same input available to both arms.",
    "personal":"This decision belongs to the person, outside a reusable model comparison.",
    "exclusion":"Keep the stated exclusion.",
    "hold":"Resolve the source or condition before deciding.",
    "hypothesis":"Keep the reviewer's conjecture separate from the author's advice.",
    "scout":"A separate outcome is identifiable. Establish what decision a result could change.",
    "same choice":"The same action follows either result. There is no decision to fund.",
    "low priority":"Narrow use or small stakes. Reconsider if the frequency or consequences change.",
    "reuse":"Reuse the named historical measurement within its original scope. No transfer to a new model, population or adoption.",
    "rescore":"Check retained outputs against the new measure before buying more generations.",
    "ceiling":"Little room on the named outcome in this population. Document a real gap before extending it.",
    "investigate":"The answer could change practice and meaningful improvement is plausible.",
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
    "workflow":"Change one workflow step at a time. Hold information and total budget fixed and record failed handoffs.",
    "other":"Specify the physical intervention and the matching control before assigning work.",
}


def value_facts(c):
    data = c.get("value",{})
    require(isinstance(data,dict) and data.keys()<={*VALUE,"if_yes","if_no","reason","history"}
            and all(data.get(k,"unknown") in v for k,v in VALUE.items()), "Check decision value, stakes and headroom.")
    links = data.get("history",{})
    require(isinstance(links,dict) and len(links)<=32, "Review each historical comparison separately.")
    def stated(s):
        return isinstance(s,str) and 0<len(s.strip())<=2048
    require(all(stated(data[k]) for k in ("if_yes","if_no","reason") if k in data)
            and (not data.keys()-{"history"} or "reason" in data), "Explain the value assumptions.")
    for ref,note in links.items():
        require(isinstance(note,dict) and set(note)-{"goal"}=={"fit","gap","reason"}
                and note["fit"] in ("same","component","analogy") and note["gap"] in GAPS and stated(note["reason"])
                and ("goal" not in note or stated(note["goal"]))
                and (note["gap"]!="answered" or note["fit"]=="same"), "Identify the scope and limit of each historical result.")
    return data,links


def records(ledger, bank, url, c, links, catalog):
    """Keep old and later stages side by side. Shared comparisons are not independent replications."""
    original = {e["id"]:e for a in ledger["articles"] for e in a["entries"]}
    updates = ledger["updates"]["entries"]
    quoted = " ".join(c["quote"].casefold().split())
    origin = url.split("#")[0].rstrip("/")
    anchors = {k:effect for k,u,q,effect in bank["sources"] if u==origin and q in quoted}
    found = set(anchors)
    if c.get("match"):
        found.add(c["match"])
    out = {}
    for ref in sorted(found|links.keys()):
        update, prior = updates.get(ref), original.get(ref)
        require(update or prior, "Use a registered evidence ID. A related phrase is only a search lead.")
        link = links.get(ref,{})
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
                    and update["source"].split("#")[0].rstrip("/")==origin
                    and goal in ("repair","task-pass","file-check","content") and c["evaluation"].get("primary")=="correctness"
                    and c["host"]["eligible"] and not c["host"].get("issues") and not c["host"]["activation_required"]
                    and c.get("condition_origin")=="Explicit" and effect and c.get("effect",effect)==effect
                    and c["kind"]==profile.get("kind") and c["instruction"].strip()==profile.get("instruction")
                    and r["coverage"] and c["evaluation"].get("population")==r["coverage"],
                    "This source, action, population or endpoint cannot settle the effect. "
                    "Check the published scope and original instruction or retain the history as partial evidence.")
    return out


def decide(c, evidence, data):
    role = c["host"]["role"]
    followup = role=="hypothesis" and any(v.get("treatment_ran") and v["fit"] in ("same","component")
                                          for v in evidence.values())
    if role not in ("research","context") and not followup:
        return "leave out" if role!="hold" else "clarify", role
    here = [v["gap"] for v in evidence.values() if v["fit"]=="same"]
    if "answered" in here:
        return ("review","check opportunity") if len(set(here))>1 else ("reuse","reuse")
    yes,no = (" ".join(data.get(k,"").casefold().split()) for k in ("if_yes","if_no"))
    if yes and yes==no:
        return "leave out","same choice"
    if not (yes and no):
        return "review","scout"
    if "rescore" in here:
        return "reuse first","rescore"
    stakes, frequency, room = (data.get(k,"unknown") for k in ("stakes","frequency","opportunity"))
    if room=="saturated":
        return "hold","ceiling"
    if stakes=="small" or frequency=="rare" and stakes=="material":
        return "deprioritize","low priority"
    if stakes=="unknown" or stakes!="severe" and frequency=="unknown":
        return "review","check stakes"
    if room=="unknown":
        return "review","check opportunity"
    return "investigate","investigate"


def assess(ledger, bank, url, c, catalog):
    data,links = value_facts(c)
    evidence = records(ledger,bank,url,c,links,catalog)
    verdict,reason = decide(c,evidence,data)
    spec,reading = c["evaluation"],c["host"]
    review = [k for k,r in evidence.items() if r["gap"]=="unchecked"]
    followup = reading["role"]=="hypothesis" and reason!="hypothesis"
    if followup:
        require(spec.get("primary") in METHOD and all(spec.get(k) for k in ("outcome","imitation","counterexample","harm")),
                "Separate a historical follow-up from the posted action and specify what would refute it.")
    same_source = sorted(k for k,r in ledger["updates"]["entries"].items() if k not in evidence
                         and r["source"].split("#")[0].rstrip("/")==url.split("#")[0].rstrip("/"))
    return dict(value=verdict,why=WHY[reason],rule=reason,source=reading["role"],change=reading["change"],
                same_source_leads=same_source,followup=followup,
                assumptions={k:data.get(k,"unknown") for k in VALUE},history=evidence,review_history=review,
                comparisons=sorted({v["comparison"] for v in evidence.values() if v.get("comparison")}),
                usage_groups=sorted({v[k] for v in evidence.values() for k in ("group","usage_id") if v.get(k)}),
                control_reuse="Check the original task, worker, settings, check and ledger before crediting any controls.",
                proposal=([CHANGE[reading["change"]],METHOD[spec["primary"]]] if reading["eligible"] or followup else []),
                basis=digest(data),status="no new experiment",effect="unmeasured",approved=False)


def constraints(row, fit):
    """A useful question can still lack an experiment. All blockers remain visible together."""
    reading,decision = row["admission"],row["research"]
    if decision["followup"]:
        decision["status"] = "separate historical follow-up"
        return ["reviewer question only, verify the primary source before selecting work"]
    if not reading["eligible"]:
        return ["no supported effect"]
    gaps = list(reading.get("issues",()))
    if decision["value"]!="investigate":
        gaps.append("review value" if decision["value"]=="review" else decision["value"])
    if decision["review_history"]:
        gaps.append("compare historical scope")
    if row.get("missing"):
        gaps.append("finish comparison")
    if reading.get("activation_required"):
        gaps.append("verify activation separately")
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


def explain(c, row):
    """Only an explicit private request may include plaintext excerpts and host reasoning."""
    spec = c["evaluation"]
    return dict(quote=c["quote"],condition=c["condition"],instruction=c["instruction"],
                host_reason=spec["reason"],design={k:v for k,v in spec.items() if k not in ("role","reason")},
                value_basis=c.get("value",{}),assessment=row["research"])
