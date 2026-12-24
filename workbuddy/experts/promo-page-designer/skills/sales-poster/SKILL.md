---
name: sales-poster
description: "Design a creative sales poster for a merchant (WeChat Shop by default): sales reports (opening-sale, closing, daily, ranking, shipping, live-stream, review) and promo posters (new arrivals, restock, limited-time offers). Picks one main number and one design technique, assembles a fixed-layer prompt, generates the image, verifies every character with OCR, and pastes the QR code by program. Supports 2:3, 4:5, 1:1, 9:16 and 16:9. 为商家制作有设计感的销售战报和宣传海报，每张手法不同，二维码由程序贴。"
version: 1.0.1
---

# 销售战报与宣传海报

两层：

- 固定层：二维码留白位、文字规则、禁用项，由脚本写死，保证出图稳定。
- 创意层：创意、排版、质感、配色、文字清单，每张重新想，保证每张不一样。

核心要求：同一个商家、不同商家出的海报不能是同一个版式换店名和数字。

## 按需资料

| 步骤 | 读 |
|---|---|
| 3 数据表 | [data.md](references/data.md) |
| 4 主数字和方向 | [method.md](references/method.md)、[techniques.md](references/techniques.md) |
| 5 写方案、组装 | [prompt.md](references/prompt.md)、[ratios.md](references/ratios.md)，写法参考 `examples/` |
| 7 核对和重出 | [checks.md](references/checks.md) |

脚本在 `scripts/`，用 WorkBuddy 托管的 Python 运行（下面写作 `<python>`）：

| 脚本 | 作用 |
|---|---|
| `build_prompt.py` | spec.json 组装成提示词，并检查文字清单的写法 |
| `ocr_check.py` | 逐字核对出图的文字 |
| `box_check.py` | 找二维码留白位，给出坐标 |
| `paste_qr.py` | 把二维码贴进留白位 |

首次使用先装依赖：`<python> -m pip install pillow numpy rapidocr onnxruntime qrcode`。装不上 OCR 时，文字改为人工逐字对清单看图，交付说明写明「未经 OCR 核对」。

## 1. 判断要什么

| 用户说 | 类型 |
|---|---|
| 战报、喜报、开售、收官、日报、复盘、爆款榜、发货进度、直播战报、推客榜 | 战报：必须有真实数据，见第 3 步 |
| 上新、返场预告、补货、限时活动、节日、预热 | 宣传海报：文案和价格由商家提供，不是战报，spec 里 `need_source` 设 false，主数字换成主信息（价格、日期、卖点） |
| 要做页面、要长图 | 转宣传页能力，不在这里做 |

## 2. 收素材

提问原则同宣传页：每次只问一个问题；用户答不清就用推荐值先出，交付说明写明；已说过或能推出的不再问。同一会话里做过宣传页，店名、配色、主视觉、二维码、微信号直接沿用，不再问。

顺序：

1. 要什么海报，发在哪里（决定比例，默认 2:3 朋友圈图；表见 ratios.md）。
2. 数据（战报）或文案（宣传海报）。
3. 商品图或实拍：有就用，没有就用 AI 示意画面，并说明人物、场景正式使用前要换实拍。
4. 二维码图片或链接：没有就只留留白位，交付时列入待替换。

## 3. 数据表

战报类按 data.md 整理成一张表，请商家确认。确认后海报上的每个数字只认这张表。没有真实数据不出图，只出方向文字和待填的数据表。

## 4. 主数字和三个方向

按 method.md：选主数字和那一件事，找物件，用手法加物件写三个方向，每个方向一句话，给用户选；用户说「你定」就自己选并写理由。选方向用文字，不出概念图。

## 5. 写 spec，组装

按 prompt.md 写 spec.json，运行 `build_prompt.py`，warnings 清零；清零只说明写法合规，方案是否成立按 method.md「不一模一样的规则」自检。多个比例就各写一份 spec，按 ratios.md 改走向和位置。

## 6. 出图

先告知积分：每张约 5–10 积分，这次大约出几张。提示词原样传给生图，尺寸用脚本返回的 `size`；有商家实拍商品图时作为参考图传入（见 data.md「图片」）。多张同时出时用同一个输出目录，提示词开头各不相同，出完按类型和比例改名归位。

## 7. 核对和重出

按 checks.md：`ocr_check.py`、`box_check.py`、人工看图三步都过。有问题对照问题表改，每次只改一处，最多重出 3 次，旧图留底。3 次仍有瑕疵就如实告诉用户，给两个选择：接受，或换手法重出。

## 8. 贴二维码

有二维码图片或链接时：

```text
<python> scripts/paste_qr.py 海报.png 成品.png --qr 二维码.png [--corner bl]
<python> scripts/paste_qr.py 海报.png 成品.png --url https://... [--corner bl]
```

脚本检不出留白位时不贴，退出码 1；重出这张图。贴好后提醒用户用手机扫一次确认。没有二维码时交付带留白位的图，说明待替换。

## 9. 交付

展示最终图片给用户，交付说明写：

- 本次用的手法和物件，下次同店避开。
- 数据对照：海报上的每个数字都来自已确认的数据表。
- 检查结果：文字核对、留白位、哪些靠人工看图。
- 待替换：AI 生成的人物和场景图、没给的二维码。
- 积分用量。

再给两段配文：朋友圈配文一版、群发话术一版，写法是感谢加结果事实加出口（返场、补货或预售的时间），不用极限词。

## 10. 同一家店的系列

连续出图按 method.md「不一模一样的规则」：手法、物件、质感世界、配色、主数字位置至少换三项；店名落款位置、二维码留白位、文字规则不变。
