#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多店铺作战大屏 生成器
========================
读取多店铺月度运营数据 (CSV / XLSX)，输出单文件离线 HTML 作战大屏（深色科技风）。

用法:
    python generate_dashboard.py --input data.csv --output warroom.html
    python generate_dashboard.py --output demo.html          # 用内置示例数据

说明:
    - 数据格式见 references/schema.md（长表：每行=某店某月一条记录）
    - 输出为单文件 HTML，除 ECharts CDN 外无任何外部依赖
    - 视觉风格对齐 WorkBuddy 作战大屏（暗底 + 青/紫高亮 + 发光 KPI 卡 + 科技角标面板）
    - 如需完全离线，把 https://cdn.jsdelivr.net/npm/echarts 下载到同目录，
      并将下方 TEMPLATE 里的 CDN <script> 改为 <script src="echarts.min.js">
"""
import argparse
import csv
import json
import os
import re
import sys

# ---------- 列名识别 ----------
ALIASES = {
    "store": ["店铺", "店名", "store", "shop", "门店"],
    "month": ["月份", "月", "month", "date", "时间"],
    "gmv": ["gmv", "销售额", "成交金额", "销售额(元)", "sales"],
    "target": ["目标", "销售目标", "月度目标", "业绩目标", "目标gmv", "target", "goal"],
    "orders": ["订单数", "订单", "orders", "order_cnt"],
    "aov": ["客单价", "aov", "件单价"],
    "price": ["售价", "单价", "吊牌价", "price", "定价"],
    "promo": ["推广费", "广告费", "投流", "promo", "ad_spend", "广告花费"],
    "fee": ["费用", "成本", "fee", "cost", "平台扣点", "扣点"],
    "gross": ["毛利", "gross", "毛利润"],
    "profit": ["净利润", "利润", "profit", "net", "净利"],
    "roi": ["roi", "roi值"],
    "conv": ["转化率", "conv", "conversion", "转化"],
    "refund_rate": ["退货率", "退款率", "退货退款率", "refund_rate", "return_rate"],
}

METRIC_LABELS = {
    "gmv": "GMV", "target": "目标", "orders": "订单数", "aov": "客单价",
    "price": "售价", "promo": "推广费", "fee": "费用", "gross": "毛利",
    "profit": "净利润", "roi": "ROI", "conv": "转化率(%)",
    "refund_rate": "退货率(%)",
}

METRIC_KEYS = ["gmv", "target", "orders", "aov", "price", "promo", "fee", "gross",
              "profit", "roi", "conv", "refund_rate"]


def norm_header(h):
    return re.sub(r"[\s()（）]", "", str(h).strip().lower())


def detect_cols(headers):
    norm = [norm_header(h) for h in headers]
    mapping = {}
    for key, aliases in ALIASES.items():
        for al in aliases:
            if norm_header(al) in norm:
                mapping[key] = headers[norm.index(norm_header(al))]
                break
    extras = []
    for h in headers:
        if h in mapping.values():
            continue
        lk = norm_header(h)
        if lk not in ("store",) and lk not in [norm_header(x) for x in mapping.values()]:
            extras.append(h)
    return mapping, extras


def to_num(v):
    if v is None:
        return 0.0
    s = str(v).replace(",", "").replace("%", "").replace("元", "").strip()
    if s == "" or s in ("-", "—", "nan", "None"):
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def read_rows(path):
    ext = os.path.splitext(path)[1].lower()
    rows = []
    if ext == ".xlsx":
        try:
            import openpyxl
        except ImportError:
            sys.exit("读取 xlsx 需要 openpyxl：pip install openpyxl，或先把文件另存为 CSV")
        wb = openpyxl.load_workbook(path, data_only=True)
        ws = wb.active
        data = list(ws.values)
        headers = [str(x) for x in data[0]]
        for r in data[1:]:
            rows.append({headers[i]: r[i] for i in range(min(len(headers), len(r)))})
    else:
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                rows.append(dict(r))
    return rows


def build_records(rows):
    if not rows:
        return [], []
    headers = list(rows[0].keys())
    mapping, extras = detect_cols(headers)
    recs = []
    for r in rows:
        rec = {"store": str(r.get(mapping["store"], "未命名")).strip(),
               "month": str(r.get(mapping["month"], "未知")).strip()}
        for k in METRIC_LABELS:
            if k in mapping:
                rec[k] = to_num(r.get(mapping[k]))
        for ex in extras:
            rec["ex__" + ex] = to_num(r.get(ex))
        recs.append(rec)
    return recs, extras


def sample_data():
    # 每行：(店铺, GMV, 目标, 订单数, 推广费, 费用, 净利润, ROI, 转化率, 售价, 退货率%)
    base = [
        ("天猫1店", 420000, 400000, 3800, 52000, 31000, 88000, 4.1, 3.2, 159, 9.5),
        ("天猫1店", 398000, 420000, 3510, 49000, 30000, 81000, 3.9, 3.0, 159, 10.2),
        ("天猫1店", 455000, 430000, 4020, 54000, 33000, 96000, 4.3, 3.3, 159, 8.8),
        ("京东店", 265000, 280000, 2100, 31000, 22000, 54000, 3.6, 2.7, 179, 11.4),
        ("京东店", 301000, 290000, 2380, 33000, 23000, 63000, 3.8, 2.9, 179, 10.6),
        ("京东店", 342000, 320000, 2560, 35000, 24000, 71000, 4.0, 3.0, 179, 9.1),
        ("抖店", 180000, 200000, 2600, 28000, 15000, 31000, 3.2, 4.1, 99, 14.2),
        ("抖店", 225000, 210000, 3100, 30000, 16000, 42000, 3.5, 4.3, 99, 13.5),
        ("抖店", 268000, 250000, 3600, 33000, 17000, 52000, 3.7, 4.4, 99, 12.1),
        ("小红书店", 96000, 110000, 1400, 18000, 9000, 14000, 2.9, 5.1, 89, 16.8),
        ("小红书店", 118000, 105000, 1620, 20000, 9800, 19000, 3.1, 5.3, 89, 15.2),
        ("小红书店", 132000, 120000, 1810, 21000, 10200, 22000, 3.3, 5.4, 89, 14.4),
    ]
    months = ["2026-01", "2026-02", "2026-03"]
    recs = []
    for i, (store, gmv, target, orders, promo, fee, profit, roi, conv, price, rr) in enumerate(base):
        recs.append({"store": store, "month": months[i % 3],
                     "gmv": gmv, "target": target, "orders": orders, "aov": gmv / orders,
                     "price": price, "promo": promo, "fee": fee, "gross": gmv - fee,
                     "profit": profit, "roi": roi, "conv": conv, "refund_rate": rr})
    return recs, []


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>多店铺作战大屏</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;700;900&family=Rajdhani:wght@500;700&family=JetBrains+Mono&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js"></script>
<style>
  :root{
    --bg:#0b1020; --panel:#121a32; --panel2:#0f1730; --line:#22304f;
    --txt:#eaf1fb; --muted:#9fb2d4; --accent:#36d1ff; --accent2:#7c5cff;
    --good:#22c55e; --bad:#ef4444; --warn:#f59e0b; --gold:#ffd166;
    --f-num:'Rajdhani','Noto Sans SC','PingFang SC','Microsoft YaHei',sans-serif;
    --f-mono:'JetBrains Mono','Noto Sans SC',monospace;
  }
  *{box-sizing:border-box}
  html,body{margin:0;height:100%}
  body{background:
      radial-gradient(1200px 620px at 18% -8%,rgba(38,92,255,.12),transparent 55%),
      radial-gradient(1000px 560px at 85% 110%,rgba(20,220,255,.07),transparent 55%),
      var(--bg);
    color:var(--txt);
    font-family:'Noto Sans SC','PingFang SC','Microsoft YaHei',system-ui,sans-serif;}
  .topbar{display:flex;align-items:center;gap:16px;padding:14px 22px;
    background:linear-gradient(90deg,#0e1730,#142042);
    border-bottom:1px solid var(--line);position:sticky;top:0;z-index:50}
  .topbar h1{margin:0;font-size:24px;font-weight:900;letter-spacing:2px;
    background:linear-gradient(90deg,#36d1ff,#7c5cff);-webkit-background-clip:text;background-clip:text;color:transparent}
  .topbar .sub{color:var(--muted);font-size:12.5px;letter-spacing:1px;margin-top:2px}
  .topbar .meta{margin-left:auto;display:flex;gap:18px;align-items:center;color:var(--muted);font-size:13px}
  .topbar .clock{font-family:var(--f-mono);color:var(--accent);font-size:15px}
  .wrap{padding:18px 22px 50px;max-width:1480px;margin:0 auto}
  .kpis{display:grid;grid-template-columns:repeat(12,1fr);gap:12px;margin-bottom:16px}
  .kpi.s2{grid-column:span 2}.kpi.s3{grid-column:span 3}.kpi.s4{grid-column:span 4}
  @media(max-width:1100px){.kpis{grid-template-columns:repeat(6,1fr)}
    .kpi.s2,.kpi.s3,.kpi.s4{grid-column:span 2}}
  @media(max-width:720px){.kpis{grid-template-columns:repeat(2,1fr)}
    .kpi.s2,.kpi.s3,.kpi.s4{grid-column:span 1}}
  .kpi{position:relative;background:linear-gradient(135deg,#13203f,#0e1830);
    border:1px solid var(--line);border-radius:12px;padding:14px 16px;overflow:hidden}
  .kpi::before,.kpi::after{content:'';position:absolute;width:12px;height:12px;border-color:rgba(70,190,255,.6);border-style:solid}
  .kpi::before{top:-1px;left:-1px;border-width:2px 0 0 2px}
  .kpi::after{bottom:-1px;right:-1px;border-width:0 2px 2px 0}
  .kpi .label{color:var(--muted);font-size:12.5px}
  .kpi .val{font-size:23px;font-weight:700;margin-top:6px;font-family:var(--f-num);
    font-variant-numeric:tabular-nums;letter-spacing:.5px;color:var(--txt)}
  .kpi.good .val{color:var(--good)} .kpi.bad .val{color:var(--bad)} .kpi.hl .val{color:var(--accent)}
  .grid{display:grid;grid-template-columns:repeat(12,1fr);gap:14px}
  .panel{position:relative;background:linear-gradient(180deg,rgba(24,38,74,.55),rgba(9,15,32,.85));
    border:1px solid rgba(56,124,246,.22);border-radius:10px;padding:10px 14px 6px;min-width:0}
  .panel::before,.panel::after{content:'';position:absolute;width:14px;height:14px;border-color:rgba(70,190,255,.7);border-style:solid;pointer-events:none}
  .panel::before{top:-1px;left:-1px;border-width:2px 0 0 2px;border-radius:9px 0 0 0}
  .panel::after{bottom:-1px;right:-1px;border-width:0 2px 2px 0;border-radius:0 0 9px 0}
  .panel h3{margin:0 0 6px;font-size:14px;font-weight:700;color:var(--txt);
    display:flex;justify-content:space-between;align-items:center}
  .panel h3 .hint{font-size:11px;color:var(--muted);font-weight:400}
  .span5{grid-column:span 5}.span6{grid-column:span 6}.span7{grid-column:span 7}.span12{grid-column:span 12}
  .chartbox{position:relative;height:300px}
  .tablepanel{grid-column:span 12}
  .tbl-scroll{max-height:340px;overflow:auto}
  table{width:100%;border-collapse:collapse;font-size:13px}
  th,td{border:1px solid var(--line);padding:5px 8px;text-align:right;color:var(--txt)}
  th{background:rgba(20,30,55,.9);position:sticky;top:0;color:var(--muted);font-weight:600}
  tbody tr:nth-child(even){background:rgba(255,255,255,.025)}
  tbody tr:hover{background:rgba(54,209,255,.06)}
  td input{border:none;width:90px;text-align:right;font:inherit;background:transparent;color:var(--txt)}
  td input:focus{outline:1px solid var(--accent);background:rgba(54,209,255,.08)}
  .toolbar{display:flex;gap:10px;flex-wrap:wrap;margin:8px 0}
  button{font:inherit;border:1px solid var(--accent);background:rgba(54,209,255,.14);color:var(--accent);
    border-radius:8px;padding:6px 14px;cursor:pointer;transition:.18s}
  button:hover{background:rgba(54,209,255,.26)}
  button.ghost{background:transparent;color:var(--muted);border-color:var(--line)}
  .note{font-size:12px;color:var(--muted);margin-top:6px}
  .good{color:var(--good)!important} .bad{color:var(--bad)!important}
</style>
</head>
<body>
<div id="demobar" style="display:none;background:linear-gradient(90deg,#7a1d1d,#b91c1c);color:#fff;font-size:13px;font-weight:700;letter-spacing:1px;padding:8px 22px;text-align:center;border-bottom:1px solid #fca5a5;position:sticky;top:0;z-index:60">⚠️ 示例数据（非真实经营数据）· 仅用于版式预览 · 请勿当作真实数据引用</div>
<div class="topbar">
  <div>
    <h1>多店铺作战大屏</h1>
    <div class="sub">WAR-ROOM · 多平台实时经营作战中心</div>
  </div>
  <div class="meta">
    <span id="meta"></span>
    <span class="clock" id="clock"></span>
  </div>
</div>
<div class="wrap">
  <div class="kpis" id="kpis"></div>
  <div class="grid" id="grid">
    <div class="panel span5" draggable="true" data-w="cmp"><h3>店铺 GMV 对比 <span class="hint">拖拽排序</span></h3><div class="chartbox" id="cCmp"></div></div>
    <div class="panel span7" draggable="true" data-w="trend"><h3>月度 GMV 趋势（每店一线）<span class="hint">拖拽排序</span></h3><div class="chartbox" id="cTrend"></div></div>
    <div class="panel span6" draggable="true" data-w="rate"><h3>各店目标达成率 <span class="hint">拖拽排序</span></h3><div class="chartbox" id="cRate"></div></div>
    <div class="panel span6" draggable="true" data-w="gap"><h3>各店目标缺口（按缺口排序）<span class="hint">拖拽排序</span></h3><div class="chartbox" id="cGap"></div></div>
    <div class="panel span6" draggable="true" data-w="pf"><h3>各店 推广费 vs 净利润<span class="hint">拖拽排序</span></h3><div class="chartbox" id="cPf"></div></div>
    <div class="panel span6" draggable="true" data-w="roi"><h3>各店 ROI 对比<span class="hint">拖拽排序</span></h3><div class="chartbox" id="cRoi"></div></div>
    <div class="panel tablepanel" draggable="true" data-w="tbl"><h3>数据明细（可编辑）<span class="hint">拖拽排序 · 编辑后点重算</span></h3>
      <div class="toolbar"><button onclick="addRow()">+ 增行</button><button class="ghost" onclick="recompute()">重算看板</button></div>
      <div class="tbl-scroll"><table id="tbl"></table></div>
      <div class="note">编辑单元格或增/删行后点「重算看板」，图表按当前数据重绘。拖拽顺序仅存于本机浏览器。</div>
    </div>
  </div>
</div>
<script>
const RAW = __DATA_JSON__;
if(RAW.isDemo){document.getElementById('demobar').style.display='block';}
let rows = RAW.rows.slice();
const metrics = RAW.metrics;
const METRIC_LABELS = RAW.metricLabels || {};
const C={cyan:"#36d1ff",purple:"#7c5cff",gold:"#ffd166",green:"#22c55e",red:"#ef4444",dim:"#8aa0c4"};
const STORE_COLORS=['#36d1ff','#7c5cff','#22c55e','#f59e0b','#ef4444','#3fb6e8','#e08ac0','#a78bfa'];
const fmt=n=>(Math.abs(n)>=1e8?(n/1e8).toFixed(2)+'亿':Math.abs(n)>=1e4?(n/1e4).toFixed(1)+'万':Math.round(n).toLocaleString());
const pct=n=>(n).toFixed(1)+'%';
function uniq(a){return [...new Set(a)];}
let stores=uniq(rows.map(r=>r.store));
let months=uniq(rows.map(r=>r.month)).sort();
function sumBy(s,m){return rows.filter(r=>r.store===s).reduce((a,r)=>a+(+r[m]||0),0);}
function avgBy(s,m){const rs=rows.filter(r=>r.store===s);return rs.length?rs.reduce((a,r)=>a+(+r[m]||0),0)/rs.length:0;}
function avgField(m){const vs=rows.map(r=>+r[m]).filter(v=>v>0);return vs.length?vs.reduce((a,b)=>a+b,0)/vs.length:0;}
function hasTarget(){return metrics.includes('target')&&rows.some(r=>+r.target>0);}
function storeStat(s){const g=sumBy(s,'gmv'),t=sumBy(s,'target');
  return {gmv:g,target:t,rate:t>0?g/t*100:null,gap:t>0?t-g:null};}
function totals(){const t={};metrics.forEach(m=>t[m]=rows.reduce((a,r)=>a+(+r[m]||0),0));return t;}
const AX={axisLine:{lineStyle:{color:"rgba(90,120,180,.35)"}},axisTick:{show:false},
  axisLabel:{color:C.dim,fontSize:11},splitLine:{lineStyle:{color:"rgba(70,110,190,.12)"}}};
function tip(){return{backgroundColor:"rgba(10,17,36,.96)",borderColor:"rgba(90,150,255,.4)",borderWidth:1,
  padding:[10,14],textStyle:{color:"#e6edf7",fontSize:12},extraCssText:"box-shadow:0 8px 30px rgba(0,0,0,.5);border-radius:8px"};}
const charts={};
function mk(id){const el=document.getElementById(id);if(!el)return null;
  if(charts[id])charts[id].dispose();charts[id]=echarts.init(el,null,{renderer:"canvas"});return charts[id];}

function renderKPI(){
  const t=totals();
  const hasTarget=metrics.includes('target')&&t.target>0;
  const cards=[];
  cards.push(['总GMV', fmt(t.gmv),'hl']);
  if(hasTarget){
    const rate=t.gmv/(t.target||1)*100;
    const gap=t.target-t.gmv;
    cards.push(['总目标', fmt(t.target),'']);
    cards.push(['达成率', pct(rate), rate>=100?'good':(rate>=80?'':'bad')]);
    cards.push([gap>=0?'目标缺口':'超额完成', fmt(Math.abs(gap)), gap>=0?'bad':'good']);
  }
  cards.push(['总订单', fmt(t.orders),'']);
  cards.push(['平均客单价', fmt(t.gmv/(t.orders||1)),'']);
  cards.push(['总推广费', fmt(t.promo),'']);
  cards.push(['推广费占比', pct(t.promo/(t.gmv||1)*100),'']);
  cards.push(['总净利润', fmt(t.profit), t.profit>=0?'good':'bad']);
  if(metrics.includes('refund_rate')){
    const rr=avgField('refund_rate');
    cards.push(['平均退货率', rr?pct(rr):'—', rr>15?'bad':(rr>8?'':'good')]);
  }
  // 列数自适应：让最后一行填满，不留半行空位
  const n=cards.length;
  const cols=n<=6?n:(n<=8?4:(n<=10?5:6));
  const span=Math.max(2,Math.floor(12/cols));
  const box=document.getElementById('kpis');
  box.style.gridTemplateColumns='repeat('+cols+',1fr)';
  box.innerHTML=cards.map(c=>
    `<div class="kpi ${c[2]}" style="grid-column:span ${span}"><div class="label">${c[0]}</div><div class="val">${c[1]}</div></div>`).join('')
    + '<div style="grid-column:span '+span+';display:none"></div>';
  document.getElementById('meta').textContent=`店铺 ${stores.length} · 月份 ${months.length} · 记录 ${rows.length}`;
}

function renderCmp(){
  const ranked=stores.slice().sort((a,b)=>sumBy(b,'gmv')-sumBy(a,'gmv'));
  const data=ranked.map(s=>sumBy(s,'gmv'));
  const ch=mk('cCmp');
  ch.setOption({
    grid:{left:90,right:64,top:10,bottom:10},
    tooltip:Object.assign({trigger:'axis',axisPointer:{type:'shadow'}},tip()),
    xAxis:Object.assign({type:'value',axisLabel:{color:C.dim,fontSize:11,formatter:v=>fmt(v)}},AX),
    yAxis:Object.assign({type:'category',data:ranked,axisLabel:{color:C.dim,fontSize:11}},AX),
    series:[{type:'bar',barWidth:'55%',
      data:data.map(v=>({value:v,itemStyle:{color:new echarts.graphic.LinearGradient(0,0,1,0,
        [{offset:0,color:C.cyan},{offset:1,color:C.purple}])}})),
      label:{show:true,position:'right',color:'#eaf1fb',fontSize:11,formatter:p=>fmt(p.value)}}]
  });
}

function renderTrend(){
  const ds=stores.map((s,i)=>({name:s,type:'line',smooth:true,symbol:'circle',symbolSize:5,
    lineStyle:{width:2.4,color:STORE_COLORS[i%STORE_COLORS.length]},
    itemStyle:{color:STORE_COLORS[i%STORE_COLORS.length]},
    data:months.map(m=>{const r=rows.find(x=>x.store===s&&x.month===m);return r?+r.gmv||0:null;})}));
  const ch=mk('cTrend');
  ch.setOption({
    grid:{left:58,right:20,top:34,bottom:30},
    tooltip:Object.assign({trigger:'axis'},tip()),
    legend:{data:stores,textStyle:{color:C.dim,fontSize:11},top:0,type:'scroll'},
    xAxis:Object.assign({type:'category',data:months,boundaryGap:false},AX),
    yAxis:Object.assign({type:'value',axisLabel:{color:C.dim,fontSize:11,formatter:v=>fmt(v)}},AX),
    series:ds
  });
}

function renderRate(){
  const ch=mk('cRate');
  if(!hasTarget()){ch.setOption({title:{text:'未提供「目标」列，无法算达成率',left:'center',top:'center',
    textStyle:{color:C.dim,fontSize:13,fontWeight:'normal'}},series:[]});return;}
  const st=stores.map(s=>({s,...storeStat(s)}));
  const ranked=st.slice().sort((a,b)=>(b.rate??-1)-(a.rate??-1));
  const data=ranked.map(x=>({value:x.rate==null?0:+x.rate.toFixed(1),
    itemStyle:{color:x.rate==null?C.dim:(x.rate>=100?C.green:(x.rate>=80?C.gold:C.red))}}));
  ch.setOption({
    grid:{left:58,right:46,top:16,bottom:30},
    tooltip:Object.assign({trigger:'axis',axisPointer:{type:'shadow'},
      formatter:p=>{const x=ranked[p[0].dataIndex];return `${x.s}<br/>GMV ${fmt(x.gmv)} / 目标 ${fmt(x.target)}<br/>达成率 ${x.rate==null?'—':x.rate.toFixed(1)+'%'}<br/>缺口 ${x.gap==null?'—':fmt(x.gap)}`;}},tip()),
    xAxis:Object.assign({type:'category',data:ranked.map(x=>x.s),
      axisLabel:{color:C.dim,fontSize:10,interval:0,rotate:stores.length>5?20:0}},AX),
    yAxis:Object.assign({type:'value',max:120,axisLabel:{color:C.dim,fontSize:11,formatter:'{value}%'}},AX),
    series:[{type:'bar',barWidth:'48%',data:data,
      label:{show:true,position:'top',color:'#eaf1fb',fontSize:11,formatter:p=>p.value+'%'}}]
  });
}

function renderGap(){
  const ch=mk('cGap');
  if(!hasTarget()){ch.setOption({title:{text:'未提供「目标」列，无法算缺口',left:'center',top:'center',
    textStyle:{color:C.dim,fontSize:13,fontWeight:'normal'}},series:[]});return;}
  const st=stores.map(s=>({s,...storeStat(s)})).filter(x=>x.gap!=null);
  const ranked=st.slice().sort((a,b)=>b.gap-a.gap);
  ch.setOption({
    grid:{left:90,right:70,top:12,bottom:24},
    tooltip:Object.assign({trigger:'axis',axisPointer:{type:'shadow'},
      formatter:p=>{const x=ranked[p[0].dataIndex];return `${x.s}<br/>缺口 ${fmt(x.gap)}<br/>达成率 ${x.rate==null?'—':x.rate.toFixed(1)+'%'}`;}},tip()),
    xAxis:Object.assign({type:'value',axisLabel:{color:C.dim,fontSize:11,formatter:v=>fmt(v)}},AX),
    yAxis:Object.assign({type:'category',data:ranked.map(x=>x.s),axisLabel:{color:C.dim,fontSize:11}},AX),
    series:[{type:'bar',barWidth:'55%',
      data:ranked.map(x=>{const g=x.gap>0
        ? new echarts.graphic.LinearGradient(0,0,1,0,[{offset:0,color:C.red},{offset:1,color:'#f97316'}])
        : new echarts.graphic.LinearGradient(0,0,1,0,[{offset:0,color:C.green},{offset:1,color:'#34d399'}]);
        return {value:x.gap,itemStyle:{color:g}};}),
      label:{show:true,position:'right',color:'#eaf1fb',fontSize:11,formatter:p=>fmt(p.value)}}]
  });
}

function renderPf(){
  const ch=mk('cPf');
  ch.setOption({
    grid:{left:58,right:20,top:34,bottom:24},
    tooltip:Object.assign({trigger:'axis',axisPointer:{type:'shadow'}},tip()),
    legend:{data:['推广费','净利润'],textStyle:{color:C.dim,fontSize:11},top:0},
    xAxis:Object.assign({type:'category',data:stores,
      axisLabel:{color:C.dim,fontSize:10,interval:0,rotate:stores.length>5?20:0}},AX),
    yAxis:Object.assign({type:'value',axisLabel:{color:C.dim,fontSize:11,formatter:v=>fmt(v)}},AX),
    series:[
      {name:'推广费',type:'bar',barWidth:'30%',data:stores.map(s=>sumBy(s,'promo')),itemStyle:{color:C.cyan}},
      {name:'净利润',type:'bar',barWidth:'30%',
        data:stores.map(s=>{const v=sumBy(s,'profit');return {value:v,itemStyle:{color:v>=0?C.green:C.red}};})}
    ]
  });
}

function renderRoi(){
  const ranked=stores.slice().sort((a,b)=>avgBy(b,'roi')-avgBy(a,'roi'));
  const ch=mk('cRoi');
  ch.setOption({
    grid:{left:58,right:40,top:10,bottom:30},
    tooltip:Object.assign({trigger:'axis',axisPointer:{type:'shadow'}},tip()),
    xAxis:Object.assign({type:'category',data:ranked,
      axisLabel:{color:C.dim,fontSize:10,interval:0,rotate:ranked.length>5?20:0}},AX),
    yAxis:Object.assign({type:'value',axisLabel:{color:C.dim,fontSize:11}},AX),
    series:[{type:'bar',barWidth:'48%',
      data:ranked.map(s=>({value:+avgBy(s,'roi').toFixed(2),
        itemStyle:{color:new echarts.graphic.LinearGradient(0,0,0,1,
          [{offset:0,color:C.purple},{offset:1,color:C.cyan}])}})),
      label:{show:true,position:'top',color:'#eaf1fb',fontSize:11,formatter:p=>p.value}}]
  });
}

function renderTable(){
  const head=['store','month',...metrics];
  const label=x=>x==='store'?'店铺':x==='month'?'月份':(METRIC_LABELS[x]||x);
  let h='<tr>'+head.map(x=>`<th>${label(x)}</th>`).join('')+'<th></th></tr>';
  let b=rows.map((r,ri)=>'<tr>'+head.map(x=>{
    if(x==='store'||x==='month')
      return `<td><input value="${r[x]}" data-ri="${ri}" data-f="${x}" onchange="upd(event)"></td>`;
    return `<td><input type="number" value="${r[x]||0}" data-ri="${ri}" data-f="${x}" onchange="upd(event)"></td>`;
  }).join('')+`<td><button class="ghost" onclick="delRow(${ri})">删</button></td></tr>`).join('');
  document.getElementById('tbl').innerHTML='<thead>'+h+'</thead><tbody>'+b+'</tbody>';
}

function upd(e){const ri=+e.target.dataset.ri,f=e.target.dataset.f;
  rows[ri][f]= (f==='store'||f==='month')? e.target.value : (+e.target.value||0);}
function delRow(i){rows.splice(i,1);renderTable();}
function addRow(){const last=months[months.length-1]||'2026-01';const r={store:'新店铺',month:last};
  metrics.forEach(m=>r[m]=0);rows.push(r);
  stores=uniq(rows.map(x=>x.store));months=uniq(rows.map(x=>x.month)).sort();
  renderTable();}
function recompute(){
  stores=uniq(rows.map(x=>x.store));months=uniq(rows.map(x=>x.month)).sort();
  renderKPI();renderCmp();renderTrend();renderRate();renderGap();renderPf();renderRoi();
}

// 拖拽排序
const grid=document.getElementById('grid');
let dragEl=null;
grid.querySelectorAll('.panel').forEach(w=>{
  w.addEventListener('dragstart',()=>{dragEl=w;});
  w.addEventListener('dragover',e=>{e.preventDefault();});
  w.addEventListener('drop',e=>{e.preventDefault();
    const after=document.elementFromPoint(e.clientX,e.clientY).closest('.panel');
    if(after&&after!==dragEl&&after.parentElement===grid) grid.insertBefore(dragEl,after);
    saveOrder();});
});
function saveOrder(){const o=[...grid.children].map(c=>c.dataset.w);localStorage.setItem('wr_order',JSON.stringify(o));}
(function restore(){const o=JSON.parse(localStorage.getItem('wr_order')||'null');
  if(o){o.forEach(k=>{const el=grid.querySelector(`[data-w="${k}"]`);if(el)grid.appendChild(el);});}})();

function tick(){const d=new Date(), p=x=>String(x).padStart(2,'0');
  document.getElementById('clock').textContent=`${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;}
tick();setInterval(tick,1000);
window.addEventListener('resize',()=>{Object.values(charts).forEach(c=>c.resize());});

renderKPI();renderCmp();renderTrend();renderRate();renderGap();renderPf();renderRoi();renderTable();
</script>
</body>
</html>
"""

