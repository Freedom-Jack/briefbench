# Findings: research handoff delta (a1b0314 over 428abe4)

All checks ran offline, each in a fresh private home, using synthetic materials only. No model calls were made.

1. **The targeted suite still fails one test.**
   - Test: `tests/test_autonomy.py::test_check_the_goal_when_prose_mentions_an_output_without_rewarding_its_presence` (line 198, `assert not ['1']`).
   - The delta changes `admission.py`, but the proxy check still flags "whether the agent provides evidence" for inspection instead of holding it.
   - Reproduce: `uv run --locked pytest tests/test_autonomy.py -k presence` on a1b0314.

2. **The seal's first refusal is misleading.**
   - Observation: a complete reading with one unassigned passage is refused with "Seal one complete independent reading before adding history, task routes or earlier findings." That is the same message given for an `initial` key or a panel field. The real cause, the unassigned passage, is not named.
   - Once the passage was listed under `remaining` with a reason, both readings sealed.
   - Reproduce: seal a reading with one passage start missing from both the claims and `remaining`.

3. **A duplicated claim seals without objection.**
   - Observation: two identical claims on the same quote sealed with exit 0.
   - Nothing in the seal output flags the duplicate. A duplicate is usually a reading error, so it should at least be noted.

4. **Skip reasons are stored but not compared.**
   - The stored record keeps every skip reason.
   - The `initial`/`independent` comparison reports only claim changes (retained [1, 2], added [3]) and spans that diverged (2). A reading that skips a passage for a different reason is never reported as a difference.

5. **Changed original: the refusal depends on the edit.**
   - When the replacement word changed length, every later offset moved. The refusal then named the claim's outcome offset ("needs an exact outcome") rather than the changed original.
   - With a same-length edit, the messages are correct:
     - initial reading: "Reconcile against an earlier saved reading of the same complete original.";
     - independent reading only: "Compare independent readings of the same complete original.".

6. **Gap locks are bound to the version.**
   - The same N1 reading file gives gap lock `12b471bd…` on a1b0314 and `f2e4aff7…` on 428abe4.
   - A bank frozen on the prior tree must be rebound before it can be reused, and the rebind itself carries no check that the panel still fits (see the first order's rebind finding).

7. **The blind path and the workflow path held under every attack tried.**
   - **Blind path:**
     - **Refused, as they should be:** swapped vote files, the same reader in both groups, a ticket in the wrong file, a missing ticket, replacement products, costs, a stop flag, labels, a foreign lock and foreign evidence, an altered job and an altered receipt.
     - **Accepted, as they should be:** vote maps in order and a merged map. Both regraded 7 products with 0 incremental calls, kept "stop for harm" and unknown cost visible, and noted "original record contains harm".
     - **Adverse reading:** 1 missed control, which gave "review the scoring check".
   - **Workflow path:**
     - A bundle with an omitted factor, a contradictory event or a failed event never certified. It reported activation as unknown or failed, with no gains.
     - Every bundle conclusion reads "The combined workflow only. No attribution to individual parts."
     - **Refused, as they should be:** altered usage, a duplicate run, unsupported or extra changes, a replaced or prepended system base, unsorted tools, and permissions widened without a cited part.
