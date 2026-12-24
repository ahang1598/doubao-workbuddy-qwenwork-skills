// 正常大气（下热上冷）与逆温（下冷上热）的墨水对比实验，二维流体模拟（Boussinesq 近似）。
// 模拟在页面载入时一次算完（固定随机种子、固定步长），逐帧渲染时只取结果，所以多进程并行也一致。
// 左杯：杯底加热、水面散热 → 不稳定分层 → 对流卷起墨水很快混匀。
// 右杯：下层冰水、上层热水 → 稳定分层 → 墨水沉到冷热交界处停住、横向铺开，几乎不往下扩散。
const { TL, W, H, ctx, clamp, lerp, sm, ramp, eio, rng, text } = FILM;
// 墨水模拟由 simbake.mjs 在 Node 里预先算好，每帧一张带透明度的 PNG；这里在 __ready 前全部载入
const FPS = TL.fps, DROP = TL.drop;
const NF = Math.ceil(TL.duration * TL.fps) + 1;
const ink = { A: [], B: [] };
let META = null;
FILM.ready(fetch('sim/meta.json').then(r => r.json()).then(m => { META = m; }));
FILM.ready(Promise.all(['A', 'B'].flatMap(m => Array.from({ length: NF }, (_, f) => new Promise((res, rej) => {
  const im = new Image(); im.onload = () => res(); im.onerror = () => rej(new Error('缺模拟帧 ' + m + f));
  im.src = `sim/${m}_${String(f).padStart(5, '0')}.png`; ink[m][f] = im;
})))));

/* ── 画面 ── */
const CUP = { w: 470, h: 640, y: 250 };
const cups = [{ mode: 'A', x: 470, ink: [196, 30, 38], label: 'A 杯：模拟正常大气', sub: '杯底加热，下热上冷' }, { mode: 'B', x: 1450, ink: [32, 72, 196], label: 'B 杯：模拟逆温', sub: '下层冰水，上层热水' }];

function drawWater(cup, f) {
  const { x } = cup, x0 = x - CUP.w / 2, y0 = CUP.y, wH = CUP.h - 70; // 水位
  ctx.save();
  ctx.beginPath(); ctx.roundRect(x0 + 8, y0 + 70, CUP.w - 16, wH - 8, [0, 0, 26, 26]); ctx.clip();
  // 水体：左杯底部加热有一点暖色；右杯上层热水偏暖、下层冰水偏冷
  const g = ctx.createLinearGradient(0, y0 + 70, 0, y0 + 70 + wH);
  if (cup.mode === 'A') { g.addColorStop(0, '#dcecf5'); g.addColorStop(1, '#f3e0d4'); }
  else { g.addColorStop(0, '#f3e3d6'); g.addColorStop(0.62, '#efe6e0'); g.addColorStop(0.68, '#d3e6f3'); g.addColorStop(1, '#c6def0'); }
  ctx.fillStyle = g; ctx.fillRect(x0, y0 + 70, CUP.w, wH);
  // 混匀后的整杯淡色：数值模拟会把一部分墨水“抹掉”，按丢掉的墨水量补一层均匀的颜色（墨水总量守恒）
  const ms = META.mass[cup.mode], fi = Math.min(ms.length - 1, f);
  let peak = 0; for (let k = 0; k <= fi; k++) peak = Math.max(peak, ms[k]);
  const lost = Math.max(0, peak - ms[fi]), tint = 1 - Math.exp(-META.GAIN[cup.mode] * lost);
  if (cup.mode === 'A' && tint > 0.002) { ctx.fillStyle = `rgba(${cup.ink.join(',')},${(tint * 0.9).toFixed(3)})`; ctx.fillRect(x0, y0 + 70, CUP.w, wH); }
  ctx.filter = 'blur(1.6px)'; ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(ink[cup.mode][Math.min(NF - 1, f)], x0 + 8, y0 + 70, CUP.w - 16, wH - 8);
  ctx.filter = 'none';
  ctx.restore();
}

function drawGlass(cup) {
  const { x } = cup, x0 = x - CUP.w / 2, y0 = CUP.y;
  ctx.save();
  ctx.lineWidth = 6; ctx.strokeStyle = 'rgba(120,140,155,0.55)';
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x0, y0 + CUP.h - 30); ctx.quadraticCurveTo(x0, y0 + CUP.h, x0 + 30, y0 + CUP.h);
  ctx.lineTo(x0 + CUP.w - 30, y0 + CUP.h); ctx.quadraticCurveTo(x0 + CUP.w, y0 + CUP.h, x0 + CUP.w, y0 + CUP.h - 30); ctx.lineTo(x0 + CUP.w, y0); ctx.stroke();
  const hl = ctx.createLinearGradient(x0, 0, x0 + 60, 0); hl.addColorStop(0, 'rgba(255,255,255,0.55)'); hl.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = hl; ctx.fillRect(x0 + 6, y0 + 20, 50, CUP.h - 80);
  ctx.fillStyle = 'rgba(255,255,255,0.35)'; ctx.fillRect(x0 + CUP.w - 40, y0 + 40, 10, CUP.h - 140);
  ctx.strokeStyle = 'rgba(110,130,145,0.45)'; ctx.lineWidth = 2;
  for (let k = 1; k <= 5; k++) { const yy = y0 + CUP.h - 30 - k * 95; ctx.beginPath(); ctx.moveTo(x0 + CUP.w - 70, yy); ctx.lineTo(x0 + CUP.w - 12, yy); ctx.stroke(); }
  ctx.restore();
}

