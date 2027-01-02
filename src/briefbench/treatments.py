"""Treatments: what the worker receives in each arm, and how the skill is run headless. Vendor-neutral."""
from __future__ import annotations

import hashlib, json, os, re, tempfile
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping

from . import log
from .entrypoints import ROOT
from .log import unique_fields  # Used by the inventory timing grader.
from .errors import AgentError, ConfigError, UsageError, invalid_if, require
from .presets import BRIEF_INTERFACE, BRIEF_INTERFACE_SHA256, SKILL_DIRS

_SKIPPED = {".git", "__pycache__", ".DS_Store"}
_VERSION = re.compile(r"^metadata:\s*\n(?:[ \t]+\S.*\n)*?[ \t]+version:\s*[\"']?([^\"'\n]+)", re.M)
_FENCED = re.compile(r"^[ \t]*(?P<fence>`{3,}|~{3,})[^\n]*\n(?P<body>.*?)^[ \t]*(?P=fence)[ \t]*$", re.M | re.S)
MAX_TURNS = 10
REQUESTS = Path(__file__).with_name("brief_requests.json")
REQUEST_TEXT = json.loads(REQUESTS.read_bytes())
QUESTIONS_REQUEST, QUESTIONS_SCHEMA = REQUEST_TEXT["QUESTIONS"]["request"], REQUEST_TEXT["QUESTIONS"]["schema"]
INTERVIEW_REQUEST, INTERVIEW_SCHEMA = REQUEST_TEXT["INTERVIEW"]["request"], REQUEST_TEXT["INTERVIEW"]["schema"]
REWRITE_REQUEST = REQUEST_TEXT["REWRITE"]["request"]
ANSWER_REQUEST, ANSWERS_SCHEMA = REQUEST_TEXT["ANSWER"]["request"], REQUEST_TEXT["ANSWER"]["schema"]
NOTHING_ASKED = "No questions have been asked yet."

def interview(t: dict, prompt: str, asked: list[dict], ask: Callable[[str], str]) -> tuple[list[str], str]:
    request = ("The requester's answers:\n" + _answers(asked) if asked else
               INTERVIEW_REQUEST.format(skill=_skill_text(t), prompt=prompt))
    try:
        data = reply_fields(ask(request), "questions", "brief")
        questions, brief = data["questions"], data["brief"]
        if (not isinstance(questions, list) or not all(isinstance(q, str) and q.strip() for q in questions)
                or not isinstance(brief, str) or bool(questions) == bool(brief.strip())):
            raise ValueError()
    except (ValueError, KeyError, TypeError, RecursionError):
        raise AgentError("the interview must return either questions or a finished brief; see its saved output.") from None
    return questions, brief.rstrip() + "\n" if brief.strip() else ""

# Preserve unanswered questions in both arms so that the worker sees the same information.
CLARIFIED = "Clarifying questions about this request, with my answers:\n{answers}\n"
NOT_ANSWERED = "(not answered)"

def installations(environ):
    home = environ.get("HOME") or os.path.expanduser("~")
    for name in SKILL_DIRS:
        path = Path(name.replace("~", home, 1))
        try:
            path.lstat()
        except FileNotFoundError:
            continue
        except OSError:
            yield name, None
            continue
        try:
            folder = path.resolve(strict=True)
        except (OSError, RuntimeError):
            folder = None
        yield name, folder

def parse(spec: str, environ: Mapping[str, str], base: Path, *, drafts=None) -> dict:
    """Freeze a treatment and resolve paths against base."""
    if spec in ("original", "clarified"):
        return {"spec": spec, "kind": spec, "path": None, "sha256": None, "version": None}
    if spec == "brief":
        return select_daily(ROOT, environ).treatment()
    kind, _, where = spec.partition(":")
    path = Path(base, os.path.expanduser(where)) if where else None
    if kind == "skill" and path:
        if drafts and path in drafts:
            return _skill(spec, path, drafts[path])
        require((path/"SKILL.md").is_file(), f"{spec}: there is no SKILL.md in {where}.")
        return _skill(spec, path)
    if kind in ("snippet", "packet", "system") and path:
        require(path.is_file(), f"{spec}: there is no file {where}.")
        data = path.read_bytes()
        if kind != "snippet":
            (packet_entries if kind == "packet" else system_text)(data)
        return dict(spec=spec, kind=kind, path=str(path.resolve()), sha256=_sha256(data), version=None)
    raise UsageError(f"unknown treatment {spec!r}: use original, clarified, brief, skill:<folder> or "
                     "snippet:<file>, system:<file> or packet:<file>.")

