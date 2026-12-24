// 生成自由画面片子的页面：把运行时、用到的积木、three.js（3D 片）、人物模型复制进片子目录，写 film.html。
// 渲染时页面只能读片子目录里的文件（断网、不许读目录外），所以一切都要在目录里。片子的 build.mjs 调 writeFilm 一次就行。
//   writeFilm({ dir, title, timeline, kits: ['cards.js', 'hands2d.js'], scene: 'scene.js', three: false, avatar: '/path/x.glb' })
//   kits 里写 human3d 会整个复制 kits/human3d/（rig.js、poses.js，ES 模块）；其余 .js 是普通脚本，按顺序在场景脚本之前加载。
//   three: true 时场景脚本按 ES 模块加载，import 'three' 指到 lib/three/three.module.js；GLTFLoader 在 ./lib/three/jsm/loaders/GLTFLoader.js。
import { copyFileSync, mkdirSync, writeFileSync, existsSync, readdirSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const SKILL = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
function copyDir(src, dst) { mkdirSync(dst, { recursive: true }); for (const f of readdirSync(src)) { const s = path.join(src, f), d = path.join(dst, f); statSync(s).isDirectory() ? copyDir(s, d) : copyFileSync(s, d); } }
const esc = s => String(s).replace(/[<>&]/g, c => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;' }[c]));

export function writeFilm({ dir, title = '', timeline, kits = [], scene = 'scene.js', three = false, avatar = null }) {
  if (!timeline || !timeline.duration) throw new Error('timeline 要有 duration（秒）');
  timeline = { fps: 30, width: 1920, height: 1080, ...timeline };
  mkdirSync(dir, { recursive: true });
  copyFileSync(path.join(SKILL, 'engine/runtime.js'), path.join(dir, 'runtime.js'));
  const classic = [];
  for (const k of kits) {
    if (k === 'human3d') { copyDir(path.join(SKILL, 'kits/human3d'), path.join(dir, 'kits/human3d')); three = true; continue; }
    if (k === 'fluid') { copyDir(path.join(SKILL, 'kits/fluid'), path.join(dir, 'kits/fluid')); classic.push('kits/fluid/sim.js'); continue; }
    const src = path.join(SKILL, 'kits', k);
    if (!existsSync(src)) throw new Error('没有这个积木：' + k);
    mkdirSync(path.join(dir, 'kits'), { recursive: true }); copyFileSync(src, path.join(dir, 'kits', k)); classic.push('kits/' + k);
  }
  if (three) copyDir(path.join(SKILL, 'vendor/three'), path.join(dir, 'lib/three'));
  if (avatar) { if (!existsSync(avatar)) throw new Error('找不到人物模型：' + avatar); mkdirSync(path.join(dir, 'assets'), { recursive: true }); const to = path.join(dir, 'assets/avatar.glb'); if (path.resolve(avatar) !== path.resolve(to)) copyFileSync(avatar, to); }
  const html = `<!doctype html><html><head><meta charset="utf-8"><title>${esc(title)}</title>${three ? '\n<script type="importmap">{"imports":{"three":"./lib/three/three.module.js"}}</script>' : ''}</head><body>
${three ? '<!-- 3D 片：含 engine/three3d.js 字样，渲染工具据此打开软件显卡（SwiftShader） -->\n' : ''}<script id="timeline" type="application/json">${JSON.stringify(timeline).replace(/</g, '\\u003c')}</script>
<script src="runtime.js"></script>${classic.map(s => `<script src="${s}"></script>`).join('')}<script ${three ? 'type="module" ' : ''}src="${scene}"></script>
</body></html>\n`;
  writeFileSync(path.join(dir, 'film.html'), html);
  return path.join(dir, 'film.html');
}
