// 第二批积木一览：天文、时间轴、流程、界面、图表、乐谱。film.json 的 look 换成 datamap / software / news / score / wordcard / datafy 看各卡的样子
FILM.scene('astro', (u, shot) => {
  const { ctx, W, H } = FILM, A = KIT.astro;
  A.stars(ctx, u, { n: 160, area: [0, 0, W, H * 0.8] });
  A.solar(ctx, 620, 470, u, { scale: 0.78, tilt: 0.6, labels: true, planets: ['mercury', 'venus', 'earth', 'mars', 'jupiter', 'saturn'] });
  A.phases(ctx, 1500, 430, 230, u, {});
});
FILM.scene('timeline', (u, shot) => {
  const T = KIT.timeline;
  T.history(FILM.ctx, u, { events: [{ year: -221, label: '秦统一' }, { year: -202, label: '西汉建立' }, { year: 8, label: '新朝' }, { year: 25, label: '东汉建立' }, { year: 220, label: '三国开始' }], eras: [{ from: -221, to: -207, label: '秦' }, { from: -202, to: 8, label: '西汉' }, { from: 25, to: 220, label: '东汉' }], y: 520, t0: 0.5, step: 1 });
  T.counter(FILM.ctx, 1640, 180, u, { from: -221, to: 220, t0: 0.5, t1: 5, size: 70 });
});
FILM.scene('flow', (u, shot) => {
  const Fl = KIT.flow;
  Fl.chain(FILM.ctx, u, [{ text: '蒸发', icon: 'sun' }, { text: '凝结', icon: 'cloud' }, { text: '降水', icon: 'rain' }, { text: '径流', icon: 'drop' }], { y: 300, t0: 0.3, step: 0.8, flow: 1 });
  Fl.tree(FILM.ctx, { text: '三道防线', children: [{ text: '皮肤黏膜' }, { text: '体液杀菌' }, { text: '免疫细胞', children: [{ text: 'B 细胞' }, { text: 'T 细胞' }] }] }, 960, 560, u, { dx: 330, dy: 170, w: 240, h: 84, t0: 2.4, step: 0.7 });
});
FILM.scene('ui', (u, shot) => {
  const { ctx } = FILM, U = KIT.ui;
  U.code(ctx, 120, 120, 820, 460, u, 'def bmi(w, h):\n    # 体重除以身高的平方\n    return w / (h ** 2)\n\nprint(bmi(50, 1.6))', { t0: 0.3, cps: 26, hl: 3 });
  U.terminal(ctx, 120, 620, 820, 300, u, ['$ python bmi.py', '19.53', '$ echo 完成', '完成'], { t0: 3 });
  const s = U.phone(ctx, 1420, 520, 760, {});
  U.chat(ctx, s.x, s.y + 10, s.w, u, [{ who: '小明', text: '二分法猜数字怎么最快？', at: 0.4 }, { who: '老师', text: '每次猜中间，范围砍一半', me: true, at: 1.8 }, { who: '小明', text: '100 以内最多 7 次！', at: 3.4 }], { size: 22 });
  U.cursor(ctx, 760 + Math.sin(u) * 40, 420, { click: (u % 2) / 0.6 });
});
FILM.scene('chart', (u, shot) => {
  const { ctx, W } = FILM, Ch = KIT.chart;
  Ch.bars(ctx, 140, 520, 760, 330, [{ label: '春', value: 120 }, { label: '夏', value: 340 }, { label: '秋', value: 180 }, { label: '冬', value: 60 }], { u, t0: 0.3, unit: 'mm', hl: 1 });
  Ch.pie(ctx, 1460, 340, 190, [{ label: '海洋', value: 71 }, { label: '陆地', value: 29 }], { u, t0: 0.5, center: '地球' });
  Ch.pillars(ctx, 1040, 930, 820, [{ label: '北京', value: 600 }, { label: '上海', value: 1200 }, { label: '广州', value: 1800 }, { label: '海口', value: 1700 }], u, { h: 300, unit: 'mm', t0: 0.6 });
});
FILM.scene('music', (u, shot) => {
  const { ctx } = FILM, M = KIT.music;
  M.melody(ctx, 140, 160, 1100, [{ p: 'C4', d: 1, lyric: '一' }, { p: 'C4', d: 1, lyric: '闪' }, { p: 'G4', d: 1, lyric: '一' }, { p: 'G4', d: 1, lyric: '闪' }, { p: 'A4', d: 1, lyric: '亮' }, { p: 'A4', d: 1, lyric: '晶' }, { p: 'G4', d: 2, lyric: '晶' }], u, { bpm: 96, t0: 0.4 });
  M.jianpu(ctx, 200, 560, [{ n: 1, lyric: '一' }, { n: 1, lyric: '闪' }, { n: 5, lyric: '一' }, { n: 5, lyric: '闪' }, { n: 6, lyric: '亮' }, { n: 6, lyric: '晶' }, { n: 5, d: 2, lyric: '晶' }], u, { bpm: 96, t0: 0.4, size: 58 });
  M.keyboard(ctx, 1320, 160, 460, 220, { from: 'C4', octaves: 1, press: ['C4', 'G4'], labels: true });
  M.metronome(ctx, 1560, 860, 300, u, { bpm: 96 });
});
