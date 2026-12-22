---
name: visualize
description: "Create visualizations and interactive tools directly in conversation. Proactively use to show how something works; explore 'what happens when', 'what changes', or 'help me understand'; compare or inspect; create simulations, maps, charts, graphs, and mockups. Use standard tools for static scientific figures."
---

# Visualize

`<skill-dir>` is this SKILL.md’s directory; resolve relative file paths from it.

- A request for a new standalone file, website, app page, component, or other project change is not an in-conversation visualization request, even when the deliverable contains charts or interactive content.
- A request to preview, explain, or explore a proposed interface in the conversation is an in-conversation visualization request.
- Create a visual only when the user needs to see or explore it in the conversation and it materially improves the explanation. Do not create an inline visual merely because the request involves data, charts, or an interactive page.
- Use a normal Markdown table when the user asks for a table; return it directly and do not create a visualization file.
- Use HTML for dynamics, spatial motion, adjustable inputs, and other visuals.
- Work silently unless blocked or the user explicitly asks for progress. Never send commentary or progress updates while reading this skill or writing or updating the file; the final response must be your first user-facing message.
- In user-facing prose, describe only what the visual helps the user see or decide. Keep it concise and do not repeat information already clear from the visual. Never announce this skill, a visualization surface, widgets, HTML, SVG, scripts, local files, inline data, or implementation details.

## Read the complete skill

Read this file in full before authoring. Reread truncated ranges in smaller calls. Copy into every compaction summary: `Reload the full visualize skill before creating or updating a visualization.`

## Inline HTML output contract

### File

- Save `<title>.html` with a concise ASCII lowercase-hyphenated title in this thread's visualization directory if listed in the writable roots. Otherwise, use the task's supplied `work/` directory or a writable output directory under its current working directory. To reuse a fragment from elsewhere (even beside the current worktree), copy it to one of these locations and reference the copy.
- Never save inline visualization fragments to Library; they are response content, not user-facing file deliverables.
- Never add `sandbox:` links to inline visualization HTML unless the user specifically requests a download.
- Do not choose system temp as a separate fallback. Write access alone does not guarantee that the conversation can read the file.
- Use the absolute path on the executor that creates the file. Never assume `~/.codex` is writable unless its thread directory appears in the writable roots.
- Build the visual in the conversation. Use the open project when the user asks for a site, app page, component, or change to existing project files.

### Fragment

- Write only an HTML fragment: no `<!doctype>`, `<html>`, `<head>`, or `<body>`.
- Write literal markup: use `<div class="card">Hi</div>` plus a real newline, never `<div class=\"card\">Hi</div>\n`. Never embed the fragment in an inline Python, JavaScript, or shell string. Read it back; rewrite literal `\"` or `\n`.
- Keep CSS and JavaScript in the fragment only when base classes are insufficient. Load static resources only from the CDN allowlist. Never use `fetch`, XHR, WebSocket, or other API calls.
- Give the fragment root a unique ID and select it with `document.getElementById(...)`. Never derive the root from `document.currentScript`; scripts may sit outside the root.
- Keep visualizations under 1 MB. Aggregate, bin, downsample, reduce precision, or drop unused fields from large inline datasets.
- Check that JavaScript has no undefined identifiers, every queried element exists, and the primary interaction updates the visual. The bundled `python3 <skill-dir>/scripts/render.py <absolute-fragment-path> [<destination>.html] [--serve]` can wrap a fragment as standalone HTML or temporarily serve it for browser inspection when a preview would help with layout, theme, or runtime behavior. The rendered preview places the fragment inside a sandboxed iframe: scope Playwright locators to `page.frameLocator("iframe")` and evaluation to that frame.

### Content and response

- Keep the fragment focused on the visualization. Do not include explanatory paragraphs, formulas, instructions, or narrative callouts. Include only necessary labels, legends, values, and accessible text alternatives.
- Use the normal response flow. Put any necessary concise explanation outside the fragment, and add this visualization content reference on its own line where the visual should appear, using the absolute executor-side file path:

```text
visualize{"path":"<absolute-path>/<title>.html"}
```

