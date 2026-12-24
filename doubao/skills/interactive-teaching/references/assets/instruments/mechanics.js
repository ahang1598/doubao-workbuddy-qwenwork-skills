/* 器材 · 力学与长度测量：ruler（刻度尺）、stopwatch（停表）、springScale（弹簧测力计）、spring（弹簧）、
 * balance（托盘天平）、weights（钩码）、pulley（滑轮）、lever（杠杆）、trolley（小车）。
 * 依赖 components.js 的 svgEl、tickText，art.js 的 art()、shine()、rod()、metalWire()、callouts()。约定见 instruments.md。
 * 画法「线描 + 材质」：固定外形用 art() 摆放（停表、天平、钩码、杠杆支架、滑轮轴、小车、测力计拉环），
 * 随参数变长变短的部分（尺身、弹簧、测力计外壳、杠杆横杆、滑轮）在这里用材质类和 token 画。
 * 角度统一按 SVG 方向：正值顺时针，即右侧向下。 */

// 刻度尺（人教八上图 1.1-3 甲）：水平的透明塑料直尺，刻度从上边缘垂下：毫米短线、5 mm 中线、厘米长线，
// 数字写在厘米长线下方，单位 cm 写在最后一个数字后面。(x, y) 是零刻度线与尺上边缘的交点。
// opts = { length（厘米数）, unit（每厘米的设计像素，默认 60）, minor（每厘米小格数，默认 10，即分度值 1 mm） }。
// 尺身半透明，贴在被测物体上时看得见物体的边。返回 { x: 厘米换算成横坐标 }，页面用它摆被测物体、算估读值。
function ruler(parent, x, y, opts) {
  var u = opts.unit || 60, m = opts.minor || 10, L = opts.length, w = L * u + 112;
  function X(cm) { return x + cm * u; }
  svgEl(parent, 'rect', { x: x - 24, y: y, width: w, height: 96, rx: 4 }, 'bd-plastic');
  svgEl(parent, 'path', { d: 'M ' + (x - 22) + ' ' + (y + 80) + ' H ' + (x - 26 + w), style: 'stroke: var(--glass-line); stroke-width: 2px' });   // 尺的斜面下沿
  shine(parent, 'M ' + (x - 14) + ' ' + (y + 88) + ' H ' + (x + 2 * u), 3);   // 下沿高光
  for (var i = 0; i <= L * m; i++) {
    var len = i % m === 0 ? 36 : i % (m / 2) === 0 ? 26 : 16;
    svgEl(parent, 'line', { x1: X(i / m), y1: y, x2: X(i / m), y2: y + len }, 'bd-scale' + (i % m === 0 ? ' bd-scale-major' : ''));
    if (i % m === 0) svgEl(parent, 'text', { x: X(i / m), y: y + 68, 'text-anchor': 'middle', style: 'stroke: none' }, 'bd-label bd-tick', String(i / m));
  }
  svgEl(parent, 'text', { x: X(L) + 36, y: y + 68, style: 'stroke: none' }, 'bd-label bd-tick', 'cm');
  return { x: X };
}

// 内部：向下的 J 形金属挂钩。(x, y) 是钩杆上端，stem 是钩杆长度。返回钩底挂重物的点。
function mechHook(parent, x, y, stem) {
  var r = 14, hy = y + stem;
  metalWire(parent, 'M ' + x + ' ' + y + ' V ' + hy + ' A ' + r + ' ' + r + ' 0 1 1 ' + (x - r) + ' ' + (hy + r));
  return [x, hy + 2 * r];
}

// 内部：绕 (cx, cy) 顺时针转 deg 度后的点，与 SVG rotate(deg cx cy) 一致。
function mechRot(cx, cy, deg, dx, dy) {
  var a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
  return [cx + dx * c - dy * s, cy + dx * s + dy * c];
}

