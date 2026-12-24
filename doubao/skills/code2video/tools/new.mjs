// 新建一个片子目录：
//   node new.mjs <片子目录> --title 片名 --form explain|solve|demo|follow|story|mood|song [--look 风格卡] [--query "用户原话"] [--avatar 人物.glb]
//       默认出统一剧本 film.json（按体裁的骨架）、scene.js（自由画面幕）、facts.md；写法见 references/shots.md
//   node new.mjs <片子目录> --title 片名 --form … --legacy        旧写法：build.mjs + scene.js（已有片子照旧能跑）
//   node new.mjs <片子目录> --example unified-circle|unified-xuanzang|demo-zongzi|demo-balloon|demo-inversion|story-bear|follow-warmup [--avatar 人物.glb]
// 不到 1 秒。
import { mkdirSync, writeFileSync, readFileSync, readdirSync, copyFileSync, existsSync, statSync, cpSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const SKILL = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), SKILL_URL = pathToFileURL(SKILL).href;
const argv = process.argv.slice(2);
// --help 只打印用法，不建目录（11-03 豆包工作里 agent 跑 new.mjs --help，建出了一个叫 --help 的目录）
if (argv.includes('--help') || argv.includes('-h')) {
  const head = []; for (const l of readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n')) { if (!l.startsWith('//')) break; head.push(l.replace(/^\/\/ ?/, '')); }
  console.log(head.join('\n'));
  process.exit(0);
}
const flag = (name, dflt) => { const i = argv.indexOf(name); if (i < 0) return dflt; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const title = flag('--title', ''), form = flag('--form', ''), query = flag('--query', ''), example = flag('--example'), avatar = flag('--avatar'), look = flag('--look', '');
const legacy = argv.includes('--legacy'); if (legacy) argv.splice(argv.indexOf('--legacy'), 1);
const F = argv[0] && path.resolve(argv[0]);
if (!F) { console.error('用法：node new.mjs <片子目录> --title 片名 --form explain|solve|demo|follow|story|mood|song [--look 风格卡]（--help 看全部）'); process.exit(2); }
if (path.basename(argv[0]).startsWith('-')) { console.error(`不认识的参数：${argv[0]}（--help 看用法）`); process.exit(2); }
if (existsSync(F) && readdirSync(F).length) { console.error('目录不是空的：' + F); process.exit(2); }
mkdirSync(path.join(F, 'out'), { recursive: true });
if (avatar) { if (!existsSync(avatar)) { console.error('找不到人物模型：' + avatar); process.exit(2); } mkdirSync(path.join(F, 'assets'), { recursive: true }); copyFileSync(avatar, path.join(F, 'assets/avatar.glb')); }

if (example) {
  const src = path.join(SKILL, 'examples', example);
  if (!existsSync(src)) { console.error('没有这个示例：' + example + '（有：' + readdirSync(path.join(SKILL, 'examples')).join('、') + '）'); process.exit(2); }
  for (const f of readdirSync(src)) { if (f === 'README.md' || f === 'data-from.txt') continue; cpSync(path.join(src, f), path.join(F, f), { recursive: true }); }
  // 统一剧本示例的地图数据不重复存：data-from.txt 第一行是 skill 里的来源目录，第二行是要拷的文件
  const df = path.join(src, 'data-from.txt');
  if (existsSync(df)) { const [from, list] = readFileSync(df, 'utf8').trim().split('\n'); for (const f of list.trim().split(/\s+/)) { const s = path.join(SKILL, from.trim(), f); if (existsSync(s)) cpSync(s, path.join(F, f), { recursive: true }); } }
  const b = path.join(F, 'build.mjs'); if (existsSync(b)) writeFileSync(b, readFileSync(b, 'utf8').replaceAll("'../../engine/", `'${SKILL_URL}/engine/`));
  console.log(`已从示例 ${example} 新建：${F}\n下一步：node ${path.join(SKILL, 'tools/make.mjs')} "${F}" build`);
  process.exit(0);
}

const FORMS = {
  explain: { name: '讲解片', kits: ['cards.js'] },
  demo: { name: '示范片', kits: ['cards.js', 'hands2d.js', 'fold3d.js'] },
  follow: { name: '跟练片', kits: ['cards.js', 'human3d'], three: true },
  story: { name: '故事片', kits: ['cards.js', 'character2d.js'] },
  mood: { name: '情境片', kits: ['cards.js'] },
  song: { name: '歌谣片', kits: ['cards.js'] },
  solve: { name: '讲题片', kits: ['cards.js'] },
};
const fm = FORMS[form];
if (!fm) { console.error('--form 写 explain / solve / demo / follow / story / mood / song'); process.exit(2); }
if (!legacy) {
  // 统一剧本骨架：按体裁排好几幕，句子是占位，照 forms/<体裁>.md 和 references/shots.md 改
  const L = '（一句旁白，≤18 字）';
  const SK = {
    explain: [{ shot: 'card', type: 'question', text: '（开头的问题）', lines: [L] }, { shot: 'card', type: 'title', title: title || '片名', subtitle: '', dur: 3.5 },
      { shot: 'free', id: 'show', lines: [L, L] }, { shot: 'card', type: 'summary', items: ['（要点一）', '（要点二）'], lines: [L] },
      { shot: 'card', type: 'ask', text: '（留给学生的一个问题）', lines: [L] }, { shot: 'card', type: 'end', refs: [], notes: ['画面为示意动画'], dur: 4 }],
    demo: [{ shot: 'card', type: 'question', text: '（先猜一猜会怎样）', lines: [L] }, { shot: 'free', id: 'prep', lines: [L] },
      { shot: 'free', id: 'do', lines: [L, L, L] }, { shot: 'card', type: 'summary', items: ['（看到了什么）', '（说明了什么）'], lines: [L] }, { shot: 'card', type: 'end', refs: [], notes: ['画面为示意动画'], dur: 4 }],
    follow: [{ shot: 'card', type: 'title', title: title || '片名', subtitle: '', dur: 3.5 }, { shot: 'free', id: 'demo', lines: [L, L] },
      { shot: 'free', id: 'follow', lines: [L] }, { shot: 'card', type: 'summary', items: ['（动作要领）'], lines: [L] }],
    story: [{ shot: 'free', id: 'open', lines: [L, { who: '角色甲', zh: '（台词）' }] }, { shot: 'free', id: 'middle', lines: [L, { who: '角色乙', zh: '（台词）' }] },
      { shot: 'free', id: 'end', lines: [L] }, { shot: 'card', type: 'summary', items: ['（故事告诉我们）'], lines: [L] }],
    mood: [{ shot: 'card', type: 'quote', text: '（原文）', source: '（出处）', lines: [L] }, { shot: 'free', id: 'scene1', lines: [L, L] },
      { shot: 'card', type: 'quote', text: '（赏析的一句话）', lines: [L] }],
    song: [{ shot: 'card', type: 'count', from: 3, to: 1, then: title || '片名' }, { shot: 'card', type: 'words', words: ['（这一句', '拆成', '几个词）'], lines: ['（第一句原文）'], sfx: [{ at: 0.3, kind: 'clap' }] },
      { shot: 'free', id: 'key', lines: ['（最要紧的一句）'] }, { shot: 'card', type: 'words', words: ['（下一句）'], lines: ['（第二句原文）'] },
      { shot: 'card', type: 'poem', title: title || '片名', verses: ['（全文一句一行）'], layout: 'h', lines: ['（跟读提示，可不写）'] }],
    solve: [{ shot: 'card', type: 'problem', src: '（出处：教材、年份试卷第几题，没有就删）', stem: '（题干，照原题一字不差）', options: ['（选项，没有就删 options）'],
        hl: [{ w: '（题干里的关键词）', line: 2 }], known: ['（已知）'], ask: '（求）', knownLine: 3, lines: ['（读题第一句）', '（读到关键词）', '（已知什么、求什么）'] },
      { shot: 'free', id: 'idea', lines: ['（为什么想到这个方法）', L] },
      { shot: 'free', id: 'key', lines: ['（关键一步，拆开演）', L, L] },
      { shot: 'card', type: 'column', op: '×', a: 12, b: 3, lines: ['（列式计算：竖式；没有计算就换 derive 推导或 segments 线段图）', L] },
      { shot: 'card', type: 'summary', title: '（这类题怎么想）', items: ['（第一步）', '（第二步）'], lines: [L] },
      { shot: 'card', type: 'quiz', q: '（变式题）', options: ['（对的）', '（常见错法）'], answer: 'A', explain: '（一句解析）', lines: ['（考考你）'] }],
  }[form];
  const film = { title: title || '片名', subtitle: '', form, audience: '（学段）', length: form === 'song' ? 60 : 120, ...(form === 'song' ? { bpm: 100 } : {}), ...(look ? { look } : form === 'song' ? { look: 'lyric' } : form === 'solve' ? { look: 'chalk' } : { theme: 'paper' }), voice: { narrator: 'tingting', rate: 170 },
    ...(form === 'story' ? { cast: { '角色甲': { voice: 'shelley', desc: '（音色描述）' }, '角色乙': { voice: 'eddy', desc: '（音色描述）' } } } : {}), query: query || '', scenes: SK };
  writeFileSync(path.join(F, 'film.json'), JSON.stringify(film, null, 1) + '\n');
  const ids = SK.filter(x => x.shot === 'free').map(x => x.id);
  writeFileSync(path.join(F, 'scene.js'), `// ${title || '片名'}：自由画面幕。每幕登记一次，u 是这一幕里的秒数，画面只由 u 决定（references/shots.md、kits/README.md）\n` +
    ids.map(id => `FILM.scene('${id}', (u, shot) => {\n  const { ctx, W, H, sm, ramp } = FILM;\n  // TODO：画这一幕\n});\n`).join('\n'));
  writeFileSync(path.join(F, 'facts.md'), `# 事实账本：${title || '片名'}\n\n用户原话：${query || '（补上）'}\n\n## 来源（课文、教材、真实做法、史料、数据，写清出处）\n\n## 说法核对（片中每个定性结论、每个数：依据和出处）\n`);
  console.log(`已新建（${fm.name}，统一剧本）：${F}\n- film.json：几幕的骨架，照 forms/${form}.md 和 references/shots.md 改\n- scene.js：自由画面幕的画面\n- facts.md：先调研再写\n下一步：node ${path.join(SKILL, 'tools/make.mjs')} "${F}" build`);
  process.exit(0);
}
const three = !!fm.three;
const build = `// ${title || '片名'}（${fm.name}）。用户原话：${query || '（补上）'}
// 先读 forms/${form}.md；旁白和动作对齐、有详有略（references/rhythm.md）。改完跑：node ${path.join(SKILL, 'tools/make.mjs')} "${F}" build
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { lineup, mix } from '${SKILL_URL}/engine/audio.mjs';
import { createSynth } from '${SKILL_URL}/engine/synth.mjs';
import { writeFilm } from '${SKILL_URL}/engine/film.mjs';

const dir = path.dirname(fileURLToPath(import.meta.url));
mkdirSync(path.join(dir, 'out'), { recursive: true });
// 1. 旁白：每句 [文字, 开口时刻（秒）或 '+0.4'（接在上一句后 0.4 秒）, { who, voice, rate }]
const { lines, voices, end } = lineup([
  ['（第一句）', 0.6],
  ['（第二句）', '+0.5'],
], { voice: 'tingting', rate: 165 });
const duration = +(end + 1.5).toFixed(2);
// 2. 时间轴：画面里每个动作的时刻都从这里取（话音落在动作上）
const TL = { title: ${JSON.stringify(title || '片名')}, duration, lines, steps: {} };
writeFilm({ dir, title: TL.title, timeline: TL, kits: ${JSON.stringify(fm.kits)}, three: ${three}${three ? ", avatar: path.join(dir, 'assets/avatar.glb')" : ''} });
// 3. 配乐、音效、混音（references/audio.md）
const syn = createSynth({ duration, seed: 1 });
const prog = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]];
for (let i = 0, x = 0; x < duration; i++, x += 2.4) prog[i % 4].forEach((m, j) => syn.padNote(x, x + 2.5, m - 12, 0.35, 0.6, 1.0, (j - 1) * 0.4));
syn.mixdown({ outPath: path.join(dir, 'out/music.wav'), targets: { PAD: 0.06, KEYS: 0.06, BASS: 0.04, DRUM: 0.04, SHIM: 0 }, lufsTarget: -23, fadeOut: 1.5 });
mix({ out: path.join(dir, 'out/audio.wav'), duration, music: path.join(dir, 'out/music.wav'), voices, duck: 0.5, target: 0.1 });
console.log('时长', duration, '秒');
`;
const scene2d = `// ${title || '片名'}：画面。只由时间 t 决定；动作时刻从 TL.steps、TL.lines 取。积木用法见 kits/README.md
const { TL, W, H, ctx, clamp, lerp, sm, ramp, eio, eout, back, rng, FONT } = FILM;
const { cards } = KIT;
FILM.draw = t => {
  ctx.fillStyle = '#f4efe6'; ctx.fillRect(0, 0, W, H);
  // …画面…
  cards.subtitle(ctx, { lines: TL.lines, t });
  cards.mark(ctx);
  if (t < 0.3) { ctx.fillStyle = \`rgba(244,239,230,\${1 - t / 0.3})\`; ctx.fillRect(0, 0, W, H); }
};
`;
const scene3d = `// ${title || '片名'}：画面（3D 人体）。只由时间 t 决定。姿势写法见 kits/README.md 的人体一节和 examples/follow-warmup/scene.js
import * as THREE from 'three';
import { GLTFLoader } from './lib/three/jsm/loaders/GLTFLoader.js';
import { makeRig } from './kits/human3d/rig.js';
import { makePoses, LEFT, RIGHT } from './kits/human3d/poses.js';
const { TL, W, H, ctx, clamp, lerp, sm, ramp, eio, back, FONT } = FILM;
const { cards } = KIT;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene(); scene.background = new THREE.Color(0xeaeff3); scene.fog = new THREE.Fog(0xeaeff3, 10, 24);
const camera = new THREE.PerspectiveCamera(30, W / H, 0.05, 60);
scene.add(new THREE.HemisphereLight(0xffffff, 0xb59a7a, 1.35));
const sun = new THREE.DirectionalLight(0xfff4e6, 2.4); sun.position.set(-2.2, 4.5, 3.2); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -2.2, right: 2.2, top: 2.6, bottom: -0.6, near: 0.5, far: 12 }); sun.shadow.bias = -0.0004; scene.add(sun);
const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshStandardMaterial({ color: 0xd8b98c, roughness: 0.6 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
let rig, P;
FILM.ready(new Promise((res, rej) => new GLTFLoader().load('./assets/avatar.glb', g => {
  scene.add(g.scene);
  g.scene.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; if (o.material) { o.material.metalness = 0; o.material.roughness = 0.72; } } });
  rig = makeRig(g.scene); P = makePoses(rig, FILM); res(true);
}, undefined, rej)));
const poseAt = t => P.base(); // 每个时刻的姿势：{ hip, pelvis, chest, head, arms, legs, curl }
FILM.draw = t => {
  rig.pose(poseAt(t));
  camera.position.set(0.8, 1.45, 4.2); camera.lookAt(0, 0.85, 0); camera.updateMatrixWorld();
  renderer.render(scene, camera); ctx.drawImage(renderer.domElement, 0, 0);
  cards.subtitle(ctx, { lines: TL.lines, t });
  cards.mark(ctx);
};
`;
writeFileSync(path.join(F, 'build.mjs'), build);
writeFileSync(path.join(F, 'scene.js'), three ? scene3d : scene2d);
writeFileSync(path.join(F, 'facts.md'), `# 事实账本：${title || '片名'}\n\n用户原话：${query || '（补上）'}\n\n## 调研（references/research.md）\n- 课文 / 课标原文和关键词：\n- 真实做法、实验步骤、动作规范：\n- 史料、数据、常数（写出处）：\n\n## 说法核对（片中每个定性结论一条，写依据）\n- \n\n## 替用户定了什么\n- \n`);
console.log(`已新建：${F}\n- build.mjs（旁白、时间轴、配乐）\n- scene.js（画面${three ? '，3D 人体：要 assets/avatar.glb' : ''}）\n- facts.md（事实账本）\n下一步：写完旁白和画面后  node ${path.join(SKILL, 'tools/make.mjs')} "${F}" build`);
if (three && !avatar) console.log('注意：跟练片要一个 Mixamo 骨骼的人物模型，放到 assets/avatar.glb（或 new.mjs 加 --avatar），授权见 references/assets.md');
