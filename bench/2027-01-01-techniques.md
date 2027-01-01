# Which prompting techniques are worth trying?

[Browse the techniques](https://freedom-qx.github.io/briefbench/#library) · [中文技巧库](https://freedom-qx.github.io/briefbench/?lang=zh#library) · [Use Brief](../docs/using-brief.md) · [Public data](../site/techniques.json)

**1 January 2027 · Bench 0.1 preview**

Pick a technique that fits your work. Check the original with Brief and decide whether to keep it. This review changed no defaults.

| Try it when… | What changed | Where to stop |
| --- | --- | --- |
| [Decisions compete for a deadline](https://freedom-qx.github.io/briefbench/#tips-n17023) | A [quarterly review example](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/) prioritizes decisions and weighs alternatives. Both approaches passed all three cases. Reviewers preferred the clearer trade-offs in all three. | Keep one decision when there is only one. We did not measure real business outcomes. |
| [Someone needs to reproduce a chart calculation](https://freedom-qx.github.io/briefbench/#tips-n39121) | A [visual prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5) suggests higher resolution and image tools. Both sides read all three charts correctly. The larger image plus a tool reminder made the underlying numbers easier to check. | Both sides already had tools. The comparison cannot isolate resolution or show a gain in reading accuracy. |

These were the two groups that met the threshold for a further trial. There were costs elsewhere. Splitting short independent work across sessions needed extra assembly on both target tasks. Adding [verification evidence](https://code.claude.com/docs/en/best-practices) raised delivery of commands and results from zero to three, but formatting broke one runnable query. Keep executable content separate from supporting text.

## What the library covers

The review used [the December source revision](https://github.com/Freedom-QX/briefbench/tree/c9cd95714ed3ab6d685a2d2db297afc206156392). It reconciled 428 historical references, including the [122 earlier entries](2026-12-18-findings.md). The archive retains its own numbers and decisions.

| Scope | Interpretation |
| --- | --- |
| 60 source groups, 65 URLs | Three URLs in two groups relied on archived material. Three groups yielded no independent action. Two views of the same file share their entries. |
| 347 candidates | 227 came from the first pass and 120 more from checking historical leads against the sources. The list includes workflows, settings and user decisions. Some fall outside what a writing skill can apply. |
| 20 paired comparisons | One selected change per article for six articles, plus fourteen named proposals. Each addressed two target cases and one boundary case. |
| 2 ordinary-only checks | No added technique was evaluated on these tasks. Another 325 candidates had no separate test this round. Removing vague pressure was one part of a combined test, counted once. |

A source check corrected one wording error in N33026. The [brainstorming guide](https://openai.com/academy/brainstorming/) asks for the decision still to be made. This entry had no separate trial.

A separate reader selected at most six ideas per article and explicitly picked the preselected action in just one of the six. That exercise had no exhaustive answer key. The reviewed list cannot establish automatic recall. For a particular tip, name it or provide its passage. The library distinguishes first reads from follow-up discoveries. Locations refer to the reviewed text, which may differ from live pages.

## How to read a result

Each pair compared an ordinary request with one proposed change on synthetic work. Three independent model review sessions judged the same deliveries with order changes and calibration. The reviewers and workers came from the same provider. Human review of the complete Brief package is a separate check.

Within one group, compare functional passes first, then preferences on usable pairs. An apparent lead can still hide harm on the boundary case. Consider a further trial only with benefits on both targets, no reversals and an eligible target quality comparison. Different tasks do not share a score.

| Reconciled outcome | Pairs |
| --- | ---: |
| Only the proposed change passed | 3 |
| Only the baseline passed | 3 |
| Neither passed | 1 |
| Both passed | 53 |

Among the 53 usable pairs, reviewers preferred the change on 20 and the baseline on 8. They tied on 22. The other three had identical deliveries but no eligible votes. These counts describe 60 pairs across dissimilar tasks.

<details>
<summary>Corrections and limits</summary>

- **T01 · Specific design preferences.** An unrequested exact-title check rejected four forms. Without that criterion, both sides passed all three tasks. Each side won one target. The original reviewers had seen the check flags.
- **T03 · Runnable checks.** Calibration failed. All three pairs produced byte-identical queries that passed execution checks. The number of sample runs rose from one to three. The three identical pairs stay separate from blind ties.
- **T14 · Clarification.** The proposed change moved a question from the person assigning the task to the model. Reviewers missed a reply to a follow-up. The original unfavorable observation remains visible without a rank.
- **P11 and P51 · Baselines.** Four ordinary answers in each set checked out. P11 includes one recorded execution failure. The retained output was checked offline and the original run remains locked. No method arm ran.
- **A6 · Evidence labels.** Both targets benefited but a simple check became unnecessary investigation. The library shows both the within-task lead and the caution.

The original report had 18 of 20 groups meeting its reading criteria. The follow-up used retained evidence with no new calls. The public table uses the corrected cases once.

</details>

<details>
<summary>Hosts and usage</summary>

The paired work used Codex CLI 0.180.0 with gpt-6.1-sol, gpt-6.1-terra on the alternative side of T04, and gpt-6.3-astra for judging. The two ordinary-only checks used Claude Code 2.1.352 with claude-opus-5-5. Effort was medium at standard speed.

| Scope | Calls | Tokens | Metering |
| --- | ---: | ---: | --- |
| Paired study including reading and judging | 233 | 2,591,764 | 208.26345 estimated credits across 232 calls. One estimate unavailable. |
| Ordinary-only checks | 8 | 73,256 | Per-call credits unavailable. CLI estimates were $0.098008 and $0.075147 by group. |
| Total | 241 | 2,665,020 | No combined price or attributable subscription share. |

The estimates cover recorded work and do not establish cash charges. The total includes the execution failure and excludes historical runs, coordination, source retrieval and human time. No raw responses or personal selections are published here.

</details>

## 中文摘要

**照常提问，想用哪招就选哪招。** 在[技巧库](https://freedom-qx.github.io/briefbench/?lang=zh#library)里查出处，复制给 Brief 核对，确认后才会记住适合保存的做法。可以跳过测评。

有多项决定争夺时间时，[列出优先级和取舍](https://freedom-qx.github.io/briefbench/?lang=zh#tips-n17023)值得试。只有一项时不用凑三项。图表差值需要别人复算时，可试[高清图和测量工具](https://freedom-qx.github.io/briefbench/?lang=zh#tips-n39121)。两边都读对了图，差别在于复核是否方便。

60 组来源整理出 347 项候选。初读得到 227 项，对照旧线索再读补了 120 项。20 组有配对，2 组只有普通做法，325 项本轮没有单独测。结果只适用于具体改动，不能据此估算整篇文章的自动识别率或新版 Brief 的整体效果。网页不会把任何建议自动写入你的 Brief。
