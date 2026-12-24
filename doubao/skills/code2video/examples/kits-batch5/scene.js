// 第五批积木一览：小鸟俯冲护崽（KIT.character2d.bird）、图片切部件的骨骼动画（KIT.rig，图是 assets/sparrow.jpg）、动作人偶（KIT.body）、撕纸（KIT.paper.tear）
const { ctx, W, H } = FILM;
FILM.scene('birds', (u) => {
  KIT.nature.sky(ctx, { time: 'day' }); ctx.fillStyle = '#9ccc65'; ctx.fillRect(0, 820, W, H - 820);
  const C2 = KIT.character2d, k = Math.min(1, Math.max(0, (u - 0.8) / 1.6)), e = k * k * (3 - 2 * k);
  C2.critter(ctx, 1500 - 60 * Math.min(1, u / 3), 900, 0.9, { species: 'dog', facing: -1, walk: u * 6 });
  C2.bird(ctx, 1080, 880, 0.9, { species: 'chick', eyes: 'scared', puff: 0.3 });
  const x = 300 + (930 - 300) * e, y = 200 + (880 - 200) * e, landed = k >= 1;
  C2.bird(ctx, x, y, 1.25, { species: 'sparrow', fly: !landed, flap: landed ? 0.5 + 0.4 * Math.sin(u * 30) : 0.5 + 0.5 * Math.sin(u * 40), pitch: landed ? 0 : -0.5 * (1 - e), puff: landed ? 1 : 0.4, eyes: 'angry', beak: landed ? 0.6 + 0.4 * Math.sin(u * 20) : 0 });
});
const sparrow = KIT.rig.make({ src: 'assets/sparrow.jpg', key: '#ffffff', anchor: [930, 900], parts: [
  { id: 'tail', parent: 'body', poly: [[560, 625], [748, 625], [748, 762], [560, 762]], pivot: [738, 705], z: 0 },
  { id: 'body', poly: [[712, 572], [962, 572], [992, 668], [1040, 702], [1118, 706], [1128, 918], [712, 918]], z: 1 },
  { id: 'wing', parent: 'body', poly: [[720, 702], [758, 648], [830, 628], [906, 628], [952, 656], [906, 704], [830, 726], [758, 726]], pivot: [935, 662], z: 2 },
  { id: 'head', parent: 'body', poly: [[956, 488], [1242, 488], [1242, 716], [1100, 716], [1040, 706], [988, 668], [956, 606]], pivot: [1010, 680], z: 3 } ] });
FILM.scene('rig', (u) => {
  KIT.nature.sky(ctx, { time: 'dawn' });
  const R = KIT.rig;
  for (const [x, s, ph] of [[620, 0.75, 0], [1360, 0.55, 1.3]]) {
    const pose = { wing: 30 * (0.5 + 0.5 * Math.sin(u * 14 + ph)), head: 9 * Math.sin(u * 3 + ph), tail: 12 * Math.sin(u * 6 + ph), root: { dy: -Math.abs(Math.sin(u * 4 + ph)) * 26 } };
    R.draw(ctx, sparrow, x, 900, s, pose, { shadow: true, flip: ph > 0 });
  }
});
FILM.scene('body', (u) => {
  ctx.fillStyle = '#f4efe6'; ctx.fillRect(0, 0, W, H);
  const B = KIT.body, moves = ['armsUp', 'armsSide', 'hips', 'squat', 'lungeL', 'lungeR', 'bendL', 'bendR', 'twistL', 'twistR', 'kneeUpL', 'kneeUpR', 'starOpen', 'stand', 'toeTouch', 'stand'].map(to => ({ to, beats: 1 }));
  const p = B.routine(u, moves, { bpm: 120, start: 0.5 });
  B.draw(ctx, 520, 930, 1.3, p, { label: '1' });
  B.draw(ctx, 1040, 930, 1.1, B.routine(u, [{ to: 'kneeUpR', beats: 1 }, { to: 'stand', beats: 1 }, { to: 'squat', beats: 1 }, { to: 'stand', beats: 1 }, { to: 'armsFront', beats: 2 }], { bpm: 120, start: 0.5 }), { view: 'side', color: '#e67e22' });
  for (let i = 0; i < 3; i++) B.draw(ctx, 1380 + i * 120, 560, 0.42, B.routine(u - i * 0.12, moves, { bpm: 120, start: 0.5 }), { color: ['#16a085', '#8e44ad', '#c0392b'][i] });
  B.counter(ctx, 1580, 760, u, { bpm: 120, start: 0.5, eights: 2, size: 110 });
  B.feet(ctx, [{ x: 1390, y: 980, rot: -10, side: 'L', at: 1 }, { x: 1470, y: 900, rot: 10, side: 'R', at: 2 }, { x: 1560, y: 960, rot: 30, side: 'L', at: 3 }], u, { size: 60 });
  if (u > 2) B.arrow(ctx, 1400, 940, 1470, 870, { bend: 30, width: 6 });
});
FILM.scene('tear', (u) => {
  ctx.fillStyle = '#e9e4da'; ctx.fillRect(0, 0, W, H);
  KIT.paper.tear(ctx, W / 2, H / 2 - 40, 700, 600, Math.min(1, u / 2.6), { wave: 26, waves: 3, sep: Math.max(0, (u - 2.8) / 1), fill: '#fffaf0' });
});
