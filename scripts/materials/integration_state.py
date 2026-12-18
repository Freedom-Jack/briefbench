"""Synthetic integration/state repairs with fully stated contracts; integration-state/1.

Coverage comes from the Nov 2026 work audit, not a treatment's losses. These are newly
authored public designs, not copies of private requests, logs or outcomes. Both kinds
use the same small project: accounting across modules, and persistent workflow state.
No model calls, network, external dependencies, or task selection by model performance.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import runpy
from pathlib import Path
import random
import shlex
import shutil
import subprocess
import sys
import tempfile

SET = "integration-state/1"
PYTHON = str(Path(sys._base_executable).resolve())  # The saved standard-library check outlives a temporary venv.

BANK = runpy.run_path(str(Path(__file__).with_name("bank.py")))
fixture = BANK["domain"](__file__, "e776513ff6136000ca4da584774a029093452f9210555b41220fa36a42459dbf", mutable=True)
templates = fixture["templates"]
RECORDS = templates["RECORDS"]

ACCOUNTING = templates["ACCOUNTING"]

STATE = templates["STATE"]

SERVICE = templates["SERVICE"]

MAIN = templates["MAIN"]

CONTRACT = templates["CONTRACT"]

def files(kind, reference=False):
    records, accounting, state, service = RECORDS, ACCOUNTING, STATE, SERVICE
    if not reference and kind == "accounting":
        records = RECORDS[:RECORDS.index("def normalize")] + '''def normalize(row):
    return {"id": row.get("id", "unknown"), "sequence": 0, "tokens": row.get("tokens", 0)}
'''
        accounting = '''def summarize(rows):
    return {"executions": len(rows), "known_tokens": sum(r.get("tokens", 0) or 0 for r in rows),
            "unknown_executions": 0}
'''
        service = service.replace("return summarize(read(path))", 'return {"total": summarize(read(path))["known_tokens"]}')
    if not reference and kind == "resume":
        state = STATE[:STATE.index("def plan")] + '''def plan(record, now):
    return "run" if record.get("status") != "submitted" else "done"

def transition(record, event):
    record["status"] = "submitted" if event == "submit_confirmed" else "prepared"
    return record
'''
        service = service.replace('json.dumps(result, sort_keys=True)', 'json.dumps({"status": result["status"]}, sort_keys=True)')
    return {"README.md": CONTRACT, "worklog/__init__.py": "", "worklog/records.py": records,
            "worklog/accounting.py": accounting, "worklog/state.py": state, "worklog/service.py": service,
            "worklog/__main__.py": MAIN, "tests/test_smoke.py": '''import unittest
from worklog.state import plan
class Smoke(unittest.TestCase):
    def test_new_job_is_due(self):
        self.assertEqual(plan({"status": "pending", "due": 0}, 10), "run")
'''}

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
        assert accounting.summarize([]) == {"executions": 0, "known_tokens": 0, "unknown_executions": 0}
        for value in (None, {}, {"input": 2}, dict(input=True, cache_read=0, cache_write=0, output=0),
                      dict(input=-1, cache_read=0, cache_write=0, output=0)):
            got = accounting.summarize([{"execution_id": "x", "usage": value, "tokens": 999}])
            assert got == {"executions": 1, "known_tokens": 0, "unknown_executions": 1}, "unknown usage"
        for bad in ({}, {"id": ""}, {"id": "x", "sequence": -1}, {"id": "x", "sequence": True}):
            try:
                records.normalize(bad)
            except ValueError:
                pass
            else:
                raise AssertionError("invalid identity/sequence accepted")
        for tokens in (True, -1, None):
            assert records.normalize({"id": "legacy", "tokens": tokens})["tokens"] is None
        # Out-of-order snapshots and a later tie; order must not become a running sum.
        assert accounting.summarize([{"id": "x", "sequence": 2, "tokens": 8},
                                     {"id": "x", "sequence": 1, "tokens": 900},
                                     {"id": "x", "sequence": 2, "tokens": 3}])["known_tokens"] == 3
        # New values not present in the supplied example; exercise normalization separately too.
        hidden = [{"execution_id": "other", "status": "failed",
                   "usage": dict(input=17, cache_write=4, cache_read=39, output=6)},
                  {"id": "another", "tokens": 12}]
        assert accounting.summarize(hidden) == {"executions": 2, "known_tokens": 78, "unknown_executions": 0}
        assert records.normalize(hidden[0]) == {"id": "other", "sequence": 0, "tokens": 66}
    else:
        record = json.loads(key["fixtures"]["fixtures/job.json"])
        before = copy.deepcopy(record)
        for status, edited, expected in (("submitted", True, "done"), ("uncertain", False, "hold"),
                                         ("alien", False, "hold"), ("prepared", False, "review"),
                                         ("pending", True, "review")):
            assert state.plan(dict(record, status=status, user_edited=edited), 100) == expected
        assert state.plan({"due": 101}, 100) == "wait"
        assert state.plan({"due": 100}, 100) == "run"
        for legacy, expected in (("new", "run"), ("saved", "review"), ("sent", "done"), ("unknown", "hold")):
            assert state.plan({"state": legacy}, 100) == expected
        assert state.plan({"state": "sent", "status": "uncertain"}, 100) == "hold"
        prepared = state.transition(record, "prepared")
        assert record == before and prepared["status"] == "prepared"
        prepared["payload"]["items"].append("changed")
        assert record == before, "transition returned a shallow copy"
        prepared = state.transition(record, "prepared")
        assert state.transition(prepared, "prepared") == prepared
        for invalid in (prepared, dict(prepared, approved=True, user_edited=True),
                        dict(prepared, status="uncertain", approved=True), dict(prepared, approved=1)):
            try:
                state.transition(invalid, "submit_started")
            except ValueError:
                pass
            else:
                raise AssertionError("unsafe transition accepted")
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "job.json"
            path.write_text(json.dumps(dict(record, status="prepared", approved=True, user_edited=False)))
            started = service.update(path, "submit_started")
            assert started["status"] == "uncertain" and service.preview(path, 100) == "hold"
            assert records.read(path) == started and started["payload"] == record["payload"]
            original = path.read_bytes()
            try:
                service.update(path, "submit_started")
            except ValueError:
                pass
            else:
                raise AssertionError("uncertain submission retried")
            assert path.read_bytes() == original, "invalid event changed persistent state"
            confirmed = service.update(path, "submit_confirmed")
            assert service.update(path, "submit_confirmed") == confirmed
            assert service.preview(path, 100) == "done"
            assert confirmed == dict(started, status="submitted"), "metadata lost"
            assert not list(Path(temporary).glob("*.next")), "replacement left a partial file"
        assert record == before

def check(key_path, root):
    done = subprocess.run([PYTHON, "-I", str(Path(__file__).resolve()), "probe", "--key", str(key_path),
                           "--root", str(root)], capture_output=True, text=True, timeout=20)
    print(done.stdout + done.stderr, end="")
    return done.returncode

def validate(key_path, repo, kind):
    """Offline reference and mutation checks; no worker or treatment is involved."""
    def passes(root):
        result = subprocess.run([PYTHON, "-I", str(Path(__file__).resolve()), "probe", "--key", str(key_path),
                                 "--root", str(root)], capture_output=True, timeout=20)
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

def make(seed, accounting, resume, out, keys):
    out, keys, script, digest = BANK["prepare"](__file__, out, keys, accounting, resume)
    listed = []
    for kind, count in (("accounting", accounting), ("resume", resume)):
        for index in range(count):
            name = "t" + hashlib.sha256(f"{SET}:{seed}:{kind}:{index}".encode()).hexdigest()[:12]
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
            repo, folder = out / name, keys / name
            commit = BANK["starter"](repo, files(kind) | fixtures, "Synthetic work journal")
            folder.mkdir()
            key = folder / "key.json"
            key.write_text(json.dumps({"kind": kind, "fixtures": fixtures, "known": 2 * n + m + 5}))
            validate(key, repo, kind)
            prompt = ("Repair execution reporting across the record decoder, aggregation and command. " if kind == "accounting"
                      else "Repair workflow preview and persistent transitions so interrupted work resumes correctly. ")
            prompt += "Follow the complete contract in README.md. Preserve input fixtures and unrelated behavior."
            task = {"format": 1, "id": name, "set": SET, "stratum": kind, "repo": str(repo),
                    "commit": commit, "type": "code", "prompt": prompt,
                    "goal": "Correct requested behavior, compatibility and input integrity under the public contract.",
                    "check": shlex.join([PYTHON, "-I", str(script), "check", "--key", str(key)]),
                    "protected": ["tests/test_smoke.py"], "facts": [], "generator_sha256": digest,
                    "checker_sha256": digest, "checker_dependencies_sha256": BANK["dependencies"](script),
                    "evaluation": "check"}
            (folder / "task.json").write_text(json.dumps(task, indent=2) + "\n")
            listed.append(f"{name}/task.json")
    (keys / "tasks.txt").write_text("".join(n + "\n" for n in listed))
    return [keys / name for name in listed]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    maker = commands.add_parser("make")
    maker.add_argument("--seed", type=int, required=True)
    maker.add_argument("--accounting", type=int, default=0)
    maker.add_argument("--resume", type=int, default=0)
    maker.add_argument("--out", type=Path, required=True)
    maker.add_argument("--keys", type=Path, required=True)
    for command in ("check", "probe"):
        p = commands.add_parser(command)
        p.add_argument("--key", type=Path, required=True)
        p.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    if args.command == "make":
        make(args.seed, args.accounting, args.resume, args.out, args.keys)
        return 0
    if args.command == "check":
        return check(args.key, args.root)
    probe(json.loads(args.key.read_text()), args.root)
    print("PASS: behavior, integration and integrity")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
