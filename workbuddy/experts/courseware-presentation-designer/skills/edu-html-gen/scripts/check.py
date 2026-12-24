#!/usr/bin/env python3
"""课件完成前的一次性检查。

用法：python3 check.py <项目目录或单个 HTML 文件> [--out 截图目录]
      python3 check.py <项目目录或单个 HTML 文件> --figures [--out 截图目录]
      python3 check.py <项目目录或单个 HTML 文件> --pages [--out 截图目录]
      python3 check.py --doctor

--doctor 只报告检查能力（Python、curl、Pillow、Playwright、浏览器），几秒内结束，不加载页面。
打包与检查前先跑一次：输出里的 level 为 full（完整检查）、basic（缺 Pillow，不拼总览图）、
static-only（缺 Playwright 或浏览器，只在静态层面检查）。缺依赖时按工程约定告知用户，
不要为了跑检查而临时安装；降级执行时在交付说明里写明没做的检查。

检查单个 HTML 文件（打包后的交付文件）时按断网环境检查：拦截所有网络请求，
页面仍依赖的网络资源会报告为“加载失败”。检查目录（开发中的 src）时照常联网。

--figures 为开发中看图的快速模式：只加载桌面页面（翻页结构逐页翻看），把全部 SVG 与画布示意图拼成一张总览，
并报告加载时的脚本错误，几秒完成；不做其他检查，也不计入完成前验证。
--pages 为翻页结构的快速模式：逐页截图拼成一张逐页总览，并报告页内溢出、多页同时显示与下部留空。

页面有 2 个以上 [data-view]（或 .slide、[data-slide]）且只显示其中一个时视为翻页或分章结构：
依次翻到每一页（方向键、#/页码、“下一页”按钮），每页截图并检查、截取示意图、操作该页的控件。

有 Playwright 与浏览器时：在浏览器中加载页面并等到网络空闲（最多约 10 秒），报告脚本错误、
加载失败的资源、公式错误、坏图、空白内容区、未渲染的图表与三维区、无字形的图标、
页面上漏出的 undefined／NaN 等占位、滚动后仍透明的内容、点击按钮后的报错、窄屏横向溢出；
输出桌面首屏、中段、窄屏 3 张截图与一张“图示总览”（全部 SVG 与画布示意图逐个截取后拼成），
并把这四张拼成一张 check.jpg，看这一张即可；单张截图保留在同一目录，需要看细节时再打开。
问题分两级：“必须修复”是会让内容缺失、功能失效或页面出现错误文字的问题（有则退出码为 1）；
“提示”是窄屏溢出、滚动后仍透明、操作后某处文字变空、控制台以外的轻微问题，可不修。
默认尝试已有 Chromium、Chrome、Edge，不自动安装。获准后加 --install-browser 可下载 Chromium。
--static 只查本地引用，有 Node 时再查模块语法；不能证明渲染、交互或断网可用。
完整检查退出码：0=无阻断问题；1=发现必须修复项；2=输入错误；3=验证未完成。
快速模式沿用 V45：0 仅表示生成了诊断结果（或 --pages 不适用），仍须阅读问题列表，不是完整通过；无法运行退出 3。
缺 Pillow 仍做浏览器检查并保留单张截图，明确提示总览缺失；缺 Playwright/浏览器则静态降级。
"""
import collections
import functools
import http.server
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading

LOCAL_REF = re.compile(r'''(?:src|href)\s*=\s*["']([^"'#?]+)''')
JS_IMPORT = re.compile(r'''(?:import|export)\s[^'"]*?from\s*['"](\.{1,2}/[^'"]+)['"]|import\(\s*['"](\.{1,2}/[^'"]+)['"]\s*\)''')
MODULE_BLOCK = re.compile(r'<script[^>]*type=["\']module["\'][^>]*>(.*?)</script>', re.S)
LIMIT = 8
HINTS = ('窄屏横向溢出', '滚动后仍不可见', '操作后内容变空', '页面下部留空')
PAGE_LIMIT = 40


def is_local(ref):
    return not re.match(r'^(?:[a-z][a-z0-9+.-]*:|//|#)', ref, re.I)


def static_issues(target):
    issues, html_files, js_files, missing = [], [], [], set()
    if target.is_file():
        html_files, root = [target], target.parent
    else:
        root = target
        entry = root / 'index.html'
        if not entry.exists():
            return ['缺少入口 index.html'], [], missing
        html_files = [entry]
        js_files = sorted(root.rglob('*.js'))
        js_files = [p for p in js_files if 'node_modules' not in p.parts and 'vendor' not in p.parts]
    for page in html_files:
        markup = re.sub(r'(<(script|style)\b[^>]*>).*?(</\2\s*>)', r'\1\3',
                        page.read_text(encoding='utf-8', errors='ignore'), flags=re.S | re.I)
        for ref in LOCAL_REF.findall(markup):
            if '${' in ref or '{{' in ref:
                continue
            if is_local(ref) and not (page.parent / ref).exists():
                issues.append(f'{page.name} 引用的文件不存在：{ref}')
                missing.add((page.parent / ref).resolve())
    for js in js_files:
        for a, b in JS_IMPORT.findall(js.read_text(encoding='utf-8', errors='ignore')):
            ref = a or b
            if not (js.parent / ref).exists():
                issues.append(f'{js.relative_to(root)} 导入的文件不存在：{ref}')
                missing.add((js.parent / ref).resolve())
    return issues, (js_files if js_files else html_files), missing


def syntax_issues(files):
    node = shutil.which('node')
    if not node:
        return None
    issues = []
    with tempfile.TemporaryDirectory() as tmp:
        for index, path in enumerate(files):
            text = path.read_text(encoding='utf-8', errors='ignore')
            blocks = MODULE_BLOCK.findall(text) if path.suffix == '.html' else [text]
            for k, block in enumerate(blocks):
                probe = pathlib.Path(tmp) / f'm{index}_{k}.mjs'
                probe.write_text(block, encoding='utf-8')
                result = subprocess.run([node, '--check', str(probe)], capture_output=True, text=True,
                                        encoding='utf-8', errors='replace')
                if result.returncode:
                    detail = (result.stderr.strip().splitlines() or ['语法错误'])[-1]
                    issues.append(f'{path.name} 语法错误：{detail}')
    return issues


def serve(root):
    handler = functools.partial(QuietHandler, directory=str(root))
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f'http://127.0.0.1:{server.server_address[1]}/'


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


