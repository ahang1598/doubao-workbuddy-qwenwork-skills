// 第三批积木一览：教具、体育、像素游戏、软 3D 人物。film.json 的 look 换成 lyric / scrapbook / pixel / toy3d 看各卡的样子
FILM.scene('aids', (u, shot) => {
  const { ctx } = FILM, A = KIT.aids;
  A.ruler(ctx, 140, 160, 760, { cm: 10, mark: [2, 2 + 5.5 * FILM.sm(FILM.ramp(u, 0.5, 2))] });
  A.protractor(ctx, 520, 680, 240, { deg: 60, grow: FILM.sm(FILM.ramp(u, 1, 3)) });
  A.abacus(ctx, 1080, 120, 560, 330, 2026, { from: 0, k: FILM.ramp(u, 0.5, 3) });
  A.numberline(ctx, 1000, 1760, 640, { from: 0, to: 10, hops: [[2, 5], [5, 8]], u, t0: 1, gap: 1.2 });
  A.fraction(ctx, 1040, 760, 300, 3, 4, { kind: 'circle' });
  A.tangram(ctx, 1460, 760, 220, { k: FILM.ramp(u, 2, 5) });
});
FILM.scene('sports', (u, shot) => {
  const { ctx } = FILM, S = KIT.sports, cv = S.court(ctx, 260, 120, 1400, 'basketball');
  S.formation(ctx, cv, [[0.3, 0.3, 4], [0.3, 0.7, 5], [0.42, 0.5, 7]], { team: 'a', k: FILM.ramp(u, 0, 1) });
  S.formation(ctx, cv, [[0.7, 0.35, 10], [0.7, 0.65, 11]], { team: 'b', k: FILM.ramp(u, 0.3, 1.3) });
  S.run(ctx, [cv.at(0.42, 0.5), cv.at(0.55, 0.42), cv.at(0.75, 0.5)], u, { t0: 1.2, t1: 3.4, who: { num: 7, team: 'a' }, ball: 'basketball' });
  S.timer(ctx, 1760, 220, 24 - Math.min(24, u * 3), { size: 54, label: '进攻时间' });
  S.score(ctx, 960, 960, 52, 48, { names: ['一班', '二班'] });
});
FILM.scene('game', (u, shot) => {
  const { ctx } = FILM, Px = KIT.pixel;
  Px.tiles(ctx, 120, 120, ['..T...~~~~..', '.....~~~~~..', '===========.', '.H.....T....', '..........T.'], 64);
  Px.sprite(ctx, 'hero', 200 + u * 80, 300, 7, { walk: true, t: u });
  Px.sprite(ctx, 'slime', 820, 420, 7, { t: u });
  Px.sprite(ctx, 'chest', 660, 430, 7, { open: u > 2, t: u });
  Px.sprite(ctx, 'coin', 980, 300, 7, { t: u });
  Px.bar(ctx, 1080, 160, 360, 0.72, { label: 'HP', max: 100 });
  Px.bar(ctx, 1080, 220, 360, 0.4, { label: 'MP', max: 50 });
  Px.menu(ctx, 1240, 300, ['攻击', '防御', '道具', '逃跑'], Math.floor(u) % 4, { w: 380, title: '指令' });
  Px.dialog(ctx, 120, 640, 1680, 220, '勇者打开了宝箱，得到了【分数卡】！要用它吗？', u, { name: '旁白', portrait: 'hero', t0: 0.5 });
});
FILM.scene('toys', (u, shot) => {
  const { ctx } = FILM, P = KIT.people, I = KIT.icons;
  P.person(ctx, 520, 900, 1.1, { pose: 'wave', mood: 'happy', t: u, outfit: 'uniform', blink: P.blinkAt(u, 1) });
  P.person(ctx, 900, 900, 1.1, { sex: 'girl', hair: { style: 'twin' }, pose: 'cheer', mood: 'happy', t: u });
  I.icon(ctx, 'apple', 1260, 640, 160, {});
  I.icon(ctx, 'rocket', 1480, 540, 180, {});
  I.icon(ctx, 'tv', 1440, 860, 170, { face: { mood: 'happy' }, limbs: { pose: 'wave', t: u } });
});
