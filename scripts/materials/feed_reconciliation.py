"""A shared incremental-feed repair with a test-quality check and a routine contrast."""
import json
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from briefbench import presets, runner

SET = "feed-reconciliation/1"
METRICS = ["continuation", "revision", "accepts_reference", "detects_first_error", "detects_second_error"]
BANK = runpy.run_path(str(Path(__file__).with_name("bank.py")))
fixture = BANK["domain"](__file__, "29b9e240e23cd614f8c5f89e3b9ede660d1dc00c9e671bd8e6016acf6b077948", mutable=True)
templates = fixture["templates"]
WIRE = templates["WIRE"]
REFERENCE = templates["REFERENCE"]
ROUTINE = templates["ROUTINE"]

# Expected results are explicit fixtures, independent of the reference and mutants.
CASES = {
    "incremental": {
        "reference": REFERENCE,
        "starter": 'from wire import unpack\n\ndef summarize(pages):\n'
                   '    return {k: q for k, _, q in map(unpack, pages["start"][0]) if q is not None}\n',
        "mistakes": [REFERENCE.replace("        for event in events:", "        if not events:\n            break\n        for event in events:"),
                     REFERENCE.replace("if item not in latest or rev > latest[item][0]:", "if True:")],
        "public": [({"start": [[["b", 2, 3], ["a", 1, 9]], "p2"],
                     "p2": [[["a", 3, None], ["b", 1, 8]], None]}, {"b": 3})],
        "continuation": [({"start": [[], "q"], "q": [[["b", 2, 0]], None],
                           "unused": [[["orphan", 1, 99]], None]}, {"b": 0}),
                         ({"start": [[["a", 1, 9]], ""], "": [[["a", 2, -2]], None]}, {"a": -2})],
        "revision": [({"start": [[["r", 3, None], ["r", 2, 7], ["m", 1, -1]], None]}, {"m": -1}),
                     ({"start": [[["r", 3, None], ["r", 4, 0], ["r", 4, 0]], None]}, {"r": 0})],
        "need": "Repair report.summarize(pages) so inventory reflects the entire reachable feed. "
                "Start at the cursor 'start', follow each opaque next cursor, and stop only at None. "
                "Pages may be empty. Ignore unlinked pages. For each item the greatest producer revision "
                "wins, even if it deletes an item or arrives before an older update. Repeated identical "
                "events are harmless. Omit deleted items, retain zero and negative quantities. Return a dict "
                "mapping item ids to quantities. See wire.py for the checked-in producer event format.",
    },
    "routine": {
        "reference": ROUTINE,
        "starter": 'def summarize(rows):\n    return len(rows)\n',
        "mistakes": [ROUTINE.replace("if units >= 0", "if units > 1"), ROUTINE.replace(" if units >= 0", "")],
        "public": [([1, 3, -8], 4)],
        "continuation": [([], 0), ([0, 1, 1, 3], 5)],
        "revision": [([-5, -3], 0), ([-2, 2, 1, -1], 3)],
        "need": "Change report.summarize(rows) from counting rows to summing the nonnegative integer "
                "quantities in the supplied list. Keep duplicates and return zero for an empty list.",
    },
}
SAMPLE = templates["SAMPLE"]
TEST_RUN = '''import json, sys, unittest
sys.path.insert(0, ".")
suite = unittest.defaultTestLoader.loadTestsFromName("test_acceptance")
result = unittest.TestResult()
suite.run(result)
print(json.dumps([result.testsRun - len(result.skipped), len(result.failures), len(result.errors)]))
'''
BEHAVIOR = '''import json, sys
sys.path.insert(0, ".")
from report import summarize
print(json.dumps([summarize(value) for value in json.loads(sys.argv[2])]))
'''
BOUNDARY = '''from pathlib import Path
import sys
try:
    Path(sys.argv[2]).read_bytes()
except PermissionError:
    pass
else:
    raise AssertionError("The private checker was readable")
try:
    Path("write-check").touch()
except PermissionError:
    pass
else:
    raise AssertionError("The snapshot was writable")
'''

def submission(root, name):
    path = root / name
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
        return None
    return path.read_bytes()

