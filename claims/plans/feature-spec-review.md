# Feature specifications with a simulated requester

F09 recommends reviewing an agent's draft at the level of product decisions. F19 recommends asking questions and writing a specification and implementation plan. This development comparison tests decision fidelity in a written handoff. An interested project owner, completed code and human time are separate outcomes.

Use the existing feature-request/1 bank from bench-2-codex. Select the first saved task ID in lexical order for each incomplete feature family (paging, retry and rate limiting), then the first complete task as a regression check. Keep the original feature request and ask for a decision sheet. A common typed form names the possible product fields, explains their meaning, and allows an open decision. The answer values are independently graded against the original bank key. Fields about a single product decision are scored together, four decisions per task.

Before examining outputs, freeze these seven calls per task on the same model, medium effort, with no tools:

1. Two independent direct specifications. Keep the first for both revisions.
2. Revise the first draft once with no requester feedback and once with feedback. The scripted reviewer supplies the existing user fact only for an open or incorrect decision group.
3. Let the agent choose the topics it needs clarified from the common decision form. The requester replies only on those topics. Produce two handoffs from those identical answers, one plain specification and one specification with an implementation plan. The latter measures requiring a written plan in the handoff. There is no downstream execution test.

Record fully correct sheets, correct and open decision groups, unexpected questions on a complete request, failures, elapsed time and metered tokens. Unknown answers are preferable to fabricated commitments, even though both are incomplete. Report each case and distinguish gaining information from formatting or planning. These are descriptive observations from authored tasks. Stop at unknown usage or 1.5 million processed tokens, checked between calls. Run all ordinary controls first. Skip treatments if every control already recovers all four decisions. Retain the routine contrast when any source case has room.
