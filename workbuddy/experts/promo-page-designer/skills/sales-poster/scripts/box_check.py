"""二维码留白位检测：在指定角落找一块纯色正方形，返回像素位置和尺寸。贴二维码时直接用这个坐标。
用法：python box_check.py 图片.png [--corner br|bl] [--json]
判定：离右（或左）边缘 12%、离下边缘 16% 短边以内（底部常有一行小字，留白位会被抬高），存在边长 15%–30% 短边的近纯色正方形（std<5）；多个时取最大、最靠角落的。
退出码：0 找到；1 没找到。也可 import find_box。依赖：pip install pillow numpy"""
import json
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")


def find_box(path, corner="br", std_max=5.0):
    img = Image.open(path).convert("RGB")
    if corner == "bl":
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    im = np.asarray(img, dtype=np.float64)
    H, W, _ = im.shape
    short = min(W, H)
    x0, y0 = int(W * 0.55), int(H * 0.55)
    reg = im[y0:, x0:]
    h, w, _ = reg.shape
    ii = np.pad(reg, ((1, 0), (1, 0), (0, 0))).cumsum(0).cumsum(1)
    ii2 = np.pad(reg ** 2, ((1, 0), (1, 0), (0, 0))).cumsum(0).cumsum(1)

    def S(a, y, x, s):
        return a[y + s, x + s] - a[y, x + s] - a[y + s, x] + a[y, x]

    gap_x, gap_y = int(short * 0.12), int(short * 0.16)
    best = None
    for s in range(int(short * 0.30), int(short * 0.15) - 1, -4):
        ys = np.arange(max(0, h - s - gap_y), h - s + 1, 2)
        xs = np.arange(max(0, w - s - gap_x), w - s + 1, 2)
        if len(ys) == 0 or len(xs) == 0:
            continue
        Y, X = np.meshgrid(ys, xs, indexing="ij")
        n = s * s
        m = S(ii, Y, X, s) / n
        v = S(ii2, Y, X, s) / n - m ** 2
        std = np.sqrt(np.maximum(v, 0).mean(-1))
        ok = std < std_max
        if ok.any():
            score = (Y + X) * ok - (~ok) * 1e9
            k = np.unravel_index(score.argmax(), score.shape)
            y, x = int(Y[k]), int(X[k])
            best = dict(x=x0 + x, y=y0 + y, size=s, std=round(float(std[k]), 2))
            break
    if not best:
        return None
    right_gap = W - best["x"] - best["size"]
    if corner == "bl":                      # 翻转回原图坐标
        best["x"] = right_gap
    best.update(corner=corner, image_w=W, image_h=H,
                edge_gap_x=round(right_gap / short, 3),
                edge_gap_y=round((H - best["y"] - best["size"]) / short, 3),
                size_ratio=round(best["size"] / short, 3))
    return best


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(2)
    corner = "bl" if "--corner" in sys.argv and sys.argv[sys.argv.index("--corner") + 1] == "bl" else "br"
    args = [a for a in args if a not in ("br", "bl")]
    r = find_box(args[0], corner)
    if "--json" in sys.argv:
        print(json.dumps(r, ensure_ascii=False))
    elif not r:
        print("未找到留白位")
    else:
        print(f"找到：起点({r['x']},{r['y']}) 边长{r['size']}px（短边的{r['size_ratio']:.0%}）"
              f" 离边缘 横向{r['edge_gap_x']:.1%} 纵向{r['edge_gap_y']:.1%}（按短边计）")
    sys.exit(0 if r else 1)


if __name__ == "__main__":
    main()
