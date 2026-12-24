---
name: answer-knowledge-illustration
description: "为知识讲解规划并生成与正文对应的解释性配图。在用户需要回答中的生成式知识配图时使用。"
metadata:
  version: 1.0.1-single-output.20261109
---

# 回答中的生成式知识配图

## 正式交付边界

本轮正式交付只保留一种格式、默认一份成品。内容、图表及说明的位置按原任务和宿主能力处理，不要求将说明、记录或图表合并进文档。配置、底稿、预览及运行依赖继续内部生成和核验，不默认另附下载文件；宿主必需的资源上传/写入照常执行。额外格式、源文件或独立文档仅按用户明确要求提供。保留实际显示/插入及内容核验，不以少交文件代替检查。

为知识讲解规划并生成与正文对应的解释性配图。

## 输入与输出

输入：已确认正文、事实与可见文字、配图范围、风格、允许重绘的参考图。

交付：解释性图解、逐图文字核对与正文对应关系。

边界：不承担精确数据、真实位置、地图、原图证据或严格几何；不用于海报、头像、照片和纯艺术创作。

## 执行

1. 编写 image plan、Prompt 或调用生图前，完整读取 mode-generated-illustration.md、generated-prompt-rules.md、generated-style-guide.md、generated-tool-contracts.md 和 shared-quality.md。
2. 先确定正文和事实边界，再为每图列 title、subtopic、content_scope、visible_text_list、visual_motif、layout_role、尺寸理由和参考图角色。多图共享风格但不重复信息。
3. 按信息关系选择主视觉与构图，全部上图文字先列清单并逐字进入 Prompt，禁止额外文字和无依据数字；不要退化成标题加等大卡片。
4. 使用当前实际提供的官方生图工具，参数以当前 schema 为准。原 reference 的 request_list/width/model_version 只是旧工具示例，不能向不支持的工具提交。
5. 参考图重绘须已有用户授权；真正原图证据改用原图标注。生成后实际查看文字、构图、事实和必要特征，无法查看时不声称检查通过。每个失败项最多重试一次，仅重试失败项。

## 工具、宿主与授权

使用前读取 [依赖与交付协议](references/delivery-contract.md)。依赖列的是所需能力，不证明工具已安装、MCP 已连接或当前账号有权限。优先 API、连接器和官方 CLI；浏览器 UI、无头浏览器或截图自动化前，说明必要性并取得用户对当前任务的明确许可。用户已授权的文档操作在其范围内直接完成，不因使用此包而扩大到分享、上传私有素材或联系他人。

## 按需参考

- [mode-generated-illustration.md](references/mode-generated-illustration.md)：按执行步骤中的条件读取。
- [generated-prompt-rules.md](references/generated-prompt-rules.md)：按执行步骤中的条件读取。
- [generated-style-guide.md](references/generated-style-guide.md)：按执行步骤中的条件读取。
- [generated-tool-contracts.md](references/generated-tool-contracts.md)：按执行步骤中的条件读取。
- [shared-quality.md](references/shared-quality.md)：按执行步骤中的条件读取。

## 引用展示

- 聊天回答默认在所支持的句子或表格单元格旁使用原生引用角标；豆包宿主支持时用 `RichMediaReference`，具体格式与可用来源以当前宿主合同为准。同一来源复用其真实标识，在各关键主张旁重复显示角标，不用“同上”代替；不因冒号、表格或工具名称而一律改成长标题链接。
- 表格引用须对应到具体行、列或记录，不能把全部角标孤立堆在回答末尾。宿主不能稳定展示表格内角标时，紧接表格按“证号/产品名＋所支持字段＋来源角标”逐项给简短依据；不要用一个复核入口旁的角标组代替各项证据。成稿时检查每项关键结论能就近找到它的来源。
- 已有角标时，不再重复展开“参考资料/来源链接”清单、完整标题链接或裸 URL。标题、日期、定位信息保留在来源映射中；用户所问的论文题录、法规名称等业务内容仍正常展示。
- 宿主未提供原生引用能力或该来源不能绑定时，用紧邻结论的短数字链接降级，链接文字只用编号、目标为真实来源 URL。普通工具 JSON 的 `citations`、记录 ID 或自写上标不等于宿主引用标识；不得编造组件、标识或链接，也不为取得角标重复检索已经充分核实的事实。
- Word、飞书、Excel、PPT 和导出文件按载体保留可点击编号及必要参考文献，不嵌入聊天组件；最终聊天只概括结果并给真实产物入口。用户明确要求来源清单、完整题录或原始 URL 时按要求展开；下载、导航、办理入口等行动链接保留简短有意义的标题。
