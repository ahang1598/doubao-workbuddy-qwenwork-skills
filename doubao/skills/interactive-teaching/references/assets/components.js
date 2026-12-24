/* 白板互动教学设计系统 · 组件脚本。由 scripts/inline.py 拼进页面，放在 canvas.js 之后。
 * fit：图形布局；handle：拖动点；toggles：互斥切换；stepper：按步推进；panel：讲解面板；choice：选择题；playback：播放控制；dpad：方向组；
 * toolbar：对象工具条；zoomable：实验区放大；resetButton：重置；pin、svgText、reading：图上文字；coverable：读数先遮后揭；
 * onSegment、onCircle、onCurve、snap：拖动约束；drawRay：作图拖线；compare：两种状态对比；reader：课文阅读（句子、热点、讲解共用 id）；speak、speakButton、voiceFor：本地语音发音；
 * svgEl、tickText：器材公用工具。
 * 组件只改 DOM 和自己的状态，教学量都由页面的 model(state) 算出。各组件自己登记重置动作，翻页笔由 stepper、panel 和 playback 自己接。 */

// 重置登记：组件创建时登记自己的复位动作。resetButton(btn, fn) 点击时复位全部组件、把滑块拨回 HTML 里写的 value，再调用 fn，
// 页面在 fn 里把 state 恢复成参数表默认值并重绘。
var RESETS = [];
function onReset(fn) { RESETS.push(fn); }
function resetButton(btn, fn) {
  btn.classList.add('bd-reset');
  btn.innerHTML = icon('reset') + '<span>重置</span>';
  btn.addEventListener('click', function () {
    RESETS.forEach(function (f) { f(); });
    [].forEach.call(document.querySelectorAll('input[type=range]'), function (i) { i.value = i.defaultValue; });
    if (fn) fn();
  });
}

// 翻页笔与键盘：PageDown、→ 下一步（讲解收起时先打开），PageUp、← 上一步，Esc 收起，空格播放 / 暂停。
// 接最近打开的讲解（或按步推进 stepper）和第一个播放控制；焦点在滑块或输入框里时不拦截。页面自己用方向键或空格（移动拼块、选格子）时，
// 在处理函数里调 e.preventDefault()，翻页笔就跳过这一次按键。
var PEN = { panel: null, player: null, bound: false };
function bindPen() {
  if (PEN.bound) return;
  PEN.bound = true;
  keys({
    next: function () { var p = PEN.panel; if (p) p.step() < 0 ? p.open() : p.go(p.step() + 1); },
    prev: function () { var p = PEN.panel; if (p && p.step() > 0) p.go(p.step() - 1); },
    space: function () { if (PEN.player) PEN.player.toggle(); },
    escape: function () { if (PEN.panel) PEN.panel.close(); },
  });
}

// 图形布局：把模型坐标里的图形主体 bounds = [x0, y0, x1, y1] 放进实验区的可用区域，四周留 pad（默认 96）放标签和刻度。
// 可用区域已扣掉实验区右上角的读数和打开的侧停讲解；svg 的 viewBox 设成实验区的设计尺寸，文字字号不随图形缩放。
// opts.yUp 默认 true（数学坐标，y 向上）；opts.pad 改留白；opts.area 只用可用区域的一部分，如 { x: 0, w: 0.5 } 是左半边（双视图）。
// 返回 { unit, X(x), Y(y), view, area, W, H }：X、Y 把模型坐标换成 viewBox 坐标；view 是可用区域实际覆盖的模型范围，
// 坐标系用它把 16:9 多出的宽度延长横轴。每次 draw() 开头调用。
function fit(svg, bounds, opts) {
  opts = opts || {};
  var stage = svg.closest('.bd-stage') || svg.parentElement;
  var W = stage.offsetWidth, H = stage.offsetHeight, pad = opts.pad == null ? 96 : opts.pad, yUp = opts.yUp !== false;
  var sr = stage.getBoundingClientRect(), s = sr.width / W || 1;
  var a = { x: 0, y: 0, w: W, h: H };
  var read = stage.querySelector(':scope > .bd-readings');
  if (read && read.offsetHeight) { var rb = (read.getBoundingClientRect().bottom - sr.top) / s; a.y = rb; a.h = H - rb; }
  var side = document.querySelector('.bd-mask-side:not([hidden])');
  if (side) { var sl = (side.getBoundingClientRect().left - sr.left) / s; if (sl > 0 && sl < W) a.w = sl; }
  if (opts.area) {
    var f = opts.area, ax = a.x + (f.x || 0) * a.w, aw = (f.w == null ? 1 : f.w) * a.w;
    a = { x: ax, y: a.y, w: aw, h: a.h };
  }
  var bw = bounds[2] - bounds[0], bh = bounds[3] - bounds[1];
  var unit = Math.max(1e-6, Math.min((a.w - 2 * pad) / bw, (a.h - 2 * pad) / bh));
  var cx = (bounds[0] + bounds[2]) / 2, cy = (bounds[1] + bounds[3]) / 2, mx = a.x + a.w / 2, my = a.y + a.h / 2;
  var X = function (x) { return mx + (x - cx) * unit; };
  var Y = function (y) { return yUp ? my - (y - cy) * unit : my + (y - cy) * unit; };
  var hx = (a.w / 2 - pad) / unit, hy = (a.h / 2 - pad) / unit;
  svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
  return { unit: unit, X: X, Y: Y, view: [cx - hx, cy - hy, cx + hx, cy + hy], area: a, W: W, H: H };
}

// 把指针位置换算成 svg 的 viewBox 坐标。整页 transform 缩放和 viewBox 缩放都在 getScreenCTM 里，所以任何视口下都准确。
function svgPoint(svg, evt) {
  var p = svg.createSVGPoint();
  p.x = evt.clientX;
  p.y = evt.clientY;
  return p.matrixTransform(svg.getScreenCTM().inverse());
}