// 停表（人教八上图 1.1-7 甲）：(x, y) 是大表盘中心。
// 大表盘读秒，指针转一圈 30 s，分度值 0.1 s，共 300 小格。照教材的表盘：黑字 2、4…30 标在双数秒，
// 红字 31、33…59 标在单数秒，和黑字交错、略靠里、小一号；小表盘在中心上方，刻度红色，读分，0…15 min，每小格 0.5 min。
// 分针随时间连续转动：分针过了半分钟刻度线，大表盘读内圈红字 30…60 s。
// opts = { value（秒，0…900） }。超过 15 min 两针照实转过一圈，换警示色。
// 返回 { crown: 按钮顶端坐标, over }。
function stopwatch(parent, x, y, opts) {
  var t = Math.max(0, opts.value || 0), over = t > 900, R = 264, sy = y - 92, sr = 62;
  var hand = over ? 'bd-alert' : 'bd-observe', dot = over ? 'bd-dot-alert' : 'bd-dot-observe';
  function at(cx, cy, r, k, n) { var a = 2 * Math.PI * k / n - Math.PI / 2; return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; }
  art(parent, 'stopwatch', x, y);   // 金属表壳、提环、按钮、白表盘
  for (var k = 0; k < 300; k++) {
    var len = k % 10 === 0 ? 24 : k % 5 === 0 ? 16 : 10, p = at(x, y, R, k, 300), q = at(x, y, R - len, k, 300);
    svgEl(parent, 'line', { x1: p[0], y1: p[1], x2: q[0], y2: q[1] }, 'bd-scale' + (k % 10 === 0 ? ' bd-scale-major' : ''));
    if (k % 20 === 0) {
      var o = at(x, y, R - 52, k, 300);
      svgEl(parent, 'text', { x: o[0], y: o[1] + 11, 'text-anchor': 'middle' }, 'bd-label bd-tick bd-mech-num', String(k / 10 || 30));
    } else if (k % 10 === 0) {
      var n = at(x, y, 0.93 * (R - 52), k, 300);
      svgEl(parent, 'text', { x: n[0], y: n[1] + 8, 'text-anchor': 'middle' }, 'bd-label bd-tick bd-mech-num-sm bd-mech-red', String(k / 10 + 30));
    }
  }
  // 小表盘：数字在刻度圈里面，分针短，针尖够不到数字
  for (var j = 0; j < 30; j++) {
    var a1 = at(x, sy, sr - 4, j, 30), a2 = at(x, sy, sr - 4 - (j % 2 === 0 ? 12 : 7), j, 30);
    svgEl(parent, 'line', { x1: a1[0], y1: a1[1], x2: a2[0], y2: a2[1] }, 'bd-scale bd-mech-scale-red' + (j % 2 === 0 ? ' bd-scale-major' : ''));
    if (j % 10 === 0) { var m = at(x, sy, sr - 26, j, 30); svgEl(parent, 'text', { x: m[0], y: m[1] + 8, 'text-anchor': 'middle' }, 'bd-label bd-tick bd-mech-num bd-mech-num-sm', String(j / 2)); }
  }
  var mt = at(x, sy, 22, (t % 900) / 30, 30);
  svgEl(parent, 'line', { x1: x, y1: sy, x2: mt[0], y2: mt[1] }, 'bd-main ' + hand);
  svgEl(parent, 'circle', { cx: x, cy: sy, r: 7 }, dot);
  // 大表盘秒针，带短尾
  var st = at(x, y, R - 4, t % 30, 30), tail = at(x, y, -44, t % 30, 30);
  svgEl(parent, 'line', { x1: tail[0], y1: tail[1], x2: st[0], y2: st[1] }, 'bd-main bd-focus ' + hand);
  svgEl(parent, 'circle', { cx: x, cy: y, r: 12 }, dot);
  return { crown: [x, y - 364], over: over };
}