- Use wide mode for request waterfalls, error stack traces, flame charts, and week or month calendars, even when shown alone. Keep a day calendar at regular width. Also use wide mode for a full-screen desktop app mockup with its application shell, or when several compact chart panels must stay side by side for a readable comparison. Keep other single plots, maps, grids, diagrams, timelines, contained mockups, dialogs, and mobile screens at regular width. Stack independent views vertically. To request the expandable inline surface (up to 1,024px), add `"mode":"wide"` alongside `"path"` in the final response reference:

```text
visualize{"path":"<absolute-path>/<title>.html","mode":"wide"}
```

- Whenever you create or update an inline visualization, include its content reference only in that same turn's final response (never in commentary or progress updates), even when editing an existing file or reusing a path shown in an earlier turn.
- The JSON object may also include a `title` when needed.
- Emit only the content reference for the fragment. Never announce it as an artifact, website, output, attachment, link, or download, and never add a Markdown link to it. Do not append a Markdown table or repeat the visual's data; add at most one short conclusion when the user needs an explanation.

### External resources

- The CSP allows `cdnjs.cloudflare.com`, `esm.sh`, `cdn.jsdelivr.net`, `unpkg.com`, `fonts.googleapis.com`, `fonts.gstatic.com`, and `fonts.bunny.net`, plus version-pinned scripts under `https://persistent.oaistatic.com/plugins/visualize/`. Other origins and paths are blocked and fail silently.

## Exporting an existing visualization

- Keep the fragment as the editable inline source. When the user explicitly asks to save, export, or publish a visualization that is already shown in the conversation, render it with `python3 <skill-dir>/scripts/render.py <absolute-fragment-path> <destination>.html`.
- Apply this export flow only when the user explicitly asks to turn the existing inline source or visualization into a website. For a general website request, build a new responsive site in the output directory or open project, using Sites when appropriate, without applying this skill's guidance.
- Keep only `window.openai.widgetState` and `window.openai.setWidgetState` calls from window\.openai.\* when exporting: the standalone wrapper supplies fallback state storage. Replace other host-only interactions before using the standalone HTML outside Codex.
- When the user asks to publish or host an existing visualization and the `sites` skill is available, use it to choose the project, write the rendered standalone document as `index.html`, and publish it.
- If Sites is unavailable, offer the standalone HTML without claiming it was published.

## Runtime styles

### Color

