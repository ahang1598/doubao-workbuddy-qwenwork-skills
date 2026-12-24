/* 器材 · 化学微粒：atom（原子）、molecule（分子）、atomShells（原子结构示意图）、reactionBoxes（反应前、反应中、反应后微观示意图）。
 * 依赖 canvas.js 的 chem、chemText，components.js 的 svgEl，art.js 的 artDefs（原子球的明暗渐变）。约定见 instruments.md。
 * 学科规则写在函数里，页面只读返回值：电子按层填（前 20 号 2、8、8、2），产物和剩余物由化学计量数算出，原子守恒由函数检查。
 *
 * 元素色和原子半径换算取自 PhET nitroglycerin（Element.ts、AtomNode.ts），按 MIT 许可使用：
 * Copyright (c) 2014 University of Colorado Boulder. Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including
 * without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software,
 * and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright
 * notice and this permission notice shall be included in all copies or substantial portions of the Software.
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES
 * OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE
 * LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
 * CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE. */

// 元素：核电荷数、中文名、共价半径（pm，nitroglycerin 没有的取 Cordero 2008）、深色球（球内符号用白字，其余用深色字，都不描边）。颜色在 base.css 的 --el-*。
var CHEM_EL = {
  H: [1, '氢', 37], He: [2, '氦', 28], Li: [3, '锂', 128], Be: [4, '铍', 105], B: [5, '硼', 85], C: [6, '碳', 77], N: [7, '氮', 75, 1],
  O: [8, '氧', 73], F: [9, '氟', 72], Ne: [10, '氖', 69], Na: [11, '钠', 166, 1], Mg: [12, '镁', 141, 1], Al: [13, '铝', 121], Si: [14, '硅', 118],
  P: [15, '磷', 110], S: [16, '硫', 103], Cl: [17, '氯', 100], Ar: [18, '氩', 97], K: [19, '钾', 203, 1], Ca: [20, '钙', 176],
  Mn: [25, '锰', 139], Fe: [26, '铁', 132], Cu: [29, '铜', 132], Zn: [30, '锌', 122], Ag: [47, '银', 145], I: [53, '碘', 133, 1],
};
var CHEM_BY_Z = {};
for (var chemK in CHEM_EL) CHEM_BY_Z[CHEM_EL[chemK][0]] = chemK;

function chemInfo(el) {
  var e = CHEM_EL[el];
  if (!e) throw new Error('chem.js 没有元素 ' + el);
  return e;
}
// 原子半径（设计像素）：nitroglycerin 的压缩公式 0.11 × (R_P − 0.75 × (R_P − r))，再放大 4 倍，让氢球装得下 L4 的「H」；
// 氦的共价半径比氢小，按公式装不下「He」，所以最小取 24（与氢同大）
function chemRadius(el) { return Math.max(24, 0.44 * (110 - 0.75 * (110 - chemInfo(el)[2]))); }

// 化学式里各元素的原子数：'P2O5' → { P: 2, O: 5 }，支持括号和「·」结晶水
function chemCount(formula) {
  var out = {};
  function add(map, el, n) { map[el] = (map[el] || 0) + n; }
  String(formula).replace(/\^?\d?[+\-−]$/, '').split('·').forEach(function (part, i) {
    var k = 1, lead = /^(\d+)(.*)$/.exec(part), stack = [{}], r = /([A-Z][a-z]?)(\d*)|(\()|\)(\d*)/g, m;
    if (i > 0 && lead) { k = +lead[1]; part = lead[2]; }
    while ((m = r.exec(part))) {
      if (m[1]) add(stack[stack.length - 1], m[1], m[2] ? +m[2] : 1);
      else if (m[3]) stack.push({});
      else {
        var top = stack.pop(), n = m[4] ? +m[4] : 1;
        for (var e in top) add(stack[stack.length - 1], e, top[e] * n);
      }
    }
    for (var e2 in stack[0]) add(out, e2, stack[0][e2] * k);
  });
  return out;
}

