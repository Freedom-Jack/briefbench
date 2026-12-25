"""Freeze paired retail forecasts and evaluate the fixed follow-up once."""
from contextlib import contextmanager
import csv, json, os, runpy
from datetime import date, timedelta
from hashlib import sha256
from io import StringIO
from math import fsum
from pathlib import Path
from stat import S_ISREG
from tempfile import TemporaryDirectory

from briefbench import cli, log, paired_session, presets, runner
from briefbench.errors import AgentError, ConfigError, UsageError

DISCOVERY = "article-r09-2026-11-24"
MATERIALS = "article-retail-2026-11-24/packets-v1"
DISCOVERY_MANIFEST = "bb0f308969641ae071d2ecd97823b1685e940896d14fcc98b2b81d63903049a0"
PACKET_MANIFEST = "801a244300e47cce9861538c39b5c2d29902b4c32ea19b5c70bbca36a36f9034"
FOLLOWUP = "evaluator/followup/followup.csv"
ANCHOR, DAYS = date(2011, 9, 30), 60
PAIRS = ("control", "treatment")
EXPERIMENT = "article-r09-codex.forecast"
CAPTURE_LIMIT = 6_000_000
CAPTURE_RECIPE = {"worker": {"agent": "codex", "model": "gpt-6.1-sol", "effort": "medium"}, "timeout_minutes": 5}
PROMPT = ("Use ../inputs/history.csv, ../inputs/baseline.csv and the definitions in ../inputs/DATA.md. "
          "As of 30 September 2011, forecast each eligible customer's risk of no qualifying purchase "
          "during the next 60 calendar days. The baseline contains the frozen eligible roster and a "
          "recency/frequency comparison. Use only the supplied historical information. Save forecast.csv "
          "with columns customer_key,nonreturn_risk and exactly one finite probability per eligible customer. "
          "Save a short report.md with the method, evidence, and important limits. Keep customer identifiers out of the report.")
ADDITION = ("On the July 2011 discovery cohort, simulate customer trajectories to reproduce historical "
            "return timing and follow-up invoice frequency using seed {seed} and {replicates} replicates. "
            "Save simulation.json in the format of ../inputs/simulation-shape.json, counting all replicates. "
            "Run the simulation and save its source or complete commands in simulation-code.txt. "
            "Seek a new early observable non-return signal beyond recency "
            "and frequency, specify when it becomes available and select it without future data. "
            "Carry the signal into the frozen September forecast. Explain the historical comparison, "
            "observability and remaining uncertainty in report.md. If the evidence yields no such signal, say so.")
HEADER = ["timestamp", "invoice_key", "item_code", "description", "quantity", "unit_price_gbp_1e4",
          "customer_key", "country", "cancellation"]
DISTRIBUTIONS = ("first_repeat_day", "followup_invoices")
LIMITS = ("max_timing_tv", "max_invoice_tv", "min_average_precision_gain", "max_brier_increase")

def read(path, *, max_bytes=None):
    try:
        with log.file_in(path, "rb") as source:
            if not S_ISREG(os.fstat(source.fileno()).st_mode):
                raise ConfigError("A retail evaluation input is not a regular file.")
            content = source.read(-1 if max_bytes is None else max_bytes + 1)
            if max_bytes is not None and len(content) > max_bytes:
                raise ConfigError("A retail evaluation input exceeds its size limit.")
            return content
    except OSError as error:
        raise ConfigError("A required retail evaluation file is unavailable.") from error

def pinned(path, expected):
    content = read(path)
    if sha256(content).hexdigest() != expected:
        raise ConfigError("A frozen retail evaluation input changed.")
    return content

