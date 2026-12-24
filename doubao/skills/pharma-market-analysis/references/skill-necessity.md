# 市场分析子 Skill 清单与必要性

本包包含37项子Skill：检索与证据处理25项、飞书交付5项、回答可视化7项。目录存在不表示本轮已调用；同一任务只加载相关入口与资源。

必要性说明：**场景必需**指对应任务一旦触发便须完成该子任务；**按需推荐**指有明确分析或表达收益时使用；**低频可选**不默认启用，明确需要时再用。没有哪个检索或绘图子Skill需要在所有市场问题中强制调用。已有足够原始材料时不为调用而重复检索。

市场口径锁定、患者/设备/试剂容量模型、份额分母、适应症优先级与经营贡献仍由父Skill的方法和计算脚本承担。E03/E04/E07只用于医学论文/指南证据，不冒充财报、合同或采购字段解析。

## 检索与证据处理（25项）

| ID | 子Skill | 必要性 | 使用时机与边界 |
| --- | --- | --- | --- |
| Q01 | [检索药品说明书](atomic-skills/drug-label-search/SKILL.md) | 场景必需 | 药品用途、适用人群、剂量或获批使用边界比较；以批准标签限定可服务人群与竞争范围；不替代疗效评价。 |
| Q02 | [检索药品批准与上市状态](atomic-skills/drug-approval-search/SKILL.md) | 场景必需 | 药品竞争格局、上市状态与准入判断；核对批准身份、主体、法域及当前状态；内置美国数据不替代中国主管机构核验。 |
| Q03 | [检索医疗器械注册与备案](atomic-skills/medical-device-registration-search/SKILL.md) | 场景必需 | 医疗器械/IVD型号、注册范围及准入比较；避免把不同型号、方法学或注册用途混作同一产品。 |
| Q04 | [检索 WHO 体外诊断产品预认证](atomic-skills/who-ivd-prequalification-search/SKILL.md) | 低频可选 | WHO预认证、国际采购或出口IVD分析；只在目标市场确有预认证要求时使用；不由WHO记录推定中国注册。 |
| Q05 | [检索临床试验与核对入排条件](atomic-skills/clinical-trial-search/SKILL.md) | 场景必需 | 在研管线、适应症竞争与临床进度判断；区分试验登记、实际进度、结果与获批；不把登记状态当结果。 |
| Q06 | [检索医学论文与题录](atomic-skills/medical-paper-search/SKILL.md) | 按需推荐 | 需要流行病学、技术或临床研究支持；检索论文题录；论文不能替代财报、招标及企业经营事实。 |
| Q07 | [检索临床指南与专家共识](atomic-skills/clinical-guideline-search/SKILL.md) | 场景必需 | 患者路径、筛查频率、适用人群或标准治疗影响测算；用指南确定目标人群和使用条件，不把推荐率直接当商业渗透率。 |
| Q08 | [定位并获取同篇文献原文](atomic-skills/medical-fulltext-locate/SKILL.md) | 场景必需 | 判断依赖论文原文的分母、终点或限定条件；定位同篇原文并实际读取；元数据和摘要不冒充全文。 |
| Q09 | [核验书目信息与转换文献标识](atomic-skills/bibliographic-identity-verify/SKILL.md) | 按需推荐 | 引文身份不清、版本混淆或多源引用去重；核验DOI/PMID/题名；身份已明确时不重复查询。 |
| Q10 | [查询医保目录与甲乙类属性](atomic-skills/nhsa-catalog-search/SKILL.md) | 场景必需 | 医保覆盖、药品支付资格与商业可及性分析；区分目录属性与个案可报销，不由入目录直接推销量。 |
| Q11 | [检索并解析医保限定支付条款](atomic-skills/insurance-payment-rule-search/SKILL.md) | 场景必需 | 支付限定条件影响可服务人群或可及市场；保留限定适应症、人群及支付条件，形成准入漏斗。 |
| Q12 | [检索地方医保待遇政策](atomic-skills/local-insurance-benefit-search/SKILL.md) | 场景必需 | 省市待遇或支付差异决定区域进入策略；按地区、版本与执行时间分析，不能全国泛化。 |
| Q16 | [检索集采与公开采购中选信息](atomic-skills/drug-procurement-search/SKILL.md) | 场景必需 | 采购份额、中选、价格及招标竞品研究；核查采购事件、单位和状态；本地线索须回到官方原文，不承诺全量招标覆盖。 |
| Q18 | [检索药械不良事件报告](atomic-skills/drug-device-event-search/SKILL.md) | 按需推荐 | 竞品安全性风险与潜在差异化判断；识别不良事件报告信号；报告数不等于发生率或因果。 |
| Q19 | [检索药品召回公告](atomic-skills/drug-recall-search/SKILL.md) | 低频可选 | 召回、质量事件及特定供应风险专题；只核查明确事件，不把历史召回泛化为当前产品缺陷。 |
| Q20 | [检索医学资讯与会议动态](atomic-skills/medical-news-conference-search/SKILL.md) | 按需推荐 | 新品、会议首发、企业动态和行业趋势；区分会议披露、正式发布与页面更新，关键事实回查一手来源。 |
| Q23 | [检索医学技术相关专利与现有技术](atomic-skills/medical-prior-art-search/SKILL.md) | 低频可选 | 技术进入壁垒、专利布局或现有技术讨论；提供专利线索和事实核验，不产出正式FTO结论。 |
| Q27 | [检索药品短缺记录](atomic-skills/drug-shortage-search/SKILL.md) | 低频可选 | 药品短缺、供给缺口或替代机会专题；保留地区、时点、品规与恢复状态；不外推器械全行业。 |
| Q29 | [查询CDE公开受理与审评信息](atomic-skills/cde-public-info-search/SKILL.md) | 场景必需 | 中国药品在研竞争、受理与审评进度、适应症优先级及进入窗口；重要官方一手信源。核对申请人、受理号、申请类型、事件与日期；目录使用computer_use_tool，遵守本次浏览器许可。受理/默示许可不当作上市批准，记录数不换算市场份额。 |
| Q28 | [查询孤儿药资格与对应批准信息](atomic-skills/orphan-drug-designation-search/SKILL.md) | 低频可选 | 罕见病适应症与孤儿药资格分析；资格与批准分别核对，不将资格直接换算市场优势。 |
| E01 | [构造医学检索问题与检索式](atomic-skills/medical-query-plan/SKILL.md) | 按需推荐 | 问题较复杂、需要构造检索式与筛选边界；服务本轮检索；市场问题不强套临床PICOTS框架。 |
| E02 | [筛选文献与识别重复证据](atomic-skills/medical-literature-screen/SKILL.md) | 按需推荐 | 文献较多、需去重与筛选证据；防止重复研究和二次转载被重复计入。 |
| E03 | [提取论文与指南结构化证据](atomic-skills/medical-evidence-extract/SKILL.md) | 场景必需 | 论文/指南中的数值与条件进入分析；提取研究人群、分母、时间窗、结果及原文定位；不扩张为财报解析。 |
| E04 | [评价研究方法与证据适用性](atomic-skills/medical-evidence-appraise/SKILL.md) | 场景必需 | 依据医学研究作疗效、筛查或适用性判断；检查研究方法、证据强弱和外推限制；不等同企业经营审计。 |
| E07 | [综合多来源证据与解释冲突](atomic-skills/medical-evidence-synthesis/SKILL.md) | 场景必需 | 多项医学研究支持同一结论或相互冲突；解释一致性与差异，分开原始事实、综合推断和建议。 |