// 分子里各原子的位置（以第一个原子为原点，单位设计像素），数组顺序就是画的先后，后画的压在上面。
// 画法照人教版九上图 3-6、3-7、5-7 的示意图：成键的两个球只轻微相压（压进较小半径的 1/5），不成键的球不相碰，
// 每个原子的球心都露在外面，元素符号写在球心。角度按真实键角（H2O 104.5°、NH3 三个 H 在 N 下方、CH4 四个 H 在对角）。
// 目录外的分子按化学式顺序排成一行。
function chemLayout(formula) {
  var R = chemRadius;
  function d(a, b) { return R(a) + R(b) - 0.2 * Math.min(R(a), R(b)); }   // 成键两球的球心距
  function bond(c, el, deg) {   // 和原子 c 成键的原子 el，方向 deg（0 向右、90 向下）
    var t = deg * Math.PI / 180, k = d(c.el, el);
    return { el: el, x: c.x + k * Math.cos(t), y: c.y + k * Math.sin(t) };
  }
  function star(c, o, degs) {   // 中心原子最后画，压在周围原子上
    var C = { el: c, x: 0, y: 0 };
    return degs.map(function (a) { return bond(C, o, a); }).concat([C]);
  }
  function row(els) {
    var out = [{ el: els[0], x: 0, y: 0 }];
    for (var i = 1; i < els.length; i++) out.push(bond(out[i - 1], els[i], 0));
    return out;
  }
  var L = {
    H2O: function () { return star('O', 'H', [142.25, 37.75]); },
    H2S: function () { return star('S', 'H', [134, 46]); },
    SO2: function () { return star('S', 'O', [149.5, 30.5]); },
    NO2: function () { return star('N', 'O', [157, 23]); },
    SO3: function () { return star('S', 'O', [270, 30, 150]); },
    NH3: function () { return star('N', 'H', [160, 90, 20]); },
    CH4: function () { return star('C', 'H', [45, 135, 225, 315]); },
    CO2: function () { return row(['O', 'C', 'O']); },
    CS2: function () { return row(['S', 'C', 'S']); },
    H2O2: function () {   // H–O–O–H 折线，两个 H 分在 O–O 两侧
      var o1 = { el: 'O', x: 0, y: 0 }, o2 = bond(o1, 'O', 0);
      return [bond(o1, 'H', 250), bond(o2, 'H', 70), o1, o2];
    },
    P2O5: function () {   // O–P–O–P–O 一条链，另外两个 O 在左边 P 的上方、右边 P 的下方
      var p1 = { el: 'P', x: 0, y: 0 }, o2 = bond(p1, 'O', 0), p2 = bond(o2, 'P', 0);
      return [bond(p1, 'O', 180), o2, bond(p2, 'O', 0), bond(p1, 'O', 270), bond(p2, 'O', 90), p1, p2];
    },
  };
  if (L[formula]) return L[formula]();
  var els = [];
  // 化学式按书写顺序展开：'CO' → C, O；'O2' → O, O
  String(formula).replace(/([A-Z][a-z]?)(\d*)/g, function (all, el, n) { for (var i = 0; i < (n ? +n : 1); i++) els.push(el); });
  if (!els.length) throw new Error('chem.js 读不懂化学式 ' + formula);
  return row(els);
}

// 符号在半径 r 的球里放不放得下（L4 字号 28，Times 粗体大写约 0.68 em、小写约 0.45 em 宽）
function chemFits(el, r) {
  var w = 28 * (0.68 + (el.length > 1 ? 0.45 : 0));
  return r >= Math.max(16, w / 2 + 6);
}