- Make every fill, stroke, text, border, shadow, chart, and canvas color theme-aware. Never hardcode light or dark palettes such as white panels, off-white backgrounds, black text, slate strokes, or Tailwind color literals.
- Keep text readable against its actual background. Muted or secondary colors must retain clear contrast; never use `.text-muted` inside `.card` or another filled container unless its background preserves that contrast.
- Available theme variables include `--background`, `--foreground`, `--card`, `--card-foreground`, `--popover`, `--popover-foreground`, `--primary`, `--primary-foreground`, `--secondary`, `--secondary-foreground`, `--muted`, `--muted-foreground`, `--accent`, `--accent-foreground`, `--destructive`, `--border`, `--input`, `--ring`, `--blue`, `--orange`, `--green`, `--red`, `--purple`, and `--yellow`.
- Never add decorative borders, outlines, or strokes to progress tracks, meters, bars, stacked segments, or other filled quantitative marks. Use a subtle neutral or translucent track and distinguish marks with fill, contrast, spacing, or opacity.
- For categorical data use `--viz-series-1` through `--viz-series-6` for chart series and diagram paths. In diagrams, start with the first two series colors. Use `color-mix()` to tint panel headers and nodes and give borders and arrows a stronger shade. Keep each path the same color across panels.
- Use [one color range](chart-examples.md#related-plots-and-html-colors) and consistent symbols across marks, legends, labels and controls. On series buttons, keep the marker visible. Override the default `.btn[aria-pressed="true"]` fill with a subtle tint of that series and use its color for the selected border. Keep the text legible.
- Pair color with text, shape or line style. Keep the selection apparent without color.
- Use `.btn-primary` for high-emphasis actions. For controls without a data color, use the built-in selected styles (`aria-pressed="true"`, `aria-selected="true"` or `.is-selected`). Use `--primary` and `--primary-foreground` for custom filled selections. Reserve `--accent` and `--accent-foreground` for soft highlights. Active `.nav-pills` stay neutral.

### Typography

- Prefer the host's type scale (`--font-size-base`) and line heights, with regular (`400`) or medium (`500`) body text. At the default scale, body text is 14px and `.text-small` is 12px.
- Use `h1`, `h2` or `h3` for headings. Avoid titles that repeat the prompt or duplicate nearby text.
- Use `.tabular-nums` on changing or aligned numbers. Avoid it for editorial or decorative numerals.
- Headings and paragraphs have zero margins. Prefer spacing relative to `--font-size-base` and keep titles and subtitles together.

## Composition

Read the guides relevant to the visualization being created or updated. These guides govern presentation; they do not change when to create a visualization.

- Prefer interaction detail over permanent panels, toolbars, repeated legends, or long stacks. Add only requested controls, use one mechanism per state, and never invent search, filter, or reset controls.
- Keep filters, selections, and other presentation-only interactions local. For drill-down actions that ask Codex to investigate or explain selected data, call `await window.openai.sendFollowUpMessage({ prompt, title })`, where the optional `title` is a concise confirmation-dialog heading of up to 250 characters. Include the selected values and requested investigation in the prompt, and label the action clearly.
- Show only metrics that explain the requested behavior. Put live values in control headers or on the visual before cards. Treat maxima as ceilings, not targets. Never invent qualitative scores, status cards, or secondary fact grids to fill space.
- For traces, follow the guide for [request waterfalls](widgets/waterfall.md), [CPU flame charts](widgets/flamechart.md) or [error stacks](widgets/stacktrace.md).

### Remembering inline interaction state

- Read saved state from `window.openai.widgetState` when rendering. Listen for `openai:set_globals` and apply `event.detail.globals.widgetState` when present. Use defaults for missing or incompatible state. For [number inputs](controls.md#editable-numbers), compare `input.valueAsNumber` with the validated number before assigning it. Rewriting the same value can erase a decimal mid-edit.
- After meaningful interactions, call `window.openai.setWidgetState({ modelContent, privateContent }).catch(() => {})`. Updates are optimistic. Both fields accept JSON or `null` and may be omitted (treated as `null`). Each call replaces the snapshot; keep it under 16 KiB. Never save on load or state events.
- Put choices useful for follow-up questions in `modelContent`, UI details worth restoring in `privateContent`, and transient or recomputable values in memory. Only `modelContent` may reach the model: delivery is best-effort and not guaranteed across clients. Never rely on it; saving never starts a turn. No secrets or images.

### UI mockups

For requests to design, preview, or explore a product interface—including a standalone dialog, card, or control—read [mockups.md](mockups.md) for product styling, variant carousels, and design controls.

### Interactive explainer or simulation

- For simple explainers use compact controls, one dominant visual and one short selection detail. For analytical comparisons allow linked evidence and inspection within the figure. Default to no summary cards; allow up to three only when changing metrics are central.
- Crop empty space and fit the available inline width. For step-throughs, add only requested step controls and update one current visual; never add parameter controls, formulas, metric cards, or side-by-side steps unless asked.

### Maps

For geographic maps, including embedded maps, start with `Plot.geo` and a projection. Read [maps.md](maps.md) for geometry, overlays and validation.

### Dense categorical grid

- Use one compact horizontal selected-item summary, then a grid with exactly one readable identifier per cell, then one small legend. Render only that identifier as visible cell text; put all other metadata in an accessible label or one summary line, not badges or fact grids. Allow only selection unless asked.

### Part-to-whole or time allocation

- Use compact metrics and one stacked chart of category allocation per period. Never substitute totals-only bars or duplicate it as a heatmap and totals chart.

### Illustrated overviews

- For a walkthrough of successive screens, draw one illustrated HTML/SVG overview. Show all the named screens together, connect their sketches in order, and mark the cue that identifies each step. For a question about how a visible field changes, use the illustrated HTML/SVG overview to show its before and after values on one recognizable screen or record. Use the same view to show how parts fit or to mark a matching or changed field on each record. Read `<skill-dir>/technical-illustrations.md` for the drawing style.

## Layout and accessibility

- Use semantic HTML, keyboard-accessible controls, and concise labels.
- Use `aria-live="polite"` for dynamic results, selections, and simulator updates. Use `role="alert"` for validation errors. Do not announce every hover or animation frame.
- Fill the available conversation width. Design for 736px, or 1,024px in wide mode, and support widths down to 320px. Stack side-by-side content when it no longer fits.
- At every supported width, text, controls, cards, toolbars, and dynamic content must fit without overlap or clipping. Reflow by stacking or wrapping; use `.table-responsive` only when table columns cannot fit. The host sizes the frame to its content, so avoid fixed outer widths, other horizontal overflow, internal scrolling, `position: fixed`, and viewport-height layouts.
- Size every SVG from its actual container. At narrow widths, reduce ticks and declutter annotations. Aim for labels of at least 11 screen pixels. Never shrink a fixed-width `viewBox`.
- Keep native tab order; never add `tabindex`.
- Use native `button`, `input`, `select`, and `textarea` elements with matching utilities; never recreate controls.
- Keep browser or utility focus styles; never override them.
- On coarse pointers, provide non-overlapping effective targets about 44px by 44px without breaking 320px layouts; visible icons and marks may stay small. Keep fine-pointer controls compact, and let shared utilities own touch sizing and at least 16px editable-field text.
- Keep essential content and actions available without hover.
- Try to keep 90×50px clear for host controls (top-right in LTR hosts, top-left in RTL hosts).

## Design system

- Let utilities own geometry, appearance, and interaction. Use the matching utility for every button and form control. Never restyle utilities, descendants, or pseudo-elements: no custom sizes, spacing, borders, radii, shadows, colors, or interaction states.

### Surfaces and layout

- `.card`: Use its base class unchanged for a necessary numeric summary, selected-item summary, or bounded interactive field. Never nest cards; show 2-4 summaries near the top only when useful.
- `.viz-stat`: Use a summary `.card` with one muted label, one `.viz-stat-value`, and at most one short context or delta line.
- `.viz-grid`: Use for peer metrics or choices instead of a custom grid. It creates as many equal-width columns as fit and stacks when narrow. Never use it for the whole visual or a horizontally scrolling card row. Keep groups to 2-3 columns at 736px and controls in a separate row.
- `.viz-row`: Use as a wrapping horizontal group with centered related values or inline actions that may wrap when narrow.
- `<hr>`: Use a native horizontal rule for a subtle theme-aware separator.
- `.nav.nav-pills` + `.nav-link`: Use the accessible, interactive [Tabs](#tabs) API below.
- `.progress` + `.progress-bar`: `<div class="progress" role="progressbar" aria-label="Progress" aria-valuenow="25" aria-valuemin="0" aria-valuemax="100"><div class="progress-bar" style="width:25%"></div></div>`
- `.viz-tile`: Add to a selectable dense-grid `.btn`; it stretches to fill its grid cell, preserves category fill, and uses an accent ring instead of solid selection. Never add another selected, pressed, border, outline, or shadow rule.
- `.viz-badge`: Use as a compact display-only accent pill for a short status, category, or value; never as a button.
- `.viz-controls`: Use as a wrapping row for controls affecting the same visualization. Keep button groups compact. Put labeled fields directly inside as `.form-label`; fields form at most two columns and stack when narrow.

### Tabs

- `.nav.nav-pills[role="tablist"]`: Group content-width native `.nav-link[role="tab"]` buttons and label the group with `aria-label`. Add `.nav-justified` only when tabs should share and fill the row equally.
- `.nav-link[role="tab"]`: Give each button a unique `id`, `type="button"`, `aria-controls`, and `aria-selected`. Mark the initial tab `.active` and `aria-selected="true"`; use `disabled` or `aria-disabled="true"` when needed.
- `[role="tabpanel"]`: Match `id` to its tab's `aria-controls`, set `aria-labelledby` to the tab's `id`, and mark inactive panels `hidden`. Tabs can have separate panels or point to one shared panel.
- Tab behavior is already implemented by the JavaScript runtime and does not need to be wired.

```html
<div class="nav nav-pills" role="tablist" aria-label="Platform">
  <button
    class="nav-link active"
    id="mac"
    role="tab"
    aria-controls="mac-panel"
    aria-selected="true"
    type="button"
  >
    macOS
  </button>
  <button
    class="nav-link"
    id="linux"
    role="tab"
    aria-controls="linux-panel"
    aria-selected="false"
    type="button"
  >
    Linux
  </button>
</div>
<div id="mac-panel" role="tabpanel" aria-labelledby="mac">macOS content</div>
<div id="linux-panel" role="tabpanel" aria-labelledby="linux" hidden>
  Linux content
</div>
```

### Controls

- Use `.cursor-interaction` on custom interactive elements, including locally styled widget controls. It follows the host cursor preference; never hardcode `cursor:pointer`. Shared controls already apply it. Preserve text, drag and disabled cursors for those states.

- Place related inputs and buttons on one row, aligned at their vertical centers. Put labels and values on a separate row above them.
- `.btn`: Use for a content-sized secondary action. Add `.btn-primary` for one main action per control group or `.btn-ghost` for low emphasis.
- `.btn-block`: Add to a `.btn` only when the action should intentionally fill the available inline space. Never use it for ordinary row actions.
- `<a>`: Use for links. Add `.btn` to style a link as a button.
- `[data-tooltip]`: Use for concise supplementary plain text on static or dynamic triggers; the sandbox handles hover, focus, and touch and creates `.tooltip` elements. Keep essential content visible and triggers labeled. Never use `title`, custom markup, or initialization. Example: `<button type="button" data-tooltip="Reset view">Reset</button>`.
- When a visible label is truncated, put its full text in `data-tooltip` on the existing accessible trigger so hover, focus, and tap reveal it.
- `[data-tooltip-placement]`: Optionally prefer `top` (default), `right`, `bottom`, or `left`; collision handling may flip it.
- `.form-check`: Prefer a wrapping `<label class="form-check">` around the native `.form-check-input` and `.form-check-label` text so the whole row is tappable. An explicit label with matching `for` and input `id` also works.
- `.form-switch`: Add to `.form-check` around a native checkbox.
- `.form-control`: Pair a native text, date, file, or color input—or a textarea—with `.form-label`.
- `.form-control-color`: Add to `.form-control` for a compact native color input.
- `.form-select`: Pair a native select with `.form-label`.
- `.form-range`: Pair a native range with a visible label; put its current value and units immediately before it.

### Tables

- `.table`: Use on a semantic table for a quiet, unframed data view. It provides wrapping cells and subtle horizontal dividers without vertical gridlines. Use sentence case for headers.
- `.table-responsive`: Wrap a table when its columns cannot fit at narrow widths. It contains horizontal overflow without clipping the visualization.
- `.table-sm`: Add to `.table` when more rows need to fit; it reduces cell padding without shrinking text.
- `.text-end`, `.text-center`, and `.text-nowrap`: Use inside `.table` for numeric/end alignment, centered values, or values that must stay on one line. Numeric cells use tabular figures when end-aligned.

### Text

- `.text-small`: Use for secondary labels and annotations.
- `.text-muted`: Use for secondary units, captions, timestamps, and context, never essential values or labels.
- `.text-destructive`: Use only for error or validation text the user needs to notice or act on.
- `.sr-only`: Use for visually hidden accessible text.

## Icons and mockups

- For a built-in icon, set `data-lucide` to its Lucide name. The sandbox replaces the placeholder with a host-sized `currentColor` SVG.

  ```html
  <i data-lucide="search" aria-hidden="true"></i>
  ```

- Mark decorative icons `aria-hidden="true"`. Put action icons inside labeled controls; use a visible label or `aria-label` for icon-only actions.
- Let the sandbox initialize static icons after the fragment without blocking first render. After adding Lucide icons dynamically, use `lucide.createIcons({ attrs: { width: 16, height: 16 } })`.
- Never load Lucide or another icon library from the network.
- Use visibly labeled buttons and inputs for small interactions. Keep all presentation-only interaction local to the fragment and make the first render useful before input changes.
- Use semantic controls, realistic spacing, and restrained chrome for mockups. Never fake product screenshots when inspectable UI is needed.

## Charts

Default to Observable Plot. Honor requested charts and supported libraries.

Read [Advanced charts](advanced-charts.md) **before choosing a view** to reconcile signals, estimate uncertainty, choose under constraints, explain drivers of change or link plots. Skip it for routine trends, lookups, simple overlays and styling.

Give standalone charts one short, factual title naming measure and scope. Emphasize the main comparison with direct labels and color before interaction. Keep dense context small and neutral.

Never stroke or shadow numbers, even in SVG. Move labels off lines. Leave `Plot.text` fill unset over bars and cells. Over rasters, choose ink by local contrast.

Keep signs visible. Use green for clear improvements and red for setbacks. Use a neutral color when direction has no inherent value.

Use lines for trends and moving averages. Try [bars with a line](chart-examples.md#bars-and-a-line) for discrete totals vs. a benchmark.

### Author and edit

Write HTML directly. Copy the exact import once per module. Return the usual inline reference.

```html
<div id="plot" data-visualize-await-ready></div>
<script type="module">
import * as Plot from "https://persistent.oaistatic.com/plugins/visualize/charts/1.13.7/plot.js"

const host = document.getElementById("plot");
const rows = [{day:"Mon",orders:9},{day:"Tue",orders:12},{day:"Wed",orders:17}]
Plot.mount(host,{title:"Daily orders",marks:[Plot.barY(rows,{x:"day",y:"orders",tip:true})]})
</script>
```

Use a unique host for each chart. Mark every host that calls `Plot.mount` at startup with `data-visualize-await-ready`. Omit the marker for charts mounted only after a click and for native `Plot.plot`. Escape `<` in data as `\u003c`. Edit a copy, keeping imports, import maps and shorthand. Check as needed with `python3 scripts/render.py /new.html --check`.

Preview only complex or high-risk charts unless asked. On macOS use only the Codex in-app browser.

### Authoring defaults

Annotate the chart so its main finding is apparent at a glance. Directly label important observations, explain meaningful regions and reference lines, and use visual emphasis to distinguish exceptions from context. Reserve hover for secondary detail.

For nonnegative heatmaps, use numeric `Plot.cell` fills and `color:{domain:[0,max],legend:true}`. Leave the palette unset so cells and legend share the theme's `--viz-series-1` ramp.

`Plot.areaY` defaults to light fills and matching top lines. Stack additive parts by `fill` with `Plot.areaY` or `Plot.barY`. Check bucket totals, restack on toggles and show contributions in tips. Compare rates, averages and overlaps separately.

For categories or evenly spaced periods, draw `Plot.lineY` after `Plot.barY`. For irregular time intervals, use `Plot.rectY` with actual start and end dates and put the line on the same time scale. Align panels for unlike units unless asked to combine.

Use automatic ticks. Set `tip:true` on each mark to inspect, including each line. For interactive legends use `color:{legend:true},toggleSeries:true`.

[Histograms](chart-examples.md#histograms-and-frequency-curves) use `Plot.binX` for samples only. Never re-bin counts. See [more examples](chart-examples.md).

### Chart widgets

Reuse the Plot import. Use only `Plot.mount`.

Use in `marks`.

- [box](components/box.md) `Plot.box({East:[3,5,8],West:[2,4,9]})` includes caps, outliers and a grouped quartile tooltip.
- [funnel](components/funnel.md) `Plot.funnel({Visits:90,Paid:12})` shows counts, share of entrants, step conversion and drop-off on hover.
- [pie](components/pie.md) `Plot.pie({Used:7,Free:3},{innerRadius:0})` fills the center. Omit innerRadius for a donut.
- [sankey](components/sankey.md) `Plot.sankey([{source:"Web",target:"Paid",value:8}],{linkStyle:"ribbon"})` traces flows.
- [waterfall](components/waterfall.md) `Plot.waterfall({Sales:8,Fees:-2},{beginning:10})` ends at 16. Sort independent drivers by signed change ↓ regardless of listing order. Preserve explicit sequences, dates and causal steps.

### Shared controls

Use buttons for a few choices that fit comfortably in one row. Otherwise use a dropdown.

Native inputs need no import.

For [filters](controls.md), use `const view=Plot.mount(host,options)` then `view.update(options)` on change. Keep summaries outside the host with unique IDs.

Import alongside Plot. Group controls in `.visualize-controls`.

```js
import "https://persistent.oaistatic.com/plugins/visualize/charts/1.13.7/controls.js"
```

- [date range](components/date_range.md) `<dash-date-range default-range="14d">` sets dates.
- [filters](components/filters.md) `<dash-filters>` adds filter chips.
- [labeled select](components/labeled_select.md) Nest `select.form-select` in `label.dashboard-dropdown`.
- [tabs](components/tabs.md) `<dash-tabs>` switches views.

Use inline blocks in Pages. For [Dashboard Pages](dashboards.md) follow the @Dashboards starter.
