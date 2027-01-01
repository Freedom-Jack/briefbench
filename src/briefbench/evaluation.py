"""Offline article review. Each comparison has one frozen population and one primary outcome."""
from collections import Counter, defaultdict
from datetime import date
import re
from sys import float_info
from statistics import median

from . import admission
from .errors import require
from .paired_session import digest

ROLES = {"preference": "record preference", "requirement": "check both arms",
         "delivery": "record added work", "method": "needs an independent outcome", "effect": "research",
         "input":"preserve task input", "hold":"hold for the recorded reason", "personal":"leave outside the shared bank",
         "exclusion":"preserve the exclusion"}
LAYERS = ("correctness", "quality", "use")
FIELDS = ("basis", "outcome", "scope", "primary", "population", "signal", "ordinary", "unit", "until",
          "measure", "direction", "minimum", "harm", "resources", "stop", "observer", "counterexample")
SCOPES = {"specialist": "applicable panel", "general": "core and applicable panel",
          "recommendation": "conditional recommendation against ordinary policy", "brief": "candidate against current brief"}
POLICIES = ("recommendation", "brief")


def magnitude(value):
    return type(value) in (int, float) and 0 <= value <= float_info.max


def validate_caps(caps):
    require(isinstance(caps,dict) and caps and caps.keys()<={"calls","tokens","seconds"}
            and all(magnitude(v) and 0<v<=10**12 and (k=="seconds" or type(v) is int) for k,v in caps.items()),
            "Freeze positive resource caps.")
    return caps


USE_UNITS = ("minutes", "seconds", "corrections", "errors", "tasks", "edits", "abandonments", "decisions", "recalled", "weekly_points", "window_points", "tokens")


def use_guard(spec):
    """Freeze acceptable cost and a hard stop on the same paired outcome, independent of the primary."""
    if "use_guard" not in spec:
        return None
    guard = spec["use_guard"]
    require(isinstance(guard,dict) and guard.keys()=={"scale","direction","tolerance","stop"}
            and guard["scale"] in USE_UNITS and guard["direction"] in ("less","more")
            and all(magnitude(guard[k]) for k in ("tolerance","stop"))
            and guard["tolerance"] < guard["stop"] <= 10**12
            and (spec.get("primary")!="use" or all(guard[k]==spec.get(k) for k in ("scale","direction"))),
            "Freeze the use measure, acceptable deterioration and a larger stop threshold in its original unit.")
    return guard


def success_floor(spec):
    """Only counts of extra correct tasks can be compared with target wins."""
    explicit = spec.get("minimum_wins")
    if explicit is not None:
        require(type(explicit) is int and explicit>0 and spec["primary"]=="correctness",
                "Use a positive number of extra target successes for correctness.")
    text = spec.get("minimum","").strip().lower()
    words = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
    amount = re.match(r"^(?:at least |minimum |至少(?:多|净胜)?)?(\d+|[a-z]+)\s*(?:(?:extra|more|additional|net)\s+)?(?:win|success|resol|correct|pass|task|题|次|个)",text)
    if not amount:
        return explicit
    value = amount[1]
    count = int(value) if value.isdecimal() else words.index(value) if value in words else None
    require(count is None or count>0 and explicit in (None,count), "The numeric and written success thresholds disagree.")
    return count or explicit


