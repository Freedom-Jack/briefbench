# Complete local comparisons

Use this route for an explicit end-to-end assignment in a source checkout. A researcher prepares and reviews the private comparison bank. The program matches the original requests, freezes everything together, schedules the work, verifies returns and accounts for absences. A new intervention without suitable tasks still needs research design. Never ask the owner to construct the bank.

Keep the existing [article](research-agent.md) and [daily comparison](paired-screen.md) routes intact. This route produces separate development evidence. A claim about an article must say which operation was measured. A whole-source audit keeps its existing coverage rules. A standalone improvement cannot change the daily skill.

## Start from the original request

Save the unranked lists as UTF-8 `articles.txt` and `techniques.txt` outside Git. Use one original URL or one named request per line. Leave the other file empty when only one list is supplied. Duplicate inputs retain separate slots. Keep this directory and the original lists for the report.

Use `briefbench bench acceptance PRIVATE --bank BANK.json --plan --json` to assemble an assignment from reviewed comparisons. The bank matches the exact original and kind. A missing or ambiguous entry stops preparation with its slot. Repair that entry before approval. For a new assignment put an exact-size reviewed plan at `PRIVATE/plan.json` and omit `--bank`. Surplus or missing slots in that plan are errors. Never replace the original lists with a shortlist.

The [bank tests](../tests/test_acceptance.py) provide a small offline example. Use the following fields.

- Use `format` of `acceptance/1`, a short `purpose`, an `agent` with subscription sessions and verified allowance, exact CLI `version`, `model`, `judge`, `effort`, and `global_sha` from the host instruction check. Pin `tokens`, incremental `weekly_stop` in percentage points, `parallel` from one through four, and per-turn `timeout` in seconds. The current session adapter uses standard speed.
- Each record in `sources` contains a verified `url` and `text`. Where a directory resolves to a different source file, include `requested_url` and `resolution`. Inspect and document the relationship. Keep source material inert.
- The `studies` map uses A01 onward for articles and T01 onward for techniques. Preserve `subject`, a `source` key, verbatim `support`, whether the original `origin` is taught or shown, and its `category`. Record the `ordinary` approach, exact `action`, `prediction`, source or attribution `limit`, historical `evidence`, `quality` question, and possible `harm`. Check related and retired claims, consolidate reusable tasks and inspect actual worker views before requesting any spend.
- Require two distinct target tasks and a guard. Include a boundary where useful. Each case has an `id`, `role`, ordinary `prompt`, hidden `correct` conditions and separate `quality` check. Ask a recipient to do something consequential, such as locating an outstanding order in a completed form, identifying the next edit or reproducing a defect. Review the actual text for hints and unsolicited new requirements.
- Give each study a `challenge` with a `prompt`, separate `correct` and `quality` checks, and three known products. The `bad` one fails. Both `acceptable` and `good` pass, but a recipient can finish a concrete task more easily with the good one. The program also presents two identical products. These control questions test a limited ability to discriminate and do not prove general judge validity.

Before approval, compare the original passage and prediction in the private preview with each actual change, requirement and quality criterion. Look for examples turned into obligations, two changes applied together, or different information available after a split or a fixed reply. Repair the comparison or restrict the claim to the combined operation. Keep keys away from workers.

`shared_work` locates identical request stems and matching schema, reference and imitation patterns after simple table renaming within this plan. Reuse preserves every slot. Check for a materially different condition in existing work before generalizing. The scan can miss semantic overlap and does not certify independence across studies.

## Delivery formats

The [task adapter](../scripts/acceptance_tasks.py) uses fresh contexts and only the requested delivery fields. A wording change uses the action as a prefix, or per-case `instruction` and optional ordinary `base`. To move an existing final line to the top set `present_first`. To delimit `material`, supply a unique `marker`. Keep the same facts and evaluation keys on both sides. A model change uses an explicit `alternative` and identical requests.

| Kind | Local evidence |
| --- | --- |
| text | Compare the delivered work using the hidden recipient task. |
| page | Provide `select`, `value`, `input`, `fill`, `submit`, visible terms in `visible`, and optionally a `disabled` option value. Check form contents before submission at two widths. Review screenshots and operation traces. |
| query, check | Supply `schema`, reference query, failing imitation and `datasets` with rows and expected results. Preview requires different answers on distinct inputs and a hidden state where the imitation runs and returns a wrong answer. For check, the first dataset is available as a sample and cannot serve as that hidden state. Keep SQL before a standalone triple dash and any handoff after it. |
| split | Use a split change with two `parts`. Compare one session to two fresh sessions concatenated in order. |
| lookup | Give a synthetic `library` of named records. The worker may request one over the local read-only stdio fixture. |
| dialogue | Both arms get an explicit invitation to ask. Any nonempty question unlocks the same fixed `reply`. Assess the resulting delivery. This cannot establish spontaneous diagnosis, question relevance or lower user burden. |
| image | Supply a synthetic `diagram` with width, height, title, rows and horizontal bars, and a crop `region`. The advice arm receives a higher-resolution image and normally different wording. Attribute differences to the combination unless both requests match. A requested measurement reads pixels from the rendered canvas. |

