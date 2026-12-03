"""Maintainer replay for the archived quarterly controls whose grader could not import briefbench."""
import hashlib
import json
import shlex
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from briefbench import runner
from briefbench.errors import BriefbenchError


def digest(data):
    return hashlib.sha256(data).hexdigest()


def review(identity, tasks, rows, replay=False):
    """Return the identity of the reviewed evidence, or replay the fixed-host grades first."""
    targets = [t for t in tasks if t["set"] == "retail-appendix/1" and t["stratum"] == "quarterly"]
    if len(targets) != 1 or len(rows) != 1:
        return None
    task, row = targets[0], rows[0]
    if (row.get("kind") != "failed" or not row.get("aa") or row.get("usage_incomplete")
            or row.get("task", {}).get("source", {}).get("sha256") != task["sha256"]
            or row.get("repo", {}).get("commit") != task["commit"] or set(row.get("arms", {})) != {"a", "b"}):
        return None
    command = shlex.split(task["check"])
    if (len(command) != 5 or command[1] != "-I" or command[3] != "check"
            or Path(command[0]).resolve() != Path(sys.executable).resolve()):
        return None
    checker, key = Path(command[2]), Path(command[4])
    record = {"comparison": identity, "ledger": digest(json.dumps(row, sort_keys=True).encode()),
              "task": task["sha256"], "starter": task["commit"], "sides": {}}
    fields = {"feedback_metrics", "other_metrics", "rerunnable"}
    try:
        record.update(checker=digest(checker.read_bytes()), key=digest(key.read_bytes()),
                      python=digest(Path(sys.executable).read_bytes()))
        if record["checker"] != task["checker_sha256"] or set(task["check_metrics"]) != fields:
            return None
        for side, arm in row["arms"].items():
            if (arm["exit_code"] != 0 or not arm["tokens"] or arm.get("check", {}).get("metrics")
                    or any(arm[k] for k in ("timed_out", "protected_changed", "looked_outside"))):
                return None
            directory = Path(row["output"])
            patch = (directory / f"{side}.diff").read_bytes()
            original_error = (directory / f"{side}.check.log").read_bytes()
            if (not original_error.rstrip().endswith(b"ModuleNotFoundError: No module named 'briefbench'")
                    or len(patch) != arm["diff"]["bytes"]):
                return None
            record["sides"][side] = {"patch": digest(patch), "original_check": digest(original_error)}
            if replay:
                with TemporaryDirectory() as tmp:
                    root = Path(tmp) / "work"
                    captured_patch = Path(tmp) / "control.diff"
                    captured_patch.write_bytes(patch)
                    runner.git(Path(tmp), "clone", "--quiet", "--no-hardlinks", "--no-checkout", task["repo"], str(root))
                    runner.git(root, "checkout", "--quiet", "--detach", task["commit"])
                    runner.git(root, "apply", "--index", str(captured_patch))
                    if set(runner.git(root, "diff", "--cached", "--name-only").splitlines()) != {"appendix.py", "appendix.json"}:
                        return None
                    result = subprocess.run([sys.executable, *command[1:]], cwd=root, capture_output=True, timeout=180)
                    if result.returncode != 0:
                        return None
                    grades = json.loads(result.stdout)
                    if not isinstance(grades, dict) or set(grades) != fields or not all(v is True for v in grades.values()):
                        return None
        return digest(json.dumps(record, sort_keys=True).encode())
    except (BriefbenchError, OSError, ValueError, KeyError, subprocess.TimeoutExpired):
        return None


if __name__ == "__main__":
    from scripts import bench

    recipe = bench.read(bench.ROOT / "bench/article-retail-1-codex.json")
    tasks = bench.bench_tasks(recipe)
    trick, = bench.read(bench.ROOT / recipe["tricks"])["tricks"]
    identity = bench.comparison_identity(recipe, trick, bench.treatment_of(trick, recipe), tasks)
    controls = bench.lines(bench.frozen(bench.plain_name(recipe)), bench.entries())
    expected = trick["reviewed_stop"]["sha256"]
    if review(identity, tasks, controls, replay=True) != expected:
        sys.exit("The archived control pair or its replay grades differ from the reviewed record.")
    print(f"Both archived quarterly controls passed all three grades. Reviewed evidence SHA-256: {expected}")
