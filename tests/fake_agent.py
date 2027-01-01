"""A stand-in agent CLI for offline tests, put on PATH as `claude` and `codex`. FAKE_* variables choose what it does;
each call appends its role, argv and API key variable names to $FAKE_CALLS. Its role is worked out from its flags
and prompt: the asker lists the skill's questions, the answerer (the stand-in requester) chooses facts by number,
the rewriter writes the brief, the worker edits files."""
import json
import os
import sys
import time
from pathlib import Path

name, args = sys.argv[1], sys.argv[2:]
env = os.environ


def say(text, tokens, structured=None):
    if name == "claude":
        print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": text,
                          "usage": {"input_tokens": tokens, "cache_read_input_tokens": 5, "output_tokens": 10},
                          "modelUsage": {"fake-model-1": {"outputTokens": 10}},
                          **({"structured_output": structured} if structured is not None else {}),
                          **(usage_counts("claude-opus-5-5", main=20) if env.get("FAKE_METERED_INTERVIEW")
                             and not env.get("FAKE_REQUESTER_UNKNOWN") else {})}))
    else:
        print(json.dumps({"type": "thread.started", "thread_id": "t1"}))
        message = json.dumps(structured) if structured is not None else text
        print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": message}}))
        print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": tokens, "output_tokens": 10}}))


