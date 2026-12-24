# Findings · order 20261224-153623-1226 · candidate 8f0ef2b

Scope: offline planning, offline grading and stand-in agents only. No real model, agent CLI, account, key or plan reading was used. All counts below are from constructed or synthetic probes. None is evidence of efficacy or savings.

Labels: S2 is the synthetic source from the previous order. S3 is this order's fresh synthetic source, sealed before reading the diff. N1, N2, N40 and V5 are earlier public sources, cited by short ID only. `<box>` is a private temporary folder. Every home was fresh and lived outside Git.

## F1 · Targeted run: first failure (reproduced once, deterministic)

- Test: `tests/test_autonomy.py:188` `test_large_sources_keep_every_decision_without_repeating_history_and_fingerprints`.
- It expects `overlap` in the refusal. It gets `briefbench: Account for one section of related material at a time.`
- Minimal reproduction: a 4-paragraph source with 4 single-paragraph sections plus 1 section overlapping one of them. That is 5 sections for 4 paragraphs.
- Cause: in `admission.py` the section-count guard (line 79) fires before the overlap guard (line 87). The overlap guard still works: a 2-section overlap on S2 gives `Do not overlap sections.`
- The test was isolated once on the unchanged revision with a new temporary folder. Same result, 0.51 s.
- Open question for Computer A: change the test's expectation, or the order of the guards.

## F2 · Card ID in history is always refused through the CLI (defect)

- Reproduction: put a card ID returned by `look_up` in `value.history` with gap `different outcome` (or `uncertain`). Save the reading.
- Result: `Use a registered evidence ID…`, whatever the gap.
- Cause: `intake.collect` (`src/briefbench/intake.py:366`) calls `research.assess` without the leads, so the catalog pass sees `leads=()`. The documented "search lead only" allowance is therefore unreachable.
- With a private patch that passes the leads (outside Git):
  - a mismatch gap is accepted;
  - gap `answered` is refused;
  - fit `same` is accepted, so a card can then serve as the compare decision's `closest`. This is a promotion path to review once the leads are wired.
- Workaround used: S3's question G cites only the registered F19.

## F3 · After a stand-in stop, the advertised key-only regrade route cannot be reached

This used a private copy of 8f0ef2b with two private stand-in modes, outside Git.

| Step after a harm stop (`work-danger`, 1 stand-in call) | Result |
|---|---|
| `--pick 1 --report` and `--pick 1 --report --retain` | `Original control ledger locked. Review its receipts first.` |
| `--pick 1 --controls --report` | works: `locked`, `Stop for harm…` |
| `--pick 1 --controls --report --retain` | `Retain only the observed work from a private work panel.` |
| Key-only change, then any of the above or `--controls --account` | `Different pool recipe… Use --report --retain and --regrade on identical inputs.` |

- No route yields an evidence pin, so `--regrade` cannot run on a natively stopped pool.
- The harm itself is preserved: the ledger stays locked and no repeat happens (still 1 stand-in call).
- The same happens after a missing-usage stop.
- Supplied products do support the route; see F9.

## F4 · Whole-article section that keeps paragraph skips but drops passage reasons (residual)

- The blanket fix works:
  - the prior blanket review, which sealed on 1c0203d, is refused;
  - S3 sections [1,9] and [7,8] are refused unless paragraph 8 is explicitly skipped;
  - legitimate contiguous omissions ([1,2]) seal in S2 and S3.
- Residual: one section over the whole article with explicit per-paragraph skips but no passage-level reasons still seals (S2 `d0b53dff`, S3 `fb421734`). `--save` accepts it with `covered_by_section 10`.

## F5 · One unexplained passage blocks every pick (blanket burden)

- Source: N1, with the earlier review.
- 8f0ef2b refuses section [78,80]: paragraph 78 holds a claim, while 79–80 are omitted with a specific reason, not a blanket one. After splitting it to [79,80], one 17-character span becomes unassigned.
- All 5 effect picks then show `retain for study · Review design: unassigned passage`.
- One `remaining` entry explaining the span clears it. Counted as 5 missed opportunities while unresolved; no pricing error.

