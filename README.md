[![Brief · Learn it once. Ask as usual.](docs/assets/brief.svg)](https://freedom-qx.github.io/briefbench/)

<p align="center">
  <a href="#install"><strong>Install</strong></a> &nbsp;·&nbsp;
  <a href="https://freedom-qx.github.io/briefbench/">Demo</a> &nbsp;·&nbsp;
  <a href="https://freedom-qx.github.io/briefbench/#results">Library</a> &nbsp;·&nbsp;
  <a href="README.zh-CN.md">中文</a>
</p>

**Learn it once. Ask as usual.** Give Bench an article and pick the techniques you want in Brief. Keep asking in your own words. Brief applies your choices when they fit.

## Install

Copy the whole [`skills/brief`](skills/brief) folder into your host’s skills directory and reopen the host. You can also use a ZIP when available on the [releases page](https://github.com/Freedom-QX/briefbench/releases).

| Host | Folder after installation | Invoke |
| --- | --- | --- |
| Codex | `~/.agents/skills/brief/` | `$brief` |
| Claude Code | `~/.claude/skills/brief/` | `/brief` |

Install just Brief. Saving choices across sessions needs Python 3.10+ and local file access. [Install options & help →](docs/using-brief.md)

## Try it

**1 · Pick with Bench**　Paste a passage, attach an article or share a link.

```text
$brief --bench Find the tips in this passage.
“Lead decision memos with the recommendation.
Put requests for help first in weekly updates.”
```

Bench finds two tips. ① Lead with the recommendation. ② Put requests for help first. Say **“Keep 1 only”** and confirm the preview. You can skip evaluation.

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

[Bench](docs/bench-preview.md) can also compare selected numbers. After the short report, you choose which ones to keep. The [public log](bench/campaign.md) records earlier versions. It does not establish a general improvement for Brief 1.0. [Read the evidence](docs/paired-screen.md#browse-the-public-evidence) · [Acceptance record](docs/skill-acceptance.md)

</details>

[Changelog](CHANGELOG.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT](LICENSE)