def admit(candidate, text, item):
    spec = candidate["evaluation"]
    host = candidate.get("host")
    if host:
        spec = {k:v for k,v in spec.items() if k not in ("reason","imitation","timing")}
    require(isinstance(spec, dict) and spec.get("role") in ROLES
            and not spec.keys() - {"role", "affected", "scale", "minimum_delta", "caps", "use_guard", "minimum_wins", "minimum_gains", "direct_use", "readers_per_answer", *FIELDS}
            and all(isinstance(v, str) and 0 < len(v.strip()) <= 2048
                    for k, v in spec.items() if k not in ("affected", "minimum_delta","caps","use_guard","minimum_wins","minimum_gains","direct_use","readers_per_answer")),
            "Use one reviewed role and plain evaluation fields per candidate.")
    role = spec["role"]
    row = dict(role=role, decision=ROLES[role], criteria=digest(candidate["evaluation"]))
    if host:
        row["admission"] = host
        if host["role"]=="hypothesis":
            return dict(row,decision="reviewer hypothesis",reason=admission.RULES["reasons"]["hypothesis"])
    if role != "effect":
        require(len(spec) == 1, "Separate any outcome claim from preferences, requirements, delivery or method.")
        return row
    for key, choices in (("basis", ("posted", "context", "hypothesis")), ("scope", SCOPES), ("primary", LAYERS),
                         ("direction", ("more", "less")), ("scale", USE_UNITS + ("defects","points"))):
        require(key not in spec or spec[key] in choices, "Unknown outcome basis, scope, layer, scale or direction.")
        row[key] = spec.get(key)
    affected = spec.get("affected", [])
    require(isinstance(affected, list) and all(isinstance(k, str) for k in affected)
            and len(set(affected)) == len(affected) <= 32, "List each affected effect once.")
    if guard:=use_guard(spec):
        row["use_guard"] = guard
    if "caps" in spec:
        row["caps"] = validate_caps(spec["caps"])
    if "minimum_delta" in spec:
        delta = spec["minimum_delta"]
        require(row["primary"] in ("quality","use") and row["scale"] and magnitude(delta) and delta > 0,
                "A quantitative threshold needs a positive change and an explicit scale.")
        row["minimum_delta"] = delta
    require(spec.get("basis") not in ("posted","context") or spec.get("outcome", "") in text,
            "Quote the posted outcome or label a hypothesis.")
    if "minimum_wins" in spec or host and spec["primary"]=="correctness" and "minimum" in spec:
        row["minimum_wins"] = success_floor(spec)
    if "minimum_gains" in spec:
        require(host and type(spec["minimum_gains"]) is int and spec["minimum_gains"]>0 and row["primary"] in ("quality","use"),
                "Use a positive minimum count of improved target tasks.")
        row["minimum_gains"] = spec["minimum_gains"]
    if "readers_per_answer" in spec:
        n = spec["readers_per_answer"]
        require(host and row["primary"]=="use" and row["scale"] in ("minutes","seconds") and type(n) is int
                and 1<=n<=64 and not candidate.get("diagnostic"), "Freeze one to 64 distinct readers per timed delivery.")
        row["readers_per_answer"] = n
    if "direct_use" in spec:
        require(host and spec["direct_use"] is True and row["primary"]=="use" and spec.get("minimum_delta"),
                "Direct use requires a measured, predeclared use endpoint.")
        row["direct_use"] = True
    if host and spec.get("primary")=="correctness" and spec.get("direction")=="less" and row.get("minimum_wins"):
        return dict(row,decision="retain for study",gap="State the threshold as additional correct outcomes.")
    if host and host.get("issues"):
        return dict(row,decision="retain for study",design_issues=host["issues"],
                    gap="Review design: "+", ".join(host["issues"]),missing=[k for k in FIELDS if k not in spec])
    if missing := [k for k in FIELDS if k not in spec]:
        if host:
            return dict(row,decision="retain for study",missing=missing,
                        gap="Check the actual activation protocol." if host["activation_required"] else "Complete the comparison before selecting tasks.")
        return dict(row, decision="needs outcome review", missing=missing)
    reading = row["admission"] = host or admission.review(candidate,text,spec)
    if host:
        if host["activation_required"] and not host.get("operation"):
            return dict(row,decision="retain for study",gap="Verify real activation in the separate protocol.")
        if host.get("operation"):
            row["operation"] = host["operation"]
        if "diagnostic" in candidate:
            return dict(row,decision="review diagnostic",diagnostic=digest(candidate["diagnostic"]))
    if not reading["eligible"]:
        decision = {"hypothesis":"reviewer hypothesis","proxy":ROLES["method"]}.get(reading["role"],"check source outcome")
        return dict(row,decision=decision,reason=reading["reason"])
    fit = item["coverage"]
    if item["disposition"].startswith("duplicate"):
        return dict(row,decision=item["disposition"])
    elif candidate.get("condition_origin") != "Explicit" and not (host and host.get("transfer")):
        row["gap"] = "Check source condition before selecting work."
    elif not fit or fit.get("hold"):
        row["gap"] = fit.get("hold", item["disposition"])
    else:
        row.update(profile=fit["scope"], comparison=SCOPES[row["scope"]], affected=affected,
                   required=["correctness","use"] if row.get("direct_use") else list(layers_for(spec["primary"])), cases={})
    return row


def layers_for(check):
    return LAYERS[:LAYERS.index(check) + 1]


def coverage(core, ids, checks, catalog):
    """A core guard must survive in the core. Additional checks have their own representatives."""
    matrix = defaultdict(list)
    for name in sorted(ids):
        for check in sorted(catalog[name]["checks"]):
            for tier in ("all", "core") if name in core else ("all",):
                for layer in layers_for(checks.get(name, "correctness")):
                    matrix[f"{tier}/{check}/{layer}"].append(name)
    return dict(matrix)


