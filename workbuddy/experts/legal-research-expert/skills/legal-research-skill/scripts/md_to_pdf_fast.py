
from __future__ import annotations

import argparse
import html
import importlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

from legal_report_lint import lint_report

HTML_TEMPLATE_PATH = (
    Path(__file__).resolve().parents[1] / "assets" / "legal-report-template.html"
)
CONTROLLED_ANCHOR_RE = re.compile(
    r'<a id="(?:case-[1-9]\d*|norm-[A-Za-z0-9_-]+)"></a>'
)

def inline_markdown(text: str) -> str:
    text = text.strip()
    text = text.replace("<br />", "\n").replace("<br/>", "\n").replace("<br>", "\n")

    code_parts: list[str] = []
    anchor_parts: list[str] = []

    def hold_code(match: re.Match[str]) -> str:
        code_parts.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"@@CODE{len(code_parts) - 1}@@"

    def hold_anchor(match: re.Match[str]) -> str:
        anchor_parts.append(match.group(0))
        return f"@@ANCHOR{len(anchor_parts) - 1}@@"

    text = CONTROLLED_ANCHOR_RE.sub(hold_anchor, text)
    text = re.sub(r"`([^`]+)`", hold_code, text)
    text = html.escape(text)
    text = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: f'<a href="{html.escape(m.group(2), quote=True)}">{m.group(1)}</a>',
        text,
    )
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
    text = text.replace("\n", "<br>")
    for idx, code_html in enumerate(code_parts):
        text = text.replace(f"@@CODE{idx}@@", code_html)
    for idx, anchor_html in enumerate(anchor_parts):
        text = text.replace(f"@@ANCHOR{idx}@@", anchor_html)
    return text

def is_table_separator(line: str) -> bool:
    cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell or "") for cell in cells)

def split_table_row(line: str) -> list[str]:
    cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    return [inline_markdown(cell.strip().replace("\\|", "|")) for cell in cells]

def table_to_html(lines: list[str]) -> str:
    rows = [split_table_row(line) for line in lines if not is_table_separator(line)]
    if not rows:
        return ""
    col_count = max(len(row) for row in rows)
    head = rows[0]
    body_rows = rows[1:]
    parts = ["<table>", "<thead><tr>"]
    for idx in range(col_count):
        parts.append(f"<th>{head[idx] if idx < len(head) else ''}</th>")
    parts.append("</tr></thead><tbody>")
    for row in body_rows:
        parts.append("<tr>")
        for idx in range(col_count):
            parts.append(f"<td>{row[idx] if idx < len(row) else ''}</td>")
        parts.append("</tr>")
    parts.append("</tbody></table>")
    return "".join(parts)

def paragraph_html(lines: list[str]) -> str:
    text = " ".join(line.strip() for line in lines if line.strip())
    if not text:
        return ""
    rendered = inline_markdown(text)
    if re.fullmatch(r"&gt;\s*日期：.+", rendered):
        rendered = rendered.replace("&gt;", "").strip()
        return f'<p class="date-line">{rendered}</p>'
    return f"<p>{rendered}</p>"

def markdown_to_html(markdown: str, title: str | None = None) -> str:
    body = markdown_to_body_html(markdown)
    doc_title = html.escape(title or "法律研究报告")
    generated = date.today().isoformat()
    template = HTML_TEMPLATE_PATH.read_text(encoding="utf-8")
    return (
        template.replace("{{TITLE}}", doc_title)
        .replace("{{BODY}}", body)
        .replace("{{GENERATED_DATE}}", generated)
    )

def markdown_to_body_html(markdown: str) -> str:
    pandoc_html = markdown_to_body_html_pandoc(markdown)
    if pandoc_html is not None:
        return pandoc_html
    return markdown_to_body_html_fallback(markdown)

