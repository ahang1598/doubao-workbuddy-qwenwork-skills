---
name: pdf
description: Use for any PDF tasks, including reading, creating, editing and converting PDFs.
metadata:
  version: v22
---

# PDF Processing Guide

## Overview

This guide covers essential PDF processing operations using Python libraries and bundled scripts. For advanced extraction, batch processing, and troubleshooting, see [reference.md](reference.md). If you need to fill out a PDF form, read [forms.md](forms.md) and follow its instructions.

## Rules

- **Preserve originals**: For existing-PDF editing, prioritize modifying a copy of the original PDF (or reusing its embedded images and graphics when re-layout is needed), and write output to a new file.
- **Library selection**: Use the right Python library for each task and avoid system CLIs when these libraries handle the job:
  - `pypdfium2` for fast plain-text extraction and rendering pages to PNG images.
  - `pdfplumber` for table extraction, layout-preserving text, and coordinate-based structure extraction.
  - `pypdf` for merging, splitting, rotating, cropping, watermarking, metadata, encryption, extracting embedded images, and AcroForm fields.
  - `reportlab` for creating new PDFs and drawing text overlays.
  - `Pillow` for image cropping and image saving.
- **On-demand installation**: Install only the missing package(s) needed for the current task in a single `pip install` command (for example, `pip install pypdfium2` for rendering/text or `pip install pypdf` for merge/split). Do not reinstall packages that are already available or repeat `pip install` across steps. See [requirements.txt](requirements.txt) for the full package list.
- **Translation routing**: When users ask to translate a PDF without specifying an output format, deliver a simple format (such as Markdown) by default. If the user explicitly specifies an output format, follow it.
- **Avoid size bloat and redundant rendering or reads**:
  - For CJK text in ReportLab, prefer built-in CID fonts (such as `UnicodeCIDFont("STSong-Light")`) or a single TrueType font (`.ttf`, or a TrueType `.ttc` via `subfontIndex=0`) registered once per document (ReportLab subsets TrueType fonts automatically) and set `wordWrap="CJK"` on Chinese `ParagraphStyle`s. Avoid unpacking multi-megabyte CFF `.otf` fonts into a PDF; if an external CFF font must be subsetted with `fontTools.subset`, set `options.retain_gids = True`.
  - When saving modified, merged, or overlaid PDFs with `pypdf`, call `writer.compress_identical_objects()` before writing. When extracting or reusing embedded images, preserve their original compressed bytes (`image.data`) instead of decoding and re-encoding uncompressed bitmaps.
  - Do not render pages solely to obtain text or coordinates that `pypdfium2` or `pdfplumber` can extract directly; do not treat page-by-page visual inspection of generated PDFs as a routine step, and do not repeatedly render or read the same page without a new issue or relevant change.

## Quick Start

```python
import pypdfium2 as pdfium

document = pdfium.PdfDocument("document.pdf")
try:
    print(f"Pages: {len(document)}")
    pages = []
    for page in document:
        textpage = page.get_textpage()
        pages.append(textpage.get_text_bounded())
        textpage.close()
        page.close()
    text = "\n\n".join(pages)
finally:
    document.close()
```

For a reusable command-line path, run `python scripts/extract_pdf_text.py input.pdf output.txt`. Add `--structured` to write page dimensions, text, and word coordinates as JSON, or `--pages 1-5` to extract a page range.

## Python Libraries

### pypdfium2 - Fast Text Extraction and Page Rendering

Use `pypdfium2` for fast plain-text extraction and rendering PDF pages to PNG images without any external system binaries. It respects visible page boundaries (`CropBox`) on PDFs that share a single content stream across pages and produces clean CJK Unicode. Close documents, pages, bitmaps, and textpages promptly to keep memory low.

#### Render Pages to Images

```python
import pypdfium2 as pdfium

document = pdfium.PdfDocument("input.pdf")
try:
    for index, page in enumerate(document, start=1):
        bitmap = page.render(scale=2.0)  # ~144 DPI; increase for small text
        image = bitmap.to_pil()
        image.save(f"page_{index}.png", "PNG")
        image.close()
        bitmap.close()
        page.close()
finally:
    document.close()
```

For a reusable script with automatic size limiting and page ranges, run:
`python scripts/convert_pdf_to_images.py input.pdf pages/ --pages 1-5`

