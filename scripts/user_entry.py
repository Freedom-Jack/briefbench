"""Bench inside Brief. Inspect a source, compare selected techniques or review a change to Brief."""
from functools import partial
import argparse, hashlib, json, os, re, runpy, shlex, sys
from datetime import date
from importlib import resources
from pathlib import Path

from briefbench import admission, cli, experiment, log, maintenance, presets, quality, research, score, treatments
from briefbench.paired_session import digest
from briefbench.errors import BriefbenchError, require
from briefbench.redact import scrub, strip_controls

ROOT = Path(__file__).resolve().parents[1]
COPY = json.loads(resources.files("briefbench").joinpath("bench_text.json").read_bytes())
TEXT = COPY["entry"]
RULE = "Only when this condition holds ("
ASK = ("Approval", "Nothing runs until the user says yes to this exact scope, settings and usage.")
LOOKUP = "briefbench test --lookup -- "

def card(kind, subject, lines, **data):
    return dict(card=kind, subject=subject, lines=[[k, v] for k, v in lines if v], **data)

def verdict(key, why):
    return TEXT["verdicts"][key] + (f" ({why})" if key == "open" else "")

def tally(counts, show):
    return ", ".join(k.replace("_", " ") + " " + (f"{v[0]} of {v[1]}" if isinstance(v, list) else show(v)) for k, v in counts.items())

def source_notes(screen, root, receipt):
    article, notes = receipt["run"]["article"], {}
    home = log.data_dir(os.environ)/"bench"/"interactive"/(root+".article-"+article.get("comparison",article["candidate"])[:32])
    try:
        if not log.linked(home.parent) and home.is_dir():
            _, _, key, _ = screen["checked_article"](ROOT, home, article, notes=notes)
            if key==receipt["sha256"]:
                return " · ".join(k+" — "+", ".join(v) for k,v in notes.items()) or "No automated flags"
    except (BriefbenchError, OSError, ValueError, KeyError, TypeError):
        pass
    return "Receipt only. Check the original local ledgers before interpreting the grades."

def linked_review(screen, ref):
    """Only read back a pinned pair study. Never forward command-line options or print answer text."""
    try:
        path, home = (Path(ref[k]) for k in ("file","home"))
        require(all(p.is_absolute() and not log.linked(p) and not any((d/".git").exists() for d in (p.resolve(),*p.resolve().parents))
                    for p in (path,home)), "Use private files outside Git.")
        mode = argparse.Namespace(yes=False, account=False, approve=None, existing_credits=None,
                                  subscription_only=False, first_measurement=False)
        review = runpy.run_path(str(ROOT/"scripts/packet_reviewer.py"))["review_pairs"]
        request = screen["read_input"](path)
        if "receipt" in request:
            request = screen["saved_answers"](ROOT, request)
        result = review(request, dict(os.environ,BRIEFBENCH_HOME=str(home)), mode, COPY["answer_review"])
        require(not result["pending"] and result["approval"]==ref["approval"], "Study mismatch.")
        counts = result["counts"]
        return [("Blind review", " · ".join(f"{label} {counts[key]}" for key,label in
                (("1","original"),("2","advice"),("tie","tie"),("review","needs review")))),
                ("Reviewer",f"{result['model']} · {result['version']} · {result['cached']} cached · {result['known_tokens']:,} tokens"),
                ("Estimated credits",result["estimated_credits"] if result["estimated_credits"] is not None else "not applicable"),
                ("Review fingerprint",result["approval"])]
    except (BriefbenchError, OSError, ValueError, KeyError, AttributeError, TypeError):
        return [("Blind review","Unavailable or changed. Inspect the original private study. No new calls.")]

def saved_questions(key):
    """Only an explicit attribution or confirmed quotation may link a private reading to an old card."""
    home = log.data_dir(os.environ)
    found = []
    for path in sorted(home.glob("evaluation-*.json")):
        lock = path.stem.removeprefix("evaluation-")
        if len(lock)!=64:
            continue
        plan = quality.load(home,"evaluation",lock)
        for pick,row in plan.get("claims",{}).items():
            d = row.get("research",{})
            if key in d.get("history",{}):
                found.append(dict(lock=lock,pick=pick,value=d["value"],why=d["why"],layer=row.get("primary"),followup=d["followup"],
                                  status=d["status"],gap=d["blockers"],relation=d["history"][key]["fit"]))
    return found


def returns(screen, only=None):
    """Only a completed treatment for this source, wording and reviewed scope can supply a result."""
    bank, inbox = screen["coverage_bank"](), screen["exchange"](ROOT)
    runs = [r for r in inbox.receive(None, False)["runs"] if not r["simulated"]]
    found = {}
    for key,url,_,effect in bank["sources"]:
        if only and key!=only:
            continue
        scope = bank["active"].get(effect)
        instruction = bank["profiles"].get(scope,{}).get("instruction")
        hits = [r for r in runs if (a:=r["run"]["article"]) and scope and (a.get("scope"),a["source"])==(scope,digest(url))]
        if not hits:
            controls = [r for r in runs if r["study"]=="ordinary"
                        and r["run"].get("panel")==bank["profiles"].get(scope,{}).get("panel") and r["run"].get("panel")]
            if len(controls)==1:
                r = controls[0]
                found[key] = card("control",key,[("Source",url),("Status",f"Shared controls {r['state']} · treatment unverified"),
                    ("Controls",f"{r['own']['calls']} turns · {r['own']['known_tokens']:,} known tokens"),
                    ("Limits","Check eligibility in the original ledger. No paired result here."),("Receipt",r["sha256"])])
            continue
        if (len(hits)!=1 or hits[0]["state"]!="complete" or not instruction
                or hits[0]["run"]["article"]["candidate"]!=digest(instruction.casefold())):
            found[key] = card("review",key,[("Source",url),("Review","Check wording, scope and completion in bench receive."),
                                             ("Receipts",", ".join(r["sha256"] for r in hits))])
            continue
        r,level = hits[0],TEXT["stages"]["development_observation"]
        group = r["comparisons"]["advice vs A1"]
        counts = group["counts"]
        layers = group.get("layers")
        uncertain = layers and (not layers["complete"] or group["signal"] and layers["cautions"])
        outcome = ("review" if scope=="sources-1" or uncertain else "helped" if group["signal"] else
                   "worse" if counts.get("loss") and not counts.get("win") else "same")
        notes = source_notes(screen, inbox.base["name"], r) if scope=="sources-1" else None
        before,after = r["historical_shared"],r["own"]
        found[key] = card("result",key,[
            ("Result",key+" · "+instruction),("Source",url),("Verdict",verdict(outcome,"")),
            ("Review flags",notes), ("Counts"," · ".join(f"{k} {counts.get(k,0)}" for k in ("win","loss","both passed","both missed"))),
            ("Cases",screen["display"](group["cases"])),("Check","Original task completion" if layers else bank["profiles"][scope]["check"]),
            ("Layers",layers and f"{layers['assessed']}/{layers['planned']} assessed · {layers['advice']}"),
            ("Failed and excluded",f"{r['failed']} failed · {r['excluded']} excluded"),
            ("Signal",f"{group['applicable_wins']} target wins of {group['required']} required · "+("met" if group["signal"] else "not met")),
            ("Integrity",", ".join(group["integrity_flags"]) or "no flagged cases"),
            ("Usage",f"{after['known_tokens']:,} treatment tokens · {before['known_tokens']:,} shared control tokens"),
            ("Where",screen["display"](r["run"]["worker"])+" · "+scope),("Evidence",level),("Receipt",r["sha256"]),
            ("Limits",r["decision"]),("Public Brief","unchanged")], verdict=outcome,evidence=level)
    for key, row in screen.get("history_index",{}).items():
        if only and only!=key:
            continue
        if key in screen["published"]:
            found[key] = public(key,screen,screen["labels"])
        elif key not in screen["private"] and any(k==key for k,*_ in bank["sources"]):
            found.setdefault(key,card("search",key,[("Next",TEXT["plan"])]))
        item = found.setdefault(key,card("history",key,[("Status","Development record · no adoption")]))
        if update := screen.get("updates",{}).get(key):
            q = item["quality"] = quality.published(screen["quality"],screen["ledger"]["updates"],key)
            lines = [[q["date"]+" · "+k," · ".join(update[f])] for k,f in (("advice","topic"),(q["stage"],"note"))]
            if q["admission"]:
                lines.insert(0,["Current decision",q["admission"]["reason"]])
                for line in item["lines"]:
                    if line[0]=="Next" and line[1]==TEXT["plan"]:
                        line[1]="Check the original for a separate outcome before planning · zero calls"
            if tip:=q["practice"]:
                lines.append(["Practical advice"," · ".join(tip["text"])])
            if cost:=q["historical_usage"]:
                fees = f"{cost['tokens']:,} worker tokens" + (f" + {cost['review_tokens']:,} review" if "review_tokens" in cost else "")
                lines.append(["Group usage",f"{q['usage_group']} · {fees} · {cost['failed']} failed · count once"])
                if cost.get("detail"):
                    lines.append(["Shared cost"," · ".join(cost["detail"])])
            lines.extend([["Quality",q["next"]],["Daily Brief","Increment unmeasured · not adopted"],["Source",update["source"]]])
            item["lines"][:0] = lines
            scope = "Dated public snapshot. "
            if key not in screen["private"]:
                scope += "No local index entry here. Other handoffs may exist."
            else:
                scope += "Local notes are unverified. Check the decision and supporting files separately."
                if row.get("source") and research.source_key(row["source"])!=research.source_key(update["source"]):
                    scope += " Different source in the local index. Check for an ID conflict."
            item["lines"].append(["History scope",scope+" Check test --list-stops privately before considering a repeat."])
        item["lines"].extend([["Local · "+k,v] for k,v in row["notes"].items()])
        item["lines"].extend(linked_review(screen,row["review"]) if "review" in row else [])
        if only and (links:=saved_questions(key)):
            item["saved_questions"] = links
            for line in item["lines"]:
                if line[0] in ("Current decision","Quality","Next"):
                    label = {"Current decision":"original scope","Quality":"earlier advice","Next":"earlier next step"}[line[0]]
                    line[0] = (item.get("quality",{}).get("date") or "Earlier record")+" · "+label
            item["lines"][:0] = [["Saved question "+v["pick"]," · ".join([v["value"],v["layer"] or ("reviewer hypothesis" if v["followup"] else "no independent outcome"),
                v["status"],v["why"],*v["gap"],"plan "+v["lock"][:12]])] for v in links]
            item["lines"].append(["Next","Read the original with --review-file and --explain. A saved design is not a new result."])
    return found

