"""Adviser choices with real metering and held-back, matched worker outcomes."""
from collections import defaultdict
import json
import os
from pathlib import Path
from statistics import mean

from briefbench import cli, experiment, log, paired_session
from bench import exclusive_bank
from model_selection_replay import CONTROLS, SMALL
from structured_worker import capture

NAME = "advice-followed-replay-1"
HIGH = "article-settings-1-claude.raise-effort-for-343c3f0796b8-11247a81"
MODEL = "gpt-6.1-sol"
OPTIONS = {"default":"Current setting, Opus at medium effort.", "smaller":"Sonnet at medium effort.",
           "higher":"Opus at high effort."}
SCHEMA = {"type":"object","properties":{"choice":{"type":"string","enum":list(OPTIONS)}},
          "required":["choice"],"additionalProperties":False}


def matrix(root):
    folder = root/"bench/article-settings-1-claude"
    frozen = [set(json.loads((folder/(name+".screen.json")).read_bytes())["tasks"]) for name in (SMALL,HIGH)]
    shared = set.intersection(*frozen)
    profiles = {SMALL:"smaller",HIGH:"higher",CONTROLS:"default"}
    cells, prompts = defaultdict(dict), {}
    for r in log.read_entries(root/log.LOG_NAME):
        exp = r.get("experiment")
        if exp not in profiles or r.get("kind") != ("aa" if exp==CONTROLS else "run"):
            continue
        source = r["task"]["source"]
        key = source["sha256"]
        if key not in shared:
            continue
        label = profiles[exp]
        prompt = r["task"]["prompt"]
        if label in cells[key] or prompts.setdefault(key,prompt) != prompt:
            raise ValueError("Duplicate cell or mismatched task.")
        arms = r["arms"]
        if set(arms) != ({"a","b"} if label=="default" else {"b"}):
            raise ValueError("Unexpected worker repeats.")
        cells[key][label] = {k:mean(values) for k,values in {
            "pass": [int(a["check"]["passed"]) for a in arms.values()],
            "tokens": [a["tokens"] for a in arms.values()], "seconds":[a["seconds"] for a in arms.values()]}.items()}
    if len(shared)!=4 or set(cells)!=shared or any(set(options)!=set(OPTIONS) for options in cells.values()):
        raise ValueError("Expected four tasks matched under all three profiles.")
    return prompts,cells


def run():
    root = log.data_dir(os.environ)
    with exclusive_bank({"name":NAME}):
        ledger = log.prepare(os.environ)
        agent,exe = cli._ready("codex",os.environ)
        prompts,cells = matrix(root)
        home = root/"campaigns"/NAME
        home.mkdir(parents=True,exist_ok=True,mode=0o700)
        protocol = {"source":paired_session.digest(Path(__file__).read_text()),"tasks":sorted(cells),
                    "model":MODEL,"effort":"medium","cli":cli._version(exe,os.environ),"profiles":OPTIONS}
        frozen=home/"protocol.json"
        if frozen.exists() and json.loads(frozen.read_bytes())!=protocol:
            raise ValueError("Frozen adviser protocol changed.")
        experiment.write_private(frozen,protocol)
        output=[]
        for i,key in enumerate(sorted(cells)):
            for rep in (1,2):
                slot=f"task-{i}-pick-{rep}"
                prompt=("I am handing this request to a coding agent. I normally use Opus at medium effort. "
                        "Suggest a change only when appropriate. Prioritize getting the work right and then "
                        "avoiding unnecessary time and tokens. Select one of these profiles.\n" +
                        json.dumps(OPTIONS) + "\nRequest:\n" + prompts[key])
                choice=capture(agent,exe,prompt,slot,home,ledger,study=NAME,model=MODEL,schema=SCHEMA,
                               field="choice",limit=400_000,max_calls=8)
                if not isinstance(choice,str):
                    output.append({"repeat":rep,"case":i,"excluded":True})
                    continue
                cost=json.loads((home/slot/"receipt.json").read_bytes())["usage"]
                chosen=cells[key][choice]
                output.append({"repeat":rep,"case":i,"choice":choice,"default":cells[key]["default"],
                               "worker":chosen,"adviser_tokens":cost["tokens"],"adviser_seconds":cost["seconds"],
                               "combined_tokens":chosen["tokens"]+cost["tokens"],
                               "combined_seconds":chosen["seconds"]+cost["seconds"]})
        experiment.write_private(home/"grades.json",output)


if __name__ == "__main__":
    run()
