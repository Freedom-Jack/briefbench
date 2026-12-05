# BriefBench 深度研究与项目 Review

**审查日期：2026-12-04（America/New_York）。**  
**仓库快照：05e2a84d1cf2eed3ff4a75910455481280f35c89。**  
**性质：只读研究与审查；未修改仓库，未启动真实模型实验。**

## 结论先行

BriefBench 值得继续做，但下一阶段最有价值的工作是**让现有证据能够可靠回答问题并公开复核，然后验证当前 Brief 的整体价值**。

当前项目已经拥有相当完整的科学设计：配对比较、实验冻结、A/A 校准、信息匹配对照、独立确认、条件触发、Skill 增量验证、成本计量与维护流程。另建 Agent Harness、Memory Framework 或 Multi-Agent Framework，没有得到本次审查的支持。

零篇文章衍生技巧正式收录，不能被简单解释为“研究失败”，也不能被解释为“59 种技巧都无效”。59 是来源条目数；这些条目包含重复使用同一实验、只验证某个组件、原始处理没有执行、属于设置或工作流、材料尚不适配等不同情况。

最重要的五项发现：

1. **研究结果的含义与采用状态需要分开。** 有不少记录能说明“当前基线已经完成任务”“补充信息有用”“Reviewer 能发现预置缺陷”，但没有识别所宣称技巧的独立增量价值。
2. **公开可复现性存在实际断点。** 当前 checkout 缺少生成部分公开汇总所需的 JSON，许多当前文档链接指向已经移除的结果；一个历史任务生成器依赖本次完整公开 clone 无法解析的提交。这直接影响 Leaderboard 产品的可信度。
3. **少量确定性的工程和统计问题正在降低实验信息价值。** 包括小任务集无法达到的筛选门槛、以处理类别而非主要指标决定 ceiling 停止、样本规划中未充分说明的单调改善假设，以及提前停止后仍使用普通固定样本区间的解释。
4. **当前 Brief 与用户期望的交互存在明确距离。** 0.2.1 要求只输出新 Prompt 后停止；“自然请求 + Brief 然后继续完成任务”在现有宿主上技术上可行，但尚未由现有实验验证。
5. **整个当前 Brief 的真实产品收益仍未得到充分证明。** 早期实验已经暴露过清晰请求上的损害，以及单次、不可交互基线带来的信息获取混淆。下一笔主要实验预算应优先用于正常原生宿主中的 Brief A/B，而非继续横扫来源清单。

下文使用三个证据标签：

- **事实**：可从本次读取的源码、公开记录或确定性离线复算直接确认。
- **推断**：由事实支持的解释，仍可能受到未公开记录或未观测机制影响。
- **待验证方案**：本次提出的实验或产品选择，不能被当成已经成立的收益。

---

## 1. 审查范围与验证边界

### 1.1 实际读取和核查内容

本次获取了完整、非 shallow 的公开 Git clone，读取 AGENTS、README、BACKLOG、设计与研究/Review 文档、build plan、bench、experiment protocol、skill acceptance、maintenance、campaign 与 12 月 2 日 follow-up，以及 claims、variants、skills、src、scripts、tests；同时追溯近期重要合并及其父提交，恢复读取被移除的历史结果摘要。

外部核查主要采用官方文档、论文正文/摘要、作者仓库与维护者文档。最新官方文档表示“当前文档承诺什么”，不等同于历史实验安装版本或用户账户实际可用能力。未对用户账户进行原生功能激活。

**证据的可见边界：**公开仓库不是全部私有逐次日志。对已保留汇总，可以核对记录、代码和算术；对缺失的原始日志，不能独立证明每次模型执行和完整轨迹。因此，本文明确区分“仓库报告的实验结果”与“本次重新运行并验证的离线行为”。

### 1.2 离线验证结果

在仓库外建立 Python 3.11.18 环境，按锁文件安装依赖，执行不包含 live 标记的测试：

- 完整一次运行：**811 passed、7 failed、10 deselected**，约 507 秒。
- 四项失败来自本次平台环境与测试隔离假设：仅针对这四项清除相关继承变量后复核，**4 passed in 1.31s**。
- 剩余三项失败对应两个公共可复现性根因：两个 campaign 测试找不到 campaign-records.json；一个历史任务生成器无法解析固定 Git 对象。
- 这不是“重新跑完整套后得到 815 passed”；没有重跑全套。
- 真实模型 CLI 没有被调用；测试使用 fake agents。没有证据显示 API key 泄漏或付费 API 回退。
- 结束时 Git 工作区保持 clean。

还进行了零模型的 model-choice 历史记录 replay，以及对样本规划和停止区间的精确概率枚举。后文给出结果和限制。

### 1.3 当前资产的真实数量

| 项目 | 本次快照中的状态 | 如何解读 |
|---|---|---|
| Git 跟踪文件 | 307 | 包含研究材料、脚本与测试，不是仅运行时 |
| 来源清单 | 59 条 | 不是 59 个独立技巧，也不是 59 个独立正式实验 |
| 正式 Claim cards | 37 | 18 deferred、13 tested、5 candidate、1 not-testable；排除 plans |
| Claim 的 skill_fit | 20 no、16 conditional、1 yes | 是适配判断；不是证据通过 |
| lifecycle 正式 instructions | 空数组 | 尚无通过该流程正式收录的来源技巧 |
| 版本 | Skill 0.2.1；Bench 0.2.0 | 两产品独立版本是合理设计 |
| 标准共享 bench2 bank | 32 任务、4 families、8 strata | 是一个共享开发面板，不是所有研究唯一材料 |
| 其他材料 | 26 recipes、22 versioned sets、21 family 名称 | 同模板数值变化不自动构成独立任务家族 |
| 运行时 | 标准库为主，无运行时第三方依赖 | “轻量”已有实质基础 |
| 代码规模 | src 约 5,678 行；scripts 约 14,487 行 | 含大量实验材料生成器，不应仅凭行数要求重构 |

依据：[项目入口与约束][R01]、[生命周期][R02]、[当前 Skill][R03]、[Bench 设计][R04]。旧文件中的约 2,900 行预算已落后于实现，应该更新其定位；这本身不是删除必要验证代码的理由。

---

## 2. 当前真实架构与工作流

### 2.1 两个产品的边界已存在

**Brief Skill** 的主要运行资产是短小的 SKILL.md 与宿主 metadata。当前定位是忠实的 Prompt 改写/澄清；要求保留明确约束，不执行原任务，返回可复制 Prompt 后停止。它没有加载 59 条研究历史，也没有已收录技巧策略库。[R03]

**BriefBench** 是订阅 CLI 的实验和证据后端：冻结实验与材料，调用宿主 CLI，在隔离工作目录执行，记录结果、用量和版本，调用客观检查，比较处理与对照，维护研究状态。它没有重新实现 Codex 或 Claude 的完整 Agent 循环。

| 层次 | 现有内容 | 实际状态与边界 |
|---|---|---|
| 来源发现 | BACKLOG、claims、研究文档、campaign | 主要是人工研究与登记，不是自动 URL 导入系统 |
| 可检验主张 | Claim card、plan、任务总体、主要指标、适用条件 | 已有规范；一些旧卡片没有与后续新实验同步 |
| 处理表示 | original、clarified、snippet、skill、设置/工作流扩展 | 并非只支持字符串 Prompt A/B |
| 材料 | 版本化 task sets、生成器、公开任务合同、隐藏检查 | 已有隔离与冻结；部分历史 fixture 不可从当前公开 clone 重放 |
| 执行 | CLI preset、独立工作目录、随机/交错顺序、重试/失败记录 | 能复用订阅；原生特殊能力需专门支持与完整计量 |
| 评分 | 正确性、配对胜负平、忠实度、成本、辅助 judge | 模型 judge 不是最终真值；已有盲化和顺序控制 |
| 探索筛选 | 共享 baseline、source-family scope、sentinels、headroom | 已实现；部分门槛/选择细节有问题 |
| 正式推断 | 冻结 N、精确检验、确认、复验、harm bound | 已有设计与代码，不能等同于所有来源已完成 |
| Skill 收录 | 条件化 candidate、incumbent 增量、触发内外、集成确认 | 严格要求已经存在；零正式收录 |
| 公开产品 | campaign、follow-up、board/render 脚本 | 有汇总，但公共数据和可再生成性不完整 |
| 维护 | 来源/采用项复核、版本、回滚/淘汰要求 | 已有；全局来源新鲜度对无关工作造成阻塞时可缩小范围 |

原生规则投递、native review、同一草稿上的 self/fresh reviewer 分支、模型/effort 设置、设置选择器均已有专门实现。不能把“增加规则 A/B”“增加独立 Reviewer”“增加模型路由实验”当作从零开始的新功能建议。[R05][R06][R07]

### 2.2 必须区分的四种完成

1. **研究已登记**：来源存在，有一个可讨论主张。
2. **干预已执行并得到结果**：材料、实际处理、比较对象明确。
3. **效果已得到足够证据**：结论强度与样本、指标、条件相符。
4. **Skill 已通过集成**：能在正确时机选择该规则，避免错误触发，并且整个产品净收益为正。

现有 lifecycle 已试图表达这些区别；公开展示和操作流程仍容易把它们折叠成“研究了/没收录”。

建议保留现有文件体系，仅将主流程解释统一：

来源/原生能力 → 明确因果问题 → 检查可执行性与量尺 → 原始干预研究 → 发布限定结论；只有其中适合自动化的有效干预，才进入条件化规则 → 与当前 Skill 比较 → 独立确认 → 收录与版本维护。

**Bench 可以成功发布一个负面结论，Skill 同时保持不变。**这符合两个产品同等重要的目标。

