# 输出计划与验收

为本次完整最终回答声明呈现方式，同时列出实际正式附件及任务允许格式。内部临时 HTML、日志与检查报告不列为正式附件。需要比较、流程或重点分析可视化时使用 inline_html；只有简短事实、用户只要文字/禁止可视化、真实宿主报错时用 text_only 并说明原因。

```json
{"visualization":{"mode":"inline_html"},"allowedAttachmentFormats":[".docx"],"attachments":[{"path":"本次正式文件.docx"}],"allowHtmlAttachment":false}
```

HCP 原有 HTML 简报或用户明确要求 HTML 成品时，allowHtmlAttachment 可设为 true，并在 allowedAttachmentFormats 中列 .html。此开关不取消回答可视化要求。

`check_output.py --response final-response.md --plan output-plan.json --report output-check.json` 实际读取最终回答及附件存在性，调用 renderer 检查器；需要正文可视化而只有 HTML 文件链接、普通代码块或没有 renderer 时失败。它检查交付结构，不判断专业语义、视觉收益或页面实际显示，不能据其通过宣称模型行为已实测。
