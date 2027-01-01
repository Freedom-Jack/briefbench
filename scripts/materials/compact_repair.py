"""Two replayable repairs. Only the isolated child imports a proposed module."""
import ast
from pathlib import Path
from random import Random
import runpy
import subprocess
from tempfile import TemporaryDirectory

from briefbench import acceptance as a
from briefbench.errors import AgentError, ConfigError

BOX = runpy.run_path(str(Path(__file__).resolve().parents[1]/"paired_feature.py"))
LIMITS = ("Return only the full source of a Python module. No imports, classes, decorators, input/output, "
          "introspection or private attributes. Keep the API and inputs unchanged.")

BURSTS = """def peaks(rows, gaps):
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
    for depth in (1, 3, 8):
        # Two identical cyclic branches, a third differing only at the last step.
        graph = {"start":["Choose", [[k,k+"0"] for k in "abc"]]}
        for k in "abc":
            for i in range(depth):
                graph[k+str(i)] = ["Read", [["next",k+str(i+1)]]]
            graph[k+str(depth)] = ["End" if k!="c" else "Edit", [["back",k+"0"]]]
        yield [graph,"start"]
    yield [{"in":["Pick",[["x","a"],["x","b"]]], "a":["S",[["again","a"]]],
            "b":["S",[["again","c"]]], "c":["S",[["again","b"]]]},"in"]
    for n in (7, 11, 29, 55):
        keys = [str(i) for i in range(n)]
        graph = {k: jump(keys[i+1]) if i < n//2 else
                 [k, [[str(j % 3), rng.choice(keys)] for j in range(6)]] for i, k in enumerate(keys)}
        yield [graph, "0"]


def graph_matches(expected, actual):
    """Follow pairs coinductively. A visited pair has already discharged its local obligations."""
    if not (type(actual) is list and len(actual)==2 and isinstance(actual[1], dict)):
        return False
    first, target = expected
    root, nodes = actual
    queue, seen = [(first, root)], set()
    while queue:
        left, right = queue.pop()
        if left is None:
            if right is not None:
                return False
            continue
        if not isinstance(right, str) or right not in nodes:
            return False
        if (left, right) in seen:
            continue
        seen.add((left, right))
        text, edges = target[left]
        node = nodes[right]
        if not (isinstance(node, list) and len(node)==2 and node[0]==text
                and isinstance(node[1], list) and len(edges)==len(node[1])):
            return False
        for (caption, dest), choice in zip(edges, node[1]):
            if not (isinstance(choice,list) and len(choice)==2 and choice[0]==caption):
                return False
            queue.append((dest, choice[1]))
    return {v for _, v in seen} == nodes.keys()


def node_floor(graph):
    """Refine by distinguishable future choices. One representative per class suffices."""
    nodes = graph[1]
    labels = dict.fromkeys(nodes, 0)
    while True:
        groups, next_labels = {}, {}
        for k in sorted(nodes):
            s, edges = nodes[k]
            signature = s, tuple((caption, labels.get(dest)) for caption,dest in edges)
            next_labels[k] = groups.setdefault(signature, len(groups))
        if next_labels == labels:
            return len(groups)
        labels = next_labels


def repair(name, rng, adjacent):
    seed = rng.randrange(2**31) if rng else 3061
    if name == "bursts":
        text = ("Fix peaks(rows,gaps) for batch reports. Rows are unordered [job,minute,action,task]. IDs are "
                "strings and times integer minutes. For each job with a finish, count every submit through its "
                "earliest finish, including duplicates. Ignore other events. For each positive integer gap, "
                "start a stage when successive submits for that job are at least gap minutes apart. "
                "Return {job: [largest stage size for each gap in given order, zero without submissions]}. "
                "Keep repeated gaps. Reduce Python interpreter work across many cutoffs. ")
        if adjacent:
            text = text.replace("at least gap", "more than gap")
        tests = []
        for i, (rows,) in enumerate(burst_fixtures(seed, 10)):
            gaps = [10,1,10,2]
            if i==0:
                gaps = []
            elif i==1:
                tests.append(([rows, []], {j:[] for j in peak_answer(rows,10)}))
            elif i>=7:
                gaps = list(range(40,0,-1))+[1,3,1]
            results = [peak_answer(rows, g+int(adjacent)) for g in gaps]
            target = {job:[v[job] for v in results] for job in peak_answer(rows, 10)}
            tests.append(([rows, gaps], target))
        source, fn = BURSTS, "peaks"
        if rng:
            source = source.replace("set()).add(task)", "[]).append(minute)").replace("len(s)", "[len(s)]*len(gaps)")
    else:
        text = ("Fix build(scenes,entry) for an offline reader. Scenes maps string IDs to [text, choices]. "
                "Each choice is [caption,destination ID]. All IDs exist. Empty text means an automatic redirect "
                "with one choice. Resolve redirects at entry and on every choice. Use None for a redirect-only loop. "
                "Return [resolved entry, map of reachable non-redirect nodes] in that format. Preserve exact text "
                "including spaces, captions, order, repetitions and all future choices, even through cycles. ")
        text += ("Preserve all original non-redirect IDs that are reachable. " if adjacent else
                 "String IDs may change. Minimize stored nodes by sharing equivalent continuations. ")
        tests = [(args, graph_answer(*args)) for args in graph_fixtures(seed)]
        source, fn = ONE_HOP if rng else DIALOGUE, "build"
    key = dict(function=fn, tests=[list(test) for test in tests])
    if fn=="build":
        key.update(exact_ids=adjacent, optimum=sum(len(g[1]) if adjacent else node_floor(g) for _,g in tests))
    return text + LIMITS, dict(module=source), key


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
    graph = key["function"] == "build"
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
                    passed = isinstance(result, list) and len(result)==3 and a.digest(result[1])==a.digest(args)
                    if passed:
                        passed = (graph_matches(expected, result[0]) if graph and not key["exact_ids"]
                                  else a.digest(result[0])==a.digest(expected))
                    checks.append(passed)
                    if passed:
                        work += len(result[0][1]) if graph else result[2]
        except (AgentError, RuntimeError, OSError, ValueError, subprocess.SubprocessError):
            return dict(ok=None, error="incomplete replay", completed=len(checks))
    ok = all(checks)
    metrics = dict(optimum=key["optimum"], gap=work-key["optimum"] if ok else None) if graph else {}
    return dict(ok=ok, passed=sum(checks), trials=len(checks), failed=[i for i,b in enumerate(checks) if not b],
                score=work if ok and work else None, runtime=a.digest(identity), **metrics)
