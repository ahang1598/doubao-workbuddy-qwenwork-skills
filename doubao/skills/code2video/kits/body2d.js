// 积木：2D 动作人偶（普通脚本，挂在 window.KIT.body）。跟练片、体育动作、舞蹈的示意：正面或侧面的小人按关节角度摆姿势，
// 姿势库 + 跟拍子的动作串 + 八拍计数 + 多人队形 + 脚印步法图。不要人体模型，豆包工作的云电脑里也能跑。只由时间决定。
//   姿势（度）：{ lean 上身侧倾（正：往画面右倒；侧面图是往前倾）, bow 体前屈（正面图里上身缩短）, twist 转体 -1–1, head 头侧屈,
//     armL / armR [肩角, 肘弯, 前举]：肩角 0 下垂、90 侧平举、180 上举（往外为正）；肘弯为正往里收、为负往上翻；前举（正面图里手臂往前抬多少度，看着变短）
//     legL / legR [髋角, 膝弯, 前抬]：髋角 0 竖直、往外为正；膝弯小腿往回收；前抬（正面图里大腿往前抬，高抬腿）
//     shrug 耸肩 0–1, lift 离地像素（跳起） }。L、R 都指画面的左右：镜面示范时就是学生的左右
//   POSES 姿势库：stand 立正、armsUp 上举、armsSide 侧平举、armsFront 前平举、hips 叉腰、clap 头上拍手、chest 屈臂胸前、squat 下蹲、
//     lungeL / lungeR 侧弓步、bendL / bendR 体侧屈、twistL / twistR 转体、headL / headR 头侧屈、kneeUpL / kneeUpR 高抬腿、
//     jump 跳起、starOpen 开合跳张开、toeTouch 体前屈摸脚、shrug 耸肩、heelL / heelR 踝绕环（脚跟点地）
//   pose(name | 对象) → 姿势；mix(a, b, k) 两个姿势插值
//   draw(ctx, x, y, s, p, o)   (x, y) 两脚中间的地面；s=1 时约 410 像素高；o { view 'front'/'side', color 上衣, pants, skin, hair, shoes, alpha, label 胸前字, ghost（淡淡的虚影：上一拍的位置） }
//   routine(t, moves, o) → 姿势   moves [{ to: 'armsUp'（或姿势对象）, beats: 1 }, …]：按拍子排，每个动作在它那一拍开头 0.6 拍内到位后停住；o { bpm（默认 120）, start（第几秒开始）, from（起始姿势） }
//   counter(ctx, x, y, t, o)   八拍计数：大字 1–8 跟拍子跳，下面“第 n 个八拍”；o { bpm, start, eights（一共几个八拍）, size, color }
//   feet(ctx, steps, u, o)     脚印步法图（俯视）：steps [{ x, y, rot（度，0 脚尖朝上）, side 'L'/'R', at（第几秒印上） }]，最新一步高亮、标序号；o { size, color, hot }
//   arrow(ctx, x1, y1, x2, y2, o)  动作方向箭头（弧形）：o { bend（弯曲，像素）, color, width }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, clamp = F.clamp || ((v, a = 0, b = 1) => Math.max(a, Math.min(b, v))), sm = F.sm || (k => k * k * (3 - 2 * k));
  const R = d => d * Math.PI / 180;
  const BASE = { lean: 0, bow: 0, twist: 0, head: 0, shrug: 0, lift: 0, armL: [6, 0, 0], armR: [6, 0, 0], legL: [3, 0, 0], legR: [3, 0, 0] };
  const P = o => ({ ...BASE, ...o });
  const POSES = {
    stand: P({}),
    armsUp: P({ armL: [172, 0, 0], armR: [172, 0, 0] }),
    armsSide: P({ armL: [90, 0, 0], armR: [90, 0, 0] }),
    armsFront: P({ armL: [12, 0, 80], armR: [12, 0, 80] }),
    hips: P({ armL: [40, 118, 0], armR: [40, 118, 0] }),
    clap: P({ armL: [160, 28, 0], armR: [160, 28, 0] }),
    chest: P({ armL: [70, 150, 30], armR: [70, 150, 30] }),
    squat: P({ armL: [10, 0, 75], armR: [10, 0, 75], legL: [26, 64, 40], legR: [26, 64, 40], bow: 10 }),
    lungeL: P({ legL: [32, 34, 0], legR: [22, 0, 0], armL: [20, 0, 0], armR: [20, 0, 0], lean: -6 }),
    lungeR: P({ legR: [32, 34, 0], legL: [22, 0, 0], armL: [20, 0, 0], armR: [20, 0, 0], lean: 6 }),
    bendL: P({ lean: -24, armR: [165, 20, 0], armL: [12, 0, 0], legL: [8, 0, 0], legR: [8, 0, 0] }),
    bendR: P({ lean: 24, armL: [165, 20, 0], armR: [12, 0, 0], legL: [8, 0, 0], legR: [8, 0, 0] }),
    twistL: P({ twist: -0.85, armL: [85, 120, 20], armR: [85, 120, 20], legL: [8, 0, 0], legR: [8, 0, 0] }),
    twistR: P({ twist: 0.85, armL: [85, 120, 20], armR: [85, 120, 20], legL: [8, 0, 0], legR: [8, 0, 0] }),
    headL: P({ head: -22, armL: [40, 118, 0], armR: [40, 118, 0] }),
    headR: P({ head: 22, armL: [40, 118, 0], armR: [40, 118, 0] }),
    kneeUpL: P({ legL: [0, 0, 80], armR: [12, 70, 60], armL: [8, 0, 0] }),
    kneeUpR: P({ legR: [0, 0, 80], armL: [12, 70, 60], armR: [8, 0, 0] }),
    jump: P({ lift: 70, armL: [150, 0, 0], armR: [150, 0, 0], legL: [6, 14, 0], legR: [6, 14, 0] }),
    starOpen: P({ lift: 18, armL: [150, 0, 0], armR: [150, 0, 0], legL: [24, 0, 0], legR: [24, 0, 0] }),
    toeTouch: P({ bow: 75, armL: [8, 0, 70], armR: [8, 0, 70], legL: [6, 0, 0], legR: [6, 0, 0] }),
    shrug: P({ shrug: 1 }),
    heelL: P({ legL: [16, 0, 0], armL: [40, 118, 0], armR: [40, 118, 0] }),
    heelR: P({ legR: [16, 0, 0], armL: [40, 118, 0], armR: [40, 118, 0] }),
  };
  const pose = p => (typeof p === 'string' ? (POSES[p] || POSES.stand) : P(p || {}));
  function mix(a, b, k) {
    const out = {}; a = pose(a); b = pose(b);
    for (const key of Object.keys(BASE)) out[key] = Array.isArray(BASE[key]) ? a[key].map((v, i) => v + ((b[key][i] || 0) - v) * k) : a[key] + (b[key] - a[key]) * k;
    return out;
  }
  const L = { head: 30, neck: 14, torso: 130, sh: 52, hip: 30, up: 78, fore: 72, hand: 10, thigh: 100, shin: 96, ankle: 8, foot: 30 };
  const cap = (ctx, x1, y1, x2, y2, r, c) => { ctx.strokeStyle = c; ctx.lineWidth = 2 * r; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); };
  const dot = (ctx, x, y, r, c) => { ctx.fillStyle = c; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); };
  const darker = (h, k) => { const s = String(h).replace('#', ''); const v = [0, 2, 4].map(i => Math.round(parseInt(s.slice(i, i + 2), 16) * k)); return '#' + v.map(x => Math.max(0, Math.min(255, x)).toString(16).padStart(2, '0')).join(''); };
  function draw(ctx, x, y, s, p0, o = {}) {
    const p = pose(p0), side = o.view === 'side', C = { top: o.color || '#3c78d8', pants: o.pants || '#2c3e50', skin: o.skin || '#f2c9a0', hair: o.hair || '#3b2a20', shoes: o.shoes || '#f4f4f4' };
    if (o.ghost) { ctx.save(); ctx.globalAlpha *= 0.22; draw(ctx, x, y, s, o.ghost, { ...o, ghost: null }); ctx.restore(); }
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); if (o.alpha != null) ctx.globalAlpha *= o.alpha;
    // 腿：髋点在 (±hip, -hipY)，往下摆；落地的那条腿决定髋有多高
    const legDir = (h, k, f, sg) => { const t1 = L.thigh * Math.cos(R(f || 0)), a1 = R(h) * sg, a2 = R(h - k) * sg; return { k: [Math.sin(a1) * t1, Math.cos(a1) * t1], f: [Math.sin(a1) * t1 + Math.sin(a2) * L.shin, Math.cos(a1) * t1 + Math.cos(a2) * L.shin] }; };
    const sideLeg = (h, k) => { const a1 = R(h), a2 = R(h - k); return { k: [Math.sin(a1) * L.thigh, Math.cos(a1) * L.thigh], f: [Math.sin(a1) * L.thigh + Math.sin(a2) * L.shin, Math.cos(a1) * L.thigh + Math.cos(a2) * L.shin] }; };
    const lgL = side ? sideLeg(p.legL[0], p.legL[1]) : legDir(p.legL[0], p.legL[1], p.legL[2], -1), lgR = side ? sideLeg(p.legR[0], p.legR[1]) : legDir(p.legR[0], p.legR[1], p.legR[2], 1);
    const hipY = Math.max(lgL.f[1], lgR.f[1]) + L.ankle + (p.lift || 0), hx = side ? 0 : L.hip;
    const hipL = [side ? 0 : -hx, -hipY], hipR = [side ? 0 : hx, -hipY];
    const leg = (hp, lg, far) => { const kx = hp[0] + lg.k[0], ky = hp[1] + lg.k[1], fx = hp[0] + lg.f[0], fy = hp[1] + lg.f[1], c = far ? darker(C.pants, 0.82) : C.pants;
      cap(ctx, hp[0], hp[1], kx, ky, 17, c); cap(ctx, kx, ky, fx, fy, 14, c); const fd = side ? 1 : Math.sign(fx || (hp[0] || 1));
      cap(ctx, fx, fy + 4, fx + fd * L.foot * (side ? 1 : 0.55), fy + 6, 9, far ? darker(C.shoes, 0.85) : C.shoes); };
    // 上身：绕髋中点侧倾（侧面图是前倾），体前屈让上身变短
    const bowK = Math.cos(R(p.bow || 0)), torso = L.torso * (side ? 1 : Math.max(0.25, bowK)), shrug = (p.shrug || 0) * 12;
    const tw = Math.cos(R(clamp(Math.abs(p.twist || 0), 0, 1) * 70)), shW = L.sh * (side ? 0.2 : tw);
    const arm = (sg, a, far) => { const sx = sg * shW, sy = -torso - shrug + 6, fold = side ? 1 : Math.cos(R(a[2] || 0)), u = L.up * fold, f = L.fore * fold;
      const a1 = side ? R(a[0]) : R(a[0]) * sg, a2 = side ? R(a[0] + a[1]) : R(a[0] - a[1]) * sg;
      const ex = sx + Math.sin(a1) * u, ey = sy + Math.cos(a1) * u, wx = ex + Math.sin(a2) * f, wy = ey + Math.cos(a2) * f, c = far ? darker(C.top, 0.82) : C.top;
      cap(ctx, sx, sy, ex, ey, 12, c); cap(ctx, ex, ey, wx, wy, 10, far ? darker(C.skin, 0.9) : C.skin); dot(ctx, wx, wy, L.hand, far ? darker(C.skin, 0.9) : C.skin); };
    const upper = (part) => { ctx.save(); ctx.translate(0, -hipY); ctx.rotate(R(side ? (p.lean || 0) + (p.bow || 0) * 0.9 : (p.lean || 0))); part(); ctx.restore(); };
    if (side) { upper(() => arm(1, p.armL, true)); leg(hipL, lgL, true); }
    else { leg(hipL, lgL); leg(hipR, lgR); }
    upper(() => {
      ctx.fillStyle = C.top; ctx.beginPath();   // 躯干：肩宽到腰
      if (side) { ctx.roundRect(-26, -torso - 4, 52, torso + 14, 22); }
      else { ctx.moveTo(-shW - 6, -torso - shrug + 2); ctx.lineTo(shW + 6, -torso - shrug + 2); ctx.lineTo(L.hip + 14, 8); ctx.lineTo(-L.hip - 14, 8); ctx.closePath(); }
      ctx.fill();
      ctx.fillStyle = C.pants; ctx.beginPath(); ctx.roundRect(side ? -24 : -L.hip - 16, -8, side ? 48 : 2 * L.hip + 32, 24, 10); ctx.fill();
      if (o.label && !side) { ctx.fillStyle = '#ffffff'; ctx.font = `800 ${28}px sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(o.label, 0, -torso * 0.55); }
      ctx.save(); ctx.translate(0, -torso - shrug); ctx.rotate(R(p.head || 0));   // 头和脖子
      cap(ctx, 0, 0, 0, -L.neck, 9, C.skin); const hy = -L.neck - L.head;
      dot(ctx, side ? 4 : 0, hy, L.head, C.skin);
      ctx.fillStyle = C.hair; ctx.beginPath(); ctx.arc(side ? 0 : 0, hy - 4, L.head + 2, Math.PI * (side ? 0.95 : 1.05), Math.PI * (side ? 2.15 : 1.95)); ctx.fill();
      if (!side && (p.bow || 0) < 50) { dot(ctx, -10, hy + 2, 3.2, '#3b2a20'); dot(ctx, 10, hy + 2, 3.2, '#3b2a20'); ctx.strokeStyle = '#b5523b'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(0, hy + 10, 8, 0.2 * Math.PI, 0.8 * Math.PI); ctx.stroke(); }
      if (side) dot(ctx, 22, hy, 3.2, '#3b2a20');
      ctx.restore();
      if (!side) { arm(-1, p.armL); arm(1, p.armR); }
    });
    if (side) { leg(hipR, lgR); upper(() => arm(1, p.armR)); }
    ctx.restore();
  }
  function routine(t, moves, o = {}) {
    const B = 60 / (o.bpm || 120), at = (t - (o.start || 0)) / B; let acc = 0, prev = pose(o.from || 'stand');
    if (at <= 0) return prev;
    for (const m of moves || []) { const n = m.beats || 1, tgt = pose(m.to); if (at < acc + n) return mix(prev, tgt, sm(clamp((at - acc) / Math.min(n, m.ease ?? 0.6)))); acc += n; prev = tgt; }
    return prev;
  }
  function counter(ctx, x, y, t, o = {}) {
    const B = 60 / (o.bpm || 120), b = Math.floor((t - (o.start || 0)) / B), size = o.size || 120, col = o.color || '#E8A33D';
    ctx.save(); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    if (b < 0) { ctx.fillStyle = col; ctx.font = `800 ${size * 0.5}px sans-serif`; ctx.fillText('预备', x, y); ctx.restore(); return; }
    const ph = ((t - (o.start || 0)) / B) - b, pulse = 1 + 0.18 * Math.max(0, 1 - ph * 3), n = (b % 8) + 1, eight = Math.floor(b / 8) + 1;
    ctx.fillStyle = col; ctx.font = `900 ${Math.round(size * pulse)}px sans-serif`; ctx.fillText(String(n), x, y);
    ctx.globalAlpha *= 0.8; ctx.font = `700 ${Math.round(size * 0.26)}px sans-serif`; ctx.fillText(`第 ${eight} 个八拍${o.eights ? ` / 共 ${o.eights} 个` : ''}`, x, y + size * 0.72);
    ctx.restore();
  }
  function foot(ctx, x, y, rot, side, sz, c) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(R(rot || 0)); if (side === 'L') ctx.scale(-1, 1); ctx.fillStyle = c;
    ctx.beginPath(); ctx.ellipse(2, -sz * 0.28, sz * 0.32, sz * 0.42, 0.12, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.ellipse(-1, sz * 0.38, sz * 0.24, sz * 0.26, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore();
  }
  function feet(ctx, steps, u, o = {}) {
    const sz = o.size || 70, c = o.color || 'rgba(60,60,60,0.55)', hot = o.hot || '#E8A33D', shown = (steps || []).filter(st => u >= (st.at ?? 0));
    shown.forEach((st, i) => { const last = i === shown.length - 1, a = sm(clamp((u - (st.at ?? 0)) / 0.25));
      ctx.save(); ctx.globalAlpha *= a; foot(ctx, st.x, st.y, st.rot, st.side, sz, last ? hot : c);
      ctx.fillStyle = '#ffffff'; ctx.font = `800 ${Math.round(sz * 0.3)}px sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(String(i + 1), st.x, st.y - sz * 0.25); ctx.restore(); });
    return shown.length;
  }
  function arrow(ctx, x1, y1, x2, y2, o = {}) {
    const bend = o.bend ?? 40, mx = (x1 + x2) / 2, my = (y1 + y2) / 2, dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy) || 1, cx = mx - dy / len * bend, cy = my + dx / len * bend;
    ctx.save(); ctx.strokeStyle = o.color || '#E8A33D'; ctx.fillStyle = ctx.strokeStyle; ctx.lineWidth = o.width || 8; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.quadraticCurveTo(cx, cy, x2, y2); ctx.stroke();
    const ang = Math.atan2(y2 - cy, x2 - cx), hl = (o.width || 8) * 3.2;
    ctx.beginPath(); ctx.moveTo(x2 + Math.cos(ang) * hl * 0.4, y2 + Math.sin(ang) * hl * 0.4); ctx.lineTo(x2 - Math.cos(ang - 0.5) * hl, y2 - Math.sin(ang - 0.5) * hl); ctx.lineTo(x2 - Math.cos(ang + 0.5) * hl, y2 - Math.sin(ang + 0.5) * hl); ctx.closePath(); ctx.fill();
    ctx.restore();
  }
  K.body = { POSES, pose, mix, draw, routine, counter, feet, arrow };
})();
