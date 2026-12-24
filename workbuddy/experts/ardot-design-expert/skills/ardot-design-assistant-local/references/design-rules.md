---
name: design-rules
description: Single source of truth for ardot design editing — editing principles, coordinates, flexbox layout, text nodes, components/instances, colors/fills, design variables, tables, images, effects, property quick reference, troubleshooting, post-generation validation pattern, and node property schema.
metadata:
  tags: ardot, design, rules, flexbox, components, schema, validation
---

# Design Rules & Property Reference

Comprehensive rules for creating and editing .ardot designs. This is the single source of truth for editing principles, property rules, code patterns, node schema, and troubleshooting.

## Editing Principles

- After generating, validate with the schema and proceed or correct as needed.
- Use `capture_layout({parentId, problemsOnly: true})` as the **default** check. Treat `capture_screenshot` as a **scarce vision-only resource**: at most 1–2 calls after a completed batch of related edits, never after each small fix, and never if you cannot read images. Never pass `screenShotDir` — the current MCP does not have it; download the returned URL and Read the image instead.
- Be thorough — make sure all task requirements are met. Verify after finishing.
- Follow `gap` and `padding` layout properties exactly on each component (buttons, tables, cards, etc.).
- If a property is not defined, treat it as 0 — do NOT hallucinate values.
- Combine multiple changes into a single tool call when possible.
- Keep each `batch_edit` call to **maximum 25 operations**. Split complex screens by logical sections.
- Favor copying existing content and updating it, rather than generating from scratch.
- Always place created/copied screens or components in empty areas. Never overlap.
- **IMPORTANT:** Every created node must have a meaningful `name`.
- **IMPORTANT:** Always call `locate_available_space` before inserting a node on the root page.

## Planning and Validation

- Create icons as components first, then insert instances with `I(parentId, {type: "ref", ref: "iconId"})`.
- Create reusable components as building blocks before assembling the main design.
- Create reusable variables for easier theme changes.
- After assembling design JSON, perform schema validation: check required properties, value constraints, and object relationships.
- Use `batch_read` to list reusable nodes in a design system frame to understand available components.

## Coordinates

- All coordinates are relative to the parent's top-left corner.
- `x` increases to the right, `y` increases downward.
- Child coordinates are always relative to their parent.

## Flexbox Layout

- **Always prefer flexbox layout** for arranging and sizing objects.
- When inserting a new frame, always explicitly set `width` and `height` — never assume auto layout.
- **Frame defaults at creation time**: a brand-new frame is `layout: "horizontal"` with `hug_contents` sizing on both axes — but only when you don't override either field.
- **Override caveat**: as soon as you explicitly set `layout` (to `horizontal`, `vertical` or `wrap`) without also setting `width` / `height`, sizing falls back to `FIXED`, not `hug_contents`. So if you want dynamic sizing alongside an explicit `layout`, set `width` / `height` (to `fill_container` or `hug_contents`) explicitly in the same call.
- Prefer `fill_container` or `hug_contents` over hardcoded pixel values.
- When using flexbox, **x/y on children are completely ignored**. To position a child in a flexbox container, set the child's `layoutPositioning` to `ABSOLUTE` (default is `AUTO`).
- `fill_container` is only valid when parent has flexbox layout.
- `hug_contents` is only valid on a node that itself has flexbox layout.
- A parent cannot use `hug_contents` if **all** direct children use `fill_container` — circular dependency.
- Padding affects ALL children uniformly. To offset one child, wrap it in a frame with padding (no margin in flexbox).
- `layout: "none"` makes children use absolute positioning — avoid unless necessary.
- Use `primaryAxisAlignItems: "CENTER"` + `counterAxisAlignItems: "CENTER"` to center children (only works for flexbox layout).
- Use `layoutGrow: 1` to make a child fill remaining space along the primary axis.
- Use `primaryAxisAlignItems: "SPACE_BETWEEN"` to distribute children to opposite ends (only works for flexbox layout).
- **Repeating card / product grids → `layout: "wrap"`**, not manual row math. Set `gap` (horizontal) + `counterAxisSpacing` (vertical) on the grid, fixed `width` + `height: "hug_contents"` on each card. See **Wrap Grid** below.
- Setting layout to `"none"` will make all children use absolute positioning. Avoid using absolute positioning unless absolutely necessary.

