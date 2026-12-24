import * as THREE from 'three';
// 碳酸钠、碳酸氢钠分别与稀盐酸反应，气球膨胀快慢对比（3D 模拟）
// 气体体积由化学计量算：3 g NaHCO3 → 0.0357 mol CO2 ≈ 0.80 L；3 g Na2CO3 → 0.0283 mol CO2 ≈ 0.63 L（按酸过量、常温约 22.4 L/mol 粗算）。
// Na2CO3 先和盐酸生成 NaHCO3（这一步不放气），所以起步慢；气球半径由体积反推：V = 4.44·s³（单位气球轮廓的体积）。
const { TL, W, H, ctx, clamp, lerp, sm, ramp, eio, eout, rng, text } = FILM;
const T0 = TL.react;                    // 粉末落进酸里、反应开始的时刻
const LIFT = TL.lift;                   // [开始, 结束]：把垂着的气球提起来
const VMAX = { c: 0.63e-3, b: 0.80e-3 }; // m³
const vol = (k, t) => {
  const u = t - T0;
  if (u <= 0) return 0;
  return k === 'b' ? VMAX.b * (1 - Math.exp(-u / 1.4)) : VMAX.c * (1 - Math.exp(-Math.max(0, u - 0.9) / 3.2));
};
const rate = (k, t) => (vol(k, t + 0.05) - vol(k, t - 0.05)) / 0.1; // m³/s

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(30, W / H, 0.005, 20);

/* ── 环境光：一个简单的摄影棚（渐变球 + 几块柔光板），烘成 PMREM 给玻璃和液体反射 ── */
{
  const env = new THREE.Scene();
  const g = new THREE.SphereGeometry(5, 48, 24), pos = g.attributes.position, col = [];
  for (let i = 0; i < pos.count; i++) {
    const y = pos.getY(i) / 5, c = new THREE.Color().setHSL(0.57, 0.18, 0.06 + 0.22 * Math.max(0, y) + 0.04 * (1 - Math.abs(y)));
    col.push(c.r, c.g, c.b);
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  env.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ side: THREE.BackSide, vertexColors: true })));
  const panel = (w, h, x, y, z, k) => {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(k, k, k * 1.02), side: THREE.DoubleSide }));
    p.position.set(x, y, z); p.lookAt(0, 0, 0); env.add(p);
  };
  panel(2.6, 1.8, -2.6, 2.0, 2.2, 7);
  panel(1.4, 2.6, 3.2, 1.2, -0.8, 3.5);
  panel(5, 0.5, 0, 3.6, -0.5, 2.5);
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(env, 0.03).texture;
}

/* ── 弧形摄影棚背景（台面和背板连成一体）、灯 ── */
{
  const prof = [];
  for (let i = 0; i <= 40; i++) { const u = i / 40; prof.push(u < 0.55 ? [0.45 - u / 0.55 * 0.6, 0] : (() => { const a = (u - 0.55) / 0.45 * Math.PI / 2; return [-0.15 - Math.sin(a) * 0.25, 0.25 - Math.cos(a) * 0.25]; })()); }
  prof.push([-0.4, 0.9]);
  const segs = prof.length - 1, geo = new THREE.BufferGeometry(), pos = [], col = [], idx = [];
  for (let i = 0; i <= segs; i++) for (const x of [-1.2, 1.2]) {
    const [z, y] = prof[i]; pos.push(x, y, z);
    const c = new THREE.Color().setHSL(0.58, 0.12, 0.62 + 0.18 * Math.min(1, y / 0.5) - 0.06 * Math.max(0, (z - 0.1) / 0.35));
    col.push(c.r, c.g, c.b);
  }
  for (let i = 0; i < segs; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  geo.setIndex(idx); geo.computeVertexNormals();
  const sweep = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92, side: THREE.DoubleSide }));
  sweep.receiveShadow = true; scene.add(sweep);
  const key = new THREE.DirectionalLight(0xfff4e8, 2.4);
  key.position.set(-0.5, 0.9, 0.7); key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -0.4, right: 0.4, top: 0.4, bottom: -0.4, near: 0.1, far: 3 });
  key.shadow.bias = -0.0004; key.shadow.radius = 8;
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xcfe3ff, 1.4); rim.position.set(0.6, 0.5, -0.8); scene.add(rim);
  scene.add(new THREE.HemisphereLight(0xeef3f8, 0x3a3634, 0.55));
}

