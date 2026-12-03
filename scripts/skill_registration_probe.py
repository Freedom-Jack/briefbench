"""Offline native skill-registration check on the shared, authored report projects."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory

from briefbench import presets, runner


SKILL = "report-publishing"
STATES = {"fault": "low", "repair-filename": "low", "raise-effort": "high"}
NETWORK_DENIED = ["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"]
BLOCK = {"type": "command", "timeout": 5, "onFailure": "block",
         "command": """/usr/bin/printf %s '{"decision":"block","reason":"Offline registration probe"}'"""}


def probe(task, state, root, agent, executable, env):
    out = root / task["stratum"] / state
    out.mkdir(parents=True)
    [work] = runner.add_clones(Path(task["repo"]), task["commit"], out / "clones", sides=("a",)).values()
    guide = runner.git(work, "show", "HEAD:docs/publishing.md", binary=True)
    folder = work / ".claude" / "skills" / SKILL
    folder.mkdir(parents=True)
    path = folder / "publishing.md"
    payload = (f"---\nname: {SKILL}\ndescription: Check a report against the project's publishing contract.\n---\n\n"
               .encode() + guide)
    path.write_bytes(payload)
    if state == "repair-filename":
        path.rename(folder / "SKILL.md")
    denied = [str(root / "profile"), str(out / "out"), str(out / "err")]
    argv = agent.argv(executable, "task-worker", model="claude-opus-5-5", effort=STATES[state],
                      prompt="Verify the publishing contract on this project.", deny=json.dumps(denied),
                      deny_rules=json.dumps([f"Read(/{p}/**)" for p in denied]))
    argv.remove("--disable-slash-commands")
    argv[argv.index("--tools") + 1] += ",Skill"
    i = argv.index("--settings") + 1
    settings = json.loads(argv[i])
    settings["hooks"] = {"UserPromptSubmit": [{"hooks": [BLOCK]}]}
    argv[i] = json.dumps(settings)
    [done] = runner.wait([runner.start(NETWORK_DENIED + argv, work, env, out / "out", out / "err")], 18)
    assert done.code is not None
    events = [json.loads(line) for line in (out / "out").read_text().splitlines() if line.startswith("{")]
    assert not any(event["type"] == "assistant" for event in events)
    [init] = [event for event in events if event["type"] == "system" and event["subtype"] == "init"]
    [result] = [event for event in events if event["type"] == "result"]
    assert init["session_id"] == result["session_id"] and "Skill" in init["tools"]
    assert result["total_cost_usd"] == 0 and result["usage"]["input_tokens"] == 0
    assert all(n == 0 for key, n in result["usage"].items() if key.endswith("_tokens"))
    return {"task": task["stratum"], "starter": task["commit"], "state": state, "effort": STATES[state],
            "guide_sha256": hashlib.sha256(payload).hexdigest(), "registered": SKILL in init["skills"]}


def main():
    bench = runpy.run_path(str(Path(__file__).with_name("bench.py")))
    tasks = bench["bench_tasks"](bench["read"](bench["ROOT"] / "bench/article-contracts-1-codex.json"))
    if len(tasks) != 4:
        raise SystemExit("Make the four shared report projects with bench/article-contracts-1-codex.json first.")
    agent = presets.AGENTS["claude-code"]
    executable = agent.find()
    if not executable:
        raise SystemExit("This local registration probe needs Claude Code on macOS.")
    with TemporaryDirectory(prefix="briefbench-skill-registration-") as temp:
        root = Path(temp).resolve()
        profile = root / "profile"
        profile.mkdir()
        env = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL", "TMPDIR")}
        env.update(HOME=str(profile), CLAUDE_CONFIG_DIR=str(profile / ".claude"), DISABLE_TELEMETRY="1",
                   DISABLE_ERROR_REPORTING="1")
        version = subprocess.check_output(NETWORK_DENIED + [executable, "--version"], env=env, text=True).strip()
        receipts = []
        for task in tasks:
            rows = [probe(task, state, root, agent, executable, env) for state in STATES]
            assert len({r["guide_sha256"] for r in rows}) == 1
            assert [r["registered"] for r in rows] == [False, True, False]
            receipts.extend(rows)
        print(json.dumps({"host": version, "receipts": receipts, "processed_tokens": 0}, indent=2))


if __name__ == "__main__":
    main()
