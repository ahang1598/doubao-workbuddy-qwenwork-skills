#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
poster-compose / 海报排版与合成引擎

把「文生图背景 + 中文文案 + Logo/素材」合成为一张可交付的海报 PNG。

用法:
    python scripts/compose.py --spec spec.json [--output out.png]
    python scripts/compose.py --spec spec.json --set title.text="新的标题"
    python scripts/compose.py --spec spec.json --validate

spec.json 结构见 ../SKILL.md 与 templates/ 下的四个场景模板。

运行环境: Python 3.8+ 且装有 Pillow (>=9.1)。
若当前解释器缺少 Pillow, 脚本会自动寻找其它带 Pillow 的解释器重新执行;
都没有时仅在 WorkBuddy 托管的隔离环境中补装 Pillow(绝不修改用户自己的解释器),
该环境不存在则给出明确的安装提示, 绝不静默降级。
"""

import argparse
import json
import os
import re
import math
import subprocess
import sys
import time
from pathlib import Path


def _relax_console_encoding():
    """控制台可能是 GBK(cp936)等窄编码, 无法表示 U+2705/U+274C 这类字符。

    只放宽错误处理、不改变编码: 中文照常显示, 无法表示的字符降级为 '?'。
    否则图已经写盘却崩在最后一行打印上, 退出码变成 1, 调用方会误判为失败
    并重试; 而默认防覆盖会让重试产出 _v2/_v3。
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass


_relax_console_encoding()


# --------------------------------------------------------------------------
# 0. Pillow 引导: 换一个有 Pillow 的解释器重跑; 都没有则装进托管隔离 env
# --------------------------------------------------------------------------

_CANDIDATE_PYTHONS = [
    os.environ.get("POSTER_PYTHON", ""),
    os.environ.get("PYTHON", ""),
    "python3",
    "python",
    "py -3",
]


def _iter_candidate_interpreters():
    """生成可能装有 Pillow 的解释器候选(跨平台, 不硬编码任何个人路径)。"""
    seen = set()

    def push(item):
        if not item:
            return
        item = item.strip()
        if item and item not in seen:
            seen.add(item)
            yield item

    for c in _CANDIDATE_PYTHONS:
        yield from push(c)

    home = Path.home()
    if sys.platform == "win32":
        # WorkBuddy 托管 Python 虚拟环境(官方隔离目录, 优先度最高)
        cfg = Path(os.environ.get("WORKBUDDY_CONFIG_DIR", str(home / ".workbuddy")))
        yield from push(str(cfg / "binaries" / "python" / "envs" / "default" / "Scripts" / "python.exe"))
        # 常见 Python 发行版安装位置(仅为兜底候选, 不存在时自动跳过)
        bases = [
            home / "miniforge3" / "python.exe",
            home / "miniconda3" / "python.exe",
            home / "anaconda3" / "python.exe",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Python",
        ]
        for b in bases:
            if b.is_dir():
                for p in sorted(b.glob("*/python.exe"), reverse=True):
                    yield from push(str(p))
            else:
                yield from push(str(b))
    else:
        for p in (
            home / "miniforge3" / "bin" / "python3",
            home / "miniconda3" / "bin" / "python3",
            home / "anaconda3" / "bin" / "python3",
            Path("/opt/homebrew/bin/python3"),
            Path("/usr/local/bin/python3"),
            Path("/usr/bin/python3"),
        ):
            yield from push(str(p))


def _interpreter_argv(value):
    # An interpreter path containing spaces is one argv item.
    return ["py", "-3"] if value == "py -3" else [value.strip('"')]


def _has_pillow(interpreter):
    try:
        cmd = _interpreter_argv(interpreter) + ["-c", "import PIL; PIL.__version__"]
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        return r.returncode == 0
    except Exception:
        return False


_PILLOW_SPEC = os.environ.get("POSTER_PILLOW_SPEC", "pillow>=9.1")
_BOOTSTRAP_SENTINEL = "POSTER_PILLOW_BOOTSTRAP"


def _say(msg):
    """引导期的用户可见输出; 控制台可能是 GBK 等窄编码, 不得因此崩溃。"""
    try:
        print(msg)
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, "encoding", None) or "ascii"
        print(msg.encode(enc, "replace").decode(enc, "replace"))


def _managed_env_python():
    """返回 WorkBuddy 托管隔离 env 的解释器路径, 不满足条件返回 None。

    三条都成立才返回:
      - 位于 WORKBUDDY_CONFIG_DIR(默认 ~/.workbuddy)下的托管 env
      - 是 venv 且 include-system-site-packages = false
      - 该解释器自报的 sys.prefix 确实落在这个 env 内
    合起来保证: 自动安装绝不会落到用户的系统 Python、conda base 或项目 venv。
    """
    cfg = Path(os.environ.get("WORKBUDDY_CONFIG_DIR", str(Path.home() / ".workbuddy")))
    env = cfg / "binaries" / "python" / "envs" / "default"
    exe = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python3")
    marker = env / "pyvenv.cfg"
    if not exe.is_file() or not marker.is_file():
        return None
    try:
        text = marker.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    isolated = False
    for line in text.splitlines():
        key, _, value = line.partition("=")
        if key.strip().lower() == "include-system-site-packages":
            isolated = value.strip().lower() == "false"
    if not isolated:
        return None
    try:
        probe = subprocess.run(
            [str(exe), "-c", "import sys; print(sys.prefix)"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60, text=True)
        if probe.returncode != 0:
            return None
        if Path(probe.stdout.strip()).resolve() != env.resolve():
            return None
    except Exception:
        return None
    return str(exe)


def _release_lock(lock_path):
    try:
        lock_path.unlink()
    except OSError:
        pass


def _acquire_lock(lock_path, timeout=600.0):
    """独占锁: 避免并行的海报任务同时 pip install 破坏同一个 env。"""
    deadline = time.time() + timeout
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode("ascii"))
            os.close(fd)
            return True
        except FileExistsError:
            try:
                if time.time() - lock_path.stat().st_mtime > timeout:
                    lock_path.unlink()  # 持锁进程已死, 清理陈旧锁
                    continue
            except OSError:
                pass
            if time.time() >= deadline:
                return False
            time.sleep(2.0)
        except OSError:
            return False


