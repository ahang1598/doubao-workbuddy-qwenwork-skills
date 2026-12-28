# WeStock Data - 常见分析场景详解

> **定位**：本文档是 SKILL.md 的 **L3 层补充材料**，提供完整的分析场景示例和详细操作步骤。
>
> **使用方式**：AI 在遇到不确定的分析场景时按需加载本文档。命令列表和基本用法请参见
> [SKILL.md](../SKILL.md)。
>
> **场景总数**：共 74 个场景，按 18 个功能分组组织。

---

## 一、行情（价格序列）

> 命令：`westock quote` `westock minute` `westock kline`

### 1.1 分析成交量趋势

```
用户："分析牧原股份近20天的成交量"
→ westock search 牧原股份 → westock kline sz002714 --period day --limit 20 → 从表格中提取volume → 计算统计指标 → 输出分析报告
```

### 1.2 多股对比（使用批量查询）

```
用户："对比贵州茅台和格力电器近半年走势、财务、资金面"
→ 一次批量（各 1 条；不要 kline/technical 按股拆开）：
   westock quote sh600519,sz000651
   westock kline sh600519,sz000651 --period day --limit 120
   westock technical sh600519,sz000651
   westock finance sh600519,sz000651 --limit 4
   westock capital flow sh600519,sz000651
   westock news list sh600519,sz000651 --limit 5
   westock capital north-holding sh600519,sz000651
→ 所属产业链（仅单股，可并行）：
   westock industry-chain stock sh600519
   westock industry-chain stock sz000651
```

```
用户："对比腾讯和阿里巴巴的市值"
→ westock quote hk00700,hk09988 → 一次查询两只港股（腾讯控股/阿里巴巴-W）→ 解析批量查询结果 → 读取 total_market_cap → 输出对比（美股 quote 不返回市值，跨市场对比改用港股/A股口径）
```

### 1.3 指数/板块K线分析

```
用户："上证指数近一个月的走势"
→ westock kline sh000001 --period day --limit 30 → 解析K线 → 输出趋势分析
（走势看趋势用 kline；某天/区间涨跌幅直接用 `westock quote --date` 读 change_percent）

用户："半导体板块近一周的K线走势"
→ westock search 半导体 --type sector → 获取板块代码（如 pt01801081）
→ westock kline pt01801081 --period day --limit 5 → 解析K线 → 输出走势

用户："茅台 2025 年全年的日K"（按日期范围）
→ westock kline sh600519 --start 2025-01-01 --end 2025-12-31 → 解析K线 → 输出年度走势

用户："茅台/英伟达去年全年涨了多少？"（区间收益）
→ westock quote sh600519 --date 2024-12-31  # 取上年末收盘价（基准）
→ westock quote sh600519 --date 2025-12-31  # 取当年末收盘价
→ 年度涨幅 = (年末 price - 上年末 price) / 上年末 price × 100%
（基准取上年末收盘价）
（提示：--start/--end 优先级高于 --limit；仅指定 --start 时 end 默认今天）
```

### 1.4 指数/板块分时走势

```
用户："大盘今天的分时走势怎么样"
→ westock minute sh000001 → 解析分时数据 → 输出走势分析

用户："半导体板块今天的盘中走势"
→ westock search 半导体 --type sector → 获取板块代码（如 pt01801081）
→ westock minute pt01801081 → 解析分时 → 输出走势
```

#### 1.4.1 查"某日某时"的股价

`minute` 用于查看近几日盘中分时走势（--days 1~5）。要查"昨天 10:00""上周三 14:30"这种**具体某日某时**的股价，用 `kline --period m1` + `--start/--end` 精准定位到单日：

```
用户："招行昨天上午 10:00 的股价是多少？"
→ westock kline sh600036 --period m1 --start 2026-07-07 --end 2026-07-07
→ 单日返回 ~240 行 1 分钟 K 线（含 time 列），直接定位 time=10:00 行的 price
```

> 适用范围：分钟 K 线 `m1/m5/m15/m30/m60/m120` 支持除**美股指数**外的所有标的（美股指数仅支持日K，带分钟周期返回 `KLINE_002`），且必须在各周期跨度上限内（`m1` 5 天、`m5` 10 天、`m15` 20 天、`m30` 30 天、`m60` 60 天、`m120` 90 天，超限返回 `KLINE_003`）、强制不复权。美股指数的"某日某时"需求走 `quote --date`。

## 二、技术分析（衍生指标/筹码）

> 命令：`westock technical` `westock chip`

### 2.1 筹码成本分析

```
用户："分析一下茅台的筹码分布情况"

AI 步骤：
1. 搜索股票：westock search 贵州茅台 → sh600519
2. 查询筹码数据：westock chip sh600519
3. 解析筹码盈利率（chipProfitRate）→ 判断获利盘/套牢盘比例
4. 对比收盘价与平均成本（chipAvgCost）→ 判断当前价位相对筹码成本的位置
5. 分析集中度（chipConcentration90/70）→ 集中度越低，筹码越集中
6. 输出筹码分析结论
```

### 2.2 筹码趋势分析

```
用户："看看招商银行近一个月的筹码变化趋势"

AI 步骤：
1. 搜索股票：westock search 招商银行 → sh600036
2. 查询历史筹码：westock chip sh600036 --start 2026-02-10 --end 2026-03-10
3. 解析 items[] 中每日的筹码数据
4. 分析趋势：
   - 盈利率趋势（上升 = 获利盘增加）
   - 平均成本趋势（上升 = 筹码成本抬升，主力可能在建仓）
   - 集中度趋势（下降 = 筹码趋于集中，可能有主力控盘）
5. 输出筹码变化趋势分析
```

### 2.3 技术指标多周期分析

`westock technical` 支持**日K/周K/月K/季K/年K/分钟K**等周期技术指标；AI 做趋势分析时可同时拉多周期对比（美股指数仅支持日K，非日周期返回 `TECHNICAL_002`）：

```
用户："分析茅台的中长期技术面"
→ westock technical sh600519 --period day               # 日K最新
→ westock technical sh600519 --period week              # 周K技术指标
→ westock technical sh600519 --period month --limit 12  # 月K近12期
→ 对比日线/周线/月线 MACD、KDJ 状态 → 给出多周期共振判断
```

