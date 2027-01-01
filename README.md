[![Brief · Pick a tip. Ask as usual.](docs/assets/brief.svg)](https://freedom-qx.github.io/briefbench/)

<p align="center">
  <a href="#install"><strong>Install</strong></a> &nbsp;·&nbsp;
  <a href="https://freedom-qx.github.io/briefbench/">Demo</a> &nbsp;·&nbsp;
  <a href="https://freedom-qx.github.io/briefbench/#library">Library</a> &nbsp;·&nbsp;
  <a href="README.zh-CN.md">中文</a>
</p>

**You don’t have to memorize prompting techniques.** Give Brief an article, pick the tips you want and confirm. Next time, call Brief and ask in your own words. It applies the tips that fit.

## Install

[**Download Brief 1.0.0**](https://github.com/Freedom-QX/briefbench/releases/download/brief--v1.0.0/brief-1.0.0.zip) and extract the `brief` folder, or copy [`skills/brief`](skills/brief). Put it in the location below and reopen your host.

| Host | Folder after installation | Invoke |
| --- | --- | --- |
| Codex | `~/.agents/skills/brief/` | `$brief` |
| Claude Code | `~/.claude/skills/brief/` | `/brief` |

Install just Brief. Saving choices across sessions needs Python 3.10+ and local file access. [Install options & help →](docs/using-brief.md)

## Try it

**1 · Pick a technique**　Paste a passage, attach an article or [choose from the library](https://freedom-qx.github.io/briefbench/#library).

```text
$brief --bench Find the tips in this passage.
“Lead decision memos with the recommendation.
Put requests for help first in weekly updates.”
```

Brief lists two tips. ① Lead with the recommendation. ② Put requests for help first. Say **“Keep 1 only”** and confirm the preview. You can skip evaluation.

**2 · Ask Brief as usual**　No need to repeat the tip.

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
- Start with the public defaults or say “Start blank and use only my chosen techniques.”
- Ask “What have I kept?” or “Forget the memo rule” and confirm any changes.
- [More examples, privacy and undo](docs/using-brief.md)

</details>

<details>
<summary><strong>What’s been tested? · Bench 0.1 preview</strong></summary>

[Bench](docs/bench-preview.md) can also compare selected numbers. After the short report, you choose which ones to keep. Browse the [latest comparisons](bench/2027-01-01-techniques.md) or the [earlier log](bench/campaign.md). Each result covers a specific change on a small set of tasks. [Read the evidence](docs/paired-screen.md#browse-the-public-evidence) · [Acceptance record](docs/skill-acceptance.md)

</details>

[Changelog](CHANGELOG.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT](LICENSE)
