// 热身徒手操，8 节 × 4×8 拍。示范人是带骨骼的人体模型（Michelle，Mixamo 角色），每帧按动作公式算出手脚目标，骨骼用 IK 摆好。
// 每节：准备 12 拍（换机位、报节名、慢动作示范两遍 + 轨迹箭头 + 要点字）→ 跟做 4×8 拍（报数、拍点）。
// 镜面示范：口令说“左”，示范人做她的右边，也就是画面左边，学生跟着画面同一边做就对。
import * as THREE from 'three';
import { GLTFLoader } from './lib/three/jsm/loaders/GLTFLoader.js';
import { makeRig } from './kits/human3d/rig.js';

const { TL, W, H, ctx, clamp, lerp, sm, ramp, eio, back, rng, FONT } = FILM;
const BEAT = 60 / TL.bpm, SEC = TL.sections;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const LEFT = -1, RIGHT = 1; // 学生的左 = 画面左 = x 负方向（示范人的右手边）

/* ── 渲染器、场馆 ── */
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xeaeff3); scene.fog = new THREE.Fog(0xeaeff3, 10, 24);
const camera = new THREE.PerspectiveCamera(30, W / H, 0.05, 60);
scene.add(new THREE.HemisphereLight(0xffffff, 0xb59a7a, 1.35));
const sun = new THREE.DirectionalLight(0xfff4e6, 2.4); sun.position.set(-2.2, 4.5, 3.2); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -2.2, right: 2.2, top: 2.6, bottom: -0.6, near: 0.5, far: 12 }); sun.shadow.bias = -0.0004; sun.shadow.radius = 4; scene.add(sun);
const fill = new THREE.DirectionalLight(0xdfeaff, 0.7); fill.position.set(3, 2, 2); scene.add(fill);
const rnd = rng(7);
{ // 木地板
  const c = document.createElement('canvas'); c.width = 1024; c.height = 1024; const g = c.getContext('2d');
  for (let i = 0; i < 16; i++) {
    const y = i * 64, k = 196 + rnd() * 22; g.fillStyle = `rgb(${k},${k * 0.78 | 0},${k * 0.53 | 0})`; g.fillRect(0, y, 1024, 64);
    for (let j = 0; j < 36; j++) { g.strokeStyle = `rgba(120,80,40,${0.04 + rnd() * 0.05})`; g.lineWidth = 1 + rnd() * 2; const yy = y + rnd() * 64; g.beginPath(); g.moveTo(0, yy); g.bezierCurveTo(300, yy + rnd() * 6 - 3, 700, yy + rnd() * 6 - 3, 1024, yy); g.stroke(); }
    g.fillStyle = 'rgba(90,60,30,0.35)'; g.fillRect(0, y, 1024, 2); let x = rnd() * 400; while (x < 1024) { g.fillRect(x, y, 2, 64); x += 300 + rnd() * 400; }
  }
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(7, 7); tex.anisotropy = 8;
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.55 }));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  const line = new THREE.Mesh(new THREE.PlaneGeometry(40, 0.06), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.6 })); line.rotation.x = -Math.PI / 2; line.position.set(0, 0.002, -1.2); scene.add(line);
  const wc = document.createElement('canvas'); wc.width = 64; wc.height = 512; const wg = wc.getContext('2d'), gr = wg.createLinearGradient(0, 0, 0, 512);
  gr.addColorStop(0, '#f6f8fa'); gr.addColorStop(1, '#e3e8ee'); wg.fillStyle = gr; wg.fillRect(0, 0, 64, 512);
  wg.fillStyle = '#3d7cc9'; wg.fillRect(0, 418, 64, 22); wg.fillStyle = '#f2a23a'; wg.fillRect(0, 440, 64, 7);
  const wt = new THREE.CanvasTexture(wc); wt.colorSpace = THREE.SRGBColorSpace;
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(40, 8), new THREE.MeshStandardMaterial({ map: wt, roughness: 0.9 })); wall.position.set(0, 4, -6); scene.add(wall);
}
let rig;
FILM.ready(new Promise((res, rej) => new GLTFLoader().load('./assets/avatar.glb', g => {
  scene.add(g.scene);
  g.scene.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; o.material.metalness = 0; o.material.roughness = 0.72; } });
  rig = makeRig(g.scene); res(true);
}, undefined, rej)));

