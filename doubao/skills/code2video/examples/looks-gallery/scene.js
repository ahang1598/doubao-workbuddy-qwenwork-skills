// 风格卡和新积木一览：film.json 的 look 换成别的卡（glowline、trailer、punch……），同一套画面就换成那张卡的画法
FILM.scene('people', (u, shot) => {
  const { ctx } = FILM, P = KIT.people, blink = s => P.blinkAt(u, s);
  P.room(ctx, u, { window: { x: 1420, y: 330, time: 'dusk' }, clock: { x: 860, y: 230, r: 64, time: [7, 30 + u * 30] }, desk: { x: 560 }, lamp: { x: 700, y: 640 } });
  P.person(ctx, 360, 920, 1.1, { pose: 'wave', mood: 'happy', t: u, outfit: 'uniform', blink: blink(1) });
  P.person(ctx, 700, 920, 1.1, { sex: 'girl', hair: { style: 'twin' }, pose: 'think', mood: 'think', t: u, blink: blink(2) });
  P.person(ctx, 1040, 920, 0.95, { kind: 'adult', sex: 'girl', hair: { style: 'bun' }, pose: 'hands', mouth: Math.max(0, Math.sin(u * 11)) * 0.7, t: u });
  P.box(ctx, 1360, 920, 1, { pose: 'walk', phase: u * 6, mood: 'happy', t: u, facing: 1 });
  P.person(ctx, 1680, 920, 0.95, { kind: 'elder', pose: 'point', mood: 'surprise', t: u });
  KIT.type.bubble(ctx, '画法跟着风格卡变', 1100, 300, { tail: [1330, 640], pop: (u - 0.4) * 2.5 });
});
FILM.scene('icons', (u, shot) => {
  const { ctx } = FILM, names = KIT.icons.names;
  names.forEach((n, i) => KIT.icons.icon(ctx, n, 180 + (i % 12) * 141, 170 + Math.floor(i / 12) * 150, 96, { t: u, time: [10, 10], alpha: FILM.sm(FILM.ramp(u, i * 0.03, i * 0.03 + 0.3)) }));
  KIT.icons.icon(ctx, 'tv', 1560, 900, 150, { face: { mood: 'angry', evil: true }, limbs: { pose: 'wave', t: u } });   // 拟人：脸 + 小胳膊小腿
  KIT.icons.icon(ctx, 'phone', 1800, 900, 130, { face: { mood: 'happy', mouth: Math.max(0, Math.sin(u * 10)) * 0.6 }, limbs: { legs: false, pose: 'cheer', t: u } });
});
FILM.scene('nature', (u, shot) => {
  const { ctx } = FILM, N = KIT.nature;
  N.sky(ctx, { time: 'day' }); N.sun(ctx, 1600, 200, 70, { t: u }); N.clouds(ctx, u, { n: 4, y0: 100, y1: 260 });
  N.ridges(ctx, u, { layers: 3, y: 640, amp: 110 }); N.hills(ctx, u, { layers: 2, y: 860 });
  N.tree(ctx, 300, 900, 1, { t: u }); N.tree(ctx, 520, 910, 0.8, { kind: 'pine', t: u });
  N.plant(ctx, 960, 960, 1.1, FILM.clamp(u / 4.5), { t: u }); N.flower(ctx, 1300, 960, 1, { t: u }); N.leaves(ctx, u, { n: 14 });
});
FILM.scene('bio', (u, shot) => {
  const { ctx } = FILM, B = KIT.bio, k = FILM.sm(FILM.ramp(u, 0.5, 3.5));
  B.epithelium(ctx, 80, 1840, 300, u, { breach: { x: 960, k } });
  B.virus(ctx, 620, 190, 46, { t: u }); B.virus(ctx, 960, 210 + 260 * k, 46, { t: u, face: { mood: 'angry' } });
  B.phagocyte(ctx, 600, 790, 130, u, { reach: { x: 820, y: 720, k: FILM.sm(FILM.ramp(u, 1, 4)), r: 40 } }); B.virus(ctx, 820, 720, 36, { t: u, alpha: 0.85 });
  B.lymphocyte(ctx, 1240, 780, 84, { kind: 'B', t: u }); B.lymphocyte(ctx, 1500, 780, 84, { kind: 'T', t: u, active: true });
  B.antibody(ctx, 1700, 700, 1, { rot: 0.3 }); B.enzyme(ctx, 1730, 860, 1);
});
FILM.scene('lab', (u, shot) => {
  const { ctx } = FILM, L = KIT.lab;
  L.stand(ctx, 260, 900, 0.9); L.beaker(ctx, 300, 900, 220, 250, { fill: 0.55, t: u, bubbles: 10 });
  L.flask(ctx, 640, 900, 1.05, { fill: 0.4, balloon: FILM.sm(FILM.ramp(u, 0.5, 4)), t: u, bubbles: 6 });
  L.lamp(ctx, 920, 900, 0.95, { t: u }); L.tube(ctx, 1110, 900, 0.9, { fill: 0.5, liquid: 'rgba(230,120,160,0.75)', rot: -0.15, t: u });
  L.microscope(ctx, 1450, 920, 0.95, { coarse: u * 1.5, hi: 'coarse' }); L.springScale(ctx, 1760, 260, 0.9, { stretch: 0.3 + 0.2 * Math.sin(u) });
});
FILM.scene('phys', (u, shot) => {
  const { ctx } = FILM, Ph = KIT.phys;
  Ph.magnet(ctx, 420, 300, 240, 64); Ph.field(ctx, 420, 300, 240, 64, u, { n: 5 });
  Ph.wire(ctx, [[1000, 180], [1760, 180], [1760, 460], [1000, 460], [1000, 360]], u, { flow: 140 }); Ph.battery(ctx, 1000, 320, 0.9); Ph.bulb(ctx, 1380, 180, 0.9, { on: 1 }); Ph.switchK(ctx, 1380, 460, 0.9, { closed: 1 });
  Ph.wave(ctx, 140, 760, 760, u, { amp: 56, dots: 16, mark: 5 });
  Ph.projectile(ctx, 1040, 900, 4.2, 6, 9.8, (u % 1.3), { scale: 70, vectors: true });
  Ph.arrow(ctx, 1500, 900, 1800, 900, { label: 'F', grow: FILM.sm(FILM.ramp(u, 0.3, 1.2)) });
});
