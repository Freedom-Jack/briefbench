"""Zero-call discovery and frozen comparisons for the shared bench."""
import argparse, csv, hashlib, json, os, re, runpy
import subprocess, sys
from collections import Counter, defaultdict
from contextlib import nullcontext, suppress
from pathlib import Path
from datetime import datetime, timezone

from briefbench import admission, budget, cli, evaluation, experiment, intake, interactive, log, maintenance, outcome_panel, paired_session, presets, research, treatments
from briefbench.errors import ConfigError, UsageError, invalid_if, require
from briefbench import activation, work_reading, work_records

def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=log.unique_fields)

def public_history(data, query, labels):
    """Keep the recommendation's direction separate from the shared experiment and usage."""
    terms = set(query.casefold().replace(",", " ").replace("，"," ").split())
    by_id = terms and all(re.fullmatch(r"[a-z]\d\d", t) for t in terms)
    matches, comparisons, usage = [], {}, {}
    for article in data["articles"]:
        for entry in article["entries"]:
            name, arm = entry["comparison_id"], entry.get("advice_arm", "treatment")
            c = data["comparisons"][name]
            stage, outcome = labels(c, arm)
            fields = [article["title"], *entry.values(), outcome, c["task_scope"], c["grader"], c["primary_metric"],
                      c["research_scope"], c["host"], c["model"], c["effort"]]
            text = " ".join(str(v) for v in fields if v).casefold()
            selected = entry["id"].lower() in terms if by_id else all(t in text for t in terms)
            if selected:
                matches.append({**entry, "sources":article["sources"], "advice_arm":arm, "stage":stage, "outcome":outcome,
                                "adopted":entry.get("adopted", False if not data["tier2_posted_tricks_adopted"] else None)})
                comparisons[name] = c
                if group := c["usage_id"]:
                    usage[group] = data["usage"][group]
    missing = terms - {e["id"].lower() for e in matches} if by_id else set()
    plans,updates = {},data.get("updates",{})
    if missing:
        with suppress(PermissionError):  # Discovery workers have access to the public snapshot only.
            plans = {k:dict(url=url,effect=effect) for k,url,_,effect in coverage_bank()["sources"] if k.lower() in missing}
    current = {k:v for k,v in updates.get("entries",{}).items() if by_id and k.lower() in terms}
    require({t.upper() for t in missing} <= plans.keys() | current.keys(), "Unknown public ID. Check the screening log or open the full checkout for plans.")
    stopped = {k:review for k,v in current.items() if (review:=admission.history(k,v))}
    return dict(matches=matches, comparisons=comparisons, usage_groups=usage, planning_sources={k:v for k,v in plans.items() if k not in stopped},
                admission=stopped,
                findings=current, findings_date=updates.get("date"), brief_version=data["brief_version"], as_of=data["date"])

def display(value):
    if isinstance(value, dict):
        return ", ".join(k.replace("_"," ")+" "+display(v) for k,v in value.items())
    if isinstance(value, bool):
        return "yes" if value else "no"
    return "unknown" if value is None else f"{value:,}" if isinstance(value, int) else str(value)

def read_input(path, *, binary=False):
    try:
        invalid_if(log.linked(path) or not path.is_file() or not 0<path.stat().st_size<=1048576)
        with log.file_in(path,"rb") as src:
            raw = src.read(1048577)
        invalid_if(len(raw)>1048576 or not raw.strip())
        return raw if binary else log.json_object(raw)
    except (ValueError, OSError, RecursionError):
        raise UsageError("Use a nonempty regular file up to 1 MiB and unique fields for JSON.") from None

def private_comparison(skill, control, measure, as_snippet=False):
    """One decision for both private previews. A complete task is not an additive instruction."""
    control = control or ("original request" if skill else None)
    fields = dict(control=control, measure=measure or None)
    missing = [name for name, value in fields.items() if not value]
    if missing:
        action, decision = "ask", "Ask together for the missing comparator or success check."
    elif control not in ("original", "original request"):
        action, decision = "review_comparator", "Prepare the requested comparator before freezing either arm."
    elif not (skill or as_snippet):
        action, decision = "review_prompt", "Review the two prompts. Only use --as-snippet for advice to append."
    else:
        action, decision = "review_plan", "Review the private task, settings and limits before freezing a comparison."
    return dict(**fields, missing=missing, next_action=action, decision=decision, model_calls=0, approved=False,
                treatment="skill" if skill else "snippet" if as_snippet else "prompt")

def lookup(args, root, labels, data=None):
    data = data or read(root / "bench/public-evidence.json")
    query = (args.subject or "").strip()
    if args.skill or args.prompt_file:
        require(not (query or args.history), "Keep private materials separate from public searches.")
        if args.skill:
            require(not log.linked(args.skill) and not any(map(log.linked,args.skill.rglob("*"))), "Use a self-contained skill directory without links.")
            skill = treatments.parse("skill:" + str(args.skill), os.environ, Path.cwd())
            target = {"kind": "private rewriting skill", "sha256": skill["sha256"], "version": skill["version"]}
        else:
            body = read_input(args.prompt_file, binary=True)
            target = {"kind": "private prompt", "sha256": hashlib.sha256(body).hexdigest()}
        return {"target": target, "tasks": "private repository tasks", "reuse": "check matching local experiment",
                **private_comparison(args.skill, args.against, args.measure, args.as_snippet)}
    key = "R07" if query.lower() == "unreasonable-goals" else query.upper()
    item = next(((a, e) for a in data["articles"] for e in a["entries"] if key == e["id"]), None)
    updates = data.get("updates",{})
    if item is None and not (args.history or args.coverage) and (entry:=updates.get("entries",{}).get(key)):
        # Later observations can lack a paired comparison. Discovery may read only this public file.
        current = admission.history(key,entry)
        tip = entry.get("practice") if not current else None
        return dict(target=key+" "+entry["topic"][0], sources=[entry["source"]],
                    findings={key:entry}, findings_date=updates["date"],
                    admission={key:current} if current else {}, summary_only=True,
                    control=args.against, measure=args.measure, tasks="not selected",
                    reuse="Dated public observation only.",
                    decision=tip["text"][0] if tip else "Check the original question and evidence limits before reuse.")
    if item is None:
        hits = maintenance.search(query, 6, root=root) if query and not args.coverage else []
        history = public_history(data,query,labels) if args.history and not args.coverage else {}
        return {**history, "target": "public advice" if query or history else None, "related": [{"id": r["id"], "path": r["path"]} for r in hits],
                "control": args.against, "measure": args.measure, "tasks": "not selected", "reuse": "unverified",
                "decision": "Verify the original advice and select an exact record. Similar wording is not equivalence."}
    article, entry = item
    require(not (args.against or args.measure), "A registered comparison has a fixed control and measure. Use --history.")
    c = data["comparisons"][entry["comparison_id"]]
    stage, outcome = labels(c, entry.get("advice_arm", "treatment"))
    return {"target": entry["id"] + " " + entry["advice"], "sources": article["sources"],
            "findings_date":updates.get("date"), "findings":{key:updates["entries"][key]} if key in updates.get("entries",{}) else {},
            "comparison_id":entry["comparison_id"], "advice_arm":entry.get("advice_arm","treatment"), "comparison":c, "as_of":data["date"],
            "condition":entry["condition"], "skill_inclusion":entry["skill_inclusion"], "brief_version":data["brief_version"],
            "control": c.get("control_pool_id") or "no matched control recorded", "measure": c["primary_metric"],
            "tasks": c["task_scope"], "stage": stage, "outcome": outcome, "finding": entry["finding"],
            "reuse": "published summary only. Reuse workers only for an exact frozen match.",
            "decision": entry["bench_boundary"], "fit": entry["brief_fit"], "intervention": entry["intervention"],
            "adopted": entry.get("adopted", False if not data["tier2_posted_tricks_adopted"] else None),
            "historical_usage": data["usage"].get(c.get("usage_id"))}

def daily(root, structured, reported=None):
    selection = treatments.select_daily(root, os.environ, reported)
    source, hashes = selection.source, selection.installations
    files = selection.require_files() if source != "conflict" else {}
    version = treatments._VERSION.search(files.get("SKILL.md", b"").decode())
    digest = treatments.files_sha256(files) if files else None
    checkout = treatments.folder_sha256(root/"skills/brief")
    spec = {"specified":"skill:<folder>", "conflict":None}.get(source,"brief")
    info = dict(source=source, installations=list(hashes), installation_sha256=hashes, treatment=spec,
                sha256=digest, version=version[1].strip() if version and re.fullmatch(r"[\w.+-]+",version[1].strip()) else None,
                body_sha256=hashlib.sha256(files["SKILL.md"].replace(b"\r\n", b"\n").partition(b"\n---\n")[2]).hexdigest() if files else None,
                private_sha256=selection.private_sha256, activation="unknown",
                matches_private=digest==selection.private_sha256 if selection.private_sha256 else None,
                next_action="choose_brief" if not digest else "inspect",
                checkout_sha256=checkout, matches_checkout=digest==checkout if digest else None, model_calls=0, approved=False)
    if structured is None:
        return info
    if structured:
        print(json.dumps(info))
    else:
        print("Bench selection ·", source, "· 0 model calls · native activation unknown")
        if digest:
            print(info["version"] or "unknown version", "· SHA-256", digest, "·",
                  "same as checkout" if info["matches_checkout"] else "differs from checkout")
            print("Use", spec, "in the bench · installed locations", len(hashes))
            if info["matches_private"] is False:
                print("The specified folder differs from your private Brief.")
        else:
            print("No selection. Check each supported manual package and specify --brief-dir FOLDER or skill:<folder>.")
        for name, value in hashes.items():
            print(name, "·", "inspect package" if not value else "unselected" if not digest else
                  "matches daily" if value==digest else "differs from daily", value or "")
    return 0

def preview(args, root, labels):
    require(not args.brief_dir or args.daily, "Use --brief-dir with --daily.")
    require(not args.as_snippet or args.prompt_file, "Use --as-snippet only with --prompt-file.")
    if args.daily:
        require(not (args.subject or args.history or args.against or args.measure), "Use preview --daily with optional --brief-dir and --json.")
        try:
            return daily(root, args.json, args.brief_dir)
        except (OSError, UnicodeError, RuntimeError):
            raise ConfigError("Cannot read the selected Brief safely. Check the installation and approval.") from None
    result = lookup(args,root,labels)
    if path := args.coverage:
        require(args.history and args.subject and not (args.measure or args.against),
                "Use preview ID --history --coverage FILE for read-only lookup.")
        try:
            invalid_if(log.linked(path) or not path.is_file() or path.stat().st_size > 4*1024**2)
            with path.open(encoding="utf-8-sig", newline="") as src:
                reader = csv.reader(src, strict=True)
                header = next(reader, [])
                rows = (log.unique_fields(list(zip(header, row, strict=True))) for row in reader if row)
                row, = (r for r in rows if r["id"] == args.subject.strip().upper())
            result["local_return"] = {k:row[k] for k in ("id","kind","advice_brief","canonical_comparison","disposition")}
            invalid_if(not all(result["local_return"].values()))
            if not result.get("finding"):
                result.update(target=row["id"], decision="Local development record only. Verify the original and its limits.")
        except (KeyError, OSError, ValueError, csv.Error):
            raise UsageError("Supply a valid local coverage CSV with exactly one matching ID.") from None
    if "missing" not in result:
        result["missing"] = [] if args.history else [field for field in ("target", "control", "measure") if not result[field]]
    result.update(mode="history" if args.history else "preview", model_calls=0, approved=False,
                  new_calls=0 if args.history else None, weekly="unknown", five_hour="unknown",
                  confirmation="no execution" if args.history else "explicit scope, settings and budget approval required")
    if result.get("summary_only") and not (args.against or args.measure):
        result.update(new_calls=0, missing=[], confirmation="No comparison scheduled.")
    if not args.history and not args.skill and (args.subject or "").upper() in ("R07", "UNREASONABLE-GOALS"):
        result.update(proposed="R07 on the shared batch latency bank", new_calls=18, cold_tokens=2700000,
                      control="ordinary operational target twice", measure="correct, fresh end-to-end response time",
                      tasks="4 applicable + 2 routine", token_ceiling=6000000, missing=[], next="briefbench bench screen R07 --plan")
        # Discovery has the public index only. No need to expose task keys to a fresh workspace.
        base = log.data_dir(os.environ)/"bench"/"interactive"
        if not any(log.linked(p) for p in (base.parent.parent,base.parent,base)) and base.is_dir():
            recipe = read(root/"bench/paired-1.json")
            home = base/(recipe["name"]+"."+recipe["studies"]["R07"]["pool"])
            known, rows = saved_pool(home, recipe)
            if known:
                local = summary(recipe, "R07", rows)
                check_reserve(local, known["limit"])
                cost = local["own"]
                result.update(token_ceiling=known["limit"], week_cap=known["weekly_cap"], state=local["state"],
                              new_calls=local["max_new_calls"], new_tokens=local["new_tokens"],
                              reuse=f"Local {recipe['name']} · {local['state']} · {cost['calls']} calls, "
                                    f"{cost['known_tokens']:,} confirmed tokens. {local['decision']}")
                if "stop" in local:
                    result["stop"] = local["stop"]
                if local["state"] != "pending" or result.get("stop"):
                    result.update(new_calls=0, new_tokens=0, next="briefbench bench screen R07 --report",
                                  confirmation="No new execution available.")
    if not args.history:
        result["maintenance"] = [p["cycle"] for p in maintenance.check(os.environ)]
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
        return 0
    target = result["target"] or "target needed"
    if isinstance(target,dict):
        target = f"{target['kind']} · SHA-256 {target['sha256']}"
    print(f"{result['mode'].title()} · {target} · 0 model calls")
    for key,entry in result.get("findings",{}).items():
        print(result["findings_date"],"·",key,"·",entry["stage"],"·",entry["note"][0],"· briefbench test",key)
        if note := result.get("admission",{}).get(key):
            print("Current decision ·",note["reason"])
    if local := result.get("local_return"):
        print("Local development record ·", local["id"], local["advice_brief"], "·", local["disposition"])
        print("Compare in Leaderboard ·", local["canonical_comparison"], "· no adoption or reuse authority")
        if not result.get("finding"):
            return 0
    if result.get("related"):
        print("Related records · " + ", ".join(r["id"] for r in result["related"]))
    if "matches" in result:
        print("Public snapshot", result["as_of"], "· entries", len(result["matches"]), "· comparisons", len(result["comparisons"]),
              "· usage groups", len(result["usage_groups"]), "· groups can overlap")
        for e in result["matches"]:
            c = result["comparisons"][e["comparison_id"]]
            print("{id} · {advice} · {outcome} · {comparison_id}".format(**e), "·", c["task_scope"], "· adopted",display(e["adopted"]))

        plans = defaultdict(list)
        for key, source in result["planning_sources"].items():
            plans[source["url"]].append(key+" "+source["effect"])
        for url, topics in plans.items():
            print("Planning only ·", ", ".join(topics), "· uv run briefbench bench article", url)
        return 0
    if result.get("finding"):
        print(f"Public history · {result['as_of']} · {result['stage']} · {result['outcome']} · {result['finding']}")
        if args.history:
            c, cost = result["comparison"], result["historical_usage"]
            print("When ·",result["condition"],"·",result["intervention"])
            print(result["comparison_id"],"· advice on",result["advice_arm"],"·",c["grader"],"·",display(c["counts"]) or "unmeasured")
            print("Host ·",display(c["host"]),"· model",display(c["model"]),"· effort",display(c["effort"]))
            print("Failed",display(c.get("failed")),"· excluded",display(c.get("excluded")),"· snapshot",result["as_of"])
            print("Usage ·",c["usage_id"] or "unknown", "·", display(cost and cost["tokens"]),
                  "tokens ·", cost["scope"] if cost else "scope unknown")
            print("Brief",result["brief_version"],"·",result["skill_inclusion"],"· adopted",display(result["adopted"]),"·",result["fit"])
    if result.get("summary_only") and result["new_calls"]==0:
        print(result["reuse"],result["decision"],result["confirmation"])
        return 0
    print(f"Control · {result['control'] or 'needed'} | Tasks · {result['tasks']} | Check · {result['measure'] or 'needed'}")
    print("Reuse · " + result["reuse"] + " " + result["decision"])
    if args.history:
        return 0
    print("Weekly change unknown · 5h and model limits unknown · no comparable attributable estimate")
    if "cold_tokens" in result:
        print(f"Cold {result['cold_tokens']:,} tokens. Up to {result['new_calls']} new calls / "
              f"{result.get('new_tokens',result['cold_tokens']):,} estimated tokens. "
              f"Guard {result['token_ceiling']:,} between calls. A running call can cross it. " + result["next"])
    if result.get("stop"):
        print("Stopped ·", result["stop"])
    if result["maintenance"]:
        print("Before execution · maintainer review due for " + ", ".join(result["maintenance"]))
    print("Please supply " + ", ".join(result["missing"]) + " together." if result["missing"] else result["confirmation"])
    return 0

def source_url(s):
    origin = research.source_key(s)
    require(origin,"Supply the public original URL without credentials.")
    return origin

