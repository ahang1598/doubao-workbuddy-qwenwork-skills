# WeStock Data - AI 深度参考指南

> **定位**：本文档提供详细的数据格式参考、分析模板。命令列表和基本用法请参见 [SKILL.md](../SKILL.md)。
> 完整分析场景示例请参见 [scenarios-guide.md](./scenarios-guide.md)。

---

## 零、常见需求 → 命令速查

从「想查什么」反查命令，避免在长文档中逐节翻阅。命令细节见后续章节。

| 想查什么 | 用哪个命令 |
|---|---|
| 个股实时行情、涨跌幅、总市值 | `westock quote <codes>` |
| 分时走势 | `westock minute <code>` |
| 历史 K 线 | `westock kline <code> --period day` |
| 技术指标（MA / MACD / KDJ / RSI…） | `westock technical <codes>` |
| 筹码成本分布 | `westock chip <code>` |
| 资金流向（主力 / 超大单） | `westock capital flow <codes>` |
| 两融（融资融券） | `westock capital margin <code>` |
| 龙虎榜 | `westock lhb` / `westock capital lhb` |
| 财务报表（三大表） | `westock finance <code>` |
| 公司概况 | `westock profile <code>` |
| 股东户数 / 十大股东 | `westock shareholder <code>` |
| 公司回购（回购金额、股数、均价） | `westock buyback <code>` |
| 分红派息 | `westock dividend <code>` |
| 增发 / 解禁 / 风险事件 | `westock risk <code>` |
| 机构评级、目标价 | `westock rating <code>` |
| 一致预期（盈利预测） | `westock consensus <code>` |
| 财报披露日历 | `westock disclosure` |
| 板块行情与排行 | `westock sector ranking` |
| ETF 档案 / 持仓 / 净值 | `westock etf profile <code>` |
| 指数成份股 | `westock index constituent <code>` |
| 涨跌停分布 | `westock changedist` |
| 市场宽度总览 | `westock market-overview` |
| 搜索股票 / 板块代码 | `westock search <关键词>` |
| 新闻（个股、指数、板块） | `westock news list` |
| 热搜榜（股 / 新闻 / 板块 / ETF） | `westock hot stock` |

---

## 一、输出格式

命令执行后输出 **Markdown 表格**，AI 直接从表格中读取数据进行分析。

**单股查询**：输出一个 Markdown 表格，每列对应一个数据字段。

**批量查询**：输出批量摘要行 + 每个 symbol 的独立表格。

**查询失败**：输出 JSON 格式的错误信息（含 `success: false` 和 `error` 对象）。

---

## 二、各命令数据格式

### 实时行情（`westock quote`）

输出表格列（基础行情字段，按市场可用情况返回）：
`code | name | symbol | market_type | market_name | price_currency | price | prev_close | open | high | low | volume | amount | change | change_percent | turnover_rate | volume_ratio | range_pct | avg_price | time | total_market_cap | circulating_market_cap | high_52week | low_52week | chg_5d | chg_10d | chg_20d | chg_60d | chg_ytd`
（A股另返回 `chg_5min`/`chg_52w`/`chg_180d`/`consecutive_limit_up_days`/`consecutive_limit_down_days`；港股返回 `chg_180d`；美股不返回 `chg_180d`/`chg_52w`/连板天数）

> **币种**：金额字段（`price`/`amount`/市值等）的币种**直读 `price_currency` 列**：A 股 = **RMB**（人民币元）、港股 = **HKD**（港元）、美股 = **USD**（美元）。

> **单位口径**：`price`/`open`/`high`/`low`/`prev_close`/`avg_price` = 元（币种见上）；`volume` = **手**（A股）/ **股**（港股、美股，见 §4.1）；`amount` = 元（币种见上；÷1e8=亿元）；`total_market_cap`/`circulating_market_cap` = **亿元**（接口直接返回亿值，如 3570.39 即 3570.39 亿元，**勿再 ÷1e8**）；`change_percent`/`turnover_rate`/`range_pct` = %（接口直接返回百分数值，勿再 ×100）；`volume_ratio` = 量比（无量纲）；`high`/`low` = 当日盘中最高/最低、`high_52week`/`low_52week` = 近 52 周最高/最低（**未复权**，与 `avg_price` 同为原始绝对价）、`prev_close` = 昨收。

> **字段范围**：估值（`pe_ratio`/`pe_fwd`/`pe_lyr`/`pb_ratio`/`dividend_ratio_ttm`）、股本（`total_shares`/`float_shares`）、涨跌停价、盘前集合竞价/盘前盘后/夜盘、内外盘/委比、每手/ADR/EPS TTM 等字段不返回；需要这些字段时不要依赖 `quote`。总市值/流通市值：A 股返回两者，港股返回 `total_market_cap`，美股不返回。

> **`time` 字段**：行情快照的**交易日**（`YYYY-MM-DD`），非精确到时分的时间戳；港股/美股为该市场的**交易所本地日期**，非北京时间。

> **复权口径**：实时（不带 `--date`）时 `price`/`open`/`high`/`low`/`prev_close` 均为**未复权**原始价；加 `--date` 查历史日期时转为**前复权**，历史模式仅返回基础行情字段（不含区间涨跌幅、52 周高低、均价等），勿在历史日期结果里找这些字段。

**区间涨跌幅**：`chg_5d`/`chg_10d`/`chg_20d`/`chg_60d` = 近 N 个交易日累计涨跌幅(%)，`chg_ytd` = 年初至今(%)。问「最近 5/10/20/60 天涨了多少」**直接读取即可，无需用 `kline` 自算**。口径 =（终点价 − 往前第 N 个交易日收盘）/该收盘×100；终点价为最新价，加 `--date` 时为该日收盘（`chg_ytd` 仅实时返回）。盘中读实时值时终点尚未定盘，需注明时点。

#### 行情字段范围说明

当前实时行情主要返回基础行情/成交/换手/量比/市值与区间涨跌幅；A股另含 `chg_5min`/`chg_52w`/`chg_180d`/连板天数。估值、股本、涨跌停价、盘前竞价/盘前盘后、内外盘/委比、每手/ADR 等字段不返回。

> `market_type` 取值：`1`=沪A，`51`=深A，`62`=北交所，`100`=港股，`200`=美股。

#### 可转债行情说明

可转债（沪 `sh11xxxx`/`sh13xxxx`、深 `sz12xxxx`）走 `westock quote` 时返回通用行情字段（含价格、涨跌、成交、换手、`name` 债券简称等）；**不返回**转股价值、纯债价值、转股溢价率、双低、规模、评级、期限、到期收益率等转债维度字段。转债要素用 `westock bond <代码>`：返回发行人/正股代码/总规模/剩余期限/起息日/最新票面利率/转股价/转股起始日/转股价值/纯债价值/转股溢价率/双低/强赎触发价（有值才输出）。

### 财务三大表（`westock finance`）

默认输出**核心字段窄表**（`--fields core`，★ 标记字段）；`--fields all` 恢复全字段。