def markdown_to_body_html_pandoc(markdown: str) -> str | None:
    pandoc = shutil.which("pandoc")
    if not pandoc:
        return None

    bullet_re = re.compile(r"^\s*[-*+]\s+\S")
    ordered_re = re.compile(r"^\s*\d+[.)]\s+\S")

    def is_list_item(s: str) -> bool:
        return bool(bullet_re.match(s) or ordered_re.match(s))

    lines = markdown.splitlines()
    fixed_lines: list[str] = []
    for line in lines:
        is_bq = bool(re.match(r"^>", line))
        is_bq_content = bool(re.match(r"^>\s*\S", line))
        prev = fixed_lines[-1] if fixed_lines else ""

        if is_bq:
            if prev.strip() != "" and not re.match(r"^>", prev):
                fixed_lines.append("")
        elif is_list_item(line):
            if prev.strip() != "" and not is_list_item(prev) and not re.match(r"^>", prev):
                fixed_lines.append("")

        fixed_lines.append(line)
    markdown = "\n".join(fixed_lines)

    prepared = re.sub(
        r"(?m)^>\s*(日期：.+)$",
        lambda m: f'<p class="date-line">{html.escape(m.group(1))}</p>',
        markdown,
    )
    cmd = [
        pandoc,
        "-f",
        "markdown-smart+pipe_tables+raw_html+footnotes+inline_notes",
        "-t",
        "html",
        "--wrap=none",
        "--lua-filter",
        str(Path(__file__).parent / "footnote_to_float.lua"),
    ]
    try:
        result = subprocess.run(
            cmd,
            input=prepared,
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=True,
            timeout=120,
        )
    except (OSError, UnicodeError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        print(f"警告：Pandoc 已安装但执行失败（{exc}），改用内置解析路径。")
        return None
    return result.stdout

def _extract_footnote_definitions(markdown: str) -> tuple[str, dict[str, str]]:
    lines = markdown.splitlines()
    body_lines: list[str] = []
    definitions: dict[str, str] = {}
    definition_re = re.compile(r"^\[\^([A-Za-z0-9_-]+)\]:\s*(.*)$")
    index = 0

    while index < len(lines):
        match = definition_re.match(lines[index])
        if not match:
            body_lines.append(lines[index])
            index += 1
            continue

        footnote_id = match.group(1)
        parts = [match.group(2).strip()] if match.group(2).strip() else []
        index += 1
        while index < len(lines):
            line = lines[index]
            if line.startswith("    ") or line.startswith("\t"):
                parts.append(line.lstrip())
                index += 1
                continue
            if not line.strip():
                next_line = lines[index + 1] if index + 1 < len(lines) else ""
                if next_line.startswith("    ") or next_line.startswith("\t"):
                    parts.append("")
                    index += 1
                    continue
            break
        definitions[footnote_id] = "\n".join(parts).strip()

    return "\n".join(body_lines).rstrip(), definitions

def markdown_to_body_html_fallback(markdown: str) -> str:
    markdown, footnote_definitions = _extract_footnote_definitions(markdown)
    footnote_ref_re = re.compile(r"\[\^([A-Za-z0-9_-]+)\]")
    footnote_order: list[str] = []
    footnote_counts: dict[str, int] = {}
    reference_tokens: dict[str, str] = {}

    def hold_footnote_ref(match: re.Match[str]) -> str:
        footnote_id = match.group(1)
        if footnote_id not in footnote_definitions:
            return match.group(0)
        if footnote_id not in footnote_order:
            footnote_order.append(footnote_id)
        footnote_counts[footnote_id] = footnote_counts.get(footnote_id, 0) + 1
        occurrence = footnote_counts[footnote_id]
        token = f"@@FNREF{len(reference_tokens)}@@"
        number = footnote_order.index(footnote_id) + 1
        reference_id = f"fnref-{footnote_id}-{occurrence}"
        reference_tokens[token] = (
            f'<a href="#fn-{footnote_id}" class="footnote-ref" '
            f'id="{reference_id}">{number}</a>'
        )
        return token

    markdown = footnote_ref_re.sub(hold_footnote_ref, markdown)
    lines = markdown.splitlines()
    blocks: list[str] = []
    paragraph: list[str] = []
    i = 0

    def flush_paragraph():
        nonlocal paragraph
        rendered = paragraph_html(paragraph)
        if rendered:
            blocks.append(rendered)
        paragraph = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            flush_paragraph()
            i += 1
            continue

        if re.fullmatch(r"-{3,}", stripped):
            flush_paragraph()
            blocks.append("<hr>")
            i += 1
            continue

        heading = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if heading:
            flush_paragraph()
            level = len(heading.group(1))
            blocks.append(f"<h{level}>{inline_markdown(heading.group(2))}</h{level}>")
            i += 1
            continue

        if stripped.startswith("|") and stripped.endswith("|"):
            flush_paragraph()
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                table_lines.append(lines[i])
                i += 1
            blocks.append(table_to_html(table_lines))
            continue

        if stripped.startswith(">"):
            flush_paragraph()
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i].strip()[1:].strip())
                i += 1
            if len(quote_lines) == 1 and quote_lines[0].startswith("日期："):
                blocks.append(f'<p class="date-line">{inline_markdown(quote_lines[0])}</p>')
                continue
            quote_body = "".join(f"<p>{inline_markdown(q)}</p>" for q in quote_lines if q)
            if quote_body:
                blocks.append(f"<blockquote>{quote_body}</blockquote>")
            continue

        bullet = re.match(r"^[-*]\s+(.+)$", stripped)
        if bullet:
            flush_paragraph()
            items = []
            while i < len(lines):
                item = re.match(r"^[-*]\s+(.+)$", lines[i].strip())
                if not item:
                    if not lines[i].strip() and i + 1 < len(lines) and re.match(r"^[-*]\s+(.+)$", lines[i + 1].strip()):
                        i += 1
                        continue
                    break
                items.append(f"<li>{inline_markdown(item.group(1))}</li>")
                i += 1
            blocks.append("<ul>" + "".join(items) + "</ul>")
            continue

        numbered = re.match(r"^\d+[.)]\s+(.+)$", stripped)
        if numbered:
            flush_paragraph()
            items = []
            while i < len(lines):
                item = re.match(r"^\d+[.)]\s+(.+)$", lines[i].strip())
                if not item:
                    if not lines[i].strip() and i + 1 < len(lines) and re.match(r"^\d+[.)]\s+(.+)$", lines[i + 1].strip()):
                        i += 1
                        continue
                    break
                items.append(f"<li>{inline_markdown(item.group(1))}</li>")
                i += 1
            blocks.append("<ol>" + "".join(items) + "</ol>")
            continue

        paragraph.append(line)
        i += 1

    flush_paragraph()

    body_html = "".join(blocks)
    for token, reference_html in reference_tokens.items():
        body_html = body_html.replace(token, reference_html)

    if footnote_order:
        footnote_items = []
        for footnote_id in footnote_order:
            definition = footnote_definitions[footnote_id].replace("\n", "<br>")
            footnote_items.append(
                f'<li id="fn-{footnote_id}">{inline_markdown(definition)} '
                f'<a href="#fnref-{footnote_id}-1" class="footnote-back">↩</a></li>'
            )
        body_html += (
            '<hr class="footnotes-sep">'
            '<div class="footnotes">'
            '<p class="footnotes-title">脚注</p>'
            '<ol class="footnotes-list">'
            + "".join(footnote_items)
            + '</ol></div>'
        )

    return body_html

