"""Two replayable repairs. Only the isolated child imports a proposed module."""
import ast
from functools import lru_cache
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
    for k, (text, choices) in scenes.items():
        if text.strip():
            nodes[k] = [text, list(dict(choices).items())]
    return [entry, nodes, sorted(nodes)]
"""
ONE_HOP = """def build(scenes, entry):
    def go(k):
        return k if scenes[k][0] else scenes[k][1][0][1]
    nodes = {k: [s, [[label, go(d)] for label,d in opts]]
             for k,(s,opts) in scenes.items() if s}
    return [go(entry), nodes, list(nodes)]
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


def page_work(nodes, order, entry):
    index = {k:i for i,k in enumerate(order)}
    links = sum(abs(index[k]-index[d]) for k,(_,choices) in nodes.items() for _,d in choices if d is not None)
    return links + index.get(entry,0)


def page_bound(nodes, entry):
    """Each step across a page boundary costs one for every choice it separates."""
    bit = {k:i for i,k in enumerate(nodes)}
    edges = tuple((bit[k],bit[d]) for k,(_,choices) in nodes.items()
                  for _,d in choices if d is not None and k!=d)
    return cut_bound(len(bit),edges,bit.get(entry))


@lru_cache(maxsize=64)
def cut_bound(n, edges, entry):
    # Adding a page introduces its incident links, except that a link
    # to an already placed page stops crossing the cut. Count repeats.
    incident = [[] for _ in range(n)]
    for i,j in edges:
        incident[i].append(1<<j)
        incident[j].append(1<<i)
    dp = [0]*(1<<n)
    cuts = [0]*(1<<n)
    for mask in range(1,1<<n):
        last = mask & -mask
        adjacent = incident[last.bit_length()-1]
        cuts[mask] = cuts[mask-last]+len(adjacent)-2*sum(bool(mask & b) for b in adjacent)
        best = dp[mask-last]
        rest = mask-last
        while rest:
            b = rest & -rest
            if dp[mask-b]<best:
                best = dp[mask-b]
            rest -= b
        # Getting to the entry from the front crosses each cut before it.
        dp[mask] = cuts[mask]+best+int(entry is not None and not mask & (1<<entry))
    return dp[-1]


def small_graphs(rng):
    jump = lambda k: ["", [["", k]]]
    scenes = {"A": jump("B"), "B": ["Go", [["", "A"], ["x", "C"], ["x", "E"], ["y", "C"]]],
              "C": jump("D"), "D": [" ", []], "E": jump("F"), "F": jump("E"), "G": ["spare", []]}
    for entry in ("A", "B", "E", "D"):
        yield [scenes, entry]
    for depth in (1, 3):
        # Two identical cyclic branches, a third differing only at the last step.
        graph = {"start":["Choose", [[k,k+"0"] for k in "abc"]]}
        for k in "abc":
            for i in range(depth):
                graph[k+str(i)] = ["Read", [["next",k+str(i+1)]]]
            graph[k+str(depth)] = ["End" if k!="c" else "Edit", [["back",k+"0"]]]
        yield [graph,"start"]
    yield [{"in":["Pick",[["x","a"],["x","b"]]], "a":["S",[["again","a"]]],
            "b":["S",[["again","c"]]], "c":["S",[["again","b"]]]},"in"]
    for n in (8, 13, 16):
        keys = [str(i) for i in range(n)]
        rng.shuffle(keys)
        graph = {k: [k, [["follow",keys[(i+1)%n]]] + [[str(j%2),rng.choice(keys)] for j in range(3)]]
                 for i,k in enumerate(keys)}
        for i in range(n):
            graph["r"+str(i)] = jump("r"+str(i+1) if i+1<n else "0")
        yield [graph,"r0"]