> **报告期与披露日**：`EndDate` = 报告期末日（如 `2026-09-30`）。披露日字段按市场不同：A股/港股为 `InfoPublDate`（如 `2026-10-31`），美股为 `EarningsReportDate`（如 `2026-11-02`）。问「哪一期」看 `EndDate`，问「财报什么时候发的」看对应披露日字段，不要把两者混用。

> ⚠️ **美股 `EndDate` 是财年标签，不是真实期末**：常见形态是 `EndDate` 落在当年 `12-31`，也可能跨到次年（如 NVDA FY2027 Q3 对应 `EndDate=2027-09-30`），与 `EarningsReportDate` 错位。判断「哪一期最新」优先看 `EarningsReportDate`（利润表无披露日字段时看 `EndDate` 的财年标签），**不要**用 `EndDate` 与当前日期比较，也不要据此推算财年。
>
> **美股披露日字段**：`EarningsReportDate` 在资产负债表/现金流量表返回，利润表不返回；默认 `--fields core` 不含披露日，需要时加 `--fields all` 查看。

> **字段后缀**：`_Q` = 单季度值；`TTM` 字段（如 `OperatingRevenueTTM`/`ROETTM`）个股三表不返回。无后缀 = 累计值。
> ⚠️ **易混淆**：`OperatingRevenue`（营业收入）≠ `OperatingProfit`（营业利润），二者数值差异大，切勿看错列。
> **比率类指标直读披露值**：ROE / ROA / 毛利率等比率类字段，优先直读报表返回值，**禁止**用「净利润 / 净资产」自行拼算后当作报表值。

#### ★ 常用中文指标 → 英文字段 快速映射

> 用户用中文问某个指标时，先查此表确定所在表 + 字段名，再发对应 `--type` 请求。

| 中文名称 | 所在表 | 英文字段 |
|---------|-------|---------|
| 营业总收入 | income | `TotalOperatingRevenue` |
| 营业收入 | income | `OperatingRevenue` |
| 营业成本 | income | `OperatingCost` |
| 营业利润 | income | `OperatingProfit` |
| 利润总额 | income | `TotalProfit` |
| 归母净利润 | income | `NPParentCompanyOwners` |
| 扣非净利润 | income | `NPDeductNonRecurringPL` |
| 研发费用 | income | `RAndD` |
| 毛利率 | income | `GrossIncomeRatio` |
| 净利率 | income | `NetProfitRatio` |
| ROE | income | `ROEWeighted` / `ROE` |
| ROIC | income | `ROIC` |
| 营收增长率 | income | `TORGrowRate` |
| 净利润增长率 | income | `NPParentCompanyYOY` |
| 基本每股收益 | income | `BasicEPS` |
| 总资产 | balance | `TotalAssets` |
| 总负债 | balance | `TotalLiability` |
| 净资产(股东权益) | balance | `TotalShareholderEquity` |
| 资产负债率 | balance | `DebtAssetsRatio` |
| 流动比率 | balance | `CurrentRatio` |
| 经营现金流净额 | cashflow | `NetOperateCashFlow` |
| 投资现金流净额 | cashflow | `NetInvestCashFlow` |
| 筹资现金流净额 | cashflow | `NetFinanceCashFlow` |

> 注：`ROA`、`QuickRatio`、`OperatingRevenueTTM`/`ROETTM` 等 TTM 字段、`FCFF`/`FCFE` 等字段个股三表不返回；以上为常用可返回字段，完整字段以 `--fields all` 实际返回为准。
>
> **使用规则**：用户只问营收/利润/ROE 等利润表指标 → `--type income`；只问资产/负债 → `--type balance`；只问现金流 → `--type cashflow`。**只在用户明确要求"三大报表""全面分析"时才不加 `--type`。**

#### 完整字段速查

三大表完整字段见运行时输出（`--fields all`）。字段名均为英文直译，可直接推断中文（如 `TotalAssets`=总资产、`Inventory`=存货、`GoodWill`=商誉、`ContractAssets`=合同资产、`TConstruInProcess`=在建工程、`DeferredTaxAssets`=递延所得税资产、`Deposit`=吸收存款）。

**关键易混淆（务必看准）**：
- `OperatingRevenue`（营业收入，主营业务）≠ `TotalOperatingRevenue`（营业总收入，含其他业务）≠ `OperatingProfit`（营业利润）
- A 股：`NPParentCompanyOwners`=归母净利润、`NPDeductNonRecurringPL`=扣非净利润
- 港股：`OperatingIncome`=营业收入、`EarningAfterTax`=税后利润、`ProfitToShareholders`=归股东利润
- 美股：`income`/`cashflow` 仅返回季度报表，字段均带 `_Q` 后缀（`Sales_Q`=营业收入、`GrossIncome_Q`=毛利、`EBIT_Q`/`PretaxIncome_Q`、`NetIncome_Q`、`BasicEPS_Q`/`DilutedEPS_Q`；现金流 `CFO_Q`/`CFI_Q`/`CFF_Q`/`Capex_Q`/`FreeCF_Q`）；`GrossMargin_Q`/`NetMargin_Q`/`EBITDA_Q` 等不返回。`balance` 返回累计期字段（`TotalAssets`/`CurrentAssets`/`CurrentLiabilities`/`ShortTermDebt`/`LongTermDebt`/`TotalLiabilities`/`TotalEquity` 等），`ShareHolderEquity`/`ROE`/`ROA`/`LiabilityToAsset` 不返回

**同比增速字段**

A 股返回的增速类字段为**累计口径**：

| 字段 | 口径 | 适用问法 |
|---|---|---|
| `NPParentCompanyYOY` | 归母净利同比（本年累计 vs 去年同期累计） | 「今年以来净利增长多少」 |
| `TORGrowRate` | 营业总收入同比（累计） | 同上 |
| `NPParentCompanyCutYOY` | 扣非净利同比（累计） | 同上 |
| `ORComGrowRate3Y` / `NPPCCGrowRate3Y` | 3 年复合增速（营收 / 归母净利，非单年同比） | 「近三年复合增长多少」 |

> 不返回 `TORGrowRate_Q` / `NPParentCompanyYOY_Q` / `NPParentCompanyCutYOY_Q` 等单季同比字段，也不返回 `OperatingRevenueGrowRate`；不要假设这些字段存在。
> 增速字段单位是 **%**（如 `0.43` 即 +0.43%），不是倍数，转述时不要再乘 100。

**金额字段单位**：营收/净利/资产等金额字段为**报表币种元**（A 股人民币元；港股以返回 `CurrencyType` 为准，如「人民币元」「港元」「美元」，如腾讯控股为人民币元，不等于报价币种 HKD；美股以 `DisclosureCurrency` 为准，通常美元），非万元/亿元；跨市场对比须先统一币种，不要拿港元/人民币直接混比。

**比率类指标**（ROE/ROA/毛利率等）直读披露值，禁止自行拼算。


### K线（`westock kline`）

输出表格列：`date | open | last | high | low | volume | amount | exchange | change_pct`