// 弹簧测力计（板式，外形照人教八下图 7.2-2 乙「条形盒测力计」和九年级图 13.1-8 照片）：顶端拉环，细长的青色外壳（宽:高约 1:3.6），
// 白色刻度板，中间竖槽里是弹簧和指针，槽两侧都有刻度线，数字在左侧。弹簧上端挂在槽顶的挂销上；
// 拉杆从指针往下穿出外壳，从外壳底边中间的端盖伸出，下端是挂钩。(x, y) 是顶端拉环的最高点。
// opts = { value（N）, max（量程，默认 5）, minor（分度值，默认 0.2）, height（刻度段长度，默认 250，即 0.2 N 一小格 10 像素） }。
// 0…5 N，每 1 N 分 5 小格，分度值 0.2 N。挂钩随指针一起下移，满量程时比零点低 height；零点时挂钩底在 y + 598。
// 超过量程指针停在槽底，示数为负（未调零、向上推）时停在槽顶，都换警示色。
// 返回 { ring: 拉环挂点, hook: 挂钩挂重物的点, over, under }。
function springScale(parent, x, y, opts) {
  var max = opts.max || 5, minor = opts.minor || 0.2, H = opts.height || 250, u = H / max, v = opts.value || 0;
  var top = y + 40, y0 = top + 170, bottom = y0 + H + 70, slot = bottom - 20, pin = top + 32, over = v > max, under = v < 0;
  var py = over ? y0 + H + 16 : under ? y0 - 24 : y0 + v * u, warn = over || under;
  art(parent, 'spring-scale-ring', x, y);   // 拉环
  svgEl(parent, 'rect', { x: x - 68, y: top, width: 136, height: bottom - top, rx: 14 }, 'bd-mech-case');
  shine(parent, 'M ' + (x - 63) + ' ' + (top + 24) + ' V ' + (top + 96), 4);
  svgEl(parent, 'rect', { x: x - 58, y: top + 12, width: 116, height: bottom - top - 24, rx: 6 }, 'bd-device bd-thin');   // 刻度板
  svgEl(parent, 'rect', { x: x - 13, y: top + 20, width: 26, height: slot - top - 20, rx: 6, style: 'fill: var(--fill)' }, 'bd-ink bd-thin');   // 槽
  var n = Math.round(max / minor), per = Math.round(1 / minor);
  for (var i = 0; i <= n; i++) {
    var yy = y0 + i * minor * u, major = i % per === 0, len = major ? 16 : 9;
    svgEl(parent, 'line', { x1: x - 17, y1: yy, x2: x - 17 - len, y2: yy }, 'bd-scale' + (major ? ' bd-scale-major' : ''));
    svgEl(parent, 'line', { x1: x + 17, y1: yy, x2: x + 17 + len, y2: yy }, 'bd-scale' + (major ? ' bd-scale-major' : ''));
    if (major) svgEl(parent, 'text', { x: x - 38, y: yy + 10, 'text-anchor': 'end' }, 'bd-label bd-tick', tickText(i * minor));
  }
  svgEl(parent, 'text', { x: x - 44, y: y0 - 40, 'text-anchor': 'middle' }, 'bd-label bd-tick', 'N');
  svgEl(parent, 'rect', { x: x - 9, y: pin - 3, width: 18, height: 6, rx: 3 }, 'bd-steel bd-thin');   // 槽顶挂销
  spring(parent, x, pin, { length: py - pin, radius: 7, coils: 8, wire: 2.5 });
  if (py < slot - 4) metalWire(parent, 'M ' + x + ' ' + py + ' V ' + (slot - 4));   // 槽里的拉杆，到槽底进外壳
  var hook = mechHook(parent, x, bottom + 8, py - y0 + 32);   // 拉杆从端盖伸出，挂钩随指针下移
  svgEl(parent, 'rect', { x: x - 20, y: bottom - 4, width: 40, height: 20, rx: 6 }, 'bd-steel');   // 端盖
  svgEl(parent, 'line', { x1: x - 22, y1: py, x2: x + 22, y2: py }, 'bd-main bd-focus ' + (warn ? 'bd-alert' : 'bd-observe'));
  return { ring: [x, y], hook: hook, over: over, under: under };
}

