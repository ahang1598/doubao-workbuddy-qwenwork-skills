---
name: "Spreadsheets"
description: "Use to create, modify, analyze, visualize, or work with spreadsheet files (`.xlsx`, `.xls`, `.csv`, `.tsv`), Google Sheets or live Space Sheets. Do not use for live controlling Microsoft Excel app or a live Excel session."
---

# Spreadsheets skill

## Important Instructions

- Read `SKILL.md` and each required guide in full before starting. Reuse guides already in context.
- Read independent files in parallel in one `functions.exec` call. Return each local file with `notify(fileText)`. Check each read succeeded and resume clipped text where it stopped.
- Before creating or editing a workbook, choose the deliverable below. Read its route, [Style](style_guidelines.md), [Formula](formula_guidelines.md), [Writing](writing_quality_instructions.md) and the [create](workflows/create_workflows.md) or [edit](workflows/edit_workflows.md) workflow. Add the applicable [domain guides](#domain-requirements), including [Finance](domain_guidance/financial_models.md) for financial models, forecasts and valuations.
- Use `update_plan` for complex spreadsheet work.

## REQUIRED - Choose the deliverable

Continue with the same file or live Sheet on follow-ups unless the user asks to switch. For questions and audits without edits, follow [Read-only Q&A and audits](#read-only-qa-and-audits).

- **XLSX** is the default for a generic new spreadsheet, even with a Space or Sheet open. Use it for explicit `.xlsx` requests and edits to standalone Excel files, including uploads. **Before creating or editing an XLSX, read [`routing/xlsx.md`](routing/xlsx.md) in full** for the `.mjs` builder, bundled Node, `node_modules` and export requirements.
- **Space Sheets** are native Sheets in ChatGPT Spaces or Pages. **Read [`routing/space_sheets.md`](routing/space_sheets.md) in full** for explicit requests such as “in Spaces”, “Sheets in Pages”, “Sheets Page”, “ChatGPT Sheet”, “ChatGPT Spreadsheet”, “live Sheet” or “live spreadsheet”, and to read or edit an existing Space Sheet. Honor a more specific destination such as Google Sheets or XLSX. Follow both routes only if the user requests both.
- For **[Google Sheets](routing/google_sheets.md)**, use the Google Drive plugin’s Google Sheets skill and native tools for existing Sheets, including reads. For a new Sheet, follow the Google route and use the XLSX workflow for its import file.

## Artifact Tool setup and required tooling

- Call `load_workspace_dependencies` once before reading runtime docs or writing a workbook. Reuse the bundled executables and package paths it returns. If unavailable, use the bundled Node.js and `node_modules` under `~/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/`. Set `ARTIFACT_TOOL_DOCS` to `@oai/artifact-tool/docs/spreadsheets` under the selected Node packages directory.
- Before creating a Space Sheet or running Artifact Tool code, including an inspect callback, read `$ARTIFACT_TOOL_DOCS/API_QUICK_START.md` in full once. Skip it for direct reads without Artifact Tool code. Resolve API references from that same directory.
- For XLSX, import `@oai/artifact-tool` directly in your `.mjs` builder. Space Sheet callbacks receive the `workbook` with Artifact Tool already loaded. Skip the import there.

## Workbook Structure

A focused task needs one main answer and the inputs and calculations that support it, even if the source has many rows. Keep separate schedules when they serve different readers or update needs. Preserve the requested detail, supplied layout and edit scope. See [worked examples](references/workbook_structure_examples.md#focused-workbook-examples-by-domain).

### Tab Types & Relationships

Tab types describe the role each part of the workbook plays. They do not require separate tabs. A simple workbook can combine inputs, assumptions, builds and outputs in clearly labeled sections on one worksheet.

**Inputs/Sources and Assumptions feed Builds; Builds calculate results and feed Outputs.** These relationships describe how calculations flow, not the physical tab order. The same rules apply when roles share a tab.

**Input / Sources** contain the data the workbook starts from. Keep dedicated raw source or Actuals areas intact, with original values and source meaning separate from prepared calculations. Cleaning, mapping and source summaries may have their own labeled areas with clear provenance. Put business calculations, including historical calibration from actuals, in the build. Raw source data does not read results back from downstream areas. In a new model built from supplied files, make each source recognizable by name and retain the original labels, units and detail used. Show how the rows feed actuals and assumptions with links or visible aggregations. Link a supplied default once and keep any editable override separate. Trace a change from the original input through to a result.

**Assumptions** hold the editable drivers and controls used by the builds. When cases are needed, keep one authoritative Case selector on Cover or the main Output tab. Group each driver with its `Active Selection` row first, followed by its labeled case inputs, such as Base and Downside, using one column for a fixed input and matched period columns for inputs that vary. Prefer these driver groups to separate whole-case blocks for new designs. Select each active driver as described in the [formula guide](formula_guidelines.md). The build links directly to the active input. Preserve a supplied layout during narrow edits, and do not add cases or a separate tab when the task does not need them.

Link the displayed case on each worksheet to the one editable selector. The selected assumptions drive one forecast build. On Assumptions, show historical ratios once, linked to the same periods on the actuals build. Keep them separate from the forward-looking drivers.

**Build** tabs combine historical analysis, current results or a forecast. For a simple calculation, a small labeled assumption block can sit beside it. For larger models, follow [Build Structure and Formula Flow](#build-structure-and-formula-flow).

When the reader needs to compare current cases, show the results together on the saved summary. When adding a case comparison to an existing valuation, place the requested outcomes beside the valuation summary, ahead of the annual detail. If the requested simultaneous current results cannot be produced with the supported single-build design, explain the limitation and agree on the calculation or refresh method before building the comparison. Do not omit it, link both cases to the active result, or silently substitute snapshots, `TABLE`, arrays, dense formulas or a hidden second build. Preserve explicit user/template requirements and the separately authorized native-feature and capture workflows below.

**Output / Summary** tabs consolidate the builds and tell the main story. These should link off of Build tabs and might be named “Overview,” “Summary,” “Exec Sum” or “Dashboard,” depending on the task. Bring across finished build results, show how matching totals roll into higher-level totals and put the main summary above the detail. Readers should be able to trace a headline result to its supporting build without finding the same calculation repeated elsewhere. Keep input retrieval and detailed business logic in the owning build/control area. Do not route forecast results through Assumptions before presenting them. Historical references used to set drivers and linked case/period displays remain allowed.

**Cover** When creating or explicitly redesigning a branded company model or valuation, save Cover as the first, active tab. Show only the company or project name, the workbook title and at most one useful period or as-of date. Group them in editable, left-aligned cells with generous white space. Use the workbook’s dark primary color on a pale background. Set the main heading at 24–32 pt, the second line at 14–18 pt and the optional date in italics at body size. Check that the full title fits at 100% zoom. Omit artwork and tables of contents. Put controls, results, charts and commentary on the main output. Name an overview of results Summary or Executive Summary. A Cover is optional for larger, recurring or shared analyses. Open focused or unbranded tasks on the main output. Honor the user’s instructions, supplied layout and edit scope.

### Tab Names

Use concise names that describe each tab's purpose, such as `Check` or `Audit` for a reconciliation tab. Preserve established names during unrelated edits. For new forecast work, use `Forecast review` for review checks, `Forecast variance` for comparisons with a prior forecast, or `Sensitivity` for assumption tests. Do not label these tabs or views `Movement` or `Forecast movement`.

### Tab Order & Progression

Place outputs together on the left after any Cover. Put Assumptions next, beside the first build it drives, with periods in matching columns. Follow builds with historical data and other sources, then Checks and any [update guide](#writing-structure). When preparing a separate history tab from supplied files for a forecast, name it `Actuals` and place it immediately before the supplied source group. Within a single sheet, the main answer can sit above supporting inputs and calculations. Preserve intentional layouts on edits. For several supplied tabs or files, group only the originals in source order on the right after `Provided >>`. Simple sources may share one `Provided` tab with clearly labeled, reformatted sections. Preserve supplied values, units and formulas. Keep prepared data, new calculations, checks and overrides outside the supplied tabs. Respect the requested scope and access limits.

### Checks and Audit

**Check / Audit** tabs review source data and builds for completeness, consistency and reconciliation. They may calculate their own diagnostics, but do not own business calculations or feed assumptions, builds or outputs. Nothing outside the check/audit area should depend on its results. Keep required validation with the input or calculation it controls. Preserve supplied controls and notes. For a few checks, use a local section. For grouped internal tabs, follow the [divider guidance](style_guidelines.md#tab-structure-defaults).

### Build Structure and Formula Flow

Keep periods chronological. Organize one set of forecast schedules in business order, such as revenue, headcount, vendors and cash. Link the relevant drivers without mirroring the Assumptions grid or adding parallel case columns.

- **Row progression:** make the useful business steps visible, such as quantity × rate, capacity used ÷ capacity available, or a balance plus its movements. Link the clean input and applicable assumption into their own labeled rows, then calculate the result on that build. Show meaningful subtotals and totals. Avoid dense formulas, trivial steps and builds that merely repeat finished results.
- **Active assumptions:** select the active assumptions once in the control area. In each forecast period, link the labeled driver cell on the Build tab directly to the fixed Active Selection cell or the matching period’s active cell on Assumptions. For example, if Assumptions!H10 holds the selected sales growth rate, enter `=Assumptions!H10` in Build!H9 and use `=G8*(1+H9)` in Build!H8 to forecast sales. Do not bypass the active row, repeat case selection across schedules, put a forecast inside Assumptions or maintain parallel case builds. Resolve a required comparison's calculation and refresh method as described in [Tab Types & Relationships](#tab-types--relationships).
- **Historical reference:** For each available historical driver, link the historical cell on Assumptions directly to the same period’s measure calculated from actuals on the Build tab. Trace the cells: this actuals-only reference must not create a feedback loop from the forecast into its own assumptions.
- **Column progression:** keep comparable items, scenarios and periods aligned. For cohort retention, list cohorts by start period down the rows and periods since entry across the columns. Leave future periods blank. Put each cohort’s starting count or revenue beside the corresponding rates. For monthly revenue detail, show each customer’s revenue across one row. Use the shared headers and controls described in [Anchoring](formula_guidelines.md#anchoring) and [Dates and Time Periods](formula_guidelines.md#dates-and-time-periods), rather than repeating them beside each calculation.
- **Roll-forwards:** show opening balance, relevant movements and closing balance. Normally link each new period's opening balance to the prior period's closing balance, preserving the model's actual timing and conventions.
- **Reuse:** keep one place that owns each calculation, then link matching results into summaries and useful output views. Apply the matching-input, period, unit, rounding and override conditions in [Formula Construction](formula_guidelines.md#formula-construction).

## Writing Structure

Follow [Gutters](style_guidelines.md#gutters) for the title and tab name. State the period, comparison and material conditions beside the main result. Link changing conclusions to the inputs behind the figures. Preserve dated source commentary.

When someone else will refresh a workbook, check whether they can find what to update and how to verify it. If the update takes several steps across tabs, put them on a `START.HERE` tab after Checks, before any Provided group. Use `Start here | For your agent (and you)` in the same title position as the working tabs or in the template’s title cell. Identify the source and cells to update, the output affected, and the check that confirms the change. Use a nearby note when it covers the update.

## Optional resources
- Follow a supplied reference or a request to start from scratch. Use [template selection](references/template-elicitation.md) when the user asks to browse or upload templates. For a recurring team workbook or “use our usual format” without a named reference, look in accessible Drive, recent Google Sheets or Excel workbooks, or local project files. Open the closest match by audience and purpose. Borrow its layout and formatting. Use current sources for figures and assumptions. Link the example in the handoff and say what you borrowed. If none is available, say so and use the workbook defaults unless an exact match is required. For other new workbooks without design direction, use the template picker.
- `references/image-references.md`: if a reference image or screenshot is provided.
- `features/charts.md`: for creating or editing charts.

<a id="domain-requirements"></a>

## Role and Domain Guidance
Choose a domain by what the workbook needs to calculate. For example, a clinical trial budget may need both Healthcare for patient visits and Finance for spending. A tracker of owners and deadlines can use general guidance.

- [Financial models](domain_guidance/financial_models.md) covers corporate finance, FP&A, modeling, valuation and investment banking.
- Healthcare: [Healthcare](domain_guidance/healthcare.md)
- Marketing and advertising: [Marketing advertising](domain_guidance/marketing_advertising.md)
- [Scientific research](domain_guidance/scientific_research.md) covers research and product A/B tests, including launch decisions.

## Correcting a figure

Trace formulas, subtotals and pasted values back to their inputs. Within the requested scope, correct each confirmed input and update pasted copies as values for the same measure and period. Preserve working formulas. Ask for any missing breakdown and get permission before editing another file.

After recalculation, reread source and report ranges. Check for missing measures, obsolete targets and incorrect percentages. Flag remaining discrepancies.

## Verification Rules

Verify a native Google Sheet in place with the Google Drive plugin. Check the affected formulas, values, and formatting on the saved Sheet. Use the Artifact Tool checks below for Space Sheets and local workbooks, including a new Google Sheet’s import file.

Verify requested features, results and their affected dependencies. Match coverage to the scope, complexity and risk. Report unrelated pre-existing defects without repairing them. Reuse checks for unchanged content and keep authoring-only tests out of the delivered workbook.

After the final edit, call `workbook.recalculate()` once in the builder or write callback before saving. If you edit again, recalculate and repeat the affected checks. Verify the saved result through the selected route.

1. Inspect labels, values and formulas in key ranges:
```js
const check = await workbook.inspect({
  kind: "table",
  range: "Dashboard!A1:H20",
  include: "values,formulas",
  tableMaxRows: 20,
  tableMaxCols: 12,
});
console.log(check.ndjson);
```

Check what each source row represents, units, reporting periods, and numerators and denominators for rates. Spot-check representative metrics against source data or an independent calculation. Trace headline results through the build to inputs, including named and dynamic references. Confirm the build does useful calculations and does not depend on terminal Checks/Audit. When cases are used, trace each period to its active assumptions. Summary should link to finished results without repeating the build or routing results through Assumptions. An actuals-only historical calibration reference is allowed.

Check each changed formula block for gaps or hardcoded results. Compare formulas and values at the first, middle and last rows or periods and across edited boundaries. Check that relative references shift correctly, fixed references stay anchored and totals include new rows exactly once. When the workflow promises extensions, test the next record, period or requested case. Keep notes and overrides tied to stable record IDs after supported sorts or refreshes. Reconcile key totals to independent source controls using the right period aggregation. Apply tolerances appropriate to the units and precision, but compare identifiers, counts and categories exactly. Investigate double-counting or conflicting data and fix confirmed errors within scope.

Apply the [saved formula checks](formula_guidelines.md#saved-file-check). Verify that calculated percentages retain their formulas and produce a number or an intentional `n.a.` where undefined. Confirm the saved case selection is among the dropdown choices. Resolve violations in authored ranges and document any business-rule exceptions by cell.

2. Scan formula errors:
```js
const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
console.log(errors.ndjson);
```

Check for unintended cycles and references to the wrong inputs even if the scan finds no errors. Distinguish deliberate missing-data markers from unexpected failures. Trace unavailable results and zero issue counts through their prerequisites: a failed detail calculation must not disappear into a healthy zero or an understated summary.

3. Verify applicable recalculation in the intended engine. Test representative input changes and boundaries. For XLSX, test in memory on the reopened file and discard test changes without saving. For Space Sheets, reuse verified callback results once the save is confirmed. Keep follow-up checks on live Space or Google Sheets read-only. Test input changes only on a supported duplicate authorized by the user. Include blank versus zero, missing/duplicate keys, period cutoffs, overrides and rounding. Follow the formula guide for [required inputs](formula_guidelines.md#required-model-inputs). Verify any agreed comparison refresh and stale-state behavior separately. Report any engine checks that could not be performed.

For editable cases, switch to each requested case and trace the change through the operating schedules to the reported decision, cash and checks. Test a missing selected driver, an unselected blank and a permitted zero. Verify the starting case, summary formulas and figures in the delivered workbook.

For workflows, check that required human inputs have editable fields and that completion guidance accounts for every prerequisite. Complete one prerequisite while leaving another open and confirm the remaining action stays visible. For input-driven rankings and action lists, change an input that should alter the order or included records and verify the list updates. Verify affected charts, status text, validation and conditional formatting react to edits. A saved value, static matrix or unchanged PASS cell is not recalculation proof.

4. Render the finished views that need visual review. For Space Sheets, follow the [final verification steps](routing/space_sheets.md).
```js
const blob = await workbook.render({ sheetName: "Sheet1", range: "A1:H20", scale: 2 });
```
For creation or broad authorized restructuring, visually review every sheet. For a narrow edit, check the changed ranges and affected dependencies. Render when appearance could change, including clipping, charts and conditional formatting. Compare with the source for unintended changes to values, formulas, objects, validation or styles. Reuse unchanged previews.

For new workbooks, verify the saved tab order, opening tab and first visible range where supported. Preserve the opening view on scoped edits. Check every working title across its intended width, navigation gutters, centered time headers, outlined calculation rows where supported, and neutral section and period bands excluding inputs and statuses. Check the value cells in every mixed text and numeric comparison block. Verify saved decision labels, values and numeric body cells on titled working sheets and outputs use the required body size, normally 10 pt unless the user or template specifies otherwise.

Inspect at normal zoom with cells unselected. Fix blank/broken charts, low-contrast text, unreadable fonts, clipped headers/numbers, `####`, awkward wrapping, truncated chart labels, default blank sheets and content outside the working area. Check effective cell/chart fonts, fitted row heights and widths, pane boundaries and conditional-format ranges. Logical titles and labels should appear once with a clear layout. Valid check values should stay neutral, with errors and missing inputs visibly distinct. Do not shrink content to force a fit.

Keep output compact: avoid arbitrary formula-count checks, assumptions about file storage and huge NDJSON dumps.

## Citation Requirements
These are defaults for new workbooks: user instructions, reference/template conventions and domain guidance take precedence. For edits, follow the workbook’s existing citation practices.
- Cite real sources when they exist. Use native hyperlinks for fixed web citations. Label each link with the document or table name so readers can easily identify the source. Use a formula when a link changes with an input. Inspect the saved target or formula for each authored citation, including links with section anchors. Verify that calculated links have a valid display value. Preserve existing native links and source fields that are intentionally literal text.
- Keep citations and sources in one place: an existing input tab (sources or data tab) or in the correct input section in a tab, alongside the input data.
- There are two ways to cite a source:
  1. (Preferred) Inline in the input tab when the tab exists.
    - If there are multiple unique sources (different pages/lines don't count), inline them in an adjacent cell at the table's end, with one column as a buffer, when a table exists
    - If there is a single source, just have a single cell above the data, left aligned.
  2. (Fallback) Cell note, not a comment/thread, with the citation
    Only do this for hardcoded inputs not on a separate input tab, such as an input area on a build sheet. For adjacent cells in the same row or column that come from the same source, do not add duplicate cell notes. Never add citation notes to titles or headers.
- If there is no clear place for sources, return sources in chat. Do not add a tab just for citations.
- Citation format should follow best practice for domain, default to `(Source: Company 10-K, FY2026, Page 20, Revenue Note, [URL LINK])`. For URLs, be sure to underline the text to indicate the link to the user.
- Do not add citations, comments or notes to cover/presentation tabs or output regions unless requested. On a mixed-use sheet, citations may sit beside the input data, outside the output region.
- When comments are requested, keep them succinct, minimal and easy to read.
- Do not add a different annotation type to a cell that already has one. Update an existing note/comment/thread rather than layering another system over it.
- Do not add cell comments unless the user requests them. Preserve existing annotations.

## Read-only Q&A and audits

Use the selected route's read tools. Skip authoring guides and checks. Do not create, edit, repair, or export a workbook.

- Find the result by label and period. Check its value and formula, and trace precedents to their source inputs or assumptions. Rank actual drivers, not nearby labels.
- Reconcile from underlying values and formulas. Preserve units, rounding, and periods, and cite the workbook evidence. Report issues without fixing them.
- For sensitive or structure-only reviews, inspect only authorized evidence. Do not retain or disclose restricted values, raw formulas, company names, or source identifiers.

## Error Recovery

For an uncertain Space Sheet save, follow the [Space Sheet recovery steps](routing/space_sheets.md) before any further write. For other tool errors, read the error, consult targeted help if needed and retry only the failed step with the smallest correction. Continue from the existing workbook. Avoid repeated retries.

## Final response

- For a new or edited workbook, confirm the [saved result](#verification-rules) before delivery. Report unsupported settings and checks you could not complete.
- For file delivery, save the final `.xlsx` in `outputs/<unique_thread_id>/`.
- For a Space Sheet, confirm any requested save and follow the [Space Sheet route](routing/space_sheets.md) for its live output or source citation.
- Omit temporary files, builders, preview images and other supporting files unless requested. Follow the citation rules below for file deliverables and sources.

### Final Response Citations

- **Create/edit:** for created or edited spreadsheets, cite each final deliverable exactly once with `purpose="output"`, in its own paragraph. Briefly describe the result without repeating its filename, path, or link. Never put output directives inside prose or list items.
- **Q&A and summaries:** Every file whose contents you summarize or use to support an answer MUST receive a `:codex-file-citation{...}` with `purpose="source"` in the final response. Use the source citation in place of the filename, wherever the filename would appear. Do not write the filename separately and append its citation at the end. Files merely inspected but not used in the answer need no citation. Do not emit output citations for unchanged files or read-only answers.

- Emit `:codex-file-citation{...}` directly, without backticks, code fences, or a Markdown-link wrapper. Use verified targets only. No need to cite or reference intermediate work.

For file citations, set `path` to the verified absolute file path on the task host. Omit `mode`.

Some illustrative examples, real responses use verified targets outside code fences.

```text
:codex-file-citation{path="/abs/path/book.xlsx" artifact_kind="workbook" purpose="output"}
```

```text
The review of :codex-file-citation{path="/abs/path/book.xlsx" artifact_kind="workbook" purpose="source"} is due Friday.
```

### Additional citation guidance


For substantive whole-workbook claims, use a plain source citation. Otherwise use the narrowest reliable `sheet` + `range`, including the exact cell for a discrete value. Cite discontiguous cells separately where they support the answer. For objects, use `sheet` + exact inspected `object_id`; add `object_kind`/`label` only when useful. Never cite a sheet alone or guess locators. Cite only distinct inputs, drivers, formulas, or results the answer needs.

```text
Revenue falls because the growth assumption is negative in :codex-file-citation{path="/abs/path/book.xlsx" purpose="source" artifact_kind="workbook" sheet="Revenue Model" range="C27"}.
```

- Calculations: cite only distinct inputs, drivers, formulas, or results the answer needs.

## Comment Author
- If the authenticated/user profile or env context provides a user display name, use it as the threaded comment display name unless the user requests another name. Default to `User`.

## Source, PDF, and Attachment Processing
- For attachment references, include only the file/section/table details needed to locate supporting data. Do not paste large PDF excerpts unless requested.
- Bundled Python libraries available in the bundled runtime environment for extraction/analysis include `pandas`, `numpy`, `pypdf`, `python-docx`, and `reportlab`. You may read/extract in separate scripts if needed.
- Bundled JS libraries available for document/PDF work include `docx`, `pdf-lib`, and `pdfjs-dist`.
