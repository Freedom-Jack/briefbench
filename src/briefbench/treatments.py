"""Treatments: what the worker receives in each arm, and how the skill is run headless. Vendor-neutral."""
from __future__ import annotations

import hashlib
import json
import os
import re
from contextlib import ExitStack
from pathlib import Path
from typing import Callable, Mapping

from . import log
from .errors import AgentError, ConfigError, UsageError
from .presets import BRIEF_INTERFACE, BRIEF_INTERFACE_SHA256, SKILL_DIRS

_SKIPPED = {".git", "__pycache__", ".DS_Store"}
_VERSION = re.compile(r"^metadata:\s*\n(?:[ \t]+\S.*\n)*?[ \t]+version:\s*[\"']?([^\"'\n]+)", re.M)
_FENCED = re.compile(r"^[ \t]*(?P<fence>`{3,}|~{3,})[^\n]*\n(?P<body>.*?)^[ \t]*(?P=fence)[ \t]*$", re.M | re.S)
# The skill's interview, since 2026-11-19 (docs/build-plan.md, P3, step 5): the bench asks for the skill's questions
# in turns, each turn with the questions asked before and their answers, until the skill asks nothing more. A cap on
# turns is a safety stop, never a limit on questions. Until then it asked once and kept at most three.
MAX_TURNS = 10

_SKILL = "\n\n<skill>\n{skill}\n</skill>"
_PROMPT = "\n\n<prompt>\n{prompt}\n</prompt>"
_ANSWERS = "\n\n<answers>\n{answers}\n</answers>"
_QUESTIONS = "\n\n<questions>\n{questions}\n</questions>"
_FACTS_TEXT = "\n\n<facts>\n{facts}\n</facts>"

# The first headless call, once a turn: the questions the skill would ask next. Its reply is held to QUESTIONS_SCHEMA.
QUESTIONS_REQUEST = (
    "Follow the skill below for the requester's prompt, up to the point where it decides what to ask the "
    "requester next. This run is headless, so ask nothing and don't write the brief. The questions the skill has "
    "already asked, with the requester's answers, are below. Return the next questions the skill would ask, "
    'worded as you would put them to the requester, as JSON: {{"questions": ["...", "..."]}}, or {{"questions": '
    '[]}} when it would ask nothing more.'
    + _SKILL + _PROMPT + _ANSWERS)
NOTHING_ASKED = "No questions have been asked yet."
QUESTIONS_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["questions"],
                    "properties": {"questions": {"type": "array", "items": {"type": "string"}}}}

INTERVIEW_REQUEST = (
    "Follow the skill below for the requester's prompt. This is a headless interview. Return JSON with questions and brief:\n"
    "when the skill would ask the requester more questions, return those questions and an empty brief. Otherwise return\n"
    "an empty questions list and the finished brief's text (without a code fence). Answers arrive in subsequent messages;\n"
    "use only the answers given, and treat a skipped question as unanswered. Follow the skill's own conditions for asking."
    + _SKILL + _PROMPT)
INTERVIEW_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["questions", "brief"],
                    "properties": QUESTIONS_SCHEMA["properties"] | {"brief": {"type": "string"}}}

def interview(t: dict, prompt: str, asked: list[dict], ask: Callable[[str], str]) -> tuple[list[str], str]:
    request = ("The requester's answers:\n" + _answers(asked) if asked else
               INTERVIEW_REQUEST.format(skill=_skill_text(t), prompt=prompt))
    try:
        data = json.loads(ask(request))
        questions, brief = data["questions"], data["brief"]
        if (not isinstance(questions, list) or not all(isinstance(q, str) and q.strip() for q in questions)
                or not isinstance(brief, str) or bool(questions) == bool(brief.strip())):
            raise ValueError()
    except (ValueError, KeyError, TypeError):
        raise AgentError("the interview must return either questions or a finished brief; see its saved output.") from None
    return questions, brief.rstrip() + "\n" if brief.strip() else ""

# The second headless call: the brief, from the requester's answers to those questions.
REWRITE_REQUEST = (
    "Follow the skill below to write a brief for the requester's prompt. This run is headless: ask nothing. The "
    "skill's questions have already been put to the requester, and their answers are below. Use only those "
    'answers; a question marked as skipped got no answer. Return the brief in one fenced code block, as the skill '
    'says.'
    + _SKILL + _PROMPT + _ANSWERS)

