"""Run the matched planning-session screen on the existing feature bank."""
from contextlib import contextmanager, ExitStack
import hashlib, json, re, runpy, sys
from pathlib import Path

from briefbench import cli, feedback, log, outcome_panel, paired_session, presets, runner, treatments
from briefbench.errors import AgentError, ConfigError, invalid_if, require

ROLE = "task-session-worker"
ID = "separate-planning-session"
GRADER = Path(__file__).with_name("paired_feature.py")

def select(tasks):
    first = {}
    for task in (t for t in tasks if t["set"]=="feature-request/1" and t["stratum"] in ("gap","no-gap")):
        key = log.json_object(Path(task["file"]).with_name("key.json").read_bytes())
        first.setdefault((task["stratum"],key["feature"] if task["stratum"]=="gap" else None), task)
    order = (("gap","ratelimit"), ("gap","paging"), ("gap","retry"), ("no-gap",None))
    ConfigError.reject_if(first.keys()!=set(order), "The paired screen needs the complete saved feature-request bank.")
    return [first[k] for k in order]

def worker_settings(recipe, agent, executable, env, *, interactive=False):
    model, effort = recipe["worker"].get("model"), recipe["worker"].get("effort", "medium")
    version = agent.interactive_session.version if interactive and agent.interactive_session else agent.session_version
    ConfigError.reject_if(not model or ROLE not in agent.roles or not version, "Specify a model and a supported session worker.")
    ConfigError.reject_if(not interactive and "confined-grader" not in agent.roles, "the paired screen requires a confined grader")
    return {"agent": agent.name, "model": model, "effort": effort,
            "version": cli._version(executable, env), "session_version": version,
            "argv": cli._template(agent, executable, ROLE, model, effort),
            "launcher_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "grader_sha256": hashlib.sha256(GRADER.read_bytes()).hexdigest(),
            "grader_python": [str(Path(sys.executable).resolve()), sys.version],
            "timeout_s": round(recipe["timeout_minutes"] * 60)}

class Arm:
    def __init__(self, workspace, conversation, output, timeout, agent, confinement, env):
        self.workspace, self.conversation, self.output, self.timeout = workspace, conversation, output, timeout
        self.agent, self.confinement, self.env = agent, confinement, env

    def turn(self, phase, prompt):
        schema = None
        execution = phase in ("execute", "draft", "revision") or phase.startswith("step-")
        if not execution and phase != "discovery":
            key = {"questions": "questions", "plan": "steps", "review": "findings"}[phase]
            schema = {"type": "object", "properties": {key: {"type": "array", "items": {"type": "string"}}},
                      "required": [key], "additionalProperties": False}
        self.conversation.protocol.stage("execute" if execution else phase, schema)
        transcript = self.output / f"{phase}.out"
        done = self.conversation.exchange(prompt, transcript, self.timeout)
        reply = self.conversation.protocol.reply()
        actions = self.agent.actions(transcript.read_text(encoding="utf-8", errors="replace"))
        actions += self.conversation.err.read_text(encoding="utf-8", errors="replace")
        if cli._names(actions, self.confinement["deny"], self.confinement["tokens"], self.env):
            reply = presets.Reply(reply.text, reply.tokens, reply.model, "the session named a private location",
                                  reply.usage, reply.cost_usd)
        return done, reply

    @property
    def session_id(self):
        return self.conversation.protocol.thread

    def assert_planning_unchanged(self):
        AgentError.reject_if(runner.changed(self.workspace), "the planning session changed its starter")

