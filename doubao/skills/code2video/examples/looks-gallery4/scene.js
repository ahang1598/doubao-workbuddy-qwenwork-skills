// 第四批积木一览：化学、机械、算法、剖面、剪影、作图、漫画、山水、等轴、标注（测验是字卡）。film.json 的 look 换成第四批各卡看样子
FILM.scene('chem', (u, shot) => {
  const { ctx } = FILM, C = KIT.chem;
  C.bohr(ctx, 380, 440, 220, 'Na', { t: u });
  C.molecule(ctx, 900, 330, 120, 'H2O', { t: u });
  C.molecule(ctx, 1260, 330, 110, 'CO2', { t: u });
  C.molecule(ctx, 1640, 330, 100, 'CH4', { t: u });
  C.reaction(ctx, 1240, 620, ['2H2', 'O2'], ['2H2O'], { cond: '点燃', size: 64, k: FILM.ramp(u, 0.8, 2.2) });
  C.element(ctx, 820, 720, 150, 'Na', { hl: true }); C.element(ctx, 990, 720, 150, 'Cl');
});
FILM.scene('mech', (u, shot) => {
  const { ctx } = FILM, M = KIT.mech;
  M.gears(ctx, [{ x: 330, y: 360, r: 150, teeth: 24 }, { x: 562, y: 360, r: 80, teeth: 12 }, { x: 562, y: 572, r: 130, teeth: 20 }], u, { speed: 0.15 });
  M.engine(ctx, 1000, 640, 1.1, u, { rpm: 30 });
  M.lever(ctx, 1440, 420, 520, 0.35, -0.08 * Math.sin(u), { left: { label: '石头', w: 3 }, right: { label: '人', w: 1 }, arms: true });
  M.pulley(ctx, 1560, 640, 60, { kind: 'moving', load: '50 N', k: FILM.ramp(u, 1, 4) });
});
FILM.scene('algo', (u, shot) => {
  const { ctx } = FILM, A = KIT.algo;
  A.array(ctx, 160, 200, [5, 2, 9, 1, 7], { size: 104, ptrs: { i: 1, j: 3 }, swap: [1, 3, FILM.ramp(u, 0.8, 2)], done: u > 2.2 ? [0] : [] });
  A.bsearch(ctx, 160, 560, [1, 3, 4, 7, 9, 12, 15], 0, 6, { size: 96 });
  A.btree(ctx, 1400, 180, [8, 3, 10, 1, 6, null, 14], { path: [0, 1, 4], dx: 120 });
  A.stack(ctx, 1000, 900, ['A', 'B', 'C'], { push: FILM.ramp(u, 1, 2) });
  A.ring(ctx, 1500, 760, 150, 8, { out: [3, 6, 1], u, t0: 1, step: 1.3 });
});
FILM.scene('section', (u, shot) => {
  const { ctx } = FILM, S = KIT.section;
  S.earth(ctx, 330, 360, 220, { k: FILM.ramp(u, 0.3, 1.6), bounds: true });
  S.strata(ctx, 800, 140, 460, 360, [{ name: '砂岩' }, { name: '页岩', fossil: 'shell' }, { name: '石灰岩', fossil: 'fish' }, { name: '砂岩' }, { name: '土层' }], { fault: { at: 0.45, dip: 62, off: 70, k: FILM.ramp(u, 1, 3) }, age: true });
  S.terrain(ctx, 140, 640, 760, 260, { preset: 'suspended', k: FILM.ramp(u, 0.5, 2) });
  S.volcano(ctx, 1440, 760, 230, { k: FILM.ramp(u, 2, 3.5), t: u });
});
FILM.scene('section2', (u, shot) => {
  const { ctx } = FILM, S = KIT.section;
  S.soil(ctx, 140, 160, 300, 640, { hl: [1] });
  S.plates(ctx, 700, 120, 560, 380, 'diverge', { k: FILM.ramp(u, 0, 3), t: u });
  S.plates(ctx, 1320, 120, 560, 380, 'collide', { k: FILM.ramp(u, 0, 3), t: u });
  S.plates(ctx, 1000, 560, 640, 420, 'subduct', { k: FILM.ramp(u, 0, 3), t: u });
});
FILM.scene('silhouette', (u, shot) => {
  const { ctx } = FILM, S = KIT.silhouette;
  S.ridges(ctx, u, { layers: 3, y: 760, gap: 70, amp: 60, seed: 4 });
  S.trees(ctx, 1300, 1920, 960, { kind: 'pine', h: 200 });
  S.rider(ctx, 500 + u * 60, 930, 230, u, { flag: true });
  S.walker(ctx, 1120 - u * 20, 940, 190, u, { dir: -1, staff: true, hat: true, pack: true });
  S.birds(ctx, u, { x: 300, y: 260, n: 7, v: true, speed: 50 });
});
FILM.scene('construct', (u, shot) => {
  const { ctx } = FILM, K = KIT.construct;
  K.bisector(ctx, [260, 620], [700, 620], u, { step: 1.1 });
  const ax = K.axes(ctx, { x: 1180, y: 560, sx: 70, sy: 70, xr: [-3, 8], yr: [-4, 4], k: FILM.ramp(u, 0, 0.8) });
  K.plot(ctx, ax, x => 2 * Math.sin(x), { from: -3, to: 8, k: FILM.ramp(u, 0.8, 3.5), label: 'y = 2sin x', labelAt: 1.6 });
  K.epicycles(ctx, 1300, 860, u, { preset: 'square', n: 4, R: 70, wave: 1500, trace: 3 });
});
FILM.scene('comic', (u, shot) => {
  const { ctx } = FILM, C = KIT.comic, T = KIT.type;
  C.page(ctx, '1+2', (i, r) => {
    if (i === 0) { C.speedlines(ctx, r.x + r.w / 2, r.y + r.h / 2, { r0: 140, n: 80, t: u }); C.sfx(ctx, '砰！', r.x + r.w / 2, r.y + r.h / 2, { size: 170, k: (u - 0.4) / 0.4, shake: 6, t: u }); C.caption(ctx, '1666 年，剑桥乡下', r.x + 24, r.y + 24, { size: 30 }); }
    if (i === 1) { C.halftone(ctx, r.x, r.y, r.w, r.h, { dir: 'down' }); T.bubble(ctx, '苹果为什么往下掉？', r.x + r.w / 2, r.y + r.h / 2, { size: 40, tail: [r.x + 120, r.y + r.h - 20] }); }
    if (i === 2) { C.speedlines(ctx, 0, 0, { kind: 'h', x0: r.x, x1: r.x + r.w, y0: r.y, y1: r.y + r.h, n: 40, t: u }); T.bubble(ctx, '是引力！', r.x + r.w / 2, r.y + r.h / 2, { kind: 'shout', size: 48 }); }
  }, { u, step: 0.7 });
});
FILM.scene('shanshui', (u, shot) => {
  const { ctx } = FILM, S = KIT.shanshui;
  S.mountains(ctx, u, { layers: 3, y: 640, h: 200, seed: 9 });
  S.peak(ctx, 1380, 860, 520, 640, { seed: 21 });
  S.mist(ctx, u, { y0: 520, y1: 820 });
  S.pine(ctx, 300, 900, 300, { lean: 0.2, t: u });
  S.pavilion(ctx, 1640, 560, 120);
  S.water(ctx, 200, 1300, 880, u, {}); S.boat(ctx, 800 - u * 15, 900, 150, u);
});
FILM.scene('iso', (u, shot) => {
  const { ctx } = FILM, I = KIT.iso, P = I.proj({ x: 960, y: 270, s: 66 });
  I.grid(ctx, P, 8, 8);
  I.scene(ctx, P, [
    { kind: 'box', i: 1, j: 1, w: 2, d: 2, h: 3, color: '#7FA7D9', label: '工厂', rise: FILM.ramp(u, 0, 1) },
    { kind: 'box', i: 5, j: 1, w: 2, d: 1, h: 1.2, color: '#F2C14E', rise: FILM.ramp(u, 0.3, 1.3) },
    { kind: 'box', i: 1, j: 5, w: 1, d: 2, h: 2, color: '#FF7A59', rise: FILM.ramp(u, 0.6, 1.6) },
    { kind: 'cyl', i: 5.5, j: 5.5, r: 0.8, h: 2.2, color: '#9CC3A6' },
    { kind: 'tree', i: 4, j: 7 }, { kind: 'tree', i: 7, j: 4 }, { kind: 'tree', i: 6.5, j: 7.2 },
    { kind: 'person', i: 3.6 + Math.min(1, u / 4), j: 3.5, walk: true }
  ], { t: u });
  I.flow(ctx, P, [[3, 2, 0.1], [5, 2, 0.1], [5.5, 4.7, 0.1]], u, { n: 3 });
  I.tag(ctx, P, 2, 2, 3, '原料进厂', { k: FILM.ramp(u, 1, 1.6) }); I.tag(ctx, P, 5.5, 5.5, 2.2, '储罐', { k: FILM.ramp(u, 1.4, 2) });
});
FILM.scene('annot', (u, shot) => {
  const { ctx } = FILM, N = KIT.annot, T = [[420, 760], [1100, 760], [420, 300]];
  ctx.save(); ctx.strokeStyle = FILM.col().ink; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(...T[0]); ctx.lineTo(...T[1]); ctx.lineTo(...T[2]); ctx.closePath(); ctx.stroke(); ctx.restore();
  N.angle(ctx, 420, 760, -Math.PI / 2, 0, 50, '', { right: true });
  N.angle(ctx, 1100, 760, Math.PI, Math.PI + Math.atan2(460, 680), 80, 'α', { k: FILM.ramp(u, 0.5, 1.2) });
  N.dim(ctx, 420, 760, 1100, 760, '8 cm', { off: -60, k: FILM.ramp(u, 0.8, 1.6) });
  N.dim(ctx, 420, 300, 420, 760, '6 cm', { off: 60, k: FILM.ramp(u, 1, 1.8) });
  N.brace(ctx, 1100, 760, 420, 300, '斜边 10 cm', { k: FILM.ramp(u, 1.5, 2.2), depth: 34 });
  N.ring(ctx, 1500, 420, 170, 90, u, { at: 2 }); N.arrow(ctx, 1640, 640, 1560, 500, { label: '看这里', k: FILM.ramp(u, 2.4, 3) });
  N.box(ctx, 1320, 340, 360, 160, u, { at: 3, label: '重点' });
  ctx.save(); ctx.font = `700 64px ${FILM.col().nf}`; ctx.fillStyle = FILM.col().ink; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('a² + b² = c²', 1500, 420); ctx.restore();
});
