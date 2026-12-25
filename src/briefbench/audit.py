"""Paired predictions and sealed, independently supplied references. No answer execution here."""
import math, re
from collections import Counter, defaultdict
from urllib.parse import urlsplit

from . import diagnostics, intake, maintenance, quality, stats
from .errors import require
from .paired_session import digest

AXES = ("author","source","relation","scenario","template")
def normalized(value):
    return " ".join(value.casefold().split())

def origin(value):
    link = urlsplit(normalized(value))
    return (link.netloc.removeprefix("www.")+link.path.rstrip("/")) if link.hostname else normalized(value)

def identity(instruction,condition):
    return digest([normalized(instruction),normalized(condition)])

def protocol(root, settings, public):
    checks = {f:quality.protocol(root,settings["quality"],f) for f in settings["quality"]["families"]}
    return digest([settings,public,checks,intake.admission.RULES,*((root/"src/briefbench"/(k+".py")).read_text(encoding="utf-8") for k in ("audit","diagnostics","intake","stats","admission"))])

def freeze(doc, settings, root, home, public, reports):
    """Use the same parser, coverage and artifact outcomes as normal work. Gold is absent."""
    require(set(doc)=={"kind","commitment","domain","unit","exposed","articles"} and doc["kind"] in ("synthetic","held-out")
        and re.fullmatch("[0-9a-f]{64}",doc["commitment"]) and doc["domain"].strip() and doc["unit"] in ("tokens","seconds","minutes")
        and set(doc["exposed"])==set(AXES) and all(isinstance(v,list) for v in doc["exposed"].values()) and 0<len(doc["articles"])<=100,"Declare the population, split, unit and sealed reference hash.")
    known = {ax:{normalized(x) for x in doc["exposed"][ax]} for ax in AXES}
    entries = {e["id"]:e for a in public["articles"] for e in a["entries"]}
    known["source"] = {origin(s) for s in known["source"]} | {origin(url) for a in public["articles"] for url in a["sources"]}
    for entry in public["updates"]["entries"].values():
        known["source"].add(origin(entry["source"]))
        known["author"].add(normalized(entry["group"]))
    known["relation"].update(map(normalized,entries.keys() | public["updates"]["entries"].keys()))
    cfg,resolve = settings["quality"],quality.resolver(root,settings,home)
    for family,spec in cfg["families"].items():
        known["scenario"].update([*spec["cases"],*spec["reserve"]])
        known["template"].update([family,spec["version"]])
    results, groups, fingerprints = {},[],set()
    modes = {"host" if "revision" in item else "inventory" for item in doc["articles"].values()}
    require(len(modes)==1,"Separate host readings from legacy inventory diagnostics.")
    mode, = modes
    burden = Counter()
    for key,item in doc["articles"].items():
        axes = {a:normalized(item[a]) for a in AXES}
        scope = item["stratum"]
        require(set(item)-{"revision"}=={*AXES,"text","stratum","batches"} and all(axes.values()) and
                scope in ("repeat","technique","population","works") and re.fullmatch("[a-zA-Z0-9_-]{1,64}",key),"Supply the source and grouping fields.")
        link = urlsplit(axes["source"])
        require(link.hostname and link.scheme in ("http","https") and link.username is None,"Use the original source URL.")
        axes["source"] = origin(axes["source"])
        require(isinstance(item["batches"],list) and bool(item["batches"])==(scope=="works"),"Only outcome audits require batches.")
        overlap = {k for k,v in axes.items() if v in known[k]}
        allowed = {"repeat":{"relation"},"technique":set(),"population":{"relation"},"works":{"relation","scenario","template"}}[scope]
        require(overlap<=allowed and (scope!="repeat" or "relation" in overlap),"Exposed source, author, technique or task group. Recheck the split.")
        tags = {digest([k,v]) for k,v in axes.items()}
        fingerprints.update(digest([k,v]) for k,v in axes.items() if k not in allowed)
        text = item["text"]
        body = digest(normalized(text))
        require(body not in fingerprints,"A source is duplicated.")
        fingerprints.add(body)
        tags.add(body)
        if mode=="host":
            original = quality.load(home.parent/"maintenance","source",item["revision"],maintenance.digest)
            require(original.get("review") and "scope" not in original["review"].get("filtering",{})
                    and (original["url"],original["text"])==(item["source"],text)
                    and original["review"]["source"]==digest([item["source"],text]),
                    "Use a full host reading of this exact original. Selected passages cannot establish discovery.")
            candidates = original["candidates"]
            burden.update(decisions=len(candidates),assigned=original["review"]["assigned"],skipped=original["review"]["skipped"])
        else:
            candidates = intake.extract(text,entries.values())
        predictions, pairs, budgets = [],{},defaultdict(set)
        for c in candidates:
            result,bank = resolve(c)
            prior = diagnostics.existing(entries,c) if not intake.qualifications(c) else None
            claim = identity(c["instruction"],c["condition"])
            require(scope!="technique" or not prior,"A registered recommendation cannot be an unseen technique.")
            tags.add(claim)
            if scope=="technique":
                fingerprints.add(claim)
            predictions.append(dict(id=claim,admission=result["admission"],gap=result["goals"][result["primary"]]["gap"],goal=result["primary"],state=result["state"],prior=prior,blocked=result["execution"]=="blocked"))
            if bank.get("plan") and result["state"]!="unsupported" and result["execution"]!="blocked":
                budgets[bank["id"]].add(claim)
        for bid in item["batches"]:
            report = reports(bid)
            require(scope=="works" and (doc["kind"]=="synthetic")== (report["kind"]=="synthetic"),"Keep simulated and independent work separate.")
            for claim,study in report["studies"].items():
                require(any(study["condition"]==maintenance.digest(c["condition"].strip()) and study["intervention"]==maintenance.digest(c["instruction"].strip()) for c in candidates),
                        "Pair does not belong to an extracted claim.")
                for name,row in study["pairs"].items():
                    pair = digest(row["records"])
                    require(pair not in fingerprints,"Repeated work is one sample.")
                    fingerprints.add(pair)
                    tags.update(row["records"])
                    pairs[pair] = dict(decision=row["decision"],role=row["role"],case=name,claim=claim)
        groups.append(({key},tags))
        results[key] = dict(revision=item.get("revision"),stratum=scope,predictions=predictions,pairs=pairs,estimated_worker_calls=sum(8+4*len(keys) for keys in budgets.values()))
    # Connected groups stay together even if only one source links two templates.
    while groups:
        ids,keys = groups.pop()
        if other:=next((g for g in groups if keys & g[1]),None):
            other[0].update(ids)
            other[1].update(keys)
        else:
            for key in ids:
                results[key]["group"] = digest(sorted(ids))
    return dict(**quality.BOUNDARY,manifest=digest(doc),kind=doc["kind"],unit=doc["unit"],domain=digest(doc["domain"]),
                reading=mode,review_burden=burden,commitment=doc["commitment"],articles=results,protocol=protocol(root,settings,public),exposures=sorted(fingerprints))

