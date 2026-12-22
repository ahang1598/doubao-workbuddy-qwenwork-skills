# Maps

- Let the map dominate. Use at most one compact detail area and only requested controls. Use schematic maps only when asked.
- Start with the user's geometry or trusted GeoJSON. Embed it rather than fetching at render time. If boundaries are unavailable, plot sourced coordinates or explain the gap and show a chart or table. Never invent outlines.
- For U.S. Census boundaries, prefer [us-atlas@3.0.1](https://cdn.jsdelivr.net/npm/us-atlas@3.0.1/) (2017): `states-10m.json` or `counties-10m.json`. Keep two-digit state or five-digit county FIPS strings. The county file also includes states. Use `states-albers-10m.json` only with the identity projection.
- For countries, prefer Natural Earth via [world-atlas@2.0.2](https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/): `countries-110m.json` or `countries-50m.json` for finer detail. Match three-digit ISO strings in `feature.id`. The [@d3-maps/atlas alternative](https://cdn.jsdelivr.net/npm/@d3-maps/atlas@1.0.0/dist/world/countries/countries-110m.json) uses three-letter codes in `feature.properties.id`.
- Credit the boundary source and vintage below the map. Keep applicable license notices with it, e.g. in a compact “Sources and licenses” disclosure. Census boundaries are statistical, not legal descriptions; country borders don't imply endorsement of territorial claims.
- Use `Plot.geo` for GeoJSON features (not raw TopoJSON) and `Plot.dot` for points (x: longitude, y: latitude) with one shared projection. Keep the full region behind partial data. Check unmatched rows, labels and positions.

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
