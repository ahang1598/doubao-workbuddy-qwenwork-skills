// 积木：角色和室内场景（普通脚本，挂在 window.KIT.people）。画法跟风格卡走（剪纸投影 / 平涂细边 / 发光线框）。
//   person(ctx, x, y, s, o)   Q 版人物，(x, y) 是脚底，s=1 时小孩约 330 像素高。
//     o.kind 'kid'/'teen'/'adult'/'elder'；o.sex 'boy'/'girl'；o.skin、o.hair { style, color }、o.top、o.bottom、o.shoes
//       发型 style：short / spiky / bob / ponytail / twin / bun / long / bald（老人自动花白）
//     o.outfit 'tee'/'uniform'（白上衣深色裤，配 scarf 红领巾）/'hanfu'/'coat'/'labcoat'/'dress'/'apron'/'suit'；o.scarf true 或颜色；o.glasses
//     o.pose：stand / walk / run / wave / point / cheer / think / shrug / scared / hold / type / sit / jump / sleep / cry / hands（摊手讲解）/ facepalm
//     o.phase 走跑的相位（弧度，随时间加）；o.facing 1 / -1（朝右 / 朝左，脸和身子偏过去一点）；o.tilt 歪身子；o.target [x, y]（point 时指向画面上的点）
//     o.mood：happy / neutral / sad / surprise / angry / think / tired / scared / excited / sleepy；o.mouth 0–1（对口型，FILM.mouth 给）；o.blink 0/1；o.look [dx, dy] 眼珠方向
//     o.hold 拿在手上的图标名（'phone'、'book'…，要 icons 积木）；o.zzz 睡着冒 Z；o.sweat 冒汗；o.tears 流泪
//   box(ctx, x, y, s, o)      方块小人（纸箱脑袋，抖音 opus5.5 爆款那一路）：同样的 pose、mood、mouth、phase、hold
//   face(ctx, x, y, s, o)     只画一张脸（拟人：电视、病毒、原子、音符…）：o { mood, mouth, blink, look, evil 坏笑, teeth 尖牙, dot 豆豆眼, color 眼色, blush }
//   limbs(ctx, x, y, s, o)    给物件加小胳膊小腿：(x, y) 是物件中心，o { w, h, pose, phase, color, legs: false（只要胳膊）, arm 胳膊长（默认 70）, leg 腿长（默认 60） }
//                             图标拟人更省事：icons.icon(ctx, 'tv', x, y, 边长, { face: {…}, limbs: {…} })，大小自动配
//   room(ctx, t, o)           室内：o { wall, floor, window { x, y, w, h, time }, clock { x, y, r, time [时, 分] }, desk { x, y }, lamp, shelf, sofa, bed, door, rug, time }
//   blinkAt(t, seed)          自然眨眼（0/1）
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, sm } = F;
  const C = () => F.col(), ST = () => (F.look && F.look.style) || 'flat';
  const INK = () => '#3A2E2A';
  // 人物不跟“发光线框”走（线稿人看着像幽灵）：线框和光晕风格里都用平涂
  const PST = () => (ST() === 'line' || ST() === 'glow' ? 'flat' : ST());
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 3.5, stroke: o.stroke, alpha: o.alpha, style: PST() });
  const cap = (ctx, x1, y1, x2, y2, r, fill) => P(ctx, g => { const a = Math.atan2(y2 - y1, x2 - x1); g.arc(x1, y1, r, a + Math.PI / 2, a - Math.PI / 2); g.arc(x2, y2, r, a - Math.PI / 2, a + Math.PI / 2); g.closePath(); }, fill);
  const blinkAt = (t, seed = 0) => ((t * 0.31 + seed * 0.37) % 1 < 0.04 ? 1 : 0);
  const SKIN = ['#FBE1CC', '#F3CFB3', '#E8B894', '#C98E6A'];
  const HAIR = { boy: '#2E2522', girl: '#3B2A24', elder: '#D9D6D0' };
  // 身体比例：头半径、头心高、肩高、胯高、腿长、臂长、身宽
  const BODY = {
    kid: { hr: 64, hy: -232, sh: -166, hip: -88, leg: 88, arm: 72, w: 92 },
    teen: { hr: 58, hy: -282, sh: -214, hip: -110, leg: 110, arm: 92, w: 96 },
    adult: { hr: 56, hy: -318, sh: -252, hip: -124, leg: 124, arm: 106, w: 104 },
    elder: { hr: 56, hy: -306, sh: -240, hip: -118, leg: 118, arm: 100, w: 106 },
  };
  // 姿势：每只胳膊 [上臂角, 前臂相对弯曲]（0 朝下，正数往外抬），每条腿 [角度]；ph 是走跑相位
  function poseOf(name, ph = 0, t = 0) {
    const sw = Math.sin(ph), q = { L: [0.14, 0], R: [0.14, 0], legL: 0, legR: 0, bob: 0, lean: 0, hipDrop: 0 };
    switch (name) {
      case 'walk': Object.assign(q, { L: [0.12 + 0.32 * sw, -0.25], R: [0.12 - 0.32 * sw, -0.25], legL: 0.38 * sw, legR: -0.38 * sw, bob: -Math.abs(Math.cos(ph)) * 6 }); break;
      case 'run': Object.assign(q, { L: [0.25 + 0.75 * sw, -1.3], R: [0.25 - 0.75 * sw, -1.3], legL: 0.7 * sw, legR: -0.7 * sw, bob: -Math.abs(Math.cos(ph)) * 14, lean: 0.1 }); break;
      case 'wave': Object.assign(q, { R: [2.0, 0.55 + 0.35 * Math.sin(t * 9)] }); break;
      case 'point': Object.assign(q, { R: [1.45, 0.05] }); break;
      case 'cheer': Object.assign(q, { L: [2.25, 0.15 + 0.12 * Math.sin(t * 8)], R: [2.25, 0.15 + 0.12 * Math.sin(t * 8 + 1)], bob: -Math.abs(Math.sin(t * 6)) * 10 }); break;   // 双臂往外举成 V 字（往正上举，手会停在头顶像抱头）
      case 'think': Object.assign(q, { R: [-1.35, -1.65], L: [0.45, -1.7] }); break;
      case 'shrug': Object.assign(q, { L: [0.55, -1.25], R: [0.55, -1.25] }); break;
      case 'hands': Object.assign(q, { L: [0.45, -1.0], R: [0.6 + 0.1 * Math.sin(t * 3), -1.1] }); break;
      case 'scared': Object.assign(q, { L: [0.35, -2.35], R: [0.35, -2.35], bob: Math.sin(t * 40) * 1.5 }); break;
      case 'facepalm': Object.assign(q, { R: [0.35, -2.75] }); break;
      case 'hold': Object.assign(q, { R: [0.15, -1.45], L: [0.2, -1.1] }); break;
      case 'type': Object.assign(q, { L: [0.22, -1.45 + 0.08 * Math.sin(t * 14)], R: [0.22, -1.45 + 0.08 * Math.sin(t * 14 + 2)] }); break;
      case 'sit': Object.assign(q, { L: [0.18, -0.6], R: [0.18, -0.6], hipDrop: 1 }); break;
      case 'jump': Object.assign(q, { L: [2.4, 0.3], R: [2.4, 0.3], legL: 0.35, legR: -0.35, bob: -60 * Math.abs(Math.sin(t * 3)) }); break;
      case 'sleep': Object.assign(q, { L: [0.1, 0], R: [0.1, 0], lean: 0.18 }); break;
      case 'cry': Object.assign(q, { L: [0.3, -2.4], R: [0.3, -2.4] }); break;
    }
    return q;
  }
  function arm(ctx, sx, sy, side, a, b, len, thick, sleeve, skin, hold) {
    const dir = side;   // -1 左、1 右：往外是 side 方向
    const ex = sx + Math.sin(a) * len * 0.5 * dir, ey = sy + Math.cos(a) * len * 0.5;
    const a2 = a + b, hx = ex + Math.sin(a2) * len * 0.5 * dir, hy = ey + Math.cos(a2) * len * 0.5;
    cap(ctx, sx, sy, ex, ey, thick, sleeve); cap(ctx, ex, ey, hx, hy, thick * 0.9, sleeve);
    P(ctx, g => g.arc(hx, hy, thick * 0.78, 0, Math.PI * 2), skin);
    if (hold && K.icons) K.icons.icon(ctx, hold, hx + dir * 4, hy - 18, thick * 4.2, { on: true });
    return [hx, hy];
  }
  function eyes(ctx, x, y, s, o) {
    const ink = o.color || INK(), mood = o.mood || 'neutral', lk = o.look || [0, 0], sp = 22 * s, blink = o.blink > 0.5;
    const drawEye = (ex) => {
      if (blink || mood === 'sleepy') { ctx.save(); ctx.strokeStyle = ink; ctx.lineWidth = 4 * s; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(ex, y - 2 * s, 8 * s, 0.15 * Math.PI, 0.85 * Math.PI); ctx.stroke(); ctx.restore(); return; }
      if (mood === 'happy' || mood === 'excited') { ctx.save(); ctx.strokeStyle = ink; ctx.lineWidth = 5 * s; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(ex, y + 4 * s, 9 * s, 1.15 * Math.PI, 1.85 * Math.PI); ctx.stroke(); ctx.restore(); return; }
      if (mood === 'tired') { P(ctx, g => g.ellipse(ex, y, 7 * s, 8 * s, 0, 0, Math.PI * 2), ink, { stroke: null }); P(ctx, g => g.rect(ex - 10 * s, y - 12 * s, 20 * s, 9 * s), o.skin || SKIN[0], { stroke: null }); ctx.save(); ctx.strokeStyle = ink; ctx.lineWidth = 3 * s; ctx.beginPath(); ctx.moveTo(ex - 9 * s, y - 3 * s); ctx.lineTo(ex + 9 * s, y - 3 * s); ctx.stroke(); ctx.restore(); return; }
      if (mood === 'surprise' || mood === 'scared' || o.white) { const big = mood === 'scared' ? 0.55 : 0.75; P(ctx, g => g.ellipse(ex, y, 12 * s, 14 * s, 0, 0, Math.PI * 2), '#FFFFFF', { stroke: ink, lw: 2.5 * s }); P(ctx, g => g.arc(ex + lk[0] * 4 * s, y + lk[1] * 4 * s, 8 * s * big, 0, Math.PI * 2), ink, { stroke: null }); return; }
      P(ctx, g => g.ellipse(ex + lk[0] * 3 * s, y + lk[1] * 3 * s, 7 * s, 9 * s, 0, 0, Math.PI * 2), ink, { stroke: null });
      P(ctx, g => g.arc(ex + lk[0] * 3 * s + 2.5 * s, y + lk[1] * 3 * s - 3.5 * s, 2.6 * s, 0, Math.PI * 2), '#FFFFFF', { stroke: null });
    };
    drawEye(x - sp); drawEye(x + sp);
    // 眉毛
    // 眉毛：k>0 内端往下压（生气、坏笑），k<0 内端往上挑（难过、害怕）
    const k = { sad: -0.35, angry: 0.45, surprise: 0, scared: -0.3, think: 0.15 }[mood] ?? (o.evil ? 0.5 : null);
    if (k != null) { ctx.save(); ctx.strokeStyle = ink; ctx.lineWidth = 4.5 * s; ctx.lineCap = 'round'; for (const sd of [-1, 1]) { const bx = x + sd * sp, by = y - (mood === 'surprise' ? 24 : 18) * s, inX = bx - sd * 10 * s, outX = bx + sd * 10 * s; ctx.beginPath(); ctx.moveTo(inX, by + k * 10 * s); ctx.lineTo(outX, by - k * 10 * s); ctx.stroke(); } ctx.restore(); }
  }
  function mouthAt(ctx, x, y, s, o) {
    const ink = o.color || INK(), mood = o.mood || 'neutral', m = o.mouth || 0;
    ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    if (m > 0.05) { P(ctx, g => g.ellipse(x, y + 2 * s, 11 * s, (3 + 13 * m) * s, 0, 0, Math.PI * 2), '#7A2E2E', { stroke: null }); P(ctx, g => g.ellipse(x, y + (5 + 7 * m) * s, 7 * s, (2 + 4 * m) * s, 0, 0, Math.PI * 2), '#EF8A8A', { stroke: null }); ctx.restore(); return; }
    ctx.strokeStyle = ink; ctx.lineWidth = 4.5 * s;
    if (o.teeth || o.evil) { P(ctx, g => { g.moveTo(x - 20 * s, y - 4 * s); g.quadraticCurveTo(x, y + 22 * s, x + 20 * s, y - 4 * s); g.closePath(); }, '#5A1E2A', { stroke: null }); ctx.fillStyle = '#FFFFFF'; for (let i = 0; i < 4; i++) { const tx = x - 15 * s + i * 10 * s; ctx.beginPath(); ctx.moveTo(tx, y - 3 * s); ctx.lineTo(tx + 5 * s, y + 6 * s); ctx.lineTo(tx + 10 * s, y - 3 * s); ctx.fill(); } ctx.restore(); return; }
    ctx.beginPath();
    if (mood === 'happy' || mood === 'excited') { P(ctx, g => { g.moveTo(x - 14 * s, y - 2 * s); g.quadraticCurveTo(x, y + 20 * s, x + 14 * s, y - 2 * s); g.closePath(); }, '#7A2E2E', { stroke: null }); ctx.restore(); return; }
    if (mood === 'sad' || mood === 'tired') ctx.arc(x, y + 10 * s, 9 * s, 1.15 * Math.PI, 1.85 * Math.PI);
    else if (mood === 'surprise') { ctx.restore(); P(ctx, g => g.ellipse(x, y + 4 * s, 7 * s, 9 * s, 0, 0, Math.PI * 2), '#7A2E2E', { stroke: null }); return; }
    else if (mood === 'scared') { ctx.moveTo(x - 12 * s, y + 4 * s); for (let i = 1; i <= 6; i++) ctx.lineTo(x - 12 * s + i * 4 * s, y + 4 * s + (i % 2 ? -4 : 0) * s); }
    else if (mood === 'angry') { ctx.moveTo(x - 10 * s, y + 6 * s); ctx.lineTo(x + 10 * s, y + 4 * s); }
    else if (mood === 'think') { ctx.moveTo(x - 6 * s, y + 4 * s); ctx.lineTo(x + 8 * s, y + 2 * s); }
    else ctx.arc(x, y - 4 * s, 10 * s, 0.2 * Math.PI, 0.8 * Math.PI);
    ctx.stroke(); ctx.restore();
  }
  function face(ctx, x, y, s = 1, o = {}) {
    if (o.dot) { const ink = o.color || INK(); for (const sd of [-1, 1]) P(ctx, g => g.arc(x + sd * 20 * s, y, 6 * s, 0, Math.PI * 2), ink, { stroke: null }); }
    else eyes(ctx, x, y, s, { ...o, white: o.white ?? true });
    if (o.blush !== false) for (const sd of [-1, 1]) { ctx.save(); ctx.fillStyle = rgba('#F28B8B', 0.45); ctx.beginPath(); ctx.ellipse(x + sd * 38 * s, y + 18 * s, 10 * s, 6 * s, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
    mouthAt(ctx, x, y + 30 * s, s, o);
  }
  function hairBack(ctx, st, hx, hy, r, colr) {
    if (st === 'bob' || st === 'long' || st === 'ponytail' || st === 'twin') P(ctx, g => { g.moveTo(hx - r * 1.12, hy + (st === 'long' ? r * 1.5 : r * 0.55)); g.quadraticCurveTo(hx - r * 1.25, hy - r * 1.2, hx, hy - r * 1.12); g.quadraticCurveTo(hx + r * 1.25, hy - r * 1.2, hx + r * 1.12, hy + (st === 'long' ? r * 1.5 : r * 0.55)); g.closePath(); }, colr);
    if (st === 'ponytail') P(ctx, g => g.ellipse(hx + r * 1.0, hy - r * 0.2, r * 0.32, r * 0.75, -0.5, 0, Math.PI * 2), colr);
    if (st === 'twin') for (const sd of [-1, 1]) P(ctx, g => g.ellipse(hx + sd * r * 1.15, hy + r * 0.35, r * 0.3, r * 0.62, sd * 0.3, 0, Math.PI * 2), colr);
    if (st === 'bun') P(ctx, g => g.arc(hx, hy - r * 1.12, r * 0.4, 0, Math.PI * 2), colr);
  }
  function hairFront(ctx, st, hx, hy, r, colr) {
    if (st === 'bald') { for (const sd of [-1, 1]) P(ctx, g => g.ellipse(hx + sd * r * 0.92, hy - r * 0.05, r * 0.2, r * 0.42, 0, 0, Math.PI * 2), colr); return; }
    if (st === 'spiky') { P(ctx, g => { g.moveTo(hx - r * 1.02, hy - r * 0.05); for (let i = 0; i <= 8; i++) { const a = Math.PI + i / 8 * Math.PI, rr = i % 2 ? r * 1.32 : r * 1.06; g.lineTo(hx + Math.cos(a) * rr, hy + Math.sin(a) * rr * 0.98); } g.lineTo(hx + r * 1.02, hy - r * 0.05); g.quadraticCurveTo(hx, hy - r * 0.5, hx - r * 1.02, hy - r * 0.05); }, colr); return; }
    // 齐刘海或侧分：头顶一片，前面一排刘海
    P(ctx, g => { g.moveTo(hx - r * 1.04, hy + r * 0.05); g.quadraticCurveTo(hx - r * 1.1, hy - r * 1.08, hx, hy - r * 1.06); g.quadraticCurveTo(hx + r * 1.1, hy - r * 1.08, hx + r * 1.04, hy + r * 0.05);
      if (st === 'short') { g.quadraticCurveTo(hx + r * 0.7, hy - r * 0.48, hx + r * 0.1, hy - r * 0.42); g.quadraticCurveTo(hx - r * 0.5, hy - r * 0.62, hx - r * 1.04, hy + r * 0.05); }
      else { for (let i = 0; i <= 5; i++) { const xx = hx + r * 1.0 - i * r * 0.4, yy = hy - r * (i % 2 ? 0.28 : 0.4); g.quadraticCurveTo(xx + r * 0.1, hy - r * 0.62, xx, yy); } g.closePath(); } }, colr);
  }
  function person(ctx, x, y, s = 1, o = {}) {
    const c = C(), kind = o.kind || 'kid', B = BODY[kind] || BODY.kid, girl = o.sex === 'girl', t = o.t || 0;
    const skin = o.skin || (c.skin && ST() !== 'line' ? c.skin : SKIN[0]), hairSt = (o.hair && o.hair.style) || (kind === 'elder' ? 'bald' : girl ? 'bob' : 'short');
    const hairC = (o.hair && o.hair.color) || (kind === 'elder' ? HAIR.elder : girl ? HAIR.girl : HAIR.boy);
    const outfit = o.outfit || 'tee', top = o.top || (outfit === 'uniform' ? '#FFFFFF' : outfit === 'labcoat' || outfit === 'coat' && !o.top ? '#F4F4F2' : girl ? (c.c3 || '#F2A7A0') : (c.c4 || '#8DB5E2'));
    const bottom = o.bottom || (outfit === 'uniform' ? '#2E3A5C' : '#4A5878'), shoes = o.shoes || '#3A3F4B';
    const q = poseOf(o.pose || 'stand', o.phase || 0, t), facing = o.facing || 0, turn = facing * 8;
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.rotate((o.tilt || 0) + q.lean * (facing || 1));
    const bob = q.bob, drop = q.hipDrop ? B.leg * 0.45 : 0, hip = B.hip + bob + drop, sh = B.sh + bob + drop, hy = B.hy + bob + drop;
    if (o.shadow !== false && ST() !== 'line') { ctx.save(); ctx.fillStyle = 'rgba(40,30,30,0.16)'; ctx.beginPath(); ctx.ellipse(0, 4, B.w * 0.62, 12, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
    // 腿
    const legW = kind === 'kid' ? 17 : 19, legLen = q.hipDrop ? B.leg * 0.55 : B.leg;
    const leg = (dx, a) => { const fx = dx + Math.sin(a) * legLen, fy = hip + Math.cos(a) * legLen; cap(ctx, dx, hip, fx, fy - 6, legW, outfit === 'dress' && girl ? skin : bottom); P(ctx, g => g.ellipse(fx + 6 * (facing || 1), fy - 4, 22, 12, 0, 0, Math.PI * 2), shoes); };
    leg(-B.w * 0.22, q.legL); leg(B.w * 0.22, q.legR);
    hairBack(ctx, hairSt, turn * 0.5, hy, B.hr, hairC);
    // 身子：梯形上衣，下摆接裤子或裙子
    const w2 = B.w / 2;
    if (outfit === 'dress' || (girl && outfit === 'uniform' && o.skirt)) P(ctx, g => { g.moveTo(-w2 * 0.9, hip - 30); g.lineTo(w2 * 0.9, hip - 30); g.lineTo(w2 * 1.35, hip + 22); g.quadraticCurveTo(0, hip + 34, -w2 * 1.35, hip + 22); g.closePath(); }, outfit === 'dress' ? (o.top || c.c3 || '#F2A7A0') : bottom);
    else P(ctx, g => K.shots.rr(g, -w2 * 0.92, hip - 34, B.w * 0.92, 44, 12), bottom);
    const long = outfit === 'labcoat' || outfit === 'coat' || outfit === 'hanfu';
    P(ctx, g => { g.moveTo(-w2 * 0.86, sh); g.quadraticCurveTo(0, sh - 10, w2 * 0.86, sh); g.lineTo(w2 * (long ? 1.08 : 0.98), hip - (long ? -18 : 10)); g.quadraticCurveTo(0, hip - (long ? -26 : 2), -w2 * (long ? 1.08 : 0.98), hip - (long ? -18 : 10)); g.closePath(); }, top);
    if (outfit === 'hanfu') { ctx.save(); ctx.strokeStyle = shade(top, 0.7); ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(-w2 * 0.5, sh); ctx.lineTo(w2 * 0.25, hip - 50); ctx.moveTo(w2 * 0.5, sh); ctx.lineTo(-w2 * 0.1, hip - 60); ctx.stroke(); ctx.restore(); P(ctx, g => g.rect(-w2 * 0.98, hip - 52, B.w * 0.98, 14), o.sash || c.gold || '#B23A26', { stroke: null }); }
    if (outfit === 'labcoat' || outfit === 'coat') { ctx.save(); ctx.strokeStyle = shade(top, 0.8); ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(0, sh - 4); ctx.lineTo(0, hip + 20); ctx.stroke(); ctx.restore(); }
    if (outfit === 'apron') P(ctx, g => K.shots.rr(g, -w2 * 0.6, sh + 30, B.w * 0.6, hip - sh - 20, 10), o.apronColor || '#FFFFFF');
    if (outfit === 'suit') { P(ctx, g => { g.moveTo(-12, sh - 2); g.lineTo(0, sh + 40); g.lineTo(12, sh - 2); g.closePath(); }, '#FFFFFF', { stroke: null }); P(ctx, g => { g.moveTo(-5, sh + 6); g.lineTo(5, sh + 6); g.lineTo(3, sh + 40); g.lineTo(0, sh + 46); g.lineTo(-3, sh + 40); g.closePath(); }, o.tie || c.gold || '#B23A26', { stroke: null }); }
    if (o.scarf || (outfit === 'uniform' && o.scarf !== false && kind === 'kid')) { const sc = typeof o.scarf === 'string' ? o.scarf : '#D7262B'; P(ctx, g => { g.moveTo(-24, sh - 2); g.lineTo(24, sh - 2); g.lineTo(6, sh + 26); g.lineTo(0, sh + 46); g.lineTo(-6, sh + 26); g.closePath(); }, sc); }
    // 胳膊（后面那只先画，拿东西的那只在前）
    const sleeve = outfit === 'hanfu' ? top : top, armW = kind === 'kid' ? 15 : 16;
    const hl = arm(ctx, -w2 * 0.86, sh + 14, -1, q.L[0], q.L[1], B.arm, armW, sleeve, skin, null);
    // 脖子和头
    P(ctx, g => g.rect(-12 + turn * 0.2, sh - 16, 24, 20), shade(skin, 0.94), { stroke: null });
    P(ctx, g => g.arc(turn * 0.5, hy, B.hr, 0, Math.PI * 2), skin);
    for (const sd of [-1, 1]) P(ctx, g => g.ellipse(turn * 0.5 + sd * B.hr * 0.98, hy + 6, 9, 13, 0, 0, Math.PI * 2), skin);
    hairFront(ctx, hairSt, turn * 0.5, hy, B.hr, hairC);
    const fx = turn, fy = hy + B.hr * 0.12, k = B.hr / 64;
    eyes(ctx, fx, fy, k, { mood: o.mood, blink: o.blink, look: o.look || (facing ? [facing * 0.8, 0] : [0, 0]), skin });
    if (o.glasses || kind === 'elder' && o.glasses !== false) { ctx.save(); ctx.strokeStyle = '#4A3B30'; ctx.lineWidth = 3.5; for (const sd of [-1, 1]) { ctx.beginPath(); ctx.arc(fx + sd * 22 * k, fy, 14 * k, 0, Math.PI * 2); ctx.stroke(); } ctx.beginPath(); ctx.moveTo(fx - 8 * k, fy); ctx.lineTo(fx + 8 * k, fy); ctx.stroke(); ctx.restore(); }
    if (ST() !== 'silhouette' && o.blush !== false) for (const sd of [-1, 1]) { ctx.save(); ctx.fillStyle = rgba(c.blush || '#F4A6A6', 0.55); ctx.beginPath(); ctx.ellipse(fx + sd * 36 * k, fy + 20 * k, 10 * k, 6 * k, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
    mouthAt(ctx, fx, fy + 30 * k, k, { mood: o.mood, mouth: o.mouth });
    if (o.tears || o.pose === 'cry') { ctx.save(); ctx.fillStyle = 'rgba(120,190,240,0.85)'; for (const sd of [-1, 1]) { const ty = fy + 12 + ((t * 60) % 40); ctx.beginPath(); ctx.ellipse(fx + sd * 26 * k, ty, 5, 8, 0, 0, Math.PI * 2); ctx.fill(); } ctx.restore(); }
    if (o.sweat || o.mood === 'scared') { ctx.save(); ctx.fillStyle = 'rgba(140,200,245,0.9)'; ctx.beginPath(); const sx = fx + B.hr * 0.85, sy = hy - B.hr * 0.5 + Math.sin(t * 4) * 3; ctx.moveTo(sx, sy - 14); ctx.quadraticCurveTo(sx + 10, sy + 2, sx, sy + 8); ctx.quadraticCurveTo(sx - 10, sy + 2, sx, sy - 14); ctx.fill(); ctx.restore(); }
    const hr = arm(ctx, w2 * 0.86, sh + 14, 1, q.R[0], q.R[1], B.arm, armW, sleeve, skin, o.hold);
    if (o.pose === 'point' && o.target) { /* 指向：目标在画面坐标，只用来调整角度（调用前算好 o.pose 的角度时不需要） */ }
    if (o.zzz || o.pose === 'sleep') { ctx.save(); ctx.fillStyle = C().ink; ctx.font = `800 34px ${F.FONT}`; for (let i = 0; i < 3; i++) { const p = ((t * 0.6 + i / 3) % 1); ctx.globalAlpha = Math.sin(p * Math.PI); ctx.fillText('Z', B.hr * 0.9 + p * 60, hy - B.hr - p * 90); } ctx.restore(); }
    ctx.restore();
    return { head: [x + turn * 0.5 * s, y + hy * s], hands: [[x + hl[0] * s, y + hl[1] * s], [x + hr[0] * s, y + hr[1] * s]], top: y + (hy - B.hr) * s };
  }
  function box(ctx, x, y, s = 1, o = {}) {
    const c = C(), cb = o.color || c.box || '#C9A27A', ink = '#3B2A22', t = o.t || 0, q = poseOf(o.pose || 'stand', o.phase || 0, t), facing = o.facing || 0;
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.rotate((o.tilt || 0) + q.lean * (facing || 1) + Math.sin(t * 1.4 + x) * 0.015);
    const bob = q.bob, hip = -80 + bob + (q.hipDrop ? 30 : 0), sh = -150 + bob + (q.hipDrop ? 30 : 0), hy = -215 + bob + (q.hipDrop ? 30 : 0);
    ctx.save(); ctx.strokeStyle = ink; ctx.lineWidth = 9; ctx.lineCap = 'round';
    const legLen = q.hipDrop ? 46 : 78;
    for (const [dx, a] of [[-18, q.legL], [18, q.legR]]) { ctx.beginPath(); ctx.moveTo(dx, hip); ctx.lineTo(dx + Math.sin(a) * legLen, hip + Math.cos(a) * legLen - 4); ctx.stroke(); }
    ctx.restore();
    P(ctx, g => K.shots.rr(g, -36, sh, 72, hip - sh + 8, 8), o.top || shade(cb, 0.9));
    const limb = (sx, side, a, b) => { const len = 70, ex = sx + Math.sin(a) * len * 0.5 * side, ey = sh + 16 + Math.cos(a) * len * 0.5, a2 = a + b, hx = ex + Math.sin(a2) * len * 0.5 * side, hy2 = ey + Math.cos(a2) * len * 0.5; ctx.save(); ctx.strokeStyle = ink; ctx.lineWidth = 8; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.beginPath(); ctx.moveTo(sx, sh + 16); ctx.lineTo(ex, ey); ctx.lineTo(hx, hy2); ctx.stroke(); ctx.restore(); return [hx, hy2]; };
    limb(-36, -1, q.L[0], q.L[1]);
    // 纸箱脑袋：方块、胶带、豆豆眼
    P(ctx, g => K.shots.rr(g, -58, hy - 54, 116, 104, 10), cb);
    ctx.save(); ctx.fillStyle = rgba('#FFFFFF', 0.18); ctx.fillRect(-58, hy - 54, 116, 16); ctx.fillStyle = rgba('#8A6A44', 0.35); ctx.fillRect(-10, hy - 54, 20, 104); ctx.restore();
    const lk = o.look || (facing ? [facing, 0] : [0, 0]);
    if (o.blink > 0.5 || o.mood === 'sleepy') { ctx.save(); ctx.strokeStyle = ink; ctx.lineWidth = 5; ctx.lineCap = 'round'; for (const sd of [-1, 1]) { ctx.beginPath(); ctx.moveTo(sd * 24 - 8 + lk[0] * 4, hy - 4); ctx.lineTo(sd * 24 + 8 + lk[0] * 4, hy - 4); ctx.stroke(); } ctx.restore(); }
    else if (o.mood === 'happy' || o.mood === 'excited') { ctx.save(); ctx.strokeStyle = ink; ctx.lineWidth = 5; ctx.lineCap = 'round'; for (const sd of [-1, 1]) { ctx.beginPath(); ctx.arc(sd * 24 + lk[0] * 4, hy, 8, 1.15 * Math.PI, 1.85 * Math.PI); ctx.stroke(); } ctx.restore(); }
    else for (const sd of [-1, 1]) P(ctx, g => g.arc(sd * 24 + lk[0] * 5, hy - 4 + lk[1] * 4, o.mood === 'surprise' || o.mood === 'scared' ? 9 : 7, 0, Math.PI * 2), ink, { stroke: null });
    if (o.mood === 'sad' || o.mood === 'angry') { ctx.save(); ctx.strokeStyle = ink; ctx.lineWidth = 4; ctx.lineCap = 'round'; const k = o.mood === 'sad' ? 1 : -1; for (const sd of [-1, 1]) { ctx.beginPath(); ctx.moveTo(sd * 24 - sd * 10, hy - 18 - k * 4); ctx.lineTo(sd * 24 + sd * 10, hy - 18 + k * 4); ctx.stroke(); } ctx.restore(); }
    const m = o.mouth || 0; ctx.save(); ctx.strokeStyle = ink; ctx.fillStyle = ink; ctx.lineWidth = 4; ctx.lineCap = 'round';
    if (m > 0.05) { ctx.beginPath(); ctx.ellipse(lk[0] * 4, hy + 24, 8, 2 + 9 * m, 0, 0, Math.PI * 2); ctx.fill(); }
    else if (o.mood === 'sad') { ctx.beginPath(); ctx.arc(lk[0] * 4, hy + 32, 9, 1.15 * Math.PI, 1.85 * Math.PI); ctx.stroke(); }
    else if (o.mood === 'happy' || o.mood === 'excited') { ctx.beginPath(); ctx.arc(lk[0] * 4, hy + 16, 11, 0.15 * Math.PI, 0.85 * Math.PI); ctx.stroke(); }
    else { ctx.beginPath(); ctx.moveTo(-8 + lk[0] * 4, hy + 24); ctx.lineTo(8 + lk[0] * 4, hy + 24); ctx.stroke(); }
    ctx.restore();
    if (o.blush !== false) for (const sd of [-1, 1]) { ctx.save(); ctx.fillStyle = 'rgba(232,111,90,0.35)'; ctx.beginPath(); ctx.ellipse(sd * 40, hy + 16, 9, 5, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
    const hr = limb(36, 1, q.R[0], q.R[1]);
    if (o.hold && K.icons) K.icons.icon(ctx, o.hold, hr[0] + 4, hr[1] - 18, 64, { on: true });
    ctx.restore();
    return { head: [x, y + hy * s], top: y + (hy - 54) * s };
  }
  function limbs(ctx, x, y, s = 1, o = {}) {
    const w = o.w || 120, h = o.h || 120, legL = o.leg ?? 60, armL = o.arm ?? 70, q = poseOf(o.pose || 'stand', o.phase || 0, o.t || 0), ink = o.color || INK();
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.strokeStyle = ink; ctx.lineWidth = 8; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    if (o.legs !== false) for (const [dx, a] of [[-w * 0.22, q.legL], [w * 0.22, q.legR]]) { ctx.beginPath(); ctx.moveTo(dx, h / 2 - 6); const fx = dx + Math.sin(a) * legL, fy = h / 2 + Math.cos(a) * legL; ctx.lineTo(fx, fy); ctx.stroke(); P(ctx, g => g.ellipse(fx + 6, fy, 14, 8, 0, 0, Math.PI * 2), ink, { stroke: null }); }
    for (const [side, ang] of [[-1, q.L], [1, q.R]]) { const sx = side * w / 2, sy = 0, len = armL, ex = sx + Math.sin(ang[0]) * len * 0.5 * side, ey = sy + Math.cos(ang[0]) * len * 0.5, a2 = ang[0] + ang[1], hx = ex + Math.sin(a2) * len * 0.5 * side, hy = ey + Math.cos(a2) * len * 0.5; ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(ex, ey); ctx.lineTo(hx, hy); ctx.stroke(); P(ctx, g => g.arc(hx, hy, 10, 0, Math.PI * 2), '#FFFFFF', { stroke: ink, lw: 4 }); }
    ctx.restore();
  }
  function room(ctx, t, o = {}) {
    const c = C(), W = F.W, H = F.H, fy = o.floorY ?? H * 0.74, wall = o.wall || mix(c.bg, c.c4 || '#8DB5E2', 0.25), floor = o.floor || mix('#C9935B', c.bg, 0.25);
    ctx.save(); ctx.fillStyle = wall; ctx.fillRect(0, 0, W, fy); if (ST() === 'paper' && K.paper) K.paper.grainOver(ctx, g => g.rect(0, 0, W, fy), 0.4);
    P(ctx, g => g.rect(-10, fy, W + 20, H - fy + 10), floor, { stroke: null }); ctx.fillStyle = rgba('#000000', 0.06); for (let x = 0; x < W; x += 160) ctx.fillRect(x, fy, 3, H - fy);
    P(ctx, g => g.rect(-10, fy - 16, W + 20, 18), shade(wall, 0.85), { stroke: null });
    if (o.window) { const w = o.window, ww = w.w || 360, wh = w.h || 280, wx = w.x ?? W * 0.7, wy = w.y ?? fy - 520; P(ctx, g => K.shots.rr(g, wx - ww / 2 - 16, wy - wh / 2 - 16, ww + 32, wh + 32, 10), '#FFFFFF');
      ctx.save(); ctx.beginPath(); ctx.rect(wx - ww / 2, wy - wh / 2, ww, wh); ctx.clip(); const tm = w.time || 'day', sky = K.nature ? K.nature.SKY[tm] || K.nature.SKY.day : ['#9FD3EE', '#E8F5F7']; const g = ctx.createLinearGradient(0, wy - wh / 2, 0, wy + wh / 2); g.addColorStop(0, sky[0]); g.addColorStop(1, sky[1]); ctx.fillStyle = g; ctx.fillRect(wx - ww / 2, wy - wh / 2, ww, wh);
      if (tm === 'night' && K.nature) { ctx.save(); ctx.translate(0, 0); K.nature.moon(ctx, wx + ww * 0.25, wy - wh * 0.2, 26, { crescent: true }); ctx.restore(); ctx.fillStyle = '#FFF6DE'; for (let i = 0; i < 12; i++) { ctx.globalAlpha = 0.5 + 0.5 * Math.sin(t * 2 + i); ctx.fillRect(wx - ww / 2 + ((i * 73) % ww), wy - wh / 2 + ((i * 41) % (wh * 0.7)), 3, 3); } ctx.globalAlpha = 1; }
      else if (tm === 'dusk' && K.nature) K.nature.sun(ctx, wx - ww * 0.2, wy + wh * 0.25, 34, { color: '#F59B54', rays: false });
      else if (K.nature) K.nature.clouds(ctx, t, { n: 2, y0: wy - wh * 0.3, y1: wy, scale: 0.5, seed: 4 });
      ctx.restore();
      ctx.save(); ctx.strokeStyle = '#FFFFFF'; ctx.lineWidth = 12; ctx.beginPath(); ctx.moveTo(wx, wy - wh / 2); ctx.lineTo(wx, wy + wh / 2); ctx.moveTo(wx - ww / 2, wy); ctx.lineTo(wx + ww / 2, wy); ctx.stroke(); ctx.restore();
      for (const sd of [-1, 1]) P(ctx, g => { const cx = wx + sd * (ww / 2 + 30); g.moveTo(cx - 40, wy - wh / 2 - 40); g.lineTo(cx + 40, wy - wh / 2 - 40); g.quadraticCurveTo(cx + 20 * sd, wy, cx + 34, wy + wh / 2 + 30); g.lineTo(cx - 34, wy + wh / 2 + 30); g.quadraticCurveTo(cx - 20 * sd, wy, cx - 40, wy - wh / 2 - 40); }, o.curtain || c.c3 || '#F2A7A0'); }
    if (o.shelf) { const sx = o.shelf.x ?? 260, sy = o.shelf.y ?? fy - 470; for (let i = 0; i < 2; i++) { P(ctx, g => g.rect(sx - 150, sy + i * 120, 300, 14), '#B98A5B'); const cols = [c.c1, c.c2, c.c3, c.c4, c.gold]; for (let j = 0; j < 7; j++) P(ctx, g => g.rect(sx - 140 + j * 38, sy + i * 120 - 78 + (j % 3) * 6, 30, 78 - (j % 3) * 6), cols[(i * 3 + j) % 5] || '#8DB5E2', { lw: 2 }); } }
    if (o.clock && K.icons) K.icons.icon(ctx, 'clock', o.clock.x ?? W * 0.42, o.clock.y ?? fy - 520, (o.clock.r || 70) * 2, { time: o.clock.time || [7, 0] });
    if (o.bed) { const bx = o.bed.x ?? 380; P(ctx, g => K.shots.rr(g, bx - 260, fy - 150, 520, 120, 18), o.bed.color || c.c4 || '#8DB5E2'); P(ctx, g => K.shots.rr(g, bx - 280, fy - 260, 40, 250, 10), '#B98A5B'); P(ctx, g => K.shots.rr(g, bx - 230, fy - 190, 150, 60, 26), '#FFFFFF'); }
    if (o.sofa) { const sx = o.sofa.x ?? W * 0.3; P(ctx, g => K.shots.rr(g, sx - 260, fy - 230, 520, 160, 40), o.sofa.color || c.c2 || '#6FBFAE'); P(ctx, g => K.shots.rr(g, sx - 280, fy - 140, 560, 110, 30), shade(o.sofa.color || c.c2 || '#6FBFAE', 0.9)); }
    if (o.rug) P(ctx, g => g.ellipse(o.rug.x ?? W / 2, fy + 110, o.rug.w || 520, 70, 0, 0, Math.PI * 2), o.rug.color || mix(c.gold || '#E2574C', c.bg, 0.55), { stroke: null });
    if (o.desk) { const dx = o.desk.x ?? W * 0.5, dy = o.desk.y ?? fy + 30, dw = o.desk.w || 520; P(ctx, g => K.shots.rr(g, dx - dw / 2, dy - 190, dw, 26, 8), o.desk.color || '#C9935B'); for (const sd of [-1, 1]) P(ctx, g => g.rect(dx + sd * (dw / 2 - 40) - 10, dy - 166, 20, 166), shade(o.desk.color || '#C9935B', 0.8)); }
    if (o.lamp) {   // 台灯：底座、两节灯臂、朝下的灯罩，开着时灯罩下一团暖光
      const lx = o.lamp.x ?? W * 0.6, ly = o.lamp.y ?? fy - 160, sx = lx + 86, sy = ly - 168;
      P(ctx, g => g.ellipse(lx, ly - 6, 46, 12, 0, 0, Math.PI * 2), '#4A4F5C');
      ctx.save(); ctx.strokeStyle = '#4A4F5C'; ctx.lineWidth = 9; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.beginPath(); ctx.moveTo(lx, ly - 10); ctx.lineTo(lx - 14, ly - 120); ctx.lineTo(sx - 10, sy - 6); ctx.stroke(); ctx.restore();
      if (o.lamp.on !== false) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; const g = ctx.createRadialGradient(sx + 16, sy + 40, 0, sx + 30, sy + 120, 280); g.addColorStop(0, 'rgba(255,220,140,0.38)'); g.addColorStop(1, 'rgba(255,220,140,0)'); ctx.fillStyle = g; ctx.fillRect(sx - 260, sy - 120, 600, 520); ctx.restore(); }
      ctx.save(); ctx.translate(sx, sy); ctx.rotate(0.55); P(ctx, g => { g.moveTo(-16, -28); g.lineTo(16, -28); g.lineTo(46, 22); g.quadraticCurveTo(0, 32, -46, 22); g.closePath(); }, c.c1 || '#F4B942'); ctx.restore();
    }
    if (o.door) { const dx = o.door.x ?? 140; P(ctx, g => K.shots.rr(g, dx - 90, fy - 420, 180, 420, 8), o.door.color || '#B98A5B'); P(ctx, g => g.arc(dx + 60, fy - 210, 9, 0, Math.PI * 2), '#F4D27A'); }
    if (o.time === 'night') { ctx.fillStyle = 'rgba(20,24,60,0.32)'; ctx.fillRect(0, 0, W, H); }
    else if (o.time === 'dusk') { ctx.fillStyle = 'rgba(240,140,60,0.10)'; ctx.fillRect(0, 0, W, H); }
    ctx.restore();
    return { floorY: fy };
  }
  K.people = { person, box, face, limbs, room, blinkAt, poseOf, BODY, SKIN };
})();
