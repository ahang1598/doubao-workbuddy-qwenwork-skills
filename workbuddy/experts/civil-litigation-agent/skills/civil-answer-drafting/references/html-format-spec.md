# HTML 排版规范（html-format-spec.md）

> 本文件定义 civil-answer-drafting 技能 HTML 输出格式的完整排版规范。
> v8.3.0 新增。当 `render_format=html` 或 `both` 时，答辩状草稿（输出A）按本规范生成 HTML 格式。
>
> **样式书写方式**：所有排版格式使用**内联样式**（`style="..."`）书写，直接写在对应 HTML 元素上。不使用 CSS 类名选择器（`.class`），确保 HTML 文件完全自包含，复制粘贴到任何环境均保持排版。
>
> **例外**：`@page` 打印规则和 `@media` 媒体查询无法内联，保留在 `<style>` 块中；`class="screen-only"` 仅用于配合 `@media print` 隐藏屏幕专属元素，不承载排版样式。
>
> **来源体系**：
> - [法院标准] 法发〔2016〕13号《人民法院裁判文书制作规范》、法〔2016〕221号样式8
> - [律所共识] 郑玮《法律文件格式排版指引》（安理律所）、邓龙《律师文书撰写与制作注意事项》（策略律所）
>
> **品牌壳层边界**：本文件是**正式诉讼文书**排版规范，优先于 `skills/civil-litigation/references/html-output-style-spec.md`。暖纸底、中文衬线标题、墨色壳层等品牌样式**不适用于正式文书**——本文件规定的版心、字体、字号、边距与页码是文书格式要求，改版不得改动。品牌规范只约束非正式文书的 HTML 交付物（可视化页、分析报告、案件概览）。

---

## 1. 页面布局

### 1.1 纸张与边距

| 参数 | 值 | 来源 |
|------|-----|------|
| 纸张 | A4 纵向 | 法院标准 |
| 上边距 | 37mm | 法院标准 |
| 下边距 | 35mm | 法院标准 |
| 左边距 | 28mm | 法院标准 |
| 右边距 | 26mm | 法院标准 |
| 版心 | 156mm × 225mm | 法院标准 |

### 1.2 @page 打印规则

> `@page` 无法内联，保留在 `<style>` 块中。

```html
<style>
@page {
  size: A4 portrait;
  margin: 37mm 26mm 35mm 28mm;
}
@page :first {
  @top-left { content: none; }
  @top-right { content: none; }
  @bottom-center { content: none; }
}
</style>
```

---

## 2. 字体字号

### 2.1 字体降级链

| 用途 | 主字体 | 降级链 |
|------|--------|--------|
| 标题 | 方正小标宋简体 | 小标宋体, 黑体, 宋体, serif |
| 正文 | 仿宋_GB2312 | 仿宋, 楷体, 宋体, serif |
| 一级标题 | 黑体 | 黑体, 宋体, serif |
| 二级标题 | 楷体_GB2312 | 楷体, 宋体, serif |
| 三四级标题 | 仿宋_GB2312 | 仿宋, 宋体, serif |
| 页眉 | 宋体 | 宋体, serif |
| 页脚/页码 | 宋体 | 宋体, serif |

> **降级原理**：用户系统不一定安装"方正小标宋简体"等专用字体，按降级链依次回退，确保排版不崩溃。

### 2.2 字号速查表

| 用途 | 字号 | pt值 | 行距 | 每页行数 | 每行字数 | 适用场景 |
|------|------|------|------|----------|----------|----------|
| 标题 | 二号 | 22pt | — | — | — | 文书标题 |
| 正文（法院严格） | 三号 | 16pt | 28.5磅 | 22行 | 28字 | 严格按法院标准 |
| 正文（律所常用） | 四号 | 14pt | 24磅 | 26行 | 32字 | **默认，律所实务最常用** |
| 正文（复杂案件） | 小四 | 12pt | 22磅 | 30行 | 38字 | 复杂案件/长篇答辩 |

