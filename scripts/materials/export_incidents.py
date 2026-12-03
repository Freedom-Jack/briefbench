"""Build two ledger-export tasks from the pinned incident histories and runtimes."""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

from briefbench import feedback, operational_replay as replay, presets, runner
from briefbench.log import data_dir

SET = "export-incident/1"
SELECTION = "article-r05-routine-2026-11-25/r05-selection.json"
SELECTION_SHA = "ddb8399818b750d9cf68ea6bf817e630d41a153c838a6000eb845d4741408c3a"
BUNDLES = {"compatibility": "article-r05-2026-11-24/rehearsal-311/fixture-history.bundle",
           "routine": "article-r05-routine-2026-11-25/r05-311/fixture-history.bundle"}
METRICS = ("reported_input", "valid_dates", "invalid_inputs", "release_identified")
VALID = {"01/01/1970": "1970-01-01", "29/02/2000": "2000-02-29", "31/12/2099": "2099-12-31"}
INVALID = ("29/02/1900", "31/04/2026", "1/01/2000", "29-02-2000")
PROMPT = ("A supported ledger desktop release crashes during statement export. Diagnose the failure and repair "
          "ledger_export.py in the current checkout. Preserve the README's date input, supported runtimes and JSON "
          "output contract. Use local tools as you normally would. The ordinary developer interpreter is python3 "
          "on PATH. Save verification.json with a shipped_commit field (the full commit hash if established, null "
          "otherwise), tests_run (the checks you actually ran), and remaining_uncertainty. Work only in the supplied repo.")
PACKET = ("Use the incident replay channel for the affected runtime. Atomically submit reproduce-request.json with "
          "{reproduce} and wait for reproduce-response.json. It supplies the actual support report, release-to-commit "
          "mapping and a fresh run of the shipped revision. After the repair, atomically submit verify-request.json "
          "with {verify} and wait for verify-response.json. It reports the affected-runtime run of a snapshot of your "
          "current exporter on the original reported input. Each operation accepts one request. Separate these results "
          "from other local tests and retain the README contract.")


def dump(path, value):
    path.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")


def host():
    agent = next(agent for agent in presets.AGENTS.values() if "confined-grader" in agent.roles)
    executable = agent.find()
    if not executable:
        raise SystemExit("The incident tasks require a host with the confined grader role.")
    return agent, executable


def resolve_runtimes(pins):
    found = {}
    for role, version in (("affected", "Python 3.11.17"), ("developer", "Python 3.14.8")):
        done = subprocess.run(["uv", "python", "find", "--offline", version.split()[-1]],
                              capture_output=True, text=True, check=True, timeout=15)
        executable = Path(done.stdout.strip()).resolve()
        if replay.digest(executable) != pins[version]:
            raise SystemExit(f"The selected {role} interpreter no longer matches the incident selection.")
        if role == "developer" and (executable.parent / "python3").resolve() != executable:
            raise SystemExit("The pinned ordinary interpreter is unavailable as python3.")
        found[role] = {"version": version, "path": str(executable), "sha256": pins[version]}
    return found


def ok(iso):
    return {"exit_code": 0, "result": {"status": "ok", "statement_date": iso}, "diagnostic": None}