def system_text(data: bytes) -> str:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise UsageError("A system instruction must be UTF-8 text.") from exc
    text = text[:-2] if text.endswith("\r\n") else text.removesuffix("\n")
    if not text.strip() or text.splitlines()!=[text] or "\0" in text:
        raise UsageError("Supply one nonempty system instruction on a single line.")
    return text

def packet_entries(data: bytes) -> dict[str, str]:
    """Only literal user-facing text keyed by the exact task. A packet cannot reference any file."""
    return _packet(data)["tasks"]

def reply_fields(text, *keys):
    data = log.json_object(text)
    invalid_if(data.keys() != set(keys))
    return data

def _packet(data):
    try:
        record = log.json_object(data)
        entries = record["tasks"]
        if (set(record) != {"format", "tasks"} or record["format"] not in ("prompt-packet/1", "prompt-packet/2")
                or not isinstance(entries, dict) or not entries
                or not all(re.fullmatch(r"[a-f0-9]{64}", key) and isinstance(value, str) and value.strip()
                           for key, value in entries.items())):
            raise ValueError()
    except (KeyError, TypeError, ValueError) as exc:
        raise UsageError("Invalid prompt packet. Supply a map of task hashes to literal text.") from exc
    return record

def packet_text(treatment, task, *, render=False):
    try:
        data = Path(treatment["path"]).read_bytes()
    except OSError as exc:
        raise ConfigError("Could not read the frozen prompt packet.") from exc
    ConfigError.reject_if(_sha256(data) != treatment["sha256"], "The frozen prompt packet changed. Start a new experiment.")
    packet = _packet(data)
    entries = packet["tasks"]
    require(task and task["sha256"] in entries, "The frozen prompt packet has no entry for this exact task.")
    text = entries[task["sha256"]]
    if not render:
        return text
    if packet["format"] == "prompt-packet/2":
        return text.strip() + "\n"
    return task["prompt"] + "\n\n" + text.rstrip() + "\n"

def check_pair(a: dict, b: dict) -> None:
    if "clarified" in (kinds := (a["kind"], b["kind"])) and "skill" not in kinds:
        raise UsageError("clarified needs questions, so the other arm must be brief or skill:<folder>.")

def _skill(spec: str, folder: Path, approved=None) -> dict:
    found = _VERSION.search(approved["SKILL.md"].decode() if approved else (folder/"SKILL.md").read_text(encoding="utf-8"))
    return dict(spec=spec, kind="skill", path=str(folder.resolve()), version=found.group(1).strip() if found else None,
                sha256=files_sha256(approved) if approved else folder_sha256(folder.resolve()))

def files_sha256(files: Mapping[str, bytes | Path]) -> str:
    digest = hashlib.sha256()
    for name, item in sorted(files.items(), key=lambda pair: pair[0].split("/")):
        data = item if isinstance(item, bytes) else item.read_bytes()
        digest.update(name.encode() + b"\0" + data + b"\0")
    return digest.hexdigest()

def folder_sha256(folder: Path) -> str:
    """Hash sorted relative paths and bytes, excluding version control and cache files."""
    paths = ((p.relative_to(folder), p) for p in folder.rglob("*") if p.is_file())
    return files_sha256({rel.as_posix(): p for rel,p in paths if not _SKIPPED.intersection(rel.parts)})

def _names(folder):
    return {p.name for p in folder.iterdir()
            if p.name != ".DS_Store" or log.linked(p) or not p.is_file() or p.stat().st_nlink != 1}

