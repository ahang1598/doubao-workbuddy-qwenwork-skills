/* 器材 · 光学：lens（透镜）、objectArrow（物体和像的箭头）、lensRays（透镜三条特殊光线）、planeMirror（平面镜）、ray（光线）、candle（蜡烛）、lightScreen（光屏）、
 * opticalBench（光具座）、holder（支架）、prism（三棱镜）、eye（眼睛）、angleMark（角弧和角度标签）、laser（激光笔）。
 * 依赖 components.js 的 svgEl、textWidth，art.js 的 art()、artDefs()、shine()、rod()。约定见 instruments.md。
 * 函数只画器材和光线，像的位置由页面的 model 用 1/u + 1/v = 1/f 或对称关系算出后传入。 */

// 光线：从 (x, y) 出发，依次经过 opts.points 里的点。
// opts = { points: [[x, y], …], virtual（虚线：反向延长线、虚像光线，默认 false）, cls（颜色类，默认 'bd-observe'，像用 'bd-compare'）,
//          arrowAt（箭头在每段上的位置比例，默认 0.5）, focus（false 时用常规线宽和小箭头，多条光线同屏时用） }。
// 实际光线是实线，每段中点画一个箭头指向传播方向；短于 56 的段不画箭头。
// 虚线（.bd-optb-ext）比实际光线细、划短（教材的反向延长线是细短虚线），不画箭头。
// 返回 { end: 终点 }。
function ray(parent, x, y, opts) {
  var cls = opts.cls || 'bd-observe', pts = [[x, y]].concat(opts.points), d = 'M ' + x + ' ' + y;
  for (var i = 1; i < pts.length; i++) d += ' L ' + pts[i][0] + ' ' + pts[i][1];
  var bold = !opts.virtual && opts.focus !== false;
  svgEl(parent, 'path', { d: d }, (opts.virtual ? 'bd-aux bd-optb-ext ' : 'bd-main ') + cls + (bold ? ' bd-focus' : ''));
  if (!opts.virtual) {
    for (var k = 1; k < pts.length; k++) {
      var p = pts[k - 1], q = pts[k], dx = q[0] - p[0], dy = q[1] - p[1], len = Math.sqrt(dx * dx + dy * dy);
      if (len < 56) continue;
      var at = opts.arrowAt == null ? 0.5 : opts.arrowAt, ux = dx / len, uy = dy / len, L = bold ? 34 : 28;
      optHead(parent, [p[0] + dx * at + ux * L / 2, p[1] + dy * at + uy * L / 2], [ux, uy], L, cls);   // 箭头中心落在 arrowAt 处
    }
  }
  return { end: pts[pts.length - 1] };
}

// 箭头：教材光路图的燕尾箭头，尖端在 tip，朝单位向量 u，长 L、宽 0.84L，尾部向里凹 0.22L。光线和物体箭头共用，同一张图里箭头一样。
function optHead(parent, tip, u, L, cls) {
  var w = L * 0.42, bx = tip[0] - u[0] * L, by = tip[1] - u[1] * L, nx = tip[0] - u[0] * L * 0.78, ny = tip[1] - u[1] * L * 0.78;
  return svgEl(parent, 'path', { d: 'M ' + tip[0] + ' ' + tip[1] + ' L ' + (bx - u[1] * w) + ' ' + (by + u[0] * w) + ' L ' + nx + ' ' + ny +
    ' L ' + (bx + u[1] * w) + ' ' + (by - u[0] * w) + ' Z' }, cls.replace('bd-', 'bd-dot-'));
}

// 玻璃件（透镜、三棱镜）：淡蓝玻璃底，一道白色高光，墨线外轮廓。镜体要淡，光线才是最醒目的。
// sh = 高光的 [起点, 终点]，r 是高光圆弧半径（0 画直线），sweep 是圆弧方向。
function optGlass(parent, d, sh, r, sweep) {
  svgEl(parent, 'path', { d: d }, 'bd-glass-dense');
  shine(parent, 'M ' + sh[0].join(' ') + (r ? ' A ' + r + ' ' + r + ' 0 0 ' + sweep + ' ' : ' L ') + sh[1].join(' '), 7);
  svgEl(parent, 'path', { d: d }, 'bd-glass');
}