### Wrap Grid (cards / product grids)

For repeating card layouts (product cards, feature cards, stat cards), use `layout: "wrap"` instead of manual row calculations:

```javascript
// Grid container — wraps cards automatically
grid = I(section, {
  type: "frame", name: "Product Grid",
  layout: "wrap",              // ⭐ CRITICAL — enables auto-wrapping
  width: "fill_container",
  height: "hug_contents",      // grows with content
  gap: 12,                     // horizontal gap between cards
  counterAxisSpacing: 12       // vertical gap between wrapped rows
})
// Cards — fixed width, hug height
card = I(grid, {
  type: "frame", name: "Product Card",
  width: 165,                  // fixed width determines when to wrap
  height: "hug_contents",      // ⭐ NEVER fixed height on cards in grid
  layout: "vertical", gap: 8
})
// Card image — fill width
cardImg = I(card, { type: "frame", width: "fill_container", height: 165 })
```

**Key rules**:
- Grid: `layout: "wrap"` + `height: "hug_contents"` (mandatory)
- Cards: fixed `width` (controls column count) + `height: "hug_contents"` (adapts to content)
- Card images: `width: "fill_container"` (stretches to card width)
- Card width formula: `(available_width - gap × (columns - 1)) / columns`

```diff
❌ Fixed height cards in grid (clips or leaves whitespace):
   card = I(grid, { width: 165, height: 240 })
✅ Hug-height cards (adapts to varying content):
   card = I(grid, { width: 165, height: "hug_contents", layout: "vertical" })
```

### Layout Code Example


```javascript
parent=I(document, {type: "frame",name: "Parent Frame", layout: "vertical", width: 1920, height: 1080})
container=I(parent, {
  type: "frame",
  name: "Content Container",
  layout: "vertical",        // or "horizontal" or "none" for absolute
  gap: 16,                    // spacing between children
  padding: 24,                // uniform padding
  primaryAxisAlignItems: "CENTER",      // main axis alignment
  counterAxisAlignItems: "CENTER",      // cross axis alignment
  width: "fill_container",
  height: "hug_contents"
})
```

## Text Nodes

- **Text has no color by default** — always set `fill` for visibility.
- For wrapping text, set **both** `textAutoResize: "HEIGHT"` **and** `width: "fill_container"` (or fixed width). Default `"WIDTH_AND_HEIGHT"` causes horizontal expansion.
- Prefer `width: "fill_container"` + `height: "hug_contents"` for auto-wrap.
- Avoid `maxLines: 1` with `textAutoResize: "HEIGHT"` unless single-line truncation is intentional.
- `textAlignHorizontal` / `textAlignVertical` align text within the bounding box (only effective when `textAutoResize` is `"HEIGHT"` or `"NONE"`).
- `textAlignHorizontal` values: `LEFT`, `RIGHT`, `CENTER`. `textAlignVertical` values: `TOP`, `CENTER`, `BOTTOM`.
- Setting `textAlignHorizontal`/`textAlignVertical` does NOT change the text bounding box position — use flexbox layout for that.
- `lineHeight`: Set `lineHeight: "AUTO"` for automatic, or `lineHeight: 22` for explicit line spacing.
- **Fonts**: `Inter` is the safe **fallback** font. Prefer the distinctive typefaces specified by the active style guide (e.g. `Geist`, `Outfit`, `Cabinet Grotesk`, `Satoshi`) — but only when they are actually available. Always call `get_available_fonts` first; if a preferred font is missing, fall back to a clean system sans-serif (Inter is an acceptable last resort). Never let a missing font abort generation. Always specify `fontName` when creating text.