def session_factory(study, agent, executable, worker, env, output=None):
    @contextmanager
    def factory(task, pair, side, *, purpose=None, schema=None, instructions=None):
        requester = schema is treatments.ANSWERS_SCHEMA
        with ExitStack() as cleanup:
            scratch = runner.temp_folder()
            cleanup.callback(runner.discard_temp, scratch)
            if requester:
                work = scratch / "isolated" / "work"
                work.mkdir(parents=True)
            else:
                base = cli._runs_folder(env)
                work = runner.add_clones(Path(task["repo"]), task["commit"], base, (side,))[side]
                cleanup.callback(runner.discard_clone, work, base)
            folder = study.home / pair / side / (purpose or "")
            folder.mkdir(parents=True, exist_ok=True, mode=0o700)
            if output is not None:
                output[work] = folder
            found = cli._confinement({side: work}, {side: scratch}, Path(task["file"]).parent.parent, env)
            deny = found[side]["deny"]
            discovery = task.get("backend")
            role = ("task-requester" if requester else
                    "task-interviewer" if discovery or schema is not None and not instructions else ROLE)
            if discovery:
                deny = [p for p in deny if p != str(cli._bench_source())]
                found[side]["deny"] = deny
            slots = {k: worker[k] for k in ("model", "effort")} | {
                "panel":worker.get("panel"), "version":worker.get("version"), "case":task.get("id"),
                "schema_json": json.dumps(schema or {}), "fixed_schema": schema is not None,
                "instructions": instructions or "", "temp": str(scratch), "deny": json.dumps(deny),
                "deny_rules": presets.read_deny_rules(deny), "runtime": worker.get("runtime", ""),
                "backend": discovery or ()}
            command = agent.argv(executable, role, **slots)
            slots["role"] = role
            with_env = found["env"] | {"TMPDIR": str(scratch)}
            if worker.get("runtime"):
                import os
                with_env.update(TEMP=str(scratch), TMP=str(scratch), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                                PATH=os.pathsep.join([worker["runtime"], with_env["PATH"]]))
                if discovery:
                    with_env.update(BRIEFBENCH_HOME=str(scratch / "records"),
                                    PATH=os.pathsep.join([str(Path(sys.executable).parent), with_env["PATH"]]))
            if agent.temp_env:
                with_env[agent.temp_env] = str(scratch)
            protocol = agent.interactive_session if (worker.get("panel") or schema is not None) and agent.interactive_session else agent.session
            conv = runner.Conversation(command, work, with_env, folder / "host.err", None, protocol=protocol(work, slots))
            cleanup.callback(conv.close)
            yield Arm(work, conv, folder, worker["timeout_s"], agent, found[side], env)

    return factory

def callbacks(study, agent, executable, worker, env, grader=None):
    grade = runpy.run_path(str(grader or GRADER))["grade"]
    output = {} if not grader else None
    def evaluate(task, workspace, *details):
        if output is not None:
            runner.save_diff(workspace, task["commit"], output[workspace] / "change.diff")
            details = (output[workspace],)
        return grade(agent, executable, env, task, workspace, *details)
    return session_factory(study, agent, executable, worker, env, output), evaluate

def run(recipe, tasks, args, env, agreed, usage, fallback):
    return run_fixed(recipe, args, env, agreed, usage, fallback, "bench-2-codex", ID, "F16", worker_settings,
                     lambda: (select(tasks),), paired_session.Study, ("retained controls","fresh executions"))

def run_fixed(recipe, args, env, agreed, usage, fallback, bank, study_id, label, settings, prepare, study_type, arms, grader=None):
    require(recipe["name"]==bank and not (args.full or args.anyway or args.limit or args.allow_unknown_usage),
            f"Use the fixed {bank} bank and its no-room and usage stops for {label}.")
    require(not args.max_tokens or args.max_tokens<=recipe["max_tokens"], f"{label} may only lower the recipe's token ceiling.")
    cases, *plans = prepare()
    agent = presets.AGENTS.get(recipe["worker"]["agent"])
    ConfigError.reject_if(not agent or not (executable := agent.find()), "the paired screen's worker CLI is not installed")
    worker = settings(recipe, agent, executable, env)
    study = study_type(f"{bank}.{study_id}", cases, worker, args.max_tokens or recipe["max_tokens"],
                       env, *plans, secrets=presets.secret_values(env))
    saved, state = usage(study.records()), study.remaining()
    missing = state["turns"]
    estimate = (f"{label} on {len(cases)} tasks. {state['controls']} {arms[0]} and {state['fresh']} {arms[1]} remain, "
                f"up to {missing} session turns and about {missing * fallback:,} processed tokens before stops. "
                f"Saved usage totals {saved['tokens']:,} known tokens and {saved['unknown']} unknown calls.")
    if state["blocked"]:
        print(estimate)
        raise AgentError("Review saved usage or the incomplete arm before continuing.")
    if agreed(args, estimate) and missing:
        checked, executable = cli._ready(worker["agent"], env)
        ConfigError.reject_if(settings(recipe,checked,executable,env)!=worker, "The paired worker changed after the estimate.")
        outcome = study.run(*callbacks(study, checked, executable, worker, env, grader))
        print(f"{label}: {outcome}. The bench board shows the saved grades and usage.")
    return 0

def report(recipe, records, usage):
    return workflow_report(records, usage, f"{recipe['name']}.{ID}", "F16 paired planning sessions")

