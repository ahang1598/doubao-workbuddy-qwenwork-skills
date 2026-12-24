# 任务规则节选

用于本子任务涉及下述内容时的专业核对。执行入口、任务范围与交付选择以本目录的 SKILL.md 为准；来源中的旧工具名按当前环境实际可用能力匹配。

# 多源检索与日期核验

## 目录

- 检索顺序
- 查询构造
- PubMed MCP 优先与结构化入口常规补充
- 临床试验注册专线
- 按需预印本
- 医学资讯
- 日期、回源与去重

## 检索顺序

每期按三阶段执行：

1. **General Search + Scholar Search 并行优先**：先发现最近正式发表的研究；General 同时负责中文和国际医学资讯、指南监管与机构动态。
2. **PubMed MCP 优先与结构化入口常规补充**：General/Scholar 首批完成后，无论数量是否已足，都运行 PubMed、Europe PMC MED、Crossref 补充通道。PubMed 优先使用检索前确认可调用的 `pubmed-medical-literature` MCP；未检测到可调用 MCP 时使用参数化 PubMed URL。Europe PMC 与 Crossref 继续使用参数化 URL。用户明确关注最新临床试验、注册、招募、状态或结果发布时，同批增加 ClinicalTrials.gov 专线。
3. **预印本按需补充**：只有正式发表研究仍不充足时才检索预印本。预印本不是每期必跑，也不是判断检索完成的必要来源线。

来源范围偏好只用于查询加权、补充和排序，不是白名单、硬准入或逐站完成清单。三类结构化入口均尽量尝试，但单个入口失败不阻塞完成。合并后按相关性、研究设计质量、来源可信度、证据成熟度和时效性统一择优。窗口内只有少量达到质量底线的研究时，有多少呈现多少；没有合格论文时宁可少写或不写。已有约 5–6 篇较强候选时提高纳入门槛，剔除边缘相关、低信息量或来源较弱的条目。不把篇数作为硬完成门，也不为凑数保留垃圾文献。

每期在执行任何检索前，只查看一次当前会话明确暴露的已加载 Skill、MCP 与可用工具清单。不要用 Bash、`find`、`rg` 或类似方法扫描用户本地/隐藏 Skill 目录，也不要试装连接器或猜测工具名。只有明确存在 `pubmed-medical-literature` 且其 PubMed MCP 工具可调用时，才把本轮 PubMed 通道标记为 MCP 可用。只有 Skill 名但没有可调用 MCP 时，按不可用处理并直接使用 PubMed URL fallback；不要声称连接器已经激活。

该检查只决定 PubMed 一条通道的执行方式，不改变总顺序，也不取代 General、Scholar、Europe PMC、Crossref 或按需启用的 ClinicalTrials.gov。PubMed MCP 成功返回后不重复拼接 PubMed URL；若已明确可用的 MCP 单次调用失败，可回退一次 PubMed URL 继续，但不循环重试，也不把临时调用错误等同于“未激活”。

论文选择遵循“宁缺勿滥”。明确命中预警名单、疑似掠夺性/劫持期刊、期刊身份或同行评议机制不透明、来源信誉明显不足的候选不进入报告。开放获取（OA）只是获取模式，不等同于低质量：不得仅凭 OA 标签排除正规期刊，也不得把“可付费发表”当作质量证明。无法判断期刊质量且研究设计与来源支持又偏弱时，宁可不纳入。

检索过程中把候选保留在当前上下文，完成全部可用通道、筛选和去重后写入一次 `report-data.json`，随后只允许期刊分区脚本原地富化一次。不要生成第二份报告数据、`batch-general-01.json`、`evidence-ledger.json` 或其他逐批快照；不要把完整 JSON 再包成带反斜杠的字符串。

### 关键或重大研究模式

用户要求“关键研究、重大研究、重磅研究、里程碑更新”时，不按普通进展报告的自适应数量补位：

