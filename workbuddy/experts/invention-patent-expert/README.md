# 发明专利专家 · 知衡（invention-patent-expert）

面向中国国家知识产权局（CNIPA）的发明专利全流程专家：从技术交底到可递交的申请文件，再到审查意见答复与复审。

---

## 一、包结构

```text
invention-patent-expert/
├── .codebuddy-plugin/
│   └── plugin.json              # 专家配置（必填）
├── .mcp.json                    # 内置 MCP 兜底声明（Word 文书 / CAD 专利附图）
├── agents/
│   └── patent-agent.md          # Agent 定义（系统提示词）
├── avatars/
│   └── expert.jpg               # 头像（512×512 JPG，由 yaowei512.jpg 提供）
├── skills/
│   └── patent-invention-pro/    # 内嵌技能：发明专利撰写 SOP + 8 份参考 + 9 套模板
│       ├── SKILL.md
│       ├── references/          # 法规速查、检索方法、权利要求/说明书/制图/合规/流程/OA 答复
│       ├── templates/           # 交底书、检索报告、权利要求书、说明书、摘要、标记清单、材料清单、答复书、交付清单
│       └── scripts/             # new_patent_project.py（项目建档）
└── README.md
```

## 二、核心能力

| 能力 | 说明 |
|---|---|
| 客体与类型判定 | 是否技术方案、是否落入《专利法》第 25 条排除项；机械/电学/软件/化工/农业方法分类 |
| 专利检索与三性预判 | X/Y/A 分级、特征比对表、创造性"三步法"完整论证、授权概率评估 |
| 权利要求书撰写 | 分层架构（方法+装置+设备+介质）、最小必要技术特征、保护梯度设计、规避推演 |
| 说明书撰写 | 五部法、从属权利要求逐条展开（为 OA 答复预留修改空间）、效果数据对比表 |
| 专利附图 | AutoCAD / 中望 CAD / 浩辰 CAD 线条图、SolidWorks→DWG 转换流程、15 条出图自检 |
| Word 文书排版 | CNIPA 形式要求（页边距/字高/行距/页码/文件顺序），输出可递交 .docx |
| 合规风控 | 非正常申请八种情形（第 411 号公告）逐项筛查、《技术真实性确认函》 |
| 流程与费用 | 申请费/实审费/年费/费减、优先审查与保护中心快速预审、期限倒排与预警 |
| OA 答复 | 修改+陈述+证据三段式、三步法抗辩、复审与无效应对策略 |

## 三、依赖的 MCP / 连接器

召唤专家前，WorkBuddy 会引导完成连接。已在 `plugin.json` 的 `dependencies` 与 `.mcp.json` 中声明：

| 依赖 | 用途 | 前置条件 |
|---|---|---|
| `patent-office-word` | 生成/排版/导出说明书、权利要求书、摘要（.docx → PDF） | 本机已安装 `uv`（`uvx` 可用）。首次连接时会自动拉取 `office-word-mcp-server` |
| `patent-cad-drawing` | 驱动本机 CAD 绘制并导出专利附图 | ① 本机已安装并启动 AutoCAD / 中望 CAD / 浩辰 CAD；② 已部署 CAD-MCP 服务端；③ 连接时填写安装目录与 CAD 类型 |

两个连接器市场包位于本交付目录：`09_连接器·Word2019专利文书`、`10_连接器·CAD专利附图`。

> 未连接时专家仍可工作，但会退化为"生成 Markdown/脚本，由用户在本地 Word/CAD 中处理"，并在交付说明中标注。

## 四、使用示例

```
帮我写一件发明专利，从技术交底到可递交的申请文件
帮我做专利检索与新颖性、创造性预判
帮我答复这份审查意见通知书
帮我画这套脱粒滚筒的专利附图（主视/剖视/局部放大）
这份交底书够不够写专利？还缺什么？
帮我看看这个方案会不会被认定为非正常申请
```

## 五、上架前检查

- [x] `avatars/expert.jpg` 已放入（512×512，来自 yaowei512.jpg，73KB）
- [x] `plugin.json` 中 `author.email` = `94522845@qq.com`
- [ ] `displayDescription.zh` 字数在 40–50 字之间（当前 50 字，含标点）
- [ ] `quickPrompts` 第一条与 `defaultInitPrompt` 完全一致
- [ ] `tags` 恰好 3 个，`quickPrompts` 恰好 3 条
- [ ] `categoryId` 正确（11-SecurityCompliance 法务安全/知识产权合规）
- [ ] `.mcp.json` 中未硬编码任何真实密钥（CAD 目录由用户连接时填写）
- [ ] 已确认 `skills/patent-invention-pro` 完整（SKILL.md + references + templates）

## 六、头像规范（供制作参考）

| 项 | 要求 |
|---|---|
| 格式 | PNG（推荐）或 JPG |
| 尺寸 | 512×512 px 正方形 |
| 大小 | 单张 ≤500 KB |
| 风格 | 统一的漫画/插画风格，专业自然 |
| 内容 | 符合"资深专利代理师"角色定位：中年男性/中性形象、职业正装或商务休闲、手持图纸或卷宗、背景可含专利证书/工程图元素；不含任何商标、真实人物与违规内容 |