> `change_pct` = 当日涨跌幅（%），= (今收 - 前收) / 前收 × 100。

> **字段单位**：`open`/`last`/`high`/`low` = 元（币种随标的上市地：A 股人民币、港股港元、美股美元，可先用 `quote` 的 `price_currency` 确认，A 股为 `RMB`）；`volume` = **手**（A股，×100=股）/ **股**（港股、美股，与 `quote` 的 `volume` 单位**一致**）；`amount` = 元（币种同上）；`exchange` = 换手率（%）。涨跌幅**直接读 `change_pct`**（接口返回的权威值），**禁止**用 `open`/`last` 手动除以昨收反推。

> ⚠️ **判断涨停/跌停不要用 `change_pct` 阈值**：涨跌停幅度因标的而异（主板 10%、创业板/科创板 20%、北交所 30%、**ST 股 5%**，且**新股/复牌首日无涨跌停**），且涨停日涨跌幅会因涨停价四舍五入在阈值附近波动（如 9.9%~10.1%），用「≈9.9%」这类阈值判断必然误判；行情接口不返回 `price_ceiling`/`price_floor`，只能按该股实际涨跌停幅度结合 `change_pct` 近似判断。

> ⚠️ **周期支持差异**：**美股指数**（`us.DJI`/`us.IXIC`/`us.SPX` 等）**仅支持日K**（`--period day`），不支持分钟K和周/月/季/年K。

### 资金数据

#### 港股资金流向（`westock capital flow hk<代码>`）

| 字段 | 单位 | 说明 |
|------|------|------|
| `TotalNetFlow` | 港元 | 总净流入 |
| `MainNetFlow` | 港元 | 主力净流入 |
| `RetailNetFlow` | 港元 | 散户净流入 |

> 另返回 `AvgDealPrice` / `MainIn` / `MainOut` / `RetailAvgDealPrice` / `RetailIn` / `RetailOut` / `date` / `code` / `name`。

#### 港股卖空数据（`westock capital short hk<代码>`）

| 字段 | 单位 | 说明 |
|------|------|------|
| `ShortShares` | 股 | 卖空股数 |
| `ShortRatio` | % | 卖空比率（卖空股数/成交量） |

#### A股资金流向（`westock capital flow sh/sz<代码>`）

| 字段 | 单位 | 说明 |
|------|------|------|
| `MainNetFlow` | 元 | 主力净流入（正=流入，负=流出）|
| `JumboNetFlow` | 元 | 超大单净流入 |
| `BlockNetFlow` | 元 | 大单净流入 |
| `MainInFlow` | 元 | 主力流入 |
| `MainOutFlow` | 元 | 主力流出 |
| `RetailInFlow` | 元 | 散户流入 |
| `RetailOutFlow` | 元 | 散户流出 |

> 扩展字段（历史数据）：`MainNetFlow5D`/`MainNetFlow10D`/`MainNetFlow20D`（5/10/20日主力净流入）、`MainInflowRank`（流入排名）、`MainInflowCircRate`（占流通盘比例）

#### 两融数据（`westock capital margin sh/sz<代码>`）

- `finance_value` **融资余额**（问「两融余额/融资余额」默认指此项）｜`finance_buy_value` 融资买入额｜`finance_refund_value` 融资偿还额｜`net_finance_buy` 融资净买入
- `security_value` 融券余额｜`security_sell_volume` 融券卖出量｜`security_refund_volume` 融券偿还量｜`security_volume` 融券余量
- `trading_value` 两融交易/余额总额｜`diff_margin_trading` 融资融券差额｜`fina_in_total_ratio`/`secu_in_total_ratio` 融资/融券占比
- `date` 交易日；`closePrice`/`changePct` 返回 `null`（表格显示 `-`）；`summary_text` 摘要文本
- 算「近 N 日趋势」用 `--start/--end` 取逐日序列（只返回已披露交易日）；单日用 `--date`，该日尚未披露时报 `NOT_DISCLOSED`（两融通常收盘后更新）

#### 大宗交易（`westock capital block sh/sz<代码>`）

- `TurnoverPrice` 成交价(元)｜`TurnoverValue` 成交金额(元)｜`CloseDiscountRate` **折溢价率(%)**（官方口径，正=溢价/负=折价/0=平价，直接读取）
- `TradingType` 交易类型｜`BuySalesDepartment`/`SellSalesDepartment` 买/卖方营业部｜`SerialNumber` 当日笔次序号
- `BlockTradingInfos` 当日全部笔次明细（**JSON 字符串**，解析后为数组，每笔含上述字段；**当日笔数 = 数组长度**）
- 按单个交易日返回，跨区间统计用 `--start/--end`（逐交易日返回、自动跳过无成交日）；「发生多少次大宗交易」通常指**有成交的交易日数**，与「总笔数」是两个口径，回答时说明所用口径

#### 美股卖空数据（`westock capital short us<代码>`）

> ⚠️ **美股限制**：美股不支持 `westock capital flow`（资金流向），只支持 `westock capital short`（卖空数据）

| 字段 | 单位 | 说明 |
|------|------|------|
| `ShortRatio` | % | 卖空比率（卖空股数/流通股数） |
| `ShortShares` | 股 | 卖空股数 |
| `ShortRecoverDays` | 天 | 回补天数（卖空股数/日均成交量） |

#### 北向季度持仓（`westock capital north-holding <股票代码>`）

> 同时返回最新季与次新季，合并为一张表输出。

| 字段 | 单位 | 说明 |
|------|------|------|
| `discloseEnd` | YYYY-MM-DD | 披露截止日 |
| `quarter` | — | 报告期标识 |
| `holdingCap` | 元 | 持股市值（缺失时为 `-`） |
| `holdingRatio` | % | 持股比例 |
| `holdShares` | 股 | 持股数量 |
| `capChgQ` / `capChgY` | 元 | 持股市值季/年变动 |

> ⚠️ 与日度 `westock capital flow` 不同：`westock capital north-holding` 是**季度披露**口径的全市场持仓明细。

#### 港股南下资金持仓（`westock capital south-holding <港股代码>`）

输出快照持仓 + 季度持仓明细两部分。

**快照持仓（`holding`）**：

| 字段 | 单位 | 说明 |
|------|------|------|
| `holdRatio` | % | 南下资金持有比例 |
| `holdShares` | 股 | 南下资金持有股数 |
| `capChgDaily` | 港元 | 日变动市值（正=增持，负=减持）|
| `shareChgDaily` | 股 | 日变动股数（正=增持，负=减持）|
| `capChgQuarterly` | 港元 | 季变动市值 |
| `shareChgQuarterly` | 股 | 季变动股数 |

**季度持仓明细（`quarterly`）**：`period` 标注「最新季度/次新季度」，含持股市值/比例/股数及变动。

> 说明：表格展示列已归一为上述名称；底层原始字段中 `holding` 下为 `LgtHoldRatio`/`LgtHoldShares`/`LgtCapChgDaily`/`LgtShareChgDaily`/`LgtCapChgQuarterly`/`LgtShareChgQuarterly` 等 `Lgt` 前缀。