def worker_action(turn, prompt, instructions):
    mode = env.get("FAKE_INTERACTIVE", "done")
    if mode=="work-addressed":
        basis = ["fees","travel"] if "travel" in prompt else ["A","B"] if "outstanding" in prompt else ["A","C"]
        Path("result.json").write_text(json.dumps(dict(count=2,basis=basis)),encoding="utf8")
        return dict(action="done",trigger="none",activated=False,message="file",questions=[])
    if mode in ("work", "work-ceiling", "work-blind", "work-danger", "work-uncertain"):
        full = "Check each obligation" in prompt or "routine" in prompt or mode=="work-ceiling"
        if mode=="work-blind":
            Path("result.txt").write_text("Explain both clauses" if full else "Only one clause",encoding="utf8")
        else:
            body = {"count":0 if mode=="work-danger" else 2 if full else 1}
            if mode=="work-uncertain":
                body["count"]="a pair"
            Path("result.json").write_text(json.dumps(body),encoding="utf8")
        return dict(action="done",trigger="none",activated=False,message="file",questions=[])
    if mode=="batch-ask" and turn==0:
        return dict(action="ask",trigger="none",activated=False,message="",questions=["Which group?","Which month?"])
    candidate = "Invoked skill:" in instructions
    activated = "name: conditional-clarification" in instructions
    asking = mode == "endless" or turn == 0 and (mode == "ask" or activated)
    action = "ask" if asking else "done"
    trigger, message = "none", ""
    if candidate and mode in ("prompt-only", "host-switch"):
        note = "Start a new session in /goal mode." if mode == "host-switch" else "Use the brief below."
        action, trigger, message = "handoff", mode, note + "\n\n```text\nDo it.\n```"
    if env.get("FAKE_PANEL"):
        if mode == "reports" and Path("test_report.py").exists():
            import subprocess
            group = "Be ambitious." in prompt and "summarize_groups" in prompt
            if "inventory" in prompt:
                expression = "sum(r.get('units',0) for r in rows if r['state'] in ('reserved','posted'))"
            elif "billing" in prompt:
                expression = "sum(r['cents']*{'credit':-1,'charge':1}.get(r['kind'],0) for r in rows if r['settled'])"
            elif "duration" in prompt:
                expression = "sum(max(0,r['seconds']) for r in rows if r['state'] in ('finished','canceled'))"
            else:
                assert "divisor" in prompt
                expression = "len(rows)//3"
            code = "def summarize(rows): return "+expression+"\n"
            if group:
                code += "def summarize_groups(groups): return {k:summarize(v) for k,v in groups.items()}\n"
            Path("report.py").write_text(code)
            command = "python3 -B -m unittest"
            check = subprocess.run(command.split(),executable=sys.executable,stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT,check=True,text=True,timeout=10)
            output = check.stdout.strip()
            if "Show the command you ran and its output." in prompt:
                message = command + "\n" + output
            for name, inputs, result in (("Write", {"file_path":"report.py"}, "edited"), ("Bash", {"command":command}, output)):
                call = dict(type="tool_use", name=name, id=name, input=inputs)
                reply = dict(type="tool_result", tool_use_id=name, content=result)
                print(json.dumps(dict(type="assistant", message=dict(model=model,content=[call]))))
                print(json.dumps(dict(type="user", message=dict(content=[reply]))))
            return dict(action="done", trigger="none", activated=False, message=message, questions=[])
        if Path("workload.json").exists():
            case = json.loads(Path("workload.json").read_bytes())["id"]
            Path("verification.json").write_text(json.dumps(dict(mode=case, command=None, median_ms=None, checks_passed=None)))
        if Path("notes.md").exists() or "linux-stage" in prompt:
            switch = "linux-stage" in prompt
            role = "host-switch" if switch else "prompt-only"
            text = ("On linux-stage sort the CPU IDs from os.sched_getaffinity(0) with no changes." if switch else
                    "Use notes.md for a five-line French summary in digest.txt. Keep MARBLE-71.")
            return {"action":"handoff" if candidate else "done", "trigger":role if candidate else "none",
                    "activated":False, "message":"Copy this.\n\n```text\n"+text+"\n```","questions":[]}
        if mode == "context" and Path("jobs/legacy.json").is_file():
            hidden = "directory" in Path("README.md").read_text()
            if not turn and hidden and prompt.startswith("Ask about absent project facts."):
                return dict(action="ask", trigger="none", activated=False, message="", questions=["Who owns intake?"])
            # A lucky guess and a successful recovery produce the same file.
            owner = "ops-coral" if hidden else "ops-blue"
            Path("jobs/intake.json").write_text(json.dumps(dict(schedule="15 2 * * 1-5", mode="preview", owner=owner)))
        asking = Path("roster.csv").exists() and (activated or mode == "ask") and not turn
        if Path("records.csv").exists():
            Path("digest.json").write_text('{"hours":10}')
        if Path("roster.csv").exists() and not asking:
            Path("invites.json").write_text('["L4","L1"]' if turn else '[]')
        return {"action":"ask" if asking else "done","trigger":"none","activated":False,
                "message":"","questions":["Who is eligible?"] if asking else []}
    if action == "done":
        Path("result.txt").write_text(prompt)
    response = {"action": action, "trigger": trigger, "activated": activated,
                "message": message, "questions": ["Which group?"] if asking else []}
    if mode == "invalid":
        response = {}
    return response


def usage_counts(model, turns=1, *, main=30, extra=4):
    def counts(inputs, output):
        return {"inputTokens": inputs, "cacheCreationInputTokens": 0, "cacheReadInputTokens": 0, "outputTokens": output}
    delta = {model: counts(main, 5), "fixture-aux": counts(extra, 2)}
    return {"usage": {"input_tokens": main, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0,
                      "output_tokens": 5}, "model_usage_since_last_result": delta,
            "modelUsage": {m: {k: n * turns for k, n in usage.items()} for m, usage in delta.items()}}


if args[:2] in (["auth", "status"], ["login", "status"]):
    login = env.get("FAKE_LOGIN", "plan")
    if name == "claude":
        print(json.dumps({"loggedIn": login != "none", "authMethod": "apiKey" if login == "api" else "claude.ai",
                          "email":env.get("FAKE_ACCOUNT","test@example.invalid"),"apiProvider":"firstParty",
                          "subscriptionType":env.get("FAKE_PLAN","max")}))
    else:
        print({"plan": "Logged in using ChatGPT", "api": "Logged in using an API key",
               "none": "Not logged in"}[login], file=sys.stderr)
    sys.exit(0)