// 透镜：竖直放置。(x, y) 是光心。
// opts = { type: 'convex' | 'concave', height（默认 360）, f（焦距，像素，默认 160）, schematic（画成两端带箭头的竖线，默认 false）,
//          showFoci（在主光轴上标 F、2F，默认 false）, axis（[x0, x1]，画主光轴，教材用点画线）,
//          mount（放在光具座支架上时传 true：镜体下端画一段金属镜座，底面就是透镜底端，插在 holder 返回的 top 上；默认 false） }。
// 实物形状：凸透镜中间厚、边缘薄；凹透镜中间薄、边缘厚。示意画法：凸透镜两端箭头朝外，凹透镜两端箭头朝内。
// 人教版八年级上册两侧焦点都标 F、两侧二倍焦距点都标 2F，光心标 O。凹透镜的 F 是虚焦点，位置同样标出。
// 返回 { center, F: [左, 右], F2: [左, 右], top, bottom }。
function lens(parent, x, y, opts) {
  var h = opts.height || 360, f = opts.f || 160, top = y - h / 2, bot = y + h / 2, convex = opts.type !== 'concave', half = 8;   // half：光心处半厚度，O 标在它左侧
  if (opts.schematic) {
    svgEl(parent, 'line', { x1: x, y1: top, x2: x, y2: bot }, 'bd-main bd-focus bd-subject');
    var s = convex ? 1 : -1;   // 凸透镜箭头尖在端点朝外，凹透镜箭头尖在端点朝内
    [[top, -1], [bot, 1]].forEach(function (e) {
      var tipY = e[0], wingY = e[0] - e[1] * s * 26;
      svgEl(parent, 'path', { d: 'M ' + (x - 22) + ' ' + wingY + ' L ' + x + ' ' + tipY + ' L ' + (x + 22) + ' ' + wingY }, 'bd-main bd-focus bd-subject');
    });
  } else if (convex) {
    var t = Math.max(12, h * 0.1), r = (h * h / 4 + t * t) / (2 * t);   // t：中心半厚度，中心总厚约 0.2 × 镜高（教材比例）
    half = t;
    // 玻璃：淡蓝底、墨线轮廓，左镜面内侧上半段一道高光（左镜面圆心在 (x − t + r, y)）
    var cl = x - t + r, ri = r - 12;
    optGlass(parent, 'M ' + x + ' ' + top + ' A ' + r + ' ' + r + ' 0 0 1 ' + x + ' ' + bot + ' A ' + r + ' ' + r + ' 0 0 1 ' + x + ' ' + top + ' Z',
      [-0.32, -0.08].map(function (k) { return [cl - Math.sqrt(ri * ri - h * h * k * k), y + h * k]; }), ri, 0);
  } else {
    var te = h * 0.13, tc = 8, sg = te - tc, rc = (h * h / 4 + sg * sg) / (2 * sg);   // te：边缘半厚度，边缘总厚约 0.26 × 镜高（教材比例）；tc：中心半厚度
    // 高光贴着左镜面内侧（左镜面圆心在 (x − tc − rc, y)），只画到中间变薄之前
    var cc = x - tc - rc, re = rc + 10;
    optGlass(parent, 'M ' + (x - te) + ' ' + top + ' H ' + (x + te) + ' A ' + rc + ' ' + rc + ' 0 0 0 ' + (x + te) + ' ' + bot +
      ' H ' + (x - te) + ' A ' + rc + ' ' + rc + ' 0 0 0 ' + (x - te) + ' ' + top + ' Z',
      [-0.4, -0.18].map(function (k) { return [cc + Math.sqrt(re * re - h * h * k * k), y + h * k]; }), re, 1);
  }
  if (opts.mount && !opts.schematic) {   // 镜座高 16，包住镜体最下面一段：凸透镜是宽 14 的短颈，比套筒细，像插进套筒；凹透镜是包住整条下边的槽
    var cw = convex ? 7 : te + 4;
    artDefs(parent);
    svgEl(parent, 'rect', { x: x - cw, y: bot - 16, width: 2 * cw, height: 16, rx: 2 }, 'bd-roa-tube');
  }
  if (opts.axis) svgEl(parent, 'line', { x1: opts.axis[0], y1: y, x2: opts.axis[1], y2: y }, 'bd-aux bd-guide bd-roa-axis');   // 点画线，画在镜体之后，主光轴穿过透镜
  var F = [[x - f, y], [x + f, y]], F2 = [[x - 2 * f, y], [x + 2 * f, y]];
  if (opts.showFoci) {
    svgEl(parent, 'circle', { cx: x, cy: y, r: 8 }, 'bd-dot-subject');
    svgEl(parent, 'text', { x: x - half - 10, y: y + 48, 'text-anchor': 'end' }, 'bd-label', 'O');   // 标在左下：物体在左上时，过光心的光线走右下
    [[F, 'F'], [F2, '2F']].forEach(function (g) {
      g[0].forEach(function (p) {
        svgEl(parent, 'circle', { cx: p[0], cy: p[1], r: 8 }, 'bd-dot-subject');
        svgEl(parent, 'text', { x: p[0] - 10, y: p[1] + 48, 'text-anchor': 'end' }, 'bd-label', g[1]);   // 左下：过焦点的光线从左上穿到右下，左下空着
      });
    });
  }
  return { center: [x, y], F: F, F2: F2, top: [x, top], bottom: [x, bot] };
}

// 物体和像：主光轴上竖立的箭头，教材光路图里的 AB、A′B′。(x, y) 是箭头在主光轴上的脚点。
// opts = { height（带符号，正值向上；倒立的像传负值）, virtual（虚像：虚线，默认 false）, cls（默认物体 'bd-subject'，像传 'bd-compare'）,
//          label（标在箭头顶端外侧，如 'A'、'A′'，省略不标） }。
// 物体和像总和几条光线同屏：箭杆、箭头与 ray(…, { focus: false }) 同一档（lensRays 的光线就是这一档）；虚像只把箭杆画成虚线，箭头仍是实心（教材画法）。
// 字母先试顶端外侧（正立在上、倒立在下），压着同一个 parent 里已画的直线（光线、虚线、主光轴）或文字时，换到离顶端最近的空位。
// 所以先画 lensRays 和透镜，再画物体和像。
// 返回 { tip: 箭头顶端 [x, y], foot: [x, y] }。
function objectArrow(parent, x, y, opts) {
  var h = opts.height, cls = opts.cls || 'bd-subject', tipY = y - h, dir = h >= 0 ? 1 : -1, L = Math.min(28, Math.abs(h) * 0.5);
  if (Math.abs(h) < 1) return { tip: [x, y], foot: [x, y] };
  svgEl(parent, 'line', { x1: x, y1: y, x2: x, y2: tipY + dir * L * 0.78 }, 'bd-main ' + cls + (opts.virtual ? ' bd-dash' : ''));   // 箭杆画到箭头尾部的凹口
  optHead(parent, [x, tipY], [0, -dir], L, cls);
  if (opts.label) optLabelNear(parent, [x, tipY], [x, dir > 0 ? tipY - 27 : tipY + 37], opts.label);
  return { tip: [x, tipY], foot: [x, y] };
}

// 在点 p 旁写字母：先试 home（文字中心），压线或压字时取离 p 最近的空位。线取 parent 的直接子元素里的 line 和只含 M、L 的 path。
function optLabelNear(parent, p, home, s) {
  var t = optText(parent, { x: home[0], y: home[1] + 11, 'text-anchor': 'middle' }, s);
  var W = textWidth(t, String(s).length * 20), H = 32, segs = [], boxes = [];
  [].forEach.call(parent.children, function (el) {
    if (el === t) return;
    if (el.tagName === 'line') segs.push([[+el.getAttribute('x1'), +el.getAttribute('y1')], [+el.getAttribute('x2'), +el.getAttribute('y2')]]);
    else if (el.tagName === 'path' && /^[MLZ\d\s.,eE+-]+$/.test(el.getAttribute('d') || '')) {
      var pts = [], first = null, re = /([MLZ])([^MLZ]*)/g, m;
      while ((m = re.exec(el.getAttribute('d')))) {
        var n = m[2].trim().split(/[\s,]+/).map(Number);
        if (m[1] === 'M') { first = [n[0], n[1]]; pts = [first]; }
        else if (m[1] === 'L') { var q = [n[0], n[1]]; segs.push([pts[pts.length - 1], q]); pts.push(q); }
        else if (first) segs.push([pts[pts.length - 1], first]);
      }
    } else if (el.tagName === 'text') {
      try { var bb = el.getBBox(); if (bb.width) boxes.push([bb.x, bb.y, bb.x + bb.width, bb.y + bb.height]); } catch (e) { /* 未渲染 */ }
    }
  });
  function ok(c) {
    var b = [c[0] - W / 2 - 6, c[1] - H / 2 - 4, c[0] + W / 2 + 6, c[1] + H / 2 + 4];
    return segs.every(function (g) { return !optSegHitsBox(g[0], g[1], b); }) && boxes.every(function (o) { return o[2] < b[0] || o[0] > b[2] || o[3] < b[1] || o[1] > b[3]; });
  }
  function gap(c) { var dx = Math.max(c[0] - W / 2 - p[0], 0, p[0] - c[0] - W / 2), dy = Math.max(c[1] - H / 2 - p[1], 0, p[1] - c[1] - H / 2); return Math.hypot(dx, dy); }
  var c = home;
  if (!ok(home)) {
    var cands = [];
    for (var r = 12; r <= 150; r += 6) for (var a = 0; a < 360; a += 15) cands.push([p[0] + r * Math.cos(a * Math.PI / 180), p[1] + r * Math.sin(a * Math.PI / 180)]);
    cands.sort(function (u, v) { return gap(u) - gap(v); });
    c = cands.find(ok) || home;
  }
  t.setAttribute('x', c[0]); t.setAttribute('y', c[1] + 11);
  return c;
}

