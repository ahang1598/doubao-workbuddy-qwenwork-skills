from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from docx_fonts import (
    FontInventory,
    QuotePatchResult,
    choose_quote_font,
    detect_installed_fonts,
    patch_quote_runs,
    validate_reference_docx,
)
from legal_report_lint import lint_report

SKILL_ROOT = Path(__file__).resolve().parents[1]
REFERENCE_DOCX = SKILL_ROOT / "assets" / "legal-report-reference.docx"

PANDOC_FROM = "markdown-smart+pipe_tables+raw_html+footnotes"
PANDOC_TIMEOUT_SECONDS = 120

ANCHOR_RE = re.compile(r'<a id="((?:case-[1-9]\d*)|(?:norm-[A-Za-z0-9_-]+))"></a>')
CASE_LINK_RE = re.compile(r"\]\(#case-")

def _mark_body_case_quotes(text: str) -> tuple[str, int]:
    lines = text.split("\n")
    out: list[str] = []
    block: list[str] = []
    converted = 0

    def flush() -> None:
        nonlocal converted
        if not block:
            return
        if any(CASE_LINK_RE.search(ln) for ln in block):
            converted += 1
            out.append('::: {custom-style="CaseQuoteBody"}')
            for ln in block:
                out.append(re.sub(r"^> ?", "", ln, count=1))
            out.append(":::")
        else:
            out.extend(block)
        block.clear()

    for line in lines:
        if line.startswith(">"):
            block.append(line)
        else:
            flush()
            out.append(line)
    flush()
    return "\n".join(out), converted

def preprocess(markdown: str) -> tuple[str, int]:
    text = ANCHOR_RE.sub(lambda m: f"[]{{#{m.group(1)}}}", markdown)
    text = re.sub(r"<br\s*/?>", r"\\\n", text)
    text = re.sub(
        r"^>\s*日期：(.+)$",
        lambda m: f'::: {{custom-style="Date"}}\n日期：{m.group(1)}\n:::',
        text,
        flags=re.MULTILINE,
    )
    text, case_quote_blocks = _mark_body_case_quotes(text)
    return text, case_quote_blocks