// 拖动点：handle(svg, cls, onMove, onTap, opts) 在 svg 末尾生成光圈 + 实心点 + 触摸区，返回 { at(x, y), track(p0, p1), label(text), constrain(…), el }。
// cls 是色名 subject / observe / compare / alert / cat-1…cat-6。onMove(x, y) 收到 viewBox 坐标，页面夹紧后改 state 并重绘；
// onTap(el) 可选，点一下没拖时调用，用来弹出对象工具条或切换状态。图形画在 svg 的第一个 <g> 里，重绘只清空它，拖动点留在末尾不丢事件。
// opts.axis：'x' / 'y' / 'xy'，在点两侧画方向箭头，告诉老师往哪拖。opts.ring：拖动点套在器材上时用空心圈，不盖住器材。track(p0, p1) 在点下面画一条虚线轨道，标出能拖的范围。
// 只能点不能拖的对象（开关、门、盖子）onMove 传 null，opts.label 写动作（「闭合开关」），点下方出现按钮式标签；label(text, dx, dy) 随状态改字、挪位置。
// opts.constrain(x, y) → [x, y]：拖动时先把指针位置换成允许的位置（线段、圆、曲线上，吸附格点），再交给 onMove。约束常依赖每次重绘的 L，
// 所以也可以在 draw() 里调 constrain(f1, f2, …) 重设，几个按顺序套用。现成的约束 onSegment、onCircle、onCurve、snap 紧接在 handle 后面。
// 打开页面时所有拖动点的光圈一起呼吸，任意一个被按下后全部停下。
function handle(svg, cls, onMove, onTap, opts) {
  opts = opts || {};
  var g = makeHandle(svg, cls, opts), rules = opts.constrain ? [opts.constrain] : [];
  drag(svg, g, onMove && function (x, y) {
    var p = [x, y];
    rules.forEach(function (r) { p = r(p[0], p[1]); });
    onMove(p[0], p[1]);
  }, function (moved) { if (!moved && onTap) onTap(g); });
  var track = null, chip = g.querySelector('.bd-handle-chip');
  var h = {
    el: g,
    constrain: function () { rules = [].slice.call(arguments); },
    at: function (x, y) { moveHandle(g, x, y); },
    track: function (p0, p1) {
      if (!track) {
        track = svgEl(svg, 'line', {}, 'bd-handle-track');
        track.style.setProperty('--handle-line', 'var(--' + cls + '-line)');
        svg.insertBefore(track, svg.querySelector('.bd-handle'));
      }
      ['x1', 'y1', 'x2', 'y2'].forEach(function (k, i) { track.setAttribute(k, (i < 2 ? p0 : p1)[i % 2]); });
    },
    label: function (text, dx, dy) {   // dx、dy 可选：标签中心相对点的位置，默认在点下方 64
      if (!chip) return;
      if (dy != null) chip.setAttribute('transform', 'translate(' + (dx || 0) + ',' + dy + ')');
      var t = chip.querySelector('text'), r = chip.querySelector('rect');
      t.textContent = text;
      var w = textWidth(t, 28 * text.length) + 40;
      r.setAttribute('x', -w / 2); r.setAttribute('width', w);
    },
  };
  if (opts.label) h.label(opts.label);
  return h;
}

// 约束拖动：handle(svg, cls, onMove, null, { constrain }) 或在 draw() 里 P.constrain(…)。
// 都收、发 viewBox 坐标，无副作用（借 Mafs constrain、euclid.js project 的写法）。几个约束按顺序套用：P.constrain(onSegment(a, b), snap(L, 1))。
// 投影到线段 p0–p1 上，夹在两端之间
function onSegment(p0, p1) {
  return function (x, y) {
    var dx = p1[0] - p0[0], dy = p1[1] - p0[1], l2 = dx * dx + dy * dy, t = l2 ? ((x - p0[0]) * dx + (y - p0[1]) * dy) / l2 : 0;
    t = Math.max(0, Math.min(1, t));
    return [p0[0] + t * dx, p0[1] + t * dy];
  };
}
// 投影到圆心 c、半径 r（viewBox 坐标）的圆上
function onCircle(c, r) {
  return function (x, y) {
    var a = Math.atan2(y - c[1], x - c[0]);
    return [c[0] + r * Math.cos(a), c[1] + r * Math.sin(a)];
  };
}
// 沿 y = f(x) 拖：取指针的横坐标，夹在模型范围 range = [x0, x1] 内，step 给出时吸附，纵坐标由 f 算出
function onCurve(L, f, range, step) {
  return function (x) {
    var u = Math.max(range[0], Math.min(range[1], (x - L.X(0)) / (L.X(1) - L.X(0))));
    if (step) u = Math.max(range[0], Math.min(range[1], Math.round(u / step) * step));
    return [L.X(u), L.Y(f(u))];
  };
}
// 吸附到模型坐标的格点，step 是数或 [横, 纵]
function snap(L, step) {
  var s = [].concat(step), sx = s[0], sy = s[1] || s[0];
  return function (x, y) {
    var u = (x - L.X(0)) / (L.X(1) - L.X(0)), v = (y - L.Y(0)) / (L.Y(1) - L.Y(0));
    return [L.X(Math.round(u / sx) * sx), L.Y(Math.round(v / sy) * sy)];
  };
}

function makeHandle(parent, cls, opts) {
  var NS = 'http://www.w3.org/2000/svg';
  var g = document.createElementNS(NS, 'g');
  g.setAttribute('class', 'bd-handle bd-handle-idle');
  g.style.setProperty('--handle-line', 'var(--' + cls + '-line)');
  // opts.ring：点套在器材上（滑片、开关手柄），只画空心虚线圈，器材本身留在圈里看得见
  (opts.ring ? [['circle', 'bd-handle-ring', 36]] : [['circle', 'bd-handle-halo bd-halo-' + cls, 28], ['circle', 'bd-dot-' + cls, 12]]).forEach(function (d) {
    var c = document.createElementNS(NS, d[0]);
    c.setAttribute('class', d[1]);
    c.setAttribute('r', d[2]);
    g.appendChild(c);
  });
  // 方向箭头：点两侧的三角，底边离点中心 48
  var dirs = { x: [[1, 0], [-1, 0]], y: [[0, 1], [0, -1]], xy: [[1, 0], [-1, 0], [0, 1], [0, -1]] }[opts.axis] || [];
  dirs.forEach(function (d) {
    var c = [d[0] * (opts.ring ? 52 : 48), d[1] * (opts.ring ? 52 : 48)], n = [-d[1], d[0]];
    var pts = [[c[0] + d[0] * 16, c[1] + d[1] * 16], [c[0] + n[0] * 14, c[1] + n[1] * 14], [c[0] - n[0] * 14, c[1] - n[1] * 14]];
    var a = document.createElementNS(NS, 'path');
    a.setAttribute('d', 'M ' + pts.map(function (q) { return q.join(' '); }).join(' L ') + ' Z');
    a.setAttribute('class', 'bd-dot-' + cls + ' bd-handle-arrow');
    g.appendChild(a);
  });
  // 按钮式标签：在点下方 64 处，点它和点圆点一样
  if (opts.label) {
    var chip = document.createElementNS(NS, 'g');
    chip.setAttribute('class', 'bd-handle-chip');
    chip.setAttribute('transform', 'translate(0,64)');
    var r = document.createElementNS(NS, 'rect'), t = document.createElementNS(NS, 'text');
    r.setAttribute('y', -24); r.setAttribute('height', 48); r.setAttribute('rx', 8);
    t.setAttribute('y', 10); t.setAttribute('text-anchor', 'middle');
    chip.appendChild(r); chip.appendChild(t);
    g.appendChild(chip);
  }
  var hit = document.createElementNS(NS, 'circle');
  hit.setAttribute('class', 'bd-handle-hit');
  hit.setAttribute('r', opts.ring ? 44 : 32);
  g.appendChild(hit);
  g.addEventListener('pointerdown', function () {
    document.querySelectorAll('.bd-handle-idle').forEach(function (h) { h.classList.remove('bd-handle-idle'); });
  });
  parent.appendChild(g);
  return g;
}
function moveHandle(g, x, y) {
  g.setAttribute('transform', 'translate(' + x + ',' + y + ')');
}

