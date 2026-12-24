#!/usr/bin/env node
'use strict';

/**
 * GEO诊断报告 — 飞书云文档构建脚本
 *
 * 用法: node build-feishu-doc.js <json-path> [options]
 *   json-path   — DiagReport JSON 文件路径（必填）
 *   --dry-run   — 生成XML、二维码原图及媒体插入清单，不调用lark-cli（调试用）
 *   --output-dir <dir> — XML及媒体输出目录（默认 diag-output/feishu-<brand>/）
 *
 * 退出码:
 *   0 — 成功
 *   1 — JSON 文件不存在或不可读
 *   2 — JSON 解析失败
 *   3 — lark-cli 调用失败
 */

var fs = require('fs');
var path = require('path');
var execSync = require('child_process').execSync;
var execFileSync = require('child_process').execFileSync;
var loadBranding = require('./report-branding').loadBranding;

// ── 解析参数 ──
var args = process.argv.slice(2);
if (args.length < 1) {
  console.error('用法: node build-feishu-doc.js <json-path> [--dry-run] [--output-dir <dir>]');
  process.exit(1);
}

var jsonPath = path.resolve(args[0]);
var dryRun = args.indexOf('--dry-run') !== -1;
var outputDirIdx = args.indexOf('--output-dir');
var outputDir = outputDirIdx !== -1 && args[outputDirIdx + 1]
  ? path.resolve(args[outputDirIdx + 1])
  : null;

// ── 1. 读取 JSON ──
var jsonRaw;
try { jsonRaw = fs.readFileSync(jsonPath, 'utf8'); }
catch (e) { console.error('❌ JSON 文件不存在: ' + jsonPath); process.exit(1); }

var report;
try { report = JSON.parse(jsonRaw); }
catch (e) { console.error('❌ JSON 解析失败: ' + e.message); process.exit(2); }

var brand = report.brand || '?';
var category = report.category || '?';
var stages = report.stages || {};
var branding = loadBranding({ embedImages: false });

if (!outputDir) outputDir = path.join(path.dirname(jsonPath), 'feishu-' + brand);

// ── 2. SVG 图表计算 ──

function scoreColor(s) {
  if (s >= 90) return '#059669';
  if (s >= 75) return '#0d9488';
  if (s >= 60) return '#d97706';
  return '#dc2626';
}

function rateColor(r) {
  if (r >= 0.5) return '#059669';
  if (r >= 0.25) return '#d97706';
  return '#dc2626';
}

function threatColor(t) {
  if (t === 'high' || t === '极高' || t === '高') return '#dc2626';
  if (t === 'medium' || t === '中' || t === '中高') return '#d97706';
  return '#059669';
}

function f1(v) { return v.toFixed(1); }

function aivoGrade(s) { return s >= 85 ? '优秀' : s >= 70 ? '良好' : s >= 55 ? '一般' : '较差'; }

// 雷达图 — viewBox 大坐标空间 + width/height 控制画板大小
function radarSvg(values, labels, colors, size) {
  size = size || 360;
  var cx = size / 2, cy = size / 2, R = size / 2 - 28;
  var n = values.length;
  function angle(i) { return (Math.PI * 2 * i / n) - Math.PI / 2; }
  function pt(i, r) { var a = angle(i); return { x: cx + r * Math.cos(a), y: cy + r * Math.sin(a) }; }

  var s = '<svg xmlns="http://www.w3.org/2000/svg" width="440" height="440" viewBox="0 0 ' + size + ' ' + size + '">';
  for (var lv = 1; lv <= 3; lv++) {
    var r = R * lv / 3, pts = [];
    for (var i = 0; i < n; i++) { var p = pt(i, r); pts.push(f1(p.x) + ',' + f1(p.y)); }
    s += '<polygon points="' + pts.join(' ') + '" fill="none" stroke="#e5e7eb" stroke-width="1"/>';
  }
  for (var i = 0; i < n; i++) { var p = pt(i, R); s += '<line x1="' + cx + '" y1="' + cy + '" x2="' + f1(p.x) + '" y2="' + f1(p.y) + '" stroke="#e5e7eb" stroke-width="1"/>'; }
  var dataPts = [];
  for (var i = 0; i < n; i++) { var v = values[i] / 100; var p = pt(i, R * v); dataPts.push(f1(p.x) + ',' + f1(p.y)); }
  s += '<polygon points="' + dataPts.join(' ') + '" fill="rgb(13 148 136 / 15%)" stroke="#0d9488" stroke-width="2"/>';
  for (var i = 0; i < n; i++) {
    var v = values[i] / 100; var p = pt(i, R * v);
    s += '<circle cx="' + f1(p.x) + '" cy="' + f1(p.y) + '" r="6" fill="' + (colors[i] || '#6366f1') + '" stroke="#fff" stroke-width="2"/>';
  }
  for (var i = 0; i < n; i++) {
    var lp = pt(i, R + 18);
    s += '<text x="' + f1(lp.x) + '" y="' + f1(lp.y) + '" text-anchor="middle" font-size="14" font-weight="600" fill="' + (colors[i] || '#333') + '">' + esc(labels[i] + ' ' + values[i]) + '</text>';
  }
  s += '</svg>';
  return s;
}

// 圆环评分图
function scoreRingSvg(score, size) {
  size = size || 200;
  var cx = size / 2, cy = size / 2, R = size / 2 - 16;
  var C = 2 * Math.PI * R;
  var arc = (score / 100) * C;
  var sc = scoreColor(score);
  var grade = aivoGrade(score);
  return '<svg xmlns="http://www.w3.org/2000/svg" width="180" height="180" viewBox="0 0 ' + size + ' ' + size + '">'
    + '<circle cx="' + cx + '" cy="' + cy + '" r="' + R + '" fill="none" stroke="#e5e7eb" stroke-width="8"/>'
    + '<circle cx="' + cx + '" cy="' + cy + '" r="' + R + '" fill="none" stroke="' + sc + '" stroke-width="8" stroke-dasharray="' + f1(arc) + ' ' + f1(C - arc) + '" stroke-linecap="round" transform="rotate(-90 ' + cx + ' ' + cy + ')"/>'
    + '<text x="' + cx + '" y="' + (cy - 5) + '" text-anchor="middle" font-size="36" font-weight="bold" fill="' + sc + '">' + score + '</text>'
    + '<text x="' + cx + '" y="' + (cy + 15) + '" text-anchor="middle" font-size="16" fill="#6b7280">' + grade + '</text>'
    + '</svg>';
}

// 竖向柱状图
function barChartSvg(platforms) {
  var W = 640, H = 340, originX = 50, originY = 220, barW = 52, gap = 90, maxH = 220;
  var s = '<svg xmlns="http://www.w3.org/2000/svg" width="560" height="300" viewBox="0 0 ' + W + ' ' + H + '">'
    + '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="#f8f9fa" rx="8"/>'
    + '<text x="320" y="28" text-anchor="middle" font-size="16" font-weight="bold" fill="#333">各平台提及率</text>'
    + '<line x1="50" y1="40" x2="50" y2="220" stroke="#ccc" stroke-width="1"/>'
    + '<line x1="50" y1="220" x2="450" y2="220" stroke="#ccc" stroke-width="1"/>';
  [0, 25, 50, 75, 100].forEach(function(pct) {
    var y = 220 - (pct / 100) * maxH;
    s += '<text x="42" y="' + (y + 4) + '" text-anchor="end" font-size="11" fill="#666">' + pct + '%</text>';
  });
  platforms.forEach(function(pl, i) {
    var x = 75 + i * gap;
    var rate = pl.rate || 0;
    var barH = (rate / 100) * maxH;
    var barY = 220 - barH;
    var c = rateColor(rate / 100);
    s += '<rect x="' + x + '" y="' + f1(barY) + '" width="' + barW + '" height="' + f1(barH) + '" fill="' + c + '" rx="4"/>'
      + '<text x="' + (x + 26) + '" y="238" text-anchor="middle" font-size="14" fill="#333">' + esc(pl.name) + '</text>'
      + '<text x="' + (x + 26) + '" y="' + f1(barY - 6) + '" text-anchor="middle" font-size="14" fill="' + c + '">' + f1(rate) + '%</text>';
  });
  s += '</svg>';
  return s;
}