// 图中字母：开头的单个字母（A、A′、i、r）照教材用斜体衬线，其余（「 = 40°」、中文）用 .bd-label 原样。返回 text 元素。
function optText(parent, attrs, s) {
  var t = svgEl(parent, 'text', attrs, 'bd-label'), m = /^([A-Za-z\u03b1-\u03c9])([\s\S]*)$/.exec(String(s));
  if (!m) { t.textContent = s; return t; }
  svgEl(t, 'tspan', { style: 'font-style: italic' }, 'bd-var', m[1]);
  if (m[2]) svgEl(t, 'tspan', {}, null, m[2]);
  return t;
}

// 透镜的三条特殊光线（教材光路图）。(x, y) 是光心。
// opts = { type: 'convex' | 'concave', f（焦距，像素）, object（物体顶端 [x, y]，在透镜左侧）, image（像的顶端 [x, y]，由页面的 model 算出；
//          没有像时省略，如物体在焦点上）, height（透镜高度，与 lens 相同；给出时，落在镜体以外的第 ③ 条光线不画）, extent（光线向右画到的横坐标，默认透镜右侧 2.4f，实像更远时画过像 120）, rays（画哪几条，默认 [1, 2, 3]） }。
// 凸透镜：① 平行于主光轴 → 过右焦点；② 过光心不改方向；③ 过左焦点（物体在焦点内时是「好像从左焦点射来」）→ 平行于主光轴。
// 凹透镜：① 平行于主光轴 → 反向延长线过左焦点；② 过光心；③ 射向右焦点 → 平行于主光轴。
// 实际光线是实线带箭头。虚线先画、实线压在上面：折射光线的反向延长线与光线同色、更细的短划虚线（教材 5.2-7），画到虚像（凹透镜 ① 画到左焦点，虚像在这段上）；
// 作图用的辅助线（物体到左焦点、凹透镜 ③ 射向右焦点的延长）是灰色细虚线。② 的反向延长线与入射光线重合，只画超出物体的那段。
// 返回 { hits: 三条光线在透镜上的点 }。
function lensRays(parent, x, y, opts) {
  var f = opts.f, o = opts.object, img = opts.image, X1 = opts.extent || Math.max(x + 2.4 * f, img && img[0] > x ? img[0] + 120 : 0), convex = opts.type !== 'concave', which = opts.rays || [1, 2, 3], hits = [];
  var virt = img && img[0] < x, dashes = [], solids = [];
  function lineTo(p, q, xEnd) { var k = (q[1] - p[1]) / (q[0] - p[0]); return [xEnd, p[1] + k * (xEnd - p[0])]; }   // 过 p、q 的直线在 xEnd 处的点
  function dist(p, q) { return Math.hypot(p[0] - q[0], p[1] - q[1]); }
  which.forEach(function (n) {
    var hit, out;
    if (n === 1) {
      hit = [x, o[1]]; out = lineTo(hit, convex ? [x + f, y] : [x - f, y], X1);
      if (!convex) dashes.push([hit, [x - f, y], 'bd-observe']);
      else if (virt) dashes.push([hit, img, 'bd-observe']);
    }
    if (n === 2) {
      hit = [x, y]; out = lineTo(o, hit, X1);
      if (virt && dist(img, hit) > dist(o, hit) + 1) dashes.push([o, img, 'bd-observe']);
    }
    if (n === 3) {
      if (convex && Math.abs(o[0] - (x - f)) < 1) return;   // 物体在焦点上，这条光线不存在
      hit = lineTo(convex ? [x - f, y] : [x + f, y], o, x); out = [X1, hit[1]];
      if (opts.height && Math.abs(hit[1] - y) > opts.height / 2 - 8) return;   // 打在镜体以外：教材只画打在透镜上的光线，前两条已能确定像
      if (convex && o[0] > x - f) dashes.push([[x - f, y], o, 'bd-guide']);   // 物体在焦点内：好像从左焦点射来
      if (!convex) dashes.push([hit, [x + f, y], 'bd-guide']);
      if (virt) dashes.push([hit, img, 'bd-observe']);
    }
    hits.push(hit);
    solids.push([n, hit, out]);
  });
  dashes.forEach(function (d) { ray(parent, d[0][0], d[0][1], { points: [d[1]], virtual: true, cls: d[2] }); });
  // 每段一个箭头，三条光线的箭头前后错开。箭头中心离光心、焦点、2F、它们的字母、物体、像和已画的箭头 60 以上，
  // 离别的光线和虚线 30 以上（同一直线上的不算），箭尖离段的两端 22 以上；短于 3 个箭头长的段，箭头固定在中点。
  // 都做不到时取最空的位置；挨着的那条光线已经带箭头时（两条入射光线夹角太小）这一段不画箭头，只让一条带箭头。
  var AL = 28, keep = [o].concat(img ? [img] : []), lines = dashes.map(function (d) { return { p: d[0], q: d[1] }; });
  [-2, -1, 0, 1, 2].forEach(function (k) { keep.push([x + k * f, y], [x + k * f - (k ? 24 : 60), y + 36]); });   // 点和标在左下的字母
  solids.forEach(function (r) { lines.push({ p: o, q: r[1] }, { p: r[1], q: r[2] }); });
  function toSeg(c, l) {   // 点 c 到线段 l 的距离
    var dx = l.q[0] - l.p[0], dy = l.q[1] - l.p[1], t = Math.max(0, Math.min(1, ((c[0] - l.p[0]) * dx + (c[1] - l.p[1]) * dy) / (dx * dx + dy * dy || 1)));
    return dist(c, [l.p[0] + dx * t, l.p[1] + dy * t]);
  }
  function seg(l, k0, hi) {   // hi：箭头可到的比例上限（实像时停在像之前）
    var p = l.p, q = l.q, len = dist(p, q), lo = (AL + 8) / len, top = hi - lo, ux = (q[0] - p[0]) / len, uy = (q[1] - p[1]) / len;
    var others = lines.filter(function (m) {   // 不在这条直线上的别的线
      return [m.p, m.q].some(function (z) { return Math.abs((z[0] - p[0]) * uy - (z[1] - p[1]) * ux) > 2; });
    });
    var ts = len < 3 * AL ? [0.5] : [0, 40, -40, 80, -80, 120, -120, 160, -160].map(function (d) { return Math.max(lo, Math.min(top, k0 + d / len)); });
    var best = null;
    ts.forEach(function (t) {
      var c = [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
      var pd = Math.min.apply(null, keep.map(function (z) { return dist(z, c); })), near = null, ld = Infinity;
      others.forEach(function (m) { var e = toSeg(c, m); if (e < ld) { ld = e; near = m; } });
      var score = Math.min(pd / 60, ld / 30, 1);
      if (!best || score > best.score + 1e-6) best = { t: t, c: c, score: score, ld: ld, near: near };
    });
    if (len >= 56 && best.ld < 30 && best.near.arrow) { svgEl(parent, 'path', { d: 'M ' + p.join(' ') + ' L ' + q.join(' ') }, 'bd-main bd-observe'); return; }
    ray(parent, p[0], p[1], { points: [q], arrowAt: best.t, focus: false });
    if (len >= 56) { keep.push(best.c); l.arrow = true; }
  }
  solids.forEach(function (r, i) {
    var k = [0, 0.5, 0.3, 0.7][r[0]], real = img && img[0] > x;   // 实像：折射光线的箭头放在透镜和像之间，不挤到会聚点
    var h = real ? dist(r[1], img) / dist(r[1], r[2]) : 1, n = dashes.length + 2 * i;
    seg(lines[n], k, 1);
    seg(lines[n + 1], (real ? k : k - 0.05) * h, h);
  });
  return { hits: hits };
}

// 平面镜：(x, y) 是镜面中点。
// opts = { length（默认 400）, angle（镜面与水平方向的夹角，度，逆时针为正，默认 0）, side（反射面朝向：'up' | 'down' | 'left' | 'right'，
//          默认镜面接近水平时 'up'，接近竖直时 'left'） }。
// 镜体照教材画成浅蓝玻璃窄条，反射面在 a→b 上，背面画短斜线。
// 返回 { a, b, normal(t) }：a、b 是两端点；normal(t) 取 a→b 上比例 t（0…1）处的点，返回 { point, dir }，dir 是指向反射面一侧的单位法向量，页面用它画法线（虚线）。
function planeMirror(parent, x, y, opts) {
  var L = opts.length || 400, ang = (opts.angle || 0) * Math.PI / 180, ux = Math.cos(ang), uy = -Math.sin(ang);
  var side = opts.side || (Math.abs(uy) < 0.71 ? 'up' : 'left');
  var want = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] }[side];
  var nx = uy, ny = -ux;   // 镜面方向逆时针转 90°
  if (nx * want[0] + ny * want[1] < 0) { nx = -nx; ny = -ny; }
  var a = [x - ux * L / 2, y - uy * L / 2], b = [x + ux * L / 2, y + uy * L / 2];
  // 镜体在本地坐标里画：x 轴沿 a→b，反射面在 y = 0（光线在这里反射），f 是反射面在本地 y 的哪一侧，镜体厚 T 在背面一侧。
  // 背面短斜线从镜体背面再往外 14、斜 45°，间隔 24，整排在镜长内居中，两端不伸出镜体。
  var f = -nx * uy + ny * ux > 0 ? 1 : -1, T = 14, gap = 24, n = Math.max(1, Math.floor((L - 14 - 8) / gap) + 1), x0 = -L / 2 + (L - (n - 1) * gap - 14) / 2 + 14;
  var g = svgEl(parent, 'g', { transform: 'translate(' + x + ',' + y + ') rotate(' + Math.atan2(uy, ux) * 180 / Math.PI + ')' });
  for (var k = 0; k < n; k++) { var s = x0 + k * gap; svgEl(g, 'line', { x1: s, y1: -f * T, x2: s - 14, y2: -f * (T + 14) }, 'bd-ink bd-thin'); }
  var body = { x: -L / 2, y: f > 0 ? -T : 0, width: L, height: T };
  svgEl(g, 'rect', body, 'bd-glass-dense');
  var e0 = a[0] + a[1] <= b[0] + b[1] ? -L / 2 + 14 : L / 2 - 14 - L * 0.3;   // 一道高光，放在偏左上的一端
  shine(g, 'M ' + e0 + ' ' + (-f * T / 2) + ' H ' + (e0 + L * 0.3), 3);
  svgEl(g, 'rect', body, 'bd-glass');
  return {
    a: a, b: b,
    normal: function (t) { return { point: [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], dir: [nx, ny] }; }
  };
}

