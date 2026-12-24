// 积木：像素游戏（普通脚本，挂在 window.KIT.pixel）。像素小人和道具、地图块、像素字、RPG 对话框、血条经验条、命令菜单、关卡横幅。
// 配像素 RPG 风格卡（look: "pixel"，整帧带像素滤镜）最像；别的卡里当“闯关、复习、成长”的小游戏界面也行。只由时间决定。
//   sprite(ctx, name, x, y, s, o)      像素图（(x, y) 中心，s 每个像素格多大）：name 'hero'（勇者，o.walk 走路帧）/'slime'/'chest'（o.open）/'coin'/'heart'/'key'/'tree'/'house'/'star'/'sword'/'potion'/'flag'；o { t（跳动）, flip }
//   ptext(ctx, str, x, y, o)           像素字（先小字再放大，不抹边）：o { size（最终字号）, color, align, shadow }
//   dialog(ctx, x, y, w, h, text, u, o)  RPG 对话框：o { name（名牌）, t0, cps（每秒几个字）, portrait（像素图名，画在左边）, color }；字打完右下角闪 ▼
//   bar(ctx, x, y, w, k, o)            血条、经验条：k 0–1；o { label 'HP', color, max, value }
//   menu(ctx, x, y, items, sel, o)     命令菜单：sel 当前选中第几项（▶ 指着）；o { w, title }
//   banner(ctx, text, u, o)            关卡横幅（“第 1 关”“LEVEL UP!”从左扫进来）：o { t0, color, sub }
//   tiles(ctx, x, y, map, s, o)        地图块：map 字符串数组，. 草 ~ 水 = 路 # 墙 T 树 H 房；s 每块多大
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, lerp, sm, ramp, back } = F;
  const C = () => F.col();
  const MONO = '"SF Mono","Menlo","Noto Sans Mono CJK SC","PingFang SC",monospace';
  // 像素图：每行一个字符串，字符对应调色板（. 透明）
  const PAL = { k: '#1A1C2C', w: '#F4F4F4', r: '#B13E53', o: '#EF7D57', y: '#FFCD75', g: '#38B764', G: '#257179', b: '#41A6F6', B: '#3B5DC9', s: '#F4C9A0', n: '#8B5A2B', d: '#566C86', p: '#C46BD1' };
  const ART = {
    hero: [['....kkkk....', '...kyyyyk...', '..kyyyyyyk..', '..ksswssk...', '..kssssssk..', '...kssssk...', '..kbbBBbbk..', '.kbbbBBbbbk.', '.ksbbBBbbsk.', '..kbbbbbbk..', '..kBk..kBk..', '..kkk..kkk..'], ['....kkkk....', '...kyyyyk...', '..kyyyyyyk..', '..ksswssk...', '..kssssssk..', '...kssssk...', '..kbbBBbbk..', '.kbbbBBbbbk.', '.ksbbBBbbsk.', '..kbbbbbbk..', '...kBkkBk...', '...kkk.kkk..']],
    slime: [['............', '....kkkk....', '..kkggggkk..', '.kggggggggk.', '.kgwkggwkgk.', 'kggkkggkkggk', 'kggggggggggk', 'kGGggggggGGk', '.kkkkkkkkkk.']],
    chest: [['.kkkkkkkkkk.', 'knnnnnnnnnnk', 'knnnnyynnnnk', 'kkkkkyykkkkk', 'knnnnyynnnnk', 'knnnnnnnnnnk', 'kkkkkkkkkkkk']],
    coin: [['..kkkk..', '.kyyyyk.', 'kyywyyyk', 'kyywyyyk', 'kyyyyyyk', '.kyyyyk.', '..kkkk..']],
    heart: [['.kk.kk.', 'krrkrrk', 'krwrrrk', 'krrrrrk', '.krrrk.', '..krk..', '...k...']],
    key: [['.kkk......', 'kyyyk.....', 'kykykkkkkk', 'kyyykyykyk', '.kkk.kk.k.']],
    tree: [['...kkkk...', '..kggggk..', '.kgggGggk.', 'kggGgggggk', 'kgggggGggk', '.kgGgggGk.', '..kkggkk..', '....kn....', '....kn....', '...kkkk...']],
    house: [['....kkkk....', '...krrrrk...', '..krrrrrrk..', '.krrrrrrrrk.', 'kkkkkkkkkkkk', '.kwwkwwkwwk.', '.kwwkwwkwwk.', '.kwwwknkwwk.', '.kwwwknkwwk.', '.kkkkkkkkkk.']],
    star: [['....k....', '...kyk...', 'kkkkyykkk', 'kyyyyyyyk', '.kyyyyyk.', '..kyykyk.', '.kyk.kyk.', '.kk...kk.']],
    sword: [['.........k', '........kw', '.......kwk', '......kwk.', '.k...kwk..', '.kk.kwk...', '..kkwk....', '..kkk.....', '.kn.kk....', 'kn........']],
    potion: [['...kk...', '...nn...', '..kwwk..', '.kppppk.', 'kppwpppk', 'kppppppk', '.kppppk.', '..kkkk..']],
    flag: [['k.......', 'krrrrr..', 'krrrrrrr', 'krrrrr..', 'k.......', 'k.......', 'k.......', 'kk......']],
  };
  function sprite(ctx, name, x, y, s = 8, o = {}) {
    const frames = ART[name]; if (!frames) { if (F.warn) F.warn('pixel:' + name, `pixel.sprite：没有「${name}」，可用 ${Object.keys(ART).join(' ')}`); return; }
    const t = o.t || 0, fr = frames[o.walk ? Math.floor(t * 6) % frames.length : 0], h = fr.length, w = fr[0].length, bob = name === 'slime' ? Math.abs(Math.sin(t * 4)) * s * 1.5 : name === 'coin' || name === 'star' || name === 'heart' ? Math.sin(t * 3) * s : 0;
    const sq = name === 'slime' ? 1 + Math.sin(t * 8) * 0.06 : 1, x0 = x - w * s / 2, y0 = y - h * s / 2 - bob;
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { let ch = fr[j][o.flip ? w - 1 - i : i]; if (name === 'chest' && o.open && j < 3) continue; const col = PAL[ch]; if (!col) continue; ctx.fillStyle = col; ctx.fillRect(Math.round(x0 + i * s * sq), Math.round(y0 + j * s), Math.ceil(s * sq), Math.ceil(s)); }
    if (name === 'chest' && o.open) { ctx.fillStyle = PAL.y; ctx.globalAlpha *= 0.6 + 0.4 * Math.sin(t * 6); ctx.fillRect(x0 + 2 * s, y0 - 2 * s, (w - 4) * s, 2 * s); ctx.globalAlpha = 1; }
  }
  let TC = null;
  function ptext(ctx, str, x, y, o = {}) {   // 小号字画到小画布上，再按整数倍放大、关掉平滑
    const size = o.size || 48, base = 16, k = Math.max(1, Math.round(size / base)), c = C();
    if (!TC) TC = document.createElement('canvas'); const g = TC.getContext('2d'); g.font = `700 ${base}px ${MONO}`; const tw = Math.ceil(g.measureText(str).width) + 4;
    TC.width = tw; TC.height = base + 6; g.font = `700 ${base}px ${MONO}`; g.textBaseline = 'middle'; g.imageSmoothingEnabled = false;
    if (o.shadow !== false) { g.fillStyle = '#1A1C2C'; g.fillText(str, 3, base / 2 + 4); }
    g.fillStyle = o.color || c.ink || '#F4F4F4'; g.fillText(str, 2, base / 2 + 3);
    const W2 = tw * k, H2 = TC.height * k, dx = o.align === 'left' ? x : o.align === 'right' ? x - W2 : x - W2 / 2;
    ctx.save(); ctx.imageSmoothingEnabled = false; ctx.drawImage(TC, Math.round(dx), Math.round(y - H2 / 2), W2, H2); ctx.restore();
  }
  function frame(ctx, x, y, w, h, colr = '#F4F4F4', fill = '#1A1C2C') { ctx.save(); ctx.fillStyle = fill; ctx.fillRect(x, y, w, h); ctx.strokeStyle = colr; ctx.lineWidth = 6; ctx.strokeRect(x + 6, y + 6, w - 12, h - 12); ctx.lineWidth = 2; ctx.strokeRect(x + 14, y + 14, w - 28, h - 28); ctx.restore(); }
  function dialog(ctx, x, y, w, h, text, u, o = {}) {
    const c = C(), n = Math.max(0, Math.floor((u - (o.t0 ?? 0.2)) * (o.cps || 14))), shown = String(text).slice(0, n), done = n >= String(text).length;
    frame(ctx, x, y, w, h, o.color || '#F4F4F4');
    let tx = x + 40; if (o.portrait) { frame(ctx, x + 24, y + 24, h - 48, h - 48, '#F4F4F4', '#333C57'); sprite(ctx, o.portrait, x + 24 + (h - 48) / 2, y + h / 2, (h - 90) / 12, { t: u }); tx = x + h + 10; }
    if (o.name) { frame(ctx, x + 30, y - 44, Math.max(160, o.name.length * 34 + 60), 60, '#F4F4F4', '#333C57'); ptext(ctx, o.name, x + 60, y - 14, { size: 30, align: 'left', color: '#FFCD75' }); }
    const lines = K.shots.wrap(shown, Math.max(6, Math.floor((x + w - tx - 40) / 40)));
    lines.slice(0, 3).forEach((l, i) => ptext(ctx, l.join('').replace(/【|】/g, ''), tx, y + 60 + i * 56, { size: 36, align: 'left', color: '#F4F4F4' }));
    if (done && Math.floor(u * 3) % 2 === 0) { ctx.fillStyle = '#F4F4F4'; ctx.beginPath(); ctx.moveTo(x + w - 60, y + h - 50); ctx.lineTo(x + w - 36, y + h - 50); ctx.lineTo(x + w - 48, y + h - 36); ctx.closePath(); ctx.fill(); }
  }
  function bar(ctx, x, y, w, k, o = {}) {
    const h = o.h || 28, colr = o.color || (o.label === 'MP' ? '#41A6F6' : o.label === 'EXP' ? '#FFCD75' : '#38B764');
    if (o.label) ptext(ctx, o.label, x, y + h / 2, { size: 28, align: 'left', color: '#F4F4F4' });
    const bx = x + (o.label ? 90 : 0); ctx.save(); ctx.fillStyle = '#1A1C2C'; ctx.fillRect(bx - 4, y - 4, w + 8, h + 8); ctx.fillStyle = '#333C57'; ctx.fillRect(bx, y, w, h); ctx.fillStyle = colr; ctx.fillRect(bx, y, Math.round(w * clamp(k) / 6) * 6, h); ctx.fillStyle = 'rgba(255,255,255,0.35)'; ctx.fillRect(bx, y, Math.round(w * clamp(k) / 6) * 6, 6); ctx.restore();
    if (o.max != null) ptext(ctx, `${o.value ?? Math.round(clamp(k) * o.max)}/${o.max}`, bx + w + 20, y + h / 2, { size: 26, align: 'left', color: '#F4F4F4' });
  }
  function menu(ctx, x, y, items, sel = 0, o = {}) {
    const w = o.w || 360, h = items.length * 64 + 60 + (o.title ? 50 : 0); frame(ctx, x, y, w, h);
    let yy = y + 50; if (o.title) { ptext(ctx, o.title, x + 40, yy, { size: 30, align: 'left', color: '#FFCD75' }); yy += 54; }
    items.forEach((it, i) => { if (i === sel) ptext(ctx, '▶', x + 34, yy + i * 64, { size: 32, align: 'left', color: '#FFCD75' }); ptext(ctx, it, x + 80, yy + i * 64, { size: 34, align: 'left', color: i === sel ? '#FFFFFF' : '#C2C3C7' }); });
  }
  function banner(ctx, text, u, o = {}) {
    const W = F.W, H = F.H, k = sm(ramp(u, o.t0 ?? 0, (o.t0 ?? 0) + 0.45)), y = o.y ?? H * 0.42;
    ctx.save(); ctx.fillStyle = 'rgba(26,28,44,0.85)'; ctx.fillRect(-W + k * W, y - 80, W, 160); ctx.fillStyle = o.color || '#FFCD75'; ctx.fillRect(-W + k * W, y - 80, W, 8); ctx.fillRect(-W + k * W, y + 72, W, 8); ctx.restore();
    if (k > 0.6) { ptext(ctx, text, W / 2, y - (o.sub ? 14 : 0), { size: 80, color: o.color || '#FFCD75' }); if (o.sub) ptext(ctx, o.sub, W / 2, y + 48, { size: 32, color: '#F4F4F4' }); }
  }
  const TILE = { '.': ['#38B764', '#257179'], '~': ['#41A6F6', '#3B5DC9'], '=': ['#E8C88E', '#C9A66B'], '#': ['#566C86', '#333C57'] };
  function tiles(ctx, x, y, map, s = 48, o = {}) {
    map.forEach((row, j) => [...row].forEach((ch, i) => { const px = x + i * s, py = y + j * s, base = TILE[ch === 'T' || ch === 'H' ? '.' : ch] || TILE['.']; ctx.fillStyle = base[0]; ctx.fillRect(px, py, s, s); ctx.fillStyle = base[1]; if (ch === '~') ctx.fillRect(px + ((i * 7 + j * 3) % 4) * s / 6, py + s * 0.4, s / 3, s / 10); else if (ch === '.') ctx.fillRect(px + s * 0.2, py + s * 0.6, s / 8, s / 8); else if (ch === '#') { ctx.fillRect(px, py + s / 2 - 2, s, 4); ctx.fillRect(px + (j % 2 ? s / 2 : 0), py, 4, s / 2); } if (ch === 'T') sprite(ctx, 'tree', px + s / 2, py + s / 2, s / 11); if (ch === 'H') sprite(ctx, 'house', px + s / 2, py + s / 2, s / 12); }));
  }
  K.pixel = { sprite, ptext, dialog, bar, menu, banner, tiles, frame, ART, PAL };
})();