/* ── 锥形瓶（50 mL）：外形、玻璃、液体 ── */
const R_BASE = 0.0265, Y_CONE = 0.066, R_NECK = 0.0105, Y_TOP = 0.085;
const rAt = y => (y <= 0.004 ? R_BASE - 0.004 + y : y <= Y_CONE ? R_BASE - (R_BASE - R_NECK) * (y - 0.004) / (Y_CONE - 0.004) : R_NECK);
function flaskPts(inset = 0, top = Y_TOP) {
  const p = [new THREE.Vector2(0.0001, inset)];
  for (let i = 0; i <= 40; i++) {
    const y = inset + (top - inset) * i / 40;
    p.push(new THREE.Vector2(Math.max(0.0005, rAt(y) - inset), y));
  }
  return p;
}
// 液体高度：20 mL 在锥形底里的高度，逐层积分求出
const H_LIQ = (() => { let v = 0, y = 0; while (v < 20e-6) { const r = rAt(y) - 0.0012; v += Math.PI * r * r * 0.00005; y += 0.00005; } return y; })();
const glassMat = new THREE.MeshPhysicalMaterial({ color: 0xf2fbff, roughness: 0.06, metalness: 0, transmission: 0.92, thickness: 0.012, ior: 1.5, attenuationColor: new THREE.Color(0xb8e6da), attenuationDistance: 0.05, specularIntensity: 1, envMapIntensity: 2.2, side: THREE.DoubleSide });
const liqMat = new THREE.MeshPhysicalMaterial({ color: 0xd6ecff, roughness: 0.04, transmission: 0.8, thickness: 0.03, ior: 1.33, attenuationColor: new THREE.Color(0x8cc4f0), attenuationDistance: 0.025, envMapIntensity: 1.6 });
const foamMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.7, transparent: true, opacity: 0.0, emissive: 0x404850, emissiveIntensity: 0.3 });
const latex = hex => new THREE.MeshPhysicalMaterial({ color: hex, roughness: 0.3, clearcoat: 0.7, clearcoatRoughness: 0.2, sheen: 0.4, sheenColor: new THREE.Color(0xffffff), transmission: 0.1, thickness: 0.001 });

function makeRig(x, k, color) {
  const g = new THREE.Group(); g.position.x = x; scene.add(g);
  const flask = new THREE.Mesh(new THREE.LatheGeometry(flaskPts(0), 64), glassMat);
  flask.castShadow = true; g.add(flask);
  const lip = new THREE.Mesh(new THREE.TorusGeometry(R_NECK + 0.0004, 0.0012, 12, 48), glassMat);
  lip.rotation.x = Math.PI / 2; lip.position.y = Y_TOP; g.add(lip);
  const liquid = new THREE.Mesh(new THREE.LatheGeometry(flaskPts(0.0012, H_LIQ), 64), liqMat); g.add(liquid);
  const surf = new THREE.Mesh(new THREE.CircleGeometry(rAt(H_LIQ) - 0.0012, 48), liqMat);
  surf.rotation.x = -Math.PI / 2; surf.position.y = H_LIQ; g.add(surf);
  const men = new THREE.Mesh(new THREE.TorusGeometry(rAt(H_LIQ) - 0.0014, 0.0007, 8, 64), new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0x9fcfff, emissiveIntensity: 0.4, roughness: 0.2 }));
  men.rotation.x = Math.PI / 2; men.position.y = H_LIQ; g.add(men);
  const foam = new THREE.Mesh(new THREE.CylinderGeometry(rAt(H_LIQ) - 0.0016, rAt(H_LIQ) - 0.0012, 1, 48, 1, true), foamMat.clone());
  foam.position.y = H_LIQ; g.add(foam);
  const foamTop = new THREE.Mesh(new THREE.CircleGeometry(rAt(H_LIQ) - 0.0015, 48), foamMat.clone());
  foamTop.rotation.x = -Math.PI / 2; g.add(foamTop);
  // 气球：套在瓶口的一截管 + 绕瓶口转动的气球身子（垂着 → 提起）
  const mat = latex(color);
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(R_NECK + 0.0016, R_NECK + 0.0018, 0.012, 40, 1, true), mat);
  neck.position.y = Y_TOP - 0.003; neck.castShadow = true; g.add(neck);
  const pivot = new THREE.Group(); pivot.position.y = Y_TOP + 0.003; g.add(pivot);
  const prof = [];
  const ctrl = [[0.16, 0], [0.42, 0.18], [0.78, 0.5], [0.98, 0.95], [0.96, 1.35], [0.74, 1.78], [0.38, 2.04], [0.0005, 2.12]];
  const curve = new THREE.SplineCurve(ctrl.map(([r, y]) => new THREE.Vector2(r, y)));
  curve.getPoints(48).forEach(v => prof.push(new THREE.Vector2(Math.max(0.0005, v.x), v.y)));
  const body = new THREE.Mesh(new THREE.LatheGeometry(prof, 72), mat);
  body.castShadow = true; pivot.add(body);
  // 粉末（白色小颗粒）和气泡
  const N_POW = 140, N_BUB = 520;
  const pow = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 6, 4), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9 }), N_POW);
  const bub = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 6), new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.05, transmission: 0.6, thickness: 0.0005, transparent: true, opacity: 0.85 }), N_BUB);
  g.add(pow); g.add(bub);
  const r = rng(k === 'b' ? 11 : 23);
  const powders = Array.from({ length: N_POW }, (_, i) => ({ t: LIFT[1] - 0.25 + (i / N_POW) * 0.55 + r() * 0.08, a: r() * 6.28, d: Math.sqrt(r()) * 0.006, size: 0.0007 + r() * 0.0009, land: [Math.cos(r() * 6.28) * Math.sqrt(r()) * 0.016, Math.sin(r() * 6.28) * Math.sqrt(r()) * 0.016] }));
  // 气泡按反应速率生成：累计放气量每到一个份额就冒一个泡（与帧无关，能并行渲染）
  const cum = []; let acc = 0; const per = (k === 'b' ? VMAX.b : VMAX.c) / 420;
  for (let t = T0; t < TL.duration; t += 0.005) { acc += rate(k, t) * 0.005; while (acc > per * (cum.length + 1) && cum.length < N_BUB) cum.push(t); }
  const bubbles = cum.map(t => ({ t, a: r() * 6.28, d: Math.sqrt(r()) * 0.019, size: 0.0009 + r() * 0.0016, v: 0.025 + r() * 0.025 }));
  return { g, k, body, pivot, mat, pow, powders, bub, bubbles, foam, foamTop, surf };
}
const rigs = [makeRig(-0.068, 'c', 0x2f6fd6), makeRig(0.068, 'b', 0xe2552d)];