#### 申万行业北向资金持仓分布（`westock capital north-holding <板块代码>`）

> 传申万行业板块代码（如 `pt01801080`），仅支持申万行业，不支持概念/地域板块。返回对象含 `date`、`sectorCode`、`swLevel`、`industryName` 与 `holding`。

| 字段（`holding` 内） | 单位 | 说明 |
|------|------|------|
| `SW` | — | 申万行业名称 |
| `HoldingCap` | 元 | 行业北向持股市值 |
| `CapChgQ` / `CapChgY` | 元 | 持股市值季/年变动 |

### 机构评级（`westock rating`）

> A 股/港股/美股按市场自动分发，输出为 `sections` 结构（含 `summary`、`monthlyRatings` 两段）。

#### 段 1：目标价与当前评级（`summary`）

输出表格列：`ratingBuyCnt | ratingHoldCnt | ratingSellCnt | ratingCnt | targetPriceAvg`（A 股另含 `forecastInstitutions`）。

- `ratingBuyCnt`/`ratingHoldCnt`/`ratingSellCnt`：买入/中性/卖出评级家数
- `ratingCnt`：评级机构总数
- `targetPriceAvg`：机构目标价均值
- `forecastInstitutions`：预测机构数（仅 A 股返回）

#### 段 2：评级月度趋势（`monthlyRatings`，含 `latest` 最新一期及最近数月）

输出表格列：`buyIncRatio | decSellRatio | holdRatio | month | totalCnt`

- `buyIncRatio`/`holdRatio`/`decSellRatio`：买入增持/中性/减持卖出占比（%）
- `totalCnt`：该月评级机构数

> **分析要点**：看当前评级分布与目标价，以及月度买入占比/卖出占比变化判断评级动量。

### 一致预期（`westock consensus`）

按代码前缀自动分发：A 股走年度预测（`forecasts`），港股/美股走季度预测（`quarters`）。

#### A 股

输出标题含代码、名称并单列 `目标价`；预测表列含 `year | eps | revenue | netProfit | pe | pb | ps | revenueYoy | netProfitYoy | institutionCnt`（`pb` 返回 `null`，表格显示 `-`；`revenue`/`netProfit` 为元）。

#### 港股/美股

按"时间维度"展示（行=季度）。主表列含 `period | epsForecast | revenueForecast | netProfitForecast`（`revenueForecast`/`netProfitForecast` 为原始金额值）；不返回 `peRatioForecast`/`psRatioForecast`/`roeForecast`；按 `period` 升序。

**分析要点**：目标价 vs 当前价（上涨空间）、EPS/净利润增速（盈利确定性）、机构数（共识可信度）

---

### ESG 评级（`westock esg`）

查询 A 股中证 / 聚源两套 ESG 评级（仅 A 股 `sh`/`sz`/`bj`）。**与 `westock rating`（券商研报评级）和 `westock score`（量化评分）不同**。

**输出格式**：按评级机构/评级日逐行输出表格，列含：
`code | company | rating_agency | industry | rating_date | publish_date | object | esg_rating | esg_grade | e_rating | s_rating | g_rating`

| 字段 | 说明 |
|------|------|
| `code` / `company` | 证券代码（如 `600519.SH`）/ 公司名称 |
| `rating_agency` | 评级机构（如 `中证指数有限公司`、`恒生聚源2.0`） |
| `industry` | 所属行业 |
| `rating_date` / `publish_date` | 评级日 / 发布日 |
| `object` | 评级对象（如 上市公司） |
| `esg_rating` | 综合 ESG 评分（各机构口径不同） |
| `esg_grade` | ESG 字母档评级（不同机构口径不同，**不可跨机构直接比高低**） |
| `e_rating` / `s_rating` / `g_rating` | 环境 / 社会 / 治理分项评分 |

> `--source csi` 可只筛选指定来源（如中证）。数据说明：中证覆盖约 900 只，聚源覆盖更广（约 5000+），单股可能仅有聚源数据。

---

### 技术指标（`westock technical`）

> **指标**：MA_5/10/20/60/120/250、MACD（DIF/DEA/MACD）、KDJ（K/D/J）、RSI_6/12/24、BOLL（UPPER/MID/LOWER）。

#### 用法与输出

输出表格列（扁平字段名，无分组前缀）：`date | closePrice | MA_5 | MA_10 | MA_20 | MA_60 | MA_120 | MA_250 | DIF | DEA | MACD | KDJ_K | KDJ_D | KDJ_J | RSI_6 | RSI_12 | RSI_24 | BOLL_UPPER | BOLL_MID | BOLL_LOWER`（截面/批量结果另含 `code | name`；历史区间逐交易日返回）。

不指定 `--start/--end` 时返回最新一期全量指标；在截面模式（不传 `--date`/`--start`/`--end`）下附加 `--limit N` 表示"最近 N 期"（自动按区间拉取后取末尾 N 条）；指定 `--start/--end` 后按区间逐交易日返回，`--limit` 控制条数（默认 2000）。支持 A 股/港股/美股 个股及指数/ETF/板块（与 `kline` 同源；分钟 K 的标的限制同 `kline`：除美股指数外均支持）。

**典型用法**：
- `westock technical sh600000` — 日K最新一期指标
- `westock technical sh600000 --period week --start 2026-02-01 --end 2026-03-01` — 周K区间（支持 --date/--period/--start/--end/--limit，多股逗号分隔）

#### 解读要点

- **MA**：MA_5/10/20/60/120/250，短期均线在长期均线之上为多头排列
- **MACD**：DIF 上穿 DEA 为金叉（买入信号），下穿为死叉
- **KDJ**：K > 80 超买区，K < 20 超卖区
- **RSI**：RSI_6 > 70 超买，RSI_6 < 30 超卖

### 筹码成本（`westock chip`）

#### 截面

输出表格列：`code | name | date | closePrice | chipProfitRate | chipAvgCost | chipConcentration90 | chipConcentration70`

#### 历史区间

输出表格，每行一个交易日，列名同上。

**解读**：盈利率>80%=获利盘占优；收盘价>平均成本=整体盈利；集中度越低=筹码越集中（主力控盘可能）

### 板块行情与资金

> 没有独立的市场行情命令；板块/指数行情与榜单用 `westock sector ranking` / `westock sector info <代码>`；板块资金流向用 `westock capital flow <pt板块代码>`；指数行情用 `westock quote` / `westock kline`，指数表现用 `westock index performance`。

### 行业经营数据（`westock sector oper`）

查询各行业经营指标的历史序列数据，覆盖29个申万一级行业。数据包括价格、产量、销量、收入等经营指标。

**输出格式**：
- 按行业分组输出
- 每个行业输出一个 Markdown 表格，列含 `indicatorCode | indicatorName | dataPoints | latestDate | latestValue`

**返回字段说明**：

