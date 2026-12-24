/* 器材 · 电与磁：magnet（条形、蹄形磁体）、compassNeedle（小磁针）、fieldLines（磁感线、铁屑）、solenoid（通电螺线管）、electromagnet（电磁铁）、
 * relay（电磁继电器的构造）、conductorInField（磁场中的导体：受力和电磁感应）、motorCoil（直流电动机原理：线圈和换向器）。
 * 依赖 components.js 的 svgEl，art.js 的 art()、artDefs()、shine()、knob()、metalWire()、callouts()。约定见 instruments.md。
 * 配色按人教版九年级第二十章：N 极红、S 极蓝；磁感线、电流和受力箭头用焦点色，导体的运动方向用主体色。 */

// —— 磁场：磁体、螺线管返回的 field 都是这个形状，fieldLines、compassNeedle 用它算方向 ——
// field = { charges: [[x, y, q], …]（磁荷，N 正 S 负，按 1/r² 叠加）, bodies: [多边形, …]（磁感线进到这里就停）,
//           seeds: [折线, …]（N 极表面，磁感线从这里出发）, sinks: [折线, …]（S 极表面，从远处回到 S 极的磁感线从这里倒着找）,
//           straight: [[N 端点, S 端点], …]（直接画成直线的磁感线：蹄形磁体两臂之间）,
//           loops: [点, …]（从这一点向前、向后各走一段，连成一条从 N 极回到 S 极的闭合线：螺线管两侧一层套一层的线）,
//           guards: [[x0, y0, x1, y1, m], …]（画线时让开的筒身：离上下筒壁不到 3m 时，朝筒壁的分量逐渐减小，到 m 处减到 0；离两端不到 2m 的地方让得少，
//           线贴着筒身走到端口再拐进去，不从侧壁进出） }。

// 局部坐标 (u, v) 换到画布：绕 (x, y) 顺时针转 deg 度，sv 为 -1 时先上下翻转。
function magAxis(x, y, deg, sv) {
  var c = Math.cos(deg * Math.PI / 180), s = Math.sin(deg * Math.PI / 180);
  return function (u, v) { v *= sv || 1; return [x + u * c - v * s, y + u * s + v * c]; };
}

// 磁体的几何（不画）：desc = { shape: 'bar' | 'horseshoe', length, angle, flip }，画法和返回值见 magnet()。
function magGeom(x, y, desc) {
  var horse = desc.shape === 'horseshoe', L = desc.length || (horse ? 427 : 320), k = L / (horse ? 427 : 320);
  var P = magAxis(x, y, desc.angle || 0, horse && desc.flip ? -1 : 1), body = [], seed, charges = [], i, t;
  if (horse) {
    // 外轮廓：上臂外沿 → 弯头外弧 → 下臂外沿 → 下端面 → 下臂内沿 → 弯头内弧 → 上臂内沿
    body.push(P(0, -125 * k));
    for (t = -90; t >= -270; t -= 10) body.push(P((-302 + 125 * Math.cos(t * Math.PI / 180)) * k, 125 * Math.sin(t * Math.PI / 180) * k));
    body.push(P(0, 125 * k), P(0, 75 * k));
    for (t = 90; t <= 270; t += 10) body.push(P((-302 + 75 * Math.cos(t * Math.PI / 180)) * k, 75 * Math.sin(t * Math.PI / 180) * k));
    body.push(P(0, -75 * k));
    // 磁荷沿两臂末端 150 排开，两臂之间的磁感线才是平行的竖线（图 20.1-7 乙）
    for (i = 0; i < 6; i++) { var u = (-150 + i * 28) * k; charges.push(P(u, -100 * k).concat(1), P(u, 100 * k).concat(-1)); }
    // 两臂之间：一排等距的竖直线，从直臂中段排到端面（图 20.1-7 乙）；外侧和端面的线从 seeds 出发去找
    seed = [P(-220 * k, -125 * k), P(0, -125 * k), P(0, -75 * k)];
    var sink = [P(-220 * k, 125 * k), P(0, 125 * k), P(0, 75 * k)], straight = [];
    for (i = 0; i < 7; i++) { var us = (-226 + i * 35) * k; straight.push([P(us, -75 * k), P(us, 75 * k)]); }
    return { N: P(0, -100 * k), S: P(0, 100 * k), field: { charges: charges, bodies: [body], seeds: [seed], sinks: [sink], straight: straight }, box: magBox(body) };
  }
  var h = L / 2, T = L / 4.7 / 2;   // 条形磁体长厚比 4.7 : 1（图 20.1-7 甲）
  body = [P(-h, -T), P(h, -T), P(h, T), P(-h, T)];
  charges = [P(0.42 * L, 0).concat(1), P(-0.42 * L, 0).concat(-1)];
  seed = [P(0, -T), P(h, -T), P(h, T), P(0, T)];
  return { N: P(h, 0), S: P(-h, 0), field: { charges: charges, bodies: [body], seeds: [seed], sinks: [[P(0, -T), P(-h, -T), P(-h, T), P(0, T)]] }, box: magBox(body) };
}

function magBox(pts) {
  var xs = pts.map(function (p) { return p[0]; }), ys = pts.map(function (p) { return p[1]; });
  return [Math.min.apply(null, xs), Math.min.apply(null, ys), Math.max.apply(null, xs), Math.max.apply(null, ys)];
}

// 几个磁场源合成一个：src 是 magnet()、solenoid() 的返回值，或它们的数组。
function magMerge(src) {
  var list = Array.isArray(src) ? src : [src], F = { charges: [], bodies: [], seeds: [], sinks: [], straight: [], loops: [], guards: [] };
  list.forEach(function (s) {
    var f = s.field || s;
    ['charges', 'bodies', 'seeds', 'sinks', 'straight', 'loops', 'guards'].forEach(function (key) { F[key] = F[key].concat(f[key] || []); });
  });
  return F;
}

// 点 (px, py) 的磁场 [Bx, By]（只看方向和相对大小）。
function magField(F, px, py) {
  var bx = 0, by = 0;
  F.charges.forEach(function (c) {
    var dx = px - c[0], dy = py - c[1], r2 = dx * dx + dy * dy + 1, r3 = r2 * Math.sqrt(r2);
    bx += c[2] * dx / r3; by += c[2] * dy / r3;
  });
  return [bx, by];
}

function magInside(F, p) {
  return F.bodies.some(function (poly) {
    var inside = false;
    for (var i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      var a = poly[i], b = poly[j];
      if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) inside = !inside;
    }
    return inside;
  });
}

// 点到磁体的距离（在磁体里为 0）。
function magDist(F, p) {
  if (magInside(F, p)) return 0;
  var best = Infinity;
  F.bodies.forEach(function (poly) {
    for (var i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      var a = poly[j], b = poly[i], dx = b[0] - a[0], dy = b[1] - a[1], t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy || 1);
      t = Math.max(0, Math.min(1, t));
      best = Math.min(best, Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy));
    }
  });
  return best;
}

// 沿磁场方向（back 为真时逆着）走一条磁感线：从 p 出发，每步 3，走进磁体或 out(q) 为真就停。
// 返回 { pts, hit（停在磁体里）, null（停在磁场为零的点） }。
function magTrace(F, p, out, back) {
  var pts = [p], h = back ? -3 : 3, B0 = magField(F, p[0], p[1]), m0 = Math.hypot(B0[0], B0[1]);
  function dir(q) {
    var b = magField(F, q[0], q[1]), m = Math.hypot(b[0], b[1]);
    if (m < m0 * 2e-3) return null;
    (F.guards || []).forEach(function (r) {
      if (q[0] < r[0] || q[0] > r[2] || (q[1] >= r[1] && q[1] <= r[3])) return;
      var up = q[1] < r[1], dl = up ? r[1] - q[1] : q[1] - r[3], m = r[4];
      if (dl >= 3 * m || b[1] * (up ? 1 : -1) * h <= 0) return;
      var t = Math.max(0, Math.min(1, (dl - m) / (2 * m))), ex = Math.min(1, Math.min(q[0] - r[0], r[2] - q[0]) / (2 * m));   // 离筒壁越近、离端口越远，让得越多
      b[1] *= 1 - ex * ex * (3 - 2 * ex) * (1 - t * t * (3 - 2 * t));
    });
    m = Math.hypot(b[0], b[1]) || 1;
    return [b[0] / m, b[1] / m];
  }
  for (var i = 0; i < 1400; i++) {
    var d1 = dir(p); if (!d1) return { pts: pts, hit: false, null: true };   // 走到两个同名磁极之间磁场为零的点：这条线不画
    var d2 = dir([p[0] + d1[0] * h / 2, p[1] + d1[1] * h / 2]); if (!d2) return { pts: pts, hit: false, null: true };
    var q = [p[0] + d2[0] * h, p[1] + d2[1] * h];
    if (out(q)) break;
    pts.push(q); p = q;
    if (magInside(F, q)) return { pts: pts, hit: true };
  }
  return { pts: pts, hit: false };
}

// 磁极表面上按磁通量等分取 n 个起点（磁感线疏密和磁场强弱一致）。起点放在表面外 2 处；sign 为 -1 时取磁场朝里的 S 极表面。
function magSeeds(F, line, n, sign) {
  var samples = [], total = 0;
  for (var i = 0; i < line.length - 1; i++) {
    var a = line[i], b = line[i + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]), tx = (b[0] - a[0]) / len, ty = (b[1] - a[1]) / len;
    var nx = ty, ny = -tx, mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    if (magInside(F, [mid[0] + nx * 2, mid[1] + ny * 2])) { nx = -nx; ny = -ny; }   // 法线朝磁体外
    for (var s = 1; s < len; s += 2) {
      var p = [a[0] + tx * s + nx * 2, a[1] + ty * s + ny * 2], B = magField(F, p[0], p[1]), flux = Math.max(0, (sign || 1) * (B[0] * nx + B[1] * ny)) * 2;
      total += flux; samples.push([p, total]);
    }
  }
  var out = [], j = 0;
  for (var k = 0; k < n && total > 0; k++) {
    var goal = total * (k + 0.5) / n;
    while (j < samples.length - 1 && samples[j][1] < goal) j++;
    out.push(samples[j][0]);
  }
  return out;
}

