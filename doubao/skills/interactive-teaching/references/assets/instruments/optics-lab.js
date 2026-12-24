// @requires instruments/optics.js
/* 器材 · 光学实验：mediumBoundary（两种介质的界面：水面、玻璃砖），reflectionBoard（探究光的反射：平面镜上可折转的纸板 ENF），
 * glassPlate（探究平面镜成像：白纸上竖立的玻璃板和两支蜡烛），visionCorrection（近视眼、远视眼及其矫正）。
 * 依赖 optics.js 的 ray、angleMark、candle、laser，art.js 的 art()、artDefs()、shine()、callouts()。
 * 共用 opts：labels（名称和字母）、highlight（名称数组：这几部分外加一圈焦点色描边）。
 * 返回 { parts, box, … }：parts 是 { 名称: { anchor } }，元素在 parts[名称].el，页面绑点击、淡出用它。 */

// 部件组：data-part 写名称，名称在 highlight 里时加焦点描边。光线部件（halo 为真）不加滤镜，画完后用 olabHalo 描边。
function olabPart(parent, parts, name, opts, anchor, halo) {
  var g = svgEl(parent, 'g', { 'data-part': name }, !halo && olabLit(opts, name) ? 'bd-opt-focus' : null);
  parts[name] = { anchor: anchor };
  Object.defineProperty(parts[name], 'el', { value: g });
  return g;
}
function olabLit(opts, name) { return (opts.highlight || []).indexOf(name) >= 0; }

// 光线、法线的焦点描边：把 src 里的线（sel，默认光线和箭头的 'path, line'）复制到 layer，先画外扩 9 的焦点色，再画外扩 4 的白缝，圆头圆角，箭头沿三角形外缘走一圈。
// layer 放在界面墨线、法线和直角记号下面，描边不压住它们。
function olabHalo(layer, src, sel) {
  var els = [].slice.call(src.querySelectorAll(sel || 'path, line'));
  [['bd-opt-halo', 18, 'var(--observe-line)'], ['bd-opt-halo-gap', 8, 'var(--surface)']].forEach(function (h) {
    els.forEach(function (el) {
      var solid = /bd-dot-/.test(el.getAttribute('class') || ''), w = 0;
      if (!solid) { try { w = parseFloat(getComputedStyle(el).strokeWidth); } catch (e) { /* 未渲染 */ } w = w || 6; }
      var c = layer.appendChild(el.cloneNode(false));
      c.setAttribute('class', h[0]);
      c.setAttribute('style', 'stroke-width: ' + (w + h[1]) + 'px' + (solid ? '; fill: ' + h[2] : ''));
    });
  });
}

// 图中的字母（N、O、E、F）：衬线斜体。
function olabLetter(parent, x, y, s, anchor) {
  return svgEl(parent, 'text', { x: x, y: y, 'text-anchor': anchor || 'start' }, 'bd-label bd-opt-letter', s);
}

// 角 i、r：弧外贴着写字母，不画色键短线；value 为真时写成「i = 40°」，只有字母是斜体。
function olabAngle(parent, x, y, a, b, letter, value) {
  var m = angleMark(parent, x, y, { a: a, b: b, label: value ? letter + ' = ' + value : letter, key: false, labelCls: 'bd-label bd-opt-letter' });
  var t = parent.lastChild && parent.lastChild.querySelector && parent.lastChild.querySelector('text');
  if (t && value) { t.textContent = letter; svgEl(t, 'tspan', { 'font-style': 'normal' }, null, ' = ' + value); }
  return m;
}

// 法线：灰色虚线。高亮时由 olabHalo 沿整条线垫焦点描边。
function olabDash(g, a) {
  return svgEl(g, 'line', a, 'bd-aux bd-guide bd-dash');
}