### Typography Code Example

**Weight rule**: weight is controlled by `fontWeight` as a **numeric string** (`"400"`, `"700"`). Do NOT use word weights like `"bold"`. `fontName.style` (e.g. `"Bold"`) is the *named typographic cut* of the family and may also be required to select the right variant — if both are present, `fontWeight` is authoritative for the rendered weight.

```javascript
title=I("parent", {type: "text", name: "Page Title", content: "Welcome", fontSize: 32, fontName: {family: "Geist", style: "Bold"}, fontWeight: "700", fill: "#18191C", textAlignHorizontal: "LEFT", textAutoResize: "HEIGHT", width: "fill_container"})
```

## Components and Instances

> **Not in this file.** 组件 / 实例 / 变体的全部规则——实例覆盖、组件属性定义与绑定、`componentProperties` / `componentPropertyDefinitions`、Variant 切换（**是支持的，不要当受限能力拒绝**）、Composition Contract、嵌套实例改文案、隐藏可选子节点、团队库 `libraryKey`——**唯一事实来源**是 `references/component-instance.md`。改任何 `INSTANCE` / `COMPONENT` / `COMPONENT_SET` 之前先读它，本节不再重复。

## Colors and Fills、Strokes

**IMPORTANT:** if fills/strokes type is `SOLID`, color only supports `r`, `g`, `b` fields.
**IMPORTANT:** if fills/strokes type is `GRADIENT_*`, color must provide `r`, `g`, `b` and `a` fields.

```javascript
// Simple fill using hex shorthand
U("nodeId", {fill: "#FF5733"})

// Detailed fill with opacity
U("nodeId", {fills: [{type: "SOLID", color: {r: 0.25, g: 0.48, b: 0.88}, opacity: 0.85, visible: true, blendMode: "NORMAL"}]})
// Detailed stroke
U("nodeId", {strokes: [{type: "SOLID", color: {r: 0.25, g: 0.48, b: 0.88}, opacity: 1, visible: true, blendMode: "NORMAL"}], strokeWeight: 5, strokeAlign: "INSIDE"})

// Linear gradient fill
U("nodeId", {fills: [{
  type: "GRADIENT_LINEAR",
  gradientStops: [
    {color: {r: 0.2, g: 0.4, b: 1.0, a: 1}, position: 0, boundVariables: {}},
    {color: {r: 1.0, g: 0.4, b: 0.3, a: 1}, position: 1, boundVariables: {}}
  ],
  gradientTransform: [[1, 0, 0], [0, 1, 0]],
  opacity: 1, visible: true, blendMode: "NORMAL"
}]})
```

Supported gradient types: `GRADIENT_LINEAR`, `GRADIENT_RADIAL`, `GRADIENT_ANGULAR`, `GRADIENT_DIAMOND`.

Note: `gradientStops` array must have at least two elements, and `boundVariables` can be empty but must be present.

### Gradient Fills as Image Placeholders

When image generation (G operation) is unavailable, use `GRADIENT_LINEAR` fills as visually appealing placeholders:
**IMPORTANT:** if fills/strokes type is `GRADIENT_*`, color must provide `r`, `g`, `b` and `a` fields.

```javascript
U("imageFrame", {fills: [{type: "GRADIENT_LINEAR",
  gradientStops: [
    {color: {r: 0.29, g: 0.73, b: 0.56, a: 1}, position: 0, boundVariables: {}},
    {color: {r: 0.16, g: 0.50, b: 0.73, a: 1}, position: 1, boundVariables: {}}
  ],
  gradientTransform: [[0.7, 0.7, 0], [-0.7, 0.7, 0.3]],
  opacity: 1, visible: true, blendMode: "NORMAL"}]})
```

Use different color schemes for different cards/sections to maintain visual distinction.

## Working with Design Variables

> **Not in this file.** 变量引用写法（`$:<SetName>:<VariableName>` / `$<variableId>` / `$lib:<libraryKey>:...` 四种规范形式）、Bind Before Build、可绑定属性清单、Variable Rules、解绑、`apply_variables`、节点 `variableModes` 切换——**唯一事实来源**是 `references/design-variables.md`，本节不再重复。