def _install_pillow(exe):
    """只装 Pillow, 且只接受二进制 wheel。返回 (是否成功, pip 输出)。"""
    base = [exe, "-m", "pip", "install",
            # 禁止回退到 sdist: 那会下载源码并执行 setup.py 编译
            "--only-binary=:all:",
            "--no-input", "--disable-pip-version-check"]
    vendor = Path(__file__).resolve().parent.parent / "vendor"
    attempts = []
    if vendor.is_dir():  # 随包 wheel 优先, 断网/内网也能装
        attempts.append(base + ["--no-index", "--find-links", str(vendor), _PILLOW_SPEC])
    attempts.append(base + [_PILLOW_SPEC])
    out = ""
    for cmd in attempts:
        try:
            r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=900, text=True, errors="replace")
        except Exception as exc:
            out = "%s: %s" % (type(exc).__name__, exc)
            continue
        out = r.stdout or ""
        if r.returncode == 0:
            return True, out
    return False, out


def _relaunch(exe):
    """换到 exe 重跑当前命令; 不返回。"""
    # execv 直接替换进程映像, Python 缓冲区不会自动 flush; stdout 非 TTY 时
    # (被上层捕获的场景)引导提示会整段丢失, 因此必须先 flush。
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except Exception:
            pass
    os.environ[_BOOTSTRAP_SENTINEL] = "1"  # 子进程不再进入安装分支
    if os.name == "nt":
        # Windows 上 os.execv 并不替换进程映像: 父进程立刻以 0 退出、子进程分离运行。
        # 调用方会拿到 exit=0 且没有任何输出, 产物还晚一步才出现 —— 分类退出码和
        # --json 全部失效。必须同步等待子进程并透传它的真实退出码。
        sys.exit(subprocess.run([exe] + sys.argv).returncode)
    os.execv(exe, [exe] + sys.argv)


def _bootstrap_into_managed_env():
    """现成解释器都缺 Pillow 时, 把 Pillow 补进 WorkBuddy 托管隔离 env。

    成功时 execv 到该 env(不返回); 不满足条件或失败时返回, 由调用方报错退出。
    """
    if os.environ.get(_BOOTSTRAP_SENTINEL):
        return  # 已自举过一次, 不递归
    if os.environ.get("POSTER_NO_AUTO_INSTALL"):
        return  # 用户显式关闭
    exe = _managed_env_python()
    if not exe:
        return  # 没有托管 env: 不碰用户的任何解释器

    env_dir = Path(exe).parent.parent
    lock = env_dir / ".poster-compose-bootstrap.lock"
    if not _acquire_lock(lock):
        _say("提示: 另一个任务正在安装 Pillow, 等待超时, 本次不重复安装。")
        return
    try:
        if _has_pillow(exe):  # 等锁期间别的进程可能已经装好
            _release_lock(lock)
            _relaunch(exe)
        _say("未找到可用的 Pillow, 正在补装到 WorkBuddy 托管环境(不影响系统 Python):")
        _say("  目标环境: " + str(env_dir))
        _say("  安装内容: " + _PILLOW_SPEC + " (约 7 MB, 仅首次)")
        ok, log = _install_pillow(exe)
        if not ok:
            _say("安装失败, pip 输出如下:")
            _say((log or "").strip()[-2000:])
            return
        if not _has_pillow(exe):  # pip 返回 0 不等于能 import
            _say("pip 报告安装成功, 但该环境仍无法 import PIL; 不继续。")
            return
        _say("安装完成, 使用该环境继续合成。")
        _release_lock(lock)
        _relaunch(exe)
    finally:
        _release_lock(lock)