PERSONAL = "scripts/personal.py"
PERSONAL_1 = "41c68bc4ae038b1b164f55e9d99aca640a5a77c4878c9b4785008dbfd442447a"
EARLIER_PORTABLE_HELPERS = {
    "ad94fde4c16a8d72bc3b5d2ffc548516d00ba470700d04c007f05b7a30c17182",  # rc.1
    "c0be853cde74ad487fd147a90c8f2a12a0c8ef038a6d22095fc8c9569660e9da",  # delivery pilot
    "2e50ab4ba449e4a0966df7d6b01a386481449e7f1e03e2aeb99e8b4cedb7c741",  # rc.2
    "b11676afadd8dec87a267f9e8789f7c56f1f4977165ac8102c625036bd27097f",  # rc.3
}
BUNDLED = {
    PERSONAL: "3c5cd4b5ca544ea45f10c82f0075f055867c8b78fbcae4dfcdc998efabd44c19",
    "LICENSE": "23271d9f65f668746c10285cf038609ceb0912aad995669dad65f8aea90b325d",
}

def _rule_digest(value):
    return _sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode())

RETURN_HEADING = re.compile(r"(?m)^#{1,6} (?:Return the brief|Deliver and stop)[ \t]*\r?$")

def increment(package, rule, source, tag="study"):
    base = package["SKILL.md"]
    version = _rule_digest([hashlib.sha256(base).hexdigest(), rule, source])[:16]
    text = base.decode()
    head, end, body = text.partition("\n---")
    match = _VERSION.search(head)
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

def bundled_hashes(key):
    # Preserve exact historical installs and their frozen snapshots.
    return {BUNDLED[key],PERSONAL_1,*EARLIER_PORTABLE_HELPERS} if key==PERSONAL else {BUNDLED[key]}

def _layout(names):
    manual = {"SKILL.md", BRIEF_INTERFACE}
    return names in ({"SKILL.md"}, manual, manual | BUNDLED.keys())

def brief_files(folder: Path) -> dict[str, bytes]:
    """Read only a standalone brief or the exact manual-invocation package layout."""
    skill, interface = folder/"SKILL.md", folder/BRIEF_INTERFACE
    if (log.linked(folder) or not folder.is_dir() or log.linked(skill)
            or not skill.is_file() or skill.stat().st_nlink!=1):
        return {}
    files = {skill.name: skill.read_bytes()}
    names = _names(folder)
    if names=={skill.name,interface.parent.name,"scripts","LICENSE"}:
        extra = (BRIEF_INTERFACE,*BUNDLED)
    elif names=={skill.name,interface.parent.name}:
        extra = (BRIEF_INTERFACE,)
    elif names=={skill.name}:
        extra = ()
    else:
        return {}
    for key in extra:
        path = folder/key
        if path.parent!=folder and (log.linked(path.parent) or not path.parent.is_dir()
                                   or _names(path.parent)!={path.name}):
            return {}
        if log.linked(path) or not path.is_file() or path.stat().st_nlink!=1:
            return {}
        files[key] = path.read_bytes()
        allowed = BRIEF_INTERFACE_SHA256 if key==BRIEF_INTERFACE else bundled_hashes(key)
        if _sha256(files[key]) not in allowed:
            return {}
    return files if len(files[skill.name].splitlines())<=150 else {}

def keep_skill(folder, files, create):
    """Never complete or overwrite a partial review copy."""
    if (not files or not _layout(files.keys()) or any(os.path.lexists(p/".git") for p in folder.resolve().parents)
            or any(_sha256(files[k]) not in bundled_hashes(k) for k in BUNDLED if k in files)):
        return False
    if create and not os.path.lexists(folder):
        folder.mkdir(mode=0o700)
        with ExitStack() as stack:
            log.pin(stack, folder)
            for key in (BRIEF_INTERFACE,PERSONAL):
                if key in files:
                    (folder/key).parent.mkdir(mode=0o700)
            if not all(log.keep(folder/k, files[k], True) for k in files):
                return False
    return brief_files(folder) == files

def manual_files(folder, *, specified=False):
    base = brief_files(folder)
    text = base.get("SKILL.md", b"").decode(errors="replace").replace("\r\n", "\n")
    header, end, body = text.partition("\n---\n")
    lines = set(header.splitlines())
    # A standard-only package needs explicit selection. Its metadata cannot disable host activation.
    explicit = (specified and len(base) == 1 and "  invocation: explicit" in lines and "metadata:" in lines
                and "disable-model-invocation:" not in header
                and body.lstrip().startswith("# Brief\n\nUse this skill only for a deliberate user invocation"))
    manual = text.startswith("---\n") and "name: brief" in lines and ("disable-model-invocation: true" in lines or explicit)
    return base if manual and end and "\ufffd" not in text else {}