## Tables

Strict hierarchy: **Table (frame) → Row (frame) → Cell (frame) → Content**

Each cell must be a frame wrapping content. Never put text directly in a row.

```javascript
// ✅ Correct
tableRow=I("tableId", {type: "frame", name: "Row", layout: "horizontal", width: "fill_container"})
cell1=I(tableRow, {type: "frame", name: "Cell", width: "fill_container"})
text1=I(cell1, {type: "text", name: "Name", content: "John", fill: "#18191C"})

// ❌ Wrong — text directly in row, missing cell frame
badRow=I("tableId", {type: "frame", layout: "horizontal"})
badText=I(badRow, {type: "text", content: "John"})
```

## Images

- NO `image` node type. Images are **fills** on frame/rectangle nodes.
- 占位图用 `G()`；**`G()` 的 `type` 只有一个合法值 `"placeholder"`**（灰底 + ≤20 字符短标签，用用户语言）。`stock` / `ai` 都不存在。
- 真图（AI 生成 / 用户素材）走三步管线，**不要试图用 `G()` 出图**：
  1. 生图：`ImageGen` 或 `mcp-miora` text-to-image 出**本地文件**
  2. 上传：`register_assets({contentType})` 取 `uploadUrl` + `downloadUrl` → `curl -X PUT '<uploadUrl>' -H 'Content-Type: image/png' --data-binary '@<file>'`
  3. 绑定：`upload_images({items: [{nodeId, filePath: "<downloadUrl>"}]})` —— 这会替换节点原有 fills
- 用户提供的本地素材（Logo / 产品图 / 参考图）走同一条 2–3 步管线，不要试图内联 base64 或外链。
- ⛔ **没有 `"stock"` 类型**（真实图库随机图不存在）。也不存在 `fetch_style_guide` / `fetch_style_guide_tags` / `scan_all_unique_properties` / `substitute_all_matching_properties` 这几个工具，风格关键词灵感读本地 `style-guide-tags.md`。
- ⛔ **一个图像节点只允许一次生图 + 一次绑定，绝不重试**（不满意也不重发）。单节点严重失败最多重试 1 次；否则用 `U()` 修版式 / 样式 —— 重复生图既烧预算又与上一个任务抢跑。
- Pattern: Insert frame → 占位用 `G()`，真图用生图 + `upload_images`。
- 生图工具不可用时，用 `GRADIENT_LINEAR` fills 作占位，不同区块换配色以保持视觉区分。

## Effects

Supported types: `DROP_SHADOW`, `INNER_SHADOW`, `LAYER_BLUR`, `BACKGROUND_BLUR`.

```javascript
// Drop shadow
U("cardId", {effects: [{type: "DROP_SHADOW", color: {r: 0, g: 0, b: 0, a: 0.3}, offset: {x: 0, y: 20}, radius: 40, spread: -8, visible: true, blendMode: "NORMAL", showShadowBehindNode: true, boundVariables: {}}]})

// Inner shadow
U("cardId", {effects: [{type: "INNER_SHADOW", color: {r: 0, g: 0, b: 0, a: 0.3}, offset: {x: 0, y: 20}, radius: 40, spread: -8, visible: true, blendMode: "NORMAL", showShadowBehindNode: true, boundVariables: {}}]})

// Layer blur
U("cardId", {effects: [{type: "LAYER_BLUR", radius: 20, visible: true, boundVariables: {}}]})

// Background blur
U("cardId", {effects: [{type: "BACKGROUND_BLUR", radius: 10, visible: true, boundVariables: {}}]})
```

Multi-layer shadow for realistic elevation:

