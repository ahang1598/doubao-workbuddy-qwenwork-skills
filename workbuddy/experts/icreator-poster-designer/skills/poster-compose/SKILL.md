---
name: poster-compose
description: 将已有背景、中文或英文文案、Logo 和二维码素材排版合成为海报 PNG。用于加文字、调整海报布局、修改标题和导出；不生成图像内容或进行内容级精修。
---

# 海报排版合成

需要 Python 3.8+、Pillow 9.1+ 和覆盖所用文字的字体。缺 Pillow 时脚本自行寻找可用解释器，或补装到 WorkBuddy 托管环境（不碰用户的 Python/conda/venv）；`POSTER_NO_AUTO_INSTALL=1` 禁用，`POSTER_PYTHON` 指定解释器。

普通 Python 调用，不依赖 shell 特性。部分宿主的 PowerShell 通道会丢弃全部程序输出——优先用 Bash 通道，或用 `--json-out` 从文件取结果。

## 调用

```bash
python ./scripts/compose.py --spec ./work/spec.json
python ./scripts/compose.py --spec ./work/spec.json --validate
python ./scripts/compose.py --spec ./work/spec.json --set 'title.text=新标题' --set 'title.color=#FFD700'
python ./scripts/compose.py --spec ./work/spec.json --output ./exports/poster.png
python ./scripts/compose.py --spec ./work/spec.json --json --json-out ./result.json
```

- `--json` 输出 JSON 到 stdout，`--json-out <路径>` 写同一份到文件（成功失败都写）。程序化调用用它们，不要正则解析可读输出。例外：缺 Pillow 在参数解析前失败，只有 `ERROR[environment]` 文本，退出码 2。
- 实际输出路径以 JSON 的 `output` 为准。防覆盖会另存 `_v2`/`_v3`，常不等于 spec 里的 `output`，由 `renamed` 标明。
- `--validate` 只校验结构，不保证素材存在、版式合格或二维码可扫。
- 只有明确要覆盖时用 `--overwrite`；`keep_original=false` 也需要它。
- 所有模板均有 `id: title`，也支持 `--set elements.0.text=...`；不存在的路径或 ID 报错。
- `--set` 的值会先按 JSON 解析：要传换行，值需写成 JSON 字符串（外层带双引号），如 `--set 'title.text="第一行\n第二行"'`；不加引号会原样输出 `\n`。
- output 与素材的相对路径基于 spec 文件所在目录。

## 退出码

| 码 | 含义 | 处置 |
|---|---|---|
| 0 | 成功 | 看图核对；有 WARNING 如实转述 |
| 2 | 缺依赖（Pillow、字体） | 重试无效，修环境或告知用户 |
| 3 | spec 或参数写错 | 按 `where`/`next` 改后重跑 |
| 4 | 素材文件不存在 | 向用户要文件，不得用占位图冒充 |
| 1 | 内部错误 | 重试无效，如实上报 |

失败首行为 `ERROR[<分类>] <说明>`，其后是 `where:`、可选 `allowed:`/`available_ids:`、`next:`。

## spec 结构

```json
{
  "output": "poster.png",
  "size": [1080, 1440],
  "dpi": 96,
  "canvas_color": "#FFFFFF",
  "keep_original": true,
  "background": {"image": "bg.png", "fit": "cover", "focus_x": 0.5, "focus_y": 0.5},
  "elements": [
    {"id": "title", "type": "text", "text": "用户标题", "x": "8%", "y": "10%", "w": "84%", "size": 72, "font": "微软雅黑", "align": "center", "color": "#222222"}
  ]
}
```

无背景图片时省略 background，使用 canvas_color；也可填 `background: {"color": "#FFFFFF"}`。

## 定位规则