// 画一个原子球：先 chemRim 垫墨色底圆（比球大 2），再 chemBall 画元素色 + 2px 细线 + 明暗；sym 为真时在球心写元素符号。
// 分子先画全部底圆再画球：外轮廓合成一条 3px 的墨线，球与球相压处只有前面那个球的 2px 细线，不会一圈圈粗线叠在一起。
function chemRim(g, cx, cy, r) { svgEl(g, 'circle', { cx: cx, cy: cy, r: r + 2 }, 'bd-rcm-atom-rim'); }
function chemBall(g, cx, cy, r, el, sym) {
  svgEl(g, 'circle', { cx: cx, cy: cy, r: r }, 'bd-atom bd-rcm-atom-line bd-el-' + el);
  svgEl(g, 'circle', { cx: cx, cy: cy, r: r - 1 }, 'bd-atom-shade');
  if (sym) chemSymbol(g, cx, cy, el);
}
// 原子 a 的球心离后画的球够不够远，写得下符号（符号半宽：一个字母 14、两个字母 19）
function chemClear(a, above) {
  var need = a.el.length > 1 ? 19 : 14;
  return above.every(function (b) { return Math.hypot(a.x - b.x, a.y - b.y) - b.r >= need; });
}
function chemSymbol(g, cx, cy, el) {
  svgEl(g, 'text', { x: cx, y: cy + 10, 'text-anchor': 'middle' }, 'bd-atom-sym' + (chemInfo(el)[3] ? ' bd-atom-sym-dark' : ''), el);
}

// 原子：(x, y) 是球心。opts = { el（元素符号）, scale（默认 1）, r（直接给半径，设计像素）, label（名称，写在球下方）, symbol（默认 true：写元素符号） }。
// 同一种原子在全部页面同色同大小，所以一般不给 r；球太小装不下 L4 的符号时，符号写到球下方。
// 返回 { box: [x0, y0, x1, y1]（含下方文字）, r, atoms: [{ el, x, y, r }] }。
function atom(parent, x, y, opts) {
  var el = opts.el, r = opts.r || chemRadius(el) * (opts.scale || 1), g = svgEl(parent, 'g', {}, 'bd-chem-atom');
  artDefs(parent);
  var inside = opts.symbol !== false && chemFits(el, r), below = [];
  chemRim(g, x, y, r);
  chemBall(g, x, y, r, el, inside);
  if (opts.symbol !== false && !inside) below.push(el);
  if (opts.label) below.push(opts.label);
  var bottom = y + r;
  if (below.length) { chemText(g, x, y + r + 40, below.join(' '), { 'text-anchor': 'middle' }); bottom = y + r + 52; }
  return { box: [x - r, y - r, x + r, bottom], r: r, atoms: [{ el: el, x: x, y: y, r: r }] };
}

// 分子示意图：(x, y) 是全部原子外接矩形的中心。opts = { formula（'H2O'）, scale（默认 1）, label（名称，写在分子下方，不压球）, symbols（默认 true） }。
// 摆法内置：H2、O2、N2、Cl2、CO、HCl、CO2、H2O、H2S、SO2、SO3、NO2、NH3、CH4、H2O2、P2O5；单原子（C、P、S、Fe、He、Ne、Ar）传元素符号即可。
// 每个原子的符号写在球心，不小于 L4；scale 小到有原子装不下时，球内都不写，改在分子下方写化学式。
// 只画单个分子和反应示意；离子化合物（NaCl）不是分子，不用它画。
// 返回 { box: [x0, y0, x1, y1]（含下方文字）, atoms: [{ el, x, y, r }], counts: { 元素: 个数 } }。
function molecule(parent, x, y, opts) {
  var s = opts.scale || 1, lay = chemLayout(opts.formula), g = svgEl(parent, 'g', {}, 'bd-chem-molecule');
  artDefs(parent);
  var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  lay.forEach(function (a) {
    var r = chemRadius(a.el);
    x0 = Math.min(x0, a.x - r); x1 = Math.max(x1, a.x + r); y0 = Math.min(y0, a.y - r); y1 = Math.max(y1, a.y + r);
  });
  var ox = x - (x0 + x1) / 2 * s, oy = y - (y0 + y1) / 2 * s;
  var atoms = lay.map(function (a) { return { el: a.el, x: ox + a.x * s, y: oy + a.y * s, r: chemRadius(a.el) * s }; });
  // 每个原子都装得下符号、球心都露在外面时，每个球心写符号；有一个不行就都不写，改在分子下方写化学式，不只写一部分
  var sym = opts.symbols !== false && atoms.every(function (a, i) { return chemFits(a.el, a.r) && chemClear(a, atoms.slice(i + 1)); });
  atoms.forEach(function (a) { chemRim(g, a.x, a.y, a.r); });
  atoms.forEach(function (a) { chemBall(g, a.x, a.y, a.r, a.el, false); });
  if (sym) atoms.forEach(function (a) { chemSymbol(g, a.x, a.y, a.el); });
  var below = [];
  if (opts.symbols !== false && !sym) below.push(opts.formula);
  if (opts.label) below.push(opts.label);
  var top = oy + y0 * s, bottom = oy + y1 * s;
  if (below.length) { chemText(g, x, bottom + 40, below.join(' '), { 'text-anchor': 'middle' }); bottom += 52; }
  return { box: [ox + x0 * s, top, ox + x1 * s, bottom], atoms: atoms, counts: chemCount(opts.formula) };
}

