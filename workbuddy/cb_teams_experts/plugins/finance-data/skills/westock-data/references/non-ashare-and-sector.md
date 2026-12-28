# 指数、板块、ETF、可转债、期货外汇与日韩股查询规则

本文件承载非普通 A/港/美股个股的代码规则、专用子命令与能力边界。

---

## 一、搜索与代码格式速查

- **默认 `westock search <关键词>` 搜 A/港/美个股**（可加 `--market hs|bj|hk|us` 限定市场，并可与 `--type` 组合）。
- **其他品种搜索**：`westock search <关键词> --type <类型>`，支持逗号多类型同搜（如 `--type etf,index,sector`）：
  - `sector`：板块/行业（返回 A 股 `pt*`、港股恒生行业数字码如 `70`、美股 RBICS 4 位数字码如 `1300`）
  - `index`：指数（沪深 `sh000300`/`sz399006`、港股 `hkHSI`/`hkHSTECH`、美股 `us.DJI`/`us.IXIC`/`us.SPX`，注意美股指数推荐 `us.DJI`/`us.IXIC`/`us.SPX`，传参带点号 `us.`）
  - `etf`：场内 ETF / LOF / QDII（沪深 `sh51xxxx` / `sz15xxxx`）
  - `bond`：沪深可转债（沪 `sh11xxxx`、深 `sz12xxxx`）
  - `futures`：外盘与港股股指期货（`fu*` / `hf_*` / `r_hd*`）
  - `forex`：外汇与美元指数（`fx*`，也可 `westock forex list` 列全量）
- **日韩股票独立入口**：`westock search <关键词> --market jp|kr`（`jp|kr` 与 `--type` 互斥），返回日股 `t*`（如 `t7203`）、韩股 `ks*`/`kq*`（如 `ks005930`）。

---

## 二、板块与产业链（`sector` / `industry-chain`）

> `pt*` 板块代码不可臆造，必须先 `westock search <名> --type sector` 获取。查「某只股票属于什么行业/板块」用 `westock profile <股票代码>`，勿用 `sector constituent`。

```bash
# 1. 全市场板块行情/资金榜（回答「今天哪些板块涨/跌/主力流入」）
westock sector ranking                                         # 默认行业涨幅榜（industry + changePct + desc）
westock sector ranking --kind concept --type mainNetInflow     # 概念板块主力净流入榜（--order asc 看净流出）
westock sector ranking --kind sw1 --type chg20d --limit 10     # 区间榜：kind 支持 industry/concept/sw1/sw2/sw3/style/area；type 支持 chg5d/20d/60d/120d/250d、turnover、mainNetInflow5d/20d

# 2. 指定板块成份股 / 画像 / 估值
westock sector constituent pt01801080          # A股板块全部成份股（港股加 --market hk 传恒生数字码，美股加 --market us 传 RBICS 码）
westock sector info pt02003900                 # 板块总览与区间交易（不含成份股；申万 pt01 涨跌请看 sector ranking）
westock sector valuation pt01801080            # 板块 PE/PB/PS + 历史百分位（支持 --date 或 --start/--end）

# 3. 申万行业专属（⚠️ 仅支持申万 pt01*，聚源概念/地域不支持）
westock sector finance pt01801780              # 申万一/二/三级行业财务指标（支持 --start/--end）
westock sector forecast pt01801780             # 申万一/二级行业未来 3 年一致预期
westock capital north-holding pt01801080          # 申万行业北向持仓分布（不可与个股代码混传）

# 4. 行业经营数据（⚠️ 传中文行业名或英文短标如 coal/auto/bank，不要传 pt* 代码）
westock sector oper 煤炭                        # 价格/产量/销量序列（--list 列全部支持行业）

# 5. 产业链
westock industry-chain list                    # 列出所有产业链主题
westock industry-chain graph 白酒               # 上中下游节点图谱（不含关联个股）
westock industry-chain stock sh600519          # 单只个股所属产业链（仅单代码）
```

---

## 三、指数与市场截面（`index` / `market-overview` / `universe`）

```bash
westock index list --market hs                 # 指数清单（hs/hk/us）
westock index constituent sh000300,hkHSI       # 指数成份股（支持 us.DJI 等美股指数；返回 code/name/Weight/WeightRank）
westock index performance hkHSTECH              # 指数表现（A股/港股指数）
westock news list sh000001,sz399001,sz399006 --limit 20   # 大盘/市场资讯传指数代码（港股 hkHSI,hkHSTECH；美股 us.DJI,us.IXIC）
westock market-overview                        # A 股市场宽度总览
westock changedist                             # 沪深 A 股涨跌分布
westock universe --market hk --list            # 证券池清单（先 --list 看可用 --type，如港股通等）
westock trade-calendar --market hs             # 交易日历（hs/hk/us）
westock ipo                                    # 新股日历
```

- 美股指数 `kline` **仅支持日 K**，不支持分钟 K 及周/月/季/年 K（传其它周期报 `KLINE_002`）；指数/板块/港美股/可转债 K 线均强制不复权。

---

## 四、场内 ETF（`etf`）

- **仅支持沪深场内 ETF（`sh`/`sz`）**，子命令必填；不支持 `finance` / `chip` / `capital flow`。全市场选基/ETF 排行转 `westock-screener`。

```bash
westock etf profile sh510300                   # 基金档案：管理人/跟踪指数/基础分类与经理姓名（费率无数据时显示 -）
westock etf overview sh510300                  # 运作概览：规模/净值/多周期涨跌幅（不含溢折率/回撤/估值等）
westock etf holdings sh510300                  # 重仓股涨跌 + 季报重仓持仓（非每日全量申赎清单）
westock etf nav sh510300 --start 2026-01-01 --end 2026-03-31   # 单位净值历史（查净值勿用 kline）
```

---

## 五、可转债、期货、外汇与日韩股限制

| 品种 | 关键命令 | 能力边界与必知限制 |
| --- | --- | --- |
| **可转债**（`sh11*`/`sz12*`） | `quote` / `kline` / `minute` / `bond sh113052` | `quote` 返回通用行情字段（含债券简称 `name`、价格/涨跌/成交/换手等），**不返回**转股价值/溢价率/双低/规模/评级/期限/到期收益率等转债维度字段；转债要素用 `westock bond`（返回发行人/正股代码/总规模/剩余期限/起息日/最新票面利率/转股价/转股起始日/转股价值/纯债价值/转股溢价率/双低/强赎触发价等，有值才输出）。 |
| **期货**（`fu*`/`hf_*`/`r_hd*`） | `search <名> --type futures` → `quote` / `kline` / `minute` / `futures detail fuGC` | **不支持国内商品期货**（上期所/大商所/郑商所/中金所，如沪金、螺纹钢），搜「黄金」命中的 `fuGC` 是外盘 COMEX，**严禁冒充国内期货**。`hf_*`（LME/伦敦金银）仅支持 `quote`，不支持 `kline`/`minute`；期货 `kline` 仅单代码且不支持 `--start/--end` 与复权。 |
| **外汇**（`fx*`） | `forex list` 或 `search <名> --type forex` → `quote` / `kline` / `minute` | `minute` 仅当日分时（`--days 5` 无效）；`kline` 仅单代码且不支持 `--start/--end` 与复权；不支持 `news`。 |
| **日韩股票**（`t*`/`ks*`/`kq*`） | `search <名> --market jp\|kr` → `quote ks005930,t7203` | **仅支持 `search` 与 `quote`**，不支持 K 线、分时、财务、技术指标、资金等任何其它命令；展示必须标日元/韩元。 |
