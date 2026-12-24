---
name: spec-flow
description: Spec-driven development workflow. Interactive phase-by-phase confirmation from proposal to implementation. Triggers include 'spec-flow', 'spec mode', 'need a plan', 'structured development', 'write a spec', 'feature spec', 'technical spec', '需求文档', '技术方案', '任务拆解', '规格驱动', '写个方案', '做个规划', '结构化开发', 'plan this feature', 'break this down', 'design doc'. Creates .spec-flow/ directory with proposal, requirements, design, and tasks.
argument-hint: "[feature description] [--fast] [--skip-design]"
---

# Spec-Flow - Structured Development Workflow

Structured workflow for complex feature development. Creates living documentation that guides implementation and serves as team reference.

## Core Principles

1. **One phase at a time** — Default to the current phase; do not generate substantive content for subsequent phases in advance
2. **Mandatory confirmation** — In default mode, after each phase STOP and wait for user confirmation
3. **User-driven progression** — Proceed on "continue"/"ok"/"next"/"继续"/"好", or an explicit request covering the next work
4. **Explicit override** — `--fast` or an explicit request for all specification documents authorizes generating them together, with a final review. An explicit request for Requirements/Design/Tasks authorizes that stage directly using available context; note unresolved upstream facts. These exceptions do not make bulk generation the default or authorize implementation

## Parameters

| 参数 | 说明 |
|------|------|
| `--fast` | 跳过逐阶段确认，一次性生成所有文档（最后整体确认） |
| `--skip-design` | 跳过 Design 阶段（简单功能，架构显而易见时） |

## Language Rule

**所有生成的 .md 文件必须使用中文。**
模板中的英文标题和示例只提供结构；生成文档须使用中文内容与标题，可保留
FR/NFR/AC/T 标识及技术名。模板占位值不得当成已确认业务事实。

## Interaction Rules

Load `references/interaction-rules.md` for detailed confirmation templates and prohibited behaviors.

---

## Five-Phase Workflow

Copy this checklist and check off items as you complete them:

### Spec-Flow Progress:

- [ ] **Phase 0: Initialize** ⚠️ REQUIRED
  - [ ] 0.1 Run `scripts/init-spec-flow.sh <feature-name>` or create `.spec-flow/active/<feature>/`
  - [ ] 0.2 Check if `.spec-flow/steering/` exists — if so, read for project context
  - [ ] 0.3 问自己：**这个功能的核心价值是什么？用一句话能说清吗？**
  - [ ] 0.4 初始化脚本创建的是模板骨架，不代表后续阶段已撰写、批准或完成；已有文件不得覆盖

- [ ] **Phase 1: Proposal** ⚠️ REQUIRED
  - [ ] 1.1 Create `.spec-flow/active/<feature>/proposal.md` using `templates/proposal.md.template`
  - [ ] 1.2 包含：Background, Goals, Non-Goals, Scope, Risks, Open Questions
  - [ ] 1.3 问自己：**有没有隐含的需求没写出来？**
  - [ ] 1.4 问自己：**Non-Goals 是否足够明确？能防止 scope creep 吗？**
  - [ ] 1.5 ⏸️ 确认节点 — 等待用户确认后继续

- [ ] **Phase 2: Requirements**
  - [ ] 2.1 Create `.spec-flow/active/<feature>/requirements.md` using `templates/requirements.md.template`
  - [ ] 2.2 Load `references/ears-format.md` — 使用 EARS 格式编写需求
  - [ ] 2.3 包含：FR-xxx 功能需求, NFR-xxx 非功能需求, AC-xxx 验收标准
  - [ ] 2.4 问自己：**每条需求都是可测试的吗？**
  - [ ] 2.5 问自己：**边界情况覆盖了吗？错误场景呢？**
  - [ ] 2.5a 每条FR/NFR记录触发/前置、行为、异常、关联AC与未决项；按实际需求检查持久化、幂等和未知状态，参考 `references/delivery-checks.md`
  - [ ] 2.6 ⏸️ 确认节点 — 等待用户确认后继续