```
用户："茅台 30 分钟级别最近有什么买卖信号？"
→ westock technical sh600519 --period m30 --start 2026-07-09 --end 2026-07-10
→ 返回 30 分钟 K 线的 MA/MACD/KDJ/RSI/BOLL（分钟K需指定 --start/--end，跨度上限 m30=30 天，强制不复权）
```

```
用户："想查看技术指标（MA/MACD/KDJ/RSI/BOLL 等）"
→ westock technical sh600519
```

---

## 三、市场（全市场截面/总览/互联互通/新股）

> 命令：`westock lhb` `westock market-overview` `westock universe` `westock ipo`

### 3.1 查询股票基本信息

```
用户："查询腾讯控股的股价"
→ westock search 腾讯控股 → 获取 hk00700 → westock quote hk00700 → 展示价格和涨跌幅
```

### 3.2 新股申购分析

```
用户："最近有什么新股可以申购？"

AI 步骤：
1. 查询沪深新股上市提醒：westock ipo --market hs
   → 返回近 7 天已上市提醒，字段 `date`/`code`/`name`/`market`/`stage`/`price`/`listingDate`/`desc`（无符合条件记录时返回空）
2. 可选：查询港股新股：westock ipo --market hk
   → 返回近 7 天至未来 7 天预计上市提醒，字段同上（`desc` 含发行价/募资额/预计上市日说明）
3. 可选：查询美股新股：westock ipo --market us
   → 返回新股日历，字段 `code`/`name`/`industry`/`listingDate`/`offerPrice`/`priceRange`/`status`/`underwriter`
4. 直接基于格式化输出，输出新股上市/申购机会分析
```

### 3.3 今日市场点评（market-overview）

```
用户："今天 A 股市场怎么样？"

AI 步骤：
1. 一键拉取市场宽度快照：westock market-overview（原 `--type`/`--date`/`list` 已下线）
2. 解析成交概览、市场广度、涨跌幅分布与昨日复盘总结
3. 综合给出今日市场点评，标注偏强/偏弱维度
4. 如需补充两融/估值/涨跌分布等维度，改用对应命令（如 `westock capital margin` / `westock sector valuation` / `westock changedist`）；`market-overview` 不再支持 `--type` 维度切换
```

### 3.4 沪深港通标的池查询

```
用户："沪股通有哪些标的"

AI 步骤：
1. 拉沪股通标的：westock universe --market hs --type sh_connected
2. 输出标的清单（code + name），说明这是标的池而非持仓或资金流
   → 结果较多时分页：--limit 100 --offset 0（深股通换成 --type sz_connected）
```

---

## 四、指数（清单/搜索/成份股/行情对比）

> 命令：`westock index list/constituent` + `westock search --type index`；指数行情用 `westock quote` / `westock search --type index`

### 4.1 指数行情查询

```
用户："查一下今天大盘的涨跌情况"
→ westock search 上证指数 → 获取 sh000001 → westock quote sh000001 → 展示涨跌幅和成交额
```

### 4.2 多指数对比

```
用户："对比沪深两市今天的表现"
→ westock quote sh000001,sz399001 → 解析批量查询结果 → 对比涨跌幅 → 输出分析
```

### 4.3 跨市场指数对比

```
用户："对比恒生指数和纳斯达克今天的表现"

AI 步骤：
1. 批量查询行情：westock quote hkHSI,us.IXIC
2. 分别解析各指数的行情数据
3. 对比涨跌幅
4. 输出跨市场指数对比分析
```

### 4.4 查询指数成份股

```
用户："沪深300有哪些成份股？"

AI 步骤：
1. 查询沪深300成份股：westock index constituent sh000300
2. 解析返回的成份股列表
3. 输出成份股列表
4. 可按行业分布统计
```

---

## 五、板块（搜索/成份股/信息/行情榜/经营/估值/预测/财务）

> 命令：`westock search --type sector` / `westock sector constituent/info/ranking/oper/valuation/forecast/finance`

### 5.1 板块行情分析

```
用户："半导体板块今天的涨跌情况"
→ westock search 半导体 --type sector → 获取板块代码（如 pt01801081） → westock quote pt01801081 → 展示涨跌幅和成交额
```

### 5.2 查询概念股列表

```
用户："华为概念有哪些股票？"
用户："AI概念股有哪些？"
用户："新能源汽车概念股"

用 `westock search <关键词> --type sector` 两步查询：

AI 步骤：
1. 搜索概念板块代码：westock search 华为 --type sector
   → 返回匹配的板块列表（如 style_pt01801517 华为概念）
2. 用板块代码查成份股：westock sector constituent style_pt01801517
   → 返回华为概念成份股列表（单板块上限 500 只，概念大类可能截断）
3. 输出概念股列表（代码、名称）
4. 可选：批量查询行情 westock quote <代码列表> → 补充行情数据
```

> **关键区分**：
> - `westock search 华为 --type sector` → 拿到板块代码后，用 `westock quote`/`westock kline`/`westock minute` 查板块行情
> - `westock search 华为 --type sector` → 再用 `westock sector constituent <代码>` 查成份股

### 5.3 查询行业成份股

```
用户："电子行业有哪些成份股？"

AI 步骤：
1. 查询申万一级电子行业成份股：westock sector constituent pt01801080
2. 解析返回的成份股列表
3. 输出成份股列表（代码、名称）
4. 可补充成份股数量统计
```

### 5.4 板块成份 + 行情联动分析

```
用户："帮我看看半导体板块的成份股，并查看涨幅前5的行情"

AI 步骤：
1. 查询申万二级半导体成份股：westock sector constituent pt01801081
2. 取返回的成份股代码列表
3. 批量查询行情：westock quote <前N只代码逗号分隔>
4. 按涨跌幅排序取前5
5. 输出板块成份 + 涨幅排行分析
```

### 5.5 板块成份股查询

```
用户："半导体板块有哪些成份股"

AI 步骤：
1. 搜索板块代码 → pt01801081
2. 拉取成份股：westock sector constituent pt01801081
3. 输出成份股清单（含代码/名称/涨跌/成交额等）
```

> 命令区别：`westock sector constituent <代码>` 查成份股；`westock sector valuation/forecast/finance <代码>` 查估值/盈利预测/财务；`westock sector info <代码>` 查板块概况。

### 5.6 申万行业基本面三连

