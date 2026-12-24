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
// 看门狗：云电脑上浏览器偶尔整个卡住（帧数不涨、CPU 掉到 0；11-02 豆包工作 3 条里出现 2 次）。一帧超过 FRAME_TIMEOUT 秒没画完，
// 工作进程关掉浏览器、以 HUNG 退出，主进程重开一个接着画缺的帧；工作进程本身没反应（STALL 秒没进展）时主进程直接结束它
const FRAME_TIMEOUT = Number(process.env.C2V_FRAME_TIMEOUT || 60), STALL = FRAME_TIMEOUT * 2 + 60, HUNG = 3, TIMEOUT = new Error('frame timeout');
const within = (p, s) => { p.catch(() => {}); let tm; return Promise.race([p, new Promise((_, rej) => { tm = setTimeout(() => rej(TIMEOUT), s * 1000); })]).finally(() => clearTimeout(tm)); };
let BROWSER = null;

async function withPage(fn) {
  const browser = await launch({ tmpRoot }); BROWSER = browser;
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
  // 可续跑：已存在的帧跳过；某个进程卡死或出错会自动重开续画（见上面的看门狗），最后报告缺帧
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
  // 每个进程画一段；卡死或出错退出时重开一个，接着画这段里还缺的帧，最多重开 3 次
  let restarts = 0;
  const runPart = (w, part, attempt) => new Promise(resolve => {
    const left = part.filter(i => !existsSync(frameFile(i)));
    if (!left.length) return resolve(0);
    const listFile = path.join(out, `.todo-${w}.json`);
    writeFileSync(listFile, JSON.stringify(left));
    const child = fork(fileURLToPath(import.meta.url), ['worker', film, out, listFile, String(tl.fps), String(f0), String(attempt)], { stdio: ['ignore', 'inherit', 'inherit', 'ipc'] });
    let last = Date.now();
    const dog = setInterval(() => { if (Date.now() - last > STALL * 1000) { last = Infinity; child.kill('SIGTERM'); setTimeout(() => child.kill('SIGKILL'), 5000).unref(); } }, 5000);
    child.on('message', msg => {
      if (Array.isArray(msg) && msg[1]) labels[msg[0]] = msg[1];
      last = Date.now(); done++;
      if (done % 500 === 0 || done === todo.length) console.log(`${done}/${todo.length} 帧，${((Date.now() - started) / 1000).toFixed(0)} 秒`);
    });
    child.on('exit', code => {
      clearInterval(dog);
      if (code === 0) return resolve(0);
      const why = code === HUNG ? `一帧超过 ${FRAME_TIMEOUT} 秒没画完` : code === null ? `${STALL} 秒没有进展` : `退出码 ${code}`;
      if (attempt < 3 && part.some(i => !existsSync(frameFile(i)))) { restarts++; console.error(`worker ${w} 卡住或出错（${why}），重开接着画（第 ${attempt + 1} 次）`); resolve(runPart(w, part, attempt + 1)); }
      else { console.error(`worker ${w} 退出（${why}）`); resolve(code ?? 1); }
    });
  });
  const results = await Promise.all(Array.from({ length: workers }, (_, w) => runPart(w, todo.slice(w * per, (w + 1) * per), 0)));
  if (restarts) console.log(`渲染时进程卡住或出错 ${restarts} 次，都已自动重开续上`);
  const missing = Array.from({ length: total }, (_, i) => i).filter(i => !existsSync(frameFile(i)));
  console.log(missing.length ? `还缺 ${missing.length} 帧（再跑一次会续上）` : `完成：${total} 帧 → ${out}`);
  writeFileSync(lblFile, JSON.stringify(labels));
  if (!missing.length) flickerReport(labels, total, tl.fps, f0, from === 0 && to >= tl.duration);
  process.exit(missing.length || results.some(c => c) ? 1 : 0);
} else if (mode === 'worker') {
  const [listFile, fpsArg, f0Arg, attemptArg] = rest;
  const fps = Number(fpsArg), f0 = Number(f0Arg || 0), list = JSON.parse(readFileSync(listFile, 'utf8'));
  const hang = Number(attemptArg || 0) === 0 && process.env.C2V_TEST_HANG ? Number(process.env.C2V_TEST_HANG) : -1;   // 测试用：第一次画到这一帧时假装卡死
  process.on('SIGTERM', () => { Promise.resolve(BROWSER && BROWSER.close()).finally(() => process.exit(HUNG)); });
  try {
    await withPage(async page => {
      for (const i of list) {
        // 一次取回这一帧的图和地名、人物标记的透明度（同名取最大）
        const [d, m] = await within(i === hang ? new Promise(() => {}) : page.run(`(() => { const d = __frame(${(i + f0) / fps}, 'image/jpeg', 0.9), m = {};
          if (typeof REG !== 'undefined') for (const x of REG.texts) if (x.role === 'map' || x.role === 'mark') { const k = x.role + ':' + x.s; m[k] = Math.max(m[k] || 0, x.a ?? 1); }
          return [d, m]; })()`), FRAME_TIMEOUT);
        writeFileSync(path.join(out, `f_${String(i).padStart(5, '0')}.jpg`), decode(d));
        if (process.connected) process.send([i, m]);
      }
    });
  } catch (e) { if (e === TIMEOUT) process.exit(HUNG); throw e; }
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
