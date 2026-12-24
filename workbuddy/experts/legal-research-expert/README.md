# Legal Research Expert

基于法律研究 Skill，擅长中国法法律问题研究、法条检索、案例分析与可追溯来源的法律研究报告生成。

## 类型

Agent 型（单个 AI 专家）

## 功能

法律研究专家围绕用户提出的法律问题，产出具有可追溯来源的法律研究报告或法律检索成果。全部工作流程由内置的 `legal-research-skill`（v6.1.4）驱动，只运行完整研究流程，不提供对话内简易咨询。

### 核心能力

1. **法律问题研究与语义理解**：将日常语言转化为法律语言，完成问题分型（纯法律问题／事实争议／混合研究）、概念辨析、法律关系与请求权基础分析、争点形成，产出最小充分的待检索问题集。覆盖中国法各领域，含民法典、个人信息保护法、劳动法、公司法、刑法等。
2. **法条检索与规范研究**：通过能力探测中标记 `verified` 的法律数据库 MCP 检索法律、行政法规、司法解释，完成候选规范的真实性、版本、效力、时间、地域、主体、事项与冲突核验，只让通过核验的规范进入论证节点与证据台账。
3. **案例分析与裁判规则提炼**：按确认的案例研究强度（精简／标准／深度）逐问题检索案例，完成去重、机械初筛、五维评分、裁判状态核验与法院观点原文提取；正向与反向案例采用相同标准评价，按论证需要选用进入报告的案例，并如实披露重要反向观点和适用限制。
4. **可追溯来源的研究报告生成**：以 P-F-C（前提—事实—结论）论证框架组织报告，所有结论均可回溯至证据台账中的法条原文与裁判文书，经过程文件校验、报告增强与 lint 检查等机器校验后交付 Markdown，并按需导出 HTML／PDF／DOCX。

### 工作流程（状态机）

| 状态 | 工作内容 | 退出条件 |
|---|---|---|
| `INTAKE` | 理解问题、确认卡前预检索、法律数据库 MCP 发现与能力探测 | 输出确认卡并硬停止 |
| `CONFIRMED` | 研究基础准备（复用或补足预检索）、正式规范检索、案例检索、证据准入 | 五份过程文件按实际研究进度完整 |
| `DRAFT` | P-F-C 论证、Markdown 起草、过程文件与报告校验 | 保存 Markdown 并硬停止 |
| `REVISION_REQUESTED` | 理解补充要求并确定归属 | 输出补充检索确认卡并硬停止 |
| `REVISION_CONFIRMED` | 定向补充检索、更新论证节点与 Markdown | 保存新版本 Markdown 并硬停止 |
| `REVIEWED` | 从已审阅 Markdown 导出 | HTML 已生成并完成校验；PDF 能力检查通过时同步生成 PDF；用户要求 DOCX 时同步生成 DOCX |

### MCP 依赖

专家运行时依赖法律数据库 MCP（不在专家包内，需使用者自行连接，可任选其一或多个）。可连接来源包括：华宇元典（yuandian-mcp）、北大法宝（pkulaw）、威科先行（wk-workbuddy）、法智（fazhi-law）、法研（fyopen-lawsearch）、企查查法律数据（qcc-legal）等。

各来源实际可用的法规／案例检索与原文获取能力**以本轮能力探测结果为准**：正式检索前，专家从当前会话实际暴露的工具中探测所需能力，单个或多个来源的 `verified` 能力组合覆盖本轮需求即可开始；未覆盖时正式检索保持锁定，确认卡会提示连接或指定 MCP。

## 使用示例

- 我想研究一个法律问题，请帮我检索法条和案例并生成可追溯来源的法律研究报告
- 检索相关法条和案例
- 分析这个案例的裁判规则

## 头像

头像已自动生成在 `avatars/` 目录下。如需替换为自定义头像，要求：
- 格式：PNG（推荐）或 JPG
- 尺寸：512×512 px
- 大小：单张不超过 500KB

## 安装

将专家包解压到 WorkBuddy 专家目录（默认 `~/.workbuddy/plugins/marketplaces/my-experts/plugins/`，可由 `WORKBUDDY_CONFIG_DIR` 环境变量覆盖），保持目录名为 `legal-research-expert`。

如需手动注册，可运行 WorkBuddy 内置 expert-manager skill 目录下的官方脚本（路径以本机 WorkBuddy 安装为准）：

```bash
python3 <expert-manager skill 目录>/scripts/validate_expert.py \
  ~/.workbuddy/plugins/marketplaces/my-experts/plugins/legal-research-expert
python3 <expert-manager skill 目录>/scripts/register_expert.py \
  ~/.workbuddy/plugins/marketplaces/my-experts/plugins/legal-research-expert
```

完成后在 WorkBuddy【专家中心-我的专家】中即可看到并启用该专家。
