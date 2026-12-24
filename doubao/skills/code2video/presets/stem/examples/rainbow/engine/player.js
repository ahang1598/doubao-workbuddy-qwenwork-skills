// 剧本播放器：读 story.data.js 里的 STORY（tools/story.mjs 把 story.json 编译成它），按固定版式逐帧作画。
// 片子作者不改这个文件：要的画面写进 story.json；版式表达不了的画面写在片子目录的 custom.js 里（见 references/story-format.md）。
// 画面只由时间 t 决定；每幕的画面放在“舞台”里：上方留给一行公式（tex），一侧留给卡片（card），下方留给字幕。
'use strict';
(() => {
  const ST = window.STORY;
  if (!ST) throw new Error('没有 STORY：先运行 make.mjs <片子目录> check 生成 story.data.js');
  const SC = ST.scenes, XF = 0.35;                               // XF：换场时淡出、淡入各用的秒数
  // 换场：前一幕先淡出，后一幕再淡入（不交叉叠化：数理片画面中间常是大段公式、大字，叠在一起会糊）
  const sceneA = (s, t) => env(t, s.t0 - 0.02, s.t1 + 0.02, XF, XF);
  const DIM = t => SC.reduce((m, s) => (s.dim ? Math.max(m, sceneA(s, t) * s.dim) : m), 0);
  const IMG = {};
  for (const [id, im] of Object.entries(ST.images || {})) IMG[id] = loadImage(im.file, { ai: im.ai });
  const HALO = LIGHT_THEME ? COL.bg : 'rgba(6,10,24,0.85)';   // 浅色主题的描边用本主题的底色（原来是固定的宣纸色，米色纸本上的红字对比度只有 4.40）
  const STAGE = { x0: LAYOUT.safe.x0 + 40, x1: LAYOUT.safe.x1 - 40, y0: LAYOUT.safe.y0 + 40, y1: LAYOUT.subY - 120 };
  const CARD_W = { quote: c => Math.max(c.cols.length * 70 + 90, [...(c.src || '')].length * 28 + 60), portrait: () => 470, picture: () => 470,
    info: c => Math.max(...[c.title || '', ...(c.lines || [])].map(s => [...s].length)) * 32 + 90 };
  // 这一幕的舞台：去掉上方公式那一条、卡片那一侧
  function stageOf(s) {
    const b = { ...STAGE };
    if (s.tex && s.tex.pos !== 'bottom') { const F = texLayout(s.tex.src, 56); b.y0 += F.h + F.d + 50; }
    if (s.tex && s.tex.pos === 'bottom') { const F = texLayout(s.tex.src, 56); b.y1 -= F.h + F.d + 40; }
    if (s.card && s.card.side !== 'center') { const w = CARD_W[s.card.type](s.card) + 60; if (s.card.side === 'left') b.x0 += w; else b.x1 -= w; }
    if (s.guess && s.type === 'hook') b.y1 = Math.max(b.y0 + 300, b.y1);
    if (s.assume) b.y0 += 26;   // 左上角那一行“前提：…”
    return b;
  }

  /* ───────── 卡片 ───────── */
  function cardBox(card, w, h) {
    const x = card.side === 'left' ? LAYOUT.safe.x0 + 40 : LAYOUT.safe.x1 - 40 - w;
    const y = clamp((STAGE.y0 + STAGE.y1) / 2 - h / 2, STAGE.y0, LAYOUT.subY - 120 - h);
    return [x, y];
  }
  function drawCard(card, t, A) {
    const a = A * env(t, card.t, card.until ?? 1e9, 0.6, 0.6);
    if (a <= 0.003) return;
    if (card.side === 'center' && card.type === 'info') { // 放在画面正中的信息卡：字大一号
      const lines = card.lines || [], fs = 44, w = Math.max(...[card.title || '', ...lines].map(x => advance(x, { size: fs }))) + 140, h = 130 + lines.length * 70;
      const x = W / 2 - w / 2, y = (STAGE.y0 + STAGE.y1) / 2 - h / 2;
      panel(x, y, w, h, a);
      if (card.title) txt(card.title, x + 70, y + 80, { size: 50, fam: FONT.serif, wt: 700, color: COL.gold, a, role: 'label', bg: PANEL_BG });
      lines.forEach((ln, i) => txt(ln, x + 70, y + 160 + i * 70, { size: fs, color: COL.ink, a: a * sm(ramp(t, card.t + 0.3 + i * 0.3, card.t + 0.8 + i * 0.3)), role: 'label', bg: PANEL_BG }));
      return;
    }
    if (card.type === 'quote') {
      const n = Math.max(...card.cols.map(s => [...s].length)), size = n > 8 ? 40 : 46;
      const w = Math.max(card.cols.length * (size + 22) + 90, advance(card.src || '', { size: 28 }) + 60), h = n * (size + 8) + 190, [x, y] = cardBox(card, w, h);
      quoteCard(card.cols, x, y, a, card.src, card.seal || '原文', { size });
    } else if (card.type === 'portrait' || card.type === 'picture') {
      const im = IMG[card.image], ar = im.naturalWidth ? im.naturalWidth / im.naturalHeight : 0.75;
      let h = 500, w = h * ar;
      if (w > 420) { w = 420; h = w / ar; }
      const [x, y] = cardBox(card, w + 32, h + 32 + (card.cap2 ? 112 : card.cap ? 74 : 0));
      framedImage(im, x + 16, y + 16, w, h, a, { cap: card.cap, cap2: card.cap2, ...(card.aiTag ? { aiTag: card.aiTag } : {}) });
    } else if (card.type === 'info') {
      const lines = card.lines || [], w = CARD_W.info(card), h = 96 + lines.length * 48, [x, y] = cardBox(card, w, h);
      panel(x, y, w, h, a);
      if (card.title) txt(card.title, x + 40, y + 60, { size: 36, fam: FONT.serif, wt: 700, color: COL.gold, a, role: 'label', bg: PANEL_BG });
      lines.forEach((s, i) => txt(s, x + 40, y + 110 + i * 48, { size: 30, color: COL.ink, a: a * sm(ramp(t, card.t + 0.3 + i * 0.25, card.t + 0.8 + i * 0.25)), role: 'label', bg: PANEL_BG }));
    }
  }

  /* ───────── 各类幕 ───────── */
  function dimLayer(a) { if (a <= 0.003) return; ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = LIGHT_THEME ? 'rgba(231,220,195,0.82)' : 'rgba(6,8,18,0.72)'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
  function drawImageBg(s, t, A) {
    const im = IMG[s.image], kb = s.kb || { from: { zoom: 1.04 }, to: { zoom: 1.13 } };
    drawCover(im, A, kenBurns(t, s.t0 - XF, s.t1 + XF, kb.from, kb.to));
    scrim(A * 0.9, 0.45, 0.62);
    const meta = ST.images[s.image];
    if (meta && (meta.cap || meta.cap2)) {
      const ca = A * env(t, s.t0 + 0.4, s.t1, 0.6, 0.5), text = [meta.cap, meta.cap2].filter(Boolean).join(' · ');
      const f = { size: 28 }, w = advance(text, f) + 32, x = LAYOUT.safe.x1 - w, y = LAYOUT.subY - 230;
      const bg = plate(x, y, w, 46, ca, { r: 8 });
      txt(text, x + 16, y + 33, { ...f, color: '#F4F1EA', a: ca, role: 'label', bg });
    }
  }
  function drawTitle(s, t, A) {
    if (s.image) drawImageBg(s, t, A);
    const drop = ST.drop, u = ramp(t, drop, drop + 0.9), fl = t >= drop ? Math.exp(-(t - drop) * 2.2) : 0;
    if (!LIGHT_THEME) glow(W / 2, H * 0.46, Math.max(W, H), 0.32 * fl);
    const size = [...ST.title].length > 6 ? 120 : 150;
    txt(ST.title, W / 2, H * 0.47, { size, fam: FONT.serif, wt: 700, grad: !LIGHT_THEME, color: COL.ink, halo: s.image ? HALO : undefined, haloW: 10, glow: LIGHT_THEME ? 0 : 22, align: 'center', ls: 20,
      a: A * eo(u), scale: lerp(1.08, 1, eoExpo(u)), role: 'title' });
    if (ST.subtitle) txt(ST.subtitle, W / 2, H * 0.47 + 100, { size: 38, fam: FONT.serif, color: COL.dim, align: 'center', ls: 4, a: A * sm(ramp(t, drop + 1.0, drop + 1.8)), role: 'title' });
  }
  function drawCompare(s, t, A) {
    const C = s.compare, rows = C.rows, colW = [220, 600, 600], w = colW.reduce((p, q) => p + q, 0) + 80, rh = 118, h = 150 + rows.length * rh;
    const x = W / 2 - w / 2, y = Math.max(110, (LAYOUT.subY - 110) / 2 - h / 2);
    panel(x, y, w, h, A);
    const cx = [x + 40, x + 40 + colW[0], x + 40 + colW[0] + colW[1]];
    txt(C.left, cx[1] + 20, y + 82, { size: 46, fam: FONT.serif, wt: 700, color: COL.dim, a: A, role: 'label', bg: PANEL_BG });
    txt(C.right, cx[2] + 20, y + 82, { size: 46, fam: FONT.serif, wt: 700, color: COL.gold, a: A, role: 'label', bg: PANEL_BG });
    line(x + 30, y + 116, x + w - 30, y + 116, COL.dim, A * 0.5, 1.5);
    rows.forEach((r, i) => {
      const ra = A * sm(ramp(t, r.t, r.t + 0.6)), yy = y + 116 + rh * i + 76;
      if (ra <= 0.003) return;
      if (r.label) txt(r.label, cx[0], yy, { size: 34, color: COL.dim, a: ra, role: 'label', bg: PANEL_BG });
      txt(r.l, cx[1] + 20, yy, { size: 42, fam: FONT.serif, color: COL.ink, a: ra * 0.85, role: 'label', bg: PANEL_BG });
      txt(r.r, cx[2] + 20, yy, { size: 42, fam: FONT.serif, wt: 700, color: COL.ink, a: ra, role: 'label', bg: PANEL_BG });
    });
  }
  function drawStat(s, t, A, box) {
    const st = s.stat, a = A * env(t, st.t, 1e9, 0.6, 0.6);
    if (a <= 0.003) return;
    const raw = String(st.value), pure = /^[\d,]+$/.test(raw), num = Number(raw.replace(/,/g, '')), u = eo(ramp(t, st.t, st.t + 1.2));
    const n = Math.round(num * u), shown = pure ? (raw.includes(',') ? String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',') : String(n)) : raw;   // 纯整数从 0 数上去，带小数、百分号的直接写
    const big = { size: 150, fam: FONT.didot }, wv = advance(raw, big), wu = st.unit ? advance(st.unit, { size: 56, fam: FONT.serif, wt: 700 }) + 16 : 0;
    const cx = st.side === 'left' ? box.x0 + 300 : st.side === 'right' ? box.x1 - 300 : (box.x0 + box.x1) / 2, cy = (box.y0 + box.y1) / 2 + 30;
    txt(shown, cx - (wv + wu) / 2, cy, { ...big, color: COL.gold, glow: LIGHT_THEME ? 0 : 18, a, role: 'label' });
    if (st.unit) txt(st.unit, cx - (wv + wu) / 2 + wv + 16, cy, { size: 56, fam: FONT.serif, wt: 700, color: COL.ink, a, role: 'label' });
    if (st.label) txt(st.label, cx, cy + 90, { size: 36, color: COL.dim, align: 'center', a: a * sm(ramp(t, st.t + 0.8, st.t + 1.4)), role: 'label' });
    if (st.source) txt(`数据：${st.source}`, cx, cy + (st.label ? 150 : 100), { size: 28, color: COL.dim, align: 'center', a: a * sm(ramp(t, st.t + 0.8, st.t + 1.4)), role: 'label' });
  }
  // 推导、演示的幕：左上角一直挂着这片的前提（一年按 365 天、生日均匀分布……），观众看推导时知道是在什么假设下算的
  function drawAssume(t, A, on3d) {   // on3d：3D 幕的天空偏暗，浅色主题也用浅色字加深色描边
    const x = LAYOUT.safe.x0 + 8, y = LAYOUT.safe.y0 + 32, f = { size: 28, fam: FONT.sans, wt: 600 };
    const d3 = on3d ? { halo: 'rgba(6,10,24,0.8)', haloW: 6 } : {};
    txt('前提', x, y, { ...f, color: on3d && LIGHT_THEME ? '#E2BE6A' : COL.gold, a: A, role: 'assume', ...d3 });
    txt(ST.assume.join(' · '), x + advance('前提', f) + 18, y, { size: 28, fam: FONT.sans, color: on3d && LIGHT_THEME ? '#CFCBC0' : COL.dim, a: A, role: 'assume', ...d3 });
  }
  function drawEnd(s, t, A) {
    let y = 230;
    if (s.end.ask) { txt(s.end.ask, W / 2, y, { size: 52, fam: FONT.serif, wt: 700, color: COL.gold, align: 'center', a: A * sm(ramp(t, s.t0 + 0.3, s.t0 + 1.0)), role: 'end' }); y += 120; }
    txt('参考', W / 2, y, { size: 40, fam: FONT.serif, wt: 700, color: COL.ink, align: 'center', ls: 8, a: A, role: 'end' }); y += 66;
    for (const r of [...(s.end.refs || []), ...(s.end.credits || [])]) { txt(r, W / 2, y, { size: 30, color: COL.ink, align: 'center', a: A * 0.95, role: 'end' }); y += 48; }
    txt(s.end.note || '画面由代码生成；数值由算式算出，模拟用固定的随机种子，可以复现', W / 2, y + 20, { size: 28, color: COL.dim, align: 'center', a: A, role: 'end' });
  }
  const API = { ST, sceneA, stageOf, IMG };
  window.FILM = API;
  function drawScene(s, t, A) {
    const box = stageOf(s);
    if (s.bg === 'image' && s.type !== 'title') drawImageBg(s, t, A);
    if (s.three) vizThree(s.three, t, A, s);   // 3D 镜头铺满全屏，其余画面、标注都叠在它上面
    if (s.type === 'title') drawTitle(s, t, A);
    if (s.tex) {
      const F = texLayout(s.tex.src, 56), y = s.tex.pos === 'bottom' ? box.y1 + 40 + F.h : STAGE.y0 + F.h + 10;
      texDraw(F, (STAGE.x0 + STAGE.x1) / 2, y, { a: A * sm(ramp(t, s.tex.t, s.tex.t + 0.5)) * (s.tex.until ? 1 - sm(ramp(t, s.tex.until - 0.5, s.tex.until)) : 1), align: 'center', reveal: sm(ramp(t, s.tex.t, s.tex.t + 0.8)) });
    }
    if (s.geo && s.formula) { // 左图右式：图占左边六成，推导在右边
      const mid = box.x0 + (box.x1 - box.x0) * 0.58;
      vizGeo(s.geo, t, A, { ...box, x1: mid });
      vizFormula(s.formula, t, A, { ...box, x0: mid + 20 });
    } else if (s.geo) vizGeo(s.geo, t, A, box);
    else if (s.formula) vizFormula(s.formula, t, A, box);
    if (s.plot) vizPlot(s.plot, t, A, box);
    if (s.bins) vizBins(s.bins, t, A, box);
    if (s.pairs) vizPairs(s.pairs, t, A, box);
    if (s.sim) vizSim(s.sim, t, A, box);
    if (s.bars) vizBars(s.bars, t, A, box);
    if (s.ladder) vizLadder(s.ladder, t, A, box);
    let gbox = box;
    if (s.crowd) { const yb = vizCrowd(s.crowd, t, A, box); if (s.guess) gbox = { ...box, y0: yb + 30 }; }
    if (s.guess) vizGuess(s.guess, t, A, gbox);
    if (s.big) vizBig(s.big, t, A, box);
    if (s.card) drawCard(s.card, t, A);
    if (s.compare) drawCompare(s, t, A);
    if (s.stat) drawStat(s, t, A, box);
    if (s.quote) {
      const q = s.quote, n = Math.max(...q.cols.map(x => [...x].length)), size = n > 8 ? 46 : 54, gap = size + 24;
      const w = Math.max(q.cols.length * gap + 90, advance(q.src || '', { size: 28 }) + 60), h = n * (size + 8) + 190;
      quoteCard(q.cols, W / 2 - w / 2, Math.max(60, (LAYOUT.subY - 120) / 2 - h / 2), A, q.src, q.seal || '原文', { size });
    }
    if (s.end) drawEnd(s, t, A);
    if (s.custom) {
      shape('viz', box.x0, box.y0, box.x1 - box.x0, box.y1 - box.y0, 0, A);   // 自定义画面算“有画面”
      const f = (window.CUSTOM || {})[s.custom];
      if (!f) throw new Error(`第 ${s.i + 1} 幕要的自定义画面 ${s.custom} 在 custom.js 里没有定义`);
      f(t, s, A, box, API);
    }
  }

  /* ───────── 字幕：图片幕下垫暗底 ───────── */
  function drawLines(t) {
    const L = LAYOUT, size = L.subSize;
    for (const sb of TL.subs) {
      const a = env(t, sb.a, sb.b, 0.3, 0.3);
      if (!a) continue;
      const rise = (1 - sm(ramp(t, sb.a, sb.a + 0.3))) * 8, onPlate = !!sb.plate;
      let bg;
      if (onPlate) {
        const top = L.subY - size * 1.6, bot = sb.en ? L.enY + 40 : L.subY + size * 0.9, g = ctx.createLinearGradient(0, top, 0, bot);
        g.addColorStop(0, 'rgba(8,8,12,0)'); g.addColorStop(0.3, 'rgba(8,8,12,0.62)'); g.addColorStop(0.7, 'rgba(8,8,12,0.62)'); g.addColorStop(1, 'rgba(8,8,12,0)');
        ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = g; ctx.fillRect(0, top, W, bot - top); ctx.restore();
        bg = '#2a2a30';
      }
      const light = onPlate && LIGHT_THEME, fg = light ? '#F4F1EA' : COL.ink, hl = light ? mixHex(COL.gold, '#FFFFFF', 0.45) : COL.gold;
      richLine(sb.zh, sb.hl, L.subX, L.subY + rise, { size, fam: FONT.sans, wt: 500, color: fg, a, ...(hl !== COL.gold ? { hlColor: hl } : {}), ...(bg ? { bg } : {}) });
      if (sb.en && TL.subStyle?.en !== false) txt(sb.en, L.subX, L.enY + rise, { size: L.enSize, fam: FONT.latin, wt: 500, color: light ? '#CFCBC2' : COL.dim, align: 'center', a: a * 0.95, role: 'sub', group: 'sub', ...(bg ? { bg } : {}) });
    }
  }

  /* ───────── 一帧 ───────── */
  function render(t) {
    beginFrame();
    dimLayer(DIM(t));
    const dOn = driftOn(t);   // 推导、演示的画面缓慢推拉；左上角“前提”和字幕不动
    for (const s of SC) { const A = sceneA(s, t); if (A > 0.003) drawScene(s, t, A); }
    driftOff(dOn);
    for (const s of SC) { const A = sceneA(s, t); if (A > 0.003 && s.assume) drawAssume(t, A, !!s.three); }
    drawLines(t);
    finishFrame(t);
  }
  exposeFilm(render, { facts: ST.facts || [], sources: ST.sources || [] });
})();
