#!/usr/bin/env python3
"""
generate_chart_html.py - 金融分析图表 HTML 报告生成器

扫描指定目录中的 PNG 图片文件，使用 base64 内嵌生成一份可独立查看的 HTML 报告。
匹配目录下**所有** .png 文件（不限定命名后缀），适配金融专家返回的任意图表。

支持两种模式：
  1. 纯图片模式（默认）： -d <图片目录> -o <输出HTML> [-t <标题>]
  2. 文字+图片混排模式： -d <图片目录> -r <报告MD文件> -o <输出HTML> [-t <标题>]
     （agentResult.value 中 `![...](/project/xxx.png)` 引用会原地替换为 base64 图片）

依赖: Pillow (pip install Pillow)
"""

import argparse
import base64
import io
import os
import re
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print("ERROR: Pillow not installed. Run: pip install Pillow", file=sys.stderr)
    sys.exit(1)


OUTPUT_WIDTH = 560
JPEG_QUALITY = 72

# ============================================================
# 图片查找与编码
# ============================================================

# CLI resolveUniqueTargetPath 在同名冲突时会自动加 ' (N)' 后缀（如 'chart (1).png'），
# 这会让按文件名匹配的逻辑对不上。用它把文件名里的 ' (N)' 还原后再作 key。
_DUP_SUFFIX_RE = re.compile(r' \(\d+\)(?=\.[A-Za-z0-9]+$)')


def find_chart_images(directory):
    """扫描目录，收集所有 PNG 文件，返回 dict: {filename: (label, filepath)}

    key 为去掉 ' (N)' 后缀的文件名（如 'xxx.png'），与 agentResult.value 中
    `/project/xxx.png` 引用一致；多个同名副本（含/不含后缀）按修改时间取最新。
    """
    dir_path = Path(directory)
    if not dir_path.is_dir():
        return {}

    found = {}
    for p in dir_path.glob("*.png"):
        key = _DUP_SUFFIX_RE.sub('', p.name)  # e.g. 'xxx.png'
        label = Path(key).stem  # 去扩展名作 caption
        prev = found.get(key)
        if prev is None or p.stat().st_mtime > prev[1].stat().st_mtime:
            found[key] = (label, p)
    return found


def encode_image(filepath):
    """读取 PNG，缩放到指定宽度，转为 JPEG base64"""
    img = Image.open(filepath)
    w, h = img.size
    new_h = int(h * OUTPUT_WIDTH / w)
    img_resized = img.resize((OUTPUT_WIDTH, new_h), Image.LANCZOS)
    if img_resized.mode != "RGB":
        img_resized = img_resized.convert("RGB")

    buf = io.BytesIO()
    img_resized.save(buf, format="JPEG", quality=JPEG_QUALITY)
    return base64.b64encode(buf.getvalue()).decode()


# ============================================================
# Markdown → HTML 转换
# ============================================================

def inline_format(text):
    """处理行内格式：**加粗**、*斜体*、`行内代码`、链接、删除 markdown 图片引用"""
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<em>\1</em>', text)
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2" target="_blank">\1</a>', text)
    return text


def markdown_sections_to_html(preamble_lines, sections):
    html_parts = []
    for header, content in sections:
        if not header:
            html_parts.append(_render_block(content, heading_rendered=False))
        else:
            clean_header = re.sub(r'^#{2,}\s*', '', header)
            html_parts.append(f'<h2 class="section-title">{inline_format(clean_header)}</h2>')
            html_parts.append(_render_block(content, heading_rendered=True))
    return '\n'.join(html_parts)