```
用户："银行行业现在估值怎么样？盈利前景如何？"
用户："帮我分析一下半导体行业的基本面：财报、估值和一致预期"
用户："电子和银行哪个行业估值更低、盈利增速更好？"

行业基本面按 finance（已披露）→ valuation（贵不贵）→ forecast（未来预期）三段分析。概念/地域板块 `sector finance/valuation/forecast` 仅申万 sw1/sw2/sw3 支持，需先用 `westock search <关键词> --type sector` 取对应申万行业 pt 代码。

AI 步骤：
1. 若用户未给代码：westock search 银行 --type sector
   → 取申万行业 pt 代码（如 pt01801780 银行一级）
2. 同一轮并行查询三条（深研单行业）：
   westock sector finance pt01801780
   westock sector valuation pt01801780
   westock sector forecast pt01801780
3. 解读链条：
   - finance：`revenueTTM` / `netProfitTTM` / `roeTTM` / `debtRatio` → 当下盈利与杠杆
   - valuation：`peTtm` + `pePercentile5y` 等百分位（历史区间返回 `PeTTM`/`PbLF` 等字段）→ 相对历史贵不贵
   - forecast：未来 3 年 `netProfitYoy` / `pe` / `peg` → 机构一致预期增速与估值
4. 可选历史区间：westock sector finance pt01801780 --start 2020-01-01 --end 2026-03-31
   或 westock sector valuation pt01801780 --start 2026-01-01 --end 2026-06-25
5. 多行业对比：截面命令支持逗号批量
   westock sector valuation pt01801780,pt01801080
   westock sector forecast pt01801780,pt01801080
   westock sector finance pt01801780,pt01801080
6. 输出：基本面→估值→预期三段分析，指出增速与估值是否匹配

> **职责边界**：`westock sector oper` = 行业经营指标（产量/库存等，传行业中文名）；`westock sector finance/valuation/forecast` = 申万行业财报/估值/一致预期（传 pt 代码）。
```

---

## 六、研究（评分/评级/预期/研报）

> 命令：`westock score` `westock rating` `westock consensus` `westock report`

### 6.1 机构评级与一致预期分析

```
用户："看看茅台的机构评级和一致预期"

AI 步骤：
1. 搜索股票：westock search 贵州茅台 → sh600519
2. 查询评级数据：westock rating sh600519
   → 解析当前评级家数（ratingBuyCnt/ratingHoldCnt/ratingSellCnt/ratingCnt/targetPriceAvg）与 monthlyRatings 月度趋势（buyIncRatio/decSellRatio）
3. 查询一致预期：westock consensus sh600519
   → 解析 EPS/净利润/营收的一致预期值和增长率
4. 查询评分：westock score sh600519
   → 解析综合评分、细分维度评分
5. 输出机构研究综合报告
```

### 6.2 研报查询

```
用户："看看最近有哪些关于茅台的研报"

AI 步骤：
1. 搜索股票：westock search 贵州茅台 → sh600519
2. 查询研报列表：westock report list sh600519 --limit 10
   → 解析研报标题、类型（typeStr）、评级（tzpj）、发布时间（time）等字段（标题中通常含券商名）
3. 输出研报摘要和核心观点
```

---

## 七、事件（事件标签/风险事件/投资日历/停复牌）

> 命令：`westock risk` `westock event` `westock calendar`

### 7.1 投资日历查询（个股事件日历）

```
用户："本周有哪些个股事件？" / "今天有哪些股票分红/发财报？"

AI 步骤：
1. 查询指定日期的个股事件：westock calendar --date 2026-03-10
   → 按事件类型分组输出（财报发布/分红派息/新股发行/停复牌/会议/限售解禁/增发）
2. 默认查当天，可按 --date 指定日期，--market 指定市场（hs/hk/us）
3. 按事件类型筛选：westock calendar --date 2026-03-10 --event dividend --market hs
   → --event 取值：financial_report/dividend/ipo/suspension/meeting/share_unlock/seo/all
4. 多类型用逗号分隔：westock calendar --date 2026-03-10 --event dividend,financial_report
5. 若需查本周，逐天查询周一至周五各天数据，汇总输出
6. 宏观经济日历请使用 westock macro indicator cn_calendar_future|cn_calendar_hist
```

> `westock calendar` 是个股事件日历（查某天哪些股票有分红/财报/IPO等事件）。宏观经济日历用 `westock macro indicator cn_calendar_future|cn_calendar_hist`。
> 停复牌查 `westock calendar --event suspension`，三市场均支持。

### 7.2 公司事件明细（event）

```
用户："茅台股本结构如何？" / "腾讯近期有分红事件吗？（问机构评级改用 westock rating）"

AI 步骤：
1. 先看各市场支持的事件类型：westock event --list
2. 按类型查明细（市场自动路由）：
   westock event sh600519 --type shares        # A股 股本结构
   westock event sh600519 --type institution   # A股 机构持股
   westock event hk00700 --type dividend       # 港股 分红（机构评级请用 westock rating hk00700）
3. 风险类事件（质押/解禁/诉讼/ST 等）走 westock risk；非风险公司事件走 westock event
```

### 7.3 风险细查链路（risk）

```
用户："看看 sh600519 有没有质押风险"

AI 步骤：
1. 先看全部风险事件：westock risk sh600519
2. 若看质押/解禁等指定类型：westock risk sh600519 --types pledge,unlock
3. 输出按 `eventType | eventDate | title | desc`，从 `desc` 文本提取质押、解禁、诉讼等细节（接口不返回旧结构化字段）
4. 输出风险细节（暂无事件时如实说明"暂无风险事件"）
```

### 7.4 高管变动 / 增减持 / 评级变动监控（risk 新类型）

```
用户："最近哪些高管在减持茅台"

AI 步骤：
1. 拉取高管增减持事件：westock risk sh600519 --types executivetransfer
   （别名 executive 也可：--types executive）
2. 输出每条事件的 eventType/eventDate/title/desc，从 desc 文本提取高管姓名、变动方向、数量、均价等
3. 输出增减持汇总
```

```
其他 risk 类型：
- westock risk <code> --types leaderchange     # 高管变动（任免）
- westock risk <code> --types bondrating       # 可转债风险提醒/评级信息
```

---

## 八、资讯（新闻、公告、原文）

> 命令：`westock news list/detail` `westock notice list/detail`

### 8.1 公告全文查询

