# WeStock Screener - 排行选股完整指标速查

> **定位**：本文档是 [SKILL.md](../SKILL.md) `## 排行选股（ranking）` 章节的 **L3 层补充材料**，收纳完整指标清单与 `--min-<字段>` 字段名速查。命令用法和路由请参见 SKILL.md。
>
> **使用方式**：完整且最新清单**必须**执行 `westock screen ranking --list`；本文档仅作离线快速对照。
>
> ⚠️ **区间筛选走 condition，不要用排行拉数据再手动过滤**：排行只能排序 / 取 `--min-<字段>` 下限，**设不了上限区间**。要做「字段 ∈ [下, 上]」的区间筛选（如乖离率 -3%~-2%），用 `westock screen condition --expression "intersect([字段 >= 下, 字段 <= 上])"`。

---

## 一、可用指标完整清单（主要分类）

| 分类 | 指标代码 |
|------|---------|
| 评分 | `CompScore`(综合)/`CapScore`(资金)/`FunmScore`(基本面)/`RiskScore`(风险)/`TecScore`(技术) |
| 涨跌停 | `limitup_days`/`limitup_seal_volume`/`limitdn_days`/`limitdn_seal_volume` |
| 财务排行 | `fin_valuation`(估值)/`fin_growth`(成长)/`fin_profit`(盈利)/`fin_pershare`(每股)/`fin_cash_size`(现金流规模)/`fin_operation`(营运)/`fin_liquidity`(偿债)/`fin_profit_structure`(收入结构)/`fin_asset_structure`(资产结构)/`fin_liability_structure`(负债结构)/`fin_asset_size`(资产规模)/`fin_liability_size`(负债规模)/`fin_cost_structure`(成本结构)/`fin_cash_structure`(现金流结构)/`fin_profit_size`(收入规模)/`fin_cost_size`(成本规模) |
| 两融排行 | `margin_balance`(两融余额)/`margin_chg_d/w/m/q/y`(日/周/月/季/年变动)/`margin_in_days`(连续扩大天数)/`margin_out_days`(连续缩小天数) |
| 资金流入 | `cap_main_net`(主力净流入)/`cap_retail_net`(散户净流入)/`cap_main_5d`(主力5日合计)/`cap_in_days`(主力连续净流入天数)/`cap_out_days`(主力连续净流出天数) |
| 北向活跃 | `north_active_d`(日成交活跃)/`north_active_m`(月成交活跃)/`north_appear_w/m/q/y`(上榜次数 周/月/季/年) |
| 技术指标（A股） | `tec_rsi`(RSI，简单平均口径)/`tec_bias`(乖离率)/`tec_wr`(威廉)/`tec_dmi`(趋向，默认按 ADX)/`tec_brar`(人气意愿，默认按 AR)/`tec_vr`(量变异率)/`tec_psy`(心理线) |
| 技术位置（A股） | `pos_price`(股价位置)/`pos_highlow`(月/半年/1年/历史区间位置，默认 Pos12M)/`pos_ma`(均线距股价幅度，默认 DisMa20)/`pos_volume`(成交量相对均量，默认 VolumePosM) |
| 港股行情 | `hk_qt_turnover`(换手率)/`hk_qt_money`(成交额)/`hk_qt_volume_ratio`(量比)/`hk_qt_cap`(总市值)/`hk_chg_d/w/2w/m/q/hy/ytd`(日/周/两周/月/季/半年/年初至今涨跌幅)/`hk_price_pos`(52周价格水位)/`hk_trade_pos_w/m/q/y`(成交额相对周/月/季/年均) |
| 港股估值 | `hk_val_pe`(PE TTM，默认低→高)/`hk_val_pb`(PB，默认低→高)/`hk_val_div`(股息率 TTM %) |