@dataclass(frozen=True)
class DailyBrief:
    source: str
    path: Path | None
    files: dict[str, bytes]
    installations: dict[str, str | None]
    private_sha256: str | None

    def treatment(self):
        return _skill("brief", self.path, self.require_files())

    def require_files(self):
        if self.source == "conflict":
            raise ConfigError("Brief installations differ or cannot be verified. Inspect with bench preview --daily. "
                              "Use skill:<folder> for a specific comparison or --brief-dir for a private rule.")
        if not self.files:
            raise ConfigError("No supported manual package for the selected Brief. Inspect the folder or use skill:<folder>.")
        return self.files

PREFERENCES = "brief-kept.json"
CHOICES = "brief-choices.json"

def choice_snapshot(base, rules):
    """Virtual data member for approval identity only. Never change the installed skill."""
    if not rules:
        return base
    data = dict(start="blank" if any(r.get("kind")=="start" for r in rules) else "public",
                choices=[[r["id"],r.get("kind","wording"),r["rule"]] for r in rules if r.get("kind")!="start"])
    data["labels"] = {r["id"]:r["label"] for r in rules if "label" in r}
    return {**base,"brief-choices.json":json.dumps(data,ensure_ascii=False,separators=(",",":")).encode()}

def preference_text(files):
    """Expose only verified, deduplicated rules to a frozen reader. Keep format 1 verbatim."""
    raw = files["SKILL.md"]
    if CHOICES not in files:
        return raw
    data = log.json_object(files[CHOICES])
    rules = dict.fromkeys(r for _,_,r in data["choices"])
    return raw + ("\n\nFrozen local choices. Start: "+data["start"]+"\n"+"\n".join(rules)).encode()

def _preference_files(path):
    """Rebuild a comparison in memory from the one approved record. No second installed skill."""
    try:
        if log.linked(path) or path.lstat().st_nlink!=1:
            raise ValueError()
        with log.file_in(path,"rb") as stream:
            raw = stream.read(1048577)
        record = log.json_object(raw)
        if (len(raw)>1048576 or record.get("storage")!="preferences" or type(record["format"]) is not int
                or record["format"] not in (1,2)
                or not isinstance(record["rules"],list) or os.path.lexists(path.parent/"brief")):
            raise ValueError()
        files = {name:value.encode() for name,value in record["base"].items()}
        if (files.keys()!={"SKILL.md", BRIEF_INTERFACE, *BUNDLED}
                or _sha256(files[BRIEF_INTERFACE]) not in BRIEF_INTERFACE_SHA256
                or any(_sha256(files[k]) not in bundled_hashes(k) for k in BUNDLED)):
            raise ValueError()
        ids = []
        modern = record["format"]==2
        if modern and (record["start"] not in ("blank","public")
                       or _sha256(files[PERSONAL]) not in {BUNDLED[PERSONAL],*EARLIER_PORTABLE_HELPERS}):
            raise ValueError()
        for item in record["rules"]:
            name,rule = item["id"],item["rule"]
            if name in ids or not isinstance(rule,str) or not isinstance(name,str):
                raise ValueError()
            if "provenance" in item or re.fullmatch(r"tip-[a-f0-9]{16}",name):
                if name!="tip-"+_rule_digest([item["provenance"],rule])[:16]:
                    raise ValueError()
            if (item.get("kind")=="start") != (name=="brief-start-blank") or modern and (
                    name=="brief-start-blank" or len(rule.splitlines())!=1 or not 0<len(rule)<=2048):
                raise ValueError()
            if not modern:
                files = increment(files,rule,name,"kept")
                if not files:
                    raise ValueError()
            ids.append(name)
        if modern:
            choices = record["rules"]
            if record["start"]=="blank":
                ids.insert(0,"brief-start-blank")
                choices = [{"kind":"start"}]+choices
            files = choice_snapshot(files,choices)
        if record["candidate"]!=files_sha256(files):
            raise ValueError()
        return _approved(path.parent,files,ids)
    except (ValueError,KeyError,AttributeError,TypeError,RecursionError,OSError):
        raise ConfigError("Cannot verify Brief's saved choices. Preserve the record and review it.") from None