```
用户："查看贵州茅台最近的财务公告内容"

AI 步骤：
1. 搜索股票：westock search 贵州茅台 → sh600519
2. 查询公告列表：westock notice list sh600519 --type 1
3. 从列表中获取公告ID（如 nos1224809143）
4. 查询公告内容：westock notice detail nos1224809143
   → 格式化输出标题、发布时间、关联股票、相关链接（PDF/原文/翻译），A股/北交所直接展示正文内容，港股/美股展示PDF下载链接
5. 直接基于格式化输出，输出公告内容摘要
```

### 8.2 新闻与资讯查询

```
用户："看看最近有哪些关于茅台的新闻"

AI 步骤：
1. 搜索股票：westock search 贵州茅台 → sh600519
2. 查询新闻列表：westock news list sh600519 --limit 20
   → 解析新闻标题、来源、发布时间、摘要
3. 可选：查询市场资讯：`westock news list sh000001,sz399001,sz399006 --limit 20`（沪深指数）
   → 解析市场要闻、政策动向
4. 可选：查询新闻详情：westock news detail <newsId>
5. 输出新闻摘要和关键信息
```

---

## 九、资金（二级市场资金）

> 命令：`westock capital flow` / `westock capital short` / `westock capital margin` / `westock capital block` / `westock capital north-holding`

### 9.1 批量资金流向分析

```
用户："对比腾讯和美团的资金流向"
→ westock capital flow hk00700,hk03690 --date 2026-03-10 → 一次查询两只 → 解析批量查询结果 → 对比资金面
```

### 9.2 A股资金流向分析

```
用户："分析中芯国际的资金面"
→ westock capital flow sh688981 → 解析 MainNetFlow/JumboNetFlow → 输出资金面判断
```

### 9.3 港股资金与卖空分析

```
用户："腾讯控股的资金流向情况"
→ westock capital flow hk00700 → 解析 TotalNetFlow/MainNetFlow/RetailNetFlow → 输出资金分析

用户："腾讯控股的卖空情况如何"
→ westock capital short hk00700 → 解析 ShortShares/ShortRatio → 卖空比率>15%需关注
```

### 9.4 美股卖空数据分析

```
用户："苹果公司的卖空情况"
→ westock capital short usAAPL → 解析 ShortRatio/ShortShares/ShortRecoverDays → ShortRatio>10%或ShortRecoverDays>5天需关注
```

### 9.5 北向资金持仓查询

```
用户："贵州茅台北向资金持仓情况怎么样？"
→ westock capital north-holding sh600519
→ 解析最新季 + 次新季：holdingCap/holdingRatio/holdShares/capChgQ/capChgY
→ 输出季度对比表（持股市值、持股比例、季年变动）

用户："电子行业北向资金持仓分布如何？"
→ 若用户未给代码：westock search 电子 --type sector → 取板块代码
→ westock capital north-holding pt01801080
→ 解析 HoldingCap/CapChgQ/CapChgY
→ 注意：仅支持申万行业，概念/地域板块不支持

用户："今天北向成交最活跃的股票有哪些？"
→ 不在本 Skill：改用 westock screen ranking --type north_active_d（固定 Top20 日榜）
```

---

## 十、简况（公司基本信息/股东/分红/回购）

> 命令：`westock profile` `westock shareholder` `westock dividend/calendar` `westock buyback`

### 10.1 分红数据查询

```
用户："贵州茅台的分红情况如何？"
→ westock search 贵州茅台 → 获取 sh600519
→ westock dividend sh600519 → 解析分红明细（reportEndDate, dividendPlan, cashDiviRMB 等）
→ 输出分红情况分析
```

### 10.2 跨市场分红历史对比

```
用户："对比腾讯和苹果近3年的分红记录"
→ westock dividend hk00700,usAAPL --years 3
→ 解析批量查询结果 中各股票的 plans[]
→ 注意货币差异：港股 cashDivPerShare（港元）、美股 dividend（美元）
→ 输出跨市场分红对比分析
```

### 10.3 A股分红历史查询

```
用户："查看贵州茅台近5年的分红记录"

AI 步骤：
1. 搜索股票：westock search 贵州茅台 → sh600519
2. 查询分红历史：westock dividend sh600519 --years 5
3. 解析 plans[] 中的分红方案（reportEndDate, cashDiviRMB, dividendPlan）
4. 注意：A股分红数据为"每10股派息"（cashDiviRMB）
5. 分析每年分红趋势（分红金额、分红频次、股利支付率变化）
6. 输出分红历史趋势分析
```

### 10.4 港股分红历史查询

```
用户："查看腾讯近几年的分红记录"

AI 步骤：
1. 查询分红历史：westock dividend hk00700 --years 5
2. 解析 plans[] 中的分红方案
3. 分析每年分红趋势（每股派息、合计派现、分红频次）
4. 输出分红历史趋势分析
```

### 10.5 分红历史自定义年数

```
用户："查看苹果近10年的分红记录"

AI 步骤：
1. 查询分红历史：westock dividend usAAPL --years 10
2. 解析 plans[] 中的分红方案
3. 分析美股季度分红特征（每季度分红金额、年度累计）
4. 注意：`dividend` 顶层另返回 `splitInfo` 拆合股信息数组（无拆合股记录时为空数组）
5. 输出长期分红趋势分析
```

### 10.6 跨市场分红历史对比

```
用户："对比贵州茅台、腾讯和苹果近3年的分红情况"

AI 步骤：
1. 批量查询分红历史：westock dividend sh600519,hk00700,usAAPL --years 3
2. 解析批量查询结果 中各股票的 plans[]
3. 注意各市场数据格式差异：
   - A股：cashDiviRMB（每10股派息，元）
   - 港股：cashDivPerShare（每股派息，港元）
   - 美股：dividend（每股分红，美元）
4. 统一换算为每股派息金额进行对比
5. 输出跨市场分红对比分析
```

### 10.7 分红除权日查询

```
用户："苹果什么时候除权派息？"

AI 步骤：
1. 搜索股票：westock search 苹果 → usAAPL
2. 查询分红历史：westock dividend usAAPL --years 5
3. 解析 plans[] 中的除权日列表
4. 展示每次的除权日、支付日、每股分红
5. 输出分红除权日历
```

### 10.8 股东研究分析

```
用户："查一下茅台的十大股东"

AI 步骤：
1. 搜索股票：westock search 贵州茅台 → sh600519
2. 查询股东数据：westock shareholder sh600519
3. 解析 top10Shareholders（十大股东）和 top10FloatShareholders（十大流通股东）
4. 解析 shareholderNum（股东户数）→ 总户数/A股户数/环比变动/户均持股
5. 分析持股集中度、机构/个人占比、持股变动趋势
6. 输出股东结构分析报告
```

