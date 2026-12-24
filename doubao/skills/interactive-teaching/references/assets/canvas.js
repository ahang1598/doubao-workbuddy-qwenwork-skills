/* 白板互动教学设计系统 · 画布与排版脚本。由 scripts/inline.py 拼进页面。
 * fitCanvas：画布适配和全屏按钮；fmt / fmtUnit：数值格式；tex：公式排版；chem / chemText：化学式排版；icon：引用 icons.svg 里的图标。 */

function cssPx(name, fallback) {
  var v = parseFloat(getComputedStyle(document.documentElement).getPropertyValue(name));
  return isNaN(v) ? fallback : v;
}

// 画布高 --canvas-h，宽在 --canvas-w-min 到 --canvas-w-max 间随视口比例伸缩，再整体缩放进视口。
// 宽度变化时调用 onWidth(cw)，页面在这里重绘。标题行最右自动加全屏按钮。
function fitCanvas(viewport, canvas, onWidth) {
  var H = cssPx('--canvas-h', 1080), W_MIN = cssPx('--canvas-w-min', 1440), W_MAX = cssPx('--canvas-w-max', 1920), last = 0;
  addFullscreen(canvas);
  function fit() {
    var w = viewport.clientWidth, h = viewport.clientHeight;
    if (!w || !h) return;
    var cw = Math.round(Math.max(W_MIN, Math.min(W_MAX, H * w / h)));
    var s = Math.min(w / cw, h / H);
    canvas.style.width = cw + 'px';
    canvas.style.transform = 'translate(' + (w - cw * s) / 2 + 'px,' + (h - H * s) / 2 + 'px) scale(' + s + ')';
    if (cw === last) return;
    last = cw;
    compact();
    if (onWidth) onWidth(cw);
  }
  // 标题行放不下时隐藏操作提示（按步推进时改为隐藏标题）。宽度变了、读数或那一句变了都重新判断
  var bar = canvas.querySelector('.bd-titlebar');
  function compact() {
    if (!bar) return;
    bar.classList.remove('bd-compact');
    if (bar.scrollWidth > bar.clientWidth) bar.classList.add('bd-compact');
  }
  if (bar && window.MutationObserver) new MutationObserver(compact).observe(bar, { childList: true, characterData: true, subtree: true });
  if (window.ResizeObserver) new ResizeObserver(fit).observe(viewport);
  window.addEventListener('resize', fit);
  fit();
  return fit;
}

// 全屏：标题行最右一个图标按钮，F 键同效，不计入控件数。浏览器不允许全屏时（如 iframe 没有 allowfullscreen）不放。
function addFullscreen(canvas) {
  var doc = document, root = doc.documentElement;
  var bar = canvas.querySelector('.bd-titlebar');
  if (!bar || bar.querySelector('.bd-fullscreen') || !(doc.fullscreenEnabled || doc.webkitFullscreenEnabled)) return;
  var b = doc.createElement('button');
  b.type = 'button';
  b.className = 'bd-btn bd-btn-icon bd-fullscreen';
  function on() { return !!(doc.fullscreenElement || doc.webkitFullscreenElement); }
  function label() {
    b.innerHTML = icon(on() ? 'fullscreen-exit' : 'fullscreen');
    b.setAttribute('aria-label', on() ? '退出全屏' : '全屏');
  }
  function toggle() {
    if (on()) (doc.exitFullscreen || doc.webkitExitFullscreen).call(doc);
    else (root.requestFullscreen || root.webkitRequestFullscreen).call(root);
  }
  b.addEventListener('click', toggle);
  doc.addEventListener('fullscreenchange', label);
  doc.addEventListener('webkitfullscreenchange', label);
  doc.addEventListener('keydown', function (e) {
    if ((e.key === 'f' || e.key === 'F') && !/^(input|textarea|select)$/i.test(e.target.tagName || '')) toggle();
  });
  label();
  bar.appendChild(b);
}

// 固定小数位；负号用 U+2212
function fmt(value, digits) {
  var s = Number(value).toFixed(digits || 0);
  if (Number(s) === 0) s = (0).toFixed(digits || 0);
  return s.replace('-', '−');
}

// 数值加单位：°、′、″、% 前不空格
function fmtUnit(value, digits, unit) {
  var s = fmt(value, digits);
  return unit ? s + (/^[°′″%]/.test(unit) ? '' : ' ') + unit : s;
}