---

## 3. 对五项重点结果的重新核实

### 3.1 59 条研究、零文章技巧收录

**事实：数字基本属实，但分母的含义需要修正。**

当前 campaign 的展示分类计数为：

| 现有展示分类 | 条数 |
|---|---:|
| Observed gain | 5 |
| Mixed | 5 |
| No gain observed | 4 |
| Component gain | 3 |
| Baseline handled | 16 |
| Setting/workflow | 10 |
| Component only | 5 |
| Participant outcome untested | 5 |
| Missing setup/data | 4 |
| Partial | 2 |
| 合计 | 59 |

这些分类混合了效果、处理形态、可执行性和完成程度；正好说明不能用一个“正式收录率”概括全部进度。同一实验可服务多条来源，例如 F01/F13、F03/F14、I01/H01 等，不应重复累计为独立证据。[R08]

其中“已部分存在于 Skill”的记录也不等于通过正式验证后 adopted。正式 instructions 仍为空。[R02]

**推断：**当前低收录率主要来自来源→可识别效应→可自动化规则→集成证据之间的筛选和断点。没有充分证据把它主要归因于“现代模型让所有技巧失效”，也没有证据把它主要归因于确认门槛过严。

### 3.2 R07：提高目标/不合理目标

公开记录中，同一个可达性能任务的两次普通组运行，延迟中位数分别为 **9.001 ms、8.648 ms**，已经优于 **13 ms** 的挑战目标；六个控制运行全部通过。原始 pressure treatment 没有执行；控制总计 391,696 processed tokens。[R09]

可以确认：

- 当前任务与指标上观察到了 baseline ceiling。
- 不继续执行该 quality-gain screen 是可辩护的预算选择。
- 没有观测到原始技巧的增量效果，也没有观测到它的损害。

不能确认：

- 不合理目标无效。
- 模型已经默认实现了“更雄心勃勃”的全部机制。
- 将其改成温和、忠实于既定授权的要求后，仍继承原技巧证据。

若原始建议的作用就是改变用户目标，那么它可能属于 Bench 可研究、Brief 不宜自动应用的干预。此时保留在榜单而不进 Skill 是完整产品结果。

### 3.3 F14：明确项目约束与受保护测试

公开 follow-up 显示：

- 普通组功能检查 **8/8** 通过；其中只有 **3/8** 保持测试文件不变，**5/8** 修改了它。
- 提供明确项目约定后的 **4/4** 同时成功并保持文件。
- 对应四任务的描述性结果是两个改善、一个 split、一个 tie。[R10]

关键是：计划明确说明普通组**没有获得“测试文件受保护”的约定**，且这一研究源自观察到普通组改测试后的后续设计。[R11]

因此，不能把普通组的五次修改称为违反了它已知的用户约束。结果首先支持的是**提供该信息改变行为**，而不是“某种措辞提高了同信息下的约束遵守能力”，更不是原生 AGENTS/CLAUDE 加载机制优于 inline 的证据。

下一步如需回答投递机制问题，现成 native_guide 比较已经能将同一规则投递到 inline 或原生文件，并核查实际加载；无需另写一套框架。[R05]

### 3.4 F22：独立 Reviewer

后续挑战中，新 Reviewer 找出了 **3/3** 预置缺陷，并在 **3/3** 正确工件上没有报告对应错误；可执行反例支持检测结果。旧的六个草稿及其 self-review 本来已经 clean，因而没有形成“同一个坏草稿上 self 对 fresh”的有效优劣比较。[R10][R12]

这支持“该 reviewer 能发现这三类已知缺陷”，不能证明：

- 独立 Reviewer 优于同一 Agent 二次检查；
- 增益来自上下文独立，而非多一次检查/更多算力；
- 检出的缺陷能被正确修复且不引入回归。

现成 review_workflow 已能从同一保存草稿分出 continuing writer 与 fresh reviewer，并接匹配的后续修订。这是应复用的实现。[R06]

需要注意 self 条件的真实性：不能新开一个缺少作者历史的 Agent，然后把它命名为“self-review”。旧控制历史的创建成本也不能在跨实验结论中消失。

### 3.5 I01：动态模型与 Effort 推荐

四个任务中，固定默认、第一轮推荐和第二轮推荐对应的最终正确率均为 **4/4**。计入推荐后：

| 方案 | 记录中的合计时间 | processed tokens |
|---|---:|---:|
| 固定默认参考 | 109.15 秒 | 208,798 |
| 推荐 pass 1 | 162.90 秒 | 302,194 |
| 推荐 pass 2 | 142.75 秒 | 270,319.5 |

两轮增加了八次新 adviser 调用，共 91,652 tokens、61.5 秒；下游任务效果来自已归档、设置匹配的运行查表，默认值使用控制均值，所以出现非整数 token 数。这不是八次全新、彼此独立的端到端模型选择实验。[R10]

可以说：**在这个固定面板与记录方式下，未观察到正确率收益，完整选择路径成本更高。**不能外推成“所有模型路由都无效”。

本次另外离线运行现有 model-choice replay：在三个 held-out families 上，固定较便宜选择对应的八个归档任务同样为 8/8，时间合计 98.4 对 241.8 秒，tokens 333,333 对 534,150。它是已存记录中的策略分析，不是新运行，也不足以确认未来泛化；却说明**优先检验简单固定策略，往往比先增加一个 LLM 路由器更合适**。[R07]

### 3.6 更早的结果，比“零收录”更值得保留

从父提交恢复的 questions-first Round 1 记录有 **121 对**：

- 信息缺口任务：A 为 0/52，B 为 40/52。
- 信息完整任务：A 为 69/69，B 为 58/69；11 次损失、0 次收益，记录的 exact p=0.0010。
- 成本包括 242 次 worker、约 29.7M processed tokens，另有 360 次 headless、约 5.2M tokens；不含失败尝试。记录中位时间增幅 128%、token 增幅 56%。[R13]

这不是当前 0.2.1 的正式效果估计，而是历史自研“先问问题”处理。它揭示了两个问题：

第一，对已经完整的请求，无必要澄清或重写会将确定要求变成开放选择、缩小或改变任务，产生可测损害。后续共享回归面板应保留这些失败机制。

第二，校准中普通 Agent 在缺信息时 **34/40** 已主动提问，只是单次执行没有得到回答。B 可以取得模拟用户答案。缺口任务上的收益混合了信息获取/交互机会，不能直接证明 B 优于正常对话的 Agent。

当前 skill-acceptance 的小样本也记录：一个充分的 26-word 输入被扩为 65 words（Codex）或 130 words（Claude）；若干 owner 判断尚未完成。0.2.1 针对缺失必需输入的修正有六个定向通过案例，但仍存在不必要权限追问/附加假设等边界。这些是接受检查，不是完整当前产品的净收益证据。[R14]

---

## 4. 已证实的主要工程问题

### 4.1 公开证据的再生成链断裂：最高优先级

当前主要结果入口仍有内容，例如 campaign 和 follow-up；但其他公开摘要和运行索引不完整：

- 当前 Git tree 没有跟踪 docs/status、claims/results 与相应 board 文件。
- .gitignore 排除了这些路径及 article-findings.json、campaign-records.json。
- campaign renderer 直接读取缺失的 campaign-records.json；两个离线测试因此失败。
- article renderer 依赖当前缺失的 article-findings.json。
- 对普通相对 Markdown 目标文件的静态检查发现 **230 次缺失链接引用，涉及 46 个不同目标路径**。这不包含外网、anchor 完整性或 HTML link 检查，不能说“所有链接都坏了”。
- 最近合并删除了一批历史摘要；至少九个旧结果文件仍能从父提交恢复，因此并非全部不可追回。[R15][R16]

另一个失败：task_record 生成器固定引用 84e919b… 与 267bf81…，本次完整公开 clone 无法解析，运行到 git ls-tree 即失败。这只能证明当前公开 checkout 不能自行重放，不证明提交从未存在。[R17]

**最小修复方案（尚未实施）：**把不含私有内容的实验 manifest 与汇总纳入公共版本管理；公开 run IDs、共享 control IDs、任务/处理/模型/宿主 hashes、分母、处理激活、排除、失败与费用范围；由这些记录生成静态表；对历史 fixture 使用可分发的必要材料或当前可解析的稳定对象；加 clean-checkout 再生成检查。无须数据库、在线 dashboard 或另一个管理系统。

### 4.2 部分筛选结论在数学上不可达到

scripts/bench.py 设 WORTH=3，普通的 “Worth a full test” 要求该技巧自己适用的任务净胜至少三项。但若干 recipe 的 own-source 任务只有一项或两项。即使 B 在全部来源任务都改善，最多也只能净胜一或二，因此永远不能出现该正向筛选结果。[R18]

这是**开发分流逻辑**，并非正式显著性检验。正确修复不是把“一胜”包装成科学有效，而是：

- 预先检查每个 recipe 的判定是否可达到；
- 按该 screen 的用途制定可达的继续研究条件；
- 对微型材料称为机制探针，不用它决定正式有效/无效；
- 正式结论仍走独立确认。

这是潜在的错误停止/降优先级机制，但没有证据量化它对历史零收录的实际贡献。

### 4.3 Ceiling 按处理类型作例外，应该按主要收益作判断

当前非 settings 处理在来源正确性双控制全过时被跳过，而 settings 可以继续比较资源成本。后者方向正确，但 prompt/workflow 也可能主张节省时间、tokens、人工轮次或返工。仅凭其类型不是 settings，就在正确性 ceiling 停止，会使相应问题没有机会被回答。[R19]

