# -*- coding: utf-8 -*-
"""
cover 布局库：30 套手账拼贴封面构图

设计原则（来自全网模板调研 + 手账排版共识）：
  1. 一页只允许一个主锚点，主图面积 >= 其他元素 2 倍
  2. 1 主色 + 2 辅色，色从主图取；全页不超过 2 个字体
  3. 留白 >= 30%，且有一整块空白不小于页面 1/6
  4. 纸片 2-5 度轻倾斜，至少保留一处垂直稳定
  5. 小元素成组用 3 或 5 个
  6. 统一轻接触阴影 + 叠压关系，元素不许浮在纸上
  7. 标题占视觉重心，缩略图里也要一眼可读
  8. 核心元素 <= 5 个（1 主图 + 2-3 票据 + 1 段文字 + <=2 装饰）

每套布局 = 一个函数，接收 Ctx，返回 body HTML 片段。
布局之间是「结构差异」，不是同一套骨架挪坐标。
"""
import os
import base64

W, H = 900, 1200
BG = "#EFE4D0"

# (主色, 辅色, 主标题色, 副标题色, 底纸色, 底纸纹理色)
PALETTES = {
    "hotpot": ("#D64541", "#F0B63A", "#FFFFFF", "#161616", "#EFE4D0", "rgba(190,160,115,.24)"),
    "earth":  ("#C97B4A", "#E8B84A", "#FFFFFF", "#161616", "#E8DCC8", "rgba(160,130,90,.26)"),
    "sea":    ("#5BA8D0", "#F0A8B8", "#FFFFFF", "#161616", "#DCE9F0", "rgba(120,160,190,.22)"),
    "night":  ("#D64541", "#2A2A2A", "#FFFFFF", "#F0C050", "#343A46", "rgba(255,255,255,.07)"),
    "jade":   ("#2D6A4F", "#E8C56A", "#FFFFFF", "#161616", "#E6EDE3", "rgba(110,140,110,.20)"),
    "ink":    ("#2C4A6B", "#7A8B99", "#FFFFFF", "#161616", "#E4E7EA", "rgba(120,140,160,.20)"),
    "sun":    ("#FFD84D", "#4A9BD8", "#161616", "#161616", "#F5EBC8", "rgba(200,170,90,.24)"),
    "forest": ("#3F6B4A", "#E6D7A8", "#FFFFFF", "#161616", "#E0E8DA", "rgba(90,120,90,.20)"),
    "rose":   ("#D9737F", "#F3D9C4", "#FFFFFF", "#161616", "#F4E3E0", "rgba(200,140,140,.20)"),
    "mono":   ("#2B2B2B", "#B9B4A8", "#FFFFFF", "#161616", "#E8E6E1", "rgba(120,120,120,.18)"),
    "sunset": ("#E8734A", "#6B4E9B", "#FFFFFF", "#161616", "#F2E0D2", "rgba(200,140,100,.24)"),
}

FONTS = {
    "xingkai": '"STXingkai","FZShuTi","KaiTi",serif',
    "xinwei":  '"STXinwei","FZShuTi","KaiTi",serif',
    "hupo":    '"STHupo","FZShuTi","KaiTi",serif',
    "shuti":   '"FZShuTi","STXingkai","KaiTi",serif',
    "hei":     '"Microsoft YaHei","PingFang SC",sans-serif',
    "song":    '"STSong","SimSun","Songti SC",serif',
}

SYMBOLS = {
    "sun":      '<circle cx="50" cy="50" r="22" fill="{c1}"/><g stroke="{c1}" stroke-width="6" stroke-linecap="round"><line x1="50" y1="8" x2="50" y2="18"/><line x1="50" y1="82" x2="50" y2="92"/><line x1="8" y1="50" x2="18" y2="50"/><line x1="82" y1="50" x2="92" y2="50"/><line x1="20" y1="20" x2="27" y2="27"/><line x1="73" y1="73" x2="80" y2="80"/><line x1="80" y1="20" x2="73" y2="27"/><line x1="27" y1="73" x2="20" y2="80"/></g>',
    "cloud":    '<path d="M22 72 a18 18 0 0 1 2 -36 a25 25 0 0 1 46 -9 a20 20 0 0 1 38 14 a16 16 0 0 1 0 31Z" fill="{c2}" opacity=".85"/>',
    "mountain": '<path d="M4 88 L34 30 L52 58 L68 38 L96 88Z" fill="{c1}" opacity=".8"/><path d="M34 30 L44 44 L34 46 L26 40Z" fill="#fff" opacity=".7"/>',
    "wave":     '<path d="M6 40 q14 -16 28 0 q14 16 28 0 q14 -16 28 0" stroke="{c1}" stroke-width="8" fill="none" stroke-linecap="round"/><path d="M6 66 q14 -16 28 0 q14 16 28 0 q14 -16 28 0" stroke="{c1}" stroke-width="8" fill="none" stroke-linecap="round" opacity=".5"/>',
    "tree":     '<rect x="45" y="58" width="10" height="34" fill="#8A6A42"/><circle cx="50" cy="42" r="28" fill="{c1}" opacity=".85"/><circle cx="34" cy="54" r="18" fill="{c1}" opacity=".7"/><circle cx="66" cy="54" r="18" fill="{c1}" opacity=".7"/>',
    "tower":    '<rect x="44" y="14" width="12" height="14" fill="{c1}"/><path d="M36 28 h28 l-3 14 h-22Z" fill="{c1}"/><path d="M30 42 h40 l-3 16 h-34Z" fill="{c1}" opacity=".85"/><path d="M24 58 h52 l-3 18 h-46Z" fill="{c1}" opacity=".7"/><rect x="18" y="76" width="64" height="14" fill="{c1}" opacity=".55"/>',
    "boat":     '<path d="M52 16 L52 62 L20 62Z" fill="#fff" stroke="{c1}" stroke-width="4"/><path d="M58 28 L58 62 L86 62Z" fill="{c2}" stroke="{c1}" stroke-width="4"/><path d="M10 68 h80 l-12 18 h-56Z" fill="{c1}"/>',
    "house":    '<path d="M50 16 L88 48 H12Z" fill="{c1}"/><rect x="22" y="48" width="56" height="40" fill="#fff" stroke="{c1}" stroke-width="4"/><rect x="42" y="60" width="16" height="28" fill="{c2}"/>',
    "star":     '<path d="M50 6 L60 36 L92 42 L60 50 L50 82 L40 50 L8 42 L40 36Z" fill="{c1}"/>',
    "heart":    '<path d="M50 88 C14 60 6 42 6 28 C6 14 16 6 27 6 C38 6 46 12 50 20 C54 12 62 6 73 6 C84 6 94 14 94 28 C94 42 86 60 50 88Z" fill="{c1}"/>',
    "leaf":     '<path d="M50 92 C50 60 20 52 14 18 C48 14 78 34 86 70 C70 88 56 92 50 92Z" fill="{c1}" opacity=".85"/><path d="M50 92 C46 60 34 40 20 22" stroke="#fff" stroke-width="3" fill="none" opacity=".6"/>',
    "moon":     '<path d="M70 14 A38 38 0 1 0 84 70 A30 30 0 1 1 70 14Z" fill="{c1}"/>',
    "fish":     '<path d="M12 50 C30 24 62 24 78 50 C62 76 30 76 12 50Z" fill="{c1}"/><path d="M78 50 L94 32 L94 68Z" fill="{c2}"/><circle cx="30" cy="44" r="5" fill="#fff"/>',
    "cup":      '<path d="M24 30 h44 v30 a22 22 0 0 1 -44 0Z" fill="{c1}"/><path d="M68 36 a12 12 0 0 1 0 22" stroke="{c1}" stroke-width="6" fill="none"/><rect x="16" y="76" width="60" height="8" rx="4" fill="{c2}"/>',
}

# --------------------------------------------------------------------------
# 撕纸 clip-path（上下毛边 / 左右毛边 / 四边毛边）
# --------------------------------------------------------------------------
RIP_Y = ("polygon(1% 7%,4% 1%,13% 4%,24% 0,36% 3%,48% 0.5%,61% 4%,73% 1%,84% 3.5%,95% 0,99% 5%,"
         "100% 21%,98.5% 37%,100% 53%,99% 69%,100% 84%,98% 96%,91% 100%,79% 97%,67% 100%,54% 97%,"
         "42% 100%,29% 97%,17% 100%,6% 98%,1% 94%,0 80%,1.5% 64%,0 48%,1% 32%,0 18%)")
RIP_B = ("polygon(0 9%,5% 2%,15% 5%,27% 1%,39% 4%,52% 0.5%,64% 4%,76% 1%,88% 4%,97% 1%,100% 7%,"
         "99% 23%,100% 39%,98.5% 55%,100% 71%,99% 87%,100% 95%,93% 100%,81% 96%,69% 100%,56% 96%,"
         "44% 100%,31% 96%,19% 100%,8% 97%,2% 99%,0 92%,1% 76%,0 60%,1.5% 44%,0 28%,1% 14%)")
RIP_H = ("polygon(0 6%,4% 1%,9% 7%,14% 2%,19% 8%,24% 1%,29% 7%,34% 2%,39% 8%,44% 1%,49% 7%,54% 2%,"
         "59% 8%,64% 1%,69% 7%,74% 2%,79% 8%,84% 1%,89% 7%,94% 2%,100% 6%,99% 30%,100% 55%,99% 80%,"
         "100% 94%,94% 99%,89% 93%,84% 100%,79% 94%,74% 99%,69% 93%,64% 100%,59% 93%,54% 99%,49% 93%,"
         "44% 100%,39% 93%,34% 99%,29% 93%,24% 100%,19% 93%,14% 99%,9% 93%,4% 100%,0 94%,1% 70%,0 45%,1% 20%)")