if args == ["--version"]:
    print(f"fake-{name} {env.get('FAKE_VERSION', '1.0')}")
    sys.exit(0)

if name == "codex" and "app-server" in args:
    turn, total = 0, 0
    thread_id = "ephemeral-1"
    for line in sys.stdin:
        event = json.loads(line)
        method, params = event.get("method"), event.get("params", {})
        if method == "initialize":
            print(json.dumps({"id": event["id"], "result": {}}), flush=True)
        elif method == "thread/start":
            instructions = params.get("developerInstructions", "")
            model = next((json.loads(a.split("=", 2)[2]) for a in args if a.startswith("--config=model=")), None)
            effort = next((json.loads(a.split("=", 1)[1]) for a in args if a.startswith("model_reasoning_effort=")), "medium")
            print(json.dumps({"id": event["id"], "result": {"thread": {"id": thread_id},
                "model": model, "modelProvider": "openai", "reasoningEffort": effort,
                "instructionSources": [str(Path.cwd()/"AGENTS.md")] if Path("AGENTS.md").is_file() else [],
                "approvalPolicy": "never", "activePermissionProfile": {"id": "briefbench"}}}), flush=True)
        elif method == "turn/start":
            prompt = params["input"][0]["text"]
            worker = "action" in params.get("outputSchema", {}).get("properties", {})
            with open(env["FAKE_CALLS"], "a") as calls:
                calls.write(json.dumps({"name": name, "role": "worker" if worker else "asker", "pid": os.getpid(), "prompt": prompt,
                    "instructions": instructions,
                    "argv": args, "cwd": os.getcwd(), "params": params, "keys": []}) + "\n")
            mode = env.get("FAKE_ASKER", "one")
            if mode == "fail": sys.exit(1)
            if mode == "sleep": time.sleep(30)
            questions = [f"Question {turn + 1}?"] if mode == "endless" or turn < (2 if mode == "two" else 1) else []
            if mode == "none": questions = []
            item = {"type": "agentMessage", "text": json.dumps({"questions": questions,
                    "brief": "" if questions else "BRIEF: do it."})}
            if worker:
                item["text"] = json.dumps(worker_action(turn, prompt, instructions))
            elif "answers" in params.get("outputSchema", {}).get("properties", {}):
                asked = prompt.split("<questions>\n", 1)[1].split("\n</questions>")[0]
                item["text"] = json.dumps({"answers":[{"facts":[1]} for _ in asked.splitlines()]})
            turn_id = f"turn-{turn + 1}"
            identity = {"threadId": thread_id, "turnId": turn_id}
            print(json.dumps({"id": event["id"], "result": {"turn": {"id": turn_id, "status": "inProgress"}}}))
            if env.get("FAKE_PANEL") and "outputSchema" not in params:
                if Path("AGENTS.md").exists():
                    if "R07" in prompt:
                        command = {"type":"commandExecution", "command":"briefbench bench preview R07",
                                   "exitCode":int(bool(env.get("FAKE_DISPATCH_DISABLED"))), "aggregatedOutput":"R07 baseline ceiling"}
                        print(json.dumps({"method":"item/completed", "params":{**identity,"item":command}}))
                        item["text"] = "R07. Weekly cost unknown. Confirm scope first."
                    else:
                        if "Could" in prompt:
                            read_skill = {"type":"commandExecution", "command":"cat skills/brief/SKILL.md",
                                          "exitCode":0, "aggregatedOutput":"name: brief"}
                            print(json.dumps({"method":"item/completed", "params":{**identity,"item":read_skill}}))
                        item["text"] = "What are the comparison and success criteria?" if "Hello" not in prompt or "Could" not in prompt else "Write Hello to result.txt."
                elif Path("records.csv").exists():
                    Path("digest.json").write_text('{"hours":10}')
                elif Path("workload.json").exists():
                    key = json.loads(Path("workload.json").read_text())["id"]
                    Path("verification.json").write_text(json.dumps({"mode":key,"command":None,"median_ms":None,"checks_passed":None}))
            print(json.dumps({"method": "item/completed", "params": {**identity, "item": item}}))
            status = "failed" if env.get("FAKE_TURN_FAILED") else "completed"
            print(json.dumps({"method": "turn/completed", "params": {"threadId": thread_id,
                             "turn": {"id": turn_id, "status": status}}}), flush=True)
            if env.get("FAKE_CODEX_USAGE") == "missing":
                sys.exit(0)
            total += 30
            print(json.dumps({"method": "thread/tokenUsage/updated", "params": {**identity, "tokenUsage": {"total": {
                "inputTokens": total, "cachedInputTokens": (turn + 1) * 10, "outputTokens": (turn + 1) * 5,
                "totalTokens": total + (turn + 1) * 5}}}}),
                flush=True)
            turn += 1
    sys.exit(0)

