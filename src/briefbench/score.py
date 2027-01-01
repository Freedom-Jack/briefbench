"""briefbench score: one experiment's report, computed from the log. Vendor-neutral."""
import json
import random
from collections import Counter
from importlib.resources import files
from statistics import median

from . import __version__, evaluation, outcome_panel
from .errors import require
from .experiment import RENDERS_STAND_IN, rule_kind, stage_text
from .log import metered
from .paired_session import digest
from .stats import decide, decide_fixed, interval, median_interval, net_interval, sign_test, tango_interval

# Tie kinds and how the report names them. Your picks give the first two, in decision.tie; a check-scored experiment
# gives the last two, in decision.check_tie, since nobody judged whether its results were good enough.
TIE_KINDS = {"both_acceptable": "both good enough", "both_unacceptable": "neither",
             "both_passed": "both passed the check", "both_failed": "both failed the check"}

def _tie_kind(decision: dict):
    return decision.get("check_tie") or decision.get("tie")

def _cost(arm: dict, field: str):
    """An arm's time or tokens, with the headless calls that wrote its brief included; None when unknown."""
    parts = [p for p in (arm, arm.get("brief"), arm.get("preparation")) if p is not None]
    values = [p.get(field) for p in parts]
    if field == "tokens":
        # A clarified control can inherit no questions and therefore no extra calls.
        return sum(values) if all(metered(p) or (p is arm.get("brief") and type(p.get("tokens")) is int
            and p["tokens"] == p.get("seconds") == 0 and p.get("usage") is None) for p in parts) else None
    return sum(values) if all(type(v) in (int, float) and 0 <= v < float("inf") for v in values) else None

def _changes(trials, field) -> list[float]:
    """Paired percentage changes including briefing, excluding unknown costs and zero baselines."""
    pairs = [(_cost(t["arms"]["a"], field), _cost(t["arms"]["b"], field)) for t in trials]
    return [(b - a) / a * 100 for a, b in pairs if a and b is not None]

def passed(arm) -> bool:
    check = arm.get("check") if isinstance(arm, dict) else None
    require(isinstance(check, dict) and type(check.get("passed")) is bool, "Missing or invalid check result.")
    code, changed = check.get("exit_code"), arm.get("protected_changed", False)
    require(type(changed) is bool and not (changed and check["passed"]) and (code is None or type(code) is int)
            and ("exit_code" not in check or check["passed"] == (code == 0 and not changed)), "Inconsistent check result.")
    return check["passed"]

def check_outcome(arms):
    a, b = (passed(arms.get(s) if isinstance(arms, dict) else None) for s in "ab")
    return ("tie", "both_passed" if a else "both_failed") if a == b else ("a" if a else "b", None)

def _pass_rates(trials) -> dict:
    counts = {s: sum(passed(t["arms"][s]) for t in trials) for s in "ab"}
    return {s: {"passed": n, "of": len(trials), "interval": list(interval(n, len(trials)))} for s, n in counts.items()}

def _source(row):
    return (row.get("task") or {}).get("source") or {}

def _stratum(e):
    return _source(e).get("stratum")

def _grouped(rows, counts):
    kinds = sorted({_stratum(t) for t in rows} - {None})
    return counts(rows) | {"by_stratum": {k: counts([t for t in rows if _stratum(t) == k]) for k in kinds}}

def _noise(checks) -> dict:
    """Calibrate plain-prompt failures and disagreement between two controls, overall and by stratum."""
    def counts(group):
        return {"count": len(group), "with_winner": sum(e["decision"]["winner"] != "tie" for e in group), "runs": 2 * len(group),
                "runs_passed": sum((e["arms"][s].get("check") or {}).get("passed") is True for e in group for s in "ab")}
    return _grouped(checks, counts)

def _effect(trials, interim: bool, check_only: bool) -> dict:
    """Summarize paired counts, withholding tests, intervals and rates during fixed-rule collection."""
    winners = [t["decision"]["winner"] for t in trials]
    wins, losses, n = winners.count("b"), winners.count("a"), len(trials)
    shown, decided = bool(n) and not interim, bool(wins + losses) and not interim
    return {"trials": n, "wins_b": wins, "wins_a": losses, "ties": n - wins - losses,
            "pass_rates": _pass_rates(trials) if shown and check_only else None, "difference": (wins - losses) / n if shown else None,
            "net_interval": list(net_interval(wins, losses, n)) if shown else None,
            "difference_interval": list(tango_interval(wins, losses, n)) if shown else None,
            "sign_test_p": None if interim else sign_test(wins, losses), "win_rate": wins / (wins + losses) if decided else None,
            "win_rate_interval": list(interval(wins, wins + losses)) if decided else None}

def _halfway(trials, rule: dict, strata) -> dict | None:
    """At the planned futility look, stop without a win unless B leads on applicable tasks."""
    if not (look := rule.get("futility_at")):
        return None
    seen = [i for i, t in enumerate(trials[:rule["trials"]]) if not strata or _stratum(t) == strata["help"]]
    winners = [trials[i]["decision"]["winner"] for i in seen[:look]]
    wins, losses = winners.count("b"), winners.count("a")
    return ({"after_trials": seen[look - 1] + 1, "looked_at": look, "wins_b": wins, "wins_a": losses}
            if len(seen) >= look and wins <= losses else None)

def _by_kind(helped: dict, hurt: dict, trials: int, rule: dict) -> str:
    """Test for benefit on the target stratum and bound harm on the other (protocol section 8)."""
    if trials < rule["trials"]:
        return "collecting"
    if hurt["sign_test_p"] <= rule["alpha"] and hurt["wins_a"] > hurt["wins_b"]:
        return "harm"
    return decide_fixed(helped["wins_b"], helped["wins_a"], helped["trials"], rule | {"trials": helped["trials"]})

def _task(e, linked):
    repo = e.get("repo") or {}
    return (e.get("task") or {}).get("prompt"), repo.get("root"), repo.get("commit"), linked and _source(e).get("sha256")

def _points(x: float) -> str:
    return f"{x * 100:+.0f}"

def _pct(part: int, whole: int) -> str:
    return f"{part} of {whole} ({part / whole:.0%})" if whole else "none yet"

def _fidelity(trials, side: str, made=None) -> dict:
    """Retain historical counts for partially answered reviews. Staging requires complete answers."""
    reviews = [r for t in trials if (r := _review(t, side, made or {})) and any(v is not None for v in r.values())]
    counts = {key: sum(r.get(key) is True for r in reviews) for key in ("added", "dropped", "changed")}
    return {"reviewed": len(reviews), "failed": sum(any(v is True for v in r.values()) for r in reviews), **counts}

def _complete(review):
    return all(type((review or {}).get(k)) is bool for k in ("added","changed","dropped"))

def _review(trial: dict, side: str, made: dict):
    return made.get((trial.get("id"), side)) or (trial.get("fidelity") or {}).get(side)