### pypdf - Page Manipulation, Watermarks, Images, Encryption, and AcroForms

#### Merge PDFs

```python
from pypdf import PdfReader, PdfWriter

writer = PdfWriter()
for pdf_path in ["doc1.pdf", "doc2.pdf", "doc3.pdf"]:
    reader = PdfReader(pdf_path)
    # Namespace identically named form fields across source documents.
    if reader.get_fields():
        reader.add_form_topname(f"doc_{len(writer.pages) + 1}")
    writer.append(reader)

writer.compress_identical_objects()
with open("merged.pdf", "wb") as output:
    writer.write(output)
```

#### Split PDF

```python
from pypdf import PdfReader, PdfWriter

reader = PdfReader("input.pdf")
for index in range(len(reader.pages)):
    writer = PdfWriter()
    writer.append(reader, pages=[index])
    with open(f"page_{index + 1}.pdf", "wb") as output:
        writer.write(output)
```

#### Extract Metadata

```python
from pypdf import PdfReader

reader = PdfReader("document.pdf")
meta = reader.metadata
if meta:
    print(meta.title)
    print(meta.author)
```

#### Rotate Pages

```python
from pypdf import PdfReader, PdfWriter

reader = PdfReader("input.pdf")
writer = PdfWriter(clone_from=reader)
writer.pages[0].rotate(90)  # Clockwise in 90-degree increments

with open("rotated.pdf", "wb") as output:
    writer.write(output)
```

#### Add Watermark

```python
from pypdf import PdfReader, PdfWriter

watermark = PdfReader("watermark.pdf").pages[0]
reader = PdfReader("document.pdf")
writer = PdfWriter(clone_from=reader)

for page in writer.pages:
    page.merge_page(watermark)

writer.compress_identical_objects()
with open("watermarked.pdf", "wb") as output:
    writer.write(output)
```

#### Extract Embedded Images

```python
from pathlib import Path
from pypdf import PdfReader

output_dir = Path("images")
output_dir.mkdir(exist_ok=True)

reader = PdfReader("input.pdf")
for page_number, page in enumerate(reader.pages, start=1):
    for image_number, image in enumerate(page.images, start=1):
        suffix = Path(image.name).suffix or ".bin"
        (output_dir / f"p{page_number}_img{image_number}{suffix}").write_bytes(image.data)
```

#### Password Protection

```python
from pypdf import PdfReader, PdfWriter

reader = PdfReader("input.pdf")
writer = PdfWriter(clone_from=reader)
writer.encrypt(
    user_password="userpassword",
    owner_password="ownerpassword",
    algorithm="AES-256",
)

with open("encrypted.pdf", "wb") as output:
    writer.write(output)
```

#### Compress PDF Size

```python
from pypdf import PdfReader, PdfWriter

reader = PdfReader("large.pdf")
writer = PdfWriter(clone_from=reader)

for page in writer.pages:
    for image in page.images:
        pil_image = image.image
        if pil_image.mode not in ("RGB", "L"):
            pil_image = pil_image.convert("RGB")
        image.replace(pil_image, quality=75)

writer.compress_identical_objects()
with open("compressed.pdf", "wb") as output:
    writer.write(output)
```

### pdfplumber - Layout-Preserving Text and Table Extraction

Use `pdfplumber` when layout preservation, word/character coordinates, or table extraction is required. On PDFs that reuse a shared content stream across pages, call `page = page.crop(page.bbox, strict=False)` before extracting text or tables.

#### Extract Text with Layout

```python
import pdfplumber

with pdfplumber.open("document.pdf") as pdf:
    for page in pdf.pages:
        text = page.extract_text(layout=True)
        print(text)
```

#### Extract Tables

```python
import pdfplumber

with pdfplumber.open("document.pdf") as pdf:
    for page_num, page in enumerate(pdf.pages, start=1):
        for table_num, table in enumerate(page.extract_tables(), start=1):
            print(f"Table {table_num} on page {page_num}:")
            for row in table:
                print(row)
```

#### Export Tables to Excel

```python
import pandas as pd
import pdfplumber

all_tables = []
with pdfplumber.open("document.pdf") as pdf:
    for page in pdf.pages:
        for table in page.extract_tables():
            if table and len(table) > 1:
                all_tables.append(pd.DataFrame(table[1:], columns=table[0]))

if all_tables:
    pd.concat(all_tables, ignore_index=True).to_excel("extracted_tables.xlsx", index=False)
```

