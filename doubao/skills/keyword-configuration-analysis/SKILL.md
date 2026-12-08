---
name: keyword-configuration-analysis
description: Use when the user asks for keyword configuration, keyword screening, ad diagnosis, bidding suggestions, spreadsheet analysis of keyword performance, keyword-list updates, Search Term optimization, negative keywords, or campaign keyword analysis from lists, configs, Excel/CSV sheets, screenshots, or reports.
---

# Keyword Configuration Analysis

Turn keyword lists, ad reports, backend configs, or spreadsheet data into executable keyword updates, Search Term drafts, campaign layers, negative-word lists, or performance conclusions.

## Workflow

### 1. Establish the necessary scope and deliverable

- Use the platform/site, product, purpose, analysis window, source, format, and read-only/editing scope already supplied. Ask only for missing information that would change the requested decision; give useful conditional guidance when exact data is unavailable. General explanations do not require a full intake or a report upload.
- For a quick question, lead with the decision and its main conditions. For a short beginner explanation, cover the starting action, when to review, and what to exclude in a few short paragraphs or bullets. Keep the workflow and checks internal; do not narrate Skill loading or add an unsolicited full audit.
- For 小红书聚光, honor the named module and dates; do not mix `聚光数据汇总` with `聚光定向消耗` when targeting data is excluded. If `cpuv` is the main KPI, prioritize lower valid `cpuv`; use other metrics as diagnostics.
- For Amazon, distinguish backend `Search Term` from advertising search-term reports and from title/bullets/description. Use the requested site, language, product specifications, and campaign purpose; do not transfer one product's exclusions to another.

### 2. Read structure and locate the authoritative fields

- Inspect workbook sheets, screenshots, table headers, config variables, and keyword arrays before extracting or editing. If a workbook appears empty despite supplied data, inspect worksheet rows/XML or reset reader dimensions before declaring data absent.
- 聚光 delivery fields may include `搜索主题`, `消费`, `展现量`, `点击量`, `ctr`, `cpc`, `cpm`, `进店uv`, `转化率`, `cpuv`, and `小红星任务期阅读UV`. Planning fields may include `关键词`, `推荐理由`, `竞争指数`, `月搜索指数`, and `市场出价`; join planning and actual delivery by exact keyword, and disclose any normalization used.
- Read product/specification sources and keyword candidates together. For Search Term screening, compare candidates against all supplied front-end fields: `标题`, `商品亮点`, `五点说明`, and `产品描述`.
- For config changes, locate the requested list and its callers. A request to replace one topic list does not authorize changes to sibling lists or collection logic.

### 3. Clean keywords and metrics with explicit formulas

- Normalize text, currency, percentages, and invalid values without changing keyword meaning. Preserve raw values for reconciliation; missing data is not zero. With approximate/range inputs, label derived metrics as estimates; do not infer exact bounds from approximate spend or assume positive UV from an upper bound alone.
- 聚光 `CTR = 点击量 / 展现量`, `CPC = 消费 / 点击量`, `进店转化率 = 进店uv / 点击量`, and `CPUV = 消费 / 进店uv` (lower is better). These are visit metrics; do not call them order conversion or infer purchase intent without order data.
- For a zero denominator, mark the relevant metric undefined/zero-denominator, not zero or an infinity to rank. Do not drop the row's spend from overall costs. If the source shows `#DIV/0!`, check the denominator before attributing the error to zero.
- Rank only rows with valid comparable CPUV. Overall CPUV uses all spend and all UV in the requested scope, including zero-UV spend; a valid-row subset is a separate diagnostic, not a substitute. Use `sum(消费) / sum(进店uv)`, never the average of row-level CPUV. Exclude summary rows from detail sums, then reconcile to the source total; total UV zero means overall CPUV is undefined.
- Actual-to-planning CPC ratio is actual `cpc / 市场出价`, not `cpuv / 市场出价`. Observed CPC is not the configured bid: describe a bid change as a test unless the current bid and constraints are known.

### 4. Filter by relevance, language, and campaign intent

- Separate core, expansion, competitor-test, negative, and excluded terms by product fit and intent before volume or price. A competitor term is not a core brand term, but is neither automatically retained nor automatically excluded.
- For a retain/pause decision, compare observed costs with the user's objective, acceptable cost, alternatives, and available downstream outcomes. A small sample limits certainty; it does not require further spending. Distinguish a spend cap from a net-loss limit: loss depends on its agreed definition and attributable returns, not spend alone. Missing order/attribution records do not establish zero returns. Pause for a breached spend cap, supported loss/efficiency criteria, or better budget alternatives; if loss is unknown, make any no-return assumption explicit rather than claiming a confirmed overrun. Continue only with a plausible test, affordable cap, review point, and exit condition. If those inputs are missing, give conditional paths instead of inventing thresholds.
- Do not label a fixed UV/click count or elapsed time as universally sufficient or statistically significant. Any suggested budget/time/sample target is an adjustable operating proposal with a stated basis, not a platform rule or proof.
- Diagnose causes as hypotheses: visit rate alone cannot prove a landing-page fault, low impressions alone cannot prove low search demand, and competitor searches do not guarantee worse conversion. Use matched comparisons or further evidence before assigning a cause.
- Language alone does not make an advertising search term irrelevant. Assess its meaning, product fit, customer market, and results. Respect explicit language restrictions, but do not invent one from the marketplace name. Likewise, verify dimensions and use cases before negating a product category that may fit.
- For backend Search Terms, “not present in front-end copy” is only a novelty check. Admit a new term to the final list only when supported by product attributes, intended use/positioning, or relevant search evidence. Seasonal, gift, style, and broad scene terms with weak evidence belong in optional candidates with conditions, not the ready-to-paste list; neither approve nor reject them merely because of the calendar. Do not add terms to fill unused space.