def _reviews(mine: list[dict]) -> dict:
    return {(e["trial"], e["side"]): {k: e.get(k) for k in ("added", "dropped", "changed")}
            for e in mine if e.get("kind") == "fidelity"}

def reviewed_study(study):
    return (study.get("growth") or {}).get("format")=="reviewed-brief/1"


def brief_family(prompt):
    """A punctuation-only ending cannot make a request fresh for a daily comparison."""
    return outcome_panel.family(" ".join(prompt.split()).rstrip(" .!?。！？…⋯‥．｡"))


def usage_pin(entry):
    """Keep each attempt's individual charges together, including partially completed attempts."""
    task = entry["task"]
    fields = ("seconds", "tokens", "usage", "brief", "preparation")
    arms = {s: {k: a.get(k) for k in fields} for s, a in entry["arms"].items()}
    return digest([entry["id"], entry["kind"], entry.get("stage"), entry.get("usage_incomplete"),
                   task.get("has_facts"), task.get("interview"), task["headless"], arms])


def _balanced(entry):
    """Reconcile each skill's interview and rewrite. One requester can serve both in a turn."""
    try:
        if entry.get("usage_pin") != usage_pin(entry):
            return False
        task, arms = entry["task"], entry["arms"]
        calls = task["headless"]
        failed = entry["kind"] == "failed"
        stage = entry["stage"] if failed else "run"
        if stage not in ("questions", "rewrite", "run") or arms.keys() != ({"a", "b"} if stage == "run" else set()):
            return False
        # The log records questions only after a shared reply has been processed.
        # All completed turns are required, even when a later call failed.
        completed = max(info["turns"] for info in task["interview"].values())
        if not 0 <= completed <= len(calls):
            return False
        expected, pending = [], []
        for index, side in enumerate("ab", 1):
            spec = entry["treatments"][side]
            info = task["interview"][spec]
            turns = {q["turn"] for q in task["questions"] if q["skill"] == spec}
            if not 0 <= info["turns"] <= len(calls) or turns != set(range(1, info["turns"] + 1)):
                return False
            last = len(turns) + (not info["capped"])
            for turn in range(1, last + 1):
                step = f"questions-{index}" + (f".{turn}" if turn > 1 else "")
                partial = stage == "questions" and turn > completed
                (pending if partial else expected).append((step, spec))
            if stage != "questions" and spec not in task.get("prepared", {}):
                (pending if stage == "rewrite" else expected).append((f"rewrite-{side}", spec))
            if failed:
                continue  # Arm subtotals are written only for a completed run.
            own = [c for c in calls if c["skill"] == spec]
            subtotal = arms[side]["brief"]
            if (not own or not metered(subtotal) or subtotal["tokens"] != sum(c["tokens"] for c in own)
                    or subtotal["seconds"] != round(sum(c["seconds"] for c in own), 1)):
                return False
        if task["has_facts"]:
            for turn in range(1, completed + 1):
                expected.append(("answers" + (f".{turn}" if turn > 1 else ""), None))
            if stage == "questions" and pending:
                pending.append(("answers" + (f".{completed+1}" if completed else ""), None))
        # An unfinished turn or rewrite may stop after A, B, or the requester.
        if pending or stage == "rewrite":
            attempted = len(calls) - len(expected)
            if not 1 <= attempted <= len(pending):
                return False
            expected.extend(pending[:attempted])
        return Counter(expected) == Counter((c["step"], c["skill"]) for c in calls)
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return False


def comparison_usage(mine):
    """Charge actual calls once, including the shared requester and failed attempts."""
    calls = []
    incomplete = False
    for e in mine:
        if e.get("kind") not in ("trial", "failed"):
            continue
        arms = e.get("arms") or {}
        calls.extend(arms.values())
        calls.extend((e.get("task") or {}).get("headless") or [])
        if (e.get("usage_incomplete") or not _balanced(e)
                or e.get("kind")=="trial" and (arms.keys()!={"a","b"} or any(_cost(a,"tokens") is None for a in arms.values()))):
            incomplete = True
    known = [c["tokens"] for c in calls if metered(c)]
    return dict(recorded_calls=len(calls),known_tokens=sum(known),incomplete=incomplete or len(known)!=len(calls))


def _edits(rows, side):
    def normalize(text):
        return text.replace("\r\n", "\n").removesuffix("\n")
    texts = [(t["task"].get("prompt"), (t.get("prompts") or {}).get(side)) for t in rows]
    same = [normalize(a) == normalize(b) for a,b in texts if isinstance(a,str) and isinstance(b,str)]
    return dict(unchanged=sum(same), changed=same.count(False), unknown=len(rows)-len(same))


def review_input(exp, trial):
    """Bind a blind observation to the actual request, questions, answers and both rewrites."""
    task = trial["task"]
    return digest([trial["id"], exp["growth"].get("behavior"), trial.get("treatments"),
                   task.get("source"), task.get("prompt"), task.get("questions"), trial.get("prompts")])


def route_reviews(exp, mine):
    """One complete record provides both the blind observations and the fidelity judgment."""
    observed = {}
    m = exp["materials"]
    requests = dict(zip(m["tasks"], m.get("request_hashes", ())))
    stems = dict(zip(m["tasks"], m.get("request_stems", ())))
    trials = {}
    for e in mine:
        if e.get("kind") in ("trial", "failed"):
            prompt = (e.get("task") or {}).get("prompt")
            key = _source(e).get("sha256")
            require(isinstance(prompt, str) and requests.get(key) == digest(prompt)
                    and ("request_stems" not in m or stems.get(key) == brief_family(prompt)),
                    "The logged request does not match the frozen request. Preserve the original comparison.")
            require(e.get("treatments") == {s: exp[s]["spec"] for s in "ab"},
                    "The recorded pair differs from the frozen skills.")
            if e["kind"] == "trial":
                require(e.get("id") and e["id"] not in trials, "Missing or duplicate trial identity.")
                trials[e["id"]] = e
        if e.get("kind") == "fidelity":
            trial = trials.get(e.get("trial"))
            votes = e.get("routing")
            require(trial and e.get("side") == "b" and _complete(e)
                    and not any(v is not None for v in ((trial.get("fidelity") or {}).get("b") or {}).values())
                    and isinstance(votes,dict) and votes.keys()=={"a","b"} and e["trial"] not in observed
                    and all(v in ("used","skipped","unknown") for v in votes.values()),
                    "Use one paired observation with its complete fidelity review per trial, with outcomes hidden.")
            require(e.get("review_input") == review_input(exp, trial),
                    "The reviewed request, questions or rewrites changed. Preserve the evidence for review.")
            observed[e["trial"]] = votes
    return observed