// 水平柱状图
function hBarSvg(items) {
  var W = 520, labelW = 80, barH = 22, gap = 10;
  var chartW = W - labelW - 30;
  var H = items.length * (barH + gap) + 20;
  var maxVal = 0; items.forEach(function(it) { if (it.value > maxVal) maxVal = it.value; });
  if (maxVal === 0) maxVal = 100;
  var dispW = 480, dispH = Math.round(H * 480 / W);
  var s = '<svg xmlns="http://www.w3.org/2000/svg" width="' + dispW + '" height="' + dispH + '" viewBox="0 0 ' + W + ' ' + H + '">'
    + '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="#f8f9fa" rx="6"/>';
  items.forEach(function(it, i) {
    var y = 10 + i * (barH + gap);
    var bw = Math.max(2, chartW * (it.value / maxVal));
    s += '<text x="' + (labelW - 8) + '" y="' + (y + barH / 2 + 4) + '" text-anchor="end" font-size="14" fill="#334155">' + esc(it.name) + '</text>'
      + '<rect x="' + labelW + '" y="' + y + '" width="' + chartW + '" height="' + barH + '" fill="#e5e7eb" rx="4"/>'
      + '<rect x="' + labelW + '" y="' + y + '" width="' + f1(bw) + '" height="' + barH + '" fill="' + (it.color || '#0d9488') + '" rx="4"/>'
      + '<text x="' + (labelW + bw + 8) + '" y="' + (y + barH / 2 + 4) + '" font-size="14" fill="#334155">' + it.value + '</text>';
  });
  s += '</svg>';
  return s;
}

// 进度条组
function progressBarsSvg(bars) {
  var W = 520, barH = 20, gap = 32, labelW = 88;
  var H = bars.length * gap + 10;
  var dispW = 480, dispH = Math.round(H * 480 / W);
  var s = '<svg xmlns="http://www.w3.org/2000/svg" width="' + dispW + '" height="' + dispH + '" viewBox="0 0 ' + W + ' ' + H + '">'
    + '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="#f8f9fa" rx="6"/>';
  bars.forEach(function(b, i) {
    var y = 15 + i * gap;
    var fillW = (b.value / b.max) * (W - labelW - 16);
    s += '<text x="8" y="' + (y + 5) + '" font-size="14" font-weight="bold" fill="#334155">' + esc(b.label) + '</text>'
      + '<rect x="' + labelW + '" y="' + (y - 7) + '" width="' + (W - labelW - 16) + '" height="' + barH + '" fill="#e5e7eb" rx="4"/>'
      + '<rect x="' + labelW + '" y="' + (y - 7) + '" width="' + f1(fillW) + '" height="' + barH + '" fill="' + (b.color || '#0d9488') + '" rx="4"/>'
      + '<text x="' + (W - 8) + '" y="' + (y + 5) + '" text-anchor="end" font-size="14" font-weight="bold" fill="' + (b.color || '#0d9488') + '">' + esc(b.text) + '</text>';
  });
  s += '</svg>';
  return s;
}

// 预测对比条
function projectionBarsSvg(dims) {
  var W = 520, barH = 14, gap = 34, labelW = 80;
  var H = dims.length * gap + 10;
  var dispW = 480, dispH = Math.round(H * 480 / W);
  var s = '<svg xmlns="http://www.w3.org/2000/svg" width="' + dispW + '" height="' + dispH + '" viewBox="0 0 ' + W + ' ' + H + '">'
    + '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="#f8f9fa" rx="6"/>';
  dims.forEach(function(d, i) {
    var y = 15 + i * gap;
    var curW = (d.current / 100) * (W - labelW - 40);
    var projW = (d.projected / 100) * (W - labelW - 40);
    s += '<text x="8" y="' + (y + 5) + '" font-size="14" font-weight="bold" fill="#334155">' + esc(d.label) + '</text>'
      + '<rect x="' + labelW + '" y="' + (y - 6) + '" width="' + f1(curW) + '" height="' + barH + '" fill="#93c5fd" rx="3"/>'
      + '<rect x="' + labelW + '" y="' + (y + 6) + '" width="' + f1(projW) + '" height="' + barH + '" fill="#0d9488" rx="3"/>'
      + '<text x="' + (W - 8) + '" y="' + (y + 5) + '" text-anchor="end" font-size="14" fill="#334155">' + d.current + '→' + d.projected + '</text>';
  });
  s += '</svg>';
  return s;
}

