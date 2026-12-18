#!/usr/bin/env python3
"""Prepare an academic paper for evidence-aware reading.

This helper intentionally performs acquisition and deterministic extraction,
not semantic interpretation. PDF extraction uses optional local backends.
"""

from __future__ import annotations

import argparse
import html
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


VERSION = "1.0.0"
DEFAULT_TIMEOUT = 30
DEFAULT_MAX_BYTES = 200 * 1024 * 1024
DEFAULT_MAX_TEXT_CHARS = 1_000_000
USER_AGENT = f"StructuredPaperCloseReadingSkill/{VERSION} (standalone)"


class MaterialError(RuntimeError):
    pass


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def collapse_space(value: Any) -> str:
    return re.sub(r"\s+", " ", html.unescape(str(value or ""))).strip()


def normalize_doi(value: str) -> str:
    doi = collapse_space(value)
    doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi, flags=re.I)
    doi = re.sub(r"^doi:\s*", "", doi, flags=re.I)
    return doi.rstrip(".,;:)]}")


def looks_like_doi(value: str) -> bool:
    return bool(re.match(r"^10\.\d{4,9}/\S+$", normalize_doi(value), re.I))


def normalize_arxiv_id(value: str) -> str:
    result = collapse_space(value)
    result = re.sub(r"^https?://(?:export\.)?arxiv\.org/(?:abs|pdf)/", "", result, flags=re.I)
    result = re.sub(r"^arxiv:\s*", "", result, flags=re.I)
    return re.sub(r"(?:\.pdf)?$", "", result, flags=re.I)


def looks_like_arxiv(value: str) -> bool:
    candidate = normalize_arxiv_id(value)
    return bool(re.match(r"^(?:\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7})(?:v\d+)?$", candidate))


def guess_input_kind(value: str, local: bool = False) -> str:
    if local:
        suffix = Path(value).suffix.lower()
        if suffix == ".pdf":
            return "local_pdf"
        if suffix in {".html", ".htm"}:
            return "local_html"
        return "local_text"
    if looks_like_doi(value):
        return "doi"
    if looks_like_arxiv(value):
        return "arxiv"
    if value.lower().startswith(("http://", "https://")):
        return "url"
    return "title_metadata"


def resolve_reference(value: str) -> tuple[str, str]:
    path = Path(value).expanduser()
    if path.exists() and path.is_file():
        return str(path.resolve()), guess_input_kind(str(path), local=True)
    kind = guess_input_kind(value)
    if kind == "doi":
        return f"https://doi.org/{urllib.parse.quote(normalize_doi(value), safe="/().")}", kind
    if kind == "arxiv":
        return f"https://arxiv.org/pdf/{urllib.parse.quote(normalize_arxiv_id(value))}.pdf", kind
    if kind == "url":
        return value, kind
    return value, kind


def read_local(path: str, max_bytes: int) -> tuple[bytes, str, str]:
    file_path = Path(path)
    size = file_path.stat().st_size
    if max_bytes > 0 and size > max_bytes:
        raise MaterialError(f"local file exceeds max byte limit: {size} > {max_bytes}")
    return file_path.read_bytes(), "", file_path.name