/* ── 姿势的小件 ── */
const ROT = (pitch = 0, roll = 0, yaw = 0) => ({ pitch, roll, yaw });
const qOf = r => new THREE.Quaternion().setFromEuler(new THREE.Euler(r.pitch, r.yaw, r.roll, 'YXZ'));
const FOOT_PITCH = 0.684; // 平放时踝到脚尖根部的方向比水平低 39°（模型里量的）
const footDir = (heading, pitch = FOOT_PITCH) => V(Math.sin(heading) * Math.cos(pitch), -Math.sin(pitch), Math.cos(heading) * Math.cos(pitch));
const flat = heading => ({ dir: footDir(heading), up: V(0, 1, 0) });
const legAt = (sx, x, z = 0, y = 0.115, pole) => ({ ankle: V(sx * x, y, z), pole: pole || V(sx * 0.15, 0, 1), toe: flat(sx * 0.12) });
const armDown = (p, sx) => ({ hand: p.hip.clone().add(V(sx * 0.2, -0.196, 0.015)), pole: V(sx * 0.3, 0, -1), palm: V(-sx, 0, 0), dir: V(sx * 0.05, -1, 0.06) });
const armHips = (p, sx) => ({ hand: p.hip.clone().add(V(sx * 0.165, -0.006, 0.03)), pole: V(sx, 0, -0.35), palm: V(-sx, 0, 0), dir: V(0, -0.35, 1) });
const shoulderOf = (p, sx) => p.hip.clone().add(V(sx * 0.102, 0.249, -0.002).applyQuaternion(qOf(p.chest)));
const hipJoint = (p, sx) => p.hip.clone().add(V(sx * 0.066, -0.088, -0.005).applyQuaternion(qOf(p.pelvis)));
const kneeOf = (p, i) => rig.ik(hipJoint(p, i === 0 ? 1 : -1), p.legs[i].ankle, rig.L.th, rig.L.sh, p.legs[i].pole)[0];
function base({ y = 1.026, x = 0, z = 0, w = 0.1 } = {}) {
  const p = { hip: V(x, y, z), pelvis: ROT(), chest: ROT(), head: ROT(), curl: [0.25, 0.25] };
  p.legs = [legAt(1, w), legAt(-1, w)];
  p.arms = [armDown(p, 1), armDown(p, -1)];
  return p;
}
// 整拍上取关键值、拍与拍之间缓动：动作在报数那一刻到位
const keyed = (b, key) => { const n = Math.floor(b), u = eio(b - n), a = key(n), c = key(n + 1); return Array.isArray(a) ? a.map((v, i) => lerp(v, c[i], u)) : lerp(a, c, u); };
const groove = (b, amt) => -amt * (0.5 - 0.5 * Math.cos(2 * Math.PI * b)); // 每拍膝盖轻轻一沉，拍点上最高
const bump = x => (Math.abs(x) < 0.5 ? Math.cos(Math.PI * x) ** 2 : 0);

/* ── 八节动作：motion(b) 给第 b 拍（0 是“一”）的姿势；demo 是准备段慢放的那一段（首尾姿势相同） ── */
const NOD = [[0.45, 0], [0, 0], [-0.42, 0], [0, 0], [0, 0.4], [0, 0], [0, -0.4], [0, 0]];
const headCirc = x => { const a = x < 4 ? 2 * Math.PI * x / 4 : -2 * Math.PI * (x - 4) / 4; return [0.45 * Math.cos(a), 0.4 * Math.sin(a)]; };
function headVal(b) {
  if (b <= -1) return [0, 0];
  const e = Math.floor(b / 8);
  if (e >= 0 && e % 2 === 1) return headCirc(b - 8 * e);
  return keyed(b, n => (n < 0 ? [0, 0] : Math.floor(n / 8) % 2 === 1 ? headCirc(n % 8) : NOD[n % 8]));
}
const shPhi = b => { if (b < 0) return 0; const x = b % 8; return x < 4 ? Math.PI * x : -Math.PI * (x - 4); };
const kPsi = b => { if (b < 0) return 0; const x = b % 8; return x < 4 ? -Math.PI * x : -4 * Math.PI + Math.PI * (x - 4); };
const anklePose = (sx, th) => { const T = V(sx * 0.19, 0.012, 0.13), beta = 1.02 + 0.16 * Math.sin(th), w = sx * 0.32 * Math.cos(th);
  const u = V(Math.sin(w) * Math.cos(beta), -Math.sin(beta), Math.cos(w) * Math.cos(beta));
  return { ankle: T.clone().sub(u.clone().multiplyScalar(0.164)), pole: V(sx * 0.25, 0, 1), toe: { dir: u, up: V(0, 1, 0) } }; };
const mixLeg = (a, c, u) => ({ ankle: a.ankle.clone().lerp(c.ankle, u), pole: a.pole.clone().lerp(c.pole, u), toe: { dir: a.toe.dir.clone().lerp(c.toe.dir, u), up: a.toe.up.clone().lerp(c.toe.up, u) } });
const kickLift = (b, side) => { let s = 0; for (let n = Math.floor(b) - 1; n <= Math.floor(b) + 1; n++) if (n >= 0 && n < 32 && (n % 2 === 0) === (side === LEFT)) s += bump(b - n); return s; };