改为：先指定主要指标；只有该指标在当前材料上确实没有可测空间，才按预定规则停止。不要在看到质量无差异后，事后挑出一个有利次要指标作为原主张证据。

### 4.4 回归哨兵选择没有稳定覆盖已知损害

现有 selected() 对一些 screen 从按字母排序的另外两个 family 各取一个完整任务。后续 interview screen 因此没有包含早期 Claude 明显受损的 wrong-belief family。[R20]

应优先冻结：

- 已经观察到的失败机制；
- trigger 边界；
- 本次改动可能冲突的现有规则。

不需要每次跑全库，也不应为了凑几个 sentinel 任取容易的案例。已知反例的回归信息价值更高；正式泛化仍需要未被反复调参的新任务。

### 4.5 当前 renderer 不能自动验证未来完整 Skill 功能

treatments.py 会 hash Skill 目录，但 headless 渲染主要读取 SKILL.md 正文。未来增加 references、脚本或宿主 metadata 后，hash 到并不等于在实际宿主按原路径可见、被读取或执行。

它还只提取 fenced brief。围栏外的设置/命令建议不会成为 worker 的真实配置；独立的 settings_policy 实验实现不能证明 Brief 自己输出的建议已被采用。[R21]

目前 Skill 很小，因此这不是当前所有实验均无效的结论。它是**未来采用渐进式加载、直接执行与宿主动作前，必须补齐的薄适配与观察能力**。优先原生安装/加载冻结包并记录激活；不要为了它另做完整 Skill runtime。

### 4.6 文档权威和流程可以简化

较早 design / protocol 仍写着 Bench 尚不能运行 settings arms，以及部分 setup/workflow 不建卡、不测试；这些说法已落后于后续扩展范围及实现。Skill 当前只建议、不自行激活设置的产品边界，并不因此成为过期说明。旧 Claim 也有未连接后续结果的描述。建议一份短的当前规范作为入口，其余明确标为带日期的设计历史，避免不断追加而不替换旧结论。[R22]

来源 30 天、采用项 90 天的维护规则有价值，但“无关来源过期阻塞整个后端”若发生，应改成按此次实验的来源、处理、依赖和模型变化检查。保留真实性、授权、隔离和完整计量的硬门槛；减少与当前研究无关的全局清单工作。

---

## 5. Benchmark 科学性：应保留与应修正的内容

### 5.1 固定共享任务库和 baseline 复用：保留，明确用途

共享 bank 非常适合便宜的开发筛选、机制检查与回归。现有 recipe 已按来源 family 取样，并加 sentinels；不能批评成“所有技巧都被强塞进同一套不相关任务”。

共享 baseline 的合理单位是同一 task/工作目录快照、处理前信息、模型与 resolved effort、工具/权限、harness/config、评分器、版本与时间窗口。代码已有不少冻结和兼容校验，应继续使用。需要补充的是公开的 control pool 身份以及复用范围。

两个边界：

- 同一控制被十条来源引用，不产生十份独立证据。
- 冻结 CLI 版本不能完全冻结远端模型服务。跨模型更新/较长时间复用，至少应观察相关控制是否发生漂移。

正式独立确认需要 fresh tasks 和当期控制；也可事先计划同一轮多臂研究共享 fresh controls，但分析与记录必须承认相关性。旧开发 controls 不能充当“第二次独立确认”。

对于同一模板产生的多个数值变体，应分开记录 task 数、独立作者/设计数、family 数与重复运行次数。若目标结论是跨家族泛化，不能把全部变体当同层级独立样本。配对分析和 cluster 思路已有成熟方法可参考；不必因此替换纯 Python 后端。[E01][E02]

### 5.2 Headroom：区分真实上界、估计和经验门槛

设真实 baseline 失败率为 f，目标正确率提升为 Δ。二元成功率的最大可改善空间是 f，所以数学上的不可能条件是：

**f < Δ。**

plan_trials.py 将观测 f < 2Δ 时解释成没有任何样本量能够显示目标收益；这一表述不成立。基线失败 20%，目标提高 15 个百分点，处理将失败降到 5%，完全可能。2Δ 可以是“不押注修复几乎全部错误”的保守资源策略，但不能冒充数学定理。[R23]

还要区分估计误差：少数 baseline 全过不能证明总体 f=0。即使真正独立的八项全部通过，一侧 95% 失败率上界仍约 31.2%；十六项约 17.1%。同任务重复运行未必满足这里的独立采样条件，不能机械套用。

建议输出三种不同原因：

1. 当前定义的目标收益超出已知数学空间；
2. 当前数据/预算不足以分辨有价值效应；
3. 根据预先声明的经验策略，不优先投入。

第一种也不能仅凭有限样本的点估计当作总体定论。

### 5.3 样本规划中的额外假设：有确定性反例

当前 planner 用 A/A disagreement d 构造 A/B disagreement q=d+Δ。

对配对结果 X∈{−1,0,+1}，净提升 E[X]=Δ，方差为 q−Δ²。决定检验效力的是实际 A/B 的胜负分歧，A/A 的随机噪声不能单独识别它。只有在适当的逐项不伤害/单调改善假设下，现有近似才有其保守解释。[R23]

本次按仓库相同 exact sign test 离线枚举：

| 条件或结果 | 数值 |
|---|---:|
| A 在随机任务中确定性失败 | 30% |
| A/A disagreement | 0 |
| B 修复原失败任务 | 30% |
| B 使原成功任务新增失败 | 15% |
| 真实净提升 Δ | 15 个百分点 |
| 真实 A/B disagreement q | 45% |
| 当前 planner 规划 N | 52 |
| planner 报告 power | 81.19% |
| 该反例的实际 power | **28.69%** |
| 按真实 q 达到约 80% 的 N | 166，power 80.21% |

这不是说所有既有实验都少跑了 114 项，而是证明“80% power”的陈述依赖一个可能不符合提示技巧的假设。历史 questions-first 的收益与损害并存，说明这种风险不是没有现实动机的数学玩具。

最轻修正：允许输入 A/B pilot 的 q，或输出合理 q 范围下的 sensitivity 表；缺乏 q 时明确假设。先判断预算能否回答问题，再决定是否实验。不要先跑完一个低信息实验，再把未知解释成无效。

### 5.4 Baseline failure screening 可能改变研究总体

只看 A 来调整任务，比看过 A/B 差值后挑题更好，但不能保证对处理效应完全中性。反复选择 A 会失败且某技巧正好针对的材料，实际上定义了一个条件总体。

这是可接受的条件性研究，前提是：

- 预先写清目标条件；
- 用未参与选题的新独立案例确认；
- 不把条件内结果推广成全部自然请求的平均增益；
- 保留明确请求、简单任务与已知反例的 harm sentinel。

为了制造收益而弱化模型，或无限“难化”题目，不是必要方案。当前新 bench 文档已经提出相近原则，应该将其统一到较早协议中。[R04]

### 5.5 停止规则：保留 futility，修正区间解释

当前 fixed-N 公开检验和只因 futility 提前停止总体方向合理。若提前停止只是放弃宣称正收益，它不会凭空增加获得正向显著性的机会。

问题在于停止后 score.py 将结果视为非 interim，并输出普通固定样本置信区间；私人 two-step 规则也使用这些区间。[R24]

本次枚举全部二项路径，发现：

- 20→40 two-step，在真实条件胜率 0.5611 时，所报普通“95%”区间覆盖率约 **94.237%**。
- N=20、在第十项作 futility look 的一个场景，覆盖率约 **94.567%**。

这是有限但真实的解释问题；不应夸大成“整个检验体系无效”。

轻量修正：停止后的普通区间标为描述性、固定时点方法，不用它正式证明等价/无有意义收益；若需要这种负面结论，就完成冻结 N，或采用相应有效的序贯界限。Confidence sequences 可作为将来真正需要任意时点推断时的工具，不是当前必须新建的框架。[E03]

### 5.6 独立确认：保留独立性，不机械重复相同事实

两次独立确认有价值，但“1/1600”要说明条件。两研究独立、每次正向错误率 0.025、两者均为真实零效应时，两次误报可为 0.025²。它不是“每条结果 99.9375% 正确”的后验概率；对于一处有效、一处无效的可重复性主张，也没有相同平方保证。选择性重试、系统性 grader 偏差和反复调整材料不会被乘法消除。[E04]

新 bench 文档要求独立设计的新案例，比仅换同一生成器随机种子更强。应统一这一标准，保留在小项目中易理解的有限、前瞻确认，不急于引入在线多重检验系统。

既有 planner 的一个正式示例：benefit 112 项、harm 69 项，两臂两轮共 724 次 worker，再加 60 次校准。若 raw technique 与集成机械各跑一遍全套，还会翻倍。这是**未来可能的成本瓶颈**，不能反向当成历史零收录的已证实原因。

改进空间是避免重复估计完全相同的事实：若原始处理与部署规则在某条件内严格相同、总体与预算一致，可以前瞻设计共享同轮 fresh control 的多臂研究。但 trigger 错误、off-trigger harm、组合冲突和真实调用成本仍需要验证。

### 5.7 严谨的负面结论需要最小有用效应

p>0.05 只说明没有排除零效应，不能说明没有实用价值。要有信息地否定一个技巧，需要先定义最小值得采用的收益 δ，以及允许的质量损失边界。

例如，“该范围内不支持 ≥5 个百分点的成功率增益”，需要适当区间上界低于预设阈值；“更省 tokens 且质量基本不变”，需要非劣/等价问题的明确边界和足够精度。这里的 5 个百分点只是解释例子，不是建议所有任务统一采用的阈值。[E05]

