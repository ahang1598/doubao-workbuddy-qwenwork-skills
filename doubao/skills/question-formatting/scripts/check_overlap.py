#!/usr/bin/env python3
"""文字重叠检测：读 pdftotext -bbox 产出的 XML，找文字框相交与贴身。

本脚本只检查 PDF 中可抽取的文字框，不检查线、柱、坐标轴、图例、图片
或漏画元素；图形题仍须按 references/illustration-redraw.md 做元素清单与渲染复核。

用法：
    pdftotext -bbox out.pdf out.xml
    python3 scripts/check_overlap.py out.xml                # 只报相交
    python3 scripts/check_overlap.py out.xml --gap 2        # 同时报 2pt 内贴身
    python3 scripts/check_overlap.py out.xml --page 3       # 只看第 3 页
    python3 scripts/check_overlap.py out.xml --verbose      # 列出每一对
    python3 scripts/check_overlap.py out.xml --strict       # 有相交即退出码 1

判据：
- 相交 = 两框重叠面积 > 0.5 pt²（真正压字，必须为 0）；
- 贴身 = 两框在一轴上的间隙 < gap，且竖直重叠比例 < 0.5（排除同一行的正常字距）；
  不同行、上下堆叠的标签贴在一起才算缺陷。
"""
import argparse
import sys
import xml.etree.ElementTree as ET


def _local(tag):
    return tag.split('}')[-1].lower()


def boxes(xml_path, page_filter=None):
    # pdftotext -bbox 输出的是带 XHTML 命名空间的 html，按 local-name 匹配
    root = ET.parse(xml_path).getroot()
    pages = []
    all_pages = [e for e in root.iter() if _local(e.tag) == 'page']
    for pno, page in enumerate(all_pages, start=1):
        if page_filter and pno != page_filter:
            continue
        items = []
        for w in (e for e in page.iter() if _local(e.tag) == 'word'):
            try:
                x0 = float(w.attrib['xMin']); y0 = float(w.attrib['yMin'])
                x1 = float(w.attrib['xMax']); y1 = float(w.attrib['yMax'])
            except (KeyError, ValueError):
                continue
            text = (w.text or '').strip()
            if not text:
                continue
            items.append({'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1, 'text': text})
        pages.append((pno, items))
    return pages


def overlap_area(a, b):
    dx = min(a['x1'], b['x1']) - max(a['x0'], b['x0'])
    dy = min(a['y1'], b['y1']) - max(a['y0'], b['y0'])
    return dx * dy if dx > 0 and dy > 0 else 0.0


def v_overlap_ratio(a, b):
    dy = min(a['y1'], b['y1']) - max(a['y0'], b['y0'])
    if dy <= 0:
        return 0.0
    h = min(a['y1'] - a['y0'], b['y1'] - b['y0'])
    return dy / h if h > 0 else 0.0


def gap(a, b):
    """两框的最小间隙（小于 0 表示在某一轴上已经重叠）。"""
    gx = max(a['x0'] - b['x1'], b['x0'] - a['x1'])
    gy = max(a['y0'] - b['y1'], b['y0'] - a['y1'])
    return gx, gy


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('xml', help='pdftotext -bbox 的输出')
    ap.add_argument('--gap', type=float, default=2.0, help='贴身阈值（pt），0 表示不检查')
    ap.add_argument('--page', type=int, default=None)
    ap.add_argument('--verbose', action='store_true')
    ap.add_argument('--strict', action='store_true')
    args = ap.parse_args()

    pages = boxes(args.xml, args.page)
    total_hit = total_near = 0
    for pno, items in pages:
        hits, nears = [], []
        n = len(items)
        for i in range(n):
            for j in range(i + 1, n):
                a, b = items[i], items[j]
                if overlap_area(a, b) > 0.5:
                    hits.append((a, b))
                    continue
                if args.gap > 0:
                    gx, gy = gap(a, b)
                    if gx <= args.gap and gy <= args.gap and v_overlap_ratio(a, b) < 0.5:
                        nears.append((a, b, gx, gy))
        total_hit += len(hits); total_near += len(nears)
        flag = 'OK' if not hits and not nears else 'CHECK'
        print(f'[第 {pno} 页] 文字 {len(items)} 段 | 相交 {len(hits)} 对 | 贴身 {len(nears)} 对  {flag}')
        if args.verbose:
            for a, b in hits:
                print(f'    ✗ 相交: “{a["text"]}” 与 “{b["text"]}”  ({a["x0"]:.1f},{a["y0"]:.1f})')
            for a, b, gx, gy in nears:
                print(f'    ! 贴身: “{a["text"]}” 与 “{b["text"]}”  间隙 x={gx:.1f}pt y={gy:.1f}pt')

    print(f'\n汇总：相交 {total_hit} 对，贴身 {total_near} 对（阈值 {args.gap} pt）')
    if total_hit:
        print('判据：相交必须为 0；相交通常来自文本框自动变形、标注未避让或图与文字锚点重叠。')
    return 1 if (args.strict and (total_hit or total_near)) else 0


if __name__ == '__main__':
    sys.exit(main())