### 10.9 港股股东结构分析

```
用户："腾讯的十大股东是谁？"

AI 步骤：
1. 查询股东数据：westock shareholder hk00700
2. 解析 top10Shareholders（十大股东）行字段：name / no / holdShares / holdPct / holdChange
3. 输出主要股东持股比例与变动
```

> 港股 `westock shareholder` 仅返回 `top10Shareholders`（十大股东）区块，不返回机构持仓统计/股东分布；用户问港股机构持仓时如实说明不支持，不要编造。

### 10.10 公司回购查询

```
用户："查看小米最近的回购情况"

AI 步骤：
1. 搜索股票：westock search 小米集团 → hk01810
2. 查询回购数据：westock buyback hk01810
3. 解析回购明细：日期、回购股份、回购金额、回购均价
4. 计算累计回购金额、平均回购价格
5. 输出回购分析
```

---

## 十一、财务（三大报表/财报披露日历）

> 命令：`westock finance` `westock disclosure`

### finance 能力速查

- `westock finance <代码>` / `westock finance <代码1>,<代码2>`：默认三大报表（`income` + `balance` + `cashflow`），支持 `--limit` 或 `--start` / `--end`
- `westock finance <代码> --type income|balance|cashflow`：仅拉指定单表

### 使用原则（★ 必读）

> **按用户意图选择 --type 单表**，只在用户明确要求跨表综合分析时才用默认 all。

| 用户意图 | 应查表 | 命令 |
|---------|-------|------|
| 营收/利润/ROE/毛利率/增长率 | **income** | `westock finance <代码> --type income` |
| 资产/负债/偿债能力/ROA | **balance** | `westock finance <代码> --type balance` |
| 经营/投资/筹资现金流 | **cashflow** | `westock finance <代码> --type cashflow` |
| "综合分析""全面财报" | 三大表 all | `westock finance <代码>`（默认） |

常用中文指标 → 英文字段映射：营业收入 = `TotalOperatingRevenue` / `OperatingRevenue`（income 表），归母净利润 = `NPParentCompanyOwners`（income 表），总资产 = `TotalAssets`（balance 表），经营现金流净额 = `NetOperateCashFlow`（cashflow 表）。

**只在用户明确要求跨表综合分析时才用默认 all 模式。**

### 11.1 财务分析

```
用户："分析贵州茅台的盈利能力"
→ westock finance sh600519 --type income --limit 4 → 提取关键指标 → 计算同比/环比 → 输出分析结论

用户："招商银行营业收入是多少"
→ westock finance sh600036 --type income --limit 1
→ 直接读取 TotalOperatingRevenue / OperatingRevenue 列
```

### 11.2 多股财报对比（三大表）

```
用户："对比小米和腾讯的财报"
→ westock finance hk01810,hk00700 --limit 1
→ 解析批量三大表 → 输出对比分析
```

### 11.3 单表多期对比

```
用户："看看浦发银行和招商银行最近4期的利润表"
→ westock finance sh600000,sh600036 --type income --limit 4
→ 解析批量查询结果 → 提取各期营收、净利润、毛利率
→ 计算同比/环比增长率 → 输出两家银行盈利能力对比

用户："查看腾讯最近4期的综合损益表"
→ westock finance hk00700 --type income --limit 4
```

### 11.4 财报披露日查询

```
用户："茅台什么时候发财报？"

AI 步骤：
1. 搜索股票：westock search 贵州茅台 → sh600519
2. 查询财报披露日历：westock disclosure sh600519
3. 解析返回行中的 `reportEndDate`/`disclosureDate`/`disclosureEndDate`/`disclosureDesc` 字段
4. 区分已披露和预约披露日期
5. 输出最近的财报披露日历
```

---

## 十二、ETF（ETF 全维度）

> 命令：`westock etf profile` / `overview` / `holdings` / `nav`

### 12.1 ETF 全景分析

```
用户："分析一下沪深300ETF的基本情况"

AI 步骤：
1. 搜索 ETF：westock search 沪深300ETF --type etf → sh510300
2. 查询基金档案：westock etf profile sh510300
3. 查询运作概览：westock etf overview sh510300
4. 解析基本信息：代码/名称/日期、基金管理人（advisorCompany）、跟踪指数（trackIndexName）、总资产（totalAsset）、费率（subscriptionFee/managementFee/custodyFee/serviceFee）
5. 解析档案附加字段：`assetClass` / `investmentStyle` 分类与 `managers[].name` 基金经理姓名；`specificDirection`、`subField`、经验年限、任职回报、资产配置、历任履历不属于返回字段
6. 解析规模/净值：单位净值（netValue）、总资产/规模（totalAsset/etfSize）、当日及多周期涨跌幅（chgPct/chgPct5D/20D/60D/52W）
7. 输出 ETF 全景分析报告：溢折率、最大回撤、份额、净申购不属于 `etf overview` 返回字段，不得编造
```

### 12.2 ETF 持仓分析

```
用户："沪深300ETF的重仓股有哪些？"

AI 步骤：
1. 搜索 ETF：westock search 沪深300ETF --type etf → sh510300（确认场内 ETF）
2. 查询成分股：westock etf holdings sh510300
3. 解析 sections 区块：`topStockChanges`（重仓股涨跌：code/name/ratio/rate/change）与 `holdings`（季报重仓股 `key_stocks`，通常最新报告期前 10 大重仓：code/name/ratio；非每日全量申赎清单）
4. 仅需成分股列表时可用：westock etf holdings sh510300 --limit 10（支持 --offset 分页）
5. 输出 ETF 持仓分析
```

### 12.3 ETF 净值趋势分析

```
用户："沪深300ETF近一个月净值走势如何？"

AI 步骤：
1. 搜索 ETF：westock search 沪深300ETF --type etf → sh510300
2. 查询净值历史：westock etf nav sh510300 --start 2026-02-10 --end 2026-03-10
3. 解析每日净值、净值涨跌（`navChange`/`navChangePct` 由相邻日 `nav` 差分计算；区间内首日无前值）
4. 计算区间收益率、最大回撤
5. 输出净值趋势分析
```

### 12.4 ETF 费用对比