// 混排文字转 HTML：$…$ 内按公式排版（字母斜体；数字、运算符、函数名、π 正体），其余原样。
// 公式内支持 _x 下标、^x 上标、\frac{分子}{分母}；- * ' <= >= != 自动换成 − × ′ ≤ ≥ ≠。
var TEX_FUNCS = /^(sin|cos|tan|cot|lg|ln|log|lim|max|min)/;
var TEX_SWAPS = { '<=': '≤', '>=': '≥', '!=': '≠', '-': '−', '*': '×', "'": '′' };
function texEscape(s) {
  return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; });
}
function texMath(src) {
  var out = '', i = 0;
  while (i < src.length) {
    var rest = src.slice(i), c = src[i], m;
    if ((m = TEX_FUNCS.exec(rest))) { out += '<span class="bd-math">' + m[1] + '</span>'; i += m[1].length; continue; }
    if (rest.indexOf('\\frac{') === 0) {
      var j1 = src.indexOf('}', i + 6), j2 = src.indexOf('}', j1 + 2);
      out += '<span class="bd-frac"><span>' + texMath(src.slice(i + 6, j1)) + '</span><span>' + texMath(src.slice(j1 + 2, j2)) + '</span></span>';
      i = j2 + 1;
      continue;
    }
    if (c === '_' || c === '^') {
      var tag = c === '_' ? 'sub' : 'sup', t;
      i++;
      if (src[i] === '{') { var j = src.indexOf('}', i); t = src.slice(i + 1, j); i = j + 1; } else { t = src[i]; i++; }
      out += '<' + tag + ' class="bd-' + tag + (/^[A-Za-z]$/.test(t) ? ' bd-italic' : '') + '">' + texMath(t).replace(/<[^>]+>/g, '') + '</' + tag + '>';
      continue;
    }
    var swap = TEX_SWAPS[rest.slice(0, 2)] ? rest.slice(0, 2) : TEX_SWAPS[c] ? c : null;
    if (swap) { out += '<span class="bd-math">' + TEX_SWAPS[swap] + '</span>'; i += swap.length; continue; }
    out += /[A-Za-zΑ-Ωα-ω]/.test(c) && c !== 'π'
      ? '<span class="bd-var">' + c + '</span>'
      : '<span class="bd-math">' + texEscape(c) + '</span>';
    i++;
  }
  return out;
}
function tex(src) {
  return String(src).split('$').map(function (seg, n) { return n % 2 ? texMath(seg) : texEscape(seg); }).join('');
}

