# 按事实和法域选择监管与试验来源

先确定要证明的字段，再选择来源。以下是来源职责与已有子Skill的路由，不是全部数据库已连接或查询成功的声明。接口参数、页面、规则与公开覆盖在实际项目中核对。更多官方入口见[来源目录](official-source-links.json)；机构首页只用于发现入口，具体结论仍需原始记录或文件定位。

| 要证明的事实 | 主来源与子Skill | 必须读取及边界 |
| --- | --- | --- |
| 中国药品申请受理及审评公示 | [CDE子Skill](atomic-skills/cde-public-info-search/SKILL.md) | 受理号、申请人、申请类型、事件和日期；IND/NDA/新适应症/补充申请分别记录。受理、拟纳入公示、默示许可不等于获批。受理目录执行包内已验证的computer_use_tool流程，须有本次许可；不引入独立HTTP目录查询路径 |
| 中国药物试验的方案和进度 | CDE关联[药物临床试验公示平台](https://www.chinadrugtrials.org.cn/)；复用CDE子Skill的CTR分支 | CTR号、方案号、人群、分期、干预、申办者、机构、状态及日期；不是器械和所有研究者发起研究总库；该分支不因受理目录已验证就视为已验证 |
| 国际研究设计、进度、结果 | [临床试验子Skill](atomic-skills/clinical-trial-search/SKILL.md)、[ClinicalTrials.gov](https://clinicaltrials.gov/) | NCT、方案号、研究国家、设计、样本、人群、终点、状态及数据版本；跨国收录不等于美国试验。若研究类型超出子Skill范围，按实际官方来源补查，不能强套DRUG筛选 |
| 跨登记库补漏、欧盟历史研究 | [WHO ICTRP](https://www.who.int/tools/clinical-trials-registry-platform/the-ictrp-search-portal)、[CTIS](https://www.ema.europa.eu/nl/node/70294)、[EudraCT](https://eudract.ema.europa.eu/index.html)；中国按需补ChiCTR | 发现线索后回原登记库；按各平台时期与公开范围补漏，跨库同一研究只计一次。无专用随包查询器时使用当前实际工具，不宣称已有新子Skill |
| 中国药品最终批准及标签 | [药品批准](atomic-skills/drug-approval-search/SKILL.md)、[说明书](atomic-skills/drug-label-search/SKILL.md)，核NMPA/主管药监 | 文号、持有人、剂型规格、适应症、人群/线次、联用及有效材料；CDE与FDA不能替代中国批准核验 |
| 美国药品批准范围与依据 | 药品批准/说明书子Skill；[Drugs@FDA](https://www.fda.gov/drugs/drug-approvals-and-databases/about-drugsfda) | 申请及补充批准事件、批准信、当前标签、可得审评报告；FDA批准不能推出中国上市、支付或销售 |
| 美国仿制药或生物制品关系 | [Orange Book](https://www.fda.gov/drugs/drug-approvals-and-databases/orange-book-data-files)、[Purple Book](https://purplebooksearch.fda.gov/)、按需CBER官方产品资料 | Orange Book按申请号+产品号核适用药品、规格、等效性、专利/独占；Purple Book核生物制品、参照/类似/可互换关系。两库用途不互换，不能交付完整FTO结论 |
| Drugs@FDA无结果或覆盖不足 | FDA实际管辖的CBER等补充来源、批准文件及企业法定披露线索 | 未查到不证明从未获批；部分生物制品、早期文件或未公开在审进度不能由单库穷尽 |
| 中国器械/IVD上市身份 | [器械注册子Skill](atomic-skills/medical-device-registration-search/SKILL.md)，核NMPA及主管地方药监 | 证/备案号、注册人、型号配置、结构组成、用途、状态、延续/变更/注销；生产许可证、同品牌、UDI不代替产品证书。一个证号可含多型号，系统/耗材可需多证 |
| 器械技术审评与研究证据 | CMDE可得公开报告、原始研究、按需临床登记 | 审评报告解释适用产品的技术/临床依据；不保证全量公开，最终身份仍核药监注册备案；不进CDE药品受理目录查器械 |
| 美国器械/IVD上市路径 | 器械注册子Skill覆盖的510(k)/PMA；其他路径核[FDA官方器械入口](https://www.fda.gov/medical-devices/products-and-medical-procedures/device-approvals-and-clearances) | 分别保存510(k) clearance、De Novo granted、PMA approval及适用豁免/特殊路径；查具体决定、用途、型号和后续变更。注册列名/UDI不等于许可，无510(k)号也不能独立证明非法；不把全部路径统称approval |
| 欧盟药品与器械身份 | 药品核适用EMA评估、欧委会授权或国家主管机构；器械核适用符合性声明、证书与[EUDAMED](https://health.ec.europa.eu/medical-devices-eudamed/overview_en) | EMA药品资料不代替器械身份；CE不是EMA批准。按当期规则核产品/证书覆盖、模块、过渡与公开性，不把某日模块实施状态写成永久规则 |
| IVD具体临床使用边界 | 相应法域证书/标签、指南及证据子Skill | 分析物、样本、方法、定量/定性、专业/家用、筛查/诊断/监测、平台及配套；研究用不能充当临床诊断许可。按需核CLIA等适用条件，不把分析性能直接当临床效用 |

## 临床试验字段的使用

原状态、核实日及来源保留；标准化仅作比较，不能升级事实：Completed不等于阳性；Suspended、Terminated、Withdrawn、Unknown逐条按实际定义和原因解释，单个研究终止不等于整条资产终止。计划入组不当实际样本；Primary/Study Completion的预计/实际属性分别保存，不直接推成读出或上市日；没有登记结果不证明无效。

已知研究编号先取详情，再按决定性人群、干预、国家和状态核对。列表任务完成分页、总数、导出量及唯一ID检查后才能声称本次范围完整；ClinicalTrials.gov真实参数按子Skill与当前官方合同执行，不把SOP中的接口示意当本次调用证据。搜索摘要、登记、论文、审评和最终批准分别作为不同证据。

## 多库关联

交叉登记号 → 方案号 → 申办者与干预/联用 → 人群、样本及日期，逐步确认同一研究。NCT/CTR/EU编号、研究/队列、申请号和商业产品ID分别保留，不能以名称相似就合并或把多编号算成多竞品。冲突不覆盖原值，见[底表与去重](entity-evidence-tables.md)。
