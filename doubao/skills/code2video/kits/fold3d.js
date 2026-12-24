// 积木：画布上的简易 3D（普通脚本，挂在 window.KIT.fold3d）。不用 WebGL，适合“能卷、能折的面”——纸、叶子、布、包装：
// 面切成小块，按远近排序画（画家算法），米粒、手、绳子这些东西也排进同一个顺序，被挡住的自然看不见。
//   向量：v add sub mul dot cross norm vlerp radial rotAxis rotY
//   相机：cam = makeCam({ F: 2900, cx: 960, cy: 430 }); cam.set({ elev, dist, target, yaw }); cam.proj(p) → { x, y, z }; cam.px(z) 每毫单位多少像素
//   画：painter = makePainter(); painter.push(z, () => {…}); painter.flush()（远的先画）
//   面：sheet(painter, cam, grid, { colors:[外面, 里面], light, veins, edge }) —— grid 是二维点阵 grid[i][j]（世界坐标）
//   卷：wrapCone(x, y, isa, opts) —— 平面上的点按圆锥展开面卷到圆锥上（isa = 1/sinα，1 是摊平；每一帧都是同一张面，卷的过程不拉伸）
//   捏：roundTri(P, m, front, amp) —— 横截面从圆变成圆角三角（三瓣余弦，处处光滑；尖角形变会让网格在棱上采出锯齿）
// 一整套用法（两片箬竹叶折漏斗、掖叶柄、折盖、捏三角、绕绳）见 examples/demo-zongzi/scene.js。
(function () {
  const K = (window.KIT = window.KIT || {});
  const v = (x, y, z) => ({ x, y, z });
  const add = (a, b) => v(a.x + b.x, a.y + b.y, a.z + b.z), sub = (a, b) => v(a.x - b.x, a.y - b.y, a.z - b.z);
  const mul = (a, s) => v(a.x * s, a.y * s, a.z * s), dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z;
  const cross = (a, b) => v(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
  const norm = a => mul(a, 1 / (Math.hypot(a.x, a.y, a.z) || 1));
  const vlerp = (a, b, u) => v(a.x + (b.x - a.x) * u, a.y + (b.y - a.y) * u, a.z + (b.z - a.z) * u);
  const radial = p => Math.hypot(p.x, p.z);
  function rotAxis(p, a, b, ang) { const k = norm(sub(b, a)), q = sub(p, a), c = Math.cos(ang), s = Math.sin(ang); return add(a, add(add(mul(q, c), mul(cross(k, q), s)), mul(k, dot(k, q) * (1 - c)))); }
  const rotY = (p, th) => v(p.x * Math.cos(th) - p.z * Math.sin(th), p.y, p.x * Math.sin(th) + p.z * Math.cos(th));

  function makeCam({ F = 2900, cx = 960, cy = 430 } = {}) {
    const cam = { F, cx, cy, C: v(0, 0, 5), R: v(1, 0, 0), U: v(0, 1, 0), Fw: v(0, 0, -1) };
    // elev 俯角（弧度）、dist 距离、target 注视点、yaw 绕竖轴转（0 是从 +z 看过去）
    cam.set = ({ elev = 0.4, dist = 3, target = v(0, 0, 0), yaw = 0 }) => {
      const off = v(Math.sin(yaw) * Math.cos(elev) * dist, Math.sin(elev) * dist, Math.cos(yaw) * Math.cos(elev) * dist);
      cam.C = add(target, off); cam.Fw = norm(sub(target, cam.C)); cam.R = norm(cross(cam.Fw, v(0, 1, 0))); cam.U = cross(cam.R, cam.Fw);
      if (Math.abs(cam.R.x) + Math.abs(cam.R.z) < 1e-6) cam.R = v(1, 0, 0);
    };
    cam.proj = p => { const d = sub(p, cam.C), z = dot(d, cam.Fw); return { x: cam.cx + cam.F * dot(d, cam.R) / z, y: cam.cy - cam.F * dot(d, cam.U) / z, z }; };
    cam.px = z => cam.F / z / 1000;
    return cam;
  }
  function makePainter() { const list = []; return { push: (z, draw) => list.push({ z, draw }), flush() { list.sort((a, b) => b.z - a.z); for (const p of list) p.draw(); list.length = 0; } }; }
  const rgb = (c, k, a = 1) => `rgba(${Math.round(c[0] * k)},${Math.round(c[1] * k)},${Math.round(c[2] * k)},${a})`;

  // 一张面：grid[i][j] 世界坐标点阵（i 沿长度、j 沿宽度）。外面、里面颜色不同，按朝向光源打明暗；
  // veins 画沿长度的平行线（叶脉、纸纹），edge 是轮廓线颜色（edgeAlpha 调淡，包起来以后螺旋的边会显得乱）
  function sheet(ctx, painter, cam, grid, { colors = [[58, 128, 56], [126, 176, 86]], light = norm(v(-0.45, 0.85, 0.55)), veins = true, edge = 'rgb(28,70,30)', edgeAlpha = 1, edgeW = 2.4, midrib = true } = {}) {
    const NU = grid.length - 1, NV = grid[0].length - 1, P = grid.map(r => r.map(p => cam.proj(p)));
    for (let i = 0; i < NU; i++) for (let j = 0; j < NV; j++) {
      const a = grid[i][j], b = grid[i + 1][j], c = grid[i + 1][j + 1], d = grid[i][j + 1];
      let n = norm(cross(sub(b, a), sub(d, a)));
      const ctr = mul(add(add(a, b), add(c, d)), 0.25), outside = dot(n, sub(cam.C, ctr)) > 0; if (!outside) n = mul(n, -1);
      const shade = 0.6 + 0.42 * Math.max(0, dot(n, light)), q = [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]], z = (q[0].z + q[1].z + q[2].z + q[3].z) / 4, cc = outside ? colors[0] : colors[1];
      painter.push(z, () => {
        ctx.beginPath(); ctx.moveTo(q[0].x, q[0].y); for (let k = 1; k < 4; k++) ctx.lineTo(q[k].x, q[k].y); ctx.closePath();
        const fill = rgb(cc, shade); ctx.fillStyle = fill; ctx.fill(); ctx.strokeStyle = fill; ctx.lineWidth = 1.2; ctx.stroke(); // 同色描一圈，小块之间不露缝
        const k = cam.px(z);
        if (veins && j > 0) { const mid = midrib && j === NV / 2; ctx.beginPath(); ctx.moveTo(q[0].x, q[0].y); ctx.lineTo(q[1].x, q[1].y); ctx.strokeStyle = rgb([235, 245, 200], shade, mid ? 0.5 : 0.22); ctx.lineWidth = (mid ? 2.2 : 1.1) * k; ctx.stroke(); }
        if (edge && edgeAlpha > 0) {
          ctx.save(); ctx.globalAlpha *= edgeAlpha; ctx.strokeStyle = edge; ctx.lineWidth = edgeW * k; ctx.lineCap = 'round';
          if (j === 0) { ctx.beginPath(); ctx.moveTo(q[0].x, q[0].y); ctx.lineTo(q[1].x, q[1].y); ctx.stroke(); }
          if (j === NV - 1) { ctx.beginPath(); ctx.moveTo(q[3].x, q[3].y); ctx.lineTo(q[2].x, q[2].y); ctx.stroke(); }
          if (i === 0) { ctx.beginPath(); ctx.moveTo(q[0].x, q[0].y); ctx.lineTo(q[3].x, q[3].y); ctx.stroke(); }
          ctx.restore();
        }
      });
    }
  }
  // 按圆锥展开面卷：平面上以 apex 为尖的点 (x, y)（y 朝上），卷到尖朝下、轴竖直的圆锥上。
  // front：平面上“正上方”那条线卷好后朝哪个方位角（默认朝镜头 +z）；两边往后绕、在背后叠住。
  // layer：叠几层时每层往里让一点（0 外层）；outward：卷的越多越往外让一点，叠住的两层不打架
  function wrapCone(x, y, isa, { apex = { x: 0, y: 0 }, front = Math.PI / 2, layer = 0, isaMax = 2.28, outward = 0.012, gap = 0.004 } = {}) {
    const dx = x - apex.x, dy = y - apex.y, r = Math.hypot(dx, dy), ph = Math.atan2(dy, dx);
    const sa = 1 / isa, ca = Math.sqrt(Math.max(0, 1 - sa * sa)), psi = front + (ph - Math.PI / 2) * isa;
    const d = outward * ph / Math.PI * (isa - 1) / (isaMax - 1) - gap * layer;
    const rad = r * sa + d * ca, hgt = r * ca - d * sa;
    return v(rad * Math.cos(psi), hgt, rad * Math.sin(psi));
  }
  function roundTri(P, m, front = Math.PI / 2, amp = 0.28) { if (m <= 0) return P; const r = radial(P); if (r < 1e-6) return P; const f = 1 + m * amp * Math.cos(3 * (Math.atan2(P.z, P.x) - (front - Math.PI / 3))); return v(P.x * f, P.y, P.z * f); }
  K.fold3d = { v, add, sub, mul, dot, cross, norm, vlerp, radial, rotAxis, rotY, makeCam, makePainter, rgb, sheet, wrapCone, roundTri };
})();