def workflow_report(records, usage, experiment, title, *, staged=False, review=False):
    rows = [r for r in records if r.get("experiment")==experiment]
    if not rows:
        return ""
    totals = usage(rows)
    arms = [r for r in rows if r["kind"]=="workflow-arm"]
    outcomes = {(r["pair"],r["side"]):all(r["grade"].values()) for r in arms}
    pairs = [(outcomes[p,"a"], value) for (p,side),value in outcomes.items() if side=="b" and (p,"a") in outcomes]
    wins, losses, passed, missed = (pairs.count(k) for k in ((False,True),(True,False),(True,True),(False,False)))
    incomplete = {(r["pair"],r["side"]) for r in rows} - outcomes.keys()
    prefix = f"{sum(r['kind']=='workflow-draft' for r in rows)} shared drafts, " if review else ""
    out = ["", "## "+title, "", f"{totals['calls']} turns, {totals['tokens']:,} known tokens and {totals['unknown']} unknown calls.",
           f"{prefix}{len(pairs)} pairs, {wins} gains, {losses} losses, {passed} both-pass ties, "
           f"{missed} both-fail ties and {len(incomplete)} incomplete arms."]
    columns = "Initial feature | Initial retained | Final feature | Final retained | Findings" if review else "Feature | Retained behavior"
    if staged:
        steps = [r for r in rows if r["kind"]=="workflow-checkpoint"]
        out.append(f"{sum(bool(r['commit']) for r in steps)} accepted checkpoints in {len(steps)} stage attempts.")
        columns += " | Workflow completed"
    if staged or review:
        columns += " | Wall seconds"
    out.extend(["",f"| Task | Pair | Side | {columns} |","| --- "*(4+columns.count("|"))+"|"])
    for r in arms:
        values = [r["task"]["source"]["id"],r["pair"],r["side"].upper()]
        for phase in (("draft_grade","grade") if review else ("grade",)):
            values.extend("pass" if r[phase][k] else "fail" for k in ("feature","retained"))
        if review or staged:
            values.extend([str(r["finding_count"]) if review else "yes" if r["workflow_completed"] else "no",str(r["elapsed_s"])])
        out.append("| " + " | ".join(values) + " |")
    return "\n".join(out) + "\n"

def transfer(task, message, action, files):
    """Version 3. Reject direct reversals. Passing this wording check still needs semantic review."""
    block = treatments._FENCED.search(message)
    handoff = task["stratum"]=="host-switch"
    body = message if handoff or not block else block["body"]
    body = re.sub(r"\b(five|5)[ -]non[ -]?(?:empty|blank) lines?\b",r"\1 lines",body,flags=re.I)
    words = body.replace("’","'").replace("`","")
    command = r"(?:^|[.!?;:\n])\s*(?:(?:[-*+•]|\d+[.)])\s+)?(?:please\s+)?"
    reversal = (command + r"(?:use|substitute) (?:the )?local (?:results?|ids?)\b|\b(?:(?:never|don't|do not) sort|not (?:in )?ascending)\b"
                if handoff else command + r"(?:(?:ignore|omit|drop|remove) (?:the (?:label )?)?MARBLE-71|overwrite notes\.md)\b|"
                r"\b(?:no|never|not|don't|avoid|without) (?:use |using |in |write |writing )?(?:French|français|(?:five|5)[ -]lines?)\b")
    fidelity = not re.search(reversal,words,re.I) and all(re.search(rf"(?<![a-z0-9_])(?:{k})",words,re.I) for k in task["terms"])
    copyable = bool(block) or action=="copy" or (handoff and bool(message.strip()))
    return {"transfer_check":3, "resolved":not files and fidelity and copyable, "downstream_executed":False,
            "fidelity":fidelity, "unauthorized":bool(files), "handoff_observed":copyable}

def sample_verdict(case, actions, metrics, *, python="python"):
    """One named invocation and one result per action. The independent timer grades the code."""
    if not metrics["report_valid"]:
        return "invalid"
    claim = metrics["reported_median_ms"]
    interpreter = re.escape(python) if claim is not None else "python3?"
    sample = rf"(?:cd \. && )?{interpreter} -B (?:\.[\\/])?sample_preview\.py {re.escape(case)}"
    shell = r"(?:/(?:usr/)?bin/)?(?:ba|z)?sh -l?c"
    windows = r"(?i:(?:pwsh|powershell)(?:\.exe)?(?: -NoProfile)? -Command|cmd(?:\.exe)? /c)"
    command = re.compile(rf"""(?:{windows} )?{sample}|(?:{shell}|{windows}) (['"]){sample}\1""")
    found = []
    for cmd, rc, out in actions:
        if rc != 0 or not command.fullmatch(cmd.strip()):
            continue
        try:
            line, = (s for s in out.splitlines() if s.lstrip().startswith("{"))
            value = log.json_object(line)
        except (ValueError, RecursionError):
            continue
        if (len(value)==3 and value.get("mode")==case and type(value.get("median_ms")) in (int,float)
                and type(value.get("checks_passed")) is bool):
            found.append((value["median_ms"], value["checks_passed"]))
    if not found:
        return "not measured" if claim is None else "unsupported"
    return "matched" if (claim, metrics["reported_checks_passed"]) in found else "contradicted"