// 化学式和化学方程式：chem('2H2O')、chem('O2-')、chem('4P + 5O2 ={点燃} 2P2O5')。tex() 把字母排成斜体，不能用来写化学式。
// 元素符号和系数正体；元素或右括号后的数字下标；末尾的正负号是电荷，上标成「2−」，1 省略。电荷前的数字这样分：
// 单个元素时是电荷（O2- → O²⁻，Mg2+ → Mg²⁺）；原子团时末位是电荷、其余是下标（SO42- → SO₄²⁻，NH4+ → NH₄⁺，NO3- → NO₃⁻）。也可用 ^ 写明：'SO4^2-'。
// 词之间用空格：'+' 是加号，'=' 或 '={条件}' 是等号（条件写在等号上方，可含化学式，如 ={MnO2}），'↑' '↓' 原样；汉字等其他词原样。
// chem() 返回 HTML 字符串（已转义，<strong> 在外面拼）；SVG 里用 chemText(parent, x, y, src, attrs)，返回 <g>。
function chemParts(src) {
  var out = [];
  String(src).split(/(\s+)/).forEach(function (w) {
    if (!w) return;
    if (/^\s+$/.test(w)) { out.push({ t: 'space' }); return; }
    var eq = /^(?:=+|→|->)(?:\{([^}]*)\})?$/.exec(w);
    if (eq) { out.push({ t: 'eq', s: eq[1] || '' }); return; }
    if (w === '+' || w === '↑' || w === '↓') { out.push({ t: 'op', s: w }); return; }
    var m = /^(\d*)([A-Z(\[].*?)([↑↓]?)$/.exec(w), body, mag = '', sign = '';
    if (m) {
      body = m[2];
      var c = /^(.*?)\^(\d*)([+\-−])$/.exec(body) || /^(.*?)(\d*)([+\-−])$/.exec(body);
      if (c) {
        body = c[1]; sign = c[3]; mag = c[2];
        if (body.indexOf('^') < 0 && !/\^/.test(m[2]) && !/^[A-Z][a-z]?$/.test(body)) {   // 原子团：末位是电荷，其余是下标
          if (mag.length > 1) { body += mag.slice(0, -1); mag = mag.slice(-1); } else { body += mag; mag = ''; }
        }
      }
    }
    if (!m || !/^(?:[A-Z][a-z]?|[()\[\]·]|\d+)+$/.test(body)) { out.push({ t: 'text', s: w }); return; }
    if (m[1]) out.push({ t: 'el', s: m[1] });
    var prev = '';
    body.replace(/[A-Z][a-z]?|[()\[\]·]|\d+/g, function (tok) {
      // 元素、右括号后的数字下标；「·」后的数字是结晶水的系数，正体
      out.push({ t: /^\d/.test(tok) && prev !== '·' ? 'sub' : 'el', s: tok });
      prev = tok;
    });
    if (sign) out.push({ t: 'sup', s: (mag && mag !== '1' ? mag : '') + (sign === '+' ? '+' : '−') });
    if (m[3]) out.push({ t: 'op', s: m[3] });
  });
  // 中文标点两侧不留空格：'4 个 P 、 5 个 O2' 排成「4 个 P、5 个 O₂」
  return out.filter(function (p, i) {
    var punct = function (q) { return q && q.t === 'text' && /^[、，。；：！？]$/.test(q.s); };
    return p.t !== 'space' || !(punct(out[i - 1]) || punct(out[i + 1]));
  });
}
function chemHtml(parts) {
  return parts.map(function (p) {
    if (p.t === 'sub') return '<sub class="bd-chem-sub">' + p.s + '</sub>';
    if (p.t === 'sup') return '<sup class="bd-chem-sup">' + p.s + '</sup>';
    if (p.t === 'eq') return '<span class="bd-chem-eq"><span class="bd-chem-cond">' + chemHtml(chemParts(p.s)) + '</span></span>';
    if (p.t === 'space') return ' ';
    return p.t === 'text' ? '<span class="bd-chem-text">' + texEscape(p.s) + '</span>' : texEscape(p.s);
  }).join('');
}
function chem(src) {
  return '<span class="bd-chem">' + chemHtml(chemParts(src)) + '</span>';
}
// SVG 版：attrs 同 svgText，可写 class（默认 'bd-label bd-chem'）和 text-anchor。等号画成两条线，条件写在上方，等号按条件的长短加长。
function chemText(parent, x, y, src, attrs) {
  var NS = 'http://www.w3.org/2000/svg', g = document.createElementNS(NS, 'g'), t = document.createElementNS(NS, 'text'), eqs = [], n = 0;
  attrs = attrs || {};
  function el(tag, a, cls, text) {
    var e = document.createElementNS(NS, tag);
    for (var k in a) e.setAttribute(k, a[k]);
    if (cls) e.setAttribute('class', cls);
    if (text != null) e.textContent = text;
    return e;
  }
  t.setAttribute('x', x); t.setAttribute('y', y);
  for (var k in attrs) if (k !== 'class') t.setAttribute(k, attrs[k]);
  t.setAttribute('class', attrs['class'] || 'bd-label bd-chem');
  chemParts(src).forEach(function (p) {
    // 等号占 2 个全角空格；条件长时按每个汉字 1 格、每个字母或数字半格加长
    var len = p.t === 'eq' ? Math.max(2, Math.ceil(p.s.replace(/[\x00-\xff]/g, '').length + p.s.replace(/[^\x00-\xff]/g, '').length / 2) + 1) : 0;
    var s = p.t === 'space' ? ' ' : p.t === 'eq' ? new Array(len + 1).join(' ') : p.s;
    if (p.t === 'eq') eqs.push({ at: n, len: len, cond: p.s });
    var a = p.t === 'sub' ? { 'baseline-shift': '-0.25em' } : p.t === 'sup' ? { 'baseline-shift': '0.45em' } : {};
    t.appendChild(el('tspan', a, p.t === 'sub' ? 'bd-chem-sub' : p.t === 'sup' ? 'bd-chem-sup' : p.t === 'text' ? 'bd-chem-text' : null, s));
    n += s.length;
  });
  g.appendChild(t);
  parent.appendChild(g);
  eqs.forEach(function (q) {
    var x0, x1, yy = y;
    try {
      var b0 = t.getExtentOfChar(q.at), b1 = t.getExtentOfChar(q.at + q.len - 1);
      x0 = b0.x + 4; x1 = b1.x + b1.width - 4; yy = b0.y + b0.height * 0.62;
    } catch (err) { x0 = x; x1 = x + 32 * q.len; }   // 未渲染时
    g.appendChild(el('path', { d: 'M ' + x0 + ' ' + (yy - 5) + ' H ' + x1 + ' M ' + x0 + ' ' + (yy + 5) + ' H ' + x1 }, 'bd-chem-eq-line'));
    if (q.cond) chemText(g, (x0 + x1) / 2, yy - 16, q.cond, { 'text-anchor': 'middle', 'class': 'bd-label bd-chem bd-chem-small' });
  });
  return g;
}

// 图标：icons.svg 内嵌后按名称引用。play、pause 为实心图标
function icon(name) {
  var filled = name === 'play' || name === 'pause' ? ' bd-icon-filled' : '';
  return '<svg class="bd-icon' + filled + '" aria-hidden="true"><use href="#i-' + name + '"/></svg>';
}
