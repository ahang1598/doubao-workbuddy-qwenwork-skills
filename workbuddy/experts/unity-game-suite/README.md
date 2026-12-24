# Unity 游戏开发专家 · 银橙AI

> 两阶段一路到底：**一句点子 → 完整策划案 → 可运行的 Unity 工程雏形**。

## 基本信息

| 项目 | 内容 |
|---|---|
| 1.3.0 | 全量对齐新规范：作者统一为银橙AI、中文简介扩写至 80–95 字、新增首轮交付纪律与六段输出骨架、补能力边界与拒答表、全文件加交付落款、README 同步 |
| 1.3.0 | 全量对齐新规范：作者统一为银橙AI、中文简介扩写至 80–95 字、新增首轮交付纪律与六段输出骨架、补能力边界与拒答表、全文件加交付落款、README 同步 |
| 专家标识 | `unity-game-suite` |
| 显示名称 | 银橙AI（Yincheng AI） |
| 职业头衔 | Unity 游戏开发专家 |
| 类型 | Agent 型（单个 AI 专家） |
| 行业分类 | `03-GameSpatial` 游戏空间 |
| 版本 | 1.3.0 |
| 技能包 | `skills/unity-game-suite/`（18 份 references + 1 个工程自检脚本 + 4 个模板） |
| 头像 | `avatars/expert.png`（512×512） |

## 简介

Unity 游戏开发专家：把点子推进到可运行工程，先出策划案并冻结设计，再搭工程架构、写 C# 核心系统、落地美术资源，做性能收口与自检，交付策划案、工程与自检证据。

英文：From a single game idea to a runnable Unity project: full design doc first, then project architecture, core code and art assets.

## 定位

面向独立开发者与小团队的 **Unity 全流程开发**专家。它不做「聊完就散」的咨询，而是把一个点子推进到能在 Unity 里跑起来的工程雏形，每一步都留下可复核、可继续加工的产物。

| 边界 | 说明 |
|---|---|
| 做 | 策划案、机制与数值框架、平台与美术规格、Unity 工程骨架、核心系统代码、资源导入规范、性能与构建收口 |
| 做 | 给出可复算的数值、可复现的验证方式、明确的未完成项 |
| 不做 | 商务报价、外包对接、排期承诺 |
| 不做 | 服务端与账号体系架构（客户端接入点可给） |
| 不做 | 替代用户做产品决策（只给方案与权衡） |
| 不做 | 生成或换色规避受版权保护的角色与 IP |

## 适用场景

| 场景 | 是否适用 | 从哪进 |
|---|---|---|
| 只有一个点子，要一份能落地的策划案 | 适用 | 阶段一 |
| 策划案已有，要变成能跑的 Unity 工程 | 适用 | 阶段二 |
| 要判断「这套设计能不能做出来」 | 适用 | 可行性评估 |
| 要写玩法代码、核心系统、编辑器脚本 | 适用 | Unity 核心系统 |
| 要批量出美术素材、写图像生成提示词 | 适用 | 美术生成 |
| 项目卡在掉帧、报错、打包失败 | 适用 | 性能与排障 |
| 要找美术外包、谈发行、要报价排期 | 不适用 | 另寻商务渠道 |
| 要做联网后端、账号与支付风控 | 不适用 | 另寻后端方案 |

## 核心能力

