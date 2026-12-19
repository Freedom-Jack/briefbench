"""Local percentage-point accounting. Tokens never determine a percentage."""
from collections import Counter
import json
from math import isfinite
from time import time

from .errors import ConfigError, invalid_if
from .log import workflow_calls

WEEK, SHORT = "10080", "300"

def number(value):
    return type(value) in (int, float) and isfinite(value)

def usable(row, at):
    return (isinstance(row, dict) and all(number(row.get(k)) for k in ("used", "precision", "reset"))
            and 0 <= row["used"] <= 100 and 0 < row["precision"] <= 100 and row["reset"] > at)

def current(snap, row):
    """The host may verify the account now but return a much older quota sample."""
    at = snap.get("at")
    checked = snap.get("checked_at", at)
    return number(at) and number(checked) and 0 <= checked-at <= 120 and usable(row, checked)

def movement(before, after, *, quiet=False, updated=False, reset=False):
    """Observed changes can be displayed even when attribution is impossible."""
    changed = not before.get("account") or any(before.get(k) != after.get(k)
                    for k in ("account", "plan", "host", "version", "source", "model", "actual_model", "effort", "speed"))
    start, end = before.get("at"), after.get("at")
    rows = {}
    for pool in sorted(before["windows"].keys() | after["windows"].keys()):
        a, b = before["windows"].get(pool), after["windows"].get(pool)
        reason = ("account or configuration changed" if changed else
                  "missing or stale sample" if not number(start) or not number(end) or start >= end
                  or not current(before,a) or not current(after,b) else
                  "reset or rollback" if reset or a["reset"] != b["reset"] or b["used"] < a["used"] else None)
        delta = None if reason else round(b["used"] - a["used"], 6)
        reason = reason or ("concurrent activity possible" if not quiet else "unchanged or below resolution" if not delta
                            else "refresh unverified" if not updated else None)
        interval = None
        if not reason:
            error = (a["precision"] + b["precision"]) / 2
            interval = [max(0, delta - error), min(100, delta + error)]
        rows[pool] = {"observed_pp": delta, "attributed_pp": interval, "unattributed": reason}
    return rows

def history_key(snap, scope):
    return {k: snap.get(k) for k in ("host", "version", "account", "plan", "model", "actual_model",
                                     "effort", "speed", "source")} | {"scope": scope}

def forecast(snap, scope, history=(), *, cap=None):
    """Match complete comparable scopes, never extrapolate from another model, tier or window."""
    key = history_key(snap, scope)
    samples = [r for r in history if r.get("key") == key and r.get("complete") is True
               and key["account"] and key["model"] == key["actual_model"] and r.get("failed") == 0]
    windows, risks = {}, []
    for pool, row in snap.get("windows", {}).items():
        ranges = [r["change"][pool]["attributed_pp"] for r in samples
                  if r.get("change", {}).get(pool, {}).get("attributed_pp")]
        ready = current(snap,row)
        estimate = [min(v[0] for v in ranges), max(v[1] for v in ranges)] if ranges and ready else None
        risk = "unknown"
        if estimate:
            high = estimate[1]
            risk = ("over user limit" if cap is not None and high > cap else "expanded study required" if high >= 10
                    else "offer smaller scope" if high > 3 else "elevated" if high > 1 else "within design target")
        duration = pool.rsplit("/", 1)[-1]
        if duration == WEEK:
            risks.append(risk)
        windows[pool] = {"estimated_pp": estimate, "samples": len(ranges), "remaining_pp": 100-row["used"] if ready else None,
                         "resets_at": row["reset"] if ready else None, "precision_pp": row["precision"] if ready else None,
                         "risk": risk if duration == WEEK else None}
    priority = ["not applicable", "within design target", "elevated", "offer smaller scope", "unknown",
                "expanded study required", "over user limit"]
    weekly = max(risks, key=priority.index) if risks else ("not applicable" if snap.get("no_week") is True else "unknown")
    return {"weekly": weekly, "windows": windows, "five_hour": "reported" if any(
            k.endswith("/" + SHORT) and v["remaining_pp"] is not None for k,v in windows.items())
            else "not applicable" if snap.get("no_short") is True else "unknown",
            "basis": "same-configuration history" if any(r["estimated_pp"] for r in windows.values())
            else "no comparable attributable measurement",
            "smaller": "Reuse compatible controls or review existing evidence at zero calls. Replan before reducing scope."
            if any(r in ("offer smaller scope", "expanded study required", "over user limit") for r in risks) else None}

