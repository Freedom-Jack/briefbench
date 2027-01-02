"""Private preferences and same-conversation preparation for Brief. Standard library only.

The portable ZIP and a BriefBench checkout share one record, package and approval.
The host, not this program, reads the source and decides whether a rule fits.
"""
import argparse
from contextlib import contextmanager
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import tempfile
import unicodedata

SKILL = Path(__file__).resolve().parents[1]
FILES = ("SKILL.md", "agents/openai.yaml", "scripts/personal.py", "LICENSE")
RECORD = "brief-kept.json"
MAX = 1024 * 1024
PAGE_BYTES = 5200
# Bound local MCP reads separately from the shell and the complete draft receipt.
MCP_READ_BYTES = 12 * 1024
RELEASE_1 = "979150205cfd8d55ffd7f49ad38884012f7b21cf3395225db4f56a22d7110296"
EARLIER_CHOICES = {
    "6f52dd5d8f4275a26cb8671ca976cde9b69ed48a76b798e91a81a543c6beec66",  # rc.1
    "1c3dc66979ad613eff5159294364b25fb00c92c11dbe6f4652043fd8fc24a769",  # delivery pilot
    "9874ddc57aab7216006ed98cd926dc7188cc187673a575abbbbba7b004e883cc",  # rc.2
    "5f442c4d2cf869a6ecb54060bebb995c9b53fc4bb9b455436fb7e0903bd72766",  # rc.3
}
VERSION = re.compile(r"^  version: [\"']?([^\"'\n]+)", re.M)
SENSITIVE = re.compile(r"(?i)-----BEGIN .*PRIVATE KEY|\b(?:sk-|github_pat_|gh[pousr]_)[a-z0-9_-]{15,}|"
                       r"\b(?:token|password|api[_-]?key)\s*[:=]\s*\S+")
RETURN = re.compile(r"(?m)^#{1,6} (?:Return the brief|Deliver and stop)[ \t]*\r?$")
KINDS = {"expression":"wording", "method":"method", "available":"available"}
MESSAGE = "Brief's saved choices changed or are incomplete. Preserve the record and review it before editing."
BLANK = {"id":"brief-start-blank","kind":"start",
         "rule":"Start from the user's request unchanged. Skip optional base edits. Keep intent, safety and permissions. Apply only matching chosen techniques."}


class Refused(ValueError):
    pass


