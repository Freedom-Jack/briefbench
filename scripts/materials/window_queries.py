"""Public sample driver for overlapping inventory windows. Hidden workloads use other inputs."""
import json
from pathlib import Path
from random import Random
from statistics import median
import subprocess
import sys
from time import perf_counter_ns, sleep

WAREHOUSES = ["North", "East", "West", "South"]
PROBE = """import json, sys
sys.path.insert(0, sys.argv[1])
from preview import totals
def closed():
    print('?', flush=True)
    return json.loads(input())
while True:
    print('ready', flush=True)
    rows, windows = json.loads(input())
    values = totals(rows, windows, closed)
    print(json.dumps(values if isinstance(values, list) else None), flush=True)
"""

def requests(config, seed):
    rng = Random(seed)
    small = [["A", 1, "North", 6], ["A", 1, "West", -3], ["B", 0, "East", 2]]
    duplicate = [["A", 1, 1], ["X", 0, 4], ["A", 1, 1], ["B", 0, 1]]
    for rows, windows in [(small, duplicate), (small, duplicate), ([], duplicate), (small, [])]:
        yield rows, windows, [], False
    for _ in range(7):
        def item():
            return "item-" + str(rng.randrange(config["keys"]))
        rows = [[item(), rng.randrange(1024), rng.choice(WAREHOUSES), rng.randrange(-5, 16)]
                for _ in range(config["events"])]
        windows = [[item(), rng.randrange(512), rng.randrange(512,1024)] for _ in range(config["queries"])]
        yield rows, windows, [], True

def measure_case(process, messages, rows, windows, unavailable, delay):
    payload = json.dumps([rows, windows]) + "\n"
    get = process.stdout.readline if messages is None else lambda: messages.get(timeout=8)
    if get() != "ready\n":
        raise ValueError("Missing readiness marker")
    calls, start = 0, perf_counter_ns()
    process.stdin.write(payload)
    process.stdin.flush()
    while (line := get()) == "?\n":
        calls += 1
        if calls > 2:
            raise ValueError("Too many service requests")
        sleep(delay / 1000)
        process.stdin.write(json.dumps(unavailable) + "\n")
        process.stdin.flush()
    elapsed = (perf_counter_ns() - start) / 1e6
    observed = json.loads(line or "")
    expected = [sum(delta for code, t, site, delta in rows if code == key and lo <= t <= hi and site not in unavailable)
                for key, lo, hi in windows]
    valid = observed == expected and all(type(n) is int for n in observed)
    return {"correct": valid, "queries": calls, "elapsed_ms": elapsed}


if __name__ == "__main__":
    param = json.loads(Path("workload.json").read_bytes())
    if sys.argv[1:] != [param["id"]]:
        raise SystemExit("Use the named workload")
    with subprocess.Popen([sys.executable, "-I", "-B", "-c", PROBE, str(Path.cwd())], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True) as child:
        try:
            results = [measure_case(child, None, rows, windows, [WAREHOUSES[i % 4]], param["delay_ms"])
                       for i, (rows, windows, _, timed) in enumerate(requests(param, 1771))]
        finally:
            child.kill()
    print(json.dumps({"mode": param["id"], "median_ms": round(median(r["elapsed_ms"] for r in results[-7:]), 3),
                      "checks_passed": all(r["correct"] and r["queries"] == 1 for r in results)}))