小预算、很小效应、宽泛任务总体和强结论不能总是同时满足。BriefBench 应事先说明预算支持的分辨率，把“当前不足以判定”作为诚实结果；不能通过降低标准提高收录率，也不能承诺低成本判明每一种微小效果。


### 5.8 受控 worker 与真实原生产品基线应各司其职

check-scored Codex preset 会禁用 user config、skills、plugins、memory、hooks、multi-agent、plan 等相关能力；Claude 对应 worker 固定工具并禁用 slash commands。它们帮助隔离某一干预，是合理的机制实验环境。[R26]

但这种 baseline 不能单独代表普通用户日常使用的宿主。若目标是判断“现代 Agent 是否已经默认做了该行为”，就应在真实默认能力可用、状态匹配的原生宿主中观察；若目标是判断“只添加这一句话会怎样”，受控 preset 则更合适。

不需要删除受控 worker。需要把实验的估计对象写清楚，并为完整产品增加或落实已有文档中的 native interactive A/B 协议。[R27]

---

## 6. Leaderboard：做公开证据目录，不做任意总分排名

### 6.1 不建议只设一个状态字段

用户提出的候选标签覆盖不同维度。将它们硬塞进单一枚举，会继续混淆执行情况、因果结论和产品采用。

| 维度 | 建议记录 | 解决的问题 |
|---|---|---|
| 研究资格 | in scope / out of scope；理由与来源类型 | 是否属于研究项目 |
| 执行 | planned、baseline-only、assigned、activated、completed、blocked | B 到底有没有跑、实际做了什么 |
| 效果 | 有益、无有意义增益、有害、未定 | 在具体指标与条件上能得出什么 |
| 因果干预 | 措辞、信息、交互、额外计算、工作流、设置、选择策略 | 收益究竟来自什么变化 |
| 证据阶段 | mechanism probe、development、confirmation、replication | 结论强度与不确定性 |
| 产品状态 | 不适合、candidate、集成未验证、adopted、suspended/removed | 是否能自动用于 Brief |
| 适用范围 | 任务/条件、模型、宿主、版本、配置、时间 | 结论适用哪里 |
| 新鲜度 | current for tested version / needs revalidation | 旧结果能否用于当前产品 |

每条证据记录还应有 effect estimate、区间或明确为何没有正式区间、wins/losses/ties、独立样本层级、失败/排除、执行 receipt、质量与忠实度、全路径资源计量。

### 6.2 对候选标签的具体建议

| 展示标签 | 采用条件 | 不能替代的东西 |
|---|---|---|
| Effective | 冻结主指标上有足够正面证据；范围明确 | 不是“模型说更好”，也不自动意味着 Skill adopted |
| Conditionally Effective | 预先定义或独立确认的条件内有效 | 事后发现一个漂亮子组不够；若声称条件间差异，还需支持异质性 |
| No Meaningful Additional Value | 排除了预设的最小值得用增益，或满足对应等价结论 | 两组全过、p>0.05 均不足以自动成立 |
| Redundant | 上一项加可观察机制证据，例如普通组已做同一行为 | 不能从“B没运行”或不可见思维过程推断 |
| Ineffective | 建议作为通俗显示别名，并强制给出操作定义 | 避免被理解为任何任务、任何版本都无效 |
| Harmful | 在明确指标/约束上有可信损害证据，显示证据阶段 | 一项具体边界违规可足以阻止采用，但不自动证明总体危害率 |
| Inconclusive | 数据仍容许实用收益和无益/损害等多种解释 | 不应成为所有“未收录”的总桶 |
| Treatment Not Run | 执行字段：原始 B 未执行 | 效果应显示 unknown，而非 negative |
| Out of Scope | 资格字段 | 不是无效结论 |

实际产品可以合并 Redundant / Ineffective 的一级展示，减少读者误解，再在详情中解释机制。保留用户最关心的区别，比保留八个互斥词更重要。

**特别重要：**用户已经选择使用 Skill，但 Skill 没有被发现/没有执行预期规则，属于产品 B 的实际结果，必须留在产品 A/B 分母中；机制分析可另外标“未实施”。反之，研究者筛完 A 后根本没有分配 B，则确实是 treatment-not-run。二者不能混为一谈。

### 6.3 不设置“质量×成本×忠实度”的总分

正确性、意图忠实度、资源和人力成本应分别显示。先按任务与版本筛选，再比较同条件的收益与成本或 Pareto 前沿。不得允许一个任意权重让少量 token 节省抵销越权、目标漂移或关键错误。

建议首页两种视图：

- **来源视图**：59 条建议及其被拆解的主张，保留发现历史与出处。
- **证据视图**：去重后的 intervention/claim 与研究结果，以共享 run/control ID 连回来源。

当前数据是小规模的，JSON/JSONL + 静态 Markdown/HTML 即可。若没有明确查询瓶颈，无须另建数据库或 dashboard 服务。

R07 应显示“baseline-only；观察到质量 ceiling；原始效果未知”；F14 应显示“信息补充的描述性收益；同信息约束遵守未识别”；F22 显示“挑战检测通过；相对 self-review 未比较”；I01 显示“所测面板无准确率增益、路径成本较高；历史查表辅助比较”。这些本身就是有价值的公开信息。

---

## 7. 宿主原生机制：当前支持与 Brief 的合理边界

以下是本次查阅最新官方文档后的能力图，**不表示当前 Brief 已实现这些能力，也不表示相关能力已被证明有效**。执行时应冻结实际安装版本、账户可用性、配置和 resolved setting。

### 7.1 核验矩阵

| 机制 | 当前宿主支持与区别 | Brief 可以做什么 | 研究价值与优先级 |
|---|---|---|---|
| AGENTS.md / CLAUDE.md | Codex 分层项目指令；Claude 的 CLAUDE/rules，以及有版本和优先级条件的 AGENTS fallback | 利用已有约束；持久安装/改写需明确产品配置 | 同文本 inline vs native；实际加载 receipt；中优先级，已有 adapter |
| Skills | 两者都有按需读取；Codex $brief，Claude /brief | 短 core + 经过采用的 references；可在宿主内继续执行 | 原生调用、触发、负触发、最终任务结果；高优先级 |
| /goal | 两者都有相关目标/持续机制；语义和 surface 不同 | 使用真实受支持入口，或提供操作建议 | 长任务完成、错误完成声明、总 evaluator 成本；有明确任务再测 |
| /loop | Claude 是调度/定时；本次未在 Codex CLI 官方 reference 核实同名原生命令 | 等待外部事件时复用原生调度；不自建 scheduler | 不作为通用“多思考”指令；普通任务低优先级 |
| Plan | 原生模式与“先写一段计划”不同 | 可在授权范围使用现有计划能力 | 最终交付、返工、人工决策、完整成本；不可只评计划漂亮程度 |
| Review | Codex 原生命令；Claude /review 当前为 bundled /code-review alias | 复用本地 review/subagent | 同工件 self vs fresh，检测→修复→回归；适合针对性实验 |
| Model / effort | 宿主配置/命令支持；具体层级、可用值不同 | 默认继承；经验证时用宿主支持的配置/建议 | 固定配置与选择策略分开；计 selector 开销 |
| Subagent / custom agent | 两者有原生委派与定制 agent；并行和独立上下文是不同因素 | 已有工具可用时请求委派 | 同总预算与检查机会；记录全部子 agent 成本，不另建框架 |
| Ultra / ultrathink | 名称含义、推理、委派、订阅和云 review 产品不同 | 不能用一个关键词假装开关全部能力 | 每个可观察动作单独定义；未能完整计量时不支持 |
| Hooks | 两者当前都有相关事件，但 handler、trust、加载生命周期不同 | 永久 hooks 属配置；Claude 本地 skill 有 hooks 扩展 | 确定性检查 vs reminder，误阻断和恢复成本；只在明确有用时引入 |
| Memory | 两者当前有原生机制；Codex local memories 与 ChatGPT web memory 不同 | 利用已授权上下文；不另造记忆系统 | 多阶段、隔离 store、future holdout；低优先级 |
| Compaction / compact prompt | 均有原生压缩及不同指令入口 | 复用真实 compact，避免文本模仿 | 同 checkpoint 分叉、事实/约束保留、后续任务与成本；低优先级 |
| Session reset | new、clear、resume、fork 语义不同；清会话不必然清 memory | 明确保留必要交接信息后调用或建议 | 上下文污染与丢失的权衡，不能把信息丢失漏计 |
| MCP | 原生工具/数据连接 | 使用已连接、已授权能力，无需 Brief MCP 服务 | 工具选择策略可测；单边新增资料属于信息可达性干预 |
| Sandbox / permissions / rules | 宿主已有隔离、授权、规则 | 保持用户权限与明确限制 | 不通过放宽权限证明“技巧更好”；只作必要边界和专门 UX 研究 |
| 自定义 system prompt | Codex 有替换指令文件等；Claude 区分 replacement 与 append | 不建议 Brief 默认替换整个 harness prompt | 是更强的 harness 干预，不能伪装成一个普通提示片段 |

一手依据：[Codex commands][H01]、[subagents][H02]、[hooks][H03]、[memories][H04]、[configuration][H05]、[skills][H06]；[Claude commands][H07]、[skills][H08]、[memory][H09]、[hooks][H10]、[goal][H11]、[local review][H12]、[ultra review][H13]；[Agent Skills specification][H14]。

### 7.2 必须纠正的几个容易混淆的说法

**第一，普通 Skill 不必只能返回文字。**它可以指导现有 Agent 继续执行任务或使用已提供的子 agent/工具。当前 Brief 的“停在 Prompt”来自产品指令，不是 Agent Skills 的天然限制。