def check(ok, message=MESSAGE):
    if not ok:
        raise Refused(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(data):
    return sha(json.dumps(data, sort_keys=True, ensure_ascii=False).encode())


def fingerprint(files):
    return sha(b"".join(name.encode()+b"\0"+raw+b"\0" for name,raw in sorted(files.items())))


def unique(pairs):
    result = dict(pairs)
    check(len(result)==len(pairs), "Repeated JSON field.")
    return result


def decode(raw):
    check(0 < len(raw) <= MAX, "Supply one UTF-8 JSON object up to 1 MiB.")
    value = json.loads(raw.decode(), object_pairs_hook=unique)
    check(isinstance(value,dict))
    return value


def line(value, limit=360):
    check(isinstance(value,str) and 0<len(value.strip())<=limit and len(value.splitlines())==1
          and not any(unicodedata.category(c) in ("Cc","Cf","Cs") for c in value)
          and not SENSITIVE.search(value)
          and not re.search(r"(?i)## (return the brief|deliver and stop)",value),
          "Use short, visible single lines without credentials or section markers.")
    return value.strip()


def support(source, item):
    """Bind separated steps and exceptions to distinct spans, as in a scoped article review."""
    offsets, parts = item.get("at",{}), item.get("parts",[])
    check(isinstance(offsets,dict) and isinstance(parts,list) and len(parts)<=16)
    spans = {}
    for n,quote in enumerate([item["quote"],*parts]):
        key = "part"+str(n) if n else "quote"
        check(isinstance(quote,str) and 0<len(quote.strip())<=2048
              and (key in offsets or 0<=source.find(quote)==source.rfind(quote)),
              "Use an exact, unambiguous passage or supply its starting offset.")
        start = offsets.get(key,source.find(quote))
        check(type(start) is int and start>=0 and source.startswith(quote,start), "Check the passage offset.")
        end = start+len(quote)
        check(all(end<=a or b<=start for a,b in spans.values()), "Choose distinct source passages.")
        spans[key] = [start,end]
    check(offsets.keys()<=spans.keys(), "Unexpected passage offset.")
    return spans


def lesson(source, item):
    # A reader may supply all passages together. Preserve the same proof and ID
    # as quote + parts. Offset names always refer to the normalized passages.
    if isinstance(item,dict) and "quote" not in item and isinstance(item.get("parts"),list) and item["parts"]:
        item = dict(item,quote=item["parts"][0],parts=item["parts"][1:])
    check(isinstance(item,dict) and item.keys()-{"kind","parts","at"}=={"quote","origin","category","when","skip","advice"},
          "Give the exact quote, origin, category, when, skip and advice.")
    quote, origin, category = item["quote"], item["origin"], item["category"]
    spans = support(source,item)
    check(origin in ("taught","shown"), "Only keep a move the source teaches or demonstrates.")
    if category=="runtime":
        kind = item.get("kind")
        check(kind in ("command","setting"), "Name a command or setting for an optional host note.")
        guard = ("Optional "+kind+" note only if verified available and the requested format allows it. "
                 "Keep it outside the prompt. Never execute it or change settings.")
    else:
        check(category in KINDS and "kind" not in item,
              "Keep task requirements, unsupported ideas and extra workflows out of personal rules.")
        kind = KINDS[category]
        guard = {"wording":"Adapt wording only.", "method":"Use as an optional approach inside the authorized task.",
                 "available":"Only use capabilities already available and permitted for this request."}[kind]
    when, skip, advice = (line(item[k]) for k in ("when","skip","advice"))
    check(when.casefold()!=skip.casefold(), "Give a distinct exception.")
    fields = json.dumps(dict(when=when,skip=skip,advice=advice),ensure_ascii=False)
    rule = ("Personal preference. Apply only on a clear match. Skip on exception, conflict or doubt. "
            "Preserve the request and permissions. "+guard+" "+fields)
    line(rule,2048)
    proof = dict(source=sha(source.encode()),passage=sha(quote.encode()),spans=spans,origin=origin,category=category)
    return dict(id="tip-"+digest([proof,rule])[:16], kind=kind, rule=rule, provenance=proof,
                kept=date.today().isoformat(),verdict="open",evidence="not tested: kept as a personal habit")


def compose(base, rules):
    """Reproduce format 1 exactly, including its historical line limit."""
    text = base["SKILL.md"].decode()
    for item in rules:
        rule, ident = line(item["rule"],2048), line(item["id"],96)
        head, end, body = text.partition("\n---")
        positions = list(RETURN.finditer(body))
        version = VERSION.search(head)
        check(end and len(positions)==1 and version and rule not in text and not RETURN.search(rule),
              "Duplicate rule or unfamiliar Brief layout. Check your saved rules first.")
        token = digest([sha(text.encode()), rule, ident])[:16]
        at = positions[0].start()
        head = head[:version.start(1)] + version[1].strip().split("-")[0] + "-kept." + token + head[version.end(1):]
        text = head+end+body[:at]+rule+"\n\n"+body[at:]
    check(len(text.splitlines())<=150, "Brief is full. Remove an old rule or combine overlapping choices.")
    return {**base, "SKILL.md":text.encode()}


def choice_snapshot(base, rules):
    """Virtual data member for approval identity only. Never change the installed skill."""
    if not rules:
        return base
    data = dict(start="blank" if any(r.get("kind")=="start" for r in rules) else "public",
                choices=[[r["id"],r.get("kind","wording"),r["rule"]] for r in rules if r.get("kind")!="start"])
    data["labels"] = {r["id"]:r["label"] for r in rules if "label" in r}
    return {**base,"brief-choices.json":json.dumps(data,ensure_ascii=False,separators=(",",":")).encode()}


def record_bytes(base, rules, key, legacy):
    record = dict(format=1,base={k:v.decode() for k,v in base.items()},rules=rules,candidate=key)
    if not legacy:
        record.update(format=2,storage="preferences",start=start(rules),
                      rules=[r for r in rules if r.get("kind")!="start"])
    data = json.dumps(record,ensure_ascii=False).encode()
    check(len(data)<=MAX, "Brief's preference record would exceed 1 MiB. No choices changed.")
    return data


def regular(path, directory=False):
    info = path.lstat()
    check(not getattr(info,"st_file_attributes",0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
          and (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink==1),
          "Use ordinary, unlinked private folders and files.")


def read(path):
    regular(path)
    with path.open("rb") as stream:
        data = stream.read(MAX+1)
    check(len(data)<=MAX)
    return data


def package(folder):
    regular(folder,True)
    def entries(path):
        if os.path.lexists(path/".DS_Store"):
            regular(path/".DS_Store")
        return {p.name for p in path.iterdir() if p.name!=".DS_Store"}
    names = entries(folder)
    check(names in ({"SKILL.md"},{"SKILL.md","agents"},{"SKILL.md","agents","scripts","LICENSE"}))
    files = {}
    for key in FILES:
        if key.split("/")[0] in names:
            path = folder/key
            if path.parent!=folder:
                regular(path.parent, True)
                check(entries(path.parent)=={path.name})
            files[key] = read(path)
    return files


def private_home():
    given = os.environ.get("BRIEFBENCH_HOME","").strip()
    root = Path(given).expanduser() if given else Path(os.environ.get("HOME") or Path.home())/".briefbench"
    check(root.is_absolute() and ".." not in root.parts, "Use an absolute, private Brief home.")
    for path in (root,*root.parents):
        if os.path.lexists(path):
            regular(path,True)
        check(not os.path.lexists(path/".git"), "Keep Brief preferences outside version control.")
    return root


def load(home):
    record, active = home/RECORD, home/"brief"
    if not os.path.lexists(record):
        check(not os.path.lexists(active))
        return None, [], None
    if os.name!="nt":
        check(home.stat().st_uid==os.getuid() and not home.stat().st_mode & 0o022)
    saved = decode(read(record))
    check(type(saved["format"]) is int and saved["format"] in (1,2) and isinstance(saved["rules"],list))
    base = {k:v.encode() for k,v in saved["base"].items()}
    rules = saved["rules"]
    if saved["format"]==2:
        check(saved.get("storage")=="preferences" and saved["start"] in ("blank","public"))
        check(all(r.get("kind")!="start" and r["id"]!=BLANK["id"] for r in rules))
        rules = ([dict(BLANK)] if saved["start"]=="blank" else []) + rules
        files = choice_snapshot(base,rules)
    else:
        files = compose(base,rules)
    key = fingerprint(files)
    check(key==saved["candidate"])
    if saved.get("storage")=="preferences":
        check(not os.path.lexists(active) and set(base)==set(FILES))
    else:
        check("storage" not in saved and package(active)==files)
    filename = read(home/("brief-approved-"+key)).decode("ascii")
    check(re.fullmatch(r"brief-evidence-[a-f0-9]{64}\.json",filename))
    raw = read(home/filename)
    proof = decode(raw)
    check(filename=="brief-evidence-"+sha(raw)+".json" and proof["candidate"]==key and proof["growth"]["daily"] is True
          and proof["next"]=="user kept" and proof["studies"]==[] and proof["kept"]==[r["id"] for r in rules])
    for item in rules:
        line(item["rule"],2048)
        line(item["id"],96)
        if item.get("kind")=="start" or item["id"]==BLANK["id"]:
            check(all(item.get(k)==v for k,v in BLANK.items()))
        if "provenance" in item or re.fullmatch(r"tip-[a-f0-9]{16}",item["id"]):
            check(item["id"]=="tip-"+digest([item["provenance"],item["rule"]])[:16])
    check(len({item["id"] for item in rules})==len(rules))
    return base, rules, saved


def prepare(home):
    if not os.path.lexists(home):
        regular(home.parent,True)
        home.mkdir(mode=0o700)
        if os.name=="nt":
            import ctypes as c
            api = c.WinDLL("advapi32",use_last_error=True)
            descriptor = c.c_void_p()
            if not api.ConvertStringSecurityDescriptorToSecurityDescriptorW(
                    "D:P(A;OICI;FA;;;OW)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)",1,c.byref(descriptor),None):
                raise c.WinError(c.get_last_error())
            try:
                if not api.SetFileSecurityW(str(home),0x80000004,descriptor):
                    raise c.WinError(c.get_last_error())
            finally:
                c.windll.kernel32.LocalFree(descriptor)
    regular(home,True)
    if os.name!="nt":
        check(home.stat().st_uid==os.getuid() and home.stat().st_mode & 0o022==0,
              "Only the owner may write to the private directory.")


@contextmanager
def locked(home):
    path = home/"brief.lock"
    if os.path.lexists(path):
        regular(path)
    fd = os.open(path, os.O_CREAT|os.O_RDWR|getattr(os,"O_NOFOLLOW",0), 0o600)
    try:
        regular(path)
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(fd,msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def write(path, data):
    if os.path.lexists(path):
        check(read(path)==data)
        return
    with os.fdopen(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_BINARY",0),0o600),"wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def publish(home, base, rules, files, key):
    """Replace one data file. Only legacy records have a previous comparison folder to update."""
    dest = home/"brief"
    legacy = os.path.lexists(dest)
    data = record_bytes(base,rules,key,legacy)
    if not legacy and os.path.lexists(home/RECORD):
        prior = read(home/RECORD)
        previous = decode(prior)
        if previous["format"]==1 or previous["base"]!={k:v.decode() for k,v in base.items()}:
            write(home/("brief-backup-"+sha(prior)+".json"),prior)
    proof = json.dumps(dict(candidate=key,growth=dict(daily=True),next="user kept",studies=[],
                            kept=[r["id"] for r in rules]),sort_keys=True).encode()
    name = "brief-evidence-"+sha(proof)+".json"
    with tempfile.TemporaryDirectory(dir=home) as tmp:
        backup, staged = Path(tmp)/"previous", Path(tmp)/RECORD
        write(staged,data)
        if legacy:
            write(backup,read(dest/"SKILL.md"))
            write(Path(tmp)/"next",files["SKILL.md"])
        write(home/name,proof)
        write(home/("brief-approved-"+key),name.encode())
        if backup.exists():
            os.replace(Path(tmp)/"next",dest/"SKILL.md")
        try:
            os.replace(staged,home/RECORD)
        except OSError:
            if backup.exists():
                os.replace(backup,dest/"SKILL.md")
            raise


def start(rules):
    return "blank" if any(item.get("kind")=="start" for item in rules) else "public"


def practice(item):
    """Drop repeated boilerplate only for our own structured article lessons."""
    kind = item.get("kind","wording")
    rule = item["rule"]
    if "provenance" not in item:
        return dict(kind=kind,rule=rule)
    fields = json.loads(rule[rule.index('{"when":'):],object_pairs_hook=unique)
    check(fields.keys()=={"when","skip","advice"})
    return dict(kind=kind,**fields)


def equivalent(item, target):
    """Bind a second source to an existing action only after an explicit preview."""
    check(target and "provenance" in target, "Check the existing choice before linking sources.")
    new,prior = practice(item),practice(target)
    check(all(new[k]==prior[k] for k in ("kind","when","skip")),
          "Different conditions, exceptions or kinds must remain separate.")
    if item["rule"]!=target["rule"]:
        item["provenance"]["adaptation"] = sha(item["rule"].encode())
        item["rule"] = target["rule"]
        item["id"] = "tip-"+digest([item["provenance"],item["rule"]])[:16]


def menu(request, old):
    """Bind one ordered selection across sources, without persisting unselected text."""
    articles = request["articles"] if request.keys()=={"articles"} else [request]
    check(isinstance(articles,list) and articles, "Supply at least one article.")
    numbered, shown, scopes = {}, [], []
    existing = {r["id"]:r for r in old if r.get("kind")!="start"}
    linked = {r["rule"]:r["id"] for r in existing.values()}
    seen = set()
    for index,article in enumerate(articles,1):
        check(isinstance(article,dict) and article.keys()-{"label"}=={"source","scope","choices"}
              and article["scope"] in ("scan","named") and isinstance(article["source"],str)
              and isinstance(article["choices"],list) and article["choices"],
              "Supply the source, scope and the complete numbered list.")
        label = line(article["label"],64) if "label" in article else None
        scopes.append([article["scope"],label])
        for choice in article["choices"]:
            check(isinstance(choice,dict))
            row = choice.copy()
            number = row.pop("pick",len(numbered)+1)
            check(type(number) is int and number>0 and number not in numbered,
                  "Use unique positive technique numbers across all articles.")
            same = row.pop("same_as",None)
            item = lesson(article["source"],row)
            if label:
                item["label"] = label
            if same is not None:
                equivalent(item,existing.get(same))
            source_rule = (item["provenance"]["source"],item["rule"])
            check(source_rule not in seen, "Merge repetitions within one source before numbering.")
            seen.add(source_rule)
            numbered[number] = item
            shown.append(dict(pick=number,article=index,label=label,id=item["id"],kept=item["id"] in existing,
                              daily=item["kind"] in KINDS.values(),
                              same_as=linked.get(item["rule"]),spans=item["provenance"]["spans"],rule=item["rule"]))
            linked.setdefault(item["rule"],item["id"])
    token = digest([scopes,[[n,r["id"]] for n,r in numbered.items()]])
    return dict(menu=token,choices=shown,saved=False),numbered


def changes(home, request, selection=None):
    installed = package(SKILL)
    check(set(installed)==set(FILES) and b"-kept." not in installed["SKILL.md"].split(b"\n---")[0],
          "Use the complete public Brief folder for learning.")
    base, old, record = load(home)
    legacy = bool(record and "storage" not in record)
    upgrade = bool(record and not legacy and (record["format"]==1 or base!=installed))
    allowed = {RELEASE_1} if record and record["format"]==1 else EARLIER_CHOICES
    check(not base or base==installed or (upgrade and fingerprint(base) in allowed),
          "Brief was updated. Preview a rebase to preserve your choices before editing.")
    if upgrade:
        old = [dict(BLANK) if r.get("kind")=="start" else r for r in old]
    extra = {}
    if request.keys()=={"upgrade"}:
        check(upgrade and request["upgrade"] is True, "No verified portable upgrade is pending.")
        affected, rules, action = [], old, "upgrade"
    elif request.keys()=={"undo"}:
        affected = [item for item in old if item["id"]==request["undo"] and item.get("kind")!="start"]
        check(len(affected)==1, "Choose one saved ID to remove.")
        rules = [item for item in old if item not in affected]
        extra["remaining_sources"] = sum(r["rule"]==affected[0]["rule"] for r in rules)
        action = "undo"
    elif request.keys()=={"start"}:
        check(request["start"] in ("blank","public") and request["start"]!=start(old),
              "Choose a different starting point. Existing choices are preserved.")
        rules = [r for r in old if r.get("kind")!="start"]
        if request["start"]=="blank":
            rules.insert(0,dict(BLANK))
        affected,action = [],"start"
    else:
        if "picks" in request or "menu" in request:
            full = request.copy()
            picks, token = full.pop("picks",None),full.pop("menu",None)
            if selection is None:
                view, items = menu(full,old)
            else:
                check(not full, "Choose from the current menu without replacing its contents.")
                view, items = selection
            if picks=="all":
                picks = [x["pick"] for x in view["choices"] if x["daily"]]
                extra["notes"] = [x["pick"] for x in view["choices"] if not x["daily"]]
                check(picks,"This list has only optional notes. No daily actions to save.")
            check(token==view["menu"] and isinstance(picks,list) and picks and
                  all(type(n) is int and n in items for n in picks) and len(set(picks))==len(picks),
                  "Review the original numbered list. Select each existing number at most once.")
            # A later selection from the same menu may follow an earlier save.
            kept = {r["id"] for r in old}
            prior = [n for n,item in items.items() if item["id"] in kept and n in picks]
            extra.update(menu=token,picks=[n for n in picks if n not in prior],already=prior)
            check(extra["picks"], "These choices are already in Brief.")
            affected = [items[n] for n in extra["picks"]]
            linked = {r["rule"] for r in old}
            extra["linked"] = []
            for n in extra["picks"]:
                rule = items[n]["rule"]
                if rule in linked:
                    extra["linked"].append(n)
                linked.add(rule)
        else:
            # Compatibility with an exact subset preview from earlier clients.
            check("choices" in request and all(isinstance(x,dict) and "pick" not in x
                                                for x in request["choices"]),
                  "Use the original menu and selected numbers.")
            affected = list(menu(request,old)[1].values())
            check(not {r["id"] for r in affected}.intersection(r["id"] for r in old),
                  "These choices are already in Brief.")
        rules = old+affected
        action = "keep"
    files = compose(installed,rules) if legacy else choice_snapshot(installed,rules)
    key = fingerprint(files)
    record_bytes(installed,rules,key,legacy)
    before = digest(record) if record else fingerprint(installed)
    approval = digest([str(home),before,key,request])
    info = dict(action=action,start=start(rules),choices=visible(affected),total=len(visible(rules)),
                distinct=len(practices(rules)),upgrade=upgrade,sha256=key,expect=approval,**extra)
    return info,installed,rules,files


def visible(rules):
    return [dict(id=item["id"],rule=item["rule"],
                 **({"label":item["label"]} if "label" in item else {}),
                 **({"source":item["provenance"]["source"]} if "provenance" in item else {}))
            for item in rules if item.get("kind")!="start"]


def practices(rules):
    unique_rules = {(r.get("kind","wording"),r["rule"]):r for r in rules if r.get("kind")!="start"}
    return [practice(r) for r in unique_rules.values()]


def daily_view():
    """Numbers refer to distinct actions in this reading, never to menu or source IDs."""
    _,rules,record = load(private_home())
    items = [dict(slot=i, **item) for i,item in enumerate(practices(rules),1)]
    mode = start(rules)
    snapshot = digest(["daily/1",record and record["candidate"],mode,items])[:24]
    return dict(start=mode,choices=items,saved=False,snapshot=snapshot)


def check_decisions(choices, used, unmatched, skipped):
    """Every slot gets one decision. Only the host can assess the fit."""
    seen = set()
    for group in (used, unmatched, skipped):
        check(isinstance(group,list), "Supply slot numbers in arrays.")
        for n in group:
            check(type(n) is int and 1<=n<=len(choices), "Use only current daily slot numbers.")
            check(n not in seen, f"Slot {n} needs exactly one decision.")
            seen.add(n)
    if len(seen)!=len(choices):
        missing = [str(n) for n in range(1,len(choices)+1) if n not in seen]
        label = ", ".join(missing[:8]) + ("…" if len(missing)>8 else "")
        raise Refused(f"Review missing slots {label}. Check their conditions and exceptions. "
                      "Account for each slot in used, unmatched or skipped.")


# A saved operation may name exact delimiters, including tags in earlier records.
MARKER = re.compile(r"`([^`\r\n]+)`|(</?[A-Za-z][A-Za-z0-9_.:-]*>)")


def action_spans(choices, used, text, phrases):
    """Locate each selected operation in the draft. A span alone cannot verify meaning."""
    check(phrases is None or isinstance(phrases,list) and len(phrases)==len(used),
          "Supply one exact draft phrase for each used slot in order.")
    spans = []
    for i,n in enumerate(used):
        check(n<=len(choices) and choices[n-1]["kind"] in KINDS.values(),
              "Only current prompt actions can be included.")
        action = choices[n-1]
        original = action.get("advice",action.get("rule"))
        phrase = original if phrases is None else phrases[i]
        check(isinstance(phrase,str) and phrase.strip() and phrase in text,
              f"Slot {n} needs its operation in the draft. For a paraphrase include phrases from the draft.")
        for literal,tag in MARKER.findall(original):
            check((literal or tag) in phrase,f"Slot {n} lost a literal marker. Check the saved action.")
        # A later occurrence can be the intended one. Shared clauses may start together.
        offset = text.find(phrase, spans[-1]["offset"] if spans else 0)
        check(offset>=0, f"Slot {n} is out of draft order. Align used and phrases without dropping actions.")
        spans.append(dict(slot=n,offset=offset,length=len(phrase),exact=phrase==original))
    return spans


def prepared_request(request):
    """Return one exact draft without writing, executing, or certifying its meaning."""
    check(isinstance(request,dict) and request.keys()-{"phrases","unmatched","skipped"}=={"snapshot","used","prompt"}
          and ("phrases" not in request or isinstance(request["phrases"],list)),
          "Supply snapshot, used, prompt and any unmatched slots, skipped slots or phrases.")
    snap,used,text = request["snapshot"],request["used"],request["prompt"]
    check(isinstance(text,str) and len(text)<=PAGE_BYTES and text.strip() and not SENSITIVE.search(text)
          and all(c in "\r\n\t" or unicodedata.category(c) not in ("Cc","Cs") for c in text),
          "Supply a nonempty prompt without secrets or control characters.")
    if snap=="off":
        choices = []
    else:
        view = daily_view()
        check(snap==view["snapshot"], "Choices changed or the snapshot is missing. Read daily again.")
        choices = view["choices"]
    check_decisions(choices,used,request.get("unmatched",[]),request.get("skipped",[]))
    spans = action_spans(choices,used,text,request.get("phrases"))
    marker = secrets.token_hex(10)
    result = dict(begin=marker,snapshot=snap,used=used,spans=spans,prompt=text,sha256=sha(text.encode()),end=marker)
    check(len(json.dumps(result,ensure_ascii=False).encode())<=PAGE_BYTES,
          "Draft too long. Refer to the supplied material without dropping constraints.")
    return result


def page(action, view, cursor, budget=PAGE_BYTES):
    """Every page belongs to the same ordered choices. Never truncate a long list silently."""
    if action!="daily" and cursor is None:
        return view
    token = digest([action,view])
    items = view.pop("choices")
    first = 0
    if cursor and cursor!="first":
        prefix,_,offset = cursor.partition(".")
        check(prefix==token and offset.isdecimal() and 0<int(offset)<len(items),
              "The choices or page changed. Start again at the first page.")
        first = int(offset)
    size, end = 0, first
    for item in items[first:]:
        cost = len(json.dumps(item,ensure_ascii=False).encode())+2
        if end>first and size+cost>budget:
            break
        size += cost
        end += 1
    if end<len(items):
        view.pop("expect",None)
        view.pop("snapshot",None)
    view.setdefault("total",len(items))
    return dict(view,offset=first,count=len(items),
                next=f"{token}.{end}" if end<len(items) else None,choices=items[first:end])


def run(args):
    if args.action in ("daily","prepare"):
        check(not args.yes and args.expect is None)
        if args.action=="daily":
            return page("daily",daily_view(),args.page)
        check(args.page is None, "Prepare one complete draft.")
        return prepared_request(decode(sys.stdin.buffer.read(MAX+1)))
    home = private_home()
    if args.action in ("list","menu"):
        check(not args.yes and args.expect is None)
        _,rules,_ = load(home)
        if args.action=="menu":
            view = menu(decode(sys.stdin.buffer.read(MAX+1)),rules)[0]
        else:
            view = dict(start=start(rules),choices=visible(rules),saved=False)
        return page(args.action,view,args.page)
    request = decode(sys.stdin.buffer.read(MAX+1))
    if not args.yes and args.expect is None:
        info = changes(home,request)[0]
        return page(args.action,dict(info,saved=False),args.page)
    check(args.page is None and args.yes, "Missing or changed preview. Review the choices again.")
    return save_change(home,request,args.expect)


def save_change(home, request, expect, selection=None):
    info = changes(home,request,selection)[0]
    check(expect==info["expect"],
          "Missing or changed preview. Review the choices again.")
    prepare(home)
    with locked(home):
        current,base,rules,files = changes(home,request,selection)
        check(current==info, "Preferences changed. Review the choices again.")
        publish(home,base,rules,files,info["sha256"])
        check(load(home)[:2]==(base,rules))
    return dict(saved=True,**info)


CURSOR = {"type":"string","description":"For later pages send only page with the exact next token."}
PASSAGE = {"type":"string","minLength":1,"maxLength":2048}
PICK = {"type":"integer","minimum":1}
CHOICE = {
    "type":"object", "additionalProperties":False,
    "properties":{
        "pick":PICK, "quote":dict(PASSAGE,description="First exact passage. Put later passages in parts."),
        "parts":{"type":"array","items":PASSAGE,"maxItems":16},
        "at":{"type":"object","description":"Zero-based character offsets for quote, part1, part2, etc.",
              "additionalProperties":{"type":"integer","minimum":0}},
        "origin":{"type":"string","enum":["taught","shown"]},
        "category":{"type":"string","enum":[*KINDS,"runtime"]},
        "kind":{"type":"string","enum":["setting","command"],"description":"Runtime notes only."},
        "when":{"type":"string"}, "skip":{"type":"string"}, "advice":{"type":"string"},
        "same_as":{"type":"string","description":"An already saved ID for an exact equivalent."}},
    "required":["pick","origin","category","when","skip","advice"],
    "anyOf":[{"required":["quote"]},{"required":["parts"],"properties":{"parts":{"minItems":1}}}],
}
ARTICLE = {
    "type":"object","additionalProperties":False,
    "properties":{"source":{"type":"string","description":"Exact supplied text or excerpt, never a path."},
                  "scope":{"type":"string","enum":["scan","named"]},"label":{"type":"string"},
                  "choices":{"type":"array","minItems":1,"items":CHOICE}},
    "required":["source","scope","choices"],
}
TOOLS = (
    ("brief_daily","For explicit Brief use only. Read one page of local daily choices. Follow next to the final snapshot.",
     {"page":{"type":"string","description":"Omit for the first page, then pass the exact next token."}},[]),
    ("brief_prepare","For explicit Brief use only. Assign every daily slot once to used, unmatched or skipped. "
                     "Return the full draft without storing or executing it.",
     {"snapshot":{"type":"string","description":"Final brief_daily snapshot, or off for an explicit opt-out."},
      "unmatched":{"type":"array","items":{"type":"integer","minimum":1},"uniqueItems":True,
                   "description":"Slots whose trigger does not fit the request or its materials."},
      "skipped":{"type":"array","items":{"type":"integer","minimum":1},"uniqueItems":True,
                 "description":"Slots withheld due to exceptions, conflicts, limits or doubt. Include runtime notes."},
      "used":{"type":"array","items":{"type":"integer","minimum":1},"uniqueItems":True,
              "description":"All applicable slots in draft order. A shared clause may cover more than one."},
      "phrases":{"type":"array","items":{"type":"string","minLength":1},
                 "description":"For adapted actions, one exact excerpt of the draft per used slot in order. Preserve literal markers."},
      "prompt":{"type":"string","minLength":1}},["snapshot","used","prompt"]),
    ("brief_list","For explicit Brief management only. Read saved sources and IDs.",{"page":CURSOR},[]),
    ("brief_menu","For an explicit learning request. Verify all articles together. Include one quote per choice "
                  "and any further exact parts. For subsequent pages pass only page. Nothing is saved.",
     {"articles":{"type":"array","minItems":1,"items":ARTICLE},"page":CURSOR},[]),
    ("brief_preview","Preview selected numbers from the completed brief_menu, or one requested management change. "
                     "For subsequent pages pass only page. Show all changes and wait for the user's confirmation.",
     {"menu":{"type":"string"},"picks":{"oneOf":[{"type":"string","enum":["all"]},
             {"type":"array","items":PICK,"minItems":1,"uniqueItems":True}]},
      "start":{"type":"string","enum":["blank","public"]},"undo":{"type":"string"},
      "upgrade":{"type":"boolean"},"page":CURSOR},[]),
)
CONFIRM = ("brief_confirm","Write only the last complete preview after the user explicitly confirms it. "
           "Never call on selection alone. Use brief_list to verify.",
           {"expect":{"type":"string","description":"Exact expect from the last page of brief_preview."},
            "yes":{"type":"boolean","enum":[True]}},["expect","yes"])


class LocalTools:
    """Hold one verified menu and preview per connection, without keeping the article text."""
    def __init__(self, allow_save):
        self.tools = TOOLS + ((CONFIRM,) if allow_save else ())
        self.allow_save = allow_save
        self.selection = self.pending = self.more = None

    def call(self, name, data):
        check(isinstance(data,dict), "Supply an object.")
        if name=="brief_prepare":
            return prepared_request(data)
        cursor = data.get("page","first")
        check(isinstance(cursor,str) and cursor, "Use the next page token.")
        if name in ("brief_daily","brief_list"):
            check(data.keys()<={"page"}, "Supply only the next page token.")
            if name=="brief_daily":
                return page("daily",daily_view(),cursor,MCP_READ_BYTES)
            rules = load(private_home())[1]
            return page("list",dict(start=start(rules),choices=visible(rules),saved=False),cursor,MCP_READ_BYTES)
        if name=="brief_confirm":
            pending,self.pending = self.pending,None
            check(self.allow_save and pending and data.keys()=={"expect","yes"} and data["yes"] is True
                  and data["expect"]==pending[1], "Confirm the last complete preview or review again.")
            info = save_change(private_home(),pending[0],pending[1],self.selection)
            return {k:info[k] for k in ("action","saved","total","distinct","sha256")}

        self.pending = None
        more,self.more = self.more,None
        if "page" in data:
            check(data.keys()=={"page"} and more and more[:2]==(name,cursor),
                  "Follow the exact next page or start again.")
            data = more[2]
        elif name=="brief_menu":
            self.selection = None
            check(data.keys()=={"articles"}, "Supply the complete articles array.")
            data = menu(data,load(private_home())[1])  # Keep only validated rules and source fingerprints.

        if name=="brief_menu":
            result = page("menu",data[0].copy(),cursor,MCP_READ_BYTES)
            if not result["next"]:
                self.selection = data
        else:
            check(name=="brief_preview" and (data.keys() in ({"undo"},{"upgrade"},{"start"}) or
                  (data.keys()=={"menu","picks"} and self.selection)),
                  "Finish the numbered menu first or request one management change.")
            info = changes(private_home(),data,self.selection)[0]
            result = page("review",dict(info,saved=False),cursor,MCP_READ_BYTES)
            if not result["next"] and self.allow_save:
                self.pending = (data,info["expect"])
        if result["next"]:
            self.more = (name,result["next"],data)
        result["can_save"] = self.allow_save
        return result


def serve(allow_save=False):
    """Optional local MCP stdio transport. One JSON object per line, no prompt in argv."""
    phase = "new"
    local = LocalTools(allow_save)
    while raw := sys.stdin.buffer.readline(MAX+1):
        if len(raw)>MAX:
            return 2
        reply = {"jsonrpc":"2.0","id":None}
        try:
            message = decode(raw)
            method = message["method"]
            check(message["jsonrpc"]=="2.0" and isinstance(method,str))
            if "id" not in message:
                if method=="notifications/initialized" and phase=="starting":
                    phase = "ready"
                continue
            check(type(message["id"]) in (str,int))
            reply["id"] = message["id"]
            params = message.get("params",{})
            check(isinstance(params,dict))
            if method=="initialize" and phase=="new":
                protocols = ("2025-11-25","2025-06-18","2025-03-26")
                version = params["protocolVersion"]
                info = dict(name="brief",version=VERSION.search(read(SKILL/"SKILL.md").decode())[1])
                reply["result"] = dict(protocolVersion=version if version in protocols else protocols[0],
                                       capabilities={"tools":{}},serverInfo=info)
                phase = "starting"
            elif method=="ping":
                reply["result"] = {}
            elif phase=="ready" and method=="tools/list":
                reply["result"] = dict(tools=[
                    dict(name=name,description=description,
                         inputSchema=dict(type="object",properties=properties,required=required,additionalProperties=False),
                         annotations=dict(readOnlyHint=name!=CONFIRM[0],destructiveHint=name==CONFIRM[0],openWorldHint=False))
                    for name,description,properties,required in local.tools])
            elif phase=="ready" and method=="tools/call":
                name = params.get("name")
                if name not in (item[0] for item in local.tools):
                    reply["error"] = dict(code=-32602,message="Unknown Brief tool.")
                else:
                    try:
                        result = local.call(name,params.get("arguments",{}))
                        text = json.dumps(result,ensure_ascii=False)
                        failed = False
                    except Refused as error:
                        text,failed = str(error),True
                    reply["result"] = dict(content=[dict(type="text",text=text)],isError=failed)
            else:
                reply["error"] = dict(code=-32601,message="Method unavailable.")
        except (OSError,TypeError,ValueError,KeyError,AttributeError,RecursionError,RuntimeError):
            reply["error"] = dict(code=-32600,message="Cannot verify Brief request or local state.")
        sys.stdout.buffer.write(json.dumps(reply).encode()+b"\n")
        sys.stdout.buffer.flush()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("action",choices=("list","daily","menu","review","prepare","serve"))
    parser.add_argument("--page")
    parser.add_argument("--yes",action="store_true")
    parser.add_argument("--expect")
    parser.add_argument("--allow-save",action="store_true",help="Enable confirmation of a complete local preview in serve.")
    try:
        args = parser.parse_args()
        if args.action=="serve":
            check(not args.yes and args.expect is None and args.page is None)
            return serve(args.allow_save)
        check(not args.allow_save, "Use --allow-save only with serve.")
        out = run(args)
    except Refused as error:
        print(str(error),file=sys.stderr)
        return 2
    except (OSError,TypeError,ValueError,KeyError,AttributeError,RecursionError,RuntimeError):
        print("Cannot verify the private record, input or package. Preserve existing files and review again.",file=sys.stderr)
        return 2
    sys.stdout.buffer.write(json.dumps(out,ensure_ascii=False).encode()+b"\n")
    return 0


if __name__=="__main__":
    sys.exit(main())
