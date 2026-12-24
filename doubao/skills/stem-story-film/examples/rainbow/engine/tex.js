// 公式排版：LaTeX 的一个小子集，直接画在画布上（数学字体用 macOS 自带的 STIXGeneral，中文用苹方）。
// 写法和 LaTeX 一样（JSON 里反斜杠要写两个：\\frac）：
//   数字、字母（单个字母自动斜体）、希腊字母 \pi \alpha \theta …；运算 + - \times \div \cdot \pm；关系 = \approx \ne \le \ge < > \to
//   上下标 x^2 a_n；分式 \frac{a}{b}；根号 \sqrt{x} \sqrt[3]{x}；连乘连加 \prod_{k=0}^{n} \sum_{i=1}^{n}；组合数 \binom{n}{k}、C_{n}^{k}
//   随内容变高的括号 \left( … \right)；下括号 \underbrace{…}_{说明}、上括号 \overbrace{…}^{说明}；省略号 \cdots \ldots
//   文字 \text{个人}（中文也可以直接写）；函数名 \ln \log \lg \sin \cos \tan \max \min \lim；阶乘 !；百分号 \% 或 %
//   空白 \, \: \; \quad \qquad；强调 \hl{…}（强调色）\red{…}（对比色）\dim{…}（灰）
//   几何：\triangle \angle \perp \parallel \backsim（相似 ∽）\cong（全等，按国内教材印成 ≌）\odot \because \therefore，度数 30^\circ；
//   不等号的国内印法 \leqslant \geqslant（⩽ ⩾）；上划线 \overline{AB} \bar{x}，向量 \vec{a} \overrightarrow{AB}，\hat{y}，循环小数 0.\dot{3}；正上方、正下方的小字 \overset{指数}{n} \underset{底数}{2}；
//   带条件的箭头 \xrightarrow[下]{上}、\xlongequal[下]{上}、\xrightleftharpoons[下]{上}；化学式 \ce{2H2 + O2 ==[点燃] 2H2O}（写法见 references/formulas.md）
// 用法：const F = texLayout('P=\\frac{1}{2}', 64); texDraw(F, x, y, { a, align: 'center', reveal: 0–1 })；F.w、F.h（基线以上）、F.d（基线以下）
// 这个文件顶层不碰页面，编译剧本时也用它检查公式写得对不对（texParse）。
'use strict';
const TEX_SYMS = {
  times: ['×', 'bin'], div: ['÷', 'bin'], cdot: ['⋅', 'bin'], pm: ['±', 'bin'], mp: ['∓', 'bin'], ast: ['∗', 'bin'],
  approx: ['≈', 'rel'], ne: ['≠', 'rel'], neq: ['≠', 'rel'], le: ['≤', 'rel'], leq: ['≤', 'rel'], ge: ['≥', 'rel'], geq: ['≥', 'rel'],
  lt: ['<', 'rel'], gt: ['>', 'rel'], to: ['→', 'rel'], rightarrow: ['→', 'rel'], Rightarrow: ['⇒', 'rel'], leftarrow: ['←', 'rel'], equiv: ['≡', 'rel'], sim: ['∼', 'rel'],
  propto: ['∝', 'rel'], in: ['∈', 'rel'], cdots: ['⋯', 'ord'], ldots: ['…', 'ord'], dots: ['…', 'ord'], infty: ['∞', 'ord'], degree: ['°', 'ord'],
  pi: ['π', 'ord'], alpha: ['α', 'ord'], beta: ['β', 'ord'], gamma: ['γ', 'ord'], delta: ['δ', 'ord'], epsilon: ['ε', 'ord'], theta: ['θ', 'ord'],
  lambda: ['λ', 'ord'], mu: ['μ', 'ord'], sigma: ['σ', 'ord'], omega: ['ω', 'ord'], phi: ['φ', 'ord'], rho: ['ρ', 'ord'], tau: ['τ', 'ord'],
  Delta: ['Δ', 'ord'], Sigma: ['Σ', 'ord'], Omega: ['Ω', 'ord'], Pi: ['Π', 'ord'], Phi: ['Φ', 'ord'], '%': ['%', 'ord'], '{': ['{', 'open'], '}': ['}', 'close'],
  '#': ['#', 'ord'], '&': ['&', 'ord'], '$': ['$', 'ord'], angle: ['∠', 'ord'], triangle: ['△', 'ord'], perp: ['⊥', 'rel'], parallel: ['∥', 'rel'],
  leqslant: ['⩽', 'rel'], geqslant: ['⩾', 'rel'], cong: ['≌', 'rel'], backsim: ['∽', 'rel'], because: ['∵', 'ord'], therefore: ['∴', 'ord'], circ: ['∘', 'bin'], odot: ['⊙', 'ord'],
  uparrow: ['↑', 'rel'], downarrow: ['↓', 'rel'], longrightarrow: ['⟶', 'rel'], Leftarrow: ['⇐', 'rel'], Leftrightarrow: ['⇔', 'rel'], leftrightarrow: ['↔', 'rel'], rightleftharpoons: ['⇌', 'rel'],
  notin: ['∉', 'rel'], subset: ['⊂', 'rel'], subseteq: ['⊆', 'rel'], supset: ['⊃', 'rel'], cup: ['∪', 'bin'], cap: ['∩', 'bin'], emptyset: ['∅', 'ord'], varnothing: ['∅', 'ord'],
  forall: ['∀', 'ord'], exists: ['∃', 'ord'], mid: ['|', 'rel'], partial: ['∂', 'ord'], prime: ['′', 'ord'],
  eta: ['η', 'ord'], nu: ['ν', 'ord'], xi: ['ξ', 'ord'], zeta: ['ζ', 'ord'], chi: ['χ', 'ord'], psi: ['ψ', 'ord'], kappa: ['κ', 'ord'], varphi: ['φ', 'ord'], varepsilon: ['ε', 'ord'],
  Gamma: ['Γ', 'ord'], Lambda: ['Λ', 'ord'], Theta: ['Θ', 'ord'], Psi: ['Ψ', 'ord'], Xi: ['Ξ', 'ord'],
};
const TEX_ACCENTS = { overline: 'bar', bar: 'bar', underline: 'under', vec: 'arrow', overrightarrow: 'arrow', hat: 'hat', widehat: 'hat', dot: 'dot' };
const TEX_XARROWS = { xrightarrow: 'right', xleftarrow: 'left', xlongequal: 'equal', xrightleftharpoons: 'harpoons' };
// 化学式（\ce{…}）：系数正常大小，元素符号正体，元素、右括号后面的数字写成下标，^ 后面的电荷写成上标；
// 单独的 + 是加号；-> 箭头、<=> 可逆、== 等号（初中化学方程式），后面可跟 [上][下] 写反应条件；单独的 ^、v 是气体 ↑、沉淀 ↓；* 或 · 是结晶水的点
function ceParse(src, fail) {
  const s = String(src).trim(), out = [];
  const rm = t => ({ k: 'ord', s: t, font: 'rm' });
  const alone = (i, n) => (i === 0 || s[i - 1] === ' ') && (i + n >= s.length || s[i + n] === ' ' || s[i + n] === '[');
  let i = 0;
  const conds = () => { // 箭头后面的 [上][下]
    const args = [];
    while (s[i] === '[') {
      let d = 0, j = i;
      for (; j < s.length; j++) { if (s[j] === '[') d++; else if (s[j] === ']' && --d === 0) break; }
      if (j >= s.length) fail('\\ce 里的 [ 少了 ]');
      args.push(s.slice(i + 1, j)); i = j + 1;
    }
    return args.map(a => (a.trim() ? ceParse(a, fail) : null));
  };
  const arrow = (dir, n) => { i += n; const [up, dn] = conds(); out.push({ k: 'xarrow', dir, up: up || null, dn: dn || null }); };
  while (i < s.length) {
    const c = s[i];
    if (c === ' ') { i++; continue; }
    if (s.startsWith('<=>', i)) { arrow('harpoons', 3); continue; }
    if (s.startsWith('->', i)) { arrow('right', 2); continue; }
    if (s.startsWith('<-', i)) { arrow('left', 2); continue; }
    if (s.startsWith('==', i)) { arrow('equal', 2); continue; }
    if (c === '=' && alone(i, 1)) { arrow('equal', 1); continue; }
    if (c === '+' && alone(i, 1)) { out.push({ k: 'bin', s: '+', font: 'rm' }); i++; continue; }
    if ((c === '^' || c === 'v') && alone(i, 1)) { out.push(rm(c === '^' ? '↑' : '↓')); i++; continue; }
    let j = i;
    while (j < s.length && s[j] !== ' ') j++;
    out.push(...ceSpecies(s.slice(i, j), fail));
    i = j;
  }
  return { k: 'group', list: out };
}
function ceSpecies(t, fail) {
  const list = [], rm = x => ({ k: 'ord', s: x, font: 'rm' }), last = () => list[list.length - 1];
  const script = (key, x) => { const b = last(); if (!b) fail(`\\ce 里「${t}」开头不能是下标、电荷`); b[key] = { k: 'group', list: [rm(x)] }; };
  let i = 0, coef = true;
  while (i < t.length) {
    const c = t[i];
    if (coef && /[0-9]/.test(c)) { let j = i; while (j < t.length && /[0-9./]/.test(t[j])) j++; list.push(rm(t.slice(i, j))); i = j; coef = false; continue; }   // 系数
    coef = false;
    if (/[A-Z]/.test(c)) { let j = i + 1; while (j < t.length && /[a-z]/.test(t[j])) j++; list.push(rm(t.slice(i, j))); i = j; continue; }   // 元素符号
    if (/[0-9]/.test(c)) { let j = i; while (j < t.length && /[0-9]/.test(t[j])) j++; script('sub', t.slice(i, j)); i = j; continue; }   // 原子个数
    if (c === '^') { // 电荷：^2-、^{3+}、^+
      i++;
      let ch = '';
      if (t[i] === '{') { const j = t.indexOf('}', i); if (j < 0) fail('\\ce 里的 ^{ 少了 }'); ch = t.slice(i + 1, j); i = j + 1; }
      else { while (i < t.length && /[0-9]/.test(t[i])) ch += t[i++]; if (t[i] === '+' || t[i] === '-') ch += t[i++]; }
      if (!ch) fail(`\\ce 里「${t}」的 ^ 后面要写电荷，如 ^2-、^+`);
      script('sup', ch.replace(/-/g, '−'));
      continue;
    }
    if ((c === '+' || c === '-') && i === t.length - 1 && list.length) { script('sup', c === '-' ? '−' : '+'); i++; continue; }   // H+、OH-：末尾的正负号是电荷
    if (c === '(' || c === '[') { list.push({ k: 'open', s: c, font: 'rm' }); i++; continue; }
    if (c === ')' || c === ']') { list.push({ k: 'close', s: c, font: 'rm' }); i++; continue; }
    if (c === '*' || c === '·' || c === '.') { list.push({ k: 'ord', s: '·', font: 'rm' }); i++; coef = true; continue; }   // CuSO4*5H2O：结晶水
    if (c === '=' || c === '≡') { list.push(rm(c)); i++; continue; }   // 双键、三键
    if (/[a-z]/.test(c)) { let j = i; while (j < t.length && /[a-z]/.test(t[j])) j++; list.push(rm(t.slice(i, j))); i = j; continue; }   // (g)、(aq)、e
    if (/[\u3000-\u9fff\uff00-\uffef]/.test(c)) { let j = i; while (j < t.length && /[\u3000-\u9fff\uff00-\uffef]/.test(t[j])) j++; list.push({ k: 'text', s: t.slice(i, j) }); i = j; continue; }   // 反应条件里的中文：点燃、高温
    if (c === '△' || c === '↑' || c === '↓') { list.push(rm(c)); i++; continue; }
    fail(`\\ce 里不认识「${c}」（在「${t}」里）`);
  }
  return list;
}
const TEX_FUNCS = new Set(['ln', 'log', 'lg', 'sin', 'cos', 'tan', 'cot', 'sec', 'csc', 'arcsin', 'arccos', 'arctan', 'max', 'min', 'lim', 'exp', 'det', 'gcd', 'mod']);
const TEX_SPACES = { ',': 0.17, ':': 0.22, ';': 0.28, quad: 1, qquad: 2, '!': -0.17, ' ': 0.25 };
const TEX_COLORS = new Set(['hl', 'red', 'dim', 'blue', 'green']);

