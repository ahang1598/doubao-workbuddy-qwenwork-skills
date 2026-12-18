# 文献精读输出结构

本文件定义单篇论文阅读笔记的字段契约。Markdown 是面向用户的主输出；JSON 是可选的机器可读副本。字段缺失时必须显式标注，不得根据论文标题或领域常识补齐。

## 结构化对象

```yaml
ReadingNote:
  note_id: "本次阅读内稳定 ID"
  read_at: "2026-10-08T12:00:00+08:00"
  source_metadata:
    title: "论文标题"
    authors: ["作者姓名"]
    year: 2024
    venue: "期刊/会议/仓储/未知"
    document_type: "journal|conference|preprint|review|thesis|report|unknown"
    version_status: "published|conference|preprint|author_manuscript|unknown"
    doi: "可选"
    arxiv_id: "可选"
    urls: ["稳定链接"]
  material:
    input_kind: "local_pdf|local_text|url|doi|arxiv|title_metadata"
    source_reference: "路径或 URL；不要泄露不必要的凭据"
    resolved_url: "可选"
    acquisition:
      method: "local|mcp_fetch_web_page|mcp_download_file|user_provided"
      mcp_tool: "可选"
      status: "ok|partial|error|not_used"
      downloaded_path: "可选；服务端与工作区共享时填写"
      bytes: "可选"
      sha256: "可选"
      retrieved_at: "可选；ISO 8601"
    fulltext_available: true
    analysis_scope: "full_text|abstract_and_selected_sections|title_abstract_metadata|metadata_only"
    extraction_method: "pymupdf|pypdf|pdftotext|none|html_parser|plain_text|user_provided"
    extraction_warnings: ["双栏顺序可能错乱"]
    sections_read: ["Abstract", "Methods", "Results"]
  paper_type: "empirical|theoretical|method|system|review|position|dataset|other|unknown"
  one_sentence_summary:
    text: "一句话概括"
    basis: "author_statement|direct_evidence|model_analysis|unknown"
    evidence_ids: ["E01"]
  research_background:
    importance: "问题为何重要；材料不足则 unknown"
    prior_gap: "作者声称的缺口"
    evidence_ids: ["E02"]
  research_question:
    explicit_questions: ["作者明确提出的问题"]
    hypotheses_or_claims: ["作者提出的假设或核心主张"]
    operational_question: "将研究设计对应到的可分析问题"
    evidence_ids: ["E03"]
  theoretical_framework:
    theories: ["理论/框架"]
    key_concepts: ["核心概念及定义"]
    causal_or_logical_model: "变量关系或论证关系；无则 unknown"
    evidence_ids: ["E04"]
  research_object: "对象、人群、材料、任务、系统或案例"
  data_and_sample:
    source: "数据来源"
    population_or_corpus: "总体/语料/实验对象"
    sample_size: "数量或 unknown"
    sampling_or_split: "抽样、训练/验证/测试划分或 unknown"
    inclusion_exclusion: "纳入排除标准或 unknown"
    missing_details: ["未报告统计功效"]
    evidence_ids: ["E05"]
  methodology:
    design: "实验|观察|访谈|问卷|计算|理论推导|系统构建|综述|unknown"
    procedure: ["按顺序描述关键步骤"]
    intervention_or_method: "干预、模型、算法或分析方法"
    baselines_or_controls: ["基线/对照"]
    evaluation_protocol: "评价设置"
    statistical_or_analytic_methods: ["统计检验、估计方法或定性编码"]
    reproducibility_materials: "代码、数据、配置、补充材料和许可状态"
    evidence_ids: ["E06"]
  variables_or_analysis_units:
    independent_or_input: ["自变量/输入"]
    dependent_or_output: ["因变量/输出"]
    covariates_or_controls: ["协变量/控制变量"]
    metrics_and_definitions: ["指标及定义"]
    unit_of_analysis: "分析单位"
    evidence_ids: ["E07"]
  main_findings:
    - finding_id: "F01"
      claim: "主要发现"
      result_value: "数值、方向或定性结果；没有则 unknown"
      uncertainty_or_interval: "置信区间、误差或未报告"
      support: "table|figure|text|equation|abstract|unknown"
      evidence_ids: ["E08"]
  author_conclusion:
    text: "作者结论"
    scope: "结论适用范围"
    overclaim_risk: "low|medium|high|unknown"
    evidence_ids: ["E09"]
  claimed_contributions: ["作者声称的贡献"]
  limitations:
    acknowledged: ["作者明确承认的局限性"]
    inferred: ["模型基于材料识别的潜在局限性"]
    alternative_explanations: ["替代解释"]
    validity_threats: ["内部/外部/构念/统计结论有效性威胁"]
    evidence_ids: ["E10"]
  evidence_locators:
    - evidence_id: "E01"
      statement: "该证据支持的主张"
      evidence_class: "author_statement|direct_evidence|model_analysis|unknown"
      locator: "p. 3, Introduction；Table 2；或章节"
      quote: "不超过 25 个词的必要短引文；没有则为空"
      locator_quality: "exact|approximate|unavailable"
  user_relevance:
    relation_to_research: "与用户研究主题的关系"
    reusable_methods: ["可借鉴的方法"]
    reusable_data_or_metrics: ["可借鉴的数据/指标"]
    cautions: ["引用或迁移时的注意事项"]
  critical_questions: ["仍需核验的问题"]
  follow_up_references:
    - reference: "作者、年份、标题或引用标识"
      reason: "为什么值得追踪"
      verified: false
  confidence:
    overall: "high|medium|low|unknown"
    limiting_factors: ["扫描 PDF、缺少补充材料、抽取顺序错误"]
```

## Markdown 最小卡片

```markdown
### 论文标题
- **文献信息**：作者；年份；期刊/会议；DOI 或稳定链接
- **材料范围**：本地 PDF/URL/摘要；全文是否成功读取；读取的章节；提取警告
- **一句话概括**：内容 + 证据等级 + 定位
- **研究问题**：作者明确问题；定位
- **方法与数据**：设计、样本、变量/指标、基线/对照；定位
- **主要发现**：结果、数值或方向；定位
- **作者结论**：原文结论范围；定位
- **创新点**：作者声称的贡献与模型判断分开
- **局限性**：作者明确承认 / 模型识别分开
- **与当前研究的关联**：直接关系与迁移风险
- **证据范围**：`full_text` / `abstract_and_selected_sections` / `title_abstract_metadata` / `metadata_only`
```

## 字段规则

- `research_question`、`methodology`、`main_findings` 和 `author_conclusion` 是不同字段，不能用一句摘要同时填充所有字段。
- `claimed_contributions` 记录作者的声称；`创新点`的分析部分必须另标为模型判断。
- `limitations.acknowledged` 只能放作者明确承认的内容；疑似问题放 `limitations.inferred`。
- `evidence_ids` 必须能在 `evidence_locators` 中找到；重要结论没有证据时写 `unknown` 并解释原因。
- 数值必须保留原单位、比较对象和不确定性；没有看到原始表格或结果段落时不要推测。
- 参考文献只记录从当前论文读到的候选线索；没有核验元数据时 `verified: false`，不生成完整引文。
