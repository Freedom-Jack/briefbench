# Brief 1.0 交付准备

工单 20261228-161829-932 · complete

定版 49a37aa7812ebe90b9e39496d36f95801cb0f0e2，基线 74f40ea1aac88b747440120a8d91ddb8d6da3cb3。两版原生候选完全一致，SKILL.md 的 Git blob 为 529e984f206307e56cc9ec90359287731fa15137。保留 0.3.0-rc.2，不加研究规则。

**单入口文件流程可用，首次保存需一次切换。** 从未保存过偏好的空配置能先用干净候选。只保存会让后端优先选择私人包，指向原包的宿主入口仍然读旧字节。保存本身不完成安装。

## 可复用的接入与回退

1. 保留定版完整源码。在该副本用标准 CPython 3.15 执行 `uv sync --locked --python 3.15`，使用该环境的可编辑安装。仓库外实查 `briefbench test --guide --json` 返回 briefbench/guide/1，`test --lookup --json -- R03` 是结果卡，Q14 是历史卡。后端版本 0.2.0，须保留相配的脚本和公开研究索引。未验证只复制可执行文件。
2. 用 `uv run --locked python scripts/package_skill.py --skill variants/portable/brief`。将原生包解压到发现范围之外，把唯一的 brief 目录链接到解出的干净目录。先检查已有安装，有冲突先保留原件并解决，不覆盖或并排安装。用 `briefbench test --brief-dir FOLDER --json` 查实际入口，与 `briefbench test --json` 比较完整目录摘要。
3. 首次用 `test --keep ID --kind wording --rule FILE --brief-dir FOLDER --preview --json`。审核后保持输入与目录不变，用 `--yes --expect HASH` 代替预览，取该次 expect。核实新私人包后，仅将原来的受控链接改指所报私人目录，重新发现并复核唯一入口与 private_sha256 一致。以后无需逐次指定私人版本。撤销用 `test --undo ID --preview --json`，另取本次 expect 确认。两轮保存及撤销均通过，最后撤销后两文件逐字节复原，私人选择仍存在。
4. 已绑定的旧版先保留完整数据目录及原包，在副本上切换配套源码，保持同一入口。实测旧版保存、新版读取并加一条、旧版读两条并撤销新增项，两版均读回原偏好包，原件未变。回退可切回旧后端，若需恢复整个状态，另选保留的完整快照并重新核对入口。不要用 `--rebase` 迁移，副本按预览确认后实测退到 0.2.1 基底。

**反例。** 初始悬空链接报告冲突，直接复制进私人目录缺少批准依据。另设两个不同入口时，后端仍能选私人包，不能靠状态成功防重。显式指定不一致的原版改规则则被拒，未写入。需检查所有安装位置和实际加载目录。

## 包身份

三种包各构建两次，ZIP 均逐字节复现。以下均为 SHA-256，目录按后端算法，正文按去前置元数据并规范换行的算法。

| 包 | ZIP | 解包目录 | 正文 |
|---|---|---|---|
| 默认 0.2.1 | e790bcd06995a4928940084db9e3ed732d7412bbbceeb45ae6a412e666c36d3e | b2771211b6b8bb83675adf1c38cb06cdce1262f5e58d4ba248a95716a24b46b8 | aaaabe380df872d8dd03434af0166abb67672a2aaf27e18c95bb547f29597f6e |
| 原生候选 | a2117da106f5ccc63b7a41db18ed4a501cef6ba0e80af3a676019dafaeaa1582 | a920208f16586d5676ab61b1c1a1bc81d208c995d578cd6dbe1c721b46d88f71 | ebc4a1cf049ed2ce110090a479d3febc1c993c89384e26c2556924f0f7111999 |
| 标准字段候选 | 22a2be1e277ec2f2252ecf6edd6a655e7e872abd270031bd93baf9f3af685cc4 | c14a72d2de0647500c8949e270aaa8f2d9250a7b42847fa6c6fb536630687eb8 | ebc4a1cf049ed2ce110090a479d3febc1c993c89384e26c2556924f0f7111999 |

原生 SKILL.md 全文件 SHA-256 为 efd84aadaee59cc34a29a5a49c6b79fbd919e7ef664512b6675e90a442a1f14f。默认包为仅改写版本。原生候选保留 disable-model-invocation 为 true、allow_implicit_invocation 为 false。标准字段包同版本同正文却无这两项控制，不能替代。

## 回归与边界

旧记录 5362e5c 在最终修正后只复测 90 项。本次定版 macOS、标准 CPython 3.15.3、pytest 9.2.0，锁定依赖。一次默认离线回归 2025 通过，0 失败，5 跳过，10 live 排除。隔离 PATH 未含已有 Node，补入 Node 24.22.0 后仅补查三项未执行的网页检查，全部通过。合计 2028 个不同检查通过，仅余两个原生 Windows 共享模式检查跳过。

72a19da 的宿主证据仅支持旧基线已绑定副本在新会话重新发现。此次只用空白临时环境和合成偏好，逐次以预览摘要模拟确认，未调用模型。文件级验证未覆盖宿主首次加载、缓存刷新、自动切换、跨宿主发现或最终发布验收。