```
用户："对比沪深300ETF和创业板ETF的费用"

AI 步骤：
1. 搜索 ETF：westock search 沪深300ETF --type etf → sh510300
2. 搜索 ETF：westock search 创业板ETF --type etf → sz159915
3. 批量查询档案：westock etf profile sh510300,sz159915
4. 对比费用：认购费率、管理费率、托管费率、销售服务费（无数据时字段为 `-`，说明该 ETF 暂无费率数据）
5. 对比规模/净值/多周期涨跌幅（etf overview）
6. 输出 ETF 费用对比分析
```

### 12.5 ETF 溢折率分析

```
用户："分析一下沪深300ETF的溢折率情况"

AI 步骤：
1. 查询运作概览：westock etf overview sh510300
2. 说明 `etf overview` 不提供溢折率/IOPV（无 `etfDisc`/`etfDiscAvg*` 字段），`westock quote` 也不返回 IOPV，无法准确计算溢折率
3. 如实告知用户不提供该指标，不要编造溢折率
```

### 12.6 ETF 基金经理稳定性分析

```
用户："沪深300ETF的基金经理稳定吗？历任都有谁？"

AI 步骤：
1. 查询基金档案：westock etf profile sh510300
2. 解析 profile 返回的经理信息：`managers[]` 仅 `name` 有值（现任基金经理姓名），`intro`/`experienceYears`/`returnDuringTenure` 为空/0，无历任履历
3. 仅基于返回的现任经理姓名作答；该命令不提供历任履历，用户问及历任经理时说明仅支持查询现任基金经理姓名，不要编造
4. 输出基金经理信息结论
```

---

## 十三、发现（搜索/热搜）

> 命令：`westock search` `westock hot stock/news/sector/etf`

### 13.1 查看市场热搜

```
用户："今天市场有哪些热门股票？"

AI 步骤：
1. 查询热搜股票：westock hot stock
   → 输出字段 `code`/`name`/`zxj`（最新价）/`zdf`（涨跌幅%）/`stock_type` 等
2. 可选：查询热门板块：westock hot sector
3. 可选：查询热搜ETF：westock hot etf
4. 可选：查询热文排名：westock hot news --limit 20
5. 直接基于格式化输出，综合输出市场热点概览
```

### 13.2 行业板块分析

```
用户："今天哪些行业板块涨得好？资金在流向哪里？"

AI 步骤：
1. 查询板块行情榜：westock sector ranking
   → 输出行业/概念板块排行（默认涨幅降序；--type 可切换主力净流入等字段、--order asc 升序）
2. 直接基于格式化输出，输出行业板块资金面和涨幅分析
```

---

## 十四、宏观（宏观指标）

> 命令：`westock macro list/indicator`

### 14.1 查看最新核心宏观指标

```
用户："当前宏观经济面怎么样？"

AI 步骤：
1. 查询最新核心宏观指标：westock macro indicator cn_core
2. 解析返回的各项核心指标数据（会自动返回 p1 和 p2 两个数据集）
3. 从 GDP 增速、CPI/PPI、PMI、社融、M2 等维度综合分析
4. 输出宏观经济面全景概览
```

### 14.2 PMI 趋势分析

```
用户："看看最近半年PMI走势"

AI 步骤：
1. 查询 PMI 区间数据：westock macro indicator cn_pmi --start 2024 --end 2025
2. 提取每月制造业 PMI 当期值（`date`/`value`/`unit`；`清单` 为「制造业PMI:中国:当期值:月」）
3. 分析制造业 PMI 是否连续处于荣枯线（50）以上
4. `cn_pmi` 只返回制造业 PMI 单序列，不返回非制造业/综合 PMI 及新订单/生产/就业分项；用户问及时如实说明
5. 输出 PMI 趋势分析报告
```

### 14.3 GDP 全景分析

```
用户："分析一下最新的GDP数据"

AI 步骤：
1. 查询全部 GDP 相关指标：westock macro indicator cn_gdp,cn_cpi_ppi,cn_consumption,cn_investment --year 2025
2. 解析 GDP 增速（`cn_gdp` 返回「GDP(不变价):当期同比:季」单序列 `value`）
3. 分析 CPI 价格走势（`cn_cpi_ppi` 只返回「CPI(上年同月=100):当期值:月」单序列，不返回 PPI/CPI 同比分项）
4. 分析消费（社零总额）和投资（固定资产投资额）数据（内需强弱）
5. 输出 GDP 多维度分析报告（不提供的 PPI 等维度如实说明不返回）
```

### 14.4 货币政策环境判断

```
用户："当前货币政策环境如何？"

AI 步骤：
1. 查询货币指标：westock macro indicator cn_financing,cn_fundquantity,cn_fundcost --year 2025
2. 分析社融规模（`cn_financing`：社会融资规模增量当期值，单序列）
3. 分析 M2（`cn_fundquantity`：货币和准货币 M2 当期值，单序列；不返回 M1）
4. 分析利率水平（`cn_fundcost`：SHIBOR 长表，行字段 `name`/`date`/`value`/`unit`，按 `name` 区分期限/品种）
5. 综合判断货币政策取向（宽松/中性/偏紧）
6. 输出货币政策环境分析
```

### 14.5 宏观数据 + 市场联动分析

```
用户："PMI下滑对A股有什么影响？"

AI 步骤：
1. 查询 PMI 趋势：westock macro indicator cn_pmi --start 2024 --end 2025
2. 查询同期上证指数走势：westock quote sh000001
3. 对比 PMI 走势与指数走势的相关性
4. 分析 PMI 下行期间哪些板块受影响更大
5. 输出宏观-市场联动分析
```

### 14.6 通胀全景 + CPI/PPI 剪刀差

```
用户："最近通胀压力怎么样？"/"CPI和PPI差距说明什么？"

AI 步骤：
1. 查询价格指标：westock macro indicator cn_cpi_ppi --start 2024 --end 2025
2. 关注返回字段：`date`/`unit`/`value`/`清单`（`清单` 为「CPI(上年同月=100):当期值:月」）
3. 专业研判：
   - CPI 当期值（上年同月=100）持续 >100 → 价格同比上涨；<100 → 同比下跌
   - 需要核心指标可并行查 `cn_core`（按实际返回字段解读）
4. `cn_cpi_ppi` 只返回 CPI 单序列，不返回 PPI 同比、核心 CPI、CPI/PPI 剪刀差及食品/非食品等分项字段；用户问 PPI/剪刀差时如实说明不提供
5. 输出通胀压力评估（基于实际返回的 CPI 序列）
```