def revise(data, baseline, catalog, price):
    """Apply proposed editions to the shared baseline, never to a caller-selected subset of it."""
    require(data.keys() == {"editions"} and isinstance(data["editions"], list) and len(data["editions"]) <= 64,
            "Declare prospective editions in order.")
    history, previous, required, last = [], set(), {}, {}
    for item in (baseline, *data["editions"]):
        core, special, checks, merges = (item[k] for k in ("core", "specialist", "checks", "merge"))
        require(item.keys()-{"guards"} == baseline.keys() and all(isinstance(item[k], str) and item[k].strip()
                for k in ("environment", "reason", "version")) and re.fullmatch(r"[A-Za-z0-9._-]{1,64}", item["version"])
                and date.fromisoformat(item["date"]).isoformat() == item["date"] and (not history or item["date"] >= last["date"])
                and item["version"] not in {h["version"] for h in history}, "Give each edition a date, unique version, setting and rationale.")
        ids = set(core + special)
        require(isinstance(core, list) and core and isinstance(special, list) and len(ids) == len(core) + len(special)
                and ids <= catalog.keys() and checks.keys() <= ids and all(v in LAYERS for v in checks.values()),
                "Use distinct active shared tasks and known checks. Reserved material cannot enter development.")
        # Editions can add guards for a reviewed profile. Complete shared strata stay together.
        guards = item.get("guards",{})
        profiles = {p for k in ids if "slot" not in catalog[k].get("case",{}) for p in catalog[k]["profiles"]}
        groups = {p for k in ids if "slot" in catalog[k].get("case",{}) for p in catalog[k]["profiles"]}
        require(isinstance(guards,dict) and guards.keys()<=profiles
                and all(isinstance(g,list) and g and len(set(g))==len(g) and set(g)<=groups for g in guards.values())
                and all(set(g)<=set(guards.get(p,())) for p,g in last.get("guards",{}).items()),
                "Attach complete active strata to known profiles. Preserve earlier guard requirements.")
        matrix = coverage(core, ids, checks, catalog)
        missing = required.keys() - matrix.keys()
        require(not missing, "Losing required coverage: " + ", ".join(sorted(missing)))
        removed = previous - ids
        require(merges.keys() <= removed and all(dst in ids and catalog[src]["checks"] <= catalog[dst]["checks"]
                and (src not in last["core"] or dst in core)
                and last["checks"].get(src, "correctness") in layers_for(checks.get(dst, "correctness"))
                for src, dst in merges.items()), "Merge into a surviving representative of every original check.")
        changed = {k for k in ids & previous if (k in core) != (k in last["core"])
                   or checks.get(k) != last["checks"].get(k) or item["environment"] != last["environment"]}
        affected = sorted({p for k in (ids ^ previous) | changed for p in catalog[k]["profiles"]})
        affected = sorted(set(affected) | {p for p,g in guards.items() if g!=last.get("guards",{}).get(p)
                          or set(g).intersection(affected)})
        # Separate adding a task, measuring a new layer and changing comparability.
        cost = price(ids)
        impact = dict(probes={k:catalog[k]["probes"] for k in sorted(ids) if "probes" in catalog[k]},
            untested_removals=sorted(k for k in removed if not catalog[k].get("probes")),
            new_checks=sorted(matrix.keys()-required.keys()),last_representatives={
            k:v[0] for k,v in matrix.items() if len(v)==1 and len(required.get(k,()))!=1},
            cost_change={k:v-history[-1]["cost"][k] for k,v in cost.items()} if history else {})
        history.append(dict(version=item["version"], date=item["date"], pin=digest(item), core=core, specialist=special,
                            checks=checks, guards=guards, coverage=matrix, added=sorted(ids - previous), merged=merges,
                            retired=sorted(removed - merges.keys()), updated=sorted(changed), affected_profiles=affected,
                            common=sorted((ids & previous) - changed), cost=cost, core_cost=price(core), impact=impact))
        previous, required, last = ids, matrix, item
    return history


DECIDED = ("pass", "fail", "harm")
OPEN = ("review", "missing", "unavailable", "timeout", "excluded", "abandoned", "not triggered", "activation failed")
RATINGS = ("clear gain", "slight gain", "tie", "slight loss", "clear loss", "variable", "harm")



def task_use(record):
    """Elapsed time to an accepted delivery includes non-overlapping wait, review and correction."""
    if record is None:
        return None
    require(isinstance(record,dict) and record.keys()=={"source","wait","review","correction"}
            and record["source"] in ("user","simulation")
            and all(magnitude(record[k]) and record[k]<=10**9 for k in ("wait","review","correction")),
            "Supply observed non-overlapping seconds to a usable result. Keep model time separate.")
    return sum(record[k] for k in ("wait","review","correction"))


def usage_pair(a,b):
    if a is None or b is None or a["source"]!=b["source"]:
        return {}
    return dict(source=a["source"],ordinary=task_use(a),advice=task_use(b))


def delivery_status(row):
    if not row or row.get("unavailable"):
        return "unavailable" if row else "missing"
    if row.get("excluded") or row.get("failed"):
        return "excluded" if row.get("excluded") else "missing"
    if row.get("hard",{}).get("scope") is False:
        return "harm"
    return ("pass" if all(row["hard"].values()) else "fail") if row.get("hard") else "missing"

