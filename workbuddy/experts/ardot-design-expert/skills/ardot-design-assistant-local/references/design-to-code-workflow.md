# Ardot Design-to-Frontend-Code Workflow

This document covers the complete workflow for pixel-perfect conversion of .ardot design files into frontend HTML/CSS/JS code. It applies to slide presentations, landing pages, showcase pages, and other multi-page/multi-screen designs.

## Workflow Overview

```markdown
Phase 1: Design Analysis (read design file structure and style data)
    ↓
Phase 2: Asset Export (export image and SVG vector resources)
    ↓
Phase 3: Code Generation (HTML structure + CSS styles + JS interactions)
    ↓
Phase 4: Verification & Preview (local server preview and comparison)
```

---

## Phase 0: Platform Clarification (MANDATORY)

Before calling any Ardot tool, confirm the output strategy with the user through a structured multiple-choice dialog. Free-form questions are **forbidden** in this phase — always present concrete options. **Asking and building happen in the same turn**: an unanswered question or a single-turn environment never blocks a first pass (see rule 3 and `agents/ardot-design-expert.md` **Assume-and-Build**).

### Default Strategy (Highest Priority)

**The default and ALWAYS preferred output is a single self-contained HTML file** (one `.html` file with inline `<style>` and `<script>`, external assets only for exported images/SVGs). Unless the user explicitly opts into a framework or multi-file structure, you MUST default to single-HTML output.

### Mandatory Rules

1. **MUST use the AskUserQuestion tool when it exists** — never output the questions as plain text. If the host has no such tool or the session is single-turn, skip straight to rule 3's default combination.
2. **Ask all questions in a single call**: content source / use case / visual style / page count / (...).
3. **缺答不阻塞（与 Assume-and-Build 一致）** — 用户未回答 / 单轮环境 / 只说了"做个页面"时，一律取 **Recommended 默认组合**（单 HTML 文件 + 跟随设计稿原始画布 + 保留原画布等比缩放；技术栈按用户项目推断，项目为空时取单 HTML），开头用一行声明假设（≤3 条），**同一轮继续进 Phase 1**。do NOT silently fall back to "use Free creation if unsure". 唯一例外：用户明确说「先别做，先问我」时才停等。
4. **After the AskUserQuestion call**, supplement with a one-line note describing your assumptions / recommendation rationale, then keep building in the same turn with the recommended defaults already applied — never end a turn with only questions.

### Step 0.1: Ask via Multiple-Choice Questions (MANDATORY)

