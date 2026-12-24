#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给云端 ImageGen 生成的底图加上固定的「AI生成」标识。

与本地绘图用同一份实现(runtime/scripts/ai_generated_watermark.py): 右下角
半透明圆角底 + 白字, 字号按短边缩放, 输出 RGB PNG。本地绘图由服务端自动加,
不需要调用本脚本。

用法:
    python scripts/watermark.py "<ImageGen 返回的图片>" --out "<任务目录>/bg.png"

输出一行 JSON:
    成功  {"ok": true, "image": "<输出绝对路径>", "width": W, "height": H}
    失败  {"ok": false, "error": "<code>", "message": "..."}
退出码: 0 成功, 1 处理失败, 2 参数或环境错误。

不覆盖源图: 未给 --out 时写到源图旁的 <名字>-ai.png。

Pillow: 当前解释器有就直接用。没有时借用同一专家包里 poster-compose 的引导:
换到装有 Pillow 的解释器重跑本脚本; 都没有时只往 WorkBuddy 托管的隔离 env
补装 Pillow, 不碰系统 Python。非 Intel AI PC 上没有本技能的 venv, 所以需要这一步。
"""

import argparse
import json
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
RUNTIME_SCRIPTS = SKILL_DIR / "runtime" / "scripts"
COMPOSE_SCRIPTS = SKILL_DIR.parent / "poster-compose" / "scripts"

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass


def emit(payload, code):
    print(json.dumps(payload, ensure_ascii=False))
    sys.exit(code)


def ensure_pillow():
    try:
        import PIL  # noqa: F401
        return
    except ImportError:
        pass
    if (COMPOSE_SCRIPTS / "compose.py").is_file():
        sys.path.insert(0, str(COMPOSE_SCRIPTS))
        # 导入时执行 compose.ensure_pillow(): 找到带 Pillow 的解释器就用它重跑
        # 本脚本(同样的参数), 找不到就以 ERROR[environment] 退出。
        import compose  # noqa: F401
        return
    emit({"ok": False, "error": "environment",
          "message": "未找到装有 Pillow 的 Python 解释器; 请先 pip install pillow 再重试"}, 2)


def main():
    ap = argparse.ArgumentParser(description="给云端生成的图片加 AI生成 标识")
    ap.add_argument("image", help="源图片路径(ImageGen 的输出)")
    ap.add_argument("--out", help="输出 PNG 路径; 默认写到源图旁的 <名字>-ai.png")
    args = ap.parse_args()

    src = Path(args.image).expanduser().resolve()
    if not src.is_file():
        emit({"ok": False, "error": "image_missing", "message": "源图片不存在: %s" % src}, 2)
    out = Path(args.out).expanduser().resolve() if args.out else src.with_name(src.stem + "-ai.png")
    if out == src:
        emit({"ok": False, "error": "invalid_args",
              "message": "--out 不能与源图相同; 请另存一份, 保留 ImageGen 原图"}, 2)
    if out.suffix.lower() != ".png":
        out = out.with_suffix(".png")

    ensure_pillow()
    sys.path.insert(0, str(RUNTIME_SCRIPTS))
    from PIL import Image
    from ai_generated_watermark import save_ai_generated_png

    try:
        with Image.open(src) as im:
            im.load()
            image = im.convert("RGB")
        save_ai_generated_png(image, out)
    except ValueError as exc:  # 小于 128x128, 放不下可读的标识
        emit({"ok": False, "error": "invalid_args", "message": str(exc)}, 2)
    except Exception as exc:
        emit({"ok": False, "error": "watermark_failed",
              "message": "%s: %s" % (type(exc).__name__, exc)}, 1)
    emit({"ok": True, "image": str(out), "width": image.size[0], "height": image.size[1]}, 0)


if __name__ == "__main__":
    main()
