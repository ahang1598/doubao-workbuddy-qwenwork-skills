#!/usr/bin/env python3
"""复选框标签补齐：对照官方 docx，给模板里「只剩 ${占位符}□ 而漏抄文字标签」的复选框
补回官方标签（是/否、有/无、了解/不了解、停止侵害… 及各类选项）。

要素式校验（verify_against_template.py）只比对要素名（首列），不校验右列内容文字，
故「右列复选框漏标签」不会被发现——本脚本据官方右列内容定向补齐，并附内容保真自检。

用法：
  python relabel_checkboxes.py <stem> [--apply]   # 不加 --apply 仅预览
  python relabel_checkboxes.py --check <stem>      # 内容保真比对（生成 vs 官方右列）
依赖：同目录 generate_complaint.py / verify_against_template.py；官方 docx 目录见 verify_all.py
（--official-dir / 环境变量 COMPLAINT_OFFICIAL_DIR / 默认 ../要素式起诉状）。
"""
import os
import re
import sys
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(m)
    except SystemExit:
        pass
    return m


G = _load('gen', os.path.join(HERE, 'generate_complaint.py'))
V = _load('ver', os.path.join(HERE, 'verify_against_template.py'))
VA = _load('va', os.path.join(HERE, 'verify_all.py'))


def _off_doc(stem):
    import docx
    name = VA.MAP[stem]
    path = VA.official_docx_path(name)
    if not os.path.exists(path):
        sys.exit(f'找不到官方模板：{path}\n'
                 '请用 --official-dir <目录> 或环境变量 COMPLAINT_OFFICIAL_DIR 指定官方模板目录后重试。')
    return docx.Document(V._ensure_docx(path))


def _off_rows(stem):
    rows = []
    for t in _off_doc(stem).tables:
        for r in t.rows:
            cells, last = [], None
            for c in r.cells:
                if id(c._tc) != last:
                    cells.append(c.text)
                last = id(c._tc)
            rows.append(cells)
    return rows


def _label(cells):
    for c in cells:
        if c and c.strip():
            return c
    return cells[0] if cells else ''


def _norm(s):
    return re.sub(r'[\s　]+', '', s or '')


def _official_box_labels(off_text):
    """从官方单元格文本解析每个 □ 的标签与位置（label□ 前置 / □label 后置）。
    返回 [(label, 'before'|'after'), ...]，顺序与 □ 出现顺序一致。"""
    parts = off_text.split('□')
    n = len(parts) - 1
    if n <= 0:
        return []
    before = [parts[i].strip() for i in range(n)]       # 每个 □ 前的文本
    after = [parts[i + 1].strip() for i in range(n)]    # 每个 □ 后的文本
    nb = sum(1 for x in before if x)
    na = sum(1 for x in after if x)
    order = 'after' if na >= nb else 'before'

    def first_token(s):
        m = re.match(r'[／/、，,。；;：:（(]*\s*([^\s／/、，,。；;：:（()）]+)', s)
        return m.group(1) if m else ''

    def last_token(s):
        m = re.search(r'([^\s／/、，,。；;：:（()）]+)\s*$', s)
        return m.group(1) if m else ''

    out = []
    for i in range(n):
        if order == 'after':
            out.append((first_token(after[i]), 'after'))
        else:
            out.append((last_token(before[i]), 'before'))
    return out


def _cjk(ch):
    return '一' <= ch <= '鿿'


# 仅这些短、无歧义的复选框标签允许自动补；其余（含夹在框间的长文本）一律跳过交人工。
SAFE_LABELS = {'是', '否', '有', '无', '了解', '不了解'}