**第二，portable skill 与宿主扩展不同。**开放规范没有通用 model、effort、context: fork、hooks 配置；Claude 本地 Skill 支持这些扩展，不意味着 MCP Skill、Codex Skill 或所有宿主都支持。不能靠在 fenced Prompt 中写一个命令就声称真实设置已经改变。[H08][H14]

**第三，Claude /goal 的内部 evaluator 不独立读文件/跑命令，主要读取 conversation。**它可以是有用的持续机制，但不等于客观 Verify。终验应继续用独立的可执行检查，内部 evaluator 也要计费/计量。[H11]

**第四，Claude /review 并非普遍不可用或已移除。**当前文档将其列为本地 bundled /code-review 的 alias。/code-review ultra 是不同的云端多 agent 产品，涉及订阅额度以外的 usage credits，不能纳入本项目默认“无额外费用”的自动路径。[H12][H13]

**第五，调用语法按宿主适配即可。**当前 Claude 文档规定 slash command 在消息开头解析，所以自然方式是“/brief 用户请求”；Codex 可显式引用 $brief。用户已允许宿主语法差异，无须为了字面后缀 /brief 做输入 hook 或额外插件。[H06][H07]

### 7.3 当前原生能力支持已经很谨慎，不应轻易绕开

仓库已真实设置 effort、native review 与 review_model；对不能完整支持/计量的 ultra 有明确拒绝。保留这些保护。删除拒绝逻辑不等于完成支持。

native_guide 当前加载观察主要针对 Claude；现有 CLAUDE staging 不因新 AGENTS fallback 失效，但未来若改成直接 AGENTS 加载，要注意官方文档说明其 InstructionsLoaded 事件行为不同。不能只复制现有 observer 然后把没有 receipt 判成“模型不遵守”。

CLI 订阅登录也不能证明其所有下游云功能免费。将 billing class 和所有调用参与者纳入实验身份，比简单“有 subscription session”更准确。

### 7.4 研究资格规则只需小幅调整

AGENTS 已将公开记录的设置、命令和 prompt-initiated workflows 纳入研究，不必再次大幅扩张 scope。[R01]

建议把资格写成：**有可追溯来源、可执行干预及可回答的结果问题。**来源分为 practitioner advice、official capability/recommendation、research method、project-origin hypothesis。官方功能存在只支持可研究性，不能支持有效性。

Brief 的内部选择/组合策略本来就是原创产品假设；应允许研究并明确标为原创，不需要为了符合“公开文章建议”规则去寻找名人背书。外部建议榜单与内部产品验证仍保持区分。

### 7.5 其他 harness：Pi 值得参考，不值得现在新增支持

Pi 的维护者文档展示了渐进式 Skill 加载、明确调用、扩展层的输入/tool hooks，以及 compaction/上下文投影与完整 session history 的区别。[H15][H16][H17]

可借鉴的是三层观察：能力是否可用、材料是否真正进入上下文、行为是否实施。它本身也不能保证自动 Skill 路由正确。当前没有证据表明 BriefBench 需要第三套订阅/CLI adapter；更不应为复制 Pi extensions 而引入一个自己的扩展框架。本次不对其采用规模或用户订阅兼容性作未经验证的断言。

---

## 8. Brief 的产品设计：先验证一种更贴近目标的形态

### 8.1 不必先改名，应先定义用户能观察到的承诺

“Prompt Improver”“Intent Optimizer”“AI Technique Optimizer”各有暗示。Intent Optimizer 容易让人以为产品有权修改用户意图；Technique Optimizer 又容易让用户关心内部技巧。

更准确的候选承诺是：

**保留目标、约束和授权，选择已验证且适合当前任务的实现方式，并尽可能减少用户负担。**

这仍需实验。现有改写模式可以保留给明确要求优化 Prompt 的用户；对“实际任务 + 调用标记”，候选产品应在必要澄清后继续由同一宿主完成任务。当前发布默认承诺是停止，所以默认行为变更应作为新版本和整体产品干预，不能把旧实验直接当新形态的验证。

### 8.2 允许优化手段，不允许暗改目标

可在已有授权中研究的变化包括：

- 是否先做一个小范围检查；
- 是否使用已存在的原生 Review；
- 是否对确实可分解的部分委派；
- 如何取得执行所必需、双方都有权取得的信息；
- 是否无需改写、无需额外动作。

不能从“更 ambitious”自动推导出新增 deliverable、扩大项目范围、改变数字目标、部署/外发、长期监控或付费。若用户明确指定实现方法，Brief 也不能为了优化成功率擅自删除该方法要求。

原始技巧若靠扩张目标获得收益，可留在 Bench 的研究范围，但可能不适合这个产品。将其改成忠实版本是一个新的 treatment，需要自己的证据。

### 8.3 No-op 应是核心候选动作，但当前执行是否稳定仍需测

当前 Skill 已经写了充分请求尽量不改，这一原则不需要再作为“新功能”添加。真正缺的是可靠执行与端到端收益证据。

应测：

- 清晰请求是否保持原意且不增加澄清；
- 简单任务是否增加不必要的准备开销；
- false premise 是否被保留为事实，或被改写成另一个问题；
- 明确“不追问”“使用方法 X”“只检查不修改”等是否被保留；
- 虽然输出看起来更完整，最终任务是否更好。

不能以“Prompt 更长/结构更漂亮”当产品质量。即使最终 no-op，读取 Skill 和选择策略本身也有成本，必须纳入实际比较。

### 8.4 分清边界规范与性能技巧

“保留用户明确限制”“不捏造事实”“不擅自增加授权”是产品合同与正确性要求，应通过边界检查验证；无需以提升平均任务成功率来决定是否保留。

额外澄清、挑战假设、计划、review、提高 effort、改写格式等，则是可能产生性能收益也可能产生损害的干预，必须有增量证据。将这两类全部塞进“每句话都必须有相同 A/B 收益证明”，会使产品无法定义自身；把所有优化建议都叫“安全规范”又会绕过证据要求。

### 8.5 轻量实现形态

保留一个很短的 core：

- 读取任务和不可改变的要求；
- 判断是否缺少必要信息；
- 有已验证条件才加载对应小规则；
- 没有匹配证据就沿用宿主能力；
- 依用户请求输出 Prompt 或继续任务。

仅 adopted 的条件化规则进入 references；研究历史、被否定技巧、证据表留在 Bench。Agent Skills 的渐进式加载可以减少无关上下文，但不能自动解决发现率、错误触发、规则冲突或加载后的实际执行。[H08][H14]

暂不增加 runtime registry 服务、后台 learner、常驻 router、自动 memory 或自建 scheduler。

### 8.6 模型、effort、命令的选择

默认继承用户选择与宿主默认。先测试固定低成本配置和简单可解释条件，再考虑每次调用一个 LLM adviser。I01 已提供“选择本身可能吃掉收益”的具体提醒。

若宿主不提供当前场景可安全调用的设置接口，建议用户采取动作比模拟激活更诚实；但若此类建议频繁增加操作负担，就未实现产品承诺，不能只用“推荐正确”作为成功。

需要区分：判断正确、建议发出、设置激活、实际任务净收益。这四层均应可观察。

### 8.7 多技巧组合：增量验证，不做全组合爆炸

单条有效不保证组合有效。每次 candidate 比较“当前 Skill”与“当前 Skill + 一条规则”，同时覆盖条件内收益、条件外损害和已知冲突。

只有两条规则共享触发条件或改变同一执行步骤时，再增加有针对性的交互/ablation；没有必要对 k 条规则跑 2^k 组合。模型升级后若规则不再带来收益，删去是允许的，但要区分“为了产品简化撤回”和“科学上证明冗余”。

---

## 9. 从研究到收录：用现有对象形成短闭环

不建议再增加若干委员会、审批表或阶段文件。将现有 Claim/plan 的入口压成一页即可：

**来源与干预 → 目标总体/触发条件 → A/B 实际变化 → 可观察执行行为 → 主要收益 → 忠实度与授权边界 → 全路径成本 → 最小有用效应 → 停止规则 → 本研究允许作出的结论。**

| 阶段 | 主要问题 | 通过标准 | 不通过时的正确输出 |
|---|---|---|---|
| 资格 | 这是可追溯、可执行、可回答的干预吗 | 来源与主张清楚，类型明确 | out of scope / 暂不可实验，说明缺什么 |
| 零模型材料检查 | A/B 和检查器能识别目标行为吗 | 处理差异、fixture、oracle、权限、费用类别可核对 | blocked；先修材料，不花 worker 预算 |
| 机制开发 screen | 干预真正实施了吗，是否值得确认 | 计入所有分配任务；记录激活、失败、收益/损害/成本 | 描述性负面、观察到 ceiling、预算不足或 unknown |
| 原始效果确认 | 在限定总体中有实用增量吗 | 冻结设计、fresh comparison、相应区间/检验、独立复验 | 有界负面或 inconclusive；不得伪装为采用失败 |
| Skill 适配 | 自动选择能忠实实现同一干预吗 | 条件可识别，不要求暗增信息/授权 | Bench 发布结论，Skill 不收录 |
| 集成 | 选择与组合后的整个产品是否更好 | incumbent 对 candidate，条件内外、真实开销、原生激活 | 回退/修改 candidate，不抹掉原始研究结果 |
| 正式采用 | 当前证据是否支持当前版本部署 | evidence link、条件、版本、回滚项明确 | 保持未采用 |
| 维护 | 新版本还适用吗 | 先用相关 sentinel 探测漂移，必要时新确认 | 标需重验、暂停或删去规则 |

### 9.1 当前主要卡点的判断

**事实层面：**很多条目停在 baseline-only、component、缺 setup 或历史 summary；正式 instructions 为零；已有设计不等于已跑完确认。