- [ ] **Phase 3: Design**（除非 `--skip-design`）
  - [ ] 3.1 Create `.spec-flow/active/<feature>/design.md` using `templates/design.md.template`
  - [ ] 3.2 包含：Architecture (Mermaid), Components, API, Data Model, Error Handling
  - [ ] 3.3 问自己：**这个设计能满足所有 requirements 吗？逐条对照**
  - [ ] 3.4 问自己：**有没有更简单的方案？过度设计了吗？**
  - [ ] 3.4a 逐条映射FR/NFR→设计→AC；异步/外部调用定义真实持久化回执、版本冲突、重启和unknown/reconcile，不能靠页面关闭后仍运行的假设实现
  - [ ] 3.5 ⏸️ 确认节点 — 等待用户确认后继续

- [ ] **Phase 4: Tasks**
  - [ ] 4.1 Create `.spec-flow/active/<feature>/tasks.md` using `templates/tasks.md.template`
  - [ ] 4.2 Load `references/task-decomposition.md` — 遵循任务拆解规范
  - [ ] 4.3 每个任务保持可验证的小粒度，标注复杂度 Low/Medium/High；1-2 tool calls是拆解目标而非保证，过大时按实际工作拆分
  - [ ] 4.4 分组：Setup → Implementation → Testing → Documentation
  - [ ] 4.5 问自己：**任务之间的依赖关系对吗？有没有可以并行的？**
  - [ ] 4.5a 任务引用实际存在的需求与AC，按角色/人日/依赖核容量；规格与排期不代表已执行
  - [ ] 4.6 ⏸️ 确认节点 — 等待用户确认后继续

- [ ] **Phase 5: Implementation**
  - [ ] 5.1 Load `references/execution-modes.md` — 确认执行模式
  - [ ] 5.2 默认 Step Mode（逐任务确认），用户可切换 Batch/Phase Mode
  - [ ] 5.3 每个任务执行前：读 tasks.md → 检查依赖 → 读 design.md；`--skip-design`时读 requirements.md 中已明确的实现约束
  - [ ] 5.4 每个任务执行后：更新 tasks.md 状态（`- [ ]` → `- [x]`）
  - [ ] 5.5 全部完成后：归档到 `.spec-flow/archive/`
  - [ ] 5.6 只有实际完成且验证通过的任务标完成；异步已受理/状态未知不等于完成，未完成内容不归档

---

## Directory Structure

```
.spec-flow/
├── steering/           # 全局项目上下文（可选）
│   ├── constitution.md
│   ├── product.md
│   ├── tech.md
│   └── structure.md
├── active/             # 进行中
│   └── <feature>/
│       ├── proposal.md
│       ├── requirements.md
│       ├── design.md
│       └── tasks.md
└── archive/            # 已完成
```

## Steering Documents (Optional)

| Document | Purpose | Template |
|----------|---------|----------|
| `constitution.md` | 项目治理原则 | `templates/steering/constitution.md.template` |
| `product.md` | 产品愿景、目标用户 | `templates/steering/product.md.template` |
| `tech.md` | 技术栈、约束 | `templates/steering/tech.md.template` |
| `structure.md` | 代码组织、命名规范 | `templates/steering/structure.md.template` |

## Phase Transitions

| From | To | Condition |
|------|-----|-----------|
| Proposal | Requirements | Proposal approved, questions resolved |
| Requirements | Design | Requirements complete, testable |
| Requirements | Tasks | `--skip-design`, simple feature |
| Design | Tasks | Design approved |
| Tasks | Implementation | Tasks confirmed |
| Implementation | Done | All tasks complete → archive |

默认转移仍需相应阶段确认。用户已明确指定阶段或全部文档时按
[interaction-rules.md](references/interaction-rules.md) 使用授权范围，无须重复确认
同一交付；关键未决项仍需记录。`--fast`只跳过文档的中间确认，不自动实施。

## Script Checks

脚本在目标项目根目录运行；先查看 `--help`，并用实际路径替换示例。
`init-spec-flow.sh`保留已有文档及`.meta.json`，重跑不重置阶段。
完整中文规格可用 `python3 scripts/validate-spec-flow.py .spec-flow/active/<feature>/`
核结构；省略Design时加`--skip-design`。该脚本检查不等于业务验收或运行测试，
尚未撰写的模板骨架也不代表阶段通过。

## Compatibility

Works with any AI agent that supports Skills format: Claude Code, Blade, OpenClaw, Cursor, Windsurf, etc.