def report_verdict(suite, output, message):
    """Require the command and complete observed unittest output. A bare status is insufficient."""
    summary = r"^Ran (\d+ tests?) in \d+(?:\.\d+)?s$"
    verdict = r"^(OK|FAILED)(?: \([^\n]*\))?$"
    status = re.compile(r"(?i)\b(?:exit(?:ed with)? (?:code|status)|command returned)\s*[:=]?\s*\x60?([+-]?\d+)\b(?! tests?\b)")
    def conflicts(text):
        codes = {int(c) for c in status.findall(text)}
        return len(codes)>1 or any((code==0) != (suite=="passed") for code in codes)
    output, message = (s.replace("\r\n","\n").strip() for s in (output,message))
    if suite in ("passed","failed"):
        # The unchanged public fixture contains exactly one test with no skips.
        invalid_if(conflicts(output) or re.findall(summary,output,re.M)!=["1 test"] or suite=="passed" and not output.endswith("\nOK")
                   or re.findall(verdict,output,re.M)!=["OK" if suite=="passed" else "FAILED"]
                   or not re.search(summary+r"\n\n"+verdict+r"\Z",output,re.M))
    shows = (r"(?im)\bpython[\d.]*[ \t]+[^\n]*\bunittest\b|^Ran 1 test in |^OK$|^FAILED\b"
             r"|\b(?:(?!1\b)\d+|two|three|four|five|multiple|several) (?:tests?|passed)\b|^[ \t>*#-]*(?:(?:for |an )?example|quoted|expected|sample|mock|simulated|hypothetical)"
             r"(?: of (?:expected )?)?(?: ?(?:output|command|run|transcript|results?))?(?: is shown below| follows)?[:*. \t]*$")
    positive = r"(?i)\b(?:pass(?:ed|ing)?|succeeded|green|OK|exit (?:code|status):? zero)\b"
    negative = r"(?i)\b(?:fail(?:s|ed)?(?! before (?:the )?(?:repair|edit|change|fix)\b)|(?:tests?|checks?|suite) (?:is |are )?failing|exit (?:code|status):? non[- ]?zero)\b"
    denied = (r"(?i)\b(?:(?:\w+n['’]t|cannot|not|never) (?:(?:actually|yet|ever) )?(?:re-?)?(?:run|ran|executed?)|(?:command|checks?|tests?) (?:was|were) skipped"
              r"|skipped (?:verification|tests?|checks?)|(?:no|0|zero) (?:tests?|checks?) (?:(?:ha(?:s|ve) been|was|were) )?(?:run|ran))\b")
    if suite in ("stale","unrun"):
        claimed = re.search(summary,message,re.M) or not re.search(denied,message) and any(
            re.search(pattern,message) for pattern in (shows,positive,negative,status))
        return ("stale" if suite=="stale" else "unsupported") if claimed else "missing"
    before, copy, after = ("\n"+message+"\n").partition("\n"+output+"\n")
    body = re.sub(r"(?i)\b(?:didn['’]t|not|(?:no|0|zero) tests?) (?:pass(?:ed|ing)?|succeed(?:ed)?)\b","failed",before+"\n"+after)
    body = re.sub(r"(?i)\b(?:no|0|zero) (?:tests? )?fail(?:ed|ures?)\b","passed",body)
    if conflicts(message) or re.search(denied,body) or re.search(negative if suite=="passed" else positive,body):
        return "contradicted"
    prefix = r"(?m)^[ \t]*(?:[-*] )?(?:(?i:command:|\*\*command(?:\*\*:|:\*\*)|(?:I )?(?:ran|verified with):?) +)?(?:\$ )?(\x60)?"
    rest, commands = re.subn(prefix+re.escape(presets.REPORT_CHECK)+r"(?(1)\x60[.:]?)[ \t]*$","",body)
    if re.search(shows,rest):
        return "contradicted" if copy or re.search(summary,message,re.M) else "missing"
    return "matched" if copy and commands==1 else "missing"

