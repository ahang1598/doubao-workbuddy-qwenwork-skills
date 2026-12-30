"""Fill non-interactive PDF forms by overlaying text into page content.

Uses ReportLab to draw positioned text onto a transparent overlay and pypdf to
merge it onto the target pages while respecting CropBox origin, /UserUnit, and
page rotation. Built-in CID fonts are used automatically for CJK text so output
PDFs stay compact without embedding multi-megabyte system font files.
"""

import argparse
import hashlib
import io
import json
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


def page_geometry(page):
    """Return displayed visible page size in points and inverse transform to user space."""
    media, crop = page.mediabox, page.cropbox
    left = max(float(media.left), float(crop.left))
    bottom = max(float(media.bottom), float(crop.bottom))
    right = min(float(media.right), float(crop.right))
    top = min(float(media.top), float(crop.top))
    width, height = right - left, top - bottom
    unit = float(page.get("/UserUnit", 1))
    rotation = int(page.get("/Rotate", 0)) % 360
    scale = 1 / unit
    transforms = {
        0: (scale, 0, 0, scale, left, bottom),
        90: (0, scale, -scale, 0, left + width, bottom),
        180: (-scale, 0, 0, -scale, left + width, bottom + height),
        270: (0, -scale, scale, 0, left, bottom + height),
    }
    if rotation in (90, 270):
        width, height = height, width
    return width * unit, height * unit, transforms.get(rotation, transforms[0])


def transform_topleft_to_pdf(bbox, pdf_width, pdf_height, src_width=None, src_height=None):
    """Convert top-left [x0, top, x1, bottom] to bottom-left (left, bottom, right, top)."""
    x_scale = 1.0 if src_width is None else pdf_width / float(src_width)
    y_scale = 1.0 if src_height is None else pdf_height / float(src_height)
    left = float(bbox[0]) * x_scale
    right = float(bbox[2]) * x_scale
    top_pdf = pdf_height - float(bbox[1]) * y_scale
    bottom_pdf = pdf_height - float(bbox[3]) * y_scale
    return left, bottom_pdf, right, top_pdf


def color_from_hex(value):
    value = str(value).lstrip("#")
    if len(value) != 6:
        return (0.0, 0.0, 0.0)
    return tuple(int(value[index:index + 2], 16) / 255.0 for index in (0, 2, 4))


def contains_non_latin1(text):
    return any(ord(char) > 255 for char in text)


def resolve_font(entry_text, text):
    """Select a compact ReportLab font for the given text."""
    font_path = entry_text.get("font_path")
    if font_path:
        resolved = Path(font_path).expanduser().resolve()
        font_name = "PDFForm_" + hashlib.sha256(str(resolved).encode()).hexdigest()[:12]
        if font_name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(font_name, str(resolved)))
        return font_name

    if contains_non_latin1(text):
        cid_name = "STSong-Light"
        if cid_name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(UnicodeCIDFont(cid_name))
        return cid_name

    requested = str(entry_text.get("font", "Helvetica")).lower()
    aliases = {
        "arial": "Helvetica",
        "helvetica": "Helvetica",
        "helvetica-bold": "Helvetica-Bold",
        "times": "Times-Roman",
        "times new roman": "Times-Roman",
        "times-roman": "Times-Roman",
        "courier": "Courier",
    }
    return aliases.get(requested, "Helvetica")


def fill_pdf_form(input_pdf_path, fields_json_path, output_pdf_path):
    with open(fields_json_path, "r", encoding="utf-8") as f:
        fields_data = json.load(f)

    writer = PdfWriter(clone_from=input_pdf_path)
    pages_meta = {item["page_number"]: item for item in fields_data["pages"]}

    fields_by_page = {}
    for field in fields_data["form_fields"]:
        entry_text = field.get("entry_text", {})
        text = entry_text.get("text")
        if not text:
            continue
        fields_by_page.setdefault(field["page_number"], []).append(field)

    entry_count = 0
    for page_num, page_fields in sorted(fields_by_page.items()):
        page = writer.pages[page_num - 1]
        page_info = pages_meta[page_num]
        pdf_width, pdf_height, inverse = page_geometry(page)

        buffer = io.BytesIO()
        overlay_canvas = canvas.Canvas(buffer, pagesize=(pdf_width, pdf_height))

        for field in page_fields:
            entry_text = field["entry_text"]
            text = str(entry_text["text"])
            font_size = float(entry_text.get("font_size", 14))
            font_name = resolve_font(entry_text, text)
            r, g, b = color_from_hex(entry_text.get("font_color", "000000"))

            if "pdf_width" in page_info:
                left, bottom, _, top = transform_topleft_to_pdf(
                    field["entry_bounding_box"],
                    pdf_width,
                    pdf_height,
                )
            else:
                left, bottom, _, top = transform_topleft_to_pdf(
                    field["entry_bounding_box"],
                    pdf_width,
                    pdf_height,
                    src_width=page_info["image_width"],
                    src_height=page_info["image_height"],
                )

            overlay_canvas.setFont(font_name, font_size)
            overlay_canvas.setFillColorRGB(r, g, b)

            lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
            leading = font_size * 1.2
            baseline = max(top - font_size * 0.85, bottom)
            for line in lines:
                overlay_canvas.drawString(left, baseline, line)
                baseline -= leading
            entry_count += 1

        overlay_canvas.save()
        buffer.seek(0)
        overlay_page = PdfReader(buffer).pages[0]
        page.merge_transformed_page(overlay_page, inverse, expand=False)

    if hasattr(writer, "compress_identical_objects"):
        writer.compress_identical_objects()

    with open(output_pdf_path, "wb") as f:
        writer.write(f)

    print(f"Successfully filled PDF form and saved to {output_pdf_path}")
    print(f"Added {entry_count} text entries")


def main():
    """Parse arguments and fill a non-interactive PDF form."""
    parser = argparse.ArgumentParser(
        description="Fill a non-interactive PDF form by overlaying text onto pages."
    )
    parser.add_argument("input_pdf", help="Path to the input PDF")
    parser.add_argument("fields_json", help="Path to the fields JSON file")
    parser.add_argument("output_pdf", help="Path for the filled output PDF")
    args = parser.parse_args()

    fill_pdf_form(args.input_pdf, args.fields_json, args.output_pdf)


if __name__ == "__main__":
    main()