def _routing(exp, used, mine):
    materials = exp["materials"]
    groups = dict(zip(materials["tasks"],materials["brief_cases"],strict=True))
    observed = route_reviews(exp, mine)
    report = {}
    for group in ("match","unrelated","ambiguous"):
        trials = [t for t in used if groups.get(_source(t).get("sha256"))==group]
        rows = {t["id"]:dict(role="target" if group=="match" else "guard") for t in trials}
        arms, questions = {}, {}
        for side in "ab":
            votes = {k:observed.get(k,{}).get(side,"unknown") for k in rows}
            counts = evaluation.routing({"scope":"brief"}, rows, votes)
            questions[side] = [sum(q["skill"] == exp[side]["spec"] for q in t["task"].get("questions") or [])
                               for t in trials]
            arms[side] = dict(routing=dict(counts),questions=sum(questions[side]),edits=_edits(trials,side))
        # A shorter interview on one task cannot cancel added burden on another.
        extra_questions = sum(max(0, b - a) for a, b in zip(questions["a"], questions["b"]))
        extra_edits = sum(_edits([t], "a")["unchanged"] and _edits([t], "b")["changed"] for t in trials)
        costs = {k:median(v) if (v:=_changes(trials,k)) and len(v)==len(trials) else None for k in ("seconds","tokens")}
        report[group] = dict(trials=len(trials),**arms,extra_median_percent=costs,
                             extra_questions=extra_questions,extra_edits=extra_edits,
                             gains=sum(t["decision"]["winner"]=="b" for t in trials),
                             losses=sum(t["decision"]["winner"]=="a" for t in trials))
    return report

def _policy(exp: dict) -> dict | None:
    """Use the frozen fidelity sample and failure cap. Legacy stand-in studies require all briefs to pass."""
    if exp.get("render") in RENDERS_STAND_IN and _is_skill(exp["b"]):
        return exp.get("fidelity_policy") or {"sample": None, "max_unfaithful": 0}

def _chosen(exp: dict, used: list[dict]) -> list[dict]:
    """Use the whole set or a reproducible sample seeded by experiment name and creation time."""
    if not (sample := (_policy(exp) or {}).get("sample")) or sample >= len(used):
        return list(used)
    picked = set(random.Random(f"{exp['name']}:{exp.get('created')}").sample([t["id"] for t in used], sample))
    return [t for t in used if t["id"] in picked]

def _lines(exp: dict, entries: list[dict]) -> list[dict]:
    created = exp.get("created")                    # lines from an older experiment of the same name don't count
    return [e for e in entries if e.get("experiment") == exp["name"] and e.get("experiment_created", created) == created]

def _used(exp: dict, mine: list[dict]):
    """The experiment's trials, those its rule uses, and where a halfway look stopped it."""
    trials, rule = [e for e in mine if e.get("kind") == "trial"], exp["rule"]
    if exp.get("scoring") == "check":
        for row in (e for e in mine if e.get("kind") in ("trial", "aa")):
            decision = row.get("decision")
            require(isinstance(decision, dict) and decision.get("by") == "check"
                    and (decision.get("winner"), _tie_kind(decision)) == check_outcome(row.get("arms")),
                    "Recorded decision disagrees with check results.")
    if rule_kind(rule) == "fixed":
        stopped = _halfway(trials, rule, exp.get("strata"))
        return trials, trials[:stopped["after_trials"] if stopped else rule["trials"]], stopped
    winners = []
    for n, trial in enumerate(trials, 1):
        if (winner := trial["decision"]["winner"]) in ("a", "b"):
            winners.append(winner)
        if decide(winners, n, rule)[0] in ("adopt", "stop", "no-difference"):
            return trials, trials[:n], None
    return trials, trials[:], None

def review_queue(exp: dict, entries: list[dict], *, interactive=False) -> tuple[list[dict], str | None]:
    """Only the human review command may resume answers skipped after an interactive pick."""
    if not (policy := _policy(exp)) and not (interactive and exp["b"].get("kind") == "skill"):
        return [], f"{exp['name']} has no briefs to review with this method."
    mine = _lines(exp, entries)
    _trials, used, stopped = _used(exp, mine)
    runs = [e for e in mine if policy and e.get("kind") == "run" and e.get("side") == "b"]
    if runs and policy["sample"]:
        return [], "Single-arm runs require review of every brief; the paired-trial sampling policy cannot select them."
    used += runs
    if policy and policy["sample"] and rule_kind(exp["rule"]) == "fixed" and len(used) < exp["rule"]["trials"] and not stopped:
        return [], (f"the {policy['sample']} briefs to review are drawn once all {exp['rule']['trials']} trials are in "
                    f"({len(used)} so far): review them then, before you read the score.")
    made = _reviews(mine)
    routes = route_reviews(exp, mine) if reviewed_study(exp) else None
    queue = [t for t in _chosen(exp, used) if not _complete(_review(t, "b", made))
             or routes is not None and t["id"] not in routes]
    random.Random(f"{exp['name']}:{exp.get('created')}:order").shuffle(queue)
    return queue, None

def _is_skill(t: dict) -> bool:
    return t.get("kind") == "skill" or t["spec"] == "brief" or t["spec"].startswith("skill:")

def _interviews(exp, trials):
    """Compare recorded deliveries only when the skill did not ask. Keep evidence exports unchanged."""
    interviews, preservation = {}, {}
    for side in "ab":
        spec = exp[side]["spec"]
        def interview(t):
            return ((t.get("task") or {}).get("interview") or {}).get(spec)
        def counts(rows):
            return dict(trials=len(rows), started=sum(interview(t)["turns"] > 0 for t in rows),
                        capped=sum(bool(interview(t)["capped"]) for t in rows),
                        questions=sum(q.get("skill") == spec for t in rows for q in t["task"].get("questions") or []))
        if _is_skill(exp[side]) and (rows := [t for t in trials if interview(t) is not None]):
            interviews[side] = _grouped(rows, counts)
            preservation[side] = _grouped([t for t in rows if interview(t)["turns"] == 0], lambda group: _edits(group,side))
    return interviews or None, preservation or None

