# Task: Create / edit a DOCX

## Default tool: python-docx
Use `python-docx` for:
- paragraphs/runs
- built-in styles (Title / Heading 1 / Heading 2)
- tables (structure + cell text + basic formatting)
- simple headers/footers and margins

## Practical python-docx gotchas

### 1) Put a page number opposite a footer label

Start with an empty, left-aligned footer paragraph. Word’s alignment tab puts the field at the right margin even when the Footer style has a center tab stop.

```python
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

p = section.footer.paragraphs[0]
p.alignment = WD_ALIGN_PARAGRAPH.LEFT
p.add_run(footer_label)
tab = OxmlElement("w:ptab")
for attribute, value in (("alignment", "right"), ("relativeTo", "margin"), ("leader", "none")):
    tab.set(qn("w:" + attribute), value)
p.add_run()._r.append(tab)
field = OxmlElement("w:fldSimple")
field.set(qn("w:instr"), "PAGE")
p._p.append(field)
```

When a template uses a header or footer table, keep that layout. If you add a table there, pass the usable page width to `add_table`.

### 2) “Clear header paragraph” isn’t always one call
When editing a template header, replace its text in place and preserve the existing run and paragraph properties. Clearing runs and rebuilding plain text discards directly applied fonts and other character formatting.

### 3) Tracked changes and comments are not first-class
If the user requests *real* tracked changes or *real* Word comments, plan for OOXML patching (see `ooxml/`).

## Preserve template formatting when replacing text

Start from a copy of the template. Named styles alone do not capture its appearance: a run can carry its own font, size, language, emphasis, or spacing. Retain both `w:pPr` and `w:rPr`, and change the intended `w:t` text. In `python-docx`, assigning `paragraph.text` or `cell.text` discards run formatting; edit existing runs instead. When reusing a paragraph pattern, copy its run properties as well as its paragraph properties.

For an exact replacement in a plain-text paragraph, import `replace_plain_text` from `scripts/docx_ooxml_patch.py` (put the skill's `scripts` directory on your import path):

```python
from docx_ooxml_patch import replace_plain_text

replace_plain_text(paragraph._p, "Old text", "Replacement text")
```

The helper retains the existing XML formatting and requires one unambiguous match. It rejects replacements across different character formatting or paragraphs containing fields, hyperlinks, drawings, or other structured content; edit those specific runs or structures explicitly. For mixed emphasis, replace each formatted span separately rather than flattening the paragraph. Do not override a template font with the new-document default.

## Review before delivery
Render during authoring when useful to resolve layout uncertainty. Before delivery, render the final DOCX and inspect every page as described in [verify/render](verify_render.md). The renderer uses a PDF step internally; `--emit_pdf` can retain it when needed.

## Output hygiene
Keep `/mnt/data` clean: deliverables only unless the user asks for intermediate render artifacts.
