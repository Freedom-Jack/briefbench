"""The one user entry for `/brief --bench`: zero-call cards and results, and keep or undo in the private Brief."""
import argparse
from contextlib import redirect_stdout
from datetime import date
import hashlib
from importlib import resources
import io
import json
import os
from pathlib import Path
import runpy
import sys

from briefbench import cli, experiment, log, maintenance, score, treatments
from briefbench.errors import BriefbenchError, require

ROOT = Path(__file__).resolve().parents[1]
TEXT = json.loads(resources.files("briefbench").joinpath("bench_text.json").read_bytes())["entry"]
RULE = "Only when this condition holds ("
ASK = ("Approval", "Nothing runs until the user says yes to this exact scope, settings and usage.")

def quiet(call, *args):
    """Run an existing zero-call command and return the JSON it prints."""
    out = io.StringIO()
    with redirect_stdout(out):
        call(*args)
    return json.loads(out.getvalue())

def card(kind, subject, lines, **data):
    return dict(card=kind, subject=subject, lines=[[k, v] for k, v in lines if v], **data)

def verdict(key, why):
    return TEXT["verdicts"][key] + (f" ({why})" if key == "open" else "")

def tally(counts, show):
    return ", ".join(k.replace("_", " ") + " " + (f"{v[0]} of {v[1]}" if isinstance(v, list) else show(v)) for k, v in counts.items())

def public(subject, screen, labels):
    ns = argparse.Namespace(subject=subject, history=True, skill=None, prompt_file=None, against=None, measure=None, coverage=None)
    r, show = screen["lookup"](ns, ROOT, labels), screen["display"]
    if "finding" not in r:
        rows = [(e["id"], e["advice"] + " · " + verdict(TEXT["outcomes"].get(e["outcome"], "open"), e["outcome"])) for e in r.get("matches", [])]
        rows += [(k, "not tested yet · its source: " + p["url"]) for k, p in r.get("planning_sources", {}).items()]
        rows += [(x["id"], "related record") for x in r.get("related", []) if x["id"] not in {e["id"] for e in r.get("matches", [])}]
        return card("search", subject, rows + [("Next", "briefbench test ID shows one result card" if rows else "no matching record")])
    c, usage, key, ident = r["comparison"], r["historical_usage"], TEXT["outcomes"].get(r["outcome"], "open"), r["target"].split()[0]
    level = TEXT["stages"].get(r["stage"], r["stage"])
    lost = [f"{show(c[k])} {k}" for k in ("failed", "excluded") if k in c] or [f"{show(u['excluded'])} excluded" for u in [usage] if u and "excluded" in u]
    return card("result", ident, [
        ("Result", r["target"]), ("Verdict", verdict(key, r["outcome"])), ("Counts", tally(c["counts"], show) or "not measured"),
        ("Failed and excluded", " · ".join(lost) or "not recorded in the public summary"),
        ("Usage", f"{show(usage and usage['tokens'])} tokens · {usage['scope'] if usage else 'scope unknown'}"),
        ("Where", f"{show(c['host'])} · {show(c['model'])} · {show(c['effort'])} · snapshot {r['as_of']}"),
        ("Evidence", level), ("Applies when", r["condition"]), ("Limits", r["decision"]),
        ("Public Brief", "adopted" if r["adopted"] else "not adopted"),
        ("Next", f"keep it in my Brief · don't keep it · test further: briefbench bench preview {ident} (zero calls)")],
        verdict=key, evidence=level)

def local(name):
    exp, path = experiment.load(name, os.environ), log.data_dir(os.environ)/"log.jsonl"
    s = score.summary(exp, log.read_entries(path) if path.exists() else [])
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
        ("Next", f"keep it in my Brief · don't keep it · test further: briefbench score {name}")],
        verdict=key, evidence=level)

def material(args, screen, labels, skill=None, prompt=None):
    ns = argparse.Namespace(subject=None, history=False, skill=skill, prompt_file=prompt, against=args.against, measure=args.measure, coverage=None)
    r = screen["lookup"](ns, ROOT, labels)
    target, spec = r["target"], f"skill:{skill}" if skill else f"snippet:{prompt}"
    missing = [] if r["measure"] else ["success check"]
    similar = [] if skill else [h["id"] for h in maintenance.search(screen["read_input"](prompt, binary=True).decode(errors="replace"), 4, root=ROOT)]
    return card("test", str(skill or prompt), [
        ("Detected", target["kind"] + ("" if skill else ", tested as text added to the plain prompt")),
        ("Change", f"{target.get('version') or 'unversioned'} · SHA-256 {target['sha256'][:12]}"),
        ("Similar records", similar and ", ".join(similar) + " · if one is the same advice, briefbench test ID shows its result first"),
        ("Comparator", r["control"] or "original request"), ("Tasks", "your own repository tasks, each with a goal and a check"),
        ("Check", r["measure"] or "needed"),
        ("Usage", "25 to 50 trials under the default rule; each adds one agent run and short rewriter calls on your plan"),
        ("Missing", missing and ", ".join(missing) + " · ask for them in one question"),
        ("Next", f"briefbench init NAME --a original --b {spec} · it shows every command and asks before freezing"), ASK], missing=missing)

