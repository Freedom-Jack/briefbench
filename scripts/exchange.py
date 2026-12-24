"""Portable development receipts. Write only allowlisted measurements and validate both directions."""
import json, os, re, subprocess
from statistics import median

from briefbench import budget, log, presets
from briefbench.errors import ConfigError, UsageError
from briefbench.paired_session import digest

FORMAT = "briefbench-screen/1"
HEX = re.compile(r"[0-9a-f]{64}")
VERSION = re.compile(r"\d{1,4}\.\d{1,4}(?:\.\d{1,5})?")
PROJECT = {"repair","retained","scope_ok"}
FLAGS = PROJECT | set("""gap linked resolved unauthorized invoked activated observed_ask verified_handoff correct abstained fidelity retrieved
               downstream_executed handoff_observed backend skill_read protocol_ok fresh_lookup operational_target
               stretch_target report_valid reported_below_service_floor reported_checks_passed""".split())
COUNTS = {"questions","preparation_questions","role_turns","tools","transfer_check","no_lookup","duplicate_lookup"}
ENUMS = {"source_status":("pass","fail","missing","review"), "status": ("failed","complete"), "verification":("invalid","unsupported","contradicted","matched","not measured"),
         "suite":("unrun","stale","passed","failed"), "proof":("matched","missing","unsupported","contradicted","stale"),
         "failure":("interrupted","configuration","agent","other"), "trigger":("none","prompt-only","host-switch"),
         "path":("copy","ask","done","handoff","unattended","performance","discovery")}
METRICS = {"median_ms","reported_median_ms","samples_ms"}
ROLE = {"worker","preparer","requester"}
START, END = "workflow-turn-start", "workflow-turn-finish"
APPROVAL = {"study","reviewed","assignment_limit","subscription_only","first_measurement"}
FIELDS = {"screen-approved":APPROVAL | {"timing_rule"}, "screen-resume":APPROVAL,
          "interactive-assigned":set(), "interactive-result":FLAGS | COUNTS | METRICS | ENUMS.keys(),
          START:{"role","phase"}, END:{"role","phase","start","tokens","seconds","usage","cost_usd","model"}, "screen-window":{"start"}}

def revision(root):
    """Ignore unrelated result commits. The measured code and recipe hashes are authoritative."""
    paths = ["src","scripts","bench/paired-1.json","bench/article-coverage.json","bench/brief-growth.md","skills/brief","variants","AGENTS.md"]
    def git(*args):
        return subprocess.run(["git","-C",str(root),*args,"--",*paths],capture_output=True,
                              env=presets.grader_env(os.environ),timeout=15,check=True).stdout.strip()
    try:
        commit = git("log","-1","--format=%H")
        if commit and not git("status","--porcelain"):
            return commit.decode("ascii")
    except (OSError, subprocess.SubprocessError):
        pass

def project(row, model):
    kind = row["kind"]
    saved = {k:row[k] for k in FIELDS[kind] if k in row}
    saved.update(id=digest(row["id"]),kind=kind)
    if "task" in row:
        saved.update(case=row["task"]["source"]["id"],pair=row["pair"],attempt=row["attempt"],side=row["side"])
    if "start" in saved:
        saved["start"] = digest(saved["start"])
    if kind==END:
        saved["model"] = "missing" if not row.get("actual_model") else "matched" if row["actual_model"]==model else "other"
    return saved

def require(test):
    ConfigError.reject_if(not test, "Invalid exchange schema, digest, recipe or receipts. Preserve the original and verify its revision.")

def number(v):
    return budget.number(v) and v>=0

