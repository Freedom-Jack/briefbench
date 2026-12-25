"""Local claim relationships and use-triggered maintenance. No model calls or skill edits."""
from __future__ import annotations

import hashlib, json, re
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import intake
from .errors import ConfigError, invalid_if, require
from .log import append, data_dir, exclusive, linked, prepare
from .presets import secret_values
from .redact import scrub

ROOT = Path(__file__).resolve().parents[2]
INTERVALS = {"sources": 30, "instructions": 90}
RELATIONS = {"equivalent", "narrower", "component", "related", "conflicts", "supersedes"}
CHECKLIST = json.loads(Path(__file__).with_name("bench_text.json").read_bytes())["maintenance"]

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

def card_sections(text):
    """A horizontal rule inside a URL is part of the field value."""
    header, body = text.removeprefix("---\n").split("\n---\n", 1)
    fields = dict(line.split(": ", 1) for line in header.splitlines() if ": " in line)
    return fields, body

def inventory(root):
    cards = {}
    for path in sorted((root / "claims").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        if text.startswith("---\n"):
            fields, body = card_sections(text)
            claim = body.split("## Claim\n", 1)[-1].split("\n## ", 1)[0].strip()
            cards[path.stem] = fields | {"claim": claim}
    backlog = (root / "BACKLOG.md").read_text(encoding="utf-8")
    entries = dict(re.findall(r'\*\*([A-Z]\d+):\*\* (.+)', backlog))
    return cards, entries

def incumbent(root, manifest):
    """An empty registry starts from original. Never guess after a suspension or conflicting adoption."""
    rows = registry(root)[0]["instructions"]
    if manifest.get("lineage") == digest(rows):
        if not rows:
            return {}
        latest = max(rows, key=lambda row: row["adopted"])
        if (latest["state"] == "active" and latest["treatment_sha256"] == manifest["skills"]["B1-copy"]
                and sum(row["adopted"] == latest["adopted"] for row in rows) == 1):
            return latest

def registry(root):
    """Validate references without promoting related advice to equivalence or efficacy."""
    try:
        data = json.loads((root / "claims/lifecycle.json").read_bytes())
        cards, entries = inventory(root)
        invalid_if(data["format"] != 1, "unsupported format")
        invalid_if(not all(isinstance(data[k], list) for k in ("relations", "instructions")), "relations and instructions must be lists")
        historical = data.get("historical", {})
        for identity, row in historical.items():
            invalid_if(identity in cards or identity in entries or not all(row.get(k) for k in ("text", "path")), "invalid historical entry")
        known = cards.keys() | entries.keys() | historical.keys()
        aliases = {}
        for row in data["relations"]:
            a, b, kind = row["from"], row["to"], row["relation"]
            invalid_if(a not in known or b not in known or a == b or kind not in RELATIONS or not row["reason"].strip(),
                       "invalid relationship or target")
            if kind == "equivalent":
                invalid_if(a in aliases, "more than one canonical target")
                aliases[a] = b
        for start in aliases:
            seen, node = set(), start
            while node in aliases:
                invalid_if(node in seen, "canonical relationship cycle")
                seen.add(node)
                node = aliases[node]
        for claim, reason in data.get("revisit", {}).items():
            invalid_if(claim not in cards or not isinstance(reason, str) or not reason.strip(), "invalid revisit reason")
        identities = set()
        for row in data["instructions"]:
            invalid_if(not row["id"] or row["id"] in identities or row["claim"] not in cards, "duplicate instruction or missing claim")
            identities.add(row["id"])
            invalid_if(row["state"] not in {"active", "suspended", "retired"} or (row["state"] == "active"
                    and cards[row["claim"]]["skill_fit"] == "no"), "invalid instruction state or skill fit")
            for key in ("condition", "version", "treatment_sha256", "decision", "rollback", "adopted", "source_reviewed", "reviews"):
                invalid_if(not row.get(key), f"instruction lacks {key}")
            invalid_if(not re.fullmatch(r"[a-f0-9]{64}", row["treatment_sha256"]), "invalid treatment hash")
            datetime.fromisoformat(row["adopted"])
            datetime.fromisoformat(row["source_reviewed"])
            for review in row["reviews"]:
                for key in ("environment", "evidence", "last_evaluated", "last_reviewed", "status", "next_action"):
                    invalid_if(not review.get(key), f"scoped review lacks {key}")
                for key in ("last_evaluated", "last_reviewed"):
                    datetime.fromisoformat(review[key])
                invalid_if(review["status"] not in {"supported", "needs-revalidation", "inconclusive", "harm"}, "invalid evidence status")
            for ref in (row["decision"], *(r["evidence"] for r in row["reviews"])):
                path = (root / ref.split("#")[0]).resolve()
                invalid_if(not path.is_relative_to(root.resolve()) or not path.is_file(), "decision or evidence reference is missing or outside the repository")
        return data, cards, entries
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise ConfigError(f"Claim lifecycle records need repair: {e}") from None

def snapshot(root):
    data, cards, entries = registry(root)
    sources = {k: {f: c.get(f) for f in ("source", "url", "retrieved", "claim", "skill_fit")} for k, c in cards.items()}
    patterns = ("skills/brief/**/*", "src/briefbench/*.py", "src/briefbench/*.md", "src/briefbench/*.json", "bench/*.json", "bench/brief-growth.md",
                "scripts/*.py", "scripts/materials/*.py", "scripts/materials/*.json")
    watched = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
               for pattern in patterns for p in root.glob(pattern) if p.is_file() and "__pycache__" not in p.parts}
    for row in data["instructions"]:
        for ref in (row["decision"], *(r["evidence"] for r in row["reviews"])):
            path = ref.split("#")[0]
            watched[path] = hashlib.sha256((root / path).read_bytes()).hexdigest()
    return {"sources": digest([sources, entries, data["relations"], data.get("historical", {})]),
            "instructions": digest([watched, data["instructions"]]),
            "active": [r["id"] for r in data["instructions"] if r["state"] == "active"]}