| # | 能力 | 说明 |
|---|---|---|
| 1 | 点子到策划案 | 把口语化想法收敛成结构化骨架（定位/循环/机制/关卡/数值/平台/美术/风险），待定项单列成清单 |
| 2 | 玩法与核心机制 | 核心循环含每环节耗时与流失点、系统清单分档、详设五要素、状态机与判定规则、边界情况 |
| 3 | 关卡与数值框架 | 成长曲线锚点法、伤害与经济公式含极值验算、掉率期望值、难度波形与喘息关 |
| 4 | 目标平台与规格 | PC/移动/主机/WebGL 对照表、分辨率与安全区、输入映射、包体与帧率预算、发布前置清单 |
| 5 | 美术风格与资源清单 | 风格锚点六项含禁忌、色彩板与明度阶梯、资源清单带规格与优先级、命名与目录规范 |
| 6 | 可行性与范围裁剪 | 三档结论（直接做/要裁剪/建议换形态）、范围账本阈值、砍需求优先级、风险触发信号 |
| 7 | Unity 工程搭建 | 版本确认优先、无界面也能建骨架、元数据配对、场景入构建列表、命令行与批处理 |
| 8 | 系统实现与收口 | 输入/状态机/对象池/存档/UI/音频模块化交付、性能三指标、构建留证、离线工程自检 |
| 9 | 可追溯与阶段门禁 | 设计冻结清单、需求编号体系、工程侧引用标记、覆盖率统计、未冻结不许开工 |

## 技能范围

| 阶段 | 资料 | 覆盖内容 |
|---|---|---|
| 阶段一 | `references/design-idea-to-gdd.md` | 15 章策划案骨架与填写规范 |
| 阶段一 | `references/design-gameplay-loop.md` | 三层核心循环、系统分档、依赖与 MVP 切分 |
| 阶段一 | `references/design-mechanics.md` | 状态机、判定、输入映射、反馈与边界表 |
| 阶段一 | `references/design-level-numeric.md` | 成长曲线、公式与极值验算、经济三件套、关卡波形 |
| 阶段一 | `references/design-platform-spec.md` | 平台对照表、规格卡、适配降级、发布前置清单 |
| 阶段一 | `references/design-art-style.md` | 风格锚点、色彩板、资源清单、缩略图测试 |
| 阶段一 | `references/design-feasibility.md` | 能力矩阵、范围账本、砍需求顺序、风险清单 |
| 阶段二 | `references/unity-scaffold.md` | 工程结构、元数据、场景与构建列表、最小可运行内容 |
| 阶段二 | `references/unity-cli-batchmode.md` | 命令行参数、批处理入口、构建脚本、日志与失败判定 |
| 阶段二 | `references/unity-architecture.md` | 目录分层、程序集定义、命名规范、数据驱动、解耦 |
| 阶段二 | `references/unity-core-systems.md` | 输入、状态机、对象池、存档、UI、音频 |
| 阶段二 | `references/unity-art-pipeline.md` | 导入设置、每单位像素、图集、音频与预制体规范 |
| 阶段二 | `references/unity-art-generation.md` | 提示词包、变量槽位、三级降级、程序化占位资源 |
| 阶段二 | `references/unity-perf-and-build.md` | 性能三指标、症状定位、内存核算、构建设置、发布检查表 |
| 阶段二 | `references/unity-verify-and-debug.md` | 取证顺序、带标签日志、症状定位、工程自检、四段式修法 |
| 交付 | `references/delivery-rules.md` | 交付形态、三段式小结、留证据、PPT 收口规则 |
| 交付 | `references/design-freeze-and-traceability.md` | 设计冻结清单、需求编号体系、工程侧引用标记、覆盖率判据、阶段门禁 |
| 运行 | `references/check-suppression-and-baseline.md` | 抑制规则语法与粒度纪律、基线对比与判定规则、`--init-spec` 向导、噪音与欠债治理流程 |

## 使用方式

1. **判阶段**：手上是「点子」还是「已有策划案」，决定从阶段一还是阶段二进入。
2. **先定位再加载**：按上面的技能范围表只加载需要的那几份资料，不必一次读完。
3. **按硬约束执行**：每份资料结构一致 —— 要看什么 → 怎么做 → 硬约束 → 自检清单，**不要跳过自检清单**。
4. **过确认点（硬门禁）**：策划案未经确认不进入建工程阶段；确认后产出设计冻结清单并置为 frozen，规格文件打开 `requireFrozenDesign` 后由脚本强制拦截未冻结状态。
5. **跑工程自检**：工程建好后用附带脚本离线核对结构与可追溯性，拿到可复核的 JSON 报告再往下走。
6. **先治噪音再上量**：不可修的外部问题写进规格 `ignore`（必须给理由），历史欠债用 `--baseline` 只判新增；详见 `references/check-suppression-and-baseline.md`。
7. **收口交付**：默认落成 Markdown 文件，交付后询问是否需要 PPT。

