# Merge DOCXs (Append Body Content)

## Goal
Append the body content of one `.docx` to another **while preserving OOXML fidelity** better than text-only copying.

This helper is intentionally scoped:
- **Preserves** paragraphs, runs, tables, numbering, and most formatting *inside the body*.
- **Preserves** referenced footnotes and external hyperlinks in the body and footnotes. Endnotes and bookmark conflicts need separate handling.
- **Does not** merge headers/footers/section settings across documents (it keeps the base document's section settings).
- **Does not** copy relationships for images/objects by default (safe). You can enable a looser mode if you know both docs are text-only.

## Append doc B to doc A
```bash
python scripts/merge_docx_append.py base.docx append.docx --out merged.docx
```

## Allow drawings/images (optional, less safe)
If you know both documents have compatible relationships and you are okay with best-effort behavior:
```bash
python scripts/merge_docx_append.py base.docx append.docx --out merged.docx --allow_drawings
```

## Verify
In the saved DOCX, verify that each passage points to its original footnote and that links in the body and footnotes retain their original destinations. You can inspect the DOCX XML or follow the references in Word.

Render and inspect the layout.
```bash
python render_docx.py merged.docx --output_dir out_merged
```

## Pitfalls
- When appending footnotes, the helper stops before writing if either file contains a conditional footnote reference or an appended citation points to a conditional definition. The preview can show the wrong note when a reader skips a reference. If you have Word, you can insert the file into a copy of the base document. Verify the citations and links in the saved result.
- If `append.docx` contains images or embedded objects, merging body XML alone is **not sufficient** unless you also merge relationships and binary parts. This script defaults to **refusing** drawings unless `--allow_drawings` is set.
- If styles/numbers in `append.docx` rely on definitions absent from `base.docx`, Word may substitute defaults.
- If either document contains tracked changes or comments, merge first *then* run the tracked-changes / comments tasks.
