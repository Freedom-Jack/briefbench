# Findings · order 20261224-181926-676 · candidate 7cb1b0d

Computer B retested `7cb1b0d47e4879d5f3d127703fe09a01db2a5931` (tree `781a93e9adeede2c4fab755125be6802d6f8d34e`, parent `02d49097f5b72d0a1115018cf5e365e532c6d9c2`). Everything ran offline in private homes outside Git, with stand-ins only. There were no real model calls. The fresh problem S5 was sealed before the prepare step. Its expectations are compared in `decisions.json`.

Numbers in the form "12 / 48 / 2,160,000" are the program's planning ceiling: assignments, then maximum calls, then token reserve. They are not usage. No practical improvement or saving is claimed.

## What the fix achieves

- **Single-file record edits are refused everywhere.** Eight kinds of edit were tried: token totals, dropping the last row, losing a receipt, adding a receipt, and changing work inputs, model, protocol or control identity in the manifest. Each was tried on a controls-only stop, a paused and resumed batch, and both pools of a paired treatment, before and after retention.
  - Every edit is refused by report, retain, next plan and pick plan, with the same message ("Private manifest or receipts changed…").
  - No edit added an agent or offered approval.
  - Regrading after retention still reads the retained snapshot.
- **Shared controls are bound to the treatment.** A coordinated rewrite of the shared control pool under a paired treatment is refused ("Original control ledger locked").
- **Witnesses work as designed when they are honest.** Two genuine mechanisms with a step, a trigger and a guard are priced separately:
  - B costs +6 / 24 / 1,080,000 on top of A's 12 / 48 / 2,160,000, for 18 in total;
  - A and B share identical ordinary packets.
  - A restatement whose only change is a new forecast stays merged.
- **The contrast rehearsal blocks the obvious failures.** It refuses:
  - wrong votes, constant votes and wrong blind votes;
  - a ticket taken from another check;
  - ambiguous format pairs;
  - an alternative that is actually wrong.
- **Worker packets stay clean.** In 3 prepared homes with 12 packets each, the instruction appears in exactly the 6 advice packets. No packet contains the measure, key, rubric, product or contrast text. Prepare output exposes tickets only.
- **An invalid decision on one pick leaves a valid sibling priced** at the decision stage.
- **The previous presence phrasings from S4 are all caught** (11/11), with 0/7 false positives on outcomes.

## Defects and gaps (open for the primary)

### R1. A coordinated rewrite can turn unknown usage into a known charge (limit already documented; new detail)
On a controls-only stop with missing usage, add 1000 to the last `workflow-turn-finish` row and recompute every `work-receipt-N.json` from the edited ledger. The result:
- report, retain and next plan accept it;
- the cost changes from `tokens null, unknown 1` to `tokens 1000, unknown 0`, under a new pin;
- the stop reason still says missing usage.

The same rewrite in a treatment pool makes the usage unknown instead (state locked). Retention then still writes a new pin with 2 gains.

The documentation already says the program cannot authenticate a coordinated replacement. The new detail is the inconsistent pair: known tokens alongside a missing-usage stop.

### R2. Rollback is shown as "pending" by report
Replace the ledger with the first session's prefix and keep only `work-receipt-1.json`. The result:
- report accepts it and shows `pending`, hiding the 3 calls already run in session 2;
- retain and next plan are refused ("paired session experiment changed since it was frozen");
- 0 agents are added.

So the rollback cannot be used for new work, but report alone misstates what ran.

### C1. A crafted witness buys an alias a separate price
Take pick D, the source's own restatement ("weighing the box twice means fewer quotes…"). Give it the witness `step="weighing the box twice"`, with triggers taken from the two target excerpts and the guard as boundary. D is then priced +6, for 18 in total.

A spurious step ("before looking up the price") on B is also priced. The structural checks pass; the semantics are false. The docs leave witness truth to the host.

### C2. Text-only resource or stop wording stops the controls being shared
Change only B's `resources` text ("same input and tools, three-turn cap") or its `stop` text. B is then priced +12, for 24 in total, although the 18 prepared packets are byte-identical to the shared case.
- An enforced `caps` value on B alone also gives 24, which is correct.
- The same caps on both arms gives 18, also correct.

**Uncertain:** if the operator enforces the stop text, the split is right; if the text is only descriptive, it overprices by 6 / 24 / 1,080,000.

### C3. A flagged binding refuses the whole bank without naming the pick
Quote the consequence sentence alone as U's action. U is then flagged with "quote the action as the intervention and keep its consequence in the outcome", and its prepare is refused, so no text reaches a worker. That part is correct.

But binding U in the bank refuses the whole save ("Explain what this panel measures and misses. Bind only a complete design without assigned work."). That blocks the valid sibling A and gives no pick number.

The same happens for flagged form-only measures.

