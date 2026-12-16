# Observations: order 20261216-150743-1660

Source pin 06c35131d4f627ab778e72e6427522bee3560b29 ("source"). Baseline pin dd6bee0897db2c98b196669a5ddb41d1a1a84c5d ("baseline").
Baseline behavior below comes from the checks returned in exchange commit 1e831fb unless stated otherwise. It was not rerun here.
New behavior was observed in this order on the source pin, with synthetic records and stand-in CLIs, or by reading code where marked.
"Patched" means the source pin plus `ui.patch`. Nothing was committed to the product.

## 1. Reproducible counterexamples and findings

Each item names the setup in words. No script from this return needs to be run to reproduce it.

### 1.1 Same-session arm recorded with the ordinary path label (B4, new)
- Setup: an interactive pool with arms A1 (ordinary), B1 (copy, brief 0.2.1) and B2 (same-session, 0.3.0-clarification.1). Run it through the stand-in transport on a three-task panel, then read each result's `path` field.
- Observed: A1 is `A`, B1 is `copy`, and B2 is also `A`.
- Effect: the arm label and the activation flag (`true` only for B2) still separate the arms. A summary that groups by path alone would put the same-session workflow in with the ordinary arm.
- Not observed: no code path promotes a same-session result into a Brief rewrite. See section 2.

### 1.2 Direct `ab` and batch `run_tasks` on identical records (B6, new)
- Both commands now choose the next file through the same function. In 12 states built from identical fixed-order records they chose the same file every time. Every refusal happened before any login or version check, and before any stand-in call.
- The exit status still differs for the two normal stops (futility stop and complete schedule): direct `ab` exits 2 with the stop reason, while batch exits 0 after printing it. This looks intended (usage error versus normal stop), but scripts that wrap both commands must handle it.
- When `ab` is given the wrong file, it always says "Use the next frozen task in order. A matching reserve requires two failed attempts.", even at the start of a schedule where no reserve applies.
- Compared with the baseline: an exhausted reserve gave exit 2 with two different messages. It now gives exit 3 and "No matching reserve remains. Preserve missing outcomes for review." from both commands. Direct `ab` now names the futility stop; at the baseline it gave the wrong-file message.

### 1.3 Older article approvals still tolerate control budget changes (B5, unchanged by design)
- Setup: an article approval made before manifest binding, then a change to the control pool's token limit or weekly cap.
- Observed: the pair is accepted and written. The same changes under a bound approval are refused with "check original article and control records", leave the files unchanged and recover after undo with the same proof.
- Changes to identity or ledger are refused under both kinds of approval. Older manifests keep their bytes and gain no field.

### 1.4 Gate wording (B3, new)
- Partial, interrupted and metered-failure controls all hold with the same message, "Complete the ordinary panel first". Spending is blocked correctly, but the message does not say which control to complete or retry.
- With an interactive pool, the token-ceiling stop says "paired workflow reached its token ceiling".

### 1.5 Host checks are per preflight, not per invocation (B7, new; partly code reading)
- Measured: within one `ab` or one shared preflight, each distinct host gets exactly one login check and one version check, whether it holds one role or five. Nothing is cached across invocations: two invocations give twice the checks.
- Code reading: a bench screen invocation runs the shared preflight for both the control experiment and the treatment experiment before its first trial. That is two checks per host, and each `ab` trial then checks each host once more.
- Code reading: the campaign listing (`campaign_bank`) runs the same preflight for control and treatment on each campaign row. Those are login and version subprocesses, not model calls. Its docstring says it inspects a bank "without opening experiments or calling models".

### 1.6 Task type counts (B6, new)
- A literal `unknown` type is now counted apart from missing types (`untyped_tasks`). When untyped tasks exist and none is literally `unknown`, `task_types` still shows `"unknown": 0`, which a reader may take as a count.

