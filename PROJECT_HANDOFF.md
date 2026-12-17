# BriefBench 开发交接

**接手基线 · 2026-12-17 UTC**　开发分支 `codex/briefbench-local-validation`，最近的产品代码 `1e782e1`。交接文档及后续改动在它之后。按远端最新提交续办，别退回这个版本。无需旧账号、旧聊天或本机记忆。

## 新电脑只需各说一句

**Codex** 在准备放项目的空目录里发送下面这句。已有仓库就直接在里面说「按 PROJECT_HANDOFF.md 接手继续」。

> 接手 https://github.com/Freedom-Jack/briefbench.git 的 codex/briefbench-local-validation 分支，按 PROJECT_HANDOFF.md 完成同机双端初始化并继续核心开发。保留已有环境，缺少时安装 work-orders，暂不派新单。

**Claude Code** 在自己原来的 BriefBench 仓库或下方的 `briefbench-claude` 里，确认没有另一个执行者正在跑同一单后发送：

```text
/work-orders pickup
```

只接现有未完成工单，按原单范围连续完成和回传。队列空就停止。若旧机器仍在执行，保留原执行者和私有检查点，不在第二份副本重跑。无需复制两边的聊天记录。

## Codex 首次初始化

1. 中文简报本轮目标和步骤。先找已有的两个工作目录，核对各自的 `git remote get-url origin`、`git status -sb`、`git rev-parse HEAD`。同一台电脑上各用独立克隆。优先沿用 Claude 已接过工单的原克隆，里面有本地进度。只在共同父目录对**不存在**的副本执行对应行，别在项目内嵌套克隆。

   ```sh
   git clone -b codex/briefbench-local-validation https://github.com/Freedom-Jack/briefbench.git briefbench
   git clone -b codex/briefbench-local-validation https://github.com/Freedom-Jack/briefbench.git briefbench-claude
   ```

