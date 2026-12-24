"""把商家的二维码贴进海报的留白位。二维码由程序贴，不让生图模型画。
用法：
  python paste_qr.py 海报.png 输出.png --qr 二维码图片.png [--corner br|bl]
  python paste_qr.py 海报.png 输出.png --url https://...   用链接现生成二维码（需 pip install qrcode）
留白位位置由 box_check 检出；检不出时退出码 1，不硬贴。
二维码放在留白位正中，底下垫一块比留白位略大的白底板，四周留 8% 白边保证能扫。
依赖：pip install pillow numpy"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from box_check import find_box  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


def opt(name, default=None):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


def main():
    pos = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] not in ("--qr", "--url", "--corner")]
    if len(pos) < 2 or not (opt("--qr") or opt("--url")):
        print(__doc__)
        sys.exit(2)
    src, dst = pos[0], pos[1]
    corner = opt("--corner", "br")
    box = find_box(src, corner)
    if not box:
        print("没有检出留白位，不贴。请重出这张图，或用 --corner 换个角落再试。")
        sys.exit(1)
    if opt("--qr"):
        qr = Image.open(opt("--qr")).convert("RGB")
    else:
        try:
            import qrcode
        except ImportError:
            print("缺少 qrcode 库：pip install qrcode")
            sys.exit(3)
        q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0, box_size=10)
        q.add_data(opt("--url"))
        q.make(fit=True)
        qr = q.make_image(fill_color="black", back_color="white").convert("RGB")
    poster = Image.open(src).convert("RGB")
    s = box["size"]
    short = min(poster.size)
    need = round(short * 0.03)                          # 离边缘至少 3% 短边，避免被朋友圈裁掉
    gx = poster.width - box["x"] - s
    gy = poster.height - box["y"] - s
    if box["corner"] == "bl":
        box["x"] += max(0, need - box["x"])
    else:
        box["x"] -= max(0, need - gx)
    box["y"] -= max(0, need - gy)
    pad = round(s * 0.08)
    qr = qr.resize((s - 2 * pad, s - 2 * pad), Image.NEAREST)
    out = round(short * 0.015)                          # 白底板比留白位外扩一点，盖住模型有时画上的细边框
    x0, y0 = max(0, box["x"] - out), max(0, box["y"] - out)
    x1, y1 = min(poster.width, box["x"] + s + out), min(poster.height, box["y"] + s + out)
    poster.paste(Image.new("RGB", (x1 - x0, y1 - y0), "white"), (x0, y0))
    poster.paste(qr, (box["x"] + pad, box["y"] + pad))
    poster.save(dst)
    print(f"已贴好：{dst}  位置({box['x']},{box['y']}) 边长{s}px")


if __name__ == "__main__":
    main()
