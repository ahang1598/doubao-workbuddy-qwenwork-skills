# Comparing groups and changes

Use these examples with the [inline fragment](SKILL.md#author-and-edit). Native examples also work with `host.append(Plot.plot(options))` in stock Observable Plot.

## Clustered columns

Put the group on `fx` and the series on `x`. Make neighboring frames touch so the grid and baseline meet. Leave a larger gap between groups than between bars. For horizontal bars use `fy` and `y` for the two groups and swap the value axis. Keep independent panel spacing for actual small multiples.

```js
const rows = [
  {month:"Jan",site:"East",orders:12}, {month:"Jan",site:"West",orders:9},
  {month:"Feb",site:"East",orders:16}, {month:"Feb",site:"West",orders:14}
]
Plot.mount(host,{
  fx:{axis:"bottom",label:null,domain:["Jan","Feb"],padding:0,round:false},
  x:{axis:null,paddingInner:0.08,paddingOuter:0.4,round:false},
  y:{grid:true},color:{legend:true},
  marks:[
    Plot.ruleY([0]),
    Plot.barY(rows,{fx:"month",x:"site",y:"orders",fill:"site",tip:true})
  ]
})
```

For a single reading across each cluster see [paired inspection](chart-examples.md#side-by-side-bars-with-one-legend).

## Waterfalls

For a starting balance and signed changes, the [waterfall widget](components/waterfall.md) computes both totals and running balances, assigns gain and loss colors, fits labels on narrow screens and supplies a balance readout. Give each change a distinct name. Sort independent drivers by descending signed change even if the prompt lists them out of order. Put the largest gain first, then smaller gains, then losses from smallest magnitude to largest. Keep an explicit sequence, dates or causal steps. For ARR in millions, `Plot.waterfall({New:3,Expansion:2,Downgrades:-1,Churn:-2},{beginning:6})` computes Ending at $8M with standard hover. For dollars use plot-level `y:{label:"Revenue",tickFormat:"$~s"}` ($80k). For counts use `y:{label:"Orders"}`. Small changes on a large balance use the outer labeled grid lines as bounds. The accessible description explains the omitted zero. Use `focus:false` to keep zero.

```js
const changes = [{step:"Sales",change:45},{step:"Rent",change:-18}]
Plot.mount(host,{title:"Balance ($)",marks:[
  Plot.waterfall(changes,{x:"step",y:"change",beginning:100})
]})
```

Float changes between consecutive balances. Use supplied endpoints or accumulate deltas as below. Anchor totals at zero. Keep the original order and label signed changes above the higher endpoint. Keep full precision until formatting for display. For subtotals, connectors or custom labels, layer native marks. Give long labels a minimum chart width inside a scrolling parent so both amounts and categories stay readable.

```js
const changes = [{step:"Sales",change:45},{step:"Rent",change:-18}]
let balance = 100
const rows = [{step:"Start",start:0,end:balance,kind:"Total"}]
for (const {step,change} of changes) {
  const start = balance
  balance += change
  rows.push({step,start,end:balance,change,kind:change<0?"Loss":"Gain"})
}
rows.push({step:"End",start:0,end:balance,kind:"Total"})
const fmt = new Intl.NumberFormat("en",{maximumFractionDigits:2}).format
const amount = d => (d.change>0?"+":"")+fmt(d.change??d.end)
Plot.mount(host,{
  title:"Balance ($)",marginTop:28,color:{domain:["Total","Loss","Gain"]},
  x:{domain:rows.map(d=>d.step),label:null},
  marks:[
    Plot.barY(rows,{x:"step",y1:"start",y2:"end",fill:"kind",tip:true,
      title:d=>d.step+" "+amount(d)+"\nBalance "+fmt(d.end)}),
    Plot.text(rows,{x:"step",y:d=>Math.max(d.start,d.end),text:amount,dy:-10})
  ]
})
```

## Box plots

Use native boxes for horizontal layouts or layering. Plot draws the quartiles, median, whiskers and outliers from raw samples. Adding all samples as dots can draw an outlier twice. Map a category to color through its field.

```js
const rows = [4,5,6,7,16,5,6,7,8,9].map((days,i)=>({team:i<5?"A":"B",days}))
Plot.mount(host,{title:"Days by team",marks:[Plot.boxX(rows,{x:"days",y:"team",fill:"team"})]})
```

For raw samples, `Plot.boxY` gives a native vertical comparison. Use the [box widget](components/box.md) for a grouped readout, named samples or supplied quartiles. The default Tukey whiskers reach observations inside the 1.5 IQR fences. Use `whiskers:"minMax"` only for full ranges. Pass reviewed summaries as rows with an `x` field and omit `y` to preserve supplied quartiles.

```js
Plot.mount(host,{marks:[Plot.box({A:[4,5,6,7,16],B:[5,6,7,8,9]},{label:"Days",color:"name"})]})
```
