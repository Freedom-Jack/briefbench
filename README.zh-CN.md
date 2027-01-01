[![Brief · 技巧学一次，提问照旧](docs/assets/brief.svg)](https://freedom-qx.github.io/briefbench/?lang=zh)

<p align="center">
  <a href="#安装"><strong>安装</strong></a> &nbsp;·&nbsp;
  <a href="https://freedom-qx.github.io/briefbench/?lang=zh">演示</a> &nbsp;·&nbsp;
  <a href="https://freedom-qx.github.io/briefbench/?lang=zh#results">技巧库</a> &nbsp;·&nbsp;
  <a href="README.md">English</a>
</p>

**技巧学一次，提问照旧。** 把文章交给 Bench，选几招加入 Brief。以后照常说你的需求，Brief 会在合适的时候用上它们。

## 安装

复制整个 [`skills/brief`](skills/brief) 文件夹，按下表放好后重新打开工具。[发布页](https://github.com/Freedom-QX/briefbench/releases)有 ZIP 时也可以直接解压安装。

| 工具 | 放好后的目录 | 调用方式 |
| --- | --- | --- |
| Codex | `~/.agents/skills/brief/` | `$brief` |
| Claude Code | `~/.claude/skills/brief/` | `/brief` |

只装一个 Brief。跨会话记住选择需要 Python 3.10+ 和本地文件访问权限。[安装与使用指南 →](docs/using-brief.zh-CN.md)

## 试一下

**1 · 用 Bench 选招**　贴原文、上传文章或给链接。

```text
$brief --bench 这段里有哪些技巧？
“写决策备忘录时，先写建议。
写周报时，先说需要的协助。”
```

Bench 会按原文列出 ① 备忘录先给建议，② 周报先说求助事项。回复 **“只收第 1 条”**，核对并确认就能加入 Brief。测评可跳过。

**2 · 照常用 Brief 提问**　不用再说技巧的名字。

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
- 默认从公开基准开始。也可以说“从空白开始，只用我选的技巧”。
- 用 Brief 时说“看看我选了哪些”或“撤销备忘录这条”，确认后才改动。
- [从文章里只选一招、查看和撤销](docs/using-brief.zh-CN.md)

</details>

<details>
<summary><strong>效果怎么样？ · Bench 0.1 预览</strong></summary>

[Bench](docs/bench-preview.md) 可以只读文章，也可以按同一份编号做小型对照。看完简报，由你决定还收哪些。可以查[历史记录](bench/campaign.md)，看某个技巧在哪些任务上测过、有没有代价。旧版结果不能证明 Brief 1.0 普遍有效。[怎么看证据](docs/paired-screen.md#browse-the-public-evidence) · [验收记录](docs/skill-acceptance.md)

</details>

[更新记录](CHANGELOG.md) · [参与贡献](CONTRIBUTING.md) · [安全](SECURITY.md) · [MIT 许可](LICENSE)