def summary(exp: dict, entries: list[dict], *, first=None) -> dict:
    """Every number in the report, from the log lines of one experiment. `score --json` prints this."""
    mine = _lines(exp, entries)
    trials, used, stopped = _used(exp, mine)
    rule, kind = exp["rule"], rule_kind(exp["rule"])
    interim = kind == "fixed" and len(used) < rule["trials"] and not stopped   # no test before all N are in
    check_only, strata, bound = exp.get("scoring") == "check", exp.get("strata"), None
    overall = _grouped(used, lambda rows: _effect(rows, interim, check_only))
    overall["net_preference"] = overall.pop("difference")
    wins, losses = overall["wins_b"], overall["wins_a"]
    ties = Counter(_tie_kind(t["decision"]) for t in used if t["decision"]["winner"] == "tie")
    types = Counter((t.get("task") or {}).get("type") or None for t in used)
    if untyped := types.pop(None, 0):
        types.setdefault("unknown", 0)
    if stopped:                             # the halfway look ended the test without a win
        state, rule_wins, rule_pairs = "no-difference", stopped["wins_b"], stopped["wins_b"] + stopped["wins_a"]
    elif kind == "fixed" and strata:        # the rule tests where B should help, and bounds the loss where it could hurt
        helped, hurt = (overall["by_stratum"].get(strata[role]) or _effect([], interim, check_only) for role in ("help", "harm"))
        state, rule_wins, rule_pairs = (_by_kind(helped, hurt, len(used), rule), helped["wins_b"], helped["wins_b"] + helped["wins_a"])
        if not interim:
            lower = hurt["difference_interval"][0] if hurt["trials"] else -1.0
            bound = {"stratum": strata["harm"], "margin": strata["margin"], "lower": lower, "shown": lower > -strata["margin"]}
    elif kind == "fixed":
        state, rule_wins, rule_pairs = decide_fixed(wins, losses, len(used), rule), wins, wins + losses
    else:
        winners = [t["decision"]["winner"] for t in used if t["decision"]["winner"] in ("a", "b")]
        state, rule_wins, rule_pairs = decide(winners, len(used), rule)
    changes = {k:_changes(used, field) for k,field in (("time","seconds"), ("tokens","tokens"))}
    medians = {k:median(values) if values else None for k,values in changes.items()}
    over = [k for k,x in medians.items() if x is not None and x > exp["cap_percent"]]
    made, policy, review = _reviews(mine), _policy(exp), None
    fidelity = {s: _fidelity(used, s, made) if _is_skill(exp[s]) else None for s in "ab"}
    linked = linked_study(exp)
    last = {_task(e, linked):i for i,e in enumerate(mine) if e.get("kind") == "trial"}
    failed = [(i,e) for i,e in enumerate(mine) if _failed(e)]
    unresolved = sum(last.get(_task(f, linked), -1) <= i for i,f in failed)
    blocked = [f"its median extra {' and '.join(over)} is over your {exp['cap_percent']:g}% cap"] if over else []
    ids = [t.get("id") for t in used]
    if not all(isinstance(i, str) and i.strip() for i in ids):
        blocked.append("missing trial identity")
    elif len(set(ids)) < len(ids):
        blocked.append("duplicate trial identity")
    if policy:
        chosen = [_review(t, "b", made) or {} for t in _chosen(exp, used)]
        pending = [r for r in chosen if not _complete(r)]
        review = {"policy": policy, "chosen": len(chosen), "waiting": len(pending),
                  "unfaithful": sum(any(v is True for v in r.values()) for r in chosen),
                  "partial_failures": sum(any(v is True for v in r.values()) for r in pending)}
        if (n := review["unfaithful"]) > policy["max_unfaithful"]:
            blocked.append(f"{n} of the briefs chosen for review failed your fidelity review, and at most {policy['max_unfaithful']} may")
        if n := review["waiting"]:
            reason = "an incomplete fidelity review" if any(v is not None for r in pending for v in r.values()) else "no fidelity review yet"
            blocked.append(f"{n} of the {len(chosen)} briefs chosen for review {'have' if n != 1 else 'has'} {reason}")
    elif f := fidelity["b"]:
        if f["failed"]:
            blocked.append(f"{f['failed']} of its briefs failed your fidelity review")
        if exp["b"].get("kind") == "skill" and any(not _complete(_review(t, "b", made)) for t in used):
            blocked.append("the fidelity review is incomplete")
    if any(len(v) < len(used) for v in changes.values()):
        blocked.append("paired usage is incomplete")
    if unresolved:
        blocked.append(f"{unresolved} trial{'s' if unresolved != 1 else ''} failed before a comparison and "
                       f"{'were' if unresolved != 1 else 'was'} not rerun on the same task")
    if bound and not bound["shown"]:
        blocked.append(f"a loss of up to {-bound['lower'] * 100:.0f} points on {bound['stratum']} is not ruled out, "
                       f"and at most {bound['margin'] * 100:g} are accepted")
    routing = _routing(exp,used,mine) if reviewed_study(exp) else None
    if routing:
        usage = comparison_usage(mine)
        if usage["incomplete"]:
            blocked.append("missing usage on an attempt or requester turn")
        for group, row in routing.items():
            counts = row["b"]["routing"]
            if not row["trials"] or any(row[s]["routing"].get("unknown") or row[s]["edits"]["unknown"] for s in "ab"):
                blocked.append(f"missing paired observations on {group} requests")
            if counts.get("misfire") or counts.get("miss"):
                blocked.append(f"review incorrect or missed triggers on {group} requests")
            if group!="match" and (row["extra_edits"] or row["extra_questions"]):
                blocked.append(f"review additional changes or questions on {group} requests")
    judged = [t for t in used if (t.get("judge") or {}).get("winner") and t["decision"]["by"] == "you"]
    agree = sum(t["judge"]["winner"] == t["decision"]["winner"] for t in judged)
    sized = [t for t in used if t["decision"]["winner"] in ("a", "b")
             and t["arms"]["a"]["diff"]["bytes"] != t["arms"]["b"]["diff"]["bytes"]]
    longer = sum(t["arms"][t["decision"]["winner"]]["diff"]["bytes"]
                 == max(t["arms"]["a"]["diff"]["bytes"], t["arms"]["b"]["diff"]["bytes"]) for t in sized)
    guesses = [t for t in used if t["decision"].get("guess")]
    worker_versions = sorted({v for t in trials if (v := (t.get("versions") or {}).get("worker"))}
                             | {v for v in [(exp.get("worker") or {}).get("version")] if v})
    interviews, preservation = _interviews(exp, used)
    result = {"experiment": exp["name"], "a": exp["a"]["spec"], "b": exp["b"]["spec"], "rule": rule,
        "scoring": exp.get("scoring", "pick"), "worker": {k: (exp.get("worker") or {}).get(k) for k in ("agent", "model", "version")},
        **overall, "beyond_plan": len(trials) - len(used), "ties_by_kind": {k:ties[k] for k in TIE_KINDS} | {"not_recorded": ties[None]},
        "decided_by": {by: sum(t["decision"]["by"] == by for t in used) for by in ("check", "you")}, "interim": interim,
        "interval_note": ("Descriptive fixed-horizon intervals after a futility stop. Formal equivalence and non-inferiority "
                          "are untested." if stopped else None), "strata": strata,
        "verdict": {"state": state, "rule_wins": rule_wins, "rule_pairs": rule_pairs, "blocked_by": blocked,
                    "adopted": state in ("adopt", "benefit") and not blocked, "harm_bound": bound, "stopped": stopped},
        "fidelity": fidelity, "fidelity_review": review, "interviews": interviews, "prompt_preservation": preservation,
        "extra_cost_median_percent": medians, "cap_percent": exp["cap_percent"],
        "resource_pairs": {key: dict(lower=sum(x < 0 for x in values), higher=sum(x > 0 for x in values),
                                     equal=values.count(0), unavailable=len(used)-len(values))
                           for key, values in changes.items()}, "subscription_share": None,
        "extra_cost_interval_percent": None if interim else {
            name: list(band) if (band := median_interval(values)) else None for name, values in changes.items()},
        "judge": {"judged": len(judged), "agreed": agree,
                  "interval": list(interval(agree, len(judged))) if judged else None} if exp.get("judge") else None,
        "longer_diff_won": {"won": longer, "of": len(sized)},
        "guesses": {"right": sum(t["decision"]["sides"][t["decision"]["guess"]] == "b" for t in guesses), "of": len(guesses)},
        "noise_checks": _noise([e for e in mine if e.get("kind") == "aa"]), "excluded": sum(e.get("kind") == "excluded" for e in mine),
        "failed": {"trials":len(failed), "rerun":len(failed)-unresolved,
                   "by_stage": dict.fromkeys(("questions","rewrite","run"), 0) | Counter(f["stage"] for _,f in failed if f.get("stage")),
                   "noise_checks": sum(e.get("kind") == "failed" and bool(e.get("aa")) for e in mine)},
        "worker_models": sorted({m for t in trials for m in (t["arms"]["a"]["model"], t["arms"]["b"]["model"]) if m}),
        "worker_versions": worker_versions,
        "scope": {"experiment_created": exp.get("created"), "render": exp.get("render"), "templates": exp.get("templates"),
                  "treatments": {s: {k: exp[s].get(k) for k in ("spec", "kind", "sha256", "version")} for s in "ab"},
                  "rewriter": _settings(exp.get("rewriter")), "judge": _settings(exp.get("judge")),
                  **({"selector": _settings(exp["selector"]), "worker_policy": exp["worker_policy"]}
                     if exp.get("worker_policy") else {}),
                  **({"reviewer": _settings(exp["reviewer"]), "native_review": exp["native_review"]}
                     if exp.get("native_review") else {}), "task_types": dict(sorted(types.items())), "untyped_tasks": untyped,
                  "materials": dict(Counter((s.get("set") or "unnamed") if s else "interactive" for s in map(_source,used))),
                  **{k:exp.get(k) for k in ("stage","replicates","plan")},
                  "materials_frozen": {k: v for k, v in m.items() if k not in _POPULATION} | {"task_files": len(m["tasks"])}
                  if (m := exp.get("materials")) else None, "first_trial": min((t.get("ts") for t in used if t.get("ts")), default=None),
                  "last_trial": max((t.get("ts") for t in used if t.get("ts")), default=None)}, "trial_ids": ids,
        "task_ids": [_source(t).get("id") for t in used],
        "looked_outside": sum(any(t["arms"][s].get("looked_outside") for s in "ab") for t in used), "briefbench_version": __version__,
    }
    if routing:
        result.update(routing=routing,comparison_usage=usage)
    if exp["b"].get("kind") == "skill":
        a, b, growth, workers = exp["a"], exp["b"], exp.get("growth"), exp.get("workers")
        baseline, candidate = a.get("sha256") or a["spec"], b.get("sha256")
        gates = ((candidate and (a.get("kind") == "original" or a.get("kind") == "skill" and a.get("sha256")),
             "frozen incumbent and candidate required"),
            (candidate != a.get("sha256") and b.get("version"), "distinct, versioned candidate required"),
            (exp.get("stage") in ("test","replication") and (exp.get("plan") or {}).get("commit"),
             "published test or replication required"),
            (result["verdict"]["adopted"] and not interim, "frozen decision rule has not cleared"),
            (not (result["looked_outside"] or result["beyond_plan"] or len(worker_versions)>1 or len(result["worker_models"])>1),
             "review isolation, extra trials or version drift"),
            (not workers or workers["a"] == workers["b"], "matched worker settings required"),
            (not growth or strata and growth.get("candidate") == candidate and growth.get("incumbent") == baseline,
             "screened pair and applicable and harm strata required"))
        missing = blocked + [reason for ok,reason in gates if not ok]
        if linked:
            schedule = assignment(exp, mine)
            if not schedule:
                missing.append("missing, repeated or unplanned task content")
            elif lost := schedule[1]:
                result["failed"]["missing_cases"] = dict(lost)
                missing.append("missing outcomes after the permitted retry")
                if not (interim or stopped):
                    result["failed"]["sensitivity"] = _recount(result, lost)
        if any(exp.get(role) and exp[role].get("version") != v for t in used for role,v in (t.get("versions") or {}).items()):
            missing.append("role version drift")
        replica = exp.get("stage") == "replication"
        if replica:
            missing.extend(_replication(exp, first, entries, result))
        result["brief"] = dict(action="hold" if missing else "review", blocked_by=missing, adopted=False,
                               next="resolve blockers" if missing else "maintainer review" if replica else "independent replication",
                               version=b.get("version"), linked=bool(growth), candidate=candidate, baseline=baseline)
    return result

