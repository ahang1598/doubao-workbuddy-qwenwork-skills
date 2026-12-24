# 端到端工作流

1. 检查氚云 MCP 连接；连接不正常时停止氚云流程并引导用户排查。
2. 定位已确认的会议听记或接收用户提供的转写原文。
3. 记录来源 ID、会议时间、标题、分段信息、筛选条件、分页、排序、时区和去重逻辑。
4. 解析转写，按段落绑定证据，区分已确认、未提及和待确认信息。
5. **先读取目标表 Schema 的 `definition` 与 `writeInput`**，再按实际字段生成分析章节；不得沿用本文档或 rubric 中的示例章节名。
6. 生成跟进内容、竞品分析、商定下一步、BANT、需求解决度、沟通评分和沟通技巧建议（章节以 `definition` 为准，字段不存在则整节省略）。
7. 将完整跟进记录分析生成结构化 HTML，并先展示给用户；HTML 生成失败或内容不完整时阻断后续客户确认和写回。
8. HTML 展示区明确标注客户待确认状态、预计创建记录数、目标表、`submit=true` 和默认数据状态“已生效”。
9. 写回前先读取记忆中的客户信息表、跟进计划表、跟进记录表 Schema 和结构。
10. 若三张表任一缺失，依次调用 `h3yun_search_form_node` 查找表单，再调用 `h3yun_get_bizobject_schema` 获取结构，并将脱敏结构（含 `writeInput` 契约、`definition` 摘要、不可更新字段清单、选项字面量）保存到用户级豆包办公记忆文件 `~/.doubaowork/MEMORY.md`；不得写入项目级 MEMORY、项目资产或日期日志作为运行时替代。
11. 读取已确认的氚云客户数据，按客户 ID、完全名称或唯一公司+联系人匹配。
12. 在对话内展示客户确认，等待用户确认对应客户；歧义时不得写回。
13. 读取实时表结构并生成写回预览，执行重复检查。
14. 展示绑定预览批次和摘要指纹的写回对话内确认，默认标注 `submit=true`、数据状态为“已生效”，等待明确确认。
15. 用户确认后使用 `mcp__chuanyun__h3yun_create_bizobject` 创建氚云跟进记录，参数为 `{ schemaCode, submit, bizObject }`；默认 `submit=true`，只有用户明确要求草稿时才传 `submit=false`；未知状态先核验，不直接重放。
16. **一次性完整创建**：BANT 评估、需求解决度、沟通评分等字段创建后不可更新（update 返回 200213），必须在同一次 create 中写全，不得先建骨架再补字段。
17. **禁止在生产表试错（铁律）**：氚云是低代码生产库，任何写入都会触发下游流程产生级联脏数据，且已提交记录 API 不可删（200202）。字段格式存疑时只允许只读验证——查 `writeInput`/`definition`，或用 `queryBizObjects` 对现有合法记录做 `SELECT`；**绝不 create/update 任何测试记录**。拿不准就停下问用户，默认不写、不试。
18. 写后重新读取核验，输出数据来源、取数逻辑、分析逻辑和写回逻辑；若产生了无法删除的残留记录，必须在结论中明确列出记录 ID 并提示用户手工清理。

状态机：

```text
INIT → SOURCE_CONFIRMED → TRANSCRIPT_RETRIEVED → TRANSCRIPT_PARSED
→ SCHEMA_DEFINITION_LOADED
→ ANALYSIS_READY → HTML_READY → CUSTOMER_CANDIDATES_READY → CUSTOMER_CONFIRMED
→ H3YUN_CONNECTION_VERIFIED → FORM_SCHEMA_MEMORY_READY
→ STRUCTURE_VERIFIED → WRITE_PREVIEW_READY → WRITE_CONFIRMED
→ CREATING_WITH_h3yun_create_bizobject
→ VERIFIED / NOOP / FAILED / UNKNOWN / BLOCKED
```
