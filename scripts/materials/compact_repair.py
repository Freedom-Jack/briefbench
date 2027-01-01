"""Two replayable repairs. Only the isolated child imports a proposed module."""
import ast
import json
from pathlib import Path
from random import Random
import runpy
import subprocess
from tempfile import TemporaryDirectory

from briefbench import acceptance as a
from briefbench.errors import AgentError, ConfigError

BOX = runpy.run_path(str(Path(__file__).resolve().parents[1]/"paired_feature.py"))
LIMITS = ("Return only the full source of a Python module. No imports, classes, decorators, input/output, "
          "introspection or private attributes. Keep the function name and inputs. Do not mutate inputs. "
          "Reduce Python interpreter work on batch replays without changing the results.")

BURSTS = """def peaks(rows):
    seen = {}
    for job, minute, action, task in rows:
        if action == 'submit':
            seen.setdefault(job, set()).add(task)
    return {j: len(s) for j, s in seen.items()}
"""
DIALOGUE = """def build(scenes, entry):
    nodes = {}
    for name, (text, edges) in scenes.items():
        if text:
            nodes[name] = [text, edges]
    return [entry, nodes]
"""
ONE_HOP = """def build(scenes, entry):
    def go(k):
        return k if scenes[k][0] else scenes[k][1][0][1]
    return [go(entry), {k: [s, [[label, go(d)] for label,d in opts]]
                        for k,(s,opts) in scenes.items() if s}]
"""


def peak_answer(records, inactivity):
    final = {}
    for job, minute, action, _ in records:
        if action == "finish":
            final[job] = min(minute, final.get(job, minute))
    result = {}
    for job, cutoff in final.items():
        events = sorted(t for job_id, t, action, _ in records
                        if job_id == job and action == "submit" and t <= cutoff)
        starts = [0] + [j for j in range(1, len(events)) if events[j]-events[j-1] >= inactivity]
        result[job] = max(b-a for a, b in zip(starts, starts[1:]+[len(events)]))
    return result


def burst_fixtures(seed, gap):
    rng = Random(seed)
    yield [[]]
    yield [[["A", t, "submit", "x"] for t in [gap*2, 0, gap-1, gap*2-2, 0]] +
           [["A", gap*2-2, "finish", ""], ["A", gap*3, "finish", ""],
            ["B", 1, "cancel", ""], ["C", 0, "finish", ""], ["D", 0, "submit", "x"]]]
    for d in (-1, 0, 1):
        yield [[["a", 2*gap+d, "submit", "z"], ["a", gap, "submit", "y"],
                ["a", 3*gap, "finish", ""], ["a", gap, "restart", "x"]]]
    for n in (3, 7, 11, 19):
        rows = []
        for j in range(n):
            name = str(j)
            if j % 4:
                rows.append([name, 11*gap, "finish", ""])
            for i in range(n+3):
                rows.append([name, rng.randrange(14*gap), "submit" if i % 5 else "evict", str(i % 3)])
        rng.shuffle(rows)
        yield [rows]


def graph_answer(scenes, entry):
    def resolve(name):
        # Following more hops than the entire graph certifies a redirect cycle.
        for _ in range(len(scenes)):
            text, edges = scenes[name]
            if text:
                return name
            name = edges[0][1]
        return None
    link = {k: resolve(k) for k in scenes}
    active = {link[entry]} - {None}
    while True:
        more = {link[d] for k in active for _, d in scenes[k][1]} - active - {None}
        if not more:
            break
        active |= more
    return [link[entry], {k: [scenes[k][0], [[c, link[d]] for c, d in scenes[k][1]]] for k in active}]


def graph_fixtures(seed):
    rng = Random(seed)
    jump = lambda k: ["", [["", k]]]
    scenes = {"A": jump("B"), "B": ["Go", [["", "A"], ["x", "C"], ["x", "E"], ["y", "C"]]],
              "C": jump("D"), "D": [" ", []], "E": jump("F"), "F": jump("E"), "G": ["spare", []]}
    for entry in ("A", "B", "E", "D"):
        yield [scenes, entry]
    for n in (7, 11, 29, 55):
        keys = [str(i) for i in range(n)]
        graph = {k: jump(keys[i+1]) if i < n//2 else
                 [k, [[str(j % 3), rng.choice(keys)] for j in range(6)]] for i, k in enumerate(keys)}
        yield [graph, "0"]