## 飞书交付（新增5项）

| ID | 子Skill | 必要性 | 使用时机与边界 |
| --- | --- | --- | --- |
| D01 | [创建与更新飞书云文档](atomic-skills/feishu-document-authoring/SKILL.md) | 场景必需 | 用户要求飞书云文档或指定原链接修订；创建/定点更新并回读；用户指定Word/PPT/Excel时服从载体。 |
| D02 | [生成并嵌入飞书 HTML5 Block](atomic-skills/feishu-html5-block/SKILL.md) | 场景必需 | 用户要求在飞书正文内嵌HTML5内容；按真实extended-block协议插入并回读；不以聊天renderer替代。 |
| D03 | [制作有证据的产品定位图](atomic-skills/product-positioning-map/SKILL.md) | 按需推荐 | 竞争定位、差异化空间与产品策略比较；至少三个可比对象、独立战略轴和事实依据；不把空白格称为已证实蓝海。 |
| D04 | [制作能力路线图与阶段证据门](atomic-skills/capability-roadmap-visualization/SKILL.md) | 按需推荐 | 市场机会转化为能力建设或阶段行动计划；阶段与资源、基线及证据门相连，不虚构月份、收入和客户承诺。 |
| D05 | [生成飞书原生图表卡片](atomic-skills/feishu-native-chart/SKILL.md) | 场景必需 | 用户要求飞书原生可编辑图表卡片；先核实租户组件和add-on schema，实际插入回读后才能声称完成。 |

## 回答可视化（新增7项）

| ID | 子Skill | 必要性 | 使用时机与边界 |
| --- | --- | --- | --- |
| V01 | [回答中的精确数据图表](atomic-skills/answer-data-chart/SKILL.md) | 按需推荐 | 规模、份额、增速、价格或经营数据需要图表比较；与正文共用同口径计算数据；缺失值不置零，宿主须支持对应图表。 |
| V02 | [回答中的静态结构图解](atomic-skills/answer-structure-diagram/SKILL.md) | 按需推荐 | 患者路径、渠道链、竞争关系或机制需要结构图；节点、连线、方向均有依据，不把相关画成因果。 |
| V03 | [回答中的交互与算法演示](atomic-skills/answer-interactive-visualization/SKILL.md) | 按需推荐 | 市场容量敏感性、适应症排序或情景假设需要交互；显式参数、公式和假设，保留静态结果；只做有信息增益的交互。 |
| V04 | [回答中的原图证据标注](atomic-skills/answer-image-annotation/SKILL.md) | 按需推荐 | 竞品图、展会照片或采购截图需要定位证据；在原图上标注，不重绘证据、不改变像素比例、不为绕过权限上传。 |
| V05 | [回答中的生成式知识配图](atomic-skills/answer-knowledge-illustration/SKILL.md) | 低频可选 | 需要解释性知识配图且已有事实与正文；仅为说明内容；不冒充临床影像、真实产品图、检测结果或数据证据。 |
| V06 | [回答中的语义图标与符号](atomic-skills/answer-icon-visualization/SKILL.md) | 低频可选 | 少量语义图标确能提高长报告识别效率；统一符号及文字标签，不伪造品牌标志或官方认证。 |
| V07 | [回答中的地理空间地图](atomic-skills/answer-geospatial-map/SKILL.md) | 低频可选 | 区域容量、机构/渠道覆盖或地理分布分析；使用真实地点和空间数据；坐标、区域、时间和分母明确，私有数据外发受授权约束。 |

## 未打包成专用子Skill的能力

财报与分部财务、全量招投标、装机/合同事件、电商与推广费率仍按父Skill的一手信源路由取得；不能声称已有专用数据库子Skill。Word/PPT/Excel、OCR、音频转写、联网检索、图像生成和地图服务依赖当前宿主实际提供的工具；文件随包不代表MCP挂载、权限或远端接口已验证。
