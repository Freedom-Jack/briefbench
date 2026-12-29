# Brief 1.0 离线装配清单

## 版本与装配

1. 用 49a37aa7812ebe90b9e39496d36f95801cb0f0e2 完整副本。main 对照 d21a476b06bc6f3e4ac5e36c0e2294b997015115 只有目录及声明比对。两者默认技能和插件相同，市场指向根目录。基线缺少 portable 候选，打包脚本也较旧。标准 CPython 3.15.3，执行 `uv sync --locked --python 3.15 --offline`，保留配套源码及可编辑后端 0.2.0。
2. 以 `variants/portable/brief` 的 SKILL.md 和 agents/openai.yaml 作为 `skills/brief` 全部文件。仅字节替换 metadata.version 中唯一的 0.3.0-rc.2 为 1.0.0。保留行尾、显式调用和两项禁止隐式激活的控制。原 0.2.1 目录 SHA-256 为 `b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8`，rc.2 为 `a920208f16586d5676ab61b1c1a1bc81d208c995d578cd6dbe1c721b46d88f71`。
3. 根 plugin.json 同步 version，.claude-plugin/marketplace.json 维持单一根插件且无版本。运行 `uv run --locked python scripts/package_skill.py --out dist`，不传候选路径。预演用锁定环境的 Python 直接执行。核对两个归档成员及解包字节。CHANGELOG.md 首条按 `## brief 1.0.0 (2026-12-29)`、空行、Bench hash 及说明排列，正式日期待定。README.md 草案同步当前版本、默认打包、显式调用、单入口切换与回退，保留历史结论。发行前还应统一插件与市场描述中仅改写的旧承诺、安装说明及验收页当前版本。当前包支持获准任务在本会话继续。
4. 按 .github/workflows/release-skill.yml 离线模拟标签变量，抽取版本比较和说明段。brief--v1.0.0 匹配且生成含两摘要的说明，旧标签被拒。未创建标签。另测标准字段包仅含 SKILL.md，失去原生控制，不可混发为同一身份。

| 原生 1.0.0 | SHA-256 |
|---|---|
| 目录 | `692d4d9b7bf5f421110abd7797b7d92ed53b6c9bb307b7ca196168d759953deb` |
| ZIP | `335427b7767d92a95cfcd4c6e4bf78f9f49fcf9e32f7372d2224384e9e58e53e` |
| SKILL.md | `eb8b777f16b23025a63e3c7f5da72b5b0a0778cb49d48edd117e2ff23a9d4f4c` |

## 单入口与回退

- 仓库外用临时 HOME 与独立数据目录。干净包、备份和副本放在发现范围外。两个受检个人位置只绑定一处，另查插件冲突。用 `briefbench test --json` 与 `briefbench test --brief-dir FOLDER --json` 逐步核对安装列表、完整目录摘要、私人摘要和 checkout 摘要。没有安装和保存时回落到当前 checkout，已有 0.2.1 安装时仍选它。状态中的宿主激活始终未知。
- `briefbench test --guide --json` 返回 briefbench/guide/1。用 `test --lookup --json -- ID` 查 R03 结果卡和 Q14 历史卡。首次保存用 `test --keep ID --kind wording --rule FILE --brief-dir FOLDER --preview --json`，规则分三行写适用、例外和建议。单行输入被拒。检查后只把预览换成 `--yes --expect HASH`，每次用本次确认摘要。保存后后端选私人包，链接仍指原包。核实私人包后原位改指它一次，再重新发现并核对。禁并排安装。
- 已绑定 rc.2 时先保留原目录、旧后端和完整数据，在独立副本保持相同绑定关系。换 1.0.0 后端仍读旧私人包。先核 checkout 摘要，再 `test --rebase --preview --json`，确认后在同一私人目录更新。预览只列当前版本和前后摘要等信息，缺目标基底版本、规则逐条差异。旧后端的目标摘要与在 0.2.1 上首次保存同一规则一致，跨后端旧确认被拒且未写。显式指定不匹配干净包保存也被拒。
- 新旧私人 SKILL.md 逐行仅版本不同，条件、例外、不确定时静默均在。升级结果与新装保存同一规则的目录摘要相等。初始探针误期待裸版本，实际为 1.0.0-kept 加摘要后缀，保留首错并据同一状态复核。撤销用 `test --undo ID --preview --json` 后单独确认，不带目录参数。两条路径均恢复 1.0.0 两文件，仍选私人目录。完整回退切回旧后端、原数据和原绑定，核对全部原数据文件及旧偏好。不能用旧后端重铺代替还原。

## 首次失败及发行判断

默认打包和分发检查通过。以下为原断言位置，均未修改。

- tests/test_portability.py 118 行仍要求默认标准包失败。新默认已具备显式调用字段，标准导出成功。
- tests/test_daily_handoff.py 116 行、tests/test_paired_cli.py 83 行要求默认版本 0.2.1。tests/test_user_entry.py 169 行要求旧基底与路由候选只差约定的三处。
- tests/test_daily_handoff.py 255 行冻结旧摘要。tests/test_interactive.py 346 行两个后端参数均触发 scripts/bench.py 对 B1 0.2.1 的硬锁。建议保留精确的旧研究副本，分开验证新默认和旧处理。实际替换合成冻结目录后 treatments.check_unchanged 拒绝继续。scripts/screen.py 也核对 B1-copy 身份。旧结果仍限原版本，不能搬给新包，匹配的独立普通对照无需一律作废。

以上七项使现有全测前置条件不能通过。历史身份本身仅限制研究复用。另查所给仓库历史及 583a971 后的回传，未见解除旧锁、完成公开说明或真人验收的记录。docs/skill-acceptance.md 的后续单宿主 0.2.2 比较未过，不能补齐 P0.1 或验证本版。docs/build-plan.md 与 README.md 仍要求真实任务、发布清单和最终裁决。核实两宿主同组真实请求、P0.2 两端实任务凭据、插件交互及额外加载器支持范围。两文件 ZIP 未含 MIT 声明，须决定随附方式，改包须重新核摘要。平台现状、旧四例处置、真实安装和发布均留主控。
