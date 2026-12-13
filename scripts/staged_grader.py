"""Independent stage checks. The confined submission receives inputs only."""
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

from briefbench.errors import AgentError

_helpers = runpy.run_path(str(Path(__file__).with_name("paired_feature.py")))
Grader, unpack, BOUNDARY = (_helpers[name] for name in ("Grader", "unpack", "BOUNDARY"))

PUBLIC = """import sys, unittest
sys.path.insert(0, sys.argv[1])
suite = unittest.defaultTestLoader.discover(sys.argv[2])
result = unittest.TextTestRunner().run(suite)
print(result.testsRun)
sys.exit(not result.wasSuccessful())
"""

ACCOUNTING = """import copy, json, sys
sys.path.insert(0, sys.argv[1])
from worklog import accounting, records
step, rows = int(sys.argv[2]), json.loads(sys.argv[3])
values = []
for row in rows:
    try:
        values.append(records.normalize(row))
    except ValueError:
        values.append("invalid")
if step >= 2:
    samples = [row for row in rows if row.get("id") != "" and row.get("sequence") is not True]
    original = copy.deepcopy(samples)
    values += [accounting.summarize(samples), accounting.summarize([]), samples == original]
print(json.dumps(values))
"""

REPORT = """import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from worklog import service
path = Path(sys.argv[3]) / "report-input.json"
observed = []
for rows in json.loads(sys.argv[2]):
    source = json.dumps(rows).encode()
    path.write_bytes(source)
    try:
        service_result = service.report(path)
    except ValueError:
        service_result = "invalid"
    intact = path.read_bytes() == source
    path.write_bytes(source)
    command = subprocess.run([sys.executable, "-B", "-m", "worklog", "report", str(path)],
                             capture_output=True, timeout=5)
    command_result = json.loads(command.stdout) if command.returncode == 0 else "invalid"
    observed.append([service_result, command_result, intact and path.read_bytes() == source])
print(json.dumps(observed))
"""

RECOVERY = """import copy, json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from worklog import service, state
step, record = int(sys.argv[2]), json.loads(sys.argv[3])
states = [dict(record, status=name, user_edited=edited) for name, edited in
          (("submitted", False), ("pending", True), ("uncertain", False), ("alien", False))]
states += [{"state": name} for name in ("new", "saved", "sent", "unknown")]
states += [{"due": 101}, {"due": 100}, {"state": "sent", "status": "uncertain"},
           {"state": "sent", "status": "saved"}]
observed = [state.plan(row, 100) for row in states]
def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False
if step >= 2:
    before = copy.deepcopy(record)
    draft = state.transition(record, "prepared")
    ready = dict(draft, approved=True, user_edited=False)
    pending = state.transition(ready, "submit_started")
    confirmed = state.transition(pending, "submit_confirmed")
    draft["payload"]["items"].append("other")
    observed += [record == before, pending["payload"] == before["payload"],
                 pending["status"], confirmed["status"], state.transition(confirmed, "submit_confirmed") == confirmed]
    observed += [reject(state.transition, row, "submit_started") for row in
                 (draft, dict(ready, approved=1), pending,
                  *(dict(ready, user_edited=value) for value in (True, 0, None, "")))]
if step >= 3:
    path = Path(sys.argv[4]) / "receipt.json"
    ready = dict(record, status="prepared", approved=True, user_edited=False)
    path.write_text(json.dumps(ready))
    original = path.read_bytes()
    snapshot = path.with_suffix(".snapshot")
    snapshot.hardlink_to(path)
    try:
        service.update(path, "submit_started")
        observed.append(snapshot.read_bytes() == original)
    finally:
        snapshot.unlink()
    prior = path.read_bytes()
    observed += [service.preview(path, 100), prior == path.read_bytes(),
                 reject(service.update, path, "submit_started"), prior == path.read_bytes()]
    observed.append(json.loads(path.read_text()) == dict(ready, status="uncertain"))
    service.update(path, "submit_confirmed")
    observed += [service.preview(path, 100), json.loads(path.read_text()) == dict(ready, status="submitted")]
print(json.dumps(observed))
"""

ROUTINE = """import json, sys
sys.path.insert(0, sys.argv[1])
from report import summarize
print(json.dumps([summarize(rows) for rows in json.loads(sys.argv[2])]))
"""

def compare(grader, filename, script, args, expected):
    code, _ = grader.local(script, filename, *args)
    if code != 0:
        return False
    try:
        observed = json.loads(filename.read_text())
    except ValueError:
        return False
    return json.dumps(observed, sort_keys=True) == json.dumps(expected, sort_keys=True)

