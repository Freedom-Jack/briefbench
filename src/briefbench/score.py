"""briefbench score: one experiment's report, computed from the log. Vendor-neutral."""
import random
from collections import Counter
from statistics import median

from . import __version__
from .errors import require
from .experiment import RENDERS_STAND_IN, rule_kind, stage_text
from .log import metered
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
    queue = [t for t in _chosen(exp, used) if not _complete(_review(t, "b", made))]
    random.Random(f"{exp['name']}:{exp.get('created')}:order").shuffle(queue)
    return queue, None

def _is_skill(t: dict) -> bool:
    return t.get("kind") == "skill" or t["spec"] == "brief" or t["spec"].startswith("skill:")

def _interviews(exp, trials):
    """Compare recorded deliveries only when the skill did not ask. Keep evidence exports unchanged."""
    interviews, preservation = {}, {}
    def normalize(text):
        return text.replace("\r\n", "\n").removesuffix("\n")
    for side in "ab":
        spec = exp[side]["spec"]
        def interview(t):
            return ((t.get("task") or {}).get("interview") or {}).get(spec)
        def counts(rows):
            return dict(trials=len(rows), started=sum(interview(t)["turns"] > 0 for t in rows),
                        capped=sum(bool(interview(t)["capped"]) for t in rows),
                        questions=sum(q.get("skill") == spec for t in rows for q in t["task"].get("questions") or []))
        def edits(rows):
            texts = [(t["task"].get("prompt"), (t.get("prompts") or {}).get(side)) for t in rows]
            same = [normalize(a) == normalize(b) for a,b in texts if isinstance(a,str) and isinstance(b,str)]
            return dict(unchanged=sum(same), changed=same.count(False), unknown=len(rows)-len(same))
        if _is_skill(exp[side]) and (rows := [t for t in trials if interview(t) is not None]):
            interviews[side] = _grouped(rows, counts)
            preservation[side] = _grouped([t for t in rows if interview(t)["turns"] == 0], edits)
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
                  "materials_frozen": {k: v for k, v in m.items() if k not in ("tasks","cases","case_strata")} | {"task_files": len(m["tasks"])}
                  if (m := exp.get("materials")) else None, "first_trial": min((t.get("ts") for t in used if t.get("ts")), default=None),
                  "last_trial": max((t.get("ts") for t in used if t.get("ts")), default=None)}, "trial_ids": ids,
        "task_ids": [_source(t).get("id") for t in used],
        "looked_outside": sum(any(t["arms"][s].get("looked_outside") for s in "ab") for t in used), "briefbench_version": __version__,
    }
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
    return study.get("growth") and study.get("stage") in ("test", "replication")

def assignment(study, mine):
    """Next paired file and missing cases, or None for a departure from the frozen order."""
    m, n = study.get("materials") or {}, study["rule"]["trials"]
    if not study.get("strata") or not planned_cases(study, (), set()) or len(m["tasks"]) < n:
        return None
    needed, lost, ids = Counter(m["case_strata"][:n]), Counter(), set()
    if set(needed) != {study["strata"][k] for k in ("help","harm")}:
        return None
    attempts = (e for e in mine if e.get("kind") == "trial" or _failed(e))
    for key, case, group in zip(m["tasks"], m["cases"], m["case_strata"]):
        if not needed[group]:
            continue
        for _ in range(2):
            if (row := next(attempts, None)) is None:
                return key, lost
            source = _source(row)
            if (not row.get("id") or row["id"] in ids or source.get("sha256") != key
                    or source.get("case_sha256") != case or source.get("stratum") != group):
                return None
            ids.add(row["id"])
            if row["kind"] == "trial":
                needed[group] -= 1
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

def planned_cases(study, sources, seen):
    """Bind trial content and condition to the same frozen task, at most once per comparison."""
    m = study.get("materials") or {}
    tasks, cases, groups = m.get("tasks", []), m.get("cases"), m.get("case_strata")
    if study.get("growth") and not (cases and groups and (m.get("seed_source") or "").strip()):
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
    if any(a.get(k) != b.get(k) for k in a.keys() | b.keys() if k not in ("tasks","tasks_sha256","seed_source","cases","case_strata")):
        yield "material set, generator or checker changed"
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