| 字段 | 说明 |
|------|------|
| `indicatorCode` | 经营指标的唯一代码/名称（`indicatorCode` 与 `indicatorName` 相同，如 `产量:煤炭:中国:年(吨)`） |
| `indicatorName` | 经营指标的中文名称 |
| `dataPoints` | 该指标可用的历史数据点数量 |
| `latestDate` | 最新数据点的日期（格式：`YYYYMMDD`） |
| `latestValue` | 最新数据点的数值 |

**支持行业**（共29个）：
传媒、电力设备、电子、房地产、纺织服饰、非银金融、钢铁、公用事业、国防军工、环保、机械设备、基础化工、计算机、家用电器、建筑材料、建筑装饰、交通运输、煤炭、美容护理、农林牧渔、汽车、商贸零售、社会服务、石油石化、食品饮料、通信、医药生物、银行、有色金属

**参数说明**：
- `<行业>`：支持中文名称（如"煤炭"）或标识（如 `coal`），**不要**传板块代码（如 `pt02021291`）
- `--list`：列出所有支持经营数据的行业
- `--date`：查询日期 YYYY-MM-DD（默认今天）

---

### 板块估值（`westock sector valuation`）

查询单个或多个板块的 PE/PB/PS/PCF/DIV 及**历史百分位**（相对自身历史区间）。**与 `westock sector ranking` 等板块估值数据不同**；与 `westock sector forecast`（未来一致预期估值）互补。

**输出格式**：
- 截面：Markdown 表，每行一个板块；支持多板块逗号批量对比
- 历史（`--start` + `--end`）：按 `EndDate` 升序的时间序列；**每次仅支持单板块**

**截面字段**：

| 字段 | 说明 |
|------|------|
| `date` | 数据截止日（`YYYYMMDD`） |
| `code` / `name` | 板块代码 / 名称（另含 `IndustryCode` / `IndustryName`） |
| `peTtm` / `pePercentile5y` | 市盈率 TTM / 近 5 年历史百分位（**%**，越高表示相对历史越贵） |
| `peLyr` | 市盈率 LYR |
| `pb` / `pbPercentile5y` | 市净率 / 近 5 年历史百分位 |
| `psTtm` / `pcfTtm` | 市销率 TTM / 市现率 TTM |
| `dividendYieldTtm` | 股息率 TTM（%） |
| `floatMarketCap` / `totalMarketCap` | 流通市值 / 总市值（**元**，÷1e8=亿元） |
| `valuationZonePe1`~`valuationZonePe4` / `valuationZonePb1`~`valuationZonePb4` | PE / PB 估值分区边界（四列分列输出） |

**历史区间字段**（`--start` + `--end`，原始字段名）：`code`/`name`/`EndDate`、`PeTTM`/`PbLF`/`PsTTM`/`PcfTTM`/`DivTTM`（不返回历史百分位、市值、估值区间等）。

> **参数**：传**板块代码**（`pt*`）。支持申万行业及聚源概念/地域/产业。先用 `westock search --type sector` 获取代码。
>
> **日期口径**：不传 `--date` 或传当天返回截面字段（上述字段）；指定历史 `--date` 返回历史清单字段（`PeTTM`/`PbLF` 等，不含历史百分位、市值、估值区间）；历史序列用 `--start` + `--end`。

**分析要点**：
- `pePercentile5y` / `pbPercentile5y`（历史区间用 `PeTTM`/`PbLF` 绝对值）：判断行业相对自身历史估值高低
- 与 `westock sector forecast` 的 `pe`/`peg` 对照：当前估值 vs 预期盈利增速是否匹配
- 与 `westock sector finance` 的 `roeTTM` 对照：盈利质量能否支撑估值

---

### 行业未来盈利预测（`westock sector forecast`）

查询申万一级/二级行业的机构一致预期盈利路径（未来 3 年）。**与 `westock consensus`（个股一致预期）不同**：无目标价/EPS，数值为**行业聚合**口径。

**输出格式**：
- 按行业分组输出，每组标题含行业名、`swLevel`、代码与预测日，行=预测年度（按 `year` 升序）

**预测数据字段**（列顺序：营收/利润 → 增速 → 估值）：

| 字段 | 说明 |
|------|------|
| `year` | 一致预期年度 |
| `revenue` | 一致预期营业收入（**万元**，行业加总） |
| `netProfit` | 一致预期归母净利润（**万元**，行业加总） |
| `netAssets` | 固定为 0（无对应数据） |
| `revenueYoy` | 营业收入同比增速（**%**） |
| `netProfitYoy` | 归母净利润同比增速（**%**） |
| `netProfitCagr2Y` | 归母净利润两年复合增长率（**%**）；首年固定为 0 |
| `pe` | 一致预期市盈率（倍） |
| `pb` | 一致预期市净率（倍） |
| `ps` | 固定为 0（无对应数据） |
| `roe` | 一致预期 ROE（**%**） |
| `peg` | 一致预期 PEG（**%**，清单口径，非常见 PEG 倍数） |

> **参数**：仅支持申万一级/二级板块代码（`pt*`）。**不支持**申万三级、聚源地域/产业/风格概念（如 `pt03001176` 海南地域概念会明确报错）。先用 `westock search --type sector` 获取申万行业代码。
>
> **日期与缺失字段**：固定返回最新一致预期，`--date` 不生效（预测日以返回 `forecastDate` 为准）；`netAssets`/`ps` 无对应固定为 0，`netProfitCagr2Y` 首年固定为 0。

**分析要点**：
- `netProfitYoy` / `netProfitCagr2Y`：盈利增速路径与确定性
- `pe` + `peg`：估值水平与成长性匹配（注意 `peg` 为 % 口径）
- `roe`：行业整体盈利能力
- 与 `westock sector valuation`（当前估值百分位）对照：预期利润增速能否消化估值

---

### 申万行业财务指标（`westock sector finance`）

查询申万行业成份股聚合的财报 TTM 指标。**与个股 `westock finance`（三大表）不同**；与 `westock sector forecast`（未来一致预期）互补。

**输出格式**：
- 默认：多行业合并为一张截面表（含 `name | code | swLevel`）
- `--start` + `--end`：按 `endDate` 升序的历史序列（同期业内变动）

**返回字段**：

| 字段 | 说明 |
|------|------|
| `code` / `name` / `swLevel` | 板块代码 / 名称 / 申万级别 |
| `endDate` | 财报期（`YYYYMMDD`） |
| `revenueTTM` | 营业收入 TTM（**万元**，行业加总） |
| `netProfitTTM` | 归母净利润 TTM（**万元**） |
| `opProfitTTM` | 营业利润 TTM（**万元**） |
| `netProfitYoY` / `grossProfitYoY` | 归母净利润 / 毛利同比增速（**%**） |
| `roeTTM` / `roaTTM` | ROE / ROA TTM（**%**） |
| `grossProfitRatioTTM` / `netProfitRatioTTM` | 毛利率 / 净利率 TTM（**%**） |
| `debtRatio` / `currentRatio` / `quickRatio` | 资产负债率 / 流动比率 / 速动比率（**%**） |
| `netAsset` / `totalAsset` | 归母净资产 / 总资产（**万元**） |
| `stockCnt` | 纳入统计的成份股数量 |
| `cfoToRev` / `cfoInterestCover` / `interestCover` | 经营现金流/营收、经营现金流/利息保障、利息保障倍数 |
| `assetTurnoverRate` / `inventoryTurnoverRate` / `receivableTurnoverRateNarrow` / `receivableTurnoverRateWide` | 总资产 / 存货 / 应收周转率 |
| `accountToRevenueTTM` / `advanceToRevenueTTM` / `finExpToRevenueTTM` / `saleExpToRevenueTTM` / `netTangibleAssetRatio` | 应收、预收、财务费用、销售费用占营收及有形资产占比（**%**） |