const SECTIONS = [
  { cap: ['双手叉腰', '低头、抬头、左歪、右歪；第 2、4 个八拍头绕圈'], cam: 'head', demo: [-1, 1], trail: 1,
    motion: b => { const p = base({ w: 0.16 }); p.hip.y += groove(b, 0.005); p.arms = [armHips(p, 1), armHips(p, -1)]; p.curl = [0.15, 0.15];
      const [pi, ro] = headVal(Math.min(b, 32)); p.head = ROT(pi, ro, 0); return p; },
    track: p => V(0, 1.42, -0.02).add(V(0, 0.19, 0.1).applyQuaternion(qOf(p.head))) },
  { cap: ['双手搭肩', '1–4 拍向前绕，5–8 拍向后绕'], cam: 'shoulder', demo: [0, 2], trail: 2,
    motion: b => { const p = base({ w: 0.16 }); p.hip.y += groove(b, 0.005); const ph = shPhi(Math.min(b, 32)), A = 0.62;
      p.arms = [1, -1].map(sx => { const S = shoulderOf(p, sx), E = S.clone().add(V(sx * Math.sin(A) * 0.242, -Math.cos(A) * 0.242 * Math.cos(ph), Math.cos(A) * 0.242 * Math.sin(ph)));
        const Wt = S.clone().add(V(sx * 0.01, 0.075, 0.06)), Wr = E.clone().add(Wt.clone().sub(E).normalize().multiplyScalar(0.216)), tip = S.clone().add(V(sx * 0.045, 0.075, -0.02));
        return { elbow: E, hand: Wr, pole: E.clone().sub(S).normalize(), palm: S.clone().sub(Wr), dir: tip.sub(Wr) }; });
      p.curl = [0.2, 0.2]; return p; },
    track: p => p.arms[0].elbow || p.arms[0].hand },
  { cap: ['并腿屈膝，双手扶膝', '1–4 拍向左画圈，5–8 拍向右画圈'], cam: 'knee', demo: [0, 2], trail: 2,
    motion: b => { const ps = kPsi(Math.min(b, 32)), kx = 0.055 * Math.sin(ps), kz = 0.035 * Math.cos(ps);
      const p = base({ y: 0.84, x: -0.35 * kx, z: -0.11 - 0.5 * kz, w: 0.06 });
      p.pelvis = ROT(0.32, -2.5 * kx, 0); p.chest = ROT(0.62, -1.5 * kx, 0); p.head = ROT(-0.55, 0, 0);
      p.legs = [1, -1].map(sx => legAt(sx, 0.06, 0, 0.115, V(sx * 0.05 + kx * 9, 0, 1)));
      p.arms = [1, -1].map((sx, i) => ({ hand: kneeOf(p, i).add(V(sx * 0.005, 0.07, 0.05)), pole: V(sx * 0.7, 0.2, -1), palm: V(0, -1, -0.25), dir: V(-sx * 0.15, -0.45, 1) }));
      p.curl = [0.35, 0.35]; return p; },
    track: p => kneeOf(p, 0).add(kneeOf(p, 1)).multiplyScalar(0.5) },
  { cap: ['双手叉腰，脚尖点地', '1–4 拍转左脚踝，5–8 拍转右脚踝'], cam: 'ankle', demo: [0, 1.75], trail: 1.75,
    motion: b => { const bb = clamp(b, 0, 32), x = bb - 8 * Math.min(3, Math.floor(bb / 8));
      const pA = x < 3.5 ? 1 : x < 7.6 ? 1 - eio(ramp(x, 3.5, 3.85)) : eio(ramp(x, 7.65, 8)), pB = x < 3.65 ? 0 : x < 7.5 ? eio(ramp(x, 3.65, 4)) : 1 - eio(ramp(x, 7.5, 7.85));
      const thA = 4 * Math.PI * clamp(x / 3.5), thB = 4 * Math.PI * clamp((x - 4) / 3.5);
      const p = base({ y: 1.015, x: 0.045 * (pA - pB) }); p.head = ROT(0.18, 0, 0);
      p.legs = [mixLeg(legAt(1, 0.09), anklePose(1, thB), pB), mixLeg(legAt(-1, 0.09), anklePose(-1, thA), pA)];
      p.arms = [armHips(p, 1), armHips(p, -1)]; p.curl = [0.15, 0.15]; p.work = pA >= pB ? 1 : 0; return p; },
    track: p => p.legs[p.work ?? 1].ankle },
  { cap: ['侧弓步压腿', '1–4 拍压左边，5–8 拍压右边'], cam: 'full', demo: [0, 2],
    motion: b => { const bb = clamp(b, 0, 32), x = bb - 8 * Math.min(3, Math.floor(bb / 8));
      const s = x < 3.3 ? -1 : x < 3.9 ? lerp(-1, 1, eio(ramp(x, 3.3, 3.9))) : x < 7.3 ? 1 : lerp(1, -1, eio(ramp(x, 7.3, 7.9)));
      const sw = (x > 3.2 && x < 4) || x > 7.2, press = sw ? 0 : 0.035 * (0.5 + 0.5 * Math.cos(2 * Math.PI * x)), d = Math.abs(s);
      const p = base({ y: 0.98 - 0.15 * d - press, x: 0.17 * s, z: -0.04 });
      p.pelvis = ROT(0.12 * d, 0, 0); p.chest = ROT(0.32 * d, -0.12 * s, 0); p.head = ROT(-0.25 * d, 0, 0);
      const wB = [clamp((1 + s) / 2), clamp((1 - s) / 2)]; // 两条腿各自“弯着”的程度：[右(+x), 左(-x)]
      p.legs = [1, -1].map((sx, i) => ({ ankle: V(sx * 0.5, 0.115, 0.03), pole: V(sx * 0.15, 0.25, 1).lerp(V(sx * 0.45, 0.1, 1), wB[i]), toe: flat(sx * 0.45) }));
      const kn = [kneeOf(p, 0), kneeOf(p, 1)], K = kn[0].clone().multiplyScalar(wB[0]).add(kn[1].clone().multiplyScalar(wB[1]));
      p.arms = [1, -1].map(sx => ({ hand: K.clone().add(V(sx * 0.06 - 0.02 * Math.sign(s || 1), 0.08, 0.05)), pole: V(sx, 0, -0.8), palm: V(0, -1, -0.2), dir: V(0, -0.45, 1) }));
      p.curl = [0.35, 0.35]; return p; } },
  { cap: ['开合跳', '单数拍跳开、手举过头；双数拍跳回、手放下'], cam: 'jj', demo: [-1, 1], trail: 1,
    motion: b => { const bb = Math.min(b, 32), o = bb <= -1 ? 0 : keyed(bb, n => (n >= 0 && n < 32 && n % 2 === 0 ? 1 : 0));
      const air = bb > -1 && bb < 32 ? 0.075 * Math.sin(Math.PI * (bb - Math.floor(bb))) : 0;
      const p = base({ y: 1.0 + air, w: 0.1 + 0.27 * o });
      p.legs = [1, -1].map(sx => ({ ankle: V(sx * (0.1 + 0.27 * o), 0.115 + air * 0.85, 0), pole: V(sx * 0.3, 0, 1), toe: flat(sx * (0.12 + 0.25 * o)) }));
      const th = lerp(-1.32, 1.22, eio(o));
      p.arms = [1, -1].map(sx => { const S = shoulderOf(p, sx), d = V(sx * Math.cos(th), Math.sin(th), 0.08).normalize();
        return { hand: S.clone().add(d.clone().multiplyScalar(0.445)), pole: V(sx * 0.4, -0.2, -1), palm: V(-sx * (1 - 0.6 * o), 0, 0.8 * o), dir: d }; });
      p.curl = [0.1, 0.1]; p.head = ROT(-0.05, 0, 0); return p; },
    track: p => p.arms[0].hand },
  { cap: ['后踢腿跳', '原地小跳，脚跟轮流踢向屁股，手臂前后摆'], cam: 'side', demo: [-0.5, 1.5], trail: 2,
    motion: b => { const bb = Math.min(b, 32.5), on = bb > -0.5 && bb < 31.5 ? 1 : 0;
      const p = base({ y: 0.995 + 0.025 * (0.5 + 0.5 * Math.cos(2 * Math.PI * bb)) * on });
      p.chest = ROT(0.1, 0, 0); p.pelvis = ROT(0.05, 0, 0);
      p.legs = [1, -1].map(sx => { const l = kickLift(bb, sx); return { ankle: V(sx * 0.1, 0.115 + 0.68 * l, -0.2 * l), pole: V(sx * 0.05, -0.55 * l, 1),
        toe: { dir: footDir(sx * 0.1).lerp(V(0, 0.3, -1).normalize(), l), up: V(0, 1, 0).lerp(V(0, -1, 0.35).normalize(), l) } }; });
      const sw = Math.cos(Math.PI * bb) * on;
      p.arms = [1, -1].map(sx => { const s = sx === LEFT ? sw : -sw, S = shoulderOf(p, sx);
        return { hand: S.clone().add(V(sx * 0.06, -0.27 + 0.06 * Math.max(0, s), 0.06 + 0.2 * s)), pole: V(sx * 0.25, -0.6, -1), palm: V(-sx, 0, 0), dir: V(0, 0.25, 1) }; });
      p.curl = [0.75, 0.75]; return p; },
    track: p => p.legs[0].ankle },
  { cap: ['胯下击掌', '单数拍抬腿、在大腿下拍手；双数拍放下，左右轮换'], cam: 'clap', demo: [-1, 1],
    motion: b => { const bb = Math.min(b, 32);
      const upL = bb <= -1 ? 0 : keyed(bb, n => (n >= 0 && n < 32 && n % 4 === 0 ? 1 : 0)), upR = bb <= -1 ? 0 : keyed(bb, n => (n >= 0 && n < 32 && n % 4 === 2 ? 1 : 0));
      const u = Math.max(upL, upR), sx = upL >= upR ? LEFT : RIGHT, i = sx === LEFT ? 1 : 0;
      const p = base({ y: 1.02, x: -sx * 0.035 * u });
      p.pelvis = ROT(0.06 * u, 0, 0); p.chest = ROT(0.38 * u, 0, 0); p.head = ROT(-0.15 * u, 0, 0);
      p.legs = [1, -1].map(s2 => { const ui = s2 === LEFT ? upL : upR; return { ankle: V(s2 * 0.1, 0.115 + 0.46 * ui, 0.03 + 0.3 * ui), pole: V(s2 * 0.05, 0.35 * ui, 1), toe: { dir: footDir(s2 * 0.1, lerp(FOOT_PITCH, 1.05, ui)), up: V(0, 1, 0) } }; });
      const hj = hipJoint(p, sx), K = kneeOf(p, i), C = hj.clone().lerp(K, 0.55).add(V(0, -0.13, 0.02)), gap = 0.08 + 0.3 * (1 - eio(u));
      p.arms = [1, -1].map(s2 => { const down = armDown(p, s2); return { hand: down.hand.clone().lerp(C.clone().add(V(s2 * gap / 2, 0, 0)), eio(clamp(u * 1.3))), pole: V(s2, -0.1, -0.4), palm: V(-s2, 0, 0), dir: V(0, -0.6, 1).lerp(V(s2 * 0.05, -1, 0.06), 1 - u) }; });
      p.curl = [0.05, 0.05]; p.clap = C; return p; } },
];
const CAM_OF = ['head', 'shoulder', 'knee', 'ankle', 'full', 'jj', 'side', 'clap'];
const CAMS = { // 注视点、水平角（0 正面，正值转到画面右侧）、距离、高出注视点的比例
  // 全身镜头让脚落在画面约 830 像素处，下面留给字幕和拍点
  full: [0, 0.63, 0, 0.18, 4.35, 0.2], head: [0, 1.32, 0, 0.42, 2.3, 0.06], shoulder: [0.04, 1.22, 0, 1.0, 2.6, 0.08], knee: [0, 0.6, 0.05, 0.6, 3.5, 0.24],
  ankle: [0, 0.66, 0.05, 0.42, 4.4, 0.2], jj: [0, 0.77, 0, 0.12, 5.4, 0.16], side: [0, 0.63, 0, 1.3, 4.4, 0.14], clap: [0, 0.63, 0, 0.6, 4.4, 0.18],
};

