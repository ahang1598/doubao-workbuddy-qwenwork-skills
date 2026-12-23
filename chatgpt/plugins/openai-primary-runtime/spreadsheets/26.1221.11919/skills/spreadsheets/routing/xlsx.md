# XLSX workflow

Create or import the workbook with Artifact Tool. Apply the [shared verification rules](../SKILL.md#verification-rules) and the file checks below.

## Tools + Contract Requirements
- Use `@oai/artifact-tool` with the bundled Node.js executable and packages from the [runtime setup in SKILL.md](../SKILL.md#artifact-tool-setup-and-required-tooling). Keep the runtime read-only.
- In a writable, conversation-specific or temporary directory, create a `node_modules` symlink or Windows junction to that packages directory. Save the final workbook under `outputs/<unique_thread_id>/` and cite its absolute path.
- Prefer one executable `.mjs` builder and patch/rerun it. Do not use heredocs or duplicate builders.
- Before writing the builder, read `$ARTIFACT_TOOL_DOCS/API_QUICK_START.md` if it is not already in context. Do not inspect package internals or prototypes. If blocked, run at most one targeted `workbook.help("<api_or_feature>")` query.
- Do not use alternate workbook creation/editing libraries such as `openpyxl`, `xlsxwriter`, or `pandas.ExcelWriter` unless the user explicitly asks.
- For supporting analysis or data processing outside workbook authoring, use JS or spreadsheet formulas when sufficient. If Python is necessary, prefer the bundled Python executable and its bundled libraries, save JSON/CSV intermediates, and have the JS builder create the workbook. Use existing system Python or user-provided libraries only when the bundled environment lacks a required capability. Do not install new packages. Keep auditable and user-editable calculations in the workbook as formulas.

## Verify and deliver

1. Set formats in the builder before export. Preserve unrelated formatting on edits. Skip Excel print layout until Artifact Tool supports it.
```js
await fs.mkdir(outputDir, { recursive: true });
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(`${outputDir}/output.xlsx`);
```

2. Reopen the saved XLSX to check actual ranges. Keep test changes in memory. If reimport loses a setting, inspect the saved file. Correct supported settings in the builder, recalculate and export again. Report any requested settings you could not preserve. Do not patch the exported file or borrow helpers from another package.

   Excel can demand repair if an exporter writes diagnostic prose as an error value. Correct the export and rerun the saved-workbook checks. Inspect each worksheet for invalid cached errors and elements out of schema order. For example, `hyperlinks` precedes `printOptions`, `pageMargins`, `pageSetup` and drawings. Allow at most one of each of those first four elements per worksheet and one `pane` per `sheetView`. Verify that every expected tab reopens with its data intact. An Excel repair prompt fails delivery. Isolate the triggering feature, correct the export and verify the affected sheet in Excel when available.

Verify requested or preserved native features in the intended engine, including any explicitly required Data Table input/output behavior. Check iteration and capture behavior separately when used.

Return only the requested XLSX files. A preview or successful export alone cannot establish native Excel behavior.