function tempBar(cup, a) {
  const x = cup.x + CUP.w / 2 + 50, y0 = CUP.y + 80, h = CUP.h - 120;
  const g = ctx.createLinearGradient(0, y0, 0, y0 + h);
  if (cup.mode === 'A') { g.addColorStop(0, '#4f8fe0'); g.addColorStop(1, '#e2553a'); }
  else { g.addColorStop(0, '#e2553a'); g.addColorStop(0.6, '#e2553a'); g.addColorStop(0.68, '#4f8fe0'); g.addColorStop(1, '#4f8fe0'); }
  ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = g; ctx.beginPath(); ctx.roundRect(x - 9, y0, 18, h, 9); ctx.fill(); ctx.restore();
  const top = cup.mode === 'A' ? '冷' : '热', bot = cup.mode === 'A' ? '热' : '冷';
  text(top, x + 34, y0 + 14, { size: 30, weight: 700, color: cup.mode === 'A' ? '#2f6fc0' : '#c7442b', alpha: a, shadow: 0 });
  text(bot, x + 34, y0 + h - 14, { size: 30, weight: 700, color: cup.mode === 'A' ? '#c7442b' : '#2f6fc0', alpha: a, shadow: 0 });
}

function heater(cup, t) {
  const x0 = cup.x - CUP.w / 2 - 20, y = CUP.y + CUP.h + 6;
  ctx.save(); ctx.fillStyle = '#3d4247'; ctx.beginPath(); ctx.roundRect(x0, y, CUP.w + 40, 34, 8); ctx.fill();
  const glow = 0.55 + 0.1 * Math.sin(t * 3);
  const g = ctx.createLinearGradient(0, y - 30, 0, y + 6); g.addColorStop(0, 'rgba(255,120,50,0)'); g.addColorStop(1, `rgba(255,110,40,${glow})`);
  ctx.fillStyle = g; ctx.fillRect(x0 + 20, y - 30, CUP.w, 36);
  ctx.fillStyle = '#e8743b'; ctx.beginPath(); ctx.roundRect(x0 + 30, y + 10, CUP.w - 20, 6, 3); ctx.fill();
  ctx.restore();
}

function dropper(cup, t) {
  const tt = t - (DROP - 1.0);
  if (tt < 0 || tt > 2.2) return;
  const a = sm(ramp(tt, 0, 0.3)) * (1 - sm(ramp(tt, 1.6, 2.2)));
  const x = cup.x + (cup.mode === 'A' ? -14 : 10), y = CUP.y + 30 + 20 * sm(ramp(tt, 0, 0.6)); // 滴管尖伸进杯口、停在水面上方
  ctx.save(); ctx.globalAlpha = a;
  ctx.fillStyle = 'rgba(235,240,244,0.9)'; ctx.strokeStyle = 'rgba(110,120,130,0.6)'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.roundRect(x - 9, y - 90, 18, 90, 6); ctx.fill(); ctx.stroke();
  ctx.fillStyle = '#555c63'; ctx.beginPath(); ctx.roundRect(x - 15, y - 128, 30, 44, 12); ctx.fill();
  ctx.fillStyle = `rgb(${cup.ink.join(',')})`; ctx.fillRect(x - 6, y - 40, 12, 36);
  const fall = tt - 1.0; // 墨滴
  if (fall > 0 && fall < 0.2) { ctx.beginPath(); ctx.ellipse(x, y + 10 + fall * 300, 7, 10, 0, 0, 7); ctx.fill(); }
  ctx.restore();
}

FILM.draw = t => {
  const f = Math.round(t * FPS);
  const bg = ctx.createLinearGradient(0, 0, 0, H); bg.addColorStop(0, '#eef2f5'); bg.addColorStop(1, '#d9e0e6');
  ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = '#c9d1d8'; ctx.fillRect(0, CUP.y + CUP.h + 40, W, H);
  const aIn = sm(ramp(t, 0.2, 1.0));
  for (const cup of cups) {
    ctx.save();
    // 讲到哪只杯子，就把另一只稍稍压暗
    const dim = cup.mode === 'A' ? sm(ramp(t, TL.focusB, TL.focusB + 0.8)) * (1 - sm(ramp(t, TL.both, TL.both + 0.8)))
                                 : sm(ramp(t, TL.focusA, TL.focusA + 0.8)) * (1 - sm(ramp(t, TL.focusB, TL.focusB + 0.8)));
    drawWater(cup, f);
    drawGlass(cup);
    if (cup.mode === 'A') heater(cup, t);
    tempBar(cup, aIn);
    dropper(cup, t);
    if (dim > 0) { ctx.fillStyle = `rgba(236,240,244,${0.5 * dim})`; ctx.beginPath(); ctx.roundRect(cup.x - CUP.w / 2 - 30, CUP.y - 10, CUP.w + 140, CUP.h + 50, 24); ctx.fill(); }
    text(cup.label, cup.x, 96, { size: 42, weight: 700, color: '#1f2d38', alpha: aIn, shadow: 0 });
    text(cup.sub, cup.x, 150, { size: 30, weight: 500, color: '#4a5a66', alpha: aIn, shadow: 0 });
    ctx.restore();
  }
  // 结论
  const ae = sm(ramp(t, TL.both + 0.3, TL.both + 1.1));
  text('对流旺盛，很快混匀', cups[0].x, CUP.y + CUP.h + 120, { size: 36, weight: 700, color: '#b8341f', alpha: ae, shadow: 0 });
  text('对流被“冻住”，墨水停在冷热交界', cups[1].x, CUP.y + CUP.h + 120, { size: 36, weight: 700, color: '#2552b8', alpha: ae, shadow: 0 });
  text('模拟动画', W - 60, H - 40, { size: 24, weight: 500, color: '#5a6873', align: 'right', alpha: 0.85, shadow: 0 });
};
