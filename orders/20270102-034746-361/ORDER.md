# BriefBench · 12 题默认题库集成与三重评测全量离线回归

工单 20270102-034746-361

```text
source codex/bench-default-core b35f10cb4bbd9765f632e53372309de384c3b791
delivery github
```

## 目标与范围

只验证这次集成。判断六组 12 道题作为新同题对照的默认题库后，三重评测、旧版兼容和 Brief 1.1.0 是否有回归。交付一份能直接作出集成验收决定的报告。主控负责最终验收。其他工单、其他分支和日用安装不在范围内。

在干净、隔离的工作树核对提交及树 `35e2b37d0376987ffc6c33e83196db0a7142875b`。父提交 `bed76d2676fa09fa7f6ced69ef7686a6f0caf2de` 是 Brief 1.1.0。已验收的题库与评分来自 `a70a7f7`。新提交整合了这些内容，更新默认入口并保留旧题库。之前的检查只覆盖早期工作树，曾发现 Windows 测试写入换行导致来源指纹不一致，已修测试并覆盖 LF 和 CRLF。旧版回归数据不能代替本提交的结果。

先看本提交的 `AGENTS.md`、`docs/build-plan.md` 的 Engineering rules 和 `docs/shared-bank.md`。主要入口在 `scripts/bench.py`、`scripts/shared_study.py`。测试在 `tests/test_shared_study.py`、`tests/test_compact_bank.py`、`tests/test_shared_bank.py`、`tests/test_user_entry.py`。

## 验证约束

本单只授权本地离线测试与必要的失败诊断。所有模型和评审均用项目测试替身。真实模型调用、模型 token 和额外付费额度全部为零。禁止 live 测试、真实 CLI 或账户预检、派发真实 Bench、读取私人账本和改变用户安装。除了 Git 取回代码与回传本单，回归不得依赖外部服务。使用已有的标准 CPython 3.15 和锁定依赖。保留隔离、沙箱、测试收集规则和既有断言。不修改产品、测试、工作流或任何分支上的源码，不合并、不发布、不代为采纳技巧。

在接单环境运行一次完整离线回归。建议使用 `uv sync --offline --locked --python 3.15` 和 `uv run --offline --locked pytest -m "not live" -ra`，或等价的已同步锁定环境。使用独立临时目录。完整运行已覆盖的专项无需重跑。若有失败，保留首轮结果，定位环境、版本或产品原因，只复现必要失败项。若需对照，使用本单父提交和隔离的临时工作树，仅运行相关的最小检查。允许修复可恢复的本地测试环境问题，不更改全局设置。若无法完整验证，明确标出缺口和影响，不把未测或跳过记作通过。

## 验收重点

1. 实际零调用入口 `briefbench bench`、`bench shared catalog`、无版本参数的 `study` 和 `author` 一致使用 `compact-deliveries/10`。共六组各两个不同主题，与显式 `--edition core` 相符。浏览不执行，无选择不全跑。按组或具体题目选择，盲评成本单列。相邻题保持原角色，造题查重只用十二道公开主题。
2. 同题 A/B 保持普通组能力与给定事实一致。三层各自核实全分母的合格、失败与未知，双合格后的质量与盲评分歧，以及绑定交付物的使用、代理、未观察与伤害。中断恢复、错误答卷、反向结果、拒绝重复执行和跨版控制复用的限制保持有效。
3. 在受支持的只读环境实际覆盖批处理与图册的隔离执行、资格与性能分开计量、出错及中断顺序。特别核对 `test_read_only_batch_replay_checks_work_and_unchanged_inputs`、`test_batch_interval_merges_preserve_reports_and_expose_the_workload_mix` 和 `test_read_only_booklet_replay_refuses_a_lost_choice`。这三项在原生 Windows 受平台限制。环境不支持时不得绕过隔离，单列缺失证据。
4. 显式 `--edition standard` 保留旧 23 项。旧编号不得悄悄切换题库。报告和重判按原计划版本，变更不能转移批准或污染历史。保留文章流程、已锁定的实验、个人选择、撤销与 1.1.0 日用路径。禁止通过放宽门槛、弱化对照或新增跳过来通过测试。

## 一次性交回

仅允许回传同一工单的 `RESULT.md`。用简洁中文给出通过、未通过或证据不足及最强反证。列出提交与树、系统、解释器与测试版本、实际命令、耗时、退出码、收集与通过、失败、错误、跳过、取消选择的分母及理由。逐项给出对应测试名或简短可复核证据，注明程序题沙箱是否真正执行和真实模型调用数。若有异常给最小复现、影响和定位依据。不得提交日志、原始答卷、账户信息、个人路径、凭据、临时目录或额外附件。完成所有可做的验证与诊断后一次提交。
