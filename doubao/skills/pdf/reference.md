# PDF Processing Advanced Reference

This document contains advanced PDF processing patterns, performance tips, and troubleshooting recipes not covered in [SKILL.md](SKILL.md).

## pypdfium2 Advanced Rendering and Extraction

Use `pypdfium2` for fast rendering and plain-text extraction without system binaries.

### Render Selective Pages at Custom Scale

```python
import pypdfium2 as pdfium

document = pdfium.PdfDocument("document.pdf")
try:
    for page_index in [0, 2, 4]:  # 0-based indices
        page = document[page_index]
        bitmap = page.render(scale=2.0, rotation=0)
        image = bitmap.to_pil()
        image.save(f"page_{page_index + 1}.png", "PNG")
        image.close()
        bitmap.close()
        page.close()
finally:
    document.close()
```

Note: PDFium is not thread-safe. Keep `pypdfium2` operations single-threaded or guard calls with a lock.

## pdfplumber Advanced Extraction

Use `pdfplumber` when character/word coordinates, bounding-box slicing, or complex table strategies are needed. Silence noisy font warnings with `logging.getLogger("pdfminer").setLevel(logging.ERROR)`, and call `page = page.crop(page.bbox, strict=False)` on PDFs whose pages slice a shared content stream via `CropBox`.

### Extract Text with Precise Coordinates

```python
import pdfplumber

with pdfplumber.open("document.pdf") as pdf:
    page = pdf.pages[0]

    # Characters with top-left coordinates
    for char in page.chars[:10]:
        print(f"Char: '{char['text']}' at x:{char['x0']:.1f} top:{char['top']:.1f}")

    # Extract text inside a bounding box (x0, top, x1, bottom)
    bbox_text = page.within_bbox((100, 100, 400, 200)).extract_text()
```

### Advanced Table Extraction with Custom Settings

```python
import pdfplumber

with pdfplumber.open("complex_table.pdf") as pdf:
    page = pdf.pages[0]
    table_settings = {
        "vertical_strategy": "lines",
        "horizontal_strategy": "lines",
        "snap_tolerance": 3,
        "intersection_tolerance": 15,
    }
    tables = page.extract_tables(table_settings)
```

## reportlab Advanced Features

### Create Reports with Styled Tables

```python
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

data = [
    ["Product", "Q1", "Q2", "Q3", "Q4"],
    ["Widgets", "120", "135", "142", "158"],
    ["Gadgets", "85", "92", "98", "105"],
]

doc = SimpleDocTemplate("report.pdf", pagesize=A4)
styles = getSampleStyleSheet()
elements = [Paragraph("Quarterly Sales Report", styles["Title"])]

table = Table(data)
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, 0), 12),
    ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
    ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
    ("GRID", (0, 0), (-1, -1), 1, colors.black),
]))
elements.append(table)
doc.build(elements)
```

### Compact CJK Fonts in ReportLab

- **Zero-bloat default**: Register a built-in CID font (`UnicodeCIDFont("STSong-Light")` for Simplified Chinese, `HeiseiMin-W3`/`HeiseiKakuGo-W5` for Japanese, `HYSMyeongJo-Medium` for Korean). No font binary is embedded, keeping output files small.
- **Custom fonts**: When custom typography (such as sans-serif Heiti CJK) is required, register a TrueType font once via `TTFont(name, path)` (or `TTFont(name, path, subfontIndex=0)` for TrueType `.ttc` collections) so ReportLab subsets only the used glyphs. Always set `wordWrap="CJK"` on Chinese `ParagraphStyle`s. Avoid embedding full CFF `.otf` fonts; if an external CFF font must be subsetted with `fontTools.subset`, set `options.retain_gids = True`.

## Complex Workflows

### Crop Pages with pypdf

```python
from pypdf import PdfReader, PdfWriter

reader = PdfReader("input.pdf")
writer = PdfWriter(clone_from=reader)
page = writer.pages[0]

# Set CropBox (left, bottom, right, top in PDF points, bottom-left origin)
page.cropbox.lower_left = (50, 50)
page.cropbox.upper_right = (550, 750)

with open("cropped.pdf", "wb") as output:
    writer.write(output)
```

### Extract Embedded Images or Render Figure Regions

For original embedded image bytes, use `page.images` in `pypdf` (see [SKILL.md](SKILL.md)). When a figure is composed of vector graphics or needs its rendered appearance, render the page with `pypdfium2` and crop the region with `Pillow`:

