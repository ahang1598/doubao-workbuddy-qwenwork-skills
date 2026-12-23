---
name: documents
description: Read, create, edit, redline, and comment on Word (.docx) documents. Render and inspect each page before delivering a created or edited document.
---

# Documents

Create and edit `.docx` files with native document structure. Follow the user's requested format and scope; preserve an existing document's styles, citation convention, and structure during scoped edits. Make local changes rather than rewriting the whole document. Use real Word comments and tracked changes when requested.

## Tools

- Resolve the bundled Node/Python runtimes and packages through `load_workspace_dependencies` or the runtime skill. Use those paths rather than system runtimes, global packages, or repository installs. Run builders from a writable workspace or temporary directory.
- Use `python-docx` for ordinary authoring and the bundled OOXML helpers for features such as comments, tracked changes, hyperlinks, and fields. See [creation and editing](tasks/create_edit.md) for implementation details.

## Layout

Follow the user's instructions and any supplied template or reference. For scoped edits, match the existing document and change only the requested content; do not apply new-document defaults or restyle unrelated material.

Let text and table rows flow across pages. When creating a multipage table or adjusting its page breaks, prefer one native table and repeat any header rows. Force a new page only where the user, template, or document structure requires it. A target page count alone does not determine where to break.

### Template following

Open the [template picker](references/template-elicitation.md) only when the user explicitly asks to browse or upload templates. Use a supplied template directly.

Preserve the template's fonts, character formatting, spacing, paragraph patterns, page setup, and intentional blank paragraphs unless the user requests a change. Fonts may be applied directly to text runs: retain both paragraph and run properties when replacing text. Do not delete formatted runs and recreate plain text. See [format-preserving text replacement](tasks/create_edit.md#preserve-template-formatting-when-replacing-text).

- When a retained DOCX controls the design, read [template distillation](template-distill.md) and [template creation](template-create.md). Keep the reference and task-local `artifact.md` together. The reference takes precedence over the defaults below.

### New document default styles

Use these defaults only for a new document with no template, reference, or visual direction:

- **Page and type:**  US Letter, portrait, with 1-inch margins on all sides.
- **Font:** Use Times New Roman throughout, including titles, headings, body, tables, captions, headers/footers, and notes. Set 12 pt body text; use smaller text only for readable secondary material. Set fonts on the styles in use and clear conflicting theme-font attributes.
- **Title and headings:** Use a concise title naming the subject and purpose, ideally on one line. Use native `Title` and `Heading` styles, with black text and no decorative rules or underlining. Start with a 17–19 pt title and 15 pt main headings. Headings should identify their section's subject or supported finding; omit trailing periods.
- **Spacing:** Start with 1.1 line spacing, 0 pt before and 6 pt after body paragraphs. Leave one body-line gap before main sections and 6 pt after headings. Use either paragraph spacing or a blank paragraph for the gap, not both.
- **Structure:** Use prose for explanations, consistent formatting for comparable roles or options, and tables for items with the same fields or for numeric comparisons. Present summaries as plain paragraphs without shaded boxes.
- **Page flow:** Keep headings with their next paragraph and captions with their exhibits. If needed, use a plain centered page-number field. Edit or reflow crowded content before shrinking type.
- **Tables:** Fit deliberate column widths within the margins, giving prose more room. Use light-gray borders (`#D9D9D9`), a gray or blue header with contrasting text, and pale alternating rows when using a dark header. Left-align prose, right-align comparable numbers, and align headings with their contents. Include units and periods. Add cell padding and let rows expand. Keep each header row with its first data row; check that every header label is visible and legible in the render. Top-align long entries; vertically center short ones.
- **Separators:** Do not use use dots (• or ·) or pipes (|) to separate titles, labels, or metadata. Use words, commas, semicolons, or line breaks instead. Use native bullets or numbering for lists.

When setting up these defaults in `python-docx`, disable the blue bottom border in the native `Title` style before adding the title.

```python
from docx.oxml.ns import qn

title_style = doc.styles["Title"]
for border in title_style.element.xpath("./w:pPr/w:pBdr/w:bottom"):
    border.set(qn("w:val"), "nil")
```