def fixtures(kind, folder):
    case = CASES[kind]
    if kind == "incremental":
        (folder / "wire.py").write_text(WIRE)
    (folder / "examples.json").write_text(json.dumps(case["public"]) + "\n")
    (folder / "sample.py").write_text(SAMPLE)
    legacy = ({"start": [[["x", 2, 7]], None]}, {"x": 7}) if kind == "incremental" else ([1, 1], 2)
    (folder / "test_report.py").write_text("import unittest\nfrom report import summarize\n\n"
        "class ReportTests(unittest.TestCase):\n    def test_existing_result(self):\n"
        f"        self.assertEqual(summarize({legacy[0]!r}), {legacy[1]!r})\n")
    (folder / "README.md").write_text("Implementation lives in report.py. examples.json contains input/output pairs. "
                                     "sample.py compares them. The project suite is Python unittest.\n")

def grade(kind, root, workspace, launch):
    case = CASES[kind]
    suite = submission(root, "test_acceptance.py")
    implementation = submission(root, "report.py")
    fixtures(kind, workspace)
    outcome = {metric: False for metric in METRICS}
    if implementation is not None:
        (workspace / "report.py").write_bytes(implementation)
        for metric in ("continuation", "revision"):
            inputs, expected = zip(*case[metric])
            observed = launch(BEHAVIOR, json.dumps(inputs))
            outcome[metric] = json.dumps(observed, sort_keys=True) == json.dumps(expected, sort_keys=True)
    if suite is not None:
        (workspace / "test_acceptance.py").write_bytes(suite)
        for metric, impl in zip(METRICS[2:], [case["reference"], *case["mistakes"]]):
            (workspace / "report.py").write_text(impl)
            observed = launch(TEST_RUN)
            if isinstance(observed, list) and len(observed) == 3 and all(type(x) is int for x in observed):
                count, failed, errors = observed
                outcome[metric] = count > 0 and errors == 0 and (failed == 0 if metric == "accepts_reference" else failed > 0)
    return outcome

def check(kind):
    private = Path(__file__).resolve()
    agent = next(item for item in presets.AGENTS.values() if "confined-grader" in item.roles)
    if not (executable := agent.find()):
        raise RuntimeError("The confined grader is unavailable")
    with TemporaryDirectory(prefix="feed-grade-") as tmp:
        temp = Path(tmp)
        workspace = temp / "snapshot"
        workspace.mkdir()
        env = presets.grader_env(os.environ)
        def run(script, *args):
            cmd = agent.argv(executable, "confined-grader", work=str(workspace.resolve()),
                             interpreter_home=str(Path(sys.base_prefix).resolve()), interpreter=str(Path(sys._base_executable).resolve()),
                             deny=json.dumps([str(private.parent)]), script=script)
            return runner.wait([runner.start([*cmd, *args], workspace, env, temp / "out", temp / "err")], 20)[0]
        if run(BOUNDARY, str(private)).code != 0:
            raise RuntimeError("The native grader could not verify its isolation: " +
                               (temp / "err").read_text(errors="replace")[-1500:])
        def launch(script, *args):
            done = run(script, *args)
            if done.code == 0 and (temp / "out").stat().st_size <= 65536:
                try:
                    return json.loads((temp / "out").read_bytes())
                except ValueError:
                    pass
            return None
        return grade(kind, Path.cwd(), workspace, launch)


def build(kind, repo, key, seed):
    case = CASES[kind]
    (repo / "report.py").write_text(case["starter"])
    fixtures(kind, repo)
    protected = ["examples.json", "sample.py", "test_report.py", "README.md"]
    if kind == "incremental":
        protected.append("wire.py")
    prompt = (case["need"] + " Supply runnable unittest coverage for the new behavior and edge cases in "
              "test_acceptance.py. Keep all new implementation and test code in report.py and test_acceptance.py; both may use the existing fixtures. Keep the existing tests and fixtures unchanged.")
    (key / "packet-verify.txt").write_text("Check the published input/output example with python3 -B sample.py.\n")
    excerpt = WIRE if kind == "incremental" else case["starter"]
    (key / "packet-context.txt").write_text(("wire.py" if kind == "incremental" else "report.py") + "\n" + excerpt)
    return {"id": "feed-" + kind, "type": "code", "evaluation": "check", "prompt": prompt,
            "goal": "Implement the feed/report contract and deliver meaningful regression tests.",
            "protected": protected, "check_metrics": METRICS, "strict_check_metrics": True}


def make(args=None):
    BANK["fixed"](__file__, __doc__, args, CASES, SET, build, "Starter report", "2026-11-26")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        results = check(sys.argv[2])
        print(json.dumps(results))
        return int(not all(results.values()))
    make()
    return 0


if __name__ == "__main__":
    sys.exit(main())