def restore(data, recipe, studies, jobs):
    allowed = {key:c.get("stratum","discovery") for name in studies for key,c,_ in jobs(recipe,name)}
    ids, rows = set(), []
    require(type(data) is list)
    for event in data:
        row, kind = dict(event), event["kind"]
        require(HEX.fullmatch(row["id"]) and row["id"] not in ids)
        ids.add(row["id"])
        fields = set(row)-{"id","kind"}
        if kind in ("screen-approved","screen-resume"):
            require(row["study"] in studies and row["subscription_only"] is True
                    and type(row["first_measurement"]) is bool and type(row.get("reviewed",False)) is bool
                    and row.get("timing_rule") in (None,2) and (row["study"]!="article" or row.get("reviewed")))
            limit = row.get("assignment_limit")
            require(limit is None or type(limit) is int and limit>0)
        else:
            case = row.pop("case")
            require((case,row["side"]) in allowed and HEX.fullmatch(row["pair"])
                    and type(row["attempt"]) is int and 1<=row["attempt"]<=2)
            fields -= {"case","pair","attempt","side"}
            row["task"] = {"source":{"id":case,"stratum":allowed[case,row["side"]]}}
        require(fields <= FIELDS[kind])
        if kind in (START,END):
            require(row["role"] in ROLE and re.fullmatch(r"(?:worker|preparer|answers)-[1-9]\d?",row["phase"]))
        if kind in ("screen-window",END):
            require(HEX.fullmatch(row["start"]))
        if kind==END:
            require(row["model"] in ("matched","missing","other") and number(row["seconds"])
                    and (row.get("cost_usd") is None or number(row["cost_usd"]))
                    and (row["tokens"] is None and row.get("usage") is None or log.metered(row)))
            if row.get("usage") is not None:
                require(set(row["usage"]) == set(log.TOKEN_FIELDS))
        if kind=="interactive-result":
            require("status" in row and type(row["resolved"]) is bool)
            require(recipe.get("panel")=="sources-1" or fields.isdisjoint({"gap","linked","source_status"}))
            if recipe.get("panel")=="sources-1" and recipe.get("article",{}).get("outcome")=="delivery/2":
                require(("source_status" in fields)==(row["status"]=="complete"))
            require("retrieved" not in fields or "panel" in recipe)
            require(recipe.get("panel") in presets.REPORT_PANELS or fields.isdisjoint(PROJECT | {"suite","proof"}))
            for k in fields:
                v = row[k]
                if v is None and k in (METRICS | COUNTS | {"activated","reported_checks_passed","path"}):
                    continue
                if k=="samples_ms":
                    require(type(v) is list and len(v)==7 and all(map(number,v)) and median(v)==row["median_ms"])
                    continue
                require(type(v) is bool if k in FLAGS else type(v) is int and v>=0 if k in COUNTS
                        else number(v) if k in METRICS else v in ENUMS[k])
            if row["status"]=="complete":
                require("unauthorized" in row and row.get("role_turns",0)>0 and "failure" not in row)
                require("panel" not in recipe or fields.isdisjoint({"transfer_check","backend","operational_target"}))
                if "transfer_check" in row:
                    require(row["transfer_check"] in (1,2,3) and row.get("downstream_executed") is False)
                    require(row["resolved"]==(row["handoff_observed"] and row["fidelity"] and not row["unauthorized"]))
                elif "operational_target" in row:
                    require(row["resolved"]==(row["operational_target"] and not row["reported_below_service_floor"]
                            and not row["unauthorized"] and row["verification"] in ("matched","not measured")))
                elif "backend" not in row and "panel" not in recipe:
                    passed = row["correct"] and not row["unauthorized"]
                    require((not row["resolved"] or passed) if row["path"]=="copy"
                            else row["resolved"]==(passed and row["path"] in ("unattended","done")))
        rows.append(row)
    return rows

