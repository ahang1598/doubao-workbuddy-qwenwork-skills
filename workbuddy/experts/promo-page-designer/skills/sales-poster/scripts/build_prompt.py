"""把海报方案（spec.json）组装成固定骨架的生图提示词。
创意、排版、质感、配色、文字清单由方案提供；二维码留白位、文字规则、禁用项由本脚本写死，不随创意改动。

用法：
  python build_prompt.py spec.json            输出 JSON：{prompt, size, ratio, warnings}
  python build_prompt.py spec.json --text     只输出提示词正文
  python build_prompt.py --ratios             列出支持的比例

spec.json 字段：
  shop        店名（必填）
  kind        海报类型，如「开售战报」「新品上市」「返场预告」（必填）
  ratio       比例，默认 "2:3"，见 --ratios
  platform    平台前缀，默认 "微信小店"，传空字符串则不写
  channel     用途，默认 "发朋友圈和微信群用"
  idea        创意：一个手法一句话讲清谁遮谁、什么在画外，数量写死（必填）
  layout      排版：每个文字块的位置、字体类型、相对大小（必填）
  texture     质感：材质、光线、背景（必填）
  palette     {"main": 主色, "bg": 底色, "accent": 点缀色, "note": 配色备注（可空）}
  texts       文字清单，每项「位置说明：正文」，一项只放一个文字块（必填）
  technique   手法名，可选，只作记录，脚本不读
  qr          true（默认）在 qr_corner 留二维码位；false 不留
  qr_corner   "br" 右下（默认）或 "bl" 左下
  avoid       额外禁用项，字符串列表
  need_source 战报类需要数据来源行，默认 true，检查清单最后一项含「数据来源」或「统计」
"""
import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

# 比例 → 出图尺寸、方向、留白位尺寸（按短边计）
RATIOS = {
    "2:3":  dict(size="1024x1536", orient="竖版", short="宽度", frac="1/5", gap="4%", use="朋友圈图、群发"),
    "4:5":  dict(size="1024x1280", orient="竖版", short="宽度", frac="1/5", gap="4%", use="朋友圈单图、九宫格单张"),
    "1:1":  dict(size="1024x1024", orient="方版", short="宽度", frac="1/5", gap="4%", use="群公告、商品主图"),
    "9:16": dict(size="1024x1792", orient="竖长版", short="宽度", frac="1/5", gap="4%", use="手机状态、视频号封面、手机全屏"),
    "16:9": dict(size="1792x1024", orient="宽横版", short="高度", frac="1/4", gap="5%", use="电脑端横幅、店铺首页头图、公众号头图"),
}

CORNER = {"br": ("右下角", "右边缘和下边缘", "左侧"), "bl": ("左下角", "左边缘和下边缘", "右侧")}

HEAD = "{platform}「{shop}」的{kind}海报，{orient} {ratio}，{channel}。要像大品牌在微博发的官宣海报那样有明确的设计创意，不要做成模板式的规整排版。"

QR_TXT = ("二维码留白位：画面{corner}留一块纯色正方形空白，边长约为画面{short}的 {frac}，"
          "{edges}各离画面边缘约画面{short}的 {gap}；颜色取所在位置的底色，里面不画任何图案和文字；"
          "其他文字和主体都不压住它，也不要给它加边框或阴影；最底部的小字只占画面{side}约 3/4 的宽度，与留白位错开。")

AVOID_TXT = "不要出现：等分的宫格、成排的圆角卡片、所有元素居中堆叠、标题和其他文字字号差不多大{extra}。"

RULE_TXT = ("文字规则：下面清单里每一行冒号前面是位置说明，不要画到画面上，只画冒号后面的文字；"
            "每一处文字在画面上只出现一次，不得增减，不额外添加斜杠、编号、栏目名称等符号和文字；"
            "除清单里明确写了竖排的文字外，所有文字都是横向书写，包括角落和底部的小字；"
            "除清单里的文字外，物品、包装、标签、招牌和背景上都不出现任何文字、字母、数字、logo 或水印，"
            "物品上的标签和包装一律是没有任何印刷的纯色空白。")

EX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples")
SIM_LIMIT = 0.10