/* ── 每个时刻的姿势、镜头 ── */
const restPose = t => { const p = base({ w: 0.09 }); p.hip.y += 0.003 * Math.sin(t * 2.2); return p; };
function mixPose(a, c, u) {
  if (u <= 0) return a; if (u >= 1) return c;
  const L = (x, y) => {
    if (x && x.isVector3) return x.clone().lerp(y, u);
    if (typeof x === 'number') return lerp(x, y, u);
    if (Array.isArray(x)) return x.map((v, i) => L(v, y[i]));
    if (x && typeof x === 'object') { const o = {}; for (const k of Object.keys(x)) if (k !== 'elbow' && k !== 'clap' && k !== 'work' && y[k] !== undefined) o[k] = L(x[k], y[k]); return o; }
    return u < 0.5 ? x : y;
  };
  return L(a, c);
}
const PREP = TL.prepBeats;
function where(t) { let si = -1; for (let i = 0; i < SEC.length; i++) if (t >= SEC[i].prep) si = i; return { si, b: si < 0 ? -99 : (t - SEC[si].start) / BEAT }; }
function poseAt(t) {
  const { si, b } = where(t);
  if (si < 0) return restPose(t);
  const D = SECTIONS[si];
  if (si === SEC.length - 1 && t >= TL.outro) { // 结束：回到立正，抖抖手放松
    const p = mixPose(D.motion(32), restPose(t), eio(ramp(t, TL.outro, TL.outro + 1.2))), sh = 0.018 * Math.sin(t * 28) * sm(ramp(t, TL.outro + 1.3, TL.outro + 1.6)) * (1 - sm(ramp(t, TL.outro + 3, TL.outro + 3.4)));
    p.arms.forEach((a, i) => a.hand.add(V(0, sh * (i ? 1 : -1), 0))); return p;
  }
  if (b < -9) { // 换节：手先往身体外侧绕一点再到位，免得手臂横穿身体
    const u = eio(ramp(b, -PREP, -9.3)), p = mixPose(si > 0 ? SECTIONS[si - 1].motion(32) : restPose(t), D.motion(D.demo[0]), u), k = Math.sin(Math.PI * u);
    p.arms.forEach((a, i) => { const sx = i === 0 ? 1 : -1; a.hand.add(V(sx * 0.13 * k, 0.02 * k, 0.07 * k)); a.pole.add(V(sx * 0.6 * k, 0, 0)); });
    return p;
  }
  if (b < -1) return D.motion(lerp(D.demo[0], D.demo[1], ((b + 9) % 4) / 4));
  return D.motion(b);
}
function camAt(t) {
  const { si, b } = where(t), outro = t >= TL.outro;
  const cur = CAMS[si < 0 || outro ? 'full' : CAM_OF[si]], prev = CAMS[si <= 0 ? 'full' : outro ? CAM_OF[si] : CAM_OF[si - 1]];
  const u = outro ? eio(ramp(t, TL.outro, TL.outro + 1.5)) : si < 0 ? 1 : eio(ramp(b, -PREP, -PREP + 2.2));
  const k = prev.map((v, i) => lerp(v, cur[i], u)), tg = V(k[0], k[1], k[2]);
  camera.position.set(tg.x + Math.sin(k[3]) * k[4], tg.y + k[4] * k[5], tg.z + Math.cos(k[3]) * k[4]);
  camera.lookAt(tg); camera.updateMatrixWorld();
}
const toScreen = v => { const q = v.clone().project(camera); return { x: (q.x + 1) / 2 * W, y: (1 - q.y) / 2 * H, z: q.z }; };
// 踝关节那一节加一个脚踝特写小窗（右侧中间），轨迹箭头画在小窗里
const INSET = { x: 1340, y: 330, w: 540, h: 330 }, camIn = new THREE.PerspectiveCamera(30, INSET.w / INSET.h, 0.05, 20);
function insetCam() { camIn.position.set(0.22, 0.3, 0.88); camIn.lookAt(0, 0.08, 0.07); camIn.updateMatrixWorld(); } // 两只脚都在框里，换脚时镜头不跳
const toInset = v => { const q = v.clone().project(camIn); return { x: INSET.x + (q.x + 1) / 2 * INSET.w, y: INSET.y + (1 - q.y) / 2 * INSET.h, z: q.z }; };

