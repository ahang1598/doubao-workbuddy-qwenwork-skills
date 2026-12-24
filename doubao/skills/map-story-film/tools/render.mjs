// 渲染：
//   node render.mjs stills  <film.html> <outDir> <t1> <t2> ...           关键帧 PNG（t_0012.50.png）
//   node render.mjs contact <film.html> <out.jpg> [t1 t2 ...]            缩略图拼板，每页 16 格、标时刻和字幕；不给时刻就取每句字幕的中点
//   node render.mjs frames  <film.html> <framesDir> [--workers N] [--from 秒] [--to 秒]
//                                                                         逐帧 JPEG（f_00000.jpg …，从 --from 起编号），可续跑；
//                                                                         顺手记下每帧地名、人物标记的透明度，渲染完报告“地名硬切”
import { launch } from './cdp.mjs';
import { writeFileSync, mkdirSync, existsSync, readFileSync, rmSync, readdirSync } from 'node:fs';
import { fork } from 'node:child_process';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { availableParallelism } from 'node:os';
import path from 'node:path';

const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); if (i < 0) return dflt; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const workersArg = flag('--workers'), fromArg = flag('--from'), toArg = flag('--to');
const [mode, film, out, ...rest] = argv;
const url = pathToFileURL(path.resolve(film)).href;
const tmpRoot = process.env.RENDER_TMP || undefined;
const decode = dataUrl => Buffer.from(dataUrl.slice(dataUrl.indexOf(',') + 1), 'base64');
const defaultWorkers = () => Math.max(2, Math.min(8, availableParallelism() - 1));   // 4 核的云电脑开 3 个

async function withPage(fn) {
  const browser = await launch({ tmpRoot });
  try {
    const page = await browser.open(url);
    const ok = await page.run('typeof window.__frame === "function"');
    if (!ok) throw new Error(`片子没有初始化（没调用 exposeFilm，或脚本出错）：${film}\n${page.errors.join('\n')}`);
    await page.run('window.__ready');   // 等图片、字体、地形等素材加载完
    page.onConsole(msg => process.stderr.write(`[page] ${msg}\n`));
    return await fn(page);
  } finally {
    await browser.close();
  }
}

if (mode === 'stills') {
  mkdirSync(out, { recursive: true });
  await withPage(async page => {
    for (const t of rest.map(Number)) {
      // PNG 的 dataURL 可达数 MB，一次传回会撑断连接，分块取
      const len = await page.run(`(window.__png = __frame(${t}, 'image/png')).length`);
      let data = '';
      for (let i = 0; i < len; i += 800000) data += await page.run(`window.__png.slice(${i}, ${i + 800000})`);
      const file = path.join(out, `t_${t.toFixed(2).padStart(7, '0')}.png`);
      writeFileSync(file, decode(data));
      console.log(file);
    }
  });
} else if (mode === 'contact') {
  // 拼板分页：每页 16 格（4×4），每格下面写时刻和这句字幕的开头；out 是第 1 页，后面是 _2、_3……
  await withPage(async page => {
    let times = rest.map(Number), labels = [];
    const tl = await page.run('__timeline');
    if (!times.length) { // 每句字幕的中点，加上片名重拍后 1.5 秒
      times = tl.subs.map(s => +((s.a + s.b) / 2).toFixed(2));
      if (tl.drop) times.push(+(tl.drop + 1.5).toFixed(2));
      times.sort((p, q) => p - q);
    }
    labels = times.map(t => (tl.subs.find(s => t >= s.a && t <= s.b) || {}).zh || (tl.drop && Math.abs(t - tl.drop - 1.5) < 0.01 ? '（片名）' : ''));
    const [w, h] = await page.run('__meta().size');
    const per = 16, cols = 4, tw = Math.round((w > h ? 1920 : 1440) / cols);
    const ext = path.extname(out), stem = out.slice(0, out.length - ext.length);
    const dir = path.dirname(out), base = path.basename(stem);
    for (const f of readdirSync(dir)) if (f.startsWith(base + '_') && f.endsWith(ext) && /^\d+$/.test(f.slice(base.length + 1, f.length - ext.length))) rmSync(path.join(dir, f));   // 删掉上次多出来的页
    const pages = Math.ceil(times.length / per);
    for (let k = 0; k < pages; k++) {
      const ts = times.slice(k * per, (k + 1) * per), ls = labels.slice(k * per, (k + 1) * per);
      const len = await page.run(`(window.__sheet = __contact(${JSON.stringify(ts)}, ${cols}, ${tw}, ${JSON.stringify(ls)})).length`);
      let data = '';
      for (let i = 0; i < len; i += 800000) data += await page.run(`window.__sheet.slice(${i}, ${i + 800000})`);
      const file = k ? `${stem}_${k + 1}${ext}` : out;
      writeFileSync(file, decode(data));
      console.log(`${file}（${ts.length} 格：${ts[0].toFixed(1)}–${ts[ts.length - 1].toFixed(1)} 秒）`);
    }
  });
} else if (mode === 'frames') {
  // 可续跑：已存在的帧跳过；某个进程出错不影响其他进程，最后报告缺帧
  mkdirSync(out, { recursive: true });
  const workers = Number(workersArg || defaultWorkers());
  const tl = await withPage(page => page.run('__timeline'));
  const from = Number(fromArg || 0), to = Math.min(Number(toArg ?? tl.duration), tl.duration);
  const f0 = Math.round(from * tl.fps), total = Math.round(to * tl.fps) - f0;
  const frameFile = i => path.join(out, `f_${String(i).padStart(5, '0')}.jpg`);
  const todo = Array.from({ length: total }, (_, i) => i).filter(i => !existsSync(frameFile(i)));
  const per = Math.ceil(todo.length / workers);
  const started = Date.now();
  let done = 0;
  const lblFile = path.join(out, 'labels.json');   // 每帧地名透明度（续跑时接着用）
  let labels = {};
  try { if (existsSync(lblFile)) labels = JSON.parse(readFileSync(lblFile, 'utf8')); } catch { labels = {}; }
  console.log(`渲染 ${total} 帧（${from}–${to} 秒），待渲染 ${todo.length} 帧，${workers} 个进程`);
  const results = await Promise.all(Array.from({ length: workers }, (_, w) => new Promise(resolve => {
    const part = todo.slice(w * per, (w + 1) * per);
    if (!part.length) return resolve(0);
    const listFile = path.join(out, `.todo-${w}.json`);
    writeFileSync(listFile, JSON.stringify(part));
    const child = fork(fileURLToPath(import.meta.url), ['worker', film, out, listFile, String(tl.fps), String(f0)], { stdio: ['ignore', 'inherit', 'inherit', 'ipc'] });
    child.on('message', msg => {
      if (Array.isArray(msg) && msg[1]) labels[msg[0]] = msg[1];
      done++;
      if (done % 500 === 0 || done === todo.length) console.log(`${done}/${todo.length} 帧，${((Date.now() - started) / 1000).toFixed(0)} 秒`);
    });
    child.on('exit', code => { if (code !== 0) console.error(`worker ${w} 退出码 ${code}`); resolve(code); });
  })));
  const missing = Array.from({ length: total }, (_, i) => i).filter(i => !existsSync(frameFile(i)));
  console.log(missing.length ? `还缺 ${missing.length} 帧（再跑一次会续上）` : `完成：${total} 帧 → ${out}`);
  writeFileSync(lblFile, JSON.stringify(labels));
  if (!missing.length) flickerReport(labels, total, tl.fps, f0, from === 0 && to >= tl.duration);
  process.exit(missing.length || results.some(c => c) ? 1 : 0);
} else if (mode === 'worker') {
  const [listFile, fpsArg, f0Arg] = rest;
  const fps = Number(fpsArg), f0 = Number(f0Arg || 0), list = JSON.parse(readFileSync(listFile, 'utf8'));
  await withPage(async page => {
    for (const i of list) {
      // 一次取回这一帧的图和地名、人物标记的透明度（同名取最大）
      const [d, m] = await page.run(`(() => { const d = __frame(${(i + f0) / fps}, 'image/jpeg', 0.9), m = {};
        if (typeof REG !== 'undefined') for (const x of REG.texts) if (x.role === 'map' || x.role === 'mark') { const k = x.role + ':' + x.s; m[k] = Math.max(m[k] || 0, x.a ?? 1); }
        return [d, m]; })()`);
      writeFileSync(path.join(out, `f_${String(i).padStart(5, '0')}.jpg`), decode(d));
      if (process.connected) process.send([i, m]);
    }
  });
  rmSync(listFile, { force: true });
  process.exit(0);
} else {
  console.error('mode: stills | contact | frames');
  process.exit(2);
}

