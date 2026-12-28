# WeStock Data - 详细命令用法

> 本文档包含所有命令的完整语法、参数说明、使用示例。
> 按功能分组组织，便于快速查找。

> ⚙️ **示例约定**：统一 CLI，格式为 `westock <子命令> [参数]`。

> ⚠️ **参数不通用，勿凭习惯假设**：`--limit` / `--offset` / `--date` / `--start` / `--end` / `--period`
> 并非所有命令都支持，且 `--limit` 语义随命令而异（`kline`=条数、`finance`=期数）。
> 传错会报 `unknown flag` 并列出该命令真实支持的参数——**按报错修正即可，不要反复试**。
> 不确定某命令支持什么时执行 `westock <命令> --help`。

> 📌 **配套文档**：
> - 路由规则、高频意图对照、能力差异速查 → [routing-guide.md](./routing-guide.md)
> - 完整分析场景模板 → [scenarios-guide.md](./scenarios-guide.md)
> - 返回字段说明 → [ai_usage_guide.md](./ai_usage_guide.md)
>
---

## 〇、批量与代码上限

> ⚠️ **硬性上限，必须按下列值分批**：每条命令一次最多查询的代码数有上限，超限直接报参数错误（`PARAM_INVALID`），不会自动截断。**传代码前先数一下数量，超出上限就拆成多条命令**，别一次性塞超。

多标的一律用逗号写在**同一条命令**里。各命令**单次代码上限不同**：

| 单次上限 | 命令 | 批量开销 |
|---|---|---|
| 不限（建议 ≤100/批） | `quote` | 整批一次取回 |
| 50 | `profile`、`capital flow`（不带 `--start/--end`）、`disclosure`、`bond`、`etf profile` / `etf overview`、`capital south-holding`、`sector` 子命令（`oper` 与港美股 `constituent` 除外） | 整批一次取回 |
| 20 | `technical` / `chip` 截面、`kline` | 截面整批一次；`kline` 每 10 只一次 |
| 10 | `notice list`、`news list`、`report list`、`finance`、`earnings`、`shareholder`、`dividend`、`buyback`、`event`、`risk`、`etf holdings` / `nav`、`index constituent`、`rating`、`consensus`、`score`、`esg`、`technical` / `chip` 历史、`capital flow --start/--end`、`capital short` / `margin` / `block` / `lhb` / `north-holding` | 逐只取回 |

- **「整批一次」的命令**：耗时与代码数无关，按上限发满即可。
- **「逐只取回」的命令**：耗时随只数线性增长，连续大批量容易触发服务端限频（配额按取回次数计、**所有命令共用**）。所以要先确定真正需要的标的再查，不要先全量拉再筛。
- **`risk` 最贵**：每只要查 8 类风险（相当于 8 次取回），10 只就抵得上 80 只普通逐只查询，建议每批 ≤4 只。
- **一条命令内两种路径并存**：`shareholder`（港股整批 / A 股逐只 / 美股不支持）、`event`（港股与美股整批 / A 股逐只），上限按最严的取 10。照样一次传多只，CLI 内部已按市场分流，不要自己拆成多条命令。
- **不支持代码批量**：`search`、`minute`（仅单代码）；`kline` 查期货 `fu*` / 外汇 `fx*` 时仅单代码。

---

## 一、行情

> 价格序列（实时行情、分时、K 线）。含单标的时序数据（`westock quote`/`westock kline`/`westock minute`）。

### 实时行情与 K 线

```bash
westock search 腾讯控股                    # 默认仅搜股票（A股/港股/美股，排除 ETF/可转债/板块/指数等）
westock search 沪深300 --type etf          # 搜索 ETF
westock search 银行 --type sector          # 搜索板块
westock search 黄金 --type futures         # 搜索期货
westock search 离岸 --type forex           # 搜索外汇
westock search 三星电子 --market kr        # 日韩股专用入口（独立于 --type）
westock quote sh600000                    # 实时行情（个股/指数/板块/ETF）
westock quote sh600000 --date 2026-03-20  # 指定历史日行情（涨跌幅/量比/收盘价等，见 ai_usage_guide.md）
westock quote ks005930,t7203              # 日韩股票实时行情（韩股 ks/kq、日股 t，支持批量）
westock kline sh600000 --period day --limit 20    # K线（m1/m5/m15/m30/m60/m120/day/week/month/season/year）
westock kline sz000001 --period day --limit 60 --fq qfq    # 复权（qfq/hfq/bfq/nofq，默认不复权；指数/板块/港股/美股/可转债强制不复权）
westock kline sh600000 --start 2025-01-01 --end 2025-12-31    # 按日期范围查K（优先级高于 --limit）
westock kline sh600000 --start 2025-06-01                     # 仅指定起始日（end=今天）
westock minute sh600000 --days 5          # 分时（1~5日）

```