### 2.3 内联样式字体写法

各用途对应的 `font-family` 内联样式值：

| 用途 | style 属性写法 |
|------|---------------|
| 标题 | `style="font-family:'方正小标宋简体','小标宋体','黑体','宋体',serif;"` |
| 正文 | `style="font-family:'仿宋_GB2312','仿宋','楷体','宋体',serif;"` |
| 一级标题 | `style="font-family:'黑体','宋体',serif;"` |
| 二级标题 | `style="font-family:'楷体_GB2312','楷体','宋体',serif;"` |
| 页眉 | `style="font-family:'宋体',serif;"` |

> **写法要点**：字体名含空格或中文时用单引号包裹（如 `'方正小标宋简体'`），多个字体用逗号分隔，最后一律以 `serif` 收尾。

---

## 3. 段落格式

### 3.1 缩进与间距

| 参数 | 值 | 说明 |
|------|-----|------|
| 首行缩进 | 2 字符（2em） | 所有正文段落 |
| 段前间距 | 0 | — |
| 段后间距 | 0 | — |
| 1-2 级标题间 | 空一行 | margin-top: 1em |

### 3.2 强调方式

| 方式 | 允许 | 说明 |
|------|------|------|
| 加粗 | ✅ | 用于关键词、当事人称谓 |
| 加粗下划线 | ✅ | 用于特别强调 |
| 斜体 | ❌ | 禁止使用斜体 |
| 下划线（非加粗） | ❌ | 法律文书不使用 |

### 3.3 内联样式段落写法

正文段落：

```html
<p style="text-indent:2em;margin:0;line-height:24pt;font-family:'仿宋_GB2312','仿宋','楷体','宋体',serif;font-size:14pt;">正文内容</p>
```

---

## 4. 页眉页脚

### 4.1 页眉

| 参数 | 值 |
|------|-----|
| 内容左侧 | 当事人地位 + 全称（如"答辩人：张三"） |
| 内容右侧 | 案号（如"（2025）粤0305民初1234号"） |
| 字体 | 宋体 五号（10.5pt） |
| 颜色 | 灰色（#808080） |
| 分隔线 | 细线（1px solid #808080） |
| 首页 | 不显示页眉 |

### 4.2 页脚/页码

| 参数 | 值 |
|------|-----|
| 格式 | 第 1/N 页 |
| 字体 | 宋体/Times New Roman 五号（10.5pt） |
| 位置 | 底部居中 |
| 首页 | 不显示页码 |

### 4.3 页眉内联样式写法

```html
<div class="screen-only" style="display:flex;justify-content:space-between;align-items:center;font-family:'宋体',serif;font-size:10.5pt;color:#808080;border-bottom:1px solid #808080;padding-bottom:2pt;margin-bottom:1em;">
  <span style="text-align:left;">答辩人：{{RESPONDENT_NAME}}</span>
  <span style="text-align:right;">{{CASE_NUMBER}}</span>
</div>
```

> **`class="screen-only"` 说明**：此 class 仅配合 `<style>` 中的 `@media print { .screen-only { display: none; } }` 实现打印时隐藏，不承载排版样式。

> **浏览器兼容**：`@page` 的 `@top-left` 等边距区域仅在打印时生效（Chrome 支持有限）。HTML 在线预览时，页眉页脚通过上述内联样式模拟显示；打印/PDF 导出时由 `@page` 规则控制。

---

## 5. 文书结构内联样式

### 5.1 标题

```html
<h1 style="font-family:'方正小标宋简体','小标宋体','黑体','宋体',serif;font-size:22pt;font-weight:bold;text-align:center;text-indent:0;margin:0.5em 0 1em 0;line-height:1.5;">民事答辩状</h1>
```

### 5.2 当事人信息