PAGE_PROBE = r'''() => {
  const out = { katex: [], images: [], empty: [] };
  document.querySelectorAll('.katex-error').forEach((el) => out.katex.push('无法解析：' + (el.getAttribute('title') || el.textContent).slice(0, 100)));
  document.querySelectorAll('.katex').forEach((el) => {
    const tex = el.querySelector('annotation')?.textContent || '';
    if (el.querySelector('.katex-html [style*="cc0000"], .katex-html [style*="204, 0, 0"]')) out.katex.push('未知命令：' + tex.slice(0, 100));
    else if (/(^|[^\\a-zA-Z])(frac|sqrt|quad|times|cdot|circ|theta|alpha|lambda|Delta|omega|vec|mathrm|text|left|right|approx|infty)(?![a-zA-Z])/.test(tex)) out.katex.push('疑似丢失反斜杠：' + tex.slice(0, 100));
  });
  const raw = document.body.innerText.match(/\$[^$\n]{0,80}\\[a-zA-Z]+[^$\n]{0,40}\$/g) || [];
  raw.slice(0, 5).forEach((text) => out.katex.push('未渲染：' + text.slice(0, 100)));
  document.querySelectorAll('img').forEach((img) => {
    if (img.complete && img.naturalWidth === 0) out.images.push((img.getAttribute('src') || '').slice(0, 100));
  });
  const chartSel = '[id*="chart" i], [class*="chart" i], [data-chart], [id*="three" i], [id*="scene" i], [data-three]';
  const charts = [...document.querySelectorAll(chartSel)].filter((el) => !el.querySelector(chartSel)
    && el.getBoundingClientRect().height >= 100);
  out.chartTotal = charts.length;
  const chartName = (el) => (el.id ? '#' + el.id : el.tagName.toLowerCase() + '.' + el.className.toString().trim().split(/\s+/)[0]);
  out.charts = charts.map(chartName);
  out.chartEmpty = charts.filter((el) => !el.matches('canvas, svg, img') && !el.querySelector('canvas, svg, img') && !el.textContent.trim())
    .map(chartName);
  out.titleOnly = [];
  document.querySelectorAll('main section, body > section, [data-view]').forEach((el) => {
    const name = el.id ? '#' + el.id : el.className.toString().slice(0, 60) || el.tagName.toLowerCase();
    const media = el.querySelector('img, canvas, svg, video, iframe');
    if (!media && !el.textContent.trim()) { out.empty.push(name); return; }
    const heads = [...el.querySelectorAll('h1, h2, h3, h4, header')].map((h) => h.textContent.trim()).join('');
    const rest = el.textContent.replace(/\s+/g, '').length - heads.replace(/\s+/g, '').length;
    if (heads && rest < 15 && !el.querySelector('img, canvas, svg, video, iframe, input, select, textarea, button, table'))
      out.titleOnly.push(`${name}（${heads.slice(0, 16)}）`);
  });
  out.textLength = document.body.innerText.length;
  out.moduleNotRun = !window.__eduHtmlReady && [...document.querySelectorAll('script[type="module"]')]
    .some((s) => s.textContent.includes('__eduHtmlReady'));
  return out;
}'''

OVERFLOW_PROBE = r'''() => {
  const width = document.documentElement.clientWidth;
  if (document.documentElement.scrollWidth <= width + 1) return [];
  const hits = [];
  const seen = [];
  for (const el of document.querySelectorAll('body *')) {
    const rect = el.getBoundingClientRect();
    if (seen.some((parent) => parent.contains(el))) continue;
    if (rect.width && rect.right > width + 1 && getComputedStyle(el).position !== 'fixed') {
      seen.push(el);
      const cls = (el.getAttribute('class') || '').trim().split(/\s+/)[0];
      const name = el.id ? '#' + el.id : el.tagName.toLowerCase() + (cls ? '.' + cls : '');
      hits.push(`${name}（${(el.textContent || '').trim().slice(0, 16)}）右边界 ${Math.round(rect.right)}px`);
      if (hits.length >= 5) break;
    }
  }
  return hits;
}'''


SCROLL_THROUGH = """async () => {
  const step = Math.max(300, innerHeight * 0.8);
  for (let y = 0; y < document.documentElement.scrollHeight; y += step) {
    scrollTo({ top: y, behavior: 'instant' });
    await new Promise((resolve) => setTimeout(resolve, 90));
  }
  scrollTo({ top: 0, behavior: 'instant' });
  await new Promise((resolve) => setTimeout(resolve, 900));
}"""

SILENT_PROBE = r"""() => {
  const out = { icons: [], leaks: [], hidden: [] };
  const name = (el) => el.id ? '#' + el.id : el.tagName.toLowerCase() + ((el.getAttribute('class') || '').trim() ? '.' + el.getAttribute('class').trim().split(/\s+/).slice(0, 2).join('.') : '');
  const iconSel = 'i[class*="ri-"], span[class*="ri-"], i[class*="fa-"], span[class*="fa-"], i[class*="bi-"], span[class*="bi-"]';
  const bad = {};
  document.querySelectorAll(iconSel).forEach((el) => {
    if (el.textContent.trim()) return;
    const content = getComputedStyle(el, '::before').content;
    if (!content || content === 'none' || content === 'normal' || content === '""') {
      const cls = [...el.classList].filter((c) => /^(ri|fa|bi)-/.test(c)).join(' ') || el.className;
      bad[cls] = (bad[cls] || 0) + 1;
    }
  });
  out.icons = Object.entries(bad).map(([cls, n]) => `${cls}（${n} 处）`);
  const text = document.body.innerText;
  const pattern = /(\bundefined\b|\bNaN\b|\[object Object\]|\$\{[^}\n]{0,40}\}|\{\{[^}\n]{0,40}\}\})/g;
  let match, end = -1;
  while ((match = pattern.exec(text)) && out.leaks.length < 8) {
    if (match.index < end) continue;
    end = match.index + match[0].length + 10;
    out.leaks.push('…' + text.slice(Math.max(0, match.index - 14), match.index + match[0].length + 10).replace(/\s+/g, ' ') + '…');
  }
  const flagged = [];
  document.querySelectorAll('body *').forEach((el) => {
    if (flagged.some((parent) => parent.contains(el))) return;
    const style = getComputedStyle(el);
    if (style.opacity !== '0' || style.display === 'none' || style.visibility === 'hidden' || el.closest('[aria-hidden="true"]')) return;
    const rect = el.getBoundingClientRect();
    const marked = el.matches('.reveal, [data-reveal], [data-aos], [class*="fade-"], [class*="animate-"]');
    if (rect.width * rect.height < 4000 || (!marked && el.textContent.trim().length < 12)) return;
    flagged.push(el);
    out.hidden.push(`${name(el)}（${el.textContent.trim().slice(0, 16)}）`);
  });
  out.hidden = out.hidden.slice(0, 20);
  return out;
}"""