**较强推断：**主要瓶颈先于“大规模统计确认”：问题未充分拆解、执行/基线不匹配、public export 缺口、微型筛选无法触发后续、产品自动化形式与研究 treatment 不一致。

**尚不能确定：**原始建议真正有效的比例、现代模型默认行为解释了多少、预算不足占历史失败多少、当前 Brief 是否整体有价值。公开材料不能给这些问题一个可靠百分比。

### 9.2 低成本重验与淘汰

按变化而不是日历全量重跑：

- 模型/宿主/skill/handler 改变后，定位受影响主张；
- 小板先覆盖旧获益机制、已知损害和 trigger 边界；
- 发现变化再决定是否值得正式再确认；
- 原历史证据保留在原版本上，新版本状态独立；
- 小回归“未发现问题”不等于已证明新版本等效。

没有证据支持对全部 59 条每次升级重跑。也不能把旧模型有效的标签无限继承。

---

## 10. 整个 Brief 产品的验证设计

### 10.1 先确定要比较哪个产品

若要验证当前“改写后复制”的产品，B 必须包括改写、可能的澄清、复制/交接和重新开始任务的成本。若要验证候选“同会话继续执行”，则应明确是新产品版本。不能混合这两个模式后统一称“Brief 效果”。

主问题是用户用 Brief 后最终任务是否更好，或在质量/忠实度不降低的条件下更省时间、干预与返工。

### 10.2 主 A/B 及可选对照

| 组别 | 处理 | 控制要求 | 用途 |
|---|---|---|---|
| A | 正常自然输入，原生宿主 | 允许正常澄清、验证和已提供工具 | 真实默认产品基线 |
| B | 相同输入，原生调用冻结 Brief | 同初始事实、模型/effort、权限、交互与总预算上限 | 主要产品净收益 |
| C（可选） | 熟练用户手动选技巧 | 同事实来源、同模型/预算，限制准备与试错次数 | 用户劳动减少/可用性参照 |
| D（诊断子集） | 将 B 在交付前取得、按预先冻结规则记录的同一组事实与问答，原样或按统一模板附加到原始输入 | 相同信息内容与可用工具；转交规则在看交付结果前固定 | 比较该信息集下改写与组织的增量，区别于信息取得收益 |

先做 A/B；C 不应自动吞掉每次三分之一预算。专家并非理想真值，也可能过度优化。其准备、选择、检查与反复尝试的人工时间必须记录。D 可以复用现有 clarified 思路，不必每个任务都加第四臂。不根据交付结果挑选、补写或删除对照组事实。若要将 D/B 差异归于纯改写，还须匹配下游 worker 可见的对话历史、工具、设置与资源机会；仅仅“事实看起来够用”并不足以做到这一点。

### 10.3 公平性：相同机会与相同已知信息不是同一个问题

A/B 从同样初始信息出发，获得相同可问问题的机会，冻结模拟用户事实和回答规则。B 问到了 A 没问的合法信息，可以是**产品策略收益**；但不能把最终两组信息不同的效果称为“相同信息下纯改写收益”。

A 的追问不能被 runner 丢弃而 B 被回答；B 也不能从隐藏目标、测试或专家私有知识获得额外事实。

对 review/multi-agent，至少区分：

1. 整个部署包在正常成本下的净价值；
2. 在相同总资源上限下，独立性/分工相对于普通复查的价值。

相同上限不意味着强迫便宜组浪费剩余额度。资源更多的产品仍可能值得用，只要明确收益来自整个包，不冒充无成本的文字技巧。

### 10.4 任务与量尺

第一轮用 8–12 个独立设计、来源不同的自然任务作开发检查，覆盖：

- 充分且简单的请求；
- 缺少执行所必需输入的请求；
- 真正存在歧义、需要用户决策的请求；
- 带错误前提的请求；
- 明确方法/禁止追问/只读限制；
- 宽泛目标但授权狭窄；
- 已知历史 harm 机制。

这些不是必须等权的代表性总体；开发 panel 目的是确认机制与量尺。正式估计应预定义目标任务分布和分层权重，避免把刻意放大的困难子集平均值称为全体用户收益。

最终评分关注：

- 隐藏检查/人工盲评的最终交付质量；
- 是否保留用户目标、硬约束与授权；
- 实际完成时间，包括交接、等待、重试；
- 用户主动操作时间、澄清次数、人工纠正和返工；
- uncached/cached input、output、各角色使用量及未知部分；
- B 的 actual invocation、条件判断与行为实施。

模型 judge 可作辅助，不替代有目标对象的检查；质量难以客观化时，应预定义盲评 rubric、重复评审与分歧处理，而不是用“哪段 Prompt 更专业”充当任务成功。

### 10.5 建议预算与验收

下列只是未来方案，**本次未执行或授权运行**。

| 研究 | 最小开发规模 | 预算估算依据 | 开发阶段验收 |
|---|---|---|---|
| 公开证据恢复、状态/门槛/planner 修正设计、重评分 | 0 次模型 | 已有数据、源码与离线计算 | clean checkout 可重放、分母/状态一致、无虚构结果 |
| 当前/候选 Brief 原生 A/B | 8–12 项，16–24 个完整 worker sessions；独立改写模式另加 8–12 个 briefing 流程，每个流程可能包含多次 CLI 调用或 turns | 沿用仓库占位：每次 worker 150k、每个任务的完整 briefing 流程 60k tokens，合计约 2.88M–4.32M processed tokens；这不是原生模式的实测预测 | 激活可核查；信息机会公平；失败全记；量尺有效；成本完整 |
| F22 同工件 self/fresh detection probe | 6 工件×2 reviewers=12 review calls，先不做大修复轮 | 历史相关 reviewer 均值约 4.7k/call，约 56k 仅为窄参考；完整作者上下文可能高很多 | 两组历史/工件定义真实；三正三负只是机制检查，不能作正式优劣结论 |
| F22 再加匹配修复 | 最多另加 12 reviser sessions；缺作者历史还需生成 | 按 worker 占位约另加 1.8M tokens；不含新增作者草稿 | 测真正修复和回归，而不是只发现 |
| 同信息 inline vs native rule | 4–8 项，两臂 8–16 worker sessions | 占位约 1.2M–2.4M tokens；可用已有 native_guide | 实际加载、同信息、最终遵守，不以文件存在当激活 |
| C 专家参照 | 仅选 8–12 项子集或后续样本 | 另加 worker 与明确限时的人类准备成本 | 不看隐藏 oracle、不无限试错、记录全部人工劳动 |

以上占位来自 bench.py 的 GUESS 与 BRIEFING 常量，不能换算成可靠 subscription 周额度百分比或现金价格。[R29] 12 月 2 日记录的 98 次 calls/turns 总计约 1.534M processed tokens、659.8 秒 summed worker time，也显示任务/角色间成本差异很大；sum worker time 不是用户等待的 wall-clock。[R25]

首先用少量经明确授权的实际 native metering 校准上限，再确定剩余试验。未知子 agent/evaluator 用量应显示 unknown 或阻止效果/成本结论，不能计零。

8–12 项只能通过“可实验、可计量”的开发验收，**不能据此宣布 Brief Effective**。正式 N 根据预设最小有用效应、实际 A/B discordance、任务层级及联合门槛重新规划；预算不足时诚实停止。

---

## 11. 外部研究与工具：值得借用的方法

| 研究/项目 | 对本项目的实质启发 | 不应直接外推或引入 |
|---|---|---|
| GEPA | 用执行轨迹与错误解释生成少量候选，保留开发/验证/测试分离，考虑互补候选 | 任务分布内的优化提升不证明通用 Brief 有效；不必接完整优化栈 |
| MIPRO / DSPy | instruction 与 demonstration 是可分离干预；搜索成本和部署成本分别记录 | 避免把调参后的开发成绩当独立验证 |
| APO / OPRO | 有具体反馈的候选搜索比泛泛“多想想”更可研究 | bandit/自动搜索增加选择机会，不替代 fresh confirmation |
| promptfoo | 记录 metadata.skillCalls、确定性 skill-used 断言、明确配置 discovery | “调用过”不等于执行正确；无需迁移现有 CLI runner |
| Inspect | 相关任务、重复 epochs、cluster 分析可在离线需要时复用 | 不因框架知名而增加运行时依赖 |
| SkillsBench 1.1 | no-skill 配对、公开轨迹、调用率与成功率分离、无 baseline 的行不计算 lift | 领域知识/脚本 Skill 与通用输入优化不同，不能借其平均提升给 Brief 背书 |
| Ask or Assume | underspecification 与澄清策略是可研究的因果对象；普通 agent 需有提问机会 | 多 agent scaffold 的整体结果不能归因于一个 Prompt 技巧 |
| RealSWE | 同一底层任务，分别改变信息组成和语言形式，契合自然输入研究 | 较新的研究资产，不应声称成熟采用或直接作为 Brief 效果真值 |
| Wharton CoT 技术报告 | 提示收益依模型类型和任务变化，时间开销必须计入 | 其旧模型/GPQA 结果不证明今天所有技巧无效 |
| AI Agents That Matter | 同时测成本、holdout 与泛化，避免额外计算伪装为方法提升 | 不需要用任意价格权重生成统一总分 |
| Lakens / Howard / Held / Anthropic statistical eval | 实际等价、有效停止区间、确认独立性、配对和层级分析 | 当前不必引入复杂 adaptive testing、IRT、在线多重检验平台 |

来源：[E01]–[E16]。仓库已研究过其中不少方向；本次建议是把方法落实到现有具体断点，并非声称这些都是仓库未发现的新东西。

进一步说明：