def headroom(rows, snap):
    """A limit can first appear *after* the first turn. Keep checking it on every resume."""
    first = next((r["allowance_before"] for r in rows if r["kind"] == "workflow-turn-start"), None)
    reserve = {}
    for row in rows:
        for pool, delta in row.get("change", {}).items():
            if not (window := snap["windows"].get(pool)):
                if pool in snap["windows"] and "checked_at" in snap:
                    continue  # guard requires approval without a percentage cap
                raise ConfigError("An applicable limit disappeared. Wait for a complete allowance reading.")
            reserve[pool] = max(reserve.get(pool, 0), (delta["observed_pp"] or 0) + window["precision"])
    return dict(reserve=reserve, original=first)

def guard(snap, estimate, *, accepted_first=False, safe=False, hard=False, cap=None, reserve=None, now=None,
          original=None):
    """Called at approval and before every role. A between-call stop cannot guarantee a hard cap."""
    now = time() if now is None else now
    ConfigError.reject_if(hard, "Preview only. This host cannot guarantee a hard limit within one call.")
    attested = snap.get("paid") is None and snap.get("attestation_required") is True
    if not safe or snap.get("ordinary") is not True or not (attested or snap.get("paid") is False):
        raise ConfigError("Preview only. Verify login, extra usage, reload and automatic resets first.")
    if not snap.get("model") or snap["model"] != snap.get("actual_model"):
        raise ConfigError("Preview only. Verify the actual model before continuing.")
    checked = snap.get("checked_at", snap.get("at")) if attested else snap.get("at")
    ConfigError.reject_if(not number(checked) or not number(snap.get("at")) or not 0 < snap["at"] <= checked <= now
                          or now-checked > 120, "Stale account check. Verify before continuing.")
    if estimate["weekly"] in ("over user limit", "expanded study required"):
        raise ConfigError("Outside this screen's allowance. Select a smaller comparison or a separately approved study.")
    if estimate["weekly"] == "unknown" and (cap is not None or not accepted_first):
        raise ConfigError("Weekly percentage unknown. First measurement requires explicit approval without a hard cap.")
    for pool, w in snap["windows"].items():
        if not current(snap,w) or not usable(w,now):
            ConfigError.reject_if(not (attested and "checked_at" in snap and accepted_first and cap is None),
                                  "Missing or stale allowance. First measurement requires approval without a percentage cap.")
            if not usable(w,now):
                continue
        projected = estimate["windows"][pool]["estimated_pp"]
        buffer = max(w["precision"], (reserve or {}).get(pool, 0), projected[1] if projected else 0)
        if cap is not None and pool.endswith("/"+WEEK):
            first = (original or snap)["windows"].get(pool)
            if not first or first["reset"] != w["reset"] or w["used"] < first["used"]:
                raise ConfigError("Weekly cycle changed. The requested cap cannot be checked.")
            so_far = w["used"] - first["used"] + (first["precision"]+w["precision"])/2 if original else 0
            if so_far + max((reserve or {}).get(pool,0), w["precision"]) > cap:
                raise ConfigError("The observed change leaves too little room under the weekly limit.")
        ConfigError.reject_if(w["used"] + buffer >= 100, "Insufficient window headroom for another call. Current records are preserved.")

