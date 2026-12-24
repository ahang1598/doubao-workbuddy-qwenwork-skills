# CHANGELOG

## 2026-12-10 引用修复

- `meta/dependencies.md`：上游证据清单技能改为包内真实名称 `civil-litigation-evidence-list-generation`；`claim_list_gen`、`case-brief-cite` 在本专家包内没有对应技能，按不可用处理并写明替代来源。

## v2.0.0 - 2026-07-28

### 本次优化重点

从旧版 v1.x 模型全面重构至 v2.0 单包扁平标准，同时对齐 SSOT §17 全部核心契约。

### 核心变更

#### 1. 结构合规化（P0 阻断级修复）

- SKILL.md 从 645 行重构为六模块结构（≤300行），遵循 §17.27 章节白名单
- 新建 `references/` 四子文件（input-spec/output-spec/legal-references/workflow-detail）+ risk-framework.md
- 新建 `meta/manifest.json`（9必填+5扩展字段）
- 新建 `.version` 单一事实源（§17.9.2）
- frontmatter description 改写为三段式路由契约（§17.2.1）
- 新增 SOFT_DEGRADED C+D+G 最小骨架
- 新增 drafting_paradigm: lawyer_draft 声明（§17.28）
- 事实和理由部分从旧版"黄金三段式"固定结构调整为 lawyer_draft 写作规则约束——以论证主题清单（法律关系建立/违约过错/损害结果/救济必要性）+ 五条写作规则（论证张力/行为定性/法条嵌入/文书声音/受众适配）约束，律师可自主组织段落结构；"黄金三段式"降级为参考叙事策略之一
- 删除 `scripts/`（script_necessity:none，§17.17）
- 删除 `rules/`（迁移至 references/risk-framework.md）
- 删除 `agents/`、`tests/`（开发期产物不入库）
- 删除 `meta/impl-candidates.md`（D分析器残留）

#### 2. 法条核验（§17.15 强制契约）

- 全部法条联网核实并标注三标注状态（[已核实]/[需核实]/[存疑]）
- 民诉法更新至2023修正版：第122条（起诉条件）、第124条（起诉状内容）、第127条（不予受理）
- 民法典6条+买卖合同司法解释1条+诉讼时效1条，均[已核实]

#### 3. 写作红线与质量标准规范化

- 原散乱的"顶级律师水准标准""禁区""最小必要性"重构为 output-spec.md 10条写作红线（WR-01~10）+ 12项质量检查（QC-01~12，含阻断/警告分级）

#### 4. 协作技能名修正

- `litigation-export-doc` → 标注 DEPRECATED，替换为 `legal-document-formatter`
- `evidence-list-cite` 确认有效
- `claim_list_gen`、`case-brief-cite` 标注[待核实]

#### 5. 新增文件

- `.version`、`meta/manifest.json`、`references/input-spec.md`、`references/output-spec.md`、`references/legal-references.md`、`references/workflow-detail.md`、`references/risk-framework.md`、`USAGE.md`、`DESIGN.md`

### 文件变更清单

| 文件 | 变更类型 | 说明 |
|------|---------|------|
| SKILL.md | 重构 | 645行→六模块≤300行 |
| .version | 新建 | 版本号单一事实源 |
| meta/manifest.json | 新建 | 9必填+5扩展字段 |
| meta/dependencies.md | 更新 | 协作技能名修正+降级行为对齐 |
| meta/known-limitations.md | 更新 | 格式规范化 |
| references/input-spec.md | 新建 | 输入字段定义 |
| references/output-spec.md | 新建 | 输出格式+写作红线+质量检查 |
| references/legal-references.md | 新建 | 法条清单（三标注） |
| references/workflow-detail.md | 新建 | 5个Phase详细步骤 |
| references/risk-framework.md | 新建 | 10条RC+管辖规则（合并原rules/） |
| USAGE.md | 新建 | 使用说明与示例索引 |
| DESIGN.md | 新建 | 设计决策记录 |
| CHANGELOG.md | 更新 | 添加v2.0.0变更记录 |
| scripts/ | 删除 | script_necessity:none |
| rules/ | 删除 | 迁移至references/risk-framework.md |
| agents/ | 删除 | 开发期产物 |
| tests/ | 删除 | 开发期产物 |
| meta/impl-candidates.md | 删除 | D分析器残留 |

---

## v1.4 - 2026-03-13

1. 自然人信息格式从字段列表式改为连续文本式
2. 证据清单位置从正文移至文档末尾作为附件
3. 法条引用优化：正文精确到款/项，完整条文作为脚注
4. 事实分段优化：相关事实合并为连贯段落

## v1.3 - 2026-03-13

1. 最小必要性原则：起诉状正文只陈述关键事实和法定事由
2. 分析分离：分析逻辑保留于内部工作文件
3. 双版本输出：清洁版+标注版
4. 证据锚定：每句事实标注证据来源
5. 删除程序性/策略性内容

## v1.2 - 2026-03-13

1. 质量标准升级：黄金三段式结构+形式要件检查清单+致命错误清单
2. 工作流重构为5个Phase
3. 模板文件完善
4. 示例文件创建

## v1.1 - 2026-03-13

1. 新增管辖范围声明、已知局限声明、依赖声明
2. 新增管辖规则文件
3. 新增CHANGELOG

## v1.0 - 初始版本

叙事型起诉状草稿生成功能