def brief_plan(study, inventory, first, entries):
    """Check the scheduled cases before reserves. The all-ties scenario is not a power calculation."""
    a, b, rule = study["a"], study["b"], study["rule"]
    n, groups = rule.get("trials"), study["strata"]
    blocked, warnings = [], []
    report = dict(format="brief-plan/1", stage=study["stage"], baseline=a.get("sha256") or a["kind"],
                  candidate=b["sha256"], version=b.get("version"), linked=bool(study.get("growth")),
                  rule=rule, scoring=study["scoring"], strata=groups, cap_percent=study.get("cap_percent"),
                  task_files=len(inventory), blocked_by=blocked, warnings=warnings,
                  fidelity_policy=study.get("fidelity_policy"), model_calls=0, frozen=False, subscription_share=None)
    if (review := study.get("fidelity_policy")) and review["max_unfaithful"] >= min(n, review["sample"] or n):
        blocked.append("The policy could accept a failed fidelity review for every sampled brief.")
    if study["replicates"]:
        blocked.extend(_replication(study, first, entries))
    if inventory:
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
    return dict(format="brief-report/1", rounds=[{k:r[k] for k in fields} | {
        "stage":r["scope"]["stage"], "harm_bound":r["verdict"]["harm_bound"], "state":r["verdict"]["state"]} for r in [*rounds,result]])

def _settings(role: dict | None) -> dict | None:
    return {k: role.get(k) for k in ("agent", "vendor", "model", "version")} if role else None

def _verdict(s: dict, exp: dict) -> str:
    if "duplicate trial identity" in (v := s["verdict"])["blocked_by"]:
        return "duplicate trial identity. Repeated records invalidate the comparison. Review the original log."
    state, wins, pairs, p = v["state"], v["rule_wins"], v["rule_pairs"], s["sign_test_p"]
    stopped = (f", but {' and '.join(v['blocked_by'])}, so it is not adopted." if v["blocked_by"]
               else ", and its extra cost is within your cap.")
    if rule_kind(rule := exp["rule"]) == "fixed":
        planned, look = rule["trials"], rule.get("futility_at")
        where = " where B should help" if exp.get("strata") else ""
        if state == "collecting":
            check = f", or at the halfway look after {look} trials{where}" if look else ""
            return (f"none yet. {s['trials']} of the {planned} trials the rule tests at once are in. "
                    f"By design it looks only when all are in{check}.")
        if stop := v["stopped"]:
            return (f"no difference shown: the test stopped at the halfway look fixed in advance. Of the first "
                    f"{stop['looked_at']} trials{where}, B won "
                    f"{stop['wins_b']} and A won {stop['wins_a']}, and B needed more wins than A to go on. That means "
                    "no large effect was found, not that there is none. " + s["interval_note"])
        if strata := exp.get("strata"):
            return _verdict_by_kind(s, strata, rule, stopped)
        b, a, net = s["wins_b"], s["wins_a"], s["net_preference"]
        if state == "no-difference":
            band = _pass_interval(s["difference_interval"]) if s["scoring"] == "check" else ""
            return (f"no difference shown. Over {planned} trials B won {b} and A won {a} (p = {p:.4f}). "
                    "That means no large effect was found, not that there is none." + band)
        if state == "harm":
            return f"B is worse. A won {a} to B's {b} over {planned} trials (p = {p:.4f})."
        if state == "below-threshold":
            return f"not adopted. B won {b} to {a} (p = {p:.4f}), but its net preference, {net:+.2f}, is under the frozen {rule['net_min']:g}."
        return f"adopt B. It won {b} to {a} over {planned} trials (p = {p:.4f}, net preference {net:+.2f}), which the rule fixed in advance accepts" + stopped
    first, second = rule["first"], rule["second"]
    return {"collecting": f"none yet. {pairs} of the {first} decided pairs needed for the first look.",
        "continue": f"continue. B won {wins} of {pairs} decided pairs so far. The rule waits for {second} decided pairs.",
        "no-difference": f"too few decided pairs to test: {pairs} of {rule['max_trials']} trials were decided, and the "
                         f"rule needs {first}. The sign test above only describes them.",
        "stop": f"not adopted. B won {wins} of {pairs} decided pairs, short of the rule. That means no large effect "
                "was found, not that there is none.",
        "adopt": f"adopt B. It won {wins} of {pairs} decided pairs, which the rule fixed in advance accepts" + stopped,
    }[state]