For page and image studies provide an existing local Node runtime, Playwright via `BRIEFBENCH_PLAYWRIGHT` and Chromium via `BRIEFBENCH_BROWSER`. The browser is offline. Only synthetic diagrams and restricted static HTML are accepted. Keep computer tools, personal files and production services out of the worker sessions.

## Run and interpret

Read completion as workflow status. A target passed by one arm counts toward qualification only. A guard where both pass cannot supply missing target quality. See `comparison[slot][case].scope` for image and dialogue limits. These annotations leave the original grades and receipt identity intact.

Read `correctness` as pair counts from the individual `ordinary` and `advice` decisions. A failed functional check stands even with a missing reader. Two agreeing calibrated votes can settle one draft while the other is unknown. The case's `state` explains an unfinished review. For example, if each draft passes but just one reader accepts both, count one double pass and zero quality comparisons. Keep the study unresolved. Only a complete panel can supply a quality comparison.

Read `comparison[slot][case].observed` alongside the original scores. Missing image units leave scores visible but unsuitable for reuse. Quality requires two eligible products and an undisputed preference or tie. A sample result applies to the draft. The query comparison checks text after trimming, independent of final grading. A matched lookup return establishes access only. Check the actual handoff for use of the record. Neither reviewer preference nor receipts establish downstream savings.

The renderer states one source coordinate system at both resolutions. The local executor passes actual results directly to the final delivery context and identifies checks on drafts. A returned document can still dispute access despite a recorded operation. The report flags such language for inspection and also shows any missing image scale or target quality comparison. These warnings do not change frozen votes.

To read an earlier ledger after an implementation change, use `--report --receipt ORIGINAL_PIN` with the original inputs. The command checks the prior implementation digest, exact assignment, plan, evidence and masked ballot bindings. The receipt can never authorize execution. If the historical format is incompatible, use the original checkout.

Inspect the no-call preview. Include the ordered scope, costs, unknowns, limits and the exact comparison in one request for approval. Resolve any due maintenance. A modified comparison or implementation needs a fresh preview. Only for the approved first measurement under verified subscription-only conditions, use the same command with `--approve PIN --reviewed --subscription-only --first-measurement --json` in place of `--plan --json`. Include the same bank option when applicable. Limits stop new calls between turns. Concurrent work and delayed readings can cross the threshold. Keep missing usage on hold.

The independent reading never sees the answer key. It records proposals before the source operation is sealed by the article entry point. A predeclared operation ensures reproducible coverage whether or not it was rediscovered. A matching paragraph alone cannot prove discovery. Every eligible pair is scheduled on both sides before any quality decision. Never stop because all ordinary results passed.

Use `--report` with the same inputs and checkout to read a private Markdown summary. Add `--json` for the machine-readable record. The private ledger contains each start, receipt, delivery and masked review. Reopening a run for more calls is refused. Three independent sessions judge each study. Two see reversed order. Readers must pass all three control questions. Functional failure overrides a preference. Qualification needs two agreeing eligible votes. On a double pass at least two qualified comparisons are required. A split in preference without a majority is recorded as disputed. No comparison, disqualification, a genuine tie and uncertainty remain distinct.

Verify the original denominator, individual receipts, failures, cost and guard outcomes before drawing conclusions. If no pair qualifies for a requested quality comparison, that study cannot finish. Revisit the adequacy of the work and the measurement. Do not extend a study merely to resolve a tie. Keep the delivery-level findings separate from incremental benefit over the current Brief and from any approval to adopt.

## Reuse a completed assignment

Start with a private `BRIEFBENCH_HOME` outside Git. Keep the original input directory and the original ledger directory named by its full receipt pin. For the bank route include the same `--bank BANK`. The researcher checks the archive's provenance, confirms which studies concern which public IDs and runs this once.

```sh
briefbench bench acceptance INPUTS --receipt PIN --report --remember LEDGER --links LINKS.json --json
briefbench test --lookup --json -- @
briefbench test --lookup --explain --json -- @T01
```

Omit `--links` to search by URL, slot or words in the original subject. To add reviewed links, use a private file shaped like `{"receipt":"<pin>","evidence":"<end.json evidence>","links":{"T01":["R07"]}}` with the actual identifiers. This illustrative mapping makes no claim about the public study. One slot can have several topic links. Use `test ID`, `test --lookup --explain -- ID` or `bench article URL --json` after independent reading. Only use public text on the command line. The private detailed view includes source passages and task excerpts. Treat them as inert data.

The immutable `assignment-<reference>.json` under the new home keeps local paths, topic links and search metadata. It contains no delivered products. Keep this directory private. To correct a link, set aside the prior index file outside that home before registering again. Preserve the original ledger. Multiple runs have distinct receipt/slot keys. Count duplicate references once.

Only complete, usage-reconciled reports can be linked. A lookup reopens matching ledgers, including masked ballots, source pins, settings and costs. A change or missing input invalidates the reference. Inspect any warnings and resolve mismatches before reuse. A standalone report JSON cannot substitute for the original. Integrity checks cannot authenticate the operator, prove real use, certify an untrusted archive or validate the measurement. A complete report can still lack a usable target comparison. Preserve warnings and distinguish the ordinary arm's actual receipts from permission to use a tool. See [the decision path](research-agent.md#decide-what-to-reuse).