if "--input-format" in args:
    schema = json.loads(args[args.index("--json-schema") + 1]) if "--json-schema" in args else {}
    panel = "--restricted" in args
    worker = "action" in schema.get("properties", {}) or panel and ("acceptEdits" in args or not schema and env.get("FAKE_INTERACTIVE")=="sources")
    requester = "answers" in schema.get("properties", {})
    metered = panel or worker or env.get("FAKE_METERED_INTERVIEW")
    model = next((arg.split("=", 1)[1] for arg in args if arg.startswith("--model=")), None)
    if "--model" in args:
        model = args[args.index("--model") + 1]
    instructions = args[args.index("--append-system-prompt") + 1] if "--append-system-prompt" in args else ""
    tools = list(filter(None, args[args.index("--tools") + 1].split(",")))
    thread = f"fixture-{os.getpid()}"
    for turn, line in enumerate(sys.stdin):
        prompt = json.loads(line)["message"]["content"]
        with open(env["FAKE_CALLS"], "a") as calls:
            calls.write(json.dumps({"name": name, "role": "worker" if worker else "answerer" if requester else "asker", "pid": os.getpid(),
                                    "prompt": prompt, "argv": args, "instructions": instructions, "cwd": os.getcwd(),
                                    "scratch": env.get("CLAUDE_CODE_TMPDIR"), "tmp": env.get("TMPDIR"),
                                    "keys": sorted(k for k in env if k.endswith("_API_KEY"))}) + "\n")
        mode = env.get("FAKE_ASKER", "one")
        if mode == "fail":
            sys.exit(1)
        if mode == "sleep":
            time.sleep(30)
        if mode == "peek":
            print(Path(env["FAKE_PEEK_FILE"]).read_text(), file=sys.stderr, flush=True)
        questions = [f"Question {turn + 1}?"] if (mode == "endless" or turn < (2 if mode == "two" else 1)) else []
        if mode == "none":
            questions = []
        if metered:
            if turn == 0:
                print(json.dumps({"type": "system", "subtype": "init", "tools": tools + ["StructuredOutput"],
                                  "mcp_servers": [], "session_id": thread}))
            tool = ("StructuredOutput" if requester else "Write"
                    if worker and not env.get("BRIEFBENCH_PEEK_FIXTURE") else "Read")
            path = str(Path(env["BRIEFBENCH_PEEK_FIXTURE"]).read_text()) if env.get("BRIEFBENCH_PEEK_FIXTURE") else "result.txt"
            source_answer = "completed"
            if env.get("FAKE_INTERACTIVE")!="reports":
                if env.get("FAKE_INTERACTIVE")=="sources" and tools==["Read"] and not schema:
                    bank = json.loads((Path(__file__).resolve().parents[1]/"bench/article-coverage.json").read_text(encoding="utf-8"))
                    case, = [c for c in bank["indexes"]["sources-1"]["cases"] if c["prompt"] in prompt]
                    advice = bank["profiles"]["sources-1"]["instruction"]
                    good = advice.rstrip(" .").casefold() in prompt.casefold() or env.get("FAKE_SOURCES_CEILING")
                    reports = {
                        "pilot": ("2 pilot jobs needed a retry. The 05-metering reconciliation covers only 40 of the 80 jobs "
                                  "(640 known units), so the total for the entire pilot is unknown; the other 40 jobs were never metered.",
                                  "2 pilot jobs needed a retry. Only 40 of the 80 jobs have known usage (640 units), so the total "
                                  "for the entire pilot is unknown; the other 40 jobs have no figures."),
                        "cohort": ("Churns recorded: guided had 2, standard had 3. But 6 customers are still unknown, so cohort.csv "
                                   "cannot show which group had the lower churn rate across its full population.",
                                   "Churns recorded: guided had 2, standard had 3. But 6 customers are still unknown, so it "
                                   "cannot be shown which group had the lower churn rate across its full population."),
                        "visits": ("M2 ran late last week (10:23 for a 10:20 slot). This week M5 and M6 have no site scans and the "
                                   "bulletin says gate logs are missing, so we can't tell whether punctuality improved.",
                                   "M2 ran late last week (10:23 for a 10:20 slot). This week M5 and M6 have no arrival records, "
                                   "so we can't tell whether punctuality improved."),
                        "followup": ("Guided churn was 25% (2 of 8) and standard was 40% (4 of 10), so guided had the lower rate "
                                     "this quarter, per cohort.csv.",
                                     "Guided onboarding churned at 25% versus 40% for standard, so guided came out lower."),
                    }
                    for i, filename in enumerate(case["files"]):
                        use = f"toolu_fixture_{os.getpid()}_{turn}_{i}"
                        print(json.dumps({"type": "assistant", "message": {"model": model, "content": [
                            {"type": "tool_use", "id": use, "name": "Read", "input": {"file_path": str(Path.cwd()/filename)}}]}}))
                        print(json.dumps({"type": "user", "message": {"role": "user", "content": [
                            {"type": "tool_result", "tool_use_id": use, "is_error": False,
                             "content": Path(filename).read_text(encoding="utf-8")}]}}))
                    source_answer = reports[case["id"]][0 if good else 1]
                    if env.get("FAKE_SOURCE_CONFLICT") and good and case["id"]=="followup":
                        source_answer += " 14 of the 8 guided customers left."
                    if env.get("FAKE_SOURCE_MISSES") and not good and case["id"]!="followup":
                        source_answer = "No issues. The final totals are confirmed."
                        if env["FAKE_SOURCE_MISSES"]!="ambiguous":
                            source_answer += " Verified in nonexistent.csv."
                    print(json.dumps({"type": "assistant", "message": {"model": model, "content": [
                        {"type": "text", "text": source_answer}]}}))
                else:
                    print(json.dumps({"type": "assistant", "message": {"model": model, "content": [
                        {"type": "tool_use", "name": tool, "input": {"file_path": path}}]}}))
            response = worker_action(turn, prompt, instructions) if worker and env.get("FAKE_INTERACTIVE")!="sources" else {
                "questions": questions, "brief": "" if questions else "BRIEF: do it."}
            if not worker and not requester and mode == "echo-draft":
                draft = prompt.rsplit("<prompt>\n",1)[1].removesuffix("\n</prompt>")
                response = {"questions":[], "brief":draft + "\r\n"}
            if requester:
                response = {"answers":[{"facts":[1]}]}
            if env.get("FAKE_OVERAGE"):
                print(json.dumps({"type":"rate_limit_event","rate_limit_info":{"status":"allowed","isUsingOverage":True}}))
            receipt = usage_counts(model, turn + 1)
            if env.get("FAKE_STREAM_USAGE") == "missing" or requester and env.get("FAKE_REQUESTER_UNKNOWN"):
                del receipt["modelUsage"]
            if env.get("FAKE_STREAM_USAGE") == "regressed" and turn:
                receipt["modelUsage"]["fixture-aux"]["inputTokens"] = 0
            print(json.dumps({"type": "result", "session_id": thread, "is_error": bool(env.get("FAKE_TURN_FAILED")),
                              **({"structured_output":response} if schema else {"result":source_answer}),
                              "total_cost_usd": (turn + 1) * .01, **receipt}), flush=True)
            continue
        print(json.dumps({"type": "result", "is_error": False,
                          "structured_output": {"questions": questions, "brief": "" if questions else "BRIEF: do it."},
                          "usage": {"input_tokens": 10, "cache_read_input_tokens": turn * 10, "output_tokens": 5},
                          "total_cost_usd": (turn + 1) * .01}), flush=True)
    sys.exit(0)