def ensure_pillow():
    """保证本进程能 import PIL; 否则重exec到带 Pillow 的解释器。"""
    try:
        import PIL  # noqa: F401
        return
    except ImportError:
        pass

    current = os.path.abspath(sys.executable)
    for cand in _iter_candidate_interpreters():
        try:
            probe = subprocess.run(
                _interpreter_argv(cand) + ["-c", "import sys; print(sys.executable)"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60,
                text=True,
            )
        except Exception:
            continue
        if probe.returncode != 0:
            continue
        resolved = os.path.abspath((probe.stdout or "").strip() or "")
        if resolved and resolved == current:
            continue
        if _has_pillow(cand):
            _relaunch(probe.stdout.strip())

    # 现成解释器都没有 Pillow: 只允许补装进 WorkBuddy 托管的隔离 env。
    # 成功时在函数内部 execv 走掉, 不会返回到这里。
    _bootstrap_into_managed_env()

    sys.stderr.write(
        "ERROR[environment] 未找到装有 Pillow 的 Python 解释器。\n"
        "   请安装后重试(推荐装到当前工作区使用的解释器):\n"
        "     pip install pillow\n"
        "   或显式指定解释器:\n"
        "     POSTER_PYTHON=/path/to/python python scripts/compose.py --spec spec.json\n"
        "   (自动补装只作用于 WorkBuddy 托管环境; POSTER_NO_AUTO_INSTALL=1 可关闭)\n"
    )
    sys.exit(2)


ensure_pillow()

from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402


# --------------------------------------------------------------------------
# 0b. 失败分类: 调用方(含 LLM)据退出码决定下一步, 不必解析中文文本
# --------------------------------------------------------------------------


class ComposeError(Exception):
    """带分类和处置建议的失败。"""

    exit_code = 1
    error = "internal_error"
    hint = "未预期的内部错误; 原样重试通常无效。"

    def __init__(self, message, where=None, hint=None, **extra):
        super().__init__(message)
        self.where = where
        if hint:
            self.hint = hint
        self.extra = extra


class SpecError(ComposeError, ValueError):
    """spec 内容或命令行参数写错: 调用方改完可以重试。"""

    exit_code = 3
    error = "spec_invalid"
    hint = "修改 spec 或参数后重跑; 不要原样重试。"


class AssetMissingError(ComposeError, FileNotFoundError):
    """引用的素材/背景不存在: 需要真实文件, 不能凭空生成。"""

    exit_code = 4
    error = "asset_missing"
    hint = "向用户索要该文件或修正路径; 不要用占位图冒充。"


class EnvError(ComposeError):
    """运行环境缺依赖(字体、Pillow 等): 重试无效。"""

    exit_code = 2
    error = "environment"
    hint = "先修复运行环境或如实告知用户; 重试无效。"


_FONT_USAGE = []


def _record_font(requested, actual_path, fallback):
    """记录每次字体解析的请求值与实际命中, 供输出显式报告, 杜绝静默回退。"""
    entry = {
        "requested": requested or None,
        "actual": os.path.basename(actual_path) if actual_path else None,
        "actual_path": actual_path,
        "fallback": bool(fallback),
    }
    if entry not in _FONT_USAGE:
        _FONT_USAGE.append(entry)


# --------------------------------------------------------------------------
# 1. 字体解析
# --------------------------------------------------------------------------

FONT_FILES = {
    "microsoft yahei": ("msyh.ttc", "msyhbd.ttc"),
    "微软雅黑": ("msyh.ttc", "msyhbd.ttc"),
    "msyh": ("msyh.ttc", "msyhbd.ttc"),
    "simhei": ("simhei.ttf", "simhei.ttf"),
    "黑体": ("simhei.ttf", "simhei.ttf"),
    "heiti": ("simhei.ttf", "simhei.ttf"),
    "simsun": ("simsun.ttc", "simsun.ttc"),
    "宋体": ("simsun.ttc", "simsun.ttc"),
    "simkai": ("simkai.ttf", "simkai.ttf"),
    "楷体": ("simkai.ttf", "simkai.ttf"),
    "kaiti": ("simkai.ttf", "simkai.ttf"),
    "dengxian": ("Deng.ttf", "Dengb.ttf"),
    "等线": ("Deng.ttf", "Dengb.ttf"),
    "arial": ("arial.ttf", "arialbd.ttf"),
    "helvetica": ("Helvetica.ttc", "Helvetica.ttc"),
    "pingfang": ("PingFang.ttc", "PingFang.ttc"),
    "hiragino sans gb": ("Hiragino Sans GB.ttc", "Hiragino Sans GB.ttc"),
    "noto sans cjk": ("NotoSansCJK-Regular.ttc", "NotoSansCJK-Bold.ttc"),
    "noto sans sc": ("NotoSansSC-Regular.otf", "NotoSansSC-Bold.otf"),
    "source han sans": ("SourceHanSansSC-Regular.otf", "SourceHanSansSC-Bold.otf"),
    "wqy-zenhei": ("wqy-zenhei.ttc", "wqy-zenhei.ttc"),
}

FONT_DIRS = []
if sys.platform == "win32":
    FONT_DIRS = [
        Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts",
    ]
elif sys.platform == "darwin":
    FONT_DIRS = [
        Path("/System/Library/Fonts"),
        Path("/Library/Fonts"),
        Path.home() / "Library" / "Fonts",
    ]
else:
    FONT_DIRS = [
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        Path.home() / ".local" / "share" / "fonts",
        Path.home() / ".fonts",
    ]


def _locate(filename):
    for d in FONT_DIRS:
        if not d or not Path(d).is_dir():
            continue
        direct = Path(d) / filename
        if direct.is_file():
            return str(direct)
        for p in Path(d).rglob(filename):
            return str(p)
    return None


def resolve_font(spec, size, bold=False):
    """spec 可以是字体文件路径, 也可以是字体名。返回 (ImageFont, 是否合成加粗)。

    找不到请求的字体时仍会回退到任一可用中文字体(避免豆腐块), 但会把
    requested/actual/fallback 记入 _FONT_USAGE, 由输出层显式报告——
    请求了某个字体却没用上, 绝不能表现为一次干净的成功。
    """
    requested = str(spec).strip() if spec else ""
    found = None
    if requested:
        direct = Path(requested)
        if direct.is_file():
            found = str(direct)
        if not found:
            files = FONT_FILES.get(requested.lower())
            if files:
                target = files[1] if bold and files[1] else files[0]
                found = _locate(target) or _locate(files[0])
        if not found:
            # 名字匹配失败时, 在字体目录里按关键字搜一遍
            key = requested.lower()
            for d in FONT_DIRS:
                if not d or not Path(d).is_dir():
                    continue
                for q in Path(d).rglob("*"):
                    if q.suffix.lower() in (".ttf", ".otf", ".ttc") and key in q.name.lower():
                        found = str(q)
                        break
                if found:
                    break
    if found:
        _record_font(requested, found, False)
        return ImageFont.truetype(found, size), False
    # 最后回落到任何可用的中文字体, 避免中文变豆腐块
    for name in ("微软雅黑", "黑体", "simhei", "noto sans cjk", "wqy-zenhei", "arial"):
        for f in FONT_FILES.get(name, ()):
            hit = _locate(f)
            if hit:
                _record_font(requested, hit, bool(requested))
                return ImageFont.truetype(hit, size), False
    raise EnvError("没有可用的字体文件",
                   hint="安装中文字体, 或在 spec 的 font 字段填字体文件的绝对路径。")


# --------------------------------------------------------------------------
# 2. 工具函数
# --------------------------------------------------------------------------

def parse_color(value, default=(255, 255, 255, 255)):
    """支持 #RGB / #RRGGBB / #RRGGBBAA / [r,g,b] / [r,g,b,a] / 颜色名。"""
    if value is None:
        return default
    if isinstance(value, (list, tuple)):
        if len(value) == 3:
            return tuple(value) + (255,)
        if len(value) == 4:
            return tuple(value)
        return default
    s = str(value).strip()
    if s.startswith("#"):
        s = s[1:]
        if len(s) == 3:
            s = "".join(c * 2 for c in s)
        if len(s) == 6:
            s += "ff"
        if len(s) == 8:
            return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4, 6))
    return default


