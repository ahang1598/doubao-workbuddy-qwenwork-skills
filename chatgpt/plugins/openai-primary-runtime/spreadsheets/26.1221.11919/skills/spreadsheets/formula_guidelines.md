# Formula guidelines

Write the calculation a reviewer would use by hand. Use a direct reference to bring in a value and the simplest formula for the math. See [Choosing Formulas and Excel Tools](#choosing-formulas-and-excel-tools) for supported functions and restrictions. During a narrow edit, apply these rules to new or changed formulas and their affected dependencies. Preserve unrelated formulas, supplied layouts and required template behavior.

## Formula Construction

- Link Assumptions and Actuals into the Build and the Build into the Output. To carry one amount, use `=Build!F20`. This also applies to a repeated driver, a target beside calculated results and a total with only one source amount. A direct link carries a valid zero or a source error. If an input needs a status check, show it beside that input.
- When a business rule selects an amount, use the direct reference in that branch. Keep validation separate from value retrieval. See [calculated percentages](#calculated-percentages) for division by zero.
- Use the simplest formula that expresses the whole rule. If several conditions all mean “Hold,” group them in one `IF(OR(...),"Hold","Ready")`. A short nested `IF` is often clearer when the first matching condition decides which of several outcomes to show. Reuse an existing check when it covers the same cases. Confirm blanks, valid zeros and exceptions before removing a condition.
- Keep raw data, editable drivers, mappings and business rules in labeled cells or tables. Mathematical and index constants can stay in formulas. Keep calculated values live.
- A fixed cutoff stated in the task can stay in the formula when the result label states the rule. Label `=COUNTIFS(E8:E106,">1000")` as `Invoices over $1,000`. Put an adjustable cutoff or a shared business assumption in one labeled cell.
- Show the meaningful intermediate result where the business calculation belongs. A capacity build can show work minutes, available minutes and people needed. Use the same formulas across comparable periods while keeping genuine differences for actuals, forecasts, rounding and one-off adjustments. [Build structure and formula flow](SKILL.md#build-structure-and-formula-flow)
- Calculate a shared result once when its inputs, period, units, rounding and override policy all match. Keep independent reconciliations independent. Checks/Audit can observe a build, but no business result or output gate can depend on the checks tab. For an ordinary subtotal or total, use `=SUM(H9:H13)` over the displayed detail rows. For forecast growth use `=G9*(1+H10)` and for a difference use `=I9-I13`. These same-sheet calculations use black font in a financial model. Skip routine count or status gates around them. A count belongs in a business rule that requires a specific number of observations, or in a separate source check. Test for a negative result only if the business rule calls for it. [Checks and audit](SKILL.md#checks-and-audit)

## Calculated percentages

Use direct division when the denominator is known to be nonzero. With gross profit in F18 and positive revenue in F12, gross margin is `=F18/F12`. For a possible zero denominator, see example F8. Check missing inputs at the source. A missing numerator cannot establish a zero rate.

Right-align the result column. Undefined rates display the text `n.a.`. Valid zeros stay numeric. Test a missing period, a zero denominator, unchanged positive values (0% growth), and a current zero with a positive prior value (−100% growth). A zero numerator over a positive denominator gives a 0% margin or share.

Calculate a combined rate from its underlying amounts over the same periods. For example, with complete monthly data and positive annual revenue, gross margin for the year is `=SUM(MonthlyGrossProfit)/SUM(MonthlyRevenue)`. Check period coverage once at the source. Label the cutoff for a partial period.

## Required model inputs

Trace each estimate back to its required original cells, including published guidance, supplied defaults and cutoffs. Link to the source. Check each original once for presence, units and bounds. A link can turn a blank into zero. An adjustment needs both the source and the adjustment. An override replaces the default only when entered. An absent range width leaves a supported midpoint available.

Keep ordinary links, products and subtotals direct, such as `=H8*H9` and `=SUM(H10:H14)`. Reuse that status where each distinct estimate or bound first appears. Link directly to that result everywhere else. For example, sales of 200 at a 30% margin less 40 in expenses imply 20 in profit. A true 0% gives −40. A missing source margin leaves both the original and adjusted profit unavailable, even with a valid adjustment. Show sales as usual. Mark incomplete periods provisional above the schedule. Withhold unsupported estimates even on detail tabs.

Under the [verification rules](SKILL.md#verification-rules), test the original sourced driver first, even if it looks fixed. Clear it while leaving assumptions valid. Recalculate and confirm every affected estimate, bound and headline is unavailable. Try a permitted zero and an out-of-range value, then restore. Repeat separately for a required adjustment with the source intact. Check the independent result. Record the input and output cell addresses and observed values in the authoring checks. Fix and retest if a blank gives the same estimate as zero, or changing an active input fails to change a result that depends on it. Remove repeated checks on ordinary math.

## Comparing amounts reported on different bases

Show the original cost, signed adjustment, comparable cost, dollar change and growth. With reported cost in C8 and the signed adjustment in C9, comparable cost in C10 is `=SUM(C8:C9)`. With prior cost in D8, the change in C11 is `=C10-D8` and growth is `=C11/D8` for a nonzero prior cost. If prior cost can be zero, apply F8. When another tab displays one of these amounts, link directly to it.

Test each raw cost and adjustment under the [verification rules](SKILL.md#verification-rules). For example, with prior cost of 100, current cost of 120 and an adjustment of −10, the comparable cost is 110, the change is 10 and growth is 10%. A zero adjustment gives 120, 20 and 20%. A zero prior cost gives a change of 110 and growth of `n.a.`. Flag any known gaps beside the source data.

## Editable finance cases

Keep one editable case selector on the Cover or main Output tab. Keep the supplied case names and order. Link the selection to Assumptions. If it displays a name, put the numeric case helper in the cell immediately to the right of the linked name on Assumptions. Calculate the 1-based index there once. Keep the Active Selection row above the case inputs for each driver, using one column for a constant and matching period columns for changing inputs. The active cell contains only a plain `CHOOSE` or `OFFSET` with direct references. With the linked name in C5, the index in D5 and Base, Downside and Upside values in H11:H13, H10 is `=CHOOSE($D$5,H11,H12,H13)` or `=OFFSET(H11,$D$5-1,0)`. Fill across only if the inputs vary by period. For a constant each period links to the same active cell, e.g. `=Assumptions!$H$10`. One forecast schedule reads those active values for every case.

Keep `=Source!C5` as a direct link. On Assumptions, check the selected case’s original input in a separate status cell. Testing a linked value can miss a blank. For a fixed driver, one check serves the whole forecast. For a changing driver, check each distinct input once. An inactive blank leaves the selected case usable. If an override is supplied, check the value in use (F9). Keep checks out of the case links, active selection and schedule math. See [Finance case guidance](domain_guidance/financial_models.md#periods-assumptions-and-scenarios).

## Anchoring

Fix only the part of a reference that should stay in place when copied.

| Reference | Fixed part | Use |
| --- | --- | --- |
| `C8` | Neither | An input moves with its calculation. |
| `C$7` | Row 7 | Read the period from the shared header as the formula fills across or down. |
| `$B8` | Column B | Read a row's item from the label column as the formula fills down or across. |
| `$D$5` | Cell D5 | Reuse a fixed rate or case selector. |

For a period-specific rate, `=C8*C$6` becomes `=D8*D$6` when copied right. For a shared rate, `=C8*$D$5` becomes `=D8*$D$5`. Formula example F10 combines a fixed header row and a fixed item column. When two source lists are in different orders, look up the key. Quote sheet names when the name requires it, for example `='Operating Model'!E14`.

## Dates and Time Periods

- Use the reporting date supplied by the task or source. Use `TODAY()` when the workbook should roll with the current date. Label an assumed date, preserve source deadlines and flag conflicts with calculated deadlines. For a valuation, put the as-of date in one labeled cell, linked to the source or editable when the user will roll it. Reference that cell for both the elapsed share of the current period and the time remaining to discount. Advance the date on a copy and check that both fractions move in the expected directions.
- Match the source calendar, period grain and week convention. Use real dates and number formats when the source supports them. Leave an unknown year unresolved. For a new `Week of` header use Monday as the first business day, shifting for a holiday only when a holiday calendar is supplied. Preserve a supplied week-ending convention.
- Show only the time scales the task needs. Where the layout is open, order groups from annual to quarterly, monthly and weekly. Within each group put periods in chronological order. Use a narrow unfilled spacer between different time scales. Keep actual and forecast months together on a continuous schedule.
- Link matching period headers on Assumptions, builds, outputs and Checks to the same calendar. If the forecast start is editable, move it during [input tests](SKILL.md#verification-rules). Each forecast schedule should follow while reported actuals keep their original dates. Where historical data helps set a driver, show the reference in the corresponding actuals column. Use one shared period-header row per continuous working schedule. Separate tables with different column meanings may need their own headers. See [Freeze panes](style_guidelines.md#freeze-panes).
- Add amounts, take the appropriate ending balance for stocks, and calculate ratios and weighted averages from their components. Allocate weeks crossing a month boundary to the correct periods. Avoid summing percentages or counting a week twice.

For a monthly summary of daily observations, place the first day of the month in C7. Use `=SUMIFS(Amount,Date,">="&C$7,Date,"<"&EDATE(C$7,1),Item,$B8)`. The exclusive upper bound includes timestamps throughout the last day. Equality to C7 works for source rows already keyed to the same month.

## Editable project timelines

Count an identified task even before an owner or status has been assigned. With a required task ID, the total is `=COUNTIFS(TaskID,"<>")` and completed tasks are `=COUNTIFS(TaskID,"<>",Status,"Complete")`. Show a live count for each status in the legend, including zero. Clearing the ID removes a stale status from both counts. If the tracker has no ID, use its required task-name field consistently.

Check scheduling eligibility once per task. With ID in B13, start in G13 and finish in H13, use `=AND($B13<>"",COUNT($G13:$H13)=2,$H13>=$G13)`. A missing date or a reversed same-week interval can otherwise look like scheduled work. Each weekly bar reads that flag plus the overlap rules `Start<=WeekStart+6` and `Finish>=WeekStart`. Show the date issue beside the task. Retain valid weeks for work that crosses the edge of the window, flag work outside it, and explain how to reveal it. For a Monday-based view that accepts any date, keep the editable date separate from the first week header. Enter a Wednesday and check that the header shows the preceding Monday and a task on the following Monday appears in week two. Then clear the input. All dependent headers and bars should become blank. Guard each period header before adding seven days, so an empty date cannot produce January 1900. When a header can return empty text, branch before adding six days to it. For example, use `=IF(I$9="","",IF(AND($F13,$G13<=I$9+6,$H13>=I$9),1,""))` with a separate task eligibility flag in F13 outside the timeline. Hide the numeric flag with the `;;;` format and fill active weeks in the status color to draw a continuous bar. Clearing the view date must clear the bars without errors, and restoring it must recover the original weeks. Also test a blank start, reversed dates within one week, a Sunday–Monday task and a cleared ID with a retained status.

## Choosing Formulas and Excel Tools

- Use `SUM` for a detail total, multiplication for two factors, `PRODUCT` for a range of required factors and `SUMPRODUCT` for matched quantity × rate pairs or weighted calculations. Bound and align ranges. Keep subtotal rows out of the contributing detail. Check a required factor where a missing input matters because `PRODUCT` skips blanks and text.
- Prefer `COUNTIFS`, `SUMIFS` and `AVERAGEIFS` for new conditional aggregates, even with one criterion. Preserve working template conventions during a narrow edit.
- Use the workbook's established `INDEX/MATCH`, `VLOOKUP` or `XLOOKUP` when it fits. Specify exact or approximate matching deliberately. Decide how to handle missing keys and whether duplicate matches should be rejected, selected or summed. A first match cannot replace a required aggregation.
- Use a short `IF` for a simple choice. Necessary nested conditions can be clearer than a mapping table for a small business rule. For a long or editable list of categories, use a mapping or labeled steps and preserve the order, thresholds, gaps and unmatched case.
- Never use `ISNUMBER` in any formula you author anywhere in a workbook, including validation, conditional formatting and defined names.
- Do not introduce `LET`, array/spill formulas, `MAP`, `REDUCE` or `LAMBDA`. Ordinary range arguments, supported lookup patterns and bounded `INDIRECT` remain available. Choose formulas readers can understand and extend. `OFFSET` and `INDIRECT` recalculate whenever Excel recalculates. If a large model repeats them across many cells, prefer a direct reference or `CHOOSE` when it does the same job.
- For a requested sensitivity analysis, vary only the named one or two inputs. Tie the current-settings intersection to the live output, verify another grid point under the [input testing rules](SKILL.md#verification-rules), then restore the drivers. Use a native What-If Data Table for two-input sensitivities in an Excel financial model. A one-input sensitivity or a grid for a different application can use direct formulas. Do not substitute `TABLE` for normal case selection or introduce a metric selector as a second variable. Excel supports one or two varying inputs. The current Artifact Tool supports two, with both input cells on the Data Table's own sheet. Read `references/data-tables.spec.md` next to the installed Quick Start before creating one and follow [Finance sensitivity guidance](domain_guidance/financial_models.md#sensitivity-what-if-analysis).
- An Excel Table, PivotTable and What-If Data Table are different features. Verify the chosen engine can create and preserve the requested feature. If it cannot, explain the limitation and agree on a formula-based design or a change-input/recalculate/restore process. Label captured results and the refresh method.

## Scalable Formulas and Brief Explanations

For a recurring workflow that supplies one new identically structured source tab per month, a visible month-to-tab registry and bounded `INDIRECT` can support extension. Validate names, layout and coverage. Quote and escape sheet names. In a new workflow without separate monthly tabs, a single source table with a Month field may be simpler. Place any necessary instructions beside the control or in the existing guide. For example, “Add the new month tab in the same layout and register its name in Setup. Extend the summary period and ranges if needed.”

## Missing Inputs, Errors and Overrides

- Leave a missing result unavailable and name the missing datum beside the affected driver and in the response. Preserve the requested numerator, denominator, population, unit and period. Never substitute an available metric for a missing one.
- Distinguish missing, unavailable, not applicable and real zero. Use an intentional blank or a labeled missing result for other outputs. Right-align placeholders in numeric columns and resolve visible Excel errors before delivery.
- Test only a condition that can actually change the meaning. A zero from `SUMIFS` may need a separate coverage check when unmatched records should leave a result unavailable. A matched lookup key may still point to an empty source cell. Check that required value at its source before a link turns an empty cell into zero.
- Use `IFNA` or a lookup’s missing-key result for an expected missing match. Fix unexpected errors at their source. Use `IFERROR` to suppress errors only when the user explicitly requests that fallback.
- Add a manual override only when the task, table or workflow calls for one. Preserve rounding, one-off adjustments and the distinction between a blank override (use the base) and zero (apply zero). See F8 and F9.

## Circular References and Iterative Calculation

Use an intentional cycle only when the model needs it and both authoring and target engines support it. Record its purpose, maximum iterations and maximum change. Check convergence after representative input changes and after reopening. A cached value cannot prove convergence. If convergence cannot be verified, state the limitation and use a verified workflow or an equivalent non-circular calculation within scope. Keep Checks/Audit outside the loop.

Use live formulas for a comparison of current cases. Change a shared input while one case is active and verify all affected case columns update. When the task or template explicitly asks to retain the last result from each case, confine a self-referencing `IF` to the requested snapshot outputs. Show the case label, snapshot date or status, and the capture and refresh steps. Test that each snapshot is retained in the intended engine. Keep assumptions and operating calculations independent of snapshots. A compact `Case comparison` can put named cases above comparable metrics and periods. Spell out how to refresh a retained result. [Finance snapshot guidance](domain_guidance/financial_models.md#self-referencing-ifs-sticky-ifs)

## Saved-file check

Inspect the saved formulas at both handoffs and in ordinary subtotals. Check each link contains only its source reference. Look for missing formulas and repeated count or status checks. Keep conditions tied to specific business or coverage requirements. Inspect affected names, tables, validation and conditional formatting. For a narrow edit, check the edited ranges, their dependencies and changed workbook-level expressions.

For cases, verify the editable selector, its dropdown choices and every active driver range, including single cells. During the [editable-case tests](SKILL.md#verification-rules), change a later-period driver and trace it to the same output. Confirm that actuals remain unchanged. A blank unselected input must not block a valid active case. Selecting that case must expose the missing input. Restore the starting inputs and verify the original results.

## Formula Examples

These examples assume the stated inputs, ranges and units. Names stand for labeled source ranges. Preserve the task’s missing-data policy and material rounding.

| Example | Do | Don't |
| --- | --- | --- |
| F1. Reuse an editable assumption | With one fixed conversion rate in D5, use `=C8*$D$5`. With a different rate in each period of row 6, use `=C8*C$6` and fill across. | Hardcode the rate in every formula, or let a shared rate drift to a neighboring cell when copied. |
| F2. Show a build on one worksheet | Put Requests in B10 and Minutes per request in B9; calculate Work minutes in B8 as `=PRODUCT(B9:B10)`. With positive Available minutes per person in B7, put People needed in B6 as `=B8/B7`, with required whole-person rounding. All factors must be present and numeric. | Hide input retrieval, unit conversion and staffing logic inside one unexplained output, or treat a missing factor as zero workload. |
| F3. Reuse the matching subtotal | If B12 is the eligible-volume subtotal for the required period, calculate `=B12*$D$5`. | Re-sum the detail in every output, or reuse a subtotal with different eligibility, units, period or rounding. |
| F4. Link a period rollforward | Link this month's Beginning inventory to the prior month's Ending inventory; calculate Ending as Beginning + Receipts − Usage. | Rebuild cumulative history from the first month in every period when the prior ending balance already represents the same quantity. |
| F5. Resolve a shared lookup once | With unique validated keys and matched ranges, put the rate in D8 with `=INDEX('Rates'!$C$5:$C$12,MATCH($B8,'Rates'!$A$5:$A$12,0))`; reuse D8 for that same rate. An established VLOOKUP or XLOOKUP pattern is also valid. | Repeat the same lookup in each output, silently select an ambiguous duplicate, or add a helper for an already simple one-use expression. |
| F6. Replace a long category decision tree | Keep the category-to-owner mapping in a table; with unique keys, use `=XLOOKUP($B8,Categories,Owners,"Unmapped",0)`. | Repeat a long category `IF` chain in every row, or remove necessary conditional model logic merely because it uses nested IFs. |
| F7. Preserve rule boundaries | For supplied bands `0 ≤ x < 100`, `100 ≤ x < 500`, and `x ≥ 500`, preserve those boundaries and test the thresholds and values on either side. | Turn `<100` into `≤100`, reorder overlapping tests, fill an intentional gap or invent a default category. |
| F8. Handle a zero denominator | With numeric inputs and a nonzero denominator, use `=B8/C8`. If C8 can be zero, test for zero at this division only and return `n.a.` in that case. Reuse the result through direct links. | Hide a broken reference, treat a missing input as zero or repeat the test in links and totals. |
| F9. Preserve a zero override | With base B8 and validated optional override C8, use `=IF(C8="",B8,C8)`. | Discard a zero override or overwrite the base to apply an adjustment. |
| F10. Fill using shared headers and labels | Use `=SUMIFS(Amount,Month,C$7,Item,$B8)` for matching monthly keys. Row 7 supplies periods across the table; column B supplies items down it. Use the date-bounds pattern above for daily source dates. | Repeat the same date header in every subsection, hardcode January across the year, or assume differently ordered source tabs have matching row positions. |
| F11. Choose the aggregate that matches the math | Use `=SUM(C8:C11)` for a total, `=PRODUCT(C8:C10)` for three required numeric factors, or `=SUMPRODUCT(B8:B11,C8:C11)` for matching quantity × rate pairs. Use SUMIFS for an ordinary conditional sum. | Replace these with a custom array pipeline, double-count subtotal rows, or let PRODUCT silently skip a missing required factor. |
| F12. Keep checks independent and one-way | If a Checks tab is warranted, compare the build with an independent source control there, such as `='Build'!E14-'Source'!D20`. | Use `='Checks'!C8` in a build, summary or output gate, compare a total with itself, or treat a cached PASS as a newly executed check. |
| F13. Show progression within a build | For the [A13 capacity plan](references/workbook_structure_examples.md), use numeric Runs in C8 and kWh per run in D8 to calculate Energy needed in E8 as `=C8*D8`. With positive Available kWh in F8 for the same period, calculate Capacity share in G8 as `=E8/F8`. | Label a linked copy “Build,” hide all factors in one long formula, or add relay tabs without useful work. |
| F14. Share a result across useful views | For the [A14 output views](references/workbook_structure_examples.md), let both read the owning result, such as `='Build'!E14`, and present the detail their readers need. | Recompute the same result in every output, or copy the same table into several tabs without a distinct reader or workflow need. |