> ⚠️ **北向活跃榜单**为后端固定 Top20 预排序榜单：`--limit`/`--offset`/`--asc`/`--desc` **不适用**；不支持 `--within-*` / `--sector` 范围限定。
>
> **`--market hs|hk`**：`--list --market hk` 只列港股指标（`hk_*` / `south_*`），`--list --market hs` 只列 A 股指标；查询时带 `--market` 会校验指标所属市场，不符直接报错（`RANKING_009`）。不带 `--market` 时按指标名自动判定。
>
> **港股行情/估值**：已剔除仙股、零成交、人民币柜台等不可比标的（上游 BlackFlag），约 1200 只。`hk_val_div` 的股息率由每股股息 / 收盘价推算（上游 DivTTM 实为每股股息，展示为 `DivPerShareTTM`）。
>
> **`--orderby <字段>`**：覆盖指标默认排序字段，字段须为该指标返回的数据列（如 `fin_asset_structure --orderby RecR` 按应收占比、`pos_highlow --orderby PosHist` 按历史位置、`hk_chg_m --orderby ChgYtd`）。字段不存在时报错并列出可选字段。
>
> **技术指标口径**：为全市场截面清单（上一交易日收盘，部分清单 T 日盘后更新），与 K 线复算一致；`tec_rsi` 为简单平均 RSI，与 `westock technical` 的平滑 RSI 数值不同。`pos_ma` 的 `DisMaN = (MA_N − 现价)/现价`，负值表示股价在均线上方。

---

## 二、`--min-<字段>` 字段名速查

> ⚠️ 指标代码与 `--min-` 拼接的字段名**不一致**，必须查表，不要凭印象拼（大小写也须一致）。
> 下表**左列即适用的 `--type`**：阈值字段只能配同行的指标，跨行套用（如 `--min-MainInDays` 配 `CompScore`）会报错。

| 指标代码 | `--min-<字段>` 的字段名（数据列名） |
|---------|------------------------|
| `CompScore` / `CapScore` / `FunmScore` / `RiskScore` / `TecScore` | 同名 |
| `limitup_days` | `LimitUpDays` |
| `margin_chg_d/w/m/q/y` | `MChgD` / `MChgW` / `MChgM` / `MChgQ` / `MChgY` |
| `margin_in_days` / `margin_out_days` | `MtInDays` / `MtOutDays` |
| `cap_main_net` | `MainNetIn` |
| `cap_retail_net` | `RetailNetOut` |
| `cap_main_5d` | `MainSum5d` |
| `cap_in_days` / `cap_out_days` | `MainInDays` / `MainOutDays` |
| `fin_valuation` / `fin_profit` / `fin_pershare` | `PE_TTM` / `RoeTTM` / `EpsTTM` |
| `fin_asset_structure` / `fin_liability_structure` | `CashR`(货币资金占比) 等 / `StR`(短期借款占比) 等 |
| `fin_asset_size` / `fin_liability_size` | `TotA`(总资产) / `TotalLiab`(总负债) |
| `fin_cost_structure` / `fin_cash_structure` | `RandDRatio`(研发费用率) 等 / `CfoTTMRatio` 等 |
| `fin_profit_size` / `fin_cost_size` | `TotOpeRevTTM`(营收TTM) / `TotOperCTTM`(营业总成本TTM) |
| `tec_rsi` / `tec_bias` / `tec_wr` | `RSI6`/`RSI12`/`RSI24`、`BIAS6`/`BIAS12`/`BIAS24`、`WR6`/`WR10` |
| `tec_dmi` / `tec_brar` / `tec_vr` / `tec_psy` | `PDI`/`MDI`/`ADX`/`ADXR`、`AR`/`BR`、`VR`/`VRMA`、`PSY`/`PSYMA` |
| `pos_price` / `pos_highlow` | `PricePosition` / `PosM`、`Pos6M`、`Pos12M`、`PosHist` |
| `pos_ma` / `pos_volume` | `DisMa5`…`DisMa250` / `VolumePosW`、`VolumePosM`、`VolumePosQ`、`VolumePosY` |
| `hk_qt_*` | `TurnoverRate` / `TradeMoney` / `VolumeRatio` / `TotalCap` |
| `hk_chg_*` | `ChgD` / `ChgW` / `Chg2W` / `ChgM` / `ChgQ` / `ChgHY` / `ChgYtd` |
| `hk_price_pos` / `hk_trade_pos_*` | `PosYear` / `TradePosW`、`TradePosM`、`TradePosQ`、`TradePosY` |
| `hk_val_pe` / `hk_val_pb` / `hk_val_div` | `PeTTM` / `PbLF` / `DivYieldTTM` |