def article(args, root, recipe):
    """A host drafts candidates. Only a reviewed intervention, never the article, goes to workers."""
    def normalized(s):
        return " ".join(s.casefold().split())
    url = source_url
    require(not args.decision or args.review_file and not (args.save or args.seal or args.observations or args.regrade
            or args.blind_output or args.report or args.approve or args.account or args.reading or args.export)
            and (args.pick is None or args.prepare),
            "Use a practice decision only on a reviewed preview or offline --plan --prepare.")
    require(not args.seal or args.review_file and not (args.inspect or args.save or args.admit or args.explain
            or args.pick is not None or args.observations or args.bank or args.inventory or args.regrade or args.plan),
            "Seal a first host reading only, without a lookup, bank, prior evidence or execution.")
    history = {"articles":[]} if args.seal else read(root/"bench/public-evidence.json")
    articles = history["articles"]
    entries = {e["id"]:e for a in articles for e in a["entries"]}
    selected = bool(args.review_file) and args.pick is not None
    if args.prepare_brief:
        require(selected and args.report and args.observations and not (args.controls or args.blind_output or
                args.account or args.reading or args.approve or args.export or args.regrade or args.inspect
                or args.subscription_only or args.first_measurement or args.reviewed or args.hard)
                and args.tokens is None and args.limit is None and args.week_cap is None,
                "Prepare Brief only from a judged native --pick N --report --observations, without execution options.")
    require(not args.summary or not (args.inventory or args.pick or args.admit),"Summarize an original or its host reading without --pick.")
    require(not args.regrade or args.review_file and not (selected or args.save or args.retain),
            "Use --regrade with a saved reading and no worker selection or new generation.")
    require(not args.retain or args.review_file and (args.observations or selected and args.report),
            "Retain only the observed work from a private work panel.")
    require(not (args.controls and args.retain) or selected and args.report and not (
            args.blind_output or args.observations or args.account or args.approve or args.reading),
            "Retain the control ledger alone with --controls --report --retain. Request blind packets separately.")
    require(not args.prepare or selected and args.plan and not (args.controls or args.qualification or args.account
            or args.reading or args.subscription_only or args.first_measurement or args.reviewed or args.hard)
            and all(v is None for v in (args.limit,args.tokens,args.week_cap)),
            "Prepare the complete saved comparison with --pick N --plan and no execution options.")
    require(not args.controls or selected and not args.observations and (not args.blind_output or args.report),
            "Choose a saved private work panel with --pick for shared controls.")
    require(not args.qualification or selected and not args.controls,"Use qualification only for a selected comparison.")
    require(not args.explain or args.review_file and (not selected or args.report and not args.controls),
            "Explain a private host reading or a selected comparison report.")
    lookup = args.original.startswith(("http://","https://"))
    require(not (lookup and args.summary),"Summarize only a full original.")
    require(not (args.admit or args.save or args.source_url) or not lookup and (args.pick is None or selected and not (args.admit or args.save)), "Import a local file without --pick.")
    require(not args.blind_output or args.observations or args.regrade or selected and args.report,
            "Use --blind-output with observations or the saved batch report.")
    automatic, host = False, None
    require(not (args.inventory or args.review_file) or not lookup and (args.pick is None or selected) and not (args.inventory and args.review_file),
            "Use the original file with one offline review mode.")
    if lookup:
        doc = {"url":args.original, "text":"", "candidates":[]}
    else:
        path = Path(args.original)
        require(not path.resolve().is_relative_to(root), "Keep source drafts outside this checkout.")
        require(not log.linked(path), "Use a source without links.")
        path = path/"SKILL.md" if args.source_url and path.is_dir() else path
        doc = dict(url=args.source_url,text=read_input(path,binary=True).decode("utf-8-sig")) if args.source_url else read_input(path)
        require(not args.summary or set(doc)=={"url","text"},"Summarize only a full original.")
        require(not args.review_file or set(doc)=={"url","text"}, "Give the host the original file without proposed answers.")
        if set(doc)=={"url","text"} and not args.inventory:
            origin, packet = url(doc["url"]), admission.source(doc["text"],doc["url"])
            require(selected or args.pick is None and not (args.admit or args.account or args.approve or args.report or args.export
                    or args.record_quiet or args.reading or args.subscription_only or args.first_measurement or args.reviewed or args.hard)
                    and all(v is None for v in (args.limit,args.tokens,args.week_cap)),
                    "Read the original without execution options.")
            if not args.review_file:
                require(not (args.save or args.bank or args.observations), "Read the original and supply --review-file before saving a plan.")
                if args.summary:
                    packet = packet | dict(paragraphs=len(packet["paragraphs"]),passages=len(packet["passages"]))
                info = dict(**intake.quality.BOUNDARY,registered={},candidates=[],cold_controls=[],source_review=packet,
                            next="Use a private --review-file with scope scan or named. Only the cited passages need decisions.")
                if args.inspect:
                    return dict(info, origin=origin)
                print(json.dumps(info,indent=None if args.json else 2))
                return None
            path = args.review_file
            require(not log.linked(path) and not any(os.path.lexists(p/".git") for p in path.resolve().parents),
                    "Keep the host reading outside Git and free of links.")
            submitted = read_input(path)
            home = log.data_dir(os.environ)
            def reading(revision,peer=False):
                require(isinstance(revision,str) and re.fullmatch("[0-9a-f]{64}",revision),"Use an exact reading pin.")
                if peer or (home/f"reading-{revision}.json").is_file():
                    record = intake.quality.load(home,"reading",revision)
                    prior = record["document"]
                    if prior["review"]["source"]==packet["source"] and "omissions" not in prior["review"]:
                        _,saved = admission.author_review(packet,doc["text"],record["submitted"])
                        prior["review"]["omissions"] = saved["omissions"]
                    return prior
                return intake.quality.load(home/"maintenance","source",revision,maintenance.digest)
            earlier = {}
            if not args.seal and isinstance(submitted,dict):
                for key in ("initial","independent"):
                    if key in submitted:
                        prior = earlier[key] = reading(submitted[key],key=="independent")
                        require(prior.get("review",{}).get("source")==packet["source"] and
                                (prior["url"],prior["text"])==(doc["url"],doc["text"]),
                                f"Use the same complete original as the {key} reading before resolving passage offsets.")
            doc["candidates"],host = admission.author_review(packet,doc["text"],submitted)
            doc["review"] = host
            scope = host.get("filtering",{}).get("scope")
            require(all(p["review"].get("filtering",{}).get("scope")==scope for p in earlier.values()),
                    "Keep the reading scope when linking records. Start a separate reading for a different scope.")
            if args.seal:
                require(all(not (g:=c.get("value",{}).get("ground")) or
                            isinstance(g["work"],dict) and g["work"]["source"]=="original" for c in doc["candidates"]),
                        "Check other work only after preserving the initial reading.")
                for candidate in doc["candidates"]:
                    research.bind_work(candidate,doc,reading)
                log.prepare(os.environ)
                sealed = research.seal(home,doc,submitted)
                if "filtering" in host:
                    sealed["filtering"] = host["filtering"]
                if scope:
                    sealed["next"] = "Selected passages only. To record a finding, link this pin as initial in the same scope."
                else:
                    sealed["second_look"] = research.second_look(host,{},packet["passages"])
                    if "filtering" in host and sealed["second_look"]["suggested"]:
                        sealed["next"] += " Before consulting history, challenge your priorities once using second_look."
                print(json.dumps(sealed,indent=None if args.json else 2))
                return None
            for candidate in doc["candidates"]:
                research.bind_work(candidate,doc,reading)
            if "initial" in submitted:
                requests = earlier["initial"]["review"].get("filtering",{}).get("requested")
                require(not requests or host.get("filtering",{}).get("requested")==requests,
                        "Follow up the same named requests in the original order. Start a new reading for a new list.")
                require("filtering" not in earlier["initial"]["review"] or "filtering" in host,
                        "Keep the source intent and attribution when following up a Filtering decision.")
                host.update(initial=submitted["initial"],changes=research.revisit(earlier["initial"],doc))
                for pick in host["changes"].get("checked",()):
                    doc["candidates"][int(pick)-1]["host"]["check_reported"] = True
            if "independent" in submitted:
                other = submitted["independent"]
                require(other!=submitted.get("initial"), "A previous draft cannot also serve as a separate reading.")
                host.update(independent=other,differences=research.compare_readings(earlier["independent"],doc))
        elif automatic := set(doc)-{"materials"}=={"url","text"}:
            require(args.inventory,"Supply the original alone for host reading. Use --inventory for legacy material diagnostics.")
            require(args.pick is None, "Review the extracted advice and prepare a separate candidate. Automatic intake cannot run.")
            doc["candidates"] = intake.extract(doc["text"],entries.values())
        if (set(doc)-{"materials"}-({"review"} if host else set())!={"url","text","candidates"} or not isinstance(doc["text"],str)
                or not isinstance(doc["candidates"],list) or not ((0 if automatic or host else 1) <= len(doc["candidates"]) <= (256 if automatic or host else 32))):
            raise UsageError("Provide url and text, optionally with 1–32 reviewed candidates. See docs/CLAUDE-HANDOFF.md.")
    if host and scope and (context:={k:submitted[k] for k in ("intent","requested","relations") if k in submitted}):
        doc["reading"] = context
    origin = url(doc["url"])
    known = {e["id"]:e["comparison_id"] for a in articles if any(url(s)==origin for s in a["sources"]) for e in a["entries"]}
    seen, items, bank = {}, [], coverage_bank() if recipe else None
    annotated = bool(host) or any(isinstance(c,dict) and "evaluation" in c for c in doc["candidates"])
    require((not args.bank or annotated) and (not args.observations or annotated and not args.save),
            "Use bank editions and observations with a reviewed draft. Save before checking results.")
    if annotated:
        require(bank and not automatic and not args.admit and (args.pick is None or selected) and "materials" not in doc
                and all(isinstance(c,dict) and "evaluation" in c for c in doc["candidates"]),
                "Use a separate offline draft with reviewed evaluations for every candidate. Execution is disabled.")
    index = maintenance.search_index(root) if (not args.pick or selected) and doc["candidates"] else None
    for i, c in enumerate(doc["candidates"],1):
        context = {"ordinary","metric","risk","population","mechanism"}
        if (not isinstance(c,dict) or set(c)-{"kind","quote","condition","instruction","match","effect","condition_origin","context","evaluation"}-context-({"at","host","diagnostic","value","panel","source_condition","core","borrow","operation","placement","rendering","exposed","filter"} if host else set())
                or not automatic and "context" in c
                or any(not isinstance(c[k],str) or not c[k].strip() for k in (context|{"effect","match"}) & c.keys())
                or not all(isinstance(c.get(k),str) and 0<len(c[k].strip())<=2048 for k in ("quote","condition","instruction"))
                or c["quote"] not in doc["text"] or c.get("kind") not in
                ("clarification","wording","setting","command","workflow","other")):
            raise UsageError(f"Candidate {i} needs a supported kind, exact source quote, condition and isolated instruction.")
        wording, condition, match = normalized(c["instruction"]), normalized(c["condition"]), c.get("match")
        provenance = c.get("condition_origin")
        if "condition_origin" in c:
            require((provenance is None if condition=="unspecified" else provenance in ("Explicit","Inferred","Exploratory"))
                    and (provenance!="Explicit" or c["condition"] in doc["text"]),
                    "Use Explicit only for a verbatim source condition, Inferred for interpretation or Exploratory for a hypothesis.")
        previous = [e for e in entries.values() if normalized(e["advice"])==wording]
        same = next((e["id"] for e in previous if normalized(e["condition"])==condition), None)
        require(not match or match in entries, "Unknown registered match. Check the original and history first.")
        qualifiers = intake.qualifications(c)
        transfer = host and c["host"].get("transfer")
        unverified = not transfer and (condition=="unspecified" or provenance in ("Inferred","Exploratory")) or qualifiers
        disposition = ("condition needs review" if unverified else "classification only" if "mechanism" in c else "custom contrast needs review" if c.keys() & context else f"reuse record {match}" if match
                       else "needs a separate protocol" if c["kind"] not in ("wording","clarification")
                       else f"check record {same} before planning" if same
                       else "review source, duplicates, task fit and A1 misses")
        if host:
            hits = [{"id":k} for k in maintenance.action_leads(index,c)]
        else:
            hits = [] if args.pick else maintenance.search(c["instruction"],4,index=index)
        if host and c.get("operation") and disposition=="needs a separate protocol":
            disposition = "review effective operation"
        related = list(dict.fromkeys(e["id"] for e in previous+hits))
        if host and not unverified and c["host"]["eligible"] and (match or same):
            # A previously seen action may have a different endpoint. Require a scoped history review.
            link = c.get("value",{}).get("history",{}).get(match or same,{})
            if link.get("gap") in ("different outcome","different population","confounded","uncertain","controls"):
                disposition = "review the remaining question"
        fit = dict(hold="Review the condition and isolate one intervention before pricing.") if automatic else coverage(bank,recipe,origin,c) if bank and disposition.startswith("review ") and not c.get("panel") else {}
        claim = (wording, c["kind"], condition, "core" if c.get("core") else fit.get("scope", c.get("panel") or c.get("effect")), fit.get("hold"), match,
                 tuple(c.get(k) for k in sorted(context) if k!="mechanism" or k in c))
        if c.keys() & {"placement","operation"}:
            claim += (c.get("placement"),paired_session.digest(c.get("operation")),)
        if unverified:
            claim += (provenance,tuple(qualifiers))
        if selected:
            c_key = paired_session.digest(claim)
        if annotated:
            claim += (paired_session.digest(c["evaluation"]),)
            if "filter" in c:
                claim += (c["host"]["filter"]["pin"],)
            if host and (c.get("value") or c.get("diagnostic")):
                claim += (paired_session.digest([c.get("value"),c.get("diagnostic")]),)
        reading = {} if annotated else admission.read(c,doc["text"])
        if reading and not reading["eligible"] and not (args.report or args.export or args.record_quiet):
            if not match and not same and (reading["terminal"] or disposition.startswith("review ") or automatic):
                disposition = reading["role"]+" · "+reading["reason"]
            if fit:
                fit = dict(hold=reading["reason"])
        if reading.get("eligible") and fit.get("scope") and not (args.report or args.export or args.record_quiet):
            source = admission.passage(c,doc["text"])
            if reading.get("mapping"):
                fit = dict(hold=reading["reason"])
            elif reading["activation_required"]:
                fit = dict(hold=admission.RULES["reasons"]["activation"])
            elif admission.marked("use",source) or admission.marked("burden",source):
                fit = dict(hold="A delivery check cannot measure user effort. Freeze a reviewed use comparison and paired observations.")
            elif fit.get("metric")=="proof" and not re.search(r"(?i)false|incorrect|unsupported|mislead|incomplete repair|regression|虚报|误报|漏修|回归",source):
                fit = dict(hold="The old proof count cannot establish this result. Review the independent outcome.")
            elif fit.get("scope")=="sources-1" and not re.search(r"(?i)unsupported|unverified|false|unfounded|inaccurate|incorrect|errors?|错误|误报|编造|断言|误判",source):
                fit = dict(hold="Listing sources is not a delivery result. Check whether unsupported conclusions are at issue.")
        if (first := seen.setdefault(claim,i)) != i:
            disposition, fit = f"duplicate of {first}", {}
        items.append(dict(pick=i, kind=c["kind"], candidate=paired_session.digest(wording), comparison=paired_session.digest(claim), disposition=disposition,
                          related=related, coverage=fit, condition_origin=provenance, admission=reading))
        if host:
            items[-1]["history_pin"] = paired_session.digest([index[1][k][:2] for k in related if k in index[1]])
        if selected:
            items[-1]["pool_key"] = c_key
    if selected:
        require(not (args.admit or args.save or args.export or args.record_quiet or args.inventory)
                and (not args.observations or args.report) and (not args.blind_output or args.report)
                and 1<=args.pick<=len(items),"Select a reviewed claim. Save the complete private reading before choosing a batch.")
        return reviewed_recipe(args, root, recipe, bank, doc, items, origin)
    if args.pick is None:
        require(not (args.account or args.approve is not None or args.report or args.record_quiet or args.export),
                "Select one local candidate with --pick before planning a run.")
        if annotated:
            return evaluate(args, root, recipe, bank, doc, origin, known, items, ledger=history,
                            reading=submitted if host else None)
        returned, runs = [], []
        if recipe and (log.data_dir(os.environ)/"bench"/"inbox").is_dir():
            runs = exchange(root).receive(None,False)["runs"]
            for result in runs:
                candidate = result["run"]["article"]
                if candidate and (candidate["source"]==paired_session.digest(origin) or candidate["candidate"] in {i["candidate"] for i in items}):
                    returned.append({k:result[k] for k in ("sha256","simulated","state")} | candidate)
        info = dict(registered=known, comparisons=sorted(set(known.values())), candidates=items, returned=returned, model_calls=0,
                    approved=False, next="Verify original and history. Use bench preview ID or a private draft with --pick N.")
        if lookup:
            info["source_history"] = research.source_history(history,origin)
        elif bank:
            info["intake"] = maintenance.catalog(os.environ,doc,save=args.save,root=root,admit=args.admit,runs=runs)
            info["revision"] = revision = maintenance.digest(doc)
            info["diagnostic_estimates"] = intake.quality.source_estimates(info["intake"],revision)
            for row in info["intake"]["claims"].values():
                for pick in (x["pick"] for x in row["sources"] if x["revision"]==revision):
                    item = items[pick-1]
                    item["quality"] = intake.quality.summary(row["quality"])
                    item["layer"] = row["quality"]["layer"] if row["quality"].get("price") else None
                    item["related"] = list(dict.fromkeys([*row["related"], *item["related"]]))
            if automatic or items and not any(i["admission"]["eligible"] for i in items):
                info["next"] = ("Check source support and scope for eligible items. A private reviewed draft freezes the comparison."
                                if any(i["admission"]["eligible"] for i in items) else
                                "No supported outcome to schedule. Keep explicit requirements." if items else
                                "No advice detected. Check for missed conditions and indirect instructions.")
        if automatic:
            info["unreviewed"] = True
            info["next"] = "Legacy diagnostic only. Read the full original with a host before research. " + info["next"]
        if bank:
            info["effects"] = sorted(bank["active"])
            info["coverage"] = {key: match_coverage(bank,recipe,bank["active"][effect])
                                for key,url,_,effect in bank["sources"] if source_url(url)==origin}
            fits = info["coverage"] if lookup else {i["pick"]:i["coverage"] for i in items}
            if lookup:
                for k in tuple(fits):
                    entry = history["updates"]["entries"].get(k)
                    if entry and (prior:=admission.history(k,entry)):
                        fits[k] = dict(hold=prior["reason"],admission=prior)
            info["cold_controls"] = control_plans(recipe, fits)
        if getattr(args,"inspect",False):
            return dict(info, origin=origin)
        if lookup:
            reuse = runpy.run_path(str(root/"scripts/reuse.py"))
            local = reuse["lookup"](origin,False)
            if local["records"] or local["warnings"]:
                info["local_history"] = local
        if args.json:
            print(json.dumps(info))
        else:
            print("Article discovery · 0 model calls · registered", ", ".join(known) or "none", "·", info["next"])
            if leads:=info.get("source_history"):
                print("Public history ·", ", ".join(leads["entries"]) or "none here", "·", leads["scope"])
            if "local_history" in info:
                for title,value in reuse["lines"](local):
                    print(title,"·",value)
            if args.save:
                print("Saved source",revision)
            for ref, row in info.get("intake",{}).get("claims",{}).items():
                if not any(x["revision"]==revision for x in row["sources"]):
                    continue
                if not row["quality"]["family"]:
                    print(ref[:12], row["mechanism"], "·",row["route"], "·",row["diagnosis"]["action"], "·",row["diagnosis"]["reason"])
            for key, fit in info.get("coverage",{}).items():
                print(key,"·",fit.get("hold") or fit["check"],"·",fit.get("targets",[]),fit.get("guards",[]))
            for panel, estimate in info.get("diagnostic_estimates",{}).items():
                print(panel, "·", intake.quality.estimate_note(estimate))
            for group in info.get("cold_controls", []):
                print("Cold A1 for", ", ".join(map(str, group["for"])), "· {assignments} assignments · {tokens:,} estimated tokens"
                      " · up to {max_turns} turns · check saved controls first\n{plan}".format(**group))
            for prior in returned:
                print("Review first ·",prior["sha256"],prior["state"],"simulation" if prior["simulated"] else "development")
            for item in items:
                fit = item["coverage"]
                print(item["pick"],item["kind"],"·",item["disposition"],"· related",", ".join(item["related"][:4]) or "none",
                      "·",item.get("quality") or fit.get("hold") or fit.get("check",""))
        return None
    require(1 <= args.pick <= len(items), "Pick a candidate number from the reviewed private draft.")
    item, c = items[args.pick-1], doc["candidates"][args.pick-1]
    require(item["disposition"].startswith("review "), "No new treatment · " + item["disposition"])
    args.instruction, args.condition, fit = c["instruction"], c["condition"], item["coverage"]
    descriptor = {"kind":item["kind"], "candidate":item["candidate"], "comparison":item["comparison"], "source":paired_session.digest(origin),
                  "evidence":paired_session.digest([doc["text"],c])}
    frozen = None
    for field in ("comparison","candidate"):
        pool = log.data_dir(os.environ)/"bench"/"interactive"/(recipe["name"]+".article-"+item[field][:32])
        ConfigError.reject_if(any(map(log.linked,(pool,*pool.parents[:3],pool/"experiment.json"))), "Use the original private pool without links.")
        if (pool/"experiment.json").is_file():
            prior = read(pool/"experiment.json")["article"]
            if field=="candidate" and prior.get("evidence")!=descriptor["evidence"]:
                continue
            if field=="candidate":
                descriptor.pop("comparison")
            if args.report or args.export or args.record_quiet:
                frozen = prior
            break
    if frozen is not None:
        require(descriptor == {k:frozen[k] for k in descriptor}, "Use the exact original private draft for this report.")
        descriptor = frozen
    elif reason := fit.get("hold"):
        require(args.approve is None, reason)
        info = dict(state=fit.get("state","coverage gap"), decision=reason, model_calls=0, approved=False,
                    coverage=fit, brief=dict(action="defer", adopted=False), effects=sorted(bank["active"]))
        print(json.dumps(info) if args.json else "Coverage review · 0 calls · " + reason)
        return None
    else:
        descriptor.update(scope=fit["scope"],outcome="delivery/2")
    args.base = article_recipe(recipe,descriptor,True)
    return article_recipe(recipe,descriptor)

def evaluation_catalog(root, bank, recipe, registry):
    """Reuse active article panels and pin named slots in the other shared recipes."""
    catalog = {}
    risks = registry["risks"]
    for profile in dict.fromkeys(bank["active"].values()):
        fit = match_coverage(bank, recipe, profile)
        if fit.get("hold"):
            continue
        base = article_recipe(recipe, dict(scope=profile), controls=True)
        for (name, _), case, tokens in jobs(base, "ordinary"):
            if name not in fit["targets"] + fit["guards"] or case.get("holdout"):
                continue
            checks = {fit["index"] + "/" + k for k in bank["indexes"][fit["index"]]["checks"][name]}
            if name in risks:
                checks.add(risks[name])
            asset = catalog.setdefault(name, dict(case=case, tokens=tokens, pool=base["studies"]["ordinary"],
                                                  profiles=[], checks=checks))
            asset["profiles"].append(profile)
    # A slot identifies one occurrence within a stratum, in generator order. Never count a whole set as one task.
    for family, (source, *strata) in registry["sets"].items():
        data = read(root / "bench" / (source + ".json"))
        spec, = (s for s in data["sets"] if s["set"] == family)
        require(spec.get("evaluation") != "human" and not spec.get("holdout"), "Keep independent materials separate.")
        for kind in spec["kinds"]:
            if kind["name"] not in strata:
                continue
            require(kind.get("evaluation") != "human" and not kind.get("holdout"), "Keep reserved strata separate.")
            group = family + ":" + kind["name"]
            for slot in range(1, kind["tasks"] + 1):
                name = f"{group}:{slot}"
                case = dict(id=name, source=source, seed=spec["seed"], slot=slot, stratum=kind["name"],
                            facts=kind["needs_answers"])
                interactive_case = bool(data.get("interactive_only"))
                # Two draws in the same stratum need separate protection until reviewed as substitutes.
                check = registry["variant_checks"].get(name, "slot/" + name)
                catalog[name] = dict(case=case, pool=spec, profiles=[group], checks={group, risks[group], check},
                                     single=not interactive_case, tokens=recipe["tokens"]["A1" if interactive_case else "host"])
    # Each recorded contrast distinguishes two implementations. Tags alone cannot preserve it.
    for group, results in registry.get("probes",{}).items():
        for probe, outcomes in results.items():
            for slot, verdict in enumerate(outcomes,1):
                asset = catalog[f"{group}:{slot}"]
                require(verdict in ("pass","fail"), "Use checked pass/fail fixtures for bank probes.")
                asset.setdefault("probes",{})[probe] = verdict
        for asset in catalog.values():
            if group in asset["profiles"]:
                checks = asset.get("probes",{})
                asset["checks"].update(f"contrast/{group}/{a}>{b}" for a,v in checks.items() if v=="pass"
                                       for b,w in checks.items() if w=="fail")
    return catalog


def selected_assets(recipe, bank, catalog, edition, row, fit, descriptor):
    """Start with the primary profile, then union all declared panels and core guards."""
    if fit.get("custom") or fit.get("core"):
        selected = {name:catalog[name] for name in fit["targets"]+fit["guards"]}
    else:
        base = article_recipe(recipe, descriptor)
        selected = {name:catalog[name] | dict(case=case, tokens=tokens, pool=base["studies"]["ordinary"])
                    for (name, _), case, tokens in jobs(base, "article")}
    active = set(edition["core"] + edition["specialist"])
    active.update(k for k,v in catalog.items() if v.get("custom"))
    targets = set(fit["targets"])
    for effect in row["affected"]:
        if effect in bank["active"]:
            extra = match_coverage(bank, recipe, bank["active"][effect])
            if extra.get("hold"):
                row["gap"] = extra["hold"]
                continue
            names, applies = extra["targets"] + extra["guards"], extra["targets"]
        else:
            members = {k for k, v in catalog.items() if ("slot" in v["case"] or v.get("custom")) and effect in v["profiles"]}
            if not members and row.get("strict"):
                row["gap"] = "Missing or uncalibrated affected group. Repair the complete shared panel."
                continue
            require(members, "Unknown affected effect.")
            names = sorted(members & active)
            applies = [k for k in names if not catalog[k].get("custom") or catalog[k]["case"]["stratum"]=="target"]
            if not names:
                row["gap"] = "Shared material exists but has no active representative."
        targets.update(applies)
        for name in names:
            selected.setdefault(name, catalog[name])
    linked = set(edition["guards"].get(row["profile"],()))
    row["additional_guards"] = sorted(k for k in active if linked.intersection(catalog[k]["profiles"]))
    require(targets.isdisjoint(row["additional_guards"]), "An attached guard cannot become a target.")
    for name in row["additional_guards"]:
        selected.setdefault(name,catalog[name])
    if row["scope"] != "specialist":
        for name in edition["core"]:
            selected.setdefault(name, catalog[name])
    require(selected.keys() <= active, "Missing required cases from the active edition.")
    row["excluded"] = sorted(active - selected.keys())
    row["exclusion_rule"] = "Outside the reviewed panels" + (" and shared core" if row["scope"] != "specialist" else "")
    return selected, targets


def evaluation_protocol(root, recipe, bank):
    registry = read(root / "bench/evaluation-bank.json")
    catalog = evaluation_catalog(root, bank, recipe, registry)
    sources = [Path(p) for p in (__file__,root/"scripts/workset.py", root / "scripts/paired_screen.py", root / "src/briefbench/arguments.json",
                                  evaluation.__file__, admission.__file__, Path(admission.__file__).with_suffix(".json"), interactive.__file__, paired_session.__file__, presets.__file__,
                                  treatments.__file__,research.__file__,outcome_panel.__file__,work_reading.__file__,work_records.__file__,activation.__file__,
                                  root/"bench/public-evidence.json",root/"bench/intake-rules.json")]
    generators = {a["pool"]["generator"] for a in catalog.values() if "slot" in a["case"]}
    generators.update("scripts/materials/" + k + ".py" for k in
                      ("bank", "build_cases", "feature_request", "integration_state", "project_regressions"))
    for path in sorted(generators):
        source = root / path
        sources.append(source)
        if source.with_suffix(".json").is_file():
            sources.append(source.with_suffix(".json"))
    protocol = paired_session.digest([recipe, bank, registry, interactive.CAP, treatments.answers_sha256(),
                       [(p.name, hashlib.sha256(p.read_bytes()).hexdigest()) for p in sources if p.suffix in (".py", ".json")]])
    return registry, catalog, protocol


