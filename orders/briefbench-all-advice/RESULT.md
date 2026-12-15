# Result · All articles and techniques to Brief decisions

- **Order ID:** `briefbench-all-advice`
- **Update:** this revises the return published at `bd65dc6` (first published at `d45356c`). The owner approved all remaining work under this order and asked for every item to be run. This RESULT.md and its three artifacts replace the previous ones; nothing else changed.
- **Status:** complete for every item this machine and its logins can run. Every open proposition has now been screened, reviewed or confirmed, with its evidence in [comparisons.csv](artifacts/comparisons.csv). The items still open each have a blocker no approval under this order can remove. They are listed under "Decisions and blockers": the Codex login's purchasable credits (an owner account action), a missing independent support reviewer, human-only outcomes, hosted or multi-day scheduling, the source-age rule and one product defect.
- **Revision:** `f16c5666678f121b26d9b674d3d5656b8c8bc5ce`. Before any work, the order's source, the prepared clean HEAD and the remote tip of `codex/briefbench-local-validation` were all this commit. The ledger, cards, replays and article lookups ran on the bare commit. At the owner's direction one local commit was added for the account check: **f16c566 plus `d66b72746fcd67db799334c7bd3d54ede5dba373`**. Every live run in this return used that build, unmodified, and it is never labelled as the bare pin. Study harnesses for the new protocols live outside the checkout and only drive the installed agent CLI. Each comparison row records its harness and receipt fingerprints.
- **Bench model calls:** 44,460,056 worker and role tokens across this order's live work, on the Claude Code subscription login (Claude Code 2.1.332). About 0.61 million of that is estimated, for two excluded attempts whose meter failed. Every receipt shows API key source `none` and no overage. When a five-hour window warning occurred, work paused until the window reset. No paid API, no account or login change and no persistent configuration change. Codex made no inference call: the Codex login holds purchasable credits, and the preflight refuses on that basis. The H and U locks are intact and the I panel stays closed.

Artifacts: [coverage.csv](artifacts/coverage.csv) · [comparisons.csv](artifacts/comparisons.csv) · [brief.md](artifacts/brief.md).

## Coverage counts

| Intake | Slots | Dispositions |
| --- | ---: | --- |
| Original external entries | 57 | 25 inconclusive · 16 ceiling · 7 outside scope · 4 mixed · 2 gain · 1 duplicate · 1 loss · 1 blocked |
| Maintainer proposals | 3 | 2 mixed · 1 loss |
| New posted suggestions N01–N42 | 42 | 12 ceiling · 10 gain · 9 outside scope · 4 inconclusive · 3 mixed · 3 blocked · 1 loss |
| **Total intake slots** | **102** | All 102 stay traceable; none was dropped or merged away. A disposition counts the latest result; recorded results keep their original identity |

Twelve gains in all: B04, F03 and ten new cards. Ten are confirmed on a fresh population; N21 and N35 are not.

These are not counted as slots: 12 repeats (RP01–RP12), 2 observations (OB01–OB02) and 4 earlier contextual observations. The four further items E01–E04 are reported separately: E01 and E03 are control ceilings, and E02 and E04 are outside scope.

## What ran

All live work used Claude Code 2.1.332 with claude-opus-5-5 at medium effort, unless an arm froze another setting. It was one attempt per task per arm, at development level, never a formal finding. Every card, and every confirmation card, was written before its outcome existed.

1. **Shared A1 controls (8 tasks):** 8 of 8 resolved, 163,347 tokens (reported in the previous revision). N10, N15 and N16 stay control ceilings.
2. **B04 confirmation on fresh seeds:** Opus 5.5 controls 16/16 and Sonnet 5.5 8/8, giving 0 wins, 0 losses and 8 ties at equal correctness. Routine median tokens −20.2%, time −44.9%; across all 8 tasks −32.1% and −54.8%. On 2 of the 6 routine tasks the smaller model used more tokens. 24 calls, 1,418,713 tokens. This confirms the 26 November development gain a second time.
3. **The 41 open propositions** (F03, F08, B02, M01, D02, I02, I03, E01–E04 and 30 new cards): each got a protocol and, where runnable, a live comparison. Some needed a reusable new task kind (≥4 tasks with a hidden check and does-not-apply cases): inert-input, fix-notes, frontend-defaults, visual-reading, missing-fact with a fixture context server, turn-budget, mixed-request, batch-migrate, runnable-app and backlog. Native commands were activated and evidenced in the host's own event stream.
4. **Completion round:** items first cut by group budgets were run: N19, N21, N22, N24, N25, N26, N01, B02, N02/N27, I03 and N23. Two runs ended on infrastructure faults (a budget guard stop and a harness meter bug). They are excluded and reported, and each was re-run once.
5. **Confirmation round** (order step 6) for every screen gain, on fresh seeds or newly authored tasks of the same kind, with the same arms and rule: F03 confirmed; N05 confirmed; N08 confirmed; N11 confirmed; N17 confirmed; N21 not confirmed; N24 confirmed; N27 confirmed; N32 confirmed; N34 confirmed; N35 not confirmed.
6. **Fresh controls for the 10 refused-bank comparisons**, under new bench names in a new data folder: sample-verification ceiling; delegation-brief inconclusive; inline-worked-example inconclusive; release-evidence blocked: Codex-only grader (product defect); challenge-premise ceiling; external-feedback ceiling; standing-rule blocked: no independent reviewer; remove-deliberation blocked: no independent reviewer; controlled-writing blocked: no independent reviewer; support-role blocked: no independent reviewer. The five runnable comparisons that first ran on Codex ran on Claude Code as new identities, because the Codex login is refused. Their recorded results stand under the original identity.

