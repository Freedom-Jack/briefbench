# 12 题默认题库集成与三重评测离线回归

工单 `20270102-034746-361` · 执行状态 `complete` · **建议暂不通过集成验收**

默认入口、只读程序题、旧库兼容和 Brief 1.1.0 已测路径通过。现有套件零失败，但补测发现写作盲评会把已有结论的答卷计为未知，破坏第一层合格与失败统计。主控决定是否验收。

## 最强反证

用 `tests/test_shared_study.py` 的 `host` 替身走默认写作组，三位读者均通过校准。`invite` 两份答卷各获两票合格，只有一位读者同时认可两份。`handoff` 两份均获三票合格。报告在 4 份中计 2 合格、0 失败、2 未知。按逐份两票规则应为 4 合格，只有一对具备足够的质量比较票。原始分歧仍可见，结论为 `unresolved`，没有误放行。

最小复现可用两份非空 `invite` 答卷，将三位读者的票传入 `paired` 再调用 `layers`。每票依次表示普通组、建议组，1 为合格，0 为不合格，横线表示未通过校准。两份同判时选平，其余选合格方。

| 三张票 | 应计合格 / 失败 / 未知 | 实计合格 / 失败 / 未知 |
| --- | --- | --- |
| `11 11 00` | 2 / 0 / 0 | 2 / 0 / 0 |
| `11 10 01` | 2 / 0 / 0 | 0 / 0 / 2 |
| `01 00 --` | 0 / 1 / 1 | 0 / 0 / 2 |

依据为 `docs/shared-bank.md` 第 63–65 行的分层要求和 `docs/acceptance.md` 第 55 行的两票规则。`src/briefbench/acceptance.py` 第 275–288 行已算出各侧资格，但在一侧存疑或共同认可不足两票时提前返回，未带回已确定的资格。新增的 `scripts/shared_study.py` 第 325–332、358–369 行遂保留空值并计入未知。前一文件与父提交完全相同，问题在新报告中可复现，无法据此归因于切换题库。建议保留每侧已确定的结论，质量证据不足时继续暂停，补上表中反例。

## 运行记录

- 干净隔离检出 `b35f10cb4bbd9765f632e53372309de384c3b791`，树 `35e2b37d0376987ffc6c33e83196db0a7142875b`，父提交 `bed76d2676fa09fa7f6ced69ef7686a6f0caf2de`。前后工作树干净。只测本次集成。
- macOS 26.7.3 arm64，标准 CPython 3.15.3，uv 0.14.0，pytest 9.2.0，pluggy 1.7.0。独立临时主目录和数据目录，锁定依赖。模型及评审均为项目替身。真实模型调用、模型 token、额外付费额度均为 0。未做真实账户预检、改动安装或改写源码。
- `uv sync --offline --locked --python 3.15` 用时 0.71 秒，退出 0。`uv run --offline --locked pytest -m "not live" -ra -v --junitxml="$XML"` 仅跑一次，用时 1237.22 秒，含启动共 1237.97 秒，退出 0。XML 只在本地核数。
- 收集 2258，按标记取消选择 10 项 live，选中 2248。通过 2242，失败 0，错误 0，跳过 6。4 项缺经验证的 RC1、D、RC2、RC3 迁移包，2 项需要原生 Windows 文件共享模式。未验证这些迁移及 Windows 句柄清理。正式 1.0 升级使用同一历史中 `e8d036f` 的四个文件，核对指纹后通过。
- 额外用隔离环境的 `briefbench bench` 和 `bench shared` 下的 `catalog`、`study`、`author` 核对可执行入口，合计 2.35 秒，9 次退出 0，无选题和旧编号各按预期退出 2。两段 `python -B -` 离线诊断分别用时 0.262、0.088 秒，均退出 0，记录上述偏差，不计入 pytest 分母。

## 逐项证据

1. **默认入口通过。** 裸入口、目录、无版本预览和显式 `--edition core` 均指向 `compact-deliveries/10`，六组各两个独立主题。按组预览写作题为 2 普通、2 建议、3 盲评，单选 `invite=target` 为 1、1、3。未派发。相邻题不能改角色，造题双方只查 12 个公开目标。见 `test_compact_selectors_preserve_scope_and_block_unavailable_conditions`、`test_author_compares_only_public_targets_in_the_selected_core_edition`。
2. **三层评测部分未通过。** 除上述盲评问题，普通组保留相同请求、材料、权限和方法，建议组只追加一条指令。引用题暂停时 4 份中 3 份未知，恢复后 3 合格、1 失败，只有 1 对比较质量，边界损害阻止推进。调换展示顺序、分歧、反向结果、错误答卷、缺用量及拒绝重跑均通过。见 `test_approved_turns_preserve_denominators_and_resume_once`、`test_missing_or_failed_turn_never_replayed`、`test_core_screen_can_distinguish_gain_harm_dispute_and_failure`。合成记录按交付物摘要绑定，实际使用标签、模拟、代理、未观察各 1，1 条伤害阻止推进。重复或错误摘要被拒绝。仅验证计数，无真实使用证据。
3. **程序题通过。** 下列三项均实际进入 macOS 只读沙箱。批处理 12 个工作负载与 6 个资格探针分计，改写输入被拒，重加权工作量满足原值加 9 倍单项子集。图册 16 个工作负载与 6 个资格探针分计，丢失选项时首例即停，无分数。另用中断替身验证已发现错误后超时仍判失败，未证错先中断记未知。
   - `test_read_only_batch_replay_checks_work_and_unchanged_inputs` 通过，1.636 秒
   - `test_batch_interval_merges_preserve_reports_and_expose_the_workload_mix` 通过，0.451 秒
   - `test_read_only_booklet_replay_refuses_a_lost_choice` 通过，1.489 秒
4. **已测兼容路径通过。** `--edition standard` 保留 `shared-deliveries/2` 的 23 项，编号与新库无交集。默认入口拒绝 `increase=target`。报告、重判保留原版，跨版对照和变更后的批准被拒。见 `test_only_explicit_standard_uses_previous_bank_and_its_controls`、`test_current_pin_or_original_receipts_required_for_work`。来源指纹 LF、CRLF 两例均通过。文章交换 36 项、用户入口 36 项、日用交接 18 项、发行检查 8 项全过。实验锁、个人选择、撤销、准备回执及旧写入拒绝通过。`skills/brief` 与父提交同树，未测真实宿主。