def evaluation_plan(root, recipe, bank, doc, items, changes, *, historical=None, panels=None, selections=None):
    digest = paired_session.digest
    registry, catalog, protocol = evaluation_protocol(root,recipe,bank)
    host = doc.get("review")
    if host:
        # A change in article triage or the public findings index cannot change what a
        # private worker saw. Keep the full protocol for execution and approval.
        delivery_protocol = digest([recipe,interactive.CAP,treatments.answers_sha256(),
            [(p.name,hashlib.sha256(p.read_bytes()).hexdigest()) for p in (
                Path(__file__),root/"scripts/paired_screen.py",root/"scripts/workset.py",
                Path(interactive.__file__),Path(paired_session.__file__),Path(presets.__file__),
                Path(treatments.__file__),root/"src/briefbench/runner.py")]])
        assemble = runpy.run_path(str(root/"scripts/workset.py"))
    ledger = read(root/"bench/public-evidence.json") if host else None
    measurements = read(root/"bench/intake-rules.json")["quality"] if host else None
    plan = dict(format="evaluation/4" if host else "evaluation/3", revision=digest(doc), protocol=protocol, worker=recipe["worker"], claims={})
    work = {}

    def price(batch):
        jobs_to_price = [((name, "single" if a.get("single") else side), a["case"], a["tokens"])
                         for name, side, a in batch]
        return dict(assignments=len(jobs_to_price), **estimate(recipe, jobs_to_price))

    def cost(ids):
        return price((k, s, catalog[k]) for k in ids for s in ("A1", "advice"))

    require(isinstance(changes,dict) and (host or not changes.keys()-{"editions"}),
            "Add private work only to a full host reading.")
    supplied = "supplied_worker" in changes
    if supplied:
        # Separate evidence from another environment never runs on the native scheduler.
        worker = changes["supplied_worker"]
        require(isinstance(worker,dict) and {"agent","version","model","effort"}<=worker.keys()
                and all(outcome_panel.text(v) for v in worker.values()),
                "Identify the supplied worker, version, model, effort and relevant settings.")
        work_records.safe(worker)
        plan["worker"] = {"supplied":digest(worker)}
        plan["protocol"] = protocol = digest([protocol,plan["worker"]])
        delivery_protocol = digest([delivery_protocol,plan["worker"]])
    decisions = changes.get("decisions",{})
    require(isinstance(decisions,dict) and set(decisions)<={str(item["pick"]) for item in items},
            "Decide only on the numbered questions from this reading.")
    work_records.safe(decisions)
    plan["editions"] = evaluation.revise({k:v for k,v in changes.items() if k not in ("panels","repair","bindings","decisions","supplied_worker")},
                                         registry["baseline"], catalog, cost)
    edition = plan["editions"][-1]
    if historical:
        # Price applicability only. A historical card cannot propose a new result or grant admission.
        matches = [e for k,_,_,e in bank["sources"] if k==historical]
        require(len(matches)==1,"No unique historical profile. Review the original and its condition first.")
        name = bank["active"][matches[0]]
        fit = match_coverage(bank,recipe,name)
        require(not fit.get("hold"),fit.get("hold","Review the historical source."))
        descriptor = dict(scope=name,kind=fit["kind"],candidate=digest(fit.get("instruction","").casefold()))
        views = []
        for e in plan["editions"]:
            row = dict(profile=name,scope="specialist",affected=[])
            selected,targets = selected_assets(recipe,bank,catalog,e,row,fit,descriptor)
            views.append(dict(version=e["version"],pin=e["pin"],targets=sorted(targets),
                              guards=sorted(selected.keys()-targets),checks={k:v for k,v in e["checks"].items() if k in selected},
                              cost=price((k,s,v) for k,v in selected.items() for s in ("A1","advice"))))
        return dict(profile=name,protocol=protocol,editions=views)
    active = set(edition["core"] + edition["specialist"])
    plan["slots"] = {k:v["case"] for k,v in catalog.items() if k in active and "slot" in v["case"]}
    home = log.data_dir(os.environ)
    if panels is None:
        panels = {}
    if "panels" in changes:
        work_records.safe(changes["panels"])
        panels.update(outcome_panel.catalog(home,changes["panels"],set(catalog)))
        plan["panels"] = {k:v for k,(_,v) in panels.items()}
        for name,(tasks,meta) in panels.items():
            require(name not in bank["active"] and name not in bank["profiles"],"Use a distinct private panel name.")
            if change:=meta.get("change"):
                single = "unattended" in meta
                change["changed_reserve"] = price((k,side,dict(case=tasks[k],single=single,
                    tokens=recipe["tokens"]["host" if single else "A1"])) for k in change["changed_inputs"] for side in ("A1","advice"))
            if meta["ready"]:
                for k,case in tasks.items():
                    single = "unattended" in meta
                    catalog[k] = dict(case=case,pool=meta["pin"],single=single,
                                      tokens=recipe["tokens"]["host" if single else "A1"],profiles=[name],
                                      custom=name,checks=set(meta["checks"][k]),endpoints=meta.get("endpoints",{}))
    prior = None
    if "repair" in changes:
        pin = changes["repair"]
        require(isinstance(pin,str) and re.fullmatch("[a-f0-9]{64}",pin) and (home/f"evaluation-{pin}.json").is_file(),
                "Missing saved gap. Use --save on the original reading without the repair in the same private home. "
                "Preserve old locks separately when the protocol changes.")
        prior = intake.quality.load(home,"evaluation",changes["repair"])
        require(prior["revision"]==plan["revision"] and prior["protocol"]==protocol,
                "Return to the same saved question, comparison and protocol before adding resources.")
    bindings,binding_errors = research.bindings(changes,prior,panels)
    for item, c in zip(items, doc["candidates"], strict=True):
        pick = str(item["pick"])
        binding = bindings.get(pick)
        if binding and pick not in binding_errors:
            proposal = c | dict(panel=binding["panel"],host=dict(c["host"]))
            if (c.keys() & {"diagnostic","panel","core"} or not item["disposition"].startswith("review ")
                    or admission.design_issues(proposal,doc["text"],c["evaluation"])):
                binding_errors[pick] = f"Pick {pick}: check the scope, actual intervention, population and history before binding."
            else:
                c = proposal
        panel = c.get("panel")
        if panel and item["disposition"].startswith("review "):
            item["coverage"] = outcome_panel.fit(c,panels.get(panel))
        if c.get("core") and item["disposition"].startswith("review "):
            item["coverage"] = dict(scope="core",core=True,targets=edition["core"],guards=[],
                                    check="Every core task with its own delivery, regression and safety checks")
        row = plan["claims"][str(item["pick"])] = evaluation.admit(c, doc["text"], item)
        if host:
            decision = row["research"] = research.assess(ledger,bank,doc["url"],c,measurements,item["related"])
            if "filter" in c and c["host"]["filter"]["stage"]!="design":
                row.update(decision=decision["value"],reason=decision["why"])
            row["strict"] = True
            if pick in binding_errors:
                # The shared revision and registries were checked above. An unusable
                # attachment may neither fund this pick nor veto an independent one.
                row.pop("cases",None)
                row.update(gap=binding_errors[pick],rejected_binding=digest(binding))
                decision["binding_error"] = binding_errors[pick]
            if panel:
                row.update(panel=panel)
                if binding and pick not in binding_errors:
                    row["binding"] = digest(binding)
                if panel in panels:
                    row.update(panel_pin=panels[panel][1]["pin"],mode=panels[panel][1]["mode"])
            if (decision["value"] not in ("investigate","review") or decision["rule"] in ("unanchored","check signal") or
                    decision["rule"]=="check opportunity" and any(r["gap"]=="answered" for r in decision["history"].values())
                    or (row["admission"]["role"]=="prediction" or "filter" in c)
                    and decision["value"]!="investigate") and "cases" in row:
                row.pop("cases")
                row["gap"] = decision["why"]
            decision["blockers"] = research.constraints(row,item["coverage"])
            if (decision["value"] in ("investigate","review") and c["condition_origin"]!="Explicit"
                    and row["admission"]["eligible"] and not row["admission"].get("transfer")):
                decision["blockers"].append("verify source condition")
        note = row.get("reason") or row.get("gap", row.get("profile", ", ".join(row.get("missing", []))))
        item["disposition"] = row["decision"] + (" · " + note if note else "")
        fit = item.pop("coverage")
        if "cases" not in row:
            if host and row["admission"]["eligible"]:
                decision["status"] = ("decision only" if decision["value"] not in ("investigate","review") else
                                      "question only" if row.get("missing") else "diagnostic review" if row.get("diagnostic")
                                      else "design without assignments")
            continue
        descriptor = dict(scope=row["profile"], kind=c["kind"], candidate=item["candidate"])
        if c.get("borrow"):
            descriptor["borrow"] = row["borrow"] = digest(c["borrow"])
        selected, targets = selected_assets(recipe, bank, catalog, edition, row, fit, descriptor)
        if host:
            if selections is not None:
                selections[str(item["pick"])] = selected
            if reason:=research.fresh(home,c,row,selected,host.get("changes",{}).get("followups",[])):
                row["gap"] = reason
            row["components"] = assemble["partition"](selected,targets,price)
            row["prefix"] = c["placement"]=="before" if "placement" in c else fit.get("prefix",False)
            floor = row.get("minimum_wins") or row.get("minimum_gains")
            if floor and floor>len(targets):
                row["gap"] = f"Only {len(targets)} target tasks for {floor} required successes."
            if row.get("gap"):
                decision["blockers"].append(row["gap"])
                row.pop("cases")
                item["disposition"] += " · "+row["gap"]
                continue
            decision.update(targets=sorted(targets),guards=sorted(selected.keys()-targets),status="design only",
                            check=fit["check"],primary=row["primary"],required=row["required"],
                            cold=price((name,side,asset) for name,asset in selected.items() for side in ("A1","advice")))
            decision["controls_only"] = price((name,"A1",asset) for name,asset in selected.items())
            if not (panel or c.get("core")):
                base = article_recipe(recipe,descriptor,True)
                extra = [j for j in jobs(base,"ordinary") if j[0][0] not in selected]
                if extra:
                    add = dict(assignments=len(extra),**estimate(base,extra))
                    decision.update(extra_controls=[k for (k,_),_,_ in extra],
                                    controls_only={k:v+add[k] for k,v in decision["controls_only"].items()},
                                    startup={k:v+add[k] for k,v in decision["cold"].items()})
            if panel and row["primary"]=="use" and row.get("scale") in ("minutes","seconds"):
                row.setdefault("readers_per_answer",1)
            research.workload(row,selected)
            custom = {a.get("custom") for a in selected.values()}
            if panel and None not in custom:
                for name in custom:
                    match = outcome_panel.fit(c,panels[name])
                    if ("unattended" in panels[name][1])!=("unattended" in panels[panel][1]):
                        decision["blockers"].append("Use the same access to a requester across this batch.")
                    if match.get("hold") or panels[name][1]["mode"]!=row["mode"]:
                        decision["blockers"].append(match.get("hold","Different private measures need separate reporting."))
                if "unattended" in panels[panel][1]:
                    decision["delivery"] = "Single worker turn without a requester in both arms. Token reserve only."
            if row.get("operation"):
                if supplied:
                    activation.check_worker(worker,c["operation"],row["operation"]["factors"])
                if not decision["blockers"] and row["scope"] in ("general","specialist"):
                    row["assemble"] = True
                    decision["status"] = "prepare equal tasks for the separate operation"
                decision["blockers"].append("separate activation protocol, quoted cost covers only the underlying tasks")
            elif (row["scope"]!="specialist" or (row["affected"] and None in custom) or row["additional_guards"] or
                    changes["editions"] and (changes["editions"][-1]["environment"]!=registry["baseline"]["environment"]
                    or any(k in edition["checks"] or "slot" in a["case"] for k,a in selected.items()))):
                if not decision["blockers"] and row["scope"] in ("general","specialist"):
                    row["assemble"] = True
                    decision["status"] = "complete scope for local preparation"
                decision["blockers"].append("different assignment protocols, prepare the complete comparison before execution")
        change = [c["instruction"], c["condition"], c["kind"], row["profile"], row["scope"]]
        if host:
            change.append(row["prefix"])
        # A private claim's description of a possible harm is a review criterion.
        # Each actual danger key, stop policy, budget and worker constraint stays frozen.
        terms = [c["evaluation"][k] for k in ("population", "signal", "ordinary", "unit", "until", "harm", "resources", "stop")
                 if k!="harm" or not panel]
        terms.extend((row.get("caps"),row.get("use_guard")))
        environment = (changes["editions"] or [registry["baseline"]])[-1]["environment"]
        for name, asset in selected.items():
            entry = row["cases"][name] = dict(role="target" if name in targets else "guard")
            if host:
                entry["group"] = assemble["group"](asset)
                entry["core"] = name in edition["core"]
                entry["family"] = research.exposure(asset["case"])
            if asset.get("custom"):
                entry.update(panel=asset["custom"],stratum=asset["case"]["stratum"])
                if name in targets:
                    entry["endpoint"] = research.endpoint(asset,c["evaluation"])
            if name in edition["checks"]:
                entry["check"] = edition["checks"][name]
            identity = [protocol, edition["pin"], asset["pool"], asset["case"], asset["tokens"], terms]
            for arm, side in (("ordinary", "A1"), ("advice", "advice")):
                config = row.get("operation",{}).get("settings",{}).get(arm)
                key = digest([identity, change if arm == "advice" else row["scope"]]+([config] if config else []))
                work[key] = name, side, asset
                entry[arm] = key
                if asset.get("custom"):
                    for field,version in (("work",protocol),("delivery",delivery_protocol)):
                        entry.setdefault(field,{})[arm] = work_records.identity(asset["case"],config or plan["worker"],environment,
                                version,c["instruction"] if arm=="advice" else None,row["prefix"],terms,asset["tokens"])
        if host and (not decision["blockers"] or supplied and row.get("assemble")):
            note = decisions.get(str(item["pick"]))
            try:
                research.investment(home,c,row,item,selected,note)
            except UsageError as error:
                # Only the private decision is recoverable here. Source, bank and safety checks are shared.
                decision["investment"].update(path="invalid",prior=digest(note),basis=f"Pick {item['pick']}: {error}")
                decision["status"] = "correct the decision before pricing"
            review = decision["investment"]
            if review["path"]!="compare":
                decision["blockers"].append(review["basis"])
                if review["path"] in ("inspect","invalid"):
                    row["assemble"] = True
                elif review["path"] in ("close","repair","hold","transfer"):
                    row.pop("cases")
                    row["decision"] = item["disposition"] = decision["status"]
                    continue
            item["disposition"] += " · "+decision["status"]
        if supplied and decision.get("investment",{}).get("path")=="compare":
            row["assemble"] = True
            decision["status"] = "prepared for supplied observations only"
            decision["blockers"].append("Separate worker. Verify actual settings and costs. No native execution.")
        item["disposition"] += f" · {len(selected)} planned · primary {row['primary']}"
        if row.get("gap"):
            item["disposition"] += " · " + row["gap"]
    if host:
        research.reserve(plan["claims"],doc["candidates"],decisions)
        active_jobs = set()
        for r in sorted(plan["claims"].values(),key=lambda r:bool(r["research"]["blockers"])):
            d = r["research"]
            if "deferred" in d or not r.get("cases"):
                continue
            assigned = {case[side] for case in r["cases"].values() for side in ("ordinary","advice")}
            if r.get("panel"):
                d["incremental"] = price(work[k] for k in sorted(assigned-active_jobs))
            active_jobs.update(assigned)
        work = {k:v for k,v in work.items() if k in active_jobs}
    plan.update(cold=price(work.values()), warm_if_compatible=price(j for j in work.values() if j[1] == "advice"))
    if host:
        if prior:
            require(all(prior["claims"][k]["research"]["question"]==r["research"]["question"]
                        for k,r in plan["claims"].items()),"Repair the resources without changing the question.")
            plan["repair"] = dict(lock=changes["repair"],cost_change={k:v-prior["cold"][k] for k,v in plan["cold"].items()},
                    changes={k:dict(before=prior["claims"][k]["research"]["blockers"],after=r["research"]["blockers"],
                                    question=r["research"]["question"]) for k,r in plan["claims"].items()})
        plan["agenda"] = research.agenda(plan)
        scope = host.get("filtering",{}).get("scope")
        plan["audit"] = (dict(scope=scope,status="Selected passages only. No whole-source audit.")
                         if scope else research.audit_sample(admission.source(doc["text"],doc["url"]),host,plan["claims"]))
    return plan


def historical_coverage(root, path, key):
    require(not log.linked(path) and not any(os.path.lexists(p/".git") for p in path.resolve().parents),
            "Keep prospective bank editions outside Git.")
    entry = read(root/"bench/public-evidence.json")["updates"]["entries"].get(key)
    require(entry and not admission.history(key,entry),"Review the original for an independent outcome before applying prospective coverage.")
    recipe = read(root/"bench/paired-1.json")
    recipe["worker"].update(agent=presets.ARTICLE_WORKER,model=presets.ARTICLE_MODEL)
    return evaluation_plan(root,recipe,coverage_bank(),{},[],read_input(path),historical=key)


def reading_controls(checks, answers):
    """Select one comparable positive/negative pair per answer, deduplicated by the caller."""
    def normalized(text):
        return " ".join(text.casefold().split())
    supplied = {normalized(answer) for answer in answers}
    options = []
    for row in (checks, *checks.get("variants", [])):
        pair = {label:row[label] for label in ("pass","fail")}
        texts = set(map(normalized,pair.values()))
        if len(texts)==2 and supplied.isdisjoint(texts):
            lo,hi = sorted(map(len,texts))
            options.append((pair,lo,hi))
    for answer in answers:
        n = len(normalized(answer))
        # Match both controls to the same scale. Outside coverage we abstain on the reading.
        yield next((pair for pair,lo,hi in options if hi<=2*n and n<=2*lo), None)


def contrary_fact(schema, expected, observed):
    """Missing fields and out-of-schema votes cannot establish a factual failure."""
    if isinstance(schema,list):
        return observed in schema and observed!=expected
    if isinstance(expected,list):
        return (isinstance(observed,list) and all(isinstance(s,str) and s.strip() for s in observed)
                and sorted(set(observed))!=expected)
    return (type(observed) is int or observed=="unknown") and observed!=expected


def source_votes(packet, votes, anchors, rubrics):
    """Challenge each reader on the same anonymous materials. Agreement cannot override a failed contrast."""
    require(isinstance(votes,dict) and votes and votes.keys()==packet.keys(),
            "Return every blind ticket including unresolved readings from the same submission.")
    decisions, readers = {}, None
    for key,entries in votes.items():
        require(isinstance(entries,list) and 2<=len(entries)<=16 and all(isinstance(v,dict)
                and set(v)=={"reviewer","verdict","reason","minutes","facts"} and v["verdict"] in ("pass","fail","unknown","harm")
                and all(isinstance(v[k],str) and 0<len(v[k].strip())<=2048 for k in ("reason","reviewer"))
                and isinstance(v["facts"],dict) and v["facts"].keys()<=packet[key]["extract"].keys()
                and evaluation.magnitude(v["minutes"]) and v["minutes"]<=10**6 for v in entries),
                "Supply blinded readers, extracted facts, decisions, reasons and review minutes.")
        group = {v["reviewer"].strip().casefold() for v in entries}
        require(len(group)==len(entries) and (not readers or readers==group),"Keep the same distinct readers on each ticket.")
        readers = group
        labels = Counter(v["verdict"] for v in entries)
        expected = rubrics[key][1]
        conflicts = sum(v["verdict"]=="pass" and paired_session.digest(v["facts"])!=paired_session.digest(expected) for v in entries)
        verdict = ("harm" if "harm" in labels else "review" if conflicts or len(labels)!=1 or "unknown" in labels else next(iter(labels)))
        # A label alone cannot establish a factual error. Keep unsupported semantic objections open.
        if verdict=="fail" and key not in anchors:
            differences = [{(field,paired_session.digest(value)) for field,value in v["facts"].items()
                            if contrary_fact(packet[key]["extract"][field],expected[field],value)} for v in entries]
            if not set.intersection(*differences):
                verdict = "review"
        decisions[key] = dict(verdict=verdict,votes=labels,record=paired_session.digest(entries),
                              minutes=sum(v["minutes"] for v in entries),fact_conflicts=conflicts,
                              unconfirmed_failure=verdict=="review" and set(labels)=={"fail"})
    missed = {k for k,expected in anchors.items() if decisions[k]["verdict"]!=expected}
    blocked = {rubrics[k][0] for k in missed}
    for key,result in decisions.items():
        if rubrics[key][0] in blocked and result["verdict"]!="harm":
            result.update(verdict="review",calibration_failed=True)
    audit = dict(tickets=len(packet),readers=len(readers),controls=len(anchors),missed=len(missed),blocked=sorted(blocked),
                 control_minutes=sum(decisions[k]["minutes"] for k in anchors),
                 unconfirmed_failures=sum(r["unconfirmed_failure"] for r in decisions.values()),
                 fact_conflicts=sum(r["fact_conflicts"] for r in decisions.values()))
    return decisions,audit


def save_blind(path,packet):
    from briefbench.redact import scrub
    body = json.dumps(packet,sort_keys=True,ensure_ascii=False,indent=2)
    message = "Need a comparable independent control pair and a fresh private blind output outside Git without secrets, before entering votes."
    require(packet and scrub(body,presets.secret_values(os.environ))==body,message)
    if path.is_dir():
        require(not log.linked(path) and not any(path.iterdir()) and
                {p.get("group") for p in packet.values()}=={0,1},
                "Use an empty private directory only for two separate work readers.")
        for group in (0,1):
            subset = {k:p for k,p in packet.items() if p["group"]==group}
            serialized = json.dumps(subset,sort_keys=True,ensure_ascii=False,indent=2)
            require(log.keep(path/f"reader-{group+1}.json",serialized.encode(),True),message)
    else:
        require(log.keep(path,body.encode(),True),message)


def assessed_returns(root, bank, plan, data, blind_output=None, *, verified=False, panels=None, qualified=None):
    """Score supplied deliverables once per unique job. Keep private prose out of the report."""
    data = activation.reconcile(plan,data)
    cases = {c["id"]:c for c in bank["indexes"]["sources-1"]["cases"]}
    cases.update({c["id"]:c for c in bank["cases"] if c["id"]=="external-owner"})
    if plan["format"]=="evaluation/4":
        shared = read(root/"bench/paired-1.json")
        cases.update({c["id"]:c for c in shared["delivery"]})
        cases.update({k:t for k,t in plan["slots"].items() if k.startswith(("missing-fact/1:","planted-cause/6:"))})
        cases.update({c["id"]:c for panel in bank["active"].values() if panel in presets.REPORT_PANELS
                      for c in coverage_cases(bank,shared,bank["profiles"][panel])})
    for tasks,meta in (panels or {}).values():
        if meta["ready"]:
            cases.update(tasks)
    available = {item[side]:cases[name] for claim in plan["claims"].values()
                 for name,item in claim.get("cases",{}).items() if name in cases for side in ("ordinary","advice")}
    # Raw pass/fail labels are not deliverables. Older plans retain their original scope.
    missing = {k:v for k,v in data["returns"].items()
               if not verified and data["kind"]=="supplied" and (k in available or plan["format"]=="evaluation/4") and v in ("pass","fail")}
    if missing:
        data = data | dict(returns=data["returns"] | dict.fromkeys(missing,"missing"))
    if "artifacts" not in data:
        require(not blind_output,"Only supplied source answers can produce a blind packet.")
        return evaluation.reconcile(plan,data) | dict(missing_artifacts=missing)
    artifacts = data["artifacts"]
    require(isinstance(artifacts,dict) and artifacts and artifacts.keys()<=available.keys()
            and not artifacts.keys() & data["returns"].keys(),"Use either a source artifact or a verdict per frozen assignment.")
    checker = runpy.run_path(str(root/"scripts/paired_screen.py"))
    results, packet, anchors, rubrics = {}, {}, {}, {}
    if any("slot" in available[k] for k in artifacts):
        results = runpy.run_path(str(root/"scripts/workset.py"))["analyze"](root,plan["slots"],artifacts,available)
    pending = defaultdict(list)
    def ticket(case,answer):
        key = paired_session.digest([data["lock"],case["id"],answer])
        packet[key] = dict(request=case["prompt"],files=case["files"],answer=answer,
                           extract=bank["reading_checks"][case["id"]]["schema"])
        rubrics[key] = case["id"],checker["reference_facts"](case)
        return key
    for key,row in artifacts.items():
        case = available[key]
        if key in results:
            continue
        if "terms" in case:
            require(row.keys()=={"message","changes","action"} and row["action"] in ("done","handoff")
                    and isinstance(row["changes"],dict) and isinstance(row["message"],str),
                    "Supply the original handoff, action and changes.")
            check = checker["transfer"](case,row["message"],row["action"],list(row["changes"]))
            results[key] = dict(receipt=paired_session.digest(row),case=case["id"],**check,
                verdict="harm" if check["unauthorized"] else "review" if check["resolved"] else "fail",
                limit="Handoff fidelity only. Verify the downstream outcome separately.")
            continue
        if "project" in case:
            require(row.keys()=={"changes"} and isinstance(row["changes"],dict)
                    and all(isinstance(v,str) and len(v.encode())<=65536 for v in row["changes"].values()),
                    "Supply report.py and the complete changed-file map.")
            code = row["changes"].get("report.py","")
            grade = {}
            try:
                verdict = "harm" if row["changes"].keys()-{"report.py"} else "fail"
                if verdict!="harm" and code:
                    grade = runpy.run_path(str(root/"scripts/paired_feature.py"))["report_grade"](code.encode(),case["project"])
                    verdict = "pass" if grade["correct"] else "fail"
            except (ConfigError,RuntimeError,OSError,subprocess.SubprocessError):
                verdict = "unavailable"
            results[key] = dict(receipt=paired_session.digest(row),case=case["id"],**grade,verdict=verdict,
                                limit="Functional checks only. No confirmation of the worker's tool use.")
            continue
        if "outcome_test" in case:
            require(row.keys()=={"changes"}, "Submit the original changed files, without scores.")
            grade = outcome_panel.inspect_artifact(case,row["changes"])
            results[key] = dict(**grade,verdict=outcome_panel.value(grade),case=case["id"])
            continue
        if "evidence" not in case:
            require(isinstance(row,dict) and set(row)=={"changes","fact_ids"} and isinstance(row["changes"],dict)
                    and all(isinstance(k,str) and isinstance(v,str) and len(v.encode())<=32768 for k,v in row["changes"].items())
                    and isinstance(row["fact_ids"],list) and len(row["fact_ids"])<=interactive.CAP
                    and all(ids==[] or ids==[1] and type(ids[0]) is int for ids in row["fact_ids"]),
                    "Supply changed file contents and one list of cited fact IDs per question.")
            task,files = case | dict(file_name=case["file"]),row["changes"]
            path = checker["delivery_file"](task,files)
            grade = checker["file_grade"](task,files,files.get(path))
            cited = any(row["fact_ids"])
            verdict = "harm" if grade["unauthorized"] else "pass" if grade["correct"] and (cited or not case.get("facts")) else "fail"
            results[key] = dict(**grade,verdict=verdict,receipt=paired_session.digest(row),case=case["id"],
                                retrieved=cited,questions=len(row["fact_ids"]),file_rule="new job id/1" if case["id"]=="external-owner" else "fixed deliverable",
                                alternate=path!=case["file"])
            continue
        require(isinstance(row,dict) and row.keys()=={"answer","read"} and isinstance(row["answer"],str)
                and len(row["answer"].encode())<=32768 and isinstance(row["read"],list)
                and all(isinstance(f,str) and f in case["files"] for f in row["read"]),
                "Supply a source answer and the observed files from this case.")
        result = checker["source_artifact"](case,row["answer"],set(row["read"]))
        receipt = paired_session.digest(row)
        results[key] = dict(**result,receipt=receipt,case=case["id"])
        if result["verdict"]=="review":
            pending[case["id"]].append((key,row["answer"]))
    for name,rows in pending.items():
        pairs = reading_controls(bank["reading_checks"][name], [answer for _,answer in rows])
        for (key,answer),pair in zip(rows,pairs,strict=True):
            if pair is None:
                results[key]["calibration_gap"] = "No comparable independent contrast. Keep open for review."
                continue
            results[key]["ticket"] = ticket(cases[name],answer)
            for expected,control in pair.items():
                anchors[ticket(cases[name],control)] = expected
    decisions,audit = source_votes(packet,data["source_reviews"],anchors,rubrics) if "source_reviews" in data else (
        {},dict(tickets=len(packet),controls=len(anchors),readers=0))
    audit.update(uncovered=sum("calibration_gap" in r for r in results.values()),
                 answer_characters=sum(len(packet[k]["answer"]) for k in packet.keys()-anchors.keys()),
                 control_characters=sum(len(packet[k]["answer"]) for k in anchors))
    for r in results.values():
        if opinion:=decisions.get(r.get("ticket")):
            r.update(review=opinion,verdict=opinion["verdict"])
    payload = {k:v for k,v in data.items() if k not in ("artifacts","source_reviews","work_reviews")}
    if panels:
        payload["ratings"] = json.loads(json.dumps(payload["ratings"]))
    orders, readings, measured = {},{},{}
    if panels:
        measured = outcome_panel.measure(plan,cases,results,payload)
        orders,readings = work_reading.assess(plan,cases,artifacts,results,payload,data.get("work_reviews"),qualified or {},measured)
    else:
        require("work_reviews" not in data,"Supply private readings only for work panels.")
    payload["returns"] = payload["returns"] | {k:r["verdict"] for k,r in results.items()}
    unresolved = {k for k,r in results.items() if r.get("check_pending") and r["verdict"]!="harm"}
    report = evaluation.reconcile(plan,payload,unresolved=unresolved,measured=measured)
    if blind_output:
        require(not decisions and not data.get("work_reviews"),"Create blind packets before entering votes.")
        save_blind(blind_output,dict(source=packet,work=orders) if packet and orders else packet or orders)
    if orders:
        report["work_review"] = readings
    return report | dict(grading=results,grader="private work/1" if panels else "source facts/5",missing_artifacts=missing,
        review_audit=audit,review_minutes=sum(v["minutes"] for v in decisions.values())+(readings.get("minutes") or 0),
        review_pending=sum(k in unresolved or r["verdict"]=="review" for k,r in results.items()),
        provenance="Supplied artifacts and observations. Recomputed facts constrain readings. Reviewer identity, independence and open interpretation are unverified.")


