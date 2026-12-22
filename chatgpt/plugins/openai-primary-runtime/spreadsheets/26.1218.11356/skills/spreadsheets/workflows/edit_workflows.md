# Editing an existing spreadsheet

Treat the existing workbook as the reference. Preserve its structure, formula patterns, formatting, terminology and navigation. Extend nearby conventions unless the user explicitly requests a change.

User requests always take priority over the rules in this file.

1. Inspect the affected values, formulas and nearby examples before editing. Check formatting when extending a range. Reuse the route’s inspection and render only if you need to see the layout.
2. Change only the requested cells and their dependencies. When adding table rows, extend the table and copy the neighboring data rows’ formatting, including number formats, fonts, fills, borders and alignment. Continue any banding. Fill down formulas with adjusted references and extend applicable validation, conditional formatting, totals and chart ranges.
3. Preserve formatting on values-only edits. Prefer styling the affected range to sheet-wide autofit, wrapping or restyling unless requested.
4. Preserve unrelated tabs, hidden or grouped rows and columns, freeze panes, annotations, protection, names and native features. Keep tables, structured references, filters, pivot sources, shared formulas, external links and `INDIRECT` references intact. Add, rename, move or remove tabs only when the requested change requires it.

Follow the [verification rules](../SKILL.md#verification-rules) for the edited ranges and dependencies. Report unrelated defects without changing them.