```python
import pypdfium2 as pdfium

document = pdfium.PdfDocument("document.pdf")
try:
    page = document[0]
    bitmap = page.render(scale=2.0)
    image = bitmap.to_pil()
    # Crop (left, top, right, bottom) in rendered pixels
    image.crop((100, 150, 900, 650)).save("figure_1.png", "PNG")
    image.close()
    bitmap.close()
    page.close()
finally:
    document.close()
```

### Batch PDF Processing with Error Handling

```python
import glob
import logging
import os

from pypdf import PdfReader, PdfWriter
import pypdfium2 as pdfium

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def batch_process_pdfs(input_dir, operation="merge"):
    pdf_files = sorted(glob.glob(os.path.join(input_dir, "*.pdf")))

    if operation == "merge":
        writer = PdfWriter()
        for pdf_file in pdf_files:
            try:
                reader = PdfReader(pdf_file)
                if reader.get_fields():
                    reader.add_form_topname(f"doc_{len(writer.pages) + 1}")
                writer.append(reader)
                logger.info(f"Processed: {pdf_file}")
            except Exception as exc:
                logger.error(f"Failed to process {pdf_file}: {exc}")
        writer.compress_identical_objects()
        with open("batch_merged.pdf", "wb") as output:
            writer.write(output)

    elif operation == "extract_text":
        for pdf_file in pdf_files:
            try:
                document = pdfium.PdfDocument(pdf_file)
                try:
                    pages = []
                    for page in document:
                        textpage = page.get_textpage()
                        pages.append(textpage.get_text_bounded())
                        textpage.close()
                        page.close()
                finally:
                    document.close()

                output_file = pdf_file.replace(".pdf", ".txt")
                with open(output_file, "w", encoding="utf-8") as f:
                    f.write("\n\n".join(pages))
                logger.info(f"Extracted text from: {pdf_file}")
            except Exception as exc:
                logger.error(f"Failed to extract text from {pdf_file}: {exc}")
```

### Large PDFs and Chunking

For PDFs with more than 100 pages:
- Inspect page count and the first few pages (or table of contents) first, then target only the needed page ranges with `--pages`.
- Process pages in chunks and close `pypdfium2` pages/bitmaps after each page to bound memory usage.

```python
from pypdf import PdfReader, PdfWriter


def split_in_chunks(pdf_path, chunk_size=20):
    reader = PdfReader(pdf_path)
    total = len(reader.pages)
    for start in range(0, total, chunk_size):
        end = min(start + chunk_size, total)
        writer = PdfWriter()
        writer.append(reader, pages=list(range(start, end)))
        with open(f"chunk_{start // chunk_size + 1}.pdf", "wb") as output:
            writer.write(output)
```

## Optional Repair Fallback

Default workflows require no system commands. Only use `qpdf` when `pypdf` and `pypdfium2` both fail to open or rewrite a structurally damaged source PDF.

Install `qpdf` only when that failure occurs:

```bash
# macOS
brew install qpdf

# Debian or Ubuntu
sudo apt-get install qpdf
```

Rewrite to a separate output file without replacing the source:

```bash
qpdf damaged.pdf repaired.pdf
```

## Troubleshooting Common Issues

### Encrypted PDFs

```python
from pypdf import PdfReader

reader = PdfReader("encrypted.pdf")
if reader.is_encrypted:
    if not reader.decrypt("password"):
        raise ValueError("Incorrect password")
print(len(reader.pages))
```

### Corrupted PDFs

First try opening and rewriting the file with `pypdf` (`PdfReader(path, strict=False)`). If the file is truncated (missing `xref`, `trailer`, or `%%EOF`) and `qpdf` is unavailable, scan complete `<num> <gen> obj ... endobj` blocks into a temporary copy, append a rebuilt `xref` table, `trailer`, `startxref`, and `%%EOF`, and open that copy with `PdfReader(..., strict=False)` to recover intact pages. If structural damage still prevents opening in Python, use the optional `qpdf` rewrite workflow above and never overwrite the source file.

### Text Extraction Issues

If a page has visible text but `pypdfium2` and `pdfplumber` return little or no text, treat it as a scanned or outlined-text page. Render only the needed pages with `python scripts/convert_pdf_to_images.py input.pdf pages/ --pages <spec>` and inspect the page images with the multimodal model.

This skill does not bundle a deterministic OCR engine. If the task requires a searchable text layer, confidence scores, or word-level coordinates, report that an external OCR backend is required.