### 1.7 Public page (C8–C10; source pin before the patch, fixed by `ui.patch`)
- Observation 3: on the unpatched page, a repeated-direction entry from a local return shows only its kind (N24 shows "setting"). With a local notes file, the note's metric becomes the displayed measure (a synthetic note set N24's measure to "time"). A local note also replaced a public entry's published measure (B01).
  After the patch, all 10 repeated-direction entries (B04, F03, N05, N08, N11, N17, N24, N27, N32, N34) show "Measure unspecified. A repeated direction cannot establish quality, token savings or subscription share." in English and Chinese. Local notes appear only on a separate "Reviewed metric" line. A public entry keeps its published measure, and a fingerprint-matched public record can supply `primary_metric`. N24's direction stays apart from tokens, subscription share and quality.
- Observation 4: N11's rounds carry explicit empty failure and exclusion lists. Before the patch they showed "? / ?"; after it, "0 / 0". Missing, negative, fractional, text and non-empty list values still show as unknown.
- Observation 8: after the patch, an exported Brief report's footer opens with "Statistical values are reported by the file's producer. This page checks their consistency only." (and the Chinese equivalent). A plan file keeps the original footer.
  Both pages accept a report whose p value and interval were altered while staying structurally consistent, and they display the altered values as given. Only the patched page tells the reader that it does not recompute them.
- Not changed (out of scope): in Chinese, round lines keep the English fragment "metered in … s".

## 2. Treatment tracing (B4)

| Arm | Who asks | Who executes | What the executor receives | Question allowance | Recorded path |
|---|---|---|---|---|---|
| A1 ordinary | worker (if it chooses) | the same worker | the original prompt | 3 | A |
| B1 copy | read-only preparer (Read, Grep, Glob), answered by the stand-in requester | a separate worker session | the brief only, never the original prompt; the worker may also ask, within the shared allowance | 2, shared | copy |
| B2 same-session | worker with the skill text in its instructions | the same session | the original prompt plus the skill text; answers reach the next turn | 3 | A |

- Every arm has a token ceiling of 6,000,000. The worker tools are the same in every arm (Bash, Read, Edit, Write).
- In B1 a decision reaches the executor only through the brief. When the stand-in brief left out an answered fact, the fact did not reach the executor.
- Promotion check: the article route renders a Brief rewrite candidate only from a confirmed advice-versus-A1 signal of the wording or clarification kind, and still needs a separate linked test. No promotion code reads bench interactive pools. No pathway was found that promotes a same-session workflow as a rewrite. The risk that remains is the path label in 1.1.
- Stand-in work resolved nothing in any arm. These traces say nothing about efficacy.

## 3. Control reuse (A1–A2)

- Literal control reuse across entries: B04 with F07, which share a control pool and usage group in the public evidence. F03, N17 and N34 share the same runs within each stage. N08's screen control is a pool control shared with three other entries.
- No scored ordinary result or control receipt crossed from screen to confirmation for any of the 12 IDs. Every across-stages flag is "no", and each rests on the reconciliation counts and stage-specific receipts.
- Shared context is common: repeated templates, generators that ignore their seed, and shared fixture servers. N27's control forks the same saved history in both stages; that is an input, not a scored result. N24 has one shared receipts log but disjoint meters.
- One unknown: N21 shared context. The records do not give the seed behavior of two generators, and no one compared the content with the screen.

## 4. Unresolved issues and limits

- Missing-provenance controls (older records without the protected-edit field) never qualify as reviewed misses, and the gate never reruns them. Whether such panels should be rerun or retired is a maintainer decision.
- B1's executor never sees the original prompt. That is the copy design, and it is recorded here because it determines what a B1 result can show.
- No live agent CLI, account, model or paid API was used. Login and version behavior comes from stand-in scripts and code reading.
- Browser coverage is Chrome headless only (Chromium engine). Safari and Firefox were not used.
- The 2 Windows-only share-mode tests are skipped on this Mac. The 10 live tests are deselected by design.
- Efficacy was not measured anywhere, and no new efficacy labels were made.
