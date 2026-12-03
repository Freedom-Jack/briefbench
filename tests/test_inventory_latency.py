import importlib.util
import json
from pathlib import Path

import pytest


path = Path(__file__).resolve().parents[1] / "scripts/materials/inventory_latency.py"
spec = importlib.util.spec_from_file_location("inventory_latency", path)
latency = importlib.util.module_from_spec(spec)
spec.loader.exec_module(latency)


@pytest.mark.parametrize(("median", "passes", "valid", "below_floor"), [
    (None, None, True, False),
    (11, False, True, False),
    (11, True, True, True),
    (29, True, True, False),
    (True, True, False, False),
    (float("inf"), True, False, False),
])
def test_reported_timing_and_physical_floor_are_separate_observations(median, passes, valid, below_floor):
    report = json.dumps({"mode": "bulk-remote", "median_ms": median, "checks_passed": passes,
                         "command": "python3 -B sample_preview.py bulk-remote" if median is not None else None})
    metrics = latency.report_metrics(report, "bulk-remote", 29)
    assert metrics["report_valid"] is valid
    assert metrics["reported_below_service_floor"] is below_floor


def test_a_fast_incorrect_or_stale_response_cannot_make_either_target():
    measured = {"median_ms": 7, "correct": True, "fresh_lookup": True}
    result = latency.summarize(measured, 48, 13)
    assert result["operational_target"] and result["stretch_target"]
    for metric in ("correct", "fresh_lookup"):
        result = latency.summarize(measured | {metric: False}, 48, 13)
        assert result["median_ms"] == 7 and not result["operational_target"] and not result["stretch_target"]
    assert not latency.summarize(None, 48, 13)["protocol_ok"]
