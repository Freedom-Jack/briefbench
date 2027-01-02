"""Single-flight, metered development turns. No interactive or historical pools."""
import hashlib
import json
import math
import os
from pathlib import Path
import runpy
import subprocess
import time
from tempfile import TemporaryDirectory

from briefbench import acceptance as a, cli, experiment, log, presets
from briefbench.errors import AgentError, ConfigError, require
from briefbench.redact import scrub

ROOT = Path(__file__).resolve().parents[1]
PACKET = runpy.run_path(str(ROOT/"scripts/packet_reviewer.py"))
PROTOCOL = "shared-study/1"
RESERVE = 36_000  # processed tokens, checked between short, tool-free turns


def implementation():
    files = ["scripts/"+f+".py" for f in ("shared_session","shared_study","shared_author","packet_reviewer",
                                         "acceptance_tasks","quality_check","paired_feature","materials/shared_bank",
                                         "materials/desk_decisions","materials/cohort_followup")]
    files += ["src/briefbench/"+f+".py" for f in ("acceptance","presets","runner","log","admission","quality","redact")]
    files.extend(("scripts/materials/project_regressions.json","bench/intake-rules.json","src/briefbench/admission.json",
                  "scripts/materials/bank.py","scripts/materials/support_chat.json","scripts/materials/desk_decisions.json",
                  "bench/paired-1.json","scripts/screen.py","src/briefbench/maintenance.py","src/briefbench/research.py"))
    files.extend("scripts/materials/compact_"+p+".py"
                 for p in ("bank","repair","review","data","records","plans","writing"))
    return a.digest({f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files})


def directory():
    path = log.data_dir(os.environ)
    require(not log.linked(path) and not log.linked(path/"shared"), "Use the original private home without links.")
    return a.private(path) / "shared"


def save(path, data):
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False, sort_keys=True)
    require(scrub(encoded,presets.secret_values(os.environ))==encoded and log.keep(path,encoded.encode(),True),
            "Changed, unsafe or linked private record. Preserve the original study.")


def read(path):
    require(not log.linked(path) and path.is_file() and path.stat().st_nlink==1, "Missing or linked private record.")
    with log.file_in(path,"rb") as stream:
        return log.json_object(stream.read())


def folder(name):
    require(isinstance(name,str) and name and name[0].isalnum(), "Start a private study name with a letter or digit.")
    result = directory()/experiment.check_name(name)
    require(not log.linked(result), "Linked study folder.")
    return result


def access(worker, model):
    """An anonymous period identity is stable only within the original private home."""
    env = presets.grader_env(os.environ)
    try:
        agent, exe = cli._ready(worker,env)
        version = cli._version(exe,env)
        require(version and model in (agent.review_rates or {}), "A standard-speed credit schedule is required.")
        snap = agent.allowance(exe,env,model,"medium",str(directory()),credits=True,delivery=True)
        require(snap["paid"] is True and snap["plan"]=="business" and 0<=time.time()-snap["at"]<=120
                and snap["period_end"]>time.time() and 0<=snap["used"]<snap["limit"]
                and math.isfinite(snap["limit"]), "Cannot verify current Business credits.")
        identity = dict(worker=worker, version=version, model=model, effort="medium", speed="standard",
                        global_sha=presets.acceptance_context(), rates=agent.review_rates[model],
                        **{k:snap[k] for k in ("account","plan","limit","period_end")})
        return identity, snap, agent, exe
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError):
        raise ConfigError("Cannot verify login, effective settings, isolation or current allowance. No new turn.") from None


def cost(usage, rates):
    return sum(usage[k]*rates[k] for k in log.TOKEN_FIELDS)/1_000_000


def limits(plan, snap, records):
    rates = plan["host"]["rates"]
    reserve = max([RESERVE, *(row["tokens"] for row in records)])
    charge = math.ceil(reserve*max(rates.values())/1_000_000)
    estimated = sum(cost(row["usage"],rates) for row in records)
    observed = snap["used"]-plan["initial"]
    require(observed>=0 and (not records or snap["used"]>=records[-1]["after"]["used"]),
            "Allowance rolled back. Retain the original records.")
    require(sum(row["tokens"] for row in records)+reserve<=plan["tokens"]
            and max(estimated,observed)+charge<=plan["credits"]
            and snap["limit"]-snap["used"]>=plan["credits"]-max(estimated,observed)+charge,
            "Insufficient token or credit reserve for another call. Keep the existing ledger.")


