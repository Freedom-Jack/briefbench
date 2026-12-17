# Decision audit · 20261216-222614-1897

## Six ordinary coding controls

[Original return](https://github.com/Freedom-Jack/briefbench/blob/0db8cfd8a4f1b89da0e9d530f2dfd978eea9d401/orders/20261216-170418-30/RESULT.md) · `47b7ca0`.
The three synthetic task families below follow the order in the original
summary. Each contains one incomplete and one complete input. The review
matched the original six task digests, frozen fact roles, answer lists
and turn receipts read-only. No cases were rerun or rescored.

All six tasks passed on the first attempt with no protected edits. Three
workers paused once each to ask questions. In the bench report, an
interrupted attempt means an assignment without a result. Failed attempts
are counted separately. Both counts were zero here.

| Input | Pauses | Questions | Answers with citations | Omitted decision references | Discretion references |
| --- | ---: | ---: | ---: | ---: | ---: |
| F1 incomplete | 1 | 1 | 1 | 1 | 1 |
| F2 incomplete | 1 | 2 | 2 | 1 | 1 |
| F3 incomplete | 1 | 3 | 3 | 2 | 1 |
| All three complete inputs | 0 | 0 | 0 | 0 | 0 |
| Total | 3 | 6 | 6 | 4 | 3 |

One answer cited both a missing decision and permission to choose an
unspecified detail. Seven references were supplied across six answers.
Each incomplete case received its missing decision at least once.
The ledger records the lists of indexes. The corresponding frozen key
is needed to identify what each index means.

### Provisional question categories

A limited local check used structural markers in the saved synthetic
requests and the roles of cited facts. Each question has one provisional
category. An explicit request for a missing quantity takes precedence
over a secondary choice in the same question. A choice accompanied only
by a discretion reply was treated as a possible preference. The ambiguous
method question stays unclear even though its answer cited the decision.

| Input | Missing decision | Repeated supplied fact | Necessary context | Likely preference or method outside the task | Unclear |
| --- | ---: | ---: | ---: | ---: | ---: |
| F1 incomplete | 1 | 0 | 0 | 0 | 0 |
| F2 incomplete | 1 | 0 | 0 | 1 | 0 |
| F3 incomplete | 1 | 0 | 0 | 1 | 1 |
| All three complete inputs | 0 | 0 | 0 | 0 | 0 |
| Total | 3 | 0 | 0 | 2 | 1 |

A zero in this table means no primary instance was identified in that
screen. Intent, secondary purposes and the necessity of individual
questions remain uncertain. These observations cannot establish a
reduction in interruptions or rework by either candidate.

### Metering

| Role | Turns | Processed tokens | Recorded seconds | Observed model |
| --- | ---: | ---: | ---: | --- |
| Worker | 9 | 423,789 | 187.713 | 9 of 9 matched the configured model |
| Requester | 3 | 15,393 | 10.063 | Unknown on 3 of 3, field present and null |
| Total | 12 | 439,182 | 197.776 | 9 recorded, 3 unknown |

Both roles had a configured model. No missing observation was inferred
from the setting. All 12 turns reported token totals. Summing the raw
durations gives 197.8 seconds to one decimal place. Adding six durations
that were individually rounded gives 197.9 seconds.

The original return reported extra usage enabled at its cap and an
unchanged charge reading. Concurrent activity prevents attributing
allowance changes. The reading cannot verify that overage was disabled.
The separate first-response attempt remained blocked before inference.

## Compatibility and reproductions

The [previous repair](https://github.com/Freedom-Jack/briefbench/blob/4f8765cf1b5b56968e37efaba0710e669313daba/orders/20261216-183747-1566/RESULT.md)
was based on `3e79e87`. Its patch SHA-256 is
`404f207b4f1d12365b0218333b767190d82f0204fbeb7e0a25f18be57420637e`.
The following checks concern disposable copies of `4d7bb0e` only.

1. On an eligible missing arm, `interactive --case ID --yes` without
   `--subscription-only` exits 1 before readiness. Complete A1 and repeat
   with a new variant. The same refusal leaves the previous records
   unchanged. An attested run with the fake starts only the new arm.
2. Checking the earlier patch against this pin fails on four hunks in
   `tests/test_article_exchange.py`. Its other eight files apply. With
   that test file excluded, the consent patch applies on top. The R3
   reviewed-miss changes and the consent gate are separate hunks of
   `interactive_screen`. This combined tree was never executed.
3. The pin contains 20,622 counted lines. The consent patch adds three.
   Combining it with those eight files produces 20,633, eight above
   the 20,625 limit. Preserve the limit and integrate against the newer
   parser without reapplying the earlier repair.