def public(subject, screen, labels):
    ns = argparse.Namespace(subject=subject, history=True, skill=None, prompt_file=None, against=None, measure=None, coverage=None)
    r, show, want = screen["lookup"](ns, ROOT, labels, screen.get("ledger")), screen["display"], subject.upper()
    if "finding" not in r:
        found = {e["id"] for e in r.get("matches", [])}
        rows = [(e["id"], e["advice"] + " · " + verdict(TEXT["outcomes"].get(e["outcome"], "open"), e["outcome"])) for e in r.get("matches", [])]
        if want in r.get("planning_sources",{}):
            return returns(screen,want).get(want,card("search",subject,[("Next",TEXT["plan"])]))
        rows += [(x["id"], "related record") for x in r.get("related", []) if x["id"] not in found]
        terms = subject.casefold().split()
        rows += [(k, record_hint(screen,k)) for k,v in screen.get("history_index",{}).items() if terms and k not in found
                 and all(t in str([v["notes"],screen["updates"].get(k)]).casefold() for t in terms)]
        step = LOOKUP + "ID shows one result card" if rows else "no matching record"
        return card("search", subject, rows + [("Next", step)])
    c, usage, key, ident = r["comparison"], r["historical_usage"], TEXT["outcomes"].get(r["outcome"], "open"), r["target"].split()[0]
    level = TEXT["stages"].get(r["stage"], r["stage"])
    lost = [f"{show(c[k])} {k}" for k in ("failed", "excluded") if k in c] or [f"{show(u['excluded'])} excluded" for u in [usage] if u and "excluded" in u]
    return card("result", ident, [
        ("Snapshot",r["as_of"]+" · historical comparison"), ("Result", r["target"]), ("Verdict", verdict(key, r["outcome"])), ("Counts", tally(c["counts"], show) or "not measured"),
        ("Failed and excluded", " · ".join(lost) or "not recorded in the public summary"),
        ("Usage", f"{show(usage and usage['tokens'])} tokens · {usage['scope'] if usage else 'scope unknown'}"),
        ("Where", f"{show(c['host'])} · {show(c['model'])} · {show(c['effort'])} · snapshot {r['as_of']}"),
        ("Evidence", level), ("Applies when", r["condition"]), ("Limits", r["decision"]),
        ("Brief fit",r["fit"]), ("Public Brief", "adopted" if r["adopted"] else "not adopted"),
        ("Next", f"Inspect this snapshot with briefbench bench preview {ident} (zero calls)")],
        verdict=key, evidence=level)

def local(name, entries=None):
    exp, path = experiment.load(name, os.environ), log.data_dir(os.environ)/"log.jsonl"
    if entries is None:
        entries = log.read_entries(path) if path.exists() else []
    first = None
    if score.reviewed_study(exp):
        if exp.get("replicates"):
            first = experiment.load(exp["replicates"], os.environ)
        cli._reviewed_result(exp, first, entries, os.environ)
    s = score.summary(exp, entries, first=first)
    ties, stage = s["ties_by_kind"], exp.get("stage", "development")
    room = s["trials"] and (ties.get("both_passed") or 0) + (ties.get("both_acceptable") or 0) == s["trials"]
    key, level = "no-room" if room else TEXT["states"].get(s["verdict"]["state"], "open"), TEXT["stages"].get(stage, stage)
    reason, limits = s["verdict"]["state"], s["verdict"]["blocked_by"]
    if score.reviewed_study(exp) and s["brief"]["action"] == "hold":
        limits = s["brief"]["blocked_by"]
        if key == "helped":
            key, reason = "open", "comparison on hold"
    cost = ", ".join(f"{k} {v:+.0f}%" for k, v in (s["extra_cost_median_percent"] or {}).items() if v is not None)
    return card("result", name, [
        ("Result", f"{name} · {s['b']} against {s['a']}"), ("Verdict", verdict(key, reason)),
        ("Counts", f"{s['b']} won {s['wins_b']} · {s['a']} won {s['wins_a']} · ties {s['ties']}" + "".join(
            f" · {label} {ties[k]}" for k, label in score.TIE_KINDS.items() if ties.get(k))),
        ("Failed and excluded", f"{s['failed']['trials']} failed, {s['failed']['rerun']} rerun · {s['excluded']} excluded"),
        ("Extra cost", cost and f"median {cost} against your {s['cap_percent']:g}% cap"),
        ("Where", " · ".join(str(s["worker"].get(k) or "unknown") for k in ("agent", "model", "version")) + f" · from {exp.get('created', '')[:10]}"),
        ("Evidence", level), ("Limits", "; ".join(limits) or key == "same" and "No large effect was found, which is not proof that there is none."),
        ("Next", f"Inspect the frozen decision with briefbench score {name}")],
        verdict=key, evidence=level)