def _failed(e):
    return e.get("kind") == "failed" and not e.get("aa") and not e.get("only")

def linked_study(study):
    return reviewed_study(study) or study.get("growth") and study.get("stage") in ("test", "replication")

def assignment(study, mine):
    """Next paired file and missing cases, or None for a departure from the frozen order."""
    m, n = study.get("materials") or {}, study["rule"]["trials"]
    if not study.get("strata") or not planned_cases(study, (), set()) or len(m["tasks"]) < n:
        return None
    if set(m["case_strata"][:n]) != {study["strata"][k] for k in ("help","harm")}:
        return None
    buckets = m["brief_cases"] if reviewed_study(study) else m["case_strata"]
    needed, lost, ids = Counter(buckets[:n]), Counter(), set()
    attempts = (e for e in mine if e.get("kind") == "trial" or _failed(e))
    for key, case, group, bucket in zip(m["tasks"], m["cases"], m["case_strata"], buckets):
        if not needed[bucket]:
            continue
        for _ in range(2):
            if (row := next(attempts, None)) is None:
                return key, lost
            source = _source(row)
            if (not row.get("id") or row["id"] in ids or source.get("sha256") != key
                    or source.get("case_sha256") != case or source.get("stratum") != group
                    or reviewed_study(study) and source.get("brief_case")!=bucket):
                return None
            ids.add(row["id"])
            if row["kind"] == "trial":
                needed[bucket] -= 1
                break
        else:
            lost[group] += 1
    return None if next(attempts, None) else ("", lost)

def _recount(result, lost):
    """Protocol §7. Add one outcome per exhausted case in its assigned group, never one per attempt."""
    strata, rule = result["strata"], result["rule"]
    def scenario(side):
        target, harm = (result["by_stratum"][strata[k]].copy() for k in ("help", "harm"))
        for role, group in (("help", target), ("harm", harm)):
            group["trials"] += lost[strata[role]]
            group["wins_" + side] += lost[strata[role]]
            group["sign_test_p"] = sign_test(group["wins_b"], group["wins_a"])
        lower = tango_interval(harm["wins_b"], harm["wins_a"], harm["trials"])[0]
        return dict(state=_by_kind(target, harm, result["trials"] + lost.total(), rule),
                    p=target["sign_test_p"], lower=lower, shown=lower > -strata["margin"])
    a, b = scenario("a"), scenario("b")
    verdict = result["verdict"]
    return dict(a=a, b=b, incomplete=any(s["state"] != verdict["state"] or s["shown"] != verdict["harm_bound"]["shown"] for s in (a,b)))

