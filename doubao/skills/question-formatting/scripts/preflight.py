#!/usr/bin/env python3
"""question-formatting 环境自检。

用法：python3 scripts/preflight.py        # 只体检
     python3 scripts/preflight.py --strict   # 有缺失项即返回 1（用于流程前置卡点）

检查项：python 版本、python-docx / lxml / numpy、可选的 PDF 转图工具、可选的 WPS CLI、中文字体。
输出每项 [OK] / [WARN] / [FAIL] 与对应的安装命令，不修改系统。
"""
import importlib
import importlib.util
import os
import platform
import shutil
import subprocess
import sys

SYSTEM = platform.system()  # Darwin / Linux / Windows


def ok(name, detail=''):
    return ('OK', name, detail)


def check_python():
    v = sys.version_info
    if v >= (3, 9):
        return ok('python3', f'{v.major}.{v.minor}.{v.micro}')
    return ('FAIL', 'python3', f'版本 {v.major}.{v.minor} 过低，需要 ≥3.9')


MODULES = [
    ('docx', 'python-docx', 'python-docx'),
    ('lxml', 'lxml', 'lxml'),
    ('numpy', 'numpy', 'numpy'),
    ('fitz', 'PyMuPDF（模板 PNG 回退）', 'PyMuPDF'),
]


def check_modules():
    rows = []
    for mod, pkg, pipname in MODULES:
        try:
            importlib.import_module(mod)
            rows.append(ok(pkg, '已安装'))
        except Exception:
            rows.append(('FAIL', pkg, f'缺少，安装：{pip_cmd(pipname)}'))
    if importlib.util.find_spec('PIL'):
        rows.append(ok('Pillow', '已安装（可选，用于放大复查）'))
    else:
        rows.append(('WARN', 'Pillow', f'未安装（可选）；安装：{pip_cmd("Pillow")}'))
    return rows


def pip_cmd(pkg):
    return f'python3 -m pip install --user {pkg}'


def check_bins():
    rows = []
    p = shutil.which('pdftoppm')
    if p:
        rows.append(ok('pdftoppm', p))
    else:
        rows.append(('WARN', 'pdftoppm', install_hint('pdftoppm')))

    wps = find_wps()
    if wps:
        rows.append(ok('wpscli', wps))
    else:
        rows.append(('WARN', 'wpscli', '未找到；使用 WPS 批量渲染时再安装，或按目标应用的其他导出方式验收'))

    if shutil.which('soffice') or shutil.which('libreoffice'):
        rows.append(('WARN', 'libreoffice', '存在，但不能当验收渲染器（字形/分页与 WPS 不同）'))
    return rows


def install_hint(name):
    if name == 'pdftoppm':
        if SYSTEM == 'Darwin':
            return '缺少 poppler：brew install poppler'
        if SYSTEM == 'Linux':
            return '缺少 poppler：sudo apt install poppler-utils'
        return '缺少 poppler：从 poppler-windows 下载并把 bin 加入 PATH'
    if name == 'wps':
        if SYSTEM == 'Darwin':
            return '未找到 WPS：安装 WPS Office 后确认 /Applications/wpsoffice.app/Contents/MacOS/wpscli 存在'
        if SYSTEM == 'Linux':
            return '未找到 WPS：安装 WPS Office 后确认 wpscli 在 PATH 中'
        return '未找到 WPS：安装 WPS Office 后确认 wpscli.exe 路径'
    return ''


def find_wps():
    p = shutil.which('wpscli')
    if p:
        return p
    candidates = [
        '/Applications/wpsoffice.app/Contents/MacOS/wpscli',
        '/Applications/WPS Office.app/Contents/MacOS/wpscli',
        os.path.expanduser('~/Applications/wpsoffice.app/Contents/MacOS/wpscli'),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


FONT_HINTS = ('SimSun', 'Songti', 'STSong', 'SimHei', 'Heiti', 'STHeiti', 'Times New Roman', 'TimesNewRoman')


def check_fonts():
    dirs = [
        '/System/Library/Fonts', '/Library/Fonts',
        os.path.expanduser('~/Library/Fonts'), '/usr/share/fonts', 'C:/Windows/Fonts',
    ]
    found = {}
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for root, _, files in os.walk(d):
            for f in files:
                for hint in FONT_HINTS:
                    if hint.lower().replace(' ', '') in f.lower().replace(' ', ''):
                        found.setdefault(hint, f)
    if found.get('SimSun') or found.get('Songti') or found.get('STSong'):
        song = 'OK'
    else:
        song = 'MISS'
    if found.get('SimHei') or found.get('Heiti') or found.get('STHeiti'):
        hei = 'OK'
    else:
        hei = 'MISS'
    detail = f'宋体{"有" if song == "OK" else "缺"} / 黑体{"有" if hei == "OK" else "缺"} / Times {"有" if found.get("Times New Roman") or found.get("TimesNewRoman") else "缺"}'
    if song == 'OK' and hei == 'OK':
        return [ok('中文字体', detail)]
    return [('WARN', '中文字体', detail + '；缺字体时 WPS/Word 会回退替换，需在成品里核对字形')]


def main():
    strict = '--strict' in sys.argv
    rows = [ok('系统', f'{SYSTEM} {platform.release()}')]
    rows += [check_python()]
    rows += check_modules()
    rows += check_bins()
    rows += check_fonts()

    width = max(len(r[1]) for r in rows)
    fails = warns = 0
    for level, name, detail in rows:
        print(f'[{level}] {name.ljust(width)}  {detail}')
        fails += level == 'FAIL'
        warns += level == 'WARN'

    print(f'\n汇总：{fails} 项缺失，{warns} 项提醒。')
    if fails:
        print('缺失项按上面提示安装后重跑本脚本；WPS 不可用时按 references/env-and-fallback.md 的降级链验收。')
    if strict and fails:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