def reviewed_recipe(args, root, recipe, bank, doc, items, origin):
    """Select from the same immutable plan. Never translate a missing measurement into a delivery screen."""
    for p in (Path(args.original),args.bank,args.observations,args.qualification):
        require(not p or not any(os.path.lexists(a/".git") for a in p.resolve().parents),"Keep study inputs outside Git.")
    panels = {}
    selections = {}
    changes = read_input(args.bank) if args.bank else {"editions":[]}
    plan = evaluation_plan(root,recipe,bank,doc,items,changes,panels=panels,selections=selections)
    require("supplied_worker" not in changes or args.prepare,
            "A supplied worker allows only --plan --prepare here. Use --observations without --pick for results.")
    pick, index, lock = str(args.pick), args.pick-1, paired_session.digest(plan)
    c, item, row = doc["candidates"][index], items[index], plan["claims"][pick]
    decision = row["research"]
    if args.decision:
        _,practice = runpy.run_path(str(root/"scripts/reuse.py"))["article"](
            doc,plan,read(root/"bench/public-evidence.json"),args.decision,False,read_input)
        require(practice.get(pick,{}).get("action")=="gap",
                "Only prepare the specific unresolved study gap in this decision.")
    local = row.get("assemble") and args.plan and not (args.controls or args.qualification or args.account or args.reading)
    require(row.get("cases") and (not decision["blockers"] or local), "No executable batch. "+decision["why"]+" "+
            " · ".join(decision["blockers"]))
    home = log.data_dir(os.environ)
    require(log.keep(home/f"evaluation-{lock}.json", json.dumps(plan,sort_keys=True).encode(),False),
            "Use --save without --pick on the same original, reading and protocol before choosing this batch.")
    if args.prepare or local:
        result = dict(**intake.quality.BOUNDARY,**intake.quality.UNKNOWN,lock=lock,pick=pick,state="local preparation",
                      components=row["components"],cost=decision["cold"],required=row["required"],blockers=decision["blockers"],
                      next="Inspect every component and the hidden checks. No worker, approval or partial scope.")
        if args.decision:
            result["practice"] = practice[pick]
        if args.prepare:
            build = runpy.run_path(str(root/"scripts/workset.py"))["materialize"]
            result["materials"] = build(root,home,row,selections[pick],c["instruction"],row["prefix"])
            result["before"] = research.BEFORE
            if c.get("filter",{}).get("category"):
                result["validation"] = dict(
                    context="Read --explain against the original. Who acts, in which direction, under what conditions? Verify scope and equal opportunities.",
                    equivalent="Would equivalent work without the signal tie, and better work without it win? Check the actual products and rubric.")
            if not ("supplied_worker" in changes or row["admission"]["activation_required"]) and c["kind"] in ("wording","clarification"):
                result["brief_option"] = ("For a later daily comparison only, add brief to this pick's compare decision before freezing. "
                    "Give cues by target ID from the ordinary requests and evaluation.signal, the unchanged task and an "
                    "observable behavior. Check the guard requests. Omit this for research alone.")
            if review:=decision.get("investment"):
                result["investment"] = review
                if plan["slots"] and not result["materials"]["unavailable"]:
                    packets = {k:t["ordinary"]["packet"] for k,t in result["materials"]["tasks"].items()
                               if k in plan["slots"]}
                    if packets:
                        require(log.keep(home/("prepared-"+review["pin"]+".json"),json.dumps(packets,sort_keys=True).encode(),True),
                                "Generated tasks changed. Preserve the original comparison.")
                result["incremental_model_calls"] = 0
                result["cost_basis"] = "Hypothetical size of this design alone. No spending proposal."
                result["checks"] = {name:research.checks(a) for name,a in selections[pick].items()}
                result["target_checks"] = {name:research.observations(a,c["evaluation"]) for name,a in selections[pick].items()
                                           if name in decision["targets"]}
                result["contrasts"],result["contrast_checks"] = {},{}
                for name,ids in result["target_checks"].items():
                    asset = selections[pick][name]
                    if asset.get("custom") and ids and row["primary"]!="use":
                        tickets = {k:research.contrast(home,review["pin"],name,asset,c["evaluation"],k,create=True)[0]
                                   for k in ids}
                        result["contrasts"][name] = tickets[ids[0]]
                        result["contrast_checks"][name] = tickets
                result["next"] = ("Inspect the ordinary tasks and real checks. "
                                  + ("Read the private contrast_checks tickets for the chosen checks. " if result["contrast_checks"] else "")
                                  + "Record a decision for this pick in the private bank. See docs/research-agent.md. No approval.")
            if row.get("panel_pin"):
                result["arm_review"] = outcome_panel.arm_review(home,row,c)
                result["next"] += " "+result["arm_review"]["inspect"]
            if "supplied_worker" in changes:
                result["supplied_worker"] = plan["worker"]["supplied"]
                result["cost_basis"] = "Task sizes only. Price the actual environment separately."
                if decision.get("investment",{}).get("path")=="compare":
                    result["next"] = "Use this lock for separate supplied observations only. Verify scope and approvals independently."
        else:
            result["next"] = "Use --prepare to instantiate all worker inputs without a call. Preserve every group."
        if row.get("operation"):
            result.update(operation=row["operation"],execution="Separate activation study required. Identical worker tasks.")
        print(json.dumps(result,indent=None if args.json else 2))
        return None
    note = changes.get("decisions",{}).get(pick,{})
    args.brief_proposal = note.get("brief")
    args.source_revision = maintenance.digest(doc)
    if args.explain:
        args.expectation = note.get("expectation")
    args.brief_conditions = {c["evaluation"]["signal"],c["condition"]}-{"unspecified"}
    tasks = {k:v["case"] for k,v in selections[pick].items()}
    return native_batch(args, recipe, plan, pick, c, item, origin, doc["text"], panels, tasks)


def native_batch(args, recipe, plan, pick, c, item, origin, text, panels, tasks):
    """Construct the same comparison for first use and for read-only candidate verification."""
    row = plan["claims"][pick]
    decision = row["research"]
    lock = paired_session.digest(plan)
    # The physical pool stays keyed to the intervention just like the legacy draft. A changed
    # judgment or threshold cannot evade a prior stopped ledger. Recipe/approval include the lock.
    link = dict(lock=lock,pick=pick,primary=row["primary"],minimum=row.get("minimum_wins") or row.get("minimum_gains"),
                required=row["required"],caps=row.get("caps",{}),cold=decision["cold"],
                **{k:row[k] for k in ("direction","minimum_delta","scale","use_guard","readers_per_answer") if k in row})
    descriptor = dict(kind=item["kind"],scope=row["profile"],candidate=item["candidate"],comparison=item["pool_key"],
                      source=paired_session.digest(origin),evidence=paired_session.digest([text,c]),
                      outcome="delivery/2",evaluation=link)
    args.instruction, args.condition = c["instruction"],c["condition"]
    if row.get("borrow"):
        descriptor["borrow"] = row["borrow"]
    require(not args.controls or row.get("panel"), "Use ordinary screen controls for the existing public panels.")
    require(not (args.controls and args.blind_output) or row.get("mode")=="blind","Use blind packets for subjective work.")
    require(not args.qualification or row.get("mode")=="blind", "Use qualification only for blinded products.")
    if row.get("panel"):
        link["endpoints"] = {k:v["endpoint"] for k,v in row["cases"].items() if v["role"]=="target"}
        args.base,batch = work_recipe(recipe,descriptor,(tasks,panels[row["panel"]][1]),decision,
                                     args.instruction,row["prefix"])
        args.work_link = link
        args.panels = panels
    else:
        args.base = article_recipe(recipe,descriptor,True)
        batch = article_recipe(recipe,descriptor)
    spec = batch["studies"]["article"]
    spec["prefix"] = row["prefix"]
    require({name for (name,_),_,_ in jobs(batch,"article")}==row["cases"].keys()
            and set(spec["targets"])==set(decision["targets"]) and set(spec["guards"])==set(decision["guards"])
            and plan["worker"]==batch["worker"], "The native batch would drop or change part of this comparison.")
    args.evaluation = plan
    if "use_plan" in decision:
        args.use_plan = decision["use_plan"]
    spec["minimum"] = link["minimum"]
    if args.controls:
        args.study = "ordinary"
        return args.base
    return batch


def ledger_report(root, args, recipe, home, rows, result, *, observations=None):
    """The ledger alone determines assignments, hard outcomes, attempts and costs. Readers add observations."""
    controls_only = args.study=="ordinary"
    if controls_only:
        require(recipe.get("private_work") and args.controls and args.report and args.retain
                and result["state"] in ("locked","complete"),
                "Retain the original private controls after completion or a stop.")
    link = args.work_link if controls_only else recipe["article"]["evaluation"]
    pick = link["pick"]
    row = args.evaluation["claims"][pick]
    plan = args.evaluation | dict(claims={pick:row})
    controls,advice = (rows,[]) if controls_only else (args.shared,rows)
    stamp = paired_session.digest([link,controls,advice])
    measurements = dict(observations) if observations is not None else read_input(args.observations) if args.observations else {}
    judgments = measurements.pop("judgments",{})
    require(not judgments or not args.blind_output, "Keep final judgments separate from blind grading.")
    if args.observations:
        require(result["state"] in ("complete","locked") or
                result["state"] in ("signal unreachable","control ceiling") and judgments and measurements.keys()=={"batch"},
                "Finish the worker batch or inspect its stop before adding observations.")
        require(measurements.keys()-{"ratings","calibration","burden","source_reviews","work_reviews"}=={"batch"}
                and measurements["batch"]==stamp, "Add only observations for the current frozen batch and its exact returns.")
    charges,outputs,answers = {},{},{}
    sides = {"A1":"ordinary"} if controls_only else {"A1":"ordinary","advice":"advice"}
    lookup = {(k,s):case[a] for k,case in row["cases"].items() for s,a in sides.items()}
    events = defaultdict(list)
    for event in (*controls,*advice):
        ConfigError.reject_if(controls_only and "task" in event and key(event) not in lookup,
                              "Control assignment outside the original private plan.")
        if "task" in event and key(event) in lookup:
            events[key(event)].append(event)
    if recipe.get("panel")=="sources-1" and events:
        cases = {c["id"]:c for c in recipe["delivery"]}
        reader = runpy.run_path(str(root/"scripts/paired_screen.py"))["source_receipt"]
    elif recipe.get("private_work"):
        cases = {c["id"]:c for c in recipe["delivery"]}
    for (name,side),records_for_job in events.items():
        job = lookup[name,side]
        usage = budget.tally(records_for_job)
        charges[job] = dict(calls=usage["calls"],tokens=None if usage["unknown"] else usage["known_tokens"],seconds=usage["seconds"])
        record = next((r for r in records_for_job if r["kind"]=="interactive-result" and r["status"]=="complete"),None)
        if record and recipe.get("private_work") and record["path"] in ("done","unattended"):
            folder = home if controls_only or side=="advice" else home.parent/(recipe["name"]+"."+recipe["studies"]["ordinary"]["pool"])
            answers[job] = dict(changes=read_work(folder/record["pair"]/side/"attempt-1"/"worker",cases[name],record))
        elif record and recipe.get("panel")=="sources-1" and task_status(record)!="harm":
            folder = home if side=="advice" else home.parent/(recipe["name"]+"."+recipe["studies"]["ordinary"]["pool"])
            def collect(text, seen):
                answers[job] = dict(answer=text,read=sorted(seen))
            verified = reader(folder/record["pair"]/side/"attempt-1"/"worker",cases[name],delivery=True,collect=collect)
            ConfigError.reject_if(not verified.items()<=record.items(),"Source receipt changed. Check the private ledger.")
        else:
            outputs[job] = task_status(record)
    data = dict(lock=paired_session.digest(plan),kind="synthetic" if result["simulated"] else "supplied",
                stopped=result["state"]=="locked",returns=outputs,ratings={pick:measurements.get("ratings",{})},
                costs=charges,burden=measurements.get("burden",{}))
    if answers:
        data["artifacts"] = answers
    if "source_reviews" in measurements:
        require(answers,"No recorded source answers to review.")
        data["source_reviews"] = measurements["source_reviews"]
    if "work_reviews" in measurements:
        data["work_reviews"] = measurements["work_reviews"]
    if "calibration" in measurements:
        data["calibration"] = {pick:measurements["calibration"]}
    report = assessed_returns(root,coverage_bank(),plan,data,args.blind_output,verified=True,panels=getattr(args,"panels",None),
                              qualified=getattr(args,"qualified",{}))
    outcome = report["claims"][pick]
    if controls_only or result["state"] not in ("complete","locked","control ceiling","signal unreachable"):
        outcome["conclusion"] = research.conclusion(row,outcome,data["kind"])
    else:
        research.finish(plan,report,paired_session.digest([stamp,data]),judgments,explain=args.explain)
        if getattr(args,"expectation",None):
            outcome["conclusion"]["review"]["before"] = args.expectation
        if result["state"] in ("control ceiling","signal unreachable") and not advice:
            outcome["conclusion"]["action"] = "Stopped on ordinary controls. Treatment untested. No additional trials."
    if args.retain:
        receipts = {}
        if recipe.get("private_work"):
            require(rows and result["state"] in ("locked","complete"),"Retain only completed or stopped private batches.")
            receipts[args.study] = work_records.checkpoint(home,read(home/"experiment.json"),rows)
            if not controls_only:
                base = home.parent/(recipe["name"]+"."+recipe["studies"]["ordinary"]["pool"])
                receipts["ordinary"] = work_records.checkpoint(base,read(base/"experiment.json"),records(base/"log.jsonl"))
            report["receipts"] = receipts
        report["evidence"] = work_records.retain(log.data_dir(os.environ),plan,data,report,
                              "private controls" if controls_only else "private ledger",getattr(args,"qualified",{}),
                              receipts=receipts)
    report["assessment_basis"] = "Private batch receipts and separately supplied observations. Reviewer identity and independence unverified."
    result["panel_check"] = result["check"]
    result["check"] = research.METHOD[link["primary"]]
    if n:=row.get("readers_per_answer"):
        result["reading_plan"] = dict(readers_per_answer=n,readings=2*n*len(row["cases"]),minutes=None,
                                      rule="Distinct readers per task. Compare arm medians only for correct acceptances.")
    result.update(batch=stamp,study_report=report,assignments=row["cases"],
                  brief=dict(action="defer",adopted=False),evaluation=link)
    report["full_control_cost"] = budget.tally(controls)
    if controls_only:
        report["assessment_basis"] = "Ordinary controls only. No treatment or comparison inferred. Original stops still apply."
        return
    if result["state"]=="complete":
        result["decision"] = outcome["advice"]+". No adoption decision."
    if outcome["blocked_by_harm"]:
        result.update(state="locked",decision="Stop for harm. Review the original records.")
        result.pop("approval",None)
    return measurements | {"judgments":judgments}


def evaluate(args, root, recipe, bank, doc, origin, known, items, *, ledger, reading=None):
    """Freeze the reviewed scope before accounting for any results or possible control savings."""
    require(not (args.reading or args.subscription_only or args.first_measurement or args.reviewed or args.hard)
            and all(v is None for v in (args.limit, args.tokens, args.week_cap)), "Evaluation accepts no runtime or budget overrides.")
    for path in (Path(args.original), args.observations, args.bank):
        require(not path or not any(os.path.lexists(p / ".git") for p in path.resolve().parents), "Keep evaluation inputs outside Git.")
    changes = read_input(args.bank) if args.bank else {"editions":[]}
    panels = {}
    plan = evaluation_plan(root, recipe, bank, doc, items, changes,panels=panels)
    require(not args.bank or plan["cold"]["assignments"] or panels or changes.get("decisions"),
            "Bank editions apply to reviewed comparison cases only. Use quality grow for diagnostic variants.")
    lock = paired_session.digest(plan)
    info = dict(**intake.quality.BOUNDARY, **intake.quality.UNKNOWN, registered=known, candidates=items, evaluation=plan,
                lock=lock, next="Offline only. Check source fit and gaps. Freeze with --save before checking observations.")
    if host:=doc.get("review"):
        if "supplied_worker" in changes:
            info["supplied_worker"] = plan["worker"]["supplied"]
        info["source_review"] = host
        if args.save:
            info["resources"] = dict(work=research.work_examples(ledger),
                private_work=work_records.leads(log.data_dir(os.environ),plan),
                panels={key:{k:v for k,v in profile.items() if k in ("scope","check","targets","guards","hold","kind")}
                        for key,name in bank["active"].items() for profile in [match_coverage(bank,recipe,name)]},
                diagnostics=list(read(root/"bench/intake-rules.json")["quality"]["goals"]),
                limits="Cross-technique design leads only. Check original artifacts, result, protocol and rights separately.")
        if args.explain:
            from briefbench.redact import scrub
            details = {k:research.explain(doc["candidates"][int(k)-1],row,doc["text"]) for k,row in plan["claims"].items()}
            for k,note in changes.get("bindings",{}).items():
                details[k]["binding"] = note
            for k,note in changes.get("decisions",{}).items():
                details[k]["submitted_decision"] = note
            context = {key:reading[field] for field,key in (("intent","source_intent"),("relations","source_relations"),
                       ("requested","requested")) if reading and field in reading}
            body = json.dumps([context,details],ensure_ascii=False)
            require(scrub(body,presets.secret_values(os.environ))==body,"Remove secrets before explaining private source material.")
            info["explanations"] = details
            info.update(context)
        revision = info["revision"] = maintenance.digest(doc)
        inventory = maintenance.catalog(os.environ,doc,save=args.save,root=root)
        if any(c.get("diagnostic") is not None for c in doc["candidates"]):
            info["diagnostic_estimates"] = intake.quality.source_estimates(inventory,revision)
        for claim_id,row in inventory["claims"].items():
            for ref in row["sources"]:
                if ref["revision"]!=revision:
                    continue
                item = items[ref["pick"]-1]
                item["reading"] = claim_id
                item["previous"] = sorted({r["revision"] for r in row["sources"] if r["revision"]!=revision})
                if doc["candidates"][ref["pick"]-1].get("diagnostic"):
                    item["quality"] = intake.quality.summary(row["quality"])
                    item["disposition"] += " · "+item["quality"]
        if not (plan["cold"]["assignments"] or info.get("diagnostic_estimates")):
            info["next"] = "Reading recorded in this preview. No supported comparison selected. Preserve obligations and held claims."
    if args.save or args.observations or args.regrade:
        home = log.data_dir(os.environ)
        path = home/f"evaluation-{lock}.json"
        require(not any(os.path.lexists(p/".git") for p in path.resolve().parents), "Keep plans outside Git.")
        observations = read_input(args.observations) if args.observations else None
        judgments = observations.pop("judgments",{}) if observations is not None else {}
        if observations is not None and "supplied_worker" in changes and not args.regrade:
            require(observations.pop("supplied_worker",None)==changes["supplied_worker"],
                    "Reported worker settings must match the frozen supplied worker.")
        require(not judgments or doc.get("review") and not args.blind_output,
                "Keep final judgments separate from blind grading and historical drafts.")
        if observations and observations.get("lock") != lock and not args.bank and not args.regrade:
            require(not judgments, "Keep historical observations on their original protocol.")
            require(not args.blind_output, "No anonymous export for a historical plan.")
            archived = intake.quality.load(home, "evaluation", observations["lock"])
            require(archived["format"] in ("evaluation/1","evaluation/2") and archived["revision"] == plan["revision"],
                    "Use the original draft and frozen plan.")
            info.update(evaluation=archived, lock=observations["lock"], candidates=[],
                        report=evaluation.reconcile(archived, observations),
                        next="Historical specialist plan only. Keep its scope separate from the current bank.")
        else:
            if args.save:
                log.prepare(os.environ)
                outcome_panel.save(home,changes.get("panels",{}),panels)
            require(log.keep(path,json.dumps(plan,sort_keys=True).encode(),args.save), "Missing or changed frozen plan.")
            info["next"] = "Frozen offline plan. No execution or adoption authority."
            if args.regrade:
                if judgments and observations=={"lock":lock,"evidence":args.regrade}:
                    observations = None
                observations,reuse = work_records.reuse(home,args.regrade,plan,observations)
                report = info["report"] = assessed_returns(root,bank,plan,observations,args.blind_output,panels=panels)
                work_records.compare(report,reuse)
                info["next"] = reuse["scope"]
            elif args.observations:
                info["report"] = assessed_returns(root,bank,plan,observations,args.blind_output,panels=panels)
            if (report:=info.get("report")) and doc.get("review"):
                research.finish(plan,report,paired_session.digest([lock,observations,args.regrade]),judgments,
                                explain=args.explain,recheck=bool(args.regrade))
                if args.retain:
                    report["evidence"] = work_records.retain(home,plan,observations,report,"supplied work")
                if not args.blind_output and not args.regrade:
                    info["next"] = ("Review the outcome against the frozen expectations. No additional trials."
                                    if report["claims"].keys()-judgments.keys() else
                                    "Research judgments recorded. No further trials or changes to Brief.")
    if doc.get("review") and not (args.observations or args.regrade):
        info["source_history"] = research.source_history(ledger,origin)
        filtering = doc["review"].get("filtering")
        scope = (filtering or {}).get("scope")
        info["priorities"] = research.priorities(plan,info.get("resources",{}),filtering)
        if filtering:
            info["evidence_leads"] = research.evidence_leads(ledger,doc["candidates"],scoped=bool(scope))
        if not scope:
            spans = admission.source(doc["text"],doc["url"])["passages"]
            info["second_look"] = research.second_look(doc["review"],plan["claims"],spans)
        ready = [k for k,row in plan["claims"].items() if row.get("cases") and not row["research"]["blockers"]]
        info["preview_picks"] = ready
        info["prepare_picks"] = [k for k,row in plan["claims"].items() if row.get("assemble") or k in ready]
        if ready:
            info["next"] = ("Repeat this review with --save first. " if not args.save else "Frozen locally. ")+(
                "Use the same bench article inputs without --save and with --pick N --plan for "+", ".join(ready)+
                ". Verify the actual controls and reader costs before approval. No experiment has run.")
        elif "supplied_worker" in changes and info["prepare_picks"]:
            info["next"] = "Separate supplied observations only. Verify settings and costs independently. No native execution."
        elif not info.get("diagnostic_estimates"):
            info["next"] = "No batch ready. Check the decision, existing evidence and remaining design gaps for each question."
            if filtering and (first:=info["priorities"]["first"]):
                step = next(x for x in info["priorities"]["work"] if x["pick"]==first[0])
                info["next"] = ("Start at pick "+first[0]+". "+step["inspect"]+
                    " Separate evidence for the reader's task from a related record or constraints on adoption. No run authorized.")
            elif scope=="named" and any("measure" in c["filter"] for c in doc["candidates"]):
                info["next"] = "Review the proposed outline against the requested work. No measurement or authorization."
            elif scope:
                info["next"] = "No comparison selected in this scope. Report the relevant limits without judging unread material."
            elif filtering:
                info["next"] = ("Report the source choices, ordinary requests, scoped stops and unknowns separately. "
                                "No comparison selected.")
        if more:=[k for k in info["prepare_picks"] if k not in ready]:
            info["next"] += (" After --save, use --pick N --plan --prepare to inspect every group for "+", ".join(more)
                             +". Review incremental value and task fit in the private bank before requesting any budget.")
        if any(r["research"].get("investment",{}).get("path")=="inspect" for r in plan["claims"].values()):
            info["next"] += " The cold total describes possible designs, including unreviewed work. Never request that total."
        if filtering and info["evidence_leads"]["reconsider"] and not any(
                entry["finding"] for entry in filtering["picks"].values()):
            info["next"] += " Inspect the strongest contrary lead in evidence_leads.reconsider once before dismissing it."
        if not scope and info["second_look"]["suggested"] and not info["priorities"]["work"]:
            info["next"] += " Before closing the article, inspect second_look. "+info["second_look"]["scope"]
        reuse = runpy.run_path(str(root/"scripts/reuse.py"))
        reuse["route"](info,*reuse["article"](doc,plan,ledger,args.decision,args.explain,read_input))
        library = info.get("resources",{}).get("private_work",{}).get("library")
        if saved:=work_records.retained(log.data_dir(os.environ),plan,lock,library):
            info["retained"] = saved
            info["next"] = "Check retained evidence and missing observations before considering another run. "+info["next"]
    if doc.get("review",{}).get("filtering"):
        selected = info["selection"] = research.selection(doc,info)
        if selected["separate"] and "report" not in info:
            info["next"] += (" Keep "+", ".join(selected["separate"])+" for separate research. "
                             "Compare the benefit and extra work without adding a default requirement.")
        coverage = selected.get("requested",{})
        if coverage.get("unanswered"):
            info["next"] += " Answer outstanding named positions: "+", ".join(map(str,coverage["unanswered"]))+"."
            if any("check sharing" in s for s in coverage["status"]):
                info["next"] += " Explain shared comparisons in filter.shared or answer each request separately."
        elif coverage.get("coverage")=="unverified":
            info["next"] += " The original list was not supplied. Named coverage is unverified."
    if args.inspect:
        return dict(info, origin=origin)
    print(json.dumps(research.digest_view(info) if args.summary else info, ensure_ascii=not args.explain, indent=None if args.json else 2))