```javascript
U("cardId", {effects: [
  {type: "DROP_SHADOW", color: {r: 0, g: 0, b: 0, a: 0.3}, offset: {x: 0, y: 20}, radius: 40, spread: -8, visible: true, blendMode: "NORMAL", showShadowBehindNode: true, boundVariables: {}},
  {type: "DROP_SHADOW", color: {r: 0, g: 0, b: 0, a: 0.6}, offset: {x: 0, y: 8}, radius: 24, spread: -4, visible: true, blendMode: "NORMAL", showShadowBehindNode: true, boundVariables: {}},
  {type: "DROP_SHADOW", color: {r: 0, g: 0, b: 0, a: 0.9}, offset: {x: 0, y: 4}, radius: 4, spread: 0, visible: true, blendMode: "NORMAL", showShadowBehindNode: false, boundVariables: {}}
]})
```

- Layer 1 (near): small offset, tight blur — edge definition
- Layer 2 (mid): medium offset, wide blur — depth cue
- Layer 3 (far): large offset, very wide blur — ambient glow
- If you need to create a frosted glass effect, set all `fills`'s `opacity` below 0.5.

## SVG Icons

- Prefer SVG nodes over icon fonts.
- Use `type: "frame"` with `svg` property containing full SVG markup.
- When creating icon from frame, must set `layout: "none"`.
- Always `capture_screenshot({fileUrl, nodeIds: [iconId]})` after creating SVG icons to verify (no `screenShotDir`).
- **图形从哪来、凭什么算对** → `references/icon-production.md`（取源优先级 / 双态成对 / 三指标量化验收）。本节只管画布落地语法，不重复判据。

```javascript
icon=I("parent", {
  type: "frame",
  name: "Search Icon",
  svg: "<svg width=\"24\" height=\"24\" viewBox=\"0 0 24 24\" fill=\"none\" xmlns=\"http://www.w3.org/2000/svg\"><circle cx=\"11\" cy=\"11\" r=\"7\" stroke=\"#333\" stroke-width=\"2\"/><path d=\"M16 16L20 20\" stroke=\"#333\" stroke-width=\"2\" stroke-linecap=\"round\"/></svg>",
  width: 24,
  height: 24
})
```

## Icon Components

- Always create icon as a component, then use `I(parentId, {type: "ref", ref: "iconId"})` to insert the icon instance.
- When creating icon from frame, must set `layout: "none"`.
- After creating icons, must run `capture_screenshot({fileUrl, nodeIds: [iconId]})` to verify the icon is correct.

## Raw-code SVG / 代码内联图标

When the task is editing inline SVG `<path d="...">` inside code files (`.vue` / `.ts` / `.js`), it is **icon work subject to the same verification discipline as canvas icons** — not a freehand drawing task.

- **Forbid hand-authoring path coordinates from memory.** LLMs cannot "see" a path string; generating precise glyph geometry (e.g. `M9 9L16 16...`) from recall is the #1 cause of wrong icons.
- **Copy from a verified source** (tdesign-icons / lucide / feather), match the `viewBox`, then adapt `fill` / `stroke` / `stroke-width` as needed. Do not improvise the geometry.
- **Render-verify before declaring done.** Either open the SVG in a browser / `capture_screenshot`, or render the path geometry with Pillow / cairosvg and confirm the shape. A path string you have not rendered is **unverified**.
- **"Verify with screenshots, not guesses" applies here too** — the verification mandate for canvas icons (above) extends to raw-code SVG edits.

## Frames

- Default Frame has a white background fill. To remove the background, set `fills: []`.
- Frames can be nested within other frames and serve as containers for child objects.
- When creating multiple screens, represent each one as a top-level frame.
- Set `placeholder: true` to mark a frame as a placeholder container (e.g. screenshot/section stubs) — a frame boolean property (accepted at runtime though not listed in the published Node Property Schema). Distinct from the G() `"placeholder"` image type, which fills a node with a gray label box.