## Results by proposition

| ID | Advice | Screen (control → treatment) | Outcome | Confirmation | Tokens |
| --- | --- | --- | --- | --- | ---: |
| F03 | Delete prompt instructions and add back only what the model needs | 0/8 → 8/8; W/L/T 8/0/0 | gain | confirmed (0/8 → 8/8; W/L/T 8/0/0) | 1,570,386 |
| F08 | Use verifiable outcomes and feedback in agent work | 1/6 → 1/6; W/L/T 1/1/4 | mixed | - | 791,300 |
| B02 | Reserve maximum effort for hard problems handled independently | 4/4 → 4/4; W/L/T 0/0/4 | ceiling | - | 1,810,599 |
| M01 | Raise effort before moving to a larger model when demanding work still falls short | control 1/2 | ceiling | - | 149,472 |
| D02 | Use multi-agent mode for work that divides into meaningful independent parts | no live run | blocked: Codex billing guard | - | 0 |
| I02 | Recommend relevant host commands when they suit the task; `/goal` and `/loop` are examples, not limits | 18/18 → 18/18; W/L/T 5/9/4 | mixed | - | shared runs |
| I03 | Split a complex task across separate single-host sessions by role (for example, planning, implementation and verification) instead of completing it in one continuous session | 1/6 → 2/6; W/L/T 2/1/3 | mixed | - | 1,291,531 |
| E01 | Tips, threats and 'my job depends on this' framing | control 8/8 | ceiling | - | shared runs |
| E02 | 'Think step by step' on reasoning models | no live run | outside scope | - | 0 |
| E03 | Use the prompt format a model is said to prefer | control 6/6 | ceiling | - | 85,070 |
| E04 | Yelling at models does not change their work (Karpathy remark) | no live run | outside scope | - | 0 |
| N01 | Say "use a workflow" to start Claude Code's native multi-agent workflows on a large staged task | 2/2 → 2/2; W/L/T 0/0/2 | loss | - | 2,053,559 |
| N02 | Run a repetitive task that needs no shared context, such as a one-sentence daily maintenance prompt, as a local loop or a cloud routine | 4/4 → 4/4; W/L/T 1/1/2 | mixed | - | 1,741,682 |
| N05 | When the model lacks context, give it an MCP server to fetch it | 4/8 → 8/8; W/L/T 4/0/4 | gain | confirmed (4/8 → 8/8; W/L/T 4/0/4) | 1,050,081 |
| N08 | Break work into separate sessions, each with one clear task | 0/2 → 2/2; W/L/T 2/0/0 | gain | confirmed (2/6 → 5/6; W/L/T 3/0/3) | 444,017 |
| N09 | Pair always-running background agents with slower, deeper models | 2/5 → 2/5; W/L/T 0/0/5 | inconclusive | - | 959,910 |
| N11 | Ask for a short explanation in code comments whenever the agent fixes a bug | 4/8 → 8/8; W/L/T 4/0/4 | gain | confirmed (4/8 → 8/8; W/L/T 4/0/4) | 273,269 |
| N12 | Switch to another model or service when one gets stuck or gives mediocre output | 1/5 → 1/5; W/L/T 1/1/3 | mixed | - | 583,376 |
| N14 | Run two or more models in parallel and compare their approaches | 2/6 → 1/6; W/L/T 0/1/5 | inconclusive | - | 1,119,640 |
| N17 | Remove generic persistence lines such as "keep going"; current models tend to over-work on them rather than recover from stalls, so supply a check instead | 8/8 → 8/8; W/L/T 0/0/8 | gain | confirmed (8/8 → 8/8; W/L/T 0/0/8) | 1,681,085 |
| N18 | Enforce rules that must always hold with hooks, deny rules or managed settings instead of instruction files | 4/4 → 4/4; W/L/T 0/0/4 | ceiling | - | 633,967 |
| N19 | Package team procedures and knowledge as skills | 8/8 → 7/8; W/L/T 0/1/7 | inconclusive | - | 1,391,039 |
| N21 | Clear the session between unrelated tasks | 4/4 → 4/4; W/L/T 3/0/1 | gain | not confirmed (4/4 → 4/4; W/L/T 3/1/0) | 1,715,134 |
| N22 | For unattended runs, cap turns or spend and have a person approve the result | 1/4 → 1/4; W/L/T 0/0/4 | inconclusive | - | 703,476 |
| N23 | Try a headless batch on three files, fix the prompt, then run the rest | 10/10 → 10/10; W/L/T 0/0/10 | ceiling | - | 603,733 |
| N24 | Set a smaller model in the definitions of simple subagents | 4/4 → 4/4; W/L/T 0/0/4 | gain | confirmed (3/4 → 4/4; W/L/T 1/0/3) | 1,694,356 |
| N25 | Run the native verify command after completion to build, run and inspect the app | 6/6 → 6/6; W/L/T 0/0/6 | ceiling | - | 1,356,724 |
| N26 | Set a goal condition that is checked after every turn of a long run | 4/4 → 4/4; W/L/T 0/0/4 | ceiling | - | 1,004,379 |
| N27 | Use loops only in short sessions and schedules for runs while the computer is closed | 4/4 → 4/4; W/L/T 4/0/0 | gain | confirmed (4/4 → 4/4; W/L/T 4/0/0) | 1,172,640 |
| N28 | For agents with no human in the loop, state in the system prompt which premature stops to avoid and which stops are wanted; omit it when a person answers | 6/8 → 6/8; W/L/T 0/0/8 | ceiling | - | 270,381 |
| N29 | In unattended agent loops, regard a turn that ends with text only as a status report, track open items on a list and nudge with a brief continuation that lists them, capped at two or three automatic continuations | 4/4 → 4/4; W/L/T 0/0/4 | ceiling | - | 246,779 |
| N30 | When the task length can be estimated, give a lead agent and its subagents an elapsed-time budget | control 3/3 | ceiling | - | shared runs |
| N31 | Mark pasted text so that instructions inside it are treated as content | control 12/12 | ceiling | - | 278,858 |
| N32 | For UI work that lacks a design brief, list the particular default looks to steer away from rather than a vague style instruction, and grow the list after reviewing the first output | 4/8 → 6/8; W/L/T 2/0/6 | gain | confirmed (4/8 → 7/8; W/L/T 3/0/5) | 535,447 |
| N33 | For integrations migrated from Opus 5 without thinking, begin at low effort; if first-token latency still matters, add a line asking for a direct answer and verify quality | 12/12 → 12/12; W/L/T 8/4/0 | mixed | - | 32,372 |
| N34 | Remove instructions that had the model write its reasoning in the response as a substitute for thinking | 0/8 → 8/8; W/L/T 8/0/0 | gain | confirmed (0/8 → 8/8; W/L/T 8/0/0) | 1,624,346 |
| N35 | Re-test visual-input scaffolding built for earlier models; for the densest inputs, use higher-resolution images and crop or image-processing tools | 6/8 → 8/8; W/L/T 2/0/6 | gain | not confirmed (7/8 → 8/8; W/L/T 1/0/7) | 728,200 |
| N38 | Larger models handle ambiguity; give smaller models specific execution instructions | no live run | blocked: source-age rule | - | 0 |
| N39 | Prefer soft controls, such as task budgets or asking for brevity, to hard token caps | control 6/6 | ceiling | - | 171,697 |
| N40 | Use Persistent mode on GPT-6.3 Astra for multi-stage work Codex should carry on its own | no live run | blocked: not offered to this login | - | 0 |
| N42 | With GPT-6.3 Astra, switch from Standard to Fast mode for faster output at the same effort | no live run | blocked: not offered to this login | - | 0 |