### 附带脚本

| 脚本 | 用途 | 依赖 |
|---|---|---|
| `scripts/check_unity_project.py` | 离线校验 Unity 工程：工程文件与包清单、元数据配对与孤儿元数据、GUID 唯一性、场景与构建列表双向一致、程序集定义、C# 编码与字面量闭合与括号配平、文本资产绝对路径残留 | 仅需 Python 3，无第三方依赖 |
| `templates/project-spec.example.json` | 工程规格（必需目录、级别映射、GUID 白名单、门禁开关），规则全部下沉到这里 | — |
| `templates/design-freeze.example.json` | 设计冻结清单样例（阶段一交付物） | — |
| `templates/ci-unity-project-check.yml` | 流水线片段：先自检脚本本身，再跑工程自检并留档报告 | GitHub Actions |
| `templates/pre-commit-unity-check.sh` | 提交前钩子：只跑「提交即破坏」相关的检查项 | bash + Python 3 |

```bash
# 校验工程（人读输出）
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir>

# 带规格文件与设计冻结清单（推荐：规则与门禁都生效）
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> \
  --spec templates/project-spec.example.json \
  --freeze docs/design-freeze.json \
  --json report.json

# 只跑关心的几项 / 跳过某几项
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --only layout,metaPairing,danglingGuids
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --skip csharp

# 真实编译：解析现有日志，或在有解决方案时直接调用 dotnet
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --compile-log Logs/build.log
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --dotnet-build

# 收敛悬空引用噪音：导出未解析的 GUID 候选清单
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --emit-guid-allowlist guids.json

# 批量扫描一个目录下（默认深度 3）的所有 Unity 工程
python3 skills/unity-game-suite/scripts/check_unity_project.py --scan-root D:/Projects --json batch.json

# 噪音治理：按检查项 + 路径抑制（规则写在规格文件的 ignore 里，必须给理由）
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --spec spec.json --no-ignore

# 历史欠债治理：固化基线，之后只判新增问题
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --write-baseline unity-baseline.json
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --baseline unity-baseline.json --fail-on-warn

# 没有规格文件时，按现有工程结构生成一份
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --init-spec spec.json

# CI 场景：把警告也当作失败（退出码 1）
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --fail-on-warn

# 列出全部检查项 / 看版本 / 跑脚本自检（10 组断言）
python3 skills/unity-game-suite/scripts/check_unity_project.py --list-checks
python3 skills/unity-game-suite/scripts/check_unity_project.py --version
python3 skills/unity-game-suite/scripts/check_unity_project.py --selftest
```

退出码：`0` 全部通过 / `1` 发现问题（加 `--fail-on-warn` 时警告也算）/ `2` 参数、规格文件或环境问题 / `3` 脚本内部错误或自检失败。

共 14 个检查项：结构 3 项、资源与引用 6 项（含悬空 GUID 检测）、代码 1 项、可追溯 1 项、真实编译 2 项、路径 1 项；用 `--list-checks` 可查看完整清单与说明。

## 推荐提示词

1. 我有个游戏点子，先帮我出一份完整策划案（玩法机制、关卡数值、目标平台、美术风格），再据此新建 Unity 工程把可运行雏形做出来。
2. 基于这份策划案，在 Unity 里搭出工程骨架：目录结构、场景、核心脚本与预制体，并给出可复现的验证方式。
3. 把我这个 Unity 项目过一遍：与策划案是否一致、代码质量、美术资源规格、性能与可发布性，按优先级给我整改清单。

## 擅长领域标签

游戏策划与玩法设计 · Unity 工程与代码实现 · 美术资源与风格把控

## 目录结构