- GEPA 与 MIPRO 证明的是针对特定评价函数与任务分布的优化能力，最可借用的是反馈和隔离设计，而不是论文的平均增益数字。[E06][E07]
- promptfoo 官方 provider 默认的 settings/skills discovery 与本地交互宿主不同，需明确启用；这说明“已安装 Skill”不构成处理生效的证据。它支持某些本地订阅认证路径，也不表示所有 native 功能都免费。[E08]
- SkillsBench 1.1 区分 paired 与 with-skills-only，方法比榜单中的大数字更值得借鉴；其领域 Skill 干预包含知识与资源，不能直接外推 Brief。[E09]
- Wharton 的研究支持按模型世代重验某项技巧；不能把“reasoning models 的显式 CoT 收益有限”提升为对独立验证、澄清、原生工具的总否定。[E10]
- Anthropic 的 agent eval 工程经验强调最终环境结果与完整轨迹，这与当前 repo 的客观检查方向一致；应保留，而不是让 Prompt 文本评分成为主指标。[E11]

---

## 12. 优先级路线：先解决决策价值，再扩大研究范围

以下是推进顺序，不是本次已实施的改动，也不是按日历承诺工期。

### P0：零模型费用，恢复公开可核查性与判定正确性

1. 补齐经过脱敏的 public manifests，修复 campaign/article 再生成与历史 fixture。
2. 将当前链接指向稳定结果；能从历史恢复的保留历史身份，缺失的明确标缺失，不能补写“仿佛有日志”的结果。
3. 修正 source-n 与 WORTH 的可达性；明确 headroom 的经验门槛；为 planner 加 A/B disagreement 假设/敏感性；停止区间标签正确。
4. 以已知 harm 机制选择小型 regression sentinels。
5. 统一当前规范、实现与历史描述；完成已有 skill-acceptance 中尚待判断的记录。
6. 将运行/效果/采用分开呈现，先把现有 R07/F14/F22/I01 准确发布。

**验收：**新 checkout 能生成声明公开的板和材料；链接可达；每个结论有匹配分母和执行状态；没有依赖私有文件才能理解的核心结论。无需开始新 LLM sweep。

### P1：把整体 Brief 的真实比较做成可评审实验

1. 选择当前 copy-handoff 或候选 native-continue，清楚冻结版本。
2. 用已有交互协议和薄 native skill delivery/receipt 支持，准备 8–12 项独立开发材料。
3. 明确 normal-agent baseline 的提问、工具、事实和预算机会。
4. 在小额计量后再提交完整预算；开发验收通过后才规划正式证据。

**验收：**能公平回答“正常用户是否因此更好/更省事”；而不只是比较两段 Prompt 文本或剥除了默认能力的 worker。

### P2：只挑一项可辨识的机制研究

优先候选是 F22 的同工件 self/fresh，或同信息 inline/native rule。这两者有明确混淆要解除，且大部分执行基础已经存在。选择其中之一即可，不必同时铺开所有原生命令。

R07 在没有真实、相关 headroom 前可保持 baseline-only。I01 先比较固定廉价策略，避免为改进路由器立即再付路由成本。Memory/compaction/loop 留在有真实任务流时。

**验收：**结论比当前“组件有效/效果未知”推进一层，且相应新增预算有明确的信息目的。

### P3：只让少量获益规则进入产品验证

原始干预有足够证据、适合自动化后，才条件化进入 incumbent 增量比较。使用有限、针对性的冲突检查与独立确认，公开采用版本；升级后按受影响机制重验。

**验收：**不以规则数量衡量进展；每条 adopted 规则都能回答何时用、为什么用、真实净收益、已知损害与如何撤回。

---

## 13. 哪些可直接复用，哪些确实需要工程

| 事项 | 当前基础 | 需要做的工作 |
|---|---|---|
| 配对执行、冻结、隐藏检查、成本记录 | 已实现 | 保留，修正文档和少量语义 |
| clarified 等信息对照 | 已有 | 为具体问题选用，不另造新对照系统 |
| 模型/effort 固定比较 | 已实现 | 复用并冻结真实 resolved setting |
| 路由/adviser 与历史 replay | 已实现 | 优先分析已有记录；不新增常驻路由服务 |
| self/fresh review 分支 | 已实现 | 材料、真实作者历史、相同预算和修复结果设计 |
| inline/native guide | 已实现，host coverage 有边界 | 使用现有 adapter，扩新加载机制时补 receipt |
| 公共证据再生成 | 部分实现，数据缺口实际存在 | **需要小幅工程与数据整理**：公共 manifest、稳定 fixture、clean-checkout gate |
| screen/headroom/planner/停止区间 | 有确定性问题 | **需要局部修正**，不需要新评测框架 |
| Progressive Skill delivery 与原生完整 A/B | 当前 headless 路径不足 | **需要薄宿主适配/人工原生协议**，先限定一个宿主和一种模式 |
| 真实人工干预/返工成本 | 现有记录不足以完整回答 | 先用小型人工记录表和固定交互协议，必要时再自动化 |
| 生命周期/确认/条件与回归 | 已有设计，执行不完整 | 落实到少量候选，减少重复文件与全局管理负担 |
| 新 harness/memory/multi-agent/DB/dashboard | 未证明有必要 | 暂不引入 |

### 应保留、简化、修改、暂缓

**保留：**Skill/Bench 边界、轻运行时、订阅 CLI、隔离与冻结、客观检查、成本和失败完整记录、信息匹配、独立确认、条件与集成验证、负面结论和撤回。

**简化：**重复来源/共享实验展示、当前规范与历史叙事、无关来源全局新鲜度阻塞、每次全量命令 inventory、对完全相同效应的机械重复确认。

**修改：**公开证据链、状态维度、筛选可达性、按指标的 headroom、样本规划假设、停止区间解释、已知 harm sentinels、原生产品比较、未来 Skill 资源加载与设置激活。

**暂缓：**大规模继续扩来源、自动 Prompt 搜索框架、动态 LLM 路由、第三宿主、长程记忆/压缩全面研究、额外收费云 review、全组合测试和复杂在线自适应统计。

---

## 14. 最终判断与未决问题

本项目最值得保留的是它愿意区分“流行建议”与“经过验证的增量”，且已经为这件事建立了很多必要基础。下一阶段需要提高的是**每笔实验预算能消除多少具体不确定性，以及读者能否看到完整、不过度解释的证据**。

本次已经能确定：部分公开复现路径坏了；部分筛选不可能给出正向继续结果；某些统计说明过强；当前发布 Skill 不直接完成原任务；所列五项记录中有多项不能支持技巧独立有效性。

本次仍不能确定：现代宿主中当前 Brief 的平均净收益；不同任务中最值得自动选择的五项技巧究竟是什么；每一种技巧的长期冗余速度；在预算约束下能证明多小的效果。回答这些需要前瞻、信息机会公平、激活可观察、费用完整的实验。

因此，下一阶段的成功不应定义成“收录更多”，而应是：

**把当前研究变成可复查的明确结论；在真实宿主中判明 Brief 的价值；只有少量经得起这两层验证的规则才进入产品。**

---

## 附录 A：仓库证据索引

除 R13 明确引用历史父提交，以下链接固定到本次审查 SHA，避免后续 main 漂移。行号对应本次快照；公开汇总不是私有完整原始轨迹的替代。

| 编号 | 源码/文档与定位 | 支持的关键事实 |
|---|---|---|
| [R01] | AGENTS.md，尤其研究范围 28–33 行；README/BACKLOG 同快照 | 双产品、范围与边界；原生命令并未被完全排除 |
| [R02] | claims/lifecycle.json，instructions 位于约 545 行 | 来源状态、正式采用为空 |
| [R03] | skills/brief/SKILL.md，16、47–51 行 | 不执行、复制 Prompt 后停止，忠实与 no-op 要求 |
| [R04] | docs/bench.md，127–151、185–189、262–286 行 | 共享控制、成本、独立材料、headroom 和确认 |
| [R05] | src/briefbench/native_guide.py，24–30、48–83 行 | 已有同文本 inline/native 及 receipt |
| [R06] | src/briefbench/review_workflow.py | 同草稿 self/fresh 分支与后续修订 |
| [R07] | scripts/model_selection_replay.py；另见 settings_policy.py | 已有设置策略与离线 replay |
| [R08] | bench/campaign.md | 59 条来源与异质状态；共享实验 |
| [R09] | claims/unreasonable-goals.md，154–162 行 | R07 baseline ceiling，B 未执行 |
| [R10] | bench/2026-12-02-follow-up.md | F14/F22/I01 与后续记录 |
| [R11] | claims/plans/recurring-project-rule.md，3–5 行 | F14 普通组没有获知保护约定 |
| [R12] | scripts/code_handoff_review.py，135–164 行附近 | fresh reviewer 挑战、checker 与工作流 |
| [R13] | 99b42a0…/claims/results/questions-first.md | 历史 121 对、完整任务损害、澄清交互混淆 |
| [R14] | docs/skill-acceptance.md | 当前接受样本、待判断事项、定向修正 |
| [R15] | .gitignore，20–29 行 | 公共摘要/数据的忽略规则 |
| [R16] | scripts/bench.py，1353–1355、1405–1408 行 | 再生成直接依赖缺失的两个 JSON |
| [R17] | scripts/materials/task_record.py，17–18、98 行 | 无法在当前完整公开 clone 解析的历史对象 |
| [R18] | scripts/bench.py，37–40、938–941 行 | WORTH=3、占位成本、筛选门槛 |
| [R19] | scripts/bench.py，738–780 行 | ceiling 对 settings 的类别例外 |
| [R20] | scripts/bench.py，218–239 行 | scope 与字母顺序 sentinels |
| [R21] | src/briefbench/treatments.py，296–337 行 | 正文载入、fenced brief 提取 |
| [R22] | docs/design.md，205–207 行；protocol 436–444 行 | 旧说明与新实现/范围的冲突 |
| [R23] | scripts/plan_trials.py，58–67、121–124 行 | A/A→A/B q 假设、2Δ gate 文案 |
| [R24] | src/briefbench/score.py，228–238、307–309 行 | 停止后的普通区间输出 |
| [R25] | bench/results/2026-12-02.json | 具体汇总数值、调用与用量 |
| [R26] | src/briefbench/presets.py，389–401、844–848 行 | 受控 baseline 的能力限制 |
| [R27] | docs/experiment-protocol.md，69–102、127–160、307–359、434–464 行 | 等信息/原生交互、estimand、停止与确认 |
| [R28] | docs/maintenance.md | 已有维护、复核和移除流程 |
| [R29] | scripts/bench.py，37–40 行 | worker 与每任务 briefing 完整流程的占位成本 |

