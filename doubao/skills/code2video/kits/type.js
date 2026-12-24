// 积木：字效（普通脚本，挂在 window.KIT.type）。都是“给定这一幕里的秒数 u 画一次”的纯函数，颜色和字体默认跟风格卡走。
//   pop(ctx, words, x, y, u, o)        一串词逐个放大回弹落位（口号、关键词、片头）。o：{ at, gap 每词间隔秒, size, color, hl, font, weight, align, max }
//   typewriter(ctx, str, x, y, u, o)   打字机：按 cps 一个字一个字出来，带光标。o：{ at, cps, size, color, font, weight, align, caret }
//   karaoke(ctx, str, x, y, u, o)      卡拉 OK：a 到 b 秒之间颜色从左到右扫过去（歌词、拍手歌、朗读跟读）。o：{ a, b, size, color, hl, font, weight, align }
//   vertical(ctx, str, x, y, o)        竖排：从右往左一列列（\n 换列），标点放在格子右上角。o：{ size, color, font, weight, gap 字距, colGap 列距, alpha, hl 亮的字数 }
//   ruby(ctx, str, py, x, y, o)        带拼音的字：py 是一串拼音（空格分开，标点写 -），拼音写在字上方。o：{ size, color, pyColor, align, font, hl [下标…] }
//   seal(ctx, text, x, y, s, o)        印章：2 字或 4 字，朱红底白字，边缘不规整。o：{ color, rot, seed }
//   bubble(ctx, text, x, y, o)         对话气泡：(x, y) 是气泡中心；o：{ tail [x, y] 尖角指向, kind 'round'/'think'/'shout'/'rect', max 每行字数, size, color, fill, pop 0–1（弹出动画）, alpha } 返回 { x, y, w, h }
//   barrage(ctx, items, u, o)          弹幕：items [{ text, at, row, color, me }]，在安全区里从右往左飘（不写 row 自动分行、不叠字）。o：{ y0, rows, speed 像素/秒, size }
//   callout(ctx, text, x, y, tx, ty, o) 引线标注：字在 (x, y)，细线指到 (tx, ty)，o：{ at, size, color, line, dot, align, u }
//   highlight(ctx, x, y, w, h, u, o)   荧光笔从左往右划过（先画它再写字）。o：{ at, dur, color }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { clamp, sm, ramp, back, rgba, rng } = F;
  const C = () => F.col();
  const font = role => (K.looks && K.looks.def ? K.looks.font(role) : (role === 'title' && C().serif ? K.shots.SERIF : F.FONT));
  const PYF = '"PingFang SC","Helvetica Neue","Noto Sans CJK SC",Arial,sans-serif';

  function pop(ctx, words, x, y, u, o = {}) {
    const c = C(), ws = (Array.isArray(words) ? words : String(words).split(/\s+/)).filter(Boolean);
    const size = o.size || 96, gap = o.gap ?? 0.35, at = o.at || 0, f = o.font || font('title'), wt = o.weight || c.tw || 800;
    ctx.save(); ctx.font = `${wt} ${size}px ${f}`;
    const wsz = ws.map(w => ctx.measureText(w.replace(/【|】/g, '')).width), sp = size * (o.space ?? 0.35), tot = wsz.reduce((a, b) => a + b, 0) + sp * (ws.length - 1);
    ctx.restore();
    let px = o.align === 'left' ? x : o.align === 'right' ? x - tot : x - tot / 2;
    ws.forEach((w, i) => {
      const p = clamp((u - at - i * gap) / 0.28);
      if (p > 0) {
        const hl = /^【.*】$/.test(w), sc = 1 + 0.6 * (1 - back(p));
        ctx.save(); ctx.translate(px + wsz[i] / 2, y); ctx.scale(sc, sc);
        K.shots.big(ctx, w.replace(/【|】/g, ''), 0, 0, { max: 99, size, weight: wt, color: hl ? (o.hl || c.gold) : (o.color || c.ink), hl: o.hl || c.gold, alpha: clamp(p * 2.5), font: f, glow: o.glow ?? c.glow }, c);
        ctx.restore();
      }
      px += wsz[i] + sp;
    });
    return tot;
  }

  function typewriter(ctx, str, x, y, u, o = {}) {
    const c = C(), cps = o.cps || 12, n = Math.floor(clamp((u - (o.at || 0)) * cps, 0, 1e9)), s = [...String(str)].slice(0, n).join('');
    const size = o.size || 56, f = o.font || font('body');
    ctx.save(); ctx.font = `${o.weight || 600} ${size}px ${f}`; ctx.textBaseline = 'middle'; ctx.textAlign = o.align || 'left'; ctx.fillStyle = o.color || c.ink; ctx.fillText(s, x, y);
    if (o.caret !== false && (Math.floor(u * 2) % 2 === 0 || n < [...String(str)].length)) { const w = ctx.measureText(s).width, cx = (o.align === 'center' ? x + w / 2 : o.align === 'right' ? x : x + w) + 6; ctx.fillStyle = o.caretColor || c.gold; ctx.fillRect(cx, y - size * 0.45, Math.max(3, size * 0.07), size * 0.9); }
    ctx.restore();
  }

  function karaoke(ctx, str, x, y, u, o = {}) {
    const c = C(), size = o.size || 64, f = o.font || font('body'), a = o.a ?? 0, b = o.b ?? 1;
    ctx.save(); ctx.font = `${o.weight || 700} ${size}px ${f}`; ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
    const w = ctx.measureText(str).width, x0 = o.align === 'left' ? x : o.align === 'right' ? x - w : x - w / 2, k = clamp((u - a) / Math.max(0.01, b - a));
    ctx.fillStyle = o.color || c.dim; ctx.fillText(str, x0, y);
    if (k > 0) { ctx.save(); ctx.beginPath(); ctx.rect(x0 - 4, y - size, w * k + 4, size * 2); ctx.clip(); ctx.fillStyle = o.hl || c.gold; if (c.glow) { ctx.shadowColor = c.glow; ctx.shadowBlur = size * 0.35; } ctx.fillText(str, x0, y); ctx.restore(); }
    ctx.restore();
  }

  const PUNCT = /[，。、；：！？,.;:!?]/, ROT = /[（）()《》〈〉「」『』—…～\-]/;
  function vertical(ctx, str, x, y, o = {}) {
    const c = C(), size = o.size || 64, f = o.font || font('title'), gap = o.gap ?? size * 0.12, colGap = o.colGap ?? size * 0.7;
    const cols = String(str).split('\n'); let k = 0;
    ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.font = `${o.weight || 600} ${size}px ${f}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    cols.forEach((col, ci) => {
      const cx = x - ci * (size + colGap); let cy = y;
      for (const ch of col) {
        const lit = o.hl == null || k < o.hl; k++;
        ctx.fillStyle = lit ? (o.color || c.ink) : rgba(o.color || c.ink, 0.25);
        if (PUNCT.test(ch)) { ctx.save(); ctx.font = `${o.weight || 600} ${size * 0.8}px ${f}`; ctx.fillText(ch, cx + size * 0.3, cy - size * 0.25); ctx.restore(); }
        else if (ROT.test(ch)) { ctx.save(); ctx.translate(cx, cy); ctx.rotate(Math.PI / 2); ctx.fillText(ch, 0, 0); ctx.restore(); }
        else ctx.fillText(ch, cx, cy);
        cy += size + gap;
      }
    });
    ctx.restore();
    return { w: cols.length * (size + colGap) - colGap, h: Math.max(...cols.map(s => [...s].length)) * (size + gap) };
  }

  function ruby(ctx, str, py, x, y, o = {}) {
    const c = C(), size = o.size || 72, f = o.font || font('body'), chars = [...String(str)], pys = Array.isArray(py) ? py : String(py || '').split(/\s+/);
    const cell = size * 1.12, w = cell * chars.length, x0 = o.align === 'left' ? x : o.align === 'right' ? x - w : x - w / 2, pySize = o.pySize || Math.round(size * 0.36);
    ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    let j = 0;
    chars.forEach((ch, i) => {
      const cx = x0 + cell * (i + 0.5), hl = (o.hl || []).includes(i), punct = PUNCT.test(ch) || ROT.test(ch);
      ctx.font = `${o.weight || 600} ${size}px ${f}`; ctx.fillStyle = hl ? c.gold : (o.color || c.ink); ctx.fillText(ch, cx, y);
      const p = punct ? '' : (pys[j++] || ''); if (p && p !== '-') { ctx.font = `500 ${pySize}px ${PYF}`; ctx.fillStyle = hl ? c.gold : (o.pyColor || c.dim); ctx.fillText(p, cx, y - size * 0.78); }
    });
    ctx.restore();
    return w;
  }

  function seal(ctx, text, x, y, s = 90, o = {}) {
    const r = rng(o.seed || 7), colr = o.color || '#B3261E', chs = [...String(text)];
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot ?? -0.06); if (o.alpha != null) ctx.globalAlpha *= o.alpha;
    ctx.beginPath(); const n = 28; for (let i = 0; i <= n; i++) { const t = i / n * 4, side = Math.floor(t) % 4, f = t - Math.floor(t), j = (r() - 0.5) * s * 0.035; const P = [[-1, -1], [1, -1], [1, 1], [-1, 1]], a = P[side], b = P[(side + 1) % 4]; const px = (a[0] + (b[0] - a[0]) * f) * s / 2 + j, py = (a[1] + (b[1] - a[1]) * f) * s / 2 + j; i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); }
    ctx.closePath(); ctx.fillStyle = colr; ctx.fill();
    ctx.fillStyle = '#FFF4EC'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; const f = K.looks ? K.looks.FONTS.kai : '"Kaiti SC","STKaiti","Noto Serif CJK SC",serif';
    if (chs.length >= 4) { ctx.font = `700 ${s * 0.36}px ${f}`; [[1, -1, 0], [1, 1, 1], [-1, -1, 2], [-1, 1, 3]].forEach(([cx, cy, i]) => ctx.fillText(chs[i], cx * s * 0.2, cy * s * 0.2)); }
    else if (chs.length === 2) { ctx.font = `700 ${s * 0.4}px ${f}`; ctx.fillText(chs[0], 0, -s * 0.2); ctx.fillText(chs[1], 0, s * 0.2); }
    else if (chs.length === 3) { ctx.font = `700 ${s * 0.29}px ${f}`; chs.forEach((ch, i) => ctx.fillText(ch, 0, (i - 1) * s * 0.3)); }
    else { ctx.font = `700 ${s * 0.62}px ${f}`; ctx.fillText(chs.join(''), 0, 0); }
    ctx.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 40; i++) { ctx.globalAlpha = 0.3 + r() * 0.5; ctx.beginPath(); ctx.arc((r() - 0.5) * s, (r() - 0.5) * s, 0.6 + r() * 2.2, 0, Math.PI * 2); ctx.fill(); }
    ctx.restore();
  }

  function bubble(ctx, text, x, y, o = {}) {
    const c = C(), size = o.size || 44, f = o.font || font('body'), max = o.max || 12, lines = K.shots.wrap(text, max), kind = o.kind || 'round';
    ctx.save(); ctx.font = `600 ${size}px ${f}`;
    const tw = Math.max(...lines.map(l => ctx.measureText(l.map(t => t.replace(/^【|】$/g, '')).join('')).width)), w = tw + size * 1.4, h = lines.length * size * 1.35 + size * 0.9;
    ctx.restore();
    const p = o.pop == null ? 1 : back(clamp(o.pop)), a = o.alpha ?? 1;
    if (p <= 0 || a <= 0) return { x, y, w, h };
    const lineish = ['line', 'outline', 'sketch'].includes(c.style), fill = o.fill || (lineish ? rgba(c.bg, 0.88) : '#FFFFFF'), ink = o.color || (lineish ? c.ink : '#2A2633'), st = lineish ? (c.line || c.ink) : (c.style === 'paper' ? null : '#2A2633');
    ctx.save(); ctx.globalAlpha *= a; ctx.translate(x, y); ctx.scale(p, p); ctx.translate(-x, -y);
    const tail = o.tail, path = g => {
      if (kind === 'shout') { const n = 18; for (let i = 0; i <= n * 2; i++) { const t = i / (n * 2) * Math.PI * 2, rr = i % 2 ? 1 : 1.18; g.lineTo(x + Math.cos(t) * w * 0.58 * rr, y + Math.sin(t) * h * 0.62 * rr); } g.closePath(); return; }
      if (kind === 'think') { g.ellipse(x, y, w * 0.58, h * 0.62, 0, 0, Math.PI * 2); return; }
      const r = kind === 'rect' ? 14 : Math.min(h / 2, 34); K.shots.rr(g, x - w / 2, y - h / 2, w, h, r);
      if (tail) { const bx = clamp(tail[0], x - w / 2 + r + 20, x + w / 2 - r - 20), by = tail[1] > y ? y + h / 2 - 1 : y - h / 2 + 1; g.moveTo(bx - 22, by); g.lineTo(tail[0], tail[1]); g.lineTo(bx + 22, by); g.closePath(); }
    };
    const bst = c.style === 'line' ? 'line' : lineish || c.style === 'silhouette' ? 'flat' : undefined;
    F.shape(ctx, path, fill, { stroke: st, lw: 4, style: bst });
    if (kind === 'think' && tail) for (let i = 1; i <= 3; i++) { const k = i / 4, bx = x + (tail[0] - x) * (0.55 + k * 0.45), by = y + (tail[1] - y) * (0.55 + k * 0.45); F.shape(ctx, g => g.arc(bx, by, 14 - i * 3, 0, Math.PI * 2), fill, { stroke: st, lw: 3, style: bst }); }
    lines.forEach((l, i) => K.shots.richLine(ctx, l, x, y + (i - (lines.length - 1) / 2) * size * 1.35, { size, weight: 600, color: ink, hl: c.gold, font: f }));
    ctx.restore();
    return { x, y, w, h };
  }

  function barrage(ctx, items, u, o = {}) {
    const c = C(), size = o.size || 40, rows = o.rows || 4, y0 = o.y0 ?? 120, sp = o.speed || 300, W = F.W, f = o.font || font('body');
    ctx.save(); ctx.font = `600 ${size}px ${f}`; ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
    // 没写 row 的自动分行：按出现先后，放进前一条已经让开位置的那一行（同一行不叠字）
    // 每行记上一条出发的时刻：新的一条要等上一条往左让出“自己的宽度 + 80 像素”才能出；三行都没让开就往后推
    // 后面那条比前面的快会追上：这时等前面那条整条走完再出
    const S0 = F.SAFE, last = Array.from({ length: rows }, () => ({ at: -1e9, v: sp })), rowOf = [], atOf = [];
    [...items.keys()].sort((a, b) => (items[a].at || 0) - (items[b].at || 0)).forEach(i => {
      const it = items[i], w = ctx.measureText(it.text).width, v = it.speed || sp, at0 = it.at || 0;
      const ready = r => (v > last[r].v + 1 ? last[r].at + (S0.x1 - S0.x0) / last[r].v : last[r].at + (w + 80) / v);
      let r = it.row; if (r == null) { r = [...last.keys()].find(k => ready(k) <= at0); if (r == null) r = [...last.keys()].reduce((a, k) => (ready(k) < ready(a) ? k : a), 0); }
      const at = Math.max(at0, ready(r)); rowOf[i] = r; atOf[i] = at; last[r] = { at, v };
    });
    // 只在安全区里滚：从右边安全线进来、到左边安全线淡出（字不出安全区，体检不报）
    const S = F.SAFE;
    items.forEach((it, i) => {
      const t = u - atOf[i]; if (t < 0) return;
      const w = ctx.measureText(it.text).width, x = S.x1 - w - 10 - t * (it.speed || sp); if (x < S.x0) return;
      const fa = clamp(t / 0.25) * clamp((x - S.x0) / 140); if (fa <= 0.02) return;
      ctx.save(); ctx.globalAlpha *= fa;
      const y = y0 + rowOf[i] * size * 1.6;
      if (it.me) { ctx.save(); ctx.fillStyle = rgba(it.color || c.gold, 0.18); ctx.strokeStyle = it.color || c.gold; ctx.lineWidth = 3; K.shots.rr(ctx, x - 18, y - size * 0.75, w + 36, size * 1.5, size * 0.75); ctx.fill(); ctx.stroke(); ctx.restore(); }
      ctx.lineJoin = 'round'; ctx.lineWidth = Math.max(2, size / 9); ctx.strokeStyle = 'rgba(10,10,20,0.75)'; ctx.strokeText(it.text, x, y);
      ctx.fillStyle = it.color || '#FFFFFF'; ctx.fillText(it.text, x, y);
      ctx.restore();
    });
    ctx.restore();
  }

  function callout(ctx, text, x, y, tx, ty, o = {}) {
    const c = C(), k = o.u == null ? 1 : sm(ramp(o.u, o.at || 0, (o.at || 0) + 0.5)); if (k <= 0) return;
    const size = o.size || 38, colr = o.line || (c.style === 'line' ? c.line : c.dim), f = o.font || font('body');
    ctx.save(); ctx.globalAlpha *= k; ctx.strokeStyle = colr; ctx.lineWidth = 3; ctx.setLineDash([]); if (c.style === 'line') { ctx.shadowColor = colr; ctx.shadowBlur = 10; }
    const ex = x + (tx - x) * k, ey = y + (ty - y) * k; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(ex, ey); ctx.stroke(); ctx.shadowBlur = 0;
    if (o.dot !== false) { ctx.fillStyle = colr; ctx.beginPath(); ctx.arc(tx, ty, 7, 0, Math.PI * 2); ctx.fill(); }
    ctx.font = `700 ${size}px ${f}`; ctx.textBaseline = 'middle'; ctx.textAlign = o.align || (tx < x ? 'left' : 'right');
    const dx = ctx.textAlign === 'left' ? 12 : -12; ctx.lineJoin = 'round'; ctx.lineWidth = Math.max(2, size / 9); ctx.strokeStyle = c.style === 'line' ? 'rgba(10,8,30,0.8)' : c.bg; ctx.strokeText(text, x + dx, y); ctx.fillStyle = o.color || c.ink; ctx.fillText(text, x + dx, y);
    ctx.restore();
  }

  function highlight(ctx, x, y, w, h, u, o = {}) {
    const c = C(), k = sm(ramp(u, o.at || 0, (o.at || 0) + (o.dur || 0.5))); if (k <= 0) return;
    ctx.save(); ctx.fillStyle = o.color || rgba(c.gold, 0.3); ctx.beginPath(); ctx.moveTo(x, y + h * 0.1); ctx.lineTo(x + w * k, y); ctx.lineTo(x + w * k, y + h); ctx.lineTo(x, y + h * 0.95); ctx.closePath(); ctx.fill(); ctx.restore();
  }

  K.type = { pop, typewriter, karaoke, vertical, ruby, seal, bubble, barrage, callout, highlight, font };
})();
