---
name: answer-interactive-visualization
description: 在回答正文中用 HTML renderer 展示比较、条件、流程、关系与数据；静态优先，按需交互。附件格式由父任务决定，不把回答可视化变成 HTML 下载文件。
metadata:
  version: 1.1.1-inline-renderer.20261112
---

# 回答正文 HTML 可视化

本能力负责回答中的可视化区块。先给关键结论、重点判断与动作，再用同一份已核事实展示有用的比较、条件、步骤或关系。静态 HTML/CSS 是默认选择，交互仅在有助于理解或探索时增加。不补造数据，不靠颜色单独表达判断。

## 豆包正文渲染协议

静态与交互任务都先读取[HTML 模式](references/mode-html-svg.md)。这一步不以“需要交互”为前提。

豆包最终回答使用下面的原生围栏承载实际可视化，不能用普通 html 代码块、文件卡片或下载链接替代：

````text
关键结论、重点判断与动作的简短文字。

```html type="renderer"
<html style="margin:0;padding:0;">
<meta charset="utf-8">
<title>本次比较或流程的具体标题</title>
<div style="width:100%;box-sizing:border-box;">这里必须替换为本次真实完整的可视化内容。</div>
</html>
```
````

最终内容不能保留上述占位句。使用内联 CSS，自然撑高，比较维度、尺度、条件、顺序和引用与正文一致；初始画面就能读到核心判断。不要把所有段落换成同形卡片，也不为简单事实凑界面。公式/脚本需要时再读[脚本规则](references/renderer-stability-math.md)，拖拽/播放时读[交互规则](references/renderer-interaction-geometry.md)。

## 正式附件边界

父任务决定附件类型和数量。Word、PPT、Excel、PDF、指定行业模板与既有文书保持其原格式、结构和可编辑性；其所需图表继续在该格式内完成。回答 renderer 不替代这些附件，也不因用户没指定文件后缀就默认生成 HTML 附件。用户明确要 HTML 成品或父任务原有 HCP HTML 简报时，保留该 HTML 正式成品；这与回答正文 renderer 分别处理。

生成的临时 HTML 仅供内部检查，不调用 present_files 发布为额外附件，不在最终回答增加其下载链接。只有真正的宿主错误或用户明确禁止可视化时才保留文字降级，并如实说明；不能先假定豆包不支持 renderer 而跳过生成。

## 输出验收

将最终回答完整写为 final-response.md。需要可视化的任务执行 `python3 scripts/check_renderer.py final-response.md --format renderer`，该模式缺少 renderer 会失败，不能改用允许零区块的 chat 模式通过检查。

同时执行 `python3 scripts/check_output.py --response final-response.md --plan output-plan.json --report output-check.json`。计划分别声明回答采用 inline_html 或 text_only、正式附件路径与允许格式；text_only 说明真实原因。计划及检查报告留在工作区。读取[输出计划与验收](references/output-plan.md)确定参数。

核验最终回答中确有完整 renderer、可视化内容有用、原附件格式保持，分别记录源码校验和实际宿主显示状态。语法通过不代表模型行为或画面已实测。不要发送时重新改写已核验的 HTML。

API、连接器与官方 CLI 优先；浏览器操作仍遵守本次任务授权，不因验证扩大权限。

## 引用展示

- 聊天回答默认在所支持的句子或表格单元格旁使用原生引用角标；豆包宿主支持时用 `RichMediaReference`，具体格式与可用来源以当前宿主合同为准。同一来源复用其真实标识，在各关键主张旁重复显示角标，不用“同上”代替；不因冒号、表格或工具名称而一律改成长标题链接。
- 表格引用须对应到具体行、列或记录，不能把全部角标孤立堆在回答末尾。宿主不能稳定展示表格内角标时，紧接表格按“证号/产品名＋所支持字段＋来源角标”逐项给简短依据；不要用一个复核入口旁的角标组代替各项证据。成稿时检查每项关键结论能就近找到它的来源。
- 已有角标时，不再重复展开“参考资料/来源链接”清单、完整标题链接或裸 URL。标题、日期、定位信息保留在来源映射中；用户所问的论文题录、法规名称等业务内容仍正常展示。
- 宿主未提供原生引用能力或该来源不能绑定时，用紧邻结论的短数字链接降级，链接文字只用编号、目标为真实来源 URL。普通工具 JSON 的 `citations`、记录 ID 或自写上标不等于宿主引用标识；不得编造组件、标识或链接，也不为取得角标重复检索已经充分核实的事实。
- Word、飞书、Excel、PPT 和导出文件按载体保留可点击编号及必要参考文献，不嵌入聊天组件；最终聊天只概括结果并给真实产物入口。用户明确要求来源清单、完整题录或原始 URL 时按要求展开；下载、导航、办理入口等行动链接保留简短有意义的标题。
