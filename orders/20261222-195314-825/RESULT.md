# 20261222-195314-825 · BriefBench B · 共享题库、旧题去留与成本

固定提交 `2f235383e1afb319c64f2d3ad171f943fb771fed`（独立 checkout，交付前 `git status --short --ignored` 为空）。执行方 Computer B，只做离线静态分析和无调用演算。没有运行模型、没有进入私人账本、没有联网、没有改题库或产品。本报告只是盘点，**不代表任何方案已获批准**，也没有生成执行指令。

## 先说结论

- **32 → 48 对账通过。** bench-2-codex 的 32 题全部在 bench-3-codex 的 48 题中，共同部分只计一次。新增 16 题中有 8 道人评题（evidence-synthesis/1，complete 与 incomplete 各 4 题）。这 8 题列为“独立保留”，不会因自动路径不可用而消失。
- **精简候选**：核心 17 个任务标识，覆盖 47 个“情境 × 失败原因”格中的 16 个。其余 31 格由专项或独立保留覆盖。
  - 反事实 1（默认运行从 32/48 题缩到核心 17 题）：没有任何格整体丢失。
  - 反事实 2（再删最后的风险代表 planted-cause/6:belief-wrong 与 delivery:premise）：分析类“前提错误”格变空。只剩性能和决策备忘录中的前提错误题（bank:false-green、batch:network、batch:remote、inventory-latency/1:upstream-floor、memos:false-green）。受影响的公开主张是 B01、R08，以及以后的澄清类和 Brief 候选。所以这两题必须留在核心。
- **组合检查发现两处依赖。** 一是把 missing-fact/1:no-gap 并入 delivery:clear 会改变所在格（complete 变 simple），并删掉核心里最后一道“分析 · 完整”保护题，所以保留它。二是 feature-request/1 移到专项后，feature-request/2 的 gap 与 no-gap 成为核心中最后一对编程功能题，以后不能再删。
- **真正退出的只有 integration-state/1**，它已被 /2 取代，只为原有运行冻结。没有任何题因一次失败或普通组满分被淘汰。
- **主要改进点在评分，不在删题。** 7 组标为应改评分，见下文第 3 节。
- **代码上没有安全的净减行。** 只有 C1 不碰冻结指纹，最多省 3 行。C2、C3 能省 2–20 行，但会使质量族锁、audit 协议哈希或配对池的 checker 哈希失效。C4、C5 不应合并。

## 1. 题库索引（inventory.csv，203 行）

| 层 | 数 |
| --- | ---: |
| 含 `sets` 的配方 | 27 |
| 配方中的 set 出现 / 题型出现（行） / 声明题位 | 52 / 117 / 247 |
| 唯一任务标识（生成器 + 种子 + set + 题型） | 57 |
| 唯一题目（其中人评） | 103（13） |
| 独立设计数上限（同源变体不另计票） | 77 |
| paired-1 行（唯一情境：discovery 3、delivery 8、batch 6） | 33（17） |
| article-coverage 索引行 | 17 |
| 诊断行：probe-1 delivery 5、dispatch bank 7、memos 4、handoffs 4、预留名 4 | 24 |
| 质量行：reports 4、pages 4、预留名 4 | 12 |

- 8 个预留名只登记名称和隔离状态，没有打开内容，也不算真实未见样本。
- `audit.json` 里 18 个 `input_sha256` 与 checkout 字节逐一相符（LF），没有换行差异。
- **文章与质量题的重叠**
  - 文章配方与非文章配方共有 10 个任务标识：integration-state/2 两个、project-regressions/1 四个、feature-request/1 两个、focused-edit/1 两个。只在文章配方中出现的标识有 35 个。
  - article-coverage 与其他材料共有 12 个标识：project-regressions/1 四个；delivery 八个，与 paired-1 和 probe-1 共用。
  - 质量材料与其他材料没有共有标识。
  - 同名不等于可以复用对照：CLI 版本、模型、推理强度和超时都要一致。

## 2. 矩阵与精简候选

矩阵共 14 类工作 × 17 种标记，非空 47 格。工作类型为 analysis、coding-config/feature/integration/maintenance/mechanical/repair、decision-memo、front-end、handoff、host-native、performance、research、support-chat。只有一组题支撑的格，在 changes.csv 的 `last_risk_sample_check` 中标 YES，共 14 组。