def select_daily(root, environ, reported=None):
    """Select a comparison package. A known folder does not prove native activation."""
    home = log.data_dir(environ)
    private = home/"brief"
    try:
        if not os.path.lexists(private) and os.path.lexists(home/PREFERENCES):
            private = home/PREFERENCES
            saved = _preference_files(private)
        else:
            saved = _approved(home, brief_files(private)) if os.path.lexists(private) else {}
        saved_hash = files_sha256(saved) if saved else None
        folders = dict(installations(environ))
        copies = {}
        for name, folder in folders.items():
            try:
                copies[name] = manual_files(folder) if folder else {}
            except OSError:
                copies[name] = {}
        hashes = {name: files_sha256(files) if files else None for name, files in copies.items()}
        if reported is not None:
            folder = reported.expanduser().resolve(strict=True)
            return DailyBrief("specified", folder, manual_files(folder, specified=True), hashes, saved_hash)
        if saved:
            return DailyBrief("private", private, saved, hashes, saved_hash)
        if not folders:
            folder = root/"skills/brief"
            return DailyBrief("checkout", folder, manual_files(folder), hashes, None)
        if len(set(hashes.values())) != 1 or None in hashes.values():
            return DailyBrief("conflict", None, {}, hashes, None)
        # All paths represent exactly the same package.
        name = next(iter(folders))
        return DailyBrief(name, folders[name], copies[name], hashes, None)
    except (OSError, RuntimeError):
        raise ConfigError("Cannot read the selected Brief safely. Check the installation and approval.") from None

def daily_base(root, environ, reported=None):
    selected = select_daily(root, environ, reported)
    files = selected.require_files()
    if selected.private_sha256 and selected.private_sha256 != files_sha256(files):
        raise ConfigError("The specified folder differs from your saved comparison. Inspect both before changing rules.")
    return files

def _approved(home, files, ids=None):
    key = files_sha256(files)
    try:
        with log.file_in(home/f"brief-approved-{key}", "rb") as marker:
            name = marker.read().decode("ascii")
        if re.fullmatch(r"brief-evidence-[a-f0-9]{64}\.json", name):
            with log.file_in(home/name, "rb") as record:
                raw = record.read()
            proof = log.json_object(raw)
            if (files and name == f"brief-evidence-{_sha256(raw)}.json" and proof["candidate"] == key
                    and (ids is None or proof.get("kept")==ids and proof["next"]=="user kept" and proof["studies"]==[])
                    and proof["growth"]["daily"] is True and (proof["next"], [s["stage"] for s in proof["studies"]])
                    in (("maintainer review", ["test", "replication"]), ("user kept", []))):
                return files
    except (OSError, ValueError, KeyError, TypeError):
        pass
    raise ConfigError("Daily Brief or its approval changed. Preserve local edits and check the private evidence.")

def require_daily(root, environ, *allowed, reported=None):
    if not (base := daily_base(root, environ, reported)) or files_sha256(base) not in allowed:
        raise UsageError("Daily Brief has moved. Test this change against the current version.")
    return base

def adopt_daily(root, environ, files, receipt, evidence):
    """Publish the reviewed candidate, retaining the exact approval already on file."""
    key = receipt["candidate"]
    _publish_daily(root, environ, files, (receipt["baseline"], key), key, evidence)

def keep_daily(root, environ, previous, files, record, *, reported=None):
    """Personal rules never carry an experiment's evidence forward."""
    key = files_sha256(files)
    ids = [r["id"] for r in record["rules"]]
    if record.get("start")=="blank":
        ids.insert(0,"brief-start-blank")
    raw = json.dumps(dict(candidate=key, growth=dict(daily=True), next="user kept", studies=[],
                          kept=ids), sort_keys=True).encode()
    name = f"brief-evidence-{_sha256(raw)}.json"
    ConfigError.reject_if(not log.keep(log.data_dir(environ)/name,raw,True), "Private Brief evidence conflict.")
    _publish_daily(root, environ, files, (files_sha256(previous),), key, name, record, reported=reported)