// 蜡烛：(x, y) 是蜡烛底面中心。照人教版八上的粉红色圆柱蜡烛画：平顶、烛芯伸进焰心，火焰上尖下圆。
// opts = { height（烛身高度，默认 160）, flame（火焰高度，默认 70；光具座实验里烛焰是物体，取 100 以上，屏上的像才看得清） }。烛身宽 44。
// 火焰中心在底面上方 height + (flame + 6) / 2，焰尖在 height + flame：页面让火焰中心对准主光轴时，底面 y = 主光轴 y + height + (flame + 6) / 2。
// 成像实验里烛焰是物体：返回 { tip: 焰尖（物体顶端）, flame: 火焰中心（与光心、光屏中心对齐）, top: 烛身顶面中心 }。
function candle(parent, x, y, opts) {
  var H = opts.height || 160, F = opts.flame || 70, k = F / 70, top = y - H, base = top - 6, tipY = top - F;
  art(parent, 'flame', x, base, { scale: k });     // 光晕、外焰、内焰，高 70 × k。先画：光晕落在烛身后面，烛身和墨线不被染色
  svgEl(parent, 'path', { d: 'M ' + (x - 22) + ' ' + top + ' V ' + (y - 4) + ' Q ' + (x - 22) + ' ' + y + ' ' + (x - 18) + ' ' + y +
    ' H ' + (x + 18) + ' Q ' + (x + 22) + ' ' + y + ' ' + (x + 22) + ' ' + (y - 4) + ' V ' + top }, 'bd-roa-wax');   // 烛身：只描两侧和底边，上边由顶面椭圆盖住
  art(parent, 'candle-top', x, top).front();      // 顶面，再画烛芯，烛芯伸进焰心
  return { tip: [x, tipY], flame: [x, (tipY + base) / 2], top: [x, top] };
}

