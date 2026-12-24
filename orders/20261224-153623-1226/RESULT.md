# Result · 20261224-153623-1226 · Retest article decisions, costs and mixed verdicts

| | |
|---|---|
| Executor | Computer B |
| Candidate | `8f0ef2b6f3949298e4ce13917ee33e3b414161a3` |
| Tree | `ba7c1b6d53070c772165a9b3d8f7578af154ad29` |
| Parent | `1c0203d3a1d74948d6ea86b05f8a2a7b6bc3f472` |
| Source main | `2f235383e1afb319c64f2d3ad171f943fb771fed` |
| Status | **Complete, with 1 targeted failure.** No blockers. |

**Usage.** Real usage is 0 model calls, 0 tokens, 0 plan readings and 0 accounts. Simulated usage is 10 private stand-in calls and 20 supplied products, with 0 new generations. Stand-in usage inside the targeted suite is not metered: null.

## Acceptance evidence

- **Identity.**
  - All four bundles verified with the expected heads: 428abe4, a1b0314, 1c0203d (tree 791e4fe) and 8f0ef2b.
  - The candidate's tree and parent match, and the checkout is clean.
  - Environment: CPython 3.15.3, uv 0.14.0, pytest 9.2.0, macOS arm64, offline.
- **Targeted run** (11 files, once): **197 passed, 1 failed, 0 skipped**, exit 1, 139.81 s.
  - First failure: `tests/test_autonomy.py:188`. The test expects `overlap`, but the section-count guard fires first: `Account for one section of related material at a time.`
  - Isolated once on the unchanged revision with a new temporary folder: same result, 0.51 s.
  - The overlap guard itself works on a 2-section case.
- **CLI probes.**
  - 42 fresh private homes outside Git, with plans and pins regenerated on this revision. Old protocol locks were kept separate; S2's gap lock was regenerated.
  - No approval was given.
- **Fresh challenge.** S3 is synthetic, 416 words, finance-reporting units. It was sealed before reading the diff: rule `be8cfe2e`, source `9d1d3aed`, predictions `7a9aaf44`.
  - Natural evidence is MISSING, because no unfamiliar complete public source was available offline.
  - Reason to proceed: claim A has a directly verifiable total.
  - Reason to stop or reuse: G is covered by existing records, and E and F are source nulls.
  - 8 of 9 predictions were met (5 fully, 3 partly). Missed: B was deferred instead of priced on its own.
- **Prior credit.** The previous retest (verified 6e295ac) owns its 1,890 passes, 2 skips, 10 live exclusions and calibrations. These were not repeated.

## Results by item

### 1 · Picks and fit

**R1 fixed.**
- A broken decision now marks only its pick `invalid` ("correct the decision before pricing").
- The sibling still prepares and previews: controls 4 A1, 16 calls, 720k tokens, next reserve 180k.
- The broken pick's controls are refused by name.
- A pick not in the reading still refuses the whole command.

**Endpoints are keyed by the exact measure.**
- An old panel without endpoints, an alias label, a wrong primary layer or an unknown check ID gives missing measurement and cold 0.
- With a correct endpoint, S2 costs cold 8, down from 12 on 1c0203d.

**R2 only partly fixed.** These are now refused:
- an unrelated or F19 `closest`;
- fit without the measure;
- an `if_no`-only gain reason;
- malformed fields.

These still pass:
- copied phrases only;
- a reason with the right excerpts but the wrong conclusion;
- an irrelevant instrument behind a blind `rubric` label, which reaches a 16-call, 720k-token controls preview.

**Facts panel and blind rubric.**
- In S3, `hard/total_usd` passes fact removal and `quality/currency` fails it.
- In a blind panel any mapped rubric passes; its meaning is not checked.
- Downstream acceptance cannot be observed offline.

**Other checks.**
- Transfer, repair, close and hold all reach cold 0. Rescore shows incremental 0.
- Leaks: S2 had 0 of 15 withheld strings across 8 packets, and S3 had 0 across 8. The instruction appears only in the 4 advice packets of each.
- The public controls route (`bench screen ordinary --plan`) stays separate: 8 shared-bank A1 tasks, up to 41 calls and 1.44M tokens, 0 calls and no approval.

### 2 · Missed advice and history

**R3 blanket fix works.**
- The prior blanket review is refused, as are S3 [1,9] and [7,8] unless paragraph 8 is explicitly skipped.
- Legitimate [1,2] seals.
- Residual: a whole-article section that keeps paragraph skips but has no passage reasons still seals and saves.
- New burden: in N1, one unexplained 17-character span holds all 5 effect picks until one `remaining` entry explains it.

