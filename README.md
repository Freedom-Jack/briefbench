[![Brief learns. Prompt as usual.](docs/assets/brief-learns.svg)](https://freedom-qx.github.io/briefbench/)

<p align="center">
  <a href="#install"><strong>Install</strong></a> &nbsp;·&nbsp;
  <a href="https://freedom-qx.github.io/briefbench/">Demo</a> &nbsp;·&nbsp;
  <a href="https://freedom-qx.github.io/briefbench/#library">Library</a> &nbsp;·&nbsp;
  <a href="README.zh-CN.md">中文</a>
</p>

**Everyone’s sharing prompting techniques. You don’t have to learn them all.**

Give Brief an article and choose which techniques to save. Next time, call Brief and describe your task in your own words. It applies the techniques that fit.

## Install

*You can start with the built-in defaults or a blank Brief. Save techniques whenever you like.*

[**Download Brief 1.1.0**](https://github.com/Freedom-QX/briefbench/releases/download/brief--v1.1.0/brief-1.1.0.zip) and extract the `brief` folder, or copy [`skills/brief`](skills/brief). Put it in the location below.

| Host | Folder after installation | Invoke |
| --- | --- | --- |
| Codex | `~/.agents/skills/brief/` | `$brief` |
| Claude Code | `~/.claude/skills/brief/` | `/brief` |

**[Connect the local helper once →](docs/using-brief.md#connect-the-helper)** Use Python 3.10+ and reopen your host. Brief can then prepare your request in the same conversation and save the techniques you confirm.

## Try it

**1 · Pick a technique**　Paste a passage, attach an article or [choose from the library](https://freedom-qx.github.io/briefbench/#library).

```text
$brief --bench Find the prompting techniques in this passage.
“Lead decision memos with the recommendation.
Put requests for help first in weekly updates.”
```

Brief lists two techniques. ① Lead with the recommendation. ② Put requests for help first. Say **“Keep 1 only”** and confirm the preview. You can skip evaluation.

**2 · Prompt as usual**　No need to repeat the technique.

```text
$brief Write a decision memo.
The pilot ends Friday. Extend it by a week.
```

> **Extend the pilot by a week.** It ends Friday.

That’s an illustration. Ask for an exact quote and Brief should leave the wording alone.

<details>
<summary><strong>What can I control?</strong></summary>

- Call Brief explicitly. Without it, your conversation stays as it was.
- Say “just give me the prompt” for a rewrite. Otherwise the host continues your authorized task.
- Use the baseline or say “Start blank and use only my chosen techniques.”
- Ask “What have I kept?” or “Forget the memo rule” and confirm any changes.
- [More examples, privacy and undo](docs/using-brief.md)

</details>

<details>
<summary><strong>What’s been tested? · Bench 0.1 preview</strong></summary>

[Bench](docs/bench-preview.md) tests a prompting technique by comparing the same task with and without it. After the short report, you choose which ones to keep. Browse the [latest comparisons](bench/2027-01-01-techniques.md) or the [earlier log](bench/campaign.md). Each result covers a specific change on a small set of tasks. [Read the evidence](docs/paired-screen.md#browse-the-public-evidence) · [Acceptance record](docs/skill-acceptance.md)

</details>

[Changelog](CHANGELOG.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT](LICENSE)
