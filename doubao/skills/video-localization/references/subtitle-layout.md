# ASS 字幕排版

## 目录

- [字幕样式记录](#字幕样式记录)
- [生成 ASS](#生成-ass)
- [动态效果](#动态效果)
- [FFmpeg 抽帧预览](#ffmpeg-抽帧预览)

## 字幕样式记录

原片样式和烧字效果均通过 [Router 图片复核](commands.md#router-图片复核)确认，根据返回的文字结论记录和调整样式。

`subtitle-styles.json` 是以样式名为键的对象。样式名使用英文字母、数字、下划线或连字符，并与翻译记录中的 `style` 对应。样式参数由 Router 看原片给出，核对并匹配本地字体后写入文件。相对字体路径以样式文件所在目录为准。

### Router 返回渲染参数

复用本任务已核对的样式。首次识别时，用[固定图片复核入口](commands.md#router-图片复核)逐张查看代表原帧。细节不清时，再单独查看文字区域放大图。每次提供当前图对应的样式名、原视频坐标下的 OCR 框 `[x0, y0, x1, y1]`、裁图起点及放大倍数、原视频宽高。只使用原片，不传目标语字幕或译文。要求 Router 直接返回这张图内可核对的样式参数：

```text
按提供的样式名分析原片文字及其周边画面空间，返回 JSON 对象 {"styles": {...}, "uncertain": [...]}。
styles 的每个键必须是给定的样式名，值包含：
- font_family：最接近的字体族名称；font_category：serif 或 sans-serif；bold：布尔值。
- font_size：ASS 字号；primary、outline：#RRGGBB；outline_width、shadow：非负像素数。
- alignment：固定为5（中心锚点）；position：原视频坐标 [(x0+x1)/2,(y0+y1)/2]。
- margin_l、margin_r、margin_v：非负像素数。
- max_width、max_height：以 position 为锚点、容纳描边及阴影的可用字幕区宽高。旁白和对白结合代表帧确认同位置安全空间，避开画面边缘、主体、界面文字和其它叠字。独立标题、字卡和注释使用对应原片文字区域。
- max_lines：目标语可用行数。旁白和对白在确认字幕区容纳两行后填 2，空间仅容一行时填 1。独立标题、字卡和注释按原样式填写。
全部数值基于提供的原视频宽高，ASS PlayRes 与原视频相同；放大裁图中的坐标和字号须换算回原视频。
给出明确的最佳估计参数。不能确认的字段，同时在 uncertain 中记录 style、fields 和可见疑点；字体族只能近似判断时也标明。
不要返回字体文件路径、FFmpeg 命令、字幕正文或不在上述字段内的动画标签。
每个样式都返回 position，不要对中心坐标再次应用底部或右侧锚点。
颜色约定：primary 是实心字形的填充色；outline 是紧邻填充字形的第一层描边色，多层外边在 uncertain 中说明。仅返回一个 JSON 对象，不带 Markdown。
```

### 核对并落盘

从响应中整理 `styles`；返回说明文字或 Markdown 时，整理成同一结构。写入样式文件前：

- 逐类依据 Router 的原片裁图结论，核对字体类别和字重、填充色、紧邻填充的描边色。不要只检查 `uncertain`：Router 未标疑点的字体类别也可能错误，字体族名仅作近似候选。
- 检查样式名覆盖、字段类型和颜色格式。按 OCR 框核对 `position`，用原视频坐标和 `alignment=5`。结合代表帧确认以该位置为中心的 `max_width`、`max_height`，旁白和对白的原 OCR 框用于定位和对照原字形，不直接限制换行空间。字号按原片可见字形高度核对。
- 只对有疑点的原片区域补查。当前渲染器只支持下方列出的字段；句内多色、多层描边和动画按表达限制处理，不能用一个整条样式宣称完整还原。

核对后的字体类别和字重用于下方的本地匹配。需要确认替代字体或字号时，用目标语种的占位文字（例如英文 `Hgj`）和现有固定 ASS 脚本生成样式预览，将预览交给 Router 核对原片字形高度和配色，只调整样式参数。预览不使用正式译文，不读取正式 ASS 正文。

### 检查本地字体并降级

Router 给出的 `font_family`、`font_category` 供本地字体匹配使用，不直接作为 ASS 的字体来源。优先使用经核对的字体族；候选字体族与原片类别不符时弃用该候选。原字体不可用或不支持目标语种时，按核对后的衬线/无衬线类别和字重选本地替代字体。用 Fontconfig 的语言码指定目标语种，例如英语用 `en`、简体中文用 `zh-cn`。下面的命令以英文粗体衬线字为例，最多返回 5 个候选，每行依次为字体族、样式和文件路径。

```bash
bash <<'BASH'
FONT_FAMILY='Noto Serif'
FONT_CATEGORY=serif
FONT_LANG=en
FONT_WEIGHT=bold
FONT_FILTER=":lang=${FONT_LANG}:weight=${FONT_WEIGHT}:slant=roman"
FONT_COLUMNS='%{file}\t%{index}\t%{family[0]}\t%{style[0]}\n'

fc-match -a -f "$FONT_COLUMNS" "${FONT_FAMILY},${FONT_CATEGORY}${FONT_FILTER}" |
  awk -F '\t' '
    FILENAME != "-" { eligible[$1, $2] = 1; next }
    count < 5 && eligible[$1, $2] && $3 !~ /^\./ && !seen[$1]++ {
      printf "%s\t%s\t%s\n", $3, $4, $1
      count++
    }' <(fc-list "$FONT_FILTER" -f "$FONT_COLUMNS") -
BASH
```

按核对后的字体族、类别和字重填写 `FONT_FAMILY`、`FONT_CATEGORY` 和 `FONT_WEIGHT`，从回执的实际字体族和样式列确认匹配或替代结果；`fc-match` 找到结果不等于原字体存在。字体缺失直接在本地匹配替代，不因此重发 Router。系统没有 `fc-match` 时，只在已知字体目录里按字体族、类别和字重选择可用字体，回执同样最多 5 条。

选定后检查文件可读，将实际路径写入 `font_file`，删除仅用于匹配的 `font_family`、`font_category`，把样式对象写为 `subtitle-styles.json`。没有支持目标语种的可用字体时，明确报错，不写不存在的路径。更换字体后用该字体重新生成 ASS：字形高度仍需核对，固定脚本按实际字体宽度完成换行和必要的字号收缩。

## 生成 ASS

配音对齐后的时间稿使用 `dubbing-subtitles.json`（仅字幕任务使用核实后的原声时间稿）。将路径直接传给固定脚本：

```bash
python3 -B "$SKILL_DIR/scripts/render_subtitles.py" \
  --subtitles "$WORK_DIR/dubbing-subtitles.json" \
  --styles "$WORK_DIR/subtitle-styles.json" \
  --output "$WORK_DIR/subtitle.ass"
```

先按配音路径的时间规则拆成短字幕，再统一排版。同一样式共用一个字号：脚本把 `font_size` 作为上限，遍历字号，为该样式下全部字幕选择都能满足行数及宽高约束的最大共同字号，不能逐条缩放。不同样式分别适配，保留标题与对白的字号层级。总高度包含全部行、描边和阴影；缺少 `max_height` 或区域连最小字号及描边都容纳不下时报错。时间稿已由[配音后字幕脚本](dubbing.md#字幕与合成)按 ASR 边界拆屏，ASS 生成器不再合并。脚本按输入正文直接排版，并将实际用到的字体按内容校验值复制到输出旁的 `fonts/`，同名字体可以共存。

`style_layouts` 按样式返回设定字号 `requested_font_size`、实际字号 `rendered_font_size`、实际最多行数及该样式行数最多的字幕预览时间 `preview_time`。实际字号低于预期时，先按代表帧核对可用区域和行数，再改样式重跑。预览时用该时刻核对换行、可读性和遮挡。

样式字段：

| 字段 | 含义 |
| --- | --- |
| `font_file`、`font_size` | 字体文件和字号，字体路径相对于样式文件 |
| `primary`、`outline` | 字色、描边色，使用 `#RRGGBB` |
| `outline_width`、`shadow`、`bold` | 描边宽度、阴影、是否加粗 |
| `alignment` | ASS 对齐值 1～9，默认 2（下居中） |
| `margin_l`、`margin_r`、`margin_v` | 左右及垂直边距，默认 20、20、10 |
| `position` | 可选 `[x, y]`，使用当前 alignment 对应的锚点；独立居中字卡填 alignment=5 和原字卡中心 |
| `max_lines`、`max_width` | 最大行数和像素宽度，默认 2 行、视频宽减左右边距 |
| `max_height` | 必填，已核实字幕区的像素高度上限，包含所有行、描边和阴影 |

独立字卡的时间无效时，跳过该条，继续生成其他字幕。回执 `issues` 中的 `screen_time_invalid` 标明涉及条目；有可核对的时间证据时，修正源记录后续跑。同一文件的已用字体无法打开时，按回执 `message` 核对样式和字体路径。调整排版只改 `subtitle-styles.json`，然后重跑脚本，不读取或直接编辑 ASS 正文。

## 动态效果

当前固定生成器支持整条文字的颜色、位置和描边等样式，不自动重建句内高亮或逐字动画。输入含 `emphasis` 或 `animation` 时，回执通过 `unsupported_effect_ids` 记录相关条目，不手工改写正文和标签。

## FFmpeg 抽帧预览

使用带 libass 的 FFmpeg。固定脚本从[擦除阶段的最终回执](erasure.md#擦除结果交接)绑定完整视频。`--time` 使用普通十进制秒数，可重复传入多帧时刻。

```bash
python3 -B "$SKILL_DIR/scripts/export_localization.py" --work-dir "$WORK_DIR" \
  preview --time "$PREVIEW_TIME"
```

从回执的 `previews` 读取成对图片路径。成片使用已绑定的视频、同一份 `subtitle.ass` 和字体。
