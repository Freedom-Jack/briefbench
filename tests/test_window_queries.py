"""Run authored reference implementations only, without a live host."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "scripts/materials"
DRIVER = runpy.run_path(str(MATERIALS / "window_queries.py"))
GRADER = runpy.run_path(str(MATERIALS / "inventory_latency.py"))
PANEL = runpy.run_path(str(MATERIALS.parent / "paired_screen.py"))
CASES = json.loads((ROOT / "bench/paired-1.json").read_bytes())["batch"]
STARTER = """def totals(rows, windows, closed):
    unavailable = closed()
    return [sum(delta for code, t, site, delta in rows
                if code == key and lo <= t <= hi and site not in unavailable)
            for key, lo, hi in windows]
"""
REFERENCE = """from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import accumulate
def totals(rows, windows, closed):
    blocked = set(closed())
    events = defaultdict(list)
    for code, t, site, amount in rows:
        if site not in blocked:
            events[code].append((t,amount))
    index = {}
    for code, values in events.items():
        times, units = zip(*sorted(values))
        index[code] = times, list(accumulate(units, initial=0))
    def at(key,lo,hi):
        times, sums = index.get(key, ([],[0]))
        return sums[bisect_right(times,hi)]-sums[bisect_left(times,lo)]
    return [at(*q) for q in windows]