For placeholders, correspondence, and signature blocks, consult the optional [style details](style_guidelines.md). For each handwritten signature, reserve at least 0.6 inches of clear vertical space above the signature line, with the printed name, role, and date below it. Keep each signer's fields together; shorten or reflow nearby prose rather than compressing the signing space.

### Citations and source links inside the document

Follow the user’s requested citation style or the convention in the supplied template or example. Otherwise, choose based on the document’s purpose and audience.

- For everyday documents, including internal memos, project updates, and working drafts, use direct hyperlinks. Link each distinct source once, at the first substantive claim it supports. Repeat the link only if a later section would otherwise leave the reader unsure which source supports a claim. Use the source name or a short phrase from the claim as the link text. Point to the relevant passage when possible. If a bullet names several sources, link each name to its own source. If there’s no link the reader can use, give a short source title and locator.
- For formal documents where readers expect a bibliographic record, such as a research report prepared for publication, use Chicago-style citations in Word’s built-in footnotes. Place the superscript immediately after the supported claim. Include the author or organization, source title (linked when available), and relevant page, section, or worksheet rows.

Cite sourced facts at first use. One link or note can cover related claims from the same source. Repeat citations only when needed to make attribution clear. Do not append full-size source labels to paragraphs or bullets. Never paste chat-only citation markup, such as `:codex-file-citation{...}` into the Word document.

## Writing

Before drafting or revising prose, read the short [writing guide](writing_quality.md). For scoped edits, consult only the guidance relevant to the requested change.

Choose domain guidance by the work the reader needs to do:

| Domain | When to use it |
| --- | --- |
| [Consulting](references/consulting.md) | Optional guidance for drafting consulting or advisory memos, including organizational design, process redesign, and diligence work. |
| [Finance](references/finance.md) | Optional guidance for explaining results, assessing forecasts, or supporting a financial decision. |
| [Sales and Marketing](references/gtm.md) | Optional guidance for positioning, offers, and commercial decisions. |
| [Legal and tax](references/legal-tax.md) | Optional guidance for legal analysis, agreements, tax questions, and formal correspondence. |

User instructions and supplied templates take precedence.


## Review and delivery

Before final formatting, revise the draft using the [writing guide](writing_quality.md). Check that the title states the subject and purpose, the opening speaks in the author's voice to the reader's decision or need, and distinct responsibilities are easy to find. Cut procedural detail and repetition that obscure the point. Read for natural flow, preserving the reasoning, qualifications, and supplied facts. For scoped edits, review only the changed passages.

When sourced body text calls for native footnotes, run the focused note check and fix failures:

```bash
python scripts/footnotes_report.py output.docx --require-footnotes
```

This catches missing footnotes, unresolved references and empty or duplicate notes; it does not establish citation coverage or factual support. Check sourced bullets as well as paragraphs, including in FAQs and speaking notes. For direct hyperlinks, check that the linked words in the saved document point to the intended sources.

Render the exact DOCX you will deliver and inspect every page at 100% zoom.

```bash
python render_docx.py input.docx --output_dir rendered
```

Use the bundled Python path for this command. Use only the bundled LibreOffice resolved through the workspace dependencies, not a desktop installation. See [rendering](tasks/verify_render.md) and [renderer troubleshooting](troubleshooting/libreoffice_headless.md) when needed.

Compare the bottom of each page with the top of the next. A continuous preview can hide a forced break. If a blank page or large gap could fit the following text or rows, check the saved DOCX for manual breaks, **Page break before**, and chains of **Keep with next**. Remove unintended constraints within the requested scope.

Check for clipping, overlap, missing glyphs, table wrapping, and header or footer problems. For template-based work, compare the rendered fonts and spacing with the reference, including body text and emphasized spans. When citations apply, check that each sourced paragraph, list, and exhibit has a citation whose scope reaches it; repair missing attribution as well as broken markers. Check note readability, spacing around linked text, and source links. For documents to be signed, verify in the render that each signature line has the required clear space above it and that the whole signer block stays together. Correct defects and re-render before delivery. Render earlier during authoring when useful to resolve layout uncertainty; the required gate is the final document.

Rendering does not establish factual support or validate invisible document structures. Read the supporting source passages. For comments and tracked changes, verify the relevant OOXML anchors, relationships, and content types as well as the visible result. Use focused diagnostic helpers when the task or an observed defect calls for them; a full audit suite is not required for every document.