RIP_ALL = ("polygon(2% 4%,7% 1%,13% 5%,19% 0,25% 4%,31% 1%,37% 5%,43% 0,49% 4%,55% 1%,61% 5%,67% 0,"
           "73% 4%,79% 1%,85% 5%,91% 0,96% 3%,99% 8%,98% 20%,100% 34%,98% 48%,100% 62%,98% 76%,99% 90%,"
           "96% 97%,91% 100%,85% 96%,79% 99%,73% 95%,67% 100%,61% 96%,55% 99%,49% 95%,43% 100%,37% 96%,"
           "31% 99%,25% 95%,19% 100%,13% 96%,7% 99%,2% 95%,1% 84%,0 70%,2% 56%,0 42%,2% 28%,1% 14%)")


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def fsize(text, maxw, base, ls=6, pad=48):
    """按可用宽度自适应字号，保证不溢出。"""
    n = max(1, len(text or ""))
    fit = int((maxw - pad) / n) - ls
    return max(38, min(base, fit))


# --------------------------------------------------------------------------
# Ctx：一次封面生成的全部上下文 + 部件渲染方法
# --------------------------------------------------------------------------
class Ctx(object):
    def __init__(self, a, comps):
        self.a = a
        self.comps = comps
        pal = PALETTES.get(a.palette, PALETTES["sun"])
        self.c1, self.c2, self.t1, self.t2 = pal[0], pal[1], pal[2], pal[3]
        self.paper, self.paper_tex = pal[4], pal[5]
        if a.c1:
            self.c1 = a.c1
        if a.c2:
            self.c2 = a.c2
        self.font = FONTS.get(a.font, FONTS["xingkai"])
        self.items = [x.strip() for x in (a.list or "").split(",") if x.strip()]
        self.syms = [s.strip() for s in (a.symbols or "sun,cloud,wave").split(",") if s.strip()]
        self.syms = [s for s in self.syms if s in SYMBOLS] or ["sun", "cloud", "wave"]
        money = ("¥{:,}".format(a.budget)) if a.budget else ""
        nl = "%s 天 %s 晚 · %s 人" % (a.days or "?", a.nights or "?", a.people or "?")
        self.num_plain = nl
        self.money = money
        self.num_html = nl + (('<u>%s / 人</u>' % money) if money else "")
        self.note_txt = "" if a.no_note else "示例数据 · 实际以行程核算为准"
        self._cache = {}

    # ---- 基础 ----
    def img(self, i):
        if i < len(self.comps):
            p = self.comps[i]
            if p not in self._cache:
                with open(p, "rb") as f:
                    self._cache[p] = "data:image/webp;base64," + base64.b64encode(f.read()).decode()
            return self._cache[p]
        return None

    def sym_svg(self, i, w):
        s = self.syms[i % len(self.syms)]
        body = SYMBOLS[s].format(c1=self.c1, c2=self.c2)
        return ('<svg viewBox="0 0 100 100" style="width:%dpx;height:%dpx;flex:0 0 auto">%s</svg>'
                % (w, w, body))

    # ---- 主体（照片组件 / 符号回退）----
    def subject(self, i, x, y, w, rot=0, frame="auto", h=None, cap=None, z=5):
        src = self.img(i)
        has = src is not None
        if frame == "auto":
            frame = "cut" if has else "pola"
        tr = "transform:rotate(%sdeg);" % rot
        if frame == "cut":
            if not has:
                return self.subject(i, x, y, w, rot, "pola", h, cap, z)
            return ('<img class="cp" style="left:%dpx;top:%dpx;width:%dpx;%sz-index:%d" src="%s" alt="">'
                    % (x, y, w, tr, z, src))
        if frame == "pola":
            hh = h or int(w * 0.84)
            inner = ('<img src="%s" alt="" style="width:100%%;display:block">' % src) if has else (
                '<div class="pola-in">%s<div class="pola-city hand">%s</div></div>'
                % (self.sym_svg(i, int(w * 0.52)), esc(self.a.cityname or self.a.city)))
            capp = cap if cap is not None else (
                ("%s · %s" % (esc(self.a.cityen or self.a.city.upper()), esc(self.a.postmark or "")))
                if i == 0 else "")
            return ('<div class="pola" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;%sz-index:%d">%s'
                    '<div class="pola-cap">%s</div></div>' % (x, y, w, hh, tr, z, inner, capp))
        if frame == "stamp":
            hh = h or int(w * 1.12)
            inner = ('<img src="%s" alt="" style="width:100%%;height:100%%;object-fit:cover;display:block">' % src) \
                if has else ('<div class="pola-in" style="height:100%%">%s</div>' % self.sym_svg(i, int(w * 0.6)))
            return ('<div class="stamp" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;%sz-index:%d">'
                    '<div class="stamp-in">%s</div></div>' % (x, y, w, hh, tr, z, inner))
        if frame == "circle":
            d = w
            inner = ('<img src="%s" alt="" style="width:100%%;height:100%%;object-fit:cover;display:block">' % src) \
                if has else ('<div class="pola-in" style="height:100%%;border-radius:50%%">%s</div>'
                             % self.sym_svg(i, int(d * 0.56)))
            return ('<div class="cir" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;%sz-index:%d">%s</div>'
                    % (x, y, d, d, tr, z, inner))
        if frame == "film":
            hh = h or int(w * 0.8)
            inner = ('<img src="%s" alt="" style="width:100%%;height:100%%;object-fit:cover;display:block">' % src) \
                if has else ('<div class="pola-in" style="height:100%%">%s</div>' % self.sym_svg(i, int(w * 0.5)))
            return ('<div class="filmcell" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;%sz-index:%d">%s</div>'
                    % (x, y, w, hh, tr, z, inner))
        return ""

    # ---- 标题 ----
    def torn(self, x, y, w, rot, which=1, base=132, h=152, text=None, fill=None, ink=None):
        txt = text if text is not None else (self.a.title if which == 1 else self.a.title2)
        if not txt:
            return ""
        ls = 6 if which == 1 else 4
        size = fsize(txt, w, base, ls=ls)
        cls = "tt1" if which == 1 else "tt2"
        rip = "rip-y" if which == 1 else "rip-b"
        style = "left:%dpx;top:%dpx;width:%dpx;height:%dpx;transform:rotate(%sdeg)" % (x, y, w, h, rot)
        if fill:
            style += ";--rip:%s" % fill
        if ink:
            style += ";--ink:%s" % ink
        return ('<div class="tb" style="%s"><div class="rip %s"></div>'
                '<div class="tt %s hand" style="font-size:%dpx;letter-spacing:%dpx">%s</div></div>'
                % (style, rip, cls, size, ls, esc(txt)))

    def bigtype(self, x, y, w, rot, text=None, base=150, color=None, stroke="#fff", sw=10, ls=4, z=8):
        txt = text if text is not None else self.a.title
        if not txt:
            return ""
        size = fsize(txt, w, base, ls=ls, pad=20)
        st = ("left:%dpx;top:%dpx;width:%dpx;transform:rotate(%sdeg);z-index:%d;"
              "font-size:%dpx;letter-spacing:%dpx;color:%s;-webkit-text-stroke:%dpx %s"
              % (x, y, w, rot, z, size, ls, color or self.t1, sw, stroke))
        return '<div class="bt hand" style="%s">%s</div>' % (st, esc(txt))

    def vtitle(self, x, y, size=140, text=None, color=None, stroke="#fff", sw=10, z=8, maxh=None):
        txt = text if text is not None else self.a.title
        if not txt:
            return ""
        if maxh:
            size = min(size, int(maxh * 0.92 / (len(txt) * 1.12)))
        st = ("left:%dpx;top:%dpx;font-size:%dpx;color:%s;-webkit-text-stroke:%dpx %s;z-index:%d"
              % (x, y, size, color or self.c1, sw, stroke, z))
        return '<div class="vt hand" style="%s">%s</div>' % (st, esc(txt))

    # ---- 信息载体 ----
    def note(self, x, y, w=330, rot=-2.5, title=None, items=None, bg="#FFE873", ink="#3A2E14", z=10):
        its = (items if items is not None else self.items)[:5]
        li = "".join('<li><i>✓</i>%s</li>' % esc(t) for t in its)
        return ('<div class="nt hand" style="left:%dpx;top:%dpx;width:%dpx;transform:rotate(%sdeg);'
                'background:%s;color:%s;z-index:%d"><h4>%s</h4><ul>%s</ul></div>'
                % (x, y, w, rot, bg, ink, z, esc(title or self.a.list_title), li))

    def numcard(self, x, y, rot=2, z=10, w=None):
        st = "left:%dpx;top:%dpx;transform:rotate(%sdeg);z-index:%d" % (x, y, rot, z)
        if w:
            st += ";width:%dpx" % w
        return ('<div class="nc" style="%s"><b>%s</b><s>%s</s></div>' % (st, self.num_html, esc(self.note_txt)))

    def ticket(self, x, y, w, h, rot=-1.5, z=6, left="", mid="", right="", tone="#fffdf6"):
        return ('<div class="tk" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;transform:rotate(%sdeg);'
                'background:%s;z-index:%d"><div class="tk-l">%s</div><div class="tk-m">%s</div>'
                '<div class="tk-r">%s</div></div>' % (x, y, w, h, rot, tone, z, left, mid, right))

    def tag(self, x, y, text, rot=0, bg=None, ink=None, size=30, z=9, w=None):
        st = "left:%dpx;top:%dpx;transform:rotate(%sdeg);background:%s;color:%s;font-size:%dpx;z-index:%d" % (
            x, y, rot, bg or self.c1, ink or self.t1, size, z)
        if w:
            st += ";width:%dpx;text-align:center" % w
        return '<div class="tg" style="%s">%s</div>' % (st, esc(text))

    def taglist(self, x, y, items=None, w=470, gap=16, h=74, rot=0, z=9):
        its = (items if items is not None else self.items)[:5]
        out = ""
        for i, t in enumerate(its):
            bg = self.c1 if i % 2 == 0 else self.c2
            ink = self.t1 if i % 2 == 0 else self.t2
            out += ('<div class="tg" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;line-height:%dpx;'
                    'transform:rotate(%sdeg);background:%s;color:%s;z-index:%d">%s</div>'
                    % (x, y + i * (h + gap), w, h, h, rot + (i - 2) * 0.6, bg, ink, z + i, esc(t)))
        return out

    def timeline(self, x, y, h, items=None, z=8, w=520):
        its = (items if items is not None else self.items)[:5]
        n = max(1, len(its))
        step = h / n
        out = '<div class="tlv" style="left:%dpx;top:%dpx;height:%dpx;width:%dpx;z-index:%d">' % (x, y, h, w, z)
        out += '<span class="tlv-line"></span>'
        for i, t in enumerate(its):
            cy = int(i * step + step * 0.34)
            out += ('<span class="tlv-dot" style="top:%dpx;background:%s"></span>'
                    '<span class="tlv-tx hand" style="top:%dpx">%s</span>' % (cy, self.c1 if i % 2 == 0 else self.c2,
                                                                             cy - 22, esc(t)))
        return out + "</div>"

    def grid(self, x, y, w, h, cols=2, rows=3, z=7, items=None):
        its = (items if items is not None else self.items)[:cols * rows]
        # 按实际条数收行，避免清单只有 4 条却摆 6 个空格子
        if items is None and len(its) < cols * rows:
            rows = max(1, (len(its) + cols - 1) // cols)
        cw = (w - (cols - 1) * 14) / cols
        ch = (h - (rows - 1) * 14) / rows
        out = '<div class="gd" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;z-index:%d">' % (x, y, w, h, z)
        for i, t in enumerate(its):
            cx = int((i % cols) * (cw + 14))
            cy = int((i // cols) * (ch + 14))
            out += ('<div class="gd-c" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;'
                    'transform:rotate(%sdeg)"><span class="gd-n">%02d</span>'
                    '<span class="gd-t hand">%s</span></div>'
                    % (cx, cy, int(cw), int(ch), ((i * 37) % 5 - 2) * 0.7, i + 1, esc(t)))
        return out + "</div>"

    def daybar(self, x, y, w, h=86, labels=("早", "中", "晚"), z=8):
        its = self.items[:3]
        out = ""
        bw = (w - (len(labels) - 1) * 14) / len(labels)
        for i, lb in enumerate(labels):
            t = its[i] if i < len(its) else ""
            out += ('<div class="db" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;transform:rotate(%sdeg);'
                    'z-index:%d"><span class="db-k" style="background:%s">%s</span>'
                    '<span class="db-t hand">%s</span></div>'
                    % (x + i * (bw + 14), y, int(bw), h, (i - 1) * 0.8, z + i,
                       self.c1 if i % 2 == 0 else self.c2, lb, esc(t)))
        return out

    def ring(self, cx, cy, d=560, z=6, labels=None):
        its = (labels if labels is not None else self.items)[:5]
        n = max(1, len(its))
        r = d / 2.0
        import math
        out = ('<svg class="ring" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;z-index:%d" '
               'viewBox="0 0 %d %d">' % (cx - r, cy - r, d, d, z, d, d))
        sw = d * 0.085
        rr = r - sw / 2 - 6
        seg = 360.0 / n
        for i in range(n):
            a0 = -90 + i * seg + 3
            a1 = -90 + (i + 1) * seg - 3
            x0 = r + rr * math.cos(math.radians(a0))
            y0 = r + rr * math.sin(math.radians(a0))
            x1 = r + rr * math.cos(math.radians(a1))
            y1 = r + rr * math.sin(math.radians(a1))
            col = self.c1 if i % 2 == 0 else self.c2
            out += ('<path d="M%.1f %.1f A%.1f %.1f 0 0 1 %.1f %.1f" stroke="%s" stroke-width="%.1f" '
                    'fill="none" stroke-linecap="round"/>' % (x0, y0, rr, rr, x1, y1, col, sw))
            am = -90 + (i + 0.5) * seg
            tx = r + (rr - sw * 1.5) * math.cos(math.radians(am))
            ty = r + (rr - sw * 1.5) * math.sin(math.radians(am))
            out += ('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="%d" fill="#161616" '
                    'font-weight="800" class="hand">%s</text>'
                    % (tx, ty + d * 0.012, int(d * 0.05), esc(its[i][:6])))
        out += ('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="%d" fill="#161616" '
                'font-weight="900" class="hand">%s</text>'
                % (r, r + d * 0.04, int(d * 0.2), esc(self.a.days or "?")))
        out += ('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="%d" fill="#6a6050" '
                'font-weight="700">DAYS</text>' % (r, r + d * 0.13, int(d * 0.05)))
        return out + "</svg>"

    def receipt(self, x, y, w, h, rot=2, z=6):
        its = self.items[:5]
        rows = "".join('<div class="rc-r"><span>%s</span><span>%s</span></div>'
                       % (esc(t), "¥%d" % ((i * 37 + 42) % 180 + 20)) for i, t in enumerate(its))
        head = ('<div class="rc-h hand">%s</div><div class="rc-s">%s</div>'
                % (esc(self.a.cityname or self.a.city), esc(self.a.postmark or "")))
        tot = ('<div class="rc-t"><span>合计 / 人</span><span>%s</span></div>'
               % (self.money or "—"))
        return ('<div class="rc" style="left:%dpx;top:%dpx;width:%dpx;min-height:%dpx;transform:rotate(%sdeg);'
                'z-index:%d">%s%s%s</div>' % (x, y, w, h, rot, z, head, rows, tot))

    def passport(self, x, y, w, h, rot=-2, z=4, inner=""):
        return ('<div class="pp" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;transform:rotate(%sdeg);'
                'z-index:%d">%s</div>' % (x, y, w, h, rot, z, inner))

    def luggage(self, x, y, w, h, rot=-3, z=5, inner=""):
        return ('<div class="lg" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;transform:rotate(%sdeg);'
                'z-index:%d"><span class="lg-hole"></span>%s</div>' % (x, y, w, h, rot, z, inner))

    # ---- 装饰 ----
    def tape(self, x, y, w=210, h=42, rot=-7, kind=1, color=None, z=9):
        return ('<div class="tape tp%d" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;'
                'transform:rotate(%sdeg);background:%s;z-index:%d"></div>'
                % (kind, x, y, w, h, rot, color or "rgba(176,203,190,.72)", z))

    def postmark(self, x, y, rot=-14, z=6, city=None, date=None):
        return ('<svg class="pm" style="left:%dpx;top:%dpx;transform:rotate(%sdeg);z-index:%d" '
                'viewBox="0 0 112 112" fill="none">'
                '<circle cx="56" cy="56" r="52" stroke="#8B3A2E" stroke-width="3.2"/>'
                '<circle cx="56" cy="56" r="43" stroke="#8B3A2E" stroke-width="1.6"/>'
                '<text x="56" y="50" text-anchor="middle" font-size="15" fill="#8B3A2E" font-weight="700">%s</text>'
                '<text x="56" y="70" text-anchor="middle" font-size="12" fill="#8B3A2E">%s</text></svg>'
                % (x, y, rot, z, esc(city or self.a.cityen or self.a.city.upper()),
                   esc(date or self.a.postmark or "")))

    def bubble(self, x, y, rot=-4, z=9, bg=None, ink=None):
        if not self.a.hook:
            return ""
        return ('<div class="bb hand" style="left:%dpx;top:%dpx;transform:rotate(%sdeg);background:%s;'
                'color:%s;z-index:%d">%s</div>'
                % (x, y, rot, bg or self.c2, ink or self.t2, z, esc(self.a.hook)))

    def star(self, x, y, s=42, col=None, z=9):
        return ('<svg class="st" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;z-index:%d" viewBox="0 0 44 44">'
                '<path d="M22 2 L26.5 16 L41 20.5 L26.5 25 L22 39 L17.5 25 L3 20.5 L17.5 16Z" fill="%s"/></svg>'
                % (x, y, s, s, z, col or "#FFB627"))

    def dash(self, x, y, w=100, h=130, d=None, z=4, col="#8A7A5E"):
        path = d or "M6 6 q24 36 28 68 q4 30 56 50"
        return ('<svg class="dsh" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;z-index:%d" '
                'viewBox="0 0 100 130" fill="none"><path d="%s" stroke="%s" stroke-width="3" '
                'stroke-dasharray="8 10" stroke-linecap="round" opacity=".6"/></svg>' % (x, y, w, h, z, path, col))

    def enword(self, x, y, size=52, rot=-5, z=9):
        return ('<div class="en hand" style="left:%dpx;top:%dpx;font-size:%dpx;transform:rotate(%sdeg);'
                'z-index:%d">%s</div>' % (x, y, size, rot, z, esc(self.a.cityen or self.a.city.upper())))

    def block(self, x, y, w, h, col, rot=0, z=1, rip="all", op=1.0):
        return ('<div class="blk" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;background:%s;'
                'transform:rotate(%sdeg);z-index:%d;opacity:%s;clip-path:%s"></div>'
                % (x, y, w, h, col, rot, z, op, {"all": RIP_ALL, "y": RIP_Y, "b": RIP_B, "h": RIP_H}[rip]))


# --------------------------------------------------------------------------
# 30 套布局
# --------------------------------------------------------------------------
def L01(c):
    """顶部撕纸标题 + 居中主体 + 底部便签｜最稳的入门结构"""
    o = c.tape(40, 22, kind=1) + c.tape(196, 296, 140, 34, -6, 2)
    o += c.torn(20, 28, 636, -3, 1, 132) + c.torn(38, 164, 660, 2.2, 2, 108)
    o += c.postmark(36, 516)
    o += c.subject(0, 196, 298, 492, -3)
    o += c.subject(1, 6, 662, 262, -4, z=6)
    o += c.subject(2, 636, 618, 262, 4, z=6)
    o += c.subject(3, 522, 780, 186, -7, z=7)
    o += c.bubble(28, 340) + c.enword(560, 352)
    o += c.star(744, 318) + c.star(352, 952, 32, c.c1) + c.dash(350, 640)
    o += c.note(18, 912) + c.numcard(590, 1012)
    return o


def L02(c):
    """主体在上 + 标题压下半部｜主体很出彩的城市"""
    o = c.tape(40, 36, kind=1) + c.tape(196, 44, 140, 34, -6, 2)
    o += c.subject(0, 166, 44, 460, -2)
    o += c.subject(1, 8, 410, 248, -5, z=6)
    o += c.subject(2, 644, 370, 248, 5, z=6)
    o += c.subject(3, 520, 520, 176, -6, z=7)
    o += c.bubble(30, 96) + c.postmark(40, 250) + c.enword(650, 176)
    o += c.torn(22, 650, 620, -2, 1, 126) + c.torn(38, 786, 644, 2, 2, 104)
    o += c.star(744, 600) + c.star(352, 940, 32, c.c1) + c.dash(350, 600)
    o += c.note(18, 948) + c.numcard(590, 980)
    return o


def L03(c):
    """主体居中偏上 + 标题居中大字｜标题很有梗的城市"""
    o = c.tape(40, 28, kind=1) + c.tape(250, 36, 140, 34, -6, 2)
    o += c.subject(0, 250, 36, 400, -1.4)
    o += c.subject(1, 22, 110, 214, -6, z=6)
    o += c.subject(2, 664, 96, 214, 6, z=6)
    o += c.subject(3, 40, 372, 170, 5, z=7)
    o += c.bubble(668, 206) + c.postmark(690, 372) + c.enword(22, 300, 44)
    o += c.torn(52, 536, 796, -1.4, 1, 128) + c.torn(88, 684, 724, 1.4, 2, 106)
    o += c.star(744, 500) + c.star(352, 850, 32, c.c1) + c.dash(350, 880)
    o += c.note(18, 880) + c.numcard(590, 960)
    return o


def L04(c):
    """左侧竖排大标题 + 右侧主体｜标题字少、想强调城市名"""
    o = c.tape(300, 40, kind=1) + c.tape(680, 560, 140, 34, -6, 2)
    o += c.vtitle(44, 52, 148)
    o += c.subject(0, 330, 60, 520, 2)
    o += c.subject(1, 730, 690, 150, 6, z=6)
    o += c.subject(2, 600, 880, 130, -5, z=6)
    o += c.torn(250, 610, 600, -2, 2, 92)
    o += c.note(40, 790, 340, -3)
    o += c.bubble(400, 930)
    o += c.postmark(760, 830)
    o += c.numcard(420, 1010)
    o += c.star(840, 40) + c.star(250, 560, 32, c.c1)
    return o


def L05(c):
    """双撕纸错位 + 主体压缝｜动感强、适合年轻向"""
    o = c.tape(60, 20, kind=1) + c.tape(520, 130, 140, 34, 5, 2)
    o += c.torn(30, 36, 560, -4, 1, 128) + c.torn(300, 150, 560, 3, 2, 104)
    o += c.subject(0, 180, 300, 540, 1.5)
    o += c.subject(1, 40, 380, 210, -6, z=6)
    o += c.subject(2, 680, 330, 190, 7, z=6)
    o += c.subject(3, 640, 700, 180, -4, z=7)
    o += c.postmark(420, 900)
    o += c.note(36, 880, 340, -2.5)
    o += c.numcard(430, 1060)
    o += c.star(820, 280) + c.star(120, 840, 32, c.c1)
    return o


def L06(c):
    """单张大拍立得 + 侧竖标题｜照片质感好、想留白"""
    o = c.tape(200, 40, kind=1) + c.tape(620, 600, 140, 34, -6, 2)
    o += c.subject(0, 50, 60, 560, -2.5, "pola", 600)
    o += c.vtitle(650, 80, 120)
    o += c.subject(1, 640, 620, 220, 5, z=6)
    o += c.torn(50, 700, 560, -2, 2, 96)
    o += c.bubble(430, 830)
    o += c.note(40, 880, 360, -3)
    o += c.postmark(700, 880)
    o += c.numcard(450, 1040)
    o += c.star(820, 560) + c.dash(560, 640, 90, 120)
    return o


def L07(c):
    """拍立得三连错落｜多张素材、节奏感强"""
    o = c.tape(60, 16, kind=1) + c.tape(560, 150, 140, 34, 6, 2)
    o += c.torn(30, 30, 520, -3, 1, 118) + c.torn(330, 140, 520, 2.5, 2, 92)
    o += c.subject(0, 40, 280, 430, -4, "pola", 460)
    o += c.subject(1, 450, 330, 400, 5, "pola", 420)
    o += c.subject(2, 200, 720, 420, 2, "pola", 400)
    o += c.note(620, 790, 250, -3)
    o += c.numcard(340, 1080)
    o += c.postmark(700, 40)
    o += c.bubble(40, 560)
    o += c.star(820, 760)
    return o


def L08(c):
    """拍立得墙 2×2 + 顶部标题｜素材多、想做成照片墙"""
    o = c.tape(60, 14, kind=1) + c.tape(700, 160, 140, 34, 5, 2)
    o += c.torn(40, 30, 820, -1.5, 1, 120) + c.torn(120, 150, 660, 1.5, 2, 88)
    o += c.subject(0, 40, 290, 390, -3, "pola", 330)
    o += c.subject(1, 470, 300, 390, 3, "pola", 330)
    o += c.subject(2, 50, 640, 390, 2.5, "pola", 330)
    o += c.subject(3, 460, 650, 390, -2.5, "pola", 330)
    o += c.note(40, 1000, 380, -2)
    o += c.numcard(470, 1050)
    o += c.postmark(760, 960)
    return o


def L09(c):
    """主体 + 底部票根条｜信息型、想强调行程数字"""
    o = c.tape(40, 20, kind=1) + c.tape(560, 150, 140, 34, 4, 2)
    o += c.torn(40, 34, 600, -3, 1, 124) + c.torn(260, 156, 600, 2, 2, 96)
    o += c.subject(0, 150, 300, 600, 1)
    o += c.subject(1, 40, 420, 200, -6, z=6)
    o += c.subject(2, 700, 380, 180, 6, z=6)
    o += c.ticket(40, 930, 560, 150, -1.5, 6,
                  left='<b class="hand tk-city">%s</b><i>%s</i>' % (esc(c.a.cityname or c.a.city), esc(c.a.cityen or "")),
                  mid='<span class="tk-dash"></span>',
                  right='<em>%s</em><u>%s</u>' % (c.num_plain, c.money or ""))
    o += c.note(620, 880, 250, 3)
    o += c.postmark(730, 820)
    o += c.star(820, 300) + c.dash(340, 820, 90, 120)
    return o


def L10(c):
    """圆形相框主体 + 撕纸标题｜柔和、适合慢节奏城市"""
    o = c.tape(200, 110, kind=1) + c.tape(620, 130, 140, 34, -6, 2)
    o += c.subject(0, 170, 130, 560, 0, "circle")
    o += c.subject(1, 40, 180, 180, -8, z=6)
    o += c.subject(2, 690, 200, 180, 8, z=6)
    o += c.torn(60, 720, 780, -2.5, 1, 126) + c.torn(140, 860, 620, 2, 2, 96)
    o += c.note(36, 1000, 330, -2)
    o += c.numcard(400, 1040)
    o += c.postmark(730, 1000)
    o += c.star(120, 700) + c.star(780, 690, 32, c.c1)
    return o


def L11(c):
    """登机牌主视觉 + 大留白｜克制高级感、商务/高端出行"""
    o = c.tape(90, 60, kind=1)
    o += c.bigtype(60, 90, 780, -2, c.a.title, 150, c.c1, "#fff", 12)
    o += c.bigtype(64, 260, 700, 1, c.a.title2, 62, "#161616", "#fff", 8, 3)
    o += c.ticket(60, 380, 780, 420, -1.2, 6,
                  left='<b class="hand tk-city">%s</b><i>%s</i><span class="tk-code">%s</span>'
                       % (esc(c.a.cityname or c.a.city), esc(c.a.cityen or ""), esc(c.a.postmark or "")),
                  mid='<span class="tk-dash"></span>',
                  right='<div class="tk-photo big">%s</div><em>%s</em><u>%s</u>'
                         % (c.subject(0, 0, 0, 300, 0, "cut").replace("position:absolute", ""),
                            c.num_plain, c.money or ""))
    o += c.note(60, 850, 380, -2)
    o += c.postmark(620, 830)
    o += c.bubble(640, 870)
    o += c.dash(440, 880, 110, 130)
    return o


def L12(c):
    """票根横条堆叠｜票据物证感、行程感强"""
    o = c.tape(40, 16, kind=1)
    o += c.torn(36, 30, 560, -3, 1, 120)
    o += c.ticket(40, 230, 820, 150, -2, 6,
                  left='<div class="tk-photo">%s</div>' % c.subject(0, 0, 0, 210, 0, "cut"),
                  mid='<b class="hand tk-city">%s</b><i>%s</i>' % (esc(c.a.cityname or c.a.city), esc(c.a.cityen or "")),
                  right='<em>%s</em><u>%s</u>' % (c.num_plain, c.money or ""))
    o += c.ticket(70, 420, 760, 140, 1.5, 7,
                  left='<b class="hand">%s</b>' % esc(c.items[0] if c.items else ""),
                  mid='<span class="tk-dash"></span>',
                  right='<b class="hand">%s</b>' % esc(c.items[1] if len(c.items) > 1 else ""))
    o += c.ticket(50, 600, 780, 140, -1, 8,
                  left='<b class="hand">%s</b>' % esc(c.items[2] if len(c.items) > 2 else ""),
                  mid='<span class="tk-dash"></span>',
                  right='<b class="hand">%s</b>' % esc(c.items[3] if len(c.items) > 3 else ""))
    o += c.torn(60, 800, 620, 2, 2, 100)
    o += c.subject(1, 660, 820, 200, 6, z=7)
    o += c.numcard(60, 1010, -2)
    o += c.bubble(420, 990)
    o += c.postmark(700, 40)
    return o


def L13(c):
    """护照页 + 印章 + 竖标题｜出国/跨境、仪式感"""
    inner = ('<div class="pp-h">PASSPORT</div>'
             '<div class="pp-c hand">%s</div>'
             '<div class="pp-s">%s</div>'
             '<div class="pp-photo">%s</div>'
             % (esc(c.a.cityname or c.a.city), esc(c.a.cityen or ""),
                c.subject(0, 0, 0, 380, 0, "cut")))
    o = c.passport(60, 60, 520, 720, -2, 4, inner)
    o += c.postmark(64, 640, -18, 6) + c.postmark(440, 76, 12, 6)
    o += c.tape(70, 44, kind=1)
    o += c.vtitle(620, 80, 130)
    o += c.note(570, 640, 290, 3)
    o += c.torn(40, 820, 620, -2, 2, 96)
    o += c.subject(1, 640, 820, 200, 5, z=7)
    o += c.numcard(60, 1010)
    return o


def L14(c):
    """行李牌吊牌｜物件感、适合单目的地深度游"""
    inner = ('<div class="lg-photo">%s</div>'
             '<div class="lg-c hand">%s</div>'
             '<div class="lg-n">%s</div>'
             % (c.subject(0, 0, 0, 400, 0, "cut"),
                esc(c.a.cityname or c.a.city), c.num_plain))
    o = c.luggage(80, 60, 560, 640, -3, 5, inner)
    o += c.tape(180, 40, kind=1)
    o += c.vtitle(680, 90, 120)
    o += c.torn(60, 740, 640, 2, 2, 100)
    o += c.note(40, 910, 360, -2.5)
    o += c.subject(1, 660, 760, 200, 6, z=6)
    o += c.numcard(420, 1040)
    o += c.postmark(700, 1000)
    return o


def L15(c):
    """小票居中 + 两侧组件｜消费感、适合美食/购物型城市"""
    o = c.tape(60, 20, kind=1) + c.tape(620, 300, 140, 34, 5, 2)
    o += c.torn(30, 36, 560, -3, 1, 120) + c.torn(250, 150, 600, 2, 2, 96)
    o += c.receipt(300, 320, 360, 0, 2, 5)
    o += c.subject(0, 30, 340, 240, -6, z=6)
    o += c.subject(1, 680, 300, 190, 6, z=6)
    o += c.subject(2, 40, 640, 220, 4, z=6)
    o += c.postmark(690, 560)
    o += c.dash(560, 700, 110, 130)
    o += c.numcard(60, 1000)
    o += c.bubble(420, 960)
    o += c.star(820, 520) + c.star(280, 900, 32, c.c1)
    return o


def L16(c):
    """满版色块压大字｜大字报式、标题本身是内容"""
    o = c.block(-30, -30, 960, 1260, c.c1, 0, 1, "all")
    o += c.tape(90, 60, kind=1)
    o += c.bigtype(50, 110, 800, -2, c.a.title, 210, "#FFFFFF", "#161616", 14, 6)
    o += c.bigtype(56, 420, 760, 1.5, c.a.title2, 88, "#FFFFFF", "#161616", 9, 4)
    o += c.subject(0, 180, 580, 540, -2)
    o += c.postmark(740, 560)
    o += c.note(40, 980, 360, -2)
    o += c.numcard(430, 1050)
    o += c.star(100, 520) + c.star(790, 500, 34, "#fff")
    return o


def L17(c):
    """杂志分栏：主图块 / 标题块 / 标签块｜设计感最强"""
    o = c.block(40, 40, 820, 520, c.c1, -1, 1, "all")
    o += c.subject(0, 160, 70, 520, 1.5)
    o += c.block(40, 580, 520, 220, c.c2, 1, 2, "all")
    o += c.torn(60, 610, 480, -1, 1, 116, 160)
    o += c.block(580, 580, 280, 320, "#fffdf6", -1.5, 2, "all")
    o += c.vtitle(640, 596, 74, c.a.title2, "#161616", "#fff", 6, 8, maxh=292)
    o += c.tape(60, 28, kind=1) + c.tape(560, 566, 140, 34, 4, 2)
    o += c.note(40, 830, 400, -2)
    o += c.numcard(480, 990, 2, 10, 340)
    o += c.postmark(740, 930)
    o += c.star(820, 300) + c.dash(400, 840, 100, 120)
    return o


def L18(c):
    """左字右图竖切｜左 40% 文字区 + 右 60% 图片区"""
    o = c.block(-20, -20, 400, 1240, c.c2, 0, 1, "y")
    o += c.vtitle(60, 100, 150, c.a.title, "#161616", "#fff", 10)
    o += c.torn(30, 760, 320, -2, 2, 62, 110, c.a.title2, c.c1, "#fff")
    o += c.note(30, 890, 320, -2, bg="#fffdf6", ink="#2b2b2b")
    o += c.subject(0, 420, 80, 440, 2)
    o += c.subject(1, 640, 560, 220, -5, z=6)
    o += c.bubble(430, 880)
    o += c.numcard(420, 1040)
    o += c.postmark(740, 900)
    o += c.tape(430, 50, kind=1)
    return o


def L19(c):
    """巨大数字强调｜天数是视觉第一落点"""
    o = c.tape(60, 40, kind=1)
    o += ('<div class="bignum hand" style="left:50px;top:56px;z-index:8">%s<span>天</span></div>'
          % esc(c.a.days or "?"))
    o += c.bigtype(300, 120, 560, -2, c.a.title, 110, c.c1, "#fff", 10)
    o += c.bigtype(304, 270, 520, 1.5, c.a.title2, 70, "#161616", "#fff", 8, 3)
    o += c.subject(0, 120, 520, 560, -2)
    o += c.subject(1, 680, 300, 180, 6, z=6)
    o += c.postmark(730, 120)
    o += c.note(40, 960, 360, -2)
    o += c.numcard(440, 1040)
    o += c.dash(60, 460, 100, 120)
    return o


def L20(c):
    """标签堆叠｜清单本身就是视觉主体"""
    o = c.tape(40, 20, kind=1)
    o += c.torn(40, 36, 520, -3, 1, 110)
    o += c.taglist(60, 230, w=480, gap=18, h=80)
    o += c.subject(0, 590, 260, 270, 4)
    o += c.torn(40, 760, 640, 2, 2, 100)
    o += c.numcard(60, 960)
    o += c.subject(1, 690, 720, 180, -6, z=6)
    o += c.postmark(700, 940)
    o += c.bubble(400, 1010)
    o += c.star(820, 200)
    return o


def L21(c):
    """竖向时间轴｜行程感最强、一日多站"""
    o = c.tape(50, 18, kind=1)
    o += c.torn(36, 30, 600, -3, 1, 118)
    o += c.timeline(60, 220, 620, w=520)
    o += c.subject(0, 600, 260, 260, 4)
    o += c.postmark(680, 600)
    o += c.torn(40, 880, 600, 2, 2, 96)
    o += c.numcard(60, 1040)
    o += c.subject(1, 640, 780, 200, -5, z=6)
    o += c.star(820, 200)
    return o


def L22(c):
    """路线地图三站虚线串联｜左上→中央→右下天然阅读顺序"""
    o = c.tape(50, 16, kind=1)
    o += c.torn(40, 30, 620, -3, 1, 120)
    o += c.subject(0, 50, 200, 280, -4)
    o += c.subject(1, 560, 420, 260, 4)
    o += c.subject(2, 90, 640, 280, 3)
    o += ('<svg class="dsh" style="left:0;top:0;width:900px;height:1200px;z-index:3" viewBox="0 0 900 1200" '
          'fill="none"><path d="M330 340 C 470 380, 520 440, 600 500 S 520 700, 380 760" stroke="%s" '
          'stroke-width="5" stroke-dasharray="14 14" stroke-linecap="round" opacity=".7"/></svg>' % c.c1)
    o += c.tag(60, 500, c.items[0] if c.items else "", -3, c.c1, c.t1, 26)
    o += c.tag(600, 700, c.items[1] if len(c.items) > 1 else "", 3, c.c2, c.t2, 26)
    o += c.tag(120, 940, c.items[2] if len(c.items) > 2 else "", -2, c.c1, c.t1, 26)
    o += c.torn(300, 900, 560, 2, 2, 96)
    o += c.numcard(60, 1040)
    o += c.postmark(720, 60)
    return o


def L23(c):
    """横向日程条 早/中/晚｜单日节奏、一眼看完"""
    o = c.tape(50, 18, kind=1)
    o += c.torn(36, 34, 620, -3, 1, 122)
    o += c.subject(0, 140, 220, 620, 1)
    o += c.postmark(720, 200)
    o += c.daybar(50, 640, 800, 86)
    o += c.daybar(50, 740, 800, 86, ("玩", "逛", "吃"))
    o += c.daybar(50, 840, 800, 86, ("住", "行", "买"))
    o += c.torn(60, 960, 560, -2, 2, 92)
    o += c.numcard(560, 1000)
    o += c.star(820, 600) + c.dash(360, 420, 100, 120)
    return o


def L24(c):
    """网格日程 2×3｜信息密度最高、适合攻略型"""
    o = c.tape(50, 16, kind=1)
    o += c.torn(40, 30, 600, -3, 1, 118)
    o += c.grid(50, 220, 800, 560, 2, 3)
    o += c.postmark(700, 40)
    o += c.torn(60, 820, 620, 2, 2, 96)
    o += c.numcard(60, 1000)
    o += c.subject(0, 680, 830, 190, 6, z=6)
    o += c.bubble(420, 990)
    return o


def L25(c):
    """环形日程｜把天数做成视觉锚点"""
    o = c.tape(200, 110, kind=1)
    o += c.ring(450, 420, 560)
    o += c.subject(0, 40, 120, 200, -8)
    o += c.subject(1, 670, 150, 200, 8)
    o += c.torn(60, 760, 780, -2.5, 1, 122) + c.torn(160, 900, 580, 2, 2, 92)
    o += c.numcard(60, 1030)
    o += c.postmark(680, 1000)
    return o


def L26(c):
    """满版小格拼贴｜最多元素、靠同色调控场"""
    o = c.subject(0, 40, 40, 520, -2)
    o += c.note(580, 40, 280, 2)
    o += c.subject(1, 580, 280, 280, -3, z=6)
    o += c.torn(40, 470, 640, -2, 1, 116)
    o += c.postmark(700, 470)
    o += c.ticket(40, 650, 420, 130, 2, 6,
                  left='<b class="hand">%s</b>' % esc(c.items[0] if c.items else ""),
                  mid='<span class="tk-dash"></span>',
                  right='<em>%s</em>' % c.num_plain)
    o += c.subject(2, 490, 660, 200, -5, z=6)
    o += c.taglist(720, 640, items=c.items[1:4], w=150, gap=12, h=56, rot=2)
    o += c.torn(40, 820, 600, 2, 2, 96)
    o += c.numcard(40, 1010)
    o += c.subject(3, 680, 880, 180, 6, z=7)
    o += c.bubble(420, 980)
    o += c.tape(60, 24, kind=1) + c.tape(560, 600, 140, 34, 5, 2)
    return o


def L27(c):
    """斜角分割｜流行感强、书写量少"""
    o = ('<div class="blk" style="left:-40px;top:-40px;width:980px;height:700px;background:%s;'
         'transform:rotate(-9deg);z-index:1;clip-path:%s"></div>' % (c.c1, RIP_ALL))
    o += ('<div class="blk" style="left:-40px;top:640px;width:980px;height:640px;background:%s;'
          'transform:rotate(5deg);z-index:1;clip-path:%s"></div>' % (c.c2, RIP_ALL))
    o += c.bigtype(50, 90, 800, -6, c.a.title, 140, "#FFFFFF", "#161616", 12, 5)
    o += c.bigtype(60, 300, 700, -4, c.a.title2, 76, "#FFFFFF", "#161616", 8, 4)
    o += c.subject(0, 180, 440, 540, 3)
    o += c.note(440, 800, 400, -3)
    o += c.numcard(60, 1040)
    o += c.postmark(700, 620)
    o += c.tape(240, 420, kind=1)
    o += c.star(100, 480) + c.star(790, 420, 34, "#fff")
    return o


def L28(c):
    """对角线构图｜左上→右下，活泼有动感"""
    o = c.tape(60, 40, kind=1)
    o += c.subject(0, 40, 60, 420, -4)
    o += c.note(500, 60, 320, 3)
    o += c.postmark(740, 270)
    o += c.subject(1, 500, 380, 360, 5)
    o += c.subject(2, 60, 560, 380, 3)
    o += c.dash(380, 420, 140, 200, "M6 6 q40 60 50 110 q10 50 78 70")
    o += c.torn(300, 820, 560, -3, 1, 118)
    o += c.torn(60, 960, 560, 2, 2, 92)
    o += c.numcard(640, 1010)
    o += c.star(820, 760)
    return o


def L29(c):
    """胶片条 + 右侧信息栏｜电影感、适合夜景/故事型城市"""
    o = ('<div class="film" style="left:40px;top:60px;width:280px;height:1080px;z-index:4">'
         '<span class="film-h"></span>')
    for i in range(4):
        o += '<span class="film-cell-w">%s</span>' % (
            c.subject(i, 0, 0, 236, 0, "film", 210).replace("position:absolute", ""))
    o += '<span class="film-f"></span></div>'
    o += c.torn(350, 60, 520, -3, 1, 118)
    o += c.torn(380, 220, 480, 2, 2, 92)
    o += c.note(360, 420, 480, -2)
    o += c.numcard(360, 760)
    o += c.postmark(700, 800)
    o += c.subject(0, 640, 900, 220, 6, z=6)
    o += c.bubble(360, 900)
    o += c.tape(360, 44, kind=1)
    return o


def L30(c):
    """中心聚焦 + 环绕便签｜一个主锚点，其余环绕平衡"""
    o = c.tape(60, 22, kind=1)
    o += c.torn(60, 36, 780, -2, 1, 124) + c.torn(180, 170, 540, 2, 2, 90)
    o += c.subject(0, 200, 310, 500, 0)
    o += c.note(30, 340, 220, -4)
    o += c.subject(1, 690, 330, 180, 8, z=6)
    o += c.subject(2, 680, 560, 180, -6, z=6)
    o += c.ticket(40, 860, 380, 140, -2, 6,
                  left='<b class="hand">%s</b><i>%s</i>' % (esc(c.a.cityname or c.a.city), esc(c.a.cityen or "")),
                  mid='<span class="tk-dash"></span>',
                  right='<em>%s</em>' % c.num_plain)
    o += c.bubble(440, 850)
    o += c.numcard(460, 1020)
    o += c.postmark(700, 880)
    o += c.star(100, 280) + c.star(790, 280, 34, c.c1)
    return o


LAYOUTS = {
    "L01": ("顶部撕纸标题 + 居中主体", L01, "最稳，大多数城市"),
    "L02": ("主体在上 + 标题压下", L02, "主体很出彩的城市"),
    "L03": ("主体居中 + 居中大字标题", L03, "标题很有梗的城市"),
    "L04": ("左侧竖排大标题 + 右侧主体", L04, "标题字少、强调城市名"),
    "L05": ("双撕纸错位 + 主体压缝", L05, "年轻向、动感强"),
    "L06": ("单张大拍立得 + 侧竖标题", L06, "照片质感好、想留白"),
    "L07": ("拍立得三连错落", L07, "多张素材、节奏感强"),
    "L08": ("拍立得墙 2×2", L08, "素材多、想做成照片墙"),
    "L09": ("主体 + 底部票根条", L09, "信息型、强调行程数字"),
    "L10": ("圆形相框主体 + 撕纸标题", L10, "慢节奏、柔和城市"),
    "L11": ("登机牌主视觉 + 大留白", L11, "克制高级感、高端出行"),
    "L12": ("票根横条堆叠", L12, "票据物证感、行程感强"),
    "L13": ("护照页 + 印章 + 竖标题", L13, "跨境/出国、仪式感"),
    "L14": ("行李牌吊牌", L14, "物件感、单目的地深度游"),
    "L15": ("小票长条 + 左侧标题", L15, "美食/购物型城市"),
    "L16": ("满版色块压大字", L16, "大字报式、标题即内容"),
    "L17": ("杂志分栏三色块", L17, "设计感最强"),
    "L18": ("左字右图竖切", L18, "左文右图、方正主体"),
    "L19": ("巨大数字强调", L19, "天数是视觉第一落点"),
    "L20": ("标签堆叠", L20, "清单本身是视觉主体"),
    "L21": ("竖向时间轴", L21, "行程感最强、一日多站"),
    "L22": ("路线地图三站虚线", L22, "三站式路线、天然阅读顺序"),
    "L23": ("横向日程条 早中晚", L23, "单日节奏、一眼看完"),
    "L24": ("网格日程 2×3", L24, "信息密度最高、攻略型"),
    "L25": ("环形日程", L25, "天数做成视觉锚点"),
    "L26": ("满版小格拼贴", L26, "元素最多、靠同色调控场"),
    "L27": ("斜角分割", L27, "流行感强、书写量少"),
    "L28": ("对角线构图", L28, "活泼有动感"),
    "L29": ("胶片条 + 右侧信息栏", L29, "电影感、夜景/故事型城市"),
    "L30": ("中心聚焦 + 环绕便签", L30, "一个主锚点、其余环绕"),
}

# 旧参数别名，保持向后兼容
ALIAS = {"top": "L01", "bottom": "L02", "center": "L03"}

# 布局族群：同城两次不要落在同一族
FAMILY = {
    "L01": "torn", "L02": "torn", "L03": "torn", "L04": "torn", "L05": "torn",
    "L06": "polaroid", "L07": "polaroid", "L08": "polaroid", "L10": "polaroid", "L30": "polaroid",
    "L09": "ticket", "L11": "ticket", "L12": "ticket", "L13": "ticket", "L14": "ticket", "L15": "ticket",
    "L16": "bigtype", "L17": "bigtype", "L18": "bigtype", "L19": "bigtype", "L27": "bigtype",
    "L20": "list", "L21": "list", "L22": "list", "L23": "list", "L24": "list", "L25": "list",
    "L26": "grid", "L28": "grid", "L29": "grid",
}


def render(ctx, layout):
    key = ALIAS.get(layout, layout)
    if key not in LAYOUTS:
        raise SystemExit("未知布局 %s，可用：%s" % (layout, "/".join(sorted(LAYOUTS))))
    return LAYOUTS[key][1](ctx)


# --------------------------------------------------------------------------
# 样式表
# --------------------------------------------------------------------------
CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{background:#cfc7b8}
body{display:grid;place-items:center;min-height:100vh;padding:30px;
  font-family:"Microsoft YaHei","PingFang SC",sans-serif;-webkit-font-smoothing:antialiased}
.cover{width:900px;height:1200px;position:relative;overflow:hidden;background:__PAPER__;
  background-image:
    repeating-linear-gradient(0deg,rgba(0,0,0,.028) 0 1px,transparent 1px 5px),
    radial-gradient(circle at 14% 12%,__PAPER_TEX__,transparent 40%),
    radial-gradient(circle at 86% 88%,__PAPER_TEX__,transparent 38%),
    radial-gradient(circle at 55% 48%,__PAPER_TEX__,transparent 52%);
  box-shadow:0 24px 70px rgba(60,48,32,.36)}
.hand{font-family:__FONT__}
.goto{position:absolute;right:18px;bottom:16px;z-index:30;width:72px;height:72px;border-radius:50%;
  background:#161616;color:__C2__;display:grid;place-items:center;font-size:34px;
  box-shadow:0 8px 20px rgba(22,22,22,.45)}

.blk{position:absolute;filter:drop-shadow(0 10px 16px rgba(60,45,20,.26))}

.tape{position:absolute;z-index:9;box-shadow:0 1px 3px rgba(60,48,32,.16)}
.tape::after{content:'';position:absolute;inset:0;
  background:repeating-linear-gradient(90deg,rgba(255,255,255,.26) 0 2px,transparent 2px 6px)}
.tp1{clip-path:polygon(0 8%,2% 0,24% 4%,48% 0,74% 3%,98% 0,100% 10%,99% 44%,100% 76%,98% 100%,72% 96%,46% 100%,22% 97%,2% 100%,0 88%,1% 54%,0 26%)}
.tp2{clip-path:polygon(0 0,3% 10%,26% 2%,52% 8%,76% 0,100% 8%,99% 42%,100% 78%,97% 100%,72% 94%,48% 100%,24% 92%,3% 100%,0 82%,1% 46%)}

.tb{position:absolute;z-index:8}
.rip{position:absolute;inset:0;filter:drop-shadow(0 7px 11px rgba(60,45,20,.34))}
.rip-y{background:var(--rip,__C1__);clip-path:__RIP_Y__}
.rip-b{background:var(--rip,__C2__);clip-path:__RIP_B__}
.tt{position:relative;font-weight:900;line-height:1.06;white-space:nowrap;
  -webkit-text-stroke:8px #fff;paint-order:stroke fill;padding:13px 24px 17px}
.tt1{color:__T1__;-webkit-text-stroke:9px #161616}
.tt2{color:__T2__;-webkit-text-stroke:8px #fff}

.bt{position:absolute;font-weight:900;line-height:1.08;white-space:nowrap;paint-order:stroke fill}
.vt{position:absolute;writing-mode:vertical-rl;text-orientation:upright;font-weight:900;
  line-height:1.05;letter-spacing:6px;white-space:nowrap;paint-order:stroke fill}
.bignum{position:absolute;font-size:360px;font-weight:900;color:__C1__;line-height:.9;
  -webkit-text-stroke:14px #fff;paint-order:stroke fill;letter-spacing:-8px}
.bignum span{font-size:120px;margin-left:6px;color:#161616;-webkit-text-stroke:8px #fff}

.cp{position:absolute;
  filter:drop-shadow(0 14px 18px rgba(60,45,20,.36)) drop-shadow(0 3px 4px rgba(60,45,20,.22))}
.pola{position:absolute;background:#fffdf6;padding:18px 18px 58px;
  box-shadow:0 16px 24px rgba(60,45,20,.34),0 3px 5px rgba(60,45,20,.2)}
.pola>img,.pola .pola-in{width:100%;height:100%;object-fit:cover;display:block;overflow:hidden}
.pola-in{background:__PAPER__;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;
  background-image:repeating-linear-gradient(0deg,rgba(120,95,60,.04) 0 1px,transparent 1px 6px)}
.pola-city{font-size:46px;font-weight:900;color:__C1__;letter-spacing:8px;line-height:1.1}
.pola-cap{position:absolute;left:0;right:0;bottom:18px;text-align:center;
  font-family:"KaiTi","STKaiti",serif;font-size:23px;color:#6a6050;letter-spacing:4px}
.stamp{position:absolute;background:#fffdf6;padding:14px;
  box-shadow:0 12px 20px rgba(60,45,20,.3);
  -webkit-mask:radial-gradient(circle at 0 10px,transparent 6px,#000 6.5px) 0 0/100% 20px repeat-y,
               radial-gradient(circle at 100% 10px,transparent 6px,#000 6.5px) 0 0/100% 20px repeat-y;
  -webkit-mask-composite:source-in}
.stamp-in{width:100%;height:100%;overflow:hidden}
.cir{position:absolute;border-radius:50%;overflow:hidden;background:#fffdf6;padding:12px;
  box-shadow:0 16px 26px rgba(60,45,20,.34),0 3px 5px rgba(60,45,20,.2)}
.cir>img,.cir>.pola-in{border-radius:50%}
.film{position:absolute;background:#161616;padding:0 22px;display:flex;flex-direction:column;
  justify-content:space-between;box-shadow:0 16px 26px rgba(0,0,0,.4)}
.film::before{content:'';position:absolute;left:8px;top:0;bottom:0;width:10px;
  background:repeating-linear-gradient(180deg,__PAPER__ 0 14px,transparent 14px 30px)}
.film::after{content:'';position:absolute;right:8px;top:0;bottom:0;width:10px;
  background:repeating-linear-gradient(180deg,__PAPER__ 0 14px,transparent 14px 30px)}
.film-cell-w{position:relative;width:236px;height:210px;overflow:hidden;background:#2a2a2a}
.filmcell{position:relative;overflow:hidden;background:#2a2a2a}

.tk{position:absolute;display:flex;align-items:center;gap:18px;padding:0 26px;
  box-shadow:0 12px 22px rgba(60,45,20,.3),0 2px 4px rgba(60,45,20,.18)}
.tk::before,.tk::after{content:'';position:absolute;top:50%;width:28px;height:28px;margin-top:-14px;
  border-radius:50%;background:__PAPER__}
.tk::before{left:-14px}.tk::after{right:-14px}
.tk-l{flex:0 0 auto;display:flex;flex-direction:column;justify-content:center;gap:4px}
.tk-l b{font-size:28px;font-weight:900;color:#161616;letter-spacing:1px;line-height:1.2}
.tk-l b.tk-city{font-size:46px;letter-spacing:5px;line-height:1.1}
.tk-l i{font-style:normal;font-size:20px;color:#8A8272;letter-spacing:5px}
.tk-l .tk-code{font-size:16px;color:#8A8272;letter-spacing:3px}
.tk-m{flex:1 1 auto;display:grid;place-items:center;height:70%}
.tk-dash{width:0;height:100%;border-left:3px dashed rgba(60,45,20,.35)}
.tk-r{flex:0 0 auto;display:flex;flex-direction:column;align-items:flex-end;justify-content:center;gap:8px;
  padding-right:8px}
.tk-r em{font-style:normal;font-size:22px;font-weight:900;color:#161616}
.tk-r u{text-decoration:none;font-size:17px;color:#fff;background:__C1__;padding:5px 12px;
  border-radius:5px;font-weight:800;transform:rotate(-2deg)}
.tk-r b{font-size:27px;font-weight:900;color:#161616;letter-spacing:1px;line-height:1.2;text-align:right}
.tk-photo{width:200px;height:118px;flex:0 0 auto;overflow:hidden;border-radius:4px}
.tk-photo.big{width:300px;height:220px}
.tk-photo img{position:static!important;width:100%!important;height:100%!important;object-fit:cover;
  display:block;filter:none}
/* 容器内的拍立得（通用版回退）必须回到文档流，否则会掉出容器 */
.pp-photo,.lg-photo,.tk-photo,.film-cell-w{position:relative}
.pp-photo .pola,.lg-photo .pola,.tk-photo .pola,.film-cell-w .pola{
  position:static!important;width:100%!important;height:100%!important;padding:8px;
  box-shadow:none;transform:none!important;display:block}
.pp-photo .pola-cap,.lg-photo .pola-cap,.tk-photo .pola-cap,.film-cell-w .pola-cap{display:none}
.pp-photo .pola-in,.lg-photo .pola-in,.tk-photo .pola-in,.film-cell-w .pola-in{height:100%}

.nt{position:absolute;padding:18px 20px 16px;box-shadow:0 12px 26px rgba(90,70,20,.34)}
.nt h4{font-size:21px;color:#7A5A12;margin-bottom:10px;font-weight:800}
.nt li{list-style:none;display:flex;gap:8px;align-items:center;
  font-size:20px;font-weight:700;margin-bottom:7px}
.nt li i{font-style:normal;width:19px;height:19px;flex:0 0 19px;border:2.4px solid #2F8A4E;border-radius:4px;
  display:grid;place-items:center;font-size:11px;color:#2F8A4E;font-weight:900}

.nc{position:absolute;background:#fff;padding:13px 18px;
  box-shadow:0 12px 26px rgba(40,40,40,.32)}
.nc b{display:block;font-size:26px;font-weight:900;color:#161616;letter-spacing:.5px}
.nc b u{text-decoration:none;font-size:14.5px;color:#fff;background:__C1__;padding:4px 10px;
  border-radius:5px;margin-left:8px;font-weight:800;display:inline-block;transform:rotate(-2deg)}
.nc s{display:block;text-decoration:none;font-size:10.5px;color:#8A8272;margin-top:5px;letter-spacing:.5px}

.tg{position:absolute;border-radius:38px;padding:10px 26px;font-size:30px;font-weight:900;letter-spacing:2px;
  white-space:nowrap;box-shadow:0 8px 0 rgba(40,40,40,.2),0 12px 20px rgba(40,40,40,.24)}

.tlv{position:absolute}
.tlv-line{position:absolute;left:22px;top:0;bottom:0;width:4px;border-radius:2px;background:__C1__;opacity:.8}
.tlv-dot{position:absolute;left:10px;width:28px;height:28px;border-radius:50%;
  border:5px solid #fffdf6;box-shadow:0 3px 6px rgba(60,45,20,.3)}
.tlv-tx{position:absolute;left:60px;width:440px;font-size:36px;font-weight:900;color:#161616;
  -webkit-text-stroke:5px #fff;paint-order:stroke fill;letter-spacing:1px}

.gd{position:absolute}
.gd-c{position:absolute;background:#fffdf6;box-shadow:0 8px 16px rgba(60,45,20,.26);
  padding:14px 16px;display:flex;flex-direction:column;justify-content:space-between}
.gd-n{font-size:15px;font-weight:900;color:#fff;background:__C1__;width:34px;height:24px;
  display:grid;place-items:center;border-radius:5px}
.gd-t{font-size:27px;font-weight:900;color:#161616;line-height:1.25}

.db{position:absolute;background:#fffdf6;display:flex;align-items:center;gap:14px;padding:0 20px;
  box-shadow:0 8px 16px rgba(60,45,20,.26)}
.db-k{flex:0 0 auto;width:54px;height:54px;border-radius:50%;display:grid;place-items:center;
  font-size:26px;font-weight:900;color:#fff}
.db-t{font-size:27px;font-weight:900;color:#161616;line-height:1.2}

.ring{position:absolute;overflow:visible}

.rc{position:absolute;background:#fffdf6;padding:22px 20px 26px;
  font-family:"Consolas","Courier New",monospace;
  box-shadow:0 14px 24px rgba(60,45,20,.3);
  clip-path:polygon(0 0,100% 0,100% 97%,94% 100%,88% 97%,82% 100%,76% 97%,70% 100%,64% 97%,58% 100%,
    52% 97%,46% 100%,40% 97%,34% 100%,28% 97%,22% 100%,16% 97%,10% 100%,4% 97%,0 100%)}
.rc-h{font-size:40px;font-weight:900;color:#161616;text-align:center;letter-spacing:6px}
.rc-s{font-size:15px;color:#8A8272;text-align:center;letter-spacing:3px;margin:6px 0 14px;
  border-bottom:2px dashed rgba(60,45,20,.3);padding-bottom:12px}
.rc-r{display:flex;justify-content:space-between;gap:10px;font-size:17px;color:#3A2E14;
  padding:7px 0;border-bottom:1px dashed rgba(60,45,20,.18)}
.rc-t{display:flex;justify-content:space-between;font-size:22px;font-weight:900;color:#161616;
  padding-top:14px;margin-top:8px;border-top:3px solid #161616}

.pp{position:absolute;border-radius:16px;padding:34px 30px;
  background:linear-gradient(160deg,#7A2E2A,#5A1F1C);color:#F0C050;
  box-shadow:0 18px 30px rgba(40,20,16,.42),inset 0 0 0 3px rgba(240,192,80,.28)}
.pp-h{font-size:20px;letter-spacing:10px;text-align:center;font-weight:800;opacity:.9}
.pp-c{font-size:76px;font-weight:900;text-align:center;letter-spacing:8px;margin:16px 0 4px;line-height:1.1}
.pp-s{font-size:20px;letter-spacing:8px;text-align:center;opacity:.85;margin-bottom:22px}
.pp-photo{width:380px;margin:0 auto;overflow:hidden;border-radius:6px}
.pp-photo img{position:static!important;width:100%!important;display:block}

.lg{position:absolute;border-radius:22px;background:#E8D8B8;padding:60px 34px 30px;
  box-shadow:0 18px 30px rgba(60,45,20,.36),inset 0 0 0 3px rgba(120,95,60,.18)}
.lg::before{content:'';position:absolute;left:50%;top:-46px;width:6px;height:70px;margin-left:-3px;
  background:#8A6A42;border-radius:3px}
.lg-hole{position:absolute;left:50%;top:22px;width:34px;height:34px;margin-left:-17px;border-radius:50%;
  background:__PAPER__;box-shadow:inset 0 3px 5px rgba(60,45,20,.4)}
.lg-photo{width:400px;margin:0 auto;overflow:hidden;border-radius:6px}
.lg-photo img{position:static!important;width:100%!important;display:block}
.lg-c{font-size:70px;font-weight:900;color:#161616;text-align:center;letter-spacing:8px;margin:18px 0 6px}
.lg-n{font-size:24px;font-weight:800;color:#5a4a2a;text-align:center;letter-spacing:2px}

.pm{position:absolute;width:112px;height:112px;opacity:.55}
.bb{position:absolute;border-radius:22px;padding:14px 22px;font-size:23px;font-weight:800;
  box-shadow:0 7px 0 rgba(40,60,80,.28),0 12px 22px rgba(40,60,80,.3)}
.bb::after{content:'';position:absolute;left:32px;bottom:-14px;
  border:10px solid transparent;border-top-color:inherit}
.en{position:absolute;font-weight:900;color:#161616;
  text-shadow:-3px -3px 0 #fff,3px -3px 0 #fff,-3px 3px 0 #fff,3px 3px 0 #fff,
    0 -3px 0 #fff,0 3px 0 #fff,-3px 0 0 #fff,3px 0 0 #fff,0 0 10px rgba(255,255,255,.95)}
.st{position:absolute}
.dsh{position:absolute}
"""

HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>__CITY__ · 行策攻略封面 · __LAYOUT__</title>
<style>
__CSS__
</style>
</head>
<body>
<div class="cover">
__BODY__
  <div class="goto">→</div>
</div>
</body>
</html>
"""


def page(ctx, layout, body):
    css = (CSS.replace("__FONT__", ctx.font)
              .replace("__C1__", ctx.c1).replace("__C2__", ctx.c2)
              .replace("__T1__", ctx.t1).replace("__T2__", ctx.t2)
              .replace("__PAPER__", ctx.paper).replace("__PAPER_TEX__", ctx.paper_tex)
              .replace("__RIP_Y__", RIP_Y).replace("__RIP_B__", RIP_B))
    return (HTML.replace("__CSS__", css)
                .replace("__CITY__", esc(ctx.a.cityname or ctx.a.city))
                .replace("__LAYOUT__", layout)
                .replace("__BODY__", body))


# --------------------------------------------------------------------------
# 片段模式：把封面做成攻略 HTML 的第一屏
# --------------------------------------------------------------------------
FRAGMENT_CSS_HEAD = """
.xz-cover{position:relative;width:100%;max-width:900px;margin:0 auto;aspect-ratio:3/4;
  overflow:hidden;box-shadow:0 18px 48px rgba(60,48,32,.32);background:__PAPER__}
.xz-cover .xz-inner{position:absolute;left:0;top:0;width:900px;height:1200px;
  transform-origin:top left;background:__PAPER__;
  background-image:
    repeating-linear-gradient(0deg,rgba(0,0,0,.028) 0 1px,transparent 1px 5px),
    radial-gradient(circle at 14% 12%,__PAPER_TEX__,transparent 40%),
    radial-gradient(circle at 86% 88%,__PAPER_TEX__,transparent 38%),
    radial-gradient(circle at 55% 48%,__PAPER_TEX__,transparent 52%)}
"""

FRAGMENT_JS = """
<script>
(function(){
  function fit(){
    document.querySelectorAll('.xz-cover').forEach(function(w){
      var i=w.querySelector('.xz-inner'); if(!i) return;
      var s=w.clientWidth/900;
      i.style.transform='scale('+s+')';
    });
  }
  if(document.readyState!=='loading'){fit();}else{document.addEventListener('DOMContentLoaded',fit);}
  window.addEventListener('resize',fit);
})();
</script>
"""


def scope_css(css, prefix=".xz-cover .xz-inner"):
    """给封面 CSS 加作用域前缀，避免污染攻略页；跳过全局重置与 @ 规则。"""
    import re
    out = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        sel, body = m.group(1).strip(), m.group(2).strip()
        if not sel or sel.startswith("@"):
            continue
        parts = []
        for s in sel.split(","):
            s = s.strip()
            if s in ("*", "html", "body", "html,body", ".cover"):
                continue
            parts.append(prefix + " " + s)
        if parts:
            out.append(",".join(parts) + "{" + body + "}")
    return "\n".join(out)


def fragment(ctx, body, layout):
    """输出可直接放进攻略 HTML 第一屏的片段（含作用域 CSS + 自适应脚本）。"""
    css = (CSS.replace("__FONT__", ctx.font)
              .replace("__C1__", ctx.c1).replace("__C2__", ctx.c2)
              .replace("__T1__", ctx.t1).replace("__T2__", ctx.t2)
              .replace("__PAPER__", ctx.paper).replace("__PAPER_TEX__", ctx.paper_tex)
              .replace("__RIP_Y__", RIP_Y).replace("__RIP_B__", RIP_B))
    head = (FRAGMENT_CSS_HEAD.replace("__PAPER__", ctx.paper)
            .replace("__PAPER_TEX__", ctx.paper_tex))
    return (
        '<style>\n/* 行策封面 · %s · 作用域已隔离 */\n%s\n%s\n</style>\n'
        '<section class="xz-cover" data-layout="%s">\n<div class="xz-inner">\n%s\n'
        '  <div class="goto">→</div>\n</div>\n</section>\n%s'
        % (layout, head, scope_css(css), layout, body, FRAGMENT_JS)
    )