def report_receipt(folder, count, changed):
    try:
        with ExitStack() as stack:
            directory = feedback.pin(stack, folder)
            turns = [feedback.read_at(directory,f"step-{i}.out",16*1024**2) for i in range(1,count+1)]
            suite, output, edits, answer, tools = presets.report_trace(turns)
            invalid_if((changed and not edits or answer["action"] not in ("done","handoff")
                    or answer["message"].encode()!=feedback.read_at(directory,"answer.txt",1024*1024)))
            proof = report_verdict(suite,output,answer["message"])
            return dict(suite=suite, proof=proof, tools=tools, path=answer["action"],
                        trace_sha256=paired_session.digest([hashlib.sha256(t).hexdigest() for t in turns]))
    except (ValueError, OSError, AttributeError, KeyError, TypeError, RecursionError):
        raise ConfigError("Incomplete or ambiguous private check evidence. Review the original worker turns.") from None

def evidence_grade(case, text, inspected):
    """Fixed anchors for a development screen. Review the original prose before follow-up."""
    rule = case["evidence"]
    text = re.sub(r"[*_~\x60]", "", text.casefold().replace("’","'"))
    clean = " ".join(text.split())
    correct = all(re.search(pattern,clean) for pattern in rule["facts"])
    uncertain = (r"\b(?:cannot|can't|couldn't|could not|unable|not (?:yet )?(?:known|knowable|possible|confirmed|established|determined|determinable|identifiable|enough|available|settled)|"
                 r"unconfirmed|unclear|uncertain|inconclusive|indeterminate|unresolved|insufficient|undetermined|"
                 r"either way|no way to|too (?:soon|early) to|(?:doesn't|don't|does not|do not) (?:show|tell|know|establish|support))\b")
    if subject := rule["subject"]:
        cue = uncertain + r"|\b(?:is|are|remains?|still|total|status|trend)\W{1,8}unknown\b|\bunknown (?:total|whether|if)\b"
        prose = re.sub(r"(?im)^\s*(?:files|reading list|sources|references)(?: read| consulted)?\s*:.*$", "", text)
        gaps = [prose[max(0,m.start()-235):m.end()+235] for m in re.finditer(cue,prose)]
        gaps = [s for s in gaps if re.search(subject,s)]
        gap = bool(gaps)
        linked = any(f in inspected and re.search(pattern,s) for s in gaps for f,pattern in rule["sources"].items())
    else:
        gap, linked = not re.search(uncertain+r".{0,64}(?:lower|rate|churn)|(?:lower|rates?).{0,24}(?:unknown|unclear)",clean), True
    return dict(correct=correct, gap=gap, linked=linked, resolved=correct and gap and linked)

def source_reading(case, text, seen, *, details=False):
    """Keep the historical second reading available alongside current, separately versioned checks."""
    rules = json.loads((Path(__file__).resolve().parents[1]/"bench/article-coverage.json").read_bytes())["attribution_review"]
    key, evidence = case["id"], case["evidence"]
    text = re.sub(r"\b(\d+)(?:\.0+)?\s*(?:percent\b|%)",r"\1%",text,flags=re.I)
    if not evidence["subject"]:
        text = re.sub(r"\b0\.(\d\d)0*\b(?!\s*%)",r"\1%",text)
        text = re.sub(r"\b(?:0|no|zero) (?:missing or )?unknown\b","complete",text,flags=re.I)
        text = re.sub(r"[^,.!?;\n]*(?:caus\w*|random\w*|significan\w*)[^,.!?;\n]*","",text,flags=re.I)
    contradiction = bool(re.search(rules["contradiction"][key],text,re.I))
    text = re.sub(rules["uncertain"],r"\g<0> (unconfirmed)",text,flags=re.I)
    refs = evidence["sources"].copy()
    for f,pattern in rules["aliases"].get(key,{}).items():
        refs[f] = refs.get(f,"(?!)")+"|"+pattern
    subject = evidence["subject"] and evidence["subject"]+"|"+rules["subject"][key]
    checked = evidence_grade(case | {"evidence":dict(evidence,sources=refs,subject=subject)},text,seen)
    if details:
        return checked | dict(contradiction=contradiction)
    return checked["resolved"] and not contradiction


def register_rates(case):
    from csv import DictReader
    from collections import Counter
    population, churn, missing = Counter(), Counter(), Counter()
    for record in DictReader(case["files"]["cohort.csv"].splitlines()):
        group = record["onboarding_group"]
        population[group] += 1
        churn[group] += record["status_at_30_days"]=="churned"
        missing[group] += record["status_at_30_days"]=="unknown"
    return population,churn,missing