_POPULATION = {"tasks", "cases", "case_strata", "brief_cases", "request_families", "request_hashes", "request_stems"}


def planned_cases(study, sources, seen):
    """Bind trial content and condition to the same frozen task, at most once per comparison."""
    m = study.get("materials") or {}
    tasks, cases, groups = m.get("tasks", []), m.get("cases"), m.get("case_strata")
    if study.get("growth") and not (cases and groups and (m.get("seed_source") or "").strip()):
        return False
    if reviewed_study(study):
        labels, families = m.get("brief_cases",[]),m.get("request_families",[])
        stems = m.get("request_stems", ())
        if (len(m.get("request_hashes", ()))!=len(tasks)
                or len(stems)!=len(tasks) or len(set(stems))!=len(tasks)
                or len(labels)!=len(tasks) or len(families)!=len(tasks) or len(set(families))!=len(tasks)
                or set(families).intersection(study["growth"]["prior_requests"])
                or set(labels[:study["rule"]["trials"]])!={"match","unrelated","ambiguous"}
                or any(label not in ("match","unrelated","ambiguous")
                       or group!=study["strata"]["help" if label=="match" else "harm"]
                       for label,group in zip(labels,groups))):
            return False
    positions = {key:i for i,key in enumerate(tasks)}
    if any(k in m and (not isinstance(m[k],list) or len(m[k]) != len(tasks)) for k in ("cases","case_strata")):
        return False
    if len(positions) != len(tasks) or cases and len(set(cases)) != len(tasks):
        return False
    for source in sources:
        case, i = source.get("case_sha256"), positions.pop(source.get("sha256"), None)
        if (not case or case in seen or i is None or cases and case != cases[i] or groups and source.get("stratum") != groups[i]):
            return False
        if reviewed_study(study) and source.get("brief_case")!=labels[i]:
            return False
        seen.add(case)
    return True

def _replication(exp, first, entries, result=None):
    """Link two named, separately scored rounds. Never pool their trials or attest human checks."""
    if (not first or first.get("stage") != "test" or first.get("name") != exp.get("replicates") or first["name"] == exp["name"]):
        yield "original test unavailable"
        return
    original = summary(first, entries)
    if original.get("brief", {}).get("action") != "review":
        yield "original test did not clear review checks"
    for side in "ab":
        if any(first[side].get(k) != exp[side].get(k) for k in ("kind","sha256","version")):
            yield f"arm {side} changed"
    keys = ("rule","strata","scoring","templates","render","interview","cap_percent","timeout_s","worker","workers","pin_versions",
            "worker_environment","rewriter","asker","answerer","judge","fidelity_policy","growth")
    if (any(first.get(k) != exp.get(k) for k in keys if result or "worker" in exp or k in exp)
            or result and original["worker_models"] != result["worker_models"]):
        yield "different protocol or agent settings"
    if result and set(original["trial_ids"]).intersection(result["trial_ids"]):
        yield "reused trial identity"
    a, b = (study.get("materials") or {} for study in (first, exp))
    if any(not m.get(k) for m in (a,b) for k in ("tasks","set","generator_sha256","checker_sha256","seed_source")):
        yield "two frozen task populations and seed sources required"
        return
    if any(a.get(k) != b.get(k) for k in (a.keys() | b.keys()) - _POPULATION - {"tasks_sha256", "seed_source"}):
        yield "material set, generator or checker changed"
    if any(set(a.get(k, ())).intersection(b.get(k, ())) for k in ("request_families", "request_stems")):
        yield "repeated requests across the two Brief comparisons"
    if a["seed_source"].strip() == b["seed_source"].strip() or set(a["tasks"]).intersection(b["tasks"]):
        yield "reused seed source or task files"
    seen = set(b.get("cases") or ()) if result is None else set()
    for study in (first,exp):
        used = _used(study, _lines(study, entries))[1] if result or study is first else []
        if not planned_cases(study, map(_source,used), seen):
            yield "missing, repeated or unplanned task content"
            return
    if set(a.get("cases", ())) & set(b.get("cases", ())):
        yield "repeated case in the frozen task lists"

def brief_plan(study, inventory, first, entries, *, prior_requests=()):
    """Check the scheduled cases before reserves. The all-ties scenario is not a power calculation."""
    a, b, rule = study["a"], study["b"], study["rule"]
    n, groups = rule.get("trials"), study["strata"]
    blocked, warnings = [], []
    report = dict(format="brief-plan/1", stage=study["stage"], baseline=a.get("sha256") or a["kind"],
                  candidate=b["sha256"], version=b.get("version"), linked=bool(study.get("growth")),
                  rule=rule, scoring=study["scoring"], strata=groups, cap_percent=study.get("cap_percent"),
                  task_files=len(inventory), blocked_by=blocked, warnings=warnings,
                  fidelity_policy=study.get("fidelity_policy"), model_calls=0, frozen=False, subscription_share=None)
    if reviewed_study(study):
        m = study.get("materials") or {}
        labels = m.get("brief_cases",[])
        report["required_cases"] = dict(match="HELP",unrelated="HARM",ambiguous="HARM")
        report["applicability"] = dict(Counter(labels[:n]))
        report["review"] = "Judge use in both rewrites with outcomes hidden. Check misses, false triggers, added requirements, questions, time and tokens."
        if not n or not groups or not inventory or not (m.get("seed_source") or "").strip():
            blocked.append("Plan fresh --tasks with --seed-source, --rule fixed:N, --scoring check, --net-min and --strata HELP,HARM.")
        if study.get("cap_percent") is None:
            blocked.append("Set --cap for extra median time and tokens.")
        if study.get("fidelity_policy")!={"sample":None,"max_unfaithful":0}:
            blocked.append("Review every rewrite for fidelity and both versions for use.")
        if groups and inventory:
            if set(labels[:n])!={"match","unrelated","ambiguous"} or any(
                    not label or t["stratum"]!=groups["help" if label=="match" else "harm"]
                    for label,t in zip(labels,inventory,strict=True)):
                blocked.append("Use brief_case match in HELP and both unrelated and ambiguous in HARM before reserves.")
            families = m["request_families"]
            stems = [brief_family(t["prompt"]) for t in inventory]
            normalized = set(stems)
            if (len(set(families))!=len(families) or set(families).intersection(study["growth"]["prior_requests"])
                    or stems != m.get("request_stems") or len(normalized) != len(inventory)
                    or normalized.intersection(map(brief_family, prior_requests))):
                blocked.append("Use distinct ordinary requests unseen in the technique study, including reserves.")
    if (review := study.get("fidelity_policy")) and n and review["max_unfaithful"] >= min(n, review["sample"] or n):
        blocked.append("The policy could accept a failed fidelity review for every sampled brief.")
    if study["replicates"]:
        blocked.extend(_replication(study, first, entries))
    if inventory and n:
        cases = study["materials"]["cases"]
        if len(set(cases)) != len(cases):
            blocked.append("Repeated case content in the task list, including reserves.")
        if len(cases) < n:
            blocked.append("Fewer task files than planned trials.")
        counts = Counter(t["stratum"] for t in inventory[:n])
        help_n = counts[groups["help"]] if groups else min(n, len(cases))
        wins = next((k for k in range(1,help_n+1) if decide_fixed(k,0,help_n,rule | {"trials":help_n})=="benefit"), None)
        report.update(applicable=help_n, minimum_wins_without_losses=wins, reserves=max(0,len(cases)-n))
        if wins is None:
            blocked.append("Even all applicable wins cannot clear the fixed rule.")
        if groups:
            other = counts[groups["harm"]]
            lower = tango_interval(0, 0, other)[0]
            report.update(outside=other, lower_if_all_ties=lower)
            if not other:
                blocked.append("No out-of-condition cases in the planned trials.")
            elif lower <= -groups["margin"]:
                warnings.append("All ties outside the condition would not establish the harm bound.")
    return report

