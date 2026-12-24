// 包粽子（培智语文《端午粽》），10 秒。
// 画面是画布上的简易 3D：两片箬竹叶叠着，从中间折成漏斗（按圆锥展开面卷，每一帧都是同一张叶子），叶柄一头掖进去、长的一头留着；
// 放糯米、红枣、再盖糯米；长叶子折下来盖住，捏成三角；棉线绕两圈打结。每个动作都有手在做（平面画的手，位置跟着三维里的点走，按远近遮挡）。
// 课文里的词（箬竹叶、糯米、红枣、棉线、粽子）在东西第一次出现时贴着实物出现。
const { TL, W, H, ctx, clamp, lerp, sm, ramp, eio, eout, back, rng, FONT } = FILM;
const ST = TL.steps;

/* ── 小向量 ── */
const v = (x, y, z) => ({ x, y, z });
const add = (a, b) => v(a.x + b.x, a.y + b.y, a.z + b.z), sub = (a, b) => v(a.x - b.x, a.y - b.y, a.z - b.z);
const mul = (a, s) => v(a.x * s, a.y * s, a.z * s), dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z;
const cross = (a, b) => v(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
const norm = a => mul(a, 1 / (Math.hypot(a.x, a.y, a.z) || 1));
const vlerp = (a, b, u) => v(lerp(a.x, b.x, u), lerp(a.y, b.y, u), lerp(a.z, b.z, u));
const radial = p => Math.hypot(p.x, p.z);
function rotAxis(p, a, b, ang) { // 绕过 a、b 两点的轴转 ang（罗德里格斯公式）
  const k = norm(sub(b, a)), q = sub(p, a), c = Math.cos(ang), s = Math.sin(ang);
  return add(a, add(add(mul(q, c), mul(cross(k, q), s)), mul(k, dot(k, q) * (1 - c))));
}
const rotY = (p, th) => v(p.x * Math.cos(th) - p.z * Math.sin(th), p.y, p.x * Math.sin(th) + p.z * Math.cos(th));

/* ── 叶子：两片披针形箬竹叶叠着，上面一片往叶尖错开 SHIFT；叶柄一头剪掉。折漏斗的尖在叠好的叶子下边缘中间 ── */
const LW = 0.22, X0 = 0.3, SHIFT = 0.05, XA = 0.53, AY = -0.112;
const halfW = x => x <= 0.36 ? LW / 2 * Math.pow(Math.sin(Math.PI / 2 * clamp(x / 0.36)), 0.55) : LW / 2 * Math.pow(Math.max(0, Math.cos(Math.PI / 2 * (x - 0.36) / 0.64)), 0.85);
const SA1 = 0.438, ISA1 = 1 / SA1, CA1 = Math.sqrt(1 - SA1 * SA1), TANA = SA1 / CA1;
const PSI_FRONT = Math.PI / 2; // 正对镜头
// 平面叶子上的点 → 半顶角 α 的圆锥（isa = 1/sinα，1 是摊平）。叶子中线始终朝镜头，两头往后绕、在背后叠住。圆锥展开是扇形，卷的过程叶子不拉伸
function wrapPt(xs, y, isa, layer) {
  const dx = xs - XA, dy = y - AY, r = Math.hypot(dx, dy), ph = Math.atan2(dy, dx);
  const sa = 1 / isa, ca = Math.sqrt(Math.max(0, 1 - sa * sa)), psi = PSI_FRONT + (ph - Math.PI / 2) * isa;
  const d = 0.012 * ph / Math.PI * (isa - 1) / (ISA1 - 1) - 0.004 * layer; // 叶柄一头叠在外面；上面那片在里面（摊平时在上面）
  const rad = r * sa + d * ca, hgt = r * ca - d * sa;
  return v(rad * Math.cos(psi), hgt, rad * Math.sin(psi));
}
const Y_LID = 0.2; // 叶口高度（正面最低处约 0.19）

// 掖叶柄：叶柄一头高出叶口的部分，往里翻下去贴着内壁
function tuckPt(P, xs, u) {
  const wb = 1 - sm((xs - (XA - 0.1)) / 0.08); if (wb <= 0) return P;
  const e = (P.y - Y_LID) / CA1; if (e <= 0) return P;
  const psi = Math.atan2(P.z, P.x), ht = Math.max(0.03, Y_LID - e * CA1), rt = ht * TANA - 0.01;
  return vlerp(P, v(rt * Math.cos(psi), ht, rt * Math.sin(psi)), u * wb);
}
// 盖：长叶子从正后方翻过来盖住叶口，过了前沿顺着正面垂下；其余冒出叶口的小边各自往里压平。先算盖好后的位置，翻的过程是绕后沿转再贴过去
const RHO = Y_LID * TANA + 0.006, DOME = 0.025, MARGIN = 0.004;
const DIR = v(Math.cos(PSI_FRONT), 0, Math.sin(PSI_FRONT)), TAN = v(Math.sin(PSI_FRONT), 0, -Math.cos(PSI_FRONT));
const O = v(0, Y_LID, 0), HB = add(O, mul(DIR, -RHO));
const S_ROT = (() => { const tip = wrapPt(1, 0, ISA1, 0); return radial(rotAxis(tip, HB, add(HB, TAN), 0.3)) < radial(tip) ? 1 : -1; })();
function lidTarget(P, xl, vv, layer) {
  const e = (P.y - Y_LID) / CA1; if (e <= 0) return P;
  const l0 = vv * 0.7 * RHO, ad = -Math.sqrt(RHO * RHO - l0 * l0) + e;
  const ls = vv * lerp(0.7, 0.97, sm(e / 0.06)) * RHO, edge = Math.sqrt(Math.max(0, RHO * RHO - ls * ls)) + MARGIN;
  let T;
  if (ad <= edge) { const q = (ad * ad + ls * ls) / (RHO * RHO); T = add(add(add(O, mul(DIR, ad)), mul(TAN, ls)), v(0, 0.004 + 0.004 * (1 - layer) + DOME * Math.max(0, 1 - q), 0)); }
  else {
    const f = ad - edge, l = lerp(ls, vv * halfW(xl), sm(f / 0.06)), h = Y_LID - f * CA1, rad = Math.max(0.02, h * TANA + 0.012 + 0.004 * (1 - layer)), ang = PSI_FRONT - l / rad;
    T = v(rad * Math.cos(ang), h, rad * Math.sin(ang));
  }
  return vlerp(P, T, sm(e / 0.04));
}
function foldPt(P, xs, xl, vv, layer, fu) {
  if (fu <= 0) return P;
  const e = (P.y - Y_LID) / CA1; if (e <= 0) return P;
  const wTail = sm((xs - 0.62) / 0.08);
  let out = P;
  if (wTail > 0) { const up = clamp(fu * 1.6 - clamp(e / 0.42) * 0.6); out = vlerp(P, vlerp(rotAxis(P, HB, add(HB, TAN), S_ROT * 2.1 * eio(up)), lidTarget(P, xl, vv, layer), sm(up)), wTail); }
  if (wTail < 1) { const psi = Math.atan2(P.z, P.x), rad = Math.max(0.01, RHO - e - 0.004), C2 = v(rad * Math.cos(psi), Y_LID + 0.002, rad * Math.sin(psi)); out = vlerp(vlerp(P, C2, eio(clamp(fu * 1.5))), out, wTail); }
  return out;
}
// 捏成三角：横截面从圆变成圆角三角（三瓣余弦，处处光滑；尖角的形变会让网格在棱上采出锯齿），一个面正对镜头
const TRI = psi => 1 + 0.28 * Math.cos(3 * (psi - (PSI_FRONT - Math.PI / 3)));
function triMorph(P, m) { if (m <= 0) return P; const r = radial(P); if (r < 1e-6) return P; const f = lerp(1, TRI(Math.atan2(P.z, P.x)), m); return v(P.x * f, P.y, P.z * f); }

/* ── 每帧的状态 ── */
const S = {};
function setState(t) {
  S.t = t;
  S.uc = eio(ramp(t, ST.curl[0], ST.curl[1]));
  S.isa = lerp(1, ISA1, S.uc);
  S.tuck = eio(ramp(t, ST.tuck[0], ST.tuck[1]));
  S.fu = ramp(t, ST.fold[0], ST.fold[1]);
  S.pm = eio(ramp(t, ST.pinch[0] + 0.1, ST.pinch[1] - 0.15));
  S.T = vlerp(v(-(X0 + 1 + SHIFT) / 2 + XA, 0.2, -LW / 2 + 0.05), v(0, 0.1, 0), S.uc);
  S.th = -0.22 * sm(ramp(t, ST.done - 0.2, 10)); // 最后转一点，看得见两个面
}
const W3 = p => add(rotY(p, S.th), S.T);
const cone = p => W3(triMorph(p, S.pm)); // 锥上的点（已折好之后）→ 世界
function leafPt(xs, vv, layer) {
  const xl = xs - layer * SHIFT, y = vv * halfW(xl);
  let P = wrapPt(xs, y, S.isa, layer);
  if (S.tuck > 0) P = tuckPt(P, xs, S.tuck);
  if (S.fu > 0) P = foldPt(P, xs, xl, vv, layer, S.fu);
  return W3(triMorph(P, S.pm));
}
const surf = (h, psi, out) => { const r = h * TANA + out; return v(r * Math.cos(psi), h, r * Math.sin(psi)); };

/* ── 镜头：关键帧 [时刻, 俯角, 距离, 注视点 x, y, z] ── */
const KEYS = [[0, 0.75, 2.5, 0, 0.13, 0.05], [0.9, 0.75, 2.5, 0, 0.13, 0.05], [2.2, 0.5, 2.6, 0, 0.3, 0], [2.85, 0.5, 2.4, 0.02, 0.24, 0], [3.3, 0.72, 1.9, 0.05, 0.16, 0], [5.25, 0.7, 1.9, 0.05, 0.16, 0],
  [5.6, 0.55, 2.1, 0, 0.26, 0.02], [6.4, 0.55, 1.7, 0, 0.2, 0.02], [7.9, 0.45, 1.6, 0, 0.17, 0.02], [8.3, 0.38, 1.75, -0.04, 0.14, 0.05], [9.3, 0.38, 1.75, -0.04, 0.14, 0.05], [10, 0.42, 1.85, 0, 0.15, 0]];
const F = 2900, CX = 960, CY = 430;
let C, R, U, Fw;
function setCam(t) {
  let i = 0; while (i < KEYS.length - 2 && t >= KEYS[i + 1][0]) i++;
  const a = KEYS[i], b = KEYS[i + 1], u = eio(ramp(t, a[0], b[0]));
  const e = lerp(a[1], b[1], u), D = lerp(a[2], b[2], u), tgt = v(lerp(a[3], b[3], u), lerp(a[4], b[4], u), lerp(a[5], b[5], u));
  C = add(tgt, v(0, D * Math.sin(e), D * Math.cos(e))); Fw = norm(sub(tgt, C)); R = v(1, 0, 0); U = cross(R, Fw);
}
function proj(p) { const d = sub(p, C), z = dot(d, Fw); return { x: CX + F * dot(d, R) / z, y: CY - F * dot(d, U) / z, z }; }
const px = z => F / z / 1000; // 0.001 单位在屏幕上多少像素

/* ── 桌上的东西：右边一碗泡好的糯米（勺子搁在碗里），右前一碟红枣，左前一卷棉线 ── */
const BOWL = v(0.43, 0, -0.04), DISH = v(0.3, 0, 0.3), SPOOL = v(-0.37, 0, 0.3);
const rnd = rng(18);
const GRAINS = [...Array(70)].map(() => ({ a: rnd() * Math.PI * 2, r: Math.sqrt(rnd()), rot: rnd() * Math.PI }));
const POUR = [ST.pour1, ST.pour2].flatMap(([a, b]) => [...Array(45)].map((_, k) => ({ t0: lerp(a, b - 0.2, k / 45 + rnd() * 0.01), a: rnd() * Math.PI * 2, r: Math.sqrt(rnd()) * 0.6, j: rnd() - 0.5, rot: rnd() * Math.PI })));
const SPARK = [...Array(8)].map((_, k) => ({ a: k / 8 * Math.PI * 2 + rnd() * 0.4, d: 0.16 + rnd() * 0.06, ph: rnd(), s: 0.7 + rnd() * 0.6 }));

// 米面：两勺。第一勺到 0.09，放枣，第二勺到 0.16 把枣盖住
const riceH = t => t < ST.pour1[0] + 0.05 ? 0 : t < ST.pour2[0] + 0.05 ? lerp(0.02, 0.09, eout(ramp(t, ST.pour1[0] + 0.05, ST.pour1[1] + 0.05))) : lerp(0.09, 0.16, eout(ramp(t, ST.pour2[0] + 0.05, ST.pour2[1] + 0.05)));
const DATE_REST = add(DISH, v(0, 0.018, -0.01));
const DATE_IN = v(0, 0.09 + 0.25 * (0.09 * TANA - 0.006) + 0.01, 0); // 第一层米面正中

/* ── 两只手的轨迹：[时刻, 位置（世界坐标的函数）, 手势, 手指朝向（屏幕角度，0 朝上、顺时针为正）, 远近偏移] ── */
const endBase = () => leafPt(X0 + 0.035, 0, 0), endTip = () => leafPt(1.0, 0, 1);
const gripL = () => cone(surf(0.1, PSI_FRONT + 0.95, 0.03 - 0.012 * Math.sin(Math.PI * ramp(S.t, ST.pinch[0], ST.pinch[1]))));
const gripR = () => cone(surf(0.11, PSI_FRONT - 0.95, 0.03 - 0.012 * Math.sin(Math.PI * ramp(S.t, ST.pinch[0], ST.pinch[1]))));
const atBowl = () => add(BOWL, v(-0.02, 0.09, 0.0)), overCone = () => W3(v(0.07, 0.35, 0.05));
const atDish = () => add(DATE_REST, v(0.0, 0.02, 0)), overDrop = () => W3(v(0.02, 0.33, 0.03));
const tailTop = () => leafPt(0.93, 0, 0), lidTop = () => cone(v(0, Y_LID + 0.045, 0.02));
const helix = s => { const h = lerp(0.13, 0.08, s), a = PSI_FRONT - (1 - s) * 2 * Math.PI * 2, r = h * TANA + 0.016 + 0.01 * Math.max(0, Math.cos(a - PSI_FRONT)) ** 0.7; return cone(v(r * Math.cos(a), h, r * Math.sin(a))); };
const tieU = t => eio(ramp(t, ST.tie[0] + 0.15, ST.tie[1] - 0.25));
const atString = () => add(helix(tieU(S.t)), v(0.012, 0.01, 0.02));
const offRight = () => W3(v(0.8, 0.32, 0.4));
const LH = [[0, endBase, 'pinch', 1.35], [2.45, endBase, 'pinch', 1.1], [2.95, gripL, 'grip', 1.45, -0.2], [10, gripL, 'grip', 1.45, -0.2]];
const RH = [[0, endTip, 'pinch', -1.35], [2.4, endTip, 'pinch', -1.0], [2.95, atBowl, 'spoon', -0.55], [3.15, atBowl, 'spoon', -0.55], [3.35, overCone, 'spoon', -0.45],
  [3.5, overCone, 'spoon', -1.35], [3.72, overCone, 'spoon', -1.35], [3.85, atDish, 'pinch', -0.35], [3.98, atDish, 'pinch', -0.35], [4.28, overDrop, 'pinch', -0.35], [4.45, overDrop, 'pinch', -0.35],
  [4.62, atBowl, 'spoon', -0.55], [4.78, atBowl, 'spoon', -0.55], [4.95, overCone, 'spoon', -0.45], [5.08, overCone, 'spoon', -1.35], [5.27, overCone, 'spoon', -1.35],
  [5.5, tailTop, 'open', 2.7, -0.05], [6.45, tailTop, 'open', 3.0, -0.05], [6.62, lidTop, 'open', 3.05, -0.08], [6.85, gripR, 'grip', -1.45, -0.2], [7.95, gripR, 'grip', -1.45, -0.2],
  [8.12, atString, 'pinch', -0.55, -0.01], [9.25, atString, 'pinch', -0.55, -0.01], [9.5, offRight, 'open', -0.8], [10, offRight, 'open', -0.8]];
function handAt(track, t) {
  let i = 0; while (i < track.length - 2 && t >= track[i + 1][0]) i++;
  const a = track[i], b = track[i + 1], u = eio(ramp(t, a[0], b[0]));
  const p = vlerp(a[1](), b[1](), u);
  return { p, pose: u < 0.5 ? a[2] : b[2], ang: lerp(a[3], b[3], u), dz: lerp(a[4] || 0, b[4] || 0, u) };
}
const NU = 46, NV = 8;
const COLS = [[[58, 128, 56], [126, 176, 86]], [[72, 142, 64], [140, 188, 98]]]; // [外面, 里面]，上面那片略浅
const EDGE = 'rgb(28,70,30)';
const LDIR = norm(v(-0.45, 0.85, 0.55));
const rgb = (c, k, a = 1) => `rgba(${Math.round(c[0] * k)},${Math.round(c[1] * k)},${Math.round(c[2] * k)},${a})`;

FILM.draw = t => {
  setState(t); setCam(t);
  const prims = [];

  /* 背景：墙和桌面 */
  const hz = proj(v(0, 0, -2.4)).y;
  let g = ctx.createLinearGradient(0, 0, 0, Math.max(1, hz));
  g.addColorStop(0, '#fbf1df'); g.addColorStop(1, '#f3e1c3');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, Math.max(0, hz));
  g = ctx.createLinearGradient(0, hz, 0, H); g.addColorStop(0, '#dcb47f'); g.addColorStop(1, '#c69358');
  ctx.fillStyle = g; ctx.fillRect(0, hz, W, H - hz);
  ctx.strokeStyle = 'rgba(120,70,30,0.16)'; ctx.lineWidth = 2;
  for (let z = -2.2; z < 1.6; z += 0.3) { const y = proj(v(0, 0, z)).y; if (y > hz + 2) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); } }

  /* 影子 */
  { const c0 = proj(v(S.T.x, 0, S.T.z)), e = proj(v(S.T.x + 0.13, 0, S.T.z)), f = proj(v(S.T.x, 0, S.T.z + 0.13));
    ctx.save(); ctx.globalAlpha = 0.22 + 0.08 * S.uc; ctx.fillStyle = '#5a3a1a'; ctx.filter = 'blur(16px)';
    ctx.beginPath(); ctx.ellipse(c0.x, c0.y, Math.abs(e.x - c0.x) * lerp(2.2, 1, S.uc), Math.abs(f.y - c0.y) + 4, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }

  /* 桌上的东西 */
  const rh = handAt(RH, t), lh = handAt(LH, t);
  drawBowl(BOWL, rh.pose !== 'spoon');
  drawDish(DISH, t);
  drawSpool(SPOOL);

  /* 叶子：两片，网格点 → 卷 → 掖 → 盖 → 捏 → 屏幕 */
  const edgeA = 1 - 0.65 * ramp(t, ST.fold[0] + 0.6, ST.fold[1]); // 包起来以后叶边的螺旋描边调淡
  for (const layer of (S.fu >= 1 ? [0] : [0, 1])) { // 盖好后里面那片完全看不见，不画，免得两层排序交错
    const G = [], Gw = [];
    for (let i = 0; i <= NU; i++) {
      const xl = lerp(X0, 1, i / NU), xs = xl + layer * SHIFT, row = [], roww = [];
      for (let j = 0; j <= NV; j++) { const w = leafPt(xs, j / NV * 2 - 1, layer); roww.push(w); row.push(proj(w)); }
      G.push(row); Gw.push(roww);
    }
    const col = COLS[layer];
    for (let i = 0; i < NU; i++) for (let j = 0; j < NV; j++) {
      const a = Gw[i][j], b = Gw[i + 1][j], c = Gw[i + 1][j + 1], d = Gw[i][j + 1];
      let n = norm(cross(sub(b, a), sub(d, a)));
      const ctr = mul(add(add(a, b), add(c, d)), 0.25), outside = dot(n, sub(C, ctr)) > 0; if (!outside) n = mul(n, -1);
      const shade = 0.6 + 0.42 * Math.max(0, dot(n, LDIR));
      const P = [G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]], z = (P[0].z + P[1].z + P[2].z + P[3].z) / 4;
      const cc = outside ? col[0] : col[1];
      prims.push({ z, draw: () => {
        ctx.beginPath(); ctx.moveTo(P[0].x, P[0].y); for (let k = 1; k < 4; k++) ctx.lineTo(P[k].x, P[k].y); ctx.closePath();
        const fill = rgb(cc, shade); ctx.fillStyle = fill; ctx.fill(); ctx.strokeStyle = fill; ctx.lineWidth = 1.2; ctx.stroke();
        const k = px(z);
        if (j > 0) { ctx.beginPath(); ctx.moveTo(P[0].x, P[0].y); ctx.lineTo(P[1].x, P[1].y); ctx.strokeStyle = rgb([235, 245, 200], shade, j === NV / 2 ? 0.5 : 0.22); ctx.lineWidth = (j === NV / 2 ? 2.2 : 1.1) * k; ctx.stroke(); }
        ctx.strokeStyle = EDGE; ctx.globalAlpha = edgeA; ctx.lineWidth = 2.4 * k; ctx.lineCap = 'round';
        if (j === 0) { ctx.beginPath(); ctx.moveTo(P[0].x, P[0].y); ctx.lineTo(P[1].x, P[1].y); ctx.stroke(); }
        if (j === NV - 1) { ctx.beginPath(); ctx.moveTo(P[3].x, P[3].y); ctx.lineTo(P[2].x, P[2].y); ctx.stroke(); }
        if (i === 0) { ctx.beginPath(); ctx.moveTo(P[0].x, P[0].y); ctx.lineTo(P[3].x, P[3].y); ctx.stroke(); }
        ctx.globalAlpha = 1;
      } });
    }
  }

  /* 糯米：米面（扇形小块）+ 米粒，和叶子一起排远近；捏三角时跟着变形 */
  const hr = riceH(t);
  if (hr > 0) {
    const rr0 = Math.max(0.004, hr * TANA - 0.008), dome = 0.25 * rr0, cp = proj(cone(v(0, hr + dome, 0))), N = 30, ring = [];
    for (let k = 0; k <= N; k++) { const a = k / N * Math.PI * 2; ring.push(proj(cone(v(rr0 * Math.cos(a), hr, rr0 * Math.sin(a))))); }
    for (let k = 0; k < N; k++) {
      const p1 = ring[k], p2 = ring[k + 1], z = (cp.z + p1.z + p2.z) / 3, sh = 0.9 + 0.1 * Math.cos(k / N * Math.PI * 2 + 1);
      prims.push({ z, draw: () => { ctx.beginPath(); ctx.moveTo(cp.x, cp.y); ctx.lineTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.closePath(); const f = rgb([250, 247, 238], sh); ctx.fillStyle = f; ctx.fill(); ctx.strokeStyle = f; ctx.lineWidth = 1.2; ctx.stroke(); } });
    }
    for (const gr of GRAINS) {
      const r2 = gr.r * rr0 * 0.92, p = proj(cone(v(r2 * Math.cos(gr.a), hr + dome * (1 - gr.r * gr.r), r2 * Math.sin(gr.a))));
      prims.push({ z: p.z - 0.002, draw: () => grain(p, gr.rot, 0.8) });
    }
  }
  /* 勺里倒出来的米粒 */
  for (const gr of POUR) {
    const f = (t - gr.t0) / 0.3; if (f < 0 || f > 1) continue;
    const hEnd = riceH(gr.t0 + 0.3) || 0.03, end = cone(v(gr.r * 0.05 * Math.cos(gr.a), hEnd, gr.r * 0.05 * Math.sin(gr.a)));
    const start = handAt(RH, gr.t0).p, p3 = v(lerp(start.x, end.x, f) + gr.j * 0.008, lerp(start.y, end.y, f * f), lerp(start.z, end.z, f)), p = proj(p3);
    prims.push({ z: p.z, draw: () => grain(p, gr.rot + f * 3, 0.95) });
  }

  /* 红枣：碟子里 → 手捏着 → 放进漏斗正中（第二勺米盖住） */
  if (t >= ST.date[0] + 0.2) {
    let p3;
    if (t < 4.4) p3 = add(rh.p, v(0, -0.012, 0.012));
    else { const dropT = ramp(t, 4.4, 4.55); p3 = vlerp(add(handAt(RH, 4.4).p, v(0, -0.012, 0.012)), cone(DATE_IN), dropT * dropT); }
    const p = proj(p3), land = t > 4.55 ? 1 + 0.15 * Math.sin(Math.min(1, (t - 4.55) / 0.2) * Math.PI) : 1;
    prims.push({ z: p.z - (t < 4.4 ? 0.03 : 0.003), draw: () => dateDraw(p.x, p.y, px(p.z), 0.35, land) });
  }

  /* 棉线：从线卷拉过来，绕两圈，在正面打结 */
  if (t >= ST.tie[0]) {
    const tu = tieU(t), NS = 120, nOn = Math.floor(NS * tu);
    let prev = proj(helix(0));
    for (let k = 1; k <= nOn; k++) {
      const cur = proj(helix(k / NS)), a = prev, z = (a.z + cur.z) / 2;
      prims.push({ z: z - 0.004, draw: () => string2(a, cur, px(z)) });
      prev = cur;
    }
    if (t < ST.tie[1] - 0.15) { // 线卷到手里这一段，打完结剪断
      const from = proj(add(SPOOL, v(0, 0.035, 0))), to = proj(rh.p), z = to.z;
      prims.push({ z: z - 0.004, draw: () => { ctx.lineCap = 'round'; ctx.strokeStyle = '#8a6d45'; ctx.lineWidth = 6.5; ctx.beginPath(); ctx.moveTo(from.x, from.y); ctx.quadraticCurveTo((from.x + to.x) / 2, Math.max(from.y, to.y) + 30, to.x, to.y); ctx.stroke(); ctx.strokeStyle = '#fbf3df'; ctx.lineWidth = 4; ctx.stroke(); } });
    }
    const bowU = ramp(t, ST.tie[1] - 0.25, ST.tie[1] + 0.05);
    if (bowU > 0) { const p = proj(helix(1)); prims.push({ z: p.z - 0.03, draw: () => bow(p.x, p.y, px(p.z) * back(bowU)) }); }
  }

  /* 两只手 */
  for (const [hh, mirror] of [[lh, true], [rh, false]]) {
    const p = proj(hh.p), spoonRice = hh.pose === 'spoon' ? spoonFill(t) : 0;
    prims.push({ z: p.z + hh.dz, draw: () => hand(p.x, p.y, hh.ang, 1.1 * px(p.z), hh.pose, mirror, spoonRice) });
  }

  prims.sort((a, b) => b.z - a.z);
  for (const p of prims) p.draw();

  /* 完成：小星星 */
  if (t > ST.done) for (const s of SPARK) {
    const a = Math.max(0, Math.sin(((t - ST.done) * 1.4 + s.ph) * Math.PI * 2)) * sm(ramp(t, ST.done, ST.done + 0.2));
    const p = proj(add(S.T, v(s.d * 1.3 * Math.cos(s.a), 0.13 + s.d * Math.sin(s.a), 0.05)));
    star(p.x, p.y, 30 * s.s * a, a);
  }
  labels(t);
  ui(t);
  if (t < 0.25) { ctx.fillStyle = `rgba(251,241,223,${1 - t / 0.25})`; ctx.fillRect(0, 0, W, H); }
};

