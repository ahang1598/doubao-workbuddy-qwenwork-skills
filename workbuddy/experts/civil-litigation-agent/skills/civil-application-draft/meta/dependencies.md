# 依赖关系（dependencies.md）

## 外部法规依赖

本技能的核心逻辑依赖以下法规，版本更新可能导致输出需要调整：

| 法规 | 当前引用版本 | 影响范围 |
|------|-------------|----------|
| 《中华人民共和国民事诉讼法》 | 2023 修正版（2024.01.01 施行） | 全部 21 类类型的法律依据 |
| 《最高人民法院关于适用〈民事诉讼法〉的解释》 | 2022 修正版（法释〔2022〕11号） | 全部 21 类类型的程序依据 |
| 《民事诉讼文书样式》 | 法〔2016〕214号 | 申请书格式规范 |
| 《诉讼费用交纳办法》 | 国务院令第481号 | T2/T3/T7/T16/T17 费用计算 |
| 《中华人民共和国律师法》 | 2017 修正版 | T8 律师调查取证权 |
| 《中华人民共和国仲裁法》 | 2025 修订版（2026.03.01 施行；仲裁证据保全见第58条，涉外见第79条） | T5 仲裁证据保全 |
| 《最高人民法院关于民事诉讼证据的若干规定》 | 2019 修正版 | T1 证人证言审查 |

## 已整合的原技能（DEPRECATED）

以下 8 个独立技能已整合为 civil-application-draft 的类型（T1-T8），标记为 DEPRECATED：

| 原技能 | 整合为 | 整合版本 | 原文件状态 |
|--------|--------|----------|-----------|
| witness-request-draft | T1 证人出庭 | v1.0.0 | DEPRECATED + 重定向 |
| withdrawal-request-draft | T2 撤诉 | v1.0.0 | DEPRECATED + 重定向 |
| preservation-app-draft | T3 财产保全 | v1.0.0 | DEPRECATED + 重定向 |
| party-change-draft | T4 追加变更当事人 | v1.0.0 | DEPRECATED + 重定向 |
| evidence-preserve-draft | T5 证据保全 | v1.0.0 | DEPRECATED + 重定向 |
| appraisal-request-draft | T6 鉴定评估 | v1.0.0 | DEPRECATED + 重定向 |
| claim-amend-draft | T7 变更增加诉讼请求 | v1.1.0 | DEPRECATED + 重定向 |
| investigation-order-draft | T8 律师调查令 | v1.2.0 | DEPRECATED + 重定向 |

## 下游消费者

以下技能可消费本技能的输出（JSON 元数据）：

| 技能 | 消费方式 | 必要程度 |
|------|---------|----------|
| civil-fact-strategy | 使用 citations_candidates 和 risk_flags 辅助事实策略分析 | 推荐 |
| litigation-risk-list | 使用 risk_flags 和 risk_flags 补充诉讼风险清单 | 可选 |
| legal-document-formatter | 使用申请书正文进行格式渲染 | 推荐 |
| litigation-export-doc | 使用全部元数据进行文书导出 | 可选 |

## 编译器依赖

本技能遵循 cn-lawyer-skill-creator 编译器框架（SSOT §17）规范编译，依赖以下规范版本：

| 规范 | 版本 | 用途 |
|------|------|------|
| SSOT（Single Source of Truth） | §17.x | 双包模型 / frontmatter / 评测标准 |
| 编译器评测标准 | evaluation-criteria.md | 五维质量评测 |

## 版本

最后更新：v2.3.0 (2026-04-08)
