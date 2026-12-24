#!/usr/bin/env python3
"""逐帧录制：python3 tools/record.py <fps> <start> <end> <pixelRatio>

- 单浏览器单页面，逐帧 __seek(sec) + 两次 rAF + JPEG 截图
- 已存在且 >20KB 的帧直接跳过，支持断点续录
- 依赖：playwright（pip 包即可）、/usr/local/bin/chromium、web 静态服务 8899
"""
import sys
import time
import pathlib
from playwright.sync_api import sync_playwright

FPS = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
START = int(sys.argv[2]) if len(sys.argv) > 2 else 0
END = int(sys.argv[3]) if len(sys.argv) > 3 else 10
PR = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
URL = "http://127.0.0.1:8899/index.html"
CHROME = "/usr/local/bin/chromium"
OUT = pathlib.Path("frames")
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=CHROME,
        args=["--no-sandbox", "--disable-dev-shm-usage"],
    )
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    page.goto(f"{URL}#t=0&pr={PR}", wait_until="load", timeout=120000)
    page.wait_for_function("window.__ready === true", timeout=180000)
    total = page.evaluate("window.__total()")

    t0 = time.time()
    done = 0
    for i in range(START, END):
        f = OUT / f"{i:05d}.jpg"
        if f.exists() and f.stat().st_size > 20000:
            continue
        page.evaluate("sec => window.__seek(sec)", i / FPS)
        page.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        page.screenshot(path=str(f), type="jpeg", quality=95)
        done += 1
        if done % 40 == 0:
            el = time.time() - t0
            per = el / done
            remain = (END - i - 1) * per
            print(
                f"frame {i}/{END}  {per:.2f}s/frame  ETA {remain / 60:.1f} min  total={total:.2f}s",
                flush=True,
            )
    browser.close()

print(f"done: {done} frames written to {OUT}", flush=True)