def to_px(value, base):
    """相对坐标(0-1)或绝对像素 -> 像素。"""
    if value is None:
        return 0
    if isinstance(value, str) and value.strip().endswith("%"):
        return int(float(value.strip().rstrip("%")) / 100.0 * base)
    v = float(value)
    if -1.0 <= v <= 1.0 and v != 0 and abs(v) < 1:
        # 0<v<1 视为相对比例; 负数同理
        return int(v * base)
    return int(v)


def _is_rel(value):
    if isinstance(value, str):
        return True
    return isinstance(value, (int, float)) and 0 < abs(float(value)) <= 1.0


def dim(value, base):
    """宽度/高度类数值: 0-1 视为比例, >=1 且非百分比字符串视为像素。"""
    if value is None:
        return None
    if isinstance(value, str) and value.strip().endswith("%"):
        return int(float(value.strip().rstrip("%")) / 100.0 * base)
    v = float(value)
    if 0 < v <= 1.0:
        return int(round(v * base))
    return int(round(v))


def text_width(draw, text, font, spacing=0):
    if not text:
        return 0
    if spacing:
        return sum(draw.textlength(ch, font=font) for ch in text) + spacing * (len(text) - 1)
    return draw.textlength(text, font=font)


def is_cjk(ch):
    o = ord(ch)
    return (
        0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF
        or 0x3000 <= o <= 0x303F or 0xFF00 <= o <= 0xFFEF
    )


def wrap_text(draw, text, font, max_width, spacing=0):
    """Wrap CJK characters and Latin words without dropping non-whitespace content."""
    if max_width is None or max_width <= 0:
        return str(text).split("\n")
    lines = []
    for para in str(text).split("\n"):
        if not para:
            lines.append("")
            continue
        tokens = re.findall(r"[\u3400-\u9fff\u3000-\u303f\uff00-\uffef]|[^\s\u3400-\u9fff\u3000-\u303f\uff00-\uffef]+|[ \t]+", para)
        current = ""
        for token in tokens:
            if token.isspace():
                if current:
                    current += token
                continue
            if current and text_width(draw, current + token, font, spacing) > max_width:
                lines.append(current.rstrip())
                current = ""
            # Long words may break between characters; never discard a character.
            for ch in token:
                if current and text_width(draw, current + ch, font, spacing) > max_width:
                    lines.append(current.rstrip())
                    current = ""
                current += ch
        lines.append(current.rstrip())
    return lines or [""]


# --------------------------------------------------------------------------
# 3. 元素绘制
# --------------------------------------------------------------------------

def anchored_xy(x, y, w, h, anchor="lt"):
    aliases = {"center": "mm", "middle": "mm", "top": "mt", "tr": "rt", "bl": "lb", "br": "rb"}
    anchor = aliases.get(str(anchor).lower(), str(anchor).lower())
    if anchor not in ("lt", "mt", "rt", "lm", "mm", "rm", "lb", "mb", "rb"):
        raise SpecError("未知锚点: " + str(anchor), where="anchor",
                    hint="anchor 取 lt/mt/rt/lm/mm/rm/lb/mb/rb 或 center。")
    return int(x - {"l": 0, "m": w / 2, "r": w}[anchor[0]]), int(y - {"t": 0, "m": h / 2, "b": h}[anchor[1]])


def apply_opacity(layer, opacity):
    opacity = float(opacity)
    if not 0 <= opacity <= 1:
        raise SpecError("opacity 必须在 0 到 1 之间", where="opacity")
    layer.putalpha(layer.getchannel("A").point(lambda a: round(a * opacity)))
    return layer


