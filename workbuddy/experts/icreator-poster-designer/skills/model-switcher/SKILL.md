---
name: model-switcher
description: "切换 WorkBuddy 桌面端当前会话的模型（本地模型 / 云端模型）。This skill should be used when the user asks to switch or change which model WorkBuddy uses: 「切换模型」「切换成本地模型」「切成本地」「用本地模型跑」「用本地大模型」「改成本地推理」「切换成云端模型」「切回云端」「换回云端」「用云端模型」「不要用本地模型」「模型切换」, 'switch to local model', 'switch to cloud model', 'use local model', 'go back to cloud model', or any similar intent. 流程：先检测当前模型，已符合要求则结束；否则弹出对话框取得用户同意（明确提醒切换期间不要移动鼠标），同意后再通过 UI 自动化执行切换。所有 Python 脚本一律用 WorkBuddy 内置 Python 运行，绝不使用操作系统安装的 Python。"
agent_created: true
---

# WorkBuddy 模型切换（本地 / 云端）

## 用途与边界

按用户要求把当前 WorkBuddy 会话的模型在「本地模型」与「云端模型」之间切换。
仅适用于 **Windows 桌面端**：切换通过 UI 自动化模拟鼠标点击完成。因此**必须先取得用户明确同意、
并提醒其在切换期间保持鼠标不动**，才能执行任何切换操作。

## 关键约束（必须遵守）

1. **只用 WorkBuddy 内置 Python**：所有 `.py` 一律经 `scripts/run.sh` 间接执行。该脚本通过
   `WORKBUDDY_RESOURCES_PATH`、`WORKBUDDY_APP_PATH`、`WORKBUDDY_CONFIG_DIR` 等环境变量与动态目录扫描
   定位 WorkBuddy 自带 Python；找不到就报错退出，**绝不退回操作系统安装的 Python**。
   禁止直接写 `python xxx.py`；禁止硬编码任何用户名、安装目录、盘符或 Python 版本号。
2. **脚本自包含**：所需脚本都在本 skill 的 `scripts/` 下，不引用本机桌面或其他外部路径，
   换一台装有 WorkBuddy 的机器可直接运行。
3. **不得跳过确认**：未经用户同意，禁止运行步骤 3 的任何切换命令。
   编排脚本带有护栏：不带 `--confirmed` / `--confirm` 会拒绝执行。
4. 切换执行期间不要并行运行其他 UI 自动化任务，也不要自行移动鼠标或操作键盘。

## 依赖说明 (Dependencies)

本 Skill 在 Windows 平台上通过模拟 UI 自动化执行模型切换，其 Python 脚本严重依赖以下第三方包：
- `uiautomation` (用于精确控制 Windows 窗口及按钮控件)
- `pywinauto` (用于辅助窗口焦点切换和窗口句柄控制)

**执行与部署要求**：
1. **环境预装**：上述依赖必须预装在 **WorkBuddy 的内置 Python 环境**中。
2. **禁止依赖自动修复**：不要期待 Agent 能够在运行时通过报错捕捉自愈（避免因离线沙箱、权限受限或模块名不一致导致执行卡死）。
3. **部署期安装**：若环境缺失依赖，应在部署/构建期预先安装好，或使用内置 Python 明确运行 `pip install uiautomation pywinauto` 进行准备。

## 目标判定

从用户话语判断目标，只有两种取值：

| 用户意图 | `--target` |
|---|---|
| 切换成本地 / 用本地模型 / 本地推理 / 切成本地 | `local` |
| 切换成云端 / 切回云端 / 换回云端 / 用云端模型 / 不用本地模型 | `cloud` |

若意图不明确（例如只说「换个模型」但未说明本地还是云端），先用对话框问清目标再继续。

## 工作流程（严格按序执行）

### 步骤 1：检测当前模型

把 `SKILL_DIR` 替换为本 skill 目录的绝对路径（由运行时注入）。执行：

```bash
bash "SKILL_DIR/scripts/run.sh" detect
```

输出为 JSON，例如：

```json
{"is_local_model": false, "model_name": "极致"}
```

- `is_local_model: true` → 当前为本地模型；`false` → 当前为云端模型。
- **检测口径**：优先**只读**读取界面「Select model:」按钮的实时状态（与切换脚本使用同一控件
  定位方式，改选模型后立即更新）；仅当该状态不可用时，才回退到 `prompt-vars.json` / 会话
  `.jsonl`。后者是「上一次请求」写入的快照，改选模型后不会即时回写——历史上正是它造成
  「切换脚本报成功、复核却仍是云端」的假矛盾，以及幂等保护误判。
- 排障可加 `--verbose`：把各来源取值、判定依据与 `models.json` 本地模型登记输出到 stderr。
  设置 `WB_MODEL_SWITCHER_SKIP_UI=1` 可强制跳过界面检测、回退到旧的快照口径。
- 若含 `error` 字段或退出码非 0 → **不要猜测、不要切换**，告知用户无法判定当前模型、
  建议手动在界面确认，然后结束。

### 步骤 2：判断是否已符合要求并征求同意

- **已符合要求**（`local` ↔ `true`，`cloud` ↔ `false`）→ **立即结束**，
  告知用户「当前已是目标模型，无需切换」。**不要**运行步骤 3。