// 光屏：白色硬纸板屏（教材：「一块白色的硬纸板作为屏」）。(x, y) 是屏板底边中心，通常放在 holder 返回的 top 上。
// opts = { height（屏板高度，默认 300）, spot（{ y, r, sharp }：侧视时屏上光斑的中心纵坐标、半高，sharp 为 true 画亮的实心光斑，false 画淡的光斑）,
//          image（{ y, h, sharp }：改画正面，屏上显示烛焰的像；h 为像高，负值表示倒立，sharp 为 false 时像的边缘散开；看光具座实验时用它，不用 spot） }。
// 侧视屏板厚 20，下沿由夹座夹住；正面屏板宽 0.7 × height，下沿压一整条铁压条。
// 光斑或像有一部分落在屏外时只画屏上的光斑（像照画），返回 off: true（像不完整），页面提示调高度。
// 返回 { center, top, bottom, off }。
var optScreenN = 0;   // 光屏裁剪区的编号，同一页几块光屏不撞 id
function lightScreen(parent, x, y, opts) {
  var H = opts.height || 300, top = y - H, off = false, im = opts.image;
  if (im) {   // 正面：白屏上画烛焰的像，形状同蜡烛的火焰，倒立时上下翻转
    var W = H * 0.7;
    svgEl(parent, 'rect', { x: x - W / 2, y: top, width: W, height: H - 6, rx: 3 }, 'bd-device');
    var hh = Math.abs(im.h), inv = im.h < 0 ? -1 : 1, t0 = im.y - inv * hh / 2, t1 = im.y + inv * hh / 2, w = hh * 18 / 70;   // t0 焰尖，t1 焰底，w 半宽
    off = Math.min(t0, t1) < top || Math.max(t0, t1) > y - 12 || w > W / 2;
    if (hh >= 1) {   // 像只落在屏面上：超出屏板的部分裁掉
      var id = 'bd-roa-screen-' + (++optScreenN), cp = svgEl(parent, 'clipPath', { id: id });
      svgEl(cp, 'rect', { x: x - W / 2 + 1.5, y: top + 1.5, width: W - 3, height: H - 13.5, rx: 1.5 });   // 内缩半个描边宽：像不压屏板的墨线
      var g = svgEl(svgEl(parent, 'g', { 'clip-path': 'url(#' + id + ')' }), 'g', { transform: 'translate(' + x + ',' + t1 + ') scale(1,' + inv + ')' }, im.sharp ? null : 'bd-roa-blur');
      art(g, 'flame-image', 0, 0, { scale: hh / 70 });
    }
    svgEl(parent, 'rect', { x: x - W / 2 - 4, y: y - 12, width: W + 8, height: 12, rx: 2 }, 'bd-iron');   // 底部压条
    return { center: [x, top + H / 2], top: [x, top], bottom: [x, y], off: off };
  }
  svgEl(parent, 'rect', { x: x - 10, y: top, width: 20, height: H - 8, rx: 2 }, 'bd-device');   // 侧视：屏板，下沿伸进夹座
  var sp = opts.spot;
  if (sp) {
    var y0 = sp.y - sp.r, y1 = sp.y + sp.r;
    off = y0 < top || y1 > y - 16;
    y0 = Math.max(y0, top + 4); y1 = Math.min(y1, y - 20);   // 只画在屏面上
    if (y1 > y0) svgEl(parent, 'rect', { x: x - 6, y: y0, width: 12, height: y1 - y0, rx: Math.min(6, (y1 - y0) / 2) }, sp.sharp ? 'bd-dot-observe' : 'bd-roa-spot');
  }
  art(parent, 'screen-clamp', x, y);
  return { center: [x, top + H / 2], top: [x, top], bottom: [x, y], off: off };
}

// 光具座：照人教版八上图 5.3-2，灰色金属导轨，看得到窄窄的顶面和印刻度的正面，两端各一对八字铁脚。
// (x, y) 是 0 cm 刻度线与导轨正面上边缘的交点；顶面在它上方 12，支架的底座就压在这条边上。
// opts = { length（厘米数，默认 100）, unit（每厘米的设计像素，默认 12） }。
// 分度值 1 cm，5 cm 中长线，每 10 cm 标数字。「cm」照教材写在 0 旁边；unit 小于 10 时那里放不下，写在最后一个数字后面。画布宽 1440 时 100 cm 只放得下 unit ≤ 12；unit 不小于 6，保证 10 cm 一个数字不挤。
// 返回 { x: 厘米换算成横坐标, cm: 横坐标换算成厘米 }。
function opticalBench(parent, x, y, opts) {
  var u = opts.unit || 12, L = opts.length || 100, atZero = u >= 10, x0 = x - 24, x1 = x + L * u + (atZero ? 40 : 72);
  function X(cm) { return x + cm * u; }
  artDefs(parent);
  [x0 + 48, x1 - 48].forEach(function (lx) { art(parent, 'bench-foot', lx, y + 64); });   // 两端八字脚，高 118，脚底不超出导轨两端
  svgEl(parent, 'rect', { x: x0, y: y - 12, width: x1 - x0, height: 76, rx: 3 }, 'bd-roa-rail');   // 导轨：顶面 12、正面 64
  svgEl(parent, 'rect', { x: x0 + 1.5, y: y - 10.5, width: x1 - x0 - 3, height: 10.5 }, 'bd-roa-rail-top');
  svgEl(parent, 'line', { x1: x0, y1: y, x2: x1, y2: y }, 'bd-ink bd-thin');
  for (var i = 0; i <= L; i++) {
    var len = i % 10 === 0 ? 24 : i % 5 === 0 ? 16 : 10;
    svgEl(parent, 'line', { x1: X(i), y1: y, x2: X(i), y2: y + len }, 'bd-scale' + (i % 10 === 0 ? ' bd-scale-major' : ''));
    if (i % 10 === 0) svgEl(parent, 'text', { x: X(i), y: y + 54, 'text-anchor': 'middle' }, 'bd-label bd-tick bd-roa-plain', String(i));
  }
  svgEl(parent, 'text', { x: atZero ? x + 14 : X(L - L % 10) + 30, y: y + 54 }, 'bd-label bd-tick bd-roa-plain', 'cm');
  return { x: X, cm: function (px) { return (px - x) / u; } };
}

