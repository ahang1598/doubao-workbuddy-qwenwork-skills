# Task: Tables ↔ spreadsheets (import/export)

## Goal
Move tabular data between Excel and Word reliably, without hand-copying. Verify transferred values and formats against the source.

## Editable Word charts

Use Word’s **Insert > Chart**, or create the equivalent native chart in the DOCX. For a new chart, embed the plotted data so Word’s **Edit Data** works with the source workbook unavailable. Link to the original workbook only when the user asks for refresh. Give an embedded worksheet the category labels, series names, units and values used in the plot. In the embedded sheet, match the document font, label the category and units, center year or period headers and fit the columns so labels are readable. Below the data, leave one blank row and write a plain-text source and locator outside all chart ranges. Use the source sheet and range for a workbook, or the publication and table or page for a report. When editing an existing chart, preserve its connection unless the user asks to change it.

When building an embedded chart directly in the DOCX, point its `c:externalData` relationship to an XLSX part **inside** the document package. Point the series to ranges in that embedded sheet and match the chart’s cached values to those cells. Apply the [chart formatting guidance](#chart-formatting) below. For a borderless chart, set `c:roundedCorners` to 0 and use `a:ln/a:noFill` in the shape properties of both the chart area and the plot area. An omitted line style can pick up an Office theme border.

For a newly authored chart backed by a simple embedded snapshot, `python scripts/finish_word_chart.py --help` lists the options to format the chart and data sheet in a new DOCX copy. Add the visible source line in Word as part of the caption. Preserve live links, source values, formulas and series order when editing a supplied chart.

For an embedded chart, check a copy with the original workbook unavailable. Reopen it in Word, choose **Chart Design > Edit Data**, change one plotted value and confirm the chart updates without asking for access to the original file. When testing a requested live link, change a value in the original workbook instead, refresh the chart in Word, then save and reopen the copy to verify the update. If Word is unavailable, inspect the saved chart relationship and data and report the native check as unverified.

### Chart formatting

- Use bars for rankings, columns for period amounts, and lines for trends. Keep shared categories in the same order across charts and tables, with dates chronological.
- Give the chart one title, using a nearby heading when it already identifies the comparison. Match the document font across the title, axes, legend, data labels, and embedded worksheet. Keep labels readable at normal page size.
- Use consistent colors for the same measures. Use native data labels when exact values matter so labels update with the data. Omit a redundant legend for a single series already named in the title.
- Keep chart and plot areas borderless and gridlines faint. Include zero on bar, column, and area value axes. Use comparable scales when readers compare magnitudes, and show units and currency when known. Check scaling against a source value: $500,000 on a $k axis is 500.
- Attribute the chart once in an editable caption or source line directly below it, following the document's [citation style](../SKILL.md#citations-and-source-links-inside-the-document). Identify exceptions when sources differ within the chart. Keep the title, plot, units, and caption together.

The formatting helper is optional and supports only new categorical charts with a simple, single-sheet embedded snapshot. It does not create charts or handle live links, formulas, shared workbooks, or complex embedded sheets; format those during authoring or in their native editor.

## Import XLSX → DOCX table (simple)
Use the helper to convert a sheet into a Word table:

```bash
python scripts/xlsx_to_docx_table.py /mnt/data/input.xlsx /mnt/data/table.docx --title "Table: Results"
```

What it preserves (best-effort)
- cell values (data_only)
- basic alignment (left/center/right)
- header rows as bold
- column widths (heuristic)

What it does **not** preserve
- merged cells, formulas, charts, conditional formatting, complex number formats

## Export DOCX table → CSV

```bash
python scripts/docx_table_to_csv.py /mnt/data/input.docx --table_index 0 --out /mnt/data/table0.csv
```

## Render → PNG review checklist (tables)
- Table fits within margins (no clipped columns)
- Header row is visually distinct
- Numbers align consistently (esp. decimals)
- No unexpected wrapping that hurts readability

## Common pitfalls
- Word tables do not auto-match Excel column widths; you must verify visually.
- Multi-line cells and merged cells round-trip poorly.