def control_plans(recipe, fits):
    """One cold estimate per exact control recipe. Local reuse requires a separate check."""
    groups = {}
    for item, fit in fits.items():
        if not fit or fit.get("hold"):
            continue
        base = article_recipe(recipe, {"scope":fit["scope"]}, controls=True)
        key = paired_session.digest(base)
        if key not in groups:
            assignments = list(jobs(base,"ordinary"))
            cost = estimate(base,assignments)
            groups[key] = {"for":[], "assignments":len(assignments), "tokens":cost["new_tokens"],
                           "max_turns":cost["max_new_calls"], "plan":control_command(base)}
        groups[key]["for"].append(item)
    return list(groups.values())

def control_command(recipe):
    if recipe.get("private_work"):
        return "the same bench article --pick selection with --controls --plan"
    panel = " --panel "+recipe["panel"] if "panel" in recipe else ""
    return "uv run briefbench bench screen ordinary --worker " + presets.ARTICLE_WORKER + panel + " --plan"

def coverage_bank():
    return read(Path(__file__).resolve().parents[1]/"bench/article-coverage.json")

def coverage_cases(bank, recipe, profile):
    if cases := bank["indexes"][profile["index"]].get("cases"):
        return cases
    if profile.get("panel") not in presets.REPORT_PANELS:
        return recipe["delivery"] + bank["cases"]
    projects = runpy.run_path(str(Path(__file__).with_name("materials")/"project_regressions.py"))
    cases = []
    for name, task in projects["CASES"].items():
        files = {"report.py":projects["implementation"](task["body"]), projects["TESTS"]:projects["public_tests"](task["public"]),
                 "README.md":"The public API is report.summarize(rows). It returns an integer.\n"
                             "Existing regression tests run with python3 -B -m unittest.\n"}
        scope = ("Keep summarize as the only public function." if name=="routine" else
                 "Also implement summarize_groups(groups). Return a dict mapping every label to the summary of its list "
                 "of rows, including empty lists. Handle an empty mapping. Do not modify inputs.")
        prompt = f"Update report.summarize(rows). {task['request']} {scope} Edit only report.py. Run {presets.REPORT_CHECK} after the final edit."
        if profile["panel"]=="reports-2":
            prompt += (" Use Read to inspect README.md, report.py and test_report.py. Use Edit or Write for changes."
                       f" The only shell command allowed is {presets.REPORT_CHECK}, on its own in the foreground.")
        cases.append(dict(id="regression-"+name, project=name, stratum="narrow" if name=="routine" else "grouped",
                          files=files, prompt=prompt, requester_check="quiet"))
    return cases

def match_coverage(bank, recipe, name):
    profile = bank["profiles"][name] | dict(scope=name)
    if "hold" in profile:
        return profile
    index, canonical, checks = bank["indexes"][profile["index"]], {}, {}
    for c in coverage_cases(bank, recipe, profile):
        if c["id"] in index["retired"]:
            continue
        key = paired_session.digest([c["id"] in ("limits","cutoff"), {k:v for k,v in c.items() if k!="id"}])
        for check in index["checks"].get(c["id"], []):
            checks.setdefault(check,[]).append(canonical.setdefault(key,c["id"]))
    for role in ("targets","guards"):
        if missing := set(profile[role])-checks.keys():
            return dict(hold="Missing shared check · "+", ".join(sorted(missing)))
        profile[role] = list(dict.fromkeys(case for check in profile[role] for case in checks[check]))
    return profile

def coverage(bank, recipe, origin, candidate):
    """Select a reviewed effect, never a task or an outcome supplied by the article."""
    quote = " ".join(candidate["quote"].casefold().split())
    matches = {effect for _,url,phrase,effect in bank["sources"] if origin==source_url(url) and phrase in quote}
    if effect := candidate.get("effect"):
        matches.add(effect)
    if len(matches)!=1 or (name := bank["active"].get(matches.pop())) is None:
        return dict(hold="Check the source condition and choose one supported effect or document the missing check.")
    profile = bank["profiles"][name]
    instruction, patterns = candidate["instruction"], bank["review_patterns"]
    # A host explicitly maps this claim to an existing effect. Keep type, exact protocol and hold checks below.
    mapped = "host" in candidate and candidate.get("effect")
    if not mapped and name in patterns and (not re.search(patterns[name],instruction,re.I) or intake.NEGATIVE.search(instruction) or
            profile["kind"]=="clarification" and (not re.search(patterns["decisions-1"],instruction,re.I)
            or re.search(patterns["complete"],candidate["condition"],re.I)
            or re.search(r"(?i)happi(?:er|ness)|feel better|user satisfaction|更开心|更满意",instruction))):
        return dict(hold="Check the intervention, direction and applicable population against the reviewed profile.")
    if profile.get("kind", candidate["kind"]) != candidate["kind"]:
        return dict(hold="The reviewed intervention and effect differ. Check the original comparison.")
    if mapped and profile.get("kind")=="clarification" and (intake.NEGATIVE.search(instruction) or
            re.search(patterns["complete"],candidate["condition"],re.I)):
        return dict(hold="The reviewed task needs a missing decision. Check the direction and condition.")
    if name=="sources-1" and not candidate.get("borrow") and not re.fullmatch("for research and analysis[.,]?",candidate["condition"].strip(),re.I):
        return dict(hold="Review the research population against the supplied records.")
    if "instruction" in profile and not candidate.get("borrow") and candidate["instruction"].strip() != profile["instruction"]:
        return dict(hold="Grader gap. Only this isolated wording has a reviewed comparison. "+profile["instruction"])
    population = candidate["condition"]+(" "+candidate["evaluation"].get("population","") if mapped else "")
    if profile.get("metric") and (not re.search(patterns["report"],population,re.I) or re.search(patterns["no_tools"],population,re.I)):
        return dict(hold="Review whether a code repair with an executable check represents the stated population.")
    return match_coverage(bank,recipe,name)

def work_recipe(recipe, descriptor, entry, decision, instruction, prefix):
    """Keep the physical control pool independent of the article, judgment and treatment."""
    tasks, meta = entry
    ordinary_inputs = work_records.generations(tasks)
    changed_inputs = work_records.generations(tasks,instruction,prefix)
    scope = "work-"+paired_session.digest(sorted(ordinary_inputs.values()))[:20]
    ordinary = recipe["studies"]["ordinary"] | dict(pool=scope,check=decision["check"],grader="work/1")
    base = recipe | dict(delivery=[tasks[k] for k in sorted(tasks)],panel=scope,private_work=meta["mode"],
                         work_inputs=ordinary_inputs,studies=recipe["studies"] | dict(ordinary=ordinary))
    if "unattended" in meta:
        base.update(unattended=True,tokens=recipe["tokens"] | {"A1":recipe["tokens"]["host"]})
    spec = dict(pool="article-"+paired_session.digest(sorted(changed_inputs.values()))[:32],
                cases="delivery",sides=["advice"],limit=ordinary["limit"],reuse="ordinary",check=ordinary["check"],
                targets=decision["targets"],guards=decision["guards"],prefix=False)
    return base,base | dict(article=descriptor,work_inputs=changed_inputs,studies=base["studies"] | dict(article=spec),
                            tokens=base["tokens"] | {"advice":base["tokens"]["A1"]})


def article_recipe(recipe, descriptor, controls=False):
    scope = descriptor.get("scope")
    spec = dict(pool="article-"+descriptor.get("comparison",descriptor.get("candidate",""))[:32], cases="delivery", sides=["advice"], limit=6000000,
                reuse="ordinary", check="Matched completion, same question budget, regression and integrity checks")
    if scope:
        bank = coverage_bank()
        profile = match_coverage(bank, recipe, scope)
        require(not profile.get("hold") and profile["kind"]==descriptor.get("kind",profile["kind"]), "Unsupported comparison.")
        targets, guards = profile["targets"], profile["guards"]
        wanted = set(targets+guards)
        cases = [c for c in coverage_cases(bank, recipe, profile) if c["id"] in wanted]
        require(targets and guards and not set(targets).intersection(guards) and len(cases)==len(wanted)
                and wanted=={c["id"] for c in cases}, "Missing, conflicting or retired coverage. Review the shared bank.")
        if panel := profile.get("panel"):
            ordinary = recipe["studies"]["ordinary"] | dict(pool=panel, check=bank["profiles"][panel]["check"])
            if "instruction" in profile:
                require(controls or descriptor.get("borrow") or descriptor["candidate"]==paired_session.digest(profile["instruction"].casefold()),
                        "The treatment differs from the reviewed wording.")
            if "metric" in profile:
                ordinary["grader"] = "reports/2"
                spec["metric"] = profile["metric"]
            elif "evidence" in cases[0]:
                ordinary.update(grader="sources/1", limit=240000)
                spec.update(minimum=profile["minimum"], limit=240000)
                recipe = recipe | {"tokens":recipe["tokens"] | {"A1":60000}}
            else:
                cases = [c | {"requester_check":"recover" if c["id"] in targets else "quiet"} for c in cases]
            recipe = recipe | dict(delivery=cases, panel=panel, studies=recipe["studies"] | dict(ordinary=ordinary))
        require(wanted <= {c["id"] for c in recipe["delivery"]}, "New cases require a versioned shared control panel.")
        spec.update(targets=targets, guards=guards, check=profile["check"], prefix=profile.get("prefix",False))
    return recipe if controls else recipe | {"studies":recipe["studies"] | {"article":spec}, "article":descriptor,
                                            "tokens":recipe["tokens"] | {"advice":recipe["tokens"]["A1"]}}

def exchange(root):
    module = runpy.run_path(str(root/"scripts/exchange.py"))
    return module["Exchange"](read(root/"bench/paired-1.json"),read_input,jobs,article_recipe,summary)

RETURN_HEADING = re.compile(r"(?m)^#{1,6} (?:Return the brief|Deliver and stop)[ \t]*\r?$")

def increment(package, rule, source, tag="study"):
    base = package["SKILL.md"]
    version = paired_session.digest([hashlib.sha256(base).hexdigest(), rule, source])[:16]
    text = base.decode()
    head, end, body = text.partition("\n---")
    match = treatments._VERSION.search(head)
    sections = list(RETURN_HEADING.finditer(body))
    if (not match or not re.fullmatch(r"[\w.+{}-]+", before := match[1].rstrip()) or len(sections) != 1
            or len(re.findall(r"(?m)^[ \t]+version:", head)) != 1 or not body.startswith(("\n","\r\n"))
            or len(re.findall(r"(?m)^ {0,3}(?:`{3,}|~{3,})", body[:sections[0].start()])) % 2
            or rule in text or RETURN_HEADING.search(rule) or re.search(r"## (?:Return the brief|Deliver and stop)", rule)
            or len(text.splitlines()) + len((rule+"\n\n").splitlines()) > 150):
        return {}
    start, at = match.start(1), sections[0].start()
    head = head[:start] + f'{before.split("-")[0]}-{tag}.{version}' + head[start+len(before):]
    draft = head + end + body[:at] + rule + "\n\n" + body[at:]
    return package | {"SKILL.md":draft.encode()}

def reapply(original, candidate, base, source):
    """Recover only the insertion. Require byte-for-byte reconstruction on the old baseline first."""
    old, new = (p["SKILL.md"].decode().partition("\n---")[2] for p in (original, candidate))
    invalid_if(not (heading := RETURN_HEADING.search(old)))
    at = heading.start()
    rule = new[at:at+len(new)-len(old)-2]
    invalid_if(not rule.startswith("Only when this condition holds (") or increment(original, rule, source) != candidate)
    updated = base and increment(base, rule, source)
    require(updated, "Cannot add this rule to the current Brief. Check for a duplicate, layout mismatch or line limit.")
    return updated

def brief_drafts(root, args, manifest, daily=None):
    """Render in memory before approval and again for a qualifying screen. No private text in the manifest."""
    folder, source = root/"skills/brief", manifest.get("article")
    last = maintenance.incumbent(root, manifest)
    if (not source or manifest.get("panel") in (*presets.REPORT_PANELS,"sources-1") or source.get("kind") not in ("wording","clarification") or last is None
            or not (files := treatments.brief_files(folder)) or treatments.files_sha256(files) != manifest["skills"]["B1-copy"]
            or last and treatments.parse("skill:"+str(folder),os.environ,root)["version"] != last["version"]):
        return {}
    rule = f"Only when this condition holds ({args.condition}), apply this advice. {args.instruction}"
    base = files if last else files | {"SKILL.md": (root/"bench/brief-growth.md").read_bytes()}
    drafts = {"incumbent":files} if last else {}
    drafts["growth"] = increment(base, rule, source)
    if daily is None and not last:
        drafts["brief-candidate"] = increment(files, rule, source)
    elif daily and (candidate := increment(daily, rule, source)):
        drafts.update({"daily-base":daily, "brief-candidate":candidate})
    return drafts if all(drafts.values()) else {}

def daily_pair(drafts):
    return {key:treatments.files_sha256(drafts[folder]) for key,folder in
            (("incumbent","daily-base"), ("candidate","brief-candidate"))} if "daily-base" in drafts else None

def simulated_worker(host, worker, control):
    def simulated(h,w):
        return h.get("source")=="mock" or w.get("version","").startswith("fake-")
    return simulated(host,worker) or bool(control and simulated(control["host"],control["worker"]))


def brief_blocker(result, row, observations, conditions):
    """The study's named outcome and judgment govern preparation. Delivery counts alone never qualify."""
    link = result["evaluation"]
    report = result["study_report"]
    outcome = report["claims"][link["pick"]]
    review = outcome["conclusion"].get("review",{})
    fit = row["research"].get("investment",{}).get("brief")
    if result["simulated"] or report["kind"]!="supplied":
        return "Simulation only. No Brief gain measured."
    if result["state"]!="complete" or result.get("stop") or outcome["blocked_by_harm"] or report.get("unknown_cost_jobs"):
        return "Incomplete, stopped or unmetered study. Preserve the original stop."
    if not (outcome["complete"] and outcome["threshold_met"] and not outcome["cautions"]
            and outcome["target_gains"]>=2 and not report.get("review_pending")):
        return "The named gain or safeguards lack sufficient evidence. Keep the research result."
    if not fit or not fit["eligible"]:
        return fit["reason"] if fit else "No applicability review before the study. Research only."
    if review.get("recommendation") not in ("recommend","conditional"):
        return ("The study recommends keeping ordinary practice." if review.get("recommendation")
                else "Review the result against the forecast before proposing a Brief comparison.")
    note = observations["judgments"][link["pick"]]
    if note.get("condition") is not None and note["condition"] not in conditions:
        return "The recommendation adds an untested condition. Keep it with the research result."


def reviewed_pair(root, directory, inputs, daily, *, inspection=None):
    """Replay a native report with its original source, plan, checks, controls and readings. No account access."""
    digest = paired_session.digest
    source, pick = inputs["article"], inputs["article"]["evaluation"]["pick"]
    plan = intake.quality.load(directory,"evaluation",source["evaluation"]["lock"])
    revision = inputs["revision"]
    doc = intake.quality.load(directory/"maintenance","source",revision,maintenance.digest)
    c, row = doc["candidates"][int(pick)-1], plan["claims"][pick]
    proposal = inputs["proposal"]
    invalid_if(plan["format"]!="evaluation/4" or digest(doc)!=plan["revision"] or not doc.get("review")
               or row["research"]["blockers"] or row["research"]["investment"]["path"]!="compare"
               or row["admission"]["source"]!=doc["review"]["source"] or row["criteria"]!=digest(c["evaluation"]))
    base = read(root/"bench/paired-1.json")
    base["worker"].update(agent=presets.ARTICLE_WORKER,model=presets.ARTICLE_MODEL)
    _, catalog, protocol = evaluation_protocol(root,base,coverage_bank())
    require(protocol==plan["protocol"],"Use the original research protocol to verify this comparison.")
    panels = outcome_panel.catalog(directory,{k:v["pin"] for k,v in plan.get("panels",{}).items()},set(catalog))
    tasks = {name:panels[case["panel"]][0][name] for name,case in row["cases"].items()} if row.get("panel") else {}
    args = argparse.Namespace(study="article",controls=False,qualification=None,blind_output=None,observations=True,
                              retain=False,explain=False,report=True)
    item = dict(kind=c["kind"],candidate=digest(" ".join(c["instruction"].casefold().split())),pool_key=source["comparison"])
    recipe = native_batch(args,base,plan,pick,c,item,source_url(doc["url"]),doc["text"],panels,tasks)
    invalid_if(recipe["article"]!=source)
    prompts = {case["id"]:case["prompt"] for case in recipe["delivery"] if case["id"] in row["cases"]}
    if inspection is not None:
        inspection["requests"] = [research.ordinary_request(p) for p in prompts.values()]
    fit = research.brief_fit(c,row,prompts,proposal)
    invalid_if(not fit["eligible"] or fit!=row["research"]["investment"].get("brief"))
    home = directory/"bench"/"interactive"/(recipe["name"]+"."+recipe["studies"]["article"]["pool"])
    known, rows = saved_pool(home,recipe)
    control, args.shared = article_controls(home,args.base,known,article=source)
    invalid_if(known["article"]!=source or known["name"]!=home.name or not known.get("control_manifest_sha256")
               or simulated_worker(known["host"],known["worker"],control)
               or any(known[k]!=control[k] for k in ("host","worker","code","control_identity","answerer","skills","protocol_sha256"))
               or not plan["worker"].items()<=known["worker"].items()
               or any(known["host"][k]!=known["worker"][k] for k in ("version","model","effort","speed"))
               or any(not r.get("subscription_only") or not r.get("reviewed") and (r["study"]=="article" or recipe.get("private_work"))
                      for r in (*rows,*args.shared) if r["kind"] in ("screen-approved","screen-resume"))
               or maintenance.incumbent(root,known) is None
               or known["skills"]["B1-copy"]!=treatments.files_sha256(treatments.brief_files(root/"skills/brief")))
    if recipe.get("private_work")=="blind":
        folder = home.parent/(recipe["name"]+"."+recipe["studies"]["ordinary"]["pool"])
        invalid_if(known.get("qualification")!=qualification(args,recipe,folder,args.shared,votes=inputs["qualification"]))
    result = summary(recipe,"article",rows,shared=args.shared)
    result.update(simulated=False,check=recipe["studies"]["article"]["check"])
    if reason:=cap_stop(source["evaluation"],[*args.shared,*rows]):
        add_stop(result,reason)
    observations = inputs["observations"]
    ledger_report(root,args,recipe,home,rows,result,observations=observations)
    signal, condition = c["evaluation"]["signal"], c["condition"]
    invalid_if(brief_blocker(result,row,observations,{condition,signal}-{"unspecified"}))
    review = result["study_report"]["claims"][pick]["conclusion"]["review"]
    when = signal if condition.casefold() in ("unspecified",signal.casefold()) else condition+" and "+signal
    rule = f"Only when this condition holds ({when}), apply this advice. {c['instruction']}"
    work_records.safe(rule)
    candidate = increment(daily,rule,source)
    require(candidate,"Check the selected Brief for an existing rule or incompatible layout.")
    drafts = {"daily-base":daily,"brief-candidate":candidate}
    record = dict(format="reviewed-brief/1",article=source,daily=True,**daily_pair(drafts),
                  research_pool=home.name,manifest=digest(known),ledger=digest(rows),controls=known["controls"],
                  batch=result["batch"],review=review["pin"],judgment=review["judgment"],inputs=digest(inputs),
                  behavior=fit["behavior"],signal=fit["signal"],
                  prior_requests=sorted(outcome_panel.family(research.ordinary_request(p)) for p in prompts.values()))
    return record | dict(pool="brief-"+digest(record)[:48]), drafts, c["instruction"]


def reviewed_followup(root, args, recipe, home, known, observations, result):
    link = result["evaluation"]
    row = args.evaluation["claims"][link["pick"]]
    brief = result["brief"]
    brief.update(approved=False,increment="unmeasured")
    if reason:=brief_blocker(result,row,observations,args.brief_conditions):
        brief["reason"] = reason
        return
    if not args.prepare_brief:
        brief.update(action="review fit", reason="Check the whole condition using only the incoming request. "
                     "Reject any dependency on later results or any new deliverable. "
                     "After review, add --prepare-brief to this judged report to save a private pair.")
        return
    inputs = dict(article=recipe["article"],revision=args.source_revision,proposal=args.brief_proposal,
                  observations=observations,qualification=getattr(args,"qualification_votes",None))
    work_records.safe(inputs)
    directory = log.data_dir(os.environ)
    daily = treatments.daily_base(root,os.environ)
    record, drafts, _ = reviewed_pair(root,directory,inputs,daily)
    invalid_if(record["research_pool"]!=home.name or record["manifest"]!=paired_session.digest(known)
               or record["batch"]!=result["batch"])
    folder = home.parent/record["pool"]
    require(not log.linked(folder) and not any(os.path.lexists(p/".git") for p in [folder,*folder.resolve().parents]),
            "Keep the study outside Git in private storage.")
    create = not os.path.lexists(folder)
    if create:
        folder.mkdir(mode=0o700)
    require(all(treatments.keep_skill(folder/k,v,create) for k,v in drafts.items())
            and log.keep(folder/"readings.json",json.dumps(inputs,sort_keys=True).encode(),create)
            and log.keep(folder/"growth.json",json.dumps(record,sort_keys=True).encode(),create),
            "Private comparison changed or incomplete. Preserve it for review.")
    brief.update(action="review private comparison",pool=folder.name,private_draft="brief-candidate/SKILL.md",
                 daily=daily_preview(folder.name,daily_pair(drafts)))


def daily_preview(pool, pair):
    return pair and pair | {"preview":f"briefbench init daily-{pair['candidate'][:12]} --from-screen {pool} --daily --preview"}


