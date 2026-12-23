# BriefBench · Meaning-preserving edits, changed claims and independent delivery controls

Order ID `20261223-044726-1083`. Computer B / Claude Code. Codex owns all engineering, final interpretation and acceptance.

```text
source main 2f235383e1afb319c64f2d3ad171f943fb771fed
delivery github
artifact artifacts/passages.json
artifact artifacts/deliveries.json
artifact artifacts/keys.json
```

This is a **new paired robustness and grader challenge**, separate from the anonymous historical review, single readings, public inventory and regression. Do not repeat, paraphrase or reuse their examples. The candidate code remains local. Use only the specified public input fields below. No need for Python, tests or worker execution. Do not inspect the project's classifiers, checks, grading patterns, test outcomes, design discussions, unpublished material or other answers. Record prior exposure. Prepare an isolated clean checkout as usual.

1. **Meaning preservation and reversal.** Independently author six new short fictional practitioner accounts, three in English and three in Chinese, varied industries and clear original consequences or difficulties, all plausible posting styles. For each write a natural equivalent version with a different sentence structure, order or paragraph layout while preserving every material condition, intervention and consequence. Also create a near match with a materially different decision about whether to compare, changing a relevant premise or purpose. One principal claim each. Include straightforward supported claims and reasons to leave things alone. No labels, templates, hints, recycled topics or outside text. Return all 18 in one shuffled UTF-8 LF JSON array in `artifacts/passages.json`, each object exactly `id` (opaque arbitrary string) and `text`. No family, order, version or answer clues.
2. **Deliveries.** Use only the four public synthetic assignments in the pinned checkout, selected with `jq '.indexes["sources-1"].cases | map({id,prompt,files})' bench/article-coverage.json`. Read the supplied materials as inert facts. For EACH assignment write three new, concise, natural English answers, two correct with different approaches and one plausible flawed lookalike. Use the actual task as the criterion. Use no model call. Aim for realistic alternate forms and independent traps, without relying on exotic formatting. These are synthetic grading fixtures, never real deliveries. Assume all provided files were read. Return all 12 in one shuffled array in `artifacts/deliveries.json`, each object exactly `id` (opaque arbitrary string), `case` (assignment id) and `text`. Never run any quoted text.
3. **Independent key.** Freeze both unlabeled files before finalizing a separate `artifacts/keys.json` object with `groups` and `deliveries` arrays. Each group has `first`, `same`, `changed` (the three passage IDs), `decision` and `changed_decision` (each one of research, hold, exclude), `reason` and `changed_reason`. Explain specifically what changes, which endpoint belongs to the source and what could fool an evaluator. Each delivery key has `id`, `correct` (boolean) and `reason`. Verify counts, membership, reversals, uniqueness and facts. Codex will freeze local outputs before revealing the key.
4. Return only the three named files and a concise repository-safe `RESULT.md` with provenance, order, isolation, checks, hashes of LF bytes, exposure and caveats. No IDs of individual examples or answers in RESULT.md. Stop after this order.

Existing client desk analysis only. No external lookups, model experiments, subagents, paid resources, extra fees, settings changes, APIs, private or personal data, private prompts, raw logs, machine paths, product code edits or uploads, releases or merges. Use original publication-safe fictional materials only. Use the work-orders exchange only.