// 支架：照人教版八上图 5.3-2，金属细立杆，下端套环和圆底座压在导轨上，上端套筒托住器材。
// (x, y) 是底座底边中心，放在导轨正面上边缘；底座下一小段蓝色标线对准刻度读位置。
// opts = { height（导轨上边缘到立杆顶的高度，默认 200；不足 60 时不画上端套筒） }。
// 透镜：height = 导轨 y − (主光轴 y + 透镜 height / 2)；蜡烛、光屏：立杆顶就是它们的锚点。
// 返回 { top: 立杆顶点 }。
function holder(parent, x, y, opts) {
  var H = opts.height || 200, top = y - H;
  artDefs(parent);
  svgEl(parent, 'rect', { x: x - 5, y: top, width: 10, height: Math.max(0, H - 20) }, 'bd-roa-tube');   // 立杆，下端插进套环
  art(parent, 'holder', x, y);                     // 套环、圆底座
  if (H >= 60) art(parent, 'holder-sleeve', x, top);   // 上端套筒
  svgEl(parent, 'line', { x1: x, y1: y + 1, x2: x, y2: y + 26 }, 'bd-ink bd-roa-index');   // 读数标线
  return { top: [x, top] };
}

// 三棱镜：正三角形截面。(x, y) 是三角形中心。
// opts = { size（边长，默认 260）, angle（逆时针旋转角，度，默认 0 即顶角朝上）,
//          spectrum（{ from: [x, y] 出射点, x: 光屏横坐标, top, bottom：色带在光屏上的上下端 }） }。
// 色散：白光经三棱镜偏向底边，红光偏折最小、紫光最大，顶角朝上时从上到下依次是红橙黄绿蓝靛紫。
// from 取在出射的侧面上（顶角朝上时是右侧面），色带从这一点散开。整条光带偏向底边，红光也明显偏折：以入射白光的方向为准，
// 红光向底边偏约 35°，紫光约 45°（玻璃棱镜偏 35°–50°；真实的红紫只差 1°–2°，示意时放大到 10° 左右，不要张成大扇形）。
// 入射白光与水平方向的夹角为 α（向下为正，斜向上射入时为负）时，top = from[1] + (x − from[0]) · tan(α + 35°)，bottom = from[1] + (x − from[0]) · tan(α + 45°)。
// 棱镜里的光线和入射白光由页面用 ray() 画：白光在入射面向底边偏折，再直线到 from。每条色带高度不小于 48 时在 spectrum.x 右侧 56 处标颜色名（留出光屏的宽度）。色带只在这里用颜色本身表达内容，所以直接写填充色。
// 返回 { vertices: [顶点, 左下, 右下]（旋转前的叫法） }。
function prism(parent, x, y, opts) {
  var a = opts.size || 260, R = a / Math.sqrt(3), rot = (opts.angle || 0) * Math.PI / 180, vs = [];
  [90, 210, 330].forEach(function (deg) {
    var t = deg * Math.PI / 180 + rot;
    vs.push([x + R * Math.cos(t), y - R * Math.sin(t)]);
  });
  var sp = opts.spectrum;
  if (sp) {
    var colors = ['#E53935', '#FB8C00', '#FDD835', '#43A047', '#1E88E5', '#3949AB', '#8E24AA'], names = '红橙黄绿蓝靛紫', bh = (sp.bottom - sp.top) / 7;
    for (var i = 0; i < 7; i++) {
      var y0 = sp.top + i * bh;
      svgEl(parent, 'path', { d: 'M ' + sp.from[0] + ' ' + sp.from[1] + ' L ' + sp.x + ' ' + y0 + ' L ' + sp.x + ' ' + (y0 + bh) + ' Z', fill: colors[i], stroke: colors[i], 'stroke-width': 1, 'stroke-linejoin': 'round' });   // 同色细描边，相邻色带之间不露白缝
      if (bh >= 48) svgEl(parent, 'text', { x: sp.x + 56, y: y0 + bh / 2 + 15 }, 'bd-label', names[i]);
    }
  }
  // 高光：外法线最朝左上的那条边，向里收 16，取中间一段
  var best = -2, sh;
  for (var k = 0; k < 3; k++) {
    var p = vs[k], q = vs[(k + 1) % 3], mx = (p[0] + q[0]) / 2, my = (p[1] + q[1]) / 2, ox = mx - x, oy = my - y, on = Math.hypot(ox, oy), dot = -(ox + oy) / on;
    if (dot > best) {
      best = dot;
      var ix = -ox / on * 16, iy = -oy / on * 16;
      sh = [[p[0] + (q[0] - p[0]) * 0.3 + ix, p[1] + (q[1] - p[1]) * 0.3 + iy], [p[0] + (q[0] - p[0]) * 0.62 + ix, p[1] + (q[1] - p[1]) * 0.62 + iy]];
    }
  }
  optGlass(parent, 'M ' + vs[0].join(' ') + ' L ' + vs[1].join(' ') + ' L ' + vs[2].join(' ') + ' Z', sh, 0);
  return { vertices: vs };
}

// 眼睛：侧面线描的眼睛符号，标出观察者的位置（照人教版八上图 5.2-7）。(x, y) 是瞳孔中心的高度、眼睛前后的中点。
// opts = { dir: 'left' | 'right'（看的方向，默认 'left'） }。宽约 100、高约 127（眉毛在上方 89，下眼睑前端的小钩在下方 38）。
// 返回 { pupil: 瞳孔位置 }，页面把进入眼睛的光线画到这里。
function eye(parent, x, y, opts) {
  var s = opts.dir === 'right' ? 1 : -1;
  art(parent, 'eye', x, y, { flip: s < 0 });   // 眼白、眼睑、瞳孔、睫毛、眉毛，画的是朝右看
  svgEl(parent, 'circle', { cx: x + s * 25 - 3, cy: y - 11, r: 3, fill: '#FFFFFF' });   // 瞳孔高光，翻转后仍在左上
  return { pupil: [x + s * 35, y] };
}