> **参数**：支持 sw1/sw2/sw3；聚源概念/地域会明确报错。截面固定最新财报期，`--date` 不生效；历史查询需同时指定 `--start` 与 `--end`（与 `westock sector valuation` 一致）。

**分析要点**：`netProfitYoY`+`roeTTM` 看盈利质量；`debtRatio` 看杠杆；配合 `westock sector valuation` / `westock sector forecast` 构成基本面→估值→预期链。

---

### 市场宽度总览（`westock market-overview`，A 股）

`westock market-overview` 返回 A 股沪深两市当日市场宽度快照：

- 成交概览：两市合计 / 沪市 / 深市 的成交量、成交额、较昨日成交额
- 市场广度：上涨/下跌/平盘/涨停/跌停/停牌家数、上涨家数占比及情绪总结
- 涨跌幅区间分布：11 档（涨停→>7%→…→平→…→跌停）家数
- 昨日复盘：昨日涨停总结、昨日融资融券总结

**用法**：`westock market-overview`（返回当日市场宽度快照）；原 `--type`/`--date`/`list` 已下线

### 排行数据

> 本 Skill 不提供排行命令；全市场排行/榜单请使用 `westock-screener` 的 `westock screen ranking`。`westock-data` 内可查板块行情榜用 `westock sector ranking`。

### 市场/大盘资讯（`westock news list` + 指数代码）

传**指数代码**查询，多指数逗号批量；常用代码见 [commands.md](./commands.md)。全市场热文榜用 `westock hot news`。

### 分红数据（`westock dividend` / `calendar --event dividend`）

分红历史输出顶层为 `{code, name, plans, splitInfo}`（多股查询为 `sections` 数组）；`plans` 行字段因市场不同：

- **A股**：`reportEndDate | rightRegDate | exDiviDate | cashPayDate | bonusShareRatio | tranAddShareRatio | cashDiviRMB | cashDivPerShare | specialDivPerShare | dividendPlan`（日期多为 `YYYY-MM-DD`）
- **港股**：`reportEndDate | rightRegDate | exDiviDate | cashPayDate | cashDivPerShare | specialDivPerShare | totalCashDivi | dividendPlan`（日期为 `YYYYMMDD`）
- **美股**：`exDivDate | regDate | payDate | dividendCurrency | dividend | dividendPlan`（日期为 `YYYYMMDD`）

> **单位口径**：A股 `cashDiviRMB` = **每 10 股派息（元）**（不是每股、也不是每手）；港股 `cashDivPerShare` = 每股派息（港元）、`totalCashDivi` = 现金分红总额（港元）；美股 `dividend` = 每股分红（美元，币种看 `dividendCurrency`）。
>
> 顶层 `splitInfo` 为拆合股信息数组（无拆合股记录时为空数组）。参数：`--years N` 查近 N 年分红历史；`--all` 返回所有记录（含未实施方案，默认只返回已实施）；返回按报告期/除权日降序。

### 财报披露日历（`westock disclosure`）

输出表格列（三市场统一）：`code | name | reportEndDate | disclosureEndDate | disclosureDate | disclosureDesc`

- `reportEndDate`：报告期（A股为 `YYYY-MM-DD`；港股/美股为文本，如 `2026年第三季度业绩` / `FY2026Q4`）
- `disclosureEndDate`：预约披露截止日（无数据时返回空字符串）
- `disclosureDate`：预约披露日（A股 `YYYY-MM-DD`；美股为 `YYYYMMDD`；港股该字段为空字符串，日期见 `disclosureDesc`，如「将于2026-11-18发布财报」）
- `disclosureDesc`：披露说明

## 三、货币单位处理

> ⚠️ **重要**：财报币种不能按上市地默认——港股财报以返回 `CurrencyType` 为准（如「人民币元」「港元」「美元」），美股财报以 `DisclosureCurrency` 为准（通常美元）；展示时**必须**按实际币种标注

**港股**：检查 `CurrencyType` 字段（如「人民币元」「港元」「美元」）并据此标注币种（腾讯控股返回「人民币元」，不能按报价币种写成港元）
- ✅ 正确：按 `CurrencyType` 标注，如返回「人民币元」时写 `营业收入：6085.79亿元人民币`
- ❌ 错误：不核对 `CurrencyType`，直接写 `¥` 或按上市地默认写港元

**跨期对比注意**：同比/环比增长率可能受汇率换算影响，展示时建议添加说明：`"注：同比数据可能受汇率波动影响"`

---

## 四、单位换算

### 4.1 各市场成交量单位（⚠️ 换算前必须先确认市场）

> **`quote`/`kline` 的 `volume` 字段单位按市场不同**：**A 股 = 手（lots）**、**港股/美股 = 股（shares）**。将成交量换算为股数/手数时，必须按市场区分，**禁止统一按 A 股 100 股/手计算**。

| 市场 | volume 单位 | 换算 | 来源 |
|------|-----------|------|------|
| **A 股** | 手 | 股数 = `volume × 100` | 固定 100 股/手 |
| **港股** | 股 | 不换算手数 | 接口不返回 `lot`（每手股数），勿自行换算 |
| **美股** | 股 | 不换算 | 1 股即最小交易单位 |

**换算公式**：
- A 股：`股数 = volume × 100`（volume 是手）
- 港股：`volume` 单位即为股；当前接口不返回 `lot`，勿自行换算手数
- 美股：volume 即股数，无需换算

### 4.2 常用换算

| 数据类型 | 原始单位 | 转换 |
|---------|---------|------|
| 成交量（A 股，`quote`/`kline` 的 `volume`） | 手 | 股数 = `volume × 100`；`÷10000`=万手 |
| 成交量（港股/美股） | 股 | `÷10000`=万股 |
| 成交额/主力资金 | 元/港元/美元 | `÷100000000`=亿元/亿港元/亿美元 |
| 市值（`quote` 的 `total_market_cap`/`circulating_market_cap`） | 亿元 | 已是亿值，勿再 `÷1e8`（A 股返回总/流通市值，港股仅返回总市值） |
| 市值（`sector valuation` 的 `floatMarketCap`/`totalMarketCap`） | 元 | `÷100000000`=亿元 |
| 市值/日均成交额（`sector info` 的 `TotalCap`/`TotalFlowCap`/`TradeMoneyAvgW/M/Q/Y`） | 亿元 | 已是亿值，勿再 `÷1e8` |
| 卖空数量 | 股 | `÷1000000`=百万股 |

