# 复用已有子 Skill

本包随附16项能力，其中CDE与NMPA中国分支按规则调用宿主搜索/阅读工具执行，由当前agent按需读取SKILL.md及其当前分支必需参考，不自动启动子agent，不依赖其他父包目录。

| 子Skill | 在本流程中的用途 | 实际边界 |
| --- | --- | --- |
| [medical-query-plan](atomic-skills/medical-query-plan/SKILL.md) | 检索问题与关键词 | 用于公开医学证据问题拆解，不是法规检索或标准状态查询器 |
| [medical-device-registration-search](atomic-skills/medical-device-registration-search/SKILL.md) | 器械注册记录 | 中国NMPA/省局已有查询规则，通过宿主检索/阅读执行；美国脚本为openFDA 510(k)/PMA |
| [drug-approval-search](atomic-skills/drug-approval-search/SKILL.md) | 药品批准记录 | 中国批准查询直接复用NMPA分支；美国脚本为openFDA Drugs@FDA，法域分别核验 |
| [drug-label-search](atomic-skills/drug-label-search/SKILL.md) | 药品说明书 | 中国说明书复用既有医学搜索/原文路由；DailyMed脚本处理美国标签，不证明中国获批 |
| [cde-public-info-search](atomic-skills/cde-public-info-search/SKILL.md) | CDE公开记录、指导原则、国内CTR | CDE目录调用computer_use_tool完成表单搜索和分页，明确年度；query_plan.py只是其他官方资料检索的可选离线辅助 |
| [medical-source-translate](atomic-skills/medical-source-translate/SKILL.md) | 医学材料翻译 | 用于医学原文/表图；另加本项目术语表、双语定位及用户指定格式 |
| [medical-translation-review](atomic-skills/medical-translation-review/SKILL.md) | 医学译文核查 | 忠实度规则可用；XML脚本不比较原文，不证明数字/术语/医学正确 |
| [medical-paper-search](atomic-skills/medical-paper-search/SKILL.md) | 补充论文检索 | 文献不能替代法规、产品证书、原始验证报告 |
| [medical-fulltext-locate](atomic-skills/medical-fulltext-locate/SKILL.md) | 论文全文定位 | 只处理同篇文献；不当作任意注册资料PDF或OCR读取工具 |
| [medical-evidence-extract](atomic-skills/medical-evidence-extract/SKILL.md) | 论文与指南证据提取 | 现有范围限论文/指南；注册技术要求、标签和CMC报告字段由父Skill定义 |
| [medical-evidence-appraise](atomic-skills/medical-evidence-appraise/SKILL.md) | 研究证据适用性 | 判断研究方法/外推；不能代替CMC方法学技术审核或法规效力判断 |
| [medical-evidence-synthesis](atomic-skills/medical-evidence-synthesis/SKILL.md) | 多来源医学证据综合 | 对齐医学证据与冲突；不通过多数票决定法规效力或标准替代链 |
| [research-protocol-review](atomic-skills/research-protocol-review/SKILL.md) | 临床方案一致性 | 仅临床方案相关支线；不是器械产品技术要求或药学验证报告审核器 |
| [research-reporting-check](atomic-skills/research-reporting-check/SKILL.md) | 研究报告完整性 | 按STARD/CONSORT等适用报告规范；不能替代注册目录或证明研究已执行 |
| [feishu-document-authoring](atomic-skills/feishu-document-authoring/SKILL.md) | 飞书报告交付 | 仅用户要求飞书时；不能替代Word修订/批注和原格式保留 |
| [answer-data-chart](atomic-skills/answer-data-chart/SKILL.md) | 风险/类别分布、复审状态等精确数据图表 | 按[触发与交付规则](visualization-routing.md)在台账核对后启用；实际使用宿主支持的图表能力，不把option文件冒充已显示图表 |

## 选择与接回

- 所有子Skill继承[正式交付数量和格式规则](delivery.md)：只选择一种正式格式、默认一份成品。子能力结果按原任务使用，内部工作记录留工作区；不因调用子Skill增加用户附件，也不要求把其记录加入成品。额外格式/版本/源文件仅按用户明确要求交付。
- 中国任务先按[中国监管查询路由](china-regulatory-routing.md)复用现有NMPA/中国说明书分支，以及CDE查询。用户需要外部取证且已有原文不足时，按规则实际调用宿主搜索并读取匹配原文；不能因没有专用数据库脚本就跳过中国来源，也不能仅给查询计划。明确需要美国资料时才调用openFDA/DailyMed脚本；两类记录不能相互代证。
- 上述三个搜索入口于2026-11-06各做过一次公开查询并返回一条记录，只证明当时该操作可运行；不证明全部分页、详情、后续时点、证书效力或查询完整性。运行前读本次合同与结果状态。
- 查询脚本在对应子目录执行 `python3 scripts/task_query.py catalog`、`validate`或`query`。前两者离线；网络失败与零命中分开，不绕过任务范围直接用底层引擎。DailyMed标签存在本身不证明FDA已批准。
- 医学证据不足才使用检索规划、论文检索和全文定位；已给原文直接进入所需处理，不为凑流程重复检索。医学文献与指南证据的提取/评价/综合沿用稳定来源编号、版本和字段状态，不能替代注册文件读取、法规效力判断或CMC科学审核。
- 译文核查接入当前术语表、原译文位置与用户指定格式。XML fidelity脚本是有限结构检查，不比较原译文语义，不证明无漏译或数字正确。
- 临床方案与研究报告仅在本轮涉及对应材料时使用research-protocol-review/research-reporting-check。STARD等报告清单不等于IVDR或NMPA注册目录；观察性设计规则不套到所有研究。
- 飞书交付只在用户要求时启用；Word修订、批注及原格式读取回核仍由主流程结合宿主文件工具完成。
- 图表不依赖飞书交付分支。台账核对后、报告定稿及聊天交付前，按[可视化触发与交付](visualization-routing.md)决定是否读取answer-data-chart；满足触发条件时实际生成并在对应载体交付，不能只提出“建议画图”。

接回结果时保留来源ID、真实定位、实际可读范围、时点和未决项。已有子Skill各管其范围；产品判断、批次/方法对齐、指标—方法映射、标准生命周期及最终报告一致性仍由主Skill承担。

## 本轮未找到可直接替代的能力

CDE查询规则指导模型调用宿主工具获取公开原文，不替代适用性判断。仍没有完整的注册法规/标准替代链核验、完整CMC方法验证审核、跨注册资料指标—方法矩阵或通用Word修订生成子Skill。主包提供针对性规则、Office材料索引和问题记录检查，不把这些辅助功能声称为已经通过专家验收的完整审核器。

营销合规、医学稿件审稿、通用报告提取、图片标注、临床生统和商业市场分析不默认纳入。需要临床统计复算时再核对研究类型与工具适用性，不能把仅适用药物/疫苗人体研究的统计Skill自动套到IVD或所有分析验证数据。