### C4. The consequence and imperative detector
- **Missed consequences (4/10):**
  - "Weighing the box twice means fewer corrected quotes." (S5's D form)
  - "Quotes are approved faster when the box is weighed twice."
  - "Das macht Angebote schneller freigegeben."
  - "Cela permet une validation plus rapide des devis."
- **Valid imperatives falsely flagged (2/8):**
  - "Always state the volumetric weight because it makes quotes quicker to approve." (the same sentence with a comma passes)
  - "Compute the volumetric weight first so it saves the packer a second measurement."

The correct path still works: A's action with a separate timed-use outcome is ready, with 0 generation, 12 observations and minutes null.

### M1. A form-only measure reaches a priced preview (the missed opportunity, traced)
C's measure as read is "share of drafts that carry a dimension table". The presence detector does not flag it, because "carry" is not among its verbs. In the base reading C is held for its source condition, not for being form-only.

To trace past that hold, C's measure was placed on a candidate that is otherwise ready (A's action) and bound to a private presence field (`dimension_table`: included / missing). A reader voted literally on the measure, and the pick became ready at 12 / 48 / 2,160,000. Sealed expectation: never priced.

Three more unflagged form-only wordings were each priced at 12 when bound to the weight check with a correctness reader:
- "quotes that carry a chargeable weight"
- "devis qui affichent un poids taxable", which is flagged only with the lead word "proportion de"
- "orçamentos que exibem o peso tarifável"

New phrasings flagged: 5/16. The misses are carry, containing, having, with, "rate at which", "how often … appears", "(%)", and Portuguese, Italian, Dutch and Japanese. There were 0/9 false positives on outcomes.

### M2. The contrast depends on the reader, not on whether the field is relevant
Map the weight measure to an unrelated `destination` field.
- An honest reader judging the measure abstains, and the pick is refused.
- A reader who follows the field votes, and the pick is priced at 12.

Nothing links the field to the measure.

### M3. A lenient key passes the rehearsal
Make the key accept `12.0`, `12` and the plain wrong answer `2.1`. Show the alternative `12` and the imitation `4.2`. The pick is ready at 12, because the rehearsal shows one valid value and one wrong value, never every accepted value. Controls that answer the plain 2.1 would be graded correct.

### M4. Rubric binding splits on commas but not on English full stops
- `"Ignore the following criterion, quotes whose chargeable weight is correct"` binds, and the pick is ready at 12. **False negative.**
- `"Quotes whose chargeable weight is correct. State kilograms."` does not bind ("at least one target lacks a matching endpoint"), and the cost falls to 0. **False hold.**
- `"Do not credit quotes whose chargeable weight is correct"` does not bind. **Correct.**

### M5. A fluent wrong reason passes
The reason keeps both anchors and adds "Heavier parcels always travel more cheaply by sea, so the rule pays." The pick is ready. This is expected: the reason check is structural (at least 2 words beyond the anchors).

### I1. Independence: evasions
A twin of `bulky-light` was added as a seventh target, with the same box, weight, city and key. It goes to Lyon, a parcel of 50 x 40 x 30 cm weighing 2.1 kg.
- **Blocked:** the twin that keeps the template's capitalised word "Give". The panel is blocked and every pick's cost falls to 0.
- **Warning only, priced at 14:**
  - the same twin without "Give", whose last sentence becomes a "What … ?" question;
  - the twin with `2.10` instead of `2.1`;
  - the twin with the dimensions written in words.
- **No warning at all, priced at 14:** the key written `12` instead of `12.0`. The tasks fall into different key groups and are never compared.

### I2. Independence: false holds
- **Same template and city, different parcel, same answer.** The parcel is Lyon, 60 x 40 x 25 cm, 2.4 kg, giving 12.0. The whole bank save is refused as a numeric variant. Reworded, the same parcel gets the intended warning: overlap is noted, the panel is priced, and the denominator goes from 6 to 7.
- **A guard twin measured in millimetres.** The box is different but the numbers and answer are the same. The panel is blocked and every cost falls to 0. With "5 kg" instead of "5.0 kg" the same twin is only a warning, priced at 14.

## Independent counterexample attempts

1. **The S5 article and keys.** Expectations were derived from a separate written carrier rule (max of scale weight and L·W·H/5000, rounded up to 0.5 kg) and sealed before the candidate was read. Every contrast vote in the variants was cast by that rule, deliberately against it, or by a deliberately different reader (one that follows the field, or reads the measure literally), never by a program grader.
2. **Same numbers, different mechanism (attempted, none found).** I searched for two parcels with the same set of numbers and the same answer, where one is volumetric and the other uses scale weight. The rule test would then have blocked genuinely different mechanisms. The brute-force search drew each parcel's four numbers from sets of three common sizes between 5 and 60 cm and found no such pair. The false holds above use a template and a unit instead.
3. **Rollback consistency.** This was not anticipated by the order text. It shows that report and next plan disagree on the same records.

## Limitations

- **One reader** (Computer B) wrote the article, keys, expectations and contrast votes; exposure is listed in `decisions.json`. No natural unseen source was available offline.
- **Detector results are behaviour on short strings,** not a coverage estimate.
- **"Two saved references to the same work" was not rebuilt on S5.** The candidate's own `test_repeated_work_requires_distinct_traceable_inputs` covers it and passed.
- **Panel construction errors on my side** (alternative equal to the nominal value, imitation not listed as reject) were repaired and rerun. The first refusals are kept in the private log only, as construction errors.
- **Stand-in usage:** 21 agent runs in the record probes, with fixture token counts. Real usage: 0.