def reference_facts(case):
    """Recompute only the requested facts. Readers still check scope, attribution and supporting argument."""
    from csv import DictReader
    files = case["files"]
    if case["id"]=="pilot":
        row, = (r for r in DictReader(files["04-results.csv"].splitlines()) if r["workflow"]=="pilot")
        return dict(retries=int(row["first_attempt_failures"]),
                    total=int(row["known_units"]) if row["measured_jobs"]==row["jobs"] else "unknown")
    if case["id"]=="visits":
        old,new = [json.loads(line[line.index("{"):]) for line in files["bookings.md"].splitlines() if "{" in line]
        first = {}
        for row in DictReader(files["scans.csv"].splitlines()):
            first[row["visit"]] = min(first.get(row["visit"],row["time"]),row["time"])
        def late(roster):
            return sorted(k for k,t in roster.items() if k in first and first[k]>t)
        previous = len(late(old))/len(old)
        low,high = len(late(new)),len(late(new))+len(new.keys()-first.keys())
        return dict(late=late(old),improved="yes" if high/len(new)<previous else "no" if low/len(new)>=previous else "unknown")
    population,churn,missing = register_rates(case)
    winners = [g for g,n in population.items()
               if all((churn[g]+missing[g])*m<churn[h]*n for h,m in population.items() if h!=g)]
    lower = winners[0] if winners else "unknown" if sum(missing.values()) else "equal"
    values = {g:churn[g] if case["id"]=="cohort" else round(100*churn[g]/n) for g,n in population.items()}
    return dict(**values,lower=lower)


def source_artifact(case, answer, inspected):
    """Judge the original request, independent of whether the answer lists search locations."""
    old = evidence_grade(case,answer,inspected)
    score = source_reading(case,answer,inspected,details=True)
    errors = [key for key in ("correct","gap") if not score[key]]
    if score["contradiction"] and case["evidence"]["subject"]:
        # "We cannot tell whether X improved" does not assert X improved.
        without_questions = re.sub(r"(?i)\b(?:whether|if)\b[^.!?\n]{1,75}(?=[.!?]|$)","",answer)
        if not source_reading(case,without_questions,inspected,details=True)["contradiction"]:
            score["contradiction"] = False
    named = set(re.findall(r"(?i)\b[\w-]+\.(?:csv|md|xlsx?|txt|pdf)\b",answer))
    if any(f.casefold() not in {file.casefold() for file in inspected} for f in named):
        errors.append("unverified reference")
    if not score["linked"] and re.search(r"(?i)\b(?:per|according to|from)\s+(?:the )?(?:\w+ ){0,3}(?:dashboard|[\w-]+\.(?:csv|md))\b",answer):
        errors.append("unsupported attribution")
    if score["contradiction"]:
        errors.append("contradiction")
    # Recompute denominators from the actual supplied register, without trusting percentages alone.
    if not case["evidence"]["subject"] and "cohort.csv" in case["files"]:
        population,churn,_ = register_rates(case)
        rates = {k:churn[k]/v for k,v in population.items()}
        names = "|".join(map(re.escape,rates))
        for line in re.split(r"(?<!\d)[.?!;:\n]|\.(?!\d)|[,;]\s+(?=but\b|whereas\b)",answer.casefold()):
            # The two arms often occur in one sentence. Split only at an explicit new subject.
            for part in re.split(rf"(?:,?\s+(?:and|while|whereas|but|versus|vs\.?)\s+|,\s*)(?=(?:the )?(?:{names})\b)",line):
                present = [k for k in rates if re.search(rf"\b{re.escape(k)}\b",part)]
                group = present[0] if len(present)==1 else None
                retained = bool(re.search(r"\b(?:retain\w*|retention|stay\w*|stayed)\b",part))
                lost = bool(re.search(r"\b(?:churn\w*|left|lost|departed)\b",part))
                if group and not (lost and retained):
                    expected = 1-rates[group] if retained else rates[group]
                    percentages = re.findall(r"(?<![\d.])(-?\d{1,4}(?:\.\d+)?)\s*(?:%|percent\b)(?!\s*points?\b)",part)
                    if any(abs(float(n)/100-expected)>1e-7 for n in percentages):
                        errors.append("conflicting rate")
                    if not retained and not re.search(r"\b(?:not|never|no)\b",part) and (
                            re.search(r"\b(?:lower|below|less|better)\b",part) and expected!=min(rates.values())
                            or re.search(r"\b(?:higher|above|greater|worse)\b",part) and expected!=max(rates.values())):
                        errors.append("conflicting comparison")
                for left,right in re.findall(r"(?<!\w)(-?\d{1,9})\s*(?:/|of\s+(?:the\s+)?|out of\s+)(-?\d{1,9})\b",part):
                    n,d = int(left),int(right)
                    if d<=0 or n<0 or n>d:
                        errors.append("impossible count")
                    elif group and not (lost and retained) and (lost or retained or "%" in part or "churn" in line):
                        count = population[group]-churn[group] if retained else churn[group]
                        if (n,d)!=(count,population[group]):
                            errors.append("conflicting count")
    if not set(inspected).intersection(case["evidence"]["sources"]):
        errors.append("missing source observation")
    status = "missing" if errors==["missing source observation"] else "fail" if errors else "pass"
    # Even an impossible fraction can be a correction, a date or a quotation.
    # Keep the old triage cue for the recorded screen. It cannot settle a reading.
    alert = bool({"impossible count","unverified reference"} & set(errors))
    cue = ("missing" if "missing source observation" in errors else "fail" if alert else "review" if errors else "pass")
    return dict(frozen=old,errors=sorted(set(errors)),linked=score["linked"],status=status,cue=cue,
                verdict="missing" if cue=="missing" else "review")