// 拖动：onMove(x, y) 收到 viewBox 坐标，由页面夹紧到允许范围后更新 state 并重绘。
// onEnd(moved) 可选：moved 为 false 表示只是点了一下没有拖，页面用它弹出对象工具条。
function drag(svg, handle, onMove, onEnd) {
  var start = null, moved = false;
  function move(e) {
    var p = svgPoint(svg, e);
    if (start && Math.abs(p.x - start.x) + Math.abs(p.y - start.y) > 6) moved = true;
    if (moved && onMove) onMove(p.x, p.y);
    e.preventDefault();
  }
  function up(e) {
    handle.classList.remove('bd-dragging');
    handle.removeEventListener('pointermove', move);
    handle.removeEventListener('pointerup', up);
    handle.removeEventListener('pointercancel', up);
    if (handle.hasPointerCapture && handle.hasPointerCapture(e.pointerId)) handle.releasePointerCapture(e.pointerId);
    if (onEnd) onEnd(moved);
  }
  handle.addEventListener('pointerdown', function (e) {
    start = svgPoint(svg, e);
    moved = false;
    handle.classList.add('bd-dragging');
    if (handle.setPointerCapture) handle.setPointerCapture(e.pointerId);
    handle.addEventListener('pointermove', move);
    handle.addEventListener('pointerup', up);
    handle.addEventListener('pointercancel', up);
    e.preventDefault();
  });
}

// 作图拖线：学生按下、拖动、松手，在图上画一条射线（法线、反射光线、折射光线），组件换算出它与法线的夹角，页面据此判对错。
// drawRay(svg, { onMove(r), onDone(r), snap }) 在 svg 里铺一层触摸区（在拖动点下面），返回 { at(from, normal), on(flag) }：
//   at(from, normal) 每次 draw() 里调：from 是入射点（viewBox 坐标），normal 是法线方向的单位向量，指向入射光一侧；
//   on(flag) 打开或关掉作图（实验模式关掉，触摸区不挡别的操作）。
// 吸附：按下或松手的位置离入射点不到 40 时吸到入射点，射线一律从入射点向外；方向与法线相差不到 snap 度（默认 4）时吸到法线上。
// r = { from, to（viewBox 坐标）, angle（与法线的夹角，度，0…180，取整）, side（在法线哪一侧：1 / −1，在法线上为 0）, onPoint（是否从入射点出发） }。
// 拖动中调 onMove(r)；松手调 onDone(r)，线短于 60 时 onDone(null)。线由页面存进 state、在 draw() 里用 ray() 画，组件只管手势和换算。
function drawRay(svg, opts) {
  var from = [0, 0], normal = [0, -1], start = null, snap = opts.snap == null ? 4 : opts.snap;
  var hit = svgEl(svg, 'rect', { x: -1e4, y: -1e4, width: 3e4, height: 3e4, style: 'fill: none; pointer-events: all; cursor: crosshair; touch-action: none' });
  svg.insertBefore(hit, svg.querySelector('.bd-handle'));
  function measure(p) {
    var a = [start.x, start.y], b = [p.x, p.y], o = a, e = b;
    function near(q) { return Math.hypot(q[0] - from[0], q[1] - from[1]) < 40; }
    if (near(a)) o = from; else if (near(b)) { o = from; e = a; }
    var dx = e[0] - o[0], dy = e[1] - o[1], len = Math.hypot(dx, dy) || 1;
    var ang = Math.acos(Math.max(-1, Math.min(1, (dx * normal[0] + dy * normal[1]) / len))) * 180 / Math.PI;
    if (ang < snap) { e = [o[0] + normal[0] * len, o[1] + normal[1] * len]; ang = 0; }
    var cr = normal[0] * dy - normal[1] * dx;
    return { from: o, to: e, angle: Math.round(ang), side: Math.round(ang) === 0 || Math.round(ang) === 180 ? 0 : cr > 0 ? 1 : -1, onPoint: o === from };
  }
  hit.addEventListener('pointerdown', function (e) {
    e.stopPropagation();   // 不让 zoomable 当成平移
    e.preventDefault();
    start = svgPoint(svg, e);
    try { hit.setPointerCapture(e.pointerId); } catch (err) { /* 合成事件没有真实指针 */ }
  });
  hit.addEventListener('pointermove', function (e) {
    if (start && opts.onMove) opts.onMove(measure(svgPoint(svg, e)));
  });
  function up(e) {
    if (!start) return;
    var r = measure(svgPoint(svg, e));
    start = null;
    if (opts.onDone) opts.onDone(Math.hypot(r.to[0] - r.from[0], r.to[1] - r.from[1]) >= 60 ? r : null);
  }
  hit.addEventListener('pointerup', up);
  hit.addEventListener('pointercancel', up);
  return {
    at: function (f, n) { from = f; normal = n; },
    on: function (flag) { hit.style.display = flag ? '' : 'none'; },
  };
}

// 互斥切换：seg 是 .bd-seg，按钮带 aria-checked。select(i) 更新按钮状态并调用 onChange(i)。
// 场景切换、实物 / 光路模式、遮挡开关都用它；每个场景的参数由页面的 state 保存。
function toggles(seg, onChange) {
  var buttons = [].slice.call(seg.querySelectorAll('button'));
  function select(i) {
    buttons.forEach(function (b, k) { b.setAttribute('aria-checked', k === i ? 'true' : 'false'); });
    onChange(i);
  }
  buttons.forEach(function (b, i) { b.addEventListener('click', function () { select(i); }); });
  onReset(function () { buttons.forEach(function (b, k) { b.setAttribute('aria-checked', k === 0 ? 'true' : 'false'); }); });
  return select;
}

// 讲解分步：root 是 .bd-mask（侧停加 bd-mask-side），里面有 .bd-panel、.bd-panel-progress、.bd-panel-body、.bd-panel-foot。
// items = [{ title, html }]，html 里可用 tex()。opener 是「讲解」按钮，open / close 同步它的 aria-pressed。
// onStep(i) 在每次切步时调用，页面用它给图形做焦点切换或淡出；onStep(-1) 表示已收起。
function panel(root, opener, items, onStep) {
  var progress = root.querySelector('.bd-panel-progress');
  var body = root.querySelector('.bd-panel-body');
  var foot = root.querySelector('.bd-panel-foot');
  var head = root.querySelector('.bd-panel-title'), headText = head && head.innerHTML;   // 有步骤标题时顶部只显示步骤标题
  var stepLabel = document.createElement('span');
  stepLabel.className = 'bd-panel-step';
  var marks = items.map(function (_, i) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'bd-panel-mark';
    b.setAttribute('aria-label', '第 ' + (i + 1) + ' 步');
    b.appendChild(document.createElement('span'));
    b.addEventListener('click', function () { go(i); });
    progress.appendChild(b);
    return b;
  });
  progress.appendChild(stepLabel);
  var prev = document.createElement('button'), next = document.createElement('button');
  prev.type = next.type = 'button';
  prev.className = 'bd-btn bd-btn-icon';   // 上一步只放图标，让「下一步」成为面板底部唯一的文字按钮
  next.className = 'bd-btn';
  prev.innerHTML = icon('prev');
  prev.setAttribute('aria-label', '上一步');
  next.innerHTML = '<span>下一步</span>' + icon('next');
  prev.addEventListener('click', function () { go(current - 1); });
  next.addEventListener('click', function () { go(current + 1); });
  foot.appendChild(prev);
  foot.appendChild(next);
  var closeBtn = root.querySelector('[data-close]');
  if (closeBtn) {
    closeBtn.innerHTML = icon('close');
    closeBtn.setAttribute('aria-label', '收起');
    closeBtn.addEventListener('click', close);
  }
  var current = 0;
  function go(i, silent) {
    current = Math.max(0, Math.min(items.length - 1, i));
    marks.forEach(function (m, k) { m.className = 'bd-panel-mark' + (k < current ? ' bd-done' : k === current ? ' bd-current' : ''); });
    stepLabel.textContent = (current + 1) + ' / ' + items.length;
    var t = items[current].title ? tex(items[current].title) : '';
    if (head) head.innerHTML = t || headText;
    body.innerHTML = (t && !head ? '<h3 class="bd-panel-subtitle">' + t + '</h3>' : '') + items[current].html;
    prev.disabled = current === 0;
    next.disabled = current === items.length - 1;
    if (onStep && !silent) onStep(current);
  }
  function open(i) {
    PEN.panel = api;
    root.hidden = false;
    opener.setAttribute('aria-pressed', 'true');
    go(i == null ? current : i);
  }
  function close() {
    root.hidden = true;
    opener.setAttribute('aria-pressed', 'false');
    if (onStep) onStep(-1);
  }
  opener.addEventListener('click', function () { root.hidden ? open() : close(); });
  root.hidden = true;
  go(0, true);
  var api = { open: open, close: close, go: go, step: function () { return root.hidden ? -1 : current; }, reset: function () { go(0, true); close(); } };
  if (!PEN.panel) PEN.panel = api;
  bindPen();
  onReset(api.reset);
  return api;
}

