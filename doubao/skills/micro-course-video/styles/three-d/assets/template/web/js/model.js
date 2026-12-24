// 天坛祈年殿 参数化三维模型（单位：米，Y 轴向上）
// 尺寸依据：北京市公园管理中心 / 故宫博物院公开数据
//   殿高 31.6 m，三层台基 5.2 m，通高 36.8 m
//   台基上层径 68.2 / 中层 79.3 / 下层 90.3
//   龙井柱 4 根，高 19.2 m，径 1.2 m；金柱 12 根；檐柱 12 根；童柱 8 根
//   三重檐圆攒尖，蓝琉璃瓦，无垂脊，金宝顶
import * as THREE from 'three';
import * as Tx from './textures.js';

export const DIM = {
  platformTops: [1.733, 3.466, 5.2],      // 一层/二层/三层台面标高
  platformR: [45.15, 39.65, 34.10],       // 下层/中层/上层半径
  wallR: 12.00,
  wallZ0: 5.20, wallZ1: 11.20,
  friezes: [
    { z: 11.20, h: 0.75, r: 12.02, br: 12.00 },   // 额枋
    { z: 14.95, h: 0.75, r: 11.90, br: 11.88 },
    { z: 18.55, h: 0.80, r: 9.96, br: 9.94 },
  ],
  eave1: { z: 12.80, R: 16.40, topR: 12.15, topZ: 14.95 },
  eave2: { z: 16.55, R: 13.35, topR: 9.30, topZ: 18.55 },
  eave3: { z: 20.25, R: 10.30, topR: 1.90, topZ: 26.80 },
  finialZ: 26.80,
  finialTop: 31.6,
  cols: {
    longjing: { n: 4, r: 1.95, z0: 5.2, z1: 19.2, d: 1.20 },
    jin: { n: 12, r: 8.20, z0: 5.2, z1: 15.50, d: 0.95 },
    yan: { n: 12, r: 12.00, z0: 5.2, z1: 12.35, d: 0.82 },
    tong: { n: 8, r: 3.20, z0: 19.2, z1: 22.4, d: 0.52 },
  },
};

function latheGeo(points, seg = 144) {
  return new THREE.LatheGeometry(points, seg);
}

// 檐口带微小反宇的圆锥面（凹曲线：近檐平缓、近顶陡）
function ringPoints(Re, ze, Rt, zt, n = 40) {
  const p = [];
  p.push(new THREE.Vector2(Re + 0.50, ze + 0.05));
  p.push(new THREE.Vector2(Re + 0.18, ze - 0.02));
  for (let i = 0; i <= n; i++) {
    const u = i / n;
    const r = Re + (Rt - Re) * u;
    const z = ze + (zt - ze) * Math.pow(u, 1.22);
    p.push(new THREE.Vector2(Math.max(0.04, r), z));
  }
  return p;
}