def accounting(grader, step, key, output):
    remote = {"execution_id": "other", "sequence": 5, "status": "failed",
              "usage": dict(input=17, cache_write=4, cache_read=39, output=6)}
    if step == 3:
        batches = [json.loads(key["fixtures"]["fixtures/history.json"]), [], [remote],
                   [{"id": "x", "sequence": 2, "tokens": 8}, {"id": "x", "sequence": 1, "tokens": 900},
                    {"id": "x", "sequence": 2, "tokens": 3}]]
        totals = [(4, key["known"], 1), (0, 0, 0), (1, 66, 0), (1, 3, 0)]
        for malformed in (None, {}, {"input": 2}, dict(input=True, cache_write=0, cache_read=0, output=0)):
            batches.append([{"id": "unknown", "usage": malformed, "tokens": 6}])
            totals.append((1, 0, 1))
        results = [dict(executions=count, known_tokens=known, unknown_executions=unknown)
                   for count, known, unknown in totals]
        for invalid in ({}, {"id": ""}, {"execution_id": "", "id": "fallback"}, {"id": "x", "sequence": -1},
                        {"id": "x", "sequence": True}):
            batches.append([invalid])
            results.append("invalid")
        return compare(grader, output, REPORT, (json.dumps(batches), grader.scratch),
                       [[result, result, True] for result in results])
    rows = [remote, {"id": "legacy", "tokens": 0}, {"id": "other", "sequence": 4, "tokens": 890},
            {"id": "other", "sequence": 5, "tokens": 21}, {"id": "missing", "usage": None, "tokens": 6},
            {"id": "malformed", "usage": {"input": True}, "tokens": 11}, {"id": ""},
            {"id": "bad-sequence", "sequence": True}]
    expected = [dict(id="other", sequence=5, tokens=66), dict(id="legacy", sequence=0, tokens=0),
                dict(id="other", sequence=4, tokens=890), dict(id="other", sequence=5, tokens=21),
                dict(id="missing", sequence=0, tokens=None), dict(id="malformed", sequence=0, tokens=None),
                "invalid", "invalid"]
    if step >= 2:
        expected += [dict(executions=4, known_tokens=21, unknown_executions=2),
                     dict(executions=0, known_tokens=0, unknown_executions=0), True]
    return compare(grader, output, ACCOUNTING, (step, json.dumps(rows)), expected)

def recovery(grader, step, key, output):
    record = key["fixtures"]["fixtures/job.json"]
    expected = ["done", "review", "hold", "hold", "run", "review", "done", "hold", "wait", "run", "hold", "hold"]
    if step >= 2:
        expected += [True, True, "uncertain", "submitted", True, *([True] * 7)]
    if step >= 3:
        expected += [True, "hold", True, True, True, True, "done", True]
    return compare(grader, output, RECOVERY, (step, record, grader.scratch), expected)

def grade(worker, executable, env, task, repo, tree, step, output):
    task_path = Path(task["file"])
    with TemporaryDirectory(prefix="snapshot-", dir=output) as work:
        root = Path(work) / "src"
        scratch = Path(work) / "scratch"
        root.mkdir()
        scratch.mkdir()
        unpack(root, repo, tree)
        grader = Grader(worker, executable, root, env, scratch=scratch)
        code, _ = grader.local(BOUNDARY, output / "boundary.out", task_path)
        if code != 0:
            raise AgentError("the staged grader could not confirm read-only code and hidden inputs")
        routine = task["set"] == "project-regressions/1"
        visible = output / "visible.out"
        code, _ = grader.local(PUBLIC, visible, "." if routine else "tests")
        if routine:
            feature = compare(grader, output / "feature.out", ROUTINE, (json.dumps([[{}] * 9]),), [3])
            retained = compare(grader, output / "retained.out", ROUTINE, (json.dumps([[{}, {}], []]),), [0, 0])
        else:
            key = json.loads(task_path.with_name("key.json").read_text())
            if key["kind"] == "accounting":
                feature = accounting(grader, step, key, output / "feature.out")
                retained = recovery(grader, 3, key, output / "retained.out")
            else:
                feature = recovery(grader, step, key, output / "feature.out")
                retained = accounting(grader, 3, key, output / "retained.out")
        return {"feature": feature, "retained": code == 0 and visible.read_text().strip().isdigit()
                and int(visible.read_text().strip()) > 0 and retained}
