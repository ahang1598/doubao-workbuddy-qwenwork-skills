// 人体姿势小件（ES 模块，配 rig.js 用）。尺寸都从人物模型自己量（rig.L），换一个 Mixamo 骨骼的人也能用。
// 姿势是一个对象：{ hip, pelvis, chest, head, arms:[左, 右], legs:[左, 右], curl:[左, 右] }，世界坐标（米），人面朝 +z，左手在 +x。
//   镜面示范时学生的“左”在画面左边，也就是 x 负方向——示范人的右手边（LEFT = -1）。
// 常用：base() 立正；armDown / armHips（叉腰）；legAt；shoulderOf / hipJoint / kneeOf（按骨盆、上身的转动算关节位置，手扶膝盖这类要用）；
//       keyed（整拍上取关键值、拍间缓动：动作在报数那一刻到位）、groove（每拍膝盖轻沉）、bump、mixPose（两个姿势插值，换节时用）。
import * as THREE from 'three';

export const LEFT = -1, RIGHT = 1;
export function makePoses(rig, { lerp, eio }) {
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const L = rig.L, k = L.hipY / 1.026; // 按身高缩放（下面的经验数是在髋高 1.026 米的模型上调的）
  const SH = L.shoulder.clone().sub(L.hips), HJ = L.upLeg.clone().sub(L.hips); // 左肩、左髋关节相对骨盆中心
  const ROT = (pitch = 0, roll = 0, yaw = 0) => ({ pitch, roll, yaw });
  const qOf = r => new THREE.Quaternion().setFromEuler(new THREE.Euler(r.pitch, r.yaw, r.roll, 'YXZ'));
  const FOOT_PITCH = Math.asin(Math.min(0.99, -L.footDir.y)); // 平放时踝到脚尖根部比水平低多少（模型里量的）
  const footDir = (heading, pitch = FOOT_PITCH) => V(Math.sin(heading) * Math.cos(pitch), -Math.sin(pitch), Math.cos(heading) * Math.cos(pitch));
  const flat = heading => ({ dir: footDir(heading), up: V(0, 1, 0) });
  const legAt = (sx, x, z = 0, y = L.ankleY, pole) => ({ ankle: V(sx * x * k, y, z * k), pole: pole || V(sx * 0.15, 0, 1), toe: flat(sx * 0.12) });
  const armDown = (p, sx) => ({ hand: p.hip.clone().add(V(sx * 0.2 * k, -0.196 * k, 0.015 * k)), pole: V(sx * 0.3, 0, -1), palm: V(-sx, 0, 0), dir: V(sx * 0.05, -1, 0.06) });
  const armHips = (p, sx) => ({ hand: p.hip.clone().add(V(sx * 0.165 * k, -0.006 * k, 0.03 * k)), pole: V(sx, 0, -0.35), palm: V(-sx, 0, 0), dir: V(0, -0.35, 1) });
  const shoulderOf = (p, sx) => p.hip.clone().add(V(sx * Math.abs(SH.x), SH.y, SH.z).applyQuaternion(qOf(p.chest)));
  const hipJoint = (p, sx) => p.hip.clone().add(V(sx * Math.abs(HJ.x), HJ.y, HJ.z).applyQuaternion(qOf(p.pelvis)));
  const kneeOf = (p, i) => rig.ik(hipJoint(p, i === 0 ? 1 : -1), p.legs[i].ankle, L.th, L.sh, p.legs[i].pole)[0];
  function base({ y = L.hipY, x = 0, z = 0, w = 0.1 } = {}) {
    const p = { hip: V(x, y, z), pelvis: ROT(), chest: ROT(), head: ROT(), curl: [0.25, 0.25] };
    p.legs = [legAt(1, w), legAt(-1, w)]; p.arms = [armDown(p, 1), armDown(p, -1)];
    return p;
  }
  const keyed = (b, key) => { const n = Math.floor(b), u = eio(b - n), a = key(n), c = key(n + 1); return Array.isArray(a) ? a.map((v, i) => lerp(v, c[i], u)) : lerp(a, c, u); };
  const groove = (b, amt) => -amt * (0.5 - 0.5 * Math.cos(2 * Math.PI * b));
  const bump = x => (Math.abs(x) < 0.5 ? Math.cos(Math.PI * x) ** 2 : 0);
  // 两个姿势插值。显式给定的肘部位置（elbow）和标记字段不插值，交给 IK
  function mixPose(a, c, u, skip = ['elbow', 'clap', 'work']) {
    if (u <= 0) return a; if (u >= 1) return c;
    const Lr = (x, y) => {
      if (x && x.isVector3) return x.clone().lerp(y, u);
      if (typeof x === 'number') return lerp(x, y, u);
      if (Array.isArray(x)) return x.map((q, i) => Lr(q, y[i]));
      if (x && typeof x === 'object') { const o = {}; for (const key of Object.keys(x)) if (!skip.includes(key) && y[key] !== undefined) o[key] = Lr(x[key], y[key]); return o; }
      return u < 0.5 ? x : y;
    };
    return Lr(a, c);
  }
  // 换节过渡：手先往身体外侧绕一点再到位，免得手臂横穿身体
  function transition(a, c, u) {
    const p = mixPose(a, c, u), s = Math.sin(Math.PI * u);
    p.arms.forEach((arm, i) => { const sx = i === 0 ? 1 : -1; arm.hand.add(V(sx * 0.13 * k * s, 0.02 * s, 0.07 * k * s)); arm.pole.add(V(sx * 0.6 * s, 0, 0)); });
    return p;
  }
  return { V, k, ROT, qOf, FOOT_PITCH, footDir, flat, legAt, armDown, armHips, shoulderOf, hipJoint, kneeOf, base, keyed, groove, bump, mixPose, transition };
}