// 地名硬切：相邻两帧里同一个地名（或人物标记）的透明度跳了 0.5 以上。同一帧有 4 个以上一起跳的算整组切换（换场），不算。
function flickerReport(labels, total, fps, f0, whole) {
  if (!Object.values(labels).some(m => m && Object.keys(m).length)) return;   // 片子里没有地名、人物标记（比如数理片）：不报
  const pops = [];
  for (let i = 0; i + 1 < total; i++) {
    const A = labels[i], B = labels[i + 1];
    if (!A || !B) continue;
    const j = [];
    for (const k of new Set([...Object.keys(A), ...Object.keys(B)])) {
      const d = (B[k] || 0) - (A[k] || 0);
      if (Math.abs(d) >= 0.5) j.push(`${k.replace(/^map:/, '').replace(/^mark:/, '人物')}${d > 0 ? '突然出现' : '突然消失'}`);
    }
    if (j.length && j.length < 4) pops.push([((i + f0 + 1) / fps).toFixed(2), j]);
  }
  const n = pops.reduce((s, [, j]) => s + j.length, 0);
  const lines = !n ? ['地名硬切：0 处。'] : [
    `地名硬切：${n} 处（相邻两帧透明度跳了一半以上，看起来是一闪）。`,
    ...pops.slice(0, 30).map(([t, j]) => `- ${t}s ${j.join('，')}`),
    ...(pops.length > 30 ? [`- 还有 ${pops.length - 30} 处`] : []),
    '常见原因和改法：两个地名标签叠在一起、一个淡入时另一个换边（给其中一个换方位：labels）；手写代码里按时刻直接显隐地名（改成在 0.4 秒以上淡入淡出，或交给自动避让）；'
      + '自己画的走动标记没给速度（MAP.token 的 o.v）；镜头一两帧之内跳到别处（中间加推移）。改完重新出片。',
  ];
  console.log(lines.slice(0, 12).join('\n') + (lines.length > 12 ? `\n…${whole ? '完整列表见 out/flicker.md' : `共 ${pops.length} 个时刻`}` : ''));
  if (whole) { try { const od = path.join(path.dirname(path.resolve(film)), 'out'); mkdirSync(od, { recursive: true }); writeFileSync(path.join(od, 'flicker.md'), lines.join('\n') + '\n'); } catch {} }
}