def material(args, screen, labels, skill=None, prompt=None):
    ns = argparse.Namespace(subject=None, history=False, skill=skill, prompt_file=prompt, against=args.against,
                            measure=args.measure, as_snippet=args.as_snippet, coverage=None)
    r = screen["lookup"](ns, ROOT, labels, screen.get("ledger"))
    target, step = r["target"], r["decision"]
    if r["next_action"] == "review_plan":
        spec = f"{r['treatment']}:{skill or prompt}"
        step = f"briefbench init NAME --a original --b {shlex.quote(spec)} · review settings before freezing"
    names = {"control": "comparator", "measure": "success check"}
    similar = [] if skill else [h["id"] for h in maintenance.search(screen["read_input"](prompt, binary=True).decode(errors="replace"), 4, root=ROOT)]
    return card("test", str(skill or prompt), [
        ("Detected", target["kind"] + (", advice appended to the plain prompt" if args.as_snippet else "")),
        ("Change", f"{target.get('version') or 'unversioned'} · SHA-256 {target['sha256'][:12]}"),
        ("Similar records", similar and ", ".join(similar) + " · if one is the same advice, " + LOOKUP + "ID shows its result first"),
        ("Comparator", r["control"] or "needed"), ("Tasks", "your own repository tasks, each with a goal and a check"),
        ("Check", r["measure"] or "needed"),
        ("Usage", f"Default checkpoints at {experiment.RULE['first']} and {experiment.RULE['second']} decisive pairs. Ties, failures and rewrites can add calls."),
        ("Missing", ", ".join(names[k] for k in r["missing"])),
        ("Next", step), ASK], **r)

def record_hint(screen,key):
    return ("private record" if key in screen["private"] else "public record")+" · "+LOOKUP+shlex.quote(key)

def explain_lines(pick, detail, *, reported=False):
    """Show the decision before identifiers. Never expose passages without --explain."""
    d,why,spec = detail["assessment"],detail["value_basis"],detail["design"]
    rows = [("Source context",text) for text in detail.get("source_context",[])]
    rows += [(f"Question {pick}",detail["quote"]),("Worth testing",d["value"]+" · "+d["why"]),("Reading",detail["host_reason"]),
            ("Decision basis",why.get("reason")),("If it helps",why.get("if_yes")),("Otherwise",why.get("if_no")),
            ("Stage",None if reported else d["status"]+" · planning supplied no new results")]
    if choice:=detail.get("filter"):
        rows += [("Origin",choice["origin"]),("Why this classification",choice["reason"]),
                 ("Product category",choice.get("category")),("Requires",choice.get("requires")),
                 ("Proposed outcome",choice.get("outcome")),("Possible harm",choice.get("harm")),("Revisit if",choice.get("reopen")),
                 ("Unchanged task",choice.get("fixed")),("Ordinary alternative",choice.get("ordinary")),
                 ("Proposed check",choice.get("measure")),("Why one answer applies",choice.get("shared"))]
        rows.extend(("Other source step",part) for part in choice.get("parts",[]))
        if check:=choice.get("check"):
            rows += [("Inspect",check["seek"]),("What would change the decision",check["flip"])]
            if "direction" in check:
                rows.append(("If observed",check["direction"]))
        if found:=choice.get("finding"):
            rows += [("Evidence location",found["ref"]),("What was found",found["fact"]),("Limit",found["limit"])]
        if gap:=choice.get("gap"):
            rows += [("Unresolved constraint",gap["kind"]),("What could resolve it",gap["resume"])]
        if "stop" in choice:
            rows.append(("Why stop",choice["stop"]))
    if ground:=why.get("ground"):
        rows += [("Why this work",ground["link"]),("What could go wrong",ground["against"])]
    if note:=detail.get("submitted_decision"):
        if d.get("investment",{}).get("reason"):
            rows.append(("Decision after checking the work",note["reason"]))
            if note["path"]=="compare":
                if validation:=note.get("validation"):
                    rows += [("Source check",validation["context"]),("Equivalent result",validation["equivalent"])]
                rows += [("Original evidence gap" if reported else "Evidence still needed",note["gap"]),("What the tasks measure",note["fit"]),
                         ("What remains unknown",note["limit"]),("Before the comparison",note.get("expectation"))]
        else:
            rows.append(("Earlier decision","Does not apply to the current comparison. Review the work again."))
    for ref,r in d["history"].items():
        if r.get("finding"):
            rows.append((f"Earlier comparison {ref}",r["finding"]))
        if r.get("latest"):
            rows.append((f"Record {ref} · "+r["date"]," · ".join(r["latest"])))
        rows.append(("What carries over",why.get("history",{}).get(ref,{}).get("reason") or "Check historical scope first."))
    if d["proposal"] or detail.get("filter") and (detail.get("source_condition") or detail["condition"]!="unspecified"):
        rows.extend([("Source condition",detail.get("source_condition") or ("Unspecified" if d.get("new_population") else detail["condition"])),
                     ("Proposed extrapolation",detail["condition"] if detail["condition"]!="unspecified" and d.get("new_population") else None)])
    if d["proposal"]:
        rows.extend([("Source basis",spec.get("basis")),("Primary measure",spec.get("primary")),("Outcome",spec.get("outcome")),("Proposed change",detail["instruction"])])
        for key,label in (("ordinary","Ordinary comparison"),("population","Where"),("signal","When"),("unit","Count once per"),
                          ("until","Endpoint"),("measure","How to judge"),("observer","Who checks"),("minimum","Meaningful gain"),
                          ("counterexample","Alternative success"),("imitation","Looks compliant but fails"),
                          ("harm","Main risk"),("resources","Resources"),("stop","Stop rule")):
            rows.append((label,spec.get(key)))
        if not reported and d.get("next")!="close":
            rows.append(("Before spending"," · ".join(d["blockers"]) or "Check controls, human review and budget. Approval still required."))
    return rows


def article_info(screen, subject, url, *options):
    args = [subject, *options, *(["--source-url", url] if url else [])]
    return screen["screen"](argparse.ArgumentParser(allow_abbrev=False), args, ROOT, from_article=True, inspect=True)


def article_choices(selection, report):
    """Preserve the original pick numbers across filtering, optional comparison and user choice."""
    picks = [int(k) for k,item in selection["items"].items()
             if item.get("origin") in ("taught","shown") and item.get("category") in (*admission.CORE,"runtime")]
    results = []
    for number in picks:
        row = (report or {}).get("claims",{}).get(str(number))
        if row and row.get("planned"):
            results.append(dict(pick=number,**{k:row[k] for k in ("assessed","planned","complete","advice","harm")}))
    question = ("Which numbers would you like Brief to keep, if any?" if report else
                "Which numbers should Brief keep directly, and which would you like to compare first? You can skip either.")
    return dict(picks=picks,results=results,ask=question if picks else None,saved=False)