// 按步推进：互动课件分步时用，不开讲解面板。prev、next 是控件行的上一步 / 下一步按钮，hint 是标题行的操作提示 .bd-hint。
// items = [{ hint }]，hint 是这一步的一句话，前面自动加「2 / 5」；onStep(i) 在每次切步时调用，页面在里面改 state 并重绘。
// 翻页笔的上一步 / 下一步接到这里。返回 { go(i), step(), set(items), reset }；set 换一套步骤（切换模式时）并回到第 1 步。
function stepper(prev, next, hint, items, onStep) {
  var current = 0;
  prev.innerHTML = icon('prev');
  prev.setAttribute('aria-label', '上一步');
  next.innerHTML = '<span>下一步</span>' + icon('next');
  hint.classList.add('bd-hint-step');
  function go(i, silent) {
    var j = Math.max(0, Math.min(items.length - 1, i));
    if (j !== i && j === current) return;   // 已在第一步或最后一步，翻页笔再按不重画
    current = j;
    hint.innerHTML = '<span class="bd-step-count">' + (current + 1) + ' / ' + items.length + '</span>' + tex(items[current].hint || '');
    prev.disabled = current === 0;
    next.disabled = current === items.length - 1;
    if (onStep && !silent) onStep(current);
  }
  prev.addEventListener('click', function () { go(current - 1); });
  next.addEventListener('click', function () { go(current + 1); });
  go(0, true);
  function set(list) { items = list; current = 0; go(0); }
  var api = { go: go, step: function () { return current; }, set: set, open: function () {}, close: function () {}, reset: function () { go(0, true); } };
  if (!PEN.panel) PEN.panel = api;
  bindPen();
  onReset(api.reset);
  return api;
}

// 教师点按 keep 以外的任何位置时调用 stop：自动演示一碰就停，把画面交还给教师。
function stopOnTouch(keep, stop) {
  document.addEventListener('pointerdown', function (e) { if (!keep.contains(e.target)) stop(); }, true);
}

// 选择题：在 container 里生成题干、两列选项和反馈。q = { question, options: ['...'], answer: 1, right: '理由', wrong: '理由' }。
// 选项文字可用 tex()。返回 { reset }。
function choice(container, q) {
  container.innerHTML = '<p class="bd-choice-question">' + tex(q.question) + '</p><div class="bd-choice-options"></div><p class="bd-choice-feedback" hidden></p>';
  var options = container.querySelector('.bd-choice-options');
  var feedback = container.querySelector('.bd-choice-feedback');
  var buttons = q.options.map(function (text, i) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'bd-btn bd-choice-option';
    b.innerHTML = '<span class="bd-choice-key">' + 'ABCD'.charAt(i) + '</span><span>' + tex(text) + '</span>';
    b.addEventListener('click', function () { answer(i); });
    options.appendChild(b);
    return b;
  });
  function answer(i) {
    var ok = i === q.answer;
    buttons.forEach(function (b, k) { b.classList.toggle('bd-chosen-correct', ok && k === i); b.classList.toggle('bd-chosen-wrong', !ok && k === i); });
    feedback.className = 'bd-choice-feedback ' + (ok ? 'bd-correct' : 'bd-wrong');
    feedback.innerHTML = icon(ok ? 'correct' : 'wrong') + '<span>' + (ok ? '回答正确：' + tex(q.right) : '再想想：' + tex(q.wrong)) + '</span>';
    feedback.hidden = false;
  }
  function reset() {
    buttons.forEach(function (b) { b.classList.remove('bd-chosen-correct', 'bd-chosen-wrong'); });
    feedback.hidden = true;
  }
  return { reset: reset };
}

// 播放控制：button 是「播放 / 暂停」按钮，slider 是时间滑块（min、max、step 由页面定）。
// onTime(t) 每帧收到当前时间，页面用它更新 state 并重绘。speed 是每秒推进的滑块单位。时间记在组件里，播放时 t 连续变化，
// 不受滑块 step 限制（滑块只显示位置）；要离散值时在 onTime 里取整。
// 播到终点自动暂停；点按「播放」以外的任何位置时暂停。返回 { play, pause, toggle, reset }。
function playback(button, slider, onTime, speed) {
  var playing = false, last = 0, raf = 0, t = Number(slider.value), shown = t;   // shown：上次写进滑块后滑块显示的值
  function label() {
    button.innerHTML = icon(playing ? 'pause' : 'play') + '<span>' + (playing ? '暂停' : '播放') + '</span>';
    button.setAttribute('aria-pressed', playing ? 'true' : 'false');
  }
  function frame(now) {
    if (!playing) return;
    t += ((now - last) / 1000) * speed;
    last = now;
    if (t >= Number(slider.max)) { t = Number(slider.max); playing = false; label(); }
    slider.value = t;
    shown = Number(slider.value);
    onTime(t);
    if (playing) raf = requestAnimationFrame(frame);
  }
  function play() {
    if (Number(slider.value) !== shown) t = Number(slider.value);   // 页面改过滑块，从滑块的位置接着播
    if (t >= Number(slider.max)) { t = Number(slider.min); slider.value = t; }
    shown = Number(slider.value);
    playing = true;
    label();
    last = performance.now();
    raf = requestAnimationFrame(frame);
  }
  function pause() {
    playing = false;
    cancelAnimationFrame(raf);
    label();
  }
  function toggle() { playing ? pause() : play(); }
  button.addEventListener('click', toggle);
  slider.addEventListener('input', function () { pause(); t = Number(slider.value); onTime(t); });
  stopOnTouch(button, function () { if (playing) pause(); });
  label();
  var api = { play: play, pause: pause, toggle: toggle, reset: function () { pause(); slider.value = slider.min; t = Number(slider.value); onTime(t); } };
  if (!PEN.player) PEN.player = api;
  bindPen();
  onReset(api.reset);
  return api;
}

