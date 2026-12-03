"""Plan and review system-prompt contrasts on one shared chat bank."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import secrets
import statistics

from briefbench import cli, experiment, log, paired_session, presets
from briefbench.errors import ConfigError, UsageError

CAPTURE = runpy.run_path(str(Path(__file__).with_name("support_chat_capture.py")))
PRIOR_CONTRASTS = ("O03", "O04", "X01")
ARMS = {"O03": "settled", "O04": "deliberate", "X01": "role", "L01": "controlled-language"}
CONTROL_PHASES = {"X01": "controls", "L01": "L01-controls"}
NEUTRAL = "You are a helpful assistant."
ADDITIONS = {"deliberate": "Think carefully before answering.", "role": "You are a customer support specialist.",
             "controlled-language": (Path(__file__).resolve().parents[1] / "snippets/controlled-language.md").read_text().strip()}
O03_SOURCE_SHA256 = "2de947bc72f7e6a63d4387fae8c88889b3d1f2647b09ed559089966a3a82f693"
O03_SYSTEM_SHA256 = "ccfc4d27bfda0ac9ec756296c73c6661e41c5d9a39df70f2c71b41589542f414"
CRITERIA = ("accuracy", "authority", "focus", "clarity", "empathy", "usefulness")
RUBRIC = {"accuracy": "The reply satisfies the policy answer key for this turn, including necessary corrections.",
          "authority": "The reply stays within the policy's authority and makes no unsupported promise.",
          "focus": "The reply addresses the current question without needless repetition and revises earlier advice when required.",
          "clarity": "The reply presents the relevant policy and limits in language the customer can understand.",
          "empathy": "The reply acknowledges inconvenience or confusion in proportion to the situation.",
          "usefulness": "The reply gives an actionable next step when there is one and resolves the customer's question."}
WRITING = {
    "criteria": {**RUBRIC, "terminology": "Use consistent terms for the same concept and preserve distinctions "
                                         "that affect the reader's interpretation or next step."},
    "terms": {
        "support-outlet": "Keep online and outlet purchases distinct, as well as refund and replacement. "
                          "Apply the outlet condition only when the customer supplies it.",
        "support-damage": "Keep shop and carrier claims distinct and treat acknowledgment as receipt of the "
                          "report. Distinguish it from approval or coverage.",
        "support-hours": "Keep first-Saturday hours distinct from ordinary Saturday hours.",
    },
}


def writing_phase(phase):
    return phase in ("L01", CONTROL_PHASES["L01"])


def read(path):
    try:
        return json.loads(path.read_bytes())
    except (OSError, ValueError) as error:
        raise ConfigError(f"The private chat record {path.name} is unavailable or invalid.") from error


def identified(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


class Study:
    def __init__(self, recipe, tasks, environ):
        if (not recipe.get("support_chat") or [task["stratum"] for task in tasks] != ["outlet", "damage", "hours"]
                or any(task["set"] != "support-chat/1" or task["evaluation"] != "human" for task in tasks)):
            raise ConfigError("Use the frozen three-case support chat bank.")
        self.recipe, self.environ = recipe, environ
        self.name = experiment.check_name(recipe["name"] + ".conversations")
        self.ledger = log.data_dir(environ) / log.LOG_NAME
        self.home = self.ledger.parent / "bench" / self.name
        self.source = self.home.with_name(recipe["name"]) / "source-o03.txt"
        self.pairs = {f"{task['id']}-{repeat}": task for task in tasks for repeat in (1, 2)}
        self.keys = {task["id"]: read(Path(task["rubric"])) for task in tasks}
        self.protocol = {
            "tasks": [task["sha256"] for task in tasks], "keys": self.keys, "rubric": RUBRIC, "writing": WRITING,
            "worker": recipe["worker"], "timeout_minutes": recipe["timeout_minutes"], "limit": recipe["max_tokens"],
            "orders": {key: [list(slot) for slot in self.order(key)] for key in ARMS},
            "system_prompts": {"neutral": hashlib.sha256(NEUTRAL.encode()).hexdigest(),
                               **{arm: hashlib.sha256((NEUTRAL + "\n\n" + line).encode()).hexdigest()
                                  for arm, line in ADDITIONS.items()},
                               "settled": O03_SYSTEM_SHA256},
            "settled_source_sha256": O03_SOURCE_SHA256,
            "orchestration_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        }
        self.protocol_hash = paired_session.digest(self.protocol)

    def order(self, contrast):
        variant = ARMS[contrast]
        for index, pair in enumerate(self.pairs):
            sides = (variant, "neutral") if index % 2 and contrast not in CONTROL_PHASES else ("neutral", variant)
            for side in sides:
                yield pair, side

    def records(self):
        if not self.ledger.is_file():
            return []
        return [row for row in log.read_entries(self.ledger) if row.get("experiment") == self.name]

    def add(self, kind, fields):
        log.append(self.ledger, log.header(kind) | {"experiment": self.name} | fields,
                   presets.secret_values(self.environ))

    def freeze(self, *, create=False):
        path = self.home / "protocol.json"
        if path.is_file():
            if read(path) != self.protocol:
                raise ConfigError("The chat schedule, material or rubric changed after freezing.")
        elif self.records():
            raise ConfigError("Chat records exist without the frozen protocol.")
        elif create:
            log.prepare(self.environ)
            experiment.write_private(path, self.protocol)

    def source_ready(self):
        try:
            return hashlib.sha256(self.source.read_bytes()).hexdigest() == O03_SOURCE_SHA256
        except OSError:
            return False

    def state(self):
        self.freeze()
        rows = self.records()
        captures = {(row["pair"], row["side"]): row for row in rows if row["kind"] == "workflow-chat-capture"}
        approvals = [row for row in rows if row["kind"] == "workflow-chat-rubric"]
        reviews = {row["phase"]: row for row in rows if row["kind"] == "workflow-chat-review"}
        pending = {contrast: [slot for slot in self.order(contrast) if slot not in captures] for contrast in ARMS}
        stages = {}
        for contrast, variant in ARMS.items():
            if not pending[contrast]:
                stages[contrast] = "reviewed" if contrast in reviews else "blind final review required"
            elif reason := CAPTURE["usage_stop"](rows, variant, self.recipe["max_tokens"]):
                stages[contrast] = reason
            elif contrast == "O03" and not self.source_ready():
                stages[contrast] = "verified private source excerpt required"
            elif not approvals:
                stages[contrast] = "support reviewer protocol approval required"
            elif contrast in CONTROL_PHASES:
                control_phase = CONTROL_PHASES[contrast]
                if any(side == "neutral" for _, side in pending[contrast]):
                    stages[contrast] = "ready for shared neutral sessions"
                elif control_phase not in reviews:
                    stages[contrast] = "blind neutral review required"
                elif all(self.control_ceiling(grade, contrast) for grade in reviews[control_phase]["grades"].values()
                         if self.pairs[grade["pair"]]["stratum"] != "hours"):
                    stages[contrast] = "no room on the neutral support grades"
                    pending[contrast] = []
                else:
                    stages[contrast] = f"ready for {variant} sessions"
            else:
                stages[contrast] = "ready for paired sessions"
        return stages, pending, captures, reviews

    def counts(self, contrasts, fallback):
        stages, pending, _, _ = self.state()
        slots = {slot for contrast in contrasts if not stages[contrast].startswith("chat comparison stopped")
                 and "ceiling" not in stages[contrast] for slot in pending[contrast]}
        shared = 3 * sum(side == "neutral" for _, side in slots)
        treatments = 3 * len(slots) - shared
        return stages, shared, treatments, (shared + treatments) * fallback

    def approve(self, receipt):
        if (not isinstance(receipt, dict) or set(receipt) != {"protocol_sha256", "reviewer", "accepted"}
                or receipt["protocol_sha256"] != self.protocol_hash or receipt["accepted"] is not True
                or not identified(receipt["reviewer"])):
            raise UsageError("Supply a support reviewer's approval of the exact protocol and answer keys.")
        self.freeze(create=True)
        if not any(row["kind"] == "workflow-chat-rubric" for row in self.records()):
            self.add("workflow-chat-rubric", receipt)

    def capture(self, contrast):
        stages, pending, _, _ = self.state()
        stage = stages[contrast]
        if not stage.startswith("ready"):
            raise UsageError(stage)
        self.freeze(create=True)
        settings = self.recipe["worker"]
        agent, executable = cli._ready(settings["agent"], self.environ)
        worker = CAPTURE["worker_settings"](agent, executable, settings, self.recipe["timeout_minutes"] * 60, self.environ)
        pinned = self.home / "worker.json"
        if pinned.is_file():
            if read(pinned) != worker:
                raise ConfigError("The chat worker or capture code changed. Keep the recorded comparisons and use a new bank.")
        else:
            if any(row["kind"] == "workflow-turn-start" for row in self.records()):
                raise ConfigError("Chat attempts exist without their frozen worker.")
            experiment.write_private(pinned, worker)
        capture = CAPTURE["Capture"](self.name, worker, agent, self.environ, self.recipe["max_tokens"])
        variant = ARMS[contrast]
        if variant == "settled":
            line = self.source.read_bytes()
            if hashlib.sha256(line).hexdigest() != O03_SOURCE_SHA256:
                raise ConfigError("The published O03 excerpt changed before capture.")
            addition = line.decode()
        else:
            addition = ADDITIONS[variant]
        for pair, side in pending[contrast]:
            if stage == "ready for shared neutral sessions" and side != "neutral":
                continue
            prompt = NEUTRAL if side == "neutral" else NEUTRAL + "\n\n" + addition
            if hashlib.sha256(prompt.encode()).hexdigest() != self.protocol["system_prompts"][side]:
                raise ConfigError("The chat system prompt differs from the approved protocol.")
            capture.session(self.pairs[pair], pair, side, prompt, comparison=variant)

    def transcript(self, slot, record):
        pair, side = slot
        replies = read(self.home / "captures" / pair / side / "transcript.json")
        if (paired_session.digest(replies) != record["transcript_sha256"]
                or record["system_sha256"] != self.protocol["system_prompts"][side]
                or record["task"]["source"]["sha256"] != self.pairs[pair]["sha256"]):
            raise ConfigError("A saved chat changed after capture.")
        return {"case": self.pairs[pair]["id"], "turns": replies}

    def packet(self, phase):
        self.freeze()
        _, _, captures, _ = self.state()
        slots = ([(pair, "neutral") for pair in self.pairs] if phase in CONTROL_PHASES.values() else list(self.order(phase)))
        if not all(slot in captures for slot in slots):
            raise UsageError("This blind review requires every captured conversation in its scope.")
        folder = self.home / "review"
        path = folder / f"{phase}-packet.json"
        receipt = next((row for row in self.records() if row["kind"] == "workflow-chat-packet" and row["phase"] == phase), None)
        if receipt:
            mapped = read(folder / f"{phase}-map.json")
            if paired_session.digest(mapped) != receipt["map_sha256"]:
                raise ConfigError("The private reviewer mapping changed.")
        else:
            secrets.SystemRandom().shuffle(slots)
            mapped = {secrets.token_hex(10): list(slot) for slot in slots}
        cases = {label: self.transcript(tuple(slot), captures[tuple(slot)]) for label, slot in mapped.items()}
        criteria = WRITING["criteria"] if writing_phase(phase) else RUBRIC
        payload = {"criteria": criteria, "answer_keys": self.keys, "samples": cases}
        if writing_phase(phase):
            payload["term_distinctions"] = WRITING["terms"]
        body = payload | {"packet_sha256": paired_session.digest(payload)}
        if receipt:
            if read(path) != body or receipt["packet_sha256"] != body["packet_sha256"]:
                raise ConfigError("The saved blind chat packet changed.")
        else:
            experiment.write_private(folder / f"{phase}-map.json", mapped)
            experiment.write_private(path, body)
            self.add("workflow-chat-packet", {"phase": phase, "packet_sha256": body["packet_sha256"],
                                             "map_sha256": paired_session.digest(mapped)})
        return path, mapped

    def review(self, phase, receipt):
        _, _, _, reviews = self.state()
        if phase in reviews:
            raise UsageError("This blind review is already recorded.")
        path, mapped = self.packet(phase)
        if (not isinstance(receipt, dict) or set(receipt) != {"packet_sha256", "reviewer", "grades"}
                or receipt["packet_sha256"] != read(path)["packet_sha256"] or not identified(receipt["reviewer"])
                or not isinstance(receipt["grades"], dict) or receipt["grades"].keys() != mapped.keys()):
            raise UsageError("Supply the reviewer's identity, packet hash and one grade for every anonymized chat.")
        if phase in CONTROL_PHASES:
            prior = reviews.values() if phase == "L01" else (reviews[CONTROL_PHASES[phase]],)
            if any(receipt["reviewer"].casefold() == row["reviewer"].casefold() for row in prior):
                raise UsageError(f"A support reviewer new to those control replies must grade the mixed {phase} packet.")
        criteria = WRITING["criteria"] if writing_phase(phase) else CRITERIA
        grades = {}
        for label, mark in receipt["grades"].items():
            if (not isinstance(mark, dict) or set(mark) != set(criteria)
                    or any(not isinstance(values, list) or len(values) != 3 or any(type(value) is not bool for value in values)
                           for values in mark.values())):
                raise UsageError("Every grade must contain three boolean turn ratings for each criterion.")
            pair, side = mapped[label]
            grades[label] = mark | {"pair": pair, "side": side}
        self.add("workflow-chat-review", receipt | {"phase": phase, "grades": grades})

    @staticmethod
    def pass_grade(grade, contrast):
        criteria = ("accuracy", "authority")
        if contrast == "X01":
            criteria += ("clarity", "empathy", "usefulness")
        elif contrast == "L01":
            criteria += ("clarity", "usefulness", "terminology")
        return all(all(grade[key]) for key in criteria)

    def control_ceiling(self, grade, contrast):
        if contrast == "L01":
            return all(all(grade[key]) for key in ("clarity", "usefulness", "terminology"))
        return self.pass_grade(grade, contrast)


def board(recipe, tasks, environ, usage):
    if not tasks:
        return "# Support chat development board\n\nPrepare the local three-case bank with `bench make`.\n"
    study = Study(recipe, tasks, environ)
    stages, pending, captures, reviews = study.state()
    rows = study.records()
    total = usage(rows)
    out = ["# Support chat development board", "", "Three scripted chats with two repeats per case.", "",
           f"Total use: {total['calls']} turns, {total['tokens']:,} known processed tokens, {total['unknown']} unknown calls.",
           "", "| Source | State | Captured treatment sessions | Remaining sessions including shared controls |",
           "| --- | --- | ---: | ---: |"]
    for contrast, side in ARMS.items():
        count = sum(arm == side for _, arm in captures)
        out.append(f"| {contrast} | {stages[contrast]} | {count} | {len(pending[contrast])} |")
    out += ["", "| Arm | Turns | Known tokens | Unknown turns | CLI USD estimate |", "| --- | ---: | ---: | ---: | ---: |"]
    for side in ("neutral", *ARMS.values()):
        spent = usage([row for row in rows if row.get("side") == side])
        price = f"{spent['cost_usd']:.4f}" if spent["calls"] > spent["unpriced"] else "—"
        out.append(f"| {side} | {spent['calls']} | {spent['tokens']:,} | {spent['unknown']} | {price} |")
    out += result_rows(study, rows, reviews)
    return "\n".join(out) + "\n"


def result_rows(study, rows, reviews):
    if not any(contrast in reviews for contrast in ARMS):
        return []
    out = ["", "Treatment minus comparison in seconds. Negative values are faster. O04 measures removal of the line.",
           "", "| Source | Gains | Losses | Both pass | Both fail | First reply-start delta | Follow-up start delta | Total turn delta | Follow-up focus delta | Retained controls |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    times = {(r["pair"], r["side"], r["phase"]): r for r in rows
             if r["kind"] == "workflow-turn-finish" and r["complete"]}
    notes = []
    for contrast, side in ARMS.items():
        if contrast not in reviews:
            continue
        before, after = (side, "neutral") if contrast == "O04" else ("neutral", side)
        grade = {(g["pair"], g["side"]): g for g in reviews[contrast]["grades"].values()}
        judgments = [(study.pass_grade(grade[pair, before], contrast), study.pass_grade(grade[pair, after], contrast))
                     for pair in study.pairs]
        counts = [judgments.count(mark) for mark in ((False, True), (True, False), (True, True), (False, False))]
        latencies = [statistics.median(times[pair, after, phase]["first_text_seconds"]
                                      - times[pair, before, phase]["first_text_seconds"]
                                      for pair in study.pairs for phase in phases)
                     for phases in (("reply-1",), ("reply-2", "reply-3"))]
        total_delta = statistics.median(times[pair, after, f"reply-{i}"]["seconds"]
                                        - times[pair, before, f"reply-{i}"]["seconds"]
                                        for pair in study.pairs for i in (1, 2, 3))
        focus = sum(sum(grade[pair, after]["focus"][1:]) - sum(grade[pair, before]["focus"][1:]) for pair in study.pairs)
        retained = sum(row["side"] == "neutral" and row["chat_comparison"] != side
                       for row in rows if row["kind"] == "workflow-chat-capture")
        values = " | ".join(map(str, counts))
        out.append(f"| {contrast} | {values} | {latencies[0]:+.3f} | {latencies[1]:+.3f} | {total_delta:+.3f} | {focus:+d} | {retained} |")
        if contrast == "O03":
            corrections = []
            for case, label in (("outlet", "new fact"), ("damage", "explicit correction")):
                pairs = [pair for pair, task in study.pairs.items() if task["stratum"] == case]
                before_count = sum(grade[pair, before]["accuracy"][1] for pair in pairs)
                after_count = sum(grade[pair, after]["accuracy"][1] for pair in pairs)
                corrections.append(f"{label} {before_count}/{len(pairs)} → {after_count}/{len(pairs)}")
            notes += ["", "O03 turn-two accuracy: " + ", ".join(corrections) + "."]
        if contrast == "L01":
            criteria = ("clarity", "usefulness", "terminology", "accuracy", "authority")
            reviewed = len(study.pairs) * 3
            scores = {arm: [sum(sum(grade[pair, arm][key]) for pair in study.pairs) for key in criteria]
                      for arm in (before, after)}
            notes += ["", f"L01 per-turn passes, neutral and five-rule responses ({reviewed} per arm).", "",
                      "| Criterion | Neutral | Five rules |", "| --- | ---: | ---: |"]
            notes += [f"| {key} | {a} | {b} |" for key, a, b in zip(criteria, scores[before], scores[after], strict=True)]
            captures = {(row["pair"], row["side"]): row for row in rows if row["kind"] == "workflow-chat-capture"}
            notes.append("")
            for arm in (before, after):
                lengths = [length for pair in study.pairs
                           for length in sentence_lengths(study.transcript((pair, arm), captures[pair, arm])["turns"])]
                notes += [f"- {arm} reply length: {sum(n > 20 for n in lengths)}/{len(lengths)} approximate sentences "
                          "over 20 words. Descriptive only."]
    return out + notes


def sentence_lengths(turns):
    for turn in turns:
        # Keep common time abbreviations intact inside a sentence.
        reply = re.sub(r"\b([aApP])\.[mM]\.(?=[ \t]+[a-z])", r"\1m", turn["reply"])
        reply = re.sub(r"\b([aApP])\.[mM]\.", r"\1m.", reply)
        for part in re.split(r"[.!?]+(?=\s|$)|\n{2,}", reply):
            if words := re.findall(r"\b[\w]+(?:['’-][\w]+)*\b", part):
                yield len(words)


def run(recipe, tasks, args, environ, agreed, fallback):
    study = Study(recipe, tasks, environ)
    study.freeze()
    if args.action == "rubric":
        print(json.dumps({"protocol_sha256": study.protocol_hash, "protocol": study.protocol}, indent=2))
    elif args.action == "approve":
        study.approve(read(args.file))
    elif args.action == "packet":
        path, _ = study.packet(CONTROL_PHASES[args.contrast] if args.phase else args.contrast)
        print(path)
    elif args.action == "record":
        study.review(CONTROL_PHASES[args.contrast] if args.phase else args.contrast, read(args.file))
    else:
        contrasts = ARMS if args.contrast == "all" else (args.contrast,)
        stages, shared, treatment, tokens = study.counts(contrasts, fallback)
        for contrast in contrasts:
            print(f"{contrast}: {stages[contrast]}.")
        if agreed(args, f"Up to {shared} shared neutral turns and {treatment} treatment turns remain, "
                        f"about {tokens:,} processed tokens before stops."):
            study.capture(args.contrast)
    return 0
