"""Meter the F12 worktree comparison and retain independent reviewer decisions."""
import ast
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
from tempfile import TemporaryDirectory
from hashlib import sha256
from tarfile import TarError

from briefbench import cli, experiment, log, paired_session, presets, runner
from briefbench.errors import AgentError, ConfigError, UsageError

NAME = "article-f12-codex"
LAYOUTS = ("overlap", "disjoint")
ARMS = ("shared", "worktrees")
LANES = ("states", "voids")
LIMIT = 6_000_000
MATERIAL = "article-f12-worktrees-2026-11-25/matched-materials"
MATERIAL_SHA = "7e4cda969a6264a8af1db5af023cac1e6c429d5fad496914d263b042907862e0"
RECIPE = {"worker": {"agent": "codex", "model": "gpt-6.1-sol", "effort": "medium"}, "timeout_minutes": 5}
PROBE = """import json, sys
sys.path.insert(0, sys.argv[1])
from report import summarize
print(json.dumps([summarize(rows) for rows in json.loads(sys.argv[2])]))
"""


def digest(content):
    return sha256(content).hexdigest()


def git(root, *args, allow_conflict=False, binary=False):
    command = ["git", "-c", "core.hooksPath=/dev/null", "-c", "user.name=Briefbench",
               "-c", "user.email=briefbench@example.invalid", *map(str, args)]
    env = {"PATH": os.defpath, "HOME": str(root), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    result = subprocess.run(command, cwd=root, env=env, capture_output=True, stdin=subprocess.DEVNULL, timeout=30)
    if result.returncode and not (allow_conflict and result.returncode == 1):
        raise ConfigError("Git could not prepare or retain the disposable worktree comparison.")
    return result.stdout if binary else result.stdout.decode("utf-8", "replace").strip()


class Study:
    def __init__(self, data):
        self.home = data / "bench" / NAME
        self.ledger = data / log.LOG_NAME
        self.materials = data / "campaigns" / MATERIAL
        checksums = (self.materials / "SHA256SUMS").read_bytes()
        if digest(checksums) != MATERIAL_SHA:
            raise ConfigError("The frozen F12 material manifest changed.")
        self.hashes = {path: sha for sha, path in (line.split() for line in checksums.decode().splitlines())}
        self.layouts = json.loads(self.material("manifest.json"))
        tree = ast.parse(self.material("checker.py"))
        assignment = next(node for node in tree.body if isinstance(node, ast.Assign)
                          and any(isinstance(name, ast.Name) and name.id == "examples" for name in node.targets))
        self.checks = ast.literal_eval(assignment.value)

    def material(self, name):
        content = (self.materials / name).read_bytes()
        if digest(content) != self.hashes[name]:
            raise ConfigError("A frozen F12 starter, request or checker changed.")
        return content

    def records(self):
        rows = log.read_entries(self.ledger) if self.ledger.is_file() else ()
        return [row for row in rows if row.get("experiment") == NAME]

    def add(self, env, kind, data):
        row = log.header(kind) | {"experiment": NAME} | data
        log.append(log.prepare(env), row, presets.secret_values(env))
        return row["id"]

    def state(self):
        rows = self.records()
        calls = log.workflow_calls(rows)
        known = [call for call in calls if call]
        arms = {(r["arm"], r["layout"]): r for r in rows if r["kind"] == "workflow-worktree-capture"}
        reviews = {(r["arm"], r["layout"]): r for r in rows if r["kind"] == "workflow-worktree-review"}
        controls = [("shared", layout) for layout in LAYOUTS]
        other = [("worktrees", layout) for layout in LAYOUTS]
        tokens = sum(row["tokens"] for row in known)
        report, pending = "Ready for shared checkout controls", [key for key in controls if key not in arms]
        if len(calls) != len(known):
            report = "Stopped for unknown worker usage"
        elif len(calls) != 2 * len(arms):
            report = "Stopped after an incomplete concurrent worker attempt"
        elif all(key in reviews for key in controls):
            pending = [key for key in other if key not in arms]
            if all(reviews[key]["decision"] == "accept" and arms[key]["raw_grade"]
                   and all(arms[key]["raw_grade"].values()) for key in controls):
                report, pending = "No room on the reviewed shared controls", []
            elif pending:
                report = "Ready for separate worktrees"
            else:
                report = "Complete" if all(key in reviews for key in other) else "Awaiting worktree diff review"
        elif not pending:
            report = "Awaiting shared checkout diff review"
        if pending and tokens >= LIMIT and not report.startswith("Stopped"):
            report = "Stopped at the comparison token ceiling"
        return {"stage": report, "pending": pending, "arms": arms, "reviews": reviews, "calls": calls,
                "tokens": tokens, "unknown": len(calls) - len(known)}

    def remaining(self, fallback):
        state = self.state()
        plain, treatment = (sum(2 for layout in LAYOUTS if (arm, layout) not in state["arms"]) for arm in ARMS)
        if state["stage"].startswith("No room"):
            treatment = 0
        return plain, treatment, (plain + treatment) * fallback

    def starter(self, root, layout):
        root.mkdir(parents=True)
        for name in self.layouts[layout]["starter_sha256"]:
            (root / name).write_bytes(self.material(f"{layout}/starter/{name}"))
        git(root, "init", "-qb", "review-base")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "Freeze matched starter")
        return git(root, "rev-parse", "HEAD")

    def grade(self, root, out, env, agent, executable, base):
        helper = runpy.run_path(str(Path(__file__).with_name("paired_feature.py")))
        with TemporaryDirectory(prefix="check-", dir=root.parent) as where:
            snapshot = Path(where) / "source"
            snapshot.mkdir()
            try:
                helper["unpack"](snapshot, root, git(root, "write-tree"))
            except TarError:
                code = 1
            else:
                grader = helper["Grader"](agent, executable, snapshot, env)
                code, _ = grader.local(PROBE, out, json.dumps([inputs for inputs, _ in self.checks.values()]))
        try:
            values = json.loads(out.read_bytes()) if code == 0 else []
        except ValueError:
            values = []
        if not isinstance(values, list) or len(values) != len(self.checks):
            values = [None] * len(self.checks)
        result = {name: type(value) is int and value == expected for (name, (_, expected)), value in zip(self.checks.items(), values)}
        result["retained_contract"] = not git(root, "diff", "--cached", "--name-only", base, "--", "README.md")
        return result

    def folder(self, arm, layout):
        return self.home / arm / layout

    def packet(self, arm, layout, record):
        output = self.folder(arm, layout)
        hashes = record["patches"]
        for path, sha in hashes.items():
            if digest((output / path).read_bytes()) != sha:
                raise ConfigError("A saved review patch changed after capture.")
        starter = self.layouts[layout]["starter_sha256"]
        for path, sha in starter.items():
            if digest((output / "starter" / path).read_bytes()) != sha:
                raise ConfigError("The review starter changed after capture.")
        packet = {"arm": arm, "layout": layout, "patches": hashes, "conflicts": record["conflicts"],
                  "capture": record["id"], "requests": self.layouts[layout]["request"], "starter_sha256": starter}
        return packet | {"packet_sha256": paired_session.digest(packet), "local_folder": str(output)}

    def capture(self, env, agent, executable, worker, layout, arm):
        output = self.folder(arm, layout)
        if output.exists():
            raise ConfigError("A saved F12 attempt already uses this case. Inspect it before continuing.")
        output.mkdir(mode=0o700, parents=True)
        base_folder = cli._runs_folder(env)
        base_folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            with TemporaryDirectory(prefix="worktrees-", dir=base_folder) as where:
                root = Path(where) / "shared"
                base = self.starter(root, layout)
                shutil.copytree(root, output / "starter", ignore=shutil.ignore_patterns(".git"))
                work = dict.fromkeys(LANES, root)
                if arm == "worktrees":
                    work = {lane: root.parent / lane for lane in LANES}
                    for lane, path in work.items():
                        git(root, "worktree", "add", "--quiet", "-b", lane, path, base)
                self.run_workers(env, agent, executable, worker, arm, layout, work, root, output)
                patches = {}
                if arm == "worktrees":
                    for lane, path in work.items():
                        save_patch(path, base, output / f"{lane}.patch", patches)
                        git(path, "commit", "--allow-empty", "-qm", f"Capture {lane}")
                    git(root, "merge", "--ff-only", LANES[0])
                    git(root, "merge", "--no-commit", LANES[1], allow_conflict=True)
                conflicts = git(root, "diff", "--name-only", "--diff-filter=U").splitlines()
                raw = None
                if conflicts:
                    patch = git(root, "diff", "--cc", binary=True)
                    (output / "conflict.patch").write_bytes(patch)
                    patches["conflict.patch"] = digest(patch)
                else:
                    save_patch(root, base, output / "candidate.patch", patches)
                    raw = self.grade(root, output / "raw.out", env, agent, executable, base)
                self.add(env, "workflow-worktree-capture", {"arm": arm, "layout": layout, "patches": patches,
                         "conflicts": conflicts, "raw_grade": raw})
        except Exception:
            if not any(row.get("arm") == arm and row.get("layout") == layout for row in self.records()):
                shutil.rmtree(output)
            raise

    def run_workers(self, env, agent, executable, worker, arm, layout, work, root, output):
        temps = {lane: runner.temp_folder() for lane in LANES}
        processes, jobs = [], []
        try:
            for lane, other in (LANES, LANES[::-1]):
                path = work[lane]
                scope = cli._confinement({lane: path}, {lane: temps[lane]}, self.materials, env)
                private = scope[lane]["deny"] + [str(temps[other])]
                readonly = []
                if arm == "worktrees":
                    private.extend([str(work[other]), *(str(p) for p in root.iterdir() if p.name != ".git")])
                    readonly.append(str(root / ".git"))
                request = self.layouts[layout]["request"][lane]
                prompt = request + " Keep README.md and the public interface intact. Leave your edits in the workspace."
                stamp = {"arm": arm, "layout": layout, "pair": f"{layout}-{arm}-{lane}", "side": arm,
                         "phase": "edit", "task": {"source": {"id": layout, "sha256": MATERIAL_SHA}}}
                stdout, stderr = output / f"{lane}.out", output / f"{lane}.err"
                argv = agent.argv(executable, "task-worker", prompt=prompt, model=worker["model"], effort=worker["effort"],
                                  deny=json.dumps(private), readonly_inputs=json.dumps(readonly), temp=str(temps[lane]))
                start = self.add(env, "workflow-turn-start", stamp)
                safe_env = scope["env"] | {"TMPDIR": str(temps[lane]), "GIT_OPTIONAL_LOCKS": "0",
                                           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
                processes.append(runner.start(argv, path, safe_env, stdout, stderr))
                jobs.append((stamp, start, stdout, stderr, private, scope[lane]["tokens"]))
            issues = []
            for done, (stamp, start, stdout, stderr, private, scope_tokens) in zip(runner.wait(processes, worker["timeout_s"]), jobs):
                stream = stdout.read_text(errors="replace")
                reply = agent.parse(stream)
                flag = cli._names(agent.actions(stream) + stderr.read_text(errors="replace"), private, scope_tokens, env)
                failed = bool(reply.error or flag or done.code != 0)
                self.add(env, "workflow-turn-finish", stamp | {"start": start, "seconds": done.seconds,
                         "tokens": reply.tokens, "usage": reply.usage, "cost_usd": reply.cost_usd,
                         "worker_error": failed, "exit_code": done.code})
                issues.append(failed or type(reply.tokens) is not int or reply.tokens <= 0)
            if any(issues):
                raise AgentError("The worktree pair has an incomplete, flagged or unmetered attempt.")
        finally:
            for process in processes:
                if process.poll() is None:
                    runner.stop(process)
            for path in temps.values():
                shutil.rmtree(path)

    def review(self, env, path, patch):
        receipt = json.loads(path.read_bytes())
        required = {"arm", "layout", "packet_sha256", "reviewer", "decision", "reason", "seconds"}
        if (receipt.keys() != required or receipt["arm"] not in ARMS or receipt["layout"] not in LAYOUTS
                or receipt["decision"] not in ("accept", "resolve", "reject")
                or any(not isinstance(receipt[k], str) or not receipt[k].strip() for k in ("reviewer", "reason"))
                or type(receipt["seconds"]) not in (float, int) or not 0 <= receipt["seconds"] < float("inf")):
            raise UsageError("Supply a real reviewer identity, matched packet receipt, decision, reason and elapsed seconds.")
        arm, layout = receipt["arm"], receipt["layout"]
        state = self.state()
        if (arm, layout) not in state["arms"] or (arm, layout) in state["reviews"]:
            raise UsageError("The worktree review needs a captured candidate without a saved decision.")
        capture = state["arms"][arm, layout]
        if self.packet(arm, layout, capture)["packet_sha256"] != receipt["packet_sha256"]:
            raise UsageError("The review receipt does not match the saved worktree packet.")
        decision, outcome = receipt["decision"], None
        if bool(patch) != (decision == "resolve") or (decision == "accept" and capture["conflicts"]):
            raise UsageError("Provide a full replacement patch for resolution. Acceptance requires a clean candidate.")
        if decision == "accept":
            outcome = capture["raw_grade"]
        if decision == "resolve":
            worker = worker_settings(env)
            agent = presets.AGENTS[worker["agent"]]
            if json.loads((self.home / "capture.json").read_bytes()) != identity(worker):
                raise ConfigError("The F12 runner or grader changed since capture.")
            with TemporaryDirectory(prefix="worktree-review-") as where:
                root = Path(where) / "source"
                base = self.starter(root, layout)
                fixed = Path(where) / "resolved.patch"
                content = patch.read_bytes()
                fixed.write_bytes(content)
                git(root, "apply", "--index", fixed)
                out = self.folder(arm, layout) / "grade.out"
                outcome = self.grade(root, out, env, agent, agent.find(), base)
                (self.folder(arm, layout) / "reviewed.patch").write_bytes(content)
                receipt["reviewed_patch_sha256"] = digest(content)
        self.add(env, "workflow-worktree-review", receipt | {"final_grade": outcome})


def save_patch(root, base, output, hashes):
    git(root, "add", "-A")
    patch = git(root, "diff", "--cached", "--binary", base, binary=True)
    output.write_bytes(patch)
    hashes[output.name] = digest(patch)


def worker_settings(env):
    helper = runpy.run_path(str(Path(__file__).with_name("retail_review_screen.py")))
    return helper["worker_settings"](RECIPE, env)


def identity(worker):
    files = (Path(__file__), Path(__file__).with_name("paired_feature.py"))
    return {"worker": worker, "materials": MATERIAL_SHA,
            "launchers": {path.name: digest(path.read_bytes()) for path in files}}


def capture(study, args, env, agreed, fallback):
    state = study.state()
    plain, treatment, tokens = study.remaining(fallback)
    estimate = (f"F12 needs up to {plain} shared-checkout and {treatment} separate-worktree workers, "
                f"about {tokens:,} processed tokens before stops. {state['stage']}.")
    if args.plan or not state["stage"].startswith("Ready"):
        print(estimate)
        return 3 if state["stage"].startswith("Stopped") and not args.plan else 0
    if not agreed(args, estimate):
        return 0
    worker = worker_settings(env)
    agent, executable = cli._ready(worker["agent"], env)
    if worker_settings(env) != worker or "confined-grader" not in agent.roles:
        raise ConfigError("The F12 worker changed or lacks the independent local evaluator.")
    frozen = identity(worker)
    path = study.home / "capture.json"
    if path.is_file() and json.loads(path.read_bytes()) != frozen:
        raise ConfigError("F12 no longer matches the frozen worker or materials.")
    if not path.is_file():
        experiment.write_private(path, frozen)
    for arm, layout in state["pending"]:
        if study.state()["stage"].startswith("Stopped"):
            break
        study.capture(env, agent, executable, worker, layout, arm)
    stage = study.state()["stage"]
    print(stage + ".")
    return 3 if stage.startswith("Stopped") else 0


def board(study):
    state = study.state()
    known = [call for call in state["calls"] if call]
    seconds = sum(call.get("seconds") or 0 for call in known)
    costs = [call["cost_usd"] for call in known if call.get("cost_usd") is not None]
    priced = f"${sum(costs):.6f} in CLI price receipts" if costs else "No CLI price receipts"
    out = ["# F12 managed worktrees", "", "[Claim and comparison](../claims/managed-worktrees.md)", "",
           f"{state['stage']}. {len(state['calls'])} workers, {state['tokens']:,} known processed tokens, "
           f"{state['unknown']} unmetered calls, {seconds:g} known worker seconds. {priced}.", "",
           "| Layout | Workspace | Conflicts | Raw checks | Review | Final checks | Review seconds |",
           "| --- | --- | --- | --- | --- | --- | ---: |"]
    def checks(grade):
        if grade is None:
            return "—"
        return ", ".join(name for name, passed in grade.items() if not passed) or "All pass"
    for layout in LAYOUTS:
        for arm in ARMS:
            row, review = (state[section].get((arm, layout), {}) for section in ("arms", "reviews"))
            conflict = len(row["conflicts"]) if row else "—"
            out.append(f"| {layout} | {arm} | {conflict} | {checks(row.get('raw_grade'))} | {review.get('decision', '—')} | "
                       f"{checks(review.get('final_grade'))} | {review.get('seconds', '—')} |")
    results = []
    for layout in LAYOUTS:
        grades = [state["reviews"].get((arm, layout)) for arm in ARMS]
        if all(grades):
            control, separate = (bool(row["final_grade"] and all(row["final_grade"].values())) for row in grades)
            label = {(True, True): "both pass", (False, False): "both fail",
                     (True, False): "worktree loss", (False, True): "worktree gain"}[control, separate]
            results.append(f"- {layout.capitalize()} after review. {label.capitalize()}.")
    if results:
        out.extend(["", *results])
    return "\n".join(out) + "\n"


def run(args, env, agreed, fallback, board_path):
    try:
        study = Study(log.data_dir(env))
        if args.action == "capture":
            return capture(study, args, env, agreed, fallback)
        if args.action == "record":
            study.review(env, args.file, args.patch)
        if args.action == "packet":
            state = study.state()
            packets = [study.packet(arm, layout, record) for (arm, layout), record in state["arms"].items()
                       if (arm, layout) not in state["reviews"]]
            print(json.dumps(packets, indent=2, sort_keys=True))
        else:
            rendered = board(study)
            print(rendered, end="")
            if args.write:
                board_path.write_text(rendered)
    except (OSError, ValueError, TypeError, KeyError, StopIteration, subprocess.TimeoutExpired) as error:
        raise ConfigError("A worktree comparison input or record is unavailable or invalid.") from error
    return 0