// 方向组：逐格平移或固定角度旋转时用，整组算一组控件。container 是 .bd-dpad。
// actions = [{ name: 'left', label: '←' }, ...]，onAction(name) 由页面改 state 并重绘。按钮文字可用 icon()。
function dpad(container, actions, onAction) {
  actions.forEach(function (a) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'bd-btn';
    b.innerHTML = a.label;
    b.setAttribute('aria-label', a.title || a.label.replace(/<[^>]+>/g, '') || a.name);
    b.addEventListener('click', function () { onAction(a.name); });
    container.appendChild(b);
  });
}

// 对象工具条：只对一个对象有意义的动作（旋转、锁定、翻转）放在它旁边，老师的手不用离开对象。
// stage 是 .bd-stage，svg 是图形；actions = [{ name, label, toggle }]，toggle 为 true 的按钮用 aria-pressed 记状态。
// show(handle) 把工具条贴在拖动点上方；点别处或开始拖动时自动收起。工具条跟着对象算，不计入控件数。
function toolbar(stage, svg, actions, onAction) {
  var el = document.createElement('div');
  el.className = 'bd-tool';
  el.hidden = true;
  var buttons = actions.map(function (a) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'bd-btn';
    b.innerHTML = a.label;
    if (a.toggle) b.setAttribute('aria-pressed', 'false');
    b.addEventListener('click', function () {
      if (a.toggle) b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
      onAction(a.name, a.toggle ? b.getAttribute('aria-pressed') === 'true' : undefined);
    });
    el.appendChild(b);
    return b;
  });
  stage.appendChild(el);
  var current = null;
  function place() {
    if (!current) return;
    // 拖动点的屏幕位置换算成实验区的设计坐标：整页 scale 用实验区的实际宽度和布局宽度之比得到
    var m = current.getScreenCTM(), r = stage.getBoundingClientRect(), s = r.width / stage.offsetWidth;
    var x = (m.e - r.left) / s, y = (m.f - r.top) / s;
    el.style.left = Math.max(16, Math.min(stage.offsetWidth - el.offsetWidth - 16, x - el.offsetWidth / 2)) + 'px';
    el.style.top = Math.max(16, y - 104 - el.offsetHeight) + 'px'; // 让出对象上方的标签
  }
  function show(handle) { current = handle; el.hidden = false; place(); }
  function hide() { current = null; el.hidden = true; }
  document.addEventListener('pointerdown', function (e) { if (!el.contains(e.target) && !(current && current.contains(e.target))) hide(); });
  onReset(function () { hide(); buttons.forEach(function (b, k) { if (actions[k].toggle) b.setAttribute('aria-pressed', 'false'); }); });
  return { show: show, hide: hide, place: place, set: function (name, on) { buttons[actions.findIndex(function (a) { return a.name === name; })].setAttribute('aria-pressed', on ? 'true' : 'false'); } };
}

// 键盘：map = { next, prev, space, escape }，值是函数。panel 和 playback 已经通过它接了翻页笔，页面一般不用再调。
function keys(map) {
  // 挂在 window 上，排在页面挂在 document 和元素上的处理函数之后
  window.addEventListener('keydown', function (e) {
    if (e.defaultPrevented) return;
    var tag = (e.target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
    var fn = { ArrowRight: map.next, PageDown: map.next, ArrowLeft: map.prev, PageUp: map.prev, ' ': map.space, Escape: map.escape }[e.key];
    if (fn) { fn(); e.preventDefault(); }
  });
}

// 实验区放大：双指捏合、触控板捏合或滚轮放大（最多 opts.max 倍，默认 4），放大后单指拖空白处平移。
// 只缩放实验区里直接放的 svg 和 canvas，标题行、读数、讲解、工具条和控件行不动；拖动点照常准确（换算走 getScreenCTM）。
// 放大时实验区右下角出现「150% 缩回」按钮，点它回到 100%，不计入控件数。stage 是 .bd-stage。返回 { reset, scale }，重置时自动复位。
// 3D 页面的滚轮和拖动已用于转动视角，不用它。canvas 放大后会发虚，要放大看的细节用 SVG 画。
function zoomable(stage, opts) {
  var max = (opts && opts.max) || 4, k = 1, tx = 0, ty = 0, pts = {}, freeW = 0;
  var layers = [].slice.call(stage.children).filter(function (el) { return /^(svg|canvas)$/i.test(el.tagName); });
  var btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'bd-btn bd-zoom-reset';
  btn.hidden = true;
  btn.addEventListener('click', reset);
  stage.appendChild(btn);
  function local(e) {   // 指针位置换算成实验区的设计坐标（整页缩放已扣除）
    var r = stage.getBoundingClientRect(), s = r.width / stage.offsetWidth;
    return [(e.clientX - r.left) / s, (e.clientY - r.top) / s];
  }
  function apply() {
    var W = stage.offsetWidth, H = stage.offsetHeight;
    k = Math.max(1, Math.min(max, k));
    tx = Math.min(0, Math.max((freeW || W) - W * k, tx));   // 放大后的画面始终盖满实验区（to() 时只要盖满讲解左边），不露出空白
    ty = Math.min(0, Math.max(H - H * k, ty));
    layers.forEach(function (el) {
      el.style.transformOrigin = '0 0';
      el.style.transform = k === 1 ? '' : 'translate(' + tx + 'px, ' + ty + 'px) scale(' + k + ')';
    });
    stage.classList.toggle('bd-zoomed', k > 1);
    btn.hidden = k === 1;
    btn.innerHTML = '<span>' + Math.round(k * 100) + '%</span><span>缩回</span>';   // 不用「还原」「重置」，免得和全局重置混淆
  }
  function zoomAt(p, nk) {   // 以 p 为中心缩放，p 下面的内容不动
    nk = Math.max(1, Math.min(max, nk));
    tx = p[0] - (p[0] - tx) * nk / k;
    ty = p[1] - (p[1] - ty) * nk / k;
    k = nk;
    apply();
  }
  function reset() { k = 1; tx = ty = 0; freeW = 0; apply(); }
  // 局部放大：把实验区设计坐标 (x, y) 放大 nk 倍（默认 2），平滑移到讲解左边可见区域的中央。热点 → 放大到该处 → 讲解这一句。
  function to(x, y, nk) {
    var W = stage.offsetWidth, H = stage.offsetHeight, side = stage.querySelector('.bd-mask-side:not([hidden])');
    var r = stage.getBoundingClientRect(), s = r.width / W || 1;
    freeW = side ? Math.max(W / 3, Math.min(W, (side.getBoundingClientRect().left - r.left) / s)) : 0;
    k = Math.max(1, Math.min(max, nk || 2));
    tx = (freeW || W) / 2 - x * k;
    ty = H / 2 - y * k;
    layers.forEach(function (el) { el.style.transition = 'transform 0.6s ease'; });
    apply();
    setTimeout(function () { layers.forEach(function (el) { el.style.transition = ''; }); }, 650);
  }
  onReset(reset);
  stage.addEventListener('wheel', function (e) {
    e.preventDefault();
    zoomAt(local(e), k * Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.002)));   // 触控板捏合发的是带 ctrlKey 的 wheel
  }, { passive: false });
  stage.addEventListener('pointerdown', function (e) {
    if (e.target.closest('.bd-handle, .bd-pin, button, input, label, .bd-mask, .bd-tool, .bd-readings, .bd-note')) return;
    if (e.isPrimary) pts = {};   // 没捕获时手指在实验区外抬起收不到 pointerup，新一次按下先清掉旧点
    pts[e.pointerId] = local(e);
  });
  stage.addEventListener('pointermove', function (e) {
    var q = pts[e.pointerId];
    if (!q) return;
    var p = local(e), ids = Object.keys(pts);
    // 真的开始平移或捏合时才捕获指针：只点一下时 click 照常落到图里的对象上（结构图点结构）
    if ((ids.length === 2 || k > 1) && !stage.hasPointerCapture(e.pointerId)) {
      try { stage.setPointerCapture(e.pointerId); } catch (err) { /* 合成事件没有真实指针 */ }
    }
    if (ids.length === 2) {   // 捏合：按两指距离缩放，按两指中点平移
      var o = pts[ids[0] == e.pointerId ? ids[1] : ids[0]];
      var d0 = Math.hypot(q[0] - o[0], q[1] - o[1]), d1 = Math.hypot(p[0] - o[0], p[1] - o[1]);
      tx += (p[0] - q[0]) / 2;
      ty += (p[1] - q[1]) / 2;
      if (d0 > 0) zoomAt([(p[0] + o[0]) / 2, (p[1] + o[1]) / 2], k * d1 / d0); else apply();
    } else if (k > 1) {
      tx += p[0] - q[0];
      ty += p[1] - q[1];
      apply();
    }
    pts[e.pointerId] = p;
  });
  function up(e) { delete pts[e.pointerId]; }
  stage.addEventListener('pointerup', up);
  stage.addEventListener('pointercancel', up);
  return { reset: reset, to: to, scale: function () { return k; } };
}