```javascript
card=I("parent", {
  type: "frame",
  name: "Card",
  width: 320,
  height: 200,
  fill: "#FFFFFF",
  cornerRadius: 12,
  stroke: "#E0E0E0",
  strokeWeight: 1,
  effects: [{type: "DROP_SHADOW", color: {r: 0, g: 0, b: 0, a: 0.1}, offset: {x: 0, y: 2}, radius: 8, visible: true, blendMode: "NORMAL", showShadowBehindNode: true, boundVariables: {}}],
  placeholder: true,
  layout: "vertical",
  padding: 16,
  gap: 12
})
```

## Semantic Grouping / 语义分组

A **semantic unit** — nodes that must move / resize / hide **together** as one object — MUST be built as one container frame, with its parts inserted **into** that frame. Never leave a unit's parts as siblings directly under the section frame.

Typical units: avatar + badge / initial text; button + icon + label; card + title + body; nav item + icon + label.

**Exempt — keep flat** if any of these holds:
- The nodes are independent siblings that merely happen to align (logo / nav / avatar in a top bar) — equal hierarchy is correct here.
- A child needs `fill_container` or absolute positioning relative to an **ancestor** — re-parenting would break the layout contract.
- Grouping adds a nesting level with no semantic identity (pure decoration, a lone text node).

**Verify**: after a section is built, `batch_read({readDepth: 3})` and confirm each unit's children share one `parentId`. Scattered parts are a **structural defect**, not a style nit — fix in the same pass.

> Source: local rule (2026-12-14), added after a real `.ardot` file showed an avatar's label text placed under the top bar with a fully flat layer tree. Upstream `ardot-design-core` has no general grouping rule — only scenario-specific ones (e.g. table `Table → Row → Cell → Content`). This rule fills that gap; it does not replace any upstream rule.

## Property Quick Reference

### Common Mistakes

| Wrong | Correct | Notes |
|---|---|---|
| `textColor: "#FFF"` | `fill: "#FFFFFF"` | Text color via `fill` |
| `backgroundColor: "#FFF"` | `fill: "#FFFFFF"` | Background via `fill` on frame |
| `color: "#FFF"` | `fill: "#FFFFFF"` | Always use `fill` |
| `fillColor: "#FFF"` | `fill: "#FFFFFF"` | Use `fill` |
| `borderRadius: 8` | `cornerRadius: 8` | Use `cornerRadius` |
| `fontWeight: "bold"` | `fontWeight: "700"` | Numeric strings only |
| `fontWeight: "semibold"` | `fontWeight: "600"` | Numeric strings only |
| `fontWeight: "medium"` | `fontWeight: "500"` | Numeric strings only |
| `alignItems: "center"` | `counterAxisAlignItems: "CENTER"` | Uppercase enum |
| `justifyContent: "center"` | `primaryAxisAlignItems: "CENTER"` | Uppercase enum |
| `verticalAlign: "center"` | `counterAxisAlignItems: "CENTER"` | Uppercase enum |

### Alignment

| Purpose | Property | Valid Values |
|---|---|---|
| Main axis | `primaryAxisAlignItems` | `"MIN"`, `"CENTER"`, `"MAX"`, `"SPACE_BETWEEN"`, `"SPACE_EVENLY"` |
| Cross axis | `counterAxisAlignItems` | `"MIN"`, `"CENTER"`, `"MAX"`, `"BASELINE"` |
| Cross axis content | `counterAxisAlignContent` | `"AUTO"`, `"SPACE_BETWEEN"` |

### Size Values

| Value | Behavior |
|---|---|
| Numeric (`400`) | Exact pixel size |
| `"fill_container"` | Stretch to fill parent |
| `"fill_container(200)"` | Fill with 200px minimum |
| `"hug_contents"` | Shrink-wrap to fit children |
| `"hug_contents(600)"` | Hug with 600px minimum |

### Font Weight