def _render_block(lines, charts=None):
    """将一组行渲染为 HTML。charts 参数用于原地替换 `![...](/project/*.png)` 引用。"""
    if charts is None:
        charts = {}
    parts = []
    i = 0
    while i < len(lines):
        line = lines[i]

        if not line.strip():
            i += 1
            continue

        stripped = line.strip()

        # 图片引用行（原地替换为 base64 图表，保持精确位置）
        img_block = _try_render_chart_line(stripped, charts)
        if img_block:
            parts.append(img_block)
            i += 1
            continue
        if re.match(r'^!\[.*?\]\(.+?\)\s*$', stripped):
            i += 1
            continue

        if re.match(r'^---\s*$', stripped):
            parts.append('<hr>')
            i += 1
            continue

        m_sub = re.match(r'^(#{1,6})\s+(.+)$', stripped)
        if m_sub:
            level = min(len(m_sub.group(1)), 6)
            parts.append(f'<h{level}>{inline_format(m_sub.group(2))}</h{level}>')
            i += 1
            continue

        if stripped.startswith('>'):
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith('>'):
                quote_lines.append(lines[i].strip()[1:].strip())
                i += 1
            parts.append(f'<blockquote>{inline_format(" ".join(quote_lines))}</blockquote>')
            continue

        if re.match(r'^[-*+]\s+', stripped):
            items = []
            while i < len(lines) and re.match(r'^[-*+]\s+', lines[i].strip()):
                item_text = re.sub(r'^[-*+]\s+', '', lines[i].strip())
                items.append(f'<li>{inline_format(item_text)}</li>')
                i += 1
            parts.append(f'<ul>{"".join(items)}</ul>')
            continue

        if re.match(r'\d+[\.\、]\s*', stripped):
            items = []
            while i < len(lines) and re.match(r'\d+[\.\、]\s*', lines[i].strip()):
                item_text = re.sub(r'\d+[\.\、]\s*', '', lines[i].strip())
                items.append(f'<li>{inline_format(item_text)}</li>')
                i += 1
            parts.append(f'<ol>{"".join(items)}</ol>')
            continue

        para_lines = []
        while i < len(lines) and lines[i].strip() and not _is_block_start(lines[i].strip()):
            para_lines.append(lines[i].strip())
            i += 1
        if para_lines:
            parts.append(f'<p>{inline_format(" ".join(para_lines))}</p>')

    return '\n'.join(parts)


def _try_render_chart_line(line, charts):
    """如果是 `![...](<url>.png)` 图片引用行，返回对应的 base64 图表 HTML；否则 None。

    兼容三种 URL 形式：服务端原始 `/project/.../x.png`、CLI sanitize 内联后的
    `file:///.../x.png`（含可选尾随 `(绝对路径)`）、裸 `x.png`；以及 markdown 尖括号
    URL 语法 `![alt](</project/ctx/plot_x/x.png>)`。按 basename（去 ' (N)' 后缀）匹配 charts。
    """
    m = re.match(r'^!\[(.*?)\]\(([^)]+)\)\s*(?:\([^)]*\))?\s*$', line)
    if not m:
        return None

    alt_text = m.group(1)
    url = m.group(2).strip().strip('<>')
    filename = _DUP_SUFFIX_RE.sub('', url.rsplit('/', 1)[-1])  # basename（兼容 / 与 file:/// 与裸名）
    if filename in charts:
        label, filepath = charts[filename]
        b64 = encode_image(filepath)
        caption = alt_text if alt_text else label
        return (
            f'<div class="chart-container">\n'
            f'  <img src="data:image/jpeg;base64,{b64}" alt="{caption}">\n'
            f'  <div class="caption">{caption}</div>\n'
            f'</div>'
        )
    return None


def _is_block_start(line):
    return (
        line.startswith('#')
        or line.startswith('>')
        or line.startswith('---')
        or line.startswith('![')
        or re.match(r'^[-*+]\s+', line)
        or re.match(r'\d+[\.\、]\s*', line)
    )


def parse_sections(text):
    sections = []
    lines = text.split('\n')
    current_header = None
    current_content = []
    preamble_lines = []

    for line in lines:
        if line.strip().startswith('## '):
            if current_header is not None:
                sections.append((current_header, current_content))
            elif preamble_lines:
                sections.append(('', preamble_lines))
                preamble_lines = []
            current_header = line.strip()
            current_content = []
        elif current_header is not None:
            current_content.append(line)
        else:
            preamble_lines.append(line)

    if current_header is not None:
        sections.append((current_header, current_content))
    elif preamble_lines:
        sections.append(('', preamble_lines))
    return sections