def article(subject, url, screen, *options):
    info = article_info(screen,subject,url,*options)
    if (review:=info.get("source_review")) and "paragraphs" in review:
        return card("test","read original",[("Source",review["source"]),("Paragraphs",str(len(review["paragraphs"]))),
                    ("Read",review["task"]),("Next",info["next"])],source_review=review,**quality.BOUNDARY)
    rows = [(k, "public record · " + LOOKUP + shlex.quote(k)) for k in info.get("registered", {})]
    if info.get("unreviewed"):
        rows.append(("Inventory","Legacy pattern diagnostics only. Read the complete original before deciding what to compare."))
    if review:
        if scope:=review.get("filtering",{}).get("scope"):
            rows.append(("Host reading",f"{scope} · {len(review['decisions'])} considered · {review['assigned']} cited paragraphs · no full audit"))
        else:
            rows.append(("Host reading",f"{len(review['decisions'])} claims · {review['assigned']} assigned paragraphs · {review['skipped']} skipped with reasons"))
        if priorities:=info.get("priorities"):
            for step in priorities["work"]:
                if step["pick"] in priorities["first"]:
                    rows.append((("Requested " if scope=="named" else "Investigate ")+step["pick"],step["inspect"]))
        if (look:=info.get("second_look")) and look["suggested"]:
            picks = [p["pick"] for group in look["actions"].values() for p in group["inspect"]]
            omitted = [f"{a}–{b}" for group in look["inspect_omissions"] for a,b in group["spans"]]
            rows.append(("Before closing",look["scope"]+" "+look["next"]))
            if picks:
                rows.append(("Other possible actions","Review picks "+", ".join(picks)))
            if omitted:
                rows.append(("Skipped material","Read the source at "+", ".join(omitted)))
            if look.get("adjacent"):
                rows.append(("Read together",", ".join(f"{a}–{b}" for (a,_),(_,b) in look["adjacent"])))
        for change in review.get("changes",{}).get("review_changes",[]):
            rows.append(("Question changed",f"Earlier {change['before']} to current {change['after']} · "
                         +", ".join(change["fields"])+". Keep the earlier question open unless separately settled."))
        for link in review.get("changes",{}).get("linked_questions",[]):
            rows.append(("Related question",f"Earlier {link['before']} to current {link['after']} · separate decision"))
        if review.get("unassigned"):
            rows.append(("Unreviewed passages","Check source offsets "+", ".join(f"{a}–{b}" for a,b in review["unassigned"])))
    leads = info.get("source_history",{})
    same = [k for k in screen["private"] if research.source_key(screen["history_index"][k].get("source"))==info["origin"]]
    keys = dict.fromkeys([*info.get("coverage",{}),*leads.get("entries",{}),*same])
    rows += [(k,record_hint(screen,k)) for k in keys if k not in info["registered"]]
    rows += [("Related receipt",r["sha256"]+" · check wording and scope") for r in info.get("returned",[]) if not r["simulated"]]
    if info.get("explanations"):
        rows = [(k,v) for k,v in rows if k in ("Host reading","Unreviewed passages","Related receipt","Question changed","Related question")]
    if leads:
        rows.append(("Public history",(", ".join(leads["entries"]) or "none here")+" · "+leads["scope"]))
    if snapshots:=info.get("retained"):
        rows.append(("Earlier evidence",snapshots["scope"]))
        if snapshots["unreadable"]:
            rows.append(("Unverified evidence",f"{snapshots['unreadable']} records could not be verified. Check the originals."))
        for key,record in snapshots["records"].items():
            for pick,claim in record["claims"].items():
                observed = claim["target_quality_observed"]
                quality_state = "unknown" if observed is None else "observed" if observed else "unobserved"
                paired = "unknown" if claim["paired"] is None else claim["paired"]
                rows.append(("Retained "+pick,f"{key} · {record['origin']} · {record['kind']} · "
                             f"{claim['jobs']['ordinary']} ordinary and {claim['jobs']['advice']} advice records · "
                             f"{paired} assessed pairs · target quality {quality_state} · "
                             f"{claim['harms']} harms · {claim['limitations']} limitations"))
    heading = []
    folded = set()
    if info.get("source_intent"):
        heading.append(("What the source teaches",info["source_intent"]))
    if selection:=info.get("selection"):
        for group,label in (("core","Core shortlist"),("runtime","Runtime suggestions")):
            heading.append((label,", ".join(selection[group]) or "none"))
            for k in selection[group]:
                item = selection["items"][k]
                heading.append(("Pick "+k,item["category"]+" · "+item["next"]))
        if selection["separate"]:
            heading.append(("Separate research",", ".join(selection["separate"])))
            heading.append(("Scope",research.WHY["separate"]))
        if selection["identified"]:
            heading.append(("Source actions",", ".join(selection["identified"])))
        if selection["pending"]:
            heading.append(("Still filtering",", ".join(selection["pending"])))
        if scope=="scan" and not info.get("explanations") and "report" not in info:
            other = {}
            for k,item in selection["items"].items():
                if item["state"] in ("outside","task","opposed","background","new","park","stop"):
                    other.setdefault(item["state"],[]).append(k)
                    folded.add(k)
            if other:
                heading.extend(("Other passages · "+state,", ".join(keys)) for state,keys in other.items())
                heading.append(("Details","Use --explain privately to inspect original conditions and decisions."))
        for link in info.get("source_relations",[]):
            rows.append((link["kind"].title()+" "+", ".join(map(str,link["picks"])),link["reason"]))
        if requests:=selection.get("requested"):
            heading.append(("Named coverage",requests["coverage"]))
            for i,keys in enumerate(requests["answers"],1):
                status = " · "+requests["status"][i-1]
                label = info["requested"][i-1]+" · " if "requested" in info else ""
                heading.append((f"Request {i}",label+(", ".join(keys)+status if keys else "unassigned")))
    if history:=info.get("local_history"):
        reuse = runpy.run_path(str(ROOT/"scripts/reuse.py"))
        rows = reuse["advice_lines"](info.get("practice",{}))+rows+reuse["lines"](history)
    reported = "report" in info
    rows = heading+rows
    for c in info.get("candidates", []):
        if str(c["pick"]) in folded:
            continue
        decision = info.get("evaluation",{}).get("claims",{}).get(str(c["pick"]),{})
        note = c.get("admission") or decision.get("admission") or {}
        compact = (not reported and not info.get("explanations") and
                   decision.get("research",{}).get("rule") in ("outline","separate"))
        if decision:
            # Older evaluation drafts name the intervention only on the candidate.
            note_text = [note.get("change",c["kind"]),c["disposition"]]
            if c.get("related") and not compact:
                note_text.append("check history " + ", ".join(c["related"][:12 if review else 4]))
        else:
            note_text = [note["role"],note["change"],note["reason"]] if note else [c["disposition"]]
        if note.get("locations"):
            note_text.append("source offsets " + ", ".join(f"{a}–{b}" for a,b in note["locations"]))
        if note.get("eligible") and c.get("quality"):
            note_text.append(c["quality"])
        if c.get("previous"):
            note_text.append(f"same reviewed claim in {len(c['previous'])} prior revision(s)")
        detail = info.get("explanations",{}).get(str(c["pick"]))
        if detail:
            rows.extend(explain_lines(c["pick"],detail,reported=reported))
        else:
            rows.append((f"Candidate {c['pick']}", c["kind"] if reported else " · ".join(dict.fromkeys(note_text))))
        if d:=decision.get("research"):
            if choice:=note.get("filter"):
                rows.append(("Filtering",choice["origin"]+" · "+choice["stage"]+
                             (" · "+choice["category"] if "category" in choice else "")+
                             (" · unresolved "+choice["gap"] if "gap" in choice else "")+
                             (" · host finding, verify scope" if choice["finding"] else "")))
                leads = info.get("evidence_leads",{}).get("picks",{}).get(str(c["pick"]),{})
                if compact and leads:
                    rows.append(("History","Use --explain privately to check possible matches."))
                for key,v in ({} if compact else leads).items():
                    rows.append(("Possible lead "+key,v["stage"]+" · "+v["topic"][0]+" · verify scope"))
                for key,v in info.get("evidence_leads",{}).get("reconsider",{}).get(str(c["pick"]),{}).items():
                    rows.append(("Check the dismissal "+key,v["stage"]+" · "+v["topic"][0]+" · no transfer assumed"))
            if d.get("attribution")=="hypothesis":
                rows.append(("Attribution","Reviewer prediction only. The source supplied the action."))
            if d.get("new_population") and d["proposal"]:
                rows.append(("Scope","Exploratory population. Do not attribute this setting to the author."))
            if w:=d.get("ground"):
                rows.append(("Work example"," · ".join(v for v in (w["work"],w.get("task"),w.get("metric"),w["evidence"],"frequency unknown") if v)))
                rows.append(("Limit",w.get("limit")))
            if s:=d.get("sensitivity"):
                rows.append(("Hypothetical only",f"Always apply · {s['choice']} · break-even share {s['break_even']:.1%} · net {s['net']} {s['unit']}"))
                for case in s.get("screen",{}).get("bounds",[]):
                    rows.append(("If targeted",f"Assumed share {case['share']:.1%} · missed {case['missed']:.1%} · "
                                 f"false triggers {case['misfire']:.1%} of all tasks · net {case['net']['targeted']:.3g} {s['unit']}"))
            if reported:
                continue
            if decision_note:=info.get("practice",{}).get(str(c["pick"])):
                rows.append(("Research choice",decision_note["action"]))
            elif d.get("next"):
                rows.append(("Next step",selection["items"][str(c["pick"])]["next"] if selection else d["next"]))
            if not detail and (not compact or d["history"]):
                rows.extend([("Worth testing",d["value"]+" · "+d["why"]),("Stage",d["status"]+" · planning supplied no new results"),
                             ("Proposed method"," ".join(d["proposal"]))])
                if d.get("next")!="close":
                    rows.append(("Before spending"," · ".join(d["blockers"])))
                for ref,r in d["history"].items():
                    rows.append(("History "+ref," · ".join(s for s in (r["fit"],r["gap"],r.get("comparison"),
                                 r.get("finding")," ".join(r.get("latest",()))) if s)))
            if d.get("deferred"):
                rows.append(("New model calls","0 for this step"))
            elif decision.get("cases"):
                rows.append(("What the panel checks",d["check"]))
                if d.get("delivery"):
                    rows.append(("Requester",d["delivery"]))
                if u:=d.get("controls_only"):
                    rows.append(("Ordinary first",f"{u['assignments']} assignments · up to {u['max_new_calls']} turns · "
                                 f"{u['new_tokens']:,} reserved tokens before control reuse"))
                if load:=d.get("review_load"):
                    rows.append(("Reading budget",f"{load['qualification']} for qualification + {load['final']} final "
                                 +load["unit"]+" · time unknown"))
                for issue in d.get("budget_risks",[]):
                    rows.append(("Budget",issue))
                if cost:=d.get("startup"):
                    rows.append(("Full control pool",f"{len(d['extra_controls'])} additional ordinary tasks · "
                                 f"{cost['new_tokens']:,} estimated tokens with the treatment if starting cold"))
                if use:=d.get("use_plan"):
                    rows.append(("Downstream work",f"{use['observations']} observations · {use['per_answer']} per answer · "
                                 f"{use['method']} ({use['scale']}) · time and review calls extra"))
                if "incremental" in d and d["incremental"]!=d["cold"]:
                    add = d["incremental"]
                    rows.append(("Added to article",f"{add['assignments']} assignments · up to {add['max_new_calls']} turns · "
                                 f"{add['new_tokens']:,} reserved tokens with shared controls"))
                rows += [("Targets",", ".join(d["targets"])),("Guards",", ".join(d["guards"]))]
                if not decision_note and not d["blockers"]:
                    rows.append(("Batch",f"Use briefbench bench article with --save, then replace --save with --pick {c['pick']} --plan."))
                if not decision_note and decision.get("assemble") and str(c["pick"]) in info["prepare_picks"]:
                    rows.append(("Full batch",f"Use briefbench bench article with --save, then replace --save with --pick {c['pick']} --plan --prepare to build all inputs locally."))
                if decision.get("mode")=="blind":
                    rows.append(("Review","Two readers in opposite orders. Qualify the ordinary side first. Reading cost is separate."))
    for panel,estimate in info.get("diagnostic_estimates",{}).items():
        rows.append(("Diagnostic "+panel,quality.estimate_note(estimate)))
    if plan := info.get("evaluation"):
        for name,panel in plan.get("panels",{}).items():
            if pairs:=panel.get("inspect_overlap"):
                rows.append(("Check overlap",f"{name} · {sum(map(len,pairs.values()))} pairs share terms or values. "
                             "Review the inputs before counting independent work. See inspect_overlap in --summary --json."))
        if plan.get("editions") and plan["cold"]["assignments"]:
            edition = plan["editions"][-1]
            rows.append(("Shared bank", f"{edition['version']} · {len(edition['core'])} core · {len(edition['specialist'])} specialist"))
        if report := info.get("report"):
            rows.append(("Evidence", f"{report['kind']} · {report['reported']}/{report['assignments']} assignments reported · effectiveness unassessed · Brief increment unmeasured"))
            if missing:=report.get("missing_artifacts"):
                rows.append(("Missing artifacts",f"{len(missing)} labels held · replace those returns with source answers or project files"))
            if w:=report.get("work_review"):
                rows.append(("Product readings",f"{w['tickets']} tickets · {w['controls']} checks · {w['conflicts']} conflicts · "
                             f"{w['minutes'] if w['minutes'] is not None else 'unknown'} reader minutes"))
            if audit:=report.get("review_audit"):
                uncertain = sum(bool(r.get("check_pending")) and r["verdict"]!="harm" for r in report.get("grading",{}).values())
                if uncertain:
                    rows.append(("Unclassified wording",f"{uncertain} products need checks for acceptable alternatives and potential harm. Pause new calls."))
                if report["review_pending"]>uncertain:
                    next_step = ("inspect the recorded disagreements and checks" if audit["readers"] else
                                 "use --blind-output with bench article --observations" if audit["tickets"] else
                                 "review the missing controls before export")
                    rows.append(("Blind review",f"{report['review_pending']-uncertain} unresolved answers · {next_step}"))
                if audit.get("uncovered"):
                    rows.append(("Calibration gap",f"{audit['uncovered']} without comparable controls · kept open outside the packet"))
                if audit["tickets"]:
                    rows.append(("Reading load",f"{audit['answer_characters']} answer characters and {audit['control_characters']} control characters per reader"))
                if audit.get("unconfirmed_failures"):
                    rows.append(("Open objections",f"{audit['unconfirmed_failures']} without a common factual discrepancy · inspect the original reasoning"))
                rows.append(("Reading checks",f"{audit['controls']} controls in {audit['tickets']} tickets · "
                             f"{audit.get('missed','unknown')} controls missed · {audit.get('fact_conflicts','unknown')} fact conflicts"
                             f" · {report['review_minutes']} review minutes"))
            rows.append(("Shared cost", " · ".join(f"{v if v is not None else 'unknown'} {k}" for k,v in report["cost"].items())))
        for pick, result in info.get("report",{}).get("claims",{}).items():
            if c:=result.get("conclusion"):
                after = c.get("review",{})
                if "label" in after:
                    rows += [("Recommendation "+pick,after["label"]),("When",after.get("condition")),
                             ("Reason",after.get("reason")),("Evidence "+pick,c["basis"])]
                    if "reason" not in after:
                        rows.append(("Details","Use --explain privately to see the reason and any conditions."))
                else:
                    rows.append(("Decision "+pick,c["basis"]+" · "+c["action"]))
                    if after:
                        rows.append(("Host review "+pick,after["next"]))
                for name,pair in after.get("forecasts",{}).items():
                    rows.append(("Prediction · "+name, f"{pair['expected']} → {pair['observed'] or 'unresolved'} · {pair['delivery']}"))
                if c.get("measurement_limit"):
                    rows.append(("Check",c["measurement_limit"]))
                if c.get("unrelated_wins") or c.get("other_facts_lost"):
                    rows.append(("Other changes",f"{c['unrelated_wins']} delivery wins outside the measure · "
                                 f"{c['other_facts_lost']} previously correct facts lost"))
            rows.append(("Result " + pick, "{assessed}/{planned} assessed · complete {complete} · {advice} · inclusion {inclusion}".format(**result)))
            gains = result["target_gains"]
            rows.append(("Primary", f"{result['primary']} · target observations {result['target_observations']}/{result['target_planned']} · "
                         f"target gains {gains if gains is not None else 'unresolved'} · ordinary at correctness ceiling {result['correctness_ceiling']}"))
            rows.append(("Correctness", tally(result["correctness"], str)))
            for arm, counts in result["arms"].items():
                rows.append((arm.title(), tally(counts, str)))
            rows.append(("Quality", tally(result["quality"], str)))
            rows.append(("Use", tally(result["use"], str)))
            for group,s in result.get("strata",{}).items():
                rows.append((group,f"{s['assessed']}/{s['planned']} assessed · "+tally(s[result["primary"]],str)))
            if result["use_checks"]:
                rows.append(("Use thresholds",tally(result["use_checks"], str)))
            if gaps := [k for k,r in result["cases"].items() if not r["assessed"]]:
                rows.append(("Missing evidence", ", ".join(gaps)))
            if len(result["cautions"])>1:
                rows.append(("Limits", " · ".join("observations incomplete" if reason=="complete missing observations"
                                                  else reason for reason in result["cautions"][1:])))
            if result["routing"]:
                rows.append(("Routing", tally(result["routing"], str)))
            if result["usage_change"]:
                rows.append(("Advice minus ordinary", ", ".join(map(str, result["usage_change"])) + " " + (result["use_scale"] or "unspecified units")))
            if result.get("burden"):
                rows.append(("All attempts",screen["display"](result["burden"])))
                if (extra:=result["tradeoff"]["extra_correct"]) is not None:
                    rows.append(("Correct deliveries",f"{extra:+d} · advice minus ordinary across assigned pairs"))
                if ratio:=result["tradeoff"]["equal_cost_rate_ratio"]:
                    rows.append(("Token price sensitivity",f"Equal cost per correct delivery if ordinary tokens cost {ratio:.3g}× advice tokens. Actual subscription change unknown."))
            if result["harm"]:
                rows.append(("Harm", ", ".join(result["harm"])))
        if not reported:
            rows += [("Additional evaluation work" if info.get("diagnostic_estimates") else "Cold estimate", "{assignments} assignments · up to {max_new_calls} turns · {new_tokens:,} tokens".format(**plan["cold"]))]
        choices = article_choices(selection,info.get("report")) if selection else None
        if choices and choices["picks"]:
            rows.append(("Techniques",", ".join(map(str,choices["picks"]))))
            rows.append(("Your choice",choices["ask"]))
        return card("test", "offline evaluation", [*rows, ("Next",info["next"])], lock=info["lock"],
                    **({"choices":choices} if choices else {}),
                    **({"research":{k:v["research"] for k,v in plan["claims"].items()}} if review else {}),
                    **{k:info[k] for k in ("source_history","local_history","practice","selection","retained") if k in info},
                    **({"explanations":info["explanations"]} if info.get("explanations") else {}), **quality.BOUNDARY)
    if "intake" in info and not url:
        return card("test","source review",[("Detected","article"),*rows,("Next",info["next"])],**quality.BOUNDARY)
    step = info["next"] if url else "Check matching IDs first. For a new passage use a private file outside Git · briefbench test FILE --source-url " + shlex.quote(subject)
    return card("test", url or subject, [("Detected", "article"), *rows, ("Next", step), ASK],
                **({"source_history":leads} if leads else {}))