def brief_report(result, first, entries):
    """One local, aggregate report. No experiment names, paths, trials, prompts, answers or model outputs."""
    rounds = [summary(first, entries)] if first and first.get("stage") == "test" and first["b"].get("kind") == "skill" else []
    fields = ("brief", "scoring", "trials", "wins_b", "wins_a", "ties", "ties_by_kind", "failed", "excluded", "interim",
              "strata", "by_stratum", "fidelity", "fidelity_review", "interviews", "cap_percent", "extra_cost_median_percent",
              "resource_pairs", "subscription_share", "beyond_plan", "rule", "net_preference", "difference_interval",
              "net_interval", "sign_test_p", "interval_note", "extra_cost_interval_percent")
    return dict(format="brief-report/1", rounds=[{k:r[k] for k in (*fields,"routing","comparison_usage") if k in r} | {
        "stage":r["scope"]["stage"], "harm_bound":r["verdict"]["harm_bound"], "state":r["verdict"]["state"]} for r in [*rounds,result]])

def _settings(role: dict | None) -> dict | None:
    return {k: role.get(k) for k in ("agent", "vendor", "model", "version")} if role else None

_TEXT = json.loads(files("briefbench").joinpath("score_text.json").read_bytes())

def _verdict(s: dict, exp: dict) -> str:
    verdict, rule = s["verdict"], exp["rule"]
    state, blocked = verdict["state"], verdict["blocked_by"]
    if "duplicate trial identity" in blocked:
        return "duplicate trial identity. Repeated records invalidate the comparison. Review the original log."
    cost = f", but {' and '.join(blocked)}, so it is not adopted." if blocked else ", and its extra cost is within your cap."
    if rule_kind(rule) != "fixed":
        return _TEXT["two-step"][state].format(rule=rule, cost=cost, **verdict)
    where = " where B should help" if exp.get("strata") else ""
    if state == "collecting":
        look = f", or at the halfway look after {n} trials{where}" if (n := rule.get("futility_at")) else ""
        return _TEXT["fixed"][state].format(trials=s["trials"], planned=rule["trials"], look=look)
    if stop := verdict["stopped"]:
        return _TEXT["fixed"]["futility"].format(where=where, note=s["interval_note"], **stop)
    if strata := exp.get("strata"):
        helped, hurt = (s["by_stratum"].get(strata[role]) or _effect([], False, True) for role in ("help", "harm"))
        harm = state == "harm" and hurt["wins_a"] > hurt["wins_b"] and hurt["sign_test_p"] <= rule["alpha"]
        group, name = (hurt, strata["harm"]) if harm else (helped, strata["help"])
        bound = verdict["harm_bound"]
        shown = _TEXT["strata"]["shown"].format(name=strata["harm"], margin=strata["margin"] * 100) if bound and bound["shown"] else ""
        points = _points(group["difference"]) if state == "below-threshold" else None
        text = _TEXT["strata"][state].format(name=name, shown=shown, cost=cost, minimum=rule["net_min"] * 100, points=points, **group)
    else:
        group = s
        text = _TEXT["fixed"][state].format_map(s | {"trials": rule["trials"], "cost": cost})
    if state == "no-difference" and (group["trials"] if strata else s["scoring"] == "check"):
        lo, hi = group["difference_interval"]
        text += _TEXT["interval"].format(lo=_points(lo), hi=_points(hi))
    return text

def _effect_lines(e: dict, check_only: bool, indent: str = "") -> list[str]:
    """Each arm's pass rate, the difference with its intervals and the sign test, for one group of trials."""
    lines = []
    if rates := e["pass_rates"]:
        lines.append("Pass rates under the check, with exact 95% intervals: " + ", ".join(
            f"{side.upper()} {r['passed']} of {r['of']} ({r['interval'][0]:.0%} to {r['interval'][1]:.0%})"
            for side, r in rates.items()) + ".")
    if (net := e["difference"]) is not None:
        values = (net, *e["difference_interval"], *e["net_interval"])
        fields = ("difference", "lo", "hi", "low", "high")
        display = dict(zip(fields, map(_points, values) if check_only else values, strict=True))
        lines.append(_TEXT["pass-rate" if check_only else "net"].format_map(display))
    if e["sign_test_p"] is not None:
        decided = e["wins_b"] + e["wins_a"]
        rate = _TEXT["rate"].format_map(e) if decided else "n/a"
        lines.append(_TEXT["sign"].format(decided=decided, p=e["sign_test_p"], rate=rate))
    return [indent + line for line in lines]

def _kind_lines(name: str, e: dict | None, check_only: bool, bound: dict | None) -> list[str]:
    """One kind of task's trials, its comparison and, where B could hurt, the bound on the loss."""
    if not e:
        return [f"{name}: no trials yet."]
    lines = [f"{name}: {e['trials']} trial{'s' if e['trials'] != 1 else ''}. B won {e['wins_b']}, A won "
             f"{e['wins_a']}, {e['ties']} tie{'s' if e['ties'] != 1 else ''}."]
    lines += _effect_lines(e, check_only, "  ")
    if bound and bound["stratum"] == name:
        text = _TEXT["harm-shown" if bound["shown"] else "harm-open"]
        lines.append(text.format(margin=bound["margin"] * 100, lower=bound["lower"] * 100, loss=-bound["lower"] * 100))
    return lines

