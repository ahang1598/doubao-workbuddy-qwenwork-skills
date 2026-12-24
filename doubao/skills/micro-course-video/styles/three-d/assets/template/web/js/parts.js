// 古建筑通用构件构造器（three.js）
// 目的：让"须弥座、栏杆、斗拱、举折屋面、正脊与吻"不再靠 Box 拼，避免构件失真。
// 用法：在 model.js 里 buildModel(THREE, scene, ...) 内部调用；本文件不 import 任何模块，THREE 由参数传入。

/** 须弥座/台基层：叠涩 + 束腰内收，替代单一 Cylinder */
export function sumeruRing(THREE, { rTop, rBot, z0, h, seg = 96, mat }) {
  const g = new THREE.Group();
  const prof = [
    { k: 0.00, d: 0.00 },
    { k: 0.18, d: -0.06 },
    { k: 0.55, d: -0.14 },
    { k: 0.86, d: -0.04 },
    { k: 1.00, d: 0.00 }
  ];
  for (let i = 0; i < prof.length - 1; i++) {
    const a = prof[i], b = prof[i + 1];
    const za = z0 + a.k * h, zb = z0 + b.k * h;
    const ra = rBot + (rTop - rBot) * a.k + a.d * (rBot - rTop);
    const rb = rBot + (rTop - rBot) * b.k + b.d * (rBot - rTop);
    const m = new THREE.Mesh(new THREE.CylinderGeometry(rb, ra, zb - za, seg, 1), mat);
    m.position.y = (za + zb) / 2;
    m.castShadow = m.receiveShadow = true;
    g.add(m);
  }
  return g;
}

/** 栏杆：望柱 + 栏板沿圆周分布，半径与所在层台面联动（避免望柱悬浮在台基外） */
export function balustradeRing(THREE, { r, y, count, postH = 1.15, panelH = 0.82, mat }) {
  const g = new THREE.Group();
  const step = (Math.PI * 2) / count;
  const post = new THREE.BoxGeometry(0.24, postH, 0.24);
  for (let i = 0; i < count; i++) {
    const a = step * i;
    const m = new THREE.Mesh(post, mat);
    m.position.set(Math.cos(a) * r, y + postH / 2, Math.sin(a) * r);
    m.rotation.y = -a;
    g.add(m);
    const span = r * step * 0.96;
    const panel = new THREE.Mesh(new THREE.BoxGeometry(span, panelH, 0.16), mat);
    panel.position.set(Math.cos(a + step / 2) * r, y + panelH / 2, Math.sin(a + step / 2) * r);
    panel.rotation.y = -(a + step / 2);
    g.add(panel);
  }
  return g;
}

/** 斗拱：每站"栌斗 + 两层拱臂 + 散斗"，沿檐口圆周排布 */
export function dougongRing(THREE, { r, y, count, s = 1.0, wood, gold }) {
  const g = new THREE.Group();
  const step = (Math.PI * 2) / count;
  for (let i = 0; i < count; i++) {
    const a = step * i;
    const base = new THREE.Mesh(new THREE.BoxGeometry(0.7 * s, 0.55 * s, 0.7 * s), wood);
    base.position.set(Math.cos(a) * r, y, Math.sin(a) * r);
    base.rotation.y = -a;
    g.add(base);
    for (const [dy, len, mat] of [[0.5, 1.5, wood], [0.95, 1.9, gold]]) {
      const arm = new THREE.Mesh(new THREE.BoxGeometry(len * s, 0.26 * s, 0.34 * s), mat);
      arm.position.set(Math.cos(a) * r, y + dy * s, Math.sin(a) * r);
      arm.rotation.y = -a;
      g.add(arm);
    }
    for (const side of [-1, 1]) {
      const b = new THREE.Mesh(new THREE.BoxGeometry(0.32 * s, 0.34 * s, 0.32 * s), wood);
      b.position.set(Math.cos(a) * r + side * Math.cos(a + Math.PI / 2) * 0.6 * s,
        y + 1.15 * s, Math.sin(a) * r + side * Math.sin(a + Math.PI / 2) * 0.6 * s);
      b.rotation.y = -a;
      g.add(b);
    }
  }
  return g;
}

/** 举折曲面屋面（圆攒尖）：半径按 1.6 次幂收敛，上陡下缓；分 7 段拼，双面 */
export function curvedRoof(THREE, { z0, r0, z1, r1, seg = 96, power = 1.6, mat }) {
  const steps = 7;
  const g = new THREE.Group();
  for (let i = 0; i < steps; i++) {
    const t0 = i / steps, t1 = (i + 1) / steps;
    const rr = (t) => r0 + (r1 - r0) * Math.pow(t, power);
    const zz = (t) => z0 + (z1 - z0) * t;
    const band = new THREE.Mesh(
      new THREE.CylinderGeometry(rr(t1), rr(t0), zz(t1) - zz(t0), seg, 1, true),
      mat
    );
    band.material.side = THREE.DoubleSide;
    band.position.y = (zz(t0) + zz(t1)) / 2;
    g.add(band);
  }
  return g;
}

/** 四坡/庑殿屋面：按举折采样矩形圈，面双面，俯视不发黑 */
export function curvedHipRoof(THREE, { hw0, hd0, z0, hw1, hd1, z1, steps = 7, power = 1.6, mat }) {
  const rings = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    rings.push({
      z: z0 + (z1 - z0) * t,
      hw: hw0 + (hw1 - hw0) * Math.pow(t, power),
      hd: hd0 + (hd1 - hd0) * Math.pow(t, power)
    });
  }
  const pos = [], idx = [];
  for (const rg of rings) {
    pos.push(-rg.hw, rg.z, -rg.hd, rg.hw, rg.z, -rg.hd, rg.hw, rg.z, rg.hd, -rg.hw, rg.z, rg.hd);
  }
  for (let i = 0; i < steps; i++) {
    const a = i * 4, b = (i + 1) * 4;
    for (let k = 0; k < 4; k++) {
      const n = (k + 1) % 4;
      idx.push(a + k, a + n, b + n, a + k, b + n, b + k);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  const m = new THREE.Mesh(geo, mat);
  m.material.side = THREE.DoubleSide;
  m.castShadow = m.receiveShadow = true;
  return m;
}

/** 正脊 + 两端正吻：吻用 S 形轮廓挤出做卷尾与吞脊，不再用方块 */
export function ridgeWithChiwen(THREE, { len, z, h = 1.6, w = 1.4, chiwenH = 3.2, mat }) {
  const g = new THREE.Group();
  const ridge = new THREE.Mesh(new THREE.BoxGeometry(len, h, w), mat);
  ridge.position.y = z + h / 2;
  g.add(ridge);

  const shape = new THREE.Shape();
  const hh = chiwenH, ww = chiwenH * 0.55;
  shape.moveTo(0, 0);
  shape.lineTo(ww * 0.9, 0);
  shape.lineTo(ww * 0.75, hh * 0.45);
  shape.bezierCurveTo(ww * 0.7, hh * 0.8, ww * 0.2, hh * 0.95, ww * 0.05, hh * 0.7);
  shape.lineTo(0, hh * 0.6);
  shape.lineTo(0, 0);
  const ext = new THREE.ExtrudeGeometry(shape, { depth: w * 0.8, bevelEnabled: false });
  ext.translate(0, 0, -w * 0.4);
  for (const s of [-1, 1]) {
    const cw = new THREE.Mesh(ext, mat);
    cw.position.set(s * (len / 2), z + h * 0.4, 0);
    cw.rotation.y = s > 0 ? 0 : Math.PI;
    g.add(cw);
  }
  return g;
}
