# Space Sheets

ChatGPT Spaces organize Pages, including native spreadsheets called Sheets.

## Rules

- For a new native Sheet, follow any explicit destination. “In Spaces” requests a native Sheet but does not name a Space. If a Sheet is open in a Space and no other destination was specified, create a separate Sheet at that Space's top level without asking. A skill tag is not a destination. Reuse the Space identity from context. If only the open Sheet's Page ID is known, call `read_page` once with `include_content: false` and use `metadata.drive_space_id`. Ask only if the intended Space cannot be resolved.
- Before creating, reading or editing a Space Sheet, read the `write-page` skill and its `references/artifact-runtime.md` when available. Export only if the user also requests XLSX.
- Use the uploaded `source_file_id` for a native import when supported. That import needs no local builder, exporter, or file validators.
- If a required Spaces tool is missing, search for it by name. Never switch to a local session.If new Sheet creation is definitively unavailable and the task allows file delivery, use the XLSX route. If creation or a save is uncertain, recover the original operation before continuing. If an existing Sheet edit fails, explain the limitation and preserve the Sheet. Make a separate copy only with user authorization.

## Verification

Always verify the finished Sheet and confirm the save before returning. Have the final edit callback return a short summary of the actual values, formulas and checks after recalculation. Once the save is confirmed, reuse those results. If evidence is missing, run as many read-only [checks](../SKILL.md#verification-rules) as needed. Combine them when practical.

Render finished ranges together when you need to judge the layout or other visual changes. Await inline previews. Between edits, check the values and formulas returned by the callbacks. Render only when a visual check will guide the next change.

## Workflow

1. For a new Sheet, use `mcp__codex_apps__chatgpt_space_create_spreadsheet` and keep `metadata.page_id`. Pass `space_id` for top-level creation or `parent_page_id` for creation under a requested Page. For a private Sheet in your drive, omit both. For imports, check for `source_file_id` first. If supported, pass the upload and report warnings. Otherwise use the XLSX fallback without creating a Page. Retry uncertain creation with identical arguments and key. For an existing Sheet, reuse its `page_id`.
2. Use `inspect_artifact` for read-only tasks and before editing an existing, imported, or recovered Sheet. Collect the needed values, formulas, and any pre-edit preview in the same inspection. Use `execute_artifact_code` to edit the supplied `workbook`. For large edits, split writes and formatting into smaller calls over just the needed cells.
   - Go straight to the first write only after a confirmed new blank create, not an import or a retry or recovery of an uncertain create. The cloud callback opens committed server state, not pending viewer edits. Take `session` alongside `workbook` and begin with `if (session?.stateVersion !== 0) return { inspectFirst: true }`. Use the only starter tab by index. Revision zero alone does not prove an existing Sheet is blank. If the guard stops the write, inspect the same Sheet, preserve conflicting collaborator data, and ask before replacing it.
3. For a pending or uncertain write, use `get_artifact_execution_status` if offered, with the original `page_id` and `idempotency_key`. Otherwise, if `execute_artifact_code` supports receipt lookup without `code`, call it once in the same task with only the original `page_id` and `idempotency_key`. If neither lookup is available or the outcome remains unclear, report the uncertainty and stop dependent work. Never resend callback code or use a new key to recover an unresolved edit. After recovery, verify the saved result before continuing.
4. For a created or edited Sheet, link to the verified Page. For a read-only question, answer from the inspected Sheet and cite the source Page.

## Using `execute_artifact_code` and `inspect_artifact`

Run one callback at a time per Sheet. Wait for each inspection or edit to finish before starting the next. Use a self-contained async JavaScript callback with the supplied `workbook` and the Quick Start APIs.

In JavaScript Code Mode, pass `code: edit.toString()`. Use a template literal for fixed formulas with nested quotes.

```js
const edit = async ({ workbook }) => {
  const sheet = workbook.worksheets.getItem("Summary");
  sheet.getRange("B2").formulas = [[`=COUNTIF('Source Data'!A2:A10,"<>")`]];
};
```