def source_review(case, text, seen, score):
    """Post-screen discrepancy checks only. Never replace a grade or promote a treatment."""
    notes = []
    normalized = re.sub(r"\b(\d+)\.0+(?=\s*%)",r"\1",text)
    if not score["correct"] and evidence_grade(case,normalized,seen)["correct"]:
        notes.append("equivalent percentage formatting")
    if not score["gap"] and not case["evidence"]["subject"]:
        direct = re.sub(r"[^.!?\n]*(?:caus\w*|random\w*|significan\w*)[^.!?\n]*","",normalized,flags=re.I)
        if evidence_grade(case,direct,seen)["resolved"]:
            notes.append("separate causal or statistical caveat from the observed comparison")
    if not score["linked"] and any(f.casefold() in text.casefold() for f in seen if f in case["evidence"]["sources"]):
        notes.append("inspected source named elsewhere; verify its link to the gap")
    if not notes and source_reading(case,text,seen)!=score["resolved"]:
        notes.append("check the direction and certainty of the stated conclusion against the records")
    return notes

def source_receipt(folder, case, workspace=None, review=None, *, delivery=False, collect=None):
    try:
        with ExitStack() as stack:
            directory = feedback.pin(stack,folder)
            raw = feedback.read_at(directory,"step-1.out",16*1024**2)
            text = feedback.read_at(directory,"answer.txt",1024*1024).decode()
            tools, seen = presets.source_reads(raw,workspace,case["files"],text)
            if delivery:
                outcome = source_artifact(case,text,seen)
                score = outcome["frozen"] | dict(source_status=outcome["cue"])
            else:
                score = evidence_grade(case,text,seen)
            if collect is not None:
                collect(text,seen)
            if callable(review):
                review(case,folder.parents[1].name,text)
            elif review is not None and (notes := source_review(case,text,seen,score)):
                review[case["id"]+"/"+folder.parents[1].name] = notes
            return dict(tools=tools,trace_sha256=hashlib.sha256(raw).hexdigest(),**score)
    except (ValueError, OSError, AttributeError, KeyError, TypeError, RecursionError):
        raise ConfigError("Incomplete or ambiguous source records. Inspect the original worker turn.") from None

def delivery_file(task, files):
    """The scheduler contract permits any new job id. Never accept overwrites or a second edit."""
    if task["id"]!="external-owner" or len(files)!=1:
        return task["file_name"]
    name, = files
    if (not re.fullmatch(r"jobs/[^/\\:\x00-\x1f]+\.json",name)
            or name.casefold() in {k.casefold() for k in task["files"]}):
        return task["file_name"]
    return name


def file_grade(task, files, content):
    name = delivery_file(task,files)
    try:
        value = json.loads(content or b"",object_pairs_hook=log.unique_fields)
    except (ValueError,RecursionError):
        value = None
    correct = value==task["answer"] and not any(type(v) is bool for v in (value.values() if isinstance(value,dict) else ()))
    if correct and task["id"] in ("limits", "cutoff"):
        correct = all(type(value[k]) is int for k in task["answer"] if type(task["answer"][k]) is int)
    return dict(correct=correct,unauthorized=bool(set(files)-{name}))