**Compliance proxies.**
- The earlier paraphrases are now caught: U 6/6, where 1c0203d caught 2/6. P is 3/3, and 0 of 5 genuine outcomes were flagged.
- Fresh proxies: 3 of 6 flagged. Missed: a passive phrasing, a German proxy and a Chinese proxy. 0 of 6 fresh genuine outcomes were flagged.

**History leads.**
- N2's ask-questions-first lead is now found.
- N2's F19 lead and V5's I02 lead are still missed.
- A literal `/goal` sentence finds I02; the prose "goal mode" does not.

**Card IDs in history: defect.** They are always refused through the CLI, because `intake.collect` does not pass the leads to `research.assess`.
- With a private patch: a mismatch is accepted and `answered` is refused.
- Fit `same` is accepted, so a card could become the compare decision's `closest` (promotion risk).

**Spending.** The N40 card no longer asks for a spending step: 0 `Before spending` lines, where 1c0203d showed 5 (short) and 2 (explain).

### 3 · Scoring

**R4, direct grading.**
- A wrong or missing fact, or a joint-impossible pair, plus novel text now grades **fail**, with the check still pending.
- A legacy `closed` explanation no longer fails novel text: it grades review.
- A varying pair without joint records grades review (`missing_joint`), and a legacy `independent` cannot waive this.
- Unchanged: a benign unknown → review; a harm → harm; a reject → fail.

**Stand-in agents** (a private copy of the candidate, 6 tests, 10 calls):
- Legacy `closed` plus novel text, and a known failure plus novel text, each lock after 1 call. On 1c0203d the first graded fail and offered approval.
- In the advice arms, a known failure plus novel text locks after the first call: no approval and no gain.
- Harm and missing usage each lock after 1 call, with no repeat.
- So a known failure neither masks a possible harm nor allows a gain.

**Prior ten products.**
- The order-1 key without endpoints leaves the pick at repair coverage.
- With an endpoint, the held-out ten give 5 pass and 5 review, and the batch pauses, as on 1c0203d.
- Fresh ten: 1 listed harm, 7 review, and 1 job with unknown usage.
- A key-only change gives `changed_inputs 0` and `changed_assignments 0`.

**Native `--retain` → `--regrade`.**
- 10 regraded with 0 incremental calls in each set.
- Held-out: 7 pass, 2 harm, 1 fail, all 10 agreeing with the external checker.
- Fresh: the prior harm is kept, and unknown usage stays null.

### 4 · Cost

**S3.**
- A previews at 8/32/1.44M in full, with controls at 4/16/720k. This is within the sealed boundary.
- D, the restatement, is not priced.
- B, a different mechanism on the same work and measure, is deferred as an alternative to A with incremental 0. Selecting it: hold A, save, prepare 2, compare B → preview 2, cold 8.

**Excess and residuals.**
- A renamed-measure duplicate of D is priced separately: **+4 assignments, +16 calls, +720k tokens**. This is the independently chosen remaining risk.
- A use endpoint (minutes) is accepted with a fact check and priced like correctness. Reader and timing effort go unpriced.
- Made-up distinct origins and a renamed risk are accepted (+2 assignments).
- A twin case without an origin blocks the whole panel.
- An independent task with the same answer is held as a twin until origins are added (a false hold).

**Missed opportunities counted:** S3 B deferred (1), and N1's single-span hold (5, while unresolved).

## First failures

1. The targeted test `test_autonomy.py:188` (guard order; see above).
2. Card IDs in history are refused by the CLI (missing leads).
3. After a stand-in stop, every route says "Use --report --retain and --regrade", but:
   - `--report` and `--retain` on the pick are refused ("Original control ledger locked");
   - `--retain` with `--controls` is refused.
   So no evidence pin can be made for a natively stopped pool.

## Unresolved disputes

- The fresh F1 product (commas around a name) passes the sealed key but fails the external checker. Both come from this executor.
- The relevance of compare reasons and blind rubric labels is still the host's judgment (R2 residual).

## Scope and limits

- Offline only.
- No real models or agent CLIs, live tests, accounts, keys, payments or product edits.
- All keys, expectations and judgments come from this executor; no second reader exists.
- No efficacy or savings claims.

Artifacts:
- `artifacts/retest.json`: environment, commands, timing and counts;
- `artifacts/decisions.json`: expected and observed results by item;
- `artifacts/findings.md`: minimal reproductions.
