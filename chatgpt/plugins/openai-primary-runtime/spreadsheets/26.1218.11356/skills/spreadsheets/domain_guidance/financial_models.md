# Finance Guidance

Use for financial planning, reporting, operating models and valuation. Use the [main skill](../SKILL.md) for structure and verification, the [formula guide](../formula_guidelines.md) for calculations and the [style guide](../style_guidelines.md) for general formatting.

## Financial Basis and Sources

Preserve reference drivers and schedules. Keep scope, accounting basis, inclusions/exclusions, periods, currency, scale and signs consistent. Distinguish revenue from collections, payroll expense from cash paid, capex from depreciation, and earnings from cash flow. Explain material differences and estimates; do not imply FX conversion or round stored values for display.

Follow [Citation Requirements](../SKILL.md#citation-requirements). Reconcile source controls before combining extracts or comparing versions. Use concise period/unit labels; do not add a redundant Units column.

When the brief asks for the latest public figures, confirm the latest reported quarter on a dated issuer earnings release or filing detail page. If a filings index opens as one line, retrieve and parse its recent entries or open the issuer’s dated results page directly. For an as-of brief, use only information published by that date.

When refreshing actuals, use the latest source file for the periods it covers. Match records by business key and period so each actual counts once. Keep earlier periods outside the file’s coverage. If the new file revises a previously reported number, use the new value in the workbook and flag the change only in chat. Name the period and measure and give the old and new values.

Sum nonoverlapping components with the same period, units and scope in each actual and forecast column. For example, total the reported product lines to revenue and check the difference against the company's consolidated sales. For free cash flow, use the components in the reported definition. For each period, sum the displayed detail rows with `=SUM(H9:H13)`. When only a reported total exists, link to it. Flag known gaps in the source data or reconciliation. Distinguish a partial sum from a complete result. Follow the [required input rules](../formula_guidelines.md#required-model-inputs) for affected outputs.

## Periods, Assumptions and Scenarios

Use the source fiscal calendar, cutoff, horizon and grain. For days-based working capital, divide period sales or purchases by the days from the previous period end to the current one. Follow the source convention, including fiscal weeks or a specified day-count basis. Check leap February when the forecast uses calendar months. Identify actuals and forecasts with their own headings or a visible divider. For a forecast that can change by period, keep each period’s driver editable even when every month starts at the same rate. Change one month and confirm its column picks it up. Keep inputs and commentary tied to absolute dates as horizons advance. Align actual and forecast periods on Assumptions and the operating schedules, with a visible divider at the first forecast period.

Test a cash floor through its stated deadline. Use only periods inside the hurdle, including the cutoff itself. A later missing input cannot change an earlier decision. One supported breach settles a NO-GO even if later cash is unknown. A GO needs supported cash for the entire hurdle. Report the full funding amount only when you can determine it. Otherwise show a known shortfall as “at least” that amount. Show the date of minimum cash alongside its value. If cash stays positive throughout the forecast, show runway as at least the length of the supported horizon.

Read the entire numeric cutoff and verify units before testing cash coverage. For text with units, validate the entire unit label as well as the number. Test the same number with a different unit. Convert only with an explicit rule. Reject a blank, malformed or nonpositive duration. A cutoff beyond the forecast cannot support approval. A missing cutoff or empty window cannot establish a pass. Check opening cash and the selected inputs needed through the cutoff at their original cells. Let `HurdleInputsComplete` be the upstream coverage status and `ConfirmedBreach` identify a breach in a period supported by the source. The decision is `=IF(ConfirmedBreach,"NO-GO",IF(HurdleInputsComplete,"GO","Input needed"))`. Keep cash formulas direct. Mark incomplete periods provisional above the schedule and withhold unsupported cash and funding headlines. When coverage is incomplete, disclose any confirmed funding shortfall as “at least” that amount. Test a missing driver after the cutoff, a missing driver inside it and a confirmed earlier breach.

With monthly pay and no proration, $60,000 actual salary / 10 paid FTE implies $6,000/FTE. Forecast Base/Downside pay of $6,300/$6,000 with 11 paid FTE gives $69,300/$66,000; actual salary stays $60,000. Missing pay or zero FTE cannot establish an implied rate.

For a rolling forecast, anchor the first forecast period to the latest complete actual. Label the forecast baseline and show each one-time adjustment once in the reconciliation. Test one new close. Confirm both the first forecast label and its opening figures advance, while a partial close leaves the prior cutoff in place. Store dated inputs, one-time adjustments and sign-offs with the original date and, where needed, the case. Look them up by those keys. A moving forecast header above an editable cell will relabel its contents at the next close. Roll the close on a copy and check that an adjustment stays in its original month and a prior review still belongs to the period it covered. Distinguish one-time adjustments from changes to the future run rate.

For comparisons that retain each case’s last result, follow [the formula guide](../formula_guidelines.md#circular-references-and-iterative-calculation).

Use one forecast model for all cases. Follow [editable finance cases](../formula_guidelines.md#editable-finance-cases) for the selector, active driver rows and checks on selected raw inputs. Keep those driver checks on Assumptions. Check each required driver once where it is selected. The Build reads the active driver directly and calculates with that value. A result or decision uses only the source checks it depends on.

Trace each material case driver to the line it changes. For example, bookings growth changes new bookings, collection timing changes cash receipts, and planned hires change payroll through paid FTE × loaded pay. Keep shared assumptions in one cell. Link each checked case driver once onto the operating schedule and use that local cell in the calculation. For example, with known sales for the comparable prior period in E8 and a valid growth rate in F9, use `=E8*(1+F9)` in F8. Use the same operating schedules and decision hurdle across cases. Keep history fixed. If a cost or timing assumption changes the funding call, show which assumption changed.

For optional monthly overrides, resolve the amount on the row where the owner enters it. With a numeric-or-blank override in G9 and a checked case default in F9, `=IF(G9="",F9,G9)` inherits on blank and keeps a zero. If imported overrides may contain text, flag invalid entries on that row. The forecast looks up the resolved amount once by month and case. Trace one exported active rate and one override. If the formula looks up the same value to test and return it, simplify it at the input.

Keep the driver check on Assumptions as narrow as the result it supports. For a decision requiring the full forecast, the figures, headline and recommendation must agree about missing inputs. Do not add a new readiness formula to each result. Independent periods and outputs can still calculate.

## Operating Schedules and Reporting

When rolling a monthly model into annual Statements, put linked monthly detail and annual totals on the same rows, with months in the same columns as the build. Group and collapse a numeric fiscal-year helper above the dates. Use each annual column’s year as the `SUMIFS` criterion for flows. Flag a missing required month on Actuals or Assumptions and keep the annual totals live. Label partial totals and use that status for decisions requiring the full year. Use year-end balances for stocks and the annual numerator and denominator for margins. For a blended year, combine actual and forecast periods before calculating growth. Check the fiscal year-end and the first month of the next year.

- For an operating forecast, start with the first useful revenue breakdown the company reports. Show the actual mix on the summary. Where the data supports component drivers, forecast those lines and sum them to statement sales. Otherwise forecast at the supported level and explain why. When an earnings brief calls for analyst assumptions, put the editable estimate beside the company outlook and explain the difference. For volume and price or customer builds, preserve mix, recognition timing, additions and losses. Use a timing assumption for average billable volume.
- Payroll: distinguish headcount, FTE and paid FTE. Use hire/exit dates and supported proration; convert annual pay but do not divide monthly pay by 12 again. Keep commission and employer-cost bases explicit; do not invent load rates or round away fractional FTE.
- Opex: distinguish units × rate, fixed fees and one-time adjustments. Seats need not equal headcount.
- Capital/D&A: use cost, residual value, in-service date, useful life and opening assets' remaining depreciation. Preserve partial periods and disposals; reconcile gross assets, accumulated depreciation and net assets. Bridge cash capex to additions and add back noncash D&A where appropriate.
- Statements: roll retained earnings using source accounting. Keep working capital, principal, interest and equity distinct; tie cash-flow ending cash to balance-sheet cash. Show needed debt/share schedules; never force a tie with unexplained plugs. Quantify a material unclassified historical inflow beside the funding decision. Show assumed annual hires beside their cash cost at the decision. Show material repurchases and their cash cost beside forecast cash.
- Working capital: compare actual and forecast days on the same trailing or annualized sales or cost basis. If reported days differ from the implied ratio, identify which figure drives the forecast.
- Variances: compare matching periods and bases; show material monetary variance as amount and percent. Label expense over/under-budget and favorable/unfavorable direction. Missing/zero denominators are unavailable, not 0%. Reconcile driver bridges and align commentary to the selected period and case. When a reporting definition changes, [build and test the adjustment on the chosen basis](../formula_guidelines.md#comparing-amounts-reported-on-different-bases).

## Valuation and Returns

Use the requested method/date; comps or LBO does not imply DCF. Keep metric periods, net debt and share counts consistent. A DCF shows operating drivers, taxes, D&A, capex, working-capital changes, unlevered cash flow, discounting, terminal value and the applicable enterprise-to-equity bridge. State terminal-value method and discount timing; label missing inputs.

IRR/XIRR requires valid cash-flow signs and timing; do not silently substitute another return.

When a DCF uses editable WACC and perpetual growth and the brief leaves room for a range, show how value per share changes across the two inputs for the selected operating case. Show the headline value near the top with the editable rates and sensitivity grid in the same view. Highlight the cell at the intersection of the selected rates. Honor an explicit single-value brief or fixed template.

## Actuals against guidance

For “Actuals vs Guide” or “Actuals vs Plan,” link the numbers and the short verdict to the summary. Check the actual and the inputs behind the benchmark at their source. If a required value is missing, leave the comparison blank and show “Input needed” in the verdict. Keep a real zero. For a range, test both endpoints, a value just outside each and one missing source. Both endpoints are within range. Use the signed difference for a comparison to the midpoint.

Show an editable assumption beside a plain label like “Selected collection days.” Keep management’s published guidance and the analyst’s dated interpretation as written when the reader changes scenarios.

## Data Tables

### Sensitivity (What-If) Analysis

When you include a two-input sensitivity in an Excel financial model, make it a native What-If Data Table. Put the table on the sheet that owns the input cells driving the live result. For example, B2 and B3 link to editable baselines in J2 and J3. The model reads B2 and B3. The axis labels read J2 and J3. Link the corner to the model output and call `sheet.dataTables.add("E4:H7", {rowInput: "B2", columnInput: "B3"})` for a 3-by-3 grid. See `references/data-tables.spec.md` next to the installed Quick Start for the data table API.

After full recalculation in Excel, compare the center and an off-center value with separate runs at the displayed inputs. Restore the opening inputs and refresh the table once before delivery. In the saved file, check that the headline and the grid at those inputs both match the verified model result. Keep the native table in an XLSX delivery. If a reviewer preview calculates the table differently, verify in Excel. Use direct formulas when the user requests them or the intended delivery application requires them.

### Self-referencing IFs (Sticky IFs)

For a comparison of current cases, calculate each case from its own inputs using the same forecast logic. Editing a shared assumption must update both columns even if the reader leaves the selector on Base. Reserve a self-referencing `IF` for an explicitly requested last-run snapshot on an Output or Summary tab. Capture only the relevant output metrics. Label each snapshot with its case and refresh status. Enable iterative calculation. For example, put the Base and Downside case IDs (1 and 2) in F5 and G5. In F6 enter `=IF(Assumptions!$D$5=F$5,Build!$F$24,F6)` and copy it to G6. When the selector is 1, F6 takes EBITDA from the build and G6 holds its last value. Selecting 2 reverses their roles. Keep the build independent of the captured results.

For explicitly requested snapshots, confirm the delivery engine supports iterative calculation and saving captured values. For live Sheets, get authorization before changing shared inputs. Select and fully recalculate each displayed case with the final inputs and formulas. While each case is active, check its captured outputs against the live model. Restore the intended opening case, recalculate and save. Reopen the deliverable in the intended spreadsheet application and confirm that every case still shows its verified results. Repeat these checks if inputs or formulas change again before delivery.

## Finance Presentation

Write titles, tab names, labels and commentary in plain business language. Name the main forecast tab `Forecast`. Use `Operating Model` when the tab brings several operating drivers together, such as sales, margins and working capital. Match the tab name in the worksheet header. Give supporting schedules specific names such as `Debt Schedule` or `Depreciation`. Follow any tab names specified by the user or their template.

Retain the issuer’s segment or platform definitions beside the data. In commentary, use whole numbers or one decimal unless finer precision changes the decision. Calculate percentages before rounding. Do not use `movement`, `backbone`, `pressure point`, `pain point`, `pressure test`, `proof point` or `durable`, including plural and grammatical variants, in authored Finance text. Name the specific result, driver, variance, assumption or risk instead of substituting another vague or dramatic phrase. Preserve and attribute necessary source-defined labels and exact required quotations.

In working model areas, numeric editable inputs are blue, same-sheet formulas black, cross-sheet links green and external-file links red. On output views such as Summary, Exec Summary, Dashboard or Overview, results use black or dark brand text, including linked numbers. Preserve header contrast, editable-control cues and meaningful warning/status colors. Show the linked selected-case name in green, including on outputs; this exception does not turn output result rows green. Apply these conventions by section when working calculations and outputs share a tab; do not impose Finance formula colors on non-Finance operational trackers.

Use accounting formats: parenthesized negatives, dash zeros for ordinary amounts, one decimal for percentages, two for per-share prices, and enough precision for fractional FTE/scaled amounts. Currency symbols belong on main/first monetary rows, totals and ending balances across periods, not counts or rates. Keep numeric metric rows numeric: show a runway in months or `n.a.`, with explanations such as cash generation in a separate note. Avoid double-scaling. Italicize supporting percentage and ratio labels and values. Right-align `n.a.` and similar text in numeric result columns. On supporting input-check rows, left-align the row label. Italicize the label and each period’s check result, and right-align the results under the inputs they check. Follow an explicitly supplied template.

| Preset | Excel number format |
| --- | --- |
| Number | `_(* #,##0_);_(* (#,##0);_(* "-"_);_(@_)` |
| Dollar | `_("$"_* #,##0_);_("$"_* (#,##0);_(* "-"_);_(@_)` |
| Percentage input | `_(* 0.0%_);_(* (0.0%);_(* "-"_);_(@_)` |
| Calculated percentage | `_(* 0.0%_);_(* (0.0%);_(* 0.0%_);_(@_)` |

For calculated rates, show a numeric zero as `0.0%` and an undefined rate as the text `n.a.`. Keep the existing `0.00` zero display on reconciliation differences. Check positive, negative and zero values after export. Use uppercase M for millions in text, charts and scaled formats. State a shared scale once in the header.

For financial period headers, use these compact defaults unless user, locale or reference/template conventions specify otherwise. Full dates follow the main skill's locale-appropriate short-date rule.

| Period | Display format | Example |
| --- | --- | --- |
| Week start | Use the first business day’s date | `Week of Jul-13A` |
| Month | Use a real date with `mmm-yy"A"` or `mmm-yy"E"` | `Jul-26A`, `Aug-26E` |
| Fiscal quarter | Label the quarter even when the underlying value is a quarter-end date | `Q1:26A`, `Q2:26E` |
| Fiscal year | Label the full fiscal year in an annual column | `FY:25A`, `FY:26E` |
| Calendar year | Keep a date or numeric year as stored and add the status in its display format | `2025A`, `2026E` |

In a financial model, append `A` to reported periods and `E` to estimated periods by default. A full year that combines actuals and estimates is still `E`. Give that active year’s annual header a distinct fill from the workbook palette (pale blue `#DDEBF7` by default). Fully reported and wholly estimated years use the normal header fill. Base the label and fill on the reporting cutoff so they update as periods close. Use the same labels for the same period across tabs, tables and chart axes. Follow the source fiscal calendar and keep the underlying dates for calculations.

Use the shared [gutter and elevator layout](../style_guidelines.md#gutters) for model schedules. For example, in a two-gutter build, mark `Revenue` in both A and B and its `Pricing` and `Volume` subsections in A only.

## Finance Audit and Verification

Reconcile financial schedules and bridges. For nonnegative flows, annual assumptions cannot imply a negative remainder after actuals. Follow [Checks and Audit](../SKILL.md#checks-and-audit). Show differences to two decimals, including `0.00`. Passing differences use neutral text even when cross-sheet formulas would normally be green. Use conditional light-red fill and bold red text above an absolute tolerance appropriate to the unit. Missing or untested checks are unavailable, not zero/PASS. Name failed reconciliations and source cells.
