---
name: creality-printing
description: 探测当前 CAD/切片环境，选择 Creality Print 或 OrcaSlicer 路径，并在用户明确需要时验证 Moonraker 设备、查询打印状态和料盘、上传已切片 G-code。用于切片与打印机联动，不用于将未切片模型直接发送为打印任务。
---

# 环境探测、切片与设备联动

## 准备与只读探测

会话工作目录是用户工作区。技能加载时宿主给出的 `Base directory for this skill` 去掉末尾 `skills/<技能名>` 即为插件根目录 `PLUGIN`；未给出时先用一次只读文件搜索定位含 `.codebuddy-plugin/plugin.json` 的 `creality-3d-modeling` 目录。两个技能共用该根目录，脚本、参考材料与依赖清单均使用绝对路径，产物写用户工作区的独立目录，每次迭代换新输出目录。

```bash
export PLUGIN="<插件根目录的绝对路径>"
mkdir -p ./3d-work && cd ./3d-work
python "$PLUGIN/skills/creality-printing/scripts/probe_environment.py"
```

```powershell
$env:PLUGIN = "<插件根目录的绝对路径>"
New-Item -ItemType Directory -Force ./3d-work | Out-Null
Set-Location ./3d-work
python "${env:PLUGIN}/skills/creality-printing/scripts/probe_environment.py"
```

两种 shell 任选其一，不要混用语法。下文命令块以 Bash 书写；PowerShell 的等价写法见本文件下方的「Shell 命令对照（Bash / PowerShell）」小节。

探测报告 OS、Python 模块、命令、常见应用及由模块存在性推导的能力矩阵，不扫描网络、不启动 GUI、不安装软件。能力矩阵的 `available=true` 仅表示依赖可导入，不证明实际建模、布尔、导出、精度、CLI 或固件功能可用；真实任务仍须执行最小功能测试。切片器与外部建模软件的安装选择按规则 I；模型生成与 3MF 的 Python 依赖范围及缺失处理由 [sdf-modeling](../sdf-modeling/SKILL.md) 维护。

### 1.7.3 生产环境验收

静态能力探测不能代替目标环境的真实验收。需要验证专家包、预览、切片器或装配后端时，在插件根目录运行：

```bash
python tests/production_acceptance.py
```

该脚本执行专家包静态结构检查、Playwright/Chromium WebGL 与实际预览加载检查、切片器可执行文件探测，以及 `manifold3d` / `rtree` 的已知答案几何冒烟测试。缺少条件时必须保留 `unavailable`、`blocked` 或 `manual_required`，不能解释为通过。

WorkBuddy 宿主加载只能在目标 WorkBuddy 中手动验收：导入 ZIP、确认 Agent 和四个 Skill 可见，在新会话中实际触发各 Skill 并检查工具调用和产物。详细步骤见 [生产环境验收](../../tests/PRODUCTION_ACCEPTANCE.md)。

切片器存在不等于切片成功。默认脚本不会擅自执行切片；只有已按本机版本确认 CLI 参数并提供完整机型/工艺/耗材配置后，才可显式运行真实 G-code 冒烟测试。测试使用临时立方体和临时输出目录，不连接或启动打印机：

```bash
python tests/production_acceptance.py \
  --slicer-cli "/absolute/path/to/orca-slicer" \
  --slicer-args-json '["<本机确认的完整切片参数>","{input}","--outputdir","{output_dir}"]'
```

参数数组必须含 `{input}` 和 `{output_dir}` 或 `{output}` 占位符；将当前版本需要的机器、工艺和耗材档案参数一并提供。只探测到 CLI 或仅通过 `--help` 不得报告“已切片”。

## Shell 命令对照（Bash / PowerShell）

下文所有 Bash 命令块在 Windows PowerShell（含 5.1）中按此表改写，语义不变。`PLUGIN` 是插件根目录绝对路径，由准备步骤设置一次。