def fetch_remote(url: str, timeout: int, max_bytes: int) -> tuple[bytes, str, str]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/pdf,text/html,text/plain;q=0.9,*/*;q=0.5"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            content_type = response.headers.get_content_type()
            final_url = response.geturl()
            declared_length = response.headers.get("Content-Length")
            if max_bytes > 0 and declared_length and declared_length.isdigit() and int(declared_length) > max_bytes:
                raise MaterialError(f"remote content exceeds max byte limit: {declared_length} > {max_bytes}")
            data = response.read(max_bytes + 1 if max_bytes > 0 else -1)
            if max_bytes > 0 and len(data) > max_bytes:
                raise MaterialError(f"remote content exceeds max byte limit: {len(data)} > {max_bytes}")
            return data, content_type, final_url
    except urllib.error.HTTPError as exc:
        raise MaterialError(f"HTTP {exc.code} while fetching {url}") from exc
    except urllib.error.URLError as exc:
        raise MaterialError(f"network error while fetching {url}: {exc.reason}") from exc


class VisibleTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self.meta: dict[str, str] = {}
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        attributes = {key.lower(): value or "" for key, value in attrs}
        if tag in {"script", "style", "noscript", "svg", "canvas"}:
            self._skip_depth += 1
        if tag == "title":
            self._in_title = True
        if tag == "meta":
            key = attributes.get("name") or attributes.get("property") or attributes.get("itemprop")
            content = attributes.get("content", "")
            if key and content:
                self.meta[key.casefold()] = collapse_space(content)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"script", "style", "noscript", "svg", "canvas"} and self._skip_depth:
            self._skip_depth -= 1
        if tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        text = collapse_space(data)
        if not text:
            return
        if self._in_title:
            self.title_parts.append(text)
        self.text_parts.append(text)

    def result(self) -> dict[str, Any]:
        return {
            "title": collapse_space(" ".join(self.title_parts)),
            "text": "\n".join(self.text_parts),
            "meta": self.meta,
        }


def extract_pdf_with_pymupdf(data: bytes, source_path: str | None = None) -> tuple[str, int | None, str]:
    try:
        import fitz
    except ImportError:
        return "", None, "pymupdf_not_available"
    try:
        document = fitz.open(source_path) if source_path else fitz.open(stream=data, filetype="pdf")
        try:
            pages = [page.get_text("text", sort=True).strip() for page in document]
            text = "\n\n".join(f"[Page {index}]\n{page}" for index, page in enumerate(pages, start=1) if page)
            return collapse_pdf_text(text), len(document), "pymupdf"
        finally:
            document.close()
    except Exception as exc:
        return "", None, f"pymupdf_failed:{type(exc).__name__}"


def extract_pdf_with_pypdf(data: bytes, source_path: str | None = None) -> tuple[str, int | None, str]:
    try:
        from pypdf import PdfReader
    except ImportError:
        return "", None, "pypdf_not_available"
    try:
        reader = PdfReader(source_path or io.BytesIO(data))
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
        text = "\n\n".join(f"[Page {index}]\n{page}" for index, page in enumerate(pages, start=1) if page)
        return collapse_pdf_text(text), len(reader.pages), "pypdf"
    except Exception as exc:
        return "", None, f"pypdf_failed:{type(exc).__name__}"


def extract_pdf_with_pdftotext(data: bytes, source_path: str | None = None) -> tuple[str, int | None, str]:
    executable = shutil.which("pdftotext")
    if not executable:
        return "", None, "pdftotext_not_available"
    temporary_path: str | None = None
    try:
        if source_path:
            command_input = source_path
        else:
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temporary:
                temporary.write(data)
                temporary_path = temporary.name
            command_input = temporary_path
        completed = subprocess.run(
            [executable, "-layout", "-enc", "UTF-8", command_input, "-"],
            capture_output=True,
            timeout=90,
            check=False,
        )
        if completed.returncode == 0 and completed.stdout:
            return collapse_pdf_text(completed.stdout.decode("utf-8", errors="replace")), count_pdf_pages(data), "pdftotext"
        return "", None, "pdftotext_failed"
    except (OSError, subprocess.SubprocessError) as exc:
        return "", None, f"pdftotext_failed:{type(exc).__name__}"
    finally:
        if temporary_path:
            try:
                os.unlink(temporary_path)
            except OSError:
                pass


def extract_pdf(data: bytes, source_path: str | None = None) -> tuple[str, int | None, str, list[str]]:
    attempts: list[str] = []
    for extractor in (extract_pdf_with_pymupdf, extract_pdf_with_pypdf, extract_pdf_with_pdftotext):
        text, pages, method = extractor(data, source_path)
        if text:
            return text, pages, method, [f"pdf_backend_attempted:{attempt}" for attempt in attempts]
        attempts.append(method)
    return "", None, "none", [f"pdf_backend_failed:{attempt}" for attempt in attempts]


def collapse_pdf_text(value: str) -> str:
    value = value.replace("\x00", "")
    value = unicodedata.normalize("NFKC", value)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def count_pdf_pages(data: bytes) -> int | None:
    matches = re.findall(rb"/Type\s*/Page\b", data)
    return len(matches) or None


