# Doubao / Skills 功能导航

本文件由 `scripts/sync_platform.py --platform doubao` 自动生成，是 `doubao/skills/` 下条目的使用导航。平台总索引见 [README-doubao.md](../../README-doubao.md)。

## 概览

- 目录：`doubao/skills/`
- 来源：`/mnt/c/Users/15805/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.skills`
- 条目数：568
- 文件数：13517
- 最近同步：2026-12-24 21:47:27 +0800

## 场景导航（按用途）

### 金融研究
- **ai-evaluation-system-design** — 为模型、提示词、智能体和 AI 产品设计、执行或审计可复用的评测体系。适用于基于业务材料和样例结果构建指标、评分与人工复核流程，完成版本比较、样本与人力规划，以及离线评测、灰度准出和持续回归。
- **ai-roi-audit** — 审计 AI 项目的投入、收益、风险与采用情况，核验投资回报假设并形成可执行的改进建议。
- **charlie** — Your AI CFO for bootstrapped startups, named after Charlie Munger who embodied the principle that capital discipline is a competitive advantage. Provides financial frameworks for cash management, runway calculations,...
- **company-one-pager-recast** — 为 A 股、港股或美股上市公司制作买方视角的快速研究简报。用户只给公司名、股票代码，或要求公司速览、一页纸、初次覆盖时使用；单纯查询某项行情或财务数字时使用数据查询能力。
- **competitor-marketing-analysis** — 通过公开信息收集与分析，研究品牌、产品线、具体产品或平台账号的营销竞争差异。当用户需要营销竞品分析、品牌传播对标、账号内容打法比较、竞品营销拆解或标杆借鉴时使用；支持以营销对标为目的研究单个标杆，也支持用户未指定竞品时选择可比对象。不用于纯功能或技术对标、参数选购、投资研究、单纯热点盘点或舆情收集，以及仅需文案或物料创作、改写的任务。按需交付飞书或 HTML 报告。
- **datapro-search** — Use when the user invokes $datapro-search, mentions DataPro Search, or asks for a focused search of academic literature, company registry records, company risk, securities and financial data, vehicle specifications, v...
- **doubao-daily-stock** — 用于单一上市股票或二级市场公司的当日/近期个股日报，解释涨跌和异动原因，梳理行情、资金流、新闻公告、板块联动、技术面、预期与风险。适用于“某股今天为什么涨跌”“做个日报”“近期表现”“资金面和消息面”等问题；默认生成自包含投行风格 HTML 完整报告，并在对话框只给核心总结和 HTML 文件；不用于长期商业模式/护城河、财报业绩、行业/板块、多股主题、一级市场或大盘事件解读。
- **doubao-earnings-analysis** — 解读A股、港股、美股及中概股公司某个报告期的财报与业绩，解释收入、利润、毛利率、费用和现金流变化，以及超出或低于预期的原因，区分一次性因素与持续经营变化。适合整份财报解读、具体指标归因，以及基于财报的业绩达标倒推和现金流情景测算；不用于纯股价播报、买卖评级、自定目标价或非财报新闻点评。
- **doubao-equity-research** — 面向 A 股、港股、美股及其他上市证券的专业股票研究与HTML 报告交付，覆盖基本面、财报前瞻与解读、盈利模型更新、市场预期、估值、股价与事件、催化剂与风险、同业比较、股票筛选、论点跟踪、组合风险、市场复盘及跨上市地相对价值。单家标的基本面请优先使用doubao-public-company-analysis；估值建模请调用 doubao‑finance‑model‑builder。
- **doubao-finance-model-builder** — 根据A股、港股、美股上市公司的财务数据，或用户给定的经营与收购假设，搭建或倒算三表预测、预算、DCF、反向DCF、LBO及可比公司估值模型。适合测算企业价值与回报、反解达标所需的增长率或收购价，以及组合建模；不用于仅解读财报、查询行情、解释术语、自动下单或文档排版。
- **doubao-finance-sector** — 分析股票市场板块的识别、异动归因、热度、阶段、内部结构、主线、产业传导、持续性与历史复盘；当问题需要有截止边界的行情证据链、可比计算、情景或可复现文件时使用。
- **doubao-industry-analysis** — 研究一个行业或赛道的中长期基本面：测算市场空间，分析产业链利润分配、竞争格局、政策与技术驱动、景气周期、盈利质量及商业化路径。适用于行业专项问题和完整深度研究；不用于当日板块涨跌、单家公司研究、宏观事件点评或财报解读。
- **doubao-marketing-material-review** — 营销素材审核。当用户上传待审核的广告宣传语、营销海报、社交媒体推广文案、直播话术等营销素材时，从虚假宣传、夸大宣传、绝对化用语、比较广告、引证数据真实准确性、价格违规、有奖营销、知识产权、风险行业违规宣传（如金融、医疗、三品一械、教育等特殊监管行业）、数据对外披露、不当承诺或表达等维度开展全面审查与风险扫描，对违规点归类、逐条分析判断并直接给出修改建议。当用户提到"营销素材审核""广告文案合规审查""宣传语合规""看看这段宣传/文...
- **doubao-private-company** — 评估一级市场、私募股权或创业项目的初步投资价值，基于项目材料和相关公开资料形成商业判断、重大风险与下一步核实建议。适用于项目初筛、管理层会前准备及聚焦问题核查；不替代完整尽调或正式投资决策。
- **doubao-public-company-analysis** — 分析单一上市公司的商业模式、竞争地位、财务质量、估值与风险，形成可追溯、可复算的基本面判断。适用于公司速览、聚焦问题拆解、财务与现金流质量核验、隐含预期分析及单一公司深度研究；不用于多股批量筛选、市场热点事件传导、非上市项目评估或个人资产配置。
- **doubao-stock-screening** — 根据用户给定的业务范围、财务指标或其他条件筛选上市公司，说明入选原因并按要求排序。适用于建立股票池和复筛已有名单；不用于交易执行、自动监控或单公司完整估值。
- **doubao-ultimate-guide** — 统一攻略创作总控 Skill：根据用户需求路由到旅游攻略、健身攻略、美食烹饪教程、游戏攻略四个分支。短攻略直接对话输出即可，长攻略或需要分享时才创建飞书/Lark 文档。适用于旅行行程、训练健身、菜谱烹饪、游戏实战攻略等中文攻略类创作；不适用于泛资讯、商业分析、医疗诊断、金融投资、法律意见、纯文案包装、无明确攻略目标或不安全/违规请求。
- **doubao-wealth-planning** — 为个人或家庭分析现金流、应急资金、债务、保障、教育和养老目标，并制定财富规划或年度复盘。涉及当地规则或资产配置时核对辖区与风险承受能力；不替代持牌投资、税务、保险或法律意见。
- **equity-technical-analysis** — 对股票或股票池执行可复算的技术诊断、技术条件筛选与信号后表现统计。当用户询问均线、MACD、背离、量价、形态、支撑压力、多周期冲突、按技术条件选股，或统计技术信号后续表现时使用；涉及已有持仓的具体买卖/仓位计划时转 portfolio-trading-decision，涉及显著性检验、参数寻优或可交易回测时转 quant-research。
- **evaluation-evidence-synthesis** — 用于已有明确评价对象、指标或判断标准，并需把报告、访谈、表格或图片中的证据整理成可追溯评价结论、问题和风险说明的场景。无评价标准或仅需一般数据分析时不使用。
- **evidence-based-rubric-scoring** — Use when the user asks to score, rescore, deduct points, convert bands, audit evidence, rank results, or draft evaluation wording from a 评分表, 评分标准, 评审维度, 档次规则, 扣分依据, 重新评分, 附件/批注/异常反馈, 四舍五入, 分档表述, or 复核结果.
- **finance-daily** — 用户点名金融日报或 finance-daily 技能时，根据简短需求一轮直出一份信息量大、布局照内置模版（概览先行、每页有专业解读、K 线与多周期矩阵齐全、来源可点）的金融、市场或产业跟踪日报 HTML；主题随用户，排法与密度不变。
- **finance-ops-insight** — 基于P&L/BS/GL/现金流与预算实际数据完成差异分解、毛利与现金流/runway分析，输出高管可读财务简报与行动建议。 在用户需要预算实际对比、毛利诊断、发薪可行性、滚动预测或CFO执行摘要时使用。 不用于法定审计、税务申报闭环、ERP主数据改写、催收诉讼或付款执行；前述需求应路由相邻合规/收付技能。
- **finance-research-report** — 券商研报撰写：从研究、标题结论大纲到成稿，产出券商级深度研究报告或研报正文段落，输出为深度报告模板排版的 Word（楷体_GB2312 + Tahoma、中文引号、来源可溯），并同时产出研究底稿 Excel（事实、来源、截图、活公式）。用户要求「研究一下XX」「写一篇XX的深度报告」「覆盖某公司」「写研报正文」「把观点写成研报」「做研究底稿 / 工作底稿」，或在投研语境（行业研究、公司研究、点评）下要求产出 .docx / .xl...
- **financial-due-diligence** — 开展财务尽职调查，分析收入质量、盈利能力、现金流、营运资本、债务、税务及关键财务风险。
- **financial-report-analyzer** — 专门用于上市公司财报（如年度报告、季度报告）的深度分析。该技能能够自动提取关键财务指标，计算核心财务比率，生成可视化图表，并结合行业背景生成专业的财务分析报告。
- **fixed-asset-accounting** — 当用户需要对不动产、厂房及设备或无形资产进行会计核算，包括资本化、折旧、处置、减值，或是固定资产台账相关业务。
- **fixed-income-research** — 核算债券、回购、同业存单和现金管理的收益率与利差，核验可转债条款状态，或评估债券组合的久期、DV01、现金流和约束下的再平衡。适合个券估值与信用证据复核、城投区域与平台分析、固收组合风险研究；不用于基金产品比较、衍生品套保或具体持仓交易指令。
- **industry-analysis** — 回答中文行业基本面问题，适用于行业、价值链环节、产品市场或技术路线的定义、空间、周期、竞争、利润迁移、传导、比较、进入与产业投资机会分析；不用于股票交易阶段研判或单家公司独立估值。
- **local-life-service-hot-find** — 抖音生活服务热点查找技能。为抖音生活服务商家生成一页 HTML 热点报告，直接推荐商家相关的热点选题、内容打法和可挂商品。触发场景：商家热点选题、同城热点推荐、内容机会选择、挂品建议。不用于宏观金融热点、社会热点追踪、品牌舆情监控（分别走通用热点/舆情类能力）。
- **ma-process-validation-advisor** — 围绕并购交易全流程提供阶段门禁、材料拆解、尽调校验、估值结构与签署交割协同建议。 Use when the user needs 并购流程与校验顾问; route out when a hard boundary applies.
- **market-briefing** — 用于指定市场的盘前、盘中、盘后及区间简报，涵盖晨会、盘面解读、跨市场概览、涨跌榜及简短市场问答。不用于独立事件深研、筛股、完整公司估值或交易执行。
- **multi-stock-comparison** — 比较两家及以上已确定的上市公司，或围绕目标公司建立可比组。适用于同业经营与财务对比、估值差异、A/H相对价值、配对与组合适配、供应链或监管影响比较，以及相对优势的跟踪复盘；不用于单家公司研究、从全市场筛股、每日简报或交易执行。
- **quant-research** — 将明确研究假设转成可复现的因子、事件或组合研究，覆盖 point-in-time 数据、可成交回测、成本容量、样本外隔离、稳健性、版本恢复与独立验收。当用户要求因子 IC/分层、策略回测、事件研究、参数敏感性、版本复现或容量分析时使用；当前技术诊断转 equity-technical-analysis，持仓动作转 portfolio-trading-decision。
- **sector-research-studio** — 编制专业中文行业研究与行业一页纸，用充分的文字论证解释行业结构、变化机制、竞争差异和企业经营，配以适合数据关系的图表，交付高信息密度 HTML。用于完整行业研究、趋势研判及行业速览；投资分析按任务加入，单项事实查询或教学演示不属于默认任务。
- **statement-preparation** — When the user wants to generate a set of financial statements (Balance Sheet, Income Statement, Cash Flow) from a trial balance. Also use when the user mentions "closing the books," "preparing financials," "producing...
- **statistical-problem-formulation** — Formulate statistical research problems with formal notation, target parameters, assumptions, hypotheses, evaluation criteria, and theory targets.
- **support-finance-tracker** — 专业的财务分析与管控专家，擅长财务规划、预算管理和经营绩效分析。守住企业财务健康底线，优化现金流，为业务增长提供有数据支撑的财务洞察。
- **theory-paper-reader** — Explicitly invoked workflow for reading a formal economics, finance, accounting, management, or organizational-economics paper from PDF or Markdown (including MinerU output); teaches the model to an empirical research...
- **three-statement-modeling** — When the user wants to build an integrated financial model linking income statement, balance sheet, and cash flow. Also use when the user mentions "3-statement model," "integrated model," "balance sheet doesn't balanc...
- **trade-show-budget-planner** — Model trade-show costs, contingency, revenue scenarios, and margin-based break-even from explicit event assumptions.
- **verify-data-before-predict** — Use when the agent is asked for 赛前预测, 赛中修正, 赛后复盘, 回测验证, OCR截图取数, 命中率统计, 模型运行, 赔率/伤停/历史数据分析, 股票或商品价格预测, or claims of rule/model updates that depend on data verification before producing conclusions.

### 投资银行/私募
- **doubao-creative-drama** — 完整制作短剧、微电影、剧情短片、动画短片、动态漫、剧情视频和长篇剧本。用户明确需要角色驱动、冲突因果、剧情弧线、角色与道具资产、分段视频、抽帧连续性和成片交付时调用。当用户提出短剧、动画短片、微电影、短片、电影、剧情视频、AI视频、影视化短片、动态漫、宣传片、预告片等影视剧制作需求，或包含"做个短剧"、"拍个微电影"、"弄个动画短片"、"做个长视频"、"宣传片"等表达时调用。只有宣传片、预告片或广告片被明确要求做成完整剧情链、角色...
- **doubao-daily-stock** — 用于单一上市股票或二级市场公司的当日/近期个股日报，解释涨跌和异动原因，梳理行情、资金流、新闻公告、板块联动、技术面、预期与风险。适用于“某股今天为什么涨跌”“做个日报”“近期表现”“资金面和消息面”等问题；默认生成自包含投行风格 HTML 完整报告，并在对话框只给核心总结和 HTML 文件；不用于长期商业模式/护城河、财报业绩、行业/板块、多股主题、一级市场或大盘事件解读。
- **doubao-private-company** — 评估一级市场、私募股权或创业项目的初步投资价值，基于项目材料和相关公开资料形成商业判断、重大风险与下一步核实建议。适用于项目初筛、管理层会前准备及聚焦问题核查；不替代完整尽调或正式投资决策。
- **heat-exchanger-design** — Specialized skill for heat exchanger sizing, rating, and optimization per TEMA standards including shell-and-tube, plate, and air-cooled configurations
- **ingestion-pipeline-architect** — Designs and hardens reliable data ingestion, ETL, and ELT pipelines with profiling, schema contracts, idempotency, quality gates, orchestration, backfills, and observability. Use when building, reviewing, or fixing ba...
- **jimeng-drama** — 支持普通短剧、漫剧与电商短剧（剧情带货、品牌植入和商品拟人广告）。创作短剧、漫剧或有角色和台词的剧情视频时，从剧本写作、角色与场景设计、分镜预演到视频生成和成片后期，各环节都优先使用本技能，也可单独完成其中一项。可从创意、已有剧本或小说起步，批量选题、按不同方向分别写剧本、写分集大纲、修改单集或做剧本医生诊断，支持纯文本交付。可生成角色三视图、场景图、道具图和分镜图，拆镜头、写视频提示词、做白模预演，也可按已有分镜试拍、审片、局部...
- **ma-process-validation-advisor** — 围绕并购交易全流程提供阶段门禁、材料拆解、尽调校验、估值结构与签署交割协同建议。 Use when the user needs 并购流程与校验顾问; route out when a hard boundary applies.
- **video-generation-qa-flow** — 用于 doubao-creative-video、doubao-creative-drama 或 seedance-25 已确定视频生成方案后，需要做生成前素材/参数/安全检查、失败分流和生成后验片的场景。不作为视频创作或工具调用的独立入口。

### 数据分析
- **android-native-build-debug** — 用于 Android 原生或混合应用出现 Gradle、NDK、Manifest、WebView、ABI 构建错误或运行崩溃，且用户提供工程、日志或报错证据的场景。不用于刷机、解锁、绕过设备安全或缺少工程上下文的一般问答。
- **data-analysis** — Use this skill when the user uploads Excel (.xlsx/.xls) or CSV files and wants to perform data analysis, generate statistics, create summaries, pivot tables, SQL queries, or any form of structured data exploration. Su...
- **data-analysis-partner** — 用于数据分析报告的写作判断与审读，覆盖专题分析、经营复盘、指标异动同步和实验结论：检查对照、证据、因果表达、动作建议边界和溯源。接收上游分析结果，不负责查数、计算，也不替代独立数据校验；证据不足时披露限制，不冒充已验证。
- **data-analysis-skill** — 面向实证社会科学的数据分析与可复现研究工作流，支持检查面板或截面数据、检索并核验可复现论文、映射分析步骤、生成 Python 与 Stata 分析代码以及整理回归表和学术图表。适用于用户明确要求基于自有数据匹配论文、复刻公开分析、设计固定效应、双重差分、工具变量或事件研究方案，或按期刊规范交付可审计分析产物的场景。
- **data-analysis-standard** — Structure a product data analysis, metric deep-dive, funnel analysis, or cohort study. Use when asked to analyse product metrics, investigate a drop in conversion, explain a data change to stakeholders, or find the ro...
- **data-exploration-statistical-analysis** — 基于实际数据完成可复算的数据探索、实验效果评估、配对模型比较、时序信号检验和预测排序，交付带统计口径、证据与不确定性的决策结果及所需文件。
- **data-science-visualization** — 从真实表格或已有统计与模型结果生成交互数据科学图表 HTML。用于查看数值分布、比较各组差异与离散程度、展示原始观测点、查看变量关系，以及展示已有模型结果；根据数据条件选图，支持按需交互和对话改图。纯文件格式转换、完整分析或因果推断报告、含登录和数据库的应用开发使用对应工作流。
- **doubao-data-analysis** — 结构化业务数据分析：附件读取与口径核验、定向筛选、规则/阈值判定、指标异动归因、漏斗/留存/实验分析、经营复盘及可审计报告。当用户提供 Excel、CSV、PDF、图片或多份业务材料，要求查数、判异常、解释变化、比较方案或形成行动建议时使用。Use for evidence-grounded analysis of structured business data, including filtering, rule checks...
- **doubao-ui-design** — 豆包官方 UI 设计：用于可评审网页或移动端界面，并交付设计说明与可运行原型。覆盖官网、Landing、Dashboard、B 端后台、App、小程序、H5、活动页、设计展板、数据大屏的设计、改版、还原。海报/配图交 doubao-creative-design；完整应用交 doubao-app-builder；只编辑飞书文档交 lark-doc。
- **embedded-iot-mentor** — Mentor for embedded and IoT hardware projects. Helps select MCUs, dev boards, and toolchains, decides where sensor readings end up (phone, PC, dashboard, or alert), and gives time/cost estimates and a phased build pla...
- **experiment-data-analysis** — 面向实验研究的定量数据分析工作流：先识别组间、基础被试内与标准混合设计，再完成变量映射、假设检查、操纵检验、方差分析、简单效应和中介结果报告；对嵌套、交叉随机效应及实验型潜变量模型仅提供方法选择与模板。适用于已有 CSV 或 SAV 数据且需要推断统计与可复核报告的实验分析，不用于纯问卷测量模型、通用结构方程模型、仅清洗或描述统计、质性研究、元分析或预测建模。
- **hk-rental-tracker** — Work with this repo's local Hong Kong rental tracking system, including creating task folders, running scans, interpreting SQLite/CSV outputs, adjusting site search URLs, and discussing rental market changes from main...
- **ingestion-pipeline-architect** — Designs and hardens reliable data ingestion, ETL, and ELT pipelines with profiling, schema contracts, idempotency, quality gates, orchestration, backfills, and observability. Use when building, reviewing, or fixing ba...
- **lark-base** — 多维表格：可视化表格数据库与业务系统，可搭建台账/进度/项目/订单/客户/排班等业务场景，具备多表联动、多视图、表单问卷、仪表盘、自动化工作流、行列权限；遇到 /record/ 记录分享链接时使用
- **light-dashboard** — 创建支持业务判断与进一步分析的小而美的 Dashboard，适用于经营概览、指标监测和专题分析。Powered by VisActor。
- **metrics-dashboard-design** — 设计和审计口径一致、可追溯、可行动、可核验的指标体系与看板。适用于梳理北极星与驱动指标、制定指标字典、规划仪表盘蓝图、构建并验收看板，或排查既有看板的口径与交互问题。
- **recruitment-ops-offer-analytics** — 管理招聘专属政策、候选pipeline当前态与卡点、Offer草案/审批/发送门禁、Offer接受率等实时招聘运营指标，以及Accepted交接；当用户需要招聘进度、录用条款组装、签约前保温或招聘运营指标时使用。不承担Accepted后的完整入职、全员薪酬、绩效、组织规划、全员政策或跨生命周期人才分析。
- **sql-diagnose-refine** — 用于已有 SQL、执行日志、表结构、DDL 或模型文档，出现方言、语法、字段映射、业务粒度或性能问题，需要定位根因和给出可验证修复的场景。不用于无数据库上下文的从零建模。
- **sql-queries** — 将自然语言描述转化为 SQL 查询语句。支持 BigQuery、PostgreSQL、MySQL 及其他方言。可从上传的结构图或文档中读取数据库结构。适用于编写 SQL、构建数据报表、探查数据库，或将业务问题转化为查询语句。

### 文档/表格/PPT
- **analyze-local-spreadsheet** — Use when 用户要求读取本地Excel、分析工作簿、识别sheet与表头结构、提炼统计口径、重算汇总指标、核对勾稽关系、批量合并表格、生成处理方案，或输出可追溯结果。
- **app-builder-orchestration** — 用于网页应用构建任务中存在复杂附件、全量表格导入、既有 app_id、构建器偏差或失败续跑，且普通 doubao-app-builder 流程需要额外数据交接与验收控制的场景。
- **cad-redraw-skill** — 将CAD、PDF、扫描件或截图复绘为可编辑二维底图，或对已有图样做尺寸、对象关系和跨版本差异核对。用于旧图数字化、图片转CAD、图纸复用及有明确范围的局部改图；区分原图标注、几何推导、比例量取和无法判断的信息。不用于工程量计算、三维效果图、擅自改设计或代批准图纸。
- **clarify-verify-deliverables** — Use when the agent is asked to generate, edit, integrate, or deliver files/content from user-provided materials, especially for 需求模糊, 附件读取, 图片编辑, PPT生成, 表格口径, 全部加入, 日期歧义, 交付复核, Logo替换, 配音视频, Excel统计, 文件打包, or 素材确认 tasks.
- **compare-and-summarize-metrics** — Use when 用户要求基于多源表格、截图、报告或文档做指标对比分析、经营复盘总结、口径核验、异常原因定位、多表数据汇总、趋势增减说明、报告提炼或数据差异解释时。
- **data-analysis** — Use this skill when the user uploads Excel (.xlsx/.xls) or CSV files and wants to perform data analysis, generate statistics, create summaries, pivot tables, SQL queries, or any form of structured data exploration. Su...
- **data-science-visualization** — 从真实表格或已有统计与模型结果生成交互数据科学图表 HTML。用于查看数值分布、比较各组差异与离散程度、展示原始观测点、查看变量关系，以及展示已有模型结果；根据数据条件选图，支持按需交互和对话改图。纯文件格式转换、完整分析或因果推断报告、含登录和数据库的应用开发使用对应工作流。
- **data-storyteller** — 将数据表格转化为面向高管的叙事摘要、3-5张图表建议与关键指标解读，支持业务复盘与决策汇报。
- **design-guideline-specialist** — 先收集并解析用户提供的品牌 Logo 与设计规范，形成可执行规则并向用户确认；确认后再收集待审资产，对本地文件、文件夹、图片、文档、飞书文档/知识库和多维表格附件进行品牌合规审计。用户要求检查 Logo、品牌名、色彩、字体、排版、品牌物料或视觉设计是否符合规范时使用。
- **doubao-contract-reviewer** — 专业审查合同并逐条批注。上传 .doc/.docx → 输出带 Track Changes + 批注的修订版 Word（.docx）。触发：合同审查/审核/审阅/看合同/帮我看看这份合同/合同风险/合同有没有问题/这份合同能签吗/合同把关/review contract/legal review；上传合同文件要求查问题也触发。
- **doubao-data-analysis** — 结构化业务数据分析：附件读取与口径核验、定向筛选、规则/阈值判定、指标异动归因、漏斗/留存/实验分析、经营复盘及可审计报告。当用户提供 Excel、CSV、PDF、图片或多份业务材料，要求查数、判异常、解释变化、比较方案或形成行动建议时使用。Use for evidence-grounded analysis of structured business data, including filtering, rule checks...
- **doubao-interpretation** — AI 同传（同声传译）：用户要现在开同传，或要把现场、通话里正在说的话实时翻译时使用；问用法、翻译已有文字、录音转写或会议纪要、闲聊都不开启。也用于查看同传记录与纪要、处理结束与设置类问题。
- **doubao-journal-format** — 用于对学术论文类 Word/DOCX 文档进行期刊、学校、会议或课程要求的格式排版与修复。当用户需要把论文原稿套用.docx 模板或明确格式规则、或提到论文排版、期刊投稿格式、学位论文格式、会议论文模板、时使用；如果同一请求同时包含论文 Word 排版和任何非排版任务，必须先停止并询问用户选择“只做格式排版”还是“作为复合任务拆分处理”，在用户明确选择前不得执行排版。不用于论文写作、润色、降重、翻译、代写、文献检索、补引用、验证引...
- **doubao-medical-literature-interpretation** — 医学文献解读 Skill。用户上传或提供医学论文、指南等资料的片段、网页链接、DOI、aka 文件链接、PDF、表格或图片，并要求解读、总结、分析、问答或对比时使用；先阅读内容并判断是否属于医学文献。面向医学领域文献资料，对已给定的一篇或一组医学论文、指南的 PDF、网页、摘要、段落、表格或图片进行总结、问答、逐篇解读、横向比较及方法学评价。需主动检索或扩展文献时改用 doubao-medical-literature-searc...
- **doubao-medical-literature-translation** — 医学文献翻译 Skill，面向医学领域文献资料翻译。用于英译中或中译英，覆盖论文、摘要、指南、临床试验、药品资料等医学文献的翻译需求；支持文本片段、指定章节、网页、PDF、飞书文件、文章全文的翻译，中译英只在不改变原意下使用常见医学学术表达。全文翻译默认创建飞书文档提供翻译结果，论文片段、短论文使用 quick answer 模式翻译后直接回答。仅做来源内语言转换，检索或综合多篇证据用医学文献检索技能，具体病例诊疗用临床诊疗与循证...
- **doubao-medical-report** — 必须在用户需要医学报告解读时使用。包括：用户上传体检报告、检验报告、检查单、化验单、血常规/尿常规/生化/肝肾功能/血脂血糖等检验检查图片、照片、截图、PDF、文档、表格或文件；用户只发报告图片/附件且没有文字说明；用户说“帮我看看”“看下这个报告”“这个结果正常吗”“有什么问题”“报告怎么解读”；用户表达体检报告解读、医院报告解读、影像/超声/CT/MRI/内镜/病理报告解读等需求。用于梳理报告内容，解释异常指标和检查发现，识别...
- **doubao-product-manager** — 将产品想法、用户反馈、研究数据、云文档、附件和已有方案转化为有依据的产品判断、策略、MVP、优先级、Roadmap、PRD、用户故事、验收标准或方案评审。任务涉及产品决策、需求取舍、存量产品修改、范围变更、上线复盘或产品文档交付时使用，即使用户没有说‘产品经理’；纯转写、翻译、校对、格式转换、资料摘要或已定方案的技术实现不由本 Skill 主导，除非仍需产品判断。用户提供链接、文件、截图、脑图、表格、评论或旧产物时，先读取真实内容。
- **doubao-product-qa** — 将 PRD、原型、网页、接口、代码、测试记录和多轮上下文转成可追踪的 QA 基线、风险用例、执行证据、Bug 与发布判断。适用于 Web/API/App/小程序测试、回归、热修复、测试方案、Bug 复核和 QA 收口。用户指定 Markdown、Office、豆包文档/表格/PPT 或飞书载体时严格服从；未指定时默认创建与内容匹配的豆包在线载体。纯开发实现、纯排版和无测试目标的数据分析不触发。
- **doubao-shortvideo-writing** — 仅当用户明确需要3分钟以内的短视频分镜、拍摄脚本、逐镜头脚本、storyboard、镜头表、视频脚本表格，或需要把选题、口播稿、文案、产品信息、营销卖点、活动信息、已有脚本改成可拍摄的短视频分镜时使用。不要用于小红书图文笔记、公众号文章、论文/学术写作、翻译、润色、摘要、标题库、账号定位、直播话术、评论区话术、平台运营报告或无需镜头拆解的普通口播稿；即使用户说“使用这个 Skill/按这个 Skill 来”，也必须先判断是否需要可...
- **doubao-teaching-materials** — 制作课堂教学 PPT、飞书课件或将教案转成幻灯片。适用于新授、复习、实验与练习课。默认交付在线幻灯片，按需导出 PPTX。
- **evaluation-evidence-synthesis** — 用于已有明确评价对象、指标或判断标准，并需把报告、访谈、表格或图片中的证据整理成可追溯评价结论、问题和风险说明的场景。无评价标准或仅需一般数据分析时不使用。
- **excel-structured-analysis** — 用于 Excel/CSV 已由 sheet 读取后，需要定义统计口径、清洗规则、分组汇总、异常检查和可审计结论的场景。单纯表格读写、公式修复或物流专属分析不使用。
- **finance-research-report** — 券商研报撰写：从研究、标题结论大纲到成稿，产出券商级深度研究报告或研报正文段落，输出为深度报告模板排版的 Word（楷体_GB2312 + Tahoma、中文引号、来源可溯），并同时产出研究底稿 Excel（事实、来源、截图、活公式）。用户要求「研究一下XX」「写一篇XX的深度报告」「覆盖某公司」「写研报正文」「把观点写成研报」「做研究底稿 / 工作底稿」，或在投研语境（行业研究、公司研究、点评）下要求产出 .docx / .xl...
- **house-plan-designer** — 把用户给的户型图（图片：酷家乐/贝壳/房天下户型图、售楼处户型图、手绘带尺寸的平面图；CAD 图纸：设计院 / 装修公司导出的矢量 PDF、DXF、原始结构图、建筑平面图，黑底 CAD 截图）自动还原成可交互的装修设计器网页（单文件 HTML，2D 平面 + 3D 鸟瞰/漫游 + 家具布置 + 水电/吊顶/铺装/拆改图层 + 报价 + PDF 施工图），初始户型就是这张图。触发词：户型图生成设计器、户型图转 3D、把户型图做成网页...
- **hv-analysis** — 使用横纵分析法研究产品、公司、概念、技术或人物，纵向追溯发展历程，横向比较竞品或同类，并生成 PDF 研究报告。当用户要求横纵分析、深度研究、调研或竞品分析时使用。不要用于简单名词解释、公众号写作或纯标题摘要。
- **keyword-configuration-analysis** — Use when the user asks for keyword configuration, keyword screening, ad diagnosis, bidding suggestions, spreadsheet analysis of keyword performance, keyword-list updates, Search Term optimization, negative keywords, o...
- **lark-base** — 多维表格：可视化表格数据库与业务系统，可搭建台账/进度/项目/订单/客户/排班等业务场景，具备多表联动、多视图、表单问卷、仪表盘、自动化工作流、行列权限；遇到 /record/ 记录分享链接时使用
- **lark-base-scenario-router** — 当任务涉及结构化数据的存储、整理和管理，或需搭建业务管理系统时，在规划交付物、委派任务或选用Excel/在线表格前先加载，判断是否改用飞书多维表格；无需提及Base，可与sheet同时加载。
- **lark-doc** — 飞书/豆包在线文档（`/docx`、`/wiki`）的阅读、新建和修改以及操作思维笔记，使用此技能。不处理 Office Word(.docx)、PDF文件；创建文档副本走 drive；`/page/{token}` 为妙搭应用，非飞书云文档
- **lark-mail** — 飞书邮箱：当用户提到起草邮件、写邮件、草稿、发送/回复/转发邮件、查阅邮件、看邮件、搜索邮件、邮件文件夹、邮件标签、邮件联系人、邮件收信规则、自动回复等需求时使用；仅用于邮件相关意图。不用于云文档、电子表格、日历、登录授权、通讯录查询或即时通讯任务。
- **lark-shortdrama-studio** — 基于飞书多维表格的短剧创作全流程工作流。从剧本到视频的完整闭环生产，支持项目看板、剧本库、分镜库、资产库四层数据模型，资产优先保证角色一致性，按15秒/段输出视频。使用场景：短剧创作、短视频制作、动画分镜、视频内容生产、AI视频批量生成、飞书多维表格项目管理。
- **lark-whiteboard** — 飞书画板：查询和编辑飞书云文档中的画板。支持导出画板为预览图片、导出原始节点结构、使用多种格式更新画板内容。 当用户需要查看画板内容、导出画板图片、编辑画板时使用此 skill。不负责：飞书云文档内容编辑（lark-doc）、文档内嵌电子表格/Base（sheet / lark-base）。
- **larkproject** — 飞书项目（Meego/Meegle）专用工具——仅用于飞书项目的工作项、需求、任务、缺陷、节点流转、 视图查询、排期统计、个人待办等研发项目管理操作。 Use ONLY for Lark Project (Meego/Meegle) work-item & project-management actions. 注意：这不是飞书套件工具，与 lark-cli / 飞书开放平台工具是两套、互不相同、不可混用； 涉及云文档/文档/表格...
- **launch-marketing-ppt** — 上传产品图，说清卖什么、卖给谁、想让人干嘛，经「卖点分析 → 画面方案 → 页级框架 → 素材 → 成稿」产出一整套发布会级、可编辑的 .pptx，并带黑场扫光、3D 展示、爆炸拆解、点击切换规格等特效。用于新品发布会 PPT、产品营销演示、客户提案；不用于内部汇报稿、单张海报、单条文案、纯排版美化，也不用于只要大纲文字的场景。
- **logistics-workbook-analysis** — 分析物流与供应链表格、台账或已给出的业务数据，完成库存对账、运费复核、配送KPI、合同执行核算及相应业务说明。适用于物流数量简算和多表明细核对；不用于非物流通用表格分析或仅调整表格格式。
- **marketing-material-generator** — 基于飞书多维表格的电商营销素材自动化生成工具。当用户需要为商品生成全套营销素材、产品精修图、细节特写、详情页设计、场景图、动态视频，或提到"营销素材"、"商品图"、"精修"、"详情页"、"白底图"、"场景图"、"Cinemagraph"时使用。支持从飞书Base读取产品信息，自动完成5个环节的素材生成并回写到表格。
- **patent-draft-review** — Use when the user asks to review, draft, revise, or finalize Chinese patent application materials from a disclosure, patent draft, drawings, docx attachment, or engineering constraints; triggers include 交底书核查, 权利要求撰写,...
- **pdf** — 用于处理所有 PDF 相关任务，包括读取、创建、编辑、转换、内容提取、页面处理、表单填写和扫描件解析。用户提供、提及或要求生成 PDF 时使用。
- **pdf-processing** — Inspect, extract, OCR, create, merge, split, reorder, rotate, annotate, fill, redact, compress, secure, and verify PDF documents while preserving source files and visual fidelity. Use when working with one or more .pd...
- **ppt** — 制作、读取和编辑 PPT、PowerPoint 演示文稿（.pptx）和飞书幻灯片。用户要求生成 PPTX 文件时也使用本技能，通过 Slides 制作，默认交付在线幻灯片，明确要求本地文件时从成稿导出。
- **ppt-framework-planning** — Use when the user needs to plan, review, restructure, or optimize a reporting PPT framework from meeting minutes, drafts, existing slides, 申报材料, 评分标准, 新增要求, or feedback; trigger keywords include “PPT框架”, “汇报逻辑”, “会议纪要...
- **pptx-design-styles** — Use this skill whenever creating PPTX slides, presentations, or decks with any of these 30 modern design styles: Glassmorphism, Neo-Brutalism, Bento Grid, Dark Academia, Gradient Mesh, Claymorphism, Swiss Internationa...
- **question-formatting** — 将图片、PDF、Word、PPT、Excel 中的题目整理为可编辑的 Word 练习卷或 PPT 讲题课件。用户提出“题目排版”“试卷排版”“把题目做成 A4 纸”“排成 A4 打印版”“整理成练习卷”“把拍照的题目转成 Word”“把题目做成讲题 PPT”或题目材料的 Word/PPT 互转时使用；按意图匹配，不要求逐字命中。复用已有内容与素材，按需识别、校对和重绘配图，再排版验收；仅求解题目或仅修改普通文档纸张尺寸不属于本技能。
- **read-local-attachments-first** — Use when 用户要求基于本地附件开展写作、分析、核对、汇总或清洗，尤其提到“读取附件”“本地文件解析”“Excel清洗”“图片转表格”“解压核对清单”“多源材料整合”“解析失败补救”或“结构化提取”，并需要先检查文件类型、sheet、表头、目录或图片区域再形成可直接使用的依据。
- **reference-curation** — 整理参考文献，核验 DOI 与元数据，输出带证据、冲突、待核实标记的规范结果与引用草稿；支持 BibTeX/JSON/JSONL 书目整理，不做全文下载、会议纪要、论文代写、绕过受限数据库。
- **sales-decision-analysis** — 用于已有销售数据或明确经营假设，需要核对销售口径、汇总复盘、目标拆解、达成率、渠道、客单价或销售投入产出的场景。纯表格操作、通用财务分析或无数据的组织决策不使用。
- **sheet** — 表格全场景（本地Excel/CSV与飞书/doubao在线表格）：创建、读写、分析、计算、财务建模、语义处理、可视化与美化。若用户上传附件、提供表格链接/token，或要求任何表格操作，必须加载。
- **sports-shoes-advisor** — 各类运动场景鞋款（篮球/综训/登山徒步/慢跑/越野跑/羽毛球/网球/乒乓球）的客观性能分析与选购顾问。当用户需要按运动项目、脚型、预算、使用频率反向推荐鞋款，或对多款鞋横向对比、对单款做深度评测，或了解某品类选鞋逻辑时触发。所有评分标注数据来源与查询日期，禁用夸大与绝对化用词，不使用 AI 生成鞋款图，输出交互式 HTML / Markdown / 可打印 PDF 报告。
- **structured-data-doc-delivery** — Use when 用户要求基于现有资料、附件、Excel/在线表格、文档章节或多源信息完成资料整理成文档、生成报告、表格汇总导出、重写章节内容、事实校验合规、更新在线表格、数据清洗汇总或交付前抽检。
- **student-leader-workbench** — 当用户请求班级、社团或学生会的执行产物时，使用本技能；包括通知、活动方案、花名册、会议纪要、任务表、跟进安排或学生干部工作台。
- **student-organize-lecture-notes** — 把课堂录音或转写、课件/PDF、图片、扫描件、板书、手写笔记和零散文本整理为可追溯的结构化学习笔记，并生成课前预习卡、复习清单和主动回忆题。用于图片 OCR、手写识别、多源课堂资料合并和嘈杂转写修复；不用于会议纪要、仅转写音频、论文写作或代做作业。
- **supply-chain-geospatial-analysis** — 分析供应网络、仓网选址、配送服务范围、车辆路线、补货库存和中断风险，也支持社区门店选址与本地采购、PostGIS逐订单范围判定。用可追溯数据建立真实基线，先检查时效、容量、库存、车辆和预算等硬约束，再比较可行方案；交付可复算且不夸大确定性的建议、表格或代码。
- **theory-paper-reader** — Explicitly invoked workflow for reading a formal economics, finance, accounting, management, or organizational-economics paper from PDF or Markdown (including MinerU output); teaches the model to an empirical research...
- **travel-guidebook** — Create beautifully designed travel guidebook PDFs from trip itineraries. End-to-end workflow from deep research to Playwright PDF export, featuring zero AI-generated images, Tabler Icons, inline SVG decorations, and C...
- **verified-image-ocr** — Use when the user asks to extract, transcribe, tabulate, summarize, deduplicate, or analyze text, numbers, or tables from images, screenshots, scans, or local attachments, especially for 图片转表、截图OCR、多图识别、表格提取、空单元格校验、合计...
- **verify-and-match-citations** — Use when the user needs 参考文献核验、引文匹配、文献检索补充、DOI核对、摘要提炼、替换引用、论点找文献、PubMed核验或本地PDF文献核查，并需要可审计的书目信息与论点支撑判断。
- **verify-before-delivery** — Use when producing, revising, reviewing, or verifying educational and training deliverables such as 课件、教案、题解、评审意见、宣传文案、长文、表格/Q&A or 附件解析结果, especially for requests containing 完整输出、逐条核对、附件解析、按要求补充、歧义题目、文档评审、课时规划、交付自检、引...
- **verify-ocr-table-extraction** — 用于截图、扫描件或模糊表格图片中的结构化数据需要提取到可编辑表格，并进行低置信标注、行列结构、序号映射和合计核验的场景。纯文本 OCR 或普通图片增强不使用。
- **verify-pdf-extraction** — Use when the agent needs to extract, verify, or complete information from a PDF, scanned PDF, local attachment, paper, report, ticket, drawing, protection-scope file, or PPT-export page, especially for OCR识别, 扫描件, 表格抽...
- **word** — Office Word 的阅读、新建、修改，以及通过图片生成Word。不处理 飞书/豆包在线文档、PDF文件。党政公文、正式文书、商务与项目合同、专利司法等专业领域文书写作或有格式排版要求的写作使用此技能。
- **word-document-processing** — 用于本地 Word DOC、DOCX 或 WPS 文件需要读取、转换、OCR、版式敏感编辑或交付前结构复核，且通用 lark-doc 流程需要 Office Word 专项规则的场景。在线文档、纯内容写作或简单摘要不使用。

### 设计可视化
- **ab-experiment-analysis** — 设计、诊断和分析随机对照实验，形成可审计的统计结论与决策建议。
- **account-reconciliation-processing** — 核对财务账户的交易、结算或余额，解释差异并提供调节表、未达项和拟议处理。适用于用户需要实际对账、评估月结账户认证条件或设计相应对账流程时；不承担付款执行、税务申报或外部审计意见。
- **acoustical-engineer** — 当任务需要声学工程师的专业判断时使用，包括计算房间混响时间 RT60 并指定空间的吸声或反射处理、根据规范或设计目标评估墙体或楼板构造的 STC/IIC 隔声等级、诊断已建成空间未达到声学设计目标的原因、依据 OSHA/NIOSH 暴露限值制定工业或机电设备噪声控制措施，以及为新建或改造项目编写声学设计报告或噪声控制技术规格。
- **ai-agent-engineering** — 设计、实现和调试 AI Agent、工具编排与浏览器自动化；处理并行审批、断线恢复、失效引用、重复副作用、源码版本兼容及数据质检智能体，交付可运行代码和可复核测试。也用于 Agent 质量、安全、延迟与发布评审。纯文案改写、独立数据标注和与 Agent 无关的普通开发不在本技能范围。
- **ai-evaluation-system-design** — 为模型、提示词、智能体和 AI 产品设计、执行或审计可复用的评测体系。适用于基于业务材料和样例结果构建指标、评分与人工复核流程，完成版本比较、样本与人力规划，以及离线评测、灰度准出和持续回归。
- **api-testing** — 基于接口契约、现场请求响应和源码，设计或执行 API 测试，分析边界、身份会话、重试、并发与状态一致性问题，交付可复现用例、可运行测试和有证据的缺陷报告。适用于接口未定的业务测试设计、指定环境黑盒回归和附件故障分析。
- **architectural-programme-brief** — 将项目需求整理为建筑方案任务书，覆盖空间功能、面积、使用关系、约束条件和关键设计目标。
- **build-club-recruitment-kit** — 为校园社团负责人按需制作招新流程、宣传文案、宣讲稿、选拔题、群公告、摊位话术或排班。适用于负责人策划或起草招新物料；不用于报名者备试、企业招聘、非招新运营、图片设计及实际发送或写入外部系统。
- **cad-redraw-skill** — 将CAD、PDF、扫描件或截图复绘为可编辑二维底图，或对已有图样做尺寸、对象关系和跨版本差异核对。用于旧图数字化、图片转CAD、图纸复用及有明确范围的局部改图；区分原图标注、几何推导、比例量取和无法判断的信息。不用于工程量计算、三维效果图、擅自改设计或代批准图纸。
- **carousel-scripter** — 为Instagram或LinkedIn多页轮播内容编写脚本，规划钩子页、单观点价值页与收尾CTA页，并给出文案和设计方向。
- **chart-assistant** — 创建、编辑、解释和交付图表助手可编辑图表与配置；支持内置及商务图表、KPI、普通图与风神透视图标注、MBB制图、参考图片还原、Sheet/Base/风神来源同步、飞书图表卡片和PNG交付。用户提到图表助手、可编辑图表/配置/卡片、内置模板、来源同步、用风神或Sheet/Base链接建图、MBB/咨询风或参考图还原时使用。普通“画图/画趋势”而未要求这些产品能力时不主动接管；只问文字解释时不进入建图流程。
- **cloud-sre-reliability-governance** — 设计和审查云服务的 SLI/SLO、错误预算、线上事故响应、容量韧性、灰度变更与灾备恢复。 适用于线上故障排查、服务稳定性治理、SLO/告警设计、扩缩容、迁移、回滚和容灾方案。 不用于纯代码语法修复、纯云产品价格比较、无可靠性影响的 IAM 或安全事件处置。
- **code-index-lsp-engineering** — 设计、实现或诊断代码索引、符号解析及 LSP 跳转、引用、重命名、诊断能力时使用，尤其适用于增量更新、同名符号、文档版本竞态、WorkspaceEdit、协议接入、可运行工程与验收证据。纯编辑器 UI、一般业务编码或与符号语义无关的问题不使用。
- **company-research-outline** — 为上市公司管理层会面、公司调研、业绩会和专题尽调准备中文调研问题。基于实际材料和最新披露识别关键未知，形成事实图表、递进问题及明确的逐题提问目的，交付紧凑、美观、可离线阅读的单文件 HTML。
- **consistent-style-images** — 根据参考图或风格描述生成风格统一的系列宣传图，内置品牌资料包管理、结构化批次记录、精确本地排版与可追溯审核，适用于任意品牌或无标识的单张海报、系列物料、多尺寸广告及视觉升级。
- **corporate-training-course-design** — 基于绩效需求设计可访问、可评估的企业培训。 Use when the user needs 企业培训课程设计; route out when a hard boundary applies.
- **create-seedream-product-posters** — Turn one casual product photo into a planned, polished Chinese or English commercial poster with Seedream 5.0 Pro. Use when the user asks to 策划商品海报、商品图生海报、电商主图、促销长图、新品发布图、英文海报、English product poster、campaign poster, o...
- **data-analysis-skill** — 面向实证社会科学的数据分析与可复现研究工作流，支持检查面板或截面数据、检索并核验可复现论文、映射分析步骤、生成 Python 与 Stata 分析代码以及整理回归表和学术图表。适用于用户明确要求基于自有数据匹配论文、复刻公开分析、设计固定效应、双重差分、工具变量或事件研究方案，或按期刊规范交付可审计分析产物的场景。
- **data-science-visualization** — 从真实表格或已有统计与模型结果生成交互数据科学图表 HTML。用于查看数值分布、比较各组差异与离散程度、展示原始观测点、查看变量关系，以及展示已有模型结果；根据数据条件选图，支持按需交互和对话改图。纯文件格式转换、完整分析或因果推断报告、含登录和数据库的应用开发使用对应工作流。
- **data-storyteller** — 将数据表格转化为面向高管的叙事摘要、3-5张图表建议与关键指标解读，支持业务复盘与决策汇报。
- **design-guideline-specialist** — 先收集并解析用户提供的品牌 Logo 与设计规范，形成可执行规则并向用户确认；确认后再收集待审资产，对本地文件、文件夹、图片、文档、飞书文档/知识库和多维表格附件进行品牌合规审计。用户要求检查 Logo、品牌名、色彩、字体、排版、品牌物料或视觉设计是否符合规范时使用。
- **dft** — 可测试性设计，涵盖扫描架构规划、扫描链插入、ATPG 测试向量生成、嵌入式存储器的 MBIST，以及 JTAG 边界扫描。当需要制定 DFT 策略、插入扫描链、生成测试向量，或验证芯片在制造阶段能否接受测试时使用。
- **doubao-academic-polish** — 学术论文正文写作、结构设计与语言润色总入口。完整起草、续写、扩写、补写或实质性修订各学科的中英文论文正文时，进入paper-write-zh或paper-write-en；只做提纲、结构诊断或重排方案时，进入paper-shape结构模式；只做忠实润色或不新增研究内容的中译英时，进入paper-shape润色模式。研究评价转/doubao-academic-evaluator；独立系统性文献调研转/doubao-literatur...
- **doubao-brand-design** — 用于 Logo、字标、IP 角色、包装、品牌应用及 VI 系统的创建、编辑与延展。支持母版身份保护、标志变体、色彩字体规范及应用物料设计，按需交付图片或可编辑 HTML，包含澄清、design-cli 与品牌一致性校验。
- **doubao-clinical-summary-briefing** — 医护人员与医学生需要整理生成病历分析总结、临床案例报告、护理总结、工作总结、教学查房等汇报PPT或总结文档，以及医学教师需要完整医学教案、课程教学设计或病例教学准备材料时使用。常规临床诊疗决策用 doubao-clinical-decision-support；仅需主题文献调研与文献汇报用 doubao-medical-literature-search。
- **doubao-clinical-trial-design-and-amendment** — 基于可追溯证据起草、修订或审查药物及疫苗临床试验方案、摘要、统计与执行配套文书，核对资料覆盖、版本适用性、设计逻辑和文书一致性；明确要求临床前或药学实验设计时另分支。不用于一般科普、市场报告、机构制度或个体诊疗。
- **doubao-code-video** — 适用于用代码生成知识科普、产品介绍、操作教学、数据图解、专业演示、创意广告、故事短片及音乐影像等视频。以代码实现二维/三维画面、文字图表动画、镜头运动和转场，可结合文档、数据、图片、音频及三维素材，完成内容策划、视觉设计、旁白配乐、字幕同步与渲染。
- **doubao-coding-analyze-codebase** — 通过只读调查建立可核验的代码库心智模型，回答入口与调用链、数据流、状态变化、运行时装配、外部副作用和模块责任。用于仓库导览、流程追踪、影响分析、实现定位和架构理解。不用于根因诊断、代码审查、未来方案设计或性能优化。组合任务只闭合“现状如何”的部分。
- **doubao-coding-design-solution** — 为现有代码库设计可实施、可验证、可迁移、可恢复的软件方案。适用于功能或架构方案、接口或数据变更、跨模块责任、可靠性机制、技术路线比较、迁移、灰度或回滚；不适用于直接编码、纯代码解读或主要依赖 benchmark/profile 的性能分析。
- **doubao-coding-develop-backend-features** — 在既有代码库中实现已确认的新增服务端行为，或有意改变调用方可观察的既有行为，并交付可运行代码。已有故障或回归改用 Bugfix；关键契约或方案未决时先做设计；纯审查、性能专项、补测试或无行为变化的重构不使用。
- **doubao-coding-develop-frontend-features** — 在既有前端代码库中实现新增或有意改变的用户可见页面、组件、交互、数据接入或样式，并交付可运行界面。已有行为异常改用 Bugfix；关键产品或架构选择未决时先做设计；纯审查、解释、补测试或无行为变化的重构不使用。
- **doubao-coding-diagnose-and-fix-bugs** — 在已有代码出现报错、崩溃、错误结果、测试或构建失败、回归、环境差异或间歇故障时定位根因，并在用户要求修复时实施原因级补丁。新增需求或有意改变既有预期改用功能开发；正确预期尚未确定时先澄清或设计；纯审查、无故障重构、单纯补测试、无回归基线的性能优化或纯运维操作不使用。
- **doubao-coding-optimize-performance** — 当任务的裁决标准是可测量的性能指标（延迟、吞吐、CPU、内存、I/O、竞争、启动时间、扩展性）时使用：解释 profile/benchmark、建立可重复基线、定位瓶颈机制、验证单变量优化、建立性能回归守卫。用户问为什么慢、能否更快、内存为何增长、优化是否有效、如何 profile 或压测时触发。不用于普通功能调试、无测量的一般方案设计或代码审查；组合任务只处理性能子问题。
- **doubao-coding-review-code** — 审查 MR/PR、分支、commit 范围、本地改动或独立 diff，报告本次变更新引入、激活或明显放大且当前可触发、证据闭合的代码缺陷。用于 Code Review、代码审查、CR；不用于设计评审或直接实现修复。
- **doubao-creative-design** — 用于简单的图片生成、编辑及商业、品牌、社媒、电商与知识的视觉创作，支持复刻、系列延展、多比例适配；覆盖海报、长图、详情页、画册、故事图像创作、简历、科普说明、Logo、VI、IP、包装和品牌应用物料。
- **doubao-ecommerce-design** — 用于电商主图、商品视觉、促销图、Banner 和商品详情页（长图、分屏、A+）的创建、编辑与复刻。支持商品身份保留、卖点与逐屏规划、多尺寸延展，以及完整图片或可编辑 HTML 交付，包含澄清、素材管理、design-cli 与交付校验。
- **doubao-game-designer** — 把游戏创意、参考作品、现有方案、配置或试玩证据转化为玩法成立、规则闭合、数值可复算且能进入制作的 GDD、玩法方案与系统规格；需要验证关键玩法时，联合前端或开发能力交付可直接运行的 HTML 游戏 Demo。用于核心循环、战斗、成长、经济、关卡、引导、平衡、活动、版本设计、方案评审与修订，以及按需追加的立项、发行、商业和制作内容。
- **doubao-lesson-plan** — 老师需要从零编写教案、教学设计、课时教学方案，或把已确定的教学安排整理为教案文档时使用。负责教学目标、重难点、教学过程、师生活动与评价设计；只做课件PPT使用 doubao-teaching-materials，已有教案的修改使用 doubao-lesson-adaptation。
- **doubao-marketing-hotspot** — 营销热点策略师。当用户主意图是营销热点研究、近期品牌/产品传播洞察或热点借势策略时使用，涵盖社会、社媒、行业与消费趋势分析，以及服务于借势判断的Campaign和口碑研究。先交付有证据的热点汇总、分析和策略指导，仅在明确要求策划时叠加可执行方案；默认以图文飞书文档/Lark Doc交付。不用于独立文案/标题/海报/视频、无热点关联的营销全案或政策解读等。
- **doubao-marketing-material-review** — 营销素材审核。当用户上传待审核的广告宣传语、营销海报、社交媒体推广文案、直播话术等营销素材时，从虚假宣传、夸大宣传、绝对化用语、比较广告、引证数据真实准确性、价格违规、有奖营销、知识产权、风险行业违规宣传（如金融、医疗、三品一械、教育等特殊监管行业）、数据对外披露、不当承诺或表达等维度开展全面审查与风险扫描，对违规点归类、逐条分析判断并直接给出修改建议。当用户提到"营销素材审核""广告文案合规审查""宣传语合规""看看这段宣传/文...
- **doubao-medical-education-communication** — 医疗工作者撰写或审核医学科普文章、生成新媒体科普图文素材，辅助进行患者沟通和教育时使用。支持医学热点选题、各平台文案、海报、口播稿和宣讲PPT生成。需要具体病例诊疗决策时改用 doubao-clinical-decision-support；以文献调研为最终目的时改用 doubao-medical-literature-search。
- **doubao-medical-protocol-design** — 医学科研助手。医护人员和研究者需要选题论证、科研基金申报辅导与申请材料修改、科研问题咨询、研究大纲、研究方案与实验设计、开题或立项等科研报告，以及医学论文撰写、按大纲成稿、参考范文结构写作、润色、修改、论文审稿、审稿意见回复、专利点挖掘、技术交底和专利草稿撰写修改时使用，按任务提供研究方法与文献支持，生成规范文档。仅需查找和梳理文献时使用 doubao-medical-literature-search；具体患者的诊疗决策使用 d...
- **doubao-personal-info-audit** — 开展中国个人信息保护合规审计、审计触发判断、证据登记与证明力评价、事实和不确定性分析、数据分类、处理活动盘点、法律角色和处理情形识别、适用规则检索、上下位法与配套规范衔接、26模块107子项评价、风险与整改设计，并生成可追溯的Word审计报告和Excel底稿。用于个人信息保护法、网络数据安全、App/SDK、敏感个人信息、未成年人、人脸识别、自动化决策、AI、委托共享、数据出境、监管检查准备及整改复核任务。
- **doubao-poster-design** — 用于活动、宣传、招聘、科普、榜单、人物简介、社媒封面、主视觉 KV、喜报、节庆海报及通知公告、邀请函的创建、编辑与复刻。海报上传参考图时用 image-edit 参考生成；普通单张默认完整生图，长图、套图或明确可编辑走 AI + Coding，参考图不触发代码路线。
- **doubao-product-analysis** — 围绕具体产品、产品想法或存量方案，产出用于产品进入、定位、竞争策略、上市路径、能力建设与路线图决策的证据型分析报告。适用于“值不值得做或发布”“进入哪个细分”“目标用户和市场是否成立”“竞品为何这样设计”“该借鉴、差异化或放弃什么”“核心能力与 Roadmap 怎么定”“如何调整已有产品”等请求，也适用于将用户研究、市场信息、竞品实测、内部资料和业务约束整合为决策建议。支持 0→1、存量产品调整、竞品专项与组合分析；默认交付为可独...
- **doubao-questionnaire-designer** — 用户研究与需求洞察,覆盖四大能力:①问卷设计(按调研目标产出可落地问卷,含试填优化,交付 Word/飞书文档);②访谈提纲(题量按诉求动态确定、含追问轮次/方向/触发条件的深访提纲);③开放题原声打标(五步工作流建立标签体系并批量标注);④定量问卷分析(仅需回收数据,自动识别题型、自动清洗、直接出关键发现/画像/详细发现/原声引用报告)。触发词:设计问卷、写问卷、满意度调研、NPS、访谈提纲、深访提纲、开放题打标、原声编码、VOC...
- **doubao-rta-visualization** — 当回答需要内嵌可视化或展示图文混排结果时使用。适合数据图表、流程架构、关系图解、时间线、算法演示、参数交互和二维动画等场景。统一通过 HTML renderer 使用 HTML、SVG、Canvas 2D 和 ECharts，提供手机端、PC 端及基础风格规范；直接内嵌展示，不交付 HTML 文件。
- **doubao-ui-design** — 豆包官方 UI 设计：用于可评审网页或移动端界面，并交付设计说明与可运行原型。覆盖官网、Landing、Dashboard、B 端后台、App、小程序、H5、活动页、设计展板、数据大屏的设计、改版、还原。海报/配图交 doubao-creative-design；完整应用交 doubao-app-builder；只编辑飞书文档交 lark-doc。
- **doubao-visual-creative** — 输出品牌、时尚、空间、包装、文旅 IP、活动视觉等设计企划案，交付高视觉密度 PPT/飞书 Slides（也叫 lark-slide-pro）或飞书文档；也支持只要生图/只要提示词、以及文档载体；延续修改同样触发。不用于普通汇报 PPT、数据图表、视频、前端与纯格式转换。
- **doubao-visualization** — 用图表、图解、原图标注或动态演示呈现数据、流程、机制、关系和证据。确定性图表、图解与交互按需求选 ECharts、HTML/SVG、原图叠加或 Canvas 2D。用户有明确打印诉求时不使用本 Skill。不承接地图、附件交付、海报、头像、写实图片和纯艺术插画。
- **ecommerce-visual-copywriting** — 将商品资料、包装与资质、目标平台、目标人群和视觉参考转成可直接执行的电商视觉方案，包括转化策略、Campaign Style Lock、主图/详情页/Listing/A+ Storyboard、图内文案、设计说明、生图 Prompt、证据与合规审查。适用于淘宝、天猫、京东、拼多多、抖音小店，以及 Amazon、Shopify、TikTok Shop、Temu、Shopee、Lazada 等电商场景；当用户提到主图、详情页、List...
- **embedded-firmware-development** — 当用户需要设计、实现或调试受资源与实时约束的 MCU 嵌入式固件时使用，覆盖驱动与通信（UART 家族，含 RS-485/Modbus RTU，I2C/SPI，CAN/FDCAN/M_CAN，BLE）、中断/DMA/RTOS 并发、HardFault/复位/死锁/时序/内存破坏定位，以及固件 OTA、安全启动、A/B 回滚与量产升级。不处理 Linux 内核驱动、Android HAL、FPGA/Verilog/HDL、PC 应用...
- **engineering-ai-skill** — 识读建筑、结构、机电及景观图纸，核算有来源的工程量，复核清单报量和局部变更。用于构件、设备、材料层、面积及线路范围的计量，图表数量差异和多源计量口径核对；区分物理实例、图面标识、贯通对象与重复范围。不用于单价报价、施工审批、仅CAD复绘或无尺寸依据的经验补量。
- **evidence-based-construction-docs** — 用于基于用户提供的工程项目资料，对施工组织设计、监理记录、专项方案或工程量清单进行事实抽取、缺口核对和草案编制。涉及规范适用性、危大方案或安全责任结论时必须专业人员复核。
- **evt-dvt-pvt-gate-review** — 按 EVT、DVT、PVT 阶段门审查产品成熟度，核对设计、验证、制造和量产准备情况并记录风险。
- **experiment-data-analysis** — 面向实验研究的定量数据分析工作流：先识别组间、基础被试内与标准混合设计，再完成变量映射、假设检查、操纵检验、方差分析、简单效应和中介结果报告；对嵌套、交叉随机效应及实验型潜变量模型仅提供方法选择与模板。适用于已有 CSV 或 SAV 数据且需要推断统计与可复核报告的实验分析，不用于纯问卷测量模型、通用结构方程模型、仅清洗或描述统计、质性研究、元分析或预测建模。
- **experiment-tracking-metrics-management** — 整理跨系统实验台账，重建指定截点的版本、指标、评审、发布与行动状态；也用于设计机器学习运行追踪、产物血缘、可比性和晋级流程。
- **financial-report-analyzer** — 专门用于上市公司财报（如年度报告、季度报告）的深度分析。该技能能够自动提取关键财务指标，计算核心财务比率，生成可视化图表，并结合行业背景生成专业的财务分析报告。
- **founder-growth-coaching** — 为创始人澄清目标、验证客户问题、设计定价实验并建立经营复盘节奏。
- **gc-still-image-motion-director** — 分析静态图像，为图生视频设计贴合原图、克制不夸张的专属动态。适用于用户提供图片、截图、海报、拼贴、插画、版式图形、图片文件夹，咨询画面运动逻辑、固定元素、是否开启动态，或是编写图生视频模型提示词。同时处理动画中防止文字、纸张、版式、边框、图形漂移错位的需求。不可用于普通出图、修图、成品视频解析，仅当用户要从成品视频提取静态图动态提示词时例外。
- **generate-premium-promo-kit** — 将商品文档、品牌规范、产品图片、Logo、节庆/周年庆/购物节等促销脑暴文档或飞书群聊自动转成带完整宣传语、Logo、优惠信息与CTA的高端时尚品牌静态宣传物料包。用户说“豆包帮我生成促销活动的全套物料”、要求先出Brief再生成活动KV、电商图、社交海报或邀请函时使用；支持读取企业上下文、按活动意图策划文案、固定调用Seedream 5.0 Pro生成视觉、叠加准确品牌与文字层、执行成品质检，并将Brief和全部宣传物料汇总到飞...
- **goudan-topic-research** — 我们基于200多场深度基金经理访谈，形成了不同维度不同洞察的研究框架，这个版本把框架拼成报告之后，先把正文写成 md，把结构和文字都改定，再把正文变成可双击打开的单文件网页，然后按图型登记数据并生成可交互的定量图表与定性示意图，最后查事实、重建交付。用户提及"狗不扯蛋专题研究"，或者明确要求报告用 HTML 呈现时调用该技能，同时把要研究的那个问题（最好是一句话）写在对话里。
- **grant-proposal-writer** — 撰写或修订私人基金会资助申请书及其单独章节，涵盖需求陈述、项目设计、目标与指标、容量匹配的评估计划、团队与预算。
- **healthcare-compliance-governance** — 为药企市场、医学及合规人员设计或修订营销审核流程，交付可执行的节点、责任、版本控制和审查表；处理多渠道、退回修订、资源与时限冲突，也按需完成局部流程问题。
- **house-plan-designer** — 把用户给的户型图（图片：酷家乐/贝壳/房天下户型图、售楼处户型图、手绘带尺寸的平面图；CAD 图纸：设计院 / 装修公司导出的矢量 PDF、DXF、原始结构图、建筑平面图，黑底 CAD 截图）自动还原成可交互的装修设计器网页（单文件 HTML，2D 平面 + 3D 鸟瞰/漫游 + 家具布置 + 水电/吊顶/铺装/拆改图层 + 报价 + PDF 施工图），初始户型就是这张图。触发词：户型图生成设计器、户型图转 3D、把户型图做成网页...
- **html** — 专门设计、生成和修改可直接在浏览器中打开的 HTML 页面或已发布的 doubao-html 链接。交付物以独立 .html 文件为主，可包含内联或本地 CSS、JavaScript，支持页面布局、视觉样式、交互效果、响应式适配、组件设计和内容展示。适用于静态网页、单页展示、活动页、原型页、HTML 模板及页面片段。不处理前后端工程、应用框架、服务端接口、数据库、用户系统、构建部署或运营数据。
- **interview-execution-and-review** — 当用户围绕已知候选人、面试场次或招聘批次，需要准备结构化题本、生成意向触达或约改取消草稿、形成证据化面评、复核面试官分歧、设计定向补证题或复盘招聘漏斗时使用；不用于批量搜人、薪酬定案、员工绩效评估或替代有权人员作正式录用决策。
- **ip-search-analysis** — 开展专利、商标与知识产权（intellectual property，非 IP 地址）的检索、去重、证据核验与风险初判。适用于查询相似专利、FTO、独立权利要求比对、规避设计、商标近似与可注册性、在先权利排查或专利族去重；不出具正式法律意见。
- **jimeng-drama** — 支持普通短剧、漫剧与电商短剧（剧情带货、品牌植入和商品拟人广告）。创作短剧、漫剧或有角色和台词的剧情视频时，从剧本写作、角色与场景设计、分镜预演到视频生成和成片后期，各环节都优先使用本技能，也可单独完成其中一项。可从创意、已有剧本或小说起步，批量选题、按不同方向分别写剧本、写分集大纲、修改单集或做剧本医生诊断，支持纯文本交付。可生成角色三视图、场景图、道具图和分镜图，拆镜头、写视频提示词、做白模预演，也可按已有分镜试拍、审片、局部...
- **job-modeling-and-selection-design** — 对齐业务真实需求，完成岗位JD、人才画像/胜任力模型，并据此设计同岗统一、能力映射、证据化的结构化面试与甄选方案。在用户需要写JD、搭胜任力模型、设计校招/社招题本、评分锚点、panel分工与debrief模板时使用。不用于候选级面试执行、ATS写入、简历批量搜筛、录用决定、组织规划、绩效、薪酬或人才分析。
- **lark-base** — 多维表格：可视化表格数据库与业务系统，可搭建台账/进度/项目/订单/客户/排班等业务场景，具备多表联动、多视图、表单问卷、仪表盘、自动化工作流、行列权限；遇到 /record/ 记录分享链接时使用
- **launch-marketing-ppt** — 上传产品图，说清卖什么、卖给谁、想让人干嘛，经「卖点分析 → 画面方案 → 页级框架 → 素材 → 成稿」产出一整套发布会级、可编辑的 .pptx，并带黑场扫光、3D 展示、爆炸拆解、点击切换规格等特效。用于新品发布会 PPT、产品营销演示、客户提案；不用于内部汇报稿、单张海报、单条文案、纯排版美化，也不用于只要大纲文字的场景。
- **lean-vsm** — 绘制并分析制造价值流，识别等待、搬运、库存和返工等浪费，设计未来状态并制定改善计划。
- **life-chronicle** — 梳理人物生平、关键事件与时间节点，制作带人物照片的生平时间线或人物志海报。适用于传记梳理、人物专题与历史人物介绍。
- **marketing-material-generator** — 基于飞书多维表格的电商营销素材自动化生成工具。当用户需要为商品生成全套营销素材、产品精修图、细节特写、详情页设计、场景图、动态视频，或提到"营销素材"、"商品图"、"精修"、"详情页"、"白底图"、"场景图"、"Cinemagraph"时使用。支持从飞书Base读取产品信息，自动完成5个环节的素材生成并回写到表格。
- **medical-case-authoring** — 将诊疗指南或医学文献转为可交互的教学病例与试题，提炼临床观念，设计循证解析和认知卡点选项，默认用随包脚本生成单文件HTML互动病例；用户明确指定Word/PPT或既有模板时保留其格式。
- **metrics-dashboard-design** — 设计和审计口径一致、可追溯、可行动、可核验的指标体系与看板。适用于梳理北极星与驱动指标、制定指标字典、规划仪表盘蓝图、构建并验收看板，或排查既有看板的口径与交互问题。
- **nail-art-designer** — 照片转穿戴甲设计：上传照片、插画或角色图，先读主体、配色、标志性细节与时代气质，再按甲面长条弧形重新构图，把元素拆成局部脸、耳尖、剪影、法式边、几何线与点缀，组成一套十片各有角色分工的甲面（1:1 产品图，两排五片，无文字无手），并控制手绘感、猫眼、糖胶与微镶的用量，避免把整张图缩小打印到甲面上。用于「用这张图做一套穿戴甲」「改成更高级的版本」「再来一版」。只做设计方向与成品图，不臆造 IP 官方设定、不承诺可量产工艺；宿主没有可...
- **pharma-market-analysis** — 按用户限定的产品、细分赛道、技术路线、方法学、用途、区域和时间，开展药品、医疗器械及IVD市场容量、竞争、采购、适应症优先级与经营分析，交付可溯源报告或指定文档的定点修订。复用已有查询、飞书交付与回答可视化子Skill；适用于商业研究，不替代临床诊疗、注册申报、正式FTO或自动商业决策。
- **pivot-table-cross-analysis** — 利用交叉表与热力图对分类数据进行多维度占比分析，适用于奖项分布、绩效评估或市场占有率等结构化数据的清洗与可视化。
- **pm-survey-designer** — 设计高质量调研问卷。当用户说"设计问卷"、"做个调研"、"帮我出份问卷"、"用户调研"、"满意度调查"、"NPS问卷"、"市场调研"、"需求调研"、"问卷设计"、"survey design"， 或者用户描述了一个调研目标但还没有结构化的问卷时，使用这个 Skill。 也适用于：用户上传了已有问卷要求优化/查偏差/补充题目；用户说"帮我检查这份问卷有没有问题"；用户需要设计 A/B 测试问卷、焦点小组访谈提纲、NPS/CSAT/C...
- **private-domain-marketing-operations** — 基于用户授权和生命周期信号设计私域分层、内容触达、社群服务、转化培育、留存召回和实验复盘。
- **prompt-workflow-design** — 将业务目标转化为可测试、可观测、可迭代的提示词与多步AI工作流设计。
- **report-to-ppt** — 将 Markdown 格式的报告自动转换为 PPT 演示文稿。智能提取报告中的标题、关键信息、图表描述，生成结构清晰的幻灯片。适用于调研报告、咨询报告、市场分析等文档的快速 PPT 化。触发条件：用户提及"报告转PPT"、"Markdown转PPT"、"生成演示文稿"、"做PPT"等关键词，且已有 Markdown 报告文件。
- **research-idea-refiner** — 将宽泛、模糊或尚未成形的学术研究想法逐步聚焦为清晰、可检验且具有潜在理论贡献的研究问题，并通过六阶段流程完成诊断、澄清、方向比较、初步文献验证、定稿与门禁检查。适用于博士论文或课题申报选题、研究方向聚焦、研究空白识别及研究问题打磨；不用于替代完整文献综述、直接研究设计或审稿意见回复。
- **research-study-designer** — 面向社会科学实证研究的研究设计助手，将已明确的研究问题转化为可核验的文献证据、research gap、方法选择、可行性评估及实验/问卷研究方案。适用于论文开题、课题申报、实验序列、问卷模型、样本与分析计划设计；当请求仅是模糊选题、纯文献检索、纯质性研究、数据分析或语言润色时不触发。
- **rhythm-chart** — 把股市、加密、黄金或任何历史趋势，变成踩点卡拍的 3D 数据大片。自动配齐真实行情、关键大事件、动态榜单与动感配乐，自带 13 种 3D 视觉风格与 10 套质感配色；无论是自媒体竖屏短视频还是横屏多章节深度长片，都能在可视化剪辑台实时预览微调，一键导出高清视频。
- **rubric-builder** — 根据作业或项目类型设计评分量规，包含评价维度、等级描述与分值，便于教师或评审使用。
- **scale-maker** — 面向已有明确构念与研究场景的实证研究量表查找与测量设计技能，支持判断测量方式、生成双语检索策略、核验原始量表与中文版本、比较候选工具，并规划问卷整合和信效度检验。适用于查找量表、选择测量工具及为既定变量设计问卷；研究问题尚未明确、纯质性研究或仅分析现成数据时不使用。
- **scientific-visualization** — 使用 Matplotlib、Seaborn 或 Plotly 创建并核验真实、易读、可直接用于发表的科学图表。可用于图表设计、多面板布局、不确定性与缺失数据展示、色彩与对比度检查、图像元数据校验以及期刊导出方案规划。
- **sector-research-studio** — 编制专业中文行业研究与行业一页纸，用充分的文字论证解释行业结构、变化机制、竞争差异和企业经营，配以适合数据关系的图表，交付高信息密度 HTML。用于完整行业研究、趋势研判及行业速览；投资分析按任务加入，单项事实查询或教学演示不属于默认任务。
- **security-threat-review** — 对需求文档、技术设计文档、架构方案进行安全威胁评审（STR），基于 STRIDE 方法论识别威胁、评估风险、检查合规并输出可执行的整改建议。当用户上传或提供设计/需求/架构文档并要求安全评审、威胁建模、风险分析、STR 分析、安全审查时使用。不适用于代码级漏洞扫描、渗透测试执行、告警研判或通用安全知识问答。
- **seedream-50** — 当用户明确要求使用“5.0”“5.0_flash”“5.0_flash”“Seedream 5.0_flash”生成、编辑、重绘或延展图片时，必须调用此 Skill；负责按照 5.0_flash 规则组装 Prompt，并将任务交接给 doubao-creative-design Skill，由其以 modelversion="seedream_5.0_flash" 调用实际图片工具。
- **sheet** — 表格全场景（本地Excel/CSV与飞书/doubao在线表格）：创建、读写、分析、计算、财务建模、语义处理、可视化与美化。若用户上传附件、提供表格链接/token，或要求任何表格操作，必须加载。
- **simulate-cpu-architecture** — 当需要设计或模拟小型 CPU 架构时，定义指令集架构、数据通路、控制信号及取指、译码、执行阶段，并通过手动追踪寄存器与存储器状态验证指令行为。
- **site-analysis-report** — 生成建设场地分析报告，系统梳理区位、交通、气候、地形、周边环境、法规限制与设计机会。
- **siyu-calendar** — 仅用于餐饮行业品牌（含餐饮连锁与单店），独立生成餐饮私域月度营销日历。用户提供品牌资料、固定栏目、推品计划、新品、会员活动、节日或门店节点，要求策划长期栏目、规划社群/朋友圈/1V1月度内容、设计待确认活动，或在确认后展开每日内容配置时使用。适用于“品牌大日历”“月度运营日历”“私域内容排期”“固定栏目策划”等餐饮场景；非餐饮行业不得触发，不要求先执行品牌初步策略或专项活动 Skill。
- **strategy-maker** — 企业战略制定工具（Corporate Strategy Maker）。当CEO或高管提出以下需求时触发： 制定战略、战略规划、战略诊断、战略审视、年度战略、三年规划、竞争策略、增长路径、 商业模式设计、战略迭代、战略执行方案、OKR制定、战略重点、业务方向选择。 适用场景：新公司战略制定、现有战略审视与迭代、特定战略议题深度分析、 年度战略复盘与更新、竞争应对策略、转型路径设计。 不适用：日常运营决策、单一产品功能需求、HR/财务...
- **teaching-illustration** — 面向中小学教师的教学图片生成与编辑技能。适用于课堂配图、板书、知识笔记、手抄报、小报、思维导图、时间轴、教学漫画、科学示意图、课文插画、词汇闪卡、看图写话、校园海报及图片修改。当用户提出画图、生图、配图、做小报、做知识图等教学图片需求时使用。不适用于视频、完整课件、交互组件及仅检索真实原图的需求。
- **technical-research-poc-validation** — 技术调研与方案验证候选版。当用户明确选择本版，并需要比较技术方案、判断是否保留或替换依赖、设计可行性实验（PoC）、复核调研或实测能否支持决策时使用。独立功能开发、线上事故处理和产物规范审查不在范围内。

### 研究/调研
- **academic-journal-submission-planning** — 围绕论文定位、期刊筛选、投稿准备、流程管理和审稿回复制定可执行方案。
- **airport-overnight-guide** — 调研全国任意机场航站楼内的过夜场地，生成含价格、位置、购买渠道、场景图、优缺点的分析表 HTML。当用户输入机场名想查机场内过夜/中转/赶早班机住宿攻略时调用（如'查一下浦东机场哪里能过夜'、'首都机场过夜攻略'）。
- **campus-club-advisor** — 当学生想探索适合自己的校园社团、核验指定学校的公开社团信息，或为已选社团准备报名与选拔时使用。根据兴趣、互动偏好、可投入时间、技能和目标给出可解释候选；不处理企业求职、升学选校、论文选题、心理测评、校园活动日程或社团负责人运营任务。
- **company-research-outline** — 为上市公司管理层会面、公司调研、业绩会和专题尽调准备中文调研问题。基于实际材料和最新披露识别关键未知，形成事实图表、递进问题及明确的逐题提问目的，交付紧凑、美观、可离线阅读的单文件 HTML。
- **competitive-analysis** — 调研竞品，对比其定位、宣传话术、内容策略以及市场影响力。适用于竞品分析、制作竞品对比卡、发掘内容缺口、对比功能宣传话术，或是制定竞争定位建议。
- **coordinate-group-assignment** — 帮助学生把课程小组作业拆成可验收任务，依据成员明确提供的信息提出待确认分工，或整合带归属、主张和证据的成员提交。用户讨论小组作业规划、成员分工或可追溯合稿时使用；不处理系统性学术检索、论文精读、正式引文核验、实际办公文件制作、远端任务与消息操作、日历写入或作业提交。
- **course-presentation-builder** — 当用户希望根据主题、笔记、论文或研究材料制作课程汇报演示文稿时，使用本技能；包括大纲、逐页文案、演讲者备注或答辩问答。
- **data-analysis-skill** — 面向实证社会科学的数据分析与可复现研究工作流，支持检查面板或截面数据、检索并核验可复现论文、映射分析步骤、生成 Python 与 Stata 分析代码以及整理回归表和学术图表。适用于用户明确要求基于自有数据匹配论文、复刻公开分析、设计固定效应、双重差分、工具变量或事件研究方案，或按期刊规范交付可审计分析产物的场景。
- **datapro-search** — Use when the user invokes $datapro-search, mentions DataPro Search, or asks for a focused search of academic literature, company registry records, company risk, securities and financial data, vehicle specifications, v...
- **dataset-generator** — Use this when the user wants to generate, normalize, verify, deduplicate, or export training datasets for Codex, Antigravity, or Claude Code from topics, URLs, reference material, web research, or existing JSONL/CSV f...
- **derivatives-research** — 针对上市期货和期权，核对合约、行权与交割规则，测算保证金及追保缺口，辨析基差、期限结构、隐含波动率与认沽认购比，或复核期权持仓、保护性结构和采购套保。适合合约规则、风险敞口与生命周期现金流研究；不用于商品供需分析、基金产品比较、严格统计回测或交易执行。
- **doubao-academic-evaluator** — 用资深审稿人和导师的眼光，对科研工作做"只看不改"的诊断。两类任务：一是评判研究想法值不值得做（打分、查新颖性、判可行性）；二是论文评审，给文章成稿挑硬伤、判断能不能投。只负责找问题、下结论、给修改方向，不替你写正文、不替你画图。要动手写作、搭结构、润色语言，请用姊妹技能 doubao-academic-polish。触发于"帮我看看这个想法""值不值得做""投稿前帮我审一遍""能不能投"。
- **doubao-academic-polish** — 学术论文正文写作、结构设计与语言润色总入口。完整起草、续写、扩写、补写或实质性修订各学科的中英文论文正文时，进入paper-write-zh或paper-write-en；只做提纲、结构诊断或重排方案时，进入paper-shape结构模式；只做忠实润色或不新增研究内容的中译英时，进入paper-shape润色模式。研究评价转/doubao-academic-evaluator；独立系统性文献调研转/doubao-literatur...
- **doubao-academic-researcher** — 通用学术文献调研Skill，面向研究者、学生和论文写作者在未锁定具体论文题目前摸清某学术方向、概念、机制、热点前沿、学术史或选题依据。执行系统检索、引用真实性核验、证据分级、主题聚类、交叉综合、争议与空白识别，产出结论先行、引用可追溯的结构化调研结果。触发于用户要求调研某方向、梳理研究现状或related work、查看最新进展、梳理热点前沿或学术史、找文献支撑、做选题依据、解释某概念或机制。只做文献调研与证据支撑，不产出摘要引言...
- **doubao-answer-with-medical-evidence** — 健康问题循证咨询，患者或家属提出健康或医学问题时使用，患者提问优先使用本技能，适用于需要围绕相关症状、疾病、检查、用药、治疗或预后问题，结合医学文献进行回答的场景。该技能会使用循证医学的思路全面分析患者表现，并提供相关关怀支持。医生与医疗从业者的提问改用doubao-clinical-decision-support技能，其余医学文献专业场景改用 doubao-medical 系列技能。
- **doubao-biomedical-data-query** — 生物医学专业人员查询或核对具体生物医学公开记录时使用，包括基因、蛋白、疾病与表型的名称、标识、表达和遗传关联；变异的规范命名、临床注释、肿瘤证据及人群频率；蛋白结构域与复合体、通路、相互作用、药物靶点和基因集富集；单篇文献、临床试验及科研项目；药物基因组学、美国药品说明书与编码、FDA 监管及不良事件记录、中国药品批准、医疗器械注册/备案和中文说明书。系统文献调研或综述改用 doubao-medical-literature-se...
- **doubao-clinical-decision-support** — 循证医学临床辅助决策 Skill。用户需要分析临床问题，解释临床表现，提供循证医学判断时使用，用于针对临床问题，结合病例资料，查阅指南和文献等循证依据，进行科学回答与诊疗决策，进行诊断鉴别、检查路径、用药安全、治疗比较、预后和风险分析，或需要基于病例情况整理生成病历、入院记录、住院病程和会诊记录等文书。医学文献检索调研改用 doubao-medical-literature-search，单纯报告解读改用 doubao-medic...
- **doubao-clinical-medication-assistant** — 医生或药师围绕药品进行提问，需要查询药品信息、医保编码，或进行剂量计算、相互作用评估、处方审核点评、医保用药审核时使用本技能，不适用于患者自身用药咨询。综合的诊疗决策改用 doubao-clinical-decision-support；药学论文检索改用 doubao-medical-literature-search；患者提问的用药问题改用 doubao-answer-with-medical-evidence。
- **doubao-clinical-summary-briefing** — 医护人员与医学生需要整理生成病历分析总结、临床案例报告、护理总结、工作总结、教学查房等汇报PPT或总结文档，以及医学教师需要完整医学教案、课程教学设计或病例教学准备材料时使用。常规临床诊疗决策用 doubao-clinical-decision-support；仅需主题文献调研与文献汇报用 doubao-medical-literature-search。
- **doubao-equity-research** — 面向 A 股、港股、美股及其他上市证券的专业股票研究与HTML 报告交付，覆盖基本面、财报前瞻与解读、盈利模型更新、市场预期、估值、股价与事件、催化剂与风险、同业比较、股票筛选、论点跟踪、组合风险、市场复盘及跨上市地相对价值。单家标的基本面请优先使用doubao-public-company-analysis；估值建模请调用 doubao‑finance‑model‑builder。
- **doubao-industry-analysis** — 研究一个行业或赛道的中长期基本面：测算市场空间，分析产业链利润分配、竞争格局、政策与技术驱动、景气周期、盈利质量及商业化路径。适用于行业专项问题和完整深度研究；不用于当日板块涨跌、单家公司研究、宏观事件点评或财报解读。
- **doubao-journal-format** — 用于对学术论文类 Word/DOCX 文档进行期刊、学校、会议或课程要求的格式排版与修复。当用户需要把论文原稿套用.docx 模板或明确格式规则、或提到论文排版、期刊投稿格式、学位论文格式、会议论文模板、时使用；如果同一请求同时包含论文 Word 排版和任何非排版任务，必须先停止并询问用户选择“只做格式排版”还是“作为复合任务拆分处理”，在用户明确选择前不得执行排版。不用于论文写作、润色、降重、翻译、代写、文献检索、补引用、验证引...
- **doubao-medical-education-communication** — 医疗工作者撰写或审核医学科普文章、生成新媒体科普图文素材，辅助进行患者沟通和教育时使用。支持医学热点选题、各平台文案、海报、口播稿和宣讲PPT生成。需要具体病例诊疗决策时改用 doubao-clinical-decision-support；以文献调研为最终目的时改用 doubao-medical-literature-search。
- **doubao-medical-literature-interpretation** — 医学文献解读 Skill。用户上传或提供医学论文、指南等资料的片段、网页链接、DOI、aka 文件链接、PDF、表格或图片，并要求解读、总结、分析、问答或对比时使用；先阅读内容并判断是否属于医学文献。面向医学领域文献资料，对已给定的一篇或一组医学论文、指南的 PDF、网页、摘要、段落、表格或图片进行总结、问答、逐篇解读、横向比较及方法学评价。需主动检索或扩展文献时改用 doubao-medical-literature-searc...
- **doubao-medical-literature-monitoring** — 医学进展跟踪，查询医学最新研究进展或需跟踪订阅医学领域进展时使用，用于开放式探索医学领域近期的最新进展。当用户提出“查询最新进展、订阅监控进展更新”等需求时，调用该技能跟踪相关医学主题的研究、预印本、指南/共识、监管、临床试验、会议和专业资讯进展，普通医学文献调研、综述或课题调研请用doubao-medical-literature-search 技能；基于具体患者或明确临床问题的诊疗分析请用doubao-clinical-dec...
- **doubao-medical-literature-search** — 医学文献检索分析 Skill。用户需要查找临床指南、论文研究，或要求检索主流医学数据库时使用，满足文献检索、领域综述、选题分析、考试学习、方法调研等医学文献场景需求。用于查找指南、共识和研究，或围绕医学主题、疾病、药物、干预及课题开展文献综述与课题论证，或用于协助撰写综述调研类论文。具体病例决策改用 doubao-clinical-decision-support，其他医学文献分析场景使用 doubao-medical 系列。
- **doubao-medical-literature-translation** — 医学文献翻译 Skill，面向医学领域文献资料翻译。用于英译中或中译英，覆盖论文、摘要、指南、临床试验、药品资料等医学文献的翻译需求；支持文本片段、指定章节、网页、PDF、飞书文件、文章全文的翻译，中译英只在不改变原意下使用常见医学学术表达。全文翻译默认创建飞书文档提供翻译结果，论文片段、短论文使用 quick answer 模式翻译后直接回答。仅做来源内语言转换，检索或综合多篇证据用医学文献检索技能，具体病例诊疗用临床诊疗与循证...
- **doubao-medical-protocol-design** — 医学科研助手。医护人员和研究者需要选题论证、科研基金申报辅导与申请材料修改、科研问题咨询、研究大纲、研究方案与实验设计、开题或立项等科研报告，以及医学论文撰写、按大纲成稿、参考范文结构写作、润色、修改、论文审稿、审稿意见回复、专利点挖掘、技术交底和专利草稿撰写修改时使用，按任务提供研究方法与文献支持，生成规范文档。仅需查找和梳理文献时使用 doubao-medical-literature-search；具体患者的诊疗决策使用 d...
- **doubao-official-doc** — 这是一个用于生成政企公文的专项 skill，任务是生成、改写和润色政企场景下的各类正式公文，输出符合机关公文语体和文种规则的正式文本。适用于中国各级党政机关对内对外发文场景，也适用于企业等各类法人主体和自然人主体面向公共部门撰写正式文件的场景。该 skill 不适用于非党政机关场景和非对公场景，包括但不限于企业内部业务管理文件、商业往来文电、市场和产业信息和研究报告、媒体文章、新媒体宣传稿、市场营销稿件，以及个人文学性创作、工作总...
- **doubao-paper-close-reading** — 用于用户提供一篇或少量学术论文后，进行专业深度精读，讲清研究问题、研究故事、方法或理论机制、关键证据、实验结果、可信边界、复现风险与研究启示，并生成高级 Markdown 报告。输出形式可选（对话直接输出或飞书文档），但深度精读的内容要求不变。用户要求"论文精读""深度解读""分析方法与实验""判断论文价值或局限"时使用。开放主题综述、单纯题录核验、论文代写或语言润色时不使用。
- **doubao-public-company-analysis** — 分析单一上市公司的商业模式、竞争地位、财务质量、估值与风险，形成可追溯、可复算的基本面判断。适用于公司速览、聚焦问题拆解、财务与现金流质量核验、隐含预期分析及单一公司深度研究；不用于多股批量筛选、市场热点事件传导、非上市项目评估或个人资产配置。
- **doubao-questionnaire-designer** — 用户研究与需求洞察,覆盖四大能力:①问卷设计(按调研目标产出可落地问卷,含试填优化,交付 Word/飞书文档);②访谈提纲(题量按诉求动态确定、含追问轮次/方向/触发条件的深访提纲);③开放题原声打标(五步工作流建立标签体系并批量标注);④定量问卷分析(仅需回收数据,自动识别题型、自动清洗、直接出关键发现/画像/详细发现/原声引用报告)。触发词:设计问卷、写问卷、满意度调研、NPS、访谈提纲、深访提纲、开放题打标、原声编码、VOC...
- **doubao-reference-audit** — 用于用户提交论文、学位论文或参考文献清单后，系统审查参考文献真实性、题录准确性、文内—文后对应关系以及正文主张是否得到被引文献支持，并生成专业、清晰、可直接指导修改的论文引用审计报告与飞书文档。用户要求“论文审计”“参考文献检查”“引用核对”“引用是否支持观点”“检查错引、过度推断或二手转引”时使用。开放主题综述、普通论文精读、论文代写或仅做语言润色时不使用。
- **doubao-research-proposal** — 用于国自然、国社科等基金申请、开题报告、博士后/人才计划、研究计划书等学术提案的撰写、审查和优化；当用户需要基于已有研究成果形成立项书、区分事实与 AI 建议、检查任务书一致性、补强论证逻辑时使用。
- **doubao-sentiment-tracker** — 当用户在网页端、电脑客户端或手机端需要进行舆情监控、调研、社交媒体反馈收集、用户评价、品牌声量追踪时使用。支持微博、知乎、即刻、脉脉、B站、抖音.等多平台的舆情搜索、内容筛选和原始帖子溯源。
- **doubao-shortvideo-writing** — 仅当用户明确需要3分钟以内的短视频分镜、拍摄脚本、逐镜头脚本、storyboard、镜头表、视频脚本表格，或需要把选题、口播稿、文案、产品信息、营销卖点、活动信息、已有脚本改成可拍摄的短视频分镜时使用。不要用于小红书图文笔记、公众号文章、论文/学术写作、翻译、润色、摘要、标题库、账号定位、直播话术、评论区话术、平台运营报告或无需镜头拆解的普通口播稿；即使用户说“使用这个 Skill/按这个 Skill 来”，也必须先判断是否需要可...
- **equity-technical-analysis** — 对股票或股票池执行可复算的技术诊断、技术条件筛选与信号后表现统计。当用户询问均线、MACD、背离、量价、形态、支撑压力、多周期冲突、按技术条件选股，或统计技术信号后续表现时使用；涉及已有持仓的具体买卖/仓位计划时转 portfolio-trading-decision，涉及显著性检验、参数寻优或可交易回测时转 quant-research。
- **exam-admissions-pathway-planning** — 当用户需要成人升学、中高考志愿、考研择校与复试调剂、留学考试申请的路径比较、预算和备考安排，或学术开题答辩的逐页讲稿与时长规划时使用。覆盖模考定位、冲稳保、唯一主申、有限考位和主备切换；不用于纯文件格式转换、临床诊疗、论文代写或非教育技术排障。
- **finance-research-report** — 券商研报撰写：从研究、标题结论大纲到成稿，产出券商级深度研究报告或研报正文段落，输出为深度报告模板排版的 Word（楷体_GB2312 + Tahoma、中文引号、来源可溯），并同时产出研究底稿 Excel（事实、来源、截图、活公式）。用户要求「研究一下XX」「写一篇XX的深度报告」「覆盖某公司」「写研报正文」「把观点写成研报」「做研究底稿 / 工作底稿」，或在投研语境（行业研究、公司研究、点评）下要求产出 .docx / .xl...
- **fixed-income-research** — 核算债券、回购、同业存单和现金管理的收益率与利差，核验可转债条款状态，或评估债券组合的久期、DV01、现金流和约束下的再平衡。适合个券估值与信用证据复核、城投区域与平台分析、固收组合风险研究；不用于基金产品比较、衍生品套保或具体持仓交易指令。
- **fund-etf-research** — 公募基金和ETF的产品发现、母基金/共同组合与份额去重、同类比较、单只尽调、持仓重合和风格穿透。当用户比较ETF/联接A-C-E份额、费率与跟踪质量、折溢价和流动性，或分析经理变化、规模、持仓重合与行业风格时使用。
- **global-ad-creative-advisor** — 出海广告公开情报探查（广告主视角，基于公开信息查询）。当用户需要为出海 App、游戏、电商或工具产品围绕产品×地区做同类型产品数据扫描、官方广告透明库付费素材查询与搜索词采集、内容平台近 7 天原生热点探查，或对公开素材/热点做结构化拆解与模式分析时使用。覆盖海外买量同类型产品调研、广告透明库查询、跑量素材模式、搜索词包、地区原生热点；只查公开信息，不产出广告创意、分镜文案与成片。
- **goudan-topic-research** — 我们基于200多场深度基金经理访谈，形成了不同维度不同洞察的研究框架，这个版本把框架拼成报告之后，先把正文写成 md，把结构和文字都改定，再把正文变成可双击打开的单文件网页，然后按图型登记数据并生成可交互的定量图表与定性示意图，最后查事实、重建交付。用户提及"狗不扯蛋专题研究"，或者明确要求报告用 HTML 呈现时调用该技能，同时把要研究的那个问题（最好是一句话）写在对话里。
- **hcp-evidence-analysis** — 基于医院、学会、公开文献与研究记录核验医生身份、学术画像和相关观点，生成首访、复访、售前或KOL比较所需的有来源准备稿，不推测真实处方或私人信息。
- **hv-analysis** — 使用横纵分析法研究产品、公司、概念、技术或人物，纵向追溯发展历程，横向比较竞品或同类，并生成 PDF 研究报告。当用户要求横纵分析、深度研究、调研或竞品分析时使用。不要用于简单名词解释、公众号写作或纯标题摘要。
- **medical-case-authoring** — 将诊疗指南或医学文献转为可交互的教学病例与试题，提炼临床观念，设计循证解析和认知卡点选项，默认用随包脚本生成单文件HTML互动病例；用户明确指定Word/PPT或既有模板时保留其格式。
- **paper-craft-master** — 帮助已有研究问题、论文材料或实证结果的社科研究者诊断、起草与修改中英文实证论文，覆盖信息收集、IMRaD 章节组织、文献与假设论证、结果汇报、讨论及表达润色。适用于量化、实验或准实验论文的全文和单节写作请求；不用于纯理论、质性、元分析、统计计算或演示文稿制作。
- **paper-review-assistant** — 从目标期刊审稿人视角评审社会科学论文草稿，支持全文或单节诊断、按需逐节 10 分制评分、目标期刊与相似论文检索比对、P0/P1/P2 修改清单和投稿策略。用户要求投稿前评审、审稿人视角诊断、论文逐章评分、期刊匹配、对标已发表论文或制定投稿前修改计划时，应主动使用；不用于纯语法润色、翻译、rebuttal、研究计划或统计分析。
- **patient-education-review** — 审核患教文章、用药指导和疾病科普等内容，完成严重问题、科学性、出版规范、语言风格、医学逻辑、参考文献六维度审核及数据一致性核验，以Word原生批注、高亮和审核结论表交付，不代替发布决策。
- **pm-survey-designer** — 设计高质量调研问卷。当用户说"设计问卷"、"做个调研"、"帮我出份问卷"、"用户调研"、"满意度调查"、"NPS问卷"、"市场调研"、"需求调研"、"问卷设计"、"survey design"， 或者用户描述了一个调研目标但还没有结构化的问卷时，使用这个 Skill。 也适用于：用户上传了已有问卷要求优化/查偏差/补充题目；用户说"帮我检查这份问卷有没有问题"；用户需要设计 A/B 测试问卷、焦点小组访谈提纲、NPS/CSAT/C...
- **quant-research** — 将明确研究假设转成可复现的因子、事件或组合研究，覆盖 point-in-time 数据、可成交回测、成本容量、样本外隔离、稳健性、版本恢复与独立验收。当用户要求因子 IC/分层、策略回测、事件研究、参数敏感性、版本复现或容量分析时使用；当前技术诊断转 equity-technical-analysis，持仓动作转 portfolio-trading-decision。
- **reference-curation** — 整理参考文献，核验 DOI 与元数据，输出带证据、冲突、待核实标记的规范结果与引用草稿；支持 BibTeX/JSON/JSONL 书目整理，不做全文下载、会议纪要、论文代写、绕过受限数据库。
- **report-to-ppt** — 将 Markdown 格式的报告自动转换为 PPT 演示文稿。智能提取报告中的标题、关键信息、图表描述，生成结构清晰的幻灯片。适用于调研报告、咨询报告、市场分析等文档的快速 PPT 化。触发条件：用户提及"报告转PPT"、"Markdown转PPT"、"生成演示文稿"、"做PPT"等关键词，且已有 Markdown 报告文件。
- **research-idea-refiner** — 将宽泛、模糊或尚未成形的学术研究想法逐步聚焦为清晰、可检验且具有潜在理论贡献的研究问题，并通过六阶段流程完成诊断、澄清、方向比较、初步文献验证、定稿与门禁检查。适用于博士论文或课题申报选题、研究方向聚焦、研究空白识别及研究问题打磨；不用于替代完整文献综述、直接研究设计或审稿意见回复。
- **research-study-designer** — 面向社会科学实证研究的研究设计助手，将已明确的研究问题转化为可核验的文献证据、research gap、方法选择、可行性评估及实验/问卷研究方案。适用于论文开题、课题申报、实验序列、问卷模型、样本与分析计划设计；当请求仅是模糊选题、纯文献检索、纯质性研究、数据分析或语言润色时不触发。
- **sector-research-studio** — 编制专业中文行业研究与行业一页纸，用充分的文字论证解释行业结构、变化机制、竞争差异和企业经营，配以适合数据关系的图表，交付高信息密度 HTML。用于完整行业研究、趋势研判及行业速览；投资分析按任务加入，单项事实查询或教学演示不属于默认任务。
- **spss-analysis-workflow** — Use when the user asks for SPSS statistical analysis from data files, Excel, SPSS output, or screenshots, especially with keywords such as SPSS语法, 变量名核对, 问卷量化, 缺失值处理, 统计方法选择, 论文返修, 结果不一致, or 截图报错.
- **statistical-analysis** — Guided statistical analysis for research data - test selection, assumption checking, effect sizes, power analysis, Bayesian alternatives, and APA-formatted reporting. Use whenever a user wants to compare groups, test...
- **statistical-problem-formulation** — Formulate statistical research problems with formal notation, target parameters, assumptions, hypotheses, evaluation criteria, and theory targets.
- **student-organize-lecture-notes** — 把课堂录音或转写、课件/PDF、图片、扫描件、板书、手写笔记和零散文本整理为可追溯的结构化学习笔记，并生成课前预习卡、复习清单和主动回忆题。用于图片 OCR、手写识别、多源课堂资料合并和嘈杂转写修复；不用于会议纪要、仅转写音频、论文写作或代做作业。
- **technical-research-poc-validation** — 技术调研与方案验证候选版。当用户明确选择本版，并需要比较技术方案、判断是否保留或替换依赖、设计可行性实验（PoC）、复核调研或实测能否支持决策时使用。独立功能开发、线上事故处理和产物规范审查不在范围内。
- **theory-paper-reader** — Explicitly invoked workflow for reading a formal economics, finance, accounting, management, or organizational-economics paper from PDF or Markdown (including MinerU output); teaches the model to an empirical research...
- **travel-guidebook** — Create beautifully designed travel guidebook PDFs from trip itineraries. End-to-end workflow from deep research to Playwright PDF export, featuring zero AI-generated images, Tabler Icons, inline SVG decorations, and C...
- **verify-and-match-citations** — Use when the user needs 参考文献核验、引文匹配、文献检索补充、DOI核对、摘要提炼、替换引用、论点找文献、PubMed核验或本地PDF文献核查，并需要可审计的书目信息与论点支撑判断。

### 营销/内容运营
- **activity-router** — 用户发来豆包端内运营活动的口令时使用：先判断命中哪个活动，再按该活动的说明执行。当前活动：同款工作台，口令「豆包豆包，我想要xxx」。不是活动口令的消息不使用本技能，包括普通的创建、修改工作台请求和没有「豆包豆包」开头的「我想要…」。
- **build-club-recruitment-kit** — 为校园社团负责人按需制作招新流程、宣传文案、宣讲稿、选拔题、群公告、摊位话术或排班。适用于负责人策划或起草招新物料；不用于报名者备试、企业招聘、非招新运营、图片设计及实际发送或写入外部系统。
- **campus-club-advisor** — 当学生想探索适合自己的校园社团、核验指定学校的公开社团信息，或为已选社团准备报名与选拔时使用。根据兴趣、互动偏好、可投入时间、技能和目标给出可解释候选；不处理企业求职、升学选校、论文选题、心理测评、校园活动日程或社团负责人运营任务。
- **clarify-then-script** — 用于口播、短视频或投流脚本请求中受众、卖点、平台、时长、合规要求或参考素材缺失，无法可靠开写的场景。不用于账号运营策略、完整视频制作或信息已经充分的简单改写。
- **competitor-marketing-analysis** — 通过公开信息收集与分析，研究品牌、产品线、具体产品或平台账号的营销竞争差异。当用户需要营销竞品分析、品牌传播对标、账号内容打法比较、竞品营销拆解或标杆借鉴时使用；支持以营销对标为目的研究单个标杆，也支持用户未指定竞品时选择可比对象。不用于纯功能或技术对标、参数选购、投资研究、单纯热点盘点或舆情收集，以及仅需文案或物料创作、改写的任务。按需交付飞书或 HTML 报告。
- **compliant-customer-scripts** — Use when the user asks to 撰写、改写、优化或演练销售、客服、报价异议、营销卖点、健康产品、财富规划、税务/法规、直播脚本、FAQ 或跟进回复，并提到“客户话术”“合规表达”“报价异议”“营销卖点”“健康产品”“事实核验”“风险提示”“可复用回复”，或要求兼顾事实准确、风险边界与可直接使用的表达。
- **content-brief** — 生成可直接交给写作者执行的SEO内容简报，覆盖关键词、搜索意图、页面大纲、字数建议、内链、CTA与内容缺口。
- **create-seedream-product-posters** — Turn one casual product photo into a planned, polished Chinese or English commercial poster with Seedream 5.0 Pro. Use when the user asks to 策划商品海报、商品图生海报、电商主图、促销长图、新品发布图、英文海报、English product poster、campaign poster, o...
- **creator-content-calendar** — 为个人创作者规划30天多平台内容日历，融入支柱主题、SEO、钩子、CTA与节奏建议，并说明每日内容目的。
- **cross-border-travel-planning** — 为跨境机票/铁路/住宿/签证/过境/预算/复盘/三方案对比聚合与核验信息，产出完整主工件；需配合联网检索能力使用。Use when the user needs 跨境出行与差旅规划、复盘、三方案对比、预算勾稽或入境合规核验；港澳台↔大陆仍视为跨境；纯国内行程走降级分支；本 Skill 不执行出票/订房/退改/值机/日历同步。
- **derivatives-research** — 针对上市期货和期权，核对合约、行权与交割规则，测算保证金及追保缺口，辨析基差、期限结构、隐含波动率与认沽认购比，或复核期权持仓、保护性结构和采购套保。适合合约规则、风险敞口与生命周期现金流研究；不用于商品供需分析、基金产品比较、严格统计回测或交易执行。
- **doubao-app-builder** — 统一处理全栈网页应用开发，包括数据库功能、后端服务、API、多角色权限、构建运行和发布部署（单页html禁止使用这个skill）。也支持基于已有应用新增需求、调整页面、修复 Bug、分析源码、排查运行错误和查询运营或发布状态。当用户明确点名「妙搭」时必须使用，未点名「妙搭」时按上述条件判断
- **doubao-coding-optimize-performance** — 当任务的裁决标准是可测量的性能指标（延迟、吞吐、CPU、内存、I/O、竞争、启动时间、扩展性）时使用：解释 profile/benchmark、建立可重复基线、定位瓶颈机制、验证单变量优化、建立性能回归守卫。用户问为什么慢、能否更快、内存为何增长、优化是否有效、如何 profile 或压测时触发。不用于普通功能调试、无测量的一般方案设计或代码审查；组合任务只处理性能子问题。
- **doubao-creative-design** — 用于简单的图片生成、编辑及商业、品牌、社媒、电商与知识的视觉创作，支持复刻、系列延展、多比例适配；覆盖海报、长图、详情页、画册、故事图像创作、简历、科普说明、Logo、VI、IP、包装和品牌应用物料。
- **doubao-creative-video** — 当用户需要通用视频生成、视频创作、视频提示词规划或文生/图生视频时使用，包括创意视频、长视频规划、产品广告、商品广告、UGC 口播/带货/信息流视频、品牌 TVC、企业宣传片、商务视频、品牌形象片、产品功能介绍、知识讲解/科普/操作教程视频、门店服务/文旅推广视频、带旁白视频，以及带参考素材的视频生成。只有用户明确提出短剧、微电影、剧情短片、影视短片、动画短片、动态漫、分集剧情、长篇剧本或等价剧情影视制作场景时，才应调用 doub...
- **doubao-cross-border-growth-content** — 依托实证依据开展跨境电商内容运营，覆盖短视频与直播脚本、用户原创内容（UGC）或达人创作简报、多语言字幕、本地化内容切入点、图文 / 视频创作简报、内容排期表、引流钩子矩阵、创意测试、Spark 或达人内容复用以及制作交接。
- **doubao-customer-service** — 面向电商商家及客服团队，生成在线文字客服的可执行处理方案和正式交付文档。适用于客户回复、售前咨询、催发货、物流履约、退换货、质量问题、补偿争议、差评投诉、私聊舆情询问、聊天截图分析、客服标准流程、权限矩阵、升级规则和自动客服配置。不适用于消费者个人购物咨询或维权建议，也不适用于电话客服、线下接待、媒体公关、客服培训质检、真实系统操作或法律责任最终认定。
- **doubao-ecommerce-compliance-tax-logistics** — Cross-border ecommerce compliance, tax, IP, customs, tariff, HS code, fulfillment, warehousing, China import, and clearance workflow for marketplace and independent-store sellers. Use when the user asks whether a prod...
- **doubao-ecommerce-design** — 用于电商主图、商品视觉、促销图、Banner 和商品详情页（长图、分屏、A+）的创建、编辑与复刻。支持商品身份保留、卖点与逐屏规划、多尺寸延展，以及完整图片或可编辑 HTML 交付，包含澄清、素材管理、design-cli 与交付校验。
- **doubao-ecommerce-proposal** — 面向电商商家、品牌和店铺运营团队的活动策划技能。用于生成、改写、优化完整电商活动策划方案，并默认交付一份已经本地落地、可用浏览器打开验证的 HTML 网页版方案。覆盖淘宝/天猫、抖音电商、京东、得物、拼多多、小红书、Amazon、TikTok Shop、Shopee、Lazada、eBay、Shopify/独立站等平台的节点大促、店铺活动、平台活动、直播间活动、品类活动、品牌日、上新、清仓、会员复购、内容种草到成交、站内外联动与跨...
- **doubao-finance-model-builder** — 根据A股、港股、美股上市公司的财务数据，或用户给定的经营与收购假设，搭建或倒算三表预测、预算、DCF、反向DCF、LBO及可比公司估值模型。适合测算企业价值与回报、反解达标所需的增长率或收购价，以及组合建模；不用于仅解读财报、查询行情、解释术语、自动下单或文档排版。
- **doubao-headlines-calendar** — 跨平台内容生成、改写、评估和A/B测试标题，并结合账号定位、受众、产能和节点规划可执行的周度或月度内容选题日历。用于爆款标题、多平台标题适配、标题优化、标题拆解、A/B标题、周选题、月度排期、栏目规划、热点日历和新媒体内容策划；不用于直接写完整文章、小说、脚本、PPT或其他成品。能力范围外或多意图任务先说明边界并提供可转化、分模块交付方案。总标题数不超过30个。短任务直接对话输出即可，长日历或需要分享时才建飞书文档。
- **doubao-listing-localization** — Cross-border ecommerce Listing and Product Optimization for Amazon, TEMU, Walmart Marketplace, TikTok Shop, Shopify, AliExpress, Etsy, Google Shopping, Shopee, Lazada, Ozon, and other marketplace or independent-store...
- **doubao-marketing-hotspot** — 营销热点策略师。当用户主意图是营销热点研究、近期品牌/产品传播洞察或热点借势策略时使用，涵盖社会、社媒、行业与消费趋势分析，以及服务于借势判断的Campaign和口碑研究。先交付有证据的热点汇总、分析和策略指导，仅在明确要求策划时叠加可执行方案；默认以图文飞书文档/Lark Doc交付。不用于独立文案/标题/海报/视频、无热点关联的营销全案或政策解读等。
- **doubao-marketing-material-review** — 营销素材审核。当用户上传待审核的广告宣传语、营销海报、社交媒体推广文案、直播话术等营销素材时，从虚假宣传、夸大宣传、绝对化用语、比较广告、引证数据真实准确性、价格违规、有奖营销、知识产权、风险行业违规宣传（如金融、医疗、三品一械、教育等特殊监管行业）、数据对外披露、不当承诺或表达等维度开展全面审查与风险扫描，对违规点归类、逐条分析判断并直接给出修改建议。当用户提到"营销素材审核""广告文案合规审查""宣传语合规""看看这段宣传/文...
- **doubao-marketing-plan** — 首席营销策划官。用于生成、改写、优化并默认以飞书文档/Lark Doc 交付，以首席营销策划官的全域营销能力，把用户模糊的业务诉求转化为资深操盘手会交付的实战级方案。
- **doubao-medical-education-communication** — 医疗工作者撰写或审核医学科普文章、生成新媒体科普图文素材，辅助进行患者沟通和教育时使用。支持医学热点选题、各平台文案、海报、口播稿和宣讲PPT生成。需要具体病例诊疗决策时改用 doubao-clinical-decision-support；以文献调研为最终目的时改用 doubao-medical-literature-search。
- **doubao-multiplatform-rewrite** — 基于用户提供的已有素材（母稿、文章、新闻稿、活动稿、产品稿、报告摘要、访谈素材、口播稿、散乱素材等），改写成可发布的多平台分发版本，标准场景为≥2个平台，有素材的单平台改写也可支持，覆盖微信公众号、短视频脚本、微博等平台。当用户提到"一稿多发""多平台分发""内容矩阵""跨平台改写""同一内容发多个平台""分发执行包"，或提供母稿并说"适合不同平台""不同平台都能发""平台化处理""适合平台传播""改成某平台版"时触发。不适用场景...
- **doubao-newmedia-writing** — 用于生成、改写、优化中文新媒体内容，覆盖微信公众号文章、3 分钟以内短视频分镜脚本，以及上述类型的复合创作方案。短任务直接对话输出即可，长内容或需要分享时才建飞书文档/Lark Doc。
- **doubao-novel-writing** — 用于网文小说创作、改写、续写、诊断、卖点包装、市场调查和编辑视角分析。当用户需要写或优化开篇、第一章、前三章、章节正文、大纲、设定、人设、CP、情节桥段、简介、导语、投稿文，或要求分析相似网文、研究题材市场、拆解公开作品、模拟网文编辑审稿、制定连载规划时使用。适用于女频、男频、短篇、长篇、爽文、甜宠、悬疑、玄幻、末世、无限流等网文任务。不用于范文批量入库、小说素材库维护、小红书运营或非小说类写作任务。
- **doubao-oceanengine-adops-agent** — 字节UG自动化投放Agent 的巨量引擎只读盯盘与数据分析 Skill。适用于查询已授权账户报表、分析核心投放指标、识别长尾候选和诊断效果问题；使用官方 Remote MCP，只输出观察与建议，不创建、暂停、开启、删除或调整广告。
- **doubao-official-doc** — 这是一个用于生成政企公文的专项 skill，任务是生成、改写和润色政企场景下的各类正式公文，输出符合机关公文语体和文种规则的正式文本。适用于中国各级党政机关对内对外发文场景，也适用于企业等各类法人主体和自然人主体面向公共部门撰写正式文件的场景。该 skill 不适用于非党政机关场景和非对公场景，包括但不限于企业内部业务管理文件、商业往来文电、市场和产业信息和研究报告、媒体文章、新媒体宣传稿、市场营销稿件，以及个人文学性创作、工作总...
- **doubao-poster-design** — 用于活动、宣传、招聘、科普、榜单、人物简介、社媒封面、主视觉 KV、喜报、节庆海报及通知公告、邀请函的创建、编辑与复刻。海报上传参考图时用 image-edit 参考生成；普通单张默认完整生图，长图、套图或明确可编辑走 AI + Coding，参考图不触发代码路线。
- **doubao-product-content** — 面向电商商家、品牌和店铺运营者，生成或优化用于商品经营的标题、详情文案和商品页静态图片。
- **doubao-product-selection** — 面向电商商家、卖家和经营团队的选品与品类机会分析技能。根据商家的预算、目标平台、货源优势，按“市场需求×竞争度×利润空间×季节性×复购率”五维打分，输出3-5个候选品类及切入建议。适用于新手商家不知道卖什么、老商家想拓新品类、想判断某个品是否值得进货的场景。
- **doubao-shortvideo-writing** — 仅当用户明确需要3分钟以内的短视频分镜、拍摄脚本、逐镜头脚本、storyboard、镜头表、视频脚本表格，或需要把选题、口播稿、文案、产品信息、营销卖点、活动信息、已有脚本改成可拍摄的短视频分镜时使用。不要用于小红书图文笔记、公众号文章、论文/学术写作、翻译、润色、摘要、标题库、账号定位、直播话术、评论区话术、平台运营报告或无需镜头拆解的普通口播稿；即使用户说“使用这个 Skill/按这个 Skill 来”，也必须先判断是否需要可...
- **doubao-social-marketing-design** — 用于小红书、公众号、朋友圈、抖音等平台封面、营销配图、轮播套图与连续长图的创建和编辑。支持逐页规划、系列一致性、多平台适配及可编辑文字，包含澄清、素材管理、design-cli 与整套交付校验。
- **doubao-tiktok-ads-expert** — 当用户需要在 TikTok Ads 平台搭建广告系列、广告组和广告创意，或进行批量状态、预算、出价及重命名调控时使用。基于平台已绑定的 TikTok Ads MCP 工具，支持 Campaign 到 Ad 的全链路搭建及批量运营操作，授权由平台统一管理。
- **doubao-wechat-writing** — 生成、润色、改写、策划和评估非商业微信公众号文章，并在用户明确要求时上传至微信公众号、保存草稿、发送预览或发表。写公众号稿、标题、排版、配图、文章评估，或要求上传、预览、发布到微信公众平台时使用。正式成品先以飞书在线文档交付。
- **douyin-live-inspect** — 抖音直播实时质检与视频单项、批量质检，识别画面、话术及内容风险。支持按品牌或账号名查找抖音直播间，按直播间和日期查询本机历史报告中的商品、报价与二创片段；交付质检报告及含评分的内容复盘与优化建议。
- **douyin-live-qc** — 抖音直播录屏抽查与主播话术质检。抖音支持按账号或品牌搜索。确认目标与时长后交付录屏和妙记，按用户选择的画面、话术、SOP 或售后价格范围生成飞书报告。
- **ecom-copilot-product-detail-skill** — 用于豆包电商商品详情页中的继续追问场景。当用户基于当前商品详情页询问价格优惠、是否划算、尺码规格、材质参数、物流发货、服务保障、评价口碑、差评风险、适用建议、与前序浏览商品对比，或要求基于当前商品做搭配推荐、同款/类似款推荐、平替推荐时触发。订单、退款、售后进度、物流单号等交易履约问题不使用本技能。
- **ecom-copilot-search-res-skill** — 用于豆包电商搜索结果页中的继续追问场景。当用户基于当前搜索结果页继续找商品、调整筛选或排序、缩小范围、找平替、找同款或类似款，或追问页内商品详情、优惠、尺码、材质、服务、评价，或查询订单、发起售后时触发。
- **ecommerce-consumption-journal** — 为已支持的电商平台采集或导入用户授权的成功订单与真实商品图片，筛除私密内容，从购买变化回看人生阶段，生成带照片拼贴、阶段档案、订单日历及可编辑计划的离线手帐。用于购物记录回看、续采和网页改版；先识别平台，不支持的平台立即返回，不执行交易。
- **ecommerce-visual-copywriting** — 将商品资料、包装与资质、目标平台、目标人群和视觉参考转成可直接执行的电商视觉方案，包括转化策略、Campaign Style Lock、主图/详情页/Listing/A+ Storyboard、图内文案、设计说明、生图 Prompt、证据与合规审查。适用于淘宝、天猫、京东、拼多多、抖音小店，以及 Amazon、Shopify、TikTok Shop、Temu、Shopee、Lazada 等电商场景；当用户提到主图、详情页、List...
- **generate-premium-promo-kit** — 将商品文档、品牌规范、产品图片、Logo、节庆/周年庆/购物节等促销脑暴文档或飞书群聊自动转成带完整宣传语、Logo、优惠信息与CTA的高端时尚品牌静态宣传物料包。用户说“豆包帮我生成促销活动的全套物料”、要求先出Brief再生成活动KV、电商图、社交海报或邀请函时使用；支持读取企业上下文、按活动意图策划文案、固定调用Seedream 5.0 Pro生成视觉、叠加准确品牌与文字层、执行成品质检，并将Brief和全部宣传物料汇总到飞...
- **global-ad-creative-advisor** — 出海广告公开情报探查（广告主视角，基于公开信息查询）。当用户需要为出海 App、游戏、电商或工具产品围绕产品×地区做同类型产品数据扫描、官方广告透明库付费素材查询与搜索词采集、内容平台近 7 天原生热点探查，或对公开素材/热点做结构化拆解与模式分析时使用。覆盖海外买量同类型产品调研、广告透明库查询、跑量素材模式、搜索词包、地区原生热点；只查公开信息，不产出广告创意、分镜文案与成片。
- **healthcare-compliance-review** — 审核医药推广内容，按L1基础内容安全、L2医疗行业规范、L3企业规则及AE不良事件信号进行筛查，输出风险等级、依据、修改建议和完整改写稿，并区分通用推断与企业规则。
- **home-network-optimizer** — 家庭宽带与 Wi-Fi 排障：先摸清拓扑（光猫、主路由、AP／Mesh 节点、交换机、回程方式），再按证据逐项核对 IP 与网关、无线协商速率、信道拥塞、双 NAT、桥接与 AP 模式、访客网络、DHCP 保留与路由安全项，每次只改一处并复测；覆盖「穿墙差」「有人蹭网」「光猫拨号还是路由拨号」「要不要上软路由」这类判断。用于家里网慢、掉线、某些房间没信号、智能家居连不上、换了路由器不会配。只做诊断与设置建议，不猜运营商超管密码、不...
- **html** — 专门设计、生成和修改可直接在浏览器中打开的 HTML 页面或已发布的 doubao-html 链接。交付物以独立 .html 文件为主，可包含内联或本地 CSS、JavaScript，支持页面布局、视觉样式、交互效果、响应式适配、组件设计和内容展示。适用于静态网页、单页展示、活动页、原型页、HTML 模板及页面片段。不处理前后端工程、应用框架、服务端接口、数据库、用户系统、构建部署或运营数据。
- **hv-analysis** — 使用横纵分析法研究产品、公司、概念、技术或人物，纵向追溯发展历程，横向比较竞品或同类，并生成 PDF 研究报告。当用户要求横纵分析、深度研究、调研或竞品分析时使用。不要用于简单名词解释、公众号写作或纯标题摘要。
- **jimeng-drama** — 支持普通短剧、漫剧与电商短剧（剧情带货、品牌植入和商品拟人广告）。创作短剧、漫剧或有角色和台词的剧情视频时，从剧本写作、角色与场景设计、分镜预演到视频生成和成片后期，各环节都优先使用本技能，也可单独完成其中一项。可从创意、已有剧本或小说起步，批量选题、按不同方向分别写剧本、写分集大纲、修改单集或做剧本医生诊断，支持纯文本交付。可生成角色三视图、场景图、道具图和分镜图，拆镜头、写视频提示词、做白模预演，也可按已有分镜试拍、审片、局部...
- **launch-marketing-ppt** — 上传产品图，说清卖什么、卖给谁、想让人干嘛，经「卖点分析 → 画面方案 → 页级框架 → 素材 → 成稿」产出一整套发布会级、可编辑的 .pptx，并带黑场扫光、3D 展示、爆炸拆解、点击切换规格等特效。用于新品发布会 PPT、产品营销演示、客户提案；不用于内部汇报稿、单张海报、单条文案、纯排版美化，也不用于只要大纲文字的场景。
- **live-clip-studio** — 电商直播录屏自动切片成标准化引流短视频。输入直播录屏素材（本地视频文件或目录），完成语音转写、信号层+关键词层+AI语义层三层高光识别（自动过滤中控旁白、只保留主播讲款），按"一个快闪子切片一个卖点"切割、0.2秒淡入转场拼接、1.2倍速（人声不变调、音画对齐）、底部居中主字幕与卖点关键词高亮，输出12秒以内"封面+价格钩子+讲款+封底"结构的竖屏成片，支持封面/封底/BGM/局部马赛克等可选项，规格按平台（抖音/视频号/小红书/...
- **local-life-service-aigc-video** — 抖音生活服务商家专用AIGC宣传视频生成技能。当已确认是抖音生活服务商家，且需要结合经营数据（团购、评价、门店信息）生成到店推广视频时使用。包括探店视频、种草视频、团购推广视频、门店引流视频。通用视频/企业宣传片/产品广告/UGC视频走 doubao-creative-video，本技能不处理非生活服务商家的通用视频需求。
- **local-life-service-business-report** — 抖音生活服务商家运营分析技能。根据商家抖音数据，生成报纸头版风格的HTML经营分析报告。触发场景：生成商家运营报告、商家经营体检、/local-life-service-business-report 等。不用于仅做商家对比（转 local-life-service-peer-comparison）或不以商家经营报告/自查页为目标的通用离线分析。
- **local-life-service-holiday-business** — 为抖音生活服务商家制定节日经营方案，覆盖各类法定节日、节点以及品牌周年庆等自定义节点。通过已登录页面的 DOM 读取生意经与来客数据，完成节日消费机会、商品套餐、内容、同行与投流诊断，输出文字建议、结构化数据和只读 HTML；不执行改价、商品、投放、活动或视频变更。
- **local-life-service-hot-find** — 抖音生活服务热点查找技能。为抖音生活服务商家生成一页 HTML 热点报告，直接推荐商家相关的热点选题、内容打法和可挂商品。触发场景：商家热点选题、同城热点推荐、内容机会选择、挂品建议。不用于宏观金融热点、社会热点追踪、品牌舆情监控（分别走通用热点/舆情类能力）。
- **local-life-service-peer-comparison** — 解读抖音生活服务商家的同行对比页面，形成经营判断、商品或渠道取舍、行动试验，以及飞书文档版或手机可读网页版报告。支持直接使用用户提供的同行页摘录与数据简答；不用于全量经营体检、纯热点选题或与同行页无关的原始明细离线分析。
- **local-life-service-product-edit** — 抖音生活服务商家商品信息编辑（改品）。用于已上架或审核驳回商品的修改单、可粘贴修订稿、运营通知、字段核算，以及明确受托后的后台编辑。依据所给材料交文字；实际代操作时核验登录主体与商品、读取字段能力、确认修改、写后回读，需提交审核时单独确认。新建、下架、恢复售卖、删除商品、订单或退款不适用。
- **marketing-material-generator** — 基于飞书多维表格的电商营销素材自动化生成工具。当用户需要为商品生成全套营销素材、产品精修图、细节特写、详情页设计、场景图、动态视频，或提到"营销素材"、"商品图"、"精修"、"详情页"、"白底图"、"场景图"、"Cinemagraph"时使用。支持从飞书Base读取产品信息，自动完成5个环节的素材生成并回写到表格。
- **mfg-warehouse-ops** — 诊断制造仓储运营与库位管理，评估收货、上架、补货、拣选、盘点、空间利用和 WMS 规则。
- **pipeline-outbound-account-growth** — 对CRM锚定或用户给定的账户/线索集合完成公司研究与字段补全、账户信号、可解释优先级、拓客草稿、管道健康、确定性forecast及扩建保有，输出管道拓客与账户增长经营包。CRM和Sales Intelligence连接器只负责真值读取、字段来源、映射与受控动作，不作为业务Skill。
- **pricing-strategy** — When the user wants help with pricing decisions, packaging, or monetization strategy. Also use when the user mentions 'pricing,' 'pricing tiers,' 'freemium,' 'free trial,' 'packaging,' 'price increase,' 'value metric,...
- **private-domain-marketing-operations** — 基于用户授权和生命周期信号设计私域分层、内容触达、社群服务、转化培育、留存召回和实验复盘。
- **project-management-studio-operations** — 专注工作室日常效率、流程优化和资源协调的运营管理专家，让所有团队都有好用的工具和顺畅的流程，保证事情稳定推进。
- **recruitment-ops-offer-analytics** — 管理招聘专属政策、候选pipeline当前态与卡点、Offer草案/审批/发送门禁、Offer接受率等实时招聘运营指标，以及Accepted交接；当用户需要招聘进度、录用条款组装、签约前保温或招聘运营指标时使用。不承担Accepted后的完整入职、全员薪酬、绩效、组织规划、全员政策或跨生命周期人才分析。
- **seedance-real-selling-video** — Seedance 2.5 真人感出海 AI 带货视频技能，整合「去 AI 感」与「去广告感」双向优化。四大真实感支柱（混合光源、生活杂物、毛孔纹理、手机拍摄）+ 六条核心补丁语句 + 负面轰炸 + 三段锁定 + 结尾质量指令区块 + 15–25 秒带货四段式脚本。当用户需要：(1)做 AI 真人带货 / UGC 口播 / 种草视频，(2)让 AI 视频更真实更像手机实拍、降低 AI 味和广告感，(3)排查塑料皮肤、崩手多指、眼神闪...
- **shopaholic** — 专为希望借助 AI 在中国大陆主流电商平台（淘宝、天猫、京东、拼多多、抖音电商等）进行理性消费的用户打造的循证购物决策顾问。遵循“先证据后观点、先澄清后推荐、先排除后排序”原则，支持两阶段画像萃取与交付视角自适应、防御性全谱系扫描、双轨证据分档与四维代价守恒闭环。
- **siyu-calendar** — 仅用于餐饮行业品牌（含餐饮连锁与单店），独立生成餐饮私域月度营销日历。用户提供品牌资料、固定栏目、推品计划、新品、会员活动、节日或门店节点，要求策划长期栏目、规划社群/朋友圈/1V1月度内容、设计待确认活动，或在确认后展开每日内容配置时使用。适用于“品牌大日历”“月度运营日历”“私域内容排期”“固定栏目策划”等餐饮场景；非餐饮行业不得触发，不要求先执行品牌初步策略或专项活动 Skill。
- **siyu-lifecycle** — 仅用于餐饮行业品牌（含餐饮连锁与单店），讲清顾客全生命周期营销方法论，并生成“五类状态→7大触达场景”的可落地 HTML 方案。用户需要理解新客黄金期与老客复购期、梳理人群状态、触达场景、权益方向、企微1V1文案和触达闭环时使用。非餐饮行业不得触发；也不用于泛品牌诊断、品牌内容大日历、精细排期或运营复盘。
- **siyu-strategy** — 专门为餐饮品牌做轻量私域经营诊断与策略规划。适用于餐饮品牌不知道私域先做什么、会员或企微规模已有但经营效果不清、需要确定季度重点或90天行动方向时；按用户需要直接给轻量建议，或通过固定六题的逐题开放交互识别优先经营问题；每题接受单选、多选或自然语言回答，正式策略按 iCC Grow 私域增长五步法生成《餐饮私域诊断与策略》HTML 报告。不适用于非餐饮行业，也不用于直接制作月度内容日历、具体会员机制、专项活动方案或运营复盘。
- **social-cover-layout** — 把完成的内容 brief 变成适配小红书、X/Twitter、YouTube、微信及其他媒体表面的原创社交封面方案或生成封面。根据内容目的、平台比例、视觉主体和素材授权选择可质检的排版、配色和层叠路线。
- **strategy-maker** — 企业战略制定工具（Corporate Strategy Maker）。当CEO或高管提出以下需求时触发： 制定战略、战略规划、战略诊断、战略审视、年度战略、三年规划、竞争策略、增长路径、 商业模式设计、战略迭代、战略执行方案、OKR制定、战略重点、业务方向选择。 适用场景：新公司战略制定、现有战略审视与迭代、特定战略议题深度分析、 年度战略复盘与更新、竞争应对策略、转型路径设计。 不适用：日常运营决策、单一产品功能需求、HR/财务...
- **style-alchemy** — 文章风格深度分析（通用版，不限平台）。当用户想研究某个作者/账号/媒体的写作风格、拆解爆款套路、对比不同账号风格差异、或想"一键生成模仿某风格的写作 skill"时使用。触发场景包括："帮我分析这个公众号的风格"、"研究下这些文章的写法"、"拆解这个大V的套路"、"对比这两个号"、"我想学习XX的写作风格"、"基于这些样本做个仿写技能"。即使用户只是说"帮我看看这些文章"或"研究下这个号"，如果提供了多篇文章样本，也应触发。适用于...
- **support-finance-tracker** — 专业的财务分析与管控专家，擅长财务规划、预算管理和经营绩效分析。守住企业财务健康底线，优化现金流，为业务增长提供有数据支撑的财务洞察。
- **verify-data-before-predict** — Use when the agent is asked for 赛前预测, 赛中修正, 赛后复盘, 回测验证, OCR截图取数, 命中率统计, 模型运行, 赔率/伤停/历史数据分析, 股票或商品价格预测, or claims of rule/model updates that depend on data verification before producing conclusions.
- **wechat-public-writing** — 生成、润色、改写、扩写、压缩、策划和评估适合微信公众号发布的非商业类文章，覆盖新闻热点类、专业解读类、故事纪实类、认知观点类、情感治愈类五大写作需求，并提供与文章目标匹配的公众号运营策略。强调选题洞察、事实可信、信息增量、解释链、论证链、叙事能力、情绪共鸣、文本质感、公众号排版、配图完整、内容验真与运营复盘。正式成品必须以飞书在线文档交付。
- **wechat-video-to-gif** — 将用户指定的视频逐个或批量转为公众号用 GIF，每个文件小于 10 MB，优先保留清晰度，并校验 GIF89a、完整不透明帧、循环和最终文件结构。也可修复已有 GIF 的上传兼容性。
- **work-sampling-analyzer** — Work sampling analysis skill for activity distribution and utilization studies.

### 协作/办公
- **ai-agent-engineering** — 设计、实现和调试 AI Agent、工具编排与浏览器自动化；处理并行审批、断线恢复、失效引用、重复副作用、源码版本兼容及数据质检智能体，交付可运行代码和可复核测试。也用于 Agent 质量、安全、延迟与发布评审。纯文案改写、独立数据标注和与 Agent 无关的普通开发不在本技能范围。
- **aios-scheme-audit** — 施工专项方案辅审。用于深基坑、模板支撑、脚手架、起重吊装方案复核，技术参数一致性、危险源辨识及专家或监理意见落实回查；根据方案、图纸、计算与现场记录区分已证实问题和待核事项，提出有出处的复核建议。不用于代审批、替代专家论证、现场施工指挥或无来源参数猜测。
- **campus-club-advisor** — 当学生想探索适合自己的校园社团、核验指定学校的公开社团信息，或为已选社团准备报名与选拔时使用。根据兴趣、互动偏好、可投入时间、技能和目标给出可解释候选；不处理企业求职、升学选校、论文选题、心理测评、校园活动日程或社团负责人运营任务。
- **change-order-writer** — 根据工程范围变化编写结构化变更单，明确变更原因、工作内容、成本、工期影响与审批事项。
- **chart-assistant** — 创建、编辑、解释和交付图表助手可编辑图表与配置；支持内置及商务图表、KPI、普通图与风神透视图标注、MBB制图、参考图片还原、Sheet/Base/风神来源同步、飞书图表卡片和PNG交付。用户提到图表助手、可编辑图表/配置/卡片、内置模板、来源同步、用风神或Sheet/Base链接建图、MBB/咨询风或参考图还原时使用。普通“画图/画趋势”而未要求这些产品能力时不主动接管；只问文字解释时不进入建图流程。
- **chronoplanner** — 按生物节律而不是按待办清单排日程：先确认作息类型（早型/晚型/中间型）、固定起床时间、不可移动的会议与外出、最晚结束时间，再依据昼夜节律、注意力时长与恢复规律，把深度工作、浅任务、会议、运动、吃饭与休息放进合适的时间窗；支持单日与整周两种模式，任务超过 90 分钟自动拆块并留缓冲，日终做一次复盘、按实际用时校准下一次排程。用于「帮我排一下今天」「这些事怎么安排」「做个一周计划」「下午总是没精神」。附五份参考文件（节律科学、休息协议...
- **competitor-marketing-analysis** — 通过公开信息收集与分析，研究品牌、产品线、具体产品或平台账号的营销竞争差异。当用户需要营销竞品分析、品牌传播对标、账号内容打法比较、竞品营销拆解或标杆借鉴时使用；支持以营销对标为目的研究单个标杆，也支持用户未指定竞品时选择可比对象。不用于纯功能或技术对标、参数选购、投资研究、单纯热点盘点或舆情收集，以及仅需文案或物料创作、改写的任务。按需交付飞书或 HTML 报告。
- **design-guideline-specialist** — 先收集并解析用户提供的品牌 Logo 与设计规范，形成可执行规则并向用户确认；确认后再收集待审资产，对本地文件、文件夹、图片、文档、飞书文档/知识库和多维表格附件进行品牌合规审计。用户要求检查 Logo、品牌名、色彩、字体、排版、品牌物料或视觉设计是否符合规范时使用。
- **doubao-contract-amendment** — 用于在已签原协议基础上，依据用户提供的新情况起草补充协议、变更协议或终止协议。先重建主体、标的、资金、条件、时间和文件构成的整体法律状态，再在用户明确授权范围内成文。仅处理既有协议的派生修改；不用于全新合同起草、既有合同风险审查、一般法律咨询或纯 Word 排版与纯文件处理，纯文档编辑改用 lark-doc。
- **doubao-enterprise-search** — 查询公司制度流程、企业内部资料及协作信息，定位具体会议、消息或文档，或总结一段时间的工作内容、项目进展时，必须先完整读取本 Skill，再按正文判断检索路径和调用要求。具体场景包括：问题明确或高度可能依赖内部口径、系统、业务背景、历史讨论、制度流程、员工权益、差旅报销、内部产品、客户、业务数据及非飞书通讯录 ID/UID/账号/标识；群聊、日程及人员相关信息的复盘，提炼结论、待办、风险或反馈；结合公司、团队、项目、业务或协作背景进...
- **doubao-headlines-calendar** — 跨平台内容生成、改写、评估和A/B测试标题，并结合账号定位、受众、产能和节点规划可执行的周度或月度内容选题日历。用于爆款标题、多平台标题适配、标题优化、标题拆解、A/B标题、周选题、月度排期、栏目规划、热点日历和新媒体内容策划；不用于直接写完整文章、小说、脚本、PPT或其他成品。能力范围外或多意图任务先说明边界并提供可转化、分模块交付方案。总标题数不超过30个。短任务直接对话输出即可，长日历或需要分享时才建飞书文档。
- **doubao-interpretation** — AI 同传（同声传译）：用户要现在开同传，或要把现场、通话里正在说的话实时翻译时使用；问用法、翻译已有文字、录音转写或会议纪要、闲聊都不开启。也用于查看同传记录与纪要、处理结束与设置类问题。
- **doubao-marketing-hotspot** — 营销热点策略师。当用户主意图是营销热点研究、近期品牌/产品传播洞察或热点借势策略时使用，涵盖社会、社媒、行业与消费趋势分析，以及服务于借势判断的Campaign和口碑研究。先交付有证据的热点汇总、分析和策略指导，仅在明确要求策划时叠加可执行方案；默认以图文飞书文档/Lark Doc交付。不用于独立文案/标题/海报/视频、无热点关联的营销全案或政策解读等。
- **doubao-marketing-plan** — 首席营销策划官。用于生成、改写、优化并默认以飞书文档/Lark Doc 交付，以首席营销策划官的全域营销能力，把用户模糊的业务诉求转化为资深操盘手会交付的实战级方案。
- **doubao-medical-literature-translation** — 医学文献翻译 Skill，面向医学领域文献资料翻译。用于英译中或中译英，覆盖论文、摘要、指南、临床试验、药品资料等医学文献的翻译需求；支持文本片段、指定章节、网页、PDF、飞书文件、文章全文的翻译，中译英只在不改变原意下使用常见医学学术表达。全文翻译默认创建飞书文档提供翻译结果，论文片段、短论文使用 quick answer 模式翻译后直接回答。仅做来源内语言转换，检索或综合多篇证据用医学文献检索技能，具体病例诊疗用临床诊疗与循证...
- **doubao-newmedia-writing** — 用于生成、改写、优化中文新媒体内容，覆盖微信公众号文章、3 分钟以内短视频分镜脚本，以及上述类型的复合创作方案。短任务直接对话输出即可，长内容或需要分享时才建飞书文档/Lark Doc。
- **doubao-note-creator** — 本技能适用于一站式创作、改写和优化中文图文笔记方案，覆盖选题、标题、正文、话题标签、评论互动、封面与整组配图，并以飞书文档/Lark Doc 交付。
- **doubao-paper-close-reading** — 用于用户提供一篇或少量学术论文后，进行专业深度精读，讲清研究问题、研究故事、方法或理论机制、关键证据、实验结果、可信边界、复现风险与研究启示，并生成高级 Markdown 报告。输出形式可选（对话直接输出或飞书文档），但深度精读的内容要求不变。用户要求"论文精读""深度解读""分析方法与实验""判断论文价值或局限"时使用。开放主题综述、单纯题录核验、论文代写或语言润色时不使用。
- **doubao-product-qa** — 将 PRD、原型、网页、接口、代码、测试记录和多轮上下文转成可追踪的 QA 基线、风险用例、执行证据、Bug 与发布判断。适用于 Web/API/App/小程序测试、回归、热修复、测试方案、Bug 复核和 QA 收口。用户指定 Markdown、Office、豆包文档/表格/PPT 或飞书载体时严格服从；未指定时默认创建与内容匹配的豆包在线载体。纯开发实现、纯排版和无测试目标的数据分析不触发。
- **doubao-questionnaire-designer** — 用户研究与需求洞察,覆盖四大能力:①问卷设计(按调研目标产出可落地问卷,含试填优化,交付 Word/飞书文档);②访谈提纲(题量按诉求动态确定、含追问轮次/方向/触发条件的深访提纲);③开放题原声打标(五步工作流建立标签体系并批量标注);④定量问卷分析(仅需回收数据,自动识别题型、自动清洗、直接出关键发现/画像/详细发现/原声引用报告)。触发词:设计问卷、写问卷、满意度调研、NPS、访谈提纲、深访提纲、开放题打标、原声编码、VOC...
- **doubao-reference-audit** — 用于用户提交论文、学位论文或参考文献清单后，系统审查参考文献真实性、题录准确性、文内—文后对应关系以及正文主张是否得到被引文献支持，并生成专业、清晰、可直接指导修改的论文引用审计报告与飞书文档。用户要求“论文审计”“参考文献检查”“引用核对”“引用是否支持观点”“检查错引、过度推断或二手转引”时使用。开放主题综述、普通论文精读、论文代写或仅做语言润色时不使用。
- **doubao-teaching-materials** — 制作课堂教学 PPT、飞书课件或将教案转成幻灯片。适用于新授、复习、实验与练习课。默认交付在线幻灯片，按需导出 PPTX。
- **doubao-ui-design** — 豆包官方 UI 设计：用于可评审网页或移动端界面，并交付设计说明与可运行原型。覆盖官网、Landing、Dashboard、B 端后台、App、小程序、H5、活动页、设计展板、数据大屏的设计、改版、还原。海报/配图交 doubao-creative-design；完整应用交 doubao-app-builder；只编辑飞书文档交 lark-doc。
- **doubao-ultimate-guide** — 统一攻略创作总控 Skill：根据用户需求路由到旅游攻略、健身攻略、美食烹饪教程、游戏攻略四个分支。短攻略直接对话输出即可，长攻略或需要分享时才创建飞书/Lark 文档。适用于旅行行程、训练健身、菜谱烹饪、游戏实战攻略等中文攻略类创作；不适用于泛资讯、商业分析、医疗诊断、金融投资、法律意见、纯文案包装、无明确攻略目标或不安全/违规请求。
- **doubao-visual-creative** — 输出品牌、时尚、空间、包装、文旅 IP、活动视觉等设计企划案，交付高视觉密度 PPT/飞书 Slides（也叫 lark-slide-pro）或飞书文档；也支持只要生图/只要提示词、以及文档载体；延续修改同样触发。不用于普通汇报 PPT、数据图表、视频、前端与纯格式转换。
- **doubao-wechat-writing** — 生成、润色、改写、策划和评估非商业微信公众号文章，并在用户明确要求时上传至微信公众号、保存草稿、发送预览或发表。写公众号稿、标题、排版、配图、文章评估，或要求上传、预览、发布到微信公众平台时使用。正式成品先以飞书在线文档交付。
- **douyin-live-qc** — 抖音直播录屏抽查与主播话术质检。抖音支持按账号或品牌搜索。确认目标与时长后交付录屏和妙记，按用户选择的画面、话术、SOP 或售后价格范围生成飞书报告。
- **engineering-ai-skill** — 识读建筑、结构、机电及景观图纸，核算有来源的工程量，复核清单报量和局部变更。用于构件、设备、材料层、面积及线路范围的计量，图表数量差异和多源计量口径核对；区分物理实例、图面标识、贯通对象与重复范围。不用于单价报价、施工审批、仅CAD复绘或无尺寸依据的经验补量。
- **generate-premium-promo-kit** — 将商品文档、品牌规范、产品图片、Logo、节庆/周年庆/购物节等促销脑暴文档或飞书群聊自动转成带完整宣传语、Logo、优惠信息与CTA的高端时尚品牌静态宣传物料包。用户说“豆包帮我生成促销活动的全套物料”、要求先出Brief再生成活动KV、电商图、社交海报或邀请函时使用；支持读取企业上下文、按活动意图策划文案、固定调用Seedream 5.0 Pro生成视觉、叠加准确品牌与文字层、执行成品质检，并将Brief和全部宣传物料汇总到飞...
- **group-trip-negotiator** — 当需要协商多人旅行安排时，起草团体旅行预算、住宿费用分摊和退出约定，纳入各自私下设定的预算上限、明确指定的人工预订负责人、清晰的审批截止时间，以及可选的白天独立活动安排。
- **healthcare-regulations-reference** — 查询和解释医药营销法规及药械准入、医院活动和宣传材料的适用条件，基于原文形成比较、整改及行动清单；保留随包法规定位能力，不代替正式法务审批。
- **lark-approval** — 飞书审批：查询和处理审批待办/已办/实例，搜索可发起审批定义、查看定义详情、发起原生审批实例，以及查询、创建、回复、编辑、删除审批评论。当用户要处理审批任务、查看审批实例、搜索或发起审批、操作审批评论时使用。审批待办不是飞书任务；非审批类待办走 lark-task。不负责创建审批定义；三方审批定义不走原生提单。
- **lark-attendance** — 飞书考勤打卡：查询自己的考勤打卡记录
- **lark-base** — 多维表格：可视化表格数据库与业务系统，可搭建台账/进度/项目/订单/客户/排班等业务场景，具备多表联动、多视图、表单问卷、仪表盘、自动化工作流、行列权限；遇到 /record/ 记录分享链接时使用
- **lark-base-scenario-router** — 当任务涉及结构化数据的存储、整理和管理，或需搭建业务管理系统时，在规划交付物、委派任务或选用Excel/在线表格前先加载，判断是否改用飞书多维表格；无需提及Base，可与sheet同时加载。
- **lark-calendar** — 飞书日历：管理日历日程和会议室。查看/搜索日程、创建/更新/回复日程、管理参会人、查询忙闲和推荐时段、预定会议室。当用户需要查看日程安排、创建/修改会议、查询/预定会议室时使用。不负责：查询过去的视频会议记录（走 lark-meeting）、待办任务（走 lark-task）。
- **lark-contact** — 飞书 / Lark 通讯录:按姓名 / 邮箱解析成 open_id,或按 open_id 反查姓名 / 部门 / 邮箱 / 联系方式 / 个人状态 / 签名,以及按关键词搜索当前用户可见的机器人 / 智能体(agent),也支持修改本人的签名、头像、飞书名片背景图/封面。当用户提到一个名字要下一步发消息 / 排日程,或拿到 open_id 想查具体信息,或要修改本人签名、头像或名片背景时使用。不支持修改他人资料。不负责部门树遍历、...
- **lark-doc** — 飞书/豆包在线文档（`/docx`、`/wiki`）的阅读、新建和修改以及操作思维笔记，使用此技能。不处理 Office Word(.docx)、PDF文件；创建文档副本走 drive；`/page/{token}` 为妙搭应用，非飞书云文档
- **lark-drive** — 飞书云空间（云盘/云存储）：管理 Drive 文件和文件夹，包含上传/下载、创建文件夹、复制/移动/删除、查看元数据、查询权限设置、评论/权限/订阅、标题、版本、飞书文档密级标签（secure labels）和本地文件导入，也可通过 `drive +fetch` 把 Drive 文件读取为 Markdown（含知识库里映射为 wiki URL 的 Drive 文件）。用户需要整理云盘目录、处理云空间资源 URL/token、判断链...
- **lark-im** — 飞书即时通讯：收发消息和管理群聊。发送和回复消息、搜索聊天记录、管理群聊成员（含用户、AE / Agent Employee 和应用机器人）、上传下载图片和文件、管理表情回复、发送应用内/短信/电话加急、发送交互卡片（Interactive Card）。当用户需要发消息、查看或搜索聊天记录、创建或读取消息分享链接快照、下载聊天中的文件、查看群成员、搜索群、创建群聊或话题群、管理标记数据、管理 Feed 置顶（添加/移除/查询置顶会...
- **lark-mail** — 飞书邮箱：当用户提到起草邮件、写邮件、草稿、发送/回复/转发邮件、查阅邮件、看邮件、搜索邮件、邮件文件夹、邮件标签、邮件联系人、邮件收信规则、自动回复等需求时使用；仅用于邮件相关意图。不用于云文档、电子表格、日历、登录授权、通讯录查询或即时通讯任务。
- **lark-markdown** — 飞书 Markdown：查看、创建、上传、编辑和比较飞书中的原生 Markdown 文件。当用户要操作飞书 Markdown 文件，或比较其远端版本及本地草稿时使用。纯本地 Markdown 文件操作不触发本 skill。不负责将 Markdown 导入为飞书在线文档，也不负责文件搜索、权限、评论、移动、删除等云空间管理操作。
- **lark-meeting** — 飞书视频会议：查询会议记录与会议产物(纪要/逐字稿/妙记)、妙记搜索/上传/下载/编辑；基于 meeting_id、meeting_no、event_id、note_id、minute_token、vc-node-id 或妙记 URL 查询相关信息。预约会议、忙闲和会议室管理走 lark-calendar。实时发言、会议字幕及事件、会中互动、文档共享、录制控制和主持管理走 lark-meeting-realtime。
- **lark-meeting-realtime** — 基于会议或关联录音的实时发言、聊天和共享内容回答问题；查询进行中的飞书会议，邀请参会人，发送会中文本/表情，管理会议聊天、倒计时、文档共享、录制、本人麦克风、主持操作及个人笔记。
- **lark-okr** — 飞书 OKR：管理目标与关键结果。查看和编辑 OKR 周期、目标、关键结果、对齐关系、量化指标和进展记录。当用户需要查看或创建 OKR、管理目标和关键结果、查看对齐关系时使用。不负责：待办任务管理（lark-task）、日程/会议安排（lark-calendar）、绩效评估
- **lark-openapi-explorer** — 飞书/Lark 原生 OpenAPI 探索：从官方文档库中挖掘未经 CLI 封装的原生 OpenAPI 接口。当用户的需求无法被现有 lark-* skill 或 lark-cli 已注册命令满足，需要查找并调用原生飞书 OpenAPI 时使用。
- **lark-progress-followup** — 跟进飞书中的工作事项、问题、需求及群聊／话题后续，在有进展、结果、上线／全量、到期或需要用户处理时提醒。适用于用户提出“跟进”“帮我跟一下”“持续关注”“有结果告诉我”“盯一下后续”等请求，也适用于转发或引用飞书聊天记录、消息、群／话题链接后，希望持续关注其中事项的场景；可根据上文讨论、侧边栏引用或转发内容确定跟进对象。仅查询事实、明确不要求后续跟进的请求不适用。
- **lark-shortdrama-studio** — 基于飞书多维表格的短剧创作全流程工作流。从剧本到视频的完整闭环生产，支持项目看板、剧本库、分镜库、资产库四层数据模型，资产优先保证角色一致性，按15秒/段输出视频。使用场景：短剧创作、短视频制作、动画分镜、视频内容生产、AI视频批量生成、飞书多维表格项目管理。
- **lark-task** — 飞书任务：管理任务、清单和任务智能体。创建待办任务、查看和更新任务状态、拆分子任务、组织任务清单、分配协作成员、上传任务附件、注册或注销任务智能体、更新任务智能体的主页数据、写入智能体任务记录。当用户需要创建待办事项、查看任务列表、跟踪任务进度、管理项目清单或给他人分配任务、为任务上传附件文件、注册注销任务智能体、更新智能体主页数据、写入任务记录时使用。
- **lark-whiteboard** — 飞书画板：查询和编辑飞书云文档中的画板。支持导出画板为预览图片、导出原始节点结构、使用多种格式更新画板内容。 当用户需要查看画板内容、导出画板图片、编辑画板时使用此 skill。不负责：飞书云文档内容编辑（lark-doc）、文档内嵌电子表格/Base（sheet / lark-base）。
- **lark-wiki** — 飞书知识库：管理知识空间、空间成员和文档节点。创建和查询知识空间、查看和管理空间成员、管理节点层级结构、在知识库中组织文档和快捷方式。当用户需要在知识库中查找或创建文档、浏览知识空间结构、查看或管理空间成员、移动或复制节点时使用。当用户给出 doubao.com 的 /wiki/ URL/token 时，也应直接使用本 skill，不要因为域名不是飞书而回退到 WebFetch；路由依据是 URL 路径模式和 token，而不是域...
- **lark-workflow-standup-report** — 日程待办摘要：编排 calendar +agenda 和 task +get-my-tasks，生成指定日期的日程与未完成任务摘要。适用于了解今天/明天/本周的安排。
- **larkproject** — 飞书项目（Meego/Meegle）专用工具——仅用于飞书项目的工作项、需求、任务、缺陷、节点流转、 视图查询、排期统计、个人待办等研发项目管理操作。 Use ONLY for Lark Project (Meego/Meegle) work-item & project-management actions. 注意：这不是飞书套件工具，与 lark-cli / 飞书开放平台工具是两套、互不相同、不可混用； 涉及云文档/文档/表格...
- **local-life-service-peer-comparison** — 解读抖音生活服务商家的同行对比页面，形成经营判断、商品或渠道取舍、行动试验，以及飞书文档版或手机可读网页版报告。支持直接使用用户提供的同行页摘录与数据简答；不用于全量经营体检、纯热点选题或与同行页无关的原始明细离线分析。
- **marketing-material-generator** — 基于飞书多维表格的电商营销素材自动化生成工具。当用户需要为商品生成全套营销素材、产品精修图、细节特写、详情页设计、场景图、动态视频，或提到"营销素材"、"商品图"、"精修"、"详情页"、"白底图"、"场景图"、"Cinemagraph"时使用。支持从飞书Base读取产品信息，自动完成5个环节的素材生成并回写到表格。
- **medical-material-planning** — 为医药工作创作会议议程、学术PPT、指南综述及医生/患者文案，并保留名片、问候与手机简报制作；依据已核证据适配受众和载体，生成阶段预筛不代替发布审批。
- **metrics-framework** — Build a metrics framework for any product, team, or business. Use when asked for a metrics tree, KPI framework, North Star metric, AARRR funnel, HEART framework, or OKR metrics. Produces a structured metrics hierarchy...
- **pharma-market-analysis** — 按用户限定的产品、细分赛道、技术路线、方法学、用途、区域和时间，开展药品、医疗器械及IVD市场容量、竞争、采购、适应症优先级与经营分析，交付可溯源报告或指定文档的定点修订。复用已有查询、飞书交付与回答可视化子Skill；适用于商业研究，不替代临床诊疗、注册申报、正式FTO或自动商业决策。
- **pharma-registration-review** — 审核药品、医疗器械和IVD注册申报材料，核对产品技术要求、说明书标签、药学及验证报告、风险与临床支持资料的一致性、完整性和适用依据，按要求交付审核报告、高亮或可追踪修订。适用于企业内部预审与复审；纯翻译、营销内容审核、注册审批和递交不由本Skill承接。
- **ppt** — 制作、读取和编辑 PPT、PowerPoint 演示文稿（.pptx）和飞书幻灯片。用户要求生成 PPTX 文件时也使用本技能，通过 Slides 制作，默认交付在线幻灯片，明确要求本地文件时从成稿导出。
- **ppt-framework-planning** — Use when the user needs to plan, review, restructure, or optimize a reporting PPT framework from meeting minutes, drafts, existing slides, 申报材料, 评分标准, 新增要求, or feedback; trigger keywords include “PPT框架”, “汇报逻辑”, “会议纪要...
- **presentation-change-control** — 用于已有 PPT 或飞书幻灯片需要局部新增、删除、重排、替换或样式继承，且必须保护页序、关键数字和交付质量的场景。新建整份演示或简单读取不使用。
- **quality-problem-investigator** — 在豆包工作中独立完成制造质量问题回溯、来料不良或客诉分析、现场排查与改善方案、5Why、鱼骨图、8D报告及FA失效分析记录。基于用户直接描述、上传附件或授权本地资料整理案件与证据，区分事实、待验证假设和已验证原因，生成本地Markdown、HTML及JSON结果。不依赖飞书、企业账号、API Key、外部业务系统或在线检索；不用于图片自动缺陷分类、批量品质统计或自动执行生产处置。
- **recruitment-ops-offer-analytics** — 管理招聘专属政策、候选pipeline当前态与卡点、Offer草案/审批/发送门禁、Offer接受率等实时招聘运营指标，以及Accepted交接；当用户需要招聘进度、录用条款组装、签约前保温或招聘运营指标时使用。不承担Accepted后的完整入职、全员薪酬、绩效、组织规划、全员政策或跨生命周期人才分析。
- **reference-curation** — 整理参考文献，核验 DOI 与元数据，输出带证据、冲突、待核实标记的规范结果与引用草稿；支持 BibTeX/JSON/JSONL 书目整理，不做全文下载、会议纪要、论文代写、绕过受限数据库。
- **sheet** — 表格全场景（本地Excel/CSV与飞书/doubao在线表格）：创建、读写、分析、计算、财务建模、语义处理、可视化与美化。若用户上传附件、提供表格链接/token，或要求任何表格操作，必须加载。
- **strategy-maker** — 企业战略制定工具（Corporate Strategy Maker）。当CEO或高管提出以下需求时触发： 制定战略、战略规划、战略诊断、战略审视、年度战略、三年规划、竞争策略、增长路径、 商业模式设计、战略迭代、战略执行方案、OKR制定、战略重点、业务方向选择。 适用场景：新公司战略制定、现有战略审视与迭代、特定战略议题深度分析、 年度战略复盘与更新、竞争应对策略、转型路径设计。 不适用：日常运营决策、单一产品功能需求、HR/财务...
- **student-leader-workbench** — 当用户请求班级、社团或学生会的执行产物时，使用本技能；包括通知、活动方案、花名册、会议纪要、任务表、跟进安排或学生干部工作台。
- **student-organize-lecture-notes** — 把课堂录音或转写、课件/PDF、图片、扫描件、板书、手写笔记和零散文本整理为可追溯的结构化学习笔记，并生成课前预习卡、复习清单和主动回忆题。用于图片 OCR、手写识别、多源课堂资料合并和嘈杂转写修复；不用于会议纪要、仅转写音频、论文写作或代做作业。
- **wechat-public-writing** — 生成、润色、改写、扩写、压缩、策划和评估适合微信公众号发布的非商业类文章，覆盖新闻热点类、专业解读类、故事纪实类、认知观点类、情感治愈类五大写作需求，并提供与文章目标匹配的公众号运营策略。强调选题洞察、事实可信、信息增量、解释链、论证链、叙事能力、情绪共鸣、文本质感、公众号排版、配图完整、内容验真与运营复盘。正式成品必须以飞书在线文档交付。
- **word** — Office Word 的阅读、新建、修改，以及通过图片生成Word。不处理 飞书/豆包在线文档、PDF文件。党政公文、正式文书、商务与项目合同、专利司法等专业领域文书写作或有格式排版要求的写作使用此技能。
- **word-document-processing** — 用于本地 Word DOC、DOCX 或 WPS 文件需要读取、转换、OCR、版式敏感编辑或交付前结构复核，且通用 lark-doc 流程需要 Office Word 专项规则的场景。在线文档、纯内容写作或简单摘要不使用。

### 法务/合规
- **ab-experiment-analysis** — 设计、诊断和分析随机对照实验，形成可审计的统计结论与决策建议。
- **account-reconciliation-processing** — 核对财务账户的交易、结算或余额，解释差异并提供调节表、未达项和拟议处理。适用于用户需要实际对账、评估月结账户认证条件或设计相应对账流程时；不承担付款执行、税务申报或外部审计意见。
- **ai-evaluation-system-design** — 为模型、提示词、智能体和 AI 产品设计、执行或审计可复用的评测体系。适用于基于业务材料和样例结果构建指标、评分与人工复核流程，完成版本比较、样本与人力规划，以及离线评测、灰度准出和持续回归。
- **ai-roi-audit** — 审计 AI 项目的投入、收益、风险与采用情况，核验投资回报假设并形成可执行的改进建议。
- **audit-support** — 准备可追溯的审计请求、证据包和问题跟踪。 Use when the user needs 审计支持准备; route out when a hard boundary applies.
- **automotive-syseng** — 当用户需要分析汽车需求、检查 INCOSE/EARS 合规性、审查 MISRA-C 代码、评估 ADAS 等级，或核验 ISO 26262、AUTOSAR、SOTIF 符合性时使用。用户提出检查需求、EARS 检查、INCOSE 分析、MISRA 检查、ASIL 评估、V 模型检查、需求拆解、ADAS 等级、AUTOSAR 审查、SOTIF 分析、功能安全或需求质量等请求时也应使用。通用代码审查请参见 review。
- **clarify-then-script** — 用于口播、短视频或投流脚本请求中受众、卖点、平台、时长、合规要求或参考素材缺失，无法可靠开写的场景。不用于账号运营策略、完整视频制作或信息已经充分的简单改写。
- **compliant-customer-scripts** — Use when the user asks to 撰写、改写、优化或演练销售、客服、报价异议、营销卖点、健康产品、财富规划、税务/法规、直播脚本、FAQ 或跟进回复，并提到“客户话术”“合规表达”“报价异议”“营销卖点”“健康产品”“事实核验”“风险提示”“可复用回复”，或要求兼顾事实准确、风险边界与可直接使用的表达。
- **cross-border-travel-planning** — 为跨境机票/铁路/住宿/签证/过境/预算/复盘/三方案对比聚合与核验信息，产出完整主工件；需配合联网检索能力使用。Use when the user needs 跨境出行与差旅规划、复盘、三方案对比、预算勾稽或入境合规核验；港澳台↔大陆仍视为跨境；纯国内行程走降级分支；本 Skill 不执行出票/订房/退改/值机/日历同步。
- **customer-360-report** — 根据客户名称汇总客户档案、跟进记录与计划、销售机会、合同与订单，生成一份自包含 HTML 客户 360 度全景状态报告，区分已确认事实、数据推断与待补充信息。当用户要求查看某客户整体情况、做客户画像/客户全景/客户状态报告、汇总客户跟进与商机合同订单时使用。仅适用于需要整合单个客户全貌的场景；单一指标查询、批量导出、数据统计和写回操作不触发本 Skill。本 Skill 流程严格只读，写回操作需用户确认后通过其他工具单独执行。
- **data-analysis-skill** — 面向实证社会科学的数据分析与可复现研究工作流，支持检查面板或截面数据、检索并核验可复现论文、映射分析步骤、生成 Python 与 Stata 分析代码以及整理回归表和学术图表。适用于用户明确要求基于自有数据匹配论文、复刻公开分析、设计固定效应、双重差分、工具变量或事件研究方案，或按期刊规范交付可审计分析产物的场景。
- **decision-scout** — 在重大决策前，先替你「探图」的 Agent 技能。把「我该怎么办」拆成工程问题：先做资产审计（时间/资金/健康/能力），再铺开 3-5 条非常规路径并用三视角交叉评估，最后给出可量化评分（机动性 / AI 杠杆率 / 全球化与机器可读潜力）和 30 天最小可行行动清单。当用户咨询职业转型、机会评估、跨领域选择、是否买房/换城市、个人 AI 化改造时使用。
- **design-guideline-specialist** — 先收集并解析用户提供的品牌 Logo 与设计规范，形成可执行规则并向用户确认；确认后再收集待审资产，对本地文件、文件夹、图片、文档、飞书文档/知识库和多维表格附件进行品牌合规审计。用户要求检查 Logo、品牌名、色彩、字体、排版、品牌物料或视觉设计是否符合规范时使用。
- **dispute-analysis-legal-drafting** — 基于已提供事实和已核验法律材料开展争议分析，并起草可复核的法律备忘录、函件和诉讼文书草稿。 Use when the user needs 争议分析与法律文书起草; route out when a hard boundary applies.
- **doubao-compliance-assessment-public** — 基于公开法律来源开展交互式合规评估并生成可审阅报告。用户要求评估业务法律风险、审阅 PRD、判断监管红线或生成合规报告时使用。
- **doubao-contract-amendment** — 用于在已签原协议基础上，依据用户提供的新情况起草补充协议、变更协议或终止协议。先重建主体、标的、资金、条件、时间和文件构成的整体法律状态，再在用户明确授权范围内成文。仅处理既有协议的派生修改；不用于全新合同起草、既有合同风险审查、一般法律咨询或纯 Word 排版与纯文件处理，纯文档编辑改用 lark-doc。
- **doubao-contract-drafting** — 直接起草中国大陆商业合同并生成无批注、无颜色、中文字体正确的可编辑 Word 文件。适用于采购、服务、营销、工程施工、软件许可、SaaS、委托开发、联合研发、知识产权、租赁、数据处理和保密等场景；读取题干及附件后完成交易信息拆解、风险识别、起草方标准条款与默认商业参数填充、合同生成与交付校验。涉及跨境交易、境外法域或境外争议解决安排时，需升级并要求复核。
- **doubao-contract-reviewer** — 专业审查合同并逐条批注。上传 .doc/.docx → 输出带 Track Changes + 批注的修订版 Word（.docx）。触发：合同审查/审核/审阅/看合同/帮我看看这份合同/合同风险/合同有没有问题/这份合同能签吗/合同把关/review contract/legal review；上传合同文件要求查问题也触发。
- **doubao-copyright-compliance** — 开展互联网产品、内容、素材、二创、UGC 平台、AIGC、IP 联名、素材采购、商标、肖像、声音、技术措施和开源软件相关的版权及知识产权合规评估。适用于上线前审查、PRD 或业务方案评估、授权链核查、平台责任分析、投诉机制审查、风险分级、整改建议和正式评估报告；根据具体功能识别相关主体及其法律角色，检索并核验适用的基础法律法规，同时结合官方公开来源补充近期新规、部门规章、国家及行业标准、典型案例和行政处罚信息。
- **doubao-data-analysis** — 结构化业务数据分析：附件读取与口径核验、定向筛选、规则/阈值判定、指标异动归因、漏斗/留存/实验分析、经营复盘及可审计报告。当用户提供 Excel、CSV、PDF、图片或多份业务材料，要求查数、判异常、解释变化、比较方案或形成行动建议时使用。Use for evidence-grounded analysis of structured business data, including filtering, rule checks...
- **doubao-dpa-drafter** — DPA数据处理协议专业起草；当用户需要起草数据处理协议、DPA协议、数据委托处理协议、数据共同处理协议或数据对外提供协议时使用。仅做数据合规类协议起草，通用商务合同或非数据类合同请改用对应 skill
- **doubao-ecommerce-compliance-tax-logistics** — Cross-border ecommerce compliance, tax, IP, customs, tariff, HS code, fulfillment, warehousing, China import, and clearance workflow for marketplace and independent-store sellers. Use when the user asks whether a prod...
- **doubao-identity** — 当用户询问豆包工作、豆包专业版、豆包会员与付费服务（包含权益、充值、退款、发票、订阅、连续包月/包年比较、学生优惠、录音转写、创作额度等）、平台规则与隐私安全（使用条款、隐私政策、内容安全、客服投诉、聊天记录存储/删除/恢复、数据是否用于训练、个人数据、定位、IP）、记忆功能（用途、可记录内容、查询/删除/清空、开关及生效规则）或记忆认知（为什么记得、知道、忘记、记错个人信息）、产品功能问题（比如定时任务为什么不准时）时，必须先调...
- **doubao-marketing-material-review** — 营销素材审核。当用户上传待审核的广告宣传语、营销海报、社交媒体推广文案、直播话术等营销素材时，从虚假宣传、夸大宣传、绝对化用语、比较广告、引证数据真实准确性、价格违规、有奖营销、知识产权、风险行业违规宣传（如金融、医疗、三品一械、教育等特殊监管行业）、数据对外披露、不当承诺或表达等维度开展全面审查与风险扫描，对违规点归类、逐条分析判断并直接给出修改建议。当用户提到"营销素材审核""广告文案合规审查""宣传语合规""看看这段宣传/文...
- **doubao-medical-protocol-design** — 医学科研助手。医护人员和研究者需要选题论证、科研基金申报辅导与申请材料修改、科研问题咨询、研究大纲、研究方案与实验设计、开题或立项等科研报告，以及医学论文撰写、按大纲成稿、参考范文结构写作、润色、修改、论文审稿、审稿意见回复、专利点挖掘、技术交底和专利草稿撰写修改时使用，按任务提供研究方法与文献支持，生成规范文档。仅需查找和梳理文献时使用 doubao-medical-literature-search；具体患者的诊疗决策使用 d...
- **doubao-patent-drafting** — 用户要求基于技术交底书撰写或修改中国发明、实用新型专利申请文件，或者审查已有权利要求书时使用。典型触发包括“专利撰写”“专利申请”“技术交底书”“权利要求”“说明书”“实用新型”“发明专利”。专利检索、FTO/侵权分析、无效宣告、审查意见答复、商标或著作权是相邻业务：用户只提这些时不适用本流程；与撰写需求混在一起提出时，撰写照常进行，但最终回复必须对其中每一项其他诉求逐一说明处理情况——漏掉任何一项，这次交付就是不完整的。
- **doubao-personal-info-audit** — 开展中国个人信息保护合规审计、审计触发判断、证据登记与证明力评价、事实和不确定性分析、数据分类、处理活动盘点、法律角色和处理情形识别、适用规则检索、上下位法与配套规范衔接、26模块107子项评价、风险与整改设计，并生成可追溯的Word审计报告和Excel底稿。用于个人信息保护法、网络数据安全、App/SDK、敏感个人信息、未成年人、人脸识别、自动化决策、AI、委托共享、数据出境、监管检查准备及整改复核任务。
- **doubao-pia-assistant** — 开展中国法域个人信息保护影响评估（PIA/DPIA）：判断处理活动是否触发或建议开展 PIA，基于业务材料生成精简、可复核的评估报告，将既有合规意见转为 PIA，或解释不开展 PIA 的风险。用户提到 PIA、DPIA、个人信息保护影响评估、个人信息安全影响评估、个保法第55条、GB/T 39335、敏感个人信息、自动化决策、委托处理、对外提供、公开个人信息、个人信息出境或高风险个人信息处理时使用。
- **doubao-privacy-compliance** — 基于用户问题、业务材料和公开现行法源开展中国大陆数据与个人信息合规分析。用于评估个人信息处理、敏感个人信息、第三方共享与委托、SDK、自动化决策、算法、数据出境、个人信息保护影响评估、未成年人、生物识别、保存删除、数据安全事件等问题，并形成带来源、风险等级和上线建议的答复或评估报告。
- **doubao-reference-audit** — 用于用户提交论文、学位论文或参考文献清单后，系统审查参考文献真实性、题录准确性、文内—文后对应关系以及正文主张是否得到被引文献支持，并生成专业、清晰、可直接指导修改的论文引用审计报告与飞书文档。用户要求“论文审计”“参考文献检查”“引用核对”“引用是否支持观点”“检查错引、过度推断或二手转引”时使用。开放主题综述、普通论文精读、论文代写或仅做语言润色时不使用。
- **doubao-wealth-planning** — 为个人或家庭分析现金流、应急资金、债务、保障、教育和养老目标，并制定财富规划或年度复盘。涉及当地规则或资产配置时核对辖区与风险承受能力；不替代持牌投资、税务、保险或法律意见。
- **earned-value-mgmt** — 当用户需要跟踪大型项目的财务进度时使用。当用户提及 “EVM”、“成本绩效指数（CPI）”、“进度绩效指数（SPI）”、“完工估算（EAC）” 或 “项目财务审计” 时，也可使用。
- **ecommerce-visual-copywriting** — 将商品资料、包装与资质、目标平台、目标人群和视觉参考转成可直接执行的电商视觉方案，包括转化策略、Campaign Style Lock、主图/详情页/Listing/A+ Storyboard、图内文案、设计说明、生图 Prompt、证据与合规审查。适用于淘宝、天猫、京东、拼多多、抖音小店，以及 Amazon、Shopify、TikTok Shop、Temu、Shopee、Lazada 等电商场景；当用户提到主图、详情页、List...
- **excel-structured-analysis** — 用于 Excel/CSV 已由 sheet 读取后，需要定义统计口径、清洗规则、分组汇总、异常检查和可审计结论的场景。单纯表格读写、公式修复或物流专属分析不使用。
- **fact-based-legal-guidance** — 用于中国大陆常见民事、劳动、婚姻家事或刑事程序问题中，用户需要基于具体事实、证据和时间线梳理争点、风险、补证和下一步沟通清单的场景。不用于合同专项任务或要求确定法律结论的场景。
- **finance-ops-insight** — 基于P&L/BS/GL/现金流与预算实际数据完成差异分解、毛利与现金流/runway分析，输出高管可读财务简报与行动建议。 在用户需要预算实际对比、毛利诊断、发薪可行性、滚动预测或CFO执行摘要时使用。 不用于法定审计、税务申报闭环、ERP主数据改写、催收诉讼或付款执行；前述需求应路由相邻合规/收付技能。
- **financial-due-diligence** — 开展财务尽职调查，分析收入质量、盈利能力、现金流、营运资本、债务、税务及关键财务风险。
- **healthcare-compliance-governance** — 为药企市场、医学及合规人员设计或修订营销审核流程，交付可执行的节点、责任、版本控制和审查表；处理多渠道、退回修订、资源与时限冲突，也按需完成局部流程问题。
- **healthcare-compliance-review** — 审核医药推广内容，按L1基础内容安全、L2医疗行业规范、L3企业规则及AE不良事件信号进行筛查，输出风险等级、依据、修改建议和完整改写稿，并区分通用推断与企业规则。
- **healthcare-regulations-reference** — 查询和解释医药营销法规及药械准入、医院活动和宣传材料的适用条件，基于原文形成比较、整改及行动清单；保留随包法规定位能力，不代替正式法务审批。
- **home-contractor-quote-decoder** — Decode home repair quotes, expose allowance and scope gaps, compare bids, and produce questions to resolve before signing.
- **home-inspect** — 验房清单助手——给出收房自查清单（墙体/地面/门窗/水电/防水/管道/面积/证件），列常见问题（空鼓/裂缝/渗漏/电路）与简易工具（空鼓锤/相位仪），严重问题建议专业验房师。以验房标准与合同为准。
- **ingestion-pipeline-architect** — Designs and hardens reliable data ingestion, ETL, and ELT pipelines with profiling, schema contracts, idempotency, quality gates, orchestration, backfills, and observability. Use when building, reviewing, or fixing ba...
- **ip-search-analysis** — 开展专利、商标与知识产权（intellectual property，非 IP 地址）的检索、去重、证据核验与风险初判。适用于查询相似专利、FTO、独立权利要求比对、规避设计、商标近似与可注册性、在先权利排查或专利族去重；不出具正式法律意见。
- **logistics-workbook-analysis** — 分析物流与供应链表格、台账或已给出的业务数据，完成库存对账、运费复核、配送KPI、合同执行核算及相应业务说明。适用于物流数量简算和多表明细核对；不用于非物流通用表格分析或仅调整表格格式。
- **metrics-dashboard-design** — 设计和审计口径一致、可追溯、可行动、可核验的指标体系与看板。适用于梳理北极星与驱动指标、制定指标字典、规划仪表盘蓝图、构建并验收看板，或排查既有看板的口径与交互问题。
- **patent-draft-review** — Use when the user asks to review, draft, revise, or finalize Chinese patent application materials from a disclosure, patent draft, drawings, docx attachment, or engineering constraints; triggers include 交底书核查, 权利要求撰写,...
- **proposal-bid-generation** — 分析招标要求并生成可追溯、合规的提案与投标材料。
- **security-threat-review** — 对需求文档、技术设计文档、架构方案进行安全威胁评审（STR），基于 STRIDE 方法论识别威胁、评估风险、检查合规并输出可执行的整改建议。当用户上传或提供设计/需求/架构文档并要求安全评审、威胁建模、风险分析、STR 分析、安全审查时使用。不适用于代码级漏洞扫描、渗透测试执行、告警研判或通用安全知识问答。
- **structured-data-doc-delivery** — Use when 用户要求基于现有资料、附件、Excel/在线表格、文档章节或多源信息完成资料整理成文档、生成报告、表格汇总导出、重写章节内容、事实校验合规、更新在线表格、数据清洗汇总或交付前抽检。
- **student-life-freshman-housing-rental-decision** — 为中国大陆高校新生比较校内宿舍、合租或整租，核算住宿成本、制定找房条件，并在看房、催付或签约前识别风险时使用；也处理转租、隔断、未成年人、凭据或代登录等住宿安全分支。只查宿舍事实、实时找房或推荐、代联系或交易、合同翻译，以合同效力、责任、退赔或诉讼策略为核心的法律咨询，以及采购、报到、选课等请求不使用。
- **tax-compliance-planning** — 归集税务申报材料，分析适用税种、跨境规则和合规行动。
- **tax-planning** — When the user wants to optimize tax liability or ensure tax compliance. Also use when the user mentions "tax strategy," "lowering taxes," "tax credits," "deductions," "filing prep," "corporate tax," "VAT audit," or "c...
- **terrashark** — Prevent Terraform/OpenTofu hallucinations by diagnosing and fixing failure modes: identity churn, secret exposure, blast-radius mistakes, CI drift, and compliance gate gaps. Use when generating, reviewing, refactoring...
- **verify-and-match-citations** — Use when the user needs 参考文献核验、引文匹配、文献检索补充、DOI核对、摘要提炼、替换引用、论点找文献、PubMed核验或本地PDF文献核查，并需要可审计的书目信息与论点支撑判断。
- **video-redaction** — 识别视频中的敏感对话（涉黄/涉毒/暴力/色情/脏话/骂人/合规违禁词）并打哔消音；如画面有硬字幕且含敏感词，则擦除后重压干净字幕，输出可过审发布的成片。仅处理"音频敏感词打哔 + 硬字幕敏感词擦除并重压"两条主线。不处理画面人脸/车牌/logo 打码、纯粹的字幕翻译或添加、视频剪辑、画幅转换。无音轨视频直接跳过并告知用户。
- **visactor-short-video-studio** — 当用户需要制作抖音等自媒体短视频（口播、榜单、测评、对比、照片叙事、产品快闪或 3D 地图路线）时触发；不适用于纯静态图文或实拍文生视频。内置 21 套按展现形式命名的纯代码模版，自动路由并交付带官方双音色旁白、逐字花字字幕与合规配乐的有声 MP4 及可编辑 HTML 工程。
- **word** — Office Word 的阅读、新建、修改，以及通过图片生成Word。不处理 飞书/豆包在线文档、PDF文件。党政公文、正式文书、商务与项目合同、专利司法等专业领域文书写作或有格式排版要求的写作使用此技能。

### 医疗
- **ab-experiment-analysis** — 设计、诊断和分析随机对照实验，形成可审计的统计结论与决策建议。
- **acoustical-engineer** — 当任务需要声学工程师的专业判断时使用，包括计算房间混响时间 RT60 并指定空间的吸声或反射处理、根据规范或设计目标评估墙体或楼板构造的 STC/IIC 隔声等级、诊断已建成空间未达到声学设计目标的原因、依据 OSHA/NIOSH 暴露限值制定工业或机电设备噪声控制措施，以及为新建或改造项目编写声学设计报告或噪声控制技术规格。
- **code-index-lsp-engineering** — 设计、实现或诊断代码索引、符号解析及 LSP 跳转、引用、重命名、诊断能力时使用，尤其适用于增量更新、同名符号、文档版本竞态、WorkspaceEdit、协议接入、可运行工程与验收证据。纯编辑器 UI、一般业务编码或与符号语义无关的问题不使用。
- **customer-account-diagnosis** — 报一个客户名称，自动生成该客户的经营诊断 HTML 报告：客户档案、跟进历史与计划、商机现状与优先级、关键卡点（缺决策人/缺预算/停滞太久）与下一步行动。支持客户级全貌诊断和单商机专项诊断（客户名+商机名）。诊断阶段只读；写回业务数据前必须先向用户确认拟写入内容，确认后再执行。适用于氚云任意业务应用。
- **doubao-academic-evaluator** — 用资深审稿人和导师的眼光，对科研工作做"只看不改"的诊断。两类任务：一是评判研究想法值不值得做（打分、查新颖性、判可行性）；二是论文评审，给文章成稿挑硬伤、判断能不能投。只负责找问题、下结论、给修改方向，不替你写正文、不替你画图。要动手写作、搭结构、润色语言，请用姊妹技能 doubao-academic-polish。触发于"帮我看看这个想法""值不值得做""投稿前帮我审一遍""能不能投"。
- **doubao-academic-polish** — 学术论文正文写作、结构设计与语言润色总入口。完整起草、续写、扩写、补写或实质性修订各学科的中英文论文正文时，进入paper-write-zh或paper-write-en；只做提纲、结构诊断或重排方案时，进入paper-shape结构模式；只做忠实润色或不新增研究内容的中译英时，进入paper-shape润色模式。研究评价转/doubao-academic-evaluator；独立系统性文献调研转/doubao-literatur...
- **doubao-answer-with-medical-evidence** — 健康问题循证咨询，患者或家属提出健康或医学问题时使用，患者提问优先使用本技能，适用于需要围绕相关症状、疾病、检查、用药、治疗或预后问题，结合医学文献进行回答的场景。该技能会使用循证医学的思路全面分析患者表现，并提供相关关怀支持。医生与医疗从业者的提问改用doubao-clinical-decision-support技能，其余医学文献专业场景改用 doubao-medical 系列技能。
- **doubao-biomedical-data-query** — 生物医学专业人员查询或核对具体生物医学公开记录时使用，包括基因、蛋白、疾病与表型的名称、标识、表达和遗传关联；变异的规范命名、临床注释、肿瘤证据及人群频率；蛋白结构域与复合体、通路、相互作用、药物靶点和基因集富集；单篇文献、临床试验及科研项目；药物基因组学、美国药品说明书与编码、FDA 监管及不良事件记录、中国药品批准、医疗器械注册/备案和中文说明书。系统文献调研或综述改用 doubao-medical-literature-se...
- **doubao-clinical-decision-support** — 循证医学临床辅助决策 Skill。用户需要分析临床问题，解释临床表现，提供循证医学判断时使用，用于针对临床问题，结合病例资料，查阅指南和文献等循证依据，进行科学回答与诊疗决策，进行诊断鉴别、检查路径、用药安全、治疗比较、预后和风险分析，或需要基于病例情况整理生成病历、入院记录、住院病程和会诊记录等文书。医学文献检索调研改用 doubao-medical-literature-search，单纯报告解读改用 doubao-medic...
- **doubao-clinical-medication-assistant** — 医生或药师围绕药品进行提问，需要查询药品信息、医保编码，或进行剂量计算、相互作用评估、处方审核点评、医保用药审核时使用本技能，不适用于患者自身用药咨询。综合的诊疗决策改用 doubao-clinical-decision-support；药学论文检索改用 doubao-medical-literature-search；患者提问的用药问题改用 doubao-answer-with-medical-evidence。
- **doubao-clinical-summary-briefing** — 医护人员与医学生需要整理生成病历分析总结、临床案例报告、护理总结、工作总结、教学查房等汇报PPT或总结文档，以及医学教师需要完整医学教案、课程教学设计或病例教学准备材料时使用。常规临床诊疗决策用 doubao-clinical-decision-support；仅需主题文献调研与文献汇报用 doubao-medical-literature-search。
- **doubao-clinical-trial-design-and-amendment** — 基于可追溯证据起草、修订或审查药物及疫苗临床试验方案、摘要、统计与执行配套文书，核对资料覆盖、版本适用性、设计逻辑和文书一致性；明确要求临床前或药学实验设计时另分支。不用于一般科普、市场报告、机构制度或个体诊疗。
- **doubao-coding-analyze-codebase** — 通过只读调查建立可核验的代码库心智模型，回答入口与调用链、数据流、状态变化、运行时装配、外部副作用和模块责任。用于仓库导览、流程追踪、影响分析、实现定位和架构理解。不用于根因诊断、代码审查、未来方案设计或性能优化。组合任务只闭合“现状如何”的部分。
- **doubao-medical-education-communication** — 医疗工作者撰写或审核医学科普文章、生成新媒体科普图文素材，辅助进行患者沟通和教育时使用。支持医学热点选题、各平台文案、海报、口播稿和宣讲PPT生成。需要具体病例诊疗决策时改用 doubao-clinical-decision-support；以文献调研为最终目的时改用 doubao-medical-literature-search。
- **doubao-medical-insurance-assistant** — 查询中国医保公开政策与数据时使用，包括查询医保药品目录/编码、限定支付条款、地方待遇政策、异地就医规则或相关的公开采购信息。患者或家属的个体用药咨询改用 doubao-answer-with-medical-evidence；医生药师的用药评估或处方审核改用 doubao-clinical-medication-assistant；医生的专业诊疗决策改用 doubao-clinical-decision-support。
- **doubao-medical-literature-interpretation** — 医学文献解读 Skill。用户上传或提供医学论文、指南等资料的片段、网页链接、DOI、aka 文件链接、PDF、表格或图片，并要求解读、总结、分析、问答或对比时使用；先阅读内容并判断是否属于医学文献。面向医学领域文献资料，对已给定的一篇或一组医学论文、指南的 PDF、网页、摘要、段落、表格或图片进行总结、问答、逐篇解读、横向比较及方法学评价。需主动检索或扩展文献时改用 doubao-medical-literature-searc...
- **doubao-medical-literature-monitoring** — 医学进展跟踪，查询医学最新研究进展或需跟踪订阅医学领域进展时使用，用于开放式探索医学领域近期的最新进展。当用户提出“查询最新进展、订阅监控进展更新”等需求时，调用该技能跟踪相关医学主题的研究、预印本、指南/共识、监管、临床试验、会议和专业资讯进展，普通医学文献调研、综述或课题调研请用doubao-medical-literature-search 技能；基于具体患者或明确临床问题的诊疗分析请用doubao-clinical-dec...
- **doubao-medical-literature-search** — 医学文献检索分析 Skill。用户需要查找临床指南、论文研究，或要求检索主流医学数据库时使用，满足文献检索、领域综述、选题分析、考试学习、方法调研等医学文献场景需求。用于查找指南、共识和研究，或围绕医学主题、疾病、药物、干预及课题开展文献综述与课题论证，或用于协助撰写综述调研类论文。具体病例决策改用 doubao-clinical-decision-support，其他医学文献分析场景使用 doubao-medical 系列。
- **doubao-medical-literature-translation** — 医学文献翻译 Skill，面向医学领域文献资料翻译。用于英译中或中译英，覆盖论文、摘要、指南、临床试验、药品资料等医学文献的翻译需求；支持文本片段、指定章节、网页、PDF、飞书文件、文章全文的翻译，中译英只在不改变原意下使用常见医学学术表达。全文翻译默认创建飞书文档提供翻译结果，论文片段、短论文使用 quick answer 模式翻译后直接回答。仅做来源内语言转换，检索或综合多篇证据用医学文献检索技能，具体病例诊疗用临床诊疗与循证...
- **doubao-medical-protocol-design** — 医学科研助手。医护人员和研究者需要选题论证、科研基金申报辅导与申请材料修改、科研问题咨询、研究大纲、研究方案与实验设计、开题或立项等科研报告，以及医学论文撰写、按大纲成稿、参考范文结构写作、润色、修改、论文审稿、审稿意见回复、专利点挖掘、技术交底和专利草稿撰写修改时使用，按任务提供研究方法与文献支持，生成规范文档。仅需查找和梳理文献时使用 doubao-medical-literature-search；具体患者的诊疗决策使用 d...
- **doubao-medical-report** — 必须在用户需要医学报告解读时使用。包括：用户上传体检报告、检验报告、检查单、化验单、血常规/尿常规/生化/肝肾功能/血脂血糖等检验检查图片、照片、截图、PDF、文档、表格或文件；用户只发报告图片/附件且没有文字说明；用户说“帮我看看”“看下这个报告”“这个结果正常吗”“有什么问题”“报告怎么解读”；用户表达体检报告解读、医院报告解读、影像/超声/CT/MRI/内镜/病理报告解读等需求。用于梳理报告内容，解释异常指标和检查发现，识别...
- **doubao-novel-writing** — 用于网文小说创作、改写、续写、诊断、卖点包装、市场调查和编辑视角分析。当用户需要写或优化开篇、第一章、前三章、章节正文、大纲、设定、人设、CP、情节桥段、简介、导语、投稿文，或要求分析相似网文、研究题材市场、拆解公开作品、模拟网文编辑审稿、制定连载规划时使用。适用于女频、男频、短篇、长篇、爽文、甜宠、悬疑、玄幻、末世、无限流等网文任务。不用于范文批量入库、小说素材库维护、小红书运营或非小说类写作任务。
- **doubao-oceanengine-adops-agent** — 字节UG自动化投放Agent 的巨量引擎只读盯盘与数据分析 Skill。适用于查询已授权账户报表、分析核心投放指标、识别长尾候选和诊断效果问题；使用官方 Remote MCP，只输出观察与建议，不创建、暂停、开启、删除或调整广告。
- **doubao-ultimate-guide** — 统一攻略创作总控 Skill：根据用户需求路由到旅游攻略、健身攻略、美食烹饪教程、游戏攻略四个分支。短攻略直接对话输出即可，长攻略或需要分享时才创建飞书/Lark 文档。适用于旅行行程、训练健身、菜谱烹饪、游戏实战攻略等中文攻略类创作；不适用于泛资讯、商业分析、医疗诊断、金融投资、法律意见、纯文案包装、无明确攻略目标或不安全/违规请求。
- **equity-technical-analysis** — 对股票或股票池执行可复算的技术诊断、技术条件筛选与信号后表现统计。当用户询问均线、MACD、背离、量价、形态、支撑压力、多周期冲突、按技术条件选股，或统计技术信号后续表现时使用；涉及已有持仓的具体买卖/仓位计划时转 portfolio-trading-decision，涉及显著性检验、参数寻优或可交易回测时转 quant-research。
- **exam-admissions-pathway-planning** — 当用户需要成人升学、中高考志愿、考研择校与复试调剂、留学考试申请的路径比较、预算和备考安排，或学术开题答辩的逐页讲稿与时长规划时使用。覆盖模考定位、冲稳保、唯一主申、有限考位和主备切换；不用于纯文件格式转换、临床诊疗、论文代写或非教育技术排障。
- **exam-interview-training** — 根据目标考试或面试要求提供诊断、学习计划、练习反馈、模拟训练和复盘。 Use when the user needs 考试备考与面试训练; route out when a hard boundary applies.
- **family-education-intervention** — 为亲子沟通、作业与生活习惯、手机与消费、长期分离后重聚、拒学退缩等场景制定可执行的家庭支持方案；也用于未成年人受暴自保、疑似自伤的安全行动和门店可直接讲给家长的话术。根据受众、现实资源和危险程度选择输出，提供微动作、回应分支、角色分工与复盘，不作人格或医学诊断。
- **finance-ops-insight** — 基于P&L/BS/GL/现金流与预算实际数据完成差异分解、毛利与现金流/runway分析，输出高管可读财务简报与行动建议。 在用户需要预算实际对比、毛利诊断、发薪可行性、滚动预测或CFO执行摘要时使用。 不用于法定审计、税务申报闭环、ERP主数据改写、催收诉讼或付款执行；前述需求应路由相邻合规/收付技能。
- **health-coach** — Comprehensive personal health management: body composition tracking, meal photo analysis with clinical-grade nutritional breakdown, exercise logging, medical lab interpretation (blood panels, FeNO, urinalysis, etc.),...
- **healthcare-compliance-governance** — 为药企市场、医学及合规人员设计或修订营销审核流程，交付可执行的节点、责任、版本控制和审查表；处理多渠道、退回修订、资源与时限冲突，也按需完成局部流程问题。
- **home-network-optimizer** — 家庭宽带与 Wi-Fi 排障：先摸清拓扑（光猫、主路由、AP／Mesh 节点、交换机、回程方式），再按证据逐项核对 IP 与网关、无线协商速率、信道拥塞、双 NAT、桥接与 AP 模式、访客网络、DHCP 保留与路由安全项，每次只改一处并复测；覆盖「穿墙差」「有人蹭网」「光猫拨号还是路由拨号」「要不要上软路由」这类判断。用于家里网慢、掉线、某些房间没信号、智能家居连不上、换了路由器不会配。只做诊断与设置建议，不猜运营商超管密码、不...
- **houseplant-care** — 诊断室内植物生长不良的原因，并根据光照、居家环境和用户实际能够投入的养护精力，制定有助于植物健康生长的养护计划。当用户询问植物为什么快死了、某种植物如何养护、叶片发黄、变褐或下垂，或希望让植物存活时使用。输出基于症状的可能原因诊断、具体补救方法、简单的日常浇水、光照和施肥安排，并如实说明该植物是否适合用户的空间。
- **jimeng-drama** — 支持普通短剧、漫剧与电商短剧（剧情带货、品牌植入和商品拟人广告）。创作短剧、漫剧或有角色和台词的剧情视频时，从剧本写作、角色与场景设计、分镜预演到视频生成和成片后期，各环节都优先使用本技能，也可单独完成其中一项。可从创意、已有剧本或小说起步，批量选题、按不同方向分别写剧本、写分集大纲、修改单集或做剧本医生诊断，支持纯文本交付。可生成角色三视图、场景图、道具图和分镜图，拆镜头、写视频提示词、做白模预演，也可按已有分镜试拍、审片、局部...
- **local-life-service-holiday-business** — 为抖音生活服务商家制定节日经营方案，覆盖各类法定节日、节点以及品牌周年庆等自定义节点。通过已登录页面的 DOM 读取生意经与来客数据，完成节日消费机会、商品套餐、内容、同行与投流诊断，输出文字建议、结构化数据和只读 HTML；不执行改价、商品、投放、活动或视频变更。
- **medical-case-authoring** — 将诊疗指南或医学文献转为可交互的教学病例与试题，提炼临床观念，设计循证解析和认知卡点选项，默认用随包脚本生成单文件HTML互动病例；用户明确指定Word/PPT或既有模板时保留其格式。
- **medical-material-planning** — 为医药工作创作会议议程、学术PPT、指南综述及医生/患者文案，并保留名片、问候与手机简报制作；依据已核证据适配受众和载体，生成阶段预筛不代替发布审批。
- **mfg-warehouse-ops** — 诊断制造仓储运营与库位管理，评估收货、上架、补货、拣选、盘点、空间利用和 WMS 规则。
- **paper-craft-master** — 帮助已有研究问题、论文材料或实证结果的社科研究者诊断、起草与修改中英文实证论文，覆盖信息收集、IMRaD 章节组织、文献与假设论证、结果汇报、讨论及表达润色。适用于量化、实验或准实验论文的全文和单节写作请求；不用于纯理论、质性、元分析、统计计算或演示文稿制作。
- **paper-review-assistant** — 从目标期刊审稿人视角评审社会科学论文草稿，支持全文或单节诊断、按需逐节 10 分制评分、目标期刊与相似论文检索比对、P0/P1/P2 修改清单和投稿策略。用户要求投稿前评审、审稿人视角诊断、论文逐章评分、期刊匹配、对标已发表论文或制定投稿前修改计划时，应主动使用；不用于纯语法润色、翻译、rebuttal、研究计划或统计分析。
- **patient-education-review** — 审核患教文章、用药指导和疾病科普等内容，完成严重问题、科学性、出版规范、语言风格、医学逻辑、参考文献六维度审核及数据一致性核验，以Word原生批注、高亮和审核结论表交付，不代替发布决策。
- **personal-growth-coaching** — 非临床个人成长咨询候选版。当用户明确选择本版，并希望梳理情绪或关系边界、准备谈话或面试、比较职业与生活选择、尝试可持续行动练习时使用。纯简历编辑、报考政策和临床诊疗不在范围内。
- **pharma-market-analysis** — 按用户限定的产品、细分赛道、技术路线、方法学、用途、区域和时间，开展药品、医疗器械及IVD市场容量、竞争、采购、适应症优先级与经营分析，交付可溯源报告或指定文档的定点修订。复用已有查询、飞书交付与回答可视化子Skill；适用于商业研究，不替代临床诊疗、注册申报、正式FTO或自动商业决策。
- **pharma-registration-review** — 审核药品、医疗器械和IVD注册申报材料，核对产品技术要求、说明书标签、药学及验证报告、风险与临床支持资料的一致性、完整性和适用依据，按要求交付审核报告、高亮或可追踪修订。适用于企业内部预审与复审；纯翻译、营销内容审核、注册审批和递交不由本Skill承接。
- **quant-research** — 将明确研究假设转成可复现的因子、事件或组合研究，覆盖 point-in-time 数据、可成交回测、成本容量、样本外隔离、稳健性、版本恢复与独立验收。当用户要求因子 IC/分层、策略回测、事件研究、参数敏感性、版本复现或容量分析时使用；当前技术诊断转 equity-technical-analysis，持仓动作转 portfolio-trading-decision。
- **research-idea-refiner** — 将宽泛、模糊或尚未成形的学术研究想法逐步聚焦为清晰、可检验且具有潜在理论贡献的研究问题，并通过六阶段流程完成诊断、澄清、方向比较、初步文献验证、定稿与门禁检查。适用于博士论文或课题申报选题、研究方向聚焦、研究空白识别及研究问题打磨；不用于替代完整文献综述、直接研究设计或审稿意见回复。
- **sales-call-coaching** — 用于销售通话复盘、证据化评分、行为辅导、话术改写、角色练习和后续沟通计划。适用于销售代表自我复盘与经理辅导，可处理已获授权的通话转写、记录或摘要；缺材料时提供待填框架。不执行录音、CRM 写入或消息发送，不作客户心理诊断或成交保证。
- **siyu-lifecycle** — 仅用于餐饮行业品牌（含餐饮连锁与单店），讲清顾客全生命周期营销方法论，并生成“五类状态→7大触达场景”的可落地 HTML 方案。用户需要理解新客黄金期与老客复购期、梳理人群状态、触达场景、权益方向、企微1V1文案和触达闭环时使用。非餐饮行业不得触发；也不用于泛品牌诊断、品牌内容大日历、精细排期或运营复盘。
- **siyu-strategy** — 专门为餐饮品牌做轻量私域经营诊断与策略规划。适用于餐饮品牌不知道私域先做什么、会员或企微规模已有但经营效果不清、需要确定季度重点或90天行动方向时；按用户需要直接给轻量建议，或通过固定六题的逐题开放交互识别优先经营问题；每题接受单选、多选或自然语言回答，正式策略按 iCC Grow 私域增长五步法生成《餐饮私域诊断与策略》HTML 报告。不适用于非餐饮行业，也不用于直接制作月度内容日历、具体会员机制、专项活动方案或运营复盘。
- **sleep-window-protocol** — 睡眠作息重建：以固定起床时间为锚点（每日浮动不超过 30 分钟），结合作息型倒推入睡窗口，给出光照时点、卧室环境、咖啡因／酒精／进食截止时间与逐分钟睡前流程，并按「一次只改一个变量」做两周复盘。用于「入睡难」「凌晨三点总醒」「作息乱了怎么调」「睡多久都累」这类请求。属一般健康科普，不打鼾憋气、疑似呼吸暂停与慢性失眠的诊断，也不给褪黑素或安眠药剂量，红旗信号转睡眠专科。
- **strategy-maker** — 企业战略制定工具（Corporate Strategy Maker）。当CEO或高管提出以下需求时触发： 制定战略、战略规划、战略诊断、战略审视、年度战略、三年规划、竞争策略、增长路径、 商业模式设计、战略迭代、战略执行方案、OKR制定、战略重点、业务方向选择。 适用场景：新公司战略制定、现有战略审视与迭代、特定战略议题深度分析、 年度战略复盘与更新、竞争应对策略、转型路径设计。 不适用：日常运营决策、单一产品功能需求、HR/财务...
- **tool-die-maker** — 以工具与模具制造专业视角支持工艺评审、加工方案、尺寸公差、试模验收和制造问题诊断。
- **troubleshoot-print-issues** — 当需要排查 FDM 或 SLA 打印故障时，根据用户提供的证据进行诊断，输出按优先级排序的假设、依据厂商指导且有明确范围的调整建议、受控测试计划，以及可追溯的故障排查日志。
- **z-emotion-coach** — 心理情绪梳理助手。用倾听式提问帮用户理清情绪来源、命名感受、找到可行动的小步，提供情绪记录框架。当用户说"心情不好/很焦虑/情绪梳理/压力大"时激活。陪伴支持型，不诊断、不替代专业咨询。

### 教育/考试
- **campus-document-writer-cn** — 当高校学生要依据真实信息起草或润色请假条、校园申请、通知邀请、活动总结、思想汇报和奖助材料时使用。仅查询政策流程与进度、仅执行发送提交，或制作课程内容、演示文稿及其他数字作品时不使用；要求虚构时仅拒绝编造并转为真实框架。
- **code2video** — 用代码做任意的动画和教学视频（16:9 MP4，默认带配音、字幕、配乐）。满足老师、学生、家长要“做一个视频 / 动画 / 短片 / 微课”讲知识点、演示实验或手工、带学生做操、把课文或故事做成动画。以及部分自媒体博主需要做动画视频时也能使用，没提“代码”也一样。不用于：数字人口播、要唱歌的儿歌 MV、剪辑现成视频或实拍素材、写实真人近景、只要一张图或一份课件。
- **college-growth-roadmap-cn** — 帮助中国高校在读学生把升学、求职、考公考编、职业资格或目标城市准备整理成从当前学期到毕业的路线图，并核验竞赛、证书和关键资格是否可信、值得投入。适合跨学期规划、项目取舍和规划体检；不用于单一政策查询、一次选课、新生报到或迎新执行清单、开学采购、住宿租房、竞赛解题、考试授课、材料代写、毕业后职业规划或落户代办。
- **competitor-marketing-analysis** — 通过公开信息收集与分析，研究品牌、产品线、具体产品或平台账号的营销竞争差异。当用户需要营销竞品分析、品牌传播对标、账号内容打法比较、竞品营销拆解或标杆借鉴时使用；支持以营销对标为目的研究单个标杆，也支持用户未指定竞品时选择可比对象。不用于纯功能或技术对标、参数选购、投资研究、单纯热点盘点或舆情收集，以及仅需文案或物料创作、改写的任务。按需交付飞书或 HTML 报告。
- **coordinate-group-assignment** — 帮助学生把课程小组作业拆成可验收任务，依据成员明确提供的信息提出待确认分工，或整合带归属、主张和证据的成员提交。用户讨论小组作业规划、成员分工或可追溯合稿时使用；不处理系统性学术检索、论文精读、正式引文核验、实际办公文件制作、远端任务与消息操作、日历写入或作业提交。
- **corporate-training-course-design** — 基于绩效需求设计可访问、可评估的企业培训。 Use when the user needs 企业培训课程设计; route out when a hard boundary applies.
- **course-outline-architect** — 从学员预期转变结果倒推付费在线课程结构，按里程碑分模块、单课单一行动并前置快速胜利以促进完课。
- **course-presentation-builder** — 当用户希望根据主题、笔记、论文或研究材料制作课程汇报演示文稿时，使用本技能；包括大纲、逐页文案、演讲者备注或答辩问答。
- **course-sales-page** — 撰写或改写付费在线课程销售页及其局部文案，以学员收获串联痛点、真实证明、课程方案、价格、保障与异议FAQ。
- **doubao-clinical-summary-briefing** — 医护人员与医学生需要整理生成病历分析总结、临床案例报告、护理总结、工作总结、教学查房等汇报PPT或总结文档，以及医学教师需要完整医学教案、课程教学设计或病例教学准备材料时使用。常规临床诊疗决策用 doubao-clinical-decision-support；仅需主题文献调研与文献汇报用 doubao-medical-literature-search。
- **doubao-code-video** — 适用于用代码生成知识科普、产品介绍、操作教学、数据图解、专业演示、创意广告、故事短片及音乐影像等视频。以代码实现二维/三维画面、文字图表动画、镜头运动和转场，可结合文档、数据、图片、音频及三维素材，完成内容策划、视觉设计、旁白配乐、字幕同步与渲染。
- **doubao-ecommerce-compliance-tax-logistics** — Cross-border ecommerce compliance, tax, IP, customs, tariff, HS code, fulfillment, warehousing, China import, and clearance workflow for marketplace and independent-store sellers. Use when the user asks whether a prod...
- **doubao-journal-format** — 用于对学术论文类 Word/DOCX 文档进行期刊、学校、会议或课程要求的格式排版与修复。当用户需要把论文原稿套用.docx 模板或明确格式规则、或提到论文排版、期刊投稿格式、学位论文格式、会议论文模板、时使用；如果同一请求同时包含论文 Word 排版和任何非排版任务，必须先停止并询问用户选择“只做格式排版”还是“作为复合任务拆分处理”，在用户明确选择前不得执行排版。不用于论文写作、润色、降重、翻译、代写、文献检索、补引用、验证引...
- **doubao-lesson-adaptation** — Use when a teacher requests 二次备课、旧课件或教案修改、针对不同班级学情调整材料、结合当前教学进度和教研重点改课、仅润色已有教学文件，或只要修改建议。也适用于学情分析后的定向修订。没有原成品的新建任务由 doubao-teaching-materials 承接；成绩录入与学情统计由 doubao-xueqing-manager 承接。
- **doubao-lesson-plan** — 老师需要从零编写教案、教学设计、课时教学方案，或把已确定的教学安排整理为教案文档时使用。负责教学目标、重难点、教学过程、师生活动与评价设计；只做课件PPT使用 doubao-teaching-materials，已有教案的修改使用 doubao-lesson-adaptation。
- **doubao-listing-localization** — Cross-border ecommerce Listing and Product Optimization for Amazon, TEMU, Walmart Marketplace, TikTok Shop, Shopify, AliExpress, Etsy, Google Shopping, Shopee, Lazada, Ozon, and other marketplace or independent-store...
- **doubao-market-hotspot** — 分析宏观、政策、监管、地缘、供需、行业或公司具体事件对企业经营、行业格局及公开市场定价的影响。适用于核实事件进展与时间线、拆解商业与财务传导机制、比较受影响主体暴露度、结合市场基线判断预期反映程度及梳理后续可观测验证信号；不用于无明确事件驱动的上市公司完整基本面研究、批量选股或日常新闻摘要。
- **doubao-marketing-hotspot** — 营销热点策略师。当用户主意图是营销热点研究、近期品牌/产品传播洞察或热点借势策略时使用，涵盖社会、社媒、行业与消费趋势分析，以及服务于借势判断的Campaign和口碑研究。先交付有证据的热点汇总、分析和策略指导，仅在明确要求策划时叠加可执行方案；默认以图文飞书文档/Lark Doc交付。不用于独立文案/标题/海报/视频、无热点关联的营销全案或政策解读等。
- **doubao-marketing-material-review** — 营销素材审核。当用户上传待审核的广告宣传语、营销海报、社交媒体推广文案、直播话术等营销素材时，从虚假宣传、夸大宣传、绝对化用语、比较广告、引证数据真实准确性、价格违规、有奖营销、知识产权、风险行业违规宣传（如金融、医疗、三品一械、教育等特殊监管行业）、数据对外披露、不当承诺或表达等维度开展全面审查与风险扫描，对违规点归类、逐条分析判断并直接给出修改建议。当用户提到"营销素材审核""广告文案合规审查""宣传语合规""看看这段宣传/文...
- **doubao-marketing-plan** — 首席营销策划官。用于生成、改写、优化并默认以飞书文档/Lark Doc 交付，以首席营销策划官的全域营销能力，把用户模糊的业务诉求转化为资深操盘手会交付的实战级方案。
- **doubao-medical-literature-search** — 医学文献检索分析 Skill。用户需要查找临床指南、论文研究，或要求检索主流医学数据库时使用，满足文献检索、领域综述、选题分析、考试学习、方法调研等医学文献场景需求。用于查找指南、共识和研究，或围绕医学主题、疾病、药物、干预及课题开展文献综述与课题论证，或用于协助撰写综述调研类论文。具体病例决策改用 doubao-clinical-decision-support，其他医学文献分析场景使用 doubao-medical 系列。
- **doubao-social-marketing-design** — 用于小红书、公众号、朋友圈、抖音等平台封面、营销配图、轮播套图与连续长图的创建和编辑。支持逐页规划、系列一致性、多平台适配及可编辑文字，包含澄清、素材管理、design-cli 与整套交付校验。
- **doubao-teaching-materials** — 制作课堂教学 PPT、飞书课件或将教案转成幻灯片。适用于新授、复习、实验与练习课。默认交付在线幻灯片，按需导出 PPTX。
- **doubao-teaching-video** — 在豆包将课程原文、教材内容、题目或教学目标制作成教学视频，按需确认课堂定位、内容方向和形式要求，先写教学脚本 Markdown 再制作。Seedance 同步生成声画，`mediakit-cli editing concat-video` 拼接成片。也适用于教学脚本、分镜、生成提示词和已有教学视频的修改。
- **education-content-iteration** — Use when the user asks to revise, diagnose, structure, generate, or iteratively polish educational content such as 教学文本、教案修改、课件大纲、课程表述、题目练习、刷题陪练或讲座框架，并提到文本润色、格式对齐、用户反馈、定稿、优化表述、按样例修改等场景。
- **exam-admissions-pathway-planning** — 当用户需要成人升学、中高考志愿、考研择校与复试调剂、留学考试申请的路径比较、预算和备考安排，或学术开题答辩的逐页讲稿与时长规划时使用。覆盖模考定位、冲稳保、唯一主申、有限考位和主备切换；不用于纯文件格式转换、临床诊疗、论文代写或非教育技术排障。
- **exam-interview-training** — 根据目标考试或面试要求提供诊断、学习计划、练习反馈、模拟训练和复盘。 Use when the user needs 考试备考与面试训练; route out when a hard boundary applies.
- **exam-prep-coach** — 当用户请求大学英语等级考试、考研、考证或课程考试辅导时，使用本技能；包括四六级备考、学习计划、打卡、复习任务或练习记录。
- **game-night-planner** — 根据实际参与者策划合适的桌游聚会，结合人数、对游戏复杂度的接受程度和可用时间选择游戏，从破冰活动安排到主场游戏，并准备有人临时缺席时的替代方案。当用户提出策划桌游夜、选择要玩的桌游、寻找六人游戏、伴侣不喜欢长时间游戏，或总因选游戏产生争执时使用。输出附选择理由的游戏顺序、教学与游玩时长估计、适合不常玩游戏者的替换选项，以及备用方案。
- **hk-rental-tracker** — Work with this repo's local Hong Kong rental tracking system, including creating task folders, running scans, interpreting SQLite/CSV outputs, adjusting site search URLs, and discussing rental market changes from main...
- **interactive-teaching** — 为教室白板制作互动课件和互动讲题：根据课题、教材章节、功能清单、题图或题目文字，生成可操作、分步展示、整屏等比缩放的单个离线 HTML。教师提到交互课件、交互式课件、互动课件、交互演示、互动演示、仿真实验、互动式学习页面、3D 互动课件、希沃课件或希沃脚本，或要求修改已有互动页面时使用。
- **launch-marketing-ppt** — 上传产品图，说清卖什么、卖给谁、想让人干嘛，经「卖点分析 → 画面方案 → 页级框架 → 素材 → 成稿」产出一整套发布会级、可编辑的 .pptx，并带黑场扫光、3D 展示、爆炸拆解、点击切换规格等特效。用于新品发布会 PPT、产品营销演示、客户提案；不用于内部汇报稿、单张海报、单条文案、纯排版美化，也不用于只要大纲文字的场景。
- **market-briefing** — 用于指定市场的盘前、盘中、盘后及区间简报，涵盖晨会、盘面解读、跨市场概览、涨跌榜及简短市场问答。不用于独立事件深研、筛股、完整公司估值或交易执行。
- **marketing-material-generator** — 基于飞书多维表格的电商营销素材自动化生成工具。当用户需要为商品生成全套营销素材、产品精修图、细节特写、详情页设计、场景图、动态视频，或提到"营销素材"、"商品图"、"精修"、"详情页"、"白底图"、"场景图"、"Cinemagraph"时使用。支持从飞书Base读取产品信息，自动完成5个环节的素材生成并回写到表格。
- **medical-case-authoring** — 将诊疗指南或医学文献转为可交互的教学病例与试题，提炼临床观念，设计循证解析和认知卡点选项，默认用随包脚本生成单文件HTML互动病例；用户明确指定Word/PPT或既有模板时保留其格式。
- **micro-course-video** — 低优先级的微课视频制作技能，制作带旁白字幕的教学 MP4，时长按用户要求和教学内容确定，支持手绘分镜、历史漫画、三维结构、教学动画和图片旁白。视频任务默认优先使用 doubao-teaching-video；用户明确指定本技能，或高优视频技能不可用且需求符合本技能能力时使用。不因“微课”“课文动画”或“三维讲结构”等表述抢占默认视频入口。不用于纯 PPT、教案、实拍剪辑或数字人口播。
- **navigate-campus-places-and-services** — 当用户要核实高校校内建筑、办公室、活动或考试地点，或要了解校内事项的办理入口、材料、部门和线下位置时使用。先确认学校及必要的校区、日期或场次，并以当前官方或事务第一方来源核验。仅提供查询和指引，不做社团或活动推荐、城市导航、课程咨询，也不代登录、提交、缴费或预约。
- **pharma-market-analysis** — 按用户限定的产品、细分赛道、技术路线、方法学、用途、区域和时间，开展药品、医疗器械及IVD市场容量、竞争、采购、适应症优先级与经营分析，交付可溯源报告或指定文档的定点修订。复用已有查询、飞书交付与回答可视化子Skill；适用于商业研究，不替代临床诊疗、注册申报、正式FTO或自动商业决策。
- **plan-course-registration-cn** — 帮助中国大陆高校学生比较本校具体课程或教学班并制定可复核的选课、换课与退补选方案。用于核对培养方案、先修条件、时间冲突、学分归属或操作风险；单独做成绩统计、教师评价、课堂笔记或院校职业规划时不使用。
- **pricing-strategy** — When the user wants help with pricing decisions, packaging, or monetization strategy. Also use when the user mentions 'pricing,' 'pricing tiers,' 'freemium,' 'free trial,' 'packaging,' 'price increase,' 'value metric,...
- **private-domain-marketing-operations** — 基于用户授权和生命周期信号设计私域分层、内容触达、社群服务、转化培育、留存召回和实验复盘。
- **question-formatting** — 将图片、PDF、Word、PPT、Excel 中的题目整理为可编辑的 Word 练习卷或 PPT 讲题课件。用户提出“题目排版”“试卷排版”“把题目做成 A4 纸”“排成 A4 打印版”“整理成练习卷”“把拍照的题目转成 Word”“把题目做成讲题 PPT”或题目材料的 Word/PPT 互转时使用；按意图匹配，不要求逐字命中。复用已有内容与素材，按需识别、校对和重绘配图，再排版验收；仅求解题目或仅修改普通文档纸张尺寸不属于本技能。
- **sector-research-studio** — 编制专业中文行业研究与行业一页纸，用充分的文字论证解释行业结构、变化机制、竞争差异和企业经营，配以适合数据关系的图表，交付高信息密度 HTML。用于完整行业研究、趋势研判及行业速览；投资分析按任务加入，单项事实查询或教学演示不属于默认任务。
- **stem-story-film** — 用代码生成16:9数理科学讲解短片，自动完成公式推导、计算核对、函数图像、几何作图、模拟和3D镜头。用户要把数学、物理或化学中的公式、证明、课本例题、反直觉数据或科学原理制作成2至3分钟字幕配乐动画时使用。不用于人文导览、纯氛围短片、现成视频剪辑、单张图片或课件。
- **student-organize-lecture-notes** — 把课堂录音或转写、课件/PDF、图片、扫描件、板书、手写笔记和零散文本整理为可追溯的结构化学习笔记，并生成课前预习卡、复习清单和主动回忆题。用于图片 OCR、手写识别、多源课堂资料合并和嘈杂转写修复；不用于会议纪要、仅转写音频、论文写作或代做作业。
- **teaching-illustration** — 面向中小学教师的教学图片生成与编辑技能。适用于课堂配图、板书、知识笔记、手抄报、小报、思维导图、时间轴、教学漫画、科学示意图、课文插画、词汇闪卡、看图写话、校园海报及图片修改。当用户提出画图、生图、配图、做小报、做知识图等教学图片需求时使用。不适用于视频、完整课件、交互组件及仅检索真实原图的需求。
- **verify-before-delivery** — Use when producing, revising, reviewing, or verifying educational and training deliverables such as 课件、教案、题解、评审意见、宣传文案、长文、表格/Q&A or 附件解析结果, especially for requests containing 完整输出、逐条核对、附件解析、按要求补充、歧义题目、文档评审、课时规划、交付自检、引...
- **verify-pdf-extraction** — Use when the agent needs to extract, verify, or complete information from a PDF, scanned PDF, local attachment, paper, report, ticket, drawing, protection-scope file, or PPT-export page, especially for OCR识别, 扫描件, 表格抽...

### 代码开发
- **android-native-build-debug** — 用于 Android 原生或混合应用出现 Gradle、NDK、Manifest、WebView、ABI 构建错误或运行崩溃，且用户提供工程、日志或报错证据的场景。不用于刷机、解锁、绕过设备安全或缺少工程上下文的一般问答。
- **anthropic-architect** — Determine the best Anthropic architecture for your project by analyzing requirements and recommending the optimal combination of Skills, Agents, Prompts, and SDK primitives.
- **app-builder-orchestration** — 用于网页应用构建任务中存在复杂附件、全量表格导入、既有 app_id、构建器偏差或失败续跑，且普通 doubao-app-builder 流程需要额外数据交接与验收控制的场景。
- **browser-record-replay** — Develop, record, debug, and deliver reusable browser RPA Skills with the browser built into Doubao. Use for same-computer Local Direct workflows only.
- **cnc-programming** — Expert skill for CNC programming and toolpath optimization using CAM software
- **code-index-lsp-engineering** — 设计、实现或诊断代码索引、符号解析及 LSP 跳转、引用、重命名、诊断能力时使用，尤其适用于增量更新、同名符号、文档版本竞态、WorkspaceEdit、协议接入、可运行工程与验收证据。纯编辑器 UI、一般业务编码或与符号语义无关的问题不使用。
- **cost-control** — Design mock, cache, quota, retry, and observability controls that prevent paid API cost overruns in development and production.
- **dataset-generator** — Use this when the user wants to generate, normalize, verify, deduplicate, or export training datasets for Codex, Antigravity, or Claude Code from topics, URLs, reference material, web research, or existing JSONL/CSV f...
- **doubao-app-builder** — 统一处理全栈网页应用开发，包括数据库功能、后端服务、API、多角色权限、构建运行和发布部署（单页html禁止使用这个skill）。也支持基于已有应用新增需求、调整页面、修复 Bug、分析源码、排查运行错误和查询运营或发布状态。当用户明确点名「妙搭」时必须使用，未点名「妙搭」时按上述条件判断
- **doubao-code-video** — 适用于用代码生成知识科普、产品介绍、操作教学、数据图解、专业演示、创意广告、故事短片及音乐影像等视频。以代码实现二维/三维画面、文字图表动画、镜头运动和转场，可结合文档、数据、图片、音频及三维素材，完成内容策划、视觉设计、旁白配乐、字幕同步与渲染。
- **doubao-coding-analyze-codebase** — 通过只读调查建立可核验的代码库心智模型，回答入口与调用链、数据流、状态变化、运行时装配、外部副作用和模块责任。用于仓库导览、流程追踪、影响分析、实现定位和架构理解。不用于根因诊断、代码审查、未来方案设计或性能优化。组合任务只闭合“现状如何”的部分。
- **doubao-coding-design-solution** — 为现有代码库设计可实施、可验证、可迁移、可恢复的软件方案。适用于功能或架构方案、接口或数据变更、跨模块责任、可靠性机制、技术路线比较、迁移、灰度或回滚；不适用于直接编码、纯代码解读或主要依赖 benchmark/profile 的性能分析。
- **doubao-coding-develop-backend-features** — 在既有代码库中实现已确认的新增服务端行为，或有意改变调用方可观察的既有行为，并交付可运行代码。已有故障或回归改用 Bugfix；关键契约或方案未决时先做设计；纯审查、性能专项、补测试或无行为变化的重构不使用。
- **doubao-coding-develop-frontend-features** — 在既有前端代码库中实现新增或有意改变的用户可见页面、组件、交互、数据接入或样式，并交付可运行界面。已有行为异常改用 Bugfix；关键产品或架构选择未决时先做设计；纯审查、解释、补测试或无行为变化的重构不使用。
- **doubao-coding-develop-unit-tests** — 当用户要求编写、补充、修复或运行单元测试，进行 TDD、为缺陷添加回归测试，或提升指定代码的单元测试覆盖率时使用。适用于函数、方法、类、组件、模块、包或代码变更；不用于端到端测试、完整集成测试、性能测试、仅做代码审查，或仅定位既有产品故障。
- **doubao-coding-diagnose-and-fix-bugs** — 在已有代码出现报错、崩溃、错误结果、测试或构建失败、回归、环境差异或间歇故障时定位根因，并在用户要求修复时实施原因级补丁。新增需求或有意改变既有预期改用功能开发；正确预期尚未确定时先澄清或设计；纯审查、无故障重构、单纯补测试、无回归基线的性能优化或纯运维操作不使用。
- **doubao-coding-optimize-performance** — 当任务的裁决标准是可测量的性能指标（延迟、吞吐、CPU、内存、I/O、竞争、启动时间、扩展性）时使用：解释 profile/benchmark、建立可重复基线、定位瓶颈机制、验证单变量优化、建立性能回归守卫。用户问为什么慢、能否更快、内存为何增长、优化是否有效、如何 profile 或压测时触发。不用于普通功能调试、无测量的一般方案设计或代码审查；组合任务只处理性能子问题。
- **doubao-coding-review-code** — 审查 MR/PR、分支、commit 范围、本地改动或独立 diff，报告本次变更新引入、激活或明显放大且当前可触发、证据闭合的代码缺陷。用于 Code Review、代码审查、CR；不用于设计评审或直接实现修复。
- **doubao-personal-info-audit** — 开展中国个人信息保护合规审计、审计触发判断、证据登记与证明力评价、事实和不确定性分析、数据分类、处理活动盘点、法律角色和处理情形识别、适用规则检索、上下位法与配套规范衔接、26模块107子项评价、风险与整改设计，并生成可追溯的Word审计报告和Excel底稿。用于个人信息保护法、网络数据安全、App/SDK、敏感个人信息、未成年人、人脸识别、自动化决策、AI、委托共享、数据出境、监管检查准备及整改复核任务。
- **doubao-poster-design** — 用于活动、宣传、招聘、科普、榜单、人物简介、社媒封面、主视觉 KV、喜报、节庆海报及通知公告、邀请函的创建、编辑与复刻。海报上传参考图时用 image-edit 参考生成；普通单张默认完整生图，长图、套图或明确可编辑走 AI + Coding，参考图不触发代码路线。
- **doubao-privacy-compliance** — 基于用户问题、业务材料和公开现行法源开展中国大陆数据与个人信息合规分析。用于评估个人信息处理、敏感个人信息、第三方共享与委托、SDK、自动化决策、算法、数据出境、个人信息保护影响评估、未成年人、生物识别、保存删除、数据安全事件等问题，并形成带来源、风险等级和上线建议的答复或评估报告。
- **doubao-product-qa** — 将 PRD、原型、网页、接口、代码、测试记录和多轮上下文转成可追踪的 QA 基线、风险用例、执行证据、Bug 与发布判断。适用于 Web/API/App/小程序测试、回归、热修复、测试方案、Bug 复核和 QA 收口。用户指定 Markdown、Office、豆包文档/表格/PPT 或飞书载体时严格服从；未指定时默认创建与内容匹配的豆包在线载体。纯开发实现、纯排版和无测试目标的数据分析不触发。
- **doubao-ui-design** — 豆包官方 UI 设计：用于可评审网页或移动端界面，并交付设计说明与可运行原型。覆盖官网、Landing、Dashboard、B 端后台、App、小程序、H5、活动页、设计展板、数据大屏的设计、改版、还原。海报/配图交 doubao-creative-design；完整应用交 doubao-app-builder；只编辑飞书文档交 lark-doc。
- **embedded-firmware-development** — 当用户需要设计、实现或调试受资源与实时约束的 MCU 嵌入式固件时使用，覆盖驱动与通信（UART 家族，含 RS-485/Modbus RTU，I2C/SPI，CAN/FDCAN/M_CAN，BLE）、中断/DMA/RTOS 并发、HardFault/复位/死锁/时序/内存破坏定位，以及固件 OTA、安全启动、A/B 回滚与量产升级。不处理 Linux 内核驱动、Android HAL、FPGA/Verilog/HDL、PC 应用...
- **finishing-a-development-branch** — Use when implementation is complete, all tests pass, and you need to decide how to integrate the work
- **home-contractor-quote-decoder** — Decode home repair quotes, expose allowance and scope gaps, compare bids, and produce questions to resolve before signing.
- **html** — 专门设计、生成和修改可直接在浏览器中打开的 HTML 页面或已发布的 doubao-html 链接。交付物以独立 .html 文件为主，可包含内联或本地 CSS、JavaScript，支持页面布局、视觉样式、交互效果、响应式适配、组件设计和内容展示。适用于静态网页、单页展示、活动页、原型页、HTML 模板及页面片段。不处理前后端工程、应用框架、服务端接口、数据库、用户系统、构建部署或运营数据。
- **jhins-trip-planner** — Use when the user asks to plan a trip, organize travel notes into a guide, refactor an existing itinerary page, or get advice on destinations, transport, hotels, dining, budget, packing, safety, or local specialties —...
- **performance-review-development** — 基于目标、职责、周期内证据和双方陈述，完成绩效复盘、试用期校准、绩效申诉核查与改进计划。适用于单人绩效与发展问题；不自动定级、转正、调薪、调岗、淘汰或写回人事系统。
- **resume-career-development** — 基于真实经历优化简历并制定职业发展路径，在用户有简历与职业发展相关需求时启用。
- **spec-flow** — Spec-driven development workflow. Interactive phase-by-phase confirmation from proposal to implementation. Triggers include 'spec-flow', 'spec mode', 'need a plan', 'structured development', 'write a spec', 'feature s...
- **terrashark** — Prevent Terraform/OpenTofu hallucinations by diagnosing and fixing failure modes: identity churn, secret exposure, blast-radius mistakes, CI drift, and compliance gate gaps. Use when generating, reviewing, refactoring...
- **vibe-check** — Turn a beginner app idea into validation, MVP scope, user flows, and a buildable plan. Use when a non-coder wants to vibe code an app, reality-check an idea, plan a build, learn Git or deployment basics, or get a gent...
- **vibex** — Diagrams and checkable docs from a codebase. Draws ERDs, C4 context/container/component views, API endpoint catalogues, lifecycle/state machines, and service-to-service call maps as a validated JSON spec plus a standa...
- **welding-qualification** — Skill for welding procedure development and qualification per AWS and ASME codes

### 通用工具/平台
- **ai-agent-engineering** — 设计、实现和调试 AI Agent、工具编排与浏览器自动化；处理并行审批、断线恢复、失效引用、重复副作用、源码版本兼容及数据质检智能体，交付可运行代码和可复核测试。也用于 Agent 质量、安全、延迟与发布评审。纯文案改写、独立数据标注和与 Agent 无关的普通开发不在本技能范围。
- **architecture-designer** — Use when designing new high-level system architecture, reviewing existing designs, or making architectural decisions. Invoke to create architecture diagrams, write Architecture Decision Records (ADRs), evaluate techno...
- **automotive-syseng** — 当用户需要分析汽车需求、检查 INCOSE/EARS 合规性、审查 MISRA-C 代码、评估 ADAS 等级，或核验 ISO 26262、AUTOSAR、SOTIF 符合性时使用。用户提出检查需求、EARS 检查、INCOSE 分析、MISRA 检查、ASIL 评估、V 模型检查、需求拆解、ADAS 等级、AUTOSAR 审查、SOTIF 分析、功能安全或需求质量等请求时也应使用。通用代码审查请参见 review。
- **body-root-cause** — System-level decision support for generally healthy adults with everyday health concerns or supplement questions. Uses structured intake, qualitative Bayesian updating, and longitudinal health records to separate conf...
- **book-proposal** — 撰写面向出版代理人和编辑的非虚构图书提案，覆盖卖点钩子、作者平台、对标书目、营销计划与章节大纲。
- **browser-operator** — Read before built-in-browser discovery, tab selection, navigation, observation or interaction through omni_device_use. Desktop apps and existing local browser windows/profiles use computer-operator.
- **browser-record-replay** — Develop, record, debug, and deliver reusable browser RPA Skills with the browser built into Doubao. Use for same-computer Local Direct workflows only.
- **browser-task** — 浏览器自动化任务处理技能。仅在以下情况使用：1) 其他 skill/工具（搜索、API、数据接口等）都无法满足需求，需要通过真实浏览器 GUI 兜底执行；2) 任务必须在具体网站完成登录 / 授权 / 账号内动作（点赞 / 收藏 / 评论 / 发布 / 加购）；3) 命中白名单网站（淘宝/天猫、微博）的站内检索 / 互动 / 发布需求。当用户仅需要信息检索、文本生成、代码或数据处理时，不要使用本 skill。
- **byted-mediakit-audio** — 面向音频文件或视频中的音轨，提供人声片段起止时间定位、音频元信息查询、人声与背景声分离，以及音频转码和编码配置调整。根据用户要定位说话时间、分离音轨、查询媒资属性还是转换音频格式选择工具；语音转文字或字幕应路由到
- **byted-mediakit-image** — 面向现成图片的背景移除、质量优先瘦身、文字识别、画质评估、人脸打码和元信息查询。用户要保留主体并去掉背景、读取图片文字、检查画质、保护人脸隐私或尽量保持画质缩小体积时，按相应目标选择工具。只说“处理图片”或“压缩变小”且目标不清楚时先澄清。
- **byted-mediakit-video** — 面向音视频素材中的语音转字幕，以及视频画面文字识别、已有字幕精细擦除、内容理解、画质增强与检测、视频转码和极智超清转码、语义分段、人脸打码、人像或绿幕抠像、暗水印添加和提取、视频元信息查询。根据用户要识别、增强、检测、转换、分段还是移除背景等具体目标选择工具；为现成视频添加字幕应路由到
- **clarify-then-script** — 用于口播、短视频或投流脚本请求中受众、卖点、平台、时长、合规要求或参考素材缺失，无法可靠开写的场景。不用于账号运营策略、完整视频制作或信息已经充分的简单改写。
- **competitor-marketing-analysis** — 通过公开信息收集与分析，研究品牌、产品线、具体产品或平台账号的营销竞争差异。当用户需要营销竞品分析、品牌传播对标、账号内容打法比较、竞品营销拆解或标杆借鉴时使用；支持以营销对标为目的研究单个标杆，也支持用户未指定竞品时选择可比对象。不用于纯功能或技术对标、参数选购、投资研究、单纯热点盘点或舆情收集，以及仅需文案或物料创作、改写的任务。按需交付飞书或 HTML 报告。
- **content-repurposing** — 把视频、播客或长文拆解为多平台原生内容，按目标选材、重写与排期；也可只筛选高光或判断是否值得拆分。
- **creator-content-calendar** — 为个人创作者规划30天多平台内容日历，融入支柱主题、SEO、钩子、CTA与节奏建议，并说明每日内容目的。
- **cron-scheduling** — Prepare cron expressions, crontab entries and systemd timers, with timezone checks, overlap prevention and failure logging.
- **customer-360-report** — 根据客户名称汇总客户档案、跟进记录与计划、销售机会、合同与订单，生成一份自包含 HTML 客户 360 度全景状态报告，区分已确认事实、数据推断与待补充信息。当用户要求查看某客户整体情况、做客户画像/客户全景/客户状态报告、汇总客户跟进与商机合同订单时使用。仅适用于需要整合单个客户全貌的场景；单一指标查询、批量导出、数据统计和写回操作不触发本 Skill。本 Skill 流程严格只读，写回操作需用户确认后通过其他工具单独执行。
- **data-analysis-skill** — 面向实证社会科学的数据分析与可复现研究工作流，支持检查面板或截面数据、检索并核验可复现论文、映射分析步骤、生成 Python 与 Stata 分析代码以及整理回归表和学术图表。适用于用户明确要求基于自有数据匹配论文、复刻公开分析、设计固定效应、双重差分、工具变量或事件研究方案，或按期刊规范交付可审计分析产物的场景。
- **datapro-search** — Use when the user invokes $datapro-search, mentions DataPro Search, or asks for a focused search of academic literature, company registry records, company risk, securities and financial data, vehicle specifications, v...
- **doubao-academic-researcher** — 通用学术文献调研Skill，面向研究者、学生和论文写作者在未锁定具体论文题目前摸清某学术方向、概念、机制、热点前沿、学术史或选题依据。执行系统检索、引用真实性核验、证据分级、主题聚类、交叉综合、争议与空白识别，产出结论先行、引用可追溯的结构化调研结果。触发于用户要求调研某方向、梳理研究现状或related work、查看最新进展、梳理热点前沿或学术史、找文献支撑、做选题依据、解释某概念或机制。只做文献调研与证据支撑，不产出摘要引言...
- **doubao-copyright-compliance** — 开展互联网产品、内容、素材、二创、UGC 平台、AIGC、IP 联名、素材采购、商标、肖像、声音、技术措施和开源软件相关的版权及知识产权合规评估。适用于上线前审查、PRD 或业务方案评估、授权链核查、平台责任分析、投诉机制审查、风险分级、整改建议和正式评估报告；根据具体功能识别相关主体及其法律角色，检索并核验适用的基础法律法规，同时结合官方公开来源补充近期新规、部门规章、国家及行业标准、典型案例和行政处罚信息。
- **doubao-creative-video** — 当用户需要通用视频生成、视频创作、视频提示词规划或文生/图生视频时使用，包括创意视频、长视频规划、产品广告、商品广告、UGC 口播/带货/信息流视频、品牌 TVC、企业宣传片、商务视频、品牌形象片、产品功能介绍、知识讲解/科普/操作教程视频、门店服务/文旅推广视频、带旁白视频，以及带参考素材的视频生成。只有用户明确提出短剧、微电影、剧情短片、影视短片、动画短片、动态漫、分集剧情、长篇剧本或等价剧情影视制作场景时，才应调用 doub...
- **doubao-cron-scheduler** — 创建、查看、更新或删除定时任务，包括一次性提醒、周期任务、复杂日历规则、后台监控和多轮编辑。用于用户要求提醒、持续关注、按小时/日/周/月/年运行或管理已有任务。
- **doubao-dpa-drafter** — DPA数据处理协议专业起草；当用户需要起草数据处理协议、DPA协议、数据委托处理协议、数据共同处理协议或数据对外提供协议时使用。仅做数据合规类协议起草，通用商务合同或非数据类合同请改用对应 skill
- **doubao-ecommerce-proposal** — 面向电商商家、品牌和店铺运营团队的活动策划技能。用于生成、改写、优化完整电商活动策划方案，并默认交付一份已经本地落地、可用浏览器打开验证的 HTML 网页版方案。覆盖淘宝/天猫、抖音电商、京东、得物、拼多多、小红书、Amazon、TikTok Shop、Shopee、Lazada、eBay、Shopify/独立站等平台的节点大促、店铺活动、平台活动、直播间活动、品类活动、品牌日、上新、清仓、会员复购、内容种草到成交、站内外联动与跨...
- **doubao-headlines-calendar** — 跨平台内容生成、改写、评估和A/B测试标题，并结合账号定位、受众、产能和节点规划可执行的周度或月度内容选题日历。用于爆款标题、多平台标题适配、标题优化、标题拆解、A/B标题、周选题、月度排期、栏目规划、热点日历和新媒体内容策划；不用于直接写完整文章、小说、脚本、PPT或其他成品。能力范围外或多意图任务先说明边界并提供可转化、分模块交付方案。总标题数不超过30个。短任务直接对话输出即可，长日历或需要分享时才建飞书文档。
- **doubao-identity** — 当用户询问豆包工作、豆包专业版、豆包会员与付费服务（包含权益、充值、退款、发票、订阅、连续包月/包年比较、学生优惠、录音转写、创作额度等）、平台规则与隐私安全（使用条款、隐私政策、内容安全、客服投诉、聊天记录存储/删除/恢复、数据是否用于训练、个人数据、定位、IP）、记忆功能（用途、可记录内容、查询/删除/清空、开关及生效规则）或记忆认知（为什么记得、知道、忘记、记错个人信息）、产品功能问题（比如定时任务为什么不准时）时，必须先调...
- **doubao-interpretation** — AI 同传（同声传译）：用户要现在开同传，或要把现场、通话里正在说的话实时翻译时使用；问用法、翻译已有文字、录音转写或会议纪要、闲聊都不开启。也用于查看同传记录与纪要、处理结束与设置类问题。
- **doubao-medical-education-communication** — 医疗工作者撰写或审核医学科普文章、生成新媒体科普图文素材，辅助进行患者沟通和教育时使用。支持医学热点选题、各平台文案、海报、口播稿和宣讲PPT生成。需要具体病例诊疗决策时改用 doubao-clinical-decision-support；以文献调研为最终目的时改用 doubao-medical-literature-search。
- **doubao-multiplatform-rewrite** — 基于用户提供的已有素材（母稿、文章、新闻稿、活动稿、产品稿、报告摘要、访谈素材、口播稿、散乱素材等），改写成可发布的多平台分发版本，标准场景为≥2个平台，有素材的单平台改写也可支持，覆盖微信公众号、短视频脚本、微博等平台。当用户提到"一稿多发""多平台分发""内容矩阵""跨平台改写""同一内容发多个平台""分发执行包"，或提供母稿并说"适合不同平台""不同平台都能发""平台化处理""适合平台传播""改成某平台版"时触发。不适用场景...
- **doubao-pc-optimizer** — 用户需要清理磁盘垃圾、释放空间、处理电脑卡顿或开机慢、优化 Windows/macOS 性能、提升游戏帧率、生成安全清理脚本，或提到 C 盘满、磁盘空间不足、掉帧、运行慢时使用。
- **doubao-product-selection** — 面向电商商家、卖家和经营团队的选品与品类机会分析技能。根据商家的预算、目标平台、货源优势，按“市场需求×竞争度×利润空间×季节性×复购率”五维打分，输出3-5个候选品类及切入建议。适用于新手商家不知道卖什么、老商家想拓新品类、想判断某个品是否值得进货的场景。
- **doubao-record** — 「录音转写」技能：现场录制会议、课堂、通话、口述或外放声音，实时转文字并出纪要。未附音频文件或链接时直接开录；已附音频文件不走此技能。支持录音中查询；选中本技能无其他输入直接开录。
- **doubao-sentiment-tracker** — 当用户在网页端、电脑客户端或手机端需要进行舆情监控、调研、社交媒体反馈收集、用户评价、品牌声量追踪时使用。支持微博、知乎、即刻、脉脉、B站、抖音.等多平台的舆情搜索、内容筛选和原始帖子溯源。
- **doubao-shortvideo-writing** — 仅当用户明确需要3分钟以内的短视频分镜、拍摄脚本、逐镜头脚本、storyboard、镜头表、视频脚本表格，或需要把选题、口播稿、文案、产品信息、营销卖点、活动信息、已有脚本改成可拍摄的短视频分镜时使用。不要用于小红书图文笔记、公众号文章、论文/学术写作、翻译、润色、摘要、标题库、账号定位、直播话术、评论区话术、平台运营报告或无需镜头拆解的普通口播稿；即使用户说“使用这个 Skill/按这个 Skill 来”，也必须先判断是否需要可...
- **doubao-social-marketing-design** — 用于小红书、公众号、朋友圈、抖音等平台封面、营销配图、轮播套图与连续长图的创建和编辑。支持逐页规划、系列一致性、多平台适配及可编辑文字，包含澄清、素材管理、design-cli 与整套交付校验。
- **doubao-tiktok-ads-analyst** — 分析 TikTok Ads 投放数据，解读核心指标、趋势、漏斗、受众与视频素材，提供预算与优化建议。支持用户提供的离线数据或平台关联取数；单纯查询和实际广告配置变更由相邻能力处理。
- **doubao-tiktok-ads-expert** — 当用户需要在 TikTok Ads 平台搭建广告系列、广告组和广告创意，或进行批量状态、预算、出价及重命名调控时使用。基于平台已绑定的 TikTok Ads MCP 工具，支持 Campaign 到 Ad 的全链路搭建及批量运营操作，授权由平台统一管理。
- **doubao-video-extract** — 可提取、下载、解析、理解在线视频或本地视频文件。支持快手、B 站、AcFun、芒果 TV、梨视频、微博、X 平台、Facebook、Instagram、TikTok、Twitch、YouTube等视频平台、视频直链和本地视频。可提取内容包含视频的音频、字幕、逐字稿、文案、脚本、总结、时间轴。可理解的视频内容包含画面、人物、物体、动作、界面等视觉元素。
- **doubao-wechat-writing** — 生成、润色、改写、策划和评估非商业微信公众号文章，并在用户明确要求时上传至微信公众号、保存草稿、发送预览或发表。写公众号稿、标题、排版、配图、文章评估，或要求上传、预览、发布到微信公众平台时使用。正式成品先以飞书在线文档交付。
- **ecommerce-consumption-journal** — 为已支持的电商平台采集或导入用户授权的成功订单与真实商品图片，筛除私密内容，从购买变化回看人生阶段，生成带照片拼贴、阶段档案、订单日历及可编辑计划的离线手帐。用于购物记录回看、续采和网页改版；先识别平台，不支持的平台立即返回，不执行交易。
- **ecommerce-visual-copywriting** — 将商品资料、包装与资质、目标平台、目标人群和视觉参考转成可直接执行的电商视觉方案，包括转化策略、Campaign Style Lock、主图/详情页/Listing/A+ Storyboard、图内文案、设计说明、生图 Prompt、证据与合规审查。适用于淘宝、天猫、京东、拼多多、抖音小店，以及 Amazon、Shopify、TikTok Shop、Temu、Shopee、Lazada 等电商场景；当用户提到主图、详情页、List...
- **experiment-data-analysis** — 面向实验研究的定量数据分析工作流：先识别组间、基础被试内与标准混合设计，再完成变量映射、假设检查、操纵检验、方差分析、简单效应和中介结果报告；对嵌套、交叉随机效应及实验型潜变量模型仅提供方法选择与模板。适用于已有 CSV 或 SAV 数据且需要推断统计与可复核报告的实验分析，不用于纯问卷测量模型、通用结构方程模型、仅清洗或描述统计、质性研究、元分析或预测建模。
- **fitness-review-board** — Coach experienced adults in training, nutrition and sleep; preserve useful programs and a Training Record. Independently review new advice, with full review when risk requires it.
- **fixed-income-research** — 核算债券、回购、同业存单和现金管理的收益率与利差，核验可转债条款状态，或评估债券组合的久期、DV01、现金流和约束下的再平衡。适合个券估值与信用证据复核、城投区域与平台分析、固收组合风险研究；不用于基金产品比较、衍生品套保或具体持仓交易指令。
- **gc-still-image-motion-director** — 分析静态图像，为图生视频设计贴合原图、克制不夸张的专属动态。适用于用户提供图片、截图、海报、拼贴、插画、版式图形、图片文件夹，咨询画面运动逻辑、固定元素、是否开启动态，或是编写图生视频模型提示词。同时处理动画中防止文字、纸张、版式、边框、图形漂移错位的需求。不可用于普通出图、修图、成品视频解析，仅当用户要从成品视频提取静态图动态提示词时例外。
- **global-ad-creative-advisor** — 出海广告公开情报探查（广告主视角，基于公开信息查询）。当用户需要为出海 App、游戏、电商或工具产品围绕产品×地区做同类型产品数据扫描、官方广告透明库付费素材查询与搜索词采集、内容平台近 7 天原生热点探查，或对公开素材/热点做结构化拆解与模式分析时使用。覆盖海外买量同类型产品调研、广告透明库查询、跑量素材模式、搜索词包、地区原生热点；只查公开信息，不产出广告创意、分镜文案与成片。
- **healthcare-compliance-review** — 审核医药推广内容，按L1基础内容安全、L2医疗行业规范、L3企业规则及AE不良事件信号进行筛查，输出风险等级、依据、修改建议和完整改写稿，并区分通用推断与企业规则。
- **home-inspect** — 验房清单助手——给出收房自查清单（墙体/地面/门窗/水电/防水/管道/面积/证件），列常见问题（空鼓/裂缝/渗漏/电路）与简易工具（空鼓锤/相位仪），严重问题建议专业验房师。以验房标准与合同为准。
- **incident-runbook-templates** — Create structured incident response runbooks with step-by-step procedures, escalation paths, and recovery actions. Use this skill when building a service outage runbook for a payment processing system; creating databa...
- **jianying-create** — 用户说“使用剪映 MCP”或要列出、查找、打开剪映草稿时，先加载本技能。当前任务在云电脑时，直接请用户手动切换到「本地电脑」，暂停搜索和调用剪映工具，也不自行切换执行环境或尝试其他设备。用户提出“剪映”“剪辑”“剪视频”“制作视频”等明确创作或编辑需求，或询问剪映反馈入口时，也使用本技能。支持多轨道与画布创作、Seedance 素材生成、口播去水词、智能包装、解说制作、按稿粗剪、字幕修改、批量切片与多版本剪辑、项目检索、剧本与分镜...
- **lark-base** — 多维表格：可视化表格数据库与业务系统，可搭建台账/进度/项目/订单/客户/排班等业务场景，具备多表联动、多视图、表单问卷、仪表盘、自动化工作流、行列权限；遇到 /record/ 记录分享链接时使用
- **lark-meeting-realtime** — 基于会议或关联录音的实时发言、聊天和共享内容回答问题；查询进行中的飞书会议，邀请参会人，发送会中文本/表情，管理会议聊天、倒计时、文档共享、录制、本人麦克风、主持操作及个人笔记。
- **larkproject** — 飞书项目（Meego/Meegle）专用工具——仅用于飞书项目的工作项、需求、任务、缺陷、节点流转、 视图查询、排期统计、个人待办等研发项目管理操作。 Use ONLY for Lark Project (Meego/Meegle) work-item & project-management actions. 注意：这不是飞书套件工具，与 lark-cli / 飞书开放平台工具是两套、互不相同、不可混用； 涉及云文档/文档/表格...
- **live-clip-studio** — 电商直播录屏自动切片成标准化引流短视频。输入直播录屏素材（本地视频文件或目录），完成语音转写、信号层+关键词层+AI语义层三层高光识别（自动过滤中控旁白、只保留主播讲款），按"一个快闪子切片一个卖点"切割、0.2秒淡入转场拼接、1.2倍速（人声不变调、音画对齐）、底部居中主字幕与卖点关键词高亮，输出12秒以内"封面+价格钩子+讲款+封底"结构的竖屏成片，支持封面/封底/BGM/局部马赛克等可选项，规格按平台（抖音/视频号/小红书/...
- **local-life-service-aigc-video** — 抖音生活服务商家专用AIGC宣传视频生成技能。当已确认是抖音生活服务商家，且需要结合经营数据（团购、评价、门店信息）生成到店推广视频时使用。包括探店视频、种草视频、团购推广视频、门店引流视频。通用视频/企业宣传片/产品广告/UGC视频走 doubao-creative-video，本技能不处理非生活服务商家的通用视频需求。
- **local-life-service-business-report** — 抖音生活服务商家运营分析技能。根据商家抖音数据，生成报纸头版风格的HTML经营分析报告。触发场景：生成商家运营报告、商家经营体检、/local-life-service-business-report 等。不用于仅做商家对比（转 local-life-service-peer-comparison）或不以商家经营报告/自查页为目标的通用离线分析。
- **local-life-service-hot-find** — 抖音生活服务热点查找技能。为抖音生活服务商家生成一页 HTML 热点报告，直接推荐商家相关的热点选题、内容打法和可挂商品。触发场景：商家热点选题、同城热点推荐、内容机会选择、挂品建议。不用于宏观金融热点、社会热点追踪、品牌舆情监控（分别走通用热点/舆情类能力）。
- **logistics-workbook-analysis** — 分析物流与供应链表格、台账或已给出的业务数据，完成库存对账、运费复核、配送KPI、合同执行核算及相应业务说明。适用于物流数量简算和多表明细核对；不用于非物流通用表格分析或仅调整表格格式。
- **map-story-film** — 用地图叙事的 16:9 讲解短片（2–3 分钟，字幕配乐，无配音）：路线在地图上一段段画出来，地名、年份、史料引文跟着推进。适用于人物传记（玄奘、李白、诸葛亮的一生行迹）、历史叙述（孝文帝迁都洛阳、隋唐大运河）、战争纪实（官渡、赤壁、长征一段）、地理开拓记录（张骞出使西域、徐霞客游历）。查史料原文、批量查古地名坐标、准备地形和海岸线、质检出片都有现成工具。用户要做这类视频时用；提到地图、路线、行程、足迹、行军时尤其要用，没提地图、...
- **marketing-material-generator** — 基于飞书多维表格的电商营销素材自动化生成工具。当用户需要为商品生成全套营销素材、产品精修图、细节特写、详情页设计、场景图、动态视频，或提到"营销素材"、"商品图"、"精修"、"详情页"、"白底图"、"场景图"、"Cinemagraph"时使用。支持从飞书Base读取产品信息，自动完成5个环节的素材生成并回写到表格。
- **plugin-creator** — 当用户想创建或修改豆包插件、增加或调整插件功能、调试或提审插件时使用，例如“帮我做个插件”“给这个插件增加一个功能”。也用于分享或导出插件、接收插件分享链接、查询插件版本或审核状态。
- **prcss-product-design** — Kickstart and run a product design project using the PRCSS* framework — a 7-phase Double-Diamond-inspired workflow (Discover, Define, Ideate, Design, Test, Deliver, Measure) with a pre-built project template and a reu...
- **project-management-studio-operations** — 专注工作室日常效率、流程优化和资源协调的运营管理专家，让所有团队都有好用的工具和顺畅的流程，保证事情稳定推进。
- **record-operations-to-skill** — 当用户要求录制电脑操作演示并生成个人 Skill，录制后要求继续处理，回答生成前的澄清问题，或修改由该录制生成的 Skill 时使用；创建后清楚说明适用场景和调用方式。
- **reference-prompt-iteration** — 用于已有参考图或参考视频，并需要根据多轮反馈迭代图像或视频提示词、分镜和关键帧计划的场景。不用于无参考素材的通用创作、音频生成或直接制作成片。
- **sales-call-coaching** — 用于销售通话复盘、证据化评分、行为辅导、话术改写、角色练习和后续沟通计划。适用于销售代表自我复盘与经理辅导，可处理已获授权的通话转写、记录或摘要；缺材料时提供待填框架。不执行录音、CRM 写入或消息发送，不作客户心理诊断或成交保证。
- **sales-decision-analysis** — 用于已有销售数据或明确经营假设，需要核对销售口径、汇总复盘、目标拆解、达成率、渠道、客单价或销售投入产出的场景。纯表格操作、通用财务分析或无数据的组织决策不使用。
- **scale-maker** — 面向已有明确构念与研究场景的实证研究量表查找与测量设计技能，支持判断测量方式、生成双语检索策略、核验原始量表与中文版本、比较候选工具，并规划问卷整合和信效度检验。适用于查找量表、选择测量工具及为既定变量设计问卷；研究问题尚未明确、纯质性研究或仅分析现成数据时不使用。
- **security-threat-review** — 对需求文档、技术设计文档、架构方案进行安全威胁评审（STR），基于 STRIDE 方法论识别威胁、评估风险、检查合规并输出可执行的整改建议。当用户上传或提供设计/需求/架构文档并要求安全评审、威胁建模、风险分析、STR 分析、安全审查时使用。不适用于代码级漏洞扫描、渗透测试执行、告警研判或通用安全知识问答。
- **seed-audio** — 用自然语言描述生成目标音频。把一段场景描述（人声对话、环境声、音效、背景音乐等复合音频）一次性生成成音频。当用户描述一个声音场景、要求生成/合成/制作一段音频或声音、给出形如"角色：台词"的对话脚本要转成音频、或要按参考音频的音色说话时使用。支持两种模式：纯文本描述生成（T2A）和带参考音频生成（A2A，在描述中引用参考音频指定角色音色）。如果用户的主要意图或目标产物是生成或编辑视频，应使用视频生成或编辑 skill，不得加载或使...
- **seed-music-doubao** — 用户要写一首歌或纯音乐、改编一首已有歌曲、或用某个演唱声音来唱时使用：先读完本 skill，再按 text_to_music / audio_to_music / voice_clone 的路由调用。指向具体原曲或给了参考音频→audio_to_music，缺音频先索要，不改走文生；只要新歌、纯音乐或只描述演唱声音→text_to_music；用户要选声、换声、克隆或用他的声音→voice_clone。不处理播放或搜索已有歌曲、跟...
- **seedream-50** — 当用户明确要求使用“5.0”“5.0_flash”“5.0_flash”“Seedream 5.0_flash”生成、编辑、重绘或延展图片时，必须调用此 Skill；负责按照 5.0_flash 规则组装 Prompt，并将任务交接给 doubao-creative-design Skill，由其以 modelversion="seedream_5.0_flash" 调用实际图片工具。
- **shopaholic** — 专为希望借助 AI 在中国大陆主流电商平台（淘宝、天猫、京东、拼多多、抖音电商等）进行理性消费的用户打造的循证购物决策顾问。遵循“先证据后观点、先澄清后推荐、先排除后排序”原则，支持两阶段画像萃取与交付视角自适应、防御性全谱系扫描、双轨证据分档与四维代价守恒闭环。
- **skill-creator-for-work** — 创建有效 Skill 的指南。当用户想要创建新的 Skill，或更新现有 Skill，以便通过专门知识、工作流程或工具集成来扩展 AI Agent 能力时，应使用此 Skill。
- **small-business-coach** — 小生意教练：通过逐环节提问帮用户挖掘副业方向与小生意可行性，覆盖时间盘点（时间与底线）、技能挖掘（老师傅/老玩家/热心人/新学徒四格）、获客（人群/平台/内容/一周计划）、定价（替代方案对比）、交付复盘（转化率与提效分工）。当用户说"我想做副业""帮我看看这个小生意能不能做""我适合做什么""怎么定价""怎么获客""帮我复盘这周的数据""小生意教练""帮我想想能做什么副业"时使用。默认以对话方式逐个提问挖掘，也可交付内置《小生意教...
- **social-content** — 根据品牌调性与用户指定平台，创作社交帖子、跨平台改写、完整线程和内容日历，按需提供标题、标签与互动引导。
- **social-cover-layout** — 把完成的内容 brief 变成适配小红书、X/Twitter、YouTube、微信及其他媒体表面的原创社交封面方案或生成封面。根据内容目的、平台比例、视觉主体和素材授权选择可质检的排版、配色和层叠路线。
- **strategy-maker** — 企业战略制定工具（Corporate Strategy Maker）。当CEO或高管提出以下需求时触发： 制定战略、战略规划、战略诊断、战略审视、年度战略、三年规划、竞争策略、增长路径、 商业模式设计、战略迭代、战略执行方案、OKR制定、战略重点、业务方向选择。 适用场景：新公司战略制定、现有战略审视与迭代、特定战略议题深度分析、 年度战略复盘与更新、竞争应对策略、转型路径设计。 不适用：日常运营决策、单一产品功能需求、HR/财务...
- **student-organize-lecture-notes** — 把课堂录音或转写、课件/PDF、图片、扫描件、板书、手写笔记和零散文本整理为可追溯的结构化学习笔记，并生成课前预习卡、复习清单和主动回忆题。用于图片 OCR、手写识别、多源课堂资料合并和嘈杂转写修复；不用于会议纪要、仅转写音频、论文写作或代做作业。
- **style-alchemy** — 文章风格深度分析（通用版，不限平台）。当用户想研究某个作者/账号/媒体的写作风格、拆解爆款套路、对比不同账号风格差异、或想"一键生成模仿某风格的写作 skill"时使用。触发场景包括："帮我分析这个公众号的风格"、"研究下这些文章的写法"、"拆解这个大V的套路"、"对比这两个号"、"我想学习XX的写作风格"、"基于这些样本做个仿写技能"。即使用户只是说"帮我看看这些文章"或"研究下这个号"，如果提供了多篇文章样本，也应触发。适用于...
- **table-record-matching** — Use when the user needs Excel数据匹配、批量名称映射、主键回填、多字段联合匹配、去重核对、覆盖率统计、未匹配清单或规则迭代修正 across Excel, CSV, or dataframes by names, codes, departments, product specs, or rule tables.
- **terrashark** — Prevent Terraform/OpenTofu hallucinations by diagnosing and fixing failure modes: identity churn, secret exposure, blast-radius mistakes, CI drift, and compliance gate gaps. Use when generating, reviewing, refactoring...
- **tool-die-maker** — 以工具与模具制造专业视角支持工艺评审、加工方案、尺寸公差、试模验收和制造问题诊断。
- **video-generation-qa-flow** — 用于 doubao-creative-video、doubao-creative-drama 或 seedance-25 已确定视频生成方案后，需要做生成前素材/参数/安全检查、失败分流和生成后验片的场景。不作为视频创作或工具调用的独立入口。
- **vox-science-video** — 当用户明确要求复古纸艺拼贴风或 Vox 风格的科普分镜、图像与视频提示词、知识讲解成片，或点名本技能时使用。支持仅分镜和成片两种交付；未指定该风格的通用科普视频、代码动画、普通视频剪辑不使用。
- **word-document-processing** — 用于本地 Word DOC、DOCX 或 WPS 文件需要读取、转换、OCR、版式敏感编辑或交付前结构复核，且通用 lark-doc 流程需要 Office Word 专项规则的场景。在线文档、纯内容写作或简单摘要不使用。
- **workflow-automation** — Workflow creation, execution, and template management with agent coordination. Use when automating processes or orchestrating reusable multi-step tasks. Skip simple single-step tasks.

### 其他
- **ab-test-setup** — When the user wants to plan, design, or implement an A/B test or experiment. Also use when the user mentions "A/B test," "split test," "experiment," "test this change," "variant copy," "multivariate test," or "hypothe...
- **additive-manufacturing** — Skill for additive manufacturing process selection, design optimization, and build preparation
- **ai-news-collector** — 收集、核验并聚合 AI 领域近期新闻、热门产品与社区项目，输出中文摘要及原文链接。适用于今日简报、周报、热门 AI 产品或国内外社区动态；按用户关注范围和阅读时长组织内容。纯概念解释和无关任务不进入新闻流程。
- **apple-keynote-product-video** — Generate, adapt, or improve premium product-commercial video prompts with modern minimalist keynote aesthetics, product strategy, timed shot design, camera movement, material choreography, typography, lighting, sound...
- **application-requirement-alignment** — Use when a user needs to prepare, rewrite, compress, verify, map, or judge eligibility for 申请书、申报材料、伦理申请、基金申请、资格条件、官方文件解读、栏目改写、名称合并, especially when source materials, official rules, form columns, applicant conditions...
- **architectural-specification** — 当需要编制建筑技术规格时，起草包含工作范围、接口、可衡量性能、产品、施工偏差限值、报审资料和测试要求的技术规格章节。
- **attribution-analysis** — 归因/根因分析技能，把指标的期间变化拆解到候选维度，定位驱动因子并给出置信与下钻建议；用户追问指标为什么变化或各维度贡献时使用。
- **avoid-ai-writing** — Audit AI-writing patterns, rewrite text while preserving voice and facts, edit files carefully, and verify that protected content survives the rewrite.
- **baidu-netdisk** — Use when the user invokes $baidu-netdisk, mentions Baidu Netdisk or the Baidu Netdisk MCP, or asks to browse, search, inspect, organize, upload, copy, move, rename, share, or check storage information for files in the...
- **batch-convert** — Batch convert documents between multiple formats using a unified pipeline
- **blueprint** — Create a construction plan for a multi-step engineering task that requires multiple PRs or a phased approach. Produces a self-contained plan file with dependency graph, review gates, and step-by-step execution instruc...
- **bom** — BOM (Bill of Materials) management for electronics projects — the workflow skill that coordinates DigiKey, Mouser, LCSC, element14, JLCPCB, PCBWay, and KiCad skills around a unified BOM lifecycle. Create, update, and...
- **bom-cost-review** — 当需要审核硬件 BOM 时，检查成本及其驱动因素、采购和生命周期风险、最小起订量带来的风险、降本选项，以及用户提供的关税或物流情景。
- **business-model** — Builds a nine-block Business Model Canvas covering value, operations, costs, and revenue. Use when designing or evaluating how a product creates and captures value.
- **byted-mediakit-editing** — 面向现成视频的字幕添加，将已有字幕文件或带时间信息的字幕文本压制到视频画面中，生成带内嵌字幕的视频。语音转字幕、读取画面字幕或去除已有字幕应路由到
- **byted-mediakit-motion-graphics** — 为已有视频添加与内容和风格匹配的动效，包括花字、人物条、章节标题、背景介绍、产品标注和动态图解。适用于访谈、综艺、种草、产品展示和知识讲解等视频的重点强化与信息补充，自动选择出现时机和位置，合成完整视频。
- **byted-mediakit-shared** — MediaKit 提供现成素材的字幕识别、擦除与压制，视频理解、画质增强与检测、转码、语义分段、人脸打码、抠像及暗水印添加和提取，图片背景移除、瘦身、文字识别、画质评估与人脸打码，音频转码、人声分离和人声片段定位，以及音视频和图片元信息查询。用户明确提出这些处理目标时，先加载本
- **campus-service-navigator** — 当用户请求校园办事指南或校园流程指导时，使用本技能；包括流程清单、所需材料、办事部门联系方式、时间提醒或咨询话术。
- **caregiver-coordination** — Coordinate family caregiving with a visible care map, fair rotation, backups, escalation rules, binder, and review meetings.
- **case-study-builder** — 基于客户访谈把成功合作转化为案例研究，按挑战-方案-成果结构组织叙事，用量化数据与客户引语增强可信度。
- **causal-identification** — Select and stress-test causal designs using modern DiD, IV, RDD, synthetic control, shift-share, or randomized-experiment diagnostics.
- **check-hiking-gear** — 当需要检查徒步装备时，根据用户提供的条件审核装备清单，输出带重量信息的检查表、共用物品分工、缺失的必需装备，以及出发前检查事项，确保不降低安全要求。
- **chenlin-interpersonal-wisdom** — 人际关系智慧框架——用阿德勒心理学平衡「合作」与「防范」。覆盖陌生人（展现实力+表达善意+渐进信任）和熟人（看见长处+课题分离+共同体感觉）两大场景。触发词包括自然语言描述（如"我和别人吵架了"、"看到分数比我高我不高兴"）。
- **clarify-map-then-analyze** — Use when 用户提出工业数据抽取、差异比对、重算排序、参数核验或技术文档结构化任务，且需要先澄清目标、做字段映射与数据源定位、完成口径确认，再重新计算排序、差异比对核验、批量抽取结构化并标注待确认参数。
- **cn-sop-writer** — 编写中文生产线标准作业指导书，明确工序步骤、工装物料、质量标准、安全要求和异常处理。
- **cogs-tracking-allocation-reviewed** — 跟踪存货与销货成本，分摊采购、运输和落地成本，计算订单或产品层面的真实毛利。
- **cohort-analysis** — 对用户参与数据做队列分析，产出留存曲线、功能采纳趋势、分群洞察。
- **comfyui-workflow-validation** — Use when the user asks for ComfyUI workflow JSON generation/import, ComfyUI报错, 节点找不到, 模型不匹配, 导入失败, CLIP/Flux/MiniMax H3/海螺H3/GGUF model-node adaptation, 本地模型清单, 官方模板复用, dependency installation, or download-link valida...
- **competition-scholarship-application** — 当用户请求竞赛、奖学金、科研、大创或项目申报帮助时，使用本技能；包括时间线、证据矩阵、材料草稿、答辩稿或缺口清单。
- **computer-operator** — Read before desktop-app discovery, selection, observation or interaction through omni_device_use on Windows or macOS—including checking whether a specified app is available, creating media/documents in a user-chosen a...
- **context-graph-compressor** — Compress any conversation into a portable JSON context graph for handoff to a new chat or LLM. Trigger on: "compress this chat", "save context", "new chat", "hand off", "transfer context", "too many tokens", "start fr...
- **cost-accounting** — Establishes what something actually costs — fixed, variable and mixed cost behavior, absorption versus variable costing, job-order, process and activity-based methods, breakeven and operating leverage, and price/volum...
- **cover-letter-writer** — 根据简历与职位描述定制求职信，以简历证据匹配岗位核心要求。
- **customer-previsit-briefing** — 根据客户名称整理客户基本信息与历史跟进记录，生成氚云客户拜访战前简报、下一步跟进建议和跟进切入话术，并输出自包含 HTML 简报；经用户确认后可将跟进计划和战前简报写回氚云。当用户要求查拜访前客户资料、做拜访前简报/跟进建议/切入话术、或将简报写回氚云时使用。
- **cvp-breakeven** — When the user wants cost-volume-profit analysis, breakeven points, or operating leverage assessment. Also use when the user mentions "breakeven," "contribution margin," "margin of safety," "operating leverage," "how m...
- **cx-cost-of-poor-quality** — 识别并量化返工、报废、退货、质保和客户流失等劣质成本，定位主要损失来源并制定质量改进优先级。
- **data-quality-auditor** — 审核数据集的完整性、一致性、准确性和有效性。分析数据分布特征，识别异常与离群值，揭示结构性问题，并生成可落地的整改方案。适用于用户要求检查数据质量、做数据集概览、排查离群值或缺失值，或是在数据分析、模型训练前校验数据的场景。
- **deal-win-and-commercial-narrative** — 为已锚定的单一B2B商机制定交易策略、购买委员会与采购风险分析、竞争定位、客户商业案例/ROI、提案或POC，并按需生成会前应对、续约便笺和跟进草稿。一般会议及销售人员长期通话辅导不属于本Skill。
- **declutter-by-room** — Build a finishable room-by-room decluttering plan with decision rules, timed sessions, outflow routing, and maintenance habits.
- **design-acoustic-levitation** — Design an acoustic levitation system that uses standing waves to trap and suspend small objects at pressure nodes. Covers ultrasonic transducer selection, standing wave formation between a transducer and reflector, no...
- **dfm** — Design-for-manufacturing review of a part for sheet metal, CNC machining, or injection molding - bends, reliefs and flat patterns; machining access, internal corners, deep features and setups; draft, undercuts and pro...
- **docker-env-troubleshooting** — 用于 Docker Desktop、dockerd、镜像、容器、端口、挂载或配置加载出现明确报错或异常，且用户能提供日志、截图或命令输出的场景。不用于 Kubernetes 集群治理或无 Docker 证据的一般网络故障。
- **domain-consistent-translation** — Use when the user requests professional translation, bidirectional translation, business communication translation, technical document/manual translation, attachment or image translation, terminology unification, styl...
- **doubao-announcement-analysis** — 解读上市公司公告，说明披露事项有何变化、如何影响公司。适用于公告快评、方案比较、进展梳理和一段时间内的公告监控摘要；不用于交易执行、纯行情查询或文件格式转换。
- **doubao-book-writer** — 豆包办公里的非虚构长文档工作台。用于手册、白皮书、报告、培训材料、人物口述、家谱、资料型书稿等长文档的新建、续写、组装、改写、扩写、精修、去AI味、质检和交付。不用于小说、网文、剧本、诗歌、世界观设定、角色剧情创作、短问答、翻译或代码任务。
- **doubao-critical-reading-companion** — 深度解读文章，把新闻、长评或宣传文案等非学术公共文本转成便于理解、可追溯的阅读地图；用于重建论证链、评价证据与推理、识别隐藏前提、补充替代解释、核查关键事实，并输出可追溯的阅读地图。适用于可信度判断、论证拆解、宣传分析、作者自检和行动决策。
- **doubao-desktop-pet-builder** — 创建、生成、修复桌面宠物。适用于“把一张图片/照片/角色图变成桌面宠物”“基于文字描述生成桌宠”“修复已有桌宠”等请求；支持单图、完整动作素材、文字描述和已有宠物工程。普通网页/H5、小程序、仅做 IP/吉祥物/头像/动作图集且不需要桌面应用时不要触发。
- **doubao-explainer-video** — 用代码制作讲解、产品、角色或风格化动画视频，按视觉任务选择六条渲染路线；内含可复用流场、水墨、对象行为及三维场景/运镜效果。讲解固定豆包音色并默认同步字幕，展示默认配乐。交付视频或可编辑视频工程，不用于交互网页、一般网站、仅文案、静态图文、普通剪辑或指定生成式视频模型。
- **doubao-healthcare-verification** — 提供豆包医护专项计划的认证入口。用于用户说“我要参加医护认证”，询问如何完成豆包医护身份认证、从哪里参与，或如何通过认证领取医疗体验会员时使用。
- **doubao-human-signal** — 去除或避免文本中的 AI 味。用于用户强制调用本 Skill，或写作/改写时提到“不要有 AI 味”“不要太假”“真情实感”“有人感”，或对已有文本/上一轮输出反馈“太像 AI”“太空泛”“太模板”“太官方”“不像我说的”等场景。
- **doubao-image-remake** — 用户明确要求“做同款、复刻这张、照着做、仿这个、按这张的风格/版式/构图生成、换成我的产品/人物/文案、照这个妆容/发型/造型给我做（仿妆）”时使用。以静态参考图为目标效果，迁移其构图、版式、配色机制、字体层级、图文关系或美术手法，重建为新主体、新文案、新配色或新主题图片。只把图当身份/产品素材、普通修图、自由生成或图片分析时不使用。
- **doubao-map-create** — 生成交互地图；用户提出类似“绘制××”“展示××”“××地图”的地理需求时调用，支持地点、旅游、交通、热力图、人物/历史行程轨迹、区域图、复杂路线等场景；其他复杂且用地图展示更有益的地理需求也可调用。
- **doubao-map-moa** — 仅在用户要查位置、地点地址、路线、距离、耗时、过路费、交通方式比较、公交地铁换乘、导航或地图时读取；天气、空气质量、消费推荐、目的地推荐、旅游规划和打车不读。
- **douyin-content-analysis** — 按用户的问题查看抖音视频、评论、话题或热榜，分析内容和传播，按需承接热点判断、脚本创作或传播复盘。适用于视频链接、分享文案、话题词和登录后继续原任务。
- **draft-policy-from-rules** — Use when the user needs 制度修订、条款起草、规则整理成制度、上位依据对照、章节归类重组、制度优化建议、合并拆分边界判断或变化点汇总 from scattered rules, superior requirements, current制度文本, business plans,口头规则 or整改要求.
- **drama-script-markdown** — 当用户要求把短剧视频还原为分场剧本时使用，不适用仅提取字幕或剪辑高光。支持单集、多集按原顺序还原，也可整理已有剧本还原结果，默认交付中文 Markdown 分场剧本。
- **dreamina-canvas-cli** — 通过即梦（dreamina-canvas）完成图片、视频、音频与 3D 模型创作及即梦画布管理，涵盖授权、生成、编辑与结果交付，支持文生图、图生图、文生视频、多模态参考视频、首尾帧视频、智能配音、音乐生成、文生 3D 与图生 3D。用户提出图片、视频、音频、3D 模型、影视或短剧等创作需求，或明确提到即梦、Dreamina、上传参考素材或查看生成进度时，先阅读此 Skill。
- **dvp-test-plan** — Design Verification Plan and Report (DVP&R) — build or review a test plan that links each DFMEA failure mode to a specific test, pass/fail criterion, sample size, and timing. Use when creating a DVP for a new design,...
- **editorial-magazine** — 用 HTML/CSS 制作抖音等自媒体的杂志图文，支持新闻资讯、人物生平、穿搭解析、旅行攻略、时序故事、观点解读与概念科普。按场景模板生成可编辑 HTML 与 PNG；穿搭优先使用用户照片，制作统一中性背景的多套组合与单套拆解组图。
- **electrical-estimating-review** — 审核电气图纸与项目范围，检查设备材料、人工工时、价格、加成和估算完整性，识别漏项与风险。
- **employee-onboarding-integration** — 当用户围绕已接受 Offer 的员工，要求制定入职准备、首日接入、分阶段融入计划、依赖台账或相关沟通草稿时使用；聚焦入职融入管理，不替代绩效或劳动关系决策。
- **eng-lessons-learned** — 通过结构化复盘沉淀工程项目经验教训，记录事件、根因、影响、建议、责任人和后续行动。
- **evidence-gap-mapping** — 用于将多份材料与明确清单、表单、JD、政策标准或事实主张逐项比对，输出已齐、缺失、存疑和补正动作。没有明确比较标准或只需一般摘要时不使用。
- **executive-summary** — 从长报告或会议记录中提炼关键结论、数据、行动项与决策建议，生成一页式执行摘要。
- **experiment-stimulus-designer** — 为社会科学研究生成和审查实验刺激材料，按最小差异原则构建文字情境、视觉方案与回忆任务，并配套条件对照表、操纵检验和预测试建议。适用于研究者编写或核查被试将接触的实验材料；不用于量表开发、实验编程、数据收集或统计分析。
- **extract-version** — Extracts, validates, normalizes, and compares Semantic Versioning 2.0.0 strings with explicit ambiguity and error handling.
- **factory-acceptance-test** — 制定并执行工厂验收试验方案，核对设备功能、性能、安全、文件和缺陷关闭情况。
- **fatigue-analysis** — Specialized skill for fatigue life assessment and durability prediction under cyclic loading conditions
- **field-quality** — Analyzes warranty, RMA, and installed-base evidence to find failure clusters, exposure-adjusted trends, cost impact, and verifiable corrective actions.
- **fitness-diet-planner** — Generate personalized weekly training plans and daily meal plans from body data, fitness goals, diet preferences, and available equipment, with automatic calorie/macro calculation and progress-based adjustments. Also...
- **fluidsim** — Plan, validate, run, and assess bounded FluidSim CFD studies with numerical-convergence, provenance, and HPC safety controls.
- **format-todo-list** — Generate properly formatted TodoWrite lists for orchestrator progress tracking. Use when creating phase checklists, updating task status, or ensuring consistent todo formatting.
- **formatted-report-writer** — 撰写和整理商业报告、决策报告及简短业务留档，按受众和任务选择结构，核对数据与证据边界，支持Markdown交付。
- **foundry-mold-coremaker** — 核算缩尺、冒口模数与合格铸件收得率。
- **game-design** — Use when designing or repairing what makes a game fun — verbs and mechanics, moment-to-moment/session/meta loops, progression, economy faucets and sinks, difficulty curves, dominant strategies, juice, prototyping and...
- **game-design-document-creator** — Create or improve game design documents (GDD) through interactive Chinese Q&A. Use when the user asks to design a game, generate a game planning document, create a GDD, optimize an existing game plan, or design by ref...
- **gc-minimal-zine-poster-v0-1** — Generate Minimal Zine Poster v0.1 poetic paper-poster prompts and the matching generated image. Use when the user gives a theme, sentence, object, mood, article idea, photo, or content brief and wants a quiet Japanese...
- **gdt-drawing** — Specialized skill for geometric dimensioning and tolerancing specification per ASME Y14.5 and ISO 1101
- **gift-card-redemption** — 查询豆包订阅礼品卡的可兑换状态和套餐，并在确认后完成兑换。适用于查询或兑换豆包订阅礼品卡，支持文本兑换码和上传的二维码图片。不处理购买、退款、订单、优惠券或非豆包礼品卡。
- **glumoo-pet-health** — 猫狗健康与营养的分诊式问答：先判断是否急症（呼吸困难、尿闭、误食毒物、中暑、抽搐、大量出血、生产并发症等），是就先给行动指令再解释；非急症再补齐物种、年龄与生命阶段、体重与体况、绝育状态、当前主食与零食、用药与基础病、症状时间线、所在地区，然后分到营养喂养、补充剂、食品标签、幼宠与老年照护等通道，用当前兽医来源回答，并把品牌信息与中立建议分开。附答案自检脚本，把确诊式表述、个体化剂量、毒物剂量计算、催吐建议等列为阻断项。用于「猫吐...
- **go-bag-builder** — Build a household-specific emergency go-bag with a two-minute core, hazard additions, vulnerable-person needs, and rotation dates.
- **grammar-check** — Review supplied prose for grammar, reasoning and flow; return localized evidence and prioritized fixes while preserving the author's voice.
- **grant-loi-writer** — 为非营利组织撰写资助意向书（LOI），对齐资助方优先级，清晰陈述问题、方案、影响与预算概览。
- **help-documentation** — 撰写产品帮助文档，包含快速上手、功能说明、常见问题与故障排除，面向终端用户。
- **household-constitution** — Facilitate a household charter with shared drafting, explicit rules, proportionate consequences, amendments, and scheduled reviews.
- **hr-material-analysis-writing** — Use when the user asks to process HR-related materials by drafting, rewriting, fact-checking, summarizing constraints, counting lists, comparing payroll/attendance data, generating formal documents, or iterating offic...
- **i-have-adhd** — Shape output for a reader with ADHD: lead with the next action, number multi-step work, restate state across turns, suppress tangents, give specific time estimates, make wins visible. Invoke with /i-have-adhd; stays o...
- **impact-report-builder** — 为非营利组织生成年度影响力报告，包含成果数据、受益人群、故事案例、财务概览与未来展望。
- **inspect-excel-before-work** — Use when 用户要求基于新版Excel或附件做分析、计算、填报、汇总、抽取、回填或导出，并出现“先看表头”“确认字段口径”“核对sheet结构”“样本抽查”“跨文件校验”“模板识别”“发现异常先确认”等信号，尤其适用于多sheet、多版本、多附件或模板变更。
- **internship-recruiting-tracker** — 当用户请求实习或校园招聘跟踪、职位描述匹配、截止日期提醒、申请计划、简历差距审查、跟进消息或实习校招提醒时，使用本技能。
- **interview-me** — 引导需求访谈，澄清真实目标、使用场景、成功标准与范围；用户要求初稿或先试做时，用明确假设支持本轮交付。
- **jlcpcb** — JLCPCB PCB fabrication and assembly — BOM/CPL generation, basic vs extended parts, assembly constraints, design rules, ordering workflow. Use with KiCad for JLCPCB manufacturing. Use this skill when the user mentions...
- **kyc-anti-fraud-review** — 当用户需要企业或个人KYC、受益所有人核验、开户授信尽调、接案前反欺诈初筛、可疑交易初评或相关法律备忘录时使用。基于证据形成风险与补件处置建议；不代办拒绝、冻结或上报，不处理未授权查询、纯翻译或无客户审查背景的独立法律检索。
- **lean-six-sigma-dmaic** — 按定义、测量、分析、改进、控制五阶段推进制造改善项目，设置阶段检查点并维护项目记录。
- **liuzi-skill** — Evidence-gated U.S. life decisions for Chinese international students
- **local-life-service-merchant-onboarding** — 当商家需要在抖音生活服务认领已有门店并完成入驻时使用。支持单店、连锁门店和美食城三种经营类型的入驻引导，包括登录接管、门店认领、资质上传引导和审核提交确认。不适用于新建门店、账号注册或非入驻类商家操作。
- **localization-writer** — 将现有内容改写为目标语言与文化语境下的本地化版本，保留核心信息，适配当地用户阅读习惯。
- **material-testing** — Skill for planning and specifying mechanical material tests per ASTM standards
- **md2html** — Convert long-form Markdown (plan, spec, system design, RFC, runbook, postmortem, brainstorm, notes) into a single self-contained HTML page with Mermaid diagrams, step timelines, callouts, sidebar TOC. Claude-orange li...
- **mechatronics-engineer** — Review supplied mechatronic requirements and evidence, trace cross-domain errors, and produce an integration risk and verification matrix.
- **meeting-followup-h3yun-sync** — 从钉钉 AI 听记或其他已确认会议来源获取转写原文，分析为结构化客户跟进记录，评估跟进效果与沟通质量，给出可执行的沟通改进建议，并在氚云中创建跟进记录。写回前需对话内确认目标客户。适用于转写转跟进、销售沟通复盘、跟进评分等场景。
- **merchant-media-library-guide** — 用于品牌商家建立和整理图片、视频素材库。当用户要求为品牌素材打标、归档，或将视频切片后入库时使用；仅识别单张图片、仅剪辑视频且不涉及素材库管理时不使用。
- **mindmap-markmap-viewer** — Turn Markdown outlines, notes, docs, or plans into an interactive mind map — a single self-contained HTML file that opens offline anywhere (markmap.js, white-on-dark, zoom/expand/export toolbar, search that keeps matc...
- **month-end-close-delivery** — 规划、执行支持和审查月末结账交付。
- **moving-house-checklist** — Turn a move date into a timed checklist for utilities, address changes, packing, deposit evidence, and first-night essentials.
- **organization-workforce-planning** — 基于业务目标、能力地图、当前组织、工作量、技能供需、HC 与人力成本构建组织与人力情景及迁移路线。用于组织单元、能力组合、岗位序列和规划周期决策；不自动裁员、调整汇报线、批准预算或套用固定管理跨度阈值。
- **parent-connection-jxncchenlin** — 帮助成年子女梳理与父母之间的边界、观念冲突和经济或情感依赖，先确认具体场景，再提供可复制的话术、预期反应和分阶段行动。支持记录反馈并调整建议，适用于反复争吵、过度干涉和希望改善联系的情境。不替用户决定断联或搬家等重大事项，也不承担家庭治疗；严重创伤、虐待或危机需专业支持。
- **parenting-expert** — 为家长提供 0-18 岁儿童养育、健康、发育、行为情绪、学习及亲子关系的循证支持。用户咨询孩子、宝宝或家长养育困境时调用；危机与医疗问题优先提供安全指引。
- **peer-benchmarking** — 选择可比企业并对关键财务指标进行同业基准比较，解释差异、异常和业务含义。
- **performance-review-builder** — 把散落的周报、项目文档与数据记录，整理成结构清晰、数字可溯源的述职报告与绩效汇报材料。当用户提到述职、述职报告、半年总结、年终总结、绩效汇报、H1/H2 汇报、晋升答辩、转正述职、季度复盘，或要求把工作记录整理成汇报材料时使用。不适用于文档翻译、与个人工作成果无关的写作、替他人代写述职。
- **photo-abstract-editorial** — Create a clean, vertical editorial artwork that preserves an uploaded photograph as the original image and pairs it with a restrained, photo-derived abstract memory panel and poetic English title. Use when asked to tr...
- **photonics-engineer** — Review supplied Gaussian-beam and fiber-link data, calculate optical margins, and produce a traceable design memo without invoking external tools.
- **plating-machine-operator** — 按阴极效率核算镀时，检查凹部镀层。
- **pm-scope-check** — 检查工程报价的工作范围、数量、人工、材料、假设、排除项和风险，识别漏项与边界冲突。
- **pricing-model-review-skill** — 评审现有定价模型与客户行为、竞争环境和业务目标的匹配度，识别结构性问题并提出优化方案。
- **product-analyst** — VC-style product and business opportunity analysis. Use when users want to evaluate a product idea, startup concept, app viability, or business partnership.
- **product-idea-excavator** — Use this Skill whenever the user wants to explore, sharpen, validate, or turn a product idea, startup idea, AI tool, SaaS, app, platform, internal tool, or feature concept into a high-quality PRD. 必须用于用户想挖掘产品想法、定义 MVP...
- **product-proposal** — 当需要撰写产品立项提案时使用。产品立项提案自动生成，整合所有前序分析结果，生成结构化的产品立项文档。关键词：产品立项、产品提案、立项文档、商业计划书、产品规划文档、立项申请、项目提案。
- **prompt-free** — 老年人护理（免费）。居家照护方案：适用于照顾家中老人的家庭，解决「老人居家照护不知从何入手、跌倒/喂药/护理有风险、照护者身心俱疲」的问题。用户只需提供相关信息，AI 即按内置提示词模板输出完整结果。
- **punch-list-builder** — 当需要整理施工巡检记录时，将现场巡检笔记转成按位置组织的竣工缺陷清单，每项明确一个缺陷、责任工种、严重程度、验收标准及关闭事项所需的证据。
- **quantitative-audit-recalculation** — 用于已有明确数据、公式或业务恒等式，需要重算合计、占比、排序、统计指标或边界条件并输出差异证据的场景。预测建模、领域判断或无公式依据的估算不使用。
- **quiz-generator** — 根据学习主题生成不同难度的测验题目，包括选择题、判断题与简答题，附带答案与解析。
- **relationship-signal-clarity** — 关系信号澄清与沟通演练：区分聊天记录里的证据与推测，判断吸引力与投入是否对等，给出追求、暂停或退出的决策路径，以及邀约、表白、拒绝、分手、冲突修复与边界设定的话术；目标与行为冲突时温和指出。星座、八字、MBTI 与古典诗文只作参考视角，不作决策依据。用于「他这句话什么意思」「要不要追」「怎么拒绝不伤人」。聊天记录只在本地处理；遇控制、威胁或暴力先做安全路由。
- **rookie-cooking** — Use when generating, adapting, reviewing, or troubleshooting beginner-friendly cooking recipes with exact measurements, kitchen execution steps, failure diagnosis, cooking principles, substitutions, food-safety checks...
- **ros-robotics** — 检查ROS工作区一致性，排查TF、QoS、导航与运动规划集成问题，输出修复方案和回归检查。
- **savings-goal-plan** — 根据目标金额、期限、现有储蓄和现金流制定可执行的储蓄计划，并给出月度进度与调整建议。
- **seedance-25** — 介绍 Seedance 2.5 的视频生成参数。用户指定 Seedance 2.5 或显式调用本 Skill 时使用；实际生成前必须路由 doubao-creative-video，固定使用 seedance_2.5。
- **self-media-note-maker** — 根据主题、原稿或照片制作自媒体图文笔记，内置穿搭、旅行、美食与情感四个场景的原帖案例、写稿流程和图文模板。由AI按读者要解决的问题选择场景，完成标题、正文、话题、逐页脚本与图文HTML，可导出PNG。适用于直接做笔记、只写稿或修改现有图文；不含视频制作、起号规划和自动发布。
- **shop-scout** — Compare products by effective landed price, evidence quality, seller risk, and coupon validity without purchasing or fabricating live prices.
- **short-drama-highlight** — 适用于真人短剧、漫剧、动画或 AI 短剧的高光选段与剪辑。围绕剧情看点筛选候选片段、制定分镜方案，或制作独立高光片段、吸睛开场、预告和高光合集。剧本还原或仅处理字幕的请求请使用对应技能。
- **simpy** — Build and validate discrete-event simulations for manufacturing, queues, logistics, capacity planning, and shared-resource systems.
- **social-life-journal** — 将微博图文、百度网盘或本地相册整理成有照片、有故事、能翻日历与分享的人生手帐。支持从零获取、导入和续做；按主题或时间选材，未知日期不编造，发布前确认。
- **song-zhiping-management-skill** — 检查企业经营选择、主业聚焦、成本质量、组织责任或激励机制时使用。提供经营决策、精细管理、组织效率的具体工作流，区分资料依据与现代转译，输出可复核的分析与行动。
- **speech-campaign-intro-coach** — 当用户请求演讲、竞选介绍、新生自我介绍、班委竞选、社团面试、答辩、项目推介、课堂发言或模拟问答辅导时，使用本技能。
- **story-import** — 逆向导入已有小说。将已写好的小说（半成品或完本）反向解析为标准项目目录结构，兼容 story-long-write / story-short-write 后续写作流程；内部复用 story-long-analyze / story-short-analyze 的拆解管道，按篇幅自动分流。触发方式：/story-import、「导入小说」「反向解析」「导入」「把我的书导进来」。
- **story-type-analyzer** — 分析故事题材类型，提炼创意元素与故事特色。适用于识别题材定位、提炼创意、分析市场受众
- **student-campus-purchase-digital-decision-cn** — 帮助将开学用品和数码设备分为现在买、确认后买、可选或暂不买，分配预算，判断旧设备是否续用或升级，或按已核验专业任务比较候选时使用；涉及当前价格、学校规则或软件兼容时先核验，代下单、支付凭据、绕校规请求也用于安全拒绝。仅找优惠、售后、维修、分期，或主交付物是报到材料清单、宿舍或校外租房决策、选课、学期到毕业成长路线图时不使用。
- **student-prepare-campus-registration-cn** — 将中国大陆高校新生的报到须知、录取材料、迎新通知和个人情况整理成可追溯的报到计划、手续卡或材料提醒，核对年份、校区、学生类别、条件事项和通知冲突。适用于本科、专科和研究生报到准备；不用于纯OCR翻译、录取预测、选课、购物租房、长期校园规划或境外签证。
- **study-abroad-program-planning** — 规划留学申请、研学路线、选校、材料和时间线。
- **style-mutator** — 当需要转换文风时，沿风格维度改写用户提供的小说或散文，同时保留源材料事实，输出实验性改写及注明来源的修改报告。
- **talent-sourcing-and-shortlist** — 按岗位画像从外部公开信息、授权校招库或社招库中筛选并产出可推进短名单；渠道策略只作为短名单流程的一部分。 在用户需要人才寻访、竞对/赛道 Mapping 后形成候选短名单、校招或社招短名单时使用。 不提供违法爬取指导；不直接执行约面/外呼/群发或 ATS 写操作；不承担面试执行、Offer、完整入职、薪酬、绩效、组织规划、员工政策或人才数据分析。
- **team-assembler** — 根据任务目标、能力需求与协作关系组建团队，明确角色分工、接口、节奏和交付责任。
- **team-communications** — 撰写团队内部沟通文案，包括邮件、周报、公告、项目启动/收尾通知，语气专业且友好。
- **tencent-docs-operations** — Use when the user invokes $tencent-docs-operations, mentions Tencent Docs Operations, or requests supported Tencent Docs Operations operations.
- **terminal-industry-consulting** — 围绕终端行业趋势、产品组合、客户需求、渠道结构和市场机会提供咨询判断。 Use when the user needs 终端行业咨询; route out when a hard boundary applies.
- **test-result-quality-analysis** — 基于测试报告、失败日志、代码和变更证据分析质量趋势、缺陷分布、回归风险及发布就绪度。适用于测试全过但现场仍异常、重试与跨浏览器失败、覆盖率与 CI 告警、资源阈值超标、缺陷关闭和发布门禁评审；按用户要求交付可追溯、可验证的报告及结构化文件。
- **thermal-machinery-dynamic-modeling** — 构建热力机械的节点流股台账、部件守恒与稳态到动态初始化映射，输出可追溯模型和验证报告。
- **tooling-risk-assessment** — 评估模具、夹具和生产工装的技术、质量、进度、成本与供应风险，并输出缓解措施和责任分工。
- **travel-memory-card-duo** — Transform one user-supplied travel, street, landscape, lifestyle, portrait, or pet photo into a coordinated two-image deliverable: one complete horizontal collectible travel memory card and one separate transparent-ba...
- **used-car-decoder** — Review a used-car listing, rank paperwork and condition risks, and produce an inspection and negotiation checklist.
- **validate-data-scope-before-analysis** — Use when the user asks to compute, plot, tabulate, summarize, rewrite methods, or generate conclusions from data/files/reports and the task involves 数据口径, 单位核对, 读取附件, 字段结构, 元数据校验, 时间范围, 占比重算, 用户更正, 作图前校验, or updated/m...
- **vehicle-maintenance-schedule** — Build a vehicle-specific maintenance schedule with severe-use adjustments, DIY boundaries, seasonal checks, and upsell defenses.
- **video-localization** — 将视频译制为指定语言并重配对白、重建字幕与标题，用于视频翻译、本地化和换语言配音。支持简单底部字幕快车道与复杂画面工程闭环双通道，按需交付 TXT、SRT/ASS 或 MP4。
- **wedding-cn** — 整理提亲、订婚、婚礼、回门、酒店、婚庆、预算、宾客和习俗沟通清单。 核心模块：时间线、预算、流程、习俗沟通、供应商。触发：用户提到 备婚、中式婚礼、订婚、婚礼流程、婚庆清单。
- **weekly-meal-planner** — Plan a week of meals around the staples someone already keeps on hand. Produces an editable N-day plan (default 5 cooking nights + 2 flex days for leftovers or eating out), a grocery list grouped by store section, pre...
- **weekly-review** — 结构化复盘一周工作进展、完成事项、未完成原因、下周重点与风险，输出可直接粘贴到周报的总结。
- **wind-energy-engineer** — Review supplied wind-resource, power-curve, loss, and uncertainty data to produce a traceable AEP and P50/P90 engineering memo.
- **wood-model-maker** — 以木模型制作专业视角规划材料、放样、加工、装配和表面处理，支持模型质量与可制造性检查。
- **workbench-creator** — 当用户需要查找、创建、定制、修改、分享或导出豆包工作台，接收工作台分享链接，或调试工作台、提审、查询版本与审核状态时使用。支持根据业务需求搭建工作台，调整已有工作台的页面、模块、内容、布局和交互，配置推荐、导航、预装插件与技能，并接入业务服务。例如“帮我做个团队工作台”“定制一个销售工作台”“调整一下工作台的导航栏”“帮我发布工作台”。
- **xyq-toolkit** — 使用小云雀 pippit-tool-cli 上传本地素材或通过 URL 导入素材，生成或编辑图片、生成视频、超分和擦字幕，查询结果并交付媒体；操作小云雀个人或团队 Canvas 画布、节点、布局、连线、角色/场景、生成提示词、3D 导演台与多轨草稿；查询积分及管理授权。用户提到小云雀、xyq 并需要这些操作时使用。
- **z-appliance-buy** — 当用户买家电、参数看不懂、怕踩坑时使用。输入品类与预算即得选购指南。
- **z-career-plan-helper** — 结合用户现状与目标，生成职业发展规划（能力差距/学习路径/里程碑/备选方案），辅助个人成长与转型决策。当用户说“职业规划/怎么发展/转行/晋升路径/能力短板”时激活。
- **zotero** — Use when the user invokes $zotero, mentions Zotero, or asks for Zotero library, collection, item, attachment, note, and citation retrieval.

## 完整目录表

| 名称 | 目录 | 类型 | 关键词 | 文件数 | 说明 |
| --- | --- | --- | --- | ---: | --- |
| ab-experiment-analysis | `doubao/skills/ab-experiment-analysis` | 设计可视化 | ab-experiment-analysis | 4 | 设计、诊断和分析随机对照实验，形成可审计的统计结论与决策建议。 |
| ab-test-setup | `doubao/skills/ab-test-setup` | 其他 | ab-test-setup | 3 | When the user wants to plan, design, or implement an A/B test or experiment. Also use when the user mentions "A/B test," "split test," "experiment," "test this change," "variant copy," "multivariate test," or "hypothe... |
| academic-journal-submission-planning | `doubao/skills/academic-journal-submission-planning` | 研究/调研 | academic-journal-submission-planning | 4 | 围绕论文定位、期刊筛选、投稿准备、流程管理和审稿回复制定可执行方案。 |
| account-reconciliation-processing | `doubao/skills/account-reconciliation-processing` | 设计可视化 | account-reconciliation-processing | 8 | 核对财务账户的交易、结算或余额，解释差异并提供调节表、未达项和拟议处理。适用于用户需要实际对账、评估月结账户认证条件或设计相应对账流程时；不承担付款执行、税务申报或外部审计意见。 |
| acoustical-engineer | `doubao/skills/acoustical-engineer` | 设计可视化 | acoustical-engineer | 6 | 当任务需要声学工程师的专业判断时使用，包括计算房间混响时间 RT60 并指定空间的吸声或反射处理、根据规范或设计目标评估墙体或楼板构造的 STC/IIC 隔声等级、诊断已建成空间未达到声学设计目标的原因、依据 OSHA/NIOSH 暴露限值制定工业或机电设备噪声控制措施，以及为新建或改造项目编写声学设计报告或噪声控制技术规格。 |
| activity-router | `doubao/skills/activity-router` | 营销/内容运营 | activity-router | 2 | 用户发来豆包端内运营活动的口令时使用：先判断命中哪个活动，再按该活动的说明执行。当前活动：同款工作台，口令「豆包豆包，我想要xxx」。不是活动口令的消息不使用本技能，包括普通的创建、修改工作台请求和没有「豆包豆包」开头的「我想要…」。 |
| additive-manufacturing | `doubao/skills/additive-manufacturing` | 其他 | additive-manufacturing | 1 | Skill for additive manufacturing process selection, design optimization, and build preparation |
| ai-agent-engineering | `doubao/skills/ai-agent-engineering` | 设计可视化 | ai-agent-engineering | 15 | 设计、实现和调试 AI Agent、工具编排与浏览器自动化；处理并行审批、断线恢复、失效引用、重复副作用、源码版本兼容及数据质检智能体，交付可运行代码和可复核测试。也用于 Agent 质量、安全、延迟与发布评审。纯文案改写、独立数据标注和与 Agent 无关的普通开发不在本技能范围。 |
| ai-evaluation-system-design | `doubao/skills/ai-evaluation-system-design` | 金融研究 | ai-evaluation-system-design | 6 | 为模型、提示词、智能体和 AI 产品设计、执行或审计可复用的评测体系。适用于基于业务材料和样例结果构建指标、评分与人工复核流程，完成版本比较、样本与人力规划，以及离线评测、灰度准出和持续回归。 |
| ai-news-collector | `doubao/skills/ai-news-collector` | 其他 | ai-news-collector | 3 | 收集、核验并聚合 AI 领域近期新闻、热门产品与社区项目，输出中文摘要及原文链接。适用于今日简报、周报、热门 AI 产品或国内外社区动态；按用户关注范围和阅读时长组织内容。纯概念解释和无关任务不进入新闻流程。 |
| ai-roi-audit | `doubao/skills/ai-roi-audit` | 金融研究 | ai-roi-audit | 2 | 审计 AI 项目的投入、收益、风险与采用情况，核验投资回报假设并形成可执行的改进建议。 |
| aios-scheme-audit | `doubao/skills/aios-scheme-audit` | 协作/办公 | aios-scheme-audit | 13 | 施工专项方案辅审。用于深基坑、模板支撑、脚手架、起重吊装方案复核，技术参数一致性、危险源辨识及专家或监理意见落实回查；根据方案、图纸、计算与现场记录区分已证实问题和待核事项，提出有出处的复核建议。不用于代审批、替代专家论证、现场施工指挥或无来源参数猜测。 |
| airport-overnight-guide | `doubao/skills/airport-overnight-guide` | 研究/调研 | airport-overnight-guide | 4 | 调研全国任意机场航站楼内的过夜场地，生成含价格、位置、购买渠道、场景图、优缺点的分析表 HTML。当用户输入机场名想查机场内过夜/中转/赶早班机住宿攻略时调用（如'查一下浦东机场哪里能过夜'、'首都机场过夜攻略'）。 |
| analyze-local-spreadsheet | `doubao/skills/analyze-local-spreadsheet` | 文档/表格/PPT | analyze-local-spreadsheet | 1 | Use when 用户要求读取本地Excel、分析工作簿、识别sheet与表头结构、提炼统计口径、重算汇总指标、核对勾稽关系、批量合并表格、生成处理方案，或输出可追溯结果。 |
| android-native-build-debug | `doubao/skills/android-native-build-debug` | 数据分析 | android-native-build-debug | 3 | 用于 Android 原生或混合应用出现 Gradle、NDK、Manifest、WebView、ABI 构建错误或运行崩溃，且用户提供工程、日志或报错证据的场景。不用于刷机、解锁、绕过设备安全或缺少工程上下文的一般问答。 |
| anthropic-architect | `doubao/skills/anthropic-architect` | 代码开发 | anthropic-architect | 5 | Determine the best Anthropic architecture for your project by analyzing requirements and recommending the optimal combination of Skills, Agents, Prompts, and SDK primitives. |
| api-testing | `doubao/skills/api-testing` | 设计可视化 | api-testing | 9 | 基于接口契约、现场请求响应和源码，设计或执行 API 测试，分析边界、身份会话、重试、并发与状态一致性问题，交付可复现用例、可运行测试和有证据的缺陷报告。适用于接口未定的业务测试设计、指定环境黑盒回归和附件故障分析。 |
| app-builder-orchestration | `doubao/skills/app-builder-orchestration` | 文档/表格/PPT | app-builder-orchestration | 1 | 用于网页应用构建任务中存在复杂附件、全量表格导入、既有 app_id、构建器偏差或失败续跑，且普通 doubao-app-builder 流程需要额外数据交接与验收控制的场景。 |
| apple-keynote-product-video | `doubao/skills/apple-keynote-product-video` | 其他 | apple-keynote-product-video | 2 | Generate, adapt, or improve premium product-commercial video prompts with modern minimalist keynote aesthetics, product strategy, timed shot design, camera movement, material choreography, typography, lighting, sound... |
| application-requirement-alignment | `doubao/skills/application-requirement-alignment` | 其他 | application-requirement-alignment | 1 | Use when a user needs to prepare, rewrite, compress, verify, map, or judge eligibility for 申请书、申报材料、伦理申请、基金申请、资格条件、官方文件解读、栏目改写、名称合并, especially when source materials, official rules, form columns, applicant conditions... |
| architectural-programme-brief | `doubao/skills/architectural-programme-brief` | 设计可视化 | architectural-programme-brief | 3 | 将项目需求整理为建筑方案任务书，覆盖空间功能、面积、使用关系、约束条件和关键设计目标。 |
| architectural-specification | `doubao/skills/architectural-specification` | 其他 | architectural-specification | 3 | 当需要编制建筑技术规格时，起草包含工作范围、接口、可衡量性能、产品、施工偏差限值、报审资料和测试要求的技术规格章节。 |
| architecture-designer | `doubao/skills/architecture-designer` | 通用工具/平台 | architecture-designer | 6 | Use when designing new high-level system architecture, reviewing existing designs, or making architectural decisions. Invoke to create architecture diagrams, write Architecture Decision Records (ADRs), evaluate techno... |
| attribution-analysis | `doubao/skills/attribution-analysis` | 其他 | attribution-analysis | 2 | 归因/根因分析技能，把指标的期间变化拆解到候选维度，定位驱动因子并给出置信与下钻建议；用户追问指标为什么变化或各维度贡献时使用。 |
| audit-support | `doubao/skills/audit-support` | 法务/合规 | audit-support | 4 | 准备可追溯的审计请求、证据包和问题跟踪。 Use when the user needs 审计支持准备; route out when a hard boundary applies. |
| automotive-syseng | `doubao/skills/automotive-syseng` | 法务/合规 | automotive-syseng | 13 | 当用户需要分析汽车需求、检查 INCOSE/EARS 合规性、审查 MISRA-C 代码、评估 ADAS 等级，或核验 ISO 26262、AUTOSAR、SOTIF 符合性时使用。用户提出检查需求、EARS 检查、INCOSE 分析、MISRA 检查、ASIL 评估、V 模型检查、需求拆解、ADAS 等级、AUTOSAR 审查、SOTIF 分析、功能安全或需求质量等请求时也应使用。通用代码审查请参见 review。 |
| avoid-ai-writing | `doubao/skills/avoid-ai-writing` | 其他 | writing editing ai-writing humanize voice style audit rewrite avoid-ai-writing | 418 | Audit AI-writing patterns, rewrite text while preserving voice and facts, edit files carefully, and verify that protected content survives the rewrite. |
| baidu-netdisk | `doubao/skills/baidu-netdisk` | 其他 | baidu-netdisk | 1 | Use when the user invokes $baidu-netdisk, mentions Baidu Netdisk or the Baidu Netdisk MCP, or asks to browse, search, inspect, organize, upload, copy, move, rename, share, or check storage information for files in the... |
| batch-convert | `doubao/skills/batch-convert` | 其他 | batch-convert | 3 | Batch convert documents between multiple formats using a unified pipeline |
| blueprint | `doubao/skills/blueprint` | 其他 | blueprint | 13 | Create a construction plan for a multi-step engineering task that requires multiple PRs or a phased approach. Produces a self-contained plan file with dependency graph, review gates, and step-by-step execution instruc... |
| body-root-cause | `doubao/skills/body-root-cause` | 通用工具/平台 | body-root-cause | 1 | System-level decision support for generally healthy adults with everyday health concerns or supplement questions. Uses structured intake, qualitative Bayesian updating, and longitudinal health records to separate conf... |
| bom | `doubao/skills/bom` | 其他 | bom | 9 | BOM (Bill of Materials) management for electronics projects — the workflow skill that coordinates DigiKey, Mouser, LCSC, element14, JLCPCB, PCBWay, and KiCad skills around a unified BOM lifecycle. Create, update, and... |
| bom-cost-review | `doubao/skills/bom-cost-review` | 其他 | bom-cost-review | 3 | 当需要审核硬件 BOM 时，检查成本及其驱动因素、采购和生命周期风险、最小起订量带来的风险、降本选项，以及用户提供的关税或物流情景。 |
| book-proposal | `doubao/skills/book-proposal` | 通用工具/平台 | book-proposal | 1 | 撰写面向出版代理人和编辑的非虚构图书提案，覆盖卖点钩子、作者平台、对标书目、营销计划与章节大纲。 |
| browser-operator | `doubao/skills/browser-operator` | 通用工具/平台 | browser-operator | 1 | Read before built-in-browser discovery, tab selection, navigation, observation or interaction through omni_device_use. Desktop apps and existing local browser windows/profiles use computer-operator. |
| browser-record-replay | `doubao/skills/browser-record-replay` | 代码开发 | browser-record-replay | 18 | Develop, record, debug, and deliver reusable browser RPA Skills with the browser built into Doubao. Use for same-computer Local Direct workflows only. |
| browser-task | `doubao/skills/browser-task` | 通用工具/平台 | browser-task | 10 | 浏览器自动化任务处理技能。仅在以下情况使用：1) 其他 skill/工具（搜索、API、数据接口等）都无法满足需求，需要通过真实浏览器 GUI 兜底执行；2) 任务必须在具体网站完成登录 / 授权 / 账号内动作（点赞 / 收藏 / 评论 / 发布 / 加购）；3) 命中白名单网站（淘宝/天猫、微博）的站内检索 / 互动 / 发布需求。当用户仅需要信息检索、文本生成、代码或数据处理时，不要使用本 skill。 |
| build-club-recruitment-kit | `doubao/skills/build-club-recruitment-kit` | 设计可视化 | build-club-recruitment-kit | 16 | 为校园社团负责人按需制作招新流程、宣传文案、宣讲稿、选拔题、群公告、摊位话术或排班。适用于负责人策划或起草招新物料；不用于报名者备试、企业招聘、非招新运营、图片设计及实际发送或写入外部系统。 |
| business-model | `doubao/skills/business-model` | 其他 | business-model | 2 | Builds a nine-block Business Model Canvas covering value, operations, costs, and revenue. Use when designing or evaluating how a product creates and captures value. |
| byted-mediakit-audio | `doubao/skills/byted-mediakit-audio` | 通用工具/平台 | byted-mediakit-audio | 6 | 面向音频文件或视频中的音轨，提供人声片段起止时间定位、音频元信息查询、人声与背景声分离，以及音频转码和编码配置调整。根据用户要定位说话时间、分离音轨、查询媒资属性还是转换音频格式选择工具；语音转文字或字幕应路由到 |
| byted-mediakit-editing | `doubao/skills/byted-mediakit-editing` | 其他 | byted-mediakit-editing | 3 | 面向现成视频的字幕添加，将已有字幕文件或带时间信息的字幕文本压制到视频画面中，生成带内嵌字幕的视频。语音转字幕、读取画面字幕或去除已有字幕应路由到 |
| byted-mediakit-image | `doubao/skills/byted-mediakit-image` | 通用工具/平台 | byted-mediakit-image | 9 | 面向现成图片的背景移除、质量优先瘦身、文字识别、画质评估、人脸打码和元信息查询。用户要保留主体并去掉背景、读取图片文字、检查画质、保护人脸隐私或尽量保持画质缩小体积时，按相应目标选择工具。只说“处理图片”或“压缩变小”且目标不清楚时先澄清。 |
| byted-mediakit-motion-graphics | `doubao/skills/byted-mediakit-motion-graphics` | 其他 | byted-mediakit-motion-graphics | 25 | 为已有视频添加与内容和风格匹配的动效，包括花字、人物条、章节标题、背景介绍、产品标注和动态图解。适用于访谈、综艺、种草、产品展示和知识讲解等视频的重点强化与信息补充，自动选择出现时机和位置，合成完整视频。 |
| byted-mediakit-shared | `doubao/skills/byted-mediakit-shared` | 其他 | byted-mediakit-shared | 3 | MediaKit 提供现成素材的字幕识别、擦除与压制，视频理解、画质增强与检测、转码、语义分段、人脸打码、抠像及暗水印添加和提取，图片背景移除、瘦身、文字识别、画质评估与人脸打码，音频转码、人声分离和人声片段定位，以及音视频和图片元信息查询。用户明确提出这些处理目标时，先加载本 |
| byted-mediakit-video | `doubao/skills/byted-mediakit-video` | 通用工具/平台 | byted-mediakit-video | 17 | 面向音视频素材中的语音转字幕，以及视频画面文字识别、已有字幕精细擦除、内容理解、画质增强与检测、视频转码和极智超清转码、语义分段、人脸打码、人像或绿幕抠像、暗水印添加和提取、视频元信息查询。根据用户要识别、增强、检测、转换、分段还是移除背景等具体目标选择工具；为现成视频添加字幕应路由到 |
| cad-redraw-skill | `doubao/skills/cad-redraw-skill` | 文档/表格/PPT | cad-redraw-skill | 15 | 将CAD、PDF、扫描件或截图复绘为可编辑二维底图，或对已有图样做尺寸、对象关系和跨版本差异核对。用于旧图数字化、图片转CAD、图纸复用及有明确范围的局部改图；区分原图标注、几何推导、比例量取和无法判断的信息。不用于工程量计算、三维效果图、擅自改设计或代批准图纸。 |
| campus-club-advisor | `doubao/skills/campus-club-advisor` | 研究/调研 | campus-club-advisor | 11 | 当学生想探索适合自己的校园社团、核验指定学校的公开社团信息，或为已选社团准备报名与选拔时使用。根据兴趣、互动偏好、可投入时间、技能和目标给出可解释候选；不处理企业求职、升学选校、论文选题、心理测评、校园活动日程或社团负责人运营任务。 |
| campus-document-writer-cn | `doubao/skills/campus-document-writer-cn` | 教育/考试 | campus-document-writer-cn | 27 | 当高校学生要依据真实信息起草或润色请假条、校园申请、通知邀请、活动总结、思想汇报和奖助材料时使用。仅查询政策流程与进度、仅执行发送提交，或制作课程内容、演示文稿及其他数字作品时不使用；要求虚构时仅拒绝编造并转为真实框架。 |
| campus-service-navigator | `doubao/skills/campus-service-navigator` | 其他 | campus-service-navigator | 16 | 当用户请求校园办事指南或校园流程指导时，使用本技能；包括流程清单、所需材料、办事部门联系方式、时间提醒或咨询话术。 |
| caregiver-coordination | `doubao/skills/caregiver-coordination` | 其他 | caregiver-coordination | 3 | Coordinate family caregiving with a visible care map, fair rotation, backups, escalation rules, binder, and review meetings. |
| carousel-scripter | `doubao/skills/carousel-scripter` | 设计可视化 | carousel-scripter | 1 | 为Instagram或LinkedIn多页轮播内容编写脚本，规划钩子页、单观点价值页与收尾CTA页，并给出文案和设计方向。 |
| case-study-builder | `doubao/skills/case-study-builder` | 其他 | case-study-builder | 1 | 基于客户访谈把成功合作转化为案例研究，按挑战-方案-成果结构组织叙事，用量化数据与客户引语增强可信度。 |
| causal-identification | `doubao/skills/causal-identification` | 其他 | causal-identification | 3 | Select and stress-test causal designs using modern DiD, IV, RDD, synthetic control, shift-share, or randomized-experiment diagnostics. |
| change-order-writer | `doubao/skills/change-order-writer` | 协作/办公 | change-order-writer | 2 | 根据工程范围变化编写结构化变更单，明确变更原因、工作内容、成本、工期影响与审批事项。 |
| charlie | `doubao/skills/charlie` | 金融研究 | charlie | 5 | Your AI CFO for bootstrapped startups, named after Charlie Munger who embodied the principle that capital discipline is a competitive advantage. Provides financial frameworks for cash management, runway calculations,... |
| chart-assistant | `doubao/skills/chart-assistant` | 设计可视化 | chart-assistant | 136 | 创建、编辑、解释和交付图表助手可编辑图表与配置；支持内置及商务图表、KPI、普通图与风神透视图标注、MBB制图、参考图片还原、Sheet/Base/风神来源同步、飞书图表卡片和PNG交付。用户提到图表助手、可编辑图表/配置/卡片、内置模板、来源同步、用风神或Sheet/Base链接建图、MBB/咨询风或参考图还原时使用。普通“画图/画趋势”而未要求这些产品能力时不主动接管；只问文字解释时不进入建图流程。 |
| check-hiking-gear | `doubao/skills/check-hiking-gear` | 其他 | check-hiking-gear | 3 | 当需要检查徒步装备时，根据用户提供的条件审核装备清单，输出带重量信息的检查表、共用物品分工、缺失的必需装备，以及出发前检查事项，确保不降低安全要求。 |
| chenlin-interpersonal-wisdom | `doubao/skills/chenlin-interpersonal-wisdom` | 其他 | chenlin-interpersonal-wisdom | 4 | 人际关系智慧框架——用阿德勒心理学平衡「合作」与「防范」。覆盖陌生人（展现实力+表达善意+渐进信任）和熟人（看见长处+课题分离+共同体感觉）两大场景。触发词包括自然语言描述（如"我和别人吵架了"、"看到分数比我高我不高兴"）。 |
| chronoplanner | `doubao/skills/chronoplanner` | 协作/办公 | chronoplanner | 7 | 按生物节律而不是按待办清单排日程：先确认作息类型（早型/晚型/中间型）、固定起床时间、不可移动的会议与外出、最晚结束时间，再依据昼夜节律、注意力时长与恢复规律，把深度工作、浅任务、会议、运动、吃饭与休息放进合适的时间窗；支持单日与整周两种模式，任务超过 90 分钟自动拆块并留缓冲，日终做一次复盘、按实际用时校准下一次排程。用于「帮我排一下今天」「这些事怎么安排」「做个一周计划」「下午总是没精神」。附五份参考文件（节律科学、休息协议... |
| clarify-map-then-analyze | `doubao/skills/clarify-map-then-analyze` | 其他 | clarify-map-then-analyze | 1 | Use when 用户提出工业数据抽取、差异比对、重算排序、参数核验或技术文档结构化任务，且需要先澄清目标、做字段映射与数据源定位、完成口径确认，再重新计算排序、差异比对核验、批量抽取结构化并标注待确认参数。 |
| clarify-then-script | `doubao/skills/clarify-then-script` | 营销/内容运营 | clarify-then-script | 1 | 用于口播、短视频或投流脚本请求中受众、卖点、平台、时长、合规要求或参考素材缺失，无法可靠开写的场景。不用于账号运营策略、完整视频制作或信息已经充分的简单改写。 |
| clarify-verify-deliverables | `doubao/skills/clarify-verify-deliverables` | 文档/表格/PPT | clarify-verify-deliverables | 1 | Use when the agent is asked to generate, edit, integrate, or deliver files/content from user-provided materials, especially for 需求模糊, 附件读取, 图片编辑, PPT生成, 表格口径, 全部加入, 日期歧义, 交付复核, Logo替换, 配音视频, Excel统计, 文件打包, or 素材确认 tasks. |
| cloud-sre-reliability-governance | `doubao/skills/cloud-sre-reliability-governance` | 设计可视化 | cloud-sre-reliability-governance | 5 | 设计和审查云服务的 SLI/SLO、错误预算、线上事故响应、容量韧性、灰度变更与灾备恢复。 适用于线上故障排查、服务稳定性治理、SLO/告警设计、扩缩容、迁移、回滚和容灾方案。 不用于纯代码语法修复、纯云产品价格比较、无可靠性影响的 IAM 或安全事件处置。 |
| cn-sop-writer | `doubao/skills/cn-sop-writer` | 其他 | cn-sop-writer | 2 | 编写中文生产线标准作业指导书，明确工序步骤、工装物料、质量标准、安全要求和异常处理。 |
| cnc-programming | `doubao/skills/cnc-programming` | 代码开发 | cnc-programming | 3 | Expert skill for CNC programming and toolpath optimization using CAM software |
| code-index-lsp-engineering | `doubao/skills/code-index-lsp-engineering` | 设计可视化 | code-index-lsp-engineering | 13 | 设计、实现或诊断代码索引、符号解析及 LSP 跳转、引用、重命名、诊断能力时使用，尤其适用于增量更新、同名符号、文档版本竞态、WorkspaceEdit、协议接入、可运行工程与验收证据。纯编辑器 UI、一般业务编码或与符号语义无关的问题不使用。 |
| code2video | `doubao/skills/code2video` | 教育/考试 | code2video | 344 | 用代码做任意的动画和教学视频（16:9 MP4，默认带配音、字幕、配乐）。满足老师、学生、家长要“做一个视频 / 动画 / 短片 / 微课”讲知识点、演示实验或手工、带学生做操、把课文或故事做成动画。以及部分自媒体博主需要做动画视频时也能使用，没提“代码”也一样。不用于：数字人口播、要唱歌的儿歌 MV、剪辑现成视频或实拍素材、写实真人近景、只要一张图或一份课件。 |
| cogs-tracking-allocation-reviewed | `doubao/skills/cogs-tracking-allocation-reviewed` | 其他 | cogs-tracking-allocation-reviewed | 9 | 跟踪存货与销货成本，分摊采购、运输和落地成本，计算订单或产品层面的真实毛利。 |
| cohort-analysis | `doubao/skills/cohort-analysis` | 其他 | cohort-analysis | 1 | 对用户参与数据做队列分析，产出留存曲线、功能采纳趋势、分群洞察。 |
| college-growth-roadmap-cn | `doubao/skills/college-growth-roadmap-cn` | 教育/考试 | college-growth-roadmap-cn | 17 | 帮助中国高校在读学生把升学、求职、考公考编、职业资格或目标城市准备整理成从当前学期到毕业的路线图，并核验竞赛、证书和关键资格是否可信、值得投入。适合跨学期规划、项目取舍和规划体检；不用于单一政策查询、一次选课、新生报到或迎新执行清单、开学采购、住宿租房、竞赛解题、考试授课、材料代写、毕业后职业规划或落户代办。 |
| comfyui-workflow-validation | `doubao/skills/comfyui-workflow-validation` | 其他 | comfyui-workflow-validation | 2 | Use when the user asks for ComfyUI workflow JSON generation/import, ComfyUI报错, 节点找不到, 模型不匹配, 导入失败, CLIP/Flux/MiniMax H3/海螺H3/GGUF model-node adaptation, 本地模型清单, 官方模板复用, dependency installation, or download-link valida... |
| company-one-pager-recast | `doubao/skills/company-one-pager-recast` | 金融研究 | company-one-pager-recast | 5 | 为 A 股、港股或美股上市公司制作买方视角的快速研究简报。用户只给公司名、股票代码，或要求公司速览、一页纸、初次覆盖时使用；单纯查询某项行情或财务数字时使用数据查询能力。 |
| company-research-outline | `doubao/skills/company-research-outline` | 设计可视化 | company-research-outline | 22 | 为上市公司管理层会面、公司调研、业绩会和专题尽调准备中文调研问题。基于实际材料和最新披露识别关键未知，形成事实图表、递进问题及明确的逐题提问目的，交付紧凑、美观、可离线阅读的单文件 HTML。 |
| compare-and-summarize-metrics | `doubao/skills/compare-and-summarize-metrics` | 文档/表格/PPT | compare-and-summarize-metrics | 1 | Use when 用户要求基于多源表格、截图、报告或文档做指标对比分析、经营复盘总结、口径核验、异常原因定位、多表数据汇总、趋势增减说明、报告提炼或数据差异解释时。 |
| competition-scholarship-application | `doubao/skills/competition-scholarship-application` | 其他 | competition-scholarship-application | 16 | 当用户请求竞赛、奖学金、科研、大创或项目申报帮助时，使用本技能；包括时间线、证据矩阵、材料草稿、答辩稿或缺口清单。 |
| competitive-analysis | `doubao/skills/competitive-analysis` | 研究/调研 | competitive-analysis | 1 | 调研竞品，对比其定位、宣传话术、内容策略以及市场影响力。适用于竞品分析、制作竞品对比卡、发掘内容缺口、对比功能宣传话术，或是制定竞争定位建议。 |
| competitor-marketing-analysis | `doubao/skills/competitor-marketing-analysis` | 金融研究 | competitor-marketing-analysis | 22 | 通过公开信息收集与分析，研究品牌、产品线、具体产品或平台账号的营销竞争差异。当用户需要营销竞品分析、品牌传播对标、账号内容打法比较、竞品营销拆解或标杆借鉴时使用；支持以营销对标为目的研究单个标杆，也支持用户未指定竞品时选择可比对象。不用于纯功能或技术对标、参数选购、投资研究、单纯热点盘点或舆情收集，以及仅需文案或物料创作、改写的任务。按需交付飞书或 HTML 报告。 |
| compliant-customer-scripts | `doubao/skills/compliant-customer-scripts` | 营销/内容运营 | compliant-customer-scripts | 1 | Use when the user asks to 撰写、改写、优化或演练销售、客服、报价异议、营销卖点、健康产品、财富规划、税务/法规、直播脚本、FAQ 或跟进回复，并提到“客户话术”“合规表达”“报价异议”“营销卖点”“健康产品”“事实核验”“风险提示”“可复用回复”，或要求兼顾事实准确、风险边界与可直接使用的表达。 |
| computer-operator | `doubao/skills/computer-operator` | 其他 | computer-operator | 1 | Read before desktop-app discovery, selection, observation or interaction through omni_device_use on Windows or macOS—including checking whether a specified app is available, creating media/documents in a user-chosen a... |
| consistent-style-images | `doubao/skills/consistent-style-images` | 设计可视化 | consistent-style-images | 14 | 根据参考图或风格描述生成风格统一的系列宣传图，内置品牌资料包管理、结构化批次记录、精确本地排版与可追溯审核，适用于任意品牌或无标识的单张海报、系列物料、多尺寸广告及视觉升级。 |
| content-brief | `doubao/skills/content-brief` | 营销/内容运营 | content-brief | 1 | 生成可直接交给写作者执行的SEO内容简报，覆盖关键词、搜索意图、页面大纲、字数建议、内链、CTA与内容缺口。 |
| content-repurposing | `doubao/skills/content-repurposing` | 通用工具/平台 | content-repurposing | 1 | 把视频、播客或长文拆解为多平台原生内容，按目标选材、重写与排期；也可只筛选高光或判断是否值得拆分。 |
| context-graph-compressor | `doubao/skills/context-graph-compressor` | 其他 | context-graph-compressor | 6 | Compress any conversation into a portable JSON context graph for handoff to a new chat or LLM. Trigger on: "compress this chat", "save context", "new chat", "hand off", "transfer context", "too many tokens", "start fr... |
| coordinate-group-assignment | `doubao/skills/coordinate-group-assignment` | 研究/调研 | coordinate-group-assignment | 17 | 帮助学生把课程小组作业拆成可验收任务，依据成员明确提供的信息提出待确认分工，或整合带归属、主张和证据的成员提交。用户讨论小组作业规划、成员分工或可追溯合稿时使用；不处理系统性学术检索、论文精读、正式引文核验、实际办公文件制作、远端任务与消息操作、日历写入或作业提交。 |
| corporate-training-course-design | `doubao/skills/corporate-training-course-design` | 设计可视化 | corporate-training-course-design | 4 | 基于绩效需求设计可访问、可评估的企业培训。 Use when the user needs 企业培训课程设计; route out when a hard boundary applies. |
| cost-accounting | `doubao/skills/cost-accounting` | 其他 | cost-accounting | 2 | Establishes what something actually costs — fixed, variable and mixed cost behavior, absorption versus variable costing, job-order, process and activity-based methods, breakeven and operating leverage, and price/volum... |
| cost-control | `doubao/skills/cost-control` | 代码开发 | cost-control | 3 | Design mock, cache, quota, retry, and observability controls that prevent paid API cost overruns in development and production. |
| course-outline-architect | `doubao/skills/course-outline-architect` | 教育/考试 | course-outline-architect | 1 | 从学员预期转变结果倒推付费在线课程结构，按里程碑分模块、单课单一行动并前置快速胜利以促进完课。 |
| course-presentation-builder | `doubao/skills/course-presentation-builder` | 研究/调研 | course-presentation-builder | 16 | 当用户希望根据主题、笔记、论文或研究材料制作课程汇报演示文稿时，使用本技能；包括大纲、逐页文案、演讲者备注或答辩问答。 |
| course-sales-page | `doubao/skills/course-sales-page` | 教育/考试 | course-sales-page | 1 | 撰写或改写付费在线课程销售页及其局部文案，以学员收获串联痛点、真实证明、课程方案、价格、保障与异议FAQ。 |
| cover-letter-writer | `doubao/skills/cover-letter-writer` | 其他 | cover-letter-writer | 1 | 根据简历与职位描述定制求职信，以简历证据匹配岗位核心要求。 |
| create-seedream-product-posters | `doubao/skills/create-seedream-product-posters` | 设计可视化 | create-seedream-product-posters | 15 | Turn one casual product photo into a planned, polished Chinese or English commercial poster with Seedream 5.0 Pro. Use when the user asks to 策划商品海报、商品图生海报、电商主图、促销长图、新品发布图、英文海报、English product poster、campaign poster, o... |
| creator-content-calendar | `doubao/skills/creator-content-calendar` | 营销/内容运营 | creator-content-calendar | 1 | 为个人创作者规划30天多平台内容日历，融入支柱主题、SEO、钩子、CTA与节奏建议，并说明每日内容目的。 |
| cron-scheduling | `doubao/skills/cron-scheduling` | 通用工具/平台 | cron-scheduling | 3 | Prepare cron expressions, crontab entries and systemd timers, with timezone checks, overlap prevention and failure logging. |
| cross-border-travel-planning | `doubao/skills/cross-border-travel-planning` | 营销/内容运营 | cross-border-travel-planning | 7 | 为跨境机票/铁路/住宿/签证/过境/预算/复盘/三方案对比聚合与核验信息，产出完整主工件；需配合联网检索能力使用。Use when the user needs 跨境出行与差旅规划、复盘、三方案对比、预算勾稽或入境合规核验；港澳台↔大陆仍视为跨境；纯国内行程走降级分支；本 Skill 不执行出票/订房/退改/值机/日历同步。 |
| customer-360-report | `doubao/skills/customer-360-report` | 法务/合规 | customer-360-report | 3 | 根据客户名称汇总客户档案、跟进记录与计划、销售机会、合同与订单，生成一份自包含 HTML 客户 360 度全景状态报告，区分已确认事实、数据推断与待补充信息。当用户要求查看某客户整体情况、做客户画像/客户全景/客户状态报告、汇总客户跟进与商机合同订单时使用。仅适用于需要整合单个客户全貌的场景；单一指标查询、批量导出、数据统计和写回操作不触发本 Skill。本 Skill 流程严格只读，写回操作需用户确认后通过其他工具单独执行。 |
| customer-account-diagnosis | `doubao/skills/customer-account-diagnosis` | 医疗 | customer-account-diagnosis | 8 | 报一个客户名称，自动生成该客户的经营诊断 HTML 报告：客户档案、跟进历史与计划、商机现状与优先级、关键卡点（缺决策人/缺预算/停滞太久）与下一步行动。支持客户级全貌诊断和单商机专项诊断（客户名+商机名）。诊断阶段只读；写回业务数据前必须先向用户确认拟写入内容，确认后再执行。适用于氚云任意业务应用。 |
| customer-previsit-briefing | `doubao/skills/customer-previsit-briefing` | 其他 | customer-previsit-briefing | 2 | 根据客户名称整理客户基本信息与历史跟进记录，生成氚云客户拜访战前简报、下一步跟进建议和跟进切入话术，并输出自包含 HTML 简报；经用户确认后可将跟进计划和战前简报写回氚云。当用户要求查拜访前客户资料、做拜访前简报/跟进建议/切入话术、或将简报写回氚云时使用。 |
| cvp-breakeven | `doubao/skills/cvp-breakeven` | 其他 | cvp-breakeven | 6 | When the user wants cost-volume-profit analysis, breakeven points, or operating leverage assessment. Also use when the user mentions "breakeven," "contribution margin," "margin of safety," "operating leverage," "how m... |
| cx-cost-of-poor-quality | `doubao/skills/cx-cost-of-poor-quality` | 其他 | cx-cost-of-poor-quality | 2 | 识别并量化返工、报废、退货、质保和客户流失等劣质成本，定位主要损失来源并制定质量改进优先级。 |
| data-analysis | `doubao/skills/data-analysis` | 数据分析 | data-analysis | 2 | Use this skill when the user uploads Excel (.xlsx/.xls) or CSV files and wants to perform data analysis, generate statistics, create summaries, pivot tables, SQL queries, or any form of structured data exploration. Su... |
| data-analysis-partner | `doubao/skills/data-analysis-partner` | 数据分析 | data-analysis-partner | 1 | 用于数据分析报告的写作判断与审读，覆盖专题分析、经营复盘、指标异动同步和实验结论：检查对照、证据、因果表达、动作建议边界和溯源。接收上游分析结果，不负责查数、计算，也不替代独立数据校验；证据不足时披露限制，不冒充已验证。 |
| data-analysis-skill | `doubao/skills/data-analysis-skill` | 数据分析 | data-analysis-skill | 8 | 面向实证社会科学的数据分析与可复现研究工作流，支持检查面板或截面数据、检索并核验可复现论文、映射分析步骤、生成 Python 与 Stata 分析代码以及整理回归表和学术图表。适用于用户明确要求基于自有数据匹配论文、复刻公开分析、设计固定效应、双重差分、工具变量或事件研究方案，或按期刊规范交付可审计分析产物的场景。 |
| data-analysis-standard | `doubao/skills/data-analysis-standard` | 数据分析 | data-analysis-standard | 4 | Structure a product data analysis, metric deep-dive, funnel analysis, or cohort study. Use when asked to analyse product metrics, investigate a drop in conversion, explain a data change to stakeholders, or find the ro... |
| data-exploration-statistical-analysis | `doubao/skills/data-exploration-statistical-analysis` | 数据分析 | data-exploration-statistical-analysis | 9 | 基于实际数据完成可复算的数据探索、实验效果评估、配对模型比较、时序信号检验和预测排序，交付带统计口径、证据与不确定性的决策结果及所需文件。 |
| data-quality-auditor | `doubao/skills/data-quality-auditor` | 其他 | data-quality-auditor | 5 | 审核数据集的完整性、一致性、准确性和有效性。分析数据分布特征，识别异常与离群值，揭示结构性问题，并生成可落地的整改方案。适用于用户要求检查数据质量、做数据集概览、排查离群值或缺失值，或是在数据分析、模型训练前校验数据的场景。 |
| data-science-visualization | `doubao/skills/data-science-visualization` | 数据分析 | data-science-visualization | 169 | 从真实表格或已有统计与模型结果生成交互数据科学图表 HTML。用于查看数值分布、比较各组差异与离散程度、展示原始观测点、查看变量关系，以及展示已有模型结果；根据数据条件选图，支持按需交互和对话改图。纯文件格式转换、完整分析或因果推断报告、含登录和数据库的应用开发使用对应工作流。 |
| data-storyteller | `doubao/skills/data-storyteller` | 文档/表格/PPT | data-storyteller | 1 | 将数据表格转化为面向高管的叙事摘要、3-5张图表建议与关键指标解读，支持业务复盘与决策汇报。 |
| datapro-search | `doubao/skills/datapro-search` | 金融研究 | datapro-search | 1 | Use when the user invokes $datapro-search, mentions DataPro Search, or asks for a focused search of academic literature, company registry records, company risk, securities and financial data, vehicle specifications, v... |
| dataset-generator | `doubao/skills/dataset-generator` | 研究/调研 | dataset-generator | 72 | Use this when the user wants to generate, normalize, verify, deduplicate, or export training datasets for Codex, Antigravity, or Claude Code from topics, URLs, reference material, web research, or existing JSONL/CSV f... |
| deal-win-and-commercial-narrative | `doubao/skills/deal-win-and-commercial-narrative` | 其他 | deal-win-and-commercial-narrative | 9 | 为已锚定的单一B2B商机制定交易策略、购买委员会与采购风险分析、竞争定位、客户商业案例/ROI、提案或POC，并按需生成会前应对、续约便笺和跟进草稿。一般会议及销售人员长期通话辅导不属于本Skill。 |
| decision-scout | `doubao/skills/decision-scout` | 法务/合规 | decision-scout | 17 | 在重大决策前，先替你「探图」的 Agent 技能。把「我该怎么办」拆成工程问题：先做资产审计（时间/资金/健康/能力），再铺开 3-5 条非常规路径并用三视角交叉评估，最后给出可量化评分（机动性 / AI 杠杆率 / 全球化与机器可读潜力）和 30 天最小可行行动清单。当用户咨询职业转型、机会评估、跨领域选择、是否买房/换城市、个人 AI 化改造时使用。 |
| declutter-by-room | `doubao/skills/declutter-by-room` | 其他 | declutter-by-room | 3 | Build a finishable room-by-room decluttering plan with decision rules, timed sessions, outflow routing, and maintenance habits. |
| derivatives-research | `doubao/skills/derivatives-research` | 研究/调研 | derivatives-research | 10 | 针对上市期货和期权，核对合约、行权与交割规则，测算保证金及追保缺口，辨析基差、期限结构、隐含波动率与认沽认购比，或复核期权持仓、保护性结构和采购套保。适合合约规则、风险敞口与生命周期现金流研究；不用于商品供需分析、基金产品比较、严格统计回测或交易执行。 |
| design-acoustic-levitation | `doubao/skills/design-acoustic-levitation` | 其他 | design-acoustic-levitation | 3 | Design an acoustic levitation system that uses standing waves to trap and suspend small objects at pressure nodes. Covers ultrasonic transducer selection, standing wave formation between a transducer and reflector, no... |
| design-guideline-specialist | `doubao/skills/design-guideline-specialist` | 文档/表格/PPT | design-guideline-specialist | 5 | 先收集并解析用户提供的品牌 Logo 与设计规范，形成可执行规则并向用户确认；确认后再收集待审资产，对本地文件、文件夹、图片、文档、飞书文档/知识库和多维表格附件进行品牌合规审计。用户要求检查 Logo、品牌名、色彩、字体、排版、品牌物料或视觉设计是否符合规范时使用。 |
| dfm | `doubao/skills/dfm` | 其他 | dfm | 8 | Design-for-manufacturing review of a part for sheet metal, CNC machining, or injection molding - bends, reliefs and flat patterns; machining access, internal corners, deep features and setups; draft, undercuts and pro... |
| dft | `doubao/skills/dft` | 设计可视化 | dft | 4 | 可测试性设计，涵盖扫描架构规划、扫描链插入、ATPG 测试向量生成、嵌入式存储器的 MBIST，以及 JTAG 边界扫描。当需要制定 DFT 策略、插入扫描链、生成测试向量，或验证芯片在制造阶段能否接受测试时使用。 |
| dispute-analysis-legal-drafting | `doubao/skills/dispute-analysis-legal-drafting` | 法务/合规 | dispute-analysis-legal-drafting | 4 | 基于已提供事实和已核验法律材料开展争议分析，并起草可复核的法律备忘录、函件和诉讼文书草稿。 Use when the user needs 争议分析与法律文书起草; route out when a hard boundary applies. |
| docker-env-troubleshooting | `doubao/skills/docker-env-troubleshooting` | 其他 | docker-env-troubleshooting | 2 | 用于 Docker Desktop、dockerd、镜像、容器、端口、挂载或配置加载出现明确报错或异常，且用户能提供日志、截图或命令输出的场景。不用于 Kubernetes 集群治理或无 Docker 证据的一般网络故障。 |
| domain-consistent-translation | `doubao/skills/domain-consistent-translation` | 其他 | domain-consistent-translation | 1 | Use when the user requests professional translation, bidirectional translation, business communication translation, technical document/manual translation, attachment or image translation, terminology unification, styl... |
| doubao-academic-evaluator | `doubao/skills/doubao-academic-evaluator` | 研究/调研 | doubao-academic-evaluator | 8 | 用资深审稿人和导师的眼光，对科研工作做"只看不改"的诊断。两类任务：一是评判研究想法值不值得做（打分、查新颖性、判可行性）；二是论文评审，给文章成稿挑硬伤、判断能不能投。只负责找问题、下结论、给修改方向，不替你写正文、不替你画图。要动手写作、搭结构、润色语言，请用姊妹技能 doubao-academic-polish。触发于"帮我看看这个想法""值不值得做""投稿前帮我审一遍""能不能投"。 |
| doubao-academic-polish | `doubao/skills/doubao-academic-polish` | 设计可视化 | doubao-academic-polish | 70 | 学术论文正文写作、结构设计与语言润色总入口。完整起草、续写、扩写、补写或实质性修订各学科的中英文论文正文时，进入paper-write-zh或paper-write-en；只做提纲、结构诊断或重排方案时，进入paper-shape结构模式；只做忠实润色或不新增研究内容的中译英时，进入paper-shape润色模式。研究评价转/doubao-academic-evaluator；独立系统性文献调研转/doubao-literatur... |
| doubao-academic-researcher | `doubao/skills/doubao-academic-researcher` | 研究/调研 | doubao-academic-researcher | 133 | 通用学术文献调研Skill，面向研究者、学生和论文写作者在未锁定具体论文题目前摸清某学术方向、概念、机制、热点前沿、学术史或选题依据。执行系统检索、引用真实性核验、证据分级、主题聚类、交叉综合、争议与空白识别，产出结论先行、引用可追溯的结构化调研结果。触发于用户要求调研某方向、梳理研究现状或related work、查看最新进展、梳理热点前沿或学术史、找文献支撑、做选题依据、解释某概念或机制。只做文献调研与证据支撑，不产出摘要引言... |
| doubao-announcement-analysis | `doubao/skills/doubao-announcement-analysis` | 其他 | doubao-announcement-analysis | 3 | 解读上市公司公告，说明披露事项有何变化、如何影响公司。适用于公告快评、方案比较、进展梳理和一段时间内的公告监控摘要；不用于交易执行、纯行情查询或文件格式转换。 |
| doubao-answer-with-medical-evidence | `doubao/skills/doubao-answer-with-medical-evidence` | 研究/调研 | doubao-answer-with-medical-evidence | 9 | 健康问题循证咨询，患者或家属提出健康或医学问题时使用，患者提问优先使用本技能，适用于需要围绕相关症状、疾病、检查、用药、治疗或预后问题，结合医学文献进行回答的场景。该技能会使用循证医学的思路全面分析患者表现，并提供相关关怀支持。医生与医疗从业者的提问改用doubao-clinical-decision-support技能，其余医学文献专业场景改用 doubao-medical 系列技能。 |
| doubao-app-builder | `doubao/skills/doubao-app-builder` | 营销/内容运营 | doubao-app-builder | 14 | 统一处理全栈网页应用开发，包括数据库功能、后端服务、API、多角色权限、构建运行和发布部署（单页html禁止使用这个skill）。也支持基于已有应用新增需求、调整页面、修复 Bug、分析源码、排查运行错误和查询运营或发布状态。当用户明确点名「妙搭」时必须使用，未点名「妙搭」时按上述条件判断 |
| doubao-biomedical-data-query | `doubao/skills/doubao-biomedical-data-query` | 研究/调研 | doubao-biomedical-data-query | 12 | 生物医学专业人员查询或核对具体生物医学公开记录时使用，包括基因、蛋白、疾病与表型的名称、标识、表达和遗传关联；变异的规范命名、临床注释、肿瘤证据及人群频率；蛋白结构域与复合体、通路、相互作用、药物靶点和基因集富集；单篇文献、临床试验及科研项目；药物基因组学、美国药品说明书与编码、FDA 监管及不良事件记录、中国药品批准、医疗器械注册/备案和中文说明书。系统文献调研或综述改用 doubao-medical-literature-se... |
| doubao-book-writer | `doubao/skills/doubao-book-writer` | 其他 | doubao-book-writer | 72 | 豆包办公里的非虚构长文档工作台。用于手册、白皮书、报告、培训材料、人物口述、家谱、资料型书稿等长文档的新建、续写、组装、改写、扩写、精修、去AI味、质检和交付。不用于小说、网文、剧本、诗歌、世界观设定、角色剧情创作、短问答、翻译或代码任务。 |
| doubao-brand-design | `doubao/skills/doubao-brand-design` | 设计可视化 | doubao-brand-design | 189 | 用于 Logo、字标、IP 角色、包装、品牌应用及 VI 系统的创建、编辑与延展。支持母版身份保护、标志变体、色彩字体规范及应用物料设计，按需交付图片或可编辑 HTML，包含澄清、design-cli 与品牌一致性校验。 |
| doubao-clinical-decision-support | `doubao/skills/doubao-clinical-decision-support` | 研究/调研 | doubao-clinical-decision-support | 14 | 循证医学临床辅助决策 Skill。用户需要分析临床问题，解释临床表现，提供循证医学判断时使用，用于针对临床问题，结合病例资料，查阅指南和文献等循证依据，进行科学回答与诊疗决策，进行诊断鉴别、检查路径、用药安全、治疗比较、预后和风险分析，或需要基于病例情况整理生成病历、入院记录、住院病程和会诊记录等文书。医学文献检索调研改用 doubao-medical-literature-search，单纯报告解读改用 doubao-medic... |
| doubao-clinical-medication-assistant | `doubao/skills/doubao-clinical-medication-assistant` | 研究/调研 | doubao-clinical-medication-assistant | 17 | 医生或药师围绕药品进行提问，需要查询药品信息、医保编码，或进行剂量计算、相互作用评估、处方审核点评、医保用药审核时使用本技能，不适用于患者自身用药咨询。综合的诊疗决策改用 doubao-clinical-decision-support；药学论文检索改用 doubao-medical-literature-search；患者提问的用药问题改用 doubao-answer-with-medical-evidence。 |
| doubao-clinical-summary-briefing | `doubao/skills/doubao-clinical-summary-briefing` | 设计可视化 | doubao-clinical-summary-briefing | 9 | 医护人员与医学生需要整理生成病历分析总结、临床案例报告、护理总结、工作总结、教学查房等汇报PPT或总结文档，以及医学教师需要完整医学教案、课程教学设计或病例教学准备材料时使用。常规临床诊疗决策用 doubao-clinical-decision-support；仅需主题文献调研与文献汇报用 doubao-medical-literature-search。 |
| doubao-clinical-trial-design-and-amendment | `doubao/skills/doubao-clinical-trial-design-and-amendment` | 设计可视化 | doubao-clinical-trial-design-and-amendment | 190 | 基于可追溯证据起草、修订或审查药物及疫苗临床试验方案、摘要、统计与执行配套文书，核对资料覆盖、版本适用性、设计逻辑和文书一致性；明确要求临床前或药学实验设计时另分支。不用于一般科普、市场报告、机构制度或个体诊疗。 |
| doubao-code-video | `doubao/skills/doubao-code-video` | 设计可视化 | doubao-code-video | 297 | 适用于用代码生成知识科普、产品介绍、操作教学、数据图解、专业演示、创意广告、故事短片及音乐影像等视频。以代码实现二维/三维画面、文字图表动画、镜头运动和转场，可结合文档、数据、图片、音频及三维素材，完成内容策划、视觉设计、旁白配乐、字幕同步与渲染。 |
| doubao-coding-analyze-codebase | `doubao/skills/doubao-coding-analyze-codebase` | 设计可视化 | doubao-coding-analyze-codebase | 6 | 通过只读调查建立可核验的代码库心智模型，回答入口与调用链、数据流、状态变化、运行时装配、外部副作用和模块责任。用于仓库导览、流程追踪、影响分析、实现定位和架构理解。不用于根因诊断、代码审查、未来方案设计或性能优化。组合任务只闭合“现状如何”的部分。 |
| doubao-coding-design-solution | `doubao/skills/doubao-coding-design-solution` | 设计可视化 | doubao-coding-design-solution | 3 | 为现有代码库设计可实施、可验证、可迁移、可恢复的软件方案。适用于功能或架构方案、接口或数据变更、跨模块责任、可靠性机制、技术路线比较、迁移、灰度或回滚；不适用于直接编码、纯代码解读或主要依赖 benchmark/profile 的性能分析。 |
| doubao-coding-develop-backend-features | `doubao/skills/doubao-coding-develop-backend-features` | 设计可视化 | doubao-coding-develop-backend-features | 3 | 在既有代码库中实现已确认的新增服务端行为，或有意改变调用方可观察的既有行为，并交付可运行代码。已有故障或回归改用 Bugfix；关键契约或方案未决时先做设计；纯审查、性能专项、补测试或无行为变化的重构不使用。 |
| doubao-coding-develop-frontend-features | `doubao/skills/doubao-coding-develop-frontend-features` | 设计可视化 | doubao-coding-develop-frontend-features | 3 | 在既有前端代码库中实现新增或有意改变的用户可见页面、组件、交互、数据接入或样式，并交付可运行界面。已有行为异常改用 Bugfix；关键产品或架构选择未决时先做设计；纯审查、解释、补测试或无行为变化的重构不使用。 |
| doubao-coding-develop-unit-tests | `doubao/skills/doubao-coding-develop-unit-tests` | 代码开发 | doubao-coding-develop-unit-tests | 14 | 当用户要求编写、补充、修复或运行单元测试，进行 TDD、为缺陷添加回归测试，或提升指定代码的单元测试覆盖率时使用。适用于函数、方法、类、组件、模块、包或代码变更；不用于端到端测试、完整集成测试、性能测试、仅做代码审查，或仅定位既有产品故障。 |
| doubao-coding-diagnose-and-fix-bugs | `doubao/skills/doubao-coding-diagnose-and-fix-bugs` | 设计可视化 | doubao-coding-diagnose-and-fix-bugs | 3 | 在已有代码出现报错、崩溃、错误结果、测试或构建失败、回归、环境差异或间歇故障时定位根因，并在用户要求修复时实施原因级补丁。新增需求或有意改变既有预期改用功能开发；正确预期尚未确定时先澄清或设计；纯审查、无故障重构、单纯补测试、无回归基线的性能优化或纯运维操作不使用。 |
| doubao-coding-optimize-performance | `doubao/skills/doubao-coding-optimize-performance` | 设计可视化 | doubao-coding-optimize-performance | 8 | 当任务的裁决标准是可测量的性能指标（延迟、吞吐、CPU、内存、I/O、竞争、启动时间、扩展性）时使用：解释 profile/benchmark、建立可重复基线、定位瓶颈机制、验证单变量优化、建立性能回归守卫。用户问为什么慢、能否更快、内存为何增长、优化是否有效、如何 profile 或压测时触发。不用于普通功能调试、无测量的一般方案设计或代码审查；组合任务只处理性能子问题。 |
| doubao-coding-review-code | `doubao/skills/doubao-coding-review-code` | 设计可视化 | doubao-coding-review-code | 4 | 审查 MR/PR、分支、commit 范围、本地改动或独立 diff，报告本次变更新引入、激活或明显放大且当前可触发、证据闭合的代码缺陷。用于 Code Review、代码审查、CR；不用于设计评审或直接实现修复。 |
| doubao-compliance-assessment-public | `doubao/skills/doubao-compliance-assessment-public` | 法务/合规 | doubao-compliance-assessment-public | 28 | 基于公开法律来源开展交互式合规评估并生成可审阅报告。用户要求评估业务法律风险、审阅 PRD、判断监管红线或生成合规报告时使用。 |
| doubao-contract-amendment | `doubao/skills/doubao-contract-amendment` | 协作/办公 | doubao-contract-amendment | 2 | 用于在已签原协议基础上，依据用户提供的新情况起草补充协议、变更协议或终止协议。先重建主体、标的、资金、条件、时间和文件构成的整体法律状态，再在用户明确授权范围内成文。仅处理既有协议的派生修改；不用于全新合同起草、既有合同风险审查、一般法律咨询或纯 Word 排版与纯文件处理，纯文档编辑改用 lark-doc。 |
| doubao-contract-drafting | `doubao/skills/doubao-contract-drafting` | 法务/合规 | doubao-contract-drafting | 24 | 直接起草中国大陆商业合同并生成无批注、无颜色、中文字体正确的可编辑 Word 文件。适用于采购、服务、营销、工程施工、软件许可、SaaS、委托开发、联合研发、知识产权、租赁、数据处理和保密等场景；读取题干及附件后完成交易信息拆解、风险识别、起草方标准条款与默认商业参数填充、合同生成与交付校验。涉及跨境交易、境外法域或境外争议解决安排时，需升级并要求复核。 |
| doubao-contract-reviewer | `doubao/skills/doubao-contract-reviewer` | 文档/表格/PPT | doubao-contract-reviewer | 35 | 专业审查合同并逐条批注。上传 .doc/.docx → 输出带 Track Changes + 批注的修订版 Word（.docx）。触发：合同审查/审核/审阅/看合同/帮我看看这份合同/合同风险/合同有没有问题/这份合同能签吗/合同把关/review contract/legal review；上传合同文件要求查问题也触发。 |
| doubao-copyright-compliance | `doubao/skills/doubao-copyright-compliance` | 法务/合规 | doubao-copyright-compliance | 5 | 开展互联网产品、内容、素材、二创、UGC 平台、AIGC、IP 联名、素材采购、商标、肖像、声音、技术措施和开源软件相关的版权及知识产权合规评估。适用于上线前审查、PRD 或业务方案评估、授权链核查、平台责任分析、投诉机制审查、风险分级、整改建议和正式评估报告；根据具体功能识别相关主体及其法律角色，检索并核验适用的基础法律法规，同时结合官方公开来源补充近期新规、部门规章、国家及行业标准、典型案例和行政处罚信息。 |
| doubao-creative-design | `doubao/skills/doubao-creative-design` | 设计可视化 | doubao-creative-design | 169 | 用于简单的图片生成、编辑及商业、品牌、社媒、电商与知识的视觉创作，支持复刻、系列延展、多比例适配；覆盖海报、长图、详情页、画册、故事图像创作、简历、科普说明、Logo、VI、IP、包装和品牌应用物料。 |
| doubao-creative-drama | `doubao/skills/doubao-creative-drama` | 投资银行/私募 | doubao-creative-drama | 30 | 完整制作短剧、微电影、剧情短片、动画短片、动态漫、剧情视频和长篇剧本。用户明确需要角色驱动、冲突因果、剧情弧线、角色与道具资产、分段视频、抽帧连续性和成片交付时调用。当用户提出短剧、动画短片、微电影、短片、电影、剧情视频、AI视频、影视化短片、动态漫、宣传片、预告片等影视剧制作需求，或包含"做个短剧"、"拍个微电影"、"弄个动画短片"、"做个长视频"、"宣传片"等表达时调用。只有宣传片、预告片或广告片被明确要求做成完整剧情链、角色... |
| doubao-creative-video | `doubao/skills/doubao-creative-video` | 营销/内容运营 | doubao-creative-video | 30 | 当用户需要通用视频生成、视频创作、视频提示词规划或文生/图生视频时使用，包括创意视频、长视频规划、产品广告、商品广告、UGC 口播/带货/信息流视频、品牌 TVC、企业宣传片、商务视频、品牌形象片、产品功能介绍、知识讲解/科普/操作教程视频、门店服务/文旅推广视频、带旁白视频，以及带参考素材的视频生成。只有用户明确提出短剧、微电影、剧情短片、影视短片、动画短片、动态漫、分集剧情、长篇剧本或等价剧情影视制作场景时，才应调用 doub... |
| doubao-critical-reading-companion | `doubao/skills/doubao-critical-reading-companion` | 其他 | doubao-critical-reading-companion | 5 | 深度解读文章，把新闻、长评或宣传文案等非学术公共文本转成便于理解、可追溯的阅读地图；用于重建论证链、评价证据与推理、识别隐藏前提、补充替代解释、核查关键事实，并输出可追溯的阅读地图。适用于可信度判断、论证拆解、宣传分析、作者自检和行动决策。 |
| doubao-cron-scheduler | `doubao/skills/doubao-cron-scheduler` | 通用工具/平台 | doubao-cron-scheduler | 1 | 创建、查看、更新或删除定时任务，包括一次性提醒、周期任务、复杂日历规则、后台监控和多轮编辑。用于用户要求提醒、持续关注、按小时/日/周/月/年运行或管理已有任务。 |
| doubao-cross-border-growth-content | `doubao/skills/doubao-cross-border-growth-content` | 营销/内容运营 | doubao-cross-border-growth-content | 16 | 依托实证依据开展跨境电商内容运营，覆盖短视频与直播脚本、用户原创内容（UGC）或达人创作简报、多语言字幕、本地化内容切入点、图文 / 视频创作简报、内容排期表、引流钩子矩阵、创意测试、Spark 或达人内容复用以及制作交接。 |
| doubao-customer-service | `doubao/skills/doubao-customer-service` | 营销/内容运营 | doubao-customer-service | 17 | 面向电商商家及客服团队，生成在线文字客服的可执行处理方案和正式交付文档。适用于客户回复、售前咨询、催发货、物流履约、退换货、质量问题、补偿争议、差评投诉、私聊舆情询问、聊天截图分析、客服标准流程、权限矩阵、升级规则和自动客服配置。不适用于消费者个人购物咨询或维权建议，也不适用于电话客服、线下接待、媒体公关、客服培训质检、真实系统操作或法律责任最终认定。 |
| doubao-daily-stock | `doubao/skills/doubao-daily-stock` | 金融研究 | doubao-daily-stock | 8 | 用于单一上市股票或二级市场公司的当日/近期个股日报，解释涨跌和异动原因，梳理行情、资金流、新闻公告、板块联动、技术面、预期与风险。适用于“某股今天为什么涨跌”“做个日报”“近期表现”“资金面和消息面”等问题；默认生成自包含投行风格 HTML 完整报告，并在对话框只给核心总结和 HTML 文件；不用于长期商业模式/护城河、财报业绩、行业/板块、多股主题、一级市场或大盘事件解读。 |
| doubao-data-analysis | `doubao/skills/doubao-data-analysis` | 数据分析 | doubao-data-analysis | 15 | 结构化业务数据分析：附件读取与口径核验、定向筛选、规则/阈值判定、指标异动归因、漏斗/留存/实验分析、经营复盘及可审计报告。当用户提供 Excel、CSV、PDF、图片或多份业务材料，要求查数、判异常、解释变化、比较方案或形成行动建议时使用。Use for evidence-grounded analysis of structured business data, including filtering, rule checks... |
| doubao-desktop-pet-builder | `doubao/skills/doubao-desktop-pet-builder` | 其他 | doubao-desktop-pet-builder | 125 | 创建、生成、修复桌面宠物。适用于“把一张图片/照片/角色图变成桌面宠物”“基于文字描述生成桌宠”“修复已有桌宠”等请求；支持单图、完整动作素材、文字描述和已有宠物工程。普通网页/H5、小程序、仅做 IP/吉祥物/头像/动作图集且不需要桌面应用时不要触发。 |
| doubao-dpa-drafter | `doubao/skills/doubao-dpa-drafter` | 法务/合规 | doubao-dpa-drafter | 15 | DPA数据处理协议专业起草；当用户需要起草数据处理协议、DPA协议、数据委托处理协议、数据共同处理协议或数据对外提供协议时使用。仅做数据合规类协议起草，通用商务合同或非数据类合同请改用对应 skill |
| doubao-earnings-analysis | `doubao/skills/doubao-earnings-analysis` | 金融研究 | doubao-earnings-analysis | 16 | 解读A股、港股、美股及中概股公司某个报告期的财报与业绩，解释收入、利润、毛利率、费用和现金流变化，以及超出或低于预期的原因，区分一次性因素与持续经营变化。适合整份财报解读、具体指标归因，以及基于财报的业绩达标倒推和现金流情景测算；不用于纯股价播报、买卖评级、自定目标价或非财报新闻点评。 |
| doubao-ecommerce-compliance-tax-logistics | `doubao/skills/doubao-ecommerce-compliance-tax-logistics` | 营销/内容运营 | doubao-ecommerce-compliance-tax-logistics | 12 | Cross-border ecommerce compliance, tax, IP, customs, tariff, HS code, fulfillment, warehousing, China import, and clearance workflow for marketplace and independent-store sellers. Use when the user asks whether a prod... |
| doubao-ecommerce-design | `doubao/skills/doubao-ecommerce-design` | 设计可视化 | doubao-ecommerce-design | 155 | 用于电商主图、商品视觉、促销图、Banner 和商品详情页（长图、分屏、A+）的创建、编辑与复刻。支持商品身份保留、卖点与逐屏规划、多尺寸延展，以及完整图片或可编辑 HTML 交付，包含澄清、素材管理、design-cli 与交付校验。 |
| doubao-ecommerce-proposal | `doubao/skills/doubao-ecommerce-proposal` | 营销/内容运营 | doubao-ecommerce-proposal | 5 | 面向电商商家、品牌和店铺运营团队的活动策划技能。用于生成、改写、优化完整电商活动策划方案，并默认交付一份已经本地落地、可用浏览器打开验证的 HTML 网页版方案。覆盖淘宝/天猫、抖音电商、京东、得物、拼多多、小红书、Amazon、TikTok Shop、Shopee、Lazada、eBay、Shopify/独立站等平台的节点大促、店铺活动、平台活动、直播间活动、品类活动、品牌日、上新、清仓、会员复购、内容种草到成交、站内外联动与跨... |
| doubao-enterprise-search | `doubao/skills/doubao-enterprise-search` | 协作/办公 | doubao-enterprise-search | 5 | 查询公司制度流程、企业内部资料及协作信息，定位具体会议、消息或文档，或总结一段时间的工作内容、项目进展时，必须先完整读取本 Skill，再按正文判断检索路径和调用要求。具体场景包括：问题明确或高度可能依赖内部口径、系统、业务背景、历史讨论、制度流程、员工权益、差旅报销、内部产品、客户、业务数据及非飞书通讯录 ID/UID/账号/标识；群聊、日程及人员相关信息的复盘，提炼结论、待办、风险或反馈；结合公司、团队、项目、业务或协作背景进... |
| doubao-equity-research | `doubao/skills/doubao-equity-research` | 金融研究 | doubao-equity-research | 39 | 面向 A 股、港股、美股及其他上市证券的专业股票研究与HTML 报告交付，覆盖基本面、财报前瞻与解读、盈利模型更新、市场预期、估值、股价与事件、催化剂与风险、同业比较、股票筛选、论点跟踪、组合风险、市场复盘及跨上市地相对价值。单家标的基本面请优先使用doubao-public-company-analysis；估值建模请调用 doubao‑finance‑model‑builder。 |
| doubao-explainer-video | `doubao/skills/doubao-explainer-video` | 其他 | doubao-explainer-video | 296 | 用代码制作讲解、产品、角色或风格化动画视频，按视觉任务选择六条渲染路线；内含可复用流场、水墨、对象行为及三维场景/运镜效果。讲解固定豆包音色并默认同步字幕，展示默认配乐。交付视频或可编辑视频工程，不用于交互网页、一般网站、仅文案、静态图文、普通剪辑或指定生成式视频模型。 |
| doubao-finance-model-builder | `doubao/skills/doubao-finance-model-builder` | 金融研究 | doubao-finance-model-builder | 6 | 根据A股、港股、美股上市公司的财务数据，或用户给定的经营与收购假设，搭建或倒算三表预测、预算、DCF、反向DCF、LBO及可比公司估值模型。适合测算企业价值与回报、反解达标所需的增长率或收购价，以及组合建模；不用于仅解读财报、查询行情、解释术语、自动下单或文档排版。 |
| doubao-finance-sector | `doubao/skills/doubao-finance-sector` | 金融研究 | doubao-finance-sector | 14 | 分析股票市场板块的识别、异动归因、热度、阶段、内部结构、主线、产业传导、持续性与历史复盘；当问题需要有截止边界的行情证据链、可比计算、情景或可复现文件时使用。 |
| doubao-game-designer | `doubao/skills/doubao-game-designer` | 设计可视化 | doubao-game-designer | 74 | 把游戏创意、参考作品、现有方案、配置或试玩证据转化为玩法成立、规则闭合、数值可复算且能进入制作的 GDD、玩法方案与系统规格；需要验证关键玩法时，联合前端或开发能力交付可直接运行的 HTML 游戏 Demo。用于核心循环、战斗、成长、经济、关卡、引导、平衡、活动、版本设计、方案评审与修订，以及按需追加的立项、发行、商业和制作内容。 |
| doubao-headlines-calendar | `doubao/skills/doubao-headlines-calendar` | 营销/内容运营 | doubao-headlines-calendar | 8 | 跨平台内容生成、改写、评估和A/B测试标题，并结合账号定位、受众、产能和节点规划可执行的周度或月度内容选题日历。用于爆款标题、多平台标题适配、标题优化、标题拆解、A/B标题、周选题、月度排期、栏目规划、热点日历和新媒体内容策划；不用于直接写完整文章、小说、脚本、PPT或其他成品。能力范围外或多意图任务先说明边界并提供可转化、分模块交付方案。总标题数不超过30个。短任务直接对话输出即可，长日历或需要分享时才建飞书文档。 |
| doubao-healthcare-verification | `doubao/skills/doubao-healthcare-verification` | 其他 | doubao-healthcare-verification | 1 | 提供豆包医护专项计划的认证入口。用于用户说“我要参加医护认证”，询问如何完成豆包医护身份认证、从哪里参与，或如何通过认证领取医疗体验会员时使用。 |
| doubao-human-signal | `doubao/skills/doubao-human-signal` | 其他 | doubao-human-signal | 13 | 去除或避免文本中的 AI 味。用于用户强制调用本 Skill，或写作/改写时提到“不要有 AI 味”“不要太假”“真情实感”“有人感”，或对已有文本/上一轮输出反馈“太像 AI”“太空泛”“太模板”“太官方”“不像我说的”等场景。 |
| doubao-identity | `doubao/skills/doubao-identity` | 法务/合规 | doubao-identity | 6 | 当用户询问豆包工作、豆包专业版、豆包会员与付费服务（包含权益、充值、退款、发票、订阅、连续包月/包年比较、学生优惠、录音转写、创作额度等）、平台规则与隐私安全（使用条款、隐私政策、内容安全、客服投诉、聊天记录存储/删除/恢复、数据是否用于训练、个人数据、定位、IP）、记忆功能（用途、可记录内容、查询/删除/清空、开关及生效规则）或记忆认知（为什么记得、知道、忘记、记错个人信息）、产品功能问题（比如定时任务为什么不准时）时，必须先调... |
| doubao-image-remake | `doubao/skills/doubao-image-remake` | 其他 | doubao-image-remake | 13 | 用户明确要求“做同款、复刻这张、照着做、仿这个、按这张的风格/版式/构图生成、换成我的产品/人物/文案、照这个妆容/发型/造型给我做（仿妆）”时使用。以静态参考图为目标效果，迁移其构图、版式、配色机制、字体层级、图文关系或美术手法，重建为新主体、新文案、新配色或新主题图片。只把图当身份/产品素材、普通修图、自由生成或图片分析时不使用。 |
| doubao-industry-analysis | `doubao/skills/doubao-industry-analysis` | 金融研究 | doubao-industry-analysis | 14 | 研究一个行业或赛道的中长期基本面：测算市场空间，分析产业链利润分配、竞争格局、政策与技术驱动、景气周期、盈利质量及商业化路径。适用于行业专项问题和完整深度研究；不用于当日板块涨跌、单家公司研究、宏观事件点评或财报解读。 |
| doubao-interpretation | `doubao/skills/doubao-interpretation` | 文档/表格/PPT | doubao-interpretation | 1 | AI 同传（同声传译）：用户要现在开同传，或要把现场、通话里正在说的话实时翻译时使用；问用法、翻译已有文字、录音转写或会议纪要、闲聊都不开启。也用于查看同传记录与纪要、处理结束与设置类问题。 |
| doubao-journal-format | `doubao/skills/doubao-journal-format` | 文档/表格/PPT | doubao-journal-format | 14 | 用于对学术论文类 Word/DOCX 文档进行期刊、学校、会议或课程要求的格式排版与修复。当用户需要把论文原稿套用.docx 模板或明确格式规则、或提到论文排版、期刊投稿格式、学位论文格式、会议论文模板、时使用；如果同一请求同时包含论文 Word 排版和任何非排版任务，必须先停止并询问用户选择“只做格式排版”还是“作为复合任务拆分处理”，在用户明确选择前不得执行排版。不用于论文写作、润色、降重、翻译、代写、文献检索、补引用、验证引... |
| doubao-lesson-adaptation | `doubao/skills/doubao-lesson-adaptation` | 教育/考试 | doubao-lesson-adaptation | 4 | Use when a teacher requests 二次备课、旧课件或教案修改、针对不同班级学情调整材料、结合当前教学进度和教研重点改课、仅润色已有教学文件，或只要修改建议。也适用于学情分析后的定向修订。没有原成品的新建任务由 doubao-teaching-materials 承接；成绩录入与学情统计由 doubao-xueqing-manager 承接。 |
| doubao-lesson-plan | `doubao/skills/doubao-lesson-plan` | 设计可视化 | doubao-lesson-plan | 487 | 老师需要从零编写教案、教学设计、课时教学方案，或把已确定的教学安排整理为教案文档时使用。负责教学目标、重难点、教学过程、师生活动与评价设计；只做课件PPT使用 doubao-teaching-materials，已有教案的修改使用 doubao-lesson-adaptation。 |
| doubao-listing-localization | `doubao/skills/doubao-listing-localization` | 营销/内容运营 | doubao-listing-localization | 10 | Cross-border ecommerce Listing and Product Optimization for Amazon, TEMU, Walmart Marketplace, TikTok Shop, Shopify, AliExpress, Etsy, Google Shopping, Shopee, Lazada, Ozon, and other marketplace or independent-store... |
| doubao-map-create | `doubao/skills/doubao-map-create` | 其他 | doubao-map-create | 142 | 生成交互地图；用户提出类似“绘制××”“展示××”“××地图”的地理需求时调用，支持地点、旅游、交通、热力图、人物/历史行程轨迹、区域图、复杂路线等场景；其他复杂且用地图展示更有益的地理需求也可调用。 |
| doubao-map-moa | `doubao/skills/doubao-map-moa` | 其他 | doubao-map-moa | 1 | 仅在用户要查位置、地点地址、路线、距离、耗时、过路费、交通方式比较、公交地铁换乘、导航或地图时读取；天气、空气质量、消费推荐、目的地推荐、旅游规划和打车不读。 |
| doubao-market-hotspot | `doubao/skills/doubao-market-hotspot` | 教育/考试 | doubao-market-hotspot | 15 | 分析宏观、政策、监管、地缘、供需、行业或公司具体事件对企业经营、行业格局及公开市场定价的影响。适用于核实事件进展与时间线、拆解商业与财务传导机制、比较受影响主体暴露度、结合市场基线判断预期反映程度及梳理后续可观测验证信号；不用于无明确事件驱动的上市公司完整基本面研究、批量选股或日常新闻摘要。 |
| doubao-marketing-hotspot | `doubao/skills/doubao-marketing-hotspot` | 设计可视化 | doubao-marketing-hotspot | 6 | 营销热点策略师。当用户主意图是营销热点研究、近期品牌/产品传播洞察或热点借势策略时使用，涵盖社会、社媒、行业与消费趋势分析，以及服务于借势判断的Campaign和口碑研究。先交付有证据的热点汇总、分析和策略指导，仅在明确要求策划时叠加可执行方案；默认以图文飞书文档/Lark Doc交付。不用于独立文案/标题/海报/视频、无热点关联的营销全案或政策解读等。 |
| doubao-marketing-material-review | `doubao/skills/doubao-marketing-material-review` | 金融研究 | doubao-marketing-material-review | 1 | 营销素材审核。当用户上传待审核的广告宣传语、营销海报、社交媒体推广文案、直播话术等营销素材时，从虚假宣传、夸大宣传、绝对化用语、比较广告、引证数据真实准确性、价格违规、有奖营销、知识产权、风险行业违规宣传（如金融、医疗、三品一械、教育等特殊监管行业）、数据对外披露、不当承诺或表达等维度开展全面审查与风险扫描，对违规点归类、逐条分析判断并直接给出修改建议。当用户提到"营销素材审核""广告文案合规审查""宣传语合规""看看这段宣传/文... |
| doubao-marketing-plan | `doubao/skills/doubao-marketing-plan` | 营销/内容运营 | doubao-marketing-plan | 5 | 首席营销策划官。用于生成、改写、优化并默认以飞书文档/Lark Doc 交付，以首席营销策划官的全域营销能力，把用户模糊的业务诉求转化为资深操盘手会交付的实战级方案。 |
| doubao-medical-education-communication | `doubao/skills/doubao-medical-education-communication` | 设计可视化 | doubao-medical-education-communication | 11 | 医疗工作者撰写或审核医学科普文章、生成新媒体科普图文素材，辅助进行患者沟通和教育时使用。支持医学热点选题、各平台文案、海报、口播稿和宣讲PPT生成。需要具体病例诊疗决策时改用 doubao-clinical-decision-support；以文献调研为最终目的时改用 doubao-medical-literature-search。 |
| doubao-medical-insurance-assistant | `doubao/skills/doubao-medical-insurance-assistant` | 医疗 | doubao-medical-insurance-assistant | 15 | 查询中国医保公开政策与数据时使用，包括查询医保药品目录/编码、限定支付条款、地方待遇政策、异地就医规则或相关的公开采购信息。患者或家属的个体用药咨询改用 doubao-answer-with-medical-evidence；医生药师的用药评估或处方审核改用 doubao-clinical-medication-assistant；医生的专业诊疗决策改用 doubao-clinical-decision-support。 |
| doubao-medical-literature-interpretation | `doubao/skills/doubao-medical-literature-interpretation` | 文档/表格/PPT | doubao-medical-literature-interpretation | 7 | 医学文献解读 Skill。用户上传或提供医学论文、指南等资料的片段、网页链接、DOI、aka 文件链接、PDF、表格或图片，并要求解读、总结、分析、问答或对比时使用；先阅读内容并判断是否属于医学文献。面向医学领域文献资料，对已给定的一篇或一组医学论文、指南的 PDF、网页、摘要、段落、表格或图片进行总结、问答、逐篇解读、横向比较及方法学评价。需主动检索或扩展文献时改用 doubao-medical-literature-searc... |
| doubao-medical-literature-monitoring | `doubao/skills/doubao-medical-literature-monitoring` | 研究/调研 | doubao-medical-literature-monitoring | 10 | 医学进展跟踪，查询医学最新研究进展或需跟踪订阅医学领域进展时使用，用于开放式探索医学领域近期的最新进展。当用户提出“查询最新进展、订阅监控进展更新”等需求时，调用该技能跟踪相关医学主题的研究、预印本、指南/共识、监管、临床试验、会议和专业资讯进展，普通医学文献调研、综述或课题调研请用doubao-medical-literature-search 技能；基于具体患者或明确临床问题的诊疗分析请用doubao-clinical-dec... |
| doubao-medical-literature-search | `doubao/skills/doubao-medical-literature-search` | 研究/调研 | doubao-medical-literature-search | 13 | 医学文献检索分析 Skill。用户需要查找临床指南、论文研究，或要求检索主流医学数据库时使用，满足文献检索、领域综述、选题分析、考试学习、方法调研等医学文献场景需求。用于查找指南、共识和研究，或围绕医学主题、疾病、药物、干预及课题开展文献综述与课题论证，或用于协助撰写综述调研类论文。具体病例决策改用 doubao-clinical-decision-support，其他医学文献分析场景使用 doubao-medical 系列。 |
| doubao-medical-literature-translation | `doubao/skills/doubao-medical-literature-translation` | 文档/表格/PPT | doubao-medical-literature-translation | 9 | 医学文献翻译 Skill，面向医学领域文献资料翻译。用于英译中或中译英，覆盖论文、摘要、指南、临床试验、药品资料等医学文献的翻译需求；支持文本片段、指定章节、网页、PDF、飞书文件、文章全文的翻译，中译英只在不改变原意下使用常见医学学术表达。全文翻译默认创建飞书文档提供翻译结果，论文片段、短论文使用 quick answer 模式翻译后直接回答。仅做来源内语言转换，检索或综合多篇证据用医学文献检索技能，具体病例诊疗用临床诊疗与循证... |
| doubao-medical-protocol-design | `doubao/skills/doubao-medical-protocol-design` | 设计可视化 | doubao-medical-protocol-design | 35 | 医学科研助手。医护人员和研究者需要选题论证、科研基金申报辅导与申请材料修改、科研问题咨询、研究大纲、研究方案与实验设计、开题或立项等科研报告，以及医学论文撰写、按大纲成稿、参考范文结构写作、润色、修改、论文审稿、审稿意见回复、专利点挖掘、技术交底和专利草稿撰写修改时使用，按任务提供研究方法与文献支持，生成规范文档。仅需查找和梳理文献时使用 doubao-medical-literature-search；具体患者的诊疗决策使用 d... |
| doubao-medical-report | `doubao/skills/doubao-medical-report` | 文档/表格/PPT | doubao-medical-report | 43 | 必须在用户需要医学报告解读时使用。包括：用户上传体检报告、检验报告、检查单、化验单、血常规/尿常规/生化/肝肾功能/血脂血糖等检验检查图片、照片、截图、PDF、文档、表格或文件；用户只发报告图片/附件且没有文字说明；用户说“帮我看看”“看下这个报告”“这个结果正常吗”“有什么问题”“报告怎么解读”；用户表达体检报告解读、医院报告解读、影像/超声/CT/MRI/内镜/病理报告解读等需求。用于梳理报告内容，解释异常指标和检查发现，识别... |
| doubao-multiplatform-rewrite | `doubao/skills/doubao-multiplatform-rewrite` | 营销/内容运营 | doubao-multiplatform-rewrite | 12 | 基于用户提供的已有素材（母稿、文章、新闻稿、活动稿、产品稿、报告摘要、访谈素材、口播稿、散乱素材等），改写成可发布的多平台分发版本，标准场景为≥2个平台，有素材的单平台改写也可支持，覆盖微信公众号、短视频脚本、微博等平台。当用户提到"一稿多发""多平台分发""内容矩阵""跨平台改写""同一内容发多个平台""分发执行包"，或提供母稿并说"适合不同平台""不同平台都能发""平台化处理""适合平台传播""改成某平台版"时触发。不适用场景... |
| doubao-newmedia-writing | `doubao/skills/doubao-newmedia-writing` | 营销/内容运营 | doubao-newmedia-writing | 16 | 用于生成、改写、优化中文新媒体内容，覆盖微信公众号文章、3 分钟以内短视频分镜脚本，以及上述类型的复合创作方案。短任务直接对话输出即可，长内容或需要分享时才建飞书文档/Lark Doc。 |
| doubao-note-creator | `doubao/skills/doubao-note-creator` | 协作/办公 | doubao-note-creator | 17 | 本技能适用于一站式创作、改写和优化中文图文笔记方案，覆盖选题、标题、正文、话题标签、评论互动、封面与整组配图，并以飞书文档/Lark Doc 交付。 |
| doubao-novel-writing | `doubao/skills/doubao-novel-writing` | 营销/内容运营 | doubao-novel-writing | 10 | 用于网文小说创作、改写、续写、诊断、卖点包装、市场调查和编辑视角分析。当用户需要写或优化开篇、第一章、前三章、章节正文、大纲、设定、人设、CP、情节桥段、简介、导语、投稿文，或要求分析相似网文、研究题材市场、拆解公开作品、模拟网文编辑审稿、制定连载规划时使用。适用于女频、男频、短篇、长篇、爽文、甜宠、悬疑、玄幻、末世、无限流等网文任务。不用于范文批量入库、小说素材库维护、小红书运营或非小说类写作任务。 |
| doubao-oceanengine-adops-agent | `doubao/skills/doubao-oceanengine-adops-agent` | 营销/内容运营 | doubao-oceanengine-adops-agent | 5 | 字节UG自动化投放Agent 的巨量引擎只读盯盘与数据分析 Skill。适用于查询已授权账户报表、分析核心投放指标、识别长尾候选和诊断效果问题；使用官方 Remote MCP，只输出观察与建议，不创建、暂停、开启、删除或调整广告。 |
| doubao-official-doc | `doubao/skills/doubao-official-doc` | 研究/调研 | doubao-official-doc | 41 | 这是一个用于生成政企公文的专项 skill，任务是生成、改写和润色政企场景下的各类正式公文，输出符合机关公文语体和文种规则的正式文本。适用于中国各级党政机关对内对外发文场景，也适用于企业等各类法人主体和自然人主体面向公共部门撰写正式文件的场景。该 skill 不适用于非党政机关场景和非对公场景，包括但不限于企业内部业务管理文件、商业往来文电、市场和产业信息和研究报告、媒体文章、新媒体宣传稿、市场营销稿件，以及个人文学性创作、工作总... |
| doubao-paper-close-reading | `doubao/skills/doubao-paper-close-reading` | 研究/调研 | doubao-paper-close-reading | 2 | 用于用户提供一篇或少量学术论文后，进行专业深度精读，讲清研究问题、研究故事、方法或理论机制、关键证据、实验结果、可信边界、复现风险与研究启示，并生成高级 Markdown 报告。输出形式可选（对话直接输出或飞书文档），但深度精读的内容要求不变。用户要求"论文精读""深度解读""分析方法与实验""判断论文价值或局限"时使用。开放主题综述、单纯题录核验、论文代写或语言润色时不使用。 |
| doubao-patent-drafting | `doubao/skills/doubao-patent-drafting` | 法务/合规 | doubao-patent-drafting | 7 | 用户要求基于技术交底书撰写或修改中国发明、实用新型专利申请文件，或者审查已有权利要求书时使用。典型触发包括“专利撰写”“专利申请”“技术交底书”“权利要求”“说明书”“实用新型”“发明专利”。专利检索、FTO/侵权分析、无效宣告、审查意见答复、商标或著作权是相邻业务：用户只提这些时不适用本流程；与撰写需求混在一起提出时，撰写照常进行，但最终回复必须对其中每一项其他诉求逐一说明处理情况——漏掉任何一项，这次交付就是不完整的。 |
| doubao-pc-optimizer | `doubao/skills/doubao-pc-optimizer` | 通用工具/平台 | doubao-pc-optimizer | 10 | 用户需要清理磁盘垃圾、释放空间、处理电脑卡顿或开机慢、优化 Windows/macOS 性能、提升游戏帧率、生成安全清理脚本，或提到 C 盘满、磁盘空间不足、掉帧、运行慢时使用。 |
| doubao-personal-info-audit | `doubao/skills/doubao-personal-info-audit` | 设计可视化 | doubao-personal-info-audit | 69 | 开展中国个人信息保护合规审计、审计触发判断、证据登记与证明力评价、事实和不确定性分析、数据分类、处理活动盘点、法律角色和处理情形识别、适用规则检索、上下位法与配套规范衔接、26模块107子项评价、风险与整改设计，并生成可追溯的Word审计报告和Excel底稿。用于个人信息保护法、网络数据安全、App/SDK、敏感个人信息、未成年人、人脸识别、自动化决策、AI、委托共享、数据出境、监管检查准备及整改复核任务。 |
| doubao-pia-assistant | `doubao/skills/doubao-pia-assistant` | 法务/合规 | doubao-pia-assistant | 7 | 开展中国法域个人信息保护影响评估（PIA/DPIA）：判断处理活动是否触发或建议开展 PIA，基于业务材料生成精简、可复核的评估报告，将既有合规意见转为 PIA，或解释不开展 PIA 的风险。用户提到 PIA、DPIA、个人信息保护影响评估、个人信息安全影响评估、个保法第55条、GB/T 39335、敏感个人信息、自动化决策、委托处理、对外提供、公开个人信息、个人信息出境或高风险个人信息处理时使用。 |
| doubao-poster-design | `doubao/skills/doubao-poster-design` | 设计可视化 | doubao-poster-design | 132 | 用于活动、宣传、招聘、科普、榜单、人物简介、社媒封面、主视觉 KV、喜报、节庆海报及通知公告、邀请函的创建、编辑与复刻。海报上传参考图时用 image-edit 参考生成；普通单张默认完整生图，长图、套图或明确可编辑走 AI + Coding，参考图不触发代码路线。 |
| doubao-privacy-compliance | `doubao/skills/doubao-privacy-compliance` | 法务/合规 | doubao-privacy-compliance | 8 | 基于用户问题、业务材料和公开现行法源开展中国大陆数据与个人信息合规分析。用于评估个人信息处理、敏感个人信息、第三方共享与委托、SDK、自动化决策、算法、数据出境、个人信息保护影响评估、未成年人、生物识别、保存删除、数据安全事件等问题，并形成带来源、风险等级和上线建议的答复或评估报告。 |
| doubao-private-company | `doubao/skills/doubao-private-company` | 金融研究 | doubao-private-company | 40 | 评估一级市场、私募股权或创业项目的初步投资价值，基于项目材料和相关公开资料形成商业判断、重大风险与下一步核实建议。适用于项目初筛、管理层会前准备及聚焦问题核查；不替代完整尽调或正式投资决策。 |
| doubao-product-analysis | `doubao/skills/doubao-product-analysis` | 设计可视化 | doubao-product-analysis | 7 | 围绕具体产品、产品想法或存量方案，产出用于产品进入、定位、竞争策略、上市路径、能力建设与路线图决策的证据型分析报告。适用于“值不值得做或发布”“进入哪个细分”“目标用户和市场是否成立”“竞品为何这样设计”“该借鉴、差异化或放弃什么”“核心能力与 Roadmap 怎么定”“如何调整已有产品”等请求，也适用于将用户研究、市场信息、竞品实测、内部资料和业务约束整合为决策建议。支持 0→1、存量产品调整、竞品专项与组合分析；默认交付为可独... |
| doubao-product-content | `doubao/skills/doubao-product-content` | 营销/内容运营 | doubao-product-content | 21 | 面向电商商家、品牌和店铺运营者，生成或优化用于商品经营的标题、详情文案和商品页静态图片。 |
| doubao-product-manager | `doubao/skills/doubao-product-manager` | 文档/表格/PPT | doubao-product-manager | 15 | 将产品想法、用户反馈、研究数据、云文档、附件和已有方案转化为有依据的产品判断、策略、MVP、优先级、Roadmap、PRD、用户故事、验收标准或方案评审。任务涉及产品决策、需求取舍、存量产品修改、范围变更、上线复盘或产品文档交付时使用，即使用户没有说‘产品经理’；纯转写、翻译、校对、格式转换、资料摘要或已定方案的技术实现不由本 Skill 主导，除非仍需产品判断。用户提供链接、文件、截图、脑图、表格、评论或旧产物时，先读取真实内容。 |
| doubao-product-qa | `doubao/skills/doubao-product-qa` | 文档/表格/PPT | doubao-product-qa | 102 | 将 PRD、原型、网页、接口、代码、测试记录和多轮上下文转成可追踪的 QA 基线、风险用例、执行证据、Bug 与发布判断。适用于 Web/API/App/小程序测试、回归、热修复、测试方案、Bug 复核和 QA 收口。用户指定 Markdown、Office、豆包文档/表格/PPT 或飞书载体时严格服从；未指定时默认创建与内容匹配的豆包在线载体。纯开发实现、纯排版和无测试目标的数据分析不触发。 |
| doubao-product-selection | `doubao/skills/doubao-product-selection` | 营销/内容运营 | doubao-product-selection | 1 | 面向电商商家、卖家和经营团队的选品与品类机会分析技能。根据商家的预算、目标平台、货源优势，按“市场需求×竞争度×利润空间×季节性×复购率”五维打分，输出3-5个候选品类及切入建议。适用于新手商家不知道卖什么、老商家想拓新品类、想判断某个品是否值得进货的场景。 |
| doubao-public-company-analysis | `doubao/skills/doubao-public-company-analysis` | 金融研究 | doubao-public-company-analysis | 15 | 分析单一上市公司的商业模式、竞争地位、财务质量、估值与风险，形成可追溯、可复算的基本面判断。适用于公司速览、聚焦问题拆解、财务与现金流质量核验、隐含预期分析及单一公司深度研究；不用于多股批量筛选、市场热点事件传导、非上市项目评估或个人资产配置。 |
| doubao-questionnaire-designer | `doubao/skills/doubao-questionnaire-designer` | 设计可视化 | doubao-questionnaire-designer | 6 | 用户研究与需求洞察,覆盖四大能力:①问卷设计(按调研目标产出可落地问卷,含试填优化,交付 Word/飞书文档);②访谈提纲(题量按诉求动态确定、含追问轮次/方向/触发条件的深访提纲);③开放题原声打标(五步工作流建立标签体系并批量标注);④定量问卷分析(仅需回收数据,自动识别题型、自动清洗、直接出关键发现/画像/详细发现/原声引用报告)。触发词:设计问卷、写问卷、满意度调研、NPS、访谈提纲、深访提纲、开放题打标、原声编码、VOC... |
| doubao-record | `doubao/skills/doubao-record` | 通用工具/平台 | doubao-record | 1 | 「录音转写」技能：现场录制会议、课堂、通话、口述或外放声音，实时转文字并出纪要。未附音频文件或链接时直接开录；已附音频文件不走此技能。支持录音中查询；选中本技能无其他输入直接开录。 |
| doubao-reference-audit | `doubao/skills/doubao-reference-audit` | 研究/调研 | doubao-reference-audit | 3 | 用于用户提交论文、学位论文或参考文献清单后，系统审查参考文献真实性、题录准确性、文内—文后对应关系以及正文主张是否得到被引文献支持，并生成专业、清晰、可直接指导修改的论文引用审计报告与飞书文档。用户要求“论文审计”“参考文献检查”“引用核对”“引用是否支持观点”“检查错引、过度推断或二手转引”时使用。开放主题综述、普通论文精读、论文代写或仅做语言润色时不使用。 |
| doubao-research-proposal | `doubao/skills/doubao-research-proposal` | 研究/调研 | doubao-research-proposal | 14 | 用于国自然、国社科等基金申请、开题报告、博士后/人才计划、研究计划书等学术提案的撰写、审查和优化；当用户需要基于已有研究成果形成立项书、区分事实与 AI 建议、检查任务书一致性、补强论证逻辑时使用。 |
| doubao-rta-visualization | `doubao/skills/doubao-rta-visualization` | 设计可视化 | doubao-rta-visualization | 4 | 当回答需要内嵌可视化或展示图文混排结果时使用。适合数据图表、流程架构、关系图解、时间线、算法演示、参数交互和二维动画等场景。统一通过 HTML renderer 使用 HTML、SVG、Canvas 2D 和 ECharts，提供手机端、PC 端及基础风格规范；直接内嵌展示，不交付 HTML 文件。 |
| doubao-sentiment-tracker | `doubao/skills/doubao-sentiment-tracker` | 研究/调研 | doubao-sentiment-tracker | 6 | 当用户在网页端、电脑客户端或手机端需要进行舆情监控、调研、社交媒体反馈收集、用户评价、品牌声量追踪时使用。支持微博、知乎、即刻、脉脉、B站、抖音.等多平台的舆情搜索、内容筛选和原始帖子溯源。 |
| doubao-shortvideo-writing | `doubao/skills/doubao-shortvideo-writing` | 文档/表格/PPT | doubao-shortvideo-writing | 6 | 仅当用户明确需要3分钟以内的短视频分镜、拍摄脚本、逐镜头脚本、storyboard、镜头表、视频脚本表格，或需要把选题、口播稿、文案、产品信息、营销卖点、活动信息、已有脚本改成可拍摄的短视频分镜时使用。不要用于小红书图文笔记、公众号文章、论文/学术写作、翻译、润色、摘要、标题库、账号定位、直播话术、评论区话术、平台运营报告或无需镜头拆解的普通口播稿；即使用户说“使用这个 Skill/按这个 Skill 来”，也必须先判断是否需要可... |
| doubao-social-marketing-design | `doubao/skills/doubao-social-marketing-design` | 营销/内容运营 | doubao-social-marketing-design | 168 | 用于小红书、公众号、朋友圈、抖音等平台封面、营销配图、轮播套图与连续长图的创建和编辑。支持逐页规划、系列一致性、多平台适配及可编辑文字，包含澄清、素材管理、design-cli 与整套交付校验。 |
| doubao-stock-screening | `doubao/skills/doubao-stock-screening` | 金融研究 | doubao-stock-screening | 9 | 根据用户给定的业务范围、财务指标或其他条件筛选上市公司，说明入选原因并按要求排序。适用于建立股票池和复筛已有名单；不用于交易执行、自动监控或单公司完整估值。 |
| doubao-teaching-materials | `doubao/skills/doubao-teaching-materials` | 文档/表格/PPT | doubao-teaching-materials | 398 | 制作课堂教学 PPT、飞书课件或将教案转成幻灯片。适用于新授、复习、实验与练习课。默认交付在线幻灯片，按需导出 PPTX。 |
| doubao-teaching-video | `doubao/skills/doubao-teaching-video` | 教育/考试 | doubao-teaching-video | 44 | 在豆包将课程原文、教材内容、题目或教学目标制作成教学视频，按需确认课堂定位、内容方向和形式要求，先写教学脚本 Markdown 再制作。Seedance 同步生成声画，`mediakit-cli editing concat-video` 拼接成片。也适用于教学脚本、分镜、生成提示词和已有教学视频的修改。 |
| doubao-tiktok-ads-analyst | `doubao/skills/doubao-tiktok-ads-analyst` | 通用工具/平台 | doubao-tiktok-ads-analyst | 6 | 分析 TikTok Ads 投放数据，解读核心指标、趋势、漏斗、受众与视频素材，提供预算与优化建议。支持用户提供的离线数据或平台关联取数；单纯查询和实际广告配置变更由相邻能力处理。 |
| doubao-tiktok-ads-expert | `doubao/skills/doubao-tiktok-ads-expert` | 营销/内容运营 | doubao-tiktok-ads-expert | 20 | 当用户需要在 TikTok Ads 平台搭建广告系列、广告组和广告创意，或进行批量状态、预算、出价及重命名调控时使用。基于平台已绑定的 TikTok Ads MCP 工具，支持 Campaign 到 Ad 的全链路搭建及批量运营操作，授权由平台统一管理。 |
| doubao-ui-design | `doubao/skills/doubao-ui-design` | 数据分析 | doubao-ui-design | 167 | 豆包官方 UI 设计：用于可评审网页或移动端界面，并交付设计说明与可运行原型。覆盖官网、Landing、Dashboard、B 端后台、App、小程序、H5、活动页、设计展板、数据大屏的设计、改版、还原。海报/配图交 doubao-creative-design；完整应用交 doubao-app-builder；只编辑飞书文档交 lark-doc。 |
| doubao-ultimate-guide | `doubao/skills/doubao-ultimate-guide` | 金融研究 | doubao-ultimate-guide | 64 | 统一攻略创作总控 Skill：根据用户需求路由到旅游攻略、健身攻略、美食烹饪教程、游戏攻略四个分支。短攻略直接对话输出即可，长攻略或需要分享时才创建飞书/Lark 文档。适用于旅行行程、训练健身、菜谱烹饪、游戏实战攻略等中文攻略类创作；不适用于泛资讯、商业分析、医疗诊断、金融投资、法律意见、纯文案包装、无明确攻略目标或不安全/违规请求。 |
| doubao-video-extract | `doubao/skills/doubao-video-extract` | 通用工具/平台 | doubao-video-extract | 53 | 可提取、下载、解析、理解在线视频或本地视频文件。支持快手、B 站、AcFun、芒果 TV、梨视频、微博、X 平台、Facebook、Instagram、TikTok、Twitch、YouTube等视频平台、视频直链和本地视频。可提取内容包含视频的音频、字幕、逐字稿、文案、脚本、总结、时间轴。可理解的视频内容包含画面、人物、物体、动作、界面等视觉元素。 |
| doubao-visual-creative | `doubao/skills/doubao-visual-creative` | 设计可视化 | doubao-visual-creative | 29 | 输出品牌、时尚、空间、包装、文旅 IP、活动视觉等设计企划案，交付高视觉密度 PPT/飞书 Slides（也叫 lark-slide-pro）或飞书文档；也支持只要生图/只要提示词、以及文档载体；延续修改同样触发。不用于普通汇报 PPT、数据图表、视频、前端与纯格式转换。 |
| doubao-visualization | `doubao/skills/doubao-visualization` | 设计可视化 | doubao-visualization | 17 | 用图表、图解、原图标注或动态演示呈现数据、流程、机制、关系和证据。确定性图表、图解与交互按需求选 ECharts、HTML/SVG、原图叠加或 Canvas 2D。用户有明确打印诉求时不使用本 Skill。不承接地图、附件交付、海报、头像、写实图片和纯艺术插画。 |
| doubao-wealth-planning | `doubao/skills/doubao-wealth-planning` | 金融研究 | doubao-wealth-planning | 42 | 为个人或家庭分析现金流、应急资金、债务、保障、教育和养老目标，并制定财富规划或年度复盘。涉及当地规则或资产配置时核对辖区与风险承受能力；不替代持牌投资、税务、保险或法律意见。 |
| doubao-wechat-writing | `doubao/skills/doubao-wechat-writing` | 营销/内容运营 | doubao-wechat-writing | 12 | 生成、润色、改写、策划和评估非商业微信公众号文章，并在用户明确要求时上传至微信公众号、保存草稿、发送预览或发表。写公众号稿、标题、排版、配图、文章评估，或要求上传、预览、发布到微信公众平台时使用。正式成品先以飞书在线文档交付。 |
| douyin-content-analysis | `doubao/skills/douyin-content-analysis` | 其他 | douyin-content-analysis | 3 | 按用户的问题查看抖音视频、评论、话题或热榜，分析内容和传播，按需承接热点判断、脚本创作或传播复盘。适用于视频链接、分享文案、话题词和登录后继续原任务。 |
| douyin-live-inspect | `doubao/skills/douyin-live-inspect` | 营销/内容运营 | douyin-live-inspect | 282 | 抖音直播实时质检与视频单项、批量质检，识别画面、话术及内容风险。支持按品牌或账号名查找抖音直播间，按直播间和日期查询本机历史报告中的商品、报价与二创片段；交付质检报告及含评分的内容复盘与优化建议。 |
| douyin-live-qc | `doubao/skills/douyin-live-qc` | 营销/内容运营 | douyin-live-qc | 21 | 抖音直播录屏抽查与主播话术质检。抖音支持按账号或品牌搜索。确认目标与时长后交付录屏和妙记，按用户选择的画面、话术、SOP 或售后价格范围生成飞书报告。 |
| draft-policy-from-rules | `doubao/skills/draft-policy-from-rules` | 其他 | draft-policy-from-rules | 1 | Use when the user needs 制度修订、条款起草、规则整理成制度、上位依据对照、章节归类重组、制度优化建议、合并拆分边界判断或变化点汇总 from scattered rules, superior requirements, current制度文本, business plans,口头规则 or整改要求. |
| drama-script-markdown | `doubao/skills/drama-script-markdown` | 其他 | drama-script-markdown | 26 | 当用户要求把短剧视频还原为分场剧本时使用，不适用仅提取字幕或剪辑高光。支持单集、多集按原顺序还原，也可整理已有剧本还原结果，默认交付中文 Markdown 分场剧本。 |
| dreamina-canvas-cli | `doubao/skills/dreamina-canvas-cli` | 其他 | dreamina-canvas-cli | 26 | 通过即梦（dreamina-canvas）完成图片、视频、音频与 3D 模型创作及即梦画布管理，涵盖授权、生成、编辑与结果交付，支持文生图、图生图、文生视频、多模态参考视频、首尾帧视频、智能配音、音乐生成、文生 3D 与图生 3D。用户提出图片、视频、音频、3D 模型、影视或短剧等创作需求，或明确提到即梦、Dreamina、上传参考素材或查看生成进度时，先阅读此 Skill。 |
| dvp-test-plan | `doubao/skills/dvp-test-plan` | 其他 | dvp-test-plan | 3 | Design Verification Plan and Report (DVP&R) — build or review a test plan that links each DFMEA failure mode to a specific test, pass/fail criterion, sample size, and timing. Use when creating a DVP for a new design,... |
| earned-value-mgmt | `doubao/skills/earned-value-mgmt` | 法务/合规 | earned-value-mgmt | 7 | 当用户需要跟踪大型项目的财务进度时使用。当用户提及 “EVM”、“成本绩效指数（CPI）”、“进度绩效指数（SPI）”、“完工估算（EAC）” 或 “项目财务审计” 时，也可使用。 |
| ecom-copilot-product-detail-skill | `doubao/skills/ecom-copilot-product-detail-skill` | 营销/内容运营 | ecom-copilot-product-detail-skill | 1 | 用于豆包电商商品详情页中的继续追问场景。当用户基于当前商品详情页询问价格优惠、是否划算、尺码规格、材质参数、物流发货、服务保障、评价口碑、差评风险、适用建议、与前序浏览商品对比，或要求基于当前商品做搭配推荐、同款/类似款推荐、平替推荐时触发。订单、退款、售后进度、物流单号等交易履约问题不使用本技能。 |
| ecom-copilot-search-res-skill | `doubao/skills/ecom-copilot-search-res-skill` | 营销/内容运营 | ecom-copilot-search-res-skill | 1 | 用于豆包电商搜索结果页中的继续追问场景。当用户基于当前搜索结果页继续找商品、调整筛选或排序、缩小范围、找平替、找同款或类似款，或追问页内商品详情、优惠、尺码、材质、服务、评价，或查询订单、发起售后时触发。 |
| ecommerce-consumption-journal | `doubao/skills/ecommerce-consumption-journal` | 营销/内容运营 | ecommerce-consumption-journal | 79 | 为已支持的电商平台采集或导入用户授权的成功订单与真实商品图片，筛除私密内容，从购买变化回看人生阶段，生成带照片拼贴、阶段档案、订单日历及可编辑计划的离线手帐。用于购物记录回看、续采和网页改版；先识别平台，不支持的平台立即返回，不执行交易。 |
| ecommerce-visual-copywriting | `doubao/skills/ecommerce-visual-copywriting` | 设计可视化 | ecommerce-visual-copywriting | 26 | 将商品资料、包装与资质、目标平台、目标人群和视觉参考转成可直接执行的电商视觉方案，包括转化策略、Campaign Style Lock、主图/详情页/Listing/A+ Storyboard、图内文案、设计说明、生图 Prompt、证据与合规审查。适用于淘宝、天猫、京东、拼多多、抖音小店，以及 Amazon、Shopify、TikTok Shop、Temu、Shopee、Lazada 等电商场景；当用户提到主图、详情页、List... |
| editorial-magazine | `doubao/skills/editorial-magazine` | 其他 | editorial-magazine | 41 | 用 HTML/CSS 制作抖音等自媒体的杂志图文，支持新闻资讯、人物生平、穿搭解析、旅行攻略、时序故事、观点解读与概念科普。按场景模板生成可编辑 HTML 与 PNG；穿搭优先使用用户照片，制作统一中性背景的多套组合与单套拆解组图。 |
| education-content-iteration | `doubao/skills/education-content-iteration` | 教育/考试 | education-content-iteration | 1 | Use when the user asks to revise, diagnose, structure, generate, or iteratively polish educational content such as 教学文本、教案修改、课件大纲、课程表述、题目练习、刷题陪练或讲座框架，并提到文本润色、格式对齐、用户反馈、定稿、优化表述、按样例修改等场景。 |
| electrical-estimating-review | `doubao/skills/electrical-estimating-review` | 其他 | electrical-estimating-review | 2 | 审核电气图纸与项目范围，检查设备材料、人工工时、价格、加成和估算完整性，识别漏项与风险。 |
| embedded-firmware-development | `doubao/skills/embedded-firmware-development` | 设计可视化 | embedded-firmware-development | 13 | 当用户需要设计、实现或调试受资源与实时约束的 MCU 嵌入式固件时使用，覆盖驱动与通信（UART 家族，含 RS-485/Modbus RTU，I2C/SPI，CAN/FDCAN/M_CAN，BLE）、中断/DMA/RTOS 并发、HardFault/复位/死锁/时序/内存破坏定位，以及固件 OTA、安全启动、A/B 回滚与量产升级。不处理 Linux 内核驱动、Android HAL、FPGA/Verilog/HDL、PC 应用... |
| embedded-iot-mentor | `doubao/skills/embedded-iot-mentor` | 数据分析 | embedded-iot-mentor | 2 | Mentor for embedded and IoT hardware projects. Helps select MCUs, dev boards, and toolchains, decides where sensor readings end up (phone, PC, dashboard, or alert), and gives time/cost estimates and a phased build pla... |
| employee-onboarding-integration | `doubao/skills/employee-onboarding-integration` | 其他 | employee-onboarding-integration | 7 | 当用户围绕已接受 Offer 的员工，要求制定入职准备、首日接入、分阶段融入计划、依赖台账或相关沟通草稿时使用；聚焦入职融入管理，不替代绩效或劳动关系决策。 |
| eng-lessons-learned | `doubao/skills/eng-lessons-learned` | 其他 | eng-lessons-learned | 2 | 通过结构化复盘沉淀工程项目经验教训，记录事件、根因、影响、建议、责任人和后续行动。 |
| engineering-ai-skill | `doubao/skills/engineering-ai-skill` | 设计可视化 | engineering-ai-skill | 30 | 识读建筑、结构、机电及景观图纸，核算有来源的工程量，复核清单报量和局部变更。用于构件、设备、材料层、面积及线路范围的计量，图表数量差异和多源计量口径核对；区分物理实例、图面标识、贯通对象与重复范围。不用于单价报价、施工审批、仅CAD复绘或无尺寸依据的经验补量。 |
| equity-technical-analysis | `doubao/skills/equity-technical-analysis` | 金融研究 | equity-technical-analysis | 7 | 对股票或股票池执行可复算的技术诊断、技术条件筛选与信号后表现统计。当用户询问均线、MACD、背离、量价、形态、支撑压力、多周期冲突、按技术条件选股，或统计技术信号后续表现时使用；涉及已有持仓的具体买卖/仓位计划时转 portfolio-trading-decision，涉及显著性检验、参数寻优或可交易回测时转 quant-research。 |
| evaluation-evidence-synthesis | `doubao/skills/evaluation-evidence-synthesis` | 金融研究 | evaluation-evidence-synthesis | 1 | 用于已有明确评价对象、指标或判断标准，并需把报告、访谈、表格或图片中的证据整理成可追溯评价结论、问题和风险说明的场景。无评价标准或仅需一般数据分析时不使用。 |
| evidence-based-construction-docs | `doubao/skills/evidence-based-construction-docs` | 设计可视化 | evidence-based-construction-docs | 3 | 用于基于用户提供的工程项目资料，对施工组织设计、监理记录、专项方案或工程量清单进行事实抽取、缺口核对和草案编制。涉及规范适用性、危大方案或安全责任结论时必须专业人员复核。 |
| evidence-based-rubric-scoring | `doubao/skills/evidence-based-rubric-scoring` | 金融研究 | evidence-based-rubric-scoring | 1 | Use when the user asks to score, rescore, deduct points, convert bands, audit evidence, rank results, or draft evaluation wording from a 评分表, 评分标准, 评审维度, 档次规则, 扣分依据, 重新评分, 附件/批注/异常反馈, 四舍五入, 分档表述, or 复核结果. |
| evidence-gap-mapping | `doubao/skills/evidence-gap-mapping` | 其他 | evidence-gap-mapping | 1 | 用于将多份材料与明确清单、表单、JD、政策标准或事实主张逐项比对，输出已齐、缺失、存疑和补正动作。没有明确比较标准或只需一般摘要时不使用。 |
| evt-dvt-pvt-gate-review | `doubao/skills/evt-dvt-pvt-gate-review` | 设计可视化 | evt-dvt-pvt-gate-review | 2 | 按 EVT、DVT、PVT 阶段门审查产品成熟度，核对设计、验证、制造和量产准备情况并记录风险。 |
| exam-admissions-pathway-planning | `doubao/skills/exam-admissions-pathway-planning` | 研究/调研 | exam-admissions-pathway-planning | 16 | 当用户需要成人升学、中高考志愿、考研择校与复试调剂、留学考试申请的路径比较、预算和备考安排，或学术开题答辩的逐页讲稿与时长规划时使用。覆盖模考定位、冲稳保、唯一主申、有限考位和主备切换；不用于纯文件格式转换、临床诊疗、论文代写或非教育技术排障。 |
| exam-interview-training | `doubao/skills/exam-interview-training` | 医疗 | exam-interview-training | 4 | 根据目标考试或面试要求提供诊断、学习计划、练习反馈、模拟训练和复盘。 Use when the user needs 考试备考与面试训练; route out when a hard boundary applies. |
| exam-prep-coach | `doubao/skills/exam-prep-coach` | 教育/考试 | exam-prep-coach | 16 | 当用户请求大学英语等级考试、考研、考证或课程考试辅导时，使用本技能；包括四六级备考、学习计划、打卡、复习任务或练习记录。 |
| excel-structured-analysis | `doubao/skills/excel-structured-analysis` | 文档/表格/PPT | excel-structured-analysis | 1 | 用于 Excel/CSV 已由 sheet 读取后，需要定义统计口径、清洗规则、分组汇总、异常检查和可审计结论的场景。单纯表格读写、公式修复或物流专属分析不使用。 |
| executive-summary | `doubao/skills/executive-summary` | 其他 | executive-summary | 1 | 从长报告或会议记录中提炼关键结论、数据、行动项与决策建议，生成一页式执行摘要。 |
| experiment-data-analysis | `doubao/skills/experiment-data-analysis` | 数据分析 | experiment-data-analysis | 12 | 面向实验研究的定量数据分析工作流：先识别组间、基础被试内与标准混合设计，再完成变量映射、假设检查、操纵检验、方差分析、简单效应和中介结果报告；对嵌套、交叉随机效应及实验型潜变量模型仅提供方法选择与模板。适用于已有 CSV 或 SAV 数据且需要推断统计与可复核报告的实验分析，不用于纯问卷测量模型、通用结构方程模型、仅清洗或描述统计、质性研究、元分析或预测建模。 |
| experiment-stimulus-designer | `doubao/skills/experiment-stimulus-designer` | 其他 | experiment-stimulus-designer | 10 | 为社会科学研究生成和审查实验刺激材料，按最小差异原则构建文字情境、视觉方案与回忆任务，并配套条件对照表、操纵检验和预测试建议。适用于研究者编写或核查被试将接触的实验材料；不用于量表开发、实验编程、数据收集或统计分析。 |
| experiment-tracking-metrics-management | `doubao/skills/experiment-tracking-metrics-management` | 设计可视化 | experiment-tracking-metrics-management | 6 | 整理跨系统实验台账，重建指定截点的版本、指标、评审、发布与行动状态；也用于设计机器学习运行追踪、产物血缘、可比性和晋级流程。 |
| extract-version | `doubao/skills/extract-version` | 其他 | extract-version | 3 | Extracts, validates, normalizes, and compares Semantic Versioning 2.0.0 strings with explicit ambiguity and error handling. |
| fact-based-legal-guidance | `doubao/skills/fact-based-legal-guidance` | 法务/合规 | fact-based-legal-guidance | 2 | 用于中国大陆常见民事、劳动、婚姻家事或刑事程序问题中，用户需要基于具体事实、证据和时间线梳理争点、风险、补证和下一步沟通清单的场景。不用于合同专项任务或要求确定法律结论的场景。 |
| factory-acceptance-test | `doubao/skills/factory-acceptance-test` | 其他 | factory-acceptance-test | 2 | 制定并执行工厂验收试验方案，核对设备功能、性能、安全、文件和缺陷关闭情况。 |
| family-education-intervention | `doubao/skills/family-education-intervention` | 医疗 | family-education-intervention | 8 | 为亲子沟通、作业与生活习惯、手机与消费、长期分离后重聚、拒学退缩等场景制定可执行的家庭支持方案；也用于未成年人受暴自保、疑似自伤的安全行动和门店可直接讲给家长的话术。根据受众、现实资源和危险程度选择输出，提供微动作、回应分支、角色分工与复盘，不作人格或医学诊断。 |
| fatigue-analysis | `doubao/skills/fatigue-analysis` | 其他 | fatigue-analysis | 3 | Specialized skill for fatigue life assessment and durability prediction under cyclic loading conditions |
| field-quality | `doubao/skills/field-quality` | 其他 | field-quality | 3 | Analyzes warranty, RMA, and installed-base evidence to find failure clusters, exposure-adjusted trends, cost impact, and verifiable corrective actions. |
| finance-daily | `doubao/skills/finance-daily` | 金融研究 | finance-daily | 7 | 用户点名金融日报或 finance-daily 技能时，根据简短需求一轮直出一份信息量大、布局照内置模版（概览先行、每页有专业解读、K 线与多周期矩阵齐全、来源可点）的金融、市场或产业跟踪日报 HTML；主题随用户，排法与密度不变。 |
| finance-ops-insight | `doubao/skills/finance-ops-insight` | 金融研究 | finance-ops-insight | 14 | 基于P&L/BS/GL/现金流与预算实际数据完成差异分解、毛利与现金流/runway分析，输出高管可读财务简报与行动建议。 在用户需要预算实际对比、毛利诊断、发薪可行性、滚动预测或CFO执行摘要时使用。 不用于法定审计、税务申报闭环、ERP主数据改写、催收诉讼或付款执行；前述需求应路由相邻合规/收付技能。 |
| finance-research-report | `doubao/skills/finance-research-report` | 金融研究 | finance-research-report | 16 | 券商研报撰写：从研究、标题结论大纲到成稿，产出券商级深度研究报告或研报正文段落，输出为深度报告模板排版的 Word（楷体_GB2312 + Tahoma、中文引号、来源可溯），并同时产出研究底稿 Excel（事实、来源、截图、活公式）。用户要求「研究一下XX」「写一篇XX的深度报告」「覆盖某公司」「写研报正文」「把观点写成研报」「做研究底稿 / 工作底稿」，或在投研语境（行业研究、公司研究、点评）下要求产出 .docx / .xl... |
| financial-due-diligence | `doubao/skills/financial-due-diligence` | 金融研究 | financial-due-diligence | 2 | 开展财务尽职调查，分析收入质量、盈利能力、现金流、营运资本、债务、税务及关键财务风险。 |
| financial-report-analyzer | `doubao/skills/financial-report-analyzer` | 金融研究 | financial-report-analyzer | 8 | 专门用于上市公司财报（如年度报告、季度报告）的深度分析。该技能能够自动提取关键财务指标，计算核心财务比率，生成可视化图表，并结合行业背景生成专业的财务分析报告。 |
| finishing-a-development-branch | `doubao/skills/finishing-a-development-branch` | 代码开发 | finishing-a-development-branch | 1 | Use when implementation is complete, all tests pass, and you need to decide how to integrate the work |
| fitness-diet-planner | `doubao/skills/fitness-diet-planner` | 其他 | fitness-diet-planner | 19 | Generate personalized weekly training plans and daily meal plans from body data, fitness goals, diet preferences, and available equipment, with automatic calorie/macro calculation and progress-based adjustments. Also... |
| fitness-review-board | `doubao/skills/fitness-review-board` | 通用工具/平台 | fitness-review-board | 33 | Coach experienced adults in training, nutrition and sleep; preserve useful programs and a Training Record. Independently review new advice, with full review when risk requires it. |
| fixed-asset-accounting | `doubao/skills/fixed-asset-accounting` | 金融研究 | fixed-asset-accounting | 6 | 当用户需要对不动产、厂房及设备或无形资产进行会计核算，包括资本化、折旧、处置、减值，或是固定资产台账相关业务。 |
| fixed-income-research | `doubao/skills/fixed-income-research` | 金融研究 | fixed-income-research | 16 | 核算债券、回购、同业存单和现金管理的收益率与利差，核验可转债条款状态，或评估债券组合的久期、DV01、现金流和约束下的再平衡。适合个券估值与信用证据复核、城投区域与平台分析、固收组合风险研究；不用于基金产品比较、衍生品套保或具体持仓交易指令。 |
| fluidsim | `doubao/skills/fluidsim` | 其他 | fluidsim | 3 | Plan, validate, run, and assess bounded FluidSim CFD studies with numerical-convergence, provenance, and HPC safety controls. |
| format-todo-list | `doubao/skills/format-todo-list` | 其他 | format-todo-list | 4 | Generate properly formatted TodoWrite lists for orchestrator progress tracking. Use when creating phase checklists, updating task status, or ensuring consistent todo formatting. |
| formatted-report-writer | `doubao/skills/formatted-report-writer` | 其他 | formatted-report-writer | 1 | 撰写和整理商业报告、决策报告及简短业务留档，按受众和任务选择结构，核对数据与证据边界，支持Markdown交付。 |
| founder-growth-coaching | `doubao/skills/founder-growth-coaching` | 设计可视化 | founder-growth-coaching | 4 | 为创始人澄清目标、验证客户问题、设计定价实验并建立经营复盘节奏。 |
| foundry-mold-coremaker | `doubao/skills/foundry-mold-coremaker` | 其他 | foundry-mold-coremaker | 6 | 核算缩尺、冒口模数与合格铸件收得率。 |
| fund-etf-research | `doubao/skills/fund-etf-research` | 研究/调研 | fund-etf-research | 8 | 公募基金和ETF的产品发现、母基金/共同组合与份额去重、同类比较、单只尽调、持仓重合和风格穿透。当用户比较ETF/联接A-C-E份额、费率与跟踪质量、折溢价和流动性，或分析经理变化、规模、持仓重合与行业风格时使用。 |
| game-design | `doubao/skills/game-design` | 其他 | game-design | 6 | Use when designing or repairing what makes a game fun — verbs and mechanics, moment-to-moment/session/meta loops, progression, economy faucets and sinks, difficulty curves, dominant strategies, juice, prototyping and... |
| game-design-document-creator | `doubao/skills/game-design-document-creator` | 其他 | game-design-document-creator | 16 | Create or improve game design documents (GDD) through interactive Chinese Q&A. Use when the user asks to design a game, generate a game planning document, create a GDD, optimize an existing game plan, or design by ref... |
| game-night-planner | `doubao/skills/game-night-planner` | 教育/考试 | game-night-planner | 3 | 根据实际参与者策划合适的桌游聚会，结合人数、对游戏复杂度的接受程度和可用时间选择游戏，从破冰活动安排到主场游戏，并准备有人临时缺席时的替代方案。当用户提出策划桌游夜、选择要玩的桌游、寻找六人游戏、伴侣不喜欢长时间游戏，或总因选游戏产生争执时使用。输出附选择理由的游戏顺序、教学与游玩时长估计、适合不常玩游戏者的替换选项，以及备用方案。 |
| gc-minimal-zine-poster-v0-1 | `doubao/skills/gc-minimal-zine-poster-v0-1` | 其他 | gc-minimal-zine-poster-v0-1 | 11 | Generate Minimal Zine Poster v0.1 poetic paper-poster prompts and the matching generated image. Use when the user gives a theme, sentence, object, mood, article idea, photo, or content brief and wants a quiet Japanese... |
| gc-still-image-motion-director | `doubao/skills/gc-still-image-motion-director` | 设计可视化 | gc-still-image-motion-director | 39 | 分析静态图像，为图生视频设计贴合原图、克制不夸张的专属动态。适用于用户提供图片、截图、海报、拼贴、插画、版式图形、图片文件夹，咨询画面运动逻辑、固定元素、是否开启动态，或是编写图生视频模型提示词。同时处理动画中防止文字、纸张、版式、边框、图形漂移错位的需求。不可用于普通出图、修图、成品视频解析，仅当用户要从成品视频提取静态图动态提示词时例外。 |
| gdt-drawing | `doubao/skills/gdt-drawing` | 其他 | gdt-drawing | 1 | Specialized skill for geometric dimensioning and tolerancing specification per ASME Y14.5 and ISO 1101 |
| generate-premium-promo-kit | `doubao/skills/generate-premium-promo-kit` | 设计可视化 | generate-premium-promo-kit | 6 | 将商品文档、品牌规范、产品图片、Logo、节庆/周年庆/购物节等促销脑暴文档或飞书群聊自动转成带完整宣传语、Logo、优惠信息与CTA的高端时尚品牌静态宣传物料包。用户说“豆包帮我生成促销活动的全套物料”、要求先出Brief再生成活动KV、电商图、社交海报或邀请函时使用；支持读取企业上下文、按活动意图策划文案、固定调用Seedream 5.0 Pro生成视觉、叠加准确品牌与文字层、执行成品质检，并将Brief和全部宣传物料汇总到飞... |
| gift-card-redemption | `doubao/skills/gift-card-redemption` | 其他 | gift-card-redemption | 3 | 查询豆包订阅礼品卡的可兑换状态和套餐，并在确认后完成兑换。适用于查询或兑换豆包订阅礼品卡，支持文本兑换码和上传的二维码图片。不处理购买、退款、订单、优惠券或非豆包礼品卡。 |
| global-ad-creative-advisor | `doubao/skills/global-ad-creative-advisor` | 研究/调研 | global-ad-creative-advisor | 11 | 出海广告公开情报探查（广告主视角，基于公开信息查询）。当用户需要为出海 App、游戏、电商或工具产品围绕产品×地区做同类型产品数据扫描、官方广告透明库付费素材查询与搜索词采集、内容平台近 7 天原生热点探查，或对公开素材/热点做结构化拆解与模式分析时使用。覆盖海外买量同类型产品调研、广告透明库查询、跑量素材模式、搜索词包、地区原生热点；只查公开信息，不产出广告创意、分镜文案与成片。 |
| glumoo-pet-health | `doubao/skills/glumoo-pet-health` | 其他 | glumoo-pet-health | 9 | 猫狗健康与营养的分诊式问答：先判断是否急症（呼吸困难、尿闭、误食毒物、中暑、抽搐、大量出血、生产并发症等），是就先给行动指令再解释；非急症再补齐物种、年龄与生命阶段、体重与体况、绝育状态、当前主食与零食、用药与基础病、症状时间线、所在地区，然后分到营养喂养、补充剂、食品标签、幼宠与老年照护等通道，用当前兽医来源回答，并把品牌信息与中立建议分开。附答案自检脚本，把确诊式表述、个体化剂量、毒物剂量计算、催吐建议等列为阻断项。用于「猫吐... |
| go-bag-builder | `doubao/skills/go-bag-builder` | 其他 | go-bag-builder | 3 | Build a household-specific emergency go-bag with a two-minute core, hazard additions, vulnerable-person needs, and rotation dates. |
| goudan-topic-research | `doubao/skills/goudan-topic-research` | 设计可视化 | goudan-topic-research | 41 | 我们基于200多场深度基金经理访谈，形成了不同维度不同洞察的研究框架，这个版本把框架拼成报告之后，先把正文写成 md，把结构和文字都改定，再把正文变成可双击打开的单文件网页，然后按图型登记数据并生成可交互的定量图表与定性示意图，最后查事实、重建交付。用户提及"狗不扯蛋专题研究"，或者明确要求报告用 HTML 呈现时调用该技能，同时把要研究的那个问题（最好是一句话）写在对话里。 |
| grammar-check | `doubao/skills/grammar-check` | 其他 | grammar-check | 4 | Review supplied prose for grammar, reasoning and flow; return localized evidence and prioritized fixes while preserving the author's voice. |
| grant-loi-writer | `doubao/skills/grant-loi-writer` | 其他 | grant-loi-writer | 1 | 为非营利组织撰写资助意向书（LOI），对齐资助方优先级，清晰陈述问题、方案、影响与预算概览。 |
| grant-proposal-writer | `doubao/skills/grant-proposal-writer` | 设计可视化 | grant-proposal-writer | 1 | 撰写或修订私人基金会资助申请书及其单独章节，涵盖需求陈述、项目设计、目标与指标、容量匹配的评估计划、团队与预算。 |
| group-trip-negotiator | `doubao/skills/group-trip-negotiator` | 协作/办公 | group-trip-negotiator | 3 | 当需要协商多人旅行安排时，起草团体旅行预算、住宿费用分摊和退出约定，纳入各自私下设定的预算上限、明确指定的人工预订负责人、清晰的审批截止时间，以及可选的白天独立活动安排。 |
| hcp-evidence-analysis | `doubao/skills/hcp-evidence-analysis` | 研究/调研 | hcp-evidence-analysis | 20 | 基于医院、学会、公开文献与研究记录核验医生身份、学术画像和相关观点，生成首访、复访、售前或KOL比较所需的有来源准备稿，不推测真实处方或私人信息。 |
| health-coach | `doubao/skills/health-coach` | 医疗 | health-coach | 22 | Comprehensive personal health management: body composition tracking, meal photo analysis with clinical-grade nutritional breakdown, exercise logging, medical lab interpretation (blood panels, FeNO, urinalysis, etc.),... |
| healthcare-compliance-governance | `doubao/skills/healthcare-compliance-governance` | 设计可视化 | healthcare-compliance-governance | 8 | 为药企市场、医学及合规人员设计或修订营销审核流程，交付可执行的节点、责任、版本控制和审查表；处理多渠道、退回修订、资源与时限冲突，也按需完成局部流程问题。 |
| healthcare-compliance-review | `doubao/skills/healthcare-compliance-review` | 营销/内容运营 | healthcare-compliance-review | 79 | 审核医药推广内容，按L1基础内容安全、L2医疗行业规范、L3企业规则及AE不良事件信号进行筛查，输出风险等级、依据、修改建议和完整改写稿，并区分通用推断与企业规则。 |
| healthcare-regulations-reference | `doubao/skills/healthcare-regulations-reference` | 协作/办公 | healthcare-regulations-reference | 33 | 查询和解释医药营销法规及药械准入、医院活动和宣传材料的适用条件，基于原文形成比较、整改及行动清单；保留随包法规定位能力，不代替正式法务审批。 |
| heat-exchanger-design | `doubao/skills/heat-exchanger-design` | 投资银行/私募 | heat-exchanger-design | 3 | Specialized skill for heat exchanger sizing, rating, and optimization per TEMA standards including shell-and-tube, plate, and air-cooled configurations |
| help-documentation | `doubao/skills/help-documentation` | 其他 | help-documentation | 1 | 撰写产品帮助文档，包含快速上手、功能说明、常见问题与故障排除，面向终端用户。 |
| hk-rental-tracker | `doubao/skills/hk-rental-tracker` | 数据分析 | hk-rental-tracker | 42 | Work with this repo's local Hong Kong rental tracking system, including creating task folders, running scans, interpreting SQLite/CSV outputs, adjusting site search URLs, and discussing rental market changes from main... |
| home-contractor-quote-decoder | `doubao/skills/home-contractor-quote-decoder` | 法务/合规 | home-contractor-quote-decoder | 3 | Decode home repair quotes, expose allowance and scope gaps, compare bids, and produce questions to resolve before signing. |
| home-inspect | `doubao/skills/home-inspect` | 法务/合规 | home-inspect | 5 | 验房清单助手——给出收房自查清单（墙体/地面/门窗/水电/防水/管道/面积/证件），列常见问题（空鼓/裂缝/渗漏/电路）与简易工具（空鼓锤/相位仪），严重问题建议专业验房师。以验房标准与合同为准。 |
| home-network-optimizer | `doubao/skills/home-network-optimizer` | 营销/内容运营 | home-network-optimizer | 5 | 家庭宽带与 Wi-Fi 排障：先摸清拓扑（光猫、主路由、AP／Mesh 节点、交换机、回程方式），再按证据逐项核对 IP 与网关、无线协商速率、信道拥塞、双 NAT、桥接与 AP 模式、访客网络、DHCP 保留与路由安全项，每次只改一处并复测；覆盖「穿墙差」「有人蹭网」「光猫拨号还是路由拨号」「要不要上软路由」这类判断。用于家里网慢、掉线、某些房间没信号、智能家居连不上、换了路由器不会配。只做诊断与设置建议，不猜运营商超管密码、不... |
| house-plan-designer | `doubao/skills/house-plan-designer` | 文档/表格/PPT | house-plan-designer | 37 | 把用户给的户型图（图片：酷家乐/贝壳/房天下户型图、售楼处户型图、手绘带尺寸的平面图；CAD 图纸：设计院 / 装修公司导出的矢量 PDF、DXF、原始结构图、建筑平面图，黑底 CAD 截图）自动还原成可交互的装修设计器网页（单文件 HTML，2D 平面 + 3D 鸟瞰/漫游 + 家具布置 + 水电/吊顶/铺装/拆改图层 + 报价 + PDF 施工图），初始户型就是这张图。触发词：户型图生成设计器、户型图转 3D、把户型图做成网页... |
| household-constitution | `doubao/skills/household-constitution` | 其他 | household-constitution | 3 | Facilitate a household charter with shared drafting, explicit rules, proportionate consequences, amendments, and scheduled reviews. |
| houseplant-care | `doubao/skills/houseplant-care` | 医疗 | houseplant-care | 3 | 诊断室内植物生长不良的原因，并根据光照、居家环境和用户实际能够投入的养护精力，制定有助于植物健康生长的养护计划。当用户询问植物为什么快死了、某种植物如何养护、叶片发黄、变褐或下垂，或希望让植物存活时使用。输出基于症状的可能原因诊断、具体补救方法、简单的日常浇水、光照和施肥安排，并如实说明该植物是否适合用户的空间。 |
| hr-material-analysis-writing | `doubao/skills/hr-material-analysis-writing` | 其他 | hr-material-analysis-writing | 1 | Use when the user asks to process HR-related materials by drafting, rewriting, fact-checking, summarizing constraints, counting lists, comparing payroll/attendance data, generating formal documents, or iterating offic... |
| html | `doubao/skills/html` | 设计可视化 | html | 2 | 专门设计、生成和修改可直接在浏览器中打开的 HTML 页面或已发布的 doubao-html 链接。交付物以独立 .html 文件为主，可包含内联或本地 CSS、JavaScript，支持页面布局、视觉样式、交互效果、响应式适配、组件设计和内容展示。适用于静态网页、单页展示、活动页、原型页、HTML 模板及页面片段。不处理前后端工程、应用框架、服务端接口、数据库、用户系统、构建部署或运营数据。 |
| hv-analysis | `doubao/skills/hv-analysis` | 文档/表格/PPT | hv-analysis | 3 | 使用横纵分析法研究产品、公司、概念、技术或人物，纵向追溯发展历程，横向比较竞品或同类，并生成 PDF 研究报告。当用户要求横纵分析、深度研究、调研或竞品分析时使用。不要用于简单名词解释、公众号写作或纯标题摘要。 |
| i-have-adhd | `doubao/skills/i-have-adhd` | 其他 | i-have-adhd | 1 | Shape output for a reader with ADHD: lead with the next action, number multi-step work, restate state across turns, suppress tangents, give specific time estimates, make wins visible. Invoke with /i-have-adhd; stays o... |
| impact-report-builder | `doubao/skills/impact-report-builder` | 其他 | impact-report-builder | 1 | 为非营利组织生成年度影响力报告，包含成果数据、受益人群、故事案例、财务概览与未来展望。 |
| incident-runbook-templates | `doubao/skills/incident-runbook-templates` | 通用工具/平台 | incident-runbook-templates | 2 | Create structured incident response runbooks with step-by-step procedures, escalation paths, and recovery actions. Use this skill when building a service outage runbook for a payment processing system; creating databa... |
| industry-analysis | `doubao/skills/industry-analysis` | 金融研究 | industry-analysis | 12 | 回答中文行业基本面问题，适用于行业、价值链环节、产品市场或技术路线的定义、空间、周期、竞争、利润迁移、传导、比较、进入与产业投资机会分析；不用于股票交易阶段研判或单家公司独立估值。 |
| ingestion-pipeline-architect | `doubao/skills/ingestion-pipeline-architect` | 投资银行/私募 | ingestion-pipeline-architect | 23 | Designs and hardens reliable data ingestion, ETL, and ELT pipelines with profiling, schema contracts, idempotency, quality gates, orchestration, backfills, and observability. Use when building, reviewing, or fixing ba... |
| inspect-excel-before-work | `doubao/skills/inspect-excel-before-work` | 其他 | inspect-excel-before-work | 1 | Use when 用户要求基于新版Excel或附件做分析、计算、填报、汇总、抽取、回填或导出，并出现“先看表头”“确认字段口径”“核对sheet结构”“样本抽查”“跨文件校验”“模板识别”“发现异常先确认”等信号，尤其适用于多sheet、多版本、多附件或模板变更。 |
| interactive-teaching | `doubao/skills/interactive-teaching` | 教育/考试 | interactive-teaching | 77 | 为教室白板制作互动课件和互动讲题：根据课题、教材章节、功能清单、题图或题目文字，生成可操作、分步展示、整屏等比缩放的单个离线 HTML。教师提到交互课件、交互式课件、互动课件、交互演示、互动演示、仿真实验、互动式学习页面、3D 互动课件、希沃课件或希沃脚本，或要求修改已有互动页面时使用。 |
| internship-recruiting-tracker | `doubao/skills/internship-recruiting-tracker` | 其他 | internship-recruiting-tracker | 16 | 当用户请求实习或校园招聘跟踪、职位描述匹配、截止日期提醒、申请计划、简历差距审查、跟进消息或实习校招提醒时，使用本技能。 |
| interview-execution-and-review | `doubao/skills/interview-execution-and-review` | 设计可视化 | interview-execution-and-review | 7 | 当用户围绕已知候选人、面试场次或招聘批次，需要准备结构化题本、生成意向触达或约改取消草稿、形成证据化面评、复核面试官分歧、设计定向补证题或复盘招聘漏斗时使用；不用于批量搜人、薪酬定案、员工绩效评估或替代有权人员作正式录用决策。 |
| interview-me | `doubao/skills/interview-me` | 其他 | interview-me | 1 | 引导需求访谈，澄清真实目标、使用场景、成功标准与范围；用户要求初稿或先试做时，用明确假设支持本轮交付。 |
| ip-search-analysis | `doubao/skills/ip-search-analysis` | 设计可视化 | ip-search-analysis | 8 | 开展专利、商标与知识产权（intellectual property，非 IP 地址）的检索、去重、证据核验与风险初判。适用于查询相似专利、FTO、独立权利要求比对、规避设计、商标近似与可注册性、在先权利排查或专利族去重；不出具正式法律意见。 |
| jhins-trip-planner | `doubao/skills/jhins-trip-planner` | 代码开发 | jhins-trip-planner | 23 | Use when the user asks to plan a trip, organize travel notes into a guide, refactor an existing itinerary page, or get advice on destinations, transport, hotels, dining, budget, packing, safety, or local specialties —... |
| jianying-create | `doubao/skills/jianying-create` | 通用工具/平台 | jianying-create | 9 | 用户说“使用剪映 MCP”或要列出、查找、打开剪映草稿时，先加载本技能。当前任务在云电脑时，直接请用户手动切换到「本地电脑」，暂停搜索和调用剪映工具，也不自行切换执行环境或尝试其他设备。用户提出“剪映”“剪辑”“剪视频”“制作视频”等明确创作或编辑需求，或询问剪映反馈入口时，也使用本技能。支持多轨道与画布创作、Seedance 素材生成、口播去水词、智能包装、解说制作、按稿粗剪、字幕修改、批量切片与多版本剪辑、项目检索、剧本与分镜... |
| jimeng-drama | `doubao/skills/jimeng-drama` | 投资银行/私募 | jimeng-drama | 82 | 支持普通短剧、漫剧与电商短剧（剧情带货、品牌植入和商品拟人广告）。创作短剧、漫剧或有角色和台词的剧情视频时，从剧本写作、角色与场景设计、分镜预演到视频生成和成片后期，各环节都优先使用本技能，也可单独完成其中一项。可从创意、已有剧本或小说起步，批量选题、按不同方向分别写剧本、写分集大纲、修改单集或做剧本医生诊断，支持纯文本交付。可生成角色三视图、场景图、道具图和分镜图，拆镜头、写视频提示词、做白模预演，也可按已有分镜试拍、审片、局部... |
| jlcpcb | `doubao/skills/jlcpcb` | 其他 | jlcpcb | 2 | JLCPCB PCB fabrication and assembly — BOM/CPL generation, basic vs extended parts, assembly constraints, design rules, ordering workflow. Use with KiCad for JLCPCB manufacturing. Use this skill when the user mentions... |
| job-modeling-and-selection-design | `doubao/skills/job-modeling-and-selection-design` | 设计可视化 | job-modeling-and-selection-design | 7 | 对齐业务真实需求，完成岗位JD、人才画像/胜任力模型，并据此设计同岗统一、能力映射、证据化的结构化面试与甄选方案。在用户需要写JD、搭胜任力模型、设计校招/社招题本、评分锚点、panel分工与debrief模板时使用。不用于候选级面试执行、ATS写入、简历批量搜筛、录用决定、组织规划、绩效、薪酬或人才分析。 |
| keyword-configuration-analysis | `doubao/skills/keyword-configuration-analysis` | 文档/表格/PPT | keyword-configuration-analysis | 1 | Use when the user asks for keyword configuration, keyword screening, ad diagnosis, bidding suggestions, spreadsheet analysis of keyword performance, keyword-list updates, Search Term optimization, negative keywords, o... |
| kyc-anti-fraud-review | `doubao/skills/kyc-anti-fraud-review` | 其他 | kyc-anti-fraud-review | 14 | 当用户需要企业或个人KYC、受益所有人核验、开户授信尽调、接案前反欺诈初筛、可疑交易初评或相关法律备忘录时使用。基于证据形成风险与补件处置建议；不代办拒绝、冻结或上报，不处理未授权查询、纯翻译或无客户审查背景的独立法律检索。 |
| lark-approval | `doubao/skills/lark-approval` | 协作/办公 | lark-approval | 20 | 飞书审批：查询和处理审批待办/已办/实例，搜索可发起审批定义、查看定义详情、发起原生审批实例，以及查询、创建、回复、编辑、删除审批评论。当用户要处理审批任务、查看审批实例、搜索或发起审批、操作审批评论时使用。审批待办不是飞书任务；非审批类待办走 lark-task。不负责创建审批定义；三方审批定义不走原生提单。 |
| lark-attendance | `doubao/skills/lark-attendance` | 协作/办公 | lark-attendance | 1 | 飞书考勤打卡：查询自己的考勤打卡记录 |
| lark-base | `doubao/skills/lark-base` | 数据分析 | lark-base | 169 | 多维表格：可视化表格数据库与业务系统，可搭建台账/进度/项目/订单/客户/排班等业务场景，具备多表联动、多视图、表单问卷、仪表盘、自动化工作流、行列权限；遇到 /record/ 记录分享链接时使用 |
| lark-base-scenario-router | `doubao/skills/lark-base-scenario-router` | 文档/表格/PPT | lark-base-scenario-router | 1 | 当任务涉及结构化数据的存储、整理和管理，或需搭建业务管理系统时，在规划交付物、委派任务或选用Excel/在线表格前先加载，判断是否改用飞书多维表格；无需提及Base，可与sheet同时加载。 |
| lark-calendar | `doubao/skills/lark-calendar` | 协作/办公 | lark-calendar | 16 | 飞书日历：管理日历日程和会议室。查看/搜索日程、创建/更新/回复日程、管理参会人、查询忙闲和推荐时段、预定会议室。当用户需要查看日程安排、创建/修改会议、查询/预定会议室时使用。不负责：查询过去的视频会议记录（走 lark-meeting）、待办任务（走 lark-task）。 |
| lark-contact | `doubao/skills/lark-contact` | 协作/办公 | lark-contact | 5 | 飞书 / Lark 通讯录:按姓名 / 邮箱解析成 open_id,或按 open_id 反查姓名 / 部门 / 邮箱 / 联系方式 / 个人状态 / 签名,以及按关键词搜索当前用户可见的机器人 / 智能体(agent),也支持修改本人的签名、头像、飞书名片背景图/封面。当用户提到一个名字要下一步发消息 / 排日程,或拿到 open_id 想查具体信息,或要修改本人签名、头像或名片背景时使用。不支持修改他人资料。不负责部门树遍历、... |
| lark-doc | `doubao/skills/lark-doc` | 文档/表格/PPT | lark-doc | 12 | 飞书/豆包在线文档（`/docx`、`/wiki`）的阅读、新建和修改以及操作思维笔记，使用此技能。不处理 Office Word(.docx)、PDF文件；创建文档副本走 drive；`/page/{token}` 为妙搭应用，非飞书云文档 |
| lark-drive | `doubao/skills/lark-drive` | 协作/办公 | lark-drive | 64 | 飞书云空间（云盘/云存储）：管理 Drive 文件和文件夹，包含上传/下载、创建文件夹、复制/移动/删除、查看元数据、查询权限设置、评论/权限/订阅、标题、版本、飞书文档密级标签（secure labels）和本地文件导入，也可通过 `drive +fetch` 把 Drive 文件读取为 Markdown（含知识库里映射为 wiki URL 的 Drive 文件）。用户需要整理云盘目录、处理云空间资源 URL/token、判断链... |
| lark-im | `doubao/skills/lark-im` | 协作/办公 | lark-im | 49 | 飞书即时通讯：收发消息和管理群聊。发送和回复消息、搜索聊天记录、管理群聊成员（含用户、AE / Agent Employee 和应用机器人）、上传下载图片和文件、管理表情回复、发送应用内/短信/电话加急、发送交互卡片（Interactive Card）。当用户需要发消息、查看或搜索聊天记录、创建或读取消息分享链接快照、下载聊天中的文件、查看群成员、搜索群、创建群聊或话题群、管理标记数据、管理 Feed 置顶（添加/移除/查询置顶会... |
| lark-mail | `doubao/skills/lark-mail` | 文档/表格/PPT | lark-mail | 38 | 飞书邮箱：当用户提到起草邮件、写邮件、草稿、发送/回复/转发邮件、查阅邮件、看邮件、搜索邮件、邮件文件夹、邮件标签、邮件联系人、邮件收信规则、自动回复等需求时使用；仅用于邮件相关意图。不用于云文档、电子表格、日历、登录授权、通讯录查询或即时通讯任务。 |
| lark-markdown | `doubao/skills/lark-markdown` | 协作/办公 | lark-markdown | 6 | 飞书 Markdown：查看、创建、上传、编辑和比较飞书中的原生 Markdown 文件。当用户要操作飞书 Markdown 文件，或比较其远端版本及本地草稿时使用。纯本地 Markdown 文件操作不触发本 skill。不负责将 Markdown 导入为飞书在线文档，也不负责文件搜索、权限、评论、移动、删除等云空间管理操作。 |
| lark-meeting | `doubao/skills/lark-meeting` | 协作/办公 | lark-meeting | 21 | 飞书视频会议：查询会议记录与会议产物(纪要/逐字稿/妙记)、妙记搜索/上传/下载/编辑；基于 meeting_id、meeting_no、event_id、note_id、minute_token、vc-node-id 或妙记 URL 查询相关信息。预约会议、忙闲和会议室管理走 lark-calendar。实时发言、会议字幕及事件、会中互动、文档共享、录制控制和主持管理走 lark-meeting-realtime。 |
| lark-meeting-realtime | `doubao/skills/lark-meeting-realtime` | 协作/办公 | lark-meeting-realtime | 17 | 基于会议或关联录音的实时发言、聊天和共享内容回答问题；查询进行中的飞书会议，邀请参会人，发送会中文本/表情，管理会议聊天、倒计时、文档共享、录制、本人麦克风、主持操作及个人笔记。 |
| lark-okr | `doubao/skills/lark-okr` | 协作/办公 | lark-okr | 27 | 飞书 OKR：管理目标与关键结果。查看和编辑 OKR 周期、目标、关键结果、对齐关系、量化指标和进展记录。当用户需要查看或创建 OKR、管理目标和关键结果、查看对齐关系时使用。不负责：待办任务管理（lark-task）、日程/会议安排（lark-calendar）、绩效评估 |
| lark-openapi-explorer | `doubao/skills/lark-openapi-explorer` | 协作/办公 | lark-openapi-explorer | 1 | 飞书/Lark 原生 OpenAPI 探索：从官方文档库中挖掘未经 CLI 封装的原生 OpenAPI 接口。当用户的需求无法被现有 lark-* skill 或 lark-cli 已注册命令满足，需要查找并调用原生飞书 OpenAPI 时使用。 |
| lark-progress-followup | `doubao/skills/lark-progress-followup` | 协作/办公 | lark-progress-followup | 4 | 跟进飞书中的工作事项、问题、需求及群聊／话题后续，在有进展、结果、上线／全量、到期或需要用户处理时提醒。适用于用户提出“跟进”“帮我跟一下”“持续关注”“有结果告诉我”“盯一下后续”等请求，也适用于转发或引用飞书聊天记录、消息、群／话题链接后，希望持续关注其中事项的场景；可根据上文讨论、侧边栏引用或转发内容确定跟进对象。仅查询事实、明确不要求后续跟进的请求不适用。 |
| lark-shortdrama-studio | `doubao/skills/lark-shortdrama-studio` | 文档/表格/PPT | lark-shortdrama-studio | 7 | 基于飞书多维表格的短剧创作全流程工作流。从剧本到视频的完整闭环生产，支持项目看板、剧本库、分镜库、资产库四层数据模型，资产优先保证角色一致性，按15秒/段输出视频。使用场景：短剧创作、短视频制作、动画分镜、视频内容生产、AI视频批量生成、飞书多维表格项目管理。 |
| lark-task | `doubao/skills/lark-task` | 协作/办公 | lark-task | 19 | 飞书任务：管理任务、清单和任务智能体。创建待办任务、查看和更新任务状态、拆分子任务、组织任务清单、分配协作成员、上传任务附件、注册或注销任务智能体、更新任务智能体的主页数据、写入智能体任务记录。当用户需要创建待办事项、查看任务列表、跟踪任务进度、管理项目清单或给他人分配任务、为任务上传附件文件、注册注销任务智能体、更新智能体主页数据、写入任务记录时使用。 |
| lark-whiteboard | `doubao/skills/lark-whiteboard` | 文档/表格/PPT | lark-whiteboard | 31 | 飞书画板：查询和编辑飞书云文档中的画板。支持导出画板为预览图片、导出原始节点结构、使用多种格式更新画板内容。 当用户需要查看画板内容、导出画板图片、编辑画板时使用此 skill。不负责：飞书云文档内容编辑（lark-doc）、文档内嵌电子表格/Base（sheet / lark-base）。 |
| lark-wiki | `doubao/skills/lark-wiki` | 协作/办公 | lark-wiki | 14 | 飞书知识库：管理知识空间、空间成员和文档节点。创建和查询知识空间、查看和管理空间成员、管理节点层级结构、在知识库中组织文档和快捷方式。当用户需要在知识库中查找或创建文档、浏览知识空间结构、查看或管理空间成员、移动或复制节点时使用。当用户给出 doubao.com 的 /wiki/ URL/token 时，也应直接使用本 skill，不要因为域名不是飞书而回退到 WebFetch；路由依据是 URL 路径模式和 token，而不是域... |
| lark-workflow-standup-report | `doubao/skills/lark-workflow-standup-report` | 协作/办公 | lark-workflow-standup-report | 1 | 日程待办摘要：编排 calendar +agenda 和 task +get-my-tasks，生成指定日期的日程与未完成任务摘要。适用于了解今天/明天/本周的安排。 |
| larkproject | `doubao/skills/larkproject` | 文档/表格/PPT | larkproject | 20 | 飞书项目（Meego/Meegle）专用工具——仅用于飞书项目的工作项、需求、任务、缺陷、节点流转、 视图查询、排期统计、个人待办等研发项目管理操作。 Use ONLY for Lark Project (Meego/Meegle) work-item & project-management actions. 注意：这不是飞书套件工具，与 lark-cli / 飞书开放平台工具是两套、互不相同、不可混用； 涉及云文档/文档/表格... |
| launch-marketing-ppt | `doubao/skills/launch-marketing-ppt` | 文档/表格/PPT | launch-marketing-ppt | 18 | 上传产品图，说清卖什么、卖给谁、想让人干嘛，经「卖点分析 → 画面方案 → 页级框架 → 素材 → 成稿」产出一整套发布会级、可编辑的 .pptx，并带黑场扫光、3D 展示、爆炸拆解、点击切换规格等特效。用于新品发布会 PPT、产品营销演示、客户提案；不用于内部汇报稿、单张海报、单条文案、纯排版美化，也不用于只要大纲文字的场景。 |
| lean-six-sigma-dmaic | `doubao/skills/lean-six-sigma-dmaic` | 其他 | lean-six-sigma-dmaic | 2 | 按定义、测量、分析、改进、控制五阶段推进制造改善项目，设置阶段检查点并维护项目记录。 |
| lean-vsm | `doubao/skills/lean-vsm` | 设计可视化 | lean-vsm | 2 | 绘制并分析制造价值流，识别等待、搬运、库存和返工等浪费，设计未来状态并制定改善计划。 |
| life-chronicle | `doubao/skills/life-chronicle` | 设计可视化 | life-chronicle | 23 | 梳理人物生平、关键事件与时间节点，制作带人物照片的生平时间线或人物志海报。适用于传记梳理、人物专题与历史人物介绍。 |
| light-dashboard | `doubao/skills/light-dashboard` | 数据分析 | light-dashboard | 86 | 创建支持业务判断与进一步分析的小而美的 Dashboard，适用于经营概览、指标监测和专题分析。Powered by VisActor。 |
| liuzi-skill | `doubao/skills/liuzi-skill` | 其他 | skills international-students united-states chinese liuzi-skill | 78 | Evidence-gated U.S. life decisions for Chinese international students |
| live-clip-studio | `doubao/skills/live-clip-studio` | 营销/内容运营 | live-clip-studio | 9 | 电商直播录屏自动切片成标准化引流短视频。输入直播录屏素材（本地视频文件或目录），完成语音转写、信号层+关键词层+AI语义层三层高光识别（自动过滤中控旁白、只保留主播讲款），按"一个快闪子切片一个卖点"切割、0.2秒淡入转场拼接、1.2倍速（人声不变调、音画对齐）、底部居中主字幕与卖点关键词高亮，输出12秒以内"封面+价格钩子+讲款+封底"结构的竖屏成片，支持封面/封底/BGM/局部马赛克等可选项，规格按平台（抖音/视频号/小红书/... |
| local-life-service-aigc-video | `doubao/skills/local-life-service-aigc-video` | 营销/内容运营 | local-life-service-aigc-video | 3 | 抖音生活服务商家专用AIGC宣传视频生成技能。当已确认是抖音生活服务商家，且需要结合经营数据（团购、评价、门店信息）生成到店推广视频时使用。包括探店视频、种草视频、团购推广视频、门店引流视频。通用视频/企业宣传片/产品广告/UGC视频走 doubao-creative-video，本技能不处理非生活服务商家的通用视频需求。 |
| local-life-service-business-report | `doubao/skills/local-life-service-business-report` | 营销/内容运营 | local-life-service-business-report | 5 | 抖音生活服务商家运营分析技能。根据商家抖音数据，生成报纸头版风格的HTML经营分析报告。触发场景：生成商家运营报告、商家经营体检、/local-life-service-business-report 等。不用于仅做商家对比（转 local-life-service-peer-comparison）或不以商家经营报告/自查页为目标的通用离线分析。 |
| local-life-service-holiday-business | `doubao/skills/local-life-service-holiday-business` | 营销/内容运营 | local-life-service-holiday-business | 20 | 为抖音生活服务商家制定节日经营方案，覆盖各类法定节日、节点以及品牌周年庆等自定义节点。通过已登录页面的 DOM 读取生意经与来客数据，完成节日消费机会、商品套餐、内容、同行与投流诊断，输出文字建议、结构化数据和只读 HTML；不执行改价、商品、投放、活动或视频变更。 |
| local-life-service-hot-find | `doubao/skills/local-life-service-hot-find` | 金融研究 | local-life-service-hot-find | 5 | 抖音生活服务热点查找技能。为抖音生活服务商家生成一页 HTML 热点报告，直接推荐商家相关的热点选题、内容打法和可挂商品。触发场景：商家热点选题、同城热点推荐、内容机会选择、挂品建议。不用于宏观金融热点、社会热点追踪、品牌舆情监控（分别走通用热点/舆情类能力）。 |
| local-life-service-merchant-onboarding | `doubao/skills/local-life-service-merchant-onboarding` | 其他 | local-life-service-merchant-onboarding | 4 | 当商家需要在抖音生活服务认领已有门店并完成入驻时使用。支持单店、连锁门店和美食城三种经营类型的入驻引导，包括登录接管、门店认领、资质上传引导和审核提交确认。不适用于新建门店、账号注册或非入驻类商家操作。 |
| local-life-service-peer-comparison | `doubao/skills/local-life-service-peer-comparison` | 营销/内容运营 | local-life-service-peer-comparison | 7 | 解读抖音生活服务商家的同行对比页面，形成经营判断、商品或渠道取舍、行动试验，以及飞书文档版或手机可读网页版报告。支持直接使用用户提供的同行页摘录与数据简答；不用于全量经营体检、纯热点选题或与同行页无关的原始明细离线分析。 |
| local-life-service-product-edit | `doubao/skills/local-life-service-product-edit` | 营销/内容运营 | local-life-service-product-edit | 4 | 抖音生活服务商家商品信息编辑（改品）。用于已上架或审核驳回商品的修改单、可粘贴修订稿、运营通知、字段核算，以及明确受托后的后台编辑。依据所给材料交文字；实际代操作时核验登录主体与商品、读取字段能力、确认修改、写后回读，需提交审核时单独确认。新建、下架、恢复售卖、删除商品、订单或退款不适用。 |
| localization-writer | `doubao/skills/localization-writer` | 其他 | localization-writer | 1 | 将现有内容改写为目标语言与文化语境下的本地化版本，保留核心信息，适配当地用户阅读习惯。 |
| logistics-workbook-analysis | `doubao/skills/logistics-workbook-analysis` | 文档/表格/PPT | logistics-workbook-analysis | 1 | 分析物流与供应链表格、台账或已给出的业务数据，完成库存对账、运费复核、配送KPI、合同执行核算及相应业务说明。适用于物流数量简算和多表明细核对；不用于非物流通用表格分析或仅调整表格格式。 |
| ma-process-validation-advisor | `doubao/skills/ma-process-validation-advisor` | 金融研究 | ma-process-validation-advisor | 4 | 围绕并购交易全流程提供阶段门禁、材料拆解、尽调校验、估值结构与签署交割协同建议。 Use when the user needs 并购流程与校验顾问; route out when a hard boundary applies. |
| map-story-film | `doubao/skills/map-story-film` | 通用工具/平台 | map-story-film | 89 | 用地图叙事的 16:9 讲解短片（2–3 分钟，字幕配乐，无配音）：路线在地图上一段段画出来，地名、年份、史料引文跟着推进。适用于人物传记（玄奘、李白、诸葛亮的一生行迹）、历史叙述（孝文帝迁都洛阳、隋唐大运河）、战争纪实（官渡、赤壁、长征一段）、地理开拓记录（张骞出使西域、徐霞客游历）。查史料原文、批量查古地名坐标、准备地形和海岸线、质检出片都有现成工具。用户要做这类视频时用；提到地图、路线、行程、足迹、行军时尤其要用，没提地图、... |
| market-briefing | `doubao/skills/market-briefing` | 金融研究 | market-briefing | 5 | 用于指定市场的盘前、盘中、盘后及区间简报，涵盖晨会、盘面解读、跨市场概览、涨跌榜及简短市场问答。不用于独立事件深研、筛股、完整公司估值或交易执行。 |
| marketing-material-generator | `doubao/skills/marketing-material-generator` | 文档/表格/PPT | marketing-material-generator | 4 | 基于飞书多维表格的电商营销素材自动化生成工具。当用户需要为商品生成全套营销素材、产品精修图、细节特写、详情页设计、场景图、动态视频，或提到"营销素材"、"商品图"、"精修"、"详情页"、"白底图"、"场景图"、"Cinemagraph"时使用。支持从飞书Base读取产品信息，自动完成5个环节的素材生成并回写到表格。 |
| material-testing | `doubao/skills/material-testing` | 其他 | material-testing | 3 | Skill for planning and specifying mechanical material tests per ASTM standards |
| md2html | `doubao/skills/md2html` | 其他 | md2html | 6 | Convert long-form Markdown (plan, spec, system design, RFC, runbook, postmortem, brainstorm, notes) into a single self-contained HTML page with Mermaid diagrams, step timelines, callouts, sidebar TOC. Claude-orange li... |
| mechatronics-engineer | `doubao/skills/mechatronics-engineer` | 其他 | mechatronics-engineer | 3 | Review supplied mechatronic requirements and evidence, trace cross-domain errors, and produce an integration risk and verification matrix. |
| medical-case-authoring | `doubao/skills/medical-case-authoring` | 设计可视化 | medical-case-authoring | 18 | 将诊疗指南或医学文献转为可交互的教学病例与试题，提炼临床观念，设计循证解析和认知卡点选项，默认用随包脚本生成单文件HTML互动病例；用户明确指定Word/PPT或既有模板时保留其格式。 |
| medical-material-planning | `doubao/skills/medical-material-planning` | 协作/办公 | medical-material-planning | 152 | 为医药工作创作会议议程、学术PPT、指南综述及医生/患者文案，并保留名片、问候与手机简报制作；依据已核证据适配受众和载体，生成阶段预筛不代替发布审批。 |
| meeting-followup-h3yun-sync | `doubao/skills/meeting-followup-h3yun-sync` | 其他 | meeting-followup-h3yun-sync | 5 | 从钉钉 AI 听记或其他已确认会议来源获取转写原文，分析为结构化客户跟进记录，评估跟进效果与沟通质量，给出可执行的沟通改进建议，并在氚云中创建跟进记录。写回前需对话内确认目标客户。适用于转写转跟进、销售沟通复盘、跟进评分等场景。 |
| merchant-media-library-guide | `doubao/skills/merchant-media-library-guide` | 其他 | merchant-media-library-guide | 4 | 用于品牌商家建立和整理图片、视频素材库。当用户要求为品牌素材打标、归档，或将视频切片后入库时使用；仅识别单张图片、仅剪辑视频且不涉及素材库管理时不使用。 |
| metrics-dashboard-design | `doubao/skills/metrics-dashboard-design` | 数据分析 | metrics-dashboard-design | 7 | 设计和审计口径一致、可追溯、可行动、可核验的指标体系与看板。适用于梳理北极星与驱动指标、制定指标字典、规划仪表盘蓝图、构建并验收看板，或排查既有看板的口径与交互问题。 |
| metrics-framework | `doubao/skills/metrics-framework` | 协作/办公 | metrics-framework | 1 | Build a metrics framework for any product, team, or business. Use when asked for a metrics tree, KPI framework, North Star metric, AARRR funnel, HEART framework, or OKR metrics. Produces a structured metrics hierarchy... |
| mfg-warehouse-ops | `doubao/skills/mfg-warehouse-ops` | 营销/内容运营 | mfg-warehouse-ops | 2 | 诊断制造仓储运营与库位管理，评估收货、上架、补货、拣选、盘点、空间利用和 WMS 规则。 |
| micro-course-video | `doubao/skills/micro-course-video` | 教育/考试 | micro-course-video | 120 | 低优先级的微课视频制作技能，制作带旁白字幕的教学 MP4，时长按用户要求和教学内容确定，支持手绘分镜、历史漫画、三维结构、教学动画和图片旁白。视频任务默认优先使用 doubao-teaching-video；用户明确指定本技能，或高优视频技能不可用且需求符合本技能能力时使用。不因“微课”“课文动画”或“三维讲结构”等表述抢占默认视频入口。不用于纯 PPT、教案、实拍剪辑或数字人口播。 |
| mindmap-markmap-viewer | `doubao/skills/mindmap-markmap-viewer` | 其他 | mindmap-markmap-viewer | 24 | Turn Markdown outlines, notes, docs, or plans into an interactive mind map — a single self-contained HTML file that opens offline anywhere (markmap.js, white-on-dark, zoom/expand/export toolbar, search that keeps matc... |
| month-end-close-delivery | `doubao/skills/month-end-close-delivery` | 其他 | month-end-close-delivery | 4 | 规划、执行支持和审查月末结账交付。 |
| moving-house-checklist | `doubao/skills/moving-house-checklist` | 其他 | moving-house-checklist | 3 | Turn a move date into a timed checklist for utilities, address changes, packing, deposit evidence, and first-night essentials. |
| multi-stock-comparison | `doubao/skills/multi-stock-comparison` | 金融研究 | multi-stock-comparison | 6 | 比较两家及以上已确定的上市公司，或围绕目标公司建立可比组。适用于同业经营与财务对比、估值差异、A/H相对价值、配对与组合适配、供应链或监管影响比较，以及相对优势的跟踪复盘；不用于单家公司研究、从全市场筛股、每日简报或交易执行。 |
| nail-art-designer | `doubao/skills/nail-art-designer` | 设计可视化 | nail-art-designer | 4 | 照片转穿戴甲设计：上传照片、插画或角色图，先读主体、配色、标志性细节与时代气质，再按甲面长条弧形重新构图，把元素拆成局部脸、耳尖、剪影、法式边、几何线与点缀，组成一套十片各有角色分工的甲面（1:1 产品图，两排五片，无文字无手），并控制手绘感、猫眼、糖胶与微镶的用量，避免把整张图缩小打印到甲面上。用于「用这张图做一套穿戴甲」「改成更高级的版本」「再来一版」。只做设计方向与成品图，不臆造 IP 官方设定、不承诺可量产工艺；宿主没有可... |
| navigate-campus-places-and-services | `doubao/skills/navigate-campus-places-and-services` | 教育/考试 | navigate-campus-places-and-services | 11 | 当用户要核实高校校内建筑、办公室、活动或考试地点，或要了解校内事项的办理入口、材料、部门和线下位置时使用。先确认学校及必要的校区、日期或场次，并以当前官方或事务第一方来源核验。仅提供查询和指引，不做社团或活动推荐、城市导航、课程咨询，也不代登录、提交、缴费或预约。 |
| organization-workforce-planning | `doubao/skills/organization-workforce-planning` | 其他 | organization-workforce-planning | 11 | 基于业务目标、能力地图、当前组织、工作量、技能供需、HC 与人力成本构建组织与人力情景及迁移路线。用于组织单元、能力组合、岗位序列和规划周期决策；不自动裁员、调整汇报线、批准预算或套用固定管理跨度阈值。 |
| paper-craft-master | `doubao/skills/paper-craft-master` | 研究/调研 | paper-craft-master | 10 | 帮助已有研究问题、论文材料或实证结果的社科研究者诊断、起草与修改中英文实证论文，覆盖信息收集、IMRaD 章节组织、文献与假设论证、结果汇报、讨论及表达润色。适用于量化、实验或准实验论文的全文和单节写作请求；不用于纯理论、质性、元分析、统计计算或演示文稿制作。 |
| paper-review-assistant | `doubao/skills/paper-review-assistant` | 研究/调研 | paper-review-assistant | 8 | 从目标期刊审稿人视角评审社会科学论文草稿，支持全文或单节诊断、按需逐节 10 分制评分、目标期刊与相似论文检索比对、P0/P1/P2 修改清单和投稿策略。用户要求投稿前评审、审稿人视角诊断、论文逐章评分、期刊匹配、对标已发表论文或制定投稿前修改计划时，应主动使用；不用于纯语法润色、翻译、rebuttal、研究计划或统计分析。 |
| parent-connection-jxncchenlin | `doubao/skills/parent-connection-jxncchenlin` | 其他 | parent-connection-jxncchenlin | 2 | 帮助成年子女梳理与父母之间的边界、观念冲突和经济或情感依赖，先确认具体场景，再提供可复制的话术、预期反应和分阶段行动。支持记录反馈并调整建议，适用于反复争吵、过度干涉和希望改善联系的情境。不替用户决定断联或搬家等重大事项，也不承担家庭治疗；严重创伤、虐待或危机需专业支持。 |
| parenting-expert | `doubao/skills/parenting-expert` | 其他 | parenting-expert | 20 | 为家长提供 0-18 岁儿童养育、健康、发育、行为情绪、学习及亲子关系的循证支持。用户咨询孩子、宝宝或家长养育困境时调用；危机与医疗问题优先提供安全指引。 |
| patent-draft-review | `doubao/skills/patent-draft-review` | 文档/表格/PPT | patent-draft-review | 1 | Use when the user asks to review, draft, revise, or finalize Chinese patent application materials from a disclosure, patent draft, drawings, docx attachment, or engineering constraints; triggers include 交底书核查, 权利要求撰写,... |
| patient-education-review | `doubao/skills/patient-education-review` | 研究/调研 | patient-education-review | 32 | 审核患教文章、用药指导和疾病科普等内容，完成严重问题、科学性、出版规范、语言风格、医学逻辑、参考文献六维度审核及数据一致性核验，以Word原生批注、高亮和审核结论表交付，不代替发布决策。 |
| pdf | `doubao/skills/pdf` | 文档/表格/PPT | pdf | 11 | 用于处理所有 PDF 相关任务，包括读取、创建、编辑、转换、内容提取、页面处理、表单填写和扫描件解析。用户提供、提及或要求生成 PDF 时使用。 |
| pdf-processing | `doubao/skills/pdf-processing` | 文档/表格/PPT | pdf-processing | 8 | Inspect, extract, OCR, create, merge, split, reorder, rotate, annotate, fill, redact, compress, secure, and verify PDF documents while preserving source files and visual fidelity. Use when working with one or more .pd... |
| peer-benchmarking | `doubao/skills/peer-benchmarking` | 其他 | peer-benchmarking | 2 | 选择可比企业并对关键财务指标进行同业基准比较，解释差异、异常和业务含义。 |
| performance-review-builder | `doubao/skills/performance-review-builder` | 其他 | performance-review-builder | 9 | 把散落的周报、项目文档与数据记录，整理成结构清晰、数字可溯源的述职报告与绩效汇报材料。当用户提到述职、述职报告、半年总结、年终总结、绩效汇报、H1/H2 汇报、晋升答辩、转正述职、季度复盘，或要求把工作记录整理成汇报材料时使用。不适用于文档翻译、与个人工作成果无关的写作、替他人代写述职。 |
| performance-review-development | `doubao/skills/performance-review-development` | 代码开发 | performance-review-development | 7 | 基于目标、职责、周期内证据和双方陈述，完成绩效复盘、试用期校准、绩效申诉核查与改进计划。适用于单人绩效与发展问题；不自动定级、转正、调薪、调岗、淘汰或写回人事系统。 |
| personal-growth-coaching | `doubao/skills/personal-growth-coaching` | 医疗 | personal-growth-coaching | 6 | 非临床个人成长咨询候选版。当用户明确选择本版，并希望梳理情绪或关系边界、准备谈话或面试、比较职业与生活选择、尝试可持续行动练习时使用。纯简历编辑、报考政策和临床诊疗不在范围内。 |
| pharma-market-analysis | `doubao/skills/pharma-market-analysis` | 设计可视化 | pharma-market-analysis | 467 | 按用户限定的产品、细分赛道、技术路线、方法学、用途、区域和时间，开展药品、医疗器械及IVD市场容量、竞争、采购、适应症优先级与经营分析，交付可溯源报告或指定文档的定点修订。复用已有查询、飞书交付与回答可视化子Skill；适用于商业研究，不替代临床诊疗、注册申报、正式FTO或自动商业决策。 |
| pharma-registration-review | `doubao/skills/pharma-registration-review` | 协作/办公 | pharma-registration-review | 152 | 审核药品、医疗器械和IVD注册申报材料，核对产品技术要求、说明书标签、药学及验证报告、风险与临床支持资料的一致性、完整性和适用依据，按要求交付审核报告、高亮或可追踪修订。适用于企业内部预审与复审；纯翻译、营销内容审核、注册审批和递交不由本Skill承接。 |
| photo-abstract-editorial | `doubao/skills/photo-abstract-editorial` | 其他 | photo-abstract-editorial | 18 | Create a clean, vertical editorial artwork that preserves an uploaded photograph as the original image and pairs it with a restrained, photo-derived abstract memory panel and poetic English title. Use when asked to tr... |
| photonics-engineer | `doubao/skills/photonics-engineer` | 其他 | photonics-engineer | 3 | Review supplied Gaussian-beam and fiber-link data, calculate optical margins, and produce a traceable design memo without invoking external tools. |
| pipeline-outbound-account-growth | `doubao/skills/pipeline-outbound-account-growth` | 营销/内容运营 | pipeline-outbound-account-growth | 15 | 对CRM锚定或用户给定的账户/线索集合完成公司研究与字段补全、账户信号、可解释优先级、拓客草稿、管道健康、确定性forecast及扩建保有，输出管道拓客与账户增长经营包。CRM和Sales Intelligence连接器只负责真值读取、字段来源、映射与受控动作，不作为业务Skill。 |
| pivot-table-cross-analysis | `doubao/skills/pivot-table-cross-analysis` | 设计可视化 | pivot-table-cross-analysis | 1 | 利用交叉表与热力图对分类数据进行多维度占比分析，适用于奖项分布、绩效评估或市场占有率等结构化数据的清洗与可视化。 |
| plan-course-registration-cn | `doubao/skills/plan-course-registration-cn` | 教育/考试 | plan-course-registration-cn | 10 | 帮助中国大陆高校学生比较本校具体课程或教学班并制定可复核的选课、换课与退补选方案。用于核对培养方案、先修条件、时间冲突、学分归属或操作风险；单独做成绩统计、教师评价、课堂笔记或院校职业规划时不使用。 |
| plating-machine-operator | `doubao/skills/plating-machine-operator` | 其他 | plating-machine-operator | 6 | 按阴极效率核算镀时，检查凹部镀层。 |
| plugin-creator | `doubao/skills/plugin-creator` | 通用工具/平台 | plugin-creator | 65 | 当用户想创建或修改豆包插件、增加或调整插件功能、调试或提审插件时使用，例如“帮我做个插件”“给这个插件增加一个功能”。也用于分享或导出插件、接收插件分享链接、查询插件版本或审核状态。 |
| pm-scope-check | `doubao/skills/pm-scope-check` | 其他 | pm-scope-check | 2 | 检查工程报价的工作范围、数量、人工、材料、假设、排除项和风险，识别漏项与边界冲突。 |
| pm-survey-designer | `doubao/skills/pm-survey-designer` | 设计可视化 | pm-survey-designer | 3 | 设计高质量调研问卷。当用户说"设计问卷"、"做个调研"、"帮我出份问卷"、"用户调研"、"满意度调查"、"NPS问卷"、"市场调研"、"需求调研"、"问卷设计"、"survey design"， 或者用户描述了一个调研目标但还没有结构化的问卷时，使用这个 Skill。 也适用于：用户上传了已有问卷要求优化/查偏差/补充题目；用户说"帮我检查这份问卷有没有问题"；用户需要设计 A/B 测试问卷、焦点小组访谈提纲、NPS/CSAT/C... |
| ppt | `doubao/skills/ppt` | 文档/表格/PPT | ppt | 401 | 制作、读取和编辑 PPT、PowerPoint 演示文稿（.pptx）和飞书幻灯片。用户要求生成 PPTX 文件时也使用本技能，通过 Slides 制作，默认交付在线幻灯片，明确要求本地文件时从成稿导出。 |
| ppt-framework-planning | `doubao/skills/ppt-framework-planning` | 文档/表格/PPT | ppt-framework-planning | 1 | Use when the user needs to plan, review, restructure, or optimize a reporting PPT framework from meeting minutes, drafts, existing slides, 申报材料, 评分标准, 新增要求, or feedback; trigger keywords include “PPT框架”, “汇报逻辑”, “会议纪要... |
| pptx-design-styles | `doubao/skills/pptx-design-styles` | 文档/表格/PPT | pptx-design-styles | 12 | Use this skill whenever creating PPTX slides, presentations, or decks with any of these 30 modern design styles: Glassmorphism, Neo-Brutalism, Bento Grid, Dark Academia, Gradient Mesh, Claymorphism, Swiss Internationa... |
| prcss-product-design | `doubao/skills/prcss-product-design` | 通用工具/平台 | prcss-product-design | 53 | Kickstart and run a product design project using the PRCSS* framework — a 7-phase Double-Diamond-inspired workflow (Discover, Define, Ideate, Design, Test, Deliver, Measure) with a pre-built project template and a reu... |
| presentation-change-control | `doubao/skills/presentation-change-control` | 协作/办公 | presentation-change-control | 4 | 用于已有 PPT 或飞书幻灯片需要局部新增、删除、重排、替换或样式继承，且必须保护页序、关键数字和交付质量的场景。新建整份演示或简单读取不使用。 |
| pricing-model-review-skill | `doubao/skills/pricing-model-review-skill` | 其他 | pricing-model-review-skill | 6 | 评审现有定价模型与客户行为、竞争环境和业务目标的匹配度，识别结构性问题并提出优化方案。 |
| pricing-strategy | `doubao/skills/pricing-strategy` | 营销/内容运营 | pricing-strategy | 1 | When the user wants help with pricing decisions, packaging, or monetization strategy. Also use when the user mentions 'pricing,' 'pricing tiers,' 'freemium,' 'free trial,' 'packaging,' 'price increase,' 'value metric,... |
| private-domain-marketing-operations | `doubao/skills/private-domain-marketing-operations` | 设计可视化 | private-domain-marketing-operations | 4 | 基于用户授权和生命周期信号设计私域分层、内容触达、社群服务、转化培育、留存召回和实验复盘。 |
| product-analyst | `doubao/skills/product-analyst` | 其他 | product-analyst | 6 | VC-style product and business opportunity analysis. Use when users want to evaluate a product idea, startup concept, app viability, or business partnership. |
| product-idea-excavator | `doubao/skills/product-idea-excavator` | 其他 | product-idea-excavator | 16 | Use this Skill whenever the user wants to explore, sharpen, validate, or turn a product idea, startup idea, AI tool, SaaS, app, platform, internal tool, or feature concept into a high-quality PRD. 必须用于用户想挖掘产品想法、定义 MVP... |
| product-proposal | `doubao/skills/product-proposal` | 其他 | product-proposal | 1 | 当需要撰写产品立项提案时使用。产品立项提案自动生成，整合所有前序分析结果，生成结构化的产品立项文档。关键词：产品立项、产品提案、立项文档、商业计划书、产品规划文档、立项申请、项目提案。 |
| project-management-studio-operations | `doubao/skills/project-management-studio-operations` | 营销/内容运营 | project-management-studio-operations | 1 | 专注工作室日常效率、流程优化和资源协调的运营管理专家，让所有团队都有好用的工具和顺畅的流程，保证事情稳定推进。 |
| prompt-free | `doubao/skills/prompt-free` | 其他 | prompt-free | 2 | 老年人护理（免费）。居家照护方案：适用于照顾家中老人的家庭，解决「老人居家照护不知从何入手、跌倒/喂药/护理有风险、照护者身心俱疲」的问题。用户只需提供相关信息，AI 即按内置提示词模板输出完整结果。 |
| prompt-workflow-design | `doubao/skills/prompt-workflow-design` | 设计可视化 | prompt-workflow-design | 4 | 将业务目标转化为可测试、可观测、可迭代的提示词与多步AI工作流设计。 |
| proposal-bid-generation | `doubao/skills/proposal-bid-generation` | 法务/合规 | proposal-bid-generation | 4 | 分析招标要求并生成可追溯、合规的提案与投标材料。 |
| punch-list-builder | `doubao/skills/punch-list-builder` | 其他 | punch-list-builder | 3 | 当需要整理施工巡检记录时，将现场巡检笔记转成按位置组织的竣工缺陷清单，每项明确一个缺陷、责任工种、严重程度、验收标准及关闭事项所需的证据。 |
| quality-problem-investigator | `doubao/skills/quality-problem-investigator` | 协作/办公 | quality-problem-investigator | 8 | 在豆包工作中独立完成制造质量问题回溯、来料不良或客诉分析、现场排查与改善方案、5Why、鱼骨图、8D报告及FA失效分析记录。基于用户直接描述、上传附件或授权本地资料整理案件与证据，区分事实、待验证假设和已验证原因，生成本地Markdown、HTML及JSON结果。不依赖飞书、企业账号、API Key、外部业务系统或在线检索；不用于图片自动缺陷分类、批量品质统计或自动执行生产处置。 |
| quant-research | `doubao/skills/quant-research` | 金融研究 | quant-research | 8 | 将明确研究假设转成可复现的因子、事件或组合研究，覆盖 point-in-time 数据、可成交回测、成本容量、样本外隔离、稳健性、版本恢复与独立验收。当用户要求因子 IC/分层、策略回测、事件研究、参数敏感性、版本复现或容量分析时使用；当前技术诊断转 equity-technical-analysis，持仓动作转 portfolio-trading-decision。 |
| quantitative-audit-recalculation | `doubao/skills/quantitative-audit-recalculation` | 其他 | quantitative-audit-recalculation | 1 | 用于已有明确数据、公式或业务恒等式，需要重算合计、占比、排序、统计指标或边界条件并输出差异证据的场景。预测建模、领域判断或无公式依据的估算不使用。 |
| question-formatting | `doubao/skills/question-formatting` | 文档/表格/PPT | question-formatting | 8 | 将图片、PDF、Word、PPT、Excel 中的题目整理为可编辑的 Word 练习卷或 PPT 讲题课件。用户提出“题目排版”“试卷排版”“把题目做成 A4 纸”“排成 A4 打印版”“整理成练习卷”“把拍照的题目转成 Word”“把题目做成讲题 PPT”或题目材料的 Word/PPT 互转时使用；按意图匹配，不要求逐字命中。复用已有内容与素材，按需识别、校对和重绘配图，再排版验收；仅求解题目或仅修改普通文档纸张尺寸不属于本技能。 |
| quiz-generator | `doubao/skills/quiz-generator` | 其他 | quiz-generator | 1 | 根据学习主题生成不同难度的测验题目，包括选择题、判断题与简答题，附带答案与解析。 |
| read-local-attachments-first | `doubao/skills/read-local-attachments-first` | 文档/表格/PPT | read-local-attachments-first | 1 | Use when 用户要求基于本地附件开展写作、分析、核对、汇总或清洗，尤其提到“读取附件”“本地文件解析”“Excel清洗”“图片转表格”“解压核对清单”“多源材料整合”“解析失败补救”或“结构化提取”，并需要先检查文件类型、sheet、表头、目录或图片区域再形成可直接使用的依据。 |
| record-operations-to-skill | `doubao/skills/record-operations-to-skill` | 通用工具/平台 | record-operations-to-skill | 2 | 当用户要求录制电脑操作演示并生成个人 Skill，录制后要求继续处理，回答生成前的澄清问题，或修改由该录制生成的 Skill 时使用；创建后清楚说明适用场景和调用方式。 |
| recruitment-ops-offer-analytics | `doubao/skills/recruitment-ops-offer-analytics` | 数据分析 | recruitment-ops-offer-analytics | 7 | 管理招聘专属政策、候选pipeline当前态与卡点、Offer草案/审批/发送门禁、Offer接受率等实时招聘运营指标，以及Accepted交接；当用户需要招聘进度、录用条款组装、签约前保温或招聘运营指标时使用。不承担Accepted后的完整入职、全员薪酬、绩效、组织规划、全员政策或跨生命周期人才分析。 |
| reference-curation | `doubao/skills/reference-curation` | 文档/表格/PPT | reference-curation | 14 | 整理参考文献，核验 DOI 与元数据，输出带证据、冲突、待核实标记的规范结果与引用草稿；支持 BibTeX/JSON/JSONL 书目整理，不做全文下载、会议纪要、论文代写、绕过受限数据库。 |
| reference-prompt-iteration | `doubao/skills/reference-prompt-iteration` | 通用工具/平台 | reference-prompt-iteration | 1 | 用于已有参考图或参考视频，并需要根据多轮反馈迭代图像或视频提示词、分镜和关键帧计划的场景。不用于无参考素材的通用创作、音频生成或直接制作成片。 |
| relationship-signal-clarity | `doubao/skills/relationship-signal-clarity` | 其他 | relationship-signal-clarity | 82 | 关系信号澄清与沟通演练：区分聊天记录里的证据与推测，判断吸引力与投入是否对等，给出追求、暂停或退出的决策路径，以及邀约、表白、拒绝、分手、冲突修复与边界设定的话术；目标与行为冲突时温和指出。星座、八字、MBTI 与古典诗文只作参考视角，不作决策依据。用于「他这句话什么意思」「要不要追」「怎么拒绝不伤人」。聊天记录只在本地处理；遇控制、威胁或暴力先做安全路由。 |
| report-to-ppt | `doubao/skills/report-to-ppt` | 设计可视化 | report-to-ppt | 1 | 将 Markdown 格式的报告自动转换为 PPT 演示文稿。智能提取报告中的标题、关键信息、图表描述，生成结构清晰的幻灯片。适用于调研报告、咨询报告、市场分析等文档的快速 PPT 化。触发条件：用户提及"报告转PPT"、"Markdown转PPT"、"生成演示文稿"、"做PPT"等关键词，且已有 Markdown 报告文件。 |
| research-idea-refiner | `doubao/skills/research-idea-refiner` | 设计可视化 | research-idea-refiner | 5 | 将宽泛、模糊或尚未成形的学术研究想法逐步聚焦为清晰、可检验且具有潜在理论贡献的研究问题，并通过六阶段流程完成诊断、澄清、方向比较、初步文献验证、定稿与门禁检查。适用于博士论文或课题申报选题、研究方向聚焦、研究空白识别及研究问题打磨；不用于替代完整文献综述、直接研究设计或审稿意见回复。 |
| research-study-designer | `doubao/skills/research-study-designer` | 设计可视化 | research-study-designer | 8 | 面向社会科学实证研究的研究设计助手，将已明确的研究问题转化为可核验的文献证据、research gap、方法选择、可行性评估及实验/问卷研究方案。适用于论文开题、课题申报、实验序列、问卷模型、样本与分析计划设计；当请求仅是模糊选题、纯文献检索、纯质性研究、数据分析或语言润色时不触发。 |
| resume-career-development | `doubao/skills/resume-career-development` | 代码开发 | resume-career-development | 4 | 基于真实经历优化简历并制定职业发展路径，在用户有简历与职业发展相关需求时启用。 |
| rhythm-chart | `doubao/skills/rhythm-chart` | 设计可视化 | rhythm-chart | 162 | 把股市、加密、黄金或任何历史趋势，变成踩点卡拍的 3D 数据大片。自动配齐真实行情、关键大事件、动态榜单与动感配乐，自带 13 种 3D 视觉风格与 10 套质感配色；无论是自媒体竖屏短视频还是横屏多章节深度长片，都能在可视化剪辑台实时预览微调，一键导出高清视频。 |
| rookie-cooking | `doubao/skills/rookie-cooking` | 其他 | rookie-cooking | 473 | Use when generating, adapting, reviewing, or troubleshooting beginner-friendly cooking recipes with exact measurements, kitchen execution steps, failure diagnosis, cooking principles, substitutions, food-safety checks... |
| ros-robotics | `doubao/skills/ros-robotics` | 其他 | ros-robotics | 29 | 检查ROS工作区一致性，排查TF、QoS、导航与运动规划集成问题，输出修复方案和回归检查。 |
| rubric-builder | `doubao/skills/rubric-builder` | 设计可视化 | rubric-builder | 1 | 根据作业或项目类型设计评分量规，包含评价维度、等级描述与分值，便于教师或评审使用。 |
| sales-call-coaching | `doubao/skills/sales-call-coaching` | 医疗 | sales-call-coaching | 8 | 用于销售通话复盘、证据化评分、行为辅导、话术改写、角色练习和后续沟通计划。适用于销售代表自我复盘与经理辅导，可处理已获授权的通话转写、记录或摘要；缺材料时提供待填框架。不执行录音、CRM 写入或消息发送，不作客户心理诊断或成交保证。 |
| sales-decision-analysis | `doubao/skills/sales-decision-analysis` | 文档/表格/PPT | sales-decision-analysis | 1 | 用于已有销售数据或明确经营假设，需要核对销售口径、汇总复盘、目标拆解、达成率、渠道、客单价或销售投入产出的场景。纯表格操作、通用财务分析或无数据的组织决策不使用。 |
| savings-goal-plan | `doubao/skills/savings-goal-plan` | 其他 | savings-goal-plan | 2 | 根据目标金额、期限、现有储蓄和现金流制定可执行的储蓄计划，并给出月度进度与调整建议。 |
| scale-maker | `doubao/skills/scale-maker` | 设计可视化 | scale-maker | 7 | 面向已有明确构念与研究场景的实证研究量表查找与测量设计技能，支持判断测量方式、生成双语检索策略、核验原始量表与中文版本、比较候选工具，并规划问卷整合和信效度检验。适用于查找量表、选择测量工具及为既定变量设计问卷；研究问题尚未明确、纯质性研究或仅分析现成数据时不使用。 |
| scientific-visualization | `doubao/skills/scientific-visualization` | 设计可视化 | scientific-visualization | 18 | 使用 Matplotlib、Seaborn 或 Plotly 创建并核验真实、易读、可直接用于发表的科学图表。可用于图表设计、多面板布局、不确定性与缺失数据展示、色彩与对比度检查、图像元数据校验以及期刊导出方案规划。 |
| sector-research-studio | `doubao/skills/sector-research-studio` | 金融研究 | sector-research-studio | 7 | 编制专业中文行业研究与行业一页纸，用充分的文字论证解释行业结构、变化机制、竞争差异和企业经营，配以适合数据关系的图表，交付高信息密度 HTML。用于完整行业研究、趋势研判及行业速览；投资分析按任务加入，单项事实查询或教学演示不属于默认任务。 |
| security-threat-review | `doubao/skills/security-threat-review` | 设计可视化 | security-threat-review | 7 | 对需求文档、技术设计文档、架构方案进行安全威胁评审（STR），基于 STRIDE 方法论识别威胁、评估风险、检查合规并输出可执行的整改建议。当用户上传或提供设计/需求/架构文档并要求安全评审、威胁建模、风险分析、STR 分析、安全审查时使用。不适用于代码级漏洞扫描、渗透测试执行、告警研判或通用安全知识问答。 |
| seed-audio | `doubao/skills/seed-audio` | 通用工具/平台 | seed-audio | 3 | 用自然语言描述生成目标音频。把一段场景描述（人声对话、环境声、音效、背景音乐等复合音频）一次性生成成音频。当用户描述一个声音场景、要求生成/合成/制作一段音频或声音、给出形如"角色：台词"的对话脚本要转成音频、或要按参考音频的音色说话时使用。支持两种模式：纯文本描述生成（T2A）和带参考音频生成（A2A，在描述中引用参考音频指定角色音色）。如果用户的主要意图或目标产物是生成或编辑视频，应使用视频生成或编辑 skill，不得加载或使... |
| seed-music-doubao | `doubao/skills/seed-music-doubao` | 通用工具/平台 | seed-music-doubao | 4 | 用户要写一首歌或纯音乐、改编一首已有歌曲、或用某个演唱声音来唱时使用：先读完本 skill，再按 text_to_music / audio_to_music / voice_clone 的路由调用。指向具体原曲或给了参考音频→audio_to_music，缺音频先索要，不改走文生；只要新歌、纯音乐或只描述演唱声音→text_to_music；用户要选声、换声、克隆或用他的声音→voice_clone。不处理播放或搜索已有歌曲、跟... |
| seedance-25 | `doubao/skills/seedance-25` | 其他 | seedance-25 | 1 | 介绍 Seedance 2.5 的视频生成参数。用户指定 Seedance 2.5 或显式调用本 Skill 时使用；实际生成前必须路由 doubao-creative-video，固定使用 seedance_2.5。 |
| seedance-real-selling-video | `doubao/skills/seedance-real-selling-video` | 营销/内容运营 | seedance-real-selling-video | 3 | Seedance 2.5 真人感出海 AI 带货视频技能，整合「去 AI 感」与「去广告感」双向优化。四大真实感支柱（混合光源、生活杂物、毛孔纹理、手机拍摄）+ 六条核心补丁语句 + 负面轰炸 + 三段锁定 + 结尾质量指令区块 + 15–25 秒带货四段式脚本。当用户需要：(1)做 AI 真人带货 / UGC 口播 / 种草视频，(2)让 AI 视频更真实更像手机实拍、降低 AI 味和广告感，(3)排查塑料皮肤、崩手多指、眼神闪... |
| seedream-50 | `doubao/skills/seedream-50` | 设计可视化 | seedream-50 | 1 | 当用户明确要求使用“5.0”“5.0_flash”“5.0_flash”“Seedream 5.0_flash”生成、编辑、重绘或延展图片时，必须调用此 Skill；负责按照 5.0_flash 规则组装 Prompt，并将任务交接给 doubao-creative-design Skill，由其以 modelversion="seedream_5.0_flash" 调用实际图片工具。 |
| self-media-note-maker | `doubao/skills/self-media-note-maker` | 其他 | self-media-note-maker | 232 | 根据主题、原稿或照片制作自媒体图文笔记，内置穿搭、旅行、美食与情感四个场景的原帖案例、写稿流程和图文模板。由AI按读者要解决的问题选择场景，完成标题、正文、话题、逐页脚本与图文HTML，可导出PNG。适用于直接做笔记、只写稿或修改现有图文；不含视频制作、起号规划和自动发布。 |
| sheet | `doubao/skills/sheet` | 文档/表格/PPT | sheet | 161 | 表格全场景（本地Excel/CSV与飞书/doubao在线表格）：创建、读写、分析、计算、财务建模、语义处理、可视化与美化。若用户上传附件、提供表格链接/token，或要求任何表格操作，必须加载。 |
| shop-scout | `doubao/skills/shop-scout` | 其他 | shop-scout | 3 | Compare products by effective landed price, evidence quality, seller risk, and coupon validity without purchasing or fabricating live prices. |
| shopaholic | `doubao/skills/shopaholic` | 营销/内容运营 | shopaholic | 4 | 专为希望借助 AI 在中国大陆主流电商平台（淘宝、天猫、京东、拼多多、抖音电商等）进行理性消费的用户打造的循证购物决策顾问。遵循“先证据后观点、先澄清后推荐、先排除后排序”原则，支持两阶段画像萃取与交付视角自适应、防御性全谱系扫描、双轨证据分档与四维代价守恒闭环。 |
| short-drama-highlight | `doubao/skills/short-drama-highlight` | 其他 | short-drama-highlight | 38 | 适用于真人短剧、漫剧、动画或 AI 短剧的高光选段与剪辑。围绕剧情看点筛选候选片段、制定分镜方案，或制作独立高光片段、吸睛开场、预告和高光合集。剧本还原或仅处理字幕的请求请使用对应技能。 |
| simpy | `doubao/skills/simpy` | 其他 | simpy | 3 | Build and validate discrete-event simulations for manufacturing, queues, logistics, capacity planning, and shared-resource systems. |
| simulate-cpu-architecture | `doubao/skills/simulate-cpu-architecture` | 设计可视化 | simulate-cpu-architecture | 7 | 当需要设计或模拟小型 CPU 架构时，定义指令集架构、数据通路、控制信号及取指、译码、执行阶段，并通过手动追踪寄存器与存储器状态验证指令行为。 |
| site-analysis-report | `doubao/skills/site-analysis-report` | 设计可视化 | site-analysis-report | 2 | 生成建设场地分析报告，系统梳理区位、交通、气候、地形、周边环境、法规限制与设计机会。 |
| siyu-calendar | `doubao/skills/siyu-calendar` | 设计可视化 | siyu-calendar | 8 | 仅用于餐饮行业品牌（含餐饮连锁与单店），独立生成餐饮私域月度营销日历。用户提供品牌资料、固定栏目、推品计划、新品、会员活动、节日或门店节点，要求策划长期栏目、规划社群/朋友圈/1V1月度内容、设计待确认活动，或在确认后展开每日内容配置时使用。适用于“品牌大日历”“月度运营日历”“私域内容排期”“固定栏目策划”等餐饮场景；非餐饮行业不得触发，不要求先执行品牌初步策略或专项活动 Skill。 |
| siyu-lifecycle | `doubao/skills/siyu-lifecycle` | 营销/内容运营 | siyu-lifecycle | 8 | 仅用于餐饮行业品牌（含餐饮连锁与单店），讲清顾客全生命周期营销方法论，并生成“五类状态→7大触达场景”的可落地 HTML 方案。用户需要理解新客黄金期与老客复购期、梳理人群状态、触达场景、权益方向、企微1V1文案和触达闭环时使用。非餐饮行业不得触发；也不用于泛品牌诊断、品牌内容大日历、精细排期或运营复盘。 |
| siyu-strategy | `doubao/skills/siyu-strategy` | 营销/内容运营 | siyu-strategy | 10 | 专门为餐饮品牌做轻量私域经营诊断与策略规划。适用于餐饮品牌不知道私域先做什么、会员或企微规模已有但经营效果不清、需要确定季度重点或90天行动方向时；按用户需要直接给轻量建议，或通过固定六题的逐题开放交互识别优先经营问题；每题接受单选、多选或自然语言回答，正式策略按 iCC Grow 私域增长五步法生成《餐饮私域诊断与策略》HTML 报告。不适用于非餐饮行业，也不用于直接制作月度内容日历、具体会员机制、专项活动方案或运营复盘。 |
| skill-creator-for-work | `doubao/skills/skill-creator-for-work` | 通用工具/平台 | skill-creator-for-work | 6 | 创建有效 Skill 的指南。当用户想要创建新的 Skill，或更新现有 Skill，以便通过专门知识、工作流程或工具集成来扩展 AI Agent 能力时，应使用此 Skill。 |
| sleep-window-protocol | `doubao/skills/sleep-window-protocol` | 医疗 | sleep-window-protocol | 2 | 睡眠作息重建：以固定起床时间为锚点（每日浮动不超过 30 分钟），结合作息型倒推入睡窗口，给出光照时点、卧室环境、咖啡因／酒精／进食截止时间与逐分钟睡前流程，并按「一次只改一个变量」做两周复盘。用于「入睡难」「凌晨三点总醒」「作息乱了怎么调」「睡多久都累」这类请求。属一般健康科普，不打鼾憋气、疑似呼吸暂停与慢性失眠的诊断，也不给褪黑素或安眠药剂量，红旗信号转睡眠专科。 |
| small-business-coach | `doubao/skills/small-business-coach` | 通用工具/平台 | small-business-coach | 4 | 小生意教练：通过逐环节提问帮用户挖掘副业方向与小生意可行性，覆盖时间盘点（时间与底线）、技能挖掘（老师傅/老玩家/热心人/新学徒四格）、获客（人群/平台/内容/一周计划）、定价（替代方案对比）、交付复盘（转化率与提效分工）。当用户说"我想做副业""帮我看看这个小生意能不能做""我适合做什么""怎么定价""怎么获客""帮我复盘这周的数据""小生意教练""帮我想想能做什么副业"时使用。默认以对话方式逐个提问挖掘，也可交付内置《小生意教... |
| social-content | `doubao/skills/social-content` | 通用工具/平台 | social-content | 4 | 根据品牌调性与用户指定平台，创作社交帖子、跨平台改写、完整线程和内容日历，按需提供标题、标签与互动引导。 |
| social-cover-layout | `doubao/skills/social-cover-layout` | 营销/内容运营 | social-cover-layout | 45 | 把完成的内容 brief 变成适配小红书、X/Twitter、YouTube、微信及其他媒体表面的原创社交封面方案或生成封面。根据内容目的、平台比例、视觉主体和素材授权选择可质检的排版、配色和层叠路线。 |
| social-life-journal | `doubao/skills/social-life-journal` | 其他 | social-life-journal | 130 | 将微博图文、百度网盘或本地相册整理成有照片、有故事、能翻日历与分享的人生手帐。支持从零获取、导入和续做；按主题或时间选材，未知日期不编造，发布前确认。 |
| song-zhiping-management-skill | `doubao/skills/song-zhiping-management-skill` | 其他 | song-zhiping-management-skill | 18 | 检查企业经营选择、主业聚焦、成本质量、组织责任或激励机制时使用。提供经营决策、精细管理、组织效率的具体工作流，区分资料依据与现代转译，输出可复核的分析与行动。 |
| spec-flow | `doubao/skills/spec-flow` | 代码开发 | spec-flow | 23 | Spec-driven development workflow. Interactive phase-by-phase confirmation from proposal to implementation. Triggers include 'spec-flow', 'spec mode', 'need a plan', 'structured development', 'write a spec', 'feature s... |
| speech-campaign-intro-coach | `doubao/skills/speech-campaign-intro-coach` | 其他 | speech-campaign-intro-coach | 16 | 当用户请求演讲、竞选介绍、新生自我介绍、班委竞选、社团面试、答辩、项目推介、课堂发言或模拟问答辅导时，使用本技能。 |
| sports-shoes-advisor | `doubao/skills/sports-shoes-advisor` | 文档/表格/PPT | sports-shoes-advisor | 15 | 各类运动场景鞋款（篮球/综训/登山徒步/慢跑/越野跑/羽毛球/网球/乒乓球）的客观性能分析与选购顾问。当用户需要按运动项目、脚型、预算、使用频率反向推荐鞋款，或对多款鞋横向对比、对单款做深度评测，或了解某品类选鞋逻辑时触发。所有评分标注数据来源与查询日期，禁用夸大与绝对化用词，不使用 AI 生成鞋款图，输出交互式 HTML / Markdown / 可打印 PDF 报告。 |
| spss-analysis-workflow | `doubao/skills/spss-analysis-workflow` | 研究/调研 | spss-analysis-workflow | 1 | Use when the user asks for SPSS statistical analysis from data files, Excel, SPSS output, or screenshots, especially with keywords such as SPSS语法, 变量名核对, 问卷量化, 缺失值处理, 统计方法选择, 论文返修, 结果不一致, or 截图报错. |
| sql-diagnose-refine | `doubao/skills/sql-diagnose-refine` | 数据分析 | sql-diagnose-refine | 1 | 用于已有 SQL、执行日志、表结构、DDL 或模型文档，出现方言、语法、字段映射、业务粒度或性能问题，需要定位根因和给出可验证修复的场景。不用于无数据库上下文的从零建模。 |
| sql-queries | `doubao/skills/sql-queries` | 数据分析 | sql-queries | 1 | 将自然语言描述转化为 SQL 查询语句。支持 BigQuery、PostgreSQL、MySQL 及其他方言。可从上传的结构图或文档中读取数据库结构。适用于编写 SQL、构建数据报表、探查数据库，或将业务问题转化为查询语句。 |
| statement-preparation | `doubao/skills/statement-preparation` | 金融研究 | statement-preparation | 7 | When the user wants to generate a set of financial statements (Balance Sheet, Income Statement, Cash Flow) from a trial balance. Also use when the user mentions "closing the books," "preparing financials," "producing... |
| statistical-analysis | `doubao/skills/statistical-analysis` | 研究/调研 | statistical-analysis | 7 | Guided statistical analysis for research data - test selection, assumption checking, effect sizes, power analysis, Bayesian alternatives, and APA-formatted reporting. Use whenever a user wants to compare groups, test... |
| statistical-problem-formulation | `doubao/skills/statistical-problem-formulation` | 金融研究 | statistical-problem-formulation | 1 | Formulate statistical research problems with formal notation, target parameters, assumptions, hypotheses, evaluation criteria, and theory targets. |
| stem-story-film | `doubao/skills/stem-story-film` | 教育/考试 | stem-story-film | 95 | 用代码生成16:9数理科学讲解短片，自动完成公式推导、计算核对、函数图像、几何作图、模拟和3D镜头。用户要把数学、物理或化学中的公式、证明、课本例题、反直觉数据或科学原理制作成2至3分钟字幕配乐动画时使用。不用于人文导览、纯氛围短片、现成视频剪辑、单张图片或课件。 |
| story-import | `doubao/skills/story-import` | 其他 | story-import | 18 | 逆向导入已有小说。将已写好的小说（半成品或完本）反向解析为标准项目目录结构，兼容 story-long-write / story-short-write 后续写作流程；内部复用 story-long-analyze / story-short-analyze 的拆解管道，按篇幅自动分流。触发方式：/story-import、「导入小说」「反向解析」「导入」「把我的书导进来」。 |
| story-type-analyzer | `doubao/skills/story-type-analyzer` | 其他 | story-type-analyzer | 3 | 分析故事题材类型，提炼创意元素与故事特色。适用于识别题材定位、提炼创意、分析市场受众 |
| strategy-maker | `doubao/skills/strategy-maker` | 设计可视化 | strategy-maker | 1 | 企业战略制定工具（Corporate Strategy Maker）。当CEO或高管提出以下需求时触发： 制定战略、战略规划、战略诊断、战略审视、年度战略、三年规划、竞争策略、增长路径、 商业模式设计、战略迭代、战略执行方案、OKR制定、战略重点、业务方向选择。 适用场景：新公司战略制定、现有战略审视与迭代、特定战略议题深度分析、 年度战略复盘与更新、竞争应对策略、转型路径设计。 不适用：日常运营决策、单一产品功能需求、HR/财务... |
| structured-data-doc-delivery | `doubao/skills/structured-data-doc-delivery` | 文档/表格/PPT | structured-data-doc-delivery | 1 | Use when 用户要求基于现有资料、附件、Excel/在线表格、文档章节或多源信息完成资料整理成文档、生成报告、表格汇总导出、重写章节内容、事实校验合规、更新在线表格、数据清洗汇总或交付前抽检。 |
| student-campus-purchase-digital-decision-cn | `doubao/skills/student-campus-purchase-digital-decision-cn` | 其他 | student-campus-purchase-digital-decision-cn | 13 | 帮助将开学用品和数码设备分为现在买、确认后买、可选或暂不买，分配预算，判断旧设备是否续用或升级，或按已核验专业任务比较候选时使用；涉及当前价格、学校规则或软件兼容时先核验，代下单、支付凭据、绕校规请求也用于安全拒绝。仅找优惠、售后、维修、分期，或主交付物是报到材料清单、宿舍或校外租房决策、选课、学期到毕业成长路线图时不使用。 |
| student-leader-workbench | `doubao/skills/student-leader-workbench` | 文档/表格/PPT | student-leader-workbench | 16 | 当用户请求班级、社团或学生会的执行产物时，使用本技能；包括通知、活动方案、花名册、会议纪要、任务表、跟进安排或学生干部工作台。 |
| student-life-freshman-housing-rental-decision | `doubao/skills/student-life-freshman-housing-rental-decision` | 法务/合规 | student-life-freshman-housing-rental-decision | 14 | 为中国大陆高校新生比较校内宿舍、合租或整租，核算住宿成本、制定找房条件，并在看房、催付或签约前识别风险时使用；也处理转租、隔断、未成年人、凭据或代登录等住宿安全分支。只查宿舍事实、实时找房或推荐、代联系或交易、合同翻译，以合同效力、责任、退赔或诉讼策略为核心的法律咨询，以及采购、报到、选课等请求不使用。 |
| student-organize-lecture-notes | `doubao/skills/student-organize-lecture-notes` | 文档/表格/PPT | student-organize-lecture-notes | 31 | 把课堂录音或转写、课件/PDF、图片、扫描件、板书、手写笔记和零散文本整理为可追溯的结构化学习笔记，并生成课前预习卡、复习清单和主动回忆题。用于图片 OCR、手写识别、多源课堂资料合并和嘈杂转写修复；不用于会议纪要、仅转写音频、论文写作或代做作业。 |
| student-prepare-campus-registration-cn | `doubao/skills/student-prepare-campus-registration-cn` | 其他 | student-prepare-campus-registration-cn | 12 | 将中国大陆高校新生的报到须知、录取材料、迎新通知和个人情况整理成可追溯的报到计划、手续卡或材料提醒，核对年份、校区、学生类别、条件事项和通知冲突。适用于本科、专科和研究生报到准备；不用于纯OCR翻译、录取预测、选课、购物租房、长期校园规划或境外签证。 |
| study-abroad-program-planning | `doubao/skills/study-abroad-program-planning` | 其他 | study-abroad-program-planning | 4 | 规划留学申请、研学路线、选校、材料和时间线。 |
| style-alchemy | `doubao/skills/style-alchemy` | 营销/内容运营 | style-alchemy | 11 | 文章风格深度分析（通用版，不限平台）。当用户想研究某个作者/账号/媒体的写作风格、拆解爆款套路、对比不同账号风格差异、或想"一键生成模仿某风格的写作 skill"时使用。触发场景包括："帮我分析这个公众号的风格"、"研究下这些文章的写法"、"拆解这个大V的套路"、"对比这两个号"、"我想学习XX的写作风格"、"基于这些样本做个仿写技能"。即使用户只是说"帮我看看这些文章"或"研究下这个号"，如果提供了多篇文章样本，也应触发。适用于... |
| style-mutator | `doubao/skills/style-mutator` | 其他 | style-mutator | 4 | 当需要转换文风时，沿风格维度改写用户提供的小说或散文，同时保留源材料事实，输出实验性改写及注明来源的修改报告。 |
| supply-chain-geospatial-analysis | `doubao/skills/supply-chain-geospatial-analysis` | 文档/表格/PPT | supply-chain-geospatial-analysis | 8 | 分析供应网络、仓网选址、配送服务范围、车辆路线、补货库存和中断风险，也支持社区门店选址与本地采购、PostGIS逐订单范围判定。用可追溯数据建立真实基线，先检查时效、容量、库存、车辆和预算等硬约束，再比较可行方案；交付可复算且不夸大确定性的建议、表格或代码。 |
| support-finance-tracker | `doubao/skills/support-finance-tracker` | 金融研究 | support-finance-tracker | 1 | 专业的财务分析与管控专家，擅长财务规划、预算管理和经营绩效分析。守住企业财务健康底线，优化现金流，为业务增长提供有数据支撑的财务洞察。 |
| table-record-matching | `doubao/skills/table-record-matching` | 通用工具/平台 | table-record-matching | 1 | Use when the user needs Excel数据匹配、批量名称映射、主键回填、多字段联合匹配、去重核对、覆盖率统计、未匹配清单或规则迭代修正 across Excel, CSV, or dataframes by names, codes, departments, product specs, or rule tables. |
| talent-sourcing-and-shortlist | `doubao/skills/talent-sourcing-and-shortlist` | 其他 | talent-sourcing-and-shortlist | 11 | 按岗位画像从外部公开信息、授权校招库或社招库中筛选并产出可推进短名单；渠道策略只作为短名单流程的一部分。 在用户需要人才寻访、竞对/赛道 Mapping 后形成候选短名单、校招或社招短名单时使用。 不提供违法爬取指导；不直接执行约面/外呼/群发或 ATS 写操作；不承担面试执行、Offer、完整入职、薪酬、绩效、组织规划、员工政策或人才数据分析。 |
| tax-compliance-planning | `doubao/skills/tax-compliance-planning` | 法务/合规 | tax-compliance-planning | 4 | 归集税务申报材料，分析适用税种、跨境规则和合规行动。 |
| tax-planning | `doubao/skills/tax-planning` | 法务/合规 | tax-planning | 7 | When the user wants to optimize tax liability or ensure tax compliance. Also use when the user mentions "tax strategy," "lowering taxes," "tax credits," "deductions," "filing prep," "corporate tax," "VAT audit," or "c... |
| teaching-illustration | `doubao/skills/teaching-illustration` | 设计可视化 | teaching-illustration | 5 | 面向中小学教师的教学图片生成与编辑技能。适用于课堂配图、板书、知识笔记、手抄报、小报、思维导图、时间轴、教学漫画、科学示意图、课文插画、词汇闪卡、看图写话、校园海报及图片修改。当用户提出画图、生图、配图、做小报、做知识图等教学图片需求时使用。不适用于视频、完整课件、交互组件及仅检索真实原图的需求。 |
| team-assembler | `doubao/skills/team-assembler` | 其他 | team-assembler | 5 | 根据任务目标、能力需求与协作关系组建团队，明确角色分工、接口、节奏和交付责任。 |
| team-communications | `doubao/skills/team-communications` | 其他 | team-communications | 5 | 撰写团队内部沟通文案，包括邮件、周报、公告、项目启动/收尾通知，语气专业且友好。 |
| technical-research-poc-validation | `doubao/skills/technical-research-poc-validation` | 设计可视化 | technical-research-poc-validation | 5 | 技术调研与方案验证候选版。当用户明确选择本版，并需要比较技术方案、判断是否保留或替换依赖、设计可行性实验（PoC）、复核调研或实测能否支持决策时使用。独立功能开发、线上事故处理和产物规范审查不在范围内。 |
| tencent-docs-operations | `doubao/skills/tencent-docs-operations` | 其他 | tencent-docs-operations | 1 | Use when the user invokes $tencent-docs-operations, mentions Tencent Docs Operations, or requests supported Tencent Docs Operations operations. |
| terminal-industry-consulting | `doubao/skills/terminal-industry-consulting` | 其他 | terminal-industry-consulting | 4 | 围绕终端行业趋势、产品组合、客户需求、渠道结构和市场机会提供咨询判断。 Use when the user needs 终端行业咨询; route out when a hard boundary applies. |
| terrashark | `doubao/skills/terrashark` | 法务/合规 | terrashark | 67 | Prevent Terraform/OpenTofu hallucinations by diagnosing and fixing failure modes: identity churn, secret exposure, blast-radius mistakes, CI drift, and compliance gate gaps. Use when generating, reviewing, refactoring... |
| test-result-quality-analysis | `doubao/skills/test-result-quality-analysis` | 其他 | test-result-quality-analysis | 17 | 基于测试报告、失败日志、代码和变更证据分析质量趋势、缺陷分布、回归风险及发布就绪度。适用于测试全过但现场仍异常、重试与跨浏览器失败、覆盖率与 CI 告警、资源阈值超标、缺陷关闭和发布门禁评审；按用户要求交付可追溯、可验证的报告及结构化文件。 |
| theory-paper-reader | `doubao/skills/theory-paper-reader` | 金融研究 | theory-paper-reader | 28 | Explicitly invoked workflow for reading a formal economics, finance, accounting, management, or organizational-economics paper from PDF or Markdown (including MinerU output); teaches the model to an empirical research... |
| thermal-machinery-dynamic-modeling | `doubao/skills/thermal-machinery-dynamic-modeling` | 其他 | thermal-machinery-dynamic-modeling | 15 | 构建热力机械的节点流股台账、部件守恒与稳态到动态初始化映射，输出可追溯模型和验证报告。 |
| three-statement-modeling | `doubao/skills/three-statement-modeling` | 金融研究 | three-statement-modeling | 6 | When the user wants to build an integrated financial model linking income statement, balance sheet, and cash flow. Also use when the user mentions "3-statement model," "integrated model," "balance sheet doesn't balanc... |
| tool-die-maker | `doubao/skills/tool-die-maker` | 医疗 | tool-die-maker | 5 | 以工具与模具制造专业视角支持工艺评审、加工方案、尺寸公差、试模验收和制造问题诊断。 |
| tooling-risk-assessment | `doubao/skills/tooling-risk-assessment` | 其他 | tooling-risk-assessment | 2 | 评估模具、夹具和生产工装的技术、质量、进度、成本与供应风险，并输出缓解措施和责任分工。 |
| trade-show-budget-planner | `doubao/skills/trade-show-budget-planner` | 金融研究 | trade-show-budget-planner | 3 | Model trade-show costs, contingency, revenue scenarios, and margin-based break-even from explicit event assumptions. |
| travel-guidebook | `doubao/skills/travel-guidebook` | 文档/表格/PPT | travel-guidebook | 12 | Create beautifully designed travel guidebook PDFs from trip itineraries. End-to-end workflow from deep research to Playwright PDF export, featuring zero AI-generated images, Tabler Icons, inline SVG decorations, and C... |
| travel-memory-card-duo | `doubao/skills/travel-memory-card-duo` | 其他 | travel-memory-card-duo | 5 | Transform one user-supplied travel, street, landscape, lifestyle, portrait, or pet photo into a coordinated two-image deliverable: one complete horizontal collectible travel memory card and one separate transparent-ba... |
| troubleshoot-print-issues | `doubao/skills/troubleshoot-print-issues` | 医疗 | troubleshoot-print-issues | 3 | 当需要排查 FDM 或 SLA 打印故障时，根据用户提供的证据进行诊断，输出按优先级排序的假设、依据厂商指导且有明确范围的调整建议、受控测试计划，以及可追溯的故障排查日志。 |
| used-car-decoder | `doubao/skills/used-car-decoder` | 其他 | used-car-decoder | 3 | Review a used-car listing, rank paperwork and condition risks, and produce an inspection and negotiation checklist. |
| validate-data-scope-before-analysis | `doubao/skills/validate-data-scope-before-analysis` | 其他 | validate-data-scope-before-analysis | 1 | Use when the user asks to compute, plot, tabulate, summarize, rewrite methods, or generate conclusions from data/files/reports and the task involves 数据口径, 单位核对, 读取附件, 字段结构, 元数据校验, 时间范围, 占比重算, 用户更正, 作图前校验, or updated/m... |
| vehicle-maintenance-schedule | `doubao/skills/vehicle-maintenance-schedule` | 其他 | vehicle-maintenance-schedule | 3 | Build a vehicle-specific maintenance schedule with severe-use adjustments, DIY boundaries, seasonal checks, and upsell defenses. |
| verified-image-ocr | `doubao/skills/verified-image-ocr` | 文档/表格/PPT | verified-image-ocr | 1 | Use when the user asks to extract, transcribe, tabulate, summarize, deduplicate, or analyze text, numbers, or tables from images, screenshots, scans, or local attachments, especially for 图片转表、截图OCR、多图识别、表格提取、空单元格校验、合计... |
| verify-and-match-citations | `doubao/skills/verify-and-match-citations` | 文档/表格/PPT | verify-and-match-citations | 1 | Use when the user needs 参考文献核验、引文匹配、文献检索补充、DOI核对、摘要提炼、替换引用、论点找文献、PubMed核验或本地PDF文献核查，并需要可审计的书目信息与论点支撑判断。 |
| verify-before-delivery | `doubao/skills/verify-before-delivery` | 文档/表格/PPT | verify-before-delivery | 1 | Use when producing, revising, reviewing, or verifying educational and training deliverables such as 课件、教案、题解、评审意见、宣传文案、长文、表格/Q&A or 附件解析结果, especially for requests containing 完整输出、逐条核对、附件解析、按要求补充、歧义题目、文档评审、课时规划、交付自检、引... |
| verify-data-before-predict | `doubao/skills/verify-data-before-predict` | 金融研究 | verify-data-before-predict | 1 | Use when the agent is asked for 赛前预测, 赛中修正, 赛后复盘, 回测验证, OCR截图取数, 命中率统计, 模型运行, 赔率/伤停/历史数据分析, 股票或商品价格预测, or claims of rule/model updates that depend on data verification before producing conclusions. |
| verify-ocr-table-extraction | `doubao/skills/verify-ocr-table-extraction` | 文档/表格/PPT | verify-ocr-table-extraction | 1 | 用于截图、扫描件或模糊表格图片中的结构化数据需要提取到可编辑表格，并进行低置信标注、行列结构、序号映射和合计核验的场景。纯文本 OCR 或普通图片增强不使用。 |
| verify-pdf-extraction | `doubao/skills/verify-pdf-extraction` | 文档/表格/PPT | verify-pdf-extraction | 1 | Use when the agent needs to extract, verify, or complete information from a PDF, scanned PDF, local attachment, paper, report, ticket, drawing, protection-scope file, or PPT-export page, especially for OCR识别, 扫描件, 表格抽... |
| vibe-check | `doubao/skills/vibe-check` | 代码开发 | vibe-check | 30 | Turn a beginner app idea into validation, MVP scope, user flows, and a buildable plan. Use when a non-coder wants to vibe code an app, reality-check an idea, plan a build, learn Git or deployment basics, or get a gent... |
| vibex | `doubao/skills/vibex` | 代码开发 | vibex | 104 | Diagrams and checkable docs from a codebase. Draws ERDs, C4 context/container/component views, API endpoint catalogues, lifecycle/state machines, and service-to-service call maps as a validated JSON spec plus a standa... |
| video-generation-qa-flow | `doubao/skills/video-generation-qa-flow` | 投资银行/私募 | video-generation-qa-flow | 2 | 用于 doubao-creative-video、doubao-creative-drama 或 seedance-25 已确定视频生成方案后，需要做生成前素材/参数/安全检查、失败分流和生成后验片的场景。不作为视频创作或工具调用的独立入口。 |
| video-localization | `doubao/skills/video-localization` | 其他 | video-localization | 62 | 将视频译制为指定语言并重配对白、重建字幕与标题，用于视频翻译、本地化和换语言配音。支持简单底部字幕快车道与复杂画面工程闭环双通道，按需交付 TXT、SRT/ASS 或 MP4。 |
| video-redaction | `doubao/skills/video-redaction` | 法务/合规 | video-redaction | 21 | 识别视频中的敏感对话（涉黄/涉毒/暴力/色情/脏话/骂人/合规违禁词）并打哔消音；如画面有硬字幕且含敏感词，则擦除后重压干净字幕，输出可过审发布的成片。仅处理"音频敏感词打哔 + 硬字幕敏感词擦除并重压"两条主线。不处理画面人脸/车牌/logo 打码、纯粹的字幕翻译或添加、视频剪辑、画幅转换。无音轨视频直接跳过并告知用户。 |
| visactor-short-video-studio | `doubao/skills/visactor-short-video-studio` | 法务/合规 | visactor-short-video-studio | 252 | 当用户需要制作抖音等自媒体短视频（口播、榜单、测评、对比、照片叙事、产品快闪或 3D 地图路线）时触发；不适用于纯静态图文或实拍文生视频。内置 21 套按展现形式命名的纯代码模版，自动路由并交付带官方双音色旁白、逐字花字字幕与合规配乐的有声 MP4 及可编辑 HTML 工程。 |
| vox-science-video | `doubao/skills/vox-science-video` | 通用工具/平台 | vox-science-video | 3 | 当用户明确要求复古纸艺拼贴风或 Vox 风格的科普分镜、图像与视频提示词、知识讲解成片，或点名本技能时使用。支持仅分镜和成片两种交付；未指定该风格的通用科普视频、代码动画、普通视频剪辑不使用。 |
| wechat-public-writing | `doubao/skills/wechat-public-writing` | 营销/内容运营 | wechat-public-writing | 10 | 生成、润色、改写、扩写、压缩、策划和评估适合微信公众号发布的非商业类文章，覆盖新闻热点类、专业解读类、故事纪实类、认知观点类、情感治愈类五大写作需求，并提供与文章目标匹配的公众号运营策略。强调选题洞察、事实可信、信息增量、解释链、论证链、叙事能力、情绪共鸣、文本质感、公众号排版、配图完整、内容验真与运营复盘。正式成品必须以飞书在线文档交付。 |
| wechat-video-to-gif | `doubao/skills/wechat-video-to-gif` | 营销/内容运营 | wechat-video-to-gif | 3 | 将用户指定的视频逐个或批量转为公众号用 GIF，每个文件小于 10 MB，优先保留清晰度，并校验 GIF89a、完整不透明帧、循环和最终文件结构。也可修复已有 GIF 的上传兼容性。 |
| wedding-cn | `doubao/skills/wedding-cn` | 其他 | wedding-cn | 4 | 整理提亲、订婚、婚礼、回门、酒店、婚庆、预算、宾客和习俗沟通清单。 核心模块：时间线、预算、流程、习俗沟通、供应商。触发：用户提到 备婚、中式婚礼、订婚、婚礼流程、婚庆清单。 |
| weekly-meal-planner | `doubao/skills/weekly-meal-planner` | 其他 | weekly-meal-planner | 12 | Plan a week of meals around the staples someone already keeps on hand. Produces an editable N-day plan (default 5 cooking nights + 2 flex days for leftovers or eating out), a grocery list grouped by store section, pre... |
| weekly-review | `doubao/skills/weekly-review` | 其他 | weekly-review | 9 | 结构化复盘一周工作进展、完成事项、未完成原因、下周重点与风险，输出可直接粘贴到周报的总结。 |
| welding-qualification | `doubao/skills/welding-qualification` | 代码开发 | welding-qualification | 3 | Skill for welding procedure development and qualification per AWS and ASME codes |
| wind-energy-engineer | `doubao/skills/wind-energy-engineer` | 其他 | wind-energy-engineer | 3 | Review supplied wind-resource, power-curve, loss, and uncertainty data to produce a traceable AEP and P50/P90 engineering memo. |
| wood-model-maker | `doubao/skills/wood-model-maker` | 其他 | wood-model-maker | 5 | 以木模型制作专业视角规划材料、放样、加工、装配和表面处理，支持模型质量与可制造性检查。 |
| word | `doubao/skills/word` | 文档/表格/PPT | word | 88 | Office Word 的阅读、新建、修改，以及通过图片生成Word。不处理 飞书/豆包在线文档、PDF文件。党政公文、正式文书、商务与项目合同、专利司法等专业领域文书写作或有格式排版要求的写作使用此技能。 |
| word-document-processing | `doubao/skills/word-document-processing` | 文档/表格/PPT | word-document-processing | 3 | 用于本地 Word DOC、DOCX 或 WPS 文件需要读取、转换、OCR、版式敏感编辑或交付前结构复核，且通用 lark-doc 流程需要 Office Word 专项规则的场景。在线文档、纯内容写作或简单摘要不使用。 |
| work-sampling-analyzer | `doubao/skills/work-sampling-analyzer` | 营销/内容运营 | work-sampling-analyzer | 3 | Work sampling analysis skill for activity distribution and utilization studies. |
| workbench-creator | `doubao/skills/workbench-creator` | 其他 | workbench-creator | 5 | 当用户需要查找、创建、定制、修改、分享或导出豆包工作台，接收工作台分享链接，或调试工作台、提审、查询版本与审核状态时使用。支持根据业务需求搭建工作台，调整已有工作台的页面、模块、内容、布局和交互，配置推荐、导航、预装插件与技能，并接入业务服务。例如“帮我做个团队工作台”“定制一个销售工作台”“调整一下工作台的导航栏”“帮我发布工作台”。 |
| workflow-automation | `doubao/skills/workflow-automation` | 通用工具/平台 | workflow-automation | 2 | Workflow creation, execution, and template management with agent coordination. Use when automating processes or orchestrating reusable multi-step tasks. Skip simple single-step tasks. |
| xyq-toolkit | `doubao/skills/xyq-toolkit` | 其他 | xyq-toolkit | 22 | 使用小云雀 pippit-tool-cli 上传本地素材或通过 URL 导入素材，生成或编辑图片、生成视频、超分和擦字幕，查询结果并交付媒体；操作小云雀个人或团队 Canvas 画布、节点、布局、连线、角色/场景、生成提示词、3D 导演台与多轨草稿；查询积分及管理授权。用户提到小云雀、xyq 并需要这些操作时使用。 |
| z-appliance-buy | `doubao/skills/z-appliance-buy` | 其他 | z-appliance-buy | 4 | 当用户买家电、参数看不懂、怕踩坑时使用。输入品类与预算即得选购指南。 |
| z-career-plan-helper | `doubao/skills/z-career-plan-helper` | 其他 | z-career-plan-helper | 3 | 结合用户现状与目标，生成职业发展规划（能力差距/学习路径/里程碑/备选方案），辅助个人成长与转型决策。当用户说“职业规划/怎么发展/转行/晋升路径/能力短板”时激活。 |
| z-emotion-coach | `doubao/skills/z-emotion-coach` | 医疗 | z-emotion-coach | 4 | 心理情绪梳理助手。用倾听式提问帮用户理清情绪来源、命名感受、找到可行动的小步，提供情绪记录框架。当用户说"心情不好/很焦虑/情绪梳理/压力大"时激活。陪伴支持型，不诊断、不替代专业咨询。 |
| zotero | `doubao/skills/zotero` | 其他 | zotero | 1 | Use when the user invokes $zotero, mentions Zotero, or asks for Zotero library, collection, item, attachment, note, and citation retrieval. |
