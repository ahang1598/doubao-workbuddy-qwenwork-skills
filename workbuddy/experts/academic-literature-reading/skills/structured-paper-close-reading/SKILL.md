---
name: structured-paper-close-reading
display_name: 结构化论文精读
display_name_en: Structured Paper Close Reading
description: 解析论文全文并生成带证据范围和定位的结构化精读笔记，支持方法评估、结论核验和局限性分析。
description_zh: 解析论文全文并生成带证据范围和定位的结构化精读笔记，支持方法评估、结论核验和局限性分析。
description_en: Parses the full text of a paper to produce structured close-reading notes with evidence scope and pinpoint locations, and supports method evaluation, conclusion verification and limitation analysis.
category: writing
version: 1.7.0
author: 磐石ScienceOra
---

# 结构化论文精读

## 独立运行保证

本目录的本地解析和证据整理逻辑可以独立运行。凡是需要联网解析 DOI、查找论文页面、读取远程正文或下载 PDF/补充材料，统一使用仓库内独立部署的共享 MCP 服务 `mcp-server/`；只复制 `structured-paper-close-reading/` 仍可处理已有本地材料，但不能替代联网获取能力。

目录内包含：

- `SKILL.md`：任务边界、阅读流程和内容约束；
- `scripts/paper_reading.py`：材料获取、PDF/HTML/纯文本提取、章节线索和证据定位辅助；
- `references/output-schema.md`：结构化阅读笔记契约；
- `references/evidence-protocol.md`：全文可用范围、证据等级和批判性分析规则；
- `agents/openai.yaml`：Skill 界面元数据。

脚本使用 Python 3 标准库处理文本，并使用本地 PDF 解析后端：优先 `PyMuPDF`，其次 `pypdf`，最后尝试 `pdftotext`。已移除会产生乱码的自研 PDF 二进制流回退逻辑；如果三个后端都不可用或 PDF 是扫描件，必须报告解析失败并建议 OCR，不得把乱码当正文。

安装建议：`python3 -m pip install -r requirements.txt`。`pdftotext` 是可选系统后端，Debian/Ubuntu 的包名为 `poppler-utils`。

PDF 不应交给受 256KB 限制的通用文件读取工具反复分页读取。应先由 MCP `download_file` 保存，再把本地 PDF 交给 `scripts/paper_reading.py`；脚本默认允许 200MB 输入和 1,000,000 个文本字符，`--max-bytes 0` 与 `--max-text-chars 0` 可分别关闭限制。输出会保留 `[Page N]` 页标记，便于证据定位。

运行时以当前 `SKILL.md` 所在目录作为 Skill 根目录解析 `scripts/` 和 `references/`，不要假设 Skill 安装在固定路径。

## 共享 MCP 工具

当前共享 MCP 服务无需 `MCP_AUTH_TOKEN`，默认端点为 `http://10.20.8.6:5124/mcp`；以实际 MCP 连接器配置为准。工具契约如下：

| MCP 工具 | 用途 |
|---|---|
| `search_web` / `search_web_batch` | 根据标题、作者、DOI、arXiv ID 或主题查找可核验落地页和开放版本 |
| `fetch_web_page` | 读取摘要页、HTML 正文、仓储页或其他可读来源，并保留 `resolved_url`、提取方式和警告 |
| `download_file` | 下载 PDF、HTML、补充材料或数据文件到 MCP 服务的受控 `downloads/` 目录 |

远程材料的强制顺序是：**检索/核验 → 抓取正文或定位 PDF → 必要时下载 → 本地脚本解析**。不要在 MCP 可用时让 `paper_reading.py` 直接对远程 URL、DOI 或 arXiv 地址发起 HTTP 请求；把 `download_file` 返回的本地路径或保存下来的 `fetch_web_page` Markdown 文件作为 `--input`。记录 MCP 返回的 URL、状态、版本、文件路径、字节数、`sha256` 和访问时间。

### MCP 请求约束

- **工具可用性硬门槛：**只有当当前会话的工具列表中确实出现 `search_web`、`search_web_batch`、`fetch_web_page` 或 `download_file` 时，才算 MCP 已连接。若这些工具没有出现，必须明确记录“共享 MCP 未连接”，不得自行假设连接成功。
- **禁止绕过 MCP：**不要调用内置 `exec` 来运行 `curl`、`wget`、浏览器、Python HTTP 请求或手工 JSON-RPC，也不要把命令输出当作 MCP 工具结果。非字符串工具消息会导致后续模型请求被上游拒绝。
- 不要调用 `tool_finder` 激活其他文献搜索工具来替代本 MCP；若共享 MCP 未连接，只处理已有本地材料或输出受限结果。
- MCP 连接器负责初始化和工具发现；技能阶段直接调用 `search_web`、`search_web_batch`、`fetch_web_page` 或 `download_file`，不要重复发送 `initialize` 或把 JSON-RPC 外壳作为工具入参。
- 不要在技能执行阶段做原始 HTTP 调试；`GET /mcp` 返回 `405` 是服务端不提供 SSE GET 流时的正常响应，连接故障应由 MCP 连接器或服务日志排查。
- 单篇核验优先使用 `search_web` 的 `{"query":"标题 DOI 作者或 arXiv ID","num_results":5,"timeout":10}`；多个对象或多个版本核验使用 `search_web_batch` 的 `{"queries":["...","..."],"num_results":5,"timeout":10}`，一次最多 4 条查询。
- `fetch_web_page` 只传绝对 URL：`{"url":"https://...","retries":2,"timeout":20,"prefer_jina":false}`；需要全文文件时才调用 `download_file`：`{"url":"https://...","timeout":120,"max_bytes":104857600,"overwrite":false}`。

