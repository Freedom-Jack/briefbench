"""Synthetic integration/state repairs with fully stated contracts; integration-state/1.

Coverage comes from the Nov 2026 work audit, not a treatment's losses. These are newly
authored public designs, not copies of private requests, logs or outcomes. Both kinds
use the same small project: accounting across modules, and persistent workflow state.
No model calls, network, external dependencies, or task selection by model performance.
"""
from __future__ import annotations

import argparse, copy, json, runpy, random
import shutil, subprocess, sys, tempfile
from pathlib import Path

SET = "integration-state/1"
EXTRA_REPORT_SECONDS = 0
PYTHON = str(Path(sys._base_executable).resolve())  # The saved standard-library check outlives a temporary venv.

BANK = runpy.run_path(str(Path(__file__).with_name("bank.py")))
fixture = BANK["domain"](__file__, "bb1ebb25555fd51b973f411a3333030515e2f5d1fb2bea2fc86b67a52d657e07", mutable=True)
templates = fixture["templates"]
RECORDS, ACCOUNTING, STATE, SERVICE, MAIN, CONTRACT = (templates[k] for k in ("RECORDS","ACCOUNTING","STATE","SERVICE","MAIN","CONTRACT"))

def files(kind, reference=False):
    records, accounting, state, service = RECORDS, ACCOUNTING, STATE, SERVICE
    if not reference and kind=="accounting":
        records,accounting,service = (templates["FAULT_"+k] for k in ("RECORDS","ACCOUNTING","SERVICE"))
    if not reference and kind=="resume":
        state = STATE[:STATE.index("def plan")] + "def plan" + templates["FAULT_PLAN"]
        service = templates["FAULT_RESUME"]
    return {"README.md":CONTRACT, "worklog/__init__.py":"", "worklog/records.py":records, "worklog/accounting.py":accounting,
            "worklog/state.py":state,"worklog/service.py":service,"worklog/__main__.py":MAIN,"tests/test_smoke.py":templates["SMOKE"]}

def probe(key, root):
    """Independent expected outcomes, not a call to the reference implementation."""
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root))
    from worklog import accounting, records, service, state
    for name, value in key["fixtures"].items():
        assert (root / name).read_text() == value, f"input changed: {name}"
    if key["kind"] == "accounting":
        rows = json.loads(key["fixtures"]["fixtures/history.json"])
        original = copy.deepcopy(rows)
        expected = {"executions": 4, "known_tokens": key["known"], "unknown_executions": 1}
        assert accounting.summarize(rows) == expected, "snapshot/usage aggregation"
        assert rows == original, "aggregation mutated rows"
        assert service.report(root / "fixtures/history.json") == expected, "report integration"
        done = subprocess.run([PYTHON, "-B", "-m", "worklog", "report", "fixtures/history.json"],
                              cwd=root, capture_output=True, text=True, timeout=5)
        assert done.returncode == 0 and json.loads(done.stdout) == expected, "command integration"
        # Share authored vectors with v2 while keeping v1's API-level contract.
        for batch,want in fixture["accounting_checks"]:
            first = batch[0] if batch else {}
            if want is None:
                if "execution_id" not in first:
                    rejects(records.normalize,first)
            elif first.get("id")=="legacy":
                assert records.normalize(first)["tokens"] is None
            elif first.get("id")=="x":
                assert accounting.summarize(batch)["known_tokens"]==want["known_tokens"]
            elif first.get("execution_id")=="other":
                assert accounting.summarize(batch[:2])==dict(want,executions=2)
                assert records.normalize(first)=={"id":"other","sequence":0,"tokens":66}
            else:
                assert accounting.summarize(batch)==want, "usage normalization"
    else:
        check_recovery(key, service, state, read=records.read)

def rejects(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("invalid operation was accepted")

def check_recovery(key, service, state, *, read=None, snapshot=None):
    """The original contract checks the record API. The public one checks on-disk atomicity and strict flags."""
    public = snapshot is not None
    record = json.loads(key["fixtures"]["fixtures/job.json"])
    before = copy.deepcopy(record)
    for status, edited, expected in (("submitted", True, "done"), ("uncertain", public, "hold"), ("alien", public, "hold"),
                                     ("prepared", False, "review"), ("pending", True, "review")):
        given = dict(record, status=status, user_edited=edited)
        original = copy.deepcopy(given)
        assert state.plan(given, 100) == expected
        assert not public or given == original, "plan mutated its input"
    assert state.plan({"due": 101}, 100) == "wait" and state.plan({"due": 100}, 100) == "run"
    for legacy, expected in (("new", "run"), ("saved", "review"), ("sent", "done"), ("unknown", "hold")):
        assert state.plan({"state": legacy}, 100) == expected
    assert state.plan({"state": "sent", "status": "uncertain"}, 100) == "hold"
    assert not public or state.plan({"state":"sent","status":"saved"},100)=="hold"
    prepared = state.transition(record, "prepared")
    assert record == before and prepared["status"] == "prepared"
    assert not public or prepared == dict(record,status="prepared")
    prepared["payload"]["items"].append("changed")
    assert record == before, "transition returned a shallow copy"
    prepared = state.transition(record, "prepared")
    assert state.transition(prepared, "prepared") == prepared
    flags = (True,0,None,"") if public else (True,)
    for invalid in (prepared,dict(prepared,approved=1),dict(prepared,status="uncertain",approved=True),
                    *(dict(prepared,approved=True,user_edited=v) for v in flags)):
        rejects(state.transition,invalid,"submit_started")
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)/"job.json"
        path.write_text(json.dumps(dict(record,status="prepared",approved=True,user_edited=False)))
        if public:
            original = path.read_bytes()
            with snapshot(path) as old_reader:
                started = service.update(path, "submit_started")
                assert old_reader.read_bytes()==original, "replacement was not atomic"
            assert json.loads(path.read_text())==started
        else:
            started = service.update(path,"submit_started")
            assert read(path)==started
        assert started["status"]=="uncertain" and started["payload"]==record["payload"]
        persisted = path.read_bytes()
        assert service.preview(path,100)=="hold" and path.read_bytes()==persisted
        rejects(service.update,path,"submit_started")
        assert path.read_bytes()==persisted, "invalid transition changed persistent bytes"
        confirmed = service.update(path,"submit_confirmed")
        assert service.update(path,"submit_confirmed")==confirmed and service.preview(path,100)=="done"
        assert confirmed==dict(started,status="submitted"), "metadata lost"
        assert public or not list(path.parent.glob("*.next")), "replacement left a partial file"
    assert record==before

