# 按当前任务选择正文呈现

先给本次关键结论和必要动作。可视化由用户当前指令、问题范围及表达需要决定，加载本Skill本身不构成生成图示的理由。

- 当前问题与入排/招募或统计计划无关时，不调用相应子Skill，也不因已读取其内容而追加对应章节或图示。
- 只涉及其中一个专业域，仅处理该域；局部问题只覆盖实际影响，不自动展开六项研究或完整SAP，更不固定输出六张图或两部分图。
- 用户要求纯文字、仅条款、仅代码、简短答复或禁止图示时按其要求；纯文字是正常交付选择，不算遗漏可视化。
- 简单事实、局部措辞和文字即可直接回答的问题不为画图扩写。用户明确要求图示，或本次实际比较、条件、流程、关系/重点分析需要图示帮助理解时，才选择inline_html。

选择inline_html后，将完整HTML实际放在最终回答的原生围栏中：

````text
本次关键判断和动作。

```html type="renderer"
<html style="margin:0;padding:0;"><meta charset="utf-8"><title>实际分析主题</title><div style="width:100%;box-sizing:border-box;">本次有证据支持的可视化</div></html>
```
````

示例内容需替换成真实结果。静态HTML/CSS优先，交互仅在有理解收益时加入；来源、分母、时间、边界、方向和假设与正文一致，自然撑高、可换行，不只靠颜色。已需要图示但没有可靠数量时，可以画有依据的条件/证据流程，不能虚构漏斗比例、柱高或地图热度。入排筛损、地区/月份、预测/容量、权衡，以及统计目标、事件数据流、敏感性、检验路径只是选项，不是固定交付模块。

## 按实际选择验收

先确定呈现模式，再声明output-plan.json。选择可视化且实际无附件时可用：
```json
{"visualization":{"mode":"inline_html"},"allowedAttachmentFormats":[],"attachments":[],"allowHtmlAttachment":false}
```
纯文字则设`mode: text_only`，按实际指令/内容使用检查器支持的`user_text_only/user_prohibits/simple_fact`等原因并填具体detail；真实宿主显示失败使用`host_render_error`并说明事实。不得为了通过检查捏造原因或事后把已选择可视化的未完成任务改成纯文字。

两种模式均可运行 `python3 scripts/check_output.py --response final-response.md --plan output-plan.json --report output-check.json`。仅在已选择inline_html时再运行 `python3 scripts/check_renderer.py final-response.md --format renderer`；此时只有HTML链接、普通代码块或没有renderer应失败。纯文字任务不运行强制renderer检查，不因没有图判未完成。源码通过不代表专业含义、画面或实际宿主显示已验证。

正式Word/PPT/Excel/PDF、模板及其必要图表按用户原要求完成；正文图示不能替代文件图表，也不追加HTML附件或改变交付数量。用户明确指定HTML成品时按任务保留。内部HTML和检查报告不默认交付。
