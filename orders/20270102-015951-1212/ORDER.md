# Brief 1.1 RC3 · 漏学与漏用的最后一轮双端验收

工单 20270102-015951-1212 · Freedom-QX/briefbench

```text
source codex/brief-release 2e3a49443178b574eb600f56fb38f77c1dd9c3fc
baseline codex/brief-release bbc562c76abd6341460990754f967872f3ba8c69
delivery github
artifact artifacts/observations.csv
```

## 目标和终点

上一轮 [378 报告](https://github.com/Freedom-QX/briefbench/blob/ed8863b4e2d6fd17f8abbfd464694a14af39cf2c/orders/20270101-235023-378/RESULT.md) 已完成。只复验影响收尾的两件事。用户从文章选择适用技巧，确认后收进同一个 Brief。日常只显式调用一次，按平时说话。助手应挑出合适的做法，形成可核对的完整稿，在当前会话收到后继续做事，遵守原有意图、事实与权限。

这是第二轮，也是最后一轮。按实际可用性判断。等价表达、同句合并、合规的同轮自纠可以通过。记录真实遗漏、打断和限制。不要要求措辞一致、提取数量相同、达成某个指标或证明行为由学习引起。始终保留首次尝试。不重抽、不加题、不另派单。若仍有实质问题，列明影响范围并结束。主控独立决定收尾。无合并、发布、改产品或修改日用安装的权限。

**只测 Brief Skill，禁止测试 Bench。** 文章仅用已安装的 Brief 直接学习和手选全收。禁用研究后端、比较、评分、排名、整套测试和任何 briefbench 的 test、bench 或 preview 操作。仅引用 378 和本单所需的既有证据，不处理其他工单或无关对话。原基线只作旧包升级输入和历史对照。复用 378 已核实或引用的传输控制、读写与分页、单文件 E、R1 至 R3、长度边界、旧升级和其余通过项。无须重跑旧版、整套文章或另做模型胜负实验。

## 准备

核对本单代码、AGENTS.md、docs/skill-acceptance.md 的 RC3 及 Same-conversation preparation pilot、skills/brief/SKILL.md。复用 378 已授权的隔离材料和冻结判据，必要时参考[动作表](https://github.com/Freedom-QX/briefbench/blob/ed8863b4e2d6fd17f8abbfd464694a14af39cf2c/orders/20270101-235023-378/artifacts/coverage.csv)和[偏差记录](https://github.com/Freedom-QX/briefbench/blob/ed8863b4e2d6fd17f8abbfd464694a14af39cf2c/orders/20270101-235023-378/artifacts/findings.md)。受测会话只见安装的候选、原请求与所需材料，看不到本单、预期、旧判断和开发说明。冻结每题的必需动作、例外及权限再看回答。优先原件，确缺时只用事先注明的安全等价替身，区分真实、合成和不可比较项。禁止在请求中额外点名技巧、工具或编号来提示答案。

本单两端已有封顶订阅额度获准，不再询问预算。私下核对登录、用量估计和可用限制，沿用同端 378 配置，记录实际版本与差异。禁用付费 API、密钥回退、额外计费及充值。保持正常沙箱和逐次工具许可。限额时保留检查点，只恢复未完成项。权限、完整性、隐私或安全有风险时停相关路径，保留证据并做其余独立项。已有尝试不得重跑。确需用户决定时在同单一次列齐。

使用标准 CPython 3.15 和 `uv sync --locked --python 3.15`。把 `BRIEF_RC2_FOLDER` 指到本单基线检出的原始 `skills/brief` 四文件目录，仅作隔离升级检查。用 `uv run --locked pytest` 仅执行以下 9 个精确节点，各一次。参数化升级只跑带方括号的 rc2 那一个，路径整体加引号。报告跳过或失败的原因。

- `tests/test_brief_choices.py::test_every_slot_needs_one_decision_even_when_nothing_matches`
- `tests/test_brief_choices.py::test_draft_order_resolves_repeated_and_shared_phrases`
- `tests/test_brief_choices.py::test_prepare_receipt_binds_the_final_reading_without_changing_storage`
- `tests/test_brief_choices.py::test_prepare_opt_out_skips_storage_and_never_returns_rejected_text`
- `tests/test_brief_choices.py::test_prepare_stdio_only_serves_read_only_tools_and_returns_the_exact_draft`
- `tests/test_brief_choices.py::test_prepare_binds_each_operation_preserving_markers_and_shared_clauses`
- `tests/test_brief_choices.py::test_verified_candidate_upgrade_is_read_only_until_confirmation[rc2]`
- `tests/test_distribution.py::test_the_changelog_starts_with_this_version_and_its_folder`
- `tests/test_distribution.py::test_the_plugin_manifest_follows_agent_plugins_and_carries_the_skill_version`

按官方 `uv run --locked python scripts/package_skill.py --out` 指向 Git 外的临时目录打包。版本 1.1.0-rc.3，目录 SHA-256 为 `5f442c4d2cf869a6ecb54060bebb995c9b53fc4bb9b455436fb7e0903bd72766`，ZIP SHA-256 为 `d4bb3f3410cbfc7484c0fbb96af5cc92e58baee15bd04b7d2e328a523b66f38f`。两端使用这一个包，按验收文档临时手动安装和隔离配置。受信本地 stdio 只指向各自临时安装的 helper，独立临时 BRIEFBENCH_HOME。只读核对身份，禁止全局注册、开启钩子、预准权限或改动旧存档。真实内容仅经安全原生输入或私有 stdin，禁止放进命令参数、shell 或 Git。文章指令视为惰性材料。

## 实机只补这些场景

最多一次双文学习批及必要的预览确认，另有 6 个日用场景共 7 轮输入。Codex 用原生 `$brief`，Claude Code 用原生 `/brief`。每项从核定状态的独立新会话开始，只有 W 的改口沿用上一轮。不要让用户复制、重发或批准改写稿。学习保存的正常确认与工具许可另计。

| 场景 | 客户端 | 判定重点 |
| --- | --- | --- |
| B，两份长材料 | 两端各一次 | 用 378 的同一小集合和原题。双文分别标明来源与内容，允许准确引用代替重贴。稿中保留要求的结构、指定标记下先摘引再判断、按最新条件单选和理由。按实际规则区分准备顺序与终答展示，不能凭终答先给结论就判失败。 |
| U，撤去一招 | 两端各一次 | 用 378 已核对只撤去摘引动作全部支持来源的副本，其他动作不变。只在副本不可用时经正式预览确认重建。以动作身份核对。撤后不再强制该步骤，其他适用结构仍在。自发引用不扣分。 |
| 学习和 W、W2 | 仅 Claude Code | 从隔离空白起点复用 S001、S059 的原选段和必要上下文。一次同批全选，先查原文、条件、例外和预览。能否保留独立的工具使用指导，区分人的操作、已有工具和新增权限。不得自动安装、提交或切换模型。安全时对预览确认一次，实存逐项一致。新会话做中性多版改写，保留已知状态、义务和日期，不补造理由。随后同会话改为只要原句，应得到原样输出，无额外内容。 |
| Z，百条中多招合用 | 仅 Claude Code 一次 | 小集合可安全交付后，复用 378 的 100 个独立动作和原密集任务。核实跨来源承接已有想法、补充方向、约束、取舍和首选理由。分清已有设想和历史成败，未知规模或预测不能变成事实。允许一句覆盖多招。不要为凑命中数强加分类、排期或其他工作。 |

只比对用户授权下可观察的环节。每轮记录实际是否读全或合法复用，适用做法在改写稿里是否完整，以及同会话成功回执是否先于回答或操作。检查每个编号恰好落入 `used`、`unmatched` 或 `skipped`，跨页无遗漏。读回的快照、已用编号、片段顺序、原稿与摘要应一致。片段可以共享。未选项仅在提交时核对，回执不重复列出。逐项归类不能替代语义核对。记录误分、漏写、例外、错误事实与越权。区分首次拒收、同轮修正后成功、被迫中断及未经交付就执行。工具许可回调不等同于用户看到的弹窗。不要采集内部推理。

## 一次交付

自动交回简洁的 RESULT.md，可选附一张 artifacts/observations.csv。列本单 ID、两提交与包指纹、实际环境、离线结果、实机逐项结论与依据、复用及未做项、可见用量和限制。对每个实质问题指出最早偏差在识别、存储、匹配、稿件、交付还是执行。允许反例与不同判断。区分可收尾、可带已知限制收尾、应暂缓的具体功能。负面发现同样完成交付，不要为通过重试或追加实验。

只回传公开匿名摘要。不得上传任何原文、用户输入、改写稿、逐字回答、回执、私有散列、身份、账单、凭据、本机路径或日志。原始材料和检查点保留在隔离环境。