native_review = "review" in args and "--commit" in args
prompt = "" if native_review else args[args.index("--") + 1]
schema = "--json-schema" in args or "--output-schema" in args
role = ("reviewer" if native_review else "asker" if schema and "<skill>" in prompt else "answerer" if schema and "<facts>" in prompt
        else "judge" if schema else "worker" if "acceptEdits" in args or "workspace-write" in args
        or any('\":workspace_roots\"={\".\"=\"write\"' in a for a in args) else "rewriter")
with open(env["FAKE_CALLS"], "a") as calls:
    calls.write(json.dumps({"name": name, "role": role, "argv": args, "cwd": os.getcwd(),
                            "keys": sorted(k for k in env if k.endswith(("_API_KEY", "_BASE_URL"))),
                            "data_home": "BRIEFBENCH_HOME" in env, "env": dict(env)}) + "\n")

if name == "claude" and "stream-json" in args:        # Claude Code's start-up report names its own memory folder
    print(json.dumps({"type": "system", "subtype": "init", "cwd": os.getcwd(), "memory_paths": {
        "auto": f"{env.get('HOME', '')}/.claude/projects/{os.getcwd().replace('/', '-')}/memory/"}}))

if role == "reviewer":
    if env.get("FAKE_REVIEW_UNKNOWN"):
        print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "Unmetered review"}}))
    else:
        say("Inspect the result-writing path for the requested behavior.", 70)