def draw_gradient(canvas, el, W, H):
    direction = str(el.get("direction", "vertical")).lower()
    c1 = parse_color(el.get("from", "#000000"))
    c2 = parse_color(el.get("to", "#ffffff"))
    box = el.get("box") or [0, 0, 1, 1]
    x0, y0 = to_px(box[0], W), to_px(box[1], H)
    x1, y1 = dim(box[2], W), dim(box[3], H)
    if x1 is not None:
        x1 = x0 + x1
    if y1 is not None:
        y1 = y0 + y1
    x1 = x1 if x1 else W
    y1 = y1 if y1 else H
    x1, y1 = max(x1, x0 + 1), max(y1, y0 + 1)
    w, h = x1 - x0, y1 - y0

    strip_size = h if direction in ("vertical", "v") else w
    strip_size = max(2, min(strip_size, 4096))
    strip = Image.new("RGBA", (1, strip_size))
    sd = ImageDraw.Draw(strip)
    for i in range(strip_size):
        t = i / (strip_size - 1)
        sd.point((0, i), fill=tuple(
            int(round(c1[k] + (c2[k] - c1[k]) * t)) for k in range(4)
        ))
    if direction in ("vertical", "v"):
        grad = strip.resize((w, h))
    else:
        # 顺时针 90 度会把渐变起点转到右边, from/to 就左右颠倒了;
        # 逆时针才让 from 落在左侧, 与纵向 from=顶部 的约定一致。
        grad = strip.rotate(90, expand=True).resize((w, h))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(grad, (x0, y0))
    return layer


def draw_rect(canvas, el, W, H):
    x, y = to_px(el.get("x", 0), W), to_px(el.get("y", 0), H)
    w = dim(el.get("w", 0.2), W)
    h = dim(el.get("h", 0.1), H)
    x, y = anchored_xy(x, y, w, h, el.get("anchor", "lt"))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    radius = int(el.get("radius", 0))
    fill = parse_color(el.get("fill", "#ffffff"))
    outline = parse_color(el["outline"]) if el.get("outline") else None
    width = int(el.get("outline_width", 2))
    box = [x, y, x + w, y + h]
    if radius > 0:
        d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
    else:
        d.rectangle(box, fill=fill, outline=outline, width=width)
    return apply_opacity(layer, el.get("opacity", 1))


def draw_line(canvas, el, W, H):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x1, y1 = to_px(el.get("x", 0), W), to_px(el.get("y", 0), H)
    x2 = to_px(el.get("x2", 1), W)
    y2 = to_px(el.get("y2", el.get("y", 0)), H)
    d.line([x1, y1, x2, y2], fill=parse_color(el.get("color", "#ffffff")),
           width=int(el.get("width", 4)))
    return layer


def draw_image_el(canvas, el, W, H, base_dir):
    src = el.get("src") or el.get("path")
    if not src:
        raise SpecError("image 元素缺少 src", where="elements[].src")
    p = Path(src)
    if not p.is_absolute():
        p = Path(base_dir) / src
    if not p.is_file():
        raise AssetMissingError(f"素材不存在: {p}", where="elements[].src")
    img = Image.open(p).convert("RGBA")
    x, y = to_px(el.get("x", 0), W), to_px(el.get("y", 0), H)
    w = dim(el.get("w"), W)
    h = dim(el.get("h"), H)
    fit = str(el.get("fit", "cover")).lower()
    if fit not in ("cover", "contain", "fill", "none"):
        raise SpecError("未知图片适配方式: " + str(fit), where="elements[].fit",
                        hint="fit 取 cover/contain/fill/none; 二维码用 contain。")
    if fit == "none":
        w, h = None, None
    if w and h:
        fit = str(el.get("fit", "cover")).lower()
        if fit in ("cover", "contain", "fill"):
            scale = max(w / img.width, h / img.height) if fit == "cover" else min(w / img.width, h / img.height)
            if fit == "fill":
                img = img.resize((w, h), Image.LANCZOS)
            else:
                nw, nh = max(1, int(img.width * scale)), max(1, int(img.height * scale))
                img = img.resize((nw, nh), Image.LANCZOS)
                l, t = (nw - w) // 2, (nh - h) // 2
                img = img.crop((l, t, l + w, t + h))
        else:
            img = img.resize((w, h), Image.LANCZOS)
    elif w and not h:
        h = int(img.height * w / img.width)
        img = img.resize((w, h), Image.LANCZOS)
    elif h and not w:
        w = int(img.width * h / img.height)
        img = img.resize((w, h), Image.LANCZOS)
    w, h = img.width, img.height

    x, y = anchored_xy(x, y, w, h, el.get("anchor", "lt"))
    if el.get("circle"):
        mask = Image.new("L", (w * 4, h * 4), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, w * 4 - 1, h * 4 - 1), fill=255)
        mask = mask.resize((w, h), Image.LANCZOS)
        img.putalpha(Image.composite(img.getchannel("A"), Image.new("L", (w, h), 0), mask))

    radius = int(el.get("radius", 0))
    if radius > 0:
        mask = Image.new("L", (w * 4, h * 4), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * 4 - 1, h * 4 - 1), radius=radius * 4, fill=255)
        mask = mask.resize((w, h), Image.LANCZOS)
        img.putalpha(Image.composite(img.getchannel("A"), Image.new("L", (w, h), 0), mask))

    opacity = el.get("opacity")
    if opacity is not None and float(opacity) < 1.0:
        a = img.getchannel("A").point(lambda v: int(v * float(opacity)))
        img.putalpha(a)

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(img, (x, y))
    return layer