- 优先多中心随机研究、大型前瞻性队列、改变指南或监管状态的研究、高质量系统综述/Meta、重要验证研究，以及权威期刊正式发表且结果信息完整的研究；
- 排除边缘相关、小样本低信息量、仅题录、会议标题空壳、方法学明显薄弱、预警/疑似掠夺性或来源身份不清的论文；
- 期刊分区是权威性辅助信号，不替代对研究设计、对象、终点、效应与局限的判断；命中较高分区不自动等于重大研究，未命中本地索引也不自动等于低质量；
- 严格窗口及必要扩展窗口内仍没有合格研究时，保留空结果并向用户解释：“当前核心期刊未检索到符合条件的有效更新。”不要降级塞入低质量论文。

### 用户主动检索的一周窗口不足

仅在**非定时任务触发**且用户明确要求“一周/近 7 天”时使用：

1. 先按用户窗口完成 General、Scholar、PubMed MCP/URL 条件通道、Europe PMC/Crossref 与必要的预印本检索，不因首批结果少而过早放宽日期；
2. 若严格窗口内仍缺少足够有效、权威的信息，主动扩大到近 30 天；领域更新很慢且仍不足时，可视情况扩大到近 90 天；
3. 扩大窗口是为了补充近期背景，不改变用户原始问题。筛选质量标准不因扩大窗口而降低，也不为凑数纳入低质量内容；
4. 在 `report-data.json` 顶层记录 `requested_date_range`、`included_date_range`、`window_expanded=true` 与 `window_note`；在报告开头、总览画板和聊天摘要明确显示原始窗口与实际纳入跨度，例如：“原始窗口 2026-07-24 至 2026-07-31 仅检出 2 条可核验进展；实际补充范围扩展至 2026-07-01，共纳入 4 条高质量进展。”正文或画板清晰区分“原始窗口新增”和“扩大窗口补充”。

定时任务按已确认订阅周期使用本次运行日前一个完整周期的真实时间范围：每周一次取近 1 周，每两周一次取近 2 周，每月一次取近 1 个日历月；运行时计算精确起止日期供检索接口与报告使用，但用户可见任务说明只写相对范围。定时任务不套用首期的 30 天或 90 天扩展规则，也不把旧内容重复包装为本期更新。

## 查询构造

先建立概念簇：

- 疾病/主题的中英文、缩写和常用同义词；
- 干预、标志物、研究对象、结局或用户重点实体；
- 明确的 `start_date`、`end_date` 及对应 `YYYY年M月`、`Month YYYY`。

第一批并行执行：

- `general_search`：宽主题 + 时间词；重点概念各自拆成短查询。搜论文时可用 `site:pubmed.ncbi.nlm.nih.gov`、期刊或出版商域名，但不要求每个站点都有结果；
- `scholar_search`：宽主题和重点概念，均传 `publish_start_date`、`publish_end_date`（`YYYY-MM-DD`）；
- `general_search` 资讯：中英文宽发现和相关信源定向发现。

不要把全部概念塞进一条过窄的 `AND` 式。首次零结果时保留日期窗，减少一个概念或换同义词扩展一次。General 论文查询可写成：

```text
site:pubmed.ncbi.nlm.nih.gov Alzheimer blood biomarker July 2026
site:nature.com Alzheimer p-tau217 July 2026
Alzheimer blood biomarker study July 2026
```

检索结果足以支持候选时直接筛选，不为了获取 PMID、DOI 或期刊名逐篇打开页面。PMID、DOI 不是展示或纳入必填项。

### 从研究报道反查论文

General Search 命中医学媒体、大学/医院新闻稿、学会会议报道或企业稿件时，不止停留在报道页：

1. 从标题和摘要提取论文原题、DOI、PMID、第一作者、期刊、试验/队列简称等稳定线索；
2. 优先用 General/Scholar 批量搜索精确题名或 DOI；必要时使用 `site:pubmed.ncbi.nlm.nih.gov`、Europe PMC/Crossref 精确查询，或直接构造可解析的 `https://doi.org/{DOI}`；
3. 找到论文后，将论文页、PubMed/Europe PMC、DOI 落地页或正式预印本页写为研究条目的 `source_url`；报道页可保留为 `discovery_source_url`；
4. 找不到对应论文时，该内容只能按有价值的“资讯/报道”处理，不能伪装成研究条目，也不能把报道中的二手表述升级为论文结论。