FILM.draw = t => {
  const pose = poseAt(t); rig.pose(pose); camAt(t);
  renderer.render(scene, camera); ctx.drawImage(renderer.domElement, 0, 0);
  const { si, b } = where(t);
  const inA = si === 3 && t < TL.outro ? sm(ramp(b, -10.5, -9.8)) * (1 - sm(ramp(b, 31.5, 32))) : 0;
  if (inA > 0) {
    insetCam(); const { x, y, w, h } = INSET;
    renderer.setScissorTest(true); renderer.setViewport(x, H - y - h, w, h); renderer.setScissor(x, H - y - h, w, h); renderer.render(scene, camIn);
    renderer.setScissorTest(false); renderer.setViewport(0, 0, W, H);
    ctx.save(); ctx.globalAlpha = inA; ctx.shadowColor = 'rgba(0,0,0,0.35)'; ctx.shadowBlur = 24; ctx.fillStyle = '#fff'; rr(x - 8, y - 8, w + 16, h + 16, 18); ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.save(); rr(x, y, w, h, 12); ctx.clip(); ctx.drawImage(renderer.domElement, x, y, w, h, x, y, w, h); ctx.restore();
    ctx.fillStyle = 'rgba(255,122,20,0.95)'; rr(x + 14, y + 14, 150, 44, 22); ctx.fill(); ctx.fillStyle = '#fff'; ctx.font = `700 26px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('脚踝特写', x + 89, y + 37);
    ctx.restore();
  }
  if (si >= 0 && t < TL.outro) {
    const D = SECTIONS[si];
    // 轨迹箭头：接下来一个动作要走的路（按动作的拍算：绕环画一圈，开合跳画一次举手或放手）。准备段慢放和第一个八拍最清楚，第二个八拍淡出
    const ta = b < -9 ? 0 : b < 8 ? 1 : 1 - ramp(b, 8, 16);
    if (D.track && ta > 0) {
      const demo = b < -1, m = demo ? lerp(D.demo[0], D.demo[1], ((b + 9) % 4) / 4) : b, N = 30, proj = si === 3 ? toInset : toScreen;
      const pts = [...Array(N)].map((_, k) => { let mm = m + k * D.trail / (N - 1); if (demo && mm > D.demo[1]) mm -= D.demo[1] - D.demo[0]; return proj(D.track(D.motion(mm))); });
      if (si === 3) { ctx.save(); rr(INSET.x, INSET.y, INSET.w, INSET.h, 12); ctx.clip(); drawTrail(pts, ta * inA); ctx.restore(); } else drawTrail(pts, ta);
    }
    if (pose.clap) { const ph = b - Math.floor(b), n = ((Math.floor(b) % 4) + 4) % 4; if (b >= 0 && (n === 0 || n === 2) && ph < 0.3) burst(toScreen(pose.clap), ph / 0.3); }
  }
  ui(t, si, b);
};

/* ── 平面图层 ── */
function rr(x, y, w, h, r) { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); }
function drawTrail(pts, a) {
  if (pts.length < 3) return;
  const len = pts.reduce((s, p, i) => (i ? s + Math.hypot(p.x - pts[i - 1].x, p.y - pts[i - 1].y) : 0), 0); if (len < 25) return;
  ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  for (const [col, wd] of [['rgba(255,255,255,0.85)', 15], ['#ff7a14', 8]]) {
    for (let i = 1; i < pts.length; i++) { ctx.globalAlpha = a * (0.12 + 0.88 * i / (pts.length - 1)); ctx.strokeStyle = col; ctx.lineWidth = wd; ctx.beginPath(); ctx.moveTo(pts[i - 1].x, pts[i - 1].y); ctx.lineTo(pts[i].x, pts[i].y); ctx.stroke(); }
  }
  const e = pts[pts.length - 1], d = pts[pts.length - 3], ang = Math.atan2(e.y - d.y, e.x - d.x);
  ctx.globalAlpha = a; ctx.translate(e.x, e.y); ctx.rotate(ang);
  ctx.fillStyle = '#ff7a14'; ctx.strokeStyle = 'rgba(255,255,255,0.9)'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(16, 0); ctx.lineTo(-12, -13); ctx.lineTo(-6, 0); ctx.lineTo(-12, 13); ctx.closePath(); ctx.stroke(); ctx.fill();
  ctx.restore();
}
function burst(p, u) {
  ctx.save(); ctx.globalAlpha = 1 - u; ctx.strokeStyle = '#ffb21e'; ctx.lineWidth = 6; ctx.lineCap = 'round';
  for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4 + 0.2, r0 = 30 + 40 * u, r1 = r0 + 26; ctx.beginPath(); ctx.moveTo(p.x + Math.cos(a) * r0, p.y + Math.sin(a) * r0); ctx.lineTo(p.x + Math.cos(a) * r1, p.y + Math.sin(a) * r1); ctx.stroke(); }
  ctx.restore();
}
const CN = ['一', '二', '三', '四', '五', '六', '七', '八'];
function ui(t, si, b) {
  ctx.save(); ctx.textBaseline = 'middle';
  // 开场：标题和镜面示范说明
  if (t < TL.introEnd + 0.6) {
    const a = sm(ramp(t, 0.2, 0.7)) * (1 - sm(ramp(t, TL.introEnd, TL.introEnd + 0.6)));
    ctx.globalAlpha = a; ctx.fillStyle = 'rgba(25,40,62,0.82)'; rr(W / 2 - 520, 120, 1040, 200, 28); ctx.fill();
    ctx.textAlign = 'center'; ctx.fillStyle = '#fff'; ctx.font = `800 70px ${FONT}`; ctx.fillText('准备活动 · 热身徒手操', W / 2, 192);
    ctx.fillStyle = '#ffd36b'; ctx.font = `600 38px ${FONT}`; ctx.fillText('共 8 节，每节 4 个八拍', W / 2, 270);
    const a2 = a * sm(ramp(t, 2.6, 3.1)); ctx.globalAlpha = a2; ctx.fillStyle = 'rgba(255,122,20,0.95)'; rr(W / 2 - 470, 820, 940, 96, 48); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.font = `700 44px ${FONT}`; ctx.fillText('镜面示范：跟着画面同一边做', W / 2, 870);
    ctx.globalAlpha = 1;
  }
  if (si >= 0 && t < TL.outro) {
    const D = SECTIONS[si], ta = sm(ramp(b, -PREP, -PREP + 0.6));
    // 左上：第几节、节名、八节进度；下面一个“镜面示范”小标签
    ctx.globalAlpha = ta; ctx.fillStyle = 'rgba(25,40,62,0.8)'; rr(40, 36, 560, 132, 22); ctx.fill();
    ctx.textAlign = 'left'; ctx.fillStyle = '#ffd36b'; ctx.font = `700 34px ${FONT}`; ctx.fillText(`第${CN[si]}节`, 72, 74);
    ctx.fillStyle = '#fff'; ctx.font = `800 58px ${FONT}`; ctx.fillText(SEC[si].name, 72, 128);
    for (let k = 0; k < 8; k++) { ctx.fillStyle = k < si ? '#7fb3ea' : k === si ? '#ff7a14' : 'rgba(255,255,255,0.35)'; rr(40 + k * 72, 180, 62, 9, 4); ctx.fill(); }
    ctx.fillStyle = 'rgba(255,122,20,0.92)'; rr(40, 202, 150, 44, 22); ctx.fill(); ctx.fillStyle = '#fff'; ctx.font = `700 26px ${FONT}`; ctx.textAlign = 'center'; ctx.fillText('镜面示范', 115, 225);
    // 右上：准备段“看示范·慢动作”；跟做段“第几个八拍”
    if (b < -1 && b > -9.6) { const a = sm(ramp(b, -9.6, -9)) * (1 - sm(ramp(b, -1.6, -1))); ctx.globalAlpha = a; ctx.fillStyle = 'rgba(255,122,20,0.95)'; rr(W - 380, 40, 340, 84, 42); ctx.fill(); ctx.fillStyle = '#fff'; ctx.font = `800 40px ${FONT}`; ctx.fillText('看示范 · 慢动作', W - 210, 83); }
    if (b >= -0.5) { const e = clamp(Math.floor(b / 8), 0, 3); ctx.globalAlpha = sm(ramp(b, -0.5, 0)); ctx.fillStyle = 'rgba(25,40,62,0.8)'; rr(W - 470, 40, 430, 84, 22); ctx.fill(); ctx.fillStyle = '#fff'; ctx.font = `700 38px ${FONT}`; ctx.fillText(`第 ${e + 1} 个八拍（共 4 个）`, W - 255, 83); }
    // 要点：准备段在底部两行；跟做的第一个八拍缩成一行放在顶部中间（不挡脚）
    const ca = sm(ramp(b, -PREP + 1, -PREP + 1.6)) * (1 - sm(ramp(b, -0.9, -0.4)));
    if (ca > 0) {
      ctx.globalAlpha = ca; ctx.font = `800 52px ${FONT}`; const w1 = ctx.measureText(D.cap[0]).width; ctx.font = `600 36px ${FONT}`; const w2 = ctx.measureText(D.cap[1]).width, bw = Math.max(w1, w2) + 90;
      const y0 = 868; ctx.fillStyle = 'rgba(255,250,240,0.93)'; rr(W / 2 - bw / 2, y0, bw, 136, 26); ctx.fill();
      ctx.fillStyle = '#c4520f'; ctx.font = `800 52px ${FONT}`; ctx.fillText(D.cap[0], W / 2, y0 + 44); ctx.fillStyle = '#3a2a1a'; ctx.font = `600 36px ${FONT}`; ctx.fillText(D.cap[1], W / 2, y0 + 100);
    }
    const cb = sm(ramp(b, -0.6, -0.1)) * (1 - sm(ramp(b, 7.2, 8)));
    if (cb > 0) {
      ctx.globalAlpha = cb; ctx.font = `700 32px ${FONT}`; const bw = ctx.measureText(D.cap[1]).width + 64;
      ctx.fillStyle = 'rgba(255,250,240,0.93)'; rr(W / 2 - bw / 2, 44, bw, 64, 32); ctx.fill(); ctx.fillStyle = '#3a2a1a'; ctx.fillText(D.cap[1], W / 2, 77);
    }
    // 下方：8 个拍点
    if (b >= -0.5 && b < 32) {
      const n = clamp(Math.floor(b + 0.0001), 0, 31) % 8, ph = b - Math.floor(b);
      ctx.globalAlpha = sm(ramp(b, -0.5, 0)) * (1 - sm(ramp(b, 31.6, 32)));
      for (let k = 0; k < 8; k++) {
        const x = W / 2 + (k - 3.5) * 92, y = 1012, on = k === n && b >= 0, r = on ? 38 + 7 * (1 - eio(clamp(ph * 3))) : 28;
        ctx.fillStyle = on ? '#e8402e' : k < n && b >= 0 ? 'rgba(25,40,62,0.75)' : 'rgba(25,40,62,0.45)'; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#fff'; ctx.font = `800 ${on ? 44 : 32}px ${FONT}`; ctx.fillText(String(k + 1), x, y + 2);
      }
    }
  }
  if (t >= TL.outro) {
    const a = sm(ramp(t, TL.outro + 0.4, TL.outro + 1.0)); ctx.globalAlpha = a; ctx.fillStyle = 'rgba(25,40,62,0.82)'; rr(W / 2 - 360, 140, 720, 150, 28); ctx.fill();
    ctx.textAlign = 'center'; ctx.fillStyle = '#fff'; ctx.font = `800 64px ${FONT}`; ctx.fillText('热身结束 · 放松一下', W / 2, 215);
  }
  ctx.globalAlpha = 1; ctx.textAlign = 'right'; ctx.fillStyle = 'rgba(40,50,60,0.55)'; ctx.font = `500 26px ${FONT}`; ctx.fillText('示意动画', W - 40, H - 30);
  ctx.restore();
  if (t < 0.4) { ctx.fillStyle = `rgba(234,239,243,${1 - t / 0.4})`; ctx.fillRect(0, 0, W, H); }
}