function esc(s) { return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
function escAttr(s) { return esc(s).replace(/"/g, '&quot;').replace(/'/g, '&apos;'); }

function trunc(s, max) { s = String(s || ''); return s.length > max ? s.substring(0, max) + '...' : s; }

// 生成飞书表格colgroup，使表格占满页面宽度（约906px）
// widths: 各列宽度比例数组，如 [1,2,1] 表示3列按1:2:1分配
function colgroup(widths) {
  var total = 0;
  widths.forEach(function(w) { total += w; });
  var pxs = widths.map(function(w) { return Math.round(w / total * 906); });
  var sum = 0; pxs.forEach(function(p) { sum += p; });
  pxs[pxs.length - 1] += 906 - sum;
  var xml = '<colgroup>';
  pxs.forEach(function(p) { xml += '<col width="' + p + '"/>'; });
  xml += '</colgroup>';
  return xml;
}

// ── 3. XML 生成器（9章 + 骨架 + 摘要） ──

function genSkeleton() {
  var ov = stages.OVERVIEW || {};
  var score = ov.score || 0;
  var grade = ov.overallLevel || aivoGrade(score);
  var mr = stages.GEO_EFFECT && stages.GEO_EFFECT.overview ? f1(stages.GEO_EFFECT.overview.mentionRate * 100) : '?';
  return '<title>' + esc(brand) + ' ' + esc(category) + ' GEO诊断报告</title>'
    + (branding.enabled ? '<p>本报告由 <b>' + esc(branding.brandName) + '</b> 提供 · <a href="' + escAttr(branding.website) + '">' + esc(branding.website.replace(/^https?:\/\//, '')) + '</a></p>' : '')
    + '<callout emoji="📊" background-color="light-blue" border-color="blue">'
    + '<p><b>综合评分：' + score + '/100 · 评级：' + grade + '</b></p>'
    + '<p>AI搜索平均提及率 ' + mr + '% · 诊断日期：' + new Date().toISOString().slice(0, 10) + '</p>'
    + '</callout>'
    + '<h1>执行摘要</h1><p>待填充</p>'
    + '<h1>01 诊断概览</h1><p>待填充</p>'
    + '<h1>02 AIVO评分</h1><p>待填充</p>'
    + '<h1>03 用户画像</h1><p>待填充</p>'
    + '<h1>04 搜索可见性</h1><p>待填充</p>'
    + '<h1>05 基建评估</h1><p>待填充</p>'
    + '<h1>06 竞品分析</h1><p>待填充</p>'
    + '<h1>07 收录效果</h1><p>待填充</p>'
    + '<h1>08 舆情分析</h1><p>待填充</p>'
    + '<h1>09 综合建议</h1><p>待填充</p>';
}

function genCh01() {
  var o = stages.OVERVIEW || {};
  var hls = o.highlights || [];
  var risks = o.risks || [];
  var xml = '<grid>'
    + '<column width-ratio="0.5"><callout emoji="✅" background-color="light-green" border-color="green"><p><b>关键发现 ' + hls.length + ' 项</b></p></callout></column>'
    + '<column width-ratio="0.5"><callout emoji="⚠️" background-color="light-red" border-color="red"><p><b>风险提示 ' + risks.length + ' 项</b></p></callout></column>'
    + '</grid>';
  if (o.summary) xml += '<callout emoji="💡" background-color="light-blue"><p>' + esc(o.summary) + '</p></callout>';
  xml += '<grid><column width-ratio="0.5"><p><b>✅ 关键发现</b></p><ul>';
  hls.forEach(function(h) { xml += '<li>' + esc(h) + '</li>'; });
  xml += '</ul></column><column width-ratio="0.5"><p><b>⚠️ 风险提示</b></p><ul>';
  risks.forEach(function(r) { xml += '<li><span text-color="red">' + esc(r) + '</span></li>'; });
  xml += '</ul></column></grid>';
  if (branding.enabled) xml += '<p>' + esc(branding.overviewText) + '</p>';
  return xml;
}

function genCh02() {
  var a = stages.AIVO_SCORE || {};
  var dims = a.dimensions || [];
  var vals = dims.map(function(d) { return d.score || 0; });
  var lbls = dims.map(function(d) { return d.name || d.code || ''; });
  var clrs = ['#6366f1', '#06b6d4', '#f59e0b', '#10b981'];
  var xml = '<p>AIVO评分体系，满分100分，4维度各25%权重。</p>'
    + '<whiteboard type="svg">' + radarSvg(vals, lbls, clrs) + '</whiteboard>'
    + '<grid>'
    + '<column width-ratio="0.5"><callout emoji="📊" background-color="light-blue" border-color="blue"><p><b>行业均值 <span text-color="blue">' + (a.industryBenchmark || '-') + '</span> · 超越 ' + (a.industryRankPercentile || '-') + '% 品牌</b></p></callout></column>'
    + '<column width-ratio="0.5"><callout emoji="💬" background-color="light-yellow" border-color="yellow"><p><b>综合评语</b></p><p>' + esc(trunc(a.commentary || '', 120)) + '</p></callout></column>'
    + '</grid>';
  // 4维度 — 2列单行展示
  var emojis = ['🔍', '🏗️', '⚔️', '💬'];
  var bgs = ['light-blue', 'light-green', 'light-yellow', 'light-red'];
  var bcs = ['blue', 'green', 'yellow', 'red'];
  var tcs = ['blue', 'green', 'yellow', 'red'];
  xml += '<grid>';
  dims.forEach(function(d, i) {
    xml += '<column width-ratio="0.5"><callout emoji="' + emojis[i] + '" background-color="' + bgs[i] + '" border-color="' + bcs[i] + '">'
      + '<p><b>' + esc(d.name || d.code) + ' <span text-color="' + tcs[i] + '">' + d.score + '</span>/100</b> · 权重25%</p>'
      + '<p>' + esc(trunc(d.commentary || d.comment || '', 120)) + '</p></callout></column>';
    if (i % 2 === 1) xml += '</grid><grid>';
  });
  xml += '</grid>';
  return xml;
}

function genCh03() {
  var u = stages.USER_PROFILE || {};
  var dims = u.profileDimensions || [];
  var groups = u.groups || [];
  var xml = '';
  if (groups.length > 0) {
    xml += '<whiteboard type="mermaid">mindmap\n  root(' + esc(brand + ' ' + category) + '用户)\n';
    groups.slice(0, 4).forEach(function(g) {
      xml += '    ' + esc(trunc(g.highlight || '', 20)) + '\n';
    });
    xml += '</whiteboard>';
  }
  if (dims.length >= 3) {
    var vals = dims.map(function(d) { return d.value || 0; });
    var lbls = dims.map(function(d) { return d.label || d.key || ''; });
    var clrs = dims.map(function(_, i) { return ['#6366f1', '#06b6d4', '#f59e0b', '#10b981', '#8b5cf6'][i % 5]; });
    xml += '<whiteboard type="svg">' + radarSvg(vals, lbls, clrs) + '</whiteboard>';
  }
  // 维度评分用callout展示（替代表格，避免与雷达图重复数据）
  if (dims.length > 0) {
    xml += '<grid>';
    dims.forEach(function(d, i) {
      var c = (d.value || 0) >= 85 ? 'green' : (d.value || 0) >= 70 ? 'blue' : (d.value || 0) >= 55 ? 'yellow' : 'red';
      xml += '<column width-ratio="0.2"><callout emoji="👤" background-color="light-' + c + '" border-color="' + c + '"><p><b>' + esc(d.label || d.key) + '</b></p><p><span text-color="' + c + '"><b>' + (d.value || 0) + '</b></span>/100</p></callout></column>';
    });
    xml += '</grid>';
  }
  if (groups.length > 0) {
    xml += '<h2>搜索场景</h2><grid>';
    groups.slice(0, 4).forEach(function(g, i) {
      var e = ['1️⃣', '2️⃣', '3️⃣', '4️⃣'][i];
      var bg = ['light-blue', 'light-green', 'light-yellow', 'light-red'][i];
      xml += '<column width-ratio="0.5"><callout emoji="' + e + '" background-color="' + bg + '">'
        + '<p><b>' + esc(trunc(g.highlight || '', 30)) + '</b></p>'
        + '<p>' + esc(trunc(g.userProfile || '', 80)) + '</p>';
      if (g.questions && g.questions.length > 0) {
        g.questions.slice(0, 3).forEach(function(q) {
          xml += '<p>❓ ' + esc(q) + '</p>';
        });
      }
      xml += '</callout></column>';
    });
    xml += '</grid>';
  }
  return xml;
}

function genCh04() {
  var ai = stages.AI_SEARCH || {};
  var pr = ai.platformResults || {};
  var codes = Object.keys(pr);
  var pNames = { '1': '百度AI搜索', '2': '豆包', '3': 'Kimi', '4': 'DeepSeek', '5': '通义千问', '6': 'ChatGPT', '7': 'Perplexity', '8': 'Google Gemini' };
  var platforms = codes.map(function(c) { var p = pr[c]; return { name: p.platform || pNames[c] || ('平台' + c), rate: (p.mentionRate || 0) * 100, total: p.totalQueries || 0, mentioned: p.mentionedQueries || p.mentioned || 0 }; });
  var totalQ = ai.totalQuestions || 0;
  var totalM = 0; platforms.forEach(function(p) { totalM += p.mentioned; });
  var overallRate = platforms.length > 0 ? f1(platforms.reduce(function(s, p) { return s + p.rate; }, 0) / platforms.length) : '0';
  var xml = '<grid>'
    + '<column width-ratio="0.33"><callout emoji="🔍" background-color="light-blue" border-color="blue"><p><b>查询问题 <span text-color="blue">' + totalQ + '</span> 条</b></p></callout></column>'
    + '<column width-ratio="0.33"><callout emoji="📢" background-color="light-green" border-color="green"><p><b>品牌提及 <span text-color="green">' + totalM + '</span> 次</b></p></callout></column>'
    + '<column width-ratio="0.34"><callout emoji="📈" background-color="light-yellow" border-color="yellow"><p><b>平均提及率 <span text-color="green">' + overallRate + '%</span></b></p></callout></column>'
    + '</grid>';
  if (platforms.length > 0) xml += '<whiteboard type="svg">' + barChartSvg(platforms) + '</whiteboard>';
  // 典型问答样例
  var qd = ai.questionDetails || [];
  if (qd.length > 0) {
    xml += '<h2>典型问答样例</h2><table>' + colgroup([3,1,4,1]) + '<thead><tr><th background-color="light-gray">问题</th><th background-color="light-gray">场景</th><th background-color="light-gray">AI回答摘要</th><th background-color="light-gray">来源</th></tr></thead><tbody>';
    qd.slice(0, 5).forEach(function(q) {
      var snippet = '', src = '';
      var pmKeys = Object.keys(q.platformMentions || {});
      pmKeys.forEach(function(k) {
        var pm = q.platformMentions[k];
        if (pm && pm.mentioned && pm.snippet && !snippet) { snippet = trunc(pm.snippet, 40); src = k; }
      });
      xml += '<tr><td>' + esc(q.question || '') + '</td><td>' + esc(trunc(q.highlight || '', 20)) + '</td><td>' + esc(snippet) + '</td><td>' + esc(src) + '</td></tr>';
    });
    xml += '</tbody></table>';
  }
  return xml;
}

function genCh05() {
  var ie = stages.INFRA_EVAL || {};
  var os = ie.officialSite || {};
  var sm = ie.selfMedia || {};
  var am = ie.authoritativeMedia || {};
  // 统计数据来源
  var smItems = sm.items || [], amItems = am.items || [];
  var smSearch = 0, amSearch = 0;
  smItems.forEach(function(it) { if (it.source === 'search') smSearch++; });
  amItems.forEach(function(it) { if (it.source === 'search') amSearch++; });
  var xml = '<grid>'
    + '<column width-ratio="0.33"><callout emoji="🌐" background-color="light-green" border-color="green"><p><b>官网 <span text-color="green">' + (os.score || 0) + '</span>/100</b></p></callout></column>'
    + '<column width-ratio="0.33"><callout emoji="📱" background-color="light-blue" border-color="blue"><p><b>自媒体 <span text-color="blue">' + (sm.totalCount || 0) + '</span> 条</b>（🔍' + smSearch + ' · ⚠️' + (smItems.length - smSearch) + '）</p></callout></column>'
    + '<column width-ratio="0.34"><callout emoji="📰" background-color="light-yellow" border-color="yellow"><p><b>权威媒体 <span text-color="yellow">' + (am.totalCount || 0) + '</span> 条</b>（🔍' + amSearch + ' · ⚠️' + (amItems.length - amSearch) + '）</p></callout></column>'
    + '</grid>';
  if (os.summary) xml += '<callout emoji="🌐" background-color="light-blue"><p>' + esc(os.summary) + '</p></callout>';
  // 官网优劣势分析
  xml += '<grid>';
  xml += '<column width-ratio="0.5"><callout emoji="✅" background-color="light-green" border-color="green"><p><b>官网优势</b></p><ul>';
  (os.strengths || []).forEach(function(s) { xml += '<li>' + esc(s) + '</li>'; });
  if (!(os.strengths && os.strengths.length)) xml += '<li>暂无数据</li>';
  xml += '</ul></callout></column>';
  xml += '<column width-ratio="0.5"><callout emoji="⚠️" background-color="light-red" border-color="red"><p><b>官网劣势</b></p><ul>';
  (os.weaknesses || []).forEach(function(w) { xml += '<li>' + esc(w) + '</li>'; });
  if (!(os.weaknesses && os.weaknesses.length)) xml += '<li>暂无数据</li>';
  xml += '</ul></callout></column>';
  xml += '</grid>';
  xml += '<whiteboard type="svg">' + progressBarsSvg([
    { label: '官网评分', value: os.score || 0, max: 100, color: scoreColor(os.score || 0), text: (os.score || 0) + '/100' },
    { label: '自媒体', value: sm.totalCount || 0, max: Math.max(sm.totalCount || 0, 50), color: '#3b82f6', text: (sm.totalCount || 0) + '条' },
    { label: '权威媒体', value: am.totalCount || 0, max: Math.max(am.totalCount || 0, 50), color: '#f59e0b', text: (am.totalCount || 0) + '条' }
  ]) + '</whiteboard>';
  // 自媒体平台分布
  var smBd = sm.platformBreakdown || {};
  var smKeys = Object.keys(smBd);
  if (smKeys.length > 0) {
    xml += '<h2>自媒体平台分布</h2><table>' + colgroup([3,1]) + '<thead><tr><th background-color="light-gray">平台</th><th background-color="light-gray">数量</th></tr></thead><tbody>';
    smKeys.forEach(function(k) { xml += '<tr><td>' + esc(k) + '</td><td><span text-color="blue">' + smBd[k] + '</span></td></tr>'; });
    xml += '</tbody></table>';
  }
  // 自媒体内容类型分布
  var smTypeMap = {};
  smItems.forEach(function(it) {
    var t = it.type || '未分类';
    smTypeMap[t] = (smTypeMap[t] || 0) + 1;
  });
  var smTypeKeys = Object.keys(smTypeMap);
  if (smTypeKeys.length > 0) {
    xml += '<h2>自媒体内容类型分布</h2><table>' + colgroup([2,1,1]) + '<thead><tr><th background-color="light-gray">内容类型</th><th background-color="light-gray">数量</th><th background-color="light-gray">占比</th></tr></thead><tbody>';
    smTypeKeys.forEach(function(k) {
      var pct = smItems.length > 0 ? f1(smTypeMap[k] / smItems.length * 100) : '0';
      xml += '<tr><td>' + esc(k) + '</td><td><span text-color="blue">' + smTypeMap[k] + '</span></td><td>' + pct + '%</td></tr>';
    });
    xml += '</tbody></table>';
  }
  // 自媒体 Top 内容
  if (smItems.length > 0) {
    xml += '<h2>自媒体热门内容</h2><table>' + colgroup([4,1,1]) + '<thead><tr><th background-color="light-gray">标题</th><th background-color="light-gray">平台</th><th background-color="light-gray">来源</th></tr></thead><tbody>';
    smItems.slice(0, 10).forEach(function(it) {
      var srcTag = it.source === 'search' ? '🔍真实' : '⚠️虚拟';
      xml += '<tr><td>' + esc(trunc(it.title || '', 40)) + '</td><td>' + esc(it.platform || '') + '</td><td>' + srcTag + '</td></tr>';
    });
    xml += '</tbody></table>';
  }
  // 权威媒体平台分布
  var amBd = am.platformBreakdown || {};
  var amKeys = Object.keys(amBd);
  if (amKeys.length > 0) {
    xml += '<h2>权威媒体分布</h2><table>' + colgroup([3,1]) + '<thead><tr><th background-color="light-gray">媒体</th><th background-color="light-gray">数量</th></tr></thead><tbody>';
    amKeys.forEach(function(k) { xml += '<tr><td>' + esc(k) + '</td><td><span text-color="yellow">' + amBd[k] + '</span></td></tr>'; });
    xml += '</tbody></table>';
  }
  // 权威媒体情感分布
  var amSentMap = {};
  amItems.forEach(function(it) {
    var s = it.sentiment || '未分类';
    amSentMap[s] = (amSentMap[s] || 0) + 1;
  });
  var amSentKeys = Object.keys(amSentMap);
  if (amSentKeys.length > 0) {
    xml += '<h2>权威媒体情感分布</h2><table>' + colgroup([2,1,1]) + '<thead><tr><th background-color="light-gray">情感倾向</th><th background-color="light-gray">数量</th><th background-color="light-gray">占比</th></tr></thead><tbody>';
    amSentKeys.forEach(function(k) {
      var pct = amItems.length > 0 ? f1(amSentMap[k] / amItems.length * 100) : '0';
      var tc = k === '正面' ? 'green' : k === '负面' ? 'red' : 'yellow';
      xml += '<tr><td><span text-color="' + tc + '">' + esc(k) + '</span></td><td><span text-color="yellow">' + amSentMap[k] + '</span></td><td>' + pct + '%</td></tr>';
    });
    xml += '</tbody></table>';
  }
  // 权威媒体 Top 内容
  if (amItems.length > 0) {
    xml += '<h2>权威媒体重点报道</h2><table>' + colgroup([4,1,1]) + '<thead><tr><th background-color="light-gray">标题</th><th background-color="light-gray">媒体</th><th background-color="light-gray">来源</th></tr></thead><tbody>';
    amItems.slice(0, 10).forEach(function(it) {
      var srcTag = it.source === 'search' ? '🔍真实' : '⚠️虚拟';
      xml += '<tr><td>' + esc(trunc(it.title || '', 40)) + '</td><td>' + esc(it.platform || '') + '</td><td>' + srcTag + '</td></tr>';
    });
    xml += '</tbody></table>';
  }
  return xml;
}

function genCh06() {
  var c = stages.COMPETITOR || {};
  var comps = c.competitors || [];
  var items = [{ name: brand, value: (stages.AIVO_SCORE && stages.AIVO_SCORE.totalScore) || 50, color: '#0d9488' }];
  comps.slice(0, 8).forEach(function(cp) { items.push({ name: cp.name, value: cp.geoScore || 0, color: threatColor(cp.threatLevel) }); });
  var xml = '<whiteboard type="svg">' + hBarSvg(items) + '</whiteboard>';
  // 竞品对比详表
  xml += '<h2>竞品可见度对比</h2><table>' + colgroup([2,1,1,2,3]) + '<thead><tr><th background-color="light-gray">品牌</th><th background-color="light-gray">可见度</th><th background-color="light-gray">威胁等级</th><th background-color="light-gray">市场份额</th><th background-color="light-gray">核心卖点</th></tr></thead><tbody>';
  xml += '<tr><td><b>' + esc(brand) + '</b></td><td><span text-color="green"><b>' + ((stages.AIVO_SCORE && stages.AIVO_SCORE.totalScore) || 0) + '</b></span></td><td>—</td><td>' + (c.marketPosition ? trunc(c.marketPosition, 15) : '-') + '</td><td>—</td></tr>';
  comps.slice(0, 8).forEach(function(cp) {
    var feats = (cp.productFeatures || []).slice(0, 2).join('、');
    xml += '<tr><td>' + esc(cp.name) + '</td><td>' + (cp.geoScore || 0) + '</td><td><span text-color="' + threatColor(cp.threatLevel) + '">' + esc(cp.threatLevel || '') + '</span></td><td>' + (cp.marketShare ? cp.marketShare + '%' : '-') + '</td><td>' + esc(trunc(feats, 25)) + '</td></tr>';
  });
  xml += '</tbody></table>';
  // 竞品优劣势对比 — 2行4列grid展示8个竞品
  if (comps.length > 0) {
    xml += '<h2>竞品优劣势</h2>';
    comps.slice(0, 8).forEach(function(cp) {
      var tc = threatColor(cp.threatLevel);
      xml += '<callout emoji="⚔️" background-color="light-yellow" border-color="yellow">'
        + '<p><b>' + esc(cp.name) + '</b> · 威胁等级：<span text-color="' + tc + '">' + esc(cp.threatLevel || '') + '</span> · 可见度：<b>' + (cp.geoScore || 0) + '</b> · 市场份额：<b>' + (cp.marketShare ? cp.marketShare + '%' : '-') + '</b></p>';
      if (cp.strengths && cp.strengths.length > 0) {
        xml += '<p>✅ 优势：' + esc(cp.strengths.slice(0, 3).join('；')) + '</p>';
      }
      if (cp.weaknesses && cp.weaknesses.length > 0) {
        xml += '<p>⚠️ 劣势：' + esc(cp.weaknesses.slice(0, 3).join('；')) + '</p>';
      }
      xml += '</callout>';
    });
  }
  // 本品牌优劣势 — 展示全部，不截断
  if (c.brandStrengths || c.brandWeaknesses) {
    xml += '<grid><column width-ratio="0.5"><callout emoji="🏆" background-color="light-green" border-color="green"><p><b>本品牌优势</b></p><ul>';
    (c.brandStrengths || []).forEach(function(s) { xml += '<li>' + esc(s) + '</li>'; });
    xml += '</ul></callout></column><column width-ratio="0.5"><callout emoji="⚠️" background-color="light-red" border-color="red"><p><b>本品牌不足</b></p><ul>';
    (c.brandWeaknesses || []).forEach(function(w) { xml += '<li>' + esc(w) + '</li>'; });
    xml += '</ul></callout></column></grid>';
  }
  return xml;
}

function genCh07() {
  var g = stages.GEO_EFFECT || {};
  var ov = g.overview || {};
  var pb = g.platformBreakdown || [];
  var xml = '<grid>'
    + '<column width-ratio="0.25"><callout emoji="🔍" background-color="light-blue" border-color="blue"><p><b>搜索场景 <span text-color="blue">' + (ov.scenarioCount || 0) + '</span></b></p></callout></column>'
    + '<column width-ratio="0.25"><callout emoji="❓" background-color="light-green" border-color="green"><p><b>测试问题 <span text-color="green">' + (ov.questionCount || 0) + '</span></b></p></callout></column>'
    + '<column width-ratio="0.25"><callout emoji="📢" background-color="light-yellow" border-color="yellow"><p><b>品牌提及 <span text-color="yellow">' + (ov.mentionedCount || 0) + '</span></b></p></callout></column>'
    + '<column width-ratio="0.25"><callout emoji="📈" background-color="light-green" border-color="green"><p><b>提及率 <span text-color="green">' + f1((ov.mentionRate || 0) * 100) + '%</span></b></p></callout></column>'
    + '</grid>';
  // 各平台原始数据
  if (pb.length > 0) {
    xml += '<h2>各平台收录详情</h2><table>' + colgroup([3,1,1,1]) + '<thead><tr><th background-color="light-gray">平台</th><th background-color="light-gray">查询数</th><th background-color="light-gray">提及数</th><th background-color="light-gray">提及率</th></tr></thead><tbody>';
    pb.forEach(function(p) {
      var tc = (p.rate || 0) >= 0.5 ? 'green' : (p.rate || 0) >= 0.25 ? 'yellow' : 'red';
      xml += '<tr><td><b>' + esc(p.platformName || '') + '</b></td><td>' + (p.total || 0) + '</td><td>' + (p.mentioned || 0) + '</td><td><span text-color="' + tc + '"><b>' + f1((p.rate || 0) * 100) + '%</b></span></td></tr>';
    });
    xml += '</tbody></table>';
    xml += '<whiteboard type="mermaid">pie title AI搜索平台提及分布\n';
    pb.forEach(function(p) { xml += '    "' + esc(p.platformName || '') + '" : ' + (p.mentioned || p.total || 0) + '\n'; });
    xml += '</whiteboard>';
    var bars = pb.map(function(p) { return { label: p.platformName || '', value: (p.rate || 0) * 100, max: 100, color: rateColor(p.rate || 0), text: f1((p.rate || 0) * 100) + '%' }; });
    xml += '<whiteboard type="svg">' + progressBarsSvg(bars) + '</whiteboard>';
  }
  // 竞品对比矩阵
  var cc = g.competitorComparison || {};
  var ccRows = (cc.rows || []);
  if (ccRows.length > 0) {
    xml += '<h2>竞品提及对比</h2><table>' + colgroup(cc.columns.map(function() { return 1; })) + '<thead><tr>';
    (cc.columns || []).forEach(function(col) { xml += '<th background-color="light-gray">' + esc(col) + '</th>'; });
    xml += '</tr></thead><tbody>';
    ccRows.forEach(function(row) {
      xml += '<tr><td><b>' + esc(row.brand || '') + '</b></td>';
      var ccCols = (cc.columns || []).slice(1, -1);
      ccCols.forEach(function(_, ci) { xml += '<td>' + (row[String(ci + 1)] !== undefined ? row[String(ci + 1)] : '-') + '</td>'; });
      xml += '<td><b>' + (row.total || '-') + '</b></td></tr>';
    });
    xml += '</tbody></table>';
  }
  return xml;
}

function genCh08() {
  var s = stages.SENTIMENT || {};
  var sum = s.summary || {};
  var dist = s.sentimentDistribution || {};
  // 兼容0-100整数和0-1小数两种输入
  var distP = (dist.positive || 0) > 1 ? Math.min(100, Math.round(dist.positive)) : Math.min(100, Math.round((dist.positive || 0) * 100));
  var distN = (dist.neutral || 0) > 1 ? Math.min(100, Math.round(dist.neutral)) : Math.min(100, Math.round((dist.neutral || 0) * 100));
  var distNeg = (dist.negative || 0) > 1 ? Math.min(100, Math.round(dist.negative)) : Math.min(100, Math.round((dist.negative || 0) * 100));
  var pNames = { '1': '百度AI搜索', '2': '豆包', '3': 'Kimi', '4': 'DeepSeek', '5': '通义千问', '6': 'ChatGPT', '7': 'Perplexity', '8': 'Google Gemini' };
  var xml = '<grid>'
    + '<column width-ratio="0.5"><callout emoji="⚠️" background-color="' + (sum.riskLevel === '高风险' ? 'light-red' : 'light-green') + '" border-color="' + (sum.riskLevel === '高风险' ? 'red' : 'green') + '"><p><b>风险等级：' + esc(sum.riskLevel || '未知') + '</b> · 趋势：' + esc(sum.trendDirection || 'stable') + '</p></callout></column>'
    + '<column width-ratio="0.5"><callout emoji="📊" background-color="light-blue" border-color="blue"><p><b>负面率 <span text-color="red">' + f1((sum.overallNegativeRate || 0) * 100) + '%</span> · 正面率 <span text-color="green">' + distP + '%</span></b></p></callout></column>'
    + '</grid>';
  xml += '<whiteboard type="mermaid">pie title 舆情情感分布\n    "正面" : ' + distP + '\n    "中性" : ' + distN + '\n    "负面" : ' + distNeg + '\n</whiteboard>';
  // 各平台负面率对比
  var pa = s.platformAnalysis || {};
  var paKeys = Object.keys(pa);
  if (paKeys.length > 0) {
    xml += '<h2>各平台负面率对比</h2><table>' + colgroup([3,1,1,1]) + '<thead><tr><th background-color="light-gray">平台</th><th background-color="light-gray">查询数</th><th background-color="light-gray">负面数</th><th background-color="light-gray">负面率</th></tr></thead><tbody>';
    paKeys.forEach(function(c) {
      var p = pa[c];
      var nr = (p.negativeRate || 0) * 100;
      var tc = nr >= 30 ? 'red' : nr >= 15 ? 'yellow' : 'green';
      xml += '<tr><td><b>' + esc(p.platform || pNames[c] || ('平台' + c)) + '</b></td><td>' + (p.totalQueries || 0) + '</td><td>' + (p.negativeCount || 0) + '</td><td><span text-color="' + tc + '"><b>' + f1(nr) + '%</b></span></td></tr>';
    });
    xml += '</tbody></table>';
  }
  var kd = s.keyDrivers || {};
  xml += '<grid><column width-ratio="0.5"><callout emoji="✅" background-color="light-green" border-color="green"><p><b>正面口碑</b></p><ul>';
  (kd.positive || []).forEach(function(k) { xml += '<li>' + esc(k) + '</li>'; });
  xml += '</ul></callout></column><column width-ratio="0.5"><callout emoji="⚠️" background-color="light-red" border-color="red"><p><b>负面口碑</b></p><ul>';
  (kd.negative || []).forEach(function(k) { xml += '<li>' + esc(k) + '</li>'; });
  xml += '</ul></callout></column></grid>';
  var issues = s.issues || [];
  if (issues.length > 0) {
    xml += '<h2>舆情问题</h2><table>' + colgroup([1,5,2]) + '<thead><tr><th background-color="light-gray">情感</th><th background-color="light-gray">内容</th><th background-color="light-gray">来源</th></tr></thead><tbody>';
    issues.forEach(function(is) {
      var tc = is.sentiment === '负面' ? 'red' : 'green';
      xml += '<tr><td><span text-color="' + tc + '">' + esc(is.sentiment || '') + '</span></td><td>' + esc(is.content || '') + '</td><td>' + esc(is.source || '') + '</td></tr>';
    });
    xml += '</tbody></table>';
  }
  // 舆情建议
  var sg = s.suggestions || [];
  if (sg.length > 0) {
    xml += '<h2>舆情改善建议</h2><ul>';
    sg.slice(0, 5).forEach(function(sg2) { xml += '<li>' + esc(sg2) + '</li>'; });
    xml += '</ul>';
  }
  return xml;
}

function genPromotion() {
  if (!branding.enabled) return '';
  var xml = '<hr/><h2>' + esc(branding.brandName) + '｜' + esc(branding.headline) + '</h2>'
    + '<p>' + esc(branding.intro) + '</p>';
  // 图片不能使用本地路径作为 XML src；先保留独立文本锚点，发布时用 +media-insert 插入原图。
  ['consultation', 'content'].forEach(function(key) {
    var channel = branding[key];
    var primary = key === 'consultation';
    xml += '<callout emoji="' + (primary ? '🔍' : '📖') + '" background-color="' + (primary ? 'light-blue' : 'light-gray') + '"' + (primary ? ' border-color="blue"' : '') + '>'
      + '<p><b>' + esc(channel.title) + '</b></p><p>' + esc(channel.description) + '</p>';
    if (channel.note) xml += '<p>' + esc(channel.note) + '</p>';
    xml += '</callout><p align="center">' + esc(channel.qrAlt) + '</p>';
  });
  xml += '<p>官网：<a href="' + escAttr(branding.website) + '">' + esc(branding.website.replace(/^https?:\/\//, '')) + '</a></p>';
  return xml;
}

function genCh09() {
  var sg = stages.SUGGESTION || {};
  var sp = sg.scoreProjection || {};
  var qws = sg.quickWins || [];
  var pas = sg.priorityActions || [];
  var rm = sg.roadmap || [];
  var ds = sg.dimensionSummary || [];
  var xml = '';
  if (sp.currentScore !== undefined) {
    xml += '<callout emoji="📈" background-color="light-green" border-color="green"><p><b>AIVO分数预测</b></p><p>当前：<b>' + sp.currentScore + '</b> → 预测：<span text-color="green"><b>' + sp.projectedScore + '</b></span>（<span text-color="green">+' + (sp.projectedScore - sp.currentScore) + ' 分</span>）</p>';
    // 分阶段预测
    var cur = sp.currentScore;
    var proj = sp.projectedScore;
    var diff = proj - cur;
    if (diff > 0) {
      xml += '<p>3个月目标：<b>' + Math.round(cur + diff * 0.3) + '</b> · 6个月目标：<b>' + Math.round(cur + diff * 0.6) + '</b> · 12个月目标：<b>' + proj + '</b></p>';
    }
    xml += '</callout>';
  }
  // 评分圆环图 — 展示当前分和预测分
  if (sp.currentScore !== undefined) {
    xml += '<grid>';
    xml += '<column width-ratio="0.5"><p><b>当前评分</b></p><whiteboard type="svg">' + scoreRingSvg(sp.currentScore) + '</whiteboard></column>';
    xml += '<column width-ratio="0.5"><p><b>预测评分</b></p><whiteboard type="svg">' + scoreRingSvg(sp.projectedScore || sp.currentScore) + '</whiteboard></column>';
    xml += '</grid>';
  }
  if (ds.length > 0) {
    var dims = ds.map(function(d) { return { label: d.dimension || '', current: d.currentScore || 0, projected: d.projectedScore || 0 }; });
    xml += '<whiteboard type="svg">' + projectionBarsSvg(dims) + '</whiteboard>';
    // 维度对比详表
    xml += '<h2>维度对比详表</h2><table>' + colgroup([3,2,2,2]) + '<thead><tr><th background-color="light-gray">维度</th><th background-color="light-gray">当前分数</th><th background-color="light-gray">预测分数</th><th background-color="light-gray">提升差距</th></tr></thead><tbody>';
    ds.forEach(function(d) {
      var cur = d.currentScore || 0;
      var proj = d.projectedScore || 0;
      var gap = proj - cur;
      var gapColor = gap > 0 ? 'green' : gap < 0 ? 'red' : 'yellow';
      xml += '<tr><td><b>' + esc(d.dimension || '') + '</b></td><td>' + cur + '</td><td><span text-color="green">' + proj + '</span></td><td><span text-color="' + gapColor + '">' + (gap > 0 ? '+' : '') + gap + '</span></td></tr>';
    });
    xml += '</tbody></table>';
  }
  if (qws.length > 0) {
    xml += '<h2>⚡ 快速赢利点</h2><grid>';
    qws.slice(0, 4).forEach(function(q) {
      xml += '<column width-ratio="0.25"><callout emoji="⚡" background-color="light-yellow" border-color="yellow"><p><b>' + esc(q.title || '') + '</b></p><p>' + esc(q.description || '') + '</p><p>周期：' + esc(q.timeline || '') + ' · 提升：<span text-color="green">+' + (q.expectedImprovement || 0) + '分</span></p></callout></column>';
    });
    xml += '</grid>';
  }
  if (pas.length > 0) {
    xml += '<h2>🎯 优先行动建议</h2><table>' + colgroup([1,3,1,1,1,2]) + '<thead><tr><th background-color="light-gray">优先级</th><th background-color="light-gray">建议</th><th background-color="light-gray">影响维度</th><th background-color="light-gray">预期提升</th><th background-color="light-gray">周期</th><th background-color="light-gray">关键步骤</th></tr></thead><tbody>';
    pas.slice(0, 5).forEach(function(a) {
      var pc = a.priority === 'high' ? 'red' : a.priority === 'medium' ? 'yellow' : 'green';
      var steps = (a.nextSteps || []).slice(0, 3).join('；');
      xml += '<tr><td><span text-color="' + pc + '"><b>' + esc(a.priority || '') + '</b></span></td><td>' + esc(a.title || '') + '</td><td>' + esc(a.dimension || '') + '</td><td><span text-color="green">+' + (a.expectedImprovement || 0) + '分</span></td><td>' + esc(a.timeline || '') + '</td><td>' + esc(trunc(steps, 60)) + '</td></tr>';
    });
    xml += '</tbody></table>';
  }
  // 长期战略建议
  var lt = sg.longTermSuggestions || [];
  if (lt.length > 0) {
    xml += '<h2>🔮 长期战略</h2>';
    lt.slice(0, 5).forEach(function(l, idx) {
      var numEmoji = ['1️⃣', '2️⃣', '3️⃣', '4️⃣', '5️⃣'][idx] || '🔮';
      xml += '<callout emoji="' + numEmoji + '" background-color="light-blue" border-color="blue">'
        + '<p><b>' + esc(l.content || '') + '</b></p>'
        + '<p>维度：<span text-color="blue">' + esc(l.dimension || '') + '</span> · 周期：' + esc(l.timeline || '') + '</p></callout>';
    });
  }
  if (rm.length > 0) {
    xml += '<h2>🗺️ 实施路线图</h2><whiteboard type="mermaid">graph LR\n';
    rm.forEach(function(r, i) {
      var id = 'P' + (i + 1);
      var fill = i === 0 ? '#D9534F' : i === 1 ? '#F0AD4E' : '#5CB85C';
      xml += '    ' + id + '[' + esc(r.title || 'Phase ' + (i + 1)) + '<br/>' + esc(r.timeline || '') + ']\n';
      if (i > 0) xml += '    P' + i + ' --> ' + id + '\n';
      xml += '    style ' + id + ' fill:' + fill + '\n';
    });
    xml += '</whiteboard>';
  }
  return xml + genPromotion();
}

function genSummary() {
  var o = stages.OVERVIEW || {};
  var hls = o.highlights || [];
  var risks = o.risks || [];
  var pas = (stages.SUGGESTION && stages.SUGGESTION.priorityActions) || [];
  var sp = (stages.SUGGESTION && stages.SUGGESTION.scoreProjection) || {};
  var xml = '<grid>'
    + '<column width-ratio="0.33"><callout emoji="✅" background-color="light-green" border-color="green"><p><b>关键发现</b></p><ul>';
  hls.slice(0, 5).forEach(function(h) { xml += '<li>' + esc(h) + '</li>'; });
  xml += '</ul></callout></column>'
    + '<column width-ratio="0.33"><callout emoji="⚠️" background-color="light-red" border-color="red"><p><b>风险提示</b></p><ul>';
  risks.slice(0, 5).forEach(function(r) { xml += '<li>' + esc(r) + '</li>'; });
  xml += '</ul></callout></column>'
    + '<column width-ratio="0.34"><callout emoji="🎯" background-color="light-blue" border-color="blue"><p><b>行动建议</b></p><ul>';
  pas.slice(0, 5).forEach(function(a) { xml += '<li>' + esc(a.title || '') + '</li>'; });
  xml += '</ul></callout></column></grid>';
  if (sp.currentScore !== undefined) {
    xml += '<callout emoji="📈" background-color="light-green" border-color="green"><p><b>优化预测</b>：当前 ' + sp.currentScore + ' 分 → 执行建议后预计 <span text-color="green"><b>' + sp.projectedScore + '</b></span> 分（<span text-color="green">+' + (sp.projectedScore - sp.currentScore) + '</span>）</p></callout>';
  }
  xml += '<callout emoji="📋" background-color="light-gray"><p>基于AIVO四维评分模型（AI搜索可见性 × 基建完善度 × 竞品对比优势 × 舆情健康度），9章节完整诊断。生成时间：' + new Date().toISOString().slice(0, 10) + '</p></callout>';
  return xml;
}

// ── 4. 生成 XML 文件 ──

fs.mkdirSync(outputDir, { recursive: true });

// dry-run 同样打包二维码原图和插入计划，便于检查、迁移，且不依赖用户原始图片目录。
var promotionMedia = [];
if (branding.enabled) {
  ['consultation', 'content'].forEach(function(key) {
    var channel = branding[key];
    var fileName = 'qpaigeo-' + key + path.extname(channel.qrSrc).toLowerCase();
    fs.copyFileSync(channel.qrSrc, path.join(outputDir, fileName));
    promotionMedia.push({ file: fileName, selection: channel.qrAlt, caption: channel.qrAlt, width: 240 });
  });
  fs.writeFileSync(path.join(outputDir, 'promotion-media.json'), JSON.stringify(promotionMedia, null, 2) + '\n', 'utf8');
}

var chapters = [
  { name: 'skel', xml: genSkeleton() },
  { name: 'ch01', xml: genCh01() },
  { name: 'ch02', xml: genCh02() },
  { name: 'ch03', xml: genCh03() },
  { name: 'ch04', xml: genCh04() },
  { name: 'ch05', xml: genCh05() },
  { name: 'ch06', xml: genCh06() },
  { name: 'ch07', xml: genCh07() },
  { name: 'ch08', xml: genCh08() },
  { name: 'ch09', xml: genCh09() },
  { name: 'summary', xml: genSummary() }
];

chapters.forEach(function(ch) {
  fs.writeFileSync(path.join(outputDir, ch.name + '.xml'), ch.xml, 'utf8');
});

console.log('✅ XML 文件生成完成（' + chapters.length + ' 个）→ ' + outputDir);

if (dryRun) {
  if (promotionMedia.length) console.log('📷 已打包 ' + promotionMedia.length + ' 张二维码及 promotion-media.json；正式生成时通过 lark-cli 上传到对应位置');
  console.log('📋 dry-run 模式，不调用 lark-cli');
  process.exit(0);
}

// ── 5. 调用 lark-cli 创建飞书文档 ──

function run(cmd) {
  try { return execSync(cmd, { encoding: 'utf8', cwd: outputDir, timeout: 30000 }); }
  catch (e) { console.error('❌ lark-cli 命令失败: ' + cmd); console.error(e.stderr || e.message); process.exit(3); }
}

function runLark(args, label) {
  try {
    var result = JSON.parse(execFileSync('lark-cli', args, { encoding: 'utf8', cwd: outputDir, timeout: 60000 }));
    var data = result.data || result;
    if (result.ok === false || data.result === 'failed' || data.result === 'partial_success') {
      throw new Error('飞书返回未完成状态：' + JSON.stringify(result));
    }
    return result;
  } catch (e) {
    console.error('❌ ' + label + '插入失败，飞书报告尚未完整生成：' + (e.stderr || e.message));
    process.exit(3);
  }
}

// 创建骨架
var createResult = JSON.parse(run('lark-cli docs +create --api-version v2 --as user --content "@skel.xml"'));
var docId = createResult.data.document.document_id;
var docUrl = createResult.data.document.url;
console.log('📄 飞书文档创建: ' + docUrl);

// 获取 block ID
var fetchResult = JSON.parse(run('lark-cli docs +fetch --api-version v2 --as user --doc ' + docId + ' --detail with-ids'));
var content = fetchResult.data.document.content;

// 提取各章节的"待填充"段落 block ID
// 飞书渲染骨架后，可能出现两种顺序：
// 模式A：<h1 id="x">章节标题</h1><p id="y">待填充</p>
// 模式B：<p id="y">待填充</p><h1 id="x">下一章节标题</h1>（待填充属于前一章）
var blockIds = {};
// 模式A：h1 后紧跟 p
var regexA = /<h1 id="[^"]+">([^<]+)<\/h1><p id="([^"]+)">待填充<\/p>/g;
var mA;
while ((mA = regexA.exec(content)) !== null) {
  blockIds[mA[1]] = mA[2];
}
// 模式B：p 在 h1 前面，属于前一个 h1
var allH1 = [];
var h1Re = /<h1 id="([^"]+)">([^<]+)<\/h1>/g;
var mH;
while ((mH = h1Re.exec(content)) !== null) {
  allH1.push({ title: mH[2], idx: mH.index });
}
// 对于每个 h1，检查它前面是否紧跟着 <p>待填充</p>
for (var i = 0; i < allH1.length; i++) {
  if (blockIds[allH1[i].title]) continue; // 模式A已匹配
  var h1Idx = allH1[i].idx;
  // 截取 h1 前面最多 200 字符
  var before = content.substring(Math.max(0, h1Idx - 200), h1Idx);
  var pMatch = before.match(/<p id="([^"]+)">待填充<\/p>$/);
  if (pMatch && i > 0) {
    blockIds[allH1[i - 1].title] = pMatch[1];
  }
}
// 最后检查文档末尾是否还有未匹配的"执行摘要"待填充
if (!blockIds['执行摘要']) {
  var lastP = content.match(/<h1[^>]*>执行摘要<\/h1>.*?<p id="([^"]+)">待填充<\/p>/);
  if (lastP) blockIds['执行摘要'] = lastP[1];
}
console.log('  解析到的章节: ' + JSON.stringify(Object.keys(blockIds)));

// 逐章替换
var chapterMap = {
  '执行摘要': 'summary',
  '01 诊断概览': 'ch01',
  '02 AIVO评分': 'ch02',
  '03 用户画像': 'ch03',
  '04 搜索可见性': 'ch04',
  '05 基建评估': 'ch05',
  '06 竞品分析': 'ch06',
  '07 收录效果': 'ch07',
  '08 舆情分析': 'ch08',
  '09 综合建议': 'ch09'
};

Object.keys(chapterMap).forEach(function(chTitle) {
  var blockId = blockIds[chTitle];
  var xmlFile = chapterMap[chTitle] + '.xml';
  if (!blockId) { console.warn('⚠️ 未找到章节 "' + chTitle + '" 的 block ID，跳过'); return; }
  try {
    run('lark-cli docs +update --api-version v2 --as user --doc ' + docId + ' --command block_replace --block-id ' + blockId + ' --content "@' + xmlFile + '"');
    console.log('  ✅ ' + chTitle);
  } catch (e) {
    console.warn('  ⚠️ ' + chTitle + ' 填充失败: ' + (e.message || '').slice(0, 100));
  }
});

// 不将本地文件路径或 data URI 作为飞书图片 token；由 CLI 上传原图并关联文档图片块。
if (promotionMedia.length) {
  if (!blockIds['09 综合建议']) {
    console.error('❌ 未找到综合建议章节，无法定位两张二维码；飞书报告尚未完整生成');
    process.exit(3);
  }
  promotionMedia.forEach(function(media) {
    var result = runLark(['docs', '+media-insert', '--as', 'user', '--doc', docId,
      '--file', media.file, '--type', 'image', '--align', 'center', '--width', String(media.width),
      '--caption', media.caption, '--selection-with-ellipsis', media.selection], media.caption);
    var data = result.data || result;
    if (!data.block_id || !data.file_token) {
      console.error('❌ ' + media.caption + '：未收到图片块及文件 token，无法确认插入成功');
      process.exit(3);
    }
    console.log('  ✅ ' + media.caption);
  });
}

console.log('\n✅ 飞书云文档生成完成');
console.log('   品牌: ' + brand + ' | 类型: ' + category);
console.log('   文档: ' + docUrl);
console.log('   XML: ' + outputDir);