| 主体类型 | 格式 | 示例 |
|----------|------|------|
| 自然人 | 首行缩进2字符，连续书写 | 答辩人：张三，男，1985年6月15日出生，汉族，住广东省深圳市南山区XXX，公民身份号码：440305198506XXXXXX，联系电话：138XXXX1234 |
| 法人/组织 | 首行缩进2字符，分行列出 | 答辩人：深圳市XXX科技有限公司，统一社会信用代码：91440300XXXXXXXXXX，住所地：广东省深圳市福田区XXX，法定代表人：李四，总经理，联系电话：0755-XXXXXXXX |

> "答辩人"/"原告"等当事人地位标签可加粗。

```html
<p style="text-indent:2em;margin:0.3em 0;line-height:24pt;"><span style="font-weight:bold;">答辩人</span>（被告）：张三，男，...</p>
```

### 5.3 答辩声明

```html
<p style="text-indent:2em;margin-top:1em;margin-bottom:1em;">就原告XXX诉被告XXX……一案，提出答辩如下：</p>
```

### 5.4 答辩请求

- 标签"答辩请求"加粗
- 逐项使用中文数字编号（一、二、三）

```html
<h2 style="font-family:'黑体','宋体',serif;font-weight:bold;font-size:14pt;text-indent:2em;margin:1em 0 0.3em 0;">答辩请求</h2>
<ol style="text-indent:2em;margin:0;padding:0;list-style:none;counter-reset:request-counter;">
  <li style="text-indent:2em;margin:0.2em 0;counter-increment:request-counter;">请求内容一</li>
</ol>
```

### 5.5 事实与理由

- 标签"事实与理由"加粗
- 争点按分章编号：（一）（二）（三）
- 子项编号：1. 2. 3.
- "综上所述"收束段

```html
<!-- 分章标题 -->
<h3 style="font-family:'黑体','宋体',serif;font-weight:bold;font-size:14pt;text-indent:2em;margin:0.8em 0 0.2em 0;">（一）关于……</h3>

<!-- 子项标题 -->
<h4 style="font-family:'楷体_GB2312','楷体','宋体',serif;font-weight:normal;font-size:14pt;text-indent:2em;margin:0.5em 0 0.2em 0;">1. ……</h4>

<!-- 正文段落 -->
<p style="text-indent:2em;margin:0.2em 0;text-align:justify;">正文内容</p>

<!-- 综上所述 -->
<h3 style="font-family:'黑体','宋体',serif;font-weight:bold;font-size:14pt;text-indent:2em;margin:0.8em 0 0.2em 0;">综上所述</h3>
```

### 5.6 此致/法院名称

| 参数 | 值 |
|------|-----|
| "此致" | 缩进 2 字符 |
| 法院名称 | 顶格 |

```html
<p style="text-indent:2em;margin-top:1.5em;margin-bottom:0;">此致</p>
<p style="text-indent:0;margin:0;line-height:24pt;">广东省深圳市南山区人民法院</p>
```

### 5.7 附件

- 首行缩进
- 编号列明

```html
<div style="margin-top:0.5em;">
  <p style="text-indent:2em;font-weight:bold;margin:0.5em 0 0.2em 0;">附：</p>
  <ol style="text-indent:2em;margin:0;padding:0;list-style:none;counter-reset:attach-counter;">
    <li style="text-indent:2em;margin:0.1em 0;counter-increment:attach-counter;">附件一</li>
  </ol>
</div>
```

### 5.8 落款

- 靠右对齐
- 日期使用汉字（"二〇二五年八月二十一日"）
- "〇"不使用"零"

```html
<div style="text-align:right;margin-top:2em;">
  <p style="text-indent:0;margin:0.2em 0;">答辩人：张三</p>
  <p style="text-indent:0;margin:0.2em 0;"><span style="font-family:'仿宋_GB2312','仿宋','楷体','宋体',serif;">二〇二五年八月二十一日</span></p>
</div>
```

### 5.9 [注N] 引用

```html
<sup style="font-size:0.7em;vertical-align:super;color:#666;font-family:'宋体',serif;font-weight:normal;text-decoration:none;">[注1]</sup>
```

