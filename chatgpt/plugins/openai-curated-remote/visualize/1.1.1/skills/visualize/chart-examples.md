# Choose a chart

Use the [inline fragment](SKILL.md#author-and-edit) as your starting point. Start with native marks, channels and transforms. Use an extension only when it removes substantial work, such as computing paths and tracking selections in a flow diagram. Keep existing shorthand when editing a saved chart. Each example assumes the installed `Plot` import and an empty element called `host`. Give a standalone chart a `title` and optionally a `subtitle`. Put a shared heading above a group. Keep the default palette for single measures and categorical fields. Preserve requested colors and meaningful encodings. Set scales such as `x:{type:"utc"}` and `color:{domain,range}` at the plot level. Map fields to channels on the marks. Keep controls theme-aware.

| Question | Starting point |
| --- | --- |
| What changed over time? | Use a line to follow a trend, such as the number of people waiting. Use bars to compare totals per interval, such as arrivals each hour. For additive breakdowns use an area for the total and stacked areas for its parts. Pass `Date` values to a time scale so uneven intervals stay proportional. Format calendar-year ticks as whole years without digit grouping, such as `1920`. Use `marker:true` to show observations on a line. |
| Which is larger? | Use `Plot.barX(rows,{y:"name",x:"count",sort:{y:"-x"}})` for ranked names. Long names can leave space for only one value tick. Direct values or a few spaced ticks can help. |
| How does the mix change? | Stack disjoint parts with `Plot.areaY` for trends or `Plot.barY` for bars. For shares, keep the denominator. If group size matters too, a Marimekko chart can encode it with variable-width `Plot.rect` marks. Distinguish missing values from zero. |
| Where do people leave? | Use a [funnel](components/funnel.md) for one population moving through stages. For branching paths, use a [Sankey](components/sankey.md) with `Plot.mount(host,{marks:[Plot.sankey(rows,{stages:["from","to"],value:"count"})]})`. Select a node to trace its paths. Select again or press Escape to clear. |
| How variable is it? | Show small samples as dots. Compare groups with `Plot.boxY(rows,{x:"vehicle",y:"minutes"})`. For one distribution use a histogram. |
| Where do observations cluster? | Scatter for sparse pairs. For overlap use `Plot.dot(rows,Plot.hexbin({fill:"count"},{x:"dose",y:"minutes",tip:true}))` or a density layer. |
| When is a pattern different by group? | Facet with `fx` or `fy`. Use `Plot.cell` for a matrix. For [maps](maps.md), project coordinates over geographic features with `Plot.geo`. |

## Native marks and helpers

`Plot.areaY` defaults to light fills and matching top lines.

Start with the marks alone. A filled `Plot.dot` and the samples on a default line with `marker:true` have matching colored centers. Plot sizes line markers with the stroke. Leave point radii, bar insets, corner radii and legend dimensions unset unless they communicate something. Use `r:"population"` for a size encoding or an explicit radius for emphasis. Preserve deliberate styling when editing.

For a stack, let one `Plot.barX` or `Plot.barY` use a fill channel. The outside of a contiguous stack rounds as a whole. An all-side `inset` shortens bars and can erase small values on phones. For category spacing alone, use `insetTop` and `insetBottom` on horizontal bars or `insetLeft` and `insetRight` on vertical bars.

For fractional rates, `x:{domain:[0,1],tickFormat:"%"}` labels 0.4 as 40%. The alternative `x:{percent:true,domain:[0,100]}` multiplies the data by 100 before scaling. With that option, `[0,1]` covers only the first percentage point.

Use native marks in paint order. A rule and a text annotation can share the same x value as the data. Plain `Plot.text`, `Plot.textX` and `Plot.textY` labels get contrasting ink and let taps through in `Plot.mount`. For labeled cells or dots, put `tip:true` on the data mark. Leave the label’s `fill` and `pointerEvents` unset unless it needs a specific color or interaction. Allow room for labels at phone width. Keep a reference label in a separate margin or the subtitle when it could cover a value. For a dense chart, label the exception and leave the full values in the tooltip.

For uncertainty over time, layer `Plot.ruleX(rows,{x:"time",y1:"low",y2:"high",marker:"tick",strokeWidth:1})` with `Plot.dot(rows,{x:"time",y:"mean",tip:true})`. Include uncertainty in the dot’s `title` when requested. Use the same marker on `Plot.ruleY` with `x1` and `x2` for horizontal intervals. Keep log endpoints in their original units and update both ends when controls change. `symbol:"stroke"` on a dot would look for a field called stroke. A `tickY` with an x channel requires a band scale and can hide measurements on a continuous time axis.

For part-to-whole comparisons, bars make close values easier to compare. For a [pie](components/pie.md), use `Plot.mount(host,{toggleSeries:true,marks:[Plot.pie({Food:40,Rent:60},{innerRadius:0})]})`. Omit `innerRadius` for a donut. The legend toggles slices and shares follow visible slices.

`Plot.mount` can redraw even on first display. Convert single-use data and channel iterators to arrays once, or return fresh inputs from a width callback. `Plot.plot` returns a snapshot. Native marks, transforms and callbacks work together. For a shared clickable key use the same table and series on each layer. Express subsets with Plot filters or selections. A separate table or a different color field can require a static key.

Keep one layer when points just emphasize the line. For example, `Plot.lineY(rows,{x:"day",y:"orders",marker:true,tip:true})` adds markers and inspection. Add `Plot.dot` when the points encode something different. Leave radius, stroke width and theme alone unless they carry meaning or the user requested them. Skip axis titles that merely repeat a heading or series name.

For a level that changes only at an event, use a step line and show enough time on both sides of the change.

For a [conversion funnel](components/funnel.md), use `Plot.mount(host,{marks:[Plot.funnel({Visits:420,Trials:105,Orders:42})]})`. Hover a stage for counts, share of entrants, step conversion and drop-off. Use native centered bars when the requested layout needs labels between stages.

Use `Plot.differenceY` to show crossings. Keep both values in each row and label the regions.

See [comparisons](comparisons.md) for clustered bars, floating bars, waterfalls and box plots.

## Histograms and frequency curves

For supplied class frequencies, keep each count on its original interval. Overlay a line through the class midpoints on the same count scale when requested. Use a smooth curve only when appropriate. Binning counts again or estimating a density changes their meaning.

Let Plot count observations in each bin. If you supply a `thresholds` array, include both outer edges. For example, `[0,5,10]` makes two bins. A separate `domain` does not extend the array. Check that the bin counts sum to the number of observations in range. For precomputed bins, pass their actual edges to `Plot.rectY` as `x1` and `x2`.

## Filters, panels and widgets

In an explorer, leave 16–24 px between controls, chart and table. Label moving guides with their meaning and current value, such as the selected count and break-even count. Update them with the inputs.

See [pickers](controls.md) for dates and Breakdown. Use labeled HTML controls or GenUI’s `chartPanel` for segmented choices. Here readers can hide a channel even though there are only two. Update the existing mount so their choice survives a day change. Supply the whole next set of options. Call `dispose()` when removing a mount or panel.

```js
const controls = host.appendChild(document.createElement("div"))
const view = host.appendChild(document.createElement("div"))
const panel = Plot.chartPanel(host)
const rows = [
  {day:"Mon",region:"East",channel:"Web",count:9}, {day:"Mon",region:"East",channel:"Store",count:4},
  {day:"Mon",region:"West",channel:"Web",count:12}, {day:"Mon",region:"West",channel:"Store",count:5},
  {day:"Tue",region:"East",channel:"Web",count:13}, {day:"Tue",region:"East",channel:"Store",count:6},
  {day:"Tue",region:"West",channel:"Web",count:8}, {day:"Tue",region:"West",channel:"Store",count:3}
]
const options = day => ({
  title:"Orders by region and channel",toggleSeries:true,
  marks:[Plot.barY(rows.filter(d => d.day === day), {x:"region",y:"count",fill:"channel",tip:true})]
})
const chart = panel.mount(view,options("Mon"))
function choose(day) {
  panel.segments(controls,"Day",["Mon","Tue"],day,choose)
  chart.update(options(day))
}
choose("Mon")
```

For a calendar or another widget read the composition guidance in `SKILL.md` and the matching widget guide for layout and imports. Use separate hosts in one fragment. Follow the usual wide-mode guidance for the visualization reference.

## Labeled heatmaps

Use the same rows and coordinates for the cells and their labels. Specify thresholds when the cutoff matters. Keep them fixed across filters and distinguish missing cells from zero.

## Comparing series

`Plot.areaY` defaults to light fills and matching top lines. Use separate lines to compare rates and overlapping populations.

Honor an explicit chart request. For weekly orders by region, verify that each order belongs to one region and the regions sum to each weekly total. Use `Plot.areaY(totals,{x:"week",y:"orders",tip:true})` for the total. With one row per week and region, use `Plot.areaY(rows,{x:"week",y:"orders",fill:"region",tip:true})` for the trend or `Plot.barY(rows,{x:"week",y:"orders",fill:"region",tip:true})` for bars. Set `toggleSeries:true` beside `marks` so the visible rows restack. Check that each tip reports its region’s count, even above another band. Keep cumulative endpoints out of the input.

For unique people, if the two groups cover the population and their intersection is known per period, stack mobile only, both and desktop only. Subtract both from each group before adding the overlap once. Otherwise compare the overlapping groups separately.

Use lines or grouped bars for peer series.

Leave axis ticks and date formats automatic unless requested. Put exact dates in the tip. For explicit ticks use short labels that fit on phones. Give Plot one row per observation. Parse times once, keep each series in drawing order and let the time scale place irregular dates. Equal instants compare even when the Date objects differ. Round only for display. Leave tick locations responsive unless particular values matter. On log axes pass positive measurements directly and preserve requested ticks and units in the reading.

Set `tip:true` on each data layer you want to inspect, even in a single-layer chart. For a stacked area, give `Plot.areaY` one row per date and series with a fill field. Keep any requested palette aligned across the legend and summary. For a channel format use `tip:{format:{x:"%b %d",y:",.0f"}}`. A mark's `title` takes over the content and can split a line into segments. Use `Plot.tip(rows,Plot.pointerX({...}))` when you need a separate target or channels. Deliberately positioned or painted SVG annotations keep their appearance. Use `tip:false` to suppress the mark's tip.

Match each swatch to the mark it identifies. If hue means site and shade means Actual or Target, encode the pair as one field, e.g. `fill:d=>d.site+" · "+d.measure`. Assign paired colors with `color:{domain,range,legend:true}`. Three sites then have six labeled swatches that also work in a copied image. On a shared categorical series the key is static through five entries. At six or more, provide working hide and restore controls. If someone asks to hide series, pass `toggleSeries:true` at the top of the mount even for two. Use `toggleSeries:false` to hold the view fixed. Two selectable series toggle individually. With three or more, double-click or Shift+Enter also isolates and restores. Both `color:{legend:true}` and `color:{legend:"swatches"}` request a visible key independently of interaction. Use `color:{legend:false}` to omit the key. For a second table, filter the shared rows first and rebuild every dependent layer with `view.update`. Continuous scales and ambiguous mappings stay static. If controls are required there, wire labeled buttons to filter and redraw with a fixed color domain. Verify every label, total and tip after hiding and restoring.

For sparse ordered categories give `x.domain` in the intended order. Include missing observations with null measurements to break a line. A single unstacked area with gaps can use `Plot.areaY(rows,{x:"day",y1:0,y2:"orders",tip:true})`. Implicit stacks follow Plot's missing-value rules. Keep category channels as fields or accessors and put display names on axes. In this Plot version wrapping a stacking key in a label object can change grouping.

## Bars and a line

Draw the line last. Start magnitude bars at zero. Use direct labels or a key. Reserve `Plot.barY` for categories or evenly spaced periods. For irregular intervals, use `Plot.rectY(rows,{x1:"start",x2:"end",y:"total"})` with real date bounds and `Plot.lineY` at the measured instants on the same time scale. Leave uncovered time empty. For point observations without interval bounds use dots or a line, with nulls for missing readings.

For supply and demand, stack the sources of supply if useful and overlay one demand value per period. For a daily trend and its seven-day average, use two lines and leave the average blank until the first full window.

If the user requests an overlay with different units, label each axis with its units and match it to its series color. Crossings between independent scales have no quantitative meaning.

## Shares when a series is hidden

For shares of the **visible total**, start with `Plot.barY(rows,{x:"day",y:"count",fill:"group",offset:"normalize",tip:true})`. The default tooltip pairs the share and count. A mark title or explicit value format replaces that reading.

Label segments with the share alone. Keep counts available in the tip or an accessible detail table, especially when the group total is 100. Print both on the segment only when requested and both fit after filtering.

Use the same stack for both layers so labels move with the bars. For counts use `Plot.text(rows,Plot.stackY({...stack,z:"group",text:"count"}))` with the same grouping and order as the bars. Leave text fill unset for automatic contrast. For percentages of nonnegative counts, compute the labels by day inside Plot. Hide Bike below and Monday's Walk label changes from 75% to 100%.

```js
const rows = [
  {day:"Mon",group:"Walk",count:3}, {day:"Mon",group:"Bike",count:1},
  {day:"Tue",group:"Walk",count:4}, {day:"Tue",group:"Bike",count:4}
]
const stack = {x:"day",y:"count",offset:"normalize"}
function shares(counts) {
  const total = counts.reduce((a,b)=>a+b,0)
  return Array.from(counts,n=>total ? Math.round(100*n/total)+"%" : "")
}
Plot.mount(host,{
  title:"Share of visible trips",toggleSeries:true,
  y:{label:null,tickFormat:".0%"},
  color:{legend:true},
  marks:[
    Plot.barY(rows,{...stack,fill:"group",tip:true}),
    Plot.text(rows,Plot.map({text:shares},{...Plot.stackY(stack),z:"day",text:"count"}))
  ]
})
```

For shares of the **original total**, stack precomputed fractions without normalization. Titles, labels and positions computed before filtering stay fixed. If they require the full layout, rebuild them from visible rows or keep the full chart fixed with a separate `Plot.legend`.

## Related plots and HTML colors

When panels share a left margin, allow for the longest formatted tick across all panels, tick padding and a row for any rotated title. Check minus signs and thousands separators at phone width. The short counts below fit in 48px. Longer ticks may need 64px or more. A single chart can leave the margin automatic.

Facet comparable small multiples. For separate plots, append sibling containers to the parent and mount one plot in each. Put the space between them on the parent. A mount replaces its children on redraw, so a chart or control appended inside it can disappear on resize. Align the left and right margins, share the horizontal domain, and keep the full series domain even if one panel lacks a series. Give distinct measures their own vertical scales. Use one key for linked plots. Here the first mount reports its hidden categories after each drawing. The second uses those same rows. With stock Plot, filter both tables from one external control before drawing.

Choose a range once for HTML and Plot. Here the first six theme colors are available as `Plot.designSystem.series`. Use an entry directly as a fixed `fill` or `stroke`. Append `...Plot.designSystem.extendedSeries` for six more, or supply your own range. For a continuous ramp use a Plot scheme or concrete colors that D3 can interpolate. For unmodified Plot use ordinary CSS colors and append `Plot.plot(options)` to each container. Define page tokens on a common ancestor. For saved charts on older runtimes, share explicit colors across HTML and Plot if a local token resolves differently.

```js
const rows = [
  {week:1,site:"East",orders:41,late:5}, {week:1,site:"West",orders:34,late:3},
  {week:2,site:"East",orders:49,late:4}, {week:2,site:"West",orders:43,late:2},
  {week:3,site:"East",orders:54,late:3}, {week:3,site:"West",orders:51,late:1}
]
const domain = ["East","West"], range = Plot.designSystem.series
const layout = {
  height:200, marginLeft:48, marginRight:20,
  x:{label:"Week",domain:[1,3],ticks:[1,2,3],tickFormat:"d"}
}
host.style.cssText = "display:grid;grid-template-columns:minmax(0,1fr);gap:24px"
const orders = document.createElement("div"), late = document.createElement("div")
const note = document.createElement("div")
note.style.cssText = `border-inline-start:4px solid ${range[1]};padding-inline-start:10px`
note.textContent = "West’s late orders fell from 3 to 1 as orders rose from 34 to 51."
host.replaceChildren(orders, late, note)
const dots = data => ({...layout,title:"Late orders",color:{domain,range,legend:false},
  marks:[Plot.dot(data,{x:"week",y:"late",fill:"site",tip:true})]})
const second = Plot.mount(late,dots(rows))
orders.addEventListener("plotrender",({detail:{hidden}})=>{
  note.hidden = hidden.includes("West")
  second.update(dots(rows.filter(d=>!hidden.includes(d.site))))
})
Plot.mount(orders,{...layout,x:{...layout.x,axis:null},title:"Orders",toggleSeries:true,color:{domain,range,legend:true},
  marks:[Plot.lineY(rows,{x:"week",y:"orders",stroke:"site",marker:true,tip:true})]})
```

## Side-by-side bars with one legend

For a continuous baseline across groups, set the outer facet padding to zero. Put the gap inside each group with the inner band scale. Let the mount draw the key. Keep ordinary facet spacing when the panels really are separate.

For one reading per bar use `tip:true`. For one reading per **month**, give a single `pointerX` tip the month and series. Here every series has at most one row per month. Span the first and last bands with `x1` and `x2` to center the target. Omitting them can shift the hit by half a band. Equal pointer heights keep a tall neighboring bar from winning. Hide these positioning fields in the reading.

```js
const rows = [
  {month:"Jan", series:"Actual", mwh:361}, {month:"Jan", series:"Target", mwh:346},
  {month:"Feb", series:"Actual", mwh:0},   {month:"Feb", series:"Target", mwh:345}
]
const fields = {fx:"month", fill:"series", y:"mwh"}
Plot.mount(host, {
  title:"Actual and target energy use",
  fx:{axis:"bottom", label:null, domain:["Jan","Feb"], padding:0, round:false},
  x:{axis:null, domain:["Actual","Target"], round:false, paddingInner:0.12, paddingOuter:0.45},
  y:{label:"MWh", grid:true},
  marks:[
    Plot.barY(rows, {...fields, x:"series", tip:false}),
    Plot.ruleY([0]),
    Plot.tip(rows, Plot.pointerX({
      ...fields, x1:()=>"Actual", x2:()=>"Target", py:0, maxRadius:Infinity,
      format:{x1:false, x2:false, py:false}
    }))
  ]
})
```

The same marks work in ordinary Plot with `host.replaceChildren(Plot.plot(options))`. Plot selects one datum. The themed card can also show peers in that facet. Keep missing values distinct from measured zeros.

## Custom SVG

When native marks cannot express the geometry, check the data, calculations, and coordinates offline. Label axes and units and leave room for the longest formatted label.

- Scope styles to the chart class so icons keep their own styles. Use `<line>` for straight segments. Set `fill="none"` on stroke-only paths and polylines so an open axis cannot fill in as a triangle. Preserve intentional fills.
- Put `data-tooltip` with the label, value, and units on the actual mark. Give decorative bands and leader lines `pointer-events: none`. For overlapping observations, group the values in one tooltip or let readers select a series to inspect each value.
- For canvas or other APIs that cannot parse CSS variables or `light-dark()`, resolve theme colors before drawing and redraw when the theme changes.

## Phone layouts and saved edits

When a reference rule is close to a value label, put the target in the subtitle or a dedicated axis tick. A 320px phone with 16px gutters leaves a 288px chart before margins. Allow for the label’s full width and offset, including the sign. Keep the mark at its true value. Check both sides of a movable limit at phone width, including after edits and reload. If the line crosses a segment name, move the name outside the plot or keep it in the adjacent key or table.

For small multiples, share the y scale and let Plot choose ticks unless readers need every label. When every date must stay visible, set a minimum width on the inner mount and let its parent scroll. Adjust for actual labels and use `--wide` for extra room.

Budget time labels against the width left after margins. A schedule with long event names may have room for only two or three clock ticks on a phone. Keep the requested time zone on the axis and in the tips.

Use a string to label the whole chart. On marks, `ariaLabel:"description"` reads a field. A missing field can remove an entire line or area. For fixed accessible text use `ariaLabel:()=>"Actual orders"` on that mark.

Design for a narrow card. When adding a target rule between bars and their labels, remember that the distance between two values shrinks while text stays the same size. Keep labels close to their bars. Move a nearby label to the clear side or name the target in the subtitle. Keep the original values and tooltips.

The mount exposes its ordinary label color as `var(--viz-label-ink,currentColor)` and surface as `var(--background,Canvas)`. Preserve any chosen colors. For text on changing fills leave automatic contrast in place and move the label or rule instead.

Leave tick selection to the mount where possible. A tick array computed from the initial width stays fixed after resizing. For custom controls use native buttons and `click`. Avoid selecting on touch start, touch hover or focus. Keep a short summary or useful values in the HTML when the answer would otherwise disappear if loading failed.

Prefer `Plot.mount` for resizing. For a custom map, observe width changes, ignore unchanged widths and defer a redraw that changes the observed element’s height until after the resize callback. This avoids repeated layout notifications in WebKit.

Copy the original fragment to a fresh absolute path such as `/charts/orders-2.html`. Edit the copy directly. Keep the saved imports, shorthand and display mode. Run `python3 scripts/render.py /charts/orders-2.html --check`, fix any errors, and return the new path in the visualization reference. Leave earlier responses and their files intact. Dashboard Pages use their own edit flow.

If marks vanish in an older saved chart, check the data fields and any fixed paints. Earlier theme palettes could return bare `light-dark(...)` strings. Plot reads these as field names in `fill` or `stroke`. Omit the paint or use a hex color to keep the old runtime. On iOS an old `data:text/javascript` import map can also prevent the entire chart from loading.

Only when asked to upgrade, replace the old Plot binding with the import in [Author and edit](SKILL.md#author-and-edit). Keep unrelated imports intact. Verify dynamic fields, layout and interaction in a preview when needed.

## Worked examples of analytical composition

Borrow the reasoning where it fits the question and data. Respect an explicit request for a particular chart.

### British GP · What produced the lead change?

A gap shows who led. Lap gains show how the lead changed. Align the two tracks on a single lap axis. Use the same driver colors in the leader strip, traces and table. A single scrubber moves both readings. The pit-lap filter affects only the pace view so the race history stays true. Mark the pass on the gap line, where its timing can be checked.

### Model size · Where do two estimates disagree?

Plot each model once using two estimates of size in billions of parameters. Matching log scales put agreement on the diagonal. Label which estimate is larger on either side. Check that the estimates have independent supporting data and flag shared assumptions. Muted ratio bands show the degree of agreement. Whiskers on the selected model show uncertainty in the fits. Year uses color and evidence quality uses shape. Switching between active and total parameters recomputes both estimates for the same selection.

### Checkout · Why did a rate fall when every group improved?

Align the overall and audience rows. Compare before and after rates on a shared percentage scale. Show signed changes in a separate column on a zero-centered percentage-point scale. Keep the signs visible. For conversion, a red loss among green gains makes the reversal visible. Keep traffic shares neutral. A control holds either period’s audience mix fixed so readers can test whether the reversal survives. Put the calculation behind an expandable explanation. A mix shift alone cannot establish causality.