def _grams(s, n=3):
    s = re.sub(r"[\s，。；：、「」（）,.;:()\"'·]", "", s)
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def similar_examples(idea, spec_path=None):
    """创意写法和案例的相似度（3 字片段重合度）。案例之间最高约 0.05，超过 SIM_LIMIT 说明在沿用案例的句式和构图。"""
    out = []
    here = os.path.realpath(spec_path) if spec_path else ""
    A = _grams(idea)
    for f in sorted(glob.glob(os.path.join(EX_DIR, "*.json"))):
        if here and os.path.realpath(f) == here:
            continue
        B = _grams(json.load(open(f, encoding="utf-8")).get("idea", ""))
        v = len(A & B) / max(1, len(A | B))
        if v >= SIM_LIMIT:
            out.append((os.path.basename(f)[:-5], round(v, 2)))
    return out


NUMBERED_LABEL = re.compile(r"(数据|文字|标签|栏目|区域|模块)\s*[一二三四五六七八九十0-9]+\s*[：:]")


def lint(spec, spec_path=None):
    w = []
    for k in ("shop", "kind", "idea", "layout", "texture", "texts"):
        if not spec.get(k):
            w.append(f"缺少字段：{k}")
    texts = spec.get("texts") or []
    for t in texts:
        if "：" not in t:
            w.append(f"文字清单缺少「位置说明：」前缀：{t}")
        if NUMBERED_LABEL.search(t):
            w.append(f"位置说明用了编号式标签，会被画成正文，请改成画面方位：{t}")
        body = t.split("：", 1)[-1]
        if " / " in body or "／" in body:
            w.append(f"一行里用斜杠并了几项，会被画出斜杠，请拆成单独一行：{t}")
        if re.search(r"约|左右|大概|多个", body):
            w.append(f"正文里有模糊词，战报数字必须原样：{t}")
    if len(set(texts)) != len(texts):
        w.append("文字清单有完全相同的两行；确实要重复（如五枚相同的印章）请在位置说明里写明「N 枚相同」")
    if spec.get("need_source", True) and texts and not re.search(r"数据来源|统计", texts[-1]):
        w.append("清单最后一项应是数据来源和统计时段（战报类必带；非战报海报设 need_source=false）")
    if NUMBERED_LABEL.search(spec.get("idea", "") + spec.get("layout", "")):
        w.append("创意或排版里出现编号式标签")
    for name, v in (similar_examples(spec.get("idea", ""), spec_path) if spec.get("idea") else []):
        w.append(f"创意写法与案例 {name} 很接近（相似度 {v}）：不要沿用案例的句式和构图，换手法、物件、数字位置和主体走向")
    if spec.get("ratio", "2:3") not in RATIOS:
        w.append(f"不支持的比例：{spec.get('ratio')}")
    return w


def build(spec):
    ratio = spec.get("ratio", "2:3")
    r = RATIOS[ratio]
    platform = spec.get("platform", "微信小店")
    head = HEAD.format(platform=platform, shop=spec["shop"], kind=spec["kind"], orient=r["orient"],
                       ratio=ratio, channel=spec.get("channel", "发朋友圈和微信群用"))
    p = spec.get("palette") or {}
    pal = f"配色：主色{p.get('main', '')}，底色{p.get('bg', '')}，点缀{p.get('accent', '')}。{p.get('note', '')}"
    lines = [head,
             f"创意：{spec['idea']}",
             f"排版：{spec['layout']}",
             f"质感：{spec['texture']}",
             pal]
    if spec.get("qr", True):
        corner, edges, side = CORNER[spec.get("qr_corner", "br")]
        lines.append(QR_TXT.format(corner=corner, edges=edges, side=side, short=r["short"], frac=r["frac"], gap=r["gap"]))
    extra = spec.get("avoid") or []
    lines.append(AVOID_TXT.format(extra="、" + "、".join(extra) if extra else ""))
    lines.append(RULE_TXT)
    lines.append("文字清单：")
    lines += ["- " + t for t in spec["texts"]]
    return "\n".join(lines)


def main():
    if "--ratios" in sys.argv:
        for k, v in RATIOS.items():
            print(f"{k:5} {v['size']:10} {v['orient']:4} 留白位边长=画面{v['short']}的{v['frac']}  {v['use']}")
        return
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(2)
    spec = json.load(open(args[0], encoding="utf-8"))
    warns = lint(spec, args[0])
    if "--text" in sys.argv:
        for x in warns:
            print("警告：" + x, file=sys.stderr)
        print(build(spec))
        return
    ratio = spec.get("ratio", "2:3")
    print(json.dumps({"prompt": build(spec), "size": RATIOS.get(ratio, RATIOS["2:3"])["size"],
                      "ratio": ratio, "warnings": warns}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