# ============================================================
# HTML 生成：纯图片模式
# ============================================================

_STYLE = """
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    background: #ffffff; color: #1a1a2e; line-height: 1.9;
    padding: 32px 20px 48px; max-width: 900px; margin: 0 auto;
  }
  h1 { font-size: 26px; font-weight: 700; text-align: center; margin-bottom: 8px; }
  .date { text-align: center; color: #888; font-size: 13px; margin-bottom: 28px; }
  h2.section-title { font-size: 20px; font-weight: 700; margin: 32px 0 14px;
    padding-bottom: 8px; border-bottom: 2px solid #e8e8e8; color: #222; }
  p { margin: 10px 0; font-size: 15px; text-align: justify; }
  strong { color: #b22222; }
  .chart-container { margin: 20px 0; text-align: center; background: #fafafa;
    border: 1px solid #e0e0e0; border-radius: 12px; padding: 16px; }
  .chart-container img { max-width: 100%; height: auto; border-radius: 8px; }
  .chart-container .caption { font-size: 13px; color: #888; margin-top: 8px; }
  .footer { margin-top: 40px; padding-top: 16px; border-top: 1px solid #e0e0e0;
    text-align: center; color: #aaa; font-size: 12px; }
"""


def generate_html_images_only(charts, title):
    html_parts = [f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>{_STYLE}</style>
</head>
<body>
<h1>{title}</h1>
<div class="date">图表总览</div>
"""]
    for filename, (label, filepath) in charts.items():
        b64 = encode_image(filepath)
        html_parts.append(f"""
<div class="chart-container">
  <img src="data:image/jpeg;base64,{b64}" alt="{label}">
  <div class="caption">{label}</div>
</div>
""")
    html_parts.append("""
<div class="footer">Wind Alice 金融分析图表生成 · 仅供参考，不构成投资建议</div>
</body>
</html>
""")
    return '\n'.join(html_parts)


# ============================================================
# HTML 生成：文字+图片混排模式
# ============================================================

def generate_html_with_report(report_text, charts, title):
    sections = parse_sections(report_text)
    style = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>{_STYLE}
  h3 {{ font-size: 17px; font-weight: 700; margin: 20px 0 10px; color: #333; }}
  h4 {{ font-size: 15px; font-weight: 600; margin: 16px 0 8px; color: #444; }}
  em {{ color: #555; }}
  code {{ background: #f5f5f5; padding: 2px 6px; border-radius: 3px; font-size: 13px;
    font-family: "SF Mono", "Cascadia Code", Consolas, monospace; color: #c7254e; }}
  blockquote {{ margin: 12px 0; padding: 12px 18px; background: #fff8e1;
    border-left: 4px solid #ffc107; border-radius: 0 8px 8px 0; font-size: 14px; color: #795548; }}
  ul, ol {{ margin: 10px 0 10px 24px; font-size: 15px; }}
  li {{ margin: 4px 0; }}
  hr {{ border: none; border-top: 1px solid #eee; margin: 20px 0; }}
  a {{ color: #1976d2; text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
</style>
</head>
<body>
"""
    html_parts = [style]
    for header, content in sections:
        if not header:
            _render_preamble(html_parts, content, title, charts)
        else:
            clean_header = re.sub(r'^#{2,}\s*', '', header)
            html_parts.append(f'<h2 class="section-title">{inline_format(clean_header)}</h2>')
            html_parts.append(_render_block(content, charts))
    html_parts.append("""
<div class="footer">Wind Alice 金融分析图表生成 · 仅供参考，不构成投资建议</div>
</body>
</html>
""")
    return '\n'.join(html_parts)


def _render_preamble(html_parts, lines, title, charts):
    for line in lines:
        m = re.match(r'^#\s+(.+)$', line.strip())
        if m:
            html_parts.append(f'<h1>{inline_format(m.group(1))}</h1>')
            break
    else:
        html_parts.append(f'<h1>{title}</h1>')

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('# '):
            continue
        img_block = _try_render_chart_line(stripped, charts)
        if img_block:
            html_parts.append(img_block)
            continue
        if stripped.startswith('#### '):
            html_parts.append(f'<h4>{inline_format(stripped[5:])}</h4>')
        elif stripped.startswith('>'):
            html_parts.append(f'<blockquote>{inline_format(stripped[1:].strip())}</blockquote>')
        elif stripped == '---':
            html_parts.append('<hr>')
        else:
            html_parts.append(f'<p>{inline_format(stripped)}</p>')


# ============================================================
# 主入口
# ============================================================

def fix_project_refs(text, charts):
    """将 agentResult.value 中的图片引用替换为本地 file:/// 路径。
    兼容三种 URL 形式（/project/.../x.png、file:///.../x.png、裸 x.png）与尖括号语法，
    以及 sanitize 后尾随 `(绝对路径)`；按 basename 匹配。若本地文件不存在则删除整行。
    """
    fixed_lines = []
    for line in text.split('\n'):
        m = re.match(r'^!\[(.*?)\]\(([^)]+)\)\s*(?:\([^)]*\))?\s*$', line.strip())
        if not m:
            fixed_lines.append(line)
            continue
        url = m.group(2).strip().strip('<>')
        alt_text = m.group(1)
        filename = _DUP_SUFFIX_RE.sub('', url.rsplit('/', 1)[-1])
        if filename in charts and charts[filename][1].is_file():
            filepath = charts[filename][1]
            abspath = str(filepath).replace('\\', '/')
            fixed_lines.append(f'[{alt_text}](file:///{abspath}) ({filepath})')
            print(f"[fix-refs] {url} -> {filepath}", file=sys.stderr)
        else:
            print(f"[fix-refs] {url} 本地无文件，已删除该引用", file=sys.stderr)
    return '\n'.join(fixed_lines)


def main():
    parser = argparse.ArgumentParser(description="金融分析图表 HTML 报告生成器")
    parser.add_argument("-d", "--dir", required=True, help="图片所在目录（工作空间 process.cwd()）")
    parser.add_argument("-o", "--output", required=True, help="输出 HTML 文件路径")
    parser.add_argument("-t", "--title", default="金融分析图表", help="报告标题")
    parser.add_argument("-r", "--report-text", default=None,
                        help="报告 Markdown 文本文件路径（可选；提供后生成文字+图片混排 HTML）")
    parser.add_argument("--text-output", default=None,
                        help="修复 /project/ 引用后的纯文本输出路径（可选；与 -r 配合使用）")
    args = parser.parse_args()

    charts = find_chart_images(args.dir)
    if not charts:
        print(f"WARNING: No PNG images found in {args.dir}", file=sys.stderr)
        sys.exit(2)

    print(f"[图表HTML] 找到 {len(charts)} 张图片: {list(charts.keys())}")

    if args.report_text:
        report_path = Path(args.report_text)
        if not report_path.is_file():
            print(f"ERROR: Report text file not found: {report_path}", file=sys.stderr)
            sys.exit(3)
        report_text = report_path.read_text(encoding="utf-8")
        html = generate_html_with_report(report_text, charts, args.title)
        print(f"[图表HTML] 文字+图片混排模式，已按 {len(charts)} 张图片内嵌到对应章节")
        if args.text_output:
            fixed_text = fix_project_refs(report_text, charts)
            text_out_path = Path(args.text_output)
            text_out_path.parent.mkdir(parents=True, exist_ok=True)
            text_out_path.write_text(fixed_text, encoding="utf-8")
            print(f"[fix-refs] 修复后纯文本已生成: {text_out_path} ({len(fixed_text)} chars)")
    else:
        html = generate_html_images_only(charts, args.title)
        print(f"[图表HTML] 纯图片模式")

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    print(f"[图表HTML] 报告已生成: {output_path} ({len(html)} bytes)")
    sys.exit(0)


if __name__ == "__main__":
    main()