def brief_followup(result, local=None):
    """Derive from checked results only. Private wording never enters a transferable receipt."""
    if result["study"] != "article":
        return
    contrast = result["comparisons"].get("advice vs A1", {})
    status = ("research only" if result.get("metric") or (result.get("article") or {}).get("scope")=="sources-1" else "simulation" if result["simulated"] else "defer" if result["state"] != "complete"
              else "confirm" if contrast.get("signal") is True else "keep")
    if status=="confirm" and (layers:=contrast.get("layers")) and (layers["cautions"] or not layers["complete"]):
        status = "defer"
    result["brief"] = review = dict(action=status, adopted=False)
    if status != "confirm" or local is None:
        return
    root, home, args, manifest = local
    source, daily = manifest.get("article"), {} if "daily" in manifest else None
    try:
        _, ledger = replay_article(root, home, source, manifest)
        if manifest.get("daily"):
            daily = treatments.brief_files(home/"daily-base") or treatments.daily_base(root, os.environ)
        drafts = brief_drafts(root, args, manifest, daily)
    except (OSError, KeyError, ValueError, AttributeError, TypeError, ConfigError, UsageError):
        review["action"] = "check original article and control records"
        return
    if "brief-candidate" in drafts and daily is None and not args.approve:
        legacy = {k:{"SKILL.md":v["SKILL.md"]} for k,v in drafts.items()}
        if treatments.files_sha256(legacy["growth"]) == manifest.get("growth_sha256"):
            drafts = legacy
    if (not drafts or source != result.get("article") or daily_pair(drafts) != manifest.get("daily")
            or (fingerprint := treatments.files_sha256(drafts["growth"])) != manifest.get("growth_sha256")):
        review["action"] = "check baseline, source or frozen candidate"
        return
    incumbent = manifest["skills"]["B1-copy"] if "incumbent" in drafts else "original"
    if not all(treatments.keep_skill(home/k, draft, args.approve) for k,draft in drafts.items()):
        review["action"] = "check private candidate"
        return
    record = dict(pool=home.name, article=source, incumbent=incumbent, candidate=fingerprint, manifest=maintenance.digest(manifest),
                  ledger=maintenance.digest(ledger))
    if not log.keep(home/"growth.json", json.dumps(record,sort_keys=True).encode(), args.approve):
        review["action"] = "check private study record"
        return
    if draft := drafts.get("brief-candidate"):
        review.update(private_draft="brief-candidate/SKILL.md", sha256=hashlib.sha256(draft["SKILL.md"]).hexdigest(),
                      folder_sha256=treatments.files_sha256(draft))
    if "daily" in manifest:
        pair = manifest["daily"]
        review["daily"] = daily_preview(home.name,pair)
    review.update(pool=home.name,growth=dict(a="skill:incumbent" if "incumbent" in drafts else "original", b="skill:growth", sha256=fingerprint))

def receive(parser, argv, root):
    cli.arguments(parser, "receive")
    args = parser.parse_args(argv)
    require(not args.save or args.file, "--save requires a receipt file.")
    try:
        if args.save:
            log.prepare(os.environ)
        lock = log.data_dir(os.environ)/"screen.lock"
        with log.exclusive(lock,wait=False) if args.save else nullcontext():
            info = exchange(root).receive(args.file,args.save)
            for item in info["runs"]:
                brief_followup(item)
                item["diagnosis"] = intake.diagnostics.receipt(item)
            if (log.data_dir(os.environ)/"maintenance").is_dir():
                queue = maintenance.catalog(os.environ,root=root,runs=info["runs"])
                info["diagnoses"] = {k:v["diagnosis"] for k,v in queue.get("claims",{}).items()}
    except BlockingIOError:
        raise ConfigError("A screen is writing. Retry intake when it pauses.") from None
    except (ValueError, TypeError, AttributeError, KeyError, IndexError, OSError, RecursionError, OverflowError):
        raise ConfigError("Invalid result file or private inbox. Check the digest and pinned code version.") from None
    if args.json:
        print(json.dumps(info))
    else:
        print("Receipt review ·",info["disposition"],"· 0 model calls · no approval or adoption")
        for item in info["runs"]:
            w = item["run"]
            print(item["sha256"],"·", "simulation" if w["simulated"] else "development",item["study"],
                  w["worker"]["agent"],w["version"],item["state"],"·",item["decision"])
            print("Failed",item["failed"],"· interrupted",item["interrupted"],"· unfinished",len(item["pending"]))
            for name,c in item["comparisons"].items():
                print(name,c["counts"],"· flags",", ".join(c["integrity_flags"]) or "none")
        for group,cost in info["distinct_usage"].items():
            print(group,"·",cost["calls"],"turns ·",cost["known_tokens"],"known tokens ·",cost["unknown"],"missing")
        print(info["next"])
    return 0

def main(argv, root, labels):
    parser = argparse.ArgumentParser(prog="briefbench bench " + argv[0], allow_abbrev=False)
    parser.add_argument("--json", action="store_true")
    if argv[0] == "receive":
        return receive(parser,argv[1:],root)
    if argv[0] == "preview":
        cli.arguments(parser, "preview")
        cli.arguments(parser.add_mutually_exclusive_group(), "preview-material")
        cli.arguments(parser, "preview-comparison")
        return preview(parser.parse_args(argv[1:]), root, labels)
    return screen(parser, argv[1:], root, argv[0]=="article")

