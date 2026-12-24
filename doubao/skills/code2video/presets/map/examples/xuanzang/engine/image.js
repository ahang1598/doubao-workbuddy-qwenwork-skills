// 图片插件：AI 生图、古画、照片等静图素材的铺放、推拉摇移（Ken Burns）、边缘羽化、文字衬板。
// 图片先用 core.js 的 loadImage(path, { ai }) 载入；每张都要登记在 assets.json（来源、许可、提示词），质检会核对。
// 规矩：图里不放字，片名、字幕、人名、引文一律由代码排在图上；字压在图上必须有衬板（plate）或描边衬底（halo）。
'use strict';
// 推拉摇移：t0 → t1 之间从 from 过渡到 to；from/to = { zoom: 1.0–1.25, fx, fy: 0–1 的画面焦点 }
function kenBurns(t, t0, t1, from, to, ease = sm) {
  const u = ease(ramp(t, t0, t1));
  return { zoom: lerp(from.zoom ?? 1, to.zoom ?? 1, u), fx: lerp(from.fx ?? 0.5, to.fx ?? 0.5, u), fy: lerp(from.fy ?? 0.5, to.fy ?? 0.5, u) };
}
// 把图片铺满一个框（默认全屏），按 zoom、焦点裁切；o.feather 让四边渐隐（像素），o.lum 是登记给质检的亮度（默认 1：字压上去就得有衬板）
// o.avoid: false 表示这张图垫在地图下面，地名不用避开它
// o.aiTag：AI 图右上角的小标签。片子里同时有 AI 图和真图（古画、文物、照片）时自动标“AI 示意”，观众才分得清哪张是史料；
//   传字符串改写字样（用户坚持要 AI 画真实人物时一律写 'AI 想象'），传 false 不加（只在确有理由时用，质检会查）
const _IMGL = makeCanvas(W, H), _ig = _IMGL.getContext('2d');
function aiTag(x, y, a, s = 'AI 示意') { // 右上角的小标签：x、y 是图框右上角
  const f = { size: 28, wt: 600 }, w = advance(s, f) + 28;
  ctx.save(); ctx.globalAlpha = a * 0.78; ctx.fillStyle = '#000'; roundRect(x - w - 14, y + 14, w, 46, 8); ctx.fill(); ctx.restore();
  txt(s, x - 14 - w / 2, y + 47, { ...f, color: '#FFFFFF', align: 'center', a, role: 'label', bg: '#000000', group: 'aitag' + x });
}
// AI 图跟地图一个调子：宣纸、米色纸主题略降饱和、罩一层纸色；暗色主题略压暗、偏暖。每张只算一次；剧本写 "aiTone": false 关掉
const _TONED = new Map();
function toned(im) {
  if (!im.__ai || !im.naturalWidth || (window.STORY && window.STORY.aiTone === false)) return im;
  let g = _TONED.get(im);
  if (!g) {
    g = makeCanvas(im.naturalWidth, im.naturalHeight);
    const x = g.getContext('2d');
    x.filter = LIGHT_THEME ? 'saturate(0.8) sepia(0.1)' : 'saturate(0.88) brightness(0.94)';
    x.drawImage(im, 0, 0);
    x.filter = 'none'; x.globalCompositeOperation = 'multiply'; x.globalAlpha = LIGHT_THEME ? 0.16 : 0.12;
    x.fillStyle = LIGHT_THEME ? COL.bg : '#4A3A22'; x.fillRect(0, 0, g.width, g.height);
    _TONED.set(im, g);
  }
  return g;
}
function drawCover(im, a, o = {}) {
  if (a <= 0.003 || !im.naturalWidth) return;
  const src = toned(im);
  const bx = o.x ?? 0, by = o.y ?? 0, bw = o.w ?? W, bh = o.h ?? H;
  const zoom = o.zoom ?? 1, fx = o.fx ?? 0.5, fy = o.fy ?? 0.5;
  const iw = im.naturalWidth, ih = im.naturalHeight;
  const k = Math.max(bw / iw, bh / ih) * zoom;            // 铺满再放大
  const sw = bw / k, sh = bh / k;                          // 源图上取多大一块
  const sxx = clamp(fx * iw - sw / 2, 0, iw - sw), syy = clamp(fy * ih - sh / 2, 0, ih - sh);
  if (DRY) { /* 只算不画：图只登记占的地方（下面的 shape），不用画 */ }
  else if (!o.feather) {
    ctx.save(); ctx.globalAlpha = a;
    ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'medium';
    ctx.drawImage(src, sxx, syy, sw, sh, bx, by, bw, bh);
    ctx.restore();
  } else { // 羽化：先画到离屏层，再用渐变把四边擦淡
    const f = o.feather;
    _ig.setTransform(1, 0, 0, 1, 0, 0); _ig.globalCompositeOperation = 'source-over'; _ig.globalAlpha = 1;
    _ig.clearRect(0, 0, W, H);
    _ig.imageSmoothingEnabled = true; _ig.imageSmoothingQuality = 'medium';
    _ig.drawImage(src, sxx, syy, sw, sh, bx, by, bw, bh);
    _ig.globalCompositeOperation = 'destination-out';
    for (const [x0, y0, x1, y1, rx, ry, rw, rh] of [[bx, by, bx + f, by, bx, by, f, bh], [bx + bw, by, bx + bw - f, by, bx + bw - f, by, f, bh],
      [bx, by, bx, by + f, bx, by, bw, f], [bx, by + bh, bx, by + bh - f, bx, by + bh - f, bw, f]]) {
      const g = _ig.createLinearGradient(x0, y0, x1, y1);
      g.addColorStop(0, 'rgba(0,0,0,1)'); g.addColorStop(1, 'rgba(0,0,0,0)');
      _ig.fillStyle = g; _ig.fillRect(rx, ry, rw, rh);
    }
    _ig.globalCompositeOperation = 'source-over';
    ctx.save(); ctx.globalAlpha = a; ctx.drawImage(_IMGL, 0, 0); ctx.restore();
  }
  shape(o.id || 'image', bx, by, bw, bh, (o.lum ?? 1) * a, a, { ...(im.__ai ? { ai: 1 } : {}), ...(o.avoid === false ? { noAvoid: 1 } : {}) });
  const tag = !im.__ai ? null : o.aiTag === undefined ? (MIXED_IMAGES() ? 'AI 示意' : null) : o.aiTag === true ? 'AI 示意' : o.aiTag || null;
  if (tag) {
    const S = LAYOUT.safe; // 全屏图的标签放进安全区
    aiTag(Math.min(bx + bw, S.x1), Math.max(by, S.y0 - 14), a, tag);
  }
}
// 整幅放进画面（竖幅的画像、长卷不被裁掉）：图放在字幕上方的区域里，四周铺一层同一张图的模糊放大版。o：zoom（1–1.05 轻推）、fx、fy、id、lum、aiTag
const _BLUR = new Map();
function drawContain(im, a, o = {}) {
  if (a <= 0.003 || !im.naturalWidth) return;
  let bg = _BLUR.get(im);
  if (!bg) { // 模糊底只做一次
    bg = makeCanvas(320, 180);
    const g = bg.getContext('2d'), k = Math.max(320 / im.naturalWidth, 180 / im.naturalHeight);
    g.filter = 'blur(8px)';
    g.drawImage(im, (320 - im.naturalWidth * k) / 2, (180 - im.naturalHeight * k) / 2, im.naturalWidth * k, im.naturalHeight * k);
    _BLUR.set(im, bg);
  }
  ctx.save(); ctx.globalAlpha = a; ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'medium';
  ctx.drawImage(bg, -60, -40, W + 120, H + 80);
  ctx.fillStyle = 'rgba(12,10,8,0.5)'; ctx.fillRect(0, 0, W, H);
  ctx.restore();
  shape('image', 0, 0, W, H, 0.6 * a, a, { ...(o.avoid === false ? { noAvoid: 1 } : {}) });
  const S = LAYOUT.safe, box = { x: S.x0, y: S.y0 + 10, w: S.x1 - S.x0, h: LAYOUT.subY - 120 - S.y0 };
  const k = Math.min(box.w / im.naturalWidth, box.h / im.naturalHeight) * (o.zoom ?? 1), w = im.naturalWidth * k, h = im.naturalHeight * k;
  const x = box.x + (box.w - w) * (o.fx ?? 0.5), y = box.y + (box.h - h) * (o.fy ?? 0.5);
  ctx.save(); ctx.globalAlpha = a; ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'medium'; ctx.drawImage(toned(im), x, y, w, h); ctx.restore();
  shape(o.id || 'image', x, y, w, h, (o.lum ?? 1) * a, a, { ...(im.__ai ? { ai: 1 } : {}) });
  const tag = !im.__ai ? null : o.aiTag === undefined ? (MIXED_IMAGES() ? 'AI 示意' : null) : o.aiTag === true ? 'AI 示意' : o.aiTag || null;
  if (tag) aiTag(Math.min(x + w, S.x1), Math.max(y, S.y0 - 14), a, tag);
}
// 画卷小框：衬底（连同图注）+ 图 + 细边 + 一两行图注。o：cap、cap2 图注，zoom、fx、fy 取景，mat 衬底颜色，aiTag 同 drawCover
function framedImage(im, x, y, w, h, a, o = {}) {
  if (a <= 0.003) return;
  const capH = o.cap2 ? 112 : o.cap ? 74 : 0;
  panel(x - 16, y - 16, w + 32, h + 32 + capH, a, { fill: o.mat || (LIGHT_THEME ? 'rgba(240,232,212,0.97)' : THEME.panel.fill), fillA: 0.97, r: 4 });
  drawCover(im, a, { x, y, w, h, zoom: o.zoom ?? 1, fx: o.fx ?? 0.5, fy: o.fy ?? 0.5, ...(o.aiTag !== undefined ? { aiTag: o.aiTag } : {}) });
  ctx.save(); ctx.globalAlpha = a * 0.7; ctx.strokeStyle = LIGHT_THEME ? 'rgba(80,60,40,0.7)' : 'rgba(210,210,225,0.5)'; ctx.lineWidth = 1.5; ctx.strokeRect(x, y, w, h); ctx.restore();
  if (o.cap) txt(o.cap, x + w / 2, y + h + 50, { size: 28, color: COL.ink, align: 'center', a, role: 'label', group: 'cap' + x, bg: PANEL_BG });
  if (o.cap2) txt(o.cap2, x + w / 2, y + h + 88, { size: 28, color: COL.dim, align: 'center', a, role: 'label', group: 'cap' + x, bg: PANEL_BG });
}
// 文字衬板：在图上垫一块半透明的暗（或亮）底，返回底色，写字时传给 txt 的 bg
function plate(x, y, w, h, a, o = {}) {
  const color = o.color || 'rgba(8,8,12,0.62)', solid = o.solid || '#202026';
  if (a <= 0.003) return solid;
  ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = color; roundRect(x, y, w, h, o.r ?? 12); ctx.fill(); ctx.restore();
  return solid;
}
// 图片上方的暗角渐变（上下两条），让顶部标题和底部字幕更好读
function scrim(a, top = 0.45, bottom = 0.6) {
  if (a <= 0.003) return;
  ctx.save(); ctx.globalAlpha = a;
  let g = ctx.createLinearGradient(0, 0, 0, H * 0.3);
  g.addColorStop(0, `rgba(0,0,0,${top})`); g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H * 0.3);
  g = ctx.createLinearGradient(0, H * 0.62, 0, H);
  g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${bottom})`);
  ctx.fillStyle = g; ctx.fillRect(0, H * 0.62, W, H * 0.38);
  ctx.restore();
}
