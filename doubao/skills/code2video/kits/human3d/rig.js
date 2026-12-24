// 人体骨骼驱动：把 Mixamo 骨骼的每块骨头按“主方向 + 副方向”摆好（主方向是骨头指向下一节的方向，副方向管它绕自身的扭转），
// 手脚用两段式 IK 定位。姿势用世界坐标描述（米，人面朝 +z，左手在 +x），每帧从加载时的姿势重新摆。
import * as THREE from 'three';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const tmpQ = new THREE.Quaternion(), tmpM = new THREE.Matrix4(), tmpM2 = new THREE.Matrix4();

// 骨骼名按 Mixamo 的叫法（Hips、Spine、LeftArm……），前缀自动认（mixamorig、mixamorig1 这类），也可以传 { prefix }
export function makeRig(root, { prefix } = {}) {
  root.updateMatrixWorld(true);
  if (prefix == null) { prefix = 'mixamorig'; root.traverse(o => { if (o.isBone && /Hips$/.test(o.name)) prefix = o.name.slice(0, -4); }); }
  const bone = n => root.getObjectByName(prefix + n);
  const all = []; root.traverse(o => { if (o.isBone) all.push(o); });
  const bind = new Map(all.map(b => [b, { q: b.quaternion.clone(), p: b.position.clone() }]));
  const wp = b => b.getWorldPosition(V());
  // 每块骨头的局部主轴（指向下一节）和局部副轴（加载时世界里某个方向在骨头局部的样子）
  function axes(b, child, secWorld) {
    const qw = b.getWorldQuaternion(new THREE.Quaternion()), inv = qw.clone().invert();
    const pL = wp(child).sub(wp(b)).normalize().applyQuaternion(inv);
    let sL = secWorld.clone().normalize().applyQuaternion(inv); sL.sub(pL.clone().multiplyScalar(sL.dot(pL))).normalize();
    b.userData.pL = pL; b.userData.sL = sL;
  }
  const B = {};
  for (const n of ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'HeadTop_End']) B[n] = bone(n);
  for (const s of ['Left', 'Right']) for (const n of ['Shoulder', 'Arm', 'ForeArm', 'Hand', 'HandMiddle1', 'UpLeg', 'Leg', 'Foot', 'ToeBase', 'Toe_End']) B[s + n] = bone(s + n);
  const fwd = V(0, 0, 1), up = V(0, 1, 0), down = V(0, -1, 0);
  axes(B.Hips, B.Spine, fwd); axes(B.Spine, B.Spine1, fwd); axes(B.Spine1, B.Spine2, fwd); axes(B.Spine2, B.Neck, fwd); axes(B.Neck, B.Head, fwd); axes(B.Head, B.HeadTop_End, fwd);
  for (const s of ['Left', 'Right']) {
    axes(B[s + 'Arm'], B[s + 'ForeArm'], fwd);      // 上臂的副轴：屈肘时前臂往哪边去（T 字姿势下是正前方）
    axes(B[s + 'ForeArm'], B[s + 'Hand'], down);    // 前臂、手的副轴：掌心朝向（T 字姿势掌心朝下）
    axes(B[s + 'Hand'], B[s + 'HandMiddle1'], down);
    axes(B[s + 'UpLeg'], B[s + 'Leg'], fwd);        // 大腿、小腿的副轴：膝盖朝向
    axes(B[s + 'Leg'], B[s + 'Foot'], fwd);
    axes(B[s + 'Foot'], B[s + 'ToeBase'], up);      // 脚的副轴：脚背朝向
  }
  const L = {
    hips: wp(B.Hips), hipY: wp(B.Hips).y, shoulder: wp(B.LeftArm), upLeg: wp(B.LeftUpLeg),
    ua: wp(B.LeftArm).distanceTo(wp(B.LeftForeArm)), fa: wp(B.LeftForeArm).distanceTo(wp(B.LeftHand)), hand: wp(B.LeftHand).distanceTo(wp(B.LeftHandMiddle1)),
    th: wp(B.LeftUpLeg).distanceTo(wp(B.LeftLeg)), sh: wp(B.LeftLeg).distanceTo(wp(B.LeftFoot)), ankleY: wp(B.LeftFoot).y,
    footDir: wp(B.LeftToeBase).sub(wp(B.LeftFoot)).normalize(), toeLen: wp(B.LeftFoot).distanceTo(wp(B.LeftToeBase)),
  };
  // 手指：每节绕“加载时世界 z 轴”弯，弯的正负按“指尖往掌心（-y）去”定
  const fingers = [];
  for (const s of ['Left', 'Right']) for (const f of ['Index', 'Middle', 'Ring', 'Pinky', 'Thumb']) for (const k of [1, 2, 3]) {
    const b = bone(`${s}Hand${f}${k}`), tip = bone(`${s}Hand${f}${k + 1}`); if (!b || !tip) continue;
    const inv = b.getWorldQuaternion(new THREE.Quaternion()).invert();
    const axis = (f === 'Thumb' ? V(0, 1, 0.3) : V(0, 0, 1)).normalize().applyQuaternion(inv);
    const y0 = wp(tip).y; b.quaternion.multiply(tmpQ.setFromAxisAngle(axis, 0.3)); b.updateMatrixWorld(true);
    const sign = wp(tip).y < y0 ? 1 : -1; b.quaternion.copy(bind.get(b).q); b.updateMatrixWorld(true);
    fingers.push({ b, axis, sign, side: s, thumb: f === 'Thumb', k });
  }

  function reset() { for (const [b, v] of bind) { b.quaternion.copy(v.q); b.position.copy(v.p); } root.updateMatrixWorld(true); }
  // 把骨头 b 摆成：主轴朝 P、副轴尽量朝 S（世界方向）
  function aim(b, P, S) {
    const p = P.clone().normalize(); let s = S.clone().sub(p.clone().multiplyScalar(S.dot(p)));
    if (s.lengthSq() < 1e-8) { s = Math.abs(p.y) < 0.9 ? V(0, 1, 0) : V(0, 0, 1); s.sub(p.clone().multiplyScalar(s.dot(p))); }
    s.normalize();
    const { pL, sL } = b.userData;
    tmpM.makeBasis(p, s, V().crossVectors(p, s));
    tmpM2.makeBasis(pL, sL, V().crossVectors(pL, sL)).transpose();
    const qW = new THREE.Quaternion().setFromRotationMatrix(tmpM.multiply(tmpM2));
    const pq = b.parent.getWorldQuaternion(new THREE.Quaternion()).invert();
    b.quaternion.copy(pq.multiply(qW)); b.updateMatrixWorld(true);
  }
  // 两段式 IK：根 r、目标 t、段长 a b、弯曲朝 pole → 中间关节
  function ik(r, t, a, bl, pole) {
    const d0 = t.clone().sub(r); const d = THREE.MathUtils.clamp(d0.length(), Math.abs(a - bl) + 1e-3, a + bl - 1e-3);
    const u = d0.normalize(), cosA = (a * a + d * d - bl * bl) / (2 * a * d), sinA = Math.sqrt(Math.max(0, 1 - cosA * cosA));
    const v = pole.clone().sub(u.clone().multiplyScalar(pole.dot(u))); if (v.lengthSq() < 1e-8) v.set(0, 0, 1); v.normalize();
    return [r.clone().add(u.clone().multiplyScalar(a * cosA)).add(v.multiplyScalar(a * sinA)), r.clone().add(u.clone().multiplyScalar(d))];
  }
  const rotFrom = (pitch, roll, yaw) => new THREE.Quaternion().setFromEuler(new THREE.Euler(pitch, yaw, roll, 'YXZ'));
  // 摆姿势。p：{ hip: Vector3, pelvis:{pitch,roll,yaw}, chest:{pitch,roll,yaw}, head:{pitch,roll,yaw},
  //   arms:[{ hand, pole, palm, dir }, …]（0 左 1 右）, legs:[{ ankle, pole, toe:{dir, up} }], curl:[左, 右] }
  function pose(p) {
    reset();
    const hips = B.Hips; hips.position.copy(hips.parent.worldToLocal(p.hip.clone())); hips.updateMatrixWorld(true);
    const qP = rotFrom(p.pelvis.pitch, p.pelvis.roll, p.pelvis.yaw), qC = rotFrom(p.chest.pitch, p.chest.roll, p.chest.yaw);
    aim(hips, up.clone().applyQuaternion(qP), fwd.clone().applyQuaternion(qP));
    [B.Spine, B.Spine1, B.Spine2].forEach((b, i) => { const q = qP.clone().slerp(qC, (i + 1) / 3); aim(b, up.clone().applyQuaternion(q), fwd.clone().applyQuaternion(q)); });
    const qH = qC.clone().multiply(rotFrom(p.head.pitch, p.head.roll, p.head.yaw));
    const qN = qC.clone().slerp(qH, 0.45);
    aim(B.Neck, up.clone().applyQuaternion(qN), fwd.clone().applyQuaternion(qN));
    aim(B.Head, up.clone().applyQuaternion(qH), fwd.clone().applyQuaternion(qH));
    ['Left', 'Right'].forEach((s, k) => {
      const a = p.arms[k], S = wp(B[s + 'Arm']);
      const [E, Wr] = a.elbow ? [a.elbow.clone(), a.hand.clone()] : ik(S, a.hand, L.ua, L.fa, a.pole);
      const ua = E.clone().sub(S), fa = Wr.clone().sub(E);
      let bend = fa.clone().sub(ua.clone().normalize().multiplyScalar(fa.dot(ua.clone().normalize())));
      if (bend.length() < 0.02 * L.fa) bend = a.pole.clone().negate();
      aim(B[s + 'Arm'], ua, bend);
      aim(B[s + 'ForeArm'], fa, a.palm);
      aim(B[s + 'Hand'], a.dir || fa, a.palm);
    });
    ['Left', 'Right'].forEach((s, k) => {
      const g = p.legs[k], Hj = wp(B[s + 'UpLeg']);
      const [K, A] = ik(Hj, g.ankle, L.th, L.sh, g.pole);
      aim(B[s + 'UpLeg'], K.clone().sub(Hj), g.pole);
      aim(B[s + 'Leg'], A.clone().sub(K), g.pole);
      aim(B[s + 'Foot'], g.toe.dir, g.toe.up);
    });
    for (const f of fingers) {
      const c = p.curl[f.side === 'Left' ? 0 : 1] * (f.thumb ? 0.5 : 1) * (f.k === 1 ? 0.8 : 1);
      if (c) { f.b.quaternion.multiply(tmpQ.setFromAxisAngle(f.axis, f.sign * c)); }
    }
    root.updateMatrixWorld(true);
  }
  return { B, L, pose, reset, wp, ik };
}