### 14.7 国债收益率曲线与期限结构分析

```
用户："看看国债收益率曲线"/"长短端利差怎么样？"/"是牛陡还是熊平？"

AI 步骤：
1. 查询收益率曲线：westock macro indicator cn_yield_curve --year 2025
2. 查询期限利差与曲线形态：westock macro indicator cn_term_spread --date <最新>
3. 关注核心字段：
   - `cn_yield_curve`：长表行字段 `name`（期限/品种）/`date`/`value`/`unit`/`清单`（如 2Y/5Y/10Y/30Y 关键期限点位）
   - `cn_term_spread`：宽表字段 `Yield10Y`/`Yield2Y`、`TermSpread`（10Y-2Y 期限利差，bps）
   - `CurveFormD/W/M/Q/Y`（日/周/月/季/年形态：牛陡/牛平/熊陡/熊平）
   - `LongDifD/W/M/Q/Y`、`ShortDifD/W/M/Q/Y`（长短端多周期变动）
4. 形态语义：
   - **牛陡**（短端下行更快）→ 货币宽松预期、降息周期初期
   - **牛平**（长端下行更快）→ 经济衰退预期、避险买长债
   - **熊陡**（长端上行更快）→ 经济复苏 / 通胀预期上升
   - **熊平**（短端上行更快）→ 流动性收紧、加息周期
5. 期限利差判断：
   - 利差扩大（陡峭化）→ 经济预期改善
   - 利差收窄甚至倒挂 → 衰退信号（参考美债经验）
6. 输出曲线形态判断 + 货币政策含义 + 大类资产建议
```

### 14.8 股债性价比（风险溢价）与大类资产配置

```
用户："现在股票贵不贵？"/"股债怎么选？"/"红利股有性价比吗？"

AI 步骤：
1. 查询溢价率最新水平：westock macro indicator cn_premium_value --date <最新>
2. 查询溢价率历史曲线（约 2400 条日频）：westock macro indicator cn_premium_curve --date <最新>
3. 关注核心字段：
   - DividendPremium（红利溢价率：股息率 - 10Y 国债收益率）
   - EquityPremium（股债溢价率：1/PE - 10Y 国债收益率）
   - DprPct10Y / EprPct10Y（过去 10 年历史百分位）
4. 专业研判：
   - 股债溢价率 10Y 分位 > 80% → 股票相对债券极具吸引力（市场底部信号）
   - 股债溢价率 10Y 分位 < 20% → 股票相对债券偏贵（市场高估区）
   - 红利溢价率 10Y 分位 > 80% → 红利策略性价比高，适合配置高股息蓝筹
   - 红利溢价率持续走高 → 资金"避险"特征，关注银行/煤炭/电力/运营商
5. 历史曲线趋势：
   - 拐点识别：从历史高位回落 → 风险资产开始反攻
   - 持续走低 → 警惕股票泡沫，债券吸引力上升
6. 输出大类资产配置建议（股 vs 债 vs 红利）
```

### 14.9 流动性投放与货币市场利率

```
用户："央行最近在投放还是回笼？"/"MLF 利率怎么走？"

AI 步骤：
1. 查询政策利率：westock macro indicator cn_mlf --year 2025
2. 查询货币市场利率：westock macro indicator cn_fundcost --year 2025
3. 关注核心字段（均为长表）：`name`（利率品种/期限）、`date`、`value`、`unit`、`清单`
4. 专业研判：
   - 逆回购/政策利率下行 → 流动性宽松；上行 → 收紧
   - SHIBOR 短端与长端走势对比 → 银行间资金面松紧
   - SHIBOR 1Y 相对政策利率的利差走扩 → 银行负债成本压力
5. 政策信号：政策利率下调 → 引导 LPR 下调，传导至实体融资成本
6. `cn_mlf`/`cn_fundcost` 只返回利率时序，不返回 MLF 操作金额/余额/净投放等操作量字段；用户问投放/回笼量时如实说明不提供
7. 输出货币政策操作意图 + 流动性松紧度评估
```

---

## 十五、期货（外盘商品/金融期货 + 港股股指期货）

> 命令：`westock futures detail` + `westock search --type futures` + `westock quote`（支持期货代码）

### 15.1 期货行情查询（关键词→代码→行情）

```
用户："现在国际金价多少？"

AI 步骤：
1. 关键词找代码：westock search 黄金 --type futures → fuGC（COMEX黄金）
2. 查询行情：westock quote fuGC
3. 解析最新价、涨跌幅、货币单位（USD）
4. 说明为延时行情（isDelayed），并给出生成时间
```

### 15.2 期货合约资料查询

```
用户："WTI原油期货的合约规格是怎样的？"

AI 步骤：
1. 关键词找代码：westock search 原油 --type futures → fuCL（WTI原油，NYMEX）
2. 查询合约资料：westock futures detail fuCL
3. 解析交易所、合约规模、货币币种、最小变动单位、交易时间、所在时区
4. 输出合约规格说明
```

---

## 十六、外汇（离岸人民币/主要货币对/美元指数）

> 命令：`westock forex list` + `westock search --type forex` + `westock quote`/`westock kline`/`westock minute`（支持外汇代码 `fx*`）

### 16.1 外汇行情查询（关键词→代码→行情）

```
用户："离岸人民币现在多少？"

AI 步骤：
1. 关键词找代码：westock search 离岸 --type forex → fxCNH（离岸人民币）
2. 查询行情：westock quote fxCNH
3. 解析最新价、涨跌幅
4. 给出生成时间
```

### 16.2 外汇走势查询（K线/分时）

```
用户："美元日元近一个月走势如何？"

AI 步骤：
1. 关键词找代码：westock search 美元日元 --type forex → fxUSDJPY
2. 查询日K：westock kline fxUSDJPY --period day --limit 30
3. 解析区间高低点、涨跌幅，描述趋势
4. 提示：外汇仅提供当日分时（minute），不支持五日分时
```

---

## 十七、债券（可转债）

> 命令：`westock quote`/`westock minute`/`westock kline`（支持可转债代码 沪 `sh11xxxx`/`sh13xxxx`、深 `sz12xxxx`）+ `bond`（转债要素：发行人/规模/条款价格）

### 17.1 可转债行情查询（价格 + 基础行情）

