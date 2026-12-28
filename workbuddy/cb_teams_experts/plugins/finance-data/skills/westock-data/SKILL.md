---
version: 1.0.5
name: westock-data
description: 查股票、ETF、指数、板块、期货、外汇的行情、财报、资金、公告和宏观数字。筛股转 westock-screener，资讯正文转 westock-finsearch。
display_name: 股票行情服务
display_name_en: westock-data
description_zh: 由腾讯自选股团队提供。查询A股、港股、美股个股/指数/ETF的详细数据，包括：K线/分时、财务报表（三大报表多期查询，支持跨市场批量对比）、资金流向、技术指标、筹码分析、股东结构、分红除权、业绩预告、公司简况、ETF基金数据（详情/持仓/净值）；以及大盘指数、行业/板块行情、板块成份股、板块区间涨幅排行、指数成份股、热搜、新股日历、投资日历等市场数据。
description_en: 'Provided by Tencent''s Stock team. Query detailed data for A-shares, Hong Kong stocks, and US stocks/indices/ETFs, including: candlestick charts/intraday charts, financial statements (multi-period queries across the three major financial statements, supporting cross-market batch comparison), fund flows, technical indicators, shareholding analysis, shareholder structure, dividend and ex-rights information, earnings forecasts, company profiles, ETF fund data (details/holdings/net asset value); as well as market data such as market indices, industry/sector performance, sector constituent stocks, sector performance rankings, index constituent stocks, trending searches, IPO calendar, and investment calendar.'
---

# WeStock Data

调用 `westock <子命令> [参数]` 返回结构化 Markdown，直接读取分析；不要用 `grep/head/tail/sed/awk/cut` 截断或改写输出，也不要用脚本二次解析、`web_search` 或模型记忆替代查询结果。

首次使用、或 `westock` 未安装 / 报 `command not found` / 版本落后时，按 [install.md](./references/install.md) 直接执行 `bash scripts/setup.sh`（幂等，已安装同版本会跳过下载）。

## 核心铁律

1. **代码与搜索**：沪深京 `sh600519`/`sz300750`/`bj430047`、港 `hk00700`、美 `usAAPL`（指数 `us.DJI`/`us.IXIC`）、板块 `pt*`。未知代码先 `westock search <词>`；非个股加 `--type etf,sector,index,bond,futures,forex`（可逗号多选）。`--market hs|bj|hk|us` 限定市场。空结果最多换 1 次 `--type`；证券名录用 `westock universe --market ... --type ...`（先 `--list`），不要用 `search` 硬凑。
2. **并发与批量**：无依赖命令同轮并行；多标的用逗号合一条命令，上限建议 ≤20。完整批量命令见 [batch-and-advanced-cmds.md](./references/batch-and-advanced-cmds.md)）。禁止 shell `for/while` 或 Python 循环（会限频卡死），仅 `search`/`minute` 不支持批量。参数用 CLI 短写法，不确定查 [commands.md](./references/commands.md)；不要自创长参数、复数或试探 `--help`。
3. **口径边界**：按市场标港元/美元/日元/韩元（禁混人民币符号）。美股无 `capital flow`，空头用 `capital short`。历史单日用 `quote --date`；连续多日直接用 `kline`，勿按日循环 `quote`。比率直读 `finance`，勿手算。条件选股/排行转 `westock-screener`。

## 命令选型速查

> 只列高频选型，帮助选对命令；未列出的场景按 `references/commands.md` 正常选命令，不受此表限制。