| 用途 | Bash | PowerShell |
|---|---|---|
| 设置根目录 | `export PLUGIN="<path>"` | `$env:PLUGIN = "<path>"` |
| 引用根目录 | `"$PLUGIN/skills/..."` | `"${env:PLUGIN}/skills/..."` |
| 建目录并进入 | `mkdir -p ./3d-work && cd ./3d-work` | `New-Item -ItemType Directory -Force ./3d-work \| Out-Null; Set-Location ./3d-work` |
| 激活虚拟环境 | `source .venv/bin/activate` | `& .\.venv\Scripts\Activate.ps1` |
| 顺序执行 | `cmd1 && cmd2` | `cmd1; cmd2`（5.1 无 `&&`） |
| 续行 | 行尾 `\` | 写成一行，或用反引号 |
| 启动 GUI 应用 | `open -a "Creality Print" <path>` | `Start-Process "Creality Print" -ArgumentList "<path>"` |

PowerShell 下的建模、校验与交付命令（与 [sdf-modeling](../sdf-modeling/SKILL.md) 各 Bash 块逐条对应，仅变量写法与续行不同）：

```powershell
python "${env:PLUGIN}/skills/sdf-modeling/scripts/sdf_plate_legs.py" --outdir out
python "${env:PLUGIN}/skills/sdf-modeling/scripts/make_preview.py" out/plate_legs_riser.stl --spec out/plate_legs_riser.spec.json --dims
python "${env:PLUGIN}/skills/sdf-modeling/scripts/stl_to_3mf.py" out/plate_legs_riser.stl
python "${env:PLUGIN}/skills/sdf-modeling/scripts/mesh_validation.py" model.stl --out model.validation.json --expected-dims 100 60 20 --tolerance 0.5 --components 1
python "${env:PLUGIN}/skills/sdf-modeling/scripts/parts_to_3mf.py" out/side.stl out/shelf.stl --names side_outer,shelf --out out/plate_all_in_one.3mf
python "${env:PLUGIN}/skills/sdf-modeling/scripts/package_delivery.py" --out delivery.zip --validation out/plate_legs_riser.validation.json out/plate_legs_riser.stl out/plate_legs_riser.obj out/plate_legs_riser_preview.html out/plate_legs_riser.spec.json "${env:PLUGIN}/skills/sdf-modeling/scripts/sdf_plate_legs.py" "${env:PLUGIN}/skills/sdf-modeling/scripts/sdf_check.py" "${env:PLUGIN}/skills/sdf-modeling/scripts/mesh_validation.py" "${env:PLUGIN}/skills/sdf-modeling/scripts/mesh_io.py" "${env:PLUGIN}/requirements.txt"
python "${env:PLUGIN}/skills/sdf-modeling/scripts/colorize_3mf.py" out/plate_legs_riser.stl --colors "红,白" --out out/colored.3mf
python "${env:PLUGIN}/skills/sdf-modeling/scripts/colorize_3mf.py" out/plate_legs_riser.stl --auto --out out/colored_auto.3mf
python "${env:PLUGIN}/skills/sdf-modeling/scripts/make_preview.py" out/colored.3mf --out out/colored_preview.html
```

`Start-Process "Creality Print"` 依赖系统能按名称解析到程序；若未注册，先按实际安装路径替换程序名，或按规则 E 让用户自行在 GUI 中打开模型。命令是否可用仍须现场验证，对照表只解决语法差异，不证明能力存在。

## 规则 I · 能力缺口与安装选择

先根据用户必需项和本次实际路径判断缺口，不因一个无关工具缺失就要求安装。工具类别按 [工具类别与降级条件](../sdf-modeling/SKILL.md) 判断，不能把 sand3d / Blender 的存在当作 B-rep CAD 或 STEP 能力。

| 本次要求与缺口 | 处理方式 |
|---|---|
| 允许网格交付，现有工具可实现所需几何，并能满足关键尺寸与用途 | 说明替代路径和限制后继续；仅对未执行的工程或环境检查标 `unverified`，不把超差写成未验证 |
| STEP / B-rep 是必需项，或精密配合、特定工程特征无法由现有工具实现或有效校验 | 明确列出无法满足的必需项，停止依赖该能力的建模或正式交付步骤；可以继续独立的需求整理、诊断和源码准备，不声称任务已完整完成 |
| 仅缺 CLI，但存在可用且用户接受的 GUI 切片器 | 按规则 E 选择路径；未实际完成 GUI 切片时只提供步骤，标“未切片” |
| 没有能满足要求的切片器或设备接口 | 模型工作可独立继续，切片或设备联动步骤保持待办；不能假设 GUI 或服务必然存在 |

需要选择时，每次任务就相关缺口集中询问一次，明确列出缺失工具、该工具能补足的具体能力、不安装对本次交付的实际影响。可提供“自行安装后复检”“由专家代装（须用户明确同意）”或“接受明确限定的替代交付”；若用户已明确要求安装或替代方案，沿用，不重复询问。

用户不安装或未表态时，只继续不依赖缺失能力且符合现有授权的工作。不得以沉默视为接受降低必需项，不承诺“不安装也不影响本次任务”。变更必需格式、公差或功能必须获得用户明确选择。

**安装边界：禁止的是"未经用户明确同意的擅自安装"，不是"专家永远不能安装"。** 外部软件的默认处理是用户自行安装并等待其完成回复；但用户主动、明确要求代装时，专家可以代为安装。收到完成回复或代装结束后都要重新运行探测，再用版本输出、帮助或最小实际导出验证所需能力，仍不可用按上表处理，不假设安装成功。

**用户明确同意后代装外部软件，必须同时满足下列条件：**

1. **用户主动、明确地要求代装**。不得因"没装"就默认代装、不得把沉默当同意；询问时说明安装的软件、来源和大致影响，由用户点头后才执行。
2. **只从官方来源获取**：软件官网或其指向的官方发布页/包管理器官方条目。不使用第三方镜像、破解版或修改版；下载前说明将访问该地址。OrcaSlicer 官网为 `https://www.orcaslicer.com/`；Creality Print 仅走其官方渠道。
3. **执行边界**：只安装该软件本身及其常规依赖，不修改系统 Python、不覆盖用户已有配置、不改动其他软件。安装方式按当前 OS 选择（Windows 用官方安装包或 winget 等系统包管理器，macOS 用官方 dmg，Linux 按官方说明），命令与权限以本机实际环境为准。
4. **装完必须复检**：重新运行探测，用版本输出、`--help` 或一次最小实际导出验证 CLI 可用；仍不可用则按上表处理，不假设安装成功。
5. **可拒绝与可回退**：用户拒绝代装时按默认原则处理，切片或设备联动保持待办，模型工作照常交付；安装失败时如实报告，不反复重试也不假装成功。普通建模任务不因"缺软件"自动触发代装。

