# 自由画面的写法

## 统一剧本里的自由画面幕（现在的写法）

`film.json` 里 `shot: "free"` 的每一幕，在 `$F/scene.js` 里登记一次画面：

```js
FILM.scene('cut', (u, shot) => {                    // u：这一幕里的秒数（0 到 shot.len）；画面只由 u 决定
  const { ctx, W, H, sm, ramp, lerp } = FILM;
  const L = FILM.linesOf(shot);                     // 这一幕每句话：[{ a, b, zh, who }]（秒，这一幕里）
  const k = sm(ramp(u, L[0].a, L[0].b));            // 第 1 句说的时候，从 0 变到 1：话音落在动作上
  const open = FILM.mouth(shot, '小熊', u);          // 小熊这一刻嘴张多大（0–1），给角色对口型
  // …用积木画：KIT.character2d、KIT.hands、KIT.cards、KIT.fold3d（kits/README.md）
});
```

- **先用积木。** 人物、图标、天空、细胞、器材、电路都有现成的（`kits/README.md`），画法自动跟风格卡走。自己画的东西：颜色用 `FILM.col()`，形状用 `FILM.shape(ctx, g => { g.arc(…) }, 填色)`，这样换风格卡时也跟着变。
- 运行时已经画好：主题底色、这一幕首尾 0.3 秒淡入淡出、字幕（位置字号和地图、推导镜头一样；画面暗时自动换浅色字；画面很花时幕里写 `"plate": true` 垫暗底）。scene 函数里不要再画字幕。
- 素材（图片、人物模型）放 `$F/assets/`，用相对路径 `assets/…` 引。
- 3D：scene.js 里 `import * as THREE from 'three'` 就按模块加载（人体用 `kits/human3d`），写法见下面“scene.js（3D）”，只是把 `FILM.draw = t => …` 换成 `FILM.scene('幕名', (u, shot) => …)`。
- 动作要跟话：每句的 `a`、`b` 来自配音，改了旁白，动作时刻跟着变，不用手算。
- 透明度相乘：`FILM.text` 和 `KIT.cards` 的积木都和外层 `ctx.globalAlpha` 相乘。一组东西一起淡入，`ctx.save(); ctx.globalAlpha = k;` 画完再 `restore()`，里面的字跟着淡，不用每个字单独传 alpha。
- 字要清楚：粗描边（漫画感）只给 64 像素以上的大字；小字先描边后填色（`FILM.text(s, x, y, { stroke, strokeColor })` 就是这个顺序），描边不超过字号的 1/8。
- 切换别闪：一幕里一格一格换画面，用硬切、平移或 0.2 秒内的交叉淡化；闪白、闪黑只给重音，每 10 秒最多一次。
- 推拉和安全区：运行时给每幕加了缓慢推拉，`check` 按不推拉时的位置查安全区，字放进 `FILM.SAFE` 就行。

下面是旧写法（`build.mjs` + `FILM.draw`），已有的片子和 `examples/` 里旧示例照这个跑；积木的用法两种写法一样。

## 片子目录

```
$F/
  build.mjs      旁白、时间轴、配乐、混音、写 film.html（make.mjs $F build 跑它）
  scene.js       画面：FILM.draw = t => { … }（3D 片是 ES 模块）
  facts.md       事实账本
  assets/        图片、人物模型（avatar.glb）、预先算好的数据
  out/           audio.wav、music.wav、stills/、sheet.jpg、check.md、成片
  film.html、runtime.js、kits/、lib/   ← writeFilm 生成和复制的，不手改
```

## build.mjs

```js
import { lineup, mix } from '<skill>/engine/audio.mjs';      // new.mjs 生成时已写好绝对路径
import { createSynth } from '<skill>/engine/synth.mjs';
import { writeFilm } from '<skill>/engine/film.mjs';
// 旁白：[文字, 开口时刻（秒）或 '+0.4'（接上一句后 0.4 秒）, { who, voice, rate, gain, pan }]
const { lines, voices, end } = lineup([
  ['两片箬竹叶，', 0.3],
  ['折成漏斗。', 1.85],
  ['奶奶，我给您带糖来啦！', '+2.4', { who: 'cub', voice: 'shelley', rate: 168 }],
], { voice: 'tingting', rate: 150 });
// lines：[{ at, len, text, who, env }]，env 是每帧口型响度。时间轴里画面要用的时刻都从这里取
const TL = { title: '包粽子', duration: +(end + 1).toFixed(2), lines, steps: { curl: [0.9, 2.85], fold: [5.35, 6.65] } };
writeFilm({ dir, title: TL.title, timeline: TL, kits: ['cards.js', 'hands2d.js'], three: false /*, avatar: 'assets/avatar.glb' */ });
```

- **先排旁白、再定动作时刻。** 每句的开口时刻定了，画面里对应动作的起止写在 `TL.steps`；动作落在话音上（`references/rhythm.md`）。
- 旁白太挤时 `lineup` 不会报错，自己检查：上一句 `at + len` 要早于下一句 `at`（示例的 build.mjs 里有断言写法）。
- `writeFilm` 选项：`kits`（`cards.js`、`hands2d.js`、`fold3d.js`、`character2d.js`、`human3d`、`fluid`）、`three`（3D）、`avatar`（人物模型路径）。