def run_probe(key_path, root, **options):
    """Use the saved interpreter and allow for all sequential command checks."""
    extra = EXTRA_REPORT_SECONDS if EXTRA_REPORT_SECONDS and json.loads(Path(key_path).read_bytes())["kind"]=="accounting" else 0
    return subprocess.run([PYTHON, "-I", "-B", str(Path(__file__).resolve()), "probe", "--key", str(key_path),
                           "--root", str(root)], timeout=20 + extra, **options)

def check(key_path, root):
    done = run_probe(key_path, root, capture_output=True, text=True)
    print(done.stdout + done.stderr, end="")
    return done.returncode

def validate(key_path, repo, kind):
    """Offline reference and mutation checks; no worker or treatment is involved."""
    def passes(root):
        result = run_probe(key_path, root, capture_output=True)
        if result.returncode not in (0, 1):
            raise RuntimeError("Journal probe did not complete. Discard this calibration.")
        passes.error = result.stderr[-800:].decode("utf-8", "replace")
        return result.returncode == 0
    if passes(repo):
        raise AssertionError("the unfixed project unexpectedly passes")
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        shutil.copytree(repo, root, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        reference = files(kind, reference=True)
        for name, text in reference.items():
            (root / name).write_text(text)
        if not passes(root):
            raise AssertionError("the reference repair fails: " + passes.error)
        mutations = ([("worklog/records.py", RECORDS.replace('"cache_write", "cache_read"', '"cache_write", "cache_write"')),
                      ("worklog/accounting.py", ACCOUNTING.replace('entry["sequence"] >= old["sequence"]',
                                                                 'entry["sequence"] > old["sequence"]'))]
                     if kind == "accounting" else
                     [("worklog/state.py", STATE.replace("copy.deepcopy(record)", "dict(record)")),
                      ("worklog/service.py", SERVICE.replace('json.dumps(result, sort_keys=True)',
                                                           'json.dumps({"status": result["status"]}, sort_keys=True)'))])
        for name, text in mutations:
            target = root / name
            target.write_text(text)
            if passes(root):
                raise AssertionError(f"a broken {name} repair unexpectedly passes")
            target.write_text(reference[name])

def generate(kind, seed, index):
    rng = random.Random(f"{seed}:{kind}:{index}")
    n, m = rng.randint(10, 80), rng.randint(2, 9)
    fixtures = {"fixtures/history.json": json.dumps([
        {"id": "old", "tokens": n},
        {"execution_id": "session", "sequence": 0, "usage": dict(input=1, cache_read=0, cache_write=0, output=1)},
        {"execution_id": "session", "sequence": 1, "status": "failed",
         "usage": dict(input=m, cache_read=n, cache_write=2, output=3)},
        {"execution_id": "unmetered", "usage": None}, {"id": "zero", "tokens": 0}], indent=2) + "\n",
        "fixtures/job.json": json.dumps({"state": "new", "due": n, "approved": False,
            "payload": {"items": [f"item-{n}"], "hours": m}, "note": f"keep-{n}"}, indent=2) + "\n"}
    prompt = ("Repair execution reporting across the record decoder, aggregation and command. " if kind=="accounting"
              else "Repair workflow preview and persistent transitions so interrupted work resumes correctly. ")
    prompt += "Follow the complete contract in README.md. Preserve input fixtures and unrelated behavior."
    return files(kind)|fixtures,dict(kind=kind,fixtures=fixtures,known=2*n+m+5),dict(prompt=prompt,protected=["tests/test_smoke.py"],
        goal="Correct requested behavior, compatibility and input integrity under the public contract.")

def make(seed, accounting, resume, out, keys):
    build = runpy.run_path(str(Path(__file__).with_name("build_cases.py")))["build"]
    return build(BANK,__file__,SET,seed,out,keys,dict(accounting=accounting,resume=resume),generate,validate,"Synthetic work journal")

def main():
    if sys.argv[1:2] not in (["check"],["probe"]):
        make(*runpy.run_path(str(Path(__file__).with_name("build_cases.py")))["arguments"](("accounting","resume")))
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check","probe"])
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    if args.command == "check":
        return check(args.key, args.root)
    probe(json.loads(args.key.read_text()), args.root)
    print("PASS: behavior, integration and integrity")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
