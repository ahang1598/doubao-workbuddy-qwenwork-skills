---
name: userpool
version: 1.0.0
description: |
  行策指挥团的页面母版与城市注入引擎。当需要把一份行程做成"能拨的页面"、或生成/新增一座城市到用户城市池时使用。提供带行策头像、腾讯真地图、纸面釉色交互的完整母版，以及按次注入城市的脚本。触发词：做页面、生成城市、加城市、能拨的页面、带地图的页面、城市池、攻略网页。
description_zh: "行策页面母版与城市注入引擎：单文件指挥台 + 用户城市池 + 按次生成"
description_en: "Xingce page master and city injection engine: single-file command deck with per-user city pool"
---

# 用户池母版与城市注入引擎

这个 skill 是行策指挥团出页面的**唯一母版来源**。不要现场另写骨架，不要重写引擎——复制母版、注入数据、交付。

## 目录

| 文件 | 作用 |
|---|---|
| `master.html` | 完整母版（行策头像 + 腾讯地图 + 纸面釉色 + 20 模块交互 + 用户城市池逻辑）。零外链单文件。 |
| `inject_city.py` | 把一座新城市的数据注入母版，产出交付页。 |

## 什么时候用

用户说"帮我做 XX 攻略""生成 XX 这座城""再来一座 XX""做个带地图能拨的页面"——凡是**要出页面**或**要往城市池加城**，都走这里。

## 三步出页

**第 1 步 · 备齐这座城的四块数据**（没查到就标 ⏳，不许编）

| 块 | 必含字段 |
|---|---|
| `theme` | `name/tagline/glaze/glazeDeep/glazeSoft/river/riverDeep/gold/paper/paper2/ink/days[]/glows[]/planB/crest/pattern`。`days[]`、`glows[]` 长度 = 天数 |
| `data` | `center:[lat,lng]` / `zoom` / `days[]`（每天 `id/label/legs[]/pois[]`）/ `misc` / `planB`。poi 含 `id/name/lat/lng/cat/time/stay/what/cost/tip`，有硬约束加 `notBefore` |
| `photo` | 城市实景大图的 data URI（`data:image/webp;base64,...`）。找不到真图就不写这个字段，母版会自动用主题渐变兜底，并在横幅标"同地貌示意" |
| `bookings` | 预约清单数组：`{n/d/tag/poi[]/rule/ch/url/site}`。没有可靠官网就 `url:''`，只给公众号名，绝不编 URL |

**第 2 步 · 写数据文件**

按 `inject_city.py` 顶部的 `CITY_EXAMPLE.json` 格式，把四块数据写成一个 JSON 文件（UTF-8）。

**第 3 步 · 注入**

```bash
python inject_city.py <城市key> <数据.json> <输出.html>
# 例：python inject_city.py tianjin tianjin.json /path/天津4日.html
```

脚本会：复制母版 → 把数据写成一颗种子塞进 `USER_CITY_SEEDS` → 输出单文件页面。用户首次打开时，种子自动登记进 localStorage 的城市池并切过去。

## 硬规矩（踩过，别再踩）

1. **poi id 必须全局唯一，加城市前缀**。母版内置 25 城都复用 `hotel`/`lunch-d1` 这类 id，图钉按 id 全局查找会串城。新城市一律 `xx_` 前缀（如 `tj_station`），`legs.from/to`、`bookings.poi` 同步改。用 `python inject_city.py --check` 可查唯一性。
2. **启动主题不能写死**。母版启动段已改成从城市池读 bootCity；若照样例另写，别把 `applyTheme('changsha')` 写死——数据全是新城、徽标却还是旧城色。
3. **天数要对齐**：`days[]`/`glows[]` 长度必须等于实际天数，否则图表错位。
4. **真地图靠平台注入密钥**：页面在 WorkBuddy 预览/发布环境打开才有真瓦片；本地 `file://` 打开是灰底，属预期，不是 bug。
5. **城市池初始为空**：内置 25 城是知识库，不展示给用户。只有本次生成的城市入池。

## 交付后自检

- 打开产出页：徽标是新城名、头像在、地图是真瓦片、横幅实景图或渐变兜底在
- 城市池只有用户生成过的城市；刷新后仍在
- 同城重新生成会覆盖旧数据；切城顺序刷新保持
- 预约项数量不随注入增多；0 业务 JS 错误