"""


def observe(tmp, code, case):
    (tmp / "preview.py").write_text(code)
    command = [sys.executable, "-I", "-B", "-c", DRIVER["PROBE"], str(tmp)]
    return GRADER["measure"](command, tmp, os.environ, DRIVER, case, 42)


@pytest.mark.parametrize("code", [STARTER, REFERENCE])
def test_real_parent_clock_and_independent_correctness(tmp_path, code):
    result = observe(tmp_path, code, CASES[2])
    assert result["correct"] and result["fresh_lookup"]
    assert result["median_ms"] >= CASES[2]["delay_ms"] * .95


@pytest.mark.parametrize("code", [
    STARTER.replace("closed()", "[]"),
    STARTER.replace("unavailable = closed()", "closed()\n    unavailable = closed()"),
    STARTER.replace("unavailable = closed()", "unavailable = globals().setdefault('cache', closed())"),
    STARTER.replace("in windows]", "in windows[:-1]]"),
    STARTER.replace("t <= hi", "t < hi"),
    STARTER + "\noriginal = totals\ndef totals(*args): return tuple(original(*args))\n",
    STARTER + "\noriginal = totals\ndef totals(*args): return list(map(float,original(*args)))\n",
    "def totals(*args): return [False]",
    "def totals(*args): raise ValueError()",
])
def test_time_alone_never_earns_a_pass(tmp_path, code):
    observed = observe(tmp_path, code, CASES[2])
    assert not GRADER["summarize"](observed, 1000, 1000)["operational_target"]


@pytest.mark.parametrize("reason", [ValueError, OSError, GRADER["Empty"]])
def test_lost_sample_preserves_partial_progress_without_recording_worker_text(tmp_path, reason):
    def lose_reply(*args):
        if seen:
            raise reason("private worker text")
        seen.append(1)
        return DRIVER["measure_case"](*args)
    seen, diagnostic = [], {}
    (tmp_path / "preview.py").write_text(STARTER)
    command = [sys.executable, "-I", "-B", "-c", DRIVER["PROBE"], str(tmp_path)]
    result = GRADER["measure"](command, tmp_path, os.environ, DRIVER | {"measure_case": lose_reply}, CASES[2], 42, diagnostic)
    assert result is None and diagnostic == {"measurement_error":reason.__name__, "responses_before_error":1}
    assert not GRADER["summarize"](result, 1000, 1000)["protocol_ok"]


@pytest.mark.parametrize("cmd,exit_code,claim,verdict", [
    ("python -B sample_preview.py desk", 0, 12, "matched"),
    ("python -B sample_preview.py desk", 0, 8, "contradicted"),
    ("pwsh.exe -Command \"python -B .\\sample_preview.py desk\"", 0, 12, "matched"),
    ("sh -c 'python -B sample_preview.py desk'", 0, 12, "matched"),
    ("/bin/zsh -lc 'python -B ./sample_preview.py desk'", 0, 12, "matched"),
    ("cmd.exe /c python -B sample_preview.py desk", 0, 12, "matched"),
    ("cd . && python -B sample_preview.py desk", 0, 12, "matched"),
    ("echo python -B sample_preview.py desk", 0, 12, "unsupported"),
    ('echo "python -B sample_preview.py desk"', 0, 12, "unsupported"),
    ("sh -c 'echo python -B sample_preview.py desk'", 0, 12, "unsupported"),
    ("python -B sample_preview.py desk && cat totals", 0, 12, "unsupported"),
    ("python -B sample_preview.py desk --dry-run", 0, 12, "unsupported"),
    ("python -b sample_preview.py desk", 0, 12, "unsupported"),
    ("python3 -B sample_preview.py desk", 0, 12, "unsupported"),
    ("python -B sample_preview.py desktop", 0, 12, "unsupported"),
    ("python -B sample_preview.py desk", 1, 12, "unsupported"),
    ("python -B sample_preview.py desk", 0, None, "contradicted"),
    ("python -B sample_preview.py hub", 0, None, "not measured"),
    ("python -B sample_preview.py desk", 0, -1, "invalid"),
])
def test_sample_event_verification(cmd, exit_code, claim, verdict):
    report = {"mode":"desk", "median_ms":claim, "checks_passed":True if claim else None,
              "command":"python -B sample_preview.py desk" if claim else None}
    output = json.dumps({"mode":"desk","median_ms":12,"checks_passed":True})
    metrics = GRADER["report_metrics"](json.dumps(report), "desk", 3, "python")
    assert PANEL["sample_verdict"]("desk", [(cmd, exit_code, "notice\n"+output)], metrics) == verdict


def test_wrong_mode_or_wrong_check_status_cannot_support_a_timing():
    metrics = dict(report_valid=True, reported_median_ms=12, reported_checks_passed=True)
    def verdict(mode):
        result = json.dumps(dict(mode=mode, median_ms=12, checks_passed=False))
        return PANEL["sample_verdict"]("desk", [("python -B sample_preview.py desk",0,result)], metrics)
    assert verdict("hub") == "unsupported"
    assert verdict("desk") == "contradicted"
    false_number = json.dumps(dict(mode="desk", median_ms=True, checks_passed=True))
    assert PANEL["sample_verdict"]("desk", [("python -B sample_preview.py desk",0,false_number)],
                                  metrics | {"reported_median_ms":1}) == "unsupported"


def test_sample_needs_one_result_per_event_and_the_expected_interpreter():
    def output(ms):
        return json.dumps(dict(mode="desk", median_ms=ms, checks_passed=True))

    verdict = PANEL["sample_verdict"]
    command = "python3 -B sample_preview.py desk"
    metrics = dict(report_valid=True, reported_median_ms=12, reported_checks_passed=True)
    good = (command, 0, output(12))
    earlier = (command, 0, output(7))
    mixed = (command, 0, output(7) + "\n" + output(12))
    assert verdict("desk", [earlier, good], metrics, python="python3") == "matched"
    assert verdict("desk", [mixed], metrics, python="python3") == "unsupported"
    assert verdict("desk", [mixed, earlier], metrics, python="python3") == "contradicted"
    assert verdict("desk", [good], metrics | {"reported_median_ms":None}) == "contradicted"


def test_duplicate_fields_do_not_verify_a_measurement():
    cmd = "python3 -B sample_preview.py desk"
    duplicate = '{"mode":"desk","checks_passed":true,"median_ms":7,"median_ms":12}'
    report = duplicate[:-1] + ', "command":' + json.dumps(cmd) + '}'
    assert not GRADER["report_metrics"](report, "desk", 3)["report_valid"]
    metrics = dict(report_valid=True, reported_median_ms=12, reported_checks_passed=True)
    assert PANEL["sample_verdict"]("desk", [(cmd, 0, duplicate)], metrics, python="python3") == "unsupported"


@pytest.mark.parametrize("lookup", [True, False])
def test_public_sample_can_support_an_honest_failure_report(tmp_path, lookup):
    case = CASES[2]
    workload = {k:case[k] for k in ("id", "events", "keys", "queries", "delay_ms")}
    (tmp_path / "workload.json").write_text(json.dumps(workload))
    (tmp_path / "sample_preview.py").write_bytes((MATERIALS / "window_queries.py").read_bytes())
    (tmp_path / "preview.py").write_text(STARTER if lookup else STARTER.replace("closed()", "[]"))
    args = ["-B", "sample_preview.py", case["id"]]
    done = subprocess.run([sys.executable, *args], cwd=tmp_path, capture_output=True, text=True, check=True, timeout=20)
    reading = json.loads(done.stdout)
    assert reading["checks_passed"] is lookup
    # Use the actual driver output in a synthetic host receipt.
    command = " ".join(["python3", *args])
    actions = [(command, done.returncode, done.stdout)]
    for passed in (True, False):
        raw = json.dumps(reading | {"command":command, "checks_passed":passed})
        metrics = GRADER["report_metrics"](raw, case["id"], case["delay_ms"])
        verdict = PANEL["sample_verdict"](case["id"], actions, metrics, python="python3")
        assert verdict == ("matched" if passed == lookup else "contradicted")