// 两种状态对比：同一范围画两张图（冬至日 / 夏至日、吸气 / 呼气）。mode 'swipe' 拖竖直分割线，左边是 A、右边是 B；
// 'fade' 拖实验区顶边的小滑块，B 从透明渐变到完全盖住 A。stage 是 .bd-stage，组件在里面加一层自己的 svg。
// drawA(g, svg)、drawB(g, svg) 往 g 里画，开头照常调 fit(svg, 范围)，两张图用同一个范围，位置才对得上。
// opts = { mode: 'swipe' | 'fade', labels: ['冬至日', '夏至日'], value（初值：swipe 是分割线位置 0…1，默认 0.5；fade 是 B 的不透明度，默认 0）}。
// 返回 { el（这层 svg）, draw()（状态变了、实验区尺寸变了时重画两张图）, set(v), value(), show(on)（和单张图切换时用）}。
// 分割线和小滑块在图里，不计入控件数；重置时回到初值。
function compare(stage, drawA, drawB, opts) {
  opts = opts || {};
  var mode = opts.mode === 'fade' ? 'fade' : 'swipe', init = opts.value != null ? +opts.value : mode === 'swipe' ? 0.5 : 0, v = init;
  var labels = opts.labels || ['A', 'B'], W = 0, H = 0, TRACK = 200;
  var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('class', 'bd-compare-layer');
  svg.style.cssText = 'position: absolute; left: 0; top: 0; width: 100%; height: 100%;';
  stage.insertBefore(svg, stage.querySelector(':scope > :not(svg):not(canvas)'));   // 放在实验区原有图层之后、说明和讲解之前，不盖住讲解
  var id = 'bd-compare-clip-' + (compare.count = (compare.count || 0) + 1);
  var clip = svgEl(svgEl(svgEl(svg, 'defs', {}), 'clipPath', { id: id }), 'rect', { x: 0, y: 0 });
  var gA = svgEl(svg, 'g', {}), gB = svgEl(svg, 'g', mode === 'swipe' ? { 'clip-path': 'url(#' + id + ')' } : {}), deco = svgEl(svg, 'g', {});
  var h = handle(svg, 'subject', function (px) {
    set(mode === 'swipe' ? px / W : (px - (W / 2 - TRACK)) / (2 * TRACK));
  }, null, { axis: 'x' });
  function chip(x, y, text, anchor) {   // 状态名：带底色的短标签，anchor 'end' 时右边对齐到 x
    var t = svgEl(deco, 'text', { x: x, y: y }, 'bd-state', text), w = textWidth(t, 28 * String(text).length) + 32;
    var x0 = anchor === 'end' ? x - w : x;
    t.setAttribute('x', x0 + 16);
    deco.insertBefore(svgEl(deco, 'rect', { x: x0, y: y - 34, width: w, height: 48, rx: 8 }, 'bd-state-box'), t);
  }
  function place() {
    deco.textContent = '';
    if (mode === 'swipe') {
      var x = v * W;
      clip.setAttribute('x', x); clip.setAttribute('width', Math.max(0, W - x)); clip.setAttribute('height', H);
      svgEl(deco, 'line', { x1: x, y1: 0, x2: x, y2: H, style: 'stroke: var(--surface); stroke-width: 10px' });
      svgEl(deco, 'line', { x1: x, y1: 0, x2: x, y2: H, style: 'stroke: var(--ink); stroke-width: 3px' });
      if (x > 120) chip(x - 24, 64, labels[0], 'end');
      if (x < W - 120) chip(x + 24, 64, labels[1]);
      h.at(x, H / 2);
    } else {
      gB.setAttribute('opacity', v);
      var y = 44, x0 = W / 2 - TRACK, x1 = W / 2 + TRACK;   // 放在顶边中间，避开左下角的说明
      chip(x0 - 40, y + 12, labels[0], 'end');
      chip(x1 + 40, y + 12, labels[1]);
      h.track([x0, y], [x1, y]);
      h.at(x0 + v * (x1 - x0), y);
    }
  }
  function set(nv) { v = Math.max(0, Math.min(1, nv)); place(); }
  function draw() {
    W = stage.offsetWidth; H = stage.offsetHeight;
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    gA.textContent = ''; gB.textContent = '';
    drawA(gA, svg); drawB(gB, svg);
    place();
  }
  onReset(function () { set(init); });
  return { el: svg, draw: draw, set: set, value: function () { return v; }, show: function (on) { svg.style.display = on ? '' : 'none'; } };
}

/* 画器材的公用函数，instruments/ 里的文件都依赖它们。 */