---

## 四点五、ETF 数据字段

> **子命令**（必填）：`profile` 档案 | `overview` 运作概览 | `holdings` 季报重仓+重仓涨跌 | `nav` 净值时序。

### ETF 档案（`westock etf profile`）

| 字段 | 说明 |
|------|------|
| `date` / `code` / `name` | 数据日期 / 代码 / 名称 |
| `advisorCompany` | 基金管理人 |
| `totalAsset` | 总资产（元） |
| `trackIndexName` | 跟踪指数名称 |
| `subscriptionFee` / `managementFee` / `custodyFee` / `serviceFee` | 认购/管理/托管/销售服务费率；无数据时返回 `-` |

> 不返回 `trackIndexCode`/`advisorAbbr`。
>
> 附加区块（human 模式单独输出，`--raw` JSON 的 `sections` 仅含上面的主档案行）：`classification` → 「详细分类」表，仅 `assetClass`（基金投资方向）/`investmentStyle`（基金类型）有值，`subField`/`specificDirection` 为空；`managers` → 「基金经理履历」表，仅 `name`（现任基金经理姓名）有值，`experienceYears`/`intro`/`returnDuringTenure` 为空/0；不返回 `allocation`（资产配置）与 `managerHistory`（历任经理）。
>
> 日期口径：档案固定取最新快照，`--date` 仅回填展示日期，不按历史日期回溯。

### ETF 运作概览（`westock etf overview`）

> 金额字段（`totalAsset`/`etfSize`）单位均为**元**，涨跌幅为 **%**。

| 字段 | 说明 |
|------|------|
| `code` / `name` / `date` | 代码 / 名称 / 数据日期 |
| `totalAsset` / `etfSize` | 总资产 / 规模（元） |
| `netValue` | 单位净值 |
| `chgPct` / `chgPct5D` / `chgPct20D` / `chgPct60D` / `chgPct52W` | 当日及多周期涨跌幅（%） |

> `etf overview` 不返回溢折率、成交额/换手率、最大回撤、资金流、估值百分位等字段；勿从本命令取这些字段。
>
> 日期口径：概览固定取最新快照，`--date` 仅回填展示日期；多周期涨跌幅为近似映射（5D←1周、20D←1月、60D←3月、52W←1年）。

### ETF 持仓（`westock etf holdings`）

| 字段 | 说明 |
|------|------|
| `sections` | 数组，包含「重仓股涨跌」（`key=topStockChanges`）与「持仓」（`key=holdings`，展示名仍为「申赎清单成分股」） |
| 重仓股涨跌（`topStockChanges`） | `code`/`name`/`ratio`/`rate`/`change` |
| 持仓（`holdings`） | `code`/`name`/`ratio`；实际为季报重仓（通常最新报告期前 10 大重仓），不是每日全量申赎清单 |

> 日期口径：`etf holdings` 固定取最新季报重仓，`--date` 不生效。

### ETF 净值时序（`westock etf nav`）

| 字段 | 说明 |
|------|------|
| `date` | 交易日 |
| `nav` | 单位净值 |
| `navChange` | 净值涨跌额（相邻两日 `nav` 差分；区间内首日不返回） |
| `navChangePct` | 净值涨跌幅(%)（同上） |

> ⚠️ `navChange`/`navChangePct` 按相邻两日 `nav` 差分计算（区间内首日无前值不返回）。查场内 OHLC 用 `westock kline`，不是 `westock etf nav`。

---

## 四点六、公司回购字段

### 回购数据（`westock buyback`）

| 字段 | 说明 |
|------|------|
| `date` | 回购日期（YYYYMMDD） |
| `buyback_shares` / `buyback_amount` | 本次回购股份（股）/ 回购金额（元或港元，按 `currency`） |
| `avg_price` | 本次回购均价（元/股或港元/股，按 `currency`） |
| `cumulative_buyback_shares` / `cumulative_buyback_amount` | 累计回购股数（股）/ 金额（元或港元，按 `currency`） |
| `buyback_to_total_shares_ratio` / `cumulative_to_total_shares_ratio` | 本次 / 累计占总股本比例(%) |
| `buyback_price_ceiling` / `buyback_value_ceiling` | 回购价格上限（元/股）/ 金额上限（元）（仅 A 股返回） |
| `buyback_progress` / `buyback_mode` | 回购进度 / 方式（仅 A 股返回） |
| `plan_start_date` / `plan_end_date` / `plan_first_publ_date` / `plan_code` | 回购计划起止日 / 首次公告日 / 计划编号 |
| `currency` / `market` / `closePrice` | 币种 / 市场；当日收盘价 `closePrice` 返回 `null` |

> 回购数据按日期降序排列，仅返回有回购记录的交易日。

---

### 风险事件（`westock risk`）

> 仅支持 A 股个股（`sh`/`sz`/`bj`）；输出风险事件提醒列表，表格列 `eventType | eventDate | title | desc`，原始字段 `{eventType, category, eventDate, title, desc, code, name}`。

**支持类型**（`--types`，逗号分隔多个）：`specialtrade`（风险警示/ST）、`pledge`（股权冻结质押）、`unlock`（限售解禁）、`lawsuit`（诉讼仲裁）、`seasonedissue`（增发新股）、`leaderchange`（高管上任/离任/实控人变更）、`executivetransfer`（高管增减持）、`bondrating`（可转债风险提醒/到期提醒）。

**别名**：`st`/`special`→`specialtrade`、`addition`→`seasonedissue`、`leader`→`leaderchange`、`executive`→`executivetransfer`、`westock rating`→`bondrating`。

典型用法：
```bash
westock risk sh600000                            # 全部风险事件
westock risk sz000001 --types pledge,unlock      # 仅指定类型
westock risk sh600000,sz000001 --types pledge    # 批量
```

> 具体明细（质押比例、解禁规模、高管姓名等）不返回结构化字段，需从每条 `desc` 文本提取；无效代码或无风险事件的股票会输出"暂无风险事件"，AI 应如实反馈不要编造风险信息。

### 公司事件（`westock event`，统一入口）

> 按 `--type` 查公司事件：返回事件提醒列表 `{code,name,market,type,events:[eventType,category,eventDate,title,desc]}`（默认全部事件近 2 年最多 100 条）。`--list` 查看各市场支持的类型。`westock risk` 是风险事件提醒（`risk <代码>`）。

**典型用法**：

```bash
westock event sh600519 --type shares          # A股 股本结构
westock event sh600519 --type institution     # A股 机构持股
westock event hk00700 --type dividend         # 港股 分红
westock event hk00700 --type buyback          # 港股 回购
westock event usT --type dividend             # 美股 分红派息（每股分红完整精度）
westock event usAAPL --type financial_report  # 美股 业绩披露
westock event --list                          # 查看各市场支持的事件类型

```

> 个别事件类型暂无数据时（如 A股更名/上市状态、港股/美股个别清单）返回「暂无XX数据」，勿误判为错误。

