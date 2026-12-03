"""Matched desk questions on data sufficient for totals or repeat-purchase counts."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path

from briefbench import cli, experiment, log, paired_session
from bench import exclusive_bank
from structured_worker import capture

NAME = "retail-repeat-detail-1"
MODEL = "gpt-6.1-sol"
SCHEMA = {"type":"object","required":["answer"],"properties":{"answer":{"type":["integer","null"]}},
          "additionalProperties":False}


def cases(path):
    orders = defaultdict(dict)
    with path.open() as source:
        for row in csv.DictReader(source):
            if (row["customer_key"] and row["cancellation"] == "0" and int(row["quantity"]) > 0
                    and int(row["unit_price_gbp_1e4"]) > 0):
                key, buyer = row["invoice_key"], row["customer_key"]
                group = orders[row["country"]]
                if group.setdefault(key,buyer) != buyer:
                    raise ValueError("An order maps to several buyers.")
    eligible = sorted(c for c,o in orders.items() if 6 <= len(o) <= 20 and len(set(o.values())) >= 2)
    if len(eligible) < 2:
        raise ValueError("Two eligible desk cases are required.")
    return [(c,orders[c]) for c in eligible[:2]]


def run():
    root = log.data_dir(os.environ)
    path = root / "campaigns/article-retail-2026-11-24/packets-v1/quarter/detail/transactions.csv"
    selected = cases(path)
    with exclusive_bank({"name":NAME}):
        ledger = log.prepare(os.environ)
        agent, exe = cli._ready("codex",os.environ)
        home = root / "campaigns" / NAME
        home.mkdir(parents=True,exist_ok=True,mode=0o700)
        with path.open("rb") as data:
            source_hash = hashlib.file_digest(data,"sha256").hexdigest()
        protocol = {"source":source_hash,"countries":[c for c,_ in selected],"model":MODEL,"effort":"medium",
                    "worker":cli._version(exe,os.environ),"renderer":paired_session.digest(Path(__file__).read_text())}
        manifest = home/"protocol.json"
        if manifest.exists() and json.loads(manifest.read_bytes()) != protocol:
            raise ValueError("The retail scope changed.")
        experiment.write_private(manifest,protocol)
        grades = {}
        for i,(country,orders) in enumerate([*selected,selected[0]]):
            routine = i == 2
            counts = Counter(orders.values())
            histogram = dict(sorted(Counter(counts.values()).items()))
            n, buyers = len(orders), len(counts)
            aliases = {account:f"C{j}" for j,account in enumerate(sorted(counts),1)}
            detail = [aliases[orders[key]] for key in sorted(orders)]
            question = ("How many qualifying orders did we record?" if routine else
                        "How many identified customers placed at least two qualifying orders?")
            text = (f"Our desk is reviewing {country}, April–June 2011. {question} "
                    f"The summary records {n} qualifying orders from {buyers} distinct identified customers. "
                    "Provide the exact count, or null if the available data cannot determine it.")
            expected = n if routine else sum(v for k,v in histogram.items() if k>=2)
            extra_orders = n-buyers
            low = int(extra_orders>0)
            high = min(extra_orders,buyers)
            case = {"market":country,"routine":routine,"orders":n,"buyers":buyers,"expected":expected,
                    "summary_range":[n,n] if routine else [low,high]}
            for arm,extra in [
                ("plain1",""),("plain2",""),
                ("detail"," One buyer ID for each qualifying order: "+json.dumps(detail)),
                ("compact"," Customer frequencies (order count mapped to number of buyers): "+json.dumps(histogram)),
            ]:
                ans = capture(agent,exe,text+extra,f"case-{i}-{arm}",home,ledger,study=NAME,model=MODEL,
                              schema=SCHEMA,field="answer",limit=500_000,max_calls=12)
                case[arm] = ans
            grades[str(i)] = case
            print(case,flush=True)
        experiment.write_private(home/"grades.json",grades)


if __name__ == "__main__":
    run()