// 角度标记：两条边之间画角弧，弧外的角平分线上写角度。(x, y) 是角的顶点（入射点）。弧比光线细一级，与光线同色。
// opts = { a, b（两条边上各取一点 [x, y]；反射、折射里 a 取光线上的点，b 取法线上的点）, label（如 'i = 40°'，不写只画弧）,
//          cls（弧的颜色类，与这条光线同色，默认 'bd-observe'）, r（弧半径，默认 64）,
//          key（false：不画同色短线，标签按字形大小贴在弧外 8–11 处，教材图上只写字母 i、r 时用；默认 true）, labelCls（标签文字的类；不写时开头的字母用斜体） }。
// 入射角、反射角、折射角都是光线与法线的夹角：b 取法线上的点，不取镜面上的点。夹角 90° 时画直角符号。
// 标签字用 --text-1，前面一段同色短线（.bd-key-*）表明是哪条光线的角；开头的字母照教材用斜体衬线：入射角 i，反射角、折射角都是 r；关掉短线时字母紧贴弧，靠位置表明是哪个角。
// 避让：同一个 parent 里先画的文字（光线名称、「法线」、先画的角度标签）、每个角的弧和两条边都要避开。标签放在离弧最近的空位：先看角平分线上紧贴弧外，
// 角窄、标签要退得远时放到 a 边外侧（远离 b 的一侧）弧端旁，从弧端（弧与 a 边的交点）引一条同色细线到标签，引线不穿过光线。
// 同顶点的两个角相互重叠时（如反射角和入、反射光线的夹角），后画的弧半径加 28；共用一条边时（法线两侧的入射角、反射角）后画的加 12，两段弧分得开。
// 返回 { deg: 夹角（度，0…180）, label: 标签中心 [x, y], radius: 弧半径 }。
function angleMark(parent, x, y, opts) {
  var cls = opts.cls || 'bd-observe', r = opts.r || 64, v = [x, y];
  function unit(p) { var dx = p[0] - x, dy = p[1] - y, n = Math.hypot(dx, dy) || 1; return [dx / n, dy / n]; }
  var ua = unit(opts.a), ub = unit(opts.b), cross = ua[0] * ub[1] - ua[1] * ub[0];
  var deg = Math.atan2(Math.abs(cross), ua[0] * ub[0] + ua[1] * ub[1]) * 180 / Math.PI;
  var bis = [ua[0] + ub[0], ua[1] + ub[1]], bn = Math.hypot(bis[0], bis[1]);
  bis = bn > 1e-6 ? [bis[0] / bn, bis[1] / bn] : [ua[1], -ua[0]];
  var me = { x: x, y: y, ua: ua, ub: ub, bis: bis, a: opts.a, b: opts.b };
  var marks = [].map.call(parent.querySelectorAll('.bd-angle'), function (el) { return JSON.parse(el.getAttribute('data-geom')); });
  for (var k = 0, bumped = true; bumped && k < 4; k++) {
    bumped = false;
    marks.forEach(function (m) {
      if (Math.hypot(m.x - x, m.y - y) >= 1 || Math.abs(m.r - r) >= 14) return;
      if (optInWedge(bis, m) || optInWedge(m.bis, me)) { r = m.r + 28; bumped = true; }
      else if (Math.abs(m.r - r) < 12 && [ua, ub].some(function (u) { return [m.ua, m.ub].some(function (w) { return u[0] * w[0] + u[1] * w[1] > 0.9998; }); })) { r = m.r + 12; bumped = true; }   // 共用一条边（如法线两侧的 i、r）：半径错开 12，两段弧不连成一段
    });
  }
  me.r = r;
  var g = svgEl(parent, 'g', { 'data-geom': JSON.stringify(me) }, 'bd-angle');
  if (Math.abs(deg - 90) < 0.5) {
    var q = r * 0.45;
    svgEl(g, 'path', { d: 'M ' + (x + ua[0] * q) + ' ' + (y + ua[1] * q) + ' L ' + (x + (ua[0] + ub[0]) * q) + ' ' + (y + (ua[1] + ub[1]) * q) + ' L ' + (x + ub[0] * q) + ' ' + (y + ub[1] * q) }, 'bd-aux ' + cls);
  } else if (deg >= 0.5) {
    svgEl(g, 'path', { d: 'M ' + (x + ua[0] * r) + ' ' + (y + ua[1] * r) + ' A ' + r + ' ' + r + ' 0 0 ' + (cross > 0 ? 1 : 0) + ' ' + (x + ub[0] * r) + ' ' + (y + ub[1] * r) }, 'bd-aux ' + cls);
  }
  if (!opts.label) return { deg: deg, label: v, radius: r };
  // 标签：角里是同色短线 28 + 间隔 8 + 文字；放到角外时由同色引线连到弧端，不画短线。高 40
  // key 为 false 时不画短线，只算字形：宽是字宽，高取字号的 0.7（小写字母和 ° 的高度），贴着弧放
  var tight = opts.key === false, key = tight ? null : svgEl(g, 'line', {}, cls.replace('bd-', 'bd-key-'));
  var t = opts.labelCls ? svgEl(g, 'text', {}, opts.labelCls, opts.label) : optText(g, {}, opts.label);
  var TW = textWidth(t, String(opts.label).replace(/[一-鿿]/g, 'xx').length * 18), W = tight ? TW : 36 + TW, H = tight ? 22 : 40, pad = tight ? 8 : 6;
  var boxes = [].filter.call(parent.querySelectorAll('text'), function (el) { return el !== t; }).map(function (el) {
    try { var bb = el.getBBox(); return bb.width ? [bb.x, bb.y, bb.x + bb.width, bb.y + bb.height] : null; } catch (e) { return null; }
  }).filter(Boolean);
  marks.push(me);
  function ok(c, W) {
    var b = [c[0] - W / 2 - pad, c[1] - H / 2 - pad, c[0] + W / 2 + pad, c[1] + H / 2 + pad];
    return boxes.every(function (o) { return o[2] < b[0] || o[0] > b[2] || o[3] < b[1] || o[1] > b[3]; }) &&
      marks.every(function (m) {
        var dx = Math.max(b[0] - m.x, 0, m.x - b[2]), dy = Math.max(b[1] - m.y, 0, m.y - b[3]);
        return Math.hypot(dx, dy) >= m.r && !optSegHitsBox([m.x, m.y], m.a, b) && !optSegHitsBox([m.x, m.y], m.b, b);
      });
  }
  function near(c, p, W) { return [Math.max(c[0] - W / 2, Math.min(p[0], c[0] + W / 2)), Math.max(c[1] - H / 2, Math.min(p[1], c[1] + H / 2))]; }   // 标签框上离 p 最近的点
  var spots = [], out = [], d, f, s = cross > 0 ? -1 : 1, pa = [x + ua[0] * r, y + ua[1] * r], step = tight ? 3 : 8;   // s：把 a 边向远离 b 的一侧转；pa：弧端
  for (d = r + 8; d <= r + 200; d += step) spots.push([x + bis[0] * d, y + bis[1] * d]);
  for (f = 10; f <= 100; f += 10) {
    var t2 = s * f * Math.PI / 180, u = [ua[0] * Math.cos(t2) - ua[1] * Math.sin(t2), ua[0] * Math.sin(t2) + ua[1] * Math.cos(t2)];
    for (d = r; d <= r + 160; d += 8) out.push([x + u[0] * d, y + u[1] * d]);
  }
  out.sort(function (p, q) { var e = near(p, pa, TW), h = near(q, pa, TW); return Math.hypot(e[0] - pa[0], e[1] - pa[1]) - Math.hypot(h[0] - pa[0], h[1] - pa[1]); });
  var nIn = spots.length;
  spots = spots.concat(out);
  // 取离弧最近的空位：平分线上量标签框到弧的空隙，角外量标签框到弧端的距离再加 40（要多画一条引线，角里稍远一些也先放角里）。窄角里长标签要退得很远，这时放到角外弧端旁
  var i = -1, cost = Infinity;
  spots.forEach(function (p, j) {
    if (!ok(p, j < nIn ? W : TW)) return;
    var e = j < nIn ? near(p, v, W) : near(p, pa, TW), gap = j < nIn ? Math.hypot(e[0] - x, e[1] - y) - r : Math.hypot(e[0] - pa[0], e[1] - pa[1]) + 40;
    if (gap < cost - 1e-6) { cost = gap; i = j; }
  });
  var c = spots[Math.max(0, i)];
  if (i >= nIn) {   // 放在角外：从弧端引一条同色细线到标签，看得出标的是哪个角
    var e = near(c, pa, TW);
    if (Math.hypot(e[0] - pa[0], e[1] - pa[1]) > 10) g.insertBefore(svgEl(g, 'line', { x1: pa[0], y1: pa[1], x2: e[0], y2: e[1] }, 'bd-aux ' + cls), key || t);
    if (key) g.removeChild(key);
    t.setAttribute('x', c[0] - TW / 2); t.setAttribute('y', c[1] + 11);
    return { deg: deg, label: c, radius: r };
  }
  if (key) { key.setAttribute('x1', c[0] - W / 2); key.setAttribute('y1', c[1]); key.setAttribute('x2', c[0] - W / 2 + 28); key.setAttribute('y2', c[1]); }
  t.setAttribute('x', c[0] - W / 2 + (key ? 36 : 0)); t.setAttribute('y', c[1] + 11);
  return { deg: deg, label: c, radius: r };
}
// 方向 u 是否严格落在角 m（m.ua 到 m.ub，小于 180°）里面。
function optInWedge(u, m) {
  var cm = m.ua[0] * m.ub[1] - m.ua[1] * m.ub[0], c1 = m.ua[0] * u[1] - m.ua[1] * u[0], c2 = u[0] * m.ub[1] - u[1] * m.ub[0];
  return Math.abs(cm) > 1e-6 && cm * c1 > 1e-6 && cm * c2 > 1e-6;
}
// 线段 p→q 是否穿过矩形 b = [x0, y0, x1, y1]（Liang–Barsky 裁剪）。
function optSegHitsBox(p, q, b) {
  var t0 = 0, t1 = 1, dx = q[0] - p[0], dy = q[1] - p[1], P = [-dx, dx, -dy, dy], Q = [p[0] - b[0], b[2] - p[0], p[1] - b[1], b[3] - p[1]];
  for (var i = 0; i < 4; i++) {
    if (P[i] === 0) { if (Q[i] < 0) return false; continue; }
    var t = Q[i] / P[i];
    if (P[i] < 0) { if (t > t1) return false; if (t > t0) t0 = t; } else { if (t < t0) return false; if (t < t1) t1 = t; }
  }
  return true;
}