def render_text_block(draw, el, W, H, force_size=None):
    """返回 (lines, font, line_height, block_w, block_h)。"""
    size = int(force_size or el.get("size", 48))
    font, synthetic = resolve_font(el.get("font"), size, bold=bool(el.get("bold")))
    stroke = int(el.get("stroke_width", 1 if synthetic and el.get("bold") else 0))
    lh_ratio = float(el.get("line_height", 1.35))
    line_h = int(size * lh_ratio + stroke * 2)
    spacing = float(el.get("letter_spacing", 0))
    max_w = dim(el.get("max_width", el.get("w", 0.84)), W)

    text = str(el.get("text", ""))
    # 注意: letter_spacing 在 draw 阶段通过逐字定位实现, 不在这里插入空格,
    # 否则依赖字体里有 U+2009 等窄空格字形, 很多中文字体会变豆腐块。

    lines = wrap_text(draw, text, font, max_w, spacing)
    block_h = line_h * len(lines)
    return lines, font, line_h, max_w, block_h, stroke


def draw_text_el(canvas, el, W, H):
    probe = ImageDraw.Draw(canvas)
    size = int(el.get("size", 48))
    min_size = int(el.get("min_size", 12))
    max_h = dim(el.get("max_height"), H)
    spacing = float(el.get("letter_spacing", 0))
    while True:
        lines, font, line_h, block_w, block_h, stroke = render_text_block(probe, el, W, H, size)
        widths = [text_width(probe, line, font, spacing) for line in lines]
        overflow = (max_h is not None and block_h > max_h) or any(w + 2 * stroke > block_w for w in widths)
        if not overflow:
            break
        if size <= min_size:
            raise SpecError(
            "文字超出文本框，已到最小字号: " + str(el.get("id", el.get("text", "")))[:80],
            where="elements[].max_height",
            hint="扩大 w/max_height、降低 size/min_size, 或精简文案; 不得删字充数。")
        size = max(min_size, size - max(1, int(size * 0.06)))
    x = to_px(el.get("x", 0.08), W)
    y = to_px(el.get("y", 0.1), H)
    # x/y always locate the text block; anchor is independent of text alignment.
    x, y = anchored_xy(x, y, block_w, block_h, el.get("anchor", "lt"))
    align = el.get("align", "left")
    if align not in ("left", "center", "right"):
        raise SpecError("未知文字对齐方式: " + str(align), where="elements[].align",
                        hint="align 取 left/center/right; 垂直方向请用 anchor。")
    if el.get("valign", "top") != "top":
        raise SpecError("不支持 valign", where="elements[].valign",
                        hint="改用 anchor=lm/mm/rm 表达垂直居中。")
    color = parse_color(el.get("color", "#ffffff"))
    stroke_fill = parse_color(el["stroke"]) if el.get("stroke") else color

    def paint(target, fill, offset=0):
        d = ImageDraw.Draw(target)
        for i, (line, width) in enumerate(zip(lines, widths)):
            lx = x + (0 if align == "left" else (block_w - width) / 2 if align == "center" else block_w - width)
            ly = y + i * line_h
            if spacing:
                for ch in line:
                    d.text((lx + offset, ly + offset), ch, font=font, fill=fill,
                           stroke_width=stroke, stroke_fill=fill)
                    lx += text_width(probe, ch, font) + spacing
            else:
                d.text((lx + offset, ly + offset), line, font=font, fill=fill,
                       stroke_width=stroke, stroke_fill=stroke_fill if not offset else fill)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if el.get("shadow"):
        shadow = el["shadow"]
        paint(layer, parse_color(shadow.get("color", "#00000088")), int(shadow.get("offset", 2)))
        layer = layer.filter(ImageFilter.GaussianBlur(int(shadow.get("blur", 8))))
    paint(layer, color)
    return apply_opacity(layer, el.get("opacity", 1))


# --------------------------------------------------------------------------
# 4. 主流程
# --------------------------------------------------------------------------

