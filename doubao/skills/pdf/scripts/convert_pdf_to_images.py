"""Render PDF pages to size-limited PNG images using pypdfium2."""

import argparse
import os

import pypdfium2 as pdfium


def parse_page_spec(spec, page_count):
    """Parse a 1-based page specification like '1-3,5' into sorted page numbers."""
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


def convert(pdf_path, output_dir, max_dim=1000, pages=None):
    os.makedirs(output_dir, exist_ok=True)
    document = pdfium.PdfDocument(pdf_path)
    try:
        page_count = len(document)
        target_pages = parse_page_spec(pages, page_count)
        scale_200_dpi = 200 / 72

        for index in target_pages:
            page = document[index - 1]
            try:
                width, height = page.get_size()
                scale_to_limit = max_dim / max(width, height)
                scale = min(scale_200_dpi, scale_to_limit)
                bitmap = page.render(scale=scale)
                try:
                    image = bitmap.to_pil()
                    image_path = os.path.join(output_dir, f"page_{index}.png")
                    image.save(image_path, "PNG")
                    size = image.size
                    image.close()
                finally:
                    bitmap.close()
            finally:
                page.close()
            print(f"Saved page {index} as {image_path} (size: {size})")

        print(f"Converted {len(target_pages)} page(s) to PNG images")
    finally:
        document.close()


def main():
    """Parse arguments and render the requested PDF pages."""
    parser = argparse.ArgumentParser(
        description="Render PDF pages to size-limited PNG images."
    )
    parser.add_argument("input_pdf", help="Path to the input PDF")
    parser.add_argument("output_directory", help="Directory for rendered PNG files")
    parser.add_argument(
        "--pages",
        default=None,
        help="Optional 1-based page range, e.g. '1-3,5' (defaults to all pages).",
    )
    parser.add_argument(
        "--max-dim",
        type=int,
        default=1000,
        help="Maximum pixel dimension for each rendered page (default: 1000).",
    )
    args = parser.parse_args()
    convert(args.input_pdf, args.output_directory, max_dim=args.max_dim, pages=args.pages)


if __name__ == "__main__":
    main()
