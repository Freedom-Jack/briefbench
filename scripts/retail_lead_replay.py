"""Replay the fixed units signal on the July development cohort at a chosen lead time."""

from collections import Counter, defaultdict
import csv
from datetime import date, timedelta
import hashlib
from itertools import groupby
import json
import math
from pathlib import Path
import sys


def load(history):
    invoices = defaultdict(Counter)
    last_label = date(2011, 9, 29)
    with history.open() as stream:
        rows = csv.DictReader(stream)
        required = {"timestamp", "invoice_key", "customer_key", "quantity", "unit_price_gbp_1e4", "cancellation"}
        missing = required.difference(rows.fieldnames or [])
        if missing:
            raise ValueError("Retail CSV is missing columns: " + ", ".join(sorted(missing)))
        for row in rows:
            day = date.fromisoformat(row["timestamp"][:10])
            if day > last_label or not row["customer_key"] or row["cancellation"] != "0":
                continue
            units = int(row["quantity"])
            if units > 0 and int(row["unit_price_gbp_1e4"]) > 0:
                invoices[row["customer_key"]][day, row["invoice_key"]] += units
    return {
        customer: sorted((day, invoice, units) for (day, invoice), units in basket.items())
        for customer, basket in invoices.items()
    }


def cohort(history, start, lead):
    issue = start - timedelta(days=lead)
    end = start + timedelta(days=60)
    rows = []
    for purchases in history.values():
        recent = [(d, u) for d, _, u in purchases if 0 <= (issue - d).days < 90]
        if not recent:
            continue
        latest = recent[-1][0]
        r = (issue - latest).days / 90
        f = math.log(len(recent))
        units = sum(u for d, u in recent if d == latest)
        x = [1, r, r * r, max(0, r - 1 / 3), max(0, r - 2 / 3), f, f * f, r * f, math.log1p(units)]
        rows.append((x, int(not any(start <= d < end for d, _, _ in purchases))))
    return rows


def solve(matrix, vector):
    rows = [r + [v] for r, v in zip(matrix, vector, strict=True)]
    size = len(rows)
    for i in range(size):
        pivot = max(range(i, size), key=lambda k: abs(rows[k][i]))
        rows[i], rows[pivot] = rows[pivot], rows[i]
        rows[i] = [v / rows[i][i] for v in rows[i]]
        for j in range(size):
            if j != i:
                factor = rows[j][i]
                rows[j] = [a - factor * b for a, b in zip(rows[j], rows[i], strict=True)]
    return [r[-1] for r in rows]


def predict(training, testing, width):
    columns = list(zip(*(x[:width] for x, _ in training), strict=True))
    center, spread = [0.0], [1.0]
    for values in columns[1:]:
        mean = sum(values) / len(values)
        center.append(mean)
        spread.append(max(0.01, math.sqrt(sum((v - mean) ** 2 for v in values) / len(values))))

    def vector(x):
        return [(v - center[i]) / spread[i] for i, v in enumerate(x[:width])]

    def probability(x):
        score = sum(a * b for a, b in zip(x, weights, strict=True))
        return 1 / (1 + math.exp(-max(-35, min(35, score))))

    data = [(vector(x), y) for x, y in training]
    weights = [0.0] * width
    for _ in range(30):
        gradient = [0.0] + [-b for b in weights[1:]]
        hessian = [[float(i == j and i > 0) for j in range(width)] for i in range(width)]
        for x, y in data:
            p = probability(x)
            for i, v in enumerate(x):
                gradient[i] += v * (y - p)
                curve = p * (1 - p) * v
                for j, u in enumerate(x):
                    hessian[i][j] += curve * u
        step = solve(hessian, gradient)
        weights = [v + max(-3, min(3, change)) for v, change in zip(weights, step, strict=True)]
        if max(map(abs, step)) < 1e-7:
            break
    return [(probability(vector(x)), y) for x, y in testing]


def metrics(rows):
    positives = sum(y for _, y in rows)
    n = hits = 0
    ap = 0.0
    for _, group in groupby(sorted(rows, reverse=True), key=lambda r: r[0]):
        labels = [y for _, y in group]
        n += len(labels)
        hits += sum(labels)
        ap += hits / n * sum(labels) / positives
    return {
        "average_precision": ap,
        "brier": sum((p - y) ** 2 for p, y in rows) / n,
        "log_loss": -sum(math.log(p if y else 1 - p) for p, y in rows) / n,
    }


def replay(history, lead):
    target = date(2011, 8, 1)
    issue = target - timedelta(days=lead)
    training, starts = [], []
    for month in range(2, 8):
        start = date(2011, month, 1)
        if start + timedelta(days=59) <= issue:
            starts.append(start.isoformat())
            training.extend(cohort(history, start, lead))
    testing = cohort(history, target, lead)
    if {y for _, y in training} != {0, 1} or {y for _, y in testing} != {0, 1}:
        raise ValueError(
            "The historical replay needs both returning and nonreturning buyers in training and evaluation."
        )
    return {
        "lead_days": lead,
        "issued": str(issue),
        "training": len(training),
        "training_target_starts": starts,
        "customers": len(testing),
        "nonreturn": sum(y for _, y in testing),
        "recency_frequency": metrics(predict(training, testing, 8)),
        "plus_last_day_units": metrics(predict(training, testing, 9)),
    }


if __name__ == "__main__":
    path = Path(sys.argv[1])
    history = load(path)
    with path.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    print(json.dumps({"history_sha256": sha, "results": [replay(history, lead) for lead in (1, 7)]}, indent=2))