@contextmanager
def journal(environ):
    folder = prepare(environ).parent / "maintenance"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    ConfigError.reject_if(linked(folder) or linked(folder.parent), "The maintenance folder must not be a symbolic link.")
    folder.chmod(0o700)
    with exclusive(folder / "lock"):
        path = folder / "events.jsonl"
        ConfigError.reject_if(linked(path), "The maintenance journal must not be a symbolic link.")
        if path.exists():
            path.chmod(0o600)
        try:
            events = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
            opened = set()
            for e in events:
                invalid_if(e["format"] != 1 or e["cycle"] not in INTERVALS or e["event"] not in {"opened", "completed", "flagged"})
                invalid_if(datetime.fromisoformat(e["at"]).tzinfo is None)
                for key in (("fingerprint",) if e["event"]=="flagged" else ("fingerprint","token")):
                    invalid_if(not re.fullmatch(r"[a-f0-9]{64}", e[key]))
                identity = (e["cycle"], e["token"])
                if e["event"] == "opened":
                    opened.add(identity)
                else:
                    invalid_if(not isinstance(e.get("note"),str) or not e["note"].strip())
                    invalid_if(e["event"]=="completed" and identity not in opened)
        except (ValueError, KeyError, TypeError, AttributeError):
            raise ConfigError("The maintenance journal is damaged; preserve it and repair before running.") from None
        yield path, events

def due(snap, events, now):
    found = []
    for cycle, days in INTERVALS.items():
        if cycle == "instructions" and not snap["active"]:
            continue
        latest = {e["event"]:(i,e) for i,e in enumerate(events) if e["cycle"]==cycle}
        last_index, last = latest.get("completed",(-1,None))
        flag_index, flag = latest.get("flagged",(-1,None))
        reason = ("first review" if last is None else
                  "recorded change" if flag_index > last_index else
                  "inputs changed" if last["fingerprint"] != snap[cycle] else
                  "clock moved backwards" if now < datetime.fromisoformat(last["at"]) else
                  f"{days}-day interval reached" if now >= datetime.fromisoformat(last["at"]) + timedelta(days=days)
                  else None)
        if reason:
            token = digest([cycle, snap[cycle], last_index, last, flag_index, flag])
            found.append({"cycle": cycle, "reason": reason, "token": token, "fingerprint": snap[cycle],
                          "steps": CHECKLIST[cycle]})
    return found

