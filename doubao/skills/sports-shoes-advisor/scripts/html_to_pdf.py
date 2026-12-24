#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
html_to_pdf.py - 将报告 HTML 转为可打印 PDF（零第三方依赖）

策略：探测系统已装的 Edge / Chrome，用 headless --print-to-pdf 转换。
因报告图表是内联 SVG + 内联 CSS（无 JS、无 CDN），打印结果确定性强、不会掉图。

用法：
    python html_to_pdf.py report.html                # 输出 report.pdf
    python html_to_pdf.py report.html out.pdf
    python html_to_pdf.py --probe                    # 只探测浏览器并退出
    python html_to_pdf.py report.html --screenshot    # 额外产出 PNG 便于快速目检

退出码：0 成功 / 1 转换失败（已打印降级指引）/ 2 参数错误
"""

import os
import shutil
import subprocess
import sys
import time

# 常见安装路径（Windows 优先，兼顾 macOS / Linux）
CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe"),
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/microsoft-edge",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]
PATH_NAMES = ["msedge", "chrome", "google-chrome", "chromium", "chromium-browser"]


def find_browser():
    """返回 (可执行路径, 来源说明) 或 (None, None)。"""
    for name in PATH_NAMES:
        p = shutil.which(name)
        if p:
            return p, f"PATH:{name}"
    for p in CANDIDATES:
        if p and os.path.isfile(p):
            return p, "已知安装路径"
    return None, None


def to_file_url(path):
    abspath = os.path.abspath(path).replace("\\", "/")
    if not abspath.startswith("/"):
        abspath = "/" + abspath
    from urllib.parse import quote
    return "file://" + quote(abspath, safe="/:")


def run(browser, args, timeout=120):
    try:
        r = subprocess.run([browser] + args, capture_output=True,
                           text=True, timeout=timeout)
        return r.returncode, (r.stderr or "")[-800:]
    except subprocess.TimeoutExpired:
        return -1, "浏览器进程超时"
    except OSError as e:
        return -1, f"启动失败: {e}"


def convert(html, out_pdf, browser, shot=False):
    url = to_file_url(html)
    base = [
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-extensions",
        "--disable-dev-shm-usage",
        "--virtual-time-budget=4000",
    ]
    ok = False
    # 新版参数优先；失败则退回旧版 --headless
    for head in ("--headless=new", "--headless"):
        args = [head] + [a for a in base if a != "--headless=new"]
        args += [f"--print-to-pdf={os.path.abspath(out_pdf)}",
                 "--no-pdf-header-footer", url]
        code, err = run(browser, args)
        time.sleep(0.4)
        if os.path.isfile(out_pdf) and os.path.getsize(out_pdf) > 0:
            ok = True
            break
        # --no-pdf-header-footer 在旧版本不被识别，去掉重试
        args = [a for a in args if a != "--no-pdf-header-footer"]
        code, err = run(browser, args)
        time.sleep(0.4)
        if os.path.isfile(out_pdf) and os.path.getsize(out_pdf) > 0:
            ok = True
            break
        sys.stderr.write(f"[尝试 {head}] 退出码={code} {err}\n")

    if ok and shot:
        png = os.path.splitext(out_pdf)[0] + ".png"
        run(browser, ["--headless=new", "--disable-gpu", "--no-sandbox",
                      "--window-size=720,2000",
                      f"--screenshot={os.path.abspath(png)}", url])
        if os.path.isfile(png):
            print(f"目检截图: {png}")
    return ok


def fallback_notice(html):
    sys.stderr.write(
        "\n未能自动生成 PDF。请任选一种降级方式：\n"
        f"  1) 用浏览器打开 {os.path.abspath(html)} → Ctrl+P → 目标改为「另存为 PDF」\n"
        "     （报告图表为内联 SVG，浏览器打印即可完整保留，不会掉图）\n"
        "  2) 若环境装有 minimax-pdf 技能，可改由该技能渲染\n"
        "  3) HTML 与 Markdown 版报告本身已可直接阅读与存档\n")


def main():
    argv = sys.argv[1:]
    if "--probe" in argv:
        b, src = find_browser()
        print(f"浏览器: {b}\n来源: {src}" if b else "未找到 Edge / Chrome")
        return 0 if b else 1
    if not argv:
        sys.stderr.write(__doc__)
        return 2

    html = argv[0]
    if not os.path.isfile(html):
        sys.stderr.write(f"错误：找不到输入文件 {html}\n")
        return 2
    shot = "--screenshot" in argv
    rest = [a for a in argv[1:] if not a.startswith("--")]
    out_pdf = rest[0] if rest else os.path.splitext(html)[0] + ".pdf"

    browser, src = find_browser()
    if not browser:
        sys.stderr.write("未找到 Edge / Chrome。\n")
        fallback_notice(html)
        return 1
    print(f"使用浏览器: {browser}（{src}）")

    if convert(html, out_pdf, browser, shot):
        print(f"PDF 已生成: {os.path.abspath(out_pdf)}"
              f"（{os.path.getsize(out_pdf)} 字节）")
        return 0
    fallback_notice(html)
    return 1


if __name__ == "__main__":
    sys.exit(main())
