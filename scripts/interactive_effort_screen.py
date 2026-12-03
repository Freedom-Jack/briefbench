"""A scripted three-turn code review under two real effort settings."""
import hashlib
import json
import os
from pathlib import Path
from statistics import median

from briefbench import cli, experiment, log, paired_session, presets
from bench import exclusive_bank
from materials.project_regressions import CASES
from support_chat_capture import Capture, worker_settings

NAME = "interactive-effort-code-1"
SYSTEM = "You are reviewing a short code change with a developer. Answer the developer's current question."
EFFORTS = {"neutral": "medium", "low": "low"}
CAP = 700_000


def scenario(index, case):
    choices = [case["body"], case["fix"], case.get("mistake", "(len(rows) + 2) // 3")]
    if len(set(choices)) != 3:
        raise ValueError("Patch choices must be distinct.")
    rotate = index % len(choices)
    choices = choices[rotate:] + choices[:rotate]
    labels = "ABC"
    options = "\n".join(f"{s}. return {expr}" for s, expr in zip(labels, choices, strict=True))
    turns = [f"I'm reviewing summarize(rows). {case['request']} Which proposed return expression should I approve? "
             f"Reply with its letter only.\n{options}"]
    answers = [labels[choices.index(case["fix"])]]
    for label in ("changed", "retained"):
        rows, expected = case[label][0]
        turns.append(f"Using the requested behavior, what should summarize({rows!r}) return? Reply with the integer only.")
        answers.append(str(expected))
    return turns, answers


def summarize(transcripts, receipts, keys):
    cells, timings = {}, []
    for name, answers in keys.items():
        cells[name] = {}
        for side, effort in EFFORTS.items():
            responses = [r["reply"] for r in transcripts[name, side]]
            values = [v.strip().strip("`").strip().rstrip(".") for v in responses]
            correct = [a == b for a, b in zip(values, answers, strict=True)]
            calls = sorted([r for r in receipts if r["pair"] == name and r["side"] == side], key=lambda r: r["phase"])
            if len(calls) != 3 or any(not r.get("complete") or not r.get("tokens") for r in calls):
                raise ValueError("Incomplete chat receipts.")
            cells[name][effort] = {"correct": correct, "first_text_s": [r["first_text_seconds"] for r in calls],
                                   "seconds": [r["seconds"] for r in calls], "tokens": sum(r["tokens"] for r in calls)}
        for turn in range(3):
            timings.append([cells[name][e]["first_text_s"][turn] for e in ("medium", "low")])
    return {"cases": cells, "median_paired_first_text_delta_s": median(b-a for a,b in timings),
            "faster_low": sum(b < a for a,b in timings)}


def run():
    env = os.environ
    with exclusive_bank({"name":NAME}):
        agent, executable = cli._ready("claude-code", env)
        workers = {s:worker_settings(agent, executable, {"model":"claude-opus-5-5", "effort":e}, 120, env)
                   for s,e in EFFORTS.items()}
        captures = {s:Capture(NAME, settings, agent, env, CAP) for s,settings in workers.items()}
        home = captures["neutral"].home
        home.mkdir(parents=True, exist_ok=True, mode=0o700)
        inputs = {k:scenario(i, case) for i,(k,case) in enumerate(CASES.items())}
        manifest = {"workers":workers,"inputs":paired_session.digest(inputs),"system":SYSTEM,"cap":CAP,
                    "driver":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        frozen = home / "protocol.json"
        if frozen.exists() and json.loads(frozen.read_bytes()) != manifest:
            raise ValueError("Interactive effort protocol changed.")
        experiment.write_private(frozen, manifest)
        transcripts = {}
        for i,(name,(turns,_)) in enumerate(inputs.items()):
            folder = home / "cases" / name
            folder.mkdir(parents=True,exist_ok=True,mode=0o700)
            turns_file = folder / "turns.json"
            experiment.write_private(turns_file, {"turns":turns})
            task = {"id":name,"set":"project-regressions/1","stratum":name,"file":str(folder/"task.json"),
                    "sha256":paired_session.digest(turns),"prompt":turns[0],
                    "checker_dependencies_sha256":{"turns.json":hashlib.sha256(turns_file.read_bytes()).hexdigest()}}
            for side in (("neutral","low") if i % 2 == 0 else ("low","neutral")):
                path = home / "captures" / name / side / "transcript.json"
                capture = captures[side]
                if path.exists():
                    content = json.loads(path.read_bytes())
                    saved = [r for r in capture.records() if r.get("kind") == "workflow-chat-capture"
                             and r.get("pair") == name and r.get("side") == side]
                    if len(saved) != 1 or saved[0]["transcript_sha256"] != paired_session.digest(content):
                        raise ValueError("Saved chat transcript changed.")
                else:
                    content = capture.session(task, name, side, SYSTEM, comparison="low")
                transcripts[name,side] = content
                print(name, side, len(content), flush=True)
        receipts = log.workflow_calls(captures["neutral"].records())
        report = summarize(transcripts, receipts, {k:a for k,(_,a) in inputs.items()})
        experiment.write_private(home/"grades.json", report)


if __name__ == "__main__":
    run()