def catalog(environ, incoming=None, *, save=False, root=None, admit=None, runs=None):
    if incoming and save:
        body = json.dumps(incoming,ensure_ascii=False)
        require(scrub(body,secret_values(environ))==body, "Remove credentials before saving advice.")
    try:
        directory = data_dir(environ)/"maintenance"
        if not save and not admit and not directory.exists():
            return intake.collect(root or ROOT,directory,digest,search,incoming,runs=runs)
        with journal(environ) as (path,_):
            return intake.collect(root or ROOT,path.parent,digest,search,incoming,save,admit,runs)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError):
        raise ConfigError("Check the private source revisions and the current bank.") from None

def check(environ, *, complete=None, token=None, note=None, flag=None, now=None):
    """Open an idempotent review ticket; only explicit completion advances its timestamp."""
    root, now = ROOT, now or datetime.now(timezone.utc)
    ConfigError.reject_if(flag is not None and not flag.strip(), "A maintenance flag needs a nonempty reason.")
    if not (root / "claims/lifecycle.json").exists():
        ConfigError.reject_if(complete or flag or (root/"claims").is_dir(), "Maintenance needs a source checkout containing claims/lifecycle.json.")
        return []                    # installed runner without the maintainer's public registry
    try:
        snap = snapshot(root)
        with journal(environ) as (path, events):
            if queue := intake.collect(root,path.parent,digest,search):
                snap["sources"] = digest([snap["sources"],queue])
            def save(event):
                row = json.loads(scrub(json.dumps({"format": 1, "at": now.isoformat(), **event}), secret_values(environ)))
                append(path, row, ())
                events.append(row)
            if flag:
                for cycle in INTERVALS:
                    save({"event": "flagged", "cycle": cycle, "token": "", "fingerprint": snap[cycle], "note": flag})
            pending = due(snap, events, now)
            if complete:
                item = next((p for p in pending if p["cycle"] == complete and p["token"] == token), None)
                if not item or not any(e["event"] == "opened" and e["token"] == token for e in events):
                    raise ConfigError("Review changed or is not open. Run maintenance again and review its current token.")
                ConfigError.reject_if(not note or not note.strip(), "A completed review needs a note with decisions, blockers and next actions.")
                save({**item, "event": "completed", "note": note.strip()})
                pending = due(snap, events, now)
            for item in pending:
                if queue and item["cycle"]=="sources":
                    item["steps"] = [*item["steps"], f"Review {len(queue['claims'])} local claims and {len(queue['gaps'])} shared gaps with maintenance --intake."]
                if not any(e["event"] == "opened" and e["token"] == item["token"] for e in events):
                    save({**item, "event": "opened"})
            return pending
    except (TypeError,ValueError,KeyError,AttributeError,RecursionError):
        raise ConfigError("Check the private source revisions and the current bank.") from None
    except OSError as e:
        raise ConfigError(f"Cannot access maintenance records: {e.strerror}") from None

def notice(pending):
    return "\n".join(f"Maintenance due: {p['cycle']} ({p['reason']}). Review token: {p['token']}\n"
                     + "\n".join(f"  - {step}" for step in p["steps"]) for p in pending)

def require_review(environ):
    pending = check(environ)
    if pending:
        raise ConfigError(notice(pending) + "\nRun `briefbench maintenance` and follow docs/maintenance.md. "
                          "Record the review before model execution; --yes does not complete it.")

