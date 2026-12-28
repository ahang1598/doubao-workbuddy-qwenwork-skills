# 单次批量上限与进阶个股命令速查

本文件承载多标的批量分批上限，以及筹码、资金细分、评级预期、公司事件、风险排雷、分红回购等进阶子命令语法。

---

## 一、单次代码上限表（⚠️ 硬性上限，超限直接报 `PARAM_INVALID`）

多标的查询一律用英文逗号拼在同一条命令里；**传参前先数代码个数，超出对应档位就拆成多条命令并行发出**：

| 单次上限 | 适用命令 | 备注与限频提示 |
| --- | --- | --- |
| **不限**（建议 ≤100） | `quote` | 整批一次取回 |
| **50 只** | `profile`、`capital flow`（不带 `--start/--end`）、`disclosure`、`bond`、`etf profile`、`etf overview`、`capital south-holding`、`sector` 子命令（不含 `oper` 及港美 `constituent`） | 整批一次取回 |
| **20 只** | `kline`、`technical`（截面）、`chip`（截面） | 期货/外汇 `kline` 仅限单代码 |
| **10 只** | `finance`、`earnings`、`news list`、`notice list`、`report list`、`consensus`、`rating`、`score`、`esg`、`shareholder`、`dividend`、`buyback`、`event`、`risk`、`etf holdings`、`etf nav`、`index constituent`、`technical`/`chip`（带区间）、`capital flow --start/--end`、`capital short`/`margin`/`block`/`lhb`/`north-holding` | 逐只取回，耗时与配额随只数线性增加；`finance` 省略 `--type` 时每只查 3 张表，多股只需单表时务必加 `--type income\|balance\|cashflow` |
| **建议 ≤4 只** | `risk`（硬上限 10，但每只查 8 类风险 = 8 倍配额） | 大批量扫全市场 ST/质押/解禁请转 `westock-screener`（`screen label` / `screen event`） |
| **仅单代码** | `search`、`minute`、`industry-chain stock`、期货/外汇 `kline` | 须拆成多条命令同轮并行 |

- **跨市场对比注意**：`finance` 虽然允许 A/港/美代码混传，但三地会计科目不同会导致大量空列，同口径横向对比请按市场分开调用。

---

## 二、K 线与技术/筹码细节（`kline` / `technical` / `chip`）

```bash
westock kline sz000001 --period day --limit 60 --fq qfq        # A股复权：qfq(前)/hfq(后)/bfq(不复权，默认)；港美股/指数/板块/转债强制不复权
westock kline sh600519 --start 2025-01-01 --end 2025-12-31     # 日期区间优先级高于 --limit；算「近 N 日涨跌幅」需取 N+1 根以前一交易日收盘为基准
westock minute sh600519 --days 5                               # 分时（1~5 日，仅单代码）
westock technical sh600519                                     # 默认返回 MA(5~250)/MACD/KDJ/RSI/BOLL；可加 --period 与 --start/--end
westock chip sh600519                                          # 筹码获利盘/成本分布（仅沪深京 A 股，支持 --start/--end）
```

- **分钟周期跨度上限**（`kline` 与 `technical` 共用，超限报 `KLINE_003` / `TECHNICAL_003`）：`m1` 5 天、`m5` 10 天、`m15` 20 天、`m30` 30 天、`m60` 60 天、`m120` 90 天（分钟数据仅保留近 1 个月）。

---

## 三、资金细分命令（`capital` / `lhb`）

| 需求 | 命令示例 | 市场范围 |
| --- | --- | --- |
| 主力资金流向 | `westock capital flow sh600519`（历史加 `--start` `--end`） | 仅 A 股、港股、A 股板块 `pt*`；**美股不支持 `capital flow`** |
| 卖空 / 空头数据 | `westock capital short hk00700` / `westock capital short usAAPL`（支持 `--date` 或 `--start/--end`） | 港股、美股 |
| 北向资金持仓 | `westock capital north-holding sh600519`（季度明细） | 仅 A 股个股或申万行业 `pt01*` |
| 南下资金持仓 | `westock capital south-holding hk00700` | 仅港股 |
| 融资融券 / 大宗交易 | `westock capital margin sh600519` / `westock capital block sh600519` | 仅沪深（`sh`/`sz`） |
| 龙虎榜 | 个股：`westock capital lhb sh600519`；全市场：`westock lhb [--date YYYY-MM-DD]`（仅 `--date`，无 `--type`） | 仅沪深 A 股 |

---

## 四、财务补充、简况、股东与分红回购

```bash
# 业绩预告/快报/实际披露（与预约披露日 disclosure 区分）
westock disclosure sh600519                    # 预约披露日期（不含业绩数值）
westock earnings sh600519                      # A股预告+快报（--kind forecast|quick）；港美股传代码查实际业绩（actual）

# 简况 / 股东 / 分红 / 回购
westock profile sh600519                       # 公司简况、主营、所属行业
westock shareholder sh600519                   # A股：十大股东/十大流通股东/股东户数/机构持仓统计；港股：十大股东；美股不支持
westock dividend sh600519 --years 5            # 分红派息历史（A/港/美，加 --all 含未实施预案）；登记日/除权日再用 notice list 查实施公告
westock notice list sh600519 --limit 20        # 公告列表；分红日期以实施公告为准
westock buyback sh600519,hk01810               # 公司回购（仅 A 股、港股，支持 --start/--end）
```

---

## 五、研报原文、评级预期、事件与风险排雷

- **`report` 只有 `list` 和 `detail` 两个子命令**！机构评级和一致预期是顶层命令，严禁写成 `report rating` / `report consensus`：

```bash
# 研报与公告原文（先 list 拿原始 ID，再 detail 查正文，勿改写 res/rek/reu/nos 等 ID 前缀）
westock report list sh600519 --limit 10        # 支持个股或行业代码 pt*；--offset 跳过条数分页
westock report detail res832471322631
westock news detail <news_id>                  # 新闻正文
westock notice list sh600519 --type 0          # 公告列表（type: 0全部/1财务/2配股/3增发/4股权/5重大/6风险/7其他）
westock notice detail nos1224809143            # 沪深返回纯文本，港股 nok/美股 nou 返回 PDF 链接

# 评级 / 一致预期 / 量化评分 / ESG
westock consensus sh600519                     # 一致预期（A股/港股/美股）
westock rating hk00700                         # 机构评级与目标价（A股、港股、美股）
westock score sh600519                         # 个股综合/资金/基本面/风险/技术评分
westock esg sh600519                           # ESG 评级

# 风险排雷与公司事件日历
westock risk sh600519                          # A股个股 8 类风险（--types specialtrade,pledge,unlock,lawsuit,seasonedissue,leaderchange,executivetransfer,bondrating）
westock event sh600519 --list                  # 先 --list 看 A/港/美支持的公司事件 --type，再查明细
westock calendar --date 2026-06-04 --market hs # 全市场投资日历（--event financial_report|dividend|ipo|suspension|meeting|share_unlock|seo|all；美股仅支持今天及未来）
```