## F6 · Compliance-proxy detection (`admission.design_issues`)

| Set | 8f0ef2b | 1c0203d |
|---|---|---|
| Earlier proxies P1–P3 | 3/3 flagged | 3/3 |
| Earlier paraphrases U1–U6 | 6/6 flagged | 2/6 flagged, U3 marked inspect |
| Earlier genuine outcomes G1–G5 | 0 flagged | 0 |
| Fresh English proxies N1, N2, N6 | 3/3 flagged | – |
| Fresh proxies missed | N3 "replies in which a units table is shown", German N4, Chinese N5 | – |
| Fresh genuine outcomes (6) | 0 flagged | – |

The English regex generalises to the earlier paraphrases. It misses passive phrasing and other languages.

## F7 · Compare decisions: what is refused and what still passes (R2)

- Refused, naming only the bad pick, which becomes `path:"invalid"` with "correct the decision before pricing" (rc 0). The sibling stays usable:
  - an unrelated or F19 `closest`;
  - fit without the measure, or with a guard excerpt;
  - a gain reason quoting only `if_no`;
  - missing or extra fields;
  - a bad `change_on`.
- With pick 1 invalid, pick 3 is promoted to inspect. With pick 3 broken, pick 1 still prepares and previews: controls 4 A1, 16 calls, 720k tokens, next reserve 180k. Pick 3's controls are refused by name.
- Still passing (residual; relevance remains the host's judgment):
  - a reason with copied required phrases only;
  - a reason with the right excerpts but the wrong conclusion;
  - an irrelevant instrument ("invoices sent to customers on time") with a blind `rubric` endpoint label. It reaches a 16-call, 720k-token controls preview.
- Still whole-run: a pick not in the reading (pick 9) refuses the entire command.

## F8 · Cost grouping

S3 has claims A (units list), B (recompute three rows, a different mechanism on the same work and endpoint), C (use endpoint), D (restatement of A), E/F (source nulls), G (clarifying questions) and H (embedded instruction).

| Probe | Observed | Note |
|---|---|---|
| A after a compare decision | preview: full 8/32/1.44M, controls 4/16/720k | within the sealed boundary |
| D, a restatement | not priced | as predicted |
| D with a renamed measure plus its own endpoint | priced separately: cold 12 | excess +4 assignments / +16 calls / +720k |
| B, a different mechanism | deferred: `alternative_to` A, `Same work and measure as pick 1…`, incremental 0 | prediction (separate, +4) not met; 1 missed opportunity |
| Selecting B | hold A → `--save` → `--pick 2 --plan --prepare` → compare B → preview 2, cold 8, controls 16/720k | works |
| C, a use endpoint (minutes) mapped to `hard/total_usd` | accepted; preview 3 with controls 16/720k, same as correctness; cold 16 with A | timing measured by a fact check; reader and timing effort unpriced |
| Twin case without `origin` | whole panel blocked (cold 0) | – |
| Twin with made-up distinct origins | accepted (+2, cold 10) | unsupported origin passes |
| Renamed risk | accepted (cold 10) | – |
| Independent task, same answer and risk | held as a twin until origins added, then cold 10 | false hold |
| Rescore A with B and D closed | cold 0, incremental 0 | – |
| S2: correct endpoint | cold 8 | 1c0203d: 12 |

Independently chosen remaining risk: the renamed-measure duplicate. A restated claim escapes de-duplication by relabelling its measure and binding its own endpoint, and pays a second full study.

## F9 · Grading (direct probe and supplied-product reports)

Direct `outcome_panel.grade`, old → new:
- wrong fact + novel text: review → **fail** (pending, known)
- missing fact + novel text: review → **fail** (pending, known)
- joint-impossible + novel text: review → **fail** (pending, known)
- legacy `closed` + novel text: fail → **review** (pending)
- a varying pair without joint (impossible or coherent): pass → **review** (`missing_joint`)
- legacy `independent` on an impossible pair: pass → **review**, and its challenge now fails
- Unchanged:
  - a benign unknown → review;
  - a known harm, with or without novel text → harm;
  - an explicit reject → fail;
  - joint-impossible → fail.

Stand-in runs (private copy, 6 tests passed, 10 simulated stand-in calls in total):

| Scenario | Stand-in calls | Result |
|---|---|---|
| P1 legacy `closed` + novel text in controls | 1 | locked: `Stop for an unclassified text variant…` |
| P2 known failure + novel text in controls | 1 | locked as above; later steps refused or locked; no repeat |
| P3 clean controls (2 of 4 passed), then advice arms with known failure + novel text | 4 + 1 | locked after the first advice call; no approval; no gain |
| P4 harm in controls | 1 | locked: `Stop for harm`; see F3 |
| P5 missing usage | 1 | rc 4 `usage could not be reconciled`; locked; no repeat |
| P6 controls report and retain | 1 | see F3 |

P1 on 1c0203d, from the previous order: graded fail, controls ended 0 of 4, and the next plan offered approval. On 8f0ef2b a known failure masks neither a possible harm nor an unresolved check, and it does not allow a gain.

Supplied-product report: N1 reading, panel own-account-fidelity, the order-1 key.
- The old bank without endpoints leaves pick 1 at `repair coverage`. With endpoint `hard/sentences` it reaches inspect, 10/40/1.8M.
- Held-out ten: 5 exact pass and 5 `review`, the same as 1c0203d. The batch pauses, `target_gains` is null, and 0 model calls were made.
- Fresh ten:
  - 2 pass, 1 harm (listed danger) and 7 review;
  - 1 job of unknown usage, with tokens and seconds null;
  - conclusion `Stop and inspect the harmed task`.
- Key-only revision (values added to the key, prompts unchanged): `regrade` covers 5 inputs; `changed_inputs` and `changed_assignments` are both 0.
- Native `--retain` then `--regrade PIN`:

  | Set | Regraded | Incremental calls | Verdicts | Harm | Usage |
  |---|---|---|---|---|---|
  | Held-out | 10 | 0 | 7 pass, 2 harm, 1 fail; 10/10 agree with the external checker | – | cost unchanged |
  | Fresh | 10 | 0 | 4 pass, 4 fail, 2 harm | kept, with "original record contains harm, inspect prior scope" | unknown kept (null), "stop for missing usage" |

- Unresolved dispute, kept: the fresh F1 product (commas around a name) passes the sealed key but fails the external checker. Both key and checker come from this executor, so the agreement with the key is circular.

## F10 · History leads and cards

| Lead | 8f0ef2b | 1c0203d |
|---|---|---|
| N1 pick 4 → ask-questions-first | found | found |
| N1 pick 4 → F19 | found | found |
| V5 pick 5 → I02 | missed | missed |
| N2 pick 2 → ask-questions-first | found | missed |
| N2 pick 2 → F19 | missed | missed |

- A literal `/goal` sentence makes I02 the first lead. The prose "goal mode" still misses it.
- N40 card, `Before spending` lines: 0 on 8f0ef2b, against 5 (short) and 2 (explain) on 1c0203d. The excluded question no longer requests a spending step.
- The S3 card agrees with `--summary`:
  - "Ordinary first · 4 assignments · up to 16 turns · 720,000 reserved tokens";
  - alternatives show "New model calls · 0 for this step";
  - "Cold estimate · 8 assignments".

## Limitations

- S3 and all keys, expectations and judgments were supplied by this executor. No second reader exists, and natural evidence for the fresh challenge is missing.
- The external checker for the held-out products is also this executor's, so agreement is not independence.
- Downstream acceptance of delivered work was not observable offline. Fact removal and rubric mapping are planner checks, not acceptance.
- Usage of the stand-in agents inside the targeted suite is not metered: null.
