"""Extract PDF text as plain text (pypdfium2) or structured JSON (pdfplumber)."""

import argparse
import json
import logging
from pathlib import Path


def parse_page_spec(spec, page_count):
    """Parse a 1-based page specification like '1-5,8' into sorted page numbers."""
    if not spec:
        return list(range(1, page_count + 1))

    selected = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_str, end_str = part.split("-", 1)
            start = max(1, int(start_str)) if start_str.strip() else 1
            end = min(page_count, int(end_str)) if end_str.strip() else page_count
            selected.update(range(start, end + 1))
        else:
            page_num = int(part)
            if 1 <= page_num <= page_count:
                selected.add(page_num)
    return sorted(selected)


def extract_plain(pdf_path, output_path, pages=None):
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument(pdf_path)
    try:
        target_pages = parse_page_spec(pages, len(document))
        extracted = []
        for page_num in target_pages:
            page = document[page_num - 1]
            try:
                textpage = page.get_textpage()
                try:
                    extracted.append(textpage.get_text_bounded())
                finally:
                    textpage.close()
            finally:
                page.close()
        Path(output_path).write_text("\n\f\n".join(extracted), encoding="utf-8")
    finally:
        document.close()


def extract_structured(pdf_path, output_path, pages=None):
    import pdfplumber

    logging.getLogger("pdfminer").setLevel(logging.ERROR)

    result = []
    with pdfplumber.open(pdf_path) as pdf:
        target_pages = parse_page_spec(pages, len(pdf.pages))
        for page_num in target_pages:
            raw_page = pdf.pages[page_num - 1]
            page = raw_page.crop(raw_page.bbox, strict=False)
            words = [
                [
                    round(float(w["x0"]), 1),
                    round(float(w["top"]), 1),
                    round(float(w["x1"]), 1),
                    round(float(w["bottom"]), 1),
                    w["text"],
                ]
                for w in page.extract_words()
            ]
            result.append({
                "page": page_num,
                "width": float(page.width),
                "height": float(page.height),
                "text": page.extract_text() or "",
                "words": words,
            })

    Path(output_path).write_text(
        json.dumps({"pages": result}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def extract(pdf_path, output_path, structured=False, pages=None):
    if structured:
        extract_structured(pdf_path, output_path, pages=pages)
    else:
        extract_plain(pdf_path, output_path, pages=pages)


def main():
    parser = argparse.ArgumentParser(
        description="Extract PDF text as plain text or structured coordinate JSON."
    )
    parser.add_argument("input_pdf")
    parser.add_argument("output")
    parser.add_argument(
        "--structured",
        action="store_true",
        help="Write JSON containing page dimensions, text, and word coordinates.",
    )
    parser.add_argument(
        "--pages",
        default=None,
        help="Optional 1-based page range, e.g. '1-5,10' (defaults to all pages).",
    )
    args = parser.parse_args()
    extract(args.input_pdf, args.output, structured=args.structured, pages=args.pages)


if __name__ == "__main__":
    main()
