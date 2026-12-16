# Observations · 20261216-000310-1462

Pin `9eabea1`. Baseline `ef38da4`, used only for identity and diff checks. All checks were offline, with synthetic records, repository fixtures, stand-in agent CLIs, and HOME and BRIEFBENCH_HOME in temporary folders outside both repositories. No inference, no real agent CLI, no account access and no product edits.

Every result here is offline correctness. None of it is evidence of efficacy. The only actual aggregates inspected were the two CSVs already returned in exchange commit `e6827b3`, read-only, in step 5. Everything else used synthetic data.

Numbering continues from the previous return: D1 and O1 to O4 were used there.

## Defects

**D2 · Check-scored round cards relabel the "95%" interval as "95 pp" (low: display only; numbers are right).**

- Where: `site/app.js:1274-1280` (`roundCard`). `band()` builds `" · 95% " + low … high`. For `scoring === "check"`, the whole estimate string then goes through `replaceAll("%", " pp")` (Chinese `" 个百分点"`).
- Reproduce: build the page with `briefbench bench campaign --offline NEW.html`. Serve it on 127.0.0.1 or open it over `file:`. Open Brief, then load a `brief-report/1` file whose round has `scoring: "check"` and a `difference_interval`.
- Expected: `+N pp · 95% low pp … high pp`, or an equivalent that keeps the confidence level as a percentage.
- Actual: `+N pp · 95 pp low pp … high pp`. In Chinese the label reads "95 个百分点".
- Also seen: on the same card the harm-check line keeps "%" while the rows use "pp". The units are therefore mixed within one card.
- Pick-scored cards are unaffected, because they skip the replacement.
- Possible fix (not applied): apply the replacement to the estimate and to the interval values before adding the "95%" label.

No other defect was found in the suite, the probes of steps 2 to 6 or the browser checks.

## Fixed since the last return (ef38da4)

- **D1 (data and runs folders clash).** On both Pythons, `test_a_data_folder_that_clashes_with_the_runs_folder_is_refused` passes. The CLI exits 3 before any trial. The message (`src/briefbench/cli.py:513`) names `BRIEFBENCH_HOME` and the runs folder. No trial row is written.
- **O2 (provenance of recovered counts).** This was checked on the local return from `e6827b3` (`coverage.csv` and `comparisons.csv`) plus a synthetic review file. The return has 102 entries, 126 record rows and 22 unnumbered rows, which are excluded. Recovered counts appeared for F08, F10 and H01/I01. Their labels:
  - F08: the row and its comparison card read "Earlier counts from public record". The earlier-run details read "From matching public record".
  - F10 and I01/H01: the row and its comparison card read "Counts from matching public record".

## Observations (not defects)

**O5 · The `--brief-report` refusal points to a review that cannot proceed yet (low: wording; the refusal is safe).**

- Where: `src/briefbench/cli.py:1429`. The guard is `any(score.review_queue(study, entries))`. `review_queue` returns a `(queue, reason)` tuple, so a reason string with an empty queue also counts as outstanding.
- Reproduce, case 1 (synthetic sampled stand-in study, fixed 6 trials, sample 3, 4 trials logged):
  - `briefbench review --experiment sampled` says the 3 briefs are drawn once all 6 trials are in (4 so far).
  - `briefbench score sampled --brief-report` exits 2 with "Complete briefbench review --experiment sampled before exporting outcomes."
- Reproduce, case 2 (sampled study with one single-arm run):
  - `review` says single-arm runs need every brief reviewed and the sampling policy cannot select them.
  - The export gives the same "Complete briefbench review" message.
- Expected: the export repeats the reason that `review` gives (wait for the remaining trials, or the runs cannot be selected).
- Actual: the export tells the user to complete a review that has nothing to review yet. Nothing is exported, so outcomes stay hidden.
- With a complete review, or no review policy, the export works as documented.

**O6 · A skill folder that holds more than SKILL.md can never hold an adopted incumbent (informational; pre-existing).**

- An example is the repository's own layout: `SKILL.md` plus `agents/openai.yaml`.
- `maintenance.incumbent` compares the folder hash with `B1-copy`. `brief_drafts` requires `single_skill_sha256(SKILL.md) == treatment_sha256`. Both can hold only when the folder has one file.
- The baseline refuses the same setup with "verify adopted incumbent and rollback". The behavior is not new on this pin.
- Limit: step 2's incumbent case therefore used a single-file folder fixture.

**O7 · A trailing newline in the frozen manifest is tolerated (informational).**

- Appending a newline to `experiment.json` does not trip the lineage check, because the manifest is compared by parsed content.
- Ledger lines are compared byte by byte: a blank or trailing line in a ledger is refused.
- Semantic changes to the manifest, the ledger and the control ledger were all refused.

**O8 · Stand-in tests fail when the temporary folders sit under an agent CLI's private scratch area (informational; environment).**

- The bench treats such areas as private places and scrubs them from the agent environment, as designed.
- When HOME, the data folder or pytest's base folder sat inside such an area, the stand-in agent lost its call-counter variable, so two probe tests failed.
- With all temporary folders in the system temporary folder, every test passed. The reported counts come from that layout.

**O9 · The desktop browser pane opens local files as `data:` URLs (informational; tooling).**

- The page treats a `data:` URL as hosted mode, which shows the read-only example.
- Direct `file:` opening was therefore checked separately, in headless Chrome 159 with a throwaway profile and every outside host name mapped to an unresolvable address.
- Over `file:` the page booted in local mode and requested only the file and its own download blob. No exceptions were raised.

## Limitations

- **Hosted mode.** It keeps the JSON plan/report picker; files are read in memory only. Only the rewrite text check is limited to the read-only example. This matches the documentation.
- **Clipboard.** The pane denied clipboard access, so only the copy fallback (the command text is selected) was exercised.
- **Windows.** The two native-Windows share-mode tests were skipped on macOS on both Pythons. They are unavailable here, not passing.
- **Interactive protocol hash.** It changes on this pin (`0778f9e7` to `a43dc566`), because `cli.py` and `treatments.py` changed. An old-protocol pool is refused and left byte-identical; it needs its own earlier checkout. That is the intended "no retrofit" behavior.
- **What was not checked.** The real host, account, subscription share and efficacy are outside this order. `subscription_share` is `null` in every export.

## Scope notes and deviations

- **Bytecode cleanup.** Suite subprocesses and one isolated-mode hash command left bytecode in `src/briefbench/__pycache__/`: 31 files in the pin and 24 in the baseline. They were removed after a `git clean -ndX` dry run. Both checkouts are clean at their exact commits afterwards.
- **Temporary preview entry.** A loopback preview entry was added to a local launch configuration to serve the page copy on 127.0.0.1. The file was restored byte-identical and the server was stopped.
- **Headless browser.** Headless Chrome was used only for the `file:` check, with a throwaway profile and outside DNS blocked.
- **Working files.** The probe files and logs stayed in an ignored local working folder and were not returned. Test HOME and BRIEFBENCH_HOME stayed in a system temporary folder outside both repositories.
- **Probe corrections.** Some probe assertions were corrected and rerun before their final pass:
  - Step 2: a manifest newline was replaced by semantic edits.
  - Step 3: the pairing refusal comes earlier than expected, and the dependency check needs a real dependency file.
  - Step 4: the held split became 5 / 3 / 12, and a stand-in builder option was added.
  - The final counts are reported, run on both Pythons.
- **Order scope over the pin's handoff.** The pin's handoff instructions ask for host checks and source preparation after regression. This order limits the work to offline checks, so none of that was done.