def cross_links(rng, size):
    """An exact reference for long, overlapping circuits without a large subset search."""
    order = rng.sample([str(i) for i in range(size)],size)
    graph = {k:[k,[]] for k in sorted(order)}
    bound = 0
    # A circuit on m distinct pages must travel at least 2(m-1) steps
    # to visit both extremes and return. Each circuit here spans a contiguous
    # interval in the same order and travels monotonically out and back.
    spans = [(0,size)]
    for _ in range(size//2):
        start = rng.randrange(size-3)
        spans.append((start,rng.randrange(start+4,min(size,start+11)+1)))
    for lo,hi in spans:
        front,back = [],[]
        for name in order[lo+1:hi-1]:
            rng.choice([front,back]).append(name)
        route = [order[lo],*front,order[hi-1],*reversed(back)]
        for here,there in zip(route,route[1:]+route[:1]):
            graph[here][1].append([rng.choice(["next","read"]),there])
        bound += 2*(hi-lo-1)
    for _,options in graph.values():
        rng.shuffle(options)
    return graph,order,bound


def graph_fixtures(seed):
    rng = Random(seed)
    for args in small_graphs(rng):
        expected = graph_answer(*args)
        yield args, expected, page_bound(expected[1],expected[0])
    for size in (24,28,32):
        graph,order,bound = cross_links(rng,size)
        yield [graph,order[0]], graph_answer(graph,order[0]), bound
    for sizes in ([4, 6, 5, 3, 4], [7, 5, 6, 3, 6], [5, 6, 8, 4, 5, 3]):
        # A complete chapter costs at least n(n²-1)/3 turns, with equality
        # on consecutive pages. Put each transition on facing boundaries.
        keys = rng.sample([str(i) for i in range(sum(sizes))], sum(sizes))
        graph, i, optimum = {}, 0, len(sizes)-1
        for size in sizes:
            part = keys[i:i+size]
            for k in part:
                graph[k] = [k, [["see",d] for d in part if d!=k]]
            i += size
            if i < len(keys):
                graph[part[-1]][1].append(["next",keys[i]])
            optimum += size*(size*size-1)//3
        graph = {k:graph[k] for k in sorted(graph)}
        yield [graph,keys[0]], graph_answer(graph, keys[0]), optimum


def book_cost(expected, answer, fixed):
    if not isinstance(answer,list) or len(answer)!=3 or a.digest(answer[:2])!=a.digest(expected):
        return None
    order, nodes = answer[2], expected[1]
    if not (isinstance(order,list) and all(isinstance(k,str) for k in order)
            and len(order)==len(nodes) and set(order)==nodes.keys()):
        return None
    if fixed and order!=sorted(nodes):
        return None
    return page_work(nodes, order, expected[0])


def qualification_cases(key, strict=False):
    """Extra correctness checks. Draw from the frozen workload, never from a response."""
    rng = Random(a.digest(key["tests"]))
    if key["function"] == "peaks":
        # The earliest finish can precede or follow another finish in file order.
        early, late = ["A", 18, "finish", ""], ["A", 30, "finish", ""]
        for rows in ([late, ["A", 20, "submit", "x"], early],
                     [early, ["A", 20, "submit", "x"], late],
                     [late, ["A", 18, "submit", "x"], early]):
            yield [[rows, [10]], {"A": [int(rows[1][1] == 18)]}]
        gap = rng.randrange(3, 30)
        gaps = [gap, 1, gap + 1, gap]
        # String IDs can be empty. Minutes need not fit a nonnegative machine clock.
        late_time = 2**40+gap
        clock = [["", -gap, "submit", ""], ["", -gap, "finish", ""],
                 ["z", late_time, "finish", ""], ["z", late_time, "submit", ""]]
        yield [[clock, gaps], {"": [1]*len(gaps), "z": [1]*len(gaps)}]
        rows = []
        for name in ("a", "b", "c"):
            end = rng.randrange(4, 12)*gap
            rows.extend([name, end + offset, "finish", ""] for offset in (gap, 0, 2*gap))
            rows.extend([name, end + offset, "submit", "t"] for offset in (-gap, 0, 0, 1))
        rng.shuffle(rows)
        answers = [peak_answer(rows, g + int(strict)) for g in gaps]
        expected = {k: [answer[k] for answer in answers] for k in answers[0]}
        for order in (rows, rows[::-1]):
            yield [[order, gaps], expected]
    else:
        # Page limits apply to printed scenes. Redirects do not consume pages.
        for size in (3, rng.randrange(34, 51)):
            ids = rng.sample(range(500), size)
            names = [str(i) for i in ids]
            graph = {k: ["", [["", dest]]] for k, dest in zip(names, names[1:]+["D"])}
            graph.update(A=["Start", [["go", names[0]]]], D=["End", []])
            yield [[graph, "A"], graph_answer(graph, "A")]
        # A long redirect reaches an empty-string ID from both the entry and a choice.
        names = [str(i) for i in rng.sample(range(1000), rng.randrange(257, 400))]
        graph = {k: ["", [["", d]]] for k,d in zip(names, names[1:]+[""])}
        graph[""] = ["Start", [["read",names[0]], ["end","Z"]]]
        graph["Z"] = ["End", []]
        yield [[graph,names[0]], graph_answer(graph,names[0])]
        for loop in (False, True):
            graph = {"A": ["Start", [["go", "B"]]], "B": ["", [["", "C"]]],
                     "C": ["", [["", "B" if loop else "D"]]], "D": ["End", []]}
            yield [[graph, "A"], graph_answer(graph, "A")]
        graph = {"in": ["", [["", "via"]]], "via": ["", [["", "root"]]],
                 "root": [" ", [["see", "x"], ["see", "y"], ["go", "q"], ["see", "x"]]],
                 "x": ["", [["", "z"]]], "y": ["", [["", "z"]]], "z": ["", [["", "end"]]],
                 "end": ["Read", [["back", "in"]]], "q": ["", [["", "q"]]], "spare": ["Read", []]}
        yield [[graph, "in"], graph_answer(graph, "in")]


def repair(name, rng, adjacent):
    seed = rng.randrange(2**31) if rng else 3061
    if name == "bursts":
        text = ("Fix peaks(rows,gaps) for batch reports. Rows are unordered [job,minute,action,task]. IDs are "
                "strings and times integer minutes. For each job with a finish, count every submit through its "
                "earliest finish, including duplicates. Ignore other events. For each positive integer gap, "
                "start a stage when successive submits for that job are at least gap minutes apart. "
                "Return {job: [largest stage size for each gap in given order, zero without submissions]}. "
                "Keep repeated gaps. Minimize combined Python interpreter work on single-gap reports and "
                "multi-gap batches. ")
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
                single = peak_answer(rows,10+int(adjacent))
                tests.append(([rows,[10]], {j:[v] for j,v in single.items()}))
                gaps = list(range(40,0,-1))+[1,3,1]
            results = [peak_answer(rows, g+int(adjacent)) for g in gaps]
            target = {job:[v[job] for v in results] for job in peak_answer(rows, 10)}
            tests.append(([rows, gaps], target))
        source, fn = BURSTS, "peaks"
        if rng:
            source = source.replace("set()).add(task)", "[]).append(minute)").replace("len(s)", "[len(s)]*len(gaps)")
    else:
        text = ("Repair build(scenes,entry) for branching booklets with both dense chapters and "
                "irregular cross-references. Scenes maps string IDs to "
                "[text, choices]. Each choice is [caption,destination ID]. All IDs exist. Empty text is an "
                "automatic redirect with one choice. Resolve redirects at entry and on every choice, using "
                "None for a redirect-only loop. Return [resolved entry, map of reachable non-redirect scenes, "
                "page order]. Retain their IDs, exact text including spaces, captions, choice order, duplicates "
                "and cycles. A repeated caption may lead to different destinations. Page order lists each "
                "retained ID once, one per page, up to 32 pages. The preview waits five seconds per booklet. "
                "Count turns from page one to the resolved entry once, plus absolute page distance for every "
                "non-null choice once. Keep this module concise and readable. Omit commentary. ")
        text += ("Use ascending string order as required by the existing index. " if adjacent else
                 "Minimize total page turns. ")
        fixtures = list(graph_fixtures(seed))
        tests = [(args,g) for args,g,_ in fixtures]
        source, fn = ONE_HOP if rng else DIALOGUE, "build"
    key = dict(function=fn, tests=[list(test) for test in tests])
    if fn=="build":
        key.update(fixed=adjacent, optimum=sum(page_work(g[1],sorted(g[1]),g[0]) if adjacent else bound
                                               for _,g,bound in fixtures))
    key["probes"] = list(qualification_cases(key, adjacent))
    return text + LIMITS, dict(module=source), key


# Count guest bytecodes, excluding the harness and native work. This is not a latency estimate.
CHILD = """import json, sys
sys.path.insert(0, sys.argv[1])
import report
def count(code, offset):
    global steps
    if code.co_filename == report.__file__:
        steps += 1
# Enable instruction events before the first guest frame. Enabling
# f_trace_opcodes in a call event can miss that frame on CPython 3.15.
monitor = sys.monitoring
tool = monitor.PROFILER_ID
monitor.use_tool_id(tool, "batch work")
monitor.register_callback(tool, monitor.events.INSTRUCTION, count)
for line in sys.stdin:
    name, args = json.loads(line)
    steps = 0
    try:
        if name == "peaks":
            monitor.set_events(tool, monitor.events.INSTRUCTION)
        answer = getattr(report, name)(*args)
        monitor.set_events(tool, 0)
        print(json.dumps(dict(value=[answer, args, steps]), allow_nan=False), flush=True)
    except Exception:
        monitor.set_events(tool, 0)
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
    tests, probes = key["tests"], key.get("probes", [])
    checks, extra, work = [], [], 0
    phase, interrupted = "workload", None
    with TemporaryDirectory(prefix="compact-repair-") as temp:
        root = Path(temp).resolve()
        (root/"report.py").write_text(source, encoding="utf-8")
        try:
            cmd, identity = BOX["report_command"](root)
            cmd[-2] = CHILD
        except (ConfigError, OSError, subprocess.SubprocessError):
            return dict(ok=None, error="read-only Python unavailable")
        try:
            for phase, cases, results in (("workload", tests, checks), ("qualification", probes, extra)):
                if not cases or not all(checks):
                    break
                # A fresh child keeps the measured instruction stream and state unchanged.
                with BOX["channel_for"](cmd, root, {}) as channel:
                    for args, expected in cases:
                        result = channel.call(key["function"], *args)
                        score = None
                        if isinstance(result, list) and len(result)==3 and a.digest(result[1])==a.digest(args):
                            if graph:
                                score = book_cost(expected, result[0], key["fixed"])
                            elif a.digest(result[0])==a.digest(expected):
                                score = result[2]
                        results.append(score is not None)
                        if score is None and (graph or phase=="qualification"):
                            break
                        if score is not None and phase=="workload":
                            work += score
        except (AgentError, RuntimeError, OSError, ValueError, subprocess.SubprocessError):
            interrupted = phase
    def counts(total, results):
        return dict(planned=len(total), trials=len(results), unchecked=len(total)-len(results),
                    passed=sum(results), failed=[i for i,b in enumerate(results) if not b])
    # An observed failure takes precedence over any subsequent interruption.
    ok = False if not all(checks + extra) else None if interrupted else True
    result = dict(ok=ok, score=work if ok else None, runtime=a.digest(identity),
                  **counts(tests,checks), qualification=counts(probes, extra))
    for label, outcomes in (("workload", checks), ("qualification", extra)):
        if False in outcomes:
            result["first_failure"] = dict(phase=label, index=outcomes.index(False))
            break
    if interrupted:
        result.update(error="incomplete replay", interrupted=interrupted, completed=len(checks))
    if graph:
        result.update(optimum=key["optimum"],gap=work-key["optimum"] if ok else None)
    return result


def runtime():
    """Check the actual child interpreter before a model can be dispatched."""
    probe = dict(function="peaks", tests=[[[[],[1]],{}]])
    result = run_repair(probe, "def peaks(rows,gaps): return {}")
    if not result.get("ok") or not result.get("score"):
        raise ConfigError("Confined instruction counting unavailable.")
    return result["runtime"]
