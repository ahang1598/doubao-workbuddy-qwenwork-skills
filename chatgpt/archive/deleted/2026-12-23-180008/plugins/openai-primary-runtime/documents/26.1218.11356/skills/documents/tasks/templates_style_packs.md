# Templates / Style Packs (DOTX) — apply consistent styles

## Goal
Apply a `.dotx` (or template `.docx`) style pack onto an existing report to improve professionalism and reduce bespoke styling.

## Key idea
A Word template is mostly:
- `word/styles.xml` (style definitions)
- `word/theme/theme1.xml` (colors/fonts)
- optional: `word/fontTable.xml`, `word/numbering.xml`

This workflow applies a requested style pack to an existing report. To create from a supplied document template, copy that document and preserve its content patterns instead. Direct formatting (fonts, bold, size, and other run properties) can be an intentional part of the template; copying named styles alone does not preserve it. See [format-preserving replacement](create_edit.md#preserve-template-formatting-when-replacing-text).

## Steps
1. Apply the template parts to your doc:
   ```bash
   python scripts/apply_template_styles.py --template template.dotx --target report.docx --out report_styled.docx
   ```

2. Render and review:
   ```bash
   python render_docx.py report_styled.docx --output_dir out_styled
   ```

## Render → PNG review checklist
- Typography looks consistent (headings/body)
- Spacing and margins still acceptable
- Tables didn’t reflow in a way that breaks readability
- Page count changes are acceptable

## Pitfalls
- Style packs can change pagination. That’s expected.
- Do not remove direct formatting from a supplied template unless the user requested that restyling.
- Custom style IDs in the target may be overwritten.