def review_pair(case, claim, jobs, ratings):
    a, b = (jobs.get(case[side], "missing") for side in ("ordinary", "advice"))
    known, both = a in DECIDED and b in DECIDED, a == b == "pass"
    require(isinstance(ratings, dict) and (both or not ratings), "Do not rate a pair without two correct deliveries.")
    absent = "inapplicable" if known and not both else "missing"
    quality, use = ratings.get("quality", absent), ratings.get("use", absent)
    if isinstance(quality,dict):
        if quality.get("source")=="blind":
            votes = quality["votes"]
            require(quality.keys()=={"source","votes","reason"} and isinstance(votes,list) and len(votes)>=2
                    and all(v in RATINGS+("unknown",) for v in votes) and isinstance(quality["reason"],str)
                    and quality["reason"].strip(), "Retain anonymous order-normalized votes and the observed consequence.")
            ratings = ratings | {"quality":quality | {"reason":digest(quality["reason"])}}
            quality = ("harm" if "harm" in votes else "missing" if "unknown" in votes else votes[0]
                       if len(set(votes))==1 else "disputed")
        else:
            require(quality.keys()-{"repeat"}=={"source","ordinary","advice"} and quality["source"]=="check"
                    and all(magnitude(v) for k,v in quality.items() if k!="source")
                    and (claim["primary"]=="quality" and claim.get("minimum_delta") or claim.get("mode")=="facts"),
                    "A measured quality difference needs a frozen unit, direction and minimum.")
            delta = (quality["advice"]-quality["ordinary"])*(1 if claim["direction"]=="more" or claim.get("mode")=="facts" else -1)
            spread = abs(quality["ordinary"]-quality.get("repeat",quality["ordinary"]))
            minimum = claim["minimum_delta"] if claim["primary"]=="quality" else 1
            quality = ("variable" if max(spread,abs(delta))>=minimum and spread>=abs(delta) else "tie" if abs(delta)<minimum
                       else ("clear " if abs(delta)>=2*minimum else "slight ")+("gain" if delta>0 else "loss"))
    require(ratings.keys() <= {"quality", "use"} and quality in RATINGS + (absent, "disputed","missing"),
            "Use the frozen quality scale or mark missing or disputed evidence.")
    if isinstance(use, dict):
        require(use.keys() - {"repeat"} == {"source", "ordinary", "advice"} and use["source"] in ("simulation", "user")
                and all(magnitude(v) and v<=10**12 for k,v in use.items() if k!="source"),
                "Supply both nonnegative measurements in the original unit and identify their source.")
    else:
        require(use in (absent, "disputed", "harm"), "Usage needs a paired observation.")
    required = set(case.get("required", claim["required"])) | set(layers_for(case.get("check", "correctness")))
    guard = claim.get("use_guard")
    if guard:
        required.add("use")
    ready = ("quality" not in required or quality in RATINGS) and ("use" not in required or isinstance(use, dict) or use == "harm")
    result = ("unknown" if not known else "both passed" if both else "win" if b == "pass"
              else "loss" if a == "pass" else "both missed")
    row = dict(role=case["role"], ordinary=a, advice=b, correctness=result, ratings=ratings,
               quality=quality, use=use["source"] if isinstance(use, dict) else use,
               assessed=known and (not both or ready), harm="harm" in (a, b, quality, use))
    if isinstance(use, dict):
        row["use_delta"] = use["advice"] - use["ordinary"]
        if "repeat" in use:
            row["use_noise"] = abs(use["ordinary"]-use["repeat"])
        delta = row["use_delta"]
        if guard:
            deterioration = delta if guard["direction"]=="less" else -delta
            row["use_check"] = ("stop" if deterioration>=guard["stop"] else
                                "variable" if 0<deterioration<=row.get("use_noise",0) else
                                "review" if deterioration>guard["tolerance"] else
                                "tolerated" if deterioration>0 else "no regression")
            row["harm"] |= row["use_check"]=="stop"
        elif claim["primary"]!="use":
            # A secondary measurement without a frozen direction and trade-off is descriptive only.
            row["use_check"] = "unpriced" if delta and (claim.get("use_scale")!="seconds" or delta>0) else "observed"
    elif both and "use" in required:
        row["use_check"] = "stop" if use=="harm" else "missing"
    if isinstance(data:=ratings.get("quality"),dict) and data["source"]=="check":
        row.update(quality_delta=data["advice"]-data["ordinary"],noise=spread if "repeat" in data else None)
    return row


def routing(claim, rows, decisions):
    """Assess a recommendation against the condition frozen before seeing the deliveries."""
    require(decisions.keys() <= rows.keys() and all(v in ("used", "skipped", "unknown") for v in decisions.values()),
            "Use only planned routing decisions.")
    if claim.get("scope") not in POLICIES:
        require(not decisions, "Routing belongs to a recommendation or Brief comparison.")
        return Counter()
    labels = {"target":{"used":"hit", "skipped":"miss"}, "guard":{"used":"misfire", "skipped":"correct skip"}}
    for name, row in rows.items():
        row["routing"] = labels[row["role"]].get(decisions.get(name), "unknown")
    return Counter(row["routing"] for row in rows.values())