def compose(screen, base, rules):
    for r in rules:
        base = screen["increment"](base, r["rule"], r["id"], "kept")
        require(base, f"Cannot add {r['id']}: a duplicate, a layout mismatch or the 150-line limit.")
    return base

def kept(screen, home):
    path = home/"brief-kept.json"
    if not os.path.lexists(path):
        return None
    try:
        r = screen["read_input"](path)
        if r.get("format")==2:
            verified = treatments._preference_files(path)
            require(treatments.files_sha256(verified)==r["candidate"], "Saved choices changed. Review again.")
            return r
        files = compose(screen, {k:v.encode() for k,v in r["base"].items()}, r["rules"])
        require(r["format"]==1 and treatments.files_sha256(files)==r["candidate"], "Kept rules changed. Inspect your private record.")
        return r
    except (TypeError, KeyError, AttributeError):
        raise BriefbenchError("Invalid private rule record. Preserve the original.") from None

def experiments(home):
    return sorted(p.stem for p in (home/"experiments").glob("*.json")) if (home/"experiments").is_dir() else []

def displayable(text):
    require(strip_controls(scrub(text, presets.secret_values(os.environ))) == text,
            "Cannot show this text exactly. Remove secrets or control characters before review.")
    return text

def handoff(key):
    """Return the verified snapshot itself. Never resolve a second copy by name or version."""
    selected = treatments.select_daily(ROOT, os.environ)
    require(selected.source == "private" and selected.private_sha256 == key,
            "This comparison snapshot no longer matches the approved record.")
    raw = treatments.preference_text(selected.files)
    return card("handoff", None, [("Private folder", str(selected.path)), ("Package SHA-256", key),
        ("Scope", "Use only for this explicit invocation. Native activation unknown. No installation changed."),
        ("SKILL.md", displayable(raw.decode()))], sha256=key, skill_sha256=hashlib.sha256(raw).hexdigest(),
        activation="unknown", model_calls=0, approved=False)