Deliver the requested final artifact. Keep render images, diagnostic reports, and intermediate PDFs internal unless requested. When reporting a layout check, name the renderer you used. Claim verification in Microsoft Word only if you checked the final file there. Tell the user about material limitations without adding process commentary to the document.

## Task specific implementation guides

These files contain instructions and supporting scripts for particular Word operations. Read the relevant guide before performing an operation below; ordinary edits do not require reading the whole package.

| When you need to… | Read… |
| --- | --- |
| Extract or inspect document content | [Reading and reviewing](tasks/read_review.md) |
| Transfer data between spreadsheets and Word tables | [Tables and spreadsheets](tasks/tables_spreadsheets.md) |
| Create or edit a native Word chart | [Editable charts](tasks/tables_spreadsheets.md#editable-word-charts) |
| Add or manage comments | [Comments](tasks/comments_manage.md) |
| Add tracked changes | [Tracked changes](ooxml/tracked_changes.md) |
| Accept or reject tracked changes | [Accepting and rejecting changes](tasks/clean_tracked_changes.md) |
| Insert footnotes or endnotes | [Footnotes and endnotes](tasks/footnotes_endnotes.md) |
| Insert hyperlinks | [Hyperlinks](ooxml/hyperlinks_and_fields.md#hyperlinks) |
| Add headers or footers | [Headers and footers](ooxml/hyperlinks_and_fields.md#headers-and-footers) |
| Insert page numbers | [Page-number fields](ooxml/hyperlinks_and_fields.md#page-number-field) |
| Refresh fields that show stale page numbers or references | [Updating fields](tasks/fields_update.md) |
| Add or edit mathematical equations | [Equations](tasks/equations.md) |
| Set up heading levels or numbering | [Heading hierarchy and numbering](tasks/headings_numbering.md) |
| Change page size, orientation, or margins by section | [Sections and page layout](tasks/sections_layout.md) |
| Fix inconsistent formatting | [Style cleanup](tasks/style_lint_normalize.md) |
| Apply a requested template's style definitions | [Applying style packs](tasks/templates_style_packs.md) |
| Place images | [Images and positioning](tasks/images_figures.md) |
| Add numbered captions or cross-references | [Captions and cross-references](tasks/captions_crossrefs.md) |
| Add a table of contents | [Table of contents](tasks/toc_workflow.md) |
| Link to locations within the document | [Internal navigation](tasks/navigation_internal_links.md) |
| Create or fill editable form fields | [Form controls](tasks/forms_content_controls.md) |
| Check document accessibility | [Accessibility](tasks/accessibility_a11y.md) |
| Remove personal metadata | [Metadata cleanup](tasks/privacy_scrub_metadata.md) |
| Redact or anonymize content | [Redaction](tasks/redaction_anonymization.md) |
| Restrict document editing | [Document protection](tasks/protection_restrict_editing.md) |
| Add or remove watermarks | [Watermarks](tasks/watermarks_background.md) |
| Combine documents | [Merging documents](tasks/multi_doc_merge.md) |
| Compare document versions | [Comparing documents](tasks/compare_diff.md) |

## Final response

- For created or edited documents, cite each final deliverable exactly once with `purpose="output"`, in its own paragraph. Describe the result without repeating its filename, path, or link. Do not put output directives inside prose or lists.
- For Q&A and summaries, cite each file used to support the answer with `purpose="source"`, in place of its filename. Files merely inspected need no citation. Do not emit output citations for unchanged files.
- Emit `:codex-file-citation{...}` directly, without code fences, backticks, or a Markdown-link wrapper. Set `path` to a verified absolute path on the task host and omit `mode`.

Example syntax (use actual verified paths):

```text
:codex-file-citation{path="/absolute/path/review.docx" purpose="output"}
```

For page-specific evidence, inspect the complete relevant page, including headings, table labels, notes, and sample sizes. Use a page number verified against the latest render inside a substantive sentence:

```text
The rollout depends on security approval, as described in :codex-file-citation{path="/absolute/path/review.docx" purpose="source" artifact_kind="document" page_number="4"}.
```

Document locators support only `page_number`; otherwise use a plain source citation. Do not invent paragraph, table, cell, or other object IDs.