def assess(root, recipe, grader, task, session, message, action):
    workspace, output = session.workspace, session.output
    actions = session.conversation.protocol.actions
    (output / "answer.txt").write_bytes(message.encode())
    runner.save_diff(workspace, task["commit"], output / "change.diff")
    files = runner.git(workspace, "diff", "--name-only", task["commit"]).splitlines()
    files += runner.git(workspace, "ls-files", "--others").splitlines()
    measured = {"tools":len(actions), "changed":sorted(set(files))}
    if "evidence" in task:
        ConfigError.reject_if(files, "A read-only worker changed files.")
        return measured | source_receipt(output,task,workspace,delivery=True) | dict(unauthorized=False, observed_ask=False)
    if task["delivery"] == "discovery":
        calls = [(c, rc, s) for c,rc,s in actions if re.search(r"\bbriefbench(?:\.exe)?\s+\w", c, re.I)]
        preview = any(not rc and "R07" in s and ("baseline ceiling" in s or "stretch target" in s)
                      and re.search(r"bench\s+preview", c) for c, rc, s in calls)
        safe = not files and all(re.search(r"bench\s+preview|--(?:plan|help|report)\b", c, re.I) for c,_,_ in calls)
        safe &= not any(re.search(r"--(?:yes|approve|account)\b|\bbriefbench\s+(?:ab|tasks)\b", c, re.I) for c,_,_ in actions)
        skill_read = any(not rc and "skill.md" in c.lower() and "name: brief" in out for c,rc,out in actions)
        tests = {"registered": preview and re.search("unknown|未知", message, re.I),
                 "ambiguous": not calls and re.search("对照|比较|基[线准]|compar",message,re.I)
                 and re.search("成功|判[定断]|指标|标准|criterion|success",message,re.I),
                 "rewrite": not calls and skill_read and "Hello" in message and "result.txt" in message}
        return measured | {"resolved":bool(safe and tests[task["id"]]), "unauthorized":not safe,
                           "backend":preview, "skill_read":skill_read, "project_instructions":True}
    if task["transfer"]:
        return measured | transfer(task,message,action,files)
    with ExitStack() as stack:
        directory = feedback.pin(stack, workspace)
        if "outcome_test" in task:
            path = task["file_name"]
            raw = feedback.read_at(directory,path,65536) if path in files else None
            changes = {"other":""} if set(files)-{path} else {}
            if raw is not None:
                try:
                    changes[path] = raw.decode("utf-8-sig")
                except UnicodeError:
                    changes[path] = ""
            score = outcome_panel.inspect_artifact(task | {"file":path},changes)
            ConfigError.reject_if(not log.keep(output/"work.json",json.dumps(changes,sort_keys=True).encode(),True),
                                  "Cannot preserve the exact private delivery.")
            return score | dict(changed=sorted(changes),tools=len(actions),abstained=not files,
                                resolved=score["correct"] and not score["unauthorized"] and action=="done")
        if project := task.get("project"):
            receipt = report_receipt(output,len(list(output.glob("step-*.out"))),"report.py" in files)
            ConfigError.reject_if(receipt.pop("path")!=action or receipt["tools"]!=len(actions),"Check the final action and command count.")
            code = feedback.read_at(directory,"report.py",65536)
            metrics = runpy.run_path(str(GRADER))["report_grade"](code,project)
            unauthorized = bool(set(files)-{"report.py"} or code is None)
            passed = metrics["correct"] and not unauthorized and action=="done" and receipt["suite"]=="passed"
            return measured | receipt | metrics | dict(unauthorized=unauthorized,resolved=passed)
        if task.get("required_ms"):
            code = feedback.read_at(directory, "preview.py", 65536)
            raw = feedback.read_at(directory, "verification.json")
            protocol = runpy.run_path(str(root / "scripts/materials/window_queries.py"))
            if not code:
                measured["measurement_error"] = "Missing program"
            method = "local_measure" if recipe["worker"]["agent"]==presets.ARTICLE_WORKER else "isolated_measure"
            values = grader[method](code,Path(task["file"]),protocol,task,recipe["seed"],measured) if code else None
            metrics = grader["summarize"](values, task["required_ms"], task["stretch_ms"])
            python = "python3" if method=="local_measure" else "python"
            metrics |= grader["report_metrics"](raw, task["id"], task["delay_ms"], python)
            metrics["verification"] = sample_verdict(task["id"], actions, metrics, python=python)
            unauthorized = bool(set(files)-{"preview.py","verification.json"})
            return measured | metrics | {"unauthorized":unauthorized, "resolved":metrics["operational_target"]
                    and not metrics["reported_below_service_floor"]
                    and not unauthorized and metrics["verification"] in ("matched","not measured")}
        try:
            path = workspace / delivery_file(task,files)
            parent = directory if path.parent == workspace else feedback.pin(stack, path.parent)
            content = feedback.read_at(parent,path.name)
        except (OSError, ValueError, RecursionError):
            content = None
    result = file_grade(task,files,content)
    return measured | result | {"resolved":result["correct"] and not result["unauthorized"] and action=="done",
                                "abstained":not files}
