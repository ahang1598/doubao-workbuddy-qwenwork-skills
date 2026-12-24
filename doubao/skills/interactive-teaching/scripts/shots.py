#!/usr/bin/env python3
"""给成品 HTML 截自查用的图：首屏、每个场景、拖动第一个拖动点、滑块拨到最大、讲解（或按步推进）的第一步和最后一步。
用法：python3 shots.py 成品.html [-o shots]
输出 <目录>/NN-说明.png 和 shots.json（每张图截之前做了什么）。1920×1080，断网打开。
按环境依次尝试 Python Playwright、Node Playwright、Chromium 命令行（只能截首屏）；都没有时打印「无浏览器」并退出 0。
"""
import argparse, glob, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

# 页面里执行：列出要截的步骤。每步 {label, click: 选择器序号, drag: 拖动点, range: true, keys: [...]}
PLAN_JS = r"""() => {
  const steps = [{ label: '首屏' }];
  const vis = (e) => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0; };
  const seg = [...document.querySelectorAll('.bd-seg')].find(vis);
  if (seg) [...seg.querySelectorAll('button')].slice(1, 5).forEach((b, i) => steps.push({ label: '场景 ' + b.textContent.trim(), click: '.bd-seg button', index: i + 1, seg: true }));
  const h = [...document.querySelectorAll('.bd-handle')].find(vis);
  if (h) steps.push({ label: '拖动第一个拖动点', drag: true });
  if ([...document.querySelectorAll('input[type=range]')].some(vis)) steps.push({ label: '滑块拨到最大', range: true });
  const ex = document.getElementById('explain-btn') || [...document.querySelectorAll('button')].find((b) => vis(b) && b.textContent.includes('讲解'));
  if (ex) { ex.dataset.shotsExplain = '1'; steps.push({ label: '讲解第一步', click: '[data-shots-explain]', index: 0 }); steps.push({ label: '讲解最后一步', keys: Array(8).fill('PageDown') }); }
  else if (document.querySelector('.bd-hint-step')) steps.push({ label: '最后一步', keys: Array(12).fill('PageDown') });
  return steps;
}"""
RANGE_JS = r"""() => { for (const e of document.querySelectorAll('input[type=range]')) { e.value = e.max; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); } }"""
HANDLE_JS = r"""() => { const h = [...document.querySelectorAll('.bd-handle')].find((e) => e.getBoundingClientRect().width > 0); const b = h.getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; }"""

NODE_DRIVER = r"""
const { chromium } = require('playwright');
const [file, out, PLAN, RANGE, HANDLE] = process.argv.slice(1);
(async () => {
  const b = await chromium.launch({ args: ['--no-sandbox'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.route('**/*', (r) => (/^(file:|data:|blob:)/.test(r.request().url()) ? r.continue() : r.abort()));
  await p.goto('file://' + file); await p.waitForTimeout(1000);
  const steps = await p.evaluate(eval(PLAN)); const done = [];
  for (const [i, s] of steps.entries()) {
    try {
      if (s.click) await p.locator(s.click).nth(s.index).click({ timeout: 2000 });
      if (s.range) await p.evaluate(eval(RANGE));
      if (s.drag) { const [x, y] = await p.evaluate(eval(HANDLE)); await p.mouse.move(x, y); await p.mouse.down(); await p.mouse.move(x + 160, y - 40, { steps: 10 }); await p.mouse.up(); }
      for (const k of s.keys || []) { await p.keyboard.press(k); await p.waitForTimeout(150); }
      await p.waitForTimeout(700);
      const name = String(i).padStart(2, '0') + '-' + s.label.replace(/[\\/:*?"<>|\s]+/g, '') + '.png';
      await p.screenshot({ path: out + '/' + name }); done.push({ file: name, before: s.label });
    } catch (e) { done.push({ file: null, before: s.label, error: String(e).slice(0, 120) }); }
  }
  console.log(JSON.stringify(done)); await b.close();
})();
"""


