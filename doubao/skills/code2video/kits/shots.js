// 积木：整屏字卡镜头（film.json 里 shot: "card" 的幕由运行时直接调它，不用写代码；普通脚本，挂在 window.KIT.shots）。
// 都是“给定这一幕里的秒数 u 画一次”的纯函数。颜色跟地图、推导两套引擎同一组主题（paper 米色纸本 / ink 宣纸水墨 / gold 暗金）。
//   title    片名：title、subtitle、kicker（片名上方一行小字）
//   question 提问：text（问题）、tag（默认“想一想”）、hint（下面一行小字）
//   points   要点：title、items（2–5 条，按 at 依次出现，不写 at 就均匀排开）
//   summary  小结：同 points，每条前面打勾
//   quote    引文：text、source（出处）、note（白话一行）
//   stat     大数字：value（如“3.71 亿辆”）、label、source
//   ask      留题：text、tag（默认“课后想一想”）、chips（几个小提示）
//   end      片尾：refs（参考，≤6 条）、notes（如“画面为示意动画”）、thanks
//   words    大字逐个蹦出：words（一串词）、beat（每个词隔几秒，默认 0.5；全片写了 bpm 就卡在拍点上）、sub（下面一行小字）、gap（词间距，字号的倍数，默认 0.6；连成一句话的写 0.1）
//   count    倒计时：from（默认 5）、to（默认 1）、beat（每个数几秒，默认 1）、label（上面一行小字）、then（数完蹦出的话）
//   reveal   粒子聚成片名：title、subtitle、kicker（要 fx 积木，film.mjs 自动带上）
//   steps    步骤导航：title、items（2–6 步，可写 { "text", "at" }），一步步点亮，当前步高亮；layout 'h' 横排 / 'v' 竖排（默认按字数选）
//   vocab    词卡：word、phonetic、pos（词性）、meaning、example、root（词里高亮的词根或部首）、family（词族）
//   timeline 时间轴：title、events [{ year, label }]、eras [{ from, to, label }]（要 timeline 积木，自动带上）
//   poem     全诗：title、author、verses（诗句数组）或 text（\n 分行）、layout 'v' 竖排 / 'h' 横排（超过 8 句分两栏）、seal（印章字，可不写）
//   chart    图表：kind 'bar'/'hbar'/'line'/'pie'/'people'、data [{ label, value }]、title、unit、source、hl（要 chart 积木，自动带上）
//   compare  对比：title、left { title, items }、right { title, items }、vs
//   problem  原题卡：src（出处）、stem（题干）、options、figure（题图）、hl [{ w, line }]（读到哪划到哪）、strike [{ i, line, why }]（逐项排除）、answer { i, line }、known、ask（讲题体裁见 forms/solve.md）
//   column   竖式：op（+ - × ÷）、a、b、title、stepLine（每一步对第几句旁白）（要 column 积木，自动带上）
//   segments 线段图：title、rows [{ label, parts [{ v, text, hl, split, take, line }], total }]、note（要 segment 积木，自动带上）
//   quiz     测验：q（题目）、options（2–4 个选项）、answer（正确项：0 起的下标或 'A'/'B'；判断题写 true/false；填空题 q 里用 ___ 表示空、answer 写答案）、at（揭晓的秒数，默认这一幕最后 2.5 秒）、explain（揭晓后一行解析）、pick（演示“选错了”时观众选的项）（要 quiz 积木，自动带上）
// 写了风格卡（film.json 的 look）时：配色、字体、底纹、氛围层、字卡装饰都换成那张卡的（kits/looks.js）。
(function () {
  const K = (window.KIT = window.KIT || {});
  const { clamp, sm, ramp, back, FONT, rgba } = window.FILM;
  const SERIF = '"Songti SC","STSong","Noto Serif CJK SC","Source Han Serif SC",serif';
  const THEMES = {
    paper: { bg: '#F2EBDD', ink: '#23262F', dim: '#585C68', gold: '#B83D28', soft: 'rgba(35,38,47,0.08)', chip: '#FFFFFF' },
    ink: { bg: '#E7DCC3', ink: '#1E1913', dim: '#4C443A', gold: '#9C2A22', soft: 'rgba(30,25,19,0.08)', chip: '#F4EDDC', serif: true },
    gold: { bg: '#0A0A1E', ink: '#EEE7D8', dim: '#A9A7BD', gold: '#E2BE6A', soft: 'rgba(226,190,106,0.10)', chip: '#16162E' },
    qinglv: { bg: '#E6D9BA', ink: '#2A251F', dim: '#5B5246', gold: '#B23A26', soft: 'rgba(46,95,120,0.08)', chip: '#F0E7D0', serif: true },
    // 电影感暗场：近黑暖底、上方柔光、四周压暗、细颗粒，标题和数字用衬线字、强调色带光晕，背景里有缓慢飘的光斑和微尘
    cinema: { bg: '#0B0A0E', ink: '#F3EEE4', dim: '#A39E94', gold: '#E9C47C', soft: 'rgba(233,196,124,0.10)', chip: '#1C1A22', serif: true, glow: 'rgba(233,196,124,0.55)' },
  };
  // 参考图配色（film.json 的 palette）：底色、正文、次要字、强调色换成参考图里取的颜色，其余跟主题走
  const PAL = window.FILM.TL.palette || null, COLS = {};
  const NUMF = '"Didot","Bodoni 72","Songti SC","Noto Serif CJK SC",serif';
  const LK = () => (K.looks && K.looks.def ? K.looks : null);
  // 配色加字体：tf 标题字体、bf 正文字体、nf 数字字体、sf 字幕字体、tw 标题字重；风格卡还带 look（名字）、style（积木画法）、sub（字幕样式）
  function withFonts(c) { return { tf: c.serif ? SERIF : FONT, bf: FONT, nf: c.serif ? NUMF : FONT, sf: FONT, tw: c.serif ? 700 : 800, ...c }; }
  const col = name => COLS[name] || (COLS[name] = (() => {
    const L = LK();
    if (L && name === L.id) {
      const d = L.def, p = L.pal(), titleRole = (d.font || {}).title || 'sans';
      return { ...p, serif: titleRole === 'serif', tf: L.font('title'), bf: L.font('body'), nf: L.font('num'), sf: L.font('sub'), tw: L.weight('title'), bw: L.weight('body'), look: d.id, style: d.style, sub: d.sub || null };
    }
    return withFonts(PAL ? { ...(THEMES[name] || THEMES.paper), ...(PAL.bg ? { bg: PAL.bg } : {}), ...(PAL.ink ? { ink: PAL.ink } : {}), ...(PAL.dim ? { dim: PAL.dim } : {}), ...(PAL.accent ? { gold: PAL.accent, glow: (THEMES[name] || {}).glow ? PAL.accent + '8C' : undefined } : {}) } : (THEMES[name] || THEMES.paper));
  })());
  const rr = (ctx, x, y, w, h, r) => { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); };
  // 按字数折行（中文按字，连续的英文数字不拆开）；【】里的词标成强调色；\n 强制换行（诗句一句一行）
  // 折行：标点不打头（逗号、问号等留在上一行末尾）、开括号不落尾；要折成几行时各行长短匀开
  // （11-03 豆包工作《时间窃贼》的问句被折成“……多少分钟”+ 单独一个“？”）
  const CLOSE = /^[，。、；：？！…）》」』”’,.;:?!)\]%]/u, OPEN = /[（《「『“‘(\[]$/u;
  const tlen = tk => (tk.startsWith('【') ? tk.length - 2 : tk.length);
  function fill(toks, lim) {
    const lines = []; let cur = [], n = 0;
    for (const tk of toks) {
      const len = tlen(tk);
      if (n + len > lim && cur.length && !CLOSE.test(tk)) {
        const carry = []; while (cur.length > 1 && OPEN.test(cur[cur.length - 1])) carry.unshift(cur.pop());
        // 快到行宽时，前面 4 个字以内有逗号、顿号、分号，就在它后面断（“直尺量一量，| 这条线……”，不在词中间断）
        if (!carry.length) { for (let j = cur.length - 1; j >= Math.max(1, cur.length - 4); j--) if (/^[，、；：,;]$/.test(cur[j])) { carry.push(...cur.splice(j + 1)); break; } }
        lines.push(cur); cur = carry; n = carry.reduce((a, t) => a + tlen(t), 0);
      }
      cur.push(tk); n += len;
    }
    if (cur.length) lines.push(cur);
    return lines;
  }
  function wrap(str, max) {
    const toks = String(str).match(/【[^】]*】|[A-Za-z0-9.%+\-×÷=]+|\n|./gu) || [];
    const paras = [[]];
    for (const tk of toks) { if (tk === '\n') paras.push([]); else paras[paras.length - 1].push(tk); }
    const out = [];
    paras.forEach((para, i) => {
      if (!para.length) { if (i < paras.length - 1) out.push([]); return; }   // 手写的空行保留，末尾的不要
      let L = fill(para, max);
      if (L.length > 1) { const total = para.reduce((a, t) => a + tlen(t), 0), B = fill(para, Math.ceil(total / L.length)); if (B.length === L.length) L = B; }
      out.push(...L);
    });
    return out;
  }
  function richLine(ctx, toks, x, y, { size, weight = 700, color, hl, font = FONT, align = 'center', alpha = 1, glow = null, stroke = 0, strokeColor = null }) {
    if (alpha <= 0) return 0;
    ctx.save(); ctx.globalAlpha *= alpha; ctx.font = `${weight} ${size}px ${font}`; ctx.textBaseline = 'middle';
    if (glow) { ctx.shadowColor = glow; ctx.shadowBlur = size * 0.45; }
    const parts = [];   // 同色的字连成一段一次画（以前一个字一笔，check 拼不回整词，也慢）
    for (const tk of toks) { const p = tk.startsWith('【') ? { s: tk.slice(1, -1), c: hl } : { s: tk, c: color }, q = parts[parts.length - 1]; if (q && q.c === p.c && !tk.startsWith('【')) q.s += p.s; else parts.push(p); }
    const w = parts.reduce((a, p) => a + ctx.measureText(p.s).width, 0);
    let px = align === 'center' ? x - w / 2 : align === 'right' ? x - w : x;
    for (const p of parts) { ctx.textAlign = 'left'; if (stroke) { ctx.lineJoin = 'round'; ctx.lineWidth = stroke; ctx.strokeStyle = strokeColor || p.c; ctx.strokeText(p.s, px, y); } ctx.fillStyle = p.c; ctx.fillText(p.s, px, y); px += ctx.measureText(p.s).width; }
    ctx.restore();
    return w;
  }
  function block(ctx, str, x, y, { max = 16, size = 72, lh = 1.35, ...o }) {
    const ls = wrap(str, max), h = size * lh;
    ls.forEach((toks, i) => richLine(ctx, toks, x, y + (i - (ls.length - 1) / 2) * h, { size, ...o }));
    return ls.length * h;
  }
  const appear = (u, at, d = 0.45) => sm(ramp(u, at, at + d));
  const UIS = c => (['flat', 'paper', 'glow', 'ink', 'soft3d'].includes(c.style) ? c.style : 'flat');   // 字卡上的序号圈、VS 圈：白描、水彩、版画画出来太淡或太花，退回平涂
  function pill(ctx, text, x, y, c, a = 1, { size = 34, fill = c.gold, color = '#fff', font = FONT } = {}) {
    ctx.save(); ctx.globalAlpha *= a; ctx.font = `700 ${size}px ${font}`;
    const w = ctx.measureText(text).width + size * 1.4, h = size * 1.7;
    ctx.fillStyle = fill; rr(ctx, x - w / 2, y - h / 2, w, h, h / 2); ctx.fill();
    ctx.fillStyle = color; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(text, x, y + 1); ctx.restore();
    return w;
  }
  // 底纹：和地图、推导引擎同一种做法（固定种子撒淡斑、四周压暗；宣纸多一层纤维；暗金是深蓝黑底加一团暖光），生成一次缓存
  const BGC = {};
  function paperBG(theme, W, H) {
    const key = theme + W + 'x' + H; if (BGC[key]) return BGC[key];
    const L = LK(); if (L && theme === L.id) { const cv = document.createElement('canvas'); cv.width = W; cv.height = H; if (L.paint(cv.getContext('2d'), theme, W, H)) return (BGC[key] = cv); }
    const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d'), c = col(theme), r = window.FILM.rng(theme === 'ink' || theme === 'qinglv' ? 321 : 511);
    const blot = (n, rmin, rmax, dark, light) => { for (let i = 0; i < n; i++) { const x = r() * W, y = r() * H, rad = rmin + r() * rmax, rg = g.createRadialGradient(x, y, 0, x, y, rad); rg.addColorStop(0, r() < 0.5 ? dark : light); rg.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = rg; g.fillRect(x - rad, y - rad, rad * 2, rad * 2); } };
    const vig = (a, b, colr) => { const vg = g.createRadialGradient(W / 2, H / 2, H * a, W / 2, H / 2, H * b); vg.addColorStop(0, colr + '0)'); vg.addColorStop(1, colr + (theme === 'ink' || theme === 'qinglv' ? '0.28)' : '0.14)')); g.fillStyle = vg; g.fillRect(0, 0, W, H); };
    g.fillStyle = c.bg; g.fillRect(0, 0, W, H);
    if (theme === 'cinema') {   // 上方一束暖色柔光、左下一点冷色反光、四周压得很暗、细颗粒
      let gr = g.createRadialGradient(W / 2, H * 0.33, 0, W / 2, H * 0.33, H * 0.95); gr.addColorStop(0, 'rgba(120,92,52,0.30)'); gr.addColorStop(0.5, 'rgba(60,46,30,0.12)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      gr = g.createRadialGradient(W * 0.12, H * 0.93, 0, W * 0.12, H * 0.93, H * 0.6); gr.addColorStop(0, 'rgba(40,60,90,0.12)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      const vg = g.createRadialGradient(W / 2, H / 2, H * 0.4, W / 2, H / 2, H * 1.16); vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(0,0,0,0.62)'); g.fillStyle = vg; g.fillRect(0, 0, W, H);
      for (let i = 0; i < 9000; i++) { g.fillStyle = r() < 0.5 ? `rgba(255,240,220,${0.015 + r() * 0.03})` : `rgba(0,0,0,${0.03 + r() * 0.05})`; g.fillRect(r() * W, r() * H, 1.4, 1.4); }
      return (BGC[key] = cv);
    }
    if (theme === 'gold') {
      const gr = g.createRadialGradient(W / 2, H * 0.42, 0, W / 2, H * 0.42, H * 1.0); gr.addColorStop(0, 'rgba(40,38,88,0.55)'); gr.addColorStop(0.55, 'rgba(20,20,52,0.22)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      const gw = g.createRadialGradient(W * 0.15, H * 0.9, 0, W * 0.15, H * 0.9, H * 0.7); gw.addColorStop(0, 'rgba(120,90,40,0.10)'); gw.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gw; g.fillRect(0, 0, W, H);
    } else if (theme === 'ink' || theme === 'qinglv') {   // 青绿古舆图用同一种绢纸底
      blot(60, 80, 260, 'rgba(150,120,80,0.05)', 'rgba(255,250,235,0.08)');
      g.lineCap = 'round'; for (let i = 0; i < 2600; i++) { const x = r() * W, y = r() * H, len = 6 + r() * 26, ang = r() * Math.PI; g.strokeStyle = `rgba(120,95,60,${0.03 + r() * 0.06})`; g.lineWidth = 0.6 + r() * 0.8; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(ang) * len, y + Math.sin(ang) * len); g.stroke(); }
      vig(0.48, 1.16, 'rgba(90,60,30,');
    } else { blot(40, 120, 320, 'rgba(170,140,100,0.035)', 'rgba(255,255,250,0.06)'); vig(0.56, 1.2, 'rgba(120,90,50,'); }
    return (BGC[key] = cv);
  }
  function background(ctx, c, W, H, theme = 'paper') { ctx.drawImage(paperBG(theme, W, H), 0, 0); }
  // 氛围层（电影感暗场）：十几团虚焦光斑和一层微尘，按整片秒数 t 缓慢漂移、明暗呼吸；画面只由 t 决定
  const ATMO = (() => { const r = window.FILM.rng(733); return { bokeh: Array.from({ length: 14 }, () => ({ x: r(), y: r(), rad: 30 + r() * 70, a: 0.03 + r() * 0.06, vx: (r() - 0.5) * 0.004, vy: -0.002 - r() * 0.004, ph: r() * 6.28 })), dust: Array.from({ length: 70 }, () => ({ x: r(), y: r(), s: 0.8 + r() * 1.8, vy: -0.004 - r() * 0.01, vx: (r() - 0.5) * 0.004, ph: r() * 6.28 })) }; })();
  function atmo(ctx, theme, t, W, H) {
    const L = LK(); if (L && theme === L.id) { if (L.atmo(ctx, theme, t, W, H)) return; if (L.def.base !== 'cinema' || theme !== 'cinema') return; }
    if (theme !== 'cinema') return;
    const c = col(theme), wrap01 = v => v - Math.floor(v);
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    for (const b of ATMO.bokeh) {
      const x = wrap01(b.x + b.vx * t) * W, y = wrap01(b.y + b.vy * t) * H, a = b.a * (0.6 + 0.4 * Math.sin(t * 0.5 + b.ph));
      const g = ctx.createRadialGradient(x, y, 0, x, y, b.rad); g.addColorStop(0, `rgba(233,196,124,${a})`); g.addColorStop(0.7, `rgba(233,196,124,${a * 0.35})`); g.addColorStop(1, 'rgba(233,196,124,0)');
      ctx.fillStyle = g; ctx.fillRect(x - b.rad, y - b.rad, b.rad * 2, b.rad * 2);
    }
    for (const d of ATMO.dust) {
      const x = wrap01(d.x + d.vx * t) * W, y = wrap01(d.y + d.vy * t) * H, a = 0.25 + 0.25 * Math.sin(t * 1.3 + d.ph);
      ctx.fillStyle = `rgba(255,236,200,${a})`; ctx.beginPath(); ctx.arc(x, y, d.s, 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
  }
  // 条目出现的时刻：写了 at（秒）就用，不然在 0.6 秒到 len-1.2 秒之间均匀排开
  const itemTimes = (items, len) => items.map((it, i) => (typeof it === 'object' && it.at != null) ? it.at : 0.6 + i * Math.max(0.6, (len - 1.8) / Math.max(1, items.length)));
  const itemText = it => (typeof it === 'object' ? it.text : it);

  // 大字（片名、提问、大数字、蹦字）按风格卡加效果：剪纸贴纸（白边加投影）、撞色立体（往右下叠几层辅色）、发光
  function big(ctx, str, x, y, o, c) {
    const fx = c.look === 'punch' ? 'd3' : (c.style === 'paper' ? 'sticker' : null);
    if (fx === 'd3') {
      const dep = Math.max(4, Math.round(o.size * 0.07));
      for (let i = dep; i >= 1; i--) block(ctx, str.replace(/【|】/g, ''), x + i, y + i, { ...o, color: c.c1 || '#1F4BFF', hl: c.c1 || '#1F4BFF', glow: null });
      block(ctx, str, x, y, { ...o, glow: null, stroke: Math.round(o.size * 0.03), strokeColor: o.color });
      return;
    }
    if (fx === 'sticker' && o.size >= 64) {
      ctx.save(); ctx.shadowColor = 'rgba(40,25,20,0.30)'; ctx.shadowBlur = 12; ctx.shadowOffsetY = 6;
      block(ctx, str, x, y, { ...o, color: '#FFFDF7', hl: '#FFFDF7', glow: null, stroke: Math.round(o.size * 0.16), strokeColor: '#FFFDF7' }); ctx.restore();
    }
    block(ctx, str, x, y, o);
  }
  const draw = {
    title(ctx, s, u, len, c, W, H) {
      const a = appear(u, 0.2, 0.6), rise = (1 - a) * 24;
      if (s.kicker) { ctx.save(); ctx.globalAlpha = appear(u, 0.1); ctx.font = `600 36px ${c.bf}`; ctx.fillStyle = c.dim; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(s.kicker, W / 2, H * 0.34); ctx.restore(); }
      big(ctx, s.title || '', W / 2, H * 0.45 + rise, { max: 12, size: 120, weight: c.tw, color: c.ink, hl: c.gold, alpha: a, font: c.tf, glow: c.glow }, c);
      const lw = 260 * sm(ramp(u, 0.6, 1.2)); ctx.save(); if (c.glow) { ctx.shadowColor = c.glow; ctx.shadowBlur = 18; } ctx.fillStyle = c.gold; ctx.fillRect(W / 2 - lw / 2, H * 0.55, lw, c.serif ? 3 : 6); ctx.restore();
      if (s.subtitle) block(ctx, s.subtitle, W / 2, H * 0.63, { max: 24, size: 46, weight: 500, color: c.dim, hl: c.gold, alpha: appear(u, 0.9), font: c.bf });
    },
    question(ctx, s, u, len, c, W, H) {
      pill(ctx, s.tag || '想一想', W / 2, H * 0.27, c, appear(u, 0.1), { font: c.bf });
      const a = appear(u, 0.35, 0.5);
      big(ctx, s.text || '', W / 2, H * 0.46 + (1 - a) * 20, { max: 15, size: 84, weight: c.tw, color: c.ink, hl: c.gold, alpha: a, font: c.tf, glow: c.look ? c.glow : null }, c);
      if (s.hint) block(ctx, s.hint, W / 2, H * 0.66, { max: 26, size: 40, weight: 500, color: c.dim, hl: c.gold, alpha: appear(u, 1.0), font: c.bf });
    },
    points(ctx, s, u, len, c, W, H, shot, check = false) {   // 第 8 个参数是这一幕（字卡分发时统一传），别当成 check（1102c 起要点卡被误画成打勾）
      // 整组居中：量出最宽的一条，标题、序号、文字作为一块放在画面中间（以前钉在左上角，右边和下面空一大片；11-03 豆包工作十条里五条这样）
      const items = s.items || [], ts = itemTimes(items, len), n = Math.max(1, items.length), size = n > 4 ? 46 : 52;
      ctx.save(); ctx.font = `${c.bw || 600} ${size}px ${c.bf}`;
      const lines = items.map(it => wrap(itemText(it), 26)), textW = Math.min(1320, Math.max(320, ...lines.map(L => Math.max(...L.map(l => ctx.measureText(l.join('').replace(/【|】/g, '')).width)))));
      ctx.font = `${c.tw} 64px ${c.tf}`; const titleW = s.title ? ctx.measureText(s.title).width : 0; ctx.restore();
      const maxL = Math.max(1, ...lines.map(L => L.length)), gap = Math.max(maxL * size * 1.35 + 34, Math.min(150, (H - 440) / n)), titleH = s.title ? 140 : 0;
      const blockW = Math.max(textW + 100, titleW), x0 = Math.round((W - blockW) / 2), totalH = titleH + (n - 1) * gap + size, top = Math.max(110, Math.round(H * 0.45 - totalH / 2));
      if (s.title) { ctx.save(); ctx.globalAlpha = appear(u, 0.1); ctx.font = `${c.tw} 64px ${c.tf}`; ctx.fillStyle = c.ink; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; if (c.glow && c.look) { ctx.shadowColor = c.glow; ctx.shadowBlur = 20; } ctx.fillText(s.title, x0, top + 32); ctx.shadowBlur = 0; ctx.fillStyle = c.gold; ctx.fillRect(x0, top + 78, 120 * appear(u, 0.3), 6); ctx.restore(); }
      items.forEach((it, i) => {
        const a = appear(u, ts[i]), y = top + titleH + i * gap + size / 2, x = x0 + 30 + (1 - a) * 30;
        if (a <= 0) return;
        ctx.save(); ctx.globalAlpha = a;
        if (c.style === 'line') { ctx.strokeStyle = check ? c.gold : c.line; ctx.lineWidth = 4; ctx.shadowColor = check ? c.gold : c.line; ctx.shadowBlur = 14; ctx.beginPath(); ctx.arc(x, y, 30, 0, Math.PI * 2); ctx.stroke(); ctx.shadowBlur = 0; ctx.fillStyle = check ? c.gold : c.ink; }
        else { window.FILM.shape(ctx, g => g.arc(x, y, 30, 0, Math.PI * 2), check ? c.gold : c.ink, { stroke: null, style: UIS(c) }); ctx.fillStyle = c.bg; }
        ctx.font = `800 34px ${c.nf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        if (check) { ctx.strokeStyle = c.style === 'line' ? c.gold : c.bg; ctx.lineWidth = 7; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x - 13, y + 1); ctx.lineTo(x - 3, y + 11); ctx.lineTo(x + 15, y - 11); ctx.stroke(); }
        else ctx.fillText(String(i + 1), x, y + 1);
        ctx.restore();
        block(ctx, itemText(it), x + 60, y + (lines[i].length - 1) * size * 1.35 / 2, { max: 26, size, weight: c.bw || 600, color: c.ink, hl: c.gold, align: 'left', alpha: a, font: c.bf });
      });
    },
    summary(ctx, s, u, len, c, W, H, shot) { draw.points(ctx, { title: '小结', ...s }, u, len, c, W, H, shot, true); },
    quote(ctx, s, u, len, c, W, H) {
      const a = appear(u, 0.3, 0.7), qf = c.look && !c.serif ? c.tf : SERIF;
      if (c.paper && c.style === 'line') { // 课件线框：原文放在一张米色纸卡上（课本原文卡）
        ctx.save(); ctx.globalAlpha *= a; ctx.shadowColor = 'rgba(0,0,0,0.35)'; ctx.shadowBlur = 30; ctx.shadowOffsetY = 10; ctx.fillStyle = c.paper; rr(ctx, W * 0.16, H * 0.2, W * 0.68, H * 0.5, 18); ctx.fill(); ctx.restore();
        block(ctx, s.text || '', W / 2, H * 0.43, { max: 16, size: 64, weight: 700, color: '#2A2440', hl: c.gold, font: SERIF, alpha: a, lh: 1.45 });
        if (s.source) block(ctx, '—— ' + s.source, W * 0.8, H * 0.64, { max: 30, size: 34, weight: 500, color: '#6A6380', align: 'right', alpha: appear(u, 0.9), font: c.bf });
        if (s.note) block(ctx, s.note, W / 2, H * 0.78, { max: 28, size: 40, weight: 500, color: c.dim, hl: c.gold, alpha: appear(u, 1.4), font: c.bf });
        return;
      }
      ctx.save(); ctx.globalAlpha = 0.18 * a; ctx.font = `800 260px ${SERIF}`; ctx.fillStyle = c.gold; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('“', W * 0.2, H * 0.3); ctx.restore();
      block(ctx, s.text || '', W / 2, H * 0.44, { max: 14, size: 78, weight: 700, color: c.ink, hl: c.gold, font: qf, alpha: a, lh: 1.45, glow: c.look ? c.glow : null });
      if (s.source) block(ctx, '—— ' + s.source, W * 0.74, H * 0.62, { max: 30, size: 38, weight: 500, color: c.dim, align: 'right', alpha: appear(u, 0.9), font: c.bf });
      if (s.note) block(ctx, s.note, W / 2, H * 0.72, { max: 28, size: 40, weight: 500, color: c.dim, hl: c.gold, alpha: appear(u, 1.4), font: c.bf });
    },
    stat(ctx, s, u, len, c, W, H) {
      const a = appear(u, 0.2, 0.5), sc = 0.85 + 0.15 * back(ramp(u, 0.2, 0.8));
      ctx.save(); ctx.translate(W / 2, H * 0.43); ctx.scale(sc, sc);
      big(ctx, s.value || '', 0, 0, { max: 10, size: 150, weight: c.serif ? 600 : 800, color: c.gold, hl: c.gold, alpha: a, font: c.nf, glow: c.glow }, c); ctx.restore();
      if (s.label) block(ctx, s.label, W / 2, H * 0.6, { max: 22, size: 52, weight: 600, color: c.ink, hl: c.gold, alpha: appear(u, 0.6), font: c.bf });
      if (s.source) block(ctx, s.source, W / 2, H * 0.69, { max: 36, size: 30, weight: 500, color: c.dim, alpha: appear(u, 0.9), font: c.bf });
    },
    ask(ctx, s, u, len, c, W, H) {
      pill(ctx, s.tag || '课后想一想', W / 2, H * 0.26, c, appear(u, 0.1), { font: c.bf });
      big(ctx, s.text || '', W / 2, H * 0.44, { max: 16, size: 78, weight: c.tw, color: c.ink, hl: c.gold, alpha: appear(u, 0.35, 0.5), font: c.tf }, c);
      const chips = s.chips || []; if (!chips.length) return;
      ctx.save(); ctx.font = `600 36px ${c.bf}`;
      const ws = chips.map(ch => ctx.measureText(ch).width + 64), total = ws.reduce((a, b) => a + b, 0) + 28 * (chips.length - 1);
      ctx.restore();
      let x = W / 2 - total / 2;
      chips.forEach((ch, i) => { const a = appear(u, 1.0 + i * 0.25); pill(ctx, ch, x + ws[i] / 2, H * 0.62, c, a, { size: 36, fill: c.chip, color: c.ink, font: c.bf }); x += ws[i] + 28; });
    },
    end(ctx, s, u, len, c, W, H) {
      const refs = (s.refs || []).slice(0, 6), notes = s.notes || [];
      ctx.save(); ctx.globalAlpha = appear(u, 0.1); ctx.font = `${c.tw} 56px ${c.tf}`; ctx.fillStyle = c.ink; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(s.thanks || '谢谢观看', W / 2, H * 0.24); ctx.restore();
      if (refs.length) { ctx.save(); ctx.globalAlpha = appear(u, 0.5); ctx.font = `700 34px ${c.bf}`; ctx.fillStyle = c.gold; ctx.textAlign = 'center'; ctx.fillText('参考', W / 2, H * 0.36); ctx.restore(); }
      refs.forEach((r, i) => block(ctx, r, W / 2, H * 0.42 + i * 50, { max: 40, size: 32, weight: 500, color: c.dim, alpha: appear(u, 0.6 + i * 0.12), font: c.bf }));
      notes.forEach((r, i) => block(ctx, r, W / 2, H * 0.82 + i * 44, { max: 44, size: 28, weight: 500, color: c.dim, alpha: appear(u, 1.0), font: c.bf }));
    },
    // 大字逐个蹦出（口号、要点词、片头关键词）：每个词在自己的拍点上放大回弹落位，【】或单数位置的词用强调色
    words(ctx, s, u, len, c, W, H, shot) {
      const ws = (Array.isArray(s.words) ? s.words : String(s.words || '').split(/[\s｜|]+/)).filter(Boolean), ts = beatTimes(ws.length, s, shot);
      const n = ws.reduce((a, w) => a + w.replace(/【|】/g, '').length, 0), perLine = n <= 9 ? ws.length : Math.ceil(ws.length / Math.ceil(n / 8));
      const lines = []; for (let i = 0; i < ws.length; i += perLine) lines.push(ws.slice(i, i + perLine));
      const longest = Math.max(...lines.map(l => l.reduce((a, w) => a + w.replace(/【|】/g, '').length, 0) + (l.length - 1) * 0.6));
      const size = Math.min(s.size || 220, Math.floor((W - 360) / Math.max(1, longest)), lines.length > 1 ? 170 : 240), lh = size * 1.22;
      let k = 0;
      lines.forEach((l, li) => {
        ctx.save(); ctx.font = `${c.tw} ${size}px ${c.tf}`;
        const wsz = l.map(w => ctx.measureText(w.replace(/【|】/g, '')).width), gap = size * (s.gap ?? 0.6), tot = wsz.reduce((a, b) => a + b, 0) + gap * (l.length - 1);
        ctx.restore();
        let x = W / 2 - tot / 2; const y = H * 0.46 + (li - (lines.length - 1) / 2) * lh;
        l.forEach((w, j) => {
          const t0 = ts[k], i = k++; const p = clamp((u - t0) / 0.28); if (p <= 0) { x += wsz[j] + gap; return; }
          const sc = 1 + 0.6 * (1 - back(p)), cx = x + wsz[j] / 2, hl = /^【.*】$/.test(w) || (i % 2 === 1 && !ws.some(z => /【/.test(z)));
          ctx.save(); ctx.translate(cx, y); ctx.scale(sc, sc); if (c.look === 'punch') ctx.rotate((i % 2 ? 1 : -1) * 0.03 * (1 - p));
          big(ctx, w.replace(/【|】/g, ''), 0, 0, { max: 99, size, weight: c.tw, color: hl ? c.gold : c.ink, hl: c.gold, alpha: clamp(p * 2.5), font: c.tf, glow: c.glow }, c);
          ctx.restore(); x += wsz[j] + gap;
        });
      });
      if (s.sub) block(ctx, s.sub, W / 2, H * 0.46 + lines.length * lh / 2 + 70, { max: 30, size: 44, weight: 500, color: c.dim, hl: c.gold, alpha: appear(u, (ts[ts.length - 1] || 0) + 0.3), font: c.bf });
    },
    // 倒计时：一个数一拍，外圈跟着走一圈；数完蹦出 then（带一圈放射线）
    count(ctx, s, u, len, c, W, H, shot) {
      const from = s.from ?? 5, to = s.to ?? 1, n = Math.abs(from - to) + 1, step = from >= to ? -1 : 1, ts = beatTimes(n + 1, { beat: s.beat || 1, at0: s.at0 ?? 0.2 }, shot);
      if (s.label) block(ctx, s.label, W / 2, H * 0.2, { max: 20, size: 44, weight: 600, color: c.dim, hl: c.gold, alpha: appear(u, 0.05), font: c.bf });
      const i = ts.findIndex((t0, j) => u >= t0 && (j === ts.length - 1 || u < ts[j + 1]));
      if (i >= 0 && i < n) {
        const v = from + step * i, p = clamp((u - ts[i]) / Math.max(0.2, (ts[i + 1] ?? ts[i] + 1) - ts[i]));
        const R = 250; ctx.save(); ctx.translate(W / 2, H * 0.5);
        ctx.strokeStyle = c.soft; ctx.lineWidth = 16; ctx.beginPath(); ctx.arc(0, 0, R, 0, Math.PI * 2); ctx.stroke();
        ctx.strokeStyle = c.gold; ctx.lineCap = 'round'; if (c.glow) { ctx.shadowColor = c.glow; ctx.shadowBlur = 20; } ctx.beginPath(); ctx.arc(0, 0, R, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * p); ctx.stroke(); ctx.shadowBlur = 0;
        const sc = 1.35 - 0.35 * back(clamp(p / 0.35));
        ctx.scale(sc, sc); big(ctx, String(v), 0, 0, { max: 9, size: 300, weight: 800, color: c.ink, hl: c.gold, alpha: clamp(p * 14) * (1 - clamp((p - 0.85) / 0.15) * 0.5), font: c.nf, glow: c.glow }, c);
        ctx.restore();
      } else if (i >= n || u >= ts[n]) {
        const p = clamp((u - ts[n]) / 0.35);
        if (s.then) { ctx.save(); ctx.translate(W / 2, H * 0.48); const sc = 1.4 - 0.4 * back(p); ctx.scale(sc, sc); big(ctx, s.then, 0, 0, { max: 12, size: 150, weight: c.tw, color: c.gold, hl: c.gold, alpha: clamp(p * 3), font: c.tf, glow: c.glow }, c); ctx.restore(); }
        if (K.fx) K.fx.burst(ctx, W / 2, H * 0.48, u - ts[n], { seed: 9, n: 90, color: c.gold, speed: 900, life: 1.1, size: 7 });
      }
    },
    // 粒子聚成片名（预告片开场）：散在四周的光点 1.6 秒内飞到字形上，再换成实字
    reveal(ctx, s, u, len, c, W, H) {
      const title = s.title || '', size = s.size || (title.length > 8 ? 120 : 160), y = H * 0.45;
      if (s.kicker) block(ctx, s.kicker, W / 2, H * 0.3, { max: 30, size: 38, weight: 600, color: c.dim, hl: c.gold, alpha: appear(u, 1.6), font: c.bf });
      if (K.fx) {
        const pts = K.fx.sampleText(title, { x: W / 2, y, size, font: c.tf, weight: c.tw, step: 5 });
        K.fx.assemble(ctx, pts, u, { seed: 21, at: 0.1, dur: 1.6, color: c.gold, size: 2.4, glow: 6, from: 'scatter', W, H, hold: 0.5 });
      }
      const k = appear(u, K.fx ? 1.55 : 0.2, 0.5);
      big(ctx, title, W / 2, y, { max: 14, size, weight: c.tw, color: c.ink, hl: c.gold, alpha: k, font: c.tf, glow: c.glow }, c);
      if (s.subtitle) block(ctx, s.subtitle, W / 2, y + size * 1.02, { max: 30, size: 44, weight: 500, color: c.dim, hl: c.gold, alpha: appear(u, 2.0), font: c.bf });
    },
    // 步骤导航：节点一个个点亮、连线跟着画过去；当前这一步放大加亮，已过的步骤保留
    steps(ctx, s, u, len, c, W, H) {
      const items = s.items || [], ts = itemTimes(items, len), n = items.length;
      const horiz = s.layout ? s.layout === 'h' : (n <= 5 && items.every(it => [...itemText(it)].length <= 10));
      if (s.title && horiz) { ctx.save(); ctx.globalAlpha = appear(u, 0.1); ctx.font = `${c.tw} 60px ${c.tf}`; ctx.fillStyle = c.ink; ctx.textAlign = horiz ? 'center' : 'left'; ctx.textBaseline = 'middle'; if (c.glow) { ctx.shadowColor = c.glow; ctx.shadowBlur = 18; } ctx.fillText(s.title, horiz ? W / 2 : 0, horiz ? 230 : 0); ctx.restore(); }
      const cur = ts.reduce((a, t0, i) => (u >= t0 ? i : a), -1);
      let vx = 320, vy0 = 290; const vstep = Math.min(140, 560 / Math.max(1, n - 1));
      if (!horiz) { ctx.save(); ctx.font = `800 50px ${c.bf}`; const tw = Math.min(1200, Math.max(300, ...items.map(it => ctx.measureText(itemText(it).replace(/【|】/g, '')).width))); ctx.restore(); vx = Math.round((W - (tw + 140)) / 2) + 46; vy0 = Math.round(H * 0.47 - (n - 1) * vstep / 2) + (s.title ? 40 : 0); }
      const P = items.map((_, i) => horiz ? [W / 2 + (i - (n - 1) / 2) * Math.min(440, (W - 440) / Math.max(1, n - 1)), H * 0.44] : [vx, vy0 + i * vstep]);
      if (s.title && !horiz) { ctx.save(); ctx.globalAlpha = appear(u, 0.1); ctx.font = `${c.tw} 60px ${c.tf}`; ctx.fillStyle = c.ink; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; if (c.glow) { ctx.shadowColor = c.glow; ctx.shadowBlur = 18; } ctx.fillText(s.title, vx - 46, vy0 - 120); ctx.restore(); }
      ctx.save(); ctx.lineCap = 'round';
      for (let i = 0; i + 1 < n; i++) { // 连线：先画暗的整条，再按进度画亮的
        const [x0, y0] = P[i], [x1, y1] = P[i + 1], p = clamp((u - ts[i + 1] + 0.35) / 0.35);
        ctx.strokeStyle = c.soft; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
        if (p > 0) { ctx.strokeStyle = c.style === 'line' ? c.line : c.gold; if (c.glow) { ctx.shadowColor = c.glow; ctx.shadowBlur = 14; } ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x0 + (x1 - x0) * p, y0 + (y1 - y0) * p); ctx.stroke(); ctx.shadowBlur = 0; }
      }
      ctx.restore();
      items.forEach((it, i) => {
        const [x, y] = P[i], on = u >= ts[i], isCur = i === cur, a = on ? 1 : 0.35, pop = on ? back(clamp((u - ts[i]) / 0.35)) : 0, r = horiz ? (isCur ? 62 : 48) : (isCur ? 46 : 36);
        ctx.save(); ctx.translate(x, y); ctx.scale(on ? 0.8 + 0.2 * pop : 0.8, on ? 0.8 + 0.2 * pop : 0.8);
        if (c.style === 'line') { ctx.strokeStyle = isCur ? c.gold : (on ? c.line : c.dim); ctx.lineWidth = 5; ctx.shadowColor = isCur ? c.gold : c.line; ctx.shadowBlur = on ? 18 : 0; ctx.fillStyle = on ? (isCur ? 'rgba(255,159,67,0.18)' : 'rgba(107,140,255,0.15)') : 'transparent'; ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.shadowBlur = 0; ctx.fillStyle = isCur ? c.gold : c.ink; }
        else { window.FILM.shape(ctx, g => g.arc(0, 0, r, 0, Math.PI * 2), on ? (isCur ? c.gold : c.ink) : c.soft, { stroke: null, style: UIS(c) }); ctx.fillStyle = on ? c.bg : c.dim; }
        ctx.globalAlpha *= on ? 1 : 0.8; ctx.font = `800 ${Math.round(r * 0.85)}px ${c.nf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(String(i + 1), 0, 2);
        ctx.restore();
        const txt = itemText(it);
        if (horiz) block(ctx, txt, x, y + 140, { max: 7, size: isCur ? 60 : 50, weight: isCur ? 800 : 600, color: isCur ? c.ink : c.dim, hl: c.gold, alpha: a, font: c.bf, lh: 1.3 });
        else block(ctx, txt, x + 80, y, { max: 26, size: isCur ? 50 : 42, weight: isCur ? 800 : 600, color: isCur ? c.ink : c.dim, hl: c.gold, align: 'left', alpha: a, font: c.bf });
      });
    },
    // 词卡（英语单词、汉字部首、构词）：word、phonetic（音标或拼音）、pos（词性）、meaning、example（例句，【】标重点）、root（词里要高亮的词根或部首）、family（词族，几个词）
    vocab(ctx, s, u, len, c, W, H) {
      const word = String(s.word || ''), root = s.root || '', a0 = appear(u, 0.1), k = back(ramp(u, 0.1, 0.6)), size = Math.min(170, Math.floor((W - 500) / Math.max(4, [...word].length * (/^[\x00-\x7F]+$/.test(word) ? 0.62 : 1.05))));
      ctx.save(); ctx.globalAlpha = a0; ctx.translate(W / 2, H * 0.3); ctx.scale(0.85 + 0.15 * k, 0.85 + 0.15 * k); ctx.font = `800 ${size}px ${c.tf}`; ctx.textBaseline = 'middle';
      const i = root ? word.indexOf(root) : -1, parts = i >= 0 ? [[word.slice(0, i), c.ink], [root, c.gold], [word.slice(i + root.length), c.ink]] : [[word, c.ink]], tw = parts.reduce((a, p) => a + ctx.measureText(p[0]).width, 0);
      let x = -tw / 2; for (const [t, col] of parts) { ctx.fillStyle = col; ctx.textAlign = 'left'; if (col === c.gold && c.glow) { ctx.shadowColor = c.glow; ctx.shadowBlur = 20; } ctx.fillText(t, x, 0); ctx.shadowBlur = 0; x += ctx.measureText(t).width; }
      if (i >= 0) { ctx.fillStyle = c.gold; const rx = -tw / 2 + ctx.measureText(word.slice(0, i)).width; ctx.fillRect(rx, size * 0.55, ctx.measureText(root).width * appear(u, 0.7), 8); }
      ctx.restore();
      if (s.phonetic) block(ctx, s.phonetic, W / 2, H * 0.3 + size * 0.75, { max: 40, size: 42, weight: 500, color: c.dim, alpha: appear(u, 0.4), font: c.bf });
      const my = H * 0.3 + size * 0.75 + 100;
      if (s.pos || s.meaning) { ctx.save(); ctx.globalAlpha = appear(u, 0.7); ctx.font = `700 52px ${c.bf}`; const pw = s.pos ? ctx.measureText(s.pos).width + 36 : 0, mw = ctx.measureText(s.meaning || '').width, x0 = W / 2 - (pw + 20 + mw) / 2; if (s.pos) { ctx.fillStyle = c.gold; rr(ctx, x0, my - 34, pw, 68, 14); ctx.fill(); ctx.fillStyle = c.bg; ctx.font = `800 40px ${c.bf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(s.pos, x0 + pw / 2, my + 2); } ctx.font = `700 52px ${c.bf}`; ctx.fillStyle = c.ink; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.fillText(s.meaning || '', x0 + pw + 20, my + 2); ctx.restore(); }
      if (s.example) block(ctx, s.example, W / 2, my + 110, { max: 34, size: 40, weight: 500, color: c.ink, hl: c.gold, alpha: appear(u, 1.2), font: c.bf });
      const fam = s.family || []; if (fam.length) { const gap = 28, ws = fam.map(f => [...f].length * 30 + 60), tot = ws.reduce((a, b) => a + b, 0) + gap * (fam.length - 1); let fx = W / 2 - tot / 2; fam.forEach((f, j) => { pill(ctx, f, fx + ws[j] / 2, H * 0.78 - 30, c, appear(u, 1.6 + j * 0.25), { size: 34, fill: c.chip || c.soft, color: c.ink, font: c.bf }); fx += ws[j] + gap; }); }
    },
    // 时间轴字卡：title、events [{ year, label, sub? }]、eras [{ from, to, label }]、step（事件间隔秒）；要 timeline 积木（film.mjs 自动带上）
    timeline(ctx, s, u, len, c, W, H) {
      if (s.title) block(ctx, s.title, W / 2, 170, { max: 24, size: 60, weight: c.tw, color: c.ink, hl: c.gold, alpha: appear(u, 0.1), font: c.tf });
      const ev = s.events || [], T = K.timeline; if (!T || !ev.length) return;
      T.history(ctx, u, { events: ev, eras: s.eras, x0: 200, x1: W - 220, y: H * 0.5 + 20, t0: s.t0 ?? 0.6, step: s.step ?? Math.max(0.6, (len - 1.6) / Math.max(1, ev.length)), size: 30 });
    },
    // 全诗卡：title、author、verses（诗句数组；或 text 用 \n 分行；旁白 lines 照常写）、layout 'v' 竖排（默认，诗句从右往左一列一列）/ 'h' 横排（超过 8 句自动分两栏）；诗句跟着时间依次点亮
    poem(ctx, s, u, len, c, W, H) {
      const lines = (Array.isArray(s.verses) ? s.verses : String(s.text || '').split('\n')).map(l => String(l).trim()).filter(Boolean), n = lines.length, ts = lines.map((_, i) => (s.at && s.at[i] != null) ? s.at[i] : 0.5 + i * Math.max(0.35, (len - 2) / Math.max(1, n))), cur = ts.reduce((a, t0, i) => (u >= t0 ? i : a), -1);
      const vert = (s.layout || 'v') === 'v', maxLen = Math.max(...lines.map(l => [...l].length));
      if (vert) {
        const size = Math.min(64, Math.floor((H - 300) / Math.max(5, maxLen + 0.5))), colGap = Math.min(size * 1.7, (W - 360) / (n + 1.6)), x0 = W / 2 + (n + 1) * colGap / 2, y0 = H * 0.47 - maxLen * size * 1.12 / 2;
        ctx.save(); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.globalAlpha = appear(u, 0.1); ctx.font = `${c.tw} ${size * 1.15}px ${c.tf}`; ctx.fillStyle = c.ink; [...(s.title || '')].forEach((ch, j) => ctx.fillText(ch, x0, y0 + j * size * 1.25));
        if (s.author) { ctx.font = `500 ${size * 0.62}px ${c.bf}`; ctx.fillStyle = c.dim; [...s.author].forEach((ch, j) => ctx.fillText(ch, x0, y0 + ([...(s.title || '')].length + 0.6 + j * 0.85) * size * 1.25)); }
        lines.forEach((l, i) => { const x = x0 - (i + 1.6) * colGap, on = u >= ts[i], hot = i === cur; ctx.globalAlpha = on ? (hot ? 1 : 0.82) : 0.18; ctx.font = `${hot ? 700 : 500} ${size}px ${c.tf}`; ctx.fillStyle = hot ? c.gold : c.ink; if (hot && c.glow) { ctx.shadowColor = c.glow; ctx.shadowBlur = 16; } [...l].forEach((ch, j) => ctx.fillText(ch, x, y0 + j * size * 1.12)); ctx.shadowBlur = 0; });
        if (s.seal && K.type && K.type.seal) { ctx.save(); ctx.globalAlpha = appear(u, 0.6); K.type.seal(ctx, s.seal, W / 2 - (n + 1) * colGap / 2 - 30, y0 + maxLen * size * 1.12 - 30, 80); ctx.restore(); }
        ctx.restore();
      } else {
        const cols = n > 8 ? 2 : 1, per = Math.ceil(n / cols), size = Math.min(n <= 4 ? 84 : n <= 8 ? 66 : 56, Math.floor((W - 400) / cols / Math.max(6, maxLen + 1))), lh = Math.min(size * 1.6, (H - 420) / per), top = H * 0.47 - (per - 1) * lh / 2 + 40;
        if (s.title) block(ctx, s.title + (s.author ? '  ' : ''), W / 2, top - 120, { max: 30, size: 58, weight: c.tw, color: c.ink, alpha: appear(u, 0.1), font: c.tf });
        if (s.author) block(ctx, s.author, W / 2, top - 62, { max: 30, size: 32, weight: 500, color: c.dim, alpha: appear(u, 0.3), font: c.bf });
        lines.forEach((l, i) => { const col = Math.floor(i / per), x = cols === 1 ? W / 2 : W / 2 + (col - 0.5) * (W - 360) / 2, y = top + (i % per) * lh, on = u >= ts[i], hot = i === cur; block(ctx, l, x, y, { max: 40, size, weight: hot ? 700 : 500, color: hot ? c.gold : c.ink, alpha: on ? (hot ? 1 : 0.85) : 0.18, font: c.tf }); });
      }
    },
    // 图表字卡：kind 'bar'/'hbar'/'line'/'pie'/'people'，data [{ label, value }]（people 写 n、of），title、unit、source、hl（高亮第几项）；要 chart 积木（自动带上）
    chart(ctx, s, u, len, c, W, H) {
      if (s.title) block(ctx, s.title, W / 2, 150, { max: 24, size: 56, weight: c.tw, color: c.ink, hl: c.gold, alpha: appear(u, 0.1), font: c.tf });
      const Ch = K.chart, data = s.data || [], kind = s.kind || 'bar'; if (!Ch) return;
      if (kind === 'bar') Ch.bars(ctx, 330, H * 0.74, W - 660, H * 0.44, data, { u, t0: 0.5, step: Math.min(0.5, (len - 2) / Math.max(1, data.length)), unit: s.unit, hl: s.hl });
      else if (kind === 'hbar') Ch.hbars(ctx, 260, 250, W - 520, data, { u, t0: 0.5, rowH: Math.min(90, (H - 480) / Math.max(1, data.length)), unit: s.unit, hl: s.hl });
      else if (kind === 'line') Ch.line(ctx, 300, H * 0.74, W - 600, H * 0.46, data, { u, t0: 0.5, t1: Math.max(1.5, len - 1.5), area: true });
      else if (kind === 'pie') Ch.pie(ctx, W / 2, H * 0.5, Math.min(260, H * 0.27), data, { u, t0: 0.4, t1: 2, center: s.center });
      else if (kind === 'people') Ch.people(ctx, W / 2 - (Math.min(s.of || 10, 10) * 1.1 * 90) / 2, H * 0.36, s.n || 0, s.of || 10, { u, size: 90 });
      if (s.source) block(ctx, s.source, W / 2, kind === 'bar' || kind === 'line' ? H * 0.74 + 92 : H - 220, { max: 40, size: 28, weight: 500, color: c.dim, alpha: appear(u, 1), font: c.bf });
    },
    // 对比：title、left { title, items }、right { title, items }、vs（中间的字，默认 VS）；两边条目依次出现
    compare(ctx, s, u, len, c, W, H) {
      const L = s.left || {}, R = s.right || {}, n = Math.max((L.items || []).length, (R.items || []).length), ts = Array.from({ length: n }, (_, i) => 0.9 + i * Math.max(0.5, (len - 2.4) / Math.max(1, n)));
      if (s.title) block(ctx, s.title, W / 2, 140, { max: 24, size: 56, weight: c.tw, color: c.ink, hl: c.gold, alpha: appear(u, 0.1), font: c.tf });
      const pw = (W - 460) / 2, ph = H - 470, py = 230;
      [[L, 170, c.c1 || c.gold], [R, W - 170 - pw, c.c2 || c.gold]].forEach(([side, px, colr], k) => {
        const a = appear(u, 0.2 + k * 0.2); if (a <= 0) return;
        ctx.save(); ctx.globalAlpha = a; window.FILM.shape(ctx, g => rr(g, px, py, pw, ph, 26), c.chip || c.soft, { stroke: colr, lw: 3, style: UIS(c) }); ctx.fillStyle = colr; rr(ctx, px, py, pw, 96, 26); ctx.fill(); ctx.fillRect(px, py + 60, pw, 36); ctx.restore();
        block(ctx, side.title || '', px + pw / 2, py + 50, { max: 14, size: 46, weight: 800, color: '#FFFFFF', alpha: a, font: c.bf });
        (side.items || []).forEach((it, i) => block(ctx, itemText(it), px + pw / 2, py + 160 + i * Math.min(110, (ph - 190) / Math.max(1, n)), { max: 15, size: 42, weight: 600, color: c.ink, hl: c.gold, alpha: appear(u, ts[i]), font: c.bf }));
      });
      const va = back(ramp(u, 0.5, 0.9)); if (va > 0) { ctx.save(); ctx.translate(W / 2, py + ph / 2); ctx.scale(va, va); window.FILM.shape(ctx, g => g.arc(0, 0, 62, 0, Math.PI * 2), c.gold, { stroke: null, style: UIS(c) }); ctx.fillStyle = c.bg; ctx.font = `900 48px ${c.nf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(s.vs || 'VS', 0, 2); ctx.restore(); }
    },
    // 测验：选择 / 判断 / 填空，右上角倒计时到揭晓，揭晓后正确项变绿、打勾，下面出解析
    quiz(ctx, s, u, len, c, W, H) {
      const Q = K.quiz; if (!Q) { block(ctx, '测验卡要 quiz 积木', W / 2, H / 2, { size: 44, color: '#c0392b', hl: '#c0392b' }); return; }
      const rev = s.at ?? Math.max(1.5, len - 2.5), opts = s.options, kind = Array.isArray(opts) ? 'choice' : typeof s.answer === 'boolean' ? 'tf' : 'blank';
      const ans = kind === 'choice' ? (typeof s.answer === 'string' ? 'ABCDEF'.indexOf(s.answer.toUpperCase()) : s.answer) : s.answer, pick = typeof s.pick === 'string' ? 'ABCDEF'.indexOf(s.pick.toUpperCase()) : s.pick;
      pill(ctx, s.tag || (kind === 'tf' ? '判断' : kind === 'blank' ? '填空' : '选一选'), 230, 120, c, appear(u, 0), { font: c.bf });
      if (u < rev + 0.4) { ctx.save(); ctx.globalAlpha *= 1 - sm(ramp(u, rev, rev + 0.4)); Q.timer(ctx, W / 2, 136, 44, rev, u); ctx.restore(); }   // 计时圈放在题目正上方：右上角常有风格卡的太阳、角框
      const r = kind === 'choice' ? Q.choice(ctx, W / 2, 200, W - 520, s.q || '', opts, { ans, pick, u, reveal: rev }) : kind === 'tf' ? Q.truefalse(ctx, W / 2, 260, W - 520, s.q || '', ans, { u, reveal: rev }) : Q.blank(ctx, W / 2, H * 0.42, s.q || '', ans, { u, reveal: rev });
      if (s.explain) block(ctx, s.explain, W / 2, Math.min(H - 250, r.bottom + 70), { max: 30, size: 36, weight: 600, color: c.dim, hl: c.gold, alpha: appear(u, rev + 0.6), font: c.bf });
    },
  };
  // ───────── 讲题字卡：原题卡、竖式、线段图 ─────────
  // 第 n 句旁白在这一幕里开始的秒数（写了 line 的地方用它对时；没写就用 at 或默认值）
  const lineAt = (shot, o, dflt) => { if (o == null) return dflt; if (typeof o === 'number') return o; if (o.at != null) return o.at; const ls = (window.FILM.linesOf && shot) ? window.FILM.linesOf(shot) : []; return o.line != null && ls[o.line - 1] ? ls[o.line - 1].a : dflt; };
  const OPTL = 'ABCDEF';
  const optIdx = v => (typeof v === 'string' ? OPTL.indexOf(v.trim().toUpperCase()) : v);
  // 题干排版：中文按字，连续的字母数字不拆；标点不打头；\n 换行。返回每个字（含 \n）的位置，和 [...str] 一一对应
  function layoutStem(ctx, str, maxW, size, lh) {
    const pos = []; let x = 0, y = 0;
    for (const t of String(str).match(/[A-Za-z0-9.%²³]+|[\s\S]/gu) || []) {   // [\s\S] 才认得 \n（“.” 不认，漏了就从换行处起每个字错一位）
      const tw = ctx.measureText(t).width;
      if (t === '\n') { x = 0; y += lh; pos.push([0, y, 0]); continue; }
      if (x + tw > maxW && x > 0 && !/^[，。、；：？！）”’%]/.test(t)) { x = 0; y += lh; }
      for (const ch of [...t]) { const cw = ctx.measureText(ch).width; pos.push([x, y, cw]); x += cw; }
    }
    return { pos, h: y + lh };
  }
  Object.assign(draw, {
    // 原题卡：src（出处）、stem（题干，\n 换行）、options、figure（题图，assets/…）、hl [{ w 词, line|at }]（划荧光笔）、
    // strike [{ i 选项, line|at, why 理由 }]（逐项排除）、answer { i, line|at }（圈出答案）、known、ask（已知、求两个框）、knownLine
    problem(ctx, s, u, len, c, W, H, shot) {
      const opts = s.options || [], fig = s.figure ? IMG[s.figure] : null, hasFig = fig && !fig.bad && fig.naturalWidth;
      const x0 = 150, cardW = W - 300, stemW = hasFig ? cardW * 0.6 : cardW, pad = 46, budget = H - 160 - 290 - (s.known || s.ask ? 120 : 0);
      const canTwo = opts.length > 1 && !(s.strike || []).some(q => q.why);   // 要写排除理由时一项一行，理由才放得下
      let size = s.size || ([...String(s.stem || '')].length < 60 ? 66 : 56), L, oh, two = false;
      ctx.save();
      for (;; size -= 2) {
        ctx.font = `600 ${size}px ${c.bf}`; L = layoutStem(ctx, s.stem || '', stemW - pad * 2, size, size * 1.6);
        two = canTwo && opts.every((o, i) => ctx.measureText(`${OPTL[i]}．${o}`).width <= (stemW - pad * 2) / 2 - size * 0.8);   // 按这个字号量实际宽度，放不进半栏就一项一行（按字数算会挤到右边那项上）
        oh = opts.length ? Math.ceil(opts.length / (two ? 2 : 1)) * size * 1.5 + size * 0.5 : 0; if (L.h + oh <= budget || size <= 30) break;
      }
      ctx.restore();
      const a0 = appear(u, 0, 0.4), cardH = pad * 1.2 + L.h + oh + pad * 0.6, y0 = 170;
      if (s.src) block(ctx, s.src, x0 + 10, y0 - 34, { max: 40, size: 28, weight: 700, color: c.gold, alpha: a0, align: 'left', font: c.bf });
      ctx.save(); ctx.globalAlpha *= a0; window.FILM.shape(ctx, g => rr(g, x0, y0, cardW, cardH, 22), c.chip || c.soft || '#FFFFFF', { stroke: rgba(c.ink, 0.18), lw: 2, style: UIS(c) }); ctx.restore();
      const X0 = x0 + pad, Y0 = y0 + pad * 1.2 + size * 0.5, chars = [...String(s.stem || '')], stemStr = chars.join('');
      for (const hl of s.hl || []) {   // 荧光笔：读到哪划到哪，从这个词的第一个字扫到最后一个字
        const i0 = stemStr.indexOf(hl.w); if (i0 < 0) continue; const n = [...hl.w].length, t = lineAt(shot, hl, 0.6), k = sm(ramp(u, t, t + 0.5)); if (k <= 0) continue;
        const ci = [...stemStr.slice(0, i0)].length, segs = {};
        for (let i = ci; i < ci + n && i < L.pos.length; i++) { const [px, py, cw] = L.pos[i]; (segs[py] = segs[py] || []).push([px, px + cw]); }
        const total = Object.values(segs).reduce((q, v) => q + (v[v.length - 1][1] - v[0][0]), 0); let left = total * k;
        for (const [py, v] of Object.entries(segs)) { const sx = v[0][0], ww = Math.min(v[v.length - 1][1] - sx, left); left -= ww; if (ww <= 0) break; ctx.save(); ctx.globalAlpha *= a0; ctx.fillStyle = hl.color || rgba(c.gold, 0.38); ctx.fillRect(X0 + sx - 4, Y0 + +py - size * 0.56, ww + 8, size * 1.12); ctx.restore(); }
      }
      ctx.save(); ctx.globalAlpha *= a0; ctx.font = `600 ${size}px ${c.bf}`; ctx.textBaseline = 'middle'; ctx.textAlign = 'left'; ctx.fillStyle = c.ink;
      chars.forEach((ch, i) => { if (ch !== '\n' && L.pos[i]) ctx.fillText(ch, X0 + L.pos[i][0], Y0 + L.pos[i][1]); }); ctx.restore();
      if (hasFig) { const fw = cardW - stemW - pad, fh = cardH - pad * 2, r = Math.min(fw / fig.naturalWidth, fh / fig.naturalHeight), w = fig.naturalWidth * r, h = fig.naturalHeight * r; ctx.save(); ctx.globalAlpha *= a0; ctx.drawImage(fig, x0 + stemW + (fw - w) / 2, y0 + (cardH - h) / 2, w, h); ctx.restore(); }
      // 选项：逐项排除（划掉、写理由），最后圈出答案
      const oy = Y0 + L.h + size * 0.2, colW = (stemW - pad * 2) / (two ? 2 : 1), ans = s.answer != null ? (typeof s.answer === 'object' ? s.answer : { i: s.answer }) : null, ansI = ans ? optIdx(ans.i) : -1, ka = ans ? sm(ramp(u, lineAt(shot, ans, len - 2), lineAt(shot, ans, len - 2) + 0.5)) : 0;
      opts.forEach((t, i) => {
        const ox = X0 + (two ? (i % 2) * colW : 0), yy = oy + (two ? Math.floor(i / 2) : i) * size * 1.5, ap = appear(u, s.optAt != null ? lineAt(shot, s.optAt, 0.3) + i * 0.15 : 0.3 + i * 0.1); if (ap <= 0) return;
        const st = (s.strike || []).find(q => optIdx(q.i) === i), ks = st ? sm(ramp(u, lineAt(shot, st, len), lineAt(shot, st, len) + 0.4)) : 0, txt = `${OPTL[i]}．${t}`, right = i === ansI && ka > 0;
        ctx.save(); ctx.globalAlpha *= ap * (1 - 0.55 * ks); ctx.font = `600 ${size}px ${c.bf}`; ctx.textBaseline = 'middle'; ctx.textAlign = 'left'; ctx.fillStyle = right ? (c.c3 || '#2F8F5B') : c.ink; ctx.fillText(txt, ox, yy); const tw = ctx.measureText(txt).width; ctx.restore();
        if (ks > 0) { ctx.save(); ctx.strokeStyle = '#D64541'; ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(ox - 6, yy + 2); ctx.lineTo(ox - 6 + (tw + 12) * ks, yy + 2); ctx.stroke(); ctx.restore();
          if (st.why) block(ctx, st.why, ox + tw + 24, yy + 2, { max: 30, size: Math.max(34, size * 0.62), weight: 600, color: '#D64541', alpha: sm(ramp(u, lineAt(shot, st, len) + 0.3, lineAt(shot, st, len) + 0.7)), align: 'left', font: c.bf }); }
        if (right) { ctx.save(); ctx.globalAlpha *= ka; ctx.strokeStyle = c.c3 || '#2F8F5B'; ctx.lineWidth = 5; ctx.beginPath(); ctx.ellipse(ox + tw / 2, yy, tw / 2 + 28, size * 0.82, -0.03, 0, Math.PI * 2 * ka); ctx.stroke(); ctx.restore(); }
      });
      if (ka > 0 && ansI >= 0) { ctx.save(); ctx.globalAlpha *= ka; ctx.translate(x0 + cardW - 130, y0 + cardH - 62); ctx.rotate(-0.12); ctx.strokeStyle = c.c3 || '#2F8F5B'; ctx.lineWidth = 5; rr(ctx, -82, -36, 164, 72, 12); ctx.stroke(); ctx.fillStyle = c.c3 || '#2F8F5B'; ctx.font = `900 40px ${c.bf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(`答案 ${OPTL[ansI]}`, 0, 2); ctx.restore(); }
      if (s.known || s.ask) { const kk = appear(u, lineAt(shot, s.knownLine != null ? { line: s.knownLine } : null, len * 0.6)), by = y0 + cardH + 70;
        [[s.known, '已知', c.c1 || c.gold], [s.ask, '求', c.c2 || c.gold]].forEach(([v, tag, colr], j) => { if (!v || kk <= 0) return; const t = Array.isArray(v) ? v.join('，') : v, bx = W / 2 + (j ? 30 : -30); pill(ctx, `${tag}：${t}`, bx + (j ? 1 : -1) * Math.min(420, 30 + [...t].length * 21), by, c, kk, { size: 36, fill: rgba(colr, 0.9), color: '#FFFFFF', font: c.bf }); }); }
    },
    // 竖式：op（+ - × ÷）、a、b、title（上方一行，默认写算式）、stepLine [第几句出第 1 步, …]（不写就在这一幕里均匀排开）、size
    column(ctx, s, u, len, c, W, H, shot) {
      const Kc = K.column; if (!Kc) { block(ctx, '竖式卡要 column 积木', W / 2, H / 2, { size: 44, color: '#c0392b', hl: '#c0392b' }); return; }
      let p; try { p = Kc.plan(s.op, s.a, s.b); } catch (e) { block(ctx, '竖式写错：' + e.message, W / 2, H / 2, { size: 44, color: '#c0392b', hl: '#c0392b' }); return; }
      const t0 = 1.0, t1 = Math.max(t0 + 0.5, len - 1.8), times = Array.from({ length: p.steps }, (_, i) => (s.stepLine && s.stepLine[i] != null ? lineAt(shot, { line: s.stepLine[i] }, t0) : t0 + (t1 - t0) * i / Math.max(1, p.steps)));
      let k = 0; times.forEach(t => { k += clamp((u - t) / 0.6); });
      const title = s.title || `${s.a} ${({ '*': '×', x: '×', '/': '÷' })[s.op] || s.op} ${s.b}`;
      block(ctx, title, W / 2, 140, { max: 24, size: 54, weight: c.tw, color: c.ink, hl: c.gold, alpha: appear(u, 0), font: c.tf });
      const size = s.size || Math.min(84, Math.floor(84 * Math.min(1, 560 / Kc.size(p, 84).h, 900 / Kc.size(p, 84).w))), dims = Kc.size(p, size);
      Kc.draw(ctx, W / 2, 230 + Math.max(0, (H - 470 - dims.h) / 2), p, k, { size });
    },
    // 线段图：title、rows [{ label, parts [{ v, text, hl, split, take, line }], total }]（各行同一比例、左端对齐）
    segments(ctx, s, u, len, c, W, H, shot) {
      const Ks = K.seg; if (!Ks) { block(ctx, '线段图卡要 segment 积木', W / 2, H / 2, { size: 44, color: '#c0392b', hl: '#c0392b' }); return; }
      const rows = s.rows || [], n = Ks.steps(rows), t0 = 0.8, t1 = Math.max(t0 + 0.5, len - 1.8); let idx = 0; const times = [];
      rows.forEach(r => (r.parts || []).forEach(p => { times.push(p.line != null || p.at != null ? lineAt(shot, p, t0) : t0 + (t1 - t0) * idx / Math.max(1, n)); idx++; }));
      let k = 0; times.forEach(t => { k += clamp((u - t) / 0.7); });
      if (s.title) block(ctx, s.title, W / 2, 140, { max: 26, size: 50, weight: c.tw, color: c.ink, hl: c.gold, alpha: appear(u, 0), font: c.tf });
      const gap = Math.min(190, (H - 520) / Math.max(1, rows.length - 1 || 1)), top = 330 + Math.max(0, (H - 560 - gap * (rows.length - 1)) / 2);
      Ks.draw(ctx, 380, top, W - 380 - 220, rows, k, { gap, size: 42, h: 16 });
      if (s.note) block(ctx, s.note, W / 2, H - 250, { max: 32, size: 36, weight: 600, color: c.dim, hl: c.gold, alpha: appear(u, len - 2.5), font: c.bf });
    },
  });
  // 拍点：每项出现的时刻（这一幕里的秒数）。全片写了 bpm 时卡到整片的拍子上（和配乐的鼓点对齐）
  function beatTimes(n, s, shot) {
    const beat = s.beat || 0.5, at0 = s.at0 ?? 0.3, bpm = window.FILM.TL.bpm;
    if (!bpm || !shot) return Array.from({ length: n }, (_, i) => at0 + i * beat);
    // 卡拍：间隔取整成整数拍，第一个落在 at0 之后的第一个拍点上（配乐的鼓点从片头起每拍一下）
    const B = 60 / bpm, A = shot.at || 0, step = Math.max(1, Math.round(beat / B)) * B, first = Math.ceil((A + Math.max(0.15, at0)) / B - 1e-6) * B - A;
    return Array.from({ length: n }, (_, i) => first + i * step);
  }

  // 图片：film.json 里图片字卡的 src 和全片 images 都在页面加载时预读（素材放 $F/assets/，写相对路径 assets/…）
  const IMG = {};
  function load(src) { if (!IMG[src]) { const im = new Image(); IMG[src] = im; window.FILM.ready(new Promise(res => { im.onload = res; im.onerror = () => { im.bad = true; res(); }; im.src = src; })); } return IMG[src]; }
  const TLs = window.FILM.TL;
  for (const sh of TLs.shots || []) if (sh.card && sh.card.type === 'image' && sh.card.src) load(sh.card.src);
  for (const sh of TLs.shots || []) if (sh.card && sh.card.type === 'problem' && sh.card.figure) load(sh.card.figure);
  for (const src of TLs.images || []) load(src);
  for (const sh of TLs.shots || []) if (sh.card && sh.card.type === 'photos') (sh.card.images || []).forEach(load);
  for (const sh of TLs.shots || []) if (sh.card && sh.card.type === 'screens') (sh.card.steps || []).forEach(st => st.img && load(st.img));
  for (const sh of TLs.shots || []) if (sh.card && sh.card.type === 'presenter' && sh.card.figure) load(sh.card.figure);
  draw.image = (ctx, s, u, len, c, W, H) => {
    const im = IMG[s.src];
    if (!im || im.bad || !im.naturalWidth) { block(ctx, '图片没读到：' + s.src, W / 2, H / 2, { size: 44, color: '#c0392b', hl: '#c0392b' }); return; }
    const kb = s.kb || [1, 1.06], z = kb[0] + (kb[1] - kb[0]) * sm(ramp(u, 0, len)), a = appear(u, 0.1, 0.5);
    // 版式：图在上方 90px 到字幕带（下面 200px）之间，有图注、出处时再让出 90px；图注、出处贴在图下面
    const capH = (s.caption || s.source) ? 90 : 0, top = 90, bottom = H - 200 - capH, bw = s.fit === 'cover' ? W : W - 220, bh = s.fit === 'cover' ? H : bottom - top;
    const r = s.fit === 'cover' ? Math.max(bw / im.naturalWidth, bh / im.naturalHeight) : Math.min(bw / im.naturalWidth, bh / im.naturalHeight);
    const w = im.naturalWidth * r * z, h = im.naturalHeight * r * z, cx = W / 2, cy = s.fit === 'cover' ? H / 2 : top + bh / 2;
    ctx.save(); ctx.globalAlpha = a;
    if (s.fit !== 'cover') { ctx.fillStyle = '#FFFDF8'; ctx.shadowColor = 'rgba(60,40,20,0.25)'; ctx.shadowBlur = 24; ctx.fillRect(cx - w / 2 - 16, cy - h / 2 - 16, w + 32, h + 32); ctx.shadowBlur = 0; }
    ctx.beginPath(); ctx.rect(s.fit === 'cover' ? 0 : cx - w / 2, s.fit === 'cover' ? 0 : cy - h / 2, s.fit === 'cover' ? W : w, s.fit === 'cover' ? H : h); ctx.clip();
    ctx.drawImage(im, cx - w / 2, cy - h / 2, w, h); ctx.restore();
    const below = s.fit === 'cover' ? H - 250 : top + bh / 2 + im.naturalHeight * r / 2 + 50;   // 图注放在图的下沿下面（按没推近时的大小算，推近时不跟着跑）
    if (s.caption) block(ctx, s.caption, W / 2, below, { max: 30, size: 38, weight: 600, color: c.ink, hl: c.gold, alpha: appear(u, 0.6), font: c.serif ? SERIF : FONT });
    if (s.source) block(ctx, s.source, W / 2, below + (s.caption ? 46 : 0), { max: 40, size: 26, weight: 500, color: c.dim, alpha: appear(u, 0.8) });
  };
  const bad = (ctx, msg, W, H) => block(ctx, msg, W / 2, H / 2, { size: 44, color: '#c0392b', hl: '#c0392b' });
  // 每一项从这一幕第几秒开始：写了 at 用 at；项数和句数一样时一句一项；不然在这一幕里均分
  const stepTimes = (n, s, shot, len, t0 = 0) => { const L = window.FILM.linesOf ? window.FILM.linesOf(shot) : []; if (Array.isArray(s.at) && s.at.length === n) return s.at; if (L.length === n) return L.map(l => l.a); return Array.from({ length: n }, (_, i) => t0 + i * (len - t0) / Math.max(1, n)); };
  const nowIdx = (ts, u) => { let i = 0; while (i < ts.length - 1 && u >= ts[i + 1]) i++; return i; };
  // 讲师卡：卡通讲师站在一边讲（配音带口型），另一边是板书：标题 + 要点一句一条（或一张图）。代替数字人口播
  draw.presenter = (ctx, s, u, len, c, W, H, shot) => {
    const PP = K.people; if (!PP) { bad(ctx, '讲师卡要 people 积木', W, H); return; }
    const right = s.side === 'right', px = right ? W - 300 : 300, bx0 = right ? 110 : 580, bx1 = right ? W - 580 : W - 110, by0 = 140, by1 = H - 250, items = s.items || [];
    const fig = s.figure ? IMG[s.figure] : null, hasFig = fig && !fig.bad && fig.naturalWidth, dark = s.board === 'dark';
    ctx.save(); ctx.globalAlpha *= appear(u, 0, 0.4); window.FILM.shape(ctx, g => rr(g, bx0, by0, bx1 - bx0, by1 - by0, 24), dark ? '#24392F' : (c.chip || c.soft || '#FFFFFF'), { stroke: rgba(c.ink, 0.18), lw: 2, style: UIS(c) }); ctx.restore();
    const ink = dark ? '#F2F1EA' : c.ink, hot = dark ? '#F4D35E' : c.gold;
    if (s.title) block(ctx, s.title, (bx0 + bx1) / 2, by0 + 72, { max: 20, size: 54, weight: c.tw || 800, color: ink, hl: hot, alpha: appear(u, 0.2), font: c.tf });
    const ts = stepTimes(items.length, s, shot, len, 0.6), top = by0 + (s.title ? 170 : 90), gap = Math.min(110, (by1 - top - 40) / Math.max(1, items.length));
    const iw = hasFig && items.length ? (bx1 - bx0) * 0.5 : bx1 - bx0, pos = [];
    items.forEach((it, i) => { const a = appear(u, ts[i], 0.45), y = top + i * gap + gap / 2, x = bx0 + 70; pos.push([x, y]); if (a <= 0) return;
      ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = hot; ctx.beginPath(); ctx.arc(x, y, 11, 0, Math.PI * 2); ctx.fill(); ctx.restore();
      block(ctx, it, x + 34, y, { max: Math.max(8, Math.floor((iw - 140) / 46)), size: 44, weight: 700, color: ink, hl: hot, alpha: a, align: 'left', font: c.bf }); });
    if (hasFig) { const ax = items.length ? (bx0 + bx1) / 2 + 20 : bx0 + 50, aw = items.length ? (bx1 - bx0) / 2 - 70 : bx1 - bx0 - 100, ah = by1 - top - 30, r = Math.min(aw / fig.naturalWidth, ah / fig.naturalHeight), w = fig.naturalWidth * r, h = fig.naturalHeight * r;
      ctx.save(); ctx.globalAlpha *= appear(u, 0.5); ctx.drawImage(fig, ax + (aw - w) / 2, top + (ah - h) / 2, w, h); ctx.restore(); }
    // 讲师：说话时按配音响度动嘴；新的一条刚出来时指向它，其余时候摊手讲
    const who = s.who || '', t = shot.at + u, fps = window.FILM.TL.fps || 30;
    const ln = (window.FILM.TL.subs || []).find(x => x.scene === shot.id && (x.who || '') === who && t >= x.a && t <= x.b);
    const mouth = ln ? (ln.env && ln.env.length ? ln.env[Math.min(ln.env.length - 1, Math.floor((t - ln.a) * fps))] || 0 : 0.3 + 0.3 * Math.sin(t * 17)) : 0;
    const fresh = items.findIndex((_, i) => u >= ts[i] && u < ts[i] + 1.3), o = { kind: 'adult', sex: 'girl', outfit: 'suit', glasses: true, ...(s.person || {}) };
    PP.person(ctx, px, H - 150, s.scale || 1.15, { ...o, facing: right ? -1 : 1, mood: o.mood || 'happy', mouth: Math.min(1, mouth * 1.6), blink: (Math.floor(u * 10) % 41 === 0) ? 1 : 0,
      pose: fresh >= 0 && pos[fresh] ? 'point' : (ln ? 'hands' : 'stand'), target: fresh >= 0 && pos[fresh] ? pos[fresh] : undefined, phase: u * 2 });
  };
  // 照片卡：用户给的照片一张接一张，慢推慢移（Ken Burns），转场 fade / cut / slide / flash（闪白）/ black（闪黑）/ ink（水墨晕开）/ fog（雾化）
  draw.photos = (ctx, s, u, len, c, W, H, shot) => {
    const ims = (s.images || []).map(src => IMG[src] || load(src)), n = ims.length; if (!n) return;
    const bpm = window.FILM.TL.bpm, ts = Array.isArray(s.at) ? s.at : (bpm && s.beat ? beatTimes(n, { beat: s.beat, at0: 0 }, shot) : stepTimes(n, s, shot, len));
    ts[0] = 0; const i = nowIdx(ts, u), fx = s.fx || 'fade', D = s.fxDur ?? 0.6;
    const paint = (idx, alpha = 1, off = 0, clip = null) => { const im = ims[idx]; if (!im || im.bad || !im.naturalWidth) { bad(ctx, '照片没读到：' + (s.images || [])[idx], W, H); return; }
      const t0 = ts[idx], t1 = idx < n - 1 ? ts[idx + 1] : len, k = sm(clamp((u - t0) / Math.max(1, t1 - t0 + D))), z = 1.03 + 0.08 * k, dx = (idx % 2 ? 1 : -1) * 36 * k;
      const r = Math.max(W / im.naturalWidth, H / im.naturalHeight) * z, w = im.naturalWidth * r, h = im.naturalHeight * r;
      ctx.save(); ctx.globalAlpha *= alpha; if (clip) { ctx.beginPath(); clip(ctx); ctx.clip(); } ctx.drawImage(im, (W - w) / 2 + dx + off, (H - h) / 2, w, h); ctx.restore(); };
    const k = i > 0 ? clamp((u - ts[i]) / D) : 1, e = sm(k);
    if (i === 0 || k >= 1 || fx === 'cut') paint(i);
    else if (fx === 'fade') { paint(i - 1); paint(i, e); }
    else if (fx === 'slide') { paint(i - 1, 1, -W * e); paint(i, 1, W * (1 - e)); }
    else if (fx === 'flash' || fx === 'black') { paint(k < 0.5 ? i - 1 : i); ctx.save(); ctx.globalAlpha *= 1 - Math.abs(k - 0.5) * 2; ctx.fillStyle = fx === 'flash' ? '#FFFFFF' : '#000000'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
    else if (fx === 'ink') { paint(i - 1); const r0 = Math.hypot(W, H) * e * 0.6, rnd = window.FILM.rng(i * 7 + 3); paint(i, 1, 0, g => { for (let q = 0; q < 9; q++) { const cx = W * (0.15 + 0.7 * rnd()), cy = H * (0.15 + 0.7 * rnd()), rad = r0 * (0.45 + 0.7 * rnd()); g.moveTo(cx + rad, cy); g.arc(cx, cy, rad, 0, Math.PI * 2); } }); }
    else if (fx === 'fog') { paint(i - 1, 1 - e); ctx.save(); ctx.filter = `blur(${Math.round(14 * (1 - e))}px)`; paint(i, e); ctx.restore(); ctx.save(); ctx.globalAlpha *= 0.45 * Math.sin(Math.PI * k); ctx.fillStyle = '#FFFFFF'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
    else paint(i);
    const cap = (s.captions || [])[i];
    if (cap) { const a = appear(u, ts[i] + 0.3); ctx.save(); ctx.globalAlpha *= a * 0.75; ctx.fillStyle = '#000000'; ctx.fillRect(0, H - 330, W, 92); ctx.restore(); block(ctx, cap, 150, H - 284, { max: 30, size: 44, weight: 800, color: '#FFFFFF', alpha: a, align: 'left', font: c.tf }); }
  };
  // 截图教程卡：用户给的每一步截图；光标移到要点的地方、点一下、框出来、推近看清，上方写“第 n 步”和这一步做什么
  draw.screens = (ctx, s, u, len, c, W, H, shot) => {
    const steps = s.steps || [], n = steps.length; if (!n) return;
    const ts = stepTimes(n, s, shot, len); ts[0] = 0;
    const i = nowIdx(ts, u), st = steps[i], im = IMG[st.img] || load(st.img), t0 = ts[i], t1 = i < n - 1 ? ts[i + 1] : len, q = (u - t0) / Math.max(0.8, t1 - t0);
    if (!im || im.bad || !im.naturalWidth) { bad(ctx, '截图没读到：' + st.img, W, H); return; }
    const top = 170, bottom = H - 230, aw = W - 240, ah = bottom - top, r = Math.min(aw / im.naturalWidth, ah / im.naturalHeight), w = im.naturalWidth * r, h = im.naturalHeight * r, ox = (W - w) / 2, oy = top + (ah - h) / 2;
    const P = ([x, y]) => [ox + x * r, oy + y * r], prev = i > 0 && steps[i - 1].click ? P(steps[i - 1].click) : [ox + w * 0.85, oy + h * 0.85];
    const zoomTo = st.zoom ?? (st.box ? 1.6 : 1), zk = 1 + (zoomTo - 1) * sm(clamp((q - 0.55) / 0.25)), focus = st.box ? P([st.box[0] + st.box[2] / 2, st.box[1] + st.box[3] / 2]) : st.click ? P(st.click) : [W / 2, (top + bottom) / 2];
    const mv = zoomTo > 1 ? (zk - 1) / (zoomTo - 1) : 0, fx2 = focus[0] + (W / 2 - focus[0]) * mv, fy2 = focus[1] + ((top + bottom) / 2 - focus[1]) * mv;
    ctx.save(); ctx.fillStyle = 'rgba(0,0,0,0.18)'; ctx.fillRect(ox - 10, oy - 6, w + 20, h + 22); ctx.beginPath(); ctx.rect(ox, oy, w, h); ctx.clip();
    ctx.translate(fx2, fy2); ctx.scale(zk, zk); ctx.translate(-focus[0], -focus[1]);
    ctx.drawImage(im, ox, oy, w, h);
    if (st.box) { const [bx, by] = P([st.box[0], st.box[1]]), bw = st.box[2] * r, bh = st.box[3] * r, a = sm(clamp((q - 0.42) / 0.12)); ctx.save(); ctx.globalAlpha *= a; ctx.strokeStyle = '#FF8A00'; ctx.lineWidth = 6 / zk; ctx.shadowColor = 'rgba(255,138,0,0.6)'; ctx.shadowBlur = 16; ctx.strokeRect(bx - 4, by - 4, bw + 8, bh + 8); ctx.restore(); }
    if (st.click) { const [cx, cy] = P(st.click), km = sm(clamp((q - 0.05) / 0.35)), x = prev[0] + (cx - prev[0]) * km, y = prev[1] + (cy - prev[1]) * km, rp = clamp((q - 0.42) / 0.2);
      if (rp > 0 && rp < 1) { ctx.save(); ctx.globalAlpha *= 1 - rp; ctx.strokeStyle = '#FF8A00'; ctx.lineWidth = 5 / zk; ctx.beginPath(); ctx.arc(cx, cy, 10 + 40 * rp, 0, Math.PI * 2); ctx.stroke(); ctx.restore(); }
      ctx.save(); ctx.translate(x, y); ctx.scale(1.6 / zk, 1.6 / zk); ctx.fillStyle = '#FFFFFF'; ctx.strokeStyle = '#111111'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, 26); ctx.lineTo(7, 20); ctx.lineTo(12, 31); ctx.lineTo(17, 29); ctx.lineTo(12, 18); ctx.lineTo(21, 18); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.restore(); }
    ctx.restore();
    const a = appear(u, t0, 0.3); pill(ctx, `第 ${i + 1} 步`, 230, 96, c, a, { size: 36, font: c.bf });
    if (st.text) block(ctx, st.text, 330, 96, { max: 30, size: 44, weight: 700, color: c.ink, hl: c.gold, alpha: a, align: 'left', font: c.bf });
  };
  // 歌词卡：一句一句亮，唱到哪、金色涂到哪（卡拉 OK）；下一句小字预告。times 每句从这一幕第几秒开始；全片写了 bpm 时可用 beats（每句几拍）
  draw.lyrics = (ctx, s, u, len, c, W, H) => {
    const items = s.items || [], n = items.length; if (!n) return;
    const bpm = window.FILM.TL.bpm, ts = s.times || (bpm && s.beats ? items.map((_, i) => (s.at0 || 0) + i * s.beats * 60 / bpm) : items.map((_, i) => i * len / n));
    let i = -1; for (let k = 0; k < n; k++) if (u >= ts[k]) i = k; if (i < 0) return;
    const t1 = i < n - 1 ? ts[i + 1] : len, k = clamp((u - ts[i]) / Math.max(0.3, (t1 - ts[i]) * 0.92)), size = s.size || 78, y = s.y ?? H * 0.6, a = appear(u, ts[i], 0.25), font = `800 ${size}px ${c.tf || FONT}`;
    ctx.save(); ctx.font = font; ctx.textBaseline = 'middle'; ctx.textAlign = 'left'; const text = items[i], tw = ctx.measureText(text).width, x0 = W / 2 - tw / 2;
    ctx.globalAlpha *= a; ctx.lineJoin = 'round'; ctx.lineWidth = 10; ctx.strokeStyle = rgba(c.bg || '#000000', 0.7); ctx.strokeText(text, x0, y);
    ctx.fillStyle = rgba(c.ink, 0.55); ctx.fillText(text, x0, y);
    ctx.save(); ctx.beginPath(); ctx.rect(x0 - 4, y - size, (tw + 8) * k, size * 2); ctx.clip(); ctx.fillStyle = c.gold; ctx.fillText(text, x0, y); ctx.restore();
    if (i < n - 1) { ctx.font = `700 ${Math.round(size * 0.6)}px ${c.tf || FONT}`; ctx.textAlign = 'center'; ctx.globalAlpha *= 0.6; ctx.fillStyle = c.ink; ctx.fillText(items[i + 1], W / 2, y + size * 1.15); }
    ctx.restore();
  };
  // 运行时调：画一张整屏字卡。shot = { card: { type, … }, len }
  function card(ctx, shot, u, theme = 'paper', W = 1920, H = 1080) {
    const c = col(theme), s = shot.card || {}, L = LK();
    background(ctx, c, W, H, theme); atmo(ctx, theme, (shot.at || 0) + u, W, H);
    if (L && theme === L.id && s.deco !== false) L.deco(ctx, theme, shot, u, shot.len, W, H, 'back');
    const f = draw[s.type];
    if (!f) { block(ctx, '没有这种字卡：' + s.type, W / 2, H / 2, { size: 48, color: '#c00', hl: '#c00' }); return; }
    f(ctx, s, u, shot.len, c, W, H, shot);
    if (L && theme === L.id && s.deco !== false) L.deco(ctx, theme, shot, u, shot.len, W, H, 'front');
  }
  // 自由画面幕的字幕（和地图、推导引擎同一位置、字号；plate 时垫暗底，压在画面上也看得清）
  function subtitle(ctx, line, t, theme = 'paper', { plate = false, dark = false, W = 1920, H = 1080 } = {}) {
    const c = col(theme), a = sm(ramp(t, line.a, line.a + 0.3)) * (1 - sm(ramp(t, line.b - 0.3, line.b)));
    if (a <= 0) return;
    const y = H - 134 + (1 - sm(ramp(t, line.a, line.a + 0.3))) * 8, size = 52, sf = c.sf || FONT;
    const text = line.who ? `${line.who}：${line.zh}` : (c.sub === 'quote' ? `「${line.zh}」` : line.zh);
    if (c.sub === 'lyric') { // 歌词动态字：粗黑大字，读到哪儿变色到哪儿（卡拉 OK）
      const k = clamp((t - line.a) / Math.max(0.3, line.b - line.a - 0.2)), plain = text.replace(/【|】/g, '');
      ctx.save(); ctx.globalAlpha *= a; ctx.font = `900 ${size * 1.1}px ${sf}`; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; const w = ctx.measureText(plain).width, x0 = W / 2 - w / 2;
      ctx.lineJoin = 'round'; ctx.lineWidth = 10; ctx.strokeStyle = c.bg; ctx.strokeText(plain, x0, y); ctx.fillStyle = c.dim; ctx.fillText(plain, x0, y);
      ctx.beginPath(); ctx.rect(x0 - 4, y - size, w * k + 4, size * 2); ctx.clip(); ctx.fillStyle = c.ink; ctx.fillText(plain, x0, y); ctx.restore(); return;
    }
    if (c.sub === 'tape') { // 手账拼贴：字写在一截半透明纸胶带上
      ctx.save(); ctx.font = `600 ${size * 0.9}px ${sf}`; const plain = text.replace(/【|】/g, ''), w = ctx.measureText(plain).width + size * 1.6, h = size * 1.5;
      ctx.globalAlpha *= a; ctx.translate(W / 2, y); ctx.rotate(-0.012); ctx.fillStyle = rgba(c.c4 || '#FBE7A1', 0.85); ctx.beginPath(); ctx.moveTo(-w / 2, -h / 2); for (let i = 0; i <= 6; i++) ctx.lineTo(-w / 2 + (i % 2 ? 6 : 0), -h / 2 + i * h / 6); ctx.lineTo(w / 2, h / 2); for (let i = 6; i >= 0; i--) ctx.lineTo(w / 2 - (i % 2 ? 6 : 0), -h / 2 + i * h / 6); ctx.closePath(); ctx.fill();
      ctx.fillStyle = c.ink; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(plain, 0, 2); ctx.restore(); return;
    }
    if (c.sub === 'rpg') { // 像素 RPG：底部对话框，角色台词带名牌
      const plain = (line.zh || '').replace(/【|】/g, ''), bx = 180, bw = W - 360, bh = 120, by = H - 200;
      ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = '#1A1C2C'; ctx.fillRect(bx, by, bw, bh); ctx.strokeStyle = '#F4F4F4'; ctx.lineWidth = 6; ctx.strokeRect(bx + 6, by + 6, bw - 12, bh - 12); ctx.lineWidth = 2; ctx.strokeRect(bx + 14, by + 14, bw - 28, bh - 28);
      if (line.who) { ctx.fillStyle = '#333C57'; ctx.fillRect(bx + 30, by - 46, line.who.length * 44 + 50, 52); ctx.strokeStyle = '#F4F4F4'; ctx.lineWidth = 4; ctx.strokeRect(bx + 32, by - 44, line.who.length * 44 + 46, 48); ctx.fillStyle = '#FFCD75'; ctx.font = `700 34px ${sf}`; ctx.textBaseline = 'middle'; ctx.fillText(line.who, bx + 54, by - 20); }
      const n = Math.max(1, Math.ceil(clamp((t - line.a) / Math.max(0.3, (line.b - line.a) * 0.7)) * plain.length)); ctx.fillStyle = '#F4F4F4'; ctx.font = `700 ${size * 0.84}px ${sf}`; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.fillText(plain.slice(0, n), bx + 50, by + bh / 2 + 2); ctx.restore(); return;
    }
    if (c.sub === 'mono' || c.sub === 'news') { // 软件界面：终端黑底等宽字带提示符；字幕新闻：深色条、左边一道黄色、白色粗字
      ctx.save(); const mono = c.sub === 'mono', f = mono ? (K.looks ? K.looks.FONTS.mono : sf) : sf, plain = (mono ? '> ' : '') + text.replace(/【|】/g, '');
      ctx.font = `${mono ? 600 : 700} ${size * (mono ? 0.86 : 0.92)}px ${f}`; const w = ctx.measureText(plain).width + size * 1.2, h = size * 1.5;
      ctx.globalAlpha *= a; ctx.fillStyle = mono ? 'rgba(12,13,16,0.86)' : 'rgba(10,14,20,0.82)'; rr(ctx, W / 2 - w / 2, y - h / 2, w, h, mono ? 10 : 4); ctx.fill();
      if (!mono) { ctx.fillStyle = c.gold; ctx.fillRect(W / 2 - w / 2, y - h / 2, 10, h); }
      ctx.fillStyle = mono ? '#E6E6E6' : '#FFFFFF'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(plain, W / 2 + (mono ? 0 : 5), y + 2);
      if (mono && Math.floor(t * 2) % 2 === 0) { ctx.fillStyle = '#5AF78E'; ctx.fillRect(W / 2 + w / 2 - size * 0.55, y - size * 0.4, size * 0.38, size * 0.8); }
      ctx.restore(); return;
    }
    if (c.sub === 'capsule') { // 方块小人绘本：白色胶囊底、手写字
      ctx.save(); ctx.font = `600 ${size}px ${sf}`; const plain = text.replace(/【|】/g, ''), w = ctx.measureText(plain).width + size * 1.4, h = size * 1.55;
      ctx.globalAlpha *= a * 0.92; ctx.fillStyle = '#FBF5EA'; ctx.shadowColor = 'rgba(0,0,0,0.3)'; ctx.shadowBlur = 14; ctx.shadowOffsetY = 4; rr(ctx, W / 2 - w / 2, y - h / 2, w, h, h / 2); ctx.fill(); ctx.restore();
      richLine(ctx, wrap(text, 40)[0] || [], W / 2, y + 2, { size, weight: 600, color: '#2A2A38', hl: c.c1 || c.gold, alpha: a, font: sf });
      return;
    }
    if (plate) {
      const g = ctx.createLinearGradient(0, y - size * 1.6, 0, y + size * 1.1);
      g.addColorStop(0, 'rgba(8,8,12,0)'); g.addColorStop(0.3, 'rgba(8,8,12,0.55)'); g.addColorStop(0.7, 'rgba(8,8,12,0.55)'); g.addColorStop(1, 'rgba(8,8,12,0)');
      ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = g; ctx.fillRect(0, y - size * 1.6, W, size * 2.7); ctx.restore();
    }
    const toks = wrap(text, 40)[0] || [];
    const light = plate || dark;   // 垫了暗底或画面本身暗：浅色字
    if (!plate) { // 不垫底时给字描一圈和背景反差的边，压在画面上也看得清
      ctx.save(); ctx.globalAlpha = a * 0.9; ctx.font = `500 ${size}px ${sf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.lineJoin = 'round'; ctx.lineWidth = 10; ctx.strokeStyle = dark ? 'rgba(10,10,14,0.85)' : c.bg; ctx.strokeText(toks.map(t => t.replace(/^【|】$/g, '')).join(''), W / 2, y); ctx.restore();
    }
    richLine(ctx, toks, W / 2, y, { size, weight: 500, color: light ? '#F4F1EA' : c.ink, hl: light ? '#F2D08A' : c.gold, alpha: a, font: sf });
  }
  K.shots = { card, subtitle, wrap, block, richLine, big, pill, rr, THEMES, col, atmo, beatTimes, SERIF, img: src => IMG[src] || load(src), bg: (ctx, theme = 'paper', W = 1920, H = 1080) => ctx.drawImage(paperBG(theme, W, H), 0, 0) };
})();