def repair(name, rng, adjacent):
    seed = rng.randrange(2**31) if rng else 3061
    if name == "bursts":
        gap = (rng.choice([6, 8, 12, 15]) if rng else 10) + int(adjacent)
        text = ("Fix peaks(rows) for our cluster report. Each row is [job,minute,action,task] in arbitrary order. "
                "Return a map for exactly the jobs with a finish event, zero when empty. Count every submit "
                "up to and including the earliest finish, even identical submissions. Return each job's largest "
                f"number of submissions in a single stage. Consecutive submits {gap} or more minutes apart "
                "start separate stages. Other events don't advance this clock. IDs are strings, minutes integers. ")
        tests = [(args, peak_answer(args[0], gap)) for args in burst_fixtures(seed, gap)]
        source, fn = BURSTS, "peaks"
    else:
        text = ("Fix build(scenes, entry) in the dialogue exporter. Scenes maps string IDs to [text, choices]. "
                "Each choice is [caption, destination ID]. Keep exact text, even spaces, and all choices in order "
                "including repeats. An empty text denotes an automatic redirect with exactly one choice. Resolve "
                "through redirects at entry and on every choice, using None on an all-redirect cycle. Return "
                "[resolved entry, map of only reachable non-redirect scenes in the same format]. All IDs exist. ")
        if adjacent:
            text = text.replace("only reachable", "all").replace("All IDs exist.", "Include disconnected scenes. All IDs exist.")
        tests = []
        for args in graph_fixtures(seed):
            target = graph_answer(*args)
            if adjacent:
                for key in args[0]:
                    target[1].update(graph_answer(args[0], key)[1])
            tests.append((args, target))
        source, fn = ONE_HOP if rng else DIALOGUE, "build"
    return text + LIMITS, dict(module=source), dict(function=fn, tests=tests)


# Count guest bytecodes, excluding the harness and native work. This is not a latency estimate.
CHILD = """import json, sys
sys.path.insert(0, sys.argv[1])
import report
def trace(frame, event, arg):
    global steps
    if frame.f_globals is not vars(report):
        return None
    if event == 'call':
        frame.f_trace_opcodes = True
        frame.f_trace_lines = False
    elif event == 'opcode':
        steps += 1
    return trace
for line in sys.stdin:
    name, args = json.loads(line)
    steps = 0
    try:
        sys.settrace(trace)
        answer = getattr(report, name)(*args)
        sys.settrace(None)
        print(json.dumps(dict(value=[answer, args, steps]), allow_nan=False), flush=True)
    except Exception:
        sys.settrace(None)
        print('{"value":null}', flush=True)
"""


def run_repair(key, source):
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return dict(ok=False, error="syntax")
    forbidden = {"open", "print", "input", "compile", "eval", "exec", "vars", "globals", "locals",
                 "breakpoint", "getattr", "setattr", "delattr", "dir", "help", "exit", "quit"}
    for node in ast.walk(tree):
        if (isinstance(node, (ast.Import, ast.ImportFrom, ast.ClassDef, ast.AsyncFunctionDef)) or
                isinstance(node, ast.FunctionDef) and node.decorator_list or
                isinstance(node, ast.Attribute) and node.attr.startswith("_") or
                isinstance(node, ast.Name) and (node.id.startswith("__") or node.id in forbidden)):
            return dict(ok=False, error="outside the module contract")
    tests = key["tests"]
    checks, work = [], 0
    with TemporaryDirectory(prefix="compact-repair-") as temp:
        root = Path(temp).resolve()
        (root/"report.py").write_text(source, encoding="utf-8")
        try:
            cmd, identity = BOX["report_command"](root)
            cmd[-2] = CHILD
        except (ConfigError, OSError, subprocess.SubprocessError):
            return dict(ok=None, error="read-only Python unavailable")
        try:
            with BOX["channel_for"](cmd, root, {}) as channel:
                for args, expected in tests:
                    result = channel.call(key["function"], *args)
                    passed = (isinstance(result, list) and len(result)==3 and
                              a.digest(result[:2]) == a.digest([expected, args]))
                    checks.append(passed)
                    if passed:
                        work += result[2]
        except (AgentError, RuntimeError, OSError, ValueError, subprocess.SubprocessError):
            return dict(ok=None, error="incomplete replay", completed=len(checks))
    ok = all(checks)
    return dict(ok=ok, passed=sum(checks), trials=len(checks), failed=[i for i,b in enumerate(checks) if not b],
                score=work if ok and work else None, runtime=a.digest(identity))