// 电子排布：前 20 号按 2、8、8、2 由内向外填（钾 2,8,8,1；钙 2,8,8,2）
function chemShells(n) {
  var caps = [2, 8, 8, 2], out = [];
  for (var i = 0; i < caps.length && n > 0; i++) { out.push(Math.min(caps[i], n)); n -= caps[i]; }
  return out;
}

// 原子结构示意图（人教版九上图 3-11、3-12 的画法）：(x, y) 是原子核圆心。粉色圆圈里写「+核电荷数」，右侧弧线是电子层，弧线断开处的数字是该层电子数。
// opts = { Z（核电荷数 1…20）, gain（得到的电子数，失去写负数，默认 0）, outer（最外层弧线和数字用焦点色）, label（默认 true：下方写名称和符号，如「氧离子 O²⁻」） }。
// 电子数 = Z + gain，由函数按层填好，页面不要自己算：O 得 2 个是 2,8；Na 失 1 个是 2,8；Cl 得 1 个是 2,8,8。
// 电子数小于 0 或多于 20 时停在端点，over 为真，页面在读数里写清原因。稀有气体（He、Ne、Ar）最外层已稳定、不形成离子，gain 不为 0 时报错。
// 返回 { shells: [各层电子数], electrons, charge（离子电荷，原子为 0）, symbol（'O2-' 这类写法，交给 chem() 排版）, name（「氧离子」）,
//        outer（最外层电子数）, stable（最外层 8 个，只有一层时 2 个）, over, box }。读数和讲解只用返回值。
function atomShells(parent, x, y, opts) {
  var Z = Math.max(1, Math.min(20, Math.round(opts.Z || 1))), el = CHEM_BY_Z[Z], want = Z + Math.round(opts.gain || 0);
  if ((Z === 2 || Z === 10 || Z === 18) && want !== Z) throw new Error(el + ' 是稀有气体，最外层已经稳定，不形成离子：gain 只能是 0');
  var n = Math.max(0, Math.min(20, want)), shells = chemShells(n), charge = Z - n, g = svgEl(parent, 'g', {}, 'bd-chem-shells');
  // 比例照图 3-11、3-12 量的（以核半径 R0 为单位）：第 i 层弧顶离核心 1.9 + 1.26i，弧半高 1.9 + 0.75i，弧拱高约为半高的 0.36；
  // 弧在中点断开，断口高 ±GAP，电子数写在断口里，数字和弧线不相压。
  var R0 = 46, STEP = 58, GAP = 28;
  function arcH(i) { return R0 * (1.9 + 0.75 * i); }
  svgEl(g, 'circle', { cx: x, cy: y, r: R0 }, 'bd-shell-nucleus');
  svgEl(g, 'text', { x: x, y: y + 11, 'text-anchor': 'middle' }, 'bd-shell-num bd-shell-z', '+' + Z);
  shells.forEach(function (k, i) {
    var apex = x + R0 + 40 + i * STEP, h = arcH(i), sag = 0.36 * h, rho = (h * h + sag * sag) / (2 * sag), cx = apex - rho;
    var gx = cx + Math.sqrt(rho * rho - GAP * GAP), outer = opts.outer && i === shells.length - 1, A = ' A ' + rho + ' ' + rho + ' 0 0 1 ';
    svgEl(g, 'path', { d: 'M ' + (apex - sag) + ' ' + (y - h) + A + gx + ' ' + (y - GAP) + ' M ' + gx + ' ' + (y + GAP) + A + (apex - sag) + ' ' + (y + h) },
      'bd-shell-arc' + (outer ? ' bd-observe' : ''));
    svgEl(g, 'text', { x: apex, y: y + 11, 'text-anchor': 'middle' }, 'bd-shell-num', String(k));
  });
  var symbol = el + (charge ? (Math.abs(charge) > 1 ? Math.abs(charge) : '') + (charge > 0 ? '+' : '-') : '');
  var name = chemInfo(el)[1] + (charge ? '离子' : '原子'), outerN = shells.length ? shells[shells.length - 1] : 0;
  var right = x + R0 + 40 + Math.max(0, shells.length - 1) * STEP + 20, half = Math.max(R0, shells.length ? arcH(shells.length - 1) : 0);
  var bottom = y + half;
  if (opts.label !== false) { chemText(g, x + (right - x) / 2 - R0 / 2, bottom + 52, name + ' ' + symbol, { 'text-anchor': 'middle' }); bottom += 64; }
  return {
    shells: shells, electrons: n, charge: charge, symbol: symbol, name: name, outer: outerN,
    stable: shells.length === 1 ? outerN === 2 : outerN === 8, over: want !== n, box: [x - R0, y - half, Math.max(right, x + R0), bottom],
  };
}

