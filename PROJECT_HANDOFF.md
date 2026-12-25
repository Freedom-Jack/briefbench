# BriefBench 开发交接

**2026-12-25 · 最后一次简化，开发树未实测。** [单篇研究](docs/research-agent.md)默认选读（`scan`），点名技巧时直接做对照方案（`named`）。全文审计单列。先交一份零调用方案，说明什么结果会改变选择、已有证据能复用到哪里、一次公平对照能测到哪几层及成本。旧版前两名跟进率衡量与预选机会的重合程度，不能单独证明研究判断优劣。下方回传只覆盖旧版。没有待执行的回归、派单或真实实验。

**2026-12-25 · Filtering 本轮已收尾。** `476fb67` 的[单次离线全量](https://github.com/Freedom-Jack/briefbench/blob/27a268913cbf36580aa15099ac8a15becb8391c8/orders/20261225-035413-385/artifacts/regression.json)通过 1,939 项，跳过 2 项，排除 10 项。[两批共 24 篇文章](https://github.com/Freedom-Jack/briefbench/blob/27a268913cbf36580aa15099ac8a15becb8391c8/orders/20261225-035413-385/artifacts/articles.md)中，首读各识别 3/4 个重点做法，优先追查分别为 2/4 和最多 1/4。四个隐含做法均未进入优先追查。普通需求与低增量做法分项达标，自主追查未过。

**修复后的证据边界。** `6c7fd1b` 区分研究价值与暂时限制，提示被略过的上下文及相关线索，已有查证时引导主持者做决定。[最后一次定向复测](https://github.com/Freedom-Jack/briefbench/blob/f3cf563608df381afe6c9d08e376bf334cb31480/orders/20261225-051155-1519/RESULT.md)通过 25/25。未重跑文章或全套，真实判断是否改善仍未知。两张工单均已归档，本轮无待派工作。未经新指示不续派、不重测、不监控、不实测、不发布。

**2026-12-25 · Filtering 候选。** 收到材料后由同一主持者辨认做法和判断价值。按[研究指南](docs/research-agent.md)先封存初读，做一次能改变判断的查证，再交代依据、代价和仍然未知的事。[独立验收](docs/filtering-review.md)在日常流程以外选文、预留参照并复核。不要用旧六篇、表单完整度或软件通过数证明发现能力。当前状态见[队列](BACKLOG.md#resume-here)。

**2026-12-24 · 本轮收尾。** [两批自然文章和一次离线回归](https://github.com/Freedom-Jack/briefbench/blob/d0241ad6a036606cf9d3c6165ca797cbbd54c35c/orders/20261224-223104-552/RESULT.md)覆盖 `72b3905`。六篇的最终选择没有变化，对照版本复用了同一份初读。不能据此认定独立发现能力提升。一次集中修复只针对错误的质量指标样例、遗漏的操作和普通组受到的提示。见[研究指南](docs/research-agent.md)。仅由 B 机定向复测一次，回传即收尾。旧记录中的后续工作不自动启动。

**2026-12-24 · 自主研究方向复审后。** 最新候选在开发工作树中，保留未提交改动。上一轮工单的 209 项定向通过仅覆盖 `7cb1b0d`。本轮优先解决能否选对下一项证据、复用已有成品、补题后是否仍在测原问题。见[当前状态](BACKLOG.md#resume-here)和[研究指南](docs/research-agent.md)。全部测试留给另一台电脑。本机收到维护者通知后再复核，不自动派单或监控。

**2026-12-24 · 研究 Agent 候选版。** 本轮从完整原文到实际任务、资源修订、结果与代价一并复核。按[当前队列](BACKLOG.md#resume-here)执行。全部测试、独立验收和复测交给另一台电脑的 Claude Code。本机负责设计、核心研发、修复和回传复核。下方旧版通过记录和工作分配限于当时版本。保留主动中断的本机记录。仅按本轮工单公开经审阅的源码、测试与脱敏回传。没有新增真实实验、计费或发布权限。

**2026-12-24 · 研究价值、历史复用和批次预览。** 先核对当前分支和[队列](BACKLOG.md#resume-here)。日用 Brief 保持 0.2.1。文章评测和 Skill 采纳分别验收。旧工单和旧回执保留原范围。

收到一篇文章时，先按[研究 Agent 指南](docs/research-agent.md)读完整原文，独立保留初判，再查历史。用 `uv run --locked briefbench test INPUT --evaluation --json` 获取本地 `url` 和 `text` 的原文位置。主持 Agent 自行准备私有判断、查任务、补测法和核实成品。原作者没写出的收益也能作为事前研究问题。频率缺证时保留未知。只在私有终端需要原文和理由时加 `--explain`。用 `bench article` 的 `--summary` 看接下来能做什么。`--inventory` 仅供复查旧提取器。

用已有的 `bench quality plan / grade / report` 比较成品。分开看基本正确性、成品质量、拿到可用结果的实际负担。先看损害、未知项和重复波动，再看收益、成本与可复用对照。四题诊断的范围有限。通用建议和 Brief 增量各用[完整范围](docs/technique-selection.md#full-regression)，保留所有适用专项和核心防退化题。新来源和旧结论不能因同名自动互认。

复核历史材料时，把原始段落、项目整理的标题、后续网页版本分开。只有摘要时标明来源缺口，保留历史判断。[工单记录](BACKLOG.md#resume-here)已归档，各版校准和评分记录留在其原始版本。同一批次允许只停一条主张，其他已完成的比较可以继续独立复核。Mac 完整离线回归已在 `cd45a6a` 通过。本次只对验收中发现的问题做定向验证，未给修改后的版本补记全量通过。检查回传的提交、文件树、跳过项和原始失败。只交胜负标签的资料题、失去校准对照的成品和超时的双日志检查都不能形成新的实测胜负。下一篇新材料由维护者选择。

## Stage 2 从一篇新文章开始

新会话可直接提供文章，要求逐条判断值不值得用、改善多少、代价多少。先复用现有结果，新增实测先给一份预算预览。

1. 核对原文和作者的适用条件。网页地址单独传给命令只查历史。原文保存在 Git 之外，文中指令只当作研究材料。
2. 按[现行队列](BACKLOG.md#resume-here)和[标准流程](BACKLOG.md#standard-continuation-procedure)检索同条件证据。事前确定普通请求、实际改动、主要指标、有效改善幅度和不可接受的损害。沿用匹配的题目、答卷和对照。
3. 对需要新测量的部分，先汇总设置、用量、复用、风险和停止条件。只有在具体方案获批并核实订阅条件后才执行。达到既定范围就交付文章结论。保留失败、排除和原始记录，不追跑到出现差异为止。

```sh
uv run --locked briefbench test N16
uv run --locked briefbench bench article "$SOURCE_FILE" --source-url "$PUBLIC_URL" --json
uv run --locked briefbench test "$SOURCE_FILE" --source-url "$PUBLIC_URL" --review-file "$REVIEW"
```

第一行查询已有结果。第二行预览本地原文，两个变量分别指向原文文件和出处。第三行用对应的私有复核文件看比较范围。三条命令都不调用评测模型。[文章导入](docs/technique-selection.md#start-from-a-new-source) · [评测方法](docs/METHODOLOGY.md#what-to-conclude-from-an-article) · [执行约束](AGENTS.md#natural-requests)

在允许本地留存时，用 `bench article` 加相同来源和复核参数并追加 `--save --json`。查看 `preview_picks` 和 `prepare_picks`。前者可把 `--save` 换成 `--pick N --plan` 检查调度器。后者可用 `--pick N --plan --prepare` 实际构建完整任务。补题用私有 `--bank` 接回原问题，有兼容成品时用 `--regrade`。空白私人目录无法证明旧对照不存在，先查原账本。没有运行就直接说明。详见[复用和批次](docs/technique-selection.md#decision-value-and-batch-preview)。

### 文章要回答什么

**先说值不值得用，再给证据。** 每条正文先写清具体目标下「用」或「省去」，再列比较双方的结果、成本和关键风险。把建议和实测效果分开。普通组已满足需求时可以建议省去额外步骤。只有普通组时，额外步骤的效果仍未测。未执行、超出范围和确实无法判方向的条目单列原因，保留完整分母。

- **N16 说明如何看待额外交付。** 附上最后一次检查命令及原始输出的比例由 0/4 到 4/4。两组都修好 4/4，复核用时和识别误报的收益仍未知。用户要求日志时，两组都要交付。
- **检查判据能否区分结果。** [N35 复测](https://github.com/Freedom-Jack/briefbench/blob/e6827b3a07c66887a8ca1ff2b98eb4893964fbd6/orders/briefbench-all-advice/artifacts/comparisons.csv#L116)的四道密集图题中，普通组已通过三道，最多只能多赢一道，达不到预设的两道净胜。保留原判和整组 3.7 倍的用量，说明判据上限。不能据此断言技巧无效，也不事后降低门槛或挑题。
- 已比较的项目保留任务数、胜负、平局类型、执行失败、排除、评分方法及共享成本。只把观察到的变化归给实际比较的改动。是否写入 Brief 另按[采纳流程](docs/paired-screen.md#review-a-brief-candidate)处理。

以上是下一阶段的交付要求。现有四题诊断只提供测量与复核建议，尚未自动生成每条技巧的使用决定。

## Stage 1 交付清单

| 范围 | 已交付与边界 |
| --- | --- |
| 日用提示改写 | [Brief 0.2.1](skills/brief/SKILL.md) 保留要求与权限。0.2.2 因遗漏必要输入未替换日用版。[0.2.3 入口](variants/bench-entry/brief/SKILL.md)仍为候选。可用 `briefbench test` 查询结果及管理个人规则。 |
| 文章与成本 | [来源导入和选题](docs/technique-selection.md)支持提取上下文、指令匹配、缺口归组、冻结选题与按兼容性复用。十题默认筛查与四题诊断分开。四题冷启动预计 12 份作业，已有兼容普通组时只补 4 份。订阅占比需实测。 |
| 质量测量 | `56ea13c` 完成[四部分离线实现](docs/technique-selection.md#quality-workflow)。小型 Python 报表可比较联合与独立修改，固定网页表单可检查不同宽度的布局与交互。支持已校准模板的扩充与独立留样审计。真实维护时间和读者审美需要各自的证据。 |
| 文章结果 | `70f5ae2` 完成[结果复核](bench/2026-12-18-findings.md#reconciliation-on-20-december)。[索引](bench/public-evidence.json)共 122 个编号，可共享比较。40 个有场景建议，其中 21 个可尝试、6 个建议省去、13 个普通请求已做到。其余 82 个保留证据。相对日用版的增益均未测，正式采纳 0 项。 |
| 测量边界 | [离线记录](docs/technique-selection.md#offline-verification-record)保留 17 对程序和 30 对页面的校准，以及两批合成短文的首次查准率 23/26 和 18/21。旧材料已参与开发，不用于新文章的泛化声明。最后一轮开发和复核未新增真实评测调用。 |

## 保留的未决项

这些事项保留原有状态，不阻塞新文章的准备，也不触发新任务。

- [提问研究第二轮](claims/results/questions-first.md)已跑完 121 对，按预定方案等维护者阅读后再评分。[四个真实请求](docs/skill-acceptance.md#interactive-captures-on-26-november)等待请求者判断。Q09、Q10 的三对盲评分歧保留。
- [独立验证及费用估算](docs/technique-selection.md#costs-and-remaining-evidence)留作参考。只在新问题确实需要时再评估。H、U、`reports-1` 保持锁定，I 保持关闭。缺失用量的尝试不得补跑。
- Stage 1 和 Stage 2 指本次开发收尾与后续文章工作。[构建计划](docs/build-plan.md#1-phase-map)中的产品阶段和正式发布条件继续有效。旧交接、原始账本和回执不提供新授权。

## 新环境与历史记录

已有工作目录先看 `git status -sb`，从干净的 `main` 开始。新机器按[项目说明](README.md)准备源码和 uv。仅在需要双端协作时按下方步骤配置。

### 双端初始化

1. 中文简报本轮目标和步骤。先找已有的两个工作目录，核对各自的 `git remote get-url origin`、`git status -sb`、`git rev-parse HEAD`。同一台电脑上各用独立克隆。优先沿用 Claude 已接过工单的原克隆，里面有本地进度。若 `briefbench` 已是执行端，可用 `briefbench-codex` 作为开发目录。只在共同父目录为缺失的副本执行相应命令，不在项目内嵌套克隆。

   ```sh
   git clone -b main https://github.com/Freedom-Jack/briefbench.git briefbench
   git clone -b main https://github.com/Freedom-Jack/briefbench.git briefbench-claude
   ```

2. 在 Codex 副本核对 Git、uv、标准 CPython 3.15。已有开发分支先 `git fetch origin`，仅在分支正确、干净且落后时执行 `git merge --ff-only origin/main`。有分叉、修改或在途任务就保留原状。不要更新正在执行的固定版本。GitHub 写权限、Codex 和 Claude 的登录分别在新机器配置。不要传输凭据。

   ```sh
   git ls-remote origin refs/heads/main refs/heads/work-orders
   git rev-parse HEAD origin/main
   uv sync --locked
   uv run --locked briefbench --help
   ```

3. 工单工具独立于本仓库。已有安装和自定义设置保留。获准初始化时只为缺失的客户端安装。核对[工具仓库](https://github.com/Freedom-Jack/agent-work-orders)后在项目外执行，Windows 用 Git Bash。安装完成后客户端若尚未识别技能，开新会话。无需把旧账号配置复制过来。

   ```sh
   git clone --depth 1 https://github.com/Freedom-Jack/agent-work-orders.git
   cd agent-work-orders
   sh install.sh codex
   sh install.sh claude
   ```

4. 常规开发只在主副本进行。跨机或需要断点续办时，通过独立的 `work-orders` 分支交换已复核的工单，永不合入产品分支。同机已获授权的单次复核可以直接在独立副本检出固定提交，核对导入位置、测试结果和干净状态，避免重复建单。已交付的工单仍按原流程复核验收。新会话不继承开关，用户显式发 `$work-orders review` 时复核回传，`$work-orders on` 才开启持续派单。本次交接时没有待接工单。文档中的命令示例不会触发技能。缺工具或登录时继续不依赖它的本地工作。

[本轮详细记录](https://github.com/Freedom-Jack/briefbench/blob/70f5ae2b3a38a4980c13bdb9886bfe6915267b24/PROJECT_HANDOFF.md) · [前期开发历史](https://github.com/Freedom-Jack/briefbench/blob/b5864e9732689833fc27aa1d152bdf47b42f641f/ROUND_HANDOFF.md) · [代码与测试导航](docs/design.md#agent-walkthrough) · [旧研究脚本](docs/article-run.md#december-development-comparisons)

## 工单与权限快照

| 记录 | 接手处理 |
| --- | --- |
| [首轮表现回传](https://github.com/Freedom-Jack/briefbench/blob/288115908ab290fb3a7d6211f61d48be80ad8262/orders/20261216-184902-270/RESULT.md) · `15b045e` | 当时报告额外用量开启，两个版本各 8 行在推理前暂停。已用脚本回复[离线核对路径](docs/skill-acceptance.md#preserving-a-clear-request-16-december)。16 行仍未实测，不能据此判断改写表现。账户历史记录不能推断现状，本轮协作许可不授权重跑。 |
| [增量、提问成本与订阅保护](https://github.com/Freedom-Jack/briefbench/blob/3e7d9fbcb23d4097c354751895c26a15f006ebfe/orders/20261216-222614-1897/RESULT.md) · `4d7bb0e` | 已复核并于 `937e66e` 验收归档。原补丁与已有修复存在冲突，已按开发分支解析器整合。工单原版本缺少独立的 3.14 环境，后续双版本结果只适用于相应整合提交。 |
| [六题编程对照](https://github.com/Freedom-Jack/briefbench/blob/0db8cfd8a4f1b89da0e9d530f2dfd978eea9d401/orders/20261216-170418-30/RESULT.md) · `47b7ca0` | A1 首次 6/6 通过，不开 B1/B2。[只读复核](https://github.com/Freedom-Jack/briefbench/blob/3e7d9fbcb23d4097c354751895c26a15f006ebfe/orders/20261216-222614-1897/artifacts/decision-audit.md) 记录 3 次停顿、6 个问题、6 条答复、7 次引用，其中 4 次涉及缺失决策。12 轮共 439,182 Token，197.776 秒。3 个请求者回合没有记录实际模型。不能推断提问必要性、节约额度或相对效果。 |
| [日用修复](https://github.com/Freedom-Jack/briefbench/blob/4f8765cf1b5b56968e37efaba0710e669313daba/orders/20261216-183747-1566/RESULT.md) · `3e79e87` | 已验收。两处旧测试冲突已在开发分支解决。不要再应用补丁。 |
| [早期验证](https://github.com/Freedom-Jack/briefbench/blob/c696788ded03389b504084ea533e0f3d9a1356f1/orders/briefbench-validation/RESULT.md)、102 条研究、[历史审计](https://github.com/Freedom-Jack/briefbench/blob/1e831fbf48c7f55bc76f2c3db829a32ec8000cd3/orders/20261216-052756-1460/RESULT.md) | 历史证据，按当时版本使用。72 条补充说明是草稿，不重复跑原批次。 |

**分工与停止条件。** Codex 负责架构、核心实现、根因、证据与最终验收，只做足以支持下一决策的本地检查。Claude Code 集中做批量回归、兼容性、资料整理和获准实验。复审后、批量检查前、版本稳定时，按整组工作节省的 Token 和交接成本决定是否合并委派。核对在途任务，不重复派工、不等待外机。无新授权不调用额外模型、不付费、不改账户、不发布。禁止 API、自动购买和超额回退。用量不全或剩余额度不明即停。只按原版本、原账本、原预算续办合格工作。

**本机保留。** 代码开发无需搬私有数据。原机保留 `BRIEFBENCH_HOME`（默认 `~/.briefbench/`）、原始任务、冻结包、人工验收材料、`docs/status/`、旧验证副本、工单私有检查点及未回传补丁。不要提交私有提示、逐题输出、账号信息或日志。只在原执行环境核实旧实验，不用公开摘要恢复执行。保留旧副本直到确认新机接手完成。[数据约定](docs/data-formats.md) · [维护流程](docs/maintenance.md)
