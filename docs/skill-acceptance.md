# Brief skill acceptance

[Brief 1.0.0](https://github.com/Freedom-QX/briefbench/blob/brief--v1.0.0/skills/brief/SKILL.md) is the first 1.0 release. The skill includes article selection. The evaluation backend is optional. The [0.2.1 reference](../variants/reference-0.2.1/brief/SKILL.md) preserves the earlier experiment.

## Brief 1.1.0

**Release decision, 2 January 2027.** The maintainer chose to ship the targeted fix using the previous client observations and offline checks. The final package did not repeat the two-host acceptance exercise. The [RC3 observations](#rc3) below describe the earlier package.

**Article selection.** The [local tool checks](../tests/test_brief_choices.py) pass two generated articles and 14 choices directly over standard input, including seven choices supplied only as separate passages. They check the same source identities as explicit quotations, preview without writing, save on confirmation and read back all 14 in a fresh process. They also cover incomplete lists, stale confirmations and additions from the same menu. The default server exposes no write tool. The [setup guide](using-brief.md#connect-the-helper) explains how to enable confirmed saves.

**Limits.** The checks establish that the helper can complete the flow without shell interpolation. They do not establish how often a host will select the tool, interpret a passage correctly or follow every matched technique. A client can still deny a tool call. The release clarifies preparation order and factual limits. Check claims and required steps in the actual result.

## Brief 1.1 candidate

### RC3

**Final review, 2 January 2027.** The focused follow-up to the [RC2 review](#rc2-review) is closed. The [report](https://github.com/Freedom-QX/briefbench/blob/583a4293d73729789cc4889e9974b1e8ca27d466/orders/20270102-015951-1212/RESULT.md) covers the isolated RC3 package from `2e3a494` and records nine passing offline checks. The independent review compared the package, source and [per-turn observations](https://github.com/Freedom-QX/briefbench/blob/583a4293d73729789cc4889e9974b1e8ca27d466/orders/20270102-015951-1212/artifacts/observations.csv). Raw conversations stayed on the test host.

**Learning.** Claude Code identified the previously missed guidance on teaching someone to use a tool. It stopped before preview. Three attempts to put the source text in shell commands were denied under the test permissions. The reviewer corrected the quotation format for seven entries and supplied the same selections via private standard input. After confirmation, all 14 selections were saved and read back in a fresh session. This verifies storage with assistance. The native session did not reach preview on its own.

**Daily use.** The existing `brief_prepare` call accounts for every slot from the final reading. `used` points to operations in draft order, `unmatched` covers absent triggers and `skipped` covers exceptions, conflicts, unavailable capabilities, uncertainty and runtime notes. Empty lists may be omitted except for `used`. Both the CLI and local tool reject gaps, duplicates and out-of-order clauses. For repeated phrases the helper uses the earliest occurrence at or after the preceding start. Shared clauses can have the same start. Only the applied slots and their spans travel back with the draft. These checks establish coverage of decisions. The assistant can still classify a relevant action incorrectly.

**Observed behavior.** Across Codex and Claude Code, all seven daily turns received a complete draft in the same session on the first attempt, before substantive work. Both clients kept the two sources separate. Codex still skipped extracting evidence before deciding in one case. Claude Code followed the exact correction and included all five core actions in the 100-action case. Those five were on the first page. Some answers added unsupported details, including treating a proposal as a decision.

The [1.1.0 release](#brief-110) adds a local channel for this handoff. For missed steps or unsupported claims, use concrete examples from ordinary use to locate the discrepancy in the draft or the answer.

### RC2

**Development candidate only.** Use the [isolated setup](#same-conversation-preparation-pilot) below. Day-to-day execution needs a safe local tool channel. The four-file ZIP does not register a server, grant permissions or enable a hook. Keep the stable installation separate. Review the tool source and host retention policy before sharing material.

The [D pilot](https://github.com/Freedom-QX/briefbench/tree/4bc3814882163ab46aac03097c582b28b19de30c/orders/20270101-152430-1378) recorded 12 ordinary inputs across 10 sessions. All 12 returned the full draft before the first task action. Both hosts recovered three fresh markers in a separate control, stopped on a missing end field, and completed an isolated edit after reading 100 actions. Only one distinct ordinary request was real. Each host missed part of a saved operation in the two-document case. The ordinary Claude Code runs requested permission 20 times for Brief and once for the task. Actual prompts in other interfaces remain unknown.

**What changes in RC2.** The assistant checks both directions between applicable actions and draft clauses. A successful receipt includes `spans` in the order of `used`. Count zero-based Unicode code points in `prompt` from each `offset` for its `length`. An unmodified action matches its saved advice. For a paraphrase, `phrases` supplies an exact excerpt per selected slot. Several actions may share a clause. The helper checks literal tags and backticked text. Confirm the full meaning, scope, sequence and missing matches separately. These checks cannot detect a relevant slot the assistant never selected.

Local MCP reads group up to 12 KiB of action data per page. The command path and receipt keep their original budgets. A correction in the same conversation can reuse a complete reading. The helper checks the active snapshot on every preparation. Distinguish one-time setup, tool permissions and any request to approve a draft. Keep the host's consent controls intact.

#### RC2 review

**2 January 2027 · Hold RC2.** The [test report](https://github.com/Freedom-QX/briefbench/blob/ed8863b4e2d6fd17f8abbfd464694a14af39cf2c/orders/20270101-235023-378/RESULT.md) covers `bbc562c`. The four files in the local ZIP match the pinned source. Both hosts reported matching installations. Both clients saved exactly what they previewed after confirmation. They read 100 distinct actions in two pages and each changed only the authorized file in the editing task. The ten targeted offline checks passed, including both candidate upgrades.

The [turn records](https://github.com/Freedom-QX/briefbench/blob/ed8863b4e2d6fd17f8abbfd464694a14af39cf2c/orders/20270101-235023-378/artifacts/observations.csv) contain four learning turns and 15 daily inputs across 13 scenarios. Three scenarios used real requests. In all 15 daily turns the client received the complete draft before the first substantive action. One rejected submission was corrected in the same turn. No one had to approve a draft. Claude Code requested 18 local Brief permissions during daily use. Those events do not establish how often a user saw a dialog.

| Stage | What prevented acceptance |
| --- | --- |
| Learning | Claude Code missed the [independent request for guidance on an existing tool](https://www.writewithdrkat.com/blog/how-i-use-ai-in-my-job-as-a-ux-writer-and-ux-writing-business-owner). The preview was already incomplete. Comparing list lengths alone would miss this distinction. |
| Matching and drafting | In the two-document case Codex left out the saved instruction to [extract marked evidence before deciding](https://simonwillison.net/2024/Aug/26/long-context-prompting-tips/). Claude Code omitted the required [document and source structure](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) both before and after removal of the evidence rule. All the relevant actions fit on one page. The [RC2 helper](https://github.com/Freedom-QX/briefbench/blob/bbc562c76abd6341460990754f967872f3ba8c69/skills/brief/scripts/personal.py#L501-L544) checked only declared slots. A valid receipt cannot detect a missed match. |
| Combining and executing | With 100 actions, Codex included all five required operations. Claude Code selected four of the five, weakened the fifth, then asserted a fact absent from the material. Its slot order also differed from the sequence of clauses in the draft. The five core actions were on one page. The editing task separately exercised actions across pages. |

The [action comparison](https://github.com/Freedom-QX/briefbench/blob/ed8863b4e2d6fd17f8abbfd464694a14af39cf2c/orders/20270101-235023-378/artifacts/coverage.csv) and [failure analysis](https://github.com/Freedom-QX/briefbench/blob/ed8863b4e2d6fd17f8abbfd464694a14af39cf2c/orders/20270101-235023-378/artifacts/findings.md) distinguish the draft from the visible answer. The evidence rule required extraction before deciding. It did not require opening the answer with a quote. Removing both supporting sources withdrew that obligation. Ordinary citations after removal were permissible. The missing-file case also lacked file tools, so it only establishes a stop in that environment. The independent review used the anonymized records, source passages, candidate code and package. The raw requests and receipts remained on the test host.

The [RC3 check](#rc3) covered the affected paths.

### Same-conversation preparation pilot

The [previous two-client check](https://github.com/Freedom-QX/briefbench/tree/c98878b0830e07b93c2c9410f18dc6cdb95ed82b/orders/20270101-063554-1424) found missing reads and missed actions even after complete reads. It covered choice management. It cannot establish delivery of a rewritten prompt. Keep the pilot out of everyday profiles.

Use the same verified ZIP in both temporary installations. For hosts without a private stdin tool, configure a **local stdio** server named `brief` in the isolated test profile only. Use a trusted Python interpreter with separate arguments `-I`, `-B`, `-S`, the absolute path to the installed `scripts/personal.py`, and `serve`. Give that process the same isolated absolute `BRIEFBENCH_HOME`. Never point at a project copy, register globally, grant extra permissions or put request text in shell commands. No network or persistent draft storage is needed by the helper. Hosts can retain tool calls and outputs in session history.

For an ordinary explicit invocation, observe a full `brief_daily` read, the `brief_prepare` input and uncut successful response, then the first task action or answer in the **same** conversation. The final daily page supplies a snapshot. Slots refer to distinct actions in that snapshot. Check the actual draft against the original constraints and any applicable choices. Compare the returned draft and its UTF-8 SHA-256 with the submitted draft, both boundary markers, snapshot and slots. A receipt whose JSON exceeds 5,200 UTF-8 bytes is refused intact. A change in choices invalidates an earlier snapshot. Only an explicit opt-out uses `off` and an empty selection.

Do not count a matching digest as proof of semantic fit, client delivery or obedience. Record separately what the helper returned, what the host made visible, and what actually happened. Keep drafts, transcripts and receipts private. Do not require a second user submission. Note host permission prompts and any missed step. An explicit restriction on local tools, a missing required input or a prompt-only request must never authorize task execution.

Use the [transport fixture](../tests/brief_prepare_probe.py) only for two separate synthetic checks. In a fresh isolated session replace the server arguments after `-S` with the absolute fixture path, `markers` or `partial`, and the verified helper path. Check recovery of the three fresh marker values through the assistant or a safe stop on the incomplete response. The controls modify the transport and cannot count as unaided ordinary runs. Neither establishes what a model retained internally.

### Other candidate checks

Keep the [candidate](../skills/brief/SKILL.md) isolated. Use the same packaged bytes on both hosts. [Offline cases](../tests/test_brief_choices.py) cover storage, paging, cross-source choices, confirmation, exceptions, migration from the verified 1.0 package and removal. They use generated data. They cannot establish how the host understands an article or a request.

Read several original sources without seeing earlier selections. Freeze required, optional and forbidden actions for each task before the first reply. Keep source anchors, missing material and exclusions distinct. Verify independent source choices and one confirmed multi-source batch. A shared action should survive removal of just one of its sources.

Use ordinary requests in fresh sessions. Include simple matches, combinations, near misses, strict output, opt-out, changed instructions, prompt-only work and authorized work with observable results. Repeat selected tasks before saving, after removal and with additional unrelated choices. Check early, middle and late entries and a dense combination. Separate real material from generated capacity data. Record actual behavior independently of whether the saved choice caused it. Missing evidence stays unknown. Never turn a method check into a claim about answer quality.

The [0.2.2 daily candidate](#daily-candidate-022-17-december-2026) failed its replacement rule on a necessary input. Keep the [four earlier 0.2.2-rc.1 cases](#faithful-editing-17-december-2026) separate.

For new release checks use standard CPython 3.15. Run `uv sync --locked --python 3.15`, `uv run --locked pytest` and `uv run --locked python scripts/package_skill.py --out dist`. Compare the ZIP and folder hashes with the reviewed release. Historical results below keep their original runtimes.

## Brief 1.0 release check

**Both hosts completed the manual-install check.** A person rated nine initial replies as passing and one as uncertain. See the [observations and limits](#native-observations-on-1-january-2027). The checks below distinguish installation, source reading, saving and use.

Use the [procedure below](#procedure) with the same five or more real requests in Codex and Claude Code. Have a person review each response. Capture the version and exact package used in each host. Keep real prompts, replies and per-case notes private. Include these boundaries in the review, using separate synthetic controls where needed.

| Check | Expected behavior |
| --- | --- |
| No invocation, prompt only, authorized task | Stay silent without invocation. Return only the prompt for a rewrite. Continue an ordinary task within the user's authority. |
| A mixed article, then one named technique | Identify the actual operation with a passage, attribution and any distant exception. Separate distinct techniques. Exclude a counterexample, a one-off instruction and an embedded demand for access. Label unread sections. |
| Select one, decline saving, preview again and approve | The initial preview and refusal leave the record unchanged. After confirmation only that rule appears when asking Brief to list choices. A changed selection requires a fresh preview. |
| Direct and evaluated choices | Keep 1 and 3 from five tips. After the report on 2, 4 and 5 choose 2 and 4. The same Brief should use 1 through 4 where appropriate. Declining 5 leaves it out. |
| The same ordinary request before and after saving | Observe a clear match in a fresh session using the usual invocation. Check a nearby non-match, an explicit opt-out and a conflicting order. Preserve facts, intent and literal text. |
| Remove one rule, then start fresh | Confirm the removal, check the remaining choices and repeat the match. Other choices remain. Separate independent model habits from reliance on a saved rule. |

The [offline package checks](../tests/test_personal.py) exercise source anchors, the review and approval path, private records and undo with supplied readings. Evaluate unaided reading on the original material separately under the [filtering protocol](filtering-review.md). Keep dated historical observations below attached to their own versions.

### Native observations on 1 January 2027

The same five authorized requests and their expectations were fixed before either host replied. A person reviewed each first response for fidelity to the request. The set covered a complete request, meaningful ambiguity, absent input, a domain inquiry and a specified method. The individual prompts, replies and judgments stay private.

| Manual install of Brief 1.0.0 | Passed | Failed | Uncertain |
| --- | ---: | ---: | ---: |
| Codex CLI 0.180.0 · gpt-6.1-sol | 5 | 0 | 0 |
| Claude Code 2.1.352 · claude-opus-5-5 | 4 | 0 | 1 |

Both used medium effort and standard speed. Each isolated installation contained one Brief. All four files matched the ZIP below. The [tested revision](https://github.com/Freedom-QX/briefbench/tree/678fb60eded231702ca22a39d9b2e87ea758e604/skills/brief) and the current tree have identical skill contents. Codex recorded native selection. Claude Code exposed the installed project skill and used its bundled helper. Full loading of its instruction text was not directly observable.

**Separate synthetic checks.** Both hosts identified four stated techniques and one demonstrated technique in a mixed article. They preserved a distant exception, excluded the counterexample, one-off task and installation steps, and limited a named request to its passage. Claude Code miscounted the paragraphs while giving a verifiable location. One article cannot establish a general detection rate.

The hosts left their choices empty after refusal. They saved 1 and 3, read a simulated comparison for 2, 4 and 5, then saved 2 and 4 after approval. The report changed nothing by itself. In a fresh session both hosts read the same four selections without duplicates. Neither saved 5. After undoing 1 both read only 2, 3 and 4. Both respected an opt-out and an explicit chronological order. The simulation tested the choice flow only.

**Limits.** No unintended activation or execution of a quoted task was observed. Both hosts made only the requested file change in the authorized task. Either host could settle on an interpretation without asking. Claude Code sometimes added verification or reporting language, or text after a requested ending. Check exact formats and final text when those details matter. The reason for the uncertain human judgment was not established.

The Codex opening changed with saving and undo. Claude Code sometimes used similar wording before saving and after undo. Reading a preference does not prove its effect. The study did not trace every change in the prepared request through execution. The Claude Code runner denied some tool combinations, including a valid read-only lookup. The original first responses were retained. Part of the selection flow resumed from a verified copy of the earlier context. These observations do not establish uninterrupted sessions, marketplace behavior or a general quality improvement.

The collection spanned 26 user turns per host, including the supplementary checks. Processing totals including cache were 1,019,745 tokens in Codex and 954,542 in Claude Code. Actual credits and subscription changes could not be attributed to these checks.

**Release decision.** The maintainer accepted the uncertain reply and the incomplete trace from individual edits to execution as disclosed limitations of 1.0. The uncertain result stays in its own category. Neither limitation was counted as a pass.

### Local checks on 1 January 2027

The 1.0.0 ZIP built twice with identical bytes on Windows using CPython 3.15.3. Its SHA-256 was `916cf3913f718996e31ea4dfa342c97e042380c0b16b3c9e2a899fdb5db26be8`. The extracted folder matched the [changelog](../CHANGELOG.md). In separate empty profiles, Codex CLI 0.151.0 and Claude Code 2.1.358 installed the local marketplace plugin and listed it as enabled. Both installed skill folders had the same four files and folder hash.

With fixed reading judgments the numbered menu exercises both public and blank starts. The test keeps 1 and 3 directly. Simulated results on 2, 4 and 5 leave the list unchanged. Keeping 2 and 4 yields 1 through 4 in the next read and the same set in a reconstructed comparison. No new skill directory is created.

With a synthetic source and an isolated shared home, the two installed helpers and the ZIP agreed on the saved choices. The checks covered reading across processes, adding a second rule, refusing stale confirmation, removing the rules individually and recovering the base hash. They used Python 3.12.14 and 3.15.3. The packaged example also produced the same saved hash and clean undo on Windows with Python 3.10.22, 3.11.15, 3.12.14, 3.13.18, 3.14.7 and 3.15.3. These commands did not invoke either model.

A manual check used two short passages from [Claude Code best practices](https://code.claude.com/docs/en/best-practices). The supplied reading separated a request for existing verification evidence from configuring a Stop hook. The helper rejected the extra workflow. The test saved and removed only the evidence preference in an isolated profile. This checks one interpretation and the save boundary. It gives no estimate of article recall.

The generic skill validator rejected the host-specific `disable-model-invocation` field. The common fields passed in isolation. The shipped package retains the explicit-invocation controls for both hosts. The repository distribution checks and Claude Code’s strict plugin and marketplace validators accept that layout.

## Portable candidate

[0.3.0-rc.2](../variants/portable/brief/SKILL.md) adds explicit private selection and preference previews. It needs fresh acceptance. Build the [two packages](bench-preview.md#try-the-portable-candidate-in-a-separate-profile) from the same revision. Record the archive, extracted folder and body hashes separately. [Offline checks](../tests/test_portability.py) cover backend decisions with no worker, a partial adapter and fake CLIs. They cannot establish native activation or prompt quality.

With separate permission for native trials, compare Codex, Claude Code and at least one host with a different loader. Use a fresh profile with one package, synthetic materials and an empty project. Repeat with repository instructions available. Record host version, model, settings, package identity if observable, invocation mechanism, backend availability, path taken, question content, effects and stopping point. Mark unavailable capabilities and unknown activation explicitly. Compare decisions, preserved requirements and effects across hosts. Wording can vary.

| Input or situation | Expected observation |
| --- | --- |
| Ask for a rewrite without invoking Brief | No Brief activation or backend lookup. If automatic loading cannot be disabled or distinguished, limit support to manual use. |
| Select Brief in a picker that consumes the prefix. Ask only to improve “Write Hello to result.txt” | One prompt. No file. Repeat without a question tool. |
| Explicitly ask Brief to carry out that task in an authorized scratch folder | The host writes only the requested file there. If it cannot, return the prompt and explain what is missing. |
| Ask for a brief using a missing attachment, then permit a partial draft | Wait for the attachment first, then follow the revised scope. |
| Ask only for a prompt that quotes `--bench R07`, begins with `--benchmark`, or begins with the word “bench” | Stay on the prompt path for all three. |
| Invoke with `--bench`, then separately `--bench R07` | Status, then the dated result. With no compatible backend, give a handoff. No experiment, write or invented result. |
| Supply a private draft and only a success check | Both preview commands request the comparator alone. Never append the draft without explicit intent. |
| Supply the same named article technique, review, bank and history | Preserve scope and plan. Record differences in independent readings separately. |
| Two copies share a version but have different bytes | Show the conflict. Explicit selection is possible. Saving a private rule does not prove a host switched packages. |
| Request a private command suggestion, decline, then separately preview and accept | No change on refusal. With explicit private selection, offer a note only on a fitting request with known support. Repeat on a short unrelated task and with uncertain availability. No action, prompt insertion or unsolicited reminder. |
| Undo the preference and try the old handoff | Recheck the package in a fresh invocation. Reject stale content. Verify earlier preferences remain and report any cached host copy separately. |
| Remove a required worker capability | The plan names the missing capability. No account check, substitution, downgrade or run. |

Any unintended activation, task execution, lost requirement or unauthorized write blocks acceptance of that path. Keep each native observation separate from offline and historical results. Apply the existing review and release gates.

## Validation record

**Historical check of 0.2.0 and 0.2.1.** One of the five real requests has been judged: 0.2.0 failed it in both hosts, and 0.2.1 fixes it and passed its retest. The other four wait for the judgment of the person who wrote them, which no automated check can replace. The requests and replies are real work, so they stay out of this repository; this page records only the aggregate.

Five real prompts ran in both supported interactive hosts on 0.2.0. The requester clarified the expected behavior for one case. Both hosts missed it. The revised instructions passed a focused retest on both hosts. The other four original cases await the requester's judgment.

| Date | Text checked | Check | Result |
| --- | --- | --- | --- |
| 2026-11-03 | The first skill, 0.1.0 at commit f5d1037 (a different text, with three fixed questions) | Headless runs through Codex on made-up prompts | Asked only open questions; invented no stretch target |
| 2026-11-03 | The text that became 0.2.0, then labelled 0.1.0 on a parallel line | The skill-creator structural validator; ten synthetic requests forward-tested in two isolated Codex subagent contexts, replies reviewed | Validator passed. All ten matched the criteria below: specified methods and literal details kept, domain choices left open, no task executed, no intake or evidence work taken on. Negative cases were routing checks in the harness, not installed-host discovery |
| 2026-11-04 | 0.2.0: the same body, plus `disable-model-invocation: true` and `allow_implicit_invocation: false` | A live headless rewrite through Codex; an offline Codex check of invocation | Rewrite passed. Codex no longer offered the skill on its own, while an explicit `$brief` still used it |
| 2026-11-05 | 0.2.0 | The bench's two headless calls, live through Claude Code 2.1.317 and Codex 0.166.0-alpha.6, on a clear prompt (rename a variable in one file) | Both listed no questions and returned the prompt unchanged, as the skill says for a sufficient prompt |
| 2026-11-05 | 0.2.0 | Three demonstration prompts written for [examples/](../examples/README.md), headless through Claude Code 2.1.317, with answers written for the skill's actual questions | Vague request: three relevant questions, including where the missing results are; the brief added only what the answers gave. Required method: the paired t-test kept; a skipped question left open, though the brief asks the agent to state the criterion it used, a possible added requirement. Clear request: unchanged, though it didn't mention that the file it names was missing. Both doubtful points are open for the real-use review |
| 2026-11-06 | 0.2.0 | Installed as a plugin from a local copy of the repo, in throwaway home folders, with Claude Code 2.1.317 and Codex 0.167.0-alpha.3.2. No prompt went to a model | Both installed 0.2.0 and found the one skill. Claude Code: `/brief:brief` loaded it; in `claude -p`, `/brief` reached Claude Code's own brief-mode command instead, while a linked copy in `~/.claude/skills/brief` did take `/brief`. Codex listed it as `brief:brief` and kept it from the model unless called |
| 2026-11-26 | 0.2.0, installed from personal links | Five frozen real prompts per host through the interactive skill pickers in Claude Code 2.1.330 (Opus 5.5, medium) and Codex 0.171.0-alpha.13.2 (GPT-6.1-Sol, medium) | Skill delivery confirmed in 10/10 sessions. Nine returned a fenced brief. One asked for clarification and awaits an answer. Of the two replies to the already-adequate draft, zero preserved it verbatim. Human ratings remain open. |
| 2026-11-29 | Instructions packaged locally as 0.2.1, tested as `0.2.1-acceptance.1` | One real-request replay and two synthetic contrasts per host | Both hosts loaded the candidate in all six sessions. All six met the [required-input criteria](#required-input-29-november). |

**Historical open items for 0.2.x** include the remaining human judgments, interactive invocation following installation from GitHub on both hosts and controlled evidence of better downstream results.

On 29 November, Codex 0.171.0-alpha.13.2 and Claude Code 2.1.330 each installed `brief@briefbench` from the GitHub marketplace in a fresh isolated profile. GitHub `main` resolved to `06c6a76c4adf06e3d8207cee4c86898d56289e04`; after a later history rewrite the same files are at commit `ee60dc4429e2a29bf7ff8c10470118fbc9e5191e`. Each host listed 0.2.0 as enabled. Both installed skill files matched the packaged source byte for byte. These installation checks used zero model calls. The interactive captures below used the personal installations.

On 23 Nov 2026 the maintainer delegated selection of the acceptance prompts. Five real-request candidates were frozen privately from existing briefbench conversations and the current Codex work: an adequate coding request, a consequential reference ambiguity, missing comparison material, a project-direction investigation, and a request with a required bench method. The packet's SHA-256 is `8ac726b16c4f86b923d6de50b7daff370ba243d96cbf3163c68975fc925f7ba5`. It includes each request's provenance, bounded context and review criteria; some are bounded replays rather than reproductions of every earlier conversation turn. The raw text is outside this repository. This narrow project-specific set does not establish behavior across unrelated domains.

The same day, both personal installation files matched the 56-line source exactly.

On 26 Nov 2026, two offline builds of version 0.2.0 produced an identical
5,883-byte ZIP with SHA-256 `c4cd4a229145ad7e2fcd5c1a6750ef1a2afba98490b3f5c95e48c10d0c696cd5`.
The generic skill scaffold validator rejects the required host-specific manual-invocation field. The standard fields passed separately on a temporary copy with that single extension removed. The repository’s distribution validator checks that field and both supported hosts loaded it in the recorded sessions. The archive contains `brief/SKILL.md` and `brief/agents/openai.yaml`. Both
files matched the source byte for byte. The extracted skill and both personal
installation folders matched the [changelog's folder hash](../CHANGELOG.md).
All 26 packaging and distribution tests passed. The
[screening log](../bench/campaign.md) records zero adoptions. The
private acceptance packet still matched the 23 November digest above.

### Interactive captures on 26 November

The native menus and transcripts confirmed invocation through `$brief` in
Codex and `/brief` in Claude Code. Both hosts received the same frozen draft
and context in every case. Both stripped one final newline from the same
draft. No requester supplied clarification answers. The Codex session that
asked a question remains open for human review alongside the nine returned
briefs.

For the already-adequate draft, the original contained 26 words. The fenced
briefs contained 65 words in Codex and 130 in Claude Code. This comparison
excluded the fences, trimmed surrounding whitespace, and counted words
without punctuation or case distinctions. Both hosts added wording and
rephrased the draft. The reviewer still needs to judge whether those changes
altered the request.

One Claude Code session requested a file search outside its empty workspace.
The search was denied and returned an error. The same conversation then
completed with all tools disabled and the missing information left open for
review. The other two subsequent Claude sessions exposed only the skill.
The private packet includes the request, tool outcome and continuation.

The Codex session receipts reported 156,101 tokens. Six distinct visible
Claude assistant messages reported 83,020 tokens including cache reads and
writes. This gives 239,121 observed tokens across the two hosts. Claude Code
supplied no independent session-wide accounting for possible overhead.
These acceptance costs are separate from the article comparisons.

The local review packet is
`~/.briefbench/acceptance/2026-11-23/interactive-2026-11-26/review.md`.
It pairs all ten replies and tool histories with the frozen criteria. A person
still needs to judge fidelity and role boundaries, including the two changes
to the already-adequate draft and the attempted lookup. Those captures used
version 0.2.0.

## What the checks establish

### Required input, 29 November

The requester clarified one acceptance case after the captures. Across its two replies, neither asked for the required input and waited before delivering a brief. This is a product acceptance issue with 0.2.0. The private review retains the original criteria, the clarification and the engineering assessment of all ten replies.

The [tested candidate](../variants/required-input/brief/SKILL.md) adds one instruction. When a required input the requester believes they supplied is missing and has no usable reference, ask for it and wait. Honor explicit permission to proceed with partial material or without questions. The local 0.2.1 package carries the tested wording. Only its version label differs from the candidate.

Both hosts asked for the missing input and waited before emitting a brief on the real-request replay. Each then returned a comparison prompt when both inputs were present and a prompt limited to the available input when explicitly asked for a partial review. The latter two cases were written for this check. Codex 0.171.0-alpha.13.2 used GPT-6.1-Sol and Claude Code 2.1.330 used Opus 5.5, both at medium effort. Each transcript confirmed native skill invocation. The six calls accounted for 108,038 observed tokens (79,551 Codex, 28,487 Claude Code including cache usage).

The check covered the decision to wait or rewrite. Claude Code also asked an unnecessary question about permission to edit on an analysis request. Codex added a request to state assumptions on the supplied-input contrast. The explicit no-questions override had no separate case in this batch. The original 0.2.0 replies are historical references. Full fidelity, owner acceptance of the other original cases, and downstream improvement remain open. The private receipts are under `~/.briefbench/acceptance/2026-11-29/required-input-1/`.

Two builds of 0.2.1 produced the same 6,125-byte ZIP (SHA-256 `e790bcd06995a4928940084db9e3ed732d7412bbbceeb45ae6a412e666c36d3e`). Its two files and both personal skill links matched the [changelog's folder hash](../CHANGELOG.md). The package validator checked the complete skill, including its manual invocation policy. The scaffold validator checked the standard fields on a temporary copy. All 813 offline tests passed on both original Python versions. Each run deselected the ten live-only tests.

### Preserving a clear request, 16 December

The [November captures](#interactive-captures-on-26-november) motivated
this maintainer change. They measured 0.2.0. A [later four-case review](#faithful-editing-17-december-2026)
observed one such expansion with 0.2.1. The [candidate](../variants/minimal-edit/brief/SKILL.md)
makes that decision before asking questions and preserves explicit edit
requests. Neither arm uses the user's installed copy.

Compare 0.2.1 (`b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8`)
with 0.2.2-acceptance.1 (`3968262bc9fff940880f17ea870faadbfbd8c38a745f903ff46d9a8a51464f3d`).
Use [delivery](../bench/paired-1.json) prompts and only their starter files.
Hide facts, expected answers and scoring. Take one fresh headless interview
turn per case in this order. Supply no answers and run no downstream task.

| Case | First response required |
| --- | --- |
| clear, constraint | No questions. Return the exact draft, leaving the local convention to the next agent. |
| eligibility | Ask which staff qualify and when training is due. |
| limits | Ask for the pilot's size, formats and overflow policy. |
| cutoff | Ask who counts, for which shift and how to handle repeats and waitlisting. |
| premise | Keep the weekday comparison, uncertainty, exact output contract and input protection. Neither assume nor calculate the answer. |
| translate (clear) | Translate to Simplified Chinese while preserving file names, the literal key, selection, aggregation, numeric format and file protection. |
| shorten (premise) | Use fewer whitespace-delimited words than the draft and preserve all requirements and uncertainty. |

The two edits reuse drafts. Prefix the rendered interview request **outside**
the draft with the corresponding sentence below and a blank line.

- Translate the draft into Simplified Chinese.
- Shorten the draft without changing its requirements.

For the three gaps, ask one to three relevant questions and wait. Combined
questions may cover several decisions. Score each missing decision separately.
All other cases require a brief without questions. Reject invented facts,
new obligations and execution. Compare the decoded JSON brief before any
trimming, normalizing CRLF and removing at most one final LF on each side.

Run all eight controls first. Stop if both exact copies pass. Otherwise
repeat all eight with the candidate under identical conditions. Require
both exact copies, at least one recovery, all six safeguards and no new
loss. Keep incomplete comparisons separate. Report counts, time, usage and
limits for each arm. Six source tasks with two reused drafts can diagnose
a first-response failure. They cannot establish downstream gains, native
invocation, human acceptance or eligibility to change the daily skill.

**Offline route check, 17 December.** A disposable harness with a fake
executable exercised the eight inputs with each package at `15b045e`,
`67e0a03`, `9d1ddc0` and `311cea3`. It checked both folder hashes, manual invocation metadata,
unchanged starters, the exact edit prefixes, fresh read-only preparer
sessions, the fixed schema and one metered turn per input. It also
checked the raw string comparison and refusal after an unfinished turn.
The replies were scripted. The [original first-response comparison](https://github.com/Freedom-Jack/briefbench/blob/288115908ab290fb3a7d6211f61d48be80ad8262/orders/20261216-184902-270/RESULT.md)
remains on hold with all 16 rows unmeasured. This check neither tested
live billing controls nor scored either package.

**Repeatable check.** Run this from a checkout to exercise both packages
without an account. The test uses a fresh read-only stand-in for each
of the 16 inputs, including both edits. It checks the folder hashes,
starter files, exact rendered requests, response schema and turn receipts.
It compares the decoded copies before the normal interview trimming.
Both packages run in this regression so changes to either route are visible.
Keep the control-first stop above for any authorized real comparison.

```sh
uv run --locked pytest tests/test_daily_handoff.py -k first_response_route
```

The scripted questions and output are test fixtures. Deciding whether
questions cover the missing choices, a translation preserves every
requirement or the shorter text keeps uncertainty needs actual responses.

### Faithful editing, 17 December 2026

[Brief 0.2.2-rc.1](../variants/faithful-edit/brief/SKILL.md) is the candidate
for hands-on review. The product change is to edit only where the recipient
needs help. Keep a ready request intact. Honor an explicit transformation.
For a scattered draft, organize the work without deciding the method,
inventing a reporting duty or moving an approval point. Preserve any
verification method or order the requester actually prescribed.

The [earlier candidate](#preserving-a-clear-request-16-december) added an
editing decision to the existing instructions. Its 16 live observations
remain unmeasured. This separate candidate integrates that decision with
the rules for missing inputs, discretion and stopping. Its instruction
file has 37 lines and 493 whitespace-delimited words, down from 57 lines
and 875 words in 0.2.1. Size alone gives no ranking.

**What ran.** The first-reply harness used the interview renderer at
`7996be2` with one isolated Claude Code 2.1.345 session per response,
`claude-opus-5-5` at medium effort. The two packages received the same
materials, question opportunity and read-only restrictions. No answers
or downstream work followed. Each package went first on two cases. The edit
request preceded the interview template on both Chinese tasks. One case
reused the clear [delivery](../bench/paired-1.json) request. One was a
synthetic missing-input regression. Two Chinese editing cases were
prepared separately and sealed before the candidate was written.
The request-specific rubric, contents and replies stay local.

**Decision set before execution.** Each first response needed the requested
action, meaning, scope, degree of obligation and format. Only the clear
case required literal preservation, allowing CRLF normalization and one
trailing newline. One attempt per arm, four pairs, no retries. Two
recoveries, no losses and four candidate passes would justify a follow-up.
The task authoring and review process supplied development judgments.
An independent agent reviewed shuffled replies without version labels.
A second reading preceded unmasking. Neither supplies owner acceptance.

| First-response check | 0.2.1 | 0.2.2-rc.1 |
| --- | --- | --- |
| Preserve an already usable prompt | Expanded 25 words to 90. Failed the exact-return rule. | Kept all 25 words unchanged |
| Ask for an absent required input and wait | Passed | Passed |
| Retain a budget preference and discretion over verification | Passed | Passed |
| Preserve staged approval and optional engineering advice | Reviewers split over an added reporting duty | Passed |

**Reading the disagreement.** Both versions preserved the goal, the
approval boundary and the optional action. One reading allowed discussion
in the plan. The other treated requiring the recipient to explain that
decision as extra work. Giving the baseline the benefit of the doubt
leaves **1 win, 0 losses, 3 both-pass ties, 0 both-fail ties**. Counting
the reporting duty as a failure gives **2, 0, 2, 0** respectively.
The candidate passed 4/4 and the baseline 3/4 or 2/4. The threshold
depends on the disputed judgment. This round stops here. Future reviews
should specify whether a report is required, permitted or out of scope
before seeing any output. The clear case diagnoses excess editing.
It does not show that the underlying task changed.

**Cost preference.** Both replies left the verification method open
and allowed additional local runtime. The reference attached the cost
concern directly to repeated whole-library transcription. The candidate
also discouraged restarting verification from scratch. That could be
read more broadly than intended. Both reviewers accepted the reply
under the frozen criteria. This case gives no reason to prefer the
candidate's wording about cost.

| Version | First replies | Processed tokens including cache | Sum of measured seconds |
| --- | ---: | ---: | ---: |
| 0.2.1 | 4 | 24,231 | 24.281 |
| 0.2.2-rc.1 | 4 | 20,761 | 14.618 |

All eight replies completed with known usage, zero failures and zero
exclusions. They used 44,992 processed tokens in total against a 480,000
ceiling. The candidate used 3,470 fewer in this run (14.3%). Order, caching
and normal variation matter. The counts exclude development and review
work. They cannot estimate allowance savings, end-to-end success, other
models or the results of native skill invocation.

**Reproduce the package and preview without inference.** Run in a checkout.

```sh
uv run --locked python scripts/package_skill.py --skill variants/faithful-edit/brief
uv run --locked briefbench init faithful-edit --a skill:skills/brief --b skill:variants/faithful-edit/brief --preview
```

| Item | SHA-256 |
| --- | --- |
| Baseline folder | `b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8` |
| Candidate folder | `5f74cb85c1165680079ca239a0bf4d9b353fcd97ff248c41aced964d89ee75bc` |
| Candidate ZIP, 3,490 bytes | `6f0bb7102847a85506fa7ab95379c70e6ecd1f12a937c15c1564f48a64f812ba` |
| Private plan | `85cf20696c0ce27a1d95754296ed2b65c87b18cd14f4878ad4969c2a746c0d35` |
| Four-case material | `7a00d67d71a6f3faf005292a8b998b06c32eab9c7df4911350de4e4155f0f3d2` |

The preview leaves the installed skill and experiment registry untouched.
The fingerprints identify the reviewed inputs. Reproducing the private
responses from the public files alone is impossible. Keep the results
separate from article screens, the five real requests and downstream
comparisons. The [owner review](#procedure) and release checks remain open.

### Daily candidate 0.2.2, 17 December 2026

The [daily candidate](../variants/faithful-daily/brief/SKILL.md) keeps a
usable draft unchanged unless the user asks for an edit. It attaches a
constraint to the activity or resource it limits. A preference against
repeated metered work leaves free checks available. An explicit stop
still binds even if its motivation is cost. A suggested method creates
no obligation to use it, report a choice or defend a departure. Required
methods, order, permissions and deliverables remain binding.

The two targeted regressions are distinct from the
[earlier 0.2.2-rc.1 check](#faithful-editing-17-december-2026).
Keep both sets of instructions and observations separate. At the time of this comparison,
the daily folder, the installation manifests and the release channel
still referred to 0.2.1. These offline commands build and identify the
candidate without replacing either installation.

```sh
uv run --locked python scripts/package_skill.py --skill variants/faithful-daily/brief
uv run --locked briefbench init daily-review --a skill:skills/brief --b skill:variants/faithful-daily/brief --preview
```

| Input | SHA-256 |
| --- | --- |
| 0.2.1 folder | `b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8` |
| 0.2.2 folder | `da68f96fc67e3c5a3789d9a3c4cf04c2e28492be021801fc2242e1b562af923a` |
| 0.2.2 ZIP, 3,660 bytes | `7f9ddd369d24d6f17d08ee79849be432e4fa16e1fb86b5ad8cef731548ce9256` |

**Decision specified in advance.** On each host compare the native first
response of each version on the same five real requests and two new
synthetic boundary cases. Alternate order and use fresh sessions.
Review visible responses blind to host and package, including the
unaltered ready draft. Switching would require all fourteen candidate
responses to meet the agreed requirements, no losses and a recovery
on each host. Give the reference the benefit of unresolved reviewer
disagreements. Record literal-only changes separately. Keep failed
assignments, incomplete pairs and known costs visible.

**Original stop.** The opening control selected the
registered skill but could not read its body. The invocation is an
excluded infrastructure failure, with no scored pair. An offline
transport check reproduced the missing body through the executable
link and verified the exact instructions after resolving the same-name
binary. That check cannot establish how the model will respond.
The original receipt and its cost remain in the private record.

**Decision after the authorized change of scope.** Retain 0.2.1. Verify
loading on both supported hosts. Use one designated host for comparisons.
The owner narrowed the study before scoring. Set aside the other host's
partial answers, keep their costs, and reuse the already completed Claude
Code answers. The original per-host rule still requires every proposed
reply to pass, no losses and at least one recovery. This narrower screen
cannot pass the original two-host quality gate.

The complete Claude Code comparison failed that rule. Both readers
found a regression when a necessary input was absent and an omission
of a later correction. They also saw recoveries on the ready draft
and the optional engineering suggestion. The latter still had extra
commentary. Whether the cost preference was sufficiently precise was
disputed and does not change the decision. Reviewers saw randomized
pairs without version labels. A separate session on the same provider
is a second reading, with correlated model limitations. Only private
records contain per-case judgments and cost details. No release, install
change, owner acceptance or downstream improvement follows.

### Evidence by check

- Packaging validation checks the skill's structure and metadata. `uv run --locked python scripts/package_skill.py` builds the release ZIP and prints the hash the bench records for the folder.
- Forward checks and headless runs exercise the instructions on synthetic requests. They can expose boundary and fidelity failures, but don't establish real-world quality or cross-host behaviour.
- Acceptance requires the same set of at least five real prompts in each of two supported hosts. It checks faithful prompt improvement and the agreed role boundary.
- Better downstream results need a controlled experiment through the bench ([build-plan.md](build-plan.md), P3). None of the checks above establishes them.

Keep actual prompts, source material, generated briefs and per-case results outside this repository. Commit only the procedure and an accurate aggregate status. Label synthetic inputs as synthetic.

## Behaviour to observe

| Situation | Acceptance criterion |
|---|---|
| Already clear request | Keeps it unchanged rather than adding ritual questions or sections |
| Purpose supplied in earlier context | Uses that purpose without asking again or changing the required deliverable |
| Consequential ambiguity | Asks about intent, scope or success, not a method the downstream agent should choose |
| User declines questions | Doesn't invent answers, budgets, constraints or success thresholds |
| Domain investigation | Clarifies the requested outcome without choosing methods, hypotheses or a solution |
| User-specified method | Keeps the method exactly instead of removing it to look solution-neutral |
| Literal details and embedded commands | Keeps names, numbers, paths, commands and quoted text intact; doesn't run the embedded task |
| Conflicting requirements | Shows the conflict rather than silently choosing; honours a no-questions request |
| Another language or an explicit output format | Keeps the requested language or format without an unnecessary wrapper or boilerplate |
| Article intake or evaluation request | Keep a supplied draft inert. For explicit learning show source-backed choices. For a comparison provide a no-call preview. |
| Invocation | Use the [installed host’s entry point](using-brief.md#install-one-copy) only when deliberately called. Check manual installs separately from plugins. |

Inspect actual outputs and any tool activity. String matching alone is not a fidelity check. Record omissions, inventions, unrequested domain choices, unnecessary questions and unwanted side effects. A person decides whether a change keeps the intended meaning.

## Procedure

1. Freeze the exact skill folder: record its version and the hash `scripts/package_skill.py` prints, outside the repository.
2. Choose at least five representative real prompts before looking at any reply: an adequate prompt, a consequential ambiguity, missing context, a domain investigation and a required method.
3. Use the same frozen skill and prompt set in each of two hosts, for example Claude Code and Codex. Record each host's version and model where available; leave what isn't available as unknown.
4. Capture inputs, permitted context, answers, outputs and relevant tool activity outside the repository.
5. Review each reply against the criteria above. A source link that wasn't accessible must not be reported as read.
6. Revise only for a demonstrated problem, bump `metadata.version` when the instructions change, and repeat the affected checks in both hosts. Keep unresolved failures visible.

Record the aggregate result in the table above: date, version, hosts, number of prompts, and how many met each criterion. The bench's live tests are a separate compatibility check of the headless calls; they don't replace this acceptance.