def relabel_template(stem, apply=False):
    src_path = os.path.join(ROOT, 'templates', f'{stem}-complaint.html')
    src = open(src_path, encoding='utf-8').read()
    offr = _off_rows(stem)
    offL = [_norm(_label(r)) for r in offr]

    trs = list(re.finditer(r'<tr[^>]*>(.*?)</tr>', src, re.S))
    edits = []   # (old_cell_html, new_cell_html, 要素名)
    skipped = []
    for tr in trs:
        body = tr.group(1)
        tds = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', body, re.S)
        if len(tds) < 2:
            continue
        ename = re.sub(r'<[^>]+>', '', tds[0]).strip()
        en = _norm(ename)
        # 找官方同要素名行
        off_content = None
        for i, ol in enumerate(offL):
            if en and en == ol and len(offr[i]) > 1:
                # 内容列 = 要素名之后首个含 □ 或非空的单元格（三列模板内容在 col[2]）
                rest = offr[i][1:]
                off_content = next((c for c in rest if '□' in c), None) \
                    or next((c for c in rest if c.strip()), '')
                break
        if off_content is None:
            continue
        content = tds[1]
        # 该内容单元格是否有「漏标签」复选框：${x}□ 紧跟 <p>/标签闭合/分隔符，前无 CJK
        if not re.search(r'(?:<p[^>]*>|>|^|\s|/)\s*\$\{[a-z0-9_]+\}□', content):
            continue
        off_boxes = _official_box_labels(off_content)
        # 模板所有 box（${x}□ 或 字面 □），按出现顺序
        box_iter = list(re.finditer(r'(\$\{[a-z0-9_]+\}|)□', content))
        if not off_boxes or len(box_iter) != len(off_boxes):
            skipped.append((ename, '箱数', f'{len(box_iter)}≠{len(off_boxes)}'))
            continue
        # 先找出需补标签的 box（前后无 CJK 贴邻者），并收集其官方标签
        todo = []
        for idx, m in enumerate(box_iter):
            before_ch = content[m.start() - 1] if m.start() > 0 else ''
            after_ch = content[m.end()] if m.end() < len(content) else ''
            if _cjk(before_ch) or _cjk(after_ch):
                continue   # 已有标签
            todo.append((idx, off_boxes[idx][0], off_boxes[idx][1]))
        if not todo:
            continue
        # 安全闸（逐 box）：只补白名单内（短、无歧义）的标签；非白名单的框（夹在框间的
        # 「保全法院」「事实与理由」「想要了解更多内容」等）留空交人工，不整格跳过——
        # 这样「是否考虑先行调解」等混合格仍能补上其中的 是/否。
        safe_todo = [(i, lab, pos) for i, lab, pos in todo if lab in SAFE_LABELS]
        unsafe = [lab for _, lab, _ in todo if lab not in SAFE_LABELS]
        if unsafe:
            skipped.append((ename, '部分留人工', '/'.join(unsafe[:4])))
        if not safe_todo:
            continue
        new = content
        for idx, label, pos in sorted(safe_todo, reverse=True):
            m = box_iter[idx]; ph = m.group(1)
            ins = f'{label}{ph}□' if pos == 'before' else f'{ph}□{label}'
            new = new[:m.start()] + ins + new[m.end():]
        if new != content:
            edits.append((content, new, ename))

    print(f'== {stem} ==  可补 {len(edits)} 处，跳过(箱数不符) {len(skipped)} 处')
    for _, _, en in edits:
        print(f'   ✎ {en[:26]}')
    for en, reason, detail in skipped:
        print(f'   ⚠ 跳过 {en[:24]} [{reason}: {detail}]')

    if apply and edits:
        for old, new, _ in edits:
            src = src.replace(old, new, 1)
        open(src_path, 'w', encoding='utf-8').write(src)
        print(f'   → 已写入 {src_path}')
    return len(edits), len(skipped)


def check_content(stem):
    """内容保真：生成空白 docx 的右列 vs 官方右列，按要素名对齐后逐行比对（归一化）。"""
    import tempfile
    tpl = open(os.path.join(ROOT, 'templates', f'{stem}-complaint.html'), encoding='utf-8').read()
    t = G._expand_parties(tpl, {}); t = G._normalize_table_cells(t)
    f = G.fill_template(t, {}); f = G._format_notice_cell(f); f = G._curly_quotes(f)
    f = G._break_party_labels(f); f = G._mark_section_heads(f)
    f = re.sub(r'\$\{[^}]*\}', '', f)
    wd = tempfile.mkdtemp(); out = os.path.join(wd, f'{stem}.docx')
    G.export_docx(f, VA.MAP[stem], out)
    gen = V._table_rows(out); off = _off_rows(stem)
    offmap = {}
    for r in off:
        if len(r) > 1:
            offmap.setdefault(_norm(_label(r)), r[1])
    bad = 0
    for r in gen:
        if len(r) < 2:
            continue
        key = _norm(_label(r))
        if key in offmap:
            og = _norm(offmap[key]); gg = _norm(r[1])
            # 生成值会把 ${} 渲染为空/□/☑，官方是空白提示；只比「标签文字」是否都在
            labels = re.findall(r'[一-鿿]{2,}', og)
            miss = [l for l in labels if l not in gg]
            if miss and len(''.join(miss)) > 3:
                bad += 1
                print(f'   ✗ {_label(r)[:20]}  缺: {miss[:6]}')
    print(f'== {stem} 内容自检：{"OK" if bad == 0 else str(bad)+" 行缺字"} ==')
    return bad


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0 if args else 2)
    if args[0] == '--check':
        sys.exit(1 if check_content(args[1]) else 0)
    stem = args[0]
    relabel_template(stem, apply='--apply' in args)