> 结构类指标（资产/负债/成本/现金流结构）一行含多个占比列，默认按表中字段排序，可用 `--orderby` 换列；具体列名以 `--limit 1` 的输出表头为准。

---

## 三、范围限定（核心能力）

```bash
westock screen ranking --type CompScore --within-label shareholder_central_state    # 央企里评分最高
westock screen ranking --type fin_valuation --within-strategy macd_golden           # MACD金叉中估值最低
westock screen ranking --type CompScore --within-event shareunlock_next_90          # 限售解禁股评分
westock screen ranking --type fin_valuation --sector pt02003581                     # 板块内估值排行
westock screen ranking --type margin_chg_d --sector pt02003581 --limit 10           # 板块内两融加仓
westock screen ranking --type cap_main_5d --within-label shareholder_central_state  # 央企里主力5日累计加仓最多

```

> `--within-label|--within-strategy|--within-event` **三者互斥**；`--sector` 与 `--within-*` 不同（前者按板块代码限定，后者按 listcode 限定）。

---

## 四、阈值筛选 / 升序 / 历史 / 分页

```bash
westock screen ranking --type CapScore --min-CompScore 70 --limit 10
westock screen ranking --type CompScore --asc                       # 评分最低
westock screen ranking --type CompScore --date 2026-04-20           # 历史日期
westock screen ranking --type limitup_days --limit 50 --offset 20

```

---

## 五、命令样例（按指标族分组）

```bash
# ── 评分（score） ──
westock screen ranking --type CompScore --limit 10                 # 综合评分 TOP10
westock screen ranking --type CompScore --period weekly              # 评分周变动（cur/weekly/monthly）

# ── 涨跌停（market） ──
westock screen ranking --type limitup_days                         # 连续涨停天数
westock screen ranking --type limitup_seal_volume                  # 涨停封单量

# ── 财务（financial） ──
westock screen ranking --type fin_valuation --limit 10             # 估值排行（默认升序看最低 PE）
westock screen ranking --type fin_growth                           # 成长能力
westock screen ranking --type fin_profit                           # 盈利能力（ROE）
westock screen ranking --type fin_asset_structure --orderby RecR   # 应收账款占总资产比例最高
westock screen ranking --type fin_cost_structure --limit 10        # 研发费用率最高
westock screen ranking --type fin_cash_structure --asc             # 经营现金流占比最低

# ── 技术指标 / 技术位置（A股） ──
westock screen ranking --type tec_rsi --asc --limit 20             # RSI6 最低（超卖）
westock screen ranking --type tec_bias --asc --limit 20            # 6日乖离率最负
westock screen ranking --type pos_highlow --orderby PosHist --asc  # 处于历史区间低位
westock screen ranking --type pos_volume --limit 20                # 放量（当日量/月均量）

# ── 港股行情 / 估值 ──
westock screen ranking --list --market hk                          # 只列港股可用指标
westock screen ranking --type hk_chg_m --market hk --limit 20      # 港股月涨幅榜
westock screen ranking --type hk_qt_money --limit 20               # 港股成交额榜
westock screen ranking --type hk_val_div --limit 20                # 港股高股息
westock screen ranking --type hk_val_pe --limit 20                 # 港股低 PE

# ── 两融（margin） ──
westock screen ranking --type margin_balance --limit 20            # 两融余额最多
westock screen ranking --type margin_chg_d                         # 两融日加仓榜（--asc 看日减仓榜）
westock screen ranking --type margin_in_days --min-MtInDays 5      # 两融连续扩大≥5天

# ── 资金流入（capital） ──
westock screen ranking --type cap_main_net --limit 20              # 主力净流入榜（--asc 看主力净流出榜）
westock screen ranking --type cap_main_5d                          # 主力 5 日合计净流入榜
westock screen ranking --type cap_in_days --min-MainInDays 3       # 主力连续净流入≥3天

# ── 北向活跃（north，固定 Top20，勿加 --limit） ──
westock screen ranking --type north_active_d                       # 近1周按日成交活跃股
westock screen ranking --type north_active_m                       # 近半年按月成交活跃股
westock screen ranking --type north_appear_w                       # 周上榜次数（AppearanceCnt 降序）

```