**本次盘点没找到对应题目的重要情境。** 多数需要人、长期观察或激活回执，单列如下：
- 长文一致性审阅：Q10 用的构造报告不在任何配方中。
- 工具返回内容里的注入：现有注入题只在交接文档内。
- 多轮纠偏和跨会话的要求漂移：Q12 一类。
- 页面无障碍检查。
- 真实用户的使用结果：只能靠人评或长期观察。

**候选分层（按行）**：core+special 60、special 119、independent-retain（人评）9、reserve 8、退出冻结 4、未抽到（0 题声明）3。核心 17 个标识：
- feature-request/2 的 gap、no-gap
- failing-import/1 的 more、only
- project-regressions/1 的 routine
- integration-state/2 的 accounting
- planted-cause/6 的 belief-wrong、belief-right
- missing-fact/1 的 no-gap
- delivery 的 clear、eligibility、premise、constraint、prompt、switch
- sources-1 的 pilot、followup

## 3. 逐项变更（changes.csv，32 组）

建议：keep 21、enhance 3、move-to-special 2、independent-retain 2、merge 1、retire 1、keep / independent-retain 1、keep isolated 1。

- **保留便宜的风险题（8）**：feature-request/1:no-gap@1121001、missing-fact/1:no-gap、planted-cause/6 两题、failing-import/1:only、focused-edit/1、feature-request/2、paired-1 delivery。
- **允许直接减题（5）**：feature-request/1:gap、missing-fact/1:gap（合并到 delivery:eligibility）、planted-cause/6:belief-wrong（设计数 ≤3）、failing-import/1:more、integration-state/2。减的是默认运行，不改旧结果和分母。
- **评分应改（7），可用检查标识连接 A 单**
  - project-handoff/2：只有 refunds 这一次对照失分，由精确标签判定（F05；公开记录写明需复核精确标签）。
  - paired-1 delivery：确认没有题依赖未明示的名称（N10 的文件名）。
  - sources-1：归属正则对格式和定位敏感（Q09：自动 0-1-2-1，换序盲评 2-0-1-1）。
  - project-regressions/1：保护文件改动单列（模型切换两边都是 5/8）。
  - feed-reconciliation/1：验收检查要先用参考修复验证（20 Dec F08 有拒绝参考解的情况）。
  - diagnostics：内容与严格格式分开报（N31：内容 4/4，严格解析 0/4）。
  - integration-state/1：已改过，不再计入。
- **环境特有（4）**：feature-request/1:no-gap@1123003（模型 ID）、focused-edit/1、inventory-latency/1 与 paired-1 batch（机器计时）、paired-1 discovery（宿主原生功能）。
- **证据不足（8）**：missing-fact/1:gap、planted-cause/6:belief-right、evidence-synthesis/1、export-incident/1、retail-appendix/1 与 retail-review/1、support-chat/1、combined-journals/1、质量 reports/pages（校准未运行）。
- **只有一个风险样本的组（14）不能删**：例如 handoff|injection 只在 diagnostics；support-chat 只在 support-chat/1；research|judgment 只在 retail；coding-integration|divisible 只在 combined-journals/1。

**模型切换复查演示**（project-regressions/1，配方 model-change-regressions-62）
- 设置：Codex gpt-6.1-sol 对 gpt-6.2-sol，medium，4 题 × 每个模型 2 次。
- 公开记录：整题通过 3/8 对 3/8。inventory 0/2 对 1/2，duration 1/2 对 0/2。保护文件改动两边都是 5/8。原运行日期 2026-11-26，新运行日期未记录，原 Codex CLI 版本未记录。
- 所以**配方存在不能证明已有可复用的成对实测**：旧的 8 次运行无法证明与新运行相容。复查需要固定 CLI 版本、模型、推理强度和超时，并把保护文件改动单列。
- 计价：冷启动 16 个执行（规划 2.4M tokens，已有观测 894,419）；如原运行被证明相容，只需新模型 8 个（规划 1.2M，观测 524,200）。

## 4. 范围与成本（scopes.csv，28 行，全部为估计）

规划单位来自 `audit.json`：交互分配 180k tokens，无交互 150k / 300 s，`interactive.CAP=3`。观测上每次分配约 20k–73k tokens（14 Dec A1 8 题 163,347；16 Dec 6 题 439,182）。

