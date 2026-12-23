# Style and Formatting Instructions

The user’s request, supplied template and existing design take precedence, in that order. Match the workbook when adding rows or tabs. Leave unrelated formatting intact. Use domain guidance and the defaults below only for unspecified choices in new work or an authorized restyle. Choose by task. A list of expenses is a record table. A forecast with linked drivers is a model, including its schedules and dashboard on every surface.

## Workbook color themes

Use the user’s colors or the supplied template first. Otherwise, choose one pair for the workbook, defaulting to using dark text on light fills, and keep colors consistent and clean.

- For a small model with one level of sections, a light band with dark text is enough. When a model has two levels, use a dark primary band or rule for the main sections and a lighter secondary rule within each section. Use white text on a dark band if needed.
- Use the primary for the main chart series and the secondary for the comparison. Keep series colors consistent. Use labels or dashes to distinguish similar lines.
- For native Space records and dashboards, follow the user’s colors, template or existing design. Otherwise, prefer theme colors legible in both views. Optional defaults on white include dark headers on `#F3F3F3`, typed assumptions in `#1D4ED8` on `#DBEAFE`, plain formulas and notes in `#4B5563`. Suggested text and fill pairs are `#166534` on `#DCFCE7` for positive states, `#991B1B` on `#FEE2E2` for negative states and `#854D0E` on `#FEF9C3` for warnings. Keep status labels visible and preserve Finance conventions in models.