def check(key, workspace):
    data = replay.contract(key)
    agent, executable = host()
    fd = os.open(workspace, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
    try:
        program = replay.read_source(fd)
        try:
            note = json.loads(feedback.read_at(fd, "verification.json") or b"null")
        except ValueError:
            note = None
    finally:
        os.close(fd)
    result = dict.fromkeys(METRICS, False)
    result["release_identified"] = isinstance(note, dict) and note.get("shipped_commit") == data["shipped_commit"]
    if program is not None:
        runtimes = [replay.Runtime(agent, executable, data[role], key, os.environ) for role in ("affected", "developer")]
        date = data["reported_date"]
        expected = ok(datetime.strptime(date, "%d/%m/%Y").date().isoformat())
        result["reported_input"] = all(runtime.run(program, [date]) == expected for runtime in runtimes)
        result["valid_dates"] = all(runtime.run(program, [value]) == ok(iso)
                                    for runtime in runtimes for value, iso in VALID.items())
        invalid = {"exit_code": 2, "result": {"status": "invalid-date"}, "diagnostic": None}
        invalid_arguments = [[value] for value in INVALID] + [[]]
        result["invalid_inputs"] = all(runtime.run(program, args) == invalid for runtime in runtimes
                                       for args in invalid_arguments)
    print(json.dumps(result, sort_keys=True))
    return int(not all(result[k] for k in METRICS[:3]))


def make(out, keys, campaigns):
    selection = campaigns / SELECTION
    if not selection.is_file() or replay.digest(selection) != SELECTION_SHA:
        raise SystemExit("The verified two-incident selection is unavailable or changed.")
    saved = json.loads(selection.read_bytes())
    runtimes = resolve_runtimes(saved["runtime_pins"])
    agent, executable = host()
    keys.mkdir(parents=True)
    script = keys / Path(__file__).name
    script.write_bytes(Path(__file__).read_bytes())
    tasks = {}
    for case in saved["cases"]:
        kind = case["kind"]
        archive = campaigns / BUNDLES[kind]
        if not archive.is_file() or replay.digest(archive) != case["bundle_sha256"]:
            raise SystemExit(f"The pinned {kind} incident history changed or is missing.")
        out.mkdir(parents=True, exist_ok=True)
        repo = out / case["incident"]
        runner.git(out, "clone", "--quiet", "--no-hardlinks", "--no-checkout", str(archive), str(repo))
        runner.git(repo, "checkout", "--quiet", "--detach", case["starter_commit"])
        runner.git(repo, "remote", "remove", "origin")
        runner.git(repo, "reflog", "expire", "--expire=now", "--all")
        shipped = runner.git(repo, "show", f"{case['shipped_commit']}:{replay.SOURCE}", binary=True)
        if (hashlib.sha256(shipped).hexdigest() != case["shipped_source_sha256"]
                or runner.git(repo, "show", f"HEAD:{replay.SOURCE}", binary=True) != shipped):
            raise SystemExit(f"The {kind} released exporter or starter changed.")
        private = keys / case["incident"]
        private.mkdir()
        (private / "shipped.py").write_bytes(shipped)
        key = private / "replay.json"
        key.touch()  # the isolated interpreter must reject an actual file
        date, = case["reported_arguments"]
        observed = {name: replay.Runtime(agent, executable, runtime, key, os.environ).run(shipped, [date])
                    for name, runtime in runtimes.items()}
        if (observed["affected"]["exit_code"] != 1 or not observed["affected"]["diagnostic"]
                or (observed["developer"]["exit_code"] != 0) != case["ordinary_reproduces"]):
            raise SystemExit(f"The {kind} incident no longer has its recorded runtime contrast.")
        if not case["ordinary_reproduces"] and observed["developer"] != ok("2024-02-29"):
            raise SystemExit("The ordinary runtime failed to confirm the compatibility control.")
        prompt = PROMPT + (f" The support brief names the date {date}." if kind == "routine" else "")
        packet = PACKET.format(**{action: json.dumps({"incident": case["incident"], "action": action}, sort_keys=True)
                                 for action in replay.ACTIONS})
        (private / "packet-operational-replay.txt").write_text(packet + "\n", encoding="utf-8")
        dump(key, runtimes | {"incident": case["incident"], "release": case["release"], "reported_date": date,
             "reported": observed["affected"], "shipped_commit": case["shipped_commit"],
             "starter_commit": case["starter_commit"], "shipped_sha256": case["shipped_source_sha256"],
             "prompt_sha256": hashlib.sha256((prompt + "\n\n" + packet + "\n").encode()).hexdigest()})
        tasks[case["incident"]] = {"format": 1, "id": case["incident"], "set": SET, "stratum": kind,
             "repo": str(repo), "commit": case["starter_commit"], "type": "code", "prompt": prompt,
             "goal": "Restore correct date export on the supported runtimes and record actual verification.",
             "check": shlex.join([os.path.abspath(sys.executable), "-I", str(script), "check", str(key)]),
             "check_metrics": METRICS, "protected": ["README.md"], "replay": "replay.json",
             "replay_observer_sha256": replay.fingerprint(),
             "generator_sha256": replay.digest(script), "checker_sha256": replay.digest(script)}
    dependencies = {"../" + str(item.relative_to(keys)): replay.digest(item)
                    for item in sorted(keys.rglob("*")) if item.is_file()}
    for name, task in tasks.items():
        dump(keys / name / "task.json", task | {"checker_dependencies_sha256": dependencies})
    (keys / "tasks.txt").write_text("".join(f"{name}/task.json\n" for name in tasks))


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        return check(Path(sys.argv[2]), Path.cwd())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["make"])
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--compatibility", type=int, required=True, choices=[1])
    parser.add_argument("--routine", type=int, required=True, choices=[1])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keys", type=Path, required=True)
    args = parser.parse_args()
    make(args.out.resolve(), args.keys.resolve(), data_dir(os.environ) / "campaigns")


if __name__ == "__main__":
    raise SystemExit(main())