> 实时行情返回基础行情、成交/换手/量比、市值与区间涨跌幅（A股另含 `chg_5min`/`chg_52w`/`chg_180d`/连板天数）；估值、股本、涨跌停价、盘前竞价/盘前盘后、内外盘、每手/ADR 等字段不返回。`westock search`/`westock minute` 不支持多代码批量；`westock capital flow` 截面可跨市场混批（美股无资金流会逐只报错），带 `--start/--end` 走历史则单次上限 10。代码上限见 [§〇](#〇批量与代码上限)，完整能力差异见 [routing-guide.md §六/§九](./routing-guide.md)。
> **K线日期范围**：`westock kline` 支持 `--start` / `--end`（YYYY-MM-DD），优先级高于 `--limit`；范围模式下 `--limit` 仅作为返回条数上限保护，默认放宽到 2000。仅指定 `--start` 时 `end` 默认今天；仅指定 `--end` 时自动按周期回溯一段窗口。**期货/外汇 K 线暂不支持日期范围**，传入会自动降级到 `--limit` 模式并提示。
> **单次查询窗口上限**：单次请求返回的 K 线条数有上限，超过上限时仅返回固定数量的数据。
> ⚠️ **分钟K标的范围**：分钟K（`m1/m5/m15/m30/m60/m120`）支持除**美股指数**外的所有标的；美股指数仅支持日K，带分钟周期会返回 `KLINE_002`。分钟K强制不复权；不指定日期时返回最新数据。**分钟K的 `--start/--end` 跨度有上限**（`m1` 5 天、`m5` 10 天、`m15` 20 天、`m30` 30 天、`m60` 60 天、`m120` 90 天），超过会返回 `KLINE_003` 并提示缩小范围——分钟数据量大，请分段查询而非一次拉大区间。
> **涨跌幅与连涨连跌口径**：涨跌幅 = 最新收盘 / 基准价 − 1，基准价为统计区间起始日**前一交易日**收盘（算「近 N 日涨跌」须 `--limit N+1`，取最早一根收盘为基准）；连涨连跌、金叉/死叉均按**已收盘交易日**判定，不含当日盘中。
> **统一 `westock search`**：**默认仅搜股票**（A股/港股/美股个股）；用 `--type etf|bond|sector|index|futures|forex` 切换到其它类型，`--type` 支持**逗号分隔多个类型同时搜**（如 `--type etf,index,sector`，按类型分组输出）；日韩股用独立 `--market jp|kr` 入口。`--market` 支持 `hs|bj|hk|us|jp|kr`：`hs|bj|hk|us` 可与 `--type` 组合做市场过滤，`jp|kr` 为日韩股专用入口且与 `--type` 互斥。
> **日韩股票**：`westock quote` 支持韩股 `ks*`/`kq*`（如 `ks005930` 三星电子）、日股 `t*`（如 `t7203` 丰田），可批量；仅支持搜索与实时行情，**不支持** K线/分时/技术指标/筹码等；行情源不直接返回涨跌额/涨跌幅（由最新价与昨收自算），货币为韩元/日元，展示时禁用人民币符号；代码请先用 `westock search --market jp|kr` 获取（日韩股使用独立 `--market` 入口，不归在 `--type` 下）。

---

## 二、技术分析

> 衍生指标与筹码分布（`westock technical`/`westock chip`）。与原始行情数据不同，均为量价推算的分析结果。

### 技术指标与筹码

```bash
westock technical sh600000   # 技术指标（默认返回 MA/MACD/KDJ/RSI/BOLL：均线 MA_5/10/20/60/120/250、MACD(DIF/DEA)、RSI_6/12/24、KDJ_K/D/J、BOLL 上中下轨）
westock technical sh600000 --start 2026-02-01 --end 2026-03-01    # 历史区间
westock chip sh600519                         # 筹码成本（仅沪深京A股）

```

> 技术指标输出截面或历史区间数据；筹码成本仅支持沪深京A股，用于分析获利盘/套牢盘比例。
> **分钟周期跨度限制**：`westock technical` 与 `kline` 一样支持分钟周期（`--period m1/m5/...`），历史区间的 `--start/--end` 跨度上限相同（m1 5 天、m5 10 天、m15 20 天、m30 30 天、m60 60 天、m120 90 天），超限返回 `TECHNICAL_003`；分钟数据仅保留近 1 个月，更早的历史区间即使跨度合规也可能无数据。

---

## 三、市场

> 全市场截面/总览/互联互通。含龙虎榜、市场宽度总览（成交/涨跌家数/涨跌停/涨跌幅分布/昨日复盘）、涨跌分布、证券池清单（含沪深港通成份股）。

### 龙虎榜（仅A股）

```bash
westock lhb                          # 全市场龙虎榜事件提醒（近 10 天内最新交易日）
westock lhb --date 2026-12-14        # 指定日期

```

> 龙虎榜仅支持A股。输出为事件提醒列表（`date` + `items[rank, code, name, market, eventDate, title, desc]`），`desc` 含上榜说明/上榜原因/席位净买入等。

> ⚠️ **一级 `lhb` vs `capital lhb` 差异**：`westock lhb`（本段）＝ **全市场龙虎榜事件提醒**，不带个股代码；`westock capital lhb <代码>`（见 §九 资金）＝ **指定个股**龙虎榜明细（成交统计 + 营业部买卖明细）。二者不要混用。

### 市场宽度总览（A 股）

> `westock market-overview` 返回 A 股沪深两市当日市场宽度快照：
> 成交概览（两市/沪/深成交量、成交额、较昨日成交额）、市场广度（上涨/下跌/平盘/涨停/跌停/停牌家数、上涨占比及情绪总结）、
> 涨跌幅区间分布（11 档）、昨日复盘（昨日涨停总结 + 融资融券总结）。
> 原 8 类多维度总览及 `--type`/`--date`/`list` 已下线。

```bash
westock market-overview        # 市场宽度总览

```

### 证券池清单

```bash
westock universe --market hs --type sh_connected           # 沪股通标的（推荐）
westock universe --market hs --type sz_connected           # 深股通标的（推荐）
westock universe --market hs --type margin_buy              # A股融资买入标的
westock universe --market hk --type b_stock                 # 港股生物科技股(18A)
westock universe --market us --type china_stock             # 美股中概股
westock universe --market hk --list                         # 列出该市场可用证券类型
westock universe --market us --type etf --limit 50          # 分页

```

**类型**（用 `--list` 查看完整清单）：A股 `stock`(股票全清单)/`sh_connected`(沪股通)/`sz_connected`(深股通)/`margin_buy`(融资买入)/`short_sell`(融券卖出)；港股 `stock`/`h_stock`(H股)/`redchip`(红筹)/`b_stock`(生物科技18A)/`etf`/`lip`(杠杆反向)/`reits`/`w_stock`(同股不同权)/`r_stock`(人民币柜台)/`ss`(合订证券)；美股 `stock`/`sec`(全部证券)/`etf`/`china_stock`(中概股)/`dr`(ADR/GDR)。


> 查「某类证券有哪些」用 `universe`；查「某关键词对应的股票」用 `search`。

### 新股日历

```bash
westock ipo --market hs                    # 新股日历（--market hs/hk/us）

```

> A股返回近 7 天已上市提醒；港股返回近 7 天至未来 7 天预计上市提醒（字段 date/code/name/market/stage/price/listingDate/desc，无符合条件记录时返回空）；美股返回原新股日历字段（`code`/`name`/`industry`/`listingDate`/`offerPrice`/`priceRange`/`status`/`underwriter`）。

### 交易日历（A股/港股/美股）

```bash
westock trade-calendar                                    # 默认当月（A股）
westock trade-calendar --date 2026-06-09                  # 单日是否交易日
westock trade-calendar --start 2026-06-01 --end 2026-06-30  # 区间
westock trade-calendar --year 2026 --trading-only         # 全年仅交易日
westock trade-calendar --market us --year 2026            # 美股交易日历
westock trade-calendar --market hk --date 2026-08-26      # 港股交易日历

```

> 市场：`--market hs`（沪深京）/ `hk`（港股）/ `us`（美股），默认 `hs`。
> 美股 2026-12-06 起为 23×5：日历仍按日历日标记，美东周日 21:00 起即进入下一交易日，盘后与隔夜时段不改变日历口径。
> ⚠️ **`westock trade-calendar` vs `westock calendar`**：`westock trade-calendar` 查**交易所开市/休市**；`westock calendar` 查**个股投资事件**（分红/财报/新股等）。二者不可混用。

### 市场涨跌分布

```bash
westock changedist                         # 沪深A股涨跌分布（涨跌/涨跌停/停牌家数 + 上涨占比情绪 + 涨跌幅区间分布 + 两市成交额）

```

> 涨跌分布为沪深A股全市场截面（实时）：概览含上涨/下跌/平盘、涨停/跌停、停牌家数与上涨占比情绪文案；明细为 11 个涨跌幅区间（涨停→>7%→…→平→…→跌停）的家数分布，并附两市成交额及其较上日变动。涨跌分布按交易日更新、T+1 生效，回答须标注数据日期。
>
> 日期口径：涨跌分布固定返回最新截面，`--date` 不生效。

---

## 四、指数

> 指数清单、搜索、成份股与指数表现（A 股 + 港股 + 美股）。行情/K 线/分时复用 `westock quote` / `westock kline` / `westock minute`。

```bash
westock index constituent sh000300        # A股指数成份股
westock index constituent hkHSI           # 港股指数成份股（恒生指数）
westock index constituent hkHSCEI,hkHSTECH # 多个港股指数
westock index constituent us.DJI          # 美股指数成份股（规范代码 us.DJI/us.SPX/us.IXIC，兼容 usDJI 等写法）
westock index list                         # 指数清单（A股；支持 --limit/--offset 分页）
westock index list --market hk             # 港股指数清单
westock index list --market us             # 美股指数清单（道琼斯/标普500/纳斯达克等）
westock index performance hkHSTECH        # 港股指数表现（单个指数）
westock index performance hkHSTECH,hkHSI  # 多个指数（逗号分隔，大小写不敏感）
westock search 沪深300 --type index        # 搜索指数（统一 search 入口）

```

**常用指数**：`sh000001`(上证)、`sz399001`(深证成指)、`sz399006`(创业板)、`hkHSI`(恒生)、`us.IXIC`(纳斯达克)、`us.SPX`(标普500)、`us.DJI`(道琼斯)。美股成份股代码已统一去交易所后缀（如 `usGS`，可直接用于 quote/kline）。

**指数表现 `index performance`**：必填指数代码（逗号分隔多个，支持 A 股/港股指数），返回多周期收益率与年化收益率、波动率、最大回撤、区间高低点、夏普比率等字段（如 `return_rate_1d/1w/1m/3m/6m/1y/3y/5y/ytd`、`annl_return_rate_*`、`volatility_*`、`max_drawdown_*`、`highest_price_1y`/`lowest_price_1y`、`sharpe_ratio_1y`）。代码以 `index list` / `index constituent` 返回为准，大小写不敏感。

---

## 五、板块

> ⚠️ **板块代码不可臆造**：`pt` 前缀代码必须先用 `westock search <板块名> --type sector` 获取，
> **禁止凭行业名拼接**（臆造代码一律返回「未找到板块」）。所有板块类命令（估值/成份/财务/预期）同理。
> 板块/概念股查询（搜索/成份股/信息/行情榜/经营/估值）。

### 板块成份股（含概念股查询）

> ⚠️ **概念股查询**："华为概念股"、"AI 概念股"等问法 → 用 `westock search <关键词> --type sector` → `westock sector constituent <代码>` 两步查询。

```bash
westock search 华为 --type sector            # 搜索板块代码（华为/AI/新能源等概念）
westock sector constituent pt01801080        # 板块成份股（A股申万 pt01xxxx → 801xxx.SI（工具 .SI），概念 pt02xxxx → .PT；单板块上限 500 只，概念大类会截断。直接查 01801080.PT 无数据）
westock search 资讯 --type sector            # 搜索港股恒生行业
westock search 电子技术 --type sector        # 搜索美股RBICS行业

```

> **板块代码**：A股用 `westock search --type sector` 返回的 code（如 `pt01801080`、`pt02GN2328`）。

> **`westock sector constituent <代码>` vs `westock sector info <代码>`**：
> - `westock sector constituent <代码>`：返回板块成份股（单板块上限 500 只；概念大类如新能源车 1078 只会截断）
> - `westock sector info <代码>`：返回板块**信息与交易数据**，**不含成份股**，适合用户问"XX板块怎么样"等总览类问题。返回名称（`SectorName`）、成份股数量（`StockCnt`）、总市值/流通市值（`TotalCap`/`TotalFlowCap`，**亿元**）、周/月/季/年日均成交额（`TradeMoneyAvgW/M/Q/Y`，**亿元**）、`ProfitStockRatio`（**%**，由成份数/亏损数推导）。**财务字段仅申万行业（`.SI`）返回**（`GrossRatioTTM`/`NetRatioTTM`/`RevTTM`/`NetTTM`，无数据时不返回）；概念/地域板块（`.PT`）不调用财务接口、不返回财务字段，`BeginDate` 也仅申万行业返回；无来源字段不再以 0 填充。
>
> ⚠️ **查个股所属行业/板块**（如"茅台属于哪个板块"）→ 用 `westock profile <代码>`，**不要**用 `westock sector constituent`（方向相反，且不接受 sh/sz 个股代码）。
>
> 日期口径：`sector constituent` / `sector info` 固定返回最新数据，`--date` 不生效；板块成份股单次上限 500 只。

### 行业经营数据（价格/产量/销量等）

> 查询各行业经营指标序列：按行业名检索，返回可用前 20 个指标（indicatorCode 与 indicatorName 相同）。

```bash
westock sector oper 煤炭
westock sector oper 煤炭 --date 2026-06-15
westock sector oper --list               # 列出所有支持经营数据的行业

```

> **行业标识**（非板块代码 pt*）：`media`(传媒) / `elec`(电力设备) / `eltn`(电子) / `re`(房地产) / `text`(纺织服饰) / `nbfin`(非银金融) / `steel`(钢铁) / `utils`(公用事业) / `dfnse`(国防军工) / `env`(环保) / `mach`(机械设备) / `chem`(基础化工) / `comp`(计算机) / `happl`(家用电器) / `bmat`(建筑材料) / `bldg`(建筑装饰) / `trans`(交通运输) / `coal`(煤炭) / `cosm`(美容护理) / `agri`(农林牧渔) / `auto`(汽车) / `trade`(商贸零售) / `socsv`(社会服务) / `petro`(石油石化) / `food`(食品饮料) / `comm`(通信) / `pharm`(医药生物) / `bank`(银行) / `metal`(有色金属)

> **参数说明**：
> - `<行业>`：支持中文名称（如"煤炭"）或标识（如 `coal`），**不要**传板块代码（如 `pt02021291`）
> - `--list`/`-l`：列出所有支持经营数据的行业
> - `--date`：查询日期 YYYY-MM-DD（默认今天）

---

### 板块行情榜（涨幅 / 资金流向）

```bash
westock sector ranking                     # 行业涨幅榜（默认：industry + changePct + 降序）
westock sector ranking --kind concept      # 概念板块榜
westock sector ranking --type mainNetInflow        # 行业榜按主力净流入排序
westock sector ranking --kind concept --type mainNetInflow --order asc   # 概念榜按主力净流入升序（净流出最多在前）
westock sector ranking --order asc         # 涨幅升序（跌幅榜）
westock sector ranking --type chg20d --limit 10              # 行业近20日涨幅榜（区间榜，申万二级口径）
westock sector ranking --kind area --type chg60d --order asc   # 地域近60日涨幅榜（asc 为跌幅榜）
westock sector ranking --kind concept --type chg60d           # 概念近60日涨幅榜
westock sector ranking --kind concept --type chg5d             # 概念近5日涨幅榜

```

**参数**：
- `--kind`：`industry`（行业，默认，实时榜/区间默认申万二级口径）/ `concept`（概念）/ `area`（地域概念，仅区间榜）；区间榜另支持 `sw1`/`sw2`/`sw3`（申万一/二/三级）、`style`（风格）
- `--type` 排序字段：`changePct`（涨跌幅，默认）/ `turnover`（成交额）/ `mainInflow`（主力流入）/ `mainOutflow`（主力流出）/ `mainNetInflow`（主力净流入）/ `mainNetOutflow`（主力净流出）/ `mainNetInflow5d`（5日主力净流入）/ `mainNetInflow20d`（20日主力净流入）；**区间涨跌幅** `chg5d` / `chg20d` / `chg60d` / `chg120d` / `chg250d`（%，可配 `--date`；部分板块长周期无数据时为空/`-`）
- `--order`：`desc`（降序，默认）/ `asc`（升序）

> 金额字段（turnover/mainInflow/mainOutflow/mainNetInflow 等）为**原样数值**（万元），不做单位换算。

> **`westock sector ranking` vs `westock sector constituent/info` vs `westock hot sector` 区分**：
> - `westock sector ranking`：**全市场板块行情榜**（行业/概念，按涨跌幅/成交额/主力资金排序），用于"今天哪些板块在涨/资金在流向哪"类问题
> - `westock sector constituent/info`：**按代码精查**（成份股 / 画像 / 区间交易），用于"消费板块成份股有哪些 / 半导体板块怎么样"类问题
> - `westock hot sector`（hot 子命令）：板块**热度**排名（搜索/讨论度），用于"哪些板块最火"类问题
> - 决策入口：泛问"市场上哪些板块涨得多/资金流向" → `westock sector ranking`；指定"XX 板块的成份股/画像" → `westock sector constituent/info`；问"哪些板块最热" → `westock hot sector`

### 板块估值（PE/PB/PS/PCF/DIV + 历史百分位）

```bash
westock sector valuation pt01801080
westock sector valuation pt01801080,pt01801081
westock sector valuation pt01801080 --date 2026-06-25
westock sector valuation pt01801080 --start 2026-01-01 --end 2026-06-25

```

> **参数说明**：
> - 仅支持 **板块代码**（`pt*`）
> - `--date`：单日精查（不传或当天返回截面字段；历史日期返回历史清单字段 `PeTTM`/`PbLF` 等）；`--start` + `--end`：历史序列（每次单板块）

### 行业未来盈利预测

```bash
westock sector forecast pt01801780
westock sector forecast pt01801780,pt01801081
westock sector forecast pt01801780 --date 2026-06-25

```

> **参数说明**：
> - 仅支持 **申万一级/二级行业**板块代码（`pt01xxxx` → `801xxx.SI`），概念/地域/风格/申万三级板块查不了
> - 输出未来 3 年一致预期表，列含 `year | revenue | netProfit | netAssets | revenueYoy | netProfitYoy | netProfitCagr2Y | pe | pb | ps | roe | peg`（字段说明见 `ai_usage_guide.md` §sector forecast）
> - `--date` 不生效（固定最新预测）；`netAssets`/`ps` 无对应输出为 0，`netProfitCagr2Y` 首年输出为 0

### 行业财务指标

```bash
westock sector finance pt01801780
westock sector finance pt01801780,pt01801080
westock sector finance pt01801780 --date 2026-03-31
westock sector finance pt01801780 --start 2020-01-01 --end 2026-03-31

```

> **参数说明**：
> - 支持申万 **一级/二级/三级**行业（`pt*`）
> - 默认最新财务截面（`--date` 不生效）；`--start` + `--end` 查询同业内历史变动
> - 聚源概念/地域不支持；字段说明见 `ai_usage_guide.md` §sector finance

---

## 六、研究

> 评分/评级/一致预期/研报。覆盖个股的多维度评估视角。

### 评估与研究

```bash
westock score sh600519                        # 个股评分（综合/资金/基本面/风险/技术 + 周/月/季变动）
                                                   # ↑ 单股查询；评分排行选股请用 westock screen ranking --type CompScore 
westock esg sh600519                          # ESG 评级（默认中证+聚源双源）
westock esg sh600519 --source csi             # 仅中证 ESG
westock rating hk00700                       # 机构评级（A股/港股/美股，2段：目标价与当前评级 / 评级月度趋势）
westock consensus sh600519                    # 一致预期（A股/港股/美股，自动分发）
westock report list sh600000 --limit 20       # 个股研报列表（--limit 每页条数，默认 20）
westock report list sh600000 --limit 20 --offset 20   # 分页：跳过前 20 条，取下一页
westock report list pt01801080 --limit 20     # 行业/板块研报列表（支持个股代码与行业代码）
westock report detail <研报ID>                # 研报详情（ID 从研报列表获取）

```

> **`westock report` 命令使用流程**：
> ⚠️ `report` **仅支持 `list` / `detail` 两个子命令**。机构评级、一致预期是**独立顶层命令**，**不要**写成 `report rating` / `report consensus`：
> - 机构评级：`westock rating <代码>`（A股/港股/美股，如 `westock rating hk00700`）
> - 一致预期：`westock consensus <代码>`（A股/港股/美股，如 `westock consensus sh600519`）
> 1. 先通过 `westock report list sh600000`（个股）或 `westock report list pt01801080`（行业）获取研报列表
> 2. 从列表中复制研报 ID。ID 前缀随市场不同：A 股 `res`、港股 `rek`、美股 `reu`（如 `res832471322631` / `rek843836460184` / `reu842419320110`）
> 3. 使用 `westock report detail <研报ID>` 查看完整研报内容（直接使用 list 返回的原始 ID，不要改写前缀）
> 4. 分页：`--limit` 控制每页条数（默认 20），`--offset` 为跳过条数（默认 0），两者可组合翻页

---

## 七、事件

> 事件标签/风险事件/投资日历/停复牌。覆盖个股的事件监控、风险明细与交易状态。

### 公司事件（统一入口）

按 `--type` 查公司事件：返回事件提醒列表 `{code,name,market,type,events:[eventType,category,eventDate,title,desc]}`（默认全部事件近 2 年最多 100 条）。`--list` 查看各市场支持的类型。

```bash
westock event sh600519 --type shares          # A股 股本结构
westock event sh600519 --type institution     # A股 机构持股
westock event sh600519 --type fund            # A股 基金持仓
westock event hk00700 --type dividend           # 港股 分红
westock event hk00700 --type buyback            # 港股 回购
westock event hk00700 --type reorg              # 港股 重组
westock event hk00700 --type simutrade          # 港股 并行交易
westock event usT --type dividend             # 美股 分红派息（每股分红完整精度）
westock event usAAPL --type financial_report  # 美股 业绩披露
westock event --list                          # 查看各市场支持的事件类型

# 按日期区间查询（默认近 2 年且只取最新一期；指定 --start/--end 返回区间内全部报告期）
westock event sh600519 --start 2025-01-01 --end 2025-12-31
westock event sh600519 --type buyback --start 2025-01-01 --end 2025-12-31

```

**支持类型（按市场）**：
- A股 `hs`：`shares` 股本结构、`institution` 机构持股、`fund` 基金持仓、`holders` 股东户数、`buyback` 回购、`rename` 证券更名、`status` 上市状态、`suspension` 停复牌
- 港股 `hk`：`dividend` 分红、`buyback` 回购、`merge` 并购重组、`shareunlock` 解禁、`sharechg` 增减持、`meeting` 股东大会、`ipo` 首发、`seo` 增发、`manager` 董监高、`liststatus` 上市状态、`finance` 业绩、`reorg` 重组、`simutrade` 并行交易、`suspension` 停复牌
- 美股 `us`：`split` 拆并股（含拆股因子）、`dividend` 分红派息（每股分红完整精度）、`financial_report` 业绩披露、`meeting` 股东大会、`call` 业绩电话会

> **与 `risk` 的差别**：`westock event` 覆盖公司事件；`westock risk` 为风险事件提醒（`risk <代码>`）。
> **数据可用性**：个别事件类型暂无数据时（如 A股更名/上市状态、港股/美股个别清单）返回「暂无XX数据」，属正常，勿误判为错误。

### 投资日历

查询个股事件日历，按事件类型分组输出事件提醒（行字段 `eventDate | code | name | title | desc`；旧结构化字段 EPS/登记日/除权日/发行价等已下线）。宏观经济日历请使用 `westock macro indicator cn_calendar_future|cn_calendar_hist`。

```bash
westock calendar                                          # 今天所有类型事件
westock calendar --date 2026-06-04                      # 指定日期
westock calendar --event dividend                          # 只看分红派息
westock calendar --event financial_report --market hs     # 财报发布（沪深）
westock calendar --event ipo --market hk                # 新股发行（港股）
westock calendar --event suspension,meeting,share_unlock  # 多类型（逗号分隔）
westock calendar --event all --market us --limit 30     # 美股所有事件，限制30条

```

**参数说明**：

| 参数 | 说明 | 默认值 |
| --- | --- | --- |
| `--date` | 查询日期 YYYY-MM-DD | 今天 |
| `--event` | 事件类型过滤，可选值见下表 | `all` |
| `--market` | 市场：`hs`（沪深）/ `hk`（港股）/ `us`（美股） | `hs` |
| `--limit` | 返回条数 | 10 |
| `--offset` | 偏移量（分页） | 0 |

**`--event` 可选值**：

| 英文术语 | 中文标签 |
| --- | --- |
| `financial_report` | 财报发布 |
| `dividend` | 分红派息 |
| `ipo` | 新股发行 |
| `suspension` | 停复牌 |
| `meeting` | 会议 |
| `share_unlock` | 限售解禁 |
| `seo` | 增发 |
| `all` | 全部（不筛选） |

> 输出按中文标签分组（财报发布/分红派息/新股发行/停复牌/会议/限售解禁/增发），行字段为 `eventDate | code | name | title | desc`。
> **日期语义**：`--date` 精确过滤到指定当天（hs/hk/us 三市场一致，指定哪天就只返回哪天的事件）；hs/hk 可查过去日期，us 仅支持今天及未来（查过去返回空）。
> **美股日历**：`--market us` 支持 `--event financial_report`/`dividend`/`meeting`/`split`/`call`。各市场事件类型覆盖不同：hs 财报/分红/会议/解禁/停复牌/新股/增发，hk 财报/分红/会议/新股/停复牌，us 财报/分红/会议/拆并股/业绩电话会/停复牌（会议/拆并股/业绩电话会由美股清单补充）。

### 风险事件（A股个股 8 类）

```bash
westock risk sh600000                            # 全部风险事件
westock risk sz000001 --types pledge,unlock      # 仅指定类型
westock risk sh600000,sz000001 --types pledge    # 批量

```

**A股 8 种类型**（输出事件提醒列表，每条含 `eventType | category | eventDate | title | desc`）：`specialtrade`→风险警示、`pledge`→股权冻结质押、`unlock`→限售解禁、`lawsuit`→诉讼仲裁、`seasonedissue`→增发新股、`leaderchange`→高管上任/离任/实控人变更、`executivetransfer`→高管增减持、`bondrating`→可转债风险提醒/到期提醒。

**别名**：`st`/`special`→specialtrade、`addition`→seasonedissue`、`leader`→leaderchange、`executive`→executivetransfer、`westock rating`→bondrating。

> 无效代码或无风险事件的股票会输出"暂无风险事件"。

---

## 八、资讯

> 新闻、公告、原文。含个股新闻/公告和市场资讯。

### 新闻与公告

```bash
westock news list sh600000 --limit 20     # 个股新闻
westock news list sh000001 --limit 20     # 指数资讯（如上证指数）
westock news list sh000001,sz399001,sz399006 --limit 20   # 沪深市场资讯
westock news detail nesSN20260320...           # 新闻详情（id 来自 news 返回）
westock notice list sh600000 --type 1              # 公告列表（--type：0全部/1财务/2配股/3增发/4股权变动/5重大/6风险/7其他）
westock notice detail nos1224809143                # 公告全文（nos沪深→纯文本；nok港股/nou美股→PDF URL）

```

> `westock news list` 除个股外，还支持指数（`sh000001`）、ETF（`sh510300`）、板块（`pt01801081`）、可转债（`sh113052`）、期货（`fuCL`）、外汇（`fxUSDCNH`）等代码；结果不分页，用 `--limit` 控制返回条数。

> **市场/大盘资讯**：传指数代码，勿用个股代码。常用对照：
> - 沪深：`sh000001,sz399001,sz399006`（上证+深成指+创业板指）
> - 沪市：`sh000001,sh000016`；深市：`sz399001,sz399006`
> - 港股：`hkHSI,hkHSTECH`；美股：`us.DJI,us.IXIC`
> - 单指数：如 `westock news list sh000001`
>
> 多指数批量按标的分段展示；热文榜用 `westock hot news`。

---

## 九、资金

> 二级市场资金数据。含个股资金、卖空数据、融资融券、大宗交易、龙虎榜、北向资金持仓。

### 资金流向（个股/板块）

```bash
# A股：主力资金（单日 / --start..--end 区间）
westock capital flow sh600000
westock capital flow sh600000,sz000001 --start 2026-05-01 --end 2026-05-20

# A股板块：资金流向（支持 pt 开头板块代码）
westock capital flow pt01801081

# 港股：资金流向
westock capital flow hk00700

# 港股：卖空数据（单日 --date / 区间 --start..--end，均支持多代码批量）
westock capital short hk00700
westock capital short hk00700 --date 2026-05-20
westock capital short hk00700 --start 2026-05-01 --end 2026-05-20

# 美股：卖空数据（单日 --date / 区间 --start..--end，均支持多代码批量）
westock capital short usAAPL
westock capital short usAAPL --date 2026-05-20
westock capital short usAAPL --start 2026-05-01 --end 2026-05-20

# 大宗交易（仅沪深）
westock capital block sh600519
westock capital block sh600519,sz000651
westock capital block sh600519 --date 2026-03-20                    # 指定单日
westock capital block sh601318 --start 2026-06-11 --end 2026-08-20   # 时间区间（逐交易日返回，仅含有成交的日期）

# 龙虎榜（仅沪深，按个股）
westock capital lhb sh600519                  # 当日（默认今天）
westock capital lhb sh600519,sz000651         # 多股同日批量
westock capital lhb sh600519 --date 2026-03-20          # 指定日期
westock capital lhb sh600519 --start 2026-05-25 --end 2026-07-24   # 时间区间（合并单表）

# 融资融券（仅沪深）
westock capital margin sh600519
westock capital margin sh600519,sz000651
westock capital margin sh600519 --date 2026-03-20                   # 指定单日（该日未披露会明确报 NOT_DISCLOSED）
westock capital margin sh600519 --start 2026-08-13 --end 2026-08-20  # 时间区间（逐交易日序列，算趋势用这个）

# 北向资金持仓（个股季度明细 / 申万行业分布）
westock capital north-holding sh600519              # 单股：最新季 + 次新季
westock capital north-holding sh600519,sz000651    # 多股批量
westock capital north-holding pt01801080            # 板块裸码（自动识别 sw 级别）
westock capital south-holding hk00700,hk03690       # 港股南下资金持仓
westock capital south-holding hk00700 --date 2026-05-20   # 指定单日快照（默认最近披露期）

```

> ⚠️ **美股限制**：美股不支持 `westock capital flow`（资金流向），只支持 `westock capital short`（卖空数据）

> ⚠️ **命令区分**：`flow` = 资金流向（主力/散户）；`short` = 卖空；`block` = 大宗交易；`margin` = 融资融券；`lhb` = 个股龙虎榜（成交统计/营业部明细）；`north-holding` = A股北向**季度持仓**；`south-holding` = 港股南下持仓（快照 + 季度明细）

> ⚠️ **south-holding 单日快照**：`westock capital south-holding` 仅支持单日 `--date` 查询（默认最近披露期），**不支持 `--start/--end` 区间**；取多日序列须逐日 `--date` 调用。

> ⚠️ **北向数据职责边界**：
> - `westock universe --market hs --type sh_connected`（或 `sz_connected`） = 陆股通**标的池**（哪些股票可被北向交易）
> - `westock capital flow sh600000` = 个股日度**资金流向**
> - `westock capital north-holding sh600519` = A股**季度北向资金持仓**（最新季 + 次新季）
> - `westock capital south-holding hk00700` = 港股**南下资金持仓**（快照持仓 + 季度明细）
> - `westock capital north-holding pt…` = 申万行业**北向资金持仓分布**（**不支持**聚源概念/地域板块）
> - 北向**成交活跃股 / 上榜频次**全市场榜单 → `westock screen ranking --type north_active_d` / `--type north_appear_m`（固定 Top20，不支持 `--limit`）

> ⚠️ **市场限制**：`block`/`margin`/`lhb` 仅支持沪深（sh/sz）；`short` 支持港股和美股；`flow` 支持沪深和港股（美股请用 `westock capital short`）
> ⚠️ **资金净额与时效**：N 日主力/北向净额直接取聚合值，勿对单日数据二次累加；`margin` 按交易日披露、T+1 更新，回答须标注数据日期。

> ⚠️ **龙虎榜职责边界**：`westock lhb`（市场段）＝ 全市场龙虎榜事件提醒；`westock capital lhb <代码>` ＝ **指定个股**的龙虎榜明细（成交统计 + 营业部买卖明细）。二者不要混用。

> 沪深港通成份股（北向 / 陆股通标的池）属于"市场"分组，见第二章；不在资金流量数据范围内。

---

## 十、简况

> 公司基本信息/股东/分红/回购。

### 公司基本信息

```bash
westock profile sh600000                  # 公司简况
westock shareholder sh600519              # 股东结构（A股：十大股东/十大流通股东/股东户数/机构持仓统计；港股：十大股东）
westock disclosure sh600519               # 财报披露日历（财报发布前的预约披露日）

```

### 分红数据

```bash
westock dividend sh600519 --years 5                           # 分红派息（A股/港股/美股）
westock dividend sh600519 --all                               # 含未实施的分红方案

```

> ⚠️ **货币单位**：港股返回港元/美元，美股返回美元，展示时必须标注正确货币单位

### 公司回购

```bash
westock buyback sh600519                 # 公司回购（A股/港股）
westock buyback sh600519,hk01810         # 批量回购（A/H 混批分表输出）
westock buyback hk01810 --start 2026-03-01 --end 2026-04-14

```

---

## 十一、财务

> 三大报表/财报披露日历。

### 财务数据

**默认行为**：省略 `--type` 时拉取 `income` + `balance` + `cashflow` 三大报表（单股/批量均支持）。显式 `--type` 时只拉一张表。

**支持参数**：`--type`（`income` \| `balance` \| `cashflow`）、`--limit`（期数）、`--start` / `--end`（日期区间，与 `--limit` 互斥）

| `--type` | 含义 | A股 | 港股 | 美股 |
|----------|------|-----|------|------|
| （省略） | 三大报表 | 利润表+资产负债+现金流 | 同左 | 同左 |
| `income` | 利润表 | 利润表 | 综合损益表 | Income Statement |
| `balance` | 资产负债表 | 资产负债表 | 资产负债表 | Balance Sheet |
| `cashflow` | 现金流量表 | 现金流量表 | 现金流量表 | Cash Flow |

```bash
westock finance sh600000                         # 三大表，最新 1 期
westock finance sh600519,sz000651 --limit 4        # 批量三大表（同市场）
westock finance hk01810,hk00700 --limit 1          # 港股批量三大表
westock finance sh600000 --type income --limit 8   # 仅利润表
westock finance hk00700 --type income --limit 4    # 仅综合损益表

# 按日期区间（与 --limit 互斥）
westock finance sh600000 --start 2024-01-01 --end 2024-12-31              # 三大表区间
westock finance sh600000 --type income --start 2024-01-01 --end 2024-12-31

```

> **批量开销**：`finance` 是逐只取回，取回次数 = 代码数 × 报表张数。省略 `--type` 时每只要查三张表，
> 10 只就是 30 次取回，容易触发限频——只需某一张表时务必显式带 `--type`。

> **跨市场批量**：可以一次混传（各只按自身市场的字段口径返回），但 A股/港股/美股字段名与口径不同，
> 混在一张表里会出现大量空列、数值也不可直接横向比较。要做同口径对比请按市场分开查。

> **参数说明**：`--limit`（期数）与 `--start`/`--end`（日期区间）互斥，请只指定其中一组。日期格式：YYYY-MM-DD。
> **字段范围**：`--fields core`（默认，聚焦约 30 个核心指标）/ `--fields all`（全字段 100+ 列）。
> **币种**：财报金额单位为报表币种元；A股为人民币，港股以返回 `CurrencyType` 为准（如「人民币元」「港元」「美元」，如腾讯控股为人民币元），美股以 `DisclosureCurrency` 为准（通常美元）；勿按上市地默认或误用人民币符号。

### 财报披露日历

```bash
westock disclosure sh600519               # 财报披露日历（A股/港股/美股；又称业绩预约披露日）

```

> `disclosure` 是「何时披露」（预约披露日期），**不含业绩数值**；要业绩数值用下方 `earnings`。

### 业绩数据（预告/快报/实际披露）

按市场取业绩**数值**，与 `disclosure`（预约披露日）互补：

| 市场 | `--kind` | 内容 |
|------|----------|------|
| A股 | `forecast`（默认含）/ `quick` | 业绩预告（类型/对象/描述/预计幅度）；业绩快报（`period`/`netProfit`/`netProfitYoy`/`basicEps`） |
| 港股 | `actual` | 财年 + 报告期文本口径 + `memo` 说明（累计口径） |
| 美股 | `actual` | 财报截止日 + 每股收益 + 营业收入（`disclosureTime` 仅日期，时分秒为 `000000`） |

```bash
westock earnings sh600519                        # A股：预告 + 快报
westock earnings sh600519 --kind forecast        # 仅业绩预告
westock earnings sh600519 --kind quick           # 仅业绩快报
westock earnings hk00700                         # 港股实际披露
westock earnings usAAPL                          # 美股实际业绩

```

> 默认回看 2 年，覆盖多个报告期。`--kind` 取值：`forecast|quick|actual|all`；请求当前市场不支持的类型返回 `MARKET_NOT_SUPPORTED`。

---

## 十二、ETF

> 沪深场内 ETF（仅 `sh`/`sz`）。**子命令必填**（`profile` / `overview` / `holdings` / `nav`）。
>
> 全市场选基/排行 → `westock-screener` 的 `westock screen label --asset etf` / `westock screen ranking --asset etf`（不在本 skill）。

> ⚠️ **路由**：档案/管理人/跟踪指数/基础分类与经理姓名 → `westock etf profile`；规模/净值/多周期涨跌幅 → `westock etf overview`；季报重仓与重仓股涨跌 → `westock etf holdings`；净值历史 → `westock etf nav`（**不是 `westock kline`**）。不要用 `westock quote`/`westock kline` 拼凑基金维度字段。
>
> ⚠️ **日期与口径**：`etf profile` / `etf overview` / `etf holdings` 固定取最新数据，`--date` 不改数据（profile/overview 仅回填展示日期，holdings 忽略）；`etf holdings` 的 `holdings` 区块为季报重仓 `key_stocks`，不是每日全量申赎清单。

```bash
westock etf profile sh510300          # 基金档案：管理人/跟踪指数/基础分类与经理姓名（费率无数据时显示 -）
westock etf overview sh510300         # 运作概览：规模/净值/多周期涨跌幅
westock etf holdings sh510300         # 重仓股涨跌 + 季报重仓持仓（非每日全量申赎清单）
westock etf nav sh510300 --start 2026-01-01 --end 2026-03-31

```

> `westock search --type etf` 返回结果含 LOF/QDII；仅场内 ETF 的 sh/sz 可走 `westock etf *`，其余用 `westock quote`/`westock kline`。

> 详细字段说明见 [references/ai_usage_guide.md](./ai_usage_guide.md)

---

## 十三、发现

> 搜索/热搜。这一组命令是**全市场维度**工具（非按代码查个股，也非筛选选股），用于市场资讯浏览、热度发现、榜单查询。

### 市场资讯与热搜

```bash
westock hot stock                   # 热搜（子命令：stock/news/sector/etf；etf=热搜基金含ETF）

```

> 板块行情榜请用 `westock sector ranking`，按代码精查请用本章节的其它 `westock sector` 子命令。
> **日韩股票搜索**：`westock search 关键词 --market jp|kr` 按市场搜日股/韩股，返回统一前缀代码（韩股 `ks*`/`kq*`，日股 `t*`，如 `ks005930`/`t7203`）；`--market` 是 `westock search` 唯一的可选参数，也支持按数字代码搜（如 `westock search 005930 --market kr`）。`--market` 支持 `hs|bj|hk|us|jp|kr`：`hs|bj|hk|us` 可与 `--type` 组合做市场过滤，`jp|kr` 仅用于日韩股且与 `--type` 互斥。

---

## 十四、宏观

> 宏观经济指标。覆盖中国（GDP/CPI/PMI/货币/财政/估值/专项）+ 美/港/日/欧主题宏观日历 + 36 个地区海外预期日历。

### 子命令总览

```bash
# 列出指标（可按 region 过滤）
westock macro list                                       # 列全部
westock macro list --region cn                           # 中国（32 个）
westock macro list --region us                           # 美股（45 个）
westock macro list --region jp                           # 日本（6 个）
westock macro list --region eu                           # 欧元区（6 个）
westock macro list --region hk                           # 港股（33 个）
westock macro list --region global                       # 海外预期 36 个地区
westock macro expect list                                # 仅列 36 个地区

# 主题型指标查询（cn/us/hk/jp/eu）
westock macro indicator <短名[,短名...]> [--year Y | --date D | --start S --end E]
westock macro indicator --region <r> [--date D]          # 一键拉某 region 全套

# 海外预期日历（按地区 iso3，按年）
westock macro expect --area <iso3> [--year Y | --start S --end E]

```

### 中国（cn）— 主题型指标

```bash
# 按年（GDP/价格/工业/消费/投资/货币/财政/预测/历史日历）
westock macro indicator cn_gdp --year 2025
westock macro indicator cn_cpi_ppi,cn_pmi --year 2025                 # 多指标
westock macro indicator cn_pmi --start 2023 --end 2025                # 区间趋势
westock macro indicator cn_fiscal --year 2025                          # 财政
westock macro indicator cn_yield_curve --year 2025                     # 国债收益率曲线
westock macro indicator cn_mlf --year 2025                             # MLF 操作

# 按日期（综合 / 估值 / 中国专项）
westock macro indicator cn_core --date 2026-06-09                      # 最新核心（一键 p1+p2）
westock macro indicator cn_premium_curve --date 2026-06-09             # 溢价率曲线
westock macro indicator cn_premium_value --date 2026-06-09             # 溢价率水平（10年分位）
westock macro indicator cn_term_spread --date 2026-06-09               # 期限利差
westock macro indicator cn_calendar_future --date 2026-06-09           # 宏观日历未来
westock macro indicator cn_lpr --date 2026-06-09                       # LPR
westock macro indicator cn_caixin_pmi --date 2026-06-09                # 财新 PMI
westock macro indicator cn_installed_capacity --date 2026-06-09        # 发电装机容量

```

### 美/港/日/欧 — 主题宏观（按日期，事件日历型）

```bash
# 美股
westock macro indicator us_employment --date 2026-06-09                # 美国就业
westock macro indicator us_inflation --date 2026-06-09                 # 美国通胀
westock macro indicator us_employment,us_inflation,us_monetary --date 2026-06-09  # 多指标
westock macro indicator --region us --date 2026-06-09                  # 一键拉美股 45 个
westock macro indicator --region us --date 2026-06-09 --limit 5        # 仅保留最近 5 条

# 港股
westock macro indicator hk_eco_growth --date 2026-06-09
westock macro indicator hk_gdp_q --date 2026-06-30                    # 港股经济增长V2
westock macro indicator --region hk --date 2026-06-09                  # 一键拉港股 33 个

# 日本
westock macro indicator jp_inflation --date 2026-06-09
westock macro indicator --region jp --date 2026-06-09                  # 一键拉日本 6 个

# 欧元区
westock macro indicator eu_monetary --date 2026-06-09
westock macro indicator --region eu --date 2026-06-09                  # 一键拉欧元区 6 个

```

> 返回字段有两套形态（按日期降序展示）：
> - 标准统计指标（如 `cn_gdp`/`cn_pmi`/`us_inflation` 等）：`date | unit | value | 清单`；
> - 利率/日历/海外预期（如 `cn_yield_curve`/`cn_mlf`/`cn_lpr`/`expect_*`/`--region us|hk|jp|eu`）：利率行含 `name | date | value | unit | 清单`，日历/预期行含 `IndicatorName | OccurDate | OccurTime | ActualValue | ForecastValue | FormerValue | Importance | 清单`。

### 海外预期日历（global）— 按地区 iso3，按年

```bash
westock macro expect list                                     # 列 36 个地区 iso3 代码
westock macro expect --area chn --year 2025                # 中国
westock macro expect --area usa --year 2025                # 美国
westock macro expect --area jpn --year 2025                # 日本
westock macro expect --area usa --start 2023 --end 2025    # 区间

```

> 海外预期/日历型行含 `Importance`（1=低 / 2=中 / 3=高）。

> 短名命名规则与完整短名表（含中文名称、分组、查询方式）见 [macro-fields.md](./macro-fields.md)。

> **三种查询方式**：
> 1. **按年份**（`--year` 或 `--start --end`）：cn_gdp/cn_cpi_ppi/cn_pmi 等绝大多数中国指标，按 `YYYY-01-01` 查询
> 2. **按日期**（`--date`）：`cn_core`/`cn_premium_*`/`cn_term_spread`/`cn_calendar_future`/`cn_lpr` 等中国日频指标，以及**所有海外主题**（us_/hk_/jp_/eu_）
> 3. **海外预期独立子命令**：`westock macro expect --area <iso3> --year`（按地区归档，36 个地区）
>
> **聚合短名**：`cn_core` 一键拉 `cn_core_p1 + cn_core_p2`（同时返回 7 大核心指标，不要用多次单指标查询拼凑）
>
> **region 一键全套**：`westock macro indicator --region us --date <今天>` 一键拉该 region 全套主题（不传短名 + `--region`）
>
> **mode 校验**：传错 `--year` 给 mode=date 指标会报错；不确定时先 `westock macro list --region <r>` 查 mode

> 专业研究场景（宏观指标组合）见 [scenarios-guide.md](./scenarios-guide.md) 第十四章（14.1~14.23）。


---

## 十五、期货

> ⚠️ **期货代码不可臆造**：`fu*` / `hf_*` / `r_hd*` 代码必须先用
> `westock search <品种名> --type futures` 获取，**禁止凭品种名缩写拼接**。
> 另注意：`hf_*`（LME/伦敦金银）仅支持 `westock quote`，不支持 K 线/分时。
> 外盘商品/金融期货（CME/COMEX/CBOT/NYMEX/LME 等）+ 港股股指期货。
> 标准代码前缀：`fu*`（外盘长版行情）、`hf_*`（LME 金属）、`r_hd*`（港股股指期货）。
> ⚠️ **不支持国内商品期货**：不覆盖上期所/大商所/郑商所/中金所的国内商品期货（沪金、螺纹钢、铁矿石、沪铜等）。用户问国内商品期货须明确告知不支持；`search` 可能模糊命中同名外盘品种（如查"黄金"命中外盘 `fuGC`），回答前须核对交易所与品种，**不得用外盘品种冒充国内品种**。

### 合约搜索与资料

```bash
westock search 黄金 --type futures            # 关键词→合约代码（支持 名称/品类/交易所/代码）
westock search 贵金属 --type futures           # 按品类搜（贵金属/基本金属/能源化工/农产品/外汇/利率/股指/港股股指）
westock search 恒指 --type futures             # 港股股指期货
westock futures detail fuGC                   # 合约资料（交易所/规模/币种/最小变动/交易时间等）

```

### 期货行情（复用 quote）

```bash
westock quote fuGC                            # 黄金（COMEX，延时行情）
westock quote hf_CAD                           # 伦铜（LME）
westock quote r_hdHSImain                      # 恒生指数期货
westock quote fuGC,fuCL,fu6E                   # 批量（黄金/原油/欧元）

```

### 期货分时与 K 线（复用 minute / kline）

```bash
westock minute fuCN                            # 富时A50指数期货分时（当日）
westock minute fuCN --days 5                   # 五日分时
westock minute r_hdHSImain                     # 恒指期货分时
westock kline fuGC --period day --limit 30     # 黄金日K（含 OHLC/成交量；openInterest 为 0）
westock kline fuCN --period week --limit 20    # 周K（day/week/month/season/year）
westock kline r_hdHSImain --period day         # 恒指期货K线

```

> ⚠️ **期货限制**：外盘期货多为**延时行情**（输出 `isDelayed`）。`westock minute`/`westock kline` 仅支持外盘期货（`fu*`）与港股股指（`r_hd*`）；`hf_*`（LME 金属/伦敦金银现货）**仅支持 `westock quote`**，不支持分时/K线。期货**不支持复权**（`--fq` 对期货无效）与 `westock news`。合约代码请先用 `westock search --type futures` 获取，避免猜测。

---

## 十六、外汇

> 离岸人民币、主要货币对、美元指数等即期现货汇率。
> 标准代码前缀：`fx*`（如 `fxCNH` 离岸人民币、`fxUSDJPY` 美元日元、`fxDINIW` 美元指数）。

### 品种搜索与列表

```bash
westock forex list                            # 列出全部外汇品种（代码/名称）
westock search 美元 --type forex              # 关键词→品种代码（匹配 名称/代码/裸代码）
westock search 离岸 --type forex              # 离岸人民币 → fxCNH
westock search 日元 --type forex              # 含日元的货币对（fxUSDJPY/fxEURJPY 等）

```

### 外汇行情/K线/分时（复用 quote / kline / minute）

```bash
westock quote fxUSDJPY                         # 美元日元即期汇率
westock quote fxCNH,fxEURUSD,fxDINIW           # 批量（离岸人民币/欧元美元/美元指数）
westock kline fxCNH --period day --limit 30    # 离岸人民币日K（day/week/month/season/year）
westock minute fxCNH                           # 离岸人民币当日分时

```

> ⚠️ **外汇限制**：外汇**仅提供当日分时**，`westock minute` 的 `--days 5` 对外汇无效（不支持五日分时，参数会被忽略并返回当日数据）。外汇**不支持复权**（`--fq` 对外汇无效）与 `westock news`。品种代码请先用 `westock search --type forex` 或 `westock forex list` 获取，避免猜测。

## 十七、债券（可转债）

> 沪深可转债。标准代码：沪市 `sh11xxxx`（110/111/113 可转债、118 科创板可转债）；深市 `sz12xxxx`（123/127/128 可转债）。
> 行情/分时/K线沿用 sh/sz 前缀，直接复用个股通道，无需特殊命令。

### 可转债行情/分时/K线（复用 quote / minute / kline）

```bash
westock quote sh113052                         # 可转债行情（基础报价/涨跌/成交/换手等）
westock quote sh113052,sh113044                # 批量
westock minute sh113052                        # 当日分时
westock kline sh113052 --period day --limit 30 # 可转债K线（日/周/月/季/年及分钟K均支持）

```

> 可转债行情复用通用行情字段（含债券简称 `name`、价格/涨跌/成交/换手等）；**不返回**转股价值、纯债价值、转股溢价率、双低、规模、评级、期限、到期收益率等转债维度字段，转债要素用 `westock bond`（发行人/正股/总规模/剩余期限/起息日/票面利率/转股价/转股价值/纯债价值/转股溢价率/双低/强赎触发价）。

### 可转债详情（bond）

```bash
westock bond sh113052                   # 转债要素：发行人/正股/规模/剩余期限/起息日/票面利率/转股价/转股价值/纯债价值/转股溢价率/双低/强赎触发价
westock bond sh113052,sz123245          # 批量查询

```

> ⚠️ **可转债说明**：可转债行情返回通用行情字段（含债券简称 `name`）；不返回转股价值/溢价率/规模/评级等转债维度字段，转债要素用 `bond`。`bond` 返回发行人/正股代码/总规模/剩余期限/起息日/最新票面利率/转股价/转股起始日/转股价值/纯债价值/转股溢价率/双低/强赎触发价（有值才输出）；不返回评级/主承销商/到期日/付息频率/回售条款/利率变动/现金流明细。

---

## 十八、产业链

> 产业链主题/图谱/股票所属产业链查询。覆盖产业链上下游分布、相关股票、关联度分析。

### 产业链主题列表

```bash
westock industry-chain list                          # 列出所有产业链主题
westock industry-chain                              # 无参数 = list

```

> 返回产业链主题清单 `themeCode`/`themeName`（当前 `themeCode` 为空，仅 `themeName` 可用）。

### 产业链图谱

```bash
westock industry-chain graph 超级电容                   # 查询产业链图谱（上/中/下游节点：节点名称/所属行业/位置）
westock industry-chain graph 白酒
westock industry-chain graph 集成电路
westock industry-chain graph 超级电容 --category upstream    # 只看上游

```

> **参数说明**：
> - `graph <主题名称>`：必填，产业链主题名称
> - `--category`：可选，按产业链位置过滤（`upstream`=上游 / `midstream`=中游 / `downstream`=下游）
>
> **输出内容**：
> - 上游/中游/下游分类节点（`categories`，字段 `nodeName`/`industry`/`nodeCode`）
> - 节点不返回关联个股：`stocks` 为 `null`，`stockNameMap`/`themeStocks` 为空；查个股所属产业链请用 `industry-chain stock <股票代码>`
> - 节点总数与 `--category` 过滤在 CLI 输出中处理

### 股票所属产业链

```bash
westock industry-chain stock sh600519                       # 查询股票所属产业链（简洁风格）
westock industry-chain stock sz000001                       # 平安银行

```

> **输出内容**：
> - 所属产业链主题列表（主题名称、主题类型）
> - 所属节点列表（节点名称、产业链位置、关联度、业务描述）
>
> **关联度**：数值类型，表示股票与节点的关联程度（1-10）
> **业务描述**：说明股票与该节点的业务关联关系

