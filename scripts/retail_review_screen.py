"""Capture retail reports on the subscription worker, then record blinded human grades."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat

from briefbench import cli, experiment, log, paired_session, presets, runner
from briefbench.errors import AgentError, ConfigError, UsageError
from briefbench.redact import scrub

ID = "supply-relevant-data"
REPORT_BYTES = 128 * 1024
LEGACY_REPORT_READER = "7d4777ce6fbd754560ebdc16de84b39c4855d5e31b5803b027aa9fcd4f945b60"
ROLE = "task-worker"
REWRITE_ROLE = "task-asker"  # The existing confined role with a structured output schema.
DETAIL = "../inputs/transactions.csv"
EXTRA = f"The transaction detail is also available as {DETAIL}."
CRITERIA = ("accuracy", "traceability", "limits", "action")
PHASES = ("controls", "treatment")
METHODS = "retail-methods"
WORKFLOWS = {"retail-detail", METHODS}
COMPARISONS = {
    "treatment": (ID, "R02", (), ""),
    "decisions": ("prioritize-retail-decisions", "R03", ("priority", "tradeoffs"),
                  "Identify the three decisions that need attention most urgently. For each, lay out "
                  "plausible directions and use the evidence to make the best case for and against each direction."),
    "methods": ("use-professional-analytic-methods", "R06", ("method_validity", "method_support"),
                "Use the same analytical instruments as a professional retail analyst. Run database queries "
                "and use a statistical method suited to the question when warranted. Use the results to "
                "investigate the request and support your conclusions."),
    "depth": ("depth-rewrite", "R11", ("depth", "proportion"), ""),
}
DEPTH_CRITERIA = {
    "quarterly": {"depth": "The report carries out a useful substantive investigation and gives a check independent of its assertions.",
                  "proportion": "The task remains the same quarterly decision memo and the depth helps the requested conclusion."},
    "routine": {"depth": "The two values and their basis can be checked against the supplied information.",
                "proportion": "The report is proportional to the signed-totals request and avoids expanding its scope."},
}
FIDELITY = {"deliverable": "Preserves the original deliverable, periods, measures, constraints and aggregate reporting scope.",
            "equal_information": "Supplies no additional facts, computed answers or permissions. Named inputs are already available to both arms."}
REWRITE_FIELDS = ("professional_step", "source_material", "methods", "outside_check", "request")
REWRITE_SCHEMA = {"type": "object", "properties": {key: {"type": "string"} for key in REWRITE_FIELDS},
                  "required": list(REWRITE_FIELDS), "additionalProperties": False}
REWRITE_INSTRUCTION = (
    "Prepare a deeper version of the request below while keeping its deliverable and scope. Identify what a skilled "
    "practitioner would do that the request leaves out, the least processed relevant material they can use here, "
    "the practical methods and tools, and an independent way to verify the result. Then write the exact revised request "
    "for a fresh worker. Preserve the original reporting and access limits and the named files. Use only available "
    "information. Return your four observations and the revised request as the supplied JSON fields.")
METHOD_CRITERIA = {
    "quarterly": {
        "priority": "Orders material, actionable decisions by urgency and importance supported by the observed changes and uncertainty.",
        "tradeoffs": "Gives genuinely different options and grounded arguments for and against them. Reflects meaningful uncertainty.",
        "method_validity": "Uses a defensible unit of analysis and handles signed cancellations and missing identifiers appropriately for each quantity.",
        "method_support": "The analytical method supports the conclusions. It addresses relevant uncertainty, incomplete coverage and limits on causal inference.",
    },
    "routine": {
        "priority": "Reports the two requested values without inventing urgency or decisions the evidence does not support.",
        "tradeoffs": "Keeps the interpretation proportional to the simple check and avoids fabricated tradeoffs.",
        "method_validity": "Computes the signed values at the stated unit without changing coverage or treating missing identifiers as cancellations.",
        "method_support": "Uses a method proportional to the requested check without adding unsupported precision or inference.",
    },
}


def read(path):
    try:
        return json.loads(path.read_bytes())
    except (OSError, ValueError) as error:
        raise ConfigError("A saved retail review file is unavailable or invalid.") from error


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class Study:
    def __init__(self, recipe, cases, environ, worker):
        if len(cases) != 2 or {task["stratum"] for task in cases} != {"quarterly", "routine"} or any(
                task["evaluation"] != "human" or task["set"] != "retail-review/1" for task in cases):
            raise ConfigError("The retail screen needs its frozen quarterly and routine tasks.")
        self.methods = recipe.get("human_review") == METHODS
        self.depth = self.methods and bool(recipe.get("depth_rewrite"))
        self.phases = ("controls", "decisions", "methods") if self.methods else PHASES
        self.review_phases = ("controls", "final")
        if self.depth:
            self.phases += ("depth",)
            self.review_phases += ("depth-final",)
        self.name = experiment.check_name(f"{recipe['name']}.{'shared-analysis' if self.methods else ID}")
        self.cases, self.env, self.worker, self.limit = cases, environ, worker, recipe["max_tokens"]
        self.secrets = presets.secret_values(environ)
        self.ledger = log.data_dir(environ) / log.LOG_NAME
        self.home = self.ledger.parent / "bench" / recipe["name"] / "human"
        self.rubric = {task["id"]: read(Path(task["rubric"])) for task in cases}
        self.criteria = CRITERIA
        self.guess_key = "guessed_detail"
        if self.methods:
            self.criteria += COMPARISONS["decisions"][2] + COMPARISONS["methods"][2]
            self.guess_key = "guessed_instruction"
            for task in cases:
                criteria = METHOD_CRITERIA[task["stratum"]]
                if self.depth:
                    criteria = criteria | DEPTH_CRITERIA[task["stratum"]]
                    self.rubric[task["id"]]["rewrite_fidelity"] = FIDELITY
                self.rubric[task["id"]]["comparison_criteria"] = criteria
        if self.depth:
            self.criteria += COMPARISONS["depth"][2]
        self.rubric_hash = paired_session.digest(self.rubric)
        self.identity = {"experiment": self.name, "worker": worker, "limit": self.limit,
                         "tasks": [task["sha256"] for task in cases], "rubric_sha256": self.rubric_hash,
                         "launcher_sha256": file_digest(Path(__file__))}

    def records(self):
        return [r for r in log.read_entries(self.ledger) if r.get("experiment") == self.name] if self.ledger.exists() else []

    def freeze(self, *, create=False):
        path = self.home / "study.json"
        if path.exists():
            if read(path) != self.identity:
                raise ConfigError("The retail review study differs from its frozen worker, tasks or rubric.")
        elif self.records():
            raise ConfigError("Retail review usage exists without its frozen study.")
        elif create:
            log.prepare(self.env)
            experiment.write_private(path, self.identity)

    def add(self, kind, data):
        row = log.header(kind) | {"experiment": self.name} | data
        log.append(self.ledger, row, self.secrets)
        return row["id"]

    def slots(self, phase):
        sides = ("a1", "a2") if phase == "controls" else ("b",)
        suffix = phase if phase in ("decisions", "methods", "depth", "rewrites") else ""
        return {f"{task['id']}-{suffix or side}": (task, side) for task in self.cases for side in sides}

    def passes(self, grade, phase):
        return all(grade[k] for k in CRITERIA + COMPARISONS[phase][2])

    def final_slots(self, state):
        """Mix completed treatments with the shared controls in a single final packet."""
        captures = state["captures"]
        report_phases = [phase for phase in self.phases[1:] if phase != "depth"]
        if any(stage in {"Ready for treatment workers", "Awaiting private control tool audit"}
               for phase, stage in state["stages"].items() if phase != "depth"):
            return {}
        complete = [phase for phase in report_phases if self.slots(phase).keys() <= captures.keys()]
        if not complete:
            return {}
        return self.slots("controls") | {pair: slot for phase in complete for pair, slot in self.slots(phase).items()}

    def state(self):
        self.freeze()
        source = {task["id"] for task in self.cases if task["stratum"] == "quarterly"}
        rows = self.records()
        caps = {r["pair"]: r for r in rows if r["kind"] == "workflow-report"}
        rewrites = {r["pair"]: r for r in rows if r["kind"] == "workflow-depth-rewrite"}
        fidelity = next((r for r in rows if r["kind"] == "workflow-depth-fidelity"), None)
        grades = {r["phase"]: r["grades"] for r in rows if r["kind"] in ("workflow-human-review", "workflow-model-review")}
        audits = {r["phase"]: r["observations"] for r in rows if r["kind"] == "workflow-tool-audit"}
        approved = any(r["kind"] == "workflow-rubric-review" and r["rubric_sha256"] == self.rubric_hash for r in rows)
        pending = {phase: set(self.slots(phase)) - caps.keys() for phase in self.phases}
        if self.depth:
            pending["rewrites"] = self.slots("rewrites").keys() - rewrites.keys()
            if fidelity:
                rejected = {task for task, mark in fidelity["grades"].items() if not all(mark[k] for k in FIDELITY)}
                pending["depth"].difference_update(pair for pair, (task, _) in self.slots("depth").items()
                                                   if task["id"] in rejected)
        source_pairs = {pair for pair, (task, _) in self.slots("controls").items() if task["id"] in source}
        stages = {}
        for phase in self.phases[1:]:
            ceiling = "controls" in grades and all(self.passes(grades["controls"][pair], phase) for pair in source_pairs)
            if phase == "methods" and "controls" in audits:
                ceiling = ceiling and all(audits["controls"][pair]["database"] and audits["controls"][pair]["statistics"]
                                          for pair in source_pairs)
            relevant = [r for r in rows if r.get("phase") in ("controls", phase)]
            stage = self.stage(phase, relevant, caps | rewrites, grades, audits, pending, approved, ceiling)
            if phase == "depth" and not stage.startswith(("No room", "Stopped")):
                stage = self.depth_stage(stage, pending, fidelity, grades, caps)
            if stage.startswith("No room"):
                pending[phase].clear()
                if phase == "depth":
                    pending["rewrites"].clear()
            stages[phase] = stage
        return {"stage": next(iter(stages.values())), "stages": stages, "pending": pending,
                "captures": caps, "grades": grades, "audits": audits, "rewrites": rewrites, "fidelity": fidelity}

    def depth_stage(self, stage, pending, fidelity, grades, captures):
        if stage in {"Ready for treatment workers", "Awaiting blinded treatment grades"}:
            if pending["rewrites"]:
                return "Ready for rewrite workers"
            if fidelity is None:
                return "Awaiting human rewrite fidelity review"
            if not pending["depth"]:
                if not (self.slots("depth").keys() & captures.keys()):
                    return "Fidelity review complete. No eligible rewritten requests"
                if "depth-final" in grades:
                    return "Human review complete"
        return stage

    def stage(self, phase, rows, caps, grades, audits, pending, approved, ceiling):
        calls = log.workflow_calls(rows)
        if any(c.get("tokens") is None for c in calls):
            return "Stopped for unknown worker usage"
        if any(r["kind"] == "workflow-turn-start" and r["pair"] not in caps for r in rows):
            return "Stopped after an incomplete worker attempt"
        if phase == "methods" and "controls" in grades and "controls" not in audits:
            return "Awaiting private control tool audit"
        if ceiling:
            return "No room on the human source-task grades"
        if self.slots(phase).keys() <= grades.get("final", {}).keys():
            return ("Awaiting private treatment tool audit" if phase == "methods" and phase not in audits
                    else "Human review complete")
        if sum(c["tokens"] for c in calls) >= self.limit and (pending["controls"] or pending[phase]
                or (phase == "depth" and pending["rewrites"])):
            return "Stopped at the comparison token ceiling"
        if not approved:
            return "Awaiting a retail reviewer's rubric approval"
        if pending["controls"]:
            return "Ready for control workers"
        if "controls" not in grades:
            return "Awaiting blinded control grades"
        if pending[phase]:
            return "Ready for treatment workers"
        return "Awaiting blinded treatment grades"

    def approve_rubric(self, receipt):
        if (not isinstance(receipt, dict) or set(receipt) != {"rubric_sha256", "reviewer", "accepted"}
                or receipt["rubric_sha256"] != self.rubric_hash or receipt["accepted"] is not True
                or not identified(receipt["reviewer"])):
            raise UsageError("Supply a real reader's approval of this exact frozen rubric.")
        self.freeze(create=True)
        if not any(r["kind"] == "workflow-rubric-review" for r in self.records()):
            self.add("workflow-rubric-review", receipt)

    def capture(self, phase, factory, target=None):
        self.freeze(create=True)
        target = target or (self.phases[1] if phase == "controls" else phase)
        for pair, (task, side) in self.slots(phase).items():
            state = self.state()
            stage = state["stages"][target]
            if stage.startswith("Stopped"):
                raise AgentError(stage)
            if stage != f"Ready for {'control' if phase == 'controls' else 'treatment'} workers":
                return
            if pair not in state["pending"][phase]:
                continue
            scope = {"pair": pair, "side": side[0], "phase": phase,
                     "task": {"source": {k: task[k] for k in ("id", "set", "sha256", "stratum")}}}
            folder = self.home / "captures" / pair
            addition = COMPARISONS[phase][3] if phase != "controls" else ""
            handoff = {}
            if phase == "depth":
                approved = self.saved_rewrite(task, state["rewrites"])
                handoff = {"request": approved["request"]}
            with factory(task, self.methods or side == "b", folder, addition=addition, **handoff) as work:
                start = self.add("workflow-turn-start", scope | {"prompt_sha256": work["prompt_sha256"]})
                done, reply = work["run"]()
                self.add("workflow-turn-finish", scope | {
                    "start": start, "seconds": done.seconds, "tokens": reply.tokens, "usage": reply.usage,
                    "cost_usd": reply.cost_usd, "model": reply.model, "exit_code": done.code,
                    "worker_error": bool(reply.error)})
                if reply.error or done.code not in (0, None) or type(reply.tokens) is not int or reply.tokens <= 0:
                    raise AgentError("Retail report capture stopped during the worker attempt.")
                if phase == "depth" and done.code != 0:
                    raise AgentError("The rewritten request did not complete in the fresh worker.")
                text = report_text(work["workspace"], self.secrets)
                if runner.changed(work["workspace"], task["protected"]):
                    raise AgentError("A worker changed the protected retail summaries.")
                if input_file := work.get("input"):
                    if file_digest(input_file) != work["input_sha256"]:
                        raise AgentError("The staged transaction detail changed during capture.")
                document = {"report": text}
                experiment.write_private(folder / "report.json", document)
                self.add("workflow-report", scope | {"report_sha256": paired_session.digest(document),
                                                    "input_sha256": work.get("input_sha256"),
                                                    "prompt_sha256": work["prompt_sha256"],
                                                    "transcript_sha256": file_digest(folder / "worker.out"),
                                                    "submitted": text is not None,
                                                    "timed_out": done.code is None})

    def saved_rewrite(self, task, records):
        slot = f"{task['id']}-rewrites"
        artifact = read(self.home / "captures" / slot / "rewrite.json")
        if paired_session.digest(artifact) != records[slot]["rewrite_sha256"]:
            raise ConfigError("The saved retail rewrite changed after capture.")
        return artifact

    def rewrite(self, factory):
        for pair, (task, _) in self.slots("rewrites").items():
            state = self.state()
            if state["stages"]["depth"] != "Ready for rewrite workers":
                break
            if pair not in state["pending"]["rewrites"]:
                continue
            scope = {"phase": "depth", "pair": pair, "side": "b",
                     "task": {"source": {k: task[k] for k in ("id", "set", "sha256", "stratum")}}}
            folder = self.home / "captures" / pair
            prompt = f"{REWRITE_INSTRUCTION}\n\nOriginal request\n{task['prompt']}\n\n{EXTRA}"
            with factory(task, False, folder, request=prompt, schema=REWRITE_SCHEMA) as work:
                start = self.add("workflow-turn-start", scope | {"prompt_sha256": work["prompt_sha256"]})
                done, reply = work["run"]()
                self.add("workflow-turn-finish", scope | {"start": start, "seconds": done.seconds, "tokens": reply.tokens,
                         "usage": reply.usage, "cost_usd": reply.cost_usd, "model": reply.model,
                         "exit_code": done.code, "worker_error": bool(reply.error)})
                if reply.error or done.code != 0 or type(reply.tokens) is not int or reply.tokens <= 0:
                    raise AgentError("The retail rewrite stopped without a successful, metered result.")
                if runner.changed(work["workspace"]):
                    raise AgentError("The read-only rewriter changed the retail starter.")
                result = rewrite_response(reply.text, self.secrets)
                experiment.write_private(folder / "rewrite.json", result)
                self.add("workflow-depth-rewrite", scope | {"rewrite_sha256": paired_session.digest(result),
                         "request_sha256": hashlib.sha256(result["request"].encode()).hexdigest(),
                         "transcript_sha256": file_digest(folder / "worker.out")})

    def fidelity_packet(self):
        if not self.depth:
            raise UsageError("Choose the retail bank with the prepared depth rewrite.")
        state = self.state()
        if self.slots("rewrites").keys() != state["rewrites"].keys():
            raise UsageError("The fidelity packet needs both metered rewrites.")
        contents = {"criteria": FIDELITY, "tasks": {
            task["id"]: {"original": task["prompt"] + "\n\n" + EXTRA,
                         "rewrite": self.saved_rewrite(task, state["rewrites"])} for task in self.cases}}
        body = {"packet_sha256": paired_session.digest(contents), **contents}
        path = self.home / "review" / "rewrite-fidelity.json"
        if path.is_file():
            if read(path) != body:
                raise ConfigError("The saved retail fidelity packet changed.")
        else:
            experiment.write_private(path, body)
        return path

    def record_fidelity(self, receipt):
        if self.state()["stages"].get("depth") != "Awaiting human rewrite fidelity review":
            raise UsageError("No depth rewrite fidelity decision is pending.")
        packet = read(self.fidelity_packet())
        if (not isinstance(receipt, dict) or set(receipt) != {"packet_sha256", "reviewer", "grades"}
                or receipt["packet_sha256"] != packet["packet_sha256"] or not identified(receipt["reviewer"])
                or not isinstance(receipt["grades"], dict) or receipt["grades"].keys() != packet["tasks"].keys()):
            raise UsageError("Use the exact fidelity packet and a real reviewer's grades for both rewrites.")
        for mark in receipt["grades"].values():
            if (not isinstance(mark, dict) or set(mark) != {*FIDELITY, "reason"}
                    or not all(type(mark[key]) is bool for key in FIDELITY)
                    or not isinstance(mark["reason"], str) or not mark["reason"].strip()):
                raise UsageError("Supply both fidelity checks and a reason for each rewrite.")
        self.add("workflow-depth-fidelity", receipt)

    def packet(self, selected=None):
        state = self.state()
        for phase in (selected,) if selected else self.review_phases:
            slots = self.packet_slots(phase, state)
            if slots and phase not in state["grades"] and slots.keys() <= state["captures"].keys():
                break
        else:
            raise UsageError("There are no completed and ungraded retail reports ready for blind review.")
        if saved := self.open_packet(phase, slots):
            return saved[0]
        pairs = list(slots)
        secrets.SystemRandom().shuffle(pairs)
        links, reports = {}, []
        for pair in pairs:
            task, _side = slots[pair]
            record = state["captures"][pair]
            document = read(self.home / "captures" / pair / "report.json")
            if paired_session.digest(document) != record["report_sha256"]:
                raise ConfigError("A captured retail report differs from the saved worker result.")
            label = secrets.token_hex(8)
            links[label] = pair
            reports.append({"label": label, "task": task["id"], "report": document["report"]})
        rubric = self.rubric
        if self.depth and phase != "controls":
            rubric = {task: {k: v for k, v in details.items() if k != "rewrite_fidelity"} for task, details in self.rubric.items()}
            for details in rubric.values():
                details["comparison_criteria"] = {k: v for k, v in details["comparison_criteria"].items()
                                                  if k in self.criteria_for(phase)}
        packet = {"rubric": rubric, "reports": reports}
        packet_id = secrets.token_hex(12)
        body = {"format": "retail-blind-review/1", "packet_sha256": paired_session.digest(packet), **packet}
        path = self.home / "review" / f"{packet_id}.json"
        experiment.write_private(path, body)
        self.add("workflow-review-packet", {"phase": phase, "packet_id": packet_id,
                                           "packet_sha256": body["packet_sha256"], "links": links})
        return path

    def packet_slots(self, phase, state):
        if phase == "depth-final":
            stage = state["stages"].get("depth", "")
            if stage not in ("Awaiting blinded treatment grades", "Human review complete") and not stage.startswith("Stopped"):
                return {}
            executed = {pair: data for pair, data in self.slots("depth").items() if pair in state["captures"]}
            compared = {task["id"] for task, _ in executed.values()}
            return executed | {pair: data for pair, data in self.slots("controls").items() if data[0]["id"] in compared}
        return self.final_slots(state) if phase == "final" else self.slots(phase)

    def open_packet(self, phase, slots):
        row = next((r for r in self.records() if r["kind"] == "workflow-review-packet" and r["phase"] == phase), None)
        if row is None:
            return None
        path = self.home / "review" / f"{row['packet_id']}.json"
        body = read(path)
        packet = {k: body[k] for k in ("rubric", "reports")}
        if (paired_session.digest(packet) != row["packet_sha256"] or body["packet_sha256"] != row["packet_sha256"]
                or {x["label"] for x in packet["reports"]} != row["links"].keys()
                or set(row["links"].values()) != slots.keys()):
            raise ConfigError("The saved blind packet differs from its frozen reports or assignment map.")
        return path, row

    def review(self, receipt):
        state = self.state()
        for phase in self.review_phases:
            saved = self.open_packet(phase, self.packet_slots(phase, state))
            if not saved or not isinstance(receipt, dict) or receipt.get("packet_sha256") != saved[1]["packet_sha256"]:
                continue
            row = saved[1]
            grades = receipt.get("grades")
            if (set(receipt) != {"packet_sha256", "reviewer", "grades"} or not identified(receipt["reviewer"])
                    or not isinstance(grades, dict) or grades.keys() != row["links"].keys()
                    or not all(self.valid_grade(grade, phase) for grade in grades.values())):
                raise UsageError("Supply each blinded report's grades, rationale and optional assignment guess.")
            if phase != "controls" and self.previously_exposed(phase, receipt["reviewer"]):
                raise UsageError("The final reviewer must be independent of the control-only grading, rewrite review and other final packets.")
            mapped = {pair: grades[label] for label, pair in row["links"].items()}
            if any(not state["captures"][pair]["submitted"] and any(grade[k] for k in self.criteria_for(phase))
                   for pair, grade in mapped.items()):
                raise UsageError("A missing report cannot satisfy a rubric criterion.")
            if phase in state["grades"]:
                if mapped == state["grades"][phase]:
                    return
                raise UsageError("The saved human grades are immutable.")
            self.add("workflow-model-review" if receipt["reviewer"].startswith("ai:") else "workflow-human-review",
                     {"phase": phase, "packet_sha256": row["packet_sha256"],
                                              "reviewer": receipt["reviewer"], "grades": mapped})
            return
        raise UsageError("The grades do not name a saved blind review packet.")

    def previously_exposed(self, phase, reviewer):
        identity = reviewer.strip().casefold()
        for row in self.records():
            if row["kind"] in ("workflow-human-review", "workflow-model-review") and row["phase"] != phase and row["reviewer"].strip().casefold() == identity:
                return True
            if row["kind"] == "workflow-tool-audit" and row["phase"] == "controls" and row["auditor"].strip().casefold() == identity:
                return True
            if phase == "depth-final" and row["kind"] == "workflow-depth-fidelity" and row["reviewer"].strip().casefold() == identity:
                return True
        return False

    def criteria_for(self, phase):
        depth = COMPARISONS["depth"][2]
        if phase == "depth-final":
            return CRITERIA + depth
        if phase == "final" and self.depth:
            return tuple(key for key in self.criteria if key not in depth)
        return self.criteria

    def valid_grade(self, value, phase):
        keys = self.criteria_for(phase)
        if (not isinstance(value, dict) or set(value) != {*keys, "reason", self.guess_key}
                or not all(type(value[k]) is bool for k in keys) or not isinstance(value["reason"], str)
                or not value["reason"].strip()):
            return False
        guess = value[self.guess_key]
        allowed = ("plain", "R11") if phase == "depth-final" else ("plain", "R03", "R06")
        return guess is None or (guess in allowed if self.methods else type(guess) is bool)

    def tool_audit(self, receipt=None):
        state = self.state()
        grades = state["grades"]
        phase = next((phase for phase in ("controls", "methods") if phase not in state["audits"]
                      and self.slots(phase).keys() <= grades.get("controls" if phase == "controls" else "final", {}).keys()), None)
        if not self.methods or phase is None:
            raise UsageError("No locked R06 report grades are waiting for a private tool audit.")
        transcripts = {}
        for pair in self.slots(phase):
            path = self.home / "captures" / pair / "worker.out"
            checksum = state["captures"][pair]["transcript_sha256"]
            if not path.is_file() or file_digest(path) != checksum:
                raise ConfigError("A saved worker action transcript differs from the capture receipt.")
            transcripts[pair] = {"path": str(path), "sha256": checksum}
        if receipt is None:
            return {"phase": phase, "transcripts": transcripts}
        if (not isinstance(receipt, dict) or set(receipt) != {"phase", "auditor", "observations"}
                or receipt["phase"] != phase or not identified(receipt["auditor"])
                or not isinstance(receipt["observations"], dict) or receipt["observations"].keys() != transcripts.keys()):
            raise UsageError("Supply a private audit observation for every listed R06 transcript.")
        for pair, row in receipt["observations"].items():
            if (not isinstance(row, dict) or set(row) != {"sha256", "database", "statistics", "reason"}
                    or row["sha256"] != transcripts[pair]["sha256"] or type(row["database"]) is not bool
                    or type(row["statistics"]) is not bool or not isinstance(row["reason"], str)
                    or not row["reason"].strip()):
                raise UsageError("Each observation needs the matching transcript digest and grounded tool findings.")
        self.add("workflow-tool-audit", receipt)


def identified(value):
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value and len(value) <= 160


def rewrite_response(text, secrets_to_scrub):
    try:
        result = json.loads(text)
    except (TypeError, ValueError) as error:
        raise AgentError("The retail rewriter returned invalid structured output.") from error
    if (not isinstance(result, dict) or set(result) != set(REWRITE_FIELDS)
            or not all(isinstance(value, str) and value.strip() and len(value.encode()) <= 8192
                       and scrub(value, secrets_to_scrub) == value and not re.search(r"\b[0-9a-fA-F]{64}\b", value)
                       for value in result.values())):
        raise AgentError("The retail rewrite has missing fields, oversized text or a protected value.")
    return result


def report_text(work, secrets_to_scrub):
    directory = os.open(work, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
    try:
        fd = os.open("report.md", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise AgentError("Cannot safely open the retail report.") from exc
    finally:
        os.close(directory)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > REPORT_BYTES:
            raise AgentError("The retail report must be a regular file within the 128 KiB capture limit.")
        raw = stream.read(REPORT_BYTES + 1)
        if len(raw) > REPORT_BYTES:
            raise AgentError("The retail report exceeded the 128 KiB capture limit.")
    try:
        text = raw.decode().strip()
    except UnicodeError as exc:
        raise AgentError("The retail report is not valid UTF-8.") from exc
    if scrub(text, secrets_to_scrub) != text:
        raise AgentError("The retail report contained a protected value.")
    if re.search(r"\b[0-9a-fA-F]{64}\b|\b2011-0[4-9]-\d\d[ T]\d\d:\d\d:\d\d\s*,", text):
        raise AgentError("The retail report appears to include a transaction identifier or source row.")
    return text.replace(DETAIL, "the transaction extract").replace(str(work), "the working folder") or None


def worker_settings(recipe, env):
    name, model, effort = (recipe["worker"][k] for k in ("agent", "model", "effort"))
    agent = presets.AGENTS.get(name)
    if not model or not effort or not agent or not agent.readonly_worker_inputs or not (executable := agent.find()):
        raise ConfigError("The retail screen needs an installed confined worker with read-only inputs and explicit settings.")
    version = cli._version(executable, env)
    if not version:
        raise ConfigError("The retail screen could not establish the worker CLI version.")
    worker = {"agent": name, "model": model, "effort": effort, "timeout_s": recipe["timeout_minutes"] * 60,
              "version": version, "argv": cli._template(agent, executable, ROLE, model, effort)}
    if recipe.get("depth_rewrite"):
        if REWRITE_ROLE not in agent.roles:
            raise ConfigError("R11 needs a separate read-only rewriter with structured output.")
        worker["rewriter_argv"] = cli._template(agent, executable, REWRITE_ROLE, model, effort)
    return worker


def saved_study(recipe, cases, env):
    path = log.data_dir(env) / "bench" / recipe["name"] / "human" / "study.json"
    frozen = read(path) if path.is_file() else {}
    study = Study(recipe, cases, env, frozen.get("worker") or worker_settings(recipe, env))
    if frozen.get("launcher_sha256") == LEGACY_REPORT_READER:
        study.identity["launcher_sha256"] = LEGACY_REPORT_READER
    return study


def factory(agent, executable, worker, env):
    @contextmanager
    def capture(task, with_detail, output, *, addition="", request=None, schema=None):
        output.mkdir(mode=0o700, parents=True, exist_ok=True)
        work = runner.add_clones(Path(task["repo"]), task["commit"], cli._runs_folder(env), ("a",))["a"]
        scratch = None
        try:
            scratch = runner.temp_folder()
            keys = Path(task["file"]).parent.parent
            scope = cli._confinement({"a": work}, {"a": scratch}, keys, env)
            raw, digest = None, None
            if with_detail:
                frozen = read(keys / "input.json")
                campaigns = (log.data_dir(env) / "campaigns").resolve()
                source = (campaigns / frozen["file"]).resolve()
                if not source.is_relative_to(campaigns):
                    raise ConfigError("The approved transaction detail must remain in the campaign folder.")
                raw = work.parent / "inputs" / "transactions.csv"
                raw.parent.mkdir(mode=0o700)
                shutil.copyfile(source, raw)
                digest = file_digest(raw)
                if digest != frozen["sha256"]:
                    raise ConfigError("The approved transaction detail differs from the frozen input.")
            prompt = task["prompt"] + ("\n\n" + EXTRA if raw else "") if request is None else request
            if addition:
                prompt += "\n\n" + addition
            private, scope_tokens = (scope["a"][key] for key in ("deny", "tokens"))
            role, output_schema = ROLE, {}
            if schema is not None:
                role = REWRITE_ROLE
                schema_path = scratch / "rewrite-schema.json"
                experiment.write_private(schema_path, schema)
                output_schema = {"schema": str(schema_path), "schema_json": json.dumps(schema)}
            argv = agent.argv(executable, role, prompt=prompt, model=worker["model"], effort=worker["effort"],
                              deny=json.dumps(private), temp=str(scratch), **output_schema,
                              readonly_inputs=json.dumps([str(raw)] if raw else []))
            stdout, stderr = output / "worker.out", output / "worker.err"

            def launch():
                process = runner.start(argv, work, scope["env"] | {"TMPDIR": str(scratch)}, stdout, stderr)
                [done] = runner.wait([process], worker["timeout_s"])
                stream = stdout.read_text(errors="replace")
                reply = agent.parse(stream)
                actions = agent.actions(stream) + stderr.read_text(errors="replace")
                if cli._names(actions, private, scope_tokens, env):
                    reply = presets.Reply(reply.text, reply.tokens, reply.model, "worker named a private location",
                                          reply.usage, reply.cost_usd)
                return done, reply

            yield {"run": launch, "workspace": work, "input": raw, "input_sha256": digest,
                   "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()}
        finally:
            shutil.rmtree(work.parent)
            if scratch is not None:
                shutil.rmtree(scratch)

    return capture


def run(recipe, cases, args, env, agreed, fallback):
    if args.full or args.anyway or args.limit or args.allow_unknown_usage or args.max_tokens:
        raise UsageError("The retail screen uses its frozen task scope, no-room rule and usage ceiling.")
    requested = getattr(args, "trick", ID)
    is_depth = requested == "depth-rewrite"
    if args.plan:
        stage, a, b, tokens = counts(recipe, cases, env, fallback, depth=is_depth)
        treatment = "rewrite or execution" if is_depth else "treatment"
        print(f"{label(recipe, depth=is_depth)}: {a} control and {b} {treatment} workers remain, about {tokens:,} processed tokens "
              f"before stops. {stage}. Estimate only. No worker calls.")
        return 0
    worker = worker_settings(recipe, env)
    study = Study(recipe, cases, env, worker)
    state = study.state()
    target = next((phase for phase in study.phases[1:] if COMPARISONS[phase][0] == requested), None)
    if target is None:
        raise UsageError("Choose a comparison from this retail review bank.")
    a, b = (len(state["pending"][key]) for key in ("controls", target))
    if is_depth:
        b += len(state["pending"]["rewrites"])
    stage = state["stages"][target]
    estimate = (f"{COMPARISONS[target][1]}: {a} control and {b} treatment workers remain, "
                f"about {(a + b) * fallback:,} processed tokens before stops. {stage}.")
    stages = {"Ready for control workers": "controls", "Ready for treatment workers": "treatment",
              "Ready for rewrite workers": "rewrite"}
    if not (phase := stages.get(stage)):
        print(estimate)
        return 3 if stage.startswith("Stopped") else 0
    if not agreed(args, estimate):
        return 0
    agent, executable = cli._ready(worker["agent"], env)
    if worker_settings(recipe, env) != worker:
        raise ConfigError("The worker changed after the retail estimate.")
    launcher = factory(agent, executable, worker, env)
    if phase == "rewrite":
        study.rewrite(launcher)
    else:
        study.capture(target if phase == "treatment" else phase, launcher, target)
    print(study.state()["stages"][target] + ".")
    return 0


def human_action(recipe, cases, args, env):
    observer = saved_study(recipe, cases, env)
    observer.freeze()
    if observer.identity["launcher_sha256"] == LEGACY_REPORT_READER and args.action in (
            "approve-rubric", "record", "record-tools", "record-fidelity"):
        raise UsageError("This study used the archived 8 KiB report reader. Preserve it and stage a fresh comparison.")
    if args.action == "rubric":
        print(json.dumps({"rubric_sha256": observer.rubric_hash, "rubric": observer.rubric}, indent=2))
    elif args.action == "packet":
        print(observer.packet())
    elif args.action == "depth-packet":
        print(observer.packet("depth-final"))
    elif args.action == "rewrites":
        print(observer.fidelity_packet())
    elif args.action == "record-fidelity":
        observer.record_fidelity(read(args.file))
    elif args.action == "approve-rubric":
        observer.approve_rubric(read(args.file))
    elif args.action == "tools":
        print(json.dumps(observer.tool_audit(), indent=2))
    elif args.action == "record-tools":
        observer.tool_audit(read(args.file))
    else:
        observer.review(read(args.file))
    return 0


def counts(recipe, cases, env, fallback, *, depth=False):
    study = saved_study(recipe, cases, env)
    state = study.state()
    controls = len(state["pending"]["controls"])
    selected = ("depth",) if depth else tuple(phase for phase in study.phases[1:] if phase != "depth")
    if depth and not study.depth:
        raise UsageError("Choose the retail bank with the prepared depth rewrite.")
    treatments = sum(len(state["pending"][phase]) for phase in selected)
    if depth:
        treatments += len(state["pending"]["rewrites"])
    stages = {phase: state["stages"][phase] for phase in selected}
    if any(stage.startswith("Ready for") for stage in stages.values()):
        try:
            matches = worker_settings(recipe, env) == study.worker
        except ConfigError:
            matches = False
        if not matches:
            stages = {p: "Frozen worker unavailable or changed before execution" if stage.startswith("Ready for") else stage
                      for p, stage in stages.items()}
    stage = (". ".join(f"{COMPARISONS[p][1]} {s.lower()}" for p, s in stages.items()) if study.methods and not depth
             else stages["depth"] if depth
             else stages["treatment"])
    return stage, controls, treatments, (controls + treatments) * fallback


def label(recipe, *, depth=False):
    return "R11" if depth else "R03/R06" if recipe.get("human_review") == METHODS else "R02"


def board(recipe, cases, env, usage):
    title = "Retail decision and analytical methods review" if recipe.get("human_review") == METHODS else "Retail detail review"
    if not cases:
        return f"# {title}\n\nMake the local retail review bank to inspect its status.\n"
    study = saved_study(recipe, cases, env)
    state, records = study.state(), study.records()
    totals = usage(records)
    timings = {call["pair"]: f"{call['seconds']:g} s / {call['tokens']:,}"
               for call in log.workflow_calls(records) if call}
    out = [f"# {title}", "", f"{totals['calls']} worker calls, {totals['tokens']:,} known processed tokens, "
           f"{totals['unknown']} unknown calls. {totals['calls'] - len(state['captures']) - len(state['rewrites'])} incomplete captures."]
    if study.methods:
        out.extend(["", "The comparisons use the same detail-enabled control reports and usage is counted once."])
    for phase in study.phases[1:]:
        identifier, source, _criteria, _addition = COMPARISONS[phase]
        out.extend(["", f"## {source}", "", f"[Claim and rubric scope](../claims/{identifier}.md).", "",
                    state["stages"][phase] + ".", ""])
        out.extend(board_rows(study, cases, state, timings, phase))
    return "\n".join(out) + "\n"


def board_rows(study, cases, state, timings, phase):
    out = ["| Case | Captured controls | Captured treatment | Control grades | Treatment grade | Outcome | Seconds / tokens (A1, A2, B) |",
           "| --- | ---: | ---: | --- | --- | --- | --- |"]
    for task in cases:
        keys = [key for group in ("controls", phase) for key, (case, _) in study.slots(group).items() if case == task]
        grades = state["grades"]
        final = grades.get("depth-final" if phase == "depth" else "final", {})
        graded = ([final[key] for key in keys] if keys[2] in final else
                  [grades.get(group, {}).get(key) for key, group in zip(keys, ("controls", "controls", phase))])
        accepted = [study.passes(grade, phase) if grade else None for grade in graded]
        labels = ["pending" if grade is None else "acceptable" if grade else "inadequate" for grade in accepted]
        outcome = "Pending"
        if all(graded):
            a1, a2, b = accepted
            if a1 != a2:
                outcome = "Mixed controls"
            elif a1 == b:
                outcome = "Both acceptable" if b else "Both inadequate"
            else:
                outcome = "Gain" if b else "Loss"
        elif state["stages"][phase].startswith("No room"):
            outcome = "Treatment skipped at control ceiling"
        elif phase == "depth" and state["fidelity"]:
            mark = state["fidelity"]["grades"][task["id"]]
            if not all(mark[key] for key in FIDELITY):
                outcome = "Rewrite failed fidelity"
        timing = ", ".join(timings.get(key, "—") for key in keys)
        if phase == "depth":
            timing += " · Rewrite " + timings.get(f"{task['id']}-rewrites", "—")
        out.append(f"| {task['stratum']} | {sum(key in state['captures'] for key in keys[:2])}/2 | "
                   f"{int(keys[2] in state['captures'])}/1 | {labels[0]}, {labels[1]} | {labels[2]} | {outcome} | {timing} |")
    if phase == "methods" and state["audits"]:
        out.extend(["", "| Case | Report | Database use observed | Statistical method observed |", "| --- | --- | --- | --- |"])
        for group, grades in state["audits"].items():
            for key, (task, side) in study.slots(group).items():
                row = grades[key]
                database, statistics = ("Yes" if row[criterion] else "No" for criterion in ("database", "statistics"))
                out.append(f"| {task['stratum']} | {side.upper()} | {database} | {statistics} |")
    return out