| 需求 | 用法 | 要点 |
| --- | --- | --- |
| 历史日行情 | `westock quote sh600519 --date YYYY-MM-DD` | 直读返回字段；勿用 `kline` 手算、勿用实时 `quote` 答历史日 |
| 连续历史/均线交叉 | `westock kline sh600519 --period day --limit 80` + `westock technical sh600519` | `technical` 只是当前快照；判断交叉必须看历史序列 |
| 近 N 日涨幅 | `westock quote sh600519`，读 `chg_5d` / `chg_10d` / `chg_20d` / `chg_60d` | 接口已算好；不要用 `kline` 自算或给多个口径 |
| 财报取值 | `westock finance sh600519`（默认 `--fields core`，全字段 `--fields all`） | 比率类（ROE/毛利率）直读返回值，勿自行拼算 |
| 资金数据 | `capital flow` 流向（美股无）/ `capital short` 卖空空头 / `capital south-holding` 南下持仓 / `capital lhb` 龙虎榜（仅沪深） | 勿用南下持仓替代卖空 |
| 分红/登记日 | `westock dividend sh600519 --years N` + `westock notice list sh600519 --limit 20` | 日期以实施公告为准，写公告名和日期 |
| 公司主营/业务变化 | `westock profile` + `westock finance` + `westock news list` / finsearch | `profile` 是静态简介，业务变化要查财报/资讯 |
| 指数行业占比 | `westock index constituent` + `westock sector` / `profile` | 不要只查 finsearch；说明权重口径和时点 |
| 宏观数据 | `westock macro list` → `westock macro indicator us_inflation`；海外预期用 `westock macro expect --area <iso3>` | `list` 只是目录，必须继续查指标；短名勿猜 |
| 组合诊断/持仓扫描 | 先列全持仓，再批量 `quote` / `kline` / `capital flow` | 批量结果逐只核对，输出前检查数量 |

## 高频命令速查

```bash
westock search 宁德时代
westock search 半导体 --type sector,etf,index
westock quote sh600519,sz300750                      # 逗号批量(不限，建议≤100)；历史单日加 --date YYYY-MM-DD
westock kline sh600519,sz300750 --period day --limit 20 # 逗号批量(≤20只)；m1~m120/day/week/month/season/year；复权 --fq qfq|hfq|bfq（默认 bfq）
westock technical sh600519,sz300750                  # 逗号批量(截面≤20只，带区间≤10只)；MA / MACD / KDJ / RSI / BOLL
westock finance sh600519 --limit 4                   # 默认三大表核心列(批量≤10只)；全列 --fields all；单表 --type income|balance|cashflow
westock profile sh600519,sz300750                    # 逗号批量(≤50只)简况与所属行业；分红用 dividend + notice list
westock capital flow sh600519,sz300750                  # 无区间批量≤50只；带 --start/--end 时≤10只；美股用 capital short
westock news list sh600519 --limit 10                # 批量≤10只；大盘资讯传 sh000001,sz399001 等指数；详情 news detail <ID>
westock report list sh600519 --limit 5               # 批量≤10只；详情 report detail <ID>；评级用 rating，一致预期用 consensus
westock notice list sh600519 --limit 10              # 批量≤10只；详情 notice detail <ID>；热搜用 hot stock|sector|etf|news
```

## 进阶与非个股参考卡（命中即先整文件 `read`，勿盲猜或连跑 `--help`）

- **板块(`sector`) / 产业链 / 指数成份 / 证券名录(`universe`) / 市场宽度总览·涨跌分布 / ETF(`etf`) / 可转债(`bond`) / 期货(`futures`) / 外汇(`forex`) / 日韩股** → [references/non-ashare-and-sector.md](./references/non-ashare-and-sector.md)
- **>10 只代码分批上限 / 业绩预告快报(`earnings`)与预约披露(`disclosure`) / 筹码(`chip`) / 两融大宗龙虎榜南北向 / 评级(`rating`)预期(`consensus`) / 风险(`risk`)事件(`event`)日历(`calendar`) / 股东(`shareholder`)回购(`buyback`)** → [references/batch-and-advanced-cmds.md](./references/batch-and-advanced-cmds.md)
- **宏观经济(`macro` list/indicator/expect)** → [references/macro-quick.md](./references/macro-quick.md)（全量短名表见 [macro-fields.md](./references/macro-fields.md)）
- 仍未覆盖的冷门参数或字段含义再查：[commands.md](./references/commands.md)、[ai_usage_guide.md](./references/ai_usage_guide.md)、[routing-guide.md](./references/routing-guide.md)、[scenarios-guide.md](./references/scenarios-guide.md)。空结果或不支持如实说明，严禁编造。

> **鉴权**：首次使用需完成专属 APIKey 鉴权。命令输出 `AUTH_REQUIRED:<url>` 时，向用户展示链接（提示用系统浏览器打开），再执行 `westock auth fetch --wait 300` 等待完成，勿反复重跑。详见 [references/auth.md](./references/auth.md)。