// 斜视投影：X 向右、Y 向上、Z 向后（离观察者远）。Z 画成向右上 45°、缩短一半，教材实验装置图都这样画。(x0, y0) 是原点。
function olabProj(x0, y0) {
  var c = Math.SQRT1_2 / 2;
  return function (X, Y, Z) { return [x0 + X + Z * c, y0 - Y - Z * c]; };
}
function olabPoly(pts) { return 'M ' + pts.map(function (p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join(' L ') + ' Z'; }

// 从矩形 b = [x0, y0, x1, y1] 里的点 p 沿方向 d 走到矩形边上的点。
function olabExit(p, d, b) {
  var t = 1e6;
  if (d[0] > 1e-9) t = Math.min(t, (b[2] - p[0]) / d[0]);
  if (d[0] < -1e-9) t = Math.min(t, (b[0] - p[0]) / d[0]);
  if (d[1] > 1e-9) t = Math.min(t, (b[3] - p[1]) / d[1]);
  if (d[1] < -1e-9) t = Math.min(t, (b[1] - p[1]) / d[1]);
  return [p[0] + d[0] * t, p[1] + d[1] * t];
}

// 薄玻璃件（晶状体、眼镜片）：实心淡蓝底（盖住后面的光束）、一道细高光、墨线轮廓。optics.js 的 optGlass 高光宽 7，薄片用这个。
function olabGlass(parent, d, sh) {
  svgEl(parent, 'path', { d: d }, 'bd-opt-lens');
  shine(parent, sh, 3);
  svgEl(parent, 'path', { d: d }, 'bd-glass');
}

// 两种介质的界面：上面是空气，下面是水或玻璃，光在入射点 O 折射（人教版八上图 4.4-2、4.4-3、4.4-7、4.4-8）。(x, y) 是入射点 O。
// opts = { medium: 'water' | 'glass'（默认 'water'）, shape: 'surface'（水面，一大片介质，默认）| 'block'（玻璃砖：上下两个平行表面，左右两端画成断口）,
//          angle（入射角，度，0…85，默认 45；再大光线就贴在界面上了）, from: 'air'（光从左上方的空气射入，默认）| 'medium'（光从左下方的介质射入空气，只用于 surface）,
//          object（水中的物点 [x, y]：光从物点射到 O 再折射进空气，画出折射光线的反向延长线和物点的像；给了它 angle、from 不起作用，只用于 surface）,
//          n（折射率，默认水 1.33、玻璃 1.5）, width（默认 640）, height（O 以上空气的高度，默认 280）, depth（O 以下介质的深度，默认 300；玻璃砖是砖的厚度，默认 width × 0.34，砖长∶厚约 2.9∶1，同教材）,
//          angles（true 标 i、r，'value' 标度数，false 不标；默认 true）, labels（介质名称和 N、O，默认 true）,
//          highlight（'入射光线'、'折射光线'、'出射光线'、'反射光线'、'法线'、'空气'、'水'、'玻璃'、'玻璃砖'） }。
// 光从空气斜射入水或玻璃，折射光线向法线偏折；从水射入空气时偏离法线，入射角超过临界角时没有折射光，只画反射光，返回 total: true。
// 玻璃砖：上表面折射进去，下表面折射出来，出射光线与入射光线平行。物点的像取折射光线反向延长线与过物点的竖直线的交点（物点在 O 正下方时取深度 / n）。
// 返回 { parts, box, O, i, r（折射角，度；全反射时是反射角）, start（入射光线起点）, end（最后一段光线的终点）, exit（玻璃砖的出射点）, image（物点的像）, total }。
function mediumBoundary(parent, x, y, opts) {
  var block = opts.shape === 'block', glass = block || opts.medium === 'glass', n = opts.n || (glass ? 1.5 : 1.33), rad = Math.PI / 180;
  var W = opts.width || 640, H = opts.height || 280, D = opts.depth || (block ? Math.round(W * 0.34) : 300), L = x - W / 2, Rt = x + W / 2;
  var box = [L, y - H, Rt, y + D + (block ? Math.round(H * 0.7) : 0)], parts = {}, O = [x, y];
  artDefs(parent);
  var obj = !block && opts.object, up = !block && (!!obj || opts.from === 'medium'), sx = 1, i;   // up：光从介质射向空气；sx：光线自左向右走为 1
  if (obj) { var vx = x - obj[0], vy = Math.max(obj[1] - y, 1); sx = vx < 0 ? -1 : 1; i = Math.atan2(Math.abs(vx), vy); }
  else i = Math.max(0, Math.min(85, opts.angle == null ? 45 : opts.angle)) * rad;
  var si = Math.sin(i), ci = Math.cos(i), s = up ? n * si : si / n, total = up && s >= 1, r = total ? i : Math.asin(s);
  var d1 = [sx * si, up ? -ci : ci], d2 = total ? [sx * si, ci] : [sx * Math.sin(r), up ? -Math.cos(r) : Math.cos(r)];
  var start = obj ? [obj[0], obj[1]] : olabExit(O, [-d1[0], -d1[1]], box), exit = block ? [x + D * Math.tan(r), y + D] : null;
  var end = block ? olabExit(exit, d1, box) : olabExit(O, d2, box);
  var airSide = up ? sx : -sx, medSide = up ? -sx : sx;   // 空气里、介质里的光线在法线哪一侧
  var name = block ? '玻璃砖' : glass ? '玻璃' : '水', lab = opts.labels !== false;
  // 介质名称放在介质里没有光线的一侧；全反射时两侧都有光线，放在法线右边靠底
  var medAt = total ? [x + 24, y + D - 28] : [medSide > 0 ? L + 32 : Rt - 32, y + (block ? D / 2 : D * 0.62)], medLeft = total || medSide > 0;

  // 介质：水平涂淡蓝，水面一道墨线；玻璃砖四周墨线，左右两端画成断口（教材画法，表示砖没画完）。
  // 墨线画在光线焦点描边的上面，描边不压住界面
  var gm = olabPart(parent, parts, name, opts, medAt), dBlk;
  if (block) {
    var wave = function (xe, k) {   // 断口：k = 1 从上往下画，-1 从下往上画
      var a = k > 0 ? y : y + D, h = k * D;
      return ' C ' + (xe + 12 * k) + ' ' + (a + h * 0.2) + ' ' + (xe - 12 * k) + ' ' + (a + h * 0.32) + ' ' + xe + ' ' + (a + h * 0.5) +
        ' S ' + (xe - 12 * k) + ' ' + (a + h * 0.82) + ' ' + xe + ' ' + (a + h);
    };
    dBlk = 'M ' + L + ' ' + y + ' H ' + Rt + wave(Rt, 1) + ' H ' + L + wave(L, -1) + ' Z';
    svgEl(gm, 'path', { d: dBlk }, 'bd-opt-glass');
    shine(gm, 'M ' + (L + 36) + ' ' + (y + 14) + ' H ' + (L + 36 + W * 0.26), 6);
  } else {
    svgEl(gm, 'rect', { x: L, y: y, width: W, height: D }, glass ? 'bd-opt-glass' : 'bd-opt-water');
  }
  var halo = svgEl(parent, 'g');
  if (block) svgEl(parent, 'path', { d: dBlk }, 'bd-glass');
  else svgEl(parent, 'line', { x1: L, y1: y, x2: Rt, y2: y }, 'bd-ink');
  var gAir = olabPart(parent, parts, '空气', opts, [airSide < 0 ? Rt - 24 : L + 24, y - H + 32]);

  // 法线：过入射点垂直于界面的虚线；O 处一个直角记号，画在空气一侧没有光线的那边
  var gn = olabPart(parent, parts, '法线', opts, [x, y - H * 0.6], true), nEnd = block ? y + D * 0.55 : y + D;
  olabDash(gn, { x1: x, y1: y - H, x2: x, y2: nEnd });
  if (block) olabDash(gn, { x1: exit[0], y1: y + D * 0.45, x2: exit[0], y2: box[3] });
  if (olabLit(opts, '法线')) olabHalo(halo, gn, 'line');
  svgEl(gn, 'path', { d: 'M ' + (x - airSide * 18) + ' ' + y + ' V ' + (y - 18) + ' H ' + x }, 'bd-ink bd-thin');

  if (lab) {
    svgEl(gAir, 'text', { x: parts['空气'].anchor[0], y: parts['空气'].anchor[1] + 11, 'text-anchor': airSide < 0 ? 'end' : 'start' }, 'bd-label', '空气');
    svgEl(gm, 'text', { x: medAt[0], y: medAt[1] + 11, 'text-anchor': medLeft ? 'start' : 'end' }, 'bd-label', name);
    olabLetter(gn, x - airSide * 18, y - H + 40, 'N', airSide < 0 ? 'start' : 'end');
    // O 标在介质里没有光线的一侧；全反射时介质里两侧都有光线，标在空气一侧没有光线的右上
    if (total) olabLetter(parent, x + 16, y - 16, 'O');
    else olabLetter(parent, x - medSide * 14, y + 40, 'O', medSide > 0 ? 'end' : 'start');
  }

  // 光线：入射、折射（玻璃砖里）、出射；物点的像用细虚线（反向延长线）
  var mid = function (p, q) { return [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]; };
  var segs = [['入射光线', start, O]];
  if (block) segs.push(['折射光线', O, exit], ['出射光线', exit, end]);
  else segs.push([total ? '反射光线' : '折射光线', O, end]);
  segs.forEach(function (sg) {
    var g = olabPart(parent, parts, sg[0], opts, mid(sg[1], sg[2]), true);
    ray(g, sg[1][0], sg[1][1], { points: [sg[2]] });
    if (olabLit(opts, sg[0])) olabHalo(halo, g);
  });
  var image = null;
  if (obj) {
    svgEl(parent, 'circle', { cx: obj[0], cy: obj[1], r: 10 }, 'bd-dot-subject');
    if (!total) {
      image = [obj[0], Math.abs(vx) < 1 ? y + vy / n : y + Math.abs(vx) / Math.tan(r)];
      ray(parent, x, y, { points: [image], virtual: true, cls: 'bd-guide' });
      svgEl(parent, 'circle', { cx: image[0], cy: image[1], r: 10 }, 'bd-dot-compare');
    }
  }

  // 入射角、折射角：光线与法线的夹角；垂直入射时都是 0，不画弧
  if (opts.angles !== false && i > 0.5 * rad) {
    var val = opts.angles === 'value', deg = function (v) { return val ? Math.round(v / rad) + '°' : null; };
    // 两边传到线的端点：标签不压在法线、光线上
    olabAngle(parent, x, y, start, [x, up ? nEnd : y - H], 'i', deg(i));
    olabAngle(parent, x, y, block ? exit : end, [x, up && !total ? y - H : nEnd], 'r', deg(r));
  }
  var out = { parts: parts, box: box, O: O, i: Math.round(i / rad * 10) / 10, r: Math.round(r / rad * 10) / 10, start: start, end: end, total: total };
  if (exit) out.exit = exit;
  if (image) out.image = image;
  return out;
}

// 探究光反射时的规律（人教版八上图 4.2-2、4.2-3）：平面镜平放在桌上，白纸板 ENF 竖立在镜面上，折痕 ON 垂直于镜面。斜视图：
// 镜面画成平行四边形，纸板正对观察者；纸板 NOF 向后折转时画成向右上方退去的平行四边形，上面看不到反射光。(x, y) 是入射点 O（纸板底边中点）。
// opts = { angle（入射角，度，0…85，默认 40）, fold（纸板 NOF 向后折转的角度，度，0…90，默认 0）, reverse（光沿 FO 射入、沿 OE 射出：光路可逆，默认 false）,
//          width（纸板宽，默认 560）, height（纸板高，默认 400）, laser（在入射光线起点画激光笔，默认 true）,
//          angles（true 标 i、r，'value' 标度数，false 不标；默认 true）, labels（字母 E、N、F、O，默认 true）,
//          highlight（'平面镜'、'纸板 EON'、'纸板 NOF'、'法线'、'入射光线'、'反射光线'） }。
// 光线贴着纸板射到 O，入射光线、反射光线和法线都在纸板上；折转后反射光不在纸板 NOF 上，不画。
// 返回 { parts, box, O, N（法线上端）, start（入射光线起点）, end（反射光线在纸板上的终点；折转时是纸板展平时的位置）, shown（反射光线画在纸板上） }。
function reflectionBoard(parent, x, y, opts) {
  var W = opts.width || 560, H = opts.height || 400, hw = W / 2, rad = Math.PI / 180, parts = {}, O = [x, y];
  var i = Math.max(0, Math.min(85, opts.angle == null ? 40 : opts.angle)) * rad, phi = Math.max(0, Math.min(90, opts.fold || 0)) * rad;
  var P = olabProj(x, y), rev = !!opts.reverse, flat = phi < 1e-3, si = Math.sin(i), ci = Math.cos(i);
  // 纸板上的点用 (u, v)：u 从折痕量起，向 E 为负、向 F 为正；v 从镜面向上。纸板 NOF 绕折痕向后转 phi
  function on(u, v) { return u <= 0 ? P(u, v, 0) : P(u * Math.cos(phi), v, u * Math.sin(phi)); }
  artDefs(parent);

  // 平面镜：镜面浅蓝，前、右两个侧面是镜子的厚度（银色）；纸板底边在镜面前后 44% 处（教材比例），镜面前方一道高光
  var z0 = -440, z1 = 320, th = 14;
  var gm = olabPart(parent, parts, '平面镜', opts, P(-hw * 0.6, 0, -260));
  svgEl(gm, 'path', { d: olabPoly([P(-hw, 0, z0), P(hw, 0, z0), P(hw, -th, z0), P(-hw, -th, z0)]) }, 'bd-steel');
  svgEl(gm, 'path', { d: olabPoly([P(hw, 0, z0), P(hw, 0, z1), P(hw, -th, z1), P(hw, -th, z0)]) }, 'bd-steel');
  svgEl(gm, 'path', { d: olabPoly([P(-hw, 0, z0), P(hw, 0, z0), P(hw, 0, z1), P(-hw, 0, z1)]) }, 'bd-opt-mirror');
  var s0 = P(-hw * 0.78, 0, -380), s1 = P(-hw * 0.1, 0, -120);
  shine(gm, 'M ' + s0.join(' ') + ' L ' + s1.join(' '), 4);

  // 纸板：两半白纸板，折痕 ON 是虚线。光线的焦点描边垫在纸板墨线、法线和直角记号下面
  var gE = olabPart(parent, parts, '纸板 EON', opts, on(-hw * 0.5, H * 0.5));
  svgEl(gE, 'rect', { x: x - hw, y: y - H, width: hw, height: H, style: 'stroke: none' }, 'bd-device');
  var gF = olabPart(parent, parts, '纸板 NOF', opts, on(hw * 0.5, H * 0.5));
  svgEl(gF, 'path', { d: olabPoly([on(0, 0), on(hw, 0), on(hw, H), on(0, H)]), style: 'stroke: none' }, 'bd-device');
  var halo = svgEl(parent, 'g');
  svgEl(parent, 'path', { d: olabPoly([on(0, H), P(-hw, H, 0), P(-hw, 0, 0), on(0, 0), on(hw, 0), on(hw, H)]) }, 'bd-ink');
  var gn = olabPart(parent, parts, '法线', opts, [x, y - H * 0.6], true);
  olabDash(gn, { x1: x, y1: y, x2: x, y2: y - H });
  if (olabLit(opts, '法线')) olabHalo(halo, gn, 'line');
  // O 处直角记号画在纸板 NOF 上（教材画法）：折转后随纸板斜切成小平行四边形，离开 EON 上的入射光线
  svgEl(gn, 'path', { d: 'M ' + on(18, 0).join(' ') + ' L ' + on(18, 18).join(' ') + ' L ' + on(0, 18).join(' ') }, 'bd-ink bd-thin');

  // 光线：从纸板边上射到 O；入射光线在哪一半纸板上由 reverse 定
  var t = Math.min(si > 1e-6 ? hw / si : 1e6, H / ci), k = rev ? 1 : -1;
  var start = on(k * t * si, t * ci), end = on(-k * t * si, t * ci);
  var N = [x, y - H], lab = opts.labels !== false;
  if (lab) {
    // 字母 E、F 标在纸板上角，光线太近时挪到光线下方；N 标在折痕上端左侧，光线贴近法线时让到光线左边 14 处
    var near = function (u, v) { return Math.abs(Math.abs(u) * ci - v * si) < 28; };
    [[-1, 'E', gE], [1, 'F', gF]].forEach(function (e) {
      var u = e[0] * (hw - 34), v = H - 50;
      if (near(u, v)) v = Math.max(34, (hw - 34) * ci / Math.max(si, 1e-6) - 60);
      var p = on(u, v);
      olabLetter(e[2], p[0], p[1] + 11, e[1], 'middle');
    });
    var nx = near(26, H - 40) ? x - (H - 18) * si / ci - 3 - 14 : x - 12;   // 光线半宽 3
    olabLetter(gn, nx, y - H + 40, 'N', 'end');
    olabLetter(parent, x, y + 46, 'O', 'middle');
  }
  var gi = olabPart(parent, parts, '入射光线', opts, [(start[0] + x) / 2, (start[1] + y) / 2], true), gir = svgEl(gi, 'g');
  ray(gir, start[0], start[1], { points: [O], arrowAt: 0.4 });   // 箭头都放在离起点 0.4 处：垂直入射时入射、反射光线重合，两个箭头才错开
  if (olabLit(opts, '入射光线')) olabHalo(halo, gir);
  var shown = flat;
  if (shown) {
    var gr = olabPart(parent, parts, '反射光线', opts, [(end[0] + x) / 2, (end[1] + y) / 2], true);
    ray(gr, x, y, { points: [end], arrowAt: 0.4 });
    if (olabLit(opts, '反射光线')) olabHalo(halo, gr);
  }
  var len = Math.hypot(x - start[0], y - start[1]) || 1, dir = [(x - start[0]) / len, (y - start[1]) / len];
  if (opts.laser !== false) laser(gi, start[0], start[1], { angle: Math.atan2(-dir[1], dir[0]) / rad });

  // 角：只在平展的纸板上标（折转的一半是斜的，弧画不准）
  if (opts.angles !== false && i > 0.5 * rad) {   // 垂直入射时入射角、反射角都是 0，不画弧
    var deg = opts.angles === 'value' ? Math.round(i / rad) + '°' : null;
    if (!rev || flat) olabAngle(parent, x, y, start, N, 'i', deg);
    if (shown) olabAngle(parent, x, y, end, N, 'r', deg);
  }
  var tail = [start[0] - dir[0] * 220, start[1] - dir[1] * 220], cs = [P(-hw, -th, z0), P(hw, -th, z0), P(hw, 0, z1), on(hw, H), [x - hw, y - H]];
  if (opts.laser !== false) cs.push(tail);
  var box = [Math.min.apply(null, cs.map(function (p) { return p[0]; })), Math.min.apply(null, cs.map(function (p) { return p[1]; })),
    Math.max.apply(null, cs.map(function (p) { return p[0]; })), Math.max.apply(null, cs.map(function (p) { return p[1]; }))];
  return { parts: parts, box: box, O: O, N: N, start: start, end: end, shown: shown };
}

// 探究平面镜成像的装置（人教版八上图 4.3-2）：白纸铺在桌上，纸上竖立一块透明玻璃板，两端用小木块夹住；前面放点燃的蜡烛 A，后面移动未点燃的蜡烛 B。
// 斜视图，(x, y) 是玻璃板底边中点（纸上沿玻璃板画的那条线的中点）。
// opts = { a（蜡烛 A 到玻璃板的距离，默认 150）, ax（A 的左右位置，相对 x，默认 -40）, b（蜡烛 B 到玻璃板的距离，默认等于 a）, bx（默认等于 ax）,
//          tilt（玻璃板顶端向后倾斜的角度，度，负值向前，默认 0；倾斜时像偏低或偏高，B 不能与像重合）,
//          screen（在像的位置放光屏、拿走 B：光屏上没有像，默认 false）, marks（用虚线把 A 和 B 的位置连起来，B 与 A 左右对齐时标出连线与玻璃板的直角，默认 false）,
//          width（玻璃板宽，默认 340）, height（玻璃板高，默认 260）, labels（标 A、B，默认 true）, highlight（'白纸'、'玻璃板'、'蜡烛A'、'蜡烛B'、'像'、'光屏'） }。
// 距离是纸面上的真实长度，斜视图里画成向右上 45°、缩短一半。A 的像是 A 关于玻璃板所在平面的对称图形，半透明、虚线轮廓，只在透过玻璃板看得到的范围里画。
// 比例照教材图：纸宽是玻璃板宽的 1.1 倍，纸前后边在图上的落差约为纸宽的 0.65，玻璃板在纸的前后 57% 处；木块长是板宽的一成。
// 返回 { parts, box, A（A 的底面中心）, B（B 或光屏的底面中心）, image（像的底面中心；倾斜时离开纸面）, u（物距）, v（像距）, match（B 与像重合） }。
function glassPlate(parent, x, y, opts) {
  var W = opts.width || 340, H = opts.height || 260, rad = Math.PI / 180, th = (opts.tilt || 0) * rad, parts = {};
  var a = opts.a == null ? 150 : opts.a, ax = opts.ax == null ? -40 : opts.ax, b = opts.b == null ? a : opts.b, bx = opts.bx == null ? ax : opts.bx;
  var P = olabProj(x, y), ch = 110, fl = 56, c = Math.SQRT1_2 / 2;   // 烛身高、火焰高
  function plate(X, h) { return P(X, h * Math.cos(th), h * Math.sin(th)); }   // 玻璃板上离底边 h 高的点
  artDefs(parent);
  var pw = W * 0.55, zr = 1.3 * pw / c, z0 = -0.57 * zr, z1 = 0.43 * zr, A = P(ax, 0, -a), B = P(bx, 0, b);   // 纸半宽；纸前后深 zr，图上落差 = 纸宽 × 0.65
  var I3 = [ax, -a * Math.sin(2 * th), a * Math.cos(2 * th)], up = [Math.cos(2 * th), Math.sin(2 * th)], I = P(I3[0], I3[1], I3[2]);   // 像的底面、像的竖直方向（Y、Z 分量）

  // 白纸和纸上沿玻璃板画的线
  var gp = olabPart(parent, parts, '白纸', opts, P(pw * 0.7, 0, z0 + 60));
  svgEl(gp, 'path', { d: olabPoly([P(-pw, 0, z0), P(pw, 0, z0), P(pw, 0, z1), P(-pw, 0, z1)]) }, 'bd-device');
  svgEl(gp, 'line', { x1: x - pw + 12, y1: y, x2: x + pw - 12, y2: y }, 'bd-ink bd-thin');
  if (opts.marks) {
    svgEl(gp, 'line', { x1: A[0], y1: A[1], x2: B[0], y2: B[1] }, 'bd-aux bd-guide bd-dash');
    if (Math.abs(bx - ax) < 4) {
      var m0 = P(ax + 16, 0, 0), m1 = P(ax + 16, 0, 16), m2 = P(ax, 0, 16);
      svgEl(gp, 'path', { d: 'M ' + m0.join(' ') + ' L ' + m1.join(' ') + ' L ' + m2.join(' ') }, 'bd-ink bd-thin');
    }
  }

  // 玻璃板后面：蜡烛 B（不点燃）或光屏
  if (opts.screen) {
    var S = P(ax, 0, a), gs = olabPart(parent, parts, '光屏', opts, [S[0], S[1] - 100]);
    svgEl(gs, 'rect', { x: S[0] - 70, y: S[1] - 190, width: 140, height: 184, rx: 3 }, 'bd-device');   // 白屏板，同 lightScreen 的正面
    art(gs, 'screen-clamp', S[0], S[1]);
    B = S;
  } else {
    var gb = olabPart(parent, parts, '蜡烛B', opts, [B[0], B[1] - ch / 2]);
    svgEl(gb, 'rect', { x: B[0] - 22, y: B[1] - ch, width: 44, height: ch, rx: 4 }, 'bd-wax');
    art(gb, 'candle-top', B[0], B[1] - ch);
  }

  // 两端的木块：板后的半块先画，透过玻璃板看得淡一层；板前的半块画在玻璃板上面，盖住板的下沿
  var blocks = [-1, 1].map(function (s) { return art(parent, 'glass-plate-block', x + s * (W / 2 - 0.105 * W), y); });

  // 玻璃板：淡蓝透明，盖在板后的东西上；A 的像画在板上，裁到板的范围里
  var G = olabPoly([plate(-W / 2, 0), plate(W / 2, 0), plate(W / 2, H), plate(-W / 2, H)]);
  svgEl(parent, 'path', { d: G }, 'bd-glass-dense');
  if (!opts.screen) {
    var id = 'bd-opt-clip-' + Math.random().toString(36).slice(2, 9), cp = svgEl(parent, 'clipPath', { id: id });
    svgEl(cp, 'path', { d: G });
    var gi = olabPart(svgEl(parent, 'g', {}, 'bd-opt-image'), parts, '像', opts, [I[0], I[1] - ch * 0.6]);
    var gc = svgEl(gi, 'g', { 'clip-path': 'url(#' + id + ')' });
    // 烛身本地坐标的 y 轴（向下）换成像的竖直方向在斜视图里的投影
    candle(svgEl(gc, 'g', { transform: 'matrix(1 0 ' + (-up[1] * c).toFixed(4) + ' ' + (up[0] + up[1] * c).toFixed(4) + ' ' + I[0].toFixed(1) + ' ' + I[1].toFixed(1) + ')' }), 0, 0, { height: ch, flame: fl });
  }
  svgEl(olabPart(parent, parts, '玻璃板', opts, plate(W * 0.36, H * 0.5)), 'path', { d: G }, 'bd-glass');
  var h0 = plate(-W / 2 + 36, H * 0.9), h1 = plate(-W / 2 + 120, H * 0.6);
  shine(parent, 'M ' + h0.join(' ') + ' L ' + h1.join(' '), 6);
  blocks.forEach(function (bk) { bk.front(); });

  // 玻璃板前面：点燃的蜡烛 A
  candle(olabPart(parent, parts, '蜡烛A', opts, [A[0], A[1] - ch / 2]), A[0], A[1], { height: ch, flame: fl });
  if (opts.labels !== false) {
    svgEl(parent, 'text', { x: A[0] - 34, y: A[1] - 4, 'text-anchor': 'end' }, 'bd-label', 'A');   // 写在烛左侧：连线 marks 从 A 向右上方去
    if (!opts.screen) svgEl(parent, 'text', { x: B[0] + 34, y: B[1] - 4 }, 'bd-label', 'B');
  }
  var cs = [P(-pw, 0, z0), P(pw, 0, z0), P(pw, 0, z1), P(-pw, 0, z1), plate(-W / 2, H), plate(W / 2, H), [A[0], A[1] - ch - fl], [B[0], B[1] - ch - 20]];
  var box = [Math.min.apply(null, cs.map(function (p) { return p[0]; })), Math.min.apply(null, cs.map(function (p) { return p[1]; })),
    Math.max.apply(null, cs.map(function (p) { return p[0]; })), Math.max.apply(null, cs.map(function (p) { return p[1]; }))];
  return { parts: parts, box: box, A: A, B: B, image: I, u: a, v: a, match: !opts.screen && Math.abs(b - a) < 4 && Math.abs(bx - ax) < 4 && Math.abs(th) < 0.5 * rad };
}

// 近视眼、远视眼及其矫正（人教版八上图 5.4-2、5.4-3、5.4-4）：简化的眼球（圆形眼球、左侧凸起的角膜、晶状体），两条光线经晶状体会聚。(x, y) 是眼球中心。
// 眼球壁照教材画成整圈等宽的淡紫色厚壁（角膜段也一样），内外两条墨线；角膜和眼球交界处各有一个小凹口；视网膜是后部一段深一级的色带。
// opts = { type: 'normal' | 'myopia' | 'hyperopia'（正常眼、近视眼、远视眼，默认 'normal'）, object: 'far' | 'near'（远处物体射来平行光，近处一点射来发散光；
//          默认远视眼 'near'，其余 'far'）, glasses（在眼前加矫正透镜：近视配凹透镜、远视配凸透镜，焦距按这只眼算好，默认 false）, size（眼球半径，默认 150）,
//          labels（true 标晶状体、视网膜和镜片；或名称数组）, highlight（名称数组：'晶状体'、'视网膜'、'凹透镜'、'凸透镜'、'光线'）, hidden（名称数组：名称换成空白框） }。
// 晶状体按物体远近自动调厚薄，调到头仍对不准时：近视眼（晶状体太厚）光会聚在视网膜前，远视眼（晶状体太薄）会聚在视网膜后，会聚点用虚线延长画出。
// 返回 { parts, box, focus（会聚点）, retina（视网膜中央）, state: 'on'（落在视网膜上）| 'front'（视网膜前）| 'behind'（视网膜后） }。
function visionCorrection(parent, x, y, opts) {
  var R = opts.size || 150, type = opts.type || 'normal', d = 1.57 * R, xL = x - 0.57 * R, xG = x - 1.28 * R, parts = {};
  var near = (opts.object || (type === 'hyperopia' ? 'near' : 'far')) === 'near', glasses = !!opts.glasses && type !== 'normal';
  var range = { myopia: [1.65, 2.5], hyperopia: [1, 1.375] }[type] || [1, 1.83];   // 晶状体能调到的折光本领，单位 1/d（d 是晶状体到视网膜的距离）
  var xS = xL - 1.6 * d, x0 = near ? xS : x - 2.9 * R, h0 = 0.3 * R;   // 近处物点；光线起点；光线到第一块透镜时离光轴的高度
  var pg = 0;
  if (glasses) {   // 镜片焦距：晶状体调到头时，经镜片后的光正好会聚在视网膜上
    var ue = d / ((type === 'myopia' ? range[0] : range[1]) - 1);
    pg = (near ? 1 / (xG - xS) : 0) - 1 / (ue - (xL - xG));
  }
  var tw = Math.max(8, 0.065 * R), Rw = R - tw;   // 眼球壁厚（教材约为半径的 6.5%）；光线画到眼球壁内侧
  function trace(sg) {   // sg = -1 上面一条，1 下面一条；近轴光线，透镜处 m′ = m − h·p
    var h, m, pts = [];
    var xF = glasses ? xG : xL;
    if (near) { pts.push([xS, y]); m = sg * h0 / (xF - xS); h = sg * h0; } else { pts.push([x0, y + sg * h0]); m = 0; h = sg * h0; }
    if (glasses) { pts.push([xG, y + h]); m -= h * pg; h += m * (xL - xG); }
    pts.push([xL, y + h]);
    var p = Math.max(range[0] / d, Math.min(range[1] / d, m / h + 1 / d));
    m -= h * p;
    var dx = 1 / Math.hypot(1, m), dy = m * dx, px = xL - x, py = h, bq = px * dx + py * dy, tw = -bq + Math.sqrt(bq * bq - (px * px + py * py - Rw * Rw));
    pts.push([xL + dx * tw, y + h + dy * tw]);
    return { pts: pts, h: h, m: m, p: p };
  }
  var top = trace(-1), bot = trace(1), v = top.m < -1e-9 || top.m > 1e-9 ? -top.h / top.m : 3 * R, fx = xL + Math.min(v, 3 * R);
  var state = Math.abs(v - d) < 0.04 * d ? 'on' : v < d ? 'front' : 'behind';
  // 轮廓：眼球（圆心 (x, y)、半径 R）和角膜（圆心 (cx, y)、半径 rc）两段圆弧，交界处用半径 rho 的反向小圆弧过渡成凹口。
  // 内轮廓是外轮廓向里等距 tw：两段圆弧半径各减 tw，凹口圆弧同圆心、半径加 tw，壁厚处处相等
  var na = 0.48, nx = x - Math.sqrt(1 - na * na) * R, rc = 0.676 * R, cx = nx + Math.sqrt(rc * rc - na * na * R * R), rho = 0.06 * R;
  var fa = R + rho, fb = rc + rho, fd = x - cx, fl = (fa * fa - fb * fb + fd * fd) / (2 * fd), fh = Math.sqrt(fa * fa - fl * fl);   // 凹口圆心 (x − fl, y ± fh)
  function outline(k) {   // k = 0 外轮廓，tw 内轮廓
    var re = R - k, rk = rc - k, rf = rho + k, f = function (v) { return v.toFixed(1); };
    var e = function (s) { return [x + re * -fl / fa, y + s * re * fh / fa]; }, c = function (s) { return [cx + rk * (x - fl - cx) / fb, y + s * rk * fh / fb]; };
    var e0 = e(-1), e1 = e(1), c1 = c(1), c0 = c(-1);
    return 'M ' + f(e0[0]) + ' ' + f(e0[1]) + ' A ' + re + ' ' + re + ' 0 1 1 ' + f(e1[0]) + ' ' + f(e1[1]) + ' A ' + rf + ' ' + rf + ' 0 0 0 ' + f(c1[0]) + ' ' + f(c1[1]) +
      ' A ' + rk + ' ' + rk + ' 0 0 1 ' + f(c0[0]) + ' ' + f(c0[1]) + ' A ' + rf + ' ' + rf + ' 0 0 0 ' + f(e0[0]) + ' ' + f(e0[1]) + ' Z';
  }
  var eye = outline(0), inner = outline(tw);
  artDefs(parent);

  svgEl(parent, 'path', { d: inner }, 'bd-opt-eye');
  var beam = top.pts.concat(bot.pts.slice().reverse());
  svgEl(parent, 'path', { d: olabPoly(beam) }, 'bd-opt-beam');
  svgEl(parent, 'path', { d: eye + ' ' + inner, 'fill-rule': 'evenodd' }, 'bd-opt-wall');   // 眼球壁盖在光束上，角膜段也是整段淡紫
  // 视网膜：眼球壁后部 ±55° 的一段，两条同心圆弧围成，两端平头落在内外墨线上
  var ra = 55 * Math.PI / 180, rp = function (r, s) { return (x + r * Math.cos(ra)).toFixed(1) + ' ' + (y + s * r * Math.sin(ra)).toFixed(1); };
  var gr = olabPart(parent, parts, '视网膜', opts, [x + (R - tw / 2) * Math.cos(0.52), y - (R - tw / 2) * Math.sin(0.52)]);
  svgEl(gr, 'path', { d: 'M ' + rp(R, -1) + ' A ' + R + ' ' + R + ' 0 0 1 ' + rp(R, 1) + ' L ' + rp(Rw, 1) + ' A ' + Rw + ' ' + Rw + ' 0 0 0 ' + rp(Rw, -1) + ' Z' }, 'bd-opt-retina');
  [-1, 1].forEach(function (s) { svgEl(gr, 'path', { d: 'M ' + rp(R, s) + ' L ' + rp(Rw, s) }, 'bd-ink bd-thin'); });

  // 晶状体：双凸，折光本领越大越厚
  var hl = 0.42 * R, t = Math.max(0.04 * R, Math.min(0.13 * R, 0.05 * R * top.p * d)), rl = (hl * hl + t * t) / (2 * t);
  var hb = Math.abs(bot.h), gl = olabPart(parent, parts, '晶状体', opts, [xL, y + Math.min(hl - 2, Math.max((hb + hl) / 2, hb + 9))]);   // 锚点在下面那条光线和晶状体下端之间，离光线至少 9
  olabGlass(gl, 'M ' + xL + ' ' + (y - hl) + ' A ' + rl + ' ' + rl + ' 0 0 1 ' + xL + ' ' + (y + hl) + ' A ' + rl + ' ' + rl + ' 0 0 1 ' + xL + ' ' + (y - hl) + ' Z',
    'M ' + (xL - t * 0.4) + ' ' + (y - hl * 0.55) + ' V ' + (y - hl * 0.15));
  // 镜片：弯月形，凹面朝眼睛。凹透镜中间薄、边缘厚，凸透镜中间厚、边缘薄
  var gname = type === 'myopia' ? '凹透镜' : '凸透镜';
  if (glasses) {
    var hg = 0.44 * R, sp = type === 'myopia' ? [0.1, 0.1, 0.16] : [0.015, 0.16, 0.08];   // 边缘厚度、左面、右面的弯曲（× R）
    var te = sp[0] * R, sL = sp[1] * R, sR = sp[2] * R, xl = xG + 0.06 * R, xr = xl + te, rL = (hg * hg + sL * sL) / (2 * sL), rR = (hg * hg + sR * sR) / (2 * sR);
    var gg = olabPart(parent, parts, gname, opts, [xG, y + 0.4 * R]);
    var mid = function (h) {   // 离光轴 h 处两面之间的中点：圆弧面上的点比边缘向左 sqrt(r² − h²) − sqrt(r² − hg²)
      var bl = Math.sqrt(rL * rL - h * h) - Math.sqrt(rL * rL - hg * hg), br = Math.sqrt(rR * rR - h * h) - Math.sqrt(rR * rR - hg * hg);
      return (xl - bl + xr - br) / 2 + ' ' + (y - h);
    };
    olabGlass(gg, 'M ' + xl + ' ' + (y - hg) + ' A ' + rL + ' ' + rL + ' 0 0 0 ' + xl + ' ' + (y + hg) + ' L ' + xr + ' ' + (y + hg) + ' A ' + rR + ' ' + rR + ' 0 0 1 ' + xr + ' ' + (y - hg) + ' Z',
      'M ' + mid(hg * 0.62) + ' L ' + mid(hg * 0.3));
  }

  // 光线：两条，每条在第一段和眼内一段画箭头；眼内的箭头放在晶状体到会聚点的中段（会聚点在视网膜前时取它的一半）。
  // 会聚点在视网膜后时，从眼球壁用虚线延长到会聚点
  var halo = svgEl(parent, 'g'), gray = olabPart(parent, parts, '光线', opts, top.pts[1], true);
  [top, bot].forEach(function (q) {
    var pts = q.pts, n = pts.length, p = pts[n - 2], e = pts[n - 1];
    ray(gray, pts[0][0], pts[0][1], { points: [pts[1]], focus: false });
    if (n === 4) svgEl(gray, 'line', { x1: pts[1][0], y1: pts[1][1], x2: pts[2][0], y2: pts[2][1] }, 'bd-main bd-observe');
    ray(gray, p[0], p[1], { points: [e], focus: false, arrowAt: state === 'front' ? 0.5 * (fx - p[0]) / (e[0] - p[0]) : 0.45 });
    if (state === 'behind') ray(gray, e[0], e[1], { points: [[fx, y]], virtual: true, cls: 'bd-guide' });
  });
  if (olabLit(opts, '光线')) olabHalo(halo, gray);
  svgEl(parent, 'path', { d: eye }, 'bd-ink');
  svgEl(parent, 'path', { d: inner }, 'bd-ink');

  var box = [Math.min(x0, xS), y - R, Math.max(x + R, state === 'behind' ? fx : 0), y + R];
  if (opts.labels) {
    var only = Array.isArray(opts.labels) ? opts.labels : null, items = [];
    // 晶状体的引线从锚点竖直向下走出眼球，再水平引到右边，不穿过光线和视网膜
    var via = { '晶状体': [xL, y + R + 24] };
    [['晶状体', 'right'], ['视网膜', 'right'], [gname, 'left']].forEach(function (e) {
      if (parts[e[0]] && (!only || only.indexOf(e[0]) >= 0)) items.push({ name: e[0], at: parts[e[0]].anchor, side: e[1], via: via[e[0]] });
    });
    callouts(parent, items, box, { highlight: opts.highlight, hidden: opts.hidden });
  }
  return { parts: parts, box: box, focus: [fx, y], retina: [x + R, y], state: state };
}