You MUST use the tool (or the platform's equivalent structured-options UI) to present the following questions. **Do NOT ask these as free-text questions.** Each question must list explicit options with the recommended default clearly marked.

Ask the following four questions in a single batch:

**Q1. Output format?** (single-select)
- `单 HTML 文件（推荐 / 默认）` — one self-contained `.html` with inline CSS & JS
- `多文件 Web（HTML + 独立 CSS/JS）`
- `React 项目`
- `Vue 项目`
- `微信小程序`
- `Flutter`
- `React Native`
- `SwiftUI`
- `Jetpack Compose`
- `其他（请说明）`

**Q2. Target device / viewport?** (single-select)
- `跟随设计稿原始画布（推荐 / 默认）`
- `Desktop 1920×1080`
- `Desktop 1440×900`
- `iPad 1024×768`
- `Mobile iOS (375×812)`
- `Mobile Android (360×800)`

**Q3. Canvas strategy?** (single-select)
- `保留原始像素画布 + 等比缩放（推荐 / 默认，最像设计稿）`
- `自适应目标设备宽度（响应式重排）`
- `固定像素，不缩放`

**Q4. Stack details** (only show when Q1 is NOT `单 HTML 文件`; otherwise skip)
- Language: `TypeScript` / `JavaScript`
- Styling: `Tailwind` / `CSS Modules` / `SCSS` / `原生 CSS`
- UI library: `无` / `Ant Design` / `Material UI` / `其他`
- Output directory: ask user to specify path

### Step 0.2: Confirm and Lock Decisions

After collecting answers:

1. Summarize the locked decisions in **one line**, e.g.:
   > 已确认：单 HTML 文件 · 跟随设计稿原始画布 · 保留原画布 + 等比缩放。
2. Proceed to Phase 1 in the **same turn** with the recommended defaults unless the user explicitly says "先别做 / 先问我"; if the user did answer with other options, use their choices.
3. If the user replies "随便" / "你决定" / 未明确选择 — apply the **default combination**: `单 HTML 文件 + 跟随设计稿原始画布 + 保留原画布 + 等比缩放`, restate it in one line, and continue to Phase 1.
4. **A missing or ambiguous answer is NOT a blocker** — proceed to Phase 1 with ≤3 stated assumptions, matching **Assume-and-Build** in `agents/ardot-design-expert.md`. Only an explicit "先别做，先问我" stops the flow.
5. If the user later changes their mind, re-run Step 0.1 for the affected questions only.

### Single-HTML Output Rules (when Q1 = 单 HTML 文件)

When the default single-HTML path is chosen, the generated file MUST:
- Be a single `.html` containing `<!DOCTYPE html>`, `<head>` with inline `<style>`, and `<body>` with inline `<script>` if interactions exist.
- Reference exported images/SVGs via relative paths (e.g. `./assets/xxx.png`); do NOT inline base64 unless the asset is < 4 KB.
- Avoid build tools, bundlers, npm dependencies, and CDN frameworks unless the user explicitly requests them.
- Use vanilla HTML/CSS/JS only (no React/Vue/JSX).
- Be directly openable in a browser by double-clicking, with no server required.

## Phase 1: Design Analysis

### Step 1.1: Get Editor State

```markdown
fetch_editor_state() → understand canvas state, current page, top-level nodes, available components
```
Read `references/guidelines-code.md` to get code generation guidelines. (`references/guidelines-tailwind.md` optional for Tailwind)

**Key information to extract:**
- Identify each top-level frame as an independent page/slide
- Record each frame's `name`, `width`, `height`, `x`, `y`
- Understand page ordering (typically arranged left-to-right by x coordinate, top-to-bottom by y coordinate)

### Step 1.2: Scan Exportable Resources

```
scan_exportable_resources() → get all image nodes and SVG vector nodes
```

**Returns two lists:**
- `image`: nodes with image fills (export as PNG/JPEG/WEBP)
- `svg`: nodes with only vector/shape elements (export as SVG)

**Critical decision principles:**
- **Only export image nodes** (background images, scene images, character art, screenshots, etc.) — do NOT export entire slides/pages as images
- SVG decorative elements (corner decorations, dividers, icons, etc.) should be exported separately as SVG format
- Elements achievable with pure CSS (solid rectangles, gradients, simple borders) do not need exporting — reproduce them with code

### Step 1.3: Deep Read Each Page

Call separately for each page frame:

```markdown
batch_read(nodeIds: ["<frameId>"], readDepth: 10, resolveVariables: true)
```

**Read all pages in parallel** for efficiency. Extract the following key information:

| Category | Extraction Method | Purpose |
|----------|------------------|---------|
| Node hierarchy | Recursive `children` traversal | HTML DOM structure mapping |
| Layout mode | `layoutMode` (HORIZONTAL/VERTICAL/NONE) | CSS flex direction |
| Dimensions | `width`, `height` | CSS width/height |
| Positioning | `x`, `y`, `layoutPositioning` | CSS positioning method |
| Spacing | `itemSpacing`, `padding*` | CSS gap/padding |
| Alignment | `primaryAxisAlignItems`, `counterAxisAlignItems` | CSS justify/align |
| Clipping | `clipsContent` | CSS overflow |

### Step 1.4: Read Style Details

Call with `properties: [...]` for key nodes (text, decorative frames, backgrounds) to get complete styles:

```
batch_read(nodeIds: [...textIds, ...bgIds], readDepth: 0, properties: ["fills", "strokes", "effects", "cornerRadius", "opacity"])
```

**Required text node properties:**

| Property | CSS Mapping | Notes |
|----------|------------|-------|
| `fontSize` | `font-size` | Direct mapping |
| `fontName.family` | `font-family` | Note the font family name |
| `fontName.style` | `font-weight` | Regular→400, Medium→500, Bold→700 |
| `fills[0].color` | `color` | RGB 0~1 range, convert to hex |
| `letterSpacing.value` | `letter-spacing` | Note unit: PIXELS/PERCENT |
| `lineHeight` | `line-height` | AUTO or {value, unit} |
| `textAlignHorizontal` | `text-align` | LEFT/CENTER/RIGHT |
| `opacity` | `opacity` | Node-level opacity |
| `textAutoResize` | Affects wrapping behavior | HEIGHT → requires width to be set |

**Required frame/background node properties:**

| Property | CSS Mapping | Notes |
|----------|------------|-------|
| `fills` | `background` | SOLID→solid color, GRADIENT→gradient, IMAGE→background image |
| `fills[].opacity` | Fill opacity | Different from node opacity |
| `opacity` | `opacity` | Node-level opacity, affects entire element including children |
| `strokes` | `border` | Color, weight, position |
| `cornerRadius` | `border-radius` | |
| `effects` | `box-shadow`/`filter` | DROP_SHADOW/BLUR |
| `clipsContent` | `overflow: hidden` | |

### Step 1.5: Screenshot Each Page

```
capture_screenshot({fileUrl, nodeIds: ["<frameId>", ...]}) → 下载返回 URL 并 Read 图片，一次拿到全部页面视觉参考
```

**Screenshot all pages in parallel.** Carefully analyze screenshots to understand:
- Overall color tone and atmosphere
- Element layering relationships
- Image positioning and cropping behavior
- Decorative element visual effects

---

## Phase 2: Asset Export

### Step 2.1: Create Output Directories

```bash
mkdir -p <project>/assets/images <project>/assets/svg
```

### Step 2.2: Export Image Assets

```
export_nodes(nodeIds: [...imageNodeIds], outputDir: "<project>/assets/images", format: "png", scale: 1)
```

**Key rules:**
- For SVG format there is no limit on the number of nodes per call. 
- For image formats (PNG/JPEG/WEBP), it is recommended to export no more than 5 nodes per batch, split into batches if exceeding
- Only export nodes from the `image` list returned by `scan_exportable_resources`
- **Do NOT export entire slide/page frames** — only export image nodes within them (backgrounds, scenes, etc.)
- Use `scale: 1` for background images (original size is sufficient; larger sizes slow down loading)
- Use `scale: 2` for small icons/graphics to maintain clarity
- If an image node export fails, reduce batch size and retry

### Step 2.3: Export SVG Vector Assets

call `export_nodes` with parameters (nodeIds: [...svgNodeIds], outputDir: "<project>/assets/svg", format: "svg")

**SVG export rules:**
- SVG always uses 1x scale (unaffected by the scale parameter)
- Suitable for SVG export: corner decorations, dividers, icons, emblems, arrows, etc.
- Not suitable for SVG export: nodes with image fills, complex lighting effects

### Step 2.4: Exported File Paths

`export_nodes` generates a unique filename for each export in the form `{safeFileName}-{timestamp}.{ext}`, e.g., `2_5-20260721_123456789.svg`.
The timestamp and final path are generated at runtime. **You MUST use the exact `nodeId → path` mapping returned by `export_nodes`; never guess, reconstruct, or hardcode a filename from the node ID.**
When generating project-relative URLs or imports, derive them from the returned path relative to the project root and preserve the returned basename exactly:

```html
<!-- Use the exact basename returned by export_nodes -->
<img src="assets/svg/<returned-svg-basename>" alt="">
```

---

### Step 2.5: Naming Conventions

`export_nodes` auto-generates each filename from the node ID and appends a **timestamp** to avoid overwrites (e.g. `2_5-1735689600000.svg`). **Never derive a filename from the node ID yourself** — always use the exact path / basename the tool returned; a hand-built name will 404.

It is recommended to preserve semantic names in code via comments or variable names for maintainability:

```html
<!-- Corner Decor Top Left -->
<img src="assets/svg/2_5-1735689600000.svg" alt="">
```

---

## Phase 3: Code Generation

### Step 3.1: Project Structure

```markdown
<project>/
├── index.html          # Main page
├── style.css           # Stylesheet
├── script.js           # Interaction logic
└── assets/
    ├── images/         # PNG/JPEG images
    └── svg/            # SVG vectors
```

For complex projects, expand to:
```markdown
├── css/
│   ├── reset.css
│   ├── variables.css   # CSS variables
│   ├── slides.css      # Per-page styles
│   └── nav.css         # Navigation styles
├── js/
│   ├── main.js
│   └── slide-nav.js
```

### Step 3.2: CSS Variable Extraction

use `fetch_variables()` to extract variables from the design.
Extract frequently reused colors, fonts, etc. from the design and define as CSS variables:

```css
:root {
  /* Converted from fills[0].color RGB 0~1 values */
  --bg: #0D0A0F;           /* r:0.05, g:0.04, b:0.06 */
  --gold: #D4AF37;         /* r:0.83, g:0.69, b:0.22 */
  --white: #FFFFFF;
  --gray: #A0A0A0;         /* r:0.63, g:0.63, b:0.63 */
  --dark-gray: #666666;    /* r:0.40, g:0.40, b:0.40 */
}
```

**Color conversion formula:** `hex = Math.round(floatValue * 255).toString(16)`

### Step 3.3: Design-to-CSS Mapping Rules

#### Layout Mapping

| Ardot Property | CSS Property | Conversion Notes |
|---------------|-------------|-----------------|
| `layoutMode: "HORIZONTAL"` | `display: flex; flex-direction: row;` | |
| `layoutMode: "VERTICAL"` | `display: flex; flex-direction: column;` | |
| `layoutMode: "NONE"` | `position: relative;` (children use absolute) | |
| `itemSpacing` | `gap` | Direct pixel mapping |
| `primaryAxisAlignItems: "CENTER"` | `justify-content: center;` | |
| `primaryAxisAlignItems: "SPACE_BETWEEN"` | `justify-content: space-between;` | |
| `counterAxisAlignItems: "CENTER"` | `align-items: center;` | |
| `layoutGrow: 1` | `flex: 1;` | |
| `width: "fill_container"` | `flex: 1;` or `width: 100%;` | Context-dependent |
| `height: "hug_contents"` | `height: auto;` or `height: fit-content;` | |
| `clipsContent: true` | `overflow: hidden;` | |
| `padding: [top, right, bottom, left]` | `padding` | |

#### Text Mapping

| Ardot Property | CSS Property |
|---------------|-------------|
| `fontSize: 96` | `font-size: 96px;` |
| `fontWeight: "700"` | `font-weight: 700;` |
| `letterSpacing: {value: 24, unit: "PIXELS"}` | `letter-spacing: 24px;` |
| `lineHeight: {value: 36, unit: "PIXELS"}` | `line-height: 36px;` |
| `lineHeight: {unit: "AUTO"}` | (omit or `line-height: normal;`) |
| `textAlignHorizontal: "CENTER"` | `text-align: center;` |

#### Fill/Background Mapping

| Ardot Fill Type | CSS Implementation |
|----------------|-------------------|
| `type: "SOLID"` | `background-color: #hex;` |
| `type: "IMAGE"` + `scaleMode: "FILL"` | `background-image` or `<img>` + `object-fit: cover;` |
| `type: "GRADIENT_LINEAR"` | `background: linear-gradient(...)` |
| `type: "GRADIENT_RADIAL"` | `background: radial-gradient(...)` |
| Node `opacity: 0.35` with IMAGE fill | Set `opacity: 0.35;` on the wrapper container |

**Gradient conversion details:**

`gradientTransform: [[0, -1, 1], [1, 0, 0]]` represents a bottom-to-top direction.

Common gradientTransform to CSS direction mapping:
- `[[0, -1, 1], [1, 0, 0]]` → `linear-gradient(to top, ...)`
- `[[1, 0, 0], [0, 1, 0]]` → `linear-gradient(to right, ...)`
- `[[0, 1, 0], [-1, 0, 1]]` → `linear-gradient(to bottom, ...)`

In gradientStops, `color.a` controls color transparency, and `position` corresponds to the percentage position in CSS.

### Step 3.4: HTML Structure Generation

**Principle: Preserve the design's layer hierarchy**

```markdown
Design Frame Hierarchy     →    HTML Hierarchy
─────────────────────      ────────────────────
Slide 01 - Cover           <section class="slide slide-01">
  ├── Hero Background        <div class="hero-bg"><img></div>
  ├── Top Gradient           <div class="gradient-top"></div>
  ├── Center Content         <div class="center-content">
  │   ├── Subtitle Top          <p class="subtitle-top">...</p>
  │   ├── Main Title            <h1 class="main-title">...</h1>
  │   └── Tagline              <p class="tagline">...</p>
  └── Bottom Info            <div class="bottom-info">...</div>
```

**Naming rules:**
- Convert the design's `name` property to CSS class names (CamelCase to kebab-case)
- e.g., `"Center Content"` → `.center-content`
- e.g., `"Hero Background"` → `.hero-bg`

**Image references:**
- Image fill nodes → use the **exact PNG path / basename returned by `export_nodes`**
- SVG decorative nodes → use the **exact SVG path / basename returned by `export_nodes`**
- Never derive an exported filename from the node ID; preserve the runtime-generated timestamp
- Pure CSS elements (gradients, solid rectangles) → no images needed, implement with CSS

### Step 3.5: Multi-Page/Slide Transition Effects

For slide-style designs, implement page transition effects:

**HTML structure:**
```html
<div class="slides-wrapper">
  <section class="slide slide-01">...</section>
  <section class="slide slide-02">...</section>
  ...
</div>
<div class="nav-controls">
  <button class="prev-btn">‹</button>
  <div class="slide-indicators">...</div>
  <button class="next-btn">›</button>
</div>
```

**CSS transition animation:**
```css
.slide {
  position: absolute;
  width: 1920px; height: 1080px;
  opacity: 0;
  transition: opacity 0.8s ease, transform 0.8s ease;
  pointer-events: none;
}
.slide.active { opacity: 1; pointer-events: auto; z-index: 2; }
.slide.prev { opacity: 0; transform: translateX(-100px) scale(0.95); }
.slide.next { opacity: 0; transform: translateX(100px) scale(0.95); }
```

**JS interaction key points:**
- Keyboard navigation (←/→, ↑/↓, Space, PageUp/PageDown)
- Mouse wheel navigation (with throttle/debounce)
- Touch swipe navigation (mobile support)
- Dot indicator click-to-jump
- Responsive window scaling (preserve original design aspect ratio)

**Responsive scaling core logic:**
```javascript
const scale = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
const offsetX = (window.innerWidth - 1920 * scale) / 2;
const offsetY = (window.innerHeight - 1080 * scale) / 2;
slide.style.transform = `scale(${scale})`;
slide.style.left = offsetX + 'px';
slide.style.top = offsetY + 'px';
slide.style.transformOrigin = 'top left';
```

---

## Phase 4: Verification & Preview

> **前置判断（上游 5.8.x 新增约束）**：宿主若**没有**本地服务 / 浏览器预览能力（或明确禁止起服务），**不要**为了"跑起来看看"而启动 dev server、也不要用臆想的截图冒充预览。
> 此时降级为：静态打开生成的 HTML（依赖 CDN 的改用相对资源）→ 读关键节点的 computed style / 截图工具可得就用 → 其余按 4.3 标注「低置信度、未渲染验证」。
> 有本地服务能力时，按下面 4.1–4.3 完整执行——**双证据终验不可省**。

### Step 4.1: Start Local Server

```bash
cd <project> && python3 -m http.server <port>
```

Or using Node.js:
```bash
npx serve <project> -p <port>
```

### Step 4.2: Preview and Compare

Start a local preview server and open it in the IDE's built-in browser, then compare page-by-page against design screenshots. Use `start_preview_server` (from the frontend_tools MCP) to serve the project, or fall back to `python3 -m http.server <port>` in `<project>` and open the returned URL:

**Checklist:**
- [ ] Background colors/images are correct
- [ ] Text content, size, color, and spacing match exactly
- [ ] Layout and alignment match the design (flex direction, alignment mode)
- [ ] Images load correctly with proper cropping (object-fit: cover)
- [ ] Decorative elements (SVG corner ornaments, dividers) are correctly positioned and sized
- [ ] Gradient directions and colors are correct
- [ ] Opacity effects are faithfully reproduced
- [ ] Page transition interactions are smooth
- [ ] Window scaling maintains correct proportions
- [ ] No unexpected horizontal scrollbar / container not overflowing the viewport (focus on full-width containers with padding, e.g. scroll-view, content wrapper)

### Step 4.3: 双证据终验（声明值 × 渲染像素）

设计转码的终验**不能只靠「起服务 + 肉眼看截图」**。必须交叉比对三段证据：

1. **设计节点声明值**：`batch_read(..., {resolveVariables: true})` 取关键节点的解析填充 / 字号 / 间距（变量已展开的计算值）。
2. **设计侧实际像素**：`capture_screenshot` 导出设计节点 + Pillow 程序化取色（无视觉能力时的唯一可靠 B 路）。
3. **生成代码的实际渲染**：本地服务截图，或读取运行态 computed style / 像素。

三段一致才判「还原达标」。**变量绑定失效、字体回退、父级裁剪 / 透明度叠加**等只在像素层暴露的问题，若仅比对节点声明值会漏判——必须靠像素采样捕获（方法论见 `code-review-workflow.md` 模式 B）。无视觉能力时，改用 Python + Pillow 对设计与代码两侧分别取色比对，**禁止仅凭「节点数据相同」下「已还原」结论**；单源取证须标「低置信度」。

---

## Lessons Learned & Best Practices

### Parallelization Strategy

The following steps throughout the workflow should be parallelized whenever possible for significant efficiency gains:
- All pages' `batch_read` calls in parallel
- All pages' `capture_screenshot` calls in parallel
- Text node and frame node `batch_read(..., properties: [...])` reads in parallel
- Image and SVG exports in parallel batches

### Image Export Strategy

- **Only export image nodes**: Use `scan_exportable_resources` to identify which nodes are images
- **Do NOT export entire slides**: Slides are composed of images + text + decorations; exporting the whole slide as an image loses editability
- **Batch exports**: `export_nodes` supports max 10 nodes per call; 5 per batch is more stable in practice
- **Create directories first**: Ensure target directories exist before exporting; otherwise exports may fail
- **Retry on failure**: Reducing batch size and retrying usually resolves export failures

### Color Value Conversion

Design files use 0~1 float values for colors; these must be converted to CSS hex values:

```javascript
function rgbToHex(r, g, b) {
  return '#' + [r, g, b].map(v => 
    Math.round(v * 255).toString(16).padStart(2, '0')
  ).join('').toUpperCase();
}
// Example: {r: 0.831, g: 0.686, b: 0.216} → #D4AF37
```

### Common Opacity Handling

Design files contain two types of opacity:
1. **Node opacity**: e.g., background image frame `opacity: 0.35`, affects the entire element → CSS `opacity: 0.35`
2. **Fill opacity**: e.g., `fills[0].opacity: 0.8`, affects only the fill → CSS `rgba()` or opacity on the fill
3. **Gradient color alpha**: e.g., `color.a: 0`, controls gradient endpoint transparency → CSS `rgba(r, g, b, 0)`

### Absolute Positioning Elements

In frames with `layoutMode: "NONE"` or children has `layoutPosition: "ABSOLUTE"`, use `x`, `y` for absolute positioning:

```css
.parent { position: relative; }
.child {
  position: absolute;
  left: <x>px;
  top: <y>px;
  width: <width>px;
  height: <height>px;
}
```

### Box Model & Overflow Pitfall (critical)

Any element with `width: 100%` / `max-width` plus `padding` or `border` must declare `box-sizing: border-box;`. Otherwise the rendered width equals the specified width plus padding plus border, which overflows the parent container — typically surfacing as a **horizontal scrollbar** on the page or clipped child elements.

- **Preferred:** add a one-time global fallback at the global stylesheet entry point:
  ```css
  *, *::before, *::after { box-sizing: border-box; }
  ```
- If you cannot control the global stylesheet, declare `box-sizing: border-box;` explicitly on every container that carries padding/border.
- When a child centers itself with `max-width` (e.g. `margin: 0 auto`) and the parent also adds left/right padding, the parent must use `border-box`; otherwise the combined width exceeds 100% and overflows.

### Gradient Overlay Common Patterns

Designs frequently use gradient overlays to enhance text readability:

```css
/* Top-down gradient darkening */
.gradient-top {
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 400px;
  background: linear-gradient(to bottom, var(--bg), transparent);
}

/* Left-side gradient darkening (for text overlaid on images) */
.dark-overlay-left {
  position: absolute;
  top: 0; left: 0;
  width: 900px; height: 100%;
  background: linear-gradient(to right, rgba(13, 10, 15, 0.95), transparent);
}
```

### Letter Spacing Handling

The `letterSpacing` unit in design files can be `PIXELS` or `PERCENT`:
- `PIXELS` → use directly as `letter-spacing: <value>px`
- `PERCENT` → convert to `letter-spacing: <value/100>em`

### Decorative Border Lines Implementation

Double-line borders in design files are often implemented with two RECTANGLE nodes; CSS can use `::before`/`::after` pseudo-elements:

```css
.border-decor-top::before {
  content: '';
  position: absolute;
  top: 0; left: 0;
  width: 100%; height: 2px;
  background: var(--gold);
}
.border-decor-top::after {
  content: '';
  position: absolute;
  top: 4px; left: 60px;
  width: calc(100% - 120px); height: 1px;
  background: rgba(212, 175, 55, 0.3);
}
```

---

## Troubleshooting

| Issue | Cause | Solution |
|-------|-------|----------|
| Image export fails | Batch too large or directory missing | Run `mkdir -p` first; reduce to 5 per batch |
| Text styles don't match | 未读取完整文本属性 | 用 `batch_read(nodeIds: [...], properties: ["characters","fontSize","fontName","fontWeight","lineHeight","letterSpacing","textAlignHorizontal","fills"])` 重新读取文本节点 |
| Gradient direction wrong | gradientTransform misinterpreted | Cross-reference with the mapping table |
| Opacity stacking anomaly | Node opacity and fill opacity confused | Handle the two opacity types separately |
| Layout misaligned | Flex property mapping error | Verify primaryAxis/counterAxis mapping |
| Horizontal scrollbar / container overflows viewport | `width:100%` + `padding` without `box-sizing:border-box`; or child `max-width` + parent padding sum > 100% | Add `box-sizing:border-box` to the container; verify child width + parent padding ≤ viewport width |
| SVG not displaying | Path error or viewBox issue | Check export path and SVG content |
| Responsive scaling offset | transformOrigin set incorrectly | Ensure it is set to `top left` |