// 弹簧：金属螺旋，两端各留一小段直线。(x, y) 是固定端。
// opts = { length（当前总长，像素）, angle（方向，度，默认 90 即竖直向下）, coils（圈数，默认 12）, radius（半径，默认 24）, wire（钢丝粗，默认 3） }。
// 圈数和半径不变，长度变化时只改圈距。每圈是同一种画法：正面半圈是带墨线的亮金属丝，向下微鼓；背面半圈是细线，向上微鼓，
// 疏密不同都看得出是螺旋。返回 { end: 自由端坐标 }。
function spring(parent, x, y, opts) {
  var L = opts.length, a = (opts.angle == null ? 90 : opts.angle) * Math.PI / 180, n = opts.coils || 12, r = opts.radius || 24, w = opts.wire || 3, lead = 16;
  var ux = Math.cos(a), uy = Math.sin(a), T = 2 * Math.PI * n, c = (L - 2 * lead) / T, e = 0.3 * r;
  function pt(s, q) { return (x + ux * s - uy * q) + ' ' + (y + uy * s + ux * q); }
  // 按每一小段的朝向分到正面或背面；同一面相邻的小段连成一条折线
  var paths = { front: 'M ' + pt(0, 0) + ' L ' + pt(lead, 0), back: '' }, side = 'front', prev = pt(lead, 0);
  for (var i = 1, N = n * 24; i <= N; i++) {
    var t = T * i / N, cur = pt(lead + c * t + e * (Math.cos(t) - 1), r * Math.sin(t)), s = Math.cos(t - T / N / 2) > 0 ? 'front' : 'back';
    if (s !== side) { paths[s] += ' M ' + prev; side = s; }
    paths[s] += ' L ' + cur;
    prev = cur;
  }
  paths.front += ' L ' + pt(L, 0);
  if (paths.back) svgEl(parent, 'path', { d: paths.back }, 'bd-mech-coil-back');
  metalWire(parent, paths.front, w, true);
  return { end: [x + ux * L, y + uy * L] };
}