def load_bg(spec, W, H, base_dir):
    """生成背景画布: 纯色 / 图片 / 图片+蒙版。"""
    bg = spec.get("background")
    if not bg:
        return Image.new("RGBA", (W, H), parse_color(spec.get("canvas_color", "#ffffff")))

    if isinstance(bg, str):
        bg = {"image": bg}
    if bg.get("color") and not bg.get("image"):
        return Image.new("RGBA", (W, H), parse_color(bg["color"]))

    p = Path(bg["image"])
    if not p.is_absolute():
        p = Path(base_dir) / bg["image"]
    if not p.is_file():
        raise AssetMissingError(f"背景图不存在: {p}", where="background.image")
    img = Image.open(p).convert("RGBA")
    fit = str(bg.get("fit", "cover")).lower()
    if fit == "cover":
        scale = max(W / img.width, H / img.height)
        nw, nh = max(1, int(img.width * scale)), max(1, int(img.height * scale))
        img = img.resize((nw, nh), Image.LANCZOS)
        l = int((nw - W) / 2 * float(bg.get("focus_x", 0.5)) * 2)
        t = int((nh - H) / 2 * float(bg.get("focus_y", 0.5)) * 2)
        l = max(0, min(l, nw - W))
        t = max(0, min(t, nh - H))
        img = img.crop((l, t, l + W, t + H))
    elif fit == "contain":
        img.thumbnail((W, H), Image.LANCZOS)
        canvas = Image.new("RGBA", (W, H), parse_color(bg.get("matte", spec.get("canvas_color", "#ffffff"))))
        canvas.paste(img, ((W - img.width) // 2, (H - img.height) // 2), img)
        img = canvas
    else:
        img = img.resize((W, H), Image.LANCZOS)
    return img


def compose(spec, base_dir, output_override=None, overwrite=False):
    validate_spec(spec)
    size = spec.get("size") or [1080, 1440]
    W, H = int(size[0]), int(size[1])
    canvas = load_bg(spec, W, H, base_dir).convert("RGBA")

    for i, el in enumerate(spec.get("elements", [])):
        t = str(el.get("type", "text")).lower()
        if el.get("visible") is False:
            continue
        if t == "text":
            layer = draw_text_el(canvas, el, W, H)
        elif t == "rect":
            layer = draw_rect(canvas, el, W, H)
        elif t in ("image", "logo", "photo"):
            layer = draw_image_el(canvas, el, W, H, base_dir)
        elif t == "line":
            layer = draw_line(canvas, el, W, H)
        elif t in ("gradient", "overlay"):
            layer = draw_gradient(canvas, el, W, H)
        else:
            raise SpecError(f"未知元素类型: {t}", where="elements[%d].type" % i,
                            allowed=["text", "rect", "image", "line", "gradient"])
        canvas = Image.alpha_composite(canvas, layer)

    out = output_override or spec.get("output")
    if not out:
        raise SpecError("spec 缺少 output 字段", where="output")
    out_path = Path(out)
    if not out_path.is_absolute():
        out_path = Path(base_dir) / out_path
    out_path = out_path.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if spec.get("keep_original") is False and not overwrite:
        raise SpecError("keep_original=false 需要显式 --overwrite；默认始终另存",
                        where="keep_original",
                        hint="确认要覆盖再加 --overwrite; 否则删掉 keep_original。")
    original_path = out_path
    counter = 2
    # Exclusive creation prevents concurrent tasks from overwriting each other.
    while True:
        try:
            handle = out_path.open("wb" if overwrite else "xb")
            break
        except FileExistsError:
            out_path = original_path.with_name(f"{original_path.stem}_v{counter}{original_path.suffix or '.png'}")
            counter += 1
    with handle:
        canvas.convert("RGB").save(handle, "PNG", dpi=(float(spec.get("dpi", 96)),) * 2)
    return out_path, (W, H), len(spec.get("elements", []))


def deep_set(obj, dotted, value):
    keys = dotted.split(".")
    # A stable element ID (e.g. title.text) is supported across all templates.
    if keys[0] not in obj:
        matches = [el for el in obj.get("elements", []) if el.get("id") == keys[0]]
        if len(matches) != 1 or len(keys) < 2:
            available = [e["id"] for e in obj.get("elements", []) if e.get("id")]
            raise SpecError("未知字段或元素 ID: " + keys[0], where=dotted,
                            available_ids=available,
                            hint="用 --set <元素ID>.<字段>=值, 或 --set elements.<下标>.<字段>=值。")
        cur, keys = matches[0], keys[1:]
    else:
        cur = obj
    for key in keys[:-1]:
        cur = cur[int(key)] if isinstance(cur, list) else cur[key]
    if isinstance(cur, list):
        cur[int(keys[-1])] = value
    else:
        if keys[-1] not in cur and keys[-1] not in {"font", "bold", "shadow", "color", "size", "opacity", "anchor", "max_height", "min_size", "letter_spacing", "visible"}:
            raise SpecError("未知字段: " + dotted, where=dotted)
        cur[keys[-1]] = value


def coerce(v):
    low = str(v).strip().lower()
    if low in ("true", "false"):
        return low == "true"
    try:
        return json.loads(v)
    except Exception:
        return v


def validate_spec(spec):
    if not isinstance(spec, dict):
        raise SpecError("spec 必须是对象")
    size = spec.get("size")
    if not isinstance(size, list) or len(size) != 2 or any(type(v) is not int or v <= 0 for v in size):
        raise SpecError("size 必须是两个正整数, 当前为: %r" % (size,), where="size")
    if not isinstance(spec.get("output"), str) or not spec["output"].strip():
        raise SpecError("缺少 output", where="output")
    if not isinstance(spec.get("elements", []), list):
        raise SpecError("elements 必须是数组", where="elements")
    ids = set()
    allowed = {"text", "rect", "image", "logo", "photo", "line", "gradient", "overlay"}
    for idx, el in enumerate(spec.get("elements", [])):
        at = "elements[%d]" % idx
        if not isinstance(el, dict) or el.get("type") not in allowed:
            raise SpecError("未知或缺少元素 type: %r" % (el.get("type") if isinstance(el, dict) else el,),
                            where=at + ".type", allowed=sorted(allowed))
        if el.get("id"):
            if el["id"] in ids:
                raise SpecError("重复元素 ID: " + el["id"], where=at + ".id")
            ids.add(el["id"])
        if el.get("visible") is False:
            continue
        if el["type"] == "text" and not str(el.get("text", "")).strip():
            raise SpecError("文本为空", where=at + ".text",
                            hint="填入真实文案, 或设 visible=false 隐藏该元素。")
        for key in ("size", "min_size", "line_height"):
            if key in el and (not math.isfinite(float(el[key])) or float(el[key]) <= 0):
                raise SpecError(key + " 必须为正数", where=at + "." + key)
        if "anchor" in el:
            anchored_xy(0, 0, 1, 1, el["anchor"])
    if not math.isfinite(float(spec.get("dpi", 96))) or float(spec.get("dpi", 96)) <= 0:
        raise SpecError("dpi 必须为正数", where="dpi")


def _write_json_out(path, payload):
    """把结构化结果写进文件。stdout 在部分宿主里会被整段丢弃, 文件不会。"""
    if not path:
        return
    try:
        target = Path(path)
        if target.parent and not target.parent.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except Exception as exc:  # 写不成不能掩盖原始结果
        sys.stderr.write("WARNING 无法写入 --json-out %s: %s\n" % (path, exc))


def _emit_failure(exc, as_json, json_out=None):
    """把失败统一成一份结构化结果, 并用分类退出码结束。"""
    if isinstance(exc, ComposeError):
        err, code, where, hint = exc.error, exc.exit_code, exc.where, exc.hint
        extra = dict(exc.extra)
    elif isinstance(exc, json.JSONDecodeError):
        err, code, where, extra = "spec_invalid", 3, "spec.json", {}
        hint = "spec 不是合法 JSON; 修正语法后重跑。"
    else:
        err, code, where, extra = "internal_error", 1, None, {}
        hint = "未预期的内部错误; 原样重试通常无效。"
    payload = {"ok": False, "error": err, "exit_code": code,
               "message": str(exc), "where": where, "next": hint}
    payload.update(extra)
    _write_json_out(json_out, payload)
    if as_json:
        print(json.dumps(payload, ensure_ascii=False))
    else:
        sys.stderr.write("ERROR[%s] %s\n" % (err, exc))
        if where:
            sys.stderr.write("  where: %s\n" % where)
        for key in ("allowed", "available_ids"):
            if extra.get(key):
                sys.stderr.write("  %s: %s\n" % (key, ", ".join(map(str, extra[key]))))
        sys.stderr.write("  next: %s\n" % hint)
    sys.exit(code)


def main():
    ap = argparse.ArgumentParser(description="海报排版与合成")
    ap.add_argument("--spec", required=True, help="spec.json 路径")
    ap.add_argument("--output", help="覆盖输出路径")
    ap.add_argument("--set", action="append", default=[], help="覆盖字段, 如 title.text=xxx")
    ap.add_argument("--validate", action="store_true", help="只校验 spec 结构")
    ap.add_argument("--overwrite", action="store_true", help="显式允许覆盖目标文件")
    ap.add_argument("--json", action="store_true", dest="as_json",
                    help="输出单个 JSON 对象(供程序/agent 解析), 成功失败都只走 stdout")
    ap.add_argument("--json-out", dest="json_out", metavar="路径",
                    help="把同样的 JSON 结果写入该文件; stdout 不可靠时用它取结果")
    args = ap.parse_args()

    spec_path = Path(args.spec)
    if not spec_path.is_file():
        _emit_failure(SpecError("spec 文件不存在: %s" % spec_path, where="--spec",
                                hint="检查 --spec 路径; 相对路径按当前工作目录解析。"),
                      args.as_json, args.json_out)
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))
        for item in args.set:
            if "=" not in item:
                raise SpecError("--set 必须为 field=value, 收到: " + item, where="--set")
            key, value = item.split("=", 1)
            deep_set(spec, key, coerce(value))
        validate_spec(spec)
        if args.validate:
            note = "结构校验通过; 不代表素材存在、版式合格或二维码可扫码"
            _write_json_out(args.json_out, {"ok": True, "validated": True, "note": note})
            if args.as_json:
                print(json.dumps({"ok": True, "validated": True, "note": note},
                                 ensure_ascii=False))
            else:
                print("OK " + note)
            return
        out_path, size, n = compose(spec, str(spec_path.parent), args.output, args.overwrite)
    except Exception as exc:
        _emit_failure(exc, args.as_json, args.json_out)

    # 防覆盖会另存 _v2/_v3, 实际路径常常不等于 spec 里的 output: 显式告知调用方
    requested = Path(args.output or spec.get("output", ""))
    if not requested.is_absolute():
        requested = Path(spec_path.parent) / requested
    requested = requested.resolve()

    fallbacks = [f for f in _FONT_USAGE if f.get("fallback")]
    warnings = ["字体回退: 请求 %s -> 实际使用 %s" % (f["requested"], f["actual"])
                for f in fallbacks]
    if requested != out_path:
        warnings.append("目标文件已存在, 另存为 %s (原文件未改动)" % out_path.name)

    payload = {
        "ok": True,
        "output": str(out_path),
        "requested_output": str(requested),
        "renamed": requested != out_path,
        "size": [size[0], size[1]],
        "elements": n,
        "bytes": out_path.stat().st_size,
        "dpi": float(spec.get("dpi", 96)),
        "fonts": _FONT_USAGE,
        "warnings": warnings,
    }
    _write_json_out(args.json_out, payload)
    if args.as_json:
        print(json.dumps(payload, ensure_ascii=False))
        return

    print("OK 海报已生成: " + str(out_path))
    print("   尺寸: %dx%d" % (size[0], size[1]))
    print("   元素: %d 个" % n)
    print("   大小: %.1f KB" % (out_path.stat().st_size / 1024.0))
    if _FONT_USAGE:
        print("   字体: " + ", ".join(sorted({f["actual"] for f in _FONT_USAGE if f["actual"]})))
    for w in warnings:
        print("WARNING " + w)


if __name__ == "__main__":
    main()