def article(subject, url, screen, labels):
    info = quiet(screen["main"], ["article", subject, "--json", *(["--source-url", url] if url else [])], ROOT, labels)
    rows = [(k, "already tested · briefbench test " + k) for k in info.get("registered", {})]
    rows += [(f"Candidate {c['pick']}", f"{c['kind']} · {c['disposition']}") for c in info.get("candidates", [])]
    step = info["next"] if url else "save the article text to a private file outside the repository, then: briefbench test FILE --source-url " + subject
    return card("test", url or subject, [("Detected", "article"), *rows, ("Next", step), ASK])

def kept(home):
    return log.json_object((home/"brief-kept.json").read_bytes()) if (home/"brief-kept.json").is_file() else None

def experiments(home):
    return sorted(p.stem for p in (home/"experiments").glob("*.json")) if (home/"experiments").is_dir() else []

def status(screen):
    home = log.data_dir(os.environ)
    try:
        d = quiet(screen["daily"], ROOT, True)
        brief = f"{d['source']} · {d['version'] or 'unknown version'} · SHA-256 {d['sha256'][:12]} · " + (
            "same as this checkout" if d["matches_checkout"] else "differs from this checkout")
        copies = ", ".join(d["installations"]) or "none in the personal skill folders"
    except BriefbenchError as e:
        brief, copies = f"cannot read it safely: {e}", "unknown"
    rules = [(f"Kept {r['id']}", f"{TEXT['verdicts'][r['verdict']]} · {r['evidence']} · kept {r['kept']}")
             for r in (kept(home) or {}).get("rules", [])]
    names = experiments(home)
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
    record, current = kept(home), treatments.daily_base(ROOT, os.environ)
    require(not record or treatments.files_sha256(current) == record["candidate"],
            "Your private Brief changed outside keep and undo. Inspect it before changing kept rules.")
    base, rules = ({k: v.encode() for k, v in record["base"].items()}, record["rules"]) if record else (current, [])
    base = treatments.manual_files(ROOT/"skills/brief") if args.rebase else base
    require(base, "This Brief is not a supported manual package, so kept rules cannot be added to it.")
    if args.keep:
        require(args.rule, "--keep needs --rule FILE with the rule the user agreed to.")
        text = screen["read_input"](args.rule, binary=True).decode().strip()
        require(text.startswith(RULE) and "\n" not in text and len(text) <= 2048, f"Write the rule as one line starting '{RULE}'.")
        require(all(r["id"] != args.keep for r in rules), f"{args.keep} is already kept.")
        level = standing(args.keep, screen, labels)
        rules = rules + [dict(id=args.keep, rule=text, verdict=level[0], evidence=level[1], kept=date.today().isoformat())]
    elif args.undo:
        require(any(r["id"] == args.undo for r in rules), f"{args.undo} is not kept.")
        rules = [r for r in rules if r["id"] != args.undo]
    else:
        require(record, "There are no kept rules to reapply.")
    files = base
    for r in rules:
        files = screen["increment"](files, r["rule"], r["id"], "kept")
        require(files, f"Cannot add {r['id']}: a duplicate, a layout mismatch or the 150-line limit.")
    treatments.keep_daily(os.environ, files, [r["id"] for r in rules])
    key = treatments.files_sha256(files)
    experiment.write_private(home/"brief-kept.json", dict(format=1, base={k: v.decode() for k, v in base.items()}, rules=rules, candidate=key))
    print(f"Private Brief · {len(rules)} kept · SHA-256 {key[:12]} · {home/'brief'}")
    print("One Brief · with the user's yes, point the host's personal Brief at that folder and remove any plugin copy.")
    return 0

def page(path, screen):
    require(not os.path.lexists(path), "Choose a new file. The page never replaces one.")
    def result(name):
        try:
            return local(name)
        except BriefbenchError as e:
            return card("result", name, [("Result", name), ("Verdict", f"cannot read it: {e}")])
    data = dict(status=status(screen), results=[result(n) for n in experiments(log.data_dir(os.environ))])
    html = (ROOT/"scripts/history_page.html").read_text(encoding="utf-8")
    with log.file_in(path, "w") as out:
        out.write(html.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
    print(f"Wrote {path} · read-only · it holds your private records, so keep it private.")
    return 0

def describe(args, screen, labels):
    subject = args.subject
    if subject == "-":
        raw = sys.stdin.read().encode()
        require(raw.strip() and len(raw) <= 1048576, "Paste nonempty text up to 1 MiB.")
        path = log.prepare(os.environ).parent/"inputs"/f"{hashlib.sha256(raw).hexdigest()[:16]}.md"
        path.parent.mkdir(mode=0o700, exist_ok=True)
        require(log.keep(path, raw, True), "Cannot save the pasted text privately.")
        subject = str(path)
    if args.source_url or subject.startswith(("http://", "https://")):
        return article(subject, args.source_url, screen, labels)
    if Path(subject).is_dir() or Path(subject).is_file():
        return material(args, screen, labels, **{"skill" if Path(subject).is_dir() else "prompt": Path(subject)})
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
    if changing:
        return change(args, screen, labels)
    if args.page:
        return page(args.page, screen)
    c = status(screen) if args.subject is None else describe(args, screen, labels)
    print(json.dumps(c, ensure_ascii=False) if args.json else "\n".join(f"{k} · {v}" for k, v in c["lines"]))
    return 0