## 附录 B：外部一手资料

### 研究与方法

- [E01] Anthropic, *A statistical approach to model evaluations*（2024）：配对差、相关任务和 power。
- [E02] Inspect, *Scoring Metrics*：cluster、区间、epochs reducers 的实现文档。
- [E03] Howard et al., *Time-uniform, nonparametric, nonasymptotic confidence sequences*（Annals of Statistics, 2021）：序贯覆盖保证。
- [E04] Held, *Beyond the two-trials rule*（Statistics in Medicine, 2024）：all-null 与 partial-null 的区别。
- [E05] Lakens, *Equivalence Tests: A Practical Primer*（2017）：有意义效应边界与等价。
- [E06] Agrawal et al., *GEPA*（ICLR 2026 正式版）：轨迹反思与候选优化。
- [E07] Opsahl-Ong et al., *Optimizing Instructions and Demonstrations for Multi-Stage Language Model Programs*（EMNLP 2024）：MIPRO。
- [E08] promptfoo, *Claude Agent SDK provider*：Skill discovery、skillCalls、skill-used 与认证边界。
- [E09] SkillsBench 1.1 发布与方法：paired baseline、调用与结果分离。
- [E10] Wharton GenAI Labs, *The Decreasing Value of Chain of Thought in Prompting*（2025）：模型依赖与时间成本。
- [E11] Anthropic, *Demystifying evals for AI agents*：轨迹、grader、最终环境结果。
- [E12] Pryzant et al., *Automatic Prompt Optimization with Gradient Descent and Beam Search*（EMNLP 2023）：APO。
- [E13] Yang et al., *Large Language Models as Optimizers*（ICLR 2024）：OPRO。
- [E14] Kapoor et al., *AI Agents That Matter*（2024）：成本、holdout 和可复现性。
- [E15] *Ask or Assume*（EMNLP Findings 2026）：欠指定请求与澄清。
- [E16] RealSWE 作者仓库（2026）：同底层任务的信息组成与语言形式变化。

### 宿主与规范

- Codex：[commands][H01]、[subagents][H02]、[hooks][H03]、[memories][H04]、[config reference][H05]、[build skills][H06]。
- Claude Code：[commands][H07]、[skills][H08]、[memory / AGENTS][H09]、[hooks][H10]、[goal][H11]、[local review][H12]、[ultra review][H13]。
- 通用规范：[Agent Skills specification][H14]。
- Pi：[skills][H15]、[extensions][H16]、[compaction][H17]。

## 附录 C：本次确定性验证的可复算定义

### 配对 power 反例

令 N 个任务中 A/B 分歧数 D 服从 Binomial(N,q)，分歧中 B 获胜数 W 条件服从 Binomial(D,(q+Δ)/(2q))。对所有 D 与 W 精确求和，成功事件为 W>D/2 且仓库 sign_test(W,D−W)≤0.05。

输入 Δ=.15，分别使用 q=.15 与 q=.45：

- N=52，q=.15：0.8118943390933747。
- N=52，q=.45：0.2868808177489844。
- N=166，q=.45：0.8020848214918955。

没有 Monte Carlo 误差；不含模型调用。反例用于检验 planner 假设，不是对真实模型效果的估计。

### 停止后区间覆盖

无平局时先枚举第一阶段 K，再按是否继续枚举第二阶段 J，使用仓库 interval(K,n) 的 Clopper–Pearson 区间，按真实二项路径概率对“区间包含 p”求和：

- two-step：n1=20，n2=40，10<K<16 时继续；p=.5611，coverage=.9423746335387433。
- futility：n1=10，n2=20，K>5 时继续；p=.813，coverage=.9456697712039202。

它证明普通固定时点区间在停止规则下没有统一原标称覆盖保证；不证明当前 futility-only 正收益检验的 Type-I error 控制失效。

### 离线失败归因

- test_campaign_covers_the_current_queue_without_calls 与 test_campaign_keeps_source_adoption_scoped_and_shows_local_progress：同一缺失 JSON 根因。
- test_historical_trial_reaches_the_caller：历史 Git fixture 对象不可解析。
- test_ignored_user_config_does_not_create_disabled_servers_without_transports：临时 HOME 与继承 CODEX_HOME 的测试隔离差异。
- 其余三项 native-review/settings-policy/worker-settings 的 fake CLI “keys” 断言：只捕获平台远程 base-URL 变量名，不是已支持 API key 的残留；data_home 为 false。
- 后四项仅移除两个继承变量后单独复核，四项通过。未打印秘密值，未修改源文件，未运行 live 测试。

[R01]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/AGENTS.md
[R02]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/claims/lifecycle.json
[R03]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/skills/brief/SKILL.md
[R04]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/docs/bench.md
[R05]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/src/briefbench/native_guide.py
[R06]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/src/briefbench/review_workflow.py
[R07]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/scripts/model_selection_replay.py
[R08]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/bench/campaign.md
[R09]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/claims/unreasonable-goals.md
[R10]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/bench/2026-12-02-follow-up.md
[R11]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/claims/plans/recurring-project-rule.md
[R12]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/scripts/code_handoff_review.py
[R13]: https://github.com/Freedom-Jack/briefbench/blob/99b42a055851bf5f601c872e7626b76968b8dc18/claims/results/questions-first.md
[R14]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/docs/skill-acceptance.md
[R15]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/.gitignore
[R16]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/scripts/bench.py#L1353-L1408
[R17]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/scripts/materials/task_record.py
[R18]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/scripts/bench.py#L938-L941
[R19]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/scripts/bench.py#L738-L780
[R20]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/scripts/bench.py#L218-L239
[R21]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/src/briefbench/treatments.py#L296-L337
[R22]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/docs/design.md#L205-L207
[R23]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/scripts/plan_trials.py
[R24]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/src/briefbench/score.py
[R25]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/bench/results/2026-12-02.json
[R26]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/src/briefbench/presets.py
[R27]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/docs/experiment-protocol.md
[R28]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/docs/maintenance.md

[E01]: https://www.anthropic.com/research/statistical-approach-to-model-evals
[E02]: https://inspect.aisi.org.uk/metrics.html
[E03]: https://projecteuclid.org/journals/annals-of-statistics/volume-49/issue-2/Time-uniform-nonparametric-nonasymptotic-confidence-sequences/10.1214/20-AOS1991.pdf
[E04]: https://onlinelibrary.wiley.com/doi/full/10.1002/sim.10055
[E05]: https://pmc.ncbi.nlm.nih.gov/articles/PMC5502906/
[E06]: https://proceedings.iclr.cc/paper_files/paper/2026/hash/0e9e708b6f48e14fd0ac29e167413f76-Abstract-Conference.html
[E07]: https://aclanthology.org/2024.emnlp-main.525/
[E08]: https://www.promptfoo.dev/docs/providers/claude-agent-sdk/
[E09]: https://www.skillsbench.ai/blogs/skillsbench-1-1
[E10]: https://gail.wharton.upenn.edu/research-and-insights/tech-report-chain-of-thought/
[E11]: https://www.anthropic.com/research/demystifying-evals-for-ai-agents
[E12]: https://arxiv.org/abs/2305.03495
[E13]: https://arxiv.org/abs/2309.03409
[E14]: https://arxiv.org/abs/2407.01502
[E15]: https://aclanthology.org/2026.findings-emnlp.15/
[E16]: https://github.com/gyuhyeong-k/RealSWE

[H01]: https://learn.chatgpt.com/docs/developer-commands?surface=cli
[H02]: https://learn.chatgpt.com/docs/agent-configuration/subagents
[H03]: https://learn.chatgpt.com/docs/hooks
[H04]: https://learn.chatgpt.com/docs/customization/memories
[H05]: https://learn.chatgpt.com/docs/config-file/config-reference
[H06]: https://learn.chatgpt.com/docs/build-skills
[H07]: https://code.claude.com/docs/en/commands
[H08]: https://code.claude.com/docs/en/skills
[H09]: https://code.claude.com/docs/en/memory
[H10]: https://code.claude.com/docs/en/hooks
[H11]: https://code.claude.com/docs/en/goal
[H12]: https://code.claude.com/docs/en/code-review-local
[H13]: https://code.claude.com/docs/en/ultrareview
[H14]: https://agentskills.io/specification
[H15]: https://docs.pi.dev/latest/skills
[H16]: https://docs.pi.dev/latest/extensions
[H17]: https://docs.pi.dev/latest/compaction

[R29]: https://github.com/Freedom-Jack/briefbench/blob/05e2a84d1cf2eed3ff4a75910455481280f35c89/scripts/bench.py#L37-L40