// 勺里的米：舀起来满，倒的时候倒空
function spoonFill(t) {
  for (const [p0, p1] of [ST.pour1, ST.pour2]) if (t >= p0 - 0.45 && t <= p1 + 0.1) return 1 - ramp(t, p0, p1);
  return 0;
}

/* ── 画件 ── */
const SKIN = '#f6cfaa', SKIN_D = '#b8805a', SLEEVE = '#7fb2e5', SLEEVE_D = '#4a80bb';
function rr(x, y, w, h, r) { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); }
function cap(x1, y1, x2, y2, r) { // 手指：带描边的圆头粗线
  ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2);
  ctx.strokeStyle = SKIN_D; ctx.lineWidth = 2 * r + 5; ctx.stroke(); ctx.strokeStyle = SKIN; ctx.lineWidth = 2 * r; ctx.stroke();
}
// 手：画手背，手指朝局部 -y。锚点是手上“干活”的那一点：捏的指尖、握的指节、按的掌心、勺子的勺心
const ANCHOR = { open: [0, -10], grip: [0, -30], pinch: [-24, -62], spoon: [-12, -122] };
function hand(x, y, ang, k, pose, mirror, spoonRice = 0) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(mirror ? -k : k, k);
  const [ax, ay] = ANCHOR[pose]; ctx.translate(-ax, -ay);
  ctx.lineJoin = 'round';
  ctx.fillStyle = SLEEVE; ctx.strokeStyle = SLEEVE_D; ctx.lineWidth = 3; rr(-34, 44, 68, 80, 14); ctx.fill(); ctx.stroke();
  ctx.fillStyle = SKIN; ctx.strokeStyle = SKIN_D; ctx.lineWidth = 3;
  if (pose === 'spoon') { // 勺子在手后面伸出去
    ctx.lineCap = 'round'; ctx.strokeStyle = '#8e877b'; ctx.lineWidth = 13; ctx.beginPath(); ctx.moveTo(8, 30); ctx.lineTo(-8, -98); ctx.stroke();
    ctx.strokeStyle = '#ebe7df'; ctx.lineWidth = 9; ctx.stroke();
    ctx.fillStyle = '#ebe7df'; ctx.strokeStyle = '#8e877b'; ctx.lineWidth = 3; ctx.beginPath(); ctx.ellipse(-12, -122, 25, 17, 0.1, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    if (spoonRice > 0.02) { ctx.fillStyle = '#fffdf6'; ctx.strokeStyle = 'rgba(170,160,135,0.9)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.ellipse(-12, -126, 21 * Math.sqrt(spoonRice), 12 * Math.sqrt(spoonRice), 0.1, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); }
    ctx.fillStyle = SKIN; ctx.strokeStyle = SKIN_D; ctx.lineWidth = 3;
  }
  if (pose === 'open') {
    ctx.beginPath(); ctx.moveTo(-27, 50); ctx.bezierCurveTo(-33, 20, -32, -20, -30, -42); ctx.quadraticCurveTo(-28, -64, -12, -65); ctx.lineTo(12, -65); ctx.quadraticCurveTo(28, -64, 30, -42); ctx.bezierCurveTo(32, -20, 33, 20, 27, 50); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(184,128,90,0.75)'; for (const fx of [-15, 0, 15]) { ctx.beginPath(); ctx.moveTo(fx, -63); ctx.lineTo(fx * 1.05, -30); ctx.stroke(); }
    cap(-24, 16, -48, -16, 10.5);
  } else if (pose === 'grip' || pose === 'spoon') {
    ctx.beginPath(); ctx.moveTo(-27, 50); ctx.bezierCurveTo(-33, 20, -32, -10, -30, -30); ctx.quadraticCurveTo(-26, -52, 0, -54); ctx.quadraticCurveTo(26, -52, 30, -30); ctx.bezierCurveTo(32, -10, 33, 20, 27, 50); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(184,128,90,0.75)'; for (const fx of [-15, 0, 15]) { ctx.beginPath(); ctx.moveTo(fx, -52); ctx.lineTo(fx, -32); ctx.stroke(); }
    cap(-26, 14, -36, -34, 10.5);
  } else { // pinch：拇指和食指捏在一起，其余三指握着
    ctx.beginPath(); ctx.moveTo(-26, 50); ctx.bezierCurveTo(-32, 25, -30, 0, -26, -10); ctx.lineTo(24, -12); ctx.bezierCurveTo(30, 0, 32, 25, 26, 50); ctx.closePath(); ctx.fill(); ctx.stroke();
    rr(-6, -38, 32, 32, 14); ctx.fill(); ctx.stroke();
    cap(-12, -6, -22, -56, 9.5);
    cap(-28, 22, -27, -50, 10.5);
  }
  ctx.restore();
}
function grain(p, rot, a) {
  const k = px(p.z); ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(rot); ctx.globalAlpha = a;
  ctx.fillStyle = '#fffdf6'; ctx.strokeStyle = 'rgba(170,160,135,0.85)'; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.ellipse(0, 0, 6.5 * k, 3.2 * k, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.restore();
}
function dateDraw(x, y, k, rot, squash = 1) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(squash, 1 / squash);
  const rx = 26 * k, ry = 16 * k, g = ctx.createRadialGradient(-rx * 0.3, -ry * 0.4, 1, 0, 0, rx);
  g.addColorStop(0, '#f05a4a'); g.addColorStop(0.55, '#c6262e'); g.addColorStop(1, '#7c1218');
  ctx.fillStyle = g; ctx.strokeStyle = '#5a0c10'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.fillStyle = 'rgba(255,255,255,0.55)'; ctx.beginPath(); ctx.ellipse(-rx * 0.35, -ry * 0.45, rx * 0.28, ry * 0.18, -0.3, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = '#6b4a2a'; ctx.lineWidth = 2.5 * k; ctx.beginPath(); ctx.moveTo(rx * 0.95, 0); ctx.lineTo(rx * 1.15, -ry * 0.25); ctx.stroke();
  ctx.restore();
}
function ellipseOn(c, r) { const p = proj(c), e = proj(add(c, v(r, 0, 0))), f = proj(add(c, v(0, 0, r))); return { p, rx: Math.abs(e.x - p.x), ry: Math.abs(f.y - p.y) }; }
function drawBowl(c, spoonIn) {
  const top = add(c, v(0, 0.075, 0)), { p, rx, ry } = ellipseOn(top, 0.095), k = px(p.z), bh = 72 * k;
  ctx.fillStyle = 'rgba(90,50,20,0.22)'; ctx.beginPath(); ctx.ellipse(p.x + 6, p.y + bh + 6, rx * 0.72, ry * 0.7, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = '#fbf8ef'; ctx.beginPath(); ctx.ellipse(p.x, p.y, rx, ry, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = '#ffffff'; ctx.beginPath(); ctx.ellipse(p.x, p.y - ry * 0.2, rx * 0.86, ry * 0.8, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(170,160,135,0.55)'; for (let i = 0; i < 26; i++) { const a = i * 2.39, r = Math.sqrt(i / 26) * 0.8; ctx.beginPath(); ctx.ellipse(p.x + Math.cos(a) * rx * r, p.y - ry * 0.2 + Math.sin(a) * ry * r, 5 * k, 2.4 * k, a, 0, Math.PI * 2); ctx.fill(); }
  if (spoonIn) { ctx.lineCap = 'round'; ctx.strokeStyle = '#8e877b'; ctx.lineWidth = 12 * k; ctx.beginPath(); ctx.moveTo(p.x - rx * 0.1, p.y - ry * 0.3); ctx.lineTo(p.x + rx * 0.9, p.y - ry * 2.6); ctx.stroke(); ctx.strokeStyle = '#ebe7df'; ctx.lineWidth = 8 * k; ctx.stroke(); }
  const g = ctx.createLinearGradient(p.x - rx, 0, p.x + rx, 0); g.addColorStop(0, '#f4f1ea'); g.addColorStop(0.6, '#ffffff'); g.addColorStop(1, '#d9d4c8');
  ctx.fillStyle = g; ctx.strokeStyle = '#9a9384'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(p.x - rx, p.y); ctx.bezierCurveTo(p.x - rx, p.y + bh * 1.25, p.x + rx, p.y + bh * 1.25, p.x + rx, p.y); ctx.ellipse(p.x, p.y, rx, ry, 0, 0, Math.PI, false); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.strokeStyle = '#3d6fb0'; ctx.lineWidth = 5 * k; ctx.beginPath(); ctx.moveTo(p.x - rx * 0.97, p.y + bh * 0.25); ctx.bezierCurveTo(p.x - rx * 0.9, p.y + bh * 0.62, p.x + rx * 0.9, p.y + bh * 0.62, p.x + rx * 0.97, p.y + bh * 0.25); ctx.stroke();
  ctx.strokeStyle = '#9a9384'; ctx.lineWidth = 2; ctx.beginPath(); ctx.ellipse(p.x, p.y, rx, ry, 0, 0, Math.PI * 2); ctx.stroke();
}
function drawDish(c, t) {
  const { p, rx, ry } = ellipseOn(c, 0.09), k = px(p.z);
  ctx.fillStyle = 'rgba(90,50,20,0.22)'; ctx.beginPath(); ctx.ellipse(p.x + 4, p.y + 7, rx * 1.02, ry * 1.05, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = '#fdfbf5'; ctx.strokeStyle = '#3d6fb0'; ctx.lineWidth = 3; ctx.beginPath(); ctx.ellipse(p.x, p.y, rx, ry, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.strokeStyle = 'rgba(61,111,176,0.35)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.ellipse(p.x, p.y, rx * 0.72, ry * 0.72, 0, 0, Math.PI * 2); ctx.stroke();
  const stay = [[-0.035, 0.012, 0.4], [0.032, 0.02, -0.5]]; if (t < ST.date[0] + 0.2) stay.push([0, -0.01, 0.35]);
  for (const [dx, dz, r] of stay) { const q = proj(add(c, v(dx, 0.018, dz))); dateDraw(q.x, q.y, k, r); }
}
function drawSpool(c) {
  const { p, rx } = ellipseOn(c, 0.065), k = px(p.z);
  ctx.fillStyle = 'rgba(90,50,20,0.22)'; ctx.beginPath(); ctx.ellipse(p.x + 4, p.y + 6, rx * 1.05, rx * 0.5, 0, 0, Math.PI * 2); ctx.fill();
  for (let i = 0; i < 7; i++) { const y = p.y - i * 5 * k; ctx.strokeStyle = '#8a6d45'; ctx.lineWidth = 7 * k; ctx.beginPath(); ctx.ellipse(p.x, y, rx, rx * 0.42, 0, 0, Math.PI * 2); ctx.stroke(); ctx.strokeStyle = '#fbf3df'; ctx.lineWidth = 4.5 * k; ctx.stroke(); }
}
function string2(a, b, k) { ctx.lineCap = 'round'; ctx.strokeStyle = '#8a6d45'; ctx.lineWidth = 8.5 * k; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); ctx.strokeStyle = '#fbf3df'; ctx.lineWidth = 5.5 * k; ctx.stroke(); }
function bow(x, y, k) {
  if (k <= 0) return;
  ctx.save(); ctx.translate(x, y); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  const loop = s => { ctx.beginPath(); ctx.moveTo(0, 0); ctx.bezierCurveTo(s * 34 * k, -30 * k, s * 54 * k, -4 * k, s * 7 * k, 4 * k); ctx.stroke(); };
  const tail = s => { ctx.beginPath(); ctx.moveTo(0, 2 * k); ctx.quadraticCurveTo(s * 12 * k, 22 * k, s * 22 * k, 40 * k); ctx.stroke(); };
  for (const [c, w] of [['#8a6d45', 9], ['#fbf3df', 5.8]]) { ctx.strokeStyle = c; ctx.lineWidth = w * k; loop(-1); loop(1); tail(-1); tail(1); }
  ctx.fillStyle = '#fbf3df'; ctx.strokeStyle = '#8a6d45'; ctx.lineWidth = 2.5 * k; ctx.beginPath(); ctx.arc(0, 1 * k, 6 * k, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.restore();
}
function star(x, y, r, a) {
  if (r <= 0.5) return;
  ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = '#ffd34d'; ctx.shadowColor = 'rgba(255,200,60,0.8)'; ctx.shadowBlur = 16;
  ctx.beginPath(); for (let k = 0; k < 8; k++) { const ang = k * Math.PI / 4, q = k % 2 ? r * 0.28 : r; ctx.lineTo(x + q * Math.cos(ang), y + q * Math.sin(ang)); } ctx.closePath(); ctx.fill(); ctx.restore();
}

/* ── 课文词卡：东西第一次出现时贴着它出现（白底大字，一条线指着实物） ── */
const LABEL_STYLE = { 箬竹叶: ['#2f7a2f', () => leafPt(0.66, 0.6, 1), [-300, -210]], 糯米: ['#6b5a3a', () => handAt(RH, S.t).p, [230, -150]],
  红枣: ['#b3242c', () => (S.t < 4.4 ? add(handAt(RH, S.t).p, v(0, -0.012, 0.012)) : cone(DATE_IN)), [250, -170]], 棉线: ['#6b5a3a', () => add(SPOOL, v(0, 0.04, 0)), [60, -230]],
  粽子: ['#2f7a2f', () => cone(v(0, Y_LID + 0.02, 0)), [330, -150]] };
function labels(t) {
  for (const [word, t0, t1] of TL.labels) {
    if (t < t0 || t > t1) continue;
    const [color, anchor, [ox, oy]] = LABEL_STYLE[word], a = proj(anchor());
    const pop = back(ramp(t, t0, t0 + 0.28)), fade = 1 - ramp(t, t1 - 0.2, t1);
    ctx.save(); ctx.globalAlpha = Math.min(1, ramp(t, t0, t0 + 0.12)) * fade;
    ctx.font = `800 72px ${FONT}`; const tw = ctx.measureText(word).width, bw = tw + 60, bh = 104;
    const cx = clamp(a.x + ox, bw / 2 + 30, W - bw / 2 - 30), cy = clamp(a.y + oy, bh / 2 + 30, 760);
    ctx.strokeStyle = color; ctx.lineWidth = 4; ctx.setLineDash([2, 10]); ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(a.x, a.y); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = color; ctx.beginPath(); ctx.arc(a.x, a.y, 9, 0, Math.PI * 2); ctx.fill();
    ctx.translate(cx, cy); ctx.scale(pop, pop);
    ctx.shadowColor = 'rgba(80,40,10,0.25)'; ctx.shadowBlur = 16; ctx.shadowOffsetY = 4;
    ctx.fillStyle = '#fffaf0'; rr(-bw / 2, -bh / 2, bw, bh, 22); ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.strokeStyle = color; ctx.lineWidth = 5; ctx.stroke();
    ctx.fillStyle = color; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(word, 0, 4);
    ctx.restore();
  }
}

/* ── 标题、字幕 ── */
function ui(t) {
  ctx.save();
  ctx.font = `800 60px ${FONT}`; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.fillStyle = '#6b3d14'; ctx.fillText('包粽子', 64, 84);
  ctx.font = `600 30px ${FONT}`; ctx.fillStyle = '#d9761e'; ctx.fillText('《端午粽》', 66, 140);
  ctx.font = `500 26px ${FONT}`; ctx.textAlign = 'right'; ctx.fillStyle = 'rgba(90,60,30,0.55)'; ctx.fillText('示意动画', W - 40, H - 30);
  let cur = null; for (const l of TL.lines) if (t >= l[0] - 0.05 && t < l[0] + l[1] + 0.35) cur = l;
  if (cur) {
    const a = sm(ramp(t, cur[0] - 0.05, cur[0] + 0.12)) * (1 - ramp(t, cur[0] + cur[1] + 0.2, cur[0] + cur[1] + 0.35));
    ctx.globalAlpha = a; ctx.font = `800 60px ${FONT}`; ctx.textAlign = 'center';
    const tw = ctx.measureText(cur[2]).width, y = 960;
    ctx.fillStyle = 'rgba(255,250,240,0.9)'; rr(W / 2 - tw / 2 - 40, y - 46, tw + 80, 92, 46); ctx.fill();
    ctx.fillStyle = '#4a2c10'; ctx.fillText(cur[2], W / 2, y + 3);
  }
  ctx.restore();
}