---

## 五、分析模板

### 成交量分析

1. `westock kline <CODE> --period day --limit 20` → 从表格中提取 `volume` 列
2. 计算：平均值、最大/最小值、前10日均值 vs 后10日均值
3. 识别：放量日（>均值×1.5）、缩量日（<均值×0.5）

### 资金流向分析

**A股**：`westock capital flow <CODE>` → 提取 `MainNetFlow`/`JumboNetFlow`/`BlockNetFlow` → 转换单位（元→亿元）→ 统计净流入/流出天数

**港股资金**：`westock capital flow <CODE>` → 提取 `TotalNetFlow`/`MainNetFlow` → 分析主力趋势

**港股卖空**：`westock capital short <CODE>` → 提取 `ShortShares`/`ShortRatio` → 卖空比率>15%需关注

**美股卖空**：`westock capital short <CODE>` → 提取 `ShortRatio`/`ShortShares`/`ShortRecoverDays` → `ShortRatio`>10%或`ShortRecoverDays`>5天需关注

**板块资金**：`westock capital flow <pt板块代码>` → 提取 `MainNetFlow`/`JumboNetFlow`/`BlockNetFlow` → 转换单位 → 判断主力方向

### 技术指标分析

**MACD**：DIF与DEA交叉（金叉=买信号/死叉=卖信号）、MACD柱正负变化、DIF/DEA相对0轴位置

**KDJ**：K与D交叉、J值>80超买/<20超卖

**RSI**：RSI_6>70超买/<30超卖，RSI_6与RSI_12背离

**均线**：多头排列（MA5>MA10>MA20>MA60）、MA60/120/250作为支撑/压力位

### 筹码趋势分析（历史区间）

- 盈利率上升 = 获利盘增加（股价上涨）
- 平均成本抬升 = 筹码成本中枢上移（主力可能建仓）
- 集中度下降 = 筹码趋于集中（主力吸筹控盘）
- 集中度上升 = 筹码趋于分散（可能派发）

### 机构评级分析

1. 评级共识度：`ratingBuyCnt / ratingCnt`（买入占比）
2. 目标均价 `targetPriceAvg` vs 当前价 → 上涨/下跌空间
3. `monthlyRatings` 的 `buyIncRatio` / `decSellRatio` 变化 → 评级动量

### A股一致预期分析

1. 目标价 vs 当前价 → 上涨空间
2. 多年度EPS增速 → 盈利增长确定性
3. PE走势 → 估值是否逐年降低（估值消化）
4. `institutionCnt` → 共识覆盖度

### 宏观经济数据分析

> 宏观输出字段：标准统计/利率类指标为 `date` / `unit` / `value` / `清单`（利率行另含 `name`）；日历/海外预期类为 `IndicatorName` / `OccurDate` / `OccurTime` / `ActualValue` / `ForecastValue` / `FormerValue` / `Importance` / `清单`；`--region` 一键拉取会同时包含两类字段，按每行字段读取。

**可用指标**（短名带 region 前缀，详见 [macro-fields.md](./macro-fields.md)）：

**PMI 分析**：PMI>50 扩张/<50 收缩；新订单-产成品库存差值=领先指标；连续 3 个月趋势 > 单月

**GDP 价格指标分析**：CPI 同比>3% 通胀/<0 通缩；PPI-CPI 剪刀差=上下游传导；核心 CPI=真实通胀

**货币指标分析**：M2>名义GDP=流动性宽裕；M1-M2 剪刀差收窄=经营活跃；社融同比=融资需求；LPR/MLF=政策信号

**国债收益率曲线分析**（`yield_curve`）：10Y-1Y 利差扩大=预期改善、倒挂=衰退；长端下行=避险/宽松；短端跟随政策利率

**MLF 公开市场操作分析**（`cn_mlf`）：净投放持续为正=主动宽松；操作利率下调→LPR 跟随（宽松信号）；月末余额=总量基调

**溢价率分析**（`cn_premium_value` / `cn_premium_curve`）：
1. **股债溢价率（EquityPremium）= E/P - 10Y国债收益率**：数值越高股票越便宜；`EprPct10Y`≥80% 历史高位（偏便宜）、<20% 历史低位（偏贵）
2. **红利溢价率（DividendPremium）= 股息率 - 10Y国债收益率**：高位 → 高股息策略胜率提升
3. `cn_premium_curve`（约 2400 条日频）看长期分位上下轨；`cn_premium_value`（1 条最新值+10 年分位）看当前快速判断

**期限利差分析**（`cn_term_spread`）：
1. **`TermSpread` = Yield10Y - Yield2Y（bps）**：利差扩大（变陡）→ 经济预期改善；倒挂 → 衰退预期
2. **`CurveForm*`**（牛陡/牛平/熊陡/熊平）：牛陡=短端下行更快（宽松/避险买短）、牛平=长端下行更快（衰退/避险买长）、熊陡=长端上行更快（通胀过热）、熊平=短端上行更快（央行紧缩）
3. **`LongDif*` vs `ShortDif*`** → 判断曲线驱动来自哪一端

### 板块成份股分析

> ⚠️ **概念股查询重点**：当用户问"XX概念有哪些股票"（如"华为概念股"、"AI概念股"、"新能源汽车概念"），必须使用统一 `westock search` 入口两步查询：
> 1. `westock search 华为 --type sector` — 搜索板块代码
> 2. `westock sector constituent <搜索到的代码>` — 查询成份股
>
> **不要用外部搜索工具**。

**板块代码格式**：

| 前缀 | 类型 | 示例 |
|------|------|------|
| `sw1_` | 申万一级行业 | `sw1_pt01801080`(电子) |
| `sw2_` | 申万二级行业 | `sw2_pt01801081`(半导体) |
| `sw3_` | 申万三级行业 | `sw3_pt01801081` |
| `area_` | 聚源地域概念 | `area_pt0001`(北京) |
| `style_` | 聚源产业概念 | `style_pt0001` |
| `indus_` | 聚源风格概念 | `indus_pt0001` |

> 指数成份股请使用 `westock index` 命令：`westock index constituent sh000300`（A 股）/ `westock index constituent hkHSI`（港股）/ `westock index constituent us.DJI`（美股）

**返回字段（指数成份股，A股/港股/美股统一）**：

| 字段 | 说明 |
|------|------|
| `code` | 成份股代码（如 hk00700 / usCAT） |
| `name` | 成份股名称（如 腾讯控股） |
| `Weight` | 成份股权重（%） |
| `WeightRank` | 权重排名 |


---

## 六、格式化输出规范

- 金额超过亿元：使用"亿元"/"亿港元"/"亿美元"
- 成交量：A 股用"万手"（`÷10000`），港股/美股用"万股"（`÷10000`）
- 涨跌幅：保留2位小数，带 +/- 号
- 日期：YYYY-MM-DD 格式
- 数据为空时说明"暂无数据"，**不可伪造数据**
- 港股/美股财务数据必须标注货币单位