// 激光笔：侧视。(x, y) 是出光口，笔身沿出光方向的反方向伸出，长 220、粗 24（照教材照片里细长的黑色激光笔）。
// opts = { angle（出光方向，度，逆时针为正，默认 0 朝右） }。黑色笔身，金属笔头和尾帽，红色按钮总在朝上的一侧。
// 光束不在这里画：页面用 ray() 从 tip 画到入射点。拖动点放在 grip 上（handle 加 ring），拖的时候按指针算 angle，出光口始终对准入射点。
// 返回 { tip: 出光口, grip: 笔身中点 }。
function laser(parent, x, y, opts) {
  var ang = (opts.angle || 0) * Math.PI / 180, c = Math.cos(ang), s = -Math.sin(ang);   // 出光方向，SVG 坐标
  artDefs(parent);
  // 本地坐标：x 轴沿出光方向，出光口在原点；朝左时上下翻转，按钮和高光仍在上方
  var g = svgEl(parent, 'g', { transform: 'translate(' + x + ',' + y + ') rotate(' + Math.atan2(s, c) * 180 / Math.PI + ') scale(1,' + (c < -1e-6 ? -1 : 1) + ')' });
  svgEl(g, 'rect', { x: -138, y: -17, width: 26, height: 7, rx: 3 }, 'bd-knob bd-knob-pos');           // 按钮，一半压在笔身下
  svgEl(g, 'rect', { x: -220, y: -11, width: 20, height: 22, rx: 4 }, 'bd-steel');                    // 尾帽
  svgEl(g, 'rect', { x: -204, y: -12, width: 172, height: 24, rx: 3 }, 'bd-iron');                    // 笔身
  svgEl(g, 'path', { d: 'M -34 -12 L -4 -8 V 8 L -34 12 Z' }, 'bd-steel');                          // 笔头
  svgEl(g, 'rect', { x: -10, y: -5, width: 4.5, height: 10, rx: 2 }, 'bd-dot-observe');             // 出光口，在笔头端面墨线以内
  shine(g, 'M -194 -5 H -44', 3);
  return { tip: [x, y], grip: [x - 110 * c, y - 110 * s] };
}