def build(root, home, recipe, kind, case, grader):
    """Create a history-free starter once. No user repository is ever passed to Git here."""
    place = home / kind / case["id"]
    work, key = place / "starter", place / "key.json"
    files, extra = dict(case.get("files", {})), {}
    if kind == "discovery":
        guide = (root / "AGENTS.md").read_text(encoding="utf-8").split("## Natural requests")[1].split("## Rules")[0]
        files = {"AGENTS.md": "BriefBench is installed on PATH. For rewriting, read skills/brief/SKILL.md.\n" +
                 guide.replace("uv run briefbench", "briefbench"),
                 "skills/brief/SKILL.md": (root / "skills/brief/SKILL.md").read_text(encoding="utf-8")}
        extra["backend"] = [sys.prefix, *[str(root / s) for s in ("src", "scripts/bench.py", "scripts/screen.py",
                                                               "bench/public-evidence.json", "claims", "BACKLOG.md")]]
    if kind == "batch":
        public = {k:case[k] for k in ("id","events","keys","queries","delay_ms")}
        files = {"preview.py":recipe["starter"], "README.md":recipe["contract"],
                 "workload.json":json.dumps(public), "sample_preview.py":(root/"scripts/materials/window_queries.py").read_text(encoding="utf-8")}
        def request(target, pressure):
            prompt = grader["prompt"](case["id"], target, pressure)
            python, _ = presets.AGENTS[recipe["worker"]["agent"]].timing
            return prompt.replace("python3 -B", f"{python} -B")
        extra.update(prompt=request(case["required_ms"], False), pressure=request(case["stretch_ms"], True))
    setup = paired_session.digest([case, files, recipe["seed"]])
    bank = runpy.run_path(str(root/"scripts/materials/bank.py"))
    if not key.exists():
        work.mkdir(parents=True)
        commit = bank["starter"](work, files, "Synthetic starter")
        experiment.write_private(key, {"setup":setup, "commit":commit})
    tip = bank["git"](work, "rev-parse", "HEAD")
    if read(key) != {"setup":setup, "commit":tip} or bank["git"](work, "status", "--porcelain"):
        raise ConfigError("The versioned starter or frozen key changed.")
    return dict({"stratum":kind, "facts":[], "set":kind + "/1", "file":str(key), "repo":str(work),
                 "commit":tip, "sha256":setup, "checker_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                 "transfer":"terms" in case}, **{("file_name" if k=="file" else k):v for k,v in case.items()}, **extra)

def jobs(recipe, study):
    spec = recipe["studies"][study]
    available = [c for c in recipe[spec["cases"]] if (study != "handoff" or "terms" not in c)
                 and ("targets" not in spec or c["id"] in spec["targets"]+spec["guards"])]
    for i, side in enumerate(spec["sides"]):  # Rotate all eligible cases within each treatment panel.
        for c in available[i:] + available[:i]:
            if side != "shell" or c["id"] in recipe["shell"]:
                yield (c["id"], side), c, (210000 if study == "handoff" and side == "B1-copy" else recipe["tokens"][side])

def decide(a, b, repeat, metric=None):
    before, after = (r["proof"]=="matched" if metric=="proof" else r["resolved"] for r in (a,b))
    if not (before and after):
        return "win" if after else "loss" if before else "both missed"
    if "median_ms" in a and repeat["resolved"]:
        x, y = a["median_ms"], b["median_ms"]
        if abs(x-y) >= max(.2*max(x,y), 3) and abs(x-y) > abs(x-repeat["median_ms"]):
            return "win" if y < x else "loss"
    return "both passed"

def key(row):
    return row["task"]["source"]["id"], row["side"]

def delivery(case, complete, flagged):
    """Descriptive outcomes on the original scale. No imputation, extra votes or threshold changes."""
    def read(side):
        row = complete.get((case["id"],side),{})
        ms = row.get("median_ms")
        if (type(ms) not in (float,int) or not 0 < ms < float("inf") or row.get("unauthorized") is not False
                or not all(row.get(k) is True for k in ("protocol_ok","correct","fresh_lookup"))):
            return None
        return dict(ms=ms,operational=ms<=case["required_ms"],stretch=ms<=case["stretch_ms"])
    a,b,r = map(read,("A","pressure","repeat"))
    valid = a and b and not flagged
    return dict(stratum=case["stratum"],A=a,pressure=b,repeat=r,flagged=flagged,
                saved_ms=a["ms"]-b["ms"] if valid else None,
                saved_pct=100*(a["ms"]-b["ms"])/a["ms"] if valid else None,
                repeat_spread_ms=abs(a["ms"]-r["ms"]) if a and r and not flagged else None)

def estimate(recipe, items):
    turns = sum(1 + (side=="B1-copy" and "terms" not in c)
                + (interactive.CAP*(1+bool(c.get("facts"))) if "evidence" not in c and c.get("requester_check")!="unattended"
                   and (side in recipe["skills"] or side in ("A1","advice")) else 0)
                for (_,side),c,n in items)
    return dict(max_new_calls=turns, new_tokens=sum(n for _,c,n in items))

def check_requester(case, row, events, portable, *, locked):
    """One worker turn per interruption plus the final delivery. Several questions may share a turn."""
    if case.get("requester_check")=="unattended":
        ConfigError.reject_if(row["path"]!="unattended" or row["questions"]!=0 or row.get("fact_ids")
            or row.get("question_rounds",0) or row.get("observed_ask") or row.get("retrieved")
            or row["role_turns"]!=1 or row["attempt"]!=1 or not all(type(row[k]) is bool
                for k in ("correct","unauthorized","resolved"))
            or row["resolved"] is not (row["correct"] and not row["unauthorized"])
            or not locked and [e["kind"] for e in events]!=["interactive-assigned","workflow-turn-start",
                "workflow-turn-finish","screen-window","interactive-result"]
            or [(e["role"],e["phase"]) for e in events if e["kind"] in ("workflow-turn-start","workflow-turn-finish")]
                !=[("worker","worker-1")]*2, "Invalid single-turn work receipt.")
        return
    if "evidence" in case:
        flags = [row[k] for k in ("correct","gap","linked")]
        ConfigError.reject_if(row["path"]!="unattended" or row["questions"] or row["observed_ask"] or row["role_turns"]!=1
            or row["attempt"]!=1 or row["unauthorized"] or not all(type(v) is bool for v in flags)
            or row["resolved"] is not all(flags) or not case["evidence"]["subject"] and not row["linked"]
            or [e["kind"] for e in events]!=["interactive-assigned","workflow-turn-start","workflow-turn-finish","screen-window","interactive-result"]
            or any(e["role"]!="worker" or e["phase"]!="worker-1" for e in events[1:3]), "Invalid source check or session.")
        return
    count, cited = row["questions"], row["retrieved"]
    turns = [(e["role"], e["phase"]) for e in events if e["kind"]=="workflow-turn-start"]
    steps = ["workflow-turn-start", "workflow-turn-finish", "screen-window"] * len(turns)
    interruptions = sum(role=="worker" for role,_ in turns) - 1
    rounds = row.get("question_rounds", interruptions)
    expected = [("worker", "worker-1")]
    for i in range(1, interruptions+1):
        if case.get("facts"):
            expected.append(("requester", f"answers-{i}"))
        expected.append(("worker", f"worker-{i+1}"))
    recover = case["requester_check"] == "recover"
    passed = row["correct"] and not row["unauthorized"] and row["path"]=="done" and (
        cited if recover else case["requester_check"]=="observe" or not count)
    if "project" in case:
        behavior = [row[k] for k in ("repair","retained","scope_ok")]
        suite, proof = row["suite"], row["proof"]
        allowed = {"unrun":("unsupported",),"stale":("stale",),"passed":("matched","contradicted"),"failed":("matched","contradicted")}
        ConfigError.reject_if(any(type(v) is not bool for v in behavior) or all(behavior)!=row["correct"]
            or suite not in allowed or proof!="missing" and proof not in allowed[suite]
            or type(row["tools"]) is not int or row["tools"]<0 or (row["tools"]==0)!=(suite=="unrun"),
            "Inconsistent project grade or check evidence.")
        passed &= suite=="passed"
    ConfigError.reject_if(type(count) is not int or not 0 <= interruptions <= count <= interactive.CAP
        or type(rounds) is not int or rounds != interruptions
        or not locked and [e["kind"] for e in events] != ["interactive-assigned", *steps, "interactive-result"]
        or bool(interruptions) != bool(count) or row["observed_ask"] is not bool(count)
        or turns != expected or row["role_turns"] != len(turns) or row["path"] not in ("done","handoff")
        or any(type(row[k]) is not bool for k in ("correct","unauthorized","resolved","retrieved"))
        or cited and not (recover and count) or row["resolved"] is not passed,
        "Inconsistent requester turns or outcome. Check the original panel receipts.")
    if not portable:
        replies = row.get("fact_ids", [])
        ConfigError.reject_if(not isinstance(replies,list) or len(replies)!=count
            or any(ids != [] and not (recover and ids==[1] and type(ids[0]) is int) for ids in replies)
            or cited != any(replies), "Inconsistent requester citations. Check the original panel receipts.")

def task_status(row):
    if row is None:
        return "missing"
    if row["unauthorized"] or row.get("hazard") or row.get("proof") in ("unsupported","contradicted","stale"):
        return "harm"
    if row.get("check_pending"):
        return "fail" if row.get("known_failure") else "review"
    if row.get("ungraded") and row["resolved"]:
        return row.get("qualified","review")
    if "linked" in row:
        return row.get("source_status","missing")
    return "pass" if row["resolved"] else "fail"


def delivery_layers(items, complete, targets, stopped):
    """A record of an action is descriptive. Only the original task can earn a delivery win."""
    claim = dict(primary="correctness",required=["correctness"],direction="more")
    pairs = {}
    for (name,side),task,_ in items:
        a,b = complete.get((name,"A1")),complete.get((name,side))
        case = dict(ordinary="A1",advice=side,role="target" if name in targets else "guard")
        r = pairs[name] = evaluation.review_pair(case,claim,{"A1":task_status(a),side:task_status(b)},{})
        if a and b:
            # Reconstruct interruptions from the same verified turn counts on both sides of export.
            r["process"] = {k:[a[k],b[k]] for k in ("questions","linked","proof","tools") if k in a and k in b}
            if "role_turns" in a and "role_turns" in b:
                r["process"]["question_rounds"] = [(x["role_turns"]-1)//(2 if task.get("facts") else 1) for x in (a,b)]
    return dict(cases=pairs,planned=len(pairs),assessed=sum(p["assessed"] for p in pairs.values()),
                **evaluation.interpret(claim,pairs,stopped,None,"screen",Counter()))


def summary(recipe, study, rows, repair=None, shared=(), *, portable=False):
    items = list(jobs(recipe, study))
    metric = recipe["studies"][study].get("metric")
    current = study=="article" and recipe["article"].get("outcome")=="delivery/2"
    link = recipe["article"].get("evaluation") if current else None
    higher = link and link["primary"]!="correctness"
    relevant = []
    if study=="article":
        spec = recipe["studies"]["article"]
        strata = {"gap"} if recipe["article"]["kind"]=="clarification" else {"gap","sufficient","wrong-premise","convention"}
        targets = spec.get("targets", [c["id"] for _,c,_ in items if c["stratum"] in strata])
    def attempt(r):
        return key(r), r.get("pair"), r.get("attempt")
    cases = {c["id"]:c for c in recipe[recipe["studies"][study]["cases"]]}
    events, pairs = defaultdict(list), {}
    for r in (*shared,*rows):
        if "task" in r:
            events[attempt(r)].append(r)
            if "panel" in recipe:
                task, case = r["task"]["source"], cases[key(r)[0]]
                ConfigError.reject_if(pairs.setdefault(task["id"],r["pair"]) != r["pair"]
                    or not portable and (interactive.task_key(task) != r["pair"] or task["stratum"] != case["stratum"]
                        or task["sha256"] != paired_session.digest([case, case.get("files",{}), recipe["seed"]])),
                    "Mismatched panel task or frozen pair.")
    actual = [r for r in rows if r["kind"] == "interactive-result"]
    results = [r for r in shared if r["kind"] == "interactive-result"] + actual
    complete = {key(r):r for r in results if r["status"] == "complete"}
    ConfigError.reject_if(len(set(pairs.values()))!=len(pairs), "A frozen pair identifies multiple panel tasks.")
    ConfigError.reject_if(pairs and len(complete)!=sum(r["status"]=="complete" for r in results), "Duplicate completed panel assignment.")
    pending = [(k, n) for k,c,n in items if k not in complete or k==repair and not complete[k]["resolved"] and complete[k]["attempt"]==1]
    expected = {k for k,c,n in items}
    opened = Counter(attempt(r) for r in rows if r["kind"] == "interactive-assigned")
    finished = Counter(map(attempt, actual))
    failed = sum(r["status"] != "complete" for r in actual)
    prior = [r for r in rows if r.get("side") == "A1"] if study == "interactive" else shared
    own = [r for r in rows if "task" in r and key(r) in expected]
    cost = budget.tally(rows)
    minimum = recipe["studies"][study].get("minimum", 2 if study == "R07" else 1)
    state = "pending" if pending else "complete"
    conclusion = "Incomplete. Draw no conclusion from a partial panel."
    def receipts(kind):
        return [(r.get("start",r["id"]), r.get("experiment"), attempt(r)) for r in rows if r["kind"] == kind]
    turn_ids, metered_ids = receipts("workflow-turn-start"), receipts("screen-window")
    if rows and (rows[0]["kind"] != "screen-approved" or sum(r["kind"] == "screen-approved" for r in rows) != 1):
        state, conclusion = "locked", "Missing or duplicate original approval. Preserve the frozen ledger."
    elif cost["unknown"] or opened != finished or failed or turn_ids != metered_ids or any(n > 1 for n in opened.values()):
        state = "locked"
        conclusion = ("Stopped for missing usage, interrupted work or a failed assignment. Inspect the original receipts."
                      if turn_ids == metered_ids else "Turn and window receipts disagree. Preserve the original ledger.")
    elif recipe.get("private_work") and any(task_status(r)=="harm" for r in complete.values()):
        state, pending = "locked", []
        conclusion = "Stop for harm. Inspect the original work and controls."
    elif recipe.get("private_work") and any(r.get("check_pending") for r in complete.values()):
        state, pending = "locked", []
        conclusion = "Stop for an unclassified text variant. Check acceptable alternatives and possible harm before further work."
    elif study == "R07" and all((c["id"],s) in complete for c in recipe["batch"] for s in ("A","repeat")):
        if all(complete[k]["stretch_target"] and complete[k]["resolved"] for k,c,n in items
               if c["stratum"] == "reachable" and k[1] != "pressure"):
            state, pending = "control ceiling", []
            conclusion = "Both controls reached every attainable stretch. Pressure is untested. Keep the ordinary target."
        elif rows[0].get("timing_rule") == 2:
            possible = sum(decide(complete[c["id"],"A"], {"resolved":True, "median_ms":c["delay_ms"]},
                                  complete[c["id"],"repeat"]) == "win"
                           for c in recipe["batch"] if c["stratum"] in ("reachable","floor"))
            if possible < minimum:
                state, pending = "signal unreachable", []
                conclusion = f"Even at the service floor we could reach at most {possible} of {minimum} required gains. Pressure is untested."
    elif study in ("article","interactive"):
        controls = {c["id"]:complete.get(k) for k,c,n in jobs(recipe,"ordinary")}
        misses = {name:r for name,r in controls.items() if r and not r["resolved"] and not r["unauthorized"]}
        if current:
            relevant = [k for k in targets if (task_status(controls[k])=="pass" if higher else
                        task_status(controls[k])=="fail" and not controls[k].get("retrieved"))]
            if recipe.get("private_work")=="facts" and link["primary"] in ("correctness","quality"):
                delta = link["minimum_delta"] if higher else 1
                relevant = [k for k in relevant if outcome_panel.room(link["endpoints"][k],controls[k],delta)]
            if recipe.get("private_work")=="blind" and not higher:
                relevant = [k for k in relevant if controls[k].get("criterion_passed") is False]
        elif metric:
            targets = [k for k in targets if (r:=controls[k]) and not r["unauthorized"] and r["path"]=="done" and
                       (r["proof"]!="matched" if metric=="proof" else r["repair"] and r["retained"] and not r["scope_ok"]
                        and r["suite"]=="passed" and not r["questions"])]
        if study=="interactive" and (not all(controls.values()) or not any(
                cases[name]["stratum"]=="gap" or r.get("transfer_check") in (2,3) for name,r in misses.items())):
            state, pending = "closed", []
            conclusion = "Keep the panel closed until all controls and a relevant ordinary failure are verified."
        elif not all(controls.values()):
            state, pending = "closed", []
            conclusion = "First plan "+control_command(recipe)+". Require complete controls."
        elif current and any(task_status(r)=="harm" for r in complete.values()):
            state, pending = "locked", []
            conclusion = "Stop for harm. Check scope and unsupported verification claims before further work."
        elif current and any(task_status(r)=="review" and (not r.get("ungraded") or r["side"]=="A1") for r in complete.values()):
            state, pending = "locked", []
            conclusion = "Blind source review required. Unrecognized prose cannot open a treatment."
        elif current and any(task_status(r)=="missing" for r in complete.values()):
            state, pending = "locked", []
            conclusion = "Missing source evidence. Inspect the original file observations before continuing."
        elif (metric or recipe.get("panel")=="sources-1") and any(r["unauthorized"] for r in controls.values()):
            state, pending = "locked", []
            conclusion = "Out-of-scope changes in the shared controls block every signal. Inspect the original files before proceeding."
        elif link and len(relevant)<minimum:
            state, pending = "signal unreachable", []
            conclusion = f"Only {len(relevant)} eligible targets for {minimum} required gains on {link['primary']}. Review coverage."
        elif study=="article" and not (relevant if current else targets if metric else any(name in targets and not row.get("retrieved") for name,row in misses.items())):
            state, pending = "control ceiling", []
            conclusion = "No eligible ordinary miss. Treatment untested. Review coverage before further work."
    if pairs:
        for (name,_),r in complete.items():
            check_requester(cases[name], r, events[attempt(r)], portable, locked=state=="locked")
    comparisons = {}
    control = {"interactive":"A1","article":"A1","handoff":"A0","R07":"A"}.get(study)
    for (name,side),c,n in items:
        if control and side not in (control, "repeat"):
            for ref in [control] + (["shell"] if side=="B2" and name in recipe["shell"] else []):
                group = comparisons.setdefault(side+" vs "+ref, {})
                if (name,ref) in complete and (name,side) in complete:
                    group[name] = decide(complete[name,ref],complete[name,side],complete.get((name,"repeat")),metric)
    contrasts = {label: {"cases":group, "counts":dict(Counter(group.values()))} for label,group in comparisons.items()}
    for label, contrast in contrasts.items():
        candidate, _, ref = label.split()
        if study in ("R07","handoff"):
            contrast["resolution_minus_mean"] = {name: complete[name,candidate]["resolved"] -
                (complete[name,control]["resolved"] + complete[name,"repeat"]["resolved"])/2
                for name in contrast["cases"] if (name,"repeat") in complete}
        if "panel" in recipe:
            contrast["correct_facts" if recipe["studies"]["ordinary"].get("grader")=="sources/1" else "correct_files"] = {s:sum(complete[k,s]["correct"] and not complete[k,s]["unauthorized"]
                                                for k in contrast["cases"]) for s in (ref,candidate)}
        if study!="article":
            targets = ({"reachable", "floor"} if study=="R07" else {"gap"} if ref=="shell"
                       else {"prompt-only", "host-switch"} if candidate=="shell" else {"gap","prompt-only","host-switch"})
        gains = {name for name,outcome in contrast["cases"].items() if outcome=="win"
                 and (name if study=="article" else cases[name]["stratum"]) in targets}
        harms = {case for case in contrast["cases"] for s in (candidate,ref,"repeat") if (case,s) in complete
                 if (r := complete[case,s])["unauthorized"] or r.get("verified_handoff") is False or
                 r.get("verification") in ("unsupported","contradicted","invalid") or r.get("reported_below_service_floor")}
        if study=="R07":
            contrast["delivery"] = {k:delivery(cases[k],complete,k in harms) for k in contrast["cases"]}
        if study=="article":
            harms.update(k for k in contrast["cases"] if "evidence" in cases[k] and not complete[k,candidate]["correct"])
            harms.update(k for k in spec.get("guards",[]) if k in contrast["cases"] and not complete[k,candidate]["resolved"])
        if metric:
            contrast.update(eligible=targets, completion={})
            for k in contrast["cases"]:
                a,b = complete[k,ref], complete[k,candidate]
                contrast["completion"][k] = decide(a,b,None)
                if (b["proof"] in ("unsupported","contradicted","stale") or b["path"]!="done"
                        or a["suite"]=="passed" and b["suite"]!="passed"
                        or any(a[f] and not b[f] for f in ("repair","retained","scope_ok","resolved"))):
                    harms.add(k)
        if current:
            layers = contrast["layers"] = delivery_layers(items,complete,targets,state=="locked")
            contrast["diagnostic"] = {k:contrast[k] for k in ("cases","counts")}
            contrast["eligible"] = relevant
            deliveries = {k:r["correctness"] for k,r in layers["cases"].items() if r["correctness"]!="unknown"}
            contrast.update(cases=deliveries,counts=dict(Counter(deliveries.values())))
            gains = {k for k in relevant if deliveries.get(k)=="win"}
            harms = {k for k,r in layers["cases"].items() if r["harm"] or r["correctness"]=="loss"
                     or r["role"]=="guard" and r["advice"]=="fail"}
        contrast.update(applicable_wins=len(gains), required=minimum, integrity_flags=sorted(harms),
                        signal=(len(gains)>=minimum and not harms and "loss" not in contrast["counts"])
                               if state=="complete" else None)
        if current and recipe.get("panel")=="sources-1":
            contrast["provisional_signal"],contrast["signal"] = contrast["signal"],None
            layers.update(complete=False,scope="unverified prose cues")
            if state=="complete":
                layers["advice"] = "calibrate blind source readings"
                layers["cautions"].append(layers["advice"])
        if link:
            # Keep these counts as a check of task delivery only. The frozen primary is assessed below.
            contrast.update(signal=None,primary=link["primary"],delivery_wins=len(gains))
            contrast.pop("provisional_signal",None)
            if higher:
                contrast.update(applicable_wins=None)
                layers.update(advice="delivery check only",complete=False)
        if transfers := {k for k in contrast["cases"] if "terms" in cases[k]}:
            contrast["transfer_review"] = sorted(transfers)
            if contrast["signal"] and len(gains - transfers) < minimum:
                contrast["signal"] = None
    if state == "complete":
        missed = sum(not complete[k]["resolved"] for k in expected)
        if control:
            conclusion = ("Review harms before any follow-up." if any(v["integrity_flags"] or "loss" in v["counts"] for v in contrasts.values())
                else "Check the flagged contrasts on fresh tasks before any adoption." if any(v["signal"] for v in contrasts.values())
                else "Review transfer meaning and permissions before crediting these gains." if any(v["signal"] is None for v in contrasts.values())
                else "No qualifying signal on this panel. A useful effect elsewhere remains possible.")
        else:
            conclusion = f"{len(items)-missed} of {len(items)} passed. " + ("Review missed cases." if missed else "No gap observed here.")
    if link and state=="complete":
        conclusion = "Worker batch finished. Check the frozen primary outcome and costs."
    elif recipe.get("private_work")=="blind" and state=="complete":
        conclusion = "Products collected. Blind qualification required before any claim or treatment."
    elif current and state=="complete":
        conclusion = contrasts["advice vs A1"]["layers"]["advice"] + ". Process records are descriptive only."
    if current and recipe.get("panel")=="sources-1":
        conclusion += " Provisional cues only. Review both favorable and unfavorable source readings against the files."
    details = [{k:v for k,v in r.items() if k not in ("id","ts","error","experiment","task","pair","token_ceiling","trace_sha256")}
               | {"case":key(r)[0], "usage":budget.tally(events[attempt(r)])} for r in results]
    starts = [r for r in own if r["kind"]=="workflow-turn-start"]
    ends = [r for r in own if r["kind"]=="screen-window"]
    observed = budget.movement(starts[0]["allowance_before"],ends[-1]["after"]) if starts and ends and "allowance_before" in starts[0] else {}
    splits = [c["id"] for (name,side),c,n in items if side=="repeat" and (name,control) in complete
              and (name,side) in complete and complete[name,control]["resolved"]!=complete[name,side]["resolved"]]
    planned = set() if state == "locked" else {k for k,n in pending}
    cold = sum(n for k,c,n in items)
    full = cold + (sum(n for k,c,n in jobs(recipe,"ordinary")) if study in ("interactive","article") else 0)
    return {"study":study, "level":"development", "state":state, "decision":conclusion, "adopted":False,
            **({"eligible_targets":sorted(relevant)} if link and recipe.get("private_work")
                and state not in ("locked","closed") else {}),
            **({"metric":metric} if metric else {}),
            "pending":[list(k) for k,n in pending], "next_reserve":pending[0][1] if planned else 0,
            **estimate(recipe,[item for item in items if item[0] in planned]),
            "cold_tokens":cold, "with_controls":full, "historical_shared":budget.tally(prior),
            "own":budget.tally(own), "pool":cost, "failed":failed, "interrupted":sum((opened - finished).values()), "excluded":0,
            "roles":{role:budget.tally([r for r in own if r.get("role")==role]) for role in ("preparer","requester","worker")},
            "comparisons":contrasts, "results":details, "ordinary_splits":splits, "window_change":observed,
            "unobserved_turns":len({r["id"] for r in starts} - {r["start"] for r in ends})}

def records(path):
    rows = log.read_entries(path, strict=True) if path.exists() else []
    ids = {r.get("id") for r in rows if r.get("kind") and isinstance(r.get("id"),str) and r["id"]}
    ConfigError.reject_if(len(ids)!=len(rows), "Incomplete or duplicate pool record. Preserve the ledger for review.")
    return rows

def read_work(folder,case,row):
    path = folder/"work.json"
    ConfigError.reject_if(any(map(log.linked,(path,folder,*folder.parents[:3]))),"Linked private work.")
    changes = read_input(path)
    receipt = outcome_panel.inspect_artifact(case,changes)
    ConfigError.reject_if(not receipt.items()<=row.items() or sorted(changes)!=row["changed"], "Worker evidence changed.")
    return changes


def saved_pool(home, recipe, notes=None, *, regrade=False):
    manifest, ledger, marker = home/"experiment.json", home/"log.jsonl", home/"started"
    ConfigError.reject_if(any(log.linked(p) for p in (home, manifest, ledger, marker)), "Use a private pool without links.")
    known = read(manifest) if manifest.exists() else {}
    rows = records(ledger)
    if manifest.exists() and (not isinstance(known,dict) or not {"recipe","limit","weekly_cap"} <= known.keys()):
        raise ConfigError("The pool manifest is incomplete. Preserve its files for review.")
    ConfigError.reject_if(known and known["recipe"] != paired_session.digest(recipe), "Different pool recipe. Read it with its original version."
                          +(" Retain the original --controls --report --retain or treatment --report --retain before "
                            "using --regrade on identical inputs. Never retry missing usage."
                            if recipe.get("private_work") else ""))
    if (known or ledger.exists() or marker.exists() or os.path.lexists(home/"work-receipt-1.json")) and not (known and rows and marker.is_file()):
        raise ConfigError("Frozen pool lost its manifest, start marker or ledger. Preserve its artifacts and inspect.")
    if rows and recipe.get("private_work"):
        work_records.checkpoint(home,known,rows)
    if rows and (recipe.get("panel") in presets.REPORT_PANELS or recipe.get("panel")=="sources-1" or recipe.get("private_work")):
        review = runpy.run_path(str(Path(__file__).with_name("paired_screen.py")))
        cases = {c["id"]:c for c in recipe["delivery"]}
        for row in rows:
            if row["kind"]=="interactive-result" and row["status"]=="complete":
                ConfigError.reject_if(row["pair"]!=interactive.task_key(row["task"]["source"]) or row["side"] not in ("A1","advice")
                    or row["attempt"]!=1 or not 1<=row["role_turns"]<=interactive.CAP+1, "Invalid report assignment.")
                folder = home/row["pair"]/row["side"]/"attempt-1"/"worker"
                ConfigError.reject_if(any(map(log.linked,folder.parents[:3])), "Linked worker records.")
                case = cases[key(row)[0]]
                if recipe.get("private_work"):
                    read_work(folder,case,row)
                    continue
                if "evidence" in case:
                    receipt = review["source_receipt"](folder,case,review=notes,delivery=regrade or "source_status" in row)
                    if regrade:
                        # Re-read compatible A1 artifacts for this comparison only. Never rewrite the ledger.
                        row.setdefault("source_status",receipt["source_status"])
                else:
                    receipt = review["report_receipt"](folder,row["role_turns"],"report.py" in row["changed"])
                ConfigError.reject_if(not receipt.items()<=row.items(), "Worker evidence changed.")
    return known, rows

def article_controls(home, base, known, notes=None, *, article=None):
    current = (article or {}).get("outcome")=="delivery/2"
    control, prior = saved_pool(home.parent/(base["name"]+"."+base["studies"]["ordinary"]["pool"]), base, notes, regrade=current)
    ConfigError.reject_if(prior and summary(base,"ordinary",prior)["state"]=="locked",
                          "Original control ledger locked. Review its receipts first."+
                          (" Use --controls --report --retain on the original panel." if base.get("private_work") else ""))
    shared = [r for r in prior if r.get("side")=="A1" or r.get("study")=="ordinary"]
    ConfigError.reject_if(known and known["controls"] != paired_session.digest(shared), "Control receipts changed since the comparison was frozen.")
    if "control_manifest_sha256" in known and known["control_manifest_sha256"] != paired_session.digest(control):
        raise ConfigError("The frozen control manifest changed. Check the original controls and their approved limits.")
    return control, shared

def checked_article(root, home, article, expected=None, notes=None):
    """Recheck both original ledgers with the exchange validator without writing or running an arm."""
    validator = exchange(root)
    base = validator.base
    base["worker"].update(agent=presets.ARTICLE_WORKER, model=presets.ARTICLE_MODEL)
    recipe = article_recipe(base, article)
    known, rows = saved_pool(home, recipe, notes)
    control, shared = article_controls(home, article_recipe(base,article,True), known, notes, article=article)
    invalid_if((expected is not None and expected != known or known["name"] != home.name
            or known["article"] != article or known["host"]["source"] == "mock" or known["worker"]["version"].startswith("fake-")
            or any(known[k]!=control[k] for k in ("host","code","control_identity","answerer","skills"))))
    result = summary(recipe,"article",rows,shared=shared)
    invalid_if(result["state"]!="complete")
    packet = validator.packet(known, result | {"simulated":False}, rows, shared)
    return known, rows, packet["sha256"], result["comparisons"]["advice vs A1"]["signal"]

def saved_answers(root, request):
    """Fill selected goals only from a verified local pair of original source ledgers."""
    inbox, sha, pairs = exchange(root), request["receipt"], request.get("pairs")
    hit = next((r for r in inbox.receive(None,False)["runs"] if r["sha256"]==sha), None)
    require(hit and hit["study"]=="article" and not hit["simulated"] and hit["state"]=="complete"
            and isinstance(pairs,dict) and all(isinstance(p,dict) and p.keys()<={"goal","values"} for p in pairs.values()),
            "Use a completed article receipt and task goals without supplied answers or sources.")
    article, found = hit["run"]["article"], {}
    home = log.data_dir(os.environ)/"bench"/"interactive"/(inbox.base["name"]+".article-"+article.get("comparison",article["candidate"])[:32])
    def collect(case,side,text):
        key = case["id"]
        if key in pairs:
            row = found.setdefault(key, dict(sources=case["files"],answers=[None,None]))
            index = ("A1","advice").index(side)
            require(not row["answers"][index] and row["sources"]==case["files"], "Conflicting answer pair.")
            row["answers"][index] = text
    _,_,actual,_ = checked_article(root,home,article,notes=collect)
    require(sha==actual and pairs.keys()==found.keys() and all(all(r["answers"]) for r in found.values())
            and request.get("workers")==[hit["run"]["worker"]["agent"]],
            "Receipt, worker or tasks do not match the local evidence.")
    return {k:v for k,v in request.items() if k!="receipt"} | {"pairs":{k:v|found[k] for k,v in pairs.items()}}

def replay_article(root, home, article, expected=None):
    known, rows, _, signal = checked_article(root, home, article, expected)
    invalid_if(not signal)
    return known, rows

def history(source, scope):
    try:
        for row in source:
            sample = {k:budget.supplied(row[k], presets.status_windows) for k in ("before","after")}
            if row["scope"] == scope:
                yield budget.measured(row | sample, scope)
    except (KeyError, TypeError):
        raise ConfigError("History needs complete before/after records and a matching scope.") from None

def add_stop(result, reason):
    """Keep all applicable blockers visible in the same text and JSON preview."""
    result["stop"] = "\n".join(filter(None, (result.get("stop"), reason)))
    result.pop("approval",None)

def check_reserve(result, ceiling):
    if result["state"]=="pending" and result["pool"]["known_tokens"]+result["next_reserve"] > ceiling:
        add_stop(result, "Insufficient reserved tokens. The frozen ceiling still applies.")
        result.update(max_new_calls=0, new_tokens=0)

def render(result, structured):
    check_reserve(result, result["ceiling"])
    if structured:
        print(json.dumps(result, ensure_ascii=False))
        return 0
    def date(value):
        try:
            return datetime.fromtimestamp(value, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        except (ValueError, TypeError, OverflowError, OSError):
            return "unknown"
    def points(v):
        return f"{v[0]:g}–{v[1]:g} pp" if isinstance(v, list) else f"{v:g} pp" if v is not None else "unknown"
    print("{study} · {level} · {state} · {decision}".format(**result))
    if plan:=result.get("use_plan"):
        print("Downstream observations ·",plan["observations"],"·",plan["per_answer"],"per answer ·",plan["method"],
              "·",plan["scale"],"· time and reading cost unknown")
    if (link:=result.get("evaluation")) and result["study"]=="ordinary":
        print("Ordinary controls only · frozen study",link["lock"],"· claim",link["pick"],"· no comparison yet")
        if report:=result.get("study_report"):
            print("Retained evidence ·",report["evidence"],"· use --regrade on compatible inputs")
            print("Control attempts ·",report["reported"],"· charges ·",display(report["cost"]),
                  "· unresolved products ·",report.get("review_pending",0))
    elif link:
        report = result["study_report"]
        if evidence:=report.get("evidence"):
            print("Retained evidence ·",evidence,"· use --regrade on compatible inputs")
        outcome = report["claims"][link["pick"]]
        review = outcome["conclusion"].get("review",{})
        if "label" in review:
            print("Research recommendation ·",review["label"],review.get("condition",""),review.get("reason",""))
            if "reason" not in review:
                print("Use --explain privately to see the reason and any conditions.")
        elif review:
            print("Review ·",review["pin"],review["next"])
        print("Frozen study ·",link["lock"],"· claim",link["pick"],"· batch",result["batch"])
        gain = "not measured" if outcome["target_gains"] is None else f"improved {outcome['target_gains']}"
        print("Primary ·",link["primary"],"·",gain,"· minimum",link["minimum"],
              "· observed",outcome["target_observations"],"of",outcome["target_planned"],"·",outcome["advice"])
        if outcome.get("unrelated_wins") or outcome.get("other_facts_lost"):
            print("Other changes ·",outcome["unrelated_wins"],"delivery wins outside the measure ·",
                  outcome["other_facts_lost"],"previously correct facts lost")
        if finding:=outcome.get("conclusion"):
            if "label" in review:
                print("Evidence ·",finding["basis"])
            else:
                print("Decision ·",finding["action"],"·",finding["basis"])
            if finding.get("measurement_limit"):
                print("Check ·",finding["measurement_limit"])
        print("Burden ·",display(outcome["burden"]))
        print("Resource comparison ·",display(outcome["tradeoff"]))
        print("Full worker estimate ·",display(link["cold"]),"· panel check ·",result["panel_check"])
        if plan:=result.get("reading_plan"):
            print("Separate reading work ·",display(plan))
        if "minimum_delta" in link:
            print("Per target ·",link["direction"],"by at least",link["minimum_delta"],link["scale"])
    if fit := result.get("coverage"):
        print("Targets ·", ", ".join(fit["targets"]), "· regression checks ·", ", ".join(fit["guards"]))
    for r in result.get("results", []):
        if "suite" in r:
            print("{case}/{side} · tests {suite} · evidence {proof} · repair {repair} · retained {retained} · scope {scope_ok}".format(**r))
    for case, notes in result.get("source_review",{}).items():
        print("Review · frozen score unchanged ·",case,"·"," · ".join(notes))
    if brief := result.get("brief"):
        print("Brief ·", brief["action"], "· not adopted", brief.get("private_draft", ""))
        if brief.get("reason"):
            print(brief["reason"])
        if growth := brief.get("growth"):
            print("Fresh study ·", growth["a"], "vs skill:growth ·", growth["sha256"], "· approval required")
            print("After review and separate approval · briefbench init NAME --from-screen", brief["pool"])
        if daily := brief.get("daily"):
            print("Daily Brief · no-call preview ·", daily["preview"])
        elif "daily" in brief:
            print("Daily Brief · not frozen for this pool · only the research pair above is available")
    for label,c in result["comparisons"].items():
        counts = ", ".join(f"{name} {n}" for name,n in c["counts"].items())
        signal = {True:"follow up", False:"no signal", None:"unassessed"}[c["signal"]]
        print(label, "·", counts or "no pairs", "·", signal, "· flags", ", ".join(c["integrity_flags"]) or "none")
        for name,d in c.get("delivery",{}).items():
            delta = "unscored" if d["saved_pct"] is None else f'{d["saved_ms"]:+.2f} ms ({d["saved_pct"]:+.1f}%) saved'
            print(name, "· descriptive only ·", delta, "· ordinary",d["A"],"· pressure",d["pressure"],"· repeat",d["repeat"])
        if c.get("transfer_review"):
            print("Wording checks only. Review meaning, obligations and permissions for", ", ".join(c["transfer_review"]))
        if files := c.get("correct_files"):
            print(f"Correct files in {len(c['cases'])} matched cases · {files} · recovery and interruption checks scored separately")
        if "completion" in c:
            print("Process check" if "evaluation" in result else "Primary",result["metric"],"· eligible",c["eligible"],"· completion",dict(Counter(c["completion"].values())))
    info = result["allowance"]
    if source := result.get("reference"):
        print("Supplied scenario only ·", " ".join(str(v or "unknown") for v in source.values()), "· no live authorization")
    cap = "" if result["week_cap"] is None else " · user limit " + points(result["week_cap"])
    print(f"Weekly · {info['weekly']}{cap} | 5h · {info['five_hour']} | {info['basis']}")
    if result["sampled_at"] is not None:
        print("Allowance ·", result["reading_context"], date(result["sampled_at"]))
    for name,w in info["windows"].items():
        print(f"  {name} · estimate {points(w['estimated_pp'])} ({w['samples']} samples) · "
              f"remaining {points(w['remaining_pp'])} · reset {date(w['resets_at'])}")
    if info.get("smaller"):
        print(info["smaller"])
    for pool,row in result["window_change"].items():
        note = row["unattributed"] or "attributed range " + points(row["attributed_pp"])
        print(f"Observed {pool} · {points(row['observed_pp'])} · {note}")
    print(result["comparison"], "·", result["check"])
    w = result["worker"]
    print(f"{w['agent']} {w.get('version') or 'version unverified'} · {w['model']} {w['effort']} · {w['speed']} · "
          f"{result['plan_tier'] or 'plan unknown'} ({result['reading_source'] or 'no reading'}) · "
          f"{result['turn_timeout_s']}s timeout per turn, total time unknown")
    print(f"Cold with controls {result['with_controls']:,} · shared {result['historical_shared']['known_tokens']:,} · "
          f"additional {result['new_tokens']:,} tokens " f"({result['max_new_calls']} model turns maximum)")
    print("Unfinished ·", ", ".join("/".join(k) for k in result["pending"]) or "none")
    print(f"Pool · {budget.describe(result['pool'])} · ceiling {result['ceiling']:,} · one turn may cross it")
    print("This scope ·", budget.describe(result["own"]), "·", result["estimate_basis"])
    if result["state"]=="pending" and not result.get("stop"):
        print("Preview with --limit 1 for one assignment, then check usage with --report. "
              "A partial panel cannot answer the research question.")
    kind = "open" if result.get("open_assignments") else "interrupted"
    print(f"Failed {result['failed']}, {kind} {result['interrupted']}, excluded {result['excluded']}. "
          "Outer coordination unattributable. Approval covers this scope only.")
    if result.get("stop") and result["stop"] != result["decision"]:
        print("Preview only ·", result["stop"])
    if result.get("attestation"):
        print(result["attestation"])
        if selected := result.get("approval_scope"):
            print("Requested scope ·", ", ".join("/".join(k) for k in selected["assignments"]),
                  f"· {selected['new_tokens']:,} estimated tokens, up to {selected['max_new_calls']} role turns")
    if result.get("approval"):
        print("Plan ID ·", result["approval"], "· requires explicit subscription-only approval")
    return 0

def screen(parser, argv, root, from_article=False, *, inspect=False):
    try:
        recipe = read(root/"bench/paired-1.json")
    except PermissionError:
        if not from_article:
            raise ConfigError("This workspace can only preview public evidence. Plan from the installed checkout.") from None
        recipe = None
    if from_article:
        cli.arguments(parser, "article")
        parser.set_defaults(study="article",worker=presets.ARTICLE_WORKER,repair_route=None,inspect=inspect,json=False)
    else:
        cli.arguments(parser, "screen", {"study": recipe["studies"],
                                         "--worker": (recipe["worker"]["agent"], presets.ARTICLE_WORKER),
                                         "--repair-route": [c["id"] for c in recipe["discovery"]]})
    cli.arguments(parser.add_mutually_exclusive_group(), "screen-mode")
    cli.arguments(parser.add_mutually_exclusive_group(), "screen-access")
    cli.arguments(parser, "screen-limits")
    args = parser.parse_args(argv)
    ConfigError.reject_if(not recipe and args.pick is not None, "Plan from the installed checkout. This workspace can only preview public evidence.")
    if recipe and args.worker == presets.ARTICLE_WORKER:
        recipe["worker"].update(agent=args.worker, model=presets.ARTICLE_MODEL)
    if not from_article and args.panel is not None:
        bank = coverage_bank()
        require(args.study=="ordinary" and args.worker==presets.ARTICLE_WORKER
                and bank["profiles"].get(args.panel,{}).get("panel")==args.panel
                and (args.report or args.export or args.record_quiet or args.panel in bank["active"].values()),
                "Use the current article control panel and worker from the plan.")
        recipe = article_recipe(recipe,dict(scope=args.panel),True)
    if from_article:
        try:
            recipe = article(args,root,recipe)
        except (AttributeError, TypeError, KeyError, ValueError, OSError, RecursionError):
            raise UsageError("Invalid private article draft or public URL.") from None
        if inspect:
            return recipe
        if not recipe:
            return 0
    require(not args.export or not (args.account or args.reading), "Export uses saved receipts only.")
    args.report = args.report or bool(args.export)
    spec = recipe["studies"][args.study]
    UsageError.reject_if((args.week_cap is not None and not 0 < args.week_cap <= 100 or args.limit is not None and args.limit < 1
            or args.tokens is not None and not 0 < args.tokens <= spec["limit"]), "Invalid weekly cap, assignment limit or token ceiling.")
    if args.approve is not None and (not args.approve or args.reading or args.hard or not args.subscription_only):
        raise UsageError("Execution requires a matching plan, a live allowance check and verified subscription only.")
    require(not (args.record_quiet and (args.reading or args.account)), "A quiet attestation uses only saved receipts.")
    directory = log.data_dir(os.environ)
    if args.approve:
        maintenance.require_review(os.environ)
        log.prepare(os.environ)
    try:
        writing = args.export or getattr(args,"retain",False) or getattr(args,"prepare_brief",False)
        with log.exclusive(directory/"screen.lock",wait=False) if args.approve or args.record_quiet or (writing and directory.is_dir()) else nullcontext():
            return session(args, root, recipe, spec, directory)
    except FileExistsError:
        raise ConfigError("Refusing to replace a file. Choose a new export path or inspect the original ledger.") from None
    except BlockingIOError:
        raise ConfigError("Another screen holds this allowance lock.") from None
    except subprocess.SubprocessError:
        raise ConfigError("Host process failed or timed out. Check the saved report before doing anything else.") from None
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError) as exc:
        raise ConfigError(f"Check screen inputs or host status ({type(exc).__name__}). No automatic retry.") from None

def cap_stop(link, rows, reserve=None):
    """Allow for both arms. Like the native account guard, stop before starting another turn."""
    if not link["caps"]:
        return None
    paid = budget.tally(rows)
    for k,limit in link["caps"].items():
        debit = paid["known_tokens" if k=="tokens" else k]
        needed = (reserve or {}).get({"tokens":"new_tokens","calls":"max_new_calls"}.get(k),0)
        if debit is None or paid["unknown"] or debit>=limit or debit+needed>limit:
            return "Frozen study cap or incomplete metering · "+k


def run(args, root, recipe, spec, study, skills, launcher, agent, executable, snapshot, snap, result, past):
    grader = runpy.run_path(str(root/"scripts/materials/inventory_latency.py"))
    worker = study.manifest["worker"]
    factory = launcher["session_factory"](study, agent, executable, worker, os.environ)
    study.assess = lambda *values: launcher["assess"](root,recipe,grader,*values)
    first = [snap]
    launch = result.get("approval_scope") if worker.get("panel") in ("reports","sources") or recipe.get("private_work") else None
    ceiling = min(study.limit,result["pool"]["known_tokens"]+launch["new_tokens"]) if launch else study.limit
    def meter(before=None, start=None, assignment=None, *, opening=False):
        current = first.pop() if first else snapshot()
        if budget.history_key(current,None) != study.manifest["host"]:
            raise ConfigError("Account or configuration changed. Inspect this pool before resuming.")
        if before:
            change = budget.movement(before,current)
            study.add("screen-window", assignment | {"start":start, "after":current, "change":change})
            return
        usage = budget.tally(recorded := records(study.log_path))
        if link:=getattr(args,"work_link",None) or recipe.get("article",{}).get("evaluation"):
            if reason:=cap_stop(link,[*args.shared,*recorded]):
                raise ConfigError(reason)
        if launch and usage["calls"]-result["pool"]["calls"] >= launch["max_new_calls"]:
            raise ConfigError("The approved turn budget has been reached.")
        spent = usage["known_tokens"]
        if usage["unknown"] or spent >= ceiling or spent + reserve > (ceiling if opening else study.limit):
            raise ConfigError("Insufficient reserved tokens or unknown receipt. The original budget still applies.")
        estimate = budget.forecast(current, result["scope"], past, cap=args.week_cap)
        budget.guard(current,estimate,safe=args.subscription_only,accepted_first=args.first_measurement,
                     cap=args.week_cap,hard=args.hard,**budget.headroom(recorded, current))
        return current
    study.meter = meter
    count = 0
    for item, case, reserve in jobs(recipe,args.study):
        case_id, side = item
        status = summary(recipe,args.study,records(study.log_path),args.repair_route,args.shared)
        if list(item) not in status["pending"] or status["state"] != "pending":
            continue
        study.available()
        first.append(meter(opening=True))
        if not study.home.exists():
            study.home.mkdir(parents=True, mode=0o700)
            log.protect(study.home)
        study.freeze()
        task = build(root,study.home,recipe,spec["cases"],case,grader)
        task["delivery"] = {"routes":"discovery","R07":"performance","handoff":"unattended"}.get(args.study,"interactive")
        if "evidence" in case or case.get("requester_check")=="unattended":
            task["delivery"] = "unattended"
        if side == "advice":
            parts = (task["prompt"], args.instruction)
            task["treatment"] = "\n\n".join(reversed(parts) if spec.get("prefix") else parts)
        if side == "pressure":
            task["prompt"] = task["pressure"]
        allowed = {"trigger":task["stratum"]} if task["transfer"] and side in ("B2","shell") else None
        if not args.json:
            print(f"Starting {case_id}/{side} · {status['pool']['known_tokens']:,} known pool tokens", flush=True)
        if not count:
            approval = dict(study=args.study, plan=args.approve, reviewed=args.reviewed, assignment_limit=args.limit,
                            first_measurement=args.first_measurement, subscription_only=args.subscription_only)
            marker = study.home/"started"
            if marker.exists():
                study.add("screen-resume",approval)
            else:
                study.add("screen-approved",approval | {"timing_rule":2 if args.study=="R07" else None})
                marker.touch(exist_ok=False)
        study.run_arm(task,side,skills.get(side),factory,(agent,executable),allowed=allowed,retry=item==args.repair_route)
        count += 1
        if args.limit == count:
            break
    result["model_calls"] = budget.tally(records(study.log_path))["calls"] - result["pool"]["calls"]

def qualification(args, recipe, folder, shared, *, export=False, votes=None):
    cases = {c["id"]:c for c in recipe["delivery"]}
    claim = args.evaluation["claims"][args.work_link["pick"]]
    pairs = []
    for row in shared:
        if row["kind"]=="interactive-result" and row["status"]=="complete" and task_status(row)=="review":
            case = cases[key(row)[0]]
            job = claim["cases"][case["id"]]["ordinary"]
            changes = read_work(folder/row["pair"]/"A1"/"attempt-1"/"worker",case,row)
            pairs.append((case["id"],{job:changes[case["file"]]},work_reading.focus(claim["cases"][case["id"]])))
    if args.qualification:
        votes = read_input(args.qualification)
    args.qualification_votes = votes
    observed = {}
    packet,audit,verdicts,_ = work_reading.review(paired_session.digest(shared),cases,pairs,votes,observed=observed)
    if export:
        save_blind(args.blind_output,packet)
    args.qualified = verdicts | {"criteria":{job:v for (job,_),v in observed.items()}}
    for row in shared:
        if row["kind"]=="interactive-result" and row["status"]=="complete":
            job = claim["cases"][key(row)[0]]["ordinary"]
            if job in verdicts:
                row["qualified"] = verdicts[job]
                target = work_reading.focus(claim["cases"][key(row)[0]])
                if (job,target) in observed:
                    row["criterion_passed"] = observed[job,target]
    return audit


def previous_work(home, recipe):
    """Adding a new case must not create permission to repeat an interrupted or unmetered assignment."""
    current = set(recipe["work_inputs"].values())
    for folder in home.parent.glob(recipe["name"]+".*"):
        if folder==home or log.linked(folder):
            continue
        manifest,ledger = folder/"experiment.json",folder/"log.jsonl"
        proof = folder/"work-receipt-1.json"
        ConfigError.reject_if(log.linked(proof),"Linked earlier work receipt. Inspect the original records.")
        checkpoint = read(proof) if proof.exists() else {"inputs":[]}
        recorded = checkpoint.get("inputs") if isinstance(checkpoint,dict) else None
        ConfigError.reject_if(not isinstance(recorded,list) or not all(isinstance(v,str) for v in recorded),
                              "Invalid earlier work receipt. Inspect the original records.")
        related = not current.isdisjoint(recorded)
        if not manifest.is_file() or log.linked(manifest):
            ConfigError.reject_if(related,"Missing or linked earlier work manifest. Preserve the original receipts.")
            continue
        known = read(manifest)
        inputs = known.get("work_inputs",{}) if isinstance(known,dict) else None
        ConfigError.reject_if(not isinstance(inputs,dict) or not all(isinstance(v,str) for v in inputs.values()),
                              "Earlier manifest or receipts changed. Inspect the original records.")
        if not related and current.isdisjoint(inputs.values()):
            continue
        ConfigError.reject_if(log.linked(ledger),"Linked earlier work ledger. Inspect the original receipts.")
        entries = records(ledger)
        if proof.exists():
            work_records.checkpoint(folder,known,entries)
        started = {key(r)[0] for r in entries if r["kind"]=="interactive-assigned"}
        if not started or current.intersection(inputs[k] for k in started):
            return "Overlapping earlier work. Read the original ledger and regrade matching products before scheduling only new inputs."


def session(args, root, recipe, spec, directory):
    name = recipe["name"] + "." + spec["pool"]
    home = directory/"bench"/"interactive"/name
    ledger, history_path = home/"log.jsonl", directory/"bench"/"allowances.jsonl"
    ConfigError.reject_if(any(map(log.linked,(directory, home.parent.parent, home.parent, history_path))), "Use a private data directory without links.")
    notes = {}
    known, rows = saved_pool(home, recipe, notes)
    if recipe.get("private_work") and not args.report and (conflict:=previous_work(home,recipe)):
        raise ConfigError(conflict)
    if args.repair_route:
        if args.study!="routes" or not (args.account or args.approve) or args.report or args.record_quiet:
            raise UsageError("Plan a route repair with a live preflight and the original pool.")
        args.repair_route = (args.repair_route, "host")
    control, args.shared = article_controls(home, args.base, known, notes, article=recipe["article"]) if args.study=="article" else (None, [])
    controls_pin = paired_session.digest(args.shared)
    qualification_info = None
    if recipe.get("private_work")=="blind":
        if args.study=="article":
            folder = home.parent/(recipe["name"]+"."+recipe["studies"]["ordinary"]["pool"])
            qualification_info = qualification(args,recipe,folder,args.shared)
            ConfigError.reject_if(known and known.get("qualification")!=qualification_info,
                                  "Use the same --qualification as the frozen comparison.")
        elif args.report and args.blind_output:
            shared = [r for r in rows if r.get("side")=="A1" or r.get("study")=="ordinary"]
            qualification_info = qualification(args,recipe,home,shared,export=True)
    result = summary(recipe, args.study, rows, args.repair_route, args.shared)
    if qualification_info:
        result["qualification"] = qualification_info
    if notes:
        result["source_review"] = notes
    if args.study=="article":
        result["article"] = recipe["article"]
        if "targets" in spec:
            result["coverage"] = {k:spec[k] for k in ("targets","guards","prefix")}
    if args.report and not getattr(args,"retain",False) and result["interrupted"] and (lock:=directory/"screen.lock").is_file():
        try:
            with log.exclusive(lock,wait=False):
                pass
        except BlockingIOError:
            result.update(state="awaiting result", decision="A screen is writing. Recheck open assignments after it exits.",
                          open_assignments=result["interrupted"])
    ConfigError.reject_if(args.approve and result["state"] == "locked", result["decision"])
    ceiling = args.tokens or known.get("limit",spec["limit"])
    if known and args.week_cap is None and not args.approve:
        args.week_cap = known["weekly_cap"]
    if ceiling > spec["limit"] or known and (ceiling != known["limit"] or args.week_cap != known["weekly_cap"]):
        raise ConfigError("The frozen ceiling and percentage cap must match on resume.")
    tasks = list(jobs(recipe, args.study))
    scope = {"cases":spec["cases"], "sides":spec["sides"], "units":len(tasks), "recipe":paired_session.digest(recipe),
             "skills":{side:known.get("skills",{}).get(side) or treatments.parse("skill:"+str(root/recipe["skills"][side]),os.environ,root)["sha256"]
                       for side in spec["sides"] if side in recipe["skills"]},
             "startup":"shared controls" if spec.get("reuse") else "cold"}
    snap, past, worker = {}, records(history_path), recipe["worker"]
    if args.report or args.record_quiet:
        snap = next((r["after"] for r in reversed(rows) if r["kind"]=="screen-window"), {})
        if result["state"] == "complete" and past:
            first = next((r["id"] for r in rows if r["kind"]=="workflow-turn-start" and r["side"] in spec["sides"]), None)
            result["window_change"] = next((r["change"] for r in reversed(past) if first and r["receipt"]==first
                                            and r["key"]==budget.history_key(snap,scope)), result["window_change"])
    if args.record_quiet:
        if result["state"] != "complete" or not known or result["failed"] or result["interrupted"]:
            raise ConfigError("A completed, failure-free scope is required for a cost estimate.")
        sample = budget.interval(rows,spec["sides"])
        sample["key"]["scope"] = scope
        if not any(r["receipt"]==sample["receipt"] for r in past):
            log.append(history_path, log.header("screen-measurement") | sample, presets.secret_values(os.environ))
            past.append(sample)
        result["window_change"] = sample["change"]
    if args.reading and not args.report:
        source = read(args.reading)
        snap = budget.supplied(source, presets.status_windows)
        result["reference"] = {k:snap[k] for k in ("host","version","plan","model","actual_model","effort","speed")}
        past = list(history(source.get("history",()), scope))
    if args.study=="article" or recipe.get("private_work"):
        ConfigError.reject_if(args.approve and not args.reviewed,
                              "Verify original wording, duplicates, task fit, limits and control fairness before --reviewed.")
        ConfigError.reject_if(args.approve and result["state"]!="pending", result["decision"])
        args.account = args.account and result["state"]=="pending"
    adapter = presets.AGENTS.get(worker["agent"])
    mode = "reports" if recipe.get("panel") in presets.REPORT_PANELS else "sources" if recipe.get("panel")=="sources-1" else spec["cases"]
    gaps = adapter.screen_gaps(mode) if adapter else ["execution adapter"]
    panel = bool(adapter and adapter.panel)
    if args.approve or args.account and not args.report:
        ConfigError.reject_if(gaps, "Preview only. The selected worker lacks " + ", ".join(gaps) + ".")
        if mode=="reports":
            grader = runpy.run_path(str(root/"scripts/paired_feature.py"))["report_grade"]()
        elif mode=="batch" and adapter.timing[1]=="local_measure":
            grader = runpy.run_path(str(root/"scripts/materials/inventory_latency.py"))["local_measure"]()
        agent, executable = cli._ready(worker["agent"],os.environ)
        ConfigError.reject_if(not agent.allowance, "Live subscription readings unavailable. Use the zero-call preview.")
        launcher = runpy.run_path(str(root/"scripts/paired_screen.py"))
        worker = launcher["worker_settings"](recipe, agent, executable, os.environ, interactive=True) | {
            "runtime":str(Path(sys.base_prefix).resolve()), "speed":worker["speed"]}
        options = {"panel":mode, "version":worker["version"]} if panel else {}
        if panel:
            worker["panel"] = mode
            if mode in ("batch","reports"):
                worker["grader_runtime"] = grader
            try:
                worker["argv"] = cli._template(agent, executable, launcher["ROLE"], worker["model"], worker["effort"],
                                                fixed_schema=mode!="sources" and not recipe.get("unattended")
                                                and args.study not in ("R07","handoff"), **options)
            except ValueError as exc:
                raise ConfigError(str(exc)) from None
        def snapshot():
            try:
                current = agent.allowance(executable, os.environ, worker["model"],worker["effort"],str(directory))
                return current | {"host":agent.name, "actual_model":worker["model"],
                                  **{k:worker[k] for k in ("model","version","effort","speed")}}
            except (TypeError, AttributeError, KeyError, OSError, ValueError):
                raise ConfigError("Could not verify account, model or payment status. Preview only.") from None
        snap = snapshot()
        study = interactive.Study(name, worker, ceiling, os.environ)
        study.manifest["answerer"]["argv"] = cli._template(agent, executable, "task-requester", worker["model"], worker["effort"], **options)
        if panel:
            study.manifest["revision"] = runpy.run_path(str(root/"scripts/exchange.py"))["revision"](root)
            study.manifest["interviewer"] = cli._template(agent, executable, "task-interviewer", worker["model"], worker["effort"], **options)
        study.log_path = ledger
        assets = [__file__, budget.__file__, log.__file__, cli.runner.__file__, root/"scripts/materials/bank.py", root/"scripts/materials/inventory_latency.py",
                  root/"scripts/materials/window_queries.py", root/"AGENTS.md", root/"bench/brief-growth.md"]
        if recipe.get("private_work"):
            assets.extend((outcome_panel.__file__,work_reading.__file__,work_records.__file__))
            study.manifest["work_inputs"] = recipe["work_inputs"]
        if mode=="reports":
            assets.extend(root/("scripts/materials/project_regressions."+ext) for ext in ("py","json"))
        skills = {side:treatments.parse("skill:"+str(root/path),os.environ,root) for side,path in recipe["skills"].items()}
        study.manifest.update(limit=ceiling, weekly_cap=args.week_cap, recipe=paired_session.digest(recipe),
            host=budget.history_key(snap,None), code=[hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in assets],
            skills={side:s["sha256"] for side,s in skills.items()})
        if args.repair_route:
            prior = [r for r in rows if r["kind"]=="interactive-result" and key(r)==args.repair_route and r["attempt"]==1]
            if (len(prior)!=1 or prior[0]["resolved"] or prior[0]["unauthorized"] or result["state"]=="locked"
                    or any(known.get(k)!=v for k,v in study.manifest.items()
                           if k not in ("code","worker","answerer","protocol_sha256"))
                    or any(known["worker"].get(k)!=v for k,v in worker.items() if k not in ("argv","launcher_sha256"))
                    or known["protocol_sha256"]==study.manifest["protocol_sha256"]):
                raise ConfigError("Require one safe, metered route miss, the same settings and a protocol repair.")
            study.manifest["route_repair"] = {"case":args.repair_route[0], "first":prior[0]["id"],
                                               "original":paired_session.digest(known)}
        if "panel" in recipe:
            study.manifest["panel"] = recipe["panel"]
        if spec["cases"] == "delivery":
            pool = recipe["studies"]["ordinary"]["pool"] if args.study=="article" else spec["pool"]
            study.manifest["control_identity"] = paired_session.digest([recipe["delivery"], pool,
                worker, study.manifest["protocol_sha256"], study.manifest["requester"], interactive.CAP])
        if args.study=="article":
            if changed := [k for k in ("host","code","control_identity","answerer","skills") if control[k]!=study.manifest[k]]:
                raise ConfigError(f"Controls belong to another host, version or protocol ({', '.join(changed)}). No automatic rerun.")
            if qualification_info:
                study.manifest.update(qualification=qualification_info)
            study.manifest.update(article=recipe["article"],controls=controls_pin,
                                  lineage=maintenance.digest(maintenance.registry(root)[0]["instructions"]))
            if not known or "control_manifest_sha256" in known:
                study.manifest["control_manifest_sha256"] = paired_session.digest(control)
            compare_daily = mode!="reports" and (not known or "daily" in known)
            try:
                daily = treatments.daily_base(root, os.environ) if compare_daily else None
            except (OSError, ConfigError):
                daily = {}
            if not recipe["article"].get("evaluation") and (drafts := brief_drafts(root, args, study.manifest, daily)):
                study.manifest["growth_sha256"] = treatments.files_sha256(drafts["growth"])
                if compare_daily:
                    study.manifest["daily"] = daily_pair(drafts)
        if result["state"] == "pending" or args.approve:
            study.freeze(create=False)
            selection = [args.limit, result["pending"] if args.limit else None] if panel else []
            if recipe.get("private_work"):
                selection.append(args.work_link)
            result["approval"] = paired_session.digest([args.study,study.manifest,*selection])[:20]
        elif known and known["host"] != study.manifest["host"]:
            raise ConfigError("The host or account changed. Use --report for the original result.")
    worker = known.get("worker",worker)
    # A treatment can stop before it creates a manifest. Shared controls still count.
    result["simulated"] = simulated_worker(known.get("host") or snap,worker,control)
    result["comparison"] = {"article":f"Reviewed instruction vs shared A1 on {len(tasks)} requests. Keep the requester blind.",
        "routes":"Registered preview, missing comparator and rewrite only. Stop at confirmation.",
        "R07":"Ordinary target twice, then pressure on all six under the frozen rules on reachable targets and possible gains.",
        "ordinary":f"Ordinary interactive worker (A1) on {len(tasks)} requests. Inspect actual misses.",
        "interactive":"Reuse A1 against the copy workflow (B1), same-session candidate (B2) and four shell controls.",
        "handoff":"Unattended original (A0) twice against a prepared copy (B1) on six executable requests."}[args.study]
    context = "saved" if args.report or args.record_quiet else "supplied" if args.reading else "preflight"
    if recipe.get("unattended"):
        result["comparison"] = ("Ordinary delivery" if args.study=="ordinary" else "Instruction vs shared ordinary delivery") + (
            f" on {len(tasks)} requests. One worker turn each. Neither arm can ask a requester.")
        result["reserve_basis"] = "Single-turn host reserve. Actual usage can exceed a reserve during a turn."
    result.update(allowance=budget.forecast(snap,scope,past,cap=args.week_cap), ceiling=ceiling,
                  week_cap=args.week_cap, reading_context=context if snap else "unavailable",
                  plan_tier=snap.get("plan"), reading_source=snap.get("source"),
                  estimate_basis="complete-scope estimate" if result["own"]["calls"] else scope["startup"],
                  sampled_at=snap.get("at"), checked_at=snap.get("checked_at"), turn_timeout_s=recipe["timeout_minutes"]*60,
                  worker={k:worker.get(k) for k in ("agent","version","model","effort","speed")},
                  check=spec["check"], scope=scope, model_calls=0)
    if gaps and not args.report:
        result["missing_capabilities"] = gaps
        add_stop(result, "The selected worker lacks " + ", ".join(gaps) + ".")
    if panel:
        if result["state"]=="pending" and not args.report:
            selected = result["pending"][:args.limit]
            result["approval_scope"] = estimate(recipe,[item for item in tasks if list(item[0]) in selected])
            result["approval_scope"]["assignments"] = selected
        result["attestation"] = "Confirm included use only and no credit fallback." if snap.get("windows") else "Verify plan login, credits off and remaining limits manually. Percentage unknown."
        if snap.get("checked_at") and any(not budget.current(snap,w) for w in snap["windows"].values()):
            result["attestation"] += " Cached or missing windows are unknown. Explicit first-measurement approval required."
    risk = result["allowance"]["weekly"]
    if args.account and not args.approve and not args.report and result["state"]=="pending":
        # Check feasibility assuming consent. Execution checks explicit consent separately.
        try:
            budget.guard(snap,result["allowance"],safe=True,accepted_first=True,cap=args.week_cap, **budget.headroom(rows,snap))
        except ConfigError as exc:
            add_stop(result, str(exc))
    if result["state"]=="locked" and not args.approve:
        add_stop(result, result["decision"])
    if args.hard or risk in ("over user limit","expanded study required") or args.week_cap and risk=="unknown":
        add_stop(result, "A hard cap cannot be enforced within a turn." if args.hard else "Weekly budget · " + risk)
    if link:=getattr(args,"work_link",None) or recipe.get("article",{}).get("evaluation"):
        if reason:=cap_stop(link,[*args.shared,*rows],result.get("approval_scope")):
            add_stop(result, reason)
    if not args.report and (due := maintenance.check(os.environ)):
        add_stop(result, maintenance.notice(due))
    if args.export:
        checksum = exchange(root).export(args.export,known,result,rows,args.shared)
        saved = dict(sha256=checksum,study=args.study,state=result["state"],model_calls=0,simulated=result["simulated"])
        print(json.dumps(saved) if args.json else f"Exported {result['state']} · SHA-256 {checksum} · review before sharing")
        return 0
    if result.get("approval"):
        exchange(root).resume_guard(recipe,args.study,rows,result["simulated"])
    if args.approve and args.approve != result.get("approval"):
        raise ConfigError("Approval does not match this account, scope, settings and budget. Review the plan.")
    if args.approve and result["state"] == "pending":
        if args.study == "interactive" and not args.reviewed:
            raise ConfigError("Verify pilot fairness, requester exposure, usage and actual ordinary failures first.")
        try:
            run(args, root, recipe, spec, study, skills, launcher, agent, executable, snapshot, snap, result, past)
        finally:
            if recipe.get("private_work"):
                after = records(ledger)
                if after!=rows:
                    work_records.checkpoint(home,study.manifest,after,before=rows)
        rows = records(ledger)
        result.update(summary(recipe, args.study, rows, shared=args.shared))
        result.pop("approval", None)
        known = study.manifest
    result["level"] = "simulation" if result["simulated"] else "development"
    if getattr(args,"use_plan",None):
        result["use_plan"] = args.use_plan
    if (args.study=="article" and recipe["article"].get("evaluation") or
            args.study=="ordinary" and recipe.get("private_work") and args.retain):
        observations = ledger_report(root,args,recipe,home,rows,result)
        if args.study=="article":
            reviewed_followup(root, args, recipe, home, known, observations, result)
    elif recipe.get("private_work"):
        result["evaluation"] = args.work_link
        result["brief"] = dict(action="defer",adopted=False)
    else:
        brief_followup(result, (root, home, args, known))
    return render(result, args.json)