def infer_title(markdown: str, fallback: str) -> str:
    for line in markdown.splitlines():
        match = re.match(r"^#\s+(.+)$", line.strip())
        if match:
            return re.sub(r"[#`*_]", "", match.group(1)).strip()
    return fallback

def _import_weasyprint():
    try:
        module = importlib.import_module("weasyprint")
    except Exception as exc:
        return None, f"WeasyPrint 不可导入: {exc}"
    return module, None

def _query_chinese_fonts() -> tuple[list[str], str | None]:
    fc_list = shutil.which("fc-list")
    if not fc_list:
        return [], "未检测到 fc-list，无法确认环境中存在中文字体"
    try:
        result = subprocess.run(
            [fc_list, ":lang=zh"],
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return [], f"fc-list :lang=zh 执行失败: {exc}"
    if result.returncode != 0:
        return [], f"fc-list :lang=zh 返回非零退出码 {result.returncode}"
    families = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if not families:
        return [], "fc-list :lang=zh 未返回任何中文字体"
    return families, None

def check_pdf_capability() -> tuple[bool, list[str]]:
    reasons: list[str] = []
    _, weasyprint_reason = _import_weasyprint()
    if weasyprint_reason:
        reasons.append(weasyprint_reason)
    _, font_reason = _query_chinese_fonts()
    if font_reason:
        reasons.append(font_reason)
    return (not reasons, reasons)

def _ensure_distinct_paths(*paths: Path) -> None:
    seen: dict[Path, str] = {}
    for label, path in zip(("Markdown 输入", "PDF 输出", "HTML 输出"), paths):
        if path in seen:
            raise ValueError(
                f"导出路径重合：{label}与{seen[path]}指向同一文件 {path}；"
                "Markdown、HTML、PDF 必须使用互不相同的输出路径。"
            )
        seen[path] = label

def _atomic_write_text(path: Path, content: str) -> None:
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=path.name + ".", suffix=".tmp"
    )
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        if tmp.stat().st_size == 0:
            raise RuntimeError(f"export artifact is empty before replace: {path}")
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"export artifact is missing or empty: {path}")