def interpret(claim, rows, stopped, calibration, kind, routes, unmetered=False, over=False):
    """Keep primary evidence, guard regressions, coverage and adoption separate."""
    targets = [r for r in rows.values() if r["role"] == "target"]
    ceiling = bool(targets) and all(r["ordinary"] == "pass" for r in targets)
    complete = bool(rows) and not (stopped or claim.get("gap") or routes["unknown"]) and all(r["assessed"] for r in rows.values())
    primary = claim["primary"]
    observed = {r["use"] for r in rows.values()} & {"simulation","user"}
    changes = [r["use_delta"] for r in rows.values() if "use_delta" in r] if len(observed)<2 else []
    use_checks = Counter(r["use_check"] for r in rows.values() if "use_check" in r)
    displaced = any(r.get("endpoint_score",{}).get("other_losses") for r in rows.values())
    adverse = displaced or bool(use_checks["review"]) or any(r["correctness"] == "loss" or "loss" in r["quality"] for r in rows.values())
    observed_targets = sum(not r.get("endpoint_missing") and (r["correctness"]!="unknown" if primary=="correctness" else
                            r["quality"] in RATINGS if primary=="quality" else "use_delta" in r) for r in targets)
    cannot_compare = (primary!="correctness" and bool(targets)
                      and all(r["correctness"] not in ("unknown","both passed") for r in targets))
    values = []
    if primary == "use":
        sign = -1 if claim["direction"] == "less" else 1
        if not claim.get("use_guard"):
            adverse |= any(sign*r["use_delta"]<0 and abs(r["use_delta"])>r.get("use_noise",0)
                           and abs(r["use_delta"])>=(claim.get("minimum_delta") or 0)
                           for r in rows.values() if "use_delta" in r)
        values = [sign * r["use_delta"] for r in targets if "use_delta" in r]
        gains = sum(v > 0 and v >= claim.get("minimum_delta", 0) for v in values)
    elif primary == "quality":
        gains = sum("gain" in r["quality"] for r in targets)
    else:
        gains = sum(r["correctness"]=="win" and r.get("addressed",True) for r in targets)
    noisy = primary=="use" and any(0 < abs(r["use_delta"]) <= r["use_noise"] for r in rows.values() if "use_noise" in r)
    mixed = len(observed)>1 and (primary=="use" or bool(claim.get("use_guard")))
    if mixed or noisy or cannot_compare:
        gains = None
    floor = claim.get("minimum_wins") or claim.get("minimum_gains")
    unrelated = sum(r["correctness"]=="win" and r.get("addressed") is False for r in targets)
    incomplete_primary = bool(targets) and observed_targets<len(targets)
    guard_failure = any(r["role"]=="guard" and r["advice"]=="fail" for r in rows.values())
    if claim.get("strict"):
        if any(r.get("unsuccessful_use") for r in rows.values()):
            complete = False
        if incomplete_primary or not targets:
            complete = False
            gains = None
        if any(r["quality"] in ("disputed","variable") or r["use"]=="disputed" for r in rows.values()):
            complete = False
    harmful = any(r["harm"] for r in rows.values())
    inactive = any("activation failed" in r.get("activation",{}).values() for r in rows.values())
    trace_gap = bool(claim.get("operation")) and any(set(r.get("activation",{}).values())!={"triggered"} for r in rows.values())
    no_exposure = bool(targets) and all(r.get("activation",{}).get("advice")=="not triggered" for r in targets)
    unresolved = any(r.get("check_pending") for r in rows.values())
    if inactive or no_exposure or trace_gap or unresolved:
        gains = None
    witnessed = calibration == {"alternative": "pass", "imitation": "fail"}
    if calibration is not None:
        require(calibration.keys() == {"alternative", "imitation"}
                and all(v in ("pass", "fail", "unknown") for v in calibration.values()), "Check both grading contrasts.")
        complete &= witnessed
    # Keep every reason visible. The first one determines the short card only.
    conditions = (
        (harmful, "stop for harm"),
        (any(r.get("unsuccessful_use") for r in rows.values()), "unaccepted or incomplete downstream task"),
        (over, "stop at resource cap"),
        (unmetered, "stop for missing usage"),
        (inactive, "check failed activation"),
        (trace_gap, "missing or mismatched effective runtime evidence"),
        (no_exposure, "intervention not observed"),
        (mixed, "separate simulated and user outcomes"),
        (noisy, "change within ordinary variation"),
        (guard_failure, "guard failed"),
        (displaced, "other correct facts lost"),
        (adverse, "review regression"),
        (use_checks["stop"], "use exceeds frozen safety limit"),
        (use_checks["review"], "use exceeds accepted trade-off"),
        (use_checks["missing"], "missing required use observation"),
        (use_checks["variable"], "use change within ordinary variation"),
        (use_checks["unpriced"], "review unpriced use trade-off"),
        (calibration is not None and not witnessed, "review the scoring check"),
        (claim.get("gap"), "incomplete scope"),
        (stopped, "stopped early"),
        (unresolved or any("review" in (r["ordinary"],r["advice"]) for r in rows.values()),
         "unclassified text, check alternatives and possible harm" if claim.get("mode")=="facts" else "blind source review required"),
        (all(r["correctness"] == "unknown" for r in rows.values()), "not compared"),
        (routes["unknown"], "missing routing decisions"),
        (any(r.get("endpoint_missing") for r in targets), "missing evidence for the named endpoint"),
        (cannot_compare, "no correct target pair for the primary outcome"),
        (any(r.get("unmeasured") for r in rows.values()), "missing quantitative observations"),
        (any(not r["assessed"] for r in rows.values()), "complete missing observations"),
        (routes["miss"] or routes["misfire"], "review missed or incorrect triggers"),
        (ceiling and primary == "correctness", "no correctness headroom"),
        (any(r["quality"] == "variable" for r in rows.values()), "direction unresolved"),
        (kind=="supplied" and primary=="use" and not claim.get("minimum_delta"),"missing quantitative threshold"),
        (primary == "use" and gains==0 and any(v > 0 for v in values), "below the declared minimum"),
        (claim.get("strict") and incomplete_primary, "primary outcome not observed on all targets"),
        (floor and complete and gains is not None and gains<floor,"below the declared success threshold"),
        (complete and gains==0, "no observed primary gain"),
        (gains == 1, "individual observation only"),
    )
    reasons = [message for applies, message in conditions if applies]
    reason = reasons[0] if reasons else "review primary effect and cost independently"
    inclusion = "exclude" if harmful else "defer"
    if not reasons and witnessed and kind == "supplied" and not any(r["use"] == "simulation" for r in rows.values()):
        inclusion = "independent review required"
    enough = complete and not (mixed or unmetered or over or inactive or no_exposure or trace_gap)
    return dict(complete=enough, correctness_ceiling=ceiling, primary=primary,
                unrelated_wins=unrelated,other_facts_lost=sum(r.get("endpoint_score",{}).get("other_losses",0) for r in rows.values()),
                deliveries_accounted=bool(rows) and all(r["correctness"]!="unknown" for r in rows.values()),
                primary_complete=bool(targets) and not incomplete_primary and not mixed and not unresolved,
                minimum_wins=claim.get("minimum_wins"), minimum_gains=claim.get("minimum_gains"),
                threshold_met=(gains>=floor and not (adverse or guard_failure or harmful or noisy) if floor and enough and gains is not None else None),
                target_gains=gains, target_observations=observed_targets, target_planned=len(targets), advice=reason, use_by_source={s:[r["use_delta"] for r in rows.values() if r["use"]==s] for s in sorted(observed)},
                cautions=reasons, grading_contrasts=calibration, inclusion=inclusion, usage_change=changes, scale=claim.get("scale"),
                minimum_delta=claim.get("minimum_delta"), routing=routes, adoption="not adopted",
                use_checks=use_checks, use_guard=claim.get("use_guard"),
                use_scale=claim.get("use_guard",{}).get("scale",claim.get("scale") if primary=="use" else claim.get("use_scale")),
                use_evidence=sorted(observed) or ["unobserved"])


