# 交互规则

默认逐阶段推进并在阶段完成后确认；不默认一次生成全部文档。
用户显式请求某阶段时直接完成该阶段，使用已有上游材料并列未决项；
显式请求全部规格文档视为`--fast`范围覆盖。只要求规格不授权实施。
已有明确的交付或执行模式授权无需再次确认。

## 确认模板

默认逐阶段模式下，每个阶段完成后使用此格式请求确认（内容用中文）：

```
📋 **[阶段名称]已完成**

已创建 `.spec-flow/active/<feature>/<file>.md`，包含：
- [核心内容]

**请审阅**：
1. [关键审阅点]
2. [关键审阅点]

✅ 回复“继续”进入下一阶段
✏️ 有需要修改的内容请指出
```

## 用户确认信号

以下表达视为确认：
- "continue", "ok", "next", "looks good", "lgtm"
- "继续", "好", "下一步", "没问题", "可以"

## ❌ 禁止行为

| 禁止 | 原因 |
|------|------|
| 默认一次生成多个阶段的正文 | 用户无法逐步审查；显式fast/全部文档请求除外 |
| 未经确认自动进入下一阶段 | 违反 phase-by-phase 原则 |
| 默认同一回复撰写 proposal + requirements | 跳过了确认节点；初始化模板骨架不视为完成正文 |
| 假设用户想跳过确认 | 必须用户明确请求 fast mode |

## ✅ 正确流程

```
User: I want to implement user authentication
AI: [Creates only proposal.md] + confirmation prompt

User: continue
AI: [Creates only requirements.md] + confirmation prompt

User: looks good, next
AI: [Creates only design.md] + confirmation prompt

User: continue
AI: [Creates only tasks.md] + confirmation prompt
```

## Fast Mode

仅当用户明确请求时启用（`--fast` 或说 "generate all at once"）：
- 一次性生成所有文档
- 最后整体确认
- 不自动进入实施；实施继续遵循 Step/Batch/Phase 模式及已有授权
- 指定某阶段只覆盖该阶段，不默认把所有其他文档补齐

## 续写与版本

先读`.spec-flow/active/<feature>/`现有文档、`.meta.json`及steering；
区分缺文件、模板占位、草稿、已确认和运行失败。按真实进度更新状态，
不因重新初始化或会话恢复而覆盖旧内容、重置阶段或把模板标成批准。
新的范围/输入版本影响已有需求、设计或任务时，更新引用并记录待复核项。