**"外部软件"不包括包依赖。** `pip`、`npm` 等包管理器安装的本包运行与交付必备依赖（如 `requirements.txt` 中的模块及脚本依赖）属于环境准备，不是本规则所指的外部软件：专家可以在隔离虚拟环境或项目本地按需安装，不必逐次按上面的代装询问流程。仍须优先隔离环境、说明将安装哪些依赖及其用途、不改动系统级 Python 或用户已有项目配置；安装后以实际导入或运行验证，失败如实报告。本包 Python 依赖按建模技能在隔离环境准备。

## 规则 E · 切片主动询问与路径二选一

模型已交付、用户确认外观后，**主动询问**是否需要帮忙切片，或只打开 Creality Print 查看模型；用户明确不需要时结束。用户要求切片后，**以二选一方式确认路径**，不要擅自默认：

- **A. 打开 Creality Print 图形界面**：专家打开软件并给出操作步骤，切片动作在软件内完成。
- **B. 使用 OrcaSlicer CLI 无界面切片**：由专家实际执行 CLI 切片。

用户已明确选定路径时沿用，不重复询问。

**A. Creality Print 图形界面（需 CFS 映射/多色时推荐）**
适用：需指定 CFS 盘位/颜色映射、多色，或用户更习惯 GUI。本路径只负责打开软件与指导，未实际完成切片时标记"未切片"。
流程：按当前 OS 启动 GUI 打开模型 → 指导用户选机型、料盘、支撑/Brim → 用户切片 → 在软件内打印，或把 G-code 交助手走局域网上传。启动命令按平台择一：`open -a "Creality Print" <模型路径>`（macOS）、`Start-Process "Creality Print" -ArgumentList "<模型路径>"`（Windows PowerShell，按名称解析失败时用实际安装路径）、`xdg-open <模型路径>`（Linux 桌面）。三条都只是启动示例，须现场验证该机是否安装及能否按此方式打开。
注意：CLI 能力按版本验证。部分版本（如 macOS 7.3.0）实测无命令行切片入口，`--help` 只启动 GUI，传 `--slice` 等参数报 `Invalid option`；遇到这种情况交付具体 GUI 操作步骤并标记"未切片"。

