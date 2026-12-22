# Space Sheets, Slides and Canvas

Follow the app’s editing instructions. If none are provided, use the Spaces workflow in the Spreadsheets or Presentations skill. For Canvas, see [Canvas edits](#canvas-edits).

Use the supplied Artifact Session when directed. Follow its recovery instructions and switch tools only if allowed. Stop if you can’t reach the same document.

## ChatGPT Space tools

Within a task, run `inspect_artifact` and `execute_artifact_code` calls sequentially for the same Page. These calls need a working task computer to run your code.

1. Use the same Page ID throughout. Read existing workbooks and presentations with `inspect_artifact`. For a canvas, follow the steps below. An attachment alone doesn’t authorize an edit.
2. For requested changes, call `execute_artifact_code`. Use a fresh async callback for each batch. The callback receives `session` and the existing `workbook`, `presentation` or `whiteboard`. Keep the document and its object IDs.
3. When using `inspect()` inside the callback, await or return the promise from `workbook.inspect(...)` or `presentation.inspect(...)`. Await it before continuing an edit. You can return the promise if inspection is the callback’s final operation. To send back JSONPath records, use `return (await workbook.inspect(options)).records` or `return presentation.inspect(options).then(report => report.records)`.
4. Only `committed` confirms a save. After `accepted`, a timeout or an unclear response, check `get_artifact_execution_status` if available, using the original Page ID and idempotency key. Without confirmation, check the content with `inspect_artifact`, report the uncertainty and hold retries and dependent edits.

### New blank artifacts

After creating a blank Sheet or Presentation, write directly to the starter tab or slide without a separate inspection or render.

In JavaScript Code Mode, `created` is the `create_spreadsheet` or `create_presentation` response and `key` is a fresh UUID. This Sheet example skips the write if the loaded revision is missing or has changed.

```js
const { metadata } = created.structuredContent ?? created
const edit = async ({ workbook, session }) => {
  if (session?.stateVersion !== 0) return { inspectFirst: true }
  const sheet = workbook.worksheets.getItemAt(0)
  const row = sheet.getRange("A1:B1")
  row.values = [["Units", 12]]
  return { sheetId: sheet.sheetId, name: sheet.name, values: row.values }
}
const saved = await tools.mcp__codex_apps__chatgpt_space_execute_artifact_code({
  page_id: metadata.page_id,
  idempotency_key: key,
  code: edit.toString()
})
text(saved.structuredContent ?? saved)
```

If the callback returns `inspectFirst`, inspect the same Page and ask before overwriting conflicting work.

## Canvas edits

Follow the Canvas skill when available. If you need to interpret content that’s missing from the snapshot, read it with `inspect_artifact` first. Choose the target by meaning before writing code. Don’t guess from keywords. If the target is ambiguous, ask.

When you have enough information, use one edit callback. Find existing objects by ID in `whiteboard.elements.items`. If the target is gone or the content you relied on has changed, stop without editing. Use current properties, change only what the user requested and return the result. To add a shape, use `whiteboard.shapes.add`.

## Files in cloud callbacks

Cloud artifact callbacks share files and installed dependencies with the task's shell/code tools, but not process globals. Desktop-only files are unavailable.

Use absolute paths with Node `fs`, `child_process` for installed binaries, and file URLs for imports: `await import("file:///mnt/data/helper.mjs")`. Check `process.cwd()` for the working directory. Rename rewritten modules to avoid Node's import cache; file reads see current contents. For workspace packages, use `createRequire()` rooted in that workspace.

## Images in execute_artifact_code

Render slides with `presentation.render()` inside the callback.

For direct pixel reads, set `hydrate_images: true` and pass the needed
`library-file:` URIs in `image_references`.

When adding or replacing an image in the `code` callback passed to `execute_artifact_code` for a presentation or spreadsheet Page, follow [Images from another Page](cross-page-images.md) for cross-Page references, reuse confirmed destination images, or call `upload_artifact_images` to obtain one. The `paths` parameter of `upload_artifact_images` must point to PNG, JPEG, GIF or WebP files that already exist in the task workspace container, using absolute paths such as `/mnt/data/photo.png`, rather than `file://` URLs or paths on the user's computer. Prefer batches of at most four images; the tool accepts at most 16 paths, 10 MiB per image and 16 MiB total per call. Resize or recompress oversized images before uploading.

Pass each reference in the `image_references` parameter of that `execute_artifact_code` call and use the same reference as the image object's `path` inside its `code` callback. In these callbacks, do not embed bytes, blobs, base64 or `dataUrl` values in image objects or set their `path` to a task file path. Keep successful references from a partial upload. An `unknown` upload may already have persisted: check the Page's attachments before attempting it again; `get_artifact_execution_status` resolves edits, not uploads.

## Newly installed fonts in ChatGPT Space tools

If exposed, `font_files_to_load` accepts absolute `.ttf`/`.otf` file paths, not directories or globs. Fonts affect rendering/measurement, are not embedded, and cannot replace loaded application faces.

Omit while rendering works. If it stops, pass paths again; reinstall missing files first. Unchanged files are deduplicated.

Font loading is best effort: check edit `status` separately from `font_loading`. Repair fonts through `inspect_artifact`, never by replaying a saved/accepted edit. Resolve unknown edits with `get_artifact_execution_status`.

- `disabled` / `runtime_unsupported`: use available fonts; report incompatibility if needed.
- `memory_limit`: use loaded fonts; avoid repeated registration attempts.
- `registration_failed`: follow `error_details`; fix paths/permissions, replace invalid files, use loaded faces for collisions, or fewer/smaller files for budget errors. A failed batch may have loaded earlier files.