const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), S = new THREE.Vector3(), P = new THREE.Vector3();
function update(rig, t) {
  // 气球：提起前垂在瓶身一侧（绕瓶口转 115°），提起后随气体体积鼓起来
  const lift = eio(ramp(t, LIFT[0], LIFT[1]));
  const ang = lerp(2.0, 0, lift) * (rig.k === 'b' ? 1 : -1);
  rig.pivot.rotation.z = ang;
  const V = vol(rig.k, t), s = Math.cbrt(V / 4.44);
  const sx = Math.max(0.013, s), sy = Math.max(0.021, s);
  rig.body.scale.set(sx, sy, sx);
  rig.body.position.y = 0;
  rig.mat.transmission = 0.08 + 0.25 * clamp(s / 0.056);
  rig.mat.color.offsetHSL(0, 0, 0); // 颜色不变，透光随鼓起变强
  // 粉末：气球提到一半开始从瓶口落下，落到液面后散开、溶解
  rig.powders.forEach((p, i) => {
    const u = t - p.t;
    let y, x = Math.cos(p.a) * p.d, z = Math.sin(p.a) * p.d, sc = p.size;
    if (u < 0) { sc = 0; y = Y_TOP; }
    else {
      const fall = Math.min(u, 0.32);
      y = Y_TOP + 0.004 - (fall / 0.32) * (Y_TOP + 0.004 - H_LIQ);
      if (u > 0.32) { const w = clamp((u - 0.32) / 0.25); x = lerp(x, p.land[0], w); z = lerp(z, p.land[1], w); y = H_LIQ - 0.002 * w; sc = p.size * (1 - clamp((u - 0.6) / (rig.k === 'b' ? 1.2 : 2.6))); }
    }
    P.set(x, y, z); S.setScalar(Math.max(0, sc)); M.compose(P, Q, S); rig.pow.setMatrixAt(i, M);
  });
  rig.pow.instanceMatrix.needsUpdate = true;
  // 气泡：从底部冒出，升到液面破掉
  rig.bubbles.forEach((b, i) => {
    const u = t - b.t, life = H_LIQ / b.v;
    let sc = 0; if (u > 0 && u < life) sc = b.size * (0.6 + 0.4 * u / life);
    P.set(Math.cos(b.a) * b.d + Math.sin(u * 30 + i) * 0.0006, 0.0015 + b.v * Math.max(0, u), Math.sin(b.a) * b.d);
    S.setScalar(sc); M.compose(P, Q, S); rig.bub.setMatrixAt(i, M);
  });
  for (let i = rig.bubbles.length; i < rig.bub.count; i++) { S.setScalar(0); M.compose(P, Q, S); rig.bub.setMatrixAt(i, M); }
  rig.bub.instanceMatrix.needsUpdate = true;
  // 泡沫层：厚度跟着放气速率
  const fr = clamp(rate(rig.k, t) / 4e-4);
  const th = 0.0008 + 0.009 * fr;
  rig.foam.scale.y = th; rig.foam.position.y = H_LIQ + th / 2;
  rig.foam.material.opacity = 0.75 * clamp(fr * 1.5);
  rig.foamTop.position.y = H_LIQ + th; rig.foamTop.material.opacity = 0.8 * clamp(fr * 1.5);
  rig.surf.position.y = H_LIQ + 0.0003 * Math.sin(t * 40) * fr;
}