def _pass_interval(band):
    return " The 95% interval for the difference in pass rate runs from " + " to ".join(map(_points,band)) + " points."

def _verdict_by_kind(s: dict, strata: dict, rule: dict, stopped: str) -> str:
    none = _effect([], False, True)
    helped, hurt = (s["by_stratum"].get(strata[role]) or none for role in ("help", "harm"))
    state, bound = s["verdict"]["state"], s["verdict"]["harm_bound"]
    where = (f"where B should help ({strata['help']}), over {helped['trials']} trials B won {helped['wins_b']} and A "
             f"won {helped['wins_a']} (p = {helped['sign_test_p']:.4f})")
    if state == "harm":
        hurt_worse = hurt["wins_a"] > hurt["wins_b"] and hurt["sign_test_p"] <= rule["alpha"]
        name, worse = (strata["harm"], hurt) if hurt_worse else (strata["help"], helped)
        return (f"B is worse on {name}: A won {worse['wins_a']} to B's {worse['wins_b']} over {worse['trials']} trials "
                f"(p = {worse['sign_test_p']:.4f}).")
    if state == "no-difference":
        band = _pass_interval(helped["difference_interval"]) if helped["trials"] else ""
        return f"no difference shown {where}. That means no large effect was found, not that there is none." + band
    if state == "below-threshold":
        return (f"not adopted. W{where[1:]}, but the difference there, {_points(helped['difference'])} points, is "
                f"under the frozen {rule['net_min'] * 100:g}.")
    shown = (f", and where it could hurt ({strata['harm']}) no loss over {strata['margin'] * 100:g} points is shown"
             if bound and bound["shown"] else "")
    return f"adopt B. W{where[1:]}{shown}, which the rule fixed in advance accepts" + stopped

def _effect_lines(e: dict, check_only: bool, indent: str = "") -> list[str]:
    """Each arm's pass rate, the difference with its intervals and the sign test, for one group of trials."""
    lines = []
    if rates := e["pass_rates"]:
        lines.append("Pass rates under the check, with exact 95% intervals: " + ", ".join(
            f"{side.upper()} {r['passed']} of {r['of']} ({r['interval'][0]:.0%} to {r['interval'][1]:.0%})"
            for side, r in rates.items()) + ".")
    if (net := e["difference"]) is not None:
        (lo, hi), (t_lo, t_hi) = e["net_interval"], e["difference_interval"]
        lines.append(f"Difference in pass rate (B minus A): {_points(net)} points, 95% interval {_points(t_lo)} to "
                     f"{_points(t_hi)} points (Tango); conservative interval {_points(lo)} to {_points(hi)} points."
                     if check_only else
                     f"Net preference for B (wins minus losses, over all trials): {net:+.2f}, 95% interval {t_lo:+.2f} "
                     f"to {t_hi:+.2f} (Tango); conservative 95% interval {lo:+.2f} to {hi:+.2f}.")
    if e["sign_test_p"] is not None:
        decided = e["wins_b"] + e["wins_a"]
        lines.append(f"Sign test on {decided} decided pairs: p = {e['sign_test_p']:.4f}; B's win rate "
                     + (f"{e['win_rate']:.0%}, 95% interval {e['win_rate_interval'][0]:.0%} to "
                        f"{e['win_rate_interval'][1]:.0%}." if decided else "n/a."))
    return [indent + line for line in lines]