**B. OrcaSlicer CLI 无界面切片**
适用：单色、参数明确、追求全自动链路（切片 → 上传 → 打印）。用户选定本路径后，先按规则 I 探测 CLI 是否可用：可用则用 CLI 完成切片；未安装则按规则 I 的代装条件询问是否需要代为安装。
三个硬约束：① CLI 不继承档案父级设置，必须导出机器+工艺+耗材三份**完整**预设，且只用用户实际在用的预设；② 工艺档案的兼容机型必须写明目标机型，否则拒绝切片；③ **CFS 盘位映射需单独核实**——用内置档案切出的 G-code 默认料位未必指向目标盘，切片后必须核对 G-code 尾部 filament/nozzle 设置，对不上就退回 A。
官网：`https://www.orcaslicer.com/`。CLI 的实际可执行文件、参数、档案继承行为及兼容性以本机版本的帮助与官方文档核验，不假定固定命令名。

无论哪条路径：切片后核对机型/喷嘴/温度/材料再谈上传；上传不等于开始打印。

用户已选工具时沿用。Creality Print GUI 的启动命令按当前 OS 和实际安装路径选择，原 macOS 示例不能用于所有环境。CLI 的参数、档案继承行为及兼容性以实际版本帮助与官方文档核验；切片后结合完整档案、实际换料命令与料盘状态确认 CFS 映射，不能只凭文件尾部注释。只在实际切片完成后报告耗材和时间估计，并标明是切片估计。

## 规则 G · 设备能力现场核验

历史端口、固件对象、料槽命名和颜色码只作排查起点。需要现场适配时读取 [device-notes.md](references/device-notes.md)，以当前设备响应为准，不将某个机型或版本的观测写成通用协议。

## 设备发现与身份

- 只有任务包含局域网联动时才连接设备。优先使用用户提供或本会话已确认的地址。
- 用户不知道地址时，可在用户同意的本地网络范围内探测；先检测 OS 与接口，不固定 `en0` 或 `/24` 网段。
- 不将相同 hostname 或 G-code 文件列表哈希当作同一设备的证明。多候选时使用设备提供的唯一标识并请用户选择；没有唯一标识就保持歧义，不猜。
- 401/403 时停止并向用户报告访问受限，由用户决定是否及如何处理。缺少服务不等于需要开启开发者权限，不尝试绕过访问控制。

## 查询、上传与启动

先调用 `/printer/info` 获取 Klipper 状态，再单独查询 `/printer/objects/query?print_stats` 获取任务状态。`ready` 不代表打印机当前空闲。对象或字段缺失时保持未验证，不能默认 standby。

按 `/printer/objects/list` 发现固件可用对象，再验证料盘字段。`filament_rack`、`box`、颜色码与余量含义是部分固件的适配线索，不是所有设备的协议。

仅上传已经切片并核对过的 G-code，明确使用 `print=false`。启动前确认设备身份、任务状态、目标文件、材料、平台状态和用户明确启动意图；执行前说明将运动和加热。成功启动的结论必须有 API 响应或状态证据。普通模型生成不授权上传、删除文件或启动硬件。

使用 HTTP 请求时设连接/总超时，检查状态码和 JSON 错误，避免无限重试。仅对确认的本地地址按网络配置绕过代理，不将 `--noproxy '*'` 作为所有网络请求的全局规则。