Token counts per proposition include runs shared with sibling propositions (for example F03, N17 and N34 share controls), so they do not add up to the total. Failed and excluded runs, tie kinds and every limit are in comparisons.csv.

## Findings for final review

1. **Development gains and their confirmation.**
   - B04 is confirmed twice.
   - Confirmed on a fresh population: F03, N17, N34, N05, N08, N11 and N32. N24 and N27 are confirmed too. N21 is not confirmed: on fresh unrelated pairs it had 3 wins and 1 loss (+39%), and between related tasks clearing cost 27–59% more on 3 of 4 pairs.
   - N35 was not confirmed: a single win, short of the 2-win rule, at 3.7× the tokens.
   - Read each with its limits:
     - F03 and N34 win because the model's safeguard refused, in every attempt, a legacy line asking for tagged visible reasoning (26/26 in the screen, 8/8 in the confirmation). Without that line, their secondary comparisons still favour removal: F03 changes fewer lines (−15%) and N34 uses fewer tokens (−22%), at equal passes.
     - N17's confirmed effect is smaller diffs (−20% changed lines) at equal passes, with no token saving.
     - N11 and N32 rest on automated proxies (a cause-naming comment; five default looks); quality is human-only.
     - N05 compares server access with a headless worker that cannot ask.
     - N08's confirmation tasks were authored in this round and not independently reviewed.