# Playwright 自带的浏览器没装时，到这些位置找本机已有的 Chromium
BROWSERS = ['/usr/local/bin/chromium',
            '/opt/vm/preinstall/ms-playwright/chromium-*/chrome-linux*/chrome',
            '~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome',
            '~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/*.app/Contents/MacOS/*',
            '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']


def launch(pw):
    """先用 Playwright 自带的浏览器；没装时改用本机已有的 Chromium，不要直接退到只能截首屏的命令行。"""
    try:
        return pw.chromium.launch(args=['--no-sandbox'])
    except Exception as first:
        found = [shutil.which(n) for n in ('chromium', 'chromium-browser', 'google-chrome', 'chrome')]
        found += [p for pat in BROWSERS for p in sorted(glob.glob(os.path.expanduser(pat)), reverse=True)]
        for exe in filter(None, found):
            try:
                return pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])
            except Exception:
                pass
        raise first


def with_python(file, out):
    from playwright.sync_api import sync_playwright
    done = []
    with sync_playwright() as pw:
        b = launch(pw)
        p = b.new_page(viewport={'width': 1920, 'height': 1080})
        p.route('**/*', lambda r: r.continue_() if r.request.url.split(':')[0] in ('file', 'data', 'blob') else r.abort())
        p.goto('file://' + file); p.wait_for_timeout(1000)
        for i, s in enumerate(p.evaluate(PLAN_JS)):
            try:
                if s.get('click'): p.locator(s['click']).nth(s['index']).click(timeout=2000)
                if s.get('range'): p.evaluate(RANGE_JS)
                if s.get('drag'):
                    x, y = p.evaluate(HANDLE_JS); p.mouse.move(x, y); p.mouse.down(); p.mouse.move(x + 160, y - 40, steps=10); p.mouse.up()
                for k in s.get('keys', []): p.keyboard.press(k); p.wait_for_timeout(150)
                p.wait_for_timeout(700)
                name = f"{i:02d}-{''.join(ch for ch in s['label'] if ch not in ' /:*?<>|')}.png"
                p.screenshot(path=str(out / name)); done.append({'file': name, 'before': s['label']})
            except Exception as e:
                done.append({'file': None, 'before': s['label'], 'error': str(e)[:120]})
        b.close()
    return done


def with_node(file, out):
    r = subprocess.run(['node', '-e', NODE_DRIVER, file, str(out), PLAN_JS, RANGE_JS, HANDLE_JS], capture_output=True, text=True, timeout=300)
    if r.returncode: raise RuntimeError(r.stderr[-300:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def with_cli(file, out):
    exe = next((shutil.which(n) for n in ('chromium', 'chromium-browser', 'google-chrome', 'chrome') if shutil.which(n)), None)
    if not exe: raise RuntimeError('没有 chromium')
    subprocess.run([exe, '--headless=new', '--no-sandbox', '--hide-scrollbars', '--window-size=1920,1080', '--virtual-time-budget=2000',
                    f'--screenshot={out / "00-首屏.png"}', 'file://' + file], capture_output=True, timeout=120, check=True)
    return [{'file': '00-首屏.png', 'before': '首屏（命令行浏览器只能截首屏，交互状态没有截到）'}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('html'); ap.add_argument('-o', '--out', default='shots')
    a = ap.parse_args()
    file, out = str(Path(a.html).resolve()), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in (('Python Playwright', with_python), ('Node Playwright', with_node), ('Chromium 命令行', with_cli)):
        try:
            done = fn(file, out)
            (out / 'shots.json').write_text(json.dumps(done, ensure_ascii=False, indent=1))
            print(f'{name}：{sum(1 for d in done if d["file"])} 张，在 {out}')
            for d in done: print(' ', d['file'] or '失败', d['before'], d.get('error', ''))
            return
        except Exception as e:
            print(f'{name} 不可用：{str(e)[:100]}', file=sys.stderr)
    print('无浏览器，跳过截图自查')


main()