// 托盘天平（人教八上图 6.1-2）：底座、支柱、横梁、标尺、游码、平衡螺母、两个托盘，分度盘在支点正上方，指针从横梁中央向上指。
// (x, y) 是底座底边中点，支点在 (x, y - 220)。
// opts = { tilt（横梁倾角，度，正值右盘下沉，限位 ±10）, rider（游码示数，g）,
//          labels（true 标教材的六个名称：左侧「游码」，右侧「分度盘」「指针」「横梁」「平衡螺母」「标尺」；也可给名称数组只标其中几个）,
//          highlight, hidden（名称数组，见 callouts()） }。
// 标尺 0…5 g，每 1 g 分 5 小格，分度值 0.2 g；数字写在整克刻度线左边，游码压在刻度线右边时数字仍看得见。
// 游码是骑在标尺条上的小滑块，高度和标尺条差不多，读左边缘（描成焦点色）。
// 指针固定在横梁上随横梁转：哪个盘下沉，指针就偏向哪一侧（指针偏左，平衡螺母向右调）。
// 返回 { leftPan, rightPan: 托盘盘口中心, rider: 游码左边缘在横梁中线上的点, riderX: 克数换算成未倾斜时的横坐标 }。
// 名称组带 data-part（名称），页面用它绑点击、淡出。
function balance(parent, x, y, opts) {
  var tilt = Math.max(-10, Math.min(10, opts.tilt || 0)), g = Math.max(0, Math.min(5, opts.rider || 0));
  var py = y - 220, half = 250, S = 380, sx0 = x - S / 2;
  function riderX(gram) { return sx0 + gram / 5 * S; }
  function onBeam(dx, dy) { return mechRot(x, py, tilt, dx, dy); }
  art(parent, 'balance', x, y);   // 底座、支柱、分度盘支架、分度盘
  // 分度盘：以支点为圆心，每 2° 一格，中线加长
  for (var k = -5; k <= 5; k++) {
    var p = mechRot(x, py, 2 * k, 0, -188), q = mechRot(x, py, 2 * k, 0, k === 0 ? -212 : -204);
    svgEl(parent, 'line', { x1: p[0], y1: p[1], x2: q[0], y2: q[1] }, 'bd-scale' + (k === 0 ? ' bd-scale-major' : ''));
  }
  // 托盘：支杆竖直，盘面保持水平
  var pans = [-1, 1].map(function (sgn) {
    var e = onBeam(sgn * half, 0), ty = e[1] - 96;
    art(parent, 'balance-pan', e[0], ty);
    return [e[0], ty];
  });
  // 指针：固定在横梁上，随横梁转
  var tip = onBeam(0, -210);
  svgEl(parent, 'line', { x1: x, y1: py, x2: tip[0], y2: tip[1] }, 'bd-main bd-focus bd-observe');
  // 横梁：标尺、游码、平衡螺母随横梁一起转
  var beam = svgEl(parent, 'g', { transform: 'rotate(' + tilt + ' ' + x + ' ' + py + ')' });
  var look = art(beam, 'balance-beam', x, py);   // 金属横梁、平衡螺母、黑色标尺条
  for (var i = 0; i <= 25; i++) {
    var sx = sx0 + i * S / 25, major = i % 5 === 0;
    svgEl(beam, 'line', { x1: sx, y1: py - 4, x2: sx, y2: py - 4 + (major ? 22 : 12) }, 'bd-scale bd-mech-scale-dark' + (major ? ' bd-scale-major' : ''));
    if (major) svgEl(beam, 'text', { x: sx - 4, y: py + 44, 'text-anchor': 'end' }, 'bd-label bd-tick bd-on-dark', String(i / 5));
  }
  svgEl(beam, 'text', { x: sx0 + S + 24, y: py + 44 }, 'bd-label bd-tick bd-on-dark', 'g');
  look.front();   // 支点轴盖
  var rx = riderX(g);
  svgEl(beam, 'rect', { x: rx - 4, y: py - 8, width: 24, height: 64, rx: 3 }, 'bd-steel');
  svgEl(beam, 'line', { x1: rx, y1: py - 4, x2: rx, y2: py + 52, style: 'stroke-width: 4px' }, 'bd-main bd-observe');   // 读数边
  var out = { leftPan: pans[0], rightPan: pans[1], rider: onBeam(rx - x, 0), riderX: riderX };
  if (opts.labels) {
    var at = { '游码': onBeam(rx + 8 - x, 46), '分度盘': mechRot(x, py, 7, 0, -214), '指针': onBeam(0, -160),
      '横梁': onBeam(266, 0), '平衡螺母': onBeam(319, 0), '标尺': onBeam(240, 28) };
    // 横梁的点在托盘支杆和螺杆之间，先竖着折到螺母上方再引出；游码的点先向下折出标尺条
    var via = { '横梁': [at['横梁'][0], at['横梁'][1] - 40], '游码': [at['游码'][0], at['游码'][1] + 30] };
    var want = Array.isArray(opts.labels) ? opts.labels : Object.keys(at);
    callouts(parent, want.map(function (n) { return { name: n, at: at[n], via: via[n], side: n === '游码' ? 'left' : 'right' }; }),
      [x - 392, y - 470, x + 392, y], { highlight: opts.highlight, hidden: opts.hidden });
  }
  return out;
}

// 钩码：每个 50 g，上钩挂在上一个的下环上，竖直串挂。(x, y) 是最上面挂钩的挂点。
// opts = { count（个数，教材一盒 6 个） }。返回 { top: 挂点, bottom: 最下面下环的底点，可再往下挂 }。
function weights(parent, x, y, opts) {
  var yy = y;
  for (var i = 0; i < opts.count; i++) {
    art(parent, 'weight', x, yy);   // 上钩、黄铜圆柱、下环，每个高 90
    yy += 90;
  }
  return { top: [x, y], bottom: [x, yy] };
}

