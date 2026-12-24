---
name: verify-data-before-predict
description: Use when the agent is asked for 赛前预测, 赛中修正, 赛后复盘, 回测验证, OCR截图取数, 命中率统计, 模型运行, 赔率/伤停/历史数据分析, 股票或商品价格预测, or claims of rule/model updates that depend on data verification before producing conclusions.
---

# Verify Data Before Predict

Use this skill to gate prediction, backtest, and post-review work behind real data extraction, model execution, and reproducible validation. It applies to sports predictions, live corrections, post-match reviews, ROI/backtest optimization, OCR table extraction, stock or commodity price forecasts, and any claim that rules, files, databases, or model parameters were updated.

## 1. Classify the request and freeze the prediction target

- Identify whether the task is `赛前预测`, `赛中修正`, `赛后复盘`, `回测验证`, `命中率统计`, `模型运行`, `OCR截图取数`, `规则入库`, or financial price prediction before giving numbers.
- For football prediction tables, freeze the requested output columns before analysis: `胜平负`, `让球`, `总进球`, `半全场`, `比分`, and, when the user asks AB/C versions, keep separate `A版`, `B版`, `C版` rows or columns rather than mixing their hit rates.
- For score prediction, do not output exact `比分` probabilities until the source match list, kickoff date, and home/away order are known; `周三001` and `周四001` are different keys and must not be merged by sequence number alone.
- For financial submissions, freeze the requested file schema first; the known deposit-forecast submission requires exactly `date`, `institution`, and `pred` columns, so a script-only answer without those 3 columns generated is not a completed prediction.

## 2. Acquire and structure the source data first

- If the user provides screenshots or attachment URLs, first extract one structured table and analyze from that table; do not repeatedly hand-copy rows from images into different calculations.
- For football screenshots, preserve visible fields such as match `编号`, `对阵`, `胜平负赔率`, `让球赔率`, `大小球`, `凯利`, and final `比分`; if a screenshot only contains `让球赔率`, only analyze the `让球` dimension unless `胜平负`, `大小球`, or `比分赔率` are acquired separately.
- For bookmaker/interface data, inspect field meanings before calculating: evidence showed `num` can indicate the main handicap line, while `first` and `draw` require confirmation before treating them as opening odds or draw odds.
- For stock auction models, require the real `T日竞价主表` before using `T-1核心因子`; if the main auction table is missing, either retrain a same-mouth备用模型 or state that the model-level forecast is unavailable.

## 3. Validate completeness, alignment, and numeric口径

- Check row count and keys before prediction: football CSV/database imports must pass `字段`, `行数`, `球队映射`, and `盘口合法` checks; truncated CSV data cannot be inserted or used for prediction.
- When the user specifies sheets or time windows, extract across the named `sheet` range, then de-duplicate by match identity (`编号` + `对阵` + match date when available) before comparing to the user's claimed count.
- Post-match review must compare every prediction variant against the actual result: `A版胜负`, `B版胜负（冷门）`, `C版胜负（大球）`, `A/B/C总进球`, `A/B/C半全场`, and `A/B/C比分 + 概率` are separate scoring cells.
- For half/full-time scoring, `半全场` uses first-half result then full-time result (`平胜`, `胜平`, `平平`, etc.); do not infer it from final `比分` alone unless halftime score is provided or verified.
- For probability tables, verify that `主胜 + 平 + 客胜` is approximately 100% and that score-matrix probabilities support the listed top `比分`; if the matrix was not computed, label the scores as heuristic candidates rather than model probabilities.

## 4. Run the model or read the real model artifact

- If the user says “结合最新优化后的模型,” reuse the existing `OrganizerAgent` or model artifact when available; otherwise explicitly say the prior model artifact is not accessible instead of inventing a run.
- For football score models, distinguish `Dixon-Coles`, `双变量泊松`, `XGBoost`, and `LSTM` outputs; do not claim one model produced a table unless that model or its saved parameters actually ran or were read.
- For model inputs, pass `比赛数据`, `伤停信息`, and `博彩赔率` into the same run before claiming an enhanced比分 model; adding them only in prose does not count as model execution.
- For stock prediction, align security code type between `T日竞价主表`, `T-1核心因子`, and the real `收益表`; a code-type mismatch invalidates predicted收益核验.