export function createTemple() {
  const root = new THREE.Group();

  // ---------------- 材质 ----------------
  const marbleTex = Tx.marbleTexture();
  const matMarble = new THREE.MeshStandardMaterial({ map: marbleTex, color: 0xf8f7f2, roughness: 0.8, metalness: 0.02 });
  const matMarbleDark = new THREE.MeshStandardMaterial({ map: marbleTex, color: 0xdcd8cc, roughness: 0.82, metalness: 0.02 });
  const matFloor = new THREE.MeshStandardMaterial({ map: Tx.floorTexture(), color: 0xc9c0ae, roughness: 0.78, metalness: 0.02 });
  const matTile = new THREE.MeshStandardMaterial({
    map: Tx.tileTexture(), roughness: 0.82, metalness: 0.0, envMapIntensity: 0.18,
  });
  const matTileInner = new THREE.MeshStandardMaterial({ color: 0x1b304a, roughness: 0.9, metalness: 0.04, side: THREE.BackSide });
  const matRim = new THREE.MeshStandardMaterial({ map: Tx.eaveRimTexture(), roughness: 0.85, metalness: 0.0, color: 0x8ba6bd, envMapIntensity: 0.2 });
  const matGold = new THREE.MeshPhysicalMaterial({ color: 0xefc767, metalness: 0.95, roughness: 0.28, clearcoat: 0.9, clearcoatRoughness: 0.18 });
  const matGoldDark = new THREE.MeshStandardMaterial({ color: 0xc9a24a, metalness: 0.85, roughness: 0.4 });
  const matRed = new THREE.MeshStandardMaterial({ map: Tx.redLacquerTexture(), roughness: 0.42, metalness: 0.05 });
  const matRedDeep = new THREE.MeshStandardMaterial({ color: 0x7a231a, roughness: 0.45, metalness: 0.05 });
  const doorTex = Tx.doorTexture();
  doorTex.repeat.set(72, 1);
  const matDoor = new THREE.MeshPhysicalMaterial({ map: doorTex, roughness: 0.38, metalness: 0.04, clearcoat: 0.35, clearcoatRoughness: 0.35 });
  const dragonTex = Tx.dragonColumnTexture();
  dragonTex.repeat.set(2.4, 1.0);
  const matLongjing = new THREE.MeshPhysicalMaterial({ map: dragonTex, roughness: 0.34, metalness: 0.32, clearcoat: 0.5 });
  const matBracket = new THREE.MeshStandardMaterial({ color: 0x1b463e, roughness: 0.62, metalness: 0.1 });
  const matBracketGold = new THREE.MeshStandardMaterial({ color: 0xb08b3a, roughness: 0.45, metalness: 0.6 });
  const matDark = new THREE.MeshStandardMaterial({ color: 0x1a1512, roughness: 0.9 });

  // ---------------- 模块 1：三层台基 ----------------
  const gPlatform = new THREE.Group();
  gPlatform.name = 'platform';
  const STAIR_ANGLES = [0, Math.PI / 2, Math.PI, -Math.PI / 2];
  const stairHalfAngle = 0.155; // 踏道开口半角（弧度）

  const nearStair = (a) => STAIR_ANGLES.some((sa) => {
    const d = Math.abs((((a - sa) % (Math.PI * 2)) + Math.PI * 2) % (Math.PI * 2));
    const dd = d > Math.PI ? Math.PI * 2 - d : d;
    return dd < stairHalfAngle;
  });

  for (let li = 0; li < 3; li++) {
    const r = DIM.platformR[li];
    const zTop = DIM.platformTops[li];
    const h = li === 0 ? 1.733 : zTop - DIM.platformTops[li - 1];
    const zBase = zTop - h;

    const body = new THREE.Mesh(new THREE.CylinderGeometry(r, r + 0.26, h, 128, 1), matMarble);
    body.position.y = zBase + h / 2;
    body.castShadow = true; body.receiveShadow = true;
    gPlatform.add(body);

    // 须弥座线脚
    const lip = new THREE.Mesh(new THREE.CylinderGeometry(r + 0.05, r + 0.05, 0.14, 128), matMarbleDark);
    lip.position.y = zBase + 0.22; gPlatform.add(lip);
    const lip2 = new THREE.Mesh(new THREE.CylinderGeometry(r + 0.13, r + 0.13, 0.12, 128), matMarbleDark);
    lip2.position.y = zTop - 0.09; gPlatform.add(lip2);

    // 台面
    const disc = new THREE.Mesh(new THREE.CircleGeometry(r - 0.5, 128), li === 2 ? matFloor : matFloor);
    disc.rotation.x = -Math.PI / 2;
    disc.position.y = zTop + 0.004;
    disc.receiveShadow = true;
    gPlatform.add(disc);

    // 栏板与望柱
    const rEdge = r - 0.40;
    const circ = 2 * Math.PI * rEdge;
    const nPost = Math.round(circ / 1.70);
    const posts = new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 1, 1, 10), matMarble, nPost);
    const heads = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), matMarble, nPost);
    const panels = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), matMarble, nPost);
    posts.castShadow = heads.castShadow = panels.castShadow = true;
    panels.receiveShadow = true;

    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
    let iP = 0, iH = 0, iPan = 0;
    for (let k = 0; k < nPost; k++) {
      const a = (k / nPost) * Math.PI * 2;
      if (nearStair(a)) continue;
      const px = Math.cos(a) * rEdge, pz = Math.sin(a) * rEdge;
      q.setFromEuler(new THREE.Euler(0, -a, 0));
      p.set(px, zTop + 0.56, pz); s.set(0.26, 1.12, 0.26);
      m4.compose(p, q, s); posts.setMatrixAt(iP++, m4);
      p.set(px, zTop + 1.18, pz); s.set(0.30, 0.20, 0.30);
      m4.compose(p, q, s); heads.setMatrixAt(iH++, m4);

      const a2 = a + Math.PI / nPost;
      if (nearStair(a2)) continue;
      p.set(Math.cos(a2) * (rEdge + 0.05), zTop + 0.46, Math.sin(a2) * (rEdge + 0.05));
      s.set(0.20, 0.84, circ / nPost * 1.0);
      q.setFromEuler(new THREE.Euler(0, -a2, 0));
      m4.compose(p, q, s); panels.setMatrixAt(iPan++, m4);
    }
    posts.count = iP; heads.count = iH; panels.count = iPan;
    gPlatform.add(posts, heads, panels);

    // 螭首
    const nSpout = Math.round(circ / 5.2);
    const spout = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), matMarbleDark, nSpout);
    let iS = 0;
    for (let k = 0; k < nSpout; k++) {
      const a = (k / nSpout) * Math.PI * 2 + 0.35;
      if (nearStair(a)) continue;
      p.set(Math.cos(a) * (r + 0.40), zTop - 0.42, Math.sin(a) * (r + 0.40));
      s.set(0.34, 0.30, 0.92);
      q.setFromEuler(new THREE.Euler(0, -a + Math.PI / 2, 0));
      m4.compose(p, q, s); spout.setMatrixAt(iS++, m4);
    }
    spout.count = iS; spout.castShadow = true;
    gPlatform.add(spout);

    // 御路与长踏道统一在平台外统一构建（见下）
  }

  // 三层各自出陛：实体斜基座 + 九级踏步；南向加御路
  const stairSteps = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), matMarble, 4 * 3 * 9);
  const mS = new THREE.Matrix4(), qS = new THREE.Quaternion(), sS = new THREE.Vector3(), pS = new THREE.Vector3();
  let iStep = 0;
  const proj = 3.0, nStepS = 9;
  for (let li = 0; li < 3; li++) {
    const r = DIM.platformR[li];
    const zTop = DIM.platformTops[li];
    const zBase = li === 0 ? 0 : DIM.platformTops[li - 1];
    const h = zTop - zBase;
    const rise = h / nStepS;
    const slope = Math.atan2(h, proj);
    const slopeLen = Math.hypot(h, proj);
    for (const ang of STAIR_ANGLES) {
      // 实体斜基座
      const body = new THREE.Mesh(new THREE.BoxGeometry(9.7, 1.15, slopeLen), matMarbleDark);
      body.position.set(Math.sin(ang) * (r + proj / 2), zBase + h / 2 - 0.28, Math.cos(ang) * (r + proj / 2));
      body.rotation.set(-slope, ang, 0, 'YXZ');
      body.castShadow = true; body.receiveShadow = true;
      gPlatform.add(body);
      // 踏步
      for (let k = 0; k < nStepS; k++) {
        const rr = r + proj - (proj / nStepS) * (k + 0.5);
        const zz = zBase + rise * (k + 0.5);
        pS.set(Math.sin(ang) * rr, zz, Math.cos(ang) * rr);
        sS.set(9.5, rise + 0.02, proj / nStepS + 0.02);
        qS.setFromEuler(new THREE.Euler(0, ang, 0));
        mS.compose(pS, qS, sS);
        stairSteps.setMatrixAt(iStep++, mS);
      }
      // 南向御路
      if (ang === 0) {
        const rd = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.30, slopeLen), matMarble);
        rd.position.set(0, zBase + h / 2 + 0.08, r + proj / 2);
        rd.rotation.x = -slope;
        rd.castShadow = true;
        gPlatform.add(rd);
      }
    }
  }
  stairSteps.count = iStep;
  stairSteps.castShadow = true; stairSteps.receiveShadow = true;
  gPlatform.add(stairSteps);

  root.add(gPlatform);

  // ---------------- 模块 2：柱网 ----------------
  const gColumns = new THREE.Group();
  gColumns.name = 'columns';

  function addColumns(spec, mat, phase = 0, tag = '') {
    const n = spec.n, rad = spec.r, z0 = spec.z0, z1 = spec.z1, d = spec.d;
    const h = z1 - z0;
    const im = new THREE.InstancedMesh(new THREE.CylinderGeometry(d / 2 * 0.86, d / 2, h, 18, 1), mat.clone(), n);
    const bim = new THREE.InstancedMesh(new THREE.CylinderGeometry(d * 0.70, d * 0.76, 0.26, 16), matMarble, n);
    const m = new THREE.Matrix4();
    for (let k = 0; k < n; k++) {
      const a = phase + (k / n) * Math.PI * 2;
      m.makeTranslation(Math.cos(a) * rad, z0 + h / 2, Math.sin(a) * rad);
      im.setMatrixAt(k, m);
      m.makeTranslation(Math.cos(a) * rad, z0 + 0.13, Math.sin(a) * rad);
      bim.setMatrixAt(k, m);
    }
    im.castShadow = true; im.receiveShadow = true; bim.castShadow = true;
    im.userData.tag = tag;
    gColumns.add(im, bim);
  }
  addColumns(DIM.cols.longjing, matLongjing, Math.PI / 4, 'longjing');
  addColumns(DIM.cols.jin, matRed, 0, 'jin');
  addColumns(DIM.cols.yan, matRed, 0, 'yan');
  addColumns(DIM.cols.tong, matRedDeep, Math.PI / 8, 'tong');

  // 雷公柱（悬于宝顶之下，不落地）
  const thunder = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.34, 4.4, 16), matRedDeep);
  thunder.position.y = 24.4;
  thunder.castShadow = true;
  gColumns.add(thunder);

  // 藻井：逐层收进的圆形藻井（自下而上六重，中央为金饰圆心）
  const gCaisson = new THREE.Group();
  gCaisson.name = 'caisson';
  const cMat = new THREE.MeshStandardMaterial({ map: Tx.caissonTexture(), roughness: 0.62, metalness: 0.12, emissive: 0x24405f, emissiveIntensity: 0.55, emissiveMap: Tx.caissonTexture() });
  const tMat = new THREE.MeshStandardMaterial({ color: 0x1b4568, roughness: 0.7, emissive: 0x16304a, emissiveIntensity: 0.5 });
  let cy = 19.55;
  for (let k = 0; k < 5; k++) {
    const rOut = 8.4 - k * 1.32, rIn = 8.4 - (k + 1) * 1.32;
    // 井口环面（朝天）
    const ring = new THREE.Mesh(new THREE.RingGeometry(rIn, rOut, 64, 1), cMat);
    ring.rotation.x = Math.PI / 2;
    ring.position.y = cy;
    gCaisson.add(ring);
    // 竖壁
    const wall = new THREE.Mesh(new THREE.CylinderGeometry(rIn, rIn, 0.55, 64, 1, true), tMat);
    wall.position.y = cy + 0.28;
    wall.material.side = THREE.BackSide;
    gCaisson.add(wall);
    // 金线
    const line = new THREE.Mesh(new THREE.TorusGeometry(rIn, 0.075, 6, 64), matGoldDark);
    line.rotation.x = Math.PI / 2;
    line.position.y = cy + 0.56;
    gCaisson.add(line);
    cy += 0.56;
  }
  const cCenter = new THREE.Mesh(new THREE.CircleGeometry(1.9, 48), new THREE.MeshStandardMaterial({ map: Tx.caissonTexture(), color: 0xffe9b8, roughness: 0.5, metalness: 0.35 }));
  cCenter.rotation.x = Math.PI / 2;
  cCenter.position.y = cy;
  gCaisson.add(cCenter);
  const cBall = new THREE.Mesh(new THREE.SphereGeometry(0.5, 24, 16), matGold);
  cBall.position.y = cy - 0.5;
  gCaisson.add(cBall);
  gColumns.add(gCaisson);

  root.add(gColumns);

  // ---------------- 模块 3：梁枋与斗拱 ----------------
  const gFrames = new THREE.Group();
  gFrames.name = 'frames';

  function caihuaRing(rad, y0, h, rep) {
    const t = Tx.caihuaTexture();
    t.repeat.set(rep, 1);
    const mat = new THREE.MeshStandardMaterial({ map: t, roughness: 0.48, metalness: 0.1 });
    const mesh = new THREE.Mesh(new THREE.CylinderGeometry(rad, rad, h, 128, 1, true), mat);
    mesh.position.y = y0 + h / 2;
    mesh.castShadow = true;
    return mesh;
  }
  gFrames.add(caihuaRing(12.02, 11.20, 0.75, 12));
  gFrames.add(caihuaRing(11.90, 14.95, 0.75, 12));
  gFrames.add(caihuaRing(9.96, 18.55, 0.80, 8));

  for (const f of DIM.friezes) {
    const pl = new THREE.Mesh(new THREE.CylinderGeometry(f.r + 0.07, f.r + 0.07, 0.16, 96), matDark);
    pl.position.y = f.z + f.h + 0.08;
    gFrames.add(pl);
  }

  // 斗拱：三层，第一层沿出檐方向做三级叠出
  function bracketRing(rad, y, armOut, n) {
    const armT = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), matBracket, n);
    const armR = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), matBracket, n);
    const block = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), matBracket, n);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
    for (let k = 0; k < n; k++) {
      const a = (k / n) * Math.PI * 2;
      q.setFromEuler(new THREE.Euler(0, -a, 0));
      p.set(Math.cos(a) * rad, y + 0.14, Math.sin(a) * rad); s.set(0.44, 0.28, 0.44);
      m.compose(p, q, s); block.setMatrixAt(k, m);
      p.set(Math.cos(a) * rad, y + 0.44, Math.sin(a) * rad); s.set(0.86, 0.20, 0.30);
      q.setFromEuler(new THREE.Euler(0, -a + Math.PI / 2, 0));
      m.compose(p, q, s); armT.setMatrixAt(k, m);
      p.set(Math.cos(a) * (rad + armOut * 0.42), y + 0.70, Math.sin(a) * (rad + armOut * 0.42));
      s.set(armOut, 0.20, 0.24);
      q.setFromEuler(new THREE.Euler(0, -a, 0));
      m.compose(p, q, s); armR.setMatrixAt(k, m);
    }
    armT.castShadow = armR.castShadow = block.castShadow = true;
    gFrames.add(armT, armR, block);
  }
  bracketRing(12.00, 11.95, 2.2, Math.round(2 * Math.PI * 12 / 2.2));
  // 下层檐用三级叠斗承托深出檐
  bracketRing(12.90, 12.12, 1.9, Math.round(2 * Math.PI * 12.9 / 2.6));
  bracketRing(13.90, 12.28, 1.5, Math.round(2 * Math.PI * 13.9 / 3.0));
  bracketRing(11.88, 15.70, 1.8, Math.round(2 * Math.PI * 11.88 / 2.2));
  bracketRing(9.94, 19.35, 1.5, Math.round(2 * Math.PI * 9.94 / 2.0));
  root.add(gFrames);

  // ---------------- 模块 4：槅扇与匾额 ----------------
  const gWall = new THREE.Group();
  gWall.name = 'wall';
  const wallH = DIM.wallZ1 - DIM.wallZ0;
  const wall = new THREE.Mesh(new THREE.CylinderGeometry(DIM.wallR, DIM.wallR, wallH, 144, 1, true), matDoor);
  wall.position.y = DIM.wallZ0 + wallH / 2;
  wall.castShadow = true; wall.receiveShadow = true;
  gWall.add(wall);

  // 内壁（避免从缝里看穿）
  const wallIn = new THREE.Mesh(new THREE.CylinderGeometry(DIM.wallR - 0.06, DIM.wallR - 0.06, wallH, 96, 1, true), new THREE.MeshStandardMaterial({ color: 0x5d1a13, roughness: 0.7, side: THREE.BackSide }));
  wallIn.position.y = DIM.wallZ0 + wallH / 2;
  gWall.add(wallIn);

  // 12 根门框
  const mull = new THREE.InstancedMesh(new THREE.BoxGeometry(0.24, wallH, 0.30), matRedDeep, 12);
  const mm = new THREE.Matrix4();
  for (let k = 0; k < 12; k++) {
    const a = (k / 12) * Math.PI * 2;
    mm.makeTranslation(Math.cos(a) * (DIM.wallR + 0.02), DIM.wallZ0 + wallH / 2, Math.sin(a) * (DIM.wallR + 0.02));
    mull.setMatrixAt(k, mm);
  }
  mull.castShadow = true;
  gWall.add(mull);

  // 上下槛
  for (const [y, hh] of [[DIM.wallZ0 + 0.12, 0.24], [DIM.wallZ1 - 0.12, 0.26]]) {
    const ring = new THREE.Mesh(new THREE.CylinderGeometry(DIM.wallR + 0.05, DIM.wallR + 0.05, hh, 144, 1, true), matRedDeep);
    ring.position.y = y;
    gWall.add(ring);
  }

  // 九龙匾
  const plaqueFront = new THREE.MeshStandardMaterial({ map: Tx.plaqueTexture('祈年殿'), roughness: 0.45, metalness: 0.18, emissive: 0x2a4a72, emissiveIntensity: 0.55, emissiveMap: Tx.plaqueTexture('祈年殿') });
  const plaque = new THREE.Mesh(new THREE.BoxGeometry(3.2, 1.5, 0.16), [matGoldDark, matGoldDark, matGoldDark, matGoldDark, plaqueFront, matGoldDark]);
  plaque.position.set(0, 19.30, 10.18);
  plaque.castShadow = true;
  gWall.add(plaque);
  root.add(gWall);

  // ---------------- 模块 5：三重檐 ----------------
  const gRoof = new THREE.Group();
  gRoof.name = 'roof';

  function makeEave(tier, name) {
    const grp = new THREE.Group();
    grp.name = name;
    const pts = ringPoints(tier.R, tier.z, tier.topR, tier.topZ);
    const outer = new THREE.Mesh(latheGeo(pts, 144), matTile);
    outer.castShadow = true; outer.receiveShadow = true;
    grp.add(outer);

    const innerPts = pts.map((p2) => new THREE.Vector2(Math.max(0.05, p2.x - 0.45), p2.y - 0.28));
    grp.add(new THREE.Mesh(latheGeo(innerPts, 144), matTileInner));

    // 檐口（瓦当滴水带，形成檐口厚度）
    const rim = new THREE.Mesh(new THREE.CylinderGeometry(tier.R + 0.50, tier.R + 0.56, 0.17, 144, 1, true), matRim);
    rim.position.y = tier.z - 0.06;
    rim.castShadow = true;
    grp.add(rim);
    // 檐下滴水线
    const drip = new THREE.Mesh(new THREE.TorusGeometry(tier.R + 0.53, 0.05, 6, 144), matRim);
    drip.rotation.x = Math.PI / 2;
    drip.position.y = tier.z - 0.15;
    grp.add(drip);
    return grp;
  }
  const r1 = makeEave(DIM.eave1, 'roof1');
  const r2 = makeEave(DIM.eave2, 'roof2');
  const r3 = makeEave(DIM.eave3, 'roof3');
  gRoof.add(r1, r2, r3);

  // 宝顶
  const gFinial = new THREE.Group();
  gFinial.name = 'finial';
  const fy = DIM.finialZ;
  const fBase = new THREE.Mesh(new THREE.CylinderGeometry(2.10, 2.30, 0.50, 32), matGoldDark);
  fBase.position.y = fy + 0.25; gFinial.add(fBase);
  const fLotus = new THREE.Mesh(new THREE.CylinderGeometry(1.80, 2.12, 0.52, 32), matGold);
  fLotus.position.y = fy + 0.76; gFinial.add(fLotus);
  for (let i = 0; i < 20; i++) {
    const a = i / 20 * Math.PI * 2;
    const petal = new THREE.Mesh(new THREE.SphereGeometry(0.24, 8, 6), matGoldDark);
    petal.scale.set(0.55, 0.45, 1.15);
    petal.position.set(Math.cos(a) * 1.86, fy + 0.92, Math.sin(a) * 1.86);
    petal.rotation.y = -a;
    gFinial.add(petal);
  }
  const fNeck = new THREE.Mesh(new THREE.CylinderGeometry(0.72, 0.95, 0.55, 24), matGold);
  fNeck.position.y = fy + 1.30; gFinial.add(fNeck);
  const ball = new THREE.Mesh(new THREE.SphereGeometry(1.26, 40, 28), matGold);
  ball.position.y = fy + 2.55; ball.castShadow = true; gFinial.add(ball);
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.30, 0.58, 0.62, 24), matGold);
  cap.position.y = fy + 3.48; gFinial.add(cap);
  const tip = new THREE.Mesh(new THREE.ConeGeometry(0.24, 0.70, 20), matGold);
  tip.position.y = fy + 4.24; gFinial.add(tip);
  gRoof.add(gFinial);

  root.add(gRoof);

  // ---------------- 地面 ----------------
  const ground = new THREE.Mesh(
    new THREE.CircleGeometry(230, 96),
    new THREE.MeshStandardMaterial({ map: Tx.groundTexture(), color: 0x6d6a65, roughness: 0.92, metalness: 0.02 })
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -0.02;
  ground.receiveShadow = true;
  root.add(ground);

  const shadowTex = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 256;
    const x = c.getContext('2d');
    const g = x.createRadialGradient(128, 128, 8, 128, 128, 126);
    g.addColorStop(0, 'rgba(0,0,0,0.42)');
    g.addColorStop(0.5, 'rgba(0,0,0,0.20)');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    x.fillStyle = g; x.fillRect(0, 0, 256, 256);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  })();
  const contact = new THREE.Mesh(new THREE.PlaneGeometry(160, 160), new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false, opacity: 0.5 }));
  contact.rotation.x = -Math.PI / 2;
  contact.position.y = 0.015;
  root.add(contact);

  // ---------------- 标注锚点 ----------------
  const anchors = {
    platformTop: new THREE.Vector3(12.0, 5.35, 28.0),
    balustrade: new THREE.Vector3(0, 6.30, 33.4),
    stair: new THREE.Vector3(0, 2.5, 41.0),
    longjing: new THREE.Vector3(1.4, 13.0, 1.4),
    jin: new THREE.Vector3(5.8, 9.0, 5.8),
    yan: new THREE.Vector3(8.5, 6.6, 8.5),
    caihua: new THREE.Vector3(8.3, 15.3, 8.3),
    bracket: new THREE.Vector3(8.6, 12.45, 8.6),
    door: new THREE.Vector3(8.5, 8.4, 8.5),
    plaque: new THREE.Vector3(0, 19.30, 10.26),
    eave1: new THREE.Vector3(0, 13.3, 15.4),
    eave2: new THREE.Vector3(0, 17.0, 12.6),
    eave3: new THREE.Vector3(0, 20.8, 9.4),
    tiles: new THREE.Vector3(6.6, 21.6, 6.6),
    finial: new THREE.Vector3(0, 29.6, 0),
    caisson: new THREE.Vector3(3.0, 19.4, 3.0),
  };

  return { root, modules: { platform: gPlatform, columns: gColumns, frames: gFrames, wall: gWall, roof: gRoof, finial: gFinial, roofTiers: [r1, r2, r3] }, anchors };
}