def parse_html(data: bytes, content_type: str) -> tuple[str, dict[str, str], list[str]]:
    parser = VisibleTextParser()
    parser.feed(data.decode("utf-8", errors="replace"))
    result = parser.result()
    warnings: list[str] = []
    if not result["text"]:
        warnings.append("html_has_no_visible_text")
    if "login" in result["text"].casefold() and len(result["text"]) < 2500:
        warnings.append("possible_login_or_access_page")
    if "text/html" not in content_type and not result["text"]:
        warnings.append("content_type_mismatch")
    return result["text"], {**result["meta"], "title": result["title"]}, warnings


def decode_plain_text(data: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "gb18030", "latin-1"):
        try:
            return data.decode(encoding).replace("\x00", "").strip()
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace").strip()


def is_pdf(data: bytes, content_type: str, reference: str) -> bool:
    return data.startswith(b"%PDF-") or "pdf" in content_type.lower() or reference.lower().split("?", 1)[0].endswith(".pdf")


def is_html(data: bytes, content_type: str, reference: str) -> bool:
    prefix = data[:500].lstrip().lower()
    return "html" in content_type.lower() or b"<html" in prefix or b"<!doctype html" in prefix or reference.lower().split("?", 1)[0].endswith((".html", ".htm"))


def section_lines(text: str) -> list[dict[str, Any]]:
    headings = re.compile(
        r"^(?:\d+(?:\.\d+)*[.)]?\s+)?(?:abstract|introduction|background|related work|literature review|method(?:s|ology)?|materials and methods|data|experiment(?:s)?|results?|discussion|conclusion(?:s)?|limitations?|appendix|references|supplement(?:ary)?)$",
        re.I,
    )
    records: list[dict[str, Any]] = []
    current = "Preamble"
    for line_number, raw_line in enumerate(text.splitlines(), 1):
        line = collapse_space(raw_line)
        if not line:
            continue
        if len(line) <= 100 and headings.match(line.strip(" .:")):
            current = line
        records.append({"line": line_number, "section": current, "text": line})
    return records


def evidence_candidates(text: str, limit: int = 30) -> list[dict[str, Any]]:
    key_terms = re.compile(r"\b(we (?:propose|find|show|evaluate|collect)|research question|hypothes|sample|dataset|method|result|conclusion|limitation|significant|accuracy|f1|auc|table|figure|p ?<|confidence interval)\b", re.I)
    candidates: list[dict[str, Any]] = []
    for record in section_lines(text):
        if key_terms.search(record["text"]):
            candidates.append(record)
        if len(candidates) >= limit:
            break
    return candidates


def guess_title(text: str, html_meta: dict[str, str] | None = None) -> str:
    meta = html_meta or {}
    for key in ("citation_title", "dc.title", "og:title", "title"):
        if meta.get(key):
            return collapse_space(meta[key])
    for line in text.splitlines():
        candidate = collapse_space(line)
        if candidate and len(candidate) <= 300 and not re.match(r"^(abstract|introduction|keywords?)$", candidate, re.I):
            return candidate
    return "未知标题"


