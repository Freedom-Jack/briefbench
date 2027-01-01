"""Private preferences for Brief. Standard library only. No network, installation or evaluation.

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
import stat
import sys
import tempfile
import unicodedata

SKILL = Path(__file__).resolve().parents[1]
FILES = ("SKILL.md", "agents/openai.yaml", "scripts/personal.py", "LICENSE")
RECORD = "brief-kept.json"
MAX = 1024 * 1024
VERSION = re.compile(r"^  version: [\"']?([^\"'\n]+)", re.M)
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
          and not re.search(r"(?i)## (return the brief|deliver and stop)|-----BEGIN .*PRIVATE KEY|"
                            r"\b(?:sk-|github_pat_|gh[pousr]_)[a-z0-9_-]{15,}|\b(?:token|password|api[_-]?key)\s*[:=]\s*\S+",value),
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
    """Match screen.increment for a kept rule, including old release headings."""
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
        return None, []
    if os.name!="nt":
        check(home.stat().st_uid==os.getuid() and not home.stat().st_mode & 0o022)
    saved = decode(read(record))
    check(saved["format"]==1 and isinstance(saved["rules"],list))
    base = {k:v.encode() for k,v in saved["base"].items()}
    files = compose(base,saved["rules"])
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
          and proof["next"]=="user kept" and proof["studies"]==[] and proof["kept"]==[r["id"] for r in saved["rules"]])
    for item in saved["rules"]:
        if item.get("kind")=="start" or item["id"]==BLANK["id"]:
            check(all(item.get(k)==v for k,v in BLANK.items()))
        if "provenance" in item or re.fullmatch(r"tip-[a-f0-9]{16}",item["id"]):
            check(item["id"]=="tip-"+digest([item["provenance"],item["rule"]])[:16])
    check(len({item["id"] for item in saved["rules"]})==len(saved["rules"]))
    return base, saved["rules"]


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
    record = dict(format=1,base={k:v.decode() for k,v in base.items()},rules=rules,candidate=key)
    dest = home/"brief"
    if not os.path.lexists(dest):
        record["storage"] = "preferences"
    data = json.dumps(record).encode()
    check(len(data)<=MAX)
    proof = json.dumps(dict(candidate=key,growth=dict(daily=True),next="user kept",studies=[],
                            kept=[r["id"] for r in rules]),sort_keys=True).encode()
    name = "brief-evidence-"+sha(proof)+".json"
    with tempfile.TemporaryDirectory(dir=home) as tmp:
        backup, staged = Path(tmp)/"previous", Path(tmp)/RECORD
        write(staged,data)
        if "storage" not in record:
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


def menu(request, old):
    """Pin the full reading, independent of results or decisions. Never retain unselected text."""
    check(request.keys()=={"source","scope","choices"} and request["scope"] in ("scan","named")
          and isinstance(request["source"],str) and isinstance(request["choices"],list) and request["choices"],
          "Supply the source, scope and the complete numbered list.")
    numbered, shown = {}, []
    for i,choice in enumerate(request["choices"],1):
        check(isinstance(choice,dict))
        row = choice.copy()
        number = row.pop("pick",i)
        check(type(number) is int and number>0 and number not in numbered, "Use unique positive technique numbers.")
        item = lesson(request["source"],row)
        numbered[number] = item
        already = any(r["id"]==item["id"] or r["rule"]==item["rule"] for r in old)
        shown.append(dict(pick=number,id=item["id"],kept=already,spans=item["provenance"]["spans"],
                          rule=item["rule"]))
    check(len({r["rule"] for r in numbered.values()})==len(numbered), "Merge duplicate techniques before numbering.")
    token = digest([request["scope"],[[n,r["id"]] for n,r in numbered.items()]])
    return dict(menu=token,choices=shown,saved=False),numbered


def changes(home, request):
    installed = package(SKILL)
    check(set(installed)==set(FILES) and b"-kept." not in installed["SKILL.md"].split(b"\n---")[0],
          "Use the complete public Brief folder for learning.")
    base, old = load(home)
    check(not base or base==installed, "Brief was updated. Preview a rebase to preserve your choices before editing.")
    extra = {}
    if request.keys()=={"undo"}:
        affected = [item for item in old if item["id"]==request["undo"] and item.get("kind")!="start"]
        check(len(affected)==1, "Choose one saved ID to remove.")
        rules = [item for item in old if item not in affected]
        action = "undo"
    elif request.keys()=={"start"}:
        check(request["start"] in ("blank","public") and request["start"]!=start(old),
              "Choose a different starting point. Existing choices are preserved.")
        rules = [r for r in old if r.get("kind")!="start"]
        if request["start"]=="blank":
            rules.insert(0,dict(BLANK,kept=date.today().isoformat(),verdict="open",evidence="user preference"))
        affected,action = [],"start"
    else:
        if "picks" in request or "menu" in request:
            full = request.copy()
            picks, token = full.pop("picks",None),full.pop("menu",None)
            view, items = menu(full,old)
            check(token==view["menu"] and isinstance(picks,list) and picks and
                  all(type(n) is int and n in items for n in picks) and len(set(picks))==len(picks),
                  "Review the original numbered list. Select each existing number at most once.")
            prior = [x["pick"] for x in view["choices"] if x["kept"] and x["pick"] in picks]
            extra = dict(menu=token,picks=[n for n in picks if n not in prior],already=prior)
            check(extra["picks"], "These choices are already in Brief.")
            affected = [items[n] for n in extra["picks"]]
        else:
            # Compatibility with an exact subset preview from earlier clients.
            check(all(isinstance(x,dict) and "pick" not in x for x in request.get("choices",[])),
                  "Use the original menu and selected numbers.")
            affected = list(menu(request,old)[1].values())
        rules = old+affected
        action = "keep"
    files = compose(installed,rules)
    key = fingerprint(files)
    before = fingerprint(compose(installed,old))
    approval = digest([str(home),before,key,request])
    info = dict(action=action,start=start(rules),choices=visible(affected),total=len(visible(rules)),
                sha256=key,expect=approval,**extra)
    return info,installed,rules,files


def visible(rules):
    return [dict(id=item["id"],rule=item["rule"]) for item in rules if item.get("kind")!="start"]


def run(args):
    home = private_home()
    if args.action in ("list","menu"):
        check(not args.yes and args.expect is None)
        _,rules = load(home)
        if args.action=="menu":
            return menu(decode(sys.stdin.buffer.read(MAX+1)),rules)[0]
        return dict(choices=visible(rules),start=start(rules),saved=False)
    request = decode(sys.stdin.buffer.read(MAX+1))
    info,base,rules,files = changes(home,request)
    if not args.yes and args.expect is None:
        return dict(info,saved=False)
    check(args.yes and args.expect==info["expect"], "Missing or changed preview. Review the choices again.")
    prepare(home)
    with locked(home):
        current,base,rules,files = changes(home,request)
        check(current==info, "Preferences changed. Review the choices again.")
        publish(home,base,rules,files,info["sha256"])
        check(load(home)==(base,rules))
    return dict(info,saved=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("action",choices=("list","menu","review"))
    parser.add_argument("--yes",action="store_true")
    parser.add_argument("--expect")
    try:
        out = run(parser.parse_args())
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