// 解析成节点树；写错时抛出带位置的中文错误
function texParse(src) {
  const s = String(src);
  let i = 0;
  const fail = msg => { throw new Error(`公式「${s}」第 ${i + 1} 个字附近：${msg}`); };
  const peekCmd = () => { const m = s.slice(i).match(/^\\([a-zA-Z]+|.)/); return m ? m[1] : null; };
  function skipWs() { while (i < s.length && /\s/.test(s[i])) i++; }
  function group() { // 一个参数：{…} 或单个符号
    skipWs();
    if (s[i] === '{') { i++; const list = parseList('}'); if (s[i] !== '}') fail('少了 }'); i++; return { k: 'group', list }; }
    if (i >= s.length) fail('这里缺一个参数');
    if (/\d/.test(s[i])) return { k: 'ord', s: s[i++], font: 'rm' };   // 不带花括号时只取一个数字：\frac12 是 1/2
    return parseAtom() || fail('这里缺一个参数');
  }
  function textArg() {
    skipWs();
    if (s[i] !== '{') fail('\\text 后面要跟 {文字}');
    let depth = 0, j = i;
    for (; j < s.length; j++) { if (s[j] === '{') depth++; else if (s[j] === '}' && --depth === 0) break; }
    if (j >= s.length) fail('\\text{ 少了 }');
    const t = s.slice(i + 1, j); i = j + 1;
    return t;
  }
  function parseAtom() {
    skipWs();
    const c = s[i];
    if (c === undefined) return null;
    if (c === '\\') {
      const name = peekCmd(); i += 1 + name.length;
      if (TEX_SPACES[name] !== undefined) return { k: 'space', em: TEX_SPACES[name] };
      if (name === 'frac' || name === 'dfrac' || name === 'tfrac') { const num = group(), den = group(); return { k: 'frac', num, den, small: name === 'tfrac' }; }
      if (name === 'binom') { const n = group(), m = group(); return { k: 'binom', n, m }; }
      if (name === 'sqrt') {
        skipWs();
        let index = null;
        if (s[i] === '[') { const j = s.indexOf(']', i); if (j < 0) fail('\\sqrt[ 少了 ]'); index = texParse(s.slice(i + 1, j)); i = j + 1; }
        return { k: 'sqrt', body: group(), index };
      }
      if (name === 'prod' || name === 'sum') return { k: 'bigop', s: name === 'prod' ? '∏' : '∑' };
      if (name === 'underbrace' || name === 'overbrace') return { k: name, body: group() };
      if (name === 'overset' || name === 'underset' || name === 'stackrel') { const lab = group(), body = group(); return { k: 'stack', up: name !== 'underset', lab, body }; }   // 在字的正上方、正下方写小字：\underset{底数}{2}
      if (name === 'text' || name === 'mathrm' || name === 'textrm' || name === 'operatorname') return { k: 'text', s: textArg() };
      if (TEX_ACCENTS[name]) return { k: 'accent', a: TEX_ACCENTS[name], body: group() };
      if (TEX_XARROWS[name]) { // \xrightarrow[下]{上}
        skipWs();
        let dn = null;
        if (s[i] === '[') { const j = s.indexOf(']', i); if (j < 0) fail(`\\${name}[ 少了 ]`); dn = texParse(s.slice(i + 1, j)); i = j + 1; }
        return { k: 'xarrow', dir: TEX_XARROWS[name], up: group(), dn };
      }
      if (name === 'ce') { const t = textArg(); try { return ceParse(t, msg => { throw new Error(msg); }); } catch (e) { fail(e.message); } }
      if (TEX_COLORS.has(name)) return { k: 'color', c: name, body: group() };
      if (name === 'left' || name === 'right') {
        skipWs();
        let d = s[i];
        if (d === '\\') { const n2 = peekCmd(); i += 1 + n2.length; d = n2 === '{' ? '{' : n2 === '}' ? '}' : n2 === '|' ? '‖' : n2 === 'langle' ? '⟨' : n2 === 'rangle' ? '⟩' : fail(`\\${name} 后面不认识 \\${n2}`); }
        else i++;
        if (name === 'right') return { k: 'rightmark', d };
        const body = parseList('\\right');
        const r = parseAtom();
        if (!r || r.k !== 'rightmark') fail('\\left 要配一个 \\right');
        return { k: 'delim', open: d, close: r.d, body: { k: 'group', list: body } };
      }
      if (TEX_FUNCS.has(name)) return { k: 'op', s: name };
      if (TEX_SYMS[name]) { const [ch, kind] = TEX_SYMS[name]; return { k: kind, s: ch, font: 'rm' }; }
      fail(`不认识的命令 \\${name}`);
    }
    if (c === '{') { i++; const list = parseList('}'); if (s[i] !== '}') fail('少了 }'); i++; return { k: 'group', list }; }
    if (c === '}') return null;
    if (c === '^' || c === '_') fail(`${c} 前面没有东西`);
    const num = s.slice(i).match(/^\d+(?:\.\d+)?/);
    if (num) { i += num[0].length; return { k: 'ord', s: num[0], font: 'rm' }; }
    i++;
    if (/[a-zA-Z]/.test(c)) return { k: 'ord', s: c, font: 'it' };
    if ('+-*×÷·⋅±∓−'.includes(c)) return { k: 'bin', s: c === '-' ? '−' : c === '*' ? '×' : c === '·' ? '⋅' : c, font: 'rm' };   // 直接打出来的 × ÷ ± 也当运算符
    if ('=<>≈≠≤≥→⇒≡∼∝'.includes(c)) return { k: 'rel', s: c, font: 'rm' };
    if (',;'.includes(c)) return { k: 'punct', s: c, font: 'rm' };
    if ('(['.includes(c)) return { k: 'open', s: c, font: 'rm' };
    if (')]!'.includes(c)) return { k: 'close', s: c, font: 'rm' };
    if (c === '|') return { k: 'ord', s: '|', font: 'rm' };
    if (c === '~') return { k: 'space', em: 0.3 };
    if (/[　-鿿＀-￯]/.test(c)) { // 中文、全角标点：连成一串
      let t = c;
      while (i < s.length && /[　-鿿＀-￯]/.test(s[i])) t += s[i++];
      return { k: 'text', s: t };
    }
    return { k: 'ord', s: c, font: 'rm' };
  }
  function parseList(end) {
    const list = [];
    for (;;) {
      skipWs();
      if (i >= s.length) { if (end !== null && end !== undefined) fail(end === '}' ? '少了 }' : '\\left 要配一个 \\right'); return list; }
      if (end === '}' && s[i] === '}') return list;
      if (end === '\\right' && s.startsWith('\\right', i)) return list;
      const a = parseAtom();
      if (!a) { if (s[i] === '}') fail('多了一个 }'); break; }
      // 上下标
      for (;;) {
        skipWs();
        if (s[i] === '^') { i++; if (a.sup) fail('重复的上标，用 {} 括起来'); a.sup = group(); }
        else if (s[i] === '_') { i++; if (a.sub) fail('重复的下标，用 {} 括起来'); a.sub = group(); }
        else break;
      }
      const circ = g => g && ((g.s === '∘' && g.k !== 'group') || (g.k === 'group' && g.list.length === 1 && circ(g.list[0])));
      if (circ(a.sup)) { delete a.sup; list.push(a, { k: 'ord', s: '°', font: 'rm' }); continue; }   // 30^\circ：度
      list.push(a);
    }
    return list;
  }
  const list = parseList(null);
  if (i < s.length) fail('多了一个 }');
  return { k: 'group', list };
}

