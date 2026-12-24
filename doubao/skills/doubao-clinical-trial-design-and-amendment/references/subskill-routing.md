# 已有能力的按需复用

这些是项目已存在能力的完整随包副本，不依赖其他父包目录或线上注册。同一agent只读取本轮需要的入口和相关合同，不创建子agent。主任务的来源、隐私、修改范围与正式交付约束优先；子Skill不能将本轮小任务扩成更多文件或外部动作。

| 已有能力 | 何时使用 | 返回主流程 | 替换的重复做法 |
| --- | --- | --- | --- |
| [medical-query-plan](atomic-skills/medical-query-plan/SKILL.md) | 新增检索前确定问题、概念簇与边界 | 检索问题、检索式、纳排边界 | supporting-tasks.md：设计证据整理中的检索规划 |
| [medical-paper-search](atomic-skills/medical-paper-search/SKILL.md) | 需要发现论文候选 | 去重题录、原始链接、检索及摘要可得范围 | supporting-tasks.md：设计证据整理中的论文检索 |
| [clinical-trial-search](atomic-skills/clinical-trial-search/SKILL.md) | 需要试验登记记录或参考试验详情 | 研究标识、设计、人群、干预、入排、地点、状态与更新日 | supporting-tasks.md：设计证据整理中的试验登记检索 |
| [clinical-guideline-search](atomic-skills/clinical-guideline-search/SKILL.md) | 需要疾病或场景对应的临床指南/共识 | 正式版本、推荐原文、原分级、条件与例外 | standards.md：疾病指南/共识的资料获取，不替换监管适用性判断 |
| [bibliographic-identity-verify](atomic-skills/bibliographic-identity-verify/SKILL.md) | 文献身份有歧义、标识需转换或正式引用需核验 | 核对后的题录、标识对应、冲突与未核项 | supporting-tasks.md：引用身份核对 |
| [medical-fulltext-locate](atomic-skills/medical-fulltext-locate/SKILL.md) | 现有资料只有题录、标识或不完整正文 | 同篇文献原文、实际读取范围；按需取得原页/表图素材、SHA、页码与核对状态 | quality-workflow.md：论文全文获取，不替换本地全量资料索引 |
| [medical-literature-screen](atomic-skills/medical-literature-screen/SKILL.md) | 需要按范围筛选或存在多版本/重叠人群 | 纳排理由、重复及重叠关系、实际筛选范围 | supporting-tasks.md：文献筛选与证据去重 |
| [medical-evidence-extract](atomic-skills/medical-evidence-extract/SKILL.md) | 从实际可读论文或指南形成设计证据表 | 研究类型、实测/模型来源、设计、人群、分母、效应量及表图归属；成稿反向核对 | supporting-tasks.md：证据字段提取；quality-workflow.md：论文/指南提取 |
| [medical-evidence-appraise](atomic-skills/medical-evidence-appraise/SKILL.md) | 判断参考研究是否支持本项目的设计选择 | 方法问题、偏倚与精确性、适用范围及原体系等级 | supporting-tasks.md：参考证据质量与外推评价 |
| [medical-evidence-synthesis](atomic-skills/medical-evidence-synthesis/SKILL.md) | 需要综合多项已提取和评价的外部证据 | 可比维度、争议矩阵、条件化结论 | supporting-tasks.md：多来源设计证据综合 |
| [clinical-eligibility-design](atomic-skills/clinical-eligibility-design/SKILL.md) | 入排设计、修订或招募可行性 | 实际条款与依据、六项拆解研究；筛损/预测/权衡按当前任务需要选择呈现 | drafting.md人群；task-modes.md入排与当地可行性 |
| [clinical-statistical-analysis-plan](atomic-skills/clinical-statistical-analysis-plan/SKILL.md) | 方案统计章、SAP及实施审查 | 估计目标、事件/缺失、分析集/模型、采集/衍生/表图接口及验证 | drafting.md统计；revision.md统计修订 |
| [doubao-biostatistics](atomic-skills/doubao-biostatistics/SKILL.md) | 新统计方案子Skill需要计算/方法复核，或当前任务仅是统计计算 | 参数依据、适用计算/代码的真实执行及未决项；不另起第二份SAP | design-checks.md：统计专业检查；drafting.md：统计部分；supporting-tasks.md：前期数据统计判断 |
| [answer-interactive-visualization](atomic-skills/answer-interactive-visualization/SKILL.md) | 回答中的比较、条件、流程、关系、数据与重点分析需要可视化 | 正文 html type="renderer" 区块及相同事实/条件，不改正式附件格式 | 回答可视化，不承担额外HTML附件交付 |
| [research-protocol-review](atomic-skills/research-protocol-review/SKILL.md) | 真实世界/观察性设计或方案一致性审查 | 可定位问题、偏倚、可行性与具体修订建议 | 主流程重复维护的RWD设计核查细节 |
| [guideline-compare](atomic-skills/guideline-compare/SKILL.md) | 外部指南版本或推荐确需对照 | 推荐变化、条件、原分级及不可比项 | 临时手写指南对照 |
| [medical-academic-edit](atomic-skills/medical-academic-edit/SKILL.md) | 需改进指定章节学术表达 | 不改事实与强度的语言/段落修改 | 重写综述式章节 |