## 5. Backtest, optimize, and guard against overfitting

- Before tuning for `ROI`, `命中率`, or `Top3比分命中率`, split data into training, validation, and time-out test segments; same-history grid search cannot justify “稳定达到 ROI 100%+.”
- Report sample size with every performance claim: examples in the evidence include `249场`, `275场`, `68场`, and `6场`; a 6-match post-review can explain errors but cannot prove a global model upgrade.
- Limit parameter search and report rejected boundaries; filtering leagues until only high `ROI` remain is a selection step and must be shown with original sample count, excluded leagues, and post-filter sample count.
- For football score backtests, keep metric口径 separate: `胜平负准确率`, `Top1比分`, `Top3比分命中率`, `总进球MAE`, `Brier分数`, and `ROC-AUC` measure different targets and must not be combined into one “综合命中率” without a declared formula.

## 6. Handle live correction and post-review safely

- `赛中修正` may use only visible or tool-verified live fields such as current `比分`, match `时间`, red cards, injuries, substitutions, and the frozen `赛前预测`; do not assume unseen events.
- Live correction should output direction and conditional candidates, not certain results: e.g. update `胜平负` lean and `比分候选` only under stated trigger conditions such as next goal, red card, or halftime state.
- `赛后复盘` must build a prediction-vs-actual table first; for a user-provided actual line like `2:1 1:1 1:1`, map each score to the correct `编号` before computing hit counts.
- “放冷也算” changes scoring only for the declared cold-risk field such as `B版胜负（冷门）`; it does not automatically make `A版比分`, `总进球`, or `半全场` hits.

## 7. Verify persistence before claiming入库 or updates

- Separate three states in the response: `建议规则`, `本轮上下文记忆`, and `已真实写入文件/数据库`; only the last one may be described as `已入库` or `永久生效`.
- Do not claim `文件已写入`, `数据库已更新`, `规则已入库`, `模型参数已保存`, or `回测已完成` unless a tool call actually wrote or read back the artifact and confirmed the expected path or table.
- For football rule updates, do not turn descriptive findings such as `TOP/价值统计`, `低赔率`, or `凯利最低方向` into hard rules until trigger conditions, disable conditions, applicable league/sample, and conflict matrix are validated.
- For generated deliverables, verify concrete outputs: a deposit forecast must read back `date/institution/pred`; a football backtest report must include the match table, metrics, and versioned parameter file if those are claimed.

## 8. Deliver bounded conclusions

- Final output must name data sources, extraction status, model/rule version, key inputs, abnormal or missing fields, uncertainty, and risk limits before listing predictions or optimization conclusions.
- For sports and financial domains, phrase conclusions as probabilistic analysis, not guaranteed betting or investment outcomes; avoid deterministic hourly copper prices, exact score promises, or guaranteed `ROI`.
- If required data are missing, downgrade the deliverable: provide a checklist of missing `赛程`, `赔率`, `伤停`, `历史战绩`, `实时比分`, `最终比分`, `T日竞价主表`, or `收益表` rather than filling gaps from memory.
- When using summary tables or prior reports for cross-checking, treat detailed source rows as the calculation authority; if the detailed rows and a summary disagree, report the difference instead of silently adopting the summary.

## Minimal response pattern

For a prediction request, answer in this order:

1. Data readiness: list acquired sources and missing fields (`赛程`, `赔率`, `伤停`, `历史数据`, `T日竞价主表`, etc.).
2. Structured table: show the normalized rows or state why OCR/table extraction failed.
3. Validation: row count, key alignment, duplicate check, probability or收益口径 check.
4. Model/backtest: model artifact or command actually used, metrics with sample sizes.
5. Bounded conclusion: probabilities/ranges, trigger conditions, and risks.

Example: If asked “今天三场预测，AB两版，3个比分2个进球数2个半全场,” first build rows keyed by `编号` and `对阵`; output `A版胜负`, `B版胜负`, `A/B总进球`, `A/B半全场`, and `A/B比分+概率`; after results arrive, score each column separately and only then summarize hit rate.