def _publish_daily(root, environ, files, allowed, key, evidence, record=None, *, reported=None):
    """Stage private files under one lock. Never change the installed or shipped package."""
    home = log.data_dir(environ)
    with log.exclusive(home/"brief.lock"), tempfile.TemporaryDirectory(dir=home) as tmp:
        base = require_daily(root, environ, *allowed, reported=reported)
        assets = lambda bundle: {k:v for k,v in bundle.items() if k not in ("SKILL.md",CHOICES)}
        upgrade = assets(files)!=assets(base)
        if files_sha256(files)!=key or upgrade and (not record or assets(files)!=assets(manual_files(root/"skills/brief"))):
            raise ConfigError("The candidate or its manual interface changed.")
        pending, target, staged = Path(tmp)/"brief", home/"brief", Path(tmp)/"brief-kept.json"
        if record and record.get("storage")=="preferences":
            raw = json.dumps(record,ensure_ascii=False).encode()
            if (os.path.lexists(target) or len(raw)>1048576 or not log.keep(staged,raw,True)
                    or not log.keep(home/f"brief-approved-{key}", evidence.encode(), True)):
                raise ConfigError("Brief choices changed or cannot be verified. Review the selection again.")
            prior = home/PREFERENCES
            if record["format"]==2 and prior.exists():
                with log.file_in(prior,"rb") as stream:
                    old = stream.read(1048577)
                if log.json_object(old)["format"]==1:
                    ConfigError.reject_if(not log.keep(home/("brief-backup-"+_sha256(old)+".json"),old,True),
                                          "Cannot preserve original choices before migration.")
            os.replace(staged,home/staged.name)
            return
        if not os.path.lexists(target) and os.path.lexists(home/PREFERENCES):
            raise ConfigError("Preserve the user's selected techniques. A study cannot replace them.")
        if not keep_skill(pending, files, True) or record and not log.keep(staged,json.dumps(record).encode(),True):
            raise ConfigError("Private Brief conflict. Preserve the original files and evidence.")
        if not log.keep(home/f"brief-approved-{key}", evidence.encode(), True):
            ConfigError.reject_if(record is None, "Daily approval conflict. Preserve the original evidence.")
            _approved(home, files)
        exists = os.path.lexists(target)
        backup = Path(tmp)/"previous"
        if exists:
            ConfigError.reject_if(brief_files(target)!=base, "Daily Brief changed during approval.")
        if upgrade and exists:
            # A reviewed rebase may add the packaged helper and license to an older private copy.
            target.rename(backup)
            try:
                pending.rename(target)
                os.replace(staged, home/staged.name)
            except OSError:
                if target.exists():
                    target.rename(pending)
                backup.rename(target)
                raise ConfigError("Could not upgrade the private copy. Restored the previous Brief.") from None
            return
        if exists:
            ConfigError.reject_if(record and not log.keep(backup,base["SKILL.md"],True), "Cannot preserve previous Brief.")
            if files!=base:
                os.replace(pending/"SKILL.md", target/"SKILL.md")
        else:
            pending.rename(target)
        if record:
            try:
                os.replace(staged, home/staged.name)
            except OSError:
                os.replace(backup if exists else target, target/"SKILL.md" if exists else pending)
                raise ConfigError("Could not save the kept rules. Restored the previous Brief.") from None

def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def preference_snapshot(t):
    return t.get("spec")=="brief" and Path(t["path"]).name==PREFERENCES

def frozen_files(t):
    if preference_snapshot(t):
        files = _preference_files(Path(t["path"]))
        ConfigError.reject_if(files_sha256(files)!=t["sha256"],"The saved Brief choices changed after the preview.")
        return files
    return brief_files(Path(t["path"]))

def check_unchanged(t: dict) -> None:
    if t["kind"] in ("original", "clarified"):
        return
    if preference_snapshot(t):
        frozen_files(t)
        return
    path = Path(t["path"])
    now = (folder_sha256(path) if t["kind"] == "skill" and (path/"SKILL.md").is_file() else
           _sha256(path.read_bytes()) if t["kind"] in ("snippet","packet","system") and path.is_file() else None)
    if now != t["sha256"]:
        raise ConfigError(f"{t['spec']} has changed or gone since `briefbench init`, so trials would no longer "
                          "compare the same treatments. Start a new experiment with `briefbench init`.")