| Value | Style |
|---|---|
| `"100"` | Thin |
| `"200"` | Extra Light |
| `"300"` | Light |
| `"400"` | Regular (default) |
| `"500"` | Medium |
| `"600"` | Semi Bold |
| `"700"` | Bold |
| `"800"` | Extra Bold |
| `"900"` | Black |

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Text invisible | Missing `fill` | Add `fill: "#000000"` |
| Text overflows | `textAutoResize: "WIDTH_AND_HEIGHT"` | Set `textAutoResize: "HEIGHT"` + `width: "fill_container"` |
| Instance text garbled | Font/resize issue in instance | Re-set `textAutoResize`, `width`, `fontName` on **component** |
| Instance no background | `fills` empty | Explicitly set `fill` on instance |
| Child path not found | Wrong ID format | `batch_read` with `resolveInstances: true` for semicolon IDs |
| Content clipped | `clipsContent: true` + fixed height | Set `height: "hug_contents"` or increase |
| Shadows not visible | `visible: false` or `a: 0` | Set `visible: true`, alpha > 0 |
| Font different | Unavailable style | Use the available style name from `get_available_fonts` (e.g. "Regular", "Medium", "Bold"); fall back to Inter if preferred fonts are missing |
| Children misaligned | Wrong axis prop | `counterAxisAlignItems: "CENTER"` for cross-axis |
| Children not spread | No distribution | `primaryAxisAlignItems: "SPACE_BETWEEN"` |

## General Best Practices

- If a property is not defined, treat it as 0 — do not hallucinate values.
- Exclude default property values unless overriding a non-default inside an instance.
- Avoid `width: 0` and `height: 0`.
- Keep color float values to 2 decimal places.
- Favor copying existing content + updating over generating from scratch.
- Always validate with **tiered validation** after design changes (see Post-Generation Validation Pattern below) — not every batch needs a full screenshot+layout check.
- Always need call `locate_available_space` tool before inserting a node on root page.
- If possible, first create reusable components that will be used as building blocks. Place these separately on the canvas.
- If possible, first create reusable variables that will make the design easier to change themes.
- Use `batch_read` by listing reusable nodes in a design system frame, when working with a design system or design kit frame, to understand what components are available.

## Post-Generation Validation Pattern

> **Guiding principle**: validation exists to catch real defects, not to re-inspect already-good work. Every extra `capture_screenshot` / `capture_layout` call costs a round-trip. Validate with the lightest tool that can catch the failure modes of the batch you just ran, and stop as soon as the design is acceptable.

### Tiered Validation (apply per batch_edit)

Pick the tier that matches what the batch changed. **Do not run full dual-verification after every batch.**

| Batch type | What it changed | Validation |
|---|---|---|
| **T1 — Structural scaffold** | New frames, layout mode, padding, hierarchy | `capture_layout({parentId, problemsOnly: true})` only — screenshot not useful yet |
| **T2 — Content fill** | Text content, component instance props | **Skip validation**; defer to the next style/phase batch |
| **T2b — Token binding** | Any color / radius / spacing written or copied | Structural read-back only: `batch_read({nodeIds, properties: ["fills", "strokes", "cornerRadius"]})` **without** `resolveVariables` — `$...` passes, a hex literal fails and must be re-bound. Once per section, not per batch. |
| **T3 — Visual/style** | `fill`, typography, effects, cornerRadius, strokes | `capture_screenshot({fileUrl, nodeIds})` only |
| **T4 — Section complete** | A whole logical section (hero, features, footer) is done | Run **both** `capture_screenshot({fileUrl, nodeIds})` + `capture_layout({parentId, problemsOnly: true})` **once** |
| **T5 — Final page** | All sections merged | One final `capture_screenshot({fileUrl, nodeIds: [pageId]})` of the full page |

Rules of thumb:
- If two consecutive batches are both T2 or T3, validate **once at the end**, not after each.
- Prefer batching corrective fixes: accumulate issues and fix them in **one** `batch_edit`, then re-validate once.
- `capture_screenshot({fileUrl, nodeIds})` for nodes > 2000px tall: screenshot sections, not the whole node.
- **`capture_layout` is the default check.** `capture_screenshot` is a scarce, vision-only resource: **at most 2 calls per section / repair batch** (typically 1). If you cannot read image pixels, never call it — use `capture_layout` only.
- **Every `capture_screenshot` must be Read**, not just saved. A returned path is not visual validation.
- Findings visible in a screenshot are **tool evidence even when `capture_layout` came back clean** — do not dismiss a visible defect because the structural check passed.
- **`capture_layout` reports large-empty-area warnings by default.** Treat them as review candidates: confirm from the screenshot and page contract whether the empty space is intentional before changing container size, padding, or adding content.