- x/y：绝对值小于 1 的非零数为画布比例；0 和绝对值大于等于 1 的数为像素。百分比字符串始终为比例。画布右边缘请用 "100%"，1 表示 1px。
- w/h/max_width/max_height：0 到 1（含 1）的正数为比例，大于 1 为像素；也支持百分比。1px 请使用相应百分比，避免歧义。
- 默认 anchor=lt：x/y 指向框左上角。align 只控制文本框内部的左/中/右对齐，不改变 x/y 含义。
- anchor 支持 lt/mt/rt、lm/mm/rm、lb/mb/rb；第一字母表示水平左/中/右，第二字母表示垂直上/中/下，center 等同 mm。文本、矩形、图片共用这套规则。
- 垂直居中使用 anchor=lm/mm/rm，不使用 valign。

## 元素字段

| 类型 | 主要字段 |
|---|---|
| text | text、x/y、w/max_width、size、min_size、max_height、font、bold、color、align、anchor、line_height、letter_spacing、stroke/stroke_width、shadow、opacity |
| rect | x/y、w/h、anchor、fill、radius、outline、outline_width、opacity |
| image | src、x/y、w/h、fit、anchor、circle、radius、opacity |
| line | x/y、x2/y2、color、width |
| gradient | from、to、direction（vertical/horizontal）、box（x/y/w/h） |

所有元素支持 id 和 visible=false。颜色使用 #RGB/#RRGGBB/#RRGGBBAA 或 RGB(A) 数组。

文字按中英混排换行，字距通过逐字定位绘制，并参与宽度测量。max_height 超限时缩小字号，到 min_size 仍超限会报错；不得删减原文来冒充完整输出。shadow 使用 offset、blur、color。font 用字体名或文件路径。找不到时回退并标出 `WARNING 字体回退`（JSON 中 `fonts[].fallback=true`）——出现即表示实际字体与请求不符，不要宣称用了原字体。缺字仍需看图发现。

image 的 fit 支持 cover/contain/fill/none；二维码使用 contain，保留原图白边及方形边界，禁止装饰性圆角、遮盖或裁切。最终图应进行二维码解码验证。

## 场景模板与交付

按用途从 templates 中选模板，复制到任务目录后替换所有示例文案（`[方括号]` 内均为占位符），删除或隐藏缺少的可选素材，不修改随包模板。

| 模板 | 尺寸 | 用途 | 需背景图 |
|---|---|---|---|
| `anime-magazine` | 1242×1656 | 动漫杂志封面 | 是 |
| `festival-greeting` | 1080×1440 | 节日祝福 | 是 |
| `relocation-opening-notice` | 1080×1440 | 乔迁／开业通知，含 Logo 与二维码 | 是 |
| `reading-quote-card` | 1080×1350 | 读书笔记／金句卡片 | 是 |
| `social-square` | 1080×1080 | 社交方图（小红书／朋友圈／微博），标题宜 4-8 字 | 是 |
| `wide-cover` | 1920×1080 | 横版封面（PPT／公众号头图／banner），左右分栏 | 是，主体偏右 |
| `recruit-notice` | 1080×1440 | 招聘海报，含 Logo 与二维码 | **否**，纯色即可成稿 |

表中尺寸是默认值。用户指定了比例或尺寸时，改 spec 的 `size`（模板坐标多为比例，会随画布自适应），背景图按同一比例生成；不得为了套用模板改动用户要求的比例。
背景图与画布同比例时，`cover` 只缩放不裁切，生成图右下角的「AI生成」标识得以保留。

竖版发到社交平台会被裁，方图场景优先用 `social-square`。没有本地出图能力时，`recruit-notice` 不需要背景图即可完整交付。

先阅读 @references/typography.md 中的尺寸、字体和布局建议。背景由用户提供或由 local-txt2img 生成；精确保留的素材使用原图合成。

输出带 DPI 元数据的 RGB PNG，默认 96 DPI。印刷需求可指定 dpi=300 和对应像素尺寸，但还需按印厂要求核对出血与色彩；本技能不提供完整印前处理。

返回实际生成文件的绝对路径。交付前检查文字、锚点、裁切和留白，若含二维码同时确认解码内容正确。
