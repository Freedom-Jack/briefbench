"""Replay saved feed suites on the stated input population, preserving their original grades."""
import json
import os
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory

from briefbench import presets, runner


HERE = Path(__file__).resolve().parent
BANK = "article-feed-effort-1-claude"
# Applies to the test invocation only. Emit the skip count separately on each reference and mutant.
SCOPE = '''
import report
original = report.summarize

def supported(value):
    if kind == "routine":
        return isinstance(value, list) and all(type(item) is int for item in value)
    if not isinstance(value, dict):
        return False
    seen, revisions, cursor = set(), {}, "start"
    while cursor is not None:
        if cursor in seen or cursor not in value:
            return False
        seen.add(cursor)
        events, cursor = value[cursor]
        for item, revision, quantity in events:
            key = item, revision
            if key in revisions and revisions[key] != quantity:
                return False
            revisions[key] = quantity
    return True

def scoped(value):
    if not supported(value):
        raise unittest.SkipTest("Outside the diagnostic input population")
    return original(value)

report.summarize = scoped
'''


def main():
    bench = runpy.run_path(str(HERE / "bench.py"))
    material = runpy.run_path(str(HERE / "materials/feed_reconciliation.py"))
    grader = runpy.run_path(str(HERE / "paired_feature.py"))
    agent = next(a for a in presets.AGENTS.values() if "confined-grader" in a.roles)
    tasks = {t["sha256"]: t for t in bench["bench_tasks"](bench["read"](HERE.parent / "bench" / (BANK + ".json")))}
    if not tasks:
        raise SystemExit("Make the feed effort bank and run the comparison first.")
    with TemporaryDirectory(prefix="briefbench-feed-audit-") as temp:
        root = Path(temp).resolve()
        for row in bench["entries"]():
            if not row.get("experiment", "").startswith(BANK + ".") or not row.get("arms"):
                continue
            task = tasks[bench["sha"](row)]
            kind = task["stratum"]
            case = material["CASES"][kind]
            for side in row["arms"]:
                work = root / (row["id"] + side)
                work.mkdir()
                snapshot = work / "snapshot"
                snapshot.mkdir()
                [clone] = runner.add_clones(Path(task["repo"]), task["commit"], work / "clone", sides=("a",)).values()
                patch = bench["data_dir"](os.environ) / "trials" / row["id"] / "output" / (side + ".diff")
                if patch.stat().st_size:
                    subprocess.run(["git", "apply", str(patch)], cwd=clone, check=True)
                suite = material["submission"](clone, "test_acceptance.py")
                if suite is None:
                    print(row["id"], side, kind, "no runnable suite")
                    continue
                material["fixtures"](kind, snapshot)
                (snapshot / "test_acceptance.py").write_bytes(suite)
                local = grader["Grader"](agent, agent.find(), snapshot, os.environ)
                code, error = local.local(grader["BOUNDARY"], work / "boundary.out", Path(task["file"]))
                if code:
                    raise RuntimeError("Grader isolation check failed: " + error)
                script = material["TEST_RUN"].replace("suite =", f"kind = {kind!r}\n" + SCOPE + "\nsuite =")
                script = script.replace("len(result.errors)]", "len(result.errors),len(result.skipped)]")
                grades = []
                for impl in [case["reference"], *case["mistakes"]]:
                    (snapshot / "report.py").write_text(impl)
                    output = work / "grade.out"
                    code, error = local.local(script, output)
                    if code:
                        raise RuntimeError("Confined test suite did not report a grade: " + error)
                    grades.append(json.loads(output.read_text()))
                print(row["id"], side, kind, json.dumps(grades))


if __name__ == "__main__":
    main()