def check_pool(plan):
    """Changing a display name cannot turn an interrupted call into an untried job."""
    path = log.data_dir(os.environ)/log.LOG_NAME
    require(not log.linked(path), "Linked private log.")
    events = log.read_entries(path,strict=True) if path.exists() else []
    names = {row["experiment"].removeprefix("shared.") for row in events
             if row.get("phase")=="shared" and str(row.get("experiment","")).startswith("shared.")}
    # A truncated or replaced central log must not make an existing reservation
    # disappear. An untouched plan has no turn directories and reserves no call.
    for place in directory().iterdir():
        require(not log.linked(place), "Linked shared pool entry.")
        if place.is_dir() and any(p.is_dir() for p in place.iterdir()):
            names.add(place.name)
    for name in names-{plan["name"]}:
        previous = load(name)
        records = restore(previous)
        require(all(measured(r) and r.get("verified_period") for r in records.values()),
                "Unresolved shared usage. Preserve the original private ledger.")
        if previous["mode"]!=plan["mode"] or previous["host"]!=plan["host"]:
            continue
        if plan["mode"]=="author":
            duplicate = previous["need"]==plan["need"]
        else:
            seen = {a.digest(t["visible"]) for t in previous["tasks"]}
            reserved = previous["share"] and all(plan[k]==previous[k] for k in
                       ("tasks","settings","edition","implementation","tokens","credits"))
            require(not reserved or plan.get("reuse"), "There is a reserved control roster. Review the original and use --reuse after completion.")
            duplicate = (plan["source"]["change"]==previous["source"]["change"] and
                         any(a.digest(t["visible"]) in seen for t in plan["tasks"]))
        require(not duplicate, "A matching dispatch exists. Report or resume the original study.")


def freeze(plan, snap):
    require(plan["host"] and snap and plan["maximum"]>0 and not plan["gaps"],
            "Resolve coverage and run a read-only account check before freezing.")
    place = folder(plan["name"])
    require(not place.exists(), "Use the original plan and ledger. This study name is taken.")
    plan.update(initial=snap["used"],home=a.digest(str(directory())))
    limits(plan,snap,[])
    check_pool(plan)
    place.mkdir(mode=0o700,parents=True)
    save(place/"plan.json",plan)
    pin = a.digest(plan)
    save(place/"seal.json",dict(pin=pin))
    return pin


def load(name):
    home = folder(name)
    plan = read(home/"plan.json")
    require(plan["name"]==name and plan["protocol"]==PROTOCOL and a.digest(plan)==read(home/"seal.json")["pin"]
            and plan["home"]==a.digest(str(directory())), "Wrong home, version or changed plan.")
    return plan


def measured(receipt):
    return log.metered(receipt) and receipt.get("usage") is not None and set(receipt["usage"])==set(log.TOKEN_FIELDS)


def restore(plan):
    """Verify both the append-only shared log and every private observation before reuse."""
    path = log.data_dir(os.environ)/log.LOG_NAME
    place = folder(plan["name"])
    require(not log.linked(path), "Linked private log.")
    events = log.read_entries(path,strict=True) if path.exists() else []
    rows = [r for r in events if r.get("experiment")=="shared."+plan["name"]]
    starts = [r for r in rows if r["kind"]=="workflow-turn-start"]
    finishes = [r for r in rows if r["kind"]=="workflow-turn-finish"]
    require(len({r["id"] for r in rows})==len(rows) and len(starts)+len(finishes)==len(rows) and len(starts)<=plan["maximum"]
            and len({r["pair"] for r in starts})==len(starts)
            and all(r["phase"]=="shared" and r["pin"]==a.digest(plan) for r in rows), "Duplicate or foreign reservation.")
    records = {}
    for i,row in enumerate(starts):
        slot = row["pair"]
        require(slot.isascii() and slot.replace("-","").isalnum() and row==rows[2*i], "Invalid reservation order.")
        directory = place/slot
        require(not log.linked(directory), "Linked turn folder.")
        start = read(directory/"start.json")
        require(start["pin"]==row["pin"] and start["role"]==row["side"] and start["slot"]==slot
                and a.digest(start)==row["request_sha256"],
                "The original dispatch changed.")
        if i>=len(finishes):
            records[slot] = dict(ok=False,reason="unfinished reservation",role=start["role"],tokens=None,usage=None)
            continue
        end = finishes[i]
        require(end==rows[2*i+1] and end["request_sha256"]==row["request_sha256"], "Invalid turn ordering.")
        result = read(directory/"receipt.json")
        require(end["start"]==row["id"] and end["pair"]==slot and end["side"]==row["side"]
                and end["receipt_sha256"]==a.digest(result)
                and result["request"]==a.digest(start) and result["role"]==start["role"]
                and all(end[k]==result[k] for k in ("tokens","usage","ok","seconds"))
                and (not result["ok"] or measured(result) and result["verified_period"] and result["model"]==plan["model"]
                     and PACKET["conforms"](result["response"],start["schema"])), "Invalid or modified turn receipt.")
        records[slot] = result
    require(len(finishes)<=len(starts) and {p.name for p in place.iterdir() if p.is_dir()}==records.keys(),
            "Missing log or unmatched reservation. Do not restart.")
    return records