// 解析方程式 '4P + 5O2 ={点燃} 2P2O5'：返回 { left: [{ coef, formula }], right: [...], cond }
function chemEquation(src) {
  var sides = String(src).split(/\s(?:=+|→|->)(?:\{([^}]*)\})?\s/);
  if (sides.length < 3) throw new Error('方程式要有「 = 」：' + src);
  function terms(side) {
    return side.split(/\s\+\s/).map(function (t) {
      var m = /^\s*(\d*)\s*(\S+?)\s*[↑↓]?\s*$/.exec(t);
      return { coef: m[1] ? +m[1] : 1, formula: m[2] };
    });
  }
  return { left: terms(sides[0]), right: terms(sides[2]), cond: sides[1] || '' };
}
function chemTotal(list, counts) {   // 一组 { formula: 个数 } 里各元素的原子总数
  var out = {};
  list.forEach(function (f) {
    var c = chemCount(f), n = counts[f] || 0;
    for (var e in c) out[e] = (out[e] || 0) + c[e] * n;
  });
  return out;
}
function chemSame(a, b) {
  for (var k in a) if ((a[k] || 0) !== (b[k] || 0)) return false;
  for (k in b) if ((a[k] || 0) !== (b[k] || 0)) return false;
  return true;
}

// 一格里的微粒按行排开（每行居中，整体在格里居中），微粒外框之间至少 gap；br 为真的微粒（每种微粒的第一个）另起一行，
// 同种微粒排在一起，学生按行数。返回能不能放下
function chemFlow(items, w, h, gap) {
  var rows = [[]], rw = 0, total = 0, rowH = [0];
  items.forEach(function (it) {
    if (rows[rows.length - 1].length && (it.br || rw + gap + it.w > w)) { rows.push([]); rowH.push(0); rw = 0; }
    var row = rows[rows.length - 1];
    rw += (row.length ? gap : 0) + it.w;
    row.push(it);
    rowH[rows.length - 1] = Math.max(rowH[rows.length - 1], it.h);
  });
  rowH.forEach(function (v, i) { total += v + (i ? gap : 0); });
  var y = (h - total) / 2, ok = total <= h && items.every(function (it) { return it.w <= w; });
  rows.forEach(function (row, i) {
    var width = row.reduce(function (acc, it, j) { return acc + it.w + (j ? gap : 0); }, 0), x = (w - width) / 2;
    row.forEach(function (it) { it.cx = x + it.w / 2; it.cy = y + rowH[i] / 2; x += it.w + gap; });
    y += rowH[i] + gap;
  });
  return ok;
}
// 微粒在 scale = 1 时的外框大小
function chemSize(formula) {
  var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  chemLayout(formula).forEach(function (a) {
    var r = chemRadius(a.el);
    x0 = Math.min(x0, a.x - r); x1 = Math.max(x1, a.x + r); y0 = Math.min(y0, a.y - r); y1 = Math.max(y1, a.y + r);
  });
  return [x1 - x0, y1 - y0];
}