def rate(values):
    hit,n = sum(v for _,v in values),len(values)
    groups = len({g for g,v in values})
    return dict(numerator=hit,denominator=n,groups=groups,value=hit/n if n else None,
                interval95=stats.interval(hit,n) if n and n==groups else None)

def audit(frozen, labels, targets):
    require(digest(labels)==frozen["commitment"] and labels["articles"].keys()==frozen["articles"].keys() and labels["nonce"].strip(),
            "Use the complete independently sealed references.")
    tallies = defaultdict(lambda:defaultdict(list))
    coverage, errors, cost, decisions, gaps, usable = Counter(),{},[],Counter(),Counter(),0
    # Single-post reference decisions carry no claim-level extraction annotations.
    if any("retain" in ref for ref in labels["articles"].values()):
        for key,ref in labels["articles"].items():
            article = frozen["articles"][key]
            require(set(ref)=={"retain"} and (ref["retain"] is None or type(ref["retain"]) is bool)
                    and not article["pairs"],"Use source-level reference decisions only for a reading audit.")
            keep = any(p["admission"]["eligible"] for p in article["predictions"])
            expected = ref["retain"]
            if expected is None:
                coverage["disputed"] += 1
            else:
                metric = "missed_sources" if expected else "extra_sources"
                tallies["all"][metric].append((article["group"],keep!=expected))
            decisions["retained" if keep else "held"] += 1
            if keep!=expected:
                errors[key] = dict(expected=expected,retained=keep)
        return dict(**quality.BOUNDARY,kind=frozen["kind"],accepted=False,reading=frozen["reading"],unit="source",
                    burden=frozen["review_burden"],decisions=decisions,disputed=coverage["disputed"],errors=errors,
                    metrics={k:rate(tallies["all"][k]) for k in ("missed_sources","extra_sources")},
                    cost=None,limits="One retain/hold decision per source. Reference quality and independence are unverified.")
    for key,ref in labels["articles"].items():
        article = frozen["articles"][key]
        def tally(metric, outcome):
            for section in ("all",article["stratum"]):
                tallies[section][metric].append((article["group"],bool(outcome)))
        predictions = article["predictions"].copy()
        for p in predictions:
            coverage[p["state"]]+=1
            coverage["blocked"]+=p["blocked"]
            if p["gap"]:
                gaps[p["gap"]]+=1
        misses, seen = [],defaultdict(set)
        for gold in ref["claims"]:
            match = identity(gold["instruction"],gold["condition"])
            # One instruction can promise multiple results on the same dimension. Require distinct evidence.
            used = seen[match,gold["goal"]]
            evidence = digest(gold["effect"].strip()) if gold.get("effect") else None
            require(gold["instruction"].strip() and gold["condition"].strip() and
                    (not used or evidence and None not in used and evidence not in used),
                    "Use unique exact gold claims.")
            used.add(evidence)
            pred = min((p for p in predictions if p["id"]==match and (not evidence or evidence in p["admission"]["support"])),
                       key=lambda p:p["goal"]!=gold["goal"],default=None)
            require(all(type(gold[k]) is bool for k in ("eligible","human")) and (type(gold["supported"]) is bool or gold["supported"] is None),
                    "Check eligibility and independent reference judgments.")
            if pred:
                predictions.remove(pred)
                tally("precision",True)
            else:
                misses.append(match)
            tally("recall",pred)
            tally("human",gold["human"])
            asserted = pred and pred["state"]=="comparable" and not pred["blocked"]
            valid = bool(asserted and gold["supported"] and pred["goal"]==gold["goal"])
            pending = not valid and gold["supported"] is not False
            tally("pending",pending)
            tally("human_or_pending",pending or gold["human"])
            if gold["prior"] or pred and pred["prior"]:
                tally("repeat_match",bool(pred) and pred["prior"]==gold["prior"])
            admitted = bool(pred and pred["admission"]["eligible"])
            if gold["eligible"]:
                tally("admission_miss",not admitted)
                tally("reuse",valid)
            else:
                tally("false_admission",admitted)
            if gold["supported"] is False:
                tally("false_support",asserted)
            if asserted:
                tally("supported_calls",valid)
            if gold["supported"] is None:
                coverage["disputed"]+=1
        for p in predictions:
            tally("precision",False)
            if p["state"]=="comparable" and not p["blocked"]:
                tally("supported_calls",False)
        errors[key] = dict(missed=misses,extra=[p["id"] for p in predictions])
        require(ref["pairs"].keys()==article["pairs"].keys(),"Include every frozen pair, including uncertain and unreviewed pairs.")
        for pair,truth in ref["pairs"].items():
            decision = article["pairs"][pair]["decision"]
            decisions[decision]+=1
            gain = decision in ("slight gain","clear gain","recovered")
            loss = decision in ("slight loss","clear loss","harm")
            usable += {"gain":gain, "loss":loss, "harm":decision=="harm", "equivalent":decision=="similar"}.get(truth,False)
            if truth=="gain":
                tally("gain_recall",gain)
            elif truth in ("loss","harm"):
                tally("loss_recall",loss)
                if truth=="harm":
                    tally("severe_miss",decision!="harm")
            elif truth=="equivalent":
                tally("false_clear_gain",decision in ("clear gain","recovered"))
                tally("false_preference",gain or loss)
            else:
                require(truth in ("disputed","unaudited"),"Unknown pair reference.")
                decisions["reference "+truth]+=1
        c = ref["cost"]
        require(type(c["matched"]) is bool and all(type(c[k]) in (int,float) and 0<=c[k]<=10**15 for k in ("cheap","full","calibration_minutes","audit_minutes")),
                "Provide costs in the same predeclared unit and separate review time.")
        cost.append(c)
    cheap = sorted(c["cheap"] for c in cost)
    full = sum(c["full"] for c in cost)
    metrics = {s:{k:rate(t[k]) for k in (*targets,"false_admission","admission_miss")} for s,t in tallies.items()}
    reuse = metrics.get("all",{}).get("reuse",{})
    per = lambda n:sum(cheap)/n if n else None
    return dict(**quality.BOUNDARY,kind=frozen["kind"],reading=frozen["reading"],review_burden=frozen["review_burden"],accepted=False,targets=targets,metrics=metrics,coverage=coverage,errors=errors,
        decisions=decisions,gaps=gaps,cost=dict(unit=frozen["unit"],cheap=sum(cheap),full=full,p95=cheap[math.ceil(.95*len(cheap))-1],
            saving=1-sum(cheap)/full if full and all(c["matched"] for c in cost) else None,per_article=per(len(cost)),
            per_claim=per(sum(len(r["claims"]) for r in labels["articles"].values())),per_supported=per(reuse.get("numerator")),
            usable_pairs=usable,per_usable=per(usable),
            **{k:sum(c[k] for c in cost) for k in ("calibration_minutes","audit_minutes")}))