FIGURES = r"""() => {
  const list = [];
  let next = Number(document.documentElement.dataset.checkFigures || 0);
  document.querySelectorAll('svg, canvas').forEach((el) => {
    if (el.closest('button, a, [class*="icon"]') || (el.parentElement && el.parentElement.closest('svg'))) return;
    if (!el.hasAttribute('data-check-figure')) el.setAttribute('data-check-figure', String(next++));
    const rect = el.getBoundingClientRect();
    const shown = el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
    list.push({ index: Number(el.getAttribute('data-check-figure')), shown, small: shown && (rect.width < 160 || rect.height < 110) });
  });
  document.documentElement.dataset.checkFigures = String(next);
  return list;
}"""

REVEAL_ALL = '.reveal, [data-reveal], [data-aos] { opacity: 1 !important; transform: none !important; }'


def new_figures():
    return {'tiles': [], 'done': set(), 'skip': set(), 'all': set()}


def capture_figures(page, out_dir, state):
    """截取当前显示的、尚未截过的示意图（全页最多 24 个）。"""
    folder = out_dir / 'figures'
    for figure in page.evaluate(FIGURES):
        index = figure['index']
        state['all'].add(index)
        if figure['small']:
            state['skip'].add(index)
        if not figure['shown'] or figure['small'] or index in state['done'] or len(state['tiles']) >= 24:
            continue
        element = page.query_selector(f'[data-check-figure="{index}"]')
        try:
            element.scroll_into_view_if_needed(timeout=2000)
            page.wait_for_timeout(120)
            folder.mkdir(parents=True, exist_ok=True)
            file = folder / f'{len(state["tiles"]) + 1:02d}.png'
            element.screenshot(path=str(file), timeout=5000)
            state['tiles'].append(file)
            state['done'].add(index)
        except Exception:
            continue