## 如何接回结果

已有足够材料时直接提取/核对，不强制重复检索。查询型能力先读其query-contract/task-scope/result-contract；脚本在该子目录执行实际catalog、validate或query，不能绕过task_query.py范围。文件存在、工具暴露、账号权限、联网成功和任务完成分别确认。缺关键工具时报告确切影响，用已给证据继续独立部分，不伪造调用或数据。

接回来源ID、对象、版本/日期、原文定位、实际读取/核验状态、事实/推断/未知和适用范围；不要把题录当全文、共同作者当师承、目录条目当个案支付、图表配置当实际文件。来源冲突保留双方；论文/指南提取规则不自动适用于法条、企业工艺或个体处置。

主流程负责本轮业务整合、条件判断和最终成品：输出要回答用户目的，资料不充分时限定能完成的范围；所有参数和结论在各处一致；实际需要的图/表/文件可用。来源与版本指纹见[bundled-dependencies.json](bundled-dependencies.json)。调用多个参考文件不表示已完成专业审批、正式申报或对外发布。

临床统计章/SAP由clinical-statistical-analysis-plan统筹，必要计算由doubao-biostatistics接回同一计划；research-protocol-review只补设计链、偏倚与可行性，不生成第二份方案，不自动改变确认终点/方法。实验图标注只指出证据，不能诊断根因。原有inspect_sources.py、check_constraints.py、verify_delivery.py及其参考继续保留：依赖输出不能代替实际成品核验。

## 要求研究证据与原图时的接续

按目标研究类型发现并筛选候选，身份核对后由medical-fulltext-locate取得同篇正文及实际原页/表图素材；medical-evidence-extract核对研究类型、实测/模型性质、分析集、数字和图表归属，沿用来源及素材ID。主流程将实际素材放入目标章节，保留图题/单位/脚注和引用，再把受影响内容交回证据提取做原值回读。必要时复用原页工具核SHA和DOCX正文图片关系；实际打开/渲染成品核可见性和排版。缺环节明确具体未完成项，不用题录、绘图代码、内部检查通过或正文renderer替代文档原图。

原稿接续、完成状态和摘要/正文/SoA的条件联动由主流程负责；统计问题按现有统计子Skill、设计一致性按现有审查子Skill处理。不新增按单道题命名的子Skill，也不把原页工具扩大为整份文档制作流程。

新增两项是可复用的专业工作域：入排子Skill交回研究与条款，统计方案子Skill交回分析规格；主流程负责合并到原稿并验收实际成品。两者不相互复制对方职责，不自动派生子agent。

两个专业子Skill只在当前问题相关时启用；仅其中一项相关时不追加另一项，局部任务不扩成整套分析。是否图示取决于用户当前指令和实际表达需要，纯文字是正常选择，不能因加载子Skill强制出图。
