# 字体

字体通过 `fontFamily` 写入 Slides XML。选择或修改字体、用户用风格描述要求换字体，或排查字体回退时，使用本文件。


## 字号单位与落页尺度

飞书 XML 的 `fontSize` 单位是 **px**，本包设计字号也统一用 px，不做 pt 换算。按 960×540 画布的最终有效大小执行主 SKILL 与所选 style 的字号层级：正文至少 14 px、主要结论至少 16 px，教育等场景使用其更高下限。Drawing 图内标签、节点文字和简短标注允许 12 px，保留图形需要的间距。XML `content` 与内联 `span` 一致；SVG／Drawing／Exhibit 的内部字号还须乘以落页缩放比例，不能只看生成器参数。图表 help 或旧组件中的 10／10.5／12 不是正文设计推荐值。

## 推荐字体

### 中文

| 字体名称 | 字体类型 | 风格与特点 | 适用场景 |
|---|---|---|---|
| `思源宋体` | 衬线（宋体） | 端正典雅，兼顾文化感和可读性 | 学术、文化、正式演示、正文 |
| `寒蝉德黑体` | 黑体 | 现代、稳健，适合建立清晰的信息层级 | 汇报、数据、品牌 |
| `寒蝉锦书宋` | 衬线（细宋） | 纤细修长，书卷气浓 | 文化、品牌、艺术、标题 |
| `站酷小薇体` | 展示字体 | 轻盈，带有手写感 | 文艺、生活方式、短标题 |
| `寒蝉团圆体 圆体` | 圆体 | 圆头笔画饱满，活泼亲和 | 儿童、生活方式、娱乐 |
| `寒蝉团圆体 黑体` | 圆角黑体 | 稳定中带亲和感 | 教育、消费、活动 |
| `寒蝉端黑宋` | 黑宋混合 | 兼具黑体的稳定和宋体的文气 | 正式品牌、文化、标题 |
| `资源圆体` | 圆体 | 亲和、现代，适合轻松内容 | 教育、消费、生活方式 |
| `寒蝉端黑体` | 黑体 | 端正、醒目，标题感较强 | 正式汇报、标题、数据 |
| `站酷庆科黄油体` | 展示字体 | 厚重、活泼，视觉个性强 | 消费、活动、娱乐标题 |
| `有字库龙藏体` | 毛笔行楷 | 笔锋鲜明，视觉张力较强 | 国风、文化、海报式标题 |
| `寒蝉全圆体` | 圆体 | 圆润醒目，趣味性较强 | 儿童、活动、轻量品牌 |
| `思源黑体` | 无衬线（黑体） | 结构规整，屏幕可读性稳定 | 通用汇报、技术、数据、正文 |
| `霞鹜 975 圆体` | 圆体 | 圆润柔和，克制耐看 | 教育、科普、生活方式 |
| `阿里妈妈刀隶体` | 隶书 | 横向舒展，具有碑刻和古朴气质 | 历史、传统文化、短标题 |
| `阿里妈妈东方大楷` | 大楷 | 方正大气，传统感明显 | 国风、节庆、文化封面 |
| `精品点阵体` | 点阵字体 | 像素感、数字感明显 | 科技、游戏、复古数字主题 |
| `站酷文艺体` | 展示字体 | 文艺、装饰性强 | 文化、艺术、品牌标题 |
| `寒蝉正楷体` | 楷书 | 结构端正，适合短标题和引文 | 传统文化、教育、引文 |
| `朱雀仿宋` | 仿宋 | 清秀、克制，具有传统印刷感 | 文化、历史、出版、引文 |
| `黑体` | 系统黑体 | 中性、清晰 | 通用正文；用于已知支持该字体的环境，跨端场景优先选用上方推荐的思源字体 |
| `宋体` | 系统宋体 | 传统印刷感，正式 | 公文、历史、正文；用于已知支持该字体的环境，跨端场景优先选用上方推荐的思源字体 |
| `楷体` | 系统楷书 | 结构端正，具有传统书写感 | 传统文化、引文；用于已知支持该字体的环境，跨端场景优先选用上方推荐的思源字体 |

### 拉丁

| 字体名称 | 字体类型 | 风格与特点 | 适用场景 |
|---|---|---|---|
| `Inter` | 无衬线 | 屏幕优先，小字号清晰 | 通用、数据密集页 |
| `IBM Plex Sans` | 无衬线 | 理性，兼具工程感和人文感 | 技术、工程、研究 |
| `Nunito` | 圆角无衬线 | 亲和、柔和 | 教育、科普、消费 |
| `Montserrat` | 几何无衬线 | 大写醒目，招牌感强 | 提案、营销、封面 |
| `Josefin Sans` | 几何无衬线 | 复古装饰感，字面偏小 | 创意、文化 |
| `Bebas Neue` | 窄体全大写 | 冲击力强，只适合短文本 | 海报、封面、巨字 |
| `Anton` | 超粗窄体 | 视觉重量大 | 口号、关键数据、巨字页 |
| `Barlow Condensed` | 窄体无衬线 | 微方、紧凑，数据感强 | 技术、工业、指标 |
| `EB Garamond` | 古典衬线 | 人文、典雅，长文舒适 | 学术、人文、文化 |
| `Lora` | 衬线 | 曲线柔和，书卷气明显 | 研究、品牌叙事 |
| `Merriweather` | 衬线 | 字形结实，小字号易读 | 报告、教育、正文 |
| `Playfair Display` | 高对比衬线 | 杂志感强，适合大字号 | 品牌、时尚、封面 |
| `Roboto Mono` | 等宽 | 字符对齐清楚，技术感强 | 代码、指标、表格 |
| `ZCOOL Addict Italic` | 倾斜展示字体 | 动感、装饰性强，适合短文本 | 创意、潮流、品牌标题 |

