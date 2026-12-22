# BriefBench C · 改造前离线回归与兼容性基线

订单 20261222-200604-1819 · Computer B / Claude Code · 软件验证

```text
source main 2f235383e1afb319c64f2d3ad171f943fb771fed
delivery github
artifact artifacts/baseline.csv
```

## 目的和边界

为后续评估改造提供可复用的软件回归基线。只验证指定的原始主线。新代码还在 Codex 本地，后续提交的验证另行派发。A、B 已负责旧例和题库分析，本单不做重复盘点。不要修改产品、测试、日用 Skill、CI、安装配置或研究材料。不执行真实模型、账户查询、付费、外部研究、发布或其他历史工单。除工单和指定源码的 Git 同步及获准的脱敏回传外全程离线。

## 步骤

1. 核对独立 checkout 的完整提交、干净状态、已有标准 CPython 3.15、uv 和本机可用的离线工具。固定提交的历史 Python 配置仅作背景。显式使用 `uv sync --locked --python 3.15 --offline --no-python-downloads`。不得下载依赖或安装旧解释器。仅用本机已有、和锁相符的环境。缺少依赖时保留原因，继续能做的静态核对。
2. 默认离线套件跑一遍。使用 `uv run --no-sync --offline --python 3.15 python -m pytest -m "not live" -ra --basetemp OUTSIDE`，OUTSIDE 必须是本次新建的、位于检出目录外的专用空临时目录。保持 tests/conftest.py 隔离和 fake agent，禁止访问真实账户、私人账本和实际服务。若同一提交、环境已有可追溯的合格结果，复用并说明来源。若失败，分清环境阻断和代码问题。只定向复核必要的失败。不要重复跑通过的组，不为得到绿灯降低校验。
3. 以现有测试及离线预览核对旧入口和历史兼容。覆盖无新字段的 article 预览及历史关联、重复项与费用，自动导入，旧回执重放和隔离，quality 校验，development-study 五个 --plan，以及公开索引的来源链与行数上限。先复用测试的断言，只有缺口才用合成输入补无调用检查。记录容易受参数表、运行器归档或证据元数据变化影响的指纹和回放约束。只列校验点与预期保留行为，不决定产品取舍。不要尝试执行任何 --yes、--approve、--account、live 或发布命令。

## 回传

仅允许 RESULT.md 和 artifacts/baseline.csv。结果页含订单号、提交、环境、实际命令（路径用占位符）、总通过、失败、错误、跳过、未选及未核范围、可重现阻断、工作树状态和下一步。CSV 以 checkpoint, evidence, status, count, reason, replay 标列，用测试节点或公开入口标明可复用检查。避免混合整套结果和定向复核重复计数。限公开信息与聚合结果，禁止带原始日志、私有输入、提示或回答、个人和机器路径、密钥及账户资料。不得声称已验证新版本或真实效果。