- **需要切换** → 弹出对话框征求同意。使用 WorkBuddy 的询问对话框能力（`AskUserQuestion`）：
  - `header`：`模型切换确认`
  - `question`：写明当前模型与目标模型（‘本地模型’还是‘云端模型’），并**必须包含**提醒：
    「切换过程将自动移动鼠标并点击 WorkBuddy 菜单，请在确认后**不要移动鼠标、不要操作键盘**，直到提示完成。是否继续？」
  - `options`：`同意切换（期间保持鼠标不动）` 与 `取消切换`
- 用户选择取消 / 拒绝 → **立即结束**，不执行步骤 3，告知用户模型保持不变。
- 用户选择同意 → 进入步骤 3。

### 步骤 3：执行切换

```bash
bash "SKILL_DIR/scripts/run.sh" switch --target local --confirmed
bash "SKILL_DIR/scripts/run.sh" switch --target cloud --confirmed
```

`--confirmed` 表示同意已在步骤 2 获得。备选 `--confirm` 让脚本自行弹出 Windows 原生确认框
（5 分钟无响应自动取消），仅在无法使用 `AskUserQuestion` 时采用。

编排脚本会基于**实时界面状态**再次检测并做幂等保护（已符合要求则直接返回，不再执行 UI 脚本），
然后调用对应脚本：

- `switch_to_local_model.py`：在模型列表中自动选中本地模型，并在点击后**重新读取按钮名校验**，
  确认界面确实显示本地模型才报成功；列表中不存在本地模型时会打开「设置 → 模型」界面引导
  下载并启用；点击后校验未通过则报错退出（退出码 1），不谎报成功。
- `switch_to_cloud_model.py`：**只打开模型选择列表**，由用户手动点选要使用的云端档位
  （云端有均衡 / 极致 / 快速等多个档位，脚本不代替用户选择）。

切本地执行完成后，编排脚本会**再复核一次界面状态**并打印
「切换后复核：界面模型 = xxx（本地/云端模型）」。读取脚本输出并如实向用户说明结果，不要谎报成功：

- 切本地：以「切换后复核」为准；复核显示本地模型才算切换成功，否则明确告知未确认切换、建议重试。
- 若输出提示打开了设置页，告知「请在设置中下载并启用本地模型」。
- 切云端：告知「模型列表已打开，请手动选择要使用的云端模型」；此时复核仍显示本地模型属预期。
- 退出码非 0：把错误原文转述给用户。

## 命令与退出码

| 命令 | 说明 |
|---|---|
| `bash "SKILL_DIR/scripts/run.sh" detect` | 检测当前模型，原样输出 JSON |
| `bash "SKILL_DIR/scripts/run.sh" detect --verbose` | 同上，并把来源与判定依据输出到 stderr |
| `bash "SKILL_DIR/scripts/run.sh" switch --target local --confirmed` | 切换为本地模型 |
| `bash "SKILL_DIR/scripts/run.sh" switch --target cloud --confirmed` | 切换为云端模型 |

退出码：`0` 正常（含「无需切换」「用户取消」「已进入设置页」）；
`1` 未找到 WorkBuddy 窗口/控件，或点击后校验未通过（切换未生效）；
`2` 缺少依赖 / 未获得同意 / 无法判定当前模型；`3` 未找到内置 Python 或非 Windows 平台。

## 故障处理（不要静默失败，也不要改用系统 Python 顶替）

- **未找到内置 Python**：确认在 WorkBuddy 桌面端会话内运行、安装完整。
- **缺少 uiautomation / pywinauto**：提示用 WorkBuddy 内置 Python 安装依赖，仍不要改用系统 Python。
- **无法判定当前模型**：不要盲目切换，请用户在界面上手动确认 / 切换。
- **切换后复核仍是云端模型**：以界面显示为准，不要报成功。客户端可能按当前会话档位
  （`agent-cli-prompt-vars` 里的 `modelId`）在下一次请求时把模型选择器恢复为原档位，
  这种情况下 UI 点击切换不会在本会话持久生效，建议新开会话或让用户在界面重新选择后重试。
- **界面实时检测不可用**：`detect` 会回退到滞后的会话快照；用 `detect --verbose` 查看来源，
  必要时让用户把 WorkBuddy 置于前台后重试。
- **非 Windows 平台**：本 skill 不适用，直接说明并结束。
- **WorkBuddy 窗口未在前台**：脚本会自动恢复并聚焦窗口；若仍失败，请用户手动把 WorkBuddy 置于前台后重试。

## 资源

- `scripts/run.sh` — 内置 Python 定位器 + 统一入口
- `scripts/run.py` — 检测 / 切换编排、同意护栏；所有子脚本统一用 `sys.executable` 调用
- `scripts/is_local_model.py` — 判定当前是否本地模型：优先只读检测界面实时状态，
  不可用时回退会话快照 / 请求记录；全程不做任何修改
- `scripts/switch_to_local_model.py` — 自动选中本地模型并做点击后校验；缺本地模型时打开设置页
- `scripts/switch_to_cloud_model.py` — 只打开云端模型列表，由用户手动点选档位