const project = (v3) => { const v = v3.clone().project(camera); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H]; };
function chip(x, y, line1, line2, color, a) {
  if (a <= 0) return;
  ctx.save(); ctx.globalAlpha = a;
  ctx.fillStyle = 'rgba(14,20,26,0.62)';
  const w = 270, h = 96; ctx.beginPath(); ctx.roundRect(x - w / 2, y - h / 2, w, h, 16); ctx.fill();
  ctx.fillStyle = color; ctx.beginPath(); ctx.roundRect(x - w / 2, y - h / 2, 8, h, [16, 0, 0, 16]); ctx.fill();
  ctx.restore();
  text(line1, x + 4, y - 18, { size: 34, weight: 700, alpha: a, shadow: 0 });
  text(line2, x + 4, y + 22, { size: 26, weight: 500, color: '#c9d3dc', alpha: a, shadow: 0 });
}

FILM.draw = t => {
  // 镜头：缓慢推近；对比时抬高一点、看气球
  const push = eio(ramp(t, 0, TL.duration));
  const end = eio(ramp(t, TL.compare - 1, TL.compare + 2));
  camera.position.set(lerp(0.0, 0.02, push), lerp(0.15, 0.16, push) + 0.02 * end, lerp(0.62, 0.57, push));
  camera.lookAt(0, lerp(0.085, 0.095, push) + 0.025 * end, 0);
  camera.updateMatrixWorld();
  rigs.forEach(r => update(r, t));
  renderer.render(scene, camera);
  ctx.drawImage(renderer.domElement, 0, 0);
  // 文字层
  const aIn = sm(ramp(t, 0.3, 1.1));
  const [cx, cy] = project(new THREE.Vector3(-0.068, -0.012, 0.03));
  const [bx, by] = project(new THREE.Vector3(0.068, -0.012, 0.03));
  chip(cx, Math.min(cy + 70, H - 120), '碳酸钠', 'Na₂CO₃ 3 g', '#2f6fd6', aIn);
  chip(bx, Math.min(by + 70, H - 120), '碳酸氢钠', 'NaHCO₃ 3 g', '#e2552d', aIn);
  const [lx, ly] = project(new THREE.Vector3(0, 0.03, 0.03));
  text('各加 20 mL 稀盐酸', lx, ly, { size: 28, weight: 600, color: '#2b3a46', shadow: 0, alpha: aIn * (1 - sm(ramp(t, T0 + 1, T0 + 2))) });
  text('碳酸钠、碳酸氢钠分别与稀盐酸反应', 80, 70, { size: 34, weight: 600, align: 'left', alpha: aIn, color: '#1f2d38', shadow: 0 });
  // 计时器
  if (t > T0) {
    const s = t - T0, a = sm(ramp(t, T0, T0 + 0.4));
    ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = 'rgba(14,20,26,0.6)'; ctx.beginPath(); ctx.roundRect(W - 400, 36, 330, 70, 14); ctx.fill(); ctx.restore();
    text(`反应开始后  ${s.toFixed(1)} 秒`, W - 235, 72, { size: 32, weight: 600, alpha: a, shadow: 0, color: '#ffffff' });
  }
  // 对比时标出更大的那只
  const ac = sm(ramp(t, TL.compare + 0.6, TL.compare + 1.4));
  if (ac > 0) {
    const sB = Math.cbrt(vol('b', t) / 4.44);
    const [px, py] = project(new THREE.Vector3(0.068 + sB * 0.95, Y_TOP + 0.003 + sB * 1.1, 0));
    ctx.save(); ctx.globalAlpha = ac; ctx.strokeStyle = '#b8431f'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(px + 20, py); ctx.lineTo(px + 110, py - 50); ctx.stroke(); ctx.restore();
    text('膨胀更快、更大', px + 120, py - 62, { size: 36, weight: 700, color: '#b8431f', align: 'left', alpha: ac, shadow: 0 });
  }
  text('模拟动画', W - 70, H - 46, { size: 24, weight: 500, color: '#4a5a66', align: 'right', alpha: 0.85, shadow: 0 });
};