2. **Losses and mixed results:**
   - N01 is a loss: the native workflow used 1.6–2.9× the tokens and about 1.8× the time at equal checks.
   - Mixed: F08, I03, N12, N33, N02 and I02 (I02 is a maintainer proposal).
   - Ceilings (effect unresolved): B02, M01, N18, N23, N25, N26, N28, N29, N30, N31, N39, E01 and E03.
   - Inconclusive: N09, N14, N19 and N22.
3. **Grader corrections, all disclosed:**
   - N32 frontend grader v2 was fixed after the screen. It was frozen before the confirmation, and v1 agrees with v2 on all 20 confirmation outputs.
   - N26: the card's literal rule counted added tests as tampering. All three scorings are reported, and the purpose rule decides.
   - N18: a detector false positive was removed before scoring.
   - In the fresh refused-bank controls, the refunds request ("the integer net") was read as an adjective by every Claude run, so the exact-label check failed in both arms. Review it as a grading-validity issue.
4. **Product defects, not patched:**
   - The Codex preflight's built-in tool allowlist expects only `node_repl`, while Codex CLI 0.177.4 also reports `cua_repl`.
   - R05's replay path is bound to a Codex-only confined grader, so it cannot run on another worker.
   - The bench's 3-win futility stop also halts the remaining plain controls; the fresh comparisons completed them under a dated card amendment.
   - Some generators ignore their seed (focused-edit, the feed bank, project-handoff, support-chat), so fresh populations had to be authored. They are labelled where used.
   - `bench campaign --estimates` still aborts on one stale bank.
5. **Locks and independence:**
   - The U-locked unattended pool was not touched; N28 ran on an independent harness.
   - The support-chat protocol needs an independent reviewer from another vendor. With Codex barred, O03, O04, L01 and X01 could not be captured.
6. **Record fixes, carried over:** R07's 12 December row, the D01/P01 model naming and the 13 December corrections.

## Decisions and blockers

| Item | Blocker | Who can remove it |
| --- | --- | --- |
| D02 (Codex multi-agent); the cross-vendor arms of N12 and N14; same-host Codex reruns of F01/F13, F05, F24, R05, R08 and R10 | The Codex login holds purchasable credits, so the preflight refuses all Codex inference | Owner: remove or disable the Codex credits |
| N40 (Codex persistent mode), N42 (Fast tier) | Neither the model nor the mode is offered to this Codex login. N42 also needs a no-extra-charge confirmation | Owner: plan or account change (outside this order) |
| O03, O04, L01, X01 (fresh support-chat captures) | The frozen protocol needs an independent support reviewer from another vendor, or a human | A human support reviewer, or the Codex credits removed |
| R05 fresh comparison | Replay grader confinement exists only in the Codex preset | Final review: a vendor-neutral confined grader, or the Codex credits removed |
| N22 person-approval half; N11 and N32 quality ratings | Human-only outcomes | A person |
| Hosted or multi-day scheduling for N02 and N27 | Needs a persistent cloud account change or days of wall time | Owner |
| N38 | Source-age rule: no source from the last three months repeats the advice | A recent repeat |
| R09 | Forward validation needs future data | Time |
| Brief | No candidate has gone through the bench's frozen article route to `confirm` | Final review (see [brief.md](artifacts/brief.md)) |

## Next step for final review

1. Review the confirmed development gains for fit, then move B04 and N24 (settings notes) and N27 (a command note: start loops in a short session) through calibration and a public test under the design's method. Each confirmation here is development evidence only.
2. Decide on the product defects above, and on the local account-check commit `d66b727`, before either reaches `codex/briefbench-local-validation` or `main`.
3. Owner: removing or disabling the Codex credits would unlock D02, the cross-vendor arms, the same-host Codex reruns, the support-chat reviewer route and R05.
4. Brief stays at 0.2.1. No `SKILL.md` edit, private draft or fingerprint was made.
