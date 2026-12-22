# Date range

```html
<div class="visualize-controls">
  <dash-date-range default-range="14d"></dash-date-range>
</div>
<div id="trend"></div>
<script type="module">
  import * as Plot from "https://persistent.oaistatic.com/plugins/visualize/charts/1.13.7/plot.js";
  import "https://persistent.oaistatic.com/plugins/visualize/charts/1.13.7/controls.js";
  // Add the rows and change handler here.
</script>
```

Use ISO dates for bounds. Read the committed range on change. Presets commit immediately. Manual dates wait for Apply.

```js
const dates = document.querySelector("dash-date-range");
dates.bounds = { start: "2026-04-01", end: "2026-04-21" };
function draw() {
  const period = dates.value;
  const visible = period
    ? rows.filter((d) => period.start <= d.day && d.day <= period.end)
    : [];
  render(visible);
}
dates.addEventListener("change", draw);
draw();
```

Here `render` is the composition's own draw function. Use the latest covered reporting day as the end of a rolling window. Manual dates stay fixed while covered. Update bounds when data changes. Assigning the dates back would turn a rolling choice into a fixed one. `dates.value = null` restores the configured default. Programmatic changes are silent, so redraw after setting them.