def _note_stale_pdf(output_path: Path, had_old_pdf: bool) -> None:
    if had_old_pdf:
        print(
            f"注意：{output_path} 已存在历史 PDF，本次未更新；"
            "不得将该旧 PDF 作为本次导出产物交付。"
        )

def convert(
    input_path: Path,
    output_path: Path,
    html_output_path: Path | None = None,
    *,
    run_lint: bool = True,
) -> tuple[Path, Path | None]:
    input_path = Path(input_path).resolve()
    output_path = Path(output_path).resolve()
    resolved_html_path = (
        Path(html_output_path).resolve()
        if html_output_path is not None
        else output_path.with_suffix(".html")
    )
    _ensure_distinct_paths(input_path, output_path, resolved_html_path)
    if run_lint:
        issues = lint_report(input_path)
        if issues:
            details = "\n".join(
                f"{input_path}:{issue.line}: {issue.code} {issue.message}" for issue in issues
            )
            raise ValueError(f"legal report lint failed:\n{details}")
    markdown = input_path.read_text(encoding="utf-8")
    title = infer_title(markdown, input_path.stem)
    html_text = markdown_to_html(markdown, title=title)
    resolved_html_path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write_text(resolved_html_path, html_text)

    had_old_pdf = output_path.is_file()
    capable, reasons = check_pdf_capability()
    if not capable:
        print("PDF 能力检查未通过，本次仅生成 HTML：")
        for reason in reasons:
            print(f"  - {reason}")
        _note_stale_pdf(output_path, had_old_pdf)
        return resolved_html_path, None

    output_path.parent.mkdir(parents=True, exist_ok=True)
    from weasyprint import HTML

    fd, tmp_name = tempfile.mkstemp(
        dir=str(output_path.parent), prefix=output_path.name + ".", suffix=".tmp"
    )
    os.close(fd)
    tmp_pdf = Path(tmp_name)
    try:
        HTML(string=html_text, base_url=str(input_path.parent)).write_pdf(tmp_pdf)
        if not tmp_pdf.is_file() or tmp_pdf.stat().st_size == 0:
            raise RuntimeError(f"export artifact is missing or empty: {tmp_pdf}")
        os.replace(tmp_pdf, output_path)
    except Exception as exc:
        tmp_pdf.unlink(missing_ok=True)
        print(f"PDF 渲染失败（{type(exc).__name__}: {exc}），已保留本次生成的 HTML。")
        _note_stale_pdf(output_path, had_old_pdf)
        return resolved_html_path, None
    return resolved_html_path, output_path