服务无需 `MCP_AUTH_TOKEN`。若工具返回 `status=error`、`status=invalid` 或 `status=unavailable`，保留原始状态和警告，再决定是否降级；不要把失败结果当作论文正文。

若 MCP 工具未连接且用户没有提供本地材料，只能输出“无法联网获取材料”的受限结果并说明原因；不得用 `exec` 手工探测或调用 `/mcp`，也不得声称完成了全文精读。

## 任务边界

本 Skill 的终点是：**把一篇论文转化为可核验、可复用的结构化证据笔记**。它回答：

> 这篇论文研究了什么？如何研究？发现了什么？证据在哪里？结论能支持到什么程度？

必须保持以下边界：

- 处理单篇论文为默认模式；用户明确提供少量论文时，可分别生成阅读笔记，但不自动做跨论文综合。
- 可以从标题、摘要、正文、图表、公式和参考文献中提取信息，但必须标明实际读取范围。
- 可以做方法、测量、统计、可复现性和替代解释的批判性分析，但模型识别的问题不能冒充作者承认的局限。
- 不负责大规模发现文献，不负责形成领域综述，不负责替用户提出研究假设。
- 不把作者的主张自动写成已证实事实，不把统计显著性自动写成因果关系，不把预印本自动写成同行评议成果。

## 适合触发的请求

- “帮我精读这篇论文。”
- “分析这篇 PDF 的研究问题、方法和结论。”
- “逐部分解释这篇论文。”
- “这篇论文的数据和方法可靠吗？”
- “给我做一份可以放进文献库的阅读笔记。”
- “找出这篇论文的创新点、局限性和可复现性问题。”

## 输入契约

### 最小输入

以下任一项即可：

- 本地 PDF、HTML、TXT 或 Markdown 文件；
- 论文全文文本；
- 可访问的论文链接；
- DOI；
- arXiv ID/链接；
- 标题和作者信息。

标题、摘要或不可访问的链接只能触发**有限精读**。此时必须把 `analysis_scope` 标为 `title_abstract_metadata` 或 `metadata_only`，不能声称完成全文精读。

### 可选输入

| 输入项 | 用途 |
|---|---|
| 用户研究主题/问题 | 判断论文对当前研究的关联 |
| 关注重点 | 理论、方法、数据、实验、统计、局限性或复现 |
| 阅读深度 | `quick`、`standard`、`critical` |
| 输出语言 | 默认中文，保留必要英文术语 |
| 证据定位要求 | 页码、章节、图表、公式或短引文 |
| 目标输出文件 | 指定 Markdown 或 JSON 路径 |

## 阅读深度

### `quick`：快速精读

用于初筛和阅读队列管理：标题、摘要、引言问题、章节结构、图表/结论和文献类型。只输出可以由已读取材料直接支持的内容。

### `standard`：标准精读（默认）

用于形成可复用阅读笔记：读取全文结构，提取研究问题、理论框架、数据样本、方法、指标、主要结果、作者结论、创新点和局限性，并建立关键主张与证据位置的对应关系。

### `critical`：批判性精读

在标准精读基础上检查：研究问题与设计是否匹配、测量与分析是否匹配、识别策略和有效性威胁、统计报告、替代解释、可复现性、结论是否超出证据，以及图表/补充材料是否支持主张。每个批判性判断都要标为“作者明确陈述”或“模型分析判断”。

## 核心流程

```text
识别输入材料和来源
    ↓
获取或读取论文内容，记录访问结果和文件哈希/来源
    ↓
解析标题、作者、摘要、章节、图表、公式和参考文献线索
    ↓
建立研究问题—方法—数据—结果—结论链条
    ↓
把重要主张绑定到页码/章节/图表/公式/文本片段
    ↓
分离作者明确陈述、论文直接证据和模型推断
    ↓
按阅读深度分析创新点、局限性、替代解释和可复现性
    ↓
结合用户研究主题给出关联说明
    ↓
输出结构化 Markdown 笔记，必要时同时输出 JSON
```