配乐和音效（`engine/synth.mjs`，`createSynth({ duration, seed })` 返回下面这些，时间单位秒、音高用 MIDI 号）：
`padNote(t0, t1, midi, amp, attack, release, pan)` 垫底和弦 · `pluck(t0, midi, vel, pan, dur, bright)` 弹拨（近似古筝） · `key(t0, midi, vel, pan, dur)` 钢琴 · `bass(t0, t1, midi, amp)` · `kick(t0, amp)` 底鼓 · `tick(t0, amp, f1, f2)` 轻敲（低频参数可当“咚”） · `swish(t0, dur, amp)` 沙沙（翻页、折叶、挥手） · `ping(t0, midi, amp, pan, tau)` 叮 · `boom(t0, amp)` 落水、重击 · `mixdown({ outPath, targets: { PAD, KEYS, BASS, DRUM, SHIM }, lufsTarget, fadeOut })`。
混音：`mix({ out, duration, music, voices, duck, target })`，人声出现时配乐压到 `duck` 倍。

## scene.js（2D）

```js
const { TL, W, H, ctx, clamp, lerp, sm, ramp, eio, eout, back, rng, FONT } = FILM;
const { cards, hands, fold3d, character2d } = KIT;   // writeFilm 的 kits 里写了的才有
FILM.draw = t => {
  // 背景 → 主体 → 标注 → 字幕 → 角标
  cards.subtitle(ctx, { lines: TL.lines, t });
  cards.mark(ctx);
};
```

- **画面只由 t 决定。** 不存状态、不用 `Math.random()`（用 `rng(种子)`，在顶层先生成好），多进程逐帧渲染才一致。
- 时间小工具：`ramp(t, a, b)` 0→1、`sm` / `eio` / `eout` 缓动、`back` 回弹、`lerp`。
- 素材（图片、预算好的数据）在 `FILM.ready(promise)` 里加载，加载完才开始渲染。
- 重的计算（流体、粒子）先在 Node 里算好存成 PNG 或 JSON（`kits/fluid/bake.mjs`），页面只读结果。
- 直接用浏览器打开 `film.html` 会循环播放（没声音），改画面时看节奏最快。

## scene.js（3D：three.js）

`writeFilm({ three: true })` 后场景脚本按 ES 模块加载：
```js
import * as THREE from 'three';
import { GLTFLoader } from './lib/three/jsm/loaders/GLTFLoader.js';
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
FILM.draw = t => { /* 摆好物体和相机 */ renderer.render(scene, camera); ctx.drawImage(renderer.domElement, 0, 0); /* 再画 2D 标注、字幕 */ };
```
- 渲染工具看到页面里有 `engine/three3d.js` 字样就打开软件模拟显卡，`writeFilm` 会写上，不用管。
- 带骨骼的网格设 `frustumCulled = false`（姿势变了包围盒不跟着变，会被误裁掉）；材质 `metalness` 一般设 0。
- 特写小窗：同一个场景用第二个相机，`renderer.setScissorTest(true); setViewport/setScissor(...)` 渲一块区域，再从 WebGL 画布把那块拷到输出画布（示例 follow-warmup 的“脚踝特写”）。
- 3D 里的点要标注（轨迹箭头、字卡指着的位置）：`v.clone().project(camera)` 换成屏幕坐标。
- 人体：`kits/README.md` 的人体一节。

### 电影感 3D（`cine()`）

要大片感（发光的粒子、能量、星空、金属、夜景）时，在 3D 幕接上 `lib/three/jsm/c2v/cine.js`。用户点名要“3D 动画”“3D 演示”的，3D 幕默认就接，除非讲的是要看清细节的结构图（器材、几何体）：
```js
import { cine, glow } from './lib/three/jsm/c2v/cine.js';
const C = cine(renderer, scene, camera, { bloom: 0.7, dof: { focus: 8 }, fog: '#05070d', bars: 0.1 });
FILM.scene('fusion', u => { /* 摆物体、相机 */ C.focus(camera.position.distanceTo(主体.position)); C.render(u); ctx.drawImage(renderer.domElement, 0, 0); /* 再画 2D 标注 */ });
```
- 一行接上：ACES 色调、摄影棚环境光（金属、玻璃有反射）、柔和阴影、雾；后期辉光、景深、色差、暗角、颗粒、上下黑边（`bars: 0.12` 是宽银幕）。选项写在文件开头。
- 辉光只让真亮的东西泛光：发光体用 `emissive` 加 `emissiveIntensity` 1–3，别的材质别太亮，不然整屏发白。`glow(颜色, 大小)` 是加色的光晕精灵，粒子、火花、恒星用它，不开辉光也有光晕。
- 景深：每帧 `C.focus(相机到主体的距离)` 对准主体；`aperture` 越大背景越糊，讲解片别糊到看不清要讲的东西。
- 慢：云电脑没有显卡，1080p 每帧 3–8 秒（辉光多约四成，景深多一倍）。电影感 3D 只给开头钩子、高潮这一两幕（10–20 秒），先 `stills` 出几张看效果再出片。
- 字、标注、箭头照旧画在 2D 上（`ctx`），不进 3D 场景，不受景深和颗粒影响。
- 做不到的：写实的人和动物、成片的建筑群（比如蒸汽朋克小镇）要大量建模。用 AI 生成的静态图加推拉，或者做成风格化的。

## 画面坐标和版面

1920×1080。上方 0–250 像素放节名面板、计数、一行要点；下方 860 像素以下放两行要点、字幕、拍点。主体（手、脚、动作）放在中间这一段，全身镜头让脚落在约 830 像素处。字幕、字卡不挡正在做的动作（`references/visual.md`）。
