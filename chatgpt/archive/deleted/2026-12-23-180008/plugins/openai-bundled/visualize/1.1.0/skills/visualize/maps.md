# Maps

- Let the map dominate. Use at most one compact detail area and only requested controls. Use schematic maps only when asked.
- Use published boundaries and sourced [longitude, latitude] pairs. Start with `Plot.geo` for boundaries and overlay points with `Plot.dot` using longitude for x and latitude for y. Set one top-level `projection` for every layer. Use `d3-geo` for custom projection or drawing needs beyond Plot. For local points, include neighborhood or street context. Keep the full region behind partial data.
- Prefer verified GeoJSON. Prepare it before saving and insert it programmatically into the fragment. The sandbox blocks network `fetch`. Never invent outlines, guess atlas paths or import raw JSON as JavaScript. If geometry is unavailable, explain the gap and keep the data usable.
- For TopoJSON, convert the matching object with `topojson-client@3.1.0` during preparation. In `us-atlas@3.0.1`, use `states-10m.json` with `objects.states` or `counties-10m.json` with `objects.counties`. Keep two-digit state or five-digit county FIPS strings. For ZIP/ZCTA or city boundaries use Census or local open data.
- For countries, [the world atlas](https://esm.sh/@d3-maps/atlas@1.0.0/world/countries/countries-110m) uses `feature(world, world.objects.features).features`. Match ISO3 to `feature.properties.id` as text. Verify keys for other sources. Check unmatched rows, missing regions, labels and projected positions before delivery.

For the 50 states and DC, supply the corresponding `us-atlas` GeoJSON `features` and one row per state with a fractional rate. Preserve zero and distinguish unavailable values.

```js
const rates = new Map(rows.map(d => [String(d.fips).padStart(2, "0"), d.rate]))
const rate = d => rates.get(d.id)
const pct = v => v == null ? "Unavailable" : (100 * v).toFixed(1) + "%"
Plot.mount(host, {
  projection: "albers-usa",
  color: {type:"linear", scheme:"blues", unknown:"#aaa", legend:true, label:"Rate", tickFormat:".0%"},
  marks: [Plot.geo(features, {
    fill: rate, tip: true, title: d => d.properties.name + " · " + pct(rate(d))
  })]
})
```