### reportlab - Create PDFs

#### Basic PDF Creation

```python
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

c = canvas.Canvas("hello.pdf", pagesize=letter)
width, height = letter
c.drawString(100, height - 100, "Hello World!")
c.drawString(100, height - 120, "This is a PDF created with reportlab")
c.line(100, height - 140, 400, height - 140)
c.save()
```

#### Multi-Page Report with CJK Support

```python
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

# Built-in CID font: supports Simplified Chinese with zero embedded font bloat.
pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))

styles = getSampleStyleSheet()
cjk_body = ParagraphStyle("CJKBody", parent=styles["Normal"], fontName="STSong-Light", fontSize=11, leading=16, wordWrap="CJK")
cjk_title = ParagraphStyle("CJKTitle", parent=styles["Title"], fontName="STSong-Light", wordWrap="CJK")

doc = SimpleDocTemplate("report.pdf", pagesize=A4)
story = [
    Paragraph("Report Title", cjk_title),
    Spacer(1, 12),
    Paragraph("Body content supporting both English and 中文 text.", cjk_body),
    PageBreak(),
    Paragraph("Page 2 content.", cjk_body),
]
doc.build(story)
```

#### Subscripts and Superscripts

**IMPORTANT**: Never use Unicode subscript/superscript characters (₀₁₂₃₄₅₆₇₈₉, ⁰¹²³⁴⁵⁶⁷⁸⁹) in ReportLab PDFs. Built-in fonts lack these glyphs and render them as solid black boxes. ReportLab's default Latin fonts (`Helvetica`, `Times-Roman`, `Courier`) also only cover Latin-1; register a built-in CID font (e.g., `UnicodeCIDFont("STSong-Light")`) or a single `.ttf` font before drawing CJK text.

Use ReportLab's XML markup tags in `Paragraph` objects:

```python
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph

styles = getSampleStyleSheet()
chemical = Paragraph("H<sub>2</sub>O", styles["Normal"])
squared = Paragraph("x<super>2</super> + y<super>2</super>", styles["Normal"])
```

For canvas-drawn text, adjust font size and y-offset manually instead of using Unicode subscript/superscript characters.

## Common Tasks

### Read Scanned PDFs with Multimodal Vision

When a PDF has no selectable text layer, render only the needed pages with `python scripts/convert_pdf_to_images.py scanned.pdf pages/ --pages 1-5` and inspect the PNG files directly with vision. Preserve page order and page boundaries when transcribing or summarizing visible text, and increase `--max-dim` when small or faint text is not legible.

This workflow supports reading and layout understanding without creating a searchable text layer or deterministic word-level coordinates. If the user requires either, explain that an external OCR backend outside this skill is needed.

## Quick Reference

| Task | Best Tool | Command/Code |
|---|---|---|
| Fast plain-text extraction | pypdfium2 | `python scripts/extract_pdf_text.py input.pdf out.txt` |
| Render pages to images | pypdfium2 | `python scripts/convert_pdf_to_images.py input.pdf pages/` |
| Extract text with layout / coordinates | pdfplumber | `page.extract_text(layout=True)` / `extract_pdf_text.py --structured` |
| Extract tables | pdfplumber | `page.extract_tables()` |
| Merge / split / rotate / crop PDFs | pypdf | `PdfWriter.append()`, `page.rotate()`, `page.cropbox` |
| Watermark / encrypt / metadata | pypdf | `page.merge_page()`, `writer.encrypt()`, `reader.metadata` |
| Compress PDF size | pypdf + Pillow | `image.replace(..., quality=75)` + `compress_identical_objects()` |
| Extract embedded images | pypdf | `page.images` (`image.data`) |
| Create PDFs | reportlab | Canvas or Platypus (+ `UnicodeCIDFont` for CJK) |
| Read scanned PDFs | pypdfium2 + multimodal vision | Render needed pages, then inspect the images |
| Fill PDF forms | pypdf / reportlab (see [forms.md](forms.md)) | Interactive AcroForm or content-stream overlay |

## Next Steps

- For coordinate extraction, cropping, batching, large-PDF chunking, and troubleshooting, see [reference.md](reference.md)
- If you need to fill out a PDF form, follow the instructions in [forms.md](forms.md)