def status(screen, saved=None, reported=None):
    home = log.data_dir(os.environ)
    d = None
    try:
        d = screen["daily"](ROOT, None, reported)
        if d["sha256"]:
            brief = f"{d['source']} · {d['version'] or 'unknown version'} · SHA-256 {d['sha256'][:12]} · " + (
                "same as this checkout" if d["matches_checkout"] else "differs from this checkout")
        else:
            brief = "No selection. Inspect bench preview --daily and specify --brief-dir FOLDER."
        copies = ", ".join(f"{name} ({value[:12] if value else 'unverified'})"
                           for name,value in d["installation_sha256"].items()) or "none in the personal skill folders"
    except BriefbenchError as e:
        if reported:
            raise
        brief, copies = f"cannot read it safely: {e}", "unknown"
    rules = []
    private = d and d["private_sha256"]
    record = kept(screen, home)
    stored = (record or {}).get("rules", [])
    chosen = [r for r in stored if r.get("kind")!="start"]
    start = (record or {}).get("start","blank" if len(chosen)!=len(stored) else "public")
    for r in chosen:
        rules.append((f"Kept {r['id']}", f"Personal {r.get('kind','wording')} untested · kept {r['kept']}"))
        rules.append((f"Source {r['id']}", f"{TEXT['verdicts'][r['verdict']]} · {r['evidence']}"))
    names = [k for k,c in (saved or returns(screen)).items() if k in screen["private"] or c["card"] in ("control","review") or
             c["card"]=="result" and k not in screen["published"]] + experiments(home)
    evidence = dict(private_package="unverified" if d is None else "verified" if private else "absent",
                    kept_rules=len(chosen),start=start,
                    matches_record=bool(private and record["candidate"]==private) if record and d else None,
                    comparison_increment=None,ordinary_invocation=None,exception=None,undo=None,reload=None)
    ready = d and d["sha256"] and (not record or evidence["matches_record"])
    return card("status", None, [("Brief", f"{len(chosen)} chosen · {start} starting point" if ready else
                                  "Check the saved choices and installation before making changes."),
                                 ("Inspected folder", reported and brief), ("Installations", reported and copies),
                                 ("Usage evidence", "A saved choice does not prove that a model used it."),
                                 ("Comparison", reported and "Use --b skill:<folder> with the specified folder."),
                                 ("Match", reported and d["matches_private"] and "Same private package on disk. Session contents unknown."),
                                 ("Mismatch", d and d["matches_private"] is False and "The specified folder differs from the saved comparison."),
                                 ("Kept record", record and record["candidate"] != private and
                                  "Separate from the selected package. Inspect before changing rules."),
                                 *rules, ("Kept rules", not rules and "none"),
                                 ("Local results", names and ", ".join(names) + " · briefbench score NAME" or "none yet"),
                                 ("Public results", LOOKUP + 'ID or "search words"'),
                                 ("Daily use", ready and "Call Brief as usual. It applies the choices that fit this request.")],
                brief=d,daily_evidence=evidence)

def standing(ident, screen, labels):
    """The verdict and evidence at keep time come from the record, never from the caller."""
    try:
        c = local(ident) if ident in experiments(log.data_dir(os.environ)) else public(ident, screen, labels)
    except BriefbenchError:
        c = {}
    return (c["verdict"], c["evidence"]) if c.get("card") == "result" else ("open", TEXT["stages"]["habit"])