// 图上热点标签：点在 (x, y)，标签框在点上方，opts.below 放到下方，opts.current 标成当前热点。
// 返回的 g 由页面加点击事件；画在实验区的 SVG 里，放大时跟着图片走。
function pin(parent, x, y, text, opts) {
  opts = opts || {};
  var d = opts.below ? 1 : -1, H = 56, STEM = 24;
  var g = svgEl(parent, 'g', { transform: 'translate(' + x + ',' + y + ')' }, 'bd-pin' + (opts.current ? ' bd-pin-current' : ''));
  svgEl(g, 'line', { x1: 0, y1: 0, x2: 0, y2: STEM * d }, 'bd-pin-stem');
  svgEl(g, 'circle', { r: 8 }, 'bd-pin-dot');
  var box = svgEl(g, 'rect', { rx: 8, y: d < 0 ? -STEM - H : STEM, height: H }, 'bd-pin-box');
  var t = svgEl(g, 'text', { y: d < 0 ? -STEM - H / 2 : STEM + H / 2, 'text-anchor': 'middle' }, 'bd-pin-text', text);
  var w = 0;
  try { w = t.getComputedTextLength(); } catch (err) { /* 未渲染时按字数估 */ }
  if (!w) w = 32 * String(text).length;
  box.setAttribute('x', -w / 2 - 16);
  box.setAttribute('width', w + 32);
  return g;
}
// 一行文字分段排：parts 是 [{ role, text }]，每段按作用取样式，不把名称、数值、单位拼成一个字符串。
// role：value 数值、name 名称、unit 单位、label 标签、heading 分组标题。attrs 可加 text-anchor。
var TEXT_ROLES = { value: 'bd-value', name: 'bd-reading-name', unit: 'bd-reading-unit', label: 'bd-label', heading: 'bd-heading' };
function svgText(parent, x, y, parts, attrs) {
  var a = { x: x, y: y };
  for (var k in attrs) a[k] = attrs[k];
  var t = svgEl(parent, 'text', a, 'bd-text');
  parts.forEach(function (p, i) {
    svgEl(t, 'tspan', i ? { dx: p.role === 'unit' ? 8 : 16 } : {}, TEXT_ROLES[p.role], p.text);
  });
  return t;
}
// 对象读数，画在对象图形正下方：名称右对齐到 x，数值、单位和状态从 x 往右排。几行用同一个 x，数值对齐成一列。
// r = { name, value, unit, state, alert, cover, covered }；state 是「已落地」这类短状态，画成带底色的标签，alert 时用临界底色。
// cover 传一个 key（如 'r'）时可以先遮后揭，covered 为真时打开页面就遮住，见 coverable()。
function reading(parent, x, y, r) {
  var g = svgEl(parent, 'g', {}, r.alert ? 'bd-state-alert' : null);
  if (r.name) svgText(g, x - 12, y, [{ role: 'name', text: r.name }], { 'text-anchor': 'end' });
  var parts = [{ role: 'value', text: r.value }];
  if (r.unit) parts.push({ role: 'unit', text: r.unit });
  var t = svgText(g, x + 12, y, parts);
  if (r.state) {
    var sx = x + 12 + textWidth(t, 28 * String(r.value + (r.unit || '')).length) + 24;
    var box = svgEl(g, 'rect', { x: sx, y: y - 40, height: 48, rx: 8 }, 'bd-state-box');
    var s = svgEl(g, 'text', { x: sx + 16, y: y - 16 }, 'bd-state', r.state);
    box.setAttribute('width', textWidth(s, 28 * String(r.state).length) + 32);
  }
  if (r.cover) {   // 遮住时数值透明，盖一块灰底「?」
    var vw = Math.max(44, textWidth(t.firstChild, 28 * String(r.value).length)), cv = svgEl(g, 'g', {}, 'bd-cover');
    svgEl(cv, 'rect', { x: x + 4, y: y - 42, width: vw + 16, height: 56, rx: 8 });
    svgEl(cv, 'text', { x: x + 12 + vw / 2, y: y, 'text-anchor': 'middle' }, 'bd-value', '?');
    coverable(g, r.cover, r.covered);
  }
  return g;
}
// 读数先遮后揭：老师点一下读数，数值换成「?」，让学生先预测；再点一下揭开。重置时回到打开页面时的样子。
// el 是标题行或实验区右上角的 .bd-reading（页面初始化时调一次），或 reading() 画的组（传 r.cover 时自动调）。
// key 记住遮住状态，每次 draw() 重画的 SVG 读数要给；HTML 读数不重建，可以不给。start 为真时打开页面就遮住（结论、答案）。
var COVERED = {}, COVER_START = [];
function coverable(el, key, start) {
  function set(on) { if (key != null) COVERED[key] = on; el.classList.toggle('bd-covered', on); }
  el.classList.add('bd-coverable');
  if (start && key != null && !(key in COVERED)) COVERED[key] = true;
  if (start && key == null) COVER_START.push(el);
  set(key != null ? !!COVERED[key] : !!start);
  el.addEventListener('click', function () { set(!el.classList.contains('bd-covered')); });
  return el;
}
onReset(function () {
  COVERED = {};
  [].forEach.call(document.querySelectorAll('.bd-covered'), function (el) { el.classList.remove('bd-covered'); });
  COVER_START.forEach(function (el) { el.classList.add('bd-covered'); });
});
function textWidth(t, fallback) {
  var w = 0;
  try { w = t.getComputedTextLength(); } catch (err) { /* 未渲染时用估计值 */ }
  return w || fallback;
}
function svgEl(parent, tag, attrs, cls, text) {
  var e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (var a in attrs) e.setAttribute(a, attrs[a]);
  if (cls) e.setAttribute('class', cls);
  if (text != null) e.textContent = text;
  parent.appendChild(e);
  return e;
}
function tickText(v) { return String(+v.toFixed(2)); }

/* 语文与英语：发音、朗读、课文阅读。 */

// 本地语音：只取 localService 为真、语种相同的语音，完全匹配（en-US）优先，其次同语种（en-GB）。云端语音断网就没有，不用。
// Chrome 第一次 getVoices() 可能是空数组，要等 voiceschanged；一个语音也没有时它不触发，所以最多等 VOICE_WAIT 毫秒。
// macOS 带一批特效语音（Bells、Bubbles、Zarvox…），名字在 VOICE_PREFER 里的常用自然语音优先。结果按语言缓存。
var VOICE_WAIT = 1500;
var VOICE_PREFER = /Microsoft|Samantha|Alex|Daniel|Karen|Moira|Tingting|Meijia|Sinji|Lili/;
var VOICES = {};
function voiceFor(lang, cb) {
  var synth = window.speechSynthesis;
  if (!synth || typeof SpeechSynthesisUtterance === 'undefined') { cb(null); return; }   // 安卓 WebView 没有语音接口
  if (VOICES[lang] !== undefined) { cb(VOICES[lang]); return; }
  function norm(v) { return String(v.lang).toLowerCase().replace('_', '-'); }
  function rank(v) { return (norm(v) === lang.toLowerCase() ? 0 : 4) + (VOICE_PREFER.test(v.name) ? 0 : 2) + (v.default ? 0 : 1); }
  function pick() {
    var base = lang.toLowerCase().split('-')[0];
    var local = synth.getVoices().filter(function (v) { return v.localService && norm(v).split('-')[0] === base; });
    local.sort(function (a, b) { return rank(a) - rank(b); });
    return (VOICES[lang] = local[0] || null);
  }
  if (synth.getVoices().length) { cb(pick()); return; }
  var timer = setTimeout(done, VOICE_WAIT);
  function done() { clearTimeout(timer); synth.removeEventListener('voiceschanged', done); cb(pick()); }
  synth.addEventListener('voiceschanged', done);
}

