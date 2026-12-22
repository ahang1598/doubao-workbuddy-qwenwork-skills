# Compact Page edits

Use this workflow only with tools actually available in the current session. Read the active schema of each tool before calling it. Use the compact tools for edits when this workflow is active. For a table layout or column widths they can’t set, follow [Check the tables](../authoring.md#check-the-tables). If an operation is unsupported by the available tools, explain the limitation before making any changes.

## Observe and retain the target

Call `read_page_md` with the exact Page ID returned by discovery. Retain its entire `structuredContent`, including `path`, Markdown, and `tables`. Copy paths and markers verbatim; do not construct, decode, shorten, or reuse them for another Page or session. Preserve the response with `store/load` across Code Mode cells.

The read describes an observed version. Each `<!-- @block:hash -->` marker identifies the following block. Keep unrelated blocks, IDs, formatting, and table contents unchanged. Opaque or unsupported content is not permission to replace the whole Page.

## Change text in place

Use `apply_page_patch` with the returned path in a Codex apply-patch `*** Update File:` patch. Every hunk line has exactly one prefix: a space for unchanged context, `-` for removed text, or `+` for inserted text. Copy exact observed text and preserve markers as unchanged context.

When the same phrase occurs in different blocks, include the intended block's unchanged marker with one leading space. For repetitions within one block, include enough neighboring lines to identify the occurrence. Do not change the first match by assumption or regenerate surrounding prose. The tool's `@@ inline` form requires a unique exact phrase within the marked block; use ordinary contextual hunks when that phrase repeats.

A blank line separates paragraphs; a single newline continues a paragraph. Follow the active tool description for inserting sections and renaming a title. Never invent or edit markers.

## Edit native tables

Use a table's current marker from `read_page_md.tables`. When available, `read_table` returns exact cell Markdown for the requested window. Header row is `0`; data rows and columns begin at `1`.

Prefer `modify_table` for row or column insertions, moves, deletions, sorts, and rectangular value replacements. Operations run in order: later indices refer to the table after earlier operations. For multiple independent insertions, account for shifted rows and check the intended relative order. Preserve unrelated cells, links, and rich formatting. Do not rewrite the entire table as Markdown to make a scoped edit.

For a targeted edit inside one rich cell, read it with `read_table` using `rows: 1` and `columns: 1`. Use the returned exact `cell_lines` with `apply_cell_patch`, its current path, marker, row, and column. Keep literal formatting tags and sufficient unchanged context to disambiguate repeated text.

## Check the save before continuing

An `applied` receipt confirms the save. Use the returned replacement path and `saved_sections` or `saved_markers` for the next edit. The previous path has been consumed. If the save is confirmed but no continuation is returned, the save still succeeded: reread for any further edit and do not replay it.

For `partial`, reconcile only rejected changes. For `unknown`, reread the Page to determine what committed before considering another write. After a stale, expired, ambiguous, or consumed observation, reread and rebuild the intended edit from current content; never alter a marker or force a stale patch through.

Read back the saved content to verify the correct target and untouched neighbors. For tables, verify intended rows, relative order, untouched cells, and native formatting. Report success only when the receipt and readback support it.
