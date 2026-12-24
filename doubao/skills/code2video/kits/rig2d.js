// 积木：图片切部件做骨骼动画（普通脚本，挂在 window.KIT.rig）。一张角色图（AI 生成或用户给的，纯色底或透明底）按多边形切成部件，
// 部件绕关节转：老麻雀扑下来、熊猫挥手、讲师点头。积木画不了的角色（特定画风、写实一点的动物和人）走这条路。只由时间决定。
//   make(def) → rig   def {
//       src: 'assets/麻雀.png'（放在片子目录 assets/ 里）；key: '#ffffff'（抠掉这个颜色的底：只抠和图片边缘连着的，角色身上的白留着；绿幕要全抠写 keyAll: true；透明底不写）、tol（容差，默认 40）；
//       parts: [{ id, parent（上一级部件的 id，根部件不写）, poly: [[x, y], …]（部件轮廓）, pivot: [x, y]（和上一级相连的关节）, z（前后，默认按书写顺序，后写的在前） }]；
//       anchor: [x, y]（这一点放到画面的 (x, y)，默认图片底边中点）；mouth: { part: 'jaw', deg: 18 }（张嘴时这个部件转多少度）
//     } 坐标都写原图像素，或者都写 0–1 的比例（左上 0,0，右下 1,1）
//   draw(ctx, rig, x, y, s, pose, o)   pose { 部件 id: 转角（度，顺时针为正）, root: { dx, dy, rot } }；o { flip（朝左）, alpha, shadow（脚下影子）, mouth 0–1 }
//   keys(t, frames) → pose            关键帧：frames [[秒, pose], …]，两帧之间缓动，没写的部件按 0 度
//   wave(t, amp, hz, phase) → 度       周期摆动（翅膀扇、尾巴摇、呼吸起伏）
//   loaded(rig) → 图读到了没有
// 切部件的要领：相邻部件在关节处多切一点（重叠 10–20 像素），转起来才没有缝；关节放在重叠区域中间；整张图里没被任何部件框住的地方不画。
// 找坐标：node $C/tools/rig-grid.mjs assets/麻雀.png 出一张带坐标格的图（细线 50 像素、粗线 100 像素，红线标 0.1–0.9 的比例），照着写 poly 和 pivot。
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, sm = F.sm || (k => k * k * (3 - 2 * k));
  const hex = h => { const s = String(h).replace('#', ''), f = s.length === 3 ? [...s].map(c => c + c).join('') : s; return [0, 2, 4].map(i => parseInt(f.slice(i, i + 2), 16)); };
  const make = def => ({ def, im: K.shots ? K.shots.img(def.src) : null });
  const loaded = r => !!(r && r.im && !r.im.bad && r.im.naturalWidth);
  // 第一次画时才处理：抠底、把比例坐标换成像素
  function prep(r) {
    if (r.cv) return true; if (!loaded(r)) return false;
    const w = r.im.naturalWidth, h = r.im.naturalHeight, c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d'); g.drawImage(r.im, 0, 0);
    if (r.def.key) {
      try {
        const d = g.getImageData(0, 0, w, h), p = d.data, [kr, kg, kb] = hex(r.def.key), tol = r.def.tol ?? 40;
        const dist = i => Math.abs(p[i] - kr) + Math.abs(p[i + 1] - kg) + Math.abs(p[i + 2] - kb);
        if (r.def.keyAll) { for (let i = 0; i < p.length; i += 4) { const e = dist(i); if (e < tol) p[i + 3] = 0; else if (e < tol * 2) p[i + 3] = Math.round(p[i + 3] * (e - tol) / tol); } }
        else {   // 默认只抠和图片边缘连着的底色（从四边往里漫），角色身上同样颜色的地方（白脸颊、眼白）留着
          const seen = new Uint8Array(w * h), st = [];
          const push = (x, y) => { const j = y * w + x; if (seen[j]) return; seen[j] = 1; const e = dist(j * 4); if (e < tol) { p[j * 4 + 3] = 0; st.push(j); } else if (e < tol * 2) p[j * 4 + 3] = Math.round(p[j * 4 + 3] * (e - tol) / tol); };
          for (let x = 0; x < w; x++) { push(x, 0); push(x, h - 1); } for (let y = 0; y < h; y++) { push(0, y); push(w - 1, y); }
          while (st.length) { const j = st.pop(), x = j % w, y = (j - x) / w; if (x > 0) push(x - 1, y); if (x < w - 1) push(x + 1, y); if (y > 0) push(x, y - 1); if (y < h - 1) push(x, y + 1); }
        }
        g.putImageData(d, 0, 0);
      } catch (e) { /* 读不到像素就不抠底 */ }
    }
    const pts = (r.def.parts || []).flatMap(p => [...(p.poly || []), ...(p.pivot ? [p.pivot] : [])]).concat(r.def.anchor ? [r.def.anchor] : []);
    const frac = pts.length > 0 && pts.every(([x, y]) => x <= 1.5 && y <= 1.5), U = ([x, y]) => (frac ? [x * w, y * h] : [x, y]);
    r.parts = (r.def.parts || []).map((p, i) => ({ ...p, z: p.z ?? i, poly: (p.poly || []).map(U), pivot: p.pivot ? U(p.pivot) : null }));
    r.by = Object.fromEntries(r.parts.map(p => [p.id, p])); r.order = [...r.parts].sort((a, b) => a.z - b.z);
    r.anchor = r.def.anchor ? U(r.def.anchor) : [w / 2, h]; r.cv = c; r.w = w; r.h = h;
    return true;
  }
  function chain(r, p) { const out = []; let q = p, n = 0; while (q && n++ < 32) { out.unshift(q); q = q.parent ? r.by[q.parent] : null; } return out; }
  function draw(ctx, r, x, y, s, pose = {}, o = {}) {
    if (!prep(r)) { ctx.save(); ctx.fillStyle = '#c0392b'; ctx.font = '600 32px sans-serif'; ctx.textAlign = 'center'; ctx.fillText('角色图没读到：' + (r && r.def ? r.def.src : ''), x, y - 40); ctx.restore(); return; }
    const root = pose.root || {}, P = { ...pose };
    if (r.def.mouth && o.mouth) P[r.def.mouth.part] = (P[r.def.mouth.part] || 0) + o.mouth * (r.def.mouth.deg ?? 18);
    if (o.shadow) { ctx.save(); ctx.globalAlpha *= 0.18 * (o.alpha ?? 1); ctx.fillStyle = '#000'; ctx.beginPath(); ctx.ellipse(x + (root.dx || 0), y, r.w * s * 0.28, r.w * s * 0.05, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
    for (const p of r.order) {
      if (p.poly.length < 3) continue;
      ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha;
      ctx.translate(x + (root.dx || 0), y + (root.dy || 0)); ctx.scale(s * (o.flip ? -1 : 1), s); ctx.rotate((root.rot || 0) * Math.PI / 180); ctx.translate(-r.anchor[0], -r.anchor[1]);
      for (const q of chain(r, p)) { const a = (P[q.id] || 0) * Math.PI / 180; if (a && q.pivot) { ctx.translate(q.pivot[0], q.pivot[1]); ctx.rotate(a); ctx.translate(-q.pivot[0], -q.pivot[1]); } }
      ctx.beginPath(); p.poly.forEach(([px, py], i) => (i ? ctx.lineTo(px, py) : ctx.moveTo(px, py))); ctx.closePath(); ctx.clip();
      ctx.drawImage(r.cv, 0, 0); ctx.restore();
    }
  }
  function keys(t, frames) {
    if (!frames || !frames.length) return {};
    const fs = [...frames].sort((a, b) => a[0] - b[0]), cp = p => JSON.parse(JSON.stringify(p || {}));
    if (t <= fs[0][0]) return cp(fs[0][1]); if (t >= fs[fs.length - 1][0]) return cp(fs[fs.length - 1][1]);
    let i = 0; while (i < fs.length - 2 && t > fs[i + 1][0]) i++;
    const [t0, a] = fs[i], [t1, b] = fs[i + 1], k = sm(Math.min(1, Math.max(0, (t - t0) / Math.max(1e-6, t1 - t0)))), L = (u, v) => (u || 0) + ((v || 0) - (u || 0)) * k;
    const out = {}; for (const id of new Set([...Object.keys(a), ...Object.keys(b)])) if (id !== 'root') out[id] = L(a[id], b[id]);
    const ra = a.root || {}, rb = b.root || {}; out.root = { dx: L(ra.dx, rb.dx), dy: L(ra.dy, rb.dy), rot: L(ra.rot, rb.rot) };
    return out;
  }
  const wave = (t, amp = 10, hz = 1, ph = 0) => amp * Math.sin(2 * Math.PI * hz * t + ph);
  K.rig = { make, draw, keys, wave, loaded };
})();
