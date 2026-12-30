"""Extract form structure from a non-fillable PDF using pdfplumber.

This script analyzes the PDF to find:
- Text labels with their exact coordinates
- Horizontal lines (row boundaries)
- Checkboxes (small rectangles)

Output: A JSON file with the form structure that can be used to generate
accurate field coordinates for filling.

Coordinates use top-left origin in PDF points (y increases downward): "top"
stores the upper edge and "bottom" stores the lower edge, so top < bottom for a
valid box.

Usage: python extract_form_structure.py <input.pdf> <output.json>
"""

import argparse
import json
import logging

import pdfplumber


def extract_form_structure(pdf_path):
    logging.getLogger("pdfminer").setLevel(logging.ERROR)
    structure = {
        "pages": [],
        "labels": [],
        "lines": [],
        "checkboxes": [],
        "row_boundaries": []
    }

    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            page = page.crop(page.bbox, strict=False)
            page_width = float(page.width)
            page_height = float(page.height)
            structure["pages"].append({
                "page_number": page_num,
                "width": page_width,
                "height": page_height
            })

            for word in page.extract_words():
                structure["labels"].append({
                    "page": page_num,
                    "text": word["text"],
                    "x0": round(float(word["x0"]), 1),
                    "top": round(float(word["top"]), 1),
                    "x1": round(float(word["x1"]), 1),
                    "bottom": round(float(word["bottom"]), 1)
                })

            for line in page.lines:
                x0 = float(line["x0"])
                x1 = float(line["x1"])
                top = float(line["top"])
                bottom = float(line["bottom"])
                midpoint_y = (top + bottom) / 2
                if (
                    abs(bottom - top) <= 1.5
                    and abs(x1 - x0) > page_width * 0.5
                    and 0 <= midpoint_y <= page_height
                    and max(x0, x1) >= 0
                    and min(x0, x1) <= page_width
                ):
                    structure["lines"].append({
                        "page": page_num,
                        "y": round(midpoint_y, 1),
                        "x0": round(min(x0, x1), 1),
                        "x1": round(max(x0, x1), 1)
                    })

            for rect in page.rects:
                x0 = float(rect["x0"])
                top = float(rect["top"])
                x1 = float(rect["x1"])
                bottom = float(rect["bottom"])
                width = x1 - x0
                height = bottom - top
                center_x = (x0 + x1) / 2
                center_y = (top + bottom) / 2
                if (
                    5 <= width <= 15
                    and 5 <= height <= 15
                    and abs(width - height) < 2
                    and 0 <= center_x <= page_width
                    and 0 <= center_y <= page_height
                ):
                    structure["checkboxes"].append({
                        "page": page_num,
                        "x0": round(x0, 1),
                        "top": round(top, 1),
                        "x1": round(x1, 1),
                        "bottom": round(bottom, 1),
                        "center_x": round(center_x, 1),
                        "center_y": round(center_y, 1)
                    })

    lines_by_page = {}
    for line in structure["lines"]:
        page = line["page"]
        if page not in lines_by_page:
            lines_by_page[page] = []
        lines_by_page[page].append(line["y"])

    for page, y_coords in lines_by_page.items():
        y_coords = sorted(set(y_coords))
        for i in range(len(y_coords) - 1):
            structure["row_boundaries"].append({
                "page": page,
                "row_top": y_coords[i],
                "row_bottom": y_coords[i + 1],
                "row_height": round(y_coords[i + 1] - y_coords[i], 1)
            })

    return structure


def main():
    """Parse arguments and extract visible form structure as JSON."""
    parser = argparse.ArgumentParser(
        description="Extract labels, lines, and checkboxes from a PDF form."
    )
    parser.add_argument("input_pdf", help="Path to the input PDF")
    parser.add_argument("output_json", help="Path for the output JSON file")
    args = parser.parse_args()

    print(f"Extracting structure from {args.input_pdf}...")
    structure = extract_form_structure(args.input_pdf)

    with open(args.output_json, "w", encoding="utf-8") as f:
        json.dump(structure, f, ensure_ascii=False, indent=2)

    print(f"Found:")
    print(f"  - {len(structure['pages'])} pages")
    print(f"  - {len(structure['labels'])} text labels")
    print(f"  - {len(structure['lines'])} horizontal lines")
    print(f"  - {len(structure['checkboxes'])} checkboxes")
    print(f"  - {len(structure['row_boundaries'])} row boundaries")
    print(f"Saved to {args.output_json}")


if __name__ == "__main__":
    main()