### 5. Layer outputs and actions by match type or use case

- Deliver the layers the task needs: add/keep/remove, exact/phrase/broad, positive/negative, or core/long-tail/test. For planning-vs-actual analysis, separate intersection, planning-only opportunities, and actual-only terms.
- For Amazon Sponsored Products negatives, distinguish `否定词组` (blocks the phrase and its applicable close variations in longer queries) from `否定精准` (the specific query and applicable close variations). Use phrase negatives only when the entire phrase intent is unsuitable; prefer exact for a particular inefficient query when related longer queries may still work. Check supported behavior if using another ad product.
- Clearly irrelevant or incompatible searches can be excluded at launch. Evaluate relevant but inefficient searches after allowing for attribution delay and considering spend, orders, target CPA/ACOS, margin, and test budget. Depending on evidence, lower bids, isolate, pause, or negate the specific search; “relevant” does not mean “never negate,” and zero orders after a few clicks alone is not decisive. Separate negative product/ASIN targets from keyword negatives when applicable.
- If separating brand traffic between automatic and manual campaigns, describe it as routing and budget/reporting control; do not claim that same-account overlap itself proves self-bidding inflation. Check that the receiving campaign can serve the intended traffic before excluding it elsewhere.
- For account adjustments, give one row per keyword with relevant source metrics, action, and reason; mark proposed bid/budget changes as tests. Do not promise rank, efficiency, or sales, or invent product differentiators. A short question need not generate an account table or file.

### 6. Edit configs or generate usable artifacts

- Use precise replacement and touch only the requested list/field. “Only retain these items” means replace the old membership, not merge related old terms. Preserve the requested wording/order unless a normalization is needed and explained.
- For config updates, compare the complete final target list with the requested list and verify sibling contents and unrelated logic are unchanged; unchanged counts alone do not prove preservation. Validate syntax with available tools when editing executable configs. Do not imply historical records were reclassified without actual backfill.
- For campaign configuration, keep match type, currency, and proposed bidding handling alongside each keyword. Export a table/list when requested or useful for execution; include statuses such as `新增`, `保留`, `暂停`, `否定`, `测试`, or `待验证` as appropriate.
- For Search Term screening, cover every candidate with its decision/reason and identify only the useful new component of partial duplicates. Normalize case, punctuation/hyphenation, and ordinary singular/plural forms for comparison; do not equate every derived word with a front-end word or claim actual indexing without evidence. Explain uncertain variants as such.
- Give the final Search Term line separately, lowercase and space-separated without commentary inside the copyable line, with no duplicate tokens or misleading attributes. Follow the target field's current rules and limit when available; if reporting a length, calculate it on the exact final string and label the counting method (for example UTF-8 bytes including spaces). Do not call that the platform's count unless its counting convention is verified. Files are optional unless requested; do not create duplicate deliverables merely to demonstrate process.

### 7. Validate quantities, conflicts, and claim boundaries

- Recompute totals, derived metrics, and any action-group summary used in the answer. Compare figures at the source's displayed precision and explain material discrepancies instead of claiming exact agreement by inspection.
- Before saying “highest,” “lowest,” “second,” or giving shares, compare the entire relevant column in the stated scope, handle undefined values and ties, and distinguish rounded ties from differences in raw ratios. The final table and prose must agree.
- Check positive/negative conflicts at their actual match scope: an explicit exclusion should not remain active unless separately intended. For Search Terms, ensure the final line includes only approved terms, not optional/conditional candidates. State the reason for exclusions without claiming unobserved ranking or conversion effects.
- Summarize only decision-relevant uncertainty. Keep observations, causal hypotheses, and proposed tests distinct. Missing metrics, search volume, CPC, ACOS, ROAS, SOC/SOV, or conversion data must remain missing, not invented.

## Boundaries and prohibitions

- Stay within the user's module, date range, product, target list, and requested depth. Do not delay general guidance for irrelevant intake questions or expand a quick answer into a full workflow.
- Prefer row-level data when available; use pre-aggregated totals to reconcile, not override unexplained detail differences. Missing required fields limit the specific calculation, not every other useful part of the task.
- Do not convert a case example, provisional operating threshold, or language preference into a universal exclusion or mandatory spend. Preserve zero-denominator treatment and the distinction between visit and order outcomes.
- Do not modify sibling keyword groups, schedules, document IDs, or unrelated script logic. Do not claim executed edits, verification, indexing, or backfill that did not occur.