// 滑轮：(x, y) 是轮轴。opts = { radius（默认 56）, fixed（true 定滑轮，挂在上方横梁；false 动滑轮，下方带挂钩） }。
// 返回 { axle, left, right: 竖直绳子在两侧的切点, hook: 动滑轮挂重物的点（定滑轮没有） }。
function pulley(parent, x, y, opts) {
  var r = opts.radius || 56, fixed = opts.fixed !== false, out = { axle: [x, y], left: [x - r, y], right: [x + r, y] };
  if (fixed) {
    rod(parent, x, y - r - 56, x, y, 20, 'bd-steel');   // 吊杆
    rod(parent, x - 120, y - r - 70, x + 120, y - r - 70, 28, 'bd-iron');   // 横梁
  } else {
    rod(parent, x, y, x, y + r + 30, 20, 'bd-steel');
  }
  // 轮子：金属轮缘、绳槽、轮毂
  svgEl(parent, 'circle', { cx: x, cy: y, r: r }, 'bd-steel');
  svgEl(parent, 'circle', { cx: x, cy: y, r: r - 8 }, 'bd-ink bd-thin');
  svgEl(parent, 'circle', { cx: x, cy: y, r: Math.round(r * 0.45), style: 'stroke: var(--metal-line)' }, 'bd-ink bd-thin');
  art(parent, 'pulley-axle', x, y);   // 轴盖
  if (!fixed) out.hook = mechHook(parent, x, y + r + 30, 12);
  return out;
}

// 杠杆：带等距挂孔的金属横杆和铁支架。(x, y) 是支点。
// opts = { units（每侧孔数，默认 5）, unit（孔距，默认 80）, angle（倾角，度，正值右端下沉） }。
// 两端有平衡螺母，支架高 360，底座底边在 y + 392。
// 返回 { holes: i → 第 i 个孔的坐标（i 取 −units…units，0 是支点）, pivot }。
function lever(parent, x, y, opts) {
  var n = opts.units || 5, u = opts.unit || 80, deg = opts.angle || 0, half = n * u + 28;
  art(parent, 'lever-stand', x, y);   // 铁支柱和底座
  var bar = svgEl(parent, 'g', { transform: 'rotate(' + deg + ' ' + x + ' ' + y + ')' });
  [-1, 1].forEach(function (sgn) { svgEl(bar, 'rect', { x: x + sgn * (half + 12) - 12, y: y - 22, width: 24, height: 44, rx: 4 }, 'bd-iron'); });
  svgEl(bar, 'rect', { x: x - half, y: y - 20, width: 2 * half, height: 40, rx: 8 }, 'bd-steel');
  shine(bar, 'M ' + (x - half + 12) + ' ' + (y - 12) + ' H ' + (x - half + 52), 5);
  for (var i = -n; i <= n; i++) if (i) svgEl(bar, 'circle', { cx: x + i * u, cy: y, r: 8 }, 'bd-device bd-thin');
  svgEl(parent, 'circle', { cx: x, cy: y, r: 12, style: 'fill: var(--metal-hi)' }, 'bd-metal');   // 支点轴
  svgEl(parent, 'circle', { cx: x, cy: y, r: 4, style: 'fill: var(--ink)' });
  return { holes: function (k) { return mechRot(x, y, deg, k * u, 0); }, pivot: [x, y] };
}

// 小车（人教八上图 1.4-1）：长方体车厢加两只小轮，侧视，车头朝右。(x, y) 是两轮着地点连线的中点。
// opts = { angle（所在斜面的倾角，度，正值右低左高，即车头朝下坡） }。
// 返回 { front: 车头中点, back: 车尾中点, top: 车顶中点 }，页面用它放木块、量路程、接挡板。
function trolley(parent, x, y, opts) {
  var deg = opts.angle || 0, g = svgEl(parent, 'g', { transform: 'rotate(' + deg + ' ' + x + ' ' + y + ')' });
  art(g, 'trolley', x, y);   // 车厢、车轮
  return { front: mechRot(x, y, deg, 110, -66), back: mechRot(x, y, deg, -110, -66), top: mechRot(x, y, deg, 0, -112) };
}