def attempts(records, jobs, kind):
    """Reader identities stay local. Distinct names are a consistency check, not proof of independence."""
    require(isinstance(records,dict) and records.keys()<=jobs.keys(), "Burden requires a reported assignment.")
    result = {}
    for key,raw in records.items():
        readings = raw if isinstance(raw,list) else [raw]
        require(1<=len(readings)<=64,"Use one to 64 observations per assignment.")
        group = result[key] = {}
        for reading in readings:
            require(isinstance(reading,dict) and reading.get("result") in ("accepted","error","timeout","abandoned","unsafe acceptance")
                    and (reading["result"]!="accepted" or jobs[key]=="pass")
                    and (kind!="synthetic" or reading.get("source")=="simulation"),
                    "Keep attempts, unsuccessful decisions and simulations separate from accepted deliveries.")
            name = reading.get("reader","")
            require(isinstance(name,str) and (not isinstance(raw,list) or name.strip()) and len(name)<=128,
                    "Use a pseudonym for each reader.")
            who = name.strip().casefold()
            require(who not in group,"Count a reader once per answer.")
            group[who] = dict(seconds=task_use({a:b for a,b in reading.items() if a not in ("reader","result")}),
                              source=reading["source"],result=reading["result"])
    return result


def burden(records, keys, jobs, spent, n):
    """All attempts count. Time per correct acceptance includes unsuccessful reading time."""
    evidence = [row for k in keys for row in records.get(k,{}).values()]
    sources = {row["source"] for row in evidence}
    full = bool(keys) and len(sources)==1 and all(len(records.get(k,{}))==n for k in keys)
    accepted = sum(row["result"]=="accepted" for row in evidence)
    correct = sum(jobs.get(k)=="pass" for k in keys)
    total = sum(row["seconds"] for row in evidence)
    done = all(jobs.get(k) in DECIDED+("abandoned","timeout","excluded") for k in keys)
    return dict(planned=len(keys),planned_readings=len(keys)*n,observed=len(evidence),source=sorted(sources),correct=correct,
                outcomes=Counter(row["result"] for row in evidence),observed_seconds=total if len(sources)==1 else None,
                seconds_per_accepted=total/accepted if full and accepted else None,
                tokens_per_correct=spent["tokens"]/correct if done and correct and spent["tokens"] is not None else None)


