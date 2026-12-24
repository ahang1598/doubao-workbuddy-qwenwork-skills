// 积木：界面（普通脚本，挂在 window.KIT.ui）。窗口、终端、代码、浏览器、手机、聊天、按钮和鼠标、进度条、弹窗、搜索框、表格、
// 新闻字幕条和滚动条、HUD 角框、编曲音轨。“格式即概念”：用观众熟悉的界面讲知识（信息科技、编程、时事科普、复习闯关）。只由时间决定。
//   win(ctx, x, y, w, h, o)          窗口：o { title, kind 'mac'/'win'/'terminal'/'browser', url, appear 0–1, dark（深色窗） }；返回内容区 { x, y, w, h }
//   terminal(ctx, x, y, w, h, u, lines, o)  终端逐行打字：lines 文字数组（以 '$ ' 开头的算命令，其余是输出）；o { t0, cps（每秒几个字）, title }
//   code(ctx, x, y, w, h, u, src, o) 代码：行号、简单着色（关键字、字符串、数字、注释）、逐字打出；o { t0, cps, hl（高亮第几行，从 1 起）, lang 'py'/'js'/'c', title, size }
//   phone(ctx, x, y, h, o)           手机外框（(x, y) 中心，h 高）：o { time '9:41', dark }；返回屏幕区
//   chat(ctx, x, y, w, u, msgs, o)   聊天气泡：msgs [{ who, text, me（右边）, at（出现秒数） }]；o { size, name（标题） }；最新一条下面有“对方正在输入”
//   button(ctx, x, y, w, h, text, o) 按钮：o { press 0–1, color, glow }
//   cursor(ctx, x, y, o)             鼠标箭头：o { click 0–1（按下的波纹）, hand（手形） }
//   progress(ctx, x, y, w, h, k, o)  进度条：k 0–1；o { color, label（true 显示百分比）, round }
//   toast(ctx, x, y, text, o)        通知弹出：o { appear 0–1, icon, color }
//   dialog(ctx, x, y, w, h, title, text, o)  弹窗：o { appear, ok（按钮字）, press }
//   search(ctx, x, y, w, u, query, o)  搜索框打字：o { t0, cps, hint }
//   table(ctx, x, y, cols, rows, o)  表格：cols 每列宽度数组，rows 二维数组（第一行是表头）；o { rowH, hl [行, 列]（高亮格）, appear }
//   lowerThird(ctx, u, o)            新闻字幕条（左下滑入）：o { title, sub, tag（如“科普”“快讯”）, color, t0 }
//   ticker(ctx, t, text, o)          底部滚动条：o { speed, color, label（左边色块里的字） }
//   hud(ctx, x, y, w, h, o)          HUD 角框和刻度：o { color, label, t }
//   tracks(ctx, x, y, w, h, u, o)    编曲软件音轨：o { tracks [{ name, color, clips [[起, 止], …] }], len（总拍数）, bpm }；带播放线
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, lerp, sm, ramp, back } = F;
  const C = () => F.col();
  const MONO = '"SF Mono","Menlo","JetBrains Mono","Noto Sans Mono CJK SC","Source Han Mono SC","PingFang SC",monospace';
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 2, stroke: o.stroke, alpha: o.alpha, style: o.style ?? 'flat' });
  const rr = (g, x, y, w, h, r) => K.shots.rr(g, x, y, w, h, r);
  const txt = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.font = `${o.weight || 600} ${o.size || 26}px ${o.font || c.bf || F.FONT}`; ctx.textAlign = o.align || 'left'; ctx.textBaseline = 'middle'; ctx.fillStyle = o.color || c.ink; ctx.fillText(s, x, y); const w = ctx.measureText(s).width; ctx.restore(); return w; };
  const pop = (ctx, x, y, k) => { const s = back(clamp(k * 1.2)); ctx.translate(x, y); ctx.scale(s, s); ctx.translate(-x, -y); ctx.globalAlpha *= clamp(k * 1.8); };
  function win(ctx, x, y, w, h, o = {}) {
    const c = C(), k = clamp(o.appear ?? 1), dark = o.dark ?? (o.kind === 'terminal'), kind = o.kind || 'mac'; if (k <= 0) return { x, y: y + 44, w, h: h - 44 };
    const body = dark ? '#16181D' : '#FFFFFF', bar = dark ? '#24272F' : '#ECECEF', bh = kind === 'browser' ? 76 : 44;
    ctx.save(); pop(ctx, x + w / 2, y + h / 2, k);
    ctx.save(); ctx.shadowColor = 'rgba(0,0,0,0.35)'; ctx.shadowBlur = 40; ctx.shadowOffsetY = 16; ctx.fillStyle = body; ctx.beginPath(); rr(ctx, x, y, w, h, 14); ctx.fill(); ctx.restore();
    ctx.save(); ctx.beginPath(); rr(ctx, x, y, w, h, 14); ctx.clip(); ctx.fillStyle = bar; ctx.fillRect(x, y, w, bh); ctx.fillStyle = rgba(dark ? '#FFFFFF' : '#000000', 0.08); ctx.fillRect(x, y + bh - 1, w, 1); ctx.restore();
    if (kind === 'win') { for (const [i, s] of [['—', 0], ['☐', 1], ['✕', 2]].map((v, j) => [j, v[0]])) txt(ctx, s, x + w - 40 - i * 52, y + 22, { size: 20, color: dark ? '#C8CCD4' : '#555A66', align: 'center' }); }
    else for (const [i, colr] of ['#FF5F57', '#FEBC2E', '#28C840'].entries()) { ctx.fillStyle = colr; ctx.beginPath(); ctx.arc(x + 24 + i * 22, y + 22, 7, 0, Math.PI * 2); ctx.fill(); }
    if (o.title) txt(ctx, o.title, x + w / 2, y + 22, { size: 20, color: dark ? '#C8CCD4' : '#555A66', align: 'center', weight: 600 });
    if (kind === 'browser') { ctx.fillStyle = dark ? '#16181D' : '#FFFFFF'; ctx.beginPath(); rr(ctx, x + 100, y + 44, w - 200, 26, 13); ctx.fill(); txt(ctx, '🔒 ' + (o.url || 'www.example.com'), x + 116, y + 57, { size: 17, color: dark ? '#9AA0AC' : '#6B7080' }); }
    ctx.restore();
    return { x: x + 16, y: y + bh + 12, w: w - 32, h: h - bh - 24 };
  }
  function terminal(ctx, x, y, w, h, u, lines, o = {}) {
    const r = win(ctx, x, y, w, h, { kind: 'terminal', title: o.title || 'Terminal', dark: true, appear: o.appear }), size = o.size || 26, lh = size * 1.5, cps = o.cps || 18, t0 = o.t0 ?? 0.4;
    let used = (u - t0) * cps, row = 0;
    ctx.save(); ctx.beginPath(); ctx.rect(r.x, r.y, r.w, r.h); ctx.clip();
    const maxRows = Math.floor(r.h / lh), shown = [];
    for (const ln of lines) { const isCmd = ln.startsWith('$ '), need = isCmd ? ln.length : 0; if (used <= 0 && shown.length) break; const n = isCmd ? Math.max(0, Math.min(ln.length, Math.floor(used))) : ln.length; shown.push({ s: ln.slice(0, n), cmd: isCmd, done: !isCmd || n >= ln.length }); used -= isCmd ? need + 6 : 3; if (isCmd && n < ln.length) break; }
    const off = Math.max(0, shown.length - maxRows);
    shown.slice(off).forEach((l, i) => { const yy = r.y + lh * (i + 0.5); if (l.cmd) { txt(ctx, '$', r.x, yy, { font: MONO, size, color: '#5AF78E' }); txt(ctx, l.s.slice(2), r.x + size * 1.1, yy, { font: MONO, size, color: '#F1F1F0' }); } else txt(ctx, l.s, r.x, yy, { font: MONO, size, color: '#9AEDFE' }); row = i; });
    if (Math.floor(u * 2) % 2 === 0 && shown.length) { const l = shown[shown.length - 1]; ctx.save(); ctx.font = `600 ${size}px ${MONO}`; const tw = ctx.measureText(l.cmd ? l.s.slice(2) : l.s).width + (l.cmd ? size * 1.1 : 0); ctx.restore(); ctx.fillStyle = '#F1F1F0'; ctx.fillRect(r.x + tw + 4, r.y + lh * (row + 0.5) - size * 0.5, size * 0.55, size); }
    ctx.restore();
  }
  const KW = /\b(def|return|if|else|elif|for|while|in|import|from|class|function|const|let|var|int|float|void|print|True|False|None|and|or|not|range|len|new|true|false|null|include)\b/;
  function colorize(line) { // 极简着色：注释、字符串、数字、关键字
    const out = []; let rest = line;
    const ci = rest.search(/(#|\/\/)/); let cm = ''; if (ci >= 0) { cm = rest.slice(ci); rest = rest.slice(0, ci); }
    for (const tk of rest.split(/(\s+|"[^"]*"|'[^']*'|[()[\]{}:,.=+\-*/<>])/).filter(s => s !== undefined && s !== '')) {
      out.push({ s: tk, c: /^["']/.test(tk) ? '#E6DB74' : /^\d/.test(tk) ? '#AE81FF' : KW.test(tk) && tk.match(KW)[0] === tk ? '#F92672' : /^[()[\]{}:,.=+\-*/<>]$/.test(tk) ? '#F8F8F2' : '#A6E22E' });
    }
    if (cm) out.push({ s: cm, c: '#75715E' });
    return out.map(p => (p.c === '#A6E22E' && !/\(/.test(p.s) ? { ...p, c: '#F8F8F2' } : p));
  }
  function code(ctx, x, y, w, h, u, src, o = {}) {
    const r = win(ctx, x, y, w, h, { kind: 'mac', title: o.title || 'main.py', dark: true, appear: o.appear }), size = o.size || 26, lh = size * 1.5, cps = o.cps || 30, t0 = o.t0 ?? 0.3;
    const lines = String(src).split('\n'); let budget = (u - t0) * cps;
    ctx.save(); ctx.beginPath(); ctx.rect(r.x - 16, r.y, r.w + 32, r.h); ctx.clip();
    lines.forEach((ln, i) => {
      const yy = r.y + lh * (i + 0.5); if (yy > r.y + r.h) return;
      if (o.hl === i + 1) { ctx.fillStyle = 'rgba(255,214,0,0.14)'; ctx.fillRect(r.x - 16, yy - lh / 2, r.w + 32, lh); ctx.fillStyle = '#FFD600'; ctx.fillRect(r.x - 16, yy - lh / 2, 5, lh); }
      txt(ctx, String(i + 1).padStart(2, ' '), r.x, yy, { font: MONO, size: size * 0.85, color: '#5C6370' });
      if (budget <= 0) return; const n = Math.min(ln.length, Math.floor(budget)); budget -= ln.length + 4;
      let px = r.x + size * 2.2; ctx.save(); ctx.font = `600 ${size}px ${MONO}`; ctx.textBaseline = 'middle';
      let left = n; for (const p of colorize(ln)) { if (left <= 0) break; const s = p.s.slice(0, left); left -= p.s.length; ctx.fillStyle = p.c; ctx.fillText(s, px, yy); px += ctx.measureText(s).width; }
      ctx.restore();
    });
    ctx.restore();
  }
  function phone(ctx, x, y, h = 760, o = {}) {
    const w = h * 0.49, dark = !!o.dark, x0 = x - w / 2, y0 = y - h / 2;
    ctx.save(); ctx.shadowColor = 'rgba(0,0,0,0.35)'; ctx.shadowBlur = 40; ctx.shadowOffsetY = 18; ctx.fillStyle = '#1B1C20'; ctx.beginPath(); rr(ctx, x0, y0, w, h, w * 0.16); ctx.fill(); ctx.restore();
    const sx = x0 + 14, sy = y0 + 14, sw = w - 28, sh = h - 28; ctx.save(); ctx.fillStyle = dark ? '#0F1013' : '#F6F6F8'; ctx.beginPath(); rr(ctx, sx, sy, sw, sh, w * 0.13); ctx.fill();
    ctx.fillStyle = '#1B1C20'; ctx.beginPath(); rr(ctx, x - w * 0.16, sy + 10, w * 0.32, 30, 15); ctx.fill();
    txt(ctx, o.time || '9:41', sx + 34, sy + 26, { size: 18, weight: 700, color: dark ? '#FFFFFF' : '#111111' }); ctx.restore();
    return { x: sx + 10, y: sy + 56, w: sw - 20, h: sh - 76 };
  }
  function chat(ctx, x, y, w, u, msgs, o = {}) {
    const c = C(), size = o.size || 26, pad = 18; let yy = y;
    if (o.name) { txt(ctx, o.name, x + w / 2, yy + 18, { size: size * 0.9, weight: 700, align: 'center', color: c.ink }); yy += 54; }
    const shown = msgs.filter(m => u >= (m.at ?? 0));
    for (const m of shown) {
      const k = clamp((u - (m.at ?? 0)) / 0.35), lines = K.shots.wrap(m.text, Math.max(6, Math.floor((w * 0.62) / size))), bw = Math.min(w * 0.7, Math.max(...lines.map(l => l.join('').length)) * size + pad * 2), bh = lines.length * size * 1.35 + pad * 1.4;
      const bx = m.me ? x + w - bw - 56 : x + 56, colr = m.me ? '#95EC69' : '#FFFFFF';   // 聊天气泡用手机里的颜色，不跟风格卡走（深色卡的 chip 是深色，字会看不清）
      ctx.save(); pop(ctx, m.me ? bx + bw : bx, yy + bh / 2, k);
      P(ctx, g => { rr(g, bx, yy, bw, bh, 16); }, colr, { stroke: rgba('#000000', 0.08) });
      ctx.fillStyle = m.me ? (c.c1 || '#5B9BD5') : (c.c2 || '#F08A3E'); ctx.beginPath(); ctx.arc(m.me ? x + w - 26 : x + 26, yy + 24, 22, 0, Math.PI * 2); ctx.fill();
      txt(ctx, (m.who || (m.me ? '我' : '他')).slice(0, 1), m.me ? x + w - 26 : x + 26, yy + 24, { size: 20, weight: 800, align: 'center', color: '#FFFFFF' });
      lines.forEach((l, i) => txt(ctx, l.join('').replace(/【|】/g, ''), bx + pad, yy + pad * 0.7 + size * 0.68 + i * size * 1.35, { size, weight: 500, color: '#1A1A1A' }));
      ctx.restore(); yy += bh + 20;
    }
    const next = msgs.find(m => u < (m.at ?? 0) && (m.at ?? 0) - u < 1.2);
    if (next) { const bx = next.me ? x + w - 130 : x + 56; P(ctx, g => rr(g, bx, yy, 74, 44, 22), next.me ? '#95EC69' : '#FFFFFF', { stroke: rgba('#000000', 0.08) }); for (let i = 0; i < 3; i++) { ctx.fillStyle = rgba('#000000', 0.25 + 0.5 * (0.5 + 0.5 * Math.sin(u * 8 - i))); ctx.beginPath(); ctx.arc(bx + 20 + i * 17, yy + 22, 5, 0, Math.PI * 2); ctx.fill(); } }
    return yy;
  }
  function button(ctx, x, y, w, h, text, o = {}) {
    const c = C(), pr = clamp(o.press || 0), colr = o.color || c.gold, s = 1 - 0.06 * Math.sin(pr * Math.PI);
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.translate(-x, -y); if (o.glow) { ctx.shadowColor = colr; ctx.shadowBlur = 24; }
    ctx.fillStyle = colr; ctx.beginPath(); rr(ctx, x - w / 2, y - h / 2, w, h, h / 2); ctx.fill(); ctx.shadowBlur = 0;
    txt(ctx, text, x, y, { size: h * 0.42, weight: 800, align: 'center', color: '#FFFFFF' }); ctx.restore();
  }
  function cursor(ctx, x, y, o = {}) {
    const k = clamp(o.click || 0); if (k > 0 && k < 1) { ctx.save(); ctx.strokeStyle = rgba(C().gold, 1 - k); ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(x, y, 10 + 40 * k, 0, Math.PI * 2); ctx.stroke(); ctx.restore(); }
    ctx.save(); ctx.translate(x, y); ctx.scale(1.6, 1.6); ctx.fillStyle = '#FFFFFF'; ctx.strokeStyle = '#111111'; ctx.lineWidth = 1.6; ctx.lineJoin = 'round'; ctx.beginPath();
    if (o.hand) { ctx.moveTo(0, 0); ctx.lineTo(4, 0); ctx.lineTo(4, 10); ctx.lineTo(14, 10); ctx.lineTo(14, 26); ctx.lineTo(0, 26); ctx.closePath(); }
    else { ctx.moveTo(0, 0); ctx.lineTo(0, 22); ctx.lineTo(6, 17); ctx.lineTo(10, 26); ctx.lineTo(14, 24); ctx.lineTo(10, 16); ctx.lineTo(17, 16); ctx.closePath(); }
    ctx.fill(); ctx.stroke(); ctx.restore();
  }
  function progress(ctx, x, y, w, h, k, o = {}) {
    const c = C(), kk = clamp(k), colr = o.color || c.gold, r = o.round === false ? 4 : h / 2;
    P(ctx, g => rr(g, x, y, w, h, r), rgba(c.ink, 0.12), { stroke: null });
    if (kk > 0) P(ctx, g => rr(g, x, y, Math.max(h, w * kk), h, r), colr, { stroke: null });
    if (o.label) txt(ctx, o.label === true ? `${Math.round(kk * 100)}%` : o.label, x + w + 20, y + h / 2, { size: Math.max(20, h * 0.9), weight: 800, color: c.ink, font: c.nf });
  }
  function toast(ctx, x, y, text, o = {}) {
    const c = C(), k = clamp(o.appear ?? 1); if (k <= 0) return; ctx.save(); ctx.globalAlpha *= sm(k); ctx.translate(0, (1 - sm(k)) * -40);
    ctx.font = `700 28px ${c.bf || F.FONT}`; const w = ctx.measureText(text).width + (o.icon ? 110 : 60);
    P(ctx, g => rr(g, x - w / 2, y - 36, w, 72, 20), c.chip || '#FFFFFF', { stroke: rgba(c.ink, 0.12) });
    if (o.icon && K.icons) K.icons.icon(ctx, o.icon, x - w / 2 + 44, y, 44);
    txt(ctx, text, x - w / 2 + (o.icon ? 80 : 30), y, { size: 28, weight: 700, color: c.ink }); ctx.restore();
  }
  function dialog(ctx, x, y, w, h, title, text, o = {}) {
    const c = C(), k = clamp(o.appear ?? 1); if (k <= 0) return;
    ctx.save(); pop(ctx, x, y, k);
    P(ctx, g => rr(g, x - w / 2, y - h / 2, w, h, 22), c.chip || '#FFFFFF', { stroke: rgba(c.ink, 0.15) });
    txt(ctx, title, x, y - h / 2 + 52, { size: 34, weight: 800, align: 'center', color: c.ink });
    K.shots.block(ctx, text, x, y - 6, { max: Math.floor((w - 80) / 30), size: 30, weight: 500, color: c.dim, font: c.bf });
    button(ctx, x, y + h / 2 - 56, Math.min(240, w * 0.5), 64, o.ok || '知道了', { press: o.press });
    ctx.restore();
  }
  function search(ctx, x, y, w, u, query, o = {}) {
    const c = C(), n = Math.max(0, Math.floor((u - (o.t0 ?? 0.3)) * (o.cps || 8))), s = query.slice(0, n);
    P(ctx, g => rr(g, x, y - 34, w, 68, 34), c.chip || '#FFFFFF', { stroke: rgba(c.ink, 0.2), lw: 2 });
    if (K.icons) K.icons.icon(ctx, 'search', x + 40, y, 40);
    const tw = txt(ctx, s || (o.hint || ''), x + 76, y, { size: 30, weight: 500, color: s ? c.ink : c.dim });
    if (Math.floor(u * 2) % 2 === 0) { ctx.fillStyle = c.ink; ctx.fillRect(x + 80 + (s ? tw : 0), y - 18, 3, 36); }
  }
  function table(ctx, x, y, cols, rows, o = {}) {
    const c = C(), rh = o.rowH || 64, W = cols.reduce((a, b) => a + b, 0), k = clamp(o.appear ?? 1);
    rows.forEach((row, i) => { const ki = clamp(k * rows.length - i); if (ki <= 0) return; let xx = x; ctx.save(); ctx.globalAlpha *= ki;
      P(ctx, g => g.rect(x, y + i * rh, W, rh), i === 0 ? mix(c.gold, c.chip || '#FFFFFF', 0.75) : i % 2 ? (c.chip || '#FFFFFF') : mix(c.chip || '#FFFFFF', c.ink, 0.04), { stroke: rgba(c.ink, 0.15), lw: 1 });
      row.forEach((cell, j) => { const hl = o.hl && o.hl[0] === i && o.hl[1] === j; if (hl) P(ctx, g => g.rect(xx + 2, y + i * rh + 2, cols[j] - 4, rh - 4), rgba(c.gold, 0.35), { stroke: c.gold, lw: 3 }); txt(ctx, String(cell), xx + cols[j] / 2, y + i * rh + rh / 2, { size: Math.min(30, rh * 0.45), weight: i === 0 ? 800 : 600, align: 'center', color: c.ink, font: /^[\d.%-]+$/.test(String(cell)) ? c.nf : c.bf }); xx += cols[j]; });
      ctx.restore(); });
  }
  function lowerThird(ctx, u, o = {}) {
    const c = C(), H = F.H, k = sm(ramp(u, o.t0 ?? 0.2, (o.t0 ?? 0.2) + 0.5)), x = 120 - (1 - k) * 700, y = H - 300, colr = o.color || '#FFD400';
    ctx.save(); ctx.globalAlpha *= k;
    ctx.font = `800 46px ${c.bf || F.FONT}`; const w1 = ctx.measureText(o.title || '').width + 60;
    if (o.tag) { ctx.fillStyle = colr; ctx.fillRect(x, y - 52, 140, 52); txt(ctx, o.tag, x + 70, y - 26, { size: 30, weight: 900, align: 'center', color: '#111111' }); }
    ctx.fillStyle = 'rgba(12,16,24,0.88)'; ctx.fillRect(x, y, Math.max(w1, 420), 84); ctx.fillStyle = colr; ctx.fillRect(x, y, 10, 84);
    txt(ctx, o.title || '', x + 34, y + 42, { size: 46, weight: 800, color: '#FFFFFF' });
    if (o.sub) { ctx.fillStyle = 'rgba(255,255,255,0.92)'; ctx.font = `600 30px ${c.bf || F.FONT}`; const w2 = ctx.measureText(o.sub).width + 60; ctx.fillRect(x, y + 84, w2, 52); txt(ctx, o.sub, x + 30, y + 110, { size: 30, weight: 600, color: '#1A1A1A' }); }
    ctx.restore();
  }
  function ticker(ctx, t, text, o = {}) {
    const c = C(), W = F.W, H = F.H, y = o.y ?? H - 60, h = 52, colr = o.color || '#C8102E';
    ctx.save(); ctx.fillStyle = 'rgba(10,12,18,0.92)'; ctx.fillRect(0, y, W, h);
    ctx.font = `700 28px ${c.bf || F.FONT}`; const tw = ctx.measureText(text).width + 120, off = (t * (o.speed || 160)) % tw;
    ctx.beginPath(); ctx.rect(200, y, W - 200, h); ctx.clip(); for (let x = 200 - off; x < W; x += tw) txt(ctx, text, x, y + h / 2, { size: 28, weight: 700, color: '#FFFFFF' });
    ctx.restore(); ctx.save(); ctx.fillStyle = colr; ctx.fillRect(0, y, 200, h); txt(ctx, o.label || '快讯', 100, y + h / 2, { size: 28, weight: 900, align: 'center', color: '#FFFFFF' }); ctx.restore();
  }
  function hud(ctx, x, y, w, h, o = {}) {
    const c = C(), colr = o.color || c.line || c.c1 || '#3FD0FF', L = Math.min(60, w * 0.15), t = o.t || 0;
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 3; ctx.shadowColor = colr; ctx.shadowBlur = 10; ctx.lineCap = 'round';
    for (const [px, py, dx, dy] of [[x, y, 1, 1], [x + w, y, -1, 1], [x, y + h, 1, -1], [x + w, y + h, -1, -1]]) { ctx.beginPath(); ctx.moveTo(px, py + dy * L); ctx.lineTo(px, py); ctx.lineTo(px + dx * L, py); ctx.stroke(); }
    ctx.lineWidth = 1.5; ctx.globalAlpha *= 0.6; for (let i = 0; i <= 10; i++) { const yy = y + h * i / 10; ctx.beginPath(); ctx.moveTo(x + w + 14, yy); ctx.lineTo(x + w + (i % 5 ? 22 : 32), yy); ctx.stroke(); }
    ctx.restore();
    if (o.label) txt(ctx, o.label, x + 6, y - 22, { size: 22, weight: 700, color: colr, font: MONO });
    const sy = y + ((t * 0.35) % 1) * h; ctx.save(); const g = ctx.createLinearGradient(0, sy - 30, 0, sy + 30); g.addColorStop(0, rgba(colr, 0)); g.addColorStop(0.5, rgba(colr, 0.12)); g.addColorStop(1, rgba(colr, 0)); ctx.fillStyle = g; ctx.fillRect(x, sy - 30, w, 60); ctx.restore();
  }
  function tracks(ctx, x, y, w, h, u, o = {}) {
    const c = C(), tr = o.tracks || [], n = tr.length || 1, th = h / n, len = o.len || 16, bpm = o.bpm || F.TL.bpm || 100, head = (u * bpm / 60) % len;
    ctx.save(); ctx.fillStyle = '#1E1F24'; ctx.fillRect(x, y, w, h);
    tr.forEach((t, i) => { const yy = y + i * th; ctx.fillStyle = i % 2 ? '#24262C' : '#202227'; ctx.fillRect(x, yy, w, th); txt(ctx, t.name || '', x + 16, yy + th / 2, { size: 22, weight: 700, color: '#C8CCD4' });
      for (const [a, b] of t.clips || []) { const xa = x + 150 + (w - 150) * a / len, xb = x + 150 + (w - 150) * b / len, on = head >= a && head < b; ctx.fillStyle = on ? t.color || c.gold : rgba(t.color || c.gold, 0.6); ctx.beginPath(); rr(ctx, xa + 2, yy + 8, xb - xa - 4, th - 16, 6); ctx.fill(); } });
    for (let i = 0; i <= len; i++) { const xx = x + 150 + (w - 150) * i / len; ctx.strokeStyle = rgba('#FFFFFF', i % 4 ? 0.06 : 0.18); ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(xx, y); ctx.lineTo(xx, y + h); ctx.stroke(); }
    const hx = x + 150 + (w - 150) * head / len; ctx.strokeStyle = '#F05A28'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(hx, y - 6); ctx.lineTo(hx, y + h + 6); ctx.stroke(); ctx.restore();
  }
  K.ui = { win, terminal, code, phone, chat, button, cursor, progress, toast, dialog, search, table, lowerThird, ticker, hud, tracks, MONO };
})();
