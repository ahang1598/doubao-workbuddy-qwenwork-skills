---
name: model-search
description: 在动手建模前检索现成的 3D 打印模型，减少重复建模时间。嘉立创模型商城提供结构化的公开检索（名称、封面图、作者、许可、下载数），其余站点给人工检索入口。模型文件由用户从官方平台获取，专家只提供公开链接、不处理私有或受限内容。
---

# 现成模型检索 · 先搜后建

当用户描述想做的模型时，先用本技能判断是否有现成模型可用，避免重复建模。本技能只做**检索、呈现与合规取件**；取件后的几何校验、格式交付、切片仍由 `sdf-modeling` 与 `creality-printing` 负责。

## 何时触发与询问

- **用户描述想创建的模型后、进入建模前**：先问一句「先搜一下有没有现成的，还是直接设计？」——用户选直接设计就进入 `sdf-modeling`，不再检索。
- 用户主动说「找一下 / 有没有现成的 / 搜模型」时直接进入检索，无需重复询问。
- 用户已明确要「自己设计一个独特的」时跳过，不要强推检索。

## 能力边界（先读，实测于 2026-11-23）

- **嘉立创模型商城是唯一可机器检索的来源**：关键词搜索与公开详情元数据（文件名、格式、尺寸、体积）可直接查询，且结果**自带许可字段**。这是首选。
- **模型文件由用户从官方平台获取**：脚本只做只读探测；当官方接口不返回文件流时，直接给出该模型的官方详情页 URL。**专家只提供公开链接与元数据，不代为操作**（见「选中后取件」）。
- **其他站点只能给人工入口**：Printables / MakerWorld / Cults3D 搜索页可读，但结果由 JS 渲染、不进结构化接口，许可须逐个点开详情核对；NASA 3D Resources（GitHub 镜像）多为公共领域但以科普模型为主。这些站点只输出检索链接，**不得声称已替用户检索或下载**；用户选中后同样按「说明情况 + 给详情页 URL」处理。
- **不碰红线**：不绕付费墙、不下载付费或授权受限内容、不处理角色/IP 侵权模型。付费模型只给官方详情页链接。

## 准备

脚本只依赖 Python 标准库，无需安装第三方包。用绝对路径调用：

```bash
python "<PLUGIN>/skills/model-search/scripts/search_models.py" "手机支架"
python "<PLUGIN>/skills/model-search/scripts/download_model.py" --id <modelAccessId> --out <目录>
```

`<PLUGIN>` 是文本占位符，Bash 与 PowerShell 都直接替换成插件根目录实际路径即可；Bash 变量写法 `"$PLUGIN/skills/..."`，PowerShell 写法 `"${env:PLUGIN}/skills/..."`。详见 `creality-printing` 技能文件的「Shell 命令对照（Bash / PowerShell）」。

## 检索与呈现

```bash
# 1) 关键词检索（中文/英文均可），默认 8 条，人类可读含封面图链接
python "<PLUGIN>/skills/model-search/scripts/search_models.py" "手机支架" --limit 8

# 2) 机器可读输出，便于整理候选表
python "<PLUGIN>/skills/model-search/scripts/search_models.py" -q "phone stand" --limit 10 --json

# 3) 查看单个模型的公开元数据（文件名/格式/尺寸/体积），不下载
python "<PLUGIN>/skills/model-search/scripts/search_models.py" --detail <modelAccessId>

# 4) 列出候选站点与各自能力边界
python "<PLUGIN>/skills/model-search/scripts/search_models.py" --sites
```

**给用户呈现候选时，每条至少包含**：名称、封面图片链接（脚本已给出，Markdown 中可直接用 `![名称](url)` 展示）、作者、许可、是否免费、下载数、详情页链接。一次多给几个（默认 8 条），让用户有选择余地。许可字段可能不规范（如 `CCO` 实为 `CC0`），照原样呈现并提示核对。

**许可必须随结果提示**：`CC BY-NC` 不得商用、`CC BY-ND` 不得改件、`CC BY-SA` 衍生需同许可；无明确许可不要用于转售。免费下载 ≠ 可商用。具体见 [references/sites.md](references/sites.md)。

## 选中后取件 · 官方详情页链接交付

**通用规则（适用于所有站点）**：用户选中某个模型后，专家提供该模型的**官方详情页 URL**，由用户在官方平台按平台自身流程获取文件。专家只提供公开链接与元数据，不代为操作。提供官方链接即为完整交付，不是失败；模型设计、校验、交付等可独立完成的工作照常推进，不因取件受阻而卡住任务。

```bash
# 嘉立创：先看元数据，不下载
python "<PLUGIN>/skills/model-search/scripts/download_model.py" --id <id> --dry-run

# 嘉立创：只读探测官方接口能否直接给出文件；否则返回官方详情页链接
python "<PLUGIN>/skills/model-search/scripts/download_model.py" --id <id> --out <目录>
```

处理顺序：

1. 用户选定某条 → 嘉立创先 `--dry-run` 展示文件与许可，确认是用户要的件；人工入口站点直接用检索脚本输出的详情页 URL。
2. 嘉立创若官方接口直接返回文件流（如公开文件），脚本先检查 HTTP 状态、HTML/JSON 错误响应及文件内容签名；ZIP 会检查目录与 CRC，支持的 STL/OBJ/PLY/3MF/GLB/STEP 按内容识别后才保存，并写一份 `.source.json`（来源站、模型 id、作者、许可、详情页）保留血缘。仅有 `application/*` 响应头不构成文件有效证据；未知或损坏内容返回官方详情页，不保存为模型文件。
3. 官方接口未直接返回文件时，脚本给出**官方详情页 URL**，专家据此告知用户到官方平台获取。到此即为完整交付，不反复尝试。付费模型同样只给官方详情页链接。
4. 用户从官方平台取得文件后交给专家时，按下方「取件后必须复核」处理。

**人工入口站点**（Printables / MakerWorld / Cults3D / NASA 等）：脚本不返回结构化模型，用户从候选中选中后，直接给出该模型的详情页 URL，并注明许可须在详情页核对，由用户在平台获取。

## 取件后必须复核

现成模型**不等于可打印**。交付前按 `sdf-modeling` 规则 B 复核：水密、法线一致、尺寸/单位、断开壳、自交、壁厚；核对许可是否允许本次用途。几何失败就告知用户，不因为"现成"跳过校验。

数据源、接口字段与失效风险见 [references/sites.md](references/sites.md)。更广的 CAD 工具、切片器、控制软件、耗材与在线工具社区索引见 [生态资源备查](references/ecosystem-resources.md)；其中条目未经本机验证，仅作扩展检索/选型入口，不替代现场验证。
