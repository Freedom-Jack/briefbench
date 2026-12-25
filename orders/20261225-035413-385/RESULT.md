# RESULT — Filtering on unseen sources and one offline regression

Order 20261225-035413-385, executed by Computer B on pinned revision 476fb6749c6bbd202a41ca6778e3d3d56f1910ac (tree ff4b8eaa4ec605b73c8525fa623300797144934f), verified clean before and after. Packaging finished 2026-12-25T04:51:21Z.

## Outcome
- **Regression (one run, not repeated):** 1,939 passed, 2 skipped (Windows-only share-mode checks), 10 deselected (live tests), 0 failed, exit 0, 19 min 51 s on CPython 3.15.3, uv 0.14.0, pytest 9.2.0, offline. tests/test_filtering.py (16 cases) and tests/test_filter_review.py (3 cases) are inferred to have passed: the -q output has no per-test names, but there were no failures and both skips were in another file. See artifacts/regression.json.
- **Articles:** all 24 sources read in full, one reading each. Each first reading was sealed before any history or outside lookup, and each final reading was summarised against its seal pin. Zero model calls, no experiments. B03's live page returned 404, so one public web-archive copy of the same URL was read.
- **Blind bundle:** built with the pinned candidate's own bundle function. 24 of 24 entries present, none missing. Fingerprint 7db082d12ec208a2ec5e0205f0daecd62fb04d251d3a4148f40a3be819237b08. Commitment 9c1f9e93…102bd; sampling protocol SHA-256 0fb017d170d7bd5b8d5e14d9f0c9786a53542c9c6e9d80c74fde503fcf6c325d recorded. The reference was not sought.
- **Decisions:** 99 picks. 27 were shortlisted at first reading. The final readings stopped 86, recorded 7 as task or new, and left 6 open; 26 picks carry findings. 9 outside lookups (6 succeeded), at most two per article, plus 21 local history previews.

## Product findings (separate from engineering)
Open checks for Computer A:
- **A10 pick 1:** remove conflicting instructions rather than add exceptions. Only one vendor guide supports it, with unquantified reports.
- **A10 pick 2:** ask for every relevant item with reasons and let the person choose. No evidence beyond the author.
- **A11 pick 1:** put long documents before the question. The vendor's current page keeps an "up to 30 percent" figure with no published method.
- **B07 pick 1:** permit "I don't know". The project report cites a coding-agent study where wording moved correct abstention from 36.5% to 88.5%.
- **A03 pick 1:** unresolved. The forum's reported output looks like the solve-first prompt's format, contradicting the mentor's account.
- **A08 pick 6:** the emotional-appeal line was not investigated.

Everything else stopped, mostly for one of these reasons:
- it repeats a local record: personas, goal or specification first, step-by-step prompting, worked-reasoning examples, fresh-session review;
- it is a workflow or product feature outside prompt text;
- it is personal learning, which is outside the bench.

Nothing found here justifies proposing an experiment.

## Engineering findings
- The workflow ran end to end on 24 unseen sources with no model calls, and the bundle accepted every reading.
- The shortlist-type error message is generic and does not say integers are required.
- The offset format for repeated quotes is only in the code.
- PDF passages split at line breaks.
- History preview recall is weak: it missed the expert-persona record for B02 and the report's chain-of-thought rows for B04. Both were found by reading the pinned checkout directly.

## Counterevidence and limits
- One reader, one pass, and no second rater.
- "Repeat" stops compare across domains.
- Many sources and some outside evidence date from 2022–2024.
- The roster was weighted towards marketing and institutional pages, so it cannot show recall on rich sources.
- Per-article times are host clock windows, not human reading time.

Details are in artifacts/limits.md.

## Incomplete or unknown
- The executor's own token use and cost are unknown (null).
- A03's source prompt is unverified, because both mirror lookups failed.
- A08 pick 6 is unexamined.
- No other order item is missing.

## Usage
Experimental usage was zero: 0 model calls and 0 tokens. The offline suite used stand-in scripts only. Host effort is reported separately in artifacts/effort.json.