def search_index(root):
    """Read one consistent registry for all the suggestions in a batch."""
    data, cards, entries = registry(root or ROOT)
    common = set("the and from they this that but which with was are for when before what who dont don without things will were your about you have how should would some then only".split())
    words = lambda text: set(re.findall(r"[a-z0-9]{3,}", text.lower())) - common
    texts = {key: (c["title"] + ": " + c["claim"] + "\nSource: " + c.get("source", "")
                   + " " + c.get("url", ""), f"claims/{key}.md") for key, c in cards.items()}
    texts.update({key: (text, "BACKLOG.md") for key, text in entries.items()})
    texts.update({key: (row["text"], row["path"]) for key, row in data.get("historical", {}).items()})
    records = {key:(text,path,words(text)) for key,(text,path) in texts.items()}
    return data,records,words,Counter(term for _,_,tokens in records.values() for term in tokens)

def search(query, limit=8, *, root=None, index=None):
    """Lexical suggestions over public records never merge or transfer evidence."""
    data,records,words,frequency = index or search_index(root)
    wanted,rows = words(query),[]
    for key, (text, path, tokens) in records.items():
        if overlap := wanted & tokens:
            weight = sum(1 / frequency[word] for word in sorted(overlap))
            rows.append({"id": key, "text": text, "path": path, "score": weight,
                         "relations": [r for r in data["relations"] if key in (r["from"], r["to"])]})
    return sorted(rows, key=lambda r: (-r["score"], r["id"]))[:limit]

def action_leads(index,candidate):
    """Look up short names and nearby claims separately from long prose. No evidence transfer."""
    data,records,words,frequency = index
    c = candidate
    action = " ".join([c["instruction"],c["quote"],c.get("effect",""),c["kind"]])
    aspect = " ".join((c["condition"],c["evaluation"].get("outcome",""),c["evaluation"].get("population","")))
    hits = search(c["instruction"],8,index=index)+search(aspect,4,index=index)
    if choice:=c.get("filter"):
        # Search by the potential failure as well as the author's wording.
        # Keep candidates as leads. A near match settles no question.
        question = choice.get("check",{}).get("seek")
        if question:
            hits = hits[:3]+search(question,4,index=index)+hits[3:]
        for part in choice.get("parts",[]):
            hits.extend(search(part,2,index=index))
    if c["instruction"]!=c["quote"]:
        hits.extend(search(c["quote"],4,index=index))
    def names(text):
        return set(re.findall(r"(?<![\w:/])/[a-z][\w-]*",text.casefold()))
    def terms(text):
        return {re.sub(r"(?<=\w\w\w)(?:s|ing|ed)$","",t) for t in words(text)}
    commands,wanted = names(action),terms(action)
    ranked = []
    for key,(body,_,_) in records.items():
        identifiers = names(body)
        literal = len(commands & identifiers)
        bare = len({s[1:] for s in identifiers} & wanted)
        common = wanted & terms(key)
        if literal or bare or common:
            ranked.append((-literal,-bare,-len(common),sum(frequency[t] for t in common),key))
    direct = [k for *_,k in sorted(ranked)[:4]]
    seeds = list(dict.fromkeys(direct+[h["id"] for h in hits[:4]]))
    adjacent = []
    for r in data["relations"]:
        a,b = r["from"],r["to"]
        for seed,other in ((a,b),(b,a)):
            if seed in seeds and other not in seeds:
                adjacent.append((seeds.index(seed),r["relation"]!="equivalent",other))
    neighbors = list(dict.fromkeys(k for _,_,k in sorted(adjacent)))
    return list(dict.fromkeys(direct+[h["id"] for h in hits[:6]]+
                neighbors[:6]+[h["id"] for h in hits]))


def runnable(claim):
    if not (ROOT / "claims/lifecycle.json").exists():
        return
    data, _, _ = registry(ROOT)
    aliases = {r["from"]: r["to"] for r in data["relations"] if r["relation"] == "equivalent"}
    canonical = claim
    while canonical in aliases:
        canonical = aliases[canonical]
    ConfigError.reject_if(canonical!=claim, f"{claim} is recorded as equivalent to {canonical}; use its canonical record.")
    instructions = [r for r in data["instructions"] if r["claim"] == claim]
    if instructions and all(r["state"] != "active" for r in instructions) and not data.get("revisit", {}).get(claim):
        raise ConfigError(f"{claim} has only suspended or retired instructions. Record a reviewed revisit reason "
                          "in claims/lifecycle.json before selecting another study.")