def tile_sheet(files, path, cell_w, cell_h, columns, labels=None):
    """把多张截图按网格拼成一张；没有 Pillow 时返回 None。"""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    try:
        font = ImageFont.load_default(size=16)
    except TypeError:
        font = ImageFont.load_default()
    label_h = 24
    rows = (len(files) + columns - 1) // columns
    sheet = Image.new('RGB', (columns * cell_w, rows * (cell_h + label_h)), (245, 245, 245))
    draw = ImageDraw.Draw(sheet)
    for k, file in enumerate(files):
        x, y = (k % columns) * cell_w, (k // columns) * (cell_h + label_h)
        image = Image.open(file).convert('RGB')
        image.thumbnail((cell_w - 8, cell_h - 8))
        sheet.paste(image, (x + (cell_w - image.width) // 2, y + label_h + (cell_h - image.height) // 2))
        draw.rectangle([x, y, x + cell_w - 2, y + label_h - 2], fill=(30, 30, 30))
        draw.text((x + 6, y + 4), labels[k] if labels else str(k + 1), fill=(255, 255, 255), font=font)
    sheet.save(path, quality=85)
    return path


def figure_result(out_dir, state):
    """返回 (图示总览路径, 已截取数, 未显示数)。"""
    tiles = state['tiles']
    hidden = len(state['all'] - state['done'] - state['skip'])
    if not tiles:
        return None, 0, hidden
    sheet = tile_sheet(tiles, out_dir / '4-figures.jpg', 480, 320, 3)
    return sheet or out_dir / 'figures', len(tiles), hidden


def figure_sheet(page, out_dir):
    """把所有示意图逐个截取并拼成一张总览；返回 (路径, 已截取数, 未显示数)。"""
    page.add_style_tag(content=REVEAL_ALL)
    state = new_figures()
    capture_figures(page, out_dir, state)
    return figure_result(out_dir, state)


VIEW_LIST = r"""
  let views = [...document.querySelectorAll('[data-view]')];
  if (views.length < 2) views = [...document.querySelectorAll('[data-slide], .slide')];
  views = views.filter((v) => !views.some((o) => o !== v && o.contains(v)));"""

SHOWN = r"""
  const off = (el) => { const s = getComputedStyle(el); return !el.getClientRects().length || s.visibility === 'hidden' || Number(s.opacity) <= 0.05; };
  const shown = (el) => {
    if (!el || off(el)) return false;
    const r = el.getBoundingClientRect();
    return r.width > 40 && r.height > 40 && r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight;
  };"""

VIEWS = r"""() => {""" + VIEW_LIST + SHOWN + r"""
  const on = views.map((v, k) => (shown(v) ? k : -1)).filter((k) => k >= 0);
  const leaky = views.map((v, k) => (v.hidden && getComputedStyle(v).display !== 'none' ? k + 1 : 0)).filter(Boolean);
  const short = document.documentElement.scrollHeight <= innerHeight * 1.3;
  const paged = views.length >= 2 && (views.some((v) => v.hidden || off(v)) || (short && on.length < views.length));
  return { total: views.length, shown: on, leaky, paged };
}"""

LAYOUT = r"""(k) => {""" + VIEW_LIST + r"""
  const view = views[k];
  let frame = view.parentElement;
  while (frame && frame !== document.body && !/fixed|absolute/.test(getComputedStyle(frame).position) && getComputedStyle(frame).overflow === 'visible') frame = frame.parentElement;
  const vr = (frame && frame !== document.body ? frame : view).getBoundingClientRect();
  if (vr.height < innerHeight * 0.5) return { fill: 1, clipped: [] };
  const scrolls = (el) => {
    for (let p = el.parentElement; p && p !== view; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (/(auto|scroll)/.test(s.overflowX + s.overflowY)) return true;
    }
    return false;
  };
  const box0 = frame && frame !== document.body ? frame : view;
  const ratio = box0.offsetHeight && vr.height ? box0.offsetHeight / vr.height : 1;
  const px = (n) => Math.round(n * ratio);
  const over = (el) => { const r = el.getBoundingClientRect(); return Math.max(r.bottom - vr.bottom, r.right - vr.right); };
  const big = (el) => { const r = el.getBoundingClientRect(); return r.width * r.height > vr.width * vr.height * 0.85; };
  const label = (el) => {
    const c = (el.getAttribute('class') || '').trim().split(/\s+/)[0];
    const words = (el.textContent || el.getAttribute('alt') || '').trim().replace(/\s+/g, ' ').slice(0, 16);
    return el.tagName.toLowerCase() + (el.id ? '#' + el.id : c ? '.' + c : '') + `（${words}）`;
  };
  const blocks = new Set();
  let low = vr.top;
  for (const el of view.querySelectorAll('*')) {
    if (!el.getClientRects().length || (el.parentElement && el.parentElement.closest('svg')) || el.closest('[aria-hidden="true"]')) continue;
    const s = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (s.visibility === 'hidden' || Number(s.opacity) === 0 || !r.width || !r.height) continue;
    const text = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    const media = el.matches('img, svg, canvas, video, input, select, textarea, button, table');
    const box = s.backgroundColor !== 'rgba(0, 0, 0, 0)' || parseFloat(s.borderTopWidth) > 0 || s.boxShadow !== 'none';
    if (/absolute|fixed/.test(s.position) && !el.textContent.trim()) continue;
    if (!(text || media) && (!box || big(el))) continue;
    if ((text || media) && !scrolls(el) && over(el) > 4) {
      let top = el;
      for (let p = el.parentElement; p && p !== view; p = p.parentElement) if (over(p) > 4 && !big(p)) top = p;
      blocks.add(top);
    }
    low = Math.max(low, Math.min(r.bottom, vr.bottom));
  }
  const outer = [...blocks].filter((b) => ![...blocks].some((o) => o !== b && o.contains(b))).slice(0, 2);
  const clipped = outer.map((b) => {
    let msg = `${label(b)}整块超出舞台 ${px(over(b))}px（高 ${px(b.getBoundingClientRect().height)}px，舞台高 ${px(vr.height)}px）`;
    const kids = [...b.children].filter((c) => c.getClientRects().length);
    if (kids.length >= 2) {
      const h = (c) => c.getBoundingClientRect().height;
      const tall = kids.reduce((a, c) => (h(c) > h(a) ? c : a));
      if (over(tall) > 4) msg += `，其中最高的是 ${label(tall)}，高 ${px(h(tall))}px`;
    }
    return msg;
  });
  return { fill: (low - vr.top) / vr.height, clipped };
}"""


IS_SHOWN = r"""(i) => {""" + VIEW_LIST + SHOWN + r"""
  return shown(views[i]);
}"""

NEXT_BUTTON = r"""() => {
  const el = [...document.querySelectorAll('button, [role="button"], a')].find((b) => b.getClientRects().length && !b.disabled
    && /下一|next|›|→/i.test((b.getAttribute('aria-label') || '') + (b.title || '') + b.textContent));
  if (el) el.click();
  return !!el;
}"""


def goto(page, index, wait=800):
    """翻到第 index 页（从 0 起）：依次试方向键、#/页码、“下一页”按钮，每种方式轮询到该页出现为止（最多 wait 毫秒）。"""
    shown = page.evaluate(VIEWS)['shown']
    if index in shown:
        return True
    cur = shown[0] if shown else None
    tries = [('key', 'ArrowRight', 1)] if cur is not None and index == cur + 1 else []
    tries.append(('hash', None, 0))
    if cur is not None and index != cur + 1:
        tries.append(('key', 'ArrowRight' if index > cur else 'ArrowLeft', abs(index - cur)))
    if cur is not None and index == cur + 1:
        tries.append(('button', None, 0))
    for kind, key, times in tries:
        if kind == 'key':
            page.evaluate('() => document.activeElement && document.activeElement.blur && document.activeElement.blur()')
            for _ in range(times):
                page.keyboard.press(key)
                page.wait_for_timeout(60)
        elif kind == 'hash':
            page.evaluate(f"() => {{ location.hash = '#/{index}'; }}")
        else:
            page.evaluate(NEXT_BUTTON)
        try:
            page.wait_for_function(IS_SHOWN, arg=index, timeout=wait, polling=50)
            return True
        except Exception:
            continue
    return False


def walk_pages(page, out_dir, issues, figures=None, probes=False):
    """逐页翻看：每页截图、检查版式，可选地跑页面探针与截取示意图。返回 (逐页总览, 已看页数, 说明)。"""
    state = page.evaluate(VIEWS)
    total = min(state['total'], PAGE_LIMIT)
    folder = out_dir / 'pages'
    folder.mkdir(parents=True, exist_ok=True)
    if figures is not None:
        page.add_style_tag(content=REVEAL_ALL)
    if state['leaky']:
        issues['多页同时显示'].append('第 ' + '、'.join(map(str, state['leaky'][:10])) + ' 页带 hidden 属性却仍然显示'
                                 '（data-view 上的 flex、grid 等类盖过了 hidden，版式类移到里面一层）')
    shots, crowded, note, charts = [], set(), '', set()
    for k in range(total):
        if not goto(page, k):
            note = ('页面隐藏失效，' if state['leaky'] else '') + f'翻不到第 {k + 1} 页（方向键、#/{k} 与“下一页”按钮都无效），之后的页未查看'
            break
        page.wait_for_timeout(300)
        shown = page.evaluate(VIEWS)['shown']
        if len(shown) >= 2 and not state['leaky']:
            crowded.add(tuple(n + 1 for n in shown[:6]))
        layout = page.evaluate(LAYOUT, k)
        file = folder / f'{k + 1:02d}.png'
        for item in layout['clipped']:
            issues['页内内容溢出'].append(f'第 {k + 1} 页：{item}；单页截图 {file}')
        if k and layout['fill'] < 0.75:
            issues['页面下部留空'].append(f'第 {k + 1} 页内容只到舞台高度的 {round(layout["fill"] * 100)}%')
        page.screenshot(path=str(file))
        shots.append(file)
        if probes:
            found, silent = page.evaluate(PAGE_PROBE), page.evaluate(SILENT_PROBE)
            for key, name in (('katex', '公式错误'), ('images', '坏图'), ('chartEmpty', '图表或三维区未渲染')):
                issues[name] += found[key]
            charts.update(found['charts'])
            issues['图标无字形'] += silent['icons']
            issues['页面漏出占位文字'] += silent['leaks']
            issues['滚动后仍不可见'] += silent['hidden']
        if figures is not None:
            capture_figures(page, out_dir, figures)
    for group in sorted(crowded):
        issues['多页同时显示'].append('第 ' + '、'.join(map(str, group)) + ' 页同时出现在屏幕上')
    if total < state['total']:
        note = note or f'共 {state["total"]} 页，只查看了前 {total} 页'
    labels = [f'P{k + 1}' for k in range(len(shots))]
    sheet = tile_sheet(shots, out_dir / '5-pages.jpg', 480, 300, 4, labels) if shots else None
    return sheet, len(shots), note, len(charts)


STATE_PROBE = r"""() => {
  const leaks = [];
  const text = document.body.innerText;
  const pattern = /(\bNaN\b|\bundefined\b|-?\bInfinity\b|\[object Object\])/g;
  let match;
  while ((match = pattern.exec(text)) && leaks.length < 20) {
    leaks.push(text.slice(Math.max(0, match.index - 12), match.index + match[0].length + 8).replace(/\s+/g, ' '));
  }
  const filled = {};
  document.querySelectorAll('[id]').forEach((el) => {
    if (!el.getClientRects().length || el.closest('#edu-html-notice')) return;
    const value = el.textContent.trim();
    if (el.children.length <= 3) filled[el.id] = value.length;
  });
  return { leaks, filled };
}"""

MARK_CONTROLS = r"""(room) => {
  const visible = (el) => !el.disabled && el.getClientRects().length && !el.closest('a[href]');
  const fresh = (el) => !el.hasAttribute('data-check-range') && !el.hasAttribute('data-check-select') && !el.hasAttribute('data-check-click');
  const label = (el) => {
    const own = el.getAttribute('aria-label') || el.title || (el.labels && el.labels[0] && el.labels[0].textContent) || '';
    const text = own || el.textContent || el.id || el.name || el.tagName.toLowerCase();
    return text.trim().replace(/\s+/g, ' ').slice(0, 14);
  };
  const root = document.documentElement;
  const next = (kind) => { const n = Number(root.dataset['check' + kind] || 0); root.dataset['check' + kind] = n + 1; return n; };
  const out = { button: [], range: [], select: [] };
  [...document.querySelectorAll('input[type="range"]')].filter((el) => visible(el) && fresh(el)).slice(0, room.range).forEach((el) => {
    const k = next('Range');
    el.setAttribute('data-check-range', k);
    const min = Number(el.min || 0), max = Number(el.max || 100), step = Number(el.step) || 1;
    const mid = Math.round((min + max) / 2 / step) * step;
    out.range.push({ k, label: label(el), values: [min, mid, max, Number(el.value)] });
  });
  [...document.querySelectorAll('select')].filter((el) => visible(el) && fresh(el)).slice(0, room.select).forEach((el) => {
    const k = next('Select');
    el.setAttribute('data-check-select', k);
    out.select.push({ k, label: label(el), values: [...el.options].slice(0, 6).map((o) => o.value).concat([el.value]) });
  });
  [...document.querySelectorAll('button, [role="button"]')].filter((el) => visible(el) && fresh(el)).slice(0, room.button).forEach((el) => {
    const k = next('Click');
    el.setAttribute('data-check-click', k);
    out.button.push({ k, label: label(el) });
  });
  return out;
}"""

SET_CONTROL = r"""([selector, value]) => {
  const el = document.querySelector(selector);
  if (!el || !el.getClientRects().length) return false;
  if (el.tagName === 'SELECT' || el.type === 'range') {
    el.value = String(value);
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
  } else {
    el.click();
  }
  return true;
}"""


def interaction_check(context, url, issues, pages=0):
    """依次拖动滑块到最小、中间、最大值，切换下拉框各选项，再逐个点击按钮；翻页结构逐页进行。
    每次操作后记录脚本错误、新出现的 NaN／undefined／Infinity，以及原本有文字、操作后变空的元素。"""
    errors = []
    page = context.new_page()
    page.on('pageerror', lambda error: errors.append(str(error).splitlines()[0][:160]))
    page.on('console', lambda msg: msg.type == 'error' and not msg.text.startswith('Failed to load resource')
            and errors.append(msg.text[:160]))
    page.on('dialog', lambda dialog: dialog.dismiss())
    try:
        page.goto(url, wait_until='load', timeout=30000)
        page.wait_for_load_state('networkidle', timeout=8000)
    except Exception:
        pass
    page.evaluate(SCROLL_THROUGH)
    errors.clear()
    room = {'button': 60, 'range': 12, 'select': 8}
    done = {'button': 0, 'range': 0, 'select': 0}
    seen_leaks, emptied, touched = set(), set(), set()
    for index in (range(pages) if pages else [None]):
        if index is not None and not goto(page, index):
            break
        controls = page.evaluate(MARK_CONTROLS, room)
        for kind in room:
            room[kind] -= len(controls[kind])
        base = page.evaluate(STATE_PROBE)
        seen_leaks.update(base['leaks'])
        actions = []
        for item in controls['range']:
            for value in item['values']:
                actions.append(('range', f'[data-check-range="{item["k"]}"]', value, f'滑块「{item["label"]}」设为 {value}'))
        for item in controls['select']:
            for value in item['values']:
                actions.append(('select', f'[data-check-select="{item["k"]}"]', value, f'下拉框「{item["label"]}」选 {value}'))
        for item in controls['button']:
            actions.append(('button', f'[data-check-click="{item["k"]}"]', None, f'点击「{item["label"]}」'))
        where = f'第 {index + 1} 页' if index is not None else ''
        for kind, selector, value, label in actions:
            before = len(errors)
            if index is not None and not goto(page, index):
                break
            try:
                if not page.evaluate(SET_CONTROL, [selector, value]):
                    continue
            except Exception:
                break
            if selector not in touched:
                touched.add(selector)
                done[kind] += 1
            page.wait_for_timeout(100)
            if page.url.split('#')[0] != url.split('#')[0]:
                page.go_back(wait_until='load')
                continue
            label = where + label
            for message in errors[before:]:
                issues['操作后报错'].append(f'{label}：{message}')
            try:
                state = page.evaluate(STATE_PROBE)
            except Exception:
                continue
            for leak in state['leaks']:
                if leak not in seen_leaks:
                    seen_leaks.add(leak)
                    issues['操作后出现异常文字'].append(f'{label} 后：…{leak}…')
            for key, length in base['filled'].items():
                if length >= 2 and state['filled'].get(key) == 0 and key not in emptied:
                    emptied.add(key)
                    issues['操作后内容变空'].append(f'{label} 后 #{key} 变为空')
    page.close()
    return done


PREVIEW_CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
               "style-src 'self' 'unsafe-inline' data:; img-src 'self' data: blob:; font-src 'self' data:; "
               "media-src 'self' data: blob:; connect-src 'self'")
PREVIEW_PARENT = ('<!doctype html><html><head><meta charset="utf-8">'
                  f'<meta http-equiv="Content-Security-Policy" content="{PREVIEW_CSP}"></head>'
                  '<body style="margin:0"><iframe id="preview" sandbox="allow-scripts allow-forms allow-popups allow-modals" '
                  'style="border:0;width:100vw;height:100vh"></iframe></body></html>')


def preview_check(browser, html_path, direct_length):
    """模拟 WorkBuddy 预览面板：父页安全策略不允许 data: 脚本，课件以 srcdoc 放入沙箱内嵌框架。"""
    problems, logs = [], []
    context = browser.new_context(viewport={'width': 1440, 'height': 900})
    context.route(re.compile(r'^https?://(?!edu-check\.local/)'), lambda route: route.abort('internetdisconnected'))
    context.route('http://edu-check.local/', lambda route: route.fulfill(body=PREVIEW_PARENT, content_type='text/html'))
    page = context.new_page()
    page.on('console', lambda msg: msg.type == 'error' and not msg.text.startswith('Failed to load resource')
            and logs.append(msg.text[:160]))
    page.on('pageerror', lambda error: logs.append('脚本错误：' + str(error).splitlines()[0][:150]))
    page.goto('http://edu-check.local/')
    page.evaluate('(html) => { document.querySelector("#preview").srcdoc = html; }',
                  pathlib.Path(html_path).read_text(encoding='utf-8'))
    frame = None
    for _ in range(40):
        page.wait_for_timeout(250)
        frame = next((f for f in page.frames if f.parent_frame), None)
        try:
            if frame and frame.evaluate('document.readyState') == 'complete':
                break
        except Exception:
            pass
    for _ in range(25):
        try:
            if frame.evaluate('() => !!window.__eduHtmlReady'):
                break
        except Exception:
            pass
        page.wait_for_timeout(100)
    page.wait_for_timeout(400)
    try:
        state = frame.evaluate('''() => ({ length: document.body.innerText.length,
          modules: [...document.querySelectorAll('script[type="module"]')].some((s) => s.textContent.includes('__eduHtmlReady')),
          ready: !!window.__eduHtmlReady })''')
    except Exception as error:
        state = {'length': 0, 'modules': False, 'ready': False}
        problems.append(f'无法读取预览中的页面：{str(error).splitlines()[0][:100]}')
    if state['modules'] and not state['ready']:
        problems.append('互动脚本没有运行，由 JS 生成的板块、实验台与练习都不会出现')
    if direct_length > 200 and state['length'] < direct_length * 0.6:
        problems.append(f'页面文字只有直接打开时的 {round(100 * state["length"] / direct_length)}%（{state["length"]} 字／{direct_length} 字）')
    for line in dict.fromkeys(logs):
        problems.append(line)
    context.close()
    return problems[:10]




def open_page(context, url, issues, wait_ms):
    page = context.new_page()
    page.on('pageerror', lambda error: issues['脚本错误'].append(str(error).splitlines()[0][:200]))
    page.on('console', lambda msg: msg.type == 'error' and not msg.text.startswith('Failed to load resource')
            and issues['控制台错误'].append(msg.text[:200]))
    page.on('requestfailed', lambda req: 'ERR_ABORTED' not in (req.failure or '')
            and issues['加载失败'].append(f'{req.url[:120]}（{req.failure}）'))
    page.on('response', lambda res: res.status >= 400 and not res.url.endswith('favicon.ico')
            and issues['加载失败'].append(f'{res.url[:120]}（HTTP {res.status}）'))
    try:
        page.goto(url, wait_until='load', timeout=30000)
    except Exception as error:
        issues['加载失败'].append(f'页面加载超时或失败：{str(error).splitlines()[0][:160]}')
    try:
        page.wait_for_load_state('networkidle', timeout=wait_ms)
    except Exception:
        pass
    page.wait_for_timeout(800)
    return page


MIRRORS = ('https://npmmirror.com/mirrors/playwright', None)


def install_chromium():
    """下载 Playwright 的 Chromium 无界面版；先用国内镜像，失败再用官方源。返回是否成功。"""
    import os
    hosts = (os.environ['PLAYWRIGHT_DOWNLOAD_HOST'],) if os.environ.get('PLAYWRIGHT_DOWNLOAD_HOST') else MIRRORS
    print('未找到可用的浏览器，正在下载 Playwright 的 Chromium（约 100MB，只需一次）……', flush=True)
    for host in hosts:
        env = dict(os.environ)
        if host:
            env['PLAYWRIGHT_DOWNLOAD_HOST'] = host
        else:
            env.pop('PLAYWRIGHT_DOWNLOAD_HOST', None)
        for extra in (['--only-shell'], []):
            try:
                result = subprocess.run([sys.executable, '-m', 'playwright', 'install', 'chromium', *extra],
                                        env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
            except subprocess.TimeoutExpired:
                break
            if result.returncode == 0:
                print(f'已下载 Chromium（{host or "官方源"}）。', flush=True)
                return True
            if 'only-shell' not in (result.stderr + result.stdout):
                break
    return False


def launch(p):
    for options in ({}, {'channel': 'chrome'}, {'channel': 'msedge'}):
        try:
            return p.chromium.launch(timeout=3000, **options)
        except Exception:
            continue
    if '--install-browser' in sys.argv and install_chromium():
        try:
            return p.chromium.launch(timeout=10000)
        except Exception as error:
            raise RuntimeError(f'已下载 Chromium 但无法启动：{str(error).splitlines()[0][:100]}')
    raise RuntimeError('找不到可用的浏览器；默认不下载。获准后可使用 --install-browser，或保留静态检查结果')


def new_context(browser, offline, **options):
    context = browser.new_context(**options)
    if offline:
        context.route(re.compile(r'^https?://'), lambda route: route.abort('internetdisconnected'))
    return context


def figures_only(url, out_dir, offline=False):
    """快速模式：只输出图示总览与加载时的脚本错误。"""
    from playwright.sync_api import sync_playwright
    issues = {name: [] for name in ('脚本错误', '控制台错误', '加载失败')}
    with sync_playwright() as p:
        browser = launch(p)
        page = open_page(new_context(browser, offline, viewport={'width': 1440, 'height': 900}), url, issues, 6000)
        page.evaluate(SCROLL_THROUGH)
        if page.evaluate(VIEWS)['paged']:
            figures = new_figures()
            walk_pages(page, out_dir, collections.defaultdict(list), figures)
            sheet, taken, hidden = figure_result(out_dir, figures)
        else:
            sheet, taken, hidden = figure_sheet(page, out_dir)
        browser.close()
    return issues, sheet, taken, hidden


def pages_only(url, out_dir, offline=False):
    """快速模式：逐页截图拼成总览，报告加载错误与版式问题。返回 (问题, 总览, 页数, 说明)；不是翻页结构时页数为 None。"""
    from playwright.sync_api import sync_playwright
    issues = {name: [] for name in ('脚本错误', '控制台错误', '加载失败', '多页同时显示', '页内内容溢出', '页面下部留空')}
    with sync_playwright() as p:
        browser = launch(p)
        page = open_page(new_context(browser, offline, viewport={'width': 1440, 'height': 900}), url, issues, 6000)
        if not page.evaluate(VIEWS)['paged']:
            browser.close()
            return issues, None, None, ''
        sheet, count, note, _ = walk_pages(page, out_dir, issues)
        browser.close()
    return issues, sheet, count, note


def browser_check(url, out_dir, offline=False, html_path=None):
    from playwright.sync_api import sync_playwright
    issues = {name: [] for name in ('脚本错误', '控制台错误', '加载失败', '预览面板中无法正常运行', '公式错误', '坏图',
                                    '空白内容区', '内容区只有标题', '图表或三维区未渲染', '图标无字形', '页面漏出占位文字',
                                    '多页同时显示', '页内内容溢出', '页面下部留空',
                                    '滚动后仍不可见', '操作后报错', '操作后出现异常文字', '操作后内容变空', '窄屏横向溢出')}
    sheet = None
    info = []
    shots = []
    with sync_playwright() as p:
        browser = launch(p)
        desktop = new_context(browser, offline, viewport={'width': 1440, 'height': 900})
        page = open_page(desktop, url, issues, 10000)
        found = page.evaluate(PAGE_PROBE)
        issues['公式错误'] += found['katex']
        issues['坏图'] += found['images']
        if found['moduleNotRun']:
            issues['脚本错误'].append('互动脚本没有运行（页面里的模块脚本未执行），由 JS 生成的内容都不会出现')
        issues['图表或三维区未渲染'] += found['chartEmpty']
        shots.append(out_dir / '1-desktop-top.png')
        page.screenshot(path=str(shots[-1]))
        page.evaluate(SCROLL_THROUGH)
        silent = page.evaluate(SILENT_PROBE)
        issues['图标无字形'] += silent['icons']
        issues['页面漏出占位文字'] += silent['leaks']
        issues['滚动后仍不可见'] += silent['hidden']
        views = page.evaluate(VIEWS)
        pages, charts = 0, found['chartTotal']
        if views['paged']:
            figures = new_figures()
            overview, pages, note, seen = walk_pages(page, out_dir, issues, figures, probes=True)
            charts = max(charts, seen)
            sheet, taken, hidden = figure_result(out_dir, figures)
            info.append(f'翻页结构共 {views["total"]} 页，已逐页截图并检查 {pages} 页' + (f'；{note}' if note else ''))
            if overview:
                shots.append(overview)
        else:
            if page.evaluate('document.documentElement.scrollHeight > innerHeight * 1.3'):
                page.evaluate("window.scrollTo({ top: (document.documentElement.scrollHeight - innerHeight) / 2, behavior: 'instant' })")
                label = '2-desktop-middle.png'
            else:
                page.keyboard.press('ArrowRight')
                page.keyboard.press('ArrowRight')
                label = '2-desktop-page3.png'
            page.wait_for_timeout(1200)
            shots.append(out_dir / label)
            page.screenshot(path=str(shots[-1]))
            sheet, taken, hidden = figure_sheet(page, out_dir)
        final = page.evaluate(PAGE_PROBE)
        issues['空白内容区'] += final['empty']
        issues['内容区只有标题'] += final['titleOnly']
        if charts:
            empty = len(set(issues['图表或三维区未渲染']))
            info.append(f'图表与三维区 {charts} 个，已渲染 {max(0, charts - empty)} 个')
        if taken:
            info.append(f'示意图与图表 {taken} 个已截入总览' + (f'，另有 {hidden} 个在未打开的页面或标签中未截取' if hidden else ''))
        done = interaction_check(desktop, url, issues, pages)
        if any(done.values()):
            info.append(f'已操作按钮 {done["button"]} 个、滑块 {done["range"]} 个、下拉框 {done["select"]} 个')
        if offline and html_path:
            preview = preview_check(browser, html_path, found['textLength'])
            issues['预览面板中无法正常运行'] += preview
            info.append('已模拟 WorkBuddy 预览面板加载（沙箱内嵌框架，禁止 data: 脚本）')
        mobile = new_context(browser, offline, viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        page = open_page(mobile, url, {k: [] for k in issues}, 5000)
        issues['窄屏横向溢出'] += page.evaluate(OVERFLOW_PROBE)
        shots.append(out_dir / '3-mobile-top.png')
        page.screenshot(path=str(shots[-1]))
        browser.close()
    if sheet and sheet.suffix:
        shots.append(sheet)
    elif sheet:
        info.append(f'未安装 Pillow，示意图单独保存在 {sheet}')
    return issues, shots, info


def combined_sheet(shots, out_dir):
    """把桌面首屏、桌面中段（翻页结构为逐页总览）、窄屏首屏与图示总览拼成一张 check.jpg；没有 Pillow 时返回 None。"""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    try:
        font = ImageFont.load_default(size=22)
    except TypeError:
        font = ImageFont.load_default()
    by_name = {pathlib.Path(s).name: pathlib.Path(s) for s in shots}
    desktop = [by_name.get('1-desktop-top.png'),
               by_name.get('5-pages.jpg') or by_name.get('2-desktop-middle.png') or by_name.get('2-desktop-page3.png')]
    mobile = by_name.get('3-mobile-top.png')
    figures = by_name.get('4-figures.jpg')
    label_h, width, top_h, bottom_h = 32, 2400, 750, 900
    sheet = Image.new('RGB', (width, 2 * label_h + top_h + bottom_h), (235, 235, 235))
    draw = ImageDraw.Draw(sheet)

    def place(path, box, label):
        x, y, w, h = box
        draw.rectangle([x, y, x + w - 4, y + label_h - 4], fill=(20, 20, 20))
        draw.text((x + 8, y + 3), label, fill=(255, 255, 255), font=font)
        if not path or not path.exists():
            draw.text((x + 20, y + label_h + 20), '(none)', fill=(120, 120, 120), font=font)
            return
        image = Image.open(path).convert('RGB')
        image.thumbnail((w - 8, h - 8))
        sheet.paste(image, (x + (w - image.width) // 2, y + label_h + (h - image.height) // 2))

    half = width // 2
    place(desktop[0], (0, 0, half, top_h), '1 desktop top')
    second = {'5-pages.jpg': f'2 all pages ({len(list((out_dir / "pages").glob("*.png")))})', '2-desktop-middle.png': '2 desktop middle'}
    place(desktop[1], (half, 0, half, top_h), second.get(desktop[1].name if desktop[1] else '', '2 desktop page 3'))
    mobile_w = 460
    place(mobile, (0, label_h + top_h, mobile_w, bottom_h), '3 mobile')
    tiles = sorted((out_dir / 'figures').glob('*.png')) if figures else []
    box = (mobile_w, label_h + top_h, width - mobile_w, bottom_h)
    if tiles:
        x0, y0, w, h = box
        draw.rectangle([x0, y0, x0 + w - 4, y0 + label_h - 4], fill=(20, 20, 20))
        draw.text((x0 + 8, y0 + 3), f'4 figures ({len(tiles)})', fill=(255, 255, 255), font=font)
        images = [Image.open(tile).convert('RGB') for tile in tiles]
        area_w, area_h = w - 4, h - 4

        def fitted(columns):
            rows = -(-len(images) // columns)
            cw, ch = area_w / columns, area_h / rows
            return sum(min((cw - 10) / im.width, (ch - 22) / im.height) ** 2 * im.width * im.height for im in images)

        columns = max(range(1, len(images) + 1), key=fitted)
        rows = -(-len(images) // columns)
        cw, ch = area_w // columns, area_h // rows
        for k, image in enumerate(images):
            cx, cy = x0 + (k % columns) * cw, y0 + label_h + (k // columns) * ch
            image.thumbnail((cw - 10, ch - 22))
            draw.text((cx + 4, cy), str(k + 1), fill=(60, 60, 60), font=font)
            sheet.paste(image, (cx + (cw - image.width) // 2, cy + 20 + (ch - 22 - image.height) // 2))
    else:
        place(figures, box, '4 figures')
    path = out_dir / 'check.jpg'
    sheet.save(path, quality=82)
    return path


def has_module(name):
    import importlib.util
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def doctor():
    """仅检查本地能力，浏览器候选各最多等待 3 秒；不联网、不下载。"""
    import json
    have_pillow = has_module('PIL')
    have_playwright = has_module('playwright')
    browser, notes = 'unavailable', []
    if have_playwright:
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                for options in ({}, {'channel': 'chrome'}, {'channel': 'msedge'}):
                    try:
                        p.chromium.launch(timeout=3000, **options).close()
                        browser = 'ready'
                        break
                    except Exception:
                        continue
        except Exception as error:
            notes.append(f'Playwright 启动失败：{str(error).splitlines()[0][:120]}')
    level = 'static-only' if browser != 'ready' else ('full' if have_pillow else 'basic')
    if browser != 'ready':
        notes.append('仅能静态检查；获准安装后按工程约定补依赖，不自动下载浏览器')
    if not have_pillow:
        notes.append('缺 Pillow：不拼总览图；已有截图逐张查看')
    report = {'level': level, 'python': '.'.join(map(str, sys.version_info[:3])),
              'curl': bool(shutil.which('curl')), 'node': bool(shutil.which('node')),
              'pillow': have_pillow, 'playwright': have_playwright, 'browser': browser, 'notes': notes}
    print(json.dumps(report, ensure_ascii=False))
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(signal, 'SIGPIPE'):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    args = sys.argv[1:]
    if '--doctor' in args:
        return doctor()
    if not args or args[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    target = pathlib.Path(args[0]).resolve()
    out_dir = pathlib.Path(args[args.index('--out') + 1]) if '--out' in args else pathlib.Path(tempfile.mkdtemp(prefix='edu-html-check-'))
    out_dir.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        print(f'找不到：{target}')
        return 2

    for flag, run, title in (('--pages', pages_only, '逐页总览'), ('--figures', figures_only, '图示总览')):
        if flag not in args:
            continue
        server = None
        try:
            if target.is_file():
                url = target.as_uri()
            else:
                server, url = serve(target)
            issues, sheet, count, extra = run(url, out_dir, offline=target.is_file())
        except ImportError:
            print(f'未安装 Playwright，无法生成{title}；验证未完成。')
            return 3
        except Exception as error:
            print(f'无法生成{title}：{str(error).splitlines()[0][:160]}；验证未完成')
            return 3
        finally:
            if server:
                server.shutdown()
        if flag == '--pages' and count is None:
            print('页面没有翻页或分章结构（2 个以上 data-view 且只显示其中一个），--pages 不适用')
            return 0
        for name, items in issues.items():
            items = list(dict.fromkeys(items))
            if items:
                print(f'【{name}】{len(items)} 项' + ('（提示）' if name in HINTS else ''))
                for item in items[:LIMIT]:
                    print(f'  - {item}')
        if flag == '--pages':
            if extra:
                print(f'说明：{extra}')
            print(f'逐页总览：{sheet or out_dir / "pages"}（{count} 页）')
        elif count:
            print(f'图示总览：{sheet}（{count} 个' + (f'，另有 {extra} 个在未打开的页面或标签中' if extra else '') + '）')
        else:
            print('页面上没有可截取的示意图')
        return 0

    problems, sources, missing_paths = static_issues(target)
    root = target.parent if target.is_file() else target
    missing = {path.relative_to(root).as_posix() for path in missing_paths if path.is_relative_to(root)}
    report = {'引用缺失': problems}
    shots, notes = [], []
    browser_complete = False
    try:
        if '--static' in args:
            raise RuntimeError('已指定 --static')
        if target.is_file():
            url, server = target.as_uri(), None
        else:
            server, url = serve(target)
        try:
            found, shots, info = browser_check(url, out_dir, offline=target.is_file(),
                                               html_path=target if target.is_file() else None)
            notes += info
            if target.is_file():
                notes.append('已按断网环境检查（拦截全部网络请求）')
            found['加载失败'] = [item for item in found['加载失败']
                             if not (item.startswith(url) and item[len(url):].split('（')[0] in missing)]
            found['坏图'] = [item for item in found['坏图'] if item.removeprefix('./') not in missing]
            report.update(found)
            browser_complete = True
        finally:
            if server:
                server.shutdown()
    except ImportError:
        notes.append('未安装 Playwright，改为静态检查（未在浏览器中运行页面，未检查 CDN）')
        print('【仅静态检查】未安装 Playwright：本次只查引用与模块语法，未在浏览器中运行页面。')
        report['模块语法'] = syntax_issues(sources)
    except Exception as error:
        notes.append(f'浏览器检查未完成（{str(error).splitlines()[0][:120]}），改为静态检查')
        print('【仅静态检查】浏览器检查未完成：本次只查引用与模块语法。')
        report['模块语法'] = syntax_issues(sources)

    if report.get('模块语法', []) is None:
        notes.append('未安装 Node，未检查模块语法')
        report['模块语法'] = []
    groups = {'必须修复': [], '提示（可不修）': []}
    for name, items in report.items():
        items = list(dict.fromkeys(items))
        if items:
            groups['提示（可不修）' if name in HINTS else '必须修复'].append((name, items))
    for title, entries in groups.items():
        if not entries:
            continue
        print(f'== {title} ==')
        for name, items in entries:
            print(f'【{name}】{len(items)} 项')
            for item in items[:LIMIT]:
                print(f'  - {item}')
            if len(items) > LIMIT:
                print(f'  - ……另有 {len(items) - LIMIT} 项')
    for note in notes:
        print(f'说明：{note}')
    blocking, hints = groups['必须修复'], groups['提示（可不修）']
    if blocking:
        print('结论：有必须修复的问题，一次改完后再检查')
    elif not browser_complete:
        print('结论：静态检查未发现问题，但浏览器验证未完成；不能视为完整通过（退出码 3）')
    elif hints:
        print('结论：未发现必须修复的问题，可以交付（提示项不用修）')
    else:
        print('结论：未发现问题')
    if shots:
        overview = combined_sheet(shots, out_dir)
        if overview:
            print(f'截图总览：{overview}（只看这一张）')
            print('单张截图（需要看细节时再打开）：' + '  '.join(str(s) for s in shots))
        else:
            print('截图：' + '  '.join(str(s) for s in shots))
            print('注意：未安装 Pillow，没有拼出 check.jpg，需要逐张打开上面的截图查看。')
    return 1 if blocking else (0 if browser_complete else 3)


if __name__ == '__main__':
    sys.exit(main())
