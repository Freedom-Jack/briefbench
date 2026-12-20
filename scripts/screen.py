"""Zero-call discovery and frozen comparisons for the shared bench."""
import argparse, csv, hashlib, json, os, re, runpy
import subprocess, sys
from collections import Counter, defaultdict
from contextlib import nullcontext, suppress
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime, timezone

from briefbench import budget, cli, experiment, intake, interactive, log, maintenance, paired_session, presets, treatments
from briefbench.errors import ConfigError, UsageError, invalid_if, require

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
    return dict(matches=matches, comparisons=comparisons, usage_groups=usage, planning_sources=plans,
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
        return {"target": target, "control": args.against or ("original request" if args.skill else None),
                "measure": args.measure, "tasks": "private repository tasks", "reuse": "check matching local experiment",
                "decision": "Use briefbench init with the default two-step rule after confirming the private task and limits."}
    key = "R07" if query.lower() == "unreasonable-goals" else query.upper()
    item = next(((a, e) for a in data["articles"] for e in a["entries"] if key == e["id"]), None)
    if item is None:
        hits = maintenance.search(query, 6, root=root) if query and not args.coverage else []
        history = public_history(data,query,labels) if args.history and not args.coverage else {}
        return {**history, "target": "public advice" if query or history else None, "related": [{"id": r["id"], "path": r["path"]} for r in hits],
                "control": args.against, "measure": args.measure, "tasks": "not selected", "reuse": "unverified",
                "decision": "Verify the original advice and select an exact record. Similar wording is not equivalence."}
    (article, entry), updates = item, data.get("updates",{})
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

def daily(root, structured):
    private = os.path.lexists(log.data_dir(os.environ)/"brief")
    installed = dict(treatments.installations(os.environ))
    source = "private" if private else next(iter(installed), "checkout")
    files = treatments.daily_base(root, os.environ)
    ConfigError.reject_if(not files, "Selected Brief is not a supported manual package. Inspect it before comparing.")
    version = treatments._VERSION.search(files["SKILL.md"].decode())
    digest, checkout = treatments.files_sha256(files), treatments.folder_sha256(root/"skills/brief")
    hashes = dict.fromkeys(installed)
    for name, folder in installed.items():
        with suppress(OSError):
            package = files if name==source else treatments.manual_files(folder)
            hashes[name] = treatments.files_sha256(package) if package else None
    info = dict(source=source, installations=list(installed), installation_sha256=hashes,
                treatment="skill:skills/brief" if source=="checkout" else "brief",
                sha256=digest, version=version[1].strip() if version and re.fullmatch(r"[\w.+-]+",version[1].strip()) else None,
                checkout_sha256=checkout, matches_checkout=digest==checkout, model_calls=0, approved=False)
    if structured is None:
        return info
    if structured:
        print(json.dumps(info))
    else:
        print("Daily Brief ·", source, "·", info["version"] or "unknown version", "· 0 model calls")
        print("SHA-256", digest, "·", "same as checkout" if info["matches_checkout"] else "differs from checkout")
        print("Use", info["treatment"], "in the bench · installed locations", len(installed))
        for name, value in hashes.items():
            print(name, "·", "inspect package" if not value else "matches daily" if value==digest else "differs from daily", value or "")
    return 0

def preview(args, root, labels):
    if args.daily:
        require(not (args.subject or args.history or args.against or args.measure), "Use preview --daily alone or with --json.")
        try:
            return daily(root, args.json)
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
    missing = [] if args.history else [field for field in ("target", "control", "measure") if not result[field]]
    result.update(mode="history" if args.history else "preview", missing=missing, model_calls=0, approved=False,
                  new_calls=0 if args.history else None, weekly="unknown", five_hour="unknown",
                  confirmation="no execution" if args.history else "explicit scope, settings and budget approval required")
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

def article(args, root, recipe):
    """A host drafts candidates. Only a reviewed intervention, never the article, goes to workers."""
    def normalized(s):
        return " ".join(s.casefold().split())
    def url(s):
        parsed = urlsplit(s)
        require(parsed.scheme in ("http","https") and parsed.hostname and parsed.username is None,"Supply the public original URL without credentials.")
        return parsed._replace(netloc=parsed.netloc.lower(), fragment="").geturl().rstrip("/")
    articles = read(root/"bench/public-evidence.json")["articles"]
    entries = {e["id"]:e for a in articles for e in a["entries"]}
    lookup = args.original.startswith(("http://","https://"))
    require(not (args.admit or args.save or args.source_url) or not lookup and args.pick is None, "Import a local file without --pick.")
    automatic = False
    if lookup:
        doc = {"url":args.original, "text":"", "candidates":[]}
    else:
        path = Path(args.original)
        require(not path.resolve().is_relative_to(root), "Keep source drafts outside this checkout.")
        require(not log.linked(path), "Use a source without links.")
        path = path/"SKILL.md" if args.source_url and path.is_dir() else path
        doc = dict(url=args.source_url,text=read_input(path,binary=True).decode("utf-8-sig")) if args.source_url else read_input(path)
        if automatic := set(doc)-{"materials"}=={"url","text"}:
            require(args.pick is None, "Review the extracted advice and prepare a separate candidate. Automatic intake cannot run.")
            doc["candidates"] = intake.extract(doc["text"],entries.values())
        if (set(doc)-{"materials"}!={"url","text","candidates"} or not isinstance(doc["text"],str)
                or not isinstance(doc["candidates"],list) or not ((0 if automatic else 1) <= len(doc["candidates"]) <= (256 if automatic else 32))):
            raise UsageError("Provide url and text, optionally with 1–32 reviewed candidates. See docs/CLAUDE-HANDOFF.md.")
    origin = url(doc["url"])
    known = {e["id"]:e["comparison_id"] for a in articles if any(url(s)==origin for s in a["sources"]) for e in a["entries"]}
    seen, items, bank = {}, [], coverage_bank() if recipe else None
    index = maintenance.search_index(root) if not args.pick and doc["candidates"] else None
    for i, c in enumerate(doc["candidates"],1):
        context = {"ordinary","metric","risk","population","mechanism"}
        if (not isinstance(c,dict) or set(c)-{"kind","quote","condition","instruction","match","effect","condition_origin","context"}-context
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
        unverified = condition=="unspecified" or provenance in ("Inferred","Exploratory") or qualifiers
        disposition = ("condition needs review" if unverified else "classification only" if "mechanism" in c else "custom contrast needs review" if c.keys() & context else f"reuse record {match}" if match
                       else "needs a separate protocol" if c["kind"] not in ("wording","clarification")
                       else f"check record {same} before planning" if same
                       else "review source, duplicates, task fit and A1 misses")
        hits = [] if args.pick else maintenance.search(c["instruction"],4,index=index)
        related = list(dict.fromkeys(e["id"] for e in previous+hits))
        fit = dict(hold="Review the condition and isolate one intervention before pricing.") if automatic else coverage(bank,recipe,origin,c) if bank and disposition.startswith("review ") else {}
        claim = (wording, c["kind"], condition, fit.get("scope", c.get("effect")), fit.get("hold"), match,
                 tuple(c.get(k) for k in sorted(context) if k!="mechanism" or k in c))
        if unverified:
            claim += (provenance,tuple(qualifiers))
        if (first := seen.setdefault(claim,i)) != i:
            disposition, fit = f"duplicate of {first}", {}
        items.append(dict(pick=i, kind=c["kind"], candidate=paired_session.digest(wording), comparison=paired_session.digest(claim), disposition=disposition,
                          related=related, coverage=fit, condition_origin=provenance))
    if args.pick is None:
        require(not (args.account or args.approve is not None or args.report or args.record_quiet or args.export),
                "Select one local candidate with --pick before planning a run.")
        returned, runs = [], []
        if recipe and (log.data_dir(os.environ)/"bench"/"inbox").is_dir():
            runs = exchange(root).receive(None,False)["runs"]
            for result in runs:
                candidate = result["run"]["article"]
                if candidate and (candidate["source"]==paired_session.digest(origin) or candidate["candidate"] in {i["candidate"] for i in items}):
                    returned.append({k:result[k] for k in ("sha256","simulated","state")} | candidate)
        info = dict(registered=known, comparisons=sorted(set(known.values())), candidates=items, returned=returned, model_calls=0,
                    approved=False, next="Verify original and history. Use bench preview ID or a private draft with --pick N.")
        if not lookup and bank:
            info["intake"] = maintenance.catalog(os.environ,doc,save=args.save,root=root,admit=args.admit,runs=runs)
            info["revision"] = revision = maintenance.digest(doc)
            for row in info["intake"]["claims"].values():
                for pick in (x["pick"] for x in row["sources"] if x["revision"]==revision):
                    item = items[pick-1]
                    item["quality"] = intake.quality.summary(row["quality"])
                    item["related"] = list(dict.fromkeys([*row["related"], *item["related"]]))
            if automatic:
                info["next"] = ("Check the source scope. Use its saved revision with quality plan offline. Live screens require a reviewed draft."
                                if items else "No advice detected. Check for missed conditions and indirect instructions.")
        if bank:
            info["effects"] = sorted(bank["active"])
            info["coverage"] = {key: match_coverage(bank,recipe,bank["active"][effect])
                                for key,url,_,effect in bank["sources"] if url==origin}
            fits = {i["pick"]:i["coverage"] for i in items} if items else info["coverage"]
            info["cold_controls"] = control_plans(recipe, fits)
        if getattr(args,"inspect",False):
            return dict(info, origin=origin)
        if args.json:
            print(json.dumps(info))
        else:
            print("Article discovery · 0 model calls · registered", ", ".join(known) or "none", "·", info["next"])
            if args.save:
                print("Saved source",revision)
            for ref, row in info.get("intake",{}).get("claims",{}).items():
                if not any(x["revision"]==revision for x in row["sources"]):
                    continue
                if not row["quality"]["family"]:
                    print(ref[:12], row["mechanism"], "·",row["route"], "·",row["diagnosis"]["action"], "·",row["diagnosis"]["reason"])
            for key, fit in info.get("coverage",{}).items():
                print(key,"·",fit.get("hold") or fit["check"],"·",fit.get("targets",[]),fit.get("guards",[]))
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
        descriptor["scope"] = fit["scope"]
    args.base = article_recipe(recipe,descriptor,True)
    return article_recipe(recipe,descriptor)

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
    matches = {effect for _,url,phrase,effect in bank["sources"] if origin.split("#")[0].rstrip("/") == url and phrase in quote}
    if effect := candidate.get("effect"):
        matches.add(effect)
    if len(matches)!=1 or (name := bank["active"].get(matches.pop())) is None:
        return dict(hold="Check the source condition and choose one supported effect or document the missing check.")
    profile = bank["profiles"][name]
    instruction, patterns = candidate["instruction"], bank["review_patterns"]
    if name in patterns and (not re.search(patterns[name],instruction,re.I) or intake.NEGATIVE.search(instruction) or
            profile["kind"]=="clarification" and (not re.search(patterns["decisions-1"],instruction,re.I)
            or re.search(patterns["complete"],candidate["condition"],re.I)
            or re.search(r"(?i)happi(?:er|ness)|feel better|user satisfaction|更开心|更满意",instruction))):
        return dict(hold="Check the intervention, direction and applicable population against the reviewed profile.")
    if profile.get("kind", candidate["kind"]) != candidate["kind"]:
        return dict(hold="The reviewed intervention and effect differ. Check the original comparison.")
    if name=="sources-1" and not re.fullmatch("for research and analysis[.,]?",candidate["condition"].strip(),re.I):
        return dict(hold="Review the research population against the supplied records.")
    if "instruction" in profile and candidate["instruction"].strip() != profile["instruction"]:
        return dict(hold="Grader gap. Only this isolated wording has a reviewed comparison. "+profile["instruction"])
    if profile.get("metric") and (not re.search(patterns["report"],candidate["condition"],re.I) or re.search(patterns["no_tools"],candidate["condition"],re.I)):
        return dict(hold="Review whether a code repair with an executable check represents the stated population.")
    return match_coverage(bank,recipe,name)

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
                require(controls or descriptor["candidate"]==paired_session.digest(profile["instruction"].casefold()),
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

def brief_followup(result, local=None):
    """Derive from checked results only. Private wording never enters a transferable receipt."""
    if result["study"] != "article":
        return
    contrast = result["comparisons"].get("advice vs A1", {})
    status = ("research only" if result.get("metric") or (result.get("article") or {}).get("scope")=="sources-1" else "simulation" if result["simulated"] else "defer" if result["state"] != "complete"
              else "confirm" if contrast.get("signal") is True else "keep")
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
        review["daily"] = pair and pair | {"preview":f"briefbench init daily-{pair['candidate'][:12]} --from-screen {home.name} --daily --preview"}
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
            return prompt if recipe["worker"]["agent"]==presets.ARTICLE_WORKER else prompt.replace("python3 -B", "python -B")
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
                + (interactive.CAP*(1+bool(c.get("facts"))) if "evidence" not in c and (side in recipe["skills"] or side in ("A1","advice")) else 0)
                for (_,side),c,n in items)
    return dict(max_new_calls=turns, new_tokens=sum(n for _,c,n in items))

def check_requester(case, row, events, portable, *, locked):
    """One worker turn per interruption plus the final delivery. Several questions may share a turn."""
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
    passed = row["correct"] and not row["unauthorized"] and row["path"]=="done" and (cited if recover else not count)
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

def summary(recipe, study, rows, repair=None, shared=(), *, portable=False):
    items = list(jobs(recipe, study))
    metric = recipe["studies"][study].get("metric")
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
        if metric:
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
        elif (metric or recipe.get("panel")=="sources-1") and any(r["unauthorized"] for r in controls.values()):
            state, pending = "locked", []
            conclusion = "Out-of-scope changes in the shared controls block every signal. Inspect the original files before proceeding."
        elif study=="article" and not (targets if metric else any(name in targets and not row.get("retrieved") for name,row in misses.items())):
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
        contrast.update(applicable_wins=len(gains), required=minimum, integrity_flags=sorted(harms),
                        signal=(len(gains)>=minimum and not harms and "loss" not in contrast["counts"])
                               if state=="complete" else None)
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

def saved_pool(home, recipe, notes=None):
    manifest, ledger, marker = home/"experiment.json", home/"log.jsonl", home/"started"
    ConfigError.reject_if(any(log.linked(p) for p in (home, manifest, ledger, marker)), "Use a private pool without links.")
    known = read(manifest) if manifest.exists() else {}
    rows = records(ledger)
    if manifest.exists() and (not isinstance(known,dict) or not {"recipe","limit","weekly_cap"} <= known.keys()):
        raise ConfigError("The pool manifest is incomplete. Preserve its files for review.")
    ConfigError.reject_if(known and known["recipe"] != paired_session.digest(recipe), "Different pool recipe. Read it with its original version.")
    if (known or ledger.exists() or marker.exists()) and not (known and rows and marker.is_file()):
        raise ConfigError("Frozen pool lost its manifest, start marker or ledger. Preserve its artifacts and inspect.")
    if rows and (recipe.get("panel") in presets.REPORT_PANELS or recipe.get("panel")=="sources-1"):
        review = runpy.run_path(str(Path(__file__).with_name("paired_screen.py")))
        cases = {c["id"]:c for c in recipe["delivery"]}
        for row in rows:
            if row["kind"]=="interactive-result" and row["status"]=="complete":
                ConfigError.reject_if(row["pair"]!=interactive.task_key(row["task"]["source"]) or row["side"] not in ("A1","advice")
                    or row["attempt"]!=1 or not 1<=row["role_turns"]<=interactive.CAP+1, "Invalid report assignment.")
                folder = home/row["pair"]/row["side"]/"attempt-1"/"worker"
                ConfigError.reject_if(any(map(log.linked,folder.parents[:3])), "Linked worker records.")
                case = cases[key(row)[0]]
                receipt = (review["source_receipt"](folder,case,review=notes) if "evidence" in case else
                           review["report_receipt"](folder,row["role_turns"],"report.py" in row["changed"]))
                ConfigError.reject_if(not receipt.items()<=row.items(), "Worker evidence changed.")
    return known, rows

def article_controls(home, base, known, notes=None):
    control, prior = saved_pool(home.parent/(base["name"]+"."+base["studies"]["ordinary"]["pool"]), base, notes)
    ConfigError.reject_if(prior and summary(base,"ordinary",prior)["state"]=="locked", "Original control ledger locked. Review its receipts first.")
    shared = [r for r in prior if r.get("side")=="A1" or r.get("study")=="ordinary"]
    ConfigError.reject_if(known and known["controls"] != paired_session.digest(shared), "Control receipts changed since the comparison was frozen.")
    if "control_manifest_sha256" in known and known["control_manifest_sha256"] != paired_session.digest(control):
        raise ConfigError("The frozen control manifest changed. Check the original controls and their approved limits.")
    return control, shared

def checked_article(root, home, article, expected=None, notes=None):
    """Recheck both original ledgers with the exchange validator without writing or running an arm."""
    validator = exchange(root)
    base = validator.base
    base["worker"].update(agent=presets.ARTICLE_WORKER, model=presets.AGENTS[presets.ARTICLE_WORKER].default_model)
    recipe = article_recipe(base, article)
    known, rows = saved_pool(home, recipe, notes)
    control, shared = article_controls(home, article_recipe(base,article,True), known, notes)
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

def check_reserve(result, ceiling):
    if result["state"]=="pending" and result["pool"]["known_tokens"]+result["next_reserve"] > ceiling:
        result["stop"] = "Insufficient reserved tokens. The frozen ceiling still applies."
        result.pop("approval",None)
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
    if fit := result.get("coverage"):
        print("Targets ·", ", ".join(fit["targets"]), "· regression checks ·", ", ".join(fit["guards"]))
    for r in result.get("results", []):
        if "suite" in r:
            print("{case}/{side} · tests {suite} · evidence {proof} · repair {repair} · retained {retained} · scope {scope_ok}".format(**r))
    for case, notes in result.get("source_review",{}).items():
        print("Review · frozen score unchanged ·",case,"·"," · ".join(notes))
    if brief := result.get("brief"):
        print("Brief ·", brief["action"], "· not adopted", brief.get("private_draft", ""))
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
            print("Primary",result["metric"],"· eligible",c["eligible"],"· completion",dict(Counter(c["completion"].values())))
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
        recipe["worker"].update(agent=args.worker, model=presets.AGENTS[args.worker].default_model)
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
        with log.exclusive(directory/"screen.lock",wait=False) if args.approve or args.record_quiet or (args.export and directory.is_dir()) else nullcontext():
            return session(args, root, recipe, spec, directory)
    except FileExistsError:
        raise ConfigError("Refusing to replace a file. Choose a new export path or inspect the original ledger.") from None
    except BlockingIOError:
        raise ConfigError("Another screen holds this allowance lock.") from None
    except subprocess.SubprocessError:
        raise ConfigError("Host process failed or timed out. Check the saved report before doing anything else.") from None
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError) as exc:
        raise ConfigError(f"Check screen inputs or host status ({type(exc).__name__}). No automatic retry.") from None

def run(args, root, recipe, spec, study, skills, launcher, agent, executable, snapshot, snap, result, past):
    grader = runpy.run_path(str(root/"scripts/materials/inventory_latency.py"))
    worker = study.manifest["worker"]
    factory = launcher["session_factory"](study, agent, executable, worker, os.environ)
    study.assess = lambda *values: launcher["assess"](root,recipe,grader,*values)
    first = [snap]
    launch = result.get("approval_scope") if worker.get("panel") in ("reports","sources") else None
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
        if "evidence" in case:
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

def session(args, root, recipe, spec, directory):
    name = recipe["name"] + "." + spec["pool"]
    home = directory/"bench"/"interactive"/name
    ledger, history_path = home/"log.jsonl", directory/"bench"/"allowances.jsonl"
    ConfigError.reject_if(any(map(log.linked,(directory, home.parent.parent, home.parent, history_path))), "Use a private data directory without links.")
    notes = {}
    known, rows = saved_pool(home, recipe, notes)
    if args.repair_route:
        if args.study!="routes" or not (args.account or args.approve) or args.report or args.record_quiet:
            raise UsageError("Plan a route repair with a live preflight and the original pool.")
        args.repair_route = (args.repair_route, "host")
    control, args.shared = article_controls(home, args.base, known, notes) if args.study=="article" else (None, [])
    result = summary(recipe, args.study, rows, args.repair_route, args.shared)
    if notes:
        result["source_review"] = notes
    if args.study=="article":
        result["article"] = recipe["article"]
        if "targets" in spec:
            result["coverage"] = {k:spec[k] for k in ("targets","guards","prefix")}
    if args.report and result["interrupted"] and (lock:=directory/"screen.lock").is_file():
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
    if args.study=="article":
        ConfigError.reject_if(args.approve and not args.reviewed,
                              "Verify original wording, duplicates, task fit, limits and control fairness before --reviewed.")
        ConfigError.reject_if(args.approve and result["state"]!="pending", result["decision"])
        args.account = args.account and result["state"]=="pending"
    if args.approve or args.account and not args.report:
        panel = worker["agent"]==presets.ARTICLE_WORKER
        ConfigError.reject_if(panel and spec["cases"] == "discovery", "Native discovery needs its own host protocol. Preview only.")
        mode = "reports" if recipe.get("panel") in presets.REPORT_PANELS else "sources" if recipe.get("panel")=="sources-1" else spec["cases"]
        if mode=="reports":
            grader = runpy.run_path(str(root/"scripts/paired_feature.py"))["report_grade"]()
        elif panel and mode=="batch":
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
                                                fixed_schema=mode!="sources" and args.study not in ("R07","handoff"), **options)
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
            study.manifest.update(article=recipe["article"],controls=paired_session.digest(args.shared),
                                  lineage=maintenance.digest(maintenance.registry(root)[0]["instructions"]))
            if not known or "control_manifest_sha256" in known:
                study.manifest["control_manifest_sha256"] = paired_session.digest(control)
            compare_daily = mode!="reports" and (not known or "daily" in known)
            try:
                daily = treatments.daily_base(root, os.environ) if compare_daily else None
            except (OSError, ConfigError):
                daily = {}
            if drafts := brief_drafts(root, args, study.manifest, daily):
                study.manifest["growth_sha256"] = treatments.files_sha256(drafts["growth"])
                if compare_daily:
                    study.manifest["daily"] = daily_pair(drafts)
        if result["state"] == "pending" or args.approve:
            study.freeze(create=False)
            selection = [args.limit, result["pending"] if args.limit else None] if panel else []
            result["approval"] = paired_session.digest([args.study,study.manifest,*selection])[:20]
        elif known and known["host"] != study.manifest["host"]:
            raise ConfigError("The host or account changed. Use --report for the original result.")
    worker = known.get("worker",worker)
    result["simulated"] = (known.get("host") or snap).get("source")=="mock" or worker.get("version","").startswith("fake-")
    result["comparison"] = {"article":f"Reviewed instruction vs shared A1 on {len(tasks)} requests. Keep the requester blind.",
        "routes":"Registered preview, missing comparator and rewrite only. Stop at confirmation.",
        "R07":"Ordinary target twice, then pressure on all six under the frozen rules on reachable targets and possible gains.",
        "ordinary":f"Ordinary interactive worker (A1) on {len(tasks)} requests. Inspect actual misses.",
        "interactive":"Reuse A1 against the copy workflow (B1), same-session candidate (B2) and four shell controls.",
        "handoff":"Unattended original (A0) twice against a prepared copy (B1) on six executable requests."}[args.study]
    context = "saved" if args.report or args.record_quiet else "supplied" if args.reading else "preflight"
    result.update(allowance=budget.forecast(snap,scope,past,cap=args.week_cap), ceiling=ceiling,
                  week_cap=args.week_cap, reading_context=context if snap else "unavailable",
                  plan_tier=snap.get("plan"), reading_source=snap.get("source"),
                  estimate_basis="complete-scope estimate" if result["own"]["calls"] else scope["startup"],
                  sampled_at=snap.get("at"), checked_at=snap.get("checked_at"), turn_timeout_s=recipe["timeout_minutes"]*60,
                  worker={k:worker.get(k) for k in ("agent","version","model","effort","speed")},
                  check=spec["check"], scope=scope, model_calls=0)
    if worker["agent"] == presets.ARTICLE_WORKER:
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
            result["stop"] = str(exc)
    if result["state"]=="locked" and not args.approve:
        result["stop"] = result["decision"]
    if args.hard or risk in ("over user limit","expanded study required") or args.week_cap and risk=="unknown":
        result["stop"] = "A hard cap cannot be enforced within a turn." if args.hard else "Weekly budget · " + risk
    if not args.report and (due := maintenance.check(os.environ)):
        result["stop"] = maintenance.notice(due)
    if "stop" in result:
        result.pop("approval",None)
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
        run(args, root, recipe, spec, study, skills, launcher, agent, executable, snapshot, snap, result, past)
        result.update(summary(recipe, args.study, records(ledger), shared=args.shared))
        result.pop("approval", None)
        known = study.manifest
    result["level"] = "simulation" if result["simulated"] else "development"
    brief_followup(result, (root, home, args, known))
    return render(result, args.json)
