# Plot in an editable Dashboard

In ordinary Pages, use inline Visualize blocks. A Dashboard Page is a distinct, editable type in Space. Use the installed Dashboard skill for it. Follow its basic starter and `components/plot.md` for bindings, imports, validation, saving and opening the Page. Use [inline Plot](SKILL.md#charts) for an in-conversation comparison.

Keep the starter's bindings first, then its `DASHBOARD_PLOT` marker before any module. The Dashboard embedder resolves the Page and Plot imports from the same installation. Preserve the starter's compatibility path on older installations and keep saved imports on edits. Never hardcode a CDN URL.

Give each chart its own empty `<div id="trend" data-viz-container data-viz-plot>` inside the starter’s editable block. This is the chart host (`trend` below). Plot replaces its contents on redraw, so keep the heading and filters outside that div. The block handles movement and layout. Use stable ids and the actual source and calculation names.

Reuse the starter's `DashboardPage` import and initialize its Plot adapter once per Page. Inside the existing monthly data callback, mount with the same filtered and aggregated rows as the table. The callback passed to `mount` receives the native Plot module and can run again on resize.

```js
const charts = DashboardPage.plots(import("visualize:plot"))
// In the monthly data callback, rows contains the visible month totals.
charts.mount(document.getElementById("trend"), Plot => ({
  y:{label:"Sales (USD)"},
  marks:[Plot.barY(rows, {x:"month", y:"sales", tip:true})]
}), {
  label:"Monthly sales",
  copy:[["Month","Sales (USD)"], ...rows.map(d => [d.month,d.sales])]
})
```

The Page handles replacement, cleanup, visibility and copy availability. Omit `copy` unless the displayed values are known. For toggled series, identify the series column or headers as described in the Dashboard guide. Never expose unfiltered source rows. Keep [shared controls](controls.md) outside the chart host and bind them to block ids. Use the Dashboard save flow and open the new Page in the sidebar.