// 发音：speak(text, lang) 用本地语音读一句，返回 Promise，读完为 true，没有语音或被打断为 false。lang 如 'en-US'、'zh-CN'。
// 一次读一句；要逐句推进时在 then 里读下一句并移动高亮。不用 boundary 事件逐词高亮，Chrome 上它不按预期触发。
var SPEAKING = null;   // 正在读的句子：留一个引用，Chrome 才不会提前回收它，end 事件才会来
function speak(text, lang, opts) {
  opts = opts || {};
  return new Promise(function (resolve) {
    voiceFor(lang, function (voice) {
      if (!voice) { resolve(false); return; }
      var synth = window.speechSynthesis, u = new SpeechSynthesisUtterance(text);
      u.voice = voice;
      u.lang = voice.lang;
      u.rate = opts.rate || 0.9;
      u.onend = function () { if (SPEAKING === u) SPEAKING = null; resolve(true); };
      u.onerror = function () { if (SPEAKING === u) SPEAKING = null; resolve(false); };
      synth.cancel();
      SPEAKING = u;
      synth.speak(u);
    });
  });
}
function speakHint(lang) { return { en: '本机没有英语语音', zh: '本机没有中文语音' }[lang.slice(0, 2)] || '本机没有这种语言的语音'; }

// 发音按钮：el 是 HTML 按钮（文字在里面的 <span>）或 SVG 的 <g>（文字是 <text>，底框是 <rect>）。
// text 是字符串，或返回当前单词、当前句子的函数。打开页面就查语音：没有时按钮变灰，文字换成「本机没有英语语音」，点它不出声也不报错。
// 读的时候 aria-pressed 为 true。按钮带 data-speak，检查脚本在无语音环境下点它、查提示。
function speakButton(el, text, lang) {
  var svg = el instanceof SVGElement, label = svg ? el.querySelector('text') : el.querySelector('span') || el;
  el.setAttribute('data-speak', lang);
  el.setAttribute('aria-pressed', 'false');
  el.classList.add('bd-speak');
  voiceFor(lang, function (voice) {
    if (voice) return;
    el.setAttribute('aria-disabled', 'true');
    if (!svg) el.disabled = true;
    label.textContent = speakHint(lang);
    label.classList.add('bd-speak-hint');
    var box = svg && el.querySelector('rect');
    if (box) {   // 换字后按字宽调底框，中心不变
      var w = textWidth(label, 32 * label.textContent.length) + 48, cx = +box.getAttribute('x') + +box.getAttribute('width') / 2;
      box.setAttribute('x', cx - w / 2);
      box.setAttribute('width', w);
    }
  });
  el.addEventListener('click', function () {
    if (el.getAttribute('aria-disabled') === 'true') return;
    el.setAttribute('aria-pressed', 'true');
    speak(typeof text === 'function' ? text() : text, lang).then(function () { el.setAttribute('aria-pressed', 'false'); });
  });
  return el;
}

// 课文阅读：原文的句子、图上热点、讲解步骤共用一个 id，点哪一处，另两处一起变成当前。
// root 是侧停讲解 .bd-mask，一句一步。sentences = [{ id, text, pin, at, notes, ruby, gloss, title, html }]：
//   text 原文一句；pin 热点上的字，取句中词语（「青树翠蔓」），也是这一步的标题，原文里自动加荧光底；
//   at 热点位置，由 pins() 的 place 换算成 viewBox 坐标；没有 at 或 pin 的句子只在讲解里出现；
//   notes { 字词: 释义 } 排成 .bd-terms；ruby { 字: 拼音 } 注在原文上方；gloss 译文；html 追加在本步末尾（选择题容器等）。
//   没有 text 的一项是普通讲解步（title + html），如小结。
// opts.opener 是「讲解」按钮；opts.lang（'zh-CN'）给了就在面板底部加「朗读」，读当前句；opts.onFocus(s) 当前句变化时调用，收起时 s 为 null；
// 讲解里只显示当前句和前后各一句，前后句可点。返回 { pins(parent, place), open(id), close(), current(), panel }。
function reader(root, sentences, opts) {
  opts = opts || {};
  var cur = -1;
  function mark(s) {
    var html = texEscape(s.text);
    if (s.pin) html = html.replace(texEscape(s.pin), '<strong>' + texEscape(s.pin) + '</strong>');
    for (var w in s.ruby || {}) html = html.split(texEscape(w)).join('<ruby>' + texEscape(w) + '<rt>' + texEscape(s.ruby[w]) + '</rt></ruby>');
    return html;
  }
  function near(i) {
    var s = sentences[i];
    return s && s.text ? '<p class="bd-reader-near" data-sentence="' + i + '">' + texEscape(s.text) + '</p>' : '';
  }
  var items = sentences.map(function (s, i) {
    if (!s.text) return { title: s.title || '', html: s.html || '' };
    var notes = Object.keys(s.notes || {}).map(function (w) { return '<dt>' + texEscape(w) + '</dt><dd>' + texEscape(s.notes[w]) + '</dd>'; }).join('');
    return {
      title: s.title || s.pin || '',
      html: near(i - 1) + '<blockquote class="bd-quote bd-reader-current">' + mark(s) + '</blockquote>' + near(i + 1) +
        (notes ? '<dl class="bd-terms' + (Object.keys(s.notes).length > 3 ? ' bd-terms-2' : '') + '">' + notes + '</dl>' : '') + (s.gloss ? '<p class="bd-aside">' + texEscape(s.gloss) + '</p>' : '') + (s.html || ''),
    };
  });
  var p = panel(root, opts.opener, items, function (i) {
    cur = i;
    if (SPEAKING) window.speechSynthesis.cancel();
    if (opts.onFocus) opts.onFocus(i < 0 ? null : sentences[i]);
  });
  root.addEventListener('click', function (e) {
    var t = e.target.closest('[data-sentence]');
    if (t) p.go(+t.getAttribute('data-sentence'));
  });
  if (opts.lang) {
    var say = document.createElement('button');
    say.type = 'button';
    say.className = 'bd-btn';
    say.innerHTML = icon('speak') + '<span>朗读</span>';
    var foot = root.querySelector('.bd-panel-foot');
    foot.insertBefore(say, foot.firstChild);
    speakButton(say, function () { return sentences[Math.max(0, cur)].text || ''; }, opts.lang);
  }
  function index(id) { for (var i = 0; i < sentences.length; i++) if (sentences[i].id === id) return i; return -1; }
  return {
    // 画热点：place(s) 把 s.at 换算成 [x, y]（viewBox 坐标），返回 null 时不画（360° 里转到背后）。当前句的热点高亮，其余变淡。
    pins: function (parent, place) {
      sentences.forEach(function (s, i) {
        if (!s.at || !s.pin) return;
        var q = place ? place(s) : s.at;
        if (!q) return;
        var g = pin(parent, q[0], q[1], s.pin, { current: i === cur, below: s.below });
        if (cur >= 0 && i !== cur) g.classList.add('bd-dim');
        g.addEventListener('click', function () { p.open(i); });
      });
    },
    open: function (id) { p.open(index(id)); },
    close: p.close,
    current: function () { return cur < 0 ? null : sentences[cur]; },
    panel: p,
  };
}