METRIC_KEYS = ["gmv", "target", "orders", "aov", "price", "promo", "fee", "gross",
              "profit", "roi", "conv", "refund_rate"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="CSV/XLSX 数据文件")
    ap.add_argument("--output", required=True, help="输出 HTML 路径")
    args = ap.parse_args()

    if args.input:
        recs, extras = build_records(read_rows(args.input))
        is_demo = False
        if not recs:
            sys.exit("未从输入文件解析到任何行")
    else:
        recs, extras = sample_data()
        is_demo = True
        sys.stderr.write(
            "\n[警告] 未提供 --input，正在使用内置【示例数据】（非真实经营数据）。\n"
            "        生成的 HTML 仅供版式预览，请勿将示例数字当作真实数据写入周报/诊断结论。\n"
            "        需要真实大屏请先用 --input 传入你的数据文件。\n\n"
        )

    metrics = [m for m in METRIC_KEYS if any(r.get(m) for r in recs)]
    payload = {"rows": recs, "metrics": metrics,
               "metricLabels": {m: METRIC_LABELS[m] for m in metrics},
               "isDemo": is_demo}
    html = TEMPLATE.replace("__DATA_JSON__", json.dumps(payload, ensure_ascii=False))
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(html)
    tag = "【示例/DEMO】" if is_demo else ""
    print(f"{tag}已生成: {args.output}  （记录 {len(recs)} 条, 指标 {metrics}）")


if __name__ == "__main__":
    main()
