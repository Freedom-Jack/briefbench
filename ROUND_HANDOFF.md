# BriefBench · 2026 年 12 月开发交接

**从 [main](https://github.com/Freedom-Jack/briefbench/tree/main) 开始下一轮。** 本轮整合点为 [2618672](https://github.com/Freedom-Jack/briefbench/commit/2618672ec48b0627a80ec78f31127449e04c9c44)。日用 Brief 保留 0.2.1。先读[接手说明](PROJECT_HANDOFF.md)和[当前队列](BACKLOG.md#resume-here)。

这个分支是按日期保留的历史快照。它同时保留主线整合点、原有 61 次开发提交和 2 次独立研究提交。产品文件与本轮主线相同，仅多这份交接记录。无需再把本分支并回主线。工单与已验收的回执单独保存在 `work-orders`。个人材料、用量账本和逐题判读留在原机。

## 开发经过

| 阶段 | 做了什么 | 对后续的影响 |
| --- | --- | --- |
| [12 月初的证据整理](https://github.com/Freedom-Jack/briefbench/compare/dff4fa0877d082fa00fa7f9f6ebbbeef4e04c7a0...87fd63cf172b73dd5b805dde199b744ba811d9ec) | 整合公开来源、独立评分、可复现实例和交互任务。公开页按文章呈现技巧。 | 先辨认实际干预、任务、评分和适用条件。共用比较与共用开销分开核算。 |
| [提前停止研究](docs/research/anytime-valid-stopping/report.md) | 对照既有规则计算不同效应下的提前停止代价，保留[复算代码](docs/research/anytime-valid-stopping/calculations.py)。 | 仅作研究建议，已冻结的门槛和试验保持原样。 |
| [文章导入与日用候选](https://github.com/Freedom-Jack/briefbench/compare/87fd63cf172b73dd5b805dde199b744ba811d9ec...0a2d70f3eda490fdb77513f06305ae5c1e4f4013) | 建立来源到主张、普通组、私有候选和对照的关联，固定版本、资格及审批。 | 先找可复用的任务与原始凭证。涉及新增信息的比较要单独解释信息来源。 |
| [用量与评分核验](https://github.com/Freedom-Jack/briefbench/compare/0a2d70f3eda490fdb77513f06305ae5c1e4f4013...7996be2bf9fed078f7e73ada6a86b51e495c6516) | 校验回合顺序、测试输出、最后修改、授权边界和缺失用量。 | 拆开实际交付、验证证据、打扰和研究成本。未知用量保持未知。 |
| [日用版与选题](https://github.com/Freedom-Jack/briefbench/compare/7996be2bf9fed078f7e73ada6a86b51e495c6516...8ec8139584b242ecc9971fcc06f4205dd11fd7b8) | 固定候选 0.2.2，分开处理节省额度、明确禁令、工程建议和额外汇报。实现离线缺口聚合、留出隔离和固定预算选题。 | 两端检查加载，效果只在一个执行端验收。所需材料缺失时新版过早拟稿，未通过换版门槛。 |
| [计量与界面收尾](https://github.com/Freedom-Jack/briefbench/compare/8ec8139584b242ecc9971fcc06f4205dd11fd7b8...99bcc4df40a355987a4b0667269e9e0b8f7ca5bd) | 修复权限通知中断回执接收的问题。加入双语检索提示、待核实分组、按筛选重算公开统计和完整编号查询。 | 默认查看提示设计。完整快照含 60 条来源、58 个不同的比较。设置收益与提示收益分开。 |
| 主线整合 | 将产品与研究纳入 `main`，将接手入口统一到主线，原始开发历史留在本分支。 | 两份技能包保持实测内容，未创建发布标签。未启用 Pages 的仓库跳过自动部署。 |

## 关键决定

- [日用验收](docs/skill-acceptance.md#daily-candidate-022-17-december-2026)保留 0.2.1（`b2771211`）。受测 0.2.2（`da68f96f`）与早期候选分开。收到后续更正时，两版都有把旧说法留在可复制正文中的风险。
- [提示技巧](docs/paired-screen.md#browse-the-public-evidence)按文章组织。提示型 Skill 可以是来源或改写器。文章中的效果、加入现用 Brief 的增量和日用采纳分别判断。28 项本机复核与公开快照覆盖面不同。
- [R07](claims/unreasonable-goals.md#status)保留原始目标、挑战目标与连续性能指标。固定程序的回放不能增加样本数。[B01](claims/ask-questions-first.md)区分真实决策缺口、已经说明的要求和错误前提。
- [选题与整合](docs/technique-selection.md)先锁定条件、评分、场景和留出，再查缓存与预算。四题用于诊断，默认十题保持不变。相似文本只提供复核线索。新增材料自动核验目前限于可确定答案的记录查询。

## 下一轮顺序

1. **先修 Brief。** 将用户最后一次更正写入交接正文，随后判断是否逐字返回。区分收件人可直接找到的材料、需要用户补充的材料和已获准缺省的输入。保留用户对成本和操作的不同限制，建议不附加汇报义务。
2. **验证改稿。** 另行编号，保留原包。用已知案例复查退步，另选未见过的输入测收益。仅在核准后进行一次单端对照，按事前门槛决定能否日用。
3. **分别判断 [N15](claims/ambitious-scope.md) 与 [N16](claims/report-check-output.md)。** `reports-1` 首次普通组缺终态用量，保留停止记录。新版 `reports-2` 先做零调用预览。新计划需要独立授权，普通组只有出现相应可改善错误时才继续该项处理。不得补跑旧账本。
4. **按新来源补覆盖。** 先查共同缺口，优先复用交付与评分，再决定是否扩充共享任务族。新材料通过参考答案、反例、防取巧和隐藏评分核验后才能按版本纳入。条件不足就记录缺口。

## 如何复核

核心提交 `add2c12` 在锁定的解释器上通过 1,497 项离线检查，跳过 2 项 Windows 专属检查，未启用 10 项真实模型测试。`99bcc4d` 通过 10 项页面检查。整合时另核对了页面、声明、分发与架构共 84 项检查。各轮有重叠，不能相加。独立研究的公开计算在空数据目录下运行，依赖私人日志的部分按预期跳过。

在含历史的检出中可按顺序查看所有开发与研究提交。

```sh
git log --reverse --oneline dff4fa0..99bcc4d
git log --reverse --oneline dff4fa0..143948d
git diff --stat 99bcc4d 2618672
```

新一轮跟随 [main 的队列](https://github.com/Freedom-Jack/briefbench/blob/main/BACKLOG.md#resume-here)。本记录不会执行实验或改变订阅设置。