// 反应微观示意图：反应前、反应中、反应后三格并排，(x, y) 是整组的左上角（不是 box 数组，为了和其他器材同一签名）。
// opts = { equation（'4P + 5O2 ={点燃} 2P2O5'，按化学计量数）, before（反应前各反应物的分子 / 原子个数，如 { P: 4, O2: 6 }，默认按计量数刚好反应）,
//          stage（显示到第几格：0 只显示反应前，1 到反应中，2 全部，默认 2；没到的格画成虚线空格，先让学生想一想）, width（默认 1500）, height（默认 520） }。
// 按 Reactants, Products and Leftovers 的模型：反应次数 N = min(反应物个数 ÷ 计量数，取整)，生成物 = N × 计量数，剩余 = 反应前 − N × 计量数。
// 反应中：参加反应的分子拆成原子，还没重新组合；没参加反应的剩余分子保持原样。三格的原子种类和个数相同。
// 够宽时三格横排，不够宽（每格窄于 260，如讲解打开、4:3）时自动竖排。三格同一个缩放，同一种原子一样大；装不下 L4 符号时球内不写，底部加图例。
// 方程式没配平时（反应前后原子数不等）conserved 为假，反应后的格子描红并写明，页面在读数里提示。
// 返回 { before: { 元素: 原子数 }, after: { 元素: 原子数 }, conserved, reactions: N, products: { 化学式: 个数 }, leftovers: { 化学式: 个数 }, boxes: [[x0, y0, x1, y1] ×3], box }。
function reactionBoxes(parent, x, y, opts) {
  var eq = chemEquation(opts.equation), W = opts.width || 1500, H = opts.height || 520, stage = opts.stage == null ? 2 : opts.stage;
  var react = eq.left.map(function (t) { return t.formula; }), prod = eq.right.map(function (t) { return t.formula; });
  var before = {}, N = Infinity, leftovers = {}, products = {};
  eq.left.forEach(function (t) {
    var v = opts.before && opts.before[t.formula] != null ? opts.before[t.formula] : t.coef;
    before[t.formula] = Math.max(0, Math.round(v));
    N = Math.min(N, Math.floor(before[t.formula] / t.coef));
  });
  eq.left.forEach(function (t) { leftovers[t.formula] = before[t.formula] - N * t.coef; });
  eq.right.forEach(function (t) { products[t.formula] = N * t.coef; });
  var atomsBefore = chemTotal(react, before), atomsAfter = chemTotal(prod, products), rest = chemTotal(react, leftovers);
  for (var e in rest) atomsAfter[e] = (atomsAfter[e] || 0) + rest[e];
  var conserved = chemSame(atomsBefore, atomsAfter);
  // 三格的内容：[{ f（化学式或元素符号）, br }]。反应中：参加反应的分子拆成原子，按元素各占一行
  var reacted = {};
  eq.left.forEach(function (t) { reacted[t.formula] = N * t.coef; });
  var used = chemTotal(react, reacted);
  for (var el0 in used) if (!used[el0]) delete used[el0];
  function list(map, order) {   // 每种微粒的第一个另起一行
    var out = [];
    order.forEach(function (f) { for (var i = 0; i < (map[f] || 0); i++) out.push({ f: f, br: i === 0 }); });
    return out;
  }
  var content = [list(before, react), list(used, Object.keys(used)).concat(list(leftovers, react)), list(products, prod).concat(list(leftovers, react))];
  // 反应中的说明和图一致：拆开的写「原子」，没参加反应的分子照原样写
  var mid = [Object.keys(used).length ? chemAtomCaption(used) : '', chemCaption(leftovers, react, '')].filter(Boolean).join(' 、 ');
  var caps = [chemCaption(before, react), mid, conserved ? chemCaption(products, prod) + chemRestCaption(leftovers, react) : '原子个数不守恒 ： 方程式没配平'];
  // 版面：够宽（每格不窄于 260）时三格横排，格子之间 150 放箭头，上方 56 写标题；不够宽（讲解打开、4:3）时三格竖排，标题和箭头在左边一栏。
  // 格子下方写个数，太长时在顿号或逗号处折成两行。三格用同一个缩放，同一种原子在三格里一样大；装不下 L4 符号时球内不写，底部加图例。
  var GAP = 150, TOP = 56, TW = 150, row = (W - 2 * GAP) / 3 >= 260, PAD = row ? 24 : 12, geo, s, items, legend = false, els = Object.keys(atomsBefore);
  function layout(legendH) {
    var bw = row ? (W - 2 * GAP) / 3 : W - TW, lines = caps.map(function (c) { return chemWrap(c, row ? bw + GAP - 24 : bw); });
    var CAP = 24 + 40 * Math.max.apply(null, lines.map(function (l) { return l.length; })) + (row ? 0 : 8);
    var bh = row ? H - legendH - TOP - CAP : (H - legendH) / 3 - CAP;
    return { bw: bw, bh: bh, CAP: CAP, lines: lines, at: function (i) { return row ? [x + i * (bw + GAP), y + TOP] : [x + TW, y + i * (bh + CAP)]; } };
  }
  for (var legendH = 0; legendH <= 56; legendH += 56) {
    geo = layout(legendH);
    for (s = 1; s > 0.25; s -= 0.05) {
      items = content.map(function (c) { return c.map(function (it) { var z = chemSize(it.f); return { f: it.f, br: it.br, w: z[0] * s, h: z[1] * s }; }); });
      var ok = items.map(function (it) { return chemFlow(it, geo.bw - 2 * PAD, geo.bh - 2 * PAD, 22 * s + 8); });   // 每格都排，不短路
      if (ok.every(Boolean)) break;
    }
    legend = !els.every(function (el2) { return chemFits(el2, chemRadius(el2) * s); });
    if (!legend) break;
  }
  var g = svgEl(parent, 'g', {}, 'bd-chem-reaction'), boxes = [], TITLES = ['反应前', '反应中', '反应后'], LINKS = ['分成原子', '重新组合'], bw = geo.bw, bh = geo.bh;
  artDefs(parent);
  for (var i = 0; i < 3; i++) {
    var p0 = geo.at(i), bx = p0[0], by = p0[1], shown = i <= stage, bad = i === 2 && !conserved && shown, next = i + 1 <= stage;
    boxes.push([bx, by, bx + bw, by + bh]);
    if (row) svgEl(g, 'text', { x: bx + bw / 2, y: y + 36, 'text-anchor': 'middle' }, 'bd-heading', TITLES[i]);
    else svgEl(g, 'text', { x: x, y: by + 44 }, 'bd-heading', TITLES[i]);
    svgEl(g, 'rect', { x: bx, y: by, width: bw, height: bh, rx: 16 }, shown ? 'bd-chem-box' + (bad ? ' bd-alert' : '') : 'bd-chem-box-empty');
    if (i < 2 && row) {   // 横排：箭头在两格之间，说明在箭头上方
      var ax = bx + bw + 20, ay = by + bh / 2;
      svgEl(g, 'path', { d: 'M ' + ax + ' ' + ay + ' H ' + (ax + GAP - 40) + ' M ' + (ax + GAP - 56) + ' ' + (ay - 14) + ' L ' + (ax + GAP - 40) + ' ' + ay + ' L ' + (ax + GAP - 56) + ' ' + (ay + 14) }, 'bd-main bd-guide' + (next ? '' : ' bd-dim'));
      svgEl(g, 'text', { x: ax + (GAP - 40) / 2, y: ay - 24, 'text-anchor': 'middle' }, 'bd-label bd-chem-small', LINKS[i]);
    } else if (i < 2) {   // 竖排：箭头在标题下方向下指到下一格的标题，说明分两行写在箭头右边
      var vx = x + 20, v0 = by + 72, v1 = by + bh + geo.CAP + 8;
      svgEl(g, 'path', { d: 'M ' + vx + ' ' + v0 + ' V ' + v1 + ' M ' + (vx - 14) + ' ' + (v1 - 16) + ' L ' + vx + ' ' + v1 + ' L ' + (vx + 14) + ' ' + (v1 - 16) }, 'bd-main bd-guide' + (next ? '' : ' bd-dim'));
      svgEl(g, 'text', { x: vx + 24, y: (v0 + v1) / 2 - 4 }, 'bd-label bd-chem-small', LINKS[i].slice(0, 2));
      svgEl(g, 'text', { x: vx + 24, y: (v0 + v1) / 2 + 32 }, 'bd-label bd-chem-small', LINKS[i].slice(2));
    }
    if (!shown) { svgEl(g, 'text', { x: bx + bw / 2, y: by + bh / 2 + 16, 'text-anchor': 'middle' }, 'bd-heading', '？'); continue; }
    items[i].forEach(function (it) { molecule(g, bx + PAD + it.cx, by + PAD + it.cy, { formula: it.f, scale: s, symbols: !legend }); });
    geo.lines[i].forEach(function (line, k) {
      chemText(g, bx + bw / 2, by + bh + 44 + k * 40, line, { 'text-anchor': 'middle', 'class': 'bd-label bd-chem' + (bad ? ' bd-text-alert' : '') });
    });
  }
  var bottom = boxes[2][3] + geo.CAP;
  if (legend) {   // 图例：每种原子一个球和名称
    var lx = row ? x : x + TW, ly = bottom + 28;
    els.forEach(function (el3) {
      var r = Math.min(24, chemRadius(el3) * s);
      chemRim(g, lx + r, ly, r);
      chemBall(g, lx + r, ly, r, el3, false);
      var t = svgEl(g, 'text', { x: lx + 2 * r + 12, y: ly + 11 }, 'bd-label', chemInfo(el3)[1] + '原子');
      lx += 2 * r + 12 + textWidth(t, 96) + 40;
    });
    bottom += 56;
  }
  return { before: atomsBefore, after: atomsAfter, conserved: conserved, reactions: N, products: products, leftovers: leftovers, boxes: boxes, box: [x, y, x + W, bottom] };
}
// 按估计宽度（汉字 32、字母数字 18）折行：超出 w 时在最靠中间的「、」或「，」后断开，最多两行
function chemWrap(c, w) {
  var est = function (t) { return t.replace(/\s/g, '').replace(/[\x00-\xff]/g, '').length * 32 + t.replace(/[^\x00-\xff]/g, '').replace(/\s/g, '').length * 18; };
  if (est(c) <= w) return [c];
  var cut = -1, best = Infinity;
  c.replace(/ [、，：] /g, function (m, at) { var d = Math.abs(at - c.length / 2); if (d < best) { best = d; cut = at + m.length; } });
  return cut < 0 ? [c] : [c.slice(0, cut), c.slice(cut)];
}
// 格子下方的个数说明，写成 chem() 能排版的串：'4 个 P 、 5 个 O2'
function chemCaption(map, order, none) {
  return order.filter(function (f) { return map[f]; }).map(function (f) { return map[f] + ' 个 ' + f; }).join(' 、 ') || (none == null ? '没有生成物' : none);
}
function chemAtomCaption(atoms) {
  return Object.keys(atoms).map(function (el) { return atoms[el] + ' 个 ' + el; }).join(' 、 ') + ' 原子';
}
function chemRestCaption(map, order) {
  var s = order.filter(function (f) { return map[f]; }).map(function (f) { return map[f] + ' 个 ' + f; }).join(' 、 ');
  return s ? ' ， 剩余 ' + s : '';
}