# The stand-in requester, for task files (added 2026-11-10): it answers the skill's questions from the task's facts,
# which only it sees. It answers by choosing facts by number, so its reply can carry nothing but their own words; a
# question no fact answers is skipped, as when you skip it. Its reply is held to ANSWERS_SCHEMA.
ANSWER_REQUEST = (
    'You stand in for the person who wrote the prompt below. An assistant that will rewrite the prompt for '
    'another AI has asked them the questions below. You know only the numbered facts. For each question, give the '
    'numbers of the facts that answer it, as that person would answer it: only the facts that answer that '
    'question, and none when no fact does. Return JSON with one entry for each question, in order: {{"answers": '
    '[{{"facts": [2]}}, {{"facts": []}}]}}.'
    + _PROMPT + _FACTS_TEXT + _QUESTIONS)
_FACTS = {"type": "object", "additionalProperties": False, "required": ["facts"],
          "properties": {"facts": {"type": "array", "items": {"type": "integer"}}}}
ANSWERS_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["answers"],
                  "properties": {"answers": {"type": "array", "items": _FACTS}}}

# The clarified treatment: the original prompt, then the same questions and answers word for word, unrewritten.
# A skipped question is listed too, as the brief's rewriter also sees it, so both arms get the same information.
CLARIFIED = "Clarifying questions about this request, with my answers:\n{answers}\n"
NOT_ANSWERED = "(not answered)"

def parse(spec: str, environ: Mapping[str, str], base: Path) -> dict:
    """Freeze a treatment and resolve paths against base."""
    if spec in ("original", "clarified"):
        return {"spec": spec, "kind": spec, "path": None, "sha256": None, "version": None}
    if spec == "brief":
        home = environ.get("HOME") or os.path.expanduser("~")
        found = [p for p in (d.replace("~", home, 1) for d in SKILL_DIRS) if Path(p, "SKILL.md").is_file()]
        if not found:
            raise ConfigError(f"`brief` runs your installed brief skill, which isn't in {' or '.join(SKILL_DIRS)}. "
                              "Link or copy the skill folder there (a plugin install isn't read), or name its folder "
                              "with skill:<folder>.")
        return _skill(spec, Path(found[0]))
    kind, _, where = spec.partition(":")
    path = Path(base, os.path.expanduser(where)) if where else None
    if kind == "skill" and path:
        if not (path / "SKILL.md").is_file():
            raise UsageError(f"{spec}: there is no SKILL.md in {where}.")
        return _skill(spec, path)
    if kind in ("snippet", "packet", "system") and path:
        if not path.is_file():
            raise UsageError(f"{spec}: there is no file {where}.")
        path = path.resolve()
        data = path.read_bytes()
        if kind == "packet":
            packet_entries(data)
        if kind == "system":
            system_text(data)
        return {"spec": spec, "kind": kind, "path": str(path), "sha256": _sha256(data),
                "version": None}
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

def _packet(data):
    def unique(pairs):
        value = dict(pairs)
        if len(value) != len(pairs):
            raise ValueError("Repeated prompt packet key")
        return value

    try:
        record = json.loads(data, object_pairs_hook=unique)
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
    if _sha256(data) != treatment["sha256"]:
        raise ConfigError("The frozen prompt packet changed. Start a new experiment.")
    packet = _packet(data)
    entries = packet["tasks"]
    if not task or task["sha256"] not in entries:
        raise UsageError("The frozen prompt packet has no entry for this exact task.")
    text = entries[task["sha256"]]
    if not render:
        return text
    if packet["format"] == "prompt-packet/2":
        return text.strip() + "\n"
    return task["prompt"] + "\n\n" + text.rstrip() + "\n"

def check_pair(a: dict, b: dict) -> None:
    """`clarified` gets its questions from a skill treatment, so the other arm must be one."""
    for mine, other in ((a, b), (b, a)):
        if mine["kind"] == "clarified" and other["kind"] != "skill":
            raise UsageError("clarified adds the questions a skill asks, with your answers, to your prompt, so the "
                             "other arm must be brief or skill:<folder>.")

def _skill(spec: str, folder: Path) -> dict:
    folder = folder.resolve()
    found = _VERSION.search((folder / "SKILL.md").read_text(encoding="utf-8"))
    return {"spec": spec, "kind": "skill", "path": str(folder), "sha256": folder_sha256(folder),
            "version": found.group(1).strip() if found else None}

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

def brief_files(folder: Path) -> dict[str, bytes]:
    """Read only a standalone brief or the exact manual-invocation package layout."""
    skill, interface = folder/"SKILL.md", folder/BRIEF_INTERFACE
    if log.linked(folder) or not folder.is_dir() or log.linked(skill) or not skill.is_file():
        return {}
    names = {p.name for p in folder.iterdir()}
    files = {skill.name: skill.read_bytes()}
    if names == {skill.name, interface.parent.name}:
        if (log.linked(interface.parent) or not interface.parent.is_dir() or log.linked(interface)
                or not interface.is_file() or [p.name for p in interface.parent.iterdir()] != [interface.name]):
            return {}
        files[BRIEF_INTERFACE] = interface.read_bytes()
        if _sha256(files[BRIEF_INTERFACE]) != BRIEF_INTERFACE_SHA256:
            return {}
    elif names != {skill.name}:
        return {}
    return files if len(files[skill.name].splitlines()) <= 150 else {}

