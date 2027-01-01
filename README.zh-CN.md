[![Brief 学技巧，你照常说](docs/assets/brief-learns.svg)](https://freedom-qx.github.io/briefbench/?lang=zh)

<p align="center">
  <a href="#安装"><strong>安装</strong></a> &nbsp;·&nbsp;
  <a href="https://freedom-qx.github.io/briefbench/?lang=zh">演示</a> &nbsp;·&nbsp;
  <a href="https://freedom-qx.github.io/briefbench/?lang=zh#library">技巧库</a> &nbsp;·&nbsp;
  <a href="README.md">English</a>
</p>

**每天都有人分享新的提示词技巧，你不用一个个学。**

把文章交给 Brief，选出想用的技巧，确认保存。下次调用 Brief，照常说你想做什么，它会用上适合这次任务的技巧。

## 安装

*装好[基准版 Brief](skills/brief/SKILL.md) 就能用，无需先添加技巧。*

[**下载 Brief 1.0.0**](https://github.com/Freedom-QX/briefbench/releases/download/brief--v1.0.0/brief-1.0.0.zip) 并解压，或复制 [`skills/brief`](skills/brief)。把整个 `brief` 文件夹放到下表对应的位置，重新打开工具。

| 工具 | 安装目录 | 调用 |
| --- | --- | --- |
| Codex | `~/.agents/skills/brief/` | `$brief` |
| Claude Code | `~/.claude/skills/brief/` | `/brief` |

只装一个 Brief。跨会话记住选择需要 Python 3.10+ 和本地文件访问权限。[使用指南](docs/using-brief.zh-CN.md)

## 试一下

**1 · 从文章里挑一招**　贴原文、给链接，或者从[技巧库](https://freedom-qx.github.io/briefbench/?lang=zh#library)里选。

```text
$brief --bench 这段里有哪些技巧？
“写决策备忘录时，先写建议。
写周报时，先说需要的协助。”
```

Brief 会按原文列出 ① 备忘录先给建议，② 周报先说求助事项。回复 **“只收第 1 条”**，核对并确认就能加入 Brief。测评可跳过。

**2 · 照常说你的需求**　不用再说技巧的名字。

```text
$brief 帮我写一份决策备忘录。
试点周五结束，建议多试一周。
```

> **建议把试点延长一周。** 试点原定周五结束。

这是一段演示。如果你要求逐字引用，Brief 应该保留原文和顺序。

<details>
<summary><strong>我能控制什么？</strong></summary>

- 主动调用 Brief 才生效。没调用时，照常聊天。
- 说“只给我提示词”就只改写。普通任务在当前对话里按你的授权继续做。
- 默认使用基准版 Brief。也可以说“从空白开始，只用我选的技巧”。
- 用 Brief 时说“看看我选了哪些”或“撤销备忘录这条”，确认后才改动。
- [从文章里只选一招、查看和撤销](docs/using-brief.zh-CN.md)

</details>

<details>
<summary><strong>效果怎么样？ · Bench 0.1 预览</strong></summary>

[Bench](docs/bench-preview.md) 可以从文章中提取技巧，也可以用同一组任务，对比用和不用某个技巧的结果。看完简报，由你决定还收哪些。[这轮比较](bench/2027-01-01-techniques.md)和[历史记录](bench/campaign.md)给出具体任务上的观察与代价，不代表整套 Brief 的效果。[怎么看证据](docs/paired-screen.md#browse-the-public-evidence) · [验收记录](docs/skill-acceptance.md)

</details>

[更新记录](CHANGELOG.md) · [参与贡献](CONTRIBUTING.md) · [安全](SECURITY.md) · [MIT 许可](LICENSE)