def extract_material(reference: str, timeout: int, max_bytes: int, max_text_chars: int) -> dict[str, Any]:
    resolved, input_kind = resolve_reference(reference)
    local_path = resolved if Path(resolved).exists() else None
    warnings: list[str] = []
    content_type = ""
    final_reference = resolved
    source_hash = ""
    try:
        if local_path:
            data, content_type, display_name = read_local(local_path, max_bytes)
        elif input_kind in {"url", "doi", "arxiv"}:
            data, content_type, final_reference = fetch_remote(resolved, timeout, max_bytes)
            display_name = final_reference
        else:
            return {
                "input": reference,
                "input_kind": input_kind,
                "fulltext_available": False,
                "analysis_scope": "metadata_only",
                "text": "",
                "title": reference,
                "extraction_warnings": ["title_or_metadata_only_input"],
                "generated_at": now_iso(),
            }
    except (OSError, MaterialError) as exc:
        return {
            "input": reference,
            "resolved_reference": resolved,
            "input_kind": input_kind,
            "fulltext_available": False,
            "analysis_scope": "metadata_only",
            "text": "",
            "title": reference,
            "extraction_warnings": [str(exc)],
            "generated_at": now_iso(),
        }

    import hashlib

    source_hash = hashlib.sha256(data).hexdigest()
    html_meta: dict[str, str] = {}
    extraction_method = "plain_text"
    pages: int | None = None
    if is_pdf(data, content_type, final_reference):
        text, extracted_pages, extraction_method, extraction_warnings = extract_pdf(data, local_path)
        pages = extracted_pages or count_pdf_pages(data)
        warnings.extend(extraction_warnings)
        if not text:
            warnings.append("pdf_text_extraction_empty_possible_scan")
        if extraction_method in {"pypdf", "pdftotext"}:
            warnings.append("pdf_page_layout_may_be_disordered; verify tables and figures against the original")
    elif is_html(data, content_type, final_reference):
        text, html_meta, html_warnings = parse_html(data, content_type)
        extraction_method = "html_parser"
        warnings.extend(html_warnings)
    else:
        text = decode_plain_text(data)
        extraction_method = "plain_text"

    if max_text_chars > 0:
        text = text[:max_text_chars]
    if max_text_chars > 0 and len(text) >= max_text_chars:
        warnings.append(f"text_truncated_at_{max_text_chars}_characters")
    if not text:
        warnings.append("no_extractable_text")
    scope = "full_text" if text and (is_pdf(data, content_type, final_reference) or is_html(data, content_type, final_reference) or input_kind == "local_text") else "metadata_only"
    if scope == "full_text" and "no_extractable_text" in warnings:
        scope = "metadata_only"
    records = section_lines(text)
    return {
        "input": reference,
        "input_kind": input_kind,
        "resolved_reference": final_reference,
        "display_name": display_name,
        "content_type": content_type or "unknown",
        "content_bytes": len(data),
        "sha256": source_hash,
        "fulltext_available": bool(text),
        "analysis_scope": scope,
        "extraction_method": extraction_method,
        "pages": pages,
        "title": guess_title(text, html_meta),
        "metadata": html_meta,
        "sections": sorted({record["section"] for record in records if record["section"] != "Preamble"}),
        "text": text,
        "evidence_candidates": evidence_candidates(text),
        "extraction_warnings": warnings,
        "generated_at": now_iso(),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Prepare a paper for evidence-aware reading")
    subparsers = parser.add_subparsers(dest="command", required=True)
    inspect = subparsers.add_parser("inspect", help="fetch and extract one paper")
    inspect.add_argument("--input", required=True, help="local file, URL, DOI, arXiv ID, or title")
    inspect.add_argument("--output", help="write JSON to this path instead of stdout")
    inspect.add_argument("--format", choices=("json", "text"), default="json")
    inspect.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    inspect.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES, help="Maximum input bytes; 0 disables the cap")
    inspect.add_argument("--max-text-chars", type=int, default=DEFAULT_MAX_TEXT_CHARS, help="Maximum extracted characters; 0 keeps all text")
    return parser


def render_text(material: dict[str, Any]) -> str:
    lines = [
        f"Title: {material.get('title', '未知标题')}",
        f"Input kind: {material.get('input_kind', 'unknown')}",
        f"Resolved reference: {material.get('resolved_reference', '')}",
        f"Full text available: {material.get('fulltext_available', False)}",
        f"Analysis scope: {material.get('analysis_scope', 'unknown')}",
        f"Extraction method: {material.get('extraction_method', 'unknown')}",
        f"Pages: {material.get('pages') or 'unknown'}",
        f"Sections: {', '.join(material.get('sections', [])) or 'none detected'}",
        f"Warnings: {'; '.join(material.get('extraction_warnings', [])) or 'none'}",
        "",
        material.get("text", ""),
    ]
    return "\n".join(lines).strip() + "\n"


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command != "inspect":
        return 2
    material = extract_material(args.input, args.timeout, args.max_bytes, args.max_text_chars)
    if args.format == "text":
        rendered = render_text(material)
    else:
        rendered = json.dumps(material, ensure_ascii=False, indent=2)
    if args.output:
        output_path = Path(args.output).expanduser()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + ("" if rendered.endswith("\n") else "\n"), encoding="utf-8")
    else:
        print(rendered)
    return 0 if material.get("fulltext_available") else 1


if __name__ == "__main__":
    raise SystemExit(main())