// 折线 pts 在弧长比例 at 处的点和单位切向。
function magAlong(pts, at) {
  var L = 0, i;
  for (i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  var goal = L * at, acc = 0;
  for (i = 1; i < pts.length; i++) {
    var a = pts[i - 1], b = pts[i], d = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (acc + d >= goal && d > 0) { var r = (goal - acc) / d; return { p: [a[0] + (b[0] - a[0]) * r, a[1] + (b[1] - a[1]) * r], d: [(b[0] - a[0]) / d, (b[1] - a[1]) / d], len: L }; }
    acc += d;
  }
  return { p: pts[pts.length - 1], d: [1, 0], len: L };
}

// 实心三角箭头：尖在 p，指向单位向量 d，半长 a、半宽 w。
function magArrow(g, p, d, a, w, cls) {
  var bx = p[0] - d[0] * 2 * a, by = p[1] - d[1] * 2 * a;
  return svgEl(g, 'path', { d: 'M ' + p[0].toFixed(1) + ' ' + p[1].toFixed(1) + ' L ' + (bx - d[1] * w).toFixed(1) + ' ' + (by + d[0] * w).toFixed(1) +
    ' L ' + (bx + d[1] * w).toFixed(1) + ' ' + (by - d[0] * w).toFixed(1) + ' Z' }, cls);
}

// 带箭头的直线（电流、受力、运动方向）：从 p 到 q，箭头在 q，cls 是颜色后缀（'observe'、'subject'）。
// 箭头底下垫一圈白边，压在磁极块这类深色面上也看得清；small 为真时箭头小一号、白边窄，放进两根磁感线之间。
function magVector(g, p, q, cls, small) {
  var dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy), d = [dx / L, dy / L], a = small ? 9 : 13, back = small ? 14 : 20;
  var h1 = svgEl(g, 'line', { x1: p[0], y1: p[1], x2: q[0] - d[0] * back, y2: q[1] - d[1] * back }, 'bd-mag-halo'), h2 = magArrow(g, q, d, a, a, 'bd-mag-halo');
  if (small) [h1, h2].forEach(function (e) { e.setAttribute('style', 'stroke-width: 8px'); });
  svgEl(g, 'line', { x1: p[0], y1: p[1], x2: q[0] - d[0] * back, y2: q[1] - d[1] * back }, 'bd-main bd-focus bd-' + cls);
  magArrow(g, q, d, a, a, 'bd-dot-' + cls);
}

// 磁体：照人教版九年级图 20.1-7 画，N 极红、S 极蓝，两极上写 N、S（不随磁体转）。
// opts = { shape: 'bar'（条形，默认）| 'horseshoe'（蹄形）, length（条形全长，默认 320；蹄形从弯头外沿到端面，默认 427）,
//          angle（度，顺时针为正。条形：N 极朝向，0 朝右；蹄形：开口朝向，0 朝右）, flip（蹄形：N 极换到下臂，即 angle 方向看去的右臂）, letters（默认 true） }。
// (x, y)：条形是磁体中心；蹄形是两极端面中心连线的中点，这里是两极之间磁场最匀的地方，导体、线圈放这里。
// 返回 { N, S: 两极端面中心, field: 磁场（给 fieldLines、compassNeedle）, box: 外框 [x0, y0, x1, y1] }。
function magnet(parent, x, y, opts) {
  var horse = opts.shape === 'horseshoe', geo = magGeom(x, y, opts), L = opts.length || (horse ? 427 : 320), k = L / (horse ? 427 : 320);
  var a = opts.angle || 0, flip = horse && opts.flip;
  var g = svgEl(parent, 'g', { transform: 'rotate(' + (flip ? a + 180 : a) + ' ' + x + ' ' + y + ')' });
  art(g, horse ? 'magnet-horseshoe' : 'magnet-bar', x, y, { scale: k, flip: flip });
  // 一道高光：画在朝左上方的那条长边内侧，从靠左上的一端起
  var P = magAxis(x, y, a, flip ? -1 : 1), c = Math.cos(a * Math.PI / 180), s = Math.sin(a * Math.PI / 180);
  var sv = (s - c) * (flip ? -1 : 1) < 0 ? -1 : 1;    // 法线 (0, sv) 转过去后更朝左上的一侧
  var p0, p1;
  if (horse) { p0 = P(-290 * k, sv * 113 * k); p1 = P(-150 * k, sv * 113 * k); }
  else {
    var T = L / 4.7 / 2, su = c + s > 0 ? -1 : 1;
    p0 = P(su * (L / 2 - 14), sv * (T - 10)); p1 = P(su * (L / 2 - 14 - 0.34 * L), sv * (T - 10));
  }
  shine(parent, 'M ' + p0[0] + ' ' + p0[1] + ' L ' + p1[0] + ' ' + p1[1], 5);
  if (opts.letters !== false) {
    var at = horse ? [P(-34 * k, -100 * k), P(-34 * k, 100 * k)] : [P(L / 2 - 34, 0), P(-L / 2 + 34, 0)];
    svgEl(parent, 'text', { x: at[0][0], y: at[0][1] + 11, 'text-anchor': 'middle' }, 'bd-mag-letter', 'N');
    svgEl(parent, 'text', { x: at[1][0], y: at[1][1] + 11, 'text-anchor': 'middle' }, 'bd-mag-letter', 'S');
  }
  return geo;
}

// 磁场源的描述换成几何：{ shape: 'bar' | 'horseshoe' | 'solenoid', x, y, … 其余同 magnet()、solenoid() 的 opts }，x、y 不写时取 (x0, y0)。
function magDesc(d, x0, y0) {
  var x = d.x == null ? x0 : d.x, y = d.y == null ? y0 : d.y;
  return d.shape === 'solenoid' ? solGeom(x, y, d) : magGeom(x, y, d);
}

function magDrawDesc(root, d, x0, y0) {
  var x = d.x == null ? x0 : d.x, y = d.y == null ? y0 : d.y;
  return d.shape === 'solenoid' ? solenoid(root, x, y, d) : magnet(root, x, y, d);
}

// 0…1 的伪随机数，由坐标决定：同一参数每次画得一样。
function magHash(a, b) { var s = Math.sin(a * 12.9898 + b * 78.233) * 43758.5453; return s - Math.floor(s); }

// 铁屑：每条磁感线上每 21 放一根长约 11 的细短线，离磁体不到 18 的不放；和别的串上的短线不到 13 的也不放（先放离磁体远的），
// 所以靠近磁极时串越来越密，挤到一起之前就停住，不糊成一片。每串只留最长的一段连续短线，少于 3 根的整串不画。
// 线出到区域边界的那一头，最外一根正好收在边界上，各串外端齐在同一个椭圆上。lines = [{ pts, outer: 'start' | 'end' | null }]，返回画了几串。
function magFilings(g, F, lines) {
  var FL = 11, PER = 21, MIN = 13, cand = [], grid = {}, acc = lines.map(function () { return {}; }), n = 0;
  function f(p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }
  lines.forEach(function (ln, li) {
    var pts = ln.pts, cum = [0], i;
    for (i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    var L = cum[cum.length - 1], m = Math.floor((L - FL) / PER) + 1;
    if (m < 1) return;
    var s0 = ln.outer === 'end' ? L - FL / 2 - (m - 1) * PER : ln.outer === 'start' ? FL / 2 : (L - (m - 1) * PER) / 2;
    function at(sv) {
      var j = 1;
      while (j < cum.length - 1 && cum[j] < sv) j++;
      var r = Math.max(0, Math.min(1, (sv - cum[j - 1]) / ((cum[j] - cum[j - 1]) || 1)));
      return [pts[j - 1][0] + (pts[j][0] - pts[j - 1][0]) * r, pts[j - 1][1] + (pts[j][1] - pts[j - 1][1]) * r];
    }
    for (var k = 0; k < m; k++) {
      // 每根的长短（8–12）和位置（前后 ±3）由坐标定的伪随机数错开一点，像撒上去的铁屑而不是一条虚线；最外一根不挪，仍收在边界上
      var edge = k === m - 1 && ln.outer === 'end' || k === 0 && ln.outer === 'start';
      var half = edge ? FL / 2 : FL / 2 * (0.75 + 0.35 * magHash(li, k)), sv = s0 + k * PER + (edge ? 0 : (magHash(k, li) - 0.5) * 6);
      var c = at(sv), d = magDist(F, c);
      if (d >= 18) cand.push({ li: li, k: k, c: c, d: d, a: at(sv - half), b: at(sv + half) });
    }
  });
  cand.sort(function (p, q) { return q.d - p.d; });
  cand.forEach(function (c) {
    var gx = Math.floor(c.c[0] / MIN), gy = Math.floor(c.c[1] / MIN), ok = true;
    for (var dx = -1; dx <= 1; dx++) for (var dy = -1; dy <= 1; dy++) {
      (grid[(gx + dx) + ',' + (gy + dy)] || []).forEach(function (o) { if (o.li !== c.li && Math.hypot(o.c[0] - c.c[0], o.c[1] - c.c[1]) < MIN) ok = false; });
    }
    if (!ok) return;
    (grid[gx + ',' + gy] = grid[gx + ',' + gy] || []).push(c);
    acc[c.li][c.k] = c;
  });
  acc.forEach(function (m) {
    var ks = Object.keys(m).map(Number).sort(function (a, b) { return a - b; }), best = [], run = [];
    ks.forEach(function (k) {
      if (run.length && k !== run[run.length - 1] + 1) run = [];
      run.push(k);
      if (run.length > best.length) best = run.slice();
    });
    if (best.length < 3) return;
    svgEl(g, 'path', { d: best.map(function (k) { var c = m[k]; return 'M ' + f(c.a) + ' L ' + f(c.c) + ' L ' + f(c.b); }).join(' ') }, 'bd-mag-filing');
    n++;
  });
  return n;
}

// 螺线管引线能伸多长：引线竖直向下，到第一条从筒下经过的磁感线前 10 停住，不压线（最短 16，最长 70）。
function magLeadRoom(geo, lines) {
  var bot = geo.box[3], low = Infinity;
  [geo.leads.a[0], geo.leads.b[0]].forEach(function (lx) {
    lines.forEach(function (ln) {
      for (var i = 1; i < ln.pts.length; i++) {
        var p = ln.pts[i - 1], q = ln.pts[i];
        if ((p[0] - lx) * (q[0] - lx) > 0 || p[0] === q[0]) continue;
        var yy = p[1] + (q[1] - p[1]) * (lx - p[0]) / (q[0] - p[0]);
        if (yy > bot) low = Math.min(low, yy);
      }
    });
  });
  return Math.max(16, Math.min(70, low - bot - 10));
}

// 磁感线：照人教版九年级图 20.1-7、20.1-9 画。磁体外部从 N 极出发回到 S 极，每条线中点一个箭头；起点按磁通量在磁极表面等分，线的疏密就是磁场强弱。
// 蹄形磁体两臂之间画成一排等距的竖直线。(x, y) 是画磁感线区域的中心。
// opts = { source（magnet()、solenoid() 的返回值或它们的数组）, magnets（不传 source 时用：磁场源的描述数组，见 magDesc，磁体画在线的上面；都不传时画一根条形磁体）,
//          count（每个磁极的磁感线条数，默认 13）, width, height（区域，默认按磁体外框向外放宽；线在区域的内切椭圆处截断）,
//          filings（true 画铁屑分布代替磁感线：沿磁感线排成一串串细短线，默认每极 22 串，图 20.1-6）, arrows（默认 true） }。
// 两块磁体同名磁极相对时（图 20.1-9 右）两边的线互相排开，对称面上贴在一起的线不画；异名磁极相对时（图 20.1-9 左）线从一块的 N 极连到另一块的 S 极。
// magnets 里的螺线管：引线画到第一条从筒下经过的磁感线之前，不和磁感线交叉。
// 返回 { lines: 画了几条（铁屑时是串数）, dir(px, py)：该点磁场方向的单位向量（小磁针 N 极所指）, box: 区域 }。
function fieldLines(parent, x, y, opts) {
  var descs = opts.magnets || (opts.source ? [] : [{ shape: 'bar' }]), geos = descs.map(function (d) { return magDesc(d, x, y); });
  var F = magMerge(opts.source || geos), bb = magBox([].concat.apply([], F.bodies)), span = Math.max(bb[2] - bb[0], bb[3] - bb[1]);
  var rx = (opts.width || (bb[2] - bb[0] + 1.1 * span)) / 2, ry = (opts.height || (bb[3] - bb[1] + 1.3 * span)) / 2;
  function out(q) { var dx = (q[0] - x) / rx, dy = (q[1] - y) / ry; return dx * dx + dy * dy > 1; }
  var g = svgEl(parent, 'g', {}), n = 0;
  var filings = !!opts.filings, count = opts.count || (filings ? 22 : 13), lines = [];
  F.loops.forEach(function (p) {
    var f = magTrace(F, p, out), b = magTrace(F, p, out, true);
    if (f.hit && b.hit) lines.push({ pts: b.pts.reverse().concat(f.pts.slice(1)), outer: null, loop: true });
  });
  F.seeds.forEach(function (line) {
    magSeeds(F, line, count).forEach(function (p) { var t = magTrace(F, p, out); if (!t.null) lines.push({ pts: t.pts, outer: t.hit ? null : 'end' }); });
  });
  // 从远处回到 S 极的线：从 S 极表面倒着找；走回 N 极的那些上面已经画过
  F.sinks.forEach(function (line) {
    magSeeds(F, line, count, -1).forEach(function (p) { var t = magTrace(F, p, out, true); if (!t.hit && !t.null) lines.push({ pts: t.pts.reverse(), outer: 'start' }); });
  });
  lines = lines.filter(function (ln) { return ln.pts.length >= 8; });
  // 挤在一起的线不画：一条线四成以上的点离已画的线不到 24，这条不画；大半段都贴着已画的那条（同名磁极之间对称面两侧的两条），那条也不画，中间留空
  // 铁屑不在这里筛，由 magFilings 按短线的间距筛
  if (!filings) {
    var kept = [];
    lines.forEach(function (ln) {
      var S = ln.pts.filter(function (o, i) { return i % 4 === 0; }), near = 0, by = null;
      S.forEach(function (o) {
        for (var j = 0; j < kept.length; j++) {
          if (kept[j].S.some(function (q) { return Math.abs(q[0] - o[0]) + Math.abs(q[1] - o[1]) < 24; })) { near++; by = kept[j]; return; }
        }
      });
      if (!ln.loop && near > S.length * 0.4) { if (by && !by.ln.loop && near > S.length * 0.7) by.drop = true; return; }
      kept.push({ S: S, ln: ln });
    });
    lines = kept.filter(function (k) { return !k.drop; }).map(function (k) { return k.ln; });
  }
  F.straight.forEach(function (seg) {
    var a = seg[0], b = seg[1], m = Math.max(2, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 3)), pts = [];
    for (var i = 0; i <= m; i++) pts.push([a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m]);
    lines.push({ pts: pts, outer: null });
  });
  if (filings) n = magFilings(g, F, lines);
  else lines.forEach(function (ln) {
    var pts = ln.pts, d = 'M ' + pts[0][0].toFixed(1) + ' ' + pts[0][1].toFixed(1);
    for (var i = 2; i < pts.length; i += 2) d += ' L ' + pts[i][0].toFixed(1) + ' ' + pts[i][1].toFixed(1);
    if ((pts.length - 1) % 2) d += ' L ' + pts[pts.length - 1][0].toFixed(1) + ' ' + pts[pts.length - 1][1].toFixed(1);
    svgEl(g, 'path', { d: d }, 'bd-mag-field');
    var m = magAlong(pts, 0.5);
    if (opts.arrows !== false && m.len > 60) magArrow(g, [m.p[0] + m.d[0] * 11, m.p[1] + m.d[1] * 11], m.d, 11, 9, 'bd-dot-observe');
    n++;
  });
  descs.forEach(function (d, i) {
    if (d.shape === 'solenoid' && d.lead == null) {
      var e = {};
      for (var key in d) e[key] = d[key];
      e.lead = magLeadRoom(geos[i], lines);
      d = e;
    }
    magDrawDesc(parent, d, x, y);
  });
  return { lines: n, dir: function (px, py) { var B = magField(F, px, py), m = Math.hypot(B[0], B[1]) || 1; return [B[0] / m, B[1] / m]; }, box: [x - rx, y - ry, x + rx, y + ry] };
}