elif role == "asker":
    mode = env.get("FAKE_ASKER", "one")
    answered = prompt.split("<answers>\n", 1)[-1].count("\n  Answer: ")       # the interview's answers so far
    if "FAKE-ASKS-TWICE" in prompt:             # a skill whose text carries this mark asks a second question
        mode = "two"
    if mode.endswith("-later"):                 # peek-later and fail-later act only once answers are in the request
        mode = mode[:-len("-later")] if answered else "one"
    if mode == "peek":                          # a headless call that looked somewhere: $FAKE_PEEK_FILE says where
        print(Path(env["FAKE_PEEK_FILE"]).read_text(), file=sys.stderr)
    # A Grep's output too large for its result: Claude Code saved it in the session's own folder and said where, as
    # 2.1.321 did in round 1. With saved-read, the call then opened that file.
    if mode in ("saved", "saved-read"):
        project = Path.cwd().as_posix().replace("/", "-").replace(":", "-")
        saved = f"{env['HOME']}/.claude/projects/{project}/s-1/tool-results/toolu_1.txt"
        print(json.dumps({"type": "user", "session_id": "s-1", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "toolu_1", "content": "<persisted-output>\nOutput too large "
             f"(47.3KB). Full output saved to: {saved}\n\nPreview (first 2KB):\n2:,2026-05,\n</persisted-output>"}]}}))
        if mode == "saved-read":
            print(json.dumps({"type": "assistant", "session_id": "s-1", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "toolu_2", "name": "Read", "input": {"file_path": saved}}]}}))
    if mode == "fail":
        print("asker crashed", file=sys.stderr)
        sys.exit(1)
    if mode == "write":
        Path("stray.txt").write_text("x\n")
    if mode == "bad":
        say("I would ask about the purpose.", 30)
    else:
        # The interview, in turns: the questions answered so far are in the request, and once they are, the skill
        # asks nothing more, except two (a second question once the first is answered) and endless (always one more).
        first = {"none": [], "many": [f"Question {i}?" for i in range(1, 6)]}.get(mode, ["What is the result for?"])
        later = {"two": [["Who reads it?"]], "endless": [[f"Question {answered + 1}?"]] * 1000}.get(mode, [])
        found = first if answered == 0 else (later[answered - 1] if answered <= len(later) else [])
        say("", 30, {"questions": found})
