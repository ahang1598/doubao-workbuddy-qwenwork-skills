// 积木：竖式（普通脚本，挂在 window.KIT.column）。小学加、减、乘、除竖式，一步步写出来：加法逐位、进位写小 1；减法逐位、退位点；
// 乘法一行行部分积再相加；除法逐位试商、乘、减、落位，最后写余数。整数。字卡 type "column" 也用它。只由“写到第几步”决定。
//   plan(op, a, b) → { steps, rows, … }   算好每一步（op 写 '+' '-' '×' '÷'，也认 '*' 'x' '/'）；steps 是总步数
//   draw(ctx, cx, top, p, k, o)            画出前 k 步（k 可以带小数，最后一步淡入）：(cx, top) 是竖式右边线中点往上的位置；o { size（字号，默认 72）, color, hot（当前步的颜色）, label（右边写“余 35”这类结果，默认写） }
//   size(p, s) → { w, h }                  按字号 s 估竖式的宽高（排版用）
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, clamp, sm } = F;
  const C = () => F.col();
  const OP = { '+': '+', '-': '-', '−': '-', '×': '×', '*': '×', 'x': '×', 'X': '×', '÷': '÷', '/': '÷' };
  const digits = n => String(Math.abs(Math.trunc(n))).split('').map(Number);
  function plan(op0, a, b) {
    const op = OP[op0] || op0; a = Math.trunc(+a); b = Math.trunc(+b);
    if (op === '+' || op === '-') {
      const r = op === '+' ? a + b : a - b, A = digits(a), B = digits(b), n = Math.max(A.length, B.length, digits(r).length);
      const pad = (d) => Array(n - d.length).fill(null).concat(d), PA = pad(A), PB = pad(B), PR = pad(digits(r));
      const marks = Array(n).fill(0);   // 加法：这一位上方的进位小 1；减法：这一位被借过（退位点）
      let carry = 0;
      for (let i = n - 1; i >= 0; i--) {
        const x = PA[i] || 0, y = PB[i] || 0;
        if (op === '+') { const s = x + y + carry; carry = s >= 10 ? 1 : 0; if (carry && i > 0) marks[i - 1] = 1; }
        else { const s = x - y - carry; carry = s < 0 ? 1 : 0; if (carry && i > 0) marks[i - 1] = 1; }
      }
      return { op, a, b, r, n, A: PA, B: PB, R: PR, marks, steps: n };
    }
    if (op === '×') {
      const A = digits(a), B = digits(b), rows = [];
      B.slice().reverse().forEach((d, k) => { if (B.length > 1 || true) rows.push({ v: a * d, shift: k }); });
      const r = a * b, n = Math.max(A.length, B.length + 1, digits(r).length + 1);
      return { op, a, b, r, n, A, B, rows: B.length > 1 ? rows : [], steps: B.length > 1 ? rows.length + 1 : 1 };
    }
    if (op === '÷') {
      if (b === 0) throw new Error('除数不能是 0');
      const A = digits(a), out = []; let cur = 0, started = false, q = '';
      A.forEach((d, i) => {
        cur = cur * 10 + d;
        if (!started && cur < b && i < A.length - 1) return;   // 商的最高位前面不写 0
        started = true; const qd = Math.floor(cur / b), prod = qd * b, rem = cur - prod;
        out.push({ i, cur, qd, prod, rem }); q += qd; cur = rem;
      });
      return { op, a, b, r: Math.floor(a / b), rem: a % b, A, Bd: digits(b), q, div: out, n: A.length, steps: out.length };
    }
    throw new Error(`竖式只认 + - × ÷，现在是 ${op0}`);
  }
  function size(p, s = 72) {
    const cw = s * 0.62, lh = s * 1.25;
    if (p.op === '÷') return { w: (p.Bd.length + 1 + p.A.length) * cw + s * 0.6, h: lh * (2 + p.div.length * 2) };
    if (p.op === '×') return { w: (p.n + 1) * cw, h: lh * (3 + (p.rows.length ? p.rows.length + 1 : 0)) };
    return { w: (p.n + 1) * cw, h: lh * 3.4 };
  }
  // 写一个数：右对齐到 xr（个位的格子右边线），每个数位一格
  function num(ctx, ds, xr, y, cw, s, colr, alpha = 1, shift = 0) {
    ds.forEach((d, i) => { if (d == null) return; const x = xr - (ds.length - 1 - i + shift) * cw - cw / 2; F.text(String(d), x, y, { size: s, weight: 600, color: colr, shadow: 0, font: C().nf || C().bf, alpha }); });
  }
  const line = (ctx, x0, x1, y, colr, w = 4, a = 1) => { ctx.save(); ctx.globalAlpha *= a; ctx.strokeStyle = colr; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(x1, y); ctx.stroke(); ctx.restore(); };
  function draw(ctx, cx, top, p, k, o = {}) {
    const c = C(), s = o.size || 72, cw = s * 0.62, lh = s * 1.25, ink = o.color || c.ink, hot = o.hot || c.gold, K = clamp(k, 0, p.steps), full = Math.floor(K), frac = K - full;
    const { w } = size(p, s), xr = cx + w / 2 - cw * 0.2;   // 个位格子的右边线
    if (p.op === '+' || p.op === '-') {
      num(ctx, p.A, xr, top + lh * 0.5, cw, s, ink);
      num(ctx, p.B, xr, top + lh * 1.5, cw, s, ink);
      F.text(p.op === '+' ? '+' : '−', xr - (p.n + 0.6) * cw, top + lh * 1.5, { size: s, weight: 600, color: ink, shadow: 0 });
      line(ctx, xr - (p.n + 1.1) * cw, xr + cw * 0.15, top + lh * 2.05, ink);
      for (let t = 0; t < Math.ceil(K); t++) {   // 第 t 步写从右数第 t 位
        const i = p.n - 1 - t, a = t < full ? 1 : sm(frac), x = xr - t * cw - cw / 2, colr = t === Math.ceil(K) - 1 ? hot : ink;
        if (p.R[i] != null) F.text(String(p.R[i]), x, top + lh * 2.6, { size: s, weight: 700, color: colr, shadow: 0, font: c.nf || c.bf, alpha: a });
        if (i > 0 && p.marks[i - 1]) {   // 这一位往前进 1（或者被前一位借走 1）：标在左边一位上
          const xm = x - cw;
          if (p.op === '+') F.text('1', xm + cw * 0.28, top + lh * 1.98, { size: s * 0.38, weight: 700, color: hot, shadow: 0, alpha: a });
          else { ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = hot; ctx.beginPath(); ctx.arc(xm, top + lh * 0.5 - s * 0.62, s * 0.07, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
        }
      }
      if (K >= p.steps - 0.01 && o.label !== false) F.text(`= ${p.r}`, xr + cw * 1.2, top + lh * 2.6, { size: s * 0.6, weight: 700, color: c.dim, shadow: 0, align: 'left' });
      return;
    }
    if (p.op === '×') {
      num(ctx, p.A, xr, top + lh * 0.5, cw, s, ink); num(ctx, p.B, xr, top + lh * 1.5, cw, s, ink);
      F.text('×', xr - (Math.max(p.A.length, p.B.length) + 0.6) * cw, top + lh * 1.5, { size: s, weight: 600, color: ink, shadow: 0 });
      line(ctx, xr - (p.n + 0.4) * cw, xr + cw * 0.15, top + lh * 2.05, ink);
      if (!p.rows.length) { if (K > 0) num(ctx, digits(p.r), xr, top + lh * 2.6, cw, s, hot, sm(Math.min(1, K))); return; }
      p.rows.forEach((row, t) => { if (t >= Math.ceil(K)) return; const a = t < full ? 1 : sm(frac); num(ctx, digits(row.v), xr, top + lh * (2.6 + t), cw, s, t === Math.ceil(K) - 1 ? hot : ink, a, row.shift); });
      if (K > p.rows.length) { const a = K >= p.steps ? 1 : sm(frac), y = top + lh * (2.6 + p.rows.length); line(ctx, xr - (p.n + 0.4) * cw, xr + cw * 0.15, y - lh * 0.55, ink, 4, a); num(ctx, digits(p.r), xr, y, cw, s, hot, a); }
      return;
    }
    // 除法：左边除数，“厂”字形；被除数在横线下，商写在横线上对着被除数的位
    const nb = p.Bd.length, x0 = cx - w / 2, xd = x0 + nb * cw + s * 0.3, xrA = xd + p.A.length * cw + cw * 0.2, yA = top + lh * 1.5;
    num(ctx, p.Bd, xd - s * 0.2, yA, cw, s, ink);
    ctx.save(); ctx.strokeStyle = ink; ctx.lineWidth = 4; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(xd - s * 0.05, yA + s * 0.5); ctx.quadraticCurveTo(xd + s * 0.18, yA, xd - s * 0.02, yA - s * 0.62); ctx.lineTo(xrA + cw * 0.2, yA - s * 0.62); ctx.stroke(); ctx.restore();
    num(ctx, p.A, xrA, yA, cw, s, ink);
    let y = yA;
    p.div.forEach((st, t) => {
      if (t >= Math.ceil(K)) return; const a = t < full ? 1 : sm(frac), colr = t === Math.ceil(K) - 1 ? hot : ink, xi = xrA - (p.A.length - 1 - st.i) * cw;   // 这一步对齐到被除数第 i 位
      F.text(String(st.qd), xi - cw / 2, top + lh * 0.5, { size: s, weight: 700, color: colr, shadow: 0, font: c.nf || c.bf, alpha: a });
      const next = p.div[t + 1];
      if (st.qd === 0 && t > 0) {   // 商 0：不写 0 乘除数，直接把下一位落下来接在后面
        if (next) num(ctx, digits(st.rem * 10 + p.A[next.i]), xi + cw, y, cw, s, colr, a);
        return;
      }
      num(ctx, digits(st.prod), xi, y + lh, cw, s, colr, a); line(ctx, xi - digits(st.prod).length * cw - cw * 0.2, xi + cw * 0.1, y + lh * 1.55, colr, 4, a);
      // 余数；还有下一位就把它落下来，写成一个数（对齐到下一位）
      if (next) num(ctx, digits(st.rem * 10 + p.A[next.i]), xi + cw, y + lh * 2.05, cw, s, colr, a);
      else num(ctx, digits(st.rem), xi, y + lh * 2.05, cw, s, colr, a);
      y += lh * 2.05;
    });
    if (K >= p.steps - 0.01 && o.label !== false) F.text(p.rem ? `${p.a} ÷ ${p.b} = ${p.r}……${p.rem}` : `${p.a} ÷ ${p.b} = ${p.r}`, xrA + cw * 1.2, top + lh * 0.5, { size: s * 0.55, weight: 700, color: c.dim, shadow: 0, align: 'left' });
  }
  K.column = { plan, draw, size };
})();