def check_deps() -> int:
    failures: list[str] = []
    warnings: list[str] = []

    wp, weasyprint_reason = _import_weasyprint()
    if wp is not None:
        version = getattr(wp, "__version__", "unknown")
        print(f"  [OK] WeasyPrint {version}")
    else:
        failures.append(weasyprint_reason)

    template_path = Path(__file__).resolve().parent.parent / "assets" / "legal-report-template.html"
    if template_path.is_file():
        print(f"  [OK] HTML 模板: {template_path.name}")
    else:
        failures.append(f"HTML 模板缺失: {template_path}")

    lua_path = Path(__file__).resolve().parent / "footnote_to_float.lua"
    if lua_path.is_file():
        print(f"  [OK] Lua filter: {lua_path.name}")
    else:
        warnings.append(f"Lua filter 缺失: {lua_path}（Pandoc 路径不可用）")

    pandoc_path = shutil.which("pandoc")
    if pandoc_path:
        try:
            result = subprocess.run([pandoc_path, "--version"], capture_output=True, text=True, timeout=5)
            first_line = result.stdout.splitlines()[0] if result.stdout else "unknown"
            print(f"  [OK] Pandoc: {first_line}")
        except Exception:
            print("  [OK] Pandoc: 已安装（版本获取失败）")
        print("  [INFO] 将使用 Pandoc 解析路径")
    else:
        warnings.append("Pandoc 未安装（可选依赖）。将使用内置解析路径，不静默改变。")

    families, font_reason = _query_chinese_fonts()
    if font_reason is None:
        print(f"  [OK] 中文字体: fc-list :lang=zh 检测到 {len(families)} 条记录")
    else:
        failures.append(f"中文字体不可用: {font_reason}")

    print()
    if failures:
        print("=== 依赖预检失败 ===")
        for f in failures:
            print(f"  [FAIL] {f}")
        for w in warnings:
            print(f"  [WARN] {w}")
        print("  [INFO] PDF 导出不可用；HTML 导出仍可使用。")
        return 1
    if warnings:
        print("=== 依赖预检通过（有警告） ===")
        for w in warnings:
            print(f"  [WARN] {w}")
    else:
        print("=== 依赖预检全部通过 ===")
    return 0

def main():
    parser = argparse.ArgumentParser(description="Fast Markdown-to-PDF exporter for legal research reports.")
    parser.add_argument("input", type=Path, nargs="?", help="Input Markdown file")
    parser.add_argument("output", type=Path, nargs="?", help="Output PDF file")
    parser.add_argument(
        "--html",
        type=Path,
        help="HTML output path; defaults to the PDF path with a .html suffix",
    )
    parser.add_argument(
        "--skip-lint",
        action="store_true",
        help="Skip lint only for an explicitly approved non-standard document",
    )
    parser.add_argument(
        "--check-deps",
        action="store_true",
        help="Check export dependencies and exit without generating output",
    )
    args = parser.parse_args()

    if args.check_deps:
        sys.exit(check_deps())

    if not args.input or not args.output:
        parser.error("input and output are required unless --check-deps is used")

    html_path, pdf_path = convert(args.input, args.output, args.html, run_lint=not args.skip_lint)
    print(f"wrote {html_path}")
    if pdf_path is not None:
        print(f"wrote {pdf_path}")
    else:
        print("PDF 未生成；本次可交付产物为上述 HTML。")

if __name__ == "__main__":
    main()
