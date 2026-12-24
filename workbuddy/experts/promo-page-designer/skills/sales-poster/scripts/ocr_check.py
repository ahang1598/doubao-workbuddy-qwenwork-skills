"""逐字核对生图里的文字：漏字、数字错位或多出、同一文字块重复、位置说明被画出来、画面里出现清单外的字。
用法：python ocr_check.py 图片.png spec.json [--json]
退出码：0 通过（可能带「需人工核对」项）；1 有问题要重出；3 缺少 OCR 依赖。
依赖：pip install rapidocr onnxruntime（装进 WorkBuddy 托管的 Python 环境）。
spec.json 与 build_prompt.py 用的是同一份，读它的 texts。
千分位的逗号 OCR 常认成小数点，脚本按「3860」比较，逗号写法要人工看图。
OCR 认不出的内容（书法、拼成或铺成的数字、墙面刷字、翻牌、印章、浮雕烫金等）和单字小字会标成「需人工核对」，不算通过也不算失败，必须人工看图。"""
import json
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

FW = str.maketrans("０１２３４５６７８９，：￥％＊．－–／", "0123456789,:¥%*.-—/")
HARD = ("书法", "拼成", "铺成", "点阵", "刷", "翻牌", "牌面", "手写", "手绘", "印章", "火漆", "浮雕", "烫金", "竖排", "果皮", "茶叶拼")


def norm(s):
    s = re.sub(r"[\s·•・。、]", "", s.translate(FW))
    return re.sub(r"(?<=\d)[,.](?=\d{3}(?!\d))", "", s)      # 千分位逗号常被识成小数点，统一去掉；千分位写法人工看图


def nums(s):
    return re.findall(r"\d+(?:[.,:]\d+)*", s)


def composable(run, parts):
    ok = [True] + [False] * len(run)
    for i in range(len(run)):
        if ok[i]:
            for p in parts:
                if run.startswith(p, i):
                    ok[i + len(p)] = True
    return ok[-1]


def split_line(line):
    if "：" in line:
        pos, body = line.split("：", 1)
    else:
        pos, body = "", line
    return pos, body


def check(image, spec):
    try:
        from rapidocr import RapidOCR
    except ImportError:
        print("缺少 OCR 依赖，请先安装：pip install rapidocr onnxruntime", file=sys.stderr)
        sys.exit(3)
    r = RapidOCR()(image)
    txts = list(r.txts) if r.txts else []
    full = norm("".join(txts))
    lines = spec["texts"]
    items = []
    for ln in lines:
        pos, body = split_line(ln)
        toks = [norm(t) for t in body.split() if norm(t)]
        items.append((pos, body, toks))
    exp = [t for _, _, toks in items for t in toks]
    joined = "".join(exp)

    miss, manual = [], []
    for pos, body, toks in items:
        lost = [t for t in toks if t not in full]
        hard = any(k in pos for k in HARD)
        for t in lost:
            # 单字小字 OCR 常漏识，和 OCR 认不出的内容一样归入人工核对
            (manual if hard or len(t) <= 1 else miss).append(f"{pos}：{t}")

    parts = sorted({n for t in exp for n in nums(t)}, key=len, reverse=True)
    extra = [n for ln in txts for n in nums(norm(ln)) if not composable(n, parts)]
    dup = sorted({t for t in exp if len(t) >= 3 and full.count(t) > joined.count(t)})
    labels = {re.sub(r"（.*?）", "", split_line(l)[0]) for l in lines if "：" in l}
    leak = [l for l in labels if len(l) >= 2 and norm(l) in full and norm(l) not in joined]
    if "/" in full and "/" not in joined:
        leak.append("/")
    alien = [l for l in txts if any(ch.isalpha() and ch not in joined for ch in norm(l))
             and not re.search(r"AI生成|WORKBUDD|WORKBUDDY", l, re.I)]       # 图生图出图时平台加的标识，不算多出文字
    ok = not (miss or extra or dup or leak or alien)
    return dict(ok=ok, missing=miss, manual=manual, extra_numbers=extra, duplicated=dup, leaked_labels=leak,
                alien_text=alien, ocr=txts)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__)
        sys.exit(2)
    spec = json.load(open(args[1], encoding="utf-8"))
    res = check(args[0], spec)
    if "--json" in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print("结论：", "通过" if res["ok"] else "有问题，需重出")
        for k, name in (("missing", "漏字"), ("extra_numbers", "多出数字"), ("duplicated", "重复文字块"),
                        ("leaked_labels", "位置说明或符号被画出"), ("alien_text", "清单外的文字")):
            print(f"{name}：", res[k] or "无")
        if res["manual"]:
            print("需人工看图核对（OCR 认不出）：", res["manual"])
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