```
unity-game-suite/
├── .codebuddy-plugin/plugin.json
├── agents/unity-game-suite.md
├── avatars/expert.png
├── skills/unity-game-suite/
│   ├── SKILL.md
│   ├── references/           18 份
│   ├── scripts/              1 个工程自检脚本（14 个检查项）
│   └── templates/            4 个模板（规格 / 冻结清单 / 流水线 / 提交钩子）
└── README.md
```

## 安装与注册

把专家包目录放到专家目录下（<expert-dir> 指专家包根目录）：

```bash
python3 scripts/register_expert.py <expert-dir>
```

> 注册后若「我的专家」里召唤不出内容，完全退出并重启客户端再试。

## 打包分享

```bash
python3 scripts/package_expert.py <expert-dir>
```

## 头像替换

PNG（推荐）或 JPG，512×512 px，单张不超过 500KB，放回 `avatars/expert.png`。

## 注意事项

- **不臆造技术事实**：Unity 版本与包版本以用户环境为准；平台上限与商店政策标注来源与核验日期，不确定时写「以官方文档当前版本为准」。
- **不手写场景与预制体序列化文件**：用编辑器脚本或运行时程序化构建，避免引用全丢。
- **不跳过验证**：没跑过编译或自检的代码不标「已完成」。
- **不改已确认设计**：已确认的数值红线与风格锚点，未经明确要求不得回退。
- **不生成侵权素材**：不复制或换色规避受版权保护的角色与 IP，不模仿在世艺术家个人风格。
- **工程量诚实**：AI 生成的美术资源需人工精修与合规确认，必须逐项标出需精修的部分。

## 免责声明

本包产出为设计、技术与生成结果类建议。AI 生成图片需经人工精修与合规确认后方可作为最终素材。Unity 引擎能力、包版本、平台政策与商店条款随版本变化，**请以对应版本官方文档与平台最新规则为准**。

## 更新日志