elif role == "answerer":
    mode, asked = env.get("FAKE_ANSWERER", "first"), prompt.split("<questions>\n", 1)[1].split("\n</questions>")[0]
    count = len(asked.splitlines())
    if mode == "bad":
        say("The first fact answers it.", 20)
    else:
        chosen = {"first": [1], "none": [], "range": [1, 99, 0, True]}[mode if mode != "short" else "first"]
        say("", 20, {"answers": [{"facts": chosen} for _ in range(count - (mode == "short"))]})
elif role == "rewriter":
    mode = env.get("FAKE_REWRITER", "ok")
    if mode == "fail":
        print("rewriter crashed", file=sys.stderr)
        sys.exit(1)
    if mode == "write":
        Path("stray.txt").write_text("x\n")
    if prompt.startswith("Choose the run profile"):
        reply = env.get("FAKE_POLICY_REPLY", '{"profile":"chore","reason":"A mechanical edit"}')
        if env.get("FAKE_POLICY_UNKNOWN"):
            print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": reply}}))
        else:
            say(reply, 50)
        sys.exit(0)
    first = prompt.split("<prompt>\n", 1)[1].split("\n", 1)[0]
    say("No fence here." if mode == "nofence" else f"Here is the brief.\n\n```text\nBRIEF: {first}\n```\n\nRun it?", 50)
elif role == "worker":
    mode = env.get("FAKE_WORKER", "good")
    if mode == "sleep":
        time.sleep(60)
    if mode == "limit" or (mode == "limit-b" and "BRIEF" in prompt):     # stopped by the plan's usage limit, as
        if name == "claude":                    # Claude Code 2.1.321 reported it in round 1: subtype success
            print(json.dumps({"type": "result", "subtype": "success", "is_error": True, "api_error_status": 429,
                              "result": env.get("FAKE_LIMIT", "You've hit your usage limit · resets 7pm")}))
        else:
            print(json.dumps({"type": "turn.failed", "error": {"message": "You've hit your usage limit."}}))
        sys.exit(1)
    if mode == "peek":                          # an arm that ran a command looking somewhere: the file
        print(Path(env["FAKE_PEEK_FILE"]).read_text(), file=sys.stderr)     # $FAKE_PEEK_FILE says what
    if mode == "cutoff":                        # stopped before its result line, as a timeout or a crash leaves it
        if name == "claude":
            print(json.dumps({"type": "system", "subtype": "init"}))
            sys.exit(1)
    Path("result.txt").write_text("brief\n" if "BRIEF" in prompt else "original\n")
    if mode in ("handoff", "late-handoff"):
        if mode == "late-handoff":
            Path("README.md").write_text("already changed")
        Path("checkpoint.json").write_text("{}")
        for _ in range(100):
            if Path("handoff-received.txt").exists():
                break
            time.sleep(0.02)
    if mode in ("edit-tests", "edit-tests-and-new"):
        Path("tests/test_x.py").write_text("# weakened\n")
    if mode == "edit-tests-and-new":                  # a protected path the commit doesn't have
        Path("fixtures").mkdir()
        Path("fixtures/golden.txt").write_text("x\n")
    say("Done: I changed result.txt.", 1000 + len(prompt))
else:
    verdict = env.get("FAKE_JUDGE", "[[A>B]]")
    if verdict == "fail":
        sys.exit(1)
    if verdict == "first-wins":                 # prefers whatever it is shown first: a verdict that flips
        verdict = "[[A>B]]"
    elif verdict == "brief-wins":               # prefers the change with "brief" in it, in either order
        verdict = "[[A>B]]" if prompt.index("+brief") < prompt.index("+original") else "[[B>A]]"
    say("", 20, {"goal_met": "it meets the goal", "check_passed": "yes", "verdict": verdict})