def interval(rows, sides):
    """Use only complete, ordered before/after readings for the specified roles."""
    own = [r for r in rows if r.get("side") in sides]
    starts = [r for r in own if r["kind"] == "workflow-turn-start"]
    ends = [r for r in own if r["kind"] == "screen-window"]
    if not starts or [r["id"] for r in starts] != [r["start"] for r in ends]:
        raise ConfigError("A full matched series of allowance readings is required.")
    samples = [s for a,b in zip(starts,ends) for s in (a["allowance_before"], b["after"])]
    if any(history_key(s,None) != history_key(samples[0],None) for s in samples):
        raise ConfigError("Subscription or configuration changed during the measurement.")
    changes = movement(samples[0], samples[-1], quiet=True, updated=True)
    for i,(a,b) in enumerate(zip(samples, samples[1:])):
        deltas = movement(a,b)
        for pool,row in changes.items():
            delta = deltas.get(pool,{}).get("observed_pp")
            if delta is None or (i % 2 and delta):  # odd steps are gaps between metered turns
                row.update(attributed_pp=None, unattributed="inconsistent readings or usage between turns")
    ConfigError.reject_if(not any(r["attributed_pp"] for r in changes.values()), "There is no attributable increase at the observed resolution.")
    return {"key": history_key(samples[0],None), "change": changes, "complete": True, "failed": 0,
            "from": samples[0]["at"], "to": samples[-1]["at"], "receipt": starts[0]["id"]}

def tally(records):
    """Each reserved role once, including retry, preparer, requester, review and interrupted work."""
    unique = {}
    for row in records:
        existing = unique.setdefault(row["id"],row)
        if existing is not row and json.dumps(existing,sort_keys=True) != json.dumps(row,sort_keys=True):
            raise ConfigError("Conflicting copies of one usage record.")
    rows = unique.values()
    calls = workflow_calls(rows)
    events = [r for r in rows if r["kind"] in ("workflow-turn-start","workflow-turn-finish","screen-window")]
    def attempt(r):
        return r.get("pair"), r.get("side"), r.get("attempt")
    turns = {r["id"] if r["kind"]=="workflow-turn-start" else r.get("start",r["id"]):attempt(r) for r in reversed(events)}
    counts = Counter(turns.values())
    missing = len(turns) - len(calls)  # only a window survives
    for r in rows:
        if r["kind"] == "interactive-result" and r.get("pair"):
            minimum = int(r["status"] == "complete")
            missing += max(0, max(minimum, r.get("role_turns",0)) - counts[attempt(r)])
    unknown = missing + sum(c.get("tokens") is None for c in calls)
    timed = not unknown and all(number(c.get("seconds")) and c["seconds"]>=0 for c in calls)
    return {"calls": len(calls) + missing, "unknown": unknown, "known_tokens": sum(c.get("tokens", 0) for c in calls),
            "seconds": round(sum(c["seconds"] for c in calls), 2) if timed else None}

def describe(cost):
    duration = "duration unknown" if cost["seconds"] is None else f"{cost['seconds']:g}s"
    return "turns {calls} · confirmed tokens {known_tokens:,} · unmetered turns {unknown} · ".format(**cost) + duration

def supplied(data, status):
    """Project explicitly supplied anonymous snapshots onto an allowlist. They cannot authorize calls."""
    try:
        source = "supplied status event" if "rate_limits" in data else "manual"
        windows = status(data, data["model"]) if "rate_limits" in data else data["windows"]
        invalid_if(not number(data["at"]) or not all(isinstance(k, str) and k.rpartition("/")[2].isdigit() and
             (v is None or usable(v, data["at"])) for k,v in windows.items()))
        return {"source":source, "at":data["at"], "windows":windows, "no_week":data.get("no_week") is True,
                "no_short":data.get("no_short") is True, "paid":None, **{k:data[k] for k in
                ("account","host","plan","model","actual_model","version","speed","effort")}}
    except (AttributeError, KeyError, TypeError, ValueError):
        raise ConfigError("Supply dated, anonymous window readings with model, host and plan metadata.") from None

def measured(samples, scope):
    """Estimate only a confirmed idle interval, including the intervening calls and their errors."""
    before, after = samples["before"], samples["after"]
    return {"key":history_key(before,scope), "complete":samples.get("complete") is True,
            "failed":samples.get("failed"), "change":movement(before, after, quiet=samples.get("quiet") is True,
            updated=samples.get("refreshed") is True, reset=samples.get("no_reset") is not True)}
