// 积木：水墨（普通脚本，挂在 window.KIT.ink）。毛笔线、淡墨、泼墨、墨笔集中线、留白的月亮、减笔古人。
// 配“宣纸水墨”风格卡；国风插画卡上给人物 color（衣袍着色），就是平涂小人。墨色默认取风格卡的 pal.ink，淡墨取 pal.dim。只由时间决定。
// 毛笔线和淡墨来自《静夜思》样片（照梁楷《李白行吟图》：减笔、大留白、线有粗细和飞白）。
//   brush(ctx, pts, w, o)            毛笔线：沿折线走，起笔重、收笔虚，末段带飞白。pts [[x, y], …]；o { color, p 画到几成（0–1，做落笔动画）, seed, alpha, dry 飞白多少（默认 1，0 不断） }
//   curve(a, b, c, n)                二次曲线上取点给 brush：curve([x0, y0], [控制点], [x1, y1])
//   wash(ctx, x, y, rx, ry, o)       一片淡墨（几层半透明椭圆叠出晕染）：o { color, alpha, seed }
//   splash(ctx, x, y, r, o)          泼墨（墨点溅开）：拍案、发怒、撞击。o { k 0–1 溅开进度, color, seed, n }
//   rays(ctx, x, y, o)               墨笔集中线（漫画集中线的水墨版，冲着 (x, y)）：o { r0 中间留空, r1 外圈, n, color, seed, k 0–1 }
//   moon(ctx, x, y, r, o)            留白的月亮（比纸亮的圆 + 一圈淡墨）：o { alpha }
//   figure(ctx, x, y, s, o)          减笔古人：(x, y) 是脚底，s=1 站着约 360 像素高。
//     o.role：scholar 文士 / elder 老者 / king 君王 / official 文臣 / warrior 武将 / assassin 刺客、侠客 / lady 仕女 / child 童子 / monk 僧 / farmer 农夫 / soldier 士兵
//       身份自带冠帽、胡须、衣长和墨色：君王戴冕旒、文臣戴冠、老者白发长须、武将盔甲、刺客束发短打。一部片子里不同的人用不同身份（同身份再给不同 color）
//     o.pose：stand 站 / walk 走 / bow 作揖 / point 指 / raise 举剑（挺剑而起）/ angry 怒（张臂）/ kneel 长跪（跪着挺直上身）/ sit 跪坐 / kowtow 伏地（以头抢地）
//     o.facing 1 朝右 / -1 朝左；o.mood calm / angry / afraid / smile / sad（眉眼几笔）
//     o.sword true 佩剑 / 'drawn' 拿在手里；o.staff 拄杖；o.scroll 手持竹简；o.hu 笏板；o.spear 长戟
//     o.hat（mian 冕旒 / guan 进贤冠 / bun 发髻 / helmet 盔 / band 抹额 / hairpin 高髻 / twin 双髻 / bald 光头 / li 斗笠）、o.beard（none / short / long）覆盖身份默认
//     o.color 衣袍着色（国风卡用风格卡的 c1–c4，不给就是淡墨）；o.ink 线色；o.p 落笔进度 0–1（先线后墨）；o.t 时间（衣袖、胡须、飘带轻摆）；o.phase 走路相位
//   ROLES                            身份表（给 cast 登记外观时参考）
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, clamp, lerp, rng } = F;
  const PAL = () => (F.look && F.look.pal) || {};
  const INK = o => (o && o.ink) || PAL().ink || '#1E1913';
  const DIM = o => (o && o.dim) || PAL().dim || '#4C443A';
  const PAPER = () => PAL().bg || '#E7DCC3';

  // ── 笔墨 ──
  function brush(ctx, pts, w, o = {}) {
    const p = o.p ?? 1;
    if (p <= 0 || pts.length < 2) return;
    const r = rng(o.seed || 1), seg = [], dry = o.dry ?? 1, color = o.color || INK(o), alpha = o.alpha ?? 1;
    let L = 0;
    for (let i = 1; i < pts.length; i++) { const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg.push([L, d]); L += d; }
    if (L <= 0) return;
    const end = L * Math.min(1, p), step = Math.max(1.2, Math.min(2.2, w * 0.35));
    ctx.save(); ctx.fillStyle = color;
    let i = 0;
    for (let s = 0; s <= end; s += step) {
      while (i < seg.length - 1 && s > seg[i][0] + seg[i][1]) i++;
      const k = seg[i][1] ? (s - seg[i][0]) / seg[i][1] : 0, x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k, y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k;
      const t = s / L, taper = t < 0.08 ? 0.55 + 0.45 * t / 0.08 : 1 - 0.75 * Math.max(0, (t - 0.55) / 0.45), gap = dry && t > 0.6 && r() < 0.18 * dry * (t - 0.6) / 0.4;
      const j1 = r(), j2 = r(), j3 = r();
      if (gap) continue;
      ctx.globalAlpha = alpha * (0.75 + 0.25 * j1);
      ctx.beginPath(); ctx.arc(x + (j2 - 0.5) * 1.2, y + (j3 - 0.5) * 1.2, Math.max(0.6, w * taper / 2), 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
  }
  function curve(a, b, c, n = 24) {
    const out = [];
    for (let i = 0; i <= n; i++) { const t = i / n, m = 1 - t; out.push([m * m * a[0] + 2 * m * t * b[0] + t * t * c[0], m * m * a[1] + 2 * m * t * b[1] + t * t * c[1]]); }
    return out;
  }
  function wash(ctx, x, y, rx, ry, o = {}) {
    const a = o.alpha ?? 0.35;
    if (a <= 0) return;
    const r = rng(o.seed || 3);
    ctx.save(); ctx.fillStyle = o.color || DIM(o);
    for (let i = 0; i < 7; i++) { ctx.globalAlpha = a * (0.25 + r() * 0.25); ctx.beginPath(); ctx.ellipse(x + (r() - 0.5) * rx * 0.3, y + (r() - 0.5) * ry * 0.3, rx * (0.7 + r() * 0.4), ry * (0.7 + r() * 0.4), (r() - 0.5) * 0.4, 0, Math.PI * 2); ctx.fill(); }
    ctx.restore();
  }
  // 一块形状的淡墨：同一条路径错开几次叠着填，边缘发虚
  // y0、y1 给了就上深下浅（水墨衣袍：肩头墨重、下摆化开）
  function washPath(ctx, path, color, a, seed = 5, y0, y1) {
    if (a <= 0) return;
    const r = rng(seed);
    ctx.save();
    if (y0 != null) { const g = ctx.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, rgba(color, 1)); g.addColorStop(0.55, rgba(color, 0.7)); g.addColorStop(1, rgba(color, 0.32)); ctx.fillStyle = g; } else ctx.fillStyle = color;
    for (let i = 0; i < 4; i++) { ctx.globalAlpha = a * (i ? 0.28 : 0.55); ctx.save(); ctx.translate((r() - 0.5) * 3, (r() - 0.5) * 3); ctx.beginPath(); path(ctx); ctx.fill(); ctx.restore(); }
    ctx.restore();
  }
  function splash(ctx, x, y, r0, o = {}) {
    const k = clamp(o.k ?? 1, 0, 1);
    if (k <= 0) return;
    const R = rng(o.seed || 9), n = o.n || 26, color = o.color || INK(o);
    ctx.save(); ctx.fillStyle = color;
    ctx.globalAlpha = 0.85; ctx.beginPath();
    for (let i = 0; i <= 24; i++) { const a = i / 24 * Math.PI * 2, rr = r0 * 0.42 * k * (0.75 + 0.5 * R()); i ? ctx.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr) : ctx.moveTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); }
    ctx.closePath(); ctx.fill();
    for (let i = 0; i < n; i++) {
      const a = R() * Math.PI * 2, d = r0 * (0.45 + R() * 0.75) * Math.pow(k, 0.6), s = r0 * (0.02 + R() * 0.07) * (1 - 0.4 * R());
      ctx.globalAlpha = 0.6 + 0.35 * R(); ctx.beginPath(); ctx.ellipse(x + Math.cos(a) * d, y + Math.sin(a) * d, s * 1.6, s, a, 0, Math.PI * 2); ctx.fill();
      if (R() < 0.35) brush(ctx, [[x + Math.cos(a) * r0 * 0.3 * k, y + Math.sin(a) * r0 * 0.3 * k], [x + Math.cos(a) * d * 0.95, y + Math.sin(a) * d * 0.95]], s * 1.2, { color, seed: 90 + i, alpha: 0.7 });
    }
    ctx.restore();
  }
  function rays(ctx, x, y, o = {}) {
    const k = clamp(o.k ?? 1, 0, 1);
    if (k <= 0) return;
    const R = rng(o.seed || 13), n = o.n || 34, r0 = o.r0 ?? 260, r1 = o.r1 ?? Math.hypot(F.W, F.H) * 0.62, color = o.color || INK(o);
    for (let i = 0; i < n; i++) {
      const a = (i + R() * 0.6) / n * Math.PI * 2, a0 = r1 - (r1 - r0) * k * (0.55 + 0.45 * R()), w = 3 + R() * 9;
      brush(ctx, [[x + Math.cos(a) * r1, y + Math.sin(a) * r1], [x + Math.cos(a) * a0, y + Math.sin(a) * a0]], w, { color, seed: 200 + i, alpha: 0.55 + 0.35 * R() });
    }
  }
  function moon(ctx, x, y, R, o = {}) {
    const a = o.alpha ?? 1;
    if (a <= 0) return;
    ctx.save(); ctx.globalAlpha *= a;
    wash(ctx, x, y, R * 1.9, R * 1.9, { color: DIM(o), alpha: 0.22, seed: 11 });
    ctx.fillStyle = mix(PAPER(), '#FFFFFF', 0.55); ctx.beginPath(); ctx.arc(x, y, R, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }

  // ── 减笔古人 ──
  // 身份：hat 冠帽、beard 胡须、robe 衣袍墨色深浅（0–1）、short 短打（衣长到膝）、hair 发色（white 白发）
  const ROLES = {
    scholar: { hat: 'bun', beard: 'none', robe: 0.3, name: '文士' },
    elder: { hat: 'bun', beard: 'long', robe: 0.22, hair: 'white', stoop: 0.06, name: '老者' },
    king: { hat: 'mian', beard: 'short', robe: 0.8, name: '君王' },
    official: { hat: 'guan', beard: 'short', robe: 0.5, name: '文臣' },
    warrior: { hat: 'helmet', beard: 'short', robe: 0.55, armor: true, name: '武将' },
    assassin: { hat: 'band', beard: 'none', robe: 0.65, short: true, name: '刺客、侠客' },
    lady: { hat: 'hairpin', beard: 'none', robe: 0.25, skirt: true, name: '仕女' },
    child: { hat: 'twin', beard: 'none', robe: 0.28, short: true, scale: 0.66, name: '童子' },
    monk: { hat: 'bald', beard: 'none', robe: 0.42, kasaya: true, name: '僧' },
    farmer: { hat: 'li', beard: 'short', robe: 0.35, short: true, name: '农夫' },
    soldier: { hat: 'helmet', beard: 'none', robe: 0.45, armor: true, short: true, name: '士兵' },
  };
  // 姿势：肩、头、腰、下摆在哪（局部坐标，朝右，脚底 y=0，单位像素 / s），前手和后手的位置
  function bodyOf(pose, short) {
    const B = { head: [4, -310], sh: -268, belt: -176, hemY: -8, hemF: 48, hemB: -50, lean: 0, front: [44, -172], back: [-30, -176], backHidden: true };
    if (short) { B.hemY = -110; B.hemF = 36; B.hemB = -40; }
    switch (pose) {
      case 'bow': B.front = [44, -214]; B.back = [40, -212]; B.lean = 0.07; break;
      case 'point': B.front = [104, -256]; break;
      case 'raise': B.front = [52, -338]; B.lean = -0.05; break;
      case 'angry': B.front = [92, -292]; B.back = [-86, -290]; B.backHidden = false; break;
      case 'walk': B.lean = 0.04; break;
      case 'kneel': B.head = [6, -238]; B.sh = -198; B.belt = -116; B.front = [42, -150]; B.back = [38, -148]; B.kneel = true; break;
      case 'sit': B.head = [4, -196]; B.sh = -156; B.belt = -84; B.front = [40, -96]; B.back = [34, -94]; B.kneel = true; B.low = true; break;
      case 'kowtow': B.kowtow = true; break;
    }
    return B;
  }
  function figure(ctx, x, y, s = 1, o = {}) {
    const role = ROLES[o.role] || ROLES.scholar, sc = s * (role.scale || 1), f = o.facing === -1 ? -1 : 1, p = clamp(o.p ?? 1, 0, 1), t = o.t || 0;
    const ink = INK(o), hat = o.hat || role.hat, beard = o.beard || role.beard, pose = o.pose || 'stand', mood = o.mood || 'calm';
    const short = !!role.short && pose !== 'kneel' && pose !== 'sit', B = bodyOf(pose, short);
    const robeC = o.color || ink, robeA = o.color ? 0.88 : role.robe * 0.75, seed = (o.seed || 1) * 7;
    const ln = (pts, w, k, a = 0.9) => brush(ctx, pts, w, { color: ink, p: prog(p, k), seed: seed + k * 31 + pts.length, alpha: a });   // 先后落笔：k 越大越晚（0–8）
    ctx.save(); ctx.translate(x, y); ctx.scale(sc * f, sc);
    if (B.kowtow) { kowtow(ctx, o, role, ink, robeC, robeA, ln, p); ctx.restore(); return; }
    ctx.rotate(B.lean + (role.stoop || 0) * (pose === 'stand' || pose === 'walk' ? 1 : 0));
    const sw = Math.sin(t * 1.6) * 2, hx = B.head[0], hy = B.head[1], sh = B.sh, belt = B.belt;
    const wk = pose === 'walk' ? Math.sin(o.phase || 0) : 0;
    // 衣袍：一片墨（或着色），站着从肩垂到地，跪着下摆铺在前面
    const robe = g => {
      if (B.kneel) { g.moveTo(-26, sh); g.quadraticCurveTo(-44, (sh + belt) / 2, -38, belt + 20); g.quadraticCurveTo(-52, -20, -44, -4); g.lineTo(B.low ? 70 : 64, -4); g.quadraticCurveTo(B.low ? 70 : 60, belt + 30, 30, belt + 6); g.quadraticCurveTo(30, sh + 30, 12, sh - 14); g.closePath(); return; }
      g.moveTo(-26, sh); g.quadraticCurveTo(-46, (sh + B.hemY) / 2, B.hemB + wk * 4, B.hemY); g.lineTo(B.hemF + wk * 8, B.hemY + 2); g.quadraticCurveTo(34, (sh + B.hemY) / 2, 20, sh + 6); g.quadraticCurveTo(10, sh - 12, 2, sh - 16); g.closePath();
    };
    if (o.color) washPath(ctx, robe, robeC, robeA * clamp(p * 1.4 - 0.4, 0, 1), seed + 1); else washPath(ctx, robe, robeC, robeA * clamp(p * 1.4 - 0.4, 0, 1), seed + 1, sh, 0);
    if (!B.kneel) for (let i = 0; i < 3; i++) ln(curve([-14 + i * 12, belt + 24], [-18 + i * 14, (belt + B.hemY) / 2], [-24 + i * 18, B.hemY - 14]), 1.6, 4, 0.35);   // 衣纹
    if (role.armor) armor(ctx, sh, belt, ink, ln);
    // 衣袍的线：后背一条长线、前襟一条、下摆几笔，交领、腰带
    if (B.kneel) {
      ln(curve([-24, sh - 2], [-46, (sh + belt) / 2], [-40, belt + 18]), 7, 0);
      ln(curve([-40, belt + 18], [-56, -40], [-46, -6]), 6, 1);
      ln([[-46, -5], [0, -2], [30, -6], [B.low ? 70 : 64, -3]], 5, 2, 0.8);
      ln(curve([30, belt + 8], [B.low ? 72 : 62, belt + 34], [B.low ? 70 : 64, -4]), 5, 3, 0.8);
    } else {
      ln(curve([-24, sh - 2], [-48, (sh + B.hemY) / 2], [B.hemB + wk * 4, B.hemY - 2]), 7, 0);
      ln(curve([14, sh - 4], [36, (sh + B.hemY) / 2], [B.hemF + wk * 8, B.hemY - 2]), 5, 1);
      ln([[B.hemB - 2 + wk * 4, B.hemY], [-12, B.hemY + 3], [14, B.hemY - 2], [B.hemF + 2 + wk * 8, B.hemY + 1]], 5, 2, 0.8);
      if (short) { ln([[-16, B.hemY + 2], [-18 - wk * 6, -4]], 6, 3); ln([[16, B.hemY + 2], [20 + wk * 8, -4]], 6, 3); ln([[-26 - wk * 6, -3], [-10 - wk * 6, -2]], 5, 4, 0.8); ln([[12 + wk * 8, -3], [30 + wk * 8, -2]], 5, 4, 0.8); }
      else { ln([[30 + wk * 8, -6], [44 + wk * 8, -3]], 4, 4, 0.7); }
      if (role.skirt) { ln(curve([-30, -120], [-70 + sw, -60], [-58 + sw, -10]), 3, 5, 0.6); ln(curve([26, -150], [70 - sw, -96], [66 - sw, -40]), 3, 5, 0.6); }
    }
    ln([[-6, sh - 14], [18, sh + 40]], 3.5, 2, 0.85); ln([[12, sh - 14], [4, sh + 16]], 3, 2, 0.8);       // 交领
    ln([[-36, belt], [-4, belt + 3], [34, belt]], 4.5, 3, 0.85); ln([[8, belt + 2], [12 + sw * 0.5, belt + 52]], 3, 4, 0.7);   // 腰带、垂下的带子
    if (role.kasaya) ln([[-24, sh + 6], [30, belt + 20]], 9, 3, 0.55);
    if (o.sword === true) { ln([[-6, belt - 6], [-70, belt + 70]], 4, 5); ln([[-14, belt - 14], [2, belt + 2]], 7, 5); }
    // 胳膊和宽袖：后手先画（在身后），再画前手
    if (!B.backHidden || pose === 'bow' || B.kneel) sleeve(ctx, [-6, sh + 10], B.back, robeC, robeA, ln, 5, seed + 3, t);
    sleeve(ctx, [16, sh + 8], B.front, robeC, robeA, ln, 6, seed + 5, t);
    // 手里的东西
    const hand = B.front;
    if (o.sword === 'drawn') { const up = pose === 'raise'; const tip = up ? [hand[0] + 34, hand[1] - 190] : [hand[0] + 110, hand[1] + 70]; ln([hand, tip], 5, 7); ln([[hand[0] - 14, hand[1] + (up ? 8 : -12)], [hand[0] + 14, hand[1] + (up ? 2 : 12)]], 6, 7); brush(ctx, [lerp2(hand, tip, 0.2), lerp2(hand, tip, 0.95)], 1.6, { color: PAPER(), alpha: 0.5 * p, seed: seed + 9 }); }
    if (o.staff) ln([[hand[0] + 4, hand[1] - 40], [hand[0] + 10, 0]], 5, 7, 0.85);
    if (o.spear) { ln([[hand[0] + 6, hand[1] + 120], [hand[0] + 6, hand[1] - 230]], 4, 7); ln([[hand[0] + 6, hand[1] - 230], [hand[0] + 6, hand[1] - 262]], 7, 7); ln([[hand[0] + 6, hand[1] - 212], [hand[0] + 26, hand[1] - 224]], 4, 7); }
    if (o.hu) ln([[hand[0] - 2, hand[1] + 6], [hand[0] + 4, hand[1] - 56]], 7, 7, 0.8);
    if (o.scroll) { washPath(ctx, g => g.rect(hand[0] - 6, hand[1] - 34, 18, 44), PAL().c3 || '#B08D3A', 0.7 * p, seed + 11); for (let i = 0; i < 4; i++) ln([[hand[0] - 6 + i * 6, hand[1] - 34], [hand[0] - 6 + i * 6, hand[1] + 10]], 1.4, 7, 0.6); }
    // 头：脸留纸色，墨线勾一圈；头发、冠帽；眉眼几笔；胡须
    head(ctx, hx, hy, hat, role, o, ink, p, ln, seed, t, mood, beard);
    ctx.restore();
  }
  const lerp2 = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k)];
  const prog = (p, k) => clamp((p - Math.min(8, k) / 8 * 0.6) / 0.4, 0, 1);   // 第 k 笔（0–8）在 p 走到哪时画完
  // 宽袖：从肩到手是一条胳膊线，袖口往下垂一大片
  function sleeve(ctx, from, to, color, a, ln, k, seed, t) {
    const dx = to[0] - from[0], dy = to[1] - from[1], len = Math.hypot(dx, dy) || 1, nx = -dy / len, ny = dx / len, sag = 26 + Math.sin(t * 1.3) * 2;
    const drop = [to[0] - dx * 0.12, to[1] + Math.max(22, sag)], elbow = [from[0] + dx * 0.5 + nx * 10, from[1] + dy * 0.5 + ny * 10 - 4];
    washPath(ctx, g => { g.moveTo(from[0], from[1] - 8); g.quadraticCurveTo(elbow[0], elbow[1] - 10, to[0], to[1] - 8); g.lineTo(drop[0] + 8, drop[1]); g.quadraticCurveTo(lerp(from[0], to[0], 0.4), lerp(from[1], to[1], 0.4) + sag * 0.9, from[0] - 6, from[1] + 22); g.closePath(); }, color, a * 0.9, seed);
    ln(curve([from[0], from[1] - 8], elbow, [to[0], to[1] - 8]), 5, k, 0.85);
    ln([[to[0], to[1] - 8], [to[0] + 4, to[1] + 8], [drop[0] + 8, drop[1]]], 4.5, k + 0.5, 0.85);
    ln(curve([from[0] - 4, from[1] + 22], [lerp(from[0], to[0], 0.45), lerp(from[1], to[1], 0.45) + sag], [drop[0], drop[1] + 2]), 4, k + 0.6, 0.7);
  }
  function armor(ctx, sh, belt, ink, ln) {
    for (let r = 0; r < 4; r++) { const yy = sh + 34 + r * 20; ln([[-30, yy], [-10, yy + 6], [10, yy + 6], [28, yy]], 2.6, 2, 0.6); }
    ln(curve([-30, sh + 4], [-46, sh + 20], [-38, sh + 44]), 6, 2, 0.8); ln(curve([18, sh + 2], [36, sh + 18], [30, sh + 42]), 6, 2, 0.8);   // 披膊
    ln([[-36, belt + 8], [-40, belt + 70]], 3, 3, 0.6); ln([[0, belt + 8], [2, belt + 74]], 3, 3, 0.6); ln([[30, belt + 8], [34, belt + 70]], 3, 3, 0.6);   // 甲裙
  }
  function head(ctx, hx, hy, hat, role, o, ink, p, ln, seed, t, mood, beard) {
    const paper = mix(PAPER(), '#FFFFFF', 0.25), white = role.hair === 'white', hairC = white ? mix(PAPER(), ink, 0.25) : ink, a = clamp(p * 1.5 - 0.3, 0, 1);
    // 脸
    ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = o.color ? mix(PAPER(), '#F4D9C0', 0.6) : paper; ctx.beginPath(); ctx.ellipse(hx, hy, 17, 21, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    ln(curve([hx + 10, hy - 18], [hx + 24, hy + 2], [hx + 6, hy + 21]), 3, 3, 0.85);   // 前脸
    ln(curve([hx + 6, hy + 21], [hx - 14, hy + 20], [hx - 17, hy - 2]), 2.6, 3, 0.7);   // 下巴到后脑
    // 头发：后脑一片墨
    if (hat !== 'bald') { ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = hairC; ctx.beginPath(); ctx.ellipse(hx - 6, hy - 7, 15, 16, -0.3, Math.PI * 0.55, Math.PI * 1.95); ctx.fill(); ctx.restore(); if (white) ln(curve([hx - 18, hy + 2], [hx - 20, hy - 22], [hx + 8, hy - 21]), 2.4, 3, 0.8); }
    else ln(curve([hx - 17, hy], [hx - 10, hy - 24], [hx + 10, hy - 19]), 2.6, 3, 0.85);
    // 冠帽
    const fill = (pts, c = ink, al = 0.92) => { ctx.save(); ctx.globalAlpha *= a * al; ctx.fillStyle = c; ctx.beginPath(); pts.forEach((q, i) => i ? ctx.lineTo(hx + q[0], hy + q[1]) : ctx.moveTo(hx + q[0], hy + q[1])); ctx.closePath(); ctx.fill(); ctx.restore(); };
    const sway = Math.sin(t * 2.1) * 1.5;
    if (hat === 'bun' || hat === 'hairpin') {
      ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = hairC; ctx.beginPath(); ctx.ellipse(hx - 6, hy - (hat === 'hairpin' ? 34 : 26), hat === 'hairpin' ? 13 : 9, hat === 'hairpin' ? 13 : 8, 0.2, 0, Math.PI * 2); ctx.fill(); ctx.restore();
      if (white) ln(curve([hx - 15, hy - 26], [hx - 6, hy - 38], [hx + 3, hy - 26]), 2.2, 4, 0.8);
      ln([[hx - 22, hy - (hat === 'hairpin' ? 30 : 24)], [hx + 12, hy - (hat === 'hairpin' ? 40 : 30)]], 2, 4, 0.8);   // 簪
      if (hat === 'hairpin') { ln([[hx + 10, hy - 40], [hx + 16, hy - 22 + sway]], 1.4, 5, 0.6); ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = PAL().gold || '#9C2A22'; ctx.beginPath(); ctx.arc(hx + 16, hy - 20 + sway, 2.6, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
    } else if (hat === 'twin') {
      for (const dx of [-12, 8]) { ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = hairC; ctx.beginPath(); ctx.arc(hx + dx, hy - 22, 7, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
    } else if (hat === 'mian') {
      fill([[-12, -16], [14, -18], [12, -30], [-10, -28]]);                                // 冠身
      fill([[-30, -30], [34, -38], [35, -32], [-29, -24]]);                                // 冕板（前低后高略斜）
      for (let i = 0; i < 4; i++) { const bx = 14 + i * 6.5, by = -35 + i * 0.8; ln([[hx + bx, hy + by], [hx + bx + sway * 0.3, hy + by + 22]], 1.3, 5, 0.75); for (let j = 1; j <= 3; j++) { ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = ink; ctx.beginPath(); ctx.arc(hx + bx + sway * 0.3 * j / 3, hy + by + j * 7, 1.6, 0, Math.PI * 2); ctx.fill(); ctx.restore(); } }
      for (let i = 0; i < 2; i++) ln([[hx - 26 + i * 5, hy - 26], [hx - 27 + i * 5, hy - 8]], 1.3, 5, 0.6);   // 后旒
      ln([[hx - 10, hy + 2], [hx - 26, hy + 26 + sway]], 1.6, 5, 0.6);                    // 缨
    } else if (hat === 'guan') {
      fill([[-14, -14], [15, -19], [10, -42], [-8, -32]]);
      ln([[hx - 14, hy - 12], [hx - 10, hy + 6]], 1.6, 5, 0.6);
    } else if (hat === 'helmet') {
      ctx.save(); ctx.globalAlpha *= a * 0.92; ctx.fillStyle = ink; ctx.beginPath(); ctx.ellipse(hx - 1, hy - 10, 20, 17, 0, Math.PI, Math.PI * 2.05); ctx.fill(); ctx.restore();
      ln([[hx - 20, hy - 8], [hx - 24, hy + 14]], 5, 4, 0.85);                               // 护颈
      ln([[hx - 2, hy - 27], [hx - 4, hy - 42], [hx - 14 + sway, hy - 50]], 2.4, 5, 0.85);   // 盔缨
    } else if (hat === 'band') {
      fill([[-16, -10], [16, -14], [16, -8], [-16, -4]]);
      ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = hairC; ctx.beginPath(); ctx.ellipse(hx - 8, hy - 24, 8, 7, 0.4, 0, Math.PI * 2); ctx.fill(); ctx.restore();
      ln(curve([hx - 16, hy - 6], [hx - 34, hy - 2 + sway * 2], [hx - 52, hy + 8 + sway * 3]), 2.6, 5, 0.8);   // 抹额飘带
      ln(curve([hx - 16, hy - 4], [hx - 30, hy + 8 + sway], [hx - 44, hy + 22 + sway * 2]), 2.2, 5, 0.7);
    } else if (hat === 'li') {
      fill([[-40, -6], [42, -12], [6, -40]]);
      ln([[hx - 42, hy - 5], [hx + 44, hy - 12]], 2.4, 5, 0.8);
    }
    // 眉眼：几笔，朝右的半张脸
    const ex = hx + 10, ey = hy - 4;
    const browA = mood === 'angry' ? [[ex - 6, ey - 12], [ex + 6, ey - 6]] : mood === 'sad' || mood === 'afraid' ? [[ex - 6, ey - 6], [ex + 6, ey - 13]] : [[ex - 6, ey - 10], [ex + 6, ey - 10]];
    if (!(white && mood === 'calm')) ln(browA, mood === 'angry' ? 3 : 2.2, 6, 0.9); else ln([[ex - 8, ey - 9], [ex + 4, ey - 9], [ex + 10, ey - 4]], 2.4, 6, 0.7);   // 老人长眉垂下
    if (mood === 'afraid') { ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = ink; ctx.beginPath(); ctx.arc(ex, ey, 2.4, 0, Math.PI * 2); ctx.fill(); ctx.restore(); ln(curve([hx - 6, hy - 14], [hx - 9, hy - 6], [hx - 6, hy - 2]), 1.6, 7, 0.5); }
    else if (mood === 'smile') ln(curve([ex - 5, ey + 1], [ex, ey - 4], [ex + 5, ey + 1], 8), 2, 6, 0.9);
    else ln([[ex - 4, ey], [ex + 4, ey + 1]], 2.4, 6, 0.9);
    if (mood === 'angry' || mood === 'afraid') ln([[ex - 2, ey + 13], [ex + 6, ey + 12]], 2, 7, 0.8);   // 抿嘴
    // 胡须
    if (beard === 'short' || beard === 'long') {
      const c = white ? mix(PAPER(), ink, 0.35) : ink, len = beard === 'long' ? 64 : 20, sw = Math.sin(t * 1.4) * 2;
      ln([[hx + 8, hy + 9], [hx + 16, hy + 11]], 1.8, 7, 0.8);                                // 唇上
      for (let i = 0; i < (beard === 'long' ? 4 : 2); i++) brush(ctx, curve([hx + 4 + i * 3, hy + 16], [hx + 2 + i * 4 + sw, hy + 16 + len * 0.55], [hx - 2 + i * 5 + sw * 1.5, hy + 16 + len]), beard === 'long' ? 2.4 : 2, { color: c, p: prog(p, 7), seed: seed + 50 + i, alpha: 0.85 });
    }
  }
  // 伏地（以头抢地）：两腿跪着、臀部在后，背弓起来，两袖铺在前面地上，头碰地
  function kowtow(ctx, o, role, ink, robeC, robeA, ln, p) {
    const seed = (o.seed || 1) * 7 + 3, a = clamp(p * 1.5 - 0.3, 0, 1);
    const back = g => { g.moveTo(-96, -4); g.quadraticCurveTo(-104, -70, -70, -96); g.quadraticCurveTo(-20, -126, 30, -84); g.quadraticCurveTo(52, -60, 58, -30); g.lineTo(40, -4); g.closePath(); };
    washPath(ctx, back, robeC, robeA * clamp(p * 1.4 - 0.4, 0, 1), seed, -126, 0);
    ln(curve([-96, -6], [-106, -72], [-70, -96]), 7, 0);                                       // 臀、后背
    ln(curve([-70, -96], [-20, -128], [30, -84]), 7, 1);
    ln([[-98, -3], [-60, -1], [-20, -4], [40, -2]], 5, 2, 0.8);                                // 跪着的腿和下摆
    ln(curve([-40, -30], [-30, -14], [-12, -8]), 3, 2, 0.5);
    ln([[-100, -10], [-122, -4]], 5, 2, 0.85); ln([[-96, -18], [-116, -14]], 4, 2, 0.7);                        // 光着的脚底
    washPath(ctx, g => { g.moveTo(14, -82); g.quadraticCurveTo(60, -54, 116, -12); g.lineTo(120, -2); g.lineTo(40, -4); g.closePath(); }, robeC, robeA * 0.9 * clamp(p * 1.4 - 0.4, 0, 1), seed + 1);
    ln(curve([14, -84], [70, -56], [118, -12]), 5, 3, 0.85);                                   // 袖子往前铺在地上
    ln([[118, -12], [124, -2], [76, -3]], 4, 3, 0.8);
    const hx = 66, hy = -22;                                                                    // 头碰地（脸朝下）
    ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = mix(PAPER(), '#FFFFFF', 0.25); ctx.beginPath(); ctx.ellipse(hx, hy, 18, 15, 0.9, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = role.hair === 'white' ? mix(PAPER(), ink, 0.25) : ink; ctx.beginPath(); ctx.ellipse(hx - 7, hy - 7, 15, 12, 0.9, Math.PI * 0.9, Math.PI * 2.1); ctx.fill();
    ctx.beginPath(); ctx.ellipse(hx - 16, hy - 20, 8, 7, 0.4, 0, Math.PI * 2); ctx.fill(); ctx.restore();       // 发髻
    ln(curve([hx + 4, hy - 14], [hx + 22, hy - 2], [hx + 12, hy + 12]), 2.6, 4, 0.8);
    ln([[hx + 10, hy + 15], [hx + 34, hy + 18]], 2.4, 5, 0.6);                                  // 地面
  }

  K.ink = { brush, curve, wash, splash, rays, moon, figure, ROLES };
})();