### Convergence Threshold — When to Stop Iterating

Validation loops must **terminate**. Apply these stop conditions:

1. **Hard cap**: at most **2 fix iterations** per section. If a third pass is about to start, stop blind retries and record the remaining issue. **Blocking defects are the exception** — missing requested content, duplicated primary actions / navigation, unreadable data, empty modules, or wrong component semantics must not be reported as a successful delivery: change the implementation approach or report the result as incomplete.
2. **Ignore cosmetic noise** from `capture_layout`:
   - Spacing deltas ≤ 4px
   - Sub-pixel misalignment (< 1px)
   - Non-critical overflow in decorative/background nodes
   - Problems on nodes outside the section currently being built
3. **No subjective re-polishing**: once a section matches the style guide and has no structural problems, **do not** run additional screenshots "to double-check" or to hunt for aesthetic improvements. Ship it.
4. **Use tool evidence**: fix structural findings from `capture_layout` and visible defects from the screenshot. Do not invent issues unsupported by either source, but never dismiss a visible semantic defect merely because `capture_layout` is clean.

### Corrective Fix Protocol

When a tier's validation does surface real issues:
1. Accumulate **all** issues from the validation call.
2. Issue **one** corrective `batch_edit` that addresses them together.
3. Re-run **only the same tier's validation** (don't upgrade to full dual-verification just because you fixed something).
4. If still failing and you're at iteration 2 → stop, note the issue, proceed.

### Common Post-Verification Fixes

| Issue | Fix |
|-------|-----|
| Text invisible on sub-frame | Set `fills: []` on the sub-frame so parent bg shows through |
| Font style not found | Call `get_available_fonts` and update with exact style name |
| Cards overlapping | Check parent has `layout: "horizontal"` or `"vertical"` |
| Elements misaligned | Set `counterAxisAlignItems: "CENTER"` on parent |
| Content clipped | Set parent `height: "hug_contents"` or increase height |

---

## Node Property Schema

> 节点类型、Property Mixins、Node → Mixin 组合表、属性默认值（省略优化）的**唯一事实来源**是 `references/ardot-schema.md`，本节不再重复。

## Working with Shared Styles

> **Not in this file.** 共享样式（`textStyleId` / `fillStyleId` / `strokeStyleId` / `effectStyleId`）的绑定 / 解绑、ID 格式、覆盖优先级、团队库 `libraryKey`——唯一事实来源是 `references/shared-styles.md`，本节不再重复。

## ⛔ Forbidden Patterns

- **Emoji or Unicode pictographs anywhere in a `type: "text"` node's `content`** — not as an icon, not as a section-title prefix, not as a label decoration, not as a button suffix. Forbidden in every form, including:
  - Standalone: `content: "☀️"`, `content: "✓"`, `content: "▶"`
  - Prefix: `content: "🏝️ 热门"`, `content: "📸 旅行瞬间"`, `content: "👋 好友动态"`
  - Suffix: `content: "编辑 ✏️"`, `content: "查看更多 →"`
  - Mixed: any `content` string containing characters in U+2300–U+27BF, U+2600–U+27BF, or U+1F300–U+1FAFF.

  Visual symbols MUST be a separate `type: "frame"` + `svg` node; text nodes hold pure text only. If you want an icon next to a label, build a horizontal flex frame with `[svg-frame, text-node]` — never merge them into one string.
- `type: "icon_font"` / `iconFontName` / `iconFontFamily` — deprecated, no engine support.
- Single-letter text in a circle as a fake icon.