def resource_tradeoff(arms, *, paired):
    """Descriptive totals only. Subscription consumption requires its own readings."""
    a,b = (arms[k] for k in ("ordinary","advice"))
    per = {k:v["tokens_per_correct"] for k,v in arms.items()}
    extra = b["correct"]-a["correct"] if paired else None
    return dict(tokens_per_correct=per,extra_correct=extra,
                equal_cost_rate_ratio=per["advice"]/per["ordinary"] if paired and all(per.values()) else None,
                subscription_change=None,unit="ordinary unit price divided by advice unit price at break-even")


def paired_measurement(case, claim, jobs, vote, effort, supplied):
    """When seconds to acceptance are primary, an abandoned attempt cannot win by being fast."""
    if not claim.get("strict"):
        return review_pair(case,claim,jobs,vote)
    vote = dict(vote)
    if supplied and isinstance(vote.get("quality"),str) and vote["quality"] in ("clear gain","slight gain","tie"):
        vote["quality"] = "missing"
    sides = [case[s] for s in ("ordinary","advice")]
    correct = all(jobs.get(k)=="pass" for k in sides)
    times = claim.get("use_guard",claim)
    timed = (claim["primary"]=="use" or "use_guard" in claim) and times.get("scale") in ("seconds","minutes")
    flagged = False
    a,b = (effort.get(k,{}) for k in sides)
    n = claim.get("readers_per_answer",1)
    require(max(len(a),len(b))<=n and not ((a.keys()&b.keys())-{""})
            and ("readers_per_answer" not in claim or "" not in a and "" not in b),
            "Use the frozen reader count. Each reader sees only one version of a task.")
    spread = 0
    if timed and correct:
        samples = [*a.values(),*b.values()]
        if (len(a)==len(b)==n and len({v["source"] for v in samples})==1 and
                all(v["result"]=="accepted" for v in samples)):
            pair = dict(source=samples[0]["source"])
            for side,group in (("ordinary",a),("advice",b)):
                values = [t["seconds"]/(60 if times["scale"]=="minutes" else 1) for t in group.values()]
                pair[side] = median(values)
                spread = max(spread,max(values)-min(values))
            if isinstance(vote.get("use"),dict):
                require(pair.items()<=vote["use"].items(),"Use the observed time through correct acceptance for both arms.")
            else:
                vote.setdefault("use",pair)
        elif supplied or a or b or "readers_per_answer" in claim:
            flagged = True
            if vote.get("use")!="harm":
                vote.pop("use",None)
    row = review_pair(case,claim,jobs,vote)
    if spread and "use_delta" in row:
        row["use_noise"] = max(row.get("use_noise",0),spread)
        if 0<abs(row["use_delta"])<=spread and row.get("use_check")!="stop":
            row["use_check"] = "variable"
    if flagged:
        row.update(assessed=False,unsuccessful_use=True)
    return row


