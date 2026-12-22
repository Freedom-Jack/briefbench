# 20261222-200604-1819 · BriefBench C · 改造前离线回归与兼容性基线

固定提交 `2f235383e1afb319c64f2d3ad171f943fb771fed`（独立 checkout）。执行方 Computer B，全程离线。只同步了工单和指定源码，没有运行真实模型、裁判、账户查询或任何 `--yes`、`--approve`、`--account`、live 或发布命令。没有修改产品、测试、Skill、CI 或研究材料。本结果只针对这个原始提交，**不代表任何新版本已验证，也不说明真实效果**。

## 结论

- **指定的 CPython 3.15 不可用，这是可重现的环境阻断。** 本机只有 CPython 3.14.8、3.11.17（uv 管理）和系统自带的 3.9.6。工单禁止下载，所以 3.15 的同步与测试都没跑。
- **替代基线（CPython 3.14.8，非本单指定的解释器）没有发现代码失败。** 离线套件共选 1,777 项：通过 1,775 项，跳过 2 项（Windows 专用），失败 0，错误 0；另有 10 项 live 测试按设计未选。
  - 第一轮整套运行：1,607 通过，168 失败，2 跳过，用时 714 s。
  - 168 项失败全部是运行位置造成的。`presets.PRIVATE_PLACES` 把“按用户编号命名的代理临时目录”和“私有交接目录”列为私人位置，而第一轮把 basetemp 放在前者、uv 环境放在后者。假执行者的会话提到自己的目录，就被隐私防护拦下（“named a private location”）。
  - 把 basetemp、pytest 缓存和环境移到新建的中性临时目录后，只重跑这 168 项：168/168 通过，用时 522 s。已通过的组没有重跑。
  - 两轮的通过项互不重叠，合计 1,775。表中分开列出，不重复计数。
- **兼容性检查点都已覆盖**，只有 pages 质量校准受环境阻断，见下表。
- **代码行数正好卡在上限**：src 与 scripts 共 20,625 行 Python，`CODE_LINE_BUDGET` 也是 20,625，余量为 0。任何净增行都会让 `test_code_lines_stay_within_budget` 失败。

## 环境

macOS arm64；CPython 3.14.8（uv 管理）；uv 0.14.0；git 2.54.0；Node v24.22.0（公开页的 JS 测试因此运行，没有跳过）；Google Chrome 159.0.8154.113。锁定依赖从本地缓存离线安装：briefbench 0.2.0、pytest 9.2.0、iniconfig、packaging、pluggy、pygments。

## 实际命令（路径用占位符，三个 API key 变量先清除）

```sh
uv sync --locked --python 3.15 --offline --no-python-downloads
# → error: No interpreter found for Python 3.15 in managed installations or search path（exit 2）

UV_PROJECT_ENVIRONMENT=<ENV> uv sync --locked --python 3.14 --offline --no-python-downloads
UV_PROJECT_ENVIRONMENT=<ENV> PYTHONDONTWRITEBYTECODE=1 uv run --no-sync --offline --python 3.14 \
  python -m pytest -m "not live" -ra --basetemp <OUTSIDE> -o cache_dir=<CACHE>
# 第二轮：同一命令，<ENV>/<OUTSIDE>/<CACHE> 改到新的中性临时目录，只传第一轮失败的 168 个节点 ID
```

- `<ENV>` 和 `<CACHE>` 都放在检出目录外，以免在 checkout 里留下 `.venv` 或 `.pytest_cache`。
- `<OUTSIDE>` 每轮都是新建的空目录。

**无调用补充检查**（只针对现有测试没断言的缺口；HOME 与 BRIEFBENCH_HOME 都指向临时目录）：

```sh
briefbench bench development-study {code-handoff,feature-spec,interactive-effort,retail-detail,settings-advice} --plan
briefbench bench quality check reports --json
briefbench bench quality check pages --json
python -c "briefbench.intake.extract(<合成文本：1、256、257 段和空白>)"
```

## 兼容性检查点（baseline.csv）