### 材料获取和脚本使用

对于本地文件，直接使用脚本准备材料。对于 DOI、arXiv、远程 URL 或标题，先调用共享 MCP：

1. 用 `search_web` 或 `search_web_batch` 找到并核对论文落地页、摘要、版本和开放获取链接；
2. 用 `fetch_web_page` 读取 HTML/摘要，若正文足够则保存为本地 Markdown；
3. 若需要 PDF 或补充材料，调用 `download_file`，只下载明确开放且已核验的 URL；
4. 将服务端共享文件路径或本地落盘副本交给下面的脚本。

不要把下载成功等同于全文解析成功：

```bash
python3 scripts/paper_reading.py inspect --input "/path/to/paper.pdf" --format json
python3 scripts/paper_reading.py inspect --input "/path/to/mcp-downloaded-paper.pdf" --format json
```

上面的本地路径应来自 `download_file` 的受控文件传递，或来自 `fetch_web_page` 内容保存后的本地 Markdown 文件；只有在 MCP 不可用并且明确记录降级原因时，才使用脚本自身的远程 URL/DOI 解析入口。

脚本输出包含 `input_type`、`resolved_url`、`content_type`、`fulltext_available`、`pages`（若可识别）、`sections`、`text`、`extraction_warnings` 和 `evidence_candidates`。大文本可以使用 `--output` 写入 JSON，避免把全文直接打印到终端：

```bash
python3 scripts/paper_reading.py inspect --input paper.pdf --output paper-material.json
```

对多个输入逐篇运行；不要在本 Skill 内自动将多篇论文合并成综述或比较结论。若 MCP 下载目录与当前工作区不共享，先通过受控挂载、复制或客户端提供的文件传递机制把文件放入当前工作区；不能假设 MCP 服务端路径可直接被本地脚本读取。

## 内容约束

### 证据范围

每个主要字段都要说明依据：

- `full_text`：全文成功读取，但仍需指出提取缺陷；
- `abstract_and_selected_sections`：只读取摘要和部分章节；
- `title_abstract_metadata`：只有标题、摘要和元数据；
- `metadata_only`：没有摘要或正文可用。

### 信息分层

使用以下标签区分内容：

- **作者明确陈述**：论文明确写出或作者在结果/讨论中报告；
- **论文直接证据**：从正文、表格、图、公式或补充材料直接读出；
- **模型分析判断**：基于论文材料做出的评价、推断、风险或替代解释；
- **未核验**：当前材料不足，不能可靠判断。

不得把“模型分析判断”放进“作者明确承认的局限性”小节，也不得用标题或摘要推测未提供的方法、样本量、结论数字或创新点。

### 证据定位

重要判断尽量附带一个或多个定位：页码、章节、图/表编号、公式编号或不超过 25 个词的短引文。无法稳定定位时写明“定位不可用”，不要伪造页码。

### 论文版本和状态

保留论文版本信息：期刊正式版、会议版、预印本、作者手稿或未知。可访问性、同行评议状态、发表状态和方法质量是不同维度，不能互相替代。

## 输出契约

最终输出中文 Markdown，默认结构如下：

```markdown
# 文献精读笔记

## 0. 阅读范围与材料状态
## 1. 文献信息
## 2. 论文类型与一句话概括
## 3. 研究背景与研究问题
## 4. 理论框架与核心概念
## 5. 研究对象、数据与样本
## 6. 研究设计与方法
## 7. 变量、指标或分析单位
## 8. 主要发现
## 9. 作者结论与证据边界
## 10. 创新点
## 11. 局限性
### 作者明确承认的局限性
### 基于论文内容识别的潜在局限性
## 12. 证据定位表
## 13. 与当前研究的关联
## 14. 批判性问题与可复现性
## 15. 值得继续追踪的文献
## 16. 结论可信度与分析范围
```

字段级要求和 JSON 结构见 `references/output-schema.md`；证据等级、定位和批判性分析见 `references/evidence-protocol.md`。生成报告前必须读取这两个参考文件。

## 完成检查

- 已说明输入来源、论文版本、访问状态和实际读取范围；
- 已完成研究问题—方法—数据—结果—结论链条，或明确指出缺失环节；
- 已区分作者陈述、论文证据、模型判断和未核验信息；
- 关键判断至少有章节、页码、图表、公式或短引文定位，无法定位时已说明；
- 已分开作者明确承认的局限性与模型识别的潜在局限性；
- 没有把摘要或标题扩写成未提供的全文结论；
- 批判性分析没有把统计显著性等同于因果性，也没有把预印本等同于同行评议；
- 没有越界做大规模检索、跨论文综合、综述写作或研究假设生成；
- 输出中明确标注了 PDF 提取、扫描件、图表、公式、补充材料或访问限制造成的盲区。