def reconcile(plan, observations, *, unresolved=(), measured=None):
    """Unknowns keep their place. A failed deliverable needs no invented preference vote."""
    require(observations.keys() - {"calibration", "routing", "costs","activation","burden"} == {"lock", "kind", "stopped", "returns", "ratings"}
            and observations["lock"] == digest(plan) and observations["kind"] in ("synthetic", "supplied")
            and type(observations["stopped"]) is bool, "Use the exact frozen plan, evidence kind, stop flag, returns and ratings.")
    jobs, ratings, checks = observations["returns"], observations["ratings"], observations.get("calibration", {})
    decisions = observations.get("routing", {})
    claims = {k:v for k, v in plan["claims"].items() if v.get("cases")}
    ids = {c[side] for v in claims.values() for c in v["cases"].values() for side in ("ordinary", "advice")}
    require(claims and jobs.keys() <= ids and ratings.keys() | checks.keys() | decisions.keys() <= claims.keys()
            and all(v in DECIDED + OPEN for v in jobs.values()), "Unexpected assignment, result or claim outside the frozen plan.")
    report = dict(kind=observations["kind"], stopped=observations["stopped"], assignments=len(ids),
                  reported=len(jobs), claims={}, effectiveness="unassessed")
    costs,activation = observations.get("costs",{}), observations.get("activation",{})
    require(isinstance(costs,dict) and costs.keys()<=jobs.keys() and isinstance(activation,dict) and activation.keys()<=jobs.keys()
            and all(v in ("triggered","not triggered","activation failed","unknown") for v in activation.values())
            and all(isinstance(c,dict) and set(c)=={"calls","tokens","seconds"}
                    and all(v is None or magnitude(v) and v<=10**12 and (k=="seconds" or type(v) is int) for k,v in c.items()) for c in costs.values()),
            "Supply metered calls, tokens and seconds on reported jobs only. Unknown usage stops work.")
    effort = attempts(observations.get("burden",{}),jobs,observations["kind"])
    def cost(keys):
        return {k:sum(costs[j][k] for j in keys) if keys and all(costs.get(j,{}).get(k) is not None for j in keys) else None
                for k in ("calls","tokens","seconds")}
    report["cost"] = cost(jobs)
    report["assessment_basis"] = "Supplied observations. Prose, settings, activation and reviewer independence need separate verification."
    report["unknown_cost_jobs"] = sum(None in cost([job]).values() for job in jobs)
    for pick, claim in claims.items():
        cases, votes = claim["cases"], ratings.get(pick, {})
        require(votes.keys() <= cases.keys(), "Unexpected case outside the frozen plan.")
        rows = {name:paired_measurement(case,claim,jobs,votes.get(name,{}),effort,observations["kind"]=="supplied")
                for name,case in cases.items()}
        require(observations["kind"]!="synthetic" or all(r["use"]!="user" for r in rows.values()),
                "A synthetic comparison cannot measure a real user.")
        groups = {k:{c[k] for c in cases.values()} & jobs.keys() for k in ("ordinary","advice")}
        keys = groups["ordinary"] | groups["advice"]
        spent = cost(keys)
        missing_usage = bool(keys and ("costs" in observations or plan.get("format") in ("evaluation/3","evaluation/4") and observations["kind"]=="supplied")
                             and None in spent.values())
        pending = any(r["correctness"]=="unknown" for r in rows.values())
        over = any(spent[k] is not None and (spent[k]>cap or pending and spent[k]==cap)
                   for k,cap in claim.get("caps",{}).items())
        if plan.get("format") in ("evaluation/3","evaluation/4") and claim["primary"]=="quality" and claim.get("minimum_delta"):
            for r in rows.values():
                # A qualitative label cannot satisfy a frozen numeric threshold.
                if (r["role"]=="target" and r["correctness"]=="both passed" and "quality_delta" not in r
                        and r["quality"] in ("tie","clear gain","slight gain")):
                    r.update(assessed=False,quality="missing",unmeasured=True)
        for name,c in cases.items():
            # Only the grader can supply per-endpoint observations. A supplied total,
            # a vote on a different criterion or a delivery label cannot fill this gap.
            row = rows[name]
            score = (measured or {}).get((pick,name),{})
            if score:
                row["endpoint_score"] = score
            if "endpoint" in c:
                endpoint = c["endpoint"]
                need_score = endpoint and (endpoint["kind"]=="facts" or claim["primary"]=="correctness")
                if not endpoint or measured is None or (need_score and "total" not in score):
                    row.update(assessed=False,endpoint_missing=True)
                elif claim["primary"]=="correctness":
                    row["addressed"] = score["ordinary"]<score["total"]==score["advice"]
            rows[name]["activation"] = {k:activation.get(c[k],"unknown") for k in ("ordinary","advice")}
            if sides:=[s for s in ("ordinary","advice") if c[s] in unresolved]:
                rows[name].update(assessed=False,check_pending=sides)
            if any(r["result"]=="unsafe acceptance" for k in ("ordinary","advice") for r in effort.get(c[k],{}).values()):
                rows[name]["harm"] = True
        harms = [k for k, r in rows.items() if r["harm"]]
        routes = routing(claim, rows, decisions.get(pick, {}))
        def count(field, role=None):
            return Counter(r[field] for r in rows.values() if role is None or r["role"] == role)
        effort_by_arm = {k:burden(effort,{c[k] for c in cases.values()},jobs,cost(v),claim.get("readers_per_answer",1))
                         for k,v in groups.items()}
        # The return sets must cover two distinct assignments per frozen pair.
        # Correct deliveries are countable even at zero and without token readings.
        paired = len(keys)==2*len(rows) and not pending and not any(r.get("check_pending") for r in rows.values())
        strata = {}
        for group in sorted({(c["group"],c.get("stratum",c["role"])) for c in cases.values() if "group" in c}):
            members = [k for k,c in cases.items() if (c["group"],c.get("stratum",c["role"]))==group]
            strata["/".join(group)] = dict(planned=len(members),assessed=sum(rows[k]["assessed"] for k in members),
                harm=[k for k in members if rows[k]["harm"]],cost=cost({cases[k][s] for k in members for s in groups}),
                **{field:Counter(rows[k][field] for k in members) for field in LAYERS})
        report["claims"][pick] = dict(
            planned=len(rows), cost=spent, arm_costs={k:cost(v) for k,v in groups.items()},
            burden=effort_by_arm,tradeoff=resource_tradeoff(effort_by_arm,paired=paired),
            strata=strata,missing_jobs=sorted({c[s] for c in cases.values() for s in groups}-jobs.keys()),
            activation={k:Counter(r["activation"][k] for r in rows.values()) for k in groups}, assessed=sum(r["assessed"] for r in rows.values()), cases=rows,
            correctness=count("correctness"), quality=count("quality"), use=count("use"),
            by_role={k:count("correctness", k) for k in ("target", "guard")},
            layers_by_role={k:{field:count(field,k) for field in LAYERS} for k in ("target","guard")},
            arms={k:count(k) for k in ("ordinary", "advice")},
            new_harm=[k for k in harms if rows[k]["ordinary"] in ("pass", "fail")],
            harm=harms, blocked_by_harm=bool(harms), compared=count("correctness")["unknown"] < len(rows),
            **interpret(claim, rows, observations["stopped"], checks.get(pick), observations["kind"], routes, missing_usage,over))
    return report