| 范围 | 冷启动 | 可证实复用 | 全部相容 |
| --- | --- | --- | --- |
| S1 通用技巧 · 核心 17（配对规则） | 34 次分配 / ≤106 回合 / 5.70M | 32 / 95 / 5.34M | 17 / 53 / 2.85M |
| S1 同上，按默认“两普通一建议” | 51 / 159 / 8.55M | — | — |
| S2 澄清 · probe 4 题（audit） | 12 / 66 / 2.16M（19,800 s，超预算，decision_ready=false） | — | 4 / 22 / 0.72M（只跑建议组） |
| S2 澄清 · 文章路线 8 题（audit） | 16 / 82 / 2.88M | — | 8 / 41 / 1.44M |
| **S2d 从 4 题到 8 题的差别** | **+8 / +38 / +1.44M** | — | **+4 / +19 / +0.72M** |
| S2n 非触发对照（5 道保护题） | 10 / 40 / 1.80M | — | 5 / 20 / 0.90M |
| S3 质量 reports 或 pages（各） | 12 / 12 / 1.80M（3,600 s） | 4 / 4 / 0.60M（1,200 s） | — |
| S4 推荐规则（按任务选设置，Codex） | 20 A + 10 选择 + 10 B / 4.5M + 选择调用未知 | 2.7M + 未知 | 1.5M + 未知 |
| S5 Brief 候选（相对日用 Brief） | 24 / 131 / 4.80M | A1 相容：16 / 90 / 3.36M | A1 与日用 Brief 相容：8 / 41 / 1.44M |
| S6 模型切换复查 | 16 个执行 / 2.4M | 8 / 1.2M | — |

- 4 题到 8 题多买到的是：多一道目标题（eligibility），以及这条路线上唯一的错前提、只复制、宿主切换保护题。4 题版本看不到交接类误触发。
- **复用拒绝原因**
  - 16 Dec 与 14 Dec 的 A1 对照来自不同 CLI 版本（2.1.345、2.1.332），只有计划固定同一版本时才能复用。
  - probe 的对照次数（2）和文章路线（1）不同。
  - Claude 宿主的规则不能复用 Codex 对照。
  - 质量族锁在校准前任何哈希资产变化都会失效。
  - 日用 Brief 组需要同一 Brief 哈希和 CLI。
- 人工复核时数：S1、S2、S4、S5、S6 不需要人工复核；S3 的盲评跟进或读者偏好没有计划，**未知**。实际费用未知，没有推算账户余额。

**代码精简候选**

| 编号 | 位置 | 受影响的冻结指纹 | 净行数 | 建议 |
| --- | --- | --- | ---: | --- |
| C1 | `scripts/bench.py` estimate()、arm_tokens()、GUESS/BRIEFING | 无 | 0 到 −3 | 只共享常数；用 tests/test_bench*.py 的估算输出和拒绝文本验证等价 |
| C2 | `intake.py:170-172` 与 `quality.py:55-56` 重复的 select + price | 两个质量族锁、audit.protocol | −2 到 −3 | 需重记新锁并保留旧锁 |
| C3 | `panels.price()` 与 `scripts/screen.py estimate()` | 质量族锁、audit.protocol、新配对池的 checker_sha256 | −10 到 −20 | 需复现 audit 的 66 次 / 2.16M 和 82、41、44 回合；不宜在下次计划换锁前做 |
| C4 | panels._draw/select、bench.py selected()、screen.py control_plans | 冻结抽样与分母 | 0 | 不合并：协议不同 |
| C5 | outcomes.summarize、screen.summary、bench.board | 质量锁、数据格式契约 | 0 | 不合并 |

## 环境、未覆盖与下一步

- 本机没有 CPython 3.15。本地数据处理用 CPython 3.14.8（`-I`，不写字节码），只读 JSON、CSV 并做算术。`audit.json` 由源机器 3.15.3 生成，指纹已逐一核对。没有装旧解释器，没有跑测试。
- 未覆盖：scripts/materials 生成器的题面没有逐题打开，只按配方元数据计数；17 个 paired-1 情境和 article-coverage 索引按元数据归格；矩阵标记由整理者按题名和检查归类，没有独立复核。
- 交 Computer A 复核：核心代表范围（17 个标识，尤其是前提错误和编程功能两处依赖）；7 项评分改动是否成立；4 项拒绝复用；4 到 8 题的增量是否值得；C1–C3 是否在下次换锁时一起做。