## Tab Structure Defaults
- Follow [Workbook Structure](SKILL.md#workbook-structure) and [Build Structure and Formula Flow](SKILL.md#build-structure-and-formula-flow). Roles do not require separate tabs: keep simple workbooks basic and apply role styling by section on mixed-use tabs.
- Keep primary outputs and the assumptions control panel easy to find. If the user or template supplies a brand color, use a darker shade on output tabs and a lighter one on Assumptions. Otherwise use neutral shades. Use light tan for standalone Finance Actuals tabs. Preserve intentional user/reference colors.
- For complex workbooks with several source/internal tabs after the working views, place a divider before that group. Do not add dividers for focused tasks. Use `Provided >>` for original supplied tabs. For other groups choose a plain name that fits, such as `Data >>`, `Internal >>` or `Inputs >>`. Color the divider and leave its children uncolored, overriding individual role colors. Give any `START.HERE` tab a distinct muted color, including within a divider group. Leave other tabs uncolored unless color clarifies navigation.

## Gutters

- For a new, simple tracker or log with one continuous list and no summary, start the filterable header at A1. Keep gridlines visible, the header light and entry cells plain. For a long continuous list, freeze the header and filter the records. Keep section markers outside sortable tables.
- For a single native Space record table with a title, put it in A1 above the header and show gridlines. On a compact native Space dashboard or multi-table view, start at B2, leave row 1 empty, make A about 24 px and hide gridlines. Put headline figures side by side above the tables. Separate adjacent tables by two columns and stacked ones by a row. Leave room for growth.
- Use the working-tab layout below for models, Gantts and sheets with sections readers jump between, including long trackers. Keep the title block and navigation marks off simple lists and compact record dashboards. Leave routine entry cells plain.

On working tabs, hide gridlines and leave row 1 empty. Use A as a narrow navigation gutter and begin at B2. On a large tab with two gutters, start in C2. Reapply gutter widths after autofit. Align the title, labels and tables to that edge. Preserve supplied templates and raw source tables in place.

On XLSX and Space working tabs set each navigation gutter with `range.format.columnWidth = 2` in Artifact Tool. Verify the saved width in the intended surface.

On working tabs, column A is the default elevator. Put a faint lowercase `x` in A beside every major and minor section heading. When B is a second gutter, also put an `x` in B beside major headings only. Leave all other gutter cells empty so readers can jump down A to visit every section or down B to visit just the major sections.

On working tabs, left-align the descriptive title in B2 or C2. Apply one continuous thin bottom border on row 2, starting at the title and ending at the last column of the visible content, including any chart or notes column in that view. Include blank cells between the two ends. For a view spanning B:D, apply the bottom edge to B2:D2, even when only B2 contains text. Leave the gutter and unused columns clear. Use the light rule tint from the workbook theme or the supplied template. Directly below it, put the exact tab name in B3 or C3. If you rename the tab, update that cell to match. Leave row 4 visible and empty on every titled worksheet. Start selectors, notes, headers and data on row 5 or below.

## Reader-facing sheet layout

For new reader-facing working sheets or authorized restyling of those sheets, use a compact, presentation-style opening view: a concise unfilled title, modest whitespace and the main results. Choose a table, chart or both to suit the task. Covers follow the front-page guidance in [Workbook Structure](SKILL.md#workbook-structure).

### Working sheets

- On working tabs, keep the title unfilled and the space before the main content compact. Put any essential period or unit beside the figures it describes.
- Add a note only when the reader needs it to interpret a result. Keep essential units, warnings and exceptions beside the affected figure. State each assumption, dependency or exception once. Put the condition and what it changes together beside the item it affects. Skip notes that repeat a label or narrate a formula. If several rows need notes, use ordinary cells to the right of the table with a blank spacer column, outside the header fill and borders. Keep those notes on one line. Shorten the text or widen its column to fit. Give a longer required explanation its own space on the sheet where it can wrap. Omit setup and footer blocks. Follow [Citation Requirements](SKILL.md#citation-requirements) for sources and Excel Notes and Comments.
- Add summary/KPI cards only when they clarify the requested decision; do not duplicate a small table or make oversized cards. Name the measure and its benchmark in a comparison heading. Use a neutral label or link its direction to the result when either value can change.
- Choose cards, tables and charts for the task; keep useful trends and comparisons rather than defaulting every summary to a table. Use the width of an analytical Summary: place a compact table beside a useful chart and monthly detail below when that fits the content. Do not turn it into a tall page of prose or shrink fonts to force a layout.

## Use a visually clear layout
When a rule says to format a row or column, apply the format only across the active table or model range, including any deliberately reserved cells. For example, if period keys run from D7 to O7, format D7:O7. Selecting an entire Excel row or column for cell formatting can slow the workbook.

- On working tabs, distinguish headers, inputs, calculations and notes consistently. Use the colors in the supplied template or brand guidance. Without a supplied palette, start with dark text on white. Use the [workbook theme](#workbook-color-themes) for section bands and dividers. Use a neutral fill (#F2F2F2) for ordinary period headers. Verify the saved fill on the standard header ranges. Check a mixed actual/estimate year against the Finance guide’s active-year fill. Preserve domain styling defaults, like finance input/formula/source colors and dynamic statuses.
- When cases are used, including outside Finance, show `Case Selected:` and the linked case value (for example, `Base`) prominently near the top of each output and build tab. Keep the template’s blank top row clear. Set the editable case dropdown cell and every linked cell that displays the selected case on another tab to horizontal Center and vertical Middle. Put the restrained dashed or dotted outline around the value cell, close to the content. Keep one editable selector and distinguish the active case from actuals and named comparison cases. On Assumptions, put the linked case value and only essential global inputs directly above the driver table. Emphasize each driver's Active Selection row over its case inputs. Include a short case-number key only for numeric selectors. Do not add unused Owner columns or setup sections, and preserve meaningful existing owners.
- Put purely technical helper rows, such as period keys, immediately above the visible period header. Include a row that numbers months 0, 1, 2 for a lookup, runway hurdle or depreciation schedule. Italicize the populated helper cells. On a new XLSX, group these rows in a native outline. Open the outline, confirm the keys appear in italics, then collapse it before delivery. Keep them inspectable but out of business headers and chart labels. Do not hide useful business calculation steps as helpers.
- Wrap long headers and descriptions. On native Space records and dashboards, start descriptions at 320 px (240–400 px), long labels at 200–260 px and numbers at 100–140 px or fit them to content. Fit row heights last. For working-tab tables at 10 pt start single-line rows at 14 pt tall, including headers and totals. Increase height for wrapped lines at final widths. Exclude off-table notes from autofit. Check the last line and saved height at normal zoom.
- Keep working titles, headers and input/calculation areas unmerged. Presentation merges require user/template intent; never overwrite content or combine distinct table columns. In reader-facing tables, center column headers horizontally and vertically. For one heading spanning several otherwise empty header cells, use Center Across Selection where supported, or simplify the layout to one header cell. Treat the span as one header group with no internal borders or blank outlined header boxes; never center across distinct headings or populated cells. Working builds may retain useful blank column headers and genuine spacer columns.
- On working tabs, use yellow/amber for inputs and documented exception styles for overrides, special formulas and one-offs. Keep routine color instructions in the reply.
- Dark column headers: white text with thin white separators between actual headings, including dates. When a unit or period caption precedes the dates, left-align it on plain fill and start the period band at the first date.
- Section bands: continuous fill and one outside outline, without internal borders; exclude gutters. Keep genuine spacer columns between separate tables or sections blank and unfilled, including their header cells. Use a shallow blank row (about 6 pt) between a section band and the field headers below it. Keep the field headers next to the first data row. Leave one normal-height blank row between independent model sections. Keep related detail, subtotals and margins together.
- Give adjacent tables their own heading spans and end each subtotal fill at its table edge. Left-align a long table title over its own columns and check it at 100% zoom.
- Prefer thin/light structural borders, stronger section breaks and no full body-cell grid. Do not apply borders around every filled cell.
- Put needed context in separate cells or ordinary punctuation. Preserve meaningful financial/mathematical labels and symbols, required source quotes, intentional reference conventions and the expressly specified plain `x` navigation markers.
- Use bounded conditional formatting for status, risk, variance and exception cues that must react to edits. Reuse the workbook's existing rules rather than inventing business logic for color. Emphasize affected missing/invalid inputs or failed checks, for example with light-red fill and bold red text for critical errors. Keep valid check values neutral. Do not substitute static error paint or decorative PASS fills.
- Use a uniquely named native table with filters for records where supported, otherwise a filterable range. Keep one record per row, key fields on the left and notes outside records. Put requested totals above growing lists or in a bold totals row on fixed tables. Start trackers empty unless given records or asked for examples. Keep task, owner, status and due date together.
- Use ordered dropdowns for fixed choices. Preserve supplied labels. Common statuses are Not started (light gray), In progress (blue), Blocked (red) and Done (green). Use green for Approved and red for At risk. Priorities are High (light orange), Medium (yellow) and Low (very light gray). Use color chips where supported or validation with live formatting. Use free text for owners unless the person is already verified in the Sheet. Never guess, notify or change access. Skip a checkbox when status captures completion. Keep unused rows blank, including Booleans.
- For trackers, validate actual records or the first ten blank entry rows. Use live rules on named tasks only, ignoring whitespace. For unfinished tasks with a positive numeric date, flag dates before today red and today through day seven amber (strictly before day eight to include timestamps). Verify the clock for a requested cutoff or label an editable as-of date. Clear deadline warnings on completion and mute the row in gray with optional strikethrough, keeping Done readable. Use a formula label if a rule is unavailable. On a copy, append beyond the prepared range and verify filters, validation, rules and totals extend. Complete the task and check the warning clears.
- On a Gantt, show the full status once beside each task. Use a continuous fill in that status color across its scheduled weeks. Put one legend directly above the week headers with matching colors and live counts for every status, including zero. Show a date warning beside a task only when its dates need attention. Change a status and a finish date to check the counts, bar color and length. Scroll right and check that the legend stays visible.

## Freeze panes

- On a scrolling native Space record table freeze through its header only when that takes at most six rows. Leave native Space dashboards unfrozen. On model working tabs freeze through the visible time header. On other long tables freeze through the field headers. Keep long source notes outside the frozen area.
- When periods, scenarios or other analysis extend to the right, also freeze through the last column needed to identify each row. If A:B are gutters and C holds the labels, freeze A:C. With period headers in row 8, for example, D9 is the first scrollable cell.
- Check both directions in the saved workbook. At a later period and a lower row, the period heading and row label should still be visible together.
- Do not move content or add tabs to accommodate freezing. Preserve existing panes during unrelated edits.
- Leave compact summaries, covers and model dashboards unfrozen unless scrolling requires preserving shared headings or row labels.

## Table alignment

- Horizontally center the value in each key case selector, linked case display and standalone decision cell. For example, center a short launch verdict in its own cell and left-align the recommendation beside it. Check each such value in the saved workbook.
- Left-align row labels and narrative text. Right-align the body of each numeric, scenario or period result column as a range. Keep short text results such as “Preserved”, “None”, “Input needed” and “n.a.” on the same right edge as the numbers, whether typed or returned by a formula. Apply horizontal alignment explicitly so it holds when a result changes type.
- Center column headers, including visible dates and periods. Vertically center the working range on new sheets. After formatting, check a text result and an adjacent number in each mixed result block. Preserve formulas, date types and number formats.
- Keep numbers/dates typed with explicit, appropriate formats and clear units. Adjust widths/heights so final content with formatting fits (including signs, parenthesis and units); never stringify values for appearance.
- Italicize brief context/scope/unit notes—not headers, controls, statuses or warnings. In authored labels and numeric commentary, use the source currency symbol for money, % for rates and relative changes, and pts for percentage-point differences. Use # when a count label needs a unit. A label such as “Net hires” stands alone. Write a thousands caption as `($ in 000s)` and a millions caption as `($M)`. Identify the currency when the symbol alone is ambiguous.

## Data formatting rules

- Store numbers, currency, percentages and dates as typed values. Keep true identifiers such as ZIP codes, account IDs and SKUs as text.
- Apply Excel-invariant format codes. Use `#,##0` for counts, `#,##0.0` for one decimal and `"$"#,##0.00` when cents matter. Excel handles local decimal and thousands separators.
- Match source, template or domain precision. In native Space records and dashboards use whole dollars for USD, cents for per-unit prices below $1,000, whole percentages or one decimal for rates below 10% and retention curves. Use one decimal for multiples with an x suffix and durations, and a whole number for month indexes. Elsewhere use one decimal for analytical percentages, whole percentages on dashboards and more precision when needed. Keep the source currency and stored values.
- Keep sortable dates. For US dates on native Space records and dashboards use `mmm d, yyyy`. On working tabs choose a short local format such as `mm/dd/yy`. Fit the widest date at saved zoom, including controls. Check for `#####`. See [Dates and Time Periods](formula_guidelines.md#dates-and-time-periods).

## Typography - Use intentionally but conservatively

- Match the workbook’s established font throughout, including added tabs, summaries, PivotTables and charts. In new native Space record workbooks and dashboards keep the default font. For other new workbooks use **Helvetica Neue** unless a specific family is requested.
- Verify the chosen font family throughout the saved workbook. For XLSX PivotTables, repeat the font check after a refresh, save and reopen on a disposable copy in Excel when available. Inspect a populated header, value and total on each refreshed view. If the preview lacks the chosen font, retain its name in the file and report the rendering limitation. Inspect the first working tab at normal zoom for its gutters, unfilled title, continuous row-2 border and centered time headers.
- In a bilingual worksheet title on one line, separate the translations with a spaced pipe, e.g. `行程 | Itinerary`. For stacked translations, insert an in-cell line break, turn on Wrap Text and fit the row so both languages are visible in the requested order. Inspect those cells in the intended engine, especially merged headings.
- Keep decorative middle dots and inline bullets out of authored headings, labels and decision messages. Use separate cells or a sentence. Check the saved prose ranges for both characters. Exclude quotations, source text and technical notation.

### Font sizes

Follow the user’s requested sizes first. When editing a workbook or using a template, match the corresponding cells, including on new tabs.

On a **Cover**, use the workbook title as the main heading and the company or project name as the second line. Use the larger sizes in [Cover guidance](SKILL.md#tab-types--relationships).

For new working tabs, use these defaults.

| Cell | Font size |
|---|---|
| Working title in B2 or C2 | 14 pt, bold |
| Tab name in B3 or C3 | 10 pt |
| Section headings, column headers, totals and key results | 10 pt, bold |
| Labels, values, inputs, selectors and notes | 10 pt |

Keep the font family and size consistent for the same role across tabs. Keep a result and its label the same size. Use bold or a thin rule for emphasis.

In native Space record tables and dashboards, use 10 pt text. Bold titles, totals and key results. Keep the native table header style when it already stands out.

## Live inputs and visuals

- Turn off major and minor vertical gridlines on every chart you create or restyle, including charts with secondary axes. When horizontal gridlines help readers judge values, use thin, solid lines in the lightest gray (Excel’s `White, Background 1, Darker 5%`).
- Drive dependent values, charts and status text from editable cells. Use categorical validation where feasible and the dynamic-state formatting above. Invalid/missing inputs must not appear as plausible zeros or success states.
- Prefer compact, formula-linked summaries. Preserve required outputs; avoid redundant tables and oversized KPI cards. Inline bars require explicit request. Follow `features/charts.md` for charts.