def personal_rule(args, screen):
    require(args.rule, "--keep needs --rule FILE or --rule - for stdin.")
    if args.rule == Path("-"):
        text = sys.stdin.read(4097)
    else:
        require(not any(os.path.lexists(p/".git") for p in args.rule.resolve().parents),
                "Keep personal rules outside Git.")
        text = screen["read_input"](args.rule, binary=True).decode(errors="replace")
    lines = text.splitlines()
    require("�" not in text and "\0" not in text and len(text)<=4096 and all(s.strip() for s in lines),
            "Use nonempty UTF-8 lines for the rule.")
    if not args.kind:
        text = text.strip()
        condition, _, instruction = text.removeprefix(RULE).partition("), apply this advice. ")
        require(len(lines)==1 and text.startswith(RULE) and condition.strip() and instruction.strip() and len(text)<=2048,
                f"Write one conditional rule as '{RULE}condition), apply this advice. Instruction'.")
        return text
    require(len(lines)==3, "Supply exactly three lines: when to use it, when to stay silent, and the advice.")
    when, skip, advice = map(str.strip, lines)
    guard = (f"Use only when ({when}) is clear from the request and available context. "
             f"Stay silent if ({skip}) or if uncertain or conflicting. Preserve current requirements, scope and authority. ")
    if args.kind == "wording":
        action = "Personal prompt wording only. Honor the following preference without adding work or permissions."
    else:
        action = (f"Optional {args.kind} suggestion only. Verify availability and any syntax from current host context. "
                  "If verified and the requested format allows, offer one short note outside the prompt. "
                  "Never insert it into the task, switch settings or modes, call tools, run it or grant permission. "
                  "Leave the action to separate user or host approval. Suggested note only.")
    rule = f"{guard}{action} {json.dumps(advice, ensure_ascii=False)}"
    require(len(rule)<=2048, "Shorten the rule to fit 2,048 characters including its boundaries.")
    return rule

def change(args, screen, labels):
    require(args.yes != args.preview and (args.expect is None or args.yes),
            "Use --preview first. Only after agreement use --yes instead.")
    current = treatments.daily_base(ROOT, os.environ, args.brief_dir)
    before = treatments.files_sha256(current)
    home = log.data_dir(os.environ)
    record = kept(screen, home)
    require(not record or before == record["candidate"],
            "The saved choices changed outside keep and undo. Inspect the record before changing it.")
    base, rules = ({k: v.encode() for k, v in record["base"].items()}, record["rules"]) if record else (current, [])
    base = treatments.manual_files(ROOT/"skills/brief") if args.rebase else base
    require(base, "This Brief is not a supported manual package, so kept rules cannot be added to it.")
    item = None
    if args.keep:
        require(args.keep!="brief-start-blank" and not re.fullmatch(r"tip-[a-f0-9]{16}",args.keep),
                "Use a new ID outside the reserved names for article and starting-point choices.")
        require(not args.kind or re.fullmatch(r"[\w][\w.-]{0,95}", args.keep), "Use a short rule ID without spaces or flags.")
        text = displayable(personal_rule(args, screen))
        require(all(r["id"] != args.keep for r in rules), f"{args.keep} is already kept.")
        level = standing(args.keep, screen, labels)
        item = dict(id=args.keep, rule=text, verdict=level[0], evidence=level[1], kept=date.today().isoformat(),
                    kind=args.kind or "wording")
        rules = rules + [item]
    elif args.undo:
        item = next((r for r in rules if r["id"] == args.undo), None)
        require(item and item.get("kind")!="start", f"{args.undo} is not a saved technique.")
        rules = [r for r in rules if r["id"] != args.undo]
    else:
        require(record, "There are no kept rules to reapply.")
    portable = ((record or {}).get("storage")=="preferences" or
                (not record and args.kind and treatments.PERSONAL in base))
    modern = portable and hashlib.sha256(base[treatments.PERSONAL]).hexdigest()==treatments.BUNDLED[treatments.PERSONAL]
    if modern:
        blank = (record or {}).get("start")=="blank" or any(r.get("kind")=="start" for r in rules)
        rules = [r for r in rules if r.get("kind")!="start"]
        files = treatments.choice_snapshot(base,([{"kind":"start"}] if blank else [])+rules)
    else:
        files = compose(screen, base, rules)
    key = treatments.files_sha256(files)
    action = "keep" if args.keep else "undo" if args.undo else "rebase"
    review = digest([action, args.keep or args.undo, before, key])
    lines = [("Change", f"{action} · {args.keep or args.undo or 'checkout'}"),
             ("Personal rule", args.preview and item and item["rule"]),
             ("Source", item and (item["evidence"] if item["evidence"] == TEXT["stages"]["habit"] else
                                  f"{TEXT['verdicts'][item['verdict']]} · {item['evidence']}")),
             ("Brief", f"{sum(r.get('kind')!='start' for r in rules)} chosen"), ("Package SHA-256", key),
             ("Limits", "Untested personal choice. No adoption or execution. Native activation unknown.")]
    if args.preview:
        version = treatments._VERSION.search(current["SKILL.md"].decode())
        return card("preview", args.keep or args.undo, lines + [("Current version", version and version[1].strip()),
                    ("Current SHA-256", before),
                    ("After agreement", f"Replace --preview with --yes --expect {review}")],
                    expect=review, sha256=key, model_calls=0, approved=False)
    changed_package = args.rebase and before!=key
    reviewed_rule = item and "provenance" in item
    require((not args.kind and not changed_package and not reviewed_rule and args.expect is None) or args.expect == review,
            "Missing or changed preview. Review --preview again and supply its --expect hash with --yes.")
    log.prepare(os.environ)
    updated = dict(format=1, base={k:v.decode() for k,v in base.items()}, rules=rules, candidate=key)
    if portable:
        updated["storage"] = "preferences"
    if modern:
        updated.update(format=2,start="blank" if blank else "public")
    treatments.keep_daily(ROOT, os.environ, current, files, updated, reported=args.brief_dir)
    return card("saved", args.keep or args.undo, lines + [
                ("Daily use", "Call Brief as usual. It checks the choices that fit each request.")],
                sha256=key, activation="unknown", model_calls=0)