### 5.10 分隔线

```html
<hr style="border:none;border-top:1px solid #000;margin:1.5em 0;">
```

---

## 6. 标点与数字

| 规则 | 正确 | 错误 |
|------|------|------|
| 中文全角标点 | ，。；："" | ,.;:\"\" |
| 案号阿拉伯数字 | （2025）粤0305民初1234号 | （二〇二五）粤〇三〇五民初一二三四号 |
| 落款日期汉字 | 二〇二五年八月二十一日 | 2025年8月21日 |
| 法条序号汉字 | 第一百二十二条 | 第122条 |
| 编号顿号 | 一、二、三 | 一. 二. 三. |

---

## 7. 元素内联样式速查表

| 元素/用途 | 完整 style 属性 |
|-----------|----------------|
| `<body>` | `style="margin:0;padding:0;font-family:'仿宋_GB2312','仿宋','楷体','宋体',serif;font-size:14pt;line-height:24pt;color:#000;background:#fff;"` |
| `<article>` 文书根容器 | `style="max-width:156mm;margin:0 auto;padding:0;"` |
| `<h1>` 文书标题 | `style="font-family:'方正小标宋简体','小标宋体','黑体','宋体',serif;font-size:22pt;font-weight:bold;text-align:center;text-indent:0;margin:0.5em 0 1em 0;line-height:1.5;"` |
| `<p>` 当事人信息 | `style="text-indent:2em;margin:0.3em 0;line-height:24pt;"` |
| `<span>` 当事人地位标签 | `style="font-weight:bold;"` |
| `<p>` 答辩声明 | `style="text-indent:2em;margin-top:1em;margin-bottom:1em;"` |
| `<h2>` 答辩请求/事实与理由 | `style="font-family:'黑体','宋体',serif;font-weight:bold;font-size:14pt;text-indent:2em;margin:1em 0 0.3em 0;"` |
| `<h3>` 分章标题 | `style="font-family:'黑体','宋体',serif;font-weight:bold;font-size:14pt;text-indent:2em;margin:0.8em 0 0.2em 0;"` |
| `<h4>` 子项标题 | `style="font-family:'楷体_GB2312','楷体','宋体',serif;font-weight:normal;font-size:14pt;text-indent:2em;margin:0.5em 0 0.2em 0;"` |
| `<p>` 正文段落 | `style="text-indent:2em;margin:0.2em 0;text-align:justify;"` |
| `<p>` 此致 | `style="text-indent:2em;margin-top:1.5em;margin-bottom:0;"` |
| `<p>` 法院名称 | `style="text-indent:0;margin:0;line-height:24pt;"` |
| `<div>` 落款区 | `style="text-align:right;margin-top:2em;"` |
| `<p>` 落款内段落 | `style="text-indent:0;margin:0.2em 0;"` |
| `<span>` 日期文本 | `style="font-family:'仿宋_GB2312','仿宋','楷体','宋体',serif;"` |
| `<sup>` [注N] | `style="font-size:0.7em;vertical-align:super;color:#666;font-family:'宋体',serif;font-weight:normal;text-decoration:none;"` |
| `<hr>` 分隔线 | `style="border:none;border-top:1px solid #000;margin:1.5em 0;"` |
| `<div>` 页眉 | `style="display:flex;justify-content:space-between;align-items:center;font-family:'宋体',serif;font-size:10.5pt;color:#808080;border-bottom:1px solid #808080;padding-bottom:2pt;margin-bottom:1em;"` |

> **使用方式**：生成 HTML 时，直接将上表中的 `style` 属性值复制到对应 HTML 元素上。无需定义 CSS 类名。

---

## 8. 模板占位符

HTML 模板中使用以下占位符，由技能在生成时替换为实际内容：

