# BriefBench 连续交接

换电脑先看 [双端接手指南](PROJECT_HANDOFF.md)。日常工单用 `/work-orders pickup`，优先复用原执行副本。只处理所接工单，按其固定版本、已有检查点、授权范围和回传清单执行。已有回传、受阻或异机在跑的任务不要重做。没有待接工单就停止。不要从下方流程自动补跑全量回归或文章实验。

## 仅在用户另行明确要求全流程交接时

> 请接手 Freedom-Jack/briefbench 的 codex/briefbench-local-validation 分支，读取 CLAUDE.md，按交接流程从当前检查点连续执行。

收到这项请求后，完整阅读 [交接说明](docs/CLAUDE-HANDOFF.md) 和 [当前队列](BACKLOG.md#resume-here)，自行核对版本，立即从首个未完成项继续。回归后接着做宿主检查、全部来源和队列的准备、去重与预算汇总。局部受阻继续其他项。只把确需用户决定的事项合并询问。获批后连续执行对应计划并按授权回传。阅读仓库本身不授予实验、额外用量或数据发布权限。

@AGENTS.md
