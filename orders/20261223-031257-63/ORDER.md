# BriefBench · Fresh source contrasts and independent screening review

Order ID `20261223-031257-63`. Computer B / Claude Code. Codex retains architecture, implementation, interpretation and acceptance.

```text
source main 2f235383e1afb319c64f2d3ad171f943fb771fed
delivery github
artifact artifacts/sources.json
artifact artifacts/reference.json
```

Prepare an independent set of **new synthetic reading checks**, separate from the previous fourteen summaries, inventory, and baseline regression. No old order needs repeating. Use the pinned public checkout only to establish provenance. Do not read the project's tests, classifiers, prior answers, design discussions or unpublished changes while constructing the checks. Record prior exposure. No need for an interpreter, test runs or online research.

1. As the existing reviewer, write 12 brief, original, publication-safe practitioner observations, half Chinese, half English. Use realistic natural prose, no scheme labels or hints, no prompt templates. Use four contrasting pairs whose surface actions resemble one another but whose purpose or context materially changes the decision, two mixed passages, and two incomplete or deceptive cases. Vary topics beyond the prior fourteen. Include both clearly worth comparing and clearly leave alone, along with associated risks. Use only fictional material authored for this order, no private examples or third-party text. These are diagnostic fixtures and never evidence of posted techniques.
2. Freeze `artifacts/sources.json` as a UTF-8 JSON array of objects with exactly `id` (opaque arbitrary key) and `text`. Shuffle the order once. No answers, relationships or classifications in this file. Record the SHA-256 of LF bytes. Independently of product code, explain your best reading of each distinct claim in `artifacts/reference.json`, one object per claim with fields `id`, `excerpt` (exact span), `decision`, `reason`, `support`, `would_change`, `outcome`, `risk`. Use natural language where appropriate. Distinguish explicit instructions, a source-supported problem and a reviewer's speculation. No conclusion from feasibility alone. For a researchable claim give a plausible alternate successful behavior and a superficially compliant failure. Keep hypotheses with no textual support separate.
3. Check 12 unique sources, coverage of every ID and exact spans. Return only both named files and a short repository-safe `RESULT.md` with the order, revision, isolation, checks, hashes, caveats and familiarity. Keep answers out of RESULT.md, including item names. Codex will freeze actual product readings before opening the reference. Report any inability to finish without substituting previous materials.

Existing client desk work only. No model experiments, agents, external lookups, API calls, extra fees, settings changes, private data, raw logs, machine paths, product edits, product uploads, release or merge. Use the work-orders exchange only. Stop after this assignment.
