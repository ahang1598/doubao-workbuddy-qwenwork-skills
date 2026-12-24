/* 狗不扯蛋专题研究 · 图表运行时
   只做交互：悬停读数、K线区间切换、三维旋转、时间线/传导链展开、部件与关系弹窗。
   所有图表在 Python 里已经排好版，这里不重算坐标。 */
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';

  function qsa(root, sel) {
    return Array.prototype.slice.call(root.querySelectorAll(sel));
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function parseData(fig) {
    var el = fig.querySelector('script.ck-data');
    if (!el) return null;
    try { return JSON.parse(el.textContent); } catch (e) { return null; }
  }
  function fmt(v, d) {
    if (v === null || v === undefined || v === '' || isNaN(Number(v))) return '—';
    var n = Number(v);
    if (Math.abs(n - Math.round(n)) < 1e-9) return Math.round(n).toLocaleString('en-US');
    return n.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: d === undefined ? 2 : d });
  }
  function pct(v) {
    if (v === null || v === undefined || isNaN(Number(v))) return '—';
    var n = Number(v);
    return (n > 0 ? '+' : '') + n.toFixed(1) + '%';
  }
  function tipEl(fig) {
    var tip = fig.querySelector('.ck-tip');
    if (!tip) {
      tip = document.createElement('div');
      tip.className = 'ck-tip';
      tip.hidden = true;
      fig.appendChild(tip);
    }
    return tip;
  }
  function showTipAt(fig, clientX, clientY, html) {
    var tip = tipEl(fig);
    tip.innerHTML = html;
    tip.hidden = false;
    var fr = fig.getBoundingClientRect();
    tip.style.left = '0px';
    tip.style.top = '0px';
    var tw = tip.offsetWidth, th = tip.offsetHeight;
    var x = clientX - fr.left + 14, y = clientY - fr.top + 14;
    if (x + tw > fr.width - 6) x = clientX - fr.left - tw - 14;
    if (x < 6) x = 6;
    if (y + th > fr.height - 6) y = clientY - fr.top - th - 14;
    if (y < 6) y = 6;
    tip.style.left = x + 'px';
    tip.style.top = y + 'px';
  }
  function showTipEl(fig, el, html) {
    var r = el.getBoundingClientRect();
    showTipAt(fig, r.left + r.width / 2, r.top, html);
  }
  function hideTip(fig) {
    var tip = fig.querySelector('.ck-tip');
    if (tip) tip.hidden = true;
  }
  function svgPoint(svg, evt) {
    var r = svg.getBoundingClientRect();
    var vb = svg.viewBox.baseVal;
    return {
      x: (evt.clientX - r.left) / r.width * vb.width,
      y: (evt.clientY - r.top) / r.height * vb.height
    };
  }

  /* ------------------------------------------------------------ 通用几何 */
  // 可视区间由缩放层维护，所有读数都按当前视窗换算，不再假设全量显示。
  function spanOf(fig, n) {
    var v = fig.__ckv;
    if (v && v.n === n && v.i1 > v.i0) return { i0: v.i0, i1: v.i1 };
    return { i0: 0, i1: Math.max(1, n - 1) };
  }
  function xOf(fig, g, n, i) {
    var s = spanOf(fig, n);
    return g.left + g.width * (i - s.i0) / Math.max(1e-6, s.i1 - s.i0);
  }
  function idxOf(fig, g, n, px) {
    var s = spanOf(fig, n);
    return s.i0 + (px - g.left) / g.width * (s.i1 - s.i0);
  }
  function niceTicks(lo, hi, want) {
    want = Math.max(3, want || 5);
    var span = hi - lo;
    if (!(span > 0)) return [lo, lo + 1];
    var mag = Math.pow(10, Math.floor(Math.log(span / want) / Math.LN10));
    var best = null;
    [1, 2, 2.5, 5, 10].forEach(function (m) {
      var st = m * mag;
      var a = Math.ceil(lo / st - 1e-9) * st, b = Math.floor(hi / st + 1e-9) * st;
      var cnt = Math.round((b - a) / st) + 1;
      // 标签太少（只看得到两三根刻度）也算不合格，和理想数量一起打分。
      var score = Math.abs(cnt - want) + (cnt < 3 ? 4 : 0);
      if (!best || score < best.score) best = { st: st, a: a, b: b, score: score };
    });
    var out = [];
    for (var v = best.a; v <= best.b + 1e-9; v += best.st) {
      out.push(Math.round(v * 1e8) / 1e8);
    }
    return out.length ? out : [lo, hi];
  }
  function fmtAxis(v) {
    var a = Math.abs(v), sign = v < 0 ? '-' : '';
    function trim(x) { return String(Math.round(x * 100) / 100); }
    if (a >= 1e8) return sign + trim(a / 1e8) + '亿';
    if (a >= 1e4) return sign + trim(a / 1e4) + '万';
    return fmt(v);
  }
  function dateLabel(s, yearSpan) {
    s = String(s || '');
    if (s.length >= 10) return yearSpan > 0 ? s.slice(0, 7) : s.slice(5, 10);
    return s;
  }
  function yearsOf(dates) {
    if (!dates || dates.length < 2) return 0;
    var a = String(dates[0]), b = String(dates[dates.length - 1]);
    if (a.length < 4 || b.length < 4) return 0;
    var ya = parseInt(a.slice(0, 4), 10), yb = parseInt(b.slice(0, 4), 10);
    return isFinite(ya) && isFinite(yb) ? yb - ya : 0;
  }
  function mk(name, attrs) {
    var n = document.createElementNS(NS, name);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    return n;
  }

  // 触屏捏合缩放：桌面用滚轮，手机用双指。两指间距变化即缩放、两指中点移动即平移，
  // 锚点取中点下的那根数据。单指一律不接管——横向交给 .ck-canvas 原生滚动、
  // 竖向交给页面滚动，避免整页被一张图卡住。
  // opt = {fig, x0, w, view, clamp, render, min, max}
  function bindPinch(svg, opt) {
    var snap = null;
    function localX(cx) {
      var r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal;
      return (cx - r.left) / (r.width || 1) * (vb.width || 1);
    }
    function frac(px) {
      return Math.max(0, Math.min(1, (px - opt.x0) / (opt.w || 1)));
    }
    function gap(a, b) {
      var dx = a.clientX - b.clientX, dy = a.clientY - b.clientY;
      return Math.sqrt(dx * dx + dy * dy) || 1;
    }
    svg.addEventListener('touchstart', function (e) {
      if (e.touches.length !== 2) { snap = null; return; }
      e.preventDefault();
      var a = e.touches[0], b = e.touches[1];
      var span = opt.view.i1 - opt.view.i0;
      var t = frac(localX((a.clientX + b.clientX) / 2));
      snap = { gap: gap(a, b), span: span, anchor: opt.view.i0 + t * span };
      opt.fig.__ckpinch = true;
      hideTip(opt.fig);
      var cross = opt.fig.querySelector('.ck-cross');
      if (cross) cross.style.display = 'none';
    }, { passive: false });
    svg.addEventListener('touchmove', function (e) {
      if (!snap) return;
      if (e.touches.length < 2) {  // 松掉一根手指就退回单指，别再吃页面滚动
        snap = null;
        opt.fig.__ckpinch = false;
        opt.fig.__ckpinchAt = Date.now();
        return;
      }
      e.preventDefault();  // 别让双指外溢成浏览器缩放
      var a = e.touches[0], b = e.touches[1];
      var span = snap.span * snap.gap / gap(a, b);
      span = Math.max(opt.min, Math.min(opt.max, span));
      var t = frac(localX((a.clientX + b.clientX) / 2));
      opt.view.i0 = snap.anchor - t * span;
      opt.view.i1 = opt.view.i0 + span;
      opt.clamp(opt.view);
      opt.render();
    }, { passive: false });
    function end(e) {
      if (e.touches && e.touches.length) return;
      if (!snap) return;
      snap = null;
      opt.fig.__ckpinch = false;
      opt.fig.__ckpinchAt = Date.now();
    }
    svg.addEventListener('touchend', end);
    svg.addEventListener('touchcancel', end);
  }

  // 触屏轻点读数：手指抬起即按该点读数。手指划过（≥8px，含滚动图容器）不弹，
  // 刚做完双指缩放（400ms 内）也不弹，免得缩放结束顺手冒出一张卡。
  function tapRead(fig, el, fn) {
    var down = null;
    el.addEventListener('pointerdown', function (e) {
      down = e.pointerType === 'touch' ? { x: e.clientX, y: e.clientY } : null;
    });
    el.addEventListener('pointerup', function (e) {
      var d = down;
      down = null;
      if (e.pointerType !== 'touch' || !d) return;
      if (Math.abs(e.clientX - d.x) > 8 || Math.abs(e.clientY - d.y) > 8) return;
      if (fig.__ckpinch || Date.now() - (fig.__ckpinchAt || 0) < 400) return;
      fn(e);
    });
  }

  /* ------------------------------------------------------------ K 线 */
  function initKline(fig) {
    var data = parseData(fig);
    var svg = fig.querySelector('svg');
    var hit = fig.querySelector('.ck-hit');
    var cross = fig.querySelector('.ck-cross');
    var group = fig.querySelector('.ck-zdyn');
    if (!data || !svg || !hit || !cross || !group) return;
    var G = data.geom, n = data.dates.length;
    var lineEl = cross.querySelector('.ck-cross-line');
    var dot = cross.querySelector('.ck-cross-dot');
    if (dot) dot.style.display = 'none';
    var view = { i0: Math.max(0, n - (data['default'] || 250)), i1: n, n: n };
    fig.__ckv = view;
    var pw = G.width - G.left - G.right;
    var clip = svg.querySelector('clipPath');
    var clipUrl = clip ? 'url(#' + clip.id + ')' : 'none';
    var drag = null, moved = false;

    function clamp(v) {
      var cnt = v.i1 - v.i0;
      if (cnt >= n) { v.i0 = 0; v.i1 = n; return; }
      if (v.i0 < 0) { v.i1 -= v.i0; v.i0 = 0; }
      if (v.i1 > n) { v.i0 -= (v.i1 - n); v.i1 = n; }
      if (v.i0 < 0) v.i0 = 0;
    }

    function render() {
      var i0 = Math.max(0, Math.floor(view.i0));
      var i1 = Math.min(n, Math.ceil(view.i1));
      var cnt = Math.max(2, i1 - i0);
      var lo = Infinity, hi = -Infinity, i, k;
      for (i = i0; i < i1; i++) {
        if (data.low[i] < lo) lo = data.low[i];
        if (data.high[i] > hi) hi = data.high[i];
      }
      data.ma.forEach(function (m) {
        for (i = i0; i < i1; i++) {
          var v = m.values[i];
          if (v !== null && v !== undefined && isFinite(v)) {
            if (v < lo) lo = v;
            if (v > hi) hi = v;
          }
        }
      });
      if (!isFinite(lo) || !isFinite(hi)) { lo = 0; hi = 1; }
      var pad = (hi - lo) * 0.06 || 1;
      lo -= pad; hi += pad;
      var ticks = niceTicks(lo, hi, 5);
      lo = Math.min(lo, ticks[0]);
      hi = Math.max(hi, ticks[ticks.length - 1]);
      var span = hi - lo || 1;
      var y = function (v) { return G.top + G.pheight * (hi - v) / span; };
      var step = pw / cnt;
      var bw = Math.max(1.2, Math.min(9, step * 0.62));
      while (group.firstChild) group.removeChild(group.firstChild);

      ticks.forEach(function (t) {
        group.appendChild(mk('line', { x1: G.left, y1: y(t), x2: G.left + pw, y2: y(t),
          stroke: '#EDF1F4', 'stroke-width': 1 }));
        var tx = mk('text', { x: G.left - 9, y: y(t) + 4, 'font-size': 10.5,
          fill: '#6B7A89', 'text-anchor': 'end' });
        tx.textContent = fmt(t);
        group.appendChild(tx);
      });

      // 成交额/成交量
      var vmax = 1e-9;
      for (i = i0; i < i1; i++) if (isFinite(data.bars[i]) && data.bars[i] > vmax) vmax = data.bars[i];
      for (i = i0; i < i1; i++) {
        var bh = G.vheight * data.bars[i] / vmax;
        var col = data.close[i] >= data.open[i] ? data.colors.up : data.colors.down;
        group.appendChild(mk('rect', { x: G.left + step * (i - i0 + 0.5) - bw / 2,
          y: G.vtop + G.vheight - bh, width: bw, height: Math.max(0.4, bh),
          fill: col, opacity: 0.55 }));
      }
      var vl = mk('text', { x: G.left - 9, y: G.vtop + 10, 'font-size': 9.5, fill: '#6B7A89',
        'text-anchor': 'end' });
      vl.textContent = data.volLabel;
      group.appendChild(vl);
      var vr = mk('text', { x: G.left + pw, y: G.vtop + 10, 'font-size': 9.5,
        fill: '#6B7A89', 'text-anchor': 'end' });
      vr.textContent = fmtAxis(vmax);
      group.appendChild(vr);
      group.appendChild(mk('line', { x1: G.left, y1: G.vtop + G.vheight, x2: G.left + pw,
        y2: G.vtop + G.vheight, stroke: '#DDE1E6', 'stroke-width': 1 }));

      // K 线与均线：统一裁剪在价格面板内
      var inner = mk('g', { 'clip-path': clipUrl });
      for (i = i0; i < i1; i++) {
        var x = G.left + step * (i - i0 + 0.5);
        var c = data.close[i] >= data.open[i] ? data.colors.up : data.colors.down;
        inner.appendChild(mk('line', { x1: x, y1: y(data.high[i]), x2: x, y2: y(data.low[i]),
          stroke: c, 'stroke-width': Math.max(0.8, bw * 0.12) }));
        var bt = y(Math.max(data.open[i], data.close[i]));
        var bb = y(Math.min(data.open[i], data.close[i]));
        inner.appendChild(mk('rect', { x: x - bw / 2, y: bt, width: bw,
          height: Math.max(1, bb - bt), fill: c }));
      }
      data.ma.forEach(function (m, k2) {
        var d = '', started = false;
        for (i = i0; i < i1; i++) {
          var v = m.values[i];
          if (v === null || v === undefined || !isFinite(v)) { started = false; continue; }
          var px = G.left + step * (i - i0 + 0.5);
          d += (started ? ' L' : ' M') + px.toFixed(1) + ',' + y(v).toFixed(1);
          started = true;
        }
        if (d) inner.appendChild(mk('path', { d: d.trim(), fill: 'none',
          stroke: data.colors.ma[k2 % data.colors.ma.length], 'stroke-width': 1.6,
          'stroke-linejoin': 'round' }));
      });
      group.appendChild(inner);

      // 右端最新收盘价
      var lastV = data.close[i1 - 1];
      group.appendChild(mk('rect', { x: G.left + pw + 4, y: y(lastV) - 9, width: 56,
        height: 18, fill: '#002960', rx: 1 }));
      var pt = mk('text', { x: G.left + pw + 32, y: y(lastV) + 4, 'font-size': 10.5,
        fill: '#FFFFFF', 'font-weight': 600, 'text-anchor': 'middle' });
      pt.textContent = fmt(lastV);
      group.appendChild(pt);

      // 日期刻度
      var ys = yearsOf(data.dates);
      [0, 0.25, 0.5, 0.75, 1].forEach(function (t) {
        var idx = Math.round(i0 + (cnt - 1) * t);
        if (idx < i0 || idx >= i1) return;
        var tx2 = mk('text', { x: G.left + step * (idx - i0 + 0.5), y: G.vtop + G.vheight + 26,
          'font-size': 10, fill: '#6B7A89', 'text-anchor': 'middle' });
        tx2.textContent = dateLabel(data.dates[idx], ys);
        group.appendChild(tx2);
      });
    }

    function mark(evt) {
      var p = svgPoint(svg, evt);
      var cnt = Math.max(1, view.i1 - view.i0);
      var local = Math.floor((p.x - G.left) / (pw / cnt));
      local = Math.max(0, Math.min(cnt - 1, local));
      var i = Math.min(n - 1, Math.floor(view.i0) + local);
      var x = G.left + (pw / cnt) * (local + 0.5);
      lineEl.setAttribute('x1', x); lineEl.setAttribute('x2', x);
      lineEl.setAttribute('y1', G.top);
      lineEl.setAttribute('y2', G.vtop + G.vheight);
      cross.style.display = '';
      var o = data.open[i], h = data.high[i], l = data.low[i], c = data.close[i];
      var prev = i > 0 ? data.close[i - 1] : o;
      var chg = prev ? (c / prev - 1) * 100 : 0;
      var html = '<div class="tt">' + esc(data.dates[i]) + '</div>' +
        '<div class="r"><span>开盘</span><b>' + fmt(o) + '</b></div>' +
        '<div class="r"><span>最高</span><b>' + fmt(h) + '</b></div>' +
        '<div class="r"><span>最低</span><b>' + fmt(l) + '</b></div>' +
        '<div class="r"><span>收盘</span><b>' + fmt(c) + '</b></div>' +
        '<div class="r"><span>涨跌幅</span><b class="' + (chg >= 0 ? 'up' : 'down') + '">' +
        pct(chg) + '</b></div>' +
        '<div class="r"><span>' + esc(data.volLabel) + '</span><b>' + fmtAxis(data.bars[i]) +
        '</b></div>';
      showTipAt(fig, evt.clientX, evt.clientY, html);
    }

    // 触屏：双指缩放；单指横滑交给 .ck-canvas 原生滚动（触摸指针不参与拖动平移）。
    bindPinch(svg, { fig: fig, x0: G.left, w: pw, view: view, clamp: clamp, render: render,
      min: 15, max: n });
    tapRead(fig, svg, mark);

    svg.addEventListener('pointerdown', function (e) {
      if (e.pointerType === 'touch' || fig.__ckpinch) return;
      drag = { x: e.clientX, i0: view.i0, i1: view.i1 };
      moved = false;
      try { svg.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    });
    svg.addEventListener('pointermove', function (e) {
      if (fig.__ckpinch || e.pointerType === 'touch') return;  // 触屏读数走轻点，滑动不弹卡
      if (drag) {
        var step = pw / Math.max(1, drag.i1 - drag.i0);
        var shift = (e.clientX - drag.x) / step;
        if (Math.abs(e.clientX - drag.x) > 2) moved = true;
        view.i0 = drag.i0 - shift;
        view.i1 = drag.i1 - shift;
        clamp(view);
        render();
        cross.style.display = 'none';
        hideTip(fig);
        return;
      }
      mark(e);
    });
    function endDrag(e) {
      if (!drag) return;
      drag = null;
      try { svg.releasePointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    }
    svg.addEventListener('pointerup', endDrag);
    svg.addEventListener('pointercancel', endDrag);
    svg.addEventListener('pointerleave', function (e) {
      if (drag || e.pointerType === 'touch') return;  // 触屏抬手也会发 leave，别抹掉刚弹出的读数
      cross.style.display = 'none';
      hideTip(fig);
    });
    svg.addEventListener('wheel', function (e) {
      var p = svgPoint(svg, e);
      if (p.x < G.left || p.x > G.left + pw) return;
      e.preventDefault();
      var t = Math.max(0, Math.min(1, (p.x - G.left) / pw));
      var cnt = view.i1 - view.i0;
      var anchor = view.i0 + t * cnt;
      var next = Math.max(15, Math.min(n, cnt * (e.deltaY > 0 ? 1.2 : 1 / 1.2)));
      view.i0 = anchor - t * next;
      view.i1 = view.i0 + next;
      clamp(view);
      render();
    }, { passive: false });
    svg.addEventListener('dblclick', function () {
      view.i0 = Math.max(0, n - (data['default'] || 250));
      view.i1 = n;
      render();
    });
    svg.addEventListener('keydown', function (e) {
      var step = Math.max(1, (view.i1 - view.i0) * 0.1), used = true;
      if (e.key === 'ArrowLeft') { view.i0 -= step; view.i1 -= step; }
      else if (e.key === 'ArrowRight') { view.i0 += step; view.i1 += step; }
      else if (e.key === '+' || e.key === '=') {
        var c1 = (view.i1 - view.i0) / 1.2, m1 = (view.i0 + view.i1) / 2;
        view.i0 = m1 - c1 / 2; view.i1 = m1 + c1 / 2;
      } else if (e.key === '-' || e.key === '_') {
        var c2 = Math.min(n, (view.i1 - view.i0) * 1.2), m2 = (view.i0 + view.i1) / 2;
        view.i0 = m2 - c2 / 2; view.i1 = m2 + c2 / 2;
      } else used = false;
      if (used) { e.preventDefault(); clamp(view); render(); }
    });
    svg.style.cursor = 'crosshair';
    svg.style.touchAction = 'pan-x pan-y';
    render();
  }

  /* ------------------------------------------------------------ 单指标时序 */
  function initTS(fig) {
    var data = parseData(fig);
    var svg = fig.querySelector('svg');
    var hit = fig.querySelector('.ck-hit');
    if (!data || !data.geom || !svg || !hit) return;
    var lineEl = fig.querySelector('.ck-cross-line');
    var dot = fig.querySelector('.ck-cross-dot');
    var g = data.geom;
    var vals = data.values, n = vals.length;
    var sorted = vals.slice().sort(function (a, b) { return a - b; });
    function move(evt) {
      if (fig.__ckpan || fig.__ckpinch) return;
      if (evt.type === 'pointermove' && evt.pointerType === 'touch') return;  // 触屏滑动不弹卡
      var p = svgPoint(svg, evt);
      var i = Math.round(idxOf(fig, g, n, p.x));
      i = Math.max(0, Math.min(n - 1, i));
      var v = vals[i];
      var x = xOf(fig, g, n, i);
      var y = g.top + g.height * (g.ymax - v) / (g.ymax - g.ymin || 1);
      lineEl.style.display = ''; lineEl.setAttribute('x1', x); lineEl.setAttribute('x2', x);
      lineEl.setAttribute('y1', g.top); lineEl.setAttribute('y2', g.top + g.height);
      dot.style.display = ''; dot.setAttribute('cx', x); dot.setAttribute('cy', y);
      var base = data.devBase || data.mean || 0;
      var dev = base ? (v / base - 1) * 100 : 0;
      var rank = 0;
      for (var k = 0; k < sorted.length; k++) { if (sorted[k] <= v) rank = k + 1; }
      var html = '<div class="tt">' + esc(data.dates[i]) + '</div>' +
        '<div class="r"><span>' + esc(data.label) + '</span><b>' + fmt(v) + esc(data.unit) + '</b></div>' +
        '<div class="r"><span>' + esc(data.devLabel || '偏离均值') + '</span><b class="' + (dev >= 0 ? 'up' : 'down') + '">' + pct(dev) + '</b></div>' +
        '<div class="r"><span>历史分位</span><b>' + (rank / n * 100).toFixed(0) + '%</b></div>';
      showTipAt(fig, evt.clientX, evt.clientY, html);
    }
    hit.addEventListener('pointermove', move);
    tapRead(fig, hit, move);
    hit.addEventListener('pointerleave', function (e) {
      if (e.pointerType === 'touch') return;
      lineEl.style.display = 'none'; dot.style.display = 'none'; hideTip(fig);
    });
  }

  /* ------------------------------------------------------------ 双轴 */
  function initDual(fig) {
    var data = parseData(fig);
    var svg = fig.querySelector('svg');
    var hit = fig.querySelector('.ck-hit');
    if (!data || !data.geom || !svg || !hit) return;
    var g = data.geom, n = data.dates.length;
    var lineEl = fig.querySelector('.ck-cross-line');
    var dots = fig.querySelector('.ck-dual-dots');
    if (!dots) {
      dots = document.createElementNS(NS, 'g');
      dots.setAttribute('class', 'ck-dual-dots');
      svg.appendChild(dots);
    }
    var infl = data.inflections || [];
    function move(evt) {
      if (fig.__ckpan || fig.__ckpinch) return;
      if (evt.type === 'pointermove' && evt.pointerType === 'touch') return;  // 触屏滑动不弹卡
      var p = svgPoint(svg, evt);
      var i = Math.round(idxOf(fig, g, n, p.x));
      i = Math.max(0, Math.min(n - 1, i));
      // 吸附到最近拐点
      var best = null, bestD = 1e9;
      infl.forEach(function (k) {
        var d = Math.abs(k - i) * g.width / Math.max(1, spanOf(fig, n).i1 - spanOf(fig, n).i0);
        if (d < bestD) { bestD = d; best = k; }
      });
      if (best !== null && bestD <= 14) i = best;
      var x = xOf(fig, g, n, i);
      lineEl.style.display = ''; lineEl.setAttribute('x1', x); lineEl.setAttribute('x2', x);
      lineEl.setAttribute('y1', g.top); lineEl.setAttribute('y2', g.top + g.height);
      dots.innerHTML = '';
      var html = '<div class="tt">' + esc(data.dates[i]) + '</div>';
      data.series.forEach(function (s) {
        var v = s.values[i];
        if (v === null || v === undefined || isNaN(Number(v))) return;
        var lo = s.axis === 'right' ? g.rightMin : g.leftMin;
        var hi = s.axis === 'right' ? g.rightMax : g.leftMax;
        var y = g.top + g.height * (hi - v) / (hi - lo || 1);
        var c = document.createElementNS(NS, 'circle');
        c.setAttribute('cx', x); c.setAttribute('cy', y); c.setAttribute('r', 3.4);
        c.setAttribute('fill', s.color); c.setAttribute('stroke', '#fff');
        c.setAttribute('stroke-width', '1.2');
        dots.appendChild(c);
        html += '<div class="r"><span><i style="display:inline-block;width:7px;height:7px;' +
          'background:' + s.color + ';margin-right:5px"></i>' + esc(s.name) + '</span><b>' +
          fmt(v) + esc(s.unit || '') + '</b></div>';
      });
      showTipAt(fig, evt.clientX, evt.clientY, html);
    }
    hit.addEventListener('pointermove', move);
    tapRead(fig, hit, move);
    hit.addEventListener('pointerleave', function (e) {
      if (e.pointerType === 'touch') return;
      lineEl.style.display = 'none'; dots.innerHTML = ''; hideTip(fig);
    });
  }

  /* ------------------------------------------------------------ 利率曲线 */
  function initYield(fig) {
    var data = parseData(fig);
    var svg = fig.querySelector('svg');
    var hit = fig.querySelector('.ck-hit');
    if (!data || !data.geom || !svg || !hit) return;
    var g = data.geom, n = data.tenors.length;
    var lineEl = fig.querySelector('.ck-cross-line');
    function move(evt) {
      if (evt.type === 'pointermove' && evt.pointerType === 'touch') return;  // 触屏滑动不弹卡
      var p = svgPoint(svg, evt);
      var i = Math.floor((p.x - g.left) / g.width * n);
      i = Math.max(0, Math.min(n - 1, i));
      var x = g.left + g.width * (i + 0.5) / n;
      lineEl.style.display = ''; lineEl.setAttribute('x1', x); lineEl.setAttribute('x2', x);
      lineEl.setAttribute('y1', g.top); lineEl.setAttribute('y2', g.top + g.height);
      var html = '<div class="tt">' + esc(data.tenors[i]) + '</div>';
      data.curves.forEach(function (c) {
        var v = c.values[i];
        html += '<div class="r"><span><i style="display:inline-block;width:7px;height:7px;' +
          'background:' + c.color + ';margin-right:5px"></i>' + esc(c.name) + '</span><b>' +
          fmt(v) + '%</b></div>';
      });
      showTipAt(fig, evt.clientX, evt.clientY, html);
    }
    hit.addEventListener('pointermove', move);
    tapRead(fig, hit, move);
    hit.addEventListener('pointerleave', function (e) {
      if (e.pointerType === 'touch') return;
      lineEl.style.display = 'none'; hideTip(fig);
    });
  }

  /* ------------------------------------------------------------ 估值区间 */
  function initVal(fig) {
    var data = parseData(fig);
    var svg = fig.querySelector('svg');
    var hit = fig.querySelector('.ck-hit');
    if (!data || !data.geom || !svg || !hit) return;
    var g = data.geom, n = data.dates.length;
    var lineEl = fig.querySelector('.ck-cross-line');
    function move(evt) {
      if (fig.__ckpan || fig.__ckpinch) return;
      if (evt.type === 'pointermove' && evt.pointerType === 'touch') return;  // 触屏滑动不弹卡
      var p = svgPoint(svg, evt);
      var i = Math.round(idxOf(fig, g, n, p.x));
      i = Math.max(0, Math.min(n - 1, i));
      var x = xOf(fig, g, n, i);
      lineEl.style.display = ''; lineEl.setAttribute('x1', x); lineEl.setAttribute('x2', x);
      lineEl.setAttribute('y1', g.top); lineEl.setAttribute('y2', g.top + g.height);
      var cur = data.basis[i] ? data.close[i] / data.basis[i] : null;
      var html = '<div class="tt">' + esc(data.dates[i]) + '</div>' +
        '<div class="r"><span>收盘价</span><b>' + fmt(data.close[i]) + esc(data.unit) + '</b></div>';
      if (cur !== null && isFinite(cur)) {
        html += '<div class="r"><span>当前' + esc(data.multipleLabel) + '</span><b>' +
          cur.toFixed(1) + '×</b></div>';
      }
      data.labels.forEach(function (lab, k) {
        var v = data.implied[k][i];
        if (v === null || v === undefined || isNaN(Number(v))) return;
        html += '<div class="r"><span>' + esc(lab) + ' 隐含</span><b>' + fmt(v) + '</b></div>';
      });
      showTipAt(fig, evt.clientX, evt.clientY, html);
    }
    hit.addEventListener('pointermove', move);
    tapRead(fig, hit, move);
    hit.addEventListener('pointerleave', function (e) {
      if (e.pointerType === 'touch') return;
      lineEl.style.display = 'none'; hideTip(fig);
    });
  }

  /* ------------------------------------------------------------ 二维气泡 */
  function initBubble(fig, data) {
    qsa(fig, '.ck-bub').forEach(function (el) {
      var it = data.items[parseInt(el.getAttribute('data-i'), 10)];
      if (!it) return;
      function show() {
        var html = '<div class="tt">' + esc(it.name) + '</div>' +
          '<div class="r"><span>' + esc((data.x || {}).label || 'X') + '</span><b>' +
          fmt(it.x) + esc((data.x || {}).unit || '') + '</b></div>' +
          (data.dims >= 2 ? '<div class="r"><span>' + esc((data.y || {}).label || 'Y') +
            '</span><b>' + fmt(it.y) + esc((data.y || {}).unit || '') + '</b></div>' : '') +
          (it.size !== undefined ? '<div class="r"><span>' + esc((data.size || {}).label || '规模') +
            '</span><b>' + fmt(it.size) + '</b></div>' : '');
        showTipEl(fig, el, html);
      }
      el.addEventListener('pointerenter', show);
      el.addEventListener('focus', show);
      el.addEventListener('pointerleave', function (e) {
        if (e.pointerType === 'touch') return;  // 触屏抬手也会发 leave
        hideTip(fig);
      });
      el.addEventListener('blur', function () { hideTip(fig); });
    });
  }

  /* ------------------------------------------------------------ 三维气泡 */
  function init3D(fig, data) {
    var host = fig.querySelector('.ck-3d');
    if (!host) return;
    var items = data.items || [];
    if (!items.length) return;
    var extent = function (key) {
      var vs = items.map(function (it) { return Number(it[key]); }).filter(function (v) { return isFinite(v); });
      return [Math.min.apply(null, vs), Math.max.apply(null, vs)];
    };
    var ex = extent('x'), ey = extent('y'), ez = extent('z');
    var maxSize = Math.max.apply(null, items.map(function (it) { return Number(it.size) || 0; }).concat([1]));
    function norm(v, e) {
      if (e[1] === e[0]) return 0;
      return (Number(v) - e[0]) / (e[1] - e[0]) * 2 - 1;
    }
    var pts = items.map(function (it) {
      return {
        x: norm(it.x, ex), y: norm(it.y, ey), z: norm(it.z, ez),
        name: it.name, group: it.group, important: !!it.important,
        rawX: it.x, rawY: it.y, rawZ: it.z, size: it.size
      };
    });
    var state = { yaw: -0.58, pitch: 0.38, drag: null };
    var W = 880, H = 500;
    // 视图变换由 fit() 按实际内容包围盒算出，保证各角度都居中且不出界。
    var view = { cx: W / 2, cy: H / 2, k: 150 };
    var AXDIR = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
    function radiusOf(p) {
      return 5.5 + 10 * Math.sqrt(Math.max(0, (Number(p.size) || 0) / maxSize));
    }
    function textw(s) {
      var w = 0;
      for (var i = 0; i < s.length; i++) w += s.charCodeAt(i) > 255 ? 10.6 : 5.9;
      return w;
    }
    var svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', '三维气泡分布，可拖动旋转');
    svg.setAttribute('tabindex', '0');
    svg.style.width = '100%';
    svg.style.height = '100%';
    host.appendChild(svg);

    function raw(p) {
      var cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
      var cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
      var x1 = p.x * cy - p.y * sy;
      var y1 = p.x * sy + p.y * cy;
      return { sx: x1, sy: y1 * sp - p.z * cp, depth: y1 * cp + p.z * sp };
    }
    function project(p) {
      var r = raw(p);
      return { x: view.cx + r.sx * view.k, y: view.cy + r.sy * view.k, depth: r.depth };
    }
    // 对若干视角采样，取最坏情况的外接范围，令任意角度都不出画布且整体居中。
    function fit() {
      var keys = [];
      for (var i = -1; i <= 1.0001; i += 1) {
        for (var j = -1; j <= 1.0001; j += 1) keys.push({ x: i, y: j, z: -1.15, p: 4 });
      }
      keys.push({ x: 0.1, y: -1.15, z: -1.15, p: 22 });
      keys.push({ x: -1.15, y: 0.1, z: -1.15, p: 22 });
      keys.push({ x: -1.15, y: -1.15, z: 0.1, p: 22 });
      pts.forEach(function (q) {
        keys.push({ x: q.x, y: q.y, z: q.z, p: radiusOf(q) + 4 });
      });
      var saveY = state.yaw, saveP = state.pitch;
      var yaws = [], pitches = [-0.15, 0.12, 0.38, 0.72, 1.1, 1.25];
      for (var a = 0; a < 24; a++) yaws.push(a * Math.PI / 12);
      function bboxNow() {
        var mnx = 1e9, mxx = -1e9, mny = 1e9, mxy = -1e9;
        for (var ki = 0; ki < keys.length; ki++) {
          var r = raw(keys[ki]), e = keys[ki].p / view.k;
          if (r.sx - e < mnx) mnx = r.sx - e;
          if (r.sx + e > mxx) mxx = r.sx + e;
          if (r.sy - e < mny) mny = r.sy - e;
          if (r.sy + e > mxy) mxy = r.sy + e;
        }
        return { mnx: mnx, mxx: mxx, mny: mny, mxy: mxy };
      }
      // 缩放按所有采样视角里最紧的那一个来定，拖动时不会突然出界。
      for (var pass = 0; pass < 3; pass++) {
        var mnx = 1e9, mxx = -1e9, mny = 1e9, mxy = -1e9;
        for (var yi = 0; yi < yaws.length; yi++) {
          state.yaw = yaws[yi];
          for (var pi = 0; pi < pitches.length; pi++) {
            state.pitch = pitches[pi];
            var bb = bboxNow();
            if (bb.mnx < mnx) mnx = bb.mnx;
            if (bb.mxx > mxx) mxx = bb.mxx;
            if (bb.mny < mny) mny = bb.mny;
            if (bb.mxy > mxy) mxy = bb.mxy;
          }
        }
        // 按最坏视角留边会让静止时偏小，这里放大 15%，边缘那圈只放坐标轴，不会切到气泡。
        view.k = Math.min((W - 24) / Math.max(1e-6, mxx - mnx), (H - 22) / Math.max(1e-6, mxy - mny)) * 1.15;
      }
      // 居中按当前视角自身的包围盒来算，静止时四周留白才均衡。
      state.yaw = saveY; state.pitch = saveP;
      var cur = bboxNow();
      view.cx = W / 2 - (cur.mnx + cur.mxx) / 2 * view.k;
      view.cy = H / 2 - (cur.mny + cur.mxy) / 2 * view.k;
    }
    function el(name, attrs) {
      var n = document.createElementNS(NS, name);
      Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
      return n;
    }
    var colors = ['#002960', '#00A9F4', '#00478E', '#6B7A89', '#0056A5'];
    var groups = [];
    items.forEach(function (it) {
      if (it.group && groups.indexOf(it.group) < 0) groups.push(it.group);
    });

    function draw() {
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      // 地面网格
      for (var i = -1; i <= 1.001; i += 0.5) {
        var a = project({ x: i, y: -1, z: -1.15 }), b = project({ x: i, y: 1, z: -1.15 });
        var c = project({ x: -1, y: i, z: -1.15 }), d = project({ x: 1, y: i, z: -1.15 });
        svg.appendChild(el('line', { x1: a.x, y1: a.y, x2: b.x, y2: b.y, stroke: '#EDF1F4', 'stroke-width': 1 }));
        svg.appendChild(el('line', { x1: c.x, y1: c.y, x2: d.x, y2: d.y, stroke: '#EDF1F4', 'stroke-width': 1 }));
      }
      // 坐标轴
      var axes = [
        { p: { x: 1.25, y: 0, z: 0 }, c: '#00478E', label: (data.x || {}).label || 'X' },
        { p: { x: 0, y: 1.25, z: 0 }, c: '#00A9F4', label: (data.y || {}).label || 'Y' },
        { p: { x: 0, y: 0, z: 1.25 }, c: '#002960', label: (data.z || {}).label || 'Z' }
      ];
      var o = project({ x: -1.15, y: -1.15, z: -1.15 });
      axes.forEach(function (ax, ai) {
        var d = AXDIR[ai];
        var end = { x: ax.p.x - 1.15, y: ax.p.y - 1.15, z: ax.p.z - 1.15 };
        var q = project(end);
        // 轴线沿轴向外延长一小段，标签落在轴外，不压在虚线或刻度上。
        var outP = { x: end.x + d[0] * 0.3, y: end.y + d[1] * 0.3, z: end.z + d[2] * 0.3 };
        var qo = project(outP);
        svg.appendChild(el('line', { x1: o.x, y1: o.y, x2: qo.x, y2: qo.y, stroke: ax.c,
          'stroke-width': 1.2, 'stroke-dasharray': '4 3' }));
        var anchor = 'middle', pad = 0;
        if (qo.x - q.x >= 7) { anchor = 'start'; pad = 4; }
        else if (q.x - qo.x >= 7) { anchor = 'end'; pad = -4; }
        // 沿轴再外推一小段，竖直轴和斜轴都不会让文字压到轴线末端。
        var vx = qo.x - q.x, vy = qo.y - q.y, vl = Math.max(1e-6, Math.sqrt(vx * vx + vy * vy));
        var ux = vx / vl, uy = vy / vl;
        // 再沿垂直方向让开，避免近水平/近竖直的轴把文字压在线上；方向取朝画布外侧。
        var px2 = -uy * 9, py2 = ux * 9;
        if (px2 * (qo.x - W / 2) + py2 * (qo.y - H / 2) < 0) {
          px2 = -px2; py2 = -py2;
        }
        ax._lbl = {
          x: Math.max(12, Math.min(W - 12, qo.x + ux * 13 + px2 + pad)),
          y: Math.max(14, Math.min(H - 10, qo.y + uy * 13 + py2 + 4)),
          anchor: anchor
        };
      });
      // 气泡
      var sorted = pts.map(function (p, i) { var q = project(p); q.i = i; return q; })
        .sort(function (a, b) { return a.depth - b.depth; });
      var bubbles = [], labelOps = [];
      sorted.forEach(function (q) {
        var p = pts[q.i];
        var r = radiusOf(p);
        var gi = groups.indexOf(p.group);
        var fill = p.important ? '#002960' : colors[(gi < 0 ? q.i : gi) % colors.length];
        var c = el('circle', { cx: q.x, cy: q.y, r: r, fill: fill, opacity: 0.84,
          stroke: '#FFFFFF', 'stroke-width': 1.2, 'data-i': q.i, tabindex: 0,
          role: 'img', 'aria-label': p.name });
        c.style.cursor = 'pointer';
        svg.appendChild(c);
        bubbles.push({ x: q.x, y: q.y, r: r });
        if (p.important) {
          labelOps.push({ cx: q.x, cy: q.y, r: r, text: p.name });
        }
      });
      // 轴标签和重要气泡标签最后画，白描边保证不被气泡遮住
      axes.forEach(function (ax) {
        if (!ax._lbl) return;
        var t = el('text', { x: ax._lbl.x, y: ax._lbl.y, fill: ax.c, 'font-size': 11,
          'text-anchor': ax._lbl.anchor, 'font-weight': 600, stroke: '#FFFFFF',
          'stroke-width': 3, 'stroke-linejoin': 'round', 'paint-order': 'stroke' });
        t.textContent = ax.label;
        svg.appendChild(t);
      });
      // 标签避让：右/左/上/下四个候选位，躲开气泡和已放标签，必要时补引线。
      var placed = [];
      function boxOf(c, w, h) {
        var x0 = c.anchor === 'start' ? c.x : (c.anchor === 'end' ? c.x - w : c.x - w / 2);
        return { x0: x0, y0: c.y - h + 2, x1: x0 + w, y1: c.y + 3 };
      }
      function hitBubble(b, c) {
        var nx = Math.max(b.x0, Math.min(c.x, b.x1));
        var ny = Math.max(b.y0, Math.min(c.y, b.y1));
        var dx = c.x - nx, dy = c.y - ny;
        return dx * dx + dy * dy < (c.r + 3.5) * (c.r + 3.5);
      }
      function hitBox(a, b) {
        return !(a.x1 < b.x0 - 2 || a.x0 > b.x1 + 2 || a.y1 < b.y0 - 2 || a.y0 > b.y1 + 2);
      }
      labelOps.forEach(function (l) {
        var w = textw(l.text), h = 13;
        // 先近后远：贴着气泡放不下时，逐级外移，用引线连回去。
        var dirs = [
          { dx: 1, dy: 0, a: 'start' }, { dx: -1, dy: 0, a: 'end' },
          { dx: 0, dy: -1, a: 'middle' }, { dx: 0, dy: 1, a: 'middle' },
          { dx: 1, dy: -1, a: 'start' }, { dx: -1, dy: -1, a: 'end' },
          { dx: 1, dy: 1, a: 'start' }, { dx: -1, dy: 1, a: 'end' }
        ];
        var best = null, bestScore = 1e9;
        [5, 20, 36, 52].forEach(function (gap, gi) {
          dirs.forEach(function (d) {
            var dist = l.r + gap, x, y;
            if (d.dx === 0) { x = l.cx; y = l.cy + d.dy * (dist + 6); }
            else if (d.dy === 0) { x = l.cx + d.dx * dist; y = l.cy + 4; }
            else { var k2 = dist / Math.SQRT2; x = l.cx + d.dx * k2; y = l.cy + d.dy * k2 + 4; }
            var c = { x: x, y: y, anchor: d.a };
            c.x = Math.max(8, Math.min(W - 8, c.x));
            c.y = Math.max(14, Math.min(H - 8, c.y));
            var bx = boxOf(c, w, h), score = gi * 0.45;
            bubbles.forEach(function (b) { if (b.x === l.cx && b.y === l.cy) return; if (hitBubble(bx, b)) score++; });
            placed.forEach(function (b2) { if (hitBox(bx, b2)) score += 2; });
            if (c.x < 10 || c.x > W - 10) score += 4;
            // 同等情况下优先右侧，其次左侧，读起来更顺。
            score += d.a === 'start' ? 0 : (d.a === 'end' ? 0.2 : 0.4);
            if (score < bestScore) { bestScore = score; best = { c: c, box: bx }; }
          });
        });
        placed.push(best.box);
        var c2 = best.c;
        if (bestScore > 0) {
          // 标签被挤开时补一根细引线：从气泡边缘引出，避免线压在球上。
          var tx = c2.anchor === 'start' ? c2.x - 2 : (c2.anchor === 'end' ? c2.x + 2 : c2.x);
          var ty = c2.y - 4;
          var dx = tx - l.cx, dy = ty - l.cy, len = Math.max(1, Math.sqrt(dx * dx + dy * dy));
          svg.appendChild(el('line', {
            x1: l.cx + dx / len * (l.r + 1.5), y1: l.cy + dy / len * (l.r + 1.5),
            x2: tx, y2: ty, stroke: '#AFC1D6', 'stroke-width': 0.8 }));
        }
        var t = el('text', { x: c2.x, y: c2.y, fill: '#15324F', 'font-size': 10.5,
          'font-weight': 600, 'text-anchor': c2.anchor, stroke: '#FFFFFF',
          'stroke-width': 2.5, 'stroke-linejoin': 'round', 'paint-order': 'stroke' });
        t.textContent = l.text;
        svg.appendChild(t);
      });
      // 气泡大小没有坐标轴可依，补一句图例说明面积的含义。
      var sLabel = (data.size || {}).label || '';
      if (sLabel) {
        svg.appendChild(el('circle', { cx: 18, cy: H - 16, r: 4, fill: '#00478E', opacity: 0.84,
          stroke: '#FFFFFF', 'stroke-width': 1 }));
        var st = el('text', { x: 28, y: H - 12, fill: '#6B7A89', 'font-size': 9.5 });
        st.textContent = '气泡大小：' + sLabel;
        svg.appendChild(st);
      }
    }
    fit();

    svg.addEventListener('pointerover', function (e) {
      var t = e.target;
      if (t.tagName !== 'circle' || t.getAttribute('data-i') === null) return;
      var p = pts[parseInt(t.getAttribute('data-i'), 10)];
      var html = '<div class="tt">' + esc(p.name) + '</div>' +
        '<div class="r"><span>' + esc((data.x || {}).label || 'X') + '</span><b>' + fmt(p.rawX) + '</b></div>' +
        '<div class="r"><span>' + esc((data.y || {}).label || 'Y') + '</span><b>' + fmt(p.rawY) + '</b></div>' +
        '<div class="r"><span>' + esc((data.z || {}).label || 'Z') + '</span><b>' + fmt(p.rawZ) + '</b></div>' +
        '<div class="r"><span>' + esc((data.size || {}).label || '规模') + '</span><b>' + fmt(p.size) + '</b></div>';
      var r = t.getBoundingClientRect();
      showTipAt(fig, r.left + r.width / 2, r.top, html);
    });
    svg.addEventListener('pointerout', function (e) {
      if (e.target.tagName === 'circle') hideTip(fig);
    });
    svg.addEventListener('pointerdown', function (e) {
      state.drag = { x: e.clientX, y: e.clientY, yaw: state.yaw, pitch: state.pitch };
      svg.setPointerCapture(e.pointerId);
      svg.style.cursor = 'grabbing';
    });
    svg.addEventListener('pointermove', function (e) {
      if (!state.drag) return;
      // 水平方向要和手势同向：向右拖，图形也向右转。
      state.yaw = state.drag.yaw - (e.clientX - state.drag.x) * 0.01;
      state.pitch = Math.max(-0.15, Math.min(1.25, state.drag.pitch + (e.clientY - state.drag.y) * 0.008));
      draw();
    });
    function endDrag(e) {
      if (!state.drag) return;
      state.drag = null;
      svg.style.cursor = 'grab';
      try { svg.releasePointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    }
    svg.addEventListener('pointerup', endDrag);
    svg.addEventListener('pointercancel', endDrag);
    svg.addEventListener('dblclick', function () {
      state.yaw = -0.58; state.pitch = 0.38; draw();
    });
    svg.addEventListener('keydown', function (e) {
      var step = 0.08, used = true;
      if (e.key === 'ArrowLeft') state.yaw += step;
      else if (e.key === 'ArrowRight') state.yaw -= step;
      else if (e.key === 'ArrowUp') state.pitch = Math.max(-0.15, state.pitch - step);
      else if (e.key === 'ArrowDown') state.pitch = Math.min(1.25, state.pitch + step);
      else used = false;
      if (used) { e.preventDefault(); draw(); }
    });
    svg.style.cursor = 'grab';
    draw();
  }

  /* ------------------------------------------------------------ 时序缩放 */
  function textw(s, size) {
    var w = 0, str = String(s || '');
    for (var i = 0; i < str.length; i++) {
      w += str.charCodeAt(i) > 255 ? size : size * 0.56;
    }
    return w;
  }
  function initZoom(fig, data) {
    var z = data.zoom, g = data.geom;
    var svg = fig && fig.querySelector('svg');
    var group = svg && svg.querySelector('.ck-zdyn');
    if (!z || !g || !group) return;
    var n = z.dates.length;
    if (n < 12) return;
    var view = { i0: 0, i1: n - 1, n: n };
    fig.__ckv = view;
    var defs = svg.querySelector('defs');
    if (!defs) { defs = mk('defs', {}); svg.insertBefore(defs, svg.firstChild); }
    var cid = 'ckz' + Math.floor(Math.random() * 1e9).toString(36);
    var cp = mk('clipPath', { id: cid });
    cp.appendChild(mk('rect', { x: g.left, y: g.top, width: g.width, height: g.height }));
    defs.appendChild(cp);
    var clipUrl = 'url(#' + cid + ')';
    var ys = z.yearSpan || 0;
    var H = svg.viewBox.baseVal.height || 440;
    var drag = null;
    var hint = document.createElement('div');
    hint.className = 'ck-zhint';
    hint.textContent = '滚轮或双指缩放 · 拖动平移 · 双击复位';
    var canvas = group.parentNode && group.parentNode.parentNode;
    if (canvas && canvas.parentNode) canvas.parentNode.insertBefore(hint, canvas);

    function xAt(i) { return g.left + g.width * (i - view.i0) / Math.max(1e-9, view.i1 - view.i0); }
    function yOf(s, v) {
      var lo = s.axis === 'right' ? g.rightMin : g.leftMin;
      var hi = s.axis === 'right' ? g.rightMax : g.leftMax;
      if (lo === undefined || lo === null) { lo = g.ymin; hi = g.ymax; }
      return g.top + g.height * (hi - v) / ((hi - lo) || 1);
    }
    function clamp(v) {
      var cnt = v.i1 - v.i0;
      if (cnt >= n - 1) { v.i0 = 0; v.i1 = n - 1; return; }
      if (cnt < 8) {
        var mid = (v.i0 + v.i1) / 2;
        v.i0 = mid - 4; v.i1 = mid + 4;
      }
      if (v.i0 < 0) { v.i1 -= v.i0; v.i0 = 0; }
      if (v.i1 > n - 1) { v.i0 -= (v.i1 - (n - 1)); v.i1 = n - 1; }
      if (v.i0 < 0) v.i0 = 0;
    }
    function render() {
      while (group.firstChild) group.removeChild(group.firstChild);
      (z.bands || []).forEach(function (b) {
        var x0 = Math.max(g.left, xAt(b.i0)), x1 = Math.min(g.left + g.width, xAt(b.i1));
        if (x1 <= x0) return;
        group.appendChild(mk('rect', { x: x0, y: g.top, width: Math.max(2, x1 - x0),
          height: g.height, fill: b.fill }));
        if (x1 - x0 > 46) {
          var cx = (x0 + x1) / 2, cy = g.top + (b.slot ? 34 : 15);
          var tw = textw(b.label, 9.5) + 10;
          group.appendChild(mk('rect', { x: cx - tw / 2, y: cy - 10, width: tw, height: 16,
            fill: '#FFFFFF', rx: 2, stroke: '#DDE1E6', 'stroke-width': 0.5, opacity: 0.88 }));
          var bt = mk('text', { x: cx, y: cy + 2, 'font-size': 9.5, fill: b.color,
            'font-weight': 600, 'text-anchor': 'middle' });
          bt.textContent = b.label;
          group.appendChild(bt);
        }
      });
      var inner = mk('g', { 'clip-path': clipUrl });
      z.series.forEach(function (s) {
        var d = '', started = false;
        var from = Math.max(0, Math.floor(view.i0) - 1);
        var to = Math.min(n - 1, Math.ceil(view.i1) + 1);
        for (var i = from; i <= to; i++) {
          var v = s.values[i];
          if (v === null || v === undefined || !isFinite(v)) { started = false; continue; }
          d += (started ? ' L' : ' M') + xAt(i).toFixed(1) + ',' + yOf(s, v).toFixed(1);
          started = true;
        }
        if (!d) return;
        var attrs = { d: d.trim(), fill: 'none', stroke: s.color,
          'stroke-width': s.width || 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' };
        if (s.dash) attrs['stroke-dasharray'] = s.dash;
        inner.appendChild(mk('path', attrs));
      });
      group.appendChild(inner);
      (z.inflections || []).forEach(function (i) {
        if (i < view.i0 - 1 || i > view.i1 + 1) return;
        z.series.forEach(function (s) {
          var v = s.values[i];
          if (v === null || v === undefined || !isFinite(v)) return;
          group.appendChild(mk('circle', { cx: xAt(i), cy: yOf(s, v), r: 3, fill: s.color,
            stroke: '#FFFFFF', 'stroke-width': 1 }));
        });
      });
      var ends = [];
      z.series.forEach(function (s) {
        if (!s.endLabel) return;
        var idx = Math.min(n - 1, Math.round(view.i1));
        var v = s.values[idx];
        if (v === null || v === undefined || !isFinite(v)) return;
        ends.push({ y: yOf(s, v), text: (s.prefix || '') + fmt(v) + (s.suffix || ''),
          color: s.color });
      });
      ends.sort(function (a, b) { return a.y - b.y; });
      var gap = z.endGap || 20;
      for (var k = 1; k < ends.length; k++) {
        if (ends[k].y - ends[k - 1].y < gap) ends[k].y = ends[k - 1].y + gap;
      }
      if (ends.length) {
        var bot = g.top + g.height - 6, tpx = g.top + 6;
        var over = ends[ends.length - 1].y - bot;
        if (over > 0) ends.forEach(function (e) { e.y -= over; });
        var under = tpx - ends[0].y;
        if (under > 0) ends.forEach(function (e) { e.y += under; });
      }
      ends.forEach(function (e) {
        var w = z.endWidth || Math.max(66, textw(e.text, 10) + 14);
        var x = z.endX !== undefined ? z.endX : g.left + g.width + 6;
        x = Math.min(x, (z.endLimit || 876) - w);
        group.appendChild(mk('rect', { x: x, y: e.y - 9, width: w, height: 18,
          fill: '#FFFFFF', rx: 1, stroke: '#DDE1E6', 'stroke-width': 0.6 }));
        var t = mk('text', { x: x + 6, y: e.y + 4, 'font-size': 10, fill: e.color,
          'font-weight': 600 });
        t.textContent = e.text;
        group.appendChild(t);
      });
      [0, 0.25, 0.5, 0.75, 1].forEach(function (t) {
        var i = Math.round(view.i0 + (view.i1 - view.i0) * t);
        if (i < view.i0 - 0.5 || i > view.i1 + 0.5) return;
        var tx = mk('text', { x: xAt(i), y: H - 19, 'font-size': 10, fill: '#6B7A89',
          'text-anchor': 'middle' });
        tx.textContent = dateLabel(z.dates[Math.max(0, Math.min(n - 1, i))], ys);
        group.appendChild(tx);
      });
    }

    // 触屏：双指缩放；单指横滑交给 .ck-canvas 原生滚动（触摸指针不参与拖动平移）。
    bindPinch(svg, { fig: fig, x0: g.left, w: g.width, view: view, clamp: clamp, render: render,
      min: 8, max: n - 1 });

    svg.addEventListener('pointerdown', function (e) {
      if (e.pointerType === 'touch' || fig.__ckpinch) return;
      drag = { x: e.clientX, i0: view.i0, i1: view.i1 };
      fig.__ckpan = true;
      try { svg.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    });
    svg.addEventListener('pointermove', function (e) {
      if (!drag || fig.__ckpinch) return;
      var step = g.width / Math.max(1, drag.i1 - drag.i0);
      var shift = (e.clientX - drag.x) / step;
      view.i0 = drag.i0 - shift;
      view.i1 = drag.i1 - shift;
      clamp(view);
      render();
      hideTip(fig);
    });
    function endDrag(e) {
      if (!drag) return;
      drag = null;
      fig.__ckpan = false;
      try { svg.releasePointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    }
    svg.addEventListener('pointerup', endDrag);
    svg.addEventListener('pointercancel', endDrag);
    svg.addEventListener('wheel', function (e) {
      var p = svgPoint(svg, e);
      if (p.x < g.left || p.x > g.left + g.width) return;
      e.preventDefault();
      var t = Math.max(0, Math.min(1, (p.x - g.left) / g.width));
      var cnt = view.i1 - view.i0;
      var anchor = view.i0 + t * cnt;
      var next = Math.max(8, Math.min(n - 1, cnt * (e.deltaY > 0 ? 1.2 : 1 / 1.2)));
      view.i0 = anchor - t * next;
      view.i1 = view.i0 + next;
      clamp(view);
      render();
    }, { passive: false });
    svg.addEventListener('dblclick', function () {
      view.i0 = 0; view.i1 = n - 1; render();
    });
    svg.addEventListener('keydown', function (e) {
      var step = Math.max(1, (view.i1 - view.i0) * 0.12), used = true;
      if (e.key === 'ArrowLeft') { view.i0 -= step; view.i1 -= step; }
      else if (e.key === 'ArrowRight') { view.i0 += step; view.i1 += step; }
      else if (e.key === '+' || e.key === '=') {
        var c1 = (view.i1 - view.i0) / 1.2, m1 = (view.i0 + view.i1) / 2;
        view.i0 = m1 - c1 / 2; view.i1 = m1 + c1 / 2;
      } else if (e.key === '-' || e.key === '_') {
        var c2 = Math.min(n - 1, (view.i1 - view.i0) * 1.2), m2 = (view.i0 + view.i1) / 2;
        view.i0 = m2 - c2 / 2; view.i1 = m2 + c2 / 2;
      } else used = false;
      if (used) { e.preventDefault(); clamp(view); render(); }
    });
    svg.setAttribute('tabindex', '0');
    svg.style.touchAction = 'pan-x pan-y';
    render();
  }

  /* ------------------------------------------------------------ 图形悬停读数 */
  function initEls(fig, data) {
    if (!data || !data.els) return;
    var els = qsa(fig, '.ck-el');
    if (!els.length) return;
    function clear() {
      els.forEach(function (o) { o.style.opacity = ''; o.classList.remove('ck-on'); });
    }
    els.forEach(function (el) {
      var k = parseInt(el.getAttribute('data-el'), 10);
      function show() {
        var d = data.els[k];
        if (!d) return;
        els.forEach(function (o) {
          if (o.getAttribute('data-el') === String(k)) o.classList.add('ck-on');
          else o.style.opacity = 0.5;
        });
        var html = '<div class="tt">' + esc(d.t || '') + '</div>';
        (d.rows || []).forEach(function (r) {
          html += '<div class="r"><span>' + esc(r[0]) + '</span><b>' + esc(r[1]) + '</b></div>';
        });
        showTipEl(fig, el, html);
      }
      el.addEventListener('pointerenter', show);
      el.addEventListener('focus', show);
      el.addEventListener('pointerleave', function (e) {
        if (e.pointerType === 'touch') return;
        clear(); hideTip(fig);
      });
      el.addEventListener('blur', function () { clear(); hideTip(fig); });
    });
  }

  /* ------------------------------------------------------------ 传导链 */
  function initFlow(fig) {
    var steps = qsa(fig, '.ckflow-step');
    var panel = fig.querySelector('.ckflow-panel');
    if (!steps.length || !panel) return;
    var head = panel.querySelector('.ckflow-panel-h');
    var body = panel.querySelector('.ckflow-panel-b');
    steps.forEach(function (step) {
      var btn = step.querySelector('.ckflow-hd');
      if (!btn) return;
      btn.addEventListener('click', function () {
        steps.forEach(function (o) { o.classList.remove('on'); });
        step.classList.add('on');
        qsa(fig, '.ckflow-hd').forEach(function (o) {
          o.setAttribute('aria-expanded', o === btn ? 'true' : 'false');
        });
        if (head) head.textContent = btn.getAttribute('data-num') + '　' + btn.getAttribute('data-title');
        if (body) body.textContent = btn.getAttribute('data-detail');
      });
    });
  }

  /* ------------------------------------------------------------ 弹窗 */
  // 卡片挂在被点的元素上方；上方放不下就翻到下方，再按容器边界收进来。
  function openPop(fig, anchor, html) {
    var pop = fig.querySelector('.ck-pop');
    if (!pop) return;
    var body = pop.querySelector('.ck-pop-body');
    if (body) body.innerHTML = html;
    pop.hidden = false;
    var wrap = fig.querySelector('.ck-figwrap') || fig;
    var wr = wrap.getBoundingClientRect();
    var ar = anchor.getBoundingClientRect();
    var pw = pop.offsetWidth, ph = pop.offsetHeight;
    var MX = 8, MY = 8;
    var left = ar.left - wr.left + ar.width / 2 - pw / 2;
    var top = ar.top - wr.top - ph - 8;
    if (top < MY) top = ar.bottom - wr.top + 8;
    left = Math.max(MX, Math.min(left, wr.width - pw - MX));
    top = Math.max(MY, Math.min(top, wr.height - ph - MY));
    pop.style.left = left + 'px';
    pop.style.top = top + 'px';
    var x = pop.querySelector('.ck-pop-x');
    if (x && !x.getAttribute('data-bound')) {
      x.setAttribute('data-bound', '1');
      x.addEventListener('click', function () { pop.hidden = true; });
    }
  }
  function popHtml(title, pairs) {
    var h = '<h4>' + esc(title) + '</h4>';
    pairs.forEach(function (p) {
      if (!p[1]) return;
      h += '<div class="k">' + esc(p[0]) + '</div><p>' + esc(p[1]) + '</p>';
    });
    return h;
  }

  /* ------------------------------------------------------------ 地理图 */
  function initGeo(fig, data) {
    qsa(fig, '.ck-geo').forEach(function (el) {
      var p = data.points[parseInt(el.getAttribute('data-i'), 10)];
      if (!p) return;
      function show() {
        var html = '<div class="tt">' + esc(p.name) + '</div>';
        if (p.detail) html += '<p class="geo">' + esc(p.detail) + '</p>';
        if (p.lon !== undefined && p.lon !== null) {
          html += '<div class="r"><span>经纬度</span><b>' + fmt(p.lon) + ', ' + fmt(p.lat) +
            '</b></div>';
        }
        showTipEl(fig, el, html);
      }
      el.addEventListener('pointerenter', show);
      el.addEventListener('pointerleave', function (e) {
        if (e.pointerType === 'touch') return;
        hideTip(fig);
      });
      el.addEventListener('focus', show);
      el.addEventListener('blur', function () { hideTip(fig); });
    });
  }

  /* ------------------------------------------------------------ 关系图 */
  function initRelation(fig, data) {
    var nodes = {};
    (data.nodes || []).forEach(function (n) { nodes[n.id] = n; });
    var edges = data.edges || [];
    function highlight(id) {
      qsa(fig, '.ck-edge').forEach(function (el, k) {
        var e = edges[k];
        var on = e && (e.source === id || e.target === id);
        el.style.opacity = on ? 1 : 0.12;
      });
      qsa(fig, '.ck-node').forEach(function (el) {
        var nid = el.getAttribute('data-node');
        var on = nid === id || edges.some(function (e) {
          return (e.source === id && e.target === nid) || (e.target === id && e.source === nid);
        });
        el.style.opacity = on ? 1 : 0.22;
      });
    }
    function clear() {
      qsa(fig, '.ck-edge').forEach(function (el) { el.style.opacity = 1; });
      qsa(fig, '.ck-node').forEach(function (el) { el.style.opacity = 1; });
    }
    qsa(fig, '.ck-node').forEach(function (el) {
      var n = nodes[el.getAttribute('data-node')];
      if (!n) return;
      el.addEventListener('pointerenter', function () { highlight(n.id); });
      el.addEventListener('pointerleave', clear);
      el.addEventListener('focus', function () { highlight(n.id); });
      el.addEventListener('blur', clear);
      el.addEventListener('click', function () {
        var rel = edges.filter(function (e) { return e.source === n.id || e.target === n.id; })
          .map(function (e) {
            var other = e.source === n.id ? e.target : e.source;
            var target = nodes[other] ? nodes[other].name : other;
            return (e.label || '关联') + '：' + target;
          }).join('；');
        openPop(fig, el, popHtml(n.name, [['角色', n.role], ['关系', rel]]));
      });
      el.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); el.click(); }
      });
    });
    qsa(fig, '.ck-edge-hit').forEach(function (el) {
      var k = parseInt(el.getAttribute('data-edge'), 10);
      var e = edges[k];
      if (!e) return;
      el.addEventListener('click', function () {
        var a = nodes[e.source] ? nodes[e.source].name : e.source;
        var b = nodes[e.target] ? nodes[e.target].name : e.target;
        openPop(fig, el, popHtml(a + ' → ' + b, [['关系', e.label], ['说明', e.detail]]));
      });
    });
  }

  /* ------------------------------------------------------------ 初始化 */
  function initFigure(fig) {
    if (fig.getAttribute('data-ck-init') === '1') return;
    fig.setAttribute('data-ck-init', '1');
    var kind = fig.getAttribute('data-kind');
    var data = parseData(fig);
    // 窄屏横向滚动图容器时，卡片还钉在屏上就错位了，滚一下直接收掉。
    var cv = fig.querySelector('.ck-canvas') || fig.querySelector('.fig-canvas');
    if (cv) cv.addEventListener('scroll', function () { hideTip(fig); }, { passive: true });
    if (kind === 'kline') initKline(fig);
    else if (kind === 'timeseries') { initTS(fig); if (data) initZoom(fig, data); }
    else if (kind === 'dual') { initDual(fig); if (data) initZoom(fig, data); }
    else if (kind === 'yieldcurve') initYield(fig);
    else if (kind === 'valuation') { initVal(fig); if (data) initZoom(fig, data); }
    else if (kind === 'bubble') {
      if (data && data.dims === 3) init3D(fig, data);
      else if (data) initBubble(fig, data);
    } else if (kind === 'bar' || kind === 'grouped_bar' || kind === 'stacked_bar' ||
               kind === 'pie' || kind === 'waterfall') {
      if (data) initEls(fig, data);
    } else if (kind === 'chain') initFlow(fig);
    else if (kind === 'geomap') { if (data) initGeo(fig, data); }
    else if (kind === 'relation') { if (data) initRelation(fig, data); }
  }

  function initAll() {
    qsa(document, '.fig.ck-fig').forEach(initFigure);
  }
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      qsa(document, '.fig .ck-pop').forEach(function (p) { p.hidden = true; });
    }
  });
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAll);
  } else {
    initAll();
  }
})();
