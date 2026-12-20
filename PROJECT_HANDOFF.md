# BriefBench 开发交接

**2026-12-20 · 文章回传已复核**　从 `quality-coverage` 的 `56ea13c` 接续。122 个编号里没有具备资格且有可核验冻结候选的日用版增益比较。没有任何一条因此正式采纳，日用 0.2.1 保持原样。可查 [40 条场景建议](bench/2026-12-18-findings.md#reconciliation-on-20-december)，其中 21 条适合有条件尝试，6 条提醒省去额外开销或规避风险，13 条普通请求已经做到。按编号计，可能复用同一比较。

**从这里查**　`uv run --locked briefbench test N16` 同时列结果、实用条件、共享费用和采纳状态。`uv run --locked briefbench bench preview --history "F03 N16 Q09"` 的 `findings` 与早期快照分开。`bench campaign --offline FILE` 导出可筛选的公开页面。私人规则只在本人明确选择并确认原文后保存，措辞仍属未测。F03、N17、N34 的提示块外标注没有加入产品。

**复用边界**　新协议把校验记录与评分环境一起核对，整批混用环境会停止判断。旧版本的计划留在原提交读取。只核查公开汇总及合成样例，没有重新评分私人答卷。本轮没有新增评测调用。待解决的是[独立验证](docs/technique-selection.md#costs-and-remaining-evidence)和真实订阅用量核算，尚未授权。优先检查未见文章分流是否可靠，按问题决定是否值得收集真实作品。不要重跑旧队列。

**离线复查**　[验收记录](docs/technique-selection.md#offline-verification-record)保留修正前后数字。先前 15 篇短文的首次查准率仍为 23/26。针对误收的叙述句修正后，同一材料回放为 23/23。另两组 48 条合成建议在修正后分为可测 10 条、需独立证据 6 条、范围外 32 条。另一次 14 篇混合短文检查，首轮查准率 18/21、召回率 18/18，出现 3 句历史叙述误报。调整后回放 18/18。两批混合短文的首次查准率均低于候选目标 95%。所有材料均已用于开发，下次验收需另留作者、文章和场景。

**2026-12-19 · 质量评测**　以 `e3cf887` 为基线完成[研究提案](docs/research/quality-coverage/report.md)的四阶段离线实现。从[完整示例](docs/technique-selection.md#a-runnable-rehearsal)或 `uv run --locked briefbench bench article FILE --save --json` 开始。用保存的 `revision` 做 `bench quality plan`，从本地答卷走到分项判断、盲评和封存验收。用 `quality grow` 验证共享变体。只对两类窄场景提供开发判断，两份合格作品仍可比较。人群审美、真实维护负担、自然文章准确率和节省额度尚待独立验证。未使用真实评测模型或重评私人答卷。旧实验保持关闭，日用 Brief 0.2.1 未改。

[本轮核验](docs/technique-selection.md#offline-verification-record)与[后续验证预算](docs/technique-selection.md#costs-and-remaining-evidence)分开。继续开发时先检查登记状态、两个 `quality check` 与完整回归。受代码预算约束，四个已结项专用启动脚本按[版本和校验值](docs/article-run.md#december-development-comparisons)归档。原结果保留。历史材料的哈希失配时用原版本核对，不能授权新实测或替换旧对照。

**怎么解读输出**　`bench article` 读取本地原文。单独给网址只查历史。首次用 `uv run --locked briefbench bench quality check reports --json` 和同命令的 `pages` 检查本机环境，核对 `passed`、`pinned`。算法先判断现有证据能回答什么。没有同条件实测时，计划只列缺少的答卷。桌面和窄屏上低对比度文字变少可以实测，读者更喜欢哪个页面仍需盲评。两个入口同时修改少改一处时，也要看只改一个入口会不会破坏另一个。单看正确率或总分会漏掉这些差别。

**离线检查范围**　独立源码副本通过 17 对代码、30 对页面的正反校准及 8 次重复检查。冻结实现后又用 15 篇自编短文检查，23 条标注建议全部找回，另有 3 句叙述被多提取。13 条有直接检查、2 条需独立证据、8 条超出范围。三句多提取的叙述均未进入比较。以上材料已用于开发复核，后续自然文章验收必须另留样本。沿用现有 `briefbench` 入口，无新增运行时依赖。

**回归记录**　Python 3.11.17 下执行 `uv run --locked pytest`，1,752 项通过，2 项仅适用于 Windows 的检查跳过，10 项 `live` 测试排除。45 项新增质量检查包含在通过数内。工作区复读独立副本的 4 个合成批次，64 份答卷均可复用，未修改证据文件。当前 `src/` 与 `scripts/` 共 20,625 行 Python。当前无需恢复任何实测，独立验证仍未获授权。

**2026-12-18 · 文章批次结账**　[公开索引](https://freedom-jack.github.io/briefbench/?lang=zh)覆盖 122 个编号，保留原有 60 条历史快照。按编号用 `uv run briefbench test Q08` 查看。最新 17 项中，8 项做了普通组检查，9 项受阻。普通组未出现适合新增指令补救的错误，没有新配对。优先复用现有结果，见[复核记录](bench/2026-12-18-findings.md)与[当前队列](BACKLOG.md#resume-here)。下文各节点的待测数是当时的状态。

**当前基线**　日常开发统一从 `main` 开始。日用 Brief 保持 0.2.1，只优化用户提供或明确指定的提示词，必要时澄清。先查[已有记录](docs/paired-screen.md#private-history)和[待测文章](BACKLOG.md#resume-here)。不用单独做版本改写或试跑。新实测及结果公开须按批次确认。下文按日期保留历史。

**2026-12-18 · Q10 长文审阅已结束**　[声明卡](claims/document-consistency.md)记录从 Claude 应用到只读命令行的迁移。本机独立交接保留原始盲评、争议项、来源定位和分项成本。用原账本和 [review-packet 的 --report](docs/paired-screen.md#review-existing-answers) 离线查看。按预设规则已足以保持日用版不变，争议仍未获人工裁定。Q09 单独存放。其余 14 条待选，不自动续跑。

**2026-12-18 · Q09 首轮记录**　Q09 已配对收回，保留原始评分和[独立换序盲评](docs/paired-screen.md#review-existing-answers)两份记录。旧回执用同一私有账本加 `--report` 离线读取。第二阶段已取消，未测相对 Brief 的增益。另 15 条待选，公开库仍为 60 条，日用 0.2.1 不变。先运行 `uv run briefbench test Q09` 查本机记录，再看[复核说明](docs/paired-screen.md#review-source-attribution)和[当前队列](BACKLOG.md#resume-here)。新实测需单独授权。

**提示技巧基准 · 本地开发版**　基于 `prompting-techniques` 分支 `2618672` 的 `diagnostics/1`。私人记录和离线页面仅在本地。按[当前队列](BACKLOG.md#resume-here)和[本次限量交接](docs/CLAUDE-HANDOFF.md#prompting-diagnostics-1)继续。本地 28 项按文章展示，每项给出按情境区分的建议。实验证据、相对当前 Brief 的增益与正式采纳分别列出，不能据本地清单更新公开结果。保留日用 0.2.1、默认十题、原始成绩和所有停止决定。

**上一轮主线整合 · 2026-12-18 UTC**　下一轮从 `main` 的最新提交开始。先读[本轮开发记录与后续任务](https://github.com/Freedom-Jack/briefbench/blob/round-2026-12-handoff/ROUND_HANDOFF.md)和[当前队列](BACKLOG.md#resume-here)。`round-2026-12-handoff` 保存本轮历史和交接快照，`work-orders` 单独保留工单与回执。新工作从 `main` 建分支，原有固定版本的工单仍用各自的提交。日常开发只需在锁定的 Python 上跑一次离线套件。

## 新电脑只需各说一句

**Codex** 在准备放项目的空目录里发送下面这句。已有仓库就直接在里面说「按 PROJECT_HANDOFF.md 接手继续」。

> 接手 https://github.com/Freedom-Jack/briefbench.git 的 main 分支，按 PROJECT_HANDOFF.md 完成同机双端初始化并继续核心开发。保留已有环境，缺少时安装 work-orders，暂不派新单。

**Claude Code** 在自己原来的 BriefBench 仓库或下方的 `briefbench-claude` 里，确认没有另一个执行者正在跑同一单后发送：

```text
/work-orders pickup
```

只接现有未完成工单，按原单范围连续完成和回传。队列空就停止。若旧机器仍在执行，保留原执行者和私有检查点，不在第二份副本重跑。无需复制两边的聊天记录。

## Codex 首次初始化

1. 中文简报本轮目标和步骤。先找已有的两个工作目录，核对各自的 `git remote get-url origin`、`git status -sb`、`git rev-parse HEAD`。同一台电脑上各用独立克隆。优先沿用 Claude 已接过工单的原克隆，里面有本地进度。若 `briefbench` 已是执行端，可用 `briefbench-codex` 作为开发目录。只在共同父目录为缺失的副本执行相应命令，不在项目内嵌套克隆。

   ```sh
   git clone -b main https://github.com/Freedom-Jack/briefbench.git briefbench
   git clone -b main https://github.com/Freedom-Jack/briefbench.git briefbench-claude
   ```

2. 在 Codex 副本核对 Git、uv、Python 3.11+。已有开发分支先 `git fetch origin`，仅在分支正确、干净且落后时执行 `git merge --ff-only origin/main`。有分叉、修改或在途任务就保留原状。不要更新正在执行的固定版本。GitHub 写权限、Codex 和 Claude 的登录分别在新机器配置。不要传输凭据。

   ```sh
   git ls-remote origin refs/heads/main refs/heads/work-orders
   git rev-parse HEAD origin/main
   uv sync --locked
   uv run --locked briefbench --help
   uv run --locked briefbench bench preview --daily
   uv run --locked briefbench bench preview --history "F19 N10 N15 N16"
   uv run --locked briefbench init daily-review --a skill:skills/brief --b skill:variants/faithful-daily/brief --preview
   ```

   日用预览显示 Bench 选中的版本和两端检测到的技能包指纹。混合查询里，F19 有公开比较，N10、N15、N16 显示研究来源。三项预览均不调用模型。最后一项中，基线指纹以 `b2771211` 开头，0.2.2 候选指纹以 `da68f96f` 开头。旧 0.2.2-rc.1 的指纹以 `5f74cb85` 开头。后续改版以[冻结记录](docs/skill-acceptance.md#daily-candidate-022-17-december-2026)和版本历史为准。无需预装日用 Brief。

3. 工单工具独立于本仓库。已有安装和自定义设置保留。获准初始化时只为缺失的客户端安装。核对[工具仓库](https://github.com/Freedom-Jack/agent-work-orders)后在项目外执行，Windows 用 Git Bash。安装完成后客户端若尚未识别技能，开新会话。无需把旧账号配置复制过来。

   ```sh
   git clone --depth 1 https://github.com/Freedom-Jack/agent-work-orders.git
   cd agent-work-orders
   sh install.sh codex
   sh install.sh claude
   ```

4. 常规开发只在主副本进行。跨机或需要断点续办时，通过独立的 `work-orders` 分支交换已复核的工单，永不合入产品分支。同机已获授权的单次复核可以直接在独立副本检出固定提交，核对导入位置、测试结果和干净状态，避免重复建单。已交付的工单仍按原流程复核验收。新会话不继承开关，用户显式发 `$work-orders review` 时复核回传，`$work-orders on` 才开启持续派单。本次交接时没有待接工单。文档中的命令示例不会触发技能。缺工具或登录时继续不依赖它的本地工作。

## 接手后先做什么

- **12 月 18 日入口决定**　用户只学一个入口：`/brief --bench` 加要测的东西（Codex 里是 `$brief --bench`），普通 `/brief` 不变，仍只有 `brief` 和 `briefbench` 两个入口。分四步：先做不改 Brief 的测试命令、测试卡和固定结果卡；下次 Brief 升版本时在 SKILL.md 加分流规则；再做私有 Brief 的保留与撤回；只读历史页需要时再做。12 月 18 日已按用户要求完成第 1、3、4 步（`uv run briefbench test`，不调用模型）；第 2 步做成 0.2.3 候选 `variants/bench-entry`，等两端实测和用户同意后才替换 0.2.1。[设计决定](docs/design.md#2026-12-18-one-user-entry)

**日用验收 · 12 月 17 日。** 日用版保留 0.2.1。独立候选 [0.2.2](variants/faithful-daily/brief/SKILL.md) 已补上两处边界。避免重复消耗额度的偏好允许免费检查，明确禁止的检查仍然禁止。工程建议不会自动增加执行、说明选择或解释跳过的义务。两端均已检查加载，按后续要求仅用 Claude Code 比较效果。两份盲评都判定新版有遗漏必要输入的退步，未达换版条件。原排除用量和另一端的部分结果单列，详见[验收决定](docs/skill-acceptance.md#daily-candidate-022-17-december-2026)。旧四例不计入本轮。不要在 Codex 再跑技巧或版本实验，未替换用户安装。

**本地研究。** 已按文章复核 28 条提示技巧。实测效果、加入现用版的增量、是否适合日用分开判读。运行记录、中文清单、用户原文、用量和逐题结果都只留本机。先看已有证据，补评分之前核对参考答案。N15 和 N16 共用的第一版普通组缺失终态用量，账本保持锁定。第二版先查原账本，避免重复测量。此前的普通交付题无法验证命令汇报。当前已为 R07 分开显示实际性能增量、真实目标和挑战目标，旧结论不变。

**新增文章。** 见[自动整合和固定预算选题](docs/technique-selection.md)。已实现导入及维护时离线分析、按条件区分主张、历史检索、缺口聚合、分层锁题、留出隔离和预算核算。中英文线索按每段最多两个候选提示相近记录，`signals` 解释命中原因。`review_groups` 汇集动作相同或线索相同的未决条目供一起复核。对照原文确认方向、条件和干预，再按同一份草稿批量标注。仅有相似线索时不合并主张、不转移成绩。四题探测只做诊断，原十题默认规则不变。导入、维护和回执校验触发缺口诊断。固定记录查询与合成发货决策支持自动核验。验收条件、资料中夹带指令和矛盾证据可共用一套四题生成器。核准后只入本机私有题库，条件或评分不同需重新复核。通用评分器生成、跨域语义等价认定和小组题自动实跑均未启用。N15 和 N16 共用的新评分器为 `reports/2`，旧回执须用原启动器。

先读 [AGENTS.md](AGENTS.md)、[设计与文档优先级](docs/design.md#read-this-design-in-layers)、[阶段门槛](docs/build-plan.md#1-phase-map)、[最新队列](BACKLOG.md#resume-here)和[标准续办流程](BACKLOG.md#standard-continuation-procedure)。最新队列覆盖下方快照中过时的待办。按需查[代码和测试导航](docs/design.md#agent-walkthrough)。产品维护按 `uv run --locked briefbench maintenance` 的实际提示进行，新环境可能创建本地待审票据。没有做完检查不得登记完成。没有旧账本不影响开发。

1. 先查远端工单。换克隆后已读状态可能丢失，按下表的工单、提交和附件比对，别把历史回传当成新任务。增量、提问成本和订阅保护单已归档。保留原始凭证和未决项，不重复执行旧单或应用旧补丁。
2. [N10 的离线路径](claims/ask-questions-first.md#missing-project-context-16-december-2026) 已覆盖选题、信息来源、文档已有约定时免打扰、私有候选和日用对照。优先复用 [现有合成用例](tests/test_article_exchange.py)。可用 `uv run --locked briefbench bench screen ordinary --worker claude-code --panel context-1 --plan --json` 预览两道 A1 对照题，预计处理 36 万 Token，最多 11 次角色调用。预览不调用模型。尚未跑这组真实对照，没有效果结论。保留已满分对照的停止原因，禁止为了得出收益改题。
3. 对照最新回传筛选文章和技巧，先复用已有记录。[N16 和 N15](docs/bench.md#article-coverage-before-running-controls) 先核对本机冻结账本和停止决定，不重跑。`reports-1` 保持锁定。旧的私人成绩继续保密。
4. 每轮开工简报，连续工作最多 30 分钟，完成可验证的阶段就收尾。更新 [BACKLOG](BACKLOG.md#resume-here) 顶部的版本、证据、未验证项、阻塞及下一步。目标或约束变化时同步本页。用中文简短汇报，避免让用户重复解释项目。

## 三个产品与两条演进流程

| 产品 | 最终用户价值 | 当前实现与下一步 |
| --- | --- | --- |
| Brief | 自然地优化 Prompt，保留原意、细节、权限和显式要求，少打扰，提高下游完成质量 | 当前是手动调用的 Skill 0.2.1，核心职责是交付可用提示。待审的 0.2.2 保留可直接使用的提示，区分工程建议、明确要求和授权。早期最小改写和 v0.3 同会话实验单独保留。 |
| Bench | 用低成本的匹配对照判断一条提示技巧何时有用。只纳入与提示相关的 Skill。单独记录设置、命令和工作流带来的影响 | 共享题库、冻结对照、独立判分、成本和复用检查已有。优先发现真实缺口，尽量少跑。记录质量、耗时、Token、订阅窗口及失败和未知量。 |
| Leaderboard | 先看文章和技巧，再跨文章比较适用条件、效果和成本。分清技巧关联、共用运行与共用用量 | [公开数据](bench/public-evidence.json)驱动[筛选记录](bench/campaign.md)和[本地比较页](docs/paired-screen.md#browse-the-public-evidence)。本地扩展回传与公开记录分开。共享对照只算一次，未测、持平、受阻分开显示。 |

**新增文章与固定预算。** 先用 `uv run --locked briefbench bench article "$SOURCE_FILE" --source-url "$PUBLIC_URL" --json` 预览。确认可以本地保留时再加 `--save`。维护时用 `uv run --locked briefbench maintenance --intake --json`。保留标题、段落、案例和列表的出处。明确条件、推断与探索假设分开，复合条件待核。用 `maintenance --diagnose FILE` 查本地复核编号或按配对检查连续指标。用 `--save` 存在本机，人工复核后才能用 `--admit` 将固定版本纳入私有诊断。不同文章即使引用同一句，也要核对是否提出了不同建议。相同原文与条件可以共用比较，近义、相反和子命题只作核对提示。未知输入不会启动模型。

[固定预算设计](docs/technique-selection.md)要求选题时隔离成绩和缓存。四题是可选的离线探测，一道日常、两道适用、一道风险。每题两次普通对照时，冷启动有 12 份工作，普通对照全部兼容时只补 4 份。交互还要计追问，按现有模板最多 66 或 22 轮，均超过示例的 12 次调用预算。两道适用题不能满足三次净胜。保留十题默认方案。尚未实现任意文章的语义确认、任意新题自动生成评分器或四题自动开跑。公开题库和新实测仍须单独复核。

**题库自动迭代。** 先读原文上下文、作用机制和潜在伤害，先定比较再选题。现有 [共享索引](bench/article-coverage.json) 和 [选择逻辑](scripts/screen.py) 能按已审作用选目标与保护题、合并等价覆盖、排除已登记退役题。复用现有题和评分，缺评分先补评分，确有缺口才增最小共享题。当前会区分相同措辞下的不同条件，按适用范围匹配，并且只合并使用相同题目、设置和流程的普通对照估算。后续看实际缺口再决定是否换题。退役只影响未来版本，保留原因、替代、冻结历史、对照和防退化题。原文理解和语义等价判断仍需核实。N16 从私有回合核对编辑顺序、命令、输出和最终答复。N15 只改变一句措辞，明确要求的分组功能与不得增加公开函数的保护题分开判定。只有与主张相关的对照缺口才可继续。[完整规则](docs/bench.md#article-coverage-before-running-controls)

**有效技巧进入 Brief。** 目标是合格结果通过产品机制转成可复核、可回滚的条件规则，避免长期手改 Skill。适合 Brief 的词句和澄清类文章由 `scripts/screen.py` 的 `brief_followup` 复核原始证据，生成私有研究候选，有冻结日用对时另生成当前安装版增量。`init --from-screen` 接续研究，`--daily` 单独比较日用包。独立正式测试与复验通过后才可 `score --stage-brief`，经人工核对和明确批准才可 `--adopt-brief` 激活私有版本。基线变化时重建增量并重新评分，保留原包，不继承旧分数。连续两条规则只验证过合成数据。公开 Skill 采纳与发布另行决定。[候选路径](docs/paired-screen.md#review-a-brief-candidate) · [日用版本](docs/paired-screen.md#activate-a-reviewed-daily-brief)

## 核心决策与证据

- **本次验证**　`2ff1174` 在锁定的 Python 3.11.17 上通过 1,319 项离线检查，跳过 2 项 Windows 专属检查，排除 10 项实测。此前 `b3426e3` 通过 1,293 项。随后加入退出码和受保护文件一致性检查，157 项相关测试通过，与整套检查有重叠。四题共 50,625 种完整或待定状态已穷举核对停止条件。
- **离线复核**　`briefbench review --experiment NAME` 可补齐候选组漏答并保留已答内容。检查结果无效或与胜负矛盾时，先核对原始记录，不按猜测补分。公开来源可按 18 条提示设计、17 条需拆分和 25 条背景资料筛选。

- **当前选题**　先说清楚改变了哪条提示、适用场景、普通做法和可观察结果。来源可以是文章、提示集或与提示相关的 Skill。只做工具执行、领域工作或安装配置的包不参评。跨文章建议分为同一技巧、相关和可能冲突，另查证据是否重复。历史设置或命令结果保留原口径，不计成提示措辞的效果。
- **12 月 17 日首轮验收**　[0.2.2-rc.1](docs/skill-acceptance.md#faithful-editing-17-december-2026) 四题八次首答全部完成，共处理 44,992 Token。候选四题均通过。旧版有一题把 25 个词扩成 90 个词，另有一题对“额外说明理由是否新增义务”判读分歧。宽松判读为 1 胜、0 负、3 双方通过，严格判读为 2 胜、0 负、2 双方通过。复核分歧前不扩大样本。本轮没有下游执行。与早期 16 行计划、四个真实请求和第二轮 121 对人工验收分开。

- **11 月**　保留 `brief` 和 `briefbench` 两个入口，排行榜共享同一证据。研究范围包括公开发表的设置、命令和工作流。验证原生能力必须真实激活。Brief 不执行任务、不擅改设置、不新增交付物或强加领域方法。设置和命令建议只有另证适用性后才可放到提示外。项目自己的改进与外部技巧分开。[决策历史](docs/design-history.md) · [研究边界](docs/design.md#research-scope-and-product-boundary)
- **证据门槛**　开发筛查只决定是否值得继续。正式阶段先校准、冻结方案和样本，再做独立复验、忠实度、成本、伤害与人工验收。分别报告胜负、平局种类、失败和排除。统计判定、产品采纳、发布分别处理。第一轮提问研究结果更差，第二轮已跑完 121 对。[原方案](claims/plans/questions-first-2.md)要求先找出只有一侧通过的配对，由人逐对比照双方的最终答案与预设比率，再读统计结论。四个真实请求仍待请求者判断。[方法](docs/METHODOLOGY.md) · [实验协议](docs/experiment-protocol.md) · [技能验收](docs/skill-acceptance.md)
- **12 月 8–12 日**　公开证据与交互框架已建立。无人接手澄清用 A0，能自行追问用 A1，复制 Brief 用 B1，同会话候选用 B2。两种交互条件分开，改写贡献还需相同信息对照。四题试跑 A1 全过，原扩大计划暂停。H、U 缺用量回执保持锁定，I 保持关闭。禁止换池补跑。对照满分只表示当前比较没有增益空间，不能断言技巧无效或选题导致满分。
- **12 月 14–16 日**　公开 60 条对应 58 份比较记录。扩展研究另有 42 条，共 102 条来源记录。12 个开发信号，10 个在新样本中同方向，正式采纳 0。实跑版含执行端改动，不能归为裸 `f16c566`。依据[原始汇总](https://github.com/Freedom-Jack/briefbench/blob/e6827b3a07c66887a8ca1ff2b98eb4893964fbd6/orders/briefbench-all-advice/RESULT.md)、[适用性判定](https://github.com/Freedom-Jack/briefbench/blob/e6827b3a07c66887a8ca1ff2b98eb4893964fbd6/orders/briefbench-all-advice/artifacts/brief.md)、[比较表](https://github.com/Freedom-Jack/briefbench/blob/e6827b3a07c66887a8ca1ff2b98eb4893964fbd6/orders/briefbench-all-advice/artifacts/comparisons.csv)和[共享对照复核](https://github.com/Freedom-Jack/briefbench/blob/8fd7b4f4d417fdbb65d6c631387958c2c0232d69/orders/20261216-150743-1660/RESULT.md)。
  - B04、N24、N27 只可继续研究设置或命令建议。标价变化不能当成订阅额度节省。
  - F03、N17、N34 有共享证据和规则调整，不可自动删除用户要求。N05、N08 是环境或工作流，N11 增加交付物，N32 是领域做法且评分变过。N21、N35 未重现。
- **交接前的产品代码**　`ba332f2` 按可测作用选题。原八题交付对照全过，与后来的六题编程对照独立。`47afa09` 修复日用版本选择、预览及不兼容对照提示。`7c792db` 和 `1e782e1` 支持[只读回看](docs/bench.md#review-a-saved-interactive-comparison)，区分 Brief 或下游收到信息、零提问与记录缺失。收到信息本身不能证明改写有贡献。
- **12 月 17 日整合**　`67e0a03` 核对项目约定与提问证据，`dfb81df` 区分答复数与引用次数，`514b897` 要求 `bench interactive` 每次启动新任务都须同时给出 `--yes --subscription-only`，包括部分复用和重试。只读回看、计划和全部复用不花模型额度。参数仅传达当次人工确认，不能判断或改变账户状态。
- **日用版与验证**　`23ef0cb` 在确认冻结后、启动试验前和确认采纳后复查关联材料，拒绝残缺的增量包。`9d1ddc0` 核对预定题目、分组、配对标识和回执先后。`311cea3` 核对新计时报告里的解释器、完整命令和单次结果。历史结果保持原判。`311cea3` 在 Python 3.11.17 与 3.14.8 上各通过 1,083 项离线测试，各跳过 2 个 Windows 专属检查，排除 10 项实测。合成数据只验证机制。未更换日用版，未改动或发布公开 Skill。

- **先前整合验证**　`7a8b8d8` 在 Python 3.11.17 和 3.14.8 上各通过 1,264 项离线测试，各跳过 2 项 Windows 专属检查，排除 10 项实测。两个版本都复核了 60 条公开来源的归属、方向与用量。提问次数、打断轮数和重试消耗分开记录。重复字段、矛盾的退出状态和最后一次改动前的旧输出均不能作为匹配证据。已产生的用量仍计入成本。
- **便携性**　空主目录下按锁定依赖安装后可在项目外查询。重复准备默认题库，32 道题和答案的指纹不变。从源码压缩包重建的离线页和技能包与完整检出逐字节一致。已在 Chrome、Edge 和系统 WebKit 视图中检查双语筛选、比较、改写差异和清空操作。仅模拟站点目录，未发布。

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