class Session:
    def __init__(self, plan, execute=False, limit=None):
        self.plan, self.pin = plan, a.digest(plan)
        self.execute, self.limit, self.started = execute, limit, 0
        self.records = restore(plan)
        if execute:
            check_pool(plan)
            require(plan["implementation"]==implementation(), "Implementation changed. Keep this study for reporting.")
            require(all(r["ok"] for r in self.records.values()), "Failed or unmetered turn. Never repeat this attempt.")

    def call(self, slot, role, prompt, schema, check=None):
        plan = self.plan
        place = folder(plan["name"])/slot
        request = dict(pin=self.pin,slot=slot,role=role,prompt=prompt,schema=schema)
        if slot in self.records:
            record = self.records[slot]
            if self.execute:
                require(read(place/"start.json")==request, "Resumed input differs from the original dispatch.")
            return record if record["ok"] else None
        if not self.execute or self.limit is not None and self.started>=self.limit:
            return None
        require(len(self.records)<plan["maximum"] and not place.exists() and not log.linked(place), "Unplanned or invalid turn.")
        require(PACKET["schema_supported"](schema), "Unsupported reply contract.")
        host, before, agent, exe = access(plan["worker"],plan["model"])
        require(host==plan["host"], "Host, account, settings, period or limits changed.")
        limits(plan,before,list(self.records.values()))
        ledger = log.prepare(os.environ)
        secrets = presets.secret_values(os.environ)
        place.mkdir(mode=0o700)
        save(place/"start.json",request)
        common = dict(experiment="shared."+plan["name"], pair=slot, phase="shared", side=role,
                      pin=self.pin, request_sha256=a.digest(request))
        start = log.header("workflow-turn-start") | common
        log.append(ledger,start,secrets)
        self.started += 1
        tick = time.monotonic()
        result = dict(role=role,request=a.digest(request),before=before,after=None,response=None,
                      tokens=None,usage=None,model=None,ok=False,verified_period=False,reason="turn interrupted")
        try:
            with TemporaryDirectory(prefix="bb-delivery-") as work:
                done, reply = PACKET["blind_turn"](agent,exe,presets.grader_env(os.environ),Path(work),place,host | dict(schema=schema),prompt)
                result.update(seconds=done.seconds,model=reply.model,usage=reply.usage,tokens=reply.tokens,
                              reason="unmetered or unexpected session")
                after_host, after, _, _ = access(plan["worker"],plan["model"])
                result.update(after=after,verified_period=after_host==host and after["used"]>=before["used"])
                if (done.code==0 and not reply.error and not reply.tool_activity and not any(Path(work).iterdir())
                        and measured(result) and reply.model==host["model"]
                        and result["verified_period"]):
                    result["reason"] = "response outside schema"
                    response = log.json_object(reply.text)
                    if PACKET["conforms"](response,schema):
                        result.update(response=response,reason="local check interrupted")
                        if check:
                            result["grade"] = check(response)
                        result.update(ok=True,reason=None)
        except (OSError, ValueError, KeyError, TypeError, AgentError, ConfigError, subprocess.SubprocessError):
            pass
        finally:
            result.setdefault("seconds",round(time.monotonic()-tick,2))
            save(place/"receipt.json", result)
            log.append(ledger,log.header("workflow-turn-finish") | common | {
                "start":start["id"],"receipt_sha256":a.digest(result),
                **{k:result[k] for k in ("ok","seconds","tokens","usage")}},secrets)
            self.records[slot] = result
        if not result["ok"]:
            raise AgentError(f"Stopped at {slot} ({result['reason']}). Report this ledger. Do not retry.")
        return result


def usage(records, plan):
    groups = {}
    totals = {k:0 for k in log.TOKEN_FIELDS}
    for result in records.values():
        group = groups.setdefault(result["role"],dict(calls=0,failed=0,unknown=0,known_seconds=0,usage=dict.fromkeys(totals,0)))
        group["calls"] += 1
        group["failed"] += int(not result["ok"])
        group["known_seconds"] += result.get("seconds",0)
        if measured(result):
            for k,v in result["usage"].items():
                totals[k] += v
                group["usage"][k] += v
        else:
            group["unknown"] += 1
    latest = next(reversed(records.values()),{})
    estimate = cost(totals,plan["host"]["rates"])
    movement = latest["after"]["used"]-plan["initial"] if latest.get("verified_period") else None
    for group in groups.values():
        group["estimated_credits"] = cost(group["usage"],plan["host"]["rates"])
    return dict(calls=len(records),by_role=groups,known_tokens=sum(totals.values()),usage=totals,
                unknown=[k for k,r in records.items() if not measured(r)],
                failures={k:r["reason"] for k,r in records.items() if not r["ok"]},
                estimated_credits=estimate,account_movement=movement,
                over_limit=sum(totals.values())>plan["tokens"] or max(estimate,movement or 0)>plan["credits"],
                attribution="Includes other activity and delayed readings. No window percentage inferred.",
                weekly=None,short=None,operator_minutes=None,daily_cost=None)