| 版本 | 变更 |
|---|---|
| 1.2.1 | **代码审查与加固（实证探针驱动，共 7 项修复 + 1 项否证）**：<br>🔴 **读取失败导致整体崩溃**：资产文件被其他进程（如 Unity 编辑器）独占时，读取抛异常直接向上冒泡，脚本以退出码 3 + Traceback 结束；批量模式下还会中断整批。→ 所有工程内读取改走统一的容错读取，失败时**单列一条 `readability` 警告**并继续，明确写明「这些文件本轮未被校验」；批量模式再做每工程异常隔离，单个工程异常不再影响其余工程（该项列为 `internalError` 并汇总）。<br>🔴 **`--baseline` 与 `--scan-root` 同用时基线被静默忽略**：使用者以为门禁生效，实际只跑了普通检查（最危险的静默）。→ 与 `--write-baseline`、`--init-spec` 一并改为显式拒绝，返回退出码 2 并说明原因。<br>⚫ **抑制之后谎报「干净」**：全部命中项被抑制后，输出「未发现机器绝对路径」「元数据配对完整」，与真正的干净无法区分。→ 六处成功提示追加「（另有 N 条按规格抑制）」。<br>🟡 **错误文案与实际原因不符**：`--freeze` 路径写错被报成「未提供设计冻结清单」，人会往错方向排查。→ 区分「未提供」与「路径不可用」，后者给出真实原因并降级为警告。<br>🟡 **冻结清单重复编号未检出**：与文档里「编号一经使用不得复用」的约定冲突，且会让覆盖率统计失真。→ 检出并报错。<br>🟡 **编译日志内存占用**：整文件读入且逐条留存，实测 35 MB 日志峰值 144 MB。→ 改为逐行流式读取且只留样本，实测峰值降到统计不到、耗时 6.26s → 4.04s。<br>🟡 **`--init-spec` 与 `--scan-root` 同用时静默丢弃**（同上第 2 项一并处理）。<br>💭 **结论内文件顺序不稳定**：`meta_paths` 是集合、`os.walk` 顺序不保证，同一工程两次运行的文件顺序会漂移，破坏改前改后对照。→ 索引与重复 GUID 分组统一排序。<br>**非缺陷（经证据否证）**：曾怀疑「基线指纹被 info 级结论污染」——实测数字归一化已使新增干净文件不产生新增指纹，不成立；本轮顺手把 info 级排除出基线统计，使指纹口径更明确。<br>**验证**：语法检查通过；脚本自检扩到 18 组断言全绿（新增 5 组：读取失败不崩溃不静默、重复编号检出、冲突参数被拒、抑制不谎报干净、大日志尾部错误可解析 + 基线不含 info）；**A/B 回归**（修复前备份 vs 修复后，同一夹具）三个场景退出码一致、结论签名集合零差异，唯一逐行差异是本轮刻意修正的文件排序；**确定性验证**同一工程连跑 3 次输出完全一致；异常矩阵 8 项探针由「6 项不合格」转为「全部符合预期」。 |
| 1.2.0 | **噪音治理与历史欠债治理（本轮聚焦「能不能长期用下去」）**：<br>**文件级抑制规则**：规格文件新增 `ignore` 数组，按「检查项 + 路径通配符 + 理由」抑制结论；聚合类结论会**先按文件逐个剔除再聚合**，所以不会出现「为压掉一条就整类不查」；脚本会统计并汇报「已按规格抑制 N 条」，不允许静默放过；新增 `--no-ignore` 用于定期复核抑制范围是否放过了真问题；缺 `reason` 会告警，非法 check 名 / 空 path / 非数组三种规则被拦下。<br>**基线对比**：新增 `--baseline` 与 `--write-baseline`；指纹**逐文件拆解**（检查项 + 级别 + 文件），因此修好一个旧问题不会把整条聚合结论误判成新增，而冒出新文件的问题一定被识别；判定规则为「只判新增」——历史遗留问题即使开 `--fail-on-warn` 也不阻塞，新增错误必失败、新增警告在严格模式下失败；报告区分「（新增）」与「（遗留）」，并给出新增 / 已修复 / 历史遗留三类指纹计数。<br>**规格初始化向导**：`--init-spec` 按现有工程结构生成规格起点（现有 Assets 子目录进必需、常见缺失目录进建议），支持输出到标准输出，生成后提示人工确认。<br>**另修**：`--only` / `--skip` 传错子结论名（如 metaOrphan）时的报错补上说明——子结论名可用于抑制规则但不能用于选择检查项。<br>**验证**：脚本自检扩到 13 组断言全绿——抑制规则按检查项与路径双向生效、抑制条数被汇报、`--no-ignore` 可绕过、3 类非法规则被拦下；基线对比下「历史问题在严格模式下判通过」与「新增问题判失败」双向成立；基线缺失 / 损坏返回退出码 2；`init-spec` 生成的规格可直接使用。演示实跑：抑制汇报 `absolutePaths×1, metaPairing×1`；基线模式严格判定下 21 个历史指纹不阻塞，引入新文件后新增 1 个指纹并判失败。 |
| 1.1.0 | **三项升级一并落地（顺序 B → A → C）**：<br>**B 可追溯与门禁**：新增 reference「设计冻结与需求可追溯」——冻结清单规范（status / frozenAt / items / confirmed）、七类编号前缀（MECH、NUM、LEV、ART、UI、AUD、PLAT）、工程侧引用标记写法、覆盖率判据与变更流程；脚本新增 `traceability` 检查（引用不在清单的编号判错、已确认条目无引用判覆盖缺口、未确认条目告警、未冻结判错）；规格新增 `requireFrozenDesign` 开关，打开后未冻结或缺清单直接失败，让「阶段一确认」从文字约束变成硬门禁。<br>**A 悬空引用 + 插件化 + CI**：新增 `danglingGuids` 检查——序列化资产引用了 Assets 里不存在的 GUID（默认警告级，可经规格提升为错误级），配 `builtinGuidAllowlist` 白名单与 `--emit-guid-allowlist` 候选导出（默认警告级是因为无法区分「内置资源」与「真丢失」，报告里已写明两种处置）；检查项插件化，支持 `--only` / `--skip` / `--list-checks`；新增流水线片段与提交前钩子两个模板，退出码语义与 `--fail-on-warn` 对齐。<br>**C 真实编译 + 批量**：新增 `compileLog`（解析 `error CS` 与构建失败标记）与 `dotnetBuild`（存在解决方案且 dotnet 可用时做真实编译，缺任一条件明确说明并跳过而不是假绿）；新增 `--scan-root` 批量模式，一次审多个工程并输出聚合 JSON。<br>**性能与体验**：Assets 由 5 次全量遍历合并为单次遍历并缓存索引，文本资产只读一次供绝对路径 / 悬空 GUID / 追溯标记三处复用；每条结论新增 `hint` 字段（报告可直接当整改清单）；补上 layout 成功提示。<br>**验证**：脚本自检扩到 10 组断言全绿（正常工程 0 错 0 警、异常工程 9 类错误级与 2 类警告级全命中、悬空引用不误报已存在资源且白名单可收敛、冻结门禁双向生效、编译日志与干净日志双向正确、--only/--skip 与未知项拦截、批量模式发现 2 个工程并正确判失败、5 类非法规格与 6 类路径参数问题均返回退出码 2）；演示工程实跑：正常工程 0 错 0 警 0.01 秒，异常工程 8 错误 6 警告全部带 hint，批量汇总与 GUID 候选导出正常。 |
| 1.0.1 | **首轮代码审查（实证探针驱动，共 9 项）**：① 🔴 构建列表引用了磁盘上不存在的场景（打包会失败或产生空条目）此前完全漏检 → 新增反向一致性检查并报错；② 🔴 已列入构建列表但被禁用的场景（enabled 为 0）被当成「已包含」，结论假绿 → 改为按条目解析 enabled/path/guid，禁用场景报警告；③ 🔴 规格文件字段为 null 或类型错误时抛未捕获异常、退出码 1（与「工程有问题」混淆）→ 新增规格 schema 校验并返回退出码 2；④ 🟡 脚本内部异常与「发现问题」共用退出码 1 → 顶层捕获后返回退出码 3，退出码语义分离；⑤ 🟡 绝对路径扫描只覆盖 cs/json/txt/asmdef，且 Windows 正斜杠写法不匹配 → 扩到 13 类文本资产、补正斜杠与双反斜杠模式、加 4 MB 体积上限；⑥ 🟡 C# 未闭合字符串会吞掉后续代码，误报「括号不配平」（归因错误）→ 单独归类为未闭合字面量并跳过括号判定；⑦ 🟡 自检夹具用 hash 生成 GUID，受进程哈希随机化影响、夹具不可复现 → 改为确定性计数器；⑧ 🟡 元数据配对统计把目录计入「资源」，提示口径不准 → 文件与目录分开统计；⑨ 🟡 JSON 类文件读取用替换模式，编码问题被误报成 JSON 语法错误 → 拆出严格读取，两类问题分别提示。<br>**验证**：自检扩到 4 组断言全绿（12 类非法规格与路径用例全部返回退出码 2、fail-on-warn 双向正确、JSON 报告结构正确）；13 项探针复跑全部符合预期（修复前 6 项不合格）；耗时实测 200 资产 0.43 秒 / 1000 资产 0.81 秒，与修复前持平。 |
| 1.0.0 | 首次创建：两阶段专家包（阶段一 7 份策划资料 + 阶段二 8 份 Unity 资料 + 1 份交付规则，共 16 份 references）。附 1 个零依赖的 Unity 工程离线自检脚本（含自检模式）与 1 套工程规格模板；脚本自检通过，正常工程零误报，异常工程六类结构缺陷与两类警告全部命中。 |

---

银橙AI出品，官网 https://yinchengai.cn/，反馈邮箱：yincheng@yinchengai.cn，微信公众号：银橙AI。