### 常用搭配

| 目标风格 | 标题候选 | 正文候选 |
|---|---|---|
| 专业、汇报、数据 | `思源黑体` | `思源黑体` |
| 学术、正式、人文 | `思源宋体`、`寒蝉锦书宋` | `思源宋体`、`思源黑体` |
| 国风、历史、传统文化 | `有字库龙藏体` | `思源宋体` |
| 儿童、亲和、生活方式 | `寒蝉团圆体 圆体`、`霞鹜 975 圆体` | `思源黑体` |
| 科技、工程、数字化 | `Inter`、`Barlow Condensed` | `思源黑体`、`Inter` |
| 文化、艺术、品牌 | `寒蝉锦书宋`、`Playfair Display` | `思源宋体`、`Inter` |

## Schema 字体名称清单

### 常用中文字体

`思源宋体`、`寒蝉德黑体`、`寒蝉锦书宋`、`站酷小薇体`、`寒蝉团圆体 圆体`、`寒蝉团圆体 黑体`、`寒蝉端黑宋`、`资源圆体`、`寒蝉端黑体`、`站酷庆科黄油体`、`有字库龙藏体`、`寒蝉全圆体`、`思源黑体`、`霞鹜 975 圆体`、`阿里妈妈刀隶体`、`阿里妈妈东方大楷`、`精品点阵体`、`站酷文艺体`、`寒蝉正楷体`、`朱雀仿宋`

### 常用拉丁字体

`Francois One`、`Heebo`、`Lobster`、`Roboto Slab`、`Varela Round`、`PT Serif`、`Signika`、`Vollkorn`、`Mulish`、`Rokkitt`、`Inconsolata`、`PT Sans Caption`、`EB Garamond`、`Dancing Script`、`Rajdhani`、`Poppins`、`Merriweather`、`PT Sans Narrow`、`Libre Baskerville`、`Slabo 27px`、`Inter`、`Noto Serif`、`Yanone Kaffeesatz`、`Merriweather Sans`、`Lato`、`Source Code Pro`、`Mukta`、`Teko`、`Hind Siliguri`、`Catamaran`、`Arvo`、`Alegreya Sans`、`Titillium Web`、`Roboto Mono`、`Play`、`Indie Flower`、`Ubuntu Condensed`、`Libre Franklin`、`Barlow`、`PT Sans`、`Acme`、`Cuprum`、`Josefin Sans`、`DM Sans`、`Playfair Display`、`Rubik`、`Questrial`、`Anton`、`Oswald`、`Cabin`、`Ubuntu`、`Abel`、`Exo 2`、`Bree Serif`、`Roboto Condensed`、`Amatic SC`、`Abril Fatface`、`Comfortaa`、`IBM Plex Sans`、`Work Sans`、`Kanit`、`Noto Sans`、`Alegreya`、`Shadows Into Light`、`Barlow Condensed`、`Nunito Sans`、`Quicksand`、`Overpass`、`Bebas Neue`、`Raleway`、`Exo`、`Archivo Narrow`、`Hind`、`Open Sans`、`Poiret One`、`Asap`、`Roboto`、`Nunito`、`Bitter`、`Dosis`、`Oxygen`、`Prompt`、`Karla`、`Fjalla One`、`Fira Sans`、`Crimson Text`、`Pacifico`、`Arimo`、`Maven Pro`、`Cairo`、`Montserrat`、`Righteous`、`Lora`、`ZCOOL Addict Italic`

### 其他语言字体

`源ノ角ゴシック`、`본고딕`、`Nanum Gothic`

### 系统字体

`Arial`、`Arial Black`、`Calibri`、`Comic Sans Ms`、`Sans Serif`、`Serif`、`Times New Roman`、`Tahoma`、`Trebuchet MS`、`Verdana`、`Georgia`、`Garamond`、`黑体`、`宋体`、`楷体`、`Hiragino Mincho`

## XML 示例

从本文清单中选择字体时，必须使用其中的准确写法：

```xml
<shape type="text" topLeftX="80" topLeftY="100" width="800" height="96">
  <content textType="title" fontSize="64" fontFamily="朱雀仿宋" color="rgba(45, 43, 40, 1)" wrap="false">
    <p>北京四合院</p>
  </content>
</shape>
```
