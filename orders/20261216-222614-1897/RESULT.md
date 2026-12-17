# Offline return · 20261216-222614-1897

**Status · Complete for the available offline environment.**
The two failures below concern applying an older repair to the source
pin. The separate Python 3.14 check was blocked. No real experiment,
account check, product push, installation or release took place.

## Revisions

The original source was `4d7bb0e4910250e09c2532ca22d3b2fd31a86b21`.
The baseline `3e79e87287cf3c333e175206b1af7a18062a2cc8` was verified
as an ancestor and used for inspection only. The Python 3.11 package
was imported from a private copy of the source with locked dependencies.

## Findings

1. All six original coding controls passed. Three pauses contained six
   questions. Six answers cited seven facts, including four references to
   omitted decisions. The [decision audit](artifacts/decision-audit.md)
   gives counts by family, provisional categories and the measurement
   limits. Twelve turns processed 439,182 tokens in 197.776 recorded
   seconds. All nine worker receipts identified the configured model.
   The three requester model observations remain unknown.
2. The [consent patch](artifacts/guards.patch) applies to the clean source
   pin. It changes only `scripts/bench.py`, `tests/test_interactive.py`
   and `docs/bench.md`. A new interactive arm needs an explicit
   `--subscription-only` with `--yes`. The check happens after deciding
   whether work is needed and before readiness. Missing confirmation
   exits 1. Planning, complete reuse and held candidates need no flag.
   Confirmation cannot override an unknown-usage stop or verify billing.
3. Fake tests on both bank presets covered new arms, retries and partial
   reuse. With A1 complete, the unconfirmed variant request left all
   attempts and calls unchanged. An attested request ran only the new arm.
   The partial-reuse test failed under both presets when the gate was
   removed in a disposable copy.
4. Synthetic two- and three-pool checks included reversed approval
   orders. They covered exact reconstruction, write-free preview,
   declined freeze, separate snapshots, retention of previous rules,
   local edits, approval after a baseline change and altered evidence.
   Invalid versions, ambiguous headings, duplicate rules, linked records
   and increments above 150 lines were rejected in the tested cases.

## Verification and limits

The [verification record](artifacts/verification.csv) lists 35 groups.
32 passed, two older-patch compatibility checks failed and one was blocked.

- On the source with patch v1, 162 focused checks passed. The Python
  3.11 offline suite passed 1,048 tests, skipped two Windows checks and
  deselected ten live tests. The submitted v2 adds one parametrized
  partial-reuse test only. Its interactive file passed all 46 tests.
  Production code and documentation were identical in both versions.
- There was no sealed Python 3.14 environment for this pin. No setup
  or repeated full run was attempted. The tests did not simulate every
  possible change during execution. Original ledger, manifest and package
  tampering are covered in the existing suite. Live model propagation,
  account state and per-turn allowance readings remain unverified.
- The previous repair from order `20261216-183747-1566` conflicts in
  four hunks of `tests/test_article_exchange.py`. Its eight other files
  plus this patch exceed the line limit by eight. This patch alone brings
  the pin to exactly 20,625 lines. Keep the earlier fixes on their own
  revision and adapt the gate to the current parser. The combined
  disposable tree was never executed.

The previously reported extra-usage discrepancy remains open.
No further coding control, first-response attempt or adoption is authorized
by this return.