2. 在 Codex 副本核对 Git、uv、Python 3.11+。已有开发分支先 `git fetch origin`，仅在分支正确、干净且落后时执行 `git merge --ff-only origin/codex/briefbench-local-validation`。有分叉、修改或在途任务就保留原状。不要更新正在执行的固定版本。GitHub 写权限、Codex 和 Claude 的登录分别在新机器配置。不要传输凭据。

   ```sh
   git ls-remote origin refs/heads/codex/briefbench-local-validation refs/heads/work-orders
   git merge-base --is-ancestor 1e782e1 HEAD
   uv sync --locked
   uv run --locked briefbench --help
   uv run --locked briefbench init minimal-edit --a skill:skills/brief --b skill:variants/minimal-edit/brief --preview
   ```

   预览应为零模型调用，两个文件夹的哈希起始分别为 `b2771211`、`3968262b`。后续改版以[冻结记录](docs/skill-acceptance.md#preserving-a-clear-request-16-december)和版本历史为准。无需安装日用 Brief 或启动模型。

3. 工单工具独立于本仓库。已有安装和自定义设置保留。获准初始化时只为缺失的客户端安装。核对[工具仓库](https://github.com/Freedom-Jack/agent-work-orders)后在项目外执行，Windows 用 Git Bash。安装完成后客户端若尚未识别技能，开新会话。无需把旧账号配置复制过来。

   ```sh
   git clone --depth 1 https://github.com/Freedom-Jack/agent-work-orders.git
   cd agent-work-orders
   sh install.sh codex
   sh install.sh claude
   ```

4. 常规开发只在主副本进行。工单通过同一仓库独立的 `work-orders` 分支交换，不合入产品分支。新会话不继承技能开关。用户显式发 `$work-orders review` 时复核回传并续办，`$work-orders on` 才开启持续派单。**目前等用户指令再派下一单，不追加旧单。** 文档中的命令示例不会触发技能。缺工具或登录时继续不依赖它的本地工作。

## 接手后先做什么

先读 [AGENTS.md](AGENTS.md)、[设计与文档优先级](docs/design.md#read-this-design-in-layers)、[阶段门槛](docs/build-plan.md#1-phase-map)、[最新队列](BACKLOG.md#resume-here)和[标准续办流程](BACKLOG.md#standard-continuation-procedure)。最新队列覆盖下方快照中过时的待办。按需查[代码和测试导航](docs/design.md#agent-walkthrough)。产品维护按 `uv run --locked briefbench maintenance` 的实际提示进行，新环境可能创建本地待审票据。没有做完检查不得登记完成。没有旧账本不影响开发。

1. 先查远端工单。下表记录迁移时的结论。换克隆后已读状态可能丢失，按工单、版本和附件比对，别把旧回传当作新任务。若离线单已有回传，优先复核六题的提问成本、增量规则和订阅保护补丁，检查与 `47afa09`、`7c792db` 的重叠。禁止直接执行回传脚本。
2. **无需等外机。** 以 [N10 的原文条件和判断标准](claims/ask-questions-first.md#missing-project-context-16-december-2026) 为例，沿文章选题、目标和保护题判分、生成私有候选及日用版本预览走一遍现有路径。优先复用 [现有合成用例](tests/test_article_exchange.py)，定位并修复首个阻碍真实转化的缺口。验证外部约定缺失才需询问、文档已有约定就不打扰、答对文件仍需核对信息来源。已有覆盖就跳过。没有合格信号时保留停止原因，禁止为了得出收益改题。
3. 继续核实 Brief 是否多改、多问、漏问，是否真正减少返工和总成本。受阻时做独立的产品工作。重点是用户拿到的提示和任务结果。暂停额外 UI 打磨、表格、弹窗和离线工作台扩展。确有需要的 UI 开发、修复、测试合并交 Claude，限定可改文件和补丁回传范围。
4. 每轮开工简报，连续工作最多 30 分钟，完成可验证的阶段就收尾。更新 [BACKLOG](BACKLOG.md#resume-here) 顶部的版本、证据、未验证项、阻塞及下一步。目标或约束变化时同步本页。用中文简短汇报，避免让用户重复解释项目。

## 三个产品与两条演进流程

| 产品 | 最终用户价值 | 当前实现与下一步 |
| --- | --- | --- |
| Brief | 自然地优化 Prompt，保留原意、细节、权限和显式要求，少打扰，提高下游完成质量 | 当前是手动调用的 Skill 0.2.1，核心职责是交付可用提示。0.2.2-acceptance.1 是最小改写候选，v0.3 同会话方案仍在实验。形态按实际证据选择。 |
| Bench | 用低成本、可复现的匹配对照判断文章、技巧、设置、命令和工作流的适用条件与收益 | 共享题库、冻结对照、独立判分、成本和复用检查已有。优先发现真实缺口，尽量少跑。记录质量、耗时、Token、订阅窗口及失败和未知量。 |
| Leaderboard | 按场景查询、比较收益、成本、适用条件、局限和是否进入 Brief | [公开数据](bench/public-evidence.json)驱动[筛选记录](bench/campaign.md)和[本地比较页](docs/paired-screen.md#browse-the-public-evidence)。本地扩展回传与公开记录分开。共享对照只算一次，未测、持平、受阻分开显示。 |

**题库自动迭代。** 先读原文上下文、作用机制和潜在伤害，先定比较再选题。现有 [共享索引](bench/article-coverage.json) 和 [选择逻辑](scripts/screen.py) 能按已审作用选目标与保护题、合并等价覆盖、排除已登记退役题。复用现有题和评分，缺评分先补评分，确有缺口才增最小共享题。下一步完善跨来源复用和冗余、失效题识别。退役只影响未来版本，保留原因、替代、冻结历史、对照和防退化题。原文理解和语义等价判断仍需核实。N16 缺实际工具事件与报告的核验，N15 缺边界明确的目标与质量判断。[完整规则](docs/bench.md#article-coverage-before-running-controls)

**有效技巧进入 Brief。** 目标是合格结果通过产品机制转成可复核、可回滚的条件规则，避免长期手改 Skill。词句和澄清类文章由 `scripts/screen.py` 的 `brief_followup` 复核原始证据，生成私有研究候选，有冻结日用对时另生成当前安装版增量。`init --from-screen` 接续研究，`--daily` 单独比较日用包。独立正式测试与复验通过后才可 `score --stage-brief`，经人工核对和明确批准才可 `--adopt-brief` 激活私有版本。基线变化时重建增量并重新评分，保留原包，不继承旧分数。连续两条规则只验证过合成数据。公开 Skill 采纳与发布另行决定。[候选路径](docs/paired-screen.md#review-a-brief-candidate) · [日用版本](docs/paired-screen.md#activate-a-reviewed-daily-brief)

## 核心决策与证据

- **11 月**　保留 `brief` 和 `briefbench` 两个入口，排行榜共享同一证据。研究范围包括公开发表的设置、命令和工作流。验证原生能力必须真实激活。Brief 不执行任务、不擅改设置、不新增交付物或强加领域方法。设置和命令建议只有另证适用性后才可放到提示外。项目自己的改进与外部技巧分开。[决策历史](docs/design-history.md) · [研究边界](docs/design.md#research-scope-and-product-boundary)
- **证据门槛**　开发筛查只决定是否值得继续。正式阶段先校准、冻结方案和样本，再做独立复验、忠实度、成本、伤害与人工验收。分别报告胜负、平局种类、失败和排除。统计判定、产品采纳、发布分别处理。第一轮提问研究结果更差，第二轮 121 项等待人读最终答案表。四个真实请求仍待请求者判断。[方法](docs/METHODOLOGY.md) · [实验协议](docs/experiment-protocol.md) · [技能验收](docs/skill-acceptance.md)
- **12 月 8–12 日**　公开证据与交互框架已建立。无人接手澄清用 A0，能自行追问用 A1，复制 Brief 用 B1，同会话候选用 B2。两种交互条件分开，改写贡献还需相同信息对照。四题试跑 A1 全过，原扩大计划暂停。H、U 缺用量回执保持锁定，I 保持关闭。禁止换池补跑。对照满分只表示当前比较没有增益空间，不能断言技巧无效或选题导致满分。
- **12 月 14–16 日**　公开 60 条对应 58 份比较记录。扩展研究另有 42 条，共 102 条来源记录。12 个开发信号，10 个在新样本中同方向，正式采纳 0。实跑版含执行端改动，不能归为裸 `f16c566`。依据[原始汇总](https://github.com/Freedom-Jack/briefbench/blob/e6827b3a07c66887a8ca1ff2b98eb4893964fbd6/orders/briefbench-all-advice/RESULT.md)、[适用性判定](https://github.com/Freedom-Jack/briefbench/blob/e6827b3a07c66887a8ca1ff2b98eb4893964fbd6/orders/briefbench-all-advice/artifacts/brief.md)、[比较表](https://github.com/Freedom-Jack/briefbench/blob/e6827b3a07c66887a8ca1ff2b98eb4893964fbd6/orders/briefbench-all-advice/artifacts/comparisons.csv)和[共享对照复核](https://github.com/Freedom-Jack/briefbench/blob/8fd7b4f4d417fdbb65d6c631387958c2c0232d69/orders/20261216-150743-1660/RESULT.md)。
  - B04、N24、N27 只可继续研究设置或命令建议。标价变化不能当成订阅额度节省。
  - F03、N17、N34 有共享证据和规则调整，不可自动删除用户要求。N05、N08 是环境或工作流，N11 增加交付物，N32 是领域做法且评分变过。N21、N35 未重现。
- **最近产品代码**　`ba332f2` 按可测作用选题。原八题交付对照全过，与后来的六题编程对照独立。`47afa09` 修复日用版本选择、预览及不兼容对照提示。`7c792db` 和 `1e782e1` 支持[只读回看](docs/bench.md#review-a-saved-interactive-comparison)，区分 Brief 或下游收到信息、零提问与记录缺失。收到信息本身不能证明改写有贡献。整合后仅有定向检查，未跑完整矩阵。

## 工单与权限快照

| 记录 | 接手处理 |
| --- | --- |
| [首轮表现回传](https://github.com/Freedom-Jack/briefbench/blob/288115908ab290fb3a7d6211f61d48be80ad8262/orders/20261216-184902-270/RESULT.md) · `15b045e` | 已复核，阻塞保留。两个版本各 8 行均暂缓，零调用。额外用量开启，即使触顶也必须停。驱动、离线路由和真实维护核对尚未完成。没有首轮效果结论，不重派、不在新账号重跑。 |
| [增量、提问成本与订阅保护](https://github.com/Freedom-Jack/briefbench/blob/e7324725d2393742cc141d78f554e40825efa6ce/orders/20261216-222614-1897/ORDER.md) · `4d7bb0e` | 快照只有工单。只做原单离线范围，未见回传无法判断是否已在执行。缺原始六题记录就报未知，继续独立项。 |
| [六题编程对照](https://github.com/Freedom-Jack/briefbench/blob/0db8cfd8a4f1b89da0e9d530f2dfd978eea9d401/orders/20261216-170418-30/RESULT.md) · `47b7ca0` | A1 6/6 通过，达不到两个可纠正失误的门槛，不开 B1/B2。保留计量与账户疑点。 |
| [日用修复](https://github.com/Freedom-Jack/briefbench/blob/4f8765cf1b5b56968e37efaba0710e669313daba/orders/20261216-183747-1566/RESULT.md) · `3e79e87` | 已验收。两处旧测试冲突已在开发分支解决。不要再应用补丁。 |
| [早期验证](https://github.com/Freedom-Jack/briefbench/blob/c696788ded03389b504084ea533e0f3d9a1356f1/orders/briefbench-validation/RESULT.md)、102 条研究、[历史审计](https://github.com/Freedom-Jack/briefbench/blob/1e831fbf48c7f55bc76f2c3db829a32ec8000cd3/orders/20261216-052756-1460/RESULT.md) | 历史证据，按当时版本使用。72 条补充说明是草稿，不重复跑原批次。 |

**分工与停止条件。** Codex 负责架构、核心实现、根因、证据与最终验收，只做足以支持下一决策的本地检查。Claude Code 集中做批量回归、兼容性、资料整理和获准实验。复审后、批量检查前、版本稳定时，按整组工作节省的 Token 和交接成本决定是否合并委派。核对在途任务，不重复派工、不等待外机。无新授权不调用额外模型、不付费、不改账户、不发布。禁止 API、自动购买和超额回退。用量不全或剩余额度不明即停。只按原版本、原账本、原预算续办合格工作。

**本机保留。** 代码开发无需搬私有数据。原机保留 `BRIEFBENCH_HOME`（默认 `~/.briefbench/`）、原始任务、冻结包、人工验收材料、`docs/status/`、旧验证副本、工单私有检查点及未回传补丁。不要提交私有提示、逐题输出、账号信息或日志。只在原执行环境核实旧实验，不用公开摘要恢复执行。保留旧副本直到确认新机接手完成。[数据约定](docs/data-formats.md) · [维护流程](docs/maintenance.md)