这一反查属于检索阶段的定向补充，不要求逐篇 `web.fetch` 全文。一个报道指向多篇论文时，只纳入能明确匹配题名、作者、DOI/PMID 或试验标识的论文。

## PubMed MCP 优先与结构化入口常规补充

第一阶段完成后，尽量并行尝试 PubMed、Europe PMC MED、Crossref 三个论文入口；不是只有“结果不足”才调用。PubMed 入口使用检索前已经确定的条件路线，其他两路继续使用参数化 URL。

### PubMed 与 Europe PMC MED

若 `pubmed-medical-literature` 及其 PubMed MCP 在本轮开始时已确认可调用，PubMed 通道优先按该 Skill 的说明使用 MCP，并沿用相同日期窗口与概念簇；MCP 成功后不要重复请求下面的 PubMed URL。若本轮没有可调用 MCP，则直接使用下面的 PubMed 参数化 URL，不阻塞报告、不要求用户先安装。Europe PMC URL 两种情况下都照常执行。

```text
https://pubmed.ncbi.nlm.nih.gov/?term={pubmed_query}+AND+("{start}"[Date+-+Publication]:"{end}"[Date+-+Publication])&sort=date

https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={epmc_query}%20AND%20SRC:MED%20AND%20FIRST_PDATE:[{start}%20TO%20{end}]&format=json&pageSize=100&resultType=lite
```

PubMed `[dp]` 与 Europe PMC `SRC:MED/FIRST_PDATE` 分别使用各自语法，不复制同一原始查询串。高价值题录需要摘要时，把多个 PMID 合并为一次 Europe PMC `resultType=core` 精确查询；不要逐篇补摘要。

### Crossref Online First

```text
https://api.crossref.org/works?query.bibliographic={crossref_cluster}&filter=type:journal-article,from-online-pub-date:{start},until-online-pub-date:{end}&rows=100&select=DOI,title,published-online,URL,type,container-title,publisher,abstract
```

先查宽主题；仅对合并结果仍存在的重点缺口补概念簇。请求同时包含 `container-title` 和 `abstract`；返回非空 `abstract` 时保存为 `support_excerpt` 并标记 `support_level=abstract`。

PubMed 条件通道、Europe PMC MED、Crossref 尽量在同一补充阶段执行。任一入口不可用、返回 0 条或解析失败时直接跳过；不要为补齐“三路成功”循环重试。只有关键概念明显缺口时，才在可用入口缩短概念簇扩展一次。入口返回的大 `total-results` 只说明匹配总量，不要求读取全部结果；按当前窗口、相关性和可见页筛选。

PubMed、PubMed Central/PMC、Europe PMC、Crossref 是数据库、全文库或检索来源，不是期刊。无论 PubMed 结果来自 MCP 还是参数化 URL，`record_source` 都写 `PubMed`，不能把 `pubmed-medical-literature` 或 MCP 名称写成期刊。把真实期刊写入 `journal_name`。期刊字段按以下顺序批量补全，不逐篇回读：

1. Europe PMC `resultType=core` 的 `journalInfo.journal.title`，其次 `journalTitle`；
2. PubMed ESummary 的 `fulljournalname`，其次 `source` 期刊缩写；
3. Crossref 的 `container-title`；
4. 只有 PMCID 时，把最终候选的 PMCID/PMID 合并进一次 Europe PMC `resultType=core` 精确查询，而不是逐篇打开 PMC 页面。

可批量使用：

```text
https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&id={comma_separated_pmids}&retmode=json

https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=({pmid_or_pmcid_list})&format=json&pageSize=100&resultType=core
```

只要结构化元数据返回真实刊名，用户可见报告必须显示该期刊，不得写“来源：PubMed Central”。确实未取得真实刊名时保持 `journal_name` 为空，显示“收录平台：PubMed Central”或实际 `record_source`；不得写“期刊：PubMed/Europe PMC/PubMed Central/Crossref”，也不能猜测刊名。

## 临床试验注册专线

仅在用户明确关注“最新临床试验、试验注册、招募、NCT、试验状态、试验结果发布”等意图时启用。它与三路论文补充同批执行，不等待论文不足后才调用。使用 ClinicalTrials.gov API v2：

```text