def page(path, screen):
    require(not os.path.lexists(path) and not any(os.path.lexists(p/".git") for p in path.resolve().parents),
            "Choose a new page outside version control. It contains private results.")
    path_log = log.data_dir(os.environ)/"log.jsonl"
    entries = log.read_entries(path_log) if path_log.exists() else []
    def result(name):
        try:
            return local(name, entries)
        except BriefbenchError as e:
            return card("result", name, [("Result", name), ("Verdict", f"cannot read it: {e}")])
    saved = returns(screen)
    data = dict(status=status(screen,saved), results=[*saved.values(), *(result(n) for n in experiments(log.data_dir(os.environ)))])
    html = (ROOT/"scripts/history_page.html").read_text(encoding="utf-8")
    with log.file_in(path, "w") as out:
        out.write(html.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
    print(f"Wrote {path} · read-only · it holds your private records, so keep it private.")
    return 0

def describe(args, screen, labels):
    subject = args.subject
    if args.bank and not (args.evaluation or args.source_url):
        key = subject.upper()
        require(key in screen["history_index"] and key not in screen["private"], "Use a registered source ID with a shared profile.")
        item = returns(screen,key)[key]
        projection = screen["historical_coverage"](ROOT,args.bank,key)
        for view in projection["editions"]:
            item["lines"].append(["Prospective coverage · "+view["version"],
                f"{len(view['targets'])} targets · {len(view['guards'])} guards · {view['cost']['assignments']} assignments if compared"])
        item["lines"].append(["Scope","Coverage preview only. Verify the original claim, prior stops and scoring. Historical results stay frozen."])
        return item | dict(prospective=projection,model_calls=0,approved=False)
    if not args.lookup and subject == "-":
        raw = sys.stdin.read(1048577).encode()
        require(raw.strip() and len(raw) <= 1048576, "Paste nonempty text up to 1 MiB.")
        path = log.prepare(os.environ).parent/"inputs"/f"{hashlib.sha256(raw).hexdigest()[:16]}.md"
        require(not log.linked(path.parent) and not log.linked(path), "Keep private inputs free of links.")
        path.parent.mkdir(mode=0o700, exist_ok=True)
        path.parent.chmod(0o700)
        require(log.keep(path, raw, True), "Cannot save the pasted text privately.")
        subject = str(path)
    if args.evaluation or args.source_url or subject.startswith(("http://", "https://")):
        options = [v for k in ("bank","observations","review_file","decision") if (p:=getattr(args,k)) for v in ("--"+k.replace("_","-"),str(p))]
        if args.inventory:
            options.append("--inventory")
        if args.explain and args.review_file:
            options.append("--explain")
        return article(subject, args.source_url, screen, *options)
    if not args.lookup:
        path = Path(subject)
        if path.is_dir() or path.is_file():
            return material(args, screen, labels, **{"skill" if path.is_dir() else "prompt": path})
        require(not path.anchor and not subject.startswith(("./", "../", ".\\", "..\\")),
                "The supplied file or skill directory is missing or inaccessible. Check the path or use --lookup for history.")
    keys = list(dict.fromkeys(subject.upper().replace(",", " ").replace("，", " ").split()))
    if keys and all(k in screen["history_index"] for k in keys):
        if len(keys)==1:
            return returns(screen,keys[0])[keys[0]]
        return card("search", subject, [(k,record_hint(screen,k)) for k in keys]+[("Next",LOOKUP+"ID")])
    return local(subject) if not args.lookup and subject in experiments(log.data_dir(os.environ)) else public(subject, screen, labels)

def with_history(args,screen,labels):
    subject = args.subject
    if args.evaluation or args.source_url or args.bank or not args.lookup and (
            subject=="-" or Path(subject).exists() or subject in experiments(log.data_dir(os.environ))):
        return describe(args,screen,labels)
    reuse = runpy.run_path(str(ROOT/"scripts/reuse.py"))
    local = reuse["lookup"](subject,args.explain)
    records = local["records"]
    key = subject.upper()
    direct = subject.startswith("@") or (key not in screen["history_index"] and key not in screen["published"]
              and any(ref.endswith("/"+key) for ref in records))
    result = card("history",subject,[],**quality.BOUNDARY) if direct else describe(args,screen,labels)
    if records or local["warnings"] or direct:
        result["local_history"] = local
        if records:
            result["lines"] = [["Earlier · "+k if k in ("Current decision","Next","Quality","Practical advice") else k,v]
                               for k,v in result["lines"] if v!="no matching record"]
        result["lines"].extend(reuse["lines"](local))
        if not records and direct:
            result["lines"].append(["Next","No verified local match. Check the original receipt."])
        if records and not args.explain:
            result["lines"].append(["Details","Use --lookup --explain privately for the actual contrast and source limits."])
    if args.lookup:
        public = screen["ledger"]
        ids = {key} & (screen["published"] | public["updates"]["entries"].keys())
        context = reuse["context"](subject,digest(public),ids,records)
        result["practice_review"] = context
        if args.decision:
            notes = reuse["decisions"](args.decision,{"lookup":context},args.explain,screen["read_input"],records)
            result["practice"] = notes
            result["lines"] = reuse["advice_lines"](notes)+[line for line in result["lines"] if line[0]!="Next"]
        reuse["show_stops"](result,subject,args.explain,partial(article_info,screen))
        if result["card"] == "search" and "retained_stops" not in result and not args.decision:
            result["lines"].append(["Past questions", "Use briefbench test --list-stops privately if you forgot the title."])
    return result


def show(c, structured):
    print(json.dumps(c, ensure_ascii=False) if structured else "\n".join(f"{k} · {v}" for k, v in c["lines"]))
    return 0

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="briefbench test", allow_abbrev=False, description=__doc__)
    cli.arguments(parser, "test")
    parser.add_argument("--remember-stop",type=Path,metavar="FILE",
                        help="link one saved question to checked stop advice using a private display and file list")
    parser.add_argument("--list-stops", action="store_true",
                        help="privately list retained question titles without opening supporting files")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    if args.list_stops:
        require(not any(v is not None and v is not False for k,v in vars(args).items()
                        if k not in ("list_stops","json")), "Use --list-stops alone or with --json.")
        reuse = runpy.run_path(str(ROOT/"scripts/reuse.py"))
        return show(reuse["list_stops"](), args.json)
    if args.remember_stop:
        allowed = {"remember_stop","subject","source_url","evaluation","review_file","bank","decision","json"}
        require(args.subject and Path(args.subject).is_file() and (args.source_url or args.evaluation)
                and args.review_file and args.decision and not any(v is not None and v is not False
                for k,v in vars(args).items() if k not in allowed),
                "Use --remember-stop only with a reviewed local article, its bank if any and --decision.")
        screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
        reuse = runpy.run_path(str(ROOT/"scripts/reuse.py"))
        return show(reuse["remember_stop"](args,screen["read_input"],
                    partial(article_info,screen)),args.json)
    if args.handoff is not None:
        require(not any(v is not None and v is not False for k,v in vars(args).items() if k not in ("handoff","json")),
                "Use --handoff alone or with --json.")
        return show(handoff(args.handoff), args.json)
    reading = args.evaluation or args.source_url
    require(not args.lookup or args.subject and not (reading or args.bank or args.against or args.measure or args.as_snippet
                                                    or args.page or args.brief_dir),
            "Use --lookup with an ID, search or URL.")
    require(not args.brief_dir or not (args.subject or args.page or args.guide or args.undo or args.rebase or reading),
            "Use --brief-dir with status or --keep.")
    require(not args.as_snippet or args.subject and not (reading or args.guide or args.page or args.bank)
            and (args.subject == "-" or Path(args.subject).is_file()), "Use --as-snippet only with a private file or stdin.")
    require(not (args.explain or args.decision) or args.review_file or args.lookup,
            "Explain or decide only a local host reading or explicit lookup.")
    require(reading or not (args.observations or args.review_file or args.inventory),
            "Use --evaluation or --source-url for a private reading or observations.")
    require(not args.bank or args.subject and not (args.page or args.guide or args.against or args.measure),
            "Use --bank with one historical ID or a reviewed evaluation.")
    require(not reading or args.subject and not (args.against or args.measure or args.page or args.guide)
            and (Path(args.subject).is_file() or args.source_url and
                 (args.subject=="-" or Path(args.subject).is_dir() and not args.evaluation)),
            "Use --evaluation with a private file only. Use --source-url for local article text.")
    if args.guide:
        require(not any(v for k,v in vars(args).items() if k not in ("guide","json")),
                "Use --guide alone or with --json.")
        if args.json:
            print(json.dumps(dict(protocol="briefbench/guide/1", steps=TEXT["guide"], model_calls=0, approved=False,
                                  native_activation="unknown", account_checked=False,
                                  adapters={name: a.capabilities() for name,a in sorted(presets.AGENTS.items())})))
        else:
            print("\n".join(TEXT["guide"]))
        return 0
    changing = [x for x in (args.keep, args.undo, args.rebase) if x]
    require(len(changing) <= 1 and not (changing and (args.subject or args.page)), "Use one of --keep, --undo or --rebase alone.")
    require(args.keep or not (args.rule or args.kind), "--rule and --kind go with --keep.")
    require(changing or not (args.yes or args.preview or args.expect is not None),
            "Use --preview or --yes with --keep, --undo or --rebase.")
    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    labels = runpy.run_path(str(ROOT/"scripts/bench.py"))["public_labels"]
    path = log.data_dir(os.environ)/"history-index.json"
    if changing:
        return show(change(args, screen, labels), args.json)
    index = screen["read_input"](path) if (not reading or args.review_file) and os.path.lexists(path) else {}
    require(isinstance(index,dict) and all(key and key==key.upper() and isinstance(row,dict) and isinstance(row.get("notes"),dict)
            and all(isinstance(v,str) for v in row["notes"].values()) for key,row in index.items()), "Invalid private history index.")
    data = screen["read"](ROOT/"bench/public-evidence.json")
    catalog = {k:dict(source=v["source"],notes={}) for k,v in data["updates"]["entries"].items()}
    screen.update(history_index=catalog|index, private=index.keys(), updates=data["updates"]["entries"], labels=labels,
                  ledger=data,quality=screen["read"](ROOT/"bench/intake-rules.json")["quality"],
                  published={e["id"] for a in data["articles"] for e in a["entries"]})
    if args.page:
        return page(args.page, screen)
    c = status(screen, reported=args.brief_dir) if args.subject is None else with_history(args, screen, labels)
    return show(c, args.json)