| 检查点 | 证据 | 结果 |
| --- | --- | --- |
| 无新字段的 article 预览、历史关联、重复项与费用 | 20 个节点（test_intake、test_article_exchange、test_user_entry） | 通过 |
| 自动导入 | 9 个节点 + 256 段上限补充检查 | 通过：256 段接受，257 段和空白拒绝 |
| 旧回执重放与隔离 | 22 个节点（test_development_replay、test_operational_replay 等） | 通过；其中第一轮被位置误拦的节点在复核时通过 |
| quality 校验 | test_quality 54 个节点；`quality check reports` | 通过：17/17 个校准例正确，pin `d515c0d587d6eef4` 吻合 |
| quality pages 校准 | `quality check pages` | **环境阻断**，原因见下 |
| development-study 五个 `--plan` | 补充检查，现有测试未覆盖 | 5/5 退出 0，协议文件都在；只有 code-handoff 保留运行器 |
| 公开索引来源链与行数上限 | test_public_site 13 个节点 | 通过；行数余量 0 |
| 入口与参数 | test_entrypoints、test_cli 等 20 个节点 | 通过 |

pages 校准的阻断原因：本机 Chrome 在无界面会话中能渲染页面并写出截图，但退出时 teardown watchdog 超时，退出码为 2。检查按设计遇到非零退出就判失败（grader failed）。这不是代码结论。

**易受变更影响的指纹与回放约束**（只列预期保留的行为，不做取舍）：
- `quality.protocol` 在本机重算为 reports `d515c0d587d6eef4`、pages `dcdca4759e0ab4b9`，与源机器记录的 pin 相同。改动 intake-rules 的 quality 段或任一哈希资产都会让校准和锁失效。哈希资产包括 panels、outcomes、quality、quality_flow、quality_check、runner、paired_feature。
- 参数表 `src/briefbench/arguments.json`（sha256 前 16 位 `a8e5cc8397f83ccb`）定义了五个 development_studies 的名称、运行器、协议和估算，以及各 CLI 参数。
- 运行器归档 `e3cf887`：四个已关闭研究在本 checkout 只留计划预览，`--yes` 会被拒绝。
- 证据元数据 `bench/public-evidence.json`（`7b765040b2494010`）和 `bench/intake-rules.json`（`1e36cfe380e8ba35`）进入 audit 协议哈希、公开的模型选择回放和公开页标签。
- 以下改动需要新池或新实验，不能复用旧结果：
  - `scripts/screen.py`：会写入新配对池的 checker_sha256。
  - `scripts/bench.py`：对生成器和密钥做哈希。
  - `treatments.py` 与 `judge_prompt.md`：`init` 会冻结它们，`ab` 拒绝已改动的版本。
  - `experiment.RENDER`：当前为 `skill-interview/2`。

## 未覆盖与可重现阻断

- CPython 3.15：整套测试未在 3.15 上运行。
- quality pages 校准：受本机 Chrome 退出码阻断。
- 10 个 live 测试按设计未选；2 个 Windows 专用测试跳过。
- 没有在中性位置重跑整套。“1,775 通过”是第一轮通过项加定向复核通过项的合计，不是一次干净的整套运行。
- 第一轮测试子进程在 checkout 里写出了被忽略的 `src/briefbench/__pycache__/`；交付前已删除。

## 工作树状态

交付前 checkout 仍在 `2f235383e1afb319c64f2d3ad171f943fb771fed`，`git status --short --ignored` 为空，跟踪文件没有改动。

## 下一步（供 Computer A 决定）

1. 机器上有 CPython 3.15 后，按原命令重跑整套。安装解释器需要另行批准下载。
2. 以后派发软件验证时，在工单里写明 `<OUTSIDE>`、缓存和 uv 环境不能放在 `PRIVATE_PLACES` 列出的任何位置下，否则会重现这 168 项误报。
3. 后续改造的验证可以复用本表的节点和补充检查作为对照。比较时请注意，行数余量为 0。