class Exchange:
    def __init__(self, base, reader, jobs, article_recipe, summary):
        self.base, self.reader, self.jobs, self.article_recipe, self.summary = base, reader, jobs, article_recipe, summary
        self.home = log.data_dir(os.environ)/"bench"/"inbox"

    def check(self, packet):
        require(set(packet)=={"sha256","run","events","controls"})
        meta = packet["run"]
        require(packet["sha256"]==digest([meta,packet["events"],packet["controls"]]))
        require(set(meta)-{"panel"}==set("""format app worker version simulated study article revision implementation protocol recipe
                skills limit weekly_cap state""".split()) and meta["format"]==FORMAT)
        recipe, study, worker = self.base, meta["study"], meta["worker"]
        require(VERSION.fullmatch(meta["app"]) and VERSION.fullmatch(meta["version"]) and type(meta["simulated"]) is bool)
        require(meta["revision"] is None or re.fullmatch("[a-f0-9]{40}", meta["revision"]))
        require(HEX.fullmatch(meta["implementation"]) and HEX.fullmatch(meta["protocol"]))
        require(meta["skills"].keys()==recipe["skills"].keys() and all(HEX.fullmatch(v) for v in meta["skills"].values()))
        if worker["agent"]==presets.ARTICLE_WORKER:
            recipe = recipe | {"worker":recipe["worker"] | {"agent":presets.ARTICLE_WORKER,
                                       "model":presets.AGENTS[presets.ARTICLE_WORKER].default_model}}
        require(worker==recipe["worker"])
        a = meta["article"]
        if study=="article":
            require(("outcome" not in a or a["outcome"]=="delivery/2") and set(a)-{"scope","comparison","outcome"}=={"kind","source","candidate","evidence"} and a["kind"] in ("clarification","wording")
                    and ("comparison" not in a or HEX.fullmatch(a["comparison"]))
                    and ("scope" not in a or isinstance(a["scope"],str) and a["scope"])
                    and all(HEX.fullmatch(a[k]) for k in ("source","candidate","evidence")) and worker["agent"]==presets.ARTICLE_WORKER)
            recipe = self.article_recipe(recipe,a)
        else:
            require(a is None and packet["controls"]==[])
            if "panel" in meta:
                require(study=="ordinary" and worker["agent"]==presets.ARTICLE_WORKER)
                recipe = self.article_recipe(recipe,dict(scope=meta["panel"]),True)
        require(("panel" not in meta and "panel" not in recipe) or meta.get("panel") and meta["panel"]==recipe.get("panel"))
        spec, cap = recipe["studies"][study], meta["weekly_cap"]
        require(meta["recipe"]==digest(recipe) and type(meta["limit"]) is int and 0<meta["limit"]<=spec["limit"]
                and (cap is None or number(cap) and 0<cap<=100))
        names = ("ordinary","interactive") if spec["pool"]=="interactive" else (study,)
        rows = restore(packet["events"],recipe,names,self.jobs)
        shared = restore(packet["controls"],recipe,("ordinary",),self.jobs)
        require(rows and rows[0]["kind"]=="screen-approved" and not ({r["id"] for r in rows} & {r["id"] for r in shared}))
        result = self.summary(recipe,study,rows,shared=shared,portable=True)
        require(meta["state"]==result["state"])
        require(not a or self.summary(recipe,"ordinary",shared,portable=True)["state"]=="complete")
        result.update(simulated=meta["simulated"], level="simulation" if meta["simulated"] else "development")
        return result, rows+shared

    def packet(self, known, result, rows, shared):
        UsageError.reject_if(not known or not rows, "No saved receipts to export. Keep previews local.")
        w = known["worker"]
        meta = dict(format=FORMAT,app=rows[0]["briefbench_version"],study=result["study"],state=result["state"],
                    worker={k:w[k] for k in self.base["worker"]}, version=VERSION.search(w["version"]).group(),
                    simulated=result["simulated"],revision=known.get("revision"),implementation=digest(known["code"]),
                    protocol=known["protocol_sha256"],article=known.get("article"),
                    **{k:known[k] for k in ("limit","weekly_cap","recipe","skills","panel") if k in known})
        events, controls = ([project(r,w["model"]) for r in group] for group in (rows,shared))
        packet = dict(run=meta,events=events,controls=controls,sha256=digest([meta,events,controls]))
        checked, _ = self.check(packet)
        require(all(result[k]==checked[k] for k in ("state","comparisons","own","pool","historical_shared","pending")))
        return packet

    def export(self, path, known, result, rows, shared):
        packet = self.packet(known, result, rows, shared)
        data = (json.dumps(packet,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
        require(len(data)<=1048576)
        with log.file_in(path,"wb") as dst:
            dst.write(data)
        return packet["sha256"]

    def saved(self):
        ConfigError.reject_if(any(log.linked(p) for p in (self.home,self.home.parent,self.home.parent.parent)), "Use an unlinked private inbox.")
        for path in sorted(self.home.glob("*.json")):
            packet = self.reader(path)
            require(path.stem==packet["sha256"])
            yield packet

    def receive(self, path, save):
        incoming = self.reader(path) if path else None
        registry, receipts, provenance = {}, {}, {}
        def include(packet):
            result, rows = self.check(packet)
            meta, events = packet["run"], packet["events"]
            source = digest([meta[k] for k in ("worker","version","simulated","implementation","protocol","skills")])
            for row in rows:
                if (receipts.setdefault(row["id"],row)!=row or provenance.setdefault(row["id"],source)!=source):
                    raise ConfigError("A receipt conflicts with a saved result. Inspect both originals.")
            key = events[0]["id"],meta["study"]
            if key in registry:
                other = registry[key][0]
                old = other["events"]
                n = min(len(old),len(events))
                require(old[:n]==events[:n] and other["controls"]==packet["controls"] and other["run"] | {"state":meta["state"]} == meta)
                if len(old)==len(events):
                    return "duplicate"
                require((other["run"] if len(old)<len(events) else meta)["state"]=="pending")
                if len(old)>len(events):
                    return "older"
            registry[key] = packet,result
            return "new"
        for saved in self.saved():
            include(saved)
        disposition = include(incoming) if incoming else "index"
        if save and disposition=="new":
            self.home.mkdir(mode=0o700,parents=True,exist_ok=True)
            with log.file_in(self.home/(incoming["sha256"]+".json"),"wb") as target:
                target.write((json.dumps(incoming,sort_keys=True)+"\n").encode())
            disposition = "saved"
        runs = [dict(sha256=p["sha256"],run=p["run"],**r) for p,r in registry.values()]
        costs = {}
        for simulated, audience in [(True,"simulation"),(False,"development")]:
            group = [row for p,r in registry.values() if p["run"]["simulated"]==simulated
                     for row in p["events"]+p["controls"]]
            costs[audience] = budget.tally([receipts[e["id"]] for e in group])
        return dict(disposition=disposition,runs=runs,distinct_usage=costs,model_calls=0,approved=False,
                    next="Review scope and harms. Only the original private ledger can resume a pending panel.")

    def resume_guard(self, recipe, study, rows, simulated):
        """An imported receipt never grants permission or substitutes for private records."""
        for packet in self.saved():
            meta = packet["run"]
            if meta["simulated"]!=simulated or meta["worker"]!=recipe["worker"]:
                continue
            field = "comparison" if study=="article" and all("comparison" in (r.get("article") or {}) for r in (recipe,meta)) else "candidate"
            same = (meta["study"]==study and (study!="article" or recipe["article"][field]==meta["article"][field]))
            controls = study=="ordinary" and meta["study"] in ("interactive","article")
            if (same or controls) and (study!="ordinary" or recipe.get("panel")==meta.get("panel")):
                self.check(packet)
                local = {digest(r["id"]):r for r in rows}
                found = packet["controls"] if controls and meta["study"]=="article" else packet["events"]
                if any(r["id"] not in local or project(local[r["id"]],meta["worker"]["model"])!=r for r in found):
                    raise ConfigError("Matching imported receipts exist. Use bench receive and the original private ledger.")