/* ───────── 排版（只在页面里用：要量字宽） ───────── */
const TEX_CACHE = new Map();
// 数学字体：macOS 自带 STIXGeneral；别的系统依次兜底（tools/doctor.mjs 会报用的是哪个）
const TEX_FONT = 'STIXGeneral, "STIX Two Text", "Latin Modern Roman", "Latin Modern Math", "Times New Roman", "Liberation Serif", "DejaVu Serif", serif';   // 云电脑（Linux）上是 Latin Modern：正文字母用 Roman，缺的数学符号先从同一套的 Math 里取
const texFont = (font, size) => font === 'it' ? `italic 400 ${size}px ${TEX_FONT}`
  : font === 'cjk' ? `500 ${size}px ${FONT.sans}` : `400 ${size}px ${TEX_FONT}`;
function texMeasure(s, font, size) {
  ctx.save(); ctx.font = texFont(font, size); ctx.letterSpacing = '0px';
  const m = ctx.measureText(s); ctx.restore();
  return { w: m.width, h: m.actualBoundingBoxAscent, d: m.actualBoundingBoxDescent };
}
function texLayout(src, size, o = {}) {
  const key = `${src}|${size}|${o.display !== false}`;
  if (TEX_CACHE.has(key)) return TEX_CACHE.get(key);
  const tree = typeof src === 'string' ? texParse(src) : src;
  let minSize = size;
  const AX = 0.26;   // 数学轴（分数线、加减号中线）离基线的高度，单位 em
  const atom = (s, font, sz, color, kind) => {
    minSize = Math.min(minSize, sz);
    const m = texMeasure(s, font, sz), ic = font === 'it' ? 0.06 * sz : 0;
    return { w: m.w, h: Math.max(m.h, 0), d: Math.max(m.d, 0), ic, kind, draw(x, y, st) { ctx.font = texFont(font, sz); ctx.fillStyle = st.col(color); ctx.fillText(s, x, y); } };
  };
  const hbox = (items, sz) => { // items: [{ box, dx }]
    let w = 0, h = 0, d = 0;
    const kids = items.map(({ box, gap }) => { const x = w + (gap || 0); w = x + box.w; h = Math.max(h, box.h); d = Math.max(d, box.d); return { box, x }; });
    return { w, h, d, kind: 'ord', draw(x, y, st) { for (const k of kids) k.box.draw(x + k.x, y, st); } };
  };
  const stroke = (st, color, wdt) => { ctx.strokeStyle = st.col(color); ctx.lineWidth = wdt; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; };
  // 随内容变高的括号：用曲线画，任意高度都好看
  function delimBox(ch, half, sz, color) {
    if (ch === '.' || !ch) return { w: 0, h: 0, d: 0, draw() {} };
    const lw = Math.max(2, 0.06 * sz), ax = AX * sz, H2 = half, dw = Math.min(0.42 * sz, 0.22 * sz + 0.08 * H2);
    const w = dw + 0.08 * sz;
    return { w, h: ax + H2, d: H2 - ax, kind: ch === '(' || ch === '[' || ch === '{' ? 'open' : 'close', draw(x, y, st) {
      ctx.save(); stroke(st, color, lw); ctx.beginPath();
      const cy = y - ax, top = cy - H2, bot = cy + H2, L = x + 0.04 * sz, R = x + w - 0.04 * sz;
      if (ch === '(') { ctx.moveTo(R, top); ctx.bezierCurveTo(L - 0.1 * dw, cy - H2 * 0.55, L - 0.1 * dw, cy + H2 * 0.55, R, bot); }
      else if (ch === ')') { ctx.moveTo(L, top); ctx.bezierCurveTo(R + 0.1 * dw, cy - H2 * 0.55, R + 0.1 * dw, cy + H2 * 0.55, L, bot); }
      else if (ch === '[') { ctx.moveTo(R, top); ctx.lineTo(L + lw, top); ctx.lineTo(L + lw, bot); ctx.lineTo(R, bot); }
      else if (ch === ']') { ctx.moveTo(L, top); ctx.lineTo(R - lw, top); ctx.lineTo(R - lw, bot); ctx.lineTo(L, bot); }
      else if (ch === '|' || ch === '‖') { const m = (L + R) / 2; ctx.moveTo(m, top); ctx.lineTo(m, bot); if (ch === '‖') { ctx.moveTo(m + 0.12 * sz, top); ctx.lineTo(m + 0.12 * sz, bot); } }
      else if (ch === '{' || ch === '}') {
        const s = ch === '{' ? 1 : -1, m = (L + R) / 2, a = s > 0 ? R : L, b = s > 0 ? L : R;
        ctx.moveTo(a, top); ctx.quadraticCurveTo(m, top, m, top + H2 * 0.2); ctx.lineTo(m, cy - H2 * 0.2); ctx.quadraticCurveTo(m, cy, b, cy);
        ctx.quadraticCurveTo(m, cy, m, cy + H2 * 0.2); ctx.lineTo(m, bot - H2 * 0.2); ctx.quadraticCurveTo(m, bot, a, bot);
      }
      ctx.stroke(); ctx.restore();
    } };
  }
  function braceH(wd, up, sz, color) { // 横着的大括号（下括号、上括号）
    const ht = 0.28 * sz, lw = Math.max(2, 0.05 * sz);
    return { w: wd, h: up ? ht : 0, d: up ? 0 : ht, draw(x, y, st) {
      ctx.save(); stroke(st, color, lw); ctx.beginPath();
      const s = up ? -1 : 1, y0 = y + s * 0.04 * sz, y1 = y + s * ht * 0.55, y2 = y + s * ht, m = x + wd / 2;
      ctx.moveTo(x, y0); ctx.quadraticCurveTo(x, y1, x + ht * 0.6, y1); ctx.lineTo(m - ht * 0.6, y1); ctx.quadraticCurveTo(m, y1, m, y2);
      ctx.moveTo(x + wd, y0); ctx.quadraticCurveTo(x + wd, y1, x + wd - ht * 0.6, y1); ctx.lineTo(m + ht * 0.6, y1); ctx.quadraticCurveTo(m, y1, m, y2);
      ctx.stroke(); ctx.restore();
    } };
  }
  function lay(n, sz, color, depth) {
    switch (n.k) {
      case 'group': return list(n.list, sz, color, depth);
      case 'ord': case 'bin': case 'rel': case 'punct': case 'open': case 'close': return atom(n.s, n.font || 'rm', sz, color, n.k);
      case 'text': return atom(n.s, /[　-鿿＀-￯]/.test(n.s) ? 'cjk' : 'rm', /[　-鿿]/.test(n.s) ? sz * 0.86 : sz, color, 'ord');
      case 'op': {
        const b = atom(n.s, 'rm', sz, color, 'op'); b.kind = 'op';
        if (!['lim', 'max', 'min'].includes(n.s) || !n.sub || depth > 0) return b;   // lim、max、min 的下标写在正下方
        const sub = lay(n.sub, sz * 0.7, color, depth + 1), gap = 0.12 * sz, w = Math.max(b.w, sub.w);
        n._done = true;
        return { w, h: b.h, d: b.d + gap + sub.h + sub.d, kind: 'op', draw(x, y, st) { b.draw(x + (w - b.w) / 2, y, st); sub.draw(x + (w - sub.w) / 2, y + b.d + gap + sub.h, st); } };
      }
      case 'space': return { w: n.em * sz, h: 0, d: 0, kind: 'space', draw() {} };
      case 'color': return list(n.body.k === 'group' ? n.body.list : [n.body], sz, n.c, depth);
      case 'frac': {
        const fs = depth > 0 || n.small ? sz * 0.78 : sz * 0.92;
        const num = lay(n.num, fs, color, depth + 1), den = lay(n.den, fs, color, depth + 1);
        const th = Math.max(2, 0.055 * sz), gap = 0.16 * sz, ax = AX * sz, pad = 0.12 * sz, w = Math.max(num.w, den.w) + 2 * pad;
        const up = ax + th / 2 + gap + num.d, dn = den.h + gap + th / 2 - ax;
        return { w, h: up + num.h, d: dn + den.d, kind: 'inner', draw(x, y, st) {
          num.draw(x + (w - num.w) / 2, y - up, st); den.draw(x + (w - den.w) / 2, y + dn, st);
          ctx.fillStyle = st.col(color); ctx.fillRect(x + pad * 0.4, y - ax - th / 2, w - pad * 0.8, th);
        } };
      }
      case 'binom': {
        const fs = sz * 0.82, top = lay(n.n, fs, color, depth + 1), bot = lay(n.m, fs, color, depth + 1);
        const ax = AX * sz, gap = 0.2 * sz, w = Math.max(top.w, bot.w) + 0.16 * sz, up = ax + gap / 2 + top.d, dn = bot.h + gap / 2 - ax;
        const inner = { w, h: up + top.h, d: dn + bot.d, draw(x, y, st) { top.draw(x + (w - top.w) / 2, y - up, st); bot.draw(x + (w - bot.w) / 2, y + dn, st); } };
        return wrapDelims('(', ')', inner, sz, color);
      }
      case 'sqrt': {
        const body = lay(n.body, sz, color, depth), lw = Math.max(2, 0.055 * sz), gap = 0.12 * sz, rw = 0.62 * sz;
        const top = body.h + gap + lw, idx = n.index ? lay(n.index, sz * 0.55, color, depth + 1) : null;
        const lead = idx ? Math.max(0, idx.w - 0.3 * sz) : 0, w = lead + rw + body.w + 0.12 * sz;
        return { w, h: top + lw / 2 + (idx ? 0 : 0), d: Math.max(body.d, 0.08 * sz) + 0.04 * sz, kind: 'ord', draw(x, y, st) {
          const x0 = x + lead;
          if (idx) idx.draw(x0 + 0.3 * sz - idx.w, y - 0.48 * sz, st);
          ctx.save(); stroke(st, color, lw); ctx.beginPath();
          ctx.moveTo(x0 + 0.04 * sz, y - 0.34 * sz); ctx.lineTo(x0 + 0.17 * sz, y - 0.42 * sz); ctx.lineTo(x0 + 0.34 * sz, y + Math.max(body.d, 0.08 * sz));
          ctx.lineTo(x0 + rw - 0.04 * sz, y - top); ctx.lineTo(x0 + rw + body.w + 0.1 * sz, y - top); ctx.stroke(); ctx.restore();
          body.draw(x0 + rw, y, st);
        } };
      }
      case 'bigop': {
        const gs = sz * 1.5, g = atom(n.s, 'rm', gs, color, 'op'), ax = AX * sz, base = ax + (g.h - g.d) / 2;   // 字形中线落在数学轴上
        const lim = depth > 0 ? null : 1, ls = sz * 0.7;
        const sup = n.sup ? lay(n.sup, ls, color, depth + 1) : null, sub = n.sub ? lay(n.sub, ls, color, depth + 1) : null;
        const gap = 0.1 * sz, w = Math.max(g.w, sup ? sup.w : 0, sub ? sub.w : 0);
        const gTop = base + g.h, gBot = g.d - base;
        const h = gTop + (sup && lim ? gap + sup.d + sup.h : 0), d = gBot + (sub && lim ? gap + sub.h + sub.d : 0);
        n._done = true;   // 上下限画在上下方，不再当上下标
        return { w, h, d, kind: 'op', draw(x, y, st) {
          g.draw(x + (w - g.w) / 2, y - base, st);
          if (sup) sup.draw(x + (w - sup.w) / 2, y - gTop - gap - sup.d, st);
          if (sub) sub.draw(x + (w - sub.w) / 2, y + gBot + gap + sub.h, st);
        } };
      }
      case 'underbrace': case 'overbrace': {
        const up = n.k === 'overbrace', body = lay(n.body, sz, color, depth), br = braceH(body.w, up, sz, color);
        const lab = (up ? n.sup : n.sub) ? lay(up ? n.sup : n.sub, sz * 0.7, color, depth + 1) : null;
        const other = up ? (n.sub ? { sub: n.sub } : null) : (n.sup ? { sup: n.sup } : null);   // 另一边的上下标（\underbrace{2}_{底数}^{n} 的 ^n）照常当上下标排
        n._done = true;
        const gap = 0.08 * sz, w = Math.max(body.w, lab ? lab.w : 0), bx = (w - body.w) / 2;
        const extra = br.h + br.d + gap + (lab ? lab.h + lab.d + gap : 0);
        const box = { w, sx: bx + body.w, h: body.h + (up ? extra : 0), d: body.d + (up ? 0 : extra), kind: 'ord', draw(x, y, st) {
          body.draw(x + bx, y, st);
          if (up) { const yb = y - body.h - gap; br.draw(x + bx, yb, st); if (lab) lab.draw(x + (w - lab.w) / 2, yb - br.h - gap - lab.d, st); }
          else { const yb = y + body.d + gap; br.draw(x + bx, yb, st); if (lab) lab.draw(x + (w - lab.w) / 2, yb + br.d + gap + lab.h, st); }
        } };
        return other ? scripts(box, other, sz, color, depth) : box;
      }
      case 'stack': { // \overset、\underset：小字放在正上方、正下方，居中
        const body = lay(n.body, sz, color, depth), lab = lay(n.lab, sz * 0.62, color, depth + 1), gap = 0.12 * sz, w = Math.max(body.w, lab.w);
        return { w, sx: (w - body.w) / 2 + body.w, h: body.h + (n.up ? gap + lab.d + lab.h : 0), d: body.d + (n.up ? 0 : gap + lab.h + lab.d), kind: body.kind === 'rel' ? 'rel' : 'ord', ic: body.ic, draw(x, y, st) {
          body.draw(x + (w - body.w) / 2, y, st);
          if (n.up) lab.draw(x + (w - lab.w) / 2, y - body.h - gap - lab.d, st); else lab.draw(x + (w - lab.w) / 2, y + body.d + gap + lab.h, st);
        } };
      }
      case 'delim': return wrapDelims(n.open, n.close, lay(n.body, sz, color, depth), sz, color);
      case 'accent': { // 上划线、向量箭头、尖帽、循环小数的点、下划线
        const body = lay(n.body, sz, color, depth), lw = Math.max(2, 0.05 * sz), gap = 0.1 * sz, ic = body.ic || 0;
        if (n.a === 'under') return { w: body.w, h: body.h, d: body.d + gap + lw, kind: 'ord', draw(x, y, st) { body.draw(x, y, st); ctx.fillStyle = st.col(color); ctx.fillRect(x, y + body.d + gap, body.w, lw); } };
        const hh = n.a === 'arrow' ? 0.3 * sz : n.a === 'hat' ? 0.24 * sz : n.a === 'dot' ? 0.16 * sz : lw, top = body.h + gap;
        return { w: body.w, h: top + hh, d: body.d, ic, kind: 'ord', draw(x, y, st) {
          body.draw(x, y, st);
          const yb = y - top, xs = x + ic * 0.6, xe = x + body.w + ic * 0.4;   // 斜体字母的上方往右偏一点
          ctx.save(); stroke(st, color, lw); ctx.fillStyle = st.col(color); ctx.beginPath();
          if (n.a === 'bar') ctx.fillRect(xs + 0.04 * sz, yb - lw, Math.max(0.3 * sz, xe - xs - 0.08 * sz), lw);
          else if (n.a === 'arrow') { const ym = yb - hh * 0.45, x2 = Math.max(xe, xs + 0.5 * sz); ctx.moveTo(xs, ym); ctx.lineTo(x2, ym); ctx.moveTo(x2 - 0.16 * sz, ym - 0.1 * sz); ctx.lineTo(x2, ym); ctx.lineTo(x2 - 0.16 * sz, ym + 0.1 * sz); ctx.stroke(); }
          else if (n.a === 'hat') { const m = (xs + xe) / 2, hw = Math.min(0.3 * sz, Math.max(0.18 * sz, (xe - xs) / 2)); ctx.moveTo(m - hw, yb); ctx.lineTo(m, yb - hh); ctx.lineTo(m + hw, yb); ctx.stroke(); }
          else if (n.a === 'dot') { ctx.arc((xs + xe) / 2, yb - hh / 2, 0.065 * sz, 0, Math.PI * 2); ctx.fill(); }
          ctx.restore();
        } };
      }
      case 'xarrow': { // 带条件的箭头、等号（化学方程式的“点燃”“高温”写在上面）
        const fs = sz * 0.62, up = n.up ? lay(n.up, fs, color, depth + 1) : null, dn = n.dn ? lay(n.dn, fs, color, depth + 1) : null;
        const lw = Math.max(2, 0.05 * sz), ax = AX * sz, h0 = 0.2 * sz, gap = 0.1 * sz;
        const w = Math.max(1.5 * sz, (up ? up.w : 0) + 0.7 * sz, (dn ? dn.w : 0) + 0.7 * sz);
        return { w, h: ax + h0 + (up ? gap + up.d + up.h : 0), d: Math.max(0, h0 - ax) + (dn ? gap + dn.h + dn.d : 0), kind: 'rel', draw(x, y, st) {
          const ya = y - ax, x1 = x + 0.1 * sz, x2 = x + w - 0.1 * sz, hd = 0.2 * sz, o = 0.09 * sz;
          ctx.save(); stroke(st, color, lw); ctx.beginPath();
          if (n.dir === 'equal') { ctx.moveTo(x1, ya - o); ctx.lineTo(x2, ya - o); ctx.moveTo(x1, ya + o); ctx.lineTo(x2, ya + o); }
          else if (n.dir === 'harpoons') { ctx.moveTo(x1, ya - o); ctx.lineTo(x2, ya - o); ctx.lineTo(x2 - hd, ya - o - hd * 0.6); ctx.moveTo(x2, ya + o); ctx.lineTo(x1, ya + o); ctx.lineTo(x1 + hd, ya + o + hd * 0.6); }
          else if (n.dir === 'left') { ctx.moveTo(x2, ya); ctx.lineTo(x1, ya); ctx.moveTo(x1 + hd, ya - hd * 0.6); ctx.lineTo(x1, ya); ctx.lineTo(x1 + hd, ya + hd * 0.6); }
          else { ctx.moveTo(x1, ya); ctx.lineTo(x2, ya); ctx.moveTo(x2 - hd, ya - hd * 0.6); ctx.lineTo(x2, ya); ctx.lineTo(x2 - hd, ya + hd * 0.6); }
          ctx.stroke(); ctx.restore();
          if (up) up.draw(x + (w - up.w) / 2, ya - h0 - gap - up.d, st);
          if (dn) dn.draw(x + (w - dn.w) / 2, ya + h0 + gap + dn.h, st);
        } };
      }
      default: throw new Error(`公式里不认识的结构：${n.k}`);
    }
  }
  function wrapDelims(o, c, inner, sz, color) {
    const ax = AX * sz, half = Math.max(inner.h - ax, inner.d + ax, 0.5 * sz) + 0.1 * sz;
    const L = delimBox(o, half, sz, color), R = delimBox(c, half, sz, color);
    const box = hbox([{ box: L }, { box: inner, gap: 0.04 * sz }, { box: R, gap: 0.04 * sz }], sz);
    box.kind = 'inner';
    return box;
  }
  function scripts(base, n, sz, color, depth) {
    if (n._done || (!n.sup && !n.sub)) return base;
    const ss = sz * (depth > 0 ? 0.78 : 0.7);
    const sup = n.sup ? lay(n.sup, ss, color, depth + 1) : null, sub = n.sub ? lay(n.sub, ss, color, depth + 1) : null;
    let u = sup ? Math.max(0.42 * sz, base.h - 0.5 * sup.h) : 0, v = sub ? Math.max(0.2 * sz, base.d + 0.35 * sub.h - 0.15 * sz) : 0;
    if (sup && sub) { const need = 0.12 * sz - ((u - sup.d) - (sub.h - v)); if (need > 0) { u += need / 2; v += need / 2; } }
    const ic = base.ic || 0, x1 = base.sx ?? base.w;   // sx：上下标挂在哪（\underset{底数}{2}^n 的 n 紧挨着 2，不排在“底数”后面）
    const w = Math.max(base.w, x1 + Math.max(sup ? sup.w + ic : 0, sub ? sub.w : 0) + 0.04 * sz);
    return { w, h: Math.max(base.h, sup ? u + sup.h : 0), d: Math.max(base.d, sub ? v + sub.d : 0), kind: base.kind, draw(x, y, st) {
      base.draw(x, y, st);
      if (sup) sup.draw(x + x1 + ic, y - u, st);
      if (sub) sub.draw(x + x1, y + v, st);
    } };
  }
  // 一串：按前后是什么（运算、关系、标点、函数名）加 TeX 式的空隙；减号在开头或运算、关系、左括号后面当负号
  function list(nodes, sz, color, depth) {
    const items = [];
    let prev = null;
    for (const n of nodes) {
      let b = lay(n, sz, color, depth);
      b = scripts(b, n, sz, color, depth);
      let kind = b.kind || 'ord';
      if (kind === 'bin' && (!prev || ['bin', 'rel', 'open', 'punct', 'op0'].includes(prev))) kind = 'ord';
      let gap = 0;
      const tight = depth > 0 ? 0.6 : 1;
      if (prev) {
        if (kind === 'rel' || prev === 'rel') gap = (kind === 'space' || prev === 'space' ? 0 : 0.28 * tight);
        else if (kind === 'bin' || prev === 'bin') gap = 0.22 * tight;
        else if (prev === 'punct') gap = 0.17;
        else if (prev === 'op' && kind !== 'open') gap = 0.17;
        else if (kind === 'op' && !['open', 'op'].includes(prev)) gap = 0.17;   // |b| cos θ、2 sin x：函数名前面也空一点
      }
      items.push({ box: b, gap: gap * sz });
      prev = kind === 'op' && n.k === 'bigop' ? 'op' : kind;
    }
    return hbox(items, sz);
  }
  const root = lay(tree, size, null, 0);
  const out = { ...root, size, minSize, src };
  TEX_CACHE.set(key, out);
  return out;
}
// 画出来并登记给质检。o：a 透明度、color 默认颜色、hl 强调色、align left|center|right、reveal 0–1 从左往右擦出、role、bg（垫在卡片上时的底色）
function texDraw(F, x, y, o = {}) {
  const a = o.a ?? 1;
  if (a <= 0.004) return null;
  const x0 = o.align === 'center' ? x - F.w / 2 : o.align === 'right' ? x - F.w : x;
  const cols = { hl: o.hl || COL.gold, red: o.red || (LIGHT_THEME ? '#B03A2E' : '#F07A5F'), dim: COL.dim, blue: LIGHT_THEME ? '#2C5A84' : '#7FC4F0', green: LIGHT_THEME ? '#3E6B3A' : '#8FD18A' };
  const st = { col: c => (c && cols[c]) || o.color || COL.ink };
  ctx.save();
  ctx.globalAlpha = a;
  if (o.glow) { ctx.shadowColor = o.glowColor || THEME.glowColor; ctx.shadowBlur = o.glow; }
  const rv = o.reveal ?? 1;
  if (rv < 1) { ctx.beginPath(); ctx.rect(x0 - 20, y - F.h - 20, (F.w + 40) * clamp(rv), F.h + F.d + 40); ctx.clip(); }
  F.draw(x0, y, st);
  ctx.restore();
  const box = { x: x0, y: y - F.h, w: F.w, h: F.h + F.d };
  if (rv > 0.02) REG.texts.push({ s: F.src, size: F.minSize, color: o.color || COL.ink, a: a * (rv < 1 ? 0.5 : 1), role: o.role || 'formula', group: o.group || null, ...(o.bg ? { bg: o.bg } : {}), ...box });
  return box;
}