def keep_skill(folder, files, create):
    """Never complete or overwrite a partial review copy."""
    if not files or any(os.path.lexists(p/".git") for p in folder.resolve().parents):
        return False
    if create and not os.path.lexists(folder):
        folder.mkdir(mode=0o700)
        with ExitStack() as stack:
            log.pin(stack, folder)
            if BRIEF_INTERFACE in files:
                (folder/BRIEF_INTERFACE).parent.mkdir(mode=0o700)
            if not all(log.keep(folder/k, files[k], True) for k in ("SKILL.md", BRIEF_INTERFACE) if k in files):
                return False
    return brief_files(folder) == files

def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def check_unchanged(t: dict) -> None:
    if t["kind"] in ("original", "clarified"):
        return
    path = Path(t["path"])
    now = None
    if t["kind"] == "skill" and (path / "SKILL.md").is_file():
        now = folder_sha256(path)
    elif t["kind"] in ("snippet", "packet", "system") and path.is_file():
        now = _sha256(path.read_bytes())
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
        chosen = [sorted({n for n in item["facts"] if type(n) is int and 1 <= n <= len(facts)})
                  for item in json.loads(reply)["answers"]]
    except (ValueError, KeyError, TypeError):
        chosen = None
    if chosen is None or len(chosen) != len(asked):
        raise AgentError("the stand-in requester didn't answer each question as the JSON asked for; its reply is kept "
                         "in the trial's output folder.")
    return [(" ".join(facts[n - 1] for n in numbers), numbers) for numbers in chosen]

def answers_sha256() -> str:
    """Freeze the stand-in request, schema and answer mapping on a sample."""
    facts, asked = ["F1.", "F2."], ["Q1?", "Q2?"]
    parts = (ANSWER_REQUEST, json.dumps(ANSWERS_SCHEMA, sort_keys=True), answer_request("P", facts, asked),
             json.dumps(stand_in_answers('{"answers": [{"facts": [2, 1]}, {"facts": [3]}]}', asked, facts)))
    return _sha256("\0".join(parts).encode())

def _skill_text(t: dict) -> str:
    return Path(t["path"], "SKILL.md").read_text(encoding="utf-8").strip()

def questions(t: dict, prompt: str, ask: Callable[[str], str], asked: list[dict] = ()) -> list[str]:
    """Ask for the skill's next questions given the prompt and earlier answers."""
    reply = ask(QUESTIONS_REQUEST.format(skill=_skill_text(t), prompt=prompt,
                                         answers=_answers(list(asked)) if asked else NOTHING_ASKED))
    try:
        found = json.loads(reply)["questions"]
    except (ValueError, KeyError, TypeError):
        found = None
    if not isinstance(found, list) or not all(isinstance(q, str) for q in found):
        raise AgentError("the rewriter didn't return the skill's questions as the JSON asked for; its reply is kept "
                         "in the trial's output folder.")
    return [q.strip() for q in found if q.strip()]

def _answers(qa: list[dict]) -> str:
    return "\n".join(f"- {x['q']}\n  Answer: {x['a'] or '(skipped)'}" for x in qa) or "The skill asked no questions."

def render(t: dict, prompt: str, qa: list[dict], rewrite: Callable[[str], str]) -> str:
    """Build the worker prompt from the frozen treatment and the interview, retaining skipped questions."""
    if t["kind"] in ("original", "system"):
        return prompt
    if t["kind"] == "packet":
        raise UsageError("A prompt packet requires a matching task file.")
    if t["kind"] == "snippet":
        return prompt + "\n\n" + Path(t["path"]).read_text(encoding="utf-8").strip() + "\n"
    if t["kind"] == "clarified":
        listed = "\n".join(f"Q: {x['q']}\nA: {x['a'].strip() or NOT_ANSWERED}" for x in qa)
        return prompt + "\n\n" + CLARIFIED.format(answers=listed) if qa else prompt
    reply = rewrite(REWRITE_REQUEST.format(skill=_skill_text(t), prompt=prompt, answers=_answers(qa)))
    found = _FENCED.search(reply)
    if not found or not found.group("body").strip():
        raise AgentError("the rewriter's reply had no brief in a fenced block; its reply is kept in the trial's "
                         "output folder.")
    return found.group("body").rstrip() + "\n"
