"""生成 E08 聚光灯遮罩：python3 make_spot_mask.py out.png [不透明度0-1] [圆孔半径占页面高比例]
插入 PPT 时尺寸设为页面的 1.5 倍；圆孔在图片正中，left = 热点x - 1.5*页宽/2，top = 热点y - 1.5*页高/2"""
import sys
from PIL import Image, ImageDraw, ImageFilter
out = sys.argv[1] if len(sys.argv) > 1 else 'spot_mask.png'
op = float(sys.argv[2]) if len(sys.argv) > 2 else 0.86
rr = float(sys.argv[3]) if len(sys.argv) > 3 else 0.15
W, H = 2880, 1620
m = Image.new('L', (W, H), int(255 * op)); r = int(H / 1.5 * rr)
ImageDraw.Draw(m).ellipse([W//2-r, H//2-r, W//2+r, H//2+r], fill=0)
m = m.filter(ImageFilter.GaussianBlur(r * 0.35))
img = Image.new('RGBA', (W, H), (8, 8, 10, 0)); img.putalpha(m); img.save(out)
print('saved', out)
