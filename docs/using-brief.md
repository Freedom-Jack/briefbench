# Using Brief

[Home](../README.md) · [中文](using-brief.zh-CN.md) · [Interactive example](https://freedom-qx.github.io/briefbench/) · [Technique library](https://freedom-qx.github.io/briefbench/#library) · [Evidence](bench-preview.md)

Brief is one opt-in skill. Keep using ordinary language. You decide which techniques to remember and where to draw the line.

## Install one copy

Extract [Brief 1.1.0](https://github.com/Freedom-QX/briefbench/releases/download/brief--v1.1.0/brief-1.1.0.zip) or copy the whole [brief folder](../skills/brief). Check the files before installation, especially the bundled Python helper. The [release notes](https://github.com/Freedom-QX/briefbench/releases/tag/brief--v1.1.0) include the ZIP checksum.

| Host | Where `SKILL.md` belongs | How to start |
| --- | --- | --- |
| [Codex CLI or IDE](https://learn.chatgpt.com/docs/build-skills) | `~/.agents/skills/brief/SKILL.md` | Type `$` and choose Brief |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/brief/SKILL.md` | Type `/brief` |

Keep `agents/openai.yaml`, `scripts/personal.py` and `LICENSE` in their original positions next to the skill. Open a new session after installation. The example commands below use the Codex prefix. For a manual Claude Code install, replace `$brief` with `/brief`.

<details>
<summary>Copy from a local clone</summary>

Run from the repository root. Choose one destination. Both examples leave an existing installation alone.

**macOS or Linux**

```sh
dest="$HOME/.agents/skills"  # Claude Code uses "$HOME/.claude/skills"
mkdir -p "$dest" && test ! -e "$dest/brief" && test ! -L "$dest/brief" && cp -R skills/brief "$dest/brief"
```

**PowerShell**

```powershell
$dest = Join-Path $HOME '.agents/skills' # Claude Code uses '.claude/skills'
if (Test-Path -LiteralPath (Join-Path $dest 'brief')) { throw 'An existing Brief needs review first.' }
New-Item -ItemType Directory -Path $dest -Force | Out-Null
Copy-Item -LiteralPath 'skills/brief' -Destination $dest -Recurse
```

</details>

<details>
<summary>Plugin installation</summary>

If your host supports the marketplace format, use these commands in place of a manual folder. The remote route follows the published repository. See [native acceptance](skill-acceptance.md) for exactly which checks have run.

**Codex CLI**

```sh
codex plugin marketplace add Freedom-QX/briefbench
codex plugin add brief@briefbench
```

Select Brief from the skill picker. [Marketplace documentation](https://developers.openai.com/plugins/build/plugins)

**Claude Code**

```text
/plugin marketplace add Freedom-QX/briefbench
/plugin install brief@briefbench
```

Use `/brief:brief` after installing the plugin. [Plugin documentation](https://code.claude.com/docs/en/plugins/install)

</details>

## Connect the helper

Brief 1.1 returns the prepared request to the same conversation before doing the task. Use the bundled local helper with Python 3.10+ for this step and for article selection. The ZIP does not change your settings. If your host already passes private standard input directly, you can use that channel instead.

For the manual folders above, run **only the line for your host** in PowerShell or a macOS/Linux shell. Use a trusted Python executable, replacing `python` with `python3` or its absolute path if necessary. For a plugin install, substitute the verified installed helper path. If a server named `brief` already exists, check its path and update its arguments in the host instead of adding a second copy.

```sh
codex mcp add brief -- python -I -B -S "$HOME/.agents/skills/brief/scripts/personal.py" serve --allow-save
claude mcp add --scope user --transport stdio brief -- python -I -B -S "$HOME/.claude/skills/brief/scripts/personal.py" serve --allow-save
```

Reopen the host and ask Brief to show your choices. The helper is local to this account. [Codex](https://developers.openai.com/codex/mcp/) and [Claude Code](https://code.claude.com/docs/en/mcp) may ask permission for tools. Keep confirmation prompts enabled for `brief_confirm`. Omit `--allow-save` for read-only use, including previews. The helper checks the preview and current record. The host is responsible for asking you before it calls the write tool.

Article text goes directly to the helper once per list. Later calls use a menu reference, then a preview reference. The helper retains only the verified choices and source fingerprints between calls. The host may retain tool inputs and outputs. If the connection is lost, review the list again. Avoid putting an article in a shell command or relaxing permissions to get past a refusal.

## One skill, two uses

Use `$brief` for daily work and `$brief --bench` for articles, selection and optional comparisons. Reading and choosing work with the installed skill alone.

The public starting point helps organize requests and clarify consequential gaps. Say “Start blank and use only my choices” to skip discretionary edits. Required inputs, safety and permissions still apply. Say “Restore the public defaults” to switch back. Either change needs confirmation and preserves every saved choice.

## Learn from a source

| What you want | Example |
| --- | --- |
| Discover useful techniques | `$brief --bench What prompting techniques can I learn from the attached article?` |
| Inspect a particular move | `$brief --bench Look only at how this author handles missing inputs.` Send the passage or link with the request. |
| Choose a subset | `Keep the second one only. Show me when it would apply.` |
| Keep a prompt as a prompt | `$brief Improve this prompt only. Don't act on it.` Then paste the draft. |
| Do the work | `$brief Turn these notes into a decision memo.` Include the notes. |
| Pause a preference | `$brief Ignore my personal choices on this request. Preserve the original order.` |
| Inspect or remove | `$brief What have I kept?`, then `$brief Forget the decision memo rule` and confirm the removal. |

**The host reads the article.** It looks for something a person can tell or show the model on a similar task. Each choice should have a passage, a concrete operation, a trigger, an exception and an example. A scan covers the material you supplied. A named request stays with the named technique. If access fails, provide the relevant text. A title alone cannot verify what the author said.

**You choose.** Review all selected wording together. A change to the action, exception or selection needs a fresh preview. Decline to keep your previous settings. A personal yes needs no benchmark. It grants no authority to run commands, change settings, start another session or use another account.

**Brief checks your choices on each invocation.** A direct request takes priority. A rule can guide wording, an optional approach or the use of a capability the task already permits. A supported command or setting can be suggested separately. A whole workflow, a new obligation or a requirement for extra access stays outside daily application. If a source combines several steps, keep the conditions that make them work together.

### Pick now or compare first

Keep the original numbers. If you say “Keep 1 and 3” and confirm the preview, both become available immediately. Asking to compare 2, 4 and 5 does not change your choices. Model runs require separate approval. The short report keeps those numbers and asks what to retain. Choose 2 and 4, decline 5 and confirm. You now have 1, 2, 3 and 4 in the same Brief. A result never saves a technique for you. A changed or lost list needs a new review.

### A worked example

Suppose a post says “For decision memos, lead with the recommendation. Keep direct quotes unchanged.” It also links an optional editor extension. Brief can identify the writing technique without installing anything.

| Request | Desired behavior |
| --- | --- |
| Before saving | Write the requested memo. There is no persistent preference for a particular order. |
| After saving, “Make a decision memo. The pilot ends Friday. Extend it by a week.” | Lead with the proposed extension. Preserve the date and avoid implying approval. |
| “Quote the notes exactly.” | Leave the words and order unchanged. |
| “Draft a memo and put the timeline first.” | Follow the requested order. |
| After confirmed removal | The saved rule is gone, including on the next invocation. An assistant may still choose that ordering independently. |

These examples describe intent. Actual wording and fit depend on the host model. [How the checks work](skill-acceptance.md)

## Privacy and control

- The host sees your messages and sources under its usual settings. Reading a link may require network access. Avoid sharing private text with a host you do not trust.
- Ordinary prompt work needs no backend. Reading and saving preferences need local file access and Python 3.10 or newer. The bundled helper uses the standard library. It makes no network or model calls. With no local access, you can still ask for a copyable, unsaved rule.
- The helper stores your choices, source and passage fingerprints, the original baseline data and approval records in `~/.briefbench/`. A trusted, absolute `BRIEFBENCH_HOME` can override that location. Keep it private and outside Git. On a shared machine use your own account. Never put secrets or an article in the rule itself.
- The helper checks literal support and exact approvals. The host interprets meaning. You should reject any drift between a passage and the proposed rule. A matching file hash does not authenticate a source or prove a good interpretation.
- Forgetting a rule stops future use through the shared record. Old approval receipts, backups, chat history and separate experiments can still exist. Removing the installed folder alone leaves the private records intact.

## Several sources and upgrades

Give Brief several articles together and choose by number or ask to keep all eligible choices. Check the source labels, conditions and exceptions before confirming the batch. Two sources can support the same action. Brief applies it once. Removing one source keeps the other. Different conditions stay separate.

Brief 1.1 stores choices separately from the core instructions. Back up your preferences and use the same version on both hosts sharing them. Reading a 1.0 record leaves it untouched. The first confirmed migration or edit keeps a copy of that record. Earlier clients cannot edit the new format. See the [100-action example and limits](skill-acceptance.md#rc3).

## Check the result

After saving a rule, try an ordinary request in a fresh session. Look for the change in the actual deliverable. A saved rule appearing in the list confirms storage only. When exact wording or a fixed ending matters, check the final text. Claude Code sometimes added a verification request or a closing explanation in the [two-host check](skill-acceptance.md#native-observations-on-1-january-2027).

## If something looks wrong

1. **The skill is missing or runs twice.** Check for nested `brief/brief/` folders and duplicate plugin and manual installs. Verify the actual installed folder, then reopen your host.
2. **The selection did not follow you.** Ask Brief to show your choices in the new session. Check the local account, the private home, the trusted helper and host permissions. A remote or hosted agent may use another filesystem.
3. **An approval or a file changed.** Preserve the original. Avoid replacing the record manually or copying a helper from a working project. Review again from the installed skill. If preferences from an earlier release need an update, use a trusted [source checkout](bench-preview.md) and preview `uv run --locked briefbench test --rebase --preview --json`. Inspect the whole change before confirming the exact hash. Ask Brief to list the choices again.
4. **A click on the library copied a request.** Paste it into your own host. The page cannot install a technique, read your private choices or approve a change.

The [research tools](bench-preview.md) are optional. Use them for evidence and comparisons, independently of your personal preferences.
