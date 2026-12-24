# `HTML`

完整 HTML 作品的 Item。内容分支为 `<asset>`，与 [`IMAGE`](image.md)、[`VIDEO`](video.md) 共用同一个分支结构。

本文件只定义 HTML 写入 Canvas Workspace 时的 **Item 载荷**。HTML 文档本身的结构、固定画布尺寸、行内样式与 `shot.py` 预览不在本文件，由各 Skill 自己的 HTML 产物规范约束。

## 对象边界

- HTML 只能创建为**顶层** `<item type="HTML">`。
- 禁止 `<frame type="HTML">`，也禁止把 HTML Item 放进 Frame 的 `<items>`。
- `+create-batch` 可以在顶层 `<items>` 里一次创建多个彼此独立的 HTML Item，单个的规则完全适用。

## 字段

```xml
<item item_id="301" type="HTML" path="/deliverables/detail-page" title="商品连续页面" brief="可编辑的商品连续页面 HTML 成品">
  <size width="1080" height="8000" />
  <asset url="https://cdn.example.com/s/htmlA1b2" />
</item>
```

| 字段 | 必填 | 说明 |
|---|---:|---|
| `asset` / `url` | 是 | 上传后取得的可持久访问短链 |

`<asset>` 只有 `url` 一个字段。共有字段与 `size` 见 [`README.md`](README.md)。

`<size>` 的 `width` / `height` 必须与 HTML 根节点声明的画布尺寸一致 —— 两边不一致时画布上的显示边界与文档实际排版会错开。

## 短链从哪来

CLI **不接受本地 `.html` 路径，也不代为上传**。完整 `.html` 文件必须先经 `FileBatchUpload` 取得短链：

```json
{"path_list": ["./dist/detail-page.html"]}
```

返回中每项含 `path`、`uri`、`url`，取 `url` 写入 `<asset url="…">`。

🔴 **已经有短链就直接用，不要再上传一遍** —— 那会造出第二条指向同一份文件的短链。

## 创建

`+create` 不带 `item_id`：

```xml
<item type="HTML" path="/deliverables/detail-page" title="商品连续页面" brief="包含首屏、产品卖点、使用方法与购买引导的完整 HTML 商品连续页面">
  <size width="1080" height="8000" />
  <asset url="https://cdn.example.com/s/htmlA1b2" />
</item>
```

写入后保存服务端返回的 `item_id`，立即用 `+get` 回读，核对 `type`、`path`、`title`、`brief`、`size` 与 `<asset url>`；任一字段不一致都视为未完成。

## 替换 HTML

HTML 内容、样式、资产引用或画布尺寸变化时，改完整源文件、重新上传，再用 `+create` 建立新版本 —— 提交不带旧 ID 的完整对象，并记录新旧 `item_id` 的对应关系。

`+update` 只能改顶层对象的 `brief` 与 `path`，不用它替换 HTML 文件、短链、尺寸或标题。

## 注意

- `width` / `height` 是画布上的显示边界，也必须等于 HTML 文档自己的画布尺寸，两者不是各自独立的取值。
- 原始 `.html` 文件不通过 `present_files` 直接交付。预览、HTML 持久化、Canvas 卡片、退出码与 Mobile 例外统一执行 [HTML 预览](../workflow/html-preview.md)；本文件只定义 HTML Item 载荷和版本边界。
- 预览截图、Markdown 代码块、文件路径或短链文本都不能替代 HTML Item 的写入与回读；工具临时预览也不能替代“上传 CDN → 核验公网链接 → 用该链接以标准 Markdown 图片语法展示”。预览截图仅走 CDN＋Markdown，不创建 IMAGE Item 或写入画布。
上传与 CLI 写入必须由 Main Agent 完成，Subagent 只回传本地 HTML 和 `shot.py` 自检结果。
