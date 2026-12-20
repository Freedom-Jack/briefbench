"""The one user entry for `/brief --bench`: zero-call cards and results, and keep or undo in the private Brief."""
import argparse, hashlib, json, os, runpy, shlex, sys
from datetime import date
from importlib import resources
from pathlib import Path

from briefbench import cli, experiment, log, maintenance, quality, score, treatments
from briefbench.paired_session import digest
from briefbench.errors import BriefbenchError, require

ROOT = Path(__file__).resolve().parents[1]
COPY = json.loads(resources.files("briefbench").joinpath("bench_text.json").read_bytes())
TEXT = COPY["entry"]
RULE = "Only when this condition holds ("
ASK = ("Approval", "Nothing runs until the user says yes to this exact scope, settings and usage.")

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
        outcome = ("review" if scope=="sources-1" else "helped" if group["signal"] else
                   "worse" if counts.get("loss") and not counts.get("win") else "same")
        notes = source_notes(screen, inbox.base["name"], r) if outcome=="review" else None
        before,after = r["historical_shared"],r["own"]
        found[key] = card("result",key,[
            ("Result",key+" · "+instruction),("Source",url),("Verdict",verdict(outcome,"")),
            ("Review flags",notes), ("Counts"," · ".join(f"{k} {counts.get(k,0)}" for k in ("win","loss","both passed","both missed"))),
            ("Cases",screen["display"](group["cases"])),("Check",bank["profiles"][scope]["check"]),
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
            if tip:=q["practice"]:
                lines.append(["Practical advice"," · ".join(tip["text"])])
            if cost:=q["historical_usage"]:
                fees = f"{cost['tokens']:,} worker tokens" + (f" + {cost['review_tokens']:,} review" if "review_tokens" in cost else "")
                lines.append(["Group usage",f"{q['usage_group']} · {fees} · {cost['failed']} failed · count once"])
                if cost.get("detail"):
                    lines.append(["Shared cost"," · ".join(cost["detail"])])
            lines.extend([["Quality",q["next"]],["Daily Brief","Increment unmeasured · not adopted"],["Source",update["source"]]])
            item["lines"][:0] = lines
        item["lines"].extend([["Local · "+k,v] for k,v in row["notes"].items()])
        item["lines"].extend(linked_review(screen,row["review"]) if "review" in row else [])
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
        step = "briefbench test ID shows one result card" if rows else "no matching record"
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
    s = score.summary(exp, entries if entries is not None else log.read_entries(path) if path.exists() else [])
    ties, stage = s["ties_by_kind"], exp.get("stage", "development")
    room = s["trials"] and (ties.get("both_passed") or 0) + (ties.get("both_acceptable") or 0) == s["trials"]
    key, level = "no-room" if room else TEXT["states"].get(s["verdict"]["state"], "open"), TEXT["stages"].get(stage, stage)
    cost = ", ".join(f"{k} {v:+.0f}%" for k, v in (s["extra_cost_median_percent"] or {}).items() if v is not None)
    return card("result", name, [
        ("Result", f"{name} · {s['b']} against {s['a']}"), ("Verdict", verdict(key, s["verdict"]["state"])),
        ("Counts", f"{s['b']} won {s['wins_b']} · {s['a']} won {s['wins_a']} · ties {s['ties']}" + "".join(
            f" · {label} {ties[k]}" for k, label in score.TIE_KINDS.items() if ties.get(k))),
        ("Failed and excluded", f"{s['failed']['trials']} failed, {s['failed']['rerun']} rerun · {s['excluded']} excluded"),
        ("Extra cost", cost and f"median {cost} against your {s['cap_percent']:g}% cap"),
        ("Where", " · ".join(str(s["worker"].get(k) or "unknown") for k in ("agent", "model", "version")) + f" · from {exp.get('created', '')[:10]}"),
        ("Evidence", level), ("Limits", "; ".join(s["verdict"]["blocked_by"]) or key == "same" and "No large effect was found, which is not proof that there is none."),
        ("Next", f"Inspect the frozen decision with briefbench score {name}")],
        verdict=key, evidence=level)

def material(args, screen, labels, skill=None, prompt=None):
    ns = argparse.Namespace(subject=None, history=False, skill=skill, prompt_file=prompt, against=args.against, measure=args.measure, coverage=None)
    r = screen["lookup"](ns, ROOT, labels, screen.get("ledger"))
    target, spec = r["target"], f"skill:{skill}" if skill else f"snippet:{prompt}"
    missing = [] if r["measure"] else ["success check"]
    step = ("Freeze the requested comparator first." if args.against and args.against not in ("original","original request")
            else f"briefbench init NAME --a original --b {shlex.quote(spec)} · review settings before freezing")
    similar = [] if skill else [h["id"] for h in maintenance.search(screen["read_input"](prompt, binary=True).decode(errors="replace"), 4, root=ROOT)]
    return card("test", str(skill or prompt), [
        ("Detected", target["kind"] + ("" if skill else ", tested as text added to the plain prompt")),
        ("Change", f"{target.get('version') or 'unversioned'} · SHA-256 {target['sha256'][:12]}"),
        ("Similar records", similar and ", ".join(similar) + " · if one is the same advice, briefbench test ID shows its result first"),
        ("Comparator", r["control"] or "original request"), ("Tasks", "your own repository tasks, each with a goal and a check"),
        ("Check", r["measure"] or "needed"),
        ("Usage", f"Default checkpoints at {experiment.RULE['first']} and {experiment.RULE['second']} decisive pairs. Ties, failures and rewrites can add calls."),
        ("Missing", missing and ", ".join(missing) + " · ask for them in one question"),
        ("Next", step), ASK], missing=missing)

def record_hint(screen,key):
    return ("private record" if key in screen["private"] else "public record")+" · briefbench test "+key

def article(subject, url, screen):
    args = [subject, *(["--source-url", url] if url else [])]
    info = screen["screen"](argparse.ArgumentParser(allow_abbrev=False), args, ROOT, from_article=True, inspect=True)
    rows = [(k, "public record · briefbench test " + k) for k in info.get("registered", {})]
    same = [k for k,v in screen["history_index"].items() if v.get("source")==info["origin"]]
    rows += [(k,record_hint(screen,k)) for k in dict.fromkeys([*(info.get("coverage") or ()),*same]) if k not in info["registered"]]
    rows += [("Related receipt",r["sha256"]+" · check wording and scope") for r in info.get("returned",[]) if not r["simulated"]]
    rows += [(f"Candidate {c['pick']}", c.get("quality") or f"{c['kind']} · {c['disposition']}") for c in info.get("candidates", [])]
    step = info["next"] if url else "Check matching IDs first. For a new passage use a private file outside Git · briefbench test FILE --source-url " + shlex.quote(subject)
    return card("test", url or subject, [("Detected", "article"), *rows, ("Next", step), ASK])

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
        files = compose(screen, {k:v.encode() for k,v in r["base"].items()}, r["rules"])
        require(r["format"]==1 and treatments.files_sha256(files)==r["candidate"], "Kept rules changed. Inspect your private record.")
        return r
    except (TypeError, KeyError, AttributeError):
        raise BriefbenchError("Invalid private rule record. Preserve the original.") from None

def experiments(home):
    return sorted(p.stem for p in (home/"experiments").glob("*.json")) if (home/"experiments").is_dir() else []

def status(screen, saved=None):
    home = log.data_dir(os.environ)
    try:
        d = screen["daily"](ROOT, None)
        brief = f"{d['source']} · {d['version'] or 'unknown version'} · SHA-256 {d['sha256'][:12]} · " + (
            "same as this checkout" if d["matches_checkout"] else "differs from this checkout")
        copies = ", ".join(d["installations"]) or "none in the personal skill folders"
    except BriefbenchError as e:
        brief, copies = f"cannot read it safely: {e}", "unknown"
    rules = []
    for r in (kept(screen, home) or {}).get("rules", []):
        rules.append((f"Kept {r['id']}", f"Personal wording untested · kept {r['kept']}"))
        rules.append((f"Source {r['id']}", f"{TEXT['verdicts'][r['verdict']]} · {r['evidence']}"))
    names = [k for k,c in (saved or returns(screen)).items() if k in screen["private"] or c["card"] in ("control","review") or
             c["card"]=="result" and k not in screen["published"]] + experiments(home)
    return card("status", None, [("Your Brief", brief), ("Personal copies", copies), *rules, ("Kept rules", not rules and "none"),
                                 ("Local results", names and ", ".join(names) + " · briefbench test NAME" or "none yet"),
                                 ("Public results", "briefbench test ID or search words"),
                                 ("One Brief", "If the brief plugin is also installed, the host lists two Briefs. Keep one.")])

def standing(ident, screen, labels):
    """The verdict and evidence at keep time come from the record, never from the caller."""
    try:
        c = local(ident) if ident in experiments(log.data_dir(os.environ)) else public(ident, screen, labels)
    except BriefbenchError:
        c = {}
    return (c["verdict"], c["evidence"]) if c.get("card") == "result" else ("open", TEXT["stages"]["habit"])

def change(args, screen, labels):
    require(args.yes, "Keep, undo and rebase change your private Brief. Ask the user first, then add --yes.")
    home = log.prepare(os.environ).parent
    record, current = kept(screen, home), treatments.daily_base(ROOT, os.environ)
    require(not record or treatments.files_sha256(current) == record["candidate"],
            "Your private Brief changed outside keep and undo. Inspect it before changing kept rules.")
    base, rules = ({k: v.encode() for k, v in record["base"].items()}, record["rules"]) if record else (current, [])
    base = treatments.manual_files(ROOT/"skills/brief") if args.rebase else base
    require(base, "This Brief is not a supported manual package, so kept rules cannot be added to it.")
    if args.keep:
        require(args.rule, "--keep needs --rule FILE with the rule the user agreed to.")
        text = screen["read_input"](args.rule, binary=True).decode(errors="replace").strip()
        require("�" not in text and len(text.splitlines())==1 and "\0" not in text, "Use one UTF-8 line for a kept rule.")
        condition, _, instruction = text.removeprefix(RULE).partition("), apply this advice. ")
        require(text.startswith(RULE) and condition.strip() and instruction.strip() and len(text)<=2048,
                f"Write one conditional rule as '{RULE}condition), apply this advice. Instruction'.")
        require(all(r["id"] != args.keep for r in rules), f"{args.keep} is already kept.")
        level = standing(args.keep, screen, labels)
        rules = rules + [dict(id=args.keep, rule=text, verdict=level[0], evidence=level[1], kept=date.today().isoformat())]
    elif args.undo:
        require(any(r["id"] == args.undo for r in rules), f"{args.undo} is not kept.")
        rules = [r for r in rules if r["id"] != args.undo]
    else:
        require(record, "There are no kept rules to reapply.")
    files = compose(screen, base, rules)
    key = treatments.files_sha256(files)
    treatments.keep_daily(ROOT, os.environ, current, files, dict(format=1, base={k: v.decode() for k, v in base.items()}, rules=rules, candidate=key))
    print(f"Private Brief · {len(rules)} kept · SHA-256 {key[:12]} · {home/'brief'}")
    if args.keep:
        print(f"Personal wording untested · source {args.keep} · {TEXT['verdicts'][level[0]]} · {level[1]} · no adoption")
    print("One Brief · with the user's yes, point the host's personal Brief at that folder and remove any plugin copy.")
    return 0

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
    if subject == "-":
        raw = sys.stdin.read(1048577).encode()
        require(raw.strip() and len(raw) <= 1048576, "Paste nonempty text up to 1 MiB.")
        path = log.prepare(os.environ).parent/"inputs"/f"{hashlib.sha256(raw).hexdigest()[:16]}.md"
        require(not log.linked(path.parent) and not log.linked(path), "Keep private inputs free of links.")
        path.parent.mkdir(mode=0o700, exist_ok=True)
        path.parent.chmod(0o700)
        require(log.keep(path, raw, True), "Cannot save the pasted text privately.")
        subject = str(path)
    if args.source_url or subject.startswith(("http://", "https://")):
        return article(subject, args.source_url, screen)
    if Path(subject).is_dir() or Path(subject).is_file():
        return material(args, screen, labels, **{"skill" if Path(subject).is_dir() else "prompt": Path(subject)})
    keys = list(dict.fromkeys(subject.upper().replace(",", " ").replace("，", " ").split()))
    if keys and all(k in screen["history_index"] for k in keys):
        if len(keys)==1:
            return returns(screen,keys[0])[keys[0]]
        return card("search", subject, [(k,record_hint(screen,k)) for k in keys]+[("Next","briefbench test ID")])
    return local(subject) if subject in experiments(log.data_dir(os.environ)) else public(subject, screen, labels)

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="briefbench test", allow_abbrev=False, description=__doc__)
    cli.arguments(parser, "test")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    if args.guide:
        print("\n".join(TEXT["guide"]))
        return 0
    changing = [x for x in (args.keep, args.undo, args.rebase) if x]
    require(len(changing) <= 1 and not (changing and (args.subject or args.page)), "Use one of --keep, --undo or --rebase alone.")
    require(changing or not (args.rule or args.yes), "--rule and --yes go with --keep, --undo or --rebase.")
    screen = runpy.run_path(str(ROOT/"scripts/screen.py"))
    labels = runpy.run_path(str(ROOT/"scripts/bench.py"))["public_labels"]
    path = log.data_dir(os.environ)/"history-index.json"
    if changing:
        return change(args, screen, labels)
    index = screen["read_input"](path) if os.path.lexists(path) else {}
    require(isinstance(index,dict) and all(key and key==key.upper() and isinstance(row,dict) and isinstance(row.get("notes"),dict)
            and all(isinstance(v,str) for v in row["notes"].values()) for key,row in index.items()), "Invalid private history index.")
    data = screen["read"](ROOT/"bench/public-evidence.json")
    catalog = {k:dict(source=v["source"],notes={}) for k,v in data["updates"]["entries"].items()}
    screen.update(history_index=catalog|index, private=index.keys(), updates=data["updates"]["entries"], labels=labels,
                  ledger=data,quality=screen["read"](ROOT/"bench/intake-rules.json")["quality"],
                  published={e["id"] for a in data["articles"] for e in a["entries"]})
    if args.page:
        return page(args.page, screen)
    c = status(screen) if args.subject is None else describe(args, screen, labels)
    print(json.dumps(c, ensure_ascii=False) if args.json else "\n".join(f"{k} · {v}" for k, v in c["lines"]))
    return 0