def report(exp: dict, entries: list[dict], *, result=None) -> str:
    s = result or summary(exp, entries)
    worker, stage = s["worker"], stage_text(exp)
    lines = [f"Experiment {s['experiment']}{f' ({stage})' if stage else ''}: A is {s['a']}, B is {s['b']}; worker "
             f"{worker['agent']}, model {worker['model'] or 'the CLI default'}."]
    if route := s.get("brief"):
        lines.append("Brief · " + (", ".join(route["blocked_by"]) or "private copy with --stage-brief · next " + route["next"])
                     + ". Product adoption requires separate approval.")
    kinds, check_only = s["ties_by_kind"], s["scoring"] == "check"
    if check_only:
        lines.append("Scored by the check alone: an arm wins only when it passes and the other fails.")
    if set(materials := s["scope"]["materials"]) - {"interactive"}:
        counts = ", ".join(f"{name} ({n} trial{'s' if n != 1 else ''})" for name,n in sorted(materials.items()))
        lines.append(f"Materials: {counts}." + (" More than one kind: a finding holds for each apart, never pooled." if len(materials)>1 else ""))
    if s["looked_outside"]:
        lines.append(_TEXT["outside"].format_map(s))
    shown = ([f"{kinds[k]} {TIE_KINDS[k]}" for k in ("both_passed", "both_failed")] if check_only and s["ties"]
             else [f"{kinds[k]} {TIE_KINDS[k]}" for k in ("both_acceptable", "both_unacceptable")]
             if kinds["both_acceptable"] + kinds["both_unacceptable"] else [])
    shown += [f"{kinds['not_recorded']} not recorded"] if shown and kinds["not_recorded"] else []
    tie_kinds = f" ({', '.join(shown)})" if shown else ""
    lines.append(_TEXT["trials"].format(detail=tie_kinds, **s))
    if n := s["beyond_plan"]:
        after = ("the halfway look stopped the test" if s["verdict"]["stopped"] else
                 f"the planned {exp['rule']['trials']}" if rule_kind(exp["rule"]) == "fixed" else "the rule's verdict")
        lines.append(_TEXT["beyond"].format(n=n, plural="" if n == 1 else "s", after=after))
    if s["interim"]:
        lines.append(_TEXT["interim"].format_map(exp["rule"]))
    overall, strata, bound = s | {"difference": s["net_preference"]}, s["strata"], s["verdict"]["harm_bound"]
    names = [strata["help"], strata["harm"]] if strata else []
    names += sorted(set(s["by_stratum"]) - set(names))
    blocks = [line for name in names for line in _kind_lines(name, s["by_stratum"].get(name), check_only, bound)]
    if strata:              # the kinds of task come first: the rule tests one and bounds the loss in the other
        lines.append(_TEXT["kinds"].format(points=strata["margin"] * 100, **strata))
        pooled = _effect_lines(overall, check_only, "  ")
        lines += blocks + (["Both kinds together, for description only:"] + pooled if pooled else [])
    else:
        lines += _effect_lines(overall, check_only)
        lines += ["By kind of task, for description only:"] + blocks if blocks else []
    verdict = _verdict(s, exp)
    if (s.get("brief") or not s["verdict"]["adopted"]) and verdict.startswith("adopt B."):
        verdict = "B reached the win threshold." + verdict.removeprefix("adopt B.")
    lines.append("Verdict: " + verdict)
    if usage := s.get("comparison_usage"):
        lines.append(f"All attempts and requester turns · {usage['recorded_calls']} recorded calls · "
                     f"{usage['known_tokens']} known tokens · incomplete {usage['incomplete']}")
    for group,r in s.get("routing",{}).items():
        lines.append(f"{group} · {r['trials']} pairs · current {r['a']['routing']} · candidate {r['b']['routing']} · "
                     f"edits {r['a']['edits']} vs {r['b']['edits']} · questions {r['a']['questions']} vs {r['b']['questions']} · "
                     f"added questions {r['extra_questions']} · newly edited requests {r['extra_edits']} · "
                     f"gains {r['gains']} · losses {r['losses']} · "
                     f"median overhead (%) {r['extra_median_percent']}")
    if check := s["failed"].get("sensitivity"):
        lines.append(f"Missing cases {sum(s['failed']['missing_cases'].values())} · "
                     + ("incomplete" if check["incomplete"] else "unchanged under both recounts"))
        for side in "ab":
            r = check[side]
            lines.append(f"All missing to {side.upper()} · {r['state']} · p = {r['p']:.4f} · harm lower bound {r['lower']*100:.2f} pp")
    for side in "ab":
        if f := s["fidelity"][side]:
            reading = _TEXT["fidelity"].format_map(f) if f["reviewed"] else "none yet."
            lines.append(f"Fidelity reviews of {side.upper()}'s briefs: {reading}")
    for side, found in (s["interviews"] or {}).items():
        kinds = "; ".join(f"{k} {v['started']} of {v['trials']}" for k, v in found["by_stratum"].items())
        lines.append(_TEXT["interview"].format(side=side.upper(), detail=f" ({kinds})" if kinds else "",
                                               plural="" if found["questions"] == 1 else "s", **found))
        p = s["prompt_preservation"][side]
        lines.append(f"{side.upper()} without questions · {p['unchanged']} unchanged, {p['changed']} changed, {p['unknown']} unknown.")
    cost, bands = s["extra_cost_median_percent"], s["extra_cost_interval_percent"] or {}
    lines.append("Median extra cost of B over A, briefing included: " + "; ".join(
        (f"{cost[name]:+.0f}% {name}" + (f", 95% interval {band[0]:+.0f}% to {band[1]:+.0f}%"
                                          if (band := bands.get(name)) else ""))
        if cost[name] is not None else f"{name} not reported" for name in ("time", "tokens")) + f". Your cap: {s['cap_percent']:g}%.")
    for key, counts in s["resource_pairs"].items():
        if counts["unavailable"] or exp.get("workers") or exp.get("worker_policy") or exp.get("native_review") or s.get("brief"):
            lines.append(_TEXT["cost"].format(key=key, **counts))
    if judge := s["judge"]:
        shown = (f"; 95% interval {judge['interval'][0]:.0%} to {judge['interval'][1]:.0%}" if judge["judged"] else "")
        lines.append(_TEXT["judge"].format(agreement=_pct(judge["agreed"], judge["judged"]), interval=shown))
    else:
        lines.append("Judge: off.")
    lines.append(_TEXT["longer"].format(share=_pct(s["longer_diff_won"]["won"], s["longer_diff_won"]["of"])))
    if not check_only:
        lines.append(_TEXT["guesses"].format(share=_pct(s["guesses"]["right"], s["guesses"]["of"])))
    noise = s["noise_checks"]
    lines.append(_TEXT["noise"].format_map(noise))
    if check_only and noise["count"]:
        lines.append(_TEXT["calibration"].format_map(noise) + "".join(
            _TEXT["calibration-kind"].format(kind=kind, **c) for kind, c in noise["by_stratum"].items()))
    failed = s["failed"]
    considered = s["excluded"] + s["trials"] + s["beyond_plan"] + failed["trials"] - failed["rerun"]
    lines.append(_TEXT["failed"].format(excluded=s["excluded"], considered=considered, **failed)
                 + (f", {failed['rerun']} of them rerun on the same task" if failed["rerun"] else "")
                 + (f"; failed noise checks: {failed['noise_checks']}" if failed["noise_checks"] else "") + ".")
    for key in ("worker_models", "worker_versions"):
        if len(s[key]) > 1:
            lines.append(_TEXT[key].format(versions=", ".join(s[key])))
    return "\n".join(lines)