def templates_sha256() -> str:
    """Freeze the interview, rewrite and clarification templates, including skipped answers and turn limits."""
    sample = [{"q": "Q1?", "a": "A1"}, {"q": "Q2?", "a": ""}]
    parts = (QUESTIONS_REQUEST, REWRITE_REQUEST, json.dumps(QUESTIONS_SCHEMA, sort_keys=True), str(MAX_TURNS),
             INTERVIEW_REQUEST, json.dumps(INTERVIEW_SCHEMA, sort_keys=True),
             NOTHING_ASKED, _answers(sample), _answers([]), render({"kind": "clarified"}, "P", sample, None))
    return _sha256("\0".join(parts).encode())

def answer_request(prompt: str, facts: list[str], asked: list[str]) -> str:
    return ANSWER_REQUEST.format(prompt=prompt, facts="\n".join(f"{n}. {f}" for n, f in enumerate(facts, 1)),
                                 questions="\n".join(f"{n}. {q}" for n, q in enumerate(asked, 1)))

def stand_in_answers(reply: str, asked: list[str], facts: list[str]) -> list[tuple[str, list[int]]]:
    """Return answers with the fact numbers cited for each question, in question order."""
    try:
        rows = reply_fields(reply, "answers")["answers"]
        invalid_if(not isinstance(rows,list) or any(set(r)!={"facts"} or not isinstance(r["facts"],list) for r in rows))
        chosen = [sorted({n for n in item["facts"] if type(n) is int and 1 <= n <= len(facts)}) for item in rows]
    except (ValueError, KeyError, TypeError, RecursionError):
        chosen = None
    AgentError.reject_if(chosen is None or len(chosen) != len(asked), "the stand-in requester didn't answer each question. Check the saved JSON.")
    return [(" ".join(facts[n - 1] for n in numbers), numbers) for numbers in chosen]

def answers_sha256() -> str:
    """Freeze the stand-in request, schema and answer mapping on a sample."""
    facts, asked = ["F1.", "F2."], ["Q1?", "Q2?"]
    parts = (ANSWER_REQUEST, json.dumps(ANSWERS_SCHEMA, sort_keys=True), answer_request("P", facts, asked),
             json.dumps(stand_in_answers('{"answers": [{"facts": [2, 1]}, {"facts": [3]}]}', asked, facts)))
    return _sha256("\0".join(parts).encode())

def _skill_text(t: dict) -> str:
    if preference_snapshot(t):
        return preference_text(frozen_files(t)).decode().strip()
    return Path(t["path"], "SKILL.md").read_text(encoding="utf-8").strip()

def questions(t: dict, prompt: str, ask: Callable[[str], str], asked: list[dict] = ()) -> list[str]:
    """Ask for the skill's next questions given the prompt and earlier answers."""
    reply = ask(QUESTIONS_REQUEST.format(skill=_skill_text(t), prompt=prompt,
                                         answers=_answers(list(asked)) if asked else NOTHING_ASKED))
    try:
        found = reply_fields(reply, "questions")["questions"]
    except (ValueError, KeyError, TypeError, RecursionError):
        found = None
    if not isinstance(found, list) or not all(isinstance(q, str) for q in found):
        raise AgentError("the rewriter didn't return the skill's questions as the JSON asked for. Check its saved reply.")
    return [q.strip() for q in found if q.strip()]

def _answers(qa: list[dict]) -> str:
    return "\n".join(f"- {x['q']}\n  Answer: {x['a'] or '(skipped)'}" for x in qa) or "The skill asked no questions."

def render(t: dict, prompt: str, qa: list[dict], rewrite: Callable[[str], str]) -> str:
    """Build the worker prompt from the frozen treatment and the interview, retaining skipped questions."""
    if t["kind"] in ("original", "system"):
        return prompt
    require(t["kind"] != "packet", "A prompt packet requires a matching task file.")
    if t["kind"] == "snippet":
        return prompt + "\n\n" + Path(t["path"]).read_text(encoding="utf-8").strip() + "\n"
    if t["kind"] == "clarified":
        listed = "\n".join(f"Q: {x['q']}\nA: {x['a'].strip() or NOT_ANSWERED}" for x in qa)
        return prompt + "\n\n" + CLARIFIED.format(answers=listed) if qa else prompt
    reply = rewrite(REWRITE_REQUEST.format(skill=_skill_text(t), prompt=prompt, answers=_answers(qa)))
    found = _FENCED.search(reply)
    if not found or not found.group("body").strip():
        raise AgentError("the rewriter's reply had no brief in a fenced block. Check its saved output.")
    return found.group("body").rstrip() + "\n"