// 小磁针：菱形磁针，N 极一半红、S 极一半蓝，转轴一颗铜钉（图 20.2-1）。(x, y) 是转轴。
// opts = { angle（N 极所指方向，度，顺时针为正，0 朝右）, source（magnet()、solenoid() 的返回值或数组：给了就转到这一点的磁场方向，angle 不用）,
//          magnets（不传 source 时用：磁场源的描述数组，见 magDesc，只用来算方向，不画）, length（磁针长，默认俯视 96、带支架 220）,
//          stand（true：侧视，磁针架在支架的针尖上，奥斯特实验用；angle 是水平面内的方位，0 朝右、90 朝向读者、-90 朝里，磁针按透视压扁）,
//          label（N 端外写「N」，默认不写） }。
// 俯视照图 20.2-5、20.2-10（螺线管周围、作图题里的小磁针），侧视照图 20.2-1：立柱高约磁针长的 0.7，是一根细杆（顶宽约针长的 0.03，
// 中下部略鼓到 0.05），脚部圆角外扩接到一块扁圆盘上（盘宽约针长的 0.34）。
// 返回 { angle（实际的 N 极方向）, N, S: 两端针尖, pivot: 转轴（侧视时是支架针尖） }。
function compassNeedle(parent, x, y, opts) {
  var a = opts.angle || 0, side = !!opts.stand, L = opts.length || (side ? 220 : 96), W = L / (side ? 9 : 8);
  var src = opts.source || (opts.magnets && opts.magnets.map(function (d) { return magDesc(d, x, y); }));
  if (src && !side) { var B = magField(magMerge(src), x, y); if (B[0] || B[1]) a = Math.atan2(B[1], B[0]) * 180 / Math.PI; }
  var c = Math.cos(a * Math.PI / 180), s = Math.sin(a * Math.PI / 180), k = side ? 0.32 : 1;   // 侧视：朝向读者的方向压成 0.32
  function P(u, v) { return [x + u * c - v * s, y + (u * s + v * c) * k]; }
  if (side) {
    // 支架：扁圆盘上一根细立柱，立柱中下部略鼓，脚部圆角外扩接到盘上（图 20.2-1）。尺寸按针长 L 缩放
    var H = 0.7 * L, u = L / 220, bx = 0.17 * L, by = 8 * u, bt = 7 * u, yb = y + H;
    svgEl(parent, 'path', { d: 'M ' + (x - bx) + ' ' + yb + ' A ' + bx + ' ' + by + ' 0 0 0 ' + (x + bx) + ' ' + yb + ' V ' + (yb + bt) + ' A ' + bx + ' ' + by + ' 0 0 1 ' + (x - bx) + ' ' + (yb + bt) + ' Z' }, 'bd-iron');
    svgEl(parent, 'ellipse', { cx: x, cy: yb, rx: bx, ry: by }, 'bd-iron');
    var half = [[3, 16], [4, 0.35 * H], [6, 0.5 * H], [5.5, 0.65 * H], [4.5, 0.8 * H], [3.5, H - 26], [3.5, H - 18], [3.5, H - 8], [10, H - 2], [16, H - 1]];
    function side2(sg) { return half.map(function (p) { return (x + sg * p[0] * u).toFixed(1) + ' ' + (y + p[1]).toFixed(1); }); }
    var lft = side2(-1), rgt = side2(1);
    // 从右脚起，绕到左脚止，不闭合：脚底和圆盘之间不描墨线，看起来是一体的
    svgEl(parent, 'path', { d: 'M ' + rgt[9] + ' C ' + [rgt[8], rgt[7], rgt[6]].join(' ') + ' C ' + [rgt[5], rgt[4], rgt[3]].join(' ') + ' C ' + [rgt[2], rgt[1], rgt[0]].join(' ') +
      ' L ' + lft[0] + ' C ' + lft.slice(1, 4).join(' ') + ' C ' + lft.slice(4, 7).join(' ') + ' C ' + lft.slice(7, 10).join(' ') }, 'bd-iron');
    shine(parent, 'M ' + (x + 1.5 * u) + ' ' + (y + 0.4 * H) + ' L ' + (x + 2 * u) + ' ' + (y + 0.7 * H), 2);
    svgEl(parent, 'path', { d: 'M ' + (x - 2.5 * u) + ' ' + (y + 16) + ' L ' + x + ' ' + (y + 2) + ' L ' + (x + 2.5 * u) + ' ' + (y + 16) }, 'bd-ink bd-thin');   // 针尖
  }
  var tipN = P(L / 2, 0), tipS = P(-L / 2, 0), l = P(0, -W), r = P(0, W), o = P(0, 0);
  function poly(pts, cls, style) { svgEl(parent, 'path', { d: 'M ' + pts.map(function (p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join(' L ') + ' Z', style: style }, cls); }
  // 外轮廓先画成两倍粗的墨线，两半填色再压上去：墨线只露出外侧一半，针尖的填色一直到尖上，不被墨线吃掉
  poly([tipN, l, tipS, r], 'bd-ink', 'stroke-width: calc(2 * var(--outline))');
  poly([o, l, tipS, r], 'bd-mag-s', 'stroke: none');
  poly([o, l, tipN, r], 'bd-mag-n', 'stroke: none');
  svgEl(parent, 'path', { d: 'M ' + l[0].toFixed(1) + ' ' + l[1].toFixed(1) + ' L ' + r[0].toFixed(1) + ' ' + r[1].toFixed(1) }, 'bd-ink bd-thin');
  svgEl(parent, 'circle', { cx: x, cy: y, r: side ? 5 : 4.5 }, 'bd-brass bd-thin');
  if (opts.label) {
    var q = P(L / 2 + 22, 0);
    svgEl(parent, 'text', { x: q[0], y: q[1] + 11, 'text-anchor': 'middle' }, 'bd-label', 'N');
  }
  return { angle: Math.round(a * 10) / 10, N: tipN, S: tipS, pivot: [x, y] };
}

// 通电螺线管的几何（不画）：opts 同 solenoid()，返回值同 solenoid()，另带 lay（每匝的画法尺寸，solenoid() 用）。
// 每匝按教材画成三段：筒沿外一个小弯（∩ 或 ∪）→ 正面一道斜线 → 另一侧筒沿外一个小弯；背面半圈被纸筒挡住，不画。
// 安培定则：wind 为 1 时正面导线从上往下走（沿电流从左引线流到右引线的方向）。正面电流向下，N 极在右端。
function solGeom(x, y, opts) {
  var L = opts.length || 440, h = L / 2, R = 36, n = Math.max(1, Math.round(opts.turns || 7)), wind = opts.wind === -1 ? -1 : 1;
  var cur = opts.current == null ? 1 : Math.sign(opts.current), sgn = wind * cur;
  var p = (L - 92) / n, w = 0.16 * p, s = 0.12 * p, a0 = x - h + 46;   // 匝距；小弯半宽、正面斜线的横移，比例照图 20.2-6
  var lay = { p: p, w: w, s: s, a0: a0, n: n, wind: wind, R: R }, core = !!opts.core, ce = h + 34, cr = 20, lead = opts.lead == null ? 70 : opts.lead;
  var la = wind > 0 ? a0 - 6 : a0 + 2 * w, lb = wind > 0 ? a0 + (n - 1) * p + 2 * w + s : a0 + (n - 1) * p + 4 * w + s + 6;
  var body = [[x - h, y - R], [x + h, y - R], [x + h, y + R], [x - h, y + R]], bodies = [body];
  if (core) bodies.push([[x - ce, y - cr], [x + ce, y - cr], [x + ce, y + cr], [x - ce, y + cr]]);
  var g = { north: sgn > 0 ? 'right' : sgn < 0 ? 'left' : 'none', leads: { a: [la, y + R + lead], b: [lb, y + R + lead] }, box: magBox([].concat.apply([], bodies)), lay: lay };
  if (!sgn) { g.field = { charges: [], bodies: bodies, seeds: [], sinks: [] }; return g; }
  // 磁荷铺在两端的端面上：外部的磁感线从 N 端的端面出来，贴着筒身绕回 S 端，和条形磁体一样（图 20.1-7 甲）；有铁芯时六成集中在铁芯端面
  function face(sd) { var e = x + sd * h, c = x + sd * ce; return core ? [[e, y - R], [e, y - cr], [c, y - cr], [c, y + cr], [e, y + cr], [e, y + R]] : [[e, y - R], [e, y + R]]; }
  function ends(sd, q) {
    var out = [], i;
    for (i = 0; i < 5; i++) out.push([x + sd * (h - 2), y + (i - 2) * 0.4 * R, q * (core ? 0.4 : 1) / 5]);
    if (core) for (i = 0; i < 3; i++) out.push([x + sd * (ce - 4), y + (i - 1) * 10, q * 0.6 / 3]);
    return out;
  }
  g.N = [x + sgn * h, y]; g.S = [x - sgn * h, y];
  // 两侧各四条闭合线，经过筒身中垂线上离筒壁 70、130、200、280 的点，一层套一层
  var loops = [70, 130, 200, 280].reduce(function (acc, d) { return acc.concat([[x, y - R - d], [x, y + R + d]]); }, []);
  g.field = { charges: ends(sgn, 1).concat(ends(-sgn, -1)), bodies: bodies, seeds: [face(sgn)], sinks: [face(-sgn)], loops: loops, guards: [[x - h, y - R, x + h, y + R, 22]] };
  return g;
}

// 通电螺线管：照人教版九年级图 20.2-6 画。纸筒上绕着导线，两根引线从两端竖直向下引出；每匝在筒的上下沿外各露出一个小弯，正面一道斜线压在纸筒上。
// (x, y) 是纸筒轴线中点。纸筒直径 72、默认长 440（长径比约 6 : 1，同教材）。
// opts = { turns（匝数，默认 7）, length（默认 440）, wind（绕向：1 正面导线从左上斜到右下，-1 从左下斜到右上；图 20.2-6 甲乙和丙丁绕向不同）,
//          current（1 电流从左引线流进，-1 从右引线流进，0 不通电；默认 1）, core（插入铁芯：一根贯穿纸筒的铁棒，两端各露出 34）, poles（两端外写 N、S，默认 false，留给学生判断）,
//          arrows（正面每匝一个电流方向箭头：贴在导线上的墨色小箭头，默认 true）, lead（引线伸出筒底多长，默认 70） }。
// 返回 { north: N 极在哪端（'left' | 'right' | 'none'）, N, S: 两端中心（不通电时没有）, leads: { a: 左引线下端, b: 右引线下端 }, field（给 fieldLines、compassNeedle）, box }。
function solenoid(parent, x, y, opts) {
  var geo = solGeom(x, y, opts), lay = geo.lay, L = opts.length || 440, h = L / 2, R = lay.R, w = lay.w, s = lay.s, n = lay.n, wind = lay.wind;
  var cur = opts.current == null ? 1 : Math.sign(opts.current), top = y - R, bot = y + R, hl = 12 * 1.33;   // 小弯高 12
  artDefs(parent);
  // 铁芯是一根贯穿纸筒的圆柱：右段在纸筒后面，右端和纸筒右端一样凸出一道弧；左段从筒口伸出，筒口里露出铁芯，左端是看得见的椭圆端面
  if (opts.core) svgEl(parent, 'path', { d: 'M ' + (x + h - 12) + ' ' + (y - 20) + ' H ' + (x + h + 34) + ' A 7 20 0 0 1 ' + (x + h + 34) + ' ' + (y + 20) + ' H ' + (x + h - 12) + ' Z' }, 'bd-steel');
  svgEl(parent, 'path', { d: 'M ' + (x - h) + ' ' + top + ' H ' + (x + h) + ' A 12 ' + R + ' 0 0 1 ' + (x + h) + ' ' + bot + ' H ' + (x - h) + ' A 12 ' + R + ' 0 0 1 ' + (x - h) + ' ' + top + ' Z' }, 'bd-mag-tube');
  svgEl(parent, 'ellipse', { cx: x - h, cy: y, rx: 12, ry: R }, 'bd-device');   // 左端筒口
  if (opts.core) {
    var ex = x - h + 12 * Math.sqrt(1 - 400 / (R * R));   // 铁芯上下沿和筒口后沿的交点
    svgEl(parent, 'path', { d: 'M ' + ex.toFixed(1) + ' ' + (y - 20) + ' A 12 ' + R + ' 0 0 1 ' + ex.toFixed(1) + ' ' + (y + 20) + ' H ' + (x - h - 34) + ' V ' + (y - 20) + ' Z' }, 'bd-steel');
    svgEl(parent, 'ellipse', { cx: x - h - 34, cy: y, rx: 7, ry: 20 }, 'bd-steel');
  }
  shine(parent, 'M ' + (x - h + 24) + ' ' + (top + 11) + ' H ' + (x - h + 0.36 * L), 5);
  // wind 为 1：上弯 → 正面向下 → 下弯；为 -1：下弯 → 正面向上 → 上弯。第一匝、最后一匝和引线相接的那一头不画弯，引线直接接正面斜线
  var y1 = wind > 0 ? top : bot, y2 = wind > 0 ? bot : top, e1 = wind > 0 ? -hl : hl, e2 = -e1, k1 = (y2 - y1) * 0.4, d = '', arrows = [];
  for (var k = 0; k < n; k++) {
    var a = lay.a0 + k * lay.p, f0 = a + 2 * w, f1 = f0 + s;
    var first = wind < 0 && k === 0, last = wind > 0 && k === n - 1;
    d += first ? ' M ' + f0 + ' ' + geo.leads.a[1] + ' L ' + f0 + ' ' + y1 : ' M ' + a + ' ' + y1 + ' C ' + a + ' ' + (y1 + e1) + ' ' + f0 + ' ' + (y1 + e1) + ' ' + f0 + ' ' + y1;
    d += ' C ' + f0 + ' ' + (y1 + k1) + ' ' + f1 + ' ' + (y2 - k1) + ' ' + f1 + ' ' + y2;
    d += last ? ' V ' + geo.leads.b[1] : ' C ' + f1 + ' ' + (y2 + e2) + ' ' + (f1 + 2 * w) + ' ' + (y2 + e2) + ' ' + (f1 + 2 * w) + ' ' + y2;
    // 电流方向：正面斜线的中点，箭头中线顺着导线在这一点的切向（三次曲线中点的切向是 (s, 0.6·(y2 − y1))），沿电流方向
    if (cur && opts.arrows !== false) {
      var m = Math.hypot(s, 0.6 * (y2 - y1)), dir = [cur * s / m, cur * 0.6 * (y2 - y1) / m];
      arrows.push([[(f0 + f1) / 2 + dir[0] * 7, y + dir[1] * 7], dir]);
    }
  }
  if (wind > 0) d = 'M ' + geo.leads.a[0] + ' ' + geo.leads.a[1] + ' V ' + bot + ' ' + d;   // 左引线从筒底伸出（背面那段被挡住）
  else d += ' M ' + geo.leads.b[0] + ' ' + bot + ' V ' + geo.leads.b[1];
  svgEl(parent, 'path', { d: d }, 'bd-ink');
  arrows.forEach(function (a) { magArrow(parent, a[0], a[1], 7, 5.5, 'bd-mag-arrow-ink'); });
  if (opts.poles && geo.N) {
    var ext = h + (opts.core ? 34 : 12) + 30;
    svgEl(parent, 'text', { x: geo.north === 'right' ? x + ext : x - ext, y: y + 11, 'text-anchor': 'middle' }, 'bd-label', 'N');
    svgEl(parent, 'text', { x: geo.north === 'right' ? x - ext : x + ext, y: y + 11, 'text-anchor': 'middle' }, 'bd-label', 'S');
  }
  delete geo.lay;
  return geo;
}

// 线圈：一匝一匝的漆包线，每匝从左轮廓斜到右轮廓（左低右高），两端的圆头在芯子两侧略凸出，外轮廓随匝数起伏，数得清。
// 在 (x0…x1, y0…y1) 里排 k 匝，平涂铜色；先画粗墨线再压铜色，相邻两匝之间留 2 的墨线，外轮廓 3。返回每匝的中心 y。
function magWinding(g, x0, x1, y0, y1, k) {
  var pitch = (y1 - y0) / k, tilt = pitch * 0.3, cap = pitch / 2 - 1, d = '', ys = [];
  for (var i = 0; i < k; i++) {
    var yy = y0 + (i + 0.5) * pitch;
    ys.push(yy);
    d += ' M ' + (x0 + cap).toFixed(1) + ' ' + (yy + tilt).toFixed(1) + ' L ' + (x1 - cap).toFixed(1) + ' ' + (yy - tilt).toFixed(1);
  }
  svgEl(g, 'path', { d: d, style: 'stroke-width: ' + (pitch + 4).toFixed(1) + 'px' }, 'bd-mag-wind-ink');
  svgEl(g, 'path', { d: d, style: 'stroke-width: ' + (pitch - 2).toFixed(1) + 'px' }, 'bd-mag-wind');
  return ys;
}

// 电磁铁：照人教版九年级图 20.3-2（自制电磁铁）画。竖直的铁钉中段绕着漆包线圈，钉尖下竖直挂着曲别针。(x, y) 是钉帽顶面中心。
// 线圈长 180，绕在钉帽下 70…250 一段；画出的匝数随匝数变（每 5 匝画一匝，6…30 匝），匝数越多绕得越密，外形不变（教材「外形相同的线圈」）。
// opts = { turns（匝数，默认 50）, current（电流，A，默认 0.5；0 不通电）, core（铁芯，默认 true；false 时线圈绕在纸筒上，磁性很弱）,
//          count（吸起的曲别针数；不写时按 匝数 × 电流 ÷ 12 算，没有铁芯时只有十分之一，最多 9） }。
// 曲别针分左右两串竖直挂下，一枚勾着一枚，便于数：左串第一枚的上弯贴在钉尖左侧，右串（镜像）贴在右侧，两串之间留空不相压。
// 只有一枚时挂在正中。没有铁芯时挂在纸筒下端。
// 返回 { count, terminals: { a: 上引线端, b: 下引线端 }, tip: 钉尖（曲别针挂的点） }。
function electromagnet(parent, x, y, opts) {
  var turns = opts.turns == null ? 50 : Math.max(0, opts.turns), I = opts.current == null ? 0.5 : Math.max(0, opts.current), core = opts.core !== false;
  var count = opts.count != null ? opts.count : turns * I / 12 * (core ? 1 : 0.1);
  count = Math.max(0, Math.min(9, Math.round(count)));
  var c0 = y + 70, c1 = y + 250, half = 26, tip = [x, core ? y + 340 : c1 + 16];
  artDefs(parent);
  if (core) art(parent, 'em-nail', x, y);
  else svgEl(parent, 'rect', { x: x - 12, y: c0 - 16, width: 24, height: c1 - c0 + 32, rx: 3 }, 'bd-mag-tube-flat');   // 没有铁芯：线圈绕在纸筒上，上下露出同样的筒口
  var k = Math.max(6, Math.min(30, Math.round(turns / 5))), pitch = (c1 - c0) / k;
  var a = [x - 150, c0 + pitch / 2 + pitch * 0.3], b = [x - 150, c1 - pitch / 2 + pitch * 0.3];   // 两根引线接在第一匝、最后一匝的左端
  svgEl(parent, 'path', { d: 'M ' + (x - half + 6) + ' ' + a[1].toFixed(1) + ' H ' + a[0] + ' M ' + (x - half + 6) + ' ' + b[1].toFixed(1) + ' H ' + b[0] }, 'bd-wire');
  magWinding(parent, x - half, x + half, c0, c1, k);
  // 曲别针：一枚长 68，下一枚勾进上一枚 12；左串原样，右串左右镜像，上弯的外侧竖边贴着钉尖的斜面（钉尖上 18 处半宽 4）
  var chains = count === 1 ? [[0, 1]] : [[-1, Math.ceil(count / 2)], [1, Math.floor(count / 2)]];
  chains.forEach(function (c) {
    var ox = c[0] ? tip[0] + c[0] * (core ? 16 : 12) : tip[0] - 4, oy = core && c[0] ? tip[1] - 26 : tip[1] - (core ? 8 : 4);
    for (var m = 0; m < c[1]; m++) {
      var g = c[0] > 0 ? svgEl(parent, 'g', { transform: 'matrix(-1 0 0 1 ' + 2 * ox + ' 0)' }) : parent;
      art(g, 'em-clip', ox, oy + m * 56);
    }
  });
  return { count: count, terminals: { a: a, b: b }, tip: tip };
}

// —— 结构图（relay、motorCoil）：每个结构一个 data-part 组，opts 共用 scale、highlight、hidden、labels ——
// 收尾：登记各结构的组，高亮的加光圈，按 labels 用 callouts() 画名称。anchors = { 名称: 引线落点 }，sides = { 名称: 'left' | 'right' | 'top' | 'bottom' } 是默认放哪侧。
// near = { 名称: 外框 }（可选）：这几个名称按自己的外框排，放在结构旁边，引线短（继电器的「电磁铁」）。
// labels：true 标 dflt 里的名称（教材图上标的那几个）；'left' / 'right' 全放一侧；名称数组只标这几个。返回 { parts, box }。
function magFinish(root, anchors, opts, box, sides, dflt, near) {
  var parts = {}, hl = opts.highlight || [];
  [].forEach.call(root.querySelectorAll('[data-part]'), function (g) {
    var n = g.getAttribute('data-part');
    g.classList.add('bd-mag-part');
    if (hl.indexOf(n) >= 0) g.classList.add('bd-mag-focus');
    if (!parts[n]) parts[n] = { anchor: anchors[n] || [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2] };
  });
  if (opts.labels) {
    var one = opts.labels === 'left' || opts.labels === 'right' ? opts.labels : null, only = Array.isArray(opts.labels) ? opts.labels : dflt;
    var items = only.filter(function (n) { return parts[n]; }).map(function (n) { return { name: n, at: parts[n].anchor, side: one || sides[n] }; });
    var own = function (it) { return !one && near && near[it.name]; }, co = { highlight: hl, hidden: opts.hidden }, groups = callouts(root, items.filter(function (it) { return !own(it); }), box, co);
    items.filter(own).forEach(function (it) { var gs = callouts(root, [it], near[it.name], co); groups[it.name] = gs[it.name]; });
    Object.keys(groups).forEach(function (n) { groups[n].classList.add('bd-mag-part'); });
  }
  return { parts: parts, box: box };
}

// 按 scale 缩放的结构图坐标：(u, v) 是以 (x, y) 为原点、未缩放的设计坐标。
function magScaled(x, y, s) { return function (u, v) { return [x + u * s, y + v * s]; }; }

// 电磁继电器的构造：照人教版九年级图 20.3-5 画，坐标从教材图上量出后放大 2 倍。(x, y) 是底座上表面中点。
// 底座和立柱是木色绝缘板；杠杆绕立柱顶端的轴转动，两端是木色绝缘杆，电磁铁正上方是一块细铁片（衔铁）；左端挂弹簧拉向底座，右端是动触点 B，夹在静触点 A（上）、C（下）之间。
// 电磁铁（铁芯上套着线圈）在衔铁中段下方，线圈两根引线接到底部的接线柱 D、E。
// opts = { on（控制电路通电：电磁铁吸下衔铁，B 离开 A、接通 C；默认 false，弹簧把衔铁拉起，B 接 A）, scale（默认 1，全宽约 950）,
//          labels（true 标教材图上的「衔铁」「弹簧」「电磁铁」；名称数组可再加「触点」）, highlight, hidden（名称数组） }。
// 返回 { parts: { 衔铁, 弹簧, 电磁铁, 触点 }, box, terminals: { A, B, C, D, E }, on }。页面用 terminals 接工作电路（灯、电铃）和控制电路。
function relay(parent, x, y, opts) {
  var s = opts.scale || 1, P = magScaled(x, y, s), on = !!opts.on, root = svgEl(parent, 'g', {});
  var piv = [-96, -406], th = on ? 3.07 : 0;   // 通电时衔铁绕轴顺时针转 3.07°，B 下移 28 正好压到 C
  function R(u, v) { var c = Math.cos(th * Math.PI / 180), d = Math.sin(th * Math.PI / 180); return [piv[0] + (u - piv[0]) * c - (v - piv[1]) * d, piv[1] + (u - piv[0]) * d + (v - piv[1]) * c]; }
  function rect(g, u0, v0, u1, v1, cls, rx) { var a = P(u0, v0), b = P(u1, v1); return svgEl(g, 'rect', { x: a[0], y: a[1], width: b[0] - a[0], height: b[1] - a[1], rx: (rx || 0) * s }, cls); }
  function path(g, pts, cls) { return svgEl(g, 'path', { d: pts.map(function (q, i) { var p = P(q[0], q[1]); return (i ? 'L ' : 'M ') + p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join(' ') }, cls); }
  artDefs(parent);
  var T = { A: [660, -530], B: [660, -406], C: [660, -280], D: [356, -10], E: [516, -10] }, tip = R(536, -406);
  // 导线（画在最下面）：A、C 接静触点，B 接衔铁右端，D、E 接线圈
  [[[660, -530], [430, -530], [430, -468]], [[660, -280], [430, -280], [430, -336]], [tip, [660, -406]],
    [[190, -64], [356, -64], [356, -10]], [[190, -104], [516, -104], [516, -10]]].forEach(function (w) { path(root, w, 'bd-wire'); });
  rect(root, -240, 0, 240, 36, 'bd-wood', 4);   // 底座
  rect(root, -124, -450, -70, 0, 'bd-wood', 3);  // 立柱
  // 电磁铁：铁芯、上下两片白色线圈骨架、骨架间的线圈
  var em = svgEl(root, 'g', { 'data-part': '电磁铁' }), w0 = P(-6, -332), w1 = P(182, -40);
  rect(em, 12, -372, 164, 0, 'bd-iron', 3);
  magWinding(em, w0[0], w1[0], w0[1], w1[1], 14);   // 线圈：一匝一匝的漆包线，两端略凸出骨架之间
  rect(em, -30, -360, 206, -332, 'bd-device', 3);
  rect(em, -30, -40, 206, -12, 'bd-device', 3);
  // 静触点 A、C：铜片上一颗银色触头
  var ct = svgEl(root, 'g', { 'data-part': '触点' });
  rect(ct, 400, -468, 456, -448, 'bd-brass', 3); rect(ct, 400, -336, 456, -316, 'bd-brass', 3);
  [[-448, 1], [-336, -1]].forEach(function (c) { var o = P(426, c[0]); svgEl(ct, 'path', { d: 'M ' + (o[0] - 14 * s) + ' ' + o[1] + ' A ' + 14 * s + ' ' + 14 * s + ' 0 0 ' + (c[1] > 0 ? 0 : 1) + ' ' + (o[0] + 14 * s) + ' ' + o[1] + ' Z' }, 'bd-metal'); });
  // 弹簧：从衔铁左端拉到底座，侧看是一串圈
  var sp = svgEl(root, 'g', { 'data-part': '弹簧' }), y0 = R(-206, -392)[1] + 20, y1 = -20, n = 11, M = n * 24;
  var d = 'M ' + P(-206, y0 - 20).join(' ') + ' L ' + P(-206, y0).join(' ');
  for (i = 1; i <= M; i++) {   // 侧看的螺旋：横向 ±14，每圈竖向绕出一个圈
    var t = i / M * n * 2 * Math.PI, q = P(-206 + 14 * Math.sin(t), y0 + (y1 - y0) * i / M + 9 * (1 - Math.cos(t)));
    d += ' L ' + q[0].toFixed(1) + ' ' + q[1].toFixed(1);
  }
  d += ' L ' + P(-206, 0).join(' ');
  metalWire(sp, d, 3 * s);
  // 衔铁：转动的杠杆画在一个组里（图 20.3-5）。两端是木色绝缘杆，电磁铁正上方那一段是一块细铁片（衔铁本身）；动触点 B 的上下两颗触头跟着它
  var arm = svgEl(root, 'g', { 'data-part': '衔铁', transform: 'rotate(' + th + ' ' + P(piv[0], piv[1]).join(' ') + ')' });
  rect(arm, -40, -414, 226, -398, 'bd-steel', 2);
  shine(arm, 'M ' + P(-24, -410).join(' ') + ' H ' + P(80, -410)[0], 3);
  rect(arm, -240, -420, -30, -392, 'bd-wood', 3);
  rect(arm, 216, -420, 536, -392, 'bd-wood', 3);
  var mv = svgEl(arm, 'g', { 'data-part': '触点' }), b0 = P(426, -420), b1 = P(426, -392);
  svgEl(mv, 'path', { d: 'M ' + (b0[0] - 14 * s) + ' ' + b0[1] + ' A ' + 14 * s + ' ' + 14 * s + ' 0 0 1 ' + (b0[0] + 14 * s) + ' ' + b0[1] + ' Z' }, 'bd-metal');
  svgEl(mv, 'path', { d: 'M ' + (b1[0] - 14 * s) + ' ' + b1[1] + ' A ' + 14 * s + ' ' + 14 * s + ' 0 0 0 ' + (b1[0] + 14 * s) + ' ' + b1[1] + ' Z' }, 'bd-metal');
  var pv = P(piv[0], piv[1]);
  svgEl(root, 'circle', { cx: pv[0], cy: pv[1], r: 7 * s }, 'bd-device bd-thin');   // 转轴
  var terminals = {};
  Object.keys(T).forEach(function (k) {
    var p = P(T[k][0], T[k][1]), bottom = k === 'D' || k === 'E';
    knob(root, p[0], p[1], 11 * s);
    svgEl(root, 'text', { x: bottom ? p[0] : p[0] + 22 * s, y: bottom ? p[1] + 56 * s : p[1] + 11, 'text-anchor': bottom ? 'middle' : 'start' }, 'bd-label', k);
    terminals[k] = p;
  });
  // 名称（图 20.3-5）：衔铁在上方，弹簧在左，电磁铁紧挨在线圈右边，触点的引线落在上静触点的铜片里
  var ra = R(93, -406), A = { 衔铁: P(ra[0], ra[1]), 弹簧: P(-206, -170), 电磁铁: P(120, -186), 触点: P(428, -458) };
  var near = { 电磁铁: [P(-30, -330)[0], P(-30, -330)[1], P(206, -40)[0], P(206, -40)[1]] };
  var out = magFinish(root, A, opts, [P(-240, -540)[0], P(-240, -540)[1], P(712, 60)[0], P(712, 60)[1]], { 衔铁: 'top', 弹簧: 'left', 电磁铁: 'right', 触点: 'right' }, ['衔铁', '弹簧', '电磁铁'], near);
  out.terminals = terminals; out.on = on;
  return out;
}

// —— 斜二测立体（conductorInField、motorCoil）：x 向右、y 向上、w 向纸里；纵深方向每 1 画成向右 kx、向上 ky（默认 0.36、0.5：向右上 54°、缩成 0.62，同图 20.4-5） ——
function magOblique(X, Y, s, kx, ky) { kx = kx || 0.36; ky = ky || 0.5; return function (x, y, w) { return [X + (x + kx * w) * s, Y + (-y - ky * w) * s]; }; }
function magPoly(g, pts, cls) { return svgEl(g, 'path', { d: 'M ' + pts.map(function (p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join(' L ') + ' Z' }, cls); }
function magCross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
// 方向名和 (x, y, o) 单位向量互换，o 朝向读者（= −w）。
var MAG_DIRS = { right: [1, 0, 0], left: [-1, 0, 0], up: [0, 1, 0], down: [0, -1, 0], forward: [0, 0, 1], back: [0, 0, -1] };
function magDirName(v) {
  for (var k in MAG_DIRS) { var d = MAG_DIRS[k]; if (d[0] * v[0] + d[1] * v[1] + d[2] * v[2] > 0.5) return k; }
  return 'none';
}
// (x, y, o) 向量换成画面上的方向，长 len，从画面点 p 出发。
function magScreen(Q, p, v, len) { var o = Q(0, 0, 0), q = Q(v[0], v[1], -v[2]), dx = q[0] - o[0], dy = q[1] - o[1], m = Math.hypot(dx, dy) || 1; return [p[0] + dx / m * len, p[1] + dy / m * len]; }

// 立体磁极块：b = { x0, x1, y0, y1, w0, w1 }，看得见正面、顶面和右侧面；pole 'n' | 's' 决定颜色，letter 写在正面中间。
// cave = { side: 'left' | 'right', r }：那一侧是以转轴（x = y = 0）为中心、半径 r 的凹面（电动机的磁极），右侧凹面看得见，画成暗面。
function magBlock(g, Q, b, pole, letter, cave) {
  var c = 'bd-mag-' + pole, i, front = [], back = [];
  function arc(w, from, to) { var out = []; for (i = 0; i <= 16; i++) { var y = from + (to - from) * i / 16, x = Math.sqrt(cave.r * cave.r - y * y) * (cave.side === 'right' ? -1 : 1); out.push(Q(x, y, w)); } return out; }
  if (cave && cave.side === 'right') {
    var xe = -Math.sqrt(cave.r * cave.r - b.y1 * b.y1);
    magPoly(g, arc(b.w0, b.y1, b.y0).concat(arc(b.w1, b.y0, b.y1)), c + '-lo');   // 凹面
    magPoly(g, [Q(b.x0, b.y1, b.w0), Q(xe, b.y1, b.w0), Q(xe, b.y1, b.w1), Q(b.x0, b.y1, b.w1)], c + '-hi');
    front = [Q(b.x0, b.y0, b.w0), Q(b.x0, b.y1, b.w0)].concat(arc(b.w0, b.y1, b.y0));
  } else {
    magPoly(g, [Q(b.x1, b.y0, b.w0), Q(b.x1, b.y0, b.w1), Q(b.x1, b.y1, b.w1), Q(b.x1, b.y1, b.w0)], c + '-lo');
    var xl = cave ? Math.sqrt(cave.r * cave.r - b.y1 * b.y1) : b.x0;
    magPoly(g, [Q(xl, b.y1, b.w0), Q(b.x1, b.y1, b.w0), Q(b.x1, b.y1, b.w1), Q(xl, b.y1, b.w1)], c + '-hi');
    front = cave ? [Q(b.x1, b.y0, b.w0), Q(b.x1, b.y1, b.w0)].concat(arc(b.w0, b.y1, b.y0)) : [Q(b.x0, b.y0, b.w0), Q(b.x1, b.y0, b.w0), Q(b.x1, b.y1, b.w0), Q(b.x0, b.y1, b.w0)];
  }
  magPoly(g, front, c);
  var mx = cave ? (cave.side === 'right' ? b.x0 + 40 : b.x1 - 40) : (b.x0 + b.x1) / 2, m = Q(mx, (b.y0 + b.y1) / 2, b.w0);   // 有凹面时字写在正面中段靠外侧（凹面最深处和外边之间）
  svgEl(g, 'text', { x: m[0], y: m[1] + 11, 'text-anchor': 'middle' }, 'bd-mag-letter', letter);
}

// 磁场中的导体：照人教版九年级图 20.4-1、20.5-2 画。蹄形磁体两极截成上下两块（N 上 S 下），中间是竖直向下的磁感线；
// 导体棒 ab 沿纵深方向放在两极之间，a 在前（靠读者）、b 在里，和教材一样；导体左右运动、受力也是左右方向。
// 受力时导体搁在两根左右方向的导轨上，导线接在导轨两端（图 20.4-1）；电磁感应时导线直接接在导体两端（图 20.5-2）。terminals 接电源和开关或灵敏电流计。
// 纵深方向画成向右上 24°、缩成 0.55（比电动机的平），导体在两极之间整段看得见。
// (x, y) 是两极之间正前方那一点（极块正面的中线上）。磁极块宽 320、高 110、纵深 200，两极间隙 160；导体长 330，放在间隙正中往下 8（往里斜上去，
// 里端不碰 N 极），前端伸出极块 80、里端伸出 50；导轨在导体下面 14，前面一根在极块前 20，里面一根在极块后 20，都不碰极块。
// opts = { mode: 'force'（接电源，默认）| 'induce'（接电流计）, current（force：1 电流从 a 流到 b，-1 反过来，0 断开；默认 1）,
//          move（induce：导体运动方向 'left' | 'right' | 'up' | 'down' | 'forward' 朝读者 | 'back' | 'none'，默认 'none'）, closed（induce：电路闭合，默认 true）,
//          flip（N、S 上下对调）, offset（导体离两极正中向右的距离，-80…80，页面做左右运动的动画用）, rails（导体搁在两根导轨上，force 时默认 true）, scale }。
// 受力 F = I L × B 朝左或朝右；左右运动时切割磁感线，才有感应电流，沿磁感线（上下）或沿导体（前后）运动都没有。
// 力和运动的箭头画在导体上，放在两根磁感线之间，不压线。
// 返回 { force: 受力方向名（force 时）, current: 导体中电流（1 a→b，-1 b→a，0 没有）, cutting: 是否切割磁感线, terminals: { a, b }, rod: 导体中点 }。
function conductorInField(parent, x, y, opts) {
  var s = opts.scale || 1, Q = magOblique(x, y, s, 0.5, 0.22), induce = opts.mode === 'induce', flip = !!opts.flip, root = svgEl(parent, 'g', {});
  var xr = Math.max(-80, Math.min(80, opts.offset || 0)), B = [0, flip ? 1 : -1, 0], rails = opts.rails == null ? !induce : opts.rails;
  var v = MAG_DIRS[opts.move] || [0, 0, 0], cur = 0, cutting = false, force = 'none';
  if (induce) {
    var emf = -magCross(v, B)[2];   // 电动势沿 a → b（朝纸里，o 的反方向）的分量
    cutting = Math.abs(emf) > 0.5;
    cur = cutting && opts.closed !== false ? Math.sign(emf) : 0;
  } else {
    cur = opts.current == null ? 1 : Math.sign(opts.current);
    if (cur) force = magDirName(magCross([0, 0, -cur], B));
  }
  artDefs(parent);
  var top = { x0: -160, x1: 160, y0: 80, y1: 190, w0: 0, w1: 200 }, bot = { x0: -160, x1: 160, y0: -190, y1: -80, w0: 0, w1: 200 };
  var yr = -8, wa = -80, wb = 250, ea = Q(xr, yr, wa), eb = Q(xr, yr, wb), ta = [x - 330 * s, y + 250 * s], tb = [x + 420 * s, y + 250 * s];
  function f(p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }
  // 磁感线：前后两排，每排 4 根、间距 80；画面上后排正好落在前排两线正中（后排比前排左移 10，纵深多 100 画出来右移 50），从 N 极底面竖直落到 S 极顶面。
  // 导体左边的线在导体后面，右边的在前面
  var L = [];
  [[50, [-120, -40, 40, 120]], [150, [-130, -50, 30, 110]]].forEach(function (row) {
    row[1].forEach(function (lx) { L.push({ lx: lx, w: row[0], p: Q(lx, 80, row[0]), q: Q(lx, -80, row[0]), top: Q(lx, 80, 0)[1] }); });
  });
  // 线在画面上看得见的一段：上端被 N 极正面挡住
  L.forEach(function (l) { l.y0 = Math.max(l.p[1], l.top); l.y1 = l.q[1]; l.x = l.p[0]; });
  function clear(a, b) {   // 线段 a→b 离各条磁感线最近多远
    var best = Infinity;
    for (var i = 0; i <= 10; i++) {
      var px = a[0] + (b[0] - a[0]) * i / 10, py = a[1] + (b[1] - a[1]) * i / 10;
      L.forEach(function (l) { var dy = py < l.y0 ? l.y0 - py : py > l.y1 ? py - l.y1 : 0; best = Math.min(best, Math.hypot(px - l.x, dy)); });
    }
    return best;
  }
  function draw(l) {
    svgEl(root, 'line', { x1: l.p[0], y1: l.p[1], x2: l.q[0], y2: l.q[1] }, 'bd-mag-field');
    // 箭头：在线的上半段或下半段，挑离导体远的一处
    var yc = yr + 0.22 * (l.lx - xr) / 0.5, ya = Math.abs(yc + 45) > Math.abs(yc - 40) ? -45 : 40;   // yc：这条线在画面上和导体相交处的高度
    magArrow(root, Q(l.lx, ya + (flip ? 10 : -10), l.w), [0, flip ? -1 : 1], 10, 8, 'bd-dot-observe');
  }
  magBlock(root, Q, bot, flip ? 'n' : 's', flip ? 'N' : 'S');
  var ra = rails ? Q(-260, yr - 14, -20) : ea, rb = rails ? Q(260, yr - 14, 220) : eb;
  if (rails) rod(root, Q(-260, yr - 14, 220)[0], Q(-260, yr - 14, 220)[1], rb[0], rb[1], 8 * s, 'bd-steel');   // 里面一根导轨，在磁感线后面
  svgEl(root, 'path', { d: 'M ' + f(rb) + ' C ' + f([tb[0] - 40 * s, rb[1]]) + ' ' + f([tb[0], rb[1] + 80 * s]) + ' ' + f(tb) }, 'bd-wire');
  L.filter(function (l) { return l.lx < xr; }).forEach(draw);
  // 导体棒：金属圆杆，a 端（前）露出端面
  var ang = Math.atan2(eb[1] - ea[1], eb[0] - ea[0]) * 180 / Math.PI;
  rod(root, ea[0], ea[1], eb[0], eb[1], 20 * s, 'bd-steel');
  svgEl(root, 'ellipse', { cx: ea[0], cy: ea[1], rx: 4 * s, ry: 10 * s, transform: 'rotate(' + ang.toFixed(1) + ' ' + f(ea) + ')' }, 'bd-steel');
  if (cur) {   // 电流方向：导体伸出极块的前段上一个箭头，在 a 端和前面导轨之间
    var p0 = Q(xr, yr, -52), q0 = Q(xr, yr, -52 + cur * 10), dd = [q0[0] - p0[0], q0[1] - p0[1]], mm = Math.hypot(dd[0], dd[1]);
    magArrow(root, [p0[0] + dd[0] / mm * 10 * s, p0[1] + dd[1] / mm * 10 * s], [dd[0] / mm, dd[1] / mm], 10, 8, 'bd-dot-observe');
  }
  L.filter(function (l) { return l.lx >= xr; }).forEach(draw);
  if (rails) rod(root, ra[0], ra[1], Q(260, yr - 14, -20)[0], Q(260, yr - 14, -20)[1], 8 * s, 'bd-steel');   // 前面一根导轨
  svgEl(root, 'path', { d: 'M ' + f(ra) + ' C ' + f([ta[0] + 40 * s, ra[1]]) + ' ' + f([ta[0], ra[1] + 80 * s]) + ' ' + f(ta) }, 'bd-wire');
  [ta, tb].forEach(function (t) { svgEl(root, 'circle', { cx: t[0], cy: t[1], r: 7 }, 'bd-dot-wire'); });
  magBlock(root, Q, top, flip ? 's' : 'n', flip ? 'S' : 'N');
  svgEl(root, 'text', { x: ea[0] - 18 * s, y: ea[1] + 44 * s, 'text-anchor': 'middle' }, 'bd-label bd-italic', 'a');
  svgEl(root, 'text', { x: eb[0] + 26 * s, y: eb[1] + (rails ? 6 : 40) * s, 'text-anchor': 'middle' }, 'bd-label bd-italic', 'b');   // 导线从 b 端向右引出时，b 写在导线下面
  // 力、运动方向：从导体上一点出发，长 34（小号箭头，白边窄）；在导体上找离磁感线最远、又尽量靠中间的那一点
  var vec = !induce && cur ? [MAG_DIRS[force], 'observe'] : induce && opts.move && opts.move !== 'none' ? [v, 'subject'] : null;
  if (vec) {
    var best = null;
    for (var w = 20; w <= 200; w += 4) {   // 避开导体两头的电流箭头
      var p = Q(xr, yr, w), q = magScreen(Q, p, vec[0], 34 * s), c = clear(p, q), score = Math.min(c, 5 * s) * 100 - Math.abs(w - 100);
      if (!best || score > best.score) best = { score: score, p: p, q: q };
    }
    magVector(root, best.p, best.q, vec[1], true);
  }
  return { force: force, current: cur, cutting: cutting, terminals: { a: ta, b: tb }, rod: Q(xr, yr, 100) };
}

// 直流电动机原理：照人教版九年级图 20.4-5（线圈不能连续转动）和图 20.4-6（换向器）画。S 极在左、N 极在右，两极内侧是以转轴为中心的浅凹面；
// 矩形线圈 abcd 绕纸面里斜着的转轴（点画线）转，ab、cd 两边平行于转轴，bc 在里，a、d 两端在前面引出。ab 一半画成黑色、cd 一半画成白色，和教材一样用来分清两边。
// (x, y) 是转轴前端（线圈 a、d 所在的平面）在画面上的位置。线圈两边离转轴 120，长 260；磁极块正面宽 120、高 240（窄而高，约 2 : 1）、纵深 240，
// 两极正面内角相距 320，凹面半径 200（比例照图 20.4-5 甲：极块正面宽约为两极间空隙的 0.37）。
// opts = { angle（线圈转过的角度，度，顺时针为正：0 是图 20.4-5 甲，线圈平面水平、ab 在 S 极一侧；90 是乙，平衡位置，ab 在最上面；约 150 是丙）,
//          commutator（装换向器：两个半环 E（铜）、F（黄铜）随线圈转，电刷 A、B 从左右两侧压着它；默认 false，两根引线直接接电源）,
//          current（1 电流从左边的接线端流进（有换向器时经电刷 A），-1 反过来，0 断开；默认 1）, flip（N、S 左右对调）,
//          scale, labels（true 标「磁体」「线圈」，有换向器时再标「换向器」「电刷」）, highlight, hidden }。
// 受力 F = I L × B 画在 ab、cd 两边的中点上（焦点色竖箭头），电流方向画在两边旁边。有换向器时，靠近 S 极一侧那条边里的电流总是从读者这边流向纸里，
// 线圈受力总是使它朝同一方向转；线圈转到平衡位置时两个半环的空隙正对左右两侧，电刷压在空隙上，线圈里没有电流。
// 名称：线圈在左（引线落在画面上靠左的那条边中段），磁体在右，换向器、电刷在下方。
// 返回 { current: ab 边里的电流（1 a→b，-1 b→a，0 没有）, torque: 'cw'（顺时针）| 'ccw' | 'none', balance: 是否在平衡位置,
//          terminals: { pos, neg: 接电源的两端（current 为 1 时 pos 接正极） }, parts, box }。
function motorCoil(parent, x, y, opts) {
  var s = opts.scale || 1, Q = magOblique(x, y, s), root = svgEl(parent, 'g', {}), flip = !!opts.flip, comm = !!opts.commutator;
  var th = opts.angle || 0, phi = (180 - th) * Math.PI / 180, r = 120, Lc = 260, c = Math.cos(phi), sn = Math.sin(phi);
  var cur = opts.current == null ? 1 : Math.sign(opts.current), balance = Math.abs(c) < 0.03;
  // 换向器：内外半径 30、42，空隙每侧 0.26 rad（约 15°）；电刷高 12，在半径 42 处占 ±0.14 rad。电刷整个落在空隙里时线圈断电
  var R0 = 30, R1 = 42, gap = 0.26, wc = -100, inGap = Math.abs(c) < Math.sin(gap - 6 / R1);
  // ab 边里的电流：没有换向器时电流总从 a 端流进；有换向器时电刷 A（左）压着哪个半环，电流就从哪一端流进
  var iab = comm ? (inGap ? 0 : cur * (c < 0 ? 1 : -1)) : cur;
  var Bx = flip ? 1 : -1, Fab = iab * -Bx;   // F = I L × B：L_ab = (0, 0, −iab)（a→b 朝纸里），B = (Bx, 0, 0)，得 F_y = iab·(−Bx)
  var tau = 2 * r * c * Fab, torque = Math.abs(tau) < 1e-6 ? 'none' : tau < 0 ? 'cw' : 'ccw';
  artDefs(parent);
  var A = [r * c, r * sn], D = [-r * c, -r * sn];   // ab 边、cd 边在 x-y 平面里的位置
  // 转轴：点画线，从前面伸到线圈后面
  var a0 = Q(0, 0, comm ? -170 : -120), a1 = Q(0, 0, Lc + 110);
  svgEl(root, 'line', { x1: a0[0], y1: a0[1], x2: a1[0], y2: a1[1], style: 'stroke-dasharray: 26 8 4 8' }, 'bd-aux bd-guide');
  var mag = svgEl(root, 'g', { 'data-part': '磁体' });
  magBlock(mag, Q, { x0: -280, x1: -160, y0: -120, y1: 120, w0: 10, w1: 250 }, flip ? 'n' : 's', flip ? 'N' : 'S', { side: 'right', r: 200 });
  magBlock(mag, Q, { x0: 160, x1: 280, y0: -120, y1: 120, w0: 10, w1: 250 }, flip ? 's' : 'n', flip ? 'S' : 'N', { side: 'left', r: 200 });
  // 线圈压在两块磁极上面（教材也这样画，线圈的四条边都看得见）。bc（最里）先画，ab、cd 按谁更靠前后画；导线画成双线管：ab 一半实心黑，cd 一半白芯黑边
  var coil = svgEl(root, 'g', { 'data-part': '线圈' });
  function tube(pts, dark) {
    var d = 'M ' + pts.map(function (p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join(' L ');
    svgEl(coil, 'path', { d: d, style: 'stroke-width: ' + 12 * s + 'px' }, 'bd-ink');
    if (!dark) svgEl(coil, 'path', { d: d, style: 'stroke: var(--surface); stroke-width: ' + 6 * s + 'px' }, 'bd-ink');
  }
  var M = [(A[0] + D[0]) / 2, (A[1] + D[1]) / 2];
  tube([Q(A[0], A[1], Lc), Q(M[0], M[1], Lc)], true);
  tube([Q(M[0], M[1], Lc), Q(D[0], D[1], Lc)], false);
  var front = 0.36 * A[0] + 0.5 * A[1] > 0;   // ab 比 cd 更靠近读者
  var sides = [[A, true], [D, false]];
  if (front) sides.reverse();
  sides.forEach(function (e) { tube([Q(e[0][0], e[0][1], 0), Q(e[0][0], e[0][1], Lc)], e[1]); });
  // 引线：a、d 两端向前引出。没有换向器时两根引线的端点在转轴左右两侧（a 左 d 右），线圈转过去时两根线绞一下（图 20.4-5 丙）
  // 没有换向器时，引线端点在线圈最低点再往下 30 处（至少在转轴下 20），线从角上往下引，不往回折
  var yl = Math.min(-20, Math.min(A[1], D[1]) - 30);
  var la = comm ? Q(A[0] * 0.18, A[1] * 0.18, -60) : Q(-26, yl, -60), ld = comm ? Q(D[0] * 0.18, D[1] * 0.18, -60) : Q(26, yl, -60);
  // 有换向器时先折到转轴旁再接半环；没有时从角上先往前伸 24，再直接拉到引线端点，不来回折
  tube([Q(A[0], A[1], 0), comm ? Q(A[0] * 0.18, A[1] * 0.18, -30) : Q(A[0], A[1], -24), la], true);
  tube([Q(D[0], D[1], 0), comm ? Q(D[0] * 0.18, D[1] * 0.18, -30) : Q(D[0], D[1], -24), ld], false);
  function out(p, k) { return [p[0] / r * k, p[1] / r * k]; }   // 沿半径往外 k
  var T = [Q(-150, -330, -60), Q(150, -330, -60)], ring = null;
  if (comm) {
    // 换向器：两个半环 E（铜，接 a 端，在 ab 一侧）、F（黄铜，接 d 端），空隙在与 ab 垂直的方向上。厚度只画半环外圆往纸里 30 的一道弧（露在正面外的部分）
    var cm = svgEl(root, 'g', { 'data-part': '换向器' }), eLabels = [], o = Q(0, 0, wc), sh = [Q(0, 0, wc + 30)[0] - o[0], Q(0, 0, wc + 30)[1] - o[1]];
    [[phi, 'E', 'bd-mag-copper'], [phi + Math.PI, 'F', 'bd-mag-brass']].forEach(function (h) {
      var pts = [], back = [], seg = '', g0 = h[0] - Math.PI / 2 + gap, g1 = h[0] + Math.PI / 2 - gap, i, t;
      for (i = 0; i <= 16; i++) { t = g0 + (g1 - g0) * i / 16; pts.push(Q(R1 * Math.cos(t), R1 * Math.sin(t), wc)); }
      for (i = 16; i >= 0; i--) { t = g0 + (g1 - g0) * i / 16; pts.push(Q(R0 * Math.cos(t), R0 * Math.sin(t), wc)); }
      for (i = 0; i <= 32; i++) {
        t = g0 + (g1 - g0) * i / 32;
        var q = [o[0] + R1 * s * Math.cos(t) + sh[0], o[1] - R1 * s * Math.sin(t) + sh[1]], vis = Math.hypot(q[0] - o[0], q[1] - o[1]) > R1 * s + 1;
        seg += vis ? (back.length ? ' L ' : ' M ') + q[0].toFixed(1) + ' ' + q[1].toFixed(1) : '';
        back = vis ? [q] : [];
      }
      if (seg) svgEl(cm, 'path', { d: seg }, 'bd-ink bd-thin');
      magPoly(cm, pts, h[2]);
      // E、F 写在半环中线两侧 50° 处、离左右电刷远的那一边（半环中线上接着引线）；两边一样远时写在左边，右边留给电刷 B 和 d
      var sc = function (t) { return Math.abs(Math.sin(t)) + (Math.cos(t) < 0 ? 0.01 : 0); }, ta = sc(h[0] + 0.87) >= sc(h[0] - 0.87) ? h[0] + 0.87 : h[0] - 0.87;
      eLabels.push([Q(66 * Math.cos(ta), 66 * Math.sin(ta), wc), h[1]]);
    });
    ring = [o[0] + sh[0] / 2, o[1] + sh[1] / 2, R1 * s + 16 * s];
    tube([la, Q(R0 * Math.cos(phi), R0 * Math.sin(phi), -70)], true);
    tube([ld, Q(-R0 * Math.cos(phi), -R0 * Math.sin(phi), -70)], false);
    var br = svgEl(root, 'g', { 'data-part': '电刷' });
    [[-1, 'A'], [1, 'B']].forEach(function (b, k) {
      var p0 = Q(b[0] * R1, -6, wc + 2), p1 = Q(b[0] * (R1 + 40), 6, wc + 2);
      svgEl(br, 'rect', { x: Math.min(p0[0], p1[0]), y: Math.min(p0[1], p1[1]), width: Math.abs(p1[0] - p0[0]), height: Math.abs(p1[1] - p0[1]), rx: 3 * s }, 'bd-brass');
      var e = Q(b[0] * (R1 + 40), 0, wc + 2);
      svgEl(root, 'path', { d: 'M ' + e[0] + ' ' + e[1] + ' C ' + (e[0] + b[0] * 60 * s) + ' ' + e[1] + ' ' + T[k][0] + ' ' + (T[k][1] - 120 * s) + ' ' + T[k][0] + ' ' + T[k][1] }, 'bd-wire');
      svgEl(root, 'text', { x: e[0] + b[0] * 16 * s, y: e[1] + 44 * s, 'text-anchor': 'middle' }, 'bd-label', b[1]);   // A、B 写在电刷外端的下方
    });
    eLabels.forEach(function (l) { svgEl(root, 'text', { x: l[0][0], y: l[0][1] + 11, 'text-anchor': 'middle' }, 'bd-label', l[1]); });
  } else {
    // a 端的线向左下、d 端的线向右下引到两个接线端，起点分开，不和转轴、折弯挤在一起
    svgEl(root, 'path', { d: 'M ' + la[0] + ' ' + la[1] + ' C ' + (la[0] - 50 * s) + ' ' + (la[1] + 90 * s) + ' ' + T[0][0] + ' ' + (T[0][1] - 140 * s) + ' ' + T[0][0] + ' ' + T[0][1] }, 'bd-wire');
    svgEl(root, 'path', { d: 'M ' + ld[0] + ' ' + ld[1] + ' C ' + (ld[0] + 50 * s) + ' ' + (ld[1] + 90 * s) + ' ' + T[1][0] + ' ' + (T[1][1] - 140 * s) + ' ' + T[1][0] + ' ' + T[1][1] }, 'bd-wire');
  }
  T.forEach(function (t) { svgEl(root, 'circle', { cx: t[0], cy: t[1], r: 7 * s }, 'bd-dot-wire'); });
  var lab = function (p, t) { svgEl(root, 'text', { x: p[0], y: p[1] + 11, 'text-anchor': 'middle' }, 'bd-label bd-italic', t); };
  // 电流和受力
  if (iab) {
    [[A, iab], [D, -iab]].forEach(function (e) {
      var o2 = out(e[0], 94), p = Q(o2[0], o2[1], Lc * 0.25 - e[1] * 36), q = Q(o2[0], o2[1], Lc * 0.25 + e[1] * 36);   // 电流朝纸里（+w）时 iab > 0；画在边的前段、线圈里侧，和受力箭头错开
      svgEl(root, 'line', { x1: p[0], y1: p[1], x2: q[0], y2: q[1] }, 'bd-mag-field');
      var dd = [q[0] - p[0], q[1] - p[1]], m = Math.hypot(dd[0], dd[1]);
      magArrow(root, q, [dd[0] / m, dd[1] / m], 10, 8, 'bd-dot-observe');
      var f = Q(e[0][0], e[0][1], Lc * 0.6);
      magVector(root, f, [f[0], f[1] - Math.sign(e[1] * -Bx) * 100 * s], 'observe');
    });
  }
  // a、b、c、d 贴着各自的角：a、d 在前端朝外侧（离转轴远的左或右）横移 28，让开往下走的引线；b、c 在里端顺着边再往里 34。
  // 线圈平面差不多正对视线（转到约 126° 或 306°，两条边在画面上叠成一条线）时，ab 的字母挪到这条线的一侧，cd 的挪到另一侧
  var rd = [c, -sn], dz = [0.36 / 0.616, -0.5 / 0.616], edge = Math.abs(rd[0] * dz[1] - rd[1] * dz[0]) < 0.45;
  function corner(P, w, k, sg, hx) {
    var p = Q(P[0], P[1], w);
    if (edge) return [p[0] - dz[1] * 26 * s * sg, p[1] + dz[0] * 26 * s * sg];
    return k ? Q(P[0], P[1], w + k) : [p[0] + hx * 28 * s, p[1]];
  }
  var sa = A[0] >= 0 ? 1 : -1, ha = Math.abs(A[0]) > 1 ? sa : -1;
  lab(corner(A, 0, 0, sa, ha), 'a'); lab(corner(A, Lc, 34, sa), 'b'); lab(corner(D, Lc, 34, -sa), 'c'); lab(corner(D, 0, 0, -sa, -ha), 'd');
  // 名称：线圈的引线落在画面上靠左那条边的中段（落点在受力箭头前面，向左引出不碰箭头）
  var left = Q(A[0], A[1], 0)[0] <= Q(D[0], D[1], 0)[0] ? A : D;
  var anchors = { 磁体: Q(280, -40, 130), 线圈: Q(left[0], left[1], Lc * 0.38), 换向器: Q(-25.5, -25.5, wc), 电刷: Q(R1 + 30, 0, wc + 2) };
  var box = [Q(-280, -330, 0)[0], Q(280, 120, 250)[1], Q(280, 0, 250)[0], T[0][1] + 20 * s];
  var res = magFinish(root, anchors, opts, box, { 磁体: 'right', 线圈: 'left', 换向器: 'bottom', 电刷: 'bottom' }, comm ? ['磁体', '线圈', '换向器', '电刷'] : ['磁体', '线圈']);
  // 换向器高亮：一圈规则的圆环，不用描边光圈（光圈会顺着空隙描出波浪边）
  var cg = root.querySelector('[data-part="换向器"]');
  if (cg && ring && cg.classList.contains('bd-mag-focus')) { cg.classList.remove('bd-mag-focus'); svgEl(cg, 'circle', { cx: ring[0], cy: ring[1], r: ring[2] }, 'bd-mag-ring'); }
  res.current = iab; res.torque = torque; res.balance = balance;
  res.terminals = cur >= 0 ? { pos: T[0], neg: T[1] } : { pos: T[1], neg: T[0] };
  return res;
}
