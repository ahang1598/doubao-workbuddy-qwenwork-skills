// 自由画面片子的页面运行时：读时间轴、建 1920×1080 输出画布、给渲染工具留接口。
// 片子脚本只要写 FILM.draw = t => { … 在 FILM.ctx 上画第 t 秒 … }，画面只由 t 决定（多进程逐帧渲染要求）。
// 给工具的接口：__ready（素材加载完）、__frame(t)（一帧的图）、__timeline、__meta()、__contact(…)（拼板）、__motion(…)（运动量，查画面停住）。
(function () {
  const TL = JSON.parse(document.getElementById('timeline').textContent);
  const W = TL.width || 1920, H = TL.height || 1080;
  // 字幕列表：时间轴里有 lines（engine/audio.mjs 的 lineup 排出来的）就转成拼板要的 subs
  TL.subs = TL.subs || (TL.lines || []).map(l => Array.isArray(l) ? { a: l[0], b: l[0] + l[1], zh: l[2] } : { a: l.at, b: l.at + l.len, zh: l.text });
  const out = document.createElement('canvas');
  out.width = W; out.height = H;
  out.style.cssText = 'width:100vw;height:56.25vw;display:block';
  document.body.style.margin = '0';
  document.body.style.background = '#000';
  document.body.appendChild(out);
  const ctx = out.getContext('2d', { willReadFrequently: true });
  const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
  const lerp = (a, b, u) => a + (b - a) * u;
  const sm = u => { u = clamp(u); return u * u * (3 - 2 * u); };
  const ramp = (t, a, b) => clamp((t - a) / (b - a));
  const eio = u => { u = clamp(u); return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; };
  const eout = u => { u = clamp(u); return 1 - Math.pow(1 - u, 3); };
  const back = u => { u = clamp(u); const c = 1.70158; return 1 + (c + 1) * Math.pow(u - 1, 3) + c * Math.pow(u - 1, 2); };
  const tri = x => { x -= Math.floor(x); return x < 0.5 ? 2 * x : 2 - 2 * x; };   // 三角波 0→1→0，匀速来回
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const FONT = '"PingFang SC","Noto Sans CJK SC","Source Han Sans SC","Microsoft YaHei",sans-serif';
  function text(str, x, y, { size = 40, weight = 600, color = '#fff', align = 'center', base = 'middle', alpha = 1, shadow = 0.5, stroke = 0, strokeColor = 'rgba(0,0,0,0.6)', font = FONT } = {}) {
    if (alpha <= 0) return;
    // 透明度和外层相乘：场景里整组淡入淡出时字跟着淡（11-03 查出：这句注释曾把下面的对齐、基线也注释掉了，1102b–1103a 的 FILM.text 不居中）
    ctx.save(); ctx.globalAlpha *= alpha; ctx.font = `${weight} ${size}px ${font}`; ctx.textAlign = align; ctx.textBaseline = base;
    if (shadow) { ctx.shadowColor = `rgba(0,0,0,${shadow})`; ctx.shadowBlur = size * 0.35; ctx.shadowOffsetY = size * 0.06; }
    if (stroke) { ctx.lineJoin = 'round'; ctx.lineWidth = stroke; ctx.strokeStyle = strokeColor; ctx.strokeText(str, x, y); }
    ctx.fillStyle = color; ctx.fillText(str, x, y); ctx.restore();
  }
  const READY = [];
  // 安全区（EBU R95 图文安全区，四边各留 5%）：文字和要看清的东西放在这个框里，check 会查出框的字
  const SAFE = { x0: Math.round(W * 0.05), y0: Math.round(H * 0.05), x1: W - Math.round(W * 0.05), y1: H - Math.round(H * 0.05) };
  // 颜色小工具：rgba(hex, a) 加透明度、mix(a, b, k) 两色混合、shade(hex, k) 变暗（k<1）或提亮（k>1）
  const hex3 = h => { const n = parseInt(String(h).slice(1, 7), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
  const rgba = (h, a = 1) => { if (!/^#/.test(h)) return h; const [r, g, b] = hex3(h); return `rgba(${r},${g},${b},${a})`; };
  const mix = (a, b, k) => { const A = hex3(a), B = hex3(b); return '#' + A.map((x, i) => Math.round(x + (B[i] - x) * k).toString(16).padStart(2, '0')).join(''); };
  const shade = (h, k) => '#' + hex3(h).map(x => Math.max(0, Math.min(255, Math.round(k < 1 ? x * k : x + (255 - x) * (k - 1)))).toString(16).padStart(2, '0')).join('');
  // 风格卡（film.json 的 look）：TL.lookDef 是 kits/looks.json 里的那张卡（已并上用户的覆盖），没写 look 时为 null
  const LOOK = TL.lookDef || null;
  // 按风格卡的“画法”画一个形状：pathFn 只描路径（beginPath 之后的 moveTo/lineTo/arc…），fill 是填色。
  //   flat 平涂加一圈深一点的细边；paper 剪纸（无描边、往下投一层软影）；line 发光线框（细亮线 + 半透明填色）；glow 平涂加光晕；ink 平涂加墨色细边
  //   sketch 白描（只有细线，几乎不填色）；woodcut 版画（平涂 + 斜刻线 + 粗黑边）；watercolor 水彩（几层半透明叠色、边缘积色）；
  //   soft3d 软 3D 卡通（亮面到暗面的渐变、高光、软投影）；comic 漫画（粗黑描边 + 暗部网点）
  // 积木都用它画主体，换风格卡时人物、图标、器材自动换画法。opts：{ stroke 描边色, lw 线宽, style 强制某种画法, alpha }
  // 路径的大致范围（不真画）：给渐变、刻线、网点定位用
  function bboxOf(pathFn) {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; const pt = (x, y, r = 0) => { x0 = Math.min(x0, x - r); y0 = Math.min(y0, y - r); x1 = Math.max(x1, x + r); y1 = Math.max(y1, y + r); };
    const px = { beginPath() {}, closePath() {}, moveTo: pt, lineTo: pt, arc: (x, y, r) => pt(x, y, r), ellipse: (x, y, rx, ry) => pt(x, y, Math.max(rx, ry)), rect: (x, y, w, h) => { pt(x, y); pt(x + w, y + h); }, roundRect: (x, y, w, h) => { pt(x, y); pt(x + w, y + h); },
      arcTo: (a, b, c2, d) => { pt(a, b); pt(c2, d); }, quadraticCurveTo: (a, b, c2, d) => { pt(a, b); pt(c2, d); }, bezierCurveTo: (a, b, c2, d, e, f) => { pt(a, b); pt(c2, d); pt(e, f); } };
    try { pathFn(px); } catch (e) { return null; }
    return isFinite(x0) ? { x0, y0, x1, y1, w: x1 - x0, h: y1 - y0 } : null;
  }
  function shape(c, pathFn, fill, o = {}) {
    const st = o.style || ((LOOK && LOOK.style) === 'silhouette' ? 'flat' : (LOOK && LOOK.style)) || 'flat', lw = o.lw ?? 3;   // 剪影只给点名要它的积木（人物、自然），流程框、气泡这些继承到剪影时按平涂画
    c.save(); if (o.alpha != null) c.globalAlpha *= o.alpha;
    c.beginPath(); pathFn(c);
    const hasFill = fill && fill !== 'none' && typeof fill === 'string';
    if (st === 'line') {
      const line = o.stroke || (LOOK && LOOK.pal.line) || fill;
      if (fill && fill !== 'none') { c.fillStyle = rgba(fill, 0.16); c.fill(); }
      c.shadowColor = rgba(line, 0.85); c.shadowBlur = 14; c.strokeStyle = line; c.lineWidth = lw * 0.9; c.lineJoin = 'round'; c.stroke();
      c.shadowBlur = 0; c.strokeStyle = rgba('#FFFFFF', 0.55); c.lineWidth = Math.max(1, lw * 0.3); c.stroke();
    } else if (st === 'sketch') {
      const line = o.stroke || (LOOK && (LOOK.pal.line || LOOK.pal.ink)) || '#222222';
      if (hasFill) { c.fillStyle = rgba(fill, 0.12); c.fill(); }
      c.strokeStyle = line; c.lineWidth = Math.max(1.6, lw * 0.75); c.lineJoin = 'round'; c.lineCap = 'round'; c.stroke();
    } else if (st === 'woodcut' || st === 'comic') {
      const ink = st === 'woodcut' ? ((LOOK && LOOK.pal.line) || '#1A0E0A') : '#121212';
      if (hasFill) { c.fillStyle = fill; c.fill(); }
      const b = bboxOf(pathFn);
      if (b && hasFill && b.w > 6 && b.h > 6) {
        c.save(); c.clip();
        if (st === 'woodcut') { c.strokeStyle = rgba(ink, 0.32); c.lineWidth = Math.max(1.2, Math.min(b.w, b.h) / 60); const sp = Math.max(6, Math.min(b.w, b.h) / 14); c.beginPath(); for (let k = -b.h; k < b.w + b.h; k += sp) { c.moveTo(b.x0 + k, b.y1); c.lineTo(b.x0 + k + b.h * 0.6, b.y0); } c.stroke(); }
        else { c.fillStyle = rgba(ink, 0.28); const sp = Math.max(6, Math.min(b.w, b.h) / 12); for (let yy = b.y0; yy <= b.y1; yy += sp) for (let xx = b.x0 + ((yy / sp) % 2) * sp / 2; xx <= b.x1; xx += sp) { const k = ((xx - b.x0) / b.w + (yy - b.y0) / b.h) / 2; if (k < 0.5) continue; c.beginPath(); c.arc(xx, yy, sp * 0.32 * (k - 0.4) * 1.6, 0, Math.PI * 2); c.fill(); } }
        c.restore();
      }
      c.beginPath(); pathFn(c); c.strokeStyle = o.stroke || ink; c.lineWidth = lw * (st === 'comic' ? 1.9 : 1.4); c.lineJoin = 'round'; c.stroke();
    } else if (st === 'watercolor') {
      if (hasFill) {
        c.globalAlpha *= 0.62; c.fillStyle = fill; c.fill();
        for (const [dx, dy, a] of [[2.5, 1.5, 0.35], [-2, 2.5, 0.25]]) { c.save(); c.translate(dx, dy); c.globalAlpha *= a; c.beginPath(); pathFn(c); c.fill(); c.restore(); }
        c.beginPath(); pathFn(c); c.strokeStyle = rgba(shade(/^#/.test(fill) ? fill : '#888888', 0.7), 0.55); c.lineWidth = Math.max(1.5, lw * 0.8); c.lineJoin = 'round'; c.stroke();
      } else if (o.stroke) { c.strokeStyle = rgba(o.stroke, 0.75); c.lineWidth = lw; c.stroke(); }
    } else if (st === 'outline') {
      // outline：同色描边加淡填（Manim 那样，一个形状一种颜色，细线清楚）
      const sk = o.stroke || (hasFill && /^#/.test(fill) ? fill : (LOOK && LOOK.pal.line) || '#FFFFFF');
      if (hasFill) { c.fillStyle = /^#/.test(fill) ? rgba(fill, 0.22) : fill; c.fill(); }
      c.strokeStyle = sk; c.lineWidth = Math.max(2, lw); c.lineJoin = 'round'; c.lineCap = 'round'; c.stroke();
    } else if (st === 'solid' || st === 'silhouette') {
      // solid：只填色不描边（扁平插画）；silhouette：一律填成剪影色（pal.line），只靠外形说话
      const f = st === 'silhouette' ? ((LOOK && (LOOK.pal.line || LOOK.pal.ink)) || '#1A1420') : fill;
      if (f && f !== 'none') { c.fillStyle = f; c.fill(); } else if (o.stroke) { c.strokeStyle = o.stroke; c.lineWidth = lw; c.stroke(); }
    } else if (st === 'soft3d') {
      const b = bboxOf(pathFn);
      c.shadowColor = 'rgba(30,20,40,0.28)'; c.shadowBlur = 18; c.shadowOffsetY = 9;
      if (hasFill && b && /^#/.test(fill)) { const g = c.createLinearGradient(b.x0, b.y0, b.x0 + b.w * 0.35, b.y1); g.addColorStop(0, shade(fill, 1.22)); g.addColorStop(0.5, fill); g.addColorStop(1, shade(fill, 0.74)); c.fillStyle = g; } else if (hasFill) c.fillStyle = fill;
      if (hasFill) c.fill();
      c.shadowColor = 'transparent'; c.shadowBlur = 0; c.shadowOffsetY = 0;
      if (hasFill && b && b.w > 8 && b.h > 8) { c.save(); c.clip(); const hx = b.x0 + b.w * 0.32, hy = b.y0 + b.h * 0.24, hr = Math.min(b.w, b.h) * 0.42, hg = c.createRadialGradient(hx, hy, 0, hx, hy, hr); hg.addColorStop(0, 'rgba(255,255,255,0.45)'); hg.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = hg; c.fillRect(b.x0, b.y0, b.w, b.h); c.restore(); }
      if (o.stroke) { c.strokeStyle = o.stroke; c.lineWidth = lw; c.stroke(); }
    } else {
      if (st === 'paper') { c.shadowColor = 'rgba(40,25,20,0.28)'; c.shadowBlur = 10; c.shadowOffsetY = 5; }
      else if (st === 'glow') { c.shadowColor = rgba(fill, 0.7); c.shadowBlur = 22; }
      if (fill && fill !== 'none') { c.fillStyle = fill; c.fill(); }
      c.shadowColor = 'transparent'; c.shadowBlur = 0; c.shadowOffsetY = 0;
      const sk = o.stroke === undefined ? (st === 'flat' && fill && fill !== 'none' && /^#/.test(fill) ? shade(fill, 0.72) : st === 'ink' ? '#2B2420' : null) : o.stroke;
      if (sk) { c.strokeStyle = sk; c.lineWidth = lw; c.lineJoin = 'round'; c.stroke(); }
    }
    c.restore();
  }
  window.FILM = { TL, W, H, out, ctx, clamp, lerp, sm, ramp, eio, eout, back, tri, rng, text, FONT, SAFE, rgba, mix, shade, shape, look: LOOK, ready: p => READY.push(p), draw: () => {} };
  // 当前配色：{ bg, ink, dim, gold（强调色）, soft, chip, line, c1–c4 … }，跟着 look / theme / palette 走；自由画面取色都从这里拿
  FILM.col = () => window.KIT.shots.col(FILM.theme);
  // 积木发现调用写错（比如图标名没写）时记一条，check 会列出来；同一条只记一次
  const WARNS = new Map();
  FILM.warn = (key, msg) => { if (!WARNS.has(key)) WARNS.set(key, msg); };
  window.__warns = () => [...WARNS.values()];
  // 统一剧本（film.json）出来的页面：时间轴里有 shots（这一页要画的幕，at/len 是本页里的秒数）。
  // 字卡幕（kind: card）由 kits/shots.js 直接画；自由画面幕要在场景脚本里登记 FILM.scene('幕名', (u, shot) => { … })，u 是这一幕里的秒数。
  // 运行时负责：铺主题底色、调用这一幕、首尾各 0.3 秒淡入淡出、画字幕（自由画面幕默认垫暗底）。
  const SCENES = {};
  FILM.scene = (id, fn) => { SCENES[id] = fn; };
  // 这一幕的每句话：[{ a, b, zh, who }]，a、b 是这一幕里的秒数（动作照着对齐：说到哪、画面做到哪）
  FILM.linesOf = shot => (TL.subs || []).filter(l => l.scene === shot.id).map(l => ({ a: l.a - shot.at, b: l.b - shot.at, zh: l.zh, who: l.who }));
  // 角色 who 在这一幕第 u 秒嘴张多大（0–1，按配音响度）；不在说话时是 0
  FILM.mouth = (shot, who, u) => {
    const t = shot.at + u, l = (TL.subs || []).find(x => x.scene === shot.id && x.who === who && t >= x.a && t <= x.b);
    return l && l.env ? l.env[Math.floor((t - l.a) * (TL.fps || 30))] || 0 : 0;
  };
  if (Array.isArray(TL.shots) && TL.shots.length) {
    FILM.theme = (LOOK && LOOK.id) || TL.theme || 'paper';   // 有风格卡时用风格卡的名字取色（KIT.shots.col），地图、推导引擎用 TL.theme（风格卡的基底主题）
    const shotAt = t => TL.shots.find(s => t >= s.at && t < s.at + s.len) || (t < TL.shots[0].at ? TL.shots[0] : TL.shots[TL.shots.length - 1]);
    FILM.draw = t => {
      const s = shotAt(t), u = t - s.at;
      ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; ctx.shadowBlur = 0;
      window.KIT.shots.bg(ctx, FILM.theme, W, H);   // 和地图、推导镜头同一种底纹
      if (s.kind !== 'card') window.KIT.shots.atmo(ctx, FILM.theme, t, W, H);   // 电影感暗场的光斑和微尘（别的主题没有）
      // 活停：画面内容缓慢推拉（字幕、淡入淡出不跟着动），24 秒一个来回、最多推近 drift（默认 3%），同时左右挪一点，任何时刻都在动，
      // 不会出现“只换字幕、画面僵住”。film.json 全片写 "drift": 0 关掉；某一幕写 "drift": 0 只关这一幕（比如要和上下幕严丝合缝对位的图）
      const dz = s.drift ?? TL.drift ?? 0.03;
      if (dz) { const z = 1 + dz * tri(u / 24), px = dz * 400 * (tri(u / 24 + 0.25) - 0.5); ctx.save(); ctx.translate(W / 2 + px, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2); }
      FILM.__drift = dz ? ctx.getTransform() : null;   // 体检查安全区时去掉推拉：缓慢推近 3% 让贴边的字暂时多出去十几像素，不算出界
      if (s.kind === 'card') window.KIT.shots.card(ctx, s, u, FILM.theme, W, H);
      else if (SCENES[s.id]) { ctx.save(); SCENES[s.id](u, s); ctx.restore(); }
      else text(`缺少画面：FILM.scene('${s.id}', …)`, W / 2, H / 2, { size: 56, color: '#c0392b', shadow: 0 });
      if (dz) ctx.restore();
      FILM.__drift = null;
      ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1;
      if (TL.style && window.KIT.brush && s.brush !== false) window.KIT.brush.apply(ctx, W, H, t, TL.style);   // 画风滤镜（梵高等），字幕不过滤镜
      const fin = s.fadeIn ?? 0.3, fout = s.fadeOut ?? 0.3;
      const k = Math.max(fin ? 1 - clamp(u / fin) : 0, fout ? 1 - clamp((s.len - u) / fout) : 0);
      if (k > 0) { ctx.save(); ctx.globalAlpha = k; window.KIT.shots.bg(ctx, FILM.theme, W, H); ctx.restore(); }   // 淡到底纹，和别的镜头接得上
      if (s.subs !== false && !TL.vertical) {   // 竖屏时字幕不画在中间的画面里，合成时画在下面（vcompose）
        const on = (TL.subs || []).filter(l => t >= l.a && t <= l.b);
        let dark = false;
        if (on.length && s.kind !== 'card') { // 字幕那一条的亮度：画面暗就换浅色字、深色描边
          const d = ctx.getImageData(W / 2 - 400, H - 160, 800, 50).data; let sum = 0;
          for (let i = 0; i < d.length; i += 16) sum += 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
          dark = sum / (d.length / 16) / 255 < 0.45;
        }
        for (const l of on) window.KIT.shots.subtitle(ctx, l, t, FILM.theme, { plate: s.plate === true, dark, W, H });
      }
    };
    window.__shots = () => TL.shots.map(s => ({ id: s.id, kind: s.kind, at: s.at, len: s.len, missing: s.kind !== 'card' && !SCENES[s.id] }));
  }
  window.__timeline = TL;
  window.__ready = new Promise(res => window.addEventListener('load', () => Promise.all(READY).then(() => res(true))));
  // 竖屏（film.json 写 "aspect": "9:16"）：中间的画面照常按 1920×1080 画，再合成 1080×1920：上面片名、中间画面、下面大字幕
  const VW = 1080, VH = 1920, vout = TL.vertical ? document.createElement('canvas') : null; if (vout) { vout.width = VW; vout.height = VH; }
  function vcompose(t) {
    const g = vout.getContext('2d'), c = FILM.col ? FILM.col() : { bg: '#111111', ink: '#FFFFFF', dim: '#AAAAAA', gold: '#F2C14E' }, K2 = window.KIT;
    g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.filter = 'none';
    if (K2.shots && K2.shots.bg) K2.shots.bg(g, FILM.theme, VW, VH); else { g.fillStyle = c.bg; g.fillRect(0, 0, VW, VH); }
    const tf = c.tf || FONT, sf = c.sf || FONT, sh = Math.round(VW * H / W), sy = 520;
    if (K2.shots && K2.shots.block) { K2.shots.block(g, TL.title || '', VW / 2, 300, { max: 11, size: 84, weight: c.tw || 800, color: c.ink, hl: c.gold, font: tf }); if (TL.vtag) K2.shots.block(g, TL.vtag, VW / 2, 420, { max: 18, size: 40, weight: 600, color: c.dim, font: c.bf || FONT }); }
    g.save(); g.shadowColor = 'rgba(0,0,0,0.28)'; g.shadowBlur = 30; g.shadowOffsetY = 10; g.fillStyle = c.bg; g.fillRect(0, sy, VW, sh); g.restore(); g.drawImage(out, 0, sy, VW, sh);
    const on = (TL.subs || []).filter(l => t >= l.a && t <= l.b);
    for (const l of on) {
      const a = clamp((t - l.a) / 0.25) * clamp((l.b - t) / 0.25), text = (l.who ? `${l.who}：` : '') + (l.zh || '').replace(/【|】/g, ''), lines = K2.shots ? K2.shots.wrap(text, 13).map(x => x.join('')) : [text];
      g.save(); g.globalAlpha = a; g.font = `700 64px ${sf}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
      lines.slice(0, 3).forEach((ln, i) => { const y = sy + sh + 210 + i * 86 - (lines.length - 1) * 43; g.lineWidth = 10; g.strokeStyle = c.bg; g.strokeText(ln, VW / 2, y); g.fillStyle = c.ink; g.fillText(ln, VW / 2, y); });
      g.restore();
    }
    return vout;
  }
  window.__frame = (t, type = 'image/jpeg', q = 0.92) => { FILM.draw(t); return (vout ? vcompose(t) : out).toDataURL(type, q); };
  window.__meta = () => ({ size: vout ? [VW, VH] : [W, H], duration: TL.duration, fps: TL.fps || 30 });
  // 拼板：times 每个时刻一格，cols 列，每格宽 tw；格子下面写时刻和这句字幕
  window.__contact = (times, cols, tw, labels = []) => {
    const th = Math.round(tw * (vout ? VH / VW : H / W)), cap = 34, rows = Math.ceil(times.length / cols);
    const c = document.createElement('canvas'); c.width = cols * tw; c.height = rows * (th + cap); const g = c.getContext('2d');
    g.fillStyle = '#111'; g.fillRect(0, 0, c.width, c.height);
    times.forEach((t, i) => {
      FILM.draw(t); const x = (i % cols) * tw, y = Math.floor(i / cols) * (th + cap);
      g.drawImage(vout ? vcompose(t) : out, x, y, tw, th);
      g.fillStyle = '#fff'; g.font = `600 18px ${FONT}`; g.textBaseline = 'middle';
      g.fillText(`${t.toFixed(1)}s ${(labels[i] || '').slice(0, 22)}`, x + 8, y + th + cap / 2, tw - 16);
    });
    return c.toDataURL('image/jpeg', 0.85);
  };
  // 运动量：每 step 秒取一帧缩成 96×54 灰度，和上一帧比平均差（0–255）。连续很小的一段就是“画面停住”
  window.__motion = (step = 0.5, from = 0, to = TL.duration) => {
    const c = document.createElement('canvas'); c.width = 96; c.height = 54; const g = c.getContext('2d', { willReadFrequently: true });
    let prev = null; const outv = [];
    for (let t = from; t <= to + 1e-6; t += step) {
      FILM.draw(t); g.drawImage(out, 0, 0, 96, 54); const d = g.getImageData(0, 0, 96, 54).data, cur = new Float32Array(96 * 54);
      for (let i = 0; i < cur.length; i++) cur[i] = (d[i * 4] + d[i * 4 + 1] + d[i * 4 + 2]) / 3;
      if (prev) { let s = 0; for (let i = 0; i < cur.length; i++) s += Math.abs(cur[i] - prev[i]); outv.push([+t.toFixed(2), +(s / cur.length).toFixed(2)]); }
      prev = cur;
    }
    return outv;
  };
  // 直接用浏览器打开时循环预览
  window.__ready.then(() => {
    if (navigator.webdriver || /Headless/.test(navigator.userAgent)) return;
    const t0 = performance.now();
    const loop = () => { FILM.draw(((performance.now() - t0) / 1000) % TL.duration); requestAnimationFrame(loop); };
    loop();
  });
})();