def _kind_lines(name: str, e: dict | None, check_only: bool, bound: dict | None) -> list[str]:
    """One kind of task's trials, its comparison and, where B could hurt, the bound on the loss."""
    if not e:
        return [f"{name}: no trials yet."]
    lines = [f"{name}: {e['trials']} trial{'s' if e['trials'] != 1 else ''}. B won {e['wins_b']}, A won "
             f"{e['wins_a']}, {e['ties']} tie{'s' if e['ties'] != 1 else ''}."]
    lines += _effect_lines(e, check_only, "  ")
    if bound and bound["stratum"] == name:
        margin = f"{bound['margin'] * 100:g}"
        lines.append(f"  No loss over {margin} points shown: the 95% interval's lower end is {_points(bound['lower'])} "
                     "points." if bound["shown"] else
                     f"  A loss of up to {-bound['lower'] * 100:.0f} points is not ruled out; at most {margin} are " "accepted.")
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
        lines.append(f"In {s['looked_outside']} trial(s) an agent names a folder it must not read. "
                     "Review the log. If it confirms the look, that arm counts as failing its check (protocol §7).")
    shown = ([f"{kinds[k]} {TIE_KINDS[k]}" for k in ("both_passed", "both_failed")] if check_only and s["ties"]
             else [f"{kinds[k]} {TIE_KINDS[k]}" for k in ("both_acceptable", "both_unacceptable")]
             if kinds["both_acceptable"] + kinds["both_unacceptable"] else [])
    shown += [f"{kinds['not_recorded']} not recorded"] if shown and kinds["not_recorded"] else []
    tie_kinds = f" ({', '.join(shown)})" if shown else ""
    lines.append(f"Trials: {s['trials']}. B won {s['wins_b']}, A won {s['wins_a']}, {s['ties']} ties{tie_kinds}.")
    if s["beyond_plan"]:
        after = ("the halfway look stopped the test" if s["verdict"]["stopped"] else
                 f"the planned {exp['rule']['trials']}" if rule_kind(exp["rule"]) == "fixed" else "the rule's verdict")
        lines.append(f"{s['beyond_plan']} more trial{'s' if s['beyond_plan'] != 1 else ''} came after {after}; "
                     "they are not part of the test.")
    if s["interim"]:
        lines.append(f"The test waits for all {exp['rule']['trials']} trials; until then the report shows no p-value, "
                     "win rate or interval, so it can't tempt an early stop.")
    overall, strata, bound = s | {"difference": s["net_preference"]}, s["strata"], s["verdict"]["harm_bound"]
    names = [strata["help"], strata["harm"]] if strata else []
    names += sorted(set(s["by_stratum"]) - set(names))
    blocks = [line for name in names for line in _kind_lines(name, s["by_stratum"].get(name), check_only, bound)]
    if strata:              # the kinds of task come first: the rule tests one and bounds the loss in the other
        lines.append(f"Kinds of task, tested apart: {strata['help']}, where B should help, is tested; {strata['harm']}, "
                     f"where it could hurt, must show no loss over {strata['margin'] * 100:g} points.")
        pooled = _effect_lines(overall, check_only, "  ")
        lines += blocks + (["Both kinds together, for description only:"] + pooled if pooled else [])
    else:
        lines += _effect_lines(overall, check_only)
        lines += ["By kind of task, for description only:"] + blocks if blocks else []
    verdict = _verdict(s, exp)
    if (s.get("brief") or not s["verdict"]["adopted"]) and verdict.startswith("adopt B."):
        verdict = "B reached the win threshold." + verdict.removeprefix("adopt B.")
    lines.append("Verdict: " + verdict)
    if check := s["failed"].get("sensitivity"):
        lines.append(f"Missing cases {sum(s['failed']['missing_cases'].values())} · "
                     + ("incomplete" if check["incomplete"] else "unchanged under both recounts"))
        for side in "ab":
            r = check[side]
            lines.append(f"All missing to {side.upper()} · {r['state']} · p = {r['p']:.4f} · harm lower bound {r['lower']*100:.2f} pp")
    for side in "ab":
        if f := s["fidelity"][side]:
            lines.append(f"Fidelity reviews of {side.upper()}'s briefs: "
                         + (f"{f['failed']} of {f['reviewed']} failed (added {f['added']}, dropped {f['dropped']}, "
                            f"changed {f['changed']})." if f["reviewed"] else "none yet."))
    for side, found in (s["interviews"] or {}).items():
        kinds = "; ".join(f"{k} {v['started']} of {v['trials']}" for k, v in found["by_stratum"].items())
        lines.append(f"{side.upper()}'s skill interviewed, asking at least one question, in {found['started']} of "
                     f"{found['trials']} trials" + (f" ({kinds})" if kinds else "") + f", with {found['questions']} "
                     f"question{'s' if found['questions'] != 1 else ''} in all; the safety stop on turns ended " f"{found['capped']}.")
        p = s["prompt_preservation"][side]
        lines.append(f"{side.upper()} without questions · {p['unchanged']} unchanged, {p['changed']} changed, {p['unknown']} unknown.")
    cost, bands = s["extra_cost_median_percent"], s["extra_cost_interval_percent"] or {}
    lines.append("Median extra cost of B over A, briefing included: " + "; ".join(
        (f"{cost[name]:+.0f}% {name}" + (f", 95% interval {band[0]:+.0f}% to {band[1]:+.0f}%"
                                          if (band := bands.get(name)) else ""))
        if cost[name] is not None else f"{name} not reported" for name in ("time", "tokens")) + f". Your cap: {s['cap_percent']:g}%.")
    for key, counts in s["resource_pairs"].items():
        if counts["unavailable"] or exp.get("workers") or exp.get("worker_policy") or exp.get("native_review") or s.get("brief"):
            lines.append(f"B {key} · {counts['lower']} lower, {counts['equal']} equal, {counts['higher']} higher, "
                         f"{counts['unavailable']} unavailable. Subscription share unknown.")
    if judge := s["judge"]:
        shown = (f"; 95% interval {judge['interval'][0]:.0%} to {judge['interval'][1]:.0%}" if judge["judged"] else "")
        lines.append(f"Judge, which never decides a trial: agreed with your pick in "
                     f"{_pct(judge['agreed'], judge['judged'])}{shown}.")
    else:
        lines.append("Judge: off.")
    lines.append(f"The longer diff won {_pct(s['longer_diff_won']['won'], s['longer_diff_won']['of'])} decided pairs "
                 "with diffs of different sizes.")
    if not check_only:                  # with the check alone nobody picks, so nobody guesses
        lines.append(f"Your guesses of which side got B: {_pct(s['guesses']['right'], s['guesses']['of'])} right; "
                     "about half means the blinding holds.")
    noise = s["noise_checks"]
    lines.append(f"Noise checks (A against A): {noise['count']}, with a winner in {noise['with_winner']}; often a "
                 "winner there means high noise.")
    if check_only and noise["count"]:                 # a calibration: the plain prompt's failures and its noise
        lines.append(f"As a calibration: A's runs passed the check in {noise['runs_passed']} of {noise['runs']}, and "
                     f"its two runs disagreed on {noise['with_winner']} of {noise['count']} tasks."
                     + "".join(f" {kind}: {c['runs_passed']} of {c['runs']} runs passed, {c['with_winner']} of "
                               f"{c['count']} tasks disagreed." for kind, c in noise["by_stratum"].items()))
    failed = s["failed"]
    considered = s["excluded"] + s["trials"] + s["beyond_plan"] + failed["trials"] - failed["rerun"]
    lines.append(f"Excluded tasks: {s['excluded']} of {considered} considered. Failed trials, where a step such as "
                 f"the headless rewrite failed before a comparison: {failed['trials']}"
                 + (f", {failed['rerun']} of them rerun on the same task" if failed["rerun"] else "")
                 + (f"; failed noise checks: {failed['noise_checks']}" if failed["noise_checks"] else "") + ".")
    if len(s["worker_models"]) > 1:
        lines.append(f"The worker's model changed during the experiment ({', '.join(s['worker_models'])}): results "
                     "from before a change are stale.")
    if len(s["worker_versions"]) > 1:
        lines.append(f"The worker CLI's version changed during the experiment ({', '.join(s['worker_versions'])}): "
                     "its built-in instructions may have changed too.")
    return "\n".join(lines)