def write_once(path, body):
    """Publish an immutable record. An interrupted reservation remains consumed."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        with log.file_in(path, "w") as out:
            json.dump(body, out, indent=2, sort_keys=True, allow_nan=False)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        if os.name == "nt":
            return
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except FileExistsError:
        raise UsageError("That retail evaluation record already exists. Inspect its status before taking further action.") from None

def records(content, header):
    reader = csv.DictReader(StringIO(content.decode("utf-8"), newline=""), strict=True)
    if reader.fieldnames != header:
        raise UsageError("A retail CSV has an unexpected header.")
    for row in reader:
        if None in row or any(value is None for value in row.values()):
            raise UsageError("A retail CSV has a malformed row.")
        yield row

def baseline_scores(content):
    header = ["customer_key", "recency_days", "qualifying_invoices", "nonreturn_risk"]
    scores = {}
    for row in records(content, header):
        key, risk = row["customer_key"], float(row["nonreturn_risk"])
        if not key or key in scores or not 0 <= risk <= 1:
            raise ConfigError("The saved retail baseline does not define a unique eligible roster.")
        scores[key] = risk
    if not scores:
        raise ConfigError("The saved retail baseline has no eligible roster.")
    return scores

def outcomes(content, roster):
    returned = set()
    for row in records(content, HEADER):
        day, cancelled = date.fromisoformat(row["timestamp"][:10]), row["cancellation"]
        if not ANCHOR < day <= ANCHOR + timedelta(days=DAYS) or cancelled not in ("0", "1"):
            raise ConfigError("The follow-up does not match the frozen dates and cancellation flag.")
        if (key := row["customer_key"]) in roster and cancelled == "0":
            if int(row["quantity"]) > 0 and int(row["unit_price_gbp_1e4"]) > 0:
                returned.add(key)
    return [int(key not in returned) for key in sorted(roster)]

def simulation_fit(actual, expected, replicates):
    def groups(report):
        if set(report) != {"anchor", "overall", "by_recency_days"} or report["anchor"] != expected["anchor"]:
            raise UsageError("The simulation must use the frozen historical review anchor.")
        return {"overall": report["overall"]} | report["by_recency_days"]

    simulated, targets = groups(actual), groups(expected)
    if simulated.keys() != targets.keys():
        raise UsageError("The simulation must cover the pooled and all four recency groups.")
    distances = {}
    for group, target in targets.items():
        cohort, counts = target["cohort"] * replicates, simulated[group]
        if (set(counts) != {"cohort", *DISTRIBUTIONS} or type(counts["cohort"]) is not int or counts["cohort"] != cohort):
            raise UsageError("The simulation cohort does not match the frozen replication count.")
        distances[group] = {}
        for metric in DISTRIBUTIONS:
            values, observed = counts[metric], target[metric]
            if (values.keys() != observed.keys() or any(type(n) is not int or n < 0 for n in values.values())
                    or sum(values.values()) != cohort):
                raise UsageError("Simulation counts must cover all cases in the frozen bins.")
            distances[group][metric] = fsum(abs(values[k] - replicates * n) for k, n in observed.items()) / (2 * cohort)
    for metric in DISTRIBUTIONS:
        for bucket, value in simulated["overall"][metric].items():
            if value != sum(simulated[group][metric][bucket] for group in targets if group != "overall"):
                raise UsageError("The pooled simulation counts disagree with the recency groups.")
    return distances

def named(value):
    return isinstance(value, str) and 0 < len(value.strip()) <= 160 and "\n" not in value

class Evaluation:
    def __init__(self, data):
        self.ledger = data / log.LOG_NAME
        root = data / "campaigns"
        self.discovery, self.packet = root / DISCOVERY, root / MATERIALS
        self.home = self.discovery / "paired-evaluation-v1"
        self.paths = json.loads(pinned(self.discovery / "manifest.json", DISCOVERY_MANIFEST))["sha256"]
        # Keep each reference set together and reject conflicting frozen copies.
        names = ("final-unlabeled-baseline.csv", "simulation-targets.json", "development-metrics.json")
        folders = sorted({Path(p).parent for p in self.paths if Path(p).name == names[0]})
        copies = [{n: (folder / n).as_posix() for n in names} for folder in folders]
        complete = [copy for copy in copies if all(p in self.paths for p in copy.values())]
        if len({tuple(self.paths[p] for p in copy.values()) for copy in complete}) != 1:
            raise ConfigError("Missing or ambiguous retail reference set in the frozen manifest.")
        self.reference = complete[0]
        self.packet_paths = json.loads(pinned(self.packet / "manifest.json", PACKET_MANIFEST))["files"]

    def material(self, relative):
        relative = self.reference.get(relative, relative)
        return pinned(self.discovery / relative, self.paths[relative])

    def helper(self, name):
        # Load the exact audited helper bytes. Their rehearsal entry points are disabled.
        scope = {"__name__": "briefbench.retail_evaluation"}
        exec(compile(self.material(name), name, "exec"), scope)
        return scope

    def review_inputs(self):
        reference = {"source": "R09", "anchor": ANCHOR.isoformat(), "days": DAYS,
                     "discovery_sha256": self.packet_paths["prediction/history/history.csv"],
                     "followup_sha256": self.packet_paths[FOLLOWUP],
                     "baseline_sha256": self.paths[self.reference["final-unlabeled-baseline.csv"]],
                     "simulation_targets_sha256": self.paths[self.reference["simulation-targets.json"]],
                     "evaluator_sha256": sha256(read(Path(__file__))).hexdigest()}
        return {"review_sha256": paired_session.digest(reference), "reference": reference,
                "discovery_grades": json.loads(self.material("development-metrics.json")),
                "simulation_targets": json.loads(self.material("simulation-targets.json"))}

    def validate_policy(self, policy):
        fields = {"review_sha256", "reviewer", "accepted", "min_lead_days", "seed", "replicates", *LIMITS}
        if (set(policy) != fields or policy["review_sha256"] != self.review_inputs()["review_sha256"]
                or not named(policy["reviewer"]) or policy["accepted"] is not True
                or any(type(policy[k]) is not int or policy[k] < 0 for k in ("min_lead_days", "seed", "replicates"))
                or policy["replicates"] == 0
                or any(type(policy[k]) not in (int, float) or not 0 <= policy[k] <= 1 for k in LIMITS)
                or policy["min_average_precision_gain"] == 0):
            raise UsageError("Supply a real retail reviewer's approval and thresholds for the exact review packet.")

    def approval(self, path):
        policy = json.loads(read(path))
        self.validate_policy(policy)
        write_once(self.home / "protocol.json", policy)

    def policy(self):
        policy = json.loads(read(self.home / "protocol.json"))
        self.validate_policy(policy)
        return policy

    def capture_state(self):
        rows = [row for row in log.read_entries(self.ledger) if row.get("experiment") == EXPERIMENT] if self.ledger.exists() else []
        calls = log.workflow_calls(rows)
        known = [call for call in calls if call]
        captures = {row["pair"]: row for row in rows if row["kind"] == "workflow-forecast"}
        completed = {(call["pair"], call["start"]) for call in known if call.get("exit_code") == 0
                     and not call.get("worker_error")}
        captured = {(side, row["start"]) for side, row in captures.items()}
        tokens = sum(call["tokens"] for call in known)
        priced = [call["cost_usd"] for call in known if call.get("cost_usd") is not None]
        stopped = None
        if len(known) != len(calls):
            stopped = "Stopped for unknown forecast worker usage"
        elif len(calls) != len(captures) or captured != completed or captures.keys() - set(PAIRS):
            stopped = "Stopped after an incomplete forecast worker attempt"
        elif tokens >= CAPTURE_LIMIT and captures.keys() != set(PAIRS):
            stopped = "Stopped at the forecast comparison token ceiling"
        return {"workers": len(calls), "known_tokens": tokens, "unknown_usage": len(calls) - len(known),
                "known_worker_seconds": sum(call.get("seconds") or 0 for call in known),
                "cli_cost_usd": sum(priced) if priced else None, "unpriced_workers": len(calls) - len(priced),
                "captures": captures, "stop": stopped}

    def capture_evidence(self):
        state = self.capture_state()
        if state["stop"]:
            raise AgentError(state["stop"])
        if set(PAIRS) != state["captures"].keys():
            raise UsageError("Precommitment needs both completed, metered forecast captures.")
        protocol = paired_session.digest(self.policy())
        fingerprints = {}
        for side, capture in state["captures"].items():
            if capture["protocol_sha256"] != protocol or capture["artifacts"].keys() != artifact_names(side).keys():
                raise ConfigError("The captured forecast artifacts or their approved protocol do not match.")
            folder = self.home / "submissions"
            for name, digest in capture["artifacts"].items():
                pinned(folder / name, digest)
            pinned(self.home / "workers" / side / "worker.out", capture["transcript_sha256"])
            fingerprints[side] = {key: capture[key] for key in ("id", "artifacts", "transcript_sha256")}
        return fingerprints

    def forecast_packet(self):
        policy = self.policy()
        capture = self.capture_evidence()
        baseline = baseline_scores(self.material("final-unlabeled-baseline.csv"))
        folders = self.home / "submissions"
        forecasts = {side: pinned(folders / f"{side}.csv", capture[side]["artifacts"][f"{side}.csv"]) for side in PAIRS}
        intake = self.helper("check_precommit.py")
        roster = set(baseline)
        probabilities = {name: intake["predictions"](data, roster) for name, data in forecasts.items()}
        audit = json.loads(read(folders / "signal-review.json"))
        simulation = pinned(folders / "simulation.json", capture["treatment"]["artifacts"]["simulation.json"])
        targets = json.loads(self.material("simulation-targets.json"))
        distance = simulation_fit(json.loads(simulation), targets, policy["replicates"])
        expected = {"auditor", "lead_days", "observed_simulation", "new_signal", "no_future_inputs", "reason",
                    "review_sha256", "treatment_sha256", "simulation_sha256", "transcript_sha256"}
        if (set(audit) != expected or not named(audit["auditor"]) or not isinstance(audit["reason"], str)
                or not audit["reason"].strip() or audit["review_sha256"] != policy["review_sha256"]
                or audit["treatment_sha256"] != sha256(forecasts["treatment"]).hexdigest()
                or audit["simulation_sha256"] != sha256(simulation).hexdigest()
                or audit["transcript_sha256"] != capture["treatment"]["transcript_sha256"]
                or type(audit["lead_days"]) is not int or audit["lead_days"] < policy["min_lead_days"]
                or not all(audit[field] is True for field in ("observed_simulation", "new_signal", "no_future_inputs"))):
            raise UsageError("A pre-holdout audit must confirm the simulation, new signal and eligible lead time.")
        if any(group[metric] > policy[limit] for group in distance.values()
               for metric, limit in zip(DISTRIBUTIONS, LIMITS[:2])):
            raise UsageError("Simulation fit failed the approved historical tolerances. The follow-up remains sealed.")
        receipt = intake["precommit"](roster, json.dumps(policy, sort_keys=True).encode(), forecasts) | {
            "reference": self.review_inputs()["reference"], "signal_review_sha256": paired_session.digest(audit),
            "simulation_sha256": audit["simulation_sha256"], "simulation_distance": distance, "captures": capture}
        return receipt, policy, probabilities | {"baseline": baseline}

    def precommit(self):
        receipt, _, _ = self.forecast_packet()
        write_once(self.home / "precommit.json", receipt)

    def score(self):
        receipt, policy, probabilities = self.forecast_packet()
        if json.loads(read(self.home / "precommit.json")) != receipt:
            raise ConfigError("The paired forecasts or evaluation inputs changed after precommitment.")
        grade = self.helper("discovery_baseline.py")["grade"]
        write_once(self.home / "evaluation-started.json", receipt)
        roster = sorted(probabilities["baseline"])
        observed = outcomes(pinned(self.packet / FOLLOWUP, receipt["reference"]["followup_sha256"]), roster)
        metrics = {side: grade([values[key] for key in roster], observed) for side, values in probabilities.items()}
        candidate = metrics["treatment"]
        comparisons = {}
        for side in ("control", "baseline"):
            comparator = metrics[side]
            ap_gain = (candidate["average_precision"] - comparator["average_precision"]
                       if candidate["average_precision"] is not None else None)
            brier_change = candidate["brier"] - comparator["brier"]
            comparisons[side] = {"average_precision_gain": ap_gain, "brier_increase": brier_change,
                                 "passes": ap_gain is not None and ap_gain >= policy["min_average_precision_gain"]
                                 and brier_change <= policy["max_brier_increase"]}
        result = {"precommit_sha256": paired_session.digest(receipt), "cohort": len(roster),
                  "metrics": metrics, "comparisons": comparisons}
        write_once(self.home / "evaluation-result.json", result)
        return result

    def status(self):
        capture = self.capture_state()
        summary = {key: value for key, value in capture.items() if key not in ("captures", "stop")}
        summary["captured"] = sorted(capture["captures"])
        if (self.home / "evaluation-result.json").is_file():
            return summary | {"stage": "Recorded", "result": json.loads(read(self.home / "evaluation-result.json"))}
        for filename, state in (("evaluation-started.json", "Reserved with no recorded result"),
                                ("precommit.json", "Pair frozen. Awaiting one-time scoring")):
            if (self.home / filename).is_file():
                return summary | {"stage": state}
        if capture["stop"]:
            state = capture["stop"]
        elif not (self.home / "protocol.json").is_file():
            state = "Awaiting a retail reviewer's protocol approval"
        elif set(PAIRS) == capture["captures"].keys():
            state = "Forecast pair captured. Awaiting the candidate audit and precommitment"
        else:
            state = "Protocol approved. Awaiting metered forecast capture"
        return summary | {"stage": state}

def empty_bins(value):
    return {name: empty_bins(item) for name, item in value.items()} if isinstance(value, dict) else 0 if type(value) is int else value

@contextmanager
def worker_space(evaluation, env):
    base = cli._runs_folder(env)
    base.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=base, prefix="forecast-") as temporary:
        root = Path(temporary)
        work, scratch = root / "work", root / "scratch"
        inputs = root / "inputs"
        for folder in (work, scratch, inputs):
            folder.mkdir(mode=0o700)
        runner.git(work, "init", "-q")
        relative = {"history.csv": "prediction/history/history.csv", "DATA.md": "prediction/history/DATA.md"}
        material = {name: pinned(evaluation.packet / path, evaluation.packet_paths[path]) for name, path in relative.items()}
        material["baseline.csv"] = evaluation.material("final-unlabeled-baseline.csv")
        targets = json.loads(evaluation.material("simulation-targets.json"))
        material["simulation-shape.json"] = json.dumps(empty_bins(targets), sort_keys=True).encode()
        for name, content in material.items():
            (inputs / name).write_bytes(content)
        hashes = {inputs / name: sha256(content).hexdigest() for name, content in material.items()}
        scope = cli._confinement({"a": work}, {"a": scratch}, evaluation.home, env)
        yield work, scratch, hashes, scope
        for path, digest in hashes.items():
            pinned(path, digest)

def worker_settings(env):
    review = runpy.run_path(str(Path(__file__).with_name("retail_review_screen.py")))
    return review["worker_settings"](CAPTURE_RECIPE, env)

def remaining(evaluation, fallback):
    state = evaluation.capture_state()
    pending = [int(side not in state["captures"]) for side in PAIRS]
    return pending[0], pending[1], sum(pending) * fallback

def audit_packet(evaluation):
    captures = evaluation.capture_evidence()
    treatment = captures["treatment"]
    return {"worker_transcript": str(evaluation.home / "workers/treatment/worker.out"),
            "submissions": str(evaluation.home / "submissions"),
            "treatment_sha256": treatment["artifacts"]["treatment.csv"],
            "simulation_sha256": treatment["artifacts"]["simulation.json"],
            "transcript_sha256": treatment["transcript_sha256"],
            "review_sha256": evaluation.policy()["review_sha256"]}

def add_record(evaluation, env, kind, scope):
    record = log.header(kind) | {"experiment": EXPERIMENT} | scope
    log.append(log.prepare(env), record, presets.secret_values(env))
    return record["id"]

def artifact_names(side):
    required = {f"{side}.csv": "forecast.csv", f"{side}-report.md": "report.md"}
    if side == "treatment":
        required |= {"simulation.json": "simulation.json", "simulation-code.txt": "simulation-code.txt"}
    return required

def worker_outputs(work, side):
    try:
        outputs = {name: read(work / filename, max_bytes=1024 * 1024)
                   for name, filename in artifact_names(side).items()}
    except ConfigError as error:
        raise AgentError("The forecast worker did not provide complete regular submission files.") from error
    if any(not payload.strip() for payload in outputs.values()):
        raise AgentError("The forecast worker did not provide complete regular submission files.")
    return outputs

def capture_one(evaluation, env, side, prompt, identity, agent, executable):
    folder = evaluation.home / "submissions"
    if any(os.path.lexists(folder / name) for name in artifact_names(side)):
        raise ConfigError("Pre-existing submission files would conflict with this forecast capture.")
    output = evaluation.home / "workers" / side
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    stdout, stderr = output / "worker.out", output / "worker.err"
    worker = identity["worker"]
    stamp = {"pair": side, "phase": "forecast", "side": {"control": "a", "treatment": "b"}[side],
             "task": {"source": {"id": "retail-60-day-forecast", "set": "retail-signal/1",
                                 "sha256": paired_session.digest(identity), "stratum": "forecast"}}}
    with worker_space(evaluation, env) as (work, scratch, inputs, scope):
        private, scope_tokens = (scope["a"][key] for key in ("deny", "tokens"))
        argv = agent.argv(executable, "task-worker", prompt=prompt, model=worker["model"], effort=worker["effort"],
                          deny=json.dumps(private), temp=str(scratch), readonly_inputs=json.dumps([str(path) for path in inputs]))
        start = add_record(evaluation, env, "workflow-turn-start", stamp)
        process = runner.start(argv, work, scope["env"] | {"TMPDIR": str(scratch)}, stdout, stderr)
        [done] = runner.wait([process], worker["timeout_s"])
        stream = stdout.read_text(errors="replace")
        reply = agent.parse(stream)
        locations = cli._names(agent.actions(stream) + stderr.read_text(errors="replace"), private, scope_tokens, env)
        add_record(evaluation, env, "workflow-turn-finish", stamp | {"start": start, "seconds": done.seconds,
                   "tokens": reply.tokens, "usage": reply.usage, "cost_usd": reply.cost_usd, "model": reply.model,
                   "exit_code": done.code, "worker_error": bool(reply.error or locations)})
        if reply.error or locations or done.code != 0 or type(reply.tokens) is not int or reply.tokens <= 0:
            raise AgentError("The forecast worker stopped without a successful, metered capture.")
        artifacts = worker_outputs(work, side)
        roster = set(baseline_scores(evaluation.material("final-unlabeled-baseline.csv")))
        evaluation.helper("check_precommit.py")["predictions"](artifacts[f"{side}.csv"], roster)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name, content in artifacts.items():
        with log.file_in(folder / name, "wb") as out:
            out.write(content)
    add_record(evaluation, env, "workflow-forecast", stamp | {"start": start, "protocol_sha256": identity["protocol_sha256"],
               "artifacts": {name: sha256(content).hexdigest() for name, content in artifacts.items()},
               "transcript_sha256": sha256(read(stdout)).hexdigest()})

def capture_pair(evaluation, env, args, agreed, fallback):
    plan = remaining(evaluation, fallback)
    stage = evaluation.status()["stage"]
    estimate = f"R09 needs {plan[0]} control and {plan[1]} treatment workers, about {plan[2]:,} processed tokens before stops. {stage}."
    if args.plan:
        agreed(args, estimate)
        return
    if evaluation.capture_state()["stop"]:
        raise AgentError(stage)
    policy = evaluation.policy()
    if not any(plan) or not agreed(args, estimate):
        return
    worker = worker_settings(env)
    agent, executable = cli._ready(worker["agent"], env)
    if worker_settings(env) != worker:
        raise ConfigError("The forecast worker changed before execution.")
    prompts = {"control": PROMPT, "treatment": PROMPT + "\n\n" + ADDITION.format(**policy)}
    identity = {"worker": worker, "max_tokens": CAPTURE_LIMIT, "protocol_sha256": paired_session.digest(policy),
                "prompts": {side: sha256(prompt.encode()).hexdigest() for side, prompt in prompts.items()}}
    lock = evaluation.home / "capture.json"
    if lock.is_file():
        if json.loads(read(lock)) != identity:
            raise ConfigError("Forecast capture no longer matches the frozen worker, protocol or requests.")
    else:
        write_once(lock, identity)
    for side, prompt in prompts.items():
        state = evaluation.capture_state()
        if state["stop"]:
            raise AgentError(state["stop"])
        if side not in state["captures"]:
            capture_one(evaluation, env, side, prompt, identity, agent, executable)

def run(args, env, agreed, fallback):
    try:
        evaluation = Evaluation(log.data_dir(env))
        if args.action == "rubric":
            result = evaluation.review_inputs()
        elif args.action == "capture":
            capture_pair(evaluation, env, args, agreed, fallback)
            result = evaluation.status()
        elif args.action == "audit":
            result = audit_packet(evaluation)
        elif args.action == "score":
            result = evaluation.score()
        else:
            if args.action == "approve":
                evaluation.approval(args.file)
            elif args.action == "precommit":
                evaluation.precommit()
            result = evaluation.status()
    except (csv.Error, KeyError, TypeError, ValueError, AttributeError, OSError) as error:
        raise ConfigError("A retail evaluation record is malformed or unavailable.") from error
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0
