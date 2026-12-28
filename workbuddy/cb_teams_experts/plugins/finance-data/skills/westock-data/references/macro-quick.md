# 宏观经济数据查询速查（`westock macro`）

覆盖中国宏观（GDP/CPI/PPI/PMI/货币/财政/国债收益率/风险溢价）+ 美/港/日/欧主题宏观日历 + 36 个地区海外预期日历。

> ⚠️ **铁律**：宏观指标短名**严禁凭自然语言猜测**；不确定短名或查询模式（`--year` vs `--date`）时，先跑 `westock macro list --region <cn|us|hk|jp|eu|global>` 查看。全量 140+ 短名释义与 CPI 拼音缩写见同目录 `macro-fields.md`。

---

## 一、三类标准调用语法

```bash
# 1. 先查指标目录与查询模式（year 或 date）
westock macro list --region cn                                         # 支持 cn / us / hk / jp / eu / global

# 2. 查指标数据（短名支持英文逗号批量）
westock macro indicator cn_core --date 2026-11-11                      # mode=date 指标传 --date YYYY-MM-DD（通常传今天）
westock macro indicator cn_gdp,cn_cpi_ppi,cn_pmi --year 2025           # mode=year 指标传 --year YYYY
westock macro indicator cn_pmi --start 2023 --end 2025                 # 跨年趋势传 --start YYYY --end YYYY
westock macro indicator --region us --date 2026-11-11 --limit 5        # 不传短名 + --region 一键拉该地区全套最新数据

# 3. 查海外预期日历（36 个国家/地区 ISO3 代码）
westock macro expect list                                              # 列出 chn / usa / jpn / deu 等 36 个地区码
westock macro expect --area usa --year 2026
```

---

## 二、最高频指标短名与模式对照（免 `list` 直查）

| 地区与查询模式 | 高频短名与含义 |
| --- | --- |
| **中国 · 按日期**（`--date YYYY-MM-DD`，必传） | `cn_core`（一键拉 GDP/CPI/PPI/PMI/社融/M2 等 7 大核心指标，勿拆单条拼凑）、`cn_lpr`（LPR 报价）、`cn_caixin_pmi`（财新 PMI）、`cn_term_spread`（国债期限利差）、`cn_premium_value`（股债性价比/风险溢价 10 年分位）、`cn_premium_curve`（溢价率曲线）、`cn_calendar_future`（未来宏观日历） |
| **中国 · 按年份**（`--year YYYY` 或 `--start/--end`） | `cn_gdp`（GDP 不变价当期同比，单序列）、`cn_cpi_ppi`（CPI 当期值指数（上年同月=100），单序列；不含 PPI）、`cn_pmi`（官方制造业 PMI 当期值，单序列）、`cn_fundquantity`（M2）/ `cn_mlf`（逆回购利率）、`cn_fiscal`（财政收支差额）、`cn_yield_curve`（国债到期利率，长表 `name`/`date`/`value`/`unit`） |
| **美/港/日/欧 · 全部按日期**（`--date YYYY-MM-DD`） | 美股：`us_inflation`（美国 CPI 同比）、`us_employment`（美国失业率）、`us_monetary`（美国联邦基金利率）；港股：`hk_eco_growth`、`hk_gdp_q`；日本：`jp_inflation`；欧元区：`eu_monetary`。（或直接 `--region us\|hk\|jp\|eu --date <今天>` 一键拉取） |

- **常见无结果原因预防**：把 `--year` 传给 `mode=date` 的指标（如 `cn_core`、`us_inflation`）会返回空 `[]`；不确定一律先 `westock macro list --region <地区>` 确认 mode。