def check_deps() -> int:
    failures: list[str] = []
    warnings: list[str] = []

    pandoc_path = shutil.which("pandoc")
    if pandoc_path:
        try:
            result = subprocess.run(
                [pandoc_path, "--version"], capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                first_line = result.stdout.splitlines()[0] if result.stdout else "unknown"
                print(f"  [OK] Pandoc: {first_line}")
            else:
                failures.append(f"pandoc --version 返回非零退出码 {result.returncode}")
        except subprocess.TimeoutExpired:
            failures.append("pandoc --version 超时（>5s）")
        except OSError as error:
            failures.append(f"pandoc 无法执行: {error}")
    else:
        failures.append("Pandoc 未安装。DOCX 导出需要 pandoc（HTML/PDF 导出不受影响）。")

    try:
        validate_reference_docx(REFERENCE_DOCX)
        print(f"  [OK] 版式模板: {REFERENCE_DOCX.name}（ZIP/样式校验通过）")
    except ValueError as error:
        failures.append(str(error))

    inventory = detect_installed_fonts()
    for warning in inventory.warnings:
        warnings.append(f"字体探测: {warning}")
    decision = choose_quote_font(inventory)
    status = decision.message

    print()
    if failures:
        print("=== 依赖预检失败 ===")
        for failure in failures:
            print(f"  [FAIL] {failure}")
        for warning in warnings:
            print(f"  [WARN] {warning}")
        return 1
    for warning in warnings:
        print(f"  [WARN] {warning}")
    print(f"=== DOCX 导出状态: {status} ===")
    return 0

def _validate_docx(docx_path: Path, expected_case_quotes: int) -> None:
    with zipfile.ZipFile(docx_path) as archive:
        names = archive.namelist()
        document = archive.read("word/document.xml").decode("utf-8")
        footnotes = (
            archive.read("word/footnotes.xml").decode("utf-8")
            if "word/footnotes.xml" in names
            else ""
        )

    bookmarks = set(re.findall(r'bookmarkStart[^>]*w:name="([^"]+)"', document))
    doc_links = set(re.findall(r'w:anchor="([^"]+)"', document))
    foot_links = set(re.findall(r'w:anchor="([^"]+)"', footnotes)) if footnotes else set()
    dangling = (doc_links | foot_links) - bookmarks
    if dangling:
        raise ValueError(f"内部链接缺少书签目标: {sorted(dangling)}")

    footnote_refs = set(re.findall(r'<w:footnoteReference w:id="(\d+)"', document))
    footnote_defs = (
        set(re.findall(r'<w:footnote w:id="(\d+)"', footnotes)) - {"-1", "0"}
        if footnotes
        else set()
    )
    if footnote_refs != footnote_defs:
        missing = footnote_refs - footnote_defs
        extra = footnote_defs - footnote_refs
        raise ValueError(
            f"脚注引用与定义不一致: 缺定义 {sorted(missing)}，多定义 {sorted(extra)}"
        )

    if expected_case_quotes:
        actual = document.count('<w:pStyle w:val="CaseQuoteBody"')
        if actual < expected_case_quotes:
            raise ValueError(
                f"正文法院摘引样式段落数 {actual} 少于预处理计数 {expected_case_quotes}"
            )

def _ensure_distinct_paths(md_path: Path, docx_path: Path) -> None:
    resolved = [p.resolve() for p in (md_path, docx_path, REFERENCE_DOCX)]
    labels = ("输入", "输出", "版式模板")
    for i in range(len(resolved)):
        for j in range(i + 1, len(resolved)):
            if resolved[i] == resolved[j]:
                raise ValueError(f"{labels[i]}路径与{labels[j]}路径重合: {resolved[i]}")

def convert(
    md_path: Path,
    docx_path: Path,
    run_lint: bool = True,
    font_inventory: FontInventory | None = None,
) -> Path:
    if run_lint:
        issues = lint_report(md_path)
        if issues:
            details = "\n".join(
                f"{md_path}:{issue.line}: {issue.code} {issue.message}" for issue in issues
            )
            raise ValueError(f"legal report lint failed:\n{details}")

    pandoc_path = shutil.which("pandoc")
    if not pandoc_path:
        raise ValueError(
            "Pandoc 未安装，DOCX 无法生成。请安装 pandoc 后重试；"
            "HTML/PDF 导出不受影响（由 md_to_pdf_fast.py 负责）。"
        )
    validate_reference_docx(REFERENCE_DOCX)
    _ensure_distinct_paths(md_path, docx_path)

    markdown = md_path.read_text(encoding="utf-8")
    processed, expected_case_quotes = preprocess(markdown)

    if font_inventory is None:
        font_inventory = detect_installed_fonts()
    decision = choose_quote_font(font_inventory)

    docx_path.parent.mkdir(parents=True, exist_ok=True)
    fd, staging_name = tempfile.mkstemp(
        prefix=docx_path.name + ".", suffix=".staging.tmp", dir=docx_path.parent
    )
    os.close(fd)
    staging = Path(staging_name)
    staging.unlink()
    processed_fd, processed_md_name = tempfile.mkstemp(prefix="md_to_docx.", suffix=".md")
    os.close(processed_fd)
    processed_md = Path(processed_md_name)
    try:
        processed_md.write_text(processed, encoding="utf-8")
        try:
            result = subprocess.run(
                [
                    pandoc_path,
                    str(processed_md),
                    "-o",
                    str(staging),
                    "-f",
                    PANDOC_FROM,
                    "-t",
                    "docx",
                    "--reference-doc",
                    str(REFERENCE_DOCX),
                    "--metadata",
                    "lang=zh-CN",
                ],
                capture_output=True,
                text=True,
                timeout=PANDOC_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired as error:
            raise ValueError(
                f"pandoc 转换超时（>{PANDOC_TIMEOUT_SECONDS}s），已中止: {error}"
            ) from error
        except OSError as error:
            raise ValueError(f"pandoc 无法启动: {error}") from error
        if result.returncode != 0 or not staging.is_file():
            raise ValueError(f"pandoc 转换失败:\n{result.stderr.strip()}")

        if expected_case_quotes:
            patch_result = patch_quote_runs(staging, decision)
            _validate_patch_counts(patch_result, expected_case_quotes)

        _validate_docx(staging, expected_case_quotes)

        if not staging.is_file() or staging.stat().st_size == 0:
            raise ValueError("导出产物为空文件，拒绝交付")
        os.replace(staging, docx_path)
    finally:
        staging.unlink(missing_ok=True)
        processed_md.unlink(missing_ok=True)

    print(f"DOCX 导出状态: {decision.message}")
    return docx_path

def _validate_patch_counts(patch_result: QuotePatchResult, expected_case_quotes: int) -> None:
    actual_body = patch_result.paragraphs_by_style.get("CaseQuoteBody", 0)
    if actual_body < expected_case_quotes:
        raise ValueError(
            f"字体补丁的正文摘引段落数 {actual_body} 少于预处理计数 {expected_case_quotes}"
        )

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Markdown-to-DOCX exporter for legal research reports."
    )
    parser.add_argument("input", type=Path, nargs="?", help="Input Markdown file")
    parser.add_argument("-o", "--output", type=Path, help="Output DOCX file")
    parser.add_argument(
        "--skip-lint",
        action="store_true",
        help="Skip lint only for an explicitly approved non-standard document",
    )
    parser.add_argument(
        "--check-deps",
        action="store_true",
        help="Check DOCX export dependencies and exit without generating output",
    )
    args = parser.parse_args()

    if args.check_deps:
        sys.exit(check_deps())

    if not args.input or not args.output:
        parser.error("input and --output are required unless --check-deps is used")

    try:
        output = convert(args.input, args.output, run_lint=not args.skip_lint)
    except (
        ValueError,
        subprocess.TimeoutExpired,
        OSError,
        zipfile.BadZipFile,
        ET.ParseError,
    ) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
    print(f"wrote {output}")

if __name__ == "__main__":
    main()
