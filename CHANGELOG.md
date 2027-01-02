# Changelog

Versions of the `brief` skill, newest first. The bench has its own version, in `pyproject.toml`, and no releases yet; if it gets them, its entries will be headed `## bench <version>`.

A skill version is the `metadata.version` in [SKILL.md](skills/brief/SKILL.md). [plugin.json](plugin.json) carries the same number, because Claude Code compares it to offer an update. Each entry also gives the bench's hash of the skill folder (`scripts/package_skill.py` prints it), the identity experiments record. A test checks that the newest entry matches the folder as it is, so a change to `skills/brief/` needs a new version and entry. A release is the git tag `brief--v<version>` and a GitHub release with the reproducible ZIP.

## brief 1.1.0 (2027-01-02)

Bench hash: `669adf1915798218670cf1a4d8c813b2a30df87b26acb40b3408d5344e61c0f6`

- Pick techniques from several articles in one numbered list. Keep selected numbers or all applicable techniques. A shared action runs once even when multiple sources support it.
- [Connect the bundled helper](https://github.com/Freedom-QX/briefbench/blob/brief--v1.1.0/docs/using-brief.md#connect-the-helper) with Python 3.10+ for everyday use. The complete prepared request returns to the same conversation before work starts. A missing receipt stops execution.
- Pass article text directly to local tools. Preview and confirm by reference. The default server is read-only. Use `serve --allow-save` to enable the separate confirmation tool. Back up preferences and update both clients if they share one record.
- [Verification and limits](https://github.com/Freedom-QX/briefbench/blob/brief--v1.1.0/docs/skill-acceptance.md#brief-110). RC3 delivered the draft in all seven observed turns. The final article transport was checked offline. Check important details and exceptions, as the model can still miss a match or add an unsupported detail.

## brief 1.1.0-rc.3 (2027-01-02)

Bench hash: `5f442c4d2cf869a6ecb54060bebb995c9b53fc4bb9b455436fb7e0903bd72766`

- [RC3](docs/skill-acceptance.md#rc3) separates requests for guidance from the work an author performs personally. Recheck excluded passages for supported techniques before presenting the numbered list.
- Account for every saved action in the existing preparation call. Flag missing decisions and out-of-order clauses while allowing repeated text and shared clauses. The assistant still judges applicability.
- Preserve the confirmed choices of an RC2 installation on upgrade. The [final review](docs/skill-acceptance.md#rc3) confirmed delivery in seven daily turns. Article learning on Claude Code needed help before preview.

## brief 1.1.0-rc.2 (2027-01-01)

Bench hash: `9874ddc57aab7216006ed98cd926dc7188cc187673a575abbbbba7b004e883cc`

- [RC2](docs/skill-acceptance.md#rc2) keeps the draft in the same conversation. Each selected operation points to a clause of the draft. Related actions can share a clause. Explicit markers must survive paraphrasing.
- Group more choices in each local tool read. Reuse a complete reading on a direct correction and check it again when preparing the new draft. Host permission controls still apply.
- Choose all daily actions across articles in one preview. Show commands, settings and existing choices separately. Preserve a backup when confirming an upgrade from a verified earlier portable package.
- The [targeted review](docs/skill-acceptance.md#rc2-review) confirmed same-conversation delivery and identified omissions in learning and matching.

## brief 1.1.0-rc.1.d1 (2027-01-01)

Bench hash: `1c3dc66979ad613eff5159294364b25fb00c92c11dbe6f4652043fd8fc24a769`

- [Isolated preparation pilot](docs/skill-acceptance.md#same-conversation-preparation-pilot). Brief sends a complete draft back to the same assistant before ordinary work. The user's original instructions and permissions still govern the task.
- Bind the draft to the final reading and the selected actions. Return the full draft or an error. The local helper offers two read-only tools over stdio and keeps no draft file. Host transcripts can retain the text.
- Native acceptance is pending. Keep 1.0.0 as the stable release.

## brief 1.1.0-rc.1 (2027-01-01)

Bench hash: `6f52dd5d8f4275a26cb8671ca976cde9b69ed48a76b798e91a81a543c6beec66`

- Candidate for [native acceptance](docs/skill-acceptance.md#brief-11-candidate). The stable release remains 1.0.0.
- Read multiple articles as one numbered selection. Review the sources and exceptions together, then confirm once. An equivalent action can have more than one source and still apply once.
- Keep portable choices separately from the instructions. Read the full list in compact pages and combine only compatible actions. Confirm the upgrade from a 1.0 preference record to preserve a backup. Use matching clients when sharing the new record.
- This change begins a new skill experiment. Older observations continue to describe their original packages.

## brief 1.0.0 (2027-01-01)

Bench hash: `979150205cfd8d55ffd7f49ad38884012f7b21cf3395225db4f56a22d7110296`

- Call Brief with an ordinary request. The host continues authorized work here. Ask for just a prompt when you want to copy it elsewhere.
- Give Brief an article with `--bench` and choose techniques by number. Skip testing or compare a subset first. Confirm additions to the same Brief. Ask to start blank, list choices or remove one at any time.
- The ZIP includes an offline Python helper and the MIT license. Personal choices stay outside the installation and share the same record as BriefBench.
- Bench 0.1 offers optional comparisons. A personal choice makes no claim about effectiveness. The new skill starts a new experiment. Earlier observations retain their original versions.
- A person reviewed five requests per host. Nine initial replies passed and one Claude Code reply was uncertain. Check strict formats and endings. The checks could not trace every individual edit through execution. See the [acceptance record](https://github.com/Freedom-QX/briefbench/blob/brief--v1.0.0/docs/skill-acceptance.md#brief-10-release-check).

## brief 0.2.1 (2026-11-29)

Bench hash: `b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8`

- When a required input the user believes they supplied is missing and has no usable reference, ask for it and wait before rewriting. Follow explicit permission to use partial material or skip questions. [Two-host acceptance check](docs/skill-acceptance.md#required-input-29-november)

## brief 0.2.0 (2026-11-04)

Bench hash: `584e1717d2b6c840c53706050e42cd4ef9a6e5e0bad632d1e00cb5b2ae1ccbb9`

- A rewrite of the skill. It asks up to three questions, only where the answer would change the brief; leaves methods and solutions to the agent; can return a prompt unchanged; and stops after the brief.
- Adds `disable-model-invocation: true`, so Claude Code runs it only when called. `agents/openai.yaml` keeps Codex's `allow_implicit_invocation: false`.

## brief 0.1.0 (2026-11-03)

Bench hash: `698d6d2bddf83bb832eb69c82423990607708144190d07ee7bb8a70a50f4f456`

- The first version, which asked three fixed questions. It stays in git at commit f5d1037 and was never released.