```
用户："兴业转债现在行情怎么样？"

AI 步骤：
1. 查询行情：westock quote sh113052
   （返回通用行情字段，含债券简称 name、最新价、涨跌幅、成交额/换手等；不返回转债维度字段）
2. 解析通用字段：最新价、涨跌幅、成交额、换手率
3. 如需转股价值、转股溢价率、双低、规模、剩余期限、票面利率等，改用 `westock bond sh113052` 获取（不返回评级/到期收益率）
4. 如实说明行情接口不提供转债维度字段，不做投资建议
```

### 17.2 可转债基本面与条款（详情）

```
用户："兴业转债的规模、剩余期限和强赎触发价是什么？"

AI 步骤：
1. 查询详情：westock bond sh113052
   → 返回字段：发行人、正股代码、总规模、剩余期限、起息日、最新票面利率、转股价、转股起始日、转股价值、纯债价值、转股溢价率、双低、强赎触发价等
2. 按返回的「项目/内容」表客观说明规模、剩余期限、转股价与强赎触发价等（不返回的字段不要编造）
3. 如需行情价格/成交量，另行 `westock quote sh113052`（仅通用行情字段）
```


---

## 十八、复合分析工作流（多命令编排 · 采样非全量）

> 以下场景需组合多个**原子命令**完成。westock 只提供原子能力、**不含脚本**；复合分析由 AI 编排原子命令实现。为控制调用次数与耗时，统一遵守四条**编排纪律**：
> 1. **批量**：`buyback` / `finance` / `quote` 均支持逗号一次多 code，禁止逐只循环调用；但**代码上限不同**——`quote` 无上限，`buyback` / `finance` **单次最多 10 只**（超限直接参数报错）且开销随只数增长，所以出池 20~30 只必须按 10 只分批；`trade-calendar` 一次拿全年。各命令上限见 [commands.md §〇](./commands.md#〇批量与代码上限)。
> 2. **并行**：无依赖的调用（如按不同日期分组的多条 `quote --date`）同一轮并行发出。
> 3. **限量采样**：开放筛选出池时用小 `--limit`（如 20~30），**基于 Top N 代表性样本**，不做全市场全量。
> 4. **早停降级**：候选池过大先采样；数据不足/缺失直接如实交付边界，改参重跑不超过 1 次。
>
> ⚠️ 交付时须注明「**基于 Top N 样本，非全量统计**」。

### 18.1 事件后收益统计（如"回购披露后普遍表现"）

**候选池来源（决定是否跨技能）**：
- 用户**已给定股票池** → 纯 westock 完成（从第 2 步开始）。
- **开放式筛选**（如"所有做过回购的股票"）→ 出池属选股能力，先由 **westock-screener** 的 `screen event` 筛出并限量，拿到 code 列表再回到本流程（跨技能）。

```
调用链（以 2026 年回购为例，控制在 ~15 次调用内）：
1. 出池并限量（screener，仅开放筛选时）：
   screen event --type buyback --limit 30                 # Top 30 样本（buyback = 回购一月内）
2. 批量补披露日（data，单次上限 10 只，30 只分 3 批）：
   westock buyback code1,...,code10 --start 2026-01-01 --end 2026-12-31
   # 同样再补 code11~code20、code21~code30 两批
3. 一次拿全年交易日（data，1 次）：
   westock trade-calendar --year 2026 --trading-only
4. 按披露日分组批量查前复权收盘（data，同一披露日一批，可并行）：
   westock quote codeA,codeB --date <披露日基准交易日>
   westock quote codeC     --date <下一交易日>
5. 本地聚合统计：中位数 / 上涨占比 / 分布
```

**收益口径红线**：
- 基准价 = **披露日当日或此前最近交易日**收盘价；收益 = `(下一交易日收盘 / 基准收盘 − 1)`。
- 用 `quote --date` 取值（指定日期已自动取**前复权**价，`change/change_percent` 亦按前复权重算）；**禁止**用下一交易日 quote 的 `change_percent` 直接代替上述口径。
- **禁止**用自然日/工作日近似替代 `trade-calendar` 定交易日。
- 回购事件取**披露日**（公告日），不用回购记录的 `date`（回购日期）代替。

### 18.2 多年 ROE 验证（如"连续 5 年 ROE≥15%"）

**候选池来源**：开放筛选 → 先由 **westock-screener** `screen condition` 初筛（跨技能）；已给定池 → 直接从第 2 步开始。

```
调用链（控制在数次调用内）：
1. 初筛并限量（screener，仅开放筛选时）：
   screen condition --expression 'intersect([ROETTM > 15, PE_TTM > 0])' --limit 20
2. 批量取年报（data，单次上限 10 只，20 只分 2 批；必须 --fields all）：
   westock finance code1,...,code10 --fields all --limit 24
   # 同样再补 code11~code20 一批
3. 本地逐只验证：取年报（EndDate 以 -12-31 结尾）ROE
   （ROEWeighted，或 归母净利润 / 股东权益 推算），按 连续 / 最低 / 平均 N 年判定达标
```

**口径红线**：
- 单期 `ROETTM` ≠ 多年连续 ROE，多年验证**必须读年报序列**。
- `finance` 默认 `core` 已含 `TotalShareholderEquity` 与 `ROEWeighted`；但单期 `ROETTM` 不等于多年连续 ROE，多年验证仍须读年报序列（必要时 `--fields all` 取得完整历史字段）。
- 若仅用 `ROETTM` 单期初筛、未做年报验证，答案须标注「**ROETTM 单期初筛，未验证多年连续达标**」。

### 18.3 板块 / 指数成份对比（交集 / 差集 / 重合占比）

纯 westock 完成，无需跨技能。

```
调用链（2 次查询，可并行）：
1. 代码类型判断：
   pt* / sw*_* → 板块，用 sector constituent
   sh/sz 6 位、cs*、hk 字母开头 → 指数，用 index constituent
2. 并行取两边成份：
   westock sector constituent pt02003578
   westock index  constituent sh000300
3. 本地对成份代码集合求：交集 / 仅 A / 仅 B / 重合占比（占 A、占 B 各一个百分比）
```

> 只有板块/指数名称时：先 `westock search <关键词> --type sector`（或 `--type index`）取 code；多个关键词可**一轮并行** search，合并去重后再取 code。

---

**记住**：westock 是数据查询工具，AI 负责数据分析和洞察！