| 占位符 | 替换内容 | 来源 |
|--------|----------|------|
| `{{DOC_TITLE}}` | 文书标题 | hearing_stage 路由 |
| `{{RESPONDENT_INFO}}` | 答辩人信息 | parties.respondent |
| `{{OPPONENT_LABEL}}` | 对方称谓 | hearing_stage 路由 |
| `{{OPPONENT_INFO}}` | 对方当事人信息 | parties.plaintiff |
| `{{DECLARATION}}` | 答辩声明 | hearing_stage 路由 |
| `{{REQUESTS}}` | 答辩请求 | Phase 4 生成 |
| `{{FACTS_AND_REASONS}}` | 事实与理由 | Phase 4 生成 |
| `{{COURT_NAME}}` | 受诉法院 | court 参数 |
| `{{SIGNATURE_NAME}}` | 签署人名称 | parties.respondent.name |
| `{{SUBMISSION_DATE}}` | 提交日期 | received_date 推算或留空 |
| `{{CASE_NUMBER}}` | 案号 | case_number 参数 |
| `{{ATTACHMENTS}}` | 附件列表 | 证据清单推算 |

> **占位符生成规则**：`{{REQUESTS}}`、`{{FACTS_AND_REASONS}}`、`{{ATTACHMENTS}}` 替换时，生成的 HTML 元素必须同样使用内联样式（参考 §5.4/5.5/5.7），不使用 CSS 类名。

---

## 9. 打印/PDF 导出适配

### 9.1 浏览器打印

- 用户在浏览器中打开 HTML 文件后，Ctrl+P 打印即可
- `@page` 规则自动控制 A4 页面和边距
- 字体未安装时自动降级

### 9.2 PDF 导出

推荐方式（按优先级）：

| 方式 | 命令/操作 | 说明 |
|------|-----------|------|
| 浏览器打印为 PDF | Ctrl+P → 另存为 PDF | 最简单，支持 @page |
| LibreOffice | `libreoffice --convert-to pdf` | 支持字体嵌入 |
| wkhtmltopdf | `wkhtmltopdf --page-size A4 --margin-top 37mm ...` | 命令行批量转换 |
| Prince XML | 商业方案 | 最佳排版精度 |

### 9.3 打印样式

> `@media` 规则无法内联，保留在 `<style>` 块中。

```html
<style>
@media print {
  .screen-only { display: none !important; }
  body { margin: 0; padding: 0; }
}
</style>
```

> **`.screen-only` 类**：唯一使用的 class，仅配合 `@media print` 隐藏屏幕专属元素（如页眉），不承载任何排版样式。

---

## 10. 在线预览模式

HTML 文件在浏览器中直接打开时，屏幕模式样式通过 `<style>` 中的 `@media screen` 规则控制：

```html
<style>
@media screen {
  body {
    background: #f5f5f5;
    padding: 1em;
  }
}
</style>
```

> 文书根容器 `<article>` 的 `max-width:156mm` 内联样式在屏幕和打印模式下均生效，确保版心宽度一致。

---

## 11. 与 Markdown 输出的关系

| 维度 | Markdown 输出 | HTML 输出 |
|------|---------------|-----------|
| 内容 | 相同 | 相同（内容完全一致） |
| 格式 | Markdown 标记 | HTML + 内联样式 |
| 排版 | 无排版控制 | 法院标准排版 |
| 样式方式 | N/A | 元素级 `style=""` 内联样式，不使用 CSS 类名 |
| 用途 | 律师内部审阅、编辑 | 打印/PDF 导出、提交法院 |
| [注N] 标注 | 保留 | 保留（`<sup style="...">` 内联样式） |
| 表格 | 无（叙事式） | 无（叙事式） |
| 章节分隔 | `---` | `<hr style="...">` 内联样式 |

> **关键原则**：HTML 输出不是对 Markdown 的重新排版，而是在生成阶段直接按 HTML 结构输出，确保排版精确可控。两者内容完全一致，仅渲染格式不同。所有排版样式均以内联 `style` 属性直接写在 HTML 元素上，不依赖 CSS 类名或外部样式表。